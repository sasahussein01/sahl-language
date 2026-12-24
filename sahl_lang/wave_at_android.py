"""موجة AT — أندرويد وتصميم: تذبذب حول متوسط ونطاق قيم
حالي ومسار ترتيب تنافسي وفجوة عرض وطلب (Canvas)،
منتقيات سماكة حدود وحجم أيقونة قائمة وعرض حوار وارتفاع
صف قائمة، حقلا رقم مقعد شكلي ووزن حقيبة يدوي، وبطاقات
ولوحات زجاجية (يوغا/شنطة سفر/تأجير كاميرا/خزانة ملابس/
خط عربي/مكونات مطبخ/مسبح/تمارين منزلية/ورشة خزف/كتب
رف/رحلة نيلية/عدة تخييم/نادي تنس/صيانة أجهزة منزلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveAT.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش اشتراك
يوغا أو مسبح أو تنس ولا تأجير كاميرا ولا حجز ورشة خزف
ولا رحلة نيلية ولا خدمة صيانة حقيقية. المنتقيات قيم
معلنة تطبقها على مكوناتك، ورقم المقعد تنسيق شكلي مش
حجز ولا تحقق من شركة، ووصف وزن الحقيبة من رقم مدخل
يدوياً وحد معلن 23 كجم للمقارنة بس، مش ميزان ولا قاعدة
شركة طيران. الزجاج تدرج شفاف بلمعة وحدود، والضبابية
الخلفية الحقيقية في زجاج_سائل (موجة 13) على API 31+.
لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي؛
الإثبات بناء APK واختبارات مفسر وتطابق Java على JVM فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_AT_ARITY", "WAVE_AT_CONTAINER", "check_wave_at",
           "make_wave_at_builtins", "deviation_mean",
           "deviation_from_mean_value", "deviation_side", "range_width",
           "range_position", "range_state", "rank_change",
           "rank_direction", "rank_progress_percent",
           "supply_gap", "supply_coverage", "supply_state",
           "border_thickness_dp", "menu_icon_dp",
           "dialog_width_dp", "list_row_dp", "normalize_seat",
           "is_valid_seat", "seat_row", "bag_weight_label",
           "bag_weight_left", "yoga_left", "yoga_price",
           "suitcase_missing", "suitcase_percent", "camera_total",
           "camera_share", "wardrobe_left", "wardrobe_percent",
           "calligraphy_left", "calligraphy_price",
           "kitchen_missing", "kitchen_percent", "pool_left",
           "pool_price", "workout_left", "workout_percent",
           "pottery_total", "pottery_balance", "bookshelf_left",
           "bookshelf_percent", "nile_total", "nile_share",
           "camping_missing", "camping_percent", "tennis_left",
           "tennis_price", "appliance_overdue", "appliance_next",
           "validate_deviation", "validate_range",
           "validate_rank", "validate_supply",
           "validate_suitcase", "validate_wardrobe",
           "validate_kitchen", "validate_workout",
           "validate_bookshelf", "validate_camping",
           "validate_appliance", "ANDROID_AT_COMPONENTS",
           "BORDER_THICKNESSES", "MENU_ICON_SIZES",
           "DIALOG_WIDTHS", "LIST_ROW_HEIGHTS"]

BORDER_THICKNESSES = [("رفيعة", 1), ("متوازنة", 2),
                      ("واضحة", 3), ("سميكة", 4)]
MENU_ICON_SIZES = [("صغيرة", 20), ("متوازنة", 24),
                   ("كبيرة", 28), ("ضخمة", 32)]
DIALOG_WIDTHS = [("ضيق", 280), ("متوازن", 320),
                 ("واسع", 360), ("فسيح", 400)]
LIST_ROW_HEIGHTS = [("مدمج", 48), ("متوازن", 56),
                    ("مريح", 64), ("واسع", 72)]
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
    # تقريب نصف لأعلى حتى للسالب: floor(x*10+0.5) زي Java بالحرف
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


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def deviation_mean(items):
    rows = _named_rows(items, [("قيمة", "value", 0)])
    if not rows:
        return 0
    return _round2(sum(_num(r["قيمة"]) for r in rows) / len(rows))


def deviation_from_mean(value, mean):
    return _round2(_num(value) - _num(mean))


def deviation_side(value, mean):
    if _num(value) > _num(mean):
        return "فوق"
    if _num(value) < _num(mean):
        return "تحت"
    return "عند"


def range_width(minimum, maximum):
    return _round2(max(0.0, _num(maximum) - _num(minimum)))


def range_position(current, minimum, maximum):
    """موضع الحالي داخل النطاق بالنسبة؛ مقصوص 0..100."""
    width = _num(maximum) - _num(minimum)
    if width <= 0:
        return 0
    return _round1(max(0.0, min(1.0, (_num(current)
                   - _num(minimum)) / width)) * 100)


def range_state(current, minimum, maximum):
    if _num(current) < _num(minimum):
        return "تحت"
    if _num(current) > _num(maximum):
        return "فوق"
    return "داخل"


def rank_change(previous, current):
    """موجب يعني تقدم (رقم ترتيب أصغر أحسن)."""
    return int(_num(previous)) - int(_num(current))


def rank_direction(previous, current):
    change = rank_change(previous, current)
    if change > 0:
        return "تحسن"
    if change < 0:
        return "تراجع"
    return "ثبات"


def rank_progress_percent(previous, current):
    if _num(previous) <= 0:
        return 0
    return _round1(rank_change(previous, current)
                   / _num(previous) * 100)


def supply_gap(supply, demand):
    return _round2(max(0.0, _num(supply)) - max(0.0, _num(demand)))


def supply_coverage(supply, demand):
    """نسبة تغطية العرض للطلب؛ ممكن تعدي 100."""
    if _num(demand) <= 0:
        return 100 if _num(supply) > 0 else 0
    return _round1(max(0.0, _num(supply)) / _num(demand) * 100)


def supply_state(supply, demand):
    gap = supply_gap(supply, demand)
    if gap > 0:
        return "فائض"
    if gap < 0:
        return "عجز"
    return "توازن"


def border_thickness_dp(name):
    return _table(BORDER_THICKNESSES, name)


def menu_icon_dp(name):
    return _table(MENU_ICON_SIZES, name)


def dialog_width_dp(name):
    return _table(DIALOG_WIDTHS, name)


def list_row_dp(name):
    return _table(LIST_ROW_HEIGHTS, name)


def normalize_seat(value):
    """رقم مقعد شكلي 12A؛ مش حجز ولا تحقق من شركة."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s_-]+", "", text)
    m = re.fullmatch(r"(\d{1,2})([A-Z])", text)
    if not m:
        m2 = re.fullmatch(r"([A-Z])(\d{1,2})", text)
        if not m2:
            return ""
        row, letter = int(m2.group(2)), m2.group(1)
    else:
        row, letter = int(m.group(1)), m.group(2)
    if row < 1 or row > 99:
        return ""
    return f"{row}{letter}"


def is_valid_seat(value):
    return normalize_seat(value) != ""


def seat_row(value):
    seat = normalize_seat(value)
    return int(seat[:-1]) if seat else -1


def bag_weight_label(kilograms):
    """وصف وزن مدخل يدوياً؛ مش ميزان ولا قاعدة شركة."""
    v = _num(kilograms)
    if v < 0 or v > 50:
        return "غير محسوبة"
    if v <= 7:
        return "خفيفة"
    if v <= 15:
        return "متوسطة"
    if v <= 23:
        return "ثقيلة"
    return "زائدة عن الحد المعلن"


def bag_weight_left(kilograms):
    """الباقي عن حد معلن 23 كجم للمقارنة؛ سالب يعني زائد."""
    return _round1(23 - _num(kilograms))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def yoga_left(total, attended):
    return _session_left(total, attended)


def yoga_price(total_price, total):
    return _session_price(total_price, total)


def camera_total(days, price_per_day, cameras):
    return _round2(max(0.0, _num(days))
                   * max(0.0, _num(price_per_day))
                   * max(0, int(_num(cameras))))


