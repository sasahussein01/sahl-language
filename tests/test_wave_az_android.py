#!/usr/bin/env python3
# اختبارات موجة AZ (أندرويد وتصميم): توزيع أحجام ملفات
# ومقارنة مخطط/فعلي وجودة هواء داخلي واستهلاك كهرباء
# أسبوعي، منتقيات حشوة بطاقة وسمك حدود ومسافة فقرات
# وحجم أيقونة شريط تنقل، حقلا رمز ورشة شكلي ووزن طرد
# يدوي، وبطاقات ولوحات زجاجية. حدود: المفسر حالة
# ومعاينة؛ الرسم والصور في APK، والبيانات المعطاة مش
# خدمات حقيقية ولا حساسات ولا عداد كهرباء، ورمز الورشة
# تنسيق شكلي، ووزن الطرد يدوي مش ميزان.
# غير مختبر على Galaxy A72.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_az_android import (
    ANDROID_AZ_COMPONENTS, air_average, air_gain, air_level,
    aircon_next, aircon_overdue, boat_share, boat_total,
    border_thickness_dp, calligraphy_left, calligraphy_price,
    card_padding_dp, carpentry_missing, carpentry_percent,
    file_share, file_size_label, file_size_total,
    home_library_left, home_library_percent, is_valid_workshop,
    nav_icon_dp, normalize_workshop, paragraph_spacing_dp,
    parcel_label, parcel_left, picnic_missing, picnic_percent,
    pilates_left, pilates_price, planned_actual_diff,
    planned_actual_direction, planned_actual_percent, poem_left,
    poem_percent, pool_left, pool_price, power_day_share,
    power_day_state, power_day_total, sailboat_share,
    sailboat_total, shelf_left, shelf_percent, studio_share,
    studio_total, trip_missing, trip_percent, workshop_hall_balance,
    workshop_hall_total, workshop_number)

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
    assert file_size_total([["صور", 420], ["فيديو", 1250]]) == 1670
    assert file_size_total([["أ", 10.5], ["ب", 20.25]]) == 30.8
    assert file_share(50, 150) == 33.3
    assert file_share(200, 150) == 100
    assert file_size_label(50, 100) == "مهيمن"
    assert file_size_label(30, 100) == "كبير"
    assert file_size_label(15, 100) == "متوسط"
    assert file_size_label(5, 100) == "صغير"
    assert planned_actual_diff(60, 85) == 25
    assert planned_actual_percent(60, 85) == 41.7
    assert planned_actual_percent(0, 10) == 100
    assert planned_actual_percent(0, 0) == 0
    assert planned_actual_direction(60, 85) == "فوق المخطط"
    assert planned_actual_direction(120, 90) == "تحت المخطط"
    assert planned_actual_direction(50, 50) == "مطابق"
    assert air_gain(42, 92) == 50
    assert air_level(92) == "ممتاز"
    assert air_level(80) == "جيد"
    assert air_level(60) == "متوسط"
    assert air_level(30) == "ضعيف"
    assert air_average([["أ", 40], ["ب", 80]]) == 60
    assert power_day_total(9, 7) == 16
    assert power_day_share(9, 7) == 56.3
    assert power_day_share(0, 0) == 0
    assert power_day_state(18, 14) == "مرتفع"
    assert power_day_state(12, 8) == "متوسط مرتفع"
    assert power_day_state(4, 3) == "متوازن"
    assert power_day_state(1, 2) == "منخفض"
    assert card_padding_dp("مريحة") == 20
    assert card_padding_dp("عملاقة") == -1
    assert border_thickness_dp("سميك") == 3
    assert paragraph_spacing_dp("مريحة") == 14
    assert nav_icon_dp("كبيرة") == 28
    assert normalize_workshop("204ab") == "AB204"
    assert normalize_workshop("cd-٣٠٥") == "CD305"
    assert normalize_workshop("AB99") == ""
    assert normalize_workshop("A1234") == ""
    assert is_valid_workshop("AB204")
    assert workshop_number("CD305") == 305
    assert workshop_number("غلط") == -1
    assert parcel_label(1) == "خفيف"
    assert parcel_label(7.5) == "متوسط"
    assert parcel_label(20) == "ثقيل"
    assert parcel_label(30) == "شحن خاص"
    assert parcel_label(80) == "غير محسوبة"
    assert parcel_left(7.5) == 17.5
    assert parcel_left(30) == -5
    assert calligraphy_left(12, 4) == 8
    assert calligraphy_price(1200, 12) == 100
    assert trip_missing(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 6, "جاهز": 5}]) == 3
    assert trip_percent(
        [{"عدد": 10, "جاهز": 8},
         {"عدد": 2, "جاهز": 2}]) == 83.3
    assert boat_total(4, 220, 2) == 1760
    assert boat_share(4, 220, 2) == 880
    assert shelf_left(
        [{"رفوف": 6, "مرتبة": 4},
         {"رفوف": 4, "مرتبة": 2}]) == 4
    assert shelf_percent(
        [{"رفوف": 6, "مرتبة": 3},
         {"رفوف": 4, "مرتبة": 4}]) == 70
    assert pool_left(30, 9) == 21
    assert pool_price(900, 30) == 30
    assert carpentry_missing(
        [{"عدد": 6, "متوفر": 5},
         {"عدد": 8, "متوفر": 8}]) == 1
    assert carpentry_percent(
        [{"عدد": 6, "متوفر": 3},
         {"عدد": 14, "متوفر": 14}]) == 85
    assert pilates_left(16, 5) == 11
    assert pilates_price(1600, 16) == 100
    assert poem_left(
        [{"أبيات": 32, "حفظت": 21},
         {"أبيات": 24, "حفظت": 9}]) == 26
    assert poem_percent(
        [{"أبيات": 32, "حفظت": 16},
         {"أبيات": 24, "حفظت": 24}]) == 71.4
    assert workshop_hall_total(8, 300) == 2400
    assert workshop_hall_balance(8, 300, 700) == 1700
    assert home_library_left(
        [{"كتب": 48, "مرتبة": 36},
         {"كتب": 22, "مرتبة": 15}]) == 19
    assert home_library_percent(
        [{"كتب": 48, "مرتبة": 24},
         {"كتب": 22, "مرتبة": 22}]) == 65.7
    assert sailboat_total(12, 450, 12, 180) == 7560
    assert sailboat_share(12, 450, 12, 180) == 630
    assert picnic_missing(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 2
    assert picnic_percent(
        [{"عدد": 2, "جاهز": 2},
         {"عدد": 8, "جاهز": 6}]) == 80
    assert studio_total(3, 600, 1) == 1800
    assert studio_share(3, 600, 2) == 1800
    assert aircon_overdue(
        [{"أيام_باقية": -6},
         {"أيام_باقية": 21, "تم": True}]) == 1
    assert aircon_next(
        [{"أيام_باقية": -6}, {"أيام_باقية": 21}]) == -6
    assert len(ANDROID_AZ_COMPONENTS) == 24
    assert len(set(ANDROID_AZ_COMPONENTS)) == 24
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات AZ", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير أحجام = رسم_توزيع_أحجام_ملفات([["صور", 420], ["فيديو", 1250], ["صوت", 260]],
    دالة(قيم) { ضيف(سجل, "أحجام") })
