#!/usr/bin/env python3
# اختبارات موجة DT (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف حفظ أسماء براكين آيسلندا الخامدة محفوظة ومؤشر صفاء مياه بركة لوتس آسيوية
# وساعات تمرين تجديف قوارب تنين، منتقيات عرض واجهة معرض عملات معدنية نادرة
# واستدارة وحشوة قائمة مقهى قطط هادئ وحجم أيقونة لوحة تحكم غواصة استكشافية صغيرة، حقلا رمز
# مرشد أبراج مراقبة ساحلية شكلي وطول عصا قياس منسوب عالي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس صفاء فعلي ولا تتبع تدريب،
# ورمز مرشد أبراج المراقبة الساحلية تنسيق شكلي، وطول العصا يدوي.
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
from sahl_lang.wave_dt_android import (
    ANDROID_DT_COMPONENTS, mountain_suspension_bridge_ropes_check_next, mountain_suspension_bridge_ropes_check_overdue,
    old_jazz_vinyl_records_left, old_jazz_vinyl_records_percent, heritage_fashion_show_share, heritage_fashion_show_total,
    alpaca_yarn_winter_blanket_weaving_share, alpaca_yarn_winter_blanket_weaving_label,
    alpaca_yarn_winter_blanket_weaving_total, asian_lotus_pond_water_clarity_average,
    asian_lotus_pond_water_clarity_gain, asian_lotus_pond_water_clarity_level,
    seasonal_pickled_vegetable_jars_missing, seasonal_pickled_vegetable_jars_percent,
    seasonal_river_level_pole_length_label, seasonal_river_level_pole_length_left,
    colorful_kite_festival_card_radius_dp, is_valid_old_coastal_watchtower_guide, home_aromatic_herbs_planting_left,
    home_aromatic_herbs_planting_price, old_coastal_watchtower_guide_number, small_exploration_submarine_control_panel_icon_size_dp,
    sandy_beach_seashell_samples_left, sandy_beach_seashell_samples_percent, panoramic_mountain_train_trip_balance,
    panoramic_mountain_train_trip_total, balkan_capitals_names_memorization_left,
    balkan_capitals_names_memorization_percent, normalize_old_coastal_watchtower_guide, historical_podcast_recording_studio_share,
    historical_podcast_recording_studio_total, laurel_oil_soap_making_left, laurel_oil_soap_making_price,
    quiet_cat_cafe_list_padding_dp, rowing_drill_share, dragon_boat_rowing_training_day_state,
    dragon_boat_rowing_training_day_total, colorful_mountain_butterfly_watching_kit_missing, colorful_mountain_butterfly_watching_kit_percent,
    snowy_mountain_climbing_kit_missing, snowy_mountain_climbing_kit_percent_calc,
    rare_metal_coins_gallery_facade_width_dp, arabic_calligraphy_ink_lessons_left, arabic_calligraphy_ink_lessons_price,
    sand_handball_court_share, sand_handball_court_total, iceland_dormant_volcanoes_names_diff,
    iceland_dormant_volcanoes_names_direction, iceland_dormant_volcanoes_names_percent)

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
    assert alpaca_yarn_winter_blanket_weaving_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert alpaca_yarn_winter_blanket_weaving_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert alpaca_yarn_winter_blanket_weaving_share(6, 24) == 25
    assert alpaca_yarn_winter_blanket_weaving_share(30, 24) == 100
    assert alpaca_yarn_winter_blanket_weaving_label(10, 24) == "مهيمن"
    assert alpaca_yarn_winter_blanket_weaving_label(7, 24) == "كبير"
    assert alpaca_yarn_winter_blanket_weaving_label(4, 24) == "متوسط"
    assert alpaca_yarn_winter_blanket_weaving_label(2, 24) == "صغير"
    assert iceland_dormant_volcanoes_names_diff(60, 72) == 12
    assert iceland_dormant_volcanoes_names_percent(60, 72) == 20
    assert iceland_dormant_volcanoes_names_percent(0, 10) == 100
    assert iceland_dormant_volcanoes_names_percent(0, 0) == 0
    assert iceland_dormant_volcanoes_names_direction(60, 72) == "فوق الهدف"
    assert iceland_dormant_volcanoes_names_direction(40, 34) == "تحت الهدف"
    assert iceland_dormant_volcanoes_names_direction(25, 25) == "مطابق"
    assert asian_lotus_pond_water_clarity_gain(54, 90) == 36
    assert asian_lotus_pond_water_clarity_level(92) == "ممتاز"
    assert asian_lotus_pond_water_clarity_level(80) == "جيد"
    assert asian_lotus_pond_water_clarity_level(60) == "متوسط"
    assert asian_lotus_pond_water_clarity_level(30) == "ضعيف"
    assert asian_lotus_pond_water_clarity_average([["أ", 40], ["ب", 80]]) == 60
    assert dragon_boat_rowing_training_day_total(7, 1) == 8
    assert rowing_drill_share(7, 1) == 87.5
    assert rowing_drill_share(0, 0) == 0
    assert dragon_boat_rowing_training_day_state(8.5, 1) == "طويل"
    assert dragon_boat_rowing_training_day_state(7, 1) == "متوازن"
    assert dragon_boat_rowing_training_day_state(6, 0.5) == "قصير"
    assert dragon_boat_rowing_training_day_state(5, 0.5) == "قصير جداً"
    assert rare_metal_coins_gallery_facade_width_dp("مريحة") == 360
    assert rare_metal_coins_gallery_facade_width_dp("عملاقة") == -1
    assert colorful_kite_festival_card_radius_dp("مستديرة") == 24
    assert quiet_cat_cafe_list_padding_dp("طويلة") == 24
    assert small_exploration_submarine_control_panel_icon_size_dp("كبير") == 28
    assert normalize_old_coastal_watchtower_guide("123abc") == "ABC123"
    assert normalize_old_coastal_watchtower_guide("xyz-٩٨٧") == "XYZ987"
    assert normalize_old_coastal_watchtower_guide("ABC12") == ""
    assert normalize_old_coastal_watchtower_guide("AB1234") == ""
    assert is_valid_old_coastal_watchtower_guide("ABC123")
    assert old_coastal_watchtower_guide_number("XYZ987") == 987
    assert old_coastal_watchtower_guide_number("غلط") == -1
    assert seasonal_river_level_pole_length_label(90) == "قصير"
    assert seasonal_river_level_pole_length_label(120) == "متوازن"
    assert seasonal_river_level_pole_length_label(150) == "طويل"
    assert seasonal_river_level_pole_length_label(190) == "طويل جداً"
    assert seasonal_river_level_pole_length_label(70) == "غير محسوبة"
    assert seasonal_river_level_pole_length_label(220) == "غير محسوبة"
    assert seasonal_river_level_pole_length_left(100) == 40
    assert seasonal_river_level_pole_length_left(150) == -10
    assert arabic_calligraphy_ink_lessons_left(16, 5) == 11
    assert arabic_calligraphy_ink_lessons_price(1600, 16) == 100
    assert snowy_mountain_climbing_kit_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert snowy_mountain_climbing_kit_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert heritage_fashion_show_total(4, 90, 2) == 720
    assert heritage_fashion_show_share(4, 90, 2) == 360
    assert old_jazz_vinyl_records_left(
        [{"رفوف": 6, "مرتبة": 4},
         {"رفوف": 4, "مرتبة": 2}]) == 4
    assert old_jazz_vinyl_records_percent(
        [{"رفوف": 6, "مرتبة": 3},
         {"رفوف": 4, "مرتبة": 4}]) == 70
    assert home_aromatic_herbs_planting_left(24, 7) == 17
    assert home_aromatic_herbs_planting_price(1200, 24) == 50
    assert seasonal_pickled_vegetable_jars_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert seasonal_pickled_vegetable_jars_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert laurel_oil_soap_making_left(12, 4) == 8
    assert laurel_oil_soap_making_price(1800, 12) == 150
    assert balkan_capitals_names_memorization_left(
        [{"أسماء": 32, "حفظت": 21},
         {"أسماء": 24, "حفظت": 9}]) == 26
    assert balkan_capitals_names_memorization_percent(
        [{"أسماء": 32, "حفظت": 16},
         {"أسماء": 24, "حفظت": 24}]) == 71.4
    assert panoramic_mountain_train_trip_total(14, 260) == 3640
    assert panoramic_mountain_train_trip_balance(14, 260, 1200) == 2440
    assert sandy_beach_seashell_samples_left(
        [{"عينات": 48, "مرتبة": 36},
         {"عينات": 22, "مرتبة": 15}]) == 19
    assert sandy_beach_seashell_samples_percent(
        [{"عينات": 48, "مرتبة": 24},
         {"عينات": 22, "مرتبة": 22}]) == 65.7
    assert sand_handball_court_total(10, 380, 10, 150) == 5300
    assert sand_handball_court_share(10, 380, 10, 150) == 530
    assert colorful_mountain_butterfly_watching_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert colorful_mountain_butterfly_watching_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert historical_podcast_recording_studio_total(2, 240, 1) == 480
    assert historical_podcast_recording_studio_share(2, 240, 2) == 480
    assert mountain_suspension_bridge_ropes_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert mountain_suspension_bridge_ropes_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_DT_COMPONENTS) == 24
    assert len(set(ANDROID_DT_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_df_android import ANDROID_DF_COMPONENTS
    from sahl_lang.wave_dj_android import ANDROID_DJ_COMPONENTS
    from sahl_lang.wave_do_android import ANDROID_DO_COMPONENTS
    assert not set(ANDROID_DT_COMPONENTS) & set(ANDROID_DF_COMPONENTS)
    assert not set(ANDROID_DT_COMPONENTS) & set(ANDROID_DJ_COMPONENTS)
    assert not set(ANDROID_DT_COMPONENTS) & set(ANDROID_DO_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات DT", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية(مصروفات)["اسم"]
اطبع قيمة_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية(مصروفات)[1]["تراكمي"]
حدث_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_حفظ_أسماء_براكين_آيسلندا_الخامدة([["براكين_آيسلندا_الخامدة", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_بركان_آيسلندا(صفحات)["اسم"]
اطبع قيمة_هدف_براكين_آيسلندا_الخامدة(صفحات)[1]["اتجاه"]
متغير صفاء = رسم_مؤشر_صفاء_مياه_بركة_لوتس_آسيوية([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_صفاء_مياه_بركة_لوتس(صفاء)["مستوى"]
اطبع قيمة_صفاء_مياه_بركة_لوتس(صفاء)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_تمرين_تجديف_قوارب_تنين_رياضي([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_تجديف_قوارب_تنين_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_واجهة_معرض_عملات_معدنية_نادرة("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_معرض_عملات_معدنية(عرض_بطاقة, "مريحة")
اطبع عرض_معرض_عملات_معدنية_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_بطاقة_مهرجان_طائرات_ورقية("استدارة")
اطبع قيمة_استدارة_بطاقة_مهرجان_طائرات(استدارة)
متغير حشوة = منتقي_حشوة_قائمة_مقهى_قطط_هادئ("حشوة", "مريحة")
اطبع حشوة_قائمة_مقهى_قطط_هادئ_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة("أيقونة", "كبير")
عين_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة(أيقونة, 0)
اطبع حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة_منتقي(أيقونة)
متغير نادي = حقل_رمز_مرشد_أبراج_مراقبة_ساحلية("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_مرشد_أبراج_مراقبة_ساحلية(نادي)
عين_رمز_مرشد_أبراج_مراقبة_ساحلية(نادي, "987xyz")
اطبع هل_رمز_مرشد_أبراج_مراقبة_ساحلية_صحيح(نادي)
متغير مكتب = حقل_طول_عصا_قياس_منسوب_نهر("مكتب", 120)
اطبع قيمة_طول_عصا_قياس_منسوب(مكتب)["وصف"]
عين_طول_عصا_قياس_منسوب(مكتب, 150)
اطبع وصف_طول_عصا_قياس_منسوب_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "براكين_آيسلندا_الخامدة", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "طويل"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود DT", _interp)


def _interp_cards_boards():
    out = run("""
متغير خط_عربي = بطاقة_حصص_تعليم_خط_عربي_بالحبر("خط عربي بالحبر", 16, 5, 1600)
احضر_حصة_خط_عربي(خط_عربي)
اطبع باقي_خط_عربي_بطاقة(خط_عربي)
متغير حقيبة = لوحة_تجهيز_عدة_تسلق_جبال_ثلجية([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_تسلق_جبال_ثلجية(حقيبة, "ماء", 1)
اطبع ناقص_عدة_تسلق_جبال_لوحة(حقيبة)
متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_عرض_أزياء_تراثية("قاعة عرض أزياء تراثية", 4, 90, 2)
اطبع بدل_جاهزية_قاعة_أزياء_تراثية(إلقاء_مسرحي)
اطبع إجمالي_قاعة_أزياء_تراثية_بطاقة(إلقاء_مسرحي)
متغير رفوف = لوحة_تنظيم_رفوف_أسطوانات_جاز_قديمة([{"اسم": "إبر", "رفوف": 6, "مرتبة": 4}])
رتب_رف_أسطوانات_جاز_قديمة(رفوف, "إبر", 1)
اطبع باقي_رفوف_أسطوانات_جاز_قديمة_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_زراعة_أعشاب_عطرية_منزلية("زراعة أعشاب عطرية منزلية", 24, 7, 1200)
احضر_ورشة_زراعة_أعشاب(نسيج)
اطبع باقي_ورش_زراعة_أعشاب_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_عبوات_مخلل_خضار_موسمي([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_عبوة_مخلل_خضار(ألوان, "أخضر", 1)
اطبع ناقص_عبوات_مخلل_خضار_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_صناعة_صابون_زيت_غار("زجاج", 12, 4, 1800)
احضر_ورشة_صابون_غار(زجاج)
اطبع باقي_ورش_صناعة_صابون_زيت_غار_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أسماء_عواصم_دول_البلقان([{"اسم": "مثل صوفيا", "أسماء": 16, "حفظت": 11}])
تقدم_اسم_عاصمة_بلقانية(حفظ, "مثل صوفيا", 2)
اطبع باقي_أسماء_عواصم_البلقان_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_قطار_جبلي_بانورامي("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_قطار_جبلي(قاعة)
اطبع باقي_قطار_جبلي_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_عينات_أصداف_شاطئ_رملي([{"اسم": "مدن", "عينات": 36, "مرتبة": 27}])
رتب_عينة_صدفة_شاطئ(بطاقات, "مدن", 3)
اطبع باقي_عينات_أصداف_شاطئ_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_ملعب_كرة_يد_رملية("مركب", 10, 380, 10, 150)
اطبع إجمالي_ملعب_كرة_يد_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_رصد_فراشات_جبلية([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_رصد_فراشات(عدة, "أقلام", 1)
اطبع ناقص_عدة_رصد_فراشات_جبلية_لوحة(عدة)
متغير تسجيل_بودكاست_تاريخي = بطاقة_حجز_استوديو_تسجيل_بودكاست_تاريخي("تسجيل بودكاست تاريخي", 2, 240, 1)
اطبع بدل_تأكيد_استوديو_تسجيل_بودكاست_تاريخي(تسجيل_بودكاست_تاريخي)
اطبع إجمالي_تسجيل_بودكاست_تاريخي_بطاقة(تسجيل_بودكاست_تاريخي)
متغير حبال_جسور = لوحة_فحص_حبال_جسور_معلقة_جبلية([{"اسم": "حبل_جسر", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_حبال_جسور_لوحة(حبال_جسور)
بدل_تم_فحص_حبل_جسر(حبال_جسور, "حبل_جسر")
اطبع متأخرات_فحص_حبال_جسور_لوحة(حبال_جسور)
اطبع طول(مكونات_أندرويد_دي_تي())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات DT وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_حفظ_أسماء_براكين_آيسلندا_الخامدة([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_صفاء_مياه_بركة_لوتس_آسيوية([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_تمرين_تجديف_قوارب_تنين_رياضي([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_واجهة_معرض_عملات_معدنية_نادرة("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_مرشد_أبراج_مراقبة_ساحلية("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_عصا_قياس_منسوب_نهر("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_قاعة_عرض_أزياء_تراثية("قاعة عرض أزياء تراثية", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_استوديو_تسجيل_بودكاست_تاريخي("تسجيل بودكاست تاريخي", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_قطار_جبلي_بانورامي("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_ملعب_كرة_يد_رملية("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_عدة_تسلق_جبال_ثلجية([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية(5)', "محتاجة مكون")
check("أخطاء: بيانات DT غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_صفاء_مياه_بركة_لوتس_آسيوية([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_مرشد_أبراج_مراقبة_ساحلية("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_قطار_جبلي_بانورامي("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات DT الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = alpaca_yarn_winter_blanket_weaving_cost_chart([["metro", 8], ["taxi", 6]])
اطبع alpaca_yarn_winter_blanket_weaving_biggest(day)["اسم"]
متغير playing = dragon_boat_rowing_training_chart([["sat", 7, 1]])
اطبع dragon_boat_rowing_training_peak_day(playing)["مجموع"]
اطبع normalize_old_coastal_watchtower_guide_code("123abc")
اطبع seasonal_river_level_pole_length_label(150)
اطبع rare_metal_coins_gallery_facade_width_dp("مريحة")
متغير bag = snowy_mountain_climbing_kit_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع snowy_mountain_climbing_kit_missing_of(bag)
اطبع طول(android_dt_components())
""")
    for needle in ("metro", "8", "ABC123", "طويل", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء DT المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات DT" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_حفظ_أسماء_براكين_آيسلندا_الخامدة([["براكين_آيسلندا_الخامدة", 60, 72]])
        متغير صفاء = رسم_مؤشر_صفاء_مياه_بركة_لوتس_آسيوية([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_تمرين_تجديف_قوارب_تنين_رياضي([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_واجهة_معرض_عملات_معدنية_نادرة("عرض")
        متغير استدارة = منتقي_استدارة_بطاقة_مهرجان_طائرات_ورقية("استدارة")
        متغير حشوة = منتقي_حشوة_قائمة_مقهى_قطط_هادئ("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة("أيقونة")
        متغير نادي = حقل_رمز_مرشد_أبراج_مراقبة_ساحلية("نادي", "ABC123")
        متغير مكتب = حقل_طول_عصا_قياس_منسوب_نهر("مكتب", 120)
        متغير خط_عربي = بطاقة_حصص_تعليم_خط_عربي_بالحبر("خط عربي بالحبر", 16, 5)
        متغير حقيبة = لوحة_تجهيز_عدة_تسلق_جبال_ثلجية(["ماء"])
        متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_عرض_أزياء_تراثية("قاعة عرض أزياء تراثية", 4, 90)
        متغير رفوف = لوحة_تنظيم_رفوف_أسطوانات_جاز_قديمة(["إبر"])
        متغير نسيج = بطاقة_ورش_زراعة_أعشاب_عطرية_منزلية("زراعة أعشاب عطرية منزلية", 24, 7)
        متغير ألوان = لوحة_جرد_عبوات_مخلل_خضار_موسمي(["أخضر"])
        متغير زجاج = بطاقة_ورش_صناعة_صابون_زيت_غار("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أسماء_عواصم_دول_البلقان(["مثل صوفيا"])
        متغير قاعة = بطاقة_رحلة_قطار_جبلي_بانورامي("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_عينات_أصداف_شاطئ_رملي(["مدن"])
        متغير مركب = بطاقة_حجز_ملعب_كرة_يد_رملية("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_رصد_فراشات_جبلية(["أقلام"])
        متغير تسجيل_بودكاست_تاريخي = بطاقة_حجز_استوديو_تسجيل_بودكاست_تاريخي("تسجيل بودكاست تاريخي", 2, 240)
        متغير حبال_جسور = لوحة_فحص_حبال_جسور_معلقة_جبلية(["حبل_جسر"])
        اطبع(قيمة_تجديف_قوارب_تنين_يوم(قراءة))
        اطبع(نظف_رمز_مرشد_أبراج_مراقبة_ساحلية("ABC123"))
        اطبع(طول(مكونات_أندرويد_دي_تي()))
    }
}
""")
    for needle in ("SahlWaveDT.harvestWheatStrawBasketWeavingCostChart(",
                   "SahlWaveDT.saturnIcyMoonsNamesGoalChart(",
                   "SahlWaveDT.mountainOliveNurserySoilMoistureChart(",
                   "SahlWaveDT.sandstoneRockClimbingTrainingChart(",
                   "SahlWaveDT.oldSeaMapsMuseumFacadeWidthPicker(",
                   "SahlWaveDT.colorfulBalloonFestivalCardRadiusPicker(",
                   "SahlWaveDT.mobileChildrenLibraryListPaddingPicker(",
                   "SahlWaveDT.smallSailboatControlPanelIconSizePicker(",
                   "SahlWaveDT.oldCoalMineGuideCodeInput(",
                   "SahlWaveDT.tallDateHarvestLadderLengthInput(",
                   "SahlWaveDT.oliveWoodCarvingLessonsCard(",
                   "SahlWaveDT.shallowFreedivingKitBoard(",
                   "SahlWaveDT.traditionalShadowPuppetHallCard(",
                   "SahlWaveDT.rareIllustratedBooksShelvesBoard(",
                   "SahlWaveDT.seasonalCitrusTreeGraftingCard(",
                   "SahlWaveDT.oldMarketSpiceJarsBoard(",
                   "SahlWaveDT.naturalHoneyCandleMakingWorkshopCard(",
                   "SahlWaveDT.africaGreatRiversNamesMemorizationBoard(",
                   "SahlWaveDT.coralIslandsFerryTripCard(",
                   "SahlWaveDT.colorfulVolcanicRockSamplesBoard(",
                   "SahlWaveDT.outdoorPickleballCourtCard(",
                   "SahlWaveDT.desertStargazingKitBoard(",
                   "SahlWaveDT.craftProductPhotographyStudioCard(",
                   "SahlWaveDT.traditionalWoodenBoatSailsCheckBoard(",
                   "SahlWaveDT.sandstoneRockClimbingTrainingValue(",
                   "SahlWaveDT.normalizeOldCoastalWatchtowerGuideCode(",
                   "import com.sahl.runtime.SahlWaveDT;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة DT", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-dt-studio")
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
    for comp in ANDROID_DT_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال DT: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_دي_تي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية(6, 24)))
    ضيف(أجزاء, وصف_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية(7, 24))
    ضيف(أجزاء, نص(فرق_براكين_آيسلندا_الخامدة(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_بركان_آيسلندا(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_بركان_آيسلندا(40, 34))
    ضيف(أجزاء, نص(تغير_صفاء_مياه_بركة_لوتس(54, 90)))
    ضيف(أجزاء, مستوى_صفاء_مياه_بركة_لوتس(92))
    ضيف(أجزاء, نص(متوسط_صفاء_مياه_بركة_لوتس([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_تجديف_قوارب_تنين_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_تمرين_تجديف_قوارب(7, 1)))
    ضيف(أجزاء, حالة_تجديف_قوارب_تنين_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_معرض_عملات_معدنية_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_مهرجان_طائرات_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_قائمة_مقهى_قطط_هادئ_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_مرشد_أبراج_مراقبة_ساحلية("123abc"))
    ضيف(أجزاء, نص(هل_رمز_مرشد_أبراج_مراقبة_ساحلية_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_مرشد_أبراج_مراقبة_ساحلية("XYZ987")))
    ضيف(أجزاء, وصف_طول_عصا_قياس_منسوب_نهر(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_عصا_قياس_منسوب(150)))
    ضيف(أجزاء, نص(حصص_تعليم_خط_عربي_بالحبر_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_خط_عربي(1600, 16)))
    ضيف(أجزاء, نص(أغراض_تسلق_جبال_ثلجية_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_عدة_تسلق_جبال_ثلجية([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_قاعة_عرض_أزياء_تراثية(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_أزياء_تراثية(4, 90, 2)))
    ضيف(أجزاء, نص(رفوف_أسطوانات_جاز_قديمة_باقية([{"رفوف": 6, "مرتبة": 4}, {"رفوف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_رفوف_أسطوانات_جاز_قديمة([{"رفوف": 6, "مرتبة": 3}, {"رفوف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_زراعة_أعشاب_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_زراعة_أعشاب(1200, 24)))
    ضيف(أجزاء, نص(عبوات_مخلل_خضار_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_عبوات_مخلل_خضار([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_صناعة_صابون_زيت_غار_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_صابون_غار(1800, 12)))
    ضيف(أجزاء, نص(أسماء_عواصم_البلقان_باقية([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أسماء_عواصم_دول_البلقان([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_قطار_جبلي_سياحي(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_قطار_جبلي(14, 260, 1200)))
    ضيف(أجزاء, نص(عينات_أصداف_شاطئ_باقية([{"عينات": 48, "مرتبة": 36}, {"عينات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_عينات_أصداف_شاطئ_رملي([{"عينات": 48, "مرتبة": 24}, {"عينات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_ملعب_كرة_يد_جلسات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_لاعب_كرة_يد(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_رصد_فراشات_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_رصد_فراشات([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_تسجيل_بودكاست_تاريخي(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_استوديو_تسجيل_بودكاست_تاريخي(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_حبال_جسور_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_حبل_جسر([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_دي_تي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§طويل§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_دي_تي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_دي_تي",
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
        print("  ✓ تطابق Java فعلي: دوال DT النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
