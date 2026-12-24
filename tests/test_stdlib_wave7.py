#!/usr/bin/env python3
# اختبارات wave7: تقويم عربي، ملفات خاصة بالتطبيق، CSV/XML/ZIP،
# صور، PDF، رسوم أغنى، حقن تبعيات، مخزن حالة، تنقل بمعاملات مكتوبة.
# كل منطقة: إيجابي + أخطاء عربية. وبرهان APK (dex) في الآخر.
# شغلها: python3 tests/test_stdlib_wave7.py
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
from sahl_lang.stdlib_registry import (STDLIB_MODULES, canonical_module,  # noqa: E402
                                       is_stdlib_module, make_modules)

ROOT = os.path.join(os.path.dirname(__file__), "..")
passed = failed = 0
_TMP = tempfile.mkdtemp(prefix="sahl-wave7-")
os.environ["SAHL_FILES_DIR"] = _TMP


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


def lines(src):
    return run(src).strip().split("\n")


# ---------- تسجيل الوحدات ----------
def _modules():
    for mod in ("ملفات", "بيانات", "صور", "مستندات", "حقن", "مخزن"):
        assert mod in STDLIB_MODULES and is_stdlib_module(mod), mod
    eq(canonical_module("files"), "ملفات")
    eq(canonical_module("csv"), "بيانات")
    eq(canonical_module("xml"), "بيانات")
    eq(canonical_module("zip"), "بيانات")
    eq(canonical_module("images"), "صور")
    eq(canonical_module("pdf"), "مستندات")
    eq(canonical_module("di"), "حقن")
    eq(canonical_module("store"), "مخزن")
    mods = make_modules()
    for mod in ("ملفات", "بيانات", "صور", "مستندات", "حقن", "مخزن", "وقت"):
        assert mods[mod], mod
    # كل دالة wave7 مربوطة في الكودجن (STD_ARITY + BUILTINS)
    for mod in ("ملفات", "بيانات", "صور", "مستندات", "حقن", "مخزن"):
        for name in mods[mod]:
            assert name in STD_ARITY, f"{mod}.{name} مش في STD_ARITY"
            assert name in BUILTINS, f"{mod}.{name} مش في BUILTINS"
    for name in ("اسم_الشهر", "تاريخ_عربي", "تقويم_شهر", "اضف_شهور",
                 "حساب_العمر", "مدة_عربية"):
        assert name in mods["وقت"] and name in STD_ARITY, name
check("تسجيل وحدات wave7 + ربط كودجن كامل", _modules)


# ---------- تقويم عربي ----------
def _calendar_ok():
    out = lines("""
استورد وقت
اطبع اسم_الشهر(1)
اطبع اسم_الشهر(12)
متغير ط = حلل_تاريخ("2026-12-23 15:04")
اطبع تاريخ_عربي(ط)
اطبع وقت_عربي(ط)
اطبع يوم_الاسبوع_عربي(ط)
اطبع ايام_في_الشهر(2024, 2)
اطبع هل_سنة_كبيسة(2024)
اطبع هل_سنة_كبيسة(2026)
اطبع تقويم_شهر(2026, 2)[0]
اطبع طول(تقويم_شهر(2026, 2))
اطبع نسق_طابع(اضف_شهور(حلل_تاريخ("2026-01-31"), 1), "%Y-%m-%d")
اطبع نسق_طابع(اضف_سنين(حلل_تاريخ("2024-02-29"), 1), "%Y-%m-%d")
اطبع فرق_ايام_بين(حلل_تاريخ("2026-01-01"), حلل_تاريخ("2026-01-31"))
متغير عمر = حساب_العمر(حلل_تاريخ("2000-06-15"), حلل_تاريخ("2026-12-23"))
اطبع عمر["سنين"]
اطبع عمر["شهور"]
اطبع تنسيق_مدة(3725)
اطبع مدة_عربية(3720)
اطبع مدة_عربية(120)
اطبع مدة_عربية(0)
اطبع بداية_اليوم(ط) < ط
""")
    eq(out, ["يناير", "ديسمبر", "الأربعاء 23 ديسمبر 2026", "03:04 مساءً",
              "الأربعاء", "29", "صح", "غلط", "[0، 0، 0، 0، 0، 0، 1]",
              "5", "2026-02-28", "2025-02-28", "30", "26", "6",
              "01:02:05", "ساعة ودقيقتين", "دقيقتين", "صفر ثانية", "صح"])