def camera_share(days, price_per_day, cameras):
    if _num(cameras) <= 0:
        return 0
    return _round2(camera_total(days, price_per_day, cameras)
                   / _num(cameras))


def calligraphy_left(total, attended):
    return _session_left(total, attended)


def calligraphy_price(total_price, total):
    return _session_price(total_price, total)


def pool_left(total, used):
    return _session_left(total, used)


def pool_price(total_price, total):
    return _session_price(total_price, total)


def pottery_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def pottery_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, pottery_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def nile_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def nile_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(nile_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def tennis_left(total, played):
    return _session_left(total, played)


def tennis_price(total_price, total):
    return _session_price(total_price, total)


def _left_percent(items, total_field, done_field, en_total, en_done):
    rows = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in rows)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in rows)
    return total - done, _percent(done, total)


def suitcase_missing(items):
    return _left_percent(items, "عدد", "معبأ", "count", "packed")[0]


def suitcase_percent(items):
    return _left_percent(items, "عدد", "معبأ", "count", "packed")[1]


def wardrobe_left(items):
    return _left_percent(items, "قطع", "مرتبة", "pieces", "sorted")[0]


def wardrobe_percent(items):
    return _left_percent(items, "قطع", "مرتبة", "pieces", "sorted")[1]


def kitchen_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def kitchen_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def workout_left(items):
    return _left_percent(items, "جلسات", "أنجز",
                         "sessions", "done")[0]


def workout_percent(items):
    return _left_percent(items, "جلسات", "أنجز",
                         "sessions", "done")[1]


def bookshelf_left(items):
    return _left_percent(items, "كتب", "مرتبة", "books", "sorted")[0]


def bookshelf_percent(items):
    return _left_percent(items, "كتب", "مرتبة", "books", "sorted")[1]


