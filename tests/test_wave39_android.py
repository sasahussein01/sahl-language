#!/usr/bin/env python3
# اختبارات موجة 39 (أندرويد وتصميم): زجاج تفاعلي ومكونات حية.
# حدود: المفسر حالة ومعاينة نصية؛ السحب والعجلة والمؤقت في APK.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave39_android import (ANDROID39_COMPONENTS, heat_color,
                                     short_duration, word_count,
                                     wrap_index)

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
    assert short_duration(0) == "0:00"
    assert short_duration(65) == "1:05"
    assert short_duration(3723) == "1:02:03"
    assert short_duration(-5) == "0:00"
    assert word_count("أهلاً  بالعالم   من سهل") == 4
    assert word_count("   ") == 0
    assert heat_color(0, 0, 100) == "#4E8A74"
    assert heat_color(50, 0, 100) == "#D9A441"
    assert heat_color(100, 0, 100) == "#B3543F"
    assert heat_color(25, 0, 100) == "#94975B"
    assert wrap_index(5, 5) == 0 and wrap_index(-1, 5) == 4
    assert wrap_index(3, 0) == -1
check("دوال نقية: مدة وكلمات ولون حرارة والتفاف مؤشر", _pure)


def _sheet_search_indicator():
    out = run("""
متغير سجل = []
متغير ورقة = ورقة_سفلية_زجاجية("خيارات", [{"عنوان": "مشاركة", "أيقونة": "share"}, "حفظ"], دالة(ق) { ضيف(سجل, ق) })
افتح_ورقة_سفلية(ورقة)
اطبع(نص(حالة_ورقة_سفلية(ورقة)))
اضغط_ورقة_سفلية(ورقة, "حفظ")
متغير بحث = شريط_بحث_زجاجي("ابحث هنا", "", دالة(ق) { ضيف(سجل, ق) })
عين_بحث_زجاجي(بحث, "قهوة")
عين_بحث_زجاجي(بحث, "قهوة")
امسح_بحث_زجاجي(بحث)
متغير مؤشر = مؤشر_صفحة_زجاجي(3, 0, دالة(ق) { ضيف(سجل, ق) })
التالي_مؤشر_صفحة(مؤشر)
التالي_مؤشر_صفحة(مؤشر)
التالي_مؤشر_صفحة(مؤشر)
السابق_مؤشر_صفحة(مؤشر)
اطبع(قيمة_ورقة_سفلية(ورقة) + "|" + نص(حالة_ورقة_سفلية(ورقة)) + "|" + نص(قيمة_مؤشر_صفحة(مؤشر)))
اطبع(سجل)
""")
    assert "صح" in out, out
    assert "حفظ|غلط|2" in out, out
    # عين لنفس النص مايردش؛ المؤشر بيلتف 2->0 ويرجع 2
    assert "[حفظ، قهوة، ، 1، 2، 0، 2]" in out, out
    expect_error('ورقة_سفلية_زجاجية("س", [])', "ورقة_سفلية_زجاجية بتاخد")
    expect_error('مؤشر_صفحة_زجاجي(0)', "عدد الصفحات")
check("ورقة سفلية زجاجية وبحث زجاجي ومؤشر صفحة ملتف", _sheet_search_indicator)


def _swipe_wavy_thermo():
    out = run("""
متغير سجل = []
متغير بطاقة = بطاقة_سحب_للحذف("مهمة", "وصف", دالة(ق) { ضيف(سجل, ق) })
احذف_بطاقة_سحب(بطاقة)
احذف_بطاقة_سحب(بطاقة)
استعد_بطاقة_سحب(بطاقة)
متغير تقدم = شريط_تقدم_متموج("تحميل", 40, 100, دالة(ق) { ضيف(سجل, ق) })
عين_تقدم_متموج(تقدم, 140)
متغير حرارة = مقياس_حرارة("حرارة الجو", 32, -10, 50, "°", دالة(ق) { ضيف(سجل, ق) })
عين_حرارة(حرارة, -99)
اطبع(حالة_سحب_حذف(بطاقة) + "|" + نص(قيمة_تقدم_متموج(تقدم)) + "|" + نص(قيمة_حرارة(حرارة)))
اطبع(سجل)
""")
    assert "ظاهرة|100|-10" in out, out
    assert "[محذوفة، ظاهرة، 100، -10]" in out, out
    expect_error('شريط_تقدم_متموج("س", 1, 0)', "موجباً")
    expect_error('مقياس_حرارة("س", 1, 50, -10)', "أصغر من الأقصى")
check("سحب للحذف واستعادة وتقدم متموج ومقياس حرارة مقيد", _swipe_wavy_thermo)


