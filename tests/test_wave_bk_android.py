#!/usr/bin/env python3
# اختبارات موجة BK (أندرويد وتصميم): مصروفات مواصلات
# شهرية وهدف صفحات قراءة أسبوعية ومؤشر تركيز صباحي
# وخطوات نهار ومساء، منتقيات ارتفاع شريط تنقل سفلي
# وسمك حد بطاقة ومسافة أقسام رأسية وحجم عنوان صفحة،
# حقلا رمز مكتبة حي شكلي وطول رف كتب يدوي، وبطاقات
# ولوحات. حدود: المفسر حالة ومعاينة؛ الرسم والصور في
# APK، والبيانات المعطاة مش خدمات حقيقية ولا قياس تركيز
# فعلي ولا تتبع لياقة، ورمز المكتبة تنسيق شكلي، وطول
# الرف يدوي. غير مختبر على Galaxy A72 الحقيقي.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_bk_android import (
    ANDROID_BK_COMPONENTS, battery_next, battery_overdue,
    drawers_left, drawers_percent, bike_share, bike_total,
    transport_share, transport_spending_label,
    transport_spending_total, morning_focus_average,
    morning_focus_gain, morning_focus_level,
    painting_colors_missing, painting_colors_percent,
    bookshelf_length_label, bookshelf_length_left,
    card_border_thickness_dp, is_valid_library, oud_left,
    oud_price, library_number, page_title_size_dp,
    postcard_left, postcard_percent, meeting_room_balance,
    meeting_room_total, pronunciation_left,
    pronunciation_percent, normalize_library, badminton_share,
    badminton_total, stained_glass_left, stained_glass_price,
    section_vertical_gap_dp, steps_day_share, steps_day_state,
    steps_day_total, sketch_kit_missing, sketch_kit_percent,
    desert_trip_missing, desert_trip_percent,
    bottom_nav_height_dp, yoga_left, yoga_price,
    nile_boat_share, nile_boat_total, reading_pages_diff,
    reading_pages_direction, reading_pages_percent)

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
    assert transport_spending_total([["مترو", 8], ["تاكسي", 6]]) == 14
    assert transport_spending_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert transport_share(6, 24) == 25
    assert transport_share(30, 24) == 100
    assert transport_spending_label(10, 24) == "مهيمن"
    assert transport_spending_label(7, 24) == "كبير"
    assert transport_spending_label(4, 24) == "متوسط"
    assert transport_spending_label(2, 24) == "صغير"
    assert reading_pages_diff(60, 72) == 12
    assert reading_pages_percent(60, 72) == 20
    assert reading_pages_percent(0, 10) == 100
    assert reading_pages_percent(0, 0) == 0
    assert reading_pages_direction(60, 72) == "فوق الهدف"
    assert reading_pages_direction(40, 34) == "تحت الهدف"
    assert reading_pages_direction(25, 25) == "مطابق"
    assert morning_focus_gain(54, 90) == 36
    assert morning_focus_level(92) == "ممتاز"
    assert morning_focus_level(80) == "جيد"
    assert morning_focus_level(60) == "متوسط"
    assert morning_focus_level(30) == "ضعيف"
    assert morning_focus_average([["أ", 40], ["ب", 80]]) == 60
    assert steps_day_total(4200, 2600) == 6800
    assert steps_day_share(4200, 2600) == 61.8
    assert steps_day_share(0, 0) == 0
    assert steps_day_state(6100, 4900) == "مرتفع"
    assert steps_day_state(4200, 2600) == "متوسط مرتفع"
    assert steps_day_state(2200, 1600) == "متوازن"
    assert steps_day_state(900, 700) == "منخفض"
    assert bottom_nav_height_dp("مريحة") == 72
    assert bottom_nav_height_dp("عملاقة") == -1
    assert card_border_thickness_dp("سميك") == 3
    assert section_vertical_gap_dp("مريحة") == 20
    assert page_title_size_dp("كبير") == 26
    assert normalize_library("123abc") == "ABC123"
    assert normalize_library("xyz-٩٨٧") == "XYZ987"
    assert normalize_library("ABC12") == ""
    assert normalize_library("AB1234") == ""
    assert is_valid_library("ABC123")
    assert library_number("XYZ987") == 987
    assert library_number("غلط") == -1
    assert bookshelf_length_label(60) == "قصير"
    assert bookshelf_length_label(120) == "متوازن"
    assert bookshelf_length_label(150) == "طويل"
    assert bookshelf_length_label(220) == "طويل جداً"
    assert bookshelf_length_label(30) == "غير محسوبة"
    assert bookshelf_length_label(260) == "غير محسوبة"
    assert bookshelf_length_left(100) == 20
    assert bookshelf_length_left(150) == -30
    assert yoga_left(16, 5) == 11
    assert yoga_price(1600, 16) == 100
    assert desert_trip_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert desert_trip_percent(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert bike_total(4, 90, 2) == 720
    assert bike_share(4, 90, 2) == 360
    assert drawers_left(
        [{"أدراج": 6, "مرتبة": 4},
         {"أدراج": 4, "مرتبة": 2}]) == 4
    assert drawers_percent(
        [{"أدراج": 6, "مرتبة": 3},
         {"أدراج": 4, "مرتبة": 4}]) == 70
    assert oud_left(24, 7) == 17
    assert oud_price(1200, 24) == 50
    assert painting_colors_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert painting_colors_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert stained_glass_left(12, 4) == 8
    assert stained_glass_price(1800, 12) == 150
    assert pronunciation_left(
        [{"كلمات": 32, "أتقنت": 21},
         {"كلمات": 24, "أتقنت": 9}]) == 26
    assert pronunciation_percent(
        [{"كلمات": 32, "أتقنت": 16},
         {"كلمات": 24, "أتقنت": 24}]) == 71.4
    assert meeting_room_total(14, 260) == 3640
    assert meeting_room_balance(14, 260, 1200) == 2440
    assert postcard_left(
        [{"بطاقات": 48, "مرتبة": 36},
         {"بطاقات": 22, "مرتبة": 15}]) == 19
    assert postcard_percent(
        [{"بطاقات": 48, "مرتبة": 24},
         {"بطاقات": 22, "مرتبة": 22}]) == 65.7
    assert nile_boat_total(10, 380, 10, 150) == 5300
    assert nile_boat_share(10, 380, 10, 150) == 530
    assert sketch_kit_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert sketch_kit_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert badminton_total(2, 240, 1) == 480
    assert badminton_share(2, 240, 2) == 480
    assert battery_overdue(
        [{"أيام_باقية": -4},
         {"أيام_باقية": 18, "تم": True}]) == 1
    assert battery_next(
        [{"أيام_باقية": -4}, {"أيام_باقية": 18}]) == -4
    assert len(ANDROID_BK_COMPONENTS) == 24
    assert len(set(ANDROID_BK_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_bf_android import ANDROID_BF_COMPONENTS
    from sahl_lang.wave_bc_android import ANDROID_BC_COMPONENTS
    assert not set(ANDROID_BK_COMPONENTS) & set(ANDROID_BF_COMPONENTS)
    assert not set(ANDROID_BK_COMPONENTS) & set(ANDROID_BC_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات BK", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير مصروفات = رسم_مصروفات_مواصلات_شهرية([["مترو", 320], ["تاكسي", 240], ["بنزين", 420]],
    دالة(قيم) { ضيف(سجل, "مصروفات") })
اطبع أكبر_بند_مواصلات(مصروفات)["اسم"]
اطبع قيمة_مصروفات_مواصلات(مصروفات)[1]["تراكمي"]
حدث_مصروفات_مواصلات(مصروفات, [["مترو", 300], ["تاكسي", 260], ["بنزين", 400]])
اطبع أكبر_بند_مواصلات(مصروفات)["نسبة"]
متغير صفحات = رسم_هدف_صفحات_قراءة_أسبوعية([["رواية", 60, 72], ["تاريخ", 40, 34]])
اطبع أكبر_فرق_صفحات(صفحات)["اسم"]
اطبع قيمة_هدف_صفحات(صفحات)[1]["اتجاه"]
متغير تركيز = رسم_مؤشر_تركيز_صباحي([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_تركيز_صباحي(تركيز)["مستوى"]
اطبع قيمة_تركيز_صباحي(تركيز)[1]["تغير_عن_أول"]
متغير خطوات = رسم_خطوات_نهار_مساء([["السبت", 4200, 2600], ["الأحد", 5100, 2400]])
اطبع أعلى_خطوات_يوم(خطوات)["اسم"]
متغير شريط_سفلي = منتقي_ارتفاع_شريط_تنقل_سفلي("تنقل", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_ارتفاع_تنقل(شريط_سفلي, "مريحة")
اطبع ارتفاع_تنقل_منتقي(شريط_سفلي)
متغير سمك = منتقي_سمك_حد_بطاقة_هادية("سمك")
اطبع قيمة_سمك_حد_بطاقة(سمك)
متغير مسافة = منتقي_مسافة_أقسام_رأسية("مسافة", "مريحة")
اطبع مسافة_أقسام_منتقي(مسافة)
متغير عنوان_رئيسي = منتقي_حجم_عنوان_صفحة_رئيسي("عنوان", "كبير")
عين_حجم_عنوان_رئيسي(عنوان_رئيسي, 0)
اطبع حجم_عنوان_رئيسي_منتقي(عنوان_رئيسي)
متغير مكتبة = حقل_رمز_مكتبة_حي("مكتبة", "123abc",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_مكتبة(مكتبة)
عين_رمز_مكتبة(مكتبة, "987xyz")
اطبع هل_رمز_مكتبة_صحيح(مكتبة)
متغير رف = حقل_طول_رف_كتب_يدوي("رف", 120)
اطبع قيمة_طول_رف(رف)["وصف"]
عين_طول_رف(رف, 150)
اطبع وصف_طول_رف_حقل(رف)
اطبع طول(سجل)
""")
    for needle in ("بنزين", "57.1", "41.7", "رواية", "تحت الهدف",
                   "ممتاز", "36", "الأحد", "72", "متوازن", "20",
                   "18", "ABC123", "صح", "طويل"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود BK", _interp)


def _interp_cards_boards():
    out = run("""
متغير يوغا = بطاقة_حصص_يوغا_هادية("يوغا", 16, 5, 1600)
احضر_حصة_يوغا_هادية(يوغا)
اطبع باقي_يوغا_هادية_بطاقة(يوغا)
متغير حقيبة = لوحة_تجهيز_حقيبة_رحلة_برية([{"اسم": "ماء", "عدد": 4, "جاهز": 3}])
جهز_غرض_رحلة_برية(حقيبة, "ماء", 1)
اطبع ناقص_حقيبة_برية_لوحة(حقيبة)
متغير دراجة = بطاقة_استئجار_دراجة_كورنيش("دراجة", 4, 90, 2)
اطبع بدل_جاهزية_دراجة_كورنيش(دراجة)
اطبع إجمالي_دراجة_كورنيش_بطاقة(دراجة)
متغير أدراج = لوحة_تنظيم_أدراج_مكتب_دراسة([{"اسم": "أقلام", "أدراج": 6, "مرتبة": 4}])
رتب_درج_دراسة(أدراج, "أقلام", 1)
اطبع باقي_أدراج_دراسة_لوحة(أدراج)
متغير عود = بطاقة_دروس_عود_مبتدئين("عود", 24, 7, 1200)
احضر_درس_عود(عود)
اطبع باقي_دروس_عود_بطاقة(عود)
متغير ألوان = لوحة_جرد_ألوان_رسم([{"اسم": "أخضر", "عدد": 6, "متوفر": 5}])
وفر_لون_رسم(ألوان, "أخضر", 1)
اطبع ناقص_ألوان_رسم_لوحة(ألوان)
متغير زجاج = بطاقة_ورش_زجاج_ملون("زجاج", 12, 4, 1800)
احضر_ورشة_زجاج(زجاج)
اطبع باقي_ورش_زجاج_بطاقة(زجاج)
متغير نطق = لوحة_متابعة_تدريب_نطق_إنجليزي([{"اسم": "تحيات", "كلمات": 16, "أتقنت": 11}])
تقدم_كلمة_نطق(نطق, "تحيات", 2)
اطبع باقي_كلمات_نطق_لوحة(نطق)
متغير قاعة = بطاقة_تأجير_قاعة_اجتماعات_هادية("قاعة", 14, 260, 1200)
اطبع بدل_تأكيد_قاعة_هادية(قاعة)
اطبع باقي_قاعة_هادية_بطاقة(قاعة)
متغير بطاقات = لوحة_ترتيب_بطاقات_بريدية([{"اسم": "مدن", "بطاقات": 36, "مرتبة": 27}])
رتب_بطاقة_بريدية(بطاقات, "مدن", 3)
اطبع باقي_بطاقات_لوحة(بطاقات)
متغير مركب = بطاقة_رحلة_مركب_نيلي("مركب", 10, 380, 10, 150)
اطبع إجمالي_مركب_نيلي_بطاقة(مركب)
متغير عدة = لوحة_تجهيز_عدة_رسم_خارجي([{"اسم": "أقلام", "عدد": 10, "جاهز": 7}])
جهز_غرض_رسم(عدة, "أقلام", 1)
اطبع ناقص_عدة_رسم_لوحة(عدة)
متغير ريشة = بطاقة_حجز_ملعب_ريشة_طائرة("ريشة", 2, 240, 1)
اطبع بدل_تأكيد_ريشة(ريشة)
اطبع إجمالي_ريشة_بطاقة(ريشة)
متغير بطاريات = لوحة_فحص_بطاريات_كشافات([{"اسم": "كشاف", "أيام_باقية": -4, "تم": غلط}])
اطبع متأخرات_فحص_بطاريات_لوحة(بطاريات)
بدل_تم_فحص_بطارية(بطاريات, "كشاف")
اطبع متأخرات_فحص_بطاريات_لوحة(بطاريات)
اطبع طول(مكونات_أندرويد_بي_كي())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["10", "0", "صح", "720", "1", "16", "0",
                     "7", "3", "صح", "2440", "6", "5300",
                     "2", "صح", "480", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات BK وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_مصروفات_مواصلات_شهرية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_مصروفات_مواصلات_شهرية([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_مصروفات_مواصلات_شهرية([["أ", 20], ["أ", 10]])',
                 "اسمه مكرر")
    expect_error('متغير س = رسم_هدف_صفحات_قراءة_أسبوعية([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_تركيز_صباحي([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_خطوات_نهار_مساء([["أ", -1, 5]])',
                 "ماينفعش تكون سالبة")
    expect_error('متغير س = منتقي_ارتفاع_شريط_تنقل_سفلي("تنقل", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_مكتبة_حي("مكتبة", "غلط!")',
                 "ABC123")
    expect_error('متغير س = حقل_طول_رف_كتب_يدوي("رف", 30)',
                 "40..240")
    expect_error('متغير س = بطاقة_استئجار_دراجة_كورنيش("دراجة", 20, 90, 2)',
                 "1..12")
    expect_error('متغير س = بطاقة_حجز_ملعب_ريشة_طائرة("ريشة", 10, 240, 1)',
                 "1..8")
    expect_error('متغير س = بطاقة_تأجير_قاعة_اجتماعات_هادية("قاعة", 50, 260)',
                 "1..30")
    expect_error('متغير س = بطاقة_رحلة_مركب_نيلي("مركب", 50, 380)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_حقيبة_رحلة_برية([{"اسم": "ماء", "عدد": 4, "جاهز": 5}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_مصروفات_مواصلات(5)', "محتاجة مكون")
check("أخطاء: بيانات BK غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_تركيز_صباحي([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_عنوان_صفحة_رئيسي("عنوان", "عملاق") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_مكتبة_حي("مكتبة", "غلط!") } }',
                 "ABC123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_تأجير_قاعة_اجتماعات_هادية("قاعة", 50, 260) } }',
                 "1..30")
check("دلالي: حرفيات BK الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = transport_spending_chart([["metro", 8], ["taxi", 6]])
اطبع transport_spending_biggest(day)["اسم"]
متغير steps = day_evening_steps_chart([["sat", 4200, 2600]])
اطبع steps_peak_day(steps)["مجموع"]
اطبع normalize_neighborhood_library_code("123abc")
اطبع bookshelf_length_label(150)
اطبع bottom_nav_height_dp("مريحة")
متغير bag = desert_trip_bag_board([{"اسم": "water", "عدد": 4, "جاهز": 3}])
اطبع desert_trip_bag_missing_of(bag)
اطبع طول(android_bk_components())
""")
    for needle in ("metro", "6800", "ABC123", "طويل", "72",
                   "1", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء BK المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات BK" {
    صفحة "الرئيسية" {
        متغير مصروفات = رسم_مصروفات_مواصلات_شهرية([["مترو", 320], ["تاكسي", 240]])
        متغير صفحات = رسم_هدف_صفحات_قراءة_أسبوعية([["رواية", 60, 72]])
        متغير تركيز = رسم_مؤشر_تركيز_صباحي([["أ", 54], ["ب", 90]])
        متغير خطوات = رسم_خطوات_نهار_مساء([["السبت", 4200, 2600]])
        متغير شريط_سفلي = منتقي_ارتفاع_شريط_تنقل_سفلي("تنقل")
        متغير سمك = منتقي_سمك_حد_بطاقة_هادية("سمك")
        متغير مسافة = منتقي_مسافة_أقسام_رأسية("مسافة")
        متغير عنوان_رئيسي = منتقي_حجم_عنوان_صفحة_رئيسي("عنوان")
        متغير مكتبة = حقل_رمز_مكتبة_حي("مكتبة", "ABC123")
        متغير رف = حقل_طول_رف_كتب_يدوي("رف", 120)
        متغير يوغا = بطاقة_حصص_يوغا_هادية("يوغا", 16, 5)
        متغير حقيبة = لوحة_تجهيز_حقيبة_رحلة_برية(["ماء"])
        متغير دراجة = بطاقة_استئجار_دراجة_كورنيش("دراجة", 4, 90)
        متغير أدراج = لوحة_تنظيم_أدراج_مكتب_دراسة(["أقلام"])
        متغير عود = بطاقة_دروس_عود_مبتدئين("عود", 24, 7)
        متغير ألوان = لوحة_جرد_ألوان_رسم(["أخضر"])
        متغير زجاج = بطاقة_ورش_زجاج_ملون("زجاج", 12, 4)
        متغير نطق = لوحة_متابعة_تدريب_نطق_إنجليزي(["تحيات"])
        متغير قاعة = بطاقة_تأجير_قاعة_اجتماعات_هادية("قاعة", 14, 260)
        متغير بطاقات = لوحة_ترتيب_بطاقات_بريدية(["مدن"])
        متغير مركب = بطاقة_رحلة_مركب_نيلي("مركب", 10, 380)
        متغير عدة = لوحة_تجهيز_عدة_رسم_خارجي(["أقلام"])
        متغير ريشة = بطاقة_حجز_ملعب_ريشة_طائرة("ريشة", 2, 240)
        متغير بطاريات = لوحة_فحص_بطاريات_كشافات(["كشاف"])
        اطبع(قيمة_خطوات_يوم(خطوات))
        اطبع(نظف_رمز_مكتبة("ABC123"))
        اطبع(طول(مكونات_أندرويد_بي_كي()))
    }
}
""")
    for needle in ("SahlWaveBK.transportSpendingChart(",
                   "SahlWaveBK.readingPagesGoalChart(",
                   "SahlWaveBK.morningFocusChart(",
                   "SahlWaveBK.dayEveningStepsChart(",
                   "SahlWaveBK.bottomNavHeightPicker(",
                   "SahlWaveBK.cardBorderThicknessPicker(",
                   "SahlWaveBK.sectionVerticalGapPicker(",
                   "SahlWaveBK.pageTitleSizePicker(",
                   "SahlWaveBK.neighborhoodLibraryCodeInput(",
                   "SahlWaveBK.bookshelfLengthInput(",
                   "SahlWaveBK.yogaCard(",
                   "SahlWaveBK.desertTripBagBoard(",
                   "SahlWaveBK.cornicheBikeCard(",
                   "SahlWaveBK.studyDeskDrawersBoard(",
                   "SahlWaveBK.oudLessonsCard(",
                   "SahlWaveBK.paintingColorsBoard(",
                   "SahlWaveBK.stainedGlassWorkshopCard(",
                   "SahlWaveBK.englishPronunciationBoard(",
                   "SahlWaveBK.meetingRoomCard(",
                   "SahlWaveBK.postcardsBoard(",
                   "SahlWaveBK.nileBoatCard(",
                   "SahlWaveBK.outdoorSketchKitBoard(",
                   "SahlWaveBK.badmintonCourtCard(",
                   "SahlWaveBK.flashlightBatteryBoard(",
                   "SahlWaveBK.dayEveningStepsValue(",
                   "SahlWaveBK.normalizeNeighborhoodLibraryCode(",
                   "import com.sahl.runtime.SahlWaveBK;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة BK", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-bk-studio")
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
    for comp in ANDROID_BK_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال BK: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_بي_كي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_مصروفات_مواصلات([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_مواصلات(6, 24)))
    ضيف(أجزاء, وصف_بند_مواصلات(7, 24))
    ضيف(أجزاء, نص(فرق_صفحات_قراءة(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_صفحات(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_صفحات(40, 34))
    ضيف(أجزاء, نص(تغير_تركيز_صباحي(54, 90)))
    ضيف(أجزاء, مستوى_تركيز_صباح(92))
    ضيف(أجزاء, نص(متوسط_تركيز_صباحي([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_خطوات_يوم(4200, 2600)))
    ضيف(أجزاء, نص(حصة_نهار_خطوات(4200, 2600)))
    ضيف(أجزاء, حالة_خطوات_يوم(4200, 2600))
    ضيف(أجزاء, نص(ارتفاع_تنقل_قيمة("مريحة")))
    ضيف(أجزاء, نص(سمك_حد_قيمة("سميك")))
    ضيف(أجزاء, نص(مسافة_أقسام_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_عنوان_قيمة("كبير")))
    ضيف(أجزاء, نظف_رمز_مكتبة("123abc"))
    ضيف(أجزاء, نص(هل_رمز_مكتبة_شكلي("ABC123")))
    ضيف(أجزاء, نص(رقم_رمز_مكتبة("XYZ987")))
    ضيف(أجزاء, وصف_طول_رف_يدوي(150))
    ضيف(أجزاء, نص(باقي_عن_مرجع_رف(150)))
    ضيف(أجزاء, نص(حصص_يوغا_هادية_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_يوغا_هادية(1600, 16)))
    ضيف(أجزاء, نص(أغراض_برية_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة_برية([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_دراجة(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_دراجة_كورنيش(4, 90, 2)))
    ضيف(أجزاء, نص(أدراج_دراسة_باقية([{"أدراج": 6, "مرتبة": 4}, {"أدراج": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_أدراج_دراسة([{"أدراج": 6, "مرتبة": 3}, {"أدراج": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(دروس_عود_باقية(24, 7)))
    ضيف(أجزاء, نص(سعر_درس_عود(1200, 24)))
    ضيف(أجزاء, نص(ألوان_رسم_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_ألوان([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(ورش_زجاج_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_ورشة_زجاج(1800, 12)))
    ضيف(أجزاء, نص(كلمات_نطق_باقية([{"كلمات": 32, "أتقنت": 21}, {"كلمات": 24, "أتقنت": 9}])))
    ضيف(أجزاء, نص(نسبة_تدريب_نطق([{"كلمات": 32, "أتقنت": 16}, {"كلمات": 24, "أتقنت": 24}])))
    ضيف(أجزاء, نص(إجمالي_قاعة_اجتماعات_هادية(14, 260)))
    ضيف(أجزاء, نص(باقي_حساب_قاعة_هادية(14, 260, 1200)))
    ضيف(أجزاء, نص(بطاقات_بريدية_باقية([{"بطاقات": 48, "مرتبة": 36}, {"بطاقات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_بطاقات([{"بطاقات": 48, "مرتبة": 24}, {"بطاقات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_مركب_نيلي_وجبات(10, 380, 10, 150)))
    ضيف(أجزاء, نص(نصيب_راكب_نيلي(10, 380, 10, 150)))
    ضيف(أجزاء, نص(أغراض_رسم_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_رسم([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_ريشة(2, 240, 1)))
    ضيف(أجزاء, نص(نصيب_ملعب_ريشة(2, 240, 2)))
    ضيف(أجزاء, نص(فحوص_بطاريات_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_بطارية([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_بي_كي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§6800§61.8§"
            "متوسط مرتفع§72§3§20§26§ABC123§صح§987§طويل§-30§"
            "11§100§3§83.3§720§360§4§70§17§50§1§85§8§150§"
            "26§71.4§3640§2440§19§65.7§5300§530§2§80§"
            "480§480§1§-4§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_بي_كي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_بي_كي",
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
        print("  ✓ تطابق Java فعلي: دوال BK النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
