"""موجة AB — أندرويد وتصميم: أعمدة متجاورة ودوائر متداخلة
وساعة يومية ومنحنى تعلم، منتقيات مستوى لغة ووحدة قياس
وحجم صورة ونمط تنبيه، حقلا رمز بريدي ورقم فاتورة، وبطاقات
ولوحات زجاجية (عقار/وظيفة/مخزون/سداد/قراءة/لياقة/طقس
مفصل/تسوق/ميزانية/اشتراك). نفس الدلالات في
runtime/com/sahl/runtime/SahlWaveAB.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
العقار والوظيفة والمخزون والسداد والطقس والتسوق
والميزانية والاشتراك حالة وردود من بيانات معطاة، مش
خدمة عقارات ولا توظيف ولا مخزون ولا دفع ولا أرصاد ولا
متجر ولا بنك حقيقية؛ نمط التنبيه قيمة معلنة بنمط اهتزاز
محسوب، مش تغيير إعدادات إشعارات النظام؛ حجم الصورة
أبعاد معلنة، مش تصغير فعلي لملف صورة؛ الزجاج تدرج شفاف
بلمعة وحدود، والضبابية الخلفية الحقيقية في زجاج_سائل
(موجة 13) على API 31+.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_AB_ARITY", "WAVE_AB_CONTAINER", "check_wave_ab",
           "make_wave_ab_builtins", "grouped_totals", "venn_summary",
           "peak_hour", "learning_gain", "language_level_score",
           "convert_unit", "normalize_postal", "is_valid_postal",
           "normalize_invoice", "is_valid_invoice", "image_size_dims",
           "alert_pattern", "price_per_meter", "monthly_installment",
           "reading_percent", "fitness_total", "weather_category",
           "shopping_total", "budget_remaining", "subscription_days",
           "validate_grouped", "validate_hourly", "validate_learning",
           "validate_inventory", "validate_shopping",
           "validate_budget", "ANDROID_AB_COMPONENTS",
           "LANGUAGE_LEVELS", "LENGTH_UNITS", "IMAGE_SIZES",
           "ALERT_STYLES"]

LANGUAGE_LEVELS = [("A1", "مبتدئ", 10), ("A2", "أساسي", 25),
                   ("B1", "متوسط", 45), ("B2", "فوق متوسط", 65),
                   ("C1", "متقدم", 85), ("C2", "إتقان", 100)]
# وحدات طول: الاسم -> عامل التحويل للمتر
LENGTH_UNITS = [("مليمتر", 0.001), ("سنتيمتر", 0.01), ("متر", 1.0),
                ("كيلومتر", 1000.0), ("بوصة", 0.0254),
                ("قدم", 0.3048), ("ميل", 1609.344)]
IMAGE_SIZES = [("صغير", 640, 480), ("متوسط", 1280, 960),
               ("كبير", 1920, 1440), ("أصلي", 0, 0)]
ALERT_STYLES = [("هادي", [0, 40]), ("عادي", [0, 80, 60, 80]),
                ("قوي", [0, 160, 80, 160, 80, 220])]
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
                               "01234567890123456789")


def _text(v):
    if v is None:
        return ""
    if v is True:
        return "صح"
    if v is False:
        return "غلط"
    if isinstance(v, float) and v == int(v) and abs(v) < 1e15:
        return str(int(v))
    return str(v)


def _num(v):
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip().translate(_ARABIC_DIGITS))
    except (ValueError, TypeError):
        return 0.0


def _norm(v):
    return int(v) if float(v) == int(v) and abs(v) < 9e15 else float(v)


def _round1(v):
    return _norm(math.floor(v * 10 + 0.5) / 10)


def _round2(v):
    return _norm(math.floor(v * 100 + 0.5) / 100)


def _clamp(value, lo, hi):
    lo, hi = _num(lo), _num(hi)
    if lo > hi:
        lo, hi = hi, lo
    return _norm(max(lo, min(hi, _num(value))))


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def grouped_totals(groups):
    """مجاميع مجموعات الأعمدة المتجاورة بالترتيب."""
    out = []
    if isinstance(groups, (list, tuple)):
        for item in groups:
            if isinstance(item, dict):
                vals = item.get("قيم", item.get("values", []))
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                vals = item[1]
            else:
                vals = []
            out.append(_norm(sum(_num(v) for v in vals))
                       if isinstance(vals, (list, tuple)) else 0)
    return out


def venn_summary(a, b, overlap):
    """ملخص دائرتين: أ/ب/تقاطع/اتحاد/أ فقط/ب فقط (مقصوص)."""
    a, b = max(0.0, _num(a)), max(0.0, _num(b))
    ov = max(0.0, min(min(a, b), _num(overlap)))
    return {"أ": _norm(a), "ب": _norm(b), "تقاطع": _norm(ov),
            "اتحاد": _norm(a + b - ov), "أ_فقط": _norm(a - ov),
            "ب_فقط": _norm(b - ov)}


def peak_hour(values):
    """ساعة القمة (0..23) لأعلى قيمة؛ الغلط = -1."""
    if not isinstance(values, (list, tuple)) or len(values) != 24:
        return -1
    vals = [_num(v) for v in values]
    return vals.index(max(vals))


def learning_gain(values):
    """نسبة التحسن من أول قيمة لآخرها؛ أول صفر = 0."""
    if not isinstance(values, (list, tuple)) or len(values) < 2:
        return 0
    first, last = _num(values[0]), _num(values[-1])
    if first == 0:
        return 0
    return _round1((last - first) / abs(first) * 100)


def language_level_score(level):
    wanted = _text(level).strip().upper()
    for code, _name, score in LANGUAGE_LEVELS:
        if code == wanted:
            return score
    return -1


def _unit_factor(unit):
    wanted = _text(unit).strip()
    for name, factor in LENGTH_UNITS:
        if name == wanted:
            return factor
    return None


def convert_unit(value, from_unit, to_unit):
    """تحويل طول بين الوحدات؛ وحدة غلط = -1."""
    src, dst = _unit_factor(from_unit), _unit_factor(to_unit)
    if src is None or dst is None:
        return -1
    return _round2(_num(value) * src / dst)


def normalize_postal(value):
    """رمز بريدي مصري 5 أرقام؛ بينضف الأرقام العربية والمسافات."""
    text = _text(value).strip().translate(_ARABIC_DIGITS)
    text = re.sub(r"[\s-]", "", text)
    return text if re.fullmatch(r"\d{5}", text) else ""


def is_valid_postal(value):
    return normalize_postal(value) != ""


def normalize_invoice(value):
    """رقم فاتورة INV-YYYY-NNN؛ بينضف لحروف كبيرة وشرطات."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s_]+", "-", text)
    m = re.fullmatch(r"INV-(\d{4})-(\d{1,6})", text)
    if not m:
        return ""
    return f"INV-{m.group(1)}-{int(m.group(2)):03d}"


def is_valid_invoice(value):
    return normalize_invoice(value) != ""


def image_size_dims(size):
    wanted = _text(size).strip()
    for name, width, height in IMAGE_SIZES:
        if name == wanted:
            return {"اسم": name, "عرض": width, "ارتفاع": height}
    return {"اسم": "", "عرض": 0, "ارتفاع": 0}


def alert_pattern(style):
    wanted = _text(style).strip()
    for name, pattern in ALERT_STYLES:
        if name == wanted:
            return list(pattern)
    return []


def price_per_meter(price, area):
    if _num(area) <= 0:
        return 0
    return _round2(_num(price) / _num(area))


def monthly_installment(total, months):
    if int(_num(months)) <= 0:
        return 0
    return _round2(_num(total) / int(_num(months)))


def reading_percent(read, total):
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(read)))
                   / _num(total) * 100)


def fitness_total(values):
    if not isinstance(values, (list, tuple)):
        return 0
    return _norm(sum(max(0.0, _num(v)) for v in values))


def weather_category(temp, humidity, wind):
    """وصف طقس من قيم معطاة: حار/دافئ/معتدل/بارد + رطوبة/رياح."""
    t, h, w = _num(temp), _num(humidity), _num(wind)
    base = "حار" if t >= 35 else "دافئ" if t >= 27 else \
        "معتدل" if t >= 18 else "بارد"
    notes = []
    if h >= 70:
        notes.append("رطب")
    if w >= 30:
        notes.append("رياح قوية")
    return base + ("، " + " و".join(notes) if notes else "")


