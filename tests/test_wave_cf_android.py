#!/usr/bin/env python3
# اختبارات موجة CF (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف صفحات ترجمة شعر فارسي ومؤشر صفاء ذهن تأمل فجري
# وساعات خط وزخرفة، منتقيات عرض قائمة دروس صوتية جانبية
# واستدارة وحشوة صف سجل مصروفات وحجم أيقونة شريط أدوات رسم، حقلا رمز
# مشغل ترميم أيقونات شكلي وطول رف مكتبة أطفال يدوي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس صفاء فعلي ولا تتبع خط،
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
from sahl_lang.wave_cf_android import (
    ANDROID_CF_COMPONENTS, ceiling_fan_check_next, ceiling_fan_check_overdue,
    picture_books_left, picture_books_percent, theatre_elocution_share, theatre_elocution_total,
    manuscript_restoration_budget_share, manuscript_restoration_budget_label,
    manuscript_restoration_budget_total, dawn_meditation_clarity_average,
    dawn_meditation_clarity_gain, dawn_meditation_clarity_level,
    wool_yarn_balls_missing, wool_yarn_balls_percent,
    kids_library_shelf_length_label, kids_library_shelf_length_left,
    recipe_card_radius_dp, is_valid_icon_restoration_studio, palestinian_embroidery_left,
    palestinian_embroidery_price, icon_restoration_studio_number, drawing_toolbar_icon_size_dp,
    vintage_buttons_left, vintage_buttons_percent, river_rowing_trip_balance,
    river_rowing_trip_total, star_names_memorization_left,
    star_names_memorization_percent, normalize_icon_restoration_studio, beach_handball_court_share,
    beach_handball_court_total, scented_candle_left, scented_candle_price,
    expense_log_row_padding_dp, calligraphy_share, calligraphy_ornament_day_state,
    calligraphy_ornament_day_total, still_life_drawing_kit_missing, still_life_drawing_kit_percent,
    mountain_camping_bag_missing, mountain_camping_bag_percent_calc,
    audio_lesson_list_width_dp, qanun_lessons_left, qanun_lessons_price,
    morning_yoga_hall_share, morning_yoga_hall_total, persian_poetry_lines_diff,
    persian_poetry_lines_direction, persian_poetry_lines_percent)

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
    assert manuscript_restoration_budget_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert manuscript_restoration_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert manuscript_restoration_budget_share(6, 24) == 25
    assert manuscript_restoration_budget_share(30, 24) == 100
    assert manuscript_restoration_budget_label(10, 24) == "مهيمن"
    assert manuscript_restoration_budget_label(7, 24) == "كبير"
    assert manuscript_restoration_budget_label(4, 24) == "متوسط"
    assert manuscript_restoration_budget_label(2, 24) == "صغير"
    assert persian_poetry_lines_diff(60, 72) == 12
    assert persian_poetry_lines_percent(60, 72) == 20
    assert persian_poetry_lines_percent(0, 10) == 100
    assert persian_poetry_lines_percent(0, 0) == 0
    assert persian_poetry_lines_direction(60, 72) == "فوق الهدف"
    assert persian_poetry_lines_direction(40, 34) == "تحت الهدف"
    assert persian_poetry_lines_direction(25, 25) == "مطابق"
    assert dawn_meditation_clarity_gain(54, 90) == 36
    assert dawn_meditation_clarity_level(92) == "ممتاز"
    assert dawn_meditation_clarity_level(80) == "جيد"
    assert dawn_meditation_clarity_level(60) == "متوسط"
    assert dawn_meditation_clarity_level(30) == "ضعيف"
    assert dawn_meditation_clarity_average([["أ", 40], ["ب", 80]]) == 60
    assert calligraphy_ornament_day_total(7, 1) == 8
    assert calligraphy_share(7, 1) == 87.5
    assert calligraphy_share(0, 0) == 0
    assert calligraphy_ornament_day_state(8.5, 1) == "طويل"
    assert calligraphy_ornament_day_state(7, 1) == "متوازن"
    assert calligraphy_ornament_day_state(6, 0.5) == "قصير"
    assert calligraphy_ornament_day_state(5, 0.5) == "قصير جداً"
    assert audio_lesson_list_width_dp("مريحة") == 360
    assert audio_lesson_list_width_dp("عملاقة") == -1
    assert recipe_card_radius_dp("مستديرة") == 24
    assert expense_log_row_padding_dp("واسعة") == 24
    assert drawing_toolbar_icon_size_dp("كبير") == 28
    assert normalize_icon_restoration_studio("123abc") == "ABC123"
    assert normalize_icon_restoration_studio("xyz-٩٨٧") == "XYZ987"
    assert normalize_icon_restoration_studio("ABC12") == ""
    assert normalize_icon_restoration_studio("AB1234") == ""
    assert is_valid_icon_restoration_studio("ABC123")
    assert icon_restoration_studio_number("XYZ987") == 987
    assert icon_restoration_studio_number("غلط") == -1
    assert kids_library_shelf_length_label(90) == "ضيق"
    assert kids_library_shelf_length_label(120) == "متوازن"
    assert kids_library_shelf_length_label(150) == "واسع"
    assert kids_library_shelf_length_label(190) == "واسع جداً"
    assert kids_library_shelf_length_label(70) == "غير محسوبة"
    assert kids_library_shelf_length_label(220) == "غير محسوبة"
    assert kids_library_shelf_length_left(100) == 40
    assert kids_library_shelf_length_left(150) == -10
    assert qanun_lessons_left(16, 5) == 11
    assert qanun_lessons_price(1600, 16) == 100
    assert mountain_camping_bag_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert mountain_camping_bag_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert theatre_elocution_total(4, 90, 2) == 720
    assert theatre_elocution_share(4, 90, 2) == 360
    assert picture_books_left(
        [{"رفوف": 6, "مرتبة": 4},
         {"رفوف": 4, "مرتبة": 2}]) == 4
    assert picture_books_percent(
        [{"رفوف": 6, "مرتبة": 3},
         {"رفوف": 4, "مرتبة": 4}]) == 70
    assert palestinian_embroidery_left(24, 7) == 17
    assert palestinian_embroidery_price(1200, 24) == 50
    assert wool_yarn_balls_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert wool_yarn_balls_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert scented_candle_left(12, 4) == 8
    assert scented_candle_price(1800, 12) == 150
    assert star_names_memorization_left(
        [{"أسماء": 32, "حفظت": 21},
         {"أسماء": 24, "حفظت": 9}]) == 26
    assert star_names_memorization_percent(
        [{"أسماء": 32, "حفظت": 16},
         {"أسماء": 24, "حفظت": 24}]) == 71.4
    assert river_rowing_trip_total(14, 260) == 3640
    assert river_rowing_trip_balance(14, 260, 1200) == 2440
    assert vintage_buttons_left(
        [{"أزرار": 48, "مرتبة": 36},
         {"أزرار": 22, "مرتبة": 15}]) == 19
    assert vintage_buttons_percent(
        [{"أزرار": 48, "مرتبة": 24},
         {"أزرار": 22, "مرتبة": 22}]) == 65.7
    assert morning_yoga_hall_total(10, 380, 10, 150) == 5300
    assert morning_yoga_hall_share(10, 380, 10, 150) == 530
    assert still_life_drawing_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert still_life_drawing_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert beach_handball_court_total(2, 240, 1) == 480
    assert beach_handball_court_share(2, 240, 2) == 480
    assert ceiling_fan_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert ceiling_fan_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_CF_COMPONENTS) == 24
    assert len(set(ANDROID_CF_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_bk_android import ANDROID_BK_COMPONENTS
    from sahl_lang.wave_bn_android import ANDROID_BN_COMPONENTS
    assert not set(ANDROID_CF_COMPONENTS) & set(ANDROID_BK_COMPONENTS)
    assert not set(ANDROID_CF_COMPONENTS) & set(ANDROID_BN_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات CF", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_أدوات_ترميم_مخطوطات(مصروفات)["اسم"]
اطبع قيمة_ميزانية_أدوات_ترميم_مخطوطات(مصروفات)[1]["تراكمي"]
حدث_ميزانية_أدوات_ترميم_مخطوطات(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_أدوات_ترميم_مخطوطات(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_صفحات_ترجمة_شعر_فارسي([["ترجمة_شعر", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_ترجمة(صفحات)["اسم"]
اطبع قيمة_هدف_ترجمة_شعر(صفحات)[1]["اتجاه"]
متغير صفاء = رسم_مؤشر_صفاء_ذهن_تأمل_فجري([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_صفاء_ذهن_تأمل_فجري(صفاء)["مستوى"]
اطبع قيمة_صفاء_ذهن_تأمل_فجري(صفاء)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_خط_عربي_وزخرفة_هادية([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_خط_وزخرفة_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_قائمة_دروس_صوتية_جانبية("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_قائمة_دروس_صوتية(عرض_بطاقة, "مريحة")
اطبع عرض_قائمة_دروس_صوتية_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_بطاقة_وصفة_مطبخ("استدارة")
اطبع قيمة_استدارة_بطاقة_وصفة(استدارة)
متغير حشوة = منتقي_حشوة_صف_سجل_مصروفات("حشوة", "مريحة")
اطبع حشوة_صف_سجل_مصروفات_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_شريط_أدوات_رسم("أيقونة", "كبير")
عين_حجم_أيقونة_شريط_أدوات_رسم(أيقونة, 0)
اطبع حجم_أيقونة_شريط_أدوات_رسم_منتقي(أيقونة)
متغير نادي = حقل_رمز_مشغل_ترميم_أيقونات("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_مشغل_ترميم_أيقونات(نادي)
عين_رمز_مشغل_ترميم_أيقونات(نادي, "987xyz")
اطبع هل_رمز_مشغل_ترميم_أيقونات_صحيح(نادي)
متغير مكتب = حقل_طول_رف_مكتبة_أطفال_يدوي("مكتب", 120)
اطبع قيمة_طول_رف_مكتبة_أطفال(مكتب)["وصف"]
عين_طول_رف_مكتبة_أطفال(مكتب, 150)
اطبع وصف_طول_رف_مكتبة_أطفال_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "ترجمة_شعر", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "واسع"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود CF", _interp)


def _interp_cards_boards():
    out = run("""
متغير قانون_شرقي = بطاقة_حصص_قانون_شرقي_هادية("قانون شرقي", 16, 5, 1600)
احضر_حصة_قانون_شرقي(قانون_شرقي)
اطبع باقي_قانون_شرقي_هادي_بطاقة(قانون_شرقي)
متغير حقيبة = لوحة_تجهيز_حقيبة_تخييم_جبلي([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_تخييم_جبلي(حقيبة, "ماء", 1)
اطبع ناقص_حقيبة_تخييم_جبلي_لوحة(حقيبة)
متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_إلقاء_مسرحي("قاعة إلقاء مسرحي", 4, 90, 2)
اطبع بدل_جاهزية_قاعة_إلقاء(إلقاء_مسرحي)
اطبع إجمالي_قاعة_إلقاء_بطاقة(إلقاء_مسرحي)
متغير رفوف = لوحة_تنظيم_رفوف_كتب_مصورة_أطفال([{"اسم": "إبر", "رفوف": 6, "مرتبة": 4}])
رتب_رف_كتب_مصورة(رفوف, "إبر", 1)
اطبع باقي_رفوف_كتب_مصورة_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_تطريز_فلسطيني_هادية("تطريز فلسطيني", 24, 7, 1200)
احضر_ورشة_تطريز_فلسطيني(نسيج)
اطبع باقي_ورش_تطريز_فلسطيني_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_بكرات_خيط_صوف_شتوي([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_بكرة_خيط_صوف(ألوان, "أخضر", 1)
اطبع ناقص_بكرات_خيط_صوف_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_شمع_عطري("زجاج", 12, 4, 1800)
احضر_ورشة_شمع_عطري(زجاج)
اطبع باقي_ورش_شمع_عطري_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أسماء_نجوم_سماء([{"اسم": "مثل النيل", "أسماء": 16, "حفظت": 11}])
تقدم_اسم_نجم(حفظ, "مثل النيل", 2)
اطبع باقي_أسماء_نجوم_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_قارب_تجديف_نهري("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_قارب_تجديف(قاعة)
اطبع باقي_قارب_تجديف_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_أزرار_خياطة_عتيقة([{"اسم": "مدن", "أزرار": 36, "مرتبة": 27}])
رتب_زر_خياطة_عتيق(بطاقات, "مدن", 3)
اطبع باقي_أزرار_خياطة_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_قاعة_يوغا_صباحية("مركب", 10, 380, 10, 150)
اطبع إجمالي_قاعة_يوغا_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_رسم_طبيعة_صامتة([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_رسم_طبيعة(عدة, "أقلام", 1)
اطبع ناقص_عدة_رسم_طبيعة_صامتة_لوحة(عدة)
متغير كرة_يد = بطاقة_حجز_ملعب_كرة_يد_شاطئية("كرة يد", 2, 240, 1)
اطبع بدل_تأكيد_كرة_يد(كرة_يد)
اطبع إجمالي_كرة_يد_بطاقة(كرة_يد)
متغير مراوح = لوحة_فحص_مراوح_سقف_منزلية([{"اسم": "مروحة", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_مراوح_لوحة(مراوح)
بدل_تم_فحص_مروحة(مراوح, "مروحة")
اطبع متأخرات_فحص_مراوح_لوحة(مراوح)
اطبع طول(مكونات_أندرويد_سي_إف())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات CF وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_صفحات_ترجمة_شعر_فارسي([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_صفاء_ذهن_تأمل_فجري([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_خط_عربي_وزخرفة_هادية([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_قائمة_دروس_صوتية_جانبية("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_مشغل_ترميم_أيقونات("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_رف_مكتبة_أطفال_يدوي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_قاعة_إلقاء_مسرحي("قاعة إلقاء مسرحي", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_ملعب_كرة_يد_شاطئية("كرة يد", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_قارب_تجديف_نهري("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_قاعة_يوغا_صباحية("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_حقيبة_تخييم_جبلي([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_أدوات_ترميم_مخطوطات(5)', "محتاجة مكون")
check("أخطاء: بيانات CF غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_صفاء_ذهن_تأمل_فجري([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_شريط_أدوات_رسم("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_مشغل_ترميم_أيقونات("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_قارب_تجديف_نهري("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات CF الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = manuscript_restoration_budget_cost_chart([["metro", 8], ["taxi", 6]])
اطبع manuscript_restoration_budget_biggest(day)["اسم"]
متغير playing = calligraphy_ornament_chart([["sat", 7, 1]])
اطبع calligraphy_ornament_peak_day(playing)["مجموع"]
اطبع normalize_icon_restoration_studio_code("123abc")
اطبع kids_library_shelf_length_label(150)
اطبع audio_lesson_list_width_dp("مريحة")
متغير bag = mountain_camping_bag_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع mountain_camping_bag_missing_of(bag)
اطبع طول(android_cf_components())
""")
    for needle in ("metro", "8", "ABC123", "واسع", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء CF المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات CF" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_صفحات_ترجمة_شعر_فارسي([["ترجمة_شعر", 60, 72]])
        متغير صفاء = رسم_مؤشر_صفاء_ذهن_تأمل_فجري([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_خط_عربي_وزخرفة_هادية([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_قائمة_دروس_صوتية_جانبية("عرض")
        متغير استدارة = منتقي_استدارة_بطاقة_وصفة_مطبخ("استدارة")
        متغير حشوة = منتقي_حشوة_صف_سجل_مصروفات("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_شريط_أدوات_رسم("أيقونة")
        متغير نادي = حقل_رمز_مشغل_ترميم_أيقونات("نادي", "ABC123")
        متغير مكتب = حقل_طول_رف_مكتبة_أطفال_يدوي("مكتب", 120)
        متغير قانون_شرقي = بطاقة_حصص_قانون_شرقي_هادية("قانون شرقي", 16, 5)
        متغير حقيبة = لوحة_تجهيز_حقيبة_تخييم_جبلي(["ماء"])
        متغير إلقاء_مسرحي = بطاقة_استئجار_قاعة_إلقاء_مسرحي("قاعة إلقاء مسرحي", 4, 90)
        متغير رفوف = لوحة_تنظيم_رفوف_كتب_مصورة_أطفال(["إبر"])
        متغير نسيج = بطاقة_ورش_تطريز_فلسطيني_هادية("تطريز فلسطيني", 24, 7)
        متغير ألوان = لوحة_جرد_بكرات_خيط_صوف_شتوي(["أخضر"])
        متغير زجاج = بطاقة_ورش_شمع_عطري("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أسماء_نجوم_سماء(["مثل النيل"])
        متغير قاعة = بطاقة_رحلة_قارب_تجديف_نهري("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_أزرار_خياطة_عتيقة(["مدن"])
        متغير مركب = بطاقة_حجز_قاعة_يوغا_صباحية("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_رسم_طبيعة_صامتة(["أقلام"])
        متغير كرة_يد = بطاقة_حجز_ملعب_كرة_يد_شاطئية("كرة يد", 2, 240)
        متغير مراوح = لوحة_فحص_مراوح_سقف_منزلية(["مروحة"])
        اطبع(قيمة_خط_وزخرفة_يوم(قراءة))
        اطبع(نظف_رمز_مشغل_ترميم_أيقونات("ABC123"))
        اطبع(طول(مكونات_أندرويد_سي_إف()))
    }
}
""")
    for needle in ("SahlWaveCF.manuscriptRestorationBudgetCostChart(",
                   "SahlWaveCF.persian_poetryGoalChart(",
                   "SahlWaveCF.dawnMeditationClarityChart(",
                   "SahlWaveCF.calligraphyOrnamentChart(",
                   "SahlWaveCF.audioLessonListWidthPicker(",
                   "SahlWaveCF.recipeCardRadiusPicker(",
                   "SahlWaveCF.expenseLogRowPaddingPicker(",
                   "SahlWaveCF.drawingToolbarIconSizePicker(",
                   "SahlWaveCF.iconRestorationStudioCodeInput(",
                   "SahlWaveCF.kidsLibraryShelfLengthInput(",
                   "SahlWaveCF.qanunLessonsCard(",
                   "SahlWaveCF.mountainCampingBagBoard(",
                   "SahlWaveCF.theatreElocutionHallCard(",
                   "SahlWaveCF.pictureBooksShelvesBoard(",
                   "SahlWaveCF.palestinianEmbroideryCard(",
                   "SahlWaveCF.woolYarnBallsBoard(",
                   "SahlWaveCF.scentedCandleWorkshopCard(",
                   "SahlWaveCF.starNamesMemorizationBoard(",
                   "SahlWaveCF.riverRowingTripCard(",
                   "SahlWaveCF.vintageSewingButtonsBoard(",
                   "SahlWaveCF.morningYogaHallCard(",
                   "SahlWaveCF.stillLifeDrawingKitBoard(",
                   "SahlWaveCF.beachHandballCourtCard(",
                   "SahlWaveCF.ceilingFanCheckBoard(",
                   "SahlWaveCF.calligraphyOrnamentValue(",
                   "SahlWaveCF.normalizeIconRestorationStudioCode(",
                   "import com.sahl.runtime.SahlWaveCF;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة CF", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-cf-studio")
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
    for comp in ANDROID_CF_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال CF: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_سي_إف() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_أدوات_ترميم_مخطوطات([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_أدوات_ترميم_مخطوطات(6, 24)))
    ضيف(أجزاء, وصف_بند_أدوات_ترميم_مخطوطات(7, 24))
    ضيف(أجزاء, نص(فرق_صفحات_ترجمة(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_ترجمة(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_ترجمة(40, 34))
    ضيف(أجزاء, نص(تغير_صفاء_ذهن_تأمل_فجري(54, 90)))
    ضيف(أجزاء, مستوى_صفاء_ذهن_تأمل_فجر(92))
    ضيف(أجزاء, نص(متوسط_صفاء_ذهن_تأمل_فجري([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_خط_وزخرفة_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_خط_وزخرفة(7, 1)))
    ضيف(أجزاء, حالة_خط_وزخرفة_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_قائمة_دروس_صوتية_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_وصفة_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_صف_سجل_مصروفات_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_شريط_أدوات_رسم_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_مشغل_ترميم_أيقونات("123abc"))
    ضيف(أجزاء, نص(هل_رمز_مشغل_ترميم_أيقونات_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_مشغل_ترميم_أيقونات("XYZ987")))
    ضيف(أجزاء, وصف_طول_رف_مكتبة_أطفال_يدوي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_رف_مكتبة_أطفال(150)))
    ضيف(أجزاء, نص(حصص_قانون_شرقي_هادية_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_قانون_هادية(1600, 16)))
    ضيف(أجزاء, نص(أغراض_تخييم_جبلي_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة_تخييم_جبلي([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_قاعة_إلقاء_مسرحي(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_إلقاء(4, 90, 2)))
    ضيف(أجزاء, نص(رفوف_كتب_مصورة_باقية([{"رفوف": 6, "مرتبة": 4}, {"رفوف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_رفوف_كتب_مصورة([{"رفوف": 6, "مرتبة": 3}, {"رفوف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_تطريز_فلسطيني_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_تطريز_فلسطيني(1200, 24)))
    ضيف(أجزاء, نص(بكرات_خيط_صوف_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_بكرات_خيط_صوف([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_شمع_عطري_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_شمع_عطري(1800, 12)))
    ضيف(أجزاء, نص(أسماء_نجوم_باقية([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أسماء_نجوم([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_قارب_تجديف_نهري(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_قارب_تجديف(14, 260, 1200)))
    ضيف(أجزاء, نص(أزرار_خياطة_عتيقة_باقية([{"أزرار": 48, "مرتبة": 36}, {"أزرار": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أزرار_خياطة([{"أزرار": 48, "مرتبة": 24}, {"أزرار": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_قاعة_يوغا_جلسات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_مشارك_يوغا(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_رسم_طبيعة_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_رسم_طبيعة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_كرة_يد(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_ملعب_كرة_يد(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_مراوح_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_مروحة([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_سي_إف())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§واسع§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_سي_إف()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_سي_إف",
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
        print("  ✓ تطابق Java فعلي: دوال CF النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
