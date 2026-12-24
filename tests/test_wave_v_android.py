#!/usr/bin/env python3
# اختبارات موجة V (أندرويد وتصميم): رسوم موجات كثافة وحلقات
# متحدة وأعمدة مرآة وخط درجي، منتقيات صعوبة وعائلة خط ودقة
# عرض ومعدل إطارات، حقل رابط موقع وحقل قوة كلمة سر، وبطاقات
# زجاجية كتاب وموعد عيادة ومحصول وإصلاح وتذكرة واشتراك نادٍ.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، وكلمة
# السر مابترجعش خاماً في قيمة الحقل.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_v import (ANDROID_V_COMPONENTS,
                              density_peak_ratio, difficulty_factor,
                              font_fallback, frame_ms,
                              gym_renewal_needed, irrigation_liters,
                              is_valid_url, late_book_fine,
                              mirror_diff, museum_group_discount,
                              normalize_url, password_level,
                              password_points, queue_wait_minutes,
                              resolution_megapixels, resolution_size,
                              ring_percent, step_jump, url_host)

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
    assert density_peak_ratio([2, 4, 6]) == 1.5
    assert density_peak_ratio([]) == 0
    assert density_peak_ratio([0, 0]) == 0
    assert ring_percent(30, 60) == 50
    assert ring_percent(120, 100) == 100
    assert ring_percent(5, 0) == 0
    assert mirror_diff(9, 4) == 5
    assert step_jump(10, 7) == -3
    assert difficulty_factor("خبير") == 3
    assert difficulty_factor("متوسط") == 1.5
    assert difficulty_factor("مستحيل") == 0
    assert font_fallback("mono") == "JetBrains Mono, monospace"
    assert font_fallback("غلط") == ""
    assert resolution_size("1080p") == {
        "رمز": "1080p", "عرض": 1920, "ارتفاع": 1080}
    assert resolution_size("8k")["عرض"] == 0
    assert resolution_megapixels("4k") == 8.29
    assert frame_ms(60) == 16.67
    assert frame_ms(24) == 41.67
    assert frame_ms(0) == 0
    assert normalize_url("Example.COM/path") == \
        "https://example.com/path"
    assert normalize_url("http://a.b.co/x") == "https://a.b.co/x"
    assert normalize_url("ftp://example.com") == ""
    assert normalize_url("مش رابط") == ""
    assert is_valid_url("example.com")
    assert not is_valid_url("localhost")
    assert url_host("example.com/a") == "example.com"
    assert password_points("abc") == 23
    assert password_level("abc") == "ضعيفة"
    assert password_points("Abcdef1!xYz9") == 90
    assert password_level("Abcdef1!xYz9") == "ممتازة"
    assert late_book_fine(3) == 15
    assert late_book_fine(-2) == 0
    assert queue_wait_minutes(5) == 40
    assert queue_wait_minutes(5, 7) == 28
    assert queue_wait_minutes(1) == 0
    assert irrigation_liters(2, 35) == 4200
    assert irrigation_liters(2, 80) == 0
    assert museum_group_discount(4) == 0
    assert museum_group_discount(5) == 10
    assert museum_group_discount(12) == 20
    assert gym_renewal_needed(2, 12)
    assert not gym_renewal_needed(3, 12)
    assert len(ANDROID_V_COMPONENTS) == 16
