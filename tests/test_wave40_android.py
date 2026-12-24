#!/usr/bin/env python3
# اختبارات موجة 40 (أندرويد وتصميم): رسوم متقدمة وتقويم وكانبان
# وملفات ووسائط وجدول وشجرة ولوحة ألوان ورمز وتوقيع.
# حدود: المفسر حالة ومعاينة نصية؛ الرسم واللمس والمؤقت في APK.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave40_android import (ANDROID40_COMPONENTS,
                                     days_in_month, first_weekday,
                                     format_size, percent_change)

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
    assert days_in_month(2024, 2) == 29
    assert days_in_month(2026, 2) == 28
    assert days_in_month(2026, 4) == 30
    assert days_in_month(2026, 13) == 0
    assert first_weekday(2026, 12) == 1  # 1 ديسمبر 2026 ثلاثاء
    assert first_weekday(2024, 2) == 3   # 1 فبراير 2024 خميس
    assert first_weekday(2026, 13) == -1
    assert format_size(512) == "512 B"
    assert format_size(1536) == "1.5 KB"
    assert format_size(2048) == "2 KB"
    assert format_size(5 * 1024 * 1024) == "5 MB"
    assert percent_change(80, 100) == 25
    assert percent_change(100, 75) == -25
    assert percent_change(0, 0) == 0
    assert percent_change(0, 5) == 100
    assert len(ANDROID40_COMPONENTS) == 14