اطبع أكبر_حجم_ملف(أحجام)["اسم"]
اطبع قيمة_توزيع_أحجام(أحجام)[1]["تراكمي"]
حدث_توزيع_أحجام(أحجام, [["أ", 200], ["ب", 800]])
اطبع أكبر_حجم_ملف(أحجام)["نسبة"]
متغير مقارنة = رسم_مقارنة_مخطط_فعلي([["إنتاج", 100, 112], ["مبيعات", 80, 74]])
اطبع أكبر_فرق_مخطط(مقارنة)["اسم"]
اطبع قيمة_مخطط_فعلي(مقارنة)[1]["اتجاه"]
متغير هواء = رسم_جودة_هواء_داخلي([["صباح", 58], ["ليل", 91]])
اطبع أعلى_مؤشر_هواء(هواء)["مستوى"]
اطبع قيمة_جودة_هواء(هواء)[1]["تغير_عن_أول"]
متغير كهرباء = رسم_استهلاك_كهرباء_أسبوعي([["السبت", 9, 7], ["الأحد", 12, 8]])
اطبع أعلى_استهلاك_يوم(كهرباء)["اسم"]
متغير حشوة = منتقي_حشوة_بطاقة("حشوة", "متوازنة",
    دالة(قيمة) { ضيف(سجل, قيمة) })
