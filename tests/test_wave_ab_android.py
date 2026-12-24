#!/usr/bin/env python3
# اختبارات موجة AB (أندرويد وتصميم): أعمدة متجاورة ودوائر
# متداخلة وساعة يومية ومنحنى تعلم، منتقيات مستوى لغة ووحدة
# قياس وحجم صورة ونمط تنبيه، حقلا رمز بريدي ورقم فاتورة،
# وبطاقات ولوحات زجاجية. حدود: المفسر حالة ومعاينة؛
# الرسم والصور في APK، والبيانات المعطاة مش خدمات حقيقية.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_ab_android import (
    ANDROID_AB_COMPONENTS, alert_pattern, budget_remaining,
    convert_unit, fitness_total, grouped_totals, image_size_dims,
    is_valid_invoice, is_valid_postal, language_level_score,
    learning_gain, monthly_installment, normalize_invoice,
    normalize_postal, peak_hour, price_per_meter, reading_percent,
    shopping_total, subscription_days, venn_summary,
    weather_category)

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
    assert grouped_totals([["أ", [10, 20]], ["ب", [5, 5]]]) == [30, 10]
    assert venn_summary(40, 30, 12) == {
        "أ": 40, "ب": 30, "تقاطع": 12, "اتحاد": 58,
        "أ_فقط": 28, "ب_فقط": 18}
    assert venn_summary(10, 5, 99)["تقاطع"] == 5
    hours = [0] * 24
    hours[21] = 9
    assert peak_hour(hours) == 21
    assert peak_hour([1, 2]) == -1
    assert learning_gain([40, 60, 80]) == 100
    assert learning_gain([0, 50]) == 0
    assert language_level_score("b2") == 65
    assert language_level_score("Z9") == -1
    assert convert_unit(1, "كيلومتر", "متر") == 1000
    assert convert_unit(1, "ميل", "كيلومتر") == 1.61
    assert convert_unit(1, "متر", "كيلو") == -1
    assert normalize_postal("١١٥١١") == "11511"
    assert normalize_postal("115-11") == "11511"
    assert not is_valid_postal("1234")
    assert normalize_invoice("inv 2026 7") == "INV-2026-007"
    assert normalize_invoice("INV-2026-1234") == "INV-2026-1234"
    assert not is_valid_invoice("فاتورة-1")
    assert image_size_dims("كبير") == {
        "اسم": "كبير", "عرض": 1920, "ارتفاع": 1440}
    assert image_size_dims("ضخم")["اسم"] == ""
    assert alert_pattern("قوي") == [0, 160, 80, 160, 80, 220]
    assert alert_pattern("صامت") == []
    assert price_per_meter(900000, 120) == 7500
    assert price_per_meter(100, 0) == 0
    assert monthly_installment(12000, 12) == 1000
    assert monthly_installment(100, 0) == 0
    assert reading_percent(75, 300) == 25
    assert reading_percent(400, 300) == 100
    assert fitness_total([30, -5, 20]) == 50
    assert weather_category(36, 75, 10) == "حار، رطب"
    assert weather_category(20, 40, 40) == "معتدل، رياح قوية"
    assert weather_category(10, 40, 5) == "بارد"
    assert shopping_total([{"كمية": 2, "سعر": 30},
                           {"سعر": 15}]) == 75
    assert budget_remaining(1000, 1250) == -250
    assert subscription_days(30, 40) == 0
    assert len(ANDROID_AB_COMPONENTS) == 20
    assert len(set(ANDROID_AB_COMPONENTS)) == 20
