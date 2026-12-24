#!/usr/bin/env python3
# اختبارات موجة AT (أندرويد وتصميم): تذبذب حول متوسط
# ونطاق قيم حالي ومسار ترتيب تنافسي وفجوة عرض وطلب،
# منتقيات سماكة حدود وحجم أيقونة قائمة وعرض حوار
# وارتفاع صف قائمة، حقلا رقم مقعد شكلي ووزن حقيبة
# يدوي، وبطاقات ولوحات زجاجية. حدود: المفسر حالة
# ومعاينة؛ الرسم والصور في APK، والبيانات المعطاة مش
# خدمات حقيقية، ورقم المقعد تنسيق شكلي، ووصف وزن
# الحقيبة يدوي مش ميزان. غير مختبر على Galaxy A72.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_at_android import (
    ANDROID_AT_COMPONENTS, appliance_next, appliance_overdue,
    bag_weight_label, bag_weight_left, bookshelf_left,
    bookshelf_percent, border_thickness_dp, calligraphy_left,
    calligraphy_price, camera_share, camera_total,
    camping_missing, camping_percent, deviation_from_mean,
    deviation_mean, deviation_side, dialog_width_dp,
    is_valid_seat, kitchen_missing, kitchen_percent,
    list_row_dp, menu_icon_dp, nile_share, nile_total,
    normalize_seat, pool_left, pool_price, pottery_balance,
    pottery_total, range_position, range_state, range_width,
    rank_change, rank_direction, rank_progress_percent,
    seat_row, suitcase_missing, suitcase_percent, supply_coverage,
    supply_gap, supply_state, tennis_left, tennis_price,
    wardrobe_left, wardrobe_percent, workout_left,
    workout_percent, yoga_left, yoga_price)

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
    assert deviation_mean([["أ", 80], ["ب", 100]]) == 90
    assert deviation_from_mean(110, 91.7) == 18.3
    assert deviation_side(70, 90) == "تحت"
    assert deviation_side(90, 90) == "عند"
    assert range_width(10, 40) == 30
    assert range_position(28, 10, 40) == 60
    assert range_position(50, 10, 40) == 100
    assert range_state(5, 10, 40) == "تحت"
    assert range_state(45, 10, 40) == "فوق"
    assert range_state(28, 10, 40) == "داخل"
    assert rank_change(8, 3) == 5
    assert rank_direction(4, 6) == "تراجع"
    assert rank_direction(5, 5) == "ثبات"
    assert rank_progress_percent(8, 3) == 62.5
    assert supply_gap(80, 110) == -30
    assert supply_coverage(80, 100) == 80
    assert supply_coverage(50, 0) == 100
    assert supply_state(120, 100) == "فائض"
    assert supply_state(60, 60) == "توازن"
    assert border_thickness_dp("واضحة") == 3
    assert border_thickness_dp("عملاقة") == -1
    assert menu_icon_dp("كبيرة") == 28
    assert dialog_width_dp("واسع") == 360
    assert list_row_dp("مريح") == 64
    assert normalize_seat("a ١٢") == "12A"
    assert normalize_seat("7-c") == "7C"
    assert normalize_seat("123A") == ""
    assert normalize_seat("0A") == ""
    assert is_valid_seat("12A")
    assert seat_row("12A") == 12
    assert seat_row("غلط") == -1
    assert bag_weight_label(5) == "خفيفة"
    assert bag_weight_label(12) == "متوسطة"
    assert bag_weight_label(20) == "ثقيلة"
    assert bag_weight_label(25) == "زائدة عن الحد المعلن"
    assert bag_weight_label(60) == "غير محسوبة"
    assert bag_weight_left(18.5) == 4.5
    assert bag_weight_left(25) == -2
    assert yoga_left(12, 4) == 8
    assert yoga_price(1200, 12) == 100
    assert suitcase_missing(
        [{"عدد": 10, "معبأ": 8},
         {"عدد": 6, "معبأ": 4}]) == 4
    assert suitcase_percent(
        [{"عدد": 10, "معبأ": 8},
         {"عدد": 6, "معبأ": 6}]) == 87.5
    assert camera_total(3, 700, 2) == 4200
    assert camera_share(3, 700, 2) == 2100
    assert wardrobe_left(
        [{"قطع": 24, "مرتبة": 18},
         {"قطع": 8, "مرتبة": 8}]) == 6
    assert wardrobe_percent(
        [{"قطع": 24, "مرتبة": 18},
         {"قطع": 8, "مرتبة": 8}]) == 81.3
    assert calligraphy_left(10, 3) == 7
    assert calligraphy_price(1000, 10) == 100
    assert kitchen_missing(
        [{"عدد": 10, "متوفر": 7},
         {"عدد": 12, "متوفر": 9}]) == 6
    assert kitchen_percent(
        [{"عدد": 10, "متوفر": 7},
         {"عدد": 12, "متوفر": 9}]) == 72.7
    assert pool_left(20, 6) == 14
    assert pool_price(1000, 20) == 50
    assert workout_left(
        [{"جلسات": 12, "أنجز": 7},
         {"جلسات": 8, "أنجز": 5}]) == 8
    assert workout_percent(
        [{"جلسات": 12, "أنجز": 7},
         {"جلسات": 8, "أنجز": 5}]) == 60
    assert pottery_total(4, 600) == 2400
    assert pottery_balance(4, 600, 800) == 1600
    assert bookshelf_left(
        [{"كتب": 40, "مرتبة": 31},
         {"كتب": 16, "مرتبة": 16}]) == 9
    assert bookshelf_percent(
        [{"كتب": 40, "مرتبة": 31},
         {"كتب": 16, "مرتبة": 16}]) == 83.9
    assert nile_total(6, 450, 6, 180) == 3780
    assert nile_share(6, 450, 6, 180) == 630
    assert camping_missing(
        [{"عدد": 8, "جاهز": 7},
         {"عدد": 5, "جاهز": 3}]) == 3
    assert camping_percent(
        [{"عدد": 8, "جاهز": 7},
         {"عدد": 5, "جاهز": 3}]) == 76.9
    assert tennis_left(16, 5) == 11
    assert tennis_price(1600, 16) == 100
    assert appliance_overdue(
        [{"أيام_باقية": -6},
         {"أيام_باقية": 24, "تم": True}]) == 1
    assert appliance_next(
        [{"أيام_باقية": -6}, {"أيام_باقية": 24}]) == -6
    assert len(ANDROID_AT_COMPONENTS) == 24
    assert len(set(ANDROID_AT_COMPONENTS)) == 24
