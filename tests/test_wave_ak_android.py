#!/usr/bin/env python3
# اختبارات موجة AK (أندرويد وتصميم): مصفوفة نقاط ومنحنى
# تراكمي وأشرطة متوازية ودوائر هدف، منتقيات ظل وتباعد
# وحجم عنوان ولون شارة، حقلا حجز فندق وحرارة يدوي،
# وبطاقات ولوحات زجاجية. حدود: المفسر حالة ومعاينة؛ الرسم
# والصور في APK، والبيانات المعطاة مش خدمات حقيقية، ورقم
# الحجز تنسيق شكلي، ووصف الحرارة تقريبي مش قياس طبي.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_ak_android import (
    ANDROID_AK_COMPONENTS, badge_tone_color, balcony_sun_hours,
    balcony_thirsty_count, body_temp_diff, body_temp_label,
    breathing_minutes_done, breathing_percent, card_shadow_dp,
    conference_occupancy, conference_revenue,
    conference_seats_left, cumulative_total, cumulative_values,
    dentist_balance, dentist_deposit_percent, dot_matrix_filled,
    dot_matrix_percent, elevator_next_days,
    elevator_overdue_count, english_words_left,
    english_words_percent, goal_ring_percent, goal_rings_filled,
    is_valid_hotel_booking, library_free_places,
    library_occupancy, magazine_issue_price,
    magazine_issues_left, nile_cruise_hour_price,
    nile_cruise_total, normalize_hotel_booking,
    parallel_bar_percent, parallel_bar_remaining,
    school_bag_percent, school_bag_weight, section_heading_sp,
    section_spacing_dp, swimming_visit_price,
    swimming_visits_left, tennis_court_total,
    tennis_player_share, weekly_steps_goal_days,
    weekly_steps_total, zoo_tickets_total, zoo_visitors_count)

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
    assert dot_matrix_filled(75, 100) == 8
    assert dot_matrix_filled(0, 100) == 0
    assert dot_matrix_filled(150, 100) == 10
    assert dot_matrix_percent(40, 80) == 50
    assert cumulative_values([2, 3, 5]) == [2, 5, 10]
    assert cumulative_values([]) == []
    assert cumulative_total([2, 3, 5]) == 10
    assert parallel_bar_percent(30, 40) == 75
    assert parallel_bar_remaining(30, 40) == 10
    assert goal_ring_percent(80, 100) == 80
    assert goal_rings_filled(80, 100) == 4
    assert goal_rings_filled(10, 100) == 1
    assert card_shadow_dp("واضح") == 8
    assert card_shadow_dp("تقيل") == -1
    assert section_spacing_dp("واسع") == 28
    assert section_heading_sp("كبير") == 22
    assert badge_tone_color("نجاح") == "#256B57"
    assert badge_tone_color("أزرق") == ""
    assert normalize_hotel_booking("htl ١٢٣٤٥٦") == "HTL-123456"
    assert normalize_hotel_booking("HTL-000001") == "HTL-000001"
    assert not is_valid_hotel_booking("HTL-12345")
    assert body_temp_label(36.8) == "طبيعية"
    assert body_temp_label(38.2) == "مرتفعة"
    assert body_temp_label(50) == "غير محسوبة"
    assert body_temp_diff(38.2) == 1.2
    assert conference_seats_left(120, 84) == 36
    assert conference_revenue(84, 250) == 21000
    assert conference_occupancy(84, 120) == 70
    assert elevator_overdue_count([
        {"أيام_باقية": -2}, {"أيام_باقية": 5, "تم": True},
        {"أيام_باقية": -1, "تم": True}]) == 1
    assert elevator_next_days([
        {"أيام_باقية": -2}, {"أيام_باقية": 5}]) == -2
    assert swimming_visits_left(12, 5) == 7
    assert swimming_visit_price(1200, 12) == 100
    assert school_bag_weight([
        {"وزن": 1.2}, {"وزن": 0.8}]) == 2
    assert school_bag_percent([
        {"تم": True}, {"تم": False}]) == 50
    assert dentist_balance(3000, 1000) == 2000
    assert dentist_deposit_percent(1000, 3000) == 33.3
    assert balcony_thirsty_count([
        {"كل_أيام": 3, "مر_أيام": 4},
        {"كل_أيام": 7, "مر_أيام": 2}]) == 1
    assert balcony_sun_hours([
        {"شمس_ساعات": 5}, {"شمس_ساعات": 3.5}]) == 8.5
    assert zoo_tickets_total(2, 3, 100, 50) == 350
    assert zoo_visitors_count(2, 3) == 5
    assert breathing_minutes_done([
        {"دقائق": 10, "تم": True}, {"دقائق": 15}]) == 10
    assert breathing_percent([
        {"دقائق": 10, "تم": True}, {"دقائق": 15}]) == 40
    assert tennis_court_total(2, 300) == 600
    assert tennis_player_share(2, 300, 4) == 150
    assert english_words_left([
        {"كلمات": 20, "محفوظة": 12},
        {"كلمات": 10, "محفوظة": 10}]) == 8
    assert english_words_percent([
        {"كلمات": 20, "محفوظة": 12},
        {"كلمات": 10, "محفوظة": 10}]) == 73.3
    assert magazine_issues_left(12, 5) == 7
    assert magazine_issue_price(1200, 12) == 100
    assert library_free_places([
        {"كتب": 20, "سعة": 30}, {"كتب": 25, "سعة": 25}]) == 10
    assert library_occupancy([
        {"كتب": 20, "سعة": 30},
        {"كتب": 25, "سعة": 25}]) == 81.8
    assert nile_cruise_total(4, 500) == 2000
    assert nile_cruise_hour_price(4, 500, 2) == 1000
    assert weekly_steps_total([
        {"خطوات": 8000}, {"خطوات": 12000}]) == 20000
    assert weekly_steps_goal_days([
        {"خطوات": 8000}, {"خطوات": 12000},
        {"خطوات": 6000, "هدف": 5000}]) == 2
    assert len(ANDROID_AK_COMPONENTS) == 24
    assert len(set(ANDROID_AK_COMPONENTS)) == 24
