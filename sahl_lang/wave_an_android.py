"""موجة AN — أندرويد وتصميم: أعمدة مقارنة فترتين وأشرطة
انحراف عن متوسط وقطاعات نصف دائرية ومقياس قوسي مدرج
(Canvas)، منتقيات كثافة قائمة ولون تمييز هادي وعرض زر
رئيسي وحشوة صفحة جانبية، حقلا رقم تتبع شحنة ورطوبة غرفة
يدوي، وبطاقات ولوحات (قاعة دراسة/صيانة مكيفات/مكتبة
عامة/حقيبة سفر/طبيب عيون/أحواض سمك/مسرح/إطالة/ملعب كرة
قدم/قواعد عربية/نادي قراءة/أدراج مطبخ/جولة أثرية/تحدي
قراءة شهري). نفس الدلالات في
runtime/com/sahl/runtime/SahlWaveAN.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حجز
قاعة ولا شركة صيانة ولا مكتبة ولا طبيب ولا مسرح ولا ملعب
ولا نادي ولا جولة حقيقية؛ الكثافة ولون التمييز وعرض الزر
والحشوة قيم معلنة تطبقها على مكوناتك، ورقم التتبع تنسيق
شكلي مش تحقق من شركة شحن، ووصف الرطوبة من رقم مدخل
يدوياً مش قياس حساس؛ الزجاج تدرج شفاف بلمعة وحدود،
والضبابية الخلفية الحقيقية في زجاج_سائل (موجة 13) على
API 31+. لم يتم اختبار هذه الموجة على هاتف Galaxy A72
الحقيقي؛ الإثبات بناء APK ومحاكي/اختبارات فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_AN_ARITY", "WAVE_AN_CONTAINER", "check_wave_an",
           "make_wave_an_builtins", "period_change",
           "period_diff", "deviation_from_mean",
           "deviation_percent", "half_sector_share",
           "half_sector_angle", "arc_gauge_percent",
           "arc_gauge_segments", "list_density_dp",
           "accent_tone_color", "primary_button_percent",
           "page_side_padding_dp", "normalize_tracking",
           "is_valid_tracking", "humidity_label",
           "humidity_diff", "study_seats_left",
           "study_revenue", "study_occupancy",
           "ac_overdue_count", "ac_next_days",
           "public_library_visits_left",
           "public_library_visit_price", "travel_bag_weight",
           "travel_bag_percent", "eye_balance",
           "eye_deposit_percent", "fish_tanks_needing_change",
           "fish_total_litres", "theatre_tickets_total",
           "theatre_visitors_count", "stretching_minutes_done",
           "stretching_percent", "football_pitch_total",
           "football_player_share", "grammar_rules_left",
           "grammar_percent", "reading_meetings_left",
           "reading_meeting_price", "kitchen_free_places",
           "kitchen_occupancy", "archaeology_total",
           "archaeology_hour_price", "monthly_pages_total",
           "monthly_goal_days", "validate_period",
           "validate_deviation", "validate_half",
           "validate_arc", "validate_ac", "validate_travel",
           "validate_fish", "validate_stretching",
           "validate_grammar", "validate_kitchen",
           "validate_monthly", "ANDROID_AN_COMPONENTS",
           "LIST_DENSITIES", "ACCENT_TONES",
           "PRIMARY_BUTTON_WIDTHS", "PAGE_SIDE_PADDINGS"]

LIST_DENSITIES = [("مضغوطة", 44), ("متوازنة", 56),
                  ("مريحة", 68), ("واسعة", 80)]
ACCENT_TONES = [("فيروزي", "#2C6E7F"), ("أخضر هادي", "#256B57"),
                ("أزرق مطفي", "#315C7A"), ("رملي", "#8A6D3B")]
PRIMARY_BUTTON_WIDTHS = [("ضيق", 60), ("متوازن", 80),
                         ("واسع", 92), ("كامل", 100)]
PAGE_SIDE_PADDINGS = [("ضيقة", 12), ("متوازنة", 16),
                      ("واسعة", 24), ("فسيحة", 32)]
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


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def period_change(before, after):
    """نسبة تغير الفترة الثانية عن الأولى؛ صفر لو الأولى صفر."""
    if _num(before) <= 0:
        return 0
    return _round1((_num(after) - _num(before))
                   / _num(before) * 100)


def period_diff(before, after):
    return _round2(_num(after) - _num(before))


def deviation_from_mean(value, mean):
    return _round2(_num(value) - _num(mean))


def deviation_percent(value, mean):
    if _num(mean) == 0:
        return 0
    return _round1((_num(value) - _num(mean))
                   / abs(_num(mean)) * 100)


def half_sector_share(value, total):
    return _percent(value, total)


def half_sector_angle(value, total):
    """زاوية القطاع في نصف دائرة (180 درجة كحد أقصى)."""
    if _num(total) <= 0:
        return 0
    ratio = max(0.0, min(1.0, _num(value) / _num(total)))
    return _round1(ratio * 180)


def arc_gauge_percent(value, maximum):
    return _percent(value, maximum)


def arc_gauge_segments(value, maximum):
    """قطاعات ممتلئة من 12 في المقياس القوسي المدرج."""
    if _num(maximum) <= 0:
        return 0
    ratio = max(0.0, min(1.0, _num(value) / _num(maximum)))
    return int(math.floor(ratio * 12 + 0.5))


def list_density_dp(name):
    return _table(LIST_DENSITIES, name)


def accent_tone_color(name):
    wanted = _text(name).strip()
    for label, color in ACCENT_TONES:
        if label == wanted:
            return color
    return ""


def primary_button_percent(name):
    return _table(PRIMARY_BUTTON_WIDTHS, name)


def page_side_padding_dp(name):
    return _table(PAGE_SIDE_PADDINGS, name)


def normalize_tracking(value):
    """رقم تتبع شكلي TRK-12345678؛ مش تحقق من شركة شحن."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s\-_]+", "", text)
    m = re.fullmatch(r"TRK(\d{8})", text)
    if not m:
        return ""
    return "TRK-" + m.group(1)


def is_valid_tracking(value):
    return normalize_tracking(value) != ""


def humidity_label(percent_value):
    """وصف رطوبة مدخلة يدوياً؛ مش قياس حساس ولا تشخيص."""
    v = _num(percent_value)
    if v < 0 or v > 100:
        return "غير محسوبة"
    if v < 30:
        return "جافة"
    if v <= 55:
        return "مريحة"
    if v <= 70:
        return "رطبة"
    return "عالية جداً"


def humidity_diff(percent_value):
    """الفرق عن منتصف النطاق المريح المعلن (45%)."""
    return _round1(_num(percent_value) - 45)


def study_seats_left(seats, booked):
    return max(0, int(_num(seats)) - int(_num(booked)))


def study_revenue(booked, price_per_seat):
    return _round2(max(0, int(_num(booked)))
                   * max(0.0, _num(price_per_seat)))


def study_occupancy(booked, seats):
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


def ac_overdue_count(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 0),
                               ("تم", "done", False)])
    return sum(1 for r in rows
               if _num(r["أيام_باقية"]) < 0 and not r["تم"])


def ac_next_days(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 0),
                               ("تم", "done", False)])
    pending = [int(_num(r["أيام_باقية"])) for r in rows
               if not r["تم"]]
    return min(pending) if pending else 0


def public_library_visits_left(total, used):
    return max(0, int(_num(total)) - int(_num(used)))


def public_library_visit_price(total_price, total_visits):
    if int(_num(total_visits)) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price))
                   / int(_num(total_visits)))


def travel_bag_weight(items):
    rows = _named_rows(items, [("وزن", "weight", 0)])
    return _round2(sum(max(0.0, _num(r["وزن"])) for r in rows))


def travel_bag_percent(items):
    rows = _named_rows(items, [("تم", "done", False)])
    if not rows:
        return 0
    return _percent(sum(1 for r in rows if r["تم"]), len(rows))


def eye_balance(price, deposit):
    return _round2(max(0.0, _num(price) - _num(deposit)))


def eye_deposit_percent(deposit, price):
    return _percent(deposit, price)


def fish_tanks_needing_change(items):
    rows = _named_rows(items, [("كل_أيام", "every", 0),
                               ("مر_أيام", "passed", 0)])
    return sum(1 for r in rows
               if _num(r["كل_أيام"]) > 0
               and _num(r["مر_أيام"]) >= _num(r["كل_أيام"]))


def fish_total_litres(items):
    rows = _named_rows(items, [("لترات", "litres", 0)])
    return _round2(sum(max(0.0, _num(r["لترات"])) for r in rows))


