#!/usr/bin/env python3
# اختبارات تكافؤ سهل 1.0 (موجة التكامل):
# 1) المفسر بينفذ دوال واجهة 1.0 (حالة/منطقة/قائمة/تنقل/وصول/ليلي)
#    بنفس دلالات SahlUI، ومثال showcase بيشتغل بالمفسر.
# 2) مكتبة 1.0 (جيسون/تعبيرات/تشفير/وقت/شبكة) مربوطة في توليد APK
#    عبر runtime SahlStd.java — بناء APK صغير والتحقق من dex.
# 3) خطأ استيراد مكتبة مجهولة بيعدد كل المكتبات.
# شغلها: python3 tests/test_parity_v10.py
import io
import json
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang.codegen import BUILTINS, STD_ARITY, UI_ARITY, transpile  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.project import build_apk, find_toolchain  # noqa: E402
from sahl_lang.semantic import analyze  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.stdlib_registry import STDLIB_MODULES, make_modules  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


def eq(got, want):
    assert got == want, f"expected {want!r} got {got!r}"


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue()


def run_err(src, needle=""):
    try:
        run(src)
    except SahlError as e:
        assert needle in str(e), f"رسالة الخطأ مش فيها «{needle}»: {e}"
        return str(e)
    raise AssertionError(f"كان لازم يرمي SahlError: {src!r}")


# ---------- 1) حالة تفاعلية في المفسر ----------
def _state_region():
    out = run("""
متغير عداد = عداد_حالة(0)
متغير رسالة = تفاعلي("أهلا")
متغير منطقة = منطقة_تفاعلية(دالة() {
    اطبع "العدد: " + نص(قيمة_الحالة(عداد)) + " " + قيمة_الحالة(رسالة)
})
اطبع زود_الحالة(عداد)
عين_الحالة(عداد, 1)
عين_الحالة(رسالة, "جديد")
متغير اشتراك = عند_تغير_الحالة(عداد, دالة(قيمة_جديدة) {
    اطبع "تغير: " + نص(قيمة_جديدة)
})
زود_الحالة(عداد, 5)
الغ_اشتراك_الحالة(عداد, اشتراك)
زود_الحالة(عداد, -1)
إعادة_بناء()
حدث_منطقة(منطقة)
اطبع قيمة_الحالة(عداد)
اطبع نوع(عداد)
""")
    lines = [l for l in out.split("\n") if l]
    # بناء أولي، زود (إعادة بناء)، نفس القيمة (لا إعادة)، رسالة (إعادة)،
    # زود+5 (إعادة + إشعار)، زود-1 (إعادة بلا إشعار)، إعادة_بناء، حدث_منطقة
    eq(lines.count("[منطقة تفاعلية]"), 7)
    assert "العدد: 0 أهلا" in lines, lines
    assert "العدد: 1 أهلا" in lines, lines
    assert "العدد: 1 جديد" in lines, lines
    assert "العدد: 6 جديد" in lines, lines
    assert "العدد: 5 جديد" in lines, lines
    eq([l for l in lines if l.startswith("تغير:")], ["تغير: 6"])
    eq(lines[-2:], ["5", "حالة"])
check("مفسر: حالة + منطقة تفاعلية + اشتراك/إلغاء + إعادة بناء", _state_region)


def _state_errors():
    run_err("متغير س = قيمة_الحالة(5)", "محتاجة حالة")
    run_err("متغير س = عين_الحالة(تفاعلي(1))", "عين_الحالة")
    run_err('متغير س = زود_الحالة(تفاعلي("نص"))', "لازم يكون رقم")
    run_err('متغير س = زود_الحالة(عداد_حالة(0), "واحد")', "لازم يكون رقم")
    run_err('منطقة_تفاعلية("نص")', "دالة بناء")
    run_err("منطقة_تفاعلية()", "منطقة_تفاعلية")
    run_err("متغير س = حدث_منطقة(5)", "منطقة_تفاعلية")
    run_err("متغير س = عند_تغير_الحالة(تفاعلي(1), 5)", "دالة اشتراك")
check("مفسر: أخطاء الحالة والمنطقة", _state_errors)