check("تقويم عربي: أسماء/تقويم شهر/إضافة/عمر/مدة", _calendar_ok)


def _calendar_err():
    run_err("استورد وقت\nاسم_الشهر(13)", "من 1 لـ 12")
    run_err("استورد وقت\nاسم_الشهر(0)", "من 1 لـ 12")
    run_err("استورد وقت\nتقويم_شهر(2026, 13)", "شهر غلط")
    run_err("استورد وقت\nايام_في_الشهر(2026, 0)", "شهر غلط")
    run_err("استورد وقت\nهل_سنة_كبيسة(-5)", "موجبة")
    run_err("استورد وقت\nتنسيق_مدة(-1)", "سالبة")
    run_err("استورد وقت\nمدة_عربية(-60)", "سالبة")
    run_err('استورد وقت\nحساب_العمر(حلل_تاريخ("2030-01-01"), '
            'حلل_تاريخ("2026-01-01"))', "سالب")
    run_err('استورد وقت\nاسم_الشهر("ديسمبر")', "مستنية رقم")
check("تقويم عربي: أخطاء عربية", _calendar_err)


# ---------- ملفات خاصة بالتطبيق ----------
def _files_ok():
    out = lines("""
استورد ملفات
اطبع اكتب_ملف("ملاحظات.txt", "أهلا بالعالم")
اطبع اقرا_ملف("ملاحظات.txt")
ضيف_لملف("ملاحظات.txt", "!")
اطبع اقرا_ملف("ملاحظات.txt")
اطبع هل_ملف_موجود("ملاحظات.txt")
اطبع هل_ملف_موجود("مش_موجود.txt")
اطبع اقرا_ملف("مش_موجود.txt", "افتراضي")
اكتب_ملف("بيانات/يوم.csv", "أ,ب")
اطبع قائمة_ملفات("بيانات")
متغير info = بيانات_ملف("بيانات/يوم.csv")
اطبع info["مجلد"]
اطبع info["الحجم"] > 0
انشئ_مجلد("صور_محفوظة")
انسخ_ملف("ملاحظات.txt", "نسخة.txt")
اطبع اقرا_ملف("نسخة.txt")
انقل_ملف("نسخة.txt", "منقولة.txt")
اطبع هل_ملف_موجود("نسخة.txt")
اطبع اقرا_ملف("منقولة.txt")
اكتب_ملف_ثنائي("ثنائي.bin", "aGVsbG8=")
اطبع اقرا_ملف_ثنائي("ثنائي.bin")
اطبع امسح_ملف("منقولة.txt")
اطبع امسح_ملف("منقولة.txt")
اطبع طول(مجلد_الملفات()) > 0
""")
    eq(out, ["صح", "أهلا بالعالم", "أهلا بالعالم!", "صح", "غلط",
             "افتراضي", "[يوم.csv]", "غلط", "صح", "أهلا بالعالم!",
             "غلط", "أهلا بالعالم!", "aGVsbG8=", "صح", "غلط", "صح"])
    # الملف فعلاً على القرص جوه مجلد التطبيق الخاص
    assert os.path.isfile(os.path.join(_TMP, "ملاحظات.txt"))
check("ملفات: كتابة/قراءة/إضافة/نسخ/نقل/ثنائي/مسح", _files_ok)


def _files_err():
    run_err('استورد ملفات\nاقرا_ملف("مش_موجود_أبدا.txt")', "مش موجود")
    run_err('استورد ملفات\nاكتب_ملف("../هروب.txt", "س")', "بيهرب")
    run_err('استورد ملفات\nاكتب_ملف("/tmp/مطلق.txt", "س")', "مطلق مرفوض")
    run_err('استورد ملفات\nاقرا_ملف("../../etc/passwd")', "بيهرب")
    run_err('استورد ملفات\nاكتب_ملف("", "س")', "مش فاضي")
    run_err('استورد ملفات\nانشئ_مجلد("ملاحظات.txt")', "ملف موجود")
    run_err('استورد ملفات\nاكتب_ملف_ثنائي("س.bin", "مش base64!!")',
            "أساس64")
    run_err('استورد ملفات\nقائمة_ملفات("ملاحظات.txt")', "ملف مش مجلد")
    assert not os.path.exists(os.path.join(_TMP, "..", "هروب.txt"))
