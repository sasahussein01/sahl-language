#!/usr/bin/env python3
# اختبارات موجة 42 (أندرويد وتصميم): رسوم أفقية ومجوفة وشرارة
# ومقارنة، حقول بريد ورابط وملاحظة واختيار متعدد ومستوى،
# وزجاج ويب وشريط علوي وملف وأزرار ومهام وشبكة صور وقصص.
# حدود: المفسر حالة ومعاينة نصية؛ الرسم وWebView والصور في APK.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave42_android import (ANDROID42_COMPONENTS,
                                     is_valid_email, is_valid_url,
                                     normalize_email, normalize_url,
                                     part_percent, values_trend)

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


def _pure():
    assert is_valid_email("Mostafa@Example.COM")
    assert normalize_email("  A@B.COM ") == "a@b.com"
    assert not is_valid_email("مش بريد")
    assert not is_valid_email("a@b")
    assert not is_valid_email(".a@b.com")
    assert normalize_url("example.com/x") == "https://example.com/x"
    assert normalize_url("http://example.com") == "https://example.com"
    assert normalize_url("https://example.com:8443/a?b=1") \
        == "https://example.com:8443/a?b=1"
    assert normalize_url("ftp://example.com") == ""
    assert normalize_url("javascript:alert(1)") == ""
    assert not is_valid_url("localhost")
    assert part_percent(1, 4) == 25
    assert part_percent(1, 3) == 33.3
    assert part_percent(5, 0) == 0
    assert values_trend([10, 20]) == "صاعد"
    assert values_trend([20, 10]) == "هابط"
    assert values_trend([10, 10.05]) == "ثابت"
    assert len(ANDROID42_COMPONENTS) == 16
