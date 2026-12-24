#!/usr/bin/env python3
# اختبارات موجة 43 (أندرويد وتصميم): رسوم توزيع وصندوق وشلال
# ووافل، منتقيات يوم أسبوع ونطاق وقت وعملة وأيقونة، حقلا
# نسبة ولون ست عشري، وزجاج أدوات وإشعارات ومنتج وفئات
# وحدث ومحادثات. حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave43_android import (ANDROID43_COMPONENTS,
                                     box_summary, currency_symbol,
                                     histogram_bins, is_valid_hex,
                                     minutes_time, normalize_hex,
                                     time_minutes, waffle_cells)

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
    bins = histogram_bins([1, 2, 3, 10], 2)
    assert bins == [{"بداية": 1, "نهاية": 5.5, "عدد": 3},
                    {"بداية": 5.5, "نهاية": 10, "عدد": 1}], bins
    assert histogram_bins([7, 7, 7]) == [
        {"بداية": 7, "نهاية": 7, "عدد": 3}]
    assert histogram_bins([]) == []
    summary = box_summary([1, 2, 3, 4, 100])
    assert summary == {"أدنى": 1, "ربع_أول": 2, "وسيط": 3,
                       "ربع_ثالث": 4, "أعلى": 100, "عدد": 5}, summary
    assert box_summary([])["عدد"] == 0
    assert waffle_cells([45, 35, 20]) == [45, 35, 20]
    assert waffle_cells([1, 1, 1]) == [34, 33, 33]
    assert sum(waffle_cells([2, 3, 7, 11])) == 100
    assert waffle_cells([0, 0]) == [0, 0]
    assert normalize_hex("#2c6") == "#22CC66"
    assert normalize_hex("256b57") == "#256B57"
    assert normalize_hex("#12345") == ""
    assert is_valid_hex("#ABCDEF") and not is_valid_hex("أخضر")
    assert time_minutes("09:30") == 570
    assert time_minutes("24:00") == -1
    assert time_minutes("9:5") == -1
    assert minutes_time(570) == "09:30"
    assert minutes_time(1500) == "01:00"
    assert currency_symbol("egp") == "ج.م"
    assert currency_symbol("XXX") == ""
    assert len(ANDROID43_COMPONENTS) == 16