check("دوال نقية: كثافة وحلقات ودقة ورابط وكلمة سر وبطاقات",
      _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير كثافة = رسم_موجات_كثافة([
    ["مذاكرة", [2, 5, 8, 6]], ["رياضة", [1, 3, 4, 3]],
    {"عنوان": "قراءة", "قيم": [4, 4, 5, 7]}],
    دالة(قيم) { ضيف(سجل, طول(قيم)) })
اطبع(أقوى_موجة_كثافة(كثافة)["عنوان"] + "|" +
    نص(أقوى_موجة_كثافة(كثافة)["مجموع"]))
اطبع(قيمة_موجات_كثافة(كثافة)[0]["متوسط"])
حدث_موجات_كثافة(كثافة, [["مذاكرة", [9, 9, 9]],
    ["رياضة", [1, 2, 3]]])
اطبع(أقوى_موجة_كثافة(كثافة)["عنوان"])
متغير حلقات = رسم_حلقات_متحدة([["حركة", 80, 100],
    ["مذاكرة", 45, 50], ["نوم", 6, 8]])
اطبع(أكمل_حلقة(حلقات)["عنوان"] + "|" +
    نص(أكمل_حلقة(حلقات)["نسبة"]))
حدث_حلقات(حلقات, [["حركة", 100, 100], ["مذاكرة", 40, 50]])
اطبع(أكمل_حلقة(حلقات)["عنوان"])
متغير مرآة = رسم_أعمدة_مرآة([["السبت", 9, 4],
    ["الأحد", 3, 8], ["الاثنين", 6, 6]])
اطبع(أكبر_فرق_مرآة(مرآة)["عنوان"] + "|" +
    نص(أكبر_فرق_مرآة(مرآة)["فرق"]))
حدث_مرآة(مرآة, [["السبت", 2, 9], ["الأحد", 3, 4]])
اطبع(أكبر_فرق_مرآة(مرآة)["عنوان"] + "|" +
    نص(قيمة_مرآة(مرآة)[0]["مجموع"]))
متغير درجي = رسم_خط_درجي([["يناير", 10], ["فبراير", 14],
    ["مارس", 9], ["أبريل", 20]])
اطبع(أكبر_قفزة_درجية(درجي)["عنوان"] + "|" +
    نص(أكبر_قفزة_درجية(درجي)["تغير"]))
حدث_درجي(درجي, [["يناير", 20], ["فبراير", 5]])
اطبع(أكبر_قفزة_درجية(درجي)["تغير"])
اطبع(سجل)
""")
    assert "مذاكرة|21" in out and "\n5.3\n" in out, out
    assert "\nمذاكرة\n" in out and "مذاكرة|90" in out, out
    assert "\nحركة\n" in out and "السبت|5" in out, out
    assert "السبت|11" in out and "أبريل|11" in out, out
    assert "\n-15\n" in out and "[2]" in out, out
check("رسوم: كثافة بمجموع وحلقات بنسبة ومرآة بفرق ودرجي بقفزة",
      _charts)


def _forms():
    out = run("""
متغير سجل = []
متغير صعوبة = منتقي_مستوى_صعوبة("صعوبة التمرين", "صعب",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع(قيمة_مستوى_صعوبة(صعوبة) + "|" +
    نص(عامل_صعوبة_منتقي(صعوبة)))
عين_مستوى_صعوبة(صعوبة, "خبير")
اطبع(عامل_صعوبة_منتقي(صعوبة))
عين_مستوى_صعوبة(صعوبة, 0)
اطبع(قيمة_مستوى_صعوبة(صعوبة))
متغير خط = منتقي_عائلة_خط("عائلة الخط")
اطبع(قيمة_عائلة_خط(خط))
عين_عائلة_خط(خط, "serif")
اطبع(احتياطي_عائلة_خط(خط))
متغير دقة = منتقي_دقة_عرض("دقة الفيديو", "720p")
اطبع(قيمة_دقة_عرض(دقة) + "|" +
    نص(أبعاد_دقة_منتقي(دقة)["عرض"]))
عين_دقة_عرض(دقة, "4k")
اطبع(أبعاد_دقة_منتقي(دقة)["ارتفاع"])
متغير إطارات = منتقي_معدل_إطارات("معدل الإطارات")
اطبع(قيمة_معدل_إطارات(إطارات) + "|" +
    نص(زمن_إطار_منتقي(إطارات)))
عين_معدل_إطارات(إطارات, "120")
اطبع(زمن_إطار_منتقي(إطارات))
متغير رابط = حقل_رابط_موقع("موقعك", "Example.COM/blog",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع(قيمة_رابط_موقع(رابط) + "|" + مضيف_رابط_موقع(رابط))
عين_رابط_موقع(رابط, "http://sahl.example.org")
اطبع(قيمة_رابط_موقع(رابط) + "|" +
    نص(هل_رابط_موقع_صحيح(رابط)))
عين_رابط_موقع(رابط, "")
اطبع("[" + قيمة_رابط_موقع(رابط) + "]")
متغير كلمة = حقل_قوة_كلمة_سر("كلمة سر جديدة", "abc",
    دالة(قيمة) { ضيف(سجل, قيمة["مستوى"]) })
اطبع(قيمة_قوة_كلمة_سر(كلمة)["مستوى"] + "|" +
    نص(نقاط_حقل_كلمة_سر(كلمة)))
عين_قوة_كلمة_سر(كلمة, "Abcdef1!xYz9")
اطبع(قيمة_قوة_كلمة_سر(كلمة)["مستوى"] + "|" +
    قيمة_قوة_كلمة_سر(كلمة)["مقنع"])
اطبع(سجل)
""")
    assert "صعب|2" in out and "\n3\n" in out, out
    assert "\nسهل\n" in out and "\nplex\n" in out, out
    assert "Noto Naskh Arabic, Georgia, serif" in out, out
    assert "720p|1280" in out and "\n2160\n" in out, out
    assert "60|16.67" in out and "\n8.33\n" in out, out
    assert "https://example.com/blog|example.com" in out, out
    assert "https://sahl.example.org|صح" in out, out
    assert "[]\n" in out and "ضعيفة|23" in out, out
    assert "ممتازة|••••••••••••" in out, out
    assert "Abcdef1!xYz9" not in out, out
check("نماذج: صعوبة وخط ودقة وإطارات ورابط وقوة كلمة سر مقنعة",
      _forms)


def _glass():
    out = run("""
متغير سجل = []
متغير كتاب = بطاقة_كتاب_مكتبة("ألف ليلة", "حكايات شعبية",
    320, "images/hero.jpg", غلط,
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع(قيمة_كتاب_مكتبة(كتاب)["مستعار"])
بدل_استعارة_كتاب(كتاب)
اطبع(قيمة_كتاب_مكتبة(كتاب)["أيام"])
مدد_إعارة_كتاب(كتاب)
اطبع(قيمة_كتاب_مكتبة(كتاب)["أيام"])
بدل_استعارة_كتاب(كتاب)
اطبع(قيمة_كتاب_مكتبة(كتاب)["أيام"])
متغير موعد = بطاقة_موعد_عيادة("عيادة النور", "د. سارة",
    "10:30", 5, "images/gallery-garden.jpg")
اطبع(قيمة_موعد_عيادة(موعد)["انتظار_دقائق"])
قدم_دور_عيادة(موعد)
اطبع(قيمة_موعد_عيادة(موعد)["دور"] + "|" +
    نص(قيمة_موعد_عيادة(موعد)["قبل_دورك"]))
بدل_تأكيد_موعد(موعد)
اطبع(قيمة_موعد_عيادة(موعد)["مؤكد"])
متغير محصول = بطاقة_محصول_مزرعة("قمح", 2, 35,
    "images/gallery-coast.jpg")
اطبع(حالة_محصول_مزرعة(محصول) + "|" +
    نص(قيمة_محصول_مزرعة(محصول)["ماء_ري_لتر"]))
عين_رطوبة_محصول(محصول, 75)
اطبع(حالة_محصول_مزرعة(محصول) + "|" +
    نص(قيمة_محصول_مزرعة(محصول)["ماء_ري_لتر"]))
عين_رطوبة_محصول(محصول, 10)
اطبع(حالة_محصول_مزرعة(محصول))
متغير إصلاح = بطاقة_إصلاح_ورشة("غسالة", 850, 80,
    "images/hero.jpg")
قدم_إصلاح_ورشة(إصلاح)
اطبع(قيمة_إصلاح_ورشة(إصلاح)["تقدم"] + "|" +
    قيمة_إصلاح_ورشة(إصلاح)["حالة"])
قدم_إصلاح_ورشة(إصلاح)
قدم_إصلاح_ورشة(إصلاح)
اطبع(قيمة_إصلاح_ورشة(إصلاح)["حالة"])
عين_تكلفة_إصلاح(إصلاح, 900)
اطبع(قيمة_إصلاح_ورشة(إصلاح)["تكلفة"])
متغير تذكرة = بطاقة_تذكرة_متحف("المتحف المصري", 100, 4,
    "images/gallery-coast.jpg")
اطبع(إجمالي_تذكرة_متحف(تذكرة))
عين_زوار_متحف(تذكرة, 5)
اطبع(قيمة_تذكرة_متحف(تذكرة)["خصم"] + "|" +
    نص(إجمالي_تذكرة_متحف(تذكرة)))
عين_زوار_متحف(تذكرة, 10)
اطبع(إجمالي_تذكرة_متحف(تذكرة))
متغير نادي = بطاقة_اشتراك_نادي("نادي الحي", 12, 9,
    "images/gallery-garden.jpg")
اطبع(حصص_باقية_نادي(نادي) + "|" +
    نص(قيمة_اشتراك_نادي(نادي)["تجديد_قريب"]))
استخدم_حصة_نادي(نادي)
اطبع(حصص_باقية_نادي(نادي) + "|" +
    نص(قيمة_اشتراك_نادي(نادي)["تجديد_قريب"]))
استخدم_حصة_نادي(نادي)
استخدم_حصة_نادي(نادي)
استخدم_حصة_نادي(نادي)
اطبع(حصص_باقية_نادي(نادي))
اطبع(سجل)
""")
    assert "\nغلط\n" in out and "\n14\n" in out, out
    assert "\n21\n" in out and "\n0\n" in out, out
    assert "\n40\n" in out and "4|3" in out, out
    assert "\nصح\n" in out and "مناسب|4200" in out, out
    assert "رطب|0" in out and "\nجاف\n" in out, out
    assert "90|جاري" in out and "\nخلص\n" in out, out
    assert "\n900\n" in out and "\n400\n" in out, out
    assert "10|450" in out and "\n800\n" in out, out
    assert "3|غلط" in out and "2|صح" in out, out
    assert "[صح، {اسم: ألف ليلة" in out and "غلط]" in out, out
check("زجاج: كتاب وموعد ومحصول وإصلاح وتذكرة واشتراك نادٍ",
      _glass)


def _errors():
    expect_error('رسم_موجات_كثافة([["أ", [1, 2]], ["ب", [1, 2, 3]]])',
                 "3 لـ24")
    expect_error('رسم_موجات_كثافة([["أ", [1, -2, 3]], '
                 '["ب", [1, 2, 3]]])', "سالبة")
    expect_error('رسم_حلقات_متحدة([["أ", 5, 0], ["ب", 1, 2]])',
                 "موجب")
    expect_error('رسم_أعمدة_مرآة([["أ", -1, 2], ["ب", 1, 2]])',
                 "سالبة")
    expect_error('رسم_خط_درجي([["أ", 1]])', "رسم_خط_درجي")
    expect_error('رسم_خط_درجي([["أ", 1], ["أ", 2]])', "مكرر")
    expect_error('منتقي_مستوى_صعوبة("أ", "مستحيل")', "مش معروف")
    expect_error('منتقي_عائلة_خط("أ", "comic")', "مش معروفة")
    expect_error('منتقي_دقة_عرض("أ", "8k")', "مش معروفة")
    expect_error('منتقي_معدل_إطارات("أ", "90")', "مش معروف")
    expect_error('حقل_رابط_موقع("أ", "مش رابط")', "مش صالح")
    expect_error('بطاقة_كتاب_مكتبة("أ", "ب", 0)', "موجباً")
    expect_error('بطاقة_موعد_عيادة("أ", "ب", "عشرة", 3)', "HH:MM")
    expect_error('بطاقة_موعد_عيادة("أ", "ب", "10:00", 0)',
                 "يبدأ من 1")
    expect_error('بطاقة_محصول_مزرعة("أ", 0, 50)', "موجبة")
    expect_error('بطاقة_إصلاح_ورشة("أ", -5, 10)', "سالبة")
    expect_error('بطاقة_تذكرة_متحف("أ", -5)', "سالباً")
    expect_error('بطاقة_اشتراك_نادي("أ", 0)', "موجبة")
    expect_error('قيمة_حلقات("مش مكون")', "رسم_حلقات_متحدة")
check("أخطاء عربية: رسوم ومنتقيات وحقول وزجاج", _errors)


def _semantic():
    expect_error('رسم_حلقات_متحدة([["أ", 5, 0], ["ب", 1, 2]])',
                 "موجب")
    expect_error('منتقي_مستوى_صعوبة("أ", "مستحيل")', "مش معروف")
    expect_error('منتقي_دقة_عرض("أ", "8k")', "مش معروفة")
    expect_error('حقل_رابط_موقع("أ", "مش رابط")', "مش صالح")
    expect_error('بطاقة_موعد_عيادة("أ", "ب", "عشرة", 3)', "HH:MM")
    expect_error('بطاقة_كتاب_مكتبة("أ", "ب", 0)', "موجباً")
check("فحص دلالي للحرفيات قبل التشغيل", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير كثافة = رسم_موجات_كثافة([["أ", [1, 2, 3]],
            ["ب", [2, 3, 4]]])
        متغير حلقات = رسم_حلقات_متحدة([["أ", 5, 10], ["ب", 3, 10]])
        متغير مرآة = رسم_أعمدة_مرآة([["أ", 5, 3], ["ب", 2, 6]])
        متغير درجي = رسم_خط_درجي([["أ", 5], ["ب", 9]])
        متغير صعوبة = منتقي_مستوى_صعوبة("صعوبة")
        متغير خط = منتقي_عائلة_خط("خط")
        متغير دقة = منتقي_دقة_عرض("دقة")
        متغير إطارات = منتقي_معدل_إطارات("إطارات")
        متغير رابط = حقل_رابط_موقع("رابط")
        متغير كلمة = حقل_قوة_كلمة_سر("كلمة")
        متغير كتاب = بطاقة_كتاب_مكتبة("كتاب", "مؤلف", 200)
        متغير موعد = بطاقة_موعد_عيادة("عيادة", "طبيب", "10:00", 3)
        متغير محصول = بطاقة_محصول_مزرعة("قمح", 2, 40)
        متغير إصلاح = بطاقة_إصلاح_ورشة("غسالة", 500, 30)
        متغير تذكرة = بطاقة_تذكرة_متحف("متحف", 100, 2)
        متغير نادي = بطاقة_اشتراك_نادي("نادي", 12, 3)
        اطبع(قيمة_حلقات(حلقات))
        اطبع(نظف_رابط_موقع("example.com"))
        اطبع(طول(مكونات_أندرويد_ف()))
    }
}
""")
    for needle in ("SahlWaveV.densityRidges(",
                   "SahlWaveV.concentricRings(",
                   "SahlWaveV.mirrorBars(",
                   "SahlWaveV.stepLine(",
                   "SahlWaveV.difficultyPicker(",
                   "SahlWaveV.fontFamilyPicker(",
                   "SahlWaveV.resolutionPicker(",
                   "SahlWaveV.frameRatePicker(",
                   "SahlWaveV.urlInput(",
                   "SahlWaveV.passwordStrengthInput(",
                   "SahlWaveV.glassLibraryBookCard(",
                   "SahlWaveV.glassClinicCard(",
                   "SahlWaveV.glassFarmCropCard(",
                   "SahlWaveV.glassWorkshopCard(",
                   "SahlWaveV.glassMuseumCard(",
                   "SahlWaveV.glassGymCard(",
                   "SahlWaveV.ringsValue(",
                   "SahlWaveV.normalizeUrl(",
                   "import com.sahl.runtime.SahlWaveV;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة V", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة_ف() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(قمة_كثافة_نسبية([2, 4, 6])))
    ضيف(أجزاء, نص(نسبة_حلقة(120, 100)))
    ضيف(أجزاء, نص(فرق_مرآة(9, 4)))
    ضيف(أجزاء, نص(قفزة_درجية(10, 7)))
    ضيف(أجزاء, نص(عامل_مستوى_صعوبة("خبير")))
    ضيف(أجزاء, خط_احتياطي_عائلة("mono"))
    ضيف(أجزاء, نص(أبعاد_دقة("1080p")["عرض"]))
    ضيف(أجزاء, نص(ميجابكسل_دقة("4k")))
    ضيف(أجزاء, نص(زمن_إطار_ملي(60)))
    ضيف(أجزاء, نظف_رابط_موقع("Example.COM/path"))
    ضيف(أجزاء, نص(هل_صيغة_رابط_موقع("مش رابط")))
    ضيف(أجزاء, مضيف_رابط("example.com/a"))
    ضيف(أجزاء, نص(نقاط_قوة_كلمة_سر("Abcdef1!xYz9")))
    ضيف(أجزاء, مستوى_قوة_كلمة_سر("abc"))
    ضيف(أجزاء, نص(غرامة_تأخير_كتاب(3)))
    ضيف(أجزاء, نص(انتظار_دور_عيادة(5, 7)))
    ضيف(أجزاء, نص(ماء_ري_محصول(2, 35)))
    ضيف(أجزاء, نص(خصم_مجموعة_متحف(12)))
    ضيف(أجزاء, نص(هل_تجديد_نادي_قريب(2, 12)))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_ف())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("1.5§100§5§-3§3§JetBrains Mono, monospace§1920§8.29§"
            "16.67§https://example.com/path§غلط§example.com§90§"
            "ضعيفة§15§28§4200§20§صح§16")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_ف()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_ف",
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
        print("  ✓ تطابق Java فعلي: دقة ورابط وكلمة سر وبطاقات على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