check("دوال نقية: بريد ورابط https ونسبة واتجاه", _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير أفقية = رسم_أعمدة_أفقية([["أكل", 420], ["نت", 150]],
    دالة(ق) { ضيف(سجل, طول(ق)) })
حدث_أفقية(أفقية, [["أكل", 380], ["نت", 150]])
اطبع(قيمة_أفقية(أفقية)[0]["قيمة"])
متغير مجوف = رسم_دائري_مجوف([["مذاكرة", 45], ["راحة", 55]])
اطبع(نسبة_شريحة(مجوف, "مذاكرة") + "|" + نص(مجموع_مجوف(مجوف)))
حدث_مجوف(مجوف, [["مذاكرة", 50], ["راحة", 50]])
اطبع(نسبة_شريحة(مجوف, 0))
متغير شرارة = رسم_شرارة([40, 55, 82])
اطبع(اتجاه_شرارة(شرارة))
حدث_شرارة(شرارة, [80, 60, 40])
اطبع(اتجاه_شرارة(شرارة) + "|" + نص(قيمة_شرارة(شرارة)))
متغير مقارنة = رسم_مقارنة([["مذاكرة", 20, 32], ["نوم", 42, 45]])
اطبع(فرق_مقارنة(مقارنة, "مذاكرة"))
حدث_مقارنة(مقارنة, [["مذاكرة", 32, 38], ["نوم", 45, 46]])
اطبع(قيمة_مقارنة(مقارنة)[0]["بعد"])
اطبع(سجل)
""")
    assert "380" in out and "45|100" in out, out
    assert "صاعد" in out and "هابط" in out, out
    assert "\n12\n" in out and "\n38\n" in out, out
check("رسوم: أفقية ومجوفة بنسب وشرارة باتجاه ومقارنة بفرق", _charts)


def _forms():
    out = run("""
متغير سجل = []
متغير بريد = حقل_بريد("بريدك", "  Mostafa@Example.COM ",
    دالة(ق) { ضيف(سجل, ق) })
اطبع(قيمة_بريد(بريد) + "|" + نص(هل_بريد_حقل_صحيح(بريد)))
عين_بريد(بريد, "غلط")
اطبع(هل_بريد_حقل_صحيح(بريد))
متغير رابط = حقل_رابط("رابطك", "example.com/app")
اطبع(قيمة_رابط(رابط) + "|" + نص(هل_رابط_حقل_صحيح(رابط)))
عين_رابط(رابط, "http://sahl.example.com")
اطبع(قيمة_رابط(رابط))
متغير اختيار = اختيار_متعدد("اهتمامات",
    ["برمجة", "تصميم", "موسيقى"], ["برمجة"], 2,
    دالة(ق) { ضيف(سجل, طول(ق)) })
بدل_اختيار(اختيار, "تصميم")
اطبع(قيمة_اختيار_متعدد(اختيار))
بدل_اختيار(اختيار, "برمجة")
عين_اختيار_متعدد(اختيار, ["موسيقى", "برمجة"])
اطبع(قيمة_اختيار_متعدد(اختيار))
امسح_اختيار_متعدد(اختيار)
اطبع(طول(قيمة_اختيار_متعدد(اختيار)))
متغير مستوى = منتقي_مستوى("تركيز", ["هادي", "متوسط", "عالي"], 1)
عين_مستوى(مستوى, "عالي")
اطبع(قيمة_مستوى(مستوى) + "|" + نص(رقم_مستوى(مستوى)))
متغير ملاحظة = حقل_ملاحظة("ملاحظة", "أهلاً", 20)
عين_ملاحظة(ملاحظة, "نص أطول من الحد الأقصى بكتير جداً")
اطبع(طول(قيمة_ملاحظة(ملاحظة)) + "|" + نص(باقي_ملاحظة(ملاحظة)))
اطبع(سجل)
""")
    assert "mostafa@example.com|صح" in out, out
    assert "https://example.com/app|صح" in out, out
    assert "https://sahl.example.com" in out, out
    assert "[برمجة، تصميم]" in out and "[برمجة، موسيقى]" in out, out
    assert "عالي|2" in out and "20|0" in out, out
check("نماذج: بريد ورابط واختيار متعدد ومستوى وملاحظة بعداد",
      _forms)


def _glass():
    out = run("""
متغير سجل = []
متغير ويب = بطاقة_ويب_زجاجية("example.com", 300,
    دالة(ق) { ضيف(سجل, ق) })
افتح_ويب_زجاجي(ويب, "https://www.iana.org")
اطبع(قيمة_ويب_زجاجي(ويب))
ارجع_ويب_زجاجي(ويب)
اطبع(قيمة_ويب_زجاجي(ويب))
حدث_ويب_زجاجي(ويب)
متغير شريط = شريط_علوي_زجاجي("يومي", [
    {"عنوان": "بحث", "أيقونة": "search"}])
عين_عنوان_شريط_علوي(شريط, "يومك بسهل")
اطبع(قيمة_شريط_علوي(شريط))
متغير ملف = بطاقة_ملف_زجاجية("مصطفى", "مطور", "images/hero.jpg", [
    {"عنوان": "مشروع", "قيمة": 12, "أيقونة": "apps"}],
    دالة(ق) { ضيف(سجل, ق) })
اطبع(بدل_متابعة_زجاجية(ملف))
حدث_ملف_زجاجي(ملف, "مصطفى", "مطور سهل")
اطبع(قيمة_ملف_زجاجي(ملف)["وصف"] + "|" +
    نص(قيمة_ملف_زجاجي(ملف)["إحصائيات"][0]["قيمة"]))
متغير لوحة = لوحة_أزرار_زجاجية([
    {"عنوان": "مهام", "أيقونة": "check_circle"},
    {"عنوان": "صور", "أيقونة": "photo_library"}],
    دالة(ق) { ضيف(سجل, ق) })
اضغط_زر_زجاجي(لوحة, "صور")
اطبع(قيمة_أزرار_زجاجية(لوحة))
متغير مهام = قائمة_مهام_زجاجية([
    {"عنوان": "أ", "تم": صح}, {"عنوان": "ب"}])
بدل_مهمة_زجاجية(مهام, "ب")
ضف_مهمة_زجاجية(مهام, "ج")
اطبع(تقدم_مهام_زجاجية(مهام) + "|" + نص(طول(قيمة_مهام_زجاجية(مهام))))
متغير شبكة = شبكة_صور_زجاجية([
    {"عنوان": "ساحل", "صورة": "images/a.jpg"},
    {"عنوان": "حديقة", "صورة": "images/b.jpg"}])
عين_صورة_شبكة(شبكة, "حديقة")
اطبع(قيمة_شبكة_صور(شبكة) + "|" + صورة_شبكة_حالية(شبكة)["عنوان"])
متغير قصص = شريط_قصص_دائري([
    {"عنوان": "ساحل", "صورة": "images/a.jpg"},
    {"عنوان": "صباح", "صورة": "images/b.jpg", "شوهدت": صح}])
اطبع(عدد_قصص_جديدة(قصص))
افتح_قصة_دائرية(قصص, "ساحل")
اطبع(قيمة_قصص_دائرية(قصص) + "|" + نص(عدد_قصص_جديدة(قصص)))
اطبع(طول(مكونات_أندرويد٤٢()))
اطبع(سجل)
""")
    assert "https://www.iana.org" in out, out
    assert "https://example.com" in out, out
    assert "يومك بسهل" in out and "مطور سهل|12" in out, out
    assert "صور" in out and "66.7|3" in out, out
    assert "1|حديقة" in out and "0|0" in out, out
    assert "\n16\n" in out, out
check("زجاج: ويب بتاريخ وشريط وملف وأزرار ومهام وشبكة وقصص",
      _glass)


def _errors():
    expect_error('رسم_أعمدة_أفقية([["أ", -1]])', "سالبة")
    expect_error('رسم_دائري_مجوف([["أ", 0], ["ب", 1]])', "موجبة")
    expect_error('رسم_شرارة([1])', "رسم_شرارة")
    expect_error('رسم_مقارنة([["أ", -1, 2]])', "سالبة")
    expect_error('بطاقة_ويب_زجاجية("ftp://example.com")', "https")
    expect_error('متغير ر = حقل_رابط("ر")\nعين_رابط(ر, "javascript:x")',
                 "https")
    expect_error('اختيار_متعدد("أ", ["برمجة", "تصميم"], ["غلط"])',
                 "مش موجود")
    expect_error('''متغير ا = اختيار_متعدد("أ", ["برمجة", "تصميم"], ["برمجة"], 1)
بدل_اختيار(ا, "تصميم")''', "آخره")
    expect_error('حقل_ملاحظة("م", "", 5)', "من 10")
    expect_error('قائمة_مهام_زجاجية(["أ", "أ"])', "مكرر")
    expect_error('متغير م = قائمة_مهام_زجاجية(["أ"])\nضف_مهمة_زجاجية(م, "أ")',
                 "موجودة")
    expect_error('شبكة_صور_زجاجية([])', "شبكة_صور_زجاجية")
    expect_error('قيمة_بريد("مش مكون")', "حقل_بريد")
check("أخطاء عربية: رسوم وويب واختيار ومهام وشبكة", _errors)


def _semantic():
    expect_error('رسم_دائري_مجوف([["أ", 0], ["ب", 1]])', "موجبة")
    expect_error('بطاقة_ويب_زجاجية("ftp://example.com")', "https")
    expect_error('حقل_ملاحظة("م", "", 5)', "من 10")
    expect_error('اختيار_متعدد("أ", ["برمجة"], [], 1)', "اختيار_متعدد")
check("فحص دلالي للحرفيات قبل التشغيل", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير أفقية = رسم_أعمدة_أفقية([["أ", 1]])
        متغير مجوف = رسم_دائري_مجوف([["أ", 1], ["ب", 2]])
        متغير شرارة = رسم_شرارة([1, 2, 3])
        متغير مقارنة = رسم_مقارنة([["أ", 1, 2]])
        متغير بريد = حقل_بريد("بريدك")
        متغير رابط = حقل_رابط("رابطك")
        متغير اختيار = اختيار_متعدد("اهتمامات", ["برمجة", "تصميم"])
        متغير مستوى = منتقي_مستوى("تركيز")
        متغير ملاحظة = حقل_ملاحظة("ملاحظة")
        متغير ويب = بطاقة_ويب_زجاجية("https://example.com")
        متغير شريط = شريط_علوي_زجاجي("يومي")
        متغير ملف = بطاقة_ملف_زجاجية("مصطفى", "مطور")
        متغير لوحة = لوحة_أزرار_زجاجية([{"عنوان": "مهام"}, {"عنوان": "صور"}])
        متغير مهام = قائمة_مهام_زجاجية(["أ"])
        متغير شبكة = شبكة_صور_زجاجية([{"عنوان": "ساحل", "صورة": "images/a.jpg"}])
        متغير قصص = شريط_قصص_دائري(["ساحل"])
        اطبع(قيمة_بريد(بريد))
        اطبع(نظف_رابط("example.com"))
        اطبع(طول(مكونات_أندرويد٤٢()))
    }
}
""")
    for needle in ("SahlWave42.horizontalBarChart(",
                   "SahlWave42.donutChart(",
                   "SahlWave42.sparklineChart(",
                   "SahlWave42.beforeAfterChart(",
                   "SahlWave42.emailInput(",
                   "SahlWave42.urlInput(",
                   "SahlWave42.multiSelect(",
                   "SahlWave42.levelPicker(",
                   "SahlWave42.noteInput(",
                   "SahlWave42.glassWebCard(",
                   "SahlWave42.glassTopBar(",
                   "SahlWave42.glassProfileCard(",
                   "SahlWave42.glassActionGrid(",
                   "SahlWave42.glassTaskList(",
                   "SahlWave42.glassPhotoGrid(",
                   "SahlWave42.storyRingRail(",
                   "SahlWave42.emailValue(",
                   "SahlWave42.normalizeUrl(",
                   "import com.sahl.runtime.SahlWave42;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة 42", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة42() {
    متغير أجزاء = []
    ضيف(أجزاء, نظف_بريد("  A@B.COM "))
    ضيف(أجزاء, نص(هل_بريد_صحيح("a@b")))
    ضيف(أجزاء, نظف_رابط("example.com/x"))
    ضيف(أجزاء, نظف_رابط("ftp://example.com"))
    ضيف(أجزاء, نص(نسبة_جزء(1, 3)))
    ضيف(أجزاء, اتجاه_قيم([20, 10]))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد٤٢())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = "a@b.com§غلط§https://example.com/x§§33.3§هابط§16"


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة42()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة42",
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
        for dirpath, _dirs, files in os.walk(
                os.path.join(root, "runtime")):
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
            assert proc.returncode == 0, \
                "javac فشل:\n" + proc.stderr[:3000]
            proc = subprocess.run(
                [java_bin, "-cp", classes + os.pathsep + android_jar,
                 "Harness", m.group(1)],
                capture_output=True, text=True, timeout=120)
            assert proc.returncode == 0, \
                "تشغيل Java فشل:\n" + proc.stderr[:2000]
            got = proc.stdout.strip()
            assert got == EXPECTED, \
                f"Java {got!r} != متوقع {EXPECTED!r}"
        passed += 1
        print("  ✓ تطابق Java فعلي: بريد ورابط ونسبة واتجاه على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