def camping_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def camping_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def appliance_overdue(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in rows
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def appliance_next(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    pending = [int(_num(r["أيام_باقية"])) for r in rows if not r["تم"]]
    return min(pending) if pending else -1


# ---------------- تحقق البيانات ----------------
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


def validate_deviation(value, line=None):
    rows = _named(value, 2, 12, "رسم_تذبذب_حول_متوسط", line,
                  [("قيمة", "value", 0)])
    mean = deviation_mean(rows)
    out = []
    for r in rows:
        v = _num(r["قيمة"])
        dev = deviation_from_mean(v, mean)
        out.append({"اسم": r["اسم"], "قيمة": _norm(v),
                    "متوسط": mean, "انحراف": dev,
                    "نسبة_انحراف": _round1(
                        dev / abs(mean) * 100) if mean else 0,
                    "جهة": deviation_side(v, mean)})
    return out


def validate_range(value, line=None):
    rows = _named(value, 1, 10, "رسم_نطاق_قيم_حالي", line,
                  [("أدنى", "minimum", 0), ("أقصى", "maximum", 100),
                   ("حالي", "current", 50)])
    out = []
    for r in rows:
        lo, hi, cur = (_num(r["أدنى"]), _num(r["أقصى"]),
                       _num(r["حالي"]))
        if hi <= lo:
            raise SahlError(
                "أقصى النطاق لازم أكبر من أدناه", line)
        out.append({"اسم": r["اسم"], "أدنى": _norm(lo),
                    "أقصى": _norm(hi), "حالي": _norm(cur),
                    "عرض": range_width(lo, hi),
                    "موضع": range_position(cur, lo, hi),
                    "حالة": range_state(cur, lo, hi)})
    return out


def validate_rank(value, line=None):
    rows = _named(value, 2, 12, "رسم_مسار_ترتيب_تنافسي", line,
                  [("سابق", "previous", 1), ("حالي", "current", 1)])
    out = []
    for r in rows:
        prev, cur = int(_num(r["سابق"])), int(_num(r["حالي"]))
        if prev <= 0 or cur <= 0:
            raise SahlError(
                "ترتيب المسار التنافسي لازم موجباً", line)
        out.append({"اسم": r["اسم"], "سابق": prev, "حالي": cur,
                    "تغير": rank_change(prev, cur),
                    "اتجاه": rank_direction(prev, cur),
                    "نسبة_تقدم": rank_progress_percent(prev, cur)})
    return out


def validate_supply(value, line=None):
    rows = _named(value, 1, 10, "رسم_فجوة_عرض_طلب", line,
                  [("عرض", "supply", 0), ("طلب", "demand", 0)])
    out = []
    for r in rows:
        supply, demand = _num(r["عرض"]), _num(r["طلب"])
        if supply < 0 or demand < 0:
            raise SahlError(
                "العرض والطلب ماينفعش يكونوا سالبين", line)
        if supply == 0 and demand == 0:
            raise SahlError(
                "عنصر العرض والطلب لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "عرض": _norm(supply),
                    "طلب": _norm(demand),
                    "فجوة": supply_gap(supply, demand),
                    "تغطية": supply_coverage(supply, demand),
                    "حالة": supply_state(supply, demand)})
    return out


def _validate_progress(value, line, label, total_field, done_field,
                       en_total, en_done, default_total, message):
    rows = _named(value, 1, 30, label, line,
                  [(total_field, en_total, default_total),
                   (done_field, en_done, 0)])
    out = []
    for r in rows:
        total = int(_num(r[total_field]))
        done = int(_num(r[done_field]))
        if total <= 0 or done < 0 or done > total:
            raise SahlError(message, line)
        out.append({"اسم": r["اسم"], total_field: total,
                    done_field: done, "باقي": total - done,
                    "نسبة": _percent(done, total)})
    return out


def validate_suitcase(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_شنطة_سفر", "عدد", "معبأ",
        "count", "packed", 5,
        "عدد أغراض الشنطة لازم موجب والمعبأ بين صفر والعدد")


def validate_wardrobe(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_خزانة_ملابس", "قطع", "مرتبة",
        "pieces", "sorted", 20,
        "قطع الخزانة لازم موجبة والمرتبة بين صفر وعددها")


def validate_kitchen(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_مكونات_مطبخ", "عدد", "متوفر",
        "count", "available", 10,
        "عدد مكونات المطبخ لازم موجب والمتوفر بين صفر والعدد")


def validate_workout(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_تمارين_منزلية", "جلسات", "أنجز",
        "sessions", "done", 12,
        "جلسات التمرين لازم موجبة والمنجزة بين صفر وعددها")


def validate_bookshelf(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_كتب_رف", "كتب", "مرتبة",
        "books", "sorted", 30,
        "كتب الرف لازم موجبة والمرتبة بين صفر وعددها")


def validate_camping(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تخييم", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض التخييم لازم موجب والجاهز بين صفر والعدد")


def validate_appliance(value, line=None):
    rows = _named(value, 1, 24, "لوحة_صيانة_أجهزة_منزلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام صيانة الأجهزة لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_تذبذب_متوسط", "mean_deviation_value", "deviationValue", 1, 1),
    ("حدث_تذبذب_متوسط", "update_mean_deviation", "updateDeviation", 2, 2),
    ("أوسع_تذبذب_متوسط", "deviation_widest", "deviationWidest", 1, 1),
    ("قيمة_نطاق_قيم", "range_position_value", "rangeValue", 1, 1),
    ("حدث_نطاق_قيم", "update_range", "updateRange", 2, 2),
    ("أوسع_نطاق_قيم", "range_widest", "rangeWidest", 1, 1),
    ("قيمة_مسار_ترتيب", "rank_path_value", "rankPathValue", 1, 1),
    ("حدث_مسار_ترتيب", "update_rank_path", "updateRankPath", 2, 2),
    ("أكبر_تقدم_ترتيب", "rank_best_progress", "rankBestProgress", 1, 1),
    ("قيمة_فجوة_عرض_طلب", "supply_gap_value", "supplyGapValue", 1, 1),
    ("حدث_فجوة_عرض_طلب", "update_supply_gap", "updateSupplyGap", 2, 2),
    ("أكبر_عجز_عرض", "supply_biggest_shortage", "supplyBiggestShortage", 1, 1),
    ("قيمة_حدود_بطاقة", "border_thickness_value", "borderThicknessValue", 1, 1),
    ("عين_حدود_بطاقة", "set_border_thickness", "setBorderThickness", 2, 2),
    ("حدود_بطاقة_منتقي", "border_thickness_of", "borderThicknessOf", 1, 1),
    ("قيمة_أيقونة_قائمة", "menu_icon_value", "menuIconValue", 1, 1),
    ("عين_أيقونة_قائمة", "set_menu_icon", "setMenuIcon", 2, 2),
    ("حجم_أيقونة_منتقي", "menu_icon_of", "menuIconOf", 1, 1),
    ("قيمة_عرض_حوار", "dialog_width_value", "dialogWidthValue", 1, 1),
    ("عين_عرض_حوار", "set_dialog_width", "setDialogWidth", 2, 2),
    ("عرض_حوار_منتقي", "dialog_width_of", "dialogWidthOf", 1, 1),
    ("قيمة_ارتفاع_صف", "list_row_value", "listRowValue", 1, 1),
    ("عين_ارتفاع_صف", "set_list_row", "setListRow", 2, 2),
    ("ارتفاع_صف_منتقي", "list_row_of", "listRowOf", 1, 1),
    ("قيمة_رقم_مقعد", "seat_code_value", "seatCodeValue", 1, 1),
    ("عين_رقم_مقعد", "set_seat_code", "setSeatCode", 2, 2),
    ("هل_رقم_مقعد_صحيح", "seat_code_valid", "seatCodeValid", 1, 1),
    ("قيمة_وزن_حقيبة", "bag_weight_value", "bagWeightValue", 1, 1),
    ("عين_وزن_حقيبة", "set_bag_weight", "setBagWeight", 2, 2),
    ("وصف_وزن_حقيبة_حقل", "bag_weight_label_of", "bagWeightLabelOf", 1, 1),
    ("قيمة_اشتراك_يوغا", "yoga_subscription_value", "yogaValue", 1, 1),
    ("احضر_حصة_يوغا", "attend_yoga_session", "attendYogaSession", 1, 1),
    ("باقي_حصص_يوغا_بطاقة", "yoga_subscription_left_of", "yogaLeftOf", 1, 1),
    ("قيمة_شنطة_سفر", "suitcase_value", "suitcaseValue", 1, 1),
    ("عبئ_غرض_سفر", "pack_suitcase_item", "packSuitcaseItem", 2, 3),
    ("ناقص_شنطة_سفر_لوحة", "suitcase_missing_of", "suitcaseMissingOf", 1, 1),
    ("قيمة_تأجير_كاميرا", "camera_value", "cameraValue", 1, 1),
    ("بدل_جاهزية_كاميرا", "toggle_camera_ready", "toggleCameraReady", 1, 1),
    ("إجمالي_كاميرا_بطاقة", "camera_total_of", "cameraTotalOf", 1, 1),
    ("قيمة_خزانة_ملابس", "wardrobe_value", "wardrobeValue", 1, 1),
    ("رتب_قطعة_خزانة", "sort_wardrobe_piece", "sortWardrobePiece", 2, 3),
    ("باقي_خزانة_لوحة", "wardrobe_left_of", "wardrobeLeftOf", 1, 1),
    ("قيمة_دورة_خط", "calligraphy_value", "calligraphyValue", 1, 1),
    ("احضر_لقاء_خط", "attend_calligraphy", "attendCalligraphy", 1, 1),
    ("باقي_لقاءات_خط_بطاقة", "calligraphy_left_of", "calligraphyLeftOf", 1, 1),
    ("قيمة_مكونات_مطبخ", "kitchen_inventory_value", "kitchenValue", 1, 1),
    ("وفر_مكون_مطبخ", "stock_kitchen_item", "stockKitchenItem", 2, 3),
    ("ناقص_مكونات_مطبخ_لوحة", "kitchen_missing_of", "kitchenMissingOf", 1, 1),
    ("قيمة_اشتراك_مسبح", "pool_value", "poolValue", 1, 1),
    ("استخدم_زيارة_مسبح", "use_pool_visit", "usePoolVisit", 1, 1),
    ("باقي_زيارات_مسبح_بطاقة", "pool_left_of", "poolLeftOf", 1, 1),
    ("قيمة_تمارين_منزلية", "workout_value", "workoutValue", 1, 1),
    ("أنجز_جلسة_تمرين", "finish_workout_session", "finishWorkoutSession", 2, 3),
    ("باقي_تمارين_لوحة", "workout_left_of", "workoutLeftOf", 1, 1),
    ("قيمة_ورشة_خزف", "pottery_value", "potteryValue", 1, 1),
    ("بدل_تأكيد_خزف", "toggle_pottery_confirm", "togglePotteryConfirm", 1, 1),
    ("باقي_خزف_بطاقة", "pottery_balance_of", "potteryBalanceOf", 1, 1),
    ("قيمة_كتب_رف", "bookshelf_value", "bookshelfValue", 1, 1),
    ("رتب_كتاب_رف", "sort_bookshelf_book", "sortBookshelfBook", 2, 3),
    ("باقي_كتب_رف_لوحة", "bookshelf_left_of", "bookshelfLeftOf", 1, 1),
    ("قيمة_رحلة_نيلية_وجبات", "nile_trip_value", "nileTripValue", 1, 1),
    ("بدل_جاهزية_رحلة_وجبات", "toggle_nile_meals_ready", "toggleNileReady", 1, 1),
    ("إجمالي_رحلة_وجبات_بطاقة", "nile_meals_total_of", "nileTotalOf", 1, 1),
    ("قيمة_عدة_تخييم", "camping_kit_value", "campingValue", 1, 1),
    ("جهز_غرض_تخييم", "prepare_camping_item", "prepareCampingItem", 2, 3),
    ("ناقص_عدة_تخييم_لوحة", "camping_missing_of", "campingMissingOf", 1, 1),
    ("قيمة_نادي_تنس", "tennis_club_value", "tennisValue", 1, 1),
    ("العب_مباراة_تنس", "play_tennis_match", "playTennisMatch", 1, 1),
    ("باقي_مباريات_تنس_بطاقة", "tennis_left_of", "tennisLeftOf", 1, 1),
    ("قيمة_صيانة_أجهزة", "appliance_value", "applianceValue", 1, 1),
    ("بدل_تم_صيانة_جهاز", "toggle_appliance_done", "toggleApplianceDone", 2, 2),
    ("متأخرات_صيانة_أجهزة_لوحة", "appliance_overdue_of", "applianceOverdueOf", 1, 1),
    ("متوسط_قيم_تذبذب", "deviation_mean", "deviationMean", 1, 1),
    ("انحراف_عن_متوسط", "deviation_from_mean_value", "deviationFromMean", 2, 2),
    ("جهة_انحراف_متوسط", "deviation_side", "deviationSide", 2, 2),
    ("عرض_نطاق_قيم", "range_width", "rangeWidth", 2, 2),
    ("موضع_داخل_نطاق", "range_position", "rangePosition", 3, 3),
    ("حالة_موضع_نطاق", "range_state", "rangeState", 3, 3),
    ("تغير_ترتيب_تنافسي", "rank_change", "rankChange", 2, 2),
    ("اتجاه_ترتيب_تنافسي", "rank_direction", "rankDirection", 2, 2),
    ("نسبة_تقدم_ترتيب", "rank_progress_percent", "rankProgressPercent", 2, 2),
    ("فجوة_عرض_طلب", "supply_gap", "supplyGap", 2, 2),
    ("تغطية_عرض_طلب", "supply_coverage", "supplyCoverage", 2, 2),
    ("حالة_عرض_طلب", "supply_state", "supplyState", 2, 2),
    ("سماكة_حدود_بطاقة_قيمة", "border_thickness_dp", "borderThicknessDp", 1, 1),
    ("حجم_أيقونة_قائمة_قيمة", "menu_icon_dp", "menuIconDp", 1, 1),
    ("عرض_حوار_قيمة", "dialog_width_dp", "dialogWidthDp", 1, 1),
    ("ارتفاع_صف_قائمة_قيمة", "list_row_dp", "listRowDp", 1, 1),
    ("نظف_رقم_مقعد_شكلي", "normalize_seat_code", "normalizeSeatCode", 1, 1),
    ("هل_رقم_مقعد_شكلي", "is_valid_seat_code", "isValidSeatCode", 1, 1),
    ("صف_رقم_مقعد", "seat_code_row", "seatCodeRow", 1, 1),
    ("وصف_وزن_حقيبة_يدوي", "bag_weight_label", "bagWeightLabel", 1, 1),
    ("باقي_وزن_عن_حد", "bag_weight_left", "bagWeightLeft", 1, 1),
    ("حصص_يوغا_باقية", "yoga_sessions_left", "yogaSessionsLeft", 2, 2),
    ("سعر_حصة_يوغا_اشتراك", "yoga_session_price", "yogaSessionPrice", 2, 2),
    ("أغراض_سفر_ناقصة", "suitcase_items_missing", "suitcaseItemsMissing", 1, 1),
    ("نسبة_تعبئة_شنطة", "suitcase_packing_percent", "suitcasePackingPercent", 1, 1),
    ("إجمالي_تأجير_كاميرا", "camera_rental_total", "cameraRentalTotal", 3, 3),
    ("نصيب_كاميرا_تأجير", "camera_rental_share", "cameraRentalShare", 3, 3),
    ("قطع_خزانة_باقية", "wardrobe_pieces_left", "wardrobePiecesLeft", 1, 1),
    ("نسبة_ترتيب_خزانة", "wardrobe_sorting_percent", "wardrobeSortingPercent", 1, 1),
    ("لقاءات_خط_باقية", "calligraphy_left", "calligraphyLeft", 2, 2),
    ("سعر_لقاء_خط", "calligraphy_price", "calligraphyPrice", 2, 2),
    ("مكونات_مطبخ_ناقصة", "kitchen_items_missing", "kitchenItemsMissing", 1, 1),
    ("نسبة_توفر_مطبخ", "kitchen_stock_percent", "kitchenStockPercent", 1, 1),
    ("زيارات_مسبح_باقية", "pool_visits_left", "poolVisitsLeft", 2, 2),
    ("سعر_زيارة_مسبح", "pool_visit_price", "poolVisitPrice", 2, 2),
    ("جلسات_تمرين_باقية", "workout_sessions_left", "workoutSessionsLeft", 1, 1),
    ("نسبة_تمارين_منزلية", "workout_percent", "workoutPercent", 1, 1),
    ("إجمالي_ورشة_خزف", "pottery_workshop_total", "potteryWorkshopTotal", 2, 2),
    ("باقي_حساب_خزف", "pottery_balance", "potteryBalance", 3, 3),
    ("كتب_رف_باقية", "bookshelf_books_left", "bookshelfBooksLeft", 1, 1),
    ("نسبة_ترتيب_كتب", "bookshelf_sorting_percent", "bookshelfSortingPercent", 1, 1),
    ("إجمالي_رحلة_نيلية_وجبات", "nile_trip_total", "nileTripTotal", 4, 4),
    ("نصيب_راكب_رحلة", "nile_passenger_share", "nilePassengerShare", 4, 4),
    ("أغراض_تخييم_ناقصة", "camping_items_missing", "campingItemsMissing", 1, 1),
    ("نسبة_تجهيز_تخييم", "camping_kit_percent", "campingKitPercent", 1, 1),
    ("مباريات_تنس_باقية", "tennis_matches_left", "tennisMatchesLeft", 2, 2),
    ("سعر_مباراة_تنس", "tennis_match_price", "tennisMatchPrice", 2, 2),
    ("صيانة_أجهزة_متأخرة", "appliance_checks_overdue", "applianceChecksOverdue", 1, 1),
    ("أقرب_صيانة_جهاز", "appliance_next_check", "applianceNextCheck", 1, 1),
    ("مكونات_أندرويد_أت", "android_at_components", "androidAtComponents", 0, 0),
]
WAVE_AT_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_AT_ARITY[_ar] = (_lo, _hi, f"SahlWaveAT.{_java}")
    WAVE_AT_ARITY[_en] = (_lo, _hi, f"SahlWaveAT.{_java}")

