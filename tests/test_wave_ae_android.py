#!/usr/bin/env python3
# اختبارات موجة AE (أندرويد وتصميم): أعمدة لوغاريتمية ومتوسط
# متحرك ونقاط زمنية وشريط حصص، منتقيات خط وتباعد وأيقونة
# وحركة، حقلا معرف طالب ووزن جسم، وبطاقات ولوحات زجاجية.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية، ومؤشر الجسم حساب تقريبي.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_ae_android import (
    ANDROID_AE_COMPONENTS, arabic_font_profile, body_mass_index,
    body_weight_label, card_spacing_dp, exam_review_percent,
    habit_month_percent, hall_booking_total, icon_size_dp,
    internet_bundle_left, is_valid_student_id, log_scale,
    maintenance_due_count, motion_duration_ms, moving_averages,
    normalize_student_id, share_percents, sleep_week_average,
    subject_grades_average, timeline_titles, train_ticket_total,
    weekly_saving_needed, workshop_seats_left)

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
    assert log_scale(100, 10000) == 50
    assert log_scale(1, 10000) == 0
    assert log_scale(10000, 10000) == 100
    assert moving_averages([10, 20, 30, 40], 3) == [20, 30]
    assert moving_averages([10, 20], 5) == []
    assert timeline_titles([["ب", 10], ["أ", 2]]) == ["أ", "ب"]
    assert share_percents([50, 30, 20]) == [50, 30, 20]
    assert share_percents([0, 0]) == [0, 0]
    assert arabic_font_profile("عريض") == {
        "اسم": "عريض", "ملف": "fonts/plex-semibold.ttf", "وزن": 600}
    assert arabic_font_profile("مجهول")["اسم"] == ""
    assert card_spacing_dp("واسع") == 24
    assert card_spacing_dp("ضيق") == -1
    assert normalize_student_id("st 2026 7") == "ST-2026-0007"
    assert normalize_student_id("ST-٢٠٢٦-٤٢") == "ST-2026-0042"
    assert not is_valid_student_id("طالب-1")
    assert body_mass_index(70, 175) == 22.9
    assert body_mass_index(70, 0) == 0
    assert body_weight_label(17) == "أقل من الطبيعي"
    assert body_weight_label(22.9) == "طبيعي"
    assert body_weight_label(27) == "زائد"
    assert body_weight_label(32) == "سمنة"
    assert icon_size_dp("كبيرة") == 32
    assert motion_duration_ms("فورية") == 0
    assert motion_duration_ms("بطيئة") == -1
    assert workshop_seats_left(20, 25) == 0
    assert hall_booking_total(4, 1500) == 6000
    assert maintenance_due_count([
        {"كل_أيام": 30, "مر_أيام": 40},
        {"كل_أيام": 90, "مر_أيام": 10}]) == 1
    assert weekly_saving_needed(12000, 3000, 12) == 750
    assert weekly_saving_needed(100, 100, 4) == 0
    assert habit_month_percent(15, 30) == 50
    assert sleep_week_average([8, 6, 7]) == 7
    assert train_ticket_total(180, 2) == 360
    assert exam_review_percent(3, 4) == 75
    assert subject_grades_average([
        {"درجة": 90, "وزن": 2}, {"درجة": 80, "وزن": 1}]) == 86.7
    assert internet_bundle_left(200, 250) == 0
    assert len(ANDROID_AE_COMPONENTS) == 20
    assert len(set(ANDROID_AE_COMPONENTS)) == 20
