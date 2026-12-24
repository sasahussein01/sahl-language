#!/usr/bin/env python3
# اختبارات موجة 38 (أندرويد وتصميم): منتقيات متعددة ومكونات تفاعلية.
# حدود: المفسر حالة ومعاينة نصية؛ اختيار SAF والسحب والقرص في APK.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave38_android import (ANDROID38_COMPONENTS,
                                     badge_count_text, clamp_value,
                                     normalize_range, value_percent)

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
    assert badge_count_text(0) == "" and badge_count_text(3) == "3"
    assert badge_count_text(120) == "99+"
    assert clamp_value(99, 0, 10) == 10 and clamp_value(5, 10, 0) == 5
    assert value_percent(1, 0, 3) == 33.3
    assert value_percent(5, 5, 5) == 0
    assert normalize_range(80, 20, 0, 100) == [20, 80]
    assert normalize_range(-5, 500, 0, 100) == [0, 100]
check("دوال نقية: شارة وحد ونسبة وتطبيع نطاق", _pure)


def _pickers():
    out = run("""
متغير سجل = []
متغير ملفات = منتقي_ملف_متعدد("مرفقات", "application/pdf", دالة(ق) { ضيف(سجل, طول(ق)) })
عين_ملفات_مختارة(ملفات, ["أ.pdf", {"اسم": "ب.pdf", "رابط": "content://x"}])
عين_ملفات_مختارة(ملفات, ["أ.pdf", {"اسم": "ب.pdf", "رابط": "content://x"}])
متغير صور = منتقي_صورة_متعدد("صور", دالة(ق) { ضيف(سجل, طول(ق)) })
عين_صور_مختارة(صور, ["content://img/1"])
امسح_صور_مختارة(صور)
اطبع(قيمة_ملفات_مختارة(ملفات)[1]["اسم"] + "|" + نص(طول(قيمة_صور_مختارة(صور))))
اطبع(سجل)
""")
    assert "ب.pdf|0" in out, out
    # الرد عند التغيير بس: تعيين نفس القيمة مايناديش تاني
    assert "[2، 1، 0]" in out, out
    expect_error('منتقي_ملف_متعدد("س", "نوع غلط/ملف")', "نوع ملف")
check("منتقيات متعددة: حالة ورد عند التغيير ومسح", _pickers)


def _counter_gauge():
    out = run("""
متغير سجل = []
متغير عداد = عداد_دائري("مهام", 5, 0, 10, 1, دالة(ق) { ضيف(سجل, ق) })
عين_عداد_دائري(عداد, 99)
عين_عداد_دائري(عداد, 10)
متغير مقياس = مقياس_دائري("تقدم", 72, 100, "%")
عين_مقياس_دائري(مقياس, 140)
اطبع(نص(قيمة_عداد_دائري(عداد)) + "|" + نص(قيمة_مقياس_دائري(مقياس)))
اطبع(سجل)
""")
    assert "10|100" in out and "[10]" in out, out
    expect_error('عداد_دائري("س", 1, 10, 10)', "أصغر من الأقصى")
    expect_error('مقياس_دائري("س", 1, 0)', "موجباً")
check("عداد ومقياس دائريان بقيم مقيدة", _counter_gauge)


