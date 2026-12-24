#!/usr/bin/env python3
# اختبارات موجة 15 (واجهة غنية): نماذج وتحقق/مكونات اختيار/حالات/
# قوائم غنية/حركة وانتقال/سمة مخصصة/وصفات زجاج/خطوط.
# واجهات سهل الموثقة (لدليل الوكلاء AGENTS):
#   حقل_موسوم("الاسم"، "تلميح"؟، {"مساعدة": "..."، "سري": صح}؟)
#   قيمة_حقل_موسوم/عين_قيمة_موسوم/عين_خطأ_حقل/امسح_خطأ_حقل/خطأ_حقل
#   تحقق_قيمة(قيمة، ["مطلوب"، "بريد"، "موبايل_مصري"، "طول_أدنى:3"...])
#   تحقق_نموذج({حقل: [قيمة، [قواعد]]}) -> أخطاء بس
#   اختيار_مقسم/تقييم_نجوم/عداد_كمية/منزلق/مربع_اختيار/اختيار_واحد/
#   قائمة_منسدلة/رقائق_اختيار + قيمة_*/عين_* ونداء راجع عند التغيير
#   حالة_فارغة/حالة_خطأ/هيكل_تحميل/بطاقة_إحصائية/حلقة_تقدم/خط_زمني/
#   قابل_للطي/معرض_أفقي/قائمة_غنية(+حدث_قائمة_غنية)/عنوان_قسم/
#   مؤشر_خطوات/مجموعة_صور_رمزية/تقدم_مقسم/زر_عائم/ترويسة_صفحة
#   تنبيه_إجراء/حرك_عنصر/حرك_أبناء/انتقال_صفحة/سمة_مخصصة/
#   مواصفة_زجاج("فاتح"|"داكن"|"ملون"|"خفيف")/حجم_خط/تباعد_أسطر/وزن_خط
# حدود صادقة: هيكل التحميل نبض شفافية مش blur، التنبيه شريط داخلي
# مش Snackbar مكتبة، والمفسر بيحتفظ بالحالة وبيعاين نصياً من غير رسم.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.parser import Parser
from sahl_lang.lexer import tokenize
from sahl_lang.semantic import check as semantic_check
from sahl_lang.wave15_ui import (UI_COMPONENTS, glass_preset,
                                 validate_custom_theme, validate_form,
                                 validate_value)

root = os.path.join(os.path.dirname(__file__), "..")
passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn(); passed += 1; print(f"  ✓ {name}")
    except Exception as e:
        failed += 1; print(f"  ✗ {name}: {e}")


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue()


def expect_error(code, needle):
    try:
        run(code)
    except SahlError as e:
        assert needle in str(e), f"{needle!r} مش في {e}"
        return
    raise AssertionError(f"كان لازم خطأ فيه {needle!r}")


# ---------- تحقق نقي ----------
def _validate():
    assert validate_value("", ["مطلوب"]) == "الحقل ده مطلوب"
    assert validate_value("", ["بريد"]) == ""  # اختياري فاضي يعدي
    assert validate_value("a@b.co", ["مطلوب", "بريد"]) == ""
    assert validate_value("غلط", ["بريد"]) == "اكتب بريد إلكتروني سليم"
    assert validate_value("01012345678", ["موبايل_مصري"]) == ""
    assert validate_value("+20 101 234 5678", ["موبايل_مصري"]) == ""
    assert validate_value("01312345678", ["موبايل_مصري"]) != ""
    assert validate_value("12.5", ["رقمي"]) == ""
    assert validate_value("12.5", ["صحيح"]) == "لازم يكون رقم صحيح"
    assert validate_value("abc1", ["يحتوي_رقم", "يحتوي_حرف",
                                   "طول_أدنى:4"]) == ""
    assert validate_value("ab", ["طول_أدنى:4"]) == \
        "لازم يكون 4 حروف على الأقل"
    assert validate_value("abcdef", ["طول_أقصى:4"]) == \
        "لازم يكون 4 حروف على الأكثر"
    assert validate_value("5", ["أدنى:10"]) == "لازم يكون 10 على الأقل"
    assert validate_value("50", ["أقصى:10"]) == "لازم يكون 10 على الأكثر"
    assert validate_value("https://example.com", ["رابط"]) == ""
    assert validate_value("example", ["رابط"]) != ""
    errors = validate_form({"الاسم": ["", ["مطلوب"]],
                            "البريد": ["a@b.co", ["بريد"]]})
    assert errors == {"الاسم": "الحقل ده مطلوب"}, errors
check("تحقق_قيمة/تحقق_نموذج: قواعد ورسائل عربية", _validate)

check("قاعدة تحقق مجهولة خطأ واضح",
      lambda: expect_error('اطبع تحقق_قيمة("س"، ["سحر"])',
                           "قاعدة تحقق مش معروفة"))