check("ملفات: هروب/مطلق/غير موجود أخطاء عربية", _files_err)


# ---------- CSV ----------
def _csv_ok():
    out = [ln for ln in lines('''
استورد بيانات
متغير صفوف = حلل_csv("الاسم,العمر,المدينة\\nمصطفى,19,القاهرة\\nسارة,25,الجيزة")
اطبع طول(صفوف)
اطبع صفوف[0]["الاسم"]
اطبع صفوف[1]["المدينة"]
اطبع رقم(صفوف[0]["العمر"]) + 1
متغير مقتبس = حلل_csv("أ,ب\\n\\"فيه, فاصلة\\",2")
اطبع مقتبس[0]["أ"]
متغير نص = الى_csv([{"الاسم": "مصطفى", "العمر": 19}, {"الاسم": "سارة", "العمر": 25}])
اطبع حلل_csv(نص)[1]["الاسم"]
اطبع الى_csv([["أ", "ب"], [1, 2]], ";")
اطبع طول(حلل_csv(""))
''') if ln]
    eq(out[0], "2")
    eq(out[1], "مصطفى")
    eq(out[2], "الجيزة")
    eq(out[3], "20")
    eq(out[4], "فيه, فاصلة")
    eq(out[5], "سارة")
    eq(out[6], "أ;ب")
    eq(out[7], "1;2")
    eq(out[8], "0")
check("CSV: تحليل/اقتباس/تحويل ذهاب وعودة/فاصل", _csv_ok)


def _csv_err():
    run_err('استورد بيانات\nحلل_csv("أ,ب\\n1")', "سطر CSV رقم 2")
    run_err('استورد بيانات\nحلل_csv("أ,أ\\n1,2")', "مكررة")
    run_err('استورد بيانات\nحلل_csv("أ", ",,")', "حرف واحد")
    run_err('استورد بيانات\nالى_csv("مش قائمة")', "قائمة صفوف")
    run_err('استورد بيانات\nالى_csv([[1, 2], [3]])', "صف CSV رقم 2")
    run_err('استورد بيانات\nالى_csv([{"أ": 1}, [2]])', "كلها قواميس")
check("CSV: أخطاء عربية", _csv_err)


# ---------- XML ----------
def _xml_ok():
    out = lines('''
استورد بيانات
متغير جذر = حلل_xml("<مكتبة><كتاب سعر=\\"50\\">سهل</كتاب><كتاب>بايثون</كتاب></مكتبة>")
اطبع جذر["الوسم"]
اطبع طول(جذر["الابناء"])
اطبع جذر["الابناء"][0]["النص"]
اطبع جذر["الابناء"][0]["الخصائص"]["سعر"]
متغير نص = الى_xml(جذر)
اطبع حلل_xml(نص)["الابناء"][1]["النص"]
اطبع الى_xml({"جذر": {"ابن": "قيمة & <خاصة>"}})
''')
    eq(out[:5], ["مكتبة", "2", "سهل", "50", "بايثون"])
    assert "&amp;" in out[6] and "&lt;خاصة&gt;" in out[6], out
check("XML: تحليل/خصائص/تحويل/تهريب", _xml_ok)


def _xml_err():
    run_err('استورد بيانات\nحلل_xml("<جذر><ابن></جذر>")', "XML غلط")
    run_err('استورد بيانات\nحلل_xml("<!DOCTYPE x [<!ENTITY e \\"v\\">]><x/>")',
            "DOCTYPE")
    run_err('استورد بيانات\nحلل_xml("مش xml")', "XML غلط")
    run_err('استورد بيانات\nالى_xml({"أ": 1, "ب": 2})', "مفتاح جذر واحد")
    run_err('استورد بيانات\nالى_xml("نص")', "قاموس")
check("XML: أخطاء + رفض DOCTYPE/XXE", _xml_err)