عين_حشوة_بطاقة(حشوة, "مريحة")
اطبع حشوة_بطاقة_منتقي(حشوة)
متغير حدود = منتقي_سمك_حدود_بطاقة("حدود")
اطبع قيمة_سمك_حدود(حدود)
متغير فقرات = منتقي_مسافة_فقرات("فقرات", "مريحة")
اطبع مسافة_فقرات_منتقي(فقرات)
متغير أيقونة = منتقي_حجم_أيقونة_شريط_تنقل("أيقونة", "كبيرة")
عين_أيقونة_شريط(أيقونة, 0)
اطبع حجم_أيقونة_شريط_منتقي(أيقونة)
متغير ورشة = حقل_رمز_ورشة("ورشة", "204ab",
    دالة(قيمة) { ضيف(سجل, قيمة) })
اطبع قيمة_رمز_ورشة(ورشة)
عين_رمز_ورشة(ورشة, "305cd")
اطبع هل_رمز_ورشة_صحيح(ورشة)
متغير طرد = حقل_وزن_طرد_يدوي("طرد", 7.5)
اطبع قيمة_وزن_طرد(طرد)["وصف"]
عين_وزن_طرد(طرد, 30)
اطبع وصف_وزن_طرد_حقل(طرد)
اطبع طول(سجل)
""")
    for needle in ("فيديو", "86.5", "80", "إنتاج", "تحت المخطط",
                   "ممتاز", "33", "الأحد", "20", "متوازن", "14",
                   "AB204", "صح", "متوسط", "شحن خاص"):
        assert needle in out, (needle, out)
check("مفسر: رسوم ومنتقيات وحقول وردود AZ", _interp)


def _interp_cards_boards():
    out = run("""
