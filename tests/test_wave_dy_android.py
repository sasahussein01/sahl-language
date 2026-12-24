#!/usr/bin/env python3
# اختبارات موجة DY (أندرويد وتصميم): ميزانية أدوات ترميم
# زيتي وهدف حفظ أسماء قمم جبال الأطلس العالية محفوظة ومؤشر صفاء سماء مرصد فلكي صحراوي
# وساعات تمرين مبارزة سيف سيف، منتقيات عرض واجهة معرض ساعات رملية نادرة
# واستدارة وحشوة قائمة مشغل تطريز يدوي هادئ وحجم أيقونة لوحة تحكم قاطرة بخارية صغيرة، حقلا رمز
# مرشد كهوف جليدية شمالية شكلي وطول عصا قياس ثلج عالي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس صفاء فعلي ولا تتبع تدريب،
# ورمز مرشد الكهوف الجليدية الشمالية تنسيق شكلي، وطول العصا يدوي.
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
from sahl_lang.wave_dy_android import (
    ANDROID_DY_COMPONENTS, seasonal_beach_umbrellas_check_next, seasonal_beach_umbrellas_check_overdue,
    folded_geographic_maps_records_left, folded_geographic_maps_records_percent, heritage_storyteller_evening_share, heritage_storyteller_evening_total,
    andalusian_manuscript_restoration_tools_share, andalusian_manuscript_restoration_tools_label,
    andalusian_manuscript_restoration_tools_total, desert_observatory_sky_clarity_average,
    desert_observatory_sky_clarity_gain, desert_observatory_sky_clarity_level,
    local_vegetable_seed_boxes_missing, local_vegetable_seed_boxes_percent,
    seasonal_snow_depth_pole_length_label, seasonal_snow_depth_pole_length_left,
    ramadan_lanterns_festival_card_radius_dp, is_valid_northern_ice_caves_guide, handmade_leather_notebook_binding_left,
    handmade_leather_notebook_binding_price, northern_ice_caves_guide_number, small_steam_locomotive_control_panel_icon_size_dp,
    rainforest_tree_leaves_samples_left, rainforest_tree_leaves_samples_percent, slow_river_boat_trip_balance,
    slow_river_boat_trip_total, asia_great_rivers_names_memorization_left,
    asia_great_rivers_names_memorization_percent, normalize_northern_ice_caves_guide, children_audiobooks_recording_studio_share,
    children_audiobooks_recording_studio_total, natural_cotton_fabric_dyeing_left, natural_cotton_fabric_dyeing_price,
    quiet_hand_embroidery_workshop_list_padding_dp, sport_fencing_drill_share, sport_fencing_training_day_state,
    sport_fencing_training_day_total, quiet_beach_camping_kit_missing, quiet_beach_camping_kit_percent,
    migratory_bird_watching_kit_missing, migratory_bird_watching_kit_percent_calc,
    rare_hourglasses_gallery_facade_width_dp, andalusian_ceramic_decoration_lessons_left, andalusian_ceramic_decoration_lessons_price,
    indoor_wall_climbing_court_share, indoor_wall_climbing_court_total, atlas_mountain_peaks_names_diff,
    atlas_mountain_peaks_names_direction, atlas_mountain_peaks_names_percent)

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
    assert andalusian_manuscript_restoration_tools_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert andalusian_manuscript_restoration_tools_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert andalusian_manuscript_restoration_tools_share(6, 24) == 25
    assert andalusian_manuscript_restoration_tools_share(30, 24) == 100
    assert andalusian_manuscript_restoration_tools_label(10, 24) == "مهيمن"
    assert andalusian_manuscript_restoration_tools_label(7, 24) == "كبير"
    assert andalusian_manuscript_restoration_tools_label(4, 24) == "متوسط"
    assert andalusian_manuscript_restoration_tools_label(2, 24) == "صغير"
    assert atlas_mountain_peaks_names_diff(60, 72) == 12
    assert atlas_mountain_peaks_names_percent(60, 72) == 20
    assert atlas_mountain_peaks_names_percent(0, 10) == 100
    assert atlas_mountain_peaks_names_percent(0, 0) == 0
    assert atlas_mountain_peaks_names_direction(60, 72) == "فوق الهدف"
    assert atlas_mountain_peaks_names_direction(40, 34) == "تحت الهدف"
    assert atlas_mountain_peaks_names_direction(25, 25) == "مطابق"
    assert desert_observatory_sky_clarity_gain(54, 90) == 36
    assert desert_observatory_sky_clarity_level(92) == "ممتاز"
    assert desert_observatory_sky_clarity_level(80) == "جيد"
    assert desert_observatory_sky_clarity_level(60) == "متوسط"
    assert desert_observatory_sky_clarity_level(30) == "ضعيف"
    assert desert_observatory_sky_clarity_average([["أ", 40], ["ب", 80]]) == 60
    assert sport_fencing_training_day_total(7, 1) == 8
    assert sport_fencing_drill_share(7, 1) == 87.5
    assert sport_fencing_drill_share(0, 0) == 0
    assert sport_fencing_training_day_state(8.5, 1) == "طويل"
    assert sport_fencing_training_day_state(7, 1) == "متوازن"
    assert sport_fencing_training_day_state(6, 0.5) == "قصير"
    assert sport_fencing_training_day_state(5, 0.5) == "قصير جداً"
    assert rare_hourglasses_gallery_facade_width_dp("مريحة") == 360
    assert rare_hourglasses_gallery_facade_width_dp("عملاقة") == -1
    assert ramadan_lanterns_festival_card_radius_dp("مستديرة") == 24
    assert quiet_hand_embroidery_workshop_list_padding_dp("طويلة") == 24
    assert small_steam_locomotive_control_panel_icon_size_dp("كبير") == 28
    assert normalize_northern_ice_caves_guide("123abc") == "ABC123"
    assert normalize_northern_ice_caves_guide("xyz-٩٨٧") == "XYZ987"
    assert normalize_northern_ice_caves_guide("ABC12") == ""
    assert normalize_northern_ice_caves_guide("AB1234") == ""
    assert is_valid_northern_ice_caves_guide("ABC123")
    assert northern_ice_caves_guide_number("XYZ987") == 987
    assert northern_ice_caves_guide_number("غلط") == -1
    assert seasonal_snow_depth_pole_length_label(90) == "قصير"
    assert seasonal_snow_depth_pole_length_label(120) == "متوازن"
    assert seasonal_snow_depth_pole_length_label(150) == "طويل"
    assert seasonal_snow_depth_pole_length_label(190) == "طويل جداً"
    assert seasonal_snow_depth_pole_length_label(70) == "غير محسوبة"
    assert seasonal_snow_depth_pole_length_label(220) == "غير محسوبة"
    assert seasonal_snow_depth_pole_length_left(100) == 40
    assert seasonal_snow_depth_pole_length_left(150) == -10
    assert andalusian_ceramic_decoration_lessons_left(16, 5) == 11
    assert andalusian_ceramic_decoration_lessons_price(1600, 16) == 100
    assert migratory_bird_watching_kit_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert migratory_bird_watching_kit_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert heritage_storyteller_evening_total(4, 90, 2) == 720
    assert heritage_storyteller_evening_share(4, 90, 2) == 360
    assert folded_geographic_maps_records_left(
        [{"رفوف": 6, "مرتبة": 4},
         {"رفوف": 4, "مرتبة": 2}]) == 4
    assert folded_geographic_maps_records_percent(
        [{"رفوف": 6, "مرتبة": 3},
         {"رفوف": 4, "مرتبة": 4}]) == 70
    assert handmade_leather_notebook_binding_left(24, 7) == 17
    assert handmade_leather_notebook_binding_price(1200, 24) == 50
    assert local_vegetable_seed_boxes_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert local_vegetable_seed_boxes_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert natural_cotton_fabric_dyeing_left(12, 4) == 8
    assert natural_cotton_fabric_dyeing_price(1800, 12) == 150
    assert asia_great_rivers_names_memorization_left(
        [{"أسماء": 32, "حفظت": 21},
         {"أسماء": 24, "حفظت": 9}]) == 26
    assert asia_great_rivers_names_memorization_percent(
        [{"أسماء": 32, "حفظت": 16},
         {"أسماء": 24, "حفظت": 24}]) == 71.4
    assert slow_river_boat_trip_total(14, 260) == 3640
    assert slow_river_boat_trip_balance(14, 260, 1200) == 2440
    assert rainforest_tree_leaves_samples_left(
        [{"عينات": 48, "مرتبة": 36},
         {"عينات": 22, "مرتبة": 15}]) == 19
    assert rainforest_tree_leaves_samples_percent(
        [{"عينات": 48, "مرتبة": 24},
         {"عينات": 22, "مرتبة": 22}]) == 65.7
    assert indoor_wall_climbing_court_total(10, 380, 10, 150) == 5300
    assert indoor_wall_climbing_court_share(10, 380, 10, 150) == 530
    assert quiet_beach_camping_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert quiet_beach_camping_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert children_audiobooks_recording_studio_total(2, 240, 1) == 480
    assert children_audiobooks_recording_studio_share(2, 240, 2) == 480
    assert seasonal_beach_umbrellas_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert seasonal_beach_umbrellas_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_DY_COMPONENTS) == 24
    assert len(set(ANDROID_DY_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_dt_android import ANDROID_DT_COMPONENTS
    from sahl_lang.wave_dj_android import ANDROID_DJ_COMPONENTS
    from sahl_lang.wave_do_android import ANDROID_DO_COMPONENTS
    assert not set(ANDROID_DY_COMPONENTS) & set(ANDROID_DT_COMPONENTS)
    assert not set(ANDROID_DY_COMPONENTS) & set(ANDROID_DJ_COMPONENTS)
    assert not set(ANDROID_DY_COMPONENTS) & set(ANDROID_DO_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات DY", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_أدوات_ترميم_مخطوطات_أندلسية(مصروفات)["اسم"]
اطبع قيمة_ميزانية_أدوات_ترميم_مخطوطات_أندلسية(مصروفات)[1]["تراكمي"]
حدث_ميزانية_أدوات_ترميم_مخطوطات_أندلسية(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_أدوات_ترميم_مخطوطات_أندلسية(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_حفظ_أسماء_قمم_جبال_الأطلس_العالية([["قمم_جبال_الأطلس_العالية", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_قمة_الأطلس(صفحات)["اسم"]
اطبع قيمة_هدف_قمم_جبال_الأطلس_العالية(صفحات)[1]["اتجاه"]
متغير صفاء = رسم_مؤشر_صفاء_سماء_مرصد_فلكي_صحراوي([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_صفاء_سماء_مرصد_فلكي(صفاء)["مستوى"]
اطبع قيمة_صفاء_سماء_مرصد_فلكي(صفاء)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_تمرين_مبارزة_سيف_رياضية([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_مبارزة_سيف_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_واجهة_معرض_ساعات_رملية_نادرة("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_معرض_ساعات_رملية(عرض_بطاقة, "مريحة")
اطبع عرض_معرض_ساعات_رملية_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_بطاقة_مهرجان_فوانيس_رمضانية("استدارة")
اطبع قيمة_استدارة_بطاقة_مهرجان_فوانيس(استدارة)
متغير حشوة = منتقي_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ("حشوة", "مريحة")
اطبع حشوة_قائمة_مشغل_تطريز_يدوي_هادئ_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة("أيقونة", "كبير")
عين_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة(أيقونة, 0)
اطبع حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة_منتقي(أيقونة)
متغير نادي = حقل_رمز_مرشد_كهوف_جليدية_شمالية("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_مرشد_كهوف_جليدية_شمالية(نادي)
عين_رمز_مرشد_كهوف_جليدية_شمالية(نادي, "987xyz")
اطبع هل_رمز_مرشد_كهوف_جليدية_شمالية_صحيح(نادي)
متغير مكتب = حقل_طول_عصا_قياس_ارتفاع_ثلج("مكتب", 120)
اطبع قيمة_طول_عصا_قياس_ثلج(مكتب)["وصف"]
عين_طول_عصا_قياس_ثلج(مكتب, 150)
اطبع وصف_طول_عصا_قياس_ثلج_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "قمم_جبال_الأطلس_العالية", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "طويل"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود DY", _interp)


def _interp_cards_boards():
    out = run("""
متغير زخرفة_خزف = بطاقة_حصص_تعليم_زخرفة_خزف_أندلسي("زخرفة خزف أندلسي", 16, 5, 1600)
احضر_حصة_زخرفة_خزف(زخرفة_خزف)
اطبع باقي_زخرفة_خزف_بطاقة(زخرفة_خزف)
متغير حقيبة = لوحة_تجهيز_عدة_مراقبة_طيور_مهاجرة([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_مراقبة_طيور_مهاجرة(حقيبة, "ماء", 1)
اطبع ناقص_عدة_مراقبة_طيور_لوحة(حقيبة)
متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_حكواتي_تراثي_مسائي("قاعة حكواتي تراثي مسائي", 4, 90, 2)
اطبع بدل_جاهزية_قاعة_حكواتي_تراثي(إلقاء_مسرحي)
اطبع إجمالي_قاعة_حكواتي_تراثي_بطاقة(إلقاء_مسرحي)
متغير رفوف = لوحة_تنظيم_رفوف_خرائط_جغرافية_مطوية([{"اسم": "إبر", "رفوف": 6, "مرتبة": 4}])
رتب_رف_خرائط_جغرافية_مطوية(رفوف, "إبر", 1)
اطبع باقي_رفوف_خرائط_جغرافية_مطوية_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_تجليد_دفاتر_جلدية_يدوية("تجليد دفاتر جلدية يدوية", 24, 7, 1200)
احضر_ورشة_تجليد_دفاتر(نسيج)
اطبع باقي_ورش_تجليد_دفاتر_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_صناديق_بذور_خضار_بلدية([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_صندوق_بذور_خضار(ألوان, "أخضر", 1)
اطبع ناقص_صناديق_بذور_خضار_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_صباغة_أقمشة_قطنية_طبيعية("زجاج", 12, 4, 1800)
احضر_ورشة_صباغة_قطن(زجاج)
اطبع باقي_ورش_صباغة_أقمشة_قطنية_طبيعية_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أسماء_أنهار_آسيا_الكبرى([{"اسم": "مثل صوفيا", "أسماء": 16, "حفظت": 11}])
تقدم_اسم_نهر_آسيوي(حفظ, "مثل صوفيا", 2)
اطبع باقي_أسماء_أنهار_آسيا_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_قارب_نهري_بطيء("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_قارب_نهري(قاعة)
اطبع باقي_قارب_نهري_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_عينات_أوراق_أشجار_غابات([{"اسم": "مدن", "عينات": 36, "مرتبة": 27}])
رتب_عينة_ورقة_شجرة(بطاقات, "مدن", 3)
اطبع باقي_عينات_أوراق_أشجار_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_صالة_تسلق_جدران_داخلية("مركب", 10, 380, 10, 150)
اطبع إجمالي_صالة_تسلق_جدران_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_تخييم_شاطئ_هادئ([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_تخييم_شاطئ(عدة, "أقلام", 1)
اطبع ناقص_عدة_تخييم_شاطئ_هادئ_لوحة(عدة)
متغير تسجيل_كتب_صوتية = بطاقة_حجز_استوديو_تسجيل_كتب_صوتية("تسجيل كتب صوتية", 2, 240, 1)
اطبع بدل_تأكيد_استوديو_تسجيل_كتب_صوتية(تسجيل_كتب_صوتية)
اطبع إجمالي_تسجيل_كتب_صوتية_بطاقة(تسجيل_كتب_صوتية)
متغير مظلات_شاطئ = لوحة_فحص_مظلات_شاطئ_موسمية_ملونة([{"اسم": "مظلة_شاطئ", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_مظلات_شاطئ_لوحة(مظلات_شاطئ)
بدل_تم_فحص_مظلة_شاطئ(مظلات_شاطئ, "مظلة_شاطئ")
اطبع متأخرات_فحص_مظلات_شاطئ_لوحة(مظلات_شاطئ)
اطبع طول(مكونات_أندرويد_دي_واي())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات DY وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_حفظ_أسماء_قمم_جبال_الأطلس_العالية([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_صفاء_سماء_مرصد_فلكي_صحراوي([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_تمرين_مبارزة_سيف_رياضية([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_واجهة_معرض_ساعات_رملية_نادرة("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_مرشد_كهوف_جليدية_شمالية("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_عصا_قياس_ارتفاع_ثلج("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_قاعة_حكواتي_تراثي_مسائي("قاعة حكواتي تراثي مسائي", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_استوديو_تسجيل_كتب_صوتية("تسجيل كتب صوتية", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_قارب_نهري_بطيء("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_صالة_تسلق_جدران_داخلية("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_عدة_مراقبة_طيور_مهاجرة([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_أدوات_ترميم_مخطوطات_أندلسية(5)', "محتاجة مكون")
check("أخطاء: بيانات DY غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_صفاء_سماء_مرصد_فلكي_صحراوي([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_مرشد_كهوف_جليدية_شمالية("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_قارب_نهري_بطيء("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات DY الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = andalusian_manuscript_restoration_tools_cost_chart([["metro", 8], ["taxi", 6]])
اطبع andalusian_manuscript_restoration_tools_biggest(day)["اسم"]
متغير playing = sport_fencing_training_chart([["sat", 7, 1]])
اطبع sport_fencing_training_peak_day(playing)["مجموع"]
اطبع normalize_northern_ice_caves_guide_code("123abc")
اطبع seasonal_snow_depth_pole_length_label(150)
اطبع rare_hourglasses_gallery_facade_width_dp("مريحة")
متغير bag = migratory_bird_watching_kit_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع migratory_bird_watching_kit_missing_of(bag)
اطبع طول(android_dy_components())
""")
    for needle in ("metro", "8", "ABC123", "طويل", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء DY المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات DY" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_حفظ_أسماء_قمم_جبال_الأطلس_العالية([["قمم_جبال_الأطلس_العالية", 60, 72]])
        متغير صفاء = رسم_مؤشر_صفاء_سماء_مرصد_فلكي_صحراوي([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_تمرين_مبارزة_سيف_رياضية([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_واجهة_معرض_ساعات_رملية_نادرة("عرض")
        متغير استدارة = منتقي_استدارة_بطاقة_مهرجان_فوانيس_رمضانية("استدارة")
        متغير حشوة = منتقي_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة("أيقونة")
        متغير نادي = حقل_رمز_مرشد_كهوف_جليدية_شمالية("نادي", "ABC123")
        متغير مكتب = حقل_طول_عصا_قياس_ارتفاع_ثلج("مكتب", 120)
        متغير زخرفة_خزف = بطاقة_حصص_تعليم_زخرفة_خزف_أندلسي("زخرفة خزف أندلسي", 16, 5)
        متغير حقيبة = لوحة_تجهيز_عدة_مراقبة_طيور_مهاجرة(["ماء"])
        متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_حكواتي_تراثي_مسائي("قاعة حكواتي تراثي مسائي", 4, 90)
        متغير رفوف = لوحة_تنظيم_رفوف_خرائط_جغرافية_مطوية(["إبر"])
        متغير نسيج = بطاقة_ورش_تجليد_دفاتر_جلدية_يدوية("تجليد دفاتر جلدية يدوية", 24, 7)
        متغير ألوان = لوحة_جرد_صناديق_بذور_خضار_بلدية(["أخضر"])
        متغير زجاج = بطاقة_ورش_صباغة_أقمشة_قطنية_طبيعية("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أسماء_أنهار_آسيا_الكبرى(["مثل صوفيا"])
        متغير قاعة = بطاقة_رحلة_قارب_نهري_بطيء("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_عينات_أوراق_أشجار_غابات(["مدن"])
        متغير مركب = بطاقة_حجز_صالة_تسلق_جدران_داخلية("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_تخييم_شاطئ_هادئ(["أقلام"])
        متغير تسجيل_كتب_صوتية = بطاقة_حجز_استوديو_تسجيل_كتب_صوتية("تسجيل كتب صوتية", 2, 240)
        متغير مظلات_شاطئ = لوحة_فحص_مظلات_شاطئ_موسمية_ملونة(["مظلة_شاطئ"])
        اطبع(قيمة_مبارزة_سيف_يوم(قراءة))
        اطبع(نظف_رمز_مرشد_كهوف_جليدية_شمالية("ABC123"))
        اطبع(طول(مكونات_أندرويد_دي_واي()))
    }
}
""")
    for needle in ("SahlWaveDY.andalusianManuscriptRestorationToolsCostChart(",
                   "SahlWaveDY.atlasMountainPeaksNamesGoalChart(",
                   "SahlWaveDY.desertObservatorySkyClarityChart(",
                   "SahlWaveDY.sportFencingTrainingChart(",
                   "SahlWaveDY.rareHourglassesGalleryFacadeWidthPicker(",
                   "SahlWaveDY.ramadanLanternsFestivalCardRadiusPicker(",
                   "SahlWaveDY.quietHandEmbroideryWorkshopListPaddingPicker(",
                   "SahlWaveDY.smallSteamLocomotiveControlPanelIconSizePicker(",
                   "SahlWaveDY.northernIceCavesGuideCodeInput(",
                   "SahlWaveDY.seasonalSnowDepthPoleLengthInput(",
                   "SahlWaveDY.andalusianCeramicDecorationLessonsCard(",
                   "SahlWaveDY.migratoryBirdWatchingKitBoard(",
                   "SahlWaveDY.heritageStorytellerEveningHallCard(",
                   "SahlWaveDY.foldedGeographicMapsShelvesBoard(",
                   "SahlWaveDY.handmadeLeatherNotebookBindingCard(",
                   "SahlWaveDY.localVegetableSeedBoxesBoard(",
                   "SahlWaveDY.naturalCottonFabricDyeingWorkshopCard(",
                   "SahlWaveDY.asiaGreatRiversNamesMemorizationBoard(",
                   "SahlWaveDY.slowRiverBoatTripCard(",
                   "SahlWaveDY.rainforestTreeLeavesSamplesBoard(",
                   "SahlWaveDY.indoorWallClimbingCourtCard(",
                   "SahlWaveDY.quietBeachCampingKitBoard(",
                   "SahlWaveDY.childrenAudiobooksRecordingStudioCard(",
                   "SahlWaveDY.seasonalBeachUmbrellasCheckBoard(",
                   "SahlWaveDY.sportFencingTrainingValue(",
                   "SahlWaveDY.normalizeNorthernIceCavesGuideCode(",
                   "import com.sahl.runtime.SahlWaveDY;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة DY", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-dy-studio")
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
    for comp in ANDROID_DY_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال DY: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_دي_واي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_أدوات_ترميم_مخطوطات_أندلسية([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_أدوات_ترميم_مخطوطات_أندلسية(6, 24)))
    ضيف(أجزاء, وصف_بند_أدوات_ترميم_مخطوطات_أندلسية(7, 24))
    ضيف(أجزاء, نص(فرق_قمم_جبال_الأطلس_العالية(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_قمة_الأطلس(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_قمة_الأطلس(40, 34))
    ضيف(أجزاء, نص(تغير_صفاء_سماء_مرصد_فلكي(54, 90)))
    ضيف(أجزاء, مستوى_صفاء_سماء_مرصد_فلكي(92))
    ضيف(أجزاء, نص(متوسط_صفاء_سماء_مرصد_فلكي([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_مبارزة_سيف_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_تمرين_مبارزة_سيف_رياضية(7, 1)))
    ضيف(أجزاء, حالة_مبارزة_سيف_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_معرض_ساعات_رملية_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_مهرجان_فوانيس_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_قائمة_مشغل_تطريز_يدوي_هادئ_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_مرشد_كهوف_جليدية_شمالية("123abc"))
    ضيف(أجزاء, نص(هل_رمز_مرشد_كهوف_جليدية_شمالية_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_مرشد_كهوف_جليدية_شمالية("XYZ987")))
    ضيف(أجزاء, وصف_طول_عصا_قياس_ارتفاع_ثلج(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_عصا_قياس_ثلج(150)))
    ضيف(أجزاء, نص(حصص_تعليم_زخرفة_خزف_أندلسي_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_زخرفة_خزف(1600, 16)))
    ضيف(أجزاء, نص(أغراض_مراقبة_طيور_مهاجرة_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_عدة_مراقبة_طيور_مهاجرة([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_قاعة_حكواتي_تراثي_مسائي(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_حكواتي_تراثي(4, 90, 2)))
    ضيف(أجزاء, نص(رفوف_خرائط_جغرافية_مطوية_باقية([{"رفوف": 6, "مرتبة": 4}, {"رفوف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_رفوف_خرائط_جغرافية_مطوية([{"رفوف": 6, "مرتبة": 3}, {"رفوف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_تجليد_دفاتر_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_تجليد_دفاتر(1200, 24)))
    ضيف(أجزاء, نص(صناديق_بذور_خضار_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_صناديق_بذور_خضار([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_صباغة_أقمشة_قطنية_طبيعية_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_صباغة_قطن(1800, 12)))
    ضيف(أجزاء, نص(أسماء_أنهار_آسيا_باقية([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أسماء_أنهار_آسيا_الكبرى([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_قارب_نهري_سياحي(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_قارب_نهري(14, 260, 1200)))
    ضيف(أجزاء, نص(عينات_أوراق_أشجار_باقية([{"عينات": 48, "مرتبة": 36}, {"عينات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_عينات_أوراق_أشجار_غابات([{"عينات": 48, "مرتبة": 24}, {"عينات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_صالة_تسلق_جدران_جلسات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_متسلق_جدران(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_تخييم_شاطئ_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_تخييم_شاطئ([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_تسجيل_كتب_صوتية(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_استوديو_تسجيل_كتب_صوتية(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_مظلات_شاطئ_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_مظلة_شاطئ([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_دي_واي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§طويل§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_دي_واي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_دي_واي",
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
        print("  ✓ تطابق Java فعلي: دوال DY النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
