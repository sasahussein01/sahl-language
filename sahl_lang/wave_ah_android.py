"""موجة AH — أندرويد وتصميم: أعمدة شريط خطأ ومصفوفة فقاعات
ومثلث نسب ومجرى طبقات (Canvas)، منتقيات سماكة حدود وحشو بطاقة
ونمط فاصل وعتامة زجاج، حقلا لوحة سيارة مصرية ونبض يدوي،
وبطاقات ولوحات (ري حديقة/طرد بريدي/موعد حلاقة/حصص يوغا/
سلة خضار/محادثة لغة/صيانة مكيف/تخييم/تدريب جري/فصول رواية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveAH.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش ري فعلي
ولا بريد ولا حلاق ولا نادي يوغا ولا سوق ولا مدرسة لغة ولا
فني تكييف ولا موقع تخييم ولا مدرب ولا مكتبة حقيقية؛
السماكة والحشو والفاصل والعتامة قيم معلنة تطبقها على
مكوناتك، ولوحة السيارة تنسيق شكلي مش تحقق مرور رسمي،
ومنطقة النبض وصف تقريبي من رقم مدخل يدوياً مش قياس طبي
ولا تشخيص؛ الزجاج تدرج شفاف بلمعة وحدود، والضبابية
الخلفية الحقيقية في زجاج_سائل (موجة 13) على API 31+.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_AH_ARITY", "WAVE_AH_CONTAINER", "check_wave_ah",
           "make_wave_ah_builtins", "error_range",
           "measurement_error_percent", "bubble_radius",
           "bubble_names_sorted", "ternary_percents",
           "ternary_point", "stream_totals", "stream_peak",
           "border_width_dp", "card_padding_dp",
           "divider_style_dp", "glass_opacity_percent",
           "normalize_egyptian_plate", "is_valid_egyptian_plate",
           "pulse_zone_label", "pulse_beat_seconds",
           "irrigation_due_count", "irrigation_due_liters",
           "parcel_stage_name", "parcel_progress_percent",
           "barber_total_with_tip", "barber_duration_text",
           "yoga_classes_left", "yoga_class_price",
           "market_basket_total", "market_basket_weight",
           "language_minutes_done", "language_conversation_percent",
           "ac_months_left", "ac_maintenance_status",
           "camping_total", "camping_per_person",
           "running_total_km", "running_longest_km",
           "novel_chapters_percent", "novel_pages_left",
           "validate_error_bars", "validate_bubbles",
           "validate_ternary", "validate_stream",
           "validate_irrigation", "validate_basket",
           "validate_language", "validate_running",
           "ANDROID_AH_COMPONENTS", "BORDER_WIDTHS",
           "CARD_PADDINGS", "DIVIDER_STYLES", "GLASS_OPACITIES",
           "PARCEL_STAGES"]

BORDER_WIDTHS = [("بدون", 0), ("رفيعة", 1), ("عادية", 2),
                 ("واضحة", 3)]
CARD_PADDINGS = [("مضغوط", 12), ("متوازن", 18), ("واسع", 24),
                 ("فسيح", 32)]
DIVIDER_STYLES = [("بدون", 0), ("خط_رفيع", 1), ("خط_واضح", 2),
                  ("مسافة_هادية", 8)]
GLASS_OPACITIES = [("شفافة", 55), ("متوازنة", 75),
                   ("ثابتة", 90), ("معتمة", 100)]
PARCEL_STAGES = ["تم الاستلام", "الفرز", "في الطريق",
                 "خرج للتوصيل", "تم التسليم"]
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


def _percent(done, total):
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(done)))
                   / _num(total) * 100)


def _table(table, name):
    wanted = _text(name).strip()
    for label, value in table:
        if label == wanted:
            return value
    return -1


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def error_range(value, error):
    """مدى قياس [قيمة-خطأ، قيمة+خطأ] بحد أدنى صفر."""
    v, e = max(0.0, _num(value)), max(0.0, _num(error))
    return [_round2(max(0.0, v - e)), _round2(v + e)]


def measurement_error_percent(value, error):
    if _num(value) <= 0:
        return 0
    return _round1(max(0.0, _num(error)) / _num(value) * 100)


def bubble_radius(size, maximum):
    """نصف قطر نسبي 4..28 بجذر الحجم حتى لا تبتلع فقاعة الشاشة."""
    if _num(maximum) <= 0 or _num(size) <= 0:
        return 4
    ratio = min(1.0, _num(size) / _num(maximum))
    return _round1(4 + 24 * math.sqrt(ratio))


def bubble_names_sorted(items):
    rows = []
    if isinstance(items, (list, tuple)):
        for item in items:
            if isinstance(item, dict):
                name = _text(item.get("اسم", item.get("name", "")))
                size = _num(item.get("حجم", item.get("size", 0)))
            elif isinstance(item, (list, tuple)) and len(item) >= 4:
                name, size = _text(item[0]), _num(item[3])
            else:
                continue
            if name:
                rows.append((size, name))
    rows.sort(key=lambda r: -r[0])
    return [name for _size, name in rows]


def ternary_percents(a, b, c):
    vals = [max(0.0, _num(a)), max(0.0, _num(b)),
            max(0.0, _num(c))]
    total = sum(vals)
    if total <= 0:
        return [0, 0, 0]
    return [_round1(v / total * 100) for v in vals]


def ternary_point(a, b, c):
    """إحداثيات باريسنترية 0..100: أ أعلى، ب يمين أسفل، ج يسار."""
    vals = [max(0.0, _num(a)), max(0.0, _num(b)),
            max(0.0, _num(c))]
    total = sum(vals)
    if total <= 0:
        return [50, 33.3]
    fa, fb, fc = [v / total for v in vals]
    x = fa * 50 + fb * 100 + fc * 0
    y = fa * 0 + fb * 100 + fc * 100
    return [_round1(x), _round1(y)]


def _stream_rows(items):
    rows = []
    if isinstance(items, (list, tuple)):
        for item in items:
            if isinstance(item, dict):
                vals = item.get("قيم", item.get("values", []))
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                vals = item[1]
            else:
                vals = []
            if isinstance(vals, (list, tuple)):
                rows.append([max(0.0, _num(v)) for v in vals])
            else:
                rows.append([])
    return rows


def stream_totals(items):
    """مجموع كل طبقة مجرى على كل النقاط."""
    return [_round2(sum(vals)) for vals in _stream_rows(items)]


def stream_peak(values):
    if not isinstance(values, (list, tuple)) or not values:
        return 0
    return _round2(max(max(0.0, _num(v)) for v in values))


def border_width_dp(name):
    return _table(BORDER_WIDTHS, name)


def card_padding_dp(name):
    return _table(CARD_PADDINGS, name)


def divider_style_dp(name):
    return _table(DIVIDER_STYLES, name)


def glass_opacity_percent(name):
    return _table(GLASS_OPACITIES, name)


def normalize_egyptian_plate(value):
    """لوحة شكلية: 2-3 حروف عربية + 3-4 أرقام، تنسيق موحد.

    مش تحقق رسمي من المرور ولا بحث عن مالك.
    """
    text = _text(value).strip().translate(_ARABIC_DIGITS)
    text = re.sub(r"[\s\-_]+", "", text)
    m = re.fullmatch(r"([ء-ي]{2,3})(\d{3,4})", text)
    if not m:
        return ""
    return " ".join(m.group(1)) + " - " + m.group(2)


def is_valid_egyptian_plate(value):
    return normalize_egyptian_plate(value) != ""


def pulse_zone_label(bpm):
    """وصف تقريبي لنبض مدخل يدوياً؛ مش قياس ولا تشخيص طبي."""
    v = _num(bpm)
    if v < 30 or v > 220:
        return "غير محسوب"
    if v < 60:
        return "هادئ"
    if v < 100:
        return "راحة"
    if v < 130:
        return "خفيف"
    if v < 160:
        return "متوسط"
    return "عالي"


def pulse_beat_seconds(bpm):
    if _num(bpm) <= 0:
        return 0
    return _round2(60 / _num(bpm))


def _named_rows(items, fields):
    rows = []
    if isinstance(items, (list, tuple)):
        for item in items:
            if isinstance(item, dict):
                rows.append({ar: item.get(ar, item.get(en, default))
                             for ar, en, default in fields})
            elif isinstance(item, (list, tuple)):
                row = {}
                for i, (ar, _en, default) in enumerate(fields):
                    row[ar] = item[i + 1] if i + 1 < len(item) else default
                rows.append(row)
    return rows


def irrigation_due_count(items):
    rows = _named_rows(items, [("كل_أيام", "every", 0),
                               ("مر_أيام", "passed", 0)])
    return sum(1 for r in rows
               if _num(r["كل_أيام"]) > 0
               and _num(r["مر_أيام"]) >= _num(r["كل_أيام"]))


def irrigation_due_liters(items):
    rows = _named_rows(items, [("كل_أيام", "every", 0),
                               ("مر_أيام", "passed", 0),
                               ("لترات", "liters", 0)])
    return _round2(sum(max(0.0, _num(r["لترات"])) for r in rows
                       if _num(r["كل_أيام"]) > 0
                       and _num(r["مر_أيام"]) >= _num(r["كل_أيام"])))


def parcel_stage_name(stage):
    idx = int(_num(stage))
    if idx < 0 or idx >= len(PARCEL_STAGES):
        return ""
    return PARCEL_STAGES[idx]


def parcel_progress_percent(stage):
    idx = max(0, min(len(PARCEL_STAGES) - 1, int(_num(stage))))
    return _round1(idx / (len(PARCEL_STAGES) - 1) * 100)


def barber_total_with_tip(price, tip_percent):
    tip = max(0.0, min(100.0, _num(tip_percent)))
    return _round2(max(0.0, _num(price)) * (1 + tip / 100))


def barber_duration_text(minutes):
    total = max(0, int(_num(minutes)))
    hours, rest = divmod(total, 60)
    if hours and rest:
        return f"{hours} ساعة و{rest} دقيقة"
    if hours:
        return f"{hours} ساعة"
    return f"{rest} دقيقة"


def yoga_classes_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def yoga_class_price(total_price, total_classes):
    if int(_num(total_classes)) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price))
                   / int(_num(total_classes)))


def market_basket_total(items):
    rows = _named_rows(items, [("كيلو", "kg", 0),
                               ("سعر_كيلو", "price", 0)])
    return _round2(sum(max(0.0, _num(r["كيلو"]))
                       * max(0.0, _num(r["سعر_كيلو"]))
                       for r in rows))


def market_basket_weight(items):
    rows = _named_rows(items, [("كيلو", "kg", 0)])
    return _round2(sum(max(0.0, _num(r["كيلو"])) for r in rows))


def language_minutes_done(items):
    rows = _named_rows(items, [("دقائق", "minutes", 0),
                               ("تم", "done", False)])
    return _norm(sum(max(0.0, _num(r["دقائق"])) for r in rows
                     if r["تم"]))


def language_conversation_percent(items):
    rows = _named_rows(items, [("دقائق", "minutes", 0),
                               ("تم", "done", False)])
    total = sum(max(0.0, _num(r["دقائق"])) for r in rows)
    return _percent(language_minutes_done(items), total)


def ac_months_left(since_months, every_months):
    if _num(every_months) <= 0:
        return 0
    return max(0, int(_num(every_months)) - int(_num(since_months)))


def ac_maintenance_status(since_months, every_months):
    if _num(every_months) <= 0:
        return "غير محسوب"
    left = ac_months_left(since_months, every_months)
    if left == 0:
        return "مستحقة الآن"
    if left == 1:
        return "قريبة"
    return "لسه بدري"


def camping_total(nights, people, cost_per_person_night):
    return _round2(max(0, int(_num(nights)))
                   * max(0, int(_num(people)))
                   * max(0.0, _num(cost_per_person_night)))


def camping_per_person(nights, cost_per_person_night):
    return _round2(max(0, int(_num(nights)))
                   * max(0.0, _num(cost_per_person_night)))


def running_total_km(items):
    rows = _named_rows(items, [("كيلومترات", "km", 0)])
    return _round2(sum(max(0.0, _num(r["كيلومترات"]))
                       for r in rows))


def running_longest_km(items):
    rows = _named_rows(items, [("كيلومترات", "km", 0)])
    if not rows:
        return 0
    return _round2(max(max(0.0, _num(r["كيلومترات"]))
                       for r in rows))


def novel_chapters_percent(read_chapters, total_chapters):
    return _percent(read_chapters, total_chapters)


def novel_pages_left(total_chapters, read_chapters,
                     pages_per_chapter):
    left = max(0, int(_num(total_chapters))
               - int(_num(read_chapters)))
    return left * max(0, int(_num(pages_per_chapter)))


# ---------------- تحقق مدخلات المكونات ----------------
def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def _named(value, lo, hi, label, line, fields):
    out, names = [], set()
    for item in _items(value, lo, hi, label, line):
        if isinstance(item, dict):
            name = _text(item.get("اسم", item.get(
                "name", item.get("عنوان", item.get("title", "")))))
            raw = item
        elif isinstance(item, (list, tuple)) and item:
            name, raw = _text(item[0]), {}
            for i, (ar, _en, _d) in enumerate(fields):
                if i + 1 < len(item):
                    raw[ar] = item[i + 1]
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


def validate_error_bars(value, line=None):
    rows = _named(value, 2, 12, "رسم_أعمدة_شريط_خطأ", line,
                  [("قيمة", "value", 0), ("خطأ", "error", 0)])
    vals = [_num(r["قيمة"]) for r in rows]
    errs = [_num(r["خطأ"]) for r in rows]
    if any(v < 0 for v in vals):
        raise SahlError("قيم أعمدة الخطأ ماينفعش تكون سالبة", line)
    if any(e < 0 for e in errs):
        raise SahlError("خطأ القياس ماينفعش يكون سالباً", line)
    top = max([v + e for v, e in zip(vals, errs)] + [0])
    out = []
    for r, v, e in zip(rows, vals, errs):
        low, high = error_range(v, e)
        out.append({"عنوان": r["اسم"], "قيمة": _norm(v),
                    "خطأ": _norm(e), "منخفض": low, "مرتفع": high,
                    "مدى": _round2(high - low),
                    "نسبة": _round1(v / top * 100) if top else 0,
                    "خطأ_نسبي": measurement_error_percent(v, e)})
    return out


def validate_bubbles(value, line=None):
    rows = _named(value, 2, 24, "رسم_مصفوفة_فقاعات", line,
                  [("س", "x", 0), ("ص", "y", 0),
                   ("حجم", "size", 1)])
    sizes = [_num(r["حجم"]) for r in rows]
    if any(s <= 0 for s in sizes):
        raise SahlError("حجم الفقاعة لازم يكون موجباً", line)
    top = max(sizes)
    out = []
    for r, size in zip(rows, sizes):
        x, y = _num(r["س"]), _num(r["ص"])
        if not 0 <= x <= 100 or not 0 <= y <= 100:
            raise SahlError("إحداثيات الفقاعة لازم 0..100", line)
        out.append({"اسم": r["اسم"], "س": _norm(x),
                    "ص": _norm(y), "حجم": _norm(size),
                    "نصف_قطر": bubble_radius(size, top)})
    return out


def validate_ternary(value, line=None):
    rows = _named(value, 2, 12, "رسم_مثلث_نسب", line,
                  [("أ", "a", 0), ("ب", "b", 0), ("ج", "c", 0)])
    out = []
    for r in rows:
        vals = [_num(r["أ"]), _num(r["ب"]), _num(r["ج"])]
        if any(v < 0 for v in vals) or sum(vals) <= 0:
            raise SahlError(
                "نسب المثلث لازم غير سالبة ومجموعها موجب", line)
        percents = ternary_percents(*vals)
        point = ternary_point(*vals)
        labels = ["أ", "ب", "ج"]
        dominant = labels[max(range(3), key=lambda i: percents[i])]
        out.append({"اسم": r["اسم"], "أ": _norm(vals[0]),
                    "ب": _norm(vals[1]), "ج": _norm(vals[2]),
                    "نسب": percents, "نقطة": point,
                    "مهيمن": dominant,
                    "هيمنة": max(percents)})
    return out


def validate_stream(value, line=None):
    rows = _named(value, 2, 8, "رسم_مجرى_طبقات", line,
                  [("قيم", "values", [])])
    lengths = set()
    out = []
    for r in rows:
        vals = r["قيم"]
        if not isinstance(vals, (list, tuple)) \
                or not 3 <= len(vals) <= 24:
            raise SahlError(
                "كل طبقة مجرى لازم 3..24 قيمة", line)
        numbers = [_num(v) for v in vals]
        if any(v < 0 for v in numbers):
            raise SahlError(
                "قيم طبقات المجرى ماينفعش تكون سالبة", line)
        lengths.add(len(numbers))
        out.append({"اسم": r["اسم"],
                    "قيم": [_norm(v) for v in numbers],
                    "مجموع": _round2(sum(numbers)),
                    "ذروة": stream_peak(numbers),
                    "متوسط": _round2(sum(numbers) / len(numbers))})
    if len(lengths) != 1:
        raise SahlError(
            "طبقات المجرى لازم نفس عدد النقاط", line)
    return out


def validate_irrigation(value, line=None):
    rows = _named(value, 1, 20, "لوحة_ري_حديقة_أسبوعية", line,
                  [("كل_أيام", "every", 3),
                   ("مر_أيام", "passed", 0),
                   ("لترات", "liters", 0)])
    out = []
    for r in rows:
        every, passed = int(_num(r["كل_أيام"])), \
            int(_num(r["مر_أيام"]))
        liters = _num(r["لترات"])
        if every <= 0 or passed < 0 or liters < 0:
            raise SahlError(
                "ري الحديقة لازم كل_أيام موجب وباقي القيم غير سالبة",
                line)
        out.append({"اسم": r["اسم"], "كل_أيام": every,
                    "مر_أيام": passed, "لترات": _norm(liters),
                    "مستحق": passed >= every,
                    "باقي_أيام": max(0, every - passed)})
    return out


def validate_basket(value, line=None):
    rows = _named(value, 1, 40, "سلة_خضار_سوق_أسبوعية", line,
                  [("كيلو", "kg", 1),
                   ("سعر_كيلو", "price", 0),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        kg, price = _num(r["كيلو"]), _num(r["سعر_كيلو"])
        if kg <= 0 or price < 0:
            raise SahlError(
                "سلة الخضار لازم كيلو موجب وسعر غير سالب", line)
        out.append({"اسم": r["اسم"], "كيلو": _norm(kg),
                    "سعر_كيلو": _norm(price),
                    "إجمالي": _round2(kg * price),
                    "تم": bool(r["تم"])})
    return out


def validate_language(value, line=None):
    rows = _named(value, 1, 30, "لوحة_محادثة_لغة_يومية", line,
                  [("دقائق", "minutes", 5),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        minutes = _num(r["دقائق"])
        if minutes <= 0 or minutes > 240:
            raise SahlError(
                "دقائق محادثة اللغة لازم 1..240", line)
        out.append({"اسم": r["اسم"],
                    "دقائق": _norm(minutes),
                    "تم": bool(r["تم"])})
    return out


def validate_running(value, line=None):
    rows = _named(value, 1, 14, "لوحة_تدريب_جري_أسبوعية", line,
                  [("كيلومترات", "km", 0),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        km = _num(r["كيلومترات"])
        if km < 0 or km > 100:
            raise SahlError(
                "كيلومترات الجري لازم 0..100", line)
        out.append({"اسم": r["اسم"],
                    "كيلومترات": _norm(km),
                    "تم": bool(r["تم"])})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_أعمدة_شريط_خطأ", "error_bars_value", "errorBarsValue", 1, 1),
    ("حدث_أعمدة_شريط_خطأ", "update_error_bars", "updateErrorBars", 2, 2),
    ("أوسع_مدى_خطأ", "error_bars_widest", "errorBarsWidest", 1, 1),
    ("قيمة_مصفوفة_فقاعات", "bubbles_value", "bubblesValue", 1, 1),
    ("حدث_مصفوفة_فقاعات", "update_bubbles", "updateBubbles", 2, 2),
    ("أكبر_فقاعة_مصفوفة", "bubbles_largest", "bubblesLargest", 1, 1),
    ("قيمة_مثلث_نسب", "ternary_value", "ternaryValue", 1, 1),
    ("حدث_مثلث_نسب", "update_ternary", "updateTernary", 2, 2),
    ("مهيمن_مثلث_نسب", "ternary_dominant", "ternaryDominant", 1, 1),
    ("قيمة_مجرى_طبقات", "stream_value", "streamValue", 1, 1),
    ("حدث_مجرى_طبقات", "update_stream", "updateStream", 2, 2),
    ("أسمك_طبقة_مجرى", "stream_thickest", "streamThickest", 1, 1),
    ("قيمة_سماكة_حدود", "border_width_value", "borderWidthValue", 1, 1),
    ("عين_سماكة_حدود", "set_border_width", "setBorderWidth", 2, 2),
    ("سماكة_حدود_منتقي", "border_width_dp_of", "borderWidthDpOf", 1, 1),
    ("قيمة_حشو_بطاقة", "card_padding_value", "cardPaddingValue", 1, 1),
    ("عين_حشو_بطاقة", "set_card_padding", "setCardPadding", 2, 2),
    ("حشو_بطاقة_منتقي", "card_padding_dp_of", "cardPaddingDpOf", 1, 1),
    ("قيمة_نمط_فاصل", "divider_style_value", "dividerStyleValue", 1, 1),
    ("عين_نمط_فاصل", "set_divider_style", "setDividerStyle", 2, 2),
    ("مقاس_فاصل_منتقي", "divider_style_dp_of", "dividerStyleDpOf", 1, 1),
    ("قيمة_عتامة_زجاج", "glass_opacity_value", "glassOpacityValue", 1, 1),
    ("عين_عتامة_زجاج", "set_glass_opacity", "setGlassOpacity", 2, 2),
    ("نسبة_عتامة_منتقي", "glass_opacity_of", "glassOpacityOf", 1, 1),
    ("قيمة_لوحة_سيارة", "plate_value", "plateValue", 1, 1),
    ("عين_لوحة_سيارة", "set_plate", "setPlate", 2, 2),
    ("هل_لوحة_سيارة_صحيحة", "plate_valid", "plateValid", 1, 1),
    ("قيمة_نبض_قلب", "pulse_value", "pulseValue", 1, 1),
    ("عين_نبض_قلب", "set_pulse", "setPulse", 2, 2),
    ("منطقة_نبض_حقل", "pulse_zone_of", "pulseZoneOf", 1, 1),
    ("قيمة_ري_حديقة", "irrigation_value", "irrigationValue", 1, 1),
    ("أكمل_ري_حديقة", "complete_irrigation", "completeIrrigation", 2, 2),
    ("لترات_ري_لوحة", "irrigation_liters_of", "irrigationLitersOf", 1, 1),
    ("قيمة_تتبع_طرد", "parcel_value", "parcelValue", 1, 1),
    ("تقدم_مرحلة_طرد", "advance_parcel", "advanceParcel", 1, 1),
    ("مرحلة_طرد_بطاقة", "parcel_stage_of", "parcelStageOf", 1, 1),
    ("قيمة_موعد_حلاقة", "barber_value", "barberValue", 1, 1),
    ("بدل_تأكيد_حلاقة", "toggle_barber_confirm", "toggleBarberConfirm", 1, 1),
    ("إجمالي_حلاقة_بطاقة", "barber_total_of", "barberTotalOf", 1, 1),
    ("قيمة_حصص_يوغا", "yoga_value", "yogaValue", 1, 1),
    ("سجل_حصة_يوغا", "attend_yoga_class", "attendYogaClass", 1, 1),
    ("حصص_يوغا_بطاقة", "yoga_left_of", "yogaLeftOf", 1, 1),
    ("قيمة_سلة_خضار", "basket_value", "basketValue", 1, 1),
    ("بدل_تم_خضار", "toggle_basket_done", "toggleBasketDone", 2, 2),
    ("إجمالي_سلة_بطاقة", "basket_total_of", "basketTotalOf", 1, 1),
    ("قيمة_محادثة_لغة", "language_value", "languageValue", 1, 1),
    ("بدل_تم_محادثة_لغة", "toggle_language_done", "toggleLanguageDone", 2, 2),
    ("دقائق_محادثة_لوحة", "language_minutes_of", "languageMinutesOf", 1, 1),
    ("قيمة_صيانة_مكيف", "ac_value", "acValue", 1, 1),
    ("أكمل_صيانة_مكيف", "complete_ac_maintenance", "completeAcMaintenance", 1, 1),
    ("باقي_شهور_مكيف", "ac_months_left_of", "acMonthsLeftOf", 1, 1),
    ("قيمة_تخييم_ليلة", "camping_value", "campingValue", 1, 1),
    ("بدل_جاهزية_تخييم", "toggle_camping_ready", "toggleCampingReady", 1, 1),
    ("إجمالي_تخييم_بطاقة", "camping_total_of", "campingTotalOf", 1, 1),
    ("قيمة_تدريب_جري", "running_value", "runningValue", 1, 1),
    ("بدل_تم_جري", "toggle_running_done", "toggleRunningDone", 2, 2),
    ("كيلومترات_جري_لوحة", "running_done_km_of", "runningDoneKmOf", 1, 1),
    ("قيمة_فصول_رواية", "novel_value", "novelValue", 1, 1),
    ("اقرأ_فصل_رواية", "read_novel_chapter", "readNovelChapter", 1, 2),
    ("فصول_رواية_باقية_بطاقة", "novel_left_of", "novelLeftOf", 1, 1),
    ("مدى_خطأ_قياس", "error_range", "errorRange", 2, 2),
    ("نسبة_خطأ_قياس", "measurement_error_percent", "measurementErrorPercent", 2, 2),
    ("نصف_قطر_فقاعة", "bubble_radius", "bubbleRadius", 2, 2),
    ("أسماء_فقاعات_مرتبة", "bubble_names_sorted", "bubbleNamesSorted", 1, 1),
    ("نسب_مثلث_ثلاثية", "ternary_percents", "ternaryPercents", 3, 3),
    ("نقطة_مثلث_نسب", "ternary_point", "ternaryPoint", 3, 3),
    ("مجاميع_طبقات_مجرى", "stream_totals", "streamTotals", 1, 1),
    ("ذروة_طبقة_مجرى", "stream_peak", "streamPeak", 1, 1),
    ("سماكة_حدود_قيمة", "border_width_dp", "borderWidthDp", 1, 1),
    ("حشو_بطاقة_قيمة", "card_padding_dp", "cardPaddingDp", 1, 1),
    ("مقاس_فاصل_قائمة", "divider_style_dp", "dividerStyleDp", 1, 1),
    ("عتامة_زجاج_قيمة", "glass_opacity_percent", "glassOpacityPercent", 1, 1),
    ("نظف_لوحة_سيارة_مصرية", "normalize_egyptian_plate", "normalizeEgyptianPlate", 1, 1),
    ("هل_لوحة_سيارة_مصرية", "is_valid_egyptian_plate", "isValidEgyptianPlate", 1, 1),
    ("منطقة_نبض_قلب", "pulse_zone_label", "pulseZoneLabel", 1, 1),
    ("زمن_نبضة_واحدة", "pulse_beat_seconds", "pulseBeatSeconds", 1, 1),
    ("ري_حديقة_مستحق_عدد", "irrigation_due_count", "irrigationDueCount", 1, 1),
    ("لترات_ري_مستحقة", "irrigation_due_liters", "irrigationDueLiters", 1, 1),
    ("اسم_مرحلة_طرد", "parcel_stage_name", "parcelStageName", 1, 1),
    ("نسبة_تقدم_طرد", "parcel_progress_percent", "parcelProgressPercent", 1, 1),
    ("إجمالي_حلاقة_بإكرامية", "barber_total_with_tip", "barberTotalWithTip", 2, 2),
    ("مدة_حلاقة_نص", "barber_duration_text", "barberDurationText", 1, 1),
    ("حصص_يوغا_باقية_عدد", "yoga_classes_left", "yogaClassesLeft", 2, 2),
    ("سعر_حصة_يوغا", "yoga_class_price", "yogaClassPrice", 2, 2),
    ("إجمالي_سلة_خضار_قائمة", "market_basket_total", "marketBasketTotal", 1, 1),
    ("وزن_سلة_خضار", "market_basket_weight", "marketBasketWeight", 1, 1),
    ("دقائق_محادثة_منجزة", "language_minutes_done", "languageMinutesDone", 1, 1),
    ("نسبة_محادثة_لغة", "language_conversation_percent", "languageConversationPercent", 1, 1),
    ("باقي_شهور_صيانة_مكيف", "ac_months_left", "acMonthsLeft", 2, 2),
    ("حالة_صيانة_مكيف", "ac_maintenance_status", "acMaintenanceStatus", 2, 2),
    ("إجمالي_تخييم_ليلة", "camping_total", "campingTotal", 3, 3),
    ("تكلفة_فرد_تخييم", "camping_per_person", "campingPerPerson", 2, 2),
    ("كيلومترات_جري_كلية", "running_total_km", "runningTotalKm", 1, 1),
    ("أطول_جري_أسبوعي", "running_longest_km", "runningLongestKm", 1, 1),
    ("نسبة_فصول_رواية", "novel_chapters_percent", "novelChaptersPercent", 2, 2),
    ("صفحات_رواية_باقية", "novel_pages_left", "novelPagesLeft", 3, 3),
    ("مكونات_أندرويد_أه", "android_ah_components", "androidAhComponents", 0, 0),
]
WAVE_AH_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_AH_ARITY[_ar] = (_lo, _hi, f"SahlWaveAH.{_java}")
    WAVE_AH_ARITY[_en] = (_lo, _hi, f"SahlWaveAH.{_java}")

_CONTAINER_SPECS = [
    ("رسم_أعمدة_شريط_خطأ", "error_bar_chart", "errorBarChart"),
    ("رسم_مصفوفة_فقاعات", "bubble_matrix_chart", "bubbleMatrixChart"),
    ("رسم_مثلث_نسب", "ternary_ratio_chart", "ternaryRatioChart"),
    ("رسم_مجرى_طبقات", "stream_layers_chart", "streamLayersChart"),
    ("منتقي_سماكة_حدود_واجهة", "border_width_picker", "borderWidthPicker"),
    ("منتقي_حشو_بطاقة_داخلي", "card_padding_picker", "cardPaddingPicker"),
    ("منتقي_نمط_فاصل_قائمة", "list_divider_picker", "listDividerPicker"),
    ("منتقي_عتامة_بطاقة_زجاجية", "glass_opacity_picker", "glassOpacityPicker"),
    ("حقل_لوحة_سيارة_مصرية", "egyptian_plate_input", "egyptianPlateInput"),
    ("حقل_نبض_قلب_يدوي", "manual_pulse_input", "manualPulseInput"),
    ("لوحة_ري_حديقة_أسبوعية", "garden_irrigation_board", "gardenIrrigationBoard"),
    ("بطاقة_تتبع_طرد_بريدي_زجاجية", "glass_parcel_tracking_card", "glassParcelTrackingCard"),
    ("بطاقة_موعد_حلاقة_زجاجية", "glass_barber_appointment_card", "glassBarberAppointmentCard"),
    ("بطاقة_حصص_يوغا_شهرية", "yoga_classes_card", "yogaClassesCard"),
    ("سلة_خضار_سوق_أسبوعية", "weekly_market_basket", "weeklyMarketBasket"),
    ("لوحة_محادثة_لغة_يومية", "daily_language_board", "dailyLanguageBoard"),
    ("بطاقة_صيانة_مكيف_موسمية", "ac_maintenance_card", "acMaintenanceCard"),
    ("بطاقة_تخييم_ليلة_زجاجية", "glass_camping_night_card", "glassCampingNightCard"),
    ("لوحة_تدريب_جري_أسبوعية", "weekly_running_board", "weeklyRunningBoard"),
    ("بطاقة_فصول_رواية_شهرية", "novel_chapters_card", "novelChaptersCard"),
]
WAVE_AH_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_AH_CONTAINER[_ar] = f"SahlWaveAH.{_java}"
    WAVE_AH_CONTAINER[_en] = f"SahlWaveAH.{_java}"
ANDROID_AH_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_ah(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات AH."""
    list_checks = {
        "رسم_أعمدة_شريط_خطأ": validate_error_bars,
        "error_bar_chart": validate_error_bars,
        "رسم_مصفوفة_فقاعات": validate_bubbles,
        "bubble_matrix_chart": validate_bubbles,
        "رسم_مثلث_نسب": validate_ternary,
        "ternary_ratio_chart": validate_ternary,
        "رسم_مجرى_طبقات": validate_stream,
        "stream_layers_chart": validate_stream,
        "لوحة_ري_حديقة_أسبوعية": validate_irrigation,
        "garden_irrigation_board": validate_irrigation,
        "سلة_خضار_سوق_أسبوعية": validate_basket,
        "weekly_market_basket": validate_basket,
        "لوحة_محادثة_لغة_يومية": validate_language,
        "daily_language_board": validate_language,
        "لوحة_تدريب_جري_أسبوعية": validate_running,
        "weekly_running_board": validate_running,
    }
    option_checks = {
        "منتقي_سماكة_حدود_واجهة": lambda v: border_width_dp(v) >= 0,
        "border_width_picker": lambda v: border_width_dp(v) >= 0,
        "منتقي_حشو_بطاقة_داخلي": lambda v: card_padding_dp(v) >= 0,
        "card_padding_picker": lambda v: card_padding_dp(v) >= 0,
        "منتقي_نمط_فاصل_قائمة": lambda v: divider_style_dp(v) >= 0,
        "list_divider_picker": lambda v: divider_style_dp(v) >= 0,
        "منتقي_عتامة_بطاقة_زجاجية":
            lambda v: glass_opacity_percent(v) >= 0,
        "glass_opacity_picker":
            lambda v: glass_opacity_percent(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_تتبع_طرد_بريدي_زجاجية",
          "glass_parcel_tracking_card"), 2,
         lambda v: 0 <= v <= 4, "مرحلة الطرد لازم 0..4"),
        (("بطاقة_حصص_يوغا_شهرية", "yoga_classes_card"), 1,
         lambda v: v > 0, "حصص اليوغا لازم تكون موجبة"),
        (("بطاقة_صيانة_مكيف_موسمية", "ac_maintenance_card"), 2,
         lambda v: v > 0, "شهور صيانة المكيف لازم تكون موجبة"),
        (("بطاقة_تخييم_ليلة_زجاجية", "glass_camping_night_card"), 1,
         lambda v: 1 <= v <= 30, "ليالي التخييم لازم 1..30"),
        (("بطاقة_فصول_رواية_شهرية", "novel_chapters_card"), 1,
         lambda v: v > 0, "فصول الرواية لازم تكون موجبة"),
    ]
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
                if name in ("حقل_لوحة_سيارة_مصرية",
                            "egyptian_plate_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_egyptian_plate(lit):
                        errors.append(SahlError(
                            f"حقل_لوحة_سيارة_مصرية لوحة مش صالحة «{lit}»",
                            node[3]))
                if name in ("حقل_نبض_قلب_يدوي",
                            "manual_pulse_input") \
                        and len(args) > 1:
                    bpm = _literal(args[1])
                    if isinstance(bpm, (int, float)) \
                            and not 30 <= bpm <= 220:
                        errors.append(SahlError(
                            "نبض القلب اليدوي لازم 30..220", node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_ah_builtins(out=None, call_value=None):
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
        h = {"__uiAH": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiAH") in kinds:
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

    # ---------- رسوم ولوحات قائمة ----------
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
            out_value = copy_value(h["value"])
            fire(h, out_value, line)
            return out_value
        return fn

    def metric_max(kind, name, key):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return dict(max(h["value"], key=lambda x: _num(x[key])))
        return fn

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

    def board_toggle(kind, name, label):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            idx = index_of([x["اسم"] for x in h["items"]], a[1],
                           line, label)
            h["items"][idx]["تم"] = not h["items"][idx]["تم"]
            out_value = [dict(x) for x in h["items"]]
            fire(h, out_value, line)
            return out_value
        return fn

    def b_irrigation_done(a, line):
        arity(a, 2, 2, "أكمل_ري_حديقة", line)
        h = as_handle(a[0], ("لوحة_ري_حديقة_أسبوعية",),
                      "أكمل_ري_حديقة", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "بند ري")
        item = h["items"][idx]
        if item["مر_أيام"] != 0:
            item["مر_أيام"] = 0
            item["مستحق"] = False
            item["باقي_أيام"] = item["كل_أيام"]
            fire(h, [dict(x) for x in h["items"]], line)
        return [dict(x) for x in h["items"]]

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
            value = normalize(a[1])
            if value is None:
                raise SahlError(
                    f"{name} اختيار مش معروف «{_text(a[1])}»", line)
            return set_value(h, "value", value, line)
        return fn

    def norm_table(table):
        def norm(v):
            name = _text(v).strip()
            return name if _table(table, name) >= 0 else None
        return norm

    def b_plate(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_لوحة_سيارة_مصرية", line)
        raw = a[1] if len(a) > 1 else "س ص ع 1234"
        value = normalize_egyptian_plate(raw)
        if not value:
            raise SahlError(
                f"حقل_لوحة_سيارة_مصرية قيمة مش صالحة «{_text(raw)}»",
                line)
        show(f"[حقل لوحة سيارة مصرية: {_text(a[0])}]")
        return handle("حقل_لوحة_سيارة_مصرية", title=_text(a[0]),
                      value=value, __cb=cb)

    def b_plate_set(a, line):
        arity(a, 2, 2, "عين_لوحة_سيارة", line)
        h = as_handle(a[0], ("حقل_لوحة_سيارة_مصرية",),
                      "عين_لوحة_سيارة", line)
        value = normalize_egyptian_plate(a[1])
        if not value:
            raise SahlError(
                f"عين_لوحة_سيارة قيمة مش صالحة «{_text(a[1])}»",
                line)
        return set_value(h, "value", value, line)

    def parse_pulse(value, line):
        bpm = int(_num(value))
        if not 30 <= bpm <= 220:
            raise SahlError("نبض القلب اليدوي لازم 30..220", line)
        return bpm

    def pulse_value(h):
        return {"نبض": h["bpm"],
                "منطقة": pulse_zone_label(h["bpm"]),
                "زمن_نبضة": pulse_beat_seconds(h["bpm"])}

    def b_pulse(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_نبض_قلب_يدوي", line)
        bpm = parse_pulse(a[1] if len(a) > 1 else 72, line)
        show(f"[حقل نبض قلب يدوي: {_text(a[0])}]")
        return handle("حقل_نبض_قلب_يدوي", title=_text(a[0]),
                      bpm=bpm, __cb=cb)

    def b_pulse_set(a, line):
        arity(a, 2, 2, "عين_نبض_قلب", line)
        h = as_handle(a[0], ("حقل_نبض_قلب_يدوي",),
                      "عين_نبض_قلب", line)
        bpm = parse_pulse(a[1], line)
        if h["bpm"] != bpm:
            h["bpm"] = bpm
            fire(h, pulse_value(h), line)
        return pulse_value(h)

    # ---------- بطاقات ----------
    def parcel_value(h):
        return {"اسم": h["name"], "كود": h["code"],
                "مرحلة": h["stage"],
                "اسم_مرحلة": parcel_stage_name(h["stage"]),
                "نسبة": parcel_progress_percent(h["stage"]),
                "باقي_أيام": h["days"], "صورة": h["image"]}

    def b_parcel(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 5, "بطاقة_تتبع_طرد_بريدي_زجاجية", line)
        stage, days = int(_num(a[2])), int(_num(a[3])) \
            if len(a) > 3 else 0
        if not 0 <= stage <= 4:
            raise SahlError("مرحلة الطرد لازم 0..4", line)
        if days < 0:
            raise SahlError(
                "أيام الطرد الباقية ماينفعش تكون سالبة", line)
        show(f"[بطاقة تتبع طرد بريدي زجاجية: {_text(a[0])}]")
        return handle("بطاقة_تتبع_طرد_بريدي_زجاجية",
                      name=_text(a[0]), code=_text(a[1]),
                      stage=stage, days=days,
                      image=_text(a[4]) if len(a) > 4 else "",
                      __cb=cb)

    def b_parcel_advance(a, line):
        arity(a, 1, 1, "تقدم_مرحلة_طرد", line)
        h = as_handle(a[0], ("بطاقة_تتبع_طرد_بريدي_زجاجية",),
                      "تقدم_مرحلة_طرد", line)
        if h["stage"] >= 4:
            raise SahlError("الطرد وصل آخر مرحلة", line)
        h["stage"] += 1
        if h["days"] > 0:
            h["days"] -= 1
        fire(h, parcel_value(h), line)
        return parcel_value(h)

    def barber_value(h):
        return {"اسم": h["name"], "خدمة": h["service"],
                "سعر": h["price"], "دقائق": h["minutes"],
                "مدة": barber_duration_text(h["minutes"]),
                "إكرامية": h["tip"],
                "إجمالي": barber_total_with_tip(
                    h["price"], h["tip"]),
                "صورة": h["image"], "مؤكد": h["confirmed"]}

    def b_barber(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 6, "بطاقة_موعد_حلاقة_زجاجية", line)
        price, minutes = _num(a[2]), int(_num(a[3]))
        tip = _num(a[4]) if len(a) > 4 else 0
        if price < 0:
            raise SahlError(
                "سعر الحلاقة ماينفعش يكون سالباً", line)
        if not 5 <= minutes <= 240:
            raise SahlError("مدة الحلاقة لازم 5..240 دقيقة", line)
        if not 0 <= tip <= 100:
            raise SahlError("إكرامية الحلاقة لازم 0..100٪", line)
        show(f"[بطاقة موعد حلاقة زجاجية: {_text(a[0])}]")
        return handle("بطاقة_موعد_حلاقة_زجاجية",
                      name=_text(a[0]), service=_text(a[1]),
                      price=_norm(price), minutes=minutes,
                      tip=_norm(tip),
                      image=_text(a[5]) if len(a) > 5 else "",
                      confirmed=False, __cb=cb)

    def toggle_card(kind, name, key):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            h[key] = not h[key]
            fire(h, h[key], line)
            return h[key]
        return fn

    def yoga_value(h):
        return {"اسم": h["name"], "حصص": h["total"],
                "حضرت": h["attended"],
                "باقية": yoga_classes_left(
                    h["total"], h["attended"]),
                "سعر": h["price"],
                "سعر_حصة": yoga_class_price(
                    h["price"], h["total"]),
                "نسبة": _percent(h["attended"], h["total"])}

    def b_yoga(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_حصص_يوغا_شهرية", line)
        total, attended = int(_num(a[1])), int(_num(a[2]))
        price = _num(a[3]) if len(a) > 3 else 0
        if total <= 0 or attended < 0 or attended > total:
            raise SahlError("حصص اليوغا مش صالحة", line)
        if price < 0:
            raise SahlError(
                "سعر حصص اليوغا ماينفعش يكون سالباً", line)
        show(f"[بطاقة حصص يوغا شهرية: {_text(a[0])}]")
        return handle("بطاقة_حصص_يوغا_شهرية", name=_text(a[0]),
                      total=total, attended=attended,
                      price=_norm(price), __cb=cb)

    def b_yoga_attend(a, line):
        arity(a, 1, 1, "سجل_حصة_يوغا", line)
        h = as_handle(a[0], ("بطاقة_حصص_يوغا_شهرية",),
                      "سجل_حصة_يوغا", line)
        if h["attended"] >= h["total"]:
            raise SahlError("حصص اليوغا خلصت", line)
        h["attended"] += 1
        fire(h, yoga_value(h), line)
        return yoga_value(h)

    def ac_value(h):
        return {"اسم": h["name"], "مر_شهور": h["since"],
                "كل_شهور": h["every"], "تكلفة": h["cost"],
                "باقي_شهور": ac_months_left(
                    h["since"], h["every"]),
                "حالة": ac_maintenance_status(
                    h["since"], h["every"])}

    def b_ac(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_صيانة_مكيف_موسمية", line)
        since, every = int(_num(a[1])), int(_num(a[2]))
        cost = _num(a[3]) if len(a) > 3 else 0
        if since < 0 or every <= 0:
            raise SahlError("شهور صيانة المكيف مش صالحة", line)
        if cost < 0:
            raise SahlError(
                "تكلفة صيانة المكيف ماينفعش تكون سالبة", line)
        show(f"[بطاقة صيانة مكيف موسمية: {_text(a[0])}]")
        return handle("بطاقة_صيانة_مكيف_موسمية",
                      name=_text(a[0]), since=since, every=every,
                      cost=_norm(cost), __cb=cb)

    def b_ac_done(a, line):
        arity(a, 1, 1, "أكمل_صيانة_مكيف", line)
        h = as_handle(a[0], ("بطاقة_صيانة_مكيف_موسمية",),
                      "أكمل_صيانة_مكيف", line)
        if h["since"] != 0:
            h["since"] = 0
            fire(h, ac_value(h), line)
        return ac_value(h)

    def camping_value(h):
        return {"اسم": h["name"], "ليالي": h["nights"],
                "أفراد": h["people"], "سعر_فرد_ليلة": h["cost"],
                "إجمالي": camping_total(
                    h["nights"], h["people"], h["cost"]),
                "للفرد": camping_per_person(
                    h["nights"], h["cost"]),
                "صورة": h["image"], "جاهز": h["ready"]}

    def b_camping(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 5, "بطاقة_تخييم_ليلة_زجاجية", line)
        nights, people = int(_num(a[1])), int(_num(a[2]))
        cost = _num(a[3])
        if not 1 <= nights <= 30:
            raise SahlError("ليالي التخييم لازم 1..30", line)
        if not 1 <= people <= 50:
            raise SahlError("أفراد التخييم لازم 1..50", line)
        if cost < 0:
            raise SahlError(
                "تكلفة التخييم ماينفعش تكون سالبة", line)
        show(f"[بطاقة تخييم ليلة زجاجية: {_text(a[0])}]")
        return handle("بطاقة_تخييم_ليلة_زجاجية",
                      name=_text(a[0]), nights=nights,
                      people=people, cost=_norm(cost),
                      image=_text(a[4]) if len(a) > 4 else "",
                      ready=False, __cb=cb)

    def novel_value(h):
        return {"اسم": h["name"], "فصول": h["total"],
                "قرأت": h["read"],
                "باقية": max(0, h["total"] - h["read"]),
                "صفحات_فصل": h["pages"],
                "صفحات_باقية": novel_pages_left(
                    h["total"], h["read"], h["pages"]),
                "نسبة": novel_chapters_percent(
                    h["read"], h["total"])}

    def b_novel(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_فصول_رواية_شهرية", line)
        total, read = int(_num(a[1])), int(_num(a[2]))
        pages = int(_num(a[3])) if len(a) > 3 else 12
        if total <= 0 or read < 0 or read > total:
            raise SahlError("فصول الرواية مش صالحة", line)
        if pages <= 0:
            raise SahlError(
                "صفحات فصل الرواية لازم تكون موجبة", line)
        show(f"[بطاقة فصول رواية شهرية: {_text(a[0])}]")
        return handle("بطاقة_فصول_رواية_شهرية",
                      name=_text(a[0]), total=total, read=read,
                      pages=pages, __cb=cb)

    def b_novel_read(a, line):
        arity(a, 1, 2, "اقرأ_فصل_رواية", line)
        h = as_handle(a[0], ("بطاقة_فصول_رواية_شهرية",),
                      "اقرأ_فصل_رواية", line)
        amount = int(_num(a[1])) if len(a) > 1 else 1
        if amount <= 0:
            raise SahlError(
                "فصول الرواية المقروءة لازم تكون موجبة", line)
        new = min(h["total"], h["read"] + amount)
        if new != h["read"]:
            h["read"] = new
            fire(h, novel_value(h), line)
        return novel_value(h)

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
        "رسم_أعمدة_شريط_خطأ": chart(
            "رسم_أعمدة_شريط_خطأ", "أعمدة شريط خطأ",
            validate_error_bars),
        "error_bar_chart": chart(
            "رسم_أعمدة_شريط_خطأ", "أعمدة شريط خطأ",
            validate_error_bars),
        "رسم_مصفوفة_فقاعات": chart(
            "رسم_مصفوفة_فقاعات", "مصفوفة فقاعات",
            validate_bubbles),
        "bubble_matrix_chart": chart(
            "رسم_مصفوفة_فقاعات", "مصفوفة فقاعات",
            validate_bubbles),
        "رسم_مثلث_نسب": chart(
            "رسم_مثلث_نسب", "مثلث نسب", validate_ternary),
        "ternary_ratio_chart": chart(
            "رسم_مثلث_نسب", "مثلث نسب", validate_ternary),
        "رسم_مجرى_طبقات": chart(
            "رسم_مجرى_طبقات", "مجرى طبقات", validate_stream),
        "stream_layers_chart": chart(
            "رسم_مجرى_طبقات", "مجرى طبقات", validate_stream),
        "منتقي_سماكة_حدود_واجهة": option_picker(
            "منتقي_سماكة_حدود_واجهة",
            [n for n, _v in BORDER_WIDTHS], "عادية",
            norm_table(BORDER_WIDTHS), "منتقي سماكة حدود"),
        "border_width_picker": option_picker(
            "منتقي_سماكة_حدود_واجهة",
            [n for n, _v in BORDER_WIDTHS], "عادية",
            norm_table(BORDER_WIDTHS), "منتقي سماكة حدود"),
        "منتقي_حشو_بطاقة_داخلي": option_picker(
            "منتقي_حشو_بطاقة_داخلي",
            [n for n, _v in CARD_PADDINGS], "متوازن",
            norm_table(CARD_PADDINGS), "منتقي حشو بطاقة"),
        "card_padding_picker": option_picker(
            "منتقي_حشو_بطاقة_داخلي",
            [n for n, _v in CARD_PADDINGS], "متوازن",
            norm_table(CARD_PADDINGS), "منتقي حشو بطاقة"),
        "منتقي_نمط_فاصل_قائمة": option_picker(
            "منتقي_نمط_فاصل_قائمة",
            [n for n, _v in DIVIDER_STYLES], "خط_رفيع",
            norm_table(DIVIDER_STYLES), "منتقي نمط فاصل"),
        "list_divider_picker": option_picker(
            "منتقي_نمط_فاصل_قائمة",
            [n for n, _v in DIVIDER_STYLES], "خط_رفيع",
            norm_table(DIVIDER_STYLES), "منتقي نمط فاصل"),
        "منتقي_عتامة_بطاقة_زجاجية": option_picker(
            "منتقي_عتامة_بطاقة_زجاجية",
            [n for n, _v in GLASS_OPACITIES], "متوازنة",
            norm_table(GLASS_OPACITIES), "منتقي عتامة زجاج"),
        "glass_opacity_picker": option_picker(
            "منتقي_عتامة_بطاقة_زجاجية",
            [n for n, _v in GLASS_OPACITIES], "متوازنة",
            norm_table(GLASS_OPACITIES), "منتقي عتامة زجاج"),
        "حقل_لوحة_سيارة_مصرية": b_plate,
        "egyptian_plate_input": b_plate,
        "حقل_نبض_قلب_يدوي": b_pulse,
        "manual_pulse_input": b_pulse,
        "لوحة_ري_حديقة_أسبوعية": board(
            "لوحة_ري_حديقة_أسبوعية", "لوحة ري حديقة",
            validate_irrigation),
        "garden_irrigation_board": board(
            "لوحة_ري_حديقة_أسبوعية", "لوحة ري حديقة",
            validate_irrigation),
        "بطاقة_تتبع_طرد_بريدي_زجاجية": b_parcel,
        "glass_parcel_tracking_card": b_parcel,
        "بطاقة_موعد_حلاقة_زجاجية": b_barber,
        "glass_barber_appointment_card": b_barber,
        "بطاقة_حصص_يوغا_شهرية": b_yoga,
        "yoga_classes_card": b_yoga,
        "سلة_خضار_سوق_أسبوعية": board(
            "سلة_خضار_سوق_أسبوعية", "سلة خضار سوق",
            validate_basket),
        "weekly_market_basket": board(
            "سلة_خضار_سوق_أسبوعية", "سلة خضار سوق",
            validate_basket),
        "لوحة_محادثة_لغة_يومية": board(
            "لوحة_محادثة_لغة_يومية", "لوحة محادثة لغة",
            validate_language),
        "daily_language_board": board(
            "لوحة_محادثة_لغة_يومية", "لوحة محادثة لغة",
            validate_language),
        "بطاقة_صيانة_مكيف_موسمية": b_ac,
        "ac_maintenance_card": b_ac,
        "بطاقة_تخييم_ليلة_زجاجية": b_camping,
        "glass_camping_night_card": b_camping,
        "لوحة_تدريب_جري_أسبوعية": board(
            "لوحة_تدريب_جري_أسبوعية", "لوحة تدريب جري",
            validate_running),
        "weekly_running_board": board(
            "لوحة_تدريب_جري_أسبوعية", "لوحة تدريب جري",
            validate_running),
        "بطاقة_فصول_رواية_شهرية": b_novel,
        "novel_chapters_card": b_novel,
        "قيمة_أعمدة_شريط_خطأ": chart_value(
            "رسم_أعمدة_شريط_خطأ", "قيمة_أعمدة_شريط_خطأ"),
        "حدث_أعمدة_شريط_خطأ": chart_update(
            "رسم_أعمدة_شريط_خطأ", "حدث_أعمدة_شريط_خطأ",
            validate_error_bars),
        "أوسع_مدى_خطأ": metric_max(
            "رسم_أعمدة_شريط_خطأ", "أوسع_مدى_خطأ", "مدى"),
        "قيمة_مصفوفة_فقاعات": chart_value(
            "رسم_مصفوفة_فقاعات", "قيمة_مصفوفة_فقاعات"),
        "حدث_مصفوفة_فقاعات": chart_update(
            "رسم_مصفوفة_فقاعات", "حدث_مصفوفة_فقاعات",
            validate_bubbles),
        "أكبر_فقاعة_مصفوفة": metric_max(
            "رسم_مصفوفة_فقاعات", "أكبر_فقاعة_مصفوفة", "حجم"),
        "قيمة_مثلث_نسب": chart_value(
            "رسم_مثلث_نسب", "قيمة_مثلث_نسب"),
        "حدث_مثلث_نسب": chart_update(
            "رسم_مثلث_نسب", "حدث_مثلث_نسب", validate_ternary),
        "مهيمن_مثلث_نسب": metric_max(
            "رسم_مثلث_نسب", "مهيمن_مثلث_نسب", "هيمنة"),
        "قيمة_مجرى_طبقات": chart_value(
            "رسم_مجرى_طبقات", "قيمة_مجرى_طبقات"),
        "حدث_مجرى_طبقات": chart_update(
            "رسم_مجرى_طبقات", "حدث_مجرى_طبقات",
            validate_stream),
        "أسمك_طبقة_مجرى": metric_max(
            "رسم_مجرى_طبقات", "أسمك_طبقة_مجرى", "مجموع"),
        "قيمة_سماكة_حدود": getter(
            "منتقي_سماكة_حدود_واجهة", "قيمة_سماكة_حدود"),
        "عين_سماكة_حدود": option_set(
            "منتقي_سماكة_حدود_واجهة", "عين_سماكة_حدود",
            norm_table(BORDER_WIDTHS)),
        "سماكة_حدود_منتقي": lambda a, line: border_width_dp(
            getter("منتقي_سماكة_حدود_واجهة",
                   "سماكة_حدود_منتقي")(a, line)),
        "قيمة_حشو_بطاقة": getter(
            "منتقي_حشو_بطاقة_داخلي", "قيمة_حشو_بطاقة"),
        "عين_حشو_بطاقة": option_set(
            "منتقي_حشو_بطاقة_داخلي", "عين_حشو_بطاقة",
            norm_table(CARD_PADDINGS)),
        "حشو_بطاقة_منتقي": lambda a, line: card_padding_dp(
            getter("منتقي_حشو_بطاقة_داخلي",
                   "حشو_بطاقة_منتقي")(a, line)),
        "قيمة_نمط_فاصل": getter(
            "منتقي_نمط_فاصل_قائمة", "قيمة_نمط_فاصل"),
        "عين_نمط_فاصل": option_set(
            "منتقي_نمط_فاصل_قائمة", "عين_نمط_فاصل",
            norm_table(DIVIDER_STYLES)),
        "مقاس_فاصل_منتقي": lambda a, line: divider_style_dp(
            getter("منتقي_نمط_فاصل_قائمة",
                   "مقاس_فاصل_منتقي")(a, line)),
        "قيمة_عتامة_زجاج": getter(
            "منتقي_عتامة_بطاقة_زجاجية", "قيمة_عتامة_زجاج"),
        "عين_عتامة_زجاج": option_set(
            "منتقي_عتامة_بطاقة_زجاجية", "عين_عتامة_زجاج",
            norm_table(GLASS_OPACITIES)),
        "نسبة_عتامة_منتقي": lambda a, line: glass_opacity_percent(
            getter("منتقي_عتامة_بطاقة_زجاجية",
                   "نسبة_عتامة_منتقي")(a, line)),
        "قيمة_لوحة_سيارة": getter(
            "حقل_لوحة_سيارة_مصرية", "قيمة_لوحة_سيارة"),
        "عين_لوحة_سيارة": b_plate_set,
        "هل_لوحة_سيارة_صحيحة": lambda a, line:
            is_valid_egyptian_plate(getter(
                "حقل_لوحة_سيارة_مصرية",
                "هل_لوحة_سيارة_صحيحة")(a, line)),
        "قيمة_نبض_قلب": value_of(
            "حقل_نبض_قلب_يدوي", "قيمة_نبض_قلب", pulse_value),
        "عين_نبض_قلب": b_pulse_set,
        "منطقة_نبض_حقل": lambda a, line: value_of(
            "حقل_نبض_قلب_يدوي", "منطقة_نبض_حقل",
            pulse_value)(a, line)["منطقة"],
        "قيمة_ري_حديقة": board_value(
            "لوحة_ري_حديقة_أسبوعية", "قيمة_ري_حديقة"),
        "أكمل_ري_حديقة": b_irrigation_done,
        "لترات_ري_لوحة": lambda a, line: irrigation_due_liters(
            board_value("لوحة_ري_حديقة_أسبوعية",
                        "لترات_ري_لوحة")(a, line)),
        "قيمة_تتبع_طرد": value_of(
            "بطاقة_تتبع_طرد_بريدي_زجاجية", "قيمة_تتبع_طرد",
            parcel_value),
        "تقدم_مرحلة_طرد": b_parcel_advance,
        "مرحلة_طرد_بطاقة": lambda a, line: value_of(
            "بطاقة_تتبع_طرد_بريدي_زجاجية", "مرحلة_طرد_بطاقة",
            parcel_value)(a, line)["اسم_مرحلة"],
        "قيمة_موعد_حلاقة": value_of(
            "بطاقة_موعد_حلاقة_زجاجية", "قيمة_موعد_حلاقة",
            barber_value),
        "بدل_تأكيد_حلاقة": toggle_card(
            "بطاقة_موعد_حلاقة_زجاجية", "بدل_تأكيد_حلاقة",
            "confirmed"),
        "إجمالي_حلاقة_بطاقة": lambda a, line: value_of(
            "بطاقة_موعد_حلاقة_زجاجية", "إجمالي_حلاقة_بطاقة",
            barber_value)(a, line)["إجمالي"],
        "قيمة_حصص_يوغا": value_of(
            "بطاقة_حصص_يوغا_شهرية", "قيمة_حصص_يوغا", yoga_value),
        "سجل_حصة_يوغا": b_yoga_attend,
        "حصص_يوغا_بطاقة": lambda a, line: value_of(
            "بطاقة_حصص_يوغا_شهرية", "حصص_يوغا_بطاقة",
            yoga_value)(a, line)["باقية"],
        "قيمة_سلة_خضار": board_value(
            "سلة_خضار_سوق_أسبوعية", "قيمة_سلة_خضار"),
        "بدل_تم_خضار": board_toggle(
            "سلة_خضار_سوق_أسبوعية", "بدل_تم_خضار", "صنف خضار"),
        "إجمالي_سلة_بطاقة": lambda a, line: market_basket_total(
            board_value("سلة_خضار_سوق_أسبوعية",
                        "إجمالي_سلة_بطاقة")(a, line)),
        "قيمة_محادثة_لغة": board_value(
            "لوحة_محادثة_لغة_يومية", "قيمة_محادثة_لغة"),
        "بدل_تم_محادثة_لغة": board_toggle(
            "لوحة_محادثة_لغة_يومية", "بدل_تم_محادثة_لغة",
            "عبارة لغة"),
        "دقائق_محادثة_لوحة": lambda a, line: language_minutes_done(
            board_value("لوحة_محادثة_لغة_يومية",
                        "دقائق_محادثة_لوحة")(a, line)),
        "قيمة_صيانة_مكيف": value_of(
            "بطاقة_صيانة_مكيف_موسمية", "قيمة_صيانة_مكيف",
            ac_value),
        "أكمل_صيانة_مكيف": b_ac_done,
        "باقي_شهور_مكيف": lambda a, line: value_of(
            "بطاقة_صيانة_مكيف_موسمية", "باقي_شهور_مكيف",
            ac_value)(a, line)["باقي_شهور"],
        "قيمة_تخييم_ليلة": value_of(
            "بطاقة_تخييم_ليلة_زجاجية", "قيمة_تخييم_ليلة",
            camping_value),
        "بدل_جاهزية_تخييم": toggle_card(
            "بطاقة_تخييم_ليلة_زجاجية", "بدل_جاهزية_تخييم",
            "ready"),
        "إجمالي_تخييم_بطاقة": lambda a, line: value_of(
            "بطاقة_تخييم_ليلة_زجاجية", "إجمالي_تخييم_بطاقة",
            camping_value)(a, line)["إجمالي"],
        "قيمة_تدريب_جري": board_value(
            "لوحة_تدريب_جري_أسبوعية", "قيمة_تدريب_جري"),
        "بدل_تم_جري": board_toggle(
            "لوحة_تدريب_جري_أسبوعية", "بدل_تم_جري", "يوم جري"),
        "كيلومترات_جري_لوحة": lambda a, line: _round2(sum(
            _num(x["كيلومترات"]) for x in board_value(
                "لوحة_تدريب_جري_أسبوعية",
                "كيلومترات_جري_لوحة")(a, line) if x["تم"])),
        "قيمة_فصول_رواية": value_of(
            "بطاقة_فصول_رواية_شهرية", "قيمة_فصول_رواية",
            novel_value),
        "اقرأ_فصل_رواية": b_novel_read,
        "فصول_رواية_باقية_بطاقة": lambda a, line: value_of(
            "بطاقة_فصول_رواية_شهرية",
            "فصول_رواية_باقية_بطاقة", novel_value)(a, line)["باقية"],
        "مدى_خطأ_قياس": pure(error_range, 2, 2, "مدى_خطأ_قياس"),
        "نسبة_خطأ_قياس": pure(
            measurement_error_percent, 2, 2, "نسبة_خطأ_قياس"),
        "نصف_قطر_فقاعة": pure(bubble_radius, 2, 2, "نصف_قطر_فقاعة"),
        "أسماء_فقاعات_مرتبة": pure(
            bubble_names_sorted, 1, 1, "أسماء_فقاعات_مرتبة"),
        "نسب_مثلث_ثلاثية": pure(
            ternary_percents, 3, 3, "نسب_مثلث_ثلاثية"),
        "نقطة_مثلث_نسب": pure(ternary_point, 3, 3, "نقطة_مثلث_نسب"),
        "مجاميع_طبقات_مجرى": pure(
            stream_totals, 1, 1, "مجاميع_طبقات_مجرى"),
        "ذروة_طبقة_مجرى": pure(stream_peak, 1, 1, "ذروة_طبقة_مجرى"),
        "سماكة_حدود_قيمة": pure(
            border_width_dp, 1, 1, "سماكة_حدود_قيمة"),
        "حشو_بطاقة_قيمة": pure(
            card_padding_dp, 1, 1, "حشو_بطاقة_قيمة"),
        "مقاس_فاصل_قائمة": pure(
            divider_style_dp, 1, 1, "مقاس_فاصل_قائمة"),
        "عتامة_زجاج_قيمة": pure(
            glass_opacity_percent, 1, 1, "عتامة_زجاج_قيمة"),
        "نظف_لوحة_سيارة_مصرية": pure(
            normalize_egyptian_plate, 1, 1,
            "نظف_لوحة_سيارة_مصرية"),
        "هل_لوحة_سيارة_مصرية": pure(
            is_valid_egyptian_plate, 1, 1, "هل_لوحة_سيارة_مصرية"),
        "منطقة_نبض_قلب": pure(pulse_zone_label, 1, 1, "منطقة_نبض_قلب"),
        "زمن_نبضة_واحدة": pure(
            pulse_beat_seconds, 1, 1, "زمن_نبضة_واحدة"),
        "ري_حديقة_مستحق_عدد": pure(
            irrigation_due_count, 1, 1, "ري_حديقة_مستحق_عدد"),
        "لترات_ري_مستحقة": pure(
            irrigation_due_liters, 1, 1, "لترات_ري_مستحقة"),
        "اسم_مرحلة_طرد": pure(parcel_stage_name, 1, 1, "اسم_مرحلة_طرد"),
        "نسبة_تقدم_طرد": pure(
            parcel_progress_percent, 1, 1, "نسبة_تقدم_طرد"),
        "إجمالي_حلاقة_بإكرامية": pure(
            barber_total_with_tip, 2, 2, "إجمالي_حلاقة_بإكرامية"),
        "مدة_حلاقة_نص": pure(
            barber_duration_text, 1, 1, "مدة_حلاقة_نص"),
        "حصص_يوغا_باقية_عدد": pure(
            yoga_classes_left, 2, 2, "حصص_يوغا_باقية_عدد"),
        "سعر_حصة_يوغا": pure(yoga_class_price, 2, 2, "سعر_حصة_يوغا"),
        "إجمالي_سلة_خضار_قائمة": pure(
            market_basket_total, 1, 1, "إجمالي_سلة_خضار_قائمة"),
        "وزن_سلة_خضار": pure(
            market_basket_weight, 1, 1, "وزن_سلة_خضار"),
        "دقائق_محادثة_منجزة": pure(
            language_minutes_done, 1, 1, "دقائق_محادثة_منجزة"),
        "نسبة_محادثة_لغة": pure(
            language_conversation_percent, 1, 1, "نسبة_محادثة_لغة"),
        "باقي_شهور_صيانة_مكيف": pure(
            ac_months_left, 2, 2, "باقي_شهور_صيانة_مكيف"),
        "حالة_صيانة_مكيف": pure(
            ac_maintenance_status, 2, 2, "حالة_صيانة_مكيف"),
        "إجمالي_تخييم_ليلة": pure(camping_total, 3, 3, "إجمالي_تخييم_ليلة"),
        "تكلفة_فرد_تخييم": pure(
            camping_per_person, 2, 2, "تكلفة_فرد_تخييم"),
        "كيلومترات_جري_كلية": pure(
            running_total_km, 1, 1, "كيلومترات_جري_كلية"),
        "أطول_جري_أسبوعي": pure(
            running_longest_km, 1, 1, "أطول_جري_أسبوعي"),
        "نسبة_فصول_رواية": pure(
            novel_chapters_percent, 2, 2, "نسبة_فصول_رواية"),
        "صفحات_رواية_باقية": pure(
            novel_pages_left, 3, 3, "صفحات_رواية_باقية"),
        "مكونات_أندرويد_أه": pure(
            lambda: list(ANDROID_AH_COMPONENTS), 0, 0,
            "مكونات_أندرويد_أه"),
    }
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