# ---------- ZIP ----------
def _zip_ok():
    out = lines("""
استورد ملفات
استورد بيانات
اكتب_ملف("أرشيف/واحد.txt", "محتوى واحد")
اكتب_ملف("أرشيف/اتنين.txt", "محتوى اتنين")
متغير حجم = اضغط_ملفات("نسخة.zip", ["أرشيف/واحد.txt", "أرشيف/اتنين.txt"])
اطبع حجم > 0
اطبع قائمة_مضغوط("نسخة.zip")
اطبع اقرا_من_مضغوط("نسخة.zip", "أرشيف/واحد.txt")
متغير مستخرج = فك_ضغط("نسخة.zip", "مستخرج")
اطبع طول(مستخرج)
اطبع اقرا_ملف("مستخرج/أرشيف/اتنين.txt")
""")
    eq(out[0], "صح")
    assert "واحد.txt" in out[1] and "اتنين.txt" in out[1], out
    eq(out[2], "محتوى واحد")
    eq(out[3], "2")
    eq(out[4], "محتوى اتنين")
check("ZIP: ضغط/قائمة/قراءة/فك ضغط", _zip_ok)


def _zip_err():
    run_err('استورد بيانات\nاضغط_ملفات("س.zip", [])', "مش فاضية")
    run_err('استورد بيانات\nاضغط_ملفات("س.zip", ["مش_موجود.txt"])',
            "مش موجود")
    run_err('استورد بيانات\nقائمة_مضغوط("مش_موجود.zip")', "مش موجود")
    run_err('استورد ملفات\nاستورد بيانات\nاكتب_ملف("مشzip.zip", "نص")\n'
            'قائمة_مضغوط("مشzip.zip")', "مش ملف ZIP")
    run_err('استورد بيانات\nاقرا_من_مضغوط("نسخة.zip", "وهمي.txt")',
            "مفيش")
    # zip-slip: أرشيف خبيث فيه ../ لازم يترفض عند الفك
    evil = os.path.join(_TMP, "خبيث.zip")
    with zipfile.ZipFile(evil, "w") as z:
        z.writestr("../هروب.txt", "شر")
    run_err('استورد بيانات\nفك_ضغط("خبيث.zip", "مستخرج2")', "zip-slip")
    assert not os.path.exists(os.path.join(_TMP, "هروب.txt"))
check("ZIP: أخطاء + رفض zip-slip", _zip_err)


# ---------- صور ----------
def _make_png():
    # PNG 4x2 أحمر/أزرق بمحرك سهل المدمج نفسه (من غير Pillow في الاختبار)
    from sahl_lang.stdlib_wave7 import _png_encode, _write_bytes
    px = bytearray()
    for y in range(2):
        for x in range(4):
            px += bytes((255, 0, 0, 255)) if x < 2 else bytes((0, 0, 255, 255))
    _write_bytes("صورة.png", _png_encode(4, 2, px), "اختبار", 1)


def _images_ok():
    _make_png()
    out = lines("""
استورد صور
متغير info = معلومات_صورة("صورة.png")
اطبع info["عرض"]
اطبع info["طول"]
اطبع info["صيغة"]
متغير صغرت = غير_حجم_صورة("صورة.png", "صغيرة.png", 2, 1)
اطبع صغرت["عرض"]
اطبع معلومات_صورة("صغيرة.png")["طول"]
متغير مقصوصة = قص_صورة("صورة.png", "مقصوصة.png", 2, 0, 2, 2)
اطبع مقصوصة["عرض"]
متغير مصغرة = صورة_مصغرة("صورة.png", "مصغرة.png", 2)
اطبع مصغرة["عرض"]
اطبع مصغرة["طول"]
متغير مدورة = دور_صورة("صورة.png", "مدورة.png", 90)
اطبع مدورة["عرض"]
اطبع مدورة["طول"]
""")
    eq(out, ["4", "2", "png", "2", "1", "2", "2", "1", "2", "4"])
    for name in ("صغيرة.png", "مقصوصة.png", "مصغرة.png", "مدورة.png"):
        assert os.path.getsize(os.path.join(_TMP, name)) > 0, name
check("صور: معلومات/حجم/قص/مصغرة/تدوير", _images_ok)


def _images_err():
    run_err('استورد صور\nمعلومات_صورة("مش_موجودة.png")', "مش موجود")
    run_err('استورد صور\nغير_حجم_صورة("صورة.png", "س.png", 0, 10)',
            "أبعاد الصورة")
    run_err('استورد صور\nقص_صورة("صورة.png", "س.png", 3, 0, 2, 2)',
            "بره الصورة")
    run_err('استورد صور\nدور_صورة("صورة.png", "س.png", 45)',
            "مضاعفات 90")
    run_err('استورد ملفات\nاستورد صور\nاكتب_ملف("مش_صورة.png", "نص")\n'
            'معلومات_صورة("مش_صورة.png")', "مش صورة")
