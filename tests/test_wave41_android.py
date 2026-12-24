#!/usr/bin/env python3
# اختبارات موجة 41 (أندرويد وتصميم): رسوم مكدسة/خطوط/قمع/حرارة،
# منتقيات ونماذج، معرض/تشغيل/قصص، وزجاج طقس/مشغل/إحصائيات.
# حدود: المفسر حالة ومعاينة نصية؛ الرسم والصور والمؤقت في APK.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave41_android import (ANDROID41_COMPONENTS,
                                     format_amount, format_duration,
                                     format_egyptian_phone,
                                     is_egyptian_phone, parse_amount)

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
    assert format_duration(0) == "0:00"
    assert format_duration(65) == "1:05"
    assert format_duration(3909) == "1:05:09"
    assert is_egyptian_phone("01001234567")
    assert is_egyptian_phone("+20 100 123 4567")
    assert is_egyptian_phone("٠١٥٠١٢٣٤٥٦٧")
    assert not is_egyptian_phone("01301234567")
    assert not is_egyptian_phone("0100123456")
    assert format_egyptian_phone("+201001234567") == "0100 123 4567"
    assert parse_amount("1,250.50 ج.م") == 1250.5
    assert parse_amount("١٬٢٥٠٫٥") == 1250.5
    assert parse_amount("مش مبلغ") == -1
    assert parse_amount(-5) == -1
    assert format_amount(1250.5) == "1,250.50 ج.م"
    assert format_amount(1000000, "") == "1,000,000"
    assert len(ANDROID41_COMPONENTS) == 16
