#!/usr/bin/env python3
# اختبارات موجة CT (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف أبيات شعر نبطي محفوظة ومؤشر نضج ثمار مانجو مزرعة
# وساعات ربابة وسمسمية، منتقيات عرض درج فهرس خرائط أطلس
# واستدارة وحشوة صف جدول تدريب رماية قوس وحجم أيقونة شريط رسم خرائط ذهنية، حقلا رمز
# مشغل صيانة أبراج حمام زاجل شكلي وطول لوح تزلج مائي يدوي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس نضج فعلي ولا تتبع عزف،
# ورمز مشغل صيانة أبراج الحمام الزاجل تنسيق شكلي، وطول اللوح يدوي.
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
from sahl_lang.wave_ct_android import (
    ANDROID_CT_COMPONENTS, solar_irrigation_pump_check_next, solar_irrigation_pump_check_overdue,
    silk_embroidery_threads_left, silk_embroidery_threads_percent, brass_band_rehearsal_share, brass_band_rehearsal_total,
    shadow_puppet_lighting_budget_share, shadow_puppet_lighting_budget_label,
    shadow_puppet_lighting_budget_total, mango_farm_ripeness_average,
    mango_farm_ripeness_gain, mango_farm_ripeness_level,
    painting_restoration_paste_tubes_missing, painting_restoration_paste_tubes_percent,
    wakeboard_length_label, wakeboard_length_left,
    heritage_fashion_invitation_radius_dp, is_valid_carrier_pigeon_tower_service, arabesque_wood_carving_left,
    arabesque_wood_carving_price, carrier_pigeon_tower_service_number, mind_map_toolbar_icon_size_dp,
    commemorative_coins_left, commemorative_coins_percent, mountain_cable_car_trip_balance,
    mountain_cable_car_trip_total, constellation_names_memorization_left,
    constellation_names_memorization_percent, normalize_carrier_pigeon_tower_service, voiceover_recording_studio_share,
    voiceover_recording_studio_total, natural_perfume_left, natural_perfume_price,
    archery_training_schedule_row_padding_dp, rababa_practice_share, rababa_simsimiyya_practice_day_state,
    rababa_simsimiyya_practice_day_total, desert_night_camping_kit_missing, desert_night_camping_kit_percent,
    astrophotography_kit_missing, astrophotography_kit_percent_calc,
    atlas_maps_index_drawer_width_dp, baladi_mizmar_lessons_left, baladi_mizmar_lessons_price,
    beach_volleyball_court_share, beach_volleyball_court_total, nabati_poetry_verses_diff,
    nabati_poetry_verses_direction, nabati_poetry_verses_percent)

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
    assert shadow_puppet_lighting_budget_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert shadow_puppet_lighting_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert shadow_puppet_lighting_budget_share(6, 24) == 25
    assert shadow_puppet_lighting_budget_share(30, 24) == 100
    assert shadow_puppet_lighting_budget_label(10, 24) == "مهيمن"
    assert shadow_puppet_lighting_budget_label(7, 24) == "كبير"
    assert shadow_puppet_lighting_budget_label(4, 24) == "متوسط"
    assert shadow_puppet_lighting_budget_label(2, 24) == "صغير"
    assert nabati_poetry_verses_diff(60, 72) == 12
    assert nabati_poetry_verses_percent(60, 72) == 20
    assert nabati_poetry_verses_percent(0, 10) == 100
    assert nabati_poetry_verses_percent(0, 0) == 0
    assert nabati_poetry_verses_direction(60, 72) == "فوق الهدف"
    assert nabati_poetry_verses_direction(40, 34) == "تحت الهدف"
    assert nabati_poetry_verses_direction(25, 25) == "مطابق"
    assert mango_farm_ripeness_gain(54, 90) == 36
    assert mango_farm_ripeness_level(92) == "ممتاز"
    assert mango_farm_ripeness_level(80) == "جيد"
    assert mango_farm_ripeness_level(60) == "متوسط"
    assert mango_farm_ripeness_level(30) == "ضعيف"
    assert mango_farm_ripeness_average([["أ", 40], ["ب", 80]]) == 60
    assert rababa_simsimiyya_practice_day_total(7, 1) == 8
    assert rababa_practice_share(7, 1) == 87.5
    assert rababa_practice_share(0, 0) == 0
    assert rababa_simsimiyya_practice_day_state(8.5, 1) == "طويل"
    assert rababa_simsimiyya_practice_day_state(7, 1) == "متوازن"
    assert rababa_simsimiyya_practice_day_state(6, 0.5) == "قصير"
    assert rababa_simsimiyya_practice_day_state(5, 0.5) == "قصير جداً"
    assert atlas_maps_index_drawer_width_dp("مريحة") == 360
    assert atlas_maps_index_drawer_width_dp("عملاقة") == -1
    assert heritage_fashion_invitation_radius_dp("مستديرة") == 24
    assert archery_training_schedule_row_padding_dp("واسعة") == 24
    assert mind_map_toolbar_icon_size_dp("كبير") == 28
    assert normalize_carrier_pigeon_tower_service("123abc") == "ABC123"
    assert normalize_carrier_pigeon_tower_service("xyz-٩٨٧") == "XYZ987"
    assert normalize_carrier_pigeon_tower_service("ABC12") == ""
    assert normalize_carrier_pigeon_tower_service("AB1234") == ""
    assert is_valid_carrier_pigeon_tower_service("ABC123")
    assert carrier_pigeon_tower_service_number("XYZ987") == 987
    assert carrier_pigeon_tower_service_number("غلط") == -1
    assert wakeboard_length_label(90) == "ضيق"
    assert wakeboard_length_label(120) == "متوازن"
    assert wakeboard_length_label(150) == "واسع"
    assert wakeboard_length_label(190) == "واسع جداً"
    assert wakeboard_length_label(70) == "غير محسوبة"
    assert wakeboard_length_label(220) == "غير محسوبة"
    assert wakeboard_length_left(100) == 40
    assert wakeboard_length_left(150) == -10
    assert baladi_mizmar_lessons_left(16, 5) == 11
    assert baladi_mizmar_lessons_price(1600, 16) == 100
    assert astrophotography_kit_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert astrophotography_kit_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert brass_band_rehearsal_total(4, 90, 2) == 720
    assert brass_band_rehearsal_share(4, 90, 2) == 360
    assert silk_embroidery_threads_left(
        [{"أدراج": 6, "مرتبة": 4},
         {"أدراج": 4, "مرتبة": 2}]) == 4
    assert silk_embroidery_threads_percent(
        [{"أدراج": 6, "مرتبة": 3},
         {"أدراج": 4, "مرتبة": 4}]) == 70
    assert arabesque_wood_carving_left(24, 7) == 17
    assert arabesque_wood_carving_price(1200, 24) == 50
    assert painting_restoration_paste_tubes_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert painting_restoration_paste_tubes_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert natural_perfume_left(12, 4) == 8
    assert natural_perfume_price(1800, 12) == 150
    assert constellation_names_memorization_left(
        [{"أسماء": 32, "حفظت": 21},
         {"أسماء": 24, "حفظت": 9}]) == 26
    assert constellation_names_memorization_percent(
        [{"أسماء": 32, "حفظت": 16},
         {"أسماء": 24, "حفظت": 24}]) == 71.4
    assert mountain_cable_car_trip_total(14, 260) == 3640
    assert mountain_cable_car_trip_balance(14, 260, 1200) == 2440
    assert commemorative_coins_left(
        [{"عملات": 48, "مرتبة": 36},
         {"عملات": 22, "مرتبة": 15}]) == 19
    assert commemorative_coins_percent(
        [{"عملات": 48, "مرتبة": 24},
         {"عملات": 22, "مرتبة": 22}]) == 65.7
    assert beach_volleyball_court_total(10, 380, 10, 150) == 5300
    assert beach_volleyball_court_share(10, 380, 10, 150) == 530
    assert desert_night_camping_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert desert_night_camping_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert voiceover_recording_studio_total(2, 240, 1) == 480
    assert voiceover_recording_studio_share(2, 240, 2) == 480
    assert solar_irrigation_pump_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert solar_irrigation_pump_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_CT_COMPONENTS) == 24
    assert len(set(ANDROID_CT_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_bk_android import ANDROID_BK_COMPONENTS
    from sahl_lang.wave_bn_android import ANDROID_BN_COMPONENTS
    assert not set(ANDROID_CT_COMPONENTS) & set(ANDROID_BK_COMPONENTS)
    assert not set(ANDROID_CT_COMPONENTS) & set(ANDROID_BN_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات CT", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_إضاءة_مسرح_عرائس_ظل([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_إضاءة_مسرح_عرائس_ظل(مصروفات)["اسم"]
اطبع قيمة_ميزانية_إضاءة_مسرح_عرائس_ظل(مصروفات)[1]["تراكمي"]
حدث_ميزانية_إضاءة_مسرح_عرائس_ظل(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_إضاءة_مسرح_عرائس_ظل(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_حفظ_أبيات_شعر_نبطي([["شعر_نبطي", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_نبطي(صفحات)["اسم"]
اطبع قيمة_هدف_شعر_نبطي(صفحات)[1]["اتجاه"]
متغير نضج = رسم_مؤشر_نضج_ثمار_مانجو_مزرعة([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_نضج_ثمار_مانجو_مزرعة(نضج)["مستوى"]
اطبع قيمة_نضج_ثمار_مانجو_مزرعة(نضج)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_عزف_ربابة_وسمسمية([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_ربابة_وسمسمية_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_درج_فهرس_خرائط_أطلس("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_فهرس_خرائط_أطلس(عرض_بطاقة, "مريحة")
اطبع عرض_فهرس_خرائط_أطلس_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية("استدارة")
اطبع قيمة_استدارة_بطاقة_دعوة_معرض_أزياء(استدارة)
متغير حشوة = منتقي_حشوة_صف_جدول_تدريب_رماية_قوس("حشوة", "مريحة")
اطبع حشوة_صف_جدول_تدريب_رماية_قوس_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية("أيقونة", "كبير")
عين_حجم_أيقونة_شريط_رسم_خرائط_ذهنية(أيقونة, 0)
اطبع حجم_أيقونة_شريط_رسم_خرائط_ذهنية_منتقي(أيقونة)
متغير نادي = حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_مشغل_صيانة_أبراج_حمام_زاجل(نادي)
عين_رمز_مشغل_صيانة_أبراج_حمام_زاجل(نادي, "987xyz")
اطبع هل_رمز_مشغل_صيانة_أبراج_حمام_زاجل_صحيح(نادي)
متغير مكتب = حقل_طول_لوح_تزلج_مائي_يدوي("مكتب", 120)
اطبع قيمة_طول_لوح_تزلج_مائي(مكتب)["وصف"]
عين_طول_لوح_تزلج_مائي(مكتب, 150)
اطبع وصف_طول_لوح_تزلج_مائي_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "شعر_نبطي", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "واسع"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود CT", _interp)


def _interp_cards_boards():
    out = run("""
متغير مزمار_بلدي = بطاقة_حصص_تعليم_مزمار_بلدي("مزمار بلدي", 16, 5, 1600)
احضر_حصة_مزمار_بلدي(مزمار_بلدي)
اطبع باقي_مزمار_بلدي_بطاقة(مزمار_بلدي)
متغير حقيبة = لوحة_تجهيز_عدة_تصوير_فلكي_ليلي([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_تصوير_فلكي(حقيبة, "ماء", 1)
اطبع ناقص_عدة_تصوير_فلكي_ليلي_لوحة(حقيبة)
متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية("قاعة بروفات فرقة نحاسية", 4, 90, 2)
اطبع بدل_جاهزية_قاعة_بروفات(إلقاء_مسرحي)
اطبع إجمالي_قاعة_بروفات_بطاقة(إلقاء_مسرحي)
متغير رفوف = لوحة_تنظيم_أدراج_خيوط_تطريز_حريري([{"اسم": "إبر", "أدراج": 6, "مرتبة": 4}])
رتب_درج_خيوط_حريرية(رفوف, "إبر", 1)
اطبع باقي_أدراج_خيوط_حريرية_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_حفر_خشب_أرابيسك("حفر أرابيسك", 24, 7, 1200)
احضر_ورشة_حفر_أرابيسك(نسيج)
اطبع باقي_ورش_حفر_أرابيسك_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_عبوات_معجون_ترميم_لوحات([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_عبوة_معجون_ترميم(ألوان, "أخضر", 1)
اطبع ناقص_عبوات_معجون_ترميم_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_صناعة_عطور_طبيعية("زجاج", 12, 4, 1800)
احضر_ورشة_عطور_طبيعية(زجاج)
اطبع باقي_ورش_صناعة_عطور_طبيعية_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية([{"اسم": "مثل النيل", "أسماء": 16, "حفظت": 11}])
تقدم_اسم_كوكبة(حفظ, "مثل النيل", 2)
اطبع باقي_أسماء_كوكبات_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_تلفريك_جبلي("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_تلفريك_جبلي(قاعة)
اطبع باقي_تلفريك_جبلي_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_عملات_معدنية_تذكارية([{"اسم": "مدن", "عملات": 36, "مرتبة": 27}])
رتب_عملة_معدنية_تذكارية(بطاقات, "مدن", 3)
اطبع باقي_عملات_معدنية_تذكارية_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_ملعب_كرة_طائرة_شاطئية("مركب", 10, 380, 10, 150)
اطبع إجمالي_ملعب_كرة_طائرة_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_تخييم_صحراوي(عدة, "أقلام", 1)
اطبع ناقص_عدة_تخييم_صحراوي_ليلي_لوحة(عدة)
متغير تعليق_صوتي = بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي("تعليق صوتي", 2, 240, 1)
اطبع بدل_تأكيد_استوديو_تعليق_صوتي(تعليق_صوتي)
اطبع إجمالي_تعليق_صوتي_بطاقة(تعليق_صوتي)
متغير مضخات = لوحة_فحص_مضخات_ري_شمسية_حقلية([{"اسم": "مضخة", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_مضخةات_لوحة(مضخات)
بدل_تم_فحص_مضخة(مضخات, "مضخة")
اطبع متأخرات_فحص_مضخةات_لوحة(مضخات)
اطبع طول(مكونات_أندرويد_سي_تي())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات CT وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_إضاءة_مسرح_عرائس_ظل([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_إضاءة_مسرح_عرائس_ظل([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_إضاءة_مسرح_عرائس_ظل([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_حفظ_أبيات_شعر_نبطي([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_نضج_ثمار_مانجو_مزرعة([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_عزف_ربابة_وسمسمية([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_درج_فهرس_خرائط_أطلس("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_لوح_تزلج_مائي_يدوي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية("قاعة بروفات فرقة نحاسية", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي("تعليق صوتي", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_تلفريك_جبلي("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_ملعب_كرة_طائرة_شاطئية("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_عدة_تصوير_فلكي_ليلي([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_إضاءة_مسرح_عرائس_ظل(5)', "محتاجة مكون")
check("أخطاء: بيانات CT غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_نضج_ثمار_مانجو_مزرعة([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_تلفريك_جبلي("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات CT الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = shadow_puppet_lighting_budget_cost_chart([["metro", 8], ["taxi", 6]])
اطبع shadow_puppet_lighting_budget_biggest(day)["اسم"]
متغير playing = rababa_simsimiyya_practice_chart([["sat", 7, 1]])
اطبع rababa_simsimiyya_practice_peak_day(playing)["مجموع"]
اطبع normalize_carrier_pigeon_tower_service_code("123abc")
اطبع wakeboard_length_label(150)
اطبع atlas_maps_index_drawer_width_dp("مريحة")
متغير bag = astrophotography_kit_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع astrophotography_kit_missing_of(bag)
اطبع طول(android_ct_components())
""")
    for needle in ("metro", "8", "ABC123", "واسع", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء CT المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات CT" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_إضاءة_مسرح_عرائس_ظل([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_حفظ_أبيات_شعر_نبطي([["شعر_نبطي", 60, 72]])
        متغير نضج = رسم_مؤشر_نضج_ثمار_مانجو_مزرعة([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_عزف_ربابة_وسمسمية([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_درج_فهرس_خرائط_أطلس("عرض")
        متغير استدارة = منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية("استدارة")
        متغير حشوة = منتقي_حشوة_صف_جدول_تدريب_رماية_قوس("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية("أيقونة")
        متغير نادي = حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل("نادي", "ABC123")
        متغير مكتب = حقل_طول_لوح_تزلج_مائي_يدوي("مكتب", 120)
        متغير مزمار_بلدي = بطاقة_حصص_تعليم_مزمار_بلدي("مزمار بلدي", 16, 5)
        متغير حقيبة = لوحة_تجهيز_عدة_تصوير_فلكي_ليلي(["ماء"])
        متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية("قاعة بروفات فرقة نحاسية", 4, 90)
        متغير رفوف = لوحة_تنظيم_أدراج_خيوط_تطريز_حريري(["إبر"])
        متغير نسيج = بطاقة_ورش_حفر_خشب_أرابيسك("حفر أرابيسك", 24, 7)
        متغير ألوان = لوحة_جرد_عبوات_معجون_ترميم_لوحات(["أخضر"])
        متغير زجاج = بطاقة_ورش_صناعة_عطور_طبيعية("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية(["مثل النيل"])
        متغير قاعة = بطاقة_رحلة_تلفريك_جبلي("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_عملات_معدنية_تذكارية(["مدن"])
        متغير مركب = بطاقة_حجز_ملعب_كرة_طائرة_شاطئية("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي(["أقلام"])
        متغير تعليق_صوتي = بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي("تعليق صوتي", 2, 240)
        متغير مضخات = لوحة_فحص_مضخات_ري_شمسية_حقلية(["مضخة"])
        اطبع(قيمة_ربابة_وسمسمية_يوم(قراءة))
        اطبع(نظف_رمز_مشغل_صيانة_أبراج_حمام_زاجل("ABC123"))
        اطبع(طول(مكونات_أندرويد_سي_تي()))
    }
}
""")
    for needle in ("SahlWaveCT.shadowPuppetLightingBudgetCostChart(",
                   "SahlWaveCT.nabatiPoetryGoalChart(",
                   "SahlWaveCT.mangoFarmRipenessChart(",
                   "SahlWaveCT.rababaSimsimiyyaPracticeChart(",
                   "SahlWaveCT.atlasMapsIndexDrawerWidthPicker(",
                   "SahlWaveCT.heritageFashionInvitationRadiusPicker(",
                   "SahlWaveCT.archeryTrainingScheduleRowPaddingPicker(",
                   "SahlWaveCT.mindMapToolbarIconSizePicker(",
                   "SahlWaveCT.carrierPigeonTowerServiceCodeInput(",
                   "SahlWaveCT.wakeboardLengthInput(",
                   "SahlWaveCT.baladiMizmarLessonsCard(",
                   "SahlWaveCT.astrophotographyKitBoard(",
                   "SahlWaveCT.brassBandRehearsalHallCard(",
                   "SahlWaveCT.silkEmbroideryThreadDrawersBoard(",
                   "SahlWaveCT.arabesqueWoodCarvingCard(",
                   "SahlWaveCT.paintingRestorationPasteTubesBoard(",
                   "SahlWaveCT.naturalPerfumeWorkshopCard(",
                   "SahlWaveCT.constellationNamesMemorizationBoard(",
                   "SahlWaveCT.mountainCableCarTripCard(",
                   "SahlWaveCT.commemorativeCoinsBoard(",
                   "SahlWaveCT.beachVolleyballCourtCard(",
                   "SahlWaveCT.desertNightCampingKitBoard(",
                   "SahlWaveCT.voiceoverRecordingStudioCard(",
                   "SahlWaveCT.solarIrrigationPumpCheckBoard(",
                   "SahlWaveCT.rababaSimsimiyyaPracticeValue(",
                   "SahlWaveCT.normalizeCarrierPigeonTowerServiceCode(",
                   "import com.sahl.runtime.SahlWaveCT;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة CT", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-ct-studio")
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
    for comp in ANDROID_CT_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال CT: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_سي_تي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_إضاءة_مسرح_عرائس_ظل([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_إضاءة_مسرح_عرائس_ظل(6, 24)))
    ضيف(أجزاء, وصف_بند_إضاءة_مسرح_عرائس_ظل(7, 24))
    ضيف(أجزاء, نص(فرق_أبيات_نبطية(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_نبطي(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_نبطي(40, 34))
    ضيف(أجزاء, نص(تغير_نضج_ثمار_مانجو_مزرعة(54, 90)))
    ضيف(أجزاء, مستوى_نضج_ثمار_مانجو(92))
    ضيف(أجزاء, نص(متوسط_نضج_ثمار_مانجو_مزرعة([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_ربابة_وسمسمية_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_ربابة(7, 1)))
    ضيف(أجزاء, حالة_ربابة_وسمسمية_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_فهرس_خرائط_أطلس_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_دعوة_معرض_أزياء_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_صف_جدول_تدريب_رماية_قوس_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_شريط_رسم_خرائط_ذهنية_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_مشغل_صيانة_أبراج_حمام_زاجل("123abc"))
    ضيف(أجزاء, نص(هل_رمز_مشغل_صيانة_أبراج_حمام_زاجل_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_مشغل_صيانة_أبراج_حمام_زاجل("XYZ987")))
    ضيف(أجزاء, وصف_طول_لوح_تزلج_مائي_يدوي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_لوح_تزلج_مائي(150)))
    ضيف(أجزاء, نص(حصص_تعليم_مزمار_بلدي_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_مزمار_بلدي(1600, 16)))
    ضيف(أجزاء, نص(أغراض_تصوير_فلكي_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_عدة_تصوير_فلكي_ليلي([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_قاعة_بروفات_فرقة_نحاسية(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_بروفات(4, 90, 2)))
    ضيف(أجزاء, نص(أدراج_خيوط_حريرية_باقية([{"أدراج": 6, "مرتبة": 4}, {"أدراج": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أدراج_خيوط_حريرية([{"أدراج": 6, "مرتبة": 3}, {"أدراج": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_حفر_أرابيسك_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_حفر_أرابيسك(1200, 24)))
    ضيف(أجزاء, نص(عبوات_معجون_ترميم_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_عبوات_معجون_ترميم([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_صناعة_عطور_طبيعية_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_عطور_طبيعية(1800, 12)))
    ضيف(أجزاء, نص(أسماء_كوكبات_باقية([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أسماء_كوكبات([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_تلفريك_جبلي_نهري(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_تلفريك_جبلي(14, 260, 1200)))
    ضيف(أجزاء, نص(عملات_معدنية_تذكارية_باقية([{"عملات": 48, "مرتبة": 36}, {"عملات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_عملات_معدنية_تذكارية([{"عملات": 48, "مرتبة": 24}, {"عملات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_ملعب_كرة_طائرة_جلسات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_لاعب_كرة_طائرة(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_تخييم_صحراوي_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_تخييم_صحراوي([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_تعليق_صوتي(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_استوديو_تسجيل_تعليق_صوتي(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_مضخات_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_مضخة([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_سي_تي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§واسع§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_سي_تي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_سي_تي",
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
        print("  ✓ تطابق Java فعلي: دوال CT النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