def shopping_total(items):
    """إجمالي قائمة تسوق: مجموع كمية × سعر."""
    total = 0.0
    if isinstance(items, (list, tuple)):
        for item in items:
            if isinstance(item, dict):
                total += _num(item.get("كمية", item.get("qty", 1))) \
                    * _num(item.get("سعر", item.get("price", 0)))
    return _round2(total)


def budget_remaining(budget, spent):
    return _round2(_num(budget) - _num(spent))


def subscription_days(total, used):
    return max(0, int(_num(total)) - int(_num(used)))


# ---------------- تحقق مدخلات المكونات ----------------
def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def validate_grouped(value, line=None):
    out, titles, width = [], set(), None
    for item in _items(value, 2, 8, "رسم_أعمدة_متجاورة", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            vals = item.get("قيم", item.get("values", []))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            title, vals = _text(item[0]), item[1]
        else:
            raise SahlError(
                "عنصر رسم_أعمدة_متجاورة لازم {عنوان، قيم}", line)
        if not title or title in titles:
            raise SahlError(
                "مجموعة أعمدة من غير عنوان أو عنوانها مكرر", line)
        if not isinstance(vals, (list, tuple)) \
                or not 2 <= len(vals) <= 4:
            raise SahlError(
                "كل مجموعة أعمدة لازم 2..4 قيم", line)
        if width is None:
            width = len(vals)
        elif len(vals) != width:
            raise SahlError(
                "كل مجموعات الأعمدة لازم نفس عدد القيم", line)
        numbers = [_norm(_num(v)) for v in vals]
        if any(n < 0 for n in numbers):
            raise SahlError("قيم الأعمدة ماينفعش تكون سالبة", line)
        titles.add(title)
        out.append({"عنوان": title, "قيم": numbers,
                    "مجموع": _norm(sum(numbers)),
                    "أعلى": max(numbers)})
    if sum(g["مجموع"] for g in out) <= 0:
        raise SahlError(
            "رسم_أعمدة_متجاورة مجموع قيمه لازم يكون موجباً", line)
    return out


def validate_hourly(value, line=None):
    vals = [_norm(_num(v)) for v in
            _items(value, 24, 24, "رسم_ساعة_يومية", line)]
    if any(v < 0 for v in vals):
        raise SahlError("قيم الساعة اليومية ماينفعش تكون سالبة", line)
    return [{"ساعة": i, "قيمة": v} for i, v in enumerate(vals)]


def validate_learning(value, line=None):
    vals = [_norm(_num(v)) for v in
            _items(value, 3, 30, "رسم_منحنى_تعلم", line)]
    if any(v < 0 or v > 100 for v in vals):
        raise SahlError("قيم منحنى التعلم لازم 0..100", line)
    return {"قيم": vals, "أول": vals[0], "آخر": vals[-1],
            "تحسن_نسبة": learning_gain(vals),
            "متوسط": _round1(sum(vals) / len(vals)),
            "أعلى": max(vals)}


def _named_items(value, lo, hi, label, line, fields):
    out, names = [], set()
    for item in _items(value, lo, hi, label, line):
        if isinstance(item, dict):
            name = _text(item.get("اسم", item.get(
                "name", item.get("عنوان", item.get("title", "")))))
            raw = item
        else:
            name, raw = _text(item), {}
        if not name or name in names:
            raise SahlError(
                f"عنصر {label} من غير اسم أو اسمه مكرر", line)
        names.add(name)
        entry = {"اسم": name}
        for ar, en, default in fields:
            entry[ar] = raw.get(ar, raw.get(en, default))
        out.append(entry)
    return out


def validate_inventory(value, line=None):
    out = []
    for item in _named_items(value, 1, 30, "لوحة_مخزون_هادية", line,
                             [("مخزون", "stock", 0),
                              ("حد_أدنى", "min", 0)]):
        stock, minimum = int(_num(item["مخزون"])), \
            int(_num(item["حد_أدنى"]))
        if stock < 0 or minimum < 0:
            raise SahlError(
                "مخزون أو حد أدنى ماينفعش يكون سالباً", line)
        out.append({"اسم": item["اسم"], "مخزون": stock,
                    "حد_أدنى": minimum, "منخفض": stock <= minimum})
    return out


def validate_shopping(value, line=None):
    out = []
    for item in _named_items(value, 1, 40, "قائمة_تسوق_زجاجية", line,
                             [("كمية", "qty", 1), ("سعر", "price", 0),
                              ("تم", "done", False)]):
        qty, price = _num(item["كمية"]), _num(item["سعر"])
        if qty <= 0:
            raise SahlError("كمية التسوق لازم تكون موجبة", line)
        if price < 0:
            raise SahlError("سعر التسوق ماينفعش يكون سالباً", line)
        out.append({"اسم": item["اسم"], "كمية": _norm(qty),
                    "سعر": _norm(price), "تم": bool(item["تم"]),
                    "إجمالي": _round2(qty * price)})
    return out


def validate_budget(value, line=None):
    out = []
    for item in _named_items(value, 1, 20, "لوحة_ميزانية_شهرية", line,
                             [("ميزانية", "budget", 0),
                              ("مصروف", "spent", 0)]):
        budget, spent = _num(item["ميزانية"]), _num(item["مصروف"])
        if budget < 0 or spent < 0:
            raise SahlError(
                "ميزانية أو مصروف ماينفعش يكون سالباً", line)
        out.append({"اسم": item["اسم"], "ميزانية": _norm(budget),
                    "مصروف": _norm(spent),
                    "متبقي": budget_remaining(budget, spent),
                    "متجاوز": spent > budget})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_أعمدة_متجاورة", "grouped_bars_value", "groupedBarsValue", 1, 1),
    ("حدث_أعمدة_متجاورة", "update_grouped_bars", "updateGroupedBars", 2, 2),
    ("أعلى_مجموعة_أعمدة", "grouped_bars_top", "groupedBarsTop", 1, 1),
    ("قيمة_دوائر_متداخلة", "venn_value", "vennValue", 1, 1),
    ("حدث_دوائر_متداخلة", "update_venn", "updateVenn", 4, 4),
    ("قيمة_ساعة_يومية", "hourly_value", "hourlyValue", 1, 1),
    ("حدث_ساعة_يومية", "update_hourly", "updateHourly", 2, 2),
    ("ساعة_قمة_يومية", "hourly_peak", "hourlyPeak", 1, 1),
    ("قيمة_منحنى_تعلم", "learning_value", "learningValue", 1, 1),
    ("حدث_منحنى_تعلم", "update_learning", "updateLearning", 2, 2),
    ("تحسن_منحنى_تعلم", "learning_gain_of", "learningGainOf", 1, 1),
    ("قيمة_مستوى_لغة", "language_level_value", "languageLevelValue", 1, 1),
    ("عين_مستوى_لغة", "set_language_level", "setLanguageLevel", 2, 2),
    ("نقاط_مستوى_منتقي", "language_level_points", "languageLevelPoints", 1, 1),
    ("قيمة_وحدة_قياس", "unit_picker_value", "unitPickerValue", 1, 1),
    ("عين_وحدة_قياس", "set_unit_picker", "setUnitPicker", 2, 2),
    ("حول_من_وحدة_منتقي", "convert_from_unit_picker",
     "convertFromUnitPicker", 3, 3),
    ("قيمة_رمز_بريدي", "postal_value", "postalValue", 1, 1),
    ("عين_رمز_بريدي", "set_postal", "setPostal", 2, 2),
    ("هل_رمز_بريدي_صحيح", "postal_valid", "postalValid", 1, 1),
    ("قيمة_رقم_فاتورة", "invoice_value", "invoiceValue", 1, 1),
    ("عين_رقم_فاتورة", "set_invoice", "setInvoice", 2, 2),
    ("هل_رقم_فاتورة_صحيح", "invoice_valid", "invoiceValid", 1, 1),
    ("قيمة_حجم_صورة", "image_size_value", "imageSizeValue", 1, 1),
    ("عين_حجم_صورة", "set_image_size", "setImageSize", 2, 2),
    ("أبعاد_حجم_منتقي", "image_size_dims_of", "imageSizeDimsOf", 1, 1),
    ("قيمة_نمط_تنبيه", "alert_style_value", "alertStyleValue", 1, 1),
    ("عين_نمط_تنبيه", "set_alert_style", "setAlertStyle", 2, 2),
    ("نمط_اهتزاز_منتقي", "alert_pattern_of", "alertPatternOf", 1, 1),
    ("قيمة_عقار_زجاجي", "glass_property_value", "glassPropertyValue", 1, 1),
    ("بدل_مفضلة_عقار", "toggle_property_favorite",
     "togglePropertyFavorite", 1, 1),
    ("سعر_متر_عقار_بطاقة", "property_price_per_meter",
     "propertyPricePerMeter", 1, 1),
    ("قيمة_وظيفة_زجاجية", "glass_job_value", "glassJobValue", 1, 1),
    ("بدل_تقديم_وظيفة", "toggle_job_applied", "toggleJobApplied", 1, 1),
    ("متوسط_راتب_وظيفة", "job_salary_mid", "jobSalaryMid", 1, 1),
    ("قيمة_مخزون_هادي", "inventory_value", "inventoryValue", 1, 1),
    ("زود_مخزون_صنف", "restock_item", "restockItem", 3, 3),
    ("عدد_أصناف_منخفضة", "inventory_low_count", "inventoryLowCount", 1, 1),
    ("قيمة_سداد_هادي", "installment_value", "installmentValue", 1, 1),
    ("ادفع_قسط_هادي", "pay_installment", "payInstallment", 1, 1),
    ("متبقي_سداد_هادي", "installment_remaining",
     "installmentRemaining", 1, 1),
    ("قيمة_قراءة_هادية", "reading_value", "readingValue", 1, 1),
    ("زود_صفحات_قراءة", "add_reading_pages", "addReadingPages", 2, 2),
    ("نسبة_قراءة_متتبع", "reading_percent_of", "readingPercentOf", 1, 1),
    ("قيمة_لياقة_أسبوع", "fitness_week_value", "fitnessWeekValue", 1, 1),
    ("عين_يوم_لياقة", "set_fitness_day", "setFitnessDay", 3, 3),
    ("مجموع_لياقة_أسبوع", "fitness_week_total", "fitnessWeekTotal", 1, 1),
    ("أيام_هدف_لياقة", "fitness_goal_days", "fitnessGoalDays", 1, 1),
    ("قيمة_طقس_مفصل", "detailed_weather_value",
     "detailedWeatherValue", 1, 1),
    ("حدث_طقس_مفصل", "update_detailed_weather",
     "updateDetailedWeather", 4, 4),
    ("وصف_طقس_بطاقة", "detailed_weather_desc",
     "detailedWeatherDesc", 1, 1),
    ("قيمة_تسوق_زجاجية", "glass_shopping_value",
     "glassShoppingValue", 1, 1),
    ("بدل_تم_تسوق", "toggle_shopping_done", "toggleShoppingDone", 2, 2),
    ("إجمالي_تسوق_قائمة", "glass_shopping_total",
     "glassShoppingTotal", 1, 1),
    ("عدد_تم_تسوق", "glass_shopping_done_count",
     "glassShoppingDoneCount", 1, 1),
    ("قيمة_ميزانية_شهرية", "monthly_budget_value",
     "monthlyBudgetValue", 1, 1),
    ("عين_مصروف_ميزانية", "set_budget_spent", "setBudgetSpent", 3, 3),
    ("متبقي_ميزانية_لوحة", "monthly_budget_remaining",
     "monthlyBudgetRemaining", 1, 1),
    ("عدد_متجاوز_ميزانية", "monthly_budget_over_count",
     "monthlyBudgetOverCount", 1, 1),
    ("قيمة_اشتراك_خدمة", "service_subscription_value",
     "serviceSubscriptionValue", 1, 1),
    ("جدد_اشتراك_خدمة", "renew_service_subscription",
     "renewServiceSubscription", 1, 1),
    ("أيام_اشتراك_بطاقة", "service_subscription_days",
     "serviceSubscriptionDays", 1, 1),
    ("مجاميع_مجموعات", "grouped_totals", "groupedTotals", 1, 1),
    ("ملخص_دائرتين", "venn_summary", "vennSummary", 3, 3),
    ("ساعة_قمة_من_قيم", "peak_hour", "peakHour", 1, 1),
    ("تحسن_تعلم", "learning_gain", "learningGain", 1, 1),
    ("نقاط_مستوى_لغة", "language_level_score",
     "languageLevelScore", 1, 1),
    ("حول_وحدة_قياس", "convert_unit", "convertUnit", 3, 3),
    ("نظف_رمز_بريدي", "normalize_postal", "normalizePostal", 1, 1),
    ("هل_رمز_بريدي", "is_valid_postal", "isValidPostal", 1, 1),
    ("نظف_رقم_فاتورة", "normalize_invoice", "normalizeInvoice", 1, 1),
    ("هل_رقم_فاتورة", "is_valid_invoice", "isValidInvoice", 1, 1),
    ("أبعاد_حجم_صورة", "image_size_dims", "imageSizeDims", 1, 1),
    ("نمط_اهتزاز_تنبيه", "alert_pattern", "alertPattern", 1, 1),
    ("سعر_متر_عقار", "price_per_meter", "pricePerMeter", 2, 2),
    ("قسط_شهري", "monthly_installment", "monthlyInstallment", 2, 2),
    ("نسبة_قراءة", "reading_percent", "readingPercent", 2, 2),
    ("مجموع_لياقة", "fitness_total", "fitnessTotal", 1, 1),
    ("وصف_طقس_مفصل", "weather_category", "weatherCategory", 3, 3),
    ("إجمالي_تسوق", "shopping_total", "shoppingTotal", 1, 1),
    ("متبقي_ميزانية", "budget_remaining", "budgetRemaining", 2, 2),
    ("أيام_اشتراك_متبقية", "subscription_days", "subscriptionDays", 2, 2),
    ("مكونات_أندرويد_أب", "android_ab_components",
     "androidAbComponents", 0, 0),
]
WAVE_AB_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_AB_ARITY[_ar] = (_lo, _hi, f"SahlWaveAB.{_java}")
    WAVE_AB_ARITY[_en] = (_lo, _hi, f"SahlWaveAB.{_java}")