check("دوال نقية AT: قيم وحدود", _pure)


def _charts():
    out = run("""
متغير تذبذب = رسم_تذبذب_حول_متوسط([["يناير", 80], ["أبريل", 110], ["مارس", 70]])
اطبع أوسع_تذبذب_متوسط(تذبذب)["اسم"]
اطبع قيمة_تذبذب_متوسط(تذبذب)[0]["جهة"]
حدث_تذبذب_متوسط(تذبذب, [["أ", 60], ["ب", 120]])
اطبع أوسع_تذبذب_متوسط(تذبذب)["انحراف"]
متغير نطاق = رسم_نطاق_قيم_حالي([{"اسم": "حرارة", "أدنى": 10, "أقصى": 40, "حالي": 28}, {"اسم": "رطوبة", "أدنى": 20, "أقصى": 80, "حالي": 55}])
اطبع أوسع_نطاق_قيم(نطاق)["اسم"]
اطبع قيمة_نطاق_قيم(نطاق)[0]["موضع"]
متغير ترتيب = رسم_مسار_ترتيب_تنافسي([["فريقنا", 8, 3], ["المنافس", 4, 6]])
اطبع أكبر_تقدم_ترتيب(ترتيب)["اسم"]
اطبع قيمة_مسار_ترتيب(ترتيب)[1]["اتجاه"]
متغير فجوة = رسم_فجوة_عرض_طلب([["أرز", 80, 110], ["خبز", 120, 100], ["زيت", 45, 70]])
اطبع أكبر_عجز_عرض(فجوة)["اسم"]
اطبع قيمة_فجوة_عرض_طلب(فجوة)[0]["تغطية"]
""")
    for needle in ("أبريل", "تحت", "30", "رطوبة", "60",
                   "فريقنا", "تراجع", "أرز", "72.7"):
        assert needle in out, (needle, out)
