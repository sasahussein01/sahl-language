#!/usr/bin/env python3
# اختبارات موجة AN (أندرويد وتصميم): مقارنة فترتين وانحراف
# عن متوسط وقطاعات نصف دائرية ومقياس قوسي مدرج، منتقيات
# كثافة قائمة ولون تمييز وعرض زر وحشوة صفحة، حقلا رقم تتبع
# شحنة ورطوبة غرفة يدوي، وبطاقات ولوحات زجاجية. حدود:
# المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية، ورقم التتبع تنسيق شكلي، ووصف
# الرطوبة يدوي مش قياس حساس. غير مختبر على Galaxy A72.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_an_android import (
    ANDROID_AN_COMPONENTS, accent_tone_color, ac_next_days,
    ac_overdue_count, archaeology_hour_price, archaeology_total,
    arc_gauge_percent, arc_gauge_segments, deviation_from_mean,
    deviation_percent, eye_balance, eye_deposit_percent,
    fish_tanks_needing_change, fish_total_litres,
    football_pitch_total, football_player_share, grammar_percent,
    grammar_rules_left, half_sector_angle, half_sector_share,
    humidity_diff, humidity_label, is_valid_tracking,
    kitchen_free_places, kitchen_occupancy, list_density_dp,
    monthly_goal_days, monthly_pages_total, normalize_tracking,
    page_side_padding_dp, period_change, period_diff,
    primary_button_percent, public_library_visit_price,
    public_library_visits_left, reading_meeting_price,
    reading_meetings_left, stretching_minutes_done,
    stretching_percent, study_occupancy, study_revenue,
    study_seats_left, theatre_tickets_total,
    theatre_visitors_count, travel_bag_percent, travel_bag_weight)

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
    assert period_change(80, 104) == 30
    assert period_change(120, 96) == -20
    assert period_change(0, 50) == 0
    assert period_diff(80, 104) == 24
    assert deviation_from_mean(92, 80) == 12
    assert deviation_percent(61, 80) == -23.7
    assert deviation_percent(10, 0) == 0
    assert half_sector_share(45, 100) == 45
    assert half_sector_angle(25, 100) == 45
    assert half_sector_angle(200, 100) == 180
    assert arc_gauge_percent(75, 100) == 75
    assert arc_gauge_segments(75, 100) == 9
    assert arc_gauge_segments(0, 100) == 0
    assert list_density_dp("مريحة") == 68
    assert list_density_dp("عملاقة") == -1
    assert accent_tone_color("أزرق مطفي") == "#315C7A"
    assert accent_tone_color("نيون") == ""
    assert primary_button_percent("واسع") == 92
    assert page_side_padding_dp("واسعة") == 24
    assert normalize_tracking("trk ١٢٣٤٥٦٧٨") == "TRK-12345678"
    assert normalize_tracking("TRK-123") == ""
    assert is_valid_tracking("TRK12345678")
    assert humidity_label(20) == "جافة"
    assert humidity_label(48) == "مريحة"
    assert humidity_label(62) == "رطبة"
    assert humidity_label(85) == "عالية جداً"
    assert humidity_label(120) == "غير محسوبة"
    assert humidity_diff(62) == 17
    assert study_seats_left(40, 27) == 13
    assert study_revenue(27, 75) == 2025
    assert study_occupancy(27, 40) == 67.5
    assert ac_overdue_count([{"أيام_باقية": -3},
                             {"أيام_باقية": 12, "تم": True}]) == 1
    assert ac_next_days([{"أيام_باقية": -3},
                         {"أيام_باقية": 12}]) == -3
    assert public_library_visits_left(16, 6) == 10
    assert public_library_visit_price(800, 16) == 50
    assert travel_bag_weight([{"وزن": 4.5}, {"وزن": 0.3}]) == 4.8
    assert travel_bag_percent([{"تم": True},
                               {"تم": False}]) == 50
    assert eye_balance(600, 200) == 400
    assert eye_deposit_percent(200, 600) == 33.3
    assert fish_tanks_needing_change(
        [{"كل_أيام": 7, "مر_أيام": 9},
         {"كل_أيام": 10, "مر_أيام": 4}]) == 1
    assert fish_total_litres([{"لترات": 120},
                              {"لترات": 45}]) == 165
    assert theatre_tickets_total(2, 1, 180, 90) == 450
    assert theatre_visitors_count(2, 1) == 3
    assert stretching_minutes_done(
        [{"دقائق": 5, "تم": True}, {"دقائق": 8}]) == 5
    assert stretching_percent(
        [{"دقائق": 5, "تم": True}, {"دقائق": 15}]) == 25
    assert football_pitch_total(2, 450) == 900
    assert football_player_share(2, 450, 10) == 90
    assert grammar_rules_left(
        [{"قواعد": 24, "متقنة": 15},
         {"قواعد": 18, "متقنة": 18}]) == 9
    assert grammar_percent(
        [{"قواعد": 24, "متقنة": 15},
         {"قواعد": 18, "متقنة": 18}]) == 78.6
    assert reading_meetings_left(12, 5) == 7
    assert reading_meeting_price(1200, 12) == 100
    assert kitchen_free_places(
        [{"أدوات": 18, "سعة": 24},
         {"أدوات": 9, "سعة": 12}]) == 9
    assert kitchen_occupancy(
        [{"أدوات": 18, "سعة": 24},
         {"أدوات": 9, "سعة": 12}]) == 75
    assert archaeology_total(5, 350) == 1750
    assert archaeology_hour_price(5, 350, 4) == 437.5
    assert monthly_pages_total([{"صفحات": 24},
                                {"صفحات": 12}]) == 36
    assert monthly_goal_days([{"صفحات": 24}, {"صفحات": 12},
                              {"صفحات": 30, "هدف": 25}]) == 2
    assert len(ANDROID_AN_COMPONENTS) == 24
    assert len(set(ANDROID_AN_COMPONENTS)) == 24
