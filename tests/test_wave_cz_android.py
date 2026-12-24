#!/usr/bin/env python3
# اختبارات موجة CZ (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف حفظ مقامات موسيقية أندلسية محفوظة ومؤشر صفاء مياه برك زنابق مائية
# وساعات تدريب سباحة متزامنة، منتقيات عرض درج أرشيف صور فوتوغرافية قديمة
# واستدارة وحشوة صف جدول تدريب قفز مظلي حر وحجم أيقونة شريط مزج أصوات طبيعة، حقلا رمز
# فني صيانة توربينات رياح بحرية شكلي وطول مجداف قارب تجديف نهري يدوي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس صفاء فعلي ولا تتبع تدريب،
# ورمز فني صيانة توربينات الرياح البحرية تنسيق شكلي، وطول المجداف يدوي.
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
from sahl_lang.wave_cz_android import (
    ANDROID_CZ_COMPONENTS, home_air_purifier_check_next, home_air_purifier_check_overdue,
    colored_embroidery_beads_left, colored_embroidery_beads_percent, classical_ballet_training_share, classical_ballet_training_total,
    antique_bookbinding_tools_budget_share, antique_bookbinding_tools_budget_label,
    antique_bookbinding_tools_budget_total, water_lily_pond_clarity_average,
    water_lily_pond_clarity_gain, water_lily_pond_clarity_level,
    calligraphers_ink_bottles_missing, calligraphers_ink_bottles_percent,
    river_rowing_oar_length_label, river_rowing_oar_length_left,
    calligraphy_festival_invitation_radius_dp, is_valid_offshore_wind_turbine_technician, rural_pottery_left,
    rural_pottery_price, offshore_wind_turbine_technician_number, nature_sound_mixer_toolbar_icon_size_dp,
    vintage_illustrated_postcards_left, vintage_illustrated_postcards_percent, glass_tourist_submarine_trip_balance,
    glass_tourist_submarine_trip_total, world_lakes_names_memorization_left,
    world_lakes_names_memorization_percent, normalize_offshore_wind_turbine_technician, restaurant_food_photography_studio_share,
    restaurant_food_photography_studio_total, specialty_coffee_roasting_left, specialty_coffee_roasting_price,
    skydiving_training_schedule_row_padding_dp, water_training_share, synchronized_swimming_training_day_state,
    synchronized_swimming_training_day_total, salt_cave_exploration_kit_missing, salt_cave_exploration_kit_percent,
    shipwreck_diving_kit_missing, shipwreck_diving_kit_percent_calc,
    vintage_photo_archive_drawer_width_dp, oriental_violin_lessons_left, oriental_violin_lessons_price,
    indoor_badminton_hall_share, indoor_badminton_hall_total, andalusian_maqam_diff,
    andalusian_maqam_direction, andalusian_maqam_percent)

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
    assert antique_bookbinding_tools_budget_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert antique_bookbinding_tools_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert antique_bookbinding_tools_budget_share(6, 24) == 25
    assert antique_bookbinding_tools_budget_share(30, 24) == 100
    assert antique_bookbinding_tools_budget_label(10, 24) == "مهيمن"
    assert antique_bookbinding_tools_budget_label(7, 24) == "كبير"
    assert antique_bookbinding_tools_budget_label(4, 24) == "متوسط"
    assert antique_bookbinding_tools_budget_label(2, 24) == "صغير"
    assert andalusian_maqam_diff(60, 72) == 12
    assert andalusian_maqam_percent(60, 72) == 20
    assert andalusian_maqam_percent(0, 10) == 100
    assert andalusian_maqam_percent(0, 0) == 0
    assert andalusian_maqam_direction(60, 72) == "فوق الهدف"
    assert andalusian_maqam_direction(40, 34) == "تحت الهدف"
    assert andalusian_maqam_direction(25, 25) == "مطابق"
    assert water_lily_pond_clarity_gain(54, 90) == 36
    assert water_lily_pond_clarity_level(92) == "ممتاز"
    assert water_lily_pond_clarity_level(80) == "جيد"
    assert water_lily_pond_clarity_level(60) == "متوسط"
    assert water_lily_pond_clarity_level(30) == "ضعيف"
    assert water_lily_pond_clarity_average([["أ", 40], ["ب", 80]]) == 60
    assert synchronized_swimming_training_day_total(7, 1) == 8
    assert water_training_share(7, 1) == 87.5
    assert water_training_share(0, 0) == 0
    assert synchronized_swimming_training_day_state(8.5, 1) == "طويل"
    assert synchronized_swimming_training_day_state(7, 1) == "متوازن"
    assert synchronized_swimming_training_day_state(6, 0.5) == "قصير"
    assert synchronized_swimming_training_day_state(5, 0.5) == "قصير جداً"
    assert vintage_photo_archive_drawer_width_dp("مريحة") == 360
    assert vintage_photo_archive_drawer_width_dp("عملاقة") == -1
    assert calligraphy_festival_invitation_radius_dp("مستديرة") == 24
    assert skydiving_training_schedule_row_padding_dp("واسعة") == 24
    assert nature_sound_mixer_toolbar_icon_size_dp("كبير") == 28
    assert normalize_offshore_wind_turbine_technician("123abc") == "ABC123"
    assert normalize_offshore_wind_turbine_technician("xyz-٩٨٧") == "XYZ987"
    assert normalize_offshore_wind_turbine_technician("ABC12") == ""
    assert normalize_offshore_wind_turbine_technician("AB1234") == ""
    assert is_valid_offshore_wind_turbine_technician("ABC123")
    assert offshore_wind_turbine_technician_number("XYZ987") == 987
    assert offshore_wind_turbine_technician_number("غلط") == -1
    assert river_rowing_oar_length_label(90) == "ضيق"
    assert river_rowing_oar_length_label(120) == "متوازن"
    assert river_rowing_oar_length_label(150) == "واسع"
    assert river_rowing_oar_length_label(190) == "واسع جداً"
    assert river_rowing_oar_length_label(70) == "غير محسوبة"
    assert river_rowing_oar_length_label(220) == "غير محسوبة"
    assert river_rowing_oar_length_left(100) == 40
    assert river_rowing_oar_length_left(150) == -10
    assert oriental_violin_lessons_left(16, 5) == 11
    assert oriental_violin_lessons_price(1600, 16) == 100
    assert shipwreck_diving_kit_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert shipwreck_diving_kit_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert classical_ballet_training_total(4, 90, 2) == 720
    assert classical_ballet_training_share(4, 90, 2) == 360
    assert colored_embroidery_beads_left(
        [{"أدراج": 6, "مرتبة": 4},
         {"أدراج": 4, "مرتبة": 2}]) == 4
    assert colored_embroidery_beads_percent(
        [{"أدراج": 6, "مرتبة": 3},
         {"أدراج": 4, "مرتبة": 4}]) == 70
    assert rural_pottery_left(24, 7) == 17
    assert rural_pottery_price(1200, 24) == 50
    assert calligraphers_ink_bottles_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert calligraphers_ink_bottles_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert specialty_coffee_roasting_left(12, 4) == 8
    assert specialty_coffee_roasting_price(1800, 12) == 150
    assert world_lakes_names_memorization_left(
        [{"أسماء": 32, "حفظت": 21},
         {"أسماء": 24, "حفظت": 9}]) == 26
    assert world_lakes_names_memorization_percent(
        [{"أسماء": 32, "حفظت": 16},
         {"أسماء": 24, "حفظت": 24}]) == 71.4
    assert glass_tourist_submarine_trip_total(14, 260) == 3640
    assert glass_tourist_submarine_trip_balance(14, 260, 1200) == 2440
    assert vintage_illustrated_postcards_left(
        [{"بطاقات": 48, "مرتبة": 36},
         {"بطاقات": 22, "مرتبة": 15}]) == 19
    assert vintage_illustrated_postcards_percent(
        [{"بطاقات": 48, "مرتبة": 24},
         {"بطاقات": 22, "مرتبة": 22}]) == 65.7
    assert indoor_badminton_hall_total(10, 380, 10, 150) == 5300
    assert indoor_badminton_hall_share(10, 380, 10, 150) == 530
    assert salt_cave_exploration_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert salt_cave_exploration_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert restaurant_food_photography_studio_total(2, 240, 1) == 480
    assert restaurant_food_photography_studio_share(2, 240, 2) == 480
    assert home_air_purifier_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert home_air_purifier_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_CZ_COMPONENTS) == 24
    assert len(set(ANDROID_CZ_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_bk_android import ANDROID_BK_COMPONENTS
    from sahl_lang.wave_bn_android import ANDROID_BN_COMPONENTS
    assert not set(ANDROID_CZ_COMPONENTS) & set(ANDROID_BK_COMPONENTS)
    assert not set(ANDROID_CZ_COMPONENTS) & set(ANDROID_BN_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات CZ", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_أدوات_تجليد_كتب_أثرية([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_أدوات_تجليد_كتب_أثرية(مصروفات)["اسم"]
اطبع قيمة_ميزانية_أدوات_تجليد_كتب_أثرية(مصروفات)[1]["تراكمي"]
حدث_ميزانية_أدوات_تجليد_كتب_أثرية(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_أدوات_تجليد_كتب_أثرية(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_حفظ_مقامات_موسيقية_أندلسية([["مقامات_أندلسية", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_أندلسي(صفحات)["اسم"]
اطبع قيمة_هدف_مقامات_أندلسية(صفحات)[1]["اتجاه"]
متغير صفاء = رسم_مؤشر_صفاء_مياه_برك_زنابق_مائية([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_صفاء_مياه_برك_زنابق(صفاء)["مستوى"]
اطبع قيمة_صفاء_مياه_برك_زنابق(صفاء)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_تدريب_سباحة_متزامنة_إيقاعية([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_سباحة_متزامنة_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_درج_أرشيف_صور_فوتوغرافية_قديمة("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_أرشيف_صور_قديمة(عرض_بطاقة, "مريحة")
اطبع عرض_أرشيف_صور_قديمة_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_بطاقة_دعوة_مهرجان_خط_عربي("استدارة")
اطبع قيمة_استدارة_بطاقة_دعوة_مهرجان_خط(استدارة)
متغير حشوة = منتقي_حشوة_صف_جدول_تدريب_قفز_مظلي_حر("حشوة", "مريحة")
اطبع حشوة_صف_جدول_تدريب_قفز_مظلي_حر_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_شريط_مزج_أصوات_طبيعة("أيقونة", "كبير")
عين_حجم_أيقونة_شريط_مزج_أصوات_طبيعة(أيقونة, 0)
اطبع حجم_أيقونة_شريط_مزج_أصوات_طبيعة_منتقي(أيقونة)
متغير نادي = حقل_رمز_فني_صيانة_توربينات_رياح_بحرية("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_فني_صيانة_توربينات_رياح_بحرية(نادي)
عين_رمز_فني_صيانة_توربينات_رياح_بحرية(نادي, "987xyz")
اطبع هل_رمز_فني_صيانة_توربينات_رياح_بحرية_صحيح(نادي)
متغير مكتب = حقل_طول_مجداف_قارب_تجديف_نهري_يدوي("مكتب", 120)
اطبع قيمة_طول_مجداف_قارب_تجديف_نهري(مكتب)["وصف"]
عين_طول_مجداف_قارب_تجديف_نهري(مكتب, 150)
اطبع وصف_طول_مجداف_قارب_تجديف_نهري_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "مقامات_أندلسية", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "واسع"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود CZ", _interp)


def _interp_cards_boards():
    out = run("""
متغير كمان_شرقي = بطاقة_حصص_تعليم_كمان_شرقي("كمان شرقي", 16, 5, 1600)
احضر_حصة_كمان_شرقي(كمان_شرقي)
اطبع باقي_كمان_شرقي_بطاقة(كمان_شرقي)
متغير حقيبة = لوحة_تجهيز_عدة_غوص_استكشاف_حطام_سفن([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_غوص_حطام(حقيبة, "ماء", 1)
اطبع ناقص_عدة_غوص_حطام_سفن_لوحة(حقيبة)
متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_تدريب_باليه_كلاسيكي("قاعة تدريب باليه كلاسيكي", 4, 90, 2)
اطبع بدل_جاهزية_قاعة_باليه(إلقاء_مسرحي)
اطبع إجمالي_قاعة_باليه_بطاقة(إلقاء_مسرحي)
متغير رفوف = لوحة_تنظيم_أدراج_خرز_تطريز_ملون([{"اسم": "إبر", "أدراج": 6, "مرتبة": 4}])
رتب_درج_خرز_ملون(رفوف, "إبر", 1)
اطبع باقي_أدراج_خرز_ملون_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_صناعة_فخار_ريفي("صناعة فخار ريفي", 24, 7, 1200)
احضر_ورشة_فخار_ريفي(نسيج)
اطبع باقي_ورش_فخار_ريفي_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_عبوات_حبر_خطاطين_تقليدي([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_عبوة_حبر_خطاطين(ألوان, "أخضر", 1)
اطبع ناقص_عبوات_حبر_خطاطين_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_تحميص_بن_مختص("زجاج", 12, 4, 1800)
احضر_ورشة_تحميص_بن(زجاج)
اطبع باقي_ورش_تحميص_بن_مختص_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أسماء_بحيرات_العالم([{"اسم": "مثل النيل", "أسماء": 16, "حفظت": 11}])
تقدم_اسم_بحيرة(حفظ, "مثل النيل", 2)
اطبع باقي_أسماء_بحيرات_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_غواصة_سياحية_زجاجية("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_غواصة_سياحية(قاعة)
اطبع باقي_غواصة_سياحية_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_بطاقات_بريدية_مصورة_قديمة([{"اسم": "مدن", "بطاقات": 36, "مرتبة": 27}])
رتب_بطاقة_بريدية_مصورة(بطاقات, "مدن", 3)
اطبع باقي_بطاقات_بريدية_مصورة_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_صالة_تنس_ريشة_داخلية("مركب", 10, 380, 10, 150)
اطبع إجمالي_صالة_تنس_ريشة_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_استكشاف_كهوف_ملحية([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_استكشاف_كهوف(عدة, "أقلام", 1)
اطبع ناقص_عدة_استكشاف_كهوف_ملحية_لوحة(عدة)
متغير تصوير_أطعمة = بطاقة_حجز_استوديو_تصوير_أطعمة_مطاعم("تصوير أطعمة مطاعم", 2, 240, 1)
اطبع بدل_تأكيد_استوديو_تصوير_أطعمة(تصوير_أطعمة)
اطبع إجمالي_تصوير_أطعمة_بطاقة(تصوير_أطعمة)
متغير أجهزة_تنقية = لوحة_فحص_أجهزة_تنقية_هواء_منزلية([{"اسم": "جهاز_تنقية", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_أجهزة_تنقية_لوحة(أجهزة_تنقية)
بدل_تم_فحص_جهاز_تنقية(أجهزة_تنقية, "جهاز_تنقية")
اطبع متأخرات_فحص_أجهزة_تنقية_لوحة(أجهزة_تنقية)
اطبع طول(مكونات_أندرويد_سي_زد())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات CZ وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_أدوات_تجليد_كتب_أثرية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_أدوات_تجليد_كتب_أثرية([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_أدوات_تجليد_كتب_أثرية([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_حفظ_مقامات_موسيقية_أندلسية([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_صفاء_مياه_برك_زنابق_مائية([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_تدريب_سباحة_متزامنة_إيقاعية([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_درج_أرشيف_صور_فوتوغرافية_قديمة("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_فني_صيانة_توربينات_رياح_بحرية("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_مجداف_قارب_تجديف_نهري_يدوي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_قاعة_تدريب_باليه_كلاسيكي("قاعة تدريب باليه كلاسيكي", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_استوديو_تصوير_أطعمة_مطاعم("تصوير أطعمة مطاعم", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_غواصة_سياحية_زجاجية("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_صالة_تنس_ريشة_داخلية("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_عدة_غوص_استكشاف_حطام_سفن([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_أدوات_تجليد_كتب_أثرية(5)', "محتاجة مكون")
check("أخطاء: بيانات CZ غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_صفاء_مياه_برك_زنابق_مائية([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_شريط_مزج_أصوات_طبيعة("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_فني_صيانة_توربينات_رياح_بحرية("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_غواصة_سياحية_زجاجية("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات CZ الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = antique_bookbinding_tools_budget_cost_chart([["metro", 8], ["taxi", 6]])
اطبع antique_bookbinding_tools_budget_biggest(day)["اسم"]
متغير playing = synchronized_swimming_training_chart([["sat", 7, 1]])
اطبع synchronized_swimming_training_peak_day(playing)["مجموع"]
اطبع normalize_offshore_wind_turbine_technician_code("123abc")
اطبع river_rowing_oar_length_label(150)
اطبع vintage_photo_archive_drawer_width_dp("مريحة")
متغير bag = shipwreck_diving_kit_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع shipwreck_diving_kit_missing_of(bag)
اطبع طول(android_cz_components())
""")
    for needle in ("metro", "8", "ABC123", "واسع", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء CZ المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات CZ" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_أدوات_تجليد_كتب_أثرية([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_حفظ_مقامات_موسيقية_أندلسية([["مقامات_أندلسية", 60, 72]])
        متغير صفاء = رسم_مؤشر_صفاء_مياه_برك_زنابق_مائية([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_تدريب_سباحة_متزامنة_إيقاعية([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_درج_أرشيف_صور_فوتوغرافية_قديمة("عرض")
        متغير استدارة = منتقي_استدارة_بطاقة_دعوة_مهرجان_خط_عربي("استدارة")
        متغير حشوة = منتقي_حشوة_صف_جدول_تدريب_قفز_مظلي_حر("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_شريط_مزج_أصوات_طبيعة("أيقونة")
        متغير نادي = حقل_رمز_فني_صيانة_توربينات_رياح_بحرية("نادي", "ABC123")
        متغير مكتب = حقل_طول_مجداف_قارب_تجديف_نهري_يدوي("مكتب", 120)
        متغير كمان_شرقي = بطاقة_حصص_تعليم_كمان_شرقي("كمان شرقي", 16, 5)
        متغير حقيبة = لوحة_تجهيز_عدة_غوص_استكشاف_حطام_سفن(["ماء"])
        متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_تدريب_باليه_كلاسيكي("قاعة تدريب باليه كلاسيكي", 4, 90)
        متغير رفوف = لوحة_تنظيم_أدراج_خرز_تطريز_ملون(["إبر"])
        متغير نسيج = بطاقة_ورش_صناعة_فخار_ريفي("صناعة فخار ريفي", 24, 7)
        متغير ألوان = لوحة_جرد_عبوات_حبر_خطاطين_تقليدي(["أخضر"])
        متغير زجاج = بطاقة_ورش_تحميص_بن_مختص("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أسماء_بحيرات_العالم(["مثل النيل"])
        متغير قاعة = بطاقة_رحلة_غواصة_سياحية_زجاجية("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_بطاقات_بريدية_مصورة_قديمة(["مدن"])
        متغير مركب = بطاقة_حجز_صالة_تنس_ريشة_داخلية("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_استكشاف_كهوف_ملحية(["أقلام"])
        متغير تصوير_أطعمة = بطاقة_حجز_استوديو_تصوير_أطعمة_مطاعم("تصوير أطعمة مطاعم", 2, 240)
        متغير أجهزة_تنقية = لوحة_فحص_أجهزة_تنقية_هواء_منزلية(["جهاز_تنقية"])
        اطبع(قيمة_سباحة_متزامنة_يوم(قراءة))
        اطبع(نظف_رمز_فني_صيانة_توربينات_رياح_بحرية("ABC123"))
        اطبع(طول(مكونات_أندرويد_سي_زد()))
    }
}
""")
    for needle in ("SahlWaveCZ.antiqueBookbindingToolsBudgetCostChart(",
                   "SahlWaveCZ.andalusianMaqamGoalChart(",
                   "SahlWaveCZ.waterLilyPondClarityChart(",
                   "SahlWaveCZ.synchronizedSwimmingTrainingChart(",
                   "SahlWaveCZ.vintagePhotoArchiveDrawerWidthPicker(",
                   "SahlWaveCZ.calligraphyFestivalInvitationRadiusPicker(",
                   "SahlWaveCZ.skydivingTrainingScheduleRowPaddingPicker(",
                   "SahlWaveCZ.natureSoundMixerToolbarIconSizePicker(",
                   "SahlWaveCZ.offshoreWindTurbineTechnicianCodeInput(",
                   "SahlWaveCZ.riverRowingOarLengthInput(",
                   "SahlWaveCZ.orientalViolinLessonsCard(",
                   "SahlWaveCZ.shipwreckDivingKitBoard(",
                   "SahlWaveCZ.classicalBalletTrainingHallCard(",
                   "SahlWaveCZ.coloredEmbroideryBeadDrawersBoard(",
                   "SahlWaveCZ.ruralPotteryCard(",
                   "SahlWaveCZ.calligraphersInkBottlesBoard(",
                   "SahlWaveCZ.specialtyCoffeeRoastingWorkshopCard(",
                   "SahlWaveCZ.worldRiversNamesMemorizationBoard(",
                   "SahlWaveCZ.glassTouristSubmarineTripCard(",
                   "SahlWaveCZ.vintageIllustratedPostcardsBoard(",
                   "SahlWaveCZ.indoorBadmintonHallCard(",
                   "SahlWaveCZ.saltCaveExplorationKitBoard(",
                   "SahlWaveCZ.restaurantFoodPhotographyStudioCard(",
                   "SahlWaveCZ.homeAirPurifierCheckBoard(",
                   "SahlWaveCZ.synchronizedSwimmingTrainingValue(",
                   "SahlWaveCZ.normalizeOffshoreWindTurbineTechnicianCode(",
                   "import com.sahl.runtime.SahlWaveCZ;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة CZ", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-cz-studio")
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
    for comp in ANDROID_CZ_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال CZ: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_سي_زد() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_أدوات_تجليد_كتب_أثرية([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_أدوات_تجليد_كتب_أثرية(6, 24)))
    ضيف(أجزاء, وصف_بند_أدوات_تجليد_كتب_أثرية(7, 24))
    ضيف(أجزاء, نص(فرق_مقامات_أندلسية(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_أندلسي(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_أندلسي(40, 34))
    ضيف(أجزاء, نص(تغير_صفاء_مياه_برك_زنابق(54, 90)))
    ضيف(أجزاء, مستوى_صفاء_مياه_برك_زنابق(92))
    ضيف(أجزاء, نص(متوسط_صفاء_مياه_برك_زنابق([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_سباحة_متزامنة_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_تمرين_مائي(7, 1)))
    ضيف(أجزاء, حالة_سباحة_متزامنة_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_أرشيف_صور_قديمة_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_دعوة_مهرجان_خط_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_صف_جدول_تدريب_قفز_مظلي_حر_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_شريط_مزج_أصوات_طبيعة_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_فني_صيانة_توربينات_رياح_بحرية("123abc"))
    ضيف(أجزاء, نص(هل_رمز_فني_صيانة_توربينات_رياح_بحرية_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_فني_صيانة_توربينات_رياح_بحرية("XYZ987")))
    ضيف(أجزاء, وصف_طول_مجداف_قارب_تجديف_نهري_يدوي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_مجداف_تجديف_نهري(150)))
    ضيف(أجزاء, نص(حصص_تعليم_كمان_شرقي_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_كمان_شرقي(1600, 16)))
    ضيف(أجزاء, نص(أغراض_غوص_حطام_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_عدة_غوص_استكشاف_حطام_سفن([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_قاعة_تدريب_باليه_كلاسيكي(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_باليه(4, 90, 2)))
    ضيف(أجزاء, نص(أدراج_خرز_ملون_باقية([{"أدراج": 6, "مرتبة": 4}, {"أدراج": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أدراج_خرز_ملون([{"أدراج": 6, "مرتبة": 3}, {"أدراج": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_فخار_ريفي_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_فخار_ريفي(1200, 24)))
    ضيف(أجزاء, نص(عبوات_حبر_خطاطين_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_عبوات_حبر_خطاطين([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_تحميص_بن_مختص_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_تحميص_بن(1800, 12)))
    ضيف(أجزاء, نص(أسماء_بحيرات_باقية([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أسماء_بحيرات_العالم([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_غواصة_سياحية_زجاجية(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_غواصة_سياحية(14, 260, 1200)))
    ضيف(أجزاء, نص(بطاقات_بريدية_مصورة_باقية([{"بطاقات": 48, "مرتبة": 36}, {"بطاقات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_بطاقات_بريدية_مصورة_قديمة([{"بطاقات": 48, "مرتبة": 24}, {"بطاقات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_صالة_تنس_ريشة_جلسات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_لاعب_تنس_ريشة(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_استكشاف_كهوف_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_استكشاف_كهوف([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_تصوير_أطعمة(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_استوديو_تصوير_أطعمة_مطاعم(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_أجهزة_تنقية_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_جهاز_تنقية([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_سي_زد())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§واسع§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_سي_زد()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_سي_زد",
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
        print("  ✓ تطابق Java فعلي: دوال CZ النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
