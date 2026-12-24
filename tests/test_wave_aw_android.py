#!/usr/bin/env python3
# اختبارات موجة AW (أندرويد وتصميم): توزيع أعمار فئات
# ومقارنة قبل/بعد وتقدم إتقان مهارة وحرارة نشاط أسبوعي،
# منتقيات تباعد شبكة وحجم شارة وارتفاع ترويسة وعرض عمود
# قراءة، حقلا رمز قاعة شكلي ومسافة مشي يدوية، وبطاقات
# ولوحات زجاجية. حدود: المفسر حالة ومعاينة؛ الرسم والصور
# في APK، والبيانات المعطاة مش خدمات حقيقية، ورمز القاعة
# تنسيق شكلي، ووصف مسافة المشي يدوي مش عداد خطوات.
# غير مختبر على Galaxy A72.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_aw_android import (
    ANDROID_AW_COMPONENTS, age_band_label, age_share, age_total,
    badge_size_dp, before_after_diff, before_after_direction,
    before_after_percent, bicycle_next, bicycle_overdue,
    chess_left, chess_price, coloring_missing, coloring_percent,
    drawer_left, drawer_percent, drawing_left, drawing_price,
    fishing_missing, fishing_percent, futsal_share, futsal_total,
    grid_spacing_dp, hall_number, heat_day_state, heat_day_total,
    heat_morning_share, is_valid_hall, library_left,
    library_price, mastery_average, mastery_gain, mastery_level,
    normalize_hall, novel_left, novel_percent, oasis_share,
    oasis_total, page_header_dp, reading_column_dp, school_missing,
    school_percent, study_room_balance, study_room_total,
    toys_left, toys_percent, bike_share, bike_total,
    walking_label, walking_left)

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
    assert age_total([["أطفال", 30], ["شباب", 50]]) == 80
    assert age_share(50, 150) == 33.3
    assert age_share(200, 150) == 100
    assert age_band_label(50, 100) == "مهيمنة"
    assert age_band_label(30, 100) == "كبيرة"
    assert age_band_label(15, 100) == "متوسطة"
    assert age_band_label(5, 100) == "صغيرة"
    assert before_after_diff(60, 85) == 25
    assert before_after_percent(60, 85) == 41.7
    assert before_after_percent(0, 10) == 100
    assert before_after_percent(0, 0) == 0
    assert before_after_direction(60, 85) == "تحسن"
    assert before_after_direction(120, 90) == "تراجع"
    assert before_after_direction(50, 50) == "ثبات"
    assert mastery_gain(42, 92) == 50
    assert mastery_level(92) == "إتقان"
    assert mastery_level(80) == "متقدم"
    assert mastery_level(60) == "متوسط"
    assert mastery_level(30) == "بداية"
    assert mastery_average([["أ", 40], ["ب", 80]]) == 60
    assert heat_day_total(8, 12) == 20
    assert heat_morning_share(8, 12) == 40
    assert heat_morning_share(0, 0) == 0
    assert heat_day_state(16, 14) == "مكثف"
    assert heat_day_state(8, 12) == "نشط"
    assert heat_day_state(3, 4) == "متوازن"
    assert heat_day_state(1, 2) == "هادئ"
    assert grid_spacing_dp("مريح") == 16
    assert grid_spacing_dp("عملاق") == -1
    assert badge_size_dp("كبيرة") == 24
    assert page_header_dp("مريحة") == 68
    assert reading_column_dp("واسع") == 380
    assert normalize_hall("12h") == "H12"
    assert normalize_hall("b-٧") == "B7"
    assert normalize_hall("H1234") == ""
    assert normalize_hall("0A") == ""
    assert is_valid_hall("H12")
    assert hall_number("H12") == 12
    assert hall_number("غلط") == -1
    assert walking_label(1) == "قصيرة"
    assert walking_label(4.5) == "متوسطة"
    assert walking_label(9) == "طويلة"
    assert walking_label(15) == "ماراثونية"
    assert walking_label(70) == "غير محسوبة"
    assert walking_left(4.5) == 5.5
    assert walking_left(15) == -5
    assert drawing_left(10, 3) == 7
    assert drawing_price(800, 10) == 80
    assert school_missing(
        [{"عدد": 8, "جاهز": 6},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert school_percent(
        [{"عدد": 8, "جاهز": 6},
         {"عدد": 2, "جاهز": 2}]) == 80
    assert bike_total(3, 80, 2) == 480
    assert bike_share(3, 80, 2) == 240
    assert drawer_left(
        [{"أدراج": 6, "مرتبة": 4},
         {"أدراج": 4, "مرتبة": 2}]) == 4
    assert drawer_percent(
        [{"أدراج": 6, "مرتبة": 3},
         {"أدراج": 4, "مرتبة": 4}]) == 70
    assert library_left(24, 7) == 17
    assert library_price(600, 24) == 25
    assert coloring_missing(
        [{"عدد": 12, "متوفر": 9},
         {"عدد": 8, "متوفر": 8}]) == 3
    assert coloring_percent(
        [{"عدد": 12, "متوفر": 9},
         {"عدد": 8, "متوفر": 8}]) == 85
    assert chess_left(20, 6) == 14
    assert chess_price(1000, 20) == 50
    assert novel_left(
        [{"فصول": 24, "قرئت": 15},
         {"فصول": 18, "قرئت": 6}]) == 21
    assert novel_percent(
        [{"فصول": 24, "قرئت": 12},
         {"فصول": 16, "قرئت": 16}]) == 70
    assert study_room_total(6, 250) == 1500
    assert study_room_balance(6, 250, 500) == 1000
    assert toys_left(
        [{"ألعاب": 30, "مرتبة": 22},
         {"ألعاب": 12, "مرتبة": 9}]) == 11
    assert toys_percent(
        [{"ألعاب": 30, "مرتبة": 15},
         {"ألعاب": 10, "مرتبة": 10}]) == 62.5
    assert oasis_total(8, 650, 8, 220) == 6960
    assert oasis_share(8, 650, 8, 220) == 870
    assert fishing_missing(
        [{"عدد": 4, "جاهز": 3},
         {"عدد": 10, "جاهز": 7}]) == 4
    assert fishing_percent(
        [{"عدد": 4, "جاهز": 4},
         {"عدد": 6, "جاهز": 3}]) == 70
    assert futsal_total(2, 400, 1) == 800
    assert futsal_share(2, 400, 2) == 800
    assert bicycle_overdue(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": True}]) == 1
    assert bicycle_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_AW_COMPONENTS) == 24
    assert len(set(ANDROID_AW_COMPONENTS)) == 24
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات AW", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير أعمار = رسم_توزيع_أعمار_فئات([["أطفال", 30], ["شباب", 50], ["كبار", 20]],
    دالة(قيم) { ضيف(سجل, "أعمار") })
اطبع أكبر_فئة_عمرية(أعمار)["اسم"]
اطبع قيمة_توزيع_أعمار(أعمار)[1]["تراكمي"]
حدث_توزيع_أعمار(أعمار, [["أ", 20], ["ب", 80]])
اطبع أكبر_فئة_عمرية(أعمار)["نسبة"]
متغير مقارنة = رسم_مقارنة_قبل_بعد([["درجات", 60, 85], ["ادخار", 120, 90]])
اطبع أكبر_تحسن_قبل_بعد(مقارنة)["اسم"]
اطبع قيمة_قبل_بعد(مقارنة)[1]["اتجاه"]
متغير إتقان = رسم_تقدم_إتقان_مهارة([["أسبوع 1", 42], ["أسبوع 2", 92]])
اطبع أعلى_دقة_إتقان(إتقان)["مستوى"]
اطبع قيمة_إتقان_مهارة(إتقان)[1]["تحسن_عن_أول"]
متغير حرارة = رسم_حرارة_نشاط_أسبوعي([["السبت", 8, 12], ["الأحد", 14, 9]])
اطبع أنشط_يوم_أسبوع(حرارة)["اسم"]
متغير تباعد = منتقي_تباعد_شبكة_بطاقات("تباعد", "متوازن",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_تباعد_شبكة(تباعد, "مريح")
اطبع تباعد_شبكة_منتقي(تباعد)
متغير شارة = منتقي_حجم_شارة_تنبيه("شارة")
اطبع قيمة_شارة_تنبيه(شارة)
متغير ترويسة = منتقي_ارتفاع_ترويسة_صفحة("ترويسة", "مريحة")
اطبع ارتفاع_ترويسة_منتقي(ترويسة)
متغير عمود = منتقي_عرض_عمود_قراءة("عمود", "واسع")
عين_عمود_قراءة(عمود, 0)
اطبع عرض_عمود_منتقي(عمود)
متغير قاعة = حقل_رمز_قاعة_محاضرة("قاعة", "12h",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_قاعة(قاعة)
عين_رمز_قاعة(قاعة, "b7")
اطبع هل_رمز_قاعة_صحيح(قاعة)
متغير مشي = حقل_مسافة_مشي_يدوية("مشي", 4.5)
اطبع قيمة_مسافة_مشي(مشي)["وصف"]
عين_مسافة_مشي(مشي, 15)
اطبع وصف_مسافة_مشي_حقل(مشي)
اطبع طول(سجل)
""")
    for needle in ("شباب", "80", "تراجع", "إتقان", "50",
                   "الأحد", "16", "متوازنة", "68", "300",
                   "H12", "صح", "متوسطة", "ماراثونية"):
        assert needle in out, (needle, out)
check("مفسر: رسوم ومنتقيات وحقول وردود AW", _interp)


def _interp_cards_boards():
    out = run("""
متغير رسم = بطاقة_دورة_رسم_أطفال("رسم", 10, 3, 800)
احضر_لقاء_رسم(رسم)
اطبع باقي_لقاءات_رسم_بطاقة(رسم)
متغير حقيبة = لوحة_تجهيز_حقيبة_مدرسة([{"اسم": "كتب", "عدد": 8, "جاهز": 6}])
جهز_غرض_مدرسة(حقيبة, "كتب", 1)
اطبع ناقص_حقيبة_مدرسة_لوحة(حقيبة)
متغير عجلة = بطاقة_استئجار_عجلة_مدينة("عجلة", 3, 80, 2)
اطبع بدل_جاهزية_عجلة(عجلة)
اطبع إجمالي_عجلة_بطاقة(عجلة)
متغير أدراج = لوحة_تنظيم_أدراج_مكتب([{"اسم": "أدوات", "أدراج": 6, "مرتبة": 4}])
رتب_درج_مكتب(أدراج, "أدوات", 1)
اطبع باقي_أدراج_لوحة(أدراج)
متغير مكتبة = بطاقة_اشتراك_مكتبة_حي("مكتبة", 24, 7, 600)
استخدم_زيارة_مكتبة(مكتبة)
اطبع باقي_زيارات_مكتبة_بطاقة(مكتبة)
متغير خامات = لوحة_جرد_خامات_تلوين([{"اسم": "ألوان", "عدد": 12, "متوفر": 9}])
وفر_خامة_تلوين(خامات, "ألوان", 2)
اطبع ناقص_خامات_تلوين_لوحة(خامات)
متغير شطرنج = بطاقة_عضوية_شطرنج_حي("شطرنج", 20, 6, 1000)
العب_مباراة_شطرنج(شطرنج)
اطبع باقي_مباريات_شطرنج_بطاقة(شطرنج)
متغير رواية = لوحة_متابعة_قراءة_رواية([{"اسم": "رواية", "فصول": 24, "قرئت": 15}])
تقدم_فصل_رواية(رواية, "رواية", 2)
اطبع باقي_فصول_رواية_لوحة(رواية)
متغير مذاكرة = بطاقة_حجز_غرفة_مذاكرة("مذاكرة", 6, 250, 500)
اطبع بدل_تأكيد_مذاكرة(مذاكرة)
اطبع باقي_مذاكرة_بطاقة(مذاكرة)
متغير ألعاب = لوحة_ترتيب_ألعاب_أطفال([{"اسم": "مكعبات", "ألعاب": 30, "مرتبة": 22}])
رتب_لعبة_طفل(ألعاب, "مكعبات", 3)
اطبع باقي_ألعاب_لوحة(ألعاب)
متغير واحة = بطاقة_رحلة_واحة("واحة", 8, 650, 8, 220)
اطبع إجمالي_رحلة_واحة_بطاقة(واحة)
متغير صيد = لوحة_تجهيز_عدة_صيد([{"اسم": "طعم", "عدد": 10, "جاهز": 7}])
جهز_غرض_صيد(صيد, "طعم", 1)
اطبع ناقص_عدة_صيد_لوحة(صيد)
متغير ملعب = بطاقة_حجز_ملعب_خماسي("ملعب", 2, 400, 1)
اطبع بدل_تأكيد_خماسي(ملعب)
اطبع إجمالي_ملعب_بطاقة(ملعب)
متغير فحص = لوحة_فحص_عجلة_هوائية([{"اسم": "فرامل", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_عجلة_لوحة(فحص)
بدل_تم_فحص_عجلة(فحص, "فرامل")
اطبع متأخرات_فحص_عجلة_لوحة(فحص)
اطبع طول(مكونات_أندرويد_أو())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["6", "1", "صح", "480", "1", "16", "1",
                     "13", "7", "صح", "1000", "5", "6960",
                     "2", "صح", "800", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات AW وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_توزيع_أعمار_فئات([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_توزيع_أعمار_فئات([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_مقارنة_قبل_بعد([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_تقدم_إتقان_مهارة([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_حرارة_نشاط_أسبوعي([["أ", -1, 5]])',
                 "ماينفعش يكون سالباً")
    expect_error('متغير س = منتقي_تباعد_شبكة_بطاقات("تباعد", "عملاق")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_قاعة_محاضرة("قاعة", "غلط!")',
                 "H12")
    expect_error('متغير س = حقل_مسافة_مشي_يدوية("مشي", 70)',
                 "0..60")
    expect_error('متغير س = بطاقة_استئجار_عجلة_مدينة("عجلة", 30, 80, 2)',
                 "1..24")
    expect_error('متغير س = بطاقة_حجز_ملعب_خماسي("ملعب", 20, 400, 1)',
                 "1..12")
    expect_error('متغير س = لوحة_تجهيز_حقيبة_مدرسة([{"اسم": "كتب", "عدد": 8, "جاهز": 9}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_توزيع_أعمار(5)', "محتاجة مكون")
check("أخطاء: بيانات AW غير صالحة", _errors)


def _semantic():
    # أخطاء حرفية بتتلقط في الفحص الدلالي قبل التشغيل
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_تقدم_إتقان_مهارة([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_عرض_عمود_قراءة("عمود", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_قاعة_محاضرة("قاعة", "غلط!") } }',
                 "H12")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_حجز_غرفة_مذاكرة("مذاكرة", 30, 250) } }',
                 "1..20")
check("دلالي: حرفيات AW الخاطئة", _semantic)


def _english():
    out = run("""
متغير ages = age_distribution_chart([["kids", 30], ["youth", 70]])
اطبع age_biggest_band(ages)["اسم"]
متغير heat = weekly_heat_chart([["sat", 8, 12]])
اطبع weekly_busiest_day(heat)["مجموع"]
اطبع normalize_hall_code("12h")
اطبع walking_label(15)
اطبع grid_spacing_dp("مريح")
متغير bag = school_kit_board([{"اسم": "books", "عدد": 8, "جاهز": 6}])
اطبع school_kit_missing_of(bag)
اطبع طول(android_aw_components())
""")
    for needle in ("youth", "20", "H12", "ماراثونية", "16", "2", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء AW المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات AW" {
    صفحة "الرئيسية" {
        متغير أعمار = رسم_توزيع_أعمار_فئات([["أطفال", 30], ["شباب", 50]])
        متغير مقارنة = رسم_مقارنة_قبل_بعد([["درجات", 60, 85]])
        متغير إتقان = رسم_تقدم_إتقان_مهارة([["أ", 42], ["ب", 92]])
        متغير حرارة = رسم_حرارة_نشاط_أسبوعي([["السبت", 8, 12]])
        متغير تباعد = منتقي_تباعد_شبكة_بطاقات("تباعد")
        متغير شارة = منتقي_حجم_شارة_تنبيه("شارة")
        متغير ترويسة = منتقي_ارتفاع_ترويسة_صفحة("ترويسة")
        متغير عمود = منتقي_عرض_عمود_قراءة("عمود")
        متغير قاعة = حقل_رمز_قاعة_محاضرة("قاعة", "H12")
        متغير مشي = حقل_مسافة_مشي_يدوية("مشي", 4.5)
        متغير رسم = بطاقة_دورة_رسم_أطفال("رسم", 10, 3)
        متغير حقيبة = لوحة_تجهيز_حقيبة_مدرسة(["كتب"])
        متغير عجلة = بطاقة_استئجار_عجلة_مدينة("عجلة", 3, 80)
        متغير أدراج = لوحة_تنظيم_أدراج_مكتب(["أدوات"])
        متغير مكتبة = بطاقة_اشتراك_مكتبة_حي("مكتبة", 24, 7)
        متغير خامات = لوحة_جرد_خامات_تلوين(["ألوان"])
        متغير شطرنج = بطاقة_عضوية_شطرنج_حي("شطرنج", 20, 6)
        متغير رواية = لوحة_متابعة_قراءة_رواية(["رواية"])
        متغير مذاكرة = بطاقة_حجز_غرفة_مذاكرة("مذاكرة", 6, 250)
        متغير ألعاب = لوحة_ترتيب_ألعاب_أطفال(["مكعبات"])
        متغير واحة = بطاقة_رحلة_واحة("واحة", 8, 650)
        متغير صيد = لوحة_تجهيز_عدة_صيد(["طعم"])
        متغير ملعب = بطاقة_حجز_ملعب_خماسي("ملعب", 2, 400)
        متغير فحص = لوحة_فحص_عجلة_هوائية(["فرامل"])
        اطبع(قيمة_حرارة_نشاط(حرارة))
        اطبع(نظف_رمز_قاعة_محاضرة("H12"))
        اطبع(طول(مكونات_أندرويد_أو()))
    }
}
""")
    for needle in ("SahlWaveAW.ageDistributionChart(",
                   "SahlWaveAW.beforeAfterCompareChart(",
                   "SahlWaveAW.masteryProgressChart(",
                   "SahlWaveAW.weeklyHeatChart(",
                   "SahlWaveAW.gridSpacingPicker(",
                   "SahlWaveAW.badgeSizePicker(",
                   "SahlWaveAW.pageHeaderHeightPicker(",
                   "SahlWaveAW.readingColumnPicker(",
                   "SahlWaveAW.lectureHallInput(",
                   "SahlWaveAW.manualWalkingInput(",
                   "SahlWaveAW.kidsDrawingCard(",
                   "SahlWaveAW.schoolKitBoard(",
                   "SahlWaveAW.cityBikeCard(",
                   "SahlWaveAW.deskDrawerBoard(",
                   "SahlWaveAW.neighborhoodLibraryCard(",
                   "SahlWaveAW.coloringSuppliesBoard(",
                   "SahlWaveAW.chessMembershipCard(",
                   "SahlWaveAW.novelReadingBoard(",
                   "SahlWaveAW.studyRoomBookingCard(",
                   "SahlWaveAW.toysBoard(",
                   "SahlWaveAW.oasisTripCard(",
                   "SahlWaveAW.fishingKitBoard(",
                   "SahlWaveAW.futsalCourtCard(",
                   "SahlWaveAW.bicycleCheckBoard(",
                   "SahlWaveAW.weeklyHeatValue(",
                   "SahlWaveAW.normalizeHallCode(",
                   "import com.sahl.runtime.SahlWaveAW;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة AW", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-aw-studio")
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
    for comp in ANDROID_AW_COMPONENTS:
        assert comp in src, comp
check("مثال AW: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_أو() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_أفراد_فئات([["أطفال", 30], ["شباب", 50]])))
    ضيف(أجزاء, نص(حصة_فئة_عمرية(50, 150)))
    ضيف(أجزاء, وصف_فئة_عمرية(30, 100))
    ضيف(أجزاء, نص(فرق_قبل_بعد(60, 85)))
    ضيف(أجزاء, نص(نسبة_تغير_قبل_بعد(60, 85)))
    ضيف(أجزاء, اتجاه_قبل_بعد(120, 90))
    ضيف(أجزاء, نص(تحسن_دقة_إتقان(42, 92)))
    ضيف(أجزاء, مستوى_إتقان_دقة(92))
    ضيف(أجزاء, نص(متوسط_دقة_إتقان([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_نشاط_يوم(8, 12)))
    ضيف(أجزاء, نص(حصة_صباح_نشاط(8, 12)))
    ضيف(أجزاء, حالة_نشاط_يوم(16, 14))
    ضيف(أجزاء, نص(تباعد_شبكة_قيمة("مريح")))
    ضيف(أجزاء, نص(حجم_شارة_تنبيه_قيمة("كبيرة")))
    ضيف(أجزاء, نص(ارتفاع_ترويسة_قيمة("مريحة")))
    ضيف(أجزاء, نص(عرض_عمود_قراءة_قيمة("واسع")))
    ضيف(أجزاء, نظف_رمز_قاعة_محاضرة("12h"))
    ضيف(أجزاء, نص(هل_رمز_قاعة_شكلي("H12")))
    ضيف(أجزاء, نص(رقم_قاعة_محاضرة("H12")))
    ضيف(أجزاء, وصف_مسافة_مشي_يدوية(15))
    ضيف(أجزاء, نص(باقي_عن_هدف_مشي(4.5)))
    ضيف(أجزاء, نص(لقاءات_رسم_باقية(10, 3)))
    ضيف(أجزاء, نص(سعر_لقاء_رسم(800, 10)))
    ضيف(أجزاء, نص(أغراض_مدرسة_ناقصة([{"عدد": 8, "جاهز": 6}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة_مدرسة([{"عدد": 8, "جاهز": 6}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_عجلة(3, 80, 2)))
    ضيف(أجزاء, نص(نصيب_عجلة_استئجار(3, 80, 2)))
    ضيف(أجزاء, نص(أدراج_مكتب_باقية([{"أدراج": 6, "مرتبة": 4}, {"أدراج": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أدراج([{"أدراج": 6, "مرتبة": 3}, {"أدراج": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(زيارات_مكتبة_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_زيارة_مكتبة(600, 24)))
    ضيف(أجزاء, نص(خامات_تلوين_ناقصة([{"عدد": 12, "متوفر": 9}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_تلوين([{"عدد": 12, "متوفر": 9}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(مباريات_شطرنج_باقية(20, 6)))
    ضيف(أجزاء, نص(سعر_مباراة_شطرنج(1000, 20)))
    ضيف(أجزاء, نص(فصول_رواية_باقية([{"فصول": 24, "قرئت": 15}, {"فصول": 18, "قرئت": 6}])))
    ضيف(أجزاء, نص(نسبة_قراءة_رواية([{"فصول": 24, "قرئت": 12}, {"فصول": 16, "قرئت": 16}])))
    ضيف(أجزاء, نص(إجمالي_غرفة_مذاكرة(6, 250)))
    ضيف(أجزاء, نص(باقي_حساب_مذاكرة(6, 250, 500)))
    ضيف(أجزاء, نص(ألعاب_أطفال_باقية([{"ألعاب": 30, "مرتبة": 22}, {"ألعاب": 12, "مرتبة": 9}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_ألعاب([{"ألعاب": 30, "مرتبة": 15}, {"ألعاب": 10, "مرتبة": 10}])))
    ضيف(أجزاء, نص(إجمالي_رحلة_واحة_وجبات(8, 650, 8, 220)))
    ضيف(أجزاء, نص(نصيب_راكب_واحة(8, 650, 8, 220)))
    ضيف(أجزاء, نص(أغراض_صيد_ناقصة([{"عدد": 4, "جاهز": 3}, {"عدد": 10, "جاهز": 7}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_صيد([{"عدد": 4, "جاهز": 4}, {"عدد": 6, "جاهز": 3}])))
    ضيف(أجزاء, نص(إجمالي_حجز_ملعب(2, 400, 1)))
    ضيف(أجزاء, نص(نصيب_ملعب_حجز(2, 400, 2)))
    ضيف(أجزاء, نص(فحوص_عجلة_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_عجلة([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_أو())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("80§33.3§كبيرة§25§41.7§تراجع§50§إتقان§60§20§40§"
            "مكثف§16§24§68§380§H12§صح§12§ماراثونية§5.5§"
            "7§80§3§80§480§240§4§70§17§25§3§85§14§50§"
            "21§70§1500§1000§11§62.5§6960§870§4§70§"
            "800§800§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_أو()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_أو",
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
        print("  ✓ تطابق Java فعلي: دوال AW النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