check("دوال نقية: فئات وصندوق وخلايا ولون ووقت وعملة", _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير توزيع = رسم_توزيع_تكراري([42, 55, 61, 66, 72, 80, 90, 97], 4,
    دالة(ق) { ضيف(سجل, طول(ق)) })
اطبع(أكثر_فئة_تكرار(توزيع)["عدد"])
حدث_توزيع(توزيع, [50, 60, 70, 80], 2)
اطبع(قيمة_توزيع(توزيع)[0]["عدد"])
متغير صندوق = رسم_صندوق_إحصائي([1, 2, 3, 4, 100])
اطبع(قيمة_صندوق(صندوق)["وسيط"] + "|" + نص(مدى_ربيعي(صندوق)))
حدث_صندوق(صندوق, [10, 20, 30, 40])
اطبع(قيمة_صندوق(صندوق)["وسيط"])
متغير شلال = رسم_شلال([["بداية", 1200], ["أكل", -450], ["ادخار", 300]])
اطبع(مجموع_شلال(شلال))
اطبع(قيمة_شلال(شلال)[1]["تراكمي"])
حدث_شلال(شلال, [["بداية", 100], ["مصروف", -30]])
اطبع(مجموع_شلال(شلال))
متغير وافل = رسم_وافل([["مذاكرة", 45], ["راحة", 35], ["رياضة", 20]])
اطبع(خلايا_وافل(وافل, "راحة"))
حدث_وافل(وافل, [["مذاكرة", 1], ["راحة", 1], ["رياضة", 1]])
اطبع(قيمة_وافل(وافل)[0]["خلايا"] + "|" + نص(خلايا_وافل(وافل, 2)))
اطبع(سجل)
""")
    assert "\n2\n" in out and "3|2" in out, out
    assert "\n25\n" in out and "\n1050\n" in out, out
    assert "\n750\n" in out and "\n70\n" in out, out
    assert "\n35\n" in out and "34|33" in out, out
check("رسوم: توزيع بقمة وصندوق بمدى وشلال بتراكمي ووافل بخلايا",
      _charts)


def _forms():
    out = run("""
متغير سجل = []
متغير أيام = منتقي_يوم_أسبوع("مذاكرة", ["الأربعاء", "السبت"],
    دالة(ق) { ضيف(سجل, طول(ق)) })
اطبع(قيمة_يوم_أسبوع(أيام))
بدل_يوم_أسبوع(أيام, "الأحد")
اطبع(عدد_أيام_مختارة(أيام))
عين_أيام_أسبوع(أيام, ["الجمعة"])
اطبع(قيمة_يوم_أسبوع(أيام))
متغير نطاق = منتقي_نطاق_وقت("تركيز", "09:00", "12:30")
اطبع(قيمة_نطاق_وقت(نطاق)["دقائق"])
عين_نطاق_وقت(نطاق, "08:00", "10:00")
اطبع(مدة_نطاق_وقت(نطاق))
متغير عملة = منتقي_عملة("ميزانية")
اطبع(قيمة_عملة_منتقي(عملة) + "|" + رمز_عملة_منتقي(عملة))
عين_عملة_منتقي(عملة, "usd")
اطبع(قيمة_عملة_منتقي(عملة) + "|" + رمز_عملة_منتقي(عملة))
متغير نسبة = حقل_نسبة("هدف", 130, 0, 100)
اطبع(قيمة_نسبة_حقل(نسبة))
عين_نسبة_حقل(نسبة, 25)
اطبع(نسبة_عشرية_حقل(نسبة))
متغير لون = حقل_لون_ست_عشري("لون", "#2c6")
اطبع(قيمة_لون_ست(لون) + "|" + نص(هل_لون_ست_صحيح(لون)))
عين_لون_ست(لون, "2c6e7f")
اطبع(قيمة_لون_ست(لون))
متغير أيقونة = منتقي_أيقونة("مشروع", ["home", "star", "bolt"], "star")
عين_أيقونة_منتقي(أيقونة, 2)
اطبع(قيمة_أيقونة_منتقي(أيقونة))
اطبع(سجل)
""")
    assert "[السبت، الأربعاء]" in out, out
    assert "\n3\n" in out and "[الجمعة]" in out, out
    assert "\n210\n" in out and "\n120\n" in out, out
    assert "EGP|ج.م" in out and "USD|$" in out, out
    assert "\n100\n" in out and "\n0.25\n" in out, out
    assert "#22CC66|صح" in out and "#2C6E7F" in out, out
    assert "\nbolt\n" in out, out
check("نماذج: أيام مرتبة ونطاق وعملة ونسبة ولون وأيقونة", _forms)


def _glass():
    out = run("""
متغير سجل = []
متغير أدوات = شريط_أدوات_زجاجي([{"عنوان": "بحث", "أيقونة": "search"},
    {"عنوان": "حفظ", "أيقونة": "save"}],
    دالة(إجراء) { ضيف(سجل, إجراء) })
اطبع("[" + قيمة_أدوات_زجاجية(أدوات) + "]")
اضغط_أداة_زجاجية(أدوات, "حفظ")
اطبع(قيمة_أدوات_زجاجية(أدوات))
متغير إشعارات = قائمة_إشعارات_زجاجية([
    {"عنوان": "درس", "نص": "قرب", "وقت": "09:00"},
    {"عنوان": "هدف", "مقروء": صح},
    {"عنوان": "نسخة"}])
اطبع(عدد_إشعارات_جديدة(إشعارات))
علم_إشعار_مقروء(إشعارات, "درس")
اطبع(عدد_إشعارات_جديدة(إشعارات))
علم_كل_إشعارات_مقروءة(إشعارات)
اطبع(عدد_إشعارات_جديدة(إشعارات) + "|" + نص(طول(قيمة_إشعارات_زجاجية(إشعارات))))
متغير منتج = بطاقة_منتج_زجاجية("حقيبة", 450, "images/hero.jpg", 4.5)
اطبع(قيمة_منتج_زجاجي(منتج)["سعر"])
بدل_مفضلة_منتج(منتج)
اطبع(قيمة_منتج_زجاجي(منتج)["مفضلة"])
عين_سعر_منتج(منتج, 399)
اطبع(قيمة_منتج_زجاجي(منتج)["سعر"])
متغير فئات = شبكة_فئات_زجاجية([{"عنوان": "مذاكرة", "عدد": 12},
    {"عنوان": "رياضة", "عدد": 6}], "رياضة")
اطبع(قيمة_فئات_زجاجية(فئات))
عين_فئة_زجاجية(فئات, 0)
اطبع(قيمة_فئات_زجاجية(فئات))
متغير لقاء = بطاقة_حدث_زجاجية("لقاء", "السبت", "المكتبة", 18)
بدل_حضور_حدث(لقاء)
اطبع(قيمة_حدث_زجاجي(لقاء)["حضور"])
بدل_حضور_حدث(لقاء)
اطبع(قيمة_حدث_زجاجي(لقاء)["حضور"])
متغير محادثات = قائمة_محادثات_زجاجية([
    {"اسم": "أحمد", "رسالة": "أهلاً", "غير_مقروء": 2},
    {"اسم": "سارة", "غير_مقروء": 1}])
اطبع(مجموع_غير_مقروء(محادثات))
افتح_محادثة_زجاجية(محادثات, "أحمد")
اطبع(قيمة_محادثات_زجاجية(محادثات) + "|" + نص(مجموع_غير_مقروء(محادثات)))
اطبع(سجل)
""")
    assert "[]\n" in out and "\nحفظ\n" in out, out
    assert "\n2\n" in out and "\n1\n" in out and "0|3" in out, out
    assert "\n450\n" in out and "\nصح\n" in out, out
    assert "\n399\n" in out and "\nرياضة\n" in out, out
    assert "\nمذاكرة\n" in out and "\n19\n" in out, out
    assert "\n18\n" in out and "\n3\n" in out, out
    assert "أحمد|1" in out, out
check("زجاج: أدوات وإشعارات ومنتج وفئات وحدث ومحادثات", _glass)


def _errors():
    expect_error('رسم_توزيع_تكراري([1])', "رسم_توزيع_تكراري")
    expect_error('رسم_صندوق_إحصائي([1, 2])', "رسم_صندوق_إحصائي")
    expect_error('رسم_شلال([["أ", 1]])', "رسم_شلال")
    expect_error('رسم_وافل([["أ", 0], ["ب", 0]])', "موجباً")
    expect_error('رسم_وافل([["أ", -1], ["ب", 2]])', "سالبة")
    expect_error('منتقي_يوم_أسبوع("أ", ["يوم_غلط"])', "مش معروف")
    expect_error('منتقي_نطاق_وقت("أ", "12:00", "09:00")',
                 "بعد البداية")
    expect_error('منتقي_نطاق_وقت("أ", "تسعة", "12:00")', "HH:MM")
    expect_error('منتقي_عملة("أ", "XXX")', "مش معروفة")
    expect_error('حقل_لون_ست_عشري("أ", "أخضر")', "مش صالح")
    expect_error('منتقي_أيقونة("أ", ["home", "home"])', "مكررة")
    expect_error('قائمة_إشعارات_زجاجية(["أ", "أ"])', "مكرر")
    expect_error('بطاقة_منتج_زجاجية("أ", -5)', "سالباً")
    expect_error('شبكة_فئات_زجاجية([{"عنوان": "أ", "عدد": -1},'
                 ' {"عنوان": "ب"}])', "سالباً")
    expect_error('قائمة_محادثات_زجاجية([{"اسم": "أ",'
                 ' "غير_مقروء": -1}])', "سالباً")
    expect_error('قيمة_وافل("مش مكون")', "رسم_وافل")
check("أخطاء عربية: رسوم ومنتقيات وحقول وزجاج", _errors)


def _semantic():
    expect_error('رسم_وافل([["أ", 0], ["ب", 0]])', "موجباً")
    expect_error('حقل_لون_ست_عشري("أ", "أخضر")', "مش صالح")
    expect_error('منتقي_نطاق_وقت("أ", "12:00", "09:00")',
                 "بعد البداية")
    expect_error('منتقي_عملة("أ", "XXX")', "مش معروفة")
    expect_error('قائمة_محادثات_زجاجية(["أ", "أ"])', "مكرر")
check("فحص دلالي للحرفيات قبل التشغيل", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير توزيع = رسم_توزيع_تكراري([1, 2, 3, 10], 2)
        متغير صندوق = رسم_صندوق_إحصائي([1, 2, 3, 4])
        متغير شلال = رسم_شلال([["أ", 10], ["ب", -3]])
        متغير وافل = رسم_وافل([["أ", 30], ["ب", 70]])
        متغير أيام = منتقي_يوم_أسبوع("أيام")
        متغير نطاق = منتقي_نطاق_وقت("وقت")
        متغير عملة = منتقي_عملة("عملة")
        متغير نسبة = حقل_نسبة("هدف", 50)
        متغير لون = حقل_لون_ست_عشري("لون")
        متغير أيقونة = منتقي_أيقونة("أيقونة")
        متغير أدوات = شريط_أدوات_زجاجي([{"عنوان": "بحث"}, {"عنوان": "حفظ"}])
        متغير إشعارات = قائمة_إشعارات_زجاجية(["درس"])
        متغير منتج = بطاقة_منتج_زجاجية("حقيبة", 450)
        متغير فئات = شبكة_فئات_زجاجية(["مذاكرة", "رياضة"])
        متغير لقاء = بطاقة_حدث_زجاجية("لقاء", "السبت", "المكتبة")
        متغير محادثات = قائمة_محادثات_زجاجية(["أحمد"])
        اطبع(قيمة_وافل(وافل))
        اطبع(نظف_لون_ست("#2c6"))
        اطبع(طول(مكونات_أندرويد٤٣()))
    }
}
""")
    for needle in ("SahlWave43.histogramChart(",
                   "SahlWave43.boxPlot(",
                   "SahlWave43.waterfallChart(",
                   "SahlWave43.waffleChart(",
                   "SahlWave43.weekdayPicker(",
                   "SahlWave43.timeRangePicker(",
                   "SahlWave43.currencyPicker(",
                   "SahlWave43.percentInput(",
                   "SahlWave43.hexColorInput(",
                   "SahlWave43.iconPicker(",
                   "SahlWave43.glassToolbar(",
                   "SahlWave43.glassNotificationList(",
                   "SahlWave43.glassProductCard(",
                   "SahlWave43.glassCategoryGrid(",
                   "SahlWave43.glassEventCard(",
                   "SahlWave43.glassChatList(",
                   "SahlWave43.waffleValue(",
                   "SahlWave43.normalizeHex(",
                   "import com.sahl.runtime.SahlWave43;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة 43", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة43() {
    متغير أجزاء = []
    ضيف(أجزاء, نظف_لون_ست("#2c6"))
    ضيف(أجزاء, نص(هل_لون_ست("أخضر")))
    ضيف(أجزاء, نص(دقائق_وقت("09:30")))
    ضيف(أجزاء, وقت_من_دقائق(1500))
    ضيف(أجزاء, رمز_عملة("egp"))
    ضيف(أجزاء, نص(توزيع_خلايا([1, 1, 1])))
    ضيف(أجزاء, نص(ملخص_صندوق([1, 2, 3, 4, 100])["وسيط"]))
    ضيف(أجزاء, نص(فئات_تكرارية([1, 2, 3, 10], 2)[0]["عدد"]))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد٤٣())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = "#22CC66§غلط§570§01:00§ج.م§[34، 33، 33]§3§3§16"


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة43()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة43",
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
        print("  ✓ تطابق Java فعلي: لون ووقت وعملة وخلايا على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