_CONTAINER_SPECS = [
    ("رسم_تذبذب_حول_متوسط", "deviation_from_mean_chart", "deviationFromMeanChart"),
    ("رسم_نطاق_قيم_حالي", "range_position_chart", "rangePositionChart"),
    ("رسم_مسار_ترتيب_تنافسي", "rank_movement_chart", "rankMovementChart"),
    ("رسم_فجوة_عرض_طلب", "supply_demand_gap_chart", "supplyDemandGapChart"),
    ("منتقي_سماكة_حدود_بطاقة", "border_thickness_picker", "borderThicknessPicker"),
    ("منتقي_حجم_أيقونة_قائمة", "menu_icon_size_picker", "menuIconSizePicker"),
    ("منتقي_عرض_حوار", "dialog_width_picker", "dialogWidthPicker"),
    ("منتقي_ارتفاع_صف_قائمة", "list_row_height_picker", "listRowHeightPicker"),
    ("حقل_رقم_مقعد_شكلي", "formal_seat_code_input", "formalSeatCodeInput"),
    ("حقل_وزن_حقيبة_يدوي", "manual_bag_weight_input", "manualBagWeightInput"),
    ("بطاقة_اشتراك_يوغا", "yoga_subscription_card", "yogaSubscriptionCard"),
    ("لوحة_تجهيز_شنطة_سفر", "suitcase_packing_board", "suitcasePackingBoard"),
    ("بطاقة_تأجير_كاميرا", "camera_rental_card", "cameraRentalCard"),
    ("لوحة_تنظيم_خزانة_ملابس", "wardrobe_board", "wardrobeBoard"),
    ("بطاقة_دورة_خط_عربي", "calligraphy_course_card", "calligraphyCourseCard"),
    ("لوحة_جرد_مكونات_مطبخ", "kitchen_inventory_board", "kitchenInventoryBoard"),
    ("بطاقة_اشتراك_مسبح", "pool_subscription_card", "poolSubscriptionCard"),
    ("لوحة_متابعة_تمارين_منزلية", "home_workout_board", "homeWorkoutBoard"),
    ("بطاقة_حجز_ورشة_خزف", "pottery_workshop_card", "potteryWorkshopCard"),
    ("لوحة_ترتيب_كتب_رف", "bookshelf_board", "bookshelfBoard"),
    ("بطاقة_رحلة_نيلية", "nile_trip_card", "nileTripCard"),
    ("لوحة_تجهيز_عدة_تخييم", "camping_kit_board", "campingKitBoard"),
    ("بطاقة_اشتراك_نادي_تنس", "tennis_club_card", "tennisClubCard"),
    ("لوحة_صيانة_أجهزة_منزلية", "home_appliance_board", "homeApplianceBoard"),
]
WAVE_AT_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_AT_CONTAINER[_ar] = f"SahlWaveAT.{_java}"
    WAVE_AT_CONTAINER[_en] = f"SahlWaveAT.{_java}"
