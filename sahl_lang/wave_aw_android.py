"""موجة AW — أندرويد وتصميم: توزيع أعمار فئات بحصة
وتراكمي ومقارنة قبل/بعد بفرق ونسبة تغير وتقدم إتقان
مهارة بدقة ومستوى وحرارة نشاط أسبوعي بصباح ومساء
(Canvas)، منتقيات تباعد شبكة بطاقات وحجم شارة تنبيه
وارتفاع ترويسة صفحة وعرض عمود قراءة، حقلا رمز قاعة
محاضرة شكلي ومسافة مشي يدوية، وبطاقات ولوحات زجاجية
(رسم أطفال/حقيبة مدرسة/استئجار عجلة مدينة/أدراج مكتب/
مكتبة حي/خامات تلوين/شطرنج حي/قراءة رواية/غرفة
مذاكرة/ألعاب أطفال/رحلة واحة/عدة صيد/ملعب خماسي/
فحص عجلة هوائية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveAW.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش دورة
رسم أو مكتبة أو شطرنج ولا استئجار عجلة ولا حجز غرفة
مذاكرة أو ملعب ولا رحلة واحة ولا خدمة فحص حقيقية.
المنتقيات قيم معلنة تطبقها على مكوناتك، ورمز القاعة
تنسيق شكلي مش حجز ولا تحقق من جامعة، ووصف مسافة المشي
من رقم مدخل يدوياً وهدف معلن 10 كم للمقارنة بس، مش
عداد خطوات ولا GPS. الزجاج تدرج شفاف بلمعة وحدود،
والضبابية الخلفية الحقيقية في زجاج_سائل (موجة 13)
على API 31+.
لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي؛
الإثبات بناء APK واختبارات مفسر وتطابق Java على JVM فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_AW_ARITY", "WAVE_AW_CONTAINER", "check_wave_aw",
           "make_wave_aw_builtins", "age_total",
           "age_share", "age_band_label", "before_after_diff",
           "before_after_percent", "before_after_direction", "mastery_gain",
           "mastery_level", "mastery_average",
           "heat_day_total", "heat_morning_share", "heat_day_state",
           "grid_spacing_dp", "badge_size_dp",
           "page_header_dp", "reading_column_dp", "normalize_hall",
           "is_valid_hall", "hall_number", "walking_label",
           "walking_left", "drawing_left", "drawing_price",
           "school_missing", "school_percent", "bike_total",
           "bike_share", "drawer_left", "drawer_percent",
           "library_left", "library_price",
           "coloring_missing", "coloring_percent", "chess_left",
           "chess_price", "novel_left", "novel_percent",
           "study_room_total", "study_room_balance", "toys_left",
           "toys_percent", "oasis_total", "oasis_share",
           "fishing_missing", "fishing_percent", "futsal_total", "futsal_share", "bicycle_overdue", "bicycle_next",
           "validate_age", "validate_before_after",
           "validate_mastery", "validate_heat",
           "validate_school_bag", "validate_desk_drawer",
           "validate_coloring", "validate_novel",
           "validate_toys", "validate_fishing",
           "validate_bicycle_check", "ANDROID_AW_COMPONENTS",
           "GRID_SPACINGS", "BADGE_SIZES",
           "PAGE_HEADER_HEIGHTS", "READING_COLUMN_WIDTHS"]

GRID_SPACINGS = [("مدمج", 8), ("متوازن", 12),
                      ("مريح", 16), ("واسع", 24)]
BADGE_SIZES = [("صغيرة", 16), ("متوازنة", 20),
                   ("كبيرة", 24), ("ضخمة", 28)]
PAGE_HEADER_HEIGHTS = [("مدمجة", 52), ("متوازنة", 60),
                 ("مريحة", 68), ("واسعة", 76)]
READING_COLUMN_WIDTHS = [("ضيق", 300), ("متوازن", 340),
                    ("واسع", 380), ("فسيح", 420)]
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
def age_total(items):
    rows = _named_rows(items, [("عدد", "count", 0)])
    return int(sum(max(0, _num(r["عدد"])) for r in rows))


def age_share(count, total):
    """حصة فئة عمرية من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def age_band_label(count, total):
    share = age_share(count, total)
    if share >= 40:
        return "مهيمنة"
    if share >= 25:
        return "كبيرة"
    if share >= 12:
        return "متوسطة"
    return "صغيرة"


def before_after_diff(before, after):
    return _round2(_num(after) - _num(before))


def before_after_percent(before, after):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(before) == 0:
        return 100 if _num(after) > 0 else 0
    return _round1((_num(after) - _num(before))
                   / abs(_num(before)) * 100)


def before_after_direction(before, after):
    if _num(after) > _num(before):
        return "تحسن"
    if _num(after) < _num(before):
        return "تراجع"
    return "ثبات"


def mastery_gain(first, current):
    """تحسن الدقة عن أول قياس بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def mastery_level(accuracy):
    v = _num(accuracy)
    if v >= 90:
        return "إتقان"
    if v >= 75:
        return "متقدم"
    if v >= 55:
        return "متوسط"
    return "بداية"


def mastery_average(items):
    rows = _named_rows(items, [("دقة", "accuracy", 0)])
    if not rows:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["دقة"])))
                       for r in rows) / len(rows))


def heat_day_total(morning, evening):
    return _round1(max(0.0, _num(morning))
                   + max(0.0, _num(evening)))


def heat_morning_share(morning, evening):
    total = heat_day_total(morning, evening)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(morning)) / total * 100)


def heat_day_state(morning, evening):
    total = heat_day_total(morning, evening)
    if total >= 30:
        return "مكثف"
    if total >= 15:
        return "نشط"
    if total >= 5:
        return "متوازن"
    return "هادئ"


def grid_spacing_dp(name):
    return _table(GRID_SPACINGS, name)


def badge_size_dp(name):
    return _table(BADGE_SIZES, name)


def page_header_dp(name):
    return _table(PAGE_HEADER_HEIGHTS, name)


def reading_column_dp(name):
    return _table(READING_COLUMN_WIDTHS, name)


def normalize_hall(value):
    """رمز قاعة محاضرة شكلي H12؛ مش حجز ولا تحقق من جامعة."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s_-]+", "", text)
    m = re.fullmatch(r"([A-Z])(\d{1,3})", text)
    if not m:
        m2 = re.fullmatch(r"(\d{1,3})([A-Z])", text)
        if not m2:
            return ""
        letter, number = m2.group(2), int(m2.group(1))
    else:
        letter, number = m.group(1), int(m.group(2))
    if number < 1 or number > 999:
        return ""
    return f"{letter}{number}"


def is_valid_hall(value):
    return normalize_hall(value) != ""


def hall_number(value):
    hall = normalize_hall(value)
    return int(hall[1:]) if hall else -1