check("رسوم AT: حالة ومقاييس وتحديث", _charts)


def _pickers_fields():
    out = run("""
متغير ردود = []
متغير حدود = منتقي_سماكة_حدود_بطاقة("حدود", "متوازنة", دالة(ق) { ضيف(ردود, ق) })
اطبع حدود_بطاقة_منتقي(حدود)
عين_حدود_بطاقة(حدود, "واضحة")
عين_حدود_بطاقة(حدود, "واضحة")
اطبع طول(ردود)
متغير أيقونة = منتقي_حجم_أيقونة_قائمة("أيقونة", "كبيرة")
اطبع حجم_أيقونة_منتقي(أيقونة)
متغير حوار = منتقي_عرض_حوار("حوار")
اطبع قيمة_عرض_حوار(حوار)
عين_عرض_حوار(حوار, 2)
اطبع عرض_حوار_منتقي(حوار)
متغير صف = منتقي_ارتفاع_صف_قائمة("صف", "مريح")
اطبع ارتفاع_صف_منتقي(صف)
متغير مقعد = حقل_رقم_مقعد_شكلي("مقعد", "a ١٢")
اطبع قيمة_رقم_مقعد(مقعد)
اطبع هل_رقم_مقعد_صحيح(مقعد)
عين_رقم_مقعد(مقعد, "7c")
اطبع قيمة_رقم_مقعد(مقعد)
متغير وزن = حقل_وزن_حقيبة_يدوي("وزن", 18.5)
اطبع قيمة_وزن_حقيبة(وزن)["وصف"]
عين_وزن_حقيبة(وزن, 25)
اطبع وصف_وزن_حقيبة_حقل(وزن)
اطبع قيمة_وزن_حقيبة(وزن)["باقي"]
""")
    for needle in ("2", "1", "28", "متوازن", "360", "64",
                   "12A", "صح", "7C", "ثقيلة",
                   "زائدة عن الحد المعلن", "-2"):
        assert needle in out, (needle, out)
check("منتقيات وحقول AT: قيم وردود عند التغيير بس",
      _pickers_fields)


