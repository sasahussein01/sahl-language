#!/usr/bin/env python3
# اختبارات موجة S (أندرويد وتصميم): رسوم رصاصة هدف ومنحدر
# ودمبل وأعمدة نقطية، منتقيات منطقة زمنية ولغة واجهة ونظام
# وحدات وتباين، لوحة رمز سري وحقل رمز ترويجي، وبطاقات
# زجاجية وصفة وفندق ودورة ومحفظة ورحلة وطلب.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_s import (ANDROID_S_COMPONENTS,
                              bullet_attainment, convert_unit_system,
                              dumbbell_range, flight_duration_minutes,
                              is_valid_promo, language_direction,
                              normalize_promo, order_progress,
                              slope_change, timezone_offset)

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
    assert bullet_attainment(80, 100) == 80
    assert bullet_attainment(1, 3) == 33.3
    assert bullet_attainment(50, 0) == 0
    assert bullet_attainment(-5, 100) == 0
    assert slope_change(60, 85) == 25
    assert slope_change(70.05, 60) == -10
    assert dumbbell_range(32, 18) == 14
    assert timezone_offset("Africa/Cairo") == 120
    assert timezone_offset("America/New_York") == -300
    assert timezone_offset("Mars/Olympus") == 9999
    assert language_direction("ar-EG") == "rtl"
    assert language_direction("en") == "ltr"
    assert language_direction("xx") == ""
    assert convert_unit_system(100, "km_mi") == 62.14
    assert convert_unit_system(62.14, "mi_km") == 100
    assert convert_unit_system(70, "kg_lb") == 154.32
    assert convert_unit_system(100, "c_f") == 212
    assert convert_unit_system(32, "f_c") == 0
    assert convert_unit_system(5, "غلط") == 0
    assert normalize_promo(" sahl-2026 ") == "SAHL2026"
    assert is_valid_promo("sahl_2026")
    assert not is_valid_promo("ab")
    assert not is_valid_promo("رمز عربي")
    assert flight_duration_minutes("23:30", "03:45") == 255
    assert flight_duration_minutes("09:00", "09:00") == 0
    assert flight_duration_minutes("تسعة", "10:00") == -1
    assert order_progress("اتأكد") == 25
    assert order_progress("اتسلم") == 100
    assert order_progress("ضايع") == -1
    assert len(ANDROID_S_COMPONENTS) == 16