_CONTAINER_SPECS = [
    ("رسم_أعمدة_متجاورة", "grouped_bar_chart", "groupedBarChart"),
    ("رسم_دوائر_متداخلة", "venn_chart", "vennChart"),
    ("رسم_ساعة_يومية", "hourly_chart", "hourlyChart"),
    ("رسم_منحنى_تعلم", "learning_curve", "learningCurve"),
    ("منتقي_مستوى_لغة", "language_level_picker",
     "languageLevelPicker"),
    ("منتقي_وحدة_قياس", "unit_picker", "unitPicker"),
    ("حقل_رمز_بريدي", "postal_code_input", "postalCodeInput"),
    ("حقل_رقم_فاتورة", "invoice_number_input", "invoiceNumberInput"),
    ("منتقي_حجم_صورة", "image_size_picker", "imageSizePicker"),
    ("منتقي_نمط_تنبيه", "alert_style_picker", "alertStylePicker"),
    ("بطاقة_عقار_زجاجية", "glass_property_card", "glassPropertyCard"),
    ("بطاقة_وظيفة_زجاجية", "glass_job_card", "glassJobCard"),
    ("لوحة_مخزون_هادية", "inventory_board", "inventoryBoard"),
    ("مخطط_سداد_هادي", "installment_plan", "installmentPlan"),
    ("متتبع_قراءة_هادي", "reading_tracker", "readingTracker"),
    ("لوحة_أسبوع_لياقة", "fitness_week_board", "fitnessWeekBoard"),
    ("بطاقة_طقس_مفصلة", "detailed_weather_card",
     "detailedWeatherCard"),
    ("قائمة_تسوق_زجاجية", "glass_shopping_list", "glassShoppingList"),
    ("لوحة_ميزانية_شهرية", "monthly_budget_board",
     "monthlyBudgetBoard"),
    ("بطاقة_اشتراك_خدمة", "service_subscription_card",
     "serviceSubscriptionCard"),
]
WAVE_AB_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_AB_CONTAINER[_ar] = f"SahlWaveAB.{_java}"
    WAVE_AB_CONTAINER[_en] = f"SahlWaveAB.{_java}"
