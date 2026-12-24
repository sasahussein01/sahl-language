#!/usr/bin/env python3
# اختبارات موجة BN (أندرويد وتصميم): تكلفة صيانة دراجة
# شهرية وهدف دقائق بيانو أسبوعية ومؤشر هدوء مسائي
# ونوم ليل وقيلولة، منتقيات عرض بطاقة أفقية واستدارة
# شريط بحث وحشوة قائمة جانبية وحجم أيقونة تنقل، حقلا رمز
# نادي قراءة شكلي وعرض مكتب دراسة يدوي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس هدوء فعلي ولا تتبع نوم،
# ورمز نادي القراءة تنسيق شكلي، وعرض المكتب يدوي.
# غير مختبر على Galaxy A72 الحقيقي.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_bn_android import (
    ANDROID_BN_COMPONENTS, tire_next, tire_overdue,
    shelves_left, shelves_percent, tent_share, tent_total,
    bike_maintenance_share, bike_maintenance_label,
    bike_maintenance_total, evening_calm_average,
    evening_calm_gain, evening_calm_level,
    stitch_threads_missing, stitch_threads_percent,
    study_desk_width_label, study_desk_width_left,
    search_bar_radius_dp, is_valid_reading_club, violin_left,
    violin_price, reading_club_number, nav_icon_size_dp,
    stamps_left, stamps_percent, photo_studio_balance,
    photo_studio_total, hamza_dictation_left,
    hamza_dictation_percent, normalize_reading_club, ground_tennis_share,
    ground_tennis_total, wood_carving_left, wood_carving_price,
    side_list_padding_dp, sleep_night_share, sleep_day_state,
    sleep_day_total, mountain_overnight_kit_missing, mountain_overnight_kit_percent,
    morning_pool_bag_missing, morning_pool_bag_percent_calc,
    horizontal_card_width_dp, swimming_left, swimming_price,
    lake_boat_share, lake_boat_total, piano_minutes_diff,
    piano_minutes_direction, piano_minutes_percent)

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
    assert bike_maintenance_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert bike_maintenance_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert bike_maintenance_share(6, 24) == 25
    assert bike_maintenance_share(30, 24) == 100
    assert bike_maintenance_label(10, 24) == "مهيمن"
    assert bike_maintenance_label(7, 24) == "كبير"
    assert bike_maintenance_label(4, 24) == "متوسط"
    assert bike_maintenance_label(2, 24) == "صغير"
    assert piano_minutes_diff(60, 72) == 12
    assert piano_minutes_percent(60, 72) == 20
    assert piano_minutes_percent(0, 10) == 100
    assert piano_minutes_percent(0, 0) == 0
    assert piano_minutes_direction(60, 72) == "فوق الهدف"
    assert piano_minutes_direction(40, 34) == "تحت الهدف"
    assert piano_minutes_direction(25, 25) == "مطابق"
    assert evening_calm_gain(54, 90) == 36
    assert evening_calm_level(92) == "ممتاز"
    assert evening_calm_level(80) == "جيد"
    assert evening_calm_level(60) == "متوسط"
    assert evening_calm_level(30) == "ضعيف"
    assert evening_calm_average([["أ", 40], ["ب", 80]]) == 60
    assert sleep_day_total(7, 1) == 8
    assert sleep_night_share(7, 1) == 87.5
    assert sleep_night_share(0, 0) == 0
    assert sleep_day_state(8.5, 1) == "طويل"
    assert sleep_day_state(7, 1) == "متوازن"
    assert sleep_day_state(6, 0.5) == "قصير"
    assert sleep_day_state(5, 0.5) == "قصير جداً"
    assert horizontal_card_width_dp("مريحة") == 360
    assert horizontal_card_width_dp("عملاقة") == -1
    assert search_bar_radius_dp("مستديرة") == 24
    assert side_list_padding_dp("واسعة") == 24
    assert nav_icon_size_dp("كبير") == 28
    assert normalize_reading_club("123abc") == "ABC123"
    assert normalize_reading_club("xyz-٩٨٧") == "XYZ987"
    assert normalize_reading_club("ABC12") == ""
    assert normalize_reading_club("AB1234") == ""
    assert is_valid_reading_club("ABC123")
    assert reading_club_number("XYZ987") == 987
    assert reading_club_number("غلط") == -1
    assert study_desk_width_label(90) == "ضيق"
    assert study_desk_width_label(120) == "متوازن"
    assert study_desk_width_label(150) == "واسع"
    assert study_desk_width_label(190) == "واسع جداً"
    assert study_desk_width_label(70) == "غير محسوبة"
    assert study_desk_width_label(220) == "غير محسوبة"
    assert study_desk_width_left(100) == 40
    assert study_desk_width_left(150) == -10
    assert swimming_left(16, 5) == 11
    assert swimming_price(1600, 16) == 100
    assert morning_pool_bag_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert morning_pool_bag_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert tent_total(4, 90, 2) == 720
    assert tent_share(4, 90, 2) == 360
    assert shelves_left(
        [{"رفوف": 6, "مرتبة": 4},
         {"رفوف": 4, "مرتبة": 2}]) == 4
    assert shelves_percent(
        [{"رفوف": 6, "مرتبة": 3},
         {"رفوف": 4, "مرتبة": 4}]) == 70
    assert violin_left(24, 7) == 17
    assert violin_price(1200, 24) == 50
    assert stitch_threads_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert stitch_threads_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert wood_carving_left(12, 4) == 8
    assert wood_carving_price(1800, 12) == 150
    assert hamza_dictation_left(
        [{"كلمات": 32, "أتقنت": 21},
         {"كلمات": 24, "أتقنت": 9}]) == 26
    assert hamza_dictation_percent(
        [{"كلمات": 32, "أتقنت": 16},
         {"كلمات": 24, "أتقنت": 24}]) == 71.4
    assert photo_studio_total(14, 260) == 3640
    assert photo_studio_balance(14, 260, 1200) == 2440
    assert stamps_left(
        [{"طوابع": 48, "مرتبة": 36},
         {"طوابع": 22, "مرتبة": 15}]) == 19
    assert stamps_percent(
        [{"طوابع": 48, "مرتبة": 24},
         {"طوابع": 22, "مرتبة": 22}]) == 65.7
    assert lake_boat_total(10, 380, 10, 150) == 5300
    assert lake_boat_share(10, 380, 10, 150) == 530
    assert mountain_overnight_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert mountain_overnight_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert ground_tennis_total(2, 240, 1) == 480
    assert ground_tennis_share(2, 240, 2) == 480
    assert tire_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert tire_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_BN_COMPONENTS) == 24
    assert len(set(ANDROID_BN_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_bk_android import ANDROID_BK_COMPONENTS
    from sahl_lang.wave_bf_android import ANDROID_BF_COMPONENTS
    assert not set(ANDROID_BN_COMPONENTS) & set(ANDROID_BK_COMPONENTS)
    assert not set(ANDROID_BN_COMPONENTS) & set(ANDROID_BF_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات BN", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_تكلفة_صيانة_دراجة_شهرية([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_صيانة_دراجة(مصروفات)["اسم"]
اطبع قيمة_تكلفة_صيانة_دراجة(مصروفات)[1]["تراكمي"]
حدث_تكلفة_صيانة_دراجة(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_صيانة_دراجة(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_دقائق_عزف_بيانو([["رواية", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_بيانو(صفحات)["اسم"]
اطبع قيمة_هدف_بيانو(صفحات)[1]["اتجاه"]
متغير هدوء = رسم_مؤشر_هدوء_مذاكرة_مسائي([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_هدوء_مسائي(هدوء)["مستوى"]
اطبع قيمة_هدوء_مسائي(هدوء)[1]["تغير_عن_أول"]
متغير نوم = رسم_ساعات_نوم_ليل_قيلولة([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_نوم_يوم(نوم)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_بطاقة_أفقية_هادية("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_بطاقة_أفقية(عرض_بطاقة, "مريحة")
اطبع عرض_بطاقة_أفقية_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_شريط_بحث_هادي("استدارة")
اطبع قيمة_استدارة_بحث(استدارة)
متغير حشوة = منتقي_حشوة_قائمة_جانبية("حشوة", "مريحة")
اطبع حشوة_جانبية_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_تنقل_رئيسي("أيقونة", "كبير")
عين_حجم_أيقونة_تنقل(أيقونة, 0)
اطبع حجم_أيقونة_تنقل_منتقي(أيقونة)
متغير نادي = حقل_رمز_نادي_قراءة("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_نادي_قراءة(نادي)
عين_رمز_نادي_قراءة(نادي, "987xyz")
اطبع هل_رمز_نادي_قراءة_صحيح(نادي)
متغير مكتب = حقل_عرض_مكتب_دراسة_يدوي("مكتب", 120)
اطبع قيمة_عرض_مكتب(مكتب)["وصف"]
عين_عرض_مكتب(مكتب, 150)
اطبع وصف_عرض_مكتب_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "رواية", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "واسع"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود BN", _interp)


def _interp_cards_boards():
    out = run("""
متغير سباحة = بطاقة_حصص_سباحة_هادية("سباحة", 16, 5, 1600)
احضر_حصة_سباحة_هادية(سباحة)
اطبع باقي_سباحة_هادية_بطاقة(سباحة)
متغير حقيبة = لوحة_تجهيز_حقيبة_مسبح_صباحي([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_مسبح_صباحي(حقيبة, "ماء", 1)
اطبع ناقص_حقيبة_مسبح_صباحي_لوحة(حقيبة)
متغير دراجة = بطاقة_استئجار_خيمة_تخييم("دراجة", 4, 90, 2)
اطبع بدل_جاهزية_خيمة_تخييم(دراجة)
اطبع إجمالي_خيمة_تخييم_بطاقة(دراجة)
متغير رفوف = لوحة_تنظيم_رفوف_مخزن_مطبخ([{"اسم": "بهارات", "رفوف": 6, "مرتبة": 4}])
رتب_رف_مخزن_مطبخ(رفوف, "بهارات", 1)
اطبع باقي_رفوف_مطبخ_لوحة(رفوف)
متغير كمان = بطاقة_دروس_كمان_مبتدئين("كمان", 24, 7, 1200)
احضر_درس_كمان(كمان)
اطبع باقي_دروس_كمان_بطاقة(كمان)
متغير ألوان = لوحة_جرد_خيوط_غرز_يدوية([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_خيط_غرز_يدوي(ألوان, "أخضر", 1)
اطبع ناقص_خيوط_غرز_يدوية_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_نحت_خشب_هادية("زجاج", 12, 4, 1800)
احضر_ورشة_نحت(زجاج)
اطبع باقي_ورش_نحت_بطاقة(زجاج)
متغير إملاء = لوحة_متابعة_تدريب_إملاء_همزات([{"اسم": "همزة وصل", "كلمات": 16, "أتقنت": 11}])
تقدم_كلمة_إملاء_همزات(إملاء, "همزة وصل", 2)
اطبع باقي_كلمات_إملاء_همزات_لوحة(إملاء)
متغير قاعة = بطاقة_تأجير_استوديو_تصوير_هادي("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_استوديو_تصوير(قاعة)
اطبع باقي_استوديو_تصوير_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_طوابع_قديمة([{"اسم": "مدن", "طوابع": 36, "مرتبة": 27}])
رتب_طابع_قديم(بطاقات, "مدن", 3)
اطبع باقي_طوابع_لوحة(بطاقات)
متغير مركب = بطاقة_رحلة_قارب_بحيرة_هادية("مركب", 10, 380, 10, 150)
اطبع إجمالي_قارب_بحيرة_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_مبيت_جبلي([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_مبيت_جبلي(عدة, "أقلام", 1)
اطبع ناقص_عدة_مبيت_جبلي_لوحة(عدة)
متغير تنس = بطاقة_حجز_ملعب_تنس_أرضي("تنس", 2, 240, 1)
اطبع بدل_تأكيد_تنس_أرضي(تنس)
اطبع إجمالي_تنس_أرضي_بطاقة(تنس)
متغير إطارات = لوحة_فحص_إطارات_دراجات([{"اسم": "إطار", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_إطارات_لوحة(إطارات)
بدل_تم_فحص_إطار(إطارات, "إطار")
اطبع متأخرات_فحص_إطارات_لوحة(إطارات)
اطبع طول(مكونات_أندرويد_بي_إن())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات BN وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_تكلفة_صيانة_دراجة_شهرية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_تكلفة_صيانة_دراجة_شهرية([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_تكلفة_صيانة_دراجة_شهرية([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_دقائق_عزف_بيانو([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_هدوء_مذاكرة_مسائي([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_نوم_ليل_قيلولة([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_بطاقة_أفقية_هادية("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_نادي_قراءة("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_عرض_مكتب_دراسة_يدوي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_خيمة_تخييم("دراجة", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_ملعب_تنس_أرضي("تنس", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_تأجير_استوديو_تصوير_هادي("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_رحلة_قارب_بحيرة_هادية("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_حقيبة_مسبح_صباحي([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_تكلفة_صيانة_دراجة(5)', "محتاجة مكون")
check("أخطاء: بيانات BN غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_هدوء_مذاكرة_مسائي([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_تنقل_رئيسي("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_نادي_قراءة("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_تأجير_استوديو_تصوير_هادي("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات BN الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = bike_maintenance_cost_chart([["metro", 8], ["taxi", 6]])
اطبع bike_maintenance_biggest(day)["اسم"]
متغير sleep = night_nap_sleep_chart([["sat", 7, 1]])
اطبع sleep_peak_day(sleep)["مجموع"]
اطبع normalize_reading_club_code("123abc")
اطبع study_desk_width_label(150)
اطبع horizontal_card_width_dp("مريحة")
متغير bag = morning_pool_bag_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع morning_pool_bag_missing_of(bag)
اطبع طول(android_bn_components())
""")
    for needle in ("metro", "8", "ABC123", "واسع", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء BN المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات BN" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_تكلفة_صيانة_دراجة_شهرية([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_دقائق_عزف_بيانو([["رواية", 60, 72]])
        متغير هدوء = رسم_مؤشر_هدوء_مذاكرة_مسائي([["أ", 54], ["ب", 90]])
        متغير نوم = رسم_ساعات_نوم_ليل_قيلولة([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_بطاقة_أفقية_هادية("عرض")
        متغير استدارة = منتقي_استدارة_شريط_بحث_هادي("استدارة")
        متغير حشوة = منتقي_حشوة_قائمة_جانبية("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_تنقل_رئيسي("أيقونة")
        متغير نادي = حقل_رمز_نادي_قراءة("نادي", "ABC123")
        متغير مكتب = حقل_عرض_مكتب_دراسة_يدوي("مكتب", 120)
        متغير سباحة = بطاقة_حصص_سباحة_هادية("سباحة", 16, 5)
        متغير حقيبة = لوحة_تجهيز_حقيبة_مسبح_صباحي(["ماء"])
        متغير دراجة = بطاقة_استئجار_خيمة_تخييم("دراجة", 4, 90)
        متغير رفوف = لوحة_تنظيم_رفوف_مخزن_مطبخ(["بهارات"])
        متغير كمان = بطاقة_دروس_كمان_مبتدئين("كمان", 24, 7)
        متغير ألوان = لوحة_جرد_خيوط_غرز_يدوية(["أخضر"])
        متغير زجاج = بطاقة_ورش_نحت_خشب_هادية("زجاج", 12, 4)
        متغير إملاء = لوحة_متابعة_تدريب_إملاء_همزات(["همزة وصل"])
        متغير قاعة = بطاقة_تأجير_استوديو_تصوير_هادي("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_طوابع_قديمة(["مدن"])
        متغير مركب = بطاقة_رحلة_قارب_بحيرة_هادية("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_مبيت_جبلي(["أقلام"])
        متغير تنس = بطاقة_حجز_ملعب_تنس_أرضي("تنس", 2, 240)
        متغير إطارات = لوحة_فحص_إطارات_دراجات(["إطار"])
        اطبع(قيمة_نوم_يوم(نوم))
        اطبع(نظف_رمز_نادي_قراءة("ABC123"))
        اطبع(طول(مكونات_أندرويد_بي_إن()))
    }
}
""")
    for needle in ("SahlWaveBN.bikeMaintenanceCostChart(",
                   "SahlWaveBN.pianoPracticeGoalChart(",
                   "SahlWaveBN.eveningStudyCalmChart(",
                   "SahlWaveBN.nightNapSleepChart(",
                   "SahlWaveBN.horizontalCardWidthPicker(",
                   "SahlWaveBN.searchBarRadiusPicker(",
                   "SahlWaveBN.sideListPaddingPicker(",
                   "SahlWaveBN.navIconSizePicker(",
                   "SahlWaveBN.readingClubCodeInput(",
                   "SahlWaveBN.studyDeskWidthInput(",
                   "SahlWaveBN.swimmingCard(",
                   "SahlWaveBN.morningPoolBagBoard(",
                   "SahlWaveBN.tentRentalCard(",
                   "SahlWaveBN.kitchenShelvesBoard(",
                   "SahlWaveBN.violinLessonsCard(",
                   "SahlWaveBN.handStitchThreadsBoard(",
                   "SahlWaveBN.woodCarvingWorkshopCard(",
                   "SahlWaveBN.hamzaDictationBoard(",
                   "SahlWaveBN.photoStudioCard(",
                   "SahlWaveBN.oldStampsBoard(",
                   "SahlWaveBN.lakeBoatCard(",
                   "SahlWaveBN.mountainOvernightKitBoard(",
                   "SahlWaveBN.groundTennisCourtCard(",
                   "SahlWaveBN.bikeTireBoard(",
                   "SahlWaveBN.nightNapSleepValue(",
                   "SahlWaveBN.normalizeReadingClubCode(",
                   "import com.sahl.runtime.SahlWaveBN;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة BN", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-bn-studio")
    for rel in ("sahl.json", "src/main.sahl",
                "src/screens/home.sahl",
                "src/screens/charts.sahl",
                "src/screens/forms.sahl",
                "src/screens/life.sahl",
                "src/screens/market.sahl",
                "assets/images/gallery-dunes.jpg",
                "assets/images/gallery-mountain.jpg",
                "assets/images/gallery-city.jpg",
                "assets/fonts/noto-arabic.ttf",
                "assets/fonts/noto-arabic-semibold.ttf",
                "assets/lottie/success.json",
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
    for comp in ANDROID_BN_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال BN: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_بي_إن() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_تكلفة_صيانة_دراجة([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_صيانة_دراجة(6, 24)))
    ضيف(أجزاء, وصف_بند_صيانة_دراجة(7, 24))
    ضيف(أجزاء, نص(فرق_دقائق_بيانو(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_بيانو(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_بيانو(40, 34))
    ضيف(أجزاء, نص(تغير_هدوء_مسائي(54, 90)))
    ضيف(أجزاء, مستوى_هدوء_مذاكرة_مساء(92))
    ضيف(أجزاء, نص(متوسط_هدوء_مسائي([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_نوم_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_ليل_نوم(7, 1)))
    ضيف(أجزاء, حالة_نوم_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_بطاقة_أفقية_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بحث_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_جانبية_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_تنقل_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_نادي_قراءة("123abc"))
    ضيف(أجزاء, نص(هل_رمز_نادي_قراءة_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_نادي_قراءة("XYZ987")))
    ضيف(أجزاء, وصف_عرض_مكتب_يدوي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_مكتب_دراسة(150)))
    ضيف(أجزاء, نص(حصص_سباحة_هادية_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_سباحة_هادية(1600, 16)))
    ضيف(أجزاء, نص(أغراض_مسبح_صباحي_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة_مسبح_صباحي([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_خيمة_تخييم(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_خيمة_تخييم(4, 90, 2)))
    ضيف(أجزاء, نص(رفوف_مطبخ_باقية([{"رفوف": 6, "مرتبة": 4}, {"رفوف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_رفوف_مطبخ([{"رفوف": 6, "مرتبة": 3}, {"رفوف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(دروس_كمان_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_درس_كمان(1200, 24)))
    ضيف(أجزاء, نص(خيوط_غرز_يدوية_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_خيوط_غرز([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_نحت_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_نحت(1800, 12)))
    ضيف(أجزاء, نص(كلمات_إملاء_همزات_باقية([{"كلمات": 32, "أتقنت": 21}, {"كلمات": 24, "أتقنت": 9}])))
    ضيف(أجزاء, نص(نسبة_تدريب_إملاء_همزات([{"كلمات": 32, "أتقنت": 16}, {"كلمات": 24, "أتقنت": 24}])))
    ضيف(أجزاء, نص(إجمالي_استوديو_تصوير_هادي(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_استوديو_تصوير(14, 260, 1200)))
    ضيف(أجزاء, نص(طوابع_قديمة_باقية([{"طوابع": 48, "مرتبة": 36}, {"طوابع": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_طوابع([{"طوابع": 48, "مرتبة": 24}, {"طوابع": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_قارب_بحيرة_وجبات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_راكب_بحيرة(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_مبيت_جبلي_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_مبيت_جبلي([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_تنس_أرضي(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_ملعب_تنس_أرضي(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_إطارات_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_إطار([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_بي_إن())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§واسع§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_بي_إن()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_بي_إن",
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
        print("  ✓ تطابق Java فعلي: دوال BN النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
