#!/usr/bin/env python3
# اختبارات موجة BF (أندرويد وتصميم): نفقات مقهى أسبوعية
# وخطة مراجعة دروس شهرية ومؤشر هدوء مسائي وتمارين صباحاً
# ومساءً بالدقائق، منتقيات ارتفاع شريط بحث وسمك خط فاصل
# ومسافة بطاقات أفقية وحجم أيقونة زر دائري، حقلا رمز
# استوديو تصميم شكلي وارتفاع مكتب يدوي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK،
# والبيانات المعطاة مش خدمات حقيقية ولا قياس حالة نفسية
# ولا تتبع لياقة، ورمز الاستوديو تنسيق شكلي، وارتفاع
# المكتب يدوي مش توصية أرجونومية. غير مختبر على Galaxy A72.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_bf_android import (
    ANDROID_BF_COMPONENTS, extinguisher_next, extinguisher_overdue,
    shelf_left, shelf_percent, tent_share, tent_total,
    cafe_share, cafe_spending_label, cafe_spending_total,
    calm_average, calm_gain, calm_level, embroidery_missing,
    embroidery_percent, desk_height_label, desk_height_left,
    card_row_gap_dp, is_valid_studio, piano_left, piano_price,
    studio_number, round_button_icon_dp, disc_left, disc_percent,
    lecture_hall_balance, lecture_hall_total,
    dictation_left, dictation_percent, normalize_studio,
    squash_share, squash_total, carpentry_left,
    carpentry_price, divider_thickness_dp, exercise_day_state,
    exercise_day_total, exercise_morning_share, photo_kit_missing,
    photo_kit_percent, swim_missing, swim_percent,
    search_bar_height_dp, taekwondo_left, taekwondo_price,
    yacht_share, yacht_total, lesson_review_diff,
    lesson_review_direction, lesson_review_percent)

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
    assert cafe_spending_total([["نوم", 8], ["مذاكرة", 6]]) == 14
    assert cafe_spending_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert cafe_share(6, 24) == 25
    assert cafe_share(30, 24) == 100
    assert cafe_spending_label(10, 24) == "مهيمن"
    assert cafe_spending_label(7, 24) == "كبير"
    assert cafe_spending_label(4, 24) == "متوسط"
    assert cafe_spending_label(2, 24) == "صغير"
    assert lesson_review_diff(20, 23) == 3
    assert lesson_review_percent(20, 23) == 15
    assert lesson_review_percent(0, 10) == 100
    assert lesson_review_percent(0, 0) == 0
    assert lesson_review_direction(20, 23) == "فوق الهدف"
    assert lesson_review_direction(80, 74) == "تحت الهدف"
    assert lesson_review_direction(12, 12) == "مطابق"
    assert calm_gain(58, 91) == 33
    assert calm_level(92) == "ممتاز"
    assert calm_level(80) == "جيد"
    assert calm_level(60) == "متوسط"
    assert calm_level(30) == "ضعيف"
    assert calm_average([["أ", 40], ["ب", 80]]) == 60
    assert exercise_day_total(14, 10) == 24
    assert exercise_morning_share(14, 10) == 58.3
    assert exercise_morning_share(0, 0) == 0
    assert exercise_day_state(50, 45) == "مرتفع"
    assert exercise_day_state(35, 30) == "متوسط مرتفع"
    assert exercise_day_state(18, 14) == "متوازن"
    assert exercise_day_state(1, 2) == "منخفض"
    assert search_bar_height_dp("مريحة") == 64
    assert search_bar_height_dp("عملاقة") == -1
    assert divider_thickness_dp("سميك") == 3
    assert card_row_gap_dp("مريحة") == 16
    assert round_button_icon_dp("كبيرة") == 28
    assert normalize_studio("2045ab") == "AB2045"
    assert normalize_studio("cd-٣٠٥١") == "CD3051"
    assert normalize_studio("AB204") == ""
    assert normalize_studio("A12345") == ""
    assert is_valid_studio("AB2045")
    assert studio_number("CD3051") == 3051
    assert studio_number("غلط") == -1
    assert desk_height_label(60) == "منخفض"
    assert desk_height_label(72) == "متوازن"
    assert desk_height_label(95) == "مرتفع"
    assert desk_height_label(120) == "مرتفع جداً"
    assert desk_height_label(30) == "غير محسوبة"
    assert desk_height_label(150) == "غير محسوبة"
    assert desk_height_left(72) == 3
    assert desk_height_left(95) == -20
    assert taekwondo_left(12, 4) == 8
    assert taekwondo_price(1200, 12) == 100
    assert swim_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert swim_percent(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert tent_total(6, 220, 2) == 2640
    assert tent_share(6, 220, 2) == 1320
    assert shelf_left(
        [{"أرفف": 6, "مرتبة": 4},
         {"أرفف": 4, "مرتبة": 2}]) == 4
    assert shelf_percent(
        [{"أرفف": 6, "مرتبة": 3},
         {"أرفف": 4, "مرتبة": 4}]) == 70
    assert piano_left(30, 9) == 21
    assert piano_price(900, 30) == 30
    assert embroidery_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert embroidery_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert carpentry_left(16, 5) == 11
    assert carpentry_price(1600, 16) == 100
    assert dictation_left(
        [{"كلمات": 32, "أتقنت": 21},
         {"كلمات": 24, "أتقنت": 9}]) == 26
    assert dictation_percent(
        [{"كلمات": 32, "أتقنت": 16},
         {"كلمات": 24, "أتقنت": 24}]) == 71.4
    assert lecture_hall_total(16, 300) == 4800
    assert lecture_hall_balance(16, 300, 1400) == 3400
    assert disc_left(
        [{"أقراص": 48, "مرتبة": 36},
         {"أقراص": 22, "مرتبة": 15}]) == 19
    assert disc_percent(
        [{"أقراص": 48, "مرتبة": 24},
         {"أقراص": 22, "مرتبة": 22}]) == 65.7
    assert yacht_total(12, 450, 12, 180) == 7560
    assert yacht_share(12, 450, 12, 180) == 630
    assert photo_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert photo_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert squash_total(3, 600, 1) == 1800
    assert squash_share(3, 600, 2) == 1800
    assert extinguisher_overdue(
        [{"أيام_باقية": -6},
         {"أيام_باقية": 21, "تم": True}]) == 1
    assert extinguisher_next(
        [{"أيام_باقية": -6}, {"أيام_باقية": 21}]) == -6
    assert len(ANDROID_BF_COMPONENTS) == 24
    assert len(set(ANDROID_BF_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_bc_android import ANDROID_BC_COMPONENTS
    from sahl_lang.wave_az_android import ANDROID_AZ_COMPONENTS
    assert not set(ANDROID_BF_COMPONENTS) & set(ANDROID_BC_COMPONENTS)
    assert not set(ANDROID_BF_COMPONENTS) & set(ANDROID_AZ_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات BF", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير وقت = رسم_نفقات_مقهى_أسبوعية([["نوم", 8], ["مذاكرة", 6], ["لعب", 4]],
    دالة(قيم) { ضيف(سجل, "وقت") })
اطبع أكبر_بند_مقهى(وقت)["اسم"]
اطبع قيمة_نفقات_مقهى(وقت)[1]["تراكمي"]
حدث_نفقات_مقهى(وقت, [["نوم", 7], ["مذاكرة", 8], ["لعب", 4]])
اطبع أكبر_بند_مقهى(وقت)["نسبة"]
متغير مقارنة = رسم_خطة_مراجعة_دروس_شهرية([["مهام", 20, 23], ["صفحات", 80, 74]])
اطبع أكبر_فرق_مراجعة(مقارنة)["اسم"]
اطبع قيمة_مراجعة_دروس(مقارنة)[1]["اتجاه"]
متغير تركيز = رسم_مؤشر_هدوء_مسائي([["أولى", 58], ["أخيرة", 91]])
اطبع أعلى_مؤشر_هدوء(تركيز)["مستوى"]
اطبع قيمة_مؤشر_هدوء(تركيز)[1]["تغير_عن_أول"]
متغير قراءة = رسم_تمارين_صباح_مساء_دقائق([["السبت", 14, 10], ["الأحد", 18, 12]])
اطبع أعلى_تمارين_يوم(قراءة)["اسم"]
متغير ارتفاع = منتقي_ارتفاع_شريط_بحث("ارتفاع", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_ارتفاع_بحث(ارتفاع, "مريحة")
اطبع ارتفاع_بحث_منتقي(ارتفاع)
متغير سمك = منتقي_سمك_خط_فاصل_قائمة("سمك")
اطبع قيمة_سمك_فاصل(سمك)
متغير مسافة = منتقي_مسافة_بطاقات_أفقية("مسافة", "مريحة")
اطبع مسافة_بطاقات_منتقي(مسافة)
متغير رمزية = منتقي_حجم_أيقونة_زر_دائري("رمزية", "كبيرة")
عين_أيقونة_زر(رمزية, 0)
اطبع حجم_أيقونة_زر_منتقي(رمزية)
متغير معمل = حقل_رمز_استوديو_تصميم("معمل", "2045ab",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_استوديو(معمل)
عين_رمز_استوديو(معمل, "3051cd")
اطبع هل_رمز_استوديو_صحيح(معمل)
متغير مكتب = حقل_ارتفاع_مكتب_يدوي("مكتب", 72)
اطبع قيمة_ارتفاع_مكتب(مكتب)["وصف"]
عين_ارتفاع_مكتب(مكتب, 95)
اطبع وصف_ارتفاع_مكتب_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("نوم", "77.8", "42.1", "مهام", "تحت الهدف",
                   "ممتاز", "33", "الأحد", "64", "متوازن", "16",
                   "20", "AB2045", "صح", "مرتفع"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود BF", _interp)


def _interp_cards_boards():
    out = run("""
متغير سباحة = بطاقة_حصص_تايكوندو_هادية("سباحة", 12, 4, 1200)
احضر_حصة_تايكوندو(سباحة)
اطبع باقي_حصص_تايكوندو_بطاقة(سباحة)
متغير حقيبة = لوحة_تجهيز_حقيبة_سباحة([{"اسم": "ملابس", "عدد": 10, "جاهز": 8}])
جهز_غرض_سباحة(حقيبة, "ملابس", 1)
اطبع ناقص_حقيبة_سباحة_لوحة(حقيبة)
متغير معدات = بطاقة_استئجار_خيمة_شاطئ("معدات", 6, 220, 2)
اطبع بدل_جاهزية_خيمة(معدات)
اطبع إجمالي_خيمة_بطاقة(معدات)
متغير أرفف = لوحة_تنظيم_أرفف_مطبخ([{"اسم": "مطبخ", "أرفف": 6, "مرتبة": 4}])
رتب_رف_مطبخ(أرفف, "مطبخ", 1)
اطبع باقي_أرفف_لوحة(أرفف)
متغير كاراتيه = بطاقة_دروس_بيانو_أطفال("كاراتيه", 30, 9, 900)
احضر_درس_بيانو(كاراتيه)
اطبع باقي_دروس_بيانو_بطاقة(كاراتيه)
متغير حديقة = لوحة_جرد_خيوط_تطريز([{"اسم": "مجرفة", "عدد": 6, "متوفر": 5}])
وفر_خيط_تطريز(حديقة, "مجرفة", 1)
اطبع ناقص_خيوط_تطريز_لوحة(حديقة)
متغير تصوير = بطاقة_ورش_نجارة_هادية("تصوير", 16, 5, 1600)
احضر_ورشة_نجارة(تصوير)
اطبع باقي_ورش_نجارة_بطاقة(تصوير)
متغير ضرب = لوحة_متابعة_تدريب_إملاء([{"اسم": "جدول", "كلمات": 12, "أتقنت": 9}])
تقدم_كلمة_إملاء(ضرب, "جدول", 2)
اطبع باقي_كلمات_إملاء_لوحة(ضرب)
متغير قاعة = بطاقة_تأجير_قاعة_محاضرات_صغيرة("قاعة", 16, 300, 1400)
اطبع بدل_تأكيد_قاعة_محاضرات(قاعة)
اطبع باقي_قاعة_محاضرات_بطاقة(قاعة)
متغير أقراص = لوحة_ترتيب_أقراص_موسيقى([{"اسم": "علوم", "أقراص": 48, "مرتبة": 36}])
رتب_قرص_موسيقى(أقراص, "علوم", 3)
اطبع باقي_أقراص_لوحة(أقراص)
متغير قطار = بطاقة_رحلة_يخت_نهري("قطار", 12, 450, 12, 180)
اطبع إجمالي_رحلة_يخت_بطاقة(قطار)
متغير خياطة = لوحة_تجهيز_عدة_تصوير_خارجي([{"اسم": "إبر", "عدد": 8, "جاهز": 6}])
جهز_غرض_تصوير(خياطة, "إبر", 1)
اطبع ناقص_عدة_تصوير_لوحة(خياطة)
متغير باديل = بطاقة_حجز_ملعب_اسكواش("باديل", 3, 600, 1)
اطبع بدل_تأكيد_اسكواش(باديل)
اطبع إجمالي_اسكواش_بطاقة(باديل)
متغير صيانة = لوحة_فحص_طفايات_حريق([{"اسم": "دراجة", "أيام_باقية": -6, "تم": غلط}])
اطبع متأخرات_فحص_طفايات_لوحة(صيانة)
بدل_تم_فحص_طفاية(صيانة, "دراجة")
اطبع متأخرات_فحص_طفايات_لوحة(صيانة)
اطبع طول(مكونات_أندرويد_بي_إف())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["7", "1", "صح", "2640", "1", "20", "0",
                     "10", "1", "صح", "3400", "9", "7560",
                     "1", "صح", "1800", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات BF وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_نفقات_مقهى_أسبوعية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_نفقات_مقهى_أسبوعية([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_نفقات_مقهى_أسبوعية([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_خطة_مراجعة_دروس_شهرية([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_هدوء_مسائي([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_تمارين_صباح_مساء_دقائق([["أ", -1, 5]])',
                 "ماينفعش يكون سالباً")
    expect_error('متغير س = منتقي_ارتفاع_شريط_بحث("ارتفاع", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_استوديو_تصميم("معمل", "غلط!")',
                 "AB1234")
    expect_error('متغير س = حقل_ارتفاع_مكتب_يدوي("مكتب", 30)',
                 "50..140")
    expect_error('متغير س = بطاقة_استئجار_خيمة_شاطئ("معدات", 30, 220, 2)',
                 "1..24")
    expect_error('متغير س = بطاقة_حجز_ملعب_اسكواش("باديل", 20, 600, 1)',
                 "1..12")
    expect_error('متغير س = بطاقة_تأجير_قاعة_محاضرات_صغيرة("قاعة", 50, 300)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_حقيبة_سباحة([{"اسم": "ملابس", "عدد": 10, "جاهز": 11}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_نفقات_مقهى(5)', "محتاجة مكون")
check("أخطاء: بيانات BF غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_هدوء_مسائي([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_زر_دائري("رمزية", "عملاقة") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_استوديو_تصميم("معمل", "غلط!") } }',
                 "AB1234")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_تأجير_قاعة_محاضرات_صغيرة("قاعة", 50, 300) } }',
                 "1..40")
check("دلالي: حرفيات BF الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = cafe_spending_chart([["sleep", 8], ["study", 6]])
اطبع cafe_spending_biggest(day)["اسم"]
متغير reading = exercise_minutes_chart([["sat", 14, 10]])
اطبع exercise_peak_day(reading)["مجموع"]
اطبع normalize_design_studio_code("2045ab")
اطبع desk_height_label(95)
اطبع search_bar_height_dp("مريحة")
متغير bag = swim_bag_board([{"اسم": "clothes", "عدد": 10, "جاهز": 8}])
اطبع swim_bag_missing_of(bag)
اطبع طول(android_bf_components())
""")
    for needle in ("sleep", "24", "AB2045", "مرتفع", "64",
                   "2", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء BF المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات BF" {
    صفحة "الرئيسية" {
        متغير وقت = رسم_نفقات_مقهى_أسبوعية([["نوم", 8], ["مذاكرة", 6]])
        متغير مقارنة = رسم_خطة_مراجعة_دروس_شهرية([["مهام", 20, 23]])
        متغير تركيز = رسم_مؤشر_هدوء_مسائي([["أ", 58], ["ب", 91]])
        متغير قراءة = رسم_تمارين_صباح_مساء_دقائق([["السبت", 14, 10]])
        متغير ارتفاع = منتقي_ارتفاع_شريط_بحث("ارتفاع")
        متغير سمك = منتقي_سمك_خط_فاصل_قائمة("سمك")
        متغير مسافة = منتقي_مسافة_بطاقات_أفقية("مسافة")
        متغير رمزية = منتقي_حجم_أيقونة_زر_دائري("رمزية")
        متغير معمل = حقل_رمز_استوديو_تصميم("معمل", "AB2045")
        متغير مكتب = حقل_ارتفاع_مكتب_يدوي("مكتب", 72)
        متغير سباحة = بطاقة_حصص_تايكوندو_هادية("سباحة", 12, 4)
        متغير حقيبة = لوحة_تجهيز_حقيبة_سباحة(["ملابس"])
        متغير معدات = بطاقة_استئجار_خيمة_شاطئ("معدات", 6, 220)
        متغير أرفف = لوحة_تنظيم_أرفف_مطبخ(["مطبخ"])
        متغير كاراتيه = بطاقة_دروس_بيانو_أطفال("كاراتيه", 30, 9)
        متغير حديقة = لوحة_جرد_خيوط_تطريز(["مجرفة"])
        متغير تصوير = بطاقة_ورش_نجارة_هادية("تصوير", 16, 5)
        متغير ضرب = لوحة_متابعة_تدريب_إملاء(["جدول"])
        متغير قاعة = بطاقة_تأجير_قاعة_محاضرات_صغيرة("قاعة", 16, 300)
        متغير أقراص = لوحة_ترتيب_أقراص_موسيقى(["علوم"])
        متغير قطار = بطاقة_رحلة_يخت_نهري("قطار", 12, 450)
        متغير خياطة = لوحة_تجهيز_عدة_تصوير_خارجي(["إبر"])
        متغير باديل = بطاقة_حجز_ملعب_اسكواش("باديل", 3, 600)
        متغير صيانة = لوحة_فحص_طفايات_حريق(["دراجة"])
        اطبع(قيمة_تمارين_يوم(قراءة))
        اطبع(نظف_رمز_استوديو("AB2045"))
        اطبع(طول(مكونات_أندرويد_بي_إف()))
    }
}
""")
    for needle in ("SahlWaveBF.cafeSpendingChart(",
                   "SahlWaveBF.lessonReviewChart(",
                   "SahlWaveBF.eveningCalmChart(",
                   "SahlWaveBF.exerciseMinutesChart(",
                   "SahlWaveBF.searchBarHeightPicker(",
                   "SahlWaveBF.dividerThicknessPicker(",
                   "SahlWaveBF.cardRowGapPicker(",
                   "SahlWaveBF.roundButtonIconPicker(",
                   "SahlWaveBF.designStudioCodeInput(",
                   "SahlWaveBF.deskHeightInput(",
                   "SahlWaveBF.taekwondoCard(",
                   "SahlWaveBF.swimBagBoard(",
                   "SahlWaveBF.beachTentCard(",
                   "SahlWaveBF.kitchenShelfBoard(",
                   "SahlWaveBF.pianoLessonsCard(",
                   "SahlWaveBF.embroideryThreadBoard(",
                   "SahlWaveBF.carpentryWorkshopCard(",
                   "SahlWaveBF.dictationBoard(",
                   "SahlWaveBF.lectureHallCard(",
                   "SahlWaveBF.musicDiscBoard(",
                   "SahlWaveBF.riverYachtCard(",
                   "SahlWaveBF.outdoorPhotoKitBoard(",
                   "SahlWaveBF.squashCourtCard(",
                   "SahlWaveBF.fireExtinguisherBoard(",
                   "SahlWaveBF.exerciseMinutesValue(",
                   "SahlWaveBF.normalizeDesignStudioCode(",
                   "import com.sahl.runtime.SahlWaveBF;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة BF", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-bf-studio")
    for rel in ("sahl.json", "src/main.sahl",
                "src/screens/home.sahl",
                "src/screens/charts.sahl",
                "src/screens/forms.sahl",
                "src/screens/life.sahl",
                "src/screens/market.sahl",
                "assets/images/hero.jpg",
                "assets/fonts/noto-arabic.ttf",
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
    for comp in ANDROID_BF_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال BF: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_بي_إف() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_نفقات_مقهى([["نوم", 8], ["مذاكرة", 6]])))
    ضيف(أجزاء, نص(حصة_بند_مقهى(6, 24)))
    ضيف(أجزاء, وصف_بند_مقهى(7, 24))
    ضيف(أجزاء, نص(فرق_مراجعة_دروس(20, 23)))
    ضيف(أجزاء, نص(نسبة_انحراف_مراجعة(20, 23)))
    ضيف(أجزاء, اتجاه_انحراف_مراجعة(80, 74))
    ضيف(أجزاء, نص(تغير_مؤشر_هدوء(58, 91)))
    ضيف(أجزاء, مستوى_هدوء_مساء(92))
    ضيف(أجزاء, نص(متوسط_مؤشر_هدوء([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_دقائق_تمارين(14, 10)))
    ضيف(أجزاء, نص(حصة_صباح_تمارين(14, 10)))
    ضيف(أجزاء, حالة_تمارين_يوم(18, 14))
    ضيف(أجزاء, نص(ارتفاع_بحث_قيمة("مريحة")))
    ضيف(أجزاء, نص(سمك_فاصل_قيمة("سميك")))
    ضيف(أجزاء, نص(مسافة_بطاقات_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_زر_قيمة("كبيرة")))
    ضيف(أجزاء, نظف_رمز_استوديو("2045ab"))
    ضيف(أجزاء, نص(هل_رمز_استوديو_شكلي("AB2045")))
    ضيف(أجزاء, نص(رقم_رمز_استوديو("CD3051")))
    ضيف(أجزاء, وصف_ارتفاع_مكتب_يدوي(95))
    ضيف(أجزاء, نص(باقي_عن_مرجع_مكتب(72)))
    ضيف(أجزاء, نص(حصص_تايكوندو_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_حصة_تايكوندو(1200, 12)))
    ضيف(أجزاء, نص(أغراض_سباحة_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة_سباحة([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_خيمة(6, 220, 2)))
    ضيف(أجزاء, نص(نصيب_خيمة_شاطئ(6, 220, 2)))
    ضيف(أجزاء, نص(أرفف_مطبخ_باقية([{"أرفف": 6, "مرتبة": 4}, {"أرفف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أرفف([{"أرفف": 6, "مرتبة": 3}, {"أرفف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(دروس_بيانو_باقية(30, 9)))
    ضيف(أجزاء, نص(سعر_درس_بيانو(900, 30)))
    ضيف(أجزاء, نص(خيوط_تطريز_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_تطريز([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_نجارة_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_ورشة_نجارة(1600, 16)))
    ضيف(أجزاء, نص(كلمات_إملاء_باقية([{"كلمات": 32, "أتقنت": 21}, {"كلمات": 24, "أتقنت": 9}])))
    ضيف(أجزاء, نص(نسبة_تدريب_إملاء([{"كلمات": 32, "أتقنت": 16}, {"كلمات": 24, "أتقنت": 24}])))
    ضيف(أجزاء, نص(إجمالي_قاعة_محاضرات(16, 300)))
    ضيف(أجزاء, نص(باقي_حساب_محاضرات(16, 300, 1400)))
    ضيف(أجزاء, نص(أقراص_موسيقى_باقية([{"أقراص": 48, "مرتبة": 36}, {"أقراص": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أقراص([{"أقراص": 48, "مرتبة": 24}, {"أقراص": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_رحلة_يخت_وجبات(12, 450, 12, 180)))
    ضيف(أجزاء, نص(نصيب_راكب_يخت(12, 450, 12, 180)))
    ضيف(أجزاء, نص(أغراض_تصوير_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_تصوير([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_اسكواش(3, 600, 1)))
    ضيف(أجزاء, نص(نصيب_ملعب_اسكواش(3, 600, 2)))
    ضيف(أجزاء, نص(فحوص_طفايات_متأخرة([{"أيام_باقية": -6}, {"أيام_باقية": 21, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_طفاية([{"أيام_باقية": -6}, {"أيام_باقية": 21}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_بي_إف())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§3§15§تحت الهدف§33§ممتاز§60§24§58.3§"
            "متوازن§64§3§16§28§AB2045§صح§3051§مرتفع§3§"
            "8§100§3§83.3§2640§1320§4§70§21§30§1§85§11§100§"
            "26§71.4§4800§3400§19§65.7§7560§630§2§80§"
            "1800§1800§1§-6§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_بي_إف()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_بي_إف",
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
        print("  ✓ تطابق Java فعلي: دوال BF النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