# ---------- قائمة معاد تدويرها ----------
def _recycling():
    out = io.StringIO()
    interp = Interpreter(out=out)
    interp.run("""
متغير ق = قائمة_معاد_تدويرها(["أ", "ب", "ج"], دالة(عنصر_الصف, موضع_الصف) {
    اطبع "صف " + نص(موضع_الصف) + ": " + عنصر_الصف
})
عند_ضغط_عنصر(ق, دالة(عنصر_مضغوط, موضع_مضغوط) {
    اطبع "ضغط: " + عنصر_مضغوط + " " + نص(موضع_مضغوط)
})
حدث_قائمة_معاد_تدويرها(ق, ["س"])
اطبع نوع(ق)
""")
    text = out.getvalue()
    assert "[قائمة معاد تدويرها: 3 عنصر]" in text, text
    assert "صف 0: أ" in text and "صف 2: ج" in text, text
    assert "[قائمة معاد تدويرها: 1 عنصر]" in text, text
    assert "صف 0: س" in text, text
    assert text.rstrip().endswith("قائمة_معاد_تدويرها"), text
    # محاكاة ضغطة صف عبر الحامل (نفس ما يعمله ListView على أندرويد)
    holder = interp.globals.get("ق", None)
    interp._call_value(holder["__on_click"], ["س", 0], 1)
    assert "ضغط: س 0" in out.getvalue(), out.getvalue()
check("مفسر: قائمة معاد تدويرها + تحديث + ضغط عنصر", _recycling)


def _recycling_errors():
    run_err("متغير ق = قائمة_معاد_تدويرها(5, دالة(ع, م) { اطبع ع })",
            "قائمة عناصر")
    run_err('متغير ق = قائمة_معاد_تدويرها([1], "نص")', "دالة صف")
    run_err("متغير ق = قائمة_معاد_تدويرها([1])", "قائمة_معاد_تدويرها")
    run_err("متغير س = حدث_قائمة_معاد_تدويرها(5, [])",
            "قائمة_معاد_تدويرها")
    run_err("متغير س = عند_ضغط_عنصر(5, دالة(ع, م) { اطبع ع })",
            "قائمة_معاد_تدويرها")
check("مفسر: أخطاء القائمة المعاد تدويرها", _recycling_errors)


# ---------- تنقل بمكدس رجوع ----------
def _navigation():
    out = run("""
تطبيق "تجربة تنقل" {
    صفحة "أ" { عنوان "أ" }
    صفحة "ب" { عنوان "ب" }
    صفحة "ج" { عنوان "ج" }
    اطبع الصفحة_الحالية()
    اطبع عمق_التنقل()
    تنقل "ب"
    اطبع عمق_التنقل()
    تنقل "ج"
    اطبع عمق_التنقل()
    ارجع
    اطبع الصفحة_الحالية()
    متغير رجوع = ارجع_لـ("أ")
    اطبع رجوع
    اطبع عمق_التنقل()
    تنقل "ب"
    متغير استبدال = تنقل_بدون_رجوع("ج")
    اطبع الصفحة_الحالية()
    اطبع عمق_التنقل()
    ارجع
    اطبع الصفحة_الحالية()
    تنقل "ب"
    امسح_مكدس_التنقل()
    اطبع عمق_التنقل()
    ارجع
    اطبع الصفحة_الحالية()
    متغير مجهول = ارجع_لـ("مش_موجودة")
    اطبع مجهول
    متغير مجهول2 = تنقل_بدون_رجوع("مش_موجودة")
    اطبع مجهول2
    اطبع الصفحة_الحالية()
}
""")
    lines = [l for l in out.split("\n") if l]
    # أول صفحة هي الحالية، العمق بيزيد/ينقص مع المكدس، pop-to، استبدال
    # من غير دفع، مسح المكدس، والمجهول بيرجع غلط من غير ما يغير الحالية
    seq = [l for l in lines if not l.startswith("[")]
    eq(seq, ["أ", "ب", "ج", "أ", "0", "1", "2", "ب", "صح", "0",
             "ج", "1", "أ", "0", "ب", "غلط", "غلط", "ب"])
    assert "[تنقل: ب]" in lines and "[رجوع: ب]" in lines, lines
    assert "[تنقل بدون رجوع: ج]" in lines, lines
    assert lines.count("[مفيش صفحة اسمها مش_موجودة]") == 2, lines
