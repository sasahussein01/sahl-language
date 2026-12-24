"""موجة AK — أندرويد وتصميم: أعمدة مصفوفة نقاط ومنحنى تراكمي
مظلل وأشرطة تقدم متوازية ودوائر هدف متدرجة (Canvas)،
منتقيات ظل بطاقة وتباعد أقسام وحجم عنوان قسم ولون شارة حالة،
حقلا رقم حجز فندق وحرارة جسم يدوي، وبطاقات ولوحات (قاعة
مؤتمرات/صيانة أسانسير/حمام سباحة/شنطة مدرسة/طبيب أسنان/
نباتات شرفة/حديقة حيوان/تمارين تنفس/ملعب تنس/كلمات
إنجليزية/مجلة شهرية/مكتبة بيت/رحلة نيلية/تحدي خطوات).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveAK.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حجز
قاعة ولا شركة صيانة ولا حمام سباحة ولا مدرسة ولا طبيب
ولا حديقة حيوان ولا ملعب ولا مجلة ولا رحلة نيلية حقيقية؛
الظل والتباعد وحجم العنوان ولون الشارة قيم معلنة تطبقها
على مكوناتك، ورقم الحجز تنسيق شكلي مش تحقق من فندق،
ووصف الحرارة من رقم مدخل يدوياً مش قياس طبي ولا تشخيص؛
الزجاج تدرج شفاف بلمعة وحدود، والضبابية الخلفية الحقيقية
في زجاج_سائل (موجة 13) على API 31+.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_AK_ARITY", "WAVE_AK_CONTAINER", "check_wave_ak",
           "make_wave_ak_builtins", "dot_matrix_filled",
           "dot_matrix_percent", "cumulative_values",
           "cumulative_total", "parallel_bar_percent",
           "parallel_bar_remaining", "goal_ring_percent",
           "goal_rings_filled", "card_shadow_dp",
           "section_spacing_dp", "section_heading_sp",
           "badge_tone_color", "normalize_hotel_booking",
           "is_valid_hotel_booking", "body_temp_label",
           "body_temp_diff", "conference_seats_left",
           "conference_revenue", "conference_occupancy",
           "elevator_overdue_count", "elevator_next_days",
           "swimming_visits_left", "swimming_visit_price",
           "school_bag_weight", "school_bag_percent",
           "dentist_balance", "dentist_deposit_percent",
           "balcony_thirsty_count", "balcony_sun_hours",
           "zoo_tickets_total", "zoo_visitors_count",
           "breathing_minutes_done", "breathing_percent",
           "tennis_court_total", "tennis_player_share",
           "english_words_left", "english_words_percent",
           "magazine_issues_left", "magazine_issue_price",
           "library_free_places", "library_occupancy",
           "nile_cruise_total", "nile_cruise_hour_price",
           "weekly_steps_total", "weekly_steps_goal_days",
           "validate_dot_matrix", "validate_cumulative",
           "validate_parallel", "validate_rings",
           "validate_elevator", "validate_school_bag",
           "validate_balcony", "validate_breathing",
           "validate_english", "validate_library",
           "validate_steps", "ANDROID_AK_COMPONENTS",
           "CARD_SHADOWS", "SECTION_SPACINGS",
           "SECTION_HEADINGS", "BADGE_TONES"]

CARD_SHADOWS = [("بدون", 0), ("خفيف", 2), ("متوازن", 4),
                ("واضح", 8)]
SECTION_SPACINGS = [("مضغوط", 12), ("متوازن", 20),
                    ("واسع", 28), ("فسيح", 36)]
SECTION_HEADINGS = [("صغير", 16), ("متوسط", 19),
                    ("كبير", 22), ("ضخم", 26)]
BADGE_TONES = [("هادي", "#5B7A6F"), ("نجاح", "#256B57"),
               ("تنبيه", "#8A6D3B"), ("خطر", "#9C3B2E")]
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
def dot_matrix_filled(value, maximum):
    """نقاط ممتلئة من 10 في عمود مصفوفة النقاط."""
    if _num(maximum) <= 0:
        return 0
    ratio = max(0.0, min(1.0, _num(value) / _num(maximum)))
    return int(math.floor(ratio * 10 + 0.5))


def dot_matrix_percent(value, maximum):
    return _percent(value, maximum)


def _number_list(values):
    if not isinstance(values, (list, tuple)):
        return []
    return [max(0.0, _num(v)) for v in values]


def cumulative_values(values):
    out, total = [], 0.0
    for v in _number_list(values):
        total += v
        out.append(_round2(total))
    return out


def cumulative_total(values):
    return _round2(sum(_number_list(values)))


def parallel_bar_percent(done, total):
    return _percent(done, total)


def parallel_bar_remaining(done, total):
    return _round2(max(0.0, _num(total) - _num(done)))


def goal_ring_percent(value, target):
    return _percent(value, target)


def goal_rings_filled(value, target):
    """حلقات ممتلئة من 5 دوائر هدف متدرجة."""
    if _num(target) <= 0:
        return 0
    ratio = max(0.0, min(1.0, _num(value) / _num(target)))
    return int(math.floor(ratio * 5 + 0.5))


def card_shadow_dp(name):
    return _table(CARD_SHADOWS, name)


def section_spacing_dp(name):
    return _table(SECTION_SPACINGS, name)


def section_heading_sp(name):
    return _table(SECTION_HEADINGS, name)


def badge_tone_color(name):
    wanted = _text(name).strip()
    for label, color in BADGE_TONES:
        if label == wanted:
            return color
    return ""


def normalize_hotel_booking(value):
    """رقم حجز شكلي HTL-123456؛ مش تحقق من فندق حقيقي."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s\-_]+", "", text)
    m = re.fullmatch(r"HTL(\d{6})", text)
    if not m:
        return ""
    return "HTL-" + m.group(1)


def is_valid_hotel_booking(value):
    return normalize_hotel_booking(value) != ""


def body_temp_label(temp):
    """وصف تقريبي لحرارة مدخلة يدوياً؛ مش قياس ولا تشخيص."""
    v = _num(temp)
    if v < 34 or v > 43:
        return "غير محسوبة"
    if v < 36:
        return "منخفضة"
    if v < 37.5:
        return "طبيعية"
    if v < 38.5:
        return "مرتفعة"
    return "عالية"


def body_temp_diff(temp):
    return _round1(_num(temp) - 37)


def conference_seats_left(seats, booked):
    return max(0, int(_num(seats)) - int(_num(booked)))


def conference_revenue(booked, price_per_seat):
    return _round2(max(0, int(_num(booked)))
                   * max(0.0, _num(price_per_seat)))


def conference_occupancy(booked, seats):
    return _percent(booked, seats)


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


def elevator_overdue_count(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 0),
                               ("تم", "done", False)])
    return sum(1 for r in rows
               if _num(r["أيام_باقية"]) < 0 and not r["تم"])


def elevator_next_days(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 0),
                               ("تم", "done", False)])
    pending = [int(_num(r["أيام_باقية"])) for r in rows
               if not r["تم"]]
    return min(pending) if pending else 0


def swimming_visits_left(total, used):
    return max(0, int(_num(total)) - int(_num(used)))


def swimming_visit_price(total_price, total_visits):
    if int(_num(total_visits)) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price))
                   / int(_num(total_visits)))


def school_bag_weight(items):
    rows = _named_rows(items, [("وزن", "weight", 0)])
    return _round2(sum(max(0.0, _num(r["وزن"])) for r in rows))


def school_bag_percent(items):
    rows = _named_rows(items, [("تم", "done", False)])
    if not rows:
        return 0
    return _percent(sum(1 for r in rows if r["تم"]), len(rows))


def dentist_balance(price, deposit):
    return _round2(max(0.0, _num(price) - _num(deposit)))


def dentist_deposit_percent(deposit, price):
    return _percent(deposit, price)


def balcony_thirsty_count(items):
    rows = _named_rows(items, [("كل_أيام", "every", 0),
                               ("مر_أيام", "passed", 0)])
    return sum(1 for r in rows
               if _num(r["كل_أيام"]) > 0
               and _num(r["مر_أيام"]) >= _num(r["كل_أيام"]))


def balcony_sun_hours(items):
    rows = _named_rows(items, [("كل_أيام", "every", 0),
                               ("مر_أيام", "passed", 0),
                               ("شمس_ساعات", "sun_hours", 0)])
    return _round2(sum(max(0.0, _num(r["شمس_ساعات"]))
                       for r in rows))


def zoo_tickets_total(adults, children, adult_price,
                      child_price):
    return _round2(max(0, int(_num(adults)))
                   * max(0.0, _num(adult_price))
                   + max(0, int(_num(children)))
                   * max(0.0, _num(child_price)))


def zoo_visitors_count(adults, children):
    return max(0, int(_num(adults))) + max(0, int(_num(children)))


def breathing_minutes_done(items):
    rows = _named_rows(items, [("دقائق", "minutes", 0),
                               ("تم", "done", False)])
    return _norm(sum(max(0.0, _num(r["دقائق"])) for r in rows
                     if r["تم"]))


def breathing_percent(items):
    rows = _named_rows(items, [("دقائق", "minutes", 0)])
    total = sum(max(0.0, _num(r["دقائق"])) for r in rows)
    return _percent(breathing_minutes_done(items), total)


def tennis_court_total(hours, price_per_hour):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour)))


def tennis_player_share(hours, price_per_hour, players):
    if int(_num(players)) <= 0:
        return 0
    return _round2(tennis_court_total(hours, price_per_hour)
                   / int(_num(players)))


def english_words_left(items):
    rows = _named_rows(items, [("كلمات", "words", 0),
                               ("محفوظة", "learned", 0)])
    return sum(max(0, int(_num(r["كلمات"]))
                   - int(_num(r["محفوظة"]))) for r in rows)


def english_words_percent(items):
    rows = _named_rows(items, [("كلمات", "words", 0),
                               ("محفوظة", "learned", 0)])
    total = sum(max(0, int(_num(r["كلمات"]))) for r in rows)
    learned = sum(max(0, int(_num(r["محفوظة"]))) for r in rows)
    return _percent(learned, total)