def _chips_rail_toggle_pulse_tooltip():
    out = run("""
متغير سجل = []
متغير رقائق = رقائق_أيقونات([{"عنوان": "الكل", "أيقونة": "apps"}, {"عنوان": "صور", "أيقونة": "photo"}], 0, دالة(ق) { ضيف(سجل, ق) })
اضغط_رقاقة_أيقونة(رقائق, "صور")
اضغط_رقاقة_أيقونة(رقائق, "صور")
عين_رقائق_أيقونات(رقائق, 1)
متغير قائمة = قائمة_أفقية_بطاقات([{"عنوان": "ساحل", "نص": "بحر", "أيقونة": "photo"}, "حديقة"], دالة(ق) { ضيف(سجل, ق) })
اطبع(نص(قيمة_قائمة_أفقية(قائمة)))
اضغط_بطاقة_أفقية(قائمة, "حديقة")
مرر_لقائمة_أفقية(قائمة, 0)
متغير مبدل = مبدل_أيقونة("المفضلة", "favorite", "favorite", غلط, دالة(ق) { ضيف(سجل, ق) })
بدل_مبدل_أيقونة(مبدل)
عين_مبدل_أيقونة(مبدل, صح)
متغير زر = زر_نبضي("ابدأ الآن", "bolt", دالة(ق) { ضيف(سجل, ق) })
اضغط_زر_نبضي(زر)
اضغط_زر_نبضي(زر)
متغير تلميح = تلميح_زجاجي("إيه ده؟", "شرح هادي")
اظهر_تلميح(تلميح)
اطبع(نص(قيمة_رقائق_أيقونات(رقائق)) + "|" + نص(قيمة_قائمة_أفقية(قائمة)) + "|" + نص(قيمة_مبدل_أيقونة(مبدل)) + "|" + نص(قيمة_زر_نبضي(زر)) + "|" + نص(حالة_تلميح(تلميح)))
اطبع(سجل)
""")
    assert "-1" in out, out
    assert "1|0|صح|2|صح" in out, out
    # اضغط بيرد كل مرة، عين/مرر لنفس القيمة مايردش
    assert "[1، 1، 1، 0، صح، 1، 2]" in out, out
    expect_error('رقائق_أيقونات(["واحدة"])', "رقائق_أيقونات بتاخد")
    expect_error('اضغط_بطاقة_أفقية(قائمة_أفقية_بطاقات(["أ"]), "ب")',
                 "مش موجود")
check("رقائق أيقونات وقائمة أفقية ومبدل وزر نبضي وتلميح",
      _chips_rail_toggle_pulse_tooltip)


def _wheel_stats_countdown():
    out = run("""
متغير سجل = []
متغير عجلة = منتقي_رقم_عجلة("الكمية", 0, 100, 13, 5, دالة(ق) { ضيف(سجل, ق) })
اطبع(نص(قيمة_عجلة_رقم(عجلة)))
زود_عجلة_رقم(عجلة)
عين_عجلة_رقم(عجلة, 97)
زود_عجلة_رقم(عجلة)
متغير إحصائيات = شريط_إحصائيات_مصغر([{"عنوان": "مهام", "قيمة": 12, "أيقونة": "check_circle"}, {"عنوان": "نقاط", "قيمة": 86, "أيقونة": "star"}])
عين_إحصائية_مصغرة(إحصائيات, "مهام", 15)
متغير عد = بطاقة_عد_تنازلي("استراحة", 90, دالة(ق) { ضيف(سجل, ق) })
ابدأ_عد_تنازلي(عد)
تقدم_عد_تنازلي(عد, 30)
اوقف_عد_تنازلي(عد)
تقدم_عد_تنازلي(عد, 60)
تقدم_عد_تنازلي(عد, 10)
اطبع(نص(قيمة_عجلة_رقم(عجلة)) + "|" + نص(قيمة_إحصائيات_مصغرة(إحصائيات)[0]["قيمة"]) + "|" + نص(قيمة_عد_تنازلي(عد)) + "|" + حالة_عد_تنازلي(عد))
صفر_عد_تنازلي(عد)
اطبع(نص(قيمة_عد_تنازلي(عد)) + "|" + حالة_عد_تنازلي(عد) + "|" + تنسيق_مدة_قصيرة(قيمة_عد_تنازلي(عد)))
اطبع(سجل)
""")
    assert "15" in out, out  # 13 بتتقرب لأقرب خطوة 5
    assert "100|15|0|خلص" in out, out
    assert "90|جاهز|1:30" in out, out
    # الرد عند الانتهاء مرة واحدة بس
    assert "[20، 95، 100، 0]" in out, out
    expect_error('منتقي_رقم_عجلة("س", 100, 0)', "أصغر من الأقصى")
    expect_error('بطاقة_عد_تنازلي("س", 0)', "موجبة")
