#!/usr/bin/env python3
# اختبارات موجة AQ (أندرويد وتصميم): نقاط مقارنة زوجية
# وأعمدة أفقية مرتبة وأشرطة نسبية مكدسة وهدف فعلي مدرج،
# منتقيات ارتفاع شريط علوي وعرض قائمة جانبية وحجم زر
# عائم ونسبة صورة بطاقة، حقلا كود خصم شكلي وحرارة غرفة
# يدوي، وبطاقات ولوحات زجاجية. حدود: المفسر حالة
# ومعاينة؛ الرسم والصور في APK، والبيانات المعطاة مش
# خدمات حقيقية، وكود الخصم تنسيق شكلي، ووصف حرارة
# الغرفة يدوي مش قياس حساس. غير مختبر على Galaxy A72.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_aq_android import (
    ANDROID_AQ_COMPONENTS, art_missing, art_percent, bike_share,
    bike_total, book_fair_total, book_fair_visitors, car_next,
    car_overdue, chess_left, chess_price, desk_done, desk_percent,
    drawing_left, drawing_price, driving_left, driving_percent,
    fab_size_dp, hotel_guest_share, hotel_total,
    image_ratio_percent, is_valid_discount, normalize_discount,
    paired_diff, paired_direction, paired_percent, photos_left,
    photos_percent, physio_balance, physio_deposit_percent,
    ranked_share, ranked_to_max, ranked_total, side_drawer_dp,
    stacked_dominant, stacked_share, stacked_total, study_files_left,
    study_files_percent, table_balance, table_minimum,
    target_left, target_percent, target_state, temperature_diff,
    temperature_label, top_bar_dp, workshop_missing,
    workshop_percent)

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
    assert paired_diff(80, 104) == 24
    assert paired_percent(80, 104) == 30
    assert paired_percent(0, 50) == 0
    assert paired_direction(120, 96) == "هبوط"
    assert paired_direction(70, 70) == "ثبات"
    assert ranked_share(45, 100) == 45
    assert ranked_to_max(25, 50) == 50
    assert ranked_total([["أكل", 45], ["دراسة", 20]]) == 65
    assert stacked_share(55, 100) == 55
    assert stacked_total(20, 55, 25) == 100
    assert stacked_dominant(20, 55, 25) == "ثاني"
    assert target_percent(75, 100) == 75
    assert target_percent(120, 100) == 120
    assert target_left(75, 100) == 25
    assert target_state(64, 80) == "قريب"
    assert target_state(30, 30) == "وصل"
    assert target_state(40, 100) == "لسه"
    assert top_bar_dp("مريح") == 68
    assert top_bar_dp("عملاق") == -1
    assert side_drawer_dp("واسعة") == 320
    assert fab_size_dp("كبير") == 64
    assert image_ratio_percent("عريضة") == 150
    assert normalize_discount("sale ٢٠٢٦") == "SALE-2026"
    assert normalize_discount("SA-2026") == ""
    assert is_valid_discount("SALE2026")
    assert temperature_label(10) == "باردة جداً"
    assert temperature_label(18) == "باردة"
    assert temperature_label(24) == "مريحة"
    assert temperature_label(28) == "دافئة"
    assert temperature_label(31) == "حارة"
    assert temperature_label(60) == "غير محسوبة"
    assert temperature_diff(31) == 8
    assert book_fair_total(2, 1, 120, 60) == 300
    assert book_fair_visitors(2, 1) == 3
    assert desk_done([{"دقائق": 15, "تم": True},
                      {"دقائق": 20}]) == 15
    assert desk_percent([{"دقائق": 15, "تم": True},
                         {"دقائق": 20}]) == 42.9
    assert physio_balance(700, 200) == 500
    assert physio_deposit_percent(200, 700) == 28.6
    assert car_overdue([{"أيام_باقية": -4},
                        {"أيام_باقية": 9, "تم": True}]) == 1
    assert car_next([{"أيام_باقية": -4},
                     {"أيام_باقية": 9}]) == -4
    assert hotel_total(3, 1800) == 5400
    assert hotel_guest_share(3, 1800, 2) == 2700
    assert study_files_left(
        [{"ملفات": 40, "مصنفة": 28},
         {"ملفات": 30, "مصنفة": 30}]) == 12
    assert study_files_percent(
        [{"ملفات": 40, "مصنفة": 28},
         {"ملفات": 30, "مصنفة": 30}]) == 82.9
    assert drawing_left(16, 6) == 10
    assert drawing_price(1600, 16) == 100
    assert workshop_missing(
        [{"عدد": 24, "سليم": 21}, {"عدد": 12, "سليم": 9}]) == 6
    assert workshop_percent(
        [{"عدد": 24, "سليم": 21},
         {"عدد": 12, "سليم": 9}]) == 83.3
    assert bike_total(3, 60, 2) == 360
    assert bike_share(3, 60, 2) == 180
    assert art_missing(
        [{"عدد": 12, "جاهز": 10}, {"عدد": 8, "جاهز": 8}]) == 2
    assert art_percent(
        [{"عدد": 12, "جاهز": 10}, {"عدد": 8, "جاهز": 8}]) == 90
    assert table_minimum(4, 250) == 1000
    assert table_balance(4, 250, 300) == 700
    assert driving_left(
        [{"حصص": 10, "حضر": 7}, {"حصص": 6, "حضر": 2}]) == 7
    assert driving_percent(
        [{"حصص": 10, "حضر": 7},
         {"حصص": 6, "حضر": 2}]) == 56.3
    assert chess_left(16, 6) == 10
    assert chess_price(960, 16) == 60
    assert photos_left(
        [{"صور": 120, "مرتبة": 84},
         {"صور": 80, "مرتبة": 80}]) == 36
    assert photos_percent(
        [{"صور": 120, "مرتبة": 84},
         {"صور": 80, "مرتبة": 80}]) == 82
    assert len(ANDROID_AQ_COMPONENTS) == 24
    assert len(set(ANDROID_AQ_COMPONENTS)) == 24