def _accordion_tabs_context():
    out = run("""
متغير سجل = []
متغير أك = أكورديون([{"عنوان": "س١", "نص": "ج١"}, {"عنوان": "س٢", "نص": "ج٢"}], -1, دالة(ق) { ضيف(سجل, ق) })
افتح_أكورديون(أك, 1)
اغلق_أكورديون(أك)
متغير تب = تبويبات_سفلية_زجاجية([{"عنوان": "الرئيسية", "أيقونة": "home", "شارة": 3}, "بحث"], 0, دالة(ق) { ضيف(سجل, ق) })
اضغط_تبويب_سفلي(تب, "بحث")
اضغط_تبويب_سفلي(تب, "بحث")
عين_تبويبات_سفلية(تب, 1)
متغير قائمة = قائمة_سياق("خيارات", ["تعديل", "حذف"], دالة(ق) { ضيف(سجل, ق) })
اطبع(نص(افتح_قائمة_سياق(قائمة)))
اضغط_قائمة_سياق(قائمة, "حذف")
اطبع(نص(قيمة_أكورديون(أك)) + "|" + نص(قيمة_تبويبات_سفلية(تب)) + "|" + قيمة_قائمة_سياق(قائمة))
اطبع(سجل)
""")
    assert "غلط" in out, out  # فتح القائمة في المفسر صريح: مفيش منبثقة
    assert "-1|1|حذف" in out, out
    # اضغط بيرد كل مرة، عين لنفس القيمة مايردش
    assert "[1، -1، 1، 1، حذف]" in out, out
    expect_error('أكورديون([])', "أكورديون بياخد")
    expect_error('تبويبات_سفلية_زجاجية(["واحد"])', "تبويبين")
    expect_error('اضغط_قائمة_سياق(قائمة_سياق("س", ["أ"]), "ب")',
                 "مش موجود")
check("أكورديون وتبويبات زجاجية وقائمة سياق", _accordion_tabs_context)


def _flip_badge_pull():
    out = run("""
متغير سجل = []
متغير بطاقة = بطاقة_قابلة_للقلب("سؤال", "نص", "إجابة", "نص٢", دالة(ق) { ضيف(سجل, ق) })
اقلب_بطاقة(بطاقة)
متغير شارة = شارة_إشعار("إشعارات", 3, دالة(ق) { ضيف(سجل, ق) })
عين_شارة_إشعار(شارة, 120)
متغير سحب = سحب_للتحديث("اسحب", دالة(ق) { ضيف(سجل, ق) })
اطبع(نص(حدث_سحب_للتحديث(سحب)) + "|" + نص(حدث_سحب_للتحديث(سحب)) + "|" + نص(حالة_سحب_تحديث(سحب)))
اطبع(نص(انهي_سحب_للتحديث(سحب)) + "|" + نص(حالة_سحب_تحديث(سحب)))
اطبع(حالة_قلب(بطاقة) + "|" + نص(قيمة_شارة_إشعار(شارة)) + "|" + تنسيق_عدد_شارة(قيمة_شارة_إشعار(شارة)))
اطبع(سجل)
""")
    assert "صح|غلط|صح" in out and "صح|غلط" in out, out
    assert "خلفي|120|99+" in out, out
    assert "[خلفي، 120، صح]" in out, out
check("بطاقة قلب وشارة إشعار وسحب للتحديث", _flip_badge_pull)


def _range_zoom():
    out = run("""
متغير سجل = []
متغير نطاق = منزلق_نطاق("سعر", 0, 100, 80, 20, دالة(ق) { ضيف(سجل, ق["من"]) })
عين_نطاق(نطاق, 30, 90)
عين_نطاق(نطاق, 30, 90)
متغير عارض = عارض_صورة_مكبر("images/hero.jpg", 280, دالة(ق) { ضيف(سجل, ق) })
عين_تكبير_صورة(عارض, 9)
اطبع(نص(قيمة_نطاق(نطاق)["من"]) + ".." + نص(قيمة_نطاق(نطاق)["إلى"]) + "|" + نص(قيمة_تكبير_صورة(عارض)))
اطبع(حالة_عارض_صورة(عارض)["حالة"])
اطبع(سجل)
""")
    assert "30..90|5" in out, out
    assert "غير_متاح_مفسر" in out, out
    assert "[30، 5]" in out, out
    expect_error('منزلق_نطاق("س", 100, 0)', "أصغر من الأقصى")
    expect_error('عارض_صورة_مكبر("http://example.com/a.jpg")', "https")
check("منزلق نطاق وعارض صورة مكبر", _range_zoom)