check("مفسر: تنقل/ارجع/ارجع_لـ/بدون_رجوع/عمق/مسح المكدس", _navigation)


def _nav_errors():
    run_err("متغير س = الصفحة_الحالية(1)", "الصفحة_الحالية")
    run_err("متغير س = ارجع_لـ()", "ارجع_لـ")
    run_err("متغير س = امسح_مكدس_التنقل(1)", "امسح_مكدس_التنقل")
check("مفسر: أخطاء عدد قيم التنقل", _nav_errors)


# ---------- وصول + ألوان نظام + وضع ليلي ----------
def _a11y_dark():
    out = run("""
متغير عرض = نص_عرض("نص")
وصف_وصول(عرض, "وصف لقارئ الشاشة")
عنوان_وصول(عرض)
اطبع عرض["__description"]
اطبع عرض["__heading"]
اطبع يدعم_ألوان_النظام()
اطبع الوضع_الداكن()
اطبع بدل_الوضع_الليلي()
اطبع الوضع_الداكن()
اطبع بدل_الوضع_الليلي()
اطبع الوضع_الداكن()
بدل_السمة("calm-dark")
اطبع السمة_الحالية()
اطبع الوضع_الداكن()
""")
    lines = [l for l in out.split("\n") if l]
    assert "[وصف وصول: وصف لقارئ الشاشة]" in lines, lines
    assert "[عنوان وصول]" in lines, lines
    seq = [l for l in lines if not l.startswith("[")]
    eq(seq, ["وصف لقارئ الشاشة", "صح", "غلط", "غلط", "calm-dark", "صح",
             "calm-light", "غلط", "calm-dark", "صح"])
    run_err('متغير ع = نص_عرض("ن")\nوصف_وصول(ع)', "وصف_وصول")
    run_err("متغير س = الوضع_الداكن(1)", "الوضع_الداكن")
check("مفسر: وصف/عنوان وصول + ألوان نظام + وضع ليلي", _a11y_dark)


def _showcase_runs():
    out = io.StringIO()
    Interpreter(out=out).run_file(os.path.join(ROOT, "examples", "showcase"))
    text = out.getvalue()
    for needle in ("[صفحة: الرئيسية]", "[صفحة: القائمة]",
                   "[صفحة: الإعدادات]", "[منطقة تفاعلية]",
                   "[قائمة معاد تدويرها: 200 عنصر]",
                   "[شريط تنقل: الرئيسية | القائمة | الإعدادات]"):
        assert needle in text, needle
check("مفسر: مثال showcase بيشتغل كامل", _showcase_runs)


# ---------- 3) استيراد مجهول بيعدد كل المكتبات ----------
def _unknown_module_lists_all():
    msg = run_err("استورد مكتبة_وهمية", "مكتبة_وهمية")
    for mod in STDLIB_MODULES:
        assert mod in msg, f"{mod} مش في رسالة الخطأ: {msg}"
    # الفحص الدلالي (مسار البناء) بيعدد الكل برضه
    errors = analyze(Parser(tokenize("استورد مكتبة_وهمية")).parse())
    assert errors, "الفحص الدلالي لازم يبلغ عن الاستيراد المجهول"
    for mod in STDLIB_MODULES:
        assert mod in str(errors[0]), mod
    # والأسماء الإنجليزية البديلة شغالة
    out = run('استورد json\nاطبع حلل_جيسون("{\\"أ\\": 1}")["أ"]')
    eq(out.strip(), "1")
check("استيراد مجهول: الخطأ بيعدد كل المكتبات", _unknown_module_lists_all)