check("قاعدة بمعامل ناقص خطأ واضح",
      lambda: expect_error('اطبع تحقق_قيمة("س"، ["طول_أدنى"])',
                           "محتاجة رقم"))


def _presets_theme():
    light = glass_preset("فاتح")
    assert light["شفافية"] == 0.55 and light["حركة"] is True
    assert glass_preset("dark")["لون"] == "#1B1B19"
    assert glass_preset("خفيف")["حركة"] is False
    theme = validate_custom_theme({"accent": "#256b57", "حواف": 999,
                                   "حجم_خط": 2})
    assert theme == {"لون_اساسي": "#256B57", "حواف": 64, "حجم_خط": 1.4}
check("مواصفة_زجاج وسمة_مخصصة: تحقق وتثبيت حدود", _presets_theme)

check("وصفة زجاج مجهولة خطأ",
      lambda: expect_error('اطبع مواصفة_زجاج("نيون")', "وصفة زجاج"))
check("مفتاح سمة مجهول خطأ",
      lambda: expect_error('سمة_مخصصة({"نيون": "#FFFFFF"})',
                           "مفتاح سمة مش معروف"))
check("لون سمة غلط خطأ",
      lambda: expect_error('سمة_مخصصة({"خلفية": "أحمر"})', "#RRGGBB"))


# ---------- مكونات بالمفسر: حالة ونداء راجع ----------
APP = '''
تطبيق "واجهة" {
    انتقال_صفحة("انزلاق")
    سمة_مخصصة({"لون_اساسي": "#256B57", "حواف": 24})
    صفحة "الرئيسية" {
        ترويسة_صفحة("أهلا بيك", "يومك عامل إيه؟", "home")
        متغير مقسم = اختيار_مقسم(["يومي"، "أسبوعي"، "شهري"], "أسبوعي",
            دالة(ق) { اطبع "مقسم:" + ق })
        اطبع قيمة_مقسم(مقسم)
        عين_مقسم(مقسم, "شهري")
        عين_مقسم(مقسم, "شهري")
        متغير نجوم = تقييم_نجوم(4, دالة(ق) { اطبع "نجوم:" + نص(ق) })
        عين_تقييم(نجوم, 9)
        اطبع قيمة_تقييم(نجوم)
        متغير كمية = عداد_كمية(2, 1, 5)
        عين_كمية(كمية, 99)
        اطبع قيمة_كمية(كمية)
        متغير منزلق1 = منزلق("السطوع", 0, 100, 40)
        عين_منزلق(منزلق1, 70)
        اطبع قيمة_منزلق(منزلق1)
        متغير مربع = مربع_اختيار("أوافق على الشروط")
        عين_مربع(مربع, صح)
        اطبع قيمة_مربع(مربع)
        متغير واحد = اختيار_واحد(["نقدي"، "بطاقة"])
        عين_اختيار(واحد, "بطاقة")
        اطبع قيمة_اختيار(واحد)
        متغير منسدلة = قائمة_منسدلة("المدينة", ["القاهرة"، "الجيزة"])
        عين_منسدلة(منسدلة, "الجيزة")
        اطبع قيمة_منسدلة(منسدلة)
        متغير رقائق = رقائق_اختيار(["أكل"، "مواصلات"، "ترفيه"], ["أكل"])
        عين_رقائق(رقائق, ["أكل"، "ترفيه"])
        اطبع قيمة_رقائق(رقائق)
        متغير حقل = حقل_موسوم("البريد", "name@example.com",
            {"مساعدة": "مش هنبعت سبام"})
        عين_قيمة_موسوم(حقل, "غلط")
        متغير خطأ = تحقق_قيمة(قيمة_حقل_موسوم(حقل), ["مطلوب"، "بريد"])
        عين_خطأ_حقل(حقل, خطأ)
        اطبع خطأ_حقل(حقل)
        امسح_خطأ_حقل(حقل)
        اطبع "[" + خطأ_حقل(حقل) + "]"
        عنوان_قسم("الأحدث", "الكل")
        بطاقة_إحصائية("المبيعات", "12,400", "+8٪", "bolt")
        متغير حلقة = حلقة_تقدم(72, "هدف اليوم")
        عين_حلقة_تقدم(حلقة, 85)
        خط_زمني([{"عنوان": "اتعمل الطلب", "وقت": "9:00"},
                  {"عنوان": "اتشحن", "وصف": "في الطريق"}])
        قابل_للطي("الشروط", "نص الشروط هنا")
        معرض_أفقي([{"عنوان": "مكان", "وصف": "وصف", "أيقونة": "home"}])
        متغير قائمة1 = قائمة_غنية(
            [{"عنوان": "عنصر", "وصف": "وصف", "أيقونة": "star",
              "شارة": "جديد"}],
            دالة(عنصر، موضع) { اطبع "ضغط:" + عنصر["عنوان"] })
        اطبع حدث_قائمة_غنية(قائمة1, [{"عنوان": "أ"}, {"عنوان": "ب"}])
        مؤشر_خطوات(["بيانات"، "دفع"، "تأكيد"], 1)
        مجموعة_صور_رمزية(["مصطفى"، "سارة"، "عمر"])
        تقدم_مقسم([100، 60، 0])
        حالة_فارغة("search", "مفيش نتائج", "جرب كلمة تانية")
        حالة_خطأ("حصلت مشكلة", "الشبكة وقعت")
        هيكل_تحميل(4)
        زر_عائم("add", "جديد", دالة() { })
        تنبيه_إجراء("اتحفظت الإعدادات", "تراجع", دالة() { })
        حرك_عنصر(حلقة, "نبض")
        حرك_أبناء(قائمة1, "ظهور")
        حجم_خط(حلقة, 18)
        تباعد_أسطر(حلقة, 1.6)
        وزن_خط(حلقة, "عريض")
        اطبع انتقال_الصفحة_الحالي()
        اطبع طول(مكونات_واجهة())
    }
}
'''