check("دوال نقية: مجاميع ودوائر وقمة وتحسن ووحدات وحقول", _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير أعمدة = رسم_أعمدة_متجاورة([
    {"عنوان": "يناير", "قيم": [10, 20]},
    {"عنوان": "فبراير", "قيم": [15, 25]}],
    دالة(ق) { ضيف(سجل, طول(ق)) })
اطبع(أعلى_مجموعة_أعمدة(أعمدة)["عنوان"] + "|" + نص(قيمة_أعمدة_متجاورة(أعمدة)[0]["مجموع"]))
حدث_أعمدة_متجاورة(أعمدة, [["مارس", [30, 5]], ["أبريل", [10, 10]]])
اطبع(أعلى_مجموعة_أعمدة(أعمدة)["مجموع"])
متغير دوائر = رسم_دوائر_متداخلة("قراءة", 40, "رياضة", 30, 12)
اطبع(قيمة_دوائر_متداخلة(دوائر)["اتحاد"])
حدث_دوائر_متداخلة(دوائر, 10, 10, 4)
اطبع(قيمة_دوائر_متداخلة(دوائر)["أ_فقط"])
متغير ساعات = رسم_ساعة_يومية([0,0,0,0,0,0,1,2,3,4,5,6,7,8,6,5,4,3,5,7,9,12,8,2])
اطبع(ساعة_قمة_يومية(ساعات))
حدث_ساعة_يومية(ساعات, [9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0])
اطبع(ساعة_قمة_يومية(ساعات) + "|" + نص(قيمة_ساعة_يومية(ساعات)[0]["قيمة"]))
متغير تعلم = رسم_منحنى_تعلم([40, 55, 70, 80])
اطبع(تحسن_منحنى_تعلم(تعلم) + "|" + نص(قيمة_منحنى_تعلم(تعلم)["متوسط"]))
حدث_منحنى_تعلم(تعلم, [50, 50, 100])
اطبع(قيمة_منحنى_تعلم(تعلم)["أعلى"])
اطبع(سجل)
""")
    assert "فبراير|30" in out and "\n35\n" in out, out
    assert "\n58\n" in out and "\n6\n" in out, out
    assert "\n21\n" in out and "0|9" in out, out
    assert "100|61.3" in out and "\n100\n" in out, out
check("رسوم: أعمدة بقمة ودوائر باتحاد وساعة بقمة ومنحنى بتحسن",
      _charts)


def _forms():
    out = run("""
متغير سجل = []
متغير مستوى = منتقي_مستوى_لغة("إنجليزي", "b1",
    دالة(ق) { ضيف(سجل, ق) })
اطبع(قيمة_مستوى_لغة(مستوى) + "|" + نص(نقاط_مستوى_منتقي(مستوى)))
عين_مستوى_لغة(مستوى, "C1")
عين_مستوى_لغة(مستوى, "C1")
اطبع(نقاط_مستوى_منتقي(مستوى))
متغير وحدة = منتقي_وحدة_قياس("مسافة", "كيلومتر")
اطبع(حول_من_وحدة_منتقي(وحدة, 2, "متر"))
عين_وحدة_قياس(وحدة, "ميل")
اطبع(قيمة_وحدة_قياس(وحدة))
متغير بريدي = حقل_رمز_بريدي("الرمز", "١١٥١١")
اطبع(قيمة_رمز_بريدي(بريدي) + "|" + نص(هل_رمز_بريدي_صحيح(بريدي)))
عين_رمز_بريدي(بريدي, "21111")
اطبع(قيمة_رمز_بريدي(بريدي))
متغير فاتورة = حقل_رقم_فاتورة("فاتورة", "inv 2026 7")
اطبع(قيمة_رقم_فاتورة(فاتورة) + "|" + نص(هل_رقم_فاتورة_صحيح(فاتورة)))
عين_رقم_فاتورة(فاتورة, "INV-2027-42")
اطبع(قيمة_رقم_فاتورة(فاتورة))
متغير حجم = منتقي_حجم_صورة("صورة", "كبير")
اطبع(أبعاد_حجم_منتقي(حجم)["عرض"])
عين_حجم_صورة(حجم, "أصلي")
اطبع(قيمة_حجم_صورة(حجم) + "|" + نص(أبعاد_حجم_منتقي(حجم)["عرض"]))
متغير تنبيه = منتقي_نمط_تنبيه("تنبيه", "هادي")
اطبع(نمط_اهتزاز_منتقي(تنبيه))
عين_نمط_تنبيه(تنبيه, "قوي")
اطبع(قيمة_نمط_تنبيه(تنبيه))
اطبع(سجل)
""")
    assert "B1|45" in out and "\n85\n" in out, out
    assert "\n2000\n" in out and "\nميل\n" in out, out
    assert "11511|صح" in out and "\n21111\n" in out, out
    assert "INV-2026-007|صح" in out, out
    assert "INV-2027-042" in out and "\n1920\n" in out, out
    assert "أصلي|0" in out and "[0، 40]" in out, out
    assert "\nقوي\n" in out and "[C1]" in out, out
check("منتقيات وحقول: مستوى ووحدة وبريدي وفاتورة وحجم وتنبيه",
      _forms)


def _cards():
    out = run("""
متغير عقار = بطاقة_عقار_زجاجية("شقة النيل", 900000, 120, 3, "images/hero.jpg")
اطبع(سعر_متر_عقار_بطاقة(عقار))
بدل_مفضلة_عقار(عقار)
اطبع(قيمة_عقار_زجاجي(عقار)["مفضلة"])
متغير وظيفة = بطاقة_وظيفة_زجاجية("مطور", "شركة هادية", 8000, 12000)
اطبع(متوسط_راتب_وظيفة(وظيفة))
بدل_تقديم_وظيفة(وظيفة)
اطبع(قيمة_وظيفة_زجاجية(وظيفة)["قدمت"])
متغير مخزون = لوحة_مخزون_هادية([
    {"اسم": "أقلام", "مخزون": 3, "حد_أدنى": 5},
    {"اسم": "دفاتر", "مخزون": 20, "حد_أدنى": 5}])
اطبع(عدد_أصناف_منخفضة(مخزون))
زود_مخزون_صنف(مخزون, "أقلام", 10)
اطبع(عدد_أصناف_منخفضة(مخزون) + "|" + نص(قيمة_مخزون_هادي(مخزون)[0]["مخزون"]))
متغير سداد = مخطط_سداد_هادي("لابتوب", 12000, 12, 3)
اطبع(قيمة_سداد_هادي(سداد)["قسط"] + "|" + نص(متبقي_سداد_هادي(سداد)))
ادفع_قسط_هادي(سداد)
اطبع(متبقي_سداد_هادي(سداد))
متغير قراءة = متتبع_قراءة_هادي("كتاب", 300, 75)
اطبع(نسبة_قراءة_متتبع(قراءة))
زود_صفحات_قراءة(قراءة, 1000)
اطبع(قيمة_قراءة_هادية(قراءة)["باقي"] + "|" + نص(نسبة_قراءة_متتبع(قراءة)))
متغير لياقة = لوحة_أسبوع_لياقة(30, [30, 20, 45, 0, 30, 60, 10])
اطبع(مجموع_لياقة_أسبوع(لياقة) + "|" + نص(أيام_هدف_لياقة(لياقة)))
عين_يوم_لياقة(لياقة, 3, 30)
اطبع(أيام_هدف_لياقة(لياقة))
متغير طقس = بطاقة_طقس_مفصلة("القاهرة", 36, 75, 10)
اطبع(وصف_طقس_بطاقة(طقس))
حدث_طقس_مفصل(طقس, 20, 40, 40)
اطبع(قيمة_طقس_مفصل(طقس)["وصف"])
متغير تسوق = قائمة_تسوق_زجاجية([
    {"اسم": "لبن", "كمية": 2, "سعر": 30},
    {"اسم": "خبز", "كمية": 1, "سعر": 15, "تم": صح}])
اطبع(إجمالي_تسوق_قائمة(تسوق) + "|" + نص(عدد_تم_تسوق(تسوق)))
بدل_تم_تسوق(تسوق, "لبن")
اطبع(عدد_تم_تسوق(تسوق))
متغير ميزانية = لوحة_ميزانية_شهرية([
    {"اسم": "أكل", "ميزانية": 3000, "مصروف": 2500},
    {"اسم": "مواصلات", "ميزانية": 800, "مصروف": 900}])
اطبع(متبقي_ميزانية_لوحة(ميزانية) + "|" + نص(عدد_متجاوز_ميزانية(ميزانية)))
عين_مصروف_ميزانية(ميزانية, "مواصلات", 700)
اطبع(عدد_متجاوز_ميزانية(ميزانية))
متغير اشتراك = بطاقة_اشتراك_خدمة("موسيقى", 100, 30, 12)
اطبع(أيام_اشتراك_بطاقة(اشتراك) + "|" + نص(قيمة_اشتراك_خدمة(اشتراك)["سنوي"]))
جدد_اشتراك_خدمة(اشتراك)
اطبع(أيام_اشتراك_بطاقة(اشتراك))
""")
    assert "\n7500\n" in out and "\nصح\n" in out, out
    assert "\n10000\n" in out and "\n1\n" in out, out
    assert "0|13" in out and "1000|9000" in out, out
    assert "\n8000\n" in out and "\n25\n" in out, out
    assert "0|100" in out and "195|4" in out, out
    assert "\n5\n" in out and "حار، رطب" in out, out
    assert "معتدل، رياح قوية" in out and "75|1" in out, out
    assert "\n2\n" in out and "400|1" in out, out
    assert "\n0\n" in out and "18|1200" in out, out
    assert "\n30\n" in out, out
check("بطاقات ولوحات: عقار ووظيفة ومخزون وسداد وقراءة ولياقة",
      _cards)


def _errors():
    expect_error('رسم_أعمدة_متجاورة([["أ", [1, 2]]])',
                 "رسم_أعمدة_متجاورة")
    expect_error('رسم_أعمدة_متجاورة([["أ", [1]], ["ب", [2]]])',
                 "2..4")
    expect_error('رسم_أعمدة_متجاورة([["أ", [1, 2, 3]], ["ب", [1, 2]]])',
                 "نفس عدد")
    expect_error('رسم_دوائر_متداخلة("أ", 10, "ب", 5, 9)', "التقاطع")
    expect_error('رسم_ساعة_يومية([1, 2, 3])', "رسم_ساعة_يومية")
    expect_error('رسم_منحنى_تعلم([10, 200, 30])', "0..100")
    expect_error('منتقي_مستوى_لغة("أ", "Z9")', "مش معروف")
    expect_error('منتقي_وحدة_قياس("أ", "كيلو")', "مش معروف")
    expect_error('حقل_رمز_بريدي("أ", "123")', "مش صالحة")
    expect_error('حقل_رقم_فاتورة("أ", "x")', "مش صالحة")
    expect_error('منتقي_حجم_صورة("أ", "ضخم")', "مش معروف")
    expect_error('منتقي_نمط_تنبيه("أ", "صامت")', "مش معروف")
    expect_error('بطاقة_عقار_زجاجية("أ", -5, 100)', "سالباً")
    expect_error('بطاقة_عقار_زجاجية("أ", 100, 0)', "موجبة")
    expect_error('بطاقة_وظيفة_زجاجية("أ", "ب", 9000, 100)',
                 "مش صالح")
    expect_error('لوحة_مخزون_هادية([{"اسم": "أ", "مخزون": -1}])',
                 "سالباً")
    expect_error('مخطط_سداد_هادي("أ", 0, 12)', "موجباً")
    expect_error('متتبع_قراءة_هادي("أ", 100, 200)', "مش صالحة")
    expect_error('لوحة_أسبوع_لياقة(0)', "موجباً")
    expect_error('بطاقة_طقس_مفصلة("أ", 30, 150, 5)', "0..100")
    expect_error('قائمة_تسوق_زجاجية([{"اسم": "أ", "كمية": 0}])',
                 "موجبة")
    expect_error('لوحة_ميزانية_شهرية([{"اسم": "أ", "ميزانية": -1}])',
                 "سالباً")
    expect_error('بطاقة_اشتراك_خدمة("أ", 100, 30, 40)', "مش صالحة")
    expect_error('قيمة_أعمدة_متجاورة("مش مكون")',
                 "رسم_أعمدة_متجاورة")
check("أخطاء عربية: رسوم ومنتقيات وحقول وبطاقات ولوحات", _errors)


def _semantic():
    expect_error('رسم_أعمدة_متجاورة([["أ", [0, 0]], ["ب", [0, 0]]])',
                 "موجباً")
    expect_error('رسم_دوائر_متداخلة("أ", 10, "ب", 5, 9)', "التقاطع")
    expect_error('حقل_رمز_بريدي("أ", "123")', "مش صالح")
    expect_error('منتقي_مستوى_لغة("أ", "Z9")', "مش معروف")
    expect_error('بطاقة_طقس_مفصلة("أ", 30, 150, 5)', "0..100")
    expect_error('قائمة_تسوق_زجاجية(["أ", "أ"])', "مكرر")
check("فحص دلالي للحرفيات قبل التشغيل", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "فحص" {
    صفحة "رئيسية" {
        متغير أعمدة = رسم_أعمدة_متجاورة([["أ", [1, 2]], ["ب", [3, 4]]])
        متغير دوائر = رسم_دوائر_متداخلة("أ", 10, "ب", 8, 3)
        متغير ساعات = رسم_ساعة_يومية([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1])
        متغير تعلم = رسم_منحنى_تعلم([10, 20, 30])
        متغير مستوى = منتقي_مستوى_لغة("لغة")
        متغير وحدة = منتقي_وحدة_قياس("مسافة")
        متغير بريدي = حقل_رمز_بريدي("رمز")
        متغير فاتورة = حقل_رقم_فاتورة("فاتورة")
        متغير حجم = منتقي_حجم_صورة("صورة")
        متغير تنبيه = منتقي_نمط_تنبيه("تنبيه")
        متغير عقار = بطاقة_عقار_زجاجية("شقة", 900000, 120)
        متغير وظيفة = بطاقة_وظيفة_زجاجية("مطور", "شركة", 8000, 12000)
        متغير مخزون = لوحة_مخزون_هادية(["أقلام"])
        متغير سداد = مخطط_سداد_هادي("لابتوب", 12000, 12)
        متغير قراءة = متتبع_قراءة_هادي("كتاب", 300)
        متغير لياقة = لوحة_أسبوع_لياقة(30)
        متغير طقس = بطاقة_طقس_مفصلة("القاهرة", 30, 50, 10)
        متغير تسوق = قائمة_تسوق_زجاجية(["لبن"])
        متغير ميزانية = لوحة_ميزانية_شهرية(["أكل"])
        متغير اشتراك = بطاقة_اشتراك_خدمة("موسيقى", 100)
        اطبع(قيمة_أعمدة_متجاورة(أعمدة))
        اطبع(نظف_رمز_بريدي("١١٥١١"))
        اطبع(طول(مكونات_أندرويد_أب()))
    }
}
""")
    for needle in ("SahlWaveAB.groupedBarChart(",
                   "SahlWaveAB.vennChart(",
                   "SahlWaveAB.hourlyChart(",
                   "SahlWaveAB.learningCurve(",
                   "SahlWaveAB.languageLevelPicker(",
                   "SahlWaveAB.unitPicker(",
                   "SahlWaveAB.postalCodeInput(",
                   "SahlWaveAB.invoiceNumberInput(",
                   "SahlWaveAB.imageSizePicker(",
                   "SahlWaveAB.alertStylePicker(",
                   "SahlWaveAB.glassPropertyCard(",
                   "SahlWaveAB.glassJobCard(",
                   "SahlWaveAB.inventoryBoard(",
                   "SahlWaveAB.installmentPlan(",
                   "SahlWaveAB.readingTracker(",
                   "SahlWaveAB.fitnessWeekBoard(",
                   "SahlWaveAB.detailedWeatherCard(",
                   "SahlWaveAB.glassShoppingList(",
                   "SahlWaveAB.monthlyBudgetBoard(",
                   "SahlWaveAB.serviceSubscriptionCard(",
                   "SahlWaveAB.groupedBarsValue(",
                   "SahlWaveAB.normalizePostal(",
                   "import com.sahl.runtime.SahlWaveAB;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة AB", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة_أب() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(مجاميع_مجموعات([["أ", [10, 20]], ["ب", [5, 5]]])))
    ضيف(أجزاء, نص(ملخص_دائرتين(40, 30, 12)["اتحاد"]))
    ضيف(أجزاء, نص(ساعة_قمة_من_قيم([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,9,0,0])))
    ضيف(أجزاء, نص(تحسن_تعلم([40, 80])))
    ضيف(أجزاء, نص(نقاط_مستوى_لغة("b2")))
    ضيف(أجزاء, نص(حول_وحدة_قياس(1, "ميل", "كيلومتر")))
    ضيف(أجزاء, نظف_رمز_بريدي("١١٥١١"))
    ضيف(أجزاء, نظف_رقم_فاتورة("inv 2026 7"))
    ضيف(أجزاء, نص(أبعاد_حجم_صورة("كبير")["عرض"]))
    ضيف(أجزاء, نص(نمط_اهتزاز_تنبيه("هادي")))
    ضيف(أجزاء, نص(سعر_متر_عقار(900000, 120)))
    ضيف(أجزاء, نص(قسط_شهري(12000, 12)))
    ضيف(أجزاء, نص(نسبة_قراءة(75, 300)))
    ضيف(أجزاء, وصف_طقس_مفصل(36, 75, 10))
    ضيف(أجزاء, نص(إجمالي_تسوق([{"كمية": 2, "سعر": 30}])))
    ضيف(أجزاء, نص(متبقي_ميزانية(1000, 1250)))
    ضيف(أجزاء, نص(أيام_اشتراك_متبقية(30, 12)))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_أب())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("[30، 10]§58§21§100§65§1.61§11511§INV-2026-007§"
            "1920§[0، 40]§7500§1000§25§حار، رطب§60§-250§18§20")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_أب()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_أب",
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
        print("  ✓ تطابق Java فعلي: دوال AB النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