# ---------- 2) مكتبة 1.0 في توليد الكود ----------
STD_SRC = """
استورد جيسون
استورد تعبيرات
استورد تشفير
استورد وقت
استورد شبكة
تطبيق "تجربة مكتبة" {
    متغير ق = حلل_جيسون("{\\"اسم\\": \\"مصطفى\\", \\"قيم\\": [1, 2]}")
    متغير ن = الى_جيسون(ق, صح)
    متغير ه = هل_جيسون(ن)
    متغير قيمة = قيمة_جيسون(ق, "قيم.1", 0)
    متغير مطابقة = ابحث_بنمط("[0-9]+", "رقم 42")
    متغير هل_طابق = طابق_نمط("[0-9]+", "42")
    متغير كل = كل_المطابقات("[0-9]+", "1 و 2")
    متغير مستبدل = استبدل_بنمط("[0-9]", "1-2", "x", 1)
    متغير مقسم = قسم_بنمط(",", "أ,ب")
    متغير بصمة_النص = بصمة(ن)
    متغير توقيع_النص = توقيع("مفتاح", ن)
    متغير مقارنة = قارن_بصمة(بصمة_النص, بصمة_النص)
    متغير مشفر = الى_اساس64("أهلا")
    متغير مفكوك = من_اساس64(مشفر)
    متغير رمز = رمز_عشوائي(8)
    متغير معرف = معرف_فريد()
    متغير طابع = طابع_زمني()
    متغير تاريخ_الطابع = تاريخ_من_طابع(طابع)
    متغير منسق = نسق_طابع(طابع)
    متغير محلل = حلل_تاريخ("2026-12-23")
    متغير رابط = ابن_رابط("https://example.com", {"q": "أهلا"})
    متغير أجزاء = حلل_رابط(رابط)
    متغير مشفر_رابط = شفر_رابط("أهلا عالم")
    متغير مفكوك_رابط = فك_رابط(مشفر_رابط)
    زر "اجلب" {
        متغير رد = طلب_ويب("GET", "https://example.com")
        متغير بيانات = اجلب_جيسون("https://example.com/data.json")
        متغير مرسل = ارسل_جيسون("https://example.com", ق)
    }
    عنوان ن
}
"""


def _stdlib_codegen():
    java, _name, perms = transpile(STD_SRC)
    for needle in ("import com.sahl.runtime.SahlStd;",
                   "SahlStd.jsonParse(", "SahlStd.jsonStringify(",
                   "SahlStd.jsonIs(", "SahlStd.jsonGet(",
                   "SahlStd.regexSearch(", "SahlStd.regexMatch(",
                   "SahlStd.regexFindall(", "SahlStd.regexReplace(",
                   "SahlStd.regexSplit(", "SahlAndroid.biometricOrHash(",
                   "SahlStd.hmacSign(", "SahlStd.hashEquals(",
                   "SahlStd.base64Encode(", "SahlStd.base64Decode(",
                   "SahlStd.randomToken(", "SahlStd.uuid(",
                   "SahlStd.timestamp(", "SahlStd.fromTimestamp(",
                   "SahlStd.formatTimestamp(", "SahlStd.parseDate(",
                   "SahlStd.buildUrl(", "SahlStd.parseUrl(",
                   "SahlStd.urlEncode(", "SahlStd.urlDecode(",
                   "SahlStd.httpRequest(", "SahlStd.httpGetJson(",
                   "SahlStd.httpPostJson("):
        assert needle in java, needle
    assert "android.permission.INTERNET" in perms, perms
check("كودجن: مكتبة 1.0 كلها على SahlStd + صلاحية انترنت", _stdlib_codegen)


def _stdlib_codegen_errors():
    for src, needle in (
            ('تطبيق "ت" { متغير س = حلل_جيسون() }', "حلل_جيسون"),
            ('تطبيق "ت" { متغير س = الى_جيسون(1, 2, 3) }', "الى_جيسون"),
            ('تطبيق "ت" { متغير س = بصمة("أ", "ب", "ج", "د") }', "بصمة"),
            ('تطبيق "ت" { متغير س = معرف_فريد(1) }', "معرف_فريد"),
            ('تطبيق "ت" { متغير س = طلب_ويب("GET") }', "طلب_ويب"),
            ('تطبيق "ت" { متغير س = ابحث_بنمط("[0-9]") }', "ابحث_بنمط")):
        try:
            transpile(src)
        except SahlError as e:
            assert needle in str(e), (src, e)
        else:
            raise AssertionError(f"كان لازم يرمي SahlError: {src}")
check("كودجن: أخطاء عدد قيم مكتبة 1.0", _stdlib_codegen_errors)


