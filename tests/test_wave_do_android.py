#!/usr/bin/env python3
# اختبارات موجة DO (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف حفظ أسماء أقمار زحل الجليدية محفوظة ومؤشر رطوبة تربة مشتل زيتون جبلي
# وساعات تمرين تسلق صخور رملية، منتقيات عرض واجهة متحف خرائط بحرية قديمة
# واستدارة وحشوة قائمة مكتبة أطفال متنقلة وحجم أيقونة لوحة تحكم قارب شراعي صغير، حقلا رمز
# مرشد مناجم فحم قديمة شكلي وطول سلم حصاد تمر عالي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس رطوبة فعلي ولا تتبع تدريب،
# ورمز مرشد مناجم الفحم القديمة تنسيق شكلي، وطول السلم يدوي.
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
from sahl_lang.wave_do_android import (
    ANDROID_DO_COMPONENTS, traditional_wooden_boat_sails_check_next, traditional_wooden_boat_sails_check_overdue,
    rare_illustrated_books_left, rare_illustrated_books_percent, traditional_shadow_puppet_share, traditional_shadow_puppet_total,
    harvest_wheat_straw_basket_weaving_share, harvest_wheat_straw_basket_weaving_label,
    harvest_wheat_straw_basket_weaving_total, mountain_olive_nursery_soil_moisture_average,
    mountain_olive_nursery_soil_moisture_gain, mountain_olive_nursery_soil_moisture_level,
    old_market_spice_jars_missing, old_market_spice_jars_percent,
    tall_date_harvest_ladder_length_label, tall_date_harvest_ladder_length_left,
    colorful_balloon_festival_card_radius_dp, is_valid_old_coal_mine_guide, seasonal_citrus_tree_grafting_left,
    seasonal_citrus_tree_grafting_price, old_coal_mine_guide_number, small_sailboat_control_panel_icon_size_dp,
    colorful_volcanic_rock_samples_left, colorful_volcanic_rock_samples_percent, coral_islands_ferry_trip_balance,
    coral_islands_ferry_trip_total, africa_great_rivers_names_memorization_left,
    africa_great_rivers_names_memorization_percent, normalize_old_coal_mine_guide, craft_product_photography_studio_share,
    craft_product_photography_studio_total, natural_honey_candle_making_left, natural_honey_candle_making_price,
    mobile_children_library_list_padding_dp, climbing_drill_share, sandstone_rock_climbing_training_day_state,
    sandstone_rock_climbing_training_day_total, desert_stargazing_kit_missing, desert_stargazing_kit_percent,
    shallow_freediving_kit_missing, shallow_freediving_kit_percent_calc,
    old_sea_maps_museum_facade_width_dp, olive_wood_carving_lessons_left, olive_wood_carving_lessons_price,
    outdoor_pickleball_court_share, outdoor_pickleball_court_total, saturn_icy_moons_names_diff,
    saturn_icy_moons_names_direction, saturn_icy_moons_names_percent)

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
    assert harvest_wheat_straw_basket_weaving_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert harvest_wheat_straw_basket_weaving_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert harvest_wheat_straw_basket_weaving_share(6, 24) == 25
    assert harvest_wheat_straw_basket_weaving_share(30, 24) == 100
    assert harvest_wheat_straw_basket_weaving_label(10, 24) == "مهيمن"
    assert harvest_wheat_straw_basket_weaving_label(7, 24) == "كبير"
    assert harvest_wheat_straw_basket_weaving_label(4, 24) == "متوسط"
    assert harvest_wheat_straw_basket_weaving_label(2, 24) == "صغير"
    assert saturn_icy_moons_names_diff(60, 72) == 12
    assert saturn_icy_moons_names_percent(60, 72) == 20
    assert saturn_icy_moons_names_percent(0, 10) == 100
    assert saturn_icy_moons_names_percent(0, 0) == 0
    assert saturn_icy_moons_names_direction(60, 72) == "فوق الهدف"
    assert saturn_icy_moons_names_direction(40, 34) == "تحت الهدف"
    assert saturn_icy_moons_names_direction(25, 25) == "مطابق"
    assert mountain_olive_nursery_soil_moisture_gain(54, 90) == 36
    assert mountain_olive_nursery_soil_moisture_level(92) == "ممتاز"
    assert mountain_olive_nursery_soil_moisture_level(80) == "جيد"
    assert mountain_olive_nursery_soil_moisture_level(60) == "متوسط"
    assert mountain_olive_nursery_soil_moisture_level(30) == "ضعيف"
    assert mountain_olive_nursery_soil_moisture_average([["أ", 40], ["ب", 80]]) == 60
    assert sandstone_rock_climbing_training_day_total(7, 1) == 8
    assert climbing_drill_share(7, 1) == 87.5
    assert climbing_drill_share(0, 0) == 0
    assert sandstone_rock_climbing_training_day_state(8.5, 1) == "طويل"
    assert sandstone_rock_climbing_training_day_state(7, 1) == "متوازن"
    assert sandstone_rock_climbing_training_day_state(6, 0.5) == "قصير"
    assert sandstone_rock_climbing_training_day_state(5, 0.5) == "قصير جداً"
    assert old_sea_maps_museum_facade_width_dp("مريحة") == 360
    assert old_sea_maps_museum_facade_width_dp("عملاقة") == -1
    assert colorful_balloon_festival_card_radius_dp("مستديرة") == 24
    assert mobile_children_library_list_padding_dp("طويلة") == 24
    assert small_sailboat_control_panel_icon_size_dp("كبير") == 28
    assert normalize_old_coal_mine_guide("123abc") == "ABC123"
    assert normalize_old_coal_mine_guide("xyz-٩٨٧") == "XYZ987"
    assert normalize_old_coal_mine_guide("ABC12") == ""
    assert normalize_old_coal_mine_guide("AB1234") == ""
    assert is_valid_old_coal_mine_guide("ABC123")
    assert old_coal_mine_guide_number("XYZ987") == 987
    assert old_coal_mine_guide_number("غلط") == -1
    assert tall_date_harvest_ladder_length_label(90) == "قصير"
    assert tall_date_harvest_ladder_length_label(120) == "متوازن"
    assert tall_date_harvest_ladder_length_label(150) == "طويل"
    assert tall_date_harvest_ladder_length_label(190) == "طويل جداً"
    assert tall_date_harvest_ladder_length_label(70) == "غير محسوبة"
    assert tall_date_harvest_ladder_length_label(220) == "غير محسوبة"
    assert tall_date_harvest_ladder_length_left(100) == 40
    assert tall_date_harvest_ladder_length_left(150) == -10
    assert olive_wood_carving_lessons_left(16, 5) == 11
    assert olive_wood_carving_lessons_price(1600, 16) == 100
    assert shallow_freediving_kit_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert shallow_freediving_kit_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert traditional_shadow_puppet_total(4, 90, 2) == 720
    assert traditional_shadow_puppet_share(4, 90, 2) == 360
    assert rare_illustrated_books_left(
        [{"رفوف": 6, "مرتبة": 4},
         {"رفوف": 4, "مرتبة": 2}]) == 4
    assert rare_illustrated_books_percent(
        [{"رفوف": 6, "مرتبة": 3},
         {"رفوف": 4, "مرتبة": 4}]) == 70
    assert seasonal_citrus_tree_grafting_left(24, 7) == 17
    assert seasonal_citrus_tree_grafting_price(1200, 24) == 50
    assert old_market_spice_jars_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert old_market_spice_jars_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert natural_honey_candle_making_left(12, 4) == 8
    assert natural_honey_candle_making_price(1800, 12) == 150
    assert africa_great_rivers_names_memorization_left(
        [{"أسماء": 32, "حفظت": 21},
         {"أسماء": 24, "حفظت": 9}]) == 26
    assert africa_great_rivers_names_memorization_percent(
        [{"أسماء": 32, "حفظت": 16},
         {"أسماء": 24, "حفظت": 24}]) == 71.4
    assert coral_islands_ferry_trip_total(14, 260) == 3640
    assert coral_islands_ferry_trip_balance(14, 260, 1200) == 2440
    assert colorful_volcanic_rock_samples_left(
        [{"عينات": 48, "مرتبة": 36},
         {"عينات": 22, "مرتبة": 15}]) == 19
    assert colorful_volcanic_rock_samples_percent(
        [{"عينات": 48, "مرتبة": 24},
         {"عينات": 22, "مرتبة": 22}]) == 65.7
    assert outdoor_pickleball_court_total(10, 380, 10, 150) == 5300
    assert outdoor_pickleball_court_share(10, 380, 10, 150) == 530
    assert desert_stargazing_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert desert_stargazing_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert craft_product_photography_studio_total(2, 240, 1) == 480
    assert craft_product_photography_studio_share(2, 240, 2) == 480
    assert traditional_wooden_boat_sails_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert traditional_wooden_boat_sails_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_DO_COMPONENTS) == 24
    assert len(set(ANDROID_DO_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_cz_android import ANDROID_CZ_COMPONENTS
    from sahl_lang.wave_df_android import ANDROID_DF_COMPONENTS
    from sahl_lang.wave_dj_android import ANDROID_DJ_COMPONENTS
    assert not set(ANDROID_DO_COMPONENTS) & set(ANDROID_CZ_COMPONENTS)
    assert not set(ANDROID_DO_COMPONENTS) & set(ANDROID_DF_COMPONENTS)
    assert not set(ANDROID_DO_COMPONENTS) & set(ANDROID_DJ_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات DO", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_قش_قمح_لنسج_سلال_حصاد(مصروفات)["اسم"]
اطبع قيمة_ميزانية_قش_قمح_لنسج_سلال_حصاد(مصروفات)[1]["تراكمي"]
حدث_ميزانية_قش_قمح_لنسج_سلال_حصاد(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_قش_قمح_لنسج_سلال_حصاد(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_حفظ_أسماء_أقمار_زحل_الجليدية([["أقمار_زحل_الجليدية", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_قمر_زحل(صفحات)["اسم"]
اطبع قيمة_هدف_أقمار_زحل_الجليدية(صفحات)[1]["اتجاه"]
متغير رطوبة = رسم_مؤشر_رطوبة_تربة_مشتل_زيتون_جبلي([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_رطوبة_تربة_مشتل_زيتون(رطوبة)["مستوى"]
اطبع قيمة_رطوبة_تربة_مشتل_زيتون(رطوبة)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_تمرين_تسلق_صخور_رملية_رياضي([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_تسلق_صخور_رملية_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_واجهة_متحف_خرائط_بحرية_قديمة("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_متحف_خرائط_بحرية(عرض_بطاقة, "مريحة")
اطبع عرض_متحف_خرائط_بحرية_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_بطاقة_مهرجان_بالونات_ملونة("استدارة")
اطبع قيمة_استدارة_بطاقة_مهرجان_بالونات(استدارة)
متغير حشوة = منتقي_حشوة_قائمة_مكتبة_أطفال_متنقلة("حشوة", "مريحة")
اطبع حشوة_قائمة_مكتبة_أطفال_متنقلة_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير("أيقونة", "كبير")
عين_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير(أيقونة, 0)
اطبع حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير_منتقي(أيقونة)
متغير نادي = حقل_رمز_مرشد_مناجم_فحم_قديمة("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_مرشد_مناجم_فحم_قديمة(نادي)
عين_رمز_مرشد_مناجم_فحم_قديمة(نادي, "987xyz")
اطبع هل_رمز_مرشد_مناجم_فحم_قديمة_صحيح(نادي)
متغير مكتب = حقل_طول_سلم_حصاد_تمر_عالي("مكتب", 120)
اطبع قيمة_طول_سلم_حصاد_تمر(مكتب)["وصف"]
عين_طول_سلم_حصاد_تمر(مكتب, 150)
اطبع وصف_طول_سلم_حصاد_تمر_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "أقمار_زحل_الجليدية", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "طويل"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود DO", _interp)


def _interp_cards_boards():
    out = run("""
متغير نحت_زيتون = بطاقة_حصص_تعليم_نحت_خشب_زيتون("نحت خشب زيتون", 16, 5, 1600)
احضر_حصة_نحت_زيتون(نحت_زيتون)
اطبع باقي_نحت_زيتون_بطاقة(نحت_زيتون)
متغير حقيبة = لوحة_تجهيز_عدة_غوص_حر_ضحل([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_غوص_حر_ضحل(حقيبة, "ماء", 1)
اطبع ناقص_عدة_غوص_حر_لوحة(حقيبة)
متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_عرض_دمى_ظل_تقليدية("قاعة عرض دمى ظل تقليدية", 4, 90, 2)
اطبع بدل_جاهزية_قاعة_دمى_ظل(إلقاء_مسرحي)
اطبع إجمالي_قاعة_دمى_ظل_بطاقة(إلقاء_مسرحي)
متغير رفوف = لوحة_تنظيم_رفوف_كتب_مصورة_نادرة([{"اسم": "إبر", "رفوف": 6, "مرتبة": 4}])
رتب_رف_كتب_مصورة_نادرة(رفوف, "إبر", 1)
اطبع باقي_رفوف_كتب_مصورة_نادرة_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_تطعيم_أشجار_حمضيات_موسمي("تطعيم أشجار حمضيات موسمي", 24, 7, 1200)
احضر_ورشة_تطعيم_حمضيات(نسيج)
اطبع باقي_ورش_تطعيم_حمضيات_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_عبوات_بهارات_سوق_قديم([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_عبوة_بهارات_سوق(ألوان, "أخضر", 1)
اطبع ناقص_عبوات_بهارات_سوق_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_صناعة_شموع_عسل_طبيعي("زجاج", 12, 4, 1800)
احضر_ورشة_شموع_عسل(زجاج)
اطبع باقي_ورش_صناعة_شموع_عسل_طبيعي_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أسماء_أنهار_أفريقيا_الكبرى([{"اسم": "مثل النيل", "أسماء": 16, "حفظت": 11}])
تقدم_اسم_نهر_أفريقي(حفظ, "مثل النيل", 2)
اطبع باقي_أسماء_أنهار_أفريقيا_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_عبارة_جزر_مرجانية("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_عبارة_جزر(قاعة)
اطبع باقي_عبارة_جزر_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_عينات_صخور_بركانية_ملونة([{"اسم": "مدن", "عينات": 36, "مرتبة": 27}])
رتب_عينة_صخر_بركاني(بطاقات, "مدن", 3)
اطبع باقي_عينات_صخور_بركانية_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_ملعب_بيكل_بول_خارجي("مركب", 10, 380, 10, 150)
اطبع إجمالي_ملعب_بيكل_بول_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_مراقبة_نجوم_صحراوية([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_مراقبة_نجوم(عدة, "أقلام", 1)
اطبع ناقص_عدة_مراقبة_نجوم_صحراوية_لوحة(عدة)
متغير تصوير_منتجات_حرفية = بطاقة_حجز_استوديو_تصوير_منتجات_حرفية("تصوير منتجات حرفية", 2, 240, 1)
اطبع بدل_تأكيد_استوديو_تصوير_منتجات_حرفية(تصوير_منتجات_حرفية)
اطبع إجمالي_تصوير_منتجات_حرفية_بطاقة(تصوير_منتجات_حرفية)
متغير أشرعة_قوارب = لوحة_فحص_أشرعة_قوارب_خشبية_تقليدية([{"اسم": "شراع_قارب", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_أشرعة_قوارب_لوحة(أشرعة_قوارب)
بدل_تم_فحص_شراع_قارب(أشرعة_قوارب, "شراع_قارب")
اطبع متأخرات_فحص_أشرعة_قوارب_لوحة(أشرعة_قوارب)
اطبع طول(مكونات_أندرويد_دي_أو())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات DO وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_حفظ_أسماء_أقمار_زحل_الجليدية([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_رطوبة_تربة_مشتل_زيتون_جبلي([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_تمرين_تسلق_صخور_رملية_رياضي([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_واجهة_متحف_خرائط_بحرية_قديمة("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_مرشد_مناجم_فحم_قديمة("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_سلم_حصاد_تمر_عالي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_قاعة_عرض_دمى_ظل_تقليدية("قاعة عرض دمى ظل تقليدية", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_استوديو_تصوير_منتجات_حرفية("تصوير منتجات حرفية", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_عبارة_جزر_مرجانية("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_ملعب_بيكل_بول_خارجي("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_عدة_غوص_حر_ضحل([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_قش_قمح_لنسج_سلال_حصاد(5)', "محتاجة مكون")
check("أخطاء: بيانات DO غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_رطوبة_تربة_مشتل_زيتون_جبلي([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_مرشد_مناجم_فحم_قديمة("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_عبارة_جزر_مرجانية("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات DO الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = harvest_wheat_straw_basket_weaving_cost_chart([["metro", 8], ["taxi", 6]])
اطبع harvest_wheat_straw_basket_weaving_biggest(day)["اسم"]
متغير playing = sandstone_rock_climbing_training_chart([["sat", 7, 1]])
اطبع sandstone_rock_climbing_training_peak_day(playing)["مجموع"]
اطبع normalize_old_coal_mine_guide_code("123abc")
اطبع tall_date_harvest_ladder_length_label(150)
اطبع old_sea_maps_museum_facade_width_dp("مريحة")
متغير bag = shallow_freediving_kit_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع shallow_freediving_kit_missing_of(bag)
اطبع طول(android_do_components())
""")
    for needle in ("metro", "8", "ABC123", "طويل", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء DO المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات DO" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_حفظ_أسماء_أقمار_زحل_الجليدية([["أقمار_زحل_الجليدية", 60, 72]])
        متغير رطوبة = رسم_مؤشر_رطوبة_تربة_مشتل_زيتون_جبلي([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_تمرين_تسلق_صخور_رملية_رياضي([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_واجهة_متحف_خرائط_بحرية_قديمة("عرض")
        متغير استدارة = منتقي_استدارة_بطاقة_مهرجان_بالونات_ملونة("استدارة")
        متغير حشوة = منتقي_حشوة_قائمة_مكتبة_أطفال_متنقلة("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير("أيقونة")
        متغير نادي = حقل_رمز_مرشد_مناجم_فحم_قديمة("نادي", "ABC123")
        متغير مكتب = حقل_طول_سلم_حصاد_تمر_عالي("مكتب", 120)
        متغير نحت_زيتون = بطاقة_حصص_تعليم_نحت_خشب_زيتون("نحت خشب زيتون", 16, 5)
        متغير حقيبة = لوحة_تجهيز_عدة_غوص_حر_ضحل(["ماء"])
        متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_عرض_دمى_ظل_تقليدية("قاعة عرض دمى ظل تقليدية", 4, 90)
        متغير رفوف = لوحة_تنظيم_رفوف_كتب_مصورة_نادرة(["إبر"])
        متغير نسيج = بطاقة_ورش_تطعيم_أشجار_حمضيات_موسمي("تطعيم أشجار حمضيات موسمي", 24, 7)
        متغير ألوان = لوحة_جرد_عبوات_بهارات_سوق_قديم(["أخضر"])
        متغير زجاج = بطاقة_ورش_صناعة_شموع_عسل_طبيعي("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أسماء_أنهار_أفريقيا_الكبرى(["مثل النيل"])
        متغير قاعة = بطاقة_رحلة_عبارة_جزر_مرجانية("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_عينات_صخور_بركانية_ملونة(["مدن"])
        متغير مركب = بطاقة_حجز_ملعب_بيكل_بول_خارجي("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_مراقبة_نجوم_صحراوية(["أقلام"])
        متغير تصوير_منتجات_حرفية = بطاقة_حجز_استوديو_تصوير_منتجات_حرفية("تصوير منتجات حرفية", 2, 240)
        متغير أشرعة_قوارب = لوحة_فحص_أشرعة_قوارب_خشبية_تقليدية(["شراع_قارب"])
        اطبع(قيمة_تسلق_صخور_رملية_يوم(قراءة))
        اطبع(نظف_رمز_مرشد_مناجم_فحم_قديمة("ABC123"))
        اطبع(طول(مكونات_أندرويد_دي_أو()))
    }
}
""")
    for needle in ("SahlWaveDO.harvestWheatStrawBasketWeavingCostChart(",
                   "SahlWaveDO.saturnIcyMoonsNamesGoalChart(",
                   "SahlWaveDO.mountainOliveNurserySoilMoistureChart(",
                   "SahlWaveDO.sandstoneRockClimbingTrainingChart(",
                   "SahlWaveDO.oldSeaMapsMuseumFacadeWidthPicker(",
                   "SahlWaveDO.colorfulBalloonFestivalCardRadiusPicker(",
                   "SahlWaveDO.mobileChildrenLibraryListPaddingPicker(",
                   "SahlWaveDO.smallSailboatControlPanelIconSizePicker(",
                   "SahlWaveDO.oldCoalMineGuideCodeInput(",
                   "SahlWaveDO.tallDateHarvestLadderLengthInput(",
                   "SahlWaveDO.oliveWoodCarvingLessonsCard(",
                   "SahlWaveDO.shallowFreedivingKitBoard(",
                   "SahlWaveDO.traditionalShadowPuppetHallCard(",
                   "SahlWaveDO.rareIllustratedBooksShelvesBoard(",
                   "SahlWaveDO.seasonalCitrusTreeGraftingCard(",
                   "SahlWaveDO.oldMarketSpiceJarsBoard(",
                   "SahlWaveDO.naturalHoneyCandleMakingWorkshopCard(",
                   "SahlWaveDO.africaGreatRiversNamesMemorizationBoard(",
                   "SahlWaveDO.coralIslandsFerryTripCard(",
                   "SahlWaveDO.colorfulVolcanicRockSamplesBoard(",
                   "SahlWaveDO.outdoorPickleballCourtCard(",
                   "SahlWaveDO.desertStargazingKitBoard(",
                   "SahlWaveDO.craftProductPhotographyStudioCard(",
                   "SahlWaveDO.traditionalWoodenBoatSailsCheckBoard(",
                   "SahlWaveDO.sandstoneRockClimbingTrainingValue(",
                   "SahlWaveDO.normalizeOldCoalMineGuideCode(",
                   "import com.sahl.runtime.SahlWaveDO;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة DO", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-do-studio")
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
    for comp in ANDROID_DO_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال DO: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_دي_أو() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_قش_قمح_لنسج_سلال_حصاد([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_قش_قمح_لنسج_سلال_حصاد(6, 24)))
    ضيف(أجزاء, وصف_بند_قش_قمح_لنسج_سلال_حصاد(7, 24))
    ضيف(أجزاء, نص(فرق_أقمار_زحل_الجليدية(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_قمر_زحل(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_قمر_زحل(40, 34))
    ضيف(أجزاء, نص(تغير_رطوبة_تربة_مشتل_زيتون(54, 90)))
    ضيف(أجزاء, مستوى_رطوبة_تربة_مشتل_زيتون(92))
    ضيف(أجزاء, نص(متوسط_رطوبة_تربة_مشتل_زيتون([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_تسلق_صخور_رملية_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_تمرين_تسلق_صخور(7, 1)))
    ضيف(أجزاء, حالة_تسلق_صخور_رملية_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_متحف_خرائط_بحرية_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_مهرجان_بالونات_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_قائمة_مكتبة_أطفال_متنقلة_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_مرشد_مناجم_فحم_قديمة("123abc"))
    ضيف(أجزاء, نص(هل_رمز_مرشد_مناجم_فحم_قديمة_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_مرشد_مناجم_فحم_قديمة("XYZ987")))
    ضيف(أجزاء, وصف_طول_سلم_حصاد_تمر_عالي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_سلم_حصاد_تمر(150)))
    ضيف(أجزاء, نص(حصص_تعليم_نحت_خشب_زيتون_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_نحت_زيتون(1600, 16)))
    ضيف(أجزاء, نص(أغراض_غوص_حر_ضحل_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_عدة_غوص_حر_ضحل([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_قاعة_عرض_دمى_ظل_تقليدية(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_دمى_ظل(4, 90, 2)))
    ضيف(أجزاء, نص(رفوف_كتب_مصورة_نادرة_باقية([{"رفوف": 6, "مرتبة": 4}, {"رفوف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_رفوف_كتب_مصورة_نادرة([{"رفوف": 6, "مرتبة": 3}, {"رفوف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_تطعيم_حمضيات_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_تطعيم_حمضيات(1200, 24)))
    ضيف(أجزاء, نص(عبوات_بهارات_سوق_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_عبوات_بهارات_سوق([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_صناعة_شموع_عسل_طبيعي_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_شموع_عسل(1800, 12)))
    ضيف(أجزاء, نص(أسماء_أنهار_أفريقيا_باقية([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أسماء_أنهار_أفريقيا_الكبرى([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_عبارة_جزر_سياحي(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_عبارة_جزر(14, 260, 1200)))
    ضيف(أجزاء, نص(عينات_صخور_بركانية_باقية([{"عينات": 48, "مرتبة": 36}, {"عينات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_عينات_صخور_بركانية_ملونة([{"عينات": 48, "مرتبة": 24}, {"عينات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_ملعب_بيكل_بول_جلسات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_لاعب_بيكل_بول(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_مراقبة_نجوم_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_مراقبة_نجوم([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_تصوير_منتجات_حرفية(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_استوديو_تصوير_منتجات_حرفية(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_أشرعة_قوارب_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_شراع_قارب([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_دي_أو())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§طويل§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_دي_أو()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_دي_أو",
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
        print("  ✓ تطابق Java فعلي: دوال DO النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