check("دوال نقية AN: قيم وحدود", _pure)


def _charts():
    out = run("""
متغير فترتين = رسم_أعمدة_مقارنة_فترتين([["مبيعات", 80, 104], ["زيارات", 120, 96]])
اطبع أكبر_نمو_فترتين(فترتين)["اسم"]
اطبع قيمة_مقارنة_فترتين(فترتين)[0]["نمو"]
حدث_مقارنة_فترتين(فترتين, [["جديد", 50, 80], ["قديم", 90, 60]])
اطبع أكبر_نمو_فترتين(فترتين)["اسم"]
متغير انحراف = رسم_أشرطة_انحراف_عن_متوسط([["السبت", 92, 80], ["الثلاثاء", 61, 80]])
اطبع أبعد_انحراف_متوسط(انحراف)["اسم"]
اطبع أبعد_انحراف_متوسط(انحراف)["انحراف"]
متغير قطاعات = رسم_قطاعات_نصف_دائرية([["أكل", 45], ["دراسة", 20], ["ترفيه", 10]])
اطبع أكبر_قطاع_نصف(قطاعات)["اسم"]
اطبع قيمة_قطاعات_نصف(قطاعات)[0]["زاوية"]
متغير قوسي = رسم_مقياس_قوسي_مدرج([["مذاكرة", 75, 100], ["قراءة", 27, 30]])
اطبع أقرب_مقياس_قوسي(قوسي)["اسم"]
اطبع أقرب_مقياس_قوسي(قوسي)["قطاعات"]
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["مبيعات", "30", "جديد", "الثلاثاء", "-19",
                     "أكل", "108", "قراءة", "11"], lines
check("رسوم AN بالمفسر: حالة وتحديث ومقاييس", _charts)


def _pickers_inputs():
    out = run("""
متغير كثافة = منتقي_كثافة_قائمة_واجهة("كثافة", "مريحة")
اطبع كثافة_قائمة_منتقي(كثافة)
عين_كثافة_قائمة(كثافة, "واسعة")
اطبع قيمة_كثافة_قائمة(كثافة)
متغير تمييز = منتقي_لون_تمييز_هادي("تمييز")
اطبع قيمة_لون_تمييز(تمييز)
اطبع لون_تمييز_منتقي(تمييز)
متغير زر = منتقي_عرض_زر_رئيسي("زر", "كامل")
اطبع عرض_زر_منتقي(زر)
متغير حشوة = منتقي_حشوة_صفحة_جانبية("حشوة", "ضيقة")
اطبع حشوة_صفحة_منتقي(حشوة)
متغير تتبع = حقل_رقم_تتبع_شحنة("تتبع", "trk 12345678")
اطبع قيمة_رقم_تتبع(تتبع)
اطبع هل_رقم_تتبع_صحيح(تتبع)
عين_رقم_تتبع(تتبع, "")
اطبع هل_رقم_تتبع_صحيح(تتبع)
متغير رطوبة = حقل_رطوبة_غرفة_يدوي("رطوبة", 48)
اطبع قيمة_رطوبة_غرفة(رطوبة)["وصف"]
عين_رطوبة_غرفة(رطوبة, 62)
اطبع وصف_رطوبة_حقل(رطوبة)
اطبع قيمة_رطوبة_غرفة(رطوبة)["فرق"]
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["68", "واسعة", "أخضر هادي", "#256B57",
                     "100", "12", "TRK-12345678", "صح", "غلط",
                     "مريحة", "رطبة", "17"], lines
check("منتقيات وحقول AN بالمفسر", _pickers_inputs)


def _boards():
    out = run("""
متغير مكيفات = لوحة_صيانة_مكيفات_شهرية([{"اسم": "صالة", "أيام_باقية": -3}, {"اسم": "نوم", "أيام_باقية": 12}])
اطبع متأخرات_مكيفات_لوحة(مكيفات)
بدل_تم_صيانة_مكيفات(مكيفات, "صالة")
اطبع متأخرات_مكيفات_لوحة(مكيفات)
متغير حقيبة = لوحة_تجهيز_حقيبة_سفر([{"اسم": "ملابس", "وزن": 4.5, "تم": صح}, {"اسم": "كتاب", "وزن": 0.8}])
اطبع وزن_حقيبة_لوحة(حقيبة)
بدل_تم_حقيبة_سفر(حقيبة, "كتاب")
اطبع قيمة_حقيبة_سفر(حقيبة)[1]["تم"]
متغير أحواض = لوحة_متابعة_أحواض_سمك([{"اسم": "صالة", "كل_أيام": 7, "مر_أيام": 9, "لترات": 120}])
اطبع أحواض_تحتاج_تغيير_لوحة(أحواض)
غير_ماء_حوض_سمك(أحواض, "صالة")
اطبع أحواض_تحتاج_تغيير_لوحة(أحواض)
متغير إطالة = لوحة_تمارين_إطالة_يومية([{"اسم": "ظهر", "دقائق": 8}])
بدل_تم_إطالة(إطالة, "ظهر")
اطبع دقائق_إطالة_لوحة(إطالة)
متغير قواعد = لوحة_مراجعة_قواعد_عربية([{"اسم": "نحو", "قواعد": 24, "متقنة": 15}])
زود_قواعد_متقنة(قواعد, "نحو", 3)
اطبع باقي_قواعد_لوحة(قواعد)
متغير أدراج = لوحة_تنظيم_أدراج_مطبخ([{"اسم": "درج", "أدوات": 18, "سعة": 24}])
ضيف_أداة_درج(أدراج, "درج", 2)
اطبع أماكن_أدراج_لوحة(أدراج)
متغير تحدي = لوحة_تحدي_قراءة_شهري([{"اسم": "الأحد", "صفحات": 12, "هدف": 20}])
حدث_صفحات_يوم(تحدي, "الأحد", 22)
اطبع مجموع_صفحات_لوحة(تحدي)
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["1", "0", "5.3", "صح", "1", "0", "8",
                     "6", "4", "22"], lines
check("لوحات AN بالمفسر: إجراءات ومقاييس", _boards)


def _cards():
    out = run("""
متغير قاعة = بطاقة_حجز_قاعة_دراسة("قاعة", 40, 27, 75)
اطبع مقاعد_دراسة_بطاقة(قاعة)
اطبع بدل_تأكيد_قاعة_دراسة(قاعة)
اطبع قيمة_قاعة_دراسة(قاعة)["إيراد"]
متغير مكتبة = بطاقة_اشتراك_مكتبة_عامة("مكتبة", 16, 6, 800)
سجل_زيارة_مكتبة_عامة(مكتبة)
اطبع باقي_زيارات_مكتبة_عامة(مكتبة)
متغير عيون = بطاقة_موعد_طبيب_عيون("عيادة", "كشف نظر", 600, 30, 200)
اطبع باقي_عيون_بطاقة(عيون)
اطبع بدل_تأكيد_عيون(عيون)
متغير مسرح = بطاقة_تذكرة_مسرح_زجاجية("مسرح", 2, 1, 180, 90)
اطبع إجمالي_مسرح_بطاقة(مسرح)
اطبع بدل_جاهزية_مسرح(مسرح)
متغير ملعب = بطاقة_حجز_ملعب_كرة_قدم("ملعب", 2, 450, 10)
اطبع إجمالي_كرة_بطاقة(ملعب)
اطبع قيمة_ملعب_كرة(ملعب)["نصيب_لاعب"]
متغير نادي = بطاقة_اشتراك_نادي_قراءة("نادي", 12, 5, 1200)
احضر_لقاء_نادي_قراءة(نادي)
اطبع لقاءات_قراءة_بطاقة(نادي)
متغير جولة = بطاقة_جولة_أثرية_زجاجية("جولة", 5, 350, 4)
اطبع إجمالي_أثرية_بطاقة(جولة)
اطبع بدل_جاهزية_جولة_أثرية(جولة)
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["13", "صح", "2025", "9", "400", "صح",
                     "450", "صح", "900", "90", "6", "1750",
                     "صح"], lines
check("بطاقات AN بالمفسر: إجراءات ومقاييس", _cards)


def _callbacks():
    out = run("""
متغير سجل = []
متغير كثافة = منتقي_كثافة_قائمة_واجهة("كثافة", "متوازنة", دالة(ق) { ضيف(سجل, ق) })
عين_كثافة_قائمة(كثافة, "مريحة")
عين_كثافة_قائمة(كثافة, "مريحة")
متغير قاعة = بطاقة_حجز_قاعة_دراسة("قاعة", 40, 27, 75, دالة(ق) { ضيف(سجل, نص(ق)) })
بدل_تأكيد_قاعة_دراسة(قاعة)
متغير مكتبة = بطاقة_اشتراك_مكتبة_عامة("مكتبة", 16, 6, 800, دالة(ق) { ضيف(سجل, نص(ق["باقية"])) })
سجل_زيارة_مكتبة_عامة(مكتبة)
اطبع طول(سجل)
اطبع سجل[0]
اطبع سجل[1]
اطبع سجل[2]
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["3", "مريحة", "صح", "9"], lines
check("ردود AN: عند التغيير بس", _callbacks)


def _errors():
    expect_error('متغير س = رسم_قطاعات_نصف_دائرية([["أ", 0], ["ب", 0]])',
                 "مجموع قطاعات")
    expect_error('متغير س = رسم_مقياس_قوسي_مدرج([["أ", 120, 100]])',
                 "بين صفر والأقصى")
    expect_error('متغير س = رسم_أشرطة_انحراف_عن_متوسط([["أ", 1, 0], ["ب", 2, 0]])',
                 "ماينفعش يكون صفراً")
    expect_error('متغير س = منتقي_كثافة_قائمة_واجهة("ك", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رقم_تتبع_شحنة("ت", "XYZ")',
                 "TRK-12345678")
    expect_error('متغير س = حقل_رطوبة_غرفة_يدوي("ر", 120)',
                 "0..100")
    expect_error('متغير س = لوحة_تنظيم_أدراج_مطبخ([{"اسم": "د", "أدوات": 30, "سعة": 24}])',
                 "بين صفر والسعة")
    expect_error('متغير س = بطاقة_حجز_قاعة_دراسة("ق", 0, 0, 10)',
                 "موجبة")
    expect_error('متغير س = بطاقة_موعد_طبيب_عيون("ع", "كشف", 600, 2, 0)',
                 "5..240")
    # فحص دلالي للحرفيات قبل التشغيل
    expect_error("""
تطبيق "فحص" {
    صفحة "ر" {
        متغير س = منتقي_لون_تمييز_هادي("تمييز", "نيون")
    }
}
""", "اختيار مش معروف")
check("أخطاء AN عربية: مفسر وفحص دلالي", _errors)


def _english():
    out = run("""
متغير sectors = half_donut_sectors([["food", 45], ["study", 20]])
اطبع half_sector_top(sectors)["اسم"]
اطبع normalize_tracking("trk12345678")
اطبع length(android_an_components())
""".replace("length", "طول"))
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["food", "TRK-12345678", "24"], lines
check("أسماء إنجليزية AN", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير فترتين = رسم_أعمدة_مقارنة_فترتين([["أ", 80, 104], ["ب", 120, 96]])
        متغير انحراف = رسم_أشرطة_انحراف_عن_متوسط([["أ", 92, 80], ["ب", 61, 80]])
        متغير قطاعات = رسم_قطاعات_نصف_دائرية([["أ", 45], ["ب", 20]])
        متغير قوسي = رسم_مقياس_قوسي_مدرج([["أ", 75, 100]])
        متغير كثافة = منتقي_كثافة_قائمة_واجهة("كثافة")
        متغير تمييز = منتقي_لون_تمييز_هادي("تمييز")
        متغير زر = منتقي_عرض_زر_رئيسي("زر")
        متغير حشوة = منتقي_حشوة_صفحة_جانبية("حشوة")
        متغير تتبع = حقل_رقم_تتبع_شحنة("تتبع")
        متغير رطوبة = حقل_رطوبة_غرفة_يدوي("رطوبة")
        متغير قاعة = بطاقة_حجز_قاعة_دراسة("قاعة", 40, 27)
        متغير مكيفات = لوحة_صيانة_مكيفات_شهرية(["صالة"])
        متغير مكتبة = بطاقة_اشتراك_مكتبة_عامة("مكتبة", 16, 6)
        متغير حقيبة = لوحة_تجهيز_حقيبة_سفر(["ملابس"])
        متغير عيون = بطاقة_موعد_طبيب_عيون("عيادة", "كشف", 600, 30)
        متغير أحواض = لوحة_متابعة_أحواض_سمك(["حوض"])
        متغير مسرح = بطاقة_تذكرة_مسرح_زجاجية("مسرح", 2, 1)
        متغير إطالة = لوحة_تمارين_إطالة_يومية(["ظهر"])
        متغير ملعب = بطاقة_حجز_ملعب_كرة_قدم("ملعب", 2, 450)
        متغير قواعد = لوحة_مراجعة_قواعد_عربية(["نحو"])
        متغير نادي = بطاقة_اشتراك_نادي_قراءة("نادي", 12, 5)
        متغير أدراج = لوحة_تنظيم_أدراج_مطبخ(["درج"])
        متغير جولة = بطاقة_جولة_أثرية_زجاجية("جولة", 5, 350)
        متغير تحدي = لوحة_تحدي_قراءة_شهري(["الأحد"])
        اطبع(قيمة_قطاعات_نصف(قطاعات))
        اطبع(نظف_رقم_تتبع_شحنة("TRK12345678"))
        اطبع(طول(مكونات_أندرويد_أن()))
    }
}
""")
    for needle in ("SahlWaveAN.periodComparisonColumns(",
                   "SahlWaveAN.meanDeviationBars(",
                   "SahlWaveAN.halfDonutSectors(",
                   "SahlWaveAN.segmentedArcGauges(",
                   "SahlWaveAN.listDensityPicker(",
                   "SahlWaveAN.accentTonePicker(",
                   "SahlWaveAN.primaryButtonWidthPicker(",
                   "SahlWaveAN.pageSidePaddingPicker(",
                   "SahlWaveAN.shipmentTrackingInput(",
                   "SahlWaveAN.manualRoomHumidityInput(",
                   "SahlWaveAN.studyRoomCard(",
                   "SahlWaveAN.acMaintenanceBoard(",
                   "SahlWaveAN.publicLibraryCard(",
                   "SahlWaveAN.travelBagBoard(",
                   "SahlWaveAN.eyeDoctorCard(",
                   "SahlWaveAN.fishTanksBoard(",
                   "SahlWaveAN.theatreTicketCard(",
                   "SahlWaveAN.stretchingBoard(",
                   "SahlWaveAN.footballPitchCard(",
                   "SahlWaveAN.arabicGrammarBoard(",
                   "SahlWaveAN.readingClubCard(",
                   "SahlWaveAN.kitchenDrawersBoard(",
                   "SahlWaveAN.archaeologyTourCard(",
                   "SahlWaveAN.monthlyReadingBoard(",
                   "SahlWaveAN.halfSectorsValue(",
                   "SahlWaveAN.normalizeTracking(",
                   "import com.sahl.runtime.SahlWaveAN;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة AN", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-an-studio")
    for rel in ("sahl.json", "src/main.sahl",
                "src/screens/home.sahl",
                "src/screens/charts.sahl",
                "src/screens/forms.sahl",
                "src/screens/life.sahl",
                "src/screens/market.sahl",
                "assets/images/hero.jpg",
                "assets/fonts/plex.ttf",
                "tests/smoke.sahl"):
        assert os.path.exists(os.path.join(base, rel)), rel
    src = ""
    for dirpath, _dirs, files in os.walk(
            os.path.join(base, "src")):
        for name in files:
            if name.endswith(".sahl"):
                with open(os.path.join(dirpath, name),
                          encoding="utf-8") as fh:
                    src += fh.read()
    for comp in ANDROID_AN_COMPONENTS:
        assert comp in src, comp
check("مثال AN: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_أن() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(نسبة_تغير_فترتين(80, 104)))
    ضيف(أجزاء, نص(فرق_فترتين(80, 104)))
    ضيف(أجزاء, نص(انحراف_عن_متوسط_قيمة(92, 80)))
    ضيف(أجزاء, نص(نسبة_انحراف_متوسط(61, 80)))
    ضيف(أجزاء, نص(حصة_قطاع_نصف(45, 100)))
    ضيف(أجزاء, نص(زاوية_قطاع_نصف(25, 100)))
    ضيف(أجزاء, نص(نسبة_مقياس_قوسي(75, 100)))
    ضيف(أجزاء, نص(قطاعات_مقياس_قوسي(75, 100)))
    ضيف(أجزاء, نص(كثافة_قائمة_قيمة("مريحة")))
    ضيف(أجزاء, لون_تمييز_هادي_قيمة("أزرق مطفي"))
    ضيف(أجزاء, نص(عرض_زر_رئيسي_قيمة("واسع")))
    ضيف(أجزاء, نص(حشوة_صفحة_جانبية_قيمة("واسعة")))
    ضيف(أجزاء, نظف_رقم_تتبع_شحنة("trk ١٢٣٤٥٦٧٨"))
    ضيف(أجزاء, نص(هل_رقم_تتبع_شحنة("TRK-12345678")))
    ضيف(أجزاء, وصف_رطوبة_غرفة_يدوي(62))
    ضيف(أجزاء, نص(فرق_رطوبة_عن_مريح(62)))
    ضيف(أجزاء, نص(مقاعد_دراسة_باقية(40, 27)))
    ضيف(أجزاء, نص(إيراد_قاعة_دراسة(27, 75)))
    ضيف(أجزاء, نص(نسبة_امتلاء_دراسة(27, 40)))
    ضيف(أجزاء, نص(مهام_مكيفات_متأخرة([{"أيام_باقية": -3}, {"أيام_باقية": 12, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_صيانة_مكيفات([{"أيام_باقية": -3}, {"أيام_باقية": 12}])))
    ضيف(أجزاء, نص(زيارات_مكتبة_عامة_باقية(16, 6)))
    ضيف(أجزاء, نص(سعر_زيارة_مكتبة_عامة(800, 16)))
    ضيف(أجزاء, نص(وزن_حقيبة_سفر([{"وزن": 4.5}, {"وزن": 0.3}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة([{"تم": صح}, {"تم": غلط}])))
    ضيف(أجزاء, نص(باقي_حساب_عيون(600, 200)))
    ضيف(أجزاء, نص(نسبة_عربون_عيون(200, 600)))
    ضيف(أجزاء, نص(أحواض_سمك_تحتاج_تغيير([{"كل_أيام": 7, "مر_أيام": 9}, {"كل_أيام": 10, "مر_أيام": 4}])))
    ضيف(أجزاء, نص(لترات_أحواض_سمك([{"لترات": 120}, {"لترات": 45}])))
    ضيف(أجزاء, نص(إجمالي_تذاكر_مسرح(2, 1, 180, 90)))
    ضيف(أجزاء, نص(عدد_زوار_مسرح(2, 1)))
    ضيف(أجزاء, نص(دقائق_إطالة_منجزة([{"دقائق": 5, "تم": صح}, {"دقائق": 8}])))
    ضيف(أجزاء, نص(نسبة_إطالة_يومية([{"دقائق": 5, "تم": صح}, {"دقائق": 15}])))
    ضيف(أجزاء, نص(إجمالي_ملعب_كرة_قدم(2, 450)))
    ضيف(أجزاء, نص(نصيب_لاعب_كرة_قدم(2, 450, 10)))
    ضيف(أجزاء, نص(قواعد_عربية_باقية([{"قواعد": 24, "متقنة": 15}, {"قواعد": 18, "متقنة": 18}])))
    ضيف(أجزاء, نص(نسبة_قواعد_متقنة([{"قواعد": 24, "متقنة": 15}, {"قواعد": 18, "متقنة": 18}])))
    ضيف(أجزاء, نص(لقاءات_نادي_قراءة_باقية(12, 5)))
    ضيف(أجزاء, نص(سعر_لقاء_نادي_قراءة(1200, 12)))
    ضيف(أجزاء, نص(أماكن_أدراج_فاضية([{"أدوات": 18, "سعة": 24}, {"أدوات": 9, "سعة": 12}])))
    ضيف(أجزاء, نص(نسبة_امتلاء_أدراج([{"أدوات": 18, "سعة": 24}, {"أدوات": 9, "سعة": 12}])))
    ضيف(أجزاء, نص(إجمالي_جولة_أثرية(5, 350)))
    ضيف(أجزاء, نص(سعر_ساعة_جولة_أثرية(5, 350, 4)))
    ضيف(أجزاء, نص(مجموع_صفحات_شهر([{"صفحات": 24}, {"صفحات": 12}])))
    ضيف(أجزاء, نص(أيام_هدف_قراءة([{"صفحات": 24}, {"صفحات": 12}, {"صفحات": 30, "هدف": 25}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_أن())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("30§24§12§-23.7§45§45§75§9§68§#315C7A§92§24§"
            "TRK-12345678§صح§رطبة§17§13§2025§67.5§1§-3§10§50§"
            "4.8§50§400§33.3§1§165§450§3§5§25§900§90§9§78.6§"
            "7§100§9§75§1750§437.5§36§2§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_أن()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_أن",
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
        print("  ✓ تطابق Java فعلي: دوال AN النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