def _components_list():
    assert len(ANDROID38_COMPONENTS) == 12
    assert len(set(ANDROID38_COMPONENTS)) == 12
    out = run("اطبع(طول(مكونات_أندرويد٣٨()))")
    assert out.strip() == "12", out
check("قائمة مكونات موجة 38 (12)", _components_list)


APP = """
تطبيق "فحص٣٨" {
    صفحة "أ" {
        منتقي_ملف_متعدد("مرفقات", "application/pdf", دالة(ق) { تنبيه نص(طول(ق)) })
        منتقي_صورة_متعدد("صور")
        عداد_دائري("مهام", 5, 0, 10)
        أكورديون([{"عنوان": "س", "نص": "ج"}])
        تبويبات_سفلية_زجاجية([{"عنوان": "الرئيسية", "أيقونة": "home"}, "بحث"])
        بطاقة_قابلة_للقلب("أ", "ب", "ج", "د")
        شارة_إشعار("إشعارات", 3)
        قائمة_سياق("خيارات", ["تعديل", "حذف"])
        سحب_للتحديث("اسحب للتحديث")
        مقياس_دائري("تقدم", 72, 100, "%")
        منزلق_نطاق("سعر", 0, 100, 20, 80)
        عارض_صورة_مكبر("https://example.com/a.jpg", 280)
        زر "شارة" { اطبع(تنسيق_عدد_شارة(5)) }
    }
}
"""


def _codegen():
    java, _name, perms = transpile(APP)
    for needle in ("SahlWave38.multiFilePicker",
                   "SahlWave38.multiImagePicker",
                   "SahlWave38.circularCounter",
                   "SahlWave38.accordion",
                   "SahlWave38.glassBottomTabs",
                   "SahlWave38.flipCard",
                   "SahlWave38.notificationBadge",
                   "SahlWave38.contextMenu",
                   "SahlWave38.pullToRefresh",
                   "SahlWave38.circularGauge",
                   "SahlWave38.rangeSlider",
                   "SahlWave38.zoomableImage",
                   "SahlWave38.badgeCountText",
                   "import com.sahl.runtime.SahlWave38;"):
        assert needle in java, needle
    assert "android.permission.INTERNET" in perms, perms
check("codegen: الـ12 مكوناً لـSahlWave38 + إنترنت للعارض", _codegen)


def _semantic_literal():
    for code, needle in (
            ('تطبيق "س" { صفحة "أ" { أكورديون([]) } }',
             "أكورديون بياخد"),
            ('تطبيق "س" { صفحة "أ" { منزلق_نطاق("س", 100, 0) } }',
             "أصغر من الأقصى"),
            ('تطبيق "س" { صفحة "أ" { تبويبات_سفلية_زجاجية(["أ"]) } }',
             "تبويبين")):
        try:
            transpile(code)
        except SahlError as e:
            assert needle in str(e), e
            continue
        raise AssertionError(f"كان لازم خطأ دلالي فيه {needle!r}")
check("دلالي: حرفيات غلط بتترفض قبل البناء", _semantic_literal)


PARITY = """
استورد نصوص
دالة فحص_موجة38() {
    متغير أجزاء = []
    ضيف(أجزاء, تنسيق_عدد_شارة(120))
    ضيف(أجزاء, تنسيق_عدد_شارة(0))
    ضيف(أجزاء, نص(نسبة_قيمة(1, 0, 3)))
    ضيف(أجزاء, نص(حد_قيمة(99, 0, 10)))
    ضيف(أجزاء, نص(تطبيع_نطاق(80, 20, 0, 100)[0]))
    ضيف(أجزاء, نص(تطبيع_نطاق(80, 20, 0, 100)[1]))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد٣٨())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = "99+§§33.3§10§20§80§12"


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة38()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة38",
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
        print("  ✓ تطابق Java فعلي: شارة/نسبة/نطاق على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