check("صور: أخطاء عربية", _images_err)


# ---------- PDF ----------
def _pdf_ok():
    out = lines("""
استورد مستندات
متغير حجم = انشئ_pdf("تقرير.pdf", "تقرير المصروفات", ["الأكل 500 جنيه", "المواصلات 200 جنيه", "المجموع 700 جنيه"])
اطبع حجم > 500
متغير كبير = انشئ_pdf("طويل.pdf", "عنوان", "سطر\\n" * 1)
اطبع كبير > 0
""")
    eq(out, ["صح", "صح"])
    data = open(os.path.join(_TMP, "تقرير.pdf"), "rb").read()
    assert data.startswith(b"%PDF-1.4"), data[:20]
    assert b"%%EOF" in data and b"/Type /Catalog" in data
check("PDF: إنشاء عربي سليم البنية", _pdf_ok)


def _pdf_err():
    run_err('استورد مستندات\nانشئ_pdf("تقرير.txt", "ع", ["س"])', ".pdf")
    run_err('استورد مستندات\nانشئ_pdf("س.pdf", "ع", 5)', "قائمة سطور")
    run_err('استورد مستندات\nانشئ_pdf("س.pdf", 5, ["س"])', "مستنية نص")
check("PDF: أخطاء عربية", _pdf_err)


# ---------- رسوم أغنى ----------
def _charts_ok():
    out = lines("""
استورد بيانات
متغير صفوف = بيانات_رسم([30, 70], ["أكل", "سكن"])
اطبع صفوف[0]["تسمية"]
اطبع صفوف[0]["نسبة"]
اطبع صفوف[1]["نسبة"]
متغير ر = رسم_بياني("دائري", [30, 70], ["أكل", "سكن"], "المصروفات")
اطبع ر["__title"]
اطبع ر["__labels"]
حدث_رسم(ر, [1, 3], ["س", "ص"])
اطبع ر["__values"]
اطبع ر["__labels"]
متغير خط = رسم_بياني("خط", [5, 9, 4], ["يناير", "فبراير", "مارس"])
اطبع خط["__chart"]
متغير أعمدة = رسم_بياني("أعمدة", [3, 7])
اطبع أعمدة["__labels"]
""")
    eq(out, ["أكل", "30", "70", "المصروفات", "[أكل، سكن]",
             "[1، 3]", "[س، ص]", "خط", "[]"])
check("رسوم: بيانات_رسم/تسميات/عنوان/تحديث", _charts_ok)


def _charts_err():
    run_err('رسم_بياني("دائري", [1, -2])', "سالبة")
    run_err('رسم_بياني("دائري", [0, 0])', "صفر")
    run_err('رسم_بياني("وهمي", [1, 2])', "مش معروف")
    run_err('رسم_بياني("خط", [1, 2], ["واحدة"])', "بنفس عدد القيم")
    run_err('رسم_بياني("خط", [])', "مش فاضية")
    run_err('رسم_بياني("خط", ["نص"])', "أرقام")
    run_err('حدث_رسم("مش رسم", [1])', "رسم_بياني")
    run_err('استورد بيانات\nبيانات_رسم([1, 2], ["واحدة"])',
            "بنفس عدد القيم")
check("رسوم: أخطاء عربية", _charts_err)


# ---------- حقن تبعيات ----------
def _di_ok():
    out = lines("""
استورد حقن
متغير عداد = [0]
سجل_خدمة("قاعدة", دالة() { عداد[0] = عداد[0] + 1
    رجع {"رقم": عداد[0]} })
متغير أ = احصل_خدمة("قاعدة")
متغير ب = احصل_خدمة("قاعدة")
اطبع أ["رقم"]
اطبع ب["رقم"]
اطبع عداد[0]
سجل_خدمة("جديدة_كل_مرة", دالة() { عداد[0] = عداد[0] + 1
    رجع عداد[0] }, غلط)
اطبع احصل_خدمة("جديدة_كل_مرة")
اطبع احصل_خدمة("جديدة_كل_مرة")
سجل_خدمة("ثابتة", 42)
اطبع احصل_خدمة("ثابتة")
سجل_خدمة("خدمة_أ", دالة() { رجع احصل_خدمة("قاعدة")["رقم"] + 100 })
اطبع احصل_خدمة("خدمة_أ")
اطبع هل_خدمة("قاعدة")
اطبع خدمات_مسجلة()
اطبع امسح_خدمة("ثابتة")
اطبع هل_خدمة("ثابتة")
امسح_الخدمات()
اطبع خدمات_مسجلة()
""")
    eq(out, ["1", "1", "1", "2", "3", "42", "101", "صح",
             "[ثابتة، جديدة_كل_مرة، خدمة_أ، قاعدة]", "صح", "غلط", "[]"])