متغير خط = بطاقة_دروس_خط_عربي("خط", 12, 4, 1200)
احضر_درس_خط(خط)
اطبع باقي_دروس_خط_بطاقة(خط)
متغير حقيبة = لوحة_تجهيز_حقيبة_رحلة([{"اسم": "ملابس", "عدد": 10, "جاهز": 8}])
جهز_غرض_رحلة(حقيبة, "ملابس", 1)
اطبع ناقص_حقيبة_رحلة_لوحة(حقيبة)
متغير قارب = بطاقة_استئجار_قارب_صغير("قارب", 4, 220, 2)
اطبع بدل_جاهزية_قارب(قارب)
اطبع إجمالي_قارب_بطاقة(قارب)
متغير رفوف = لوحة_تنظيم_رفوف_مخزن([{"اسم": "مطبخ", "رفوف": 6, "مرتبة": 4}])
رتب_رف_مخزن(رفوف, "مطبخ", 1)
اطبع باقي_رفوف_لوحة(رفوف)
متغير مسبح = بطاقة_اشتراك_مسبح_حي("مسبح", 30, 9, 900)
استخدم_زيارة_حمام_سباحة(مسبح)
اطبع باقي_زيارات_حمام_بطاقة(مسبح)
متغير أدوات = لوحة_جرد_أدوات_نجارة([{"اسم": "مناشير", "عدد": 6, "متوفر": 5}])
وفر_أداة_نجارة(أدوات, "مناشير", 1)
اطبع ناقص_أدوات_نجارة_لوحة(أدوات)
متغير بيلاتس = بطاقة_حصص_بيلاتس_هادية("بيلاتس", 16, 5, 1600)
احضر_حصة_بيلاتس(بيلاتس)
اطبع باقي_حصص_بيلاتس_بطاقة(بيلاتس)
متغير قصيدة = لوحة_متابعة_حفظ_قصيدة([{"اسم": "قصيدة", "أبيات": 32, "حفظت": 21}])
تقدم_بيت_قصيدة(قصيدة, "قصيدة", 2)
اطبع باقي_أبيات_قصيدة_لوحة(قصيدة)
متغير قاعة = بطاقة_تأجير_قاعة_ورشة("قاعة", 8, 300, 700)
اطبع بدل_تأكيد_قاعة_ورشة(قاعة)
اطبع باقي_قاعة_بطاقة(قاعة)
متغير مكتبة = لوحة_ترتيب_مكتبة_منزلية([{"اسم": "روايات", "كتب": 48, "مرتبة": 36}])
رتب_كتاب_مكتبة(مكتبة, "روايات", 3)
اطبع باقي_مكتبة_لوحة(مكتبة)
متغير مركب = بطاقة_رحلة_مركب_شراعي("مركب", 12, 450, 12, 180)
اطبع إجمالي_رحلة_مركب_بطاقة(مركب)
متغير نزهة = لوحة_تجهيز_عدة_نزهة([{"اسم": "أطباق", "عدد": 8, "جاهز": 6}])
جهز_غرض_نزهة(نزهة, "أطباق", 1)
اطبع ناقص_عدة_نزهة_لوحة(نزهة)
متغير استوديو = بطاقة_حجز_استوديو_تسجيل("استوديو", 3, 600, 1)
اطبع بدل_تأكيد_استوديو(استوديو)
اطبع إجمالي_استوديو_بطاقة(استوديو)
متغير صيانة = لوحة_صيانة_مكيفات([{"اسم": "صالة", "أيام_باقية": -6, "تم": غلط}])
اطبع متأخرات_صيانة_مكيفات_لوحة(صيانة)
بدل_تم_صيانة_مكيف(صيانة, "صالة")
اطبع متأخرات_صيانة_مكيفات_لوحة(صيانة)
اطبع طول(مكونات_أندرويد_أز())
""")
    lines = [ln.strip() for ln in out.splitlines()
             if ln.strip() and not ln.strip().startswith("[")]
    assert lines == ["7", "1", "صح", "1760", "1", "20", "0",
                     "10", "9", "صح", "1700", "9", "7560",
                     "1", "صح", "1800", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات AZ وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_توزيع_أحجام_ملفات([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_توزيع_أحجام_ملفات([["أ", -1], ["ب", 10]])',
                 "ماينفعش سالباً")
    expect_error('متغير س = رسم_مقارنة_مخطط_فعلي([["أ", 0, 0]])',
                 "قيمة موجبة")
    expect_error('متغير س = رسم_جودة_هواء_داخلي([["أ", 40], ["ب", 120]])',
                 "0..100")
    expect_error('متغير س = رسم_استهلاك_كهرباء_أسبوعي([["أ", -1, 5]])',
                 "ماينفعش يكون سالباً")
    expect_error('متغير س = منتقي_حشوة_بطاقة("حشوة", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_ورشة("ورشة", "غلط!")',
                 "AB123")
    expect_error('متغير س = حقل_وزن_طرد_يدوي("طرد", 80)',
                 "0..70")
    expect_error('متغير س = بطاقة_استئجار_قارب_صغير("قارب", 30, 220, 2)',
                 "1..24")
    expect_error('متغير س = بطاقة_حجز_استوديو_تسجيل("استوديو", 20, 600, 1)',
                 "1..12")
    expect_error('متغير س = لوحة_تجهيز_حقيبة_رحلة([{"اسم": "ملابس", "عدد": 10, "جاهز": 11}])',
                 "بين صفر والعدد")
    expect_error('اطبع قيمة_توزيع_أحجام(5)', "محتاجة مكون")
check("أخطاء: بيانات AZ غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_جودة_هواء_داخلي([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_حجم_أيقونة_شريط_تنقل("أيقونة", "عملاقة") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_ورشة("ورشة", "غلط!") } }',
                 "AB123")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_تأجير_قاعة_ورشة("قاعة", 30, 300) } }',
                 "1..20")
check("دلالي: حرفيات AZ الخاطئة", _semantic)


def _english():
    out = run("""
