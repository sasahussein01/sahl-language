#!/usr/bin/env python3
# اختبارات موجة DJ (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف حفظ أسماء سديم نصف الكرة الجنوبي محفوظة ومؤشر صفاء مياه ينابيع جبلية باردة
# وساعات تدريب مبارزة تاريخية، منتقيات عرض خزانة معرض مخطوطات فلكية أثرية
# واستدارة وحشوة صف جدول مسرح دمى قفازية وحجم أيقونة شريط تحرير مجلة أطفال مصورة، حقلا رمز
# فني صيانة منارات ساحلية قديمة شكلي وطول مجداف كانو نهري خشبي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس صفاء فعلي ولا تتبع تدريب،
# ورمز فني صيانة المنارات الساحلية القديمة تنسيق شكلي، وطول المجداف يدوي.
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
from sahl_lang.wave_dj_android import (
    ANDROID_DJ_COMPONENTS, oil_lamp_check_next, oil_lamp_check_overdue,
    wax_cylinders_left, wax_cylinders_percent, andalusian_choir_rehearsal_share, andalusian_choir_rehearsal_total,
    natural_textile_dye_budget_share, natural_textile_dye_budget_label,
    natural_textile_dye_budget_total, mountain_spring_water_clarity_average,
    mountain_spring_water_clarity_gain, mountain_spring_water_clarity_level,
    musk_oil_vials_missing, musk_oil_vials_percent,
    river_canoe_paddle_length_label, river_canoe_paddle_length_left,
    blown_glass_workshop_badge_radius_dp, is_valid_coastal_lighthouse_maintenance_technician, laurel_soap_making_left,
    laurel_soap_making_price, coastal_lighthouse_maintenance_technician_number, illustrated_children_magazine_toolbar_icon_size_dp,
    pressed_botanical_cards_left, pressed_botanical_cards_percent, heritage_cog_railway_trip_balance,
    heritage_cog_railway_trip_total, world_waterfalls_names_memorization_left,
    world_waterfalls_names_memorization_percent, normalize_coastal_lighthouse_maintenance_technician, heritage_podcast_studio_share,
    heritage_podcast_studio_total, stone_mosaic_restoration_left, stone_mosaic_restoration_price,
    glove_puppet_theatre_row_padding_dp, fencing_drill_share, historical_fencing_training_day_state,
    historical_fencing_training_day_total, ice_climbing_kit_missing, ice_climbing_kit_percent,
    snowy_camping_kit_missing, snowy_camping_kit_percent_calc,
    astronomy_manuscript_case_width_dp, tanbur_playing_lessons_left, tanbur_playing_lessons_price,
    outdoor_cricket_pitch_share, outdoor_cricket_pitch_total, southern_nebula_names_diff,
    southern_nebula_names_direction, southern_nebula_names_percent)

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
    assert natural_textile_dye_budget_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert natural_textile_dye_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert natural_textile_dye_budget_share(6, 24) == 25
    assert natural_textile_dye_budget_share(30, 24) == 100
    assert natural_textile_dye_budget_label(10, 24) == "مهيمن"
    assert natural_textile_dye_budget_label(7, 24) == "كبير"
    assert natural_textile_dye_budget_label(4, 24) == "متوسط"
    assert natural_textile_dye_budget_label(2, 24) == "صغير"
    assert southern_nebula_names_diff(60, 72) == 12
    assert southern_nebula_names_percent(60, 72) == 20
    assert southern_nebula_names_percent(0, 10) == 100
    assert southern_nebula_names_percent(0, 0) == 0
    assert southern_nebula_names_direction(60, 72) == "فوق الهدف"
    assert southern_nebula_names_direction(40, 34) == "تحت الهدف"
    assert southern_nebula_names_direction(25, 25) == "مطابق"
    assert mountain_spring_water_clarity_gain(54, 90) == 36
    assert mountain_spring_water_clarity_level(92) == "ممتاز"
    assert mountain_spring_water_clarity_level(80) == "جيد"
    assert mountain_spring_water_clarity_level(60) == "متوسط"
    assert mountain_spring_water_clarity_level(30) == "ضعيف"
    assert mountain_spring_water_clarity_average([["أ", 40], ["ب", 80]]) == 60
    assert historical_fencing_training_day_total(7, 1) == 8
    assert fencing_drill_share(7, 1) == 87.5
    assert fencing_drill_share(0, 0) == 0
    assert historical_fencing_training_day_state(8.5, 1) == "طويل"
    assert historical_fencing_training_day_state(7, 1) == "متوازن"
    assert historical_fencing_training_day_state(6, 0.5) == "قصير"
    assert historical_fencing_training_day_state(5, 0.5) == "قصير جداً"
    assert astronomy_manuscript_case_width_dp("مريحة") == 360
    assert astronomy_manuscript_case_width_dp("عملاقة") == -1
    assert blown_glass_workshop_badge_radius_dp("مستديرة") == 24
    assert glove_puppet_theatre_row_padding_dp("طويلة") == 24
    assert illustrated_children_magazine_toolbar_icon_size_dp("كبير") == 28
    assert normalize_coastal_lighthouse_maintenance_technician("123abc") == "ABC123"
    assert normalize_coastal_lighthouse_maintenance_technician("xyz-٩٨٧") == "XYZ987"
    assert normalize_coastal_lighthouse_maintenance_technician("ABC12") == ""
    assert normalize_coastal_lighthouse_maintenance_technician("AB1234") == ""
    assert is_valid_coastal_lighthouse_maintenance_technician("ABC123")
    assert coastal_lighthouse_maintenance_technician_number("XYZ987") == 987
    assert coastal_lighthouse_maintenance_technician_number("غلط") == -1
    assert river_canoe_paddle_length_label(90) == "قصير"
    assert river_canoe_paddle_length_label(120) == "متوازن"
    assert river_canoe_paddle_length_label(150) == "طويل"
    assert river_canoe_paddle_length_label(190) == "طويل جداً"
    assert river_canoe_paddle_length_label(70) == "غير محسوبة"
    assert river_canoe_paddle_length_label(220) == "غير محسوبة"
    assert river_canoe_paddle_length_left(100) == 40
    assert river_canoe_paddle_length_left(150) == -10
    assert tanbur_playing_lessons_left(16, 5) == 11
    assert tanbur_playing_lessons_price(1600, 16) == 100
    assert snowy_camping_kit_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert snowy_camping_kit_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert andalusian_choir_rehearsal_total(4, 90, 2) == 720
    assert andalusian_choir_rehearsal_share(4, 90, 2) == 360
    assert wax_cylinders_left(
        [{"رفوف": 6, "مرتبة": 4},
         {"رفوف": 4, "مرتبة": 2}]) == 4
    assert wax_cylinders_percent(
        [{"رفوف": 6, "مرتبة": 3},
         {"رفوف": 4, "مرتبة": 4}]) == 70
    assert laurel_soap_making_left(24, 7) == 17
    assert laurel_soap_making_price(1200, 24) == 50
    assert musk_oil_vials_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert musk_oil_vials_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert stone_mosaic_restoration_left(12, 4) == 8
    assert stone_mosaic_restoration_price(1800, 12) == 150
    assert world_waterfalls_names_memorization_left(
        [{"أسماء": 32, "حفظت": 21},
         {"أسماء": 24, "حفظت": 9}]) == 26
    assert world_waterfalls_names_memorization_percent(
        [{"أسماء": 32, "حفظت": 16},
         {"أسماء": 24, "حفظت": 24}]) == 71.4
    assert heritage_cog_railway_trip_total(14, 260) == 3640
    assert heritage_cog_railway_trip_balance(14, 260, 1200) == 2440
    assert pressed_botanical_cards_left(
        [{"بطاقات": 48, "مرتبة": 36},
         {"بطاقات": 22, "مرتبة": 15}]) == 19
    assert pressed_botanical_cards_percent(
        [{"بطاقات": 48, "مرتبة": 24},
         {"بطاقات": 22, "مرتبة": 22}]) == 65.7
    assert outdoor_cricket_pitch_total(10, 380, 10, 150) == 5300
    assert outdoor_cricket_pitch_share(10, 380, 10, 150) == 530
    assert ice_climbing_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert ice_climbing_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert heritage_podcast_studio_total(2, 240, 1) == 480
    assert heritage_podcast_studio_share(2, 240, 2) == 480
    assert oil_lamp_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert oil_lamp_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_DJ_COMPONENTS) == 24
    assert len(set(ANDROID_DJ_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_cz_android import ANDROID_CZ_COMPONENTS
    from sahl_lang.wave_df_android import ANDROID_DF_COMPONENTS
    assert not set(ANDROID_DJ_COMPONENTS) & set(ANDROID_CZ_COMPONENTS)
    assert not set(ANDROID_DJ_COMPONENTS) & set(ANDROID_DF_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات DJ", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_أصباغ_نسيج_طبيعية_تقليدية(مصروفات)["اسم"]
اطبع قيمة_ميزانية_أصباغ_نسيج_طبيعية_تقليدية(مصروفات)[1]["تراكمي"]
حدث_ميزانية_أصباغ_نسيج_طبيعية_تقليدية(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_أصباغ_نسيج_طبيعية_تقليدية(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_حفظ_أسماء_سديم_نصف_الكرة_الجنوبي([["سديم_نصف_الكرة_الجنوبي", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_سديمي(صفحات)["اسم"]
اطبع قيمة_هدف_سديم_نصف_الكرة_الجنوبي(صفحات)[1]["اتجاه"]
متغير صفاء = رسم_مؤشر_صفاء_مياه_ينابيع_جبلية_باردة([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_صفاء_مياه_ينابيع_جبلية(صفاء)["مستوى"]
اطبع قيمة_صفاء_مياه_ينابيع_جبلية(صفاء)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_تدريب_مبارزة_تاريخية_كلاسيكية([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_مبارزة_تاريخية_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_خزانة_معرض_مخطوطات_فلكية("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_معرض_مخطوطات_فلكية(عرض_بطاقة, "مريحة")
اطبع عرض_معرض_مخطوطات_فلكية_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_شارة_ورشة_زجاج_منفوخ_ملون("استدارة")
اطبع قيمة_استدارة_شارة_ورشة_زجاج_منفوخ(استدارة)
متغير حشوة = منتقي_حشوة_صف_جدول_مسرح_دمى_قفازية("حشوة", "مريحة")
اطبع حشوة_صف_جدول_مسرح_دمى_قفازية_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة("أيقونة", "كبير")
عين_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة(أيقونة, 0)
اطبع حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة_منتقي(أيقونة)
متغير نادي = حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_فني_صيانة_منارات_ساحلية_قديمة(نادي)
عين_رمز_فني_صيانة_منارات_ساحلية_قديمة(نادي, "987xyz")
اطبع هل_رمز_فني_صيانة_منارات_ساحلية_قديمة_صحيح(نادي)
متغير مكتب = حقل_طول_مجداف_كانو_نهري_خشبي("مكتب", 120)
اطبع قيمة_طول_مجداف_كانو_نهري(مكتب)["وصف"]
عين_طول_مجداف_كانو_نهري(مكتب, 150)
اطبع وصف_طول_مجداف_كانو_نهري_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "سديم_نصف_الكرة_الجنوبي", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "طويل"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود DJ", _interp)


def _interp_cards_boards():
    out = run("""
متغير عزف_طنبور = بطاقة_حصص_تعليم_عزف_طنبور_شرقي("عزف طنبور", 16, 5, 1600)
احضر_حصة_عزف_طنبور(عزف_طنبور)
اطبع باقي_عزف_طنبور_بطاقة(عزف_طنبور)
متغير حقيبة = لوحة_تجهيز_عدة_تخييم_ثلجي_شتوي([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_تخييم_ثلجي(حقيبة, "ماء", 1)
اطبع ناقص_عدة_تخييم_ثلجي_لوحة(حقيبة)
متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_بروفات_جوقة_أندلسية("قاعة بروفات جوقة أندلسية", 4, 90, 2)
اطبع بدل_جاهزية_قاعة_جوقة_أندلسية(إلقاء_مسرحي)
اطبع إجمالي_قاعة_جوقة_أندلسية_بطاقة(إلقاء_مسرحي)
متغير رفوف = لوحة_تنظيم_رفوف_أسطوانات_شمعية_قديمة([{"اسم": "إبر", "رفوف": 6, "مرتبة": 4}])
رتب_رف_أسطوانات_شمعية(رفوف, "إبر", 1)
اطبع باقي_رفوف_أسطوانات_شمعية_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_صناعة_صابون_غار_تقليدي("صناعة صابون غار تقليدي", 24, 7, 1200)
احضر_ورشة_صابون_غار(نسيج)
اطبع باقي_ورش_صابون_غار_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_قوارير_زيت_مسك_طبيعي([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_قارورة_زيت_مسك(ألوان, "أخضر", 1)
اطبع ناقص_قوارير_زيت_مسك_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_ترميم_فسيفساء_حجرية("زجاج", 12, 4, 1800)
احضر_ورشة_ترميم_فسيفساء(زجاج)
اطبع باقي_ورش_ترميم_فسيفساء_حجرية_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أسماء_شلالات_العالم_الكبرى([{"اسم": "مثل النيل", "أسماء": 16, "حفظت": 11}])
تقدم_اسم_شلال(حفظ, "مثل النيل", 2)
اطبع باقي_أسماء_شلالات_العالم_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_قطار_جبلي_مسنن_تراثي("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_قطار_جبلي_مسنن(قاعة)
اطبع باقي_قطار_جبلي_مسنن_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة([{"اسم": "مدن", "بطاقات": 36, "مرتبة": 27}])
رتب_بطاقة_نباتية_مضغوطة(بطاقات, "مدن", 3)
اطبع باقي_بطاقات_نباتية_مضغوطة_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_ملعب_كريكيت_عشبي_مفتوح("مركب", 10, 380, 10, 150)
اطبع إجمالي_ملعب_كريكيت_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_تسلق_جليد_شتوية([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_تسلق_جليد(عدة, "أقلام", 1)
اطبع ناقص_عدة_تسلق_جليد_شتوية_لوحة(عدة)
متغير تسجيل_بودكاست_تراثي = بطاقة_حجز_استوديو_تسجيل_بودكاست_تراثي("تسجيل بودكاست تراثي", 2, 240, 1)
اطبع بدل_تأكيد_استوديو_تسجيل_بودكاست_تراثي(تسجيل_بودكاست_تراثي)
اطبع إجمالي_تسجيل_بودكاست_تراثي_بطاقة(تسجيل_بودكاست_تراثي)
متغير مصابيح_زيتية = لوحة_فحص_مصابيح_زيتية_تراثية_منزلية([{"اسم": "مصباح_زيتي", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_مصابيح_زيتية_لوحة(مصابيح_زيتية)
بدل_تم_فحص_مصباح_زيتي(مصابيح_زيتية, "مصباح_زيتي")
اطبع متأخرات_فحص_مصابيح_زيتية_لوحة(مصابيح_زيتية)
اطبع طول(مكونات_أندرويد_دي_جي())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات DJ وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_حفظ_أسماء_سديم_نصف_الكرة_الجنوبي([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_صفاء_مياه_ينابيع_جبلية_باردة([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_تدريب_مبارزة_تاريخية_كلاسيكية([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_خزانة_معرض_مخطوطات_فلكية("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_مجداف_كانو_نهري_خشبي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_قاعة_بروفات_جوقة_أندلسية("قاعة بروفات جوقة أندلسية", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_استوديو_تسجيل_بودكاست_تراثي("تسجيل بودكاست تراثي", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_قطار_جبلي_مسنن_تراثي("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_ملعب_كريكيت_عشبي_مفتوح("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_عدة_تخييم_ثلجي_شتوي([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_أصباغ_نسيج_طبيعية_تقليدية(5)', "محتاجة مكون")
check("أخطاء: بيانات DJ غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_صفاء_مياه_ينابيع_جبلية_باردة([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_قطار_جبلي_مسنن_تراثي("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات DJ الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = natural_textile_dye_budget_cost_chart([["metro", 8], ["taxi", 6]])
اطبع natural_textile_dye_budget_biggest(day)["اسم"]
متغير playing = historical_fencing_training_chart([["sat", 7, 1]])
اطبع historical_fencing_training_peak_day(playing)["مجموع"]
اطبع normalize_coastal_lighthouse_maintenance_technician_code("123abc")
اطبع river_canoe_paddle_length_label(150)
اطبع astronomy_manuscript_case_width_dp("مريحة")
متغير bag = snowy_camping_kit_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع snowy_camping_kit_missing_of(bag)
اطبع طول(android_dj_components())
""")
    for needle in ("metro", "8", "ABC123", "طويل", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء DJ المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات DJ" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_حفظ_أسماء_سديم_نصف_الكرة_الجنوبي([["سديم_نصف_الكرة_الجنوبي", 60, 72]])
        متغير صفاء = رسم_مؤشر_صفاء_مياه_ينابيع_جبلية_باردة([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_تدريب_مبارزة_تاريخية_كلاسيكية([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_خزانة_معرض_مخطوطات_فلكية("عرض")
        متغير استدارة = منتقي_استدارة_شارة_ورشة_زجاج_منفوخ_ملون("استدارة")
        متغير حشوة = منتقي_حشوة_صف_جدول_مسرح_دمى_قفازية("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة("أيقونة")
        متغير نادي = حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة("نادي", "ABC123")
        متغير مكتب = حقل_طول_مجداف_كانو_نهري_خشبي("مكتب", 120)
        متغير عزف_طنبور = بطاقة_حصص_تعليم_عزف_طنبور_شرقي("عزف طنبور", 16, 5)
        متغير حقيبة = لوحة_تجهيز_عدة_تخييم_ثلجي_شتوي(["ماء"])
        متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_بروفات_جوقة_أندلسية("قاعة بروفات جوقة أندلسية", 4, 90)
        متغير رفوف = لوحة_تنظيم_رفوف_أسطوانات_شمعية_قديمة(["إبر"])
        متغير نسيج = بطاقة_ورش_صناعة_صابون_غار_تقليدي("صناعة صابون غار تقليدي", 24, 7)
        متغير ألوان = لوحة_جرد_قوارير_زيت_مسك_طبيعي(["أخضر"])
        متغير زجاج = بطاقة_ورش_ترميم_فسيفساء_حجرية("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أسماء_شلالات_العالم_الكبرى(["مثل النيل"])
        متغير قاعة = بطاقة_رحلة_قطار_جبلي_مسنن_تراثي("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة(["مدن"])
        متغير مركب = بطاقة_حجز_ملعب_كريكيت_عشبي_مفتوح("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_تسلق_جليد_شتوية(["أقلام"])
        متغير تسجيل_بودكاست_تراثي = بطاقة_حجز_استوديو_تسجيل_بودكاست_تراثي("تسجيل بودكاست تراثي", 2, 240)
        متغير مصابيح_زيتية = لوحة_فحص_مصابيح_زيتية_تراثية_منزلية(["مصباح_زيتي"])
        اطبع(قيمة_مبارزة_تاريخية_يوم(قراءة))
        اطبع(نظف_رمز_فني_صيانة_منارات_ساحلية_قديمة("ABC123"))
        اطبع(طول(مكونات_أندرويد_دي_جي()))
    }
}
""")
    for needle in ("SahlWaveDJ.naturalTextileDyeBudgetCostChart(",
                   "SahlWaveDJ.southernNebulaNamesGoalChart(",
                   "SahlWaveDJ.mountainSpringWaterClarityChart(",
                   "SahlWaveDJ.historicalFencingTrainingChart(",
                   "SahlWaveDJ.astronomyManuscriptCaseWidthPicker(",
                   "SahlWaveDJ.blownGlassWorkshopBadgeRadiusPicker(",
                   "SahlWaveDJ.glovePuppetTheatreRowPaddingPicker(",
                   "SahlWaveDJ.illustratedChildrenMagazineToolbarIconSizePicker(",
                   "SahlWaveDJ.coastalLighthouseMaintenanceTechnicianCodeInput(",
                   "SahlWaveDJ.riverCanoePaddleLengthInput(",
                   "SahlWaveDJ.tanburPlayingLessonsCard(",
                   "SahlWaveDJ.snowyCampingKitBoard(",
                   "SahlWaveDJ.andalusianChoirRehearsalHallCard(",
                   "SahlWaveDJ.waxCylinderShelvesBoard(",
                   "SahlWaveDJ.laurelSoapMakingCard(",
                   "SahlWaveDJ.muskOilVialsBoard(",
                   "SahlWaveDJ.stoneMosaicRestorationWorkshopCard(",
                   "SahlWaveDJ.worldWaterfallsNamesMemorizationBoard(",
                   "SahlWaveDJ.heritageCogRailwayTripCard(",
                   "SahlWaveDJ.pressedBotanicalCardsBoard(",
                   "SahlWaveDJ.outdoorCricketPitchCard(",
                   "SahlWaveDJ.iceClimbingKitBoard(",
                   "SahlWaveDJ.heritagePodcastStudioCard(",
                   "SahlWaveDJ.oilLampCheckBoard(",
                   "SahlWaveDJ.historicalFencingTrainingValue(",
                   "SahlWaveDJ.normalizeCoastalLighthouseMaintenanceTechnicianCode(",
                   "import com.sahl.runtime.SahlWaveDJ;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة DJ", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-dj-studio")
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
    for comp in ANDROID_DJ_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال DJ: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_دي_جي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_أصباغ_نسيج_طبيعية_تقليدية([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_أصباغ_نسيج_طبيعية_تقليدية(6, 24)))
    ضيف(أجزاء, وصف_بند_أصباغ_نسيج_طبيعية_تقليدية(7, 24))
    ضيف(أجزاء, نص(فرق_سديم_نصف_الكرة_الجنوبي(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_سديمي(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_سديمي(40, 34))
    ضيف(أجزاء, نص(تغير_صفاء_مياه_ينابيع_جبلية(54, 90)))
    ضيف(أجزاء, مستوى_صفاء_مياه_ينابيع_جبلية(92))
    ضيف(أجزاء, نص(متوسط_صفاء_مياه_ينابيع_جبلية([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_مبارزة_تاريخية_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_تمرين_مبارزة(7, 1)))
    ضيف(أجزاء, حالة_مبارزة_تاريخية_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_معرض_مخطوطات_فلكية_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_شارة_ورشة_زجاج_منفوخ_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_صف_جدول_مسرح_دمى_قفازية_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_فني_صيانة_منارات_ساحلية_قديمة("123abc"))
    ضيف(أجزاء, نص(هل_رمز_فني_صيانة_منارات_ساحلية_قديمة_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_فني_صيانة_منارات_ساحلية_قديمة("XYZ987")))
    ضيف(أجزاء, وصف_طول_مجداف_كانو_نهري_خشبي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_مجداف_كانو_نهري(150)))
    ضيف(أجزاء, نص(حصص_تعليم_عزف_طنبور_شرقي_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_عزف_طنبور(1600, 16)))
    ضيف(أجزاء, نص(أغراض_تخييم_ثلجي_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_عدة_تخييم_ثلجي_شتوي([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_قاعة_بروفات_جوقة_أندلسية(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_جوقة_أندلسية(4, 90, 2)))
    ضيف(أجزاء, نص(رفوف_أسطوانات_شمعية_باقية([{"رفوف": 6, "مرتبة": 4}, {"رفوف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_رفوف_أسطوانات_شمعية([{"رفوف": 6, "مرتبة": 3}, {"رفوف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_صابون_غار_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_صابون_غار(1200, 24)))
    ضيف(أجزاء, نص(قوارير_زيت_مسك_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_قوارير_زيت_مسك([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_ترميم_فسيفساء_حجرية_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_ترميم_فسيفساء(1800, 12)))
    ضيف(أجزاء, نص(أسماء_شلالات_العالم_باقية([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أسماء_شلالات_العالم_الكبرى([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_قطار_جبلي_مسنن_سياحي(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_قطار_جبلي_مسنن(14, 260, 1200)))
    ضيف(أجزاء, نص(بطاقات_نباتية_مضغوطة_باقية([{"بطاقات": 48, "مرتبة": 36}, {"بطاقات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة([{"بطاقات": 48, "مرتبة": 24}, {"بطاقات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_ملعب_كريكيت_جلسات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_لاعب_كريكيت(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_تسلق_جليد_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_تسلق_جليد([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_تسجيل_بودكاست_تراثي(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_استوديو_تسجيل_بودكاست_تراثي(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_مصابيح_زيتية_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_مصباح_زيتي([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_دي_جي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§طويل§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_دي_جي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_دي_جي",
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
        print("  ✓ تطابق Java فعلي: دوال DJ النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
