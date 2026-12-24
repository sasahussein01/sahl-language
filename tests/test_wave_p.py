#!/usr/bin/env python3
# اختبارات موجة P (أندرويد وتصميم): سانكي ومساحات وقطبي وارتباط،
# تدرج وخط وتباعد وإحداثيات وبوصلة وسرعة، رسم حر وملاحظة ومقاعد
# وجدول وطابور ومزاد وأهداف وعادة ووجبات ومباراة.
# حدود: المفسر حالة ومعاينة؛ الرسم واللمس في APK.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_p import (WAVE_P_COMPONENTS, compass_direction,
                              duration_at_speed, format_coordinates,
                              habit_streaks, polar_sectors,
                              sankey_flows, strongest_correlation,
                              treemap_areas, valid_coordinates)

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
    flows = sankey_flows([["دخل", "أكل", 40],
                          ["دخل", "ادخار", 60],
                          ["أكل", "سوق", 25]])
    assert flows[1]["نسبة"] == 48, flows
    assert sankey_flows([["أ", "أ", 1], ["أ", "ب", 1]]) == []
    areas = treemap_areas([["أ", 50], ["ب", 30], ["ج", 20]])
    assert areas[0]["نسبة"] == 50 and areas[0]["عرض"] == 50, areas
    assert abs(sum(a["عرض"] * a["ارتفاع"] / 100
                   for a in areas) - 100) < 0.2, areas
    sectors = polar_sectors([["شمال", 10], ["شرق", 5],
                             ["جنوب", 8]])
    assert sectors[1]["زاوية_بداية"] == 120, sectors
    assert sectors[1]["نسبة_نصف_قطر"] == 50, sectors
    strongest = strongest_correlation(
        ["أ", "ب", "ج"],
        [[1, 0.8, -0.2], [0.8, 1, 0.1], [-0.2, 0.1, 1]])
    assert strongest == {"أول": "أ", "ثاني": "ب",
                         "قيمة": 0.8}, strongest
    assert strongest_correlation(["أ", "ب"],
                                 [[1, 0.5], [0.4, 1]]) == {}
    assert compass_direction(0) == "شمال"
    assert compass_direction(225) == "جنوب غرب"
    assert compass_direction(-90) == "غرب"
    assert format_coordinates(30.0444, 31.2357) == \
        "30.0444, 31.2357"
    assert format_coordinates(91, 31) == ""
    assert valid_coordinates(-90, 180)
    assert not valid_coordinates(0, 181)
    assert duration_at_speed(120, 1.5) == 80
    assert duration_at_speed(120, 0) == 0
    streaks = habit_streaks([True, False, True, True])
    assert streaks == {"حالية": 2, "أطول": 2, "نسبة": 75,
                       "مكتمل": 3}, streaks
    assert habit_streaks([])["حالية"] == 0
    assert len(WAVE_P_COMPONENTS) == 20
    assert len(set(WAVE_P_COMPONENTS)) == 20