متغير sizes = file_size_chart([["photos", 420], ["video", 1250]])
اطبع file_biggest(sizes)["اسم"]
متغير power = weekly_power_chart([["sat", 9, 7]])
اطبع weekly_peak_day(power)["مجموع"]
اطبع normalize_workshop_code("204ab")
اطبع parcel_label(30)
اطبع card_padding_dp("مريحة")
متغير bag = trip_bag_board([{"اسم": "clothes", "عدد": 10, "جاهز": 8}])
اطبع trip_bag_missing_of(bag)
اطبع طول(android_az_components())
""")
    for needle in ("video", "16", "AB204", "شحن خاص", "20", "2", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء AZ المقابلة", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "إثبات AZ" {
    صفحة "الرئيسية" {
        متغير أحجام = رسم_توزيع_أحجام_ملفات([["صور", 420], ["فيديو", 1250]])
        متغير مقارنة = رسم_مقارنة_مخطط_فعلي([["إنتاج", 100, 112]])
        متغير هواء = رسم_جودة_هواء_داخلي([["أ", 58], ["ب", 91]])
        متغير كهرباء = رسم_استهلاك_كهرباء_أسبوعي([["السبت", 9, 7]])
        متغير حشوة = منتقي_حشوة_بطاقة("حشوة")
        متغير حدود = منتقي_سمك_حدود_بطاقة("حدود")
        متغير فقرات = منتقي_مسافة_فقرات("فقرات")
        متغير أيقونة = منتقي_حجم_أيقونة_شريط_تنقل("أيقونة")
        متغير ورشة = حقل_رمز_ورشة("ورشة", "AB204")
        متغير طرد = حقل_وزن_طرد_يدوي("طرد", 7.5)
        متغير خط = بطاقة_دروس_خط_عربي("خط", 12, 4)
        متغير حقيبة = لوحة_تجهيز_حقيبة_رحلة(["ملابس"])
        متغير قارب = بطاقة_استئجار_قارب_صغير("قارب", 4, 220)
        متغير رفوف = لوحة_تنظيم_رفوف_مخزن(["مطبخ"])
        متغير مسبح = بطاقة_اشتراك_مسبح_حي("مسبح", 30, 9)
        متغير أدوات = لوحة_جرد_أدوات_نجارة(["مناشير"])
        متغير بيلاتس = بطاقة_حصص_بيلاتس_هادية("بيلاتس", 16, 5)
        متغير قصيدة = لوحة_متابعة_حفظ_قصيدة(["قصيدة"])
        متغير قاعة = بطاقة_تأجير_قاعة_ورشة("قاعة", 8, 300)
        متغير مكتبة = لوحة_ترتيب_مكتبة_منزلية(["روايات"])
        متغير مركب = بطاقة_رحلة_مركب_شراعي("مركب", 12, 450)
        متغير نزهة = لوحة_تجهيز_عدة_نزهة(["أطباق"])
        متغير استوديو = بطاقة_حجز_استوديو_تسجيل("استوديو", 3, 600)
        متغير صيانة = لوحة_صيانة_مكيفات(["صالة"])
        اطبع(قيمة_استهلاك_كهرباء(كهرباء))
        اطبع(نظف_رمز_ورشة("AB204"))
        اطبع(طول(مكونات_أندرويد_أز()))
    }
}
""")
    for needle in ("SahlWaveAZ.fileSizeChart(",
                   "SahlWaveAZ.plannedActualChart(",
                   "SahlWaveAZ.airQualityChart(",
                   "SahlWaveAZ.weeklyPowerChart(",
                   "SahlWaveAZ.cardPaddingPicker(",
                   "SahlWaveAZ.borderThicknessPicker(",
                   "SahlWaveAZ.paragraphSpacingPicker(",
                   "SahlWaveAZ.navIconPicker(",
                   "SahlWaveAZ.workshopCodeInput(",
                   "SahlWaveAZ.manualParcelInput(",
                   "SahlWaveAZ.calligraphyCard(",
                   "SahlWaveAZ.tripBagBoard(",
                   "SahlWaveAZ.smallBoatCard(",
                   "SahlWaveAZ.storageShelfBoard(",
                   "SahlWaveAZ.neighborhoodPoolCard(",
                   "SahlWaveAZ.carpentryToolsBoard(",
                   "SahlWaveAZ.pilatesClassesCard(",
                   "SahlWaveAZ.poemMemorizeBoard(",
                   "SahlWaveAZ.workshopHallCard(",
                   "SahlWaveAZ.homeLibraryBoard(",
                   "SahlWaveAZ.sailboatTripCard(",
                   "SahlWaveAZ.picnicKitBoard(",
                   "SahlWaveAZ.recordingStudioCard(",
                   "SahlWaveAZ.airconServiceBoard(",
                   "SahlWaveAZ.weeklyPowerValue(",
                   "SahlWaveAZ.normalizeWorkshopCode(",
                   "import com.sahl.runtime.SahlWaveAZ;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة AZ", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-az-studio")
    for rel in ("sahl.json", "src/main.sahl",
                "src/screens/home.sahl",
                "src/screens/charts.sahl",
                "src/screens/forms.sahl",
                "src/screens/life.sahl",
                "src/screens/market.sahl",
                "assets/images/hero.jpg",
                "assets/fonts/plex.ttf",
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
    for comp in ANDROID_AZ_COMPONENTS:
        assert comp in src, comp
check("مثال AZ: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_أز() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_أحجام_ملفات([["صور", 420], ["فيديو", 1250]])))
    ضيف(أجزاء, نص(حصة_حجم_ملف(50, 150)))
    ضيف(أجزاء, وصف_حجم_ملف(30, 100))
    ضيف(أجزاء, نص(فرق_مخطط_فعلي(60, 85)))
    ضيف(أجزاء, نص(نسبة_انحراف_مخطط(60, 85)))
    ضيف(أجزاء, اتجاه_انحراف_مخطط(120, 90))
    ضيف(أجزاء, نص(تغير_مؤشر_هواء(42, 92)))
    ضيف(أجزاء, مستوى_جودة_هواء(92))
    ضيف(أجزاء, نص(متوسط_مؤشر_هواء([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_كهرباء_يوم(9, 7)))
    ضيف(أجزاء, نص(حصة_نهار_كهرباء(9, 7)))
    ضيف(أجزاء, حالة_استهلاك_كهرباء(18, 14))
    ضيف(أجزاء, نص(حشوة_بطاقة_قيمة("مريحة")))
    ضيف(أجزاء, نص(سمك_حدود_قيمة("سميك")))
    ضيف(أجزاء, نص(مسافة_فقرات_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_شريط_قيمة("كبيرة")))
    ضيف(أجزاء, نظف_رمز_ورشة("204ab"))
    ضيف(أجزاء, نص(هل_رمز_ورشة_شكلي("AB204")))
    ضيف(أجزاء, نص(رقم_رمز_ورشة("CD305")))
    ضيف(أجزاء, وصف_وزن_طرد_يدوي(30))
    ضيف(أجزاء, نص(باقي_عن_حد_طرد(7.5)))
    ضيف(أجزاء, نص(دروس_خط_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_درس_خط(1200, 12)))
    ضيف(أجزاء, نص(أغراض_رحلة_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_حقيبة_رحلة([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_استئجار_قارب(4, 220, 2)))
    ضيف(أجزاء, نص(نصيب_قارب_استئجار(4, 220, 2)))
    ضيف(أجزاء, نص(رفوف_مخزن_باقية([{"رفوف": 6, "مرتبة": 4}, {"رفوف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_رفوف([{"رفوف": 6, "مرتبة": 3}, {"رفوف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(زيارات_حمام_باقية(30, 9)))
    ضيف(أجزاء, نص(سعر_زيارة_حمام(900, 30)))
    ضيف(أجزاء, نص(أدوات_نجارة_ناقصة([{"عدد": 6, "متوفر": 5}, {"عدد": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_توفر_نجارة([{"عدد": 6, "متوفر": 3}, {"عدد": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(حصص_بيلاتس_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_حصة_بيلاتس(1600, 16)))
    ضيف(أجزاء, نص(أبيات_قصيدة_باقية([{"أبيات": 32, "حفظت": 21}, {"أبيات": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_حفظ_قصيدة([{"أبيات": 32, "حفظت": 16}, {"أبيات": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_قاعة_ورشة(8, 300)))
    ضيف(أجزاء, نص(باقي_حساب_قاعة(8, 300, 700)))
    ضيف(أجزاء, نص(كتب_مكتبة_باقية([{"كتب": 48, "مرتبة": 36}, {"كتب": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_مكتبة([{"كتب": 48, "مرتبة": 24}, {"كتب": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_رحلة_مركب_وجبات(12, 450, 12, 180)))
    ضيف(أجزاء, نص(نصيب_راكب_مركب(12, 450, 12, 180)))
    ضيف(أجزاء, نص(أغراض_نزهة_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_نزهة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_حجز_استوديو(3, 600, 1)))
    ضيف(أجزاء, نص(نصيب_غرفة_تسجيل(3, 600, 2)))
    ضيف(أجزاء, نص(صيانات_مكيفات_متأخرة([{"أيام_باقية": -6}, {"أيام_باقية": 21, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_صيانة_مكيف([{"أيام_باقية": -6}, {"أيام_باقية": 21}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_أز())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("1670§33.3§كبير§25§41.7§تحت المخطط§50§ممتاز§60§16§56.3§"
            "مرتفع§20§3§14§28§AB204§صح§305§شحن خاص§17.5§"
            "8§100§3§83.3§1760§880§4§70§21§30§1§85§11§100§"
            "26§71.4§2400§1700§19§65.7§7560§630§2§80§"
            "1800§1800§1§-6§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_أز()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_أز",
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
        print("  ✓ تطابق Java فعلي: دوال AZ النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
