#!/usr/bin/env python3
# اختبارات موجة BS (أندرويد وتصميم): ميزانية أدوات رسم
# زيتي وهدف صفحات قراءة رواية ومؤشر تركيز برمجة صباحي
# وساعات قراءة وكتابة، منتقيات عرض لوحة محتوى جانبية
# واستدارة وحشوة بطاقة محتوى وحجم أيقونة بطاقة، حقلا رمز
# ورشة نجارة شكلي وطول رف أحذية يدوي، وبطاقات ولوحات.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس تركيز فعلي ولا تتبع قراءة،
# ورمز ورشة النجارة تنسيق شكلي، وطول الرف يدوي.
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
from sahl_lang.wave_bs_android import (
    ANDROID_BS_COMPONENTS, ac_check_next, ac_check_overdue,
    drawers_left, drawers_percent, theatre_share, theatre_total,
    oil_paint_budget_share, oil_paint_budget_label,
    oil_paint_budget_total, morning_coding_focus_average,
    morning_coding_focus_gain, morning_coding_focus_level,
    watercolor_paints_missing, watercolor_paints_percent,
    shoe_rack_length_label, shoe_rack_length_left,
    content_card_radius_dp, is_valid_carpentry_workshop, pottery_left,
    pottery_price, carpentry_workshop_number, card_icon_size_dp,
    coins_left, coins_percent, balloon_trip_balance,
    balloon_trip_total, poem_memorization_left,
    poem_memorization_percent, normalize_carpentry_workshop, table_tennis_share,
    table_tennis_total, classic_guitar_left, classic_guitar_price,
    content_card_padding_dp, reading_reading_share, reading_writing_day_state,
    reading_writing_day_total, field_painting_kit_missing, field_painting_kit_percent,
    sea_trip_bag_missing, sea_trip_bag_percent_calc,
    side_content_panel_width_dp, calligraphy_left, calligraphy_price,
    billiard_hall_share, billiard_hall_total, novel_pages_diff,
    novel_pages_direction, novel_pages_percent)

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
    assert oil_paint_budget_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert oil_paint_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert oil_paint_budget_share(6, 24) == 25
    assert oil_paint_budget_share(30, 24) == 100
    assert oil_paint_budget_label(10, 24) == "مهيمن"
    assert oil_paint_budget_label(7, 24) == "كبير"
    assert oil_paint_budget_label(4, 24) == "متوسط"
    assert oil_paint_budget_label(2, 24) == "صغير"
    assert novel_pages_diff(60, 72) == 12
    assert novel_pages_percent(60, 72) == 20
    assert novel_pages_percent(0, 10) == 100
    assert novel_pages_percent(0, 0) == 0
    assert novel_pages_direction(60, 72) == "فوق الهدف"
    assert novel_pages_direction(40, 34) == "تحت الهدف"
    assert novel_pages_direction(25, 25) == "مطابق"
    assert morning_coding_focus_gain(54, 90) == 36
    assert morning_coding_focus_level(92) == "ممتاز"
    assert morning_coding_focus_level(80) == "جيد"
    assert morning_coding_focus_level(60) == "متوسط"
    assert morning_coding_focus_level(30) == "ضعيف"
    assert morning_coding_focus_average([["أ", 40], ["ب", 80]]) == 60
    assert reading_writing_day_total(7, 1) == 8
    assert reading_reading_share(7, 1) == 87.5
    assert reading_reading_share(0, 0) == 0
    assert reading_writing_day_state(8.5, 1) == "طويل"
    assert reading_writing_day_state(7, 1) == "متوازن"
    assert reading_writing_day_state(6, 0.5) == "قصير"
    assert reading_writing_day_state(5, 0.5) == "قصير جداً"
    assert side_content_panel_width_dp("مريحة") == 360
    assert side_content_panel_width_dp("عملاقة") == -1
    assert content_card_radius_dp("مستديرة") == 24
    assert content_card_padding_dp("واسعة") == 24
    assert card_icon_size_dp("كبير") == 28
    assert normalize_carpentry_workshop("123abc") == "ABC123"
    assert normalize_carpentry_workshop("xyz-٩٨٧") == "XYZ987"
    assert normalize_carpentry_workshop("ABC12") == ""
    assert normalize_carpentry_workshop("AB1234") == ""
    assert is_valid_carpentry_workshop("ABC123")
    assert carpentry_workshop_number("XYZ987") == 987
    assert carpentry_workshop_number("غلط") == -1
    assert shoe_rack_length_label(90) == "ضيق"
    assert shoe_rack_length_label(120) == "متوازن"
    assert shoe_rack_length_label(150) == "واسع"
    assert shoe_rack_length_label(190) == "واسع جداً"
    assert shoe_rack_length_label(70) == "غير محسوبة"
    assert shoe_rack_length_label(220) == "غير محسوبة"
    assert shoe_rack_length_left(100) == 40
    assert shoe_rack_length_left(150) == -10
    assert calligraphy_left(16, 5) == 11
    assert calligraphy_price(1600, 16) == 100
    assert sea_trip_bag_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert sea_trip_bag_percent_calc(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert theatre_total(4, 90, 2) == 720
    assert theatre_share(4, 90, 2) == 360
    assert drawers_left(
        [{"أدراج": 6, "مرتبة": 4},
         {"أدراج": 4, "مرتبة": 2}]) == 4
    assert drawers_percent(
        [{"أدراج": 6, "مرتبة": 3},
         {"أدراج": 4, "مرتبة": 4}]) == 70
    assert pottery_left(24, 7) == 17
    assert pottery_price(1200, 24) == 50
    assert watercolor_paints_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert watercolor_paints_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert classic_guitar_left(12, 4) == 8
    assert classic_guitar_price(1800, 12) == 150
    assert poem_memorization_left(
        [{"أبيات": 32, "حفظت": 21},
         {"أبيات": 24, "حفظت": 9}]) == 26
    assert poem_memorization_percent(
        [{"أبيات": 32, "حفظت": 16},
         {"أبيات": 24, "حفظت": 24}]) == 71.4
    assert balloon_trip_total(14, 260) == 3640
    assert balloon_trip_balance(14, 260, 1200) == 2440
    assert coins_left(
        [{"عملات": 48, "مرتبة": 36},
         {"عملات": 22, "مرتبة": 15}]) == 19
    assert coins_percent(
        [{"عملات": 48, "مرتبة": 24},
         {"عملات": 22, "مرتبة": 22}]) == 65.7
    assert billiard_hall_total(10, 380, 10, 150) == 5300
    assert billiard_hall_share(10, 380, 10, 150) == 530
    assert field_painting_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert field_painting_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert table_tennis_total(2, 240, 1) == 480
    assert table_tennis_share(2, 240, 2) == 480
    assert ac_check_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert ac_check_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_BS_COMPONENTS) == 24
    assert len(set(ANDROID_BS_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_bk_android import ANDROID_BK_COMPONENTS
    from sahl_lang.wave_bn_android import ANDROID_BN_COMPONENTS
    assert not set(ANDROID_BS_COMPONENTS) & set(ANDROID_BK_COMPONENTS)
    assert not set(ANDROID_BS_COMPONENTS) & set(ANDROID_BN_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات BS", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_ميزانية_أدوات_رسم_زيتي([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_أدوات_رسم(مصروفات)["اسم"]
اطبع قيمة_ميزانية_أدوات_رسم(مصروفات)[1]["تراكمي"]
حدث_ميزانية_أدوات_رسم(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_أدوات_رسم(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_صفحات_قراءة_رواية([["رواية", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_رواية(صفحات)["اسم"]
اطبع قيمة_هدف_رواية(صفحات)[1]["اتجاه"]
متغير تركيز = رسم_مؤشر_تركيز_برمجة_صباحي([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_تركيز_برمجة_صباحي(تركيز)["مستوى"]
اطبع قيمة_تركيز_برمجة_صباحي(تركيز)[1]["تغير_عن_أول"]
متغير قراءة = رسم_ساعات_قراءة_وكتابة_هادية([["السبت", 7, 1], ["الأحد", 6.5, 0.5]])
اطبع أعلى_قراءة_وكتابة_يوم(قراءة)["اسم"]
متغير عرض_بطاقة = منتقي_عرض_لوحة_محتوى_جانبية("عرض", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_عرض_لوحة_محتوى(عرض_بطاقة, "مريحة")
اطبع عرض_لوحة_محتوى_منتقي(عرض_بطاقة)
متغير استدارة = منتقي_استدارة_بطاقة_محتوى_هادية("استدارة")
اطبع قيمة_استدارة_بطاقة_محتوى(استدارة)
متغير حشوة = منتقي_حشوة_بطاقة_محتوى("حشوة", "مريحة")
اطبع حشوة_بطاقة_محتوى_منتقي(حشوة)
متغير أيقونة = منتقي_حجم_أيقونة_بطاقة_هادية("أيقونة", "كبير")
عين_حجم_أيقونة_بطاقة(أيقونة, 0)
اطبع حجم_أيقونة_بطاقة_منتقي(أيقونة)
متغير نادي = حقل_رمز_ورشة_نجارة("نادي", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_ورشة_نجارة(نادي)
عين_رمز_ورشة_نجارة(نادي, "987xyz")
اطبع هل_رمز_ورشة_نجارة_صحيح(نادي)
متغير مكتب = حقل_طول_رف_أحذية_يدوي("مكتب", 120)
اطبع قيمة_طول_رف_أحذية(مكتب)["وصف"]
عين_طول_رف_أحذية(مكتب, 150)
اطبع وصف_طول_رف_أحذية_حقل(مكتب)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "رواية", "تحت الهدف",
                   "ممتاز", "36", "السبت", "360", "متوازنة", "20",
                   "20", "ABC123", "صح", "واسع"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود BS", _interp)


def _interp_cards_boards():
    out = run("""
متغير خط_عربي = بطاقة_حصص_خط_عربي_هادية("خط عربي", 16, 5, 1600)
احضر_حصة_خط_عربي_هادية(خط_عربي)
اطبع باقي_خط_عربي_هادي_بطاقة(خط_عربي)
متغير حقيبة = لوحة_تجهيز_حقيبة_رحلة_بحرية([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_رحلة_بحرية(حقيبة, "ماء", 1)
اطبع ناقص_حقيبة_رحلة_بحرية_لوحة(حقيبة)
متغير مسرح = بطاقة_استئجار_مسرح_صغير("مسرح", 4, 90, 2)
اطبع بدل_جاهزية_مسرح_صغير(مسرح)
اطبع إجمالي_مسرح_صغير_بطاقة(مسرح)
متغير أدراج = لوحة_تنظيم_أدراج_أدوات_خياطة([{"اسم": "إبر", "أدراج": 6, "مرتبة": 4}])
رتب_درج_أدوات_خياطة(أدراج, "إبر", 1)
اطبع باقي_أدراج_خياطة_لوحة(أدراج)
متغير فخار = بطاقة_ورش_فخار_هادية("فخار", 24, 7, 1200)
احضر_ورشة_فخار(فخار)
اطبع باقي_ورش_فخار_بطاقة(فخار)
متغير ألوان = لوحة_جرد_ألوان_مائية([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_لون_مائي(ألوان, "أخضر", 1)
اطبع ناقص_ألوان_مائية_لوحة(ألوان)
متغير زجاج = بطاقة_دروس_جيتار_كلاسيك("زجاج", 12, 4, 1800)
احضر_درس_جيتار(زجاج)
اطبع باقي_دروس_جيتار_بطاقة(زجاج)
متغير حفظ = لوحة_متابعة_حفظ_قصائد_هادي([{"اسم": "قصيدة النيل", "أبيات": 16, "حفظت": 11}])
تقدم_بيت_قصيدة(حفظ, "قصيدة النيل", 2)
اطبع باقي_أبيات_قصائد_لوحة(حفظ)
متغير قاعة = بطاقة_رحلة_منطاد_هادية("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_منطاد(قاعة)
اطبع باقي_منطاد_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_عملات_قديمة([{"اسم": "مدن", "عملات": 36, "مرتبة": 27}])
رتب_عملة_قديمة(بطاقات, "مدن", 3)
اطبع باقي_عملات_لوحة(بطاقات)
متغير مركب = بطاقة_حجز_صالة_بلياردو_هادية("مركب", 10, 380, 10, 150)
اطبع إجمالي_صالة_بلياردو_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_رسم_ميداني([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_رسم_ميداني(عدة, "أقلام", 1)
اطبع ناقص_عدة_رسم_ميداني_لوحة(عدة)
متغير تنس = بطاقة_حجز_صالة_تنس_طاولة("تنس", 2, 240, 1)
اطبع بدل_تأكيد_تنس_طاولة(تنس)
اطبع إجمالي_تنس_طاولة_بطاقة(تنس)
متغير مكيفات = لوحة_فحص_مكيفات_منزلية([{"اسم": "مكيف", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_مكيفات_لوحة(مكيفات)
بدل_تم_فحص_مكيف(مكيفات, "مكيف")
اطبع متأخرات_فحص_مكيفات_لوحة(مكيفات)
اطبع طول(مكونات_أندرويد_بي_إس())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات BS وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_أدوات_رسم_زيتي([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_ميزانية_أدوات_رسم_زيتي([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_ميزانية_أدوات_رسم_زيتي([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_صفحات_قراءة_رواية([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_تركيز_برمجة_صباحي([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_ساعات_قراءة_وكتابة_هادية([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_عرض_لوحة_محتوى_جانبية("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_ورشة_نجارة("نادي", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_رف_أحذية_يدوي("مكتب", 70)',
                 "80..200")
    expect_error('متغير س = بطاقة_استئجار_مسرح_صغير("مسرح", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_صالة_تنس_طاولة("تنس", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_رحلة_منطاد_هادية("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_حجز_صالة_بلياردو_هادية("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_حقيبة_رحلة_بحرية([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_ميزانية_أدوات_رسم(5)', "محتاجة مكون")
check("أخطاء: بيانات BS غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_تركيز_برمجة_صباحي([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_بطاقة_هادية("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_ورشة_نجارة("نادي", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_منطاد_هادية("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات BS الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = oil_paint_budget_cost_chart([["metro", 8], ["taxi", 6]])
اطبع oil_paint_budget_biggest(day)["اسم"]
متغير reading = reading_writing_chart([["sat", 7, 1]])
اطبع reading_writing_peak_day(reading)["مجموع"]
اطبع normalize_carpentry_workshop_code("123abc")
اطبع shoe_rack_length_label(150)
اطبع side_content_panel_width_dp("مريحة")
متغير bag = sea_trip_bag_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع sea_trip_bag_missing_of(bag)
اطبع طول(android_bs_components())
""")
    for needle in ("metro", "8", "ABC123", "واسع", "360",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء BS المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات BS" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_ميزانية_أدوات_رسم_زيتي([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_صفحات_قراءة_رواية([["رواية", 60, 72]])
        متغير تركيز = رسم_مؤشر_تركيز_برمجة_صباحي([["أ", 54], ["ب", 90]])
        متغير قراءة = رسم_ساعات_قراءة_وكتابة_هادية([["السبت", 7, 1]])
        متغير عرض_بطاقة = منتقي_عرض_لوحة_محتوى_جانبية("عرض")
        متغير استدارة = منتقي_استدارة_بطاقة_محتوى_هادية("استدارة")
        متغير حشوة = منتقي_حشوة_بطاقة_محتوى("حشوة")
        متغير أيقونة = منتقي_حجم_أيقونة_بطاقة_هادية("أيقونة")
        متغير نادي = حقل_رمز_ورشة_نجارة("نادي", "ABC123")
        متغير مكتب = حقل_طول_رف_أحذية_يدوي("مكتب", 120)
        متغير خط_عربي = بطاقة_حصص_خط_عربي_هادية("خط عربي", 16, 5)
        متغير حقيبة = لوحة_تجهيز_حقيبة_رحلة_بحرية(["ماء"])
        متغير مسرح = بطاقة_استئجار_مسرح_صغير("مسرح", 4, 90)
        متغير أدراج = لوحة_تنظيم_أدراج_أدوات_خياطة(["إبر"])
        متغير فخار = بطاقة_ورش_فخار_هادية("فخار", 24, 7)
        متغير ألوان = لوحة_جرد_ألوان_مائية(["أخضر"])
        متغير زجاج = بطاقة_دروس_جيتار_كلاسيك("زجاج", 12, 4)
        متغير حفظ = لوحة_متابعة_حفظ_قصائد_هادي(["قصيدة النيل"])
        متغير قاعة = بطاقة_رحلة_منطاد_هادية("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_عملات_قديمة(["مدن"])
        متغير مركب = بطاقة_حجز_صالة_بلياردو_هادية("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_رسم_ميداني(["أقلام"])
        متغير تنس = بطاقة_حجز_صالة_تنس_طاولة("تنس", 2, 240)
        متغير مكيفات = لوحة_فحص_مكيفات_منزلية(["مكيف"])
        اطبع(قيمة_قراءة_وكتابة_يوم(قراءة))
        اطبع(نظف_رمز_ورشة_نجارة("ABC123"))
        اطبع(طول(مكونات_أندرويد_بي_إس()))
    }
}
""")
    for needle in ("SahlWaveBS.oilPaintBudgetCostChart(",
                   "SahlWaveBS.novelReadingGoalChart(",
                   "SahlWaveBS.morningCodingFocusChart(",
                   "SahlWaveBS.readingWritingChart(",
                   "SahlWaveBS.sideContentPanelWidthPicker(",
                   "SahlWaveBS.contentCardRadiusPicker(",
                   "SahlWaveBS.contentCardPaddingPicker(",
                   "SahlWaveBS.cardIconSizePicker(",
                   "SahlWaveBS.carpentryWorkshopCodeInput(",
                   "SahlWaveBS.shoeRackLengthInput(",
                   "SahlWaveBS.calligraphyCard(",
                   "SahlWaveBS.seaTripBagBoard(",
                   "SahlWaveBS.smallTheatreCard(",
                   "SahlWaveBS.sewingDrawersBoard(",
                   "SahlWaveBS.potteryLessonsCard(",
                   "SahlWaveBS.watercolorPaintsBoard(",
                   "SahlWaveBS.classicGuitarWorkshopCard(",
                   "SahlWaveBS.poemMemorizationBoard(",
                   "SahlWaveBS.balloonTripCard(",
                   "SahlWaveBS.oldCoinsBoard(",
                   "SahlWaveBS.billiardHallCard(",
                   "SahlWaveBS.fieldPaintingKitBoard(",
                   "SahlWaveBS.tableTennisCourtCard(",
                   "SahlWaveBS.homeAcCheckBoard(",
                   "SahlWaveBS.readingWritingValue(",
                   "SahlWaveBS.normalizeCarpentryWorkshopCode(",
                   "import com.sahl.runtime.SahlWaveBS;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة BS", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-bs-studio")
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
    for comp in ANDROID_BS_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال BS: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_بي_إس() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_أدوات_رسم([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_أدوات_رسم(6, 24)))
    ضيف(أجزاء, وصف_بند_أدوات_رسم(7, 24))
    ضيف(أجزاء, نص(فرق_صفحات_رواية(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_رواية(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_رواية(40, 34))
    ضيف(أجزاء, نص(تغير_تركيز_برمجة_صباحي(54, 90)))
    ضيف(أجزاء, مستوى_تركيز_برمجة_صباح(92))
    ضيف(أجزاء, نص(متوسط_تركيز_برمجة_صباحي([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_قراءة_وكتابة_يوم(7, 1)))
    ضيف(أجزاء, نص(حصة_قراءة(7, 1)))
    ضيف(أجزاء, حالة_قراءة_وكتابة_يوم(7, 1))
    ضيف(أجزاء, نص(عرض_لوحة_محتوى_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_محتوى_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_بطاقة_محتوى_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_بطاقة_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_ورشة_نجارة("123abc"))
    ضيف(أجزاء, نص(هل_رمز_ورشة_نجارة_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_ورشة_نجارة("XYZ987")))
    ضيف(أجزاء, وصف_طول_رف_أحذية_يدوي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_رف_أحذية(150)))
    ضيف(أجزاء, نص(حصص_خط_عربي_هادية_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_خط_هادية(1600, 16)))
    ضيف(أجزاء, نص(أغراض_رحلة_بحرية_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة_رحلة_بحرية([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_مسرح_صغير(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_مسرح(4, 90, 2)))
    ضيف(أجزاء, نص(أدراج_خياطة_باقية([{"أدراج": 6, "مرتبة": 4}, {"أدراج": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أدراج_خياطة([{"أدراج": 6, "مرتبة": 3}, {"أدراج": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(ورش_فخار_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_ورشة_فخار(1200, 24)))
    ضيف(أجزاء, نص(ألوان_مائية_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_ألوان_مائية([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(دروس_جيتار_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_درس_جيتار(1800, 12)))
    ضيف(أجزاء, نص(أبيات_قصائد_باقية([{"أبيات": 32, "حفظت": 21}, {"أبيات": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_قصائد_هادي([{"أبيات": 32, "حفظت": 16}, {"أبيات": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_منطاد_هادي(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_منطاد(14, 260, 1200)))
    ضيف(أجزاء, نص(عملات_قديمة_باقية([{"عملات": 48, "مرتبة": 36}, {"عملات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_عملات([{"عملات": 48, "مرتبة": 24}, {"عملات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_صالة_بلياردو_جولات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_لاعب_بلياردو(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_رسم_ميداني_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_رسم_ميداني([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_تنس_طاولة(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_طاولة_تنس_طاولة(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_مكيفات_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_مكيف([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_بي_إس())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§8§87.5§"
            "متوازن§360§24§20§28§ABC123§صح§987§واسع§-10§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_بي_إس()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_بي_إس",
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
        print("  ✓ تطابق Java فعلي: دوال BS النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