def magazine_issues_left(total, received):
    return max(0, int(_num(total)) - int(_num(received)))


def magazine_issue_price(total_price, total_issues):
    if int(_num(total_issues)) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price))
                   / int(_num(total_issues)))


def library_free_places(items):
    rows = _named_rows(items, [("كتب", "books", 0),
                               ("سعة", "capacity", 0)])
    return sum(max(0, int(_num(r["سعة"]))
                   - int(_num(r["كتب"]))) for r in rows)


def library_occupancy(items):
    rows = _named_rows(items, [("كتب", "books", 0),
                               ("سعة", "capacity", 0)])
    books = sum(max(0, int(_num(r["كتب"]))) for r in rows)
    capacity = sum(max(0, int(_num(r["سعة"]))) for r in rows)
    return _percent(books, capacity)


def nile_cruise_total(people, price_per_person):
    return _round2(max(0, int(_num(people)))
                   * max(0.0, _num(price_per_person)))


def nile_cruise_hour_price(people, price_per_person, hours):
    if _num(hours) <= 0:
        return 0
    return _round2(nile_cruise_total(people, price_per_person)
                   / _num(hours))


def weekly_steps_total(items):
    rows = _named_rows(items, [("خطوات", "steps", 0)])
    return sum(max(0, int(_num(r["خطوات"]))) for r in rows)


def weekly_steps_goal_days(items):
    rows = _named_rows(items, [("خطوات", "steps", 0),
                               ("هدف", "goal", 10000)])
    return sum(1 for r in rows
               if _num(r["هدف"]) > 0
               and _num(r["خطوات"]) >= _num(r["هدف"]))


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


def validate_dot_matrix(value, line=None):
    rows = _named(value, 2, 12, "رسم_أعمدة_مصفوفة_نقاط", line,
                  [("قيمة", "value", 0), ("أقصى", "maximum", 100)])
    out = []
    for r in rows:
        val, maximum = _num(r["قيمة"]), _num(r["أقصى"])
        if maximum <= 0:
            raise SahlError(
                "أقصى مصفوفة النقاط لازم يكون موجباً", line)
        if val < 0 or val > maximum:
            raise SahlError(
                "قيمة مصفوفة النقاط لازم بين صفر والأقصى", line)
        out.append({"اسم": r["اسم"], "قيمة": _norm(val),
                    "أقصى": _norm(maximum),
                    "نقاط": dot_matrix_filled(val, maximum),
                    "نسبة": dot_matrix_percent(val, maximum)})
    return out


def validate_cumulative(value, line=None):
    rows = _named(value, 1, 6, "رسم_منحنى_تراكمي_مظلل", line,
                  [("قيم", "values", [])])
    lengths, out = set(), []
    for r in rows:
        vals = r["قيم"]
        if not isinstance(vals, (list, tuple)) \
                or not 3 <= len(vals) <= 24:
            raise SahlError(
                "كل منحنى تراكمي لازم 3..24 قيمة", line)
        numbers = [_num(v) for v in vals]
        if any(v < 0 for v in numbers):
            raise SahlError(
                "قيم المنحنى التراكمي ماينفعش تكون سالبة", line)
        lengths.add(len(numbers))
        cumulative = cumulative_values(numbers)
        out.append({"اسم": r["اسم"],
                    "قيم": [_norm(v) for v in numbers],
                    "تراكمي": cumulative,
                    "مجموع": cumulative_total(numbers),
                    "أعلى_خطوة": _round2(max(numbers)),
                    "متوسط": _round2(sum(numbers) / len(numbers))})
    if len(lengths) != 1:
        raise SahlError(
            "المنحنيات التراكمية لازم نفس عدد النقاط", line)
    return out


def validate_parallel(value, line=None):
    rows = _named(value, 2, 12, "رسم_أشرطة_تقدم_متوازية", line,
                  [("منجز", "done", 0), ("كلي", "total", 100)])
    out = []
    for r in rows:
        done, total = _num(r["منجز"]), _num(r["كلي"])
        if total <= 0:
            raise SahlError(
                "كلي الشريط المتوازي لازم يكون موجباً", line)
        if done < 0 or done > total:
            raise SahlError(
                "منجز الشريط المتوازي لازم بين صفر والكلي", line)
        out.append({"اسم": r["اسم"], "منجز": _norm(done),
                    "كلي": _norm(total),
                    "باقي": parallel_bar_remaining(done, total),
                    "نسبة": parallel_bar_percent(done, total)})
    return out


def validate_rings(value, line=None):
    rows = _named(value, 2, 8, "رسم_دوائر_هدف_متدرجة", line,
                  [("قيمة", "value", 0), ("هدف", "target", 100)])
    out = []
    for r in rows:
        val, target = _num(r["قيمة"]), _num(r["هدف"])
        if target <= 0:
            raise SahlError("هدف الدوائر لازم يكون موجباً", line)
        if val < 0:
            raise SahlError(
                "قيمة دوائر الهدف ماينفعش تكون سالبة", line)
        out.append({"اسم": r["اسم"], "قيمة": _norm(val),
                    "هدف": _norm(target),
                    "حلقات": goal_rings_filled(val, target),
                    "نسبة": goal_ring_percent(val, target),
                    "باقي": _round2(max(0.0, target - val))})
    return out