def walking_label(kilometers):
    """وصف مسافة مدخلة يدوياً؛ مش عداد خطوات ولا GPS."""
    v = _num(kilometers)
    if v < 0 or v > 60:
        return "غير محسوبة"
    if v <= 2:
        return "قصيرة"
    if v <= 6:
        return "متوسطة"
    if v <= 12:
        return "طويلة"
    return "ماراثونية"


def walking_left(kilometers):
    """الباقي عن هدف معلن 10 كم للمقارنة؛ سالب يعني عداه."""
    return _round1(10 - _num(kilometers))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def drawing_left(total, attended):
    return _session_left(total, attended)


def drawing_price(total_price, total):
    return _session_price(total_price, total)


def bike_total(hours, price_per_hour, bikes):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(bikes))))


def bike_share(hours, price_per_hour, bikes):
    if _num(bikes) <= 0:
        return 0
    return _round2(bike_total(hours, price_per_hour, bikes)
                   / _num(bikes))


def library_left(total, attended):
    return _session_left(total, attended)


def library_price(total_price, total):
    return _session_price(total_price, total)


def chess_left(total, used):
    return _session_left(total, used)


def chess_price(total_price, total):
    return _session_price(total_price, total)


def study_room_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def study_room_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, study_room_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def oasis_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def oasis_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(oasis_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def futsal_total(hours, price_per_hour, courts):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def futsal_share(hours, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(futsal_total(hours, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    rows = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in rows)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in rows)
    return total - done, _percent(done, total)


def school_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def school_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def drawer_left(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[0]


def drawer_percent(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[1]


def coloring_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def coloring_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def novel_left(items):
    return _left_percent(items, "فصول", "قرئت",
                         "chapters", "read")[0]


def novel_percent(items):
    return _left_percent(items, "فصول", "قرئت",
                         "chapters", "read")[1]


def toys_left(items):
    return _left_percent(items, "ألعاب", "مرتبة", "toys", "sorted")[0]


def toys_percent(items):
    return _left_percent(items, "ألعاب", "مرتبة", "toys", "sorted")[1]


def fishing_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def fishing_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def bicycle_overdue(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in rows
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def bicycle_next(items):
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


def validate_age(value, line=None):
    rows = _named(value, 2, 12, "رسم_توزيع_أعمار_فئات", line,
                  [("عدد", "count", 0)])
    total = age_total(rows)
    if total <= 0:
        raise SahlError(
            "توزيع الأعمار لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in rows:
        count = _num(r["عدد"])
        if count < 0:
            raise SahlError(
                "عدد فئة الأعمار ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "عدد": _norm(count),
                    "إجمالي": total,
                    "نسبة": age_share(count, total),
                    "تراكمي": age_share(cumulative, total),
                    "وصف": age_band_label(count, total)})
    return out


def validate_before_after(value, line=None):
    rows = _named(value, 1, 10, "رسم_مقارنة_قبل_بعد", line,
                  [("قبل", "before", 0), ("بعد", "after", 0)])
    out = []
    for r in rows:
        before, after = _num(r["قبل"]), _num(r["بعد"])
        if before < 0 or after < 0:
            raise SahlError(
                "قيم قبل وبعد ماينفعش تكون سالبة", line)
        if before == 0 and after == 0:
            raise SahlError(
                "عنصر قبل وبعد لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "قبل": _norm(before),
                    "بعد": _norm(after),
                    "فرق": before_after_diff(before, after),
                    "نسبة_تغير": before_after_percent(
                        before, after),
                    "اتجاه": before_after_direction(
                        before, after)})
    return out


def validate_mastery(value, line=None):
    rows = _named(value, 2, 12, "رسم_تقدم_إتقان_مهارة", line,
                  [("دقة", "accuracy", 0)])
    first = _num(rows[0]["دقة"])
    out = []
    for r in rows:
        accuracy = _num(r["دقة"])
        if accuracy < 0 or accuracy > 100:
            raise SahlError(
                "دقة إتقان المهارة لازم 0..100", line)
        out.append({"اسم": r["اسم"], "دقة": _norm(accuracy),
                    "تحسن_عن_أول": mastery_gain(first, accuracy),
                    "مستوى": mastery_level(accuracy)})
    return out


def validate_heat(value, line=None):
    rows = _named(value, 1, 10, "رسم_حرارة_نشاط_أسبوعي", line,
                  [("صباح", "morning", 0),
                   ("مساء", "evening", 0)])
    out = []
    for r in rows:
        morning, evening = _num(r["صباح"]), _num(r["مساء"])
        if morning < 0 or evening < 0:
            raise SahlError(
                "نشاط الصباح والمساء ماينفعش يكون سالباً",
                line)
        out.append({"اسم": r["اسم"], "صباح": _norm(morning),
                    "مساء": _norm(evening),
                    "مجموع": heat_day_total(morning, evening),
                    "حصة_صباح": heat_morning_share(
                        morning, evening),
                    "حالة": heat_day_state(morning, evening)})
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


def validate_school_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_مدرسة", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض المدرسة لازم موجب والجاهز بين صفر والعدد")


def validate_desk_drawer(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_أدراج_مكتب", "أدراج", "مرتبة",
        "drawers", "sorted", 6,
        "أدراج المكتب لازم موجبة والمرتبة بين صفر وعددها")


def validate_coloring(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_خامات_تلوين", "عدد", "متوفر",
        "count", "available", 10,
        "عدد خامات التلوين لازم موجب والمتوفر بين صفر والعدد")


def validate_novel(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_قراءة_رواية", "فصول", "قرئت",
        "chapters", "read", 24,
        "فصول الرواية لازم موجبة والمقروءة بين صفر وعددها")


def validate_toys(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_ألعاب_أطفال", "ألعاب", "مرتبة",
        "toys", "sorted", 20,
        "ألعاب الأطفال لازم موجبة والمرتبة بين صفر وعددها")


def validate_fishing(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_صيد", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض الصيد لازم موجب والجاهز بين صفر والعدد")


def validate_bicycle_check(value, line=None):
    rows = _named(value, 1, 24, "لوحة_فحص_عجلة_هوائية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص العجلة لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_توزيع_أعمار", "age_distribution_value", "ageDistributionValue", 1, 1),
    ("حدث_توزيع_أعمار", "update_age_distribution", "updateAgeDistribution", 2, 2),
    ("أكبر_فئة_عمرية", "age_biggest_band", "ageBiggestBand", 1, 1),
    ("قيمة_قبل_بعد", "before_after_value", "beforeAfterValue", 1, 1),
    ("حدث_قبل_بعد", "update_before_after", "updateBeforeAfter", 2, 2),
    ("أكبر_تحسن_قبل_بعد", "before_after_best", "beforeAfterBest", 1, 1),
    ("قيمة_إتقان_مهارة", "mastery_value", "masteryValue", 1, 1),
    ("حدث_إتقان_مهارة", "update_mastery", "updateMastery", 2, 2),
    ("أعلى_دقة_إتقان", "mastery_top", "masteryTop", 1, 1),
    ("قيمة_حرارة_نشاط", "weekly_heat_value", "weeklyHeatValue", 1, 1),
    ("حدث_حرارة_نشاط", "update_weekly_heat", "updateWeeklyHeat", 2, 2),
    ("أنشط_يوم_أسبوع", "weekly_busiest_day", "weeklyBusiestDay", 1, 1),
    ("قيمة_تباعد_شبكة", "grid_spacing_value", "gridSpacingValue", 1, 1),
    ("عين_تباعد_شبكة", "set_grid_spacing", "setGridSpacing", 2, 2),
    ("تباعد_شبكة_منتقي", "grid_spacing_of", "gridSpacingOf", 1, 1),
    ("قيمة_شارة_تنبيه", "badge_size_value", "badgeSizeValue", 1, 1),
    ("عين_شارة_تنبيه", "set_badge_size", "setBadgeSize", 2, 2),
    ("حجم_شارة_منتقي", "badge_size_of", "badgeSizeOf", 1, 1),
    ("قيمة_ترويسة_صفحة", "page_header_value", "pageHeaderValue", 1, 1),
    ("عين_ترويسة_صفحة", "set_page_header", "setPageHeader", 2, 2),
    ("ارتفاع_ترويسة_منتقي", "page_header_of", "pageHeaderOf", 1, 1),
    ("قيمة_عمود_قراءة", "reading_column_value", "readingColumnValue", 1, 1),
    ("عين_عمود_قراءة", "set_reading_column", "setReadingColumn", 2, 2),
    ("عرض_عمود_منتقي", "reading_column_of", "readingColumnOf", 1, 1),
    ("قيمة_رمز_قاعة", "hall_code_value", "hallCodeValue", 1, 1),
    ("عين_رمز_قاعة", "set_hall_code", "setHallCode", 2, 2),
    ("هل_رمز_قاعة_صحيح", "hall_code_valid", "hallCodeValid", 1, 1),
    ("قيمة_مسافة_مشي", "walking_distance_value", "walkingDistanceValue", 1, 1),
    ("عين_مسافة_مشي", "set_walking_distance", "setWalkingDistance", 2, 2),
    ("وصف_مسافة_مشي_حقل", "walking_label_of", "walkingLabelOf", 1, 1),
    ("قيمة_رسم_أطفال", "kids_drawing_value", "kidsDrawingValue", 1, 1),
    ("احضر_لقاء_رسم", "attend_kids_drawing", "attendKidsDrawing", 1, 1),
    ("باقي_لقاءات_رسم_بطاقة", "kids_drawing_left_of", "kidsDrawingLeftOf", 1, 1),
    ("قيمة_حقيبة_مدرسة", "school_kit_value", "schoolKitValue", 1, 1),
    ("جهز_غرض_مدرسة", "prepare_school_item", "prepareSchoolItem", 2, 3),
    ("ناقص_حقيبة_مدرسة_لوحة", "school_kit_missing_of", "schoolKitMissingOf", 1, 1),
    ("قيمة_استئجار_عجلة", "city_bike_value", "cityBikeValue", 1, 1),
    ("بدل_جاهزية_عجلة", "toggle_city_bike_ready", "toggleCityBikeReady", 1, 1),
    ("إجمالي_عجلة_بطاقة", "city_bike_total_of", "cityBikeTotalOf", 1, 1),
    ("قيمة_أدراج_مكتب", "desk_drawer_value", "deskDrawerValue", 1, 1),
    ("رتب_درج_مكتب", "sort_desk_drawer", "sortDeskDrawer", 2, 3),
    ("باقي_أدراج_لوحة", "desk_drawer_left_of", "deskDrawerLeftOf", 1, 1),
    ("قيمة_مكتبة_حي", "neighborhood_library_value", "neighborhoodLibraryValue", 1, 1),
    ("استخدم_زيارة_مكتبة", "use_library_visit", "useLibraryVisit", 1, 1),
    ("باقي_زيارات_مكتبة_بطاقة", "neighborhood_library_left_of", "neighborhoodLibraryLeftOf", 1, 1),
    ("قيمة_خامات_تلوين", "coloring_value", "coloringValue", 1, 1),
    ("وفر_خامة_تلوين", "stock_coloring_item", "stockColoringItem", 2, 3),
    ("ناقص_خامات_تلوين_لوحة", "coloring_missing_of", "coloringMissingOf", 1, 1),
    ("قيمة_عضوية_شطرنج", "chess_value", "chessValue", 1, 1),
    ("العب_مباراة_شطرنج", "play_chess_match", "playChessMatch", 1, 1),
    ("باقي_مباريات_شطرنج_بطاقة", "chess_membership_left_of", "chessMembershipLeftOf", 1, 1),
    ("قيمة_قراءة_رواية", "novel_board_value", "novelBoardValue", 1, 1),
    ("تقدم_فصل_رواية", "advance_novel_chapter", "advanceNovelChapter", 2, 3),
    ("باقي_فصول_رواية_لوحة", "novel_board_left_of", "novelBoardLeftOf", 1, 1),
    ("قيمة_غرفة_مذاكرة", "study_room_value", "studyRoomValue", 1, 1),
    ("بدل_تأكيد_مذاكرة", "toggle_study_room_confirm", "toggleStudyRoomConfirm", 1, 1),
    ("باقي_مذاكرة_بطاقة", "study_room_balance_of", "studyRoomBalanceOf", 1, 1),
    ("قيمة_ألعاب_أطفال", "toys_value", "toysValue", 1, 1),
    ("رتب_لعبة_طفل", "sort_toy", "sortToy", 2, 3),
    ("باقي_ألعاب_لوحة", "toys_left_of", "toysLeftOf", 1, 1),
    ("قيمة_رحلة_واحة", "oasis_trip_value", "oasisTripValue", 1, 1),
    ("بدل_جاهزية_رحلة_واحة", "toggle_oasis_ready", "toggleOasisReady", 1, 1),
    ("إجمالي_رحلة_واحة_بطاقة", "oasis_total_of", "oasisTotalOf", 1, 1),
    ("قيمة_عدة_صيد", "fishing_value", "fishingValue", 1, 1),
    ("جهز_غرض_صيد", "prepare_fishing_item", "prepareFishingItem", 2, 3),
    ("ناقص_عدة_صيد_لوحة", "fishing_missing_of", "fishingMissingOf", 1, 1),
    ("قيمة_ملعب_خماسي", "futsal_value", "futsalValue", 1, 1),
    ("بدل_تأكيد_خماسي", "toggle_futsal_confirm", "toggleFutsalConfirm", 1, 1),
    ("إجمالي_ملعب_بطاقة", "futsal_total_of", "futsalTotalOf", 1, 1),
    ("قيمة_فحص_عجلة", "bicycle_check_value", "bicycleCheckValue", 1, 1),
    ("بدل_تم_فحص_عجلة", "toggle_bicycle_check_done", "toggleBicycleCheckDone", 2, 2),
    ("متأخرات_فحص_عجلة_لوحة", "bicycle_overdue_of", "bicycleOverdueOf", 1, 1),
    ("إجمالي_أفراد_فئات", "age_total", "ageTotal", 1, 1),
    ("حصة_فئة_عمرية", "age_share", "ageShare", 2, 2),
    ("وصف_فئة_عمرية", "age_band_label", "ageBandLabel", 2, 2),
    ("فرق_قبل_بعد", "before_after_diff", "beforeAfterDiff", 2, 2),
    ("نسبة_تغير_قبل_بعد", "before_after_percent", "beforeAfterPercent", 2, 2),
    ("اتجاه_قبل_بعد", "before_after_direction", "beforeAfterDirection", 2, 2),
    ("تحسن_دقة_إتقان", "mastery_gain", "masteryGain", 2, 2),
    ("مستوى_إتقان_دقة", "mastery_level", "masteryLevel", 1, 1),
    ("متوسط_دقة_إتقان", "mastery_average", "masteryAverage", 1, 1),
    ("مجموع_نشاط_يوم", "heat_day_total", "heatDayTotal", 2, 2),
    ("حصة_صباح_نشاط", "heat_morning_share", "heatMorningShare", 2, 2),
    ("حالة_نشاط_يوم", "heat_day_state", "heatDayState", 2, 2),
    ("تباعد_شبكة_قيمة", "grid_spacing_dp", "gridSpacingDp", 1, 1),
    ("حجم_شارة_تنبيه_قيمة", "badge_size_dp", "badgeSizeDp", 1, 1),
    ("ارتفاع_ترويسة_قيمة", "page_header_dp", "pageHeaderDp", 1, 1),
    ("عرض_عمود_قراءة_قيمة", "reading_column_dp", "readingColumnDp", 1, 1),
    ("نظف_رمز_قاعة_محاضرة", "normalize_hall_code", "normalizeHallCode", 1, 1),
    ("هل_رمز_قاعة_شكلي", "is_valid_hall_code", "isValidHallCode", 1, 1),
    ("رقم_قاعة_محاضرة", "hall_code_number", "hallCodeNumber", 1, 1),
    ("وصف_مسافة_مشي_يدوية", "walking_label", "walkingLabel", 1, 1),
    ("باقي_عن_هدف_مشي", "walking_left", "walkingLeft", 1, 1),
    ("لقاءات_رسم_باقية", "kids_drawing_sessions_left", "kidsDrawingSessionsLeft", 2, 2),
    ("سعر_لقاء_رسم", "kids_drawing_session_price", "kidsDrawingSessionPrice", 2, 2),
    ("أغراض_مدرسة_ناقصة", "school_items_missing", "schoolItemsMissing", 1, 1),
    ("نسبة_تجهيز_حقيبة_مدرسة", "school_kit_percent", "schoolKitPercent", 1, 1),
    ("إجمالي_استئجار_عجلة", "city_bike_total", "cityBikeTotal", 3, 3),
    ("نصيب_عجلة_استئجار", "city_bike_share", "cityBikeShare", 3, 3),
    ("أدراج_مكتب_باقية", "desk_drawers_left", "deskDrawersLeft", 1, 1),
    ("نسبة_ترتيب_أدراج", "desk_drawer_percent", "deskDrawerPercent", 1, 1),
    ("زيارات_مكتبة_باقية", "library_left", "libraryLeft", 2, 2),
    ("سعر_زيارة_مكتبة", "library_price", "libraryPrice", 2, 2),
    ("خامات_تلوين_ناقصة", "coloring_items_missing", "coloringItemsMissing", 1, 1),
    ("نسبة_توفر_تلوين", "coloring_stock_percent", "coloringStockPercent", 1, 1),
    ("مباريات_شطرنج_باقية", "chess_matches_left", "chessMatchesLeft", 2, 2),
    ("سعر_مباراة_شطرنج", "chess_match_price", "chessMatchPrice", 2, 2),
    ("فصول_رواية_باقية", "novel_chapters_left", "novelChaptersLeft", 1, 1),
    ("نسبة_قراءة_رواية", "novel_percent", "novelPercent", 1, 1),
    ("إجمالي_غرفة_مذاكرة", "study_room_total", "studyRoomTotal", 2, 2),
    ("باقي_حساب_مذاكرة", "study_room_balance", "studyRoomBalance", 3, 3),
    ("ألعاب_أطفال_باقية", "toys_left_count", "toysLeftCount", 1, 1),
    ("نسبة_ترتيب_ألعاب", "toys_sorting_percent", "toysSortingPercent", 1, 1),
    ("إجمالي_رحلة_واحة_وجبات", "oasis_trip_total", "oasisTripTotal", 4, 4),
    ("نصيب_راكب_واحة", "oasis_passenger_share", "oasisPassengerShare", 4, 4),
    ("أغراض_صيد_ناقصة", "fishing_items_missing", "fishingItemsMissing", 1, 1),
    ("نسبة_تجهيز_صيد", "fishing_kit_percent", "fishingKitPercent", 1, 1),
    ("إجمالي_حجز_ملعب", "futsal_total", "futsalTotal", 3, 3),
    ("نصيب_ملعب_حجز", "futsal_share", "futsalShare", 3, 3),
    ("فحوص_عجلة_متأخرة", "bicycle_checks_overdue", "bicycleChecksOverdue", 1, 1),
    ("أقرب_فحص_عجلة", "bicycle_next_check", "bicycleNextCheck", 1, 1),
    ("مكونات_أندرويد_أو", "android_aw_components", "androidAwComponents", 0, 0),
]
WAVE_AW_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_AW_ARITY[_ar] = (_lo, _hi, f"SahlWaveAW.{_java}")
    WAVE_AW_ARITY[_en] = (_lo, _hi, f"SahlWaveAW.{_java}")

_CONTAINER_SPECS = [
    ("رسم_توزيع_أعمار_فئات", "age_distribution_chart", "ageDistributionChart"),
    ("رسم_مقارنة_قبل_بعد", "before_after_compare_chart", "beforeAfterCompareChart"),
    ("رسم_تقدم_إتقان_مهارة", "mastery_progress_chart", "masteryProgressChart"),
    ("رسم_حرارة_نشاط_أسبوعي", "weekly_heat_chart", "weeklyHeatChart"),
    ("منتقي_تباعد_شبكة_بطاقات", "grid_spacing_picker", "gridSpacingPicker"),
    ("منتقي_حجم_شارة_تنبيه", "badge_size_picker", "badgeSizePicker"),
    ("منتقي_ارتفاع_ترويسة_صفحة", "page_header_height_picker", "pageHeaderHeightPicker"),
    ("منتقي_عرض_عمود_قراءة", "reading_column_picker", "readingColumnPicker"),
    ("حقل_رمز_قاعة_محاضرة", "lecture_hall_input", "lectureHallInput"),
    ("حقل_مسافة_مشي_يدوية", "manual_walking_input", "manualWalkingInput"),
    ("بطاقة_دورة_رسم_أطفال", "kids_drawing_card", "kidsDrawingCard"),
    ("لوحة_تجهيز_حقيبة_مدرسة", "school_kit_board", "schoolKitBoard"),
    ("بطاقة_استئجار_عجلة_مدينة", "city_bike_card", "cityBikeCard"),
    ("لوحة_تنظيم_أدراج_مكتب", "desk_drawer_board", "deskDrawerBoard"),
    ("بطاقة_اشتراك_مكتبة_حي", "neighborhood_library_card", "neighborhoodLibraryCard"),
    ("لوحة_جرد_خامات_تلوين", "coloring_supplies_board", "coloringSuppliesBoard"),
    ("بطاقة_عضوية_شطرنج_حي", "chess_membership_card", "chessMembershipCard"),
    ("لوحة_متابعة_قراءة_رواية", "novel_reading_board", "novelReadingBoard"),
    ("بطاقة_حجز_غرفة_مذاكرة", "study_room_booking_card", "studyRoomBookingCard"),
    ("لوحة_ترتيب_ألعاب_أطفال", "toys_board", "toysBoard"),
    ("بطاقة_رحلة_واحة", "oasis_trip_card", "oasisTripCard"),
    ("لوحة_تجهيز_عدة_صيد", "fishing_kit_board", "fishingKitBoard"),
    ("بطاقة_حجز_ملعب_خماسي", "futsal_court_card", "futsalCourtCard"),
    ("لوحة_فحص_عجلة_هوائية", "bicycle_check_board", "bicycleCheckBoard"),
]
WAVE_AW_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_AW_CONTAINER[_ar] = f"SahlWaveAW.{_java}"
    WAVE_AW_CONTAINER[_en] = f"SahlWaveAW.{_java}"
ANDROID_AW_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_aw(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات AT."""
    list_checks = {
        "رسم_توزيع_أعمار_فئات": validate_age,
        "age_distribution_chart": validate_age,
        "رسم_مقارنة_قبل_بعد": validate_before_after,
        "before_after_compare_chart": validate_before_after,
        "رسم_تقدم_إتقان_مهارة": validate_mastery,
        "mastery_progress_chart": validate_mastery,
        "رسم_حرارة_نشاط_أسبوعي": validate_heat,
        "weekly_heat_chart": validate_heat,
        "لوحة_تجهيز_حقيبة_مدرسة": validate_school_bag,
        "school_kit_board": validate_school_bag,
        "لوحة_تنظيم_أدراج_مكتب": validate_desk_drawer,
        "desk_drawer_board": validate_desk_drawer,
        "لوحة_جرد_خامات_تلوين": validate_coloring,
        "coloring_supplies_board": validate_coloring,
        "لوحة_متابعة_قراءة_رواية": validate_novel,
        "novel_reading_board": validate_novel,
        "لوحة_ترتيب_ألعاب_أطفال": validate_toys,
        "toys_board": validate_toys,
        "لوحة_تجهيز_عدة_صيد": validate_fishing,
        "fishing_kit_board": validate_fishing,
        "لوحة_فحص_عجلة_هوائية": validate_bicycle_check,
        "bicycle_check_board": validate_bicycle_check,
    }
    option_checks = {
        "منتقي_تباعد_شبكة_بطاقات": lambda v: grid_spacing_dp(v) >= 0,
        "grid_spacing_picker":
            lambda v: grid_spacing_dp(v) >= 0,
        "منتقي_حجم_شارة_تنبيه": lambda v: badge_size_dp(v) >= 0,
        "badge_size_picker": lambda v: badge_size_dp(v) >= 0,
        "منتقي_ارتفاع_ترويسة_صفحة": lambda v: page_header_dp(v) >= 0,
        "page_header_height_picker": lambda v: page_header_dp(v) >= 0,
        "منتقي_عرض_عمود_قراءة": lambda v: reading_column_dp(v) >= 0,
        "reading_column_picker": lambda v: reading_column_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_دورة_رسم_أطفال", "kids_drawing_card"), 1,
         lambda v: v > 0, "لقاءات دورة الرسم لازم تكون موجبة"),
        (("بطاقة_استئجار_عجلة_مدينة", "city_bike_card"), 1,
         lambda v: 1 <= v <= 24, "ساعات استئجار العجلة لازم 1..24"),
        (("بطاقة_اشتراك_مكتبة_حي", "neighborhood_library_card"), 1,
         lambda v: v > 0, "زيارات مكتبة الحي لازم تكون موجبة"),
        (("بطاقة_عضوية_شطرنج_حي", "chess_membership_card"), 1,
         lambda v: v > 0, "مباريات عضوية الشطرنج لازم تكون موجبة"),
        (("بطاقة_حجز_غرفة_مذاكرة", "study_room_booking_card"), 1,
         lambda v: 1 <= v <= 20, "مقاعد غرفة المذاكرة لازم 1..20"),
        (("بطاقة_رحلة_واحة", "oasis_trip_card"), 1,
         lambda v: 1 <= v <= 60, "ركاب رحلة الواحة لازم 1..60"),
        (("بطاقة_حجز_ملعب_خماسي", "futsal_court_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات حجز الملعب لازم 1..12"),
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
                if name in ("حقل_رمز_قاعة_محاضرة",
                            "lecture_hall_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_hall(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_قاعة_محاضرة رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_مسافة_مشي_يدوية",
                            "manual_walking_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 0 <= weight <= 60:
                        errors.append(SahlError(
                            "مسافة المشي اليدوية لازم 0..60",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_aw_builtins(out=None, call_value=None):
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
        h = {"__uiAW": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiAW") in kinds:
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

    (b_age, b_age_value, b_age_update,
     b_age_top) = chart("رسم_توزيع_أعمار_فئات",
                        validate_age, "نسبة")
    (b_before, b_before_value, b_before_update,
     b_before_top) = chart("رسم_مقارنة_قبل_بعد",
                          validate_before_after, "فرق")
    (b_mastery, b_mastery_value, b_mastery_update,
     b_mastery_top) = chart("رسم_تقدم_إتقان_مهارة",
                         validate_mastery, "دقة")
    (b_heat, b_heat_value, b_heat_update,
     b_heat_top) = chart("رسم_حرارة_نشاط_أسبوعي",
                           validate_heat, "مجموع")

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

    (b_grid, b_grid_value,
     b_grid_set) = option_picker("منتقي_تباعد_شبكة_بطاقات",
                                   GRID_SPACINGS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_حجم_شارة_تنبيه",
                                 BADGE_SIZES)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_ارتفاع_ترويسة_صفحة", PAGE_HEADER_HEIGHTS)
    (b_reading, b_reading_value,
     b_reading_set) = option_picker("منتقي_عرض_عمود_قراءة",
                                READING_COLUMN_WIDTHS)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_hall(a, line):
        arity(a, 1, 3, "حقل_رمز_قاعة_محاضرة", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_hall(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز القاعة لازم بصيغة H12", line)
        show(f"[حقل_رمز_قاعة_محاضرة: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_قاعة_محاضرة", title=title,
                      value=value, __cb=cb)

    def b_hall_set(a, line):
        arity(a, 2, 2, "عين_رمز_قاعة", line)
        h = as_handle(a[0], ("حقل_رمز_قاعة_محاضرة",),
                      "عين_رمز_قاعة", line)
        raw = _text(a[1])
        value = normalize_hall(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز القاعة لازم بصيغة H12", line)
        return set_value(h, "value", value, line)

    def _parse_walking(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "مسافة المشي لازم رقماً بين 0 و60", line)
        v = _num(value)
        if v < 0 or v > 60:
            raise SahlError(
                "مسافة المشي اليدوية لازم 0..60", line)
        return _norm(v)

    def _walking_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": walking_label(v),
                "باقي": walking_left(v), "مدخلة": True}

    def b_walking(a, line):
        arity(a, 1, 3, "حقل_مسافة_مشي_يدوية", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_walking(a[1], line) if len(a) > 1 else None
        show(f"[حقل_مسافة_مشي_يدوية: {title} = "
             f"{_walking_dict(v)['وصف']}]")
        return handle("حقل_مسافة_مشي_يدوية", title=title,
                      value=v, __cb=cb)

    def b_walking_value(a, line):
        arity(a, 1, 1, "قيمة_مسافة_مشي", line)
        h = as_handle(a[0], ("حقل_مسافة_مشي_يدوية",),
                      "قيمة_مسافة_مشي", line)
        return _walking_dict(h["value"])

    def b_walking_set(a, line):
        arity(a, 2, 2, "عين_مسافة_مشي", line)
        h = as_handle(a[0], ("حقل_مسافة_مشي_يدوية",),
                      "عين_مسافة_مشي", line)
        v = _parse_walking(a[1], line)
        if h["value"] != v:
            h["value"] = v
            fire(h, _walking_dict(v), line)
        return _walking_dict(v)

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

    (b_school, b_school_kit_value, b_school_metric) = board(
        "لوحة_تجهيز_حقيبة_مدرسة", validate_school_bag, school_missing)
    (b_drawer, b_desk_drawer_value, b_drawer_metric) = board(
        "لوحة_تنظيم_أدراج_مكتب", validate_desk_drawer, drawer_left)
    (b_coloring, b_coloring_value, b_coloring_metric) = board(
        "لوحة_جرد_خامات_تلوين", validate_coloring, coloring_missing)
    (b_novel, b_novel_board_value, b_novel_metric) = board(
        "لوحة_متابعة_قراءة_رواية", validate_novel, novel_left)
    (b_toys, b_toys_value, b_toys_metric) = board(
        "لوحة_ترتيب_ألعاب_أطفال", validate_toys, toys_left)
    (b_fishing, b_fishing_value, b_fishing_metric) = board(
        "لوحة_تجهيز_عدة_صيد", validate_fishing, fishing_missing)
    (b_bicycle, b_bicycle_check_value, b_bicycle_metric) = board(
        "لوحة_فحص_عجلة_هوائية", validate_bicycle_check,
        bicycle_overdue)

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
        if kind == "بطاقة_دورة_رسم_أطفال":
            need(_num(s["لقاءات"]) > 0,
                 "لقاءات دورة الرسم لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["لقاءات"]),
                 "لقاءات دورة الرسم المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دورة الرسم ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_عجلة_مدينة":
            need(1 <= _num(s["ساعات"]) <= 24,
                 "ساعات استئجار العجلة لازم 1..24")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["عجل"]) > 0,
                 "سعر ساعة العجلة وعددها لازم موجبين")
        elif kind == "بطاقة_اشتراك_مكتبة_حي":
            need(_num(s["زيارات"]) > 0,
                 "زيارات مكتبة الحي لازم تكون موجبة")
            need(0 <= _num(s["استخدم"]) <= _num(s["زيارات"]),
                 "زيارات مكتبة الحي المستخدمة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر اشتراك مكتبة الحي ماينفعش سالباً")
        elif kind == "بطاقة_عضوية_شطرنج_حي":
            need(_num(s["مباريات"]) > 0,
                 "مباريات عضوية الشطرنج لازم تكون موجبة")
            need(0 <= _num(s["لعب"]) <= _num(s["مباريات"]),
                 "مباريات عضوية الشطرنج الملعوبة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر عضوية الشطرنج ماينفعش سالباً")
        elif kind == "بطاقة_حجز_غرفة_مذاكرة":
            need(1 <= _num(s["مقاعد"]) <= 20,
                 "مقاعد غرفة المذاكرة لازم 1..20")
            need(_num(s["سعر_مقعد"]) >= 0,
                 "سعر مقعد غرفة المذاكرة ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= study_room_total(s["مقاعد"], s["سعر_مقعد"]),
                 "عربون غرفة المذاكرة لازم بين صفر والإجمالي")
        elif kind == "بطاقة_رحلة_واحة":
            need(1 <= _num(s["ركاب"]) <= 60,
                 "ركاب رحلة الواحة لازم 1..60")
            need(_num(s["سعر_راكب"]) >= 0
                 and _num(s["وجبات"]) >= 0
                 and _num(s["سعر_وجبة"]) >= 0,
                 "أسعار رحلة الواحة ووجباتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_ملعب_خماسي":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات حجز الملعب لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["ملاعب"]) > 0,
                 "سعر ساعة الملعب وعدد الملاعب لازم موجبين")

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

    (b_drawing, b_drawing_value, b_drawing_act,
     b_drawing_metric) = card(
        "بطاقة_دورة_رسم_أطفال",
        ["لقاءات", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "لقاءات": int(_num(s["لقاءات"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": drawing_left(s["لقاءات"], s["حضر"]),
                   "سعر_لقاء": drawing_price(s["سعر"],
                                              s["لقاءات"]),
                   "نسبة": _percent(s["حضر"], s["لقاءات"])},
        lambda s: drawing_left(s["لقاءات"], s["حضر"]),
        increment_field("حضر", "لقاءات"), False)
    (b_bike, b_bike_value, b_bike_act,
     b_bike_metric) = card(
        "بطاقة_استئجار_عجلة_مدينة",
        ["ساعات", "سعر_ساعة", "عجل", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "عجل": int(_num(s["عجل"])),
                   "إجمالي": bike_total(
                       s["ساعات"], s["سعر_ساعة"], s["عجل"]),
                   "نصيب_عجلة": bike_share(
                       s["ساعات"], s["سعر_ساعة"], s["عجل"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: bike_total(s["ساعات"], s["سعر_ساعة"],
                             s["عجل"]),
        toggle_field("جاهز"), True)
    (b_library, b_library_value, b_library_act,
     b_library_metric) = card(
        "بطاقة_اشتراك_مكتبة_حي",
        ["زيارات", "استخدم", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "زيارات": int(_num(s["زيارات"])),
                   "استخدم": int(_num(s["استخدم"])),
                   "باقية": library_left(s["زيارات"],
                                          s["استخدم"]),
                   "سعر_زيارة": library_price(s["سعر"],
                                               s["زيارات"]),
                   "نسبة": _percent(s["استخدم"], s["زيارات"])},
        lambda s: library_left(s["زيارات"], s["استخدم"]),
        increment_field("استخدم", "زيارات"), False)
    (b_chess, b_chess_value, b_chess_act,
     b_chess_metric) = card(
        "بطاقة_عضوية_شطرنج_حي",
        ["مباريات", "لعب", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "مباريات": int(_num(s["مباريات"])),
                   "لعب": int(_num(s["لعب"])),
                   "باقية": chess_left(s["مباريات"], s["لعب"]),
                   "سعر_مباراة": chess_price(s["سعر"],
                                              s["مباريات"]),
                   "نسبة": _percent(s["لعب"], s["مباريات"])},
        lambda s: chess_left(s["مباريات"], s["لعب"]),
        increment_field("لعب", "مباريات"), False)
    (b_study, b_study_value, b_study_act,
     b_study_metric) = card(
        "بطاقة_حجز_غرفة_مذاكرة",
        ["مقاعد", "سعر_مقعد", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مقاعد": int(_num(s["مقاعد"])),
                   "إجمالي": study_room_total(
                       s["مقاعد"], s["سعر_مقعد"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": study_room_balance(
                       s["مقاعد"], s["سعر_مقعد"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       study_room_total(s["مقاعد"],
                                        s["سعر_مقعد"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: study_room_balance(s["مقاعد"],
                                     s["سعر_مقعد"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_oasis, b_oasis_value, b_oasis_act,
     b_oasis_metric) = card(
        "بطاقة_رحلة_واحة",
        ["ركاب", "سعر_راكب", "وجبات", "سعر_وجبة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ركاب": int(_num(s["ركاب"])),
                   "وجبات": int(_num(s["وجبات"])),
                   "إجمالي": oasis_total(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "نصيب_راكب": oasis_share(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: oasis_total(s["ركاب"], s["سعر_راكب"],
                              s["وجبات"], s["سعر_وجبة"]),
        toggle_field("جاهز"), True)
    (b_futsal, b_futsal_value, b_futsal_act,
     b_futsal_metric) = card(
        "بطاقة_حجز_ملعب_خماسي",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": futsal_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_ملعب": futsal_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: futsal_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_age, "رسم_توزيع_أعمار_فئات"),
        (b_before, "رسم_مقارنة_قبل_بعد"),
        (b_mastery, "رسم_تقدم_إتقان_مهارة"),
        (b_heat, "رسم_حرارة_نشاط_أسبوعي"),
        (b_grid, "منتقي_تباعد_شبكة_بطاقات"),
        (b_badge, "منتقي_حجم_شارة_تنبيه"),
        (b_header, "منتقي_ارتفاع_ترويسة_صفحة"),
        (b_reading, "منتقي_عرض_عمود_قراءة"),
        (b_hall, "حقل_رمز_قاعة_محاضرة"),
        (b_walking, "حقل_مسافة_مشي_يدوية"),
        (b_drawing, "بطاقة_دورة_رسم_أطفال"),
        (b_school, "لوحة_تجهيز_حقيبة_مدرسة"),
        (b_bike, "بطاقة_استئجار_عجلة_مدينة"),
        (b_drawer, "لوحة_تنظيم_أدراج_مكتب"),
        (b_library, "بطاقة_اشتراك_مكتبة_حي"),
        (b_coloring, "لوحة_جرد_خامات_تلوين"),
        (b_chess, "بطاقة_عضوية_شطرنج_حي"),
        (b_novel, "لوحة_متابعة_قراءة_رواية"),
        (b_study, "بطاقة_حجز_غرفة_مذاكرة"),
        (b_toys, "لوحة_ترتيب_ألعاب_أطفال"),
        (b_oasis, "بطاقة_رحلة_واحة"),
        (b_fishing, "لوحة_تجهيز_عدة_صيد"),
        (b_futsal, "بطاقة_حجز_ملعب_خماسي"),
        (b_bicycle, "لوحة_فحص_عجلة_هوائية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_توزيع_أعمار": b_age_value,
        "حدث_توزيع_أعمار": b_age_update,
        "أكبر_فئة_عمرية": b_age_top,
        "قيمة_قبل_بعد": b_before_value,
        "حدث_قبل_بعد": b_before_update,
        "أكبر_تحسن_قبل_بعد": b_before_top,
        "قيمة_إتقان_مهارة": b_mastery_value,
        "حدث_إتقان_مهارة": b_mastery_update,
        "أعلى_دقة_إتقان": b_mastery_top,
        "قيمة_حرارة_نشاط": b_heat_value,
        "حدث_حرارة_نشاط": b_heat_update,
        "أنشط_يوم_أسبوع": b_heat_top,
        "قيمة_تباعد_شبكة": b_grid_value,
        "عين_تباعد_شبكة": b_grid_set,
        "تباعد_شبكة_منتقي": derived(b_grid_value,
                                     grid_spacing_dp),
        "قيمة_شارة_تنبيه": b_badge_value,
        "عين_شارة_تنبيه": b_badge_set,
        "حجم_شارة_منتقي": derived(b_badge_value, badge_size_dp),
        "قيمة_ترويسة_صفحة": b_header_value,
        "عين_ترويسة_صفحة": b_header_set,
        "ارتفاع_ترويسة_منتقي": derived(b_header_value, page_header_dp),
        "قيمة_عمود_قراءة": b_reading_value,
        "عين_عمود_قراءة": b_reading_set,
        "عرض_عمود_منتقي": derived(b_reading_value, reading_column_dp),
        "قيمة_رمز_قاعة": lambda a, line: as_handle(
            a[0], ("حقل_رمز_قاعة_محاضرة",), "قيمة_رمز_قاعة",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_قاعة",
                                        line) else None,
        "عين_رمز_قاعة": b_hall_set,
        "هل_رمز_قاعة_صحيح": lambda a, line: is_valid_hall(
            as_handle(a[0], ("حقل_رمز_قاعة_محاضرة",),
                      "هل_رمز_قاعة_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_قاعة_صحيح", line) else None,
        "قيمة_مسافة_مشي": b_walking_value,
        "عين_مسافة_مشي": b_walking_set,
        "وصف_مسافة_مشي_حقل": lambda a, line:
            b_walking_value(a, line)["وصف"],
        "قيمة_رسم_أطفال": b_drawing_value,
        "احضر_لقاء_رسم": b_drawing_act,
        "باقي_لقاءات_رسم_بطاقة": b_drawing_metric,
        "قيمة_حقيبة_مدرسة": b_school_kit_value,
        "جهز_غرض_مدرسة": add_amount(
            "لوحة_تجهيز_حقيبة_مدرسة", validate_school_bag,
            "جاهز", "عدد", "جهز_غرض_مدرسة"),
        "ناقص_حقيبة_مدرسة_لوحة": b_school_metric,
        "قيمة_استئجار_عجلة": b_bike_value,
        "بدل_جاهزية_عجلة": b_bike_act,
        "إجمالي_عجلة_بطاقة": b_bike_metric,
        "قيمة_أدراج_مكتب": b_desk_drawer_value,
        "رتب_درج_مكتب": add_amount(
            "لوحة_تنظيم_أدراج_مكتب", validate_desk_drawer,
            "مرتبة", "أدراج", "رتب_درج_مكتب"),
        "باقي_أدراج_لوحة": b_drawer_metric,
        "قيمة_مكتبة_حي": b_library_value,
        "استخدم_زيارة_مكتبة": b_library_act,
        "باقي_زيارات_مكتبة_بطاقة": b_library_metric,
        "قيمة_خامات_تلوين": b_coloring_value,
        "وفر_خامة_تلوين": add_amount(
            "لوحة_جرد_خامات_تلوين", validate_coloring,
            "متوفر", "عدد", "وفر_خامة_تلوين"),
        "ناقص_خامات_تلوين_لوحة": b_coloring_metric,
        "قيمة_عضوية_شطرنج": b_chess_value,
        "العب_مباراة_شطرنج": b_chess_act,
        "باقي_مباريات_شطرنج_بطاقة": b_chess_metric,
        "قيمة_قراءة_رواية": b_novel_board_value,
        "تقدم_فصل_رواية": add_amount(
            "لوحة_متابعة_قراءة_رواية", validate_novel,
            "قرئت", "فصول", "تقدم_فصل_رواية"),
        "باقي_فصول_رواية_لوحة": b_novel_metric,
        "قيمة_غرفة_مذاكرة": b_study_value,
        "بدل_تأكيد_مذاكرة": b_study_act,
        "باقي_مذاكرة_بطاقة": b_study_metric,
        "قيمة_ألعاب_أطفال": b_toys_value,
        "رتب_لعبة_طفل": add_amount(
            "لوحة_ترتيب_ألعاب_أطفال", validate_toys,
            "مرتبة", "ألعاب", "رتب_لعبة_طفل"),
        "باقي_ألعاب_لوحة": b_toys_metric,
        "قيمة_رحلة_واحة": b_oasis_value,
        "بدل_جاهزية_رحلة_واحة": b_oasis_act,
        "إجمالي_رحلة_واحة_بطاقة": b_oasis_metric,
        "قيمة_عدة_صيد": b_fishing_value,
        "جهز_غرض_صيد": add_amount(
            "لوحة_تجهيز_عدة_صيد", validate_fishing,
            "جاهز", "عدد", "جهز_غرض_صيد"),
        "ناقص_عدة_صيد_لوحة": b_fishing_metric,
        "قيمة_ملعب_خماسي": b_futsal_value,
        "بدل_تأكيد_خماسي": b_futsal_act,
        "إجمالي_ملعب_بطاقة": b_futsal_metric,
        "قيمة_فحص_عجلة": b_bicycle_check_value,
        "بدل_تم_فحص_عجلة": toggle_done(
            "لوحة_فحص_عجلة_هوائية", validate_bicycle_check, True),
        "متأخرات_فحص_عجلة_لوحة": b_bicycle_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_أفراد_فئات", age_total, 1),
        ("حصة_فئة_عمرية", age_share, 2),
        ("وصف_فئة_عمرية", age_band_label, 2),
        ("فرق_قبل_بعد", before_after_diff, 2),
        ("نسبة_تغير_قبل_بعد", before_after_percent, 2),
        ("اتجاه_قبل_بعد", before_after_direction, 2),
        ("تحسن_دقة_إتقان", mastery_gain, 2),
        ("مستوى_إتقان_دقة", mastery_level, 1),
        ("متوسط_دقة_إتقان", mastery_average, 1),
        ("مجموع_نشاط_يوم", heat_day_total, 2),
        ("حصة_صباح_نشاط", heat_morning_share, 2),
        ("حالة_نشاط_يوم", heat_day_state, 2),
        ("تباعد_شبكة_قيمة", grid_spacing_dp, 1),
        ("حجم_شارة_تنبيه_قيمة", badge_size_dp, 1),
        ("ارتفاع_ترويسة_قيمة", page_header_dp, 1),
        ("عرض_عمود_قراءة_قيمة", reading_column_dp, 1),
        ("نظف_رمز_قاعة_محاضرة", normalize_hall, 1),
        ("هل_رمز_قاعة_شكلي", is_valid_hall, 1),
        ("رقم_قاعة_محاضرة", hall_number, 1),
        ("وصف_مسافة_مشي_يدوية", walking_label, 1),
        ("باقي_عن_هدف_مشي", walking_left, 1),
        ("لقاءات_رسم_باقية", drawing_left, 2),
        ("سعر_لقاء_رسم", drawing_price, 2),
        ("أغراض_مدرسة_ناقصة", school_missing, 1),
        ("نسبة_تجهيز_حقيبة_مدرسة", school_percent, 1),
        ("إجمالي_استئجار_عجلة", bike_total, 3),
        ("نصيب_عجلة_استئجار", bike_share, 3),
        ("أدراج_مكتب_باقية", drawer_left, 1),
        ("نسبة_ترتيب_أدراج", drawer_percent, 1),
        ("زيارات_مكتبة_باقية", library_left, 2),
        ("سعر_زيارة_مكتبة", library_price, 2),
        ("خامات_تلوين_ناقصة", coloring_missing, 1),
        ("نسبة_توفر_تلوين", coloring_percent, 1),
        ("مباريات_شطرنج_باقية", chess_left, 2),
        ("سعر_مباراة_شطرنج", chess_price, 2),
        ("فصول_رواية_باقية", novel_left, 1),
        ("نسبة_قراءة_رواية", novel_percent, 1),
        ("إجمالي_غرفة_مذاكرة", study_room_total, 2),
        ("باقي_حساب_مذاكرة", study_room_balance, 3),
        ("ألعاب_أطفال_باقية", toys_left, 1),
        ("نسبة_ترتيب_ألعاب", toys_percent, 1),
        ("إجمالي_رحلة_واحة_وجبات", oasis_total, 4),
        ("نصيب_راكب_واحة", oasis_share, 4),
        ("أغراض_صيد_ناقصة", fishing_missing, 1),
        ("نسبة_تجهيز_صيد", fishing_percent, 1),
        ("إجمالي_حجز_ملعب", futsal_total, 3),
        ("نصيب_ملعب_حجز", futsal_share, 3),
        ("فحوص_عجلة_متأخرة", bicycle_overdue, 1),
        ("أقرب_فحص_عجلة", bicycle_next, 1),
        ("مكونات_أندرويد_أو",
         lambda: list(ANDROID_AW_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