ANDROID_AB_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


class _Missing:
    pass


_MISSING = _Missing()


def _literal(node):
    kind = node[0]
    if kind in ("num", "str", "bool"):
        return node[1]
    if kind == "null":
        return None
    if kind == "list":
        vals = [_literal(i) for i in node[1]]
        return _MISSING if any(v is _MISSING for v in vals) else vals
    if kind == "dict":
        out = {}
        for k, v in node[1]:
            key, val = _literal(k), _literal(v)
            if key is _MISSING or val is _MISSING:
                return _MISSING
            out[key] = val
        return out
    if kind == "unary" and node[1] == "-":
        val = _literal(node[2])
        return -val if isinstance(val, (int, float)) else _MISSING
    return _MISSING


def check_wave_ab(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات AB."""
    list_checks = {
        "رسم_أعمدة_متجاورة": validate_grouped,
        "grouped_bar_chart": validate_grouped,
        "رسم_ساعة_يومية": validate_hourly,
        "hourly_chart": validate_hourly,
        "رسم_منحنى_تعلم": validate_learning,
        "learning_curve": validate_learning,
        "لوحة_مخزون_هادية": validate_inventory,
        "inventory_board": validate_inventory,
        "قائمة_تسوق_زجاجية": validate_shopping,
        "glass_shopping_list": validate_shopping,
        "لوحة_ميزانية_شهرية": validate_budget,
        "monthly_budget_board": validate_budget,
    }
    option_checks = {
        "منتقي_مستوى_لغة": lambda v: language_level_score(v) >= 0,
        "language_level_picker":
            lambda v: language_level_score(v) >= 0,
        "منتقي_وحدة_قياس": lambda v: _unit_factor(v) is not None,
        "unit_picker": lambda v: _unit_factor(v) is not None,
        "منتقي_حجم_صورة": lambda v: image_size_dims(v)["اسم"] != "",
        "image_size_picker": lambda v: image_size_dims(v)["اسم"] != "",
        "منتقي_نمط_تنبيه": lambda v: bool(alert_pattern(v)),
        "alert_style_picker": lambda v: bool(alert_pattern(v)),
    }
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                check = list_checks.get(name)
                if check and args:
                    lit = _literal(args[0])
                    if lit is not _MISSING and lit is not None:
                        try:
                            check(lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                opt = option_checks.get(name)
                if opt and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit and not opt(lit):
                        errors.append(SahlError(
                            f"{name} اختيار مش معروف «{lit}»", node[3]))
                if name in ("حقل_رمز_بريدي", "postal_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_postal(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_بريدي رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_رقم_فاتورة", "invoice_number_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_invoice(lit):
                        errors.append(SahlError(
                            f"حقل_رقم_فاتورة رقم مش صالح «{lit}»",
                            node[3]))
                if name in ("رسم_دوائر_متداخلة", "venn_chart") \
                        and len(args) > 4:
                    a, b, ov = (_literal(args[1]), _literal(args[3]),
                                _literal(args[4]))
                    if all(isinstance(x, (int, float))
                           for x in (a, b, ov)) \
                            and (a < 0 or b < 0 or ov < 0
                                 or ov > min(a, b)):
                        errors.append(SahlError(
                            "رسم_دوائر_متداخلة التقاطع لازم بين صفر "
                            "وأصغر دائرة", node[3]))
                if name in ("بطاقة_عقار_زجاجية", "glass_property_card") \
                        and len(args) > 2:
                    price, area = _literal(args[1]), _literal(args[2])
                    if isinstance(price, (int, float)) and price < 0:
                        errors.append(SahlError(
                            "سعر العقار ماينفعش يكون سالباً", node[3]))
                    if isinstance(area, (int, float)) and area <= 0:
                        errors.append(SahlError(
                            "مساحة العقار لازم تكون موجبة", node[3]))
                if name in ("بطاقة_وظيفة_زجاجية", "glass_job_card") \
                        and len(args) > 3:
                    lo, hi = _literal(args[2]), _literal(args[3])
                    if all(isinstance(x, (int, float)) for x in (lo, hi)) \
                            and (lo < 0 or hi < lo):
                        errors.append(SahlError(
                            "نطاق راتب الوظيفة مش صالح", node[3]))
                if name in ("مخطط_سداد_هادي", "installment_plan") \
                        and len(args) > 2:
                    total, months = _literal(args[1]), _literal(args[2])
                    if isinstance(total, (int, float)) and total <= 0:
                        errors.append(SahlError(
                            "إجمالي السداد لازم يكون موجباً", node[3]))
                    if isinstance(months, (int, float)) \
                            and not 1 <= months <= 120:
                        errors.append(SahlError(
                            "شهور السداد لازم 1..120", node[3]))
                if name in ("متتبع_قراءة_هادي", "reading_tracker") \
                        and len(args) > 2:
                    total, read = _literal(args[1]), _literal(args[2])
                    if all(isinstance(x, (int, float))
                           for x in (total, read)) \
                            and (total <= 0 or read < 0 or read > total):
                        errors.append(SahlError(
                            "صفحات القراءة مش صالحة", node[3]))
                if name in ("بطاقة_طقس_مفصلة", "detailed_weather_card") \
                        and len(args) > 3:
                    hum, wind = _literal(args[2]), _literal(args[3])
                    if isinstance(hum, (int, float)) \
                            and not 0 <= hum <= 100:
                        errors.append(SahlError(
                            "رطوبة الطقس لازم 0..100", node[3]))
                    if isinstance(wind, (int, float)) and wind < 0:
                        errors.append(SahlError(
                            "رياح الطقس ماينفعش تكون سالبة", node[3]))


def make_wave_ab_builtins(out=None, call_value=None):
    """مفسر: حالة حقيقية + معاينة نصية؛ رسم وصور APK بس."""
    def arity(a, lo, hi, name, line):
        if not lo <= len(a) <= hi:
            want = str(lo) if lo == hi else f"{lo}..{hi}"
            raise SahlError(
                f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(a)}",
                line)

    def show(text):
        if out is not None:
            print(text, file=out)

    def handle(_kind, **kw):
        h = {"__uiAB": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiAB") in kinds:
            return v
        raise SahlError(
            f"«{name}» محتاجة مكون {' أو '.join(kinds)} "
            "من دالة إنشائه", line)

    def fire(h, value, line):
        cb = h.get("__cb")
        if cb is not None and call_value is not None:
            call_value(cb, [value], line)

    def split_cb(a):
        if a and not isinstance(a[-1], (str, int, float, bool, list,
                                        dict, type(None))):
            return a[:-1], a[-1]
        return a, None

    def set_value(h, key, value, line):
        if h.get(key) != value:
            h[key] = value
            fire(h, value, line)
        return value

    def index_of(titles, value, line, label):
        if isinstance(value, str) \
                and not value.strip().lstrip("-").isdigit():
            if value not in titles:
                raise SahlError(f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(titles) - 1, int(_num(value))))

    def copy_value(value):
        if isinstance(value, list):
            return [dict(x) if isinstance(x, dict) else x
                    for x in value]
        if isinstance(value, dict):
            return {k: list(v) if isinstance(v, list) else v
                    for k, v in value.items()}
        return value

    # ---------- رسوم ----------
    def chart(kind, label, validate):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 1, kind, line)
            value = validate(a[0], line)
            show(f"[{label}]")
            return handle(kind, value=value, __cb=cb)
        return make

    def chart_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return copy_value(
                as_handle(a[0], (kind,), name, line)["value"])
        return fn

    def chart_update(kind, name, validate):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            h["value"] = validate(a[1], line)
            out = copy_value(h["value"])
            fire(h, out, line)
            return out
        return fn

    def b_grouped_top(a, line):
        arity(a, 1, 1, "أعلى_مجموعة_أعمدة", line)
        h = as_handle(a[0], ("رسم_أعمدة_متجاورة",),
                      "أعلى_مجموعة_أعمدة", line)
        return dict(max(h["value"], key=lambda x: x["مجموع"]))

    def venn_value(h):
        out = {"أ_عنوان": h["a_title"], "ب_عنوان": h["b_title"]}
        out.update(venn_summary(h["a"], h["b"], h["overlap"]))
        return out

    def parse_venn(a, b, overlap, line):
        a, b, ov = _num(a), _num(b), _num(overlap)
        if a < 0 or b < 0 or ov < 0 or ov > min(a, b):
            raise SahlError(
                "رسم_دوائر_متداخلة التقاطع لازم بين صفر "
                "وأصغر دائرة", line)
        return _norm(a), _norm(b), _norm(ov)

    def b_venn(a, line):
        a, cb = split_cb(a)
        arity(a, 5, 5, "رسم_دوائر_متداخلة", line)
        va, vb, ov = parse_venn(a[1], a[3], a[4], line)
        show(f"[دوائر متداخلة: {_text(a[0])} و{_text(a[2])}]")
        return handle("رسم_دوائر_متداخلة", a_title=_text(a[0]),
                      b_title=_text(a[2]), a=va, b=vb, overlap=ov,
                      __cb=cb)

    def b_venn_update(a, line):
        arity(a, 4, 4, "حدث_دوائر_متداخلة", line)
        h = as_handle(a[0], ("رسم_دوائر_متداخلة",),
                      "حدث_دوائر_متداخلة", line)
        h["a"], h["b"], h["overlap"] = parse_venn(a[1], a[2], a[3], line)
        out = venn_value(h)
        fire(h, out, line)
        return out

    def b_hourly_peak(a, line):
        arity(a, 1, 1, "ساعة_قمة_يومية", line)
        h = as_handle(a[0], ("رسم_ساعة_يومية",),
                      "ساعة_قمة_يومية", line)
        return peak_hour([x["قيمة"] for x in h["value"]])

    def b_learning_gain(a, line):
        arity(a, 1, 1, "تحسن_منحنى_تعلم", line)
        h = as_handle(a[0], ("رسم_منحنى_تعلم",),
                      "تحسن_منحنى_تعلم", line)
        return h["value"]["تحسن_نسبة"]

    # ---------- منتقيات وحقول ----------
    def option_picker(kind, options, default, normalize, label):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 2, kind, line)
            value = normalize(a[1]) if len(a) > 1 else default
            if value is None:
                raise SahlError(
                    f"{kind} اختيار مش معروف «{_text(a[1])}»", line)
            show(f"[{label}: {_text(a[0])}]")
            return handle(kind, title=_text(a[0]), options=options,
                          value=value, __cb=cb)
        return make

    def option_set(kind, name, normalize):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            value = normalize(a[1], h) \
                if normalize.__code__.co_argcount > 1 \
                else normalize(a[1])
            if value is None:
                raise SahlError(
                    f"{name} اختيار مش معروف «{_text(a[1])}»", line)
            return set_value(h, "value", value, line)
        return fn

    def norm_level(v):
        code = _text(v).strip().upper()
        return code if language_level_score(code) >= 0 else None

    def norm_unit(v):
        name = _text(v).strip()
        return name if _unit_factor(name) is not None else None

    def norm_image(v):
        name = _text(v).strip()
        return name if image_size_dims(name)["اسم"] else None

    def norm_alert(v):
        name = _text(v).strip()
        return name if alert_pattern(name) else None

    def text_field(kind, normalize, default, label):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 2, kind, line)
            raw = a[1] if len(a) > 1 else default
            value = normalize(raw)
            if not value:
                raise SahlError(
                    f"{kind} قيمة مش صالحة «{_text(raw)}»", line)
            show(f"[{label}: {_text(a[0])}]")
            return handle(kind, title=_text(a[0]), value=value,
                          __cb=cb)
        return make

    def text_set(kind, name, normalize):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            value = normalize(a[1])
            if not value:
                raise SahlError(
                    f"{name} قيمة مش صالحة «{_text(a[1])}»", line)
            return set_value(h, "value", value, line)
        return fn

    # ---------- بطاقات ولوحات ----------
    def b_property(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 5, "بطاقة_عقار_زجاجية", line)
        price, area = _num(a[1]), _num(a[2])
        if price < 0:
            raise SahlError("سعر العقار ماينفعش يكون سالباً", line)
        if area <= 0:
            raise SahlError("مساحة العقار لازم تكون موجبة", line)
        rooms = int(_num(a[3])) if len(a) > 3 else 0
        if rooms < 0:
            raise SahlError("غرف العقار ماينفعش تكون سالبة", line)
        show(f"[بطاقة عقار زجاجية: {_text(a[0])}]")
        return handle("بطاقة_عقار_زجاجية", name=_text(a[0]),
                      price=_norm(price), area=_norm(area),
                      rooms=rooms,
                      image=_text(a[4]) if len(a) > 4 else "",
                      favorite=False, __cb=cb)

    def property_value(h):
        return {"اسم": h["name"], "سعر": h["price"],
                "مساحة": h["area"], "غرف": h["rooms"],
                "صورة": h["image"], "مفضلة": h["favorite"],
                "سعر_متر": price_per_meter(h["price"], h["area"])}

    def b_property_favorite(a, line):
        arity(a, 1, 1, "بدل_مفضلة_عقار", line)
        h = as_handle(a[0], ("بطاقة_عقار_زجاجية",),
                      "بدل_مفضلة_عقار", line)
        h["favorite"] = not h["favorite"]
        fire(h, h["favorite"], line)
        return h["favorite"]

    def b_job(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 4, "بطاقة_وظيفة_زجاجية", line)
        lo, hi = _num(a[2]), _num(a[3])
        if lo < 0 or hi < lo:
            raise SahlError("نطاق راتب الوظيفة مش صالح", line)
        show(f"[بطاقة وظيفة زجاجية: {_text(a[0])}]")
        return handle("بطاقة_وظيفة_زجاجية", name=_text(a[0]),
                      company=_text(a[1]), salary_min=_norm(lo),
                      salary_max=_norm(hi), applied=False, __cb=cb)

    def job_value(h):
        return {"اسم": h["name"], "شركة": h["company"],
                "راتب_أدنى": h["salary_min"],
                "راتب_أعلى": h["salary_max"],
                "راتب_متوسط": _round2(
                    (h["salary_min"] + h["salary_max"]) / 2),
                "قدمت": h["applied"]}

    def b_job_toggle(a, line):
        arity(a, 1, 1, "بدل_تقديم_وظيفة", line)
        h = as_handle(a[0], ("بطاقة_وظيفة_زجاجية",),
                      "بدل_تقديم_وظيفة", line)
        h["applied"] = not h["applied"]
        fire(h, h["applied"], line)
        return h["applied"]

    def board(kind, label, validate):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 1, kind, line)
            items = validate(a[0], line)
            show(f"[{label}: {len(items)} عنصر]")
            return handle(kind, items=items, __cb=cb)
        return make

    def board_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return [dict(x) for x in h["items"]]
        return fn

    def b_restock(a, line):
        arity(a, 3, 3, "زود_مخزون_صنف", line)
        h = as_handle(a[0], ("لوحة_مخزون_هادية",),
                      "زود_مخزون_صنف", line)
        qty = int(_num(a[2]))
        if qty <= 0:
            raise SahlError("كمية التزويد لازم تكون موجبة", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "صنف مخزون")
        item = h["items"][idx]
        item["مخزون"] += qty
        item["منخفض"] = item["مخزون"] <= item["حد_أدنى"]
        out = [dict(x) for x in h["items"]]
        fire(h, out, line)
        return out

    def b_inventory_low(a, line):
        arity(a, 1, 1, "عدد_أصناف_منخفضة", line)
        h = as_handle(a[0], ("لوحة_مخزون_هادية",),
                      "عدد_أصناف_منخفضة", line)
        return sum(1 for x in h["items"] if x["منخفض"])

    def installment_value(h):
        monthly = monthly_installment(h["total"], h["months"])
        paid_amount = _round2(min(h["total"], monthly * h["paid"]))
        return {"اسم": h["name"], "إجمالي": h["total"],
                "شهور": h["months"], "قسط": monthly,
                "مدفوع_أقساط": h["paid"],
                "باقي_أقساط": h["months"] - h["paid"],
                "مدفوع": paid_amount,
                "متبقي": _round2(h["total"] - paid_amount)}

    def b_installment(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "مخطط_سداد_هادي", line)
        total, months = _num(a[1]), int(_num(a[2]))
        if total <= 0:
            raise SahlError("إجمالي السداد لازم يكون موجباً", line)
        if not 1 <= months <= 120:
            raise SahlError("شهور السداد لازم 1..120", line)
        paid = int(_num(a[3])) if len(a) > 3 else 0
        if not 0 <= paid <= months:
            raise SahlError("الأقساط المدفوعة مش صالحة", line)
        show(f"[مخطط سداد هادي: {_text(a[0])}]")
        return handle("مخطط_سداد_هادي", name=_text(a[0]),
                      total=_norm(total), months=months, paid=paid,
                      __cb=cb)

    def b_pay_installment(a, line):
        arity(a, 1, 1, "ادفع_قسط_هادي", line)
        h = as_handle(a[0], ("مخطط_سداد_هادي",),
                      "ادفع_قسط_هادي", line)
        if h["paid"] < h["months"]:
            h["paid"] += 1
            fire(h, installment_value(h), line)
        return installment_value(h)

    def reading_value(h):
        return {"اسم": h["name"], "صفحات": h["total"],
                "مقروء": h["read"],
                "باقي": h["total"] - h["read"],
                "نسبة": reading_percent(h["read"], h["total"])}

    def b_reading(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "متتبع_قراءة_هادي", line)
        total = int(_num(a[1]))
        read = int(_num(a[2])) if len(a) > 2 else 0
        if total <= 0 or read < 0 or read > total:
            raise SahlError("صفحات القراءة مش صالحة", line)
        show(f"[متتبع قراءة هادي: {_text(a[0])}]")
        return handle("متتبع_قراءة_هادي", name=_text(a[0]),
                      total=total, read=read, __cb=cb)

    def b_add_pages(a, line):
        arity(a, 2, 2, "زود_صفحات_قراءة", line)
        h = as_handle(a[0], ("متتبع_قراءة_هادي",),
                      "زود_صفحات_قراءة", line)
        pages = int(_num(a[1]))
        if pages <= 0:
            raise SahlError("الصفحات المضافة لازم تكون موجبة", line)
        new = min(h["total"], h["read"] + pages)
        if new != h["read"]:
            h["read"] = new
            fire(h, reading_value(h), line)
        return reading_value(h)

    def fitness_value(h):
        return {"هدف_يومي": h["goal"], "أيام": list(h["days"]),
                "مجموع": fitness_total(h["days"]),
                "أيام_هدف": sum(1 for v in h["days"]
                                 if v >= h["goal"])}

    def b_fitness(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "لوحة_أسبوع_لياقة", line)
        goal = _num(a[0])
        if goal <= 0:
            raise SahlError("هدف اللياقة اليومي لازم يكون موجباً", line)
        days = [0] * 7
        if len(a) > 1 and a[1] is not None:
            raw = _items(a[1], 7, 7, "لوحة_أسبوع_لياقة", line)
            days = [_norm(_num(v)) for v in raw]
            if any(v < 0 for v in days):
                raise SahlError(
                    "دقائق اللياقة ماينفعش تكون سالبة", line)
        show("[لوحة أسبوع لياقة]")
        return handle("لوحة_أسبوع_لياقة", goal=_norm(goal),
                      days=days, __cb=cb)

    def b_fitness_set(a, line):
        arity(a, 3, 3, "عين_يوم_لياقة", line)
        h = as_handle(a[0], ("لوحة_أسبوع_لياقة",),
                      "عين_يوم_لياقة", line)
        idx = max(0, min(6, int(_num(a[1]))))
        minutes = _num(a[2])
        if minutes < 0:
            raise SahlError("دقائق اللياقة ماينفعش تكون سالبة", line)
        if h["days"][idx] != _norm(minutes):
            h["days"][idx] = _norm(minutes)
            fire(h, fitness_value(h), line)
        return fitness_value(h)

    def weather_value(h):
        return {"مدينة": h["city"], "حرارة": h["temp"],
                "رطوبة": h["humidity"], "رياح": h["wind"],
                "وصف": weather_category(h["temp"], h["humidity"],
                                        h["wind"])}

    def parse_weather(temp, humidity, wind, line):
        temp, humidity, wind = _num(temp), _num(humidity), _num(wind)
        if not 0 <= humidity <= 100:
            raise SahlError("رطوبة الطقس لازم 0..100", line)
        if wind < 0:
            raise SahlError("رياح الطقس ماينفعش تكون سالبة", line)
        return _norm(temp), _norm(humidity), _norm(wind)

    def b_weather(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 4, "بطاقة_طقس_مفصلة", line)
        temp, hum, wind = parse_weather(a[1], a[2], a[3], line)
        show(f"[بطاقة طقس مفصلة: {_text(a[0])}]")
        return handle("بطاقة_طقس_مفصلة", city=_text(a[0]),
                      temp=temp, humidity=hum, wind=wind, __cb=cb)

    def b_weather_update(a, line):
        arity(a, 4, 4, "حدث_طقس_مفصل", line)
        h = as_handle(a[0], ("بطاقة_طقس_مفصلة",),
                      "حدث_طقس_مفصل", line)
        h["temp"], h["humidity"], h["wind"] = parse_weather(
            a[1], a[2], a[3], line)
        out = weather_value(h)
        fire(h, out, line)
        return out

    def b_shopping_toggle(a, line):
        arity(a, 2, 2, "بدل_تم_تسوق", line)
        h = as_handle(a[0], ("قائمة_تسوق_زجاجية",),
                      "بدل_تم_تسوق", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "عنصر تسوق")
        h["items"][idx]["تم"] = not h["items"][idx]["تم"]
        out = [dict(x) for x in h["items"]]
        fire(h, out, line)
        return out

    def b_budget_set(a, line):
        arity(a, 3, 3, "عين_مصروف_ميزانية", line)
        h = as_handle(a[0], ("لوحة_ميزانية_شهرية",),
                      "عين_مصروف_ميزانية", line)
        spent = _num(a[2])
        if spent < 0:
            raise SahlError("مصروف الميزانية ماينفعش يكون سالباً", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "بند ميزانية")
        item = h["items"][idx]
        if item["مصروف"] != _norm(spent):
            item["مصروف"] = _norm(spent)
            item["متبقي"] = budget_remaining(item["ميزانية"], spent)
            item["متجاوز"] = spent > item["ميزانية"]
            fire(h, [dict(x) for x in h["items"]], line)
        return [dict(x) for x in h["items"]]

    def subscription_value(h):
        return {"اسم": h["name"], "شهري": h["monthly"],
                "سنوي": _round2(h["monthly"] * 12),
                "أيام_كلية": h["days_total"],
                "أيام_مستخدمة": h["days_used"],
                "أيام_متبقية": subscription_days(
                    h["days_total"], h["days_used"])}

    def b_subscription(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_اشتراك_خدمة", line)
        monthly = _num(a[1])
        if monthly < 0:
            raise SahlError("سعر الاشتراك ماينفعش يكون سالباً", line)
        total = int(_num(a[2])) if len(a) > 2 else 30
        used = int(_num(a[3])) if len(a) > 3 else 0
        if total <= 0 or used < 0 or used > total:
            raise SahlError("أيام الاشتراك مش صالحة", line)
        show(f"[بطاقة اشتراك خدمة: {_text(a[0])}]")
        return handle("بطاقة_اشتراك_خدمة", name=_text(a[0]),
                      monthly=_norm(monthly), days_total=total,
                      days_used=used, __cb=cb)

    def b_subscription_renew(a, line):
        arity(a, 1, 1, "جدد_اشتراك_خدمة", line)
        h = as_handle(a[0], ("بطاقة_اشتراك_خدمة",),
                      "جدد_اشتراك_خدمة", line)
        if h["days_used"] != 0:
            h["days_used"] = 0
            fire(h, subscription_value(h), line)
        return subscription_value(h)

    def getter(kind, name, key="value"):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return copy_value(
                as_handle(a[0], (kind,), name, line)[key])
        return fn

    def value_of(kind, name, build):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return build(as_handle(a[0], (kind,), name, line))
        return fn

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    builtins = {
        "رسم_أعمدة_متجاورة": chart("رسم_أعمدة_متجاورة",
                                   "أعمدة متجاورة", validate_grouped),
        "grouped_bar_chart": chart("رسم_أعمدة_متجاورة",
                                   "أعمدة متجاورة", validate_grouped),
        "رسم_دوائر_متداخلة": b_venn, "venn_chart": b_venn,
        "رسم_ساعة_يومية": chart("رسم_ساعة_يومية", "ساعة يومية",
                                 validate_hourly),
        "hourly_chart": chart("رسم_ساعة_يومية", "ساعة يومية",
                              validate_hourly),
        "رسم_منحنى_تعلم": chart("رسم_منحنى_تعلم", "منحنى تعلم",
                                 validate_learning),
        "learning_curve": chart("رسم_منحنى_تعلم", "منحنى تعلم",
                                validate_learning),
        "منتقي_مستوى_لغة": option_picker(
            "منتقي_مستوى_لغة", [c for c, _n, _s in LANGUAGE_LEVELS],
            "B1", norm_level, "منتقي مستوى لغة"),
        "language_level_picker": option_picker(
            "منتقي_مستوى_لغة", [c for c, _n, _s in LANGUAGE_LEVELS],
            "B1", norm_level, "منتقي مستوى لغة"),
        "منتقي_وحدة_قياس": option_picker(
            "منتقي_وحدة_قياس", [n for n, _f in LENGTH_UNITS],
            "متر", norm_unit, "منتقي وحدة قياس"),
        "unit_picker": option_picker(
            "منتقي_وحدة_قياس", [n for n, _f in LENGTH_UNITS],
            "متر", norm_unit, "منتقي وحدة قياس"),
        "حقل_رمز_بريدي": text_field("حقل_رمز_بريدي",
                                     normalize_postal, "11511",
                                     "حقل رمز بريدي"),
        "postal_code_input": text_field("حقل_رمز_بريدي",
                                        normalize_postal, "11511",
                                        "حقل رمز بريدي"),
        "حقل_رقم_فاتورة": text_field("حقل_رقم_فاتورة",
                                      normalize_invoice,
                                      "INV-2026-001",
                                      "حقل رقم فاتورة"),
        "invoice_number_input": text_field("حقل_رقم_فاتورة",
                                           normalize_invoice,
                                           "INV-2026-001",
                                           "حقل رقم فاتورة"),
        "منتقي_حجم_صورة": option_picker(
            "منتقي_حجم_صورة", [n for n, _w, _h in IMAGE_SIZES],
            "متوسط", norm_image, "منتقي حجم صورة"),
        "image_size_picker": option_picker(
            "منتقي_حجم_صورة", [n for n, _w, _h in IMAGE_SIZES],
            "متوسط", norm_image, "منتقي حجم صورة"),
        "منتقي_نمط_تنبيه": option_picker(
            "منتقي_نمط_تنبيه", [n for n, _p in ALERT_STYLES],
            "عادي", norm_alert, "منتقي نمط تنبيه"),
        "alert_style_picker": option_picker(
            "منتقي_نمط_تنبيه", [n for n, _p in ALERT_STYLES],
            "عادي", norm_alert, "منتقي نمط تنبيه"),
        "بطاقة_عقار_زجاجية": b_property,
        "glass_property_card": b_property,
        "بطاقة_وظيفة_زجاجية": b_job, "glass_job_card": b_job,
        "لوحة_مخزون_هادية": board("لوحة_مخزون_هادية", "لوحة مخزون",
                                   validate_inventory),
        "inventory_board": board("لوحة_مخزون_هادية", "لوحة مخزون",
                                 validate_inventory),
        "مخطط_سداد_هادي": b_installment,
        "installment_plan": b_installment,
        "متتبع_قراءة_هادي": b_reading, "reading_tracker": b_reading,
        "لوحة_أسبوع_لياقة": b_fitness,
        "fitness_week_board": b_fitness,
        "بطاقة_طقس_مفصلة": b_weather,
        "detailed_weather_card": b_weather,
        "قائمة_تسوق_زجاجية": board("قائمة_تسوق_زجاجية",
                                    "قائمة تسوق زجاجية",
                                    validate_shopping),
        "glass_shopping_list": board("قائمة_تسوق_زجاجية",
                                     "قائمة تسوق زجاجية",
                                     validate_shopping),
        "لوحة_ميزانية_شهرية": board("لوحة_ميزانية_شهرية",
                                     "لوحة ميزانية شهرية",
                                     validate_budget),
        "monthly_budget_board": board("لوحة_ميزانية_شهرية",
                                      "لوحة ميزانية شهرية",
                                      validate_budget),
        "بطاقة_اشتراك_خدمة": b_subscription,
        "service_subscription_card": b_subscription,
        "قيمة_أعمدة_متجاورة": chart_value("رسم_أعمدة_متجاورة",
                                           "قيمة_أعمدة_متجاورة"),
        "حدث_أعمدة_متجاورة": chart_update("رسم_أعمدة_متجاورة",
                                           "حدث_أعمدة_متجاورة",
                                           validate_grouped),
        "أعلى_مجموعة_أعمدة": b_grouped_top,
        "قيمة_دوائر_متداخلة": value_of("رسم_دوائر_متداخلة",
                                        "قيمة_دوائر_متداخلة",
                                        venn_value),
        "حدث_دوائر_متداخلة": b_venn_update,
        "قيمة_ساعة_يومية": chart_value("رسم_ساعة_يومية",
                                        "قيمة_ساعة_يومية"),
        "حدث_ساعة_يومية": chart_update("رسم_ساعة_يومية",
                                        "حدث_ساعة_يومية",
                                        validate_hourly),
        "ساعة_قمة_يومية": b_hourly_peak,
        "قيمة_منحنى_تعلم": chart_value("رسم_منحنى_تعلم",
                                        "قيمة_منحنى_تعلم"),
        "حدث_منحنى_تعلم": chart_update("رسم_منحنى_تعلم",
                                        "حدث_منحنى_تعلم",
                                        validate_learning),
        "تحسن_منحنى_تعلم": b_learning_gain,
        "قيمة_مستوى_لغة": getter("منتقي_مستوى_لغة",
                                  "قيمة_مستوى_لغة"),
        "عين_مستوى_لغة": option_set("منتقي_مستوى_لغة",
                                     "عين_مستوى_لغة", norm_level),
        "نقاط_مستوى_منتقي": lambda a, line: language_level_score(
            getter("منتقي_مستوى_لغة", "نقاط_مستوى_منتقي")(a, line)),
        "قيمة_وحدة_قياس": getter("منتقي_وحدة_قياس",
                                  "قيمة_وحدة_قياس"),
        "عين_وحدة_قياس": option_set("منتقي_وحدة_قياس",
                                     "عين_وحدة_قياس", norm_unit),
        "حول_من_وحدة_منتقي": lambda a, line: convert_unit(
            a[1], getter("منتقي_وحدة_قياس",
                         "حول_من_وحدة_منتقي")([a[0]], line), a[2])
            if len(a) == 3 else (_ for _ in ()).throw(SahlError(
                "الدالة «حول_من_وحدة_منتقي» بتاخد 3 قيمة", line)),
        "قيمة_رمز_بريدي": getter("حقل_رمز_بريدي", "قيمة_رمز_بريدي"),
        "عين_رمز_بريدي": text_set("حقل_رمز_بريدي", "عين_رمز_بريدي",
                                   normalize_postal),
        "هل_رمز_بريدي_صحيح": lambda a, line: is_valid_postal(
            getter("حقل_رمز_بريدي", "هل_رمز_بريدي_صحيح")(a, line)),
        "قيمة_رقم_فاتورة": getter("حقل_رقم_فاتورة",
                                   "قيمة_رقم_فاتورة"),
        "عين_رقم_فاتورة": text_set("حقل_رقم_فاتورة",
                                    "عين_رقم_فاتورة",
                                    normalize_invoice),
        "هل_رقم_فاتورة_صحيح": lambda a, line: is_valid_invoice(
            getter("حقل_رقم_فاتورة", "هل_رقم_فاتورة_صحيح")(a, line)),
        "قيمة_حجم_صورة": getter("منتقي_حجم_صورة", "قيمة_حجم_صورة"),
        "عين_حجم_صورة": option_set("منتقي_حجم_صورة",
                                    "عين_حجم_صورة", norm_image),
        "أبعاد_حجم_منتقي": lambda a, line: image_size_dims(
            getter("منتقي_حجم_صورة", "أبعاد_حجم_منتقي")(a, line)),
        "قيمة_نمط_تنبيه": getter("منتقي_نمط_تنبيه",
                                  "قيمة_نمط_تنبيه"),
        "عين_نمط_تنبيه": option_set("منتقي_نمط_تنبيه",
                                     "عين_نمط_تنبيه", norm_alert),
        "نمط_اهتزاز_منتقي": lambda a, line: alert_pattern(
            getter("منتقي_نمط_تنبيه", "نمط_اهتزاز_منتقي")(a, line)),
        "قيمة_عقار_زجاجي": value_of("بطاقة_عقار_زجاجية",
                                     "قيمة_عقار_زجاجي",
                                     property_value),
        "بدل_مفضلة_عقار": b_property_favorite,
        "سعر_متر_عقار_بطاقة": lambda a, line: value_of(
            "بطاقة_عقار_زجاجية", "سعر_متر_عقار_بطاقة",
            property_value)(a, line)["سعر_متر"],
        "قيمة_وظيفة_زجاجية": value_of("بطاقة_وظيفة_زجاجية",
                                       "قيمة_وظيفة_زجاجية",
                                       job_value),
        "بدل_تقديم_وظيفة": b_job_toggle,
        "متوسط_راتب_وظيفة": lambda a, line: value_of(
            "بطاقة_وظيفة_زجاجية", "متوسط_راتب_وظيفة",
            job_value)(a, line)["راتب_متوسط"],
        "قيمة_مخزون_هادي": board_value("لوحة_مخزون_هادية",
                                        "قيمة_مخزون_هادي"),
        "زود_مخزون_صنف": b_restock,
        "عدد_أصناف_منخفضة": b_inventory_low,
        "قيمة_سداد_هادي": value_of("مخطط_سداد_هادي",
                                    "قيمة_سداد_هادي",
                                    installment_value),
        "ادفع_قسط_هادي": b_pay_installment,
        "متبقي_سداد_هادي": lambda a, line: value_of(
            "مخطط_سداد_هادي", "متبقي_سداد_هادي",
            installment_value)(a, line)["متبقي"],
        "قيمة_قراءة_هادية": value_of("متتبع_قراءة_هادي",
                                      "قيمة_قراءة_هادية",
                                      reading_value),
        "زود_صفحات_قراءة": b_add_pages,
        "نسبة_قراءة_متتبع": lambda a, line: value_of(
            "متتبع_قراءة_هادي", "نسبة_قراءة_متتبع",
            reading_value)(a, line)["نسبة"],
        "قيمة_لياقة_أسبوع": value_of("لوحة_أسبوع_لياقة",
                                      "قيمة_لياقة_أسبوع",
                                      fitness_value),
        "عين_يوم_لياقة": b_fitness_set,
        "مجموع_لياقة_أسبوع": lambda a, line: value_of(
            "لوحة_أسبوع_لياقة", "مجموع_لياقة_أسبوع",
            fitness_value)(a, line)["مجموع"],
        "أيام_هدف_لياقة": lambda a, line: value_of(
            "لوحة_أسبوع_لياقة", "أيام_هدف_لياقة",
            fitness_value)(a, line)["أيام_هدف"],
        "قيمة_طقس_مفصل": value_of("بطاقة_طقس_مفصلة",
                                   "قيمة_طقس_مفصل", weather_value),
        "حدث_طقس_مفصل": b_weather_update,
        "وصف_طقس_بطاقة": lambda a, line: value_of(
            "بطاقة_طقس_مفصلة", "وصف_طقس_بطاقة",
            weather_value)(a, line)["وصف"],
        "قيمة_تسوق_زجاجية": board_value("قائمة_تسوق_زجاجية",
                                         "قيمة_تسوق_زجاجية"),
        "بدل_تم_تسوق": b_shopping_toggle,
        "إجمالي_تسوق_قائمة": lambda a, line: shopping_total(
            board_value("قائمة_تسوق_زجاجية",
                        "إجمالي_تسوق_قائمة")(a, line)),
        "عدد_تم_تسوق": lambda a, line: sum(
            1 for x in board_value("قائمة_تسوق_زجاجية",
                                   "عدد_تم_تسوق")(a, line)
            if x["تم"]),
        "قيمة_ميزانية_شهرية": board_value("لوحة_ميزانية_شهرية",
                                           "قيمة_ميزانية_شهرية"),
        "عين_مصروف_ميزانية": b_budget_set,
        "متبقي_ميزانية_لوحة": lambda a, line: _round2(sum(
            x["متبقي"] for x in board_value(
                "لوحة_ميزانية_شهرية",
                "متبقي_ميزانية_لوحة")(a, line))),
        "عدد_متجاوز_ميزانية": lambda a, line: sum(
            1 for x in board_value("لوحة_ميزانية_شهرية",
                                   "عدد_متجاوز_ميزانية")(a, line)
            if x["متجاوز"]),
        "قيمة_اشتراك_خدمة": value_of("بطاقة_اشتراك_خدمة",
                                      "قيمة_اشتراك_خدمة",
                                      subscription_value),
        "جدد_اشتراك_خدمة": b_subscription_renew,
        "أيام_اشتراك_بطاقة": lambda a, line: value_of(
            "بطاقة_اشتراك_خدمة", "أيام_اشتراك_بطاقة",
            subscription_value)(a, line)["أيام_متبقية"],
        "مجاميع_مجموعات": pure(grouped_totals, 1, 1, "مجاميع_مجموعات"),
        "ملخص_دائرتين": pure(venn_summary, 3, 3, "ملخص_دائرتين"),
        "ساعة_قمة_من_قيم": pure(peak_hour, 1, 1, "ساعة_قمة_من_قيم"),
        "تحسن_تعلم": pure(learning_gain, 1, 1, "تحسن_تعلم"),
        "نقاط_مستوى_لغة": pure(language_level_score, 1, 1,
                                "نقاط_مستوى_لغة"),
        "حول_وحدة_قياس": pure(convert_unit, 3, 3, "حول_وحدة_قياس"),
        "نظف_رمز_بريدي": pure(normalize_postal, 1, 1, "نظف_رمز_بريدي"),
        "هل_رمز_بريدي": pure(is_valid_postal, 1, 1, "هل_رمز_بريدي"),
        "نظف_رقم_فاتورة": pure(normalize_invoice, 1, 1,
                                "نظف_رقم_فاتورة"),
        "هل_رقم_فاتورة": pure(is_valid_invoice, 1, 1, "هل_رقم_فاتورة"),
        "أبعاد_حجم_صورة": pure(image_size_dims, 1, 1, "أبعاد_حجم_صورة"),
        "نمط_اهتزاز_تنبيه": pure(alert_pattern, 1, 1,
                                  "نمط_اهتزاز_تنبيه"),
        "سعر_متر_عقار": pure(price_per_meter, 2, 2, "سعر_متر_عقار"),
        "قسط_شهري": pure(monthly_installment, 2, 2, "قسط_شهري"),
        "نسبة_قراءة": pure(reading_percent, 2, 2, "نسبة_قراءة"),
        "مجموع_لياقة": pure(fitness_total, 1, 1, "مجموع_لياقة"),
        "وصف_طقس_مفصل": pure(weather_category, 3, 3, "وصف_طقس_مفصل"),
        "إجمالي_تسوق": pure(shopping_total, 1, 1, "إجمالي_تسوق"),
        "متبقي_ميزانية": pure(budget_remaining, 2, 2, "متبقي_ميزانية"),
        "أيام_اشتراك_متبقية": pure(subscription_days, 2, 2,
                                    "أيام_اشتراك_متبقية"),
        "مكونات_أندرويد_أب": pure(
            lambda: list(ANDROID_AB_COMPONENTS), 0, 0,
            "مكونات_أندرويد_أب"),
    }
    # أسماء إنجليزية للدوال غير الحاوية
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