def _app():
    out = run(APP)
    for needle in ("أسبوعي", "مقسم:شهري", "نجوم:5", "5\n5", "70",
                   "صح", "بطاقة", "الجيزة", "[أكل، ترفيه]",
                   "اكتب بريد إلكتروني سليم", "[]", "2", "انزلاق",
                   str(len(UI_COMPONENTS))):
        assert needle in out, f"{needle!r} مش في المخرجات:\n{out}"
    assert out.count("مقسم:شهري") == 1, "النداء الراجع اتكرر من غير تغيير"
check("تطبيق واجهة كامل بالمفسر: حالة ونداء راجع مرة واحدة", _app)

check("اختيار بره الخيارات خطأ",
      lambda: expect_error(
          'متغير م = اختيار_مقسم(["أ"، "ب"])\nعين_مقسم(م، "ج")',
          "مش من الخيارات"))
check("حركة مجهولة خطأ",
      lambda: expect_error('حرك_عنصر(1، "طيران")', "حركة مش معروفة"))
check("انتقال مجهول خطأ",
      lambda: expect_error('انتقال_صفحة("قفز")', "انتقال صفحة"))
check("منزلق بحدود معكوسة خطأ",
      lambda: expect_error('منزلق("س"، 100، 0)', "الأقصى"))


# ---------- codegen + semantic ----------
def _codegen():
    java, _name, _perms = transpile(APP)
    for needle in ("import com.sahl.runtime.SahlUI15;",
                   "SahlUI15.pageTransition", "SahlUI15.customTheme",
                   "SahlUI15.pageHeader", "SahlUI15.segmented",
                   "SahlUI15.setSegmented", "SahlUI15.rating",
                   "SahlUI15.stepper", "SahlUI15.slider",
                   "SahlUI15.checkbox", "SahlUI15.radioGroup",
                   "SahlUI15.dropdown", "SahlUI15.multiChips",
                   "SahlUI15.labeledField", "SahlUI15.validateValue",
                   "SahlUI15.setFieldError", "SahlUI15.sectionHeader",
                   "SahlUI15.statCard", "SahlUI15.progressRing",
                   "SahlUI15.timeline", "SahlUI15.accordion",
                   "SahlUI15.carousel", "SahlUI15.richList",
                   "SahlUI15.updateRichList", "SahlUI15.stepIndicator",
                   "SahlUI15.avatarStack", "SahlUI15.segmentedProgress",
                   "SahlUI15.emptyState", "SahlUI15.errorState",
                   "SahlUI15.skeleton", "SahlUI15.fab",
                   "SahlUI15.snackbar", "SahlUI15.animateElement",
                   "SahlUI15.staggerChildren", "SahlUI15.setFontSize",
                   "SahlUI15.uiComponents"):
        assert needle in java, needle
check("المترجم بيولد مكونات موجة 15 كلها", _codegen)


def _semantic():
    for code, needle in (
            ('اطبع تحقق_قيمة("س"، ["قاعدة_وهمية"])', "قاعدة تحقق"),
            ('مواصفة_زجاج("نيون")', "وصفة زجاج"),
            ('حرك_عنصر(1، "طيران")', "حركة مش معروفة")):
        try:
            semantic_check(Parser(tokenize(code)).parse())
        except SahlError as e:
            assert needle in str(e), e
            continue
        raise AssertionError(f"فحص دلالي عدى: {code}")
check("فحص دلالي: قواعد ووصفات حرفية", _semantic)