ANDROID_AT_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_at(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات AT."""
    list_checks = {
        "رسم_تذبذب_حول_متوسط": validate_deviation,
        "deviation_from_mean_chart": validate_deviation,
        "رسم_نطاق_قيم_حالي": validate_range,
        "range_position_chart": validate_range,
        "رسم_مسار_ترتيب_تنافسي": validate_rank,
        "rank_movement_chart": validate_rank,
        "رسم_فجوة_عرض_طلب": validate_supply,
        "supply_demand_gap_chart": validate_supply,
        "لوحة_تجهيز_شنطة_سفر": validate_suitcase,
        "suitcase_packing_board": validate_suitcase,
        "لوحة_تنظيم_خزانة_ملابس": validate_wardrobe,
        "wardrobe_board": validate_wardrobe,
        "لوحة_جرد_مكونات_مطبخ": validate_kitchen,
        "kitchen_inventory_board": validate_kitchen,
        "لوحة_متابعة_تمارين_منزلية": validate_workout,
        "home_workout_board": validate_workout,
        "لوحة_ترتيب_كتب_رف": validate_bookshelf,
        "bookshelf_board": validate_bookshelf,
        "لوحة_تجهيز_عدة_تخييم": validate_camping,
        "camping_kit_board": validate_camping,
        "لوحة_صيانة_أجهزة_منزلية": validate_appliance,
        "home_appliance_board": validate_appliance,
    }
    option_checks = {
        "منتقي_سماكة_حدود_بطاقة": lambda v: border_thickness_dp(v) >= 0,
        "border_thickness_picker":
            lambda v: border_thickness_dp(v) >= 0,
        "منتقي_حجم_أيقونة_قائمة": lambda v: menu_icon_dp(v) >= 0,
        "menu_icon_size_picker": lambda v: menu_icon_dp(v) >= 0,
        "منتقي_عرض_حوار": lambda v: dialog_width_dp(v) >= 0,
        "dialog_width_picker": lambda v: dialog_width_dp(v) >= 0,
        "منتقي_ارتفاع_صف_قائمة": lambda v: list_row_dp(v) >= 0,
        "list_row_height_picker": lambda v: list_row_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_اشتراك_يوغا", "yoga_subscription_card"), 1,
         lambda v: v > 0, "حصص اليوغا لازم تكون موجبة"),
        (("بطاقة_تأجير_كاميرا", "camera_rental_card"), 1,
         lambda v: 1 <= v <= 30, "أيام تأجير الكاميرا لازم 1..30"),
        (("بطاقة_دورة_خط_عربي", "calligraphy_course_card"), 1,
         lambda v: v > 0, "لقاءات دورة الخط لازم تكون موجبة"),
        (("بطاقة_اشتراك_مسبح", "pool_subscription_card"), 1,
         lambda v: v > 0, "زيارات المسبح لازم تكون موجبة"),
        (("بطاقة_حجز_ورشة_خزف", "pottery_workshop_card"), 1,
         lambda v: 1 <= v <= 40, "مقاعد ورشة الخزف لازم 1..40"),
        (("بطاقة_رحلة_نيلية", "nile_trip_card"), 1,
         lambda v: 1 <= v <= 200, "ركاب الرحلة النيلية لازم 1..200"),
        (("بطاقة_اشتراك_نادي_تنس", "tennis_club_card"), 1,
         lambda v: v > 0, "مباريات نادي التنس لازم تكون موجبة"),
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
                if name in ("حقل_رقم_مقعد_شكلي",
                            "formal_seat_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_seat(lit):
                        errors.append(SahlError(
                            f"حقل_رقم_مقعد_شكلي مقعد مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_وزن_حقيبة_يدوي",
                            "manual_bag_weight_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 0 <= weight <= 50:
                        errors.append(SahlError(
                            "وزن الحقيبة اليدوي لازم 0..50",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_at_builtins(out=None, call_value=None):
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
        h = {"__uiAT": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiAT") in kinds:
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
                raise SahlError(
                    f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(titles) - 1, int(_num(value))))

    def pure(fn, lo, hi, name):
        def run(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return run

    # ---------- رسوم ----------
    def chart(kind, validator, metric_key, metric_mode="max"):
        def create(a, line):
            arity(a, 1, 2, kind, line)
            a, cb = split_cb(a)
            if not a:
                raise SahlError(f"{kind} محتاجة بيانات", line)
            rows = validator(a[0], line)
            show(f"[{kind}: {len(rows)} عنصراً — الرسم في APK]")
            return handle(kind, value=rows, __cb=cb)

        def value(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            return copy.deepcopy(h["value"])

        def update(a, line):
            arity(a, 2, 2, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            rows = validator(a[1], line)
            h["value"] = rows
            fire(h, copy.deepcopy(rows), line)
            return copy.deepcopy(rows)

        def metric(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            rows = h["value"]
            if metric_mode == "abs":
                best = max(rows,
                           key=lambda r: abs(_num(r[metric_key])))
            elif metric_mode == "min":
                best = min(rows, key=lambda r: _num(r[metric_key]))
            else:
                best = max(rows, key=lambda r: _num(r[metric_key]))
            return copy.deepcopy(best)
        return create, value, update, metric

    (b_dev, b_dev_value, b_dev_update,
     b_dev_top) = chart("رسم_تذبذب_حول_متوسط",
                        validate_deviation, "انحراف", "abs")
    (b_range, b_range_value, b_range_update,
     b_range_top) = chart("رسم_نطاق_قيم_حالي",
                          validate_range, "عرض")
    (b_rank, b_rank_value, b_rank_update,
     b_rank_top) = chart("رسم_مسار_ترتيب_تنافسي",
                         validate_rank, "تغير")
    (b_supply, b_supply_value, b_supply_update,
     b_supply_top) = chart("رسم_فجوة_عرض_طلب",
                           validate_supply, "فجوة", "min")

    # ---------- منتقيات ----------
    def option_picker(kind, table):
        labels = [n for n, _v in table]

        def create(a, line):
            arity(a, 1, 3, kind, line)
            a, cb = split_cb(a)
            title = _text(a[0]) if a else kind
            chosen = _text(a[1]) if len(a) > 1 and a[1] else labels[1]
            if chosen not in labels:
                raise SahlError(
                    f"{kind} اختيار مش معروف «{chosen}»", line)
            show(f"[{kind}: {title} = {chosen}]")
            return handle(kind, title=title, value=chosen, __cb=cb)

        def getter(a, line):
            arity(a, 1, 1, kind, line)
            return as_handle(a[0], (kind,), kind, line)["value"]

        def setter(a, line):
            arity(a, 2, 2, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            chosen = labels[index_of(labels, a[1], line, kind)] \
                if isinstance(a[1], (int, float)) \
                and not isinstance(a[1], bool) else _text(a[1])
            if chosen not in labels:
                raise SahlError(
                    f"{kind} اختيار مش معروف «{chosen}»", line)
            return set_value(h, "value", chosen, line)
        return create, getter, setter

    (b_border, b_border_value,
     b_border_set) = option_picker("منتقي_سماكة_حدود_بطاقة",
                                   BORDER_THICKNESSES)
    (b_icon, b_icon_value,
     b_icon_set) = option_picker("منتقي_حجم_أيقونة_قائمة",
                                 MENU_ICON_SIZES)
    (b_dialog, b_dialog_value,
     b_dialog_set) = option_picker("منتقي_عرض_حوار", DIALOG_WIDTHS)
    (b_row, b_row_value,
     b_row_set) = option_picker("منتقي_ارتفاع_صف_قائمة",
                                LIST_ROW_HEIGHTS)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_seat(a, line):
        arity(a, 1, 3, "حقل_رقم_مقعد_شكلي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_seat(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رقم المقعد لازم بصيغة 12A", line)
        show(f"[حقل_رقم_مقعد_شكلي: {title} = {value or 'فاضي'}]")
        return handle("حقل_رقم_مقعد_شكلي", title=title,
                      value=value, __cb=cb)

    def b_seat_set(a, line):
        arity(a, 2, 2, "عين_رقم_مقعد", line)
        h = as_handle(a[0], ("حقل_رقم_مقعد_شكلي",),
                      "عين_رقم_مقعد", line)
        raw = _text(a[1])
        value = normalize_seat(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رقم المقعد لازم بصيغة 12A", line)
        return set_value(h, "value", value, line)

    def _parse_weight(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "وزن الحقيبة لازم رقماً بين 0 و50", line)
        v = _num(value)
        if v < 0 or v > 50:
            raise SahlError(
                "وزن الحقيبة اليدوي لازم 0..50", line)
        return _norm(v)

    def _weight_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": bag_weight_label(v),
                "باقي": bag_weight_left(v), "مدخلة": True}

    def b_weight(a, line):
        arity(a, 1, 3, "حقل_وزن_حقيبة_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_weight(a[1], line) if len(a) > 1 else None
        show(f"[حقل_وزن_حقيبة_يدوي: {title} = "
             f"{_weight_dict(v)['وصف']}]")
        return handle("حقل_وزن_حقيبة_يدوي", title=title,
                      value=v, __cb=cb)

    def b_weight_value(a, line):
        arity(a, 1, 1, "قيمة_وزن_حقيبة", line)
        h = as_handle(a[0], ("حقل_وزن_حقيبة_يدوي",),
                      "قيمة_وزن_حقيبة", line)
        return _weight_dict(h["value"])

    def b_weight_set(a, line):
        arity(a, 2, 2, "عين_وزن_حقيبة", line)
        h = as_handle(a[0], ("حقل_وزن_حقيبة_يدوي",),
                      "عين_وزن_حقيبة", line)
        v = _parse_weight(a[1], line)
        if h["value"] != v:
            h["value"] = v
            fire(h, _weight_dict(v), line)
        return _weight_dict(v)

    # ---------- لوحات ----------
    def board(kind, validator, metric_fn):
        def create(a, line):
            arity(a, 1, 2, kind, line)
            a, cb = split_cb(a)
            if not a:
                raise SahlError(f"{kind} محتاجة عناصر", line)
            rows = validator(a[0], line)
            show(f"[{kind}: {len(rows)} عنصراً — العرض في APK]")
            return handle(kind, value=rows, __cb=cb)

        def value(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            return copy.deepcopy(h["value"])

        def metric(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            return metric_fn(h["value"])
        return create, value, metric

    def board_item(h, value, line, label):
        titles = [r["اسم"] for r in h["value"]]
        return h["value"][index_of(titles, value, line, label)]

    def toggle_done(kind, validator, recompute=None):
        def run(a, line):
            arity(a, 2, 2, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            item = board_item(h, a[1], line, kind)
            item["تم"] = not item["تم"]
            if recompute:
                h["value"] = validator(h["value"], line)
            fire(h, copy.deepcopy(h["value"]), line)
            return copy.deepcopy(h["value"])
        return run

    def add_amount(kind, validator, field, cap_field, name):
        def run(a, line):
            arity(a, 2, 3, name, line)
            h = as_handle(a[0], (kind,), name, line)
            item = board_item(h, a[1], line, name)
            amount = int(_num(a[2])) if len(a) > 2 else 1
            if amount <= 0:
                raise SahlError(f"{name} الكمية لازم موجبة", line)
            item[field] = min(int(_num(item[cap_field])),
                              int(_num(item[field])) + amount)
            h["value"] = validator(h["value"], line)
            fire(h, copy.deepcopy(h["value"]), line)
            return copy.deepcopy(h["value"])
        return run

    (b_suitcase, b_suitcase_value, b_suitcase_metric) = board(
        "لوحة_تجهيز_شنطة_سفر", validate_suitcase, suitcase_missing)
    (b_wardrobe, b_wardrobe_value, b_wardrobe_metric) = board(
        "لوحة_تنظيم_خزانة_ملابس", validate_wardrobe, wardrobe_left)
    (b_kitchen, b_kitchen_value, b_kitchen_metric) = board(
        "لوحة_جرد_مكونات_مطبخ", validate_kitchen, kitchen_missing)
    (b_workout, b_workout_value, b_workout_metric) = board(
        "لوحة_متابعة_تمارين_منزلية", validate_workout, workout_left)
    (b_books, b_books_value, b_books_metric) = board(
        "لوحة_ترتيب_كتب_رف", validate_bookshelf, bookshelf_left)
    (b_camping, b_camping_value, b_camping_metric) = board(
        "لوحة_تجهيز_عدة_تخييم", validate_camping, camping_missing)
    (b_appliance, b_appliance_value, b_appliance_metric) = board(
        "لوحة_صيانة_أجهزة_منزلية", validate_appliance,
        appliance_overdue)

    # ---------- بطاقات ----------
    def card(kind, fields, defaults, value_fn, metric_fn,
             action, fire_bool):
        """fields: أسماء الحقول بعد العنوان (رقمية/منطقية)."""
        def create(a, line):
            arity(a, 1, len(fields) + 3, kind, line)
            a, cb = split_cb(a)
            if not a:
                raise SahlError(f"{kind} محتاجة عنواناً", line)
            title = _text(a[0])
            rest = list(a[1:])
            image = ""
            if len(rest) > len(fields) and isinstance(rest[-1], str):
                image = rest.pop()
            state = {"عنوان": title, "صورة": image}
            for i, field in enumerate(fields):
                state[field] = rest[i] if i < len(rest) \
                    else defaults[i]
            _validate_card(kind, state, line)
            show(f"[{kind}: {title} — العرض في APK]")
            return handle(kind, state=state, __cb=cb)

        def value(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            return value_fn(h["state"])

        def act(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            result = action(h["state"])
            fire(h, result if fire_bool else value_fn(h["state"]),
                 line)
            return result if fire_bool else value_fn(h["state"])

        def metric(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            return metric_fn(h["state"])
        return create, value, act, metric

    def _validate_card(kind, s, line):
        def need(cond, msg):
            if not cond:
                raise SahlError(msg, line)
        if kind == "بطاقة_اشتراك_يوغا":
            need(_num(s["حصص"]) > 0,
                 "حصص اليوغا لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص اليوغا المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر اشتراك اليوغا ماينفعش سالباً")
        elif kind == "بطاقة_تأجير_كاميرا":
            need(1 <= _num(s["أيام"]) <= 30,
                 "أيام تأجير الكاميرا لازم 1..30")
            need(_num(s["سعر_يوم"]) >= 0
                 and _num(s["كاميرات"]) > 0,
                 "سعر يوم الكاميرا وعددها لازم موجبين")
        elif kind == "بطاقة_دورة_خط_عربي":
            need(_num(s["لقاءات"]) > 0,
                 "لقاءات دورة الخط لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["لقاءات"]),
                 "لقاءات دورة الخط المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دورة الخط ماينفعش سالباً")
        elif kind == "بطاقة_اشتراك_مسبح":
            need(_num(s["زيارات"]) > 0,
                 "زيارات المسبح لازم تكون موجبة")
            need(0 <= _num(s["استخدم"]) <= _num(s["زيارات"]),
                 "زيارات المسبح المستخدمة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر اشتراك المسبح ماينفعش سالباً")
        elif kind == "بطاقة_حجز_ورشة_خزف":
            need(1 <= _num(s["مقاعد"]) <= 40,
                 "مقاعد ورشة الخزف لازم 1..40")
            need(_num(s["سعر_مقعد"]) >= 0,
                 "سعر مقعد ورشة الخزف ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= pottery_total(s["مقاعد"], s["سعر_مقعد"]),
                 "عربون ورشة الخزف لازم بين صفر والإجمالي")
        elif kind == "بطاقة_رحلة_نيلية":
            need(1 <= _num(s["ركاب"]) <= 200,
                 "ركاب الرحلة النيلية لازم 1..200")
            need(_num(s["سعر_راكب"]) >= 0
                 and _num(s["وجبات"]) >= 0
                 and _num(s["سعر_وجبة"]) >= 0,
                 "أسعار الرحلة النيلية ووجباتها ماينفعش سالبة")
        elif kind == "بطاقة_اشتراك_نادي_تنس":
            need(_num(s["مباريات"]) > 0,
                 "مباريات نادي التنس لازم تكون موجبة")
            need(0 <= _num(s["لعب"]) <= _num(s["مباريات"]),
                 "مباريات نادي التنس الملعوبة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر اشتراك نادي التنس ماينفعش سالباً")

    def toggle_field(field):
        def run(s):
            s[field] = not s.get(field, False)
            return s[field]
        return run

    def increment_field(field, cap_field):
        def run(s):
            s[field] = min(int(_num(s[cap_field])),
                           int(_num(s[field])) + 1)
            return s[field]
        return run

    (b_yoga, b_yoga_value, b_yoga_act, b_yoga_metric) = card(
        "بطاقة_اشتراك_يوغا",
        ["حصص", "حضر", "سعر"], [12, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": yoga_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": yoga_price(s["سعر"], s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: yoga_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_camera, b_camera_value, b_camera_act,
     b_camera_metric) = card(
        "بطاقة_تأجير_كاميرا",
        ["أيام", "سعر_يوم", "كاميرات", "جاهز"], [1, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أيام": int(_num(s["أيام"])),
                   "كاميرات": int(_num(s["كاميرات"])),
                   "إجمالي": camera_total(
                       s["أيام"], s["سعر_يوم"], s["كاميرات"]),
                   "نصيب_كاميرا": camera_share(
                       s["أيام"], s["سعر_يوم"], s["كاميرات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: camera_total(s["أيام"], s["سعر_يوم"],
                               s["كاميرات"]),
        toggle_field("جاهز"), True)
    (b_calligraphy, b_calligraphy_value, b_calligraphy_act,
     b_calligraphy_metric) = card(
        "بطاقة_دورة_خط_عربي",
        ["لقاءات", "حضر", "سعر"], [12, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "لقاءات": int(_num(s["لقاءات"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": calligraphy_left(s["لقاءات"],
                                             s["حضر"]),
                   "سعر_لقاء": calligraphy_price(s["سعر"],
                                                 s["لقاءات"]),
                   "نسبة": _percent(s["حضر"], s["لقاءات"])},
        lambda s: calligraphy_left(s["لقاءات"], s["حضر"]),
        increment_field("حضر", "لقاءات"), False)
    (b_pool, b_pool_value, b_pool_act, b_pool_metric) = card(
        "بطاقة_اشتراك_مسبح",
        ["زيارات", "استخدم", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "زيارات": int(_num(s["زيارات"])),
                   "استخدم": int(_num(s["استخدم"])),
                   "باقية": pool_left(s["زيارات"], s["استخدم"]),
                   "سعر_زيارة": pool_price(s["سعر"],
                                            s["زيارات"]),
                   "نسبة": _percent(s["استخدم"], s["زيارات"])},
        lambda s: pool_left(s["زيارات"], s["استخدم"]),
        increment_field("استخدم", "زيارات"), False)
    (b_pottery, b_pottery_value, b_pottery_act,
     b_pottery_metric) = card(
        "بطاقة_حجز_ورشة_خزف",
        ["مقاعد", "سعر_مقعد", "عربون", "مؤكد"], [2, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مقاعد": int(_num(s["مقاعد"])),
                   "إجمالي": pottery_total(s["مقاعد"],
                                           s["سعر_مقعد"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": pottery_balance(
                       s["مقاعد"], s["سعر_مقعد"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       pottery_total(s["مقاعد"], s["سعر_مقعد"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: pottery_balance(s["مقاعد"], s["سعر_مقعد"],
                                  s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_nile, b_nile_value, b_nile_act, b_nile_metric) = card(
        "بطاقة_رحلة_نيلية",
        ["ركاب", "سعر_راكب", "وجبات", "سعر_وجبة", "جاهز"],
        [2, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ركاب": int(_num(s["ركاب"])),
                   "وجبات": int(_num(s["وجبات"])),
                   "إجمالي": nile_total(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "نصيب_راكب": nile_share(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: nile_total(s["ركاب"], s["سعر_راكب"],
                             s["وجبات"], s["سعر_وجبة"]),
        toggle_field("جاهز"), True)
    (b_tennis, b_tennis_value, b_tennis_act,
     b_tennis_metric) = card(
        "بطاقة_اشتراك_نادي_تنس",
        ["مباريات", "لعب", "سعر"], [16, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "مباريات": int(_num(s["مباريات"])),
                   "لعب": int(_num(s["لعب"])),
                   "باقية": tennis_left(s["مباريات"], s["لعب"]),
                   "سعر_مباراة": tennis_price(s["سعر"],
                                              s["مباريات"]),
                   "نسبة": _percent(s["لعب"], s["مباريات"])},
        lambda s: tennis_left(s["مباريات"], s["لعب"]),
        increment_field("لعب", "مباريات"), False)

    builtins = {}
    containers = [
        (b_dev, "رسم_تذبذب_حول_متوسط"),
        (b_range, "رسم_نطاق_قيم_حالي"),
        (b_rank, "رسم_مسار_ترتيب_تنافسي"),
        (b_supply, "رسم_فجوة_عرض_طلب"),
        (b_border, "منتقي_سماكة_حدود_بطاقة"),
        (b_icon, "منتقي_حجم_أيقونة_قائمة"),
        (b_dialog, "منتقي_عرض_حوار"),
        (b_row, "منتقي_ارتفاع_صف_قائمة"),
        (b_seat, "حقل_رقم_مقعد_شكلي"),
        (b_weight, "حقل_وزن_حقيبة_يدوي"),
        (b_yoga, "بطاقة_اشتراك_يوغا"),
        (b_suitcase, "لوحة_تجهيز_شنطة_سفر"),
        (b_camera, "بطاقة_تأجير_كاميرا"),
        (b_wardrobe, "لوحة_تنظيم_خزانة_ملابس"),
        (b_calligraphy, "بطاقة_دورة_خط_عربي"),
        (b_kitchen, "لوحة_جرد_مكونات_مطبخ"),
        (b_pool, "بطاقة_اشتراك_مسبح"),
        (b_workout, "لوحة_متابعة_تمارين_منزلية"),
        (b_pottery, "بطاقة_حجز_ورشة_خزف"),
        (b_books, "لوحة_ترتيب_كتب_رف"),
        (b_nile, "بطاقة_رحلة_نيلية"),
        (b_camping, "لوحة_تجهيز_عدة_تخييم"),
        (b_tennis, "بطاقة_اشتراك_نادي_تنس"),
        (b_appliance, "لوحة_صيانة_أجهزة_منزلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_تذبذب_متوسط": b_dev_value,
        "حدث_تذبذب_متوسط": b_dev_update,
        "أوسع_تذبذب_متوسط": b_dev_top,
        "قيمة_نطاق_قيم": b_range_value,
        "حدث_نطاق_قيم": b_range_update,
        "أوسع_نطاق_قيم": b_range_top,
        "قيمة_مسار_ترتيب": b_rank_value,
        "حدث_مسار_ترتيب": b_rank_update,
        "أكبر_تقدم_ترتيب": b_rank_top,
        "قيمة_فجوة_عرض_طلب": b_supply_value,
        "حدث_فجوة_عرض_طلب": b_supply_update,
        "أكبر_عجز_عرض": b_supply_top,
        "قيمة_حدود_بطاقة": b_border_value,
        "عين_حدود_بطاقة": b_border_set,
        "حدود_بطاقة_منتقي": derived(b_border_value,
                                     border_thickness_dp),
        "قيمة_أيقونة_قائمة": b_icon_value,
        "عين_أيقونة_قائمة": b_icon_set,
        "حجم_أيقونة_منتقي": derived(b_icon_value, menu_icon_dp),
        "قيمة_عرض_حوار": b_dialog_value,
        "عين_عرض_حوار": b_dialog_set,
        "عرض_حوار_منتقي": derived(b_dialog_value, dialog_width_dp),
        "قيمة_ارتفاع_صف": b_row_value,
        "عين_ارتفاع_صف": b_row_set,
        "ارتفاع_صف_منتقي": derived(b_row_value, list_row_dp),
        "قيمة_رقم_مقعد": lambda a, line: as_handle(
            a[0], ("حقل_رقم_مقعد_شكلي",), "قيمة_رقم_مقعد",
            line)["value"] if not arity(a, 1, 1, "قيمة_رقم_مقعد",
                                        line) else None,
        "عين_رقم_مقعد": b_seat_set,
        "هل_رقم_مقعد_صحيح": lambda a, line: is_valid_seat(
            as_handle(a[0], ("حقل_رقم_مقعد_شكلي",),
                      "هل_رقم_مقعد_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رقم_مقعد_صحيح", line) else None,
        "قيمة_وزن_حقيبة": b_weight_value,
        "عين_وزن_حقيبة": b_weight_set,
        "وصف_وزن_حقيبة_حقل": lambda a, line:
            b_weight_value(a, line)["وصف"],
        "قيمة_اشتراك_يوغا": b_yoga_value,
        "احضر_حصة_يوغا": b_yoga_act,
        "باقي_حصص_يوغا_بطاقة": b_yoga_metric,
        "قيمة_شنطة_سفر": b_suitcase_value,
        "عبئ_غرض_سفر": add_amount(
            "لوحة_تجهيز_شنطة_سفر", validate_suitcase,
            "معبأ", "عدد", "عبئ_غرض_سفر"),
        "ناقص_شنطة_سفر_لوحة": b_suitcase_metric,
        "قيمة_تأجير_كاميرا": b_camera_value,
        "بدل_جاهزية_كاميرا": b_camera_act,
        "إجمالي_كاميرا_بطاقة": b_camera_metric,
        "قيمة_خزانة_ملابس": b_wardrobe_value,
        "رتب_قطعة_خزانة": add_amount(
            "لوحة_تنظيم_خزانة_ملابس", validate_wardrobe,
            "مرتبة", "قطع", "رتب_قطعة_خزانة"),
        "باقي_خزانة_لوحة": b_wardrobe_metric,
        "قيمة_دورة_خط": b_calligraphy_value,
        "احضر_لقاء_خط": b_calligraphy_act,
        "باقي_لقاءات_خط_بطاقة": b_calligraphy_metric,
        "قيمة_مكونات_مطبخ": b_kitchen_value,
        "وفر_مكون_مطبخ": add_amount(
            "لوحة_جرد_مكونات_مطبخ", validate_kitchen,
            "متوفر", "عدد", "وفر_مكون_مطبخ"),
        "ناقص_مكونات_مطبخ_لوحة": b_kitchen_metric,
        "قيمة_اشتراك_مسبح": b_pool_value,
        "استخدم_زيارة_مسبح": b_pool_act,
        "باقي_زيارات_مسبح_بطاقة": b_pool_metric,
        "قيمة_تمارين_منزلية": b_workout_value,
        "أنجز_جلسة_تمرين": add_amount(
            "لوحة_متابعة_تمارين_منزلية", validate_workout,
            "أنجز", "جلسات", "أنجز_جلسة_تمرين"),
        "باقي_تمارين_لوحة": b_workout_metric,
        "قيمة_ورشة_خزف": b_pottery_value,
        "بدل_تأكيد_خزف": b_pottery_act,
        "باقي_خزف_بطاقة": b_pottery_metric,
        "قيمة_كتب_رف": b_books_value,
        "رتب_كتاب_رف": add_amount(
            "لوحة_ترتيب_كتب_رف", validate_bookshelf,
            "مرتبة", "كتب", "رتب_كتاب_رف"),
        "باقي_كتب_رف_لوحة": b_books_metric,
        "قيمة_رحلة_نيلية_وجبات": b_nile_value,
        "بدل_جاهزية_رحلة_وجبات": b_nile_act,
        "إجمالي_رحلة_وجبات_بطاقة": b_nile_metric,
        "قيمة_عدة_تخييم": b_camping_value,
        "جهز_غرض_تخييم": add_amount(
            "لوحة_تجهيز_عدة_تخييم", validate_camping,
            "جاهز", "عدد", "جهز_غرض_تخييم"),
        "ناقص_عدة_تخييم_لوحة": b_camping_metric,
        "قيمة_نادي_تنس": b_tennis_value,
        "العب_مباراة_تنس": b_tennis_act,
        "باقي_مباريات_تنس_بطاقة": b_tennis_metric,
        "قيمة_صيانة_أجهزة": b_appliance_value,
        "بدل_تم_صيانة_جهاز": toggle_done(
            "لوحة_صيانة_أجهزة_منزلية", validate_appliance, True),
        "متأخرات_صيانة_أجهزة_لوحة": b_appliance_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("متوسط_قيم_تذبذب", deviation_mean, 1),
        ("انحراف_عن_متوسط", deviation_from_mean, 2),
        ("جهة_انحراف_متوسط", deviation_side, 2),
        ("عرض_نطاق_قيم", range_width, 2),
        ("موضع_داخل_نطاق", range_position, 3),
        ("حالة_موضع_نطاق", range_state, 3),
        ("تغير_ترتيب_تنافسي", rank_change, 2),
        ("اتجاه_ترتيب_تنافسي", rank_direction, 2),
        ("نسبة_تقدم_ترتيب", rank_progress_percent, 2),
        ("فجوة_عرض_طلب", supply_gap, 2),
        ("تغطية_عرض_طلب", supply_coverage, 2),
        ("حالة_عرض_طلب", supply_state, 2),
        ("سماكة_حدود_بطاقة_قيمة", border_thickness_dp, 1),
        ("حجم_أيقونة_قائمة_قيمة", menu_icon_dp, 1),
        ("عرض_حوار_قيمة", dialog_width_dp, 1),
        ("ارتفاع_صف_قائمة_قيمة", list_row_dp, 1),
        ("نظف_رقم_مقعد_شكلي", normalize_seat, 1),
        ("هل_رقم_مقعد_شكلي", is_valid_seat, 1),
        ("صف_رقم_مقعد", seat_row, 1),
        ("وصف_وزن_حقيبة_يدوي", bag_weight_label, 1),
        ("باقي_وزن_عن_حد", bag_weight_left, 1),
        ("حصص_يوغا_باقية", yoga_left, 2),
        ("سعر_حصة_يوغا_اشتراك", yoga_price, 2),
        ("أغراض_سفر_ناقصة", suitcase_missing, 1),
        ("نسبة_تعبئة_شنطة", suitcase_percent, 1),
        ("إجمالي_تأجير_كاميرا", camera_total, 3),
        ("نصيب_كاميرا_تأجير", camera_share, 3),
        ("قطع_خزانة_باقية", wardrobe_left, 1),
        ("نسبة_ترتيب_خزانة", wardrobe_percent, 1),
        ("لقاءات_خط_باقية", calligraphy_left, 2),
        ("سعر_لقاء_خط", calligraphy_price, 2),
        ("مكونات_مطبخ_ناقصة", kitchen_missing, 1),
        ("نسبة_توفر_مطبخ", kitchen_percent, 1),
        ("زيارات_مسبح_باقية", pool_left, 2),
        ("سعر_زيارة_مسبح", pool_price, 2),
        ("جلسات_تمرين_باقية", workout_left, 1),
        ("نسبة_تمارين_منزلية", workout_percent, 1),
        ("إجمالي_ورشة_خزف", pottery_total, 2),
        ("باقي_حساب_خزف", pottery_balance, 3),
        ("كتب_رف_باقية", bookshelf_left, 1),
        ("نسبة_ترتيب_كتب", bookshelf_percent, 1),
        ("إجمالي_رحلة_نيلية_وجبات", nile_total, 4),
        ("نصيب_راكب_رحلة", nile_share, 4),
        ("أغراض_تخييم_ناقصة", camping_missing, 1),
        ("نسبة_تجهيز_تخييم", camping_percent, 1),
        ("مباريات_تنس_باقية", tennis_left, 2),
        ("سعر_مباراة_تنس", tennis_price, 2),
        ("صيانة_أجهزة_متأخرة", appliance_overdue, 1),
        ("أقرب_صيانة_جهاز", appliance_next, 1),
        ("مكونات_أندرويد_أت",
         lambda: list(ANDROID_AT_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