check("دوال نقية: تدفق ومساحات وقطاعات وارتباط وبوصلة وعادة",
      _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير سانكي = رسم_سانكي([["دخل", "أكل", 40], ["دخل", "ادخار", 60],
    ["أكل", "سوق", 25]], دالة(ق) { ضيف(سجل, طول(ق)) })
اطبع(مجموع_تدفق_سانكي(سانكي))
اطبع(أقوى_تدفق_سانكي(سانكي)["إلى"] + "|" + نص(أقوى_تدفق_سانكي(سانكي)["نسبة"]))
حدث_سانكي(سانكي, [["أ", "ب", 30], ["أ", "ج", 70]])
اطبع(قيمة_سانكي(سانكي)[1]["نسبة"])
متغير مساحات = رسم_مساحات_شجرية([["مذاكرة", 50], ["رياضة", 30], ["راحة", 20]])
اطبع(أكبر_مساحة_شجرية(مساحات)["عنوان"] + "|" + نص(قيمة_مساحات_شجرية(مساحات)[0]["عرض"]))
حدث_مساحات_شجرية(مساحات, [["أ", 75], ["ب", 25]])
اطبع(قيمة_مساحات_شجرية(مساحات)[0]["نسبة"])
متغير قطبي = رسم_قطبي([["شمال", 10], ["شرق", 5], ["جنوب", 8], ["غرب", 6]])
اطبع(أعلى_قطاع_قطبي(قطبي)["عنوان"] + "|" + نص(قيمة_قطبي(قطبي)[1]["زاوية_بداية"]))
حدث_قطبي(قطبي, [["أ", 4], ["ب", 9], ["ج", 2]])
اطبع(أعلى_قطاع_قطبي(قطبي)["عنوان"])
متغير ارتباط = رسم_مصفوفة_ارتباط(["مذاكرة", "نوم", "درجات"],
    [[1, 0.4, 0.8], [0.4, 1, 0.3], [0.8, 0.3, 1]])
اطبع(أقوى_ارتباط(ارتباط)["أول"] + "|" + نص(قيمة_ارتباط_زوج(ارتباط, "نوم", "درجات")))
حدث_ارتباط(ارتباط, ["أ", "ب"], [[1, -0.6], [-0.6, 1]])
اطبع(قيمة_ارتباط(ارتباط)["أقوى_زوج"]["قيمة"])
اطبع(سجل)
""")
    assert "\n125\n" in out and "ادخار|48" in out, out
    assert "\n70\n" in out and "مذاكرة|50" in out, out
    assert "\n75\n" in out and "شمال|90" in out, out
    assert "\nب\n" in out and "مذاكرة|0.3" in out, out
    assert "\n-0.6\n" in out and "[2]" in out, out
check("رسوم: سانكي ومساحات بتخطيط وقطبي وارتباط متماثل", _charts)


def _pickers():
    out = run("""
متغير سجل = []
متغير تدرج = منتقي_تدرج_لوني([
    {"عنوان": "مريمي", "ألوان": ["#256B57", "#7FB894"]},
    {"عنوان": "رملي", "ألوان": ["#8A6D3B", "#E8DCC8", "#B08968"]}],
    "رملي", دالة(ق) { ضيف(سجل, ق["عنوان"]) })
اطبع(قيمة_تدرج_لوني(تدرج)["عنوان"] + "|" + نص(طول(ألوان_تدرج_لوني(تدرج))))
عين_تدرج_لوني(تدرج, 0)
عين_تدرج_لوني(تدرج, "مريمي")
اطبع(قيمة_تدرج_لوني(تدرج)["ألوان"][0])
متغير خط = منتقي_حجم_خط_قراءة("خط القراءة", 18)
كبر_خط_قراءة(خط, 2)
اطبع(قيمة_حجم_خط_قراءة(خط) + "|" + نص(مقياس_خط_قراءة(خط)))
عين_حجم_خط_قراءة(خط, 99)
اطبع(قيمة_حجم_خط_قراءة(خط))
متغير تباعد = منتقي_تباعد_أسطر("تباعد", 1.42)
اطبع(قيمة_تباعد_أسطر(تباعد) + "|" + وصف_تباعد_أسطر(تباعد))
عين_تباعد_أسطر(تباعد, 1.8)
اطبع(وصف_تباعد_أسطر(تباعد))
متغير موقع = حقل_إحداثيات("مكان الدرس", 30.0444, 31.2357)
اطبع(نص_إحداثيات(موقع))
عين_إحداثيات(موقع, 29.9792, 31.1342)
اطبع(قيمة_إحداثيات(موقع)["خط_عرض"])
متغير بوصلة = منتقي_اتجاه_بوصلة("اتجاه", 350)
ادر_بوصلة(بوصلة, 20)
اطبع(قيمة_اتجاه_بوصلة(بوصلة)["درجات"] + "|" + قيمة_اتجاه_بوصلة(بوصلة)["اتجاه"])
عين_اتجاه_بوصلة(بوصلة, 225)
اطبع(قيمة_اتجاه_بوصلة(بوصلة)["اتجاه"])
متغير سرعة = منتقي_سرعة_تشغيل("سرعة الدرس", 1.4)
اطبع(قيمة_سرعة_تشغيل(سرعة) + "|" + نص_سرعة_تشغيل(سرعة))
عين_سرعة_تشغيل(سرعة, 2)
اطبع(نص_سرعة_تشغيل(سرعة))
اطبع(سجل)
""")
    assert "رملي|3" in out and "#256B57" in out, out
    assert "20|1.25" in out and "\n28\n" in out, out
    assert "1.5|واسع" in out and "واسع جداً" in out, out
    assert "30.0444, 31.2357" in out and "29.9792" in out, out
    assert "10|شمال" in out and "جنوب غرب" in out, out
    assert "1.5|1.5×" in out and "\n2×\n" in out, out
    assert "[مريمي]" in out, out
check("منتقيات: تدرج وخط وتباعد وإحداثيات وبوصلة وسرعة",
      _pickers)


def _interactive():
    out = run("""
متغير رسم = لوحة_رسم_حر("اسكتش", "#2c6")
ضف_ضربة_رسم(رسم, [[0, 0], [100, 50], [200, 0]])
ضف_ضربة_رسم(رسم, [{"س": 10, "ص": 10}, {"س": 90, "ص": 90}])
اطبع(قيمة_رسم_حر(رسم)["ضربات"] + "|" + نص(قيمة_رسم_حر(رسم)["نقاط"]) + "|" + قيمة_رسم_حر(رسم)["لون"])
تراجع_رسم_حر(رسم)
اطبع(قيمة_رسم_حر(رسم)["ضربات"])
امسح_رسم_حر(رسم)
اطبع(قيمة_رسم_حر(رسم)["نقاط"])
متغير ملاحظة = محرر_ملاحظة_منسقة("ملخص", "درس مهم اليوم")
بدل_تنسيق_ملاحظة(ملاحظة, "عريض")
بدل_تنسيق_ملاحظة(ملاحظة, "underline")
اطبع(قيمة_ملاحظة_منسقة(ملاحظة)["كلمات"] + "|" + نص(قيمة_ملاحظة_منسقة(ملاحظة)["عريض"]))
عين_نص_ملاحظة_منسقة(ملاحظة, "أربع كلمات هنا دلوقتي")
اطبع(قيمة_ملاحظة_منسقة(ملاحظة)["كلمات"])
متغير مقاعد = منتقي_مقاعد("سينما", 3, 5, ["B2", "B3"], 2)
بدل_مقعد(مقاعد, "A2")
بدل_مقعد(مقاعد, "A1")
اطبع(قيمة_مقاعد(مقاعد))
اطبع(مقاعد_متاحة(مقاعد))
بدل_مقعد(مقاعد, "A1")
اطبع(قيمة_مقاعد(مقاعد))
امسح_مقاعد_مختارة(مقاعد)
اطبع(مقاعد_متاحة(مقاعد))
""")
    assert "2|5|#22CC66" in out, out
    assert "\n1\n" in out and "\n0\n" in out, out
    assert "3|صح" in out and "\n4\n" in out, out
    assert "[A1، A2]" in out and "\n11\n" in out, out
    assert "[A2]" in out and "\n13\n" in out, out
check("تفاعلي: رسم حر وملاحظة منسقة ومقاعد بحد أقصى",
      _interactive)


def _organize():
    out = run("""
متغير جدول = جدول_حصص_أسبوعي([
    {"يوم": "الأحد", "مادة": "رياضيات", "بداية": "10:00", "نهاية": "11:00"},
    {"يوم": "السبت", "مادة": "عربي", "بداية": "09:00", "نهاية": "10:00", "مكان": "قاعة 2"}])
اطبع(قيمة_جدول_حصص(جدول)[0]["مادة"])
ضف_حصة_جدول(جدول, ["السبت", "إنجليزي", "11:00", "12:00"])
اطبع(طول(حصص_يوم(جدول, "السبت")))
احذف_حصة_جدول(جدول, "عربي")
اطبع(قيمة_جدول_حصص(جدول)[0]["مادة"])
متغير طابور = قائمة_انتظار_ذكية([
    {"اسم": "أحمد", "أولوية": 2}, {"اسم": "سارة", "أولوية": 5},
    {"اسم": "عمر", "أولوية": 3}])
اطبع(التالي_في_طابور(طابور) + "|" + نص(عدد_منتظرين(طابور)))
ضف_لطابور(طابور, {"اسم": "منى", "أولوية": 4})
اطبع(نادي_التالي_طابور(طابور))
اطبع(التالي_في_طابور(طابور))
احذف_من_طابور(طابور, "عمر")
اطبع(عدد_منتظرين(طابور))
متغير مزاد = مزاد_هادي("لوحة", 500, 50)
اطبع(قيمة_مزاد(مزاد)["أقل_مزايدة_تالية"])
زايد_مزاد(مزاد, 600)
اطبع(قيمة_مزاد(مزاد)["أعلى_مزايدة"] + "|" + نص(قيمة_مزاد(مزاد)["مزايدات"]))
عين_زيادة_مزاد(مزاد, 25)
اطبع(قيمة_مزاد(مزاد)["أقل_مزايدة_تالية"])
""")
    assert "\nعربي\n" in out and "\n2\n" in out, out
    assert "إنجليزي" in out and "سارة|3" in out, out
    assert "\nسارة\n" in out and "\nمنى\n" in out, out
    assert "\n550\n" in out and "600|1" in out, out
    assert "\n625\n" in out, out
check("تنظيم: جدول مرتب وطابور أولوية ومزاد بحد أدنى",
      _organize)


def _life():
    out = run("""
متغير أهداف = لوحة_أهداف_أسبوعية([
    {"عنوان": "مذاكرة", "هدف": 10, "حالي": 4, "أيقونة": "edit"},
    {"عنوان": "رياضة", "هدف": 5, "حالي": 5}])
زود_هدف_أسبوعي(أهداف, "مذاكرة", 3)
اطبع(قيمة_أهداف_أسبوعية(أهداف)[0]["نسبة"])
اطبع(نسبة_أهداف_أسبوعية(أهداف) + "|" + نص(أهداف_مكتملة(أهداف)))
عين_تقدم_هدف(أهداف, "مذاكرة", 10)
اطبع(أهداف_مكتملة(أهداف))
متغير عادة = متتبع_عادة_سلسلة("قراءة", [صح, صح, غلط, صح, صح, صح, غلط])
اطبع(قيمة_عادة(عادة)["أطول_سلسلة"] + "|" + نص(سلسلة_حالية_عادة(عادة)))
بدل_يوم_عادة(عادة, 6)
اطبع(سلسلة_حالية_عادة(عادة) + "|" + نص(قيمة_عادة(عادة)["نسبة"]))
عين_أيام_عادة(عادة, [صح, صح, صح, صح, صح, صح, صح])
اطبع(قيمة_عادة(عادة)["نسبة"])
متغير وجبات = مخطط_وجبات_أسبوعي([
    {"يوم": "الأحد", "فطار": "فول", "غدا": "فراخ"},
    {"يوم": "السبت", "فطار": "بيض", "عشا": "زبادي"}])
اطبع(قيمة_وجبات(وجبات)[0]["يوم"] + "|" + نص(وجبات_مملوءة(وجبات)))
عين_وجبة(وجبات, "الاثنين", "غدا", "سمك")
اطبع(وجبات_مملوءة(وجبات))
امسح_يوم_وجبات(وجبات, "السبت")
اطبع(وجبات_مملوءة(وجبات))
متغير مباراة = بطاقة_مباراة_مباشرة("الأهلي", "الزمالك")
قدم_دقيقة_مباراة(مباراة, 23)
سجل_هدف_مباراة(مباراة, "مضيف")
قدم_دقيقة_مباراة(مباراة, 40)
سجل_هدف_مباراة(مباراة, "الزمالك")
اطبع(نتيجة_مباراة(مباراة) + "|" + قيمة_مباراة(مباراة)["حالة"])
قدم_دقيقة_مباراة(مباراة, 30)
اطبع(قيمة_مباراة(مباراة)["حالة"] + "|" + نص(طول(قيمة_مباراة(مباراة)["أحداث"])))
صفر_مباراة(مباراة)
اطبع(نتيجة_مباراة(مباراة))
""")
    assert "\n70\n" in out and "80|1" in out, out
    assert "\n2\n" in out and "3|0" in out, out
    assert "4|85.7" in out and "\n100\n" in out, out
    assert "السبت|4" in out and "\n5\n" in out, out
    assert "\n3\n" in out, out
    assert "الأهلي 1 - 1 الزمالك|جارية" in out, out
    assert "انتهت|2" in out, out
    assert "الأهلي 0 - 0 الزمالك" in out, out
check("حياة: أهداف وعادة بسلسلة ووجبات ومباراة بأحداث", _life)


def _errors():
    expect_error('رسم_سانكي([["أ", "أ", 1], ["أ", "ب", 1]])',
                 "مختلفين")
    expect_error('رسم_سانكي([["أ", "ب", 0], ["أ", "ج", 1]])',
                 "موجبة")
    expect_error('رسم_مساحات_شجرية([["أ", -1], ["ب", 2]])',
                 "سالبة")
    expect_error('رسم_قطبي([["أ", 1], ["ب", 2]])', "رسم_قطبي")
    expect_error('رسم_مصفوفة_ارتباط(["أ", "ب"], '
                 '[[1, 0.5], [0.4, 1]])', "متماثلة")
    expect_error('رسم_مصفوفة_ارتباط(["أ", "ب"], '
                 '[[0.9, 0.5], [0.5, 1]])', "قطر")
    expect_error('منتقي_تدرج_لوني([{"عنوان": "أ", '
                 '"ألوان": ["أخضر", "#fff"]}, '
                 '{"عنوان": "ب", "ألوان": ["#000", "#fff"]}])',
                 "مش صالح")
    expect_error('حقل_إحداثيات("أ", 91, 31)', "خارج نطاق")
    expect_error('لوحة_رسم_حر("أ", "أخضر")', "مش صالح")
    expect_error('بدل_تنسيق_ملاحظة(محرر_ملاحظة_منسقة("أ"), "كبير")',
                 "عريض")
    expect_error('منتقي_مقاعد("أ", 2, 3, ["Z9"])', "مش موجود")
    expect_error('بدل_مقعد(منتقي_مقاعد("أ", 2, 3, ["A1"]), "A1")',
                 "مشغول")
    expect_error('جدول_حصص_أسبوعي([{"يوم": "يوم_غلط", '
                 '"مادة": "أ", "بداية": "09:00", '
                 '"نهاية": "10:00"}])', "مش معروف")
    expect_error('جدول_حصص_أسبوعي([{"يوم": "السبت", '
                 '"مادة": "أ", "بداية": "10:00", '
                 '"نهاية": "09:00"}])', "بعد بدايتها")
    expect_error('قائمة_انتظار_ذكية(["أحمد", "أحمد"])', "مكرر")
    expect_error('زايد_مزاد(مزاد_هادي("أ", 500, 50), 520)',
                 "الحد الأدنى")
    expect_error('لوحة_أهداف_أسبوعية([{"عنوان": "أ", "هدف": 0}])',
                 "موجباً")
    expect_error('متتبع_عادة_سلسلة("أ", [صح, صح])',
                 "متتبع_عادة_سلسلة")
    expect_error('مخطط_وجبات_أسبوعي([{"يوم": "السبت"}, '
                 '{"يوم": "السبت"}])', "مكرر")
    expect_error('بطاقة_مباراة_مباشرة("أ", "أ")', "مختلفين")
    expect_error('قيمة_سانكي("مش مكون")', "رسم_سانكي")
check("أخطاء عربية: رسوم ومنتقيات وتنظيم وحياة", _errors)


def _semantic():
    expect_error('رسم_سانكي([["أ", "أ", 1], ["أ", "ب", 1]])',
                 "مختلفين")
    expect_error('رسم_مصفوفة_ارتباط(["أ", "ب"], '
                 '[[1, 0.5], [0.4, 1]])', "متماثلة")
    expect_error('حقل_إحداثيات("أ", 91, 31)', "خارج نطاق")
    expect_error('منتقي_مقاعد("أ", 2, 3, ["Z9"])', "مش موجود")
    expect_error('متتبع_عادة_سلسلة("أ", [صح, صح])',
                 "متتبع_عادة_سلسلة")
    expect_error('قائمة_انتظار_ذكية(["أحمد", "أحمد"])', "مكرر")
check("فحص دلالي للحرفيات قبل التشغيل", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير سانكي = رسم_سانكي([["أ", "ب", 30], ["أ", "ج", 70]])
        متغير مساحات = رسم_مساحات_شجرية([["أ", 60], ["ب", 40]])
        متغير قطبي = رسم_قطبي([["أ", 3], ["ب", 5], ["ج", 4]])
        متغير ارتباط = رسم_مصفوفة_ارتباط(["أ", "ب"], [[1, 0.5], [0.5, 1]])
        متغير تدرج = منتقي_تدرج_لوني([{"عنوان": "أ", "ألوان": ["#256B57", "#7FB894"]}, {"عنوان": "ب", "ألوان": ["#8A6D3B", "#E8DCC8"]}])
        متغير خط = منتقي_حجم_خط_قراءة("خط", 18)
        متغير تباعد = منتقي_تباعد_أسطر("تباعد", 1.5)
        متغير موقع = حقل_إحداثيات("موقع", 30.0444, 31.2357)
        متغير بوصلة = منتقي_اتجاه_بوصلة("اتجاه", 45)
        متغير سرعة = منتقي_سرعة_تشغيل("سرعة", 1.5)
        متغير رسم = لوحة_رسم_حر("رسم")
        متغير ملاحظة = محرر_ملاحظة_منسقة("ملاحظة", "نص")
        متغير مقاعد = منتقي_مقاعد("مقاعد", 3, 5, ["B2"], 2)
        متغير جدول = جدول_حصص_أسبوعي([{"يوم": "السبت", "مادة": "عربي", "بداية": "09:00", "نهاية": "10:00"}])
        متغير طابور = قائمة_انتظار_ذكية([{"اسم": "أحمد", "أولوية": 3}])
        متغير مزاد = مزاد_هادي("لوحة", 500, 50)
        متغير أهداف = لوحة_أهداف_أسبوعية([{"عنوان": "مذاكرة", "هدف": 10, "حالي": 4}])
        متغير عادة = متتبع_عادة_سلسلة("قراءة", [صح, صح, غلط, صح, صح, صح, صح])
        متغير وجبات = مخطط_وجبات_أسبوعي([{"يوم": "السبت", "فطار": "بيض"}])
        متغير مباراة = بطاقة_مباراة_مباشرة("الأهلي", "الزمالك")
        اطبع(قيمة_سانكي(سانكي))
        اطبع(اتجاه_بوصلة(225))
        اطبع(طول(مكونات_تدفق_قراءة_تنظيم()))
    }
}
""")
    for needle in ("SahlWaveP.sankeyChart(",
                   "SahlWaveP.treemapChart(",
                   "SahlWaveP.polarChart(",
                   "SahlWaveP.correlationMatrix(",
                   "SahlWaveP.gradientPicker(",
                   "SahlWaveP.readingFontPicker(",
                   "SahlWaveP.lineSpacingPicker(",
                   "SahlWaveP.coordinateInput(",
                   "SahlWaveP.compassPicker(",
                   "SahlWaveP.playbackSpeedPicker(",
                   "SahlWaveP.freehandCanvas(",
                   "SahlWaveP.richNoteEditor(",
                   "SahlWaveP.seatPicker(",
                   "SahlWaveP.classSchedule(",
                   "SahlWaveP.smartQueue(",
                   "SahlWaveP.calmAuction(",
                   "SahlWaveP.weeklyGoalsBoard(",
                   "SahlWaveP.habitStreak(",
                   "SahlWaveP.mealPlanner(",
                   "SahlWaveP.liveMatchCard(",
                   "SahlWaveP.sankeyValue(",
                   "SahlWaveP.compassDirection(",
                   "import com.sahl.runtime.SahlWaveP;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة P العشرين", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-p-studio")
    assert os.path.isfile(os.path.join(base, "sahl.json"))
    source = ""
    for dirpath, _dirs, files in os.walk(
            os.path.join(base, "src")):
        for name in files:
            if name.endswith(".sahl"):
                with open(os.path.join(dirpath, name),
                          encoding="utf-8") as fh:
                    source += fh.read()
    for component in WAVE_P_COMPONENTS:
        assert component in source, component
    with open(os.path.join(base, "sahl.json"),
              encoding="utf-8") as fh:
        assert "com.mostafa.sahlwavep" in fh.read()
check("تطبيق إثبات wave-p-studio بيستعمل العشرين مكوناً",
      _example)


PARITY = """
استورد نصوص
دالة فحص_موجةP() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(تدفقات_سانكي([["دخل", "أكل", 40], ["دخل", "ادخار", 60], ["أكل", "سوق", 25]])[1]["نسبة"]))
    ضيف(أجزاء, نص(مساحات_شجرية([["أ", 50], ["ب", 30], ["ج", 20]])[0]["عرض"]))
    ضيف(أجزاء, نص(قطاعات_قطبية([["شمال", 10], ["شرق", 5], ["جنوب", 8]])[1]["زاوية_بداية"]))
    ضيف(أجزاء, نص(أقوى_ارتباط_من_مصفوفة(["أ", "ب", "ج"], [[1, 0.8, -0.2], [0.8, 1, 0.1], [-0.2, 0.1, 1]])["قيمة"]))
    ضيف(أجزاء, اتجاه_بوصلة(225))
    ضيف(أجزاء, تنسيق_إحداثيات(30.0444, 31.2357))
    ضيف(أجزاء, نص(هل_إحداثيات_صحيحة(91, 31)))
    ضيف(أجزاء, نص(مدة_بسرعة_تشغيل(120, 1.5)))
    ضيف(أجزاء, نص(سلسلة_عادة_من_قائمة([صح, غلط, صح, صح])["حالية"]))
    ضيف(أجزاء, نص(طول(مكونات_تدفق_قراءة_تنظيم())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("48§50§120§0.8§جنوب غرب§30.0444, 31.2357§غلط§80§2§20")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجةP()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجةP",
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
        print("  ✓ تطابق Java فعلي: تدفق ومساحات وبوصلة على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