def theatre_tickets_total(adults, children, adult_price,
                          child_price):
    return _round2(max(0, int(_num(adults)))
                   * max(0.0, _num(adult_price))
                   + max(0, int(_num(children)))
                   * max(0.0, _num(child_price)))


def theatre_visitors_count(adults, children):
    return max(0, int(_num(adults))) + max(0, int(_num(children)))


def stretching_minutes_done(items):
    rows = _named_rows(items, [("دقائق", "minutes", 0),
                               ("تم", "done", False)])
    return _norm(sum(max(0.0, _num(r["دقائق"])) for r in rows
                     if r["تم"]))


def stretching_percent(items):
    rows = _named_rows(items, [("دقائق", "minutes", 0)])
    total = sum(max(0.0, _num(r["دقائق"])) for r in rows)
    return _percent(stretching_minutes_done(items), total)


def football_pitch_total(hours, price_per_hour):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour)))


def football_player_share(hours, price_per_hour, players):
    if int(_num(players)) <= 0:
        return 0
    return _round2(football_pitch_total(hours, price_per_hour)
                   / int(_num(players)))


def grammar_rules_left(items):
    rows = _named_rows(items, [("قواعد", "rules", 0),
                               ("متقنة", "mastered", 0)])
    return sum(max(0, int(_num(r["قواعد"]))
                   - int(_num(r["متقنة"]))) for r in rows)


def grammar_percent(items):
    rows = _named_rows(items, [("قواعد", "rules", 0),
                               ("متقنة", "mastered", 0)])
    total = sum(max(0, int(_num(r["قواعد"]))) for r in rows)
    done = sum(max(0, int(_num(r["متقنة"]))) for r in rows)
    return _percent(done, total)


def reading_meetings_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def reading_meeting_price(total_price, total_meetings):
    if int(_num(total_meetings)) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price))
                   / int(_num(total_meetings)))


def kitchen_free_places(items):
    rows = _named_rows(items, [("أدوات", "tools", 0),
                               ("سعة", "capacity", 0)])
    return sum(max(0, int(_num(r["سعة"]))
                   - int(_num(r["أدوات"]))) for r in rows)


def kitchen_occupancy(items):
    rows = _named_rows(items, [("أدوات", "tools", 0),
                               ("سعة", "capacity", 0)])
    tools = sum(max(0, int(_num(r["أدوات"]))) for r in rows)
    capacity = sum(max(0, int(_num(r["سعة"]))) for r in rows)
    return _percent(tools, capacity)


def archaeology_total(people, price_per_person):
    return _round2(max(0, int(_num(people)))
                   * max(0.0, _num(price_per_person)))


def archaeology_hour_price(people, price_per_person, hours):
    if _num(hours) <= 0:
        return 0
    return _round2(archaeology_total(people, price_per_person)
                   / _num(hours))


def monthly_pages_total(items):
    rows = _named_rows(items, [("صفحات", "pages", 0)])
    return sum(max(0, int(_num(r["صفحات"]))) for r in rows)


def monthly_goal_days(items):
    rows = _named_rows(items, [("صفحات", "pages", 0),
                               ("هدف", "goal", 20)])
    return sum(1 for r in rows
               if _num(r["هدف"]) > 0
               and _num(r["صفحات"]) >= _num(r["هدف"]))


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


def validate_period(value, line=None):
    rows = _named(value, 2, 8, "رسم_أعمدة_مقارنة_فترتين", line,
                  [("قبل", "before", 0), ("بعد", "after", 0)])
    out = []
    for r in rows:
        before, after = _num(r["قبل"]), _num(r["بعد"])
        if before < 0 or after < 0:
            raise SahlError(
                "قيم مقارنة الفترتين ماينفعش تكون سالبة", line)
        if before == 0 and after == 0:
            raise SahlError(
                "عنصر مقارنة الفترتين لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "قبل": _norm(before),
                    "بعد": _norm(after),
                    "فرق": period_diff(before, after),
                    "نمو": period_change(before, after)})
    return out


def validate_deviation(value, line=None):
    rows = _named(value, 2, 12, "رسم_أشرطة_انحراف_عن_متوسط",
                  line, [("قيمة", "value", 0),
                         ("متوسط", "mean", 0)])
    out = []
    for r in rows:
        val, mean = _num(r["قيمة"]), _num(r["متوسط"])
        if mean == 0:
            raise SahlError(
                "متوسط أشرطة الانحراف ماينفعش يكون صفراً", line)
        out.append({"اسم": r["اسم"], "قيمة": _norm(val),
                    "متوسط": _norm(mean),
                    "انحراف": deviation_from_mean(val, mean),
                    "نسبة": deviation_percent(val, mean)})
    return out


def validate_half(value, line=None):
    rows = _named(value, 2, 8, "رسم_قطاعات_نصف_دائرية", line,
                  [("قيمة", "value", 0)])
    total = sum(max(0.0, _num(r["قيمة"])) for r in rows)
    if total <= 0:
        raise SahlError(
            "مجموع قطاعات النصف دائرية لازم يكون موجباً", line)
    out = []
    for r in rows:
        val = _num(r["قيمة"])
        if val < 0:
            raise SahlError(
                "قيمة القطاع النصف دائري ماينفعش تكون سالبة", line)
        out.append({"اسم": r["اسم"], "قيمة": _norm(val),
                    "حصة": half_sector_share(val, total),
                    "زاوية": half_sector_angle(val, total)})
    return out


def validate_arc(value, line=None):
    rows = _named(value, 1, 6, "رسم_مقياس_قوسي_مدرج", line,
                  [("قيمة", "value", 0), ("أقصى", "maximum", 100)])
    out = []
    for r in rows:
        val, maximum = _num(r["قيمة"]), _num(r["أقصى"])
        if maximum <= 0:
            raise SahlError(
                "أقصى المقياس القوسي لازم يكون موجباً", line)
        if val < 0 or val > maximum:
            raise SahlError(
                "قيمة المقياس القوسي لازم بين صفر والأقصى", line)
        out.append({"اسم": r["اسم"], "قيمة": _norm(val),
                    "أقصى": _norm(maximum),
                    "قطاعات": arc_gauge_segments(val, maximum),
                    "نسبة": arc_gauge_percent(val, maximum),
                    "باقي": _round2(maximum - val)})
    return out