check("حقن: مفرد/عابر/قيمة/اعتماد متسلسل/مسح", _di_ok)


def _di_err():
    run_err('استورد حقن\nاحصل_خدمة("وهمية")', "مش مسجلة")
    run_err('استورد حقن\nسجل_خدمة("", 1)', "فاضي")
    run_err('استورد حقن\nسجل_خدمة("س", 1, "مش منطقي")', "خيارات")
    run_err("""
استورد حقن
سجل_خدمة("أ", دالة() { رجع احصل_خدمة("ب") })
سجل_خدمة("ب", دالة() { رجع احصل_خدمة("أ") })
احصل_خدمة("أ")
""", "اعتماد دائري")
check("حقن: أخطاء + اعتماد دائري", _di_err)


# ---------- مخزن حالة ----------
def _store_ok():
    out = lines("""
استورد مخزن
متغير مخزن = انشئ_مخزن({"عداد": 0, "اسم": "مصطفى"})
اطبع قيمة_مخزن(مخزن, "اسم")
اطبع قيمة_مخزن(مخزن, "مش_موجود", "افتراضي")
متغير سجل = []
متغير اشتراك = اشترك_مخزن(مخزن, دالة(مفتاح، قيمة، لقطة) {
    ضيف(سجل, مفتاح + "=" + نص(قيمة))
})
عين_مخزن(مخزن, "عداد", 1)
عين_مخزن(مخزن, "عداد", 1)
حدث_مخزن(مخزن, {"عداد": 5, "اسم": "سارة"})
اطبع سجل
اطبع حالة_مخزن(مخزن)["عداد"]
اطبع الغ_اشتراك_مخزن(مخزن, اشتراك)
عين_مخزن(مخزن, "عداد", 99)
اطبع طول(سجل)
صفر_مخزن(مخزن)
اطبع قيمة_مخزن(مخزن, "عداد")
اطبع نوع(مخزن)
""")
    eq(out, ["مصطفى", "افتراضي", "[عداد=1، عداد=5، اسم=سارة]", "5",
             "صح", "3", "0", "مخزن"])
check("مخزن: قيمة/تعيين/اشتراك/تحديث/تصفير", _store_ok)


def _store_err():
    run_err('استورد مخزن\nقيمة_مخزن({"أ": 1}, "أ")', "انشئ_مخزن")
    run_err('استورد مخزن\nانشئ_مخزن(5)', "قاموس")
    run_err('استورد مخزن\nمتغير م = انشئ_مخزن()\nاشترك_مخزن(م, 5)',
            "محتاجة دالة")
    run_err('استورد مخزن\nمتغير م = انشئ_مخزن()\nحدث_مخزن(م, 5)',
            "قاموس تحديثات")
check("مخزن: أخطاء عربية", _store_err)


# ---------- تنقل بمعاملات مكتوبة ----------
NAV_SRC = """
تطبيق "ت" {
    صفحة "رئيسية" { عنوان "ر" }
    صفحة "تفاصيل" { عنوان "ت" }
    صفحة "إعدادات" { عنوان "إ" }
}
عرف_مسار("تفاصيل", {"معرف": "رقم", "اسم": "نص؟", "نشط": "منطقي؟"})
"""


def _nav_ok():
    out = lines(NAV_SRC + """
تنقل_مع("تفاصيل", {"معرف": 5, "اسم": "مصطفى"})
اطبع معامل_تنقل("معرف")
اطبع معاملات_التنقل()["اسم"]
اطبع معامل_تنقل("نشط", صح)
تنقل "إعدادات"
اطبع معاملات_التنقل()
ارجع
اطبع الصفحة_الحالية()
اطبع معامل_تنقل("معرف")
ارجع
اطبع الصفحة_الحالية()
اطبع معاملات_التنقل()
""")
    tail = [ln for ln in out if not ln.startswith("[")][3:]
    eq(tail, ["5", "مصطفى", "صح", "{}", "تفاصيل", "5",
              "رئيسية", "{}"])
