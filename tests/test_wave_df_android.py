#!/usr/bin/env python3
# اختبارات موجة DF (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف حفظ أسماء نجوم ملاحة سماوية محفوظة ومؤشر نقاء هواء غابات صنوبر جبلية
# وساعات تدريب تسلق جدران، منتقيات عرض رف معرض ساعات جيب أثرية
# واستدارة وحشوة صف جدول تمرين جمباز فني وحجم أيقونة شريط تحرير بودكاست وثائقي، حقلا رمز
# فني معايرة محطات رصد زلزالي شكلي وطول عصا مشي جبلي قابلة للطي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس نقاء فعلي ولا تتبع تدريب،
# ورمز فني معايرة محطات الرصد الزلزالي تنسيق شكلي، وطول العصا يدوي.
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
from sahl_lang.wave_df_android import (
    ANDROID_DF_COMPONENTS, home_mist_maker_check_next, home_mist_maker_check_overdue,
    pearl_buttons_left, pearl_buttons_percent, folk_dance_training_share, folk_dance_training_total,
    stained_glass_pigment_budget_share, stained_glass_pigment_budget_label,
    stained_glass_pigment_budget_total, pine_forest_air_purity_average,
    pine_forest_air_purity_gain, pine_forest_air_purity_level,
    jasmine_perfume_bottles_missing, jasmine_perfume_bottles_percent,
    folding_trekking_pole_length_label, folding_trekking_pole_length_left,
    wood_sculpture_exhibition_invitation_radius_dp, is_valid_seismic_station_calibration_technician, palm_frond_basketry_left,
    palm_frond_basketry_price, seismic_station_calibration_technician_number, documentary_podcast_toolbar_icon_size_dp,
    rare_stamp_album_pages_left, rare_stamp_album_pages_percent, thermal_balloon_tour_trip_balance,
    thermal_balloon_tour_trip_total, atlas_mountains_names_memorization_left,
    atlas_mountains_names_memorization_percent, normalize_seismic_station_calibration_technician, documentary_dubbing_studio_share,
    documentary_dubbing_studio_total, aromatic_herb_drying_left, aromatic_herb_drying_price,
    artistic_gymnastics_schedule_row_padding_dp, climbing_training_share, indoor_climbing_training_day_state,
    indoor_climbing_training_day_total, rocky_canyon_exploration_kit_missing, rocky_canyon_exploration_kit_percent,
    migratory_birdwatching_kit_missing, migratory_birdwatching_kit_percent_calc,
    pocket_watch_shelf_width_dp, diwani_calligraphy_lessons_left, diwani_calligraphy_lessons_price,
    indoor_padel_court_share, indoor_padel_court_total, celestial_star_names_diff,
    celestial_star_names_direction, celestial_star_names_percent)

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
    assert stained_glass_pigment_budget_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert stained_glass_pigment_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert stained_glass_pigment_budget_share(6, 24) == 25
    assert stained_glass_pigment_budget_share(30, 24) == 100
    assert stained_glass_pigment_budget_label(10, 24) == "مهيمن"
    assert stained_glass_pigment_budget_label(7, 24) == "كبير"
    assert stained_glass_pigment_budget_label(4, 24) == "متوسط"
    assert stained_glass_pigment_budget_label(2, 24) == "صغير"
    assert celestial_star_names_diff(60, 72) == 12
    assert celestial_star_names_percent(60, 72) == 20
    assert celestial_star_names_percent(0, 10) == 100
    assert celestial_star_names_percent(0, 0) == 0
    assert celestial_star_names_direction(60, 72) == "فوق الهدف"
    assert celestial_star_names_direction(40, 34) == "تحت الهدف"
    assert celestial_star_names_direction(25, 25) == "مطابق"
    assert pine_forest_air_purity_gain(54, 90) == 36
    assert pine_forest_air_purity_level(92) == "ممتاز"
    assert pine_forest_air_purity_level(80) == "جيد"
    assert pine_forest_air_purity_level(60) == "متوسط"
    assert pine_forest_air_purity_level(30) == "ضعيف"
    assert pine_forest_air_purity_average([["أ", 40], ["ب", 80]]) == 60
    assert indoor_climbing_training_day_total(7, 1) == 8
    assert climbing_training_share(7, 1) == 87.5
    assert climbing_training_share(0, 0) == 0
    assert indoor_climbing_training_day_state(8.5, 1) == "طويل"
    assert indoor_climbing_training_day_state(7, 1) == "متوازن"
    assert indoor_climbing_training_day_state(6, 0.5) == "قصير"
    assert indoor_climbing_training_day_state(5, 0.5) == "قصير جداً"
    assert pocket_watch_shelf_width_dp("مريحة") == 360
    assert pocket_watch_shelf_width_dp("عملاقة") == -1
    assert wood_sculpture_exhibition_invitation_radius_dp("مستديرة") == 24
    assert artistic_gymnastics_schedule_row_padding_dp("واسعة") == 24
    assert documentary_podcast_toolbar_icon_size_dp("كبير") == 28
    assert normalize_seismic_station_calibration_technician("123abc") == "ABC123"
    assert normalize_seismic_station_calibration_technician("xyz-٩٨٧") == "XYZ987"
    assert normalize_seismic_station_calibration_technician("ABC12") == ""
    assert normalize_seismic_station_calibration_technician("AB1234") == ""
    assert is_valid_seismic_station_calibration_technician("ABC123")
    assert seismic_station_calibration_technician_number("XYZ987") == 987
    assert seismic_station_calibration_technician_number("غلط") == -1
    assert folding_trekking_pole_length_label(90) == "ضيق"
    assert folding_trekking_pole_length_label(120) == "متوازن"
    assert folding_trekking_pole_length_label(150) == "واسع"
    assert folding_trekking_pole_length_label(190) == "واسع جداً"
    assert folding_trekking_pole_length_label(70) == "غير محسوبة"
    assert folding_trekking_pole_length_label(220) == "غير محسوبة"
    assert folding_trekking_pole_length_left(100) == 40
    assert folding_trekking_pole_length_left(150) == -10
    assert diwani_calligraphy_lessons_left(16, 5) == 11
    assert diwani_calligraphy_lessons_price(1600, 16) == 100
    assert migratory_birdwatching_kit_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert migratory_birdwatching_kit_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert folk_dance_training_total(4, 90, 2) == 720
    assert folk_dance_training_share(4, 90, 2) == 360
    assert pearl_buttons_left(
        [{"أدراج": 6, "مرتبة": 4},
         {"أدراج": 4, "مرتبة": 2}]) == 4
    assert pearl_buttons_percent(
        [{"أدراج": 6, "مرتبة": 3},
         {"أدراج": 4, "مرتبة": 4}]) == 70
    assert palm_frond_basketry_left(24, 7) == 17
    assert palm_frond_basketry_price(1200, 24) == 50
    assert jasmine_perfume_bottles_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert jasmine_perfume_bottles_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert aromatic_herb_drying_left(12, 4) == 8
    assert aromatic_herb_drying_price(1800, 12) == 150
    assert atlas_mountains_names_memorization_left(
        [{"أسماء": 32, "حفظت": 21},
         {"أسماء": 24, "حفظت": 9}]) == 26
    assert atlas_mountains_names_memorization_percent(
        [{"أسماء": 32, "حفظت": 16},
         {"أسماء": 24, "حفظت": 24}]) == 71.4
    assert thermal_balloon_tour_trip_total(14, 260) == 3640
    assert thermal_balloon_tour_trip_balance(14, 260, 1200) == 2440
    assert rare_stamp_album_pages_left(
        [{"بطاقات": 48, "مرتبة": 36},
         {"بطاقات": 22, "مرتبة": 15}]) == 19
    assert rare_stamp_album_pages_percent(
        [{"بطاقات": 48, "مرتبة": 24},
         {"بطاقات": 22, "مرتبة": 22}]) == 65.7
    assert indoor_padel_court_total(10, 380, 10, 150) == 5300
    assert indoor_padel_court_share(10, 380, 10, 150) == 530
    assert rocky_canyon_exploration_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert rocky_canyon_exploration_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert documentary_dubbing_studio_total(2, 240, 1) == 480
    assert documentary_dubbing_studio_share(2, 240, 2) == 480
    assert home_mist_maker_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert home_mist_maker_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_DF_COMPONENTS) == 24
    assert len(set(ANDROID_DF_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_cz_android import ANDROID_CZ_COMPONENTS
    from sahl_lang.wave_ct_android import ANDROID_CT_COMPONENTS
    assert not set(ANDROID_DF_COMPONENTS) & set(ANDROID_CZ_COMPONENTS)
    assert not set(ANDROID_DF_COMPONENTS) & set(ANDROID_CT_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات DF", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_أصباغ_زجاج_معشق_حرفية([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_أصباغ_زجاج_معشق_حرفية(مصروفات)["اسم"]
اطبع قيمة_ميزانية_أصباغ_زجاج_معشق_حرفية(مصروفات)[1]["تراكمي"]
حدث_ميزانية_أصباغ_زجاج_معشق_حرفية(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_أصباغ_زجاج_معشق_حرفية(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_حفظ_أسماء_نجوم_ملاحة_سماوية([["نجوم_ملاحة_سماوية", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_سماوي(صفحات)["اسم"]
اطبع قيمة_هدف_نجوم_ملاحة_سماوية(صفحات)[1]["اتجاه"]
متغير صفاء = رسم_مؤشر_نقاء_هواء_غابات_صنوبر_جبلية([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_نقاء_هواء_غابات_صنوبر(صفاء)["مستوى"]
اطبع قيمة_نقاء_هواء_غابات_صنوبر(صفاء)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_تدريب_تسلق_جدران_داخلية([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_تسلق_جدران_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_رف_معرض_ساعات_جيب_أثرية("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_معرض_ساعات_جيب(عرض_بطاقة, "مريحة")
اطبع عرض_معرض_ساعات_جيب_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_بطاقة_دعوة_معرض_نحت_خشبي("استدارة")
اطبع قيمة_استدارة_بطاقة_دعوة_معرض_نحت(استدارة)
متغير حشوة = منتقي_حشوة_صف_جدول_تمرين_جمباز_فني("حشوة", "مريحة")
اطبع حشوة_صف_جدول_تمرين_جمباز_فني_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي("أيقونة", "كبير")
عين_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي(أيقونة, 0)
اطبع حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي_منتقي(أيقونة)
متغير نادي = حقل_رمز_فني_معايرة_محطات_رصد_زلزالي("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_فني_معايرة_محطات_رصد_زلزالي(نادي)
عين_رمز_فني_معايرة_محطات_رصد_زلزالي(نادي, "987xyz")
اطبع هل_رمز_فني_معايرة_محطات_رصد_زلزالي_صحيح(نادي)
متغير مكتب = حقل_طول_عصا_مشي_جبلي_قابلة_للطي("مكتب", 120)
اطبع قيمة_طول_عصا_مشي_جبلي(مكتب)["وصف"]
عين_طول_عصا_مشي_جبلي(مكتب, 150)
اطبع وصف_طول_عصا_مشي_جبلي_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "نجوم_ملاحة_سماوية", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "واسع"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود DF", _interp)


def _interp_cards_boards():
    out = run("""
متغير خط_ديواني = بطاقة_حصص_تعليم_خط_ديواني("خط ديواني", 16, 5, 1600)
احضر_حصة_خط_ديواني(خط_ديواني)
اطبع باقي_خط_ديواني_بطاقة(خط_ديواني)
متغير حقيبة = لوحة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_رصد_طيور(حقيبة, "ماء", 1)
اطبع ناقص_عدة_رصد_طيور_مهاجرة_لوحة(حقيبة)
متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_تدريب_رقص_فلكلوري("قاعة تدريب رقص فلكلوري", 4, 90, 2)
اطبع بدل_جاهزية_قاعة_رقص_فلكلوري(إلقاء_مسرحي)
اطبع إجمالي_قاعة_رقص_فلكلوري_بطاقة(إلقاء_مسرحي)
متغير رفوف = لوحة_تنظيم_أدراج_أزرار_صدفية_ملونة([{"اسم": "إبر", "أدراج": 6, "مرتبة": 4}])
رتب_درج_أزرار_صدفية(رفوف, "إبر", 1)
اطبع باقي_أدراج_أزرار_صدفية_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_صناعة_سلال_خوص_يدوية("صناعة سلال خوص يدوية", 24, 7, 1200)
احضر_ورشة_سلال_خوص(نسيج)
اطبع باقي_ورش_سلال_خوص_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_عبوات_عطر_ياسمين_تقليدي([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_عبوة_عطر_ياسمين(ألوان, "أخضر", 1)
اطبع ناقص_عبوات_عطر_ياسمين_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_تجفيف_أعشاب_عطرية("زجاج", 12, 4, 1800)
احضر_ورشة_تجفيف_أعشاب(زجاج)
اطبع باقي_ورش_تجفيف_أعشاب_عطرية_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أسماء_جبال_الأطلس([{"اسم": "مثل النيل", "أسماء": 16, "حفظت": 11}])
تقدم_اسم_جبل(حفظ, "مثل النيل", 2)
اطبع باقي_أسماء_جبال_الأطلس_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_منطاد_حراري_سياحي("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_منطاد_حراري(قاعة)
اطبع باقي_منطاد_حراري_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_صفحات_ألبوم_طوابع_نادرة([{"اسم": "مدن", "بطاقات": 36, "مرتبة": 27}])
رتب_صفحة_ألبوم_طوابع(بطاقات, "مدن", 3)
اطبع باقي_صفحات_ألبوم_طوابع_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_صالة_بادل_داخلية_مغطاة("مركب", 10, 380, 10, 150)
اطبع إجمالي_صالة_بادل_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_استكشاف_وديان_صخرية([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_استكشاف_وديان(عدة, "أقلام", 1)
اطبع ناقص_عدة_استكشاف_وديان_صخرية_لوحة(عدة)
متغير دبلجة_أفلام_وثائقية = بطاقة_حجز_استوديو_دبلجة_أفلام_وثائقية("دبلجة أفلام وثائقية", 2, 240, 1)
اطبع بدل_تأكيد_استوديو_دبلجة_أفلام_وثائقية(دبلجة_أفلام_وثائقية)
اطبع إجمالي_دبلجة_أفلام_وثائقية_بطاقة(دبلجة_أفلام_وثائقية)
متغير أجهزة_ضباب = لوحة_فحص_أجهزة_صنع_ضباب_منزلية([{"اسم": "جهاز_ضباب", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_أجهزة_ضباب_لوحة(أجهزة_ضباب)
بدل_تم_فحص_جهاز_ضباب(أجهزة_ضباب, "جهاز_ضباب")
اطبع متأخرات_فحص_أجهزة_ضباب_لوحة(أجهزة_ضباب)
اطبع طول(مكونات_أندرويد_دي_إف())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات DF وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_أصباغ_زجاج_معشق_حرفية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_أصباغ_زجاج_معشق_حرفية([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_أصباغ_زجاج_معشق_حرفية([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_حفظ_أسماء_نجوم_ملاحة_سماوية([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_نقاء_هواء_غابات_صنوبر_جبلية([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_تدريب_تسلق_جدران_داخلية([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_رف_معرض_ساعات_جيب_أثرية("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_فني_معايرة_محطات_رصد_زلزالي("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_عصا_مشي_جبلي_قابلة_للطي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_قاعة_تدريب_رقص_فلكلوري("قاعة تدريب رقص فلكلوري", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_استوديو_دبلجة_أفلام_وثائقية("دبلجة أفلام وثائقية", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_منطاد_حراري_سياحي("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_صالة_بادل_داخلية_مغطاة("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_أصباغ_زجاج_معشق_حرفية(5)', "محتاجة مكون")
check("أخطاء: بيانات DF غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_نقاء_هواء_غابات_صنوبر_جبلية([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_فني_معايرة_محطات_رصد_زلزالي("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_منطاد_حراري_سياحي("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات DF الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = stained_glass_pigment_budget_cost_chart([["metro", 8], ["taxi", 6]])
اطبع stained_glass_pigment_budget_biggest(day)["اسم"]
متغير playing = indoor_climbing_training_chart([["sat", 7, 1]])
اطبع indoor_climbing_training_peak_day(playing)["مجموع"]
اطبع normalize_seismic_station_calibration_technician_code("123abc")
اطبع folding_trekking_pole_length_label(150)
اطبع pocket_watch_shelf_width_dp("مريحة")
متغير bag = migratory_birdwatching_kit_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع migratory_birdwatching_kit_missing_of(bag)
اطبع طول(android_df_components())
""")
    for needle in ("metro", "8", "ABC123", "واسع", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء DF المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات DF" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_أصباغ_زجاج_معشق_حرفية([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_حفظ_أسماء_نجوم_ملاحة_سماوية([["نجوم_ملاحة_سماوية", 60, 72]])
        متغير صفاء = رسم_مؤشر_نقاء_هواء_غابات_صنوبر_جبلية([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_تدريب_تسلق_جدران_داخلية([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_رف_معرض_ساعات_جيب_أثرية("عرض")
        متغير استدارة = منتقي_استدارة_بطاقة_دعوة_معرض_نحت_خشبي("استدارة")
        متغير حشوة = منتقي_حشوة_صف_جدول_تمرين_جمباز_فني("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي("أيقونة")
        متغير نادي = حقل_رمز_فني_معايرة_محطات_رصد_زلزالي("نادي", "ABC123")
        متغير مكتب = حقل_طول_عصا_مشي_جبلي_قابلة_للطي("مكتب", 120)
        متغير خط_ديواني = بطاقة_حصص_تعليم_خط_ديواني("خط ديواني", 16, 5)
        متغير حقيبة = لوحة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية(["ماء"])
        متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_تدريب_رقص_فلكلوري("قاعة تدريب رقص فلكلوري", 4, 90)
        متغير رفوف = لوحة_تنظيم_أدراج_أزرار_صدفية_ملونة(["إبر"])
        متغير نسيج = بطاقة_ورش_صناعة_سلال_خوص_يدوية("صناعة سلال خوص يدوية", 24, 7)
        متغير ألوان = لوحة_جرد_عبوات_عطر_ياسمين_تقليدي(["أخضر"])
        متغير زجاج = بطاقة_ورش_تجفيف_أعشاب_عطرية("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أسماء_جبال_الأطلس(["مثل النيل"])
        متغير قاعة = بطاقة_رحلة_منطاد_حراري_سياحي("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_صفحات_ألبوم_طوابع_نادرة(["مدن"])
        متغير مركب = بطاقة_حجز_صالة_بادل_داخلية_مغطاة("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_استكشاف_وديان_صخرية(["أقلام"])
        متغير دبلجة_أفلام_وثائقية = بطاقة_حجز_استوديو_دبلجة_أفلام_وثائقية("دبلجة أفلام وثائقية", 2, 240)
        متغير أجهزة_ضباب = لوحة_فحص_أجهزة_صنع_ضباب_منزلية(["جهاز_ضباب"])
        اطبع(قيمة_تسلق_جدران_يوم(قراءة))
        اطبع(نظف_رمز_فني_معايرة_محطات_رصد_زلزالي("ABC123"))
        اطبع(طول(مكونات_أندرويد_دي_إف()))
    }
}
""")
    for needle in ("SahlWaveDF.stainedGlassPigmentBudgetCostChart(",
                   "SahlWaveDF.celestialStarNamesGoalChart(",
                   "SahlWaveDF.pineForestAirPurityChart(",
                   "SahlWaveDF.indoorClimbingTrainingChart(",
                   "SahlWaveDF.pocketWatchShelfWidthPicker(",
                   "SahlWaveDF.woodSculptureExhibitionInvitationRadiusPicker(",
                   "SahlWaveDF.artisticGymnasticsScheduleRowPaddingPicker(",
                   "SahlWaveDF.documentaryPodcastToolbarIconSizePicker(",
                   "SahlWaveDF.seismicStationCalibrationTechnicianCodeInput(",
                   "SahlWaveDF.foldingTrekkingPoleLengthInput(",
                   "SahlWaveDF.diwaniCalligraphyLessonsCard(",
                   "SahlWaveDF.migratoryBirdwatchingKitBoard(",
                   "SahlWaveDF.folkDanceTrainingHallCard(",
                   "SahlWaveDF.pearlButtonDrawersBoard(",
                   "SahlWaveDF.palmFrondBasketryCard(",
                   "SahlWaveDF.jasminePerfumeBottlesBoard(",
                   "SahlWaveDF.aromaticHerbDryingWorkshopCard(",
                   "SahlWaveDF.atlasMountainsNamesMemorizationBoard(",
                   "SahlWaveDF.thermalBalloonTourTripCard(",
                   "SahlWaveDF.rareStampAlbumPagesBoard(",
                   "SahlWaveDF.indoorPadelCourtCard(",
                   "SahlWaveDF.rockyCanyonExplorationKitBoard(",
                   "SahlWaveDF.documentaryDubbingStudioCard(",
                   "SahlWaveDF.homeMistMakerCheckBoard(",
                   "SahlWaveDF.indoorClimbingTrainingValue(",
                   "SahlWaveDF.normalizeSeismicStationCalibrationTechnicianCode(",
                   "import com.sahl.runtime.SahlWaveDF;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة DF", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-df-studio")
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
    for comp in ANDROID_DF_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال DF: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_دي_إف() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_أصباغ_زجاج_معشق_حرفية([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_أصباغ_زجاج_معشق_حرفية(6, 24)))
    ضيف(أجزاء, وصف_بند_أصباغ_زجاج_معشق_حرفية(7, 24))
    ضيف(أجزاء, نص(فرق_نجوم_ملاحة_سماوية(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_سماوي(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_سماوي(40, 34))
    ضيف(أجزاء, نص(تغير_نقاء_هواء_غابات_صنوبر(54, 90)))
    ضيف(أجزاء, مستوى_نقاء_هواء_غابات_صنوبر(92))
    ضيف(أجزاء, نص(متوسط_نقاء_هواء_غابات_صنوبر([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_تسلق_جدران_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_تمرين_تسلق(7, 1)))
    ضيف(أجزاء, حالة_تسلق_جدران_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_معرض_ساعات_جيب_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_دعوة_معرض_نحت_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_صف_جدول_تمرين_جمباز_فني_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_فني_معايرة_محطات_رصد_زلزالي("123abc"))
    ضيف(أجزاء, نص(هل_رمز_فني_معايرة_محطات_رصد_زلزالي_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_فني_معايرة_محطات_رصد_زلزالي("XYZ987")))
    ضيف(أجزاء, وصف_طول_عصا_مشي_جبلي_قابلة_للطي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_عصا_مشي_جبلي(150)))
    ضيف(أجزاء, نص(حصص_تعليم_خط_ديواني_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_خط_ديواني(1600, 16)))
    ضيف(أجزاء, نص(أغراض_رصد_طيور_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_قاعة_تدريب_رقص_فلكلوري(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_رقص_فلكلوري(4, 90, 2)))
    ضيف(أجزاء, نص(أدراج_أزرار_صدفية_باقية([{"أدراج": 6, "مرتبة": 4}, {"أدراج": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أدراج_أزرار_صدفية([{"أدراج": 6, "مرتبة": 3}, {"أدراج": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_سلال_خوص_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_سلال_خوص(1200, 24)))
    ضيف(أجزاء, نص(عبوات_عطر_ياسمين_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_عبوات_عطر_ياسمين([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_تجفيف_أعشاب_عطرية_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_تجفيف_أعشاب(1800, 12)))
    ضيف(أجزاء, نص(أسماء_جبال_الأطلس_باقية([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أسماء_جبال_الأطلس([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_منطاد_حراري_سياحي(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_منطاد_حراري(14, 260, 1200)))
    ضيف(أجزاء, نص(صفحات_ألبوم_طوابع_باقية([{"بطاقات": 48, "مرتبة": 36}, {"بطاقات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_صفحات_ألبوم_طوابع_نادرة([{"بطاقات": 48, "مرتبة": 24}, {"بطاقات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_صالة_بادل_جلسات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_لاعب_بادل(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_استكشاف_وديان_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_استكشاف_وديان([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_دبلجة_أفلام_وثائقية(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_استوديو_دبلجة_أفلام_وثائقية(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_أجهزة_ضباب_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_جهاز_ضباب([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_دي_إف())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§واسع§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_دي_إف()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_دي_إف",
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
        print("  ✓ تطابق Java فعلي: دوال DF النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