check("عجلة رقم بخطوة وإحصائيات مصغرة وعد تنازلي", _wheel_stats_countdown)


def _components_list():
    assert len(ANDROID39_COMPONENTS) == 14
    assert len(set(ANDROID39_COMPONENTS)) == 14
    out = run("اطبع(طول(مكونات_أندرويد٣٩()))")
    assert out.strip() == "14", out
check("قائمة مكونات موجة 39 (14)", _components_list)


APP = """
تطبيق "فحص٣٩" {
    صفحة "أ" {
        ورقة_سفلية_زجاجية("خيارات", ["مشاركة", "حفظ"])
        شريط_بحث_زجاجي("ابحث")
        مؤشر_صفحة_زجاجي(4, 1)
        بطاقة_سحب_للحذف("مهمة", "وصف")
        شريط_تقدم_متموج("تحميل", 40, 100)
        مقياس_حرارة("حرارة", 32, -10, 50, "°")
        رقائق_أيقونات([{"عنوان": "الكل", "أيقونة": "apps"}, "صور"])
        قائمة_أفقية_بطاقات([{"عنوان": "ساحل", "نص": "بحر"}])
        مبدل_أيقونة("المفضلة", "favorite")
        زر_نبضي("ابدأ", "bolt")
        تلميح_زجاجي("إيه ده؟", "شرح")
        منتقي_رقم_عجلة("الكمية", 0, 100, 25, 5)
        شريط_إحصائيات_مصغر([{"عنوان": "مهام", "قيمة": 12}, {"عنوان": "نقاط", "قيمة": 86}])
        بطاقة_عد_تنازلي("استراحة", 90)
        زر "مدة" { اطبع(تنسيق_مدة_قصيرة(65)) }
    }
}
"""


def _codegen():
    java, _name, _perms = transpile(APP)
    for needle in ("SahlWave39.glassBottomSheet",
                   "SahlWave39.glassSearchBar",
                   "SahlWave39.glassPageIndicator",
                   "SahlWave39.swipeDeleteCard",
                   "SahlWave39.wavyProgress",
                   "SahlWave39.thermometerGauge",
                   "SahlWave39.iconChips",
                   "SahlWave39.horizontalCardRail",
                   "SahlWave39.iconToggle",
                   "SahlWave39.pulseButton",
                   "SahlWave39.glassTooltip",
                   "SahlWave39.wheelNumberPicker",
                   "SahlWave39.miniStatStrip",
                   "SahlWave39.countdownCard",
                   "SahlWave39.shortDuration",
                   "import com.sahl.runtime.SahlWave39;"):
        assert needle in java, needle
check("codegen: الـ14 مكوناً لـSahlWave39", _codegen)


def _semantic_literal():
    for code, needle in (
            ('تطبيق "س" { صفحة "أ" { رقائق_أيقونات(["أ"]) } }',
             "رقائق_أيقونات بتاخد"),
            ('تطبيق "س" { صفحة "أ" { منتقي_رقم_عجلة("س", 100, 0) } }',
             "أصغر من الأقصى"),
            ('تطبيق "س" { صفحة "أ" { مؤشر_صفحة_زجاجي(99) } }',
             "عدد الصفحات"),
            ('تطبيق "س" { صفحة "أ" { ورقة_سفلية_زجاجية("س", []) } }',
             "ورقة_سفلية_زجاجية بتاخد")):
        try:
            transpile(code)
        except SahlError as e:
            assert needle in str(e), e
            continue
        raise AssertionError(f"كان لازم خطأ دلالي فيه {needle!r}")
check("دلالي: حرفيات غلط بتترفض قبل البناء", _semantic_literal)


PARITY = """
استورد نصوص
دالة فحص_موجة39() {
    متغير أجزاء = []
    ضيف(أجزاء, تنسيق_مدة_قصيرة(3723))
    ضيف(أجزاء, تنسيق_مدة_قصيرة(65))
    ضيف(أجزاء, نص(عد_كلمات("أهلاً بالعالم من سهل")))
    ضيف(أجزاء, لون_حرارة(25, 0, 100))
    ضيف(أجزاء, لون_حرارة(75, 0, 100))
    ضيف(أجزاء, نص(التفاف_مؤشر(-1, 5)))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد٣٩())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = "1:02:03§1:05§4§#94975B§#C67C40§4§14"


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة39()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة39",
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
        print("  ✓ تطابق Java فعلي: مدة/كلمات/حرارة/التفاف على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