check("دوال نقية: مدة وهاتف مصري ومبلغ", _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير مكدسة = رسم_أعمدة_مكدسة([
    {"عنوان": "أساسي", "قيم": [10, 20]},
    {"عنوان": "إضافي", "قيم": [5, 5]}
], ["يناير", "فبراير"], دالة(ق) { ضيف(سجل, طول(ق)) })
حدث_مكدسة(مكدسة, [{"عنوان": "أساسي", "قيم": [12, 22]},
                   {"عنوان": "إضافي", "قيم": [3, 3]}])
اطبع(قيمة_مكدسة(مكدسة)[0]["قيم"])
متغير خطوط = رسم_خطوط_متعددة([
    {"عنوان": "حرارة", "قيم": [20, 25, 23]},
    {"عنوان": "رطوبة", "قيم": [40, 35, 38]}
])
اطبع(طول(قيمة_خطوط_متعددة(خطوط)))
متغير قمع = رسم_قمع([["زيارات", 1000], ["تسجيل", 400],
                      ["شراء", 100]])
اطبع(نسبة_قمع(قمع, "شراء"))
حدث_قمع(قمع, [["زيارات", 2000], ["شراء", 500]])
اطبع(قيمة_قمع(قمع)[1]["قيمة"])
متغير حرارة = رسم_خريطة_حرارة([[1, 5], [9, 3]], ["صباح", "مسا"])
حدث_خريطة_حرارة(حرارة, [[2, 6], [8, 4]])
اطبع(قيمة_خريطة_حرارة(حرارة))
اطبع(سجل)
""")
    assert "[12، 22]" in out, out
    assert "\n10\n" in out, out
    assert "[[2، 6]، [8، 4]]" in out, out
check("رسوم: مكدسة وخطوط وقمع بنسب وحرارة وحدث", _charts)


def _pickers_forms():
    out = run("""
متغير سجل = []
متغير مدة = منتقي_مدة("مدة الدرس", 3600, دالة(ق) { ضيف(سجل, ق) })
زود_مدة(مدة, 900)
عين_مدة(مدة, 999999)
اطبع(قيمة_مدة(مدة) + "|" + نص_مدة(مدة))
متغير شهر = منتقي_شهر_سنة(2026, 12, دالة(ق) { ضيف(سجل, ق) })
اطبع(شهر_سنة_التالي(شهر))
اطبع(شهر_سنة_السابق(شهر))
عين_شهر_سنة(شهر, 2027, 3)
اطبع(قيمة_شهر_سنة(شهر))
متغير هاتف = حقل_هاتف("رقمك", "+20 100 123 4567")
اطبع(قيمة_هاتف(هاتف) + "|" + نص(هل_هاتف_حقل_صحيح(هاتف)))
عين_هاتف(هاتف, "01301234567")
اطبع(هل_هاتف_حقل_صحيح(هاتف))
متغير عملة = حقل_عملة("المصروف", "1,250.50")
عين_مبلغ_عملة(عملة, "٢٠٠٠")
اطبع(قيمة_عملة(عملة) + "|" + نص_عملة(عملة))
متغير وسوم = حقل_وسوم("مهارات", ["تصميم"], 3,
    دالة(ق) { ضيف(سجل, طول(ق)) })
ضف_وسم(وسوم, "برمجة")
احذف_وسم(وسوم, "تصميم")
اطبع(قيمة_وسوم(وسوم))
متغير خطوات = خطوات_نموذج(["بيانات", "عنوان", "تأكيد"], 0,
    دالة(ق) { ضيف(سجل, ق) })
التالي_خطوة(خطوات)
التالي_خطوة(خطوات)
التالي_خطوة(خطوات)
اطبع(قيمة_خطوات(خطوات) + "|" + نص(هل_خطوة_أخيرة(خطوات)))
السابق_خطوة(خطوات)
عين_خطوة(خطوات, "بيانات")
اطبع(قيمة_خطوات(خطوات))
اطبع(سجل)
""")
    assert "86400|24:00:00" in out, out
    assert "2027-01" in out and "2026-12" in out, out
    assert "2027-03" in out, out
    assert "01001234567|صح" in out, out
    assert "2000|2,000 ج.م" in out, out
    assert "[برمجة]" in out, out
    assert "2|صح" in out, out
check("منتقيات ونماذج: مدة وشهر وهاتف وعملة ووسوم وخطوات", _pickers_forms)


def _media():
    out = run("""
متغير سجل = []
متغير معرض = معرض_وسائط([
    {"عنوان": "ساحل", "صورة": "images/gallery-coast.jpg", "نص": "بحر"},
    {"عنوان": "حديقة", "صورة": "images/gallery-garden.jpg"}
], 0, دالة(ق) { ضيف(سجل, ق) })
التالي_معرض(معرض)
التالي_معرض(معرض)
اطبع(قيمة_معرض(معرض) + "|" + عنصر_معرض(معرض)["عنوان"])
السابق_معرض(معرض)
عين_معرض(معرض, "ساحل")
متغير قائمة = قائمة_تشغيل([
    {"عنوان": "أول", "فنان": "فنان", "مدة": 180},
    {"عنوان": "تاني", "مدة": 200},
    {"عنوان": "تالت", "مدة": 210}
], 0, دالة(ق) { ضيف(سجل, ق) })
التالي_مقطع(قائمة)
التالي_مقطع(قائمة)
التالي_مقطع(قائمة)
اطبع(قيمة_قائمة_تشغيل(قائمة) + "|" + مقطع_حالي(قائمة)["عنوان"])
بدل_تكرار_تشغيل(قائمة)
التالي_مقطع(قائمة)
اطبع(قيمة_قائمة_تشغيل(قائمة))
اختر_مقطع(قائمة, "تاني")
بدل_خلط_تشغيل(قائمة)
اطبع(حالة_تشغيل_قائمة(قائمة)["خلط"])
التالي_مقطع(قائمة)
اطبع(قيمة_قائمة_تشغيل(قائمة))
متغير قصص = عارض_قصص([
    {"عنوان": "بداية", "نص": "أهلاً", "مدة": 5},
    {"عنوان": "وسط", "مدة": 5},
    {"عنوان": "نهاية", "مدة": 5}
], دالة(ق) { ضيف(سجل, ق) })
تقدم_قصص(قصص, 7)
اطبع(قيمة_قصص(قصص) + "|" + نص(تقدم_قصة(قصص)))
التالي_قصة(قصص)
تقدم_قصص(قصص, 99)
اطبع(قيمة_قصص(قصص) + "|" + نص(تقدم_قصة(قصص)))
السابق_قصة(قصص)
اطبع(قيمة_قصص(قصص))
اطبع(سجل)
""")
    assert "0|ساحل" in out, out
    assert "2|تالت" in out, out
    assert "1|0.4" in out, out
    assert "2|1" in out, out
check("وسائط: معرض دائري وتشغيل بتكرار وخلط وقصص بتقدم", _media)


def _glass():
    out = run("""
متغير سجل = []
متغير طقس = بطاقة_طقس_زجاجية("القاهرة", 31, "مشمس", [
    {"وقت": "12م", "حرارة": 31}, {"وقت": "3م", "حرارة": 33}
], دالة(ق) { ضيف(سجل, ق["حرارة"]) })
حدث_طقس_زجاجي(طقس, 29, "غائم جزئياً")
اطبع(قيمة_طقس_زجاجي(طقس)["مدينة"] + "|" +
     نص(قيمة_طقس_زجاجي(طقس)["حرارة"]) + "|" +
     طول(قيمة_طقس_زجاجي(طقس)["ساعات"]))
متغير مشغل = مشغل_زجاجي("هدوء الصباح", "حلقة", 120,
    دالة(ق) { ضيف(سجل, ق) })
شغل_مشغل_زجاجي(مشغل)
تقدم_مشغل_زجاجي(مشغل, 30)
اوقف_مشغل_زجاجي(مشغل)
تقدم_مشغل_زجاجي(مشغل, 30)
اطبع(قيمة_مشغل_زجاجي(مشغل) + "|" + حالة_مشغل_زجاجي(مشغل))
عين_موضع_مشغل_زجاجي(مشغل, 110)
بدل_مشغل_زجاجي(مشغل)
تقدم_مشغل_زجاجي(مشغل, 30)
اطبع(قيمة_مشغل_زجاجي(مشغل) + "|" + حالة_مشغل_زجاجي(مشغل))
شغل_مشغل_زجاجي(مشغل)
اطبع(قيمة_مشغل_زجاجي(مشغل) + "|" + حالة_مشغل_زجاجي(مشغل))
متغير لوحة = لوحة_زجاجية_إحصائيات([
    {"عنوان": "مهام", "قيمة": 12, "أيقونة": "check_circle"},
    {"عنوان": "نقاط", "قيمة": 340, "أيقونة": "star"}
], دالة(ق) { ضيف(سجل, طول(ق)) })
عين_إحصائية_زجاجية(لوحة, "مهام", 15)
عين_إحصائية_زجاجية(لوحة, "مهام", 15)
اطبع(قيمة_لوحة_زجاجية(لوحة)[0]["قيمة"])
اطبع(سجل)
""")
    assert "القاهرة|29|2" in out, out
    assert "30|موقوف" in out, out
    assert "120|خلص" in out, out
    assert "0|شغال" in out, out
    assert "\n15\n" in out, out
check("زجاج: طقس ومشغل بحالة ولوحة إحصائيات", _glass)


def _english():
    out = run("""
let g = media_gallery([{"title": "Coast", "image": "images/a.jpg"}])
print(gallery_item(g)["عنوان"])
let p = phone_input("Phone", "01001234567")
print(phone_field_valid(p))
print(format_amount(99.5, "EGP"))
print(len(android41_components()))
""")
    assert "Coast" in out and "صح" in out, out
    assert "99.50 EGP" in out and "\n16" in out, out
check("أسماء إنجليزية بديلة", _english)


def _errors():
    expect_error('متغير م = رسم_أعمدة_مكدسة([{"عنوان": "أ", "قيم": [1, -2]}])',
                 "سالبة")
    expect_error('متغير م = رسم_خطوط_متعددة([{"عنوان": "أ", "قيم": [1]},'
                 ' {"عنوان": "ب", "قيم": [1, 2]}])', "بعدد القيم")
    expect_error('متغير ق = رسم_قمع([["أ", 10], ["ب", 20]])', "تنقص")
    expect_error('متغير ح = رسم_خريطة_حرارة([[1, 2], [3]])', "بعرض واحد")
    expect_error('متغير ش = منتقي_شهر_سنة(2026, 13)', "من 1 لـ12")
    expect_error('متغير ع = حقل_عملة("مبلغ", "مش مبلغ")', "مش مفهوم")
    expect_error('متغير وس = حقل_وسوم("وسوم", ["أ", "أ"])', "مكرر")
    expect_error('متغير وس = حقل_وسوم("وسوم", ["أ"], 1)\nضف_وسم(وس, "ب")',
                 "وصل لآخره")
    expect_error('متغير خ = خطوات_نموذج(["واحدة"])', "خطوات_نموذج")
    expect_error('متغير م = معرض_وسائط([])', "معرض_وسائط")
    expect_error('متغير ق = قائمة_تشغيل(["أ", "أ"])', "مكرر")
    expect_error('متغير ق = عارض_قصص([{"عنوان": "أ", "مدة": 99}])',
                 "من ثانية لـ60")
    expect_error('متغير ل = لوحة_زجاجية_إحصائيات([{"عنوان": "أ", "قيمة": 1}])',
                 "لوحة_زجاجية_إحصائيات")
    expect_error('متغير م = مشغل_زجاجي("حلقة", "فنان", 0)', "موجبة")
    expect_error('متغير ق = رسم_قمع([["أ", 10], ["ب", 5]])\n'
                 'قيمة_معرض(ق)', "محتاجة مكون")
check("أخطاء عربية واضحة لكل مكون", _errors)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص٤١" {
    صفحة "الرئيسية" {
        متغير مكدسة = رسم_أعمدة_مكدسة([{"عنوان": "أ", "قيم": [1, 2]}])
        متغير قمع = رسم_قمع([["أ", 10], ["ب", 5]])
        متغير مدة = منتقي_مدة("مدة", 600)
        متغير هاتف = حقل_هاتف("رقمك")
        متغير معرض = معرض_وسائط([{"عنوان": "ساحل", "صورة": "images/a.jpg"}])
        متغير طقس = بطاقة_طقس_زجاجية("القاهرة", 31, "مشمس")
        متغير مشغل = مشغل_زجاجي("حلقة", "فنان", 120)
        اطبع(قيمة_مدة(مدة))
        اطبع(تنسيق_هاتف_مصري("01001234567"))
        اطبع(طول(مكونات_أندرويد٤١()))
    }
}
""")
    for needle in ("SahlWave41.stackedBarChart(",
                   "SahlWave41.funnelChart(",
                   "SahlWave41.durationPicker(",
                   "SahlWave41.phoneInput(",
                   "SahlWave41.mediaGallery(",
                   "SahlWave41.glassWeatherCard(",
                   "SahlWave41.glassPlayer(",
                   "SahlWave41.durationValue(",
                   "SahlWave41.formatEgyptianPhone(",
                   "import com.sahl.runtime.SahlWave41;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة 41", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة41() {
    متغير أجزاء = []
    ضيف(أجزاء, تنسيق_مدة(3909))
    ضيف(أجزاء, تنسيق_هاتف_مصري("+201001234567"))
    ضيف(أجزاء, نص(هل_هاتف_مصري("01301234567")))
    ضيف(أجزاء, نص(قراءة_مبلغ("1,250.50 ج.م")))
    ضيف(أجزاء, تنسيق_مبلغ(1250.5))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد٤١())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = "1:05:09§0100 123 4567§غلط§1250.5§1,250.50 ج.م§16"


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة41()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة41",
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
        print("  ✓ تطابق Java فعلي: مدة وهاتف ومبلغ على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