def validate_elevator(value, line=None):
    rows = _named(value, 1, 20, "لوحة_صيانة_أسانسير_شهرية", line,
                  [("أيام_باقية", "days_left", 30),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 365:
            raise SahlError(
                "أيام صيانة الأسانسير لازم -365..365", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


def validate_school_bag(value, line=None):
    rows = _named(value, 1, 30, "لوحة_تجهيز_شنطة_مدرسة", line,
                  [("وزن", "weight", 0.5),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        weight = _num(r["وزن"])
        if weight <= 0 or weight > 20:
            raise SahlError(
                "وزن صنف الشنطة لازم أكبر من صفر ولحد 20 كيلو",
                line)
        out.append({"اسم": r["اسم"], "وزن": _norm(weight),
                    "تم": bool(r["تم"])})
    return out


def validate_balcony(value, line=None):
    rows = _named(value, 1, 20, "لوحة_متابعة_نباتات_شرفة", line,
                  [("كل_أيام", "every", 3),
                   ("مر_أيام", "passed", 0),
                   ("شمس_ساعات", "sun_hours", 4)])
    out = []
    for r in rows:
        every = int(_num(r["كل_أيام"]))
        passed = int(_num(r["مر_أيام"]))
        sun = _num(r["شمس_ساعات"])
        if every <= 0 or passed < 0 or sun < 0 or sun > 16:
            raise SahlError(
                "نباتات الشرفة لازم كل_أيام موجب وشمس 0..16",
                line)
        out.append({"اسم": r["اسم"], "كل_أيام": every,
                    "مر_أيام": passed,
                    "شمس_ساعات": _norm(sun),
                    "عطشان": passed >= every,
                    "باقي_أيام": max(0, every - passed)})
    return out


def validate_breathing(value, line=None):
    rows = _named(value, 1, 20, "لوحة_تمارين_تنفس_يومية", line,
                  [("دقائق", "minutes", 5),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        minutes = _num(r["دقائق"])
        if minutes <= 0 or minutes > 120:
            raise SahlError(
                "دقائق تمرين التنفس لازم 1..120", line)
        out.append({"اسم": r["اسم"],
                    "دقائق": _norm(minutes),
                    "تم": bool(r["تم"])})
    return out


def validate_english(value, line=None):
    rows = _named(value, 1, 30, "لوحة_مراجعة_كلمات_إنجليزية",
                  line, [("كلمات", "words", 20),
                         ("محفوظة", "learned", 0)])
    out = []
    for r in rows:
        words = int(_num(r["كلمات"]))
        learned = int(_num(r["محفوظة"]))
        if words <= 0 or learned < 0 or learned > words:
            raise SahlError(
                "كلمات المجموعة لازم موجبة والمحفوظة بين صفر وعددها",
                line)
        out.append({"اسم": r["اسم"], "كلمات": words,
                    "محفوظة": learned,
                    "باقية": words - learned,
                    "نسبة": _percent(learned, words)})
    return out


def validate_library(value, line=None):
    rows = _named(value, 1, 20, "لوحة_تنظيم_مكتبة_بيت", line,
                  [("كتب", "books", 0),
                   ("سعة", "capacity", 30)])
    out = []
    for r in rows:
        books = int(_num(r["كتب"]))
        capacity = int(_num(r["سعة"]))
        if capacity <= 0 or books < 0 or books > capacity:
            raise SahlError(
                "سعة الرف لازم موجبة والكتب بين صفر والسعة",
                line)
        out.append({"اسم": r["اسم"], "كتب": books,
                    "سعة": capacity,
                    "فاضي": capacity - books,
                    "نسبة": _percent(books, capacity)})
    return out


def validate_steps(value, line=None):
    rows = _named(value, 1, 14, "لوحة_تحدي_خطوات_أسبوعي", line,
                  [("خطوات", "steps", 0),
                   ("هدف", "goal", 10000)])
    out = []
    for r in rows:
        steps = int(_num(r["خطوات"]))
        goal = int(_num(r["هدف"]))
        if steps < 0 or steps > 100000 or goal <= 0:
            raise SahlError(
                "خطوات اليوم لازم 0..100000 والهدف موجب", line)
        out.append({"اسم": r["اسم"], "خطوات": steps,
                    "هدف": goal, "وصل": steps >= goal,
                    "نسبة": _percent(steps, goal)})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_مصفوفة_نقاط", "dot_matrix_value", "dotMatrixValue", 1, 1),
    ("حدث_مصفوفة_نقاط", "update_dot_matrix", "updateDotMatrix", 2, 2),
    ("أعلى_مصفوفة_نقاط", "dot_matrix_top", "dotMatrixTop", 1, 1),
    ("قيمة_منحنى_تراكمي", "cumulative_value", "cumulativeValue", 1, 1),
    ("حدث_منحنى_تراكمي", "update_cumulative", "updateCumulative", 2, 2),
    ("أعلى_منحنى_تراكمي", "cumulative_top", "cumulativeTop", 1, 1),
    ("قيمة_أشرطة_متوازية", "parallel_bars_value", "parallelBarsValue", 1, 1),
    ("حدث_أشرطة_متوازية", "update_parallel_bars", "updateParallelBars", 2, 2),
    ("أكمل_شريط_متوازي", "parallel_bars_best", "parallelBarsBest", 1, 1),
    ("قيمة_دوائر_هدف", "goal_rings_value", "goalRingsValue", 1, 1),
    ("حدث_دوائر_هدف", "update_goal_rings", "updateGoalRings", 2, 2),
    ("أقرب_دائرة_هدف", "goal_rings_closest", "goalRingsClosest", 1, 1),
    ("قيمة_ظل_بطاقة", "card_shadow_value", "cardShadowValue", 1, 1),
    ("عين_ظل_بطاقة", "set_card_shadow", "setCardShadow", 2, 2),
    ("ظل_بطاقة_منتقي", "card_shadow_dp_of", "cardShadowDpOf", 1, 1),
    ("قيمة_تباعد_أقسام", "section_spacing_value", "sectionSpacingValue", 1, 1),
    ("عين_تباعد_أقسام", "set_section_spacing", "setSectionSpacing", 2, 2),
    ("تباعد_أقسام_منتقي", "section_spacing_dp_of", "sectionSpacingDpOf", 1, 1),
    ("قيمة_حجم_عنوان_قسم", "section_heading_value", "sectionHeadingValue", 1, 1),
    ("عين_حجم_عنوان_قسم", "set_section_heading", "setSectionHeading", 2, 2),
    ("حجم_عنوان_منتقي", "section_heading_sp_of", "sectionHeadingSpOf", 1, 1),
    ("قيمة_لون_شارة", "badge_tone_value", "badgeToneValue", 1, 1),
    ("عين_لون_شارة", "set_badge_tone", "setBadgeTone", 2, 2),
    ("لون_شارة_منتقي", "badge_tone_color_of", "badgeToneColorOf", 1, 1),
    ("قيمة_رقم_حجز_فندق", "hotel_booking_value", "hotelBookingValue", 1, 1),
    ("عين_رقم_حجز_فندق", "set_hotel_booking", "setHotelBooking", 2, 2),
    ("هل_رقم_حجز_صحيح", "hotel_booking_valid", "hotelBookingValid", 1, 1),
    ("قيمة_حرارة_جسم", "body_temp_value", "bodyTempValue", 1, 1),
    ("عين_حرارة_جسم", "set_body_temp", "setBodyTemp", 2, 2),
    ("وصف_حرارة_حقل", "body_temp_label_of", "bodyTempLabelOf", 1, 1),
    ("قيمة_قاعة_مؤتمرات", "conference_value", "conferenceValue", 1, 1),
    ("بدل_تأكيد_قاعة_مؤتمرات", "toggle_conference_confirm", "toggleConferenceConfirm", 1, 1),
    ("مقاعد_قاعة_بطاقة", "conference_seats_of", "conferenceSeatsOf", 1, 1),
    ("قيمة_صيانة_أسانسير", "elevator_value", "elevatorValue", 1, 1),
    ("بدل_تم_صيانة_أسانسير", "toggle_elevator_done", "toggleElevatorDone", 2, 2),
    ("متأخرات_أسانسير_لوحة", "elevator_overdue_of", "elevatorOverdueOf", 1, 1),
    ("قيمة_اشتراك_سباحة", "swimming_value", "swimmingValue", 1, 1),
    ("سجل_زيارة_سباحة", "record_swimming_visit", "recordSwimmingVisit", 1, 1),
    ("زيارات_سباحة_بطاقة", "swimming_left_of", "swimmingLeftOf", 1, 1),
    ("قيمة_شنطة_مدرسة", "school_bag_value", "schoolBagValue", 1, 1),
    ("بدل_تم_شنطة_مدرسة", "toggle_school_bag_done", "toggleSchoolBagDone", 2, 2),
    ("وزن_شنطة_لوحة", "school_bag_weight_of", "schoolBagWeightOf", 1, 1),
    ("قيمة_موعد_أسنان", "dentist_value", "dentistValue", 1, 1),
    ("بدل_تأكيد_أسنان", "toggle_dentist_confirm", "toggleDentistConfirm", 1, 1),
    ("باقي_أسنان_بطاقة", "dentist_balance_of", "dentistBalanceOf", 1, 1),
    ("قيمة_نباتات_شرفة", "balcony_value", "balconyValue", 1, 1),
    ("اسق_نبات_شرفة", "water_balcony_plant", "waterBalconyPlant", 2, 2),
    ("عطشانة_شرفة_لوحة", "balcony_thirsty_of", "balconyThirstyOf", 1, 1),
    ("قيمة_تذكرة_حديقة", "zoo_value", "zooValue", 1, 1),
    ("بدل_جاهزية_حديقة", "toggle_zoo_ready", "toggleZooReady", 1, 1),
    ("إجمالي_حديقة_بطاقة", "zoo_total_of", "zooTotalOf", 1, 1),
    ("قيمة_تمارين_تنفس", "breathing_value", "breathingValue", 1, 1),
    ("بدل_تم_تنفس", "toggle_breathing_done", "toggleBreathingDone", 2, 2),
    ("دقائق_تنفس_لوحة", "breathing_minutes_of", "breathingMinutesOf", 1, 1),
    ("قيمة_ملعب_تنس", "tennis_value", "tennisValue", 1, 1),
    ("بدل_تأكيد_تنس", "toggle_tennis_confirm", "toggleTennisConfirm", 1, 1),
    ("إجمالي_تنس_بطاقة", "tennis_total_of", "tennisTotalOf", 1, 1),
    ("قيمة_كلمات_إنجليزية", "english_value", "englishValue", 1, 1),
    ("زود_كلمات_محفوظة", "add_learned_words", "addLearnedWords", 2, 3),
    ("باقي_كلمات_لوحة", "english_left_of", "englishLeftOf", 1, 1),
    ("قيمة_اشتراك_مجلة", "magazine_value", "magazineValue", 1, 1),
    ("استلم_عدد_مجلة", "receive_magazine_issue", "receiveMagazineIssue", 1, 1),
    ("أعداد_مجلة_بطاقة", "magazine_left_of", "magazineLeftOf", 1, 1),
    ("قيمة_مكتبة_بيت", "library_value", "libraryValue", 1, 1),
    ("ضيف_كتاب_رف", "add_book_to_shelf", "addBookToShelf", 2, 3),
    ("أماكن_مكتبة_لوحة", "library_free_of", "libraryFreeOf", 1, 1),
    ("قيمة_رحلة_نيلية", "nile_value", "nileValue", 1, 1),
    ("بدل_جاهزية_رحلة_نيلية", "toggle_nile_ready", "toggleNileReady", 1, 1),
    ("إجمالي_نيلية_بطاقة", "nile_total_of", "nileTotalOf", 1, 1),
    ("قيمة_تحدي_خطوات", "steps_value", "stepsValue", 1, 1),
    ("حدث_خطوات_يوم", "update_day_steps", "updateDaySteps", 3, 3),
    ("مجموع_خطوات_لوحة", "steps_total_of", "stepsTotalOf", 1, 1),
    ("نقاط_مصفوفة_ممتلئة", "dot_matrix_filled", "dotMatrixFilled", 2, 2),
    ("نسبة_مصفوفة_نقاط", "dot_matrix_percent", "dotMatrixPercent", 2, 2),
    ("قيم_تراكمية_منحنى", "cumulative_values", "cumulativeValues", 1, 1),
    ("مجموع_تراكمي_منحنى", "cumulative_total", "cumulativeTotal", 1, 1),
    ("نسبة_شريط_متوازي", "parallel_bar_percent", "parallelBarPercent", 2, 2),
    ("باقي_شريط_متوازي", "parallel_bar_remaining", "parallelBarRemaining", 2, 2),
    ("نسبة_حلقة_هدف_أك", "goal_ring_percent", "goalRingPercent", 2, 2),
    ("حلقات_هدف_ممتلئة", "goal_rings_filled", "goalRingsFilled", 2, 2),
    ("ظل_بطاقة_قيمة", "card_shadow_dp", "cardShadowDp", 1, 1),
    ("تباعد_أقسام_قيمة", "section_spacing_dp", "sectionSpacingDp", 1, 1),
    ("حجم_عنوان_قسم_قيمة", "section_heading_sp", "sectionHeadingSp", 1, 1),
    ("لون_شارة_حالة_قيمة", "badge_tone_color", "badgeToneColor", 1, 1),
    ("نظف_رقم_حجز_فندق", "normalize_hotel_booking", "normalizeHotelBooking", 1, 1),
    ("هل_رقم_حجز_فندق", "is_valid_hotel_booking", "isValidHotelBooking", 1, 1),
    ("وصف_حرارة_جسم_يدوي", "body_temp_label", "bodyTempLabel", 1, 1),
    ("فرق_حرارة_عن_طبيعي", "body_temp_diff", "bodyTempDiff", 1, 1),
    ("مقاعد_قاعة_باقية", "conference_seats_left", "conferenceSeatsLeft", 2, 2),
    ("إيراد_قاعة_محجوزة", "conference_revenue", "conferenceRevenue", 2, 2),
    ("نسبة_امتلاء_قاعة", "conference_occupancy", "conferenceOccupancy", 2, 2),
    ("مهام_أسانسير_متأخرة", "elevator_overdue_count", "elevatorOverdueCount", 1, 1),
    ("أقرب_صيانة_أسانسير", "elevator_next_days", "elevatorNextDays", 1, 1),
    ("زيارات_سباحة_باقية", "swimming_visits_left", "swimmingVisitsLeft", 2, 2),
    ("سعر_زيارة_سباحة", "swimming_visit_price", "swimmingVisitPrice", 2, 2),
    ("وزن_شنطة_مدرسة", "school_bag_weight", "schoolBagWeight", 1, 1),
    ("نسبة_تجهيز_شنطة", "school_bag_percent", "schoolBagPercent", 1, 1),
    ("باقي_حساب_أسنان", "dentist_balance", "dentistBalance", 2, 2),
    ("نسبة_عربون_أسنان", "dentist_deposit_percent", "dentistDepositPercent", 2, 2),
    ("نباتات_شرفة_عطشانة", "balcony_thirsty_count", "balconyThirstyCount", 1, 1),
    ("ساعات_شمس_شرفة", "balcony_sun_hours", "balconySunHours", 1, 1),
    ("إجمالي_تذاكر_حديقة", "zoo_tickets_total", "zooTicketsTotal", 4, 4),
    ("عدد_زوار_حديقة", "zoo_visitors_count", "zooVisitorsCount", 2, 2),
    ("دقائق_تنفس_منجزة", "breathing_minutes_done", "breathingMinutesDone", 1, 1),
    ("نسبة_تنفس_يومي", "breathing_percent", "breathingPercent", 1, 1),
    ("إجمالي_ملعب_تنس", "tennis_court_total", "tennisCourtTotal", 2, 2),
    ("نصيب_لاعب_تنس", "tennis_player_share", "tennisPlayerShare", 3, 3),
    ("كلمات_إنجليزية_باقية", "english_words_left", "englishWordsLeft", 1, 1),
    ("نسبة_كلمات_محفوظة", "english_words_percent", "englishWordsPercent", 1, 1),
    ("أعداد_مجلة_باقية", "magazine_issues_left", "magazineIssuesLeft", 2, 2),
    ("سعر_عدد_مجلة", "magazine_issue_price", "magazineIssuePrice", 2, 2),
    ("أماكن_رفوف_فاضية", "library_free_places", "libraryFreePlaces", 1, 1),
    ("نسبة_امتلاء_مكتبة", "library_occupancy", "libraryOccupancy", 1, 1),
    ("إجمالي_رحلة_نيلية", "nile_cruise_total", "nileCruiseTotal", 2, 2),
    ("سعر_ساعة_رحلة_نيلية", "nile_cruise_hour_price", "nileCruiseHourPrice", 3, 3),
    ("مجموع_خطوات_أسبوع", "weekly_steps_total", "weeklyStepsTotal", 1, 1),
    ("أيام_هدف_خطوات", "weekly_steps_goal_days", "weeklyStepsGoalDays", 1, 1),
    ("مكونات_أندرويد_أك", "android_ak_components", "androidAkComponents", 0, 0),
]
WAVE_AK_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_AK_ARITY[_ar] = (_lo, _hi, f"SahlWaveAK.{_java}")
    WAVE_AK_ARITY[_en] = (_lo, _hi, f"SahlWaveAK.{_java}")

_CONTAINER_SPECS = [
    ("رسم_أعمدة_مصفوفة_نقاط", "dot_matrix_columns", "dotMatrixColumns"),
    ("رسم_منحنى_تراكمي_مظلل", "cumulative_shaded_curve", "cumulativeShadedCurve"),
    ("رسم_أشرطة_تقدم_متوازية", "parallel_progress_bars", "parallelProgressBars"),
    ("رسم_دوائر_هدف_متدرجة", "concentric_goal_rings", "concentricGoalRings"),
    ("منتقي_ظل_بطاقة_واجهة", "card_shadow_picker", "cardShadowPicker"),
    ("منتقي_تباعد_أقسام_صفحة", "section_spacing_picker", "sectionSpacingPicker"),
    ("منتقي_حجم_عنوان_قسم", "section_heading_picker", "sectionHeadingPicker"),
    ("منتقي_لون_شارة_حالة", "badge_tone_picker", "badgeTonePicker"),
    ("حقل_رقم_حجز_فندق", "hotel_booking_input", "hotelBookingInput"),
    ("حقل_حرارة_جسم_يدوي", "manual_body_temp_input", "manualBodyTempInput"),
    ("بطاقة_حجز_قاعة_مؤتمرات", "conference_hall_card", "conferenceHallCard"),
    ("لوحة_صيانة_أسانسير_شهرية", "elevator_maintenance_board", "elevatorMaintenanceBoard"),
    ("بطاقة_اشتراك_حمام_سباحة", "swimming_pass_card", "swimmingPassCard"),
    ("لوحة_تجهيز_شنطة_مدرسة", "school_bag_board", "schoolBagBoard"),
    ("بطاقة_موعد_طبيب_أسنان", "dentist_appointment_card", "dentistAppointmentCard"),
    ("لوحة_متابعة_نباتات_شرفة", "balcony_plants_board", "balconyPlantsBoard"),
    ("بطاقة_تذكرة_حديقة_حيوان", "zoo_ticket_card", "zooTicketCard"),
    ("لوحة_تمارين_تنفس_يومية", "breathing_exercises_board", "breathingExercisesBoard"),
    ("بطاقة_حجز_ملعب_تنس", "tennis_court_card", "tennisCourtCard"),
    ("لوحة_مراجعة_كلمات_إنجليزية", "english_words_board", "englishWordsBoard"),
    ("بطاقة_اشتراك_مجلة_شهرية", "magazine_subscription_card", "magazineSubscriptionCard"),
    ("لوحة_تنظيم_مكتبة_بيت", "home_library_board", "homeLibraryBoard"),
    ("بطاقة_رحلة_نيلية_زجاجية", "nile_cruise_card", "nileCruiseCard"),
    ("لوحة_تحدي_خطوات_أسبوعي", "weekly_steps_board", "weeklyStepsBoard"),
]
WAVE_AK_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_AK_CONTAINER[_ar] = f"SahlWaveAK.{_java}"
    WAVE_AK_CONTAINER[_en] = f"SahlWaveAK.{_java}"
ANDROID_AK_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_ak(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات AK."""
    list_checks = {
        "رسم_أعمدة_مصفوفة_نقاط": validate_dot_matrix,
        "dot_matrix_columns": validate_dot_matrix,
        "رسم_منحنى_تراكمي_مظلل": validate_cumulative,
        "cumulative_shaded_curve": validate_cumulative,
        "رسم_أشرطة_تقدم_متوازية": validate_parallel,
        "parallel_progress_bars": validate_parallel,
        "رسم_دوائر_هدف_متدرجة": validate_rings,
        "concentric_goal_rings": validate_rings,
        "لوحة_صيانة_أسانسير_شهرية": validate_elevator,
        "elevator_maintenance_board": validate_elevator,
        "لوحة_تجهيز_شنطة_مدرسة": validate_school_bag,
        "school_bag_board": validate_school_bag,
        "لوحة_متابعة_نباتات_شرفة": validate_balcony,
        "balcony_plants_board": validate_balcony,
        "لوحة_تمارين_تنفس_يومية": validate_breathing,
        "breathing_exercises_board": validate_breathing,
        "لوحة_مراجعة_كلمات_إنجليزية": validate_english,
        "english_words_board": validate_english,
        "لوحة_تنظيم_مكتبة_بيت": validate_library,
        "home_library_board": validate_library,
        "لوحة_تحدي_خطوات_أسبوعي": validate_steps,
        "weekly_steps_board": validate_steps,
    }
    option_checks = {
        "منتقي_ظل_بطاقة_واجهة": lambda v: card_shadow_dp(v) >= 0,
        "card_shadow_picker": lambda v: card_shadow_dp(v) >= 0,
        "منتقي_تباعد_أقسام_صفحة":
            lambda v: section_spacing_dp(v) >= 0,
        "section_spacing_picker":
            lambda v: section_spacing_dp(v) >= 0,
        "منتقي_حجم_عنوان_قسم":
            lambda v: section_heading_sp(v) >= 0,
        "section_heading_picker":
            lambda v: section_heading_sp(v) >= 0,
        "منتقي_لون_شارة_حالة": lambda v: badge_tone_color(v) != "",
        "badge_tone_picker": lambda v: badge_tone_color(v) != "",
    }
    numeric_checks = [
        (("بطاقة_حجز_قاعة_مؤتمرات", "conference_hall_card"), 1,
         lambda v: v > 0, "مقاعد قاعة المؤتمرات لازم تكون موجبة"),
        (("بطاقة_اشتراك_حمام_سباحة", "swimming_pass_card"), 1,
         lambda v: v > 0, "زيارات حمام السباحة لازم تكون موجبة"),
        (("بطاقة_موعد_طبيب_أسنان", "dentist_appointment_card"), 3,
         lambda v: 5 <= v <= 240, "مدة موعد الأسنان لازم 5..240 دقيقة"),
        (("بطاقة_حجز_ملعب_تنس", "tennis_court_card"), 1,
         lambda v: 0 < v <= 12, "ساعات ملعب التنس لازم أكبر من صفر ولحد 12"),
        (("بطاقة_اشتراك_مجلة_شهرية", "magazine_subscription_card"), 1,
         lambda v: v > 0, "أعداد المجلة لازم تكون موجبة"),
        (("بطاقة_رحلة_نيلية_زجاجية", "nile_cruise_card"), 1,
         lambda v: 1 <= v <= 100, "أفراد الرحلة النيلية لازم 1..100"),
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
                if name in ("حقل_رقم_حجز_فندق",
                            "hotel_booking_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_hotel_booking(lit):
                        errors.append(SahlError(
                            f"حقل_رقم_حجز_فندق رقم مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_حرارة_جسم_يدوي",
                            "manual_body_temp_input") \
                        and len(args) > 1:
                    temp = _literal(args[1])
                    if isinstance(temp, (int, float)) \
                            and not 34 <= temp <= 43:
                        errors.append(SahlError(
                            "حرارة الجسم اليدوية لازم 34..43", node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_ak_builtins(out=None, call_value=None):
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
        h = {"__uiAK": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiAK") in kinds:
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
            item = h["items"][idx]
            item["تم"] = not item["تم"]
            if "متأخر" in item:
                item["متأخر"] = item["أيام_باقية"] < 0 \
                    and not item["تم"]
            out_value = [dict(x) for x in h["items"]]
            fire(h, out_value, line)
            return out_value
        return fn

    def b_water_balcony(a, line):
        arity(a, 2, 2, "اسق_نبات_شرفة", line)
        h = as_handle(a[0], ("لوحة_متابعة_نباتات_شرفة",),
                      "اسق_نبات_شرفة", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "نبات شرفة")
        item = h["items"][idx]
        if item["مر_أيام"] != 0:
            item["مر_أيام"] = 0
            item["عطشان"] = False
            item["باقي_أيام"] = item["كل_أيام"]
            fire(h, [dict(x) for x in h["items"]], line)
        return [dict(x) for x in h["items"]]

    def b_add_words(a, line):
        arity(a, 2, 3, "زود_كلمات_محفوظة", line)
        h = as_handle(a[0], ("لوحة_مراجعة_كلمات_إنجليزية",),
                      "زود_كلمات_محفوظة", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "مجموعة كلمات")
        amount = int(_num(a[2])) if len(a) > 2 else 1
        if amount <= 0:
            raise SahlError(
                "الكلمات المحفوظة المضافة لازم تكون موجبة", line)
        item = h["items"][idx]
        new = min(item["كلمات"], item["محفوظة"] + amount)
        if new != item["محفوظة"]:
            item["محفوظة"] = new
            item["باقية"] = item["كلمات"] - new
            item["نسبة"] = _percent(new, item["كلمات"])
            fire(h, [dict(x) for x in h["items"]], line)
        return [dict(x) for x in h["items"]]

    def b_add_book(a, line):
        arity(a, 2, 3, "ضيف_كتاب_رف", line)
        h = as_handle(a[0], ("لوحة_تنظيم_مكتبة_بيت",),
                      "ضيف_كتاب_رف", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "رف مكتبة")
        amount = int(_num(a[2])) if len(a) > 2 else 1
        if amount <= 0:
            raise SahlError(
                "الكتب المضافة للرف لازم تكون موجبة", line)
        item = h["items"][idx]
        if item["كتب"] + amount > item["سعة"]:
            raise SahlError("الرف وصل لآخر سعته", line)
        item["كتب"] += amount
        item["فاضي"] = item["سعة"] - item["كتب"]
        item["نسبة"] = _percent(item["كتب"], item["سعة"])
        out_value = [dict(x) for x in h["items"]]
        fire(h, out_value, line)
        return out_value

    def b_update_steps(a, line):
        arity(a, 3, 3, "حدث_خطوات_يوم", line)
        h = as_handle(a[0], ("لوحة_تحدي_خطوات_أسبوعي",),
                      "حدث_خطوات_يوم", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "يوم خطوات")
        steps = int(_num(a[2]))
        if steps < 0 or steps > 100000:
            raise SahlError("خطوات اليوم لازم 0..100000", line)
        item = h["items"][idx]
        if item["خطوات"] != steps:
            item["خطوات"] = steps
            item["وصل"] = steps >= item["هدف"]
            item["نسبة"] = _percent(steps, item["هدف"])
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

    def norm_badge(v):
        name = _text(v).strip()
        return name if badge_tone_color(name) else None

    def b_hotel(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_رقم_حجز_فندق", line)
        raw = a[1] if len(a) > 1 else "HTL-123456"
        value = normalize_hotel_booking(raw)
        if not value:
            raise SahlError(
                f"حقل_رقم_حجز_فندق قيمة مش صالحة «{_text(raw)}»",
                line)
        show(f"[حقل رقم حجز فندق: {_text(a[0])}]")
        return handle("حقل_رقم_حجز_فندق", title=_text(a[0]),
                      value=value, __cb=cb)

    def b_hotel_set(a, line):
        arity(a, 2, 2, "عين_رقم_حجز_فندق", line)
        h = as_handle(a[0], ("حقل_رقم_حجز_فندق",),
                      "عين_رقم_حجز_فندق", line)
        value = normalize_hotel_booking(a[1])
        if not value:
            raise SahlError(
                f"عين_رقم_حجز_فندق قيمة مش صالحة «{_text(a[1])}»",
                line)
        return set_value(h, "value", value, line)

    def parse_temp(value, line):
        temp = _round1(_num(value))
        if not 34 <= temp <= 43:
            raise SahlError("حرارة الجسم اليدوية لازم 34..43", line)
        return temp

    def temp_value(h):
        return {"حرارة": h["temp"],
                "وصف": body_temp_label(h["temp"]),
                "فرق": body_temp_diff(h["temp"])}

    def b_temp(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_حرارة_جسم_يدوي", line)
        temp = parse_temp(a[1] if len(a) > 1 else 37, line)
        show(f"[حقل حرارة جسم يدوي: {_text(a[0])}]")
        return handle("حقل_حرارة_جسم_يدوي", title=_text(a[0]),
                      temp=temp, __cb=cb)

    def b_temp_set(a, line):
        arity(a, 2, 2, "عين_حرارة_جسم", line)
        h = as_handle(a[0], ("حقل_حرارة_جسم_يدوي",),
                      "عين_حرارة_جسم", line)
        temp = parse_temp(a[1], line)
        if h["temp"] != temp:
            h["temp"] = temp
            fire(h, temp_value(h), line)
        return temp_value(h)

    # ---------- بطاقات ----------
    def conference_value(h):
        return {"اسم": h["name"], "مقاعد": h["seats"],
                "محجوزة": h["booked"],
                "باقية": conference_seats_left(
                    h["seats"], h["booked"]),
                "سعر_مقعد": h["price"],
                "إيراد": conference_revenue(
                    h["booked"], h["price"]),
                "نسبة": conference_occupancy(
                    h["booked"], h["seats"]),
                "صورة": h["image"], "مؤكد": h["confirmed"]}

    def b_conference(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 5, "بطاقة_حجز_قاعة_مؤتمرات", line)
        seats, booked = int(_num(a[1])), int(_num(a[2]))
        price = _num(a[3]) if len(a) > 3 else 0
        if seats <= 0 or booked < 0 or booked > seats:
            raise SahlError("مقاعد قاعة المؤتمرات مش صالحة", line)
        if price < 0:
            raise SahlError(
                "سعر مقعد القاعة ماينفعش يكون سالباً", line)
        show(f"[بطاقة حجز قاعة مؤتمرات: {_text(a[0])}]")
        return handle("بطاقة_حجز_قاعة_مؤتمرات",
                      name=_text(a[0]), seats=seats,
                      booked=booked, price=_norm(price),
                      image=_text(a[4]) if len(a) > 4 else "",
                      confirmed=False, __cb=cb)

    def toggle_card(kind, name, key):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            h[key] = not h[key]
            fire(h, h[key], line)
            return h[key]
        return fn

    def swimming_value(h):
        return {"اسم": h["name"], "زيارات": h["total"],
                "استخدمت": h["used"],
                "باقية": swimming_visits_left(
                    h["total"], h["used"]),
                "سعر": h["price"],
                "سعر_زيارة": swimming_visit_price(
                    h["price"], h["total"]),
                "نسبة": _percent(h["used"], h["total"])}

    def b_swimming(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_اشتراك_حمام_سباحة", line)
        total, used = int(_num(a[1])), int(_num(a[2]))
        price = _num(a[3]) if len(a) > 3 else 0
        if total <= 0 or used < 0 or used > total:
            raise SahlError("زيارات حمام السباحة مش صالحة", line)
        if price < 0:
            raise SahlError(
                "سعر اشتراك السباحة ماينفعش يكون سالباً", line)
        show(f"[بطاقة اشتراك حمام سباحة: {_text(a[0])}]")
        return handle("بطاقة_اشتراك_حمام_سباحة",
                      name=_text(a[0]), total=total, used=used,
                      price=_norm(price), __cb=cb)

    def b_swimming_visit(a, line):
        arity(a, 1, 1, "سجل_زيارة_سباحة", line)
        h = as_handle(a[0], ("بطاقة_اشتراك_حمام_سباحة",),
                      "سجل_زيارة_سباحة", line)
        if h["used"] >= h["total"]:
            raise SahlError("زيارات حمام السباحة خلصت", line)
        h["used"] += 1
        fire(h, swimming_value(h), line)
        return swimming_value(h)

    def dentist_value(h):
        return {"اسم": h["name"], "خدمة": h["service"],
                "سعر": h["price"], "دقائق": h["minutes"],
                "عربون": h["deposit"],
                "باقي": dentist_balance(h["price"], h["deposit"]),
                "نسبة_عربون": dentist_deposit_percent(
                    h["deposit"], h["price"]),
                "مؤكد": h["confirmed"]}

    def b_dentist(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 5, "بطاقة_موعد_طبيب_أسنان", line)
        price, minutes = _num(a[2]), int(_num(a[3]))
        deposit = _num(a[4]) if len(a) > 4 else 0
        if price < 0:
            raise SahlError(
                "سعر موعد الأسنان ماينفعش يكون سالباً", line)
        if not 5 <= minutes <= 240:
            raise SahlError(
                "مدة موعد الأسنان لازم 5..240 دقيقة", line)
        if deposit < 0 or deposit > price:
            raise SahlError(
                "عربون الأسنان لازم بين صفر والسعر", line)
        show(f"[بطاقة موعد طبيب أسنان: {_text(a[0])}]")
        return handle("بطاقة_موعد_طبيب_أسنان",
                      name=_text(a[0]), service=_text(a[1]),
                      price=_norm(price), minutes=minutes,
                      deposit=_norm(deposit),
                      confirmed=False, __cb=cb)

    def zoo_value(h):
        return {"اسم": h["name"], "كبار": h["adults"],
                "أطفال": h["children"],
                "زوار": zoo_visitors_count(
                    h["adults"], h["children"]),
                "سعر_كبير": h["adult_price"],
                "سعر_طفل": h["child_price"],
                "إجمالي": zoo_tickets_total(
                    h["adults"], h["children"],
                    h["adult_price"], h["child_price"]),
                "صورة": h["image"], "جاهز": h["ready"]}

    def b_zoo(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 6, "بطاقة_تذكرة_حديقة_حيوان", line)
        adults, children = int(_num(a[1])), int(_num(a[2]))
        adult_price = _num(a[3])
        child_price = _num(a[4]) if len(a) > 4 else 0
        if adults < 0 or children < 0 \
                or adults + children <= 0:
            raise SahlError("زوار حديقة الحيوان مش صالحين", line)
        if adult_price < 0 or child_price < 0:
            raise SahlError(
                "أسعار تذاكر الحديقة ماينفعش تكون سالبة", line)
        show(f"[بطاقة تذكرة حديقة حيوان: {_text(a[0])}]")
        return handle("بطاقة_تذكرة_حديقة_حيوان",
                      name=_text(a[0]), adults=adults,
                      children=children,
                      adult_price=_norm(adult_price),
                      child_price=_norm(child_price),
                      image=_text(a[5]) if len(a) > 5 else "",
                      ready=False, __cb=cb)

    def tennis_value(h):
        return {"اسم": h["name"], "ساعات": h["hours"],
                "سعر_ساعة": h["price"],
                "لاعبون": h["players"],
                "إجمالي": tennis_court_total(
                    h["hours"], h["price"]),
                "نصيب": tennis_player_share(
                    h["hours"], h["price"], h["players"]),
                "مؤكد": h["confirmed"]}

    def b_tennis(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_حجز_ملعب_تنس", line)
        hours, price = _num(a[1]), _num(a[2])
        players = int(_num(a[3])) if len(a) > 3 else 2
        if hours <= 0 or hours > 12:
            raise SahlError(
                "ساعات ملعب التنس لازم أكبر من صفر ولحد 12", line)
        if price < 0:
            raise SahlError(
                "سعر ساعة التنس ماينفعش يكون سالباً", line)
        if not 1 <= players <= 8:
            raise SahlError("لاعبو التنس لازم 1..8", line)
        show(f"[بطاقة حجز ملعب تنس: {_text(a[0])}]")
        return handle("بطاقة_حجز_ملعب_تنس", name=_text(a[0]),
                      hours=_norm(hours), price=_norm(price),
                      players=players, confirmed=False, __cb=cb)

    def magazine_value(h):
        return {"اسم": h["name"], "أعداد": h["total"],
                "استلمت": h["received"],
                "باقية": magazine_issues_left(
                    h["total"], h["received"]),
                "سعر": h["price"],
                "سعر_عدد": magazine_issue_price(
                    h["price"], h["total"]),
                "نسبة": _percent(h["received"], h["total"])}

    def b_magazine(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_اشتراك_مجلة_شهرية", line)
        total, received = int(_num(a[1])), int(_num(a[2]))
        price = _num(a[3]) if len(a) > 3 else 0
        if total <= 0 or received < 0 or received > total:
            raise SahlError("أعداد المجلة مش صالحة", line)
        if price < 0:
            raise SahlError(
                "سعر اشتراك المجلة ماينفعش يكون سالباً", line)
        show(f"[بطاقة اشتراك مجلة شهرية: {_text(a[0])}]")
        return handle("بطاقة_اشتراك_مجلة_شهرية",
                      name=_text(a[0]), total=total,
                      received=received, price=_norm(price),
                      __cb=cb)

    def b_magazine_receive(a, line):
        arity(a, 1, 1, "استلم_عدد_مجلة", line)
        h = as_handle(a[0], ("بطاقة_اشتراك_مجلة_شهرية",),
                      "استلم_عدد_مجلة", line)
        if h["received"] >= h["total"]:
            raise SahlError("أعداد المجلة خلصت", line)
        h["received"] += 1
        fire(h, magazine_value(h), line)
        return magazine_value(h)

    def nile_value(h):
        return {"اسم": h["name"], "أفراد": h["people"],
                "سعر_فرد": h["price"], "ساعات": h["hours"],
                "إجمالي": nile_cruise_total(
                    h["people"], h["price"]),
                "سعر_ساعة": nile_cruise_hour_price(
                    h["people"], h["price"], h["hours"]),
                "صورة": h["image"], "جاهز": h["ready"]}

    def b_nile(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 5, "بطاقة_رحلة_نيلية_زجاجية", line)
        people, price = int(_num(a[1])), _num(a[2])
        hours = _num(a[3]) if len(a) > 3 else 2
        if not 1 <= people <= 100:
            raise SahlError("أفراد الرحلة النيلية لازم 1..100", line)
        if price < 0:
            raise SahlError(
                "سعر فرد الرحلة النيلية ماينفعش يكون سالباً", line)
        if hours <= 0 or hours > 24:
            raise SahlError(
                "ساعات الرحلة النيلية لازم أكبر من صفر ولحد 24",
                line)
        show(f"[بطاقة رحلة نيلية زجاجية: {_text(a[0])}]")
        return handle("بطاقة_رحلة_نيلية_زجاجية",
                      name=_text(a[0]), people=people,
                      price=_norm(price), hours=_norm(hours),
                      image=_text(a[4]) if len(a) > 4 else "",
                      ready=False, __cb=cb)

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
        "رسم_أعمدة_مصفوفة_نقاط": chart(
            "رسم_أعمدة_مصفوفة_نقاط", "أعمدة مصفوفة نقاط",
            validate_dot_matrix),
        "dot_matrix_columns": chart(
            "رسم_أعمدة_مصفوفة_نقاط", "أعمدة مصفوفة نقاط",
            validate_dot_matrix),
        "رسم_منحنى_تراكمي_مظلل": chart(
            "رسم_منحنى_تراكمي_مظلل", "منحنى تراكمي مظلل",
            validate_cumulative),
        "cumulative_shaded_curve": chart(
            "رسم_منحنى_تراكمي_مظلل", "منحنى تراكمي مظلل",
            validate_cumulative),
        "رسم_أشرطة_تقدم_متوازية": chart(
            "رسم_أشرطة_تقدم_متوازية", "أشرطة تقدم متوازية",
            validate_parallel),
        "parallel_progress_bars": chart(
            "رسم_أشرطة_تقدم_متوازية", "أشرطة تقدم متوازية",
            validate_parallel),
        "رسم_دوائر_هدف_متدرجة": chart(
            "رسم_دوائر_هدف_متدرجة", "دوائر هدف متدرجة",
            validate_rings),
        "concentric_goal_rings": chart(
            "رسم_دوائر_هدف_متدرجة", "دوائر هدف متدرجة",
            validate_rings),
        "منتقي_ظل_بطاقة_واجهة": option_picker(
            "منتقي_ظل_بطاقة_واجهة",
            [n for n, _v in CARD_SHADOWS], "متوازن",
            norm_table(CARD_SHADOWS), "منتقي ظل بطاقة"),
        "card_shadow_picker": option_picker(
            "منتقي_ظل_بطاقة_واجهة",
            [n for n, _v in CARD_SHADOWS], "متوازن",
            norm_table(CARD_SHADOWS), "منتقي ظل بطاقة"),
        "منتقي_تباعد_أقسام_صفحة": option_picker(
            "منتقي_تباعد_أقسام_صفحة",
            [n for n, _v in SECTION_SPACINGS], "متوازن",
            norm_table(SECTION_SPACINGS), "منتقي تباعد أقسام"),
        "section_spacing_picker": option_picker(
            "منتقي_تباعد_أقسام_صفحة",
            [n for n, _v in SECTION_SPACINGS], "متوازن",
            norm_table(SECTION_SPACINGS), "منتقي تباعد أقسام"),
        "منتقي_حجم_عنوان_قسم": option_picker(
            "منتقي_حجم_عنوان_قسم",
            [n for n, _v in SECTION_HEADINGS], "متوسط",
            norm_table(SECTION_HEADINGS), "منتقي حجم عنوان قسم"),
        "section_heading_picker": option_picker(
            "منتقي_حجم_عنوان_قسم",
            [n for n, _v in SECTION_HEADINGS], "متوسط",
            norm_table(SECTION_HEADINGS), "منتقي حجم عنوان قسم"),
        "منتقي_لون_شارة_حالة": option_picker(
            "منتقي_لون_شارة_حالة",
            [n for n, _v in BADGE_TONES], "هادي",
            norm_badge, "منتقي لون شارة"),
        "badge_tone_picker": option_picker(
            "منتقي_لون_شارة_حالة",
            [n for n, _v in BADGE_TONES], "هادي",
            norm_badge, "منتقي لون شارة"),
        "حقل_رقم_حجز_فندق": b_hotel,
        "hotel_booking_input": b_hotel,
        "حقل_حرارة_جسم_يدوي": b_temp,
        "manual_body_temp_input": b_temp,
        "بطاقة_حجز_قاعة_مؤتمرات": b_conference,
        "conference_hall_card": b_conference,
        "لوحة_صيانة_أسانسير_شهرية": board(
            "لوحة_صيانة_أسانسير_شهرية", "لوحة صيانة أسانسير",
            validate_elevator),
        "elevator_maintenance_board": board(
            "لوحة_صيانة_أسانسير_شهرية", "لوحة صيانة أسانسير",
            validate_elevator),
        "بطاقة_اشتراك_حمام_سباحة": b_swimming,
        "swimming_pass_card": b_swimming,
        "لوحة_تجهيز_شنطة_مدرسة": board(
            "لوحة_تجهيز_شنطة_مدرسة", "لوحة تجهيز شنطة مدرسة",
            validate_school_bag),
        "school_bag_board": board(
            "لوحة_تجهيز_شنطة_مدرسة", "لوحة تجهيز شنطة مدرسة",
            validate_school_bag),
        "بطاقة_موعد_طبيب_أسنان": b_dentist,
        "dentist_appointment_card": b_dentist,
        "لوحة_متابعة_نباتات_شرفة": board(
            "لوحة_متابعة_نباتات_شرفة", "لوحة نباتات شرفة",
            validate_balcony),
        "balcony_plants_board": board(
            "لوحة_متابعة_نباتات_شرفة", "لوحة نباتات شرفة",
            validate_balcony),
        "بطاقة_تذكرة_حديقة_حيوان": b_zoo,
        "zoo_ticket_card": b_zoo,
        "لوحة_تمارين_تنفس_يومية": board(
            "لوحة_تمارين_تنفس_يومية", "لوحة تمارين تنفس",
            validate_breathing),
        "breathing_exercises_board": board(
            "لوحة_تمارين_تنفس_يومية", "لوحة تمارين تنفس",
            validate_breathing),
        "بطاقة_حجز_ملعب_تنس": b_tennis,
        "tennis_court_card": b_tennis,
        "لوحة_مراجعة_كلمات_إنجليزية": board(
            "لوحة_مراجعة_كلمات_إنجليزية", "لوحة كلمات إنجليزية",
            validate_english),
        "english_words_board": board(
            "لوحة_مراجعة_كلمات_إنجليزية", "لوحة كلمات إنجليزية",
            validate_english),
        "بطاقة_اشتراك_مجلة_شهرية": b_magazine,
        "magazine_subscription_card": b_magazine,
        "لوحة_تنظيم_مكتبة_بيت": board(
            "لوحة_تنظيم_مكتبة_بيت", "لوحة مكتبة بيت",
            validate_library),
        "home_library_board": board(
            "لوحة_تنظيم_مكتبة_بيت", "لوحة مكتبة بيت",
            validate_library),
        "بطاقة_رحلة_نيلية_زجاجية": b_nile,
        "nile_cruise_card": b_nile,
        "لوحة_تحدي_خطوات_أسبوعي": board(
            "لوحة_تحدي_خطوات_أسبوعي", "لوحة تحدي خطوات",
            validate_steps),
        "weekly_steps_board": board(
            "لوحة_تحدي_خطوات_أسبوعي", "لوحة تحدي خطوات",
            validate_steps),
        "قيمة_مصفوفة_نقاط": chart_value(
            "رسم_أعمدة_مصفوفة_نقاط", "قيمة_مصفوفة_نقاط"),
        "حدث_مصفوفة_نقاط": chart_update(
            "رسم_أعمدة_مصفوفة_نقاط", "حدث_مصفوفة_نقاط",
            validate_dot_matrix),
        "أعلى_مصفوفة_نقاط": metric_max(
            "رسم_أعمدة_مصفوفة_نقاط", "أعلى_مصفوفة_نقاط", "نسبة"),
        "قيمة_منحنى_تراكمي": chart_value(
            "رسم_منحنى_تراكمي_مظلل", "قيمة_منحنى_تراكمي"),
        "حدث_منحنى_تراكمي": chart_update(
            "رسم_منحنى_تراكمي_مظلل", "حدث_منحنى_تراكمي",
            validate_cumulative),
        "أعلى_منحنى_تراكمي": metric_max(
            "رسم_منحنى_تراكمي_مظلل", "أعلى_منحنى_تراكمي", "مجموع"),
        "قيمة_أشرطة_متوازية": chart_value(
            "رسم_أشرطة_تقدم_متوازية", "قيمة_أشرطة_متوازية"),
        "حدث_أشرطة_متوازية": chart_update(
            "رسم_أشرطة_تقدم_متوازية", "حدث_أشرطة_متوازية",
            validate_parallel),
        "أكمل_شريط_متوازي": metric_max(
            "رسم_أشرطة_تقدم_متوازية", "أكمل_شريط_متوازي", "نسبة"),
        "قيمة_دوائر_هدف": chart_value(
            "رسم_دوائر_هدف_متدرجة", "قيمة_دوائر_هدف"),
        "حدث_دوائر_هدف": chart_update(
            "رسم_دوائر_هدف_متدرجة", "حدث_دوائر_هدف",
            validate_rings),
        "أقرب_دائرة_هدف": metric_max(
            "رسم_دوائر_هدف_متدرجة", "أقرب_دائرة_هدف", "نسبة"),
        "قيمة_ظل_بطاقة": getter(
            "منتقي_ظل_بطاقة_واجهة", "قيمة_ظل_بطاقة"),
        "عين_ظل_بطاقة": option_set(
            "منتقي_ظل_بطاقة_واجهة", "عين_ظل_بطاقة",
            norm_table(CARD_SHADOWS)),
        "ظل_بطاقة_منتقي": lambda a, line: card_shadow_dp(
            getter("منتقي_ظل_بطاقة_واجهة",
                   "ظل_بطاقة_منتقي")(a, line)),
        "قيمة_تباعد_أقسام": getter(
            "منتقي_تباعد_أقسام_صفحة", "قيمة_تباعد_أقسام"),
        "عين_تباعد_أقسام": option_set(
            "منتقي_تباعد_أقسام_صفحة", "عين_تباعد_أقسام",
            norm_table(SECTION_SPACINGS)),
        "تباعد_أقسام_منتقي": lambda a, line: section_spacing_dp(
            getter("منتقي_تباعد_أقسام_صفحة",
                   "تباعد_أقسام_منتقي")(a, line)),
        "قيمة_حجم_عنوان_قسم": getter(
            "منتقي_حجم_عنوان_قسم", "قيمة_حجم_عنوان_قسم"),
        "عين_حجم_عنوان_قسم": option_set(
            "منتقي_حجم_عنوان_قسم", "عين_حجم_عنوان_قسم",
            norm_table(SECTION_HEADINGS)),
        "حجم_عنوان_منتقي": lambda a, line: section_heading_sp(
            getter("منتقي_حجم_عنوان_قسم",
                   "حجم_عنوان_منتقي")(a, line)),
        "قيمة_لون_شارة": getter(
            "منتقي_لون_شارة_حالة", "قيمة_لون_شارة"),
        "عين_لون_شارة": option_set(
            "منتقي_لون_شارة_حالة", "عين_لون_شارة", norm_badge),
        "لون_شارة_منتقي": lambda a, line: badge_tone_color(
            getter("منتقي_لون_شارة_حالة",
                   "لون_شارة_منتقي")(a, line)),
        "قيمة_رقم_حجز_فندق": getter(
            "حقل_رقم_حجز_فندق", "قيمة_رقم_حجز_فندق"),
        "عين_رقم_حجز_فندق": b_hotel_set,
        "هل_رقم_حجز_صحيح": lambda a, line:
            is_valid_hotel_booking(getter(
                "حقل_رقم_حجز_فندق",
                "هل_رقم_حجز_صحيح")(a, line)),
        "قيمة_حرارة_جسم": value_of(
            "حقل_حرارة_جسم_يدوي", "قيمة_حرارة_جسم", temp_value),
        "عين_حرارة_جسم": b_temp_set,
        "وصف_حرارة_حقل": lambda a, line: value_of(
            "حقل_حرارة_جسم_يدوي", "وصف_حرارة_حقل",
            temp_value)(a, line)["وصف"],
        "قيمة_قاعة_مؤتمرات": value_of(
            "بطاقة_حجز_قاعة_مؤتمرات", "قيمة_قاعة_مؤتمرات",
            conference_value),
        "بدل_تأكيد_قاعة_مؤتمرات": toggle_card(
            "بطاقة_حجز_قاعة_مؤتمرات", "بدل_تأكيد_قاعة_مؤتمرات",
            "confirmed"),
        "مقاعد_قاعة_بطاقة": lambda a, line: value_of(
            "بطاقة_حجز_قاعة_مؤتمرات", "مقاعد_قاعة_بطاقة",
            conference_value)(a, line)["باقية"],
        "قيمة_صيانة_أسانسير": board_value(
            "لوحة_صيانة_أسانسير_شهرية", "قيمة_صيانة_أسانسير"),
        "بدل_تم_صيانة_أسانسير": board_toggle(
            "لوحة_صيانة_أسانسير_شهرية", "بدل_تم_صيانة_أسانسير",
            "مهمة أسانسير"),
        "متأخرات_أسانسير_لوحة": lambda a, line:
            elevator_overdue_count(board_value(
                "لوحة_صيانة_أسانسير_شهرية",
                "متأخرات_أسانسير_لوحة")(a, line)),
        "قيمة_اشتراك_سباحة": value_of(
            "بطاقة_اشتراك_حمام_سباحة", "قيمة_اشتراك_سباحة",
            swimming_value),
        "سجل_زيارة_سباحة": b_swimming_visit,
        "زيارات_سباحة_بطاقة": lambda a, line: value_of(
            "بطاقة_اشتراك_حمام_سباحة", "زيارات_سباحة_بطاقة",
            swimming_value)(a, line)["باقية"],
        "قيمة_شنطة_مدرسة": board_value(
            "لوحة_تجهيز_شنطة_مدرسة", "قيمة_شنطة_مدرسة"),
        "بدل_تم_شنطة_مدرسة": board_toggle(
            "لوحة_تجهيز_شنطة_مدرسة", "بدل_تم_شنطة_مدرسة",
            "صنف شنطة"),
        "وزن_شنطة_لوحة": lambda a, line: school_bag_weight(
            board_value("لوحة_تجهيز_شنطة_مدرسة",
                        "وزن_شنطة_لوحة")(a, line)),
        "قيمة_موعد_أسنان": value_of(
            "بطاقة_موعد_طبيب_أسنان", "قيمة_موعد_أسنان",
            dentist_value),
        "بدل_تأكيد_أسنان": toggle_card(
            "بطاقة_موعد_طبيب_أسنان", "بدل_تأكيد_أسنان",
            "confirmed"),
        "باقي_أسنان_بطاقة": lambda a, line: value_of(
            "بطاقة_موعد_طبيب_أسنان", "باقي_أسنان_بطاقة",
            dentist_value)(a, line)["باقي"],
        "قيمة_نباتات_شرفة": board_value(
            "لوحة_متابعة_نباتات_شرفة", "قيمة_نباتات_شرفة"),
        "اسق_نبات_شرفة": b_water_balcony,
        "عطشانة_شرفة_لوحة": lambda a, line:
            balcony_thirsty_count(board_value(
                "لوحة_متابعة_نباتات_شرفة",
                "عطشانة_شرفة_لوحة")(a, line)),
        "قيمة_تذكرة_حديقة": value_of(
            "بطاقة_تذكرة_حديقة_حيوان", "قيمة_تذكرة_حديقة",
            zoo_value),
        "بدل_جاهزية_حديقة": toggle_card(
            "بطاقة_تذكرة_حديقة_حيوان", "بدل_جاهزية_حديقة",
            "ready"),
        "إجمالي_حديقة_بطاقة": lambda a, line: value_of(
            "بطاقة_تذكرة_حديقة_حيوان", "إجمالي_حديقة_بطاقة",
            zoo_value)(a, line)["إجمالي"],
        "قيمة_تمارين_تنفس": board_value(
            "لوحة_تمارين_تنفس_يومية", "قيمة_تمارين_تنفس"),
        "بدل_تم_تنفس": board_toggle(
            "لوحة_تمارين_تنفس_يومية", "بدل_تم_تنفس",
            "تمرين تنفس"),
        "دقائق_تنفس_لوحة": lambda a, line:
            breathing_minutes_done(board_value(
                "لوحة_تمارين_تنفس_يومية",
                "دقائق_تنفس_لوحة")(a, line)),
        "قيمة_ملعب_تنس": value_of(
            "بطاقة_حجز_ملعب_تنس", "قيمة_ملعب_تنس", tennis_value),
        "بدل_تأكيد_تنس": toggle_card(
            "بطاقة_حجز_ملعب_تنس", "بدل_تأكيد_تنس", "confirmed"),
        "إجمالي_تنس_بطاقة": lambda a, line: value_of(
            "بطاقة_حجز_ملعب_تنس", "إجمالي_تنس_بطاقة",
            tennis_value)(a, line)["إجمالي"],
        "قيمة_كلمات_إنجليزية": board_value(
            "لوحة_مراجعة_كلمات_إنجليزية", "قيمة_كلمات_إنجليزية"),
        "زود_كلمات_محفوظة": b_add_words,
        "باقي_كلمات_لوحة": lambda a, line: english_words_left(
            board_value("لوحة_مراجعة_كلمات_إنجليزية",
                        "باقي_كلمات_لوحة")(a, line)),
        "قيمة_اشتراك_مجلة": value_of(
            "بطاقة_اشتراك_مجلة_شهرية", "قيمة_اشتراك_مجلة",
            magazine_value),
        "استلم_عدد_مجلة": b_magazine_receive,
        "أعداد_مجلة_بطاقة": lambda a, line: value_of(
            "بطاقة_اشتراك_مجلة_شهرية", "أعداد_مجلة_بطاقة",
            magazine_value)(a, line)["باقية"],
        "قيمة_مكتبة_بيت": board_value(
            "لوحة_تنظيم_مكتبة_بيت", "قيمة_مكتبة_بيت"),
        "ضيف_كتاب_رف": b_add_book,
        "أماكن_مكتبة_لوحة": lambda a, line: library_free_places(
            board_value("لوحة_تنظيم_مكتبة_بيت",
                        "أماكن_مكتبة_لوحة")(a, line)),
        "قيمة_رحلة_نيلية": value_of(
            "بطاقة_رحلة_نيلية_زجاجية", "قيمة_رحلة_نيلية",
            nile_value),
        "بدل_جاهزية_رحلة_نيلية": toggle_card(
            "بطاقة_رحلة_نيلية_زجاجية", "بدل_جاهزية_رحلة_نيلية",
            "ready"),
        "إجمالي_نيلية_بطاقة": lambda a, line: value_of(
            "بطاقة_رحلة_نيلية_زجاجية", "إجمالي_نيلية_بطاقة",
            nile_value)(a, line)["إجمالي"],
        "قيمة_تحدي_خطوات": board_value(
            "لوحة_تحدي_خطوات_أسبوعي", "قيمة_تحدي_خطوات"),
        "حدث_خطوات_يوم": b_update_steps,
        "مجموع_خطوات_لوحة": lambda a, line: weekly_steps_total(
            board_value("لوحة_تحدي_خطوات_أسبوعي",
                        "مجموع_خطوات_لوحة")(a, line)),
        "نقاط_مصفوفة_ممتلئة": pure(
            dot_matrix_filled, 2, 2, "نقاط_مصفوفة_ممتلئة"),
        "نسبة_مصفوفة_نقاط": pure(
            dot_matrix_percent, 2, 2, "نسبة_مصفوفة_نقاط"),
        "قيم_تراكمية_منحنى": pure(
            cumulative_values, 1, 1, "قيم_تراكمية_منحنى"),
        "مجموع_تراكمي_منحنى": pure(
            cumulative_total, 1, 1, "مجموع_تراكمي_منحنى"),
        "نسبة_شريط_متوازي": pure(
            parallel_bar_percent, 2, 2, "نسبة_شريط_متوازي"),
        "باقي_شريط_متوازي": pure(
            parallel_bar_remaining, 2, 2, "باقي_شريط_متوازي"),
        "نسبة_حلقة_هدف_أك": pure(
            goal_ring_percent, 2, 2, "نسبة_حلقة_هدف_أك"),
        "حلقات_هدف_ممتلئة": pure(
            goal_rings_filled, 2, 2, "حلقات_هدف_ممتلئة"),
        "ظل_بطاقة_قيمة": pure(card_shadow_dp, 1, 1, "ظل_بطاقة_قيمة"),
        "تباعد_أقسام_قيمة": pure(
            section_spacing_dp, 1, 1, "تباعد_أقسام_قيمة"),
        "حجم_عنوان_قسم_قيمة": pure(
            section_heading_sp, 1, 1, "حجم_عنوان_قسم_قيمة"),
        "لون_شارة_حالة_قيمة": pure(
            badge_tone_color, 1, 1, "لون_شارة_حالة_قيمة"),
        "نظف_رقم_حجز_فندق": pure(
            normalize_hotel_booking, 1, 1, "نظف_رقم_حجز_فندق"),
        "هل_رقم_حجز_فندق": pure(
            is_valid_hotel_booking, 1, 1, "هل_رقم_حجز_فندق"),
        "وصف_حرارة_جسم_يدوي": pure(
            body_temp_label, 1, 1, "وصف_حرارة_جسم_يدوي"),
        "فرق_حرارة_عن_طبيعي": pure(
            body_temp_diff, 1, 1, "فرق_حرارة_عن_طبيعي"),
        "مقاعد_قاعة_باقية": pure(
            conference_seats_left, 2, 2, "مقاعد_قاعة_باقية"),
        "إيراد_قاعة_محجوزة": pure(
            conference_revenue, 2, 2, "إيراد_قاعة_محجوزة"),
        "نسبة_امتلاء_قاعة": pure(
            conference_occupancy, 2, 2, "نسبة_امتلاء_قاعة"),
        "مهام_أسانسير_متأخرة": pure(
            elevator_overdue_count, 1, 1, "مهام_أسانسير_متأخرة"),
        "أقرب_صيانة_أسانسير": pure(
            elevator_next_days, 1, 1, "أقرب_صيانة_أسانسير"),
        "زيارات_سباحة_باقية": pure(
            swimming_visits_left, 2, 2, "زيارات_سباحة_باقية"),
        "سعر_زيارة_سباحة": pure(
            swimming_visit_price, 2, 2, "سعر_زيارة_سباحة"),
        "وزن_شنطة_مدرسة": pure(
            school_bag_weight, 1, 1, "وزن_شنطة_مدرسة"),
        "نسبة_تجهيز_شنطة": pure(
            school_bag_percent, 1, 1, "نسبة_تجهيز_شنطة"),
        "باقي_حساب_أسنان": pure(
            dentist_balance, 2, 2, "باقي_حساب_أسنان"),
        "نسبة_عربون_أسنان": pure(
            dentist_deposit_percent, 2, 2, "نسبة_عربون_أسنان"),
        "نباتات_شرفة_عطشانة": pure(
            balcony_thirsty_count, 1, 1, "نباتات_شرفة_عطشانة"),
        "ساعات_شمس_شرفة": pure(
            balcony_sun_hours, 1, 1, "ساعات_شمس_شرفة"),
        "إجمالي_تذاكر_حديقة": pure(
            zoo_tickets_total, 4, 4, "إجمالي_تذاكر_حديقة"),
        "عدد_زوار_حديقة": pure(
            zoo_visitors_count, 2, 2, "عدد_زوار_حديقة"),
        "دقائق_تنفس_منجزة": pure(
            breathing_minutes_done, 1, 1, "دقائق_تنفس_منجزة"),
        "نسبة_تنفس_يومي": pure(
            breathing_percent, 1, 1, "نسبة_تنفس_يومي"),
        "إجمالي_ملعب_تنس": pure(
            tennis_court_total, 2, 2, "إجمالي_ملعب_تنس"),
        "نصيب_لاعب_تنس": pure(
            tennis_player_share, 3, 3, "نصيب_لاعب_تنس"),
        "كلمات_إنجليزية_باقية": pure(
            english_words_left, 1, 1, "كلمات_إنجليزية_باقية"),
        "نسبة_كلمات_محفوظة": pure(
            english_words_percent, 1, 1, "نسبة_كلمات_محفوظة"),
        "أعداد_مجلة_باقية": pure(
            magazine_issues_left, 2, 2, "أعداد_مجلة_باقية"),
        "سعر_عدد_مجلة": pure(
            magazine_issue_price, 2, 2, "سعر_عدد_مجلة"),
        "أماكن_رفوف_فاضية": pure(
            library_free_places, 1, 1, "أماكن_رفوف_فاضية"),
        "نسبة_امتلاء_مكتبة": pure(
            library_occupancy, 1, 1, "نسبة_امتلاء_مكتبة"),
        "إجمالي_رحلة_نيلية": pure(
            nile_cruise_total, 2, 2, "إجمالي_رحلة_نيلية"),
        "سعر_ساعة_رحلة_نيلية": pure(
            nile_cruise_hour_price, 3, 3, "سعر_ساعة_رحلة_نيلية"),
        "مجموع_خطوات_أسبوع": pure(
            weekly_steps_total, 1, 1, "مجموع_خطوات_أسبوع"),
        "أيام_هدف_خطوات": pure(
            weekly_steps_goal_days, 1, 1, "أيام_هدف_خطوات"),
        "مكونات_أندرويد_أك": pure(
            lambda: list(ANDROID_AK_COMPONENTS), 0, 0,
            "مكونات_أندرويد_أك"),
    }
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