check("دوال نقية AQ: قيم وحدود", _pure)


def _charts():
    out = run("""
متغير زوجية = رسم_نقاط_مقارنة_زوجية([["مبيعات", 80, 104], ["زيارات", 120, 96]])
اطبع أوسع_نقاط_زوجية(زوجية)["اسم"]
اطبع قيمة_نقاط_زوجية(زوجية)[0]["اتجاه"]
حدث_نقاط_زوجية(زوجية, [["جديد", 50, 80], ["قديم", 90, 60]])
اطبع أوسع_نقاط_زوجية(زوجية)["اسم"]
متغير مرتبة = رسم_أعمدة_أفقية_مرتبة([["مواصلات", 25], ["أكل", 45], ["ترفيه", 10], ["دراسة", 20]])
اطبع أعلى_عمود_مرتب(مرتبة)["اسم"]
اطبع قيمة_أعمدة_مرتبة(مرتبة)[0]["حصة"]
اطبع قيمة_أعمدة_مرتبة(مرتبة)[1]["رتبة"]
متغير نسبية = رسم_أشرطة_نسبية_مكدسة([{"اسم": "السبت", "أول": 50, "ثاني": 30, "ثالث": 20}, {"اسم": "الأحد", "أول": 20, "ثاني": 55, "ثالث": 25}])
اطبع أكبر_شريط_نسبي(نسبية)["اسم"]
اطبع قيمة_أشرطة_نسبية(نسبية)[1]["مهيمن"]
متغير هدف = رسم_هدف_فعلي_مدرج([["مذاكرة", 75, 100], ["قراءة", 27, 30]])
اطبع أقرب_هدف_فعلي(هدف)["اسم"]
اطبع أقرب_هدف_فعلي(هدف)["حالة"]
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["مبيعات", "صعود", "جديد", "أكل", "45", "2",
                     "السبت", "ثاني", "قراءة", "قريب"], lines
check("رسوم AQ بالمفسر: حالة وتحديث ومقاييس", _charts)


def _pickers_inputs():
    out = run("""
متغير شريط = منتقي_ارتفاع_شريط_علوي("شريط", "مريح")
اطبع ارتفاع_شريط_منتقي(شريط)
عين_ارتفاع_شريط(شريط, "واسع")
اطبع قيمة_ارتفاع_شريط(شريط)
متغير قائمة_جانبية = منتقي_عرض_قائمة_جانبية("قائمة")
اطبع قيمة_عرض_قائمة_جانبية(قائمة_جانبية)
اطبع عرض_قائمة_جانبية_منتقي(قائمة_جانبية)
متغير زر_عائم = منتقي_حجم_زر_عائم("زر", "كبير")
اطبع حجم_زر_عائم_منتقي(زر_عائم)
متغير نسبة = منتقي_نسبة_صورة_بطاقة("نسبة", "عريضة")
اطبع نسبة_صورة_منتقي(نسبة)
متغير كود = حقل_كود_خصم_شكلي("كود", "sale 2026")
اطبع قيمة_كود_خصم(كود)
اطبع هل_كود_خصم_صحيح(كود)
عين_كود_خصم(كود, "")
اطبع هل_كود_خصم_صحيح(كود)
متغير حرارة = حقل_حرارة_غرفة_يدوي("حرارة", 24)
اطبع قيمة_حرارة_غرفة(حرارة)["وصف"]
عين_حرارة_غرفة(حرارة, 31)
اطبع وصف_حرارة_غرفة_حقل(حرارة)
اطبع قيمة_حرارة_غرفة(حرارة)["فرق"]
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["68", "واسع", "متوازنة", "280", "64", "150",
                     "SALE-2026", "صح", "غلط", "مريحة", "حارة",
                     "8"], lines
check("منتقيات وحقول AQ بالمفسر", _pickers_inputs)


def _boards():
    out = run("""
متغير مكتب = لوحة_تنظيف_مكتب_أسبوعي([{"اسم": "سطح", "دقائق": 15, "تم": صح}, {"اسم": "أدراج", "دقائق": 20}])
اطبع دقائق_تنظيف_مكتب_لوحة(مكتب)
بدل_تم_تنظيف_مكتب(مكتب, "أدراج")
اطبع دقائق_تنظيف_مكتب_لوحة(مكتب)
متغير سيارة = لوحة_فحص_سيارة_شهري([{"اسم": "زيت", "أيام_باقية": -4}, {"اسم": "كاوتش", "أيام_باقية": 9}])
اطبع متأخرات_فحص_سيارة_لوحة(سيارة)
بدل_تم_فحص_سيارة(سيارة, "زيت")
اطبع متأخرات_فحص_سيارة_لوحة(سيارة)
متغير ملفات = لوحة_تنظيم_ملفات_دراسية([{"اسم": "رياضيات", "ملفات": 40, "مصنفة": 28}])
صنف_ملف_دراسي(ملفات, "رياضيات", 4)
اطبع باقي_ملفات_دراسية_لوحة(ملفات)
متغير ورشة = لوحة_جرد_أدوات_ورشة([{"اسم": "مفاتيح", "عدد": 24, "سليم": 21}])
زود_أدوات_سليمة(ورشة, "مفاتيح", 2)
اطبع ناقص_أدوات_ورشة_لوحة(ورشة)
متغير أدوات = لوحة_تجهيز_حقيبة_أدوات_رسم([{"اسم": "فرش", "عدد": 8, "جاهز": 5}])
جهز_أداة_رسم(أدوات, "فرش", 3)
اطبع ناقص_أدوات_رسم_لوحة(أدوات)
متغير قيادة = لوحة_متابعة_دروس_قيادة([{"اسم": "أساسيات", "حصص": 10, "حضر": 7}])
احضر_حصة_قيادة(قيادة, "أساسيات")
اطبع باقي_حصص_قيادة_لوحة(قيادة)
متغير صور = لوحة_ترتيب_صور_عائلية([{"اسم": "رحلات", "صور": 120, "مرتبة": 84}])
رتب_صور_عائلية(صور, "رحلات", 16)
اطبع باقي_صور_عائلية_لوحة(صور)
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["15", "35", "1", "0", "8", "1", "0", "2",
                     "20"], lines
check("لوحات AQ بالمفسر: إجراءات ومقاييس", _boards)


def _cards():
    out = run("""
متغير معرض = بطاقة_تذكرة_معرض_كتاب("معرض", 2, 1, 120, 60)
اطبع إجمالي_معرض_بطاقة(معرض)
اطبع بدل_جاهزية_معرض(معرض)
متغير علاج = بطاقة_موعد_علاج_طبيعي("مركز", "جلسة متابعة", 700, 45, 200)
اطبع باقي_علاج_بطاقة(علاج)
اطبع بدل_تأكيد_علاج(علاج)
متغير فندق = بطاقة_حجز_غرفة_فندق("فندق", 3, 1800, 2)
اطبع إجمالي_فندق_بطاقة(فندق)
اطبع قيمة_غرفة_فندق(فندق)["نصيب_ضيف"]
متغير رسم = بطاقة_اشتراك_دورة_رسم("دورة", 16, 6, 1600)
احضر_حصة_رسم(رسم)
اطبع باقي_حصص_رسم_بطاقة(رسم)
متغير دراجة = بطاقة_تأجير_دراجة_هوائية("دراجات", 3, 60, 2)
اطبع إجمالي_دراجة_بطاقة(دراجة)
اطبع بدل_جاهزية_دراجة(دراجة)
متغير طاولة = بطاقة_حجز_طاولة_مطعم("مطعم", 4, 250, 300)
اطبع باقي_طاولة_مطعم_بطاقة(طاولة)
اطبع بدل_تأكيد_طاولة(طاولة)
متغير شطرنج = بطاقة_اشتراك_نادي_شطرنج("نادي", 16, 6, 960)
احضر_لقاء_شطرنج(شطرنج)
اطبع لقاءات_شطرنج_بطاقة(شطرنج)
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["300", "صح", "500", "صح", "5400", "2700",
                     "9", "360", "صح", "700", "صح", "9"], lines
check("بطاقات AQ بالمفسر: إجراءات ومقاييس", _cards)


def _callbacks():
    out = run("""
متغير سجل = []
متغير شريط = منتقي_ارتفاع_شريط_علوي("شريط", "متوازن", دالة(ق) { ضيف(سجل, ق) })
عين_ارتفاع_شريط(شريط, "مريح")
عين_ارتفاع_شريط(شريط, "مريح")
متغير معرض = بطاقة_تذكرة_معرض_كتاب("معرض", 2, 1, 120, 60, دالة(ق) { ضيف(سجل, نص(ق)) })
بدل_جاهزية_معرض(معرض)
متغير شطرنج = بطاقة_اشتراك_نادي_شطرنج("نادي", 16, 6, 960, دالة(ق) { ضيف(سجل, نص(ق["باقية"])) })
احضر_لقاء_شطرنج(شطرنج)
اطبع طول(سجل)
اطبع سجل[0]
اطبع سجل[1]
اطبع سجل[2]
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["3", "مريح", "صح", "9"], lines
check("ردود AQ: عند التغيير بس", _callbacks)


def _errors():
    expect_error('متغير س = رسم_أعمدة_أفقية_مرتبة([["أ", 0], ["ب", 0]])',
                 "مجموع الأعمدة")
    expect_error('متغير س = رسم_هدف_فعلي_مدرج([["أ", 10, 0]])',
                 "لازم يكون موجباً")
    expect_error('متغير س = رسم_أشرطة_نسبية_مكدسة([["أ", 0, 0, 0], ["ب", 1, 1, 1]])',
                 "مجموع الشريط")
    expect_error('متغير س = منتقي_حجم_زر_عائم("ز", "عملاق")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_كود_خصم_شكلي("ك", "XYZ")',
                 "SALE-2026")
    expect_error('متغير س = حقل_حرارة_غرفة_يدوي("ح", 60)',
                 "-10..50")
    expect_error('متغير س = لوحة_تنظيم_ملفات_دراسية([{"اسم": "ر", "ملفات": 10, "مصنفة": 12}])',
                 "بين صفر وعددها")
    expect_error('متغير س = بطاقة_حجز_غرفة_فندق("ف", 0, 100, 2)',
                 "1..60")
    expect_error('متغير س = بطاقة_موعد_علاج_طبيعي("ع", "جلسة", 700, 5, 0)',
                 "10..180")
    # فحص دلالي للحرفيات قبل التشغيل
    expect_error("""
تطبيق "فحص" {
    صفحة "ر" {
        متغير س = منتقي_نسبة_صورة_بطاقة("نسبة", "بانوراما")
    }
}
""", "اختيار مش معروف")
check("أخطاء AQ عربية: مفسر وفحص دلالي", _errors)


def _english():
    out = run("""
متغير ranked = ranked_horizontal_bars([["food", 45], ["study", 20]])
اطبع ranked_bars_top(ranked)["اسم"]
اطبع normalize_discount_code("sale2026")
اطبع طول(android_aq_components())
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["food", "SALE-2026", "24"], lines
check("أسماء إنجليزية AQ", _english)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير زوجية = رسم_نقاط_مقارنة_زوجية([["أ", 80, 104], ["ب", 120, 96]])
        متغير مرتبة = رسم_أعمدة_أفقية_مرتبة([["أ", 45], ["ب", 20]])
        متغير نسبية = رسم_أشرطة_نسبية_مكدسة([["أ", 50, 30, 20], ["ب", 20, 55, 25]])
        متغير هدف = رسم_هدف_فعلي_مدرج([["أ", 75, 100]])
        متغير شريط = منتقي_ارتفاع_شريط_علوي("شريط")
        متغير قائمة_جانبية = منتقي_عرض_قائمة_جانبية("قائمة")
        متغير زر_عائم = منتقي_حجم_زر_عائم("زر")
        متغير نسبة = منتقي_نسبة_صورة_بطاقة("نسبة")
        متغير كود = حقل_كود_خصم_شكلي("كود")
        متغير حرارة = حقل_حرارة_غرفة_يدوي("حرارة")
        متغير معرض = بطاقة_تذكرة_معرض_كتاب("معرض", 2, 1)
        متغير مكتب = لوحة_تنظيف_مكتب_أسبوعي(["سطح"])
        متغير علاج = بطاقة_موعد_علاج_طبيعي("مركز", "جلسة", 700, 45)
        متغير سيارة = لوحة_فحص_سيارة_شهري(["زيت"])
        متغير فندق = بطاقة_حجز_غرفة_فندق("فندق", 3, 1800)
        متغير ملفات = لوحة_تنظيم_ملفات_دراسية(["رياضيات"])
        متغير رسم = بطاقة_اشتراك_دورة_رسم("دورة", 16, 6)
        متغير ورشة = لوحة_جرد_أدوات_ورشة(["مفاتيح"])
        متغير دراجة = بطاقة_تأجير_دراجة_هوائية("دراجات", 3, 60)
        متغير أدوات = لوحة_تجهيز_حقيبة_أدوات_رسم(["فرش"])
        متغير طاولة = بطاقة_حجز_طاولة_مطعم("مطعم", 4, 250)
        متغير قيادة = لوحة_متابعة_دروس_قيادة(["أساسيات"])
        متغير شطرنج = بطاقة_اشتراك_نادي_شطرنج("نادي", 16, 6)
        متغير صور = لوحة_ترتيب_صور_عائلية(["رحلات"])
        اطبع(قيمة_أعمدة_مرتبة(مرتبة))
        اطبع(نظف_كود_خصم_شكلي("SALE2026"))
        اطبع(طول(مكونات_أندرويد_أق()))
    }
}
""")
    for needle in ("SahlWaveAQ.pairedComparisonDots(",
                   "SahlWaveAQ.rankedHorizontalBars(",
                   "SahlWaveAQ.stackedPercentBars(",
                   "SahlWaveAQ.gradedTargetActual(",
                   "SahlWaveAQ.topBarHeightPicker(",
                   "SahlWaveAQ.sideDrawerWidthPicker(",
                   "SahlWaveAQ.fabSizePicker(",
                   "SahlWaveAQ.imageRatioPicker(",
                   "SahlWaveAQ.formalDiscountCodeInput(",
                   "SahlWaveAQ.manualRoomTemperatureInput(",
                   "SahlWaveAQ.bookFairTicketCard(",
                   "SahlWaveAQ.weeklyDeskCleaningBoard(",
                   "SahlWaveAQ.physiotherapyAppointmentCard(",
                   "SahlWaveAQ.monthlyCarCheckBoard(",
                   "SahlWaveAQ.hotelRoomCard(",
                   "SahlWaveAQ.studyFilesBoard(",
                   "SahlWaveAQ.drawingCourseCard(",
                   "SahlWaveAQ.workshopInventoryBoard(",
                   "SahlWaveAQ.bikeRentalCard(",
                   "SahlWaveAQ.artToolsBagBoard(",
                   "SahlWaveAQ.restaurantTableCard(",
                   "SahlWaveAQ.drivingLessonsBoard(",
                   "SahlWaveAQ.chessClubCard(",
                   "SahlWaveAQ.familyPhotosBoard(",
                   "SahlWaveAQ.rankedBarsValue(",
                   "SahlWaveAQ.normalizeDiscountCode(",
                   "import com.sahl.runtime.SahlWaveAQ;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة AQ", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-aq-studio")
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
    for comp in ANDROID_AQ_COMPONENTS:
        assert comp in src, comp
check("مثال AQ: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_أق() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(فرق_نقاط_زوجية(80, 104)))
    ضيف(أجزاء, نص(نسبة_نقاط_زوجية(80, 104)))
    ضيف(أجزاء, اتجاه_نقاط_زوجية(120, 96))
    ضيف(أجزاء, نص(حصة_عمود_مرتب(45, 100)))
    ضيف(أجزاء, نص(نسبة_لأكبر_مرتب(25, 50)))
    ضيف(أجزاء, نص(مجموع_أعمدة_مرتبة([["أكل", 45], ["دراسة", 20]])))
    ضيف(أجزاء, نص(حصة_شريط_نسبي(55, 100)))
    ضيف(أجزاء, نص(مجموع_شريط_نسبي(20, 55, 25)))
    ضيف(أجزاء, مهيمن_شريط_نسبي(20, 55, 25))
    ضيف(أجزاء, نص(نسبة_هدف_فعلي(75, 100)))
    ضيف(أجزاء, نص(باقي_هدف_فعلي(75, 100)))
    ضيف(أجزاء, حالة_هدف_فعلي(64, 80))
    ضيف(أجزاء, نص(ارتفاع_شريط_علوي_قيمة("مريح")))
    ضيف(أجزاء, نص(عرض_قائمة_جانبية_قيمة("واسعة")))
    ضيف(أجزاء, نص(حجم_زر_عائم_قيمة("كبير")))
    ضيف(أجزاء, نص(نسبة_صورة_بطاقة_قيمة("عريضة")))
    ضيف(أجزاء, نظف_كود_خصم_شكلي("sale ٢٠٢٦"))
    ضيف(أجزاء, نص(هل_كود_خصم_شكلي("SALE-2026")))
    ضيف(أجزاء, وصف_حرارة_غرفة_يدوي(31))
    ضيف(أجزاء, نص(فرق_حرارة_عن_مريح(31)))
    ضيف(أجزاء, نص(إجمالي_تذاكر_معرض_كتاب(2, 1, 120, 60)))
    ضيف(أجزاء, نص(عدد_زوار_معرض_كتاب(2, 1)))
    ضيف(أجزاء, نص(دقائق_تنظيف_مكتب_منجزة([{"دقائق": 15, "تم": صح}, {"دقائق": 20}])))
    ضيف(أجزاء, نص(نسبة_تنظيف_مكتب([{"دقائق": 15, "تم": صح}, {"دقائق": 20}])))
    ضيف(أجزاء, نص(باقي_حساب_علاج_طبيعي(700, 200)))
    ضيف(أجزاء, نص(نسبة_عربون_علاج_طبيعي(200, 700)))
    ضيف(أجزاء, نص(فحوص_سيارة_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 9, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_سيارة([{"أيام_باقية": -4}, {"أيام_باقية": 9}])))
    ضيف(أجزاء, نص(إجمالي_غرفة_فندق(3, 1800)))
    ضيف(أجزاء, نص(نصيب_ضيف_فندق(3, 1800, 2)))
    ضيف(أجزاء, نص(ملفات_دراسية_باقية([{"ملفات": 40, "مصنفة": 28}, {"ملفات": 30, "مصنفة": 30}])))
    ضيف(أجزاء, نص(نسبة_تصنيف_ملفات([{"ملفات": 40, "مصنفة": 28}, {"ملفات": 30, "مصنفة": 30}])))
    ضيف(أجزاء, نص(حصص_رسم_باقية(16, 6)))
    ضيف(أجزاء, نص(سعر_حصة_رسم(1600, 16)))
    ضيف(أجزاء, نص(أدوات_ورشة_ناقصة([{"عدد": 24, "سليم": 21}, {"عدد": 12, "سليم": 9}])))
    ضيف(أجزاء, نص(نسبة_أدوات_سليمة([{"عدد": 24, "سليم": 21}, {"عدد": 12, "سليم": 9}])))
    ضيف(أجزاء, نص(إجمالي_تأجير_دراجة(3, 60, 2)))
    ضيف(أجزاء, نص(نصيب_راكب_دراجة(3, 60, 2)))
    ضيف(أجزاء, نص(أدوات_رسم_ناقصة([{"عدد": 12, "جاهز": 10}, {"عدد": 8, "جاهز": 8}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_أدوات_رسم([{"عدد": 12, "جاهز": 10}, {"عدد": 8, "جاهز": 8}])))
    ضيف(أجزاء, نص(حد_أدنى_طاولة_مطعم(4, 250)))
    ضيف(أجزاء, نص(باقي_حد_طاولة_مطعم(4, 250, 300)))
    ضيف(أجزاء, نص(حصص_قيادة_باقية([{"حصص": 10, "حضر": 7}, {"حصص": 6, "حضر": 2}])))
    ضيف(أجزاء, نص(نسبة_حصص_قيادة([{"حصص": 10, "حضر": 7}, {"حصص": 6, "حضر": 2}])))
    ضيف(أجزاء, نص(لقاءات_شطرنج_باقية(16, 6)))
    ضيف(أجزاء, نص(سعر_لقاء_شطرنج(960, 16)))
    ضيف(أجزاء, نص(صور_عائلية_باقية([{"صور": 120, "مرتبة": 84}, {"صور": 80, "مرتبة": 80}])))
    ضيف(أجزاء, نص(نسبة_ترتيب_صور([{"صور": 120, "مرتبة": 84}, {"صور": 80, "مرتبة": 80}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_أق())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("24§30§هبوط§45§50§65§55§100§ثاني§75§25§قريب§68§320§"
            "64§150§SALE-2026§صح§حارة§8§300§3§15§42.9§500§28.6§"
            "1§-4§5400§2700§12§82.9§10§100§6§83.3§360§180§2§90§"
            "1000§700§7§56.3§10§60§36§82§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_أق()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_أق",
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
        print("  ✓ تطابق Java فعلي: دوال AQ النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
