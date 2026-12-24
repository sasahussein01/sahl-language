#!/usr/bin/env python3
# اختبارات موجة AH (أندرويد وتصميم): شريط خطأ وفقاعات ومثلث
# ومجرى، منتقيات حدود وحشو وفاصل وعتامة، حقلا لوحة ونبض،
# وبطاقات ولوحات زجاجية. حدود: المفسر حالة ومعاينة؛ الرسم
# والصور في APK، والبيانات المعطاة مش خدمات حقيقية، واللوحة
# تنسيق شكلي، ومنطقة النبض وصف تقريبي مش قياس طبي.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_ah_android import (
    ANDROID_AH_COMPONENTS, ac_maintenance_status, ac_months_left,
    barber_duration_text, barber_total_with_tip, border_width_dp,
    bubble_names_sorted, bubble_radius, camping_per_person,
    camping_total, card_padding_dp, divider_style_dp, error_range,
    glass_opacity_percent, irrigation_due_count,
    irrigation_due_liters, is_valid_egyptian_plate,
    language_conversation_percent, language_minutes_done,
    market_basket_total, market_basket_weight,
    measurement_error_percent, normalize_egyptian_plate,
    novel_chapters_percent, novel_pages_left, parcel_progress_percent,
    parcel_stage_name, pulse_beat_seconds, pulse_zone_label,
    running_longest_km, running_total_km, stream_peak, stream_totals,
    ternary_percents, ternary_point, yoga_class_price,
    yoga_classes_left)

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
    assert error_range(50, 5) == [45, 55]
    assert error_range(3, 10) == [0, 13]
    assert measurement_error_percent(50, 5) == 10
    assert measurement_error_percent(0, 5) == 0
    assert bubble_radius(100, 100) == 28
    assert bubble_radius(25, 100) == 16
    assert bubble_radius(0, 100) == 4
    assert bubble_names_sorted(
        [["أ", 10, 10, 5], ["ب", 20, 20, 50]]) == ["ب", "أ"]
    assert ternary_percents(50, 30, 20) == [50, 30, 20]
    assert ternary_percents(0, 0, 0) == [0, 0, 0]
    assert ternary_point(50, 30, 20) == [55, 50]
    assert ternary_point(100, 0, 0) == [50, 0]
    assert stream_totals(
        [["أ", [1, 2, 3]], ["ب", [4, 5, 6]]]) == [6, 15]
    assert stream_peak([3, 9, 4]) == 9
    assert border_width_dp("واضحة") == 3
    assert border_width_dp("سميكة") == -1
    assert card_padding_dp("واسع") == 24
    assert divider_style_dp("مسافة_هادية") == 8
    assert glass_opacity_percent("ثابتة") == 90
    assert normalize_egyptian_plate("سصع١٢٣٤") == "س ص ع - 1234"
    assert normalize_egyptian_plate("س ص 123") == "س ص - 123"
    assert not is_valid_egyptian_plate("ABC1234")
    assert pulse_zone_label(72) == "راحة"
    assert pulse_zone_label(145) == "متوسط"
    assert pulse_zone_label(10) == "غير محسوب"
    assert pulse_beat_seconds(60) == 1
    assert irrigation_due_count([
        {"كل_أيام": 3, "مر_أيام": 4},
        {"كل_أيام": 7, "مر_أيام": 2}]) == 1
    assert irrigation_due_liters([
        {"كل_أيام": 3, "مر_أيام": 4, "لترات": 12},
        {"كل_أيام": 7, "مر_أيام": 2, "لترات": 20}]) == 12
    assert parcel_stage_name(2) == "في الطريق"
    assert parcel_stage_name(9) == ""
    assert parcel_progress_percent(2) == 50
    assert barber_total_with_tip(200, 10) == 220
    assert barber_duration_text(75) == "1 ساعة و15 دقيقة"
    assert barber_duration_text(45) == "45 دقيقة"
    assert yoga_classes_left(12, 15) == 0
    assert yoga_class_price(1200, 12) == 100
    assert market_basket_total([
        {"كيلو": 2, "سعر_كيلو": 30},
        {"كيلو": 1, "سعر_كيلو": 20}]) == 80
    assert market_basket_weight([
        {"كيلو": 2}, {"كيلو": 1.5}]) == 3.5
    assert language_minutes_done([
        {"دقائق": 10, "تم": True},
        {"دقائق": 15, "تم": False}]) == 10
    assert language_conversation_percent([
        {"دقائق": 10, "تم": True},
        {"دقائق": 10, "تم": False}]) == 50
    assert ac_months_left(5, 6) == 1
    assert ac_maintenance_status(6, 6) == "مستحقة الآن"
    assert ac_maintenance_status(1, 6) == "لسه بدري"
    assert camping_total(2, 3, 100) == 600
    assert camping_per_person(2, 100) == 200
    assert running_total_km([
        {"كيلومترات": 5}, {"كيلومترات": 8}]) == 13
    assert running_longest_km([
        {"كيلومترات": 5}, {"كيلومترات": 8}]) == 8
    assert novel_chapters_percent(6, 24) == 25
    assert novel_pages_left(24, 6, 12) == 216
    assert len(ANDROID_AH_COMPONENTS) == 20
    assert len(set(ANDROID_AH_COMPONENTS)) == 20