def _arity_codegen():
    try:
        transpile('تطبيق "س" { صفحة "أ" { عين_مقسم(1) } }')
    except SahlError as e:
        assert "بتاخد 2 قيمة" in str(e), e
        return
    raise AssertionError("كان لازم خطأ عدد معاملات")
check("عدد معاملات غلط في المترجم خطأ عربي", _arity_codegen)


# ---------- تطابق JVM للدوال النقية ----------
PARITY = r'''
دالة فحص_موجة15() {
    متغير أجزاء = []
    ضيف(أجزاء, تحقق_قيمة("", ["مطلوب"]))
    ضيف(أجزاء, تحقق_قيمة("", ["بريد"]) + "فاضي")
    ضيف(أجزاء, تحقق_قيمة("01012345678", ["موبايل_مصري"]) + "سليم")
    ضيف(أجزاء, تحقق_قيمة("غلط", ["بريد"]))
    ضيف(أجزاء, تحقق_قيمة("ab", ["طول_أدنى:4"]))
    ضيف(أجزاء, تحقق_قيمة("5", ["أدنى:10"]))
    متغير أخطاء = تحقق_نموذج({"الاسم": ["", ["مطلوب"]],
        "البريد": ["a@b.co", ["بريد"]]})
    ضيف(أجزاء, نص(طول(أخطاء)) + أخطاء["الاسم"])
    متغير زجاج = مواصفة_زجاج("فاتح")
    ضيف(أجزاء, نص(زجاج["شفافية"]) + "|" + نص(زجاج["ضبابية"])
        + "|" + زجاج["لون"])
    ضيف(أجزاء, نص(طول(مكونات_واجهة())))
    رجع أجزاء.وصل("§")
}
'''
EXPECTED = ("الحقل ده مطلوب§فاضي§سليم§اكتب بريد إلكتروني سليم§"
            "لازم يكون 4 حروف على الأقل§لازم يكون 10 على الأقل§"
            "1الحقل ده مطلوب§0.55|18|#FFFFFF§"
            + str(len(UI_COMPONENTS)))


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة15()")
    assert out.strip() == EXPECTED, f"{out.strip()!r} != {EXPECTED!r}"
check("تطابق: نتيجة المفسر للدوال النقية", _parity_interp)

javac = os.path.join(root, ".toolchain", "jdk", "bin", "javac")
java_bin = os.path.join(root, ".toolchain", "jdk", "bin", "java")
android_jar = os.path.join(
    root, ".toolchain", "android-sdk", "platforms", "android-34",
    "android.jar")
if os.path.exists(javac) and os.path.exists(java_bin) \
        and os.path.exists(android_jar):
    try:
        java_src, _app, _perms = transpile(PARITY)
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة15",
                      java_src)
        assert m, "دالة الفحص المولدة مش موجودة"
        harness = """
import java.lang.reflect.*;
import sun.misc.Unsafe;
public class Harness {
  public static void main(String[] a) throws Exception {
    Field f = Unsafe.class.getDeclaredField("theUnsafe");
    f.setAccessible(true);
    Unsafe u = (Unsafe) f.get(null);
    Class<?> c = Class.forName("com.mostafa.sahlapp.MainActivity");
    Object inst = u.allocateInstance(c);
    Method m = c.getDeclaredMethod(a[0]);
    m.setAccessible(true);
    System.out.println(m.invoke(inst));
  }
}
"""
        runtime = []
        for dirpath, _dirs, files in os.walk(os.path.join(root, "runtime")):
            runtime += [os.path.join(dirpath, f) for f in files
                        if f.endswith(".java")]
        with tempfile.TemporaryDirectory() as tmp:
            pkg = os.path.join(tmp, "com", "mostafa", "sahlapp")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "MainActivity.java"), "w",
                      encoding="utf-8") as fh:
                fh.write(java_src)
            with open(os.path.join(tmp, "Harness.java"), "w",
                      encoding="utf-8") as fh:
                fh.write(harness)
            classes = os.path.join(tmp, "classes")
            os.makedirs(classes)
            proc = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android_jar,
                 "-d", classes] + runtime
                + [os.path.join(pkg, "MainActivity.java"),
                   os.path.join(tmp, "Harness.java")],
                capture_output=True, text=True, timeout=600)
            assert proc.returncode == 0, "javac فشل:\n" + proc.stderr[:3000]
            proc = subprocess.run(
                [java_bin, "-cp", classes + os.pathsep + android_jar,
                 "Harness", m.group(1)],
                capture_output=True, text=True, timeout=120)
            assert proc.returncode == 0, \
                "تشغيل Java فشل:\n" + proc.stderr[:2000]
            got = proc.stdout.strip()
            assert got == EXPECTED, f"Java {got!r} != متوقع {EXPECTED!r}"
        passed += 1
        print("  ✓ تطابق Java فعلي: تحقق/وصفة/مكونات على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