check("تنقل مكتوب: معاملات/استعادة عند الرجوع/تصفير", _nav_ok)


def _nav_err():
    run_err(NAV_SRC + 'تنقل_مع("تفاصيل", {"اسم": "س"})', "إجباري ناقص")
    run_err(NAV_SRC + 'تنقل_مع("تفاصيل", {"معرف": "نص"})', "لازم يكون رقم")
    run_err(NAV_SRC + 'تنقل_مع("تفاصيل", {"معرف": 1, "زائد": 2})',
            "مش معرف")
    run_err(NAV_SRC + 'تنقل_مع("وهمية", {})', "مفيش صفحة")
    run_err(NAV_SRC + 'تنقل_مع("تفاصيل", 5)', "قاموس معاملات")
    run_err('عرف_مسار("س", {"أ": "نوع_وهمي"})', "مش معروف")
    run_err('عرف_مسار("س", 5)', "قاموس أنواع")
check("تنقل مكتوب: أخطاء نوع/ناقص/زائد", _nav_err)


# ---------- كودجن ----------
WAVE7_SRC = """
استورد وقت
استورد ملفات
استورد بيانات
استورد صور
استورد مستندات
استورد حقن
استورد مخزن
تطبيق "إثبات wave7" {
    صفحة "رئيسية" {
        عنوان تاريخ_عربي()
        متغير ر = رسم_بياني("دائري", [30, 70], ["أكل", "سكن"], "المصروفات")
        زر "شغل" {
            اكتب_ملف("أ.txt", اقرا_ملف("ب.txt", "افتراضي"))
            متغير صفوف = حلل_csv("أ,ب\\n1,2")
            متغير نص_جدول = الى_csv(صفوف)
            متغير جذر = حلل_xml("<جذر><ابن>1</ابن></جذر>")
            متغير نص_اكس = الى_xml(جذر)
            متغير حجم_ضغط = اضغط_ملفات("أ.zip", ["أ.txt"])
            متغير قائمة = قائمة_مضغوط("أ.zip")
            متغير محتوى = اقرا_من_مضغوط("أ.zip", "أ.txt")
            متغير مستخرج = فك_ضغط("أ.zip", "مستخرج")
            متغير بيانات_الرسم = بيانات_رسم([1, 3], ["أ", "ب"])
            متغير معلومات = معلومات_صورة("ص.png")
            متغير مصغرة = صورة_مصغرة("ص.png", "ص2.png", 100)
            متغير حجم_جديد = غير_حجم_صورة("ص.png", "ص3.png", 50, 50)
            متغير مقصوصة = قص_صورة("ص.png", "ص4.png", 0, 0, 10, 10)
            متغير مدورة = دور_صورة("ص.png", "ص5.png", 90)
            متغير حجم_pdf = انشئ_pdf("ت.pdf", "عنوان", ["سطر"])
            سجل_خدمة("خدمة", دالة() { رجع 42 })
            متغير خدمة = احصل_خدمة("خدمة")
            متغير مخزن = انشئ_مخزن({"عداد": 0})
            عين_مخزن(مخزن, "عداد", 1)
            متغير قيمة = قيمة_مخزن(مخزن, "عداد")
            حدث_رسم(ر, [1, 3], ["س", "ص"])
        }
    }
    صفحة "تفاصيل" { عنوان "تفاصيل" }
    عرف_مسار("تفاصيل", {"معرف": "رقم"})
    زر "افتح" { تنقل_مع("تفاصيل", {"معرف": معامل_تنقل("معرف", 1)}) }
}
"""