check("دوال نقية: لوغاريتمي ومتوسط وحصص وخط ومعرف ووزن", _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير أعمدة = رسم_أعمدة_لوغاريتمية([
    {"عنوان": "أ", "قيمة": 100},
    {"عنوان": "ب", "قيمة": 10000}],
    دالة(ق) { ضيف(سجل, طول(ق)) })
اطبع(أعلى_عمود_لوغاريتمي(أعمدة)["عنوان"] + "|" + نص(قيمة_أعمدة_لوغاريتمية(أعمدة)[0]["نسبة"]))
حدث_أعمدة_لوغاريتمية(أعمدة, [["ج", 10], ["د", 1000]])
اطبع(أعلى_عمود_لوغاريتمي(أعمدة)["قيمة"])
متغير متوسط = رسم_متوسط_متحرك([10, 20, 30, 40], 3)
اطبع(آخر_متوسط_متحرك(متوسط) + "|" + نص(قيمة_متوسط_متحرك(متوسط)["أعلى_متوسط"]))
حدث_متوسط_متحرك(متوسط, [50, 70, 90], 2)
اطبع(آخر_متوسط_متحرك(متوسط))
متغير نقاط = رسم_نقاط_زمنية([["امتحان", 21], ["تسليم", 7], ["رحلة", 45]])
اطبع(أقرب_حدث_زمني(نقاط)["عنوان"] + "|" + نص(قيمة_نقاط_زمنية(نقاط)[1]["بعد_السابق"]))
حدث_نقاط_زمنية(نقاط, [["أ", 3], ["ب", 9]])
اطبع(أقرب_حدث_زمني(نقاط)["يوم"])
متغير حصص = رسم_شريط_حصص_مقسم([["مذاكرة", 50], ["شغل", 30], ["راحة", 20]])
اطبع(أكبر_حصة_مقسمة(حصص)["اسم"] + "|" + نص(قيمة_حصص_مقسم(حصص)[0]["نسبة"]))
حدث_حصص_مقسم(حصص, [["أ", 75], ["ب", 25]])
اطبع(أكبر_حصة_مقسمة(حصص)["نسبة"])
اطبع(سجل)
""")
    assert "ب|50" in out and "\n1000\n" in out, out
    assert "30|30" in out and "\n80\n" in out, out
    assert "تسليم|14" in out and "\n3\n" in out, out
    assert "مذاكرة|50" in out and "\n75\n" in out, out
    assert "[2]" in out, out
check("رسوم: لوغاريتمي بقمة ومتوسط ونقاط مرتبة وحصص", _charts)


def _forms():
    out = run("""
متغير سجل = []
متغير خط = منتقي_خط_عربي_واجهة("الخط", "هادي",
    دالة(ق) { ضيف(سجل, ق) })
اطبع(قيمة_خط_عربي(خط) + "|" + نص(ملف_خط_منتقي(خط)["وزن"]))
عين_خط_عربي(خط, "عريض")
عين_خط_عربي(خط, "عريض")
اطبع(ملف_خط_منتقي(خط)["ملف"])
متغير تباعد = منتقي_تباعد_بطاقات("التباعد", "واسع")
اطبع(تباعد_بطاقات_منتقي(تباعد))
عين_تباعد_بطاقات(تباعد, "مضغوط")
اطبع(قيمة_تباعد_بطاقات(تباعد))
متغير طالب = حقل_معرف_طالب("المعرف", "st 2026 7")
اطبع(قيمة_معرف_طالب(طالب) + "|" + نص(هل_معرف_طالب_صحيح(طالب)))
عين_معرف_طالب(طالب, "ST-2027-42")
اطبع(قيمة_معرف_طالب(طالب))
متغير وزن = حقل_وزن_جسم("الوزن", 70, 175)
اطبع(مؤشر_وزن_حقل(وزن) + "|" + قيمة_وزن_جسم(وزن)["وصف"])
عين_وزن_جسم(وزن, 90)
اطبع(قيمة_وزن_جسم(وزن)["وصف"])
متغير أيقونة = منتقي_حجم_أيقونة_واجهة("أيقونة", "كبيرة")
اطبع(مقاس_أيقونة_منتقي(أيقونة))
عين_حجم_أيقونة(أيقونة, "صغيرة")
اطبع(قيمة_حجم_أيقونة(أيقونة))
متغير حركة = منتقي_سرعة_حركة_واجهة("حركة", "سريعة")
اطبع(مدة_حركة_منتقي(حركة))
عين_سرعة_حركة(حركة, "فورية")
اطبع(قيمة_سرعة_حركة(حركة) + "|" + نص(مدة_حركة_منتقي(حركة)))
اطبع(سجل)
""")
    assert "هادي|400" in out and "fonts/plex-semibold.ttf" in out, out
    assert "\n24\n" in out and "\nمضغوط\n" in out, out
    assert "ST-2026-0007|صح" in out and "ST-2027-0042" in out, out
    assert "22.9|طبيعي" in out and "\nزائد\n" in out, out
    assert "\n32\n" in out and "\nصغيرة\n" in out, out
    assert "\n180\n" in out and "فورية|0" in out, out
    assert "[عريض]" in out, out
check("منتقيات وحقول: خط وتباعد ومعرف ووزن وأيقونة وحركة",
      _forms)


def _cards():
    out = run("""
متغير ورشة = بطاقة_ورشة_عمل_زجاجية("تصميم", 20, 14, 350)
اطبع(مقاعد_ورشة_بطاقة(ورشة))
بدل_حجز_ورشة(ورشة)
اطبع(قيمة_ورشة_عمل(ورشة)["حجزت"] + "|" + نص(مقاعد_ورشة_بطاقة(ورشة)))
متغير قاعة = بطاقة_حجز_قاعة_زجاجية("قاعة النيل", 120, 4, 1500, "images/hero.jpg")
اطبع(سعر_قاعة_بطاقة(قاعة))
بدل_تأكيد_قاعة(قاعة)
اطبع(قيمة_حجز_قاعة(قاعة)["مؤكدة"])
متغير صيانة = لوحة_صيانة_منزلية([
    {"اسم": "فلتر", "كل_أيام": 30, "مر_أيام": 34},
    {"اسم": "تكييف", "كل_أيام": 90, "مر_أيام": 40}])
اطبع(عدد_صيانة_مستحقة(صيانة))
أكمل_صيانة_منزلية(صيانة, "فلتر")
اطبع(عدد_صيانة_مستحقة(صيانة) + "|" + نص(قيمة_صيانة_منزلية(صيانة)[0]["باقي_أيام"]))
متغير ادخار = مخطط_ادخار_أسبوعي("لابتوب", 12000, 12, 3000)
اطبع(قيمة_ادخار_أسبوعي(ادخار)["أسبوعي_مطلوب"] + "|" + نص(متبقي_ادخار_أسبوعي(ادخار)))
ضف_ادخار_أسبوعي(ادخار, 1000)
اطبع(متبقي_ادخار_أسبوعي(ادخار))
متغير عادة = متتبع_عادات_شهرية("قراءة", 30, [1, 2, 3])
اطبع(نسبة_عادات_متتبع(عادة))
بدل_يوم_عادة_شهرية(عادة, 4)
اطبع(قيمة_عادات_شهرية(عادة)["عدد"] + "|" + نص(نسبة_عادات_متتبع(عادة)))
متغير نوم = لوحة_نوم_أسبوعي(8, [8, 6, 7, 8, 6, 9, 8])
اطبع(متوسط_نوم_لوحة(نوم) + "|" + نص(قيمة_نوم_أسبوعي(نوم)["ليالي_هدف"]))
عين_ليلة_نوم(نوم, 1, 8)
اطبع(قيمة_نوم_أسبوعي(نوم)["ليالي_هدف"])
متغير قطار = بطاقة_تذكرة_قطار_زجاجية("القاهرة", "الإسكندرية", 180, 2, "images/gallery-coast.jpg")
اطبع(سعر_قطار_بطاقة(قطار))
بدل_حجز_قطار(قطار)
اطبع(قيمة_تذكرة_قطار(قطار)["محجوزة"])
متغير مراجعة = قائمة_مراجعة_امتحان([
    {"اسم": "رياضيات", "تم": صح}, {"اسم": "فيزياء"}])
اطبع(عدد_تم_مراجعة(مراجعة) + "|" + نص(نسبة_مراجعة_قائمة(مراجعة)))
بدل_تم_مراجعة(مراجعة, "فيزياء")
اطبع(نسبة_مراجعة_قائمة(مراجعة))
متغير درجات = لوحة_درجات_مواد([
    {"اسم": "رياضيات", "درجة": 90, "وزن": 2},
    {"اسم": "عربي", "درجة": 80, "وزن": 1}])
اطبع(متوسط_درجات_لوحة(درجات))
عين_درجة_مادة(درجات, "عربي", 95)
اطبع(قيمة_درجات_مواد(درجات)[1]["درجة"])
متغير باقة = بطاقة_باقة_انترنت_زجاجية("باقة البيت", 200, 86, 300)
اطبع(جيجا_باقة_بطاقة(باقة) + "|" + نص(قيمة_باقة_انترنت(باقة)["سعر_جيجا"]))
استهلك_جيجا_باقة(باقة, 14)
اطبع(جيجا_باقة_بطاقة(باقة))
""")
    assert "\n6\n" in out and "صح|5" in out, out
    assert "\n6000\n" in out and "\nصح\n" in out, out
    assert "\n1\n" in out and "0|30" in out, out
    assert "750|9000" in out and "\n8000\n" in out, out
    assert "\n10\n" in out and "4|13.3" in out, out
    assert "7.4|4" in out and "\n5\n" in out, out
    assert "\n360\n" in out and "1|50" in out, out
    assert "\n100\n" in out and "\n86.7\n" in out, out
    assert "\n95\n" in out and "114|1.5" in out, out
    assert "\n100\n" in out, out
check("بطاقات ولوحات: ورشة وقاعة وصيانة وادخار وعادات ونوم",
      _cards)


def _errors():
    expect_error('رسم_أعمدة_لوغاريتمية([["أ", 0], ["ب", 10]])',
                 "1 أو أكتر")
    expect_error('رسم_متوسط_متحرك([1, 2])', "رسم_متوسط_متحرك")
    expect_error('رسم_متوسط_متحرك([1, 2, 3], 9)', "نافذة")
    expect_error('رسم_نقاط_زمنية([["أ", 400], ["ب", 2]])', "0..365")
    expect_error('رسم_شريط_حصص_مقسم([["أ", 0], ["ب", 2]])', "موجبة")
    expect_error('منتقي_خط_عربي_واجهة("أ", "مجهول")', "مش معروف")
    expect_error('منتقي_تباعد_بطاقات("أ", "ضيق")', "مش معروف")
    expect_error('حقل_معرف_طالب("أ", "x")', "مش صالحة")
    expect_error('حقل_وزن_جسم("أ", 10, 170)', "20..400")
    expect_error('منتقي_حجم_أيقونة_واجهة("أ", "عملاقة")',
                 "مش معروف")
    expect_error('منتقي_سرعة_حركة_واجهة("أ", "بطيئة")',
                 "مش معروف")
    expect_error('بطاقة_ورشة_عمل_زجاجية("أ", 10, 12)', "مش صالحة")
    expect_error('بطاقة_حجز_قاعة_زجاجية("أ", 0, 4, 100)', "موجبة")
    expect_error('لوحة_صيانة_منزلية([{"اسم": "أ", "كل_أيام": 0}])',
                 "موجب")
    expect_error('مخطط_ادخار_أسبوعي("أ", 0, 12)', "موجباً")
    expect_error('متتبع_عادات_شهرية("أ", 20)', "28..31")
    expect_error('لوحة_نوم_أسبوعي(8, [20, 8, 8, 8, 8, 8, 8])',
                 "0..16")
    expect_error('بطاقة_تذكرة_قطار_زجاجية("أ", "ب", 100, 20)',
                 "1..10")
    expect_error('قائمة_مراجعة_امتحان(["أ", "أ"])', "مكرر")
    expect_error('لوحة_درجات_مواد([{"اسم": "أ", "درجة": 120}])',
                 "0..100")
    expect_error('بطاقة_باقة_انترنت_زجاجية("أ", 100, 120)',
                 "مش صالحة")
    expect_error('قيمة_أعمدة_لوغاريتمية("مش مكون")',
                 "رسم_أعمدة_لوغاريتمية")
check("أخطاء عربية: رسوم ومنتقيات وحقول وبطاقات ولوحات", _errors)


def _semantic():
    expect_error('رسم_أعمدة_لوغاريتمية([["أ", 0], ["ب", 10]])',
                 "1 أو أكتر")
    expect_error('رسم_متوسط_متحرك([1, 2, 3], 9)', "نافذة")
    expect_error('حقل_معرف_طالب("أ", "x")', "مش صالح")
    expect_error('منتقي_خط_عربي_واجهة("أ", "مجهول")', "مش معروف")
    expect_error('حقل_وزن_جسم("أ", 10)', "20..400")
    expect_error('لوحة_درجات_مواد([{"اسم": "أ", "درجة": 120}])',
                 "0..100")
check("فحص دلالي للحرفيات قبل التشغيل", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير أعمدة = رسم_أعمدة_لوغاريتمية([["أ", 10], ["ب", 1000]])
        متغير متوسط = رسم_متوسط_متحرك([10, 20, 30])
        متغير نقاط = رسم_نقاط_زمنية([["أ", 2], ["ب", 9]])
        متغير حصص = رسم_شريط_حصص_مقسم([["أ", 60], ["ب", 40]])
        متغير خط = منتقي_خط_عربي_واجهة("خط")
        متغير تباعد = منتقي_تباعد_بطاقات("تباعد")
        متغير طالب = حقل_معرف_طالب("معرف")
        متغير وزن = حقل_وزن_جسم("وزن")
        متغير أيقونة = منتقي_حجم_أيقونة_واجهة("أيقونة")
        متغير حركة = منتقي_سرعة_حركة_واجهة("حركة")
        متغير ورشة = بطاقة_ورشة_عمل_زجاجية("ورشة", 20, 5)
        متغير قاعة = بطاقة_حجز_قاعة_زجاجية("قاعة", 100, 4, 1000)
        متغير صيانة = لوحة_صيانة_منزلية(["فلتر"])
        متغير ادخار = مخطط_ادخار_أسبوعي("هدف", 12000, 12)
        متغير عادة = متتبع_عادات_شهرية("قراءة", 30)
        متغير نوم = لوحة_نوم_أسبوعي(8)
        متغير قطار = بطاقة_تذكرة_قطار_زجاجية("القاهرة", "طنطا", 100)
        متغير مراجعة = قائمة_مراجعة_امتحان(["رياضيات"])
        متغير درجات = لوحة_درجات_مواد(["رياضيات"])
        متغير باقة = بطاقة_باقة_انترنت_زجاجية("باقة", 200, 50)
        اطبع(قيمة_أعمدة_لوغاريتمية(أعمدة))
        اطبع(نظف_معرف_طالب("st 2026 7"))
        اطبع(طول(مكونات_أندرويد_أي()))
    }
}
""")
    for needle in ("SahlWaveAE.logBarChart(",
                   "SahlWaveAE.movingAverageChart(",
                   "SahlWaveAE.timelineDotsChart(",
                   "SahlWaveAE.segmentedShareBar(",
                   "SahlWaveAE.arabicFontPicker(",
                   "SahlWaveAE.cardSpacingPicker(",
                   "SahlWaveAE.studentIdInput(",
                   "SahlWaveAE.bodyWeightInput(",
                   "SahlWaveAE.iconSizePicker(",
                   "SahlWaveAE.motionSpeedPicker(",
                   "SahlWaveAE.glassWorkshopCard(",
                   "SahlWaveAE.glassHallBookingCard(",
                   "SahlWaveAE.homeMaintenanceBoard(",
                   "SahlWaveAE.weeklySavingPlan(",
                   "SahlWaveAE.monthlyHabitTracker(",
                   "SahlWaveAE.sleepWeekBoard(",
                   "SahlWaveAE.glassTrainTicketCard(",
                   "SahlWaveAE.examReviewList(",
                   "SahlWaveAE.subjectGradesBoard(",
                   "SahlWaveAE.glassInternetBundleCard(",
                   "SahlWaveAE.logBarsValue(",
                   "SahlWaveAE.normalizeStudentId(",
                   "import com.sahl.runtime.SahlWaveAE;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة AE", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة_أي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(مقياس_لوغاريتمي(100, 10000)))
    ضيف(أجزاء, نص(متوسطات_متحركة([10, 20, 30, 40], 3)))
    ضيف(أجزاء, نص(ترتيب_أحداث_زمنية([["ب", 10], ["أ", 2]])))
    ضيف(أجزاء, نص(حصص_نسبية([50, 30, 20])))
    ضيف(أجزاء, نص(ملف_خط_عربي("عريض")["وزن"]))
    ضيف(أجزاء, نص(تباعد_بطاقات_قيمة("واسع")))
    ضيف(أجزاء, نظف_معرف_طالب("st 2026 7"))
    ضيف(أجزاء, نص(مؤشر_كتلة_جسم(70, 175)))
    ضيف(أجزاء, وصف_وزن_جسم(22.9))
    ضيف(أجزاء, نص(مقاس_أيقونة_واجهة("كبيرة")))
    ضيف(أجزاء, نص(مدة_حركة_واجهة("سريعة")))
    ضيف(أجزاء, نص(مقاعد_ورشة_باقية(20, 14)))
    ضيف(أجزاء, نص(إجمالي_حجز_قاعة(4, 1500)))
    ضيف(أجزاء, نص(ادخار_أسبوعي_مطلوب(12000, 3000, 12)))
    ضيف(أجزاء, نص(نسبة_عادات_شهرية(15, 30)))
    ضيف(أجزاء, نص(متوسط_نوم_أسبوعي([8, 6, 7])))
    ضيف(أجزاء, نص(سعر_تذكرة_قطار(180, 2)))
    ضيف(أجزاء, نص(نسبة_مراجعة_امتحان(3, 4)))
    ضيف(أجزاء, نص(متوسط_درجات_مواد([{"درجة": 90, "وزن": 2}, {"درجة": 80, "وزن": 1}])))
    ضيف(أجزاء, نص(جيجا_باقة_باقية(200, 86)))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_أي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("50§[20، 30]§[أ، ب]§[50، 30، 20]§600§24§"
            "ST-2026-0007§22.9§طبيعي§32§180§6§6000§750§50§7§"
            "360§75§86.7§114§20")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_أي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_أي",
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
        print("  ✓ تطابق Java فعلي: دوال AE النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
