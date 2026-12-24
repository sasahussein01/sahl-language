#!/usr/bin/env python3
# اختبارات موجة BC (أندرويد وتصميم): توزيع وقت يومي
# ومقارنة هدف/إنجاز أسبوعي ومؤشر تركيز جلسات وقراءة كتب
# صباحاً ومساءً، منتقيات ارتفاع بطاقة ملخص وسمك شريط
# تقدم ومسافة أيقونة ونص وحجم صورة رمزية قائمة، حقلا رمز
# معمل علوم شكلي وطول قامة يدوي، وبطاقات ولوحات زجاجية.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK،
# والبيانات المعطاة مش خدمات حقيقية ولا قياس انتباه ولا
# تتبع قراءة، ورمز المعمل تنسيق شكلي، وطول القامة يدوي
# مش قياس طبي. غير مختبر على Galaxy A72.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_bc_android import (
    ANDROID_BC_COMPONENTS, bicycle_next, bicycle_overdue,
    box_left, box_percent, camping_share, camping_total,
    daily_share, daily_time_label, daily_time_total,
    focus_average, focus_gain, focus_level, garden_missing,
    garden_percent, height_label, height_left,
    icon_text_gap_dp, is_valid_lab, karate_left, karate_price,
    lab_number, list_avatar_dp, magazine_left, magazine_percent,
    meeting_hall_balance, meeting_hall_total,
    multiplication_left, multiplication_percent, normalize_lab,
    padel_share, padel_total, photography_left,
    photography_price, progress_thickness_dp, reading_day_state,
    reading_day_total, reading_morning_share, sewing_missing,
    sewing_percent, sports_missing, sports_percent,
    summary_height_dp, swimming_left, swimming_price,
    train_share, train_total, weekly_goal_diff,
    weekly_goal_direction, weekly_goal_percent)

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
    assert daily_time_total([["نوم", 8], ["مذاكرة", 6]]) == 14
    assert daily_time_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert daily_share(6, 24) == 25
    assert daily_share(30, 24) == 100
    assert daily_time_label(10, 24) == "مهيمن"
    assert daily_time_label(7, 24) == "كبير"
    assert daily_time_label(4, 24) == "متوسط"
    assert daily_time_label(2, 24) == "صغير"
    assert weekly_goal_diff(20, 23) == 3
    assert weekly_goal_percent(20, 23) == 15
    assert weekly_goal_percent(0, 10) == 100
    assert weekly_goal_percent(0, 0) == 0
    assert weekly_goal_direction(20, 23) == "فوق الهدف"
    assert weekly_goal_direction(80, 74) == "تحت الهدف"
    assert weekly_goal_direction(12, 12) == "مطابق"
    assert focus_gain(58, 91) == 33
    assert focus_level(92) == "ممتاز"
    assert focus_level(80) == "جيد"
    assert focus_level(60) == "متوسط"
    assert focus_level(30) == "ضعيف"
    assert focus_average([["أ", 40], ["ب", 80]]) == 60
    assert reading_day_total(14, 10) == 24
    assert reading_morning_share(14, 10) == 58.3
    assert reading_morning_share(0, 0) == 0
    assert reading_day_state(18, 14) == "مرتفع"
    assert reading_day_state(9, 7) == "متوسط مرتفع"
    assert reading_day_state(4, 3) == "متوازن"
    assert reading_day_state(1, 2) == "منخفض"
    assert summary_height_dp("مريحة") == 128
    assert summary_height_dp("عملاقة") == -1
    assert progress_thickness_dp("سميك") == 8
    assert icon_text_gap_dp("مريحة") == 12
    assert list_avatar_dp("كبيرة") == 48
    assert normalize_lab("2045ab") == "AB2045"
    assert normalize_lab("cd-٣٠٥١") == "CD3051"
    assert normalize_lab("AB204") == ""
    assert normalize_lab("A12345") == ""
    assert is_valid_lab("AB2045")
    assert lab_number("CD3051") == 3051
    assert lab_number("غلط") == -1
    assert height_label(150) == "نطاق قصير"
    assert height_label(172) == "نطاق متوسط"
    assert height_label(190) == "نطاق طويل"
    assert height_label(210) == "نطاق طويل جداً"
    assert height_label(30) == "غير محسوبة"
    assert height_label(260) == "غير محسوبة"
    assert height_left(172) == 8
    assert height_left(190) == -10
    assert swimming_left(12, 4) == 8
    assert swimming_price(1200, 12) == 100
    assert sports_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert sports_percent(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert camping_total(6, 220, 2) == 2640
    assert camping_share(6, 220, 2) == 1320
    assert box_left(
        [{"صناديق": 6, "مرتبة": 4},
         {"صناديق": 4, "مرتبة": 2}]) == 4
    assert box_percent(
        [{"صناديق": 6, "مرتبة": 3},
         {"صناديق": 4, "مرتبة": 4}]) == 70
    assert karate_left(30, 9) == 21
    assert karate_price(900, 30) == 30
    assert garden_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert garden_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert photography_left(16, 5) == 11
    assert photography_price(1600, 16) == 100
    assert multiplication_left(
        [{"صفوف": 32, "حفظت": 21},
         {"صفوف": 24, "حفظت": 9}]) == 26
    assert multiplication_percent(
        [{"صفوف": 32, "حفظت": 16},
         {"صفوف": 24, "حفظت": 24}]) == 71.4
    assert meeting_hall_total(16, 300) == 4800
    assert meeting_hall_balance(16, 300, 1400) == 3400
    assert magazine_left(
        [{"مجلات": 48, "مرتبة": 36},
         {"مجلات": 22, "مرتبة": 15}]) == 19
    assert magazine_percent(
        [{"مجلات": 48, "مرتبة": 24},
         {"مجلات": 22, "مرتبة": 22}]) == 65.7
    assert train_total(12, 450, 12, 180) == 7560
    assert train_share(12, 450, 12, 180) == 630
    assert sewing_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert sewing_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert padel_total(3, 600, 1) == 1800
    assert padel_share(3, 600, 2) == 1800
    assert bicycle_overdue(
        [{"أيام_باقية": -6},
         {"أيام_باقية": 21, "تم": True}]) == 1
    assert bicycle_next(
        [{"أيام_باقية": -6}, {"أيام_باقية": 21}]) == -6
    assert len(ANDROID_BC_COMPONENTS) == 24
    assert len(set(ANDROID_BC_COMPONENTS)) == 24
    # لا تصادم مع كتالوجات الموجات السابقة الأقرب
    from sahl_lang.wave_az_android import ANDROID_AZ_COMPONENTS
    from sahl_lang.wave_aw_android import ANDROID_AW_COMPONENTS
    assert not set(ANDROID_BC_COMPONENTS) & set(ANDROID_AZ_COMPONENTS)
    assert not set(ANDROID_BC_COMPONENTS) & set(ANDROID_AW_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات BC", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير وقت = رسم_توزيع_وقت_يومي([["نوم", 8], ["مذاكرة", 6], ["لعب", 4]],
    دالة(قيم) { ضيف(سجل, "وقت") })
اطبع أكبر_نشاط_يومي(وقت)["اسم"]
اطبع قيمة_توزيع_وقت(وقت)[1]["تراكمي"]
حدث_توزيع_وقت(وقت, [["نوم", 7], ["مذاكرة", 8], ["لعب", 4]])
اطبع أكبر_نشاط_يومي(وقت)["نسبة"]
متغير مقارنة = رسم_مقارنة_هدف_إنجاز_أسبوعي([["مهام", 20, 23], ["صفحات", 80, 74]])
اطبع أكبر_فرق_هدف(مقارنة)["اسم"]
اطبع قيمة_هدف_إنجاز(مقارنة)[1]["اتجاه"]
متغير تركيز = رسم_مؤشر_تركيز_جلسات([["أولى", 58], ["أخيرة", 91]])
اطبع أعلى_مؤشر_تركيز(تركيز)["مستوى"]
اطبع قيمة_مؤشر_تركيز(تركيز)[1]["تغير_عن_أول"]
متغير قراءة = رسم_قراءة_كتب_صباح_مساء([["السبت", 14, 10], ["الأحد", 18, 12]])
اطبع أعلى_قراءة_يوم(قراءة)["اسم"]
متغير ارتفاع = منتقي_ارتفاع_بطاقة_ملخص("ارتفاع", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_ارتفاع_ملخص(ارتفاع, "مريحة")
اطبع ارتفاع_ملخص_منتقي(ارتفاع)
متغير سمك = منتقي_سمك_شريط_تقدم("سمك")
اطبع قيمة_سمك_تقدم(سمك)
متغير مسافة = منتقي_مسافة_أيقونة_نص("مسافة", "مريحة")
اطبع مسافة_أيقونة_منتقي(مسافة)
متغير رمزية = منتقي_حجم_صورة_رمزية_قائمة("رمزية", "كبيرة")
عين_صورة_رمزية(رمزية, 0)
اطبع حجم_صورة_رمزية_منتقي(رمزية)
متغير معمل = حقل_رمز_معمل_علوم("معمل", "2045ab",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_معمل(معمل)
عين_رمز_معمل(معمل, "3051cd")
اطبع هل_رمز_معمل_صحيح(معمل)
متغير قامة = حقل_طول_قامة_يدوي("قامة", 172)
اطبع قيمة_طول_قامة(قامة)["وصف"]
عين_طول_قامة(قامة, 190)
اطبع وصف_طول_قامة_حقل(قامة)
اطبع طول(سجل)
""")
    for needle in ("نوم", "77.8", "42.1", "مهام", "تحت الهدف",
                   "ممتاز", "33", "الأحد", "128", "متوازن", "12",
                   "36", "AB2045", "صح", "نطاق متوسط",
                   "نطاق طويل"):
        assert needle in out, (needle, out)
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines[-1] == "3", lines
check("مفسر: رسوم ومنتقيات وحقول وردود BC", _interp)


def _interp_cards_boards():
    out = run("""
متغير سباحة = بطاقة_دروس_سباحة_أطفال("سباحة", 12, 4, 1200)
احضر_درس_سباحة(سباحة)
اطبع باقي_دروس_سباحة_بطاقة(سباحة)
متغير حقيبة = لوحة_تجهيز_حقيبة_رياضة([{"اسم": "ملابس", "عدد": 10, "جاهز": 8}])
جهز_غرض_رياضة(حقيبة, "ملابس", 1)
اطبع ناقص_حقيبة_رياضة_لوحة(حقيبة)
متغير معدات = بطاقة_استئجار_معدات_تخييم("معدات", 6, 220, 2)
اطبع بدل_جاهزية_معدات(معدات)
اطبع إجمالي_معدات_بطاقة(معدات)
متغير صناديق = لوحة_تنظيم_صناديق_تخزين([{"اسم": "مطبخ", "صناديق": 6, "مرتبة": 4}])
رتب_صندوق_تخزين(صناديق, "مطبخ", 1)
اطبع باقي_صناديق_لوحة(صناديق)
متغير كاراتيه = بطاقة_حصص_كاراتيه_هادية("كاراتيه", 30, 9, 900)
احضر_حصة_كاراتيه(كاراتيه)
اطبع باقي_حصص_كاراتيه_بطاقة(كاراتيه)
متغير حديقة = لوحة_جرد_أدوات_حديقة([{"اسم": "مجرفة", "عدد": 6, "متوفر": 5}])
وفر_أداة_حديقة(حديقة, "مجرفة", 1)
اطبع ناقص_أدوات_حديقة_لوحة(حديقة)
متغير تصوير = بطاقة_دورة_تصوير_فوتوغرافي("تصوير", 16, 5, 1600)
احضر_جلسة_تصوير(تصوير)
اطبع باقي_جلسات_تصوير_بطاقة(تصوير)
متغير ضرب = لوحة_متابعة_حفظ_جدول_ضرب([{"اسم": "جدول", "صفوف": 12, "حفظت": 9}])
تقدم_صف_ضرب(ضرب, "جدول", 2)
اطبع باقي_صفوف_ضرب_لوحة(ضرب)
متغير قاعة = بطاقة_تأجير_قاعة_اجتماعات("قاعة", 16, 300, 1400)
اطبع بدل_تأكيد_قاعة_اجتماعات(قاعة)
اطبع باقي_قاعة_اجتماعات_بطاقة(قاعة)
متغير مجلات = لوحة_ترتيب_مجلات_شهرية([{"اسم": "علوم", "مجلات": 48, "مرتبة": 36}])
رتب_مجلة_شهرية(مجلات, "علوم", 3)
اطبع باقي_مجلات_لوحة(مجلات)
متغير قطار = بطاقة_رحلة_قطار_سياحي("قطار", 12, 450, 12, 180)
اطبع إجمالي_رحلة_قطار_بطاقة(قطار)
متغير خياطة = لوحة_تجهيز_عدة_خياطة([{"اسم": "إبر", "عدد": 8, "جاهز": 6}])
جهز_غرض_خياطة(خياطة, "إبر", 1)
اطبع ناقص_عدة_خياطة_لوحة(خياطة)
متغير باديل = بطاقة_حجز_ملعب_باديل("باديل", 3, 600, 1)
اطبع بدل_تأكيد_باديل(باديل)
اطبع إجمالي_باديل_بطاقة(باديل)
متغير صيانة = لوحة_صيانة_دراجات_هوائية([{"اسم": "دراجة", "أيام_باقية": -6, "تم": غلط}])
اطبع متأخرات_صيانة_دراجات_لوحة(صيانة)
بدل_تم_صيانة_دراجة(صيانة, "دراجة")
اطبع متأخرات_صيانة_دراجات_لوحة(صيانة)
اطبع طول(مكونات_أندرويد_بي_سي())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["7", "1", "صح", "2640", "1", "20", "0",
                     "10", "1", "صح", "3400", "9", "7560",
                     "1", "صح", "1800", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات BC وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_توزيع_وقت_يومي([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_توزيع_وقت_يومي([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_توزيع_وقت_يومي([["أ", 20], ["ب", 10]])',
                 "24 ساعة")
    expect_error('متغير س = رسم_مقارنة_هدف_إنجاز_أسبوعي([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_مؤشر_تركيز_جلسات([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_قراءة_كتب_صباح_مساء([["أ", -1, 5]])',
                 "ماينفعش يكون سالباً")
    expect_error('متغير س = منتقي_ارتفاع_بطاقة_ملخص("ارتفاع", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_معمل_علوم("معمل", "غلط!")',
                 "AB1234")
    expect_error('متغير س = حقل_طول_قامة_يدوي("قامة", 30)',
                 "50..250")
    expect_error('متغير س = بطاقة_استئجار_معدات_تخييم("معدات", 30, 220, 2)',
                 "1..24")
    expect_error('متغير س = بطاقة_حجز_ملعب_باديل("باديل", 20, 600, 1)',
                 "1..12")
    expect_error('متغير س = بطاقة_تأجير_قاعة_اجتماعات("قاعة", 50, 300)',
                 "1..40")
    expect_error('متغير س = لوحة_تجهيز_حقيبة_رياضة([{"اسم": "ملابس", "عدد": 10, "جاهز": 11}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_توزيع_وقت(5)', "محتاجة مكون")
check("أخطاء: بيانات BC غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_تركيز_جلسات([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_صورة_رمزية_قائمة("رمزية", "عملاقة") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_معمل_علوم("معمل", "غلط!") } }',
                 "AB1234")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_تأجير_قاعة_اجتماعات("قاعة", 50, 300) } }',
                 "1..40")
check("دلالي: حرفيات BC الخاطئة", _semantic)


def _english():
    out = run("""
متغير day = daily_time_chart([["sleep", 8], ["study", 6]])
اطبع daily_time_biggest(day)["اسم"]
متغير reading = reading_pages_chart([["sat", 14, 10]])
اطبع reading_peak_day(reading)["مجموع"]
اطبع normalize_lab_code("2045ab")
اطبع height_label(190)
اطبع summary_height_dp("مريحة")
متغير bag = sports_bag_board([{"اسم": "clothes", "عدد": 10, "جاهز": 8}])
اطبع sports_bag_missing_of(bag)
اطبع طول(android_bc_components())
""")
    for needle in ("sleep", "24", "AB2045", "نطاق طويل", "128",
                   "2", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء BC المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات BC" {
    صفحة "الرئيسية" {
        متغير وقت = رسم_توزيع_وقت_يومي([["نوم", 8], ["مذاكرة", 6]])
        متغير مقارنة = رسم_مقارنة_هدف_إنجاز_أسبوعي([["مهام", 20, 23]])
        متغير تركيز = رسم_مؤشر_تركيز_جلسات([["أ", 58], ["ب", 91]])
        متغير قراءة = رسم_قراءة_كتب_صباح_مساء([["السبت", 14, 10]])
        متغير ارتفاع = منتقي_ارتفاع_بطاقة_ملخص("ارتفاع")
        متغير سمك = منتقي_سمك_شريط_تقدم("سمك")
        متغير مسافة = منتقي_مسافة_أيقونة_نص("مسافة")
        متغير رمزية = منتقي_حجم_صورة_رمزية_قائمة("رمزية")
        متغير معمل = حقل_رمز_معمل_علوم("معمل", "AB2045")
        متغير قامة = حقل_طول_قامة_يدوي("قامة", 172)
        متغير سباحة = بطاقة_دروس_سباحة_أطفال("سباحة", 12, 4)
        متغير حقيبة = لوحة_تجهيز_حقيبة_رياضة(["ملابس"])
        متغير معدات = بطاقة_استئجار_معدات_تخييم("معدات", 6, 220)
        متغير صناديق = لوحة_تنظيم_صناديق_تخزين(["مطبخ"])
        متغير كاراتيه = بطاقة_حصص_كاراتيه_هادية("كاراتيه", 30, 9)
        متغير حديقة = لوحة_جرد_أدوات_حديقة(["مجرفة"])
        متغير تصوير = بطاقة_دورة_تصوير_فوتوغرافي("تصوير", 16, 5)
        متغير ضرب = لوحة_متابعة_حفظ_جدول_ضرب(["جدول"])
        متغير قاعة = بطاقة_تأجير_قاعة_اجتماعات("قاعة", 16, 300)
        متغير مجلات = لوحة_ترتيب_مجلات_شهرية(["علوم"])
        متغير قطار = بطاقة_رحلة_قطار_سياحي("قطار", 12, 450)
        متغير خياطة = لوحة_تجهيز_عدة_خياطة(["إبر"])
        متغير باديل = بطاقة_حجز_ملعب_باديل("باديل", 3, 600)
        متغير صيانة = لوحة_صيانة_دراجات_هوائية(["دراجة"])
        اطبع(قيمة_قراءة_كتب(قراءة))
        اطبع(نظف_رمز_معمل("AB2045"))
        اطبع(طول(مكونات_أندرويد_بي_سي()))
    }
}
""")
    for needle in ("SahlWaveBC.dailyTimeChart(",
                   "SahlWaveBC.weeklyGoalChart(",
                   "SahlWaveBC.focusIndexChart(",
                   "SahlWaveBC.readingPagesChart(",
                   "SahlWaveBC.summaryHeightPicker(",
                   "SahlWaveBC.progressThicknessPicker(",
                   "SahlWaveBC.iconTextGapPicker(",
                   "SahlWaveBC.listAvatarPicker(",
                   "SahlWaveBC.labCodeInput(",
                   "SahlWaveBC.manualHeightInput(",
                   "SahlWaveBC.swimmingLessonsCard(",
                   "SahlWaveBC.sportsBagBoard(",
                   "SahlWaveBC.campingGearCard(",
                   "SahlWaveBC.storageBoxBoard(",
                   "SahlWaveBC.karateClassesCard(",
                   "SahlWaveBC.gardenToolsBoard(",
                   "SahlWaveBC.photographyCourseCard(",
                   "SahlWaveBC.multiplicationBoard(",
                   "SahlWaveBC.meetingHallCard(",
                   "SahlWaveBC.magazineBoard(",
                   "SahlWaveBC.touristTrainCard(",
                   "SahlWaveBC.sewingKitBoard(",
                   "SahlWaveBC.padelCourtCard(",
                   "SahlWaveBC.bicycleServiceBoard(",
                   "SahlWaveBC.readingPagesValue(",
                   "SahlWaveBC.normalizeLabCode(",
                   "import com.sahl.runtime.SahlWaveBC;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة BC", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-bc-studio")
    for rel in ("sahl.json", "src/main.sahl",
                "src/screens/home.sahl",
                "src/screens/charts.sahl",
                "src/screens/forms.sahl",
                "src/screens/life.sahl",
                "src/screens/market.sahl",
                "assets/images/hero.jpg",
                "assets/fonts/plex.ttf",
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
    for comp in ANDROID_BC_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال BC: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_بي_سي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ساعات_يوم([["نوم", 8], ["مذاكرة", 6]])))
    ضيف(أجزاء, نص(حصة_نشاط_يومي(6, 24)))
    ضيف(أجزاء, وصف_نشاط_يومي(7, 24))
    ضيف(أجزاء, نص(فرق_هدف_إنجاز(20, 23)))
    ضيف(أجزاء, نص(نسبة_انحراف_هدف(20, 23)))
    ضيف(أجزاء, اتجاه_انحراف_هدف(80, 74))
    ضيف(أجزاء, نص(تغير_مؤشر_تركيز(58, 91)))
    ضيف(أجزاء, مستوى_تركيز_جلسة(92))
    ضيف(أجزاء, نص(متوسط_مؤشر_تركيز([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_صفحات_يوم(14, 10)))
    ضيف(أجزاء, نص(حصة_صباح_قراءة(14, 10)))
    ضيف(أجزاء, حالة_قراءة_يوم(18, 14))
    ضيف(أجزاء, نص(ارتفاع_ملخص_قيمة("مريحة")))
    ضيف(أجزاء, نص(سمك_تقدم_قيمة("سميك")))
    ضيف(أجزاء, نص(مسافة_أيقونة_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_صورة_رمزية_قيمة("كبيرة")))
    ضيف(أجزاء, نظف_رمز_معمل("2045ab"))
    ضيف(أجزاء, نص(هل_رمز_معمل_شكلي("AB2045")))
    ضيف(أجزاء, نص(رقم_رمز_معمل("CD3051")))
    ضيف(أجزاء, وصف_طول_قامة_يدوي(190))
    ضيف(أجزاء, نص(باقي_عن_مرجع_طول(172)))
    ضيف(أجزاء, نص(دروس_سباحة_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_درس_سباحة(1200, 12)))
    ضيف(أجزاء, نص(أغراض_رياضة_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة_رياضة([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_معدات(6, 220, 2)))
    ضيف(أجزاء, نص(نصيب_طقم_تخييم(6, 220, 2)))
    ضيف(أجزاء, نص(صناديق_تخزين_باقية([{"صناديق": 6, "مرتبة": 4}, {"صناديق": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_صناديق([{"صناديق": 6, "مرتبة": 3}, {"صناديق": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(حصص_كاراتيه_باقية(30, 9)))
    ضيف(أجزاء, نص(سعر_حصة_كاراتيه(900, 30)))
    ضيف(أجزاء, نص(أدوات_حديقة_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_حديقة([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(جلسات_تصوير_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_جلسة_تصوير(1600, 16)))
    ضيف(أجزاء, نص(صفوف_ضرب_باقية([{"صفوف": 32, "حفظت": 21}, {"صفوف": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_جدول_ضرب([{"صفوف": 32, "حفظت": 16}, {"صفوف": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_قاعة_اجتماعات(16, 300)))
    ضيف(أجزاء, نص(باقي_حساب_اجتماعات(16, 300, 1400)))
    ضيف(أجزاء, نص(مجلات_شهرية_باقية([{"مجلات": 48, "مرتبة": 36}, {"مجلات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_مجلات([{"مجلات": 48, "مرتبة": 24}, {"مجلات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_رحلة_قطار_وجبات(12, 450, 12, 180)))
    ضيف(أجزاء, نص(نصيب_راكب_قطار(12, 450, 12, 180)))
    ضيف(أجزاء, نص(أغراض_خياطة_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_خياطة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_باديل(3, 600, 1)))
    ضيف(أجزاء, نص(نصيب_ملعب_باديل(3, 600, 2)))
    ضيف(أجزاء, نص(صيانات_دراجات_متأخرة([{"أيام_باقية": -6}, {"أيام_باقية": 21, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_صيانة_دراجة([{"أيام_باقية": -6}, {"أيام_باقية": 21}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_بي_سي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("14§25§كبير§3§15§تحت الهدف§33§ممتاز§60§24§58.3§"
            "مرتفع§128§8§12§48§AB2045§صح§3051§نطاق طويل§8§"
            "8§100§3§83.3§2640§1320§4§70§21§30§1§85§11§100§"
            "26§71.4§4800§3400§19§65.7§7560§630§2§80§"
            "1800§1800§1§-6§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_بي_سي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_بي_سي",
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
        print("  ✓ تطابق Java فعلي: دوال BC النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