check("دوال نقية: نقاط وتراكمي ومتوازية ودوائر وحجز وحرارة",
      _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير نقاط = رسم_أعمدة_مصفوفة_نقاط([
    {"اسم": "قراءة", "قيمة": 75, "أقصى": 100},
    {"اسم": "رياضة", "قيمة": 40, "أقصى": 80}],
    دالة(ق) { ضيف(سجل, طول(ق)) })
اطبع(أعلى_مصفوفة_نقاط(نقاط)["اسم"] + "|" + نص(قيمة_مصفوفة_نقاط(نقاط)[0]["نقاط"]))
حدث_مصفوفة_نقاط(نقاط, [["جديد", 90, 100], ["قديم", 10, 100]])
اطبع(أعلى_مصفوفة_نقاط(نقاط)["نسبة"])
متغير تراكمي = رسم_منحنى_تراكمي_مظلل([
    ["مبيعات", [2, 3, 5]], ["زيارات", [4, 4, 4]]])
اطبع(أعلى_منحنى_تراكمي(تراكمي)["اسم"] + "|" + نص(قيمة_منحنى_تراكمي(تراكمي)[0]["تراكمي"][2]))
حدث_منحنى_تراكمي(تراكمي, [["أ", [10, 10, 10]], ["ب", [1, 2, 3]]])
اطبع(أعلى_منحنى_تراكمي(تراكمي)["مجموع"])
متغير متوازية = رسم_أشرطة_تقدم_متوازية([
    ["تصميم", 30, 40], ["برمجة", 45, 50]])
اطبع(أكمل_شريط_متوازي(متوازية)["اسم"] + "|" + نص(قيمة_أشرطة_متوازية(متوازية)[0]["باقي"]))
حدث_أشرطة_متوازية(متوازية, [["أ", 9, 10], ["ب", 1, 10]])
اطبع(أكمل_شريط_متوازي(متوازية)["نسبة"])
متغير دوائر = رسم_دوائر_هدف_متدرجة([
    ["خطوات", 8000, 10000], ["قراءة", 30, 50]])
اطبع(أقرب_دائرة_هدف(دوائر)["اسم"] + "|" + نص(قيمة_دوائر_هدف(دوائر)[0]["حلقات"]))
حدث_دوائر_هدف(دوائر, [["أ", 95, 100], ["ب", 20, 100]])
اطبع(أقرب_دائرة_هدف(دوائر)["باقي"])
اطبع(سجل)
""")
    assert "قراءة|8" in out and "\n90\n" in out, out
    assert "زيارات|10" in out and "\n30\n" in out, out
    assert "برمجة|10" in out and "\n90\n" in out, out
    assert "خطوات|4" in out and "\n5\n" in out, out
    assert "[2]" in out, out
check("رسوم: مصفوفة نقاط وتراكمي وأشرطة متوازية ودوائر هدف",
      _charts)


def _forms():
    out = run("""
متغير سجل = []
متغير ظل = منتقي_ظل_بطاقة_واجهة("الظل", "متوازن",
    دالة(ق) { ضيف(سجل, ق) })
اطبع(قيمة_ظل_بطاقة(ظل) + "|" + نص(ظل_بطاقة_منتقي(ظل)))
عين_ظل_بطاقة(ظل, "واضح")
عين_ظل_بطاقة(ظل, "واضح")
اطبع(ظل_بطاقة_منتقي(ظل))
متغير تباعد = منتقي_تباعد_أقسام_صفحة("التباعد", "واسع")
اطبع(تباعد_أقسام_منتقي(تباعد))
عين_تباعد_أقسام(تباعد, "مضغوط")
اطبع(قيمة_تباعد_أقسام(تباعد))
متغير عنوان = منتقي_حجم_عنوان_قسم("العنوان", "كبير")
اطبع(حجم_عنوان_منتقي(عنوان))
عين_حجم_عنوان_قسم(عنوان, "صغير")
اطبع(قيمة_حجم_عنوان_قسم(عنوان) + "|" + نص(حجم_عنوان_منتقي(عنوان)))
متغير شارة = منتقي_لون_شارة_حالة("الشارة", "نجاح")
اطبع(لون_شارة_منتقي(شارة))
عين_لون_شارة(شارة, "تنبيه")
اطبع(قيمة_لون_شارة(شارة) + "|" + لون_شارة_منتقي(شارة))
متغير حجز = حقل_رقم_حجز_فندق("الحجز", "htl ١٢٣٤٥٦")
اطبع(قيمة_رقم_حجز_فندق(حجز) + "|" + نص(هل_رقم_حجز_صحيح(حجز)))
عين_رقم_حجز_فندق(حجز, "HTL000001")
اطبع(قيمة_رقم_حجز_فندق(حجز))
متغير حرارة = حقل_حرارة_جسم_يدوي("الحرارة", 36.8)
اطبع(قيمة_حرارة_جسم(حرارة)["حرارة"] + "|" + وصف_حرارة_حقل(حرارة))
عين_حرارة_جسم(حرارة, 38.2)
اطبع(وصف_حرارة_حقل(حرارة) + "|" + نص(قيمة_حرارة_جسم(حرارة)["فرق"]))
اطبع(سجل)
""")
    assert "متوازن|4" in out and "\n8\n" in out, out
    assert "\n28\n" in out and "\nمضغوط\n" in out, out
    assert "\n22\n" in out and "صغير|16" in out, out
    assert "#256B57" in out and "تنبيه|#8A6D3B" in out, out
    assert "HTL-123456|صح" in out and "HTL-000001" in out, out
    assert "36.8|طبيعية" in out and "مرتفعة|1.2" in out, out
    assert "[واضح]" in out, out
check("منتقيات وحقول: ظل وتباعد وعنوان وشارة وحجز وحرارة",
      _forms)


def _cards():
    out = run("""
متغير قاعة = بطاقة_حجز_قاعة_مؤتمرات("قاعة النيل", 120, 84, 250, "images/hero.jpg")
اطبع(مقاعد_قاعة_بطاقة(قاعة) + "|" + نص(قيمة_قاعة_مؤتمرات(قاعة)["إيراد"]) + "|" + نص(قيمة_قاعة_مؤتمرات(قاعة)["نسبة"]))
بدل_تأكيد_قاعة_مؤتمرات(قاعة)
اطبع(قيمة_قاعة_مؤتمرات(قاعة)["مؤكد"])
متغير أسانسير = لوحة_صيانة_أسانسير_شهرية([
    {"اسم": "فحص كابلات", "أيام_باقية": -2},
    {"اسم": "تزييت", "أيام_باقية": 5},
    {"اسم": "باب", "أيام_باقية": -1, "تم": صح}])
اطبع(متأخرات_أسانسير_لوحة(أسانسير))
بدل_تم_صيانة_أسانسير(أسانسير, "فحص كابلات")
اطبع(متأخرات_أسانسير_لوحة(أسانسير) + "|" + نص(قيمة_صيانة_أسانسير(أسانسير)[0]["متأخر"]))
متغير سباحة = بطاقة_اشتراك_حمام_سباحة("سباحة الصباح", 12, 5, 1200)
اطبع(زيارات_سباحة_بطاقة(سباحة) + "|" + نص(قيمة_اشتراك_سباحة(سباحة)["سعر_زيارة"]))
سجل_زيارة_سباحة(سباحة)
اطبع(زيارات_سباحة_بطاقة(سباحة))
متغير شنطة = لوحة_تجهيز_شنطة_مدرسة([
    {"اسم": "كتاب عربي", "وزن": 1.2, "تم": صح},
    {"اسم": "كراسة", "وزن": 0.8}])
اطبع(وزن_شنطة_لوحة(شنطة))
بدل_تم_شنطة_مدرسة(شنطة, "كراسة")
اطبع(قيمة_شنطة_مدرسة(شنطة)[1]["تم"])
متغير أسنان = بطاقة_موعد_طبيب_أسنان("عيادة الحي", "تنظيف", 3000, 45, 1000)
اطبع(باقي_أسنان_بطاقة(أسنان) + "|" + نص(قيمة_موعد_أسنان(أسنان)["نسبة_عربون"]))
بدل_تأكيد_أسنان(أسنان)
اطبع(قيمة_موعد_أسنان(أسنان)["مؤكد"])
متغير شرفة = لوحة_متابعة_نباتات_شرفة([
    {"اسم": "ريحان", "كل_أيام": 3, "مر_أيام": 4, "شمس_ساعات": 5},
    {"اسم": "نعناع", "كل_أيام": 2, "مر_أيام": 1, "شمس_ساعات": 3}])
اطبع(عطشانة_شرفة_لوحة(شرفة))
اسق_نبات_شرفة(شرفة, "ريحان")
اطبع(عطشانة_شرفة_لوحة(شرفة) + "|" + نص(قيمة_نباتات_شرفة(شرفة)[0]["باقي_أيام"]))
متغير حديقة = بطاقة_تذكرة_حديقة_حيوان("حديقة الحيوان", 2, 3, 100, 50, "images/gallery-garden.jpg")
اطبع(إجمالي_حديقة_بطاقة(حديقة) + "|" + نص(قيمة_تذكرة_حديقة(حديقة)["زوار"]))
بدل_جاهزية_حديقة(حديقة)
اطبع(قيمة_تذكرة_حديقة(حديقة)["جاهز"])
متغير تنفس = لوحة_تمارين_تنفس_يومية([
    {"اسم": "صباحي", "دقائق": 10, "تم": صح},
    {"اسم": "مسائي", "دقائق": 15}])
اطبع(دقائق_تنفس_لوحة(تنفس))
بدل_تم_تنفس(تنفس, "مسائي")
اطبع(دقائق_تنفس_لوحة(تنفس))
متغير تنس = بطاقة_حجز_ملعب_تنس("ملعب النادي", 2, 300, 4)
اطبع(إجمالي_تنس_بطاقة(تنس) + "|" + نص(قيمة_ملعب_تنس(تنس)["نصيب"]))
بدل_تأكيد_تنس(تنس)
اطبع(قيمة_ملعب_تنس(تنس)["مؤكد"])
متغير كلمات = لوحة_مراجعة_كلمات_إنجليزية([
    {"اسم": "سفر", "كلمات": 20, "محفوظة": 12},
    {"اسم": "شغل", "كلمات": 10, "محفوظة": 10}])
اطبع(باقي_كلمات_لوحة(كلمات))
زود_كلمات_محفوظة(كلمات, "سفر", 3)
اطبع(باقي_كلمات_لوحة(كلمات) + "|" + نص(قيمة_كلمات_إنجليزية(كلمات)[0]["نسبة"]))
متغير مجلة = بطاقة_اشتراك_مجلة_شهرية("مجلة العلوم", 12, 5, 1200)
اطبع(أعداد_مجلة_بطاقة(مجلة) + "|" + نص(قيمة_اشتراك_مجلة(مجلة)["سعر_عدد"]))
استلم_عدد_مجلة(مجلة)
اطبع(أعداد_مجلة_بطاقة(مجلة))
متغير مكتبة = لوحة_تنظيم_مكتبة_بيت([
    {"اسم": "رف روايات", "كتب": 20, "سعة": 30},
    {"اسم": "رف علمي", "كتب": 25, "سعة": 25}])
اطبع(أماكن_مكتبة_لوحة(مكتبة))
ضيف_كتاب_رف(مكتبة, "رف روايات", 2)
اطبع(أماكن_مكتبة_لوحة(مكتبة) + "|" + نص(قيمة_مكتبة_بيت(مكتبة)[0]["نسبة"]))
متغير نيلية = بطاقة_رحلة_نيلية_زجاجية("رحلة الغروب", 4, 500, 2, "images/gallery-coast.jpg")
اطبع(إجمالي_نيلية_بطاقة(نيلية) + "|" + نص(قيمة_رحلة_نيلية(نيلية)["سعر_ساعة"]))
بدل_جاهزية_رحلة_نيلية(نيلية)
اطبع(قيمة_رحلة_نيلية(نيلية)["جاهز"])
متغير خطوات = لوحة_تحدي_خطوات_أسبوعي([
    {"اسم": "السبت", "خطوات": 8000},
    {"اسم": "الأحد", "خطوات": 12000}])
اطبع(مجموع_خطوات_لوحة(خطوات))
حدث_خطوات_يوم(خطوات, "السبت", 10500)
اطبع(مجموع_خطوات_لوحة(خطوات) + "|" + نص(قيمة_تحدي_خطوات(خطوات)[0]["وصل"]))
""")
    assert "36|21000|70" in out, out
    assert "\n1\n" in out and "0|غلط" in out, out
    assert "7|100" in out and "\n6\n" in out, out
    assert "\n2\n" in out, out
    assert "2000|33.3" in out, out
    assert "350|5" in out, out
    assert "\n10\n" in out and "\n25\n" in out, out
    assert "600|150" in out, out
    assert "\n8\n" in out and "5|75" in out, out
    assert "7|100" in out, out
    assert "\n10\n" in out and "8|73.3" in out, out
    assert "2000|1000" in out, out
    assert "\n20000\n" in out and "22500|صح" in out, out
    assert out.count("صح") >= 5, out
check("بطاقات ولوحات: قاعة وأسانسير وسباحة وشنطة وأسنان وشرفة",
      _cards)


def _errors():
    expect_error('رسم_أعمدة_مصفوفة_نقاط([["أ", 120, 100], ["ب", 10, 100]])',
                 "بين صفر والأقصى")
    expect_error('رسم_منحنى_تراكمي_مظلل([["أ", [1, 2]], ["ب", [1, 2, 3]]])',
                 "3..24")
    expect_error('رسم_أشرطة_تقدم_متوازية([["أ", 50, 40], ["ب", 1, 10]])',
                 "بين صفر والكلي")
    expect_error('رسم_دوائر_هدف_متدرجة([["أ", -1, 100], ["ب", 1, 10]])',
                 "سالبة")
    expect_error('منتقي_ظل_بطاقة_واجهة("أ", "تقيل")', "مش معروف")
    expect_error('منتقي_تباعد_أقسام_صفحة("أ", "ضيق")', "مش معروف")
    expect_error('منتقي_حجم_عنوان_قسم("أ", "عملاق")', "مش معروف")
    expect_error('منتقي_لون_شارة_حالة("أ", "أزرق")', "مش معروف")
    expect_error('حقل_رقم_حجز_فندق("أ", "HTL-123")', "مش صالحة")
    expect_error('حقل_حرارة_جسم_يدوي("أ", 50)', "34..43")
    expect_error('بطاقة_حجز_قاعة_مؤتمرات("أ", 10, 11)', "مش صالحة")
    expect_error('لوحة_صيانة_أسانسير_شهرية([{"اسم": "أ", "أيام_باقية": 400}])',
                 "-365..365")
    expect_error('بطاقة_اشتراك_حمام_سباحة("أ", 12, 13)', "مش صالحة")
    expect_error('لوحة_تجهيز_شنطة_مدرسة([{"اسم": "أ", "وزن": 0}])',
                 "20 كيلو")
    expect_error('بطاقة_موعد_طبيب_أسنان("أ", "تنظيف", 1000, 2)',
                 "5..240")
    expect_error('لوحة_متابعة_نباتات_شرفة([{"اسم": "أ", "كل_أيام": 0}])',
                 "موجب")
    expect_error('بطاقة_تذكرة_حديقة_حيوان("أ", 0, 0, 100)',
                 "مش صالحين")
    expect_error('لوحة_تمارين_تنفس_يومية([{"اسم": "أ", "دقائق": 0}])',
                 "1..120")
    expect_error('بطاقة_حجز_ملعب_تنس("أ", 20, 300)', "لحد 12")
    expect_error('لوحة_مراجعة_كلمات_إنجليزية([{"اسم": "أ", "كلمات": 10, "محفوظة": 11}])',
                 "موجبة")
    expect_error('بطاقة_اشتراك_مجلة_شهرية("أ", 12, 13)', "مش صالحة")
    expect_error('لوحة_تنظيم_مكتبة_بيت([{"اسم": "أ", "كتب": 31, "سعة": 30}])',
                 "السعة")
    expect_error('بطاقة_رحلة_نيلية_زجاجية("أ", 0, 500)', "1..100")
    expect_error('لوحة_تحدي_خطوات_أسبوعي([{"اسم": "أ", "خطوات": 200000}])',
                 "0..100000")
    expect_error('قيمة_مصفوفة_نقاط("مش مكون")',
                 "رسم_أعمدة_مصفوفة_نقاط")
    expect_error("""
متغير مكتبة = لوحة_تنظيم_مكتبة_بيت([{"اسم": "رف", "كتب": 30, "سعة": 30}])
ضيف_كتاب_رف(مكتبة, "رف")
""", "آخر سعته")
check("أخطاء عربية: رسوم ومنتقيات وحقول وبطاقات ولوحات", _errors)


def _semantic():
    from sahl_lang.lexer import tokenize
    from sahl_lang.parser import Parser
    from sahl_lang.semantic import analyze
    errors = analyze(Parser(tokenize(
        'بطاقة_حجز_قاعة_مؤتمرات("أ", 0, 0)')).parse())
    assert any("موجبة" in str(e) for e in errors), errors
    expect_error('رسم_أعمدة_مصفوفة_نقاط([["أ", 120, 100], ["ب", 10, 100]])',
                 "بين صفر والأقصى")
    expect_error('حقل_رقم_حجز_فندق("أ", "x")', "مش صالحة")
    expect_error('منتقي_لون_شارة_حالة("أ", "أزرق")', "مش معروف")
    expect_error('حقل_حرارة_جسم_يدوي("أ", 50)', "34..43")
    expect_error('بطاقة_حجز_قاعة_مؤتمرات("أ", 0, 0)', "مش صالحة")
    expect_error('لوحة_تجهيز_شنطة_مدرسة([{"اسم": "أ", "وزن": 0}])',
                 "20 كيلو")
check("فحص دلالي للحرفيات قبل التشغيل", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير نقاط = رسم_أعمدة_مصفوفة_نقاط([["أ", 75, 100], ["ب", 40, 80]])
        متغير تراكمي = رسم_منحنى_تراكمي_مظلل([["أ", [2, 3, 5]]])
        متغير متوازية = رسم_أشرطة_تقدم_متوازية([["أ", 30, 40], ["ب", 45, 50]])
        متغير دوائر = رسم_دوائر_هدف_متدرجة([["أ", 80, 100], ["ب", 30, 50]])
        متغير ظل = منتقي_ظل_بطاقة_واجهة("ظل")
        متغير تباعد = منتقي_تباعد_أقسام_صفحة("تباعد")
        متغير عنوان = منتقي_حجم_عنوان_قسم("عنوان")
        متغير شارة = منتقي_لون_شارة_حالة("شارة")
        متغير حجز = حقل_رقم_حجز_فندق("حجز")
        متغير حرارة = حقل_حرارة_جسم_يدوي("حرارة")
        متغير قاعة = بطاقة_حجز_قاعة_مؤتمرات("قاعة", 120, 84)
        متغير أسانسير = لوحة_صيانة_أسانسير_شهرية(["فحص"])
        متغير سباحة = بطاقة_اشتراك_حمام_سباحة("سباحة", 12, 5)
        متغير شنطة = لوحة_تجهيز_شنطة_مدرسة(["كتاب"])
        متغير أسنان = بطاقة_موعد_طبيب_أسنان("عيادة", "تنظيف", 3000, 45)
        متغير شرفة = لوحة_متابعة_نباتات_شرفة(["ريحان"])
        متغير حديقة = بطاقة_تذكرة_حديقة_حيوان("حديقة", 2, 3, 100)
        متغير تنفس = لوحة_تمارين_تنفس_يومية(["صباحي"])
        متغير تنس = بطاقة_حجز_ملعب_تنس("ملعب", 2, 300)
        متغير كلمات = لوحة_مراجعة_كلمات_إنجليزية(["سفر"])
        متغير مجلة = بطاقة_اشتراك_مجلة_شهرية("مجلة", 12, 5)
        متغير مكتبة = لوحة_تنظيم_مكتبة_بيت(["رف"])
        متغير نيلية = بطاقة_رحلة_نيلية_زجاجية("رحلة", 4, 500)
        متغير خطوات = لوحة_تحدي_خطوات_أسبوعي(["السبت"])
        اطبع(قيمة_مصفوفة_نقاط(نقاط))
        اطبع(نظف_رقم_حجز_فندق("HTL123456"))
        اطبع(طول(مكونات_أندرويد_أك()))
    }
}
""")
    for needle in ("SahlWaveAK.dotMatrixColumns(",
                   "SahlWaveAK.cumulativeShadedCurve(",
                   "SahlWaveAK.parallelProgressBars(",
                   "SahlWaveAK.concentricGoalRings(",
                   "SahlWaveAK.cardShadowPicker(",
                   "SahlWaveAK.sectionSpacingPicker(",
                   "SahlWaveAK.sectionHeadingPicker(",
                   "SahlWaveAK.badgeTonePicker(",
                   "SahlWaveAK.hotelBookingInput(",
                   "SahlWaveAK.manualBodyTempInput(",
                   "SahlWaveAK.conferenceHallCard(",
                   "SahlWaveAK.elevatorMaintenanceBoard(",
                   "SahlWaveAK.swimmingPassCard(",
                   "SahlWaveAK.schoolBagBoard(",
                   "SahlWaveAK.dentistAppointmentCard(",
                   "SahlWaveAK.balconyPlantsBoard(",
                   "SahlWaveAK.zooTicketCard(",
                   "SahlWaveAK.breathingExercisesBoard(",
                   "SahlWaveAK.tennisCourtCard(",
                   "SahlWaveAK.englishWordsBoard(",
                   "SahlWaveAK.magazineSubscriptionCard(",
                   "SahlWaveAK.homeLibraryBoard(",
                   "SahlWaveAK.nileCruiseCard(",
                   "SahlWaveAK.weeklyStepsBoard(",
                   "SahlWaveAK.dotMatrixValue(",
                   "SahlWaveAK.normalizeHotelBooking(",
                   "import com.sahl.runtime.SahlWaveAK;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة AK", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة_أك() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(نقاط_مصفوفة_ممتلئة(75, 100)))
    ضيف(أجزاء, نص(نسبة_مصفوفة_نقاط(75, 100)))
    ضيف(أجزاء, نص(قيم_تراكمية_منحنى([2, 3, 5])))
    ضيف(أجزاء, نص(مجموع_تراكمي_منحنى([2, 3, 5])))
    ضيف(أجزاء, نص(نسبة_شريط_متوازي(30, 40)))
    ضيف(أجزاء, نص(باقي_شريط_متوازي(30, 40)))
    ضيف(أجزاء, نص(نسبة_حلقة_هدف_أك(80, 100)))
    ضيف(أجزاء, نص(حلقات_هدف_ممتلئة(80, 100)))
    ضيف(أجزاء, نص(ظل_بطاقة_قيمة("واضح")))
    ضيف(أجزاء, نص(تباعد_أقسام_قيمة("واسع")))
    ضيف(أجزاء, نص(حجم_عنوان_قسم_قيمة("كبير")))
    ضيف(أجزاء, لون_شارة_حالة_قيمة("نجاح"))
    ضيف(أجزاء, نظف_رقم_حجز_فندق("htl ١٢٣٤٥٦"))
    ضيف(أجزاء, نص(هل_رقم_حجز_فندق("HTL-123456")))
    ضيف(أجزاء, وصف_حرارة_جسم_يدوي(38.2))
    ضيف(أجزاء, نص(فرق_حرارة_عن_طبيعي(38.2)))
    ضيف(أجزاء, نص(مقاعد_قاعة_باقية(120, 84)))
    ضيف(أجزاء, نص(إيراد_قاعة_محجوزة(84, 250)))
    ضيف(أجزاء, نص(نسبة_امتلاء_قاعة(84, 120)))
    ضيف(أجزاء, نص(مهام_أسانسير_متأخرة([{"أيام_باقية": -2}, {"أيام_باقية": 5, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_صيانة_أسانسير([{"أيام_باقية": -2}, {"أيام_باقية": 5}])))
    ضيف(أجزاء, نص(زيارات_سباحة_باقية(12, 5)))
    ضيف(أجزاء, نص(سعر_زيارة_سباحة(1200, 12)))
    ضيف(أجزاء, نص(وزن_شنطة_مدرسة([{"وزن": 1.2}, {"وزن": 0.8}])))
    ضيف(أجزاء, نص(نسبة_تجهيز_شنطة([{"تم": صح}, {"تم": غلط}])))
    ضيف(أجزاء, نص(باقي_حساب_أسنان(3000, 1000)))
    ضيف(أجزاء, نص(نسبة_عربون_أسنان(1000, 3000)))
    ضيف(أجزاء, نص(نباتات_شرفة_عطشانة([{"كل_أيام": 3, "مر_أيام": 4}, {"كل_أيام": 7, "مر_أيام": 2}])))
    ضيف(أجزاء, نص(ساعات_شمس_شرفة([{"شمس_ساعات": 5}, {"شمس_ساعات": 3.5}])))
    ضيف(أجزاء, نص(إجمالي_تذاكر_حديقة(2, 3, 100, 50)))
    ضيف(أجزاء, نص(عدد_زوار_حديقة(2, 3)))
    ضيف(أجزاء, نص(دقائق_تنفس_منجزة([{"دقائق": 10, "تم": صح}, {"دقائق": 15}])))
    ضيف(أجزاء, نص(نسبة_تنفس_يومي([{"دقائق": 10, "تم": صح}, {"دقائق": 15}])))
    ضيف(أجزاء, نص(إجمالي_ملعب_تنس(2, 300)))
    ضيف(أجزاء, نص(نصيب_لاعب_تنس(2, 300, 4)))
    ضيف(أجزاء, نص(كلمات_إنجليزية_باقية([{"كلمات": 20, "محفوظة": 12}, {"كلمات": 10, "محفوظة": 10}])))
    ضيف(أجزاء, نص(نسبة_كلمات_محفوظة([{"كلمات": 20, "محفوظة": 12}, {"كلمات": 10, "محفوظة": 10}])))
    ضيف(أجزاء, نص(أعداد_مجلة_باقية(12, 5)))
    ضيف(أجزاء, نص(سعر_عدد_مجلة(1200, 12)))
    ضيف(أجزاء, نص(أماكن_رفوف_فاضية([{"كتب": 20, "سعة": 30}, {"كتب": 25, "سعة": 25}])))
    ضيف(أجزاء, نص(نسبة_امتلاء_مكتبة([{"كتب": 20, "سعة": 30}, {"كتب": 25, "سعة": 25}])))
    ضيف(أجزاء, نص(إجمالي_رحلة_نيلية(4, 500)))
    ضيف(أجزاء, نص(سعر_ساعة_رحلة_نيلية(4, 500, 2)))
    ضيف(أجزاء, نص(مجموع_خطوات_أسبوع([{"خطوات": 8000}, {"خطوات": 12000}])))
    ضيف(أجزاء, نص(أيام_هدف_خطوات([{"خطوات": 8000}, {"خطوات": 12000}, {"خطوات": 6000, "هدف": 5000}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_أك())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("8§75§[2، 5، 10]§10§75§10§80§4§8§28§22§#256B57§"
            "HTL-123456§صح§مرتفعة§1.2§36§21000§70§1§-2§7§100§"
            "2§50§2000§33.3§1§8.5§350§5§10§40§600§150§8§73.3§"
            "7§100§10§81.8§2000§1000§20000§2§24")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_أك()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_أك",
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
        print("  ✓ تطابق Java فعلي: دوال AK النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
