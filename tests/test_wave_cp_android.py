#!/usr/bin/env python3
# اختبارات موجة CP (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف أمثال حكمة سومرية مترجمة ومؤشر هدوء حديقة شاي يابانية
# وساعات توازن وقفز، منتقيات عرض درج ملاحظات بحثية جانبي
# واستدارة وحشوة صف جدول حصص سباحة أطفال وحجم أيقونة شريط تحرير صور هادئ، حقلا رمز
# مشغل ترميم أيقونات شكلي وطول منضدة نجارة ورشة يدوي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس هدوء فعلي ولا تتبع تدريب،
# ورمز مشغل ترميم الأيقونات تنسيق شكلي، وطول الرف يدوي.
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
from sahl_lang.wave_cp_android import (
    ANDROID_CP_COMPONENTS, air_humidifier_check_next, air_humidifier_check_overdue,
    watercolor_tools_left, watercolor_tools_percent, product_photo_share, product_photo_total,
    stone_mosaic_tile_budget_share, stone_mosaic_tile_budget_label,
    stone_mosaic_tile_budget_total, japanese_tea_garden_calm_average,
    japanese_tea_garden_calm_gain, japanese_tea_garden_calm_level,
    oil_paint_tubes_missing, oil_paint_tubes_percent,
    workshop_carpentry_bench_length_label, workshop_carpentry_bench_length_left,
    rustic_wedding_invitation_radius_dp, is_valid_wooden_elevator_service, nubian_weaving_left,
    nubian_weaving_price, wooden_elevator_service_number, photo_editor_toolbar_icon_size_dp,
    rare_stamps_left, rare_stamps_percent, hot_air_balloon_trip_balance,
    hot_air_balloon_trip_total, world_river_names_memorization_left,
    world_river_names_memorization_percent, normalize_wooden_elevator_service, glass_squash_court_share,
    glass_squash_court_total, raku_pottery_left, raku_pottery_price,
    kids_swimming_schedule_row_padding_dp, acrobat_balance_share, circus_acrobat_training_day_state,
    circus_acrobat_training_day_total, freediving_kit_missing, freediving_kit_percent,
    rock_climbing_kit_missing, rock_climbing_kit_percent_calc,
    research_notes_drawer_width_dp, sufi_dance_lessons_left, sufi_dance_lessons_price,
    table_tennis_hall_share, table_tennis_hall_total, sumerian_wisdom_proverbs_diff,
    sumerian_wisdom_proverbs_direction, sumerian_wisdom_proverbs_percent)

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
    assert stone_mosaic_tile_budget_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert stone_mosaic_tile_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert stone_mosaic_tile_budget_share(6, 24) == 25
    assert stone_mosaic_tile_budget_share(30, 24) == 100
    assert stone_mosaic_tile_budget_label(10, 24) == "مهيمن"
    assert stone_mosaic_tile_budget_label(7, 24) == "كبير"
    assert stone_mosaic_tile_budget_label(4, 24) == "متوسط"
    assert stone_mosaic_tile_budget_label(2, 24) == "صغير"
    assert sumerian_wisdom_proverbs_diff(60, 72) == 12
    assert sumerian_wisdom_proverbs_percent(60, 72) == 20
    assert sumerian_wisdom_proverbs_percent(0, 10) == 100
    assert sumerian_wisdom_proverbs_percent(0, 0) == 0
    assert sumerian_wisdom_proverbs_direction(60, 72) == "فوق الهدف"
    assert sumerian_wisdom_proverbs_direction(40, 34) == "تحت الهدف"
    assert sumerian_wisdom_proverbs_direction(25, 25) == "مطابق"
    assert japanese_tea_garden_calm_gain(54, 90) == 36
    assert japanese_tea_garden_calm_level(92) == "ممتاز"
    assert japanese_tea_garden_calm_level(80) == "جيد"
    assert japanese_tea_garden_calm_level(60) == "متوسط"
    assert japanese_tea_garden_calm_level(30) == "ضعيف"
    assert japanese_tea_garden_calm_average([["أ", 40], ["ب", 80]]) == 60
    assert circus_acrobat_training_day_total(7, 1) == 8
    assert acrobat_balance_share(7, 1) == 87.5
    assert acrobat_balance_share(0, 0) == 0
    assert circus_acrobat_training_day_state(8.5, 1) == "طويل"
    assert circus_acrobat_training_day_state(7, 1) == "متوازن"
    assert circus_acrobat_training_day_state(6, 0.5) == "قصير"
    assert circus_acrobat_training_day_state(5, 0.5) == "قصير جداً"
    assert research_notes_drawer_width_dp("مريحة") == 360
    assert research_notes_drawer_width_dp("عملاقة") == -1
    assert rustic_wedding_invitation_radius_dp("مستديرة") == 24
    assert kids_swimming_schedule_row_padding_dp("واسعة") == 24
    assert photo_editor_toolbar_icon_size_dp("كبير") == 28
    assert normalize_wooden_elevator_service("123abc") == "ABC123"
    assert normalize_wooden_elevator_service("xyz-٩٨٧") == "XYZ987"
    assert normalize_wooden_elevator_service("ABC12") == ""
    assert normalize_wooden_elevator_service("AB1234") == ""
    assert is_valid_wooden_elevator_service("ABC123")
    assert wooden_elevator_service_number("XYZ987") == 987
    assert wooden_elevator_service_number("غلط") == -1
    assert workshop_carpentry_bench_length_label(90) == "ضيق"
    assert workshop_carpentry_bench_length_label(120) == "متوازن"
    assert workshop_carpentry_bench_length_label(150) == "واسع"
    assert workshop_carpentry_bench_length_label(190) == "واسع جداً"
    assert workshop_carpentry_bench_length_label(70) == "غير محسوبة"
    assert workshop_carpentry_bench_length_label(220) == "غير محسوبة"
    assert workshop_carpentry_bench_length_left(100) == 40
    assert workshop_carpentry_bench_length_left(150) == -10
    assert sufi_dance_lessons_left(16, 5) == 11
    assert sufi_dance_lessons_price(1600, 16) == 100
    assert rock_climbing_kit_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert rock_climbing_kit_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert product_photo_total(4, 90, 2) == 720
    assert product_photo_share(4, 90, 2) == 360
    assert watercolor_tools_left(
        [{"أدراج": 6, "مرتبة": 4},
         {"أدراج": 4, "مرتبة": 2}]) == 4
    assert watercolor_tools_percent(
        [{"أدراج": 6, "مرتبة": 3},
         {"أدراج": 4, "مرتبة": 4}]) == 70
    assert nubian_weaving_left(24, 7) == 17
    assert nubian_weaving_price(1200, 24) == 50
    assert oil_paint_tubes_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert oil_paint_tubes_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert raku_pottery_left(12, 4) == 8
    assert raku_pottery_price(1800, 12) == 150
    assert world_river_names_memorization_left(
        [{"أسماء": 32, "حفظت": 21},
         {"أسماء": 24, "حفظت": 9}]) == 26
    assert world_river_names_memorization_percent(
        [{"أسماء": 32, "حفظت": 16},
         {"أسماء": 24, "حفظت": 24}]) == 71.4
    assert hot_air_balloon_trip_total(14, 260) == 3640
    assert hot_air_balloon_trip_balance(14, 260, 1200) == 2440
    assert rare_stamps_left(
        [{"طوابع": 48, "مرتبة": 36},
         {"طوابع": 22, "مرتبة": 15}]) == 19
    assert rare_stamps_percent(
        [{"طوابع": 48, "مرتبة": 24},
         {"طوابع": 22, "مرتبة": 22}]) == 65.7
    assert table_tennis_hall_total(10, 380, 10, 150) == 5300
    assert table_tennis_hall_share(10, 380, 10, 150) == 530
    assert freediving_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert freediving_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert glass_squash_court_total(2, 240, 1) == 480
    assert glass_squash_court_share(2, 240, 2) == 480
    assert air_humidifier_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert air_humidifier_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_CP_COMPONENTS) == 24
    assert len(set(ANDROID_CP_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_bk_android import ANDROID_BK_COMPONENTS
    from sahl_lang.wave_bn_android import ANDROID_BN_COMPONENTS
    assert not set(ANDROID_CP_COMPONENTS) & set(ANDROID_BK_COMPONENTS)
    assert not set(ANDROID_CP_COMPONENTS) & set(ANDROID_BN_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات CP", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_بلاطات_فسيفساء_حجرية(مصروفات)["اسم"]
اطبع قيمة_ميزانية_بلاطات_فسيفساء_حجرية(مصروفات)[1]["تراكمي"]
حدث_ميزانية_بلاطات_فسيفساء_حجرية(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_بلاطات_فسيفساء_حجرية(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_أمثال_حكمة_سومرية_مترجمة([["حكمة_سومرية", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_حكمة(صفحات)["اسم"]
اطبع قيمة_هدف_حكمة_سومرية(صفحات)[1]["اتجاه"]
متغير هدوء = رسم_مؤشر_هدوء_حديقة_شاي_يابانية([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_هدوء_حديقة_شاي_يابانية(هدوء)["مستوى"]
اطبع قيمة_هدوء_حديقة_شاي_يابانية(هدوء)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_تدريب_بهلوان_سيرك_هادئ([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_بهلوان_سيرك_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_درج_ملاحظات_بحثية_جانبي("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_قائمة_ملاحظات_بحثية(عرض_بطاقة, "مريحة")
اطبع عرض_قائمة_ملاحظات_بحثية_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي("استدارة")
اطبع قيمة_استدارة_بطاقة_دعوة_زفاف(استدارة)
متغير حشوة = منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال("حشوة", "مريحة")
اطبع حشوة_صف_جدول_حصص_سباحة_أطفال_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ("أيقونة", "كبير")
عين_حجم_أيقونة_شريط_تحرير_صور_هادئ(أيقونة, 0)
اطبع حجم_أيقونة_شريط_تحرير_صور_هادئ_منتقي(أيقونة)
متغير نادي = حقل_رمز_مشغل_صيانة_مصاعد_خشبية("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_مشغل_صيانة_مصاعد_خشبية(نادي)
عين_رمز_مشغل_صيانة_مصاعد_خشبية(نادي, "987xyz")
اطبع هل_رمز_مشغل_صيانة_مصاعد_خشبية_صحيح(نادي)
متغير مكتب = حقل_طول_منضدة_نجارة_ورشة_يدوي("مكتب", 120)
اطبع قيمة_طول_منضدة_نجارة_ورشة(مكتب)["وصف"]
عين_طول_منضدة_نجارة_ورشة(مكتب, 150)
اطبع وصف_طول_منضدة_نجارة_ورشة_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "حكمة_سومرية", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "واسع"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود CP", _interp)


def _interp_cards_boards():
    out = run("""
متغير رقص_صوفي = بطاقة_حصص_رقص_صوفي_هادية("رقص صوفي", 16, 5, 1600)
احضر_حصة_رقص_صوفي(رقص_صوفي)
اطبع باقي_رقص_صوفي_هادئ_بطاقة(رقص_صوفي)
متغير حقيبة = لوحة_تجهيز_عدة_تسلق_صخور_جبلية([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_تسلق_صخور(حقيبة, "ماء", 1)
اطبع ناقص_عدة_تسلق_صخور_جبلية_لوحة(حقيبة)
متغير إلقاء_مسرحي = بطاقة_استئجار_استوديو_تصوير_منتجات("استوديو تصوير منتجات", 4, 90, 2)
اطبع بدل_جاهزية_استوديو_تصوير(إلقاء_مسرحي)
اطبع إجمالي_استوديو_تصوير_بطاقة(إلقاء_مسرحي)
متغير رفوف = لوحة_تنظيم_أدراج_أدوات_رسم_مائي([{"اسم": "إبر", "أدراج": 6, "مرتبة": 4}])
رتب_درج_أدوات_مائية(رفوف, "إبر", 1)
اطبع باقي_أدراج_أدوات_مائية_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_نسيج_نوبي_تقليدي("نسيج نوبي", 24, 7, 1200)
احضر_ورشة_نسيج_نوبي(نسيج)
اطبع باقي_ورش_نسيج_نوبي_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_علب_ألوان_زيتية_فنية([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_علبة_ألوان_زيتية(ألوان, "أخضر", 1)
اطبع ناقص_علب_ألوان_زيتية_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_خزف_راكو_ياباني("زجاج", 12, 4, 1800)
احضر_ورشة_خزف_راكو(زجاج)
اطبع باقي_ورش_خزف_راكو_ياباني_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أسماء_أنهار_عالمية([{"اسم": "مثل النيل", "أسماء": 16, "حفظت": 11}])
تقدم_اسم_نهر(حفظ, "مثل النيل", 2)
اطبع باقي_أسماء_أنهار_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_منطاد_هواء_ساخن("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_منطاد_هواء(قاعة)
اطبع باقي_منطاد_هواء_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_طوابع_بريدية_نادرة([{"اسم": "مدن", "طوابع": 36, "مرتبة": 27}])
رتب_طابع_بريدي_نادر(بطاقات, "مدن", 3)
اطبع باقي_طوابع_بريدية_نادرة_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_صالة_بينغ_بونغ_هادية("مركب", 10, 380, 10, 150)
اطبع إجمالي_صالة_بينغ_بونغ_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_غوص_حر_بحرية([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_غوص_حر(عدة, "أقلام", 1)
اطبع ناقص_عدة_غوص_حر_بحرية_لوحة(عدة)
متغير اسكواش_زجاجي = بطاقة_حجز_ملعب_اسكواش_زجاجي("اسكواش", 2, 240, 1)
اطبع بدل_تأكيد_اسكواش_زجاجي(اسكواش_زجاجي)
اطبع إجمالي_اسكواش_زجاجي_بطاقة(اسكواش_زجاجي)
متغير مرطبات = لوحة_فحص_أجهزة_ترطيب_هواء_منزلية([{"اسم": "مرطب", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_مرطبات_لوحة(مرطبات)
بدل_تم_فحص_مرطب(مرطبات, "مرطب")
اطبع متأخرات_فحص_مرطبات_لوحة(مرطبات)
اطبع طول(مكونات_أندرويد_سي_بي())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات CP وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_أمثال_حكمة_سومرية_مترجمة([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_هدوء_حديقة_شاي_يابانية([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_تدريب_بهلوان_سيرك_هادئ([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_درج_ملاحظات_بحثية_جانبي("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_مشغل_صيانة_مصاعد_خشبية("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_منضدة_نجارة_ورشة_يدوي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_استوديو_تصوير_منتجات("استوديو تصوير منتجات", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_ملعب_اسكواش_زجاجي("اسكواش", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_منطاد_هواء_ساخن("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_صالة_بينغ_بونغ_هادية("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_عدة_تسلق_صخور_جبلية([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_بلاطات_فسيفساء_حجرية(5)', "محتاجة مكون")
check("أخطاء: بيانات CP غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_هدوء_حديقة_شاي_يابانية([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_مشغل_صيانة_مصاعد_خشبية("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_منطاد_هواء_ساخن("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات CP الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = stone_mosaic_tile_budget_cost_chart([["metro", 8], ["taxi", 6]])
اطبع stone_mosaic_tile_budget_biggest(day)["اسم"]
متغير playing = circus_acrobat_training_chart([["sat", 7, 1]])
اطبع circus_acrobat_training_peak_day(playing)["مجموع"]
اطبع normalize_wooden_elevator_service_code("123abc")
اطبع workshop_carpentry_bench_length_label(150)
اطبع research_notes_drawer_width_dp("مريحة")
متغير bag = rock_climbing_kit_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع rock_climbing_kit_missing_of(bag)
اطبع طول(android_cp_components())
""")
    for needle in ("metro", "8", "ABC123", "واسع", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء CP المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات CP" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_أمثال_حكمة_سومرية_مترجمة([["حكمة_سومرية", 60, 72]])
        متغير هدوء = رسم_مؤشر_هدوء_حديقة_شاي_يابانية([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_تدريب_بهلوان_سيرك_هادئ([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_درج_ملاحظات_بحثية_جانبي("عرض")
        متغير استدارة = منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي("استدارة")
        متغير حشوة = منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ("أيقونة")
        متغير نادي = حقل_رمز_مشغل_صيانة_مصاعد_خشبية("نادي", "ABC123")
        متغير مكتب = حقل_طول_منضدة_نجارة_ورشة_يدوي("مكتب", 120)
        متغير رقص_صوفي = بطاقة_حصص_رقص_صوفي_هادية("رقص صوفي", 16, 5)
        متغير حقيبة = لوحة_تجهيز_عدة_تسلق_صخور_جبلية(["ماء"])
        متغير إلقاء_مسرحي = بطاقة_استئجار_استوديو_تصوير_منتجات("استوديو تصوير منتجات", 4, 90)
        متغير رفوف = لوحة_تنظيم_أدراج_أدوات_رسم_مائي(["إبر"])
        متغير نسيج = بطاقة_ورش_نسيج_نوبي_تقليدي("نسيج نوبي", 24, 7)
        متغير ألوان = لوحة_جرد_علب_ألوان_زيتية_فنية(["أخضر"])
        متغير زجاج = بطاقة_ورش_خزف_راكو_ياباني("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أسماء_أنهار_عالمية(["مثل النيل"])
        متغير قاعة = بطاقة_رحلة_منطاد_هواء_ساخن("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_طوابع_بريدية_نادرة(["مدن"])
        متغير مركب = بطاقة_حجز_صالة_بينغ_بونغ_هادية("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_غوص_حر_بحرية(["أقلام"])
        متغير اسكواش_زجاجي = بطاقة_حجز_ملعب_اسكواش_زجاجي("اسكواش", 2, 240)
        متغير مرطبات = لوحة_فحص_أجهزة_ترطيب_هواء_منزلية(["مرطب"])
        اطبع(قيمة_بهلوان_سيرك_يوم(قراءة))
        اطبع(نظف_رمز_مشغل_صيانة_مصاعد_خشبية("ABC123"))
        اطبع(طول(مكونات_أندرويد_سي_بي()))
    }
}
""")
    for needle in ("SahlWaveCP.stoneMosaicTileBudgetCostChart(",
                   "SahlWaveCP.sumerianWisdomGoalChart(",
                   "SahlWaveCP.japaneseTeaGardenCalmChart(",
                   "SahlWaveCP.circusAcrobatTrainingChart(",
                   "SahlWaveCP.researchNotesDrawerWidthPicker(",
                   "SahlWaveCP.rusticWeddingInvitationRadiusPicker(",
                   "SahlWaveCP.kidsSwimmingScheduleRowPaddingPicker(",
                   "SahlWaveCP.photoEditorToolbarIconSizePicker(",
                   "SahlWaveCP.woodenElevatorServiceCodeInput(",
                   "SahlWaveCP.workshopCarpentryBenchLengthInput(",
                   "SahlWaveCP.sufiDanceLessonsCard(",
                   "SahlWaveCP.rockClimbingKitBoard(",
                   "SahlWaveCP.productPhotoStudioCard(",
                   "SahlWaveCP.watercolorToolDrawersBoard(",
                   "SahlWaveCP.nubianWeavingCard(",
                   "SahlWaveCP.oilPaintTubesBoard(",
                   "SahlWaveCP.rakuPotteryWorkshopCard(",
                   "SahlWaveCP.worldRiverNamesMemorizationBoard(",
                   "SahlWaveCP.hotAirBalloonTripCard(",
                   "SahlWaveCP.rarePostageStampsBoard(",
                   "SahlWaveCP.tableTennisHallCard(",
                   "SahlWaveCP.freedivingKitBoard(",
                   "SahlWaveCP.glassSquashCourtCard(",
                   "SahlWaveCP.airHumidifierCheckBoard(",
                   "SahlWaveCP.circusAcrobatTrainingValue(",
                   "SahlWaveCP.normalizeIconRestorationStudioCode(",
                   "import com.sahl.runtime.SahlWaveCP;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة CP", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-cp-studio")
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
    for comp in ANDROID_CP_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال CP: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_سي_بي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_بلاطات_فسيفساء_حجرية([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_بلاطات_فسيفساء_حجرية(6, 24)))
    ضيف(أجزاء, وصف_بند_بلاطات_فسيفساء_حجرية(7, 24))
    ضيف(أجزاء, نص(فرق_أمثال_حكمة(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_حكمة(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_حكمة(40, 34))
    ضيف(أجزاء, نص(تغير_هدوء_حديقة_شاي_يابانية(54, 90)))
    ضيف(أجزاء, مستوى_هدوء_حديقة_شاي(92))
    ضيف(أجزاء, نص(متوسط_هدوء_حديقة_شاي_يابانية([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_بهلوان_سيرك_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_بهلوان_سيرك(7, 1)))
    ضيف(أجزاء, حالة_بهلوان_سيرك_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_قائمة_ملاحظات_بحثية_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_دعوة_زفاف_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_صف_جدول_حصص_سباحة_أطفال_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_شريط_تحرير_صور_هادئ_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_مشغل_صيانة_مصاعد_خشبية("123abc"))
    ضيف(أجزاء, نص(هل_رمز_مشغل_صيانة_مصاعد_خشبية_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_مشغل_صيانة_مصاعد_خشبية("XYZ987")))
    ضيف(أجزاء, وصف_طول_منضدة_نجارة_ورشة_يدوي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_منضدة_نجارة_ورشة(150)))
    ضيف(أجزاء, نص(حصص_رقص_صوفي_هادية_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_رقص_هادئ(1600, 16)))
    ضيف(أجزاء, نص(أغراض_تسلق_جبلي_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_عدة_تسلق_صخور_جبلية([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_استوديو_تصوير_منتجات(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_استوديو_تصوير(4, 90, 2)))
    ضيف(أجزاء, نص(أدراج_أدوات_مائية_باقية([{"أدراج": 6, "مرتبة": 4}, {"أدراج": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أدراج_أدوات_مائية([{"أدراج": 6, "مرتبة": 3}, {"أدراج": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_نسيج_نوبي_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_نسيج_نوبي(1200, 24)))
    ضيف(أجزاء, نص(علب_ألوان_زيتية_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_علب_ألوان_زيتية([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_خزف_راكو_ياباني_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_خزف_راكو(1800, 12)))
    ضيف(أجزاء, نص(أسماء_أنهار_باقية([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أسماء_أنهار([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_منطاد_هواء_نهري(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_منطاد_هواء(14, 260, 1200)))
    ضيف(أجزاء, نص(طوابع_بريدية_نادرة_باقية([{"طوابع": 48, "مرتبة": 36}, {"طوابع": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_طوابع_بريدية_نادرة([{"طوابع": 48, "مرتبة": 24}, {"طوابع": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_صالة_بينغ_بونغ_جلسات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_لاعب_بينغ_بونغ(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_غوص_حر_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_غوص_حر([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_اسكواش_زجاجي(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_ملعب_اسكواش_زجاجي(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_مرطبات_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_مرطب([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_سي_بي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§واسع§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_سي_بي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_سي_بي",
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
        print("  ✓ تطابق Java فعلي: دوال CP النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