def _parity_tables():
    # كل دالة مكتبة 1.0 في المفسر ليها ربط كودجن (والعكس للأسماء الجديدة)
    mods = make_modules()
    for mod in ("جيسون", "تعبيرات", "تشفير", "شبكة"):
        for name in mods[mod]:
            assert name in STD_ARITY, f"{mod}.{name} مش مربوطة في الكودجن"
            assert name in BUILTINS, name
    for name in ("ساعة", "دقيقة", "ثانية", "طابع_زمني", "تاريخ_من_طابع",
                 "نسق_طابع", "حلل_تاريخ", "اضف_ثواني", "اضف_ايام_لطابع",
                 "فرق_طابعين"):
        assert name in mods["وقت"] and name in STD_ARITY, name
    # وكل دالة واجهة 1.0 في الكودجن موجودة في المفسر
    interp = Interpreter(out=io.StringIO())
    for name in list(UI_ARITY) + ["منطقة_تفاعلية", "reactive_region",
                                  "قائمة_معاد_تدويرها", "recycling_list"]:
        assert name in interp.globals.vars, f"{name} مش في المفسر"
    # runtime SahlStd موجود وبيتنسخ مع كل APK (مجلد runtime كله)
    runtime = open(os.path.join(ROOT, "runtime/com/sahl/runtime/SahlStd.java"),
                   encoding="utf-8").read()
    for needle in ("class SahlStd", "jsonParse", "jsonStringify",
                   "regexSearch", "hashText", "base64Encode", "uuid",
                   "httpRequest", "نص جيسون غلط"):
        assert needle in runtime, needle
check("تكافؤ: جداول المفسر/الكودجن/runtime متطابقة", _parity_tables)


# ---------- بناء APK صغير بجيسون + التحقق من dex ----------
def _apk_json_proof():
    javac, _keytool, sdk = find_toolchain()
    android_jar = os.path.join(sdk, "platforms", "android-34", "android.jar")
    if not (os.path.exists(javac) and os.path.exists(android_jar)):
        print("    (تخطي: مفيش toolchain أندرويد هنا)")
        return
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "src"))
        with open(os.path.join(tmp, "sahl.json"), "w", encoding="utf-8") as f:
            json.dump({"name": "إثبات جيسون", "package": "com.mostafa.jsonproof",
                       "entry": "src/main.sahl", "version": "1.0.0",
                       "theme": "calm-light"}, f, ensure_ascii=False)
        with open(os.path.join(tmp, "src", "main.sahl"), "w",
                  encoding="utf-8") as f:
            f.write(STD_SRC)
        apk = os.path.join(tmp, "json-proof.apk")
        out_apk, size, _name = build_apk(tmp, apk)
        assert os.path.isfile(out_apk) and size > 0
        with zipfile.ZipFile(out_apk) as z:
            dex_names = [n for n in z.namelist()
                         if n.startswith("classes") and n.endswith(".dex")]
            assert dex_names, z.namelist()
            dex = b"".join(z.read(n) for n in dex_names)
            manifest = z.read("AndroidManifest.xml")
        for needle in (b"SahlStd", b"jsonParse", b"jsonStringify",
                       b"hashText", b"regexSearch", b"base64Encode",
                       b"uuid", b"httpRequest",
                       "نص جيسون غلط".encode("utf-8"),
                       "بصمة".encode("utf-8")):
            assert needle in dex, needle
        # صلاحية الانترنت في المانيفست الثنائي (UTF-16 غالباً)
        assert (b"android.permission.INTERNET" in manifest
                or "android.permission.INTERNET".encode("utf-16-le")
                in manifest), "INTERNET مش في المانيفست"
        # المصدر المولد بيستخدم SahlStd فعلاً
        generated = []
        for dirpath, _dirs, files in os.walk(os.path.join(tmp, "build")):
            for fn in files:
                if fn == "MainActivity.java":
                    generated.append(open(os.path.join(dirpath, fn),
                                          encoding="utf-8").read())
        assert generated and "SahlStd.jsonParse(" in generated[0]
        print(f"    (APK إثبات: {size / 1024:.0f}KB، dex فيه SahlStd)")
check("APK: بناء بجيسون/تشفير/تعبيرات/شبكة والتحقق من dex", _apk_json_proof)


if __name__ == "__main__":
    print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
    sys.exit(1 if failed else 0)
