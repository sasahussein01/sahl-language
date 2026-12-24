#!/usr/bin/env python3
# اختبارات موجة BX (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف أبيات زجل شعبي ومؤشر انتباه حفظ خرائط مسائي
# وساعات عزف وتدوين، منتقيات عرض قائمة فصول كتاب جانبية
# واستدارة وحشوة صف قائمة مهام وحجم أيقونة تبويب سفلي، حقلا رمز
# مشغل زجاج معشق شكلي وطول طاولة قص قماش يدوي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس انتباه فعلي ولا تتبع عزف،
# ورمز مشغل الزجاج المعشق تنسيق شكلي، وطول الرف يدوي.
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
from sahl_lang.wave_bx_android import (
    ANDROID_BX_COMPONENTS, heater_check_next, heater_check_overdue,
    shelves_left, shelves_percent, seminar_share, seminar_total,
    shell_inlay_budget_share, shell_inlay_budget_label,
    shell_inlay_budget_total, evening_map_attention_average,
    evening_map_attention_gain, evening_map_attention_level,
    silk_thread_spools_missing, silk_thread_spools_percent,
    fabric_cutting_table_length_label, fabric_cutting_table_length_left,
    achievement_badge_radius_dp, is_valid_stained_glass_studio, hand_weaving_left,
    hand_weaving_price, stained_glass_studio_number, bottom_tab_icon_size_dp,
    stamps_left, stamps_percent, nile_sailboat_trip_balance,
    nile_sailboat_trip_total, folk_proverb_memorization_left,
    folk_proverb_memorization_percent, normalize_stained_glass_studio, shuttlecock_court_share,
    shuttlecock_court_total, oriental_oud_left, oriental_oud_price,
    task_list_row_padding_dp, playing_share, playing_notation_day_state,
    playing_notation_day_total, night_photography_kit_missing, night_photography_kit_percent,
    night_train_bag_missing, night_train_bag_percent_calc,
    book_chapter_list_width_dp, copper_engraving_left, copper_engraving_price,
    squash_hall_share, squash_hall_total, zajal_lines_diff,
    zajal_lines_direction, zajal_lines_percent)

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
    assert shell_inlay_budget_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert shell_inlay_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert shell_inlay_budget_share(6, 24) == 25
    assert shell_inlay_budget_share(30, 24) == 100
    assert shell_inlay_budget_label(10, 24) == "مهيمن"
    assert shell_inlay_budget_label(7, 24) == "كبير"
    assert shell_inlay_budget_label(4, 24) == "متوسط"
    assert shell_inlay_budget_label(2, 24) == "صغير"
    assert zajal_lines_diff(60, 72) == 12
    assert zajal_lines_percent(60, 72) == 20
    assert zajal_lines_percent(0, 10) == 100
    assert zajal_lines_percent(0, 0) == 0
    assert zajal_lines_direction(60, 72) == "فوق الهدف"
    assert zajal_lines_direction(40, 34) == "تحت الهدف"
    assert zajal_lines_direction(25, 25) == "مطابق"
    assert evening_map_attention_gain(54, 90) == 36
    assert evening_map_attention_level(92) == "ممتاز"
    assert evening_map_attention_level(80) == "جيد"
    assert evening_map_attention_level(60) == "متوسط"
    assert evening_map_attention_level(30) == "ضعيف"
    assert evening_map_attention_average([["أ", 40], ["ب", 80]]) == 60
    assert playing_notation_day_total(7, 1) == 8
    assert playing_share(7, 1) == 87.5
    assert playing_share(0, 0) == 0
    assert playing_notation_day_state(8.5, 1) == "طويل"
    assert playing_notation_day_state(7, 1) == "متوازن"
    assert playing_notation_day_state(6, 0.5) == "قصير"
    assert playing_notation_day_state(5, 0.5) == "قصير جداً"
    assert book_chapter_list_width_dp("مريحة") == 360
    assert book_chapter_list_width_dp("عملاقة") == -1
    assert achievement_badge_radius_dp("مستديرة") == 24
    assert task_list_row_padding_dp("واسعة") == 24
    assert bottom_tab_icon_size_dp("كبير") == 28
    assert normalize_stained_glass_studio("123abc") == "ABC123"
    assert normalize_stained_glass_studio("xyz-٩٨٧") == "XYZ987"
    assert normalize_stained_glass_studio("ABC12") == ""
    assert normalize_stained_glass_studio("AB1234") == ""
    assert is_valid_stained_glass_studio("ABC123")
    assert stained_glass_studio_number("XYZ987") == 987
    assert stained_glass_studio_number("غلط") == -1
    assert fabric_cutting_table_length_label(90) == "ضيق"
    assert fabric_cutting_table_length_label(120) == "متوازن"
    assert fabric_cutting_table_length_label(150) == "واسع"
    assert fabric_cutting_table_length_label(190) == "واسع جداً"
    assert fabric_cutting_table_length_label(70) == "غير محسوبة"
    assert fabric_cutting_table_length_label(220) == "غير محسوبة"
    assert fabric_cutting_table_length_left(100) == 40
    assert fabric_cutting_table_length_left(150) == -10
    assert copper_engraving_left(16, 5) == 11
    assert copper_engraving_price(1600, 16) == 100
    assert night_train_bag_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert night_train_bag_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert seminar_total(4, 90, 2) == 720
    assert seminar_share(4, 90, 2) == 360
    assert shelves_left(
        [{"رفوف": 6, "مرتبة": 4},
         {"رفوف": 4, "مرتبة": 2}]) == 4
    assert shelves_percent(
        [{"رفوف": 6, "مرتبة": 3},
         {"رفوف": 4, "مرتبة": 4}]) == 70
    assert hand_weaving_left(24, 7) == 17
    assert hand_weaving_price(1200, 24) == 50
    assert silk_thread_spools_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert silk_thread_spools_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert oriental_oud_left(12, 4) == 8
    assert oriental_oud_price(1800, 12) == 150
    assert folk_proverb_memorization_left(
        [{"أمثال": 32, "حفظت": 21},
         {"أمثال": 24, "حفظت": 9}]) == 26
    assert folk_proverb_memorization_percent(
        [{"أمثال": 32, "حفظت": 16},
         {"أمثال": 24, "حفظت": 24}]) == 71.4
    assert nile_sailboat_trip_total(14, 260) == 3640
    assert nile_sailboat_trip_balance(14, 260, 1200) == 2440
    assert stamps_left(
        [{"طوابع": 48, "مرتبة": 36},
         {"طوابع": 22, "مرتبة": 15}]) == 19
    assert stamps_percent(
        [{"طوابع": 48, "مرتبة": 24},
         {"طوابع": 22, "مرتبة": 22}]) == 65.7
    assert squash_hall_total(10, 380, 10, 150) == 5300
    assert squash_hall_share(10, 380, 10, 150) == 530
    assert night_photography_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert night_photography_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert shuttlecock_court_total(2, 240, 1) == 480
    assert shuttlecock_court_share(2, 240, 2) == 480
    assert heater_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert heater_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_BX_COMPONENTS) == 24
    assert len(set(ANDROID_BX_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_bk_android import ANDROID_BK_COMPONENTS
    from sahl_lang.wave_bn_android import ANDROID_BN_COMPONENTS
    assert not set(ANDROID_BX_COMPONENTS) & set(ANDROID_BK_COMPONENTS)
    assert not set(ANDROID_BX_COMPONENTS) & set(ANDROID_BN_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات BX", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_أدوات_تطعيم(مصروفات)["اسم"]
اطبع قيمة_ميزانية_أدوات_تطعيم(مصروفات)[1]["تراكمي"]
حدث_ميزانية_أدوات_تطعيم(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_أدوات_تطعيم(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_أبيات_زجل_شعبي([["زجل", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_زجل(صفحات)["اسم"]
اطبع قيمة_هدف_زجل(صفحات)[1]["اتجاه"]
متغير انتباه = رسم_مؤشر_انتباه_حفظ_خرائط_مسائي([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_انتباه_حفظ_خرائط_مسائي(انتباه)["مستوى"]
اطبع قيمة_انتباه_حفظ_خرائط_مسائي(انتباه)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_عزف_وتدوين_هادية([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_عزف_وتدوين_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_قائمة_فصول_كتاب_جانبية("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_قائمة_فصول(عرض_بطاقة, "مريحة")
اطبع عرض_قائمة_فصول_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_شارة_إنجاز_هادية("استدارة")
اطبع قيمة_استدارة_شارة_إنجاز(استدارة)
متغير حشوة = منتقي_حشوة_صف_قائمة_مهام("حشوة", "مريحة")
اطبع حشوة_صف_قائمة_مهام_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_تبويب_سفلي_هادية("أيقونة", "كبير")
عين_حجم_أيقونة_تبويب_سفلي(أيقونة, 0)
اطبع حجم_أيقونة_تبويب_سفلي_منتقي(أيقونة)
متغير نادي = حقل_رمز_مشغل_زجاج_معشق("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_مشغل_زجاج_معشق(نادي)
عين_رمز_مشغل_زجاج_معشق(نادي, "987xyz")
اطبع هل_رمز_مشغل_زجاج_معشق_صحيح(نادي)
متغير مكتب = حقل_طول_طاولة_قص_قماش_يدوي("مكتب", 120)
اطبع قيمة_طول_طاولة_قص_قماش(مكتب)["وصف"]
عين_طول_طاولة_قص_قماش(مكتب, 150)
اطبع وصف_طول_طاولة_قص_قماش_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "زجل", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "واسع"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود BX", _interp)


def _interp_cards_boards():
    out = run("""
متغير حفر_نحاس = بطاقة_حصص_حفر_نحاس_هادية("حفر نحاس", 16, 5, 1600)
احضر_حصة_حفر_نحاس_هادية(حفر_نحاس)
اطبع باقي_حفر_نحاس_هادي_بطاقة(حفر_نحاس)
متغير حقيبة = لوحة_تجهيز_حقيبة_رحلة_قطار_ليلي([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_رحلة_قطار_ليلي(حقيبة, "ماء", 1)
اطبع ناقص_حقيبة_رحلة_قطار_ليلي_لوحة(حقيبة)
متغير ندوات = بطاقة_استئجار_صالة_ندوات_صغيرة("صالة ندوات", 4, 90, 2)
اطبع بدل_جاهزية_صالة_ندوات(ندوات)
اطبع إجمالي_صالة_ندوات_بطاقة(ندوات)
متغير رفوف = لوحة_تنظيم_رفوف_بهارات_مطبخ([{"اسم": "إبر", "رفوف": 6, "مرتبة": 4}])
رتب_رف_بهارات_مطبخ(رفوف, "إبر", 1)
اطبع باقي_رفوف_بهارات_لوحة(رفوف)
متغير نسيج = بطاقة_ورش_نسيج_يدوي_هادية("نسيج يدوي", 24, 7, 1200)
احضر_ورشة_نسيج_يدوي(نسيج)
اطبع باقي_ورش_نسيج_يدوي_بطاقة(نسيج)
متغير ألوان = لوحة_جرد_بكرات_خيط_حرير([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_بكرة_خيط_حرير(ألوان, "أخضر", 1)
اطبع ناقص_بكرات_خيط_حرير_لوحة(ألوان)
متغير زجاج = بطاقة_دروس_عود_شرقي("زجاج", 12, 4, 1800)
احضر_درس_عود_شرقي(زجاج)
اطبع باقي_دروس_عود_شرقي_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_أمثال_شعبية_هادي([{"اسم": "مثل النيل", "أمثال": 16, "حفظت": 11}])
تقدم_مثل_شعبي(حفظ, "مثل النيل", 2)
اطبع باقي_أمثال_شعبية_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_مركب_شراعي_هادية("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_مركب_شراعي(قاعة)
اطبع باقي_مركب_شراعي_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_طوابع_بريدية_قديمة([{"اسم": "مدن", "طوابع": 36, "مرتبة": 27}])
رتب_طابع_بريدي_قديم(بطاقات, "مدن", 3)
اطبع باقي_طوابع_بريدية_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_صالة_اسكواش_هادية("مركب", 10, 380, 10, 150)
اطبع إجمالي_صالة_اسكواش_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_تصوير_ليلي([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_تصوير_ليلي(عدة, "أقلام", 1)
اطبع ناقص_عدة_تصوير_ليلي_لوحة(عدة)
متغير تنس = بطاقة_حجز_ملعب_بادمنتون("تنس", 2, 240, 1)
اطبع بدل_تأكيد_بادمنتون(تنس)
اطبع إجمالي_بادمنتون_بطاقة(تنس)
متغير سخانات = لوحة_فحص_سخانات_مياه_منزلية([{"اسم": "سخان", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_سخانات_لوحة(سخانات)
بدل_تم_فحص_سخان(سخانات, "سخان")
اطبع متأخرات_فحص_سخانات_لوحة(سخانات)
اطبع طول(مكونات_أندرويد_بي_إكس())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات BX وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_أبيات_زجل_شعبي([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_انتباه_حفظ_خرائط_مسائي([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_عزف_وتدوين_هادية([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_قائمة_فصول_كتاب_جانبية("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_مشغل_زجاج_معشق("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_طاولة_قص_قماش_يدوي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_صالة_ندوات_صغيرة("صالة ندوات", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_ملعب_بادمنتون("تنس", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_مركب_شراعي_هادية("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_صالة_اسكواش_هادية("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_حقيبة_رحلة_قطار_ليلي([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_أدوات_تطعيم(5)', "محتاجة مكون")
check("أخطاء: بيانات BX غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_انتباه_حفظ_خرائط_مسائي([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_تبويب_سفلي_هادية("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_مشغل_زجاج_معشق("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_مركب_شراعي_هادية("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات BX الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = shell_inlay_budget_cost_chart([["metro", 8], ["taxi", 6]])
اطبع shell_inlay_budget_biggest(day)["اسم"]
متغير playing = playing_notation_chart([["sat", 7, 1]])
اطبع playing_notation_peak_day(playing)["مجموع"]
اطبع normalize_stained_glass_studio_code("123abc")
اطبع fabric_cutting_table_length_label(150)
اطبع book_chapter_list_width_dp("مريحة")
متغير bag = night_train_bag_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع night_train_bag_missing_of(bag)
اطبع طول(android_bx_components())
""")
    for needle in ("metro", "8", "ABC123", "واسع", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء BX المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات BX" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_أبيات_زجل_شعبي([["زجل", 60, 72]])
        متغير انتباه = رسم_مؤشر_انتباه_حفظ_خرائط_مسائي([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_عزف_وتدوين_هادية([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_قائمة_فصول_كتاب_جانبية("عرض")
        متغير استدارة = منتقي_استدارة_شارة_إنجاز_هادية("استدارة")
        متغير حشوة = منتقي_حشوة_صف_قائمة_مهام("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_تبويب_سفلي_هادية("أيقونة")
        متغير نادي = حقل_رمز_مشغل_زجاج_معشق("نادي", "ABC123")
        متغير مكتب = حقل_طول_طاولة_قص_قماش_يدوي("مكتب", 120)
        متغير حفر_نحاس = بطاقة_حصص_حفر_نحاس_هادية("حفر نحاس", 16, 5)
        متغير حقيبة = لوحة_تجهيز_حقيبة_رحلة_قطار_ليلي(["ماء"])
        متغير ندوات = بطاقة_استئجار_صالة_ندوات_صغيرة("صالة ندوات", 4, 90)
        متغير رفوف = لوحة_تنظيم_رفوف_بهارات_مطبخ(["إبر"])
        متغير نسيج = بطاقة_ورش_نسيج_يدوي_هادية("نسيج يدوي", 24, 7)
        متغير ألوان = لوحة_جرد_بكرات_خيط_حرير(["أخضر"])
        متغير زجاج = بطاقة_دروس_عود_شرقي("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_أمثال_شعبية_هادي(["مثل النيل"])
        متغير قاعة = بطاقة_رحلة_مركب_شراعي_هادية("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_طوابع_بريدية_قديمة(["مدن"])
        متغير مركب = بطاقة_حجز_صالة_اسكواش_هادية("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_تصوير_ليلي(["أقلام"])
        متغير تنس = بطاقة_حجز_ملعب_بادمنتون("تنس", 2, 240)
        متغير سخانات = لوحة_فحص_سخانات_مياه_منزلية(["سخان"])
        اطبع(قيمة_عزف_وتدوين_يوم(قراءة))
        اطبع(نظف_رمز_مشغل_زجاج_معشق("ABC123"))
        اطبع(طول(مكونات_أندرويد_بي_إكس()))
    }
}
""")
    for needle in ("SahlWaveBX.shellInlayBudgetCostChart(",
                   "SahlWaveBX.zajalGoalChart(",
                   "SahlWaveBX.eveningMapAttentionChart(",
                   "SahlWaveBX.playingNotationChart(",
                   "SahlWaveBX.bookChapterListWidthPicker(",
                   "SahlWaveBX.achievementBadgeRadiusPicker(",
                   "SahlWaveBX.taskListRowPaddingPicker(",
                   "SahlWaveBX.bottomTabIconSizePicker(",
                   "SahlWaveBX.stainedGlassStudioCodeInput(",
                   "SahlWaveBX.fabricCuttingTableLengthInput(",
                   "SahlWaveBX.copper_engravingCard(",
                   "SahlWaveBX.nightTrainBagBoard(",
                   "SahlWaveBX.seminarHallCard(",
                   "SahlWaveBX.spiceShelvesBoard(",
                   "SahlWaveBX.handWeavingLessonsCard(",
                   "SahlWaveBX.silkThreadSpoolsBoard(",
                   "SahlWaveBX.orientalOudWorkshopCard(",
                   "SahlWaveBX.folkProverbMemorizationBoard(",
                   "SahlWaveBX.nileSailboatTripCard(",
                   "SahlWaveBX.postageStampsBoard(",
                   "SahlWaveBX.squashHallCard(",
                   "SahlWaveBX.nightPhotographyKitBoard(",
                   "SahlWaveBX.shuttlecockCourtCourtCard(",
                   "SahlWaveBX.waterHeaterCheckBoard(",
                   "SahlWaveBX.playingNotationValue(",
                   "SahlWaveBX.normalizeStainedGlassStudioCode(",
                   "import com.sahl.runtime.SahlWaveBX;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة BX", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-bx-studio")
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
    for comp in ANDROID_BX_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال BX: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_بي_إكس() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_أدوات_تطعيم([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_أدوات_تطعيم(6, 24)))
    ضيف(أجزاء, وصف_بند_أدوات_تطعيم(7, 24))
    ضيف(أجزاء, نص(فرق_أبيات_زجل(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_زجل(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_زجل(40, 34))
    ضيف(أجزاء, نص(تغير_انتباه_حفظ_خرائط_مسائي(54, 90)))
    ضيف(أجزاء, مستوى_انتباه_حفظ_خرائط_مسا(92))
    ضيف(أجزاء, نص(متوسط_انتباه_حفظ_خرائط_مسائي([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_عزف_وتدوين_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_عزف(7, 1)))
    ضيف(أجزاء, حالة_عزف_وتدوين_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_قائمة_فصول_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_شارة_إنجاز_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_صف_قائمة_مهام_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_تبويب_سفلي_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_مشغل_زجاج_معشق("123abc"))
    ضيف(أجزاء, نص(هل_رمز_مشغل_زجاج_معشق_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_مشغل_زجاج_معشق("XYZ987")))
    ضيف(أجزاء, وصف_طول_طاولة_قص_قماش_يدوي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_طاولة_قص_قماش(150)))
    ضيف(أجزاء, نص(حصص_حفر_نحاس_هادية_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_حفر_هادية(1600, 16)))
    ضيف(أجزاء, نص(أغراض_رحلة_قطار_ليلي_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة_رحلة_قطار_ليلي([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_صالة_ندوات_صغيرة(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_صالة_ندوات(4, 90, 2)))
    ضيف(أجزاء, نص(رفوف_بهارات_باقية([{"رفوف": 6, "مرتبة": 4}, {"رفوف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_رفوف_بهارات([{"رفوف": 6, "مرتبة": 3}, {"رفوف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_نسيج_يدوي_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_نسيج_يدوي(1200, 24)))
    ضيف(أجزاء, نص(بكرات_خيط_حرير_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_بكرات_خيط_حرير([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(دروس_عود_شرقي_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_درس_عود_شرقي(1800, 12)))
    ضيف(أجزاء, نص(أمثال_شعبية_باقية([{"أمثال": 32, "حفظت": 21}, {"أمثال": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_أمثال_شعبية_هادي([{"أمثال": 32, "حفظت": 16}, {"أمثال": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_مركب_شراعي_هادي(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_مركب_شراعي(14, 260, 1200)))
    ضيف(أجزاء, نص(طوابع_بريدية_قديمة_باقية([{"طوابع": 48, "مرتبة": 36}, {"طوابع": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_طوابع_بريدية([{"طوابع": 48, "مرتبة": 24}, {"طوابع": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_صالة_اسكواش_جولات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_لاعب_اسكواش(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_تصوير_ليلي_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_تصوير_ليلي([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_بادمنتون(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_ملعب_بادمنتون(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_سخانات_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_سخان([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_بي_إكس())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§واسع§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_بي_إكس()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_بي_إكس",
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
        print("  ✓ تطابق Java فعلي: دوال BX النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