def _boards_cards():
    out = run("""
متغير يوغا = بطاقة_اشتراك_يوغا("يوغا", 12, 4, 1200)
احضر_حصة_يوغا(يوغا)
اطبع باقي_حصص_يوغا_بطاقة(يوغا)
متغير شنطة = لوحة_تجهيز_شنطة_سفر([{"اسم": "ملابس", "عدد": 10, "معبأ": 8}])
عبئ_غرض_سفر(شنطة, "ملابس", 5)
اطبع ناقص_شنطة_سفر_لوحة(شنطة)
متغير كاميرا = بطاقة_تأجير_كاميرا("كاميرا", 3, 700, 2)
اطبع إجمالي_كاميرا_بطاقة(كاميرا)
اطبع بدل_جاهزية_كاميرا(كاميرا)
متغير خزانة = لوحة_تنظيم_خزانة_ملابس([{"اسم": "قمصان", "قطع": 24, "مرتبة": 18}])
رتب_قطعة_خزانة(خزانة, "قمصان", 2)
اطبع باقي_خزانة_لوحة(خزانة)
متغير خط = بطاقة_دورة_خط_عربي("خط", 10, 3, 1000)
احضر_لقاء_خط(خط)
اطبع باقي_لقاءات_خط_بطاقة(خط)
متغير مطبخ = لوحة_جرد_مكونات_مطبخ([{"اسم": "أرز", "عدد": 10, "متوفر": 7}])
وفر_مكون_مطبخ(مطبخ, "أرز", 1)
اطبع ناقص_مكونات_مطبخ_لوحة(مطبخ)
متغير مسبح = بطاقة_اشتراك_مسبح("مسبح", 20, 6, 1000)
استخدم_زيارة_مسبح(مسبح)
اطبع باقي_زيارات_مسبح_بطاقة(مسبح)
متغير تمارين = لوحة_متابعة_تمارين_منزلية([{"اسم": "قوة", "جلسات": 12, "أنجز": 7}])
أنجز_جلسة_تمرين(تمارين, "قوة", 2)
اطبع باقي_تمارين_لوحة(تمارين)
متغير خزف = بطاقة_حجز_ورشة_خزف("خزف", 4, 600, 800)
اطبع باقي_خزف_بطاقة(خزف)
اطبع قيمة_ورشة_خزف(خزف)["نسبة_عربون"]
متغير كتب = لوحة_ترتيب_كتب_رف([{"اسم": "روايات", "كتب": 40, "مرتبة": 31}])
رتب_كتاب_رف(كتب, "روايات", 4)
اطبع باقي_كتب_رف_لوحة(كتب)
متغير رحلة = بطاقة_رحلة_نيلية("رحلة", 6, 450, 6, 180)
اطبع إجمالي_رحلة_وجبات_بطاقة(رحلة)
متغير تخييم = لوحة_تجهيز_عدة_تخييم([{"اسم": "إضاءة", "عدد": 5, "جاهز": 3}])
جهز_غرض_تخييم(تخييم, "إضاءة", 1)
اطبع ناقص_عدة_تخييم_لوحة(تخييم)
متغير تنس = بطاقة_اشتراك_نادي_تنس("تنس", 16, 5, 1600)
العب_مباراة_تنس(تنس)
اطبع باقي_مباريات_تنس_بطاقة(تنس)
متغير أجهزة = لوحة_صيانة_أجهزة_منزلية([{"اسم": "فلتر", "أيام_باقية": -6, "تم": غلط}])
اطبع متأخرات_صيانة_أجهزة_لوحة(أجهزة)
بدل_تم_صيانة_جهاز(أجهزة, "فلتر")
اطبع متأخرات_صيانة_أجهزة_لوحة(أجهزة)
""")
    lines = [l.strip() for l in out.splitlines()
             if l.strip() and not l.startswith("[")]
    assert lines == ["7", "0", "4200", "صح", "4", "6", "2",
                     "13", "3", "1600", "33.3", "5", "3780",
                     "1", "10", "1", "0"], lines
check("بطاقات ولوحات AT: إجراءات ومقاييس وسقوف",
      _boards_cards)


def _errors():
    expect_error(
        'متغير ر = رسم_تذبذب_حول_متوسط([["أ", 1]])',
        "بياخد من 2")
    expect_error(
        'متغير ر = رسم_نطاق_قيم_حالي([["أ", 40, 10, 20]])',
        "أقصى النطاق")
    expect_error(
        'متغير ر = رسم_مسار_ترتيب_تنافسي([["أ", 0, 1], ["ب", 2, 1]])',
        "لازم موجباً")
    expect_error(
        'متغير ر = رسم_فجوة_عرض_طلب([["أ", -1, 5]])',
        "سالبين")
    expect_error(
        'متغير ر = رسم_فجوة_عرض_طلب([["أ", 0, 0]])',
        "قيمة موجبة")
    expect_error(
        'متغير م = منتقي_عرض_حوار("حوار", "عملاق")',
        "اختيار مش معروف")
    expect_error(
        'متغير ح = حقل_رقم_مقعد_شكلي("مقعد", "123A")',
        "12A")
    expect_error(
        'متغير ح = حقل_وزن_حقيبة_يدوي("وزن", 60)',
        "0..50")
    expect_error(
        'متغير ب = بطاقة_تأجير_كاميرا("كاميرا", 40, 700, 1)',
        "1..30")
    expect_error(
        'متغير ب = بطاقة_حجز_ورشة_خزف("خزف", 2, 100, 500)',
        "بين صفر والإجمالي")
    expect_error(
        'متغير ل = لوحة_تجهيز_شنطة_سفر([{"اسم": "أ", "عدد": 2, "معبأ": 3}])',
        "بين صفر والعدد")
    expect_error(
        'متغير ل = لوحة_صيانة_أجهزة_منزلية([{"اسم": "أ", "أيام_باقية": 900}])',
        "-365..730")