def validate_ac(value, line=None):
    rows = _named(value, 1, 20, "لوحة_صيانة_مكيفات_شهرية", line,
                  [("أيام_باقية", "days_left", 30),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 365:
            raise SahlError(
                "أيام صيانة المكيفات لازم -365..365", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


def validate_travel(value, line=None):
    rows = _named(value, 1, 40, "لوحة_تجهيز_حقيبة_سفر", line,
                  [("وزن", "weight", 0.5), ("تم", "done", False)])
    out = []
    for r in rows:
        weight = _num(r["وزن"])
        if weight <= 0 or weight > 30:
            raise SahlError(
                "وزن صنف الحقيبة لازم أكبر من صفر ولحد 30 كيلو",
                line)
        out.append({"اسم": r["اسم"], "وزن": _norm(weight),
                    "تم": bool(r["تم"])})
    return out


def validate_fish(value, line=None):
    rows = _named(value, 1, 20, "لوحة_متابعة_أحواض_سمك", line,
                  [("كل_أيام", "every", 7),
                   ("مر_أيام", "passed", 0),
                   ("لترات", "litres", 40)])
    out = []
    for r in rows:
        every = int(_num(r["كل_أيام"]))
        passed = int(_num(r["مر_أيام"]))
        litres = _num(r["لترات"])
        if every <= 0 or passed < 0 or litres <= 0 or litres > 5000:
            raise SahlError(
                "أحواض السمك لازم كل_أيام موجب ولترات 1..5000",
                line)
        out.append({"اسم": r["اسم"], "كل_أيام": every,
                    "مر_أيام": passed, "لترات": _norm(litres),
                    "يحتاج_تغيير": passed >= every,
                    "باقي_أيام": max(0, every - passed)})
    return out


def validate_stretching(value, line=None):
    rows = _named(value, 1, 20, "لوحة_تمارين_إطالة_يومية", line,
                  [("دقائق", "minutes", 5), ("تم", "done", False)])
    out = []
    for r in rows:
        minutes = _num(r["دقائق"])
        if minutes <= 0 or minutes > 120:
            raise SahlError(
                "دقائق تمرين الإطالة لازم 1..120", line)
        out.append({"اسم": r["اسم"], "دقائق": _norm(minutes),
                    "تم": bool(r["تم"])})
    return out


def validate_grammar(value, line=None):
    rows = _named(value, 1, 30, "لوحة_مراجعة_قواعد_عربية", line,
                  [("قواعد", "rules", 10),
                   ("متقنة", "mastered", 0)])
    out = []
    for r in rows:
        rules = int(_num(r["قواعد"]))
        mastered = int(_num(r["متقنة"]))
        if rules <= 0 or mastered < 0 or mastered > rules:
            raise SahlError(
                "قواعد المجموعة لازم موجبة والمتقنة بين صفر وعددها",
                line)
        out.append({"اسم": r["اسم"], "قواعد": rules,
                    "متقنة": mastered, "باقية": rules - mastered,
                    "نسبة": _percent(mastered, rules)})
    return out


def validate_kitchen(value, line=None):
    rows = _named(value, 1, 24, "لوحة_تنظيم_أدراج_مطبخ", line,
                  [("أدوات", "tools", 0), ("سعة", "capacity", 20)])
    out = []
    for r in rows:
        tools = int(_num(r["أدوات"]))
        capacity = int(_num(r["سعة"]))
        if capacity <= 0 or tools < 0 or tools > capacity:
            raise SahlError(
                "سعة الدرج لازم موجبة والأدوات بين صفر والسعة",
                line)
        out.append({"اسم": r["اسم"], "أدوات": tools,
                    "سعة": capacity, "فاضي": capacity - tools,
                    "نسبة": _percent(tools, capacity)})
    return out


def validate_monthly(value, line=None):
    rows = _named(value, 1, 31, "لوحة_تحدي_قراءة_شهري", line,
                  [("صفحات", "pages", 0), ("هدف", "goal", 20)])
    out = []
    for r in rows:
        pages = int(_num(r["صفحات"]))
        goal = int(_num(r["هدف"]))
        if pages < 0 or pages > 2000 or goal <= 0:
            raise SahlError(
                "صفحات اليوم لازم 0..2000 والهدف موجب", line)
        out.append({"اسم": r["اسم"], "صفحات": pages,
                    "هدف": goal, "وصل": pages >= goal,
                    "نسبة": _percent(pages, goal)})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_مقارنة_فترتين", "period_value", "periodValue", 1, 1),
    ("حدث_مقارنة_فترتين", "update_period", "updatePeriod", 2, 2),
    ("أكبر_نمو_فترتين", "period_top", "periodTop", 1, 1),
    ("قيمة_انحراف_متوسط", "deviation_value", "deviationValue", 1, 1),
    ("حدث_انحراف_متوسط", "update_deviation", "updateDeviation", 2, 2),
    ("أبعد_انحراف_متوسط", "deviation_farthest", "deviationFarthest", 1, 1),
    ("قيمة_قطاعات_نصف", "half_sectors_value", "halfSectorsValue", 1, 1),
    ("حدث_قطاعات_نصف", "update_half_sectors", "updateHalfSectors", 2, 2),
    ("أكبر_قطاع_نصف", "half_sector_top", "halfSectorTop", 1, 1),
    ("قيمة_مقياس_قوسي", "arc_gauge_value", "arcGaugeValue", 1, 1),
    ("حدث_مقياس_قوسي", "update_arc_gauge", "updateArcGauge", 2, 2),
    ("أقرب_مقياس_قوسي", "arc_gauge_closest", "arcGaugeClosest", 1, 1),
    ("قيمة_كثافة_قائمة", "list_density_value", "listDensityValue", 1, 1),
    ("عين_كثافة_قائمة", "set_list_density", "setListDensity", 2, 2),
    ("كثافة_قائمة_منتقي", "list_density_dp_of", "listDensityDpOf", 1, 1),
    ("قيمة_لون_تمييز", "accent_tone_value", "accentToneValue", 1, 1),
    ("عين_لون_تمييز", "set_accent_tone", "setAccentTone", 2, 2),
    ("لون_تمييز_منتقي", "accent_tone_color_of", "accentToneColorOf", 1, 1),
    ("قيمة_عرض_زر", "primary_button_value", "primaryButtonValue", 1, 1),
    ("عين_عرض_زر", "set_primary_button", "setPrimaryButton", 2, 2),
    ("عرض_زر_منتقي", "primary_button_percent_of", "primaryButtonPercentOf", 1, 1),
    ("قيمة_حشوة_صفحة", "page_padding_value", "pagePaddingValue", 1, 1),
    ("عين_حشوة_صفحة", "set_page_padding", "setPagePadding", 2, 2),
    ("حشوة_صفحة_منتقي", "page_padding_dp_of", "pagePaddingDpOf", 1, 1),
    ("قيمة_رقم_تتبع", "tracking_value", "trackingValue", 1, 1),
    ("عين_رقم_تتبع", "set_tracking", "setTracking", 2, 2),
    ("هل_رقم_تتبع_صحيح", "tracking_valid", "trackingValid", 1, 1),
    ("قيمة_رطوبة_غرفة", "humidity_value", "humidityValue", 1, 1),
    ("عين_رطوبة_غرفة", "set_humidity", "setHumidity", 2, 2),
    ("وصف_رطوبة_حقل", "humidity_label_of", "humidityLabelOf", 1, 1),
    ("قيمة_قاعة_دراسة", "study_value", "studyValue", 1, 1),
    ("بدل_تأكيد_قاعة_دراسة", "toggle_study_confirm", "toggleStudyConfirm", 1, 1),
    ("مقاعد_دراسة_بطاقة", "study_seats_of", "studySeatsOf", 1, 1),
    ("قيمة_صيانة_مكيفات", "ac_board_value", "acValue", 1, 1),
    ("بدل_تم_صيانة_مكيفات", "toggle_ac_done", "toggleAcDone", 2, 2),
    ("متأخرات_مكيفات_لوحة", "ac_overdue_of", "acOverdueOf", 1, 1),
    ("قيمة_مكتبة_عامة", "public_library_value", "publicLibraryValue", 1, 1),
    ("سجل_زيارة_مكتبة_عامة", "record_library_visit", "recordLibraryVisit", 1, 1),
    ("باقي_زيارات_مكتبة_عامة", "library_left_of", "libraryLeftOf", 1, 1),
    ("قيمة_حقيبة_سفر", "travel_bag_value", "travelBagValue", 1, 1),
    ("بدل_تم_حقيبة_سفر", "toggle_travel_bag_done", "toggleTravelBagDone", 2, 2),
    ("وزن_حقيبة_لوحة", "travel_bag_weight_of", "travelBagWeightOf", 1, 1),
    ("قيمة_موعد_عيون", "eye_value", "eyeValue", 1, 1),
    ("بدل_تأكيد_عيون", "toggle_eye_confirm", "toggleEyeConfirm", 1, 1),
    ("باقي_عيون_بطاقة", "eye_balance_of", "eyeBalanceOf", 1, 1),
    ("قيمة_أحواض_سمك", "fish_value", "fishValue", 1, 1),
    ("غير_ماء_حوض_سمك", "change_tank_water", "changeTankWater", 2, 2),
    ("أحواض_تحتاج_تغيير_لوحة", "fish_needing_of", "fishNeedingOf", 1, 1),
    ("قيمة_تذكرة_مسرح", "theatre_value", "theatreValue", 1, 1),
    ("بدل_جاهزية_مسرح", "toggle_theatre_ready", "toggleTheatreReady", 1, 1),
    ("إجمالي_مسرح_بطاقة", "theatre_total_of", "theatreTotalOf", 1, 1),
    ("قيمة_تمارين_إطالة", "stretching_value", "stretchingValue", 1, 1),
    ("بدل_تم_إطالة", "toggle_stretching_done", "toggleStretchingDone", 2, 2),
    ("دقائق_إطالة_لوحة", "stretching_minutes_of", "stretchingMinutesOf", 1, 1),
    ("قيمة_ملعب_كرة", "football_value", "footballValue", 1, 1),
    ("بدل_تأكيد_كرة", "toggle_football_confirm", "toggleFootballConfirm", 1, 1),
    ("إجمالي_كرة_بطاقة", "football_total_of", "footballTotalOf", 1, 1),
    ("قيمة_قواعد_عربية", "grammar_value", "grammarValue", 1, 1),
    ("زود_قواعد_متقنة", "add_mastered_rules", "addMasteredRules", 2, 3),
    ("باقي_قواعد_لوحة", "grammar_left_of", "grammarLeftOf", 1, 1),
    ("قيمة_نادي_قراءة", "reading_club_value", "readingClubValue", 1, 1),
    ("احضر_لقاء_نادي_قراءة", "attend_reading_meeting", "attendReadingMeeting", 1, 1),
    ("لقاءات_قراءة_بطاقة", "reading_left_of", "readingLeftOf", 1, 1),
    ("قيمة_أدراج_مطبخ", "kitchen_value", "kitchenValue", 1, 1),
    ("ضيف_أداة_درج", "add_tool_to_drawer", "addToolToDrawer", 2, 3),
    ("أماكن_أدراج_لوحة", "kitchen_free_of", "kitchenFreeOf", 1, 1),
    ("قيمة_جولة_أثرية", "archaeology_value", "archaeologyValue", 1, 1),
    ("بدل_جاهزية_جولة_أثرية", "toggle_archaeology_ready", "toggleArchaeologyReady", 1, 1),
    ("إجمالي_أثرية_بطاقة", "archaeology_total_of", "archaeologyTotalOf", 1, 1),
    ("قيمة_تحدي_قراءة", "monthly_reading_value", "monthlyReadingValue", 1, 1),
    ("حدث_صفحات_يوم", "update_day_pages", "updateDayPages", 3, 3),
    ("مجموع_صفحات_لوحة", "monthly_pages_of", "monthlyPagesOf", 1, 1),
    ("نسبة_تغير_فترتين", "period_change", "periodChange", 2, 2),
    ("فرق_فترتين", "period_diff", "periodDiff", 2, 2),
    ("انحراف_عن_متوسط_قيمة", "deviation_from_mean", "deviationFromMean", 2, 2),
    ("نسبة_انحراف_متوسط", "deviation_percent", "deviationPercent", 2, 2),
    ("حصة_قطاع_نصف", "half_sector_share", "halfSectorShare", 2, 2),
    ("زاوية_قطاع_نصف", "half_sector_angle", "halfSectorAngle", 2, 2),
    ("نسبة_مقياس_قوسي", "arc_gauge_percent", "arcGaugePercent", 2, 2),
    ("قطاعات_مقياس_قوسي", "arc_gauge_segments", "arcGaugeSegments", 2, 2),
    ("كثافة_قائمة_قيمة", "list_density_dp", "listDensityDp", 1, 1),
    ("لون_تمييز_هادي_قيمة", "accent_tone_color", "accentToneColor", 1, 1),
    ("عرض_زر_رئيسي_قيمة", "primary_button_percent", "primaryButtonPercent", 1, 1),
    ("حشوة_صفحة_جانبية_قيمة", "page_side_padding_dp", "pageSidePaddingDp", 1, 1),
    ("نظف_رقم_تتبع_شحنة", "normalize_tracking", "normalizeTracking", 1, 1),
    ("هل_رقم_تتبع_شحنة", "is_valid_tracking", "isValidTracking", 1, 1),
    ("وصف_رطوبة_غرفة_يدوي", "humidity_label", "humidityLabel", 1, 1),
    ("فرق_رطوبة_عن_مريح", "humidity_diff", "humidityDiff", 1, 1),
    ("مقاعد_دراسة_باقية", "study_seats_left", "studySeatsLeft", 2, 2),
    ("إيراد_قاعة_دراسة", "study_revenue", "studyRevenue", 2, 2),
    ("نسبة_امتلاء_دراسة", "study_occupancy", "studyOccupancy", 2, 2),
    ("مهام_مكيفات_متأخرة", "ac_overdue_count", "acOverdueCount", 1, 1),
    ("أقرب_صيانة_مكيفات", "ac_next_days", "acNextDays", 1, 1),
    ("زيارات_مكتبة_عامة_باقية", "public_library_visits_left", "publicLibraryVisitsLeft", 2, 2),
    ("سعر_زيارة_مكتبة_عامة", "public_library_visit_price", "publicLibraryVisitPrice", 2, 2),
    ("وزن_حقيبة_سفر", "travel_bag_weight", "travelBagWeight", 1, 1),
    ("نسبة_تجهيز_حقيبة", "travel_bag_percent", "travelBagPercent", 1, 1),
    ("باقي_حساب_عيون", "eye_balance", "eyeBalance", 2, 2),
    ("نسبة_عربون_عيون", "eye_deposit_percent", "eyeDepositPercent", 2, 2),
    ("أحواض_سمك_تحتاج_تغيير", "fish_tanks_needing_change", "fishTanksNeedingChange", 1, 1),
    ("لترات_أحواض_سمك", "fish_total_litres", "fishTotalLitres", 1, 1),
    ("إجمالي_تذاكر_مسرح", "theatre_tickets_total", "theatreTicketsTotal", 4, 4),
    ("عدد_زوار_مسرح", "theatre_visitors_count", "theatreVisitorsCount", 2, 2),
    ("دقائق_إطالة_منجزة", "stretching_minutes_done", "stretchingMinutesDone", 1, 1),
    ("نسبة_إطالة_يومية", "stretching_percent", "stretchingPercent", 1, 1),
    ("إجمالي_ملعب_كرة_قدم", "football_pitch_total", "footballPitchTotal", 2, 2),
    ("نصيب_لاعب_كرة_قدم", "football_player_share", "footballPlayerShare", 3, 3),
    ("قواعد_عربية_باقية", "grammar_rules_left", "grammarRulesLeft", 1, 1),
    ("نسبة_قواعد_متقنة", "grammar_percent", "grammarPercent", 1, 1),
    ("لقاءات_نادي_قراءة_باقية", "reading_meetings_left", "readingMeetingsLeft", 2, 2),
    ("سعر_لقاء_نادي_قراءة", "reading_meeting_price", "readingMeetingPrice", 2, 2),
    ("أماكن_أدراج_فاضية", "kitchen_free_places", "kitchenFreePlaces", 1, 1),
    ("نسبة_امتلاء_أدراج", "kitchen_occupancy", "kitchenOccupancy", 1, 1),
    ("إجمالي_جولة_أثرية", "archaeology_total", "archaeologyTotal", 2, 2),
    ("سعر_ساعة_جولة_أثرية", "archaeology_hour_price", "archaeologyHourPrice", 3, 3),
    ("مجموع_صفحات_شهر", "monthly_pages_total", "monthlyPagesTotal", 1, 1),
    ("أيام_هدف_قراءة", "monthly_goal_days", "monthlyGoalDays", 1, 1),
    ("مكونات_أندرويد_أن", "android_an_components", "androidAnComponents", 0, 0),
]
WAVE_AN_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_AN_ARITY[_ar] = (_lo, _hi, f"SahlWaveAN.{_java}")
    WAVE_AN_ARITY[_en] = (_lo, _hi, f"SahlWaveAN.{_java}")

_CONTAINER_SPECS = [
    ("رسم_أعمدة_مقارنة_فترتين", "period_comparison_columns", "periodComparisonColumns"),
    ("رسم_أشرطة_انحراف_عن_متوسط", "mean_deviation_bars", "meanDeviationBars"),
    ("رسم_قطاعات_نصف_دائرية", "half_donut_sectors", "halfDonutSectors"),
    ("رسم_مقياس_قوسي_مدرج", "segmented_arc_gauges", "segmentedArcGauges"),
    ("منتقي_كثافة_قائمة_واجهة", "list_density_picker", "listDensityPicker"),
    ("منتقي_لون_تمييز_هادي", "accent_tone_picker", "accentTonePicker"),
    ("منتقي_عرض_زر_رئيسي", "primary_button_width_picker", "primaryButtonWidthPicker"),
    ("منتقي_حشوة_صفحة_جانبية", "page_side_padding_picker", "pageSidePaddingPicker"),
    ("حقل_رقم_تتبع_شحنة", "shipment_tracking_input", "shipmentTrackingInput"),
    ("حقل_رطوبة_غرفة_يدوي", "manual_room_humidity_input", "manualRoomHumidityInput"),
    ("بطاقة_حجز_قاعة_دراسة", "study_room_card", "studyRoomCard"),
    ("لوحة_صيانة_مكيفات_شهرية", "ac_maintenance_board", "acMaintenanceBoard"),
    ("بطاقة_اشتراك_مكتبة_عامة", "public_library_card", "publicLibraryCard"),
    ("لوحة_تجهيز_حقيبة_سفر", "travel_bag_board", "travelBagBoard"),
    ("بطاقة_موعد_طبيب_عيون", "eye_doctor_card", "eyeDoctorCard"),
    ("لوحة_متابعة_أحواض_سمك", "fish_tanks_board", "fishTanksBoard"),
    ("بطاقة_تذكرة_مسرح_زجاجية", "theatre_ticket_card", "theatreTicketCard"),
    ("لوحة_تمارين_إطالة_يومية", "stretching_board", "stretchingBoard"),
    ("بطاقة_حجز_ملعب_كرة_قدم", "football_pitch_card", "footballPitchCard"),
    ("لوحة_مراجعة_قواعد_عربية", "arabic_grammar_board", "arabicGrammarBoard"),
    ("بطاقة_اشتراك_نادي_قراءة", "reading_club_card", "readingClubCard"),
    ("لوحة_تنظيم_أدراج_مطبخ", "kitchen_drawers_board", "kitchenDrawersBoard"),
    ("بطاقة_جولة_أثرية_زجاجية", "archaeology_tour_card", "archaeologyTourCard"),
    ("لوحة_تحدي_قراءة_شهري", "monthly_reading_board", "monthlyReadingBoard"),
]
WAVE_AN_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_AN_CONTAINER[_ar] = f"SahlWaveAN.{_java}"
    WAVE_AN_CONTAINER[_en] = f"SahlWaveAN.{_java}"
ANDROID_AN_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_an(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات AN."""
    list_checks = {
        "رسم_أعمدة_مقارنة_فترتين": validate_period,
        "period_comparison_columns": validate_period,
        "رسم_أشرطة_انحراف_عن_متوسط": validate_deviation,
        "mean_deviation_bars": validate_deviation,
        "رسم_قطاعات_نصف_دائرية": validate_half,
        "half_donut_sectors": validate_half,
        "رسم_مقياس_قوسي_مدرج": validate_arc,
        "segmented_arc_gauges": validate_arc,
        "لوحة_صيانة_مكيفات_شهرية": validate_ac,
        "ac_maintenance_board": validate_ac,
        "لوحة_تجهيز_حقيبة_سفر": validate_travel,
        "travel_bag_board": validate_travel,
        "لوحة_متابعة_أحواض_سمك": validate_fish,
        "fish_tanks_board": validate_fish,
        "لوحة_تمارين_إطالة_يومية": validate_stretching,
        "stretching_board": validate_stretching,
        "لوحة_مراجعة_قواعد_عربية": validate_grammar,
        "arabic_grammar_board": validate_grammar,
        "لوحة_تنظيم_أدراج_مطبخ": validate_kitchen,
        "kitchen_drawers_board": validate_kitchen,
        "لوحة_تحدي_قراءة_شهري": validate_monthly,
        "monthly_reading_board": validate_monthly,
    }
    option_checks = {
        "منتقي_كثافة_قائمة_واجهة": lambda v: list_density_dp(v) >= 0,
        "list_density_picker": lambda v: list_density_dp(v) >= 0,
        "منتقي_لون_تمييز_هادي": lambda v: accent_tone_color(v) != "",
        "accent_tone_picker": lambda v: accent_tone_color(v) != "",
        "منتقي_عرض_زر_رئيسي":
            lambda v: primary_button_percent(v) >= 0,
        "primary_button_width_picker":
            lambda v: primary_button_percent(v) >= 0,
        "منتقي_حشوة_صفحة_جانبية":
            lambda v: page_side_padding_dp(v) >= 0,
        "page_side_padding_picker":
            lambda v: page_side_padding_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حجز_قاعة_دراسة", "study_room_card"), 1,
         lambda v: v > 0, "مقاعد قاعة الدراسة لازم تكون موجبة"),
        (("بطاقة_اشتراك_مكتبة_عامة", "public_library_card"), 1,
         lambda v: v > 0, "زيارات المكتبة العامة لازم تكون موجبة"),
        (("بطاقة_موعد_طبيب_عيون", "eye_doctor_card"), 3,
         lambda v: 5 <= v <= 240, "مدة موعد العيون لازم 5..240 دقيقة"),
        (("بطاقة_حجز_ملعب_كرة_قدم", "football_pitch_card"), 1,
         lambda v: 0 < v <= 12,
         "ساعات ملعب الكرة لازم أكبر من صفر ولحد 12"),
        (("بطاقة_اشتراك_نادي_قراءة", "reading_club_card"), 1,
         lambda v: v > 0, "لقاءات نادي القراءة لازم تكون موجبة"),
        (("بطاقة_جولة_أثرية_زجاجية", "archaeology_tour_card"), 1,
         lambda v: 1 <= v <= 200, "أفراد الجولة الأثرية لازم 1..200"),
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
                if name in ("حقل_رقم_تتبع_شحنة",
                            "shipment_tracking_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_tracking(lit):
                        errors.append(SahlError(
                            f"حقل_رقم_تتبع_شحنة رقم مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_رطوبة_غرفة_يدوي",
                            "manual_room_humidity_input") \
                        and len(args) > 1:
                    hum = _literal(args[1])
                    if isinstance(hum, (int, float)) \
                            and not 0 <= hum <= 100:
                        errors.append(SahlError(
                            "رطوبة الغرفة اليدوية لازم 0..100", node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_an_builtins(out=None, call_value=None):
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
        h = {"__uiAN": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiAN") in kinds:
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
    def chart(kind, validator, metric_key, metric_abs=False):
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
            if metric_abs:
                best = max(rows,
                           key=lambda r: abs(_num(r[metric_key])))
            else:
                best = max(rows, key=lambda r: _num(r[metric_key]))
            return copy.deepcopy(best)
        return create, value, update, metric

    (b_period, b_period_value, b_period_update,
     b_period_top) = chart("رسم_أعمدة_مقارنة_فترتين",
                           validate_period, "نمو")
    (b_dev, b_dev_value, b_dev_update,
     b_dev_far) = chart("رسم_أشرطة_انحراف_عن_متوسط",
                        validate_deviation, "انحراف", True)
    (b_half, b_half_value, b_half_update,
     b_half_top) = chart("رسم_قطاعات_نصف_دائرية",
                         validate_half, "قيمة")
    (b_arc, b_arc_value, b_arc_update,
     b_arc_close) = chart("رسم_مقياس_قوسي_مدرج",
                          validate_arc, "نسبة")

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

    (b_density, b_density_value,
     b_density_set) = option_picker("منتقي_كثافة_قائمة_واجهة",
                                    LIST_DENSITIES)
    (b_accent, b_accent_value,
     b_accent_set) = option_picker("منتقي_لون_تمييز_هادي",
                                   ACCENT_TONES)
    (b_button, b_button_value,
     b_button_set) = option_picker("منتقي_عرض_زر_رئيسي",
                                   PRIMARY_BUTTON_WIDTHS)
    (b_padding, b_padding_value,
     b_padding_set) = option_picker("منتقي_حشوة_صفحة_جانبية",
                                    PAGE_SIDE_PADDINGS)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_tracking(a, line):
        arity(a, 1, 3, "حقل_رقم_تتبع_شحنة", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_tracking(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رقم التتبع لازم بصيغة TRK-12345678", line)
        show(f"[حقل_رقم_تتبع_شحنة: {title} = {value or 'فاضي'}]")
        return handle("حقل_رقم_تتبع_شحنة", title=title,
                      value=value, __cb=cb)

    def b_tracking_set(a, line):
        arity(a, 2, 2, "عين_رقم_تتبع", line)
        h = as_handle(a[0], ("حقل_رقم_تتبع_شحنة",),
                      "عين_رقم_تتبع", line)
        raw = _text(a[1])
        value = normalize_tracking(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رقم التتبع لازم بصيغة TRK-12345678", line)
        return set_value(h, "value", value, line)

    def _parse_humidity(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"-?\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "رطوبة الغرفة لازم رقماً بين 0 و100", line)
        v = _num(value)
        if v < 0 or v > 100:
            raise SahlError(
                "رطوبة الغرفة اليدوية لازم 0..100", line)
        return _norm(v)

    def _humidity_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "فرق": None, "مدخلة": False}
        return {"قيمة": v, "وصف": humidity_label(v),
                "فرق": humidity_diff(v), "مدخلة": True}

    def b_humidity(a, line):
        arity(a, 1, 3, "حقل_رطوبة_غرفة_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_humidity(a[1], line) if len(a) > 1 else None
        show(f"[حقل_رطوبة_غرفة_يدوي: {title} = "
             f"{_humidity_dict(v)['وصف']}]")
        return handle("حقل_رطوبة_غرفة_يدوي", title=title,
                      value=v, __cb=cb)

    def b_humidity_value(a, line):
        arity(a, 1, 1, "قيمة_رطوبة_غرفة", line)
        h = as_handle(a[0], ("حقل_رطوبة_غرفة_يدوي",),
                      "قيمة_رطوبة_غرفة", line)
        return _humidity_dict(h["value"])

    def b_humidity_set(a, line):
        arity(a, 2, 2, "عين_رطوبة_غرفة", line)
        h = as_handle(a[0], ("حقل_رطوبة_غرفة_يدوي",),
                      "عين_رطوبة_غرفة", line)
        v = _parse_humidity(a[1], line)
        if h["value"] != v:
            h["value"] = v
            fire(h, _humidity_dict(v), line)
        return _humidity_dict(v)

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

    (b_ac, b_ac_value, b_ac_metric) = board(
        "لوحة_صيانة_مكيفات_شهرية", validate_ac, ac_overdue_count)
    (b_travel, b_travel_value, b_travel_metric) = board(
        "لوحة_تجهيز_حقيبة_سفر", validate_travel, travel_bag_weight)
    (b_fish, b_fish_value, b_fish_metric) = board(
        "لوحة_متابعة_أحواض_سمك", validate_fish,
        fish_tanks_needing_change)
    (b_stretch, b_stretch_value, b_stretch_metric) = board(
        "لوحة_تمارين_إطالة_يومية", validate_stretching,
        stretching_minutes_done)
    (b_grammar, b_grammar_value, b_grammar_metric) = board(
        "لوحة_مراجعة_قواعد_عربية", validate_grammar,
        grammar_rules_left)
    (b_kitchen, b_kitchen_value, b_kitchen_metric) = board(
        "لوحة_تنظيم_أدراج_مطبخ", validate_kitchen,
        kitchen_free_places)
    (b_monthly, b_monthly_value, b_monthly_metric) = board(
        "لوحة_تحدي_قراءة_شهري", validate_monthly,
        monthly_pages_total)

    def b_fish_change(a, line):
        arity(a, 2, 2, "غير_ماء_حوض_سمك", line)
        h = as_handle(a[0], ("لوحة_متابعة_أحواض_سمك",),
                      "غير_ماء_حوض_سمك", line)
        item = board_item(h, a[1], line, "غير_ماء_حوض_سمك")
        item["مر_أيام"] = 0
        h["value"] = validate_fish(h["value"], line)
        fire(h, copy.deepcopy(h["value"]), line)
        return copy.deepcopy(h["value"])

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

    def b_monthly_update(a, line):
        arity(a, 3, 3, "حدث_صفحات_يوم", line)
        h = as_handle(a[0], ("لوحة_تحدي_قراءة_شهري",),
                      "حدث_صفحات_يوم", line)
        item = board_item(h, a[1], line, "حدث_صفحات_يوم")
        pages = int(_num(a[2]))
        if pages < 0 or pages > 2000:
            raise SahlError("صفحات اليوم لازم 0..2000", line)
        item["صفحات"] = pages
        h["value"] = validate_monthly(h["value"], line)
        fire(h, copy.deepcopy(h["value"]), line)
        return copy.deepcopy(h["value"])

    # ---------- بطاقات ----------
    def card(kind, fields, defaults, value_fn, metric_fn,
             action, fire_bool):
        """fields: أسماء الحقول الرقمية/النصية بعد العنوان."""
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
        if kind == "بطاقة_حجز_قاعة_دراسة":
            need(_num(s["مقاعد"]) > 0, "مقاعد قاعة الدراسة لازم موجبة")
            need(0 <= _num(s["محجوز"]) <= _num(s["مقاعد"]),
                 "محجوز قاعة الدراسة لازم بين صفر والمقاعد")
            need(_num(s["سعر_مقعد"]) >= 0, "سعر المقعد ماينفعش سالباً")
        elif kind == "بطاقة_اشتراك_مكتبة_عامة":
            need(_num(s["زيارات"]) > 0, "زيارات المكتبة لازم موجبة")
            need(0 <= _num(s["مستخدم"]) <= _num(s["زيارات"]),
                 "زيارات المكتبة المستخدمة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0, "سعر الاشتراك ماينفعش سالباً")
        elif kind == "بطاقة_موعد_طبيب_عيون":
            need(5 <= _num(s["دقائق"]) <= 240,
                 "مدة موعد العيون لازم 5..240 دقيقة")
            need(_num(s["سعر"]) >= 0
                 and 0 <= _num(s["عربون"]) <= _num(s["سعر"]),
                 "عربون العيون لازم بين صفر والسعر")
        elif kind == "بطاقة_تذكرة_مسرح_زجاجية":
            need(_num(s["كبار"]) >= 0 and _num(s["أطفال"]) >= 0
                 and _num(s["كبار"]) + _num(s["أطفال"]) > 0,
                 "تذاكر المسرح لازم زائر واحد على الأقل")
            need(_num(s["سعر_كبير"]) >= 0
                 and _num(s["سعر_طفل"]) >= 0,
                 "أسعار تذاكر المسرح ماينفعش سالبة")
        elif kind == "بطاقة_حجز_ملعب_كرة_قدم":
            need(0 < _num(s["ساعات"]) <= 12,
                 "ساعات ملعب الكرة لازم أكبر من صفر ولحد 12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["لاعبون"]) > 0,
                 "سعر ساعة الملعب واللاعبون لازم موجبين")
        elif kind == "بطاقة_اشتراك_نادي_قراءة":
            need(_num(s["لقاءات"]) > 0, "لقاءات نادي القراءة لازم موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["لقاءات"]),
                 "لقاءات نادي القراءة المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0, "سعر نادي القراءة ماينفعش سالباً")
        elif kind == "بطاقة_جولة_أثرية_زجاجية":
            need(1 <= _num(s["أفراد"]) <= 200,
                 "أفراد الجولة الأثرية لازم 1..200")
            need(_num(s["سعر_فرد"]) >= 0 and _num(s["ساعات"]) > 0,
                 "سعر فرد الجولة وساعاتها لازم موجبين")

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

    (b_study, b_study_value, b_study_act,
     b_study_metric) = card(
        "بطاقة_حجز_قاعة_دراسة",
        ["مقاعد", "محجوز", "سعر_مقعد", "مؤكد"], [40, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"], "مقاعد": int(_num(s["مقاعد"])),
                   "محجوز": int(_num(s["محجوز"])),
                   "باقي": study_seats_left(s["مقاعد"], s["محجوز"]),
                   "إيراد": study_revenue(s["محجوز"], s["سعر_مقعد"]),
                   "امتلاء": study_occupancy(s["محجوز"], s["مقاعد"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: study_seats_left(s["مقاعد"], s["محجوز"]),
        toggle_field("مؤكد"), True)
    (b_pub, b_pub_value, b_pub_act, b_pub_metric) = card(
        "بطاقة_اشتراك_مكتبة_عامة",
        ["زيارات", "مستخدم", "سعر"], [12, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "زيارات": int(_num(s["زيارات"])),
                   "مستخدم": int(_num(s["مستخدم"])),
                   "باقية": public_library_visits_left(
                       s["زيارات"], s["مستخدم"]),
                   "سعر_زيارة": public_library_visit_price(
                       s["سعر"], s["زيارات"])},
        lambda s: public_library_visits_left(s["زيارات"],
                                             s["مستخدم"]),
        increment_field("مستخدم", "زيارات"), False)
    (b_eye, b_eye_value, b_eye_act, b_eye_metric) = card(
        "بطاقة_موعد_طبيب_عيون",
        ["خدمة", "سعر", "دقائق", "عربون", "مؤكد"],
        ["كشف نظر", 0, 30, 0, False],
        lambda s: {"عنوان": s["عنوان"], "خدمة": _text(s["خدمة"]),
                   "سعر": _norm(_num(s["سعر"])),
                   "دقائق": int(_num(s["دقائق"])),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": eye_balance(s["سعر"], s["عربون"]),
                   "نسبة_عربون": eye_deposit_percent(
                       s["عربون"], s["سعر"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: eye_balance(s["سعر"], s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_theatre, b_theatre_value, b_theatre_act,
     b_theatre_metric) = card(
        "بطاقة_تذكرة_مسرح_زجاجية",
        ["كبار", "أطفال", "سعر_كبير", "سعر_طفل", "جاهز"],
        [1, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "كبار": int(_num(s["كبار"])),
                   "أطفال": int(_num(s["أطفال"])),
                   "زوار": theatre_visitors_count(s["كبار"],
                                                  s["أطفال"]),
                   "إجمالي": theatre_tickets_total(
                       s["كبار"], s["أطفال"], s["سعر_كبير"],
                       s["سعر_طفل"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: theatre_tickets_total(
            s["كبار"], s["أطفال"], s["سعر_كبير"], s["سعر_طفل"]),
        toggle_field("جاهز"), True)
    (b_foot, b_foot_value, b_foot_act, b_foot_metric) = card(
        "بطاقة_حجز_ملعب_كرة_قدم",
        ["ساعات", "سعر_ساعة", "لاعبون", "مؤكد"], [1, 0, 10, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": _norm(_num(s["ساعات"])),
                   "إجمالي": football_pitch_total(s["ساعات"],
                                                  s["سعر_ساعة"]),
                   "نصيب_لاعب": football_player_share(
                       s["ساعات"], s["سعر_ساعة"], s["لاعبون"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: football_pitch_total(s["ساعات"], s["سعر_ساعة"]),
        toggle_field("مؤكد"), True)
    (b_club, b_club_value, b_club_act, b_club_metric) = card(
        "بطاقة_اشتراك_نادي_قراءة",
        ["لقاءات", "حضر", "سعر"], [12, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "لقاءات": int(_num(s["لقاءات"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": reading_meetings_left(s["لقاءات"],
                                                  s["حضر"]),
                   "سعر_لقاء": reading_meeting_price(
                       s["سعر"], s["لقاءات"])},
        lambda s: reading_meetings_left(s["لقاءات"], s["حضر"]),
        increment_field("حضر", "لقاءات"), False)
    (b_arch, b_arch_value, b_arch_act, b_arch_metric) = card(
        "بطاقة_جولة_أثرية_زجاجية",
        ["أفراد", "سعر_فرد", "ساعات", "جاهز"], [2, 0, 3, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أفراد": int(_num(s["أفراد"])),
                   "ساعات": _norm(_num(s["ساعات"])),
                   "إجمالي": archaeology_total(s["أفراد"],
                                               s["سعر_فرد"]),
                   "سعر_ساعة": archaeology_hour_price(
                       s["أفراد"], s["سعر_فرد"], s["ساعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: archaeology_total(s["أفراد"], s["سعر_فرد"]),
        toggle_field("جاهز"), True)

    builtins = {
        "رسم_أعمدة_مقارنة_فترتين": b_period,
        "period_comparison_columns": b_period,
        "رسم_أشرطة_انحراف_عن_متوسط": b_dev,
        "mean_deviation_bars": b_dev,
        "رسم_قطاعات_نصف_دائرية": b_half,
        "half_donut_sectors": b_half,
        "رسم_مقياس_قوسي_مدرج": b_arc,
        "segmented_arc_gauges": b_arc,
        "منتقي_كثافة_قائمة_واجهة": b_density,
        "list_density_picker": b_density,
        "منتقي_لون_تمييز_هادي": b_accent,
        "accent_tone_picker": b_accent,
        "منتقي_عرض_زر_رئيسي": b_button,
        "primary_button_width_picker": b_button,
        "منتقي_حشوة_صفحة_جانبية": b_padding,
        "page_side_padding_picker": b_padding,
        "حقل_رقم_تتبع_شحنة": b_tracking,
        "shipment_tracking_input": b_tracking,
        "حقل_رطوبة_غرفة_يدوي": b_humidity,
        "manual_room_humidity_input": b_humidity,
        "بطاقة_حجز_قاعة_دراسة": b_study,
        "study_room_card": b_study,
        "لوحة_صيانة_مكيفات_شهرية": b_ac,
        "ac_maintenance_board": b_ac,
        "بطاقة_اشتراك_مكتبة_عامة": b_pub,
        "public_library_card": b_pub,
        "لوحة_تجهيز_حقيبة_سفر": b_travel,
        "travel_bag_board": b_travel,
        "بطاقة_موعد_طبيب_عيون": b_eye,
        "eye_doctor_card": b_eye,
        "لوحة_متابعة_أحواض_سمك": b_fish,
        "fish_tanks_board": b_fish,
        "بطاقة_تذكرة_مسرح_زجاجية": b_theatre,
        "theatre_ticket_card": b_theatre,
        "لوحة_تمارين_إطالة_يومية": b_stretch,
        "stretching_board": b_stretch,
        "بطاقة_حجز_ملعب_كرة_قدم": b_foot,
        "football_pitch_card": b_foot,
        "لوحة_مراجعة_قواعد_عربية": b_grammar,
        "arabic_grammar_board": b_grammar,
        "بطاقة_اشتراك_نادي_قراءة": b_club,
        "reading_club_card": b_club,
        "لوحة_تنظيم_أدراج_مطبخ": b_kitchen,
        "kitchen_drawers_board": b_kitchen,
        "بطاقة_جولة_أثرية_زجاجية": b_arch,
        "archaeology_tour_card": b_arch,
        "لوحة_تحدي_قراءة_شهري": b_monthly,
        "monthly_reading_board": b_monthly,
        "قيمة_مقارنة_فترتين": b_period_value,
        "حدث_مقارنة_فترتين": b_period_update,
        "أكبر_نمو_فترتين": b_period_top,
        "قيمة_انحراف_متوسط": b_dev_value,
        "حدث_انحراف_متوسط": b_dev_update,
        "أبعد_انحراف_متوسط": b_dev_far,
        "قيمة_قطاعات_نصف": b_half_value,
        "حدث_قطاعات_نصف": b_half_update,
        "أكبر_قطاع_نصف": b_half_top,
        "قيمة_مقياس_قوسي": b_arc_value,
        "حدث_مقياس_قوسي": b_arc_update,
        "أقرب_مقياس_قوسي": b_arc_close,
        "قيمة_كثافة_قائمة": b_density_value,
        "عين_كثافة_قائمة": b_density_set,
        "كثافة_قائمة_منتقي": derived(b_density_value, list_density_dp),
        "قيمة_لون_تمييز": b_accent_value,
        "عين_لون_تمييز": b_accent_set,
        "لون_تمييز_منتقي": derived(b_accent_value, accent_tone_color),
        "قيمة_عرض_زر": b_button_value,
        "عين_عرض_زر": b_button_set,
        "عرض_زر_منتقي": derived(b_button_value,
                                 primary_button_percent),
        "قيمة_حشوة_صفحة": b_padding_value,
        "عين_حشوة_صفحة": b_padding_set,
        "حشوة_صفحة_منتقي": derived(b_padding_value,
                                    page_side_padding_dp),
        "قيمة_رقم_تتبع": lambda a, line: as_handle(
            a[0], ("حقل_رقم_تتبع_شحنة",), "قيمة_رقم_تتبع",
            line)["value"] if not arity(a, 1, 1, "قيمة_رقم_تتبع",
                                       line) else None,
        "عين_رقم_تتبع": b_tracking_set,
        "هل_رقم_تتبع_صحيح": lambda a, line: is_valid_tracking(
            as_handle(a[0], ("حقل_رقم_تتبع_شحنة",),
                      "هل_رقم_تتبع_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رقم_تتبع_صحيح", line) else None,
        "قيمة_رطوبة_غرفة": b_humidity_value,
        "عين_رطوبة_غرفة": b_humidity_set,
        "وصف_رطوبة_حقل": lambda a, line:
            b_humidity_value(a, line)["وصف"],
        "قيمة_قاعة_دراسة": b_study_value,
        "بدل_تأكيد_قاعة_دراسة": b_study_act,
        "مقاعد_دراسة_بطاقة": b_study_metric,
        "قيمة_صيانة_مكيفات": b_ac_value,
        "بدل_تم_صيانة_مكيفات": toggle_done(
            "لوحة_صيانة_مكيفات_شهرية", validate_ac, True),
        "متأخرات_مكيفات_لوحة": b_ac_metric,
        "قيمة_مكتبة_عامة": b_pub_value,
        "سجل_زيارة_مكتبة_عامة": b_pub_act,
        "باقي_زيارات_مكتبة_عامة": b_pub_metric,
        "قيمة_حقيبة_سفر": b_travel_value,
        "بدل_تم_حقيبة_سفر": toggle_done(
            "لوحة_تجهيز_حقيبة_سفر", validate_travel),
        "وزن_حقيبة_لوحة": b_travel_metric,
        "قيمة_موعد_عيون": b_eye_value,
        "بدل_تأكيد_عيون": b_eye_act,
        "باقي_عيون_بطاقة": b_eye_metric,
        "قيمة_أحواض_سمك": b_fish_value,
        "غير_ماء_حوض_سمك": b_fish_change,
        "أحواض_تحتاج_تغيير_لوحة": b_fish_metric,
        "قيمة_تذكرة_مسرح": b_theatre_value,
        "بدل_جاهزية_مسرح": b_theatre_act,
        "إجمالي_مسرح_بطاقة": b_theatre_metric,
        "قيمة_تمارين_إطالة": b_stretch_value,
        "بدل_تم_إطالة": toggle_done(
            "لوحة_تمارين_إطالة_يومية", validate_stretching),
        "دقائق_إطالة_لوحة": b_stretch_metric,
        "قيمة_ملعب_كرة": b_foot_value,
        "بدل_تأكيد_كرة": b_foot_act,
        "إجمالي_كرة_بطاقة": b_foot_metric,
        "قيمة_قواعد_عربية": b_grammar_value,
        "زود_قواعد_متقنة": add_amount(
            "لوحة_مراجعة_قواعد_عربية", validate_grammar,
            "متقنة", "قواعد", "زود_قواعد_متقنة"),
        "باقي_قواعد_لوحة": b_grammar_metric,
        "قيمة_نادي_قراءة": b_club_value,
        "احضر_لقاء_نادي_قراءة": b_club_act,
        "لقاءات_قراءة_بطاقة": b_club_metric,
        "قيمة_أدراج_مطبخ": b_kitchen_value,
        "ضيف_أداة_درج": add_amount(
            "لوحة_تنظيم_أدراج_مطبخ", validate_kitchen,
            "أدوات", "سعة", "ضيف_أداة_درج"),
        "أماكن_أدراج_لوحة": b_kitchen_metric,
        "قيمة_جولة_أثرية": b_arch_value,
        "بدل_جاهزية_جولة_أثرية": b_arch_act,
        "إجمالي_أثرية_بطاقة": b_arch_metric,
        "قيمة_تحدي_قراءة": b_monthly_value,
        "حدث_صفحات_يوم": b_monthly_update,
        "مجموع_صفحات_لوحة": b_monthly_metric,
        "نسبة_تغير_فترتين": pure(period_change, 2, 2,
                                  "نسبة_تغير_فترتين"),
        "فرق_فترتين": pure(period_diff, 2, 2, "فرق_فترتين"),
        "انحراف_عن_متوسط_قيمة": pure(deviation_from_mean, 2, 2,
                                      "انحراف_عن_متوسط_قيمة"),
        "نسبة_انحراف_متوسط": pure(deviation_percent, 2, 2,
                                   "نسبة_انحراف_متوسط"),
        "حصة_قطاع_نصف": pure(half_sector_share, 2, 2,
                              "حصة_قطاع_نصف"),
        "زاوية_قطاع_نصف": pure(half_sector_angle, 2, 2,
                                "زاوية_قطاع_نصف"),
        "نسبة_مقياس_قوسي": pure(arc_gauge_percent, 2, 2,
                                 "نسبة_مقياس_قوسي"),
        "قطاعات_مقياس_قوسي": pure(arc_gauge_segments, 2, 2,
                                   "قطاعات_مقياس_قوسي"),
        "كثافة_قائمة_قيمة": pure(list_density_dp, 1, 1,
                                 "كثافة_قائمة_قيمة"),
        "لون_تمييز_هادي_قيمة": pure(accent_tone_color, 1, 1,
                                     "لون_تمييز_هادي_قيمة"),
        "عرض_زر_رئيسي_قيمة": pure(primary_button_percent, 1, 1,
                                   "عرض_زر_رئيسي_قيمة"),
        "حشوة_صفحة_جانبية_قيمة": pure(page_side_padding_dp, 1, 1,
                                       "حشوة_صفحة_جانبية_قيمة"),
        "نظف_رقم_تتبع_شحنة": pure(normalize_tracking, 1, 1,
                                   "نظف_رقم_تتبع_شحنة"),
        "هل_رقم_تتبع_شحنة": pure(is_valid_tracking, 1, 1,
                                  "هل_رقم_تتبع_شحنة"),
        "وصف_رطوبة_غرفة_يدوي": pure(humidity_label, 1, 1,
                                     "وصف_رطوبة_غرفة_يدوي"),
        "فرق_رطوبة_عن_مريح": pure(humidity_diff, 1, 1,
                                   "فرق_رطوبة_عن_مريح"),
        "مقاعد_دراسة_باقية": pure(study_seats_left, 2, 2,
                                  "مقاعد_دراسة_باقية"),
        "إيراد_قاعة_دراسة": pure(study_revenue, 2, 2,
                                 "إيراد_قاعة_دراسة"),
        "نسبة_امتلاء_دراسة": pure(study_occupancy, 2, 2,
                                  "نسبة_امتلاء_دراسة"),
        "مهام_مكيفات_متأخرة": pure(ac_overdue_count, 1, 1,
                                   "مهام_مكيفات_متأخرة"),
        "أقرب_صيانة_مكيفات": pure(ac_next_days, 1, 1,
                                  "أقرب_صيانة_مكيفات"),
        "زيارات_مكتبة_عامة_باقية": pure(
            public_library_visits_left, 2, 2,
            "زيارات_مكتبة_عامة_باقية"),
        "سعر_زيارة_مكتبة_عامة": pure(
            public_library_visit_price, 2, 2,
            "سعر_زيارة_مكتبة_عامة"),
        "وزن_حقيبة_سفر": pure(travel_bag_weight, 1, 1,
                               "وزن_حقيبة_سفر"),
        "نسبة_تجهيز_حقيبة": pure(travel_bag_percent, 1, 1,
                                  "نسبة_تجهيز_حقيبة"),
        "باقي_حساب_عيون": pure(eye_balance, 2, 2,
                               "باقي_حساب_عيون"),
        "نسبة_عربون_عيون": pure(eye_deposit_percent, 2, 2,
                                 "نسبة_عربون_عيون"),
        "أحواض_سمك_تحتاج_تغيير": pure(
            fish_tanks_needing_change, 1, 1,
            "أحواض_سمك_تحتاج_تغيير"),
        "لترات_أحواض_سمك": pure(fish_total_litres, 1, 1,
                                 "لترات_أحواض_سمك"),
        "إجمالي_تذاكر_مسرح": pure(theatre_tickets_total, 4, 4,
                                   "إجمالي_تذاكر_مسرح"),
        "عدد_زوار_مسرح": pure(theatre_visitors_count, 2, 2,
                               "عدد_زوار_مسرح"),
        "دقائق_إطالة_منجزة": pure(stretching_minutes_done, 1, 1,
                                   "دقائق_إطالة_منجزة"),
        "نسبة_إطالة_يومية": pure(stretching_percent, 1, 1,
                                  "نسبة_إطالة_يومية"),
        "إجمالي_ملعب_كرة_قدم": pure(football_pitch_total, 2, 2,
                                     "إجمالي_ملعب_كرة_قدم"),
        "نصيب_لاعب_كرة_قدم": pure(football_player_share, 3, 3,
                                   "نصيب_لاعب_كرة_قدم"),
        "قواعد_عربية_باقية": pure(grammar_rules_left, 1, 1,
                                   "قواعد_عربية_باقية"),
        "نسبة_قواعد_متقنة": pure(grammar_percent, 1, 1,
                                  "نسبة_قواعد_متقنة"),
        "لقاءات_نادي_قراءة_باقية": pure(reading_meetings_left, 2, 2,
                                         "لقاءات_نادي_قراءة_باقية"),
        "سعر_لقاء_نادي_قراءة": pure(reading_meeting_price, 2, 2,
                                     "سعر_لقاء_نادي_قراءة"),
        "أماكن_أدراج_فاضية": pure(kitchen_free_places, 1, 1,
                                   "أماكن_أدراج_فاضية"),
        "نسبة_امتلاء_أدراج": pure(kitchen_occupancy, 1, 1,
                                   "نسبة_امتلاء_أدراج"),
        "إجمالي_جولة_أثرية": pure(archaeology_total, 2, 2,
                                   "إجمالي_جولة_أثرية"),
        "سعر_ساعة_جولة_أثرية": pure(archaeology_hour_price, 3, 3,
                                     "سعر_ساعة_جولة_أثرية"),
        "مجموع_صفحات_شهر": pure(monthly_pages_total, 1, 1,
                                 "مجموع_صفحات_شهر"),
        "أيام_هدف_قراءة": pure(monthly_goal_days, 1, 1,
                                "أيام_هدف_قراءة"),
        "مكونات_أندرويد_أن": pure(
            lambda: list(ANDROID_AN_COMPONENTS), 0, 0,
            "مكونات_أندرويد_أن"),
    }
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