check("دوال نقية: خطأ وفقاعات ومثلث ومجرى ولوحة ونبض وبطاقات",
      _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير خطأ = رسم_أعمدة_شريط_خطأ([
    {"عنوان": "أ", "قيمة": 50, "خطأ": 5},
    {"عنوان": "ب", "قيمة": 80, "خطأ": 20}],
    دالة(ق) { ضيف(سجل, طول(ق)) })
اطبع(أوسع_مدى_خطأ(خطأ)["عنوان"] + "|" + نص(قيمة_أعمدة_شريط_خطأ(خطأ)[0]["مرتفع"]))
حدث_أعمدة_شريط_خطأ(خطأ, [["ج", 10, 1], ["د", 30, 3]])
اطبع(أوسع_مدى_خطأ(خطأ)["مدى"])
متغير فقاعات = رسم_مصفوفة_فقاعات([
    ["صغيرة", 20, 30, 25], ["كبيرة", 70, 60, 100]])
اطبع(أكبر_فقاعة_مصفوفة(فقاعات)["اسم"] + "|" + نص(قيمة_مصفوفة_فقاعات(فقاعات)[0]["نصف_قطر"]))
حدث_مصفوفة_فقاعات(فقاعات, [["أ", 10, 10, 10], ["ب", 90, 90, 40]])
اطبع(أكبر_فقاعة_مصفوفة(فقاعات)["حجم"])
متغير مثلث = رسم_مثلث_نسب([
    ["متوازن", 40, 30, 30], ["حاد", 90, 5, 5]])
اطبع(مهيمن_مثلث_نسب(مثلث)["اسم"] + "|" + نص(قيمة_مثلث_نسب(مثلث)[0]["نقطة"][0]))
حدث_مثلث_نسب(مثلث, [["أ", 10, 80, 10], ["ب", 20, 20, 60]])
اطبع(مهيمن_مثلث_نسب(مثلث)["مهيمن"])
متغير مجرى = رسم_مجرى_طبقات([
    ["قراءة", [2, 4, 6]], ["رياضة", [5, 5, 5]]])
اطبع(أسمك_طبقة_مجرى(مجرى)["اسم"] + "|" + نص(قيمة_مجرى_طبقات(مجرى)[0]["مجموع"]))
حدث_مجرى_طبقات(مجرى, [["أ", [10, 10, 10]], ["ب", [1, 2, 3]]])
اطبع(أسمك_طبقة_مجرى(مجرى)["مجموع"])
اطبع(سجل)
""")
    assert "ب|55" in out and "\n6\n" in out, out
    assert "كبيرة|16" in out and "\n40\n" in out, out
    assert "حاد|50" in out and "\nب\n" in out, out
    assert "رياضة|12" in out and "\n30\n" in out, out
    assert "[2]" in out, out
check("رسوم: شريط خطأ وفقاعات ومثلث نسب ومجرى طبقات", _charts)


def _forms():
    out = run("""
متغير سجل = []
متغير حدود = منتقي_سماكة_حدود_واجهة("الحدود", "عادية",
    دالة(ق) { ضيف(سجل, ق) })
اطبع(قيمة_سماكة_حدود(حدود) + "|" + نص(سماكة_حدود_منتقي(حدود)))
عين_سماكة_حدود(حدود, "واضحة")
عين_سماكة_حدود(حدود, "واضحة")
اطبع(سماكة_حدود_منتقي(حدود))
متغير حشو = منتقي_حشو_بطاقة_داخلي("الحشو", "واسع")
اطبع(حشو_بطاقة_منتقي(حشو))
عين_حشو_بطاقة(حشو, "مضغوط")
اطبع(قيمة_حشو_بطاقة(حشو))
متغير فاصل_قائمة = منتقي_نمط_فاصل_قائمة("الفاصل", "خط_واضح")
اطبع(مقاس_فاصل_منتقي(فاصل_قائمة))
عين_نمط_فاصل(فاصل_قائمة, "بدون")
اطبع(قيمة_نمط_فاصل(فاصل_قائمة) + "|" + نص(مقاس_فاصل_منتقي(فاصل_قائمة)))
متغير عتامة = منتقي_عتامة_بطاقة_زجاجية("العتامة", "ثابتة")
اطبع(نسبة_عتامة_منتقي(عتامة))
عين_عتامة_زجاج(عتامة, "شفافة")
اطبع(قيمة_عتامة_زجاج(عتامة))
متغير لوحة = حقل_لوحة_سيارة_مصرية("اللوحة", "سصع١٢٣٤")
اطبع(قيمة_لوحة_سيارة(لوحة) + "|" + نص(هل_لوحة_سيارة_صحيحة(لوحة)))
عين_لوحة_سيارة(لوحة, "أ ب 987")
اطبع(قيمة_لوحة_سيارة(لوحة))
متغير نبض = حقل_نبض_قلب_يدوي("النبض", 72)
اطبع(قيمة_نبض_قلب(نبض)["نبض"] + "|" + منطقة_نبض_حقل(نبض))
عين_نبض_قلب(نبض, 145)
اطبع(منطقة_نبض_حقل(نبض))
اطبع(سجل)
""")
    assert "عادية|2" in out and "\n3\n" in out, out
    assert "\n24\n" in out and "\nمضغوط\n" in out, out
    assert "\n2\n" in out and "بدون|0" in out, out
    assert "\n90\n" in out and "\nشفافة\n" in out, out
    assert "س ص ع - 1234|صح" in out, out
    assert "أ ب - 987" in out, out
    assert "72|راحة" in out and "\nمتوسط\n" in out, out
    assert "[واضحة]" in out, out
check("منتقيات وحقول: حدود وحشو وفاصل وعتامة ولوحة ونبض",
      _forms)


def _cards():
    out = run("""
متغير ري = لوحة_ري_حديقة_أسبوعية([
    {"اسم": "طماطم", "كل_أيام": 3, "مر_أيام": 4, "لترات": 12},
    {"اسم": "ورد", "كل_أيام": 7, "مر_أيام": 2, "لترات": 5}])
اطبع(لترات_ري_لوحة(ري))
أكمل_ري_حديقة(ري, "طماطم")
اطبع(لترات_ري_لوحة(ري) + "|" + نص(قيمة_ري_حديقة(ري)[0]["باقي_أيام"]))
متغير طرد = بطاقة_تتبع_طرد_بريدي_زجاجية("كتاب", "EG123", 2, 2, "images/hero.jpg")
اطبع(مرحلة_طرد_بطاقة(طرد) + "|" + نص(قيمة_تتبع_طرد(طرد)["نسبة"]))
تقدم_مرحلة_طرد(طرد)
اطبع(مرحلة_طرد_بطاقة(طرد) + "|" + نص(قيمة_تتبع_طرد(طرد)["باقي_أيام"]))
متغير حلاقة = بطاقة_موعد_حلاقة_زجاجية("أحمد", "قص وذقن", 200, 75, 10)
اطبع(إجمالي_حلاقة_بطاقة(حلاقة) + "|" + قيمة_موعد_حلاقة(حلاقة)["مدة"])
بدل_تأكيد_حلاقة(حلاقة)
اطبع(قيمة_موعد_حلاقة(حلاقة)["مؤكد"])
متغير يوغا = بطاقة_حصص_يوغا_شهرية("يوغا الصباح", 12, 5, 1200)
اطبع(حصص_يوغا_بطاقة(يوغا) + "|" + نص(قيمة_حصص_يوغا(يوغا)["سعر_حصة"]))
سجل_حصة_يوغا(يوغا)
اطبع(حصص_يوغا_بطاقة(يوغا))
متغير سلة = سلة_خضار_سوق_أسبوعية([
    {"اسم": "طماطم", "كيلو": 2, "سعر_كيلو": 30},
    {"اسم": "خيار", "كيلو": 1, "سعر_كيلو": 20, "تم": صح}])
اطبع(إجمالي_سلة_بطاقة(سلة))
بدل_تم_خضار(سلة, "طماطم")
اطبع(قيمة_سلة_خضار(سلة)[0]["تم"])
متغير لغة = لوحة_محادثة_لغة_يومية([
    {"اسم": "تحية", "دقائق": 10, "تم": صح},
    {"اسم": "سوق", "دقائق": 15}])
اطبع(دقائق_محادثة_لوحة(لغة))
بدل_تم_محادثة_لغة(لغة, "سوق")
اطبع(دقائق_محادثة_لوحة(لغة))
متغير مكيف = بطاقة_صيانة_مكيف_موسمية("مكيف الصالة", 5, 6, 450)
اطبع(باقي_شهور_مكيف(مكيف) + "|" + قيمة_صيانة_مكيف(مكيف)["حالة"])
أكمل_صيانة_مكيف(مكيف)
اطبع(باقي_شهور_مكيف(مكيف))
متغير تخييم = بطاقة_تخييم_ليلة_زجاجية("وادي الريان", 2, 3, 100)
اطبع(إجمالي_تخييم_بطاقة(تخييم) + "|" + نص(قيمة_تخييم_ليلة(تخييم)["للفرد"]))
بدل_جاهزية_تخييم(تخييم)
اطبع(قيمة_تخييم_ليلة(تخييم)["جاهز"])
متغير جري = لوحة_تدريب_جري_أسبوعية([
    {"اسم": "السبت", "كيلومترات": 5, "تم": صح},
    {"اسم": "الاثنين", "كيلومترات": 8}])
اطبع(كيلومترات_جري_لوحة(جري))
بدل_تم_جري(جري, "الاثنين")
اطبع(كيلومترات_جري_لوحة(جري))
متغير رواية = بطاقة_فصول_رواية_شهرية("رواية الشهر", 24, 6, 12)
اطبع(فصول_رواية_باقية_بطاقة(رواية) + "|" + نص(قيمة_فصول_رواية(رواية)["صفحات_باقية"]))
اقرأ_فصل_رواية(رواية, 2)
اطبع(فصول_رواية_باقية_بطاقة(رواية))
""")
    assert "\n12\n" in out and "0|3" in out, out
    assert "في الطريق|50" in out and "خرج للتوصيل|1" in out, out
    assert "220|1 ساعة و15 دقيقة" in out and "\nصح\n" in out, out
    assert "7|100" in out and "\n6\n" in out, out
    assert "\n80\n" in out and "\n10\n" in out, out
    assert "\n25\n" in out and "1|قريبة" in out, out
    assert "\n6\n" in out and "600|200" in out, out
    assert "\n5\n" in out and "\n13\n" in out, out
    assert "18|216" in out and "\n16\n" in out, out
check("بطاقات ولوحات: ري وطرد وحلاقة ويوغا وسلة ولغة ومكيف",
      _cards)


def _errors():
    expect_error('رسم_أعمدة_شريط_خطأ([["أ", -1, 1], ["ب", 10, 1]])',
                 "سالبة")
    expect_error('رسم_مصفوفة_فقاعات([["أ", 120, 10, 5], ["ب", 10, 10, 5]])',
                 "0..100")
    expect_error('رسم_مثلث_نسب([["أ", 0, 0, 0], ["ب", 1, 1, 1]])',
                 "موجب")
    expect_error('رسم_مجرى_طبقات([["أ", [1, 2, 3]], ["ب", [1, 2]]])',
                 "3..24")
    expect_error('منتقي_سماكة_حدود_واجهة("أ", "سميكة")',
                 "مش معروف")
    expect_error('منتقي_حشو_بطاقة_داخلي("أ", "ضيق")', "مش معروف")
    expect_error('منتقي_نمط_فاصل_قائمة("أ", "منقط")', "مش معروف")
    expect_error('منتقي_عتامة_بطاقة_زجاجية("أ", "خفيفة")',
                 "مش معروف")
    expect_error('حقل_لوحة_سيارة_مصرية("أ", "ABC123")',
                 "مش صالحة")
    expect_error('حقل_نبض_قلب_يدوي("أ", 10)', "30..220")
    expect_error('لوحة_ري_حديقة_أسبوعية([{"اسم": "أ", "كل_أيام": 0}])',
                 "موجب")
    expect_error('بطاقة_تتبع_طرد_بريدي_زجاجية("أ", "EG1", 9)',
                 "0..4")
    expect_error('بطاقة_موعد_حلاقة_زجاجية("أ", "قص", 100, 2)',
                 "5..240")
    expect_error('بطاقة_حصص_يوغا_شهرية("أ", 12, 13)', "مش صالحة")
    expect_error('سلة_خضار_سوق_أسبوعية([{"اسم": "أ", "كيلو": 0}])',
                 "موجب")
    expect_error('لوحة_محادثة_لغة_يومية([{"اسم": "أ", "دقائق": 0}])',
                 "1..240")
    expect_error('بطاقة_صيانة_مكيف_موسمية("أ", 1, 0)', "مش صالحة")
    expect_error('بطاقة_تخييم_ليلة_زجاجية("أ", 0, 2, 100)',
                 "1..30")
    expect_error('لوحة_تدريب_جري_أسبوعية([{"اسم": "أ", "كيلومترات": 120}])',
                 "0..100")
    expect_error('بطاقة_فصول_رواية_شهرية("أ", 10, 11)',
                 "مش صالحة")
    expect_error('قيمة_أعمدة_شريط_خطأ("مش مكون")',
                 "رسم_أعمدة_شريط_خطأ")
check("أخطاء عربية: رسوم ومنتقيات وحقول وبطاقات ولوحات", _errors)


def _semantic():
    expect_error('رسم_مصفوفة_فقاعات([["أ", 120, 10, 5], ["ب", 10, 10, 5]])',
                 "0..100")
    expect_error('حقل_لوحة_سيارة_مصرية("أ", "x")', "مش صالحة")
    expect_error('منتقي_عتامة_بطاقة_زجاجية("أ", "خفيفة")',
                 "مش معروف")
    expect_error('حقل_نبض_قلب_يدوي("أ", 10)', "30..220")
    expect_error('بطاقة_تتبع_طرد_بريدي_زجاجية("أ", "EG1", 9)',
                 "0..4")
    expect_error('سلة_خضار_سوق_أسبوعية([{"اسم": "أ", "كيلو": 0}])',
                 "موجب")
check("فحص دلالي للحرفيات قبل التشغيل", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير خطأ = رسم_أعمدة_شريط_خطأ([["أ", 10, 1], ["ب", 20, 2]])
        متغير فقاعات = رسم_مصفوفة_فقاعات([["أ", 10, 10, 5], ["ب", 80, 80, 20]])
        متغير مثلث = رسم_مثلث_نسب([["أ", 50, 30, 20], ["ب", 20, 20, 60]])
        متغير مجرى = رسم_مجرى_طبقات([["أ", [1, 2, 3]], ["ب", [3, 2, 1]]])
        متغير حدود = منتقي_سماكة_حدود_واجهة("حدود")
        متغير حشو = منتقي_حشو_بطاقة_داخلي("حشو")
        متغير فاصل_قائمة = منتقي_نمط_فاصل_قائمة("فاصل")
        متغير عتامة = منتقي_عتامة_بطاقة_زجاجية("عتامة")
        متغير لوحة = حقل_لوحة_سيارة_مصرية("لوحة")
        متغير نبض = حقل_نبض_قلب_يدوي("نبض")
        متغير ري = لوحة_ري_حديقة_أسبوعية(["طماطم"])
        متغير طرد = بطاقة_تتبع_طرد_بريدي_زجاجية("كتاب", "EG123", 2)
        متغير حلاقة = بطاقة_موعد_حلاقة_زجاجية("أحمد", "قص", 200, 45)
        متغير يوغا = بطاقة_حصص_يوغا_شهرية("يوغا", 12, 5)
        متغير سلة = سلة_خضار_سوق_أسبوعية(["طماطم"])
        متغير لغة = لوحة_محادثة_لغة_يومية(["تحية"])
        متغير مكيف = بطاقة_صيانة_مكيف_موسمية("مكيف", 5, 6)
        متغير تخييم = بطاقة_تخييم_ليلة_زجاجية("وادي", 2, 3, 100)
        متغير جري = لوحة_تدريب_جري_أسبوعية(["السبت"])
        متغير رواية = بطاقة_فصول_رواية_شهرية("رواية", 24, 6)
        اطبع(قيمة_أعمدة_شريط_خطأ(خطأ))
        اطبع(نظف_لوحة_سيارة_مصرية("سصع1234"))
        اطبع(طول(مكونات_أندرويد_أه()))
    }
}
""")
    for needle in ("SahlWaveAH.errorBarChart(",
                   "SahlWaveAH.bubbleMatrixChart(",
                   "SahlWaveAH.ternaryRatioChart(",
                   "SahlWaveAH.streamLayersChart(",
                   "SahlWaveAH.borderWidthPicker(",
                   "SahlWaveAH.cardPaddingPicker(",
                   "SahlWaveAH.listDividerPicker(",
                   "SahlWaveAH.glassOpacityPicker(",
                   "SahlWaveAH.egyptianPlateInput(",
                   "SahlWaveAH.manualPulseInput(",
                   "SahlWaveAH.gardenIrrigationBoard(",
                   "SahlWaveAH.glassParcelTrackingCard(",
                   "SahlWaveAH.glassBarberAppointmentCard(",
                   "SahlWaveAH.yogaClassesCard(",
                   "SahlWaveAH.weeklyMarketBasket(",
                   "SahlWaveAH.dailyLanguageBoard(",
                   "SahlWaveAH.acMaintenanceCard(",
                   "SahlWaveAH.glassCampingNightCard(",
                   "SahlWaveAH.weeklyRunningBoard(",
                   "SahlWaveAH.novelChaptersCard(",
                   "SahlWaveAH.errorBarsValue(",
                   "SahlWaveAH.normalizeEgyptianPlate(",
                   "import com.sahl.runtime.SahlWaveAH;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة AH", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة_أه() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(مدى_خطأ_قياس(50, 5)))
    ضيف(أجزاء, نص(نسبة_خطأ_قياس(50, 5)))
    ضيف(أجزاء, نص(نصف_قطر_فقاعة(25, 100)))
    ضيف(أجزاء, نص(أسماء_فقاعات_مرتبة([["أ", 10, 10, 5], ["ب", 20, 20, 50]])))
    ضيف(أجزاء, نص(نسب_مثلث_ثلاثية(50, 30, 20)))
    ضيف(أجزاء, نص(نقطة_مثلث_نسب(50, 30, 20)))
    ضيف(أجزاء, نص(مجاميع_طبقات_مجرى([["أ", [1, 2, 3]], ["ب", [4, 5, 6]]])))
    ضيف(أجزاء, نص(ذروة_طبقة_مجرى([3, 9, 4])))
    ضيف(أجزاء, نص(سماكة_حدود_قيمة("واضحة")))
    ضيف(أجزاء, نص(حشو_بطاقة_قيمة("واسع")))
    ضيف(أجزاء, نص(مقاس_فاصل_قائمة("مسافة_هادية")))
    ضيف(أجزاء, نص(عتامة_زجاج_قيمة("ثابتة")))
    ضيف(أجزاء, نظف_لوحة_سيارة_مصرية("سصع١٢٣٤"))
    ضيف(أجزاء, منطقة_نبض_قلب(145))
    ضيف(أجزاء, نص(زمن_نبضة_واحدة(60)))
    ضيف(أجزاء, نص(ري_حديقة_مستحق_عدد([{"كل_أيام": 3, "مر_أيام": 4}, {"كل_أيام": 7, "مر_أيام": 2}])))
    ضيف(أجزاء, نص(لترات_ري_مستحقة([{"كل_أيام": 3, "مر_أيام": 4, "لترات": 12}])))
    ضيف(أجزاء, اسم_مرحلة_طرد(2))
    ضيف(أجزاء, نص(نسبة_تقدم_طرد(2)))
    ضيف(أجزاء, نص(إجمالي_حلاقة_بإكرامية(200, 10)))
    ضيف(أجزاء, مدة_حلاقة_نص(75))
    ضيف(أجزاء, نص(حصص_يوغا_باقية_عدد(12, 5)))
    ضيف(أجزاء, نص(سعر_حصة_يوغا(1200, 12)))
    ضيف(أجزاء, نص(إجمالي_سلة_خضار_قائمة([{"كيلو": 2, "سعر_كيلو": 30}, {"كيلو": 1, "سعر_كيلو": 20}])))
    ضيف(أجزاء, نص(وزن_سلة_خضار([{"كيلو": 2}, {"كيلو": 1}])))
    ضيف(أجزاء, نص(دقائق_محادثة_منجزة([{"دقائق": 10, "تم": صح}, {"دقائق": 15}])))
    ضيف(أجزاء, نص(نسبة_محادثة_لغة([{"دقائق": 10, "تم": صح}, {"دقائق": 10}])))
    ضيف(أجزاء, نص(باقي_شهور_صيانة_مكيف(5, 6)))
    ضيف(أجزاء, حالة_صيانة_مكيف(6, 6))
    ضيف(أجزاء, نص(إجمالي_تخييم_ليلة(2, 3, 100)))
    ضيف(أجزاء, نص(تكلفة_فرد_تخييم(2, 100)))
    ضيف(أجزاء, نص(كيلومترات_جري_كلية([{"كيلومترات": 5}, {"كيلومترات": 8}])))
    ضيف(أجزاء, نص(أطول_جري_أسبوعي([{"كيلومترات": 5}, {"كيلومترات": 8}])))
    ضيف(أجزاء, نص(نسبة_فصول_رواية(6, 24)))
    ضيف(أجزاء, نص(صفحات_رواية_باقية(24, 6, 12)))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_أه())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("[45، 55]§10§16§[ب، أ]§[50، 30، 20]§[55، 50]§"
            "[6، 15]§9§3§24§8§90§س ص ع - 1234§متوسط§1§1§12§"
            "في الطريق§50§220§1 ساعة و15 دقيقة§7§100§80§3§10§"
            "50§1§مستحقة الآن§600§200§13§8§25§216§20")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_أه()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_أه",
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
        print("  ✓ تطابق Java فعلي: دوال AH النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