check("أخطاء AT عربية واضحة", _errors)


def _semantic():
    from sahl_lang.lexer import tokenize
    from sahl_lang.parser import Parser
    from sahl_lang.semantic import analyze
    bad = [
        'متغير ر = رسم_نطاق_قيم_حالي([["أ", 40, 10, 20]])',
        'متغير م = منتقي_سماكة_حدود_بطاقة("حدود", "عملاقة")',
        'متغير ح = حقل_رقم_مقعد_شكلي("مقعد", "123A")',
        'متغير ح = حقل_وزن_حقيبة_يدوي("وزن", 60)',
        'متغير ب = بطاقة_رحلة_نيلية("رحلة", 500, 100)',
    ]
    for code in bad:
        errors = analyze(Parser(tokenize(code)).parse())
        assert errors, code
check("فحص دلالي AT للحرفيات الغلط", _semantic)


def _english():
    out = run("""
اطبع normalize_seat_code("a 12")
اطبع supply_state(80, 110)
اطبع length(android_at_components())
""".replace("length", "طول"))
    assert "12A" in out and "عجز" in out and "24" in out, out
check("أسماء إنجليزية AT", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير تذبذب = رسم_تذبذب_حول_متوسط([["أ", 80], ["ب", 110]])
        متغير نطاق = رسم_نطاق_قيم_حالي([["أ", 10, 40, 28]])
        متغير ترتيب = رسم_مسار_ترتيب_تنافسي([["أ", 8, 3], ["ب", 4, 6]])
        متغير فجوة = رسم_فجوة_عرض_طلب([["أ", 80, 110]])
        متغير حدود = منتقي_سماكة_حدود_بطاقة("حدود")
        متغير أيقونة = منتقي_حجم_أيقونة_قائمة("أيقونة")
        متغير حوار = منتقي_عرض_حوار("حوار")
        متغير صف = منتقي_ارتفاع_صف_قائمة("صف")
        متغير مقعد = حقل_رقم_مقعد_شكلي("مقعد")
        متغير وزن = حقل_وزن_حقيبة_يدوي("وزن")
        متغير يوغا = بطاقة_اشتراك_يوغا("يوغا", 12, 4)
        متغير شنطة = لوحة_تجهيز_شنطة_سفر(["ملابس"])
        متغير كاميرا = بطاقة_تأجير_كاميرا("كاميرا", 3, 700)
        متغير خزانة = لوحة_تنظيم_خزانة_ملابس(["قمصان"])
        متغير خط = بطاقة_دورة_خط_عربي("خط", 10, 3)
        متغير مطبخ = لوحة_جرد_مكونات_مطبخ(["أرز"])
        متغير مسبح = بطاقة_اشتراك_مسبح("مسبح", 20, 6)
        متغير تمارين = لوحة_متابعة_تمارين_منزلية(["قوة"])
        متغير خزف = بطاقة_حجز_ورشة_خزف("خزف", 4, 600)
        متغير كتب = لوحة_ترتيب_كتب_رف(["روايات"])
        متغير رحلة = بطاقة_رحلة_نيلية("رحلة", 6, 450)
        متغير تخييم = لوحة_تجهيز_عدة_تخييم(["إضاءة"])
        متغير تنس = بطاقة_اشتراك_نادي_تنس("تنس", 16, 5)
        متغير أجهزة = لوحة_صيانة_أجهزة_منزلية(["فلتر"])
        اطبع(قيمة_فجوة_عرض_طلب(فجوة))
        اطبع(نظف_رقم_مقعد_شكلي("12A"))
        اطبع(طول(مكونات_أندرويد_أت()))
    }
}
""")
    for needle in ("SahlWaveAT.deviationFromMeanChart(",
                   "SahlWaveAT.rangePositionChart(",
                   "SahlWaveAT.rankMovementChart(",
                   "SahlWaveAT.supplyDemandGapChart(",
                   "SahlWaveAT.borderThicknessPicker(",
                   "SahlWaveAT.menuIconSizePicker(",
                   "SahlWaveAT.dialogWidthPicker(",
                   "SahlWaveAT.listRowHeightPicker(",
                   "SahlWaveAT.formalSeatCodeInput(",
                   "SahlWaveAT.manualBagWeightInput(",
                   "SahlWaveAT.yogaSubscriptionCard(",
                   "SahlWaveAT.suitcasePackingBoard(",
                   "SahlWaveAT.cameraRentalCard(",
                   "SahlWaveAT.wardrobeBoard(",
                   "SahlWaveAT.calligraphyCourseCard(",
                   "SahlWaveAT.kitchenInventoryBoard(",
                   "SahlWaveAT.poolSubscriptionCard(",
                   "SahlWaveAT.homeWorkoutBoard(",
                   "SahlWaveAT.potteryWorkshopCard(",
                   "SahlWaveAT.bookshelfBoard(",
                   "SahlWaveAT.nileTripCard(",
                   "SahlWaveAT.campingKitBoard(",
                   "SahlWaveAT.tennisClubCard(",
                   "SahlWaveAT.homeApplianceBoard(",
                   "SahlWaveAT.supplyGapValue(",
                   "SahlWaveAT.normalizeSeatCode(",
                   "import com.sahl.runtime.SahlWaveAT;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة AT", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-at-studio")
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
    for comp in ANDROID_AT_COMPONENTS:
        assert comp in src, comp
check("مثال AT: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_أت() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(متوسط_قيم_تذبذب([["أ", 80], ["ب", 100]])))
    ضيف(أجزاء, نص(انحراف_عن_متوسط(110, 91.7)))
    ضيف(أجزاء, جهة_انحراف_متوسط(70, 90))
    ضيف(أجزاء, نص(عرض_نطاق_قيم(10, 40)))
    ضيف(أجزاء, نص(موضع_داخل_نطاق(28, 10, 40)))
    ضيف(أجزاء, حالة_موضع_نطاق(45, 10, 40))
    ضيف(أجزاء, نص(تغير_ترتيب_تنافسي(8, 3)))
    ضيف(أجزاء, اتجاه_ترتيب_تنافسي(4, 6))
    ضيف(أجزاء, نص(نسبة_تقدم_ترتيب(8, 3)))
    ضيف(أجزاء, نص(فجوة_عرض_طلب(80, 110)))
    ضيف(أجزاء, نص(تغطية_عرض_طلب(80, 100)))
    ضيف(أجزاء, حالة_عرض_طلب(120, 100))
    ضيف(أجزاء, نص(سماكة_حدود_بطاقة_قيمة("واضحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_قائمة_قيمة("كبيرة")))
    ضيف(أجزاء, نص(عرض_حوار_قيمة("واسع")))
    ضيف(أجزاء, نص(ارتفاع_صف_قائمة_قيمة("مريح")))
    ضيف(أجزاء, نظف_رقم_مقعد_شكلي("a ١٢"))
    ضيف(أجزاء, نص(هل_رقم_مقعد_شكلي("12A")))
    ضيف(أجزاء, نص(صف_رقم_مقعد("12A")))
    ضيف(أجزاء, وصف_وزن_حقيبة_يدوي(25))
    ضيف(أجزاء, نص(باقي_وزن_عن_حد(18.5)))
    ضيف(أجزاء, نص(حصص_يوغا_باقية(12, 4)))
    ضيف(أجزاء, نص(سعر_حصة_يوغا_اشتراك(1200, 12)))
    ضيف(أجزاء, نص(أغراض_سفر_ناقصة([{"عدد": 10, "معبأ": 8}, {"عدد": 6, "معبأ": 4}])))
    ضيف(أجزاء, نص(نسبة_تعبئة_شنطة([{"عدد": 10, "معبأ": 8}, {"عدد": 6, "معبأ": 6}])))
    ضيف(أجزاء, نص(إجمالي_تأجير_كاميرا(3, 700, 2)))
    ضيف(أجزاء, نص(نصيب_كاميرا_تأجير(3, 700, 2)))
    ضيف(أجزاء, نص(قطع_خزانة_باقية([{"قطع": 24, "مرتبة": 18}, {"قطع": 8, "مرتبة": 8}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_خزانة([{"قطع": 24, "مرتبة": 18}, {"قطع": 8, "مرتبة": 8}])))
    ضيف(أجزاء, نص(لقاءات_خط_باقية(10, 3)))
    ضيف(أجزاء, نص(سعر_لقاء_خط(1000, 10)))
    ضيف(أجزاء, نص(مكونات_مطبخ_ناقصة([{"عدد": 10, "متوفر": 7}, {"عدد": 12, "متوفر": 9}])))
    ضيف(أجزاء, نص(نسبة_توفر_مطبخ([{"عدد": 10, "متوفر": 7}, {"عدد": 12, "متوفر": 9}])))
    ضيف(أجزاء, نص(زيارات_مسبح_باقية(20, 6)))
    ضيف(أجزاء, نص(سعر_زيارة_مسبح(1000, 20)))
    ضيف(أجزاء, نص(جلسات_تمرين_باقية([{"جلسات": 12, "أنجز": 7}, {"جلسات": 8, "أنجز": 5}])))
    ضيف(أجزاء, نص(نسبة_تمارين_منزلية([{"جلسات": 12, "أنجز": 7}, {"جلسات": 8, "أنجز": 5}])))
    ضيف(أجزاء, نص(إجمالي_ورشة_خزف(4, 600)))
    ضيف(أجزاء, نص(باقي_حساب_خزف(4, 600, 800)))
    ضيف(أجزاء, نص(كتب_رف_باقية([{"كتب": 40, "مرتبة": 31}, {"كتب": 16, "مرتبة": 16}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_كتب([{"كتب": 40, "مرتبة": 31}, {"كتب": 16, "مرتبة": 16}])))
    ضيف(أجزاء, نص(إجمالي_رحلة_نيلية_وجبات(6, 450, 6, 180)))
    ضيف(أجزاء, نص(نصيب_راكب_رحلة(6, 450, 6, 180)))
    ضيف(أجزاء, نص(أغراض_تخييم_ناقصة([{"عدد": 8, "جاهز": 7}, {"عدد": 5, "جاهز": 3}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_تخييم([{"عدد": 8, "جاهز": 7}, {"عدد": 5, "جاهز": 3}])))
    ضيف(أجزاء, نص(مباريات_تنس_باقية(16, 5)))
    ضيف(أجزاء, نص(سعر_مباراة_تنس(1600, 16)))
    ضيف(أجزاء, نص(صيانة_أجهزة_متأخرة([{"أيام_باقية": -6}, {"أيام_باقية": 24, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_صيانة_جهاز([{"أيام_باقية": -6}, {"أيام_باقية": 24}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_أت())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("90§18.3§تحت§30§60§فوق§5§تراجع§62.5§-30§80§فائض§"
            "3§28§360§64§12A§صح§12§زائدة عن الحد المعلن§4.5§"
            "8§100§4§87.5§4200§2100§6§81.3§7§100§6§72.7§"
            "14§50§8§60§2400§1600§9§83.9§3780§630§3§76.9§"
            "11§100§1§-6§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_أت()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_أت",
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
        print("  ✓ تطابق Java فعلي: دوال AT النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