check("دوال نقية: أيام شهر وأول يوم وحجم ونسبة تغير", _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير رادار = رسم_رادار([80, 60, 120, 45], ["سرعة", "قوة", "دقة", "تحمل"], 100, دالة(ق) { ضيف(سجل, طول(ق)) })
اطبع(قيمة_رادار(رادار))
حدث_رادار(رادار, [10, 20, 30, 40])
متغير تشتت = رسم_تشتت([[1, 2], {"س": 3, "ص": 5}])
اطبع(قيمة_تشتت(تشتت))
متغير شموع = رسم_شموع([{"فتح": 10, "أعلى": 14, "أدنى": 9, "إغلاق": 13}, [13, 15, 12, 12]])
اطبع(طول(قيمة_شموع(شموع)))
متغير منطقة = رسم_منطقة([3, 7, 5, 9])
حدث_رسم_منطقة(منطقة, [1, 2])
اطبع(قيمة_منطقة(منطقة))
اطبع(سجل)
""")
    assert "[80، 60، 100، 45]" in out, out
    assert "[[1، 2]، [3، 5]]" in out, out
    assert "[1، 2]" in out, out
check("رسوم متقدمة: رادار مقيد وتشتت وشموع ومنطقة وحدث", _charts)


def _calendar_kanban():
    out = run("""
متغير سجل = []
متغير تقويم = عرض_تقويم(2026, 12, [5, 12, "2026-12-20"], دالة(ق) { ضيف(سجل, ق) })
عين_يوم_تقويم(تقويم, 5)
اطبع(قيمة_تقويم(تقويم) + "|" + شهر_تقويم(تقويم))
اطبع(شهر_التالي_تقويم(تقويم))
اطبع(شهر_السابق_تقويم(تقويم))
متغير لوحة = لوحة_كانبان([
    {"عنوان": "جديد", "بطاقات": ["تصميم", "بحث"]},
    {"عنوان": "شغال", "بطاقات": []},
    {"عنوان": "خلص", "بطاقات": ["نشر"]}
], دالة(ق) { ضيف(سجل, ق["بطاقة"] + "->" + ق["عمود"]) })
انقل_بطاقة_كانبان(لوحة, "تصميم", "شغال")
انقل_بطاقة_كانبان(لوحة, "تصميم", "شغال")
اطبع(قيمة_كانبان(لوحة))
اطبع(سجل)
""")
    assert "2026-12-05|2026-12" in out, out
    assert "2027-01" in out and "2026-12" in out, out
    assert "تصميم->شغال" in out, out
    assert out.count("تصميم->شغال") == 1, out
check("تقويم باختيار وتنقل شهور وكانبان بنقل ورد مرة", _calendar_kanban)


def _files_media_wave():
    out = run("""
متغير سجل = []
متغير ملفات = متصفح_ملفات([
    {"اسم": "صور", "نوع": "مجلد", "أبناء": [
        {"اسم": "ساحل.jpg", "نوع": "ملف", "حجم": 2048},
        {"اسم": "حديقة.jpg", "نوع": "ملف", "حجم": 1536}
    ]},
    {"اسم": "ملاحظات.txt", "نوع": "ملف", "حجم": 512}
], دالة(ق) { ضيف(سجل, ق) })
اطبع(مسار_ملفات(ملفات) + "|" + نص(عناصر_ملفات(ملفات)))
اطبع(اختر_عنصر_ملفات(ملفات, "صور"))
اطبع(عناصر_ملفات(ملفات))
اختر_عنصر_ملفات(ملفات, "ساحل.jpg")
اطبع(قيمة_ملفات(ملفات))
اطبع(ارجع_مجلد_ملفات(ملفات))
متغير وسائط = تحكم_وسائط("حلقة هادية", 90, دالة(ق) { ضيف(سجل, ق) })
شغل_وسائط(وسائط)
تقدم_وسائط(وسائط, 30)
اطبع(نص(قيمة_وسائط(وسائط)) + "|" + حالة_وسائط(وسائط))
عين_موضع_وسائط(وسائط, 999)
تقدم_وسائط(وسائط, 1)
اطبع(حالة_وسائط(وسائط))
التالي_وسائط(وسائط)
اطبع(نص(قيمة_وسائط(وسائط)) + "|" + حالة_وسائط(وسائط))
متغير موجة = موجة_صوتية([0.2, 0.5, 0.9, 0.4, 0.7, 0.3, 0.8, 0.6], 0.25, دالة(ق) { ضيف(سجل, ق) })
عين_تقدم_موجة(موجة, 1.5)
اطبع(قيمة_موجة(موجة))
اطبع(سجل)
""")
    assert "/صور" in out, out
    assert "/صور/ساحل.jpg" in out, out
    assert "30|شغال" in out, out
    assert "خلص" in out, out
    assert "0|موقوف" in out, out
check("متصفح ملفات تنقل واختيار ووسائط حالة وموجة مقيدة",
      _files_media_wave)


def _table_tree_palette():
    out = run("""
متغير سجل = []
متغير جدول = جدول_بيانات(["الاسم", "النقاط"], [
    ["سارة", 90], ["عمر", 75], ["ليلى", 95]
], دالة(ق) { ضيف(سجل, ق) })
رتب_جدول(جدول, "النقاط")
اطبع(قيمة_جدول(جدول))
اطبع(ترتيب_جدول(جدول))
رتب_جدول(جدول, "النقاط")
اطبع(ترتيب_جدول(جدول))
اضغط_صف_جدول(جدول, 0)
متغير شجرة = شجرة_عناصر([
    {"عنوان": "مشروع", "أبناء": [
        {"عنوان": "شاشات", "أبناء": ["الرئيسية", "الإعدادات"]},
        "ملاحظات"
    ]}
], دالة(ق) { ضيف(سجل, ق) })
وسع_عقدة_شجرة(شجرة, "مشروع")
بدل_عقدة_شجرة(شجرة, "شاشات")
اطبع(قيمة_شجرة(شجرة))
اطو_عقدة_شجرة(شجرة, "مشروع")
اطبع(قيمة_شجرة(شجرة))
متغير لوحة = لوحة_ألوان(["#256B57", "#D9A441", "#B3543F"], "#D9A441", دالة(ق) { ضيف(سجل, ق) })
عين_لون_لوحة(لوحة, "#D9A441")
اضغط_لون_لوحة(لوحة, 0)
اطبع(قيمة_لوحة_ألوان(لوحة))
اطبع(سجل)
""")
    assert "عمر" in out and out.index("عمر") < out.index("سارة"), out
    assert "النقاط:تصاعدي" in out, out
    assert "النقاط:تنازلي" in out, out
    assert "[مشروع، شاشات]" in out, out
    assert "[شاشات]" in out, out
    assert "#256B57" in out, out
check("جدول ترتيب وضغط وشجرة طي ولوحة ألوان", _table_tree_palette)


def _otp_signature():
    out = run("""
متغير سجل = []
متغير رمز = إدخال_رمز(4, دالة(ق) { ضيف(سجل, ق) })
اضف_رقم_رمز(رمز, "١")
عين_رمز(رمز, "12a34")
اطبع(قيمة_رمز(رمز) + "|" + نص(هل_رمز_كامل(رمز)))
عين_رمز(رمز, "1234")
امسح_رقم_رمز(رمز)
اطبع(قيمة_رمز(رمز))
امسح_رمز(رمز)
اطبع(نص(طول(قيمة_رمز(رمز))))
متغير توقيع = لوحة_توقيع("توقيع العميل", دالة(ق) { ضيف(سجل, ق) })
اطبع(نص(هل_توقيع_فاضي(توقيع)))
ضف_خط_توقيع(توقيع)
ضف_خط_توقيع(توقيع)
اطبع(نص(قيمة_توقيع(توقيع)) + "|" + نص(هل_توقيع_فاضي(توقيع)))
امسح_توقيع(توقيع)
اطبع(نص(قيمة_توقيع(توقيع)))
اطبع(سجل)
""")
    assert "1234|صح" in out, out
    assert out.count("1234") >= 1, out
    assert "2|غلط" in out, out
check("رمز تحقق أرقام عربية واكتمال مرة وتوقيع خطوط ومسح",
      _otp_signature)


def _errors():
    expect_error('متغير ر = رسم_رادار([1, 2])', "رسم_رادار")
    expect_error('متغير ش = رسم_شموع([{"فتح": 10, "أعلى": 11, '
                 '"أدنى": 9, "إغلاق": 13}])', "شمعة غلط")
    expect_error('متغير ت = عرض_تقويم(2026, 13)', "الشهر من 1")
    expect_error('متغير ت = عرض_تقويم(2026, 2)\n'
                 'عين_يوم_تقويم(ت, 30)', "مش في شهر")
    expect_error('متغير ك = لوحة_كانبان([{"عنوان": "أ", '
                 '"بطاقات": ["س"]}, {"عنوان": "ب", '
                 '"بطاقات": ["س"]}])', "مكررة")
    expect_error('متغير م = متصفح_ملفات([{"اسم": "أ/ب", '
                 '"نوع": "ملف"}])', "«/»")
    expect_error('متغير وس = تحكم_وسائط("x", 0)', "موجبة")
    expect_error('متغير ج = جدول_بيانات(["أ", "ب"], [["س"]])',
                 "بعدد الأعمدة")
    expect_error('متغير ش = شجرة_عناصر(["أ", "أ"])', "مكررة")
    expect_error('متغير ل = لوحة_ألوان(["أحمر", "#256B57"])',
                 "#RRGGBB")
    expect_error('متغير ر = إدخال_رمز(3)', "من 4 لـ8")
    expect_error('متغير ر = رسم_رادار([1, 2, 3])\n'
                 'قيمة_تقويم(ر)', "محتاجة مكون")
check("أخطاء عربية واضحة لكل مكون", _errors)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص٤٠" {
    صفحة "الرئيسية" {
        متغير رادار = رسم_رادار([80, 60, 90], ["أ", "ب", "ج"], 100)
        متغير تقويم = عرض_تقويم(2026, 12, [5])
        متغير كانبان = لوحة_كانبان([{"عنوان": "جديد", "بطاقات": ["مهمة"]}])
        متغير ملفات = متصفح_ملفات([{"اسم": "صور", "نوع": "مجلد", "أبناء": []}])
        متغير وسائط = تحكم_وسائط("حلقة", 90)
        متغير رمز = إدخال_رمز(6)
        متغير توقيع = لوحة_توقيع("التوقيع")
        اطبع(قيمة_تقويم(تقويم))
        اطبع(أيام_في_شهر(2024, 2))
        اطبع(طول(مكونات_أندرويد٤٠()))
    }
}
""")
    for needle in ("SahlWave40.radarChart(", "SahlWave40.calendarView(",
                   "SahlWave40.kanbanBoard(",
                   "SahlWave40.fileBrowser(",
                   "SahlWave40.mediaControls(",
                   "SahlWave40.otpInput(",
                   "SahlWave40.signaturePad(",
                   "SahlWave40.calendarValue(",
                   "SahlWave40.daysInMonth(",
                   "import com.sahl.runtime.SahlWave40;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة 40", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة40() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(أيام_في_شهر(2024, 2)))
    ضيف(أجزاء, نص(أول_يوم_في_شهر(2026, 12)))
    ضيف(أجزاء, تنسيق_حجم(1536))
    ضيف(أجزاء, نص(نسبة_تغير(80, 100)))
    ضيف(أجزاء, نص(نسبة_تغير(100, 75)))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد٤٠())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = "29§1§1.5 KB§25§-25§14"


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة40()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة40",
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
        print("  ✓ تطابق Java فعلي: تقويم وحجم ونسبة على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