check("دوال نقية: هدف ومنحدر ودمبل ومنطقة ولغة ووحدات ورحلة وطلب",
      _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير رصاصة = رسم_رصاصة_هدف([["مذاكرة", 80, 100], ["رياضة", 30, 60]],
    دالة(قيم) { ضيف(سجل, طول(قيم)) })
اطبع(متوسط_تحقق_رصاصة(رصاصة))
اطبع(قيمة_رصاصة(رصاصة)[0]["تحقق"])
حدث_رصاصة(رصاصة, [["مذاكرة", 90, 100], ["رياضة", 60, 60]])
اطبع(متوسط_تحقق_رصاصة(رصاصة))
متغير منحدر = رسم_منحدر([["رياضيات", 60, 85], ["عربي", 70, 75],
    ["علوم", 80, 78]])
اطبع(أكبر_صعود_منحدر(منحدر)["عنوان"] + "|" +
    نص(أكبر_صعود_منحدر(منحدر)["فرق"]))
حدث_منحدر(منحدر, [["رياضيات", 85, 92], ["عربي", 75, 90]])
اطبع(أكبر_صعود_منحدر(منحدر)["عنوان"])
متغير دمبل = رسم_دمبل([{"عنوان": "حرارة", "أدنى": 18, "أعلى": 32},
    {"عنوان": "رطوبة", "أدنى": 40, "أعلى": 65}])
اطبع(أوسع_مدى_دمبل(دمبل)["عنوان"] + "|" +
    نص(أوسع_مدى_دمبل(دمبل)["مدى"]))
حدث_دمبل(دمبل, [["حرارة", 15, 38], ["رطوبة", 40, 60]])
اطبع(أوسع_مدى_دمبل(دمبل)["عنوان"])
متغير نقطي = رسم_أعمدة_نقطية([["السبت", 5], ["الأحد", 9],
    ["الاثنين", 7]])
اطبع(أعلى_عمود_نقطي(نقطي)["عنوان"] + "|" +
    نص(أعلى_عمود_نقطي(نقطي)["قيمة"]))
حدث_أعمدة_نقطية(نقطي, [["السبت", 12], ["الأحد", 9]])
اطبع(أعلى_عمود_نقطي(نقطي)["عنوان"])
اطبع(سجل)
""")
    assert "\n65\n" in out and "\n80\n" in out, out
    assert "\n95\n" in out and "رياضيات|25" in out, out
    assert "\nعربي\n" in out and "رطوبة|25" in out, out
    assert "\nحرارة\n" in out and "الأحد|9" in out, out
    assert "\nالسبت\n" in out and "[2]" in out, out
check("رسوم: رصاصة بتحقق ومنحدر بصعود ودمبل بمدى ونقطية بقمة",
      _charts)


def _forms():
    out = run("""
متغير سجل = []
متغير منطقة = منتقي_منطقة_زمنية("وقت الدرس", "Africa/Cairo",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع(قيمة_منطقة_زمنية(منطقة) + "|" + نص(إزاحة_منطقة_زمنية(منطقة)))
عين_منطقة_زمنية(منطقة, "Asia/Dubai")
اطبع(إزاحة_منطقة_زمنية(منطقة))
عين_منطقة_زمنية(منطقة, 0)
اطبع(قيمة_منطقة_زمنية(منطقة))
متغير لغة = منتقي_لغة_واجهة("لغة الواجهة")
اطبع(قيمة_لغة_واجهة(لغة) + "|" + اتجاه_لغة_واجهة(لغة))
عين_لغة_واجهة(لغة, "en")
اطبع(اتجاه_لغة_واجهة(لغة))
متغير وحدات = منتقي_نظام_وحدات("نظام الوحدات", "imperial")
اطبع(قيمة_نظام_وحدات(وحدات) + "|" + وحدة_مسافة_نظام(وحدات))
عين_نظام_وحدات(وحدات, "metric")
اطبع(وحدة_مسافة_نظام(وحدات))
متغير رمز = لوحة_رمز_سري("رمز الدخول", 4,
    دالة(قيمة) { ضيف(سجل, قيمة["عدد"]) })
اضغط_رقم_رمز(رمز, "1")
اضغط_رقم_رمز(رمز, 2)
اطبع(قيمة_رمز_سري(رمز)["عدد"] + "|" + نص(هل_اكتمل_رمز(رمز)))
اضغط_رقم_رمز(رمز, "3")
اضغط_رقم_رمز(رمز, "4")
اضغط_رقم_رمز(رمز, "5")
اطبع(قيمة_رمز_سري(رمز)["مقنع"] + "|" + نص(هل_اكتمل_رمز(رمز)))
احذف_رقم_رمز(رمز)
اطبع(قيمة_رمز_سري(رمز)["عدد"])
امسح_كل_رمز(رمز)
اطبع(قيمة_رمز_سري(رمز)["عدد"])
متغير ترويجي = حقل_رمز_ترويجي("رمز الخصم", " sahl-2026 ")
اطبع(قيمة_رمز_ترويجي(ترويجي) + "|" + نص(هل_رمز_ترويجي_صحيح(ترويجي)))
عين_رمز_ترويجي(ترويجي, "eid_50")
اطبع(قيمة_رمز_ترويجي(ترويجي))
عين_رمز_ترويجي(ترويجي, "")
اطبع("[" + قيمة_رمز_ترويجي(ترويجي) + "]|" +
    نص(هل_رمز_ترويجي_صحيح(ترويجي)))
متغير تباين = منتقي_تباين_واجهة("تباين الواجهة", "عالي")
اطبع(قيمة_تباين_واجهة(تباين) + "|" + نص(عامل_تباين_واجهة(تباين)))
عين_تباين_واجهة(تباين, "أقصى")
اطبع(عامل_تباين_واجهة(تباين))
اطبع(سجل)
""")
    assert "Africa/Cairo|120" in out and "\n240\n" in out, out
    assert "ar-EG|rtl" in out and "\nltr\n" in out, out
    assert "imperial|ميل" in out and "\nكم\n" in out, out
    assert "2|غلط" in out and "••••|صح" in out, out
    assert "\n3\n" in out and "\n0\n" in out, out
    assert "SAHL2026|صح" in out and "\nEID50\n" in out, out
    assert "[]|غلط" in out and "عالي|1.25" in out, out
    assert "\n1.5\n" in out, out
check("نماذج: منطقة ولغة ووحدات ورمز مقنع وترويجي وتباين", _forms)


def _glass():
    out = run("""
متغير سجل = []
متغير وصفة = بطاقة_وصفة_زجاجية("كشري بيتي", 45, "images/hero.jpg",
    4, "متوسطة", دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع(قيمة_وصفة_زجاجية(وصفة)["حصص"])
عين_حصص_وصفة_زجاجية(وصفة, 6)
اطبع(قيمة_وصفة_زجاجية(وصفة)["حصص"])
بدل_مفضلة_وصفة(وصفة)
اطبع(قيمة_وصفة_زجاجية(وصفة)["مفضلة"])
متغير فندق = بطاقة_فندق_زجاجية("فندق النيل", 1200,
    "images/gallery-coast.jpg", 3, 4.5)
اطبع(إجمالي_فندق_زجاجي(فندق))
عين_ليالي_فندق(فندق, 2)
اطبع(قيمة_فندق_زجاجي(فندق)["إجمالي"])
متغير دورة = بطاقة_دورة_زجاجية("سهل من الصفر", 20, 5,
    "images/gallery-garden.jpg")
اطبع(نسبة_دورة_زجاجية(دورة))
أكمل_درس_دورة(دورة)
اطبع(قيمة_دورة_زجاجية(دورة)["منجز"] + "|" +
    نص(نسبة_دورة_زجاجية(دورة)))
متغير محفظة = بطاقة_محفظة_زجاجية("محفظتي", 1500)
حركة_محفظة_زجاجية(محفظة, -200)
اطبع(قيمة_محفظة_زجاجية(محفظة)["عرض"])
بدل_إخفاء_رصيد(محفظة)
اطبع(قيمة_محفظة_زجاجية(محفظة)["عرض"])
حركة_محفظة_زجاجية(محفظة, 0)
اطبع(قيمة_محفظة_زجاجية(محفظة)["رصيد"])
متغير رحلة = بطاقة_رحلة_زجاجية("القاهرة إلى دبي", "طيران سهل",
    "23:30", "03:45", "12a", "images/hero.jpg")
اطبع(مدة_رحلة_زجاجية(رحلة))
عين_مقعد_رحلة(رحلة, "14c")
اطبع(قيمة_رحلة_زجاجية(رحلة)["مقعد"])
متغير طلب = بطاقة_طلب_زجاجية("S-100", 640, "اتأكد", 3)
اطبع(نسبة_طلب_زجاجي(طلب))
قدم_حالة_طلب(طلب)
اطبع(قيمة_طلب_زجاجي(طلب)["حالة"] + "|" + نص(نسبة_طلب_زجاجي(طلب)))
قدم_حالة_طلب(طلب)
قدم_حالة_طلب(طلب)
قدم_حالة_طلب(طلب)
اطبع(قيمة_طلب_زجاجي(طلب)["حالة"] + "|" + نص(نسبة_طلب_زجاجي(طلب)))
اطبع(سجل)
""")
    assert "\n4\n" in out and "\n6\n" in out and "\nصح\n" in out, out
    assert "\n3600\n" in out and "\n2400\n" in out, out
    assert "\n25\n" in out and "6|30" in out, out
    assert "1300 ج.م" in out and "••••" in out, out
    assert "\n1300\n" in out and "\n255\n" in out, out
    assert "\n14C\n" in out and "بيتجهز|50" in out, out
    assert "اتسلم|100" in out, out
check("زجاج: وصفة وفندق ودورة ومحفظة ورحلة وطلب", _glass)


def _errors():
    expect_error('رسم_رصاصة_هدف([["أ", 5, 0], ["ب", 1, 2]])', "موجب")
    expect_error('رسم_رصاصة_هدف([["أ", -1, 10], ["ب", 1, 2]])', "سالبة")
    expect_error('رسم_منحدر([["أ", 1, 2]])', "رسم_منحدر")
    expect_error('رسم_دمبل([["أ", 10, 5], ["ب", 1, 2]])', "الأعلى")
    expect_error('رسم_أعمدة_نقطية([["أ", -1], ["ب", 2]])', "سالبة")
    expect_error('رسم_أعمدة_نقطية([["أ", 1], ["أ", 2]])', "مكرر")
    expect_error('منتقي_منطقة_زمنية("أ", "Mars/Olympus")', "مش معروفة")
    expect_error('منتقي_لغة_واجهة("أ", "xx")', "مش معروفة")
    expect_error('منتقي_نظام_وحدات("أ", "غلط")', "مش معروف")
    expect_error('منتقي_تباين_واجهة("أ", "نيون")', "مش معروف")
    expect_error('متغير رمز = لوحة_رمز_سري("أ")\n'
                 'اضغط_رقم_رمز(رمز, "12")', "رقماً واحداً")
    expect_error('حقل_رمز_ترويجي("أ", "ab")', "مش صالحة")
    expect_error('بطاقة_وصفة_زجاجية("أ", 0)', "موجباً")
    expect_error('بطاقة_فندق_زجاجية("أ", -5)', "سالباً")
    expect_error('بطاقة_دورة_زجاجية("أ", 0)', "موجباً")
    expect_error('بطاقة_رحلة_زجاجية("أ", "ب", "تسعة", "10:00")',
                 "HH:MM")
    expect_error('بطاقة_طلب_زجاجية("أ", 100, "ضايع")', "مش معروفة")
    expect_error('بطاقة_طلب_زجاجية("أ", -1)', "سالباً")
    expect_error('قيمة_رصاصة("مش مكون")', "رسم_رصاصة_هدف")
check("أخطاء عربية: رسوم ومنتقيات وحقول وزجاج", _errors)


def _semantic():
    expect_error('رسم_دمبل([["أ", 10, 5], ["ب", 1, 2]])', "الأعلى")
    expect_error('منتقي_منطقة_زمنية("أ", "Mars/Olympus")', "مش معروفة")
    expect_error('منتقي_لغة_واجهة("أ", "xx")', "مش معروفة")
    expect_error('حقل_رمز_ترويجي("أ", "ab")', "مش صالحة")
    expect_error('بطاقة_رحلة_زجاجية("أ", "ب", "تسعة", "10:00")',
                 "HH:MM")
    expect_error('بطاقة_طلب_زجاجية("أ", 100, "ضايع")', "مش معروفة")
check("فحص دلالي للحرفيات قبل التشغيل", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير رصاصة = رسم_رصاصة_هدف([["أ", 5, 10], ["ب", 3, 10]])
        متغير منحدر = رسم_منحدر([["أ", 1, 4], ["ب", 2, 3]])
        متغير دمبل = رسم_دمبل([["أ", 1, 9], ["ب", 2, 5]])
        متغير نقطي = رسم_أعمدة_نقطية([["أ", 5], ["ب", 9]])
        متغير منطقة = منتقي_منطقة_زمنية("منطقة")
        متغير لغة = منتقي_لغة_واجهة("لغة")
        متغير وحدات = منتقي_نظام_وحدات("وحدات")
        متغير رمز = لوحة_رمز_سري("رمز")
        متغير ترويجي = حقل_رمز_ترويجي("خصم")
        متغير تباين = منتقي_تباين_واجهة("تباين")
        متغير وصفة = بطاقة_وصفة_زجاجية("كشري", 45)
        متغير فندق = بطاقة_فندق_زجاجية("فندق", 1200)
        متغير دورة = بطاقة_دورة_زجاجية("دورة", 20)
        متغير محفظة = بطاقة_محفظة_زجاجية("محفظة", 1500)
        متغير رحلة = بطاقة_رحلة_زجاجية("مسار", "شركة", "09:00", "11:30")
        متغير طلب = بطاقة_طلب_زجاجية("S-1", 640)
        اطبع(قيمة_رصاصة(رصاصة))
        اطبع(نظف_رمز_ترويجي("sahl-2026"))
        اطبع(طول(مكونات_أندرويد_س()))
    }
}
""")
    for needle in ("SahlWaveS.bulletChart(",
                   "SahlWaveS.slopeChart(",
                   "SahlWaveS.dumbbellChart(",
                   "SahlWaveS.lollipopChart(",
                   "SahlWaveS.timezonePicker(",
                   "SahlWaveS.languagePicker(",
                   "SahlWaveS.unitSystemPicker(",
                   "SahlWaveS.pinPad(",
                   "SahlWaveS.promoCodeInput(",
                   "SahlWaveS.contrastPicker(",
                   "SahlWaveS.glassRecipeCard(",
                   "SahlWaveS.glassHotelCard(",
                   "SahlWaveS.glassCourseCard(",
                   "SahlWaveS.glassWalletCard(",
                   "SahlWaveS.glassFlightCard(",
                   "SahlWaveS.glassOrderCard(",
                   "SahlWaveS.bulletValue(",
                   "SahlWaveS.normalizePromo(",
                   "import com.sahl.runtime.SahlWaveS;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة S", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة_س() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(احسب_تحقق_هدف(1, 3)))
    ضيف(أجزاء, نص(فرق_منحدر(60, 85)))
    ضيف(أجزاء, نص(مدى_دمبل(32, 18)))
    ضيف(أجزاء, نص(إزاحة_منطقة("Africa/Cairo")))
    ضيف(أجزاء, اتجاه_رمز_لغة("ar-EG"))
    ضيف(أجزاء, نص(حول_وحدة_نظام(100, "km_mi")))
    ضيف(أجزاء, نص(حول_وحدة_نظام(70, "kg_lb")))
    ضيف(أجزاء, نظف_رمز_ترويجي(" sahl-2026 "))
    ضيف(أجزاء, نص(هل_صيغة_ترويجي("ab")))
    ضيف(أجزاء, نص(مدة_رحلة_دقائق("23:30", "03:45")))
    ضيف(أجزاء, نص(تقدم_حالة_طلب("بيتجهز")))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_س())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = "33.3§25§14§120§rtl§62.14§154.32§SAHL2026§غلط§255§50§16"


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_س()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_س",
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
        print("  ✓ تطابق Java فعلي: هدف ووحدات ورحلة وطلب على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