def _codegen():
    java, _name, _perms = transpile(WAVE7_SRC)
    for needle in ("SahlStd.writeFile(", "SahlStd.readFile(",
                   "SahlStd.parseCsv(", "SahlStd.toCsv(",
                   "SahlStd.parseXml(", "SahlStd.toXml(",
                   "SahlStd.zipFiles(", "SahlStd.unzipFiles(",
                   "SahlStd.zipList(", "SahlStd.zipRead(",
                   "SahlStd.chartData(", "SahlStd.imageInfo(",
                   "SahlStd.resizeImage(", "SahlStd.cropImage(",
                   "SahlStd.thumbnailImage(", "SahlStd.rotateImage(",
                   "SahlStd.createPdf(", "SahlWave27.registerService(",
                   "SahlWave27.getService(", "SahlStd.createStore(",
                   "SahlStd.storeSet(", "SahlStd.storeGet(",
                   "SahlStd.arabicDate(", "SahlMedia.chart(",
                   "SahlMedia.setChartValues(", "SahlUI.defineRoute(",
                   "SahlUI.navigateWith(", "SahlUI.navArg("):
        assert needle in java, needle
    # أخطاء عدد قيم في الكودجن
    for src, needle in (
            ('تطبيق "ت" { متغير س = اكتب_ملف("أ") }', "اكتب_ملف"),
            ('تطبيق "ت" { متغير س = حلل_csv() }', "حلل_csv"),
            ('تطبيق "ت" { متغير س = انشئ_pdf("أ.pdf", "ع") }', "انشئ_pdf"),
            ('تطبيق "ت" { متغير س = تنقل_مع() }', "تنقل_مع"),
            ('تطبيق "ت" { متغير س = رسم_بياني("خط") }', "رسم_بياني")):
        try:
            transpile(src)
        except SahlError as e:
            assert needle in str(e), (src, e)
        else:
            raise AssertionError(f"كان لازم يرمي: {src}")
    # runtime فيه التنفيذ الحقيقي
    runtime = open(os.path.join(
        ROOT, "runtime/com/sahl/runtime/SahlStd.java"),
        encoding="utf-8").read()
    for needle in ("getFilesDir", "PdfDocument", "BitmapFactory",
                   "createScaledBitmap", "ZipOutputStream",
                   "XmlPullParser", "اعتماد دائري", "بيهرب بره"):
        assert needle in runtime, needle
    media = open(os.path.join(
        ROOT, "runtime/com/sahl/runtime/SahlMedia.java"),
        encoding="utf-8").read()
    assert "labels" in media and "drawArc" in media
    ui = open(os.path.join(ROOT, "runtime/com/sahl/runtime/SahlUI.java"),
              encoding="utf-8").read()
    assert "navigateWith" in ui and "defineRoute" in ui
check("كودجن wave7 + runtime حقيقي (Bitmap/PdfDocument/Zip)", _codegen)


# ---------- برهان APK ----------
def _apk_proof():
    javac, _keytool, sdk = find_toolchain()
    android_jar = os.path.join(sdk, "platforms", "android-34",
                               "android.jar")
    if not (os.path.exists(javac) and os.path.exists(android_jar)):
        print("    (تخطي: مفيش toolchain أندرويد هنا)")
        return
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "src"))
        with open(os.path.join(tmp, "sahl.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"name": "إثبات wave7",
                       "package": "com.mostafa.wave7proof",
                       "entry": "src/main.sahl", "version": "1.0.0",
                       "theme": "calm-light"}, f, ensure_ascii=False)
        with open(os.path.join(tmp, "src", "main.sahl"), "w",
                  encoding="utf-8") as f:
            f.write(WAVE7_SRC)
        apk = os.path.join(tmp, "wave7-proof.apk")
        out_apk, size, _name = build_apk(tmp, apk)
        assert os.path.isfile(out_apk) and size > 0
        with zipfile.ZipFile(out_apk) as z:
            dex_names = [n for n in z.namelist()
                         if n.startswith("classes") and n.endswith(".dex")]
            assert dex_names, z.namelist()
            dex = b"".join(z.read(n) for n in dex_names)
        for needle in (b"SahlStd", b"writeFile", b"readFile",
                       b"parseCsv", b"toCsv", b"parseXml", b"toXml",
                       b"zipFiles", b"unzipFiles", b"chartData",
                       b"imageInfo", b"resizeImage", b"cropImage",
                       b"createPdf", b"registerService", b"getService",
                       b"createStore", b"storeSet", b"arabicDate",
                       b"navigateWith", b"defineRoute", b"navArg",
                       b"setChartValues", b"PdfDocument",
                       "بيهرب بره مجلد التطبيق".encode("utf-8"),
                       "اعتماد دائري".encode("utf-8"),
                       "معامل تنقل إجباري ناقص".encode("utf-8")):
            assert needle in dex, needle
        print(f"    (APK إثبات wave7: {size / 1024:.0f}KB، dex فيه الكل)")
check("APK: بناء wave7 والتحقق من dex", _apk_proof)


print(f"\n{passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
