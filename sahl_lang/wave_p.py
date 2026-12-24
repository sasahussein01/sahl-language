"""موجة P — أندرويد وتصميم: تدفق ومساحات وقطبي وارتباط،
قراءة وإحداثيات وبوصلة وسرعة، رسم حر وملاحظة منسقة ومقاعد
وجدول وطابور ومزاد وأهداف وعادة ووجبات ومباراة.
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveP.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيلمس الشاشة — بيحتفظ
بحالة المكون وبينادي الرد عند التغيير بس وبيطبع سطر معاينة.
الرسم واللمس الحقيقيان في APK بس. الطابور والمزاد والمباراة
والجدول والوجبات حالة وردود من بيانات معطاة، مش خدمة حجز
ولا مزاد ولا بث مباراة ولا تقويم نظام حقيقي؛ احفظ ردودها
بـ«احفظ» أو اربطها بخدمتك. الإحداثيات والبوصلة قيم معطاة
ومحسوبة، مش موقع GPS ولا حساس بوصلة — الموقع الحقيقي في
واجهات الموقع الأساسية.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_P_ARITY", "WAVE_P_CONTAINER", "check_wave_p",
           "make_wave_p_builtins", "WAVE_P_COMPONENTS",
           "validate_sankey", "validate_treemap", "validate_polar",
           "validate_correlation", "validate_gradients",
           "validate_schedule", "validate_queue", "validate_goals",
           "validate_habit_days", "validate_meals",
           "validate_seats", "validate_stroke",
           "sankey_flows", "treemap_areas", "polar_sectors",
           "strongest_correlation", "compass_direction",
           "format_coordinates", "valid_coordinates",
           "duration_at_speed", "habit_streaks",
           "normalize_hex_p", "WEEKDAYS_P", "SPEEDS_P",
           "LINE_SPACINGS_P"]

WEEKDAYS_P = ["السبت", "الأحد", "الاثنين", "الثلاثاء",
              "الأربعاء", "الخميس", "الجمعة"]
SPEEDS_P = [0.5, 0.75, 1, 1.25, 1.5, 2]
LINE_SPACINGS_P = [1, 1.15, 1.3, 1.5, 1.8]
_DIRECTIONS = ["شمال", "شمال شرق", "شرق", "جنوب شرق",
               "جنوب", "جنوب غرب", "غرب", "شمال غرب"]
_HEX_RE = re.compile(r"#?[0-9A-Fa-f]{3}([0-9A-Fa-f]{3})?")
_TIME_RE = re.compile(r"(\d{1,2}):(\d{2})")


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
        return float(str(v).strip())
    except (ValueError, TypeError):
        return 0.0


def _norm(v):
    return int(v) if float(v) == int(v) and abs(v) < 9e15 else float(v)


def _round(v, places):
    factor = 10 ** places
    sign = -1 if v < 0 else 1
    return _norm(sign * math.floor(abs(v) * factor + 0.5) / factor)


def _round1(v):
    return _round(v, 1)


def _round2(v):
    return _round(v, 2)


def _round3(v):
    return _round(v, 3)


def _clamp(value, lo, hi):
    lo, hi = _num(lo), _num(hi)
    if lo > hi:
        lo, hi = hi, lo
    return _norm(max(lo, min(hi, _num(value))))


def normalize_hex_p(value):
    """ينضف لوناً ست عشرياً لـ#RRGGBB كبير؛ الغلط = \"\"."""
    text = _text(value).strip()
    if not _HEX_RE.fullmatch(text):
        return ""
    digits = text.lstrip("#").upper()
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return "#" + digits


def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def _titled(value, lo, hi, label, line):
    out, titles = [], set()
    for item in _items(value, lo, hi, label, line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            amount = _num(item.get("قيمة", item.get("value", 0)))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            title, amount = _text(item[0]), _num(item[1])
        else:
            raise SahlError(f"عنصر {label} لازم {{عنوان، قيمة}}", line)
        if not title or title in titles:
            raise SahlError(
                f"عنصر {label} من غير عنوان أو عنوانه مكرر", line)
        if amount < 0:
            raise SahlError(f"قيم {label} ماينفعش تكون سالبة", line)
        titles.add(title)
        out.append({"عنوان": title, "قيمة": _norm(amount)})
    if sum(i["قيمة"] for i in out) <= 0:
        raise SahlError(f"{label} مجموع قيمه لازم يكون موجباً", line)
    return out


# ---------------- تحقق الرسوم ----------------
def validate_sankey(value, line=None):
    out, seen = [], set()
    for item in _items(value, 2, 12, "رسم_سانكي", line):
        if isinstance(item, dict):
            src = _text(item.get("من", item.get("from", "")))
            dst = _text(item.get("إلى", item.get("to", "")))
            amount = _num(item.get("قيمة", item.get("value", 0)))
        elif isinstance(item, (list, tuple)) and len(item) >= 3:
            src, dst, amount = _text(item[0]), _text(item[1]), \
                _num(item[2])
        else:
            raise SahlError(
                "عنصر رسم_سانكي لازم {من، إلى، قيمة}", line)
        if not src or not dst or src == dst:
            raise SahlError(
                "تدفق رسم_سانكي لازم من وإلى مختلفين", line)
        if amount <= 0:
            raise SahlError(
                "قيمة تدفق رسم_سانكي لازم تكون موجبة", line)
        key = (src, dst)
        if key in seen:
            raise SahlError(
                f"تدفق رسم_سانكي مكرر «{src} ← {dst}»", line)
        seen.add(key)
        out.append({"من": src, "إلى": dst, "قيمة": _norm(amount)})
    total = sum(i["قيمة"] for i in out)
    for item in out:
        item["نسبة"] = _round1(item["قيمة"] / total * 100)
    return out


def _treemap_layout(items):
    rects = {}

    def split(group, x, y, w, h):
        if len(group) == 1:
            rects[group[0]["عنوان"]] = (x, y, w, h)
            return
        total = sum(i["قيمة"] for i in group)
        acc, cut = 0.0, 1
        for i, item in enumerate(group[:-1]):
            acc += item["قيمة"]
            if acc >= total / 2:
                cut = i + 1
                break
            cut = i + 2
        first, rest = group[:cut], group[cut:]
        share = sum(i["قيمة"] for i in first) / total
        if w >= h:
            split(first, x, y, w * share, h)
            split(rest, x + w * share, y, w * (1 - share), h)
        else:
            split(first, x, y, w, h * share)
            split(rest, x, y + h * share, w, h * (1 - share))

    split(sorted(items, key=lambda i: -i["قيمة"]), 0, 0, 100, 100)
    return rects


def validate_treemap(value, line=None):
    items = _titled(value, 2, 12, "رسم_مساحات_شجرية", line)
    total = sum(i["قيمة"] for i in items)
    rects = _treemap_layout(items)
    for item in items:
        item["نسبة"] = _round1(item["قيمة"] / total * 100)
        x, y, w, h = rects[item["عنوان"]]
        item["س"] = _round2(x)
        item["ص"] = _round2(y)
        item["عرض"] = _round2(w)
        item["ارتفاع"] = _round2(h)
    return items


def validate_polar(value, line=None):
    items = _titled(value, 3, 12, "رسم_قطبي", line)
    peak = max(i["قيمة"] for i in items)
    step = 360 / len(items)
    for i, item in enumerate(items):
        item["نسبة_نصف_قطر"] = _round1(item["قيمة"] / peak * 100)
        item["زاوية_بداية"] = _round1(i * step)
        item["زاوية_نهاية"] = _round1((i + 1) * step)
    return items


def validate_correlation(labels, matrix, line=None):
    names, seen = [], set()
    for raw in _items(labels, 2, 8, "رسم_مصفوفة_ارتباط", line):
        name = _text(raw)
        if not name or name in seen:
            raise SahlError(
                "تسمية رسم_مصفوفة_ارتباط فاضية أو مكررة", line)
        seen.add(name)
        names.append(name)
    if not isinstance(matrix, (list, tuple)) \
            or len(matrix) != len(names):
        raise SahlError(
            "مصفوفة رسم_مصفوفة_ارتباط لازم مربعة بعدد التسميات",
            line)
    rows = []
    for row in matrix:
        if not isinstance(row, (list, tuple)) \
                or len(row) != len(names):
            raise SahlError(
                "كل صف في رسم_مصفوفة_ارتباط لازم بعدد التسميات",
                line)
        rows.append([_num(v) for v in row])
    for i in range(len(names)):
        for j in range(len(names)):
            v = rows[i][j]
            if v < -1 or v > 1:
                raise SahlError(
                    "قيم رسم_مصفوفة_ارتباط لازم بين -1 و1", line)
            if abs(v - rows[j][i]) > 0.001:
                raise SahlError(
                    "رسم_مصفوفة_ارتباط لازم تكون متماثلة", line)
        if abs(rows[i][i] - 1) > 0.001:
            raise SahlError(
                "قطر رسم_مصفوفة_ارتباط لازم يكون 1", line)
        rows[i][i] = 1
    clean = [[_round3(v) for v in row] for row in rows]
    return {"تسميات": names, "مصفوفة": clean,
            "أقوى_زوج": _strongest(names, clean)}


def _strongest(names, rows):
    best = {"أول": names[0], "ثاني": names[1],
            "قيمة": _round3(rows[0][1])}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            if abs(rows[i][j]) > abs(best["قيمة"]):
                best = {"أول": names[i], "ثاني": names[j],
                        "قيمة": _round3(rows[i][j])}
    return best


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def sankey_flows(value):
    try:
        return validate_sankey(value)
    except SahlError:
        return []


def treemap_areas(value):
    try:
        return validate_treemap(value)
    except SahlError:
        return []


def polar_sectors(value):
    try:
        return validate_polar(value)
    except SahlError:
        return []


def strongest_correlation(labels, matrix):
    try:
        return validate_correlation(labels, matrix)["أقوى_زوج"]
    except SahlError:
        return {}


def compass_direction(degrees):
    deg = _num(degrees) % 360
    return _DIRECTIONS[int((deg + 22.5) // 45) % 8]


def valid_coordinates(lat, lng):
    return -90 <= _num(lat) <= 90 and -180 <= _num(lng) <= 180


def format_coordinates(lat, lng):
    if not valid_coordinates(lat, lng):
        return ""
    return f"{_num(lat):.4f}, {_num(lng):.4f}"


def duration_at_speed(seconds, speed):
    rate = _num(speed)
    if rate <= 0 or _num(seconds) < 0:
        return 0
    return _round1(_num(seconds) / max(0.25, min(4, rate)))


def habit_streaks(days):
    vals = [bool(v) for v in days] \
        if isinstance(days, (list, tuple)) else []
    if not vals:
        return {"حالية": 0, "أطول": 0, "نسبة": 0, "مكتمل": 0}
    current = 0
    for v in reversed(vals):
        if not v:
            break
        current += 1
    longest = run = 0
    for v in vals:
        run = run + 1 if v else 0
        longest = max(longest, run)
    done = sum(1 for v in vals if v)
    return {"حالية": current, "أطول": longest,
            "نسبة": _round1(done / len(vals) * 100),
            "مكتمل": done}


# ---------------- تحقق باقي المكونات ----------------
def validate_gradients(value, line=None):
    out, titles = [], set()
    for item in _items(value, 2, 8, "منتقي_تدرج_لوني", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            colors = item.get("ألوان", item.get("colors", []))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            title, colors = _text(item[0]), item[1]
        else:
            raise SahlError(
                "عنصر منتقي_تدرج_لوني لازم {عنوان، ألوان}", line)
        if not title or title in titles:
            raise SahlError(
                "تدرج من غير عنوان أو عنوانه مكرر", line)
        cleaned = []
        for raw in _items(colors, 2, 5, "ألوان التدرج", line):
            color = normalize_hex_p(raw)
            if not color:
                raise SahlError(
                    f"لون تدرج مش صالح «{_text(raw)}»", line)
            cleaned.append(color)
        titles.add(title)
        out.append({"عنوان": title, "ألوان": cleaned})
    return out


def _time_minutes(value, label, line):
    m = _TIME_RE.fullmatch(_text(value).strip())
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise SahlError(f"{label} وقت بصيغة HH:MM", line)
    return int(m.group(1)) * 60 + int(m.group(2))


def _schedule_entry(item, line):
    if isinstance(item, dict):
        day = _text(item.get("يوم", item.get("day", "")))
        subject = _text(item.get("مادة",
                                 item.get("subject",
                                          item.get("عنوان", ""))))
        start = _text(item.get("بداية", item.get("start", "")))
        end = _text(item.get("نهاية", item.get("end", "")))
        place = _text(item.get("مكان", item.get("place", "")))
    elif isinstance(item, (list, tuple)) and len(item) >= 4:
        day, subject, start, end = (_text(item[0]), _text(item[1]),
                                    _text(item[2]), _text(item[3]))
        place = _text(item[4]) if len(item) > 4 else ""
    else:
        raise SahlError(
            "حصة جدول_حصص_أسبوعي لازم {يوم، مادة، بداية، نهاية}",
            line)
    if day not in WEEKDAYS_P:
        raise SahlError(f"يوم حصة مش معروف «{day}»", line)
    if not subject:
        raise SahlError("حصة جدول_حصص_أسبوعي من غير مادة", line)
    start_m = _time_minutes(start, "بداية الحصة", line)
    end_m = _time_minutes(end, "نهاية الحصة", line)
    if end_m <= start_m:
        raise SahlError(
            "نهاية الحصة لازم بعد بدايتها", line)
    return {"يوم": day, "مادة": subject,
            "بداية": f"{start_m // 60:02d}:{start_m % 60:02d}",
            "نهاية": f"{end_m // 60:02d}:{end_m % 60:02d}",
            "مكان": place}


def _sort_schedule(entries):
    return sorted(entries, key=lambda e: (
        WEEKDAYS_P.index(e["يوم"]), e["بداية"], e["مادة"]))


def validate_schedule(value, line=None):
    out, seen = [], set()
    for item in _items(value, 1, 40, "جدول_حصص_أسبوعي", line):
        entry = _schedule_entry(item, line)
        key = (entry["يوم"], entry["مادة"], entry["بداية"])
        if key in seen:
            raise SahlError("حصة جدول_حصص_أسبوعي مكررة", line)
        seen.add(key)
        out.append(entry)
    return _sort_schedule(out)


def _queue_person(item, line):
    if isinstance(item, dict):
        name = _text(item.get("اسم", item.get("name",
                                               item.get("عنوان", ""))))
        priority = int(_clamp(item.get("أولوية",
                                       item.get("priority", 3)),
                              1, 5))
        reason = _text(item.get("سبب", item.get("reason", "")))
    elif isinstance(item, (list, tuple)) and item:
        name = _text(item[0])
        priority = int(_clamp(item[1], 1, 5)) if len(item) > 1 else 3
        reason = _text(item[2]) if len(item) > 2 else ""
    else:
        name, priority, reason = _text(item), 3, ""
    if not name:
        raise SahlError("شخص قائمة_انتظار_ذكية من غير اسم", line)
    return {"اسم": name, "أولوية": priority, "سبب": reason}


def validate_queue(value, line=None):
    out, names = [], set()
    for item in _items(value, 1, 50, "قائمة_انتظار_ذكية", line):
        person = _queue_person(item, line)
        if person["اسم"] in names:
            raise SahlError(
                "اسم قائمة_انتظار_ذكية مكرر", line)
        names.add(person["اسم"])
        out.append(person)
    return sorted(out, key=lambda p: -p["أولوية"])


def validate_goals(value, line=None):
    out, titles = [], set()
    for item in _items(value, 1, 12, "لوحة_أهداف_أسبوعية", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            goal = _num(item.get("هدف", item.get("goal", 0)))
            current = _num(item.get("حالي",
                                    item.get("current", 0)))
            icon = _text(item.get("أيقونة",
                                  item.get("icon", "star")))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            title, goal = _text(item[0]), _num(item[1])
            current = _num(item[2]) if len(item) > 2 else 0
            icon = _text(item[3]) if len(item) > 3 else "star"
        else:
            raise SahlError(
                "هدف لوحة_أهداف_أسبوعية لازم {عنوان، هدف}", line)
        if not title or title in titles:
            raise SahlError("هدف من غير عنوان أو عنوانه مكرر", line)
        if goal <= 0:
            raise SahlError("هدف لوحة_أهداف_أسبوعية لازم موجباً",
                            line)
        current = _clamp(current, 0, goal)
        titles.add(title)
        out.append({"عنوان": title, "هدف": _norm(goal),
                    "حالي": current, "أيقونة": icon or "star",
                    "نسبة": _round1(current / goal * 100)})
    return out


def validate_habit_days(value, line=None):
    return [bool(v) for v in
            _items(value, 7, 31, "متتبع_عادة_سلسلة", line)]


def validate_meals(value, line=None):
    out, days = [], set()
    for item in _items(value, 1, 7, "مخطط_وجبات_أسبوعي", line):
        if isinstance(item, dict):
            day = _text(item.get("يوم", item.get("day", "")))
            meals = [_text(item.get(k, item.get(en, "")))
                     for k, en in (("فطار", "breakfast"),
                                   ("غدا", "lunch"),
                                   ("عشا", "dinner"))]
        elif isinstance(item, (list, tuple)) and item:
            day = _text(item[0])
            meals = [_text(item[i]) if len(item) > i else ""
                     for i in (1, 2, 3)]
        else:
            raise SahlError(
                "يوم مخطط_وجبات_أسبوعي لازم {يوم، فطار، غدا، عشا}",
                line)
        if day not in WEEKDAYS_P:
            raise SahlError(f"يوم وجبات مش معروف «{day}»", line)
        if day in days:
            raise SahlError("يوم مخطط_وجبات_أسبوعي مكرر", line)
        days.add(day)
        out.append({"يوم": day, "فطار": meals[0],
                    "غدا": meals[1], "عشا": meals[2]})
    return sorted(out, key=lambda e: WEEKDAYS_P.index(e["يوم"]))


def seat_label(row, col):
    return f"{chr(65 + row)}{col + 1}"


def validate_seats(rows, cols, occupied, line=None):
    rows = int(_clamp(rows, 1, 12))
    cols = int(_clamp(cols, 1, 16))
    valid = {seat_label(r, c) for r in range(rows)
             for c in range(cols)}
    taken, seen = [], set()
    if occupied is not None:
        if not isinstance(occupied, (list, tuple)):
            raise SahlError(
                "منتقي_مقاعد المشغول قائمة مقاعد", line)
        for raw in occupied:
            label = _text(raw).strip().upper()
            if label not in valid:
                raise SahlError(
                    f"مقعد مش موجود في الشبكة «{label}»", line)
            if label in seen:
                raise SahlError(f"مقعد مشغول مكرر «{label}»", line)
            seen.add(label)
            taken.append(label)
    return rows, cols, taken


def validate_stroke(value, line=None):
    points = []
    for item in _items(value, 2, 500, "ضربة رسم حر", line):
        if isinstance(item, dict):
            x = _num(item.get("س", item.get("x", 0)))
            y = _num(item.get("ص", item.get("y", 0)))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            x, y = _num(item[0]), _num(item[1])
        else:
            raise SahlError("نقطة رسم حر لازم [س، ص]", line)
        points.append({"س": _clamp(x, 0, 1000),
                       "ص": _clamp(y, 0, 1000)})
    return points


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_سانكي", "sankey_value", "sankeyValue", 1, 1),
    ("حدث_سانكي", "update_sankey", "updateSankey", 2, 2),
    ("مجموع_تدفق_سانكي", "sankey_total", "sankeyTotal", 1, 1),
    ("أقوى_تدفق_سانكي", "sankey_strongest", "sankeyStrongest", 1, 1),
    ("قيمة_مساحات_شجرية", "treemap_value", "treemapValue", 1, 1),
    ("حدث_مساحات_شجرية", "update_treemap", "updateTreemap", 2, 2),
    ("أكبر_مساحة_شجرية", "treemap_largest", "treemapLargest", 1, 1),
    ("قيمة_قطبي", "polar_value", "polarValue", 1, 1),
    ("حدث_قطبي", "update_polar", "updatePolar", 2, 2),
    ("أعلى_قطاع_قطبي", "polar_peak", "polarPeak", 1, 1),
    ("قيمة_ارتباط", "correlation_value", "correlationValue", 1, 1),
    ("حدث_ارتباط", "update_correlation", "updateCorrelation", 3, 3),
    ("قيمة_ارتباط_زوج", "correlation_pair", "correlationPair", 3, 3),
    ("أقوى_ارتباط", "correlation_strongest",
     "correlationStrongest", 1, 1),
    ("قيمة_تدرج_لوني", "gradient_value", "gradientValue", 1, 1),
    ("عين_تدرج_لوني", "set_gradient", "setGradient", 2, 2),
    ("ألوان_تدرج_لوني", "gradient_colors", "gradientColors", 1, 1),
    ("قيمة_حجم_خط_قراءة", "reading_font_value",
     "readingFontValue", 1, 1),
    ("عين_حجم_خط_قراءة", "set_reading_font", "setReadingFont", 2, 2),
    ("كبر_خط_قراءة", "grow_reading_font", "growReadingFont", 1, 2),
    ("مقياس_خط_قراءة", "reading_font_scale",
     "readingFontScale", 1, 1),
    ("قيمة_تباعد_أسطر", "line_spacing_value",
     "lineSpacingValue", 1, 1),
    ("عين_تباعد_أسطر", "set_line_spacing", "setLineSpacing", 2, 2),
    ("وصف_تباعد_أسطر", "line_spacing_label",
     "lineSpacingLabel", 1, 1),
    ("قيمة_إحداثيات", "coordinates_value", "coordinatesValue", 1, 1),
    ("عين_إحداثيات", "set_coordinates", "setCoordinates", 3, 3),
    ("نص_إحداثيات", "coordinates_text", "coordinatesText", 1, 1),
    ("قيمة_اتجاه_بوصلة", "compass_value", "compassValue", 1, 1),
    ("عين_اتجاه_بوصلة", "set_compass", "setCompass", 2, 2),
    ("ادر_بوصلة", "rotate_compass", "rotateCompass", 2, 2),
    ("قيمة_سرعة_تشغيل", "playback_speed_value",
     "playbackSpeedValue", 1, 1),
    ("عين_سرعة_تشغيل", "set_playback_speed",
     "setPlaybackSpeed", 2, 2),
    ("نص_سرعة_تشغيل", "playback_speed_text",
     "playbackSpeedText", 1, 1),
    ("قيمة_رسم_حر", "freehand_value", "freehandValue", 1, 1),
    ("ضف_ضربة_رسم", "add_freehand_stroke", "addFreehandStroke", 2, 2),
    ("تراجع_رسم_حر", "undo_freehand", "undoFreehand", 1, 1),
    ("امسح_رسم_حر", "clear_freehand", "clearFreehand", 1, 1),
    ("قيمة_ملاحظة_منسقة", "rich_note_value", "richNoteValue", 1, 1),
    ("عين_نص_ملاحظة_منسقة", "set_rich_note_text",
     "setRichNoteText", 2, 2),
    ("بدل_تنسيق_ملاحظة", "toggle_rich_note_format",
     "toggleRichNoteFormat", 2, 2),
    ("قيمة_مقاعد", "seats_value", "seatsValue", 1, 1),
    ("بدل_مقعد", "toggle_seat", "toggleSeat", 2, 2),
    ("امسح_مقاعد_مختارة", "clear_seats", "clearSeats", 1, 1),
    ("مقاعد_متاحة", "seats_available", "seatsAvailable", 1, 1),
    ("قيمة_جدول_حصص", "schedule_value", "scheduleValue", 1, 1),
    ("ضف_حصة_جدول", "add_schedule_entry", "addScheduleEntry", 2, 2),
    ("احذف_حصة_جدول", "remove_schedule_entry",
     "removeScheduleEntry", 2, 2),
    ("حصص_يوم", "schedule_day", "scheduleDay", 2, 2),
    ("قيمة_طابور", "queue_value", "queueValue", 1, 1),
    ("ضف_لطابور", "add_to_queue", "addToQueue", 2, 2),
    ("احذف_من_طابور", "remove_from_queue", "removeFromQueue", 2, 2),
    ("التالي_في_طابور", "queue_next", "queueNext", 1, 1),
    ("نادي_التالي_طابور", "call_next_queue", "callNextQueue", 1, 1),
    ("عدد_منتظرين", "queue_waiting", "queueWaiting", 1, 1),
    ("قيمة_مزاد", "auction_value", "auctionValue", 1, 1),
    ("زايد_مزاد", "place_bid", "placeBid", 2, 2),
    ("عين_زيادة_مزاد", "set_auction_increment",
     "setAuctionIncrement", 2, 2),
    ("قيمة_أهداف_أسبوعية", "weekly_goals_value",
     "weeklyGoalsValue", 1, 1),
    ("زود_هدف_أسبوعي", "add_weekly_goal", "addWeeklyGoal", 2, 3),
    ("عين_تقدم_هدف", "set_weekly_goal", "setWeeklyGoal", 3, 3),
    ("نسبة_أهداف_أسبوعية", "weekly_goals_percent",
     "weeklyGoalsPercent", 1, 1),
    ("أهداف_مكتملة", "weekly_goals_done", "weeklyGoalsDone", 1, 1),
    ("قيمة_عادة", "habit_value", "habitValue", 1, 1),
    ("بدل_يوم_عادة", "toggle_habit_day", "toggleHabitDay", 2, 2),
    ("عين_أيام_عادة", "set_habit_days", "setHabitDays", 2, 2),
    ("سلسلة_حالية_عادة", "habit_current_streak",
     "habitCurrentStreak", 1, 1),
    ("قيمة_وجبات", "meals_value", "mealsValue", 1, 1),
    ("عين_وجبة", "set_meal", "setMeal", 4, 4),
    ("امسح_يوم_وجبات", "clear_meal_day", "clearMealDay", 2, 2),
    ("وجبات_مملوءة", "meals_filled", "mealsFilled", 1, 1),
    ("قيمة_مباراة", "match_value", "matchValue", 1, 1),
    ("سجل_هدف_مباراة", "score_match_goal", "scoreMatchGoal", 2, 2),
    ("قدم_دقيقة_مباراة", "advance_match_minute",
     "advanceMatchMinute", 1, 2),
    ("صفر_مباراة", "reset_match", "resetMatch", 1, 1),
    ("نتيجة_مباراة", "match_score_text", "matchScoreText", 1, 1),
    ("تدفقات_سانكي", "sankey_flows", "sankeyFlows", 1, 1),
    ("مساحات_شجرية", "treemap_areas", "treemapAreas", 1, 1),
    ("قطاعات_قطبية", "polar_sectors", "polarSectors", 1, 1),
    ("أقوى_ارتباط_من_مصفوفة", "strongest_correlation",
     "strongestCorrelation", 2, 2),
    ("اتجاه_بوصلة", "compass_direction", "compassDirection", 1, 1),
    ("تنسيق_إحداثيات", "format_coordinates",
     "formatCoordinates", 2, 2),
    ("هل_إحداثيات_صحيحة", "valid_coordinates",
     "validCoordinates", 2, 2),
    ("مدة_بسرعة_تشغيل", "duration_at_speed",
     "durationAtSpeed", 2, 2),
    ("سلسلة_عادة_من_قائمة", "habit_streaks", "habitStreaks", 1, 1),
    ("مكونات_تدفق_قراءة_تنظيم", "wave_p_components",
     "wavePComponents", 0, 0),
]
WAVE_P_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_P_ARITY[_ar] = (_lo, _hi, f"SahlWaveP.{_java}")
    WAVE_P_ARITY[_en] = (_lo, _hi, f"SahlWaveP.{_java}")

_CONTAINER_SPECS = [
    ("رسم_سانكي", "sankey_chart", "sankeyChart"),
    ("رسم_مساحات_شجرية", "treemap_chart", "treemapChart"),
    ("رسم_قطبي", "polar_chart", "polarChart"),
    ("رسم_مصفوفة_ارتباط", "correlation_matrix",
     "correlationMatrix"),
    ("منتقي_تدرج_لوني", "gradient_picker", "gradientPicker"),
    ("منتقي_حجم_خط_قراءة", "reading_font_picker",
     "readingFontPicker"),
    ("منتقي_تباعد_أسطر", "line_spacing_picker",
     "lineSpacingPicker"),
    ("حقل_إحداثيات", "coordinate_input", "coordinateInput"),
    ("منتقي_اتجاه_بوصلة", "compass_picker", "compassPicker"),
    ("منتقي_سرعة_تشغيل", "playback_speed_picker",
     "playbackSpeedPicker"),
    ("لوحة_رسم_حر", "freehand_canvas", "freehandCanvas"),
    ("محرر_ملاحظة_منسقة", "rich_note_editor", "richNoteEditor"),
    ("منتقي_مقاعد", "seat_picker", "seatPicker"),
    ("جدول_حصص_أسبوعي", "class_schedule", "classSchedule"),
    ("قائمة_انتظار_ذكية", "smart_queue", "smartQueue"),
    ("مزاد_هادي", "calm_auction", "calmAuction"),
    ("لوحة_أهداف_أسبوعية", "weekly_goals_board",
     "weeklyGoalsBoard"),
    ("متتبع_عادة_سلسلة", "habit_streak", "habitStreak"),
    ("مخطط_وجبات_أسبوعي", "meal_planner", "mealPlanner"),
    ("بطاقة_مباراة_مباشرة", "live_match_card", "liveMatchCard"),
]
WAVE_P_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_P_CONTAINER[_ar] = f"SahlWaveP.{_java}"
    WAVE_P_CONTAINER[_en] = f"SahlWaveP.{_java}"
WAVE_P_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_p(stmts, errors):
    """فحص دلالي للحرفيات: رسوم وتدرجات وجداول وطوابير وأهداف."""
    list_checks = {
        "رسم_سانكي": validate_sankey, "sankey_chart": validate_sankey,
        "رسم_مساحات_شجرية": validate_treemap,
        "treemap_chart": validate_treemap,
        "رسم_قطبي": validate_polar, "polar_chart": validate_polar,
        "منتقي_تدرج_لوني": validate_gradients,
        "gradient_picker": validate_gradients,
        "جدول_حصص_أسبوعي": validate_schedule,
        "class_schedule": validate_schedule,
        "قائمة_انتظار_ذكية": validate_queue,
        "smart_queue": validate_queue,
        "لوحة_أهداف_أسبوعية": validate_goals,
        "weekly_goals_board": validate_goals,
        "مخطط_وجبات_أسبوعي": validate_meals,
        "meal_planner": validate_meals,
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
                if name in ("رسم_مصفوفة_ارتباط",
                            "correlation_matrix") \
                        and len(args) > 1:
                    labels, matrix = _literal(args[0]), \
                        _literal(args[1])
                    if labels is not _MISSING \
                            and matrix is not _MISSING \
                            and labels is not None \
                            and matrix is not None:
                        try:
                            validate_correlation(
                                labels, matrix, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("متتبع_عادة_سلسلة", "habit_streak") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if lit is not _MISSING and lit is not None:
                        try:
                            validate_habit_days(lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("حقل_إحداثيات", "coordinate_input") \
                        and len(args) > 2:
                    lat, lng = _literal(args[1]), _literal(args[2])
                    if isinstance(lat, (int, float)) \
                            and isinstance(lng, (int, float)) \
                            and not valid_coordinates(lat, lng):
                        errors.append(SahlError(
                            "حقل_إحداثيات خارج نطاق خط العرض/الطول",
                            node[3]))
                if name in ("منتقي_مقاعد", "seat_picker") \
                        and len(args) > 3:
                    rows, cols, taken = (_literal(args[1]),
                                         _literal(args[2]),
                                         _literal(args[3]))
                    if isinstance(rows, (int, float)) \
                            and isinstance(cols, (int, float)) \
                            and taken is not _MISSING:
                        try:
                            validate_seats(rows, cols, taken,
                                           node[3])
                        except SahlError as exc:
                            errors.append(exc)


def make_wave_p_builtins(out=None, call_value=None):
    """مفسر: حالة حقيقية + معاينة نصية؛ رسم ولمس APK بس."""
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
        h = {"__uiP": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiP") in kinds:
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

    def copy_value(value):
        if isinstance(value, list):
            return [dict(x) if isinstance(x, dict) else x
                    for x in value]
        if isinstance(value, dict):
            return {k: (list(v) if isinstance(v, list) else v)
                    for k, v in value.items()}
        return value

    def set_value(h, key, value, line):
        if h.get(key) != value:
            h[key] = value
            fire(h, copy_value(value), line)
        return copy_value(h[key])

    def index_of(titles, value, line, label):
        if isinstance(value, str) \
                and not value.strip().lstrip("-").isdigit():
            if value not in titles:
                raise SahlError(f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(titles) - 1, int(_num(value))))

    def snap(value, options):
        return min(options, key=lambda o: abs(o - _num(value)))

    # ---------- رسوم ----------
    def chart(kind, label, validate):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 1, kind, line)
            value = validate(a[0], line)
            show(f"[{label}: {len(value)} عنصر]")
            return handle(kind, value=value, __cb=cb)
        return make

    def chart_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return copy_value(h["value"])
        return fn

    def chart_update(kind, name, validate):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            new = validate(a[1], line)
            if h["value"] != new:
                h["value"] = new
                fire(h, copy_value(new), line)
            return copy_value(h["value"])
        return fn

    def b_sankey_total(a, line):
        arity(a, 1, 1, "مجموع_تدفق_سانكي", line)
        h = as_handle(a[0], ("رسم_سانكي",),
                      "مجموع_تدفق_سانكي", line)
        return _norm(sum(i["قيمة"] for i in h["value"]))

    def b_sankey_strongest(a, line):
        arity(a, 1, 1, "أقوى_تدفق_سانكي", line)
        h = as_handle(a[0], ("رسم_سانكي",),
                      "أقوى_تدفق_سانكي", line)
        return dict(max(h["value"], key=lambda i: i["قيمة"]))

    def b_treemap_largest(a, line):
        arity(a, 1, 1, "أكبر_مساحة_شجرية", line)
        h = as_handle(a[0], ("رسم_مساحات_شجرية",),
                      "أكبر_مساحة_شجرية", line)
        return dict(max(h["value"], key=lambda i: i["قيمة"]))

    def b_polar_peak(a, line):
        arity(a, 1, 1, "أعلى_قطاع_قطبي", line)
        h = as_handle(a[0], ("رسم_قطبي",), "أعلى_قطاع_قطبي", line)
        return dict(max(h["value"], key=lambda i: i["قيمة"]))

    def correlation_out(h):
        value = h["value"]
        return {"تسميات": list(value["تسميات"]),
                "مصفوفة": [list(r) for r in value["مصفوفة"]],
                "أقوى_زوج": dict(value["أقوى_زوج"])}

    def b_correlation(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "رسم_مصفوفة_ارتباط", line)
        value = validate_correlation(a[0], a[1], line)
        show(f"[مصفوفة ارتباط: {len(value['تسميات'])} متغير]")
        return handle("رسم_مصفوفة_ارتباط", value=value, __cb=cb)

    def b_correlation_update(a, line):
        arity(a, 3, 3, "حدث_ارتباط", line)
        h = as_handle(a[0], ("رسم_مصفوفة_ارتباط",),
                      "حدث_ارتباط", line)
        new = validate_correlation(a[1], a[2], line)
        if h["value"] != new:
            h["value"] = new
            fire(h, correlation_out(h), line)
        return correlation_out(h)

    def b_correlation_pair(a, line):
        arity(a, 3, 3, "قيمة_ارتباط_زوج", line)
        h = as_handle(a[0], ("رسم_مصفوفة_ارتباط",),
                      "قيمة_ارتباط_زوج", line)
        labels = h["value"]["تسميات"]
        i = index_of(labels, a[1], line, "متغير ارتباط")
        j = index_of(labels, a[2], line, "متغير ارتباط")
        return h["value"]["مصفوفة"][i][j]

    # ---------- منتقيات قراءة وتصميم ----------
    def gradient_out(h):
        item = h["presets"][h["index"]]
        return {"عنوان": item["عنوان"],
                "ألوان": list(item["ألوان"])}

    def b_gradient(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_تدرج_لوني", line)
        presets = validate_gradients(a[0], line)
        titles = [p["عنوان"] for p in presets]
        index = index_of(titles, a[1], line, "تدرج") \
            if len(a) > 1 else 0
        show(f"[منتقي تدرج لوني: {len(presets)} تدرج]")
        return handle("منتقي_تدرج_لوني", presets=presets,
                      index=index, __cb=cb)

    def b_gradient_set(a, line):
        arity(a, 2, 2, "عين_تدرج_لوني", line)
        h = as_handle(a[0], ("منتقي_تدرج_لوني",),
                      "عين_تدرج_لوني", line)
        titles = [p["عنوان"] for p in h["presets"]]
        index = index_of(titles, a[1], line, "تدرج")
        if h["index"] != index:
            h["index"] = index
            fire(h, gradient_out(h), line)
        return gradient_out(h)

    def b_font(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_حجم_خط_قراءة", line)
        size = int(_clamp(a[1], 12, 28)) if len(a) > 1 else 16
        show(f"[منتقي حجم خط قراءة: {_text(a[0])}]")
        return handle("منتقي_حجم_خط_قراءة", title=_text(a[0]),
                      value=size, __cb=cb)

    def b_font_set(a, line):
        arity(a, 2, 2, "عين_حجم_خط_قراءة", line)
        h = as_handle(a[0], ("منتقي_حجم_خط_قراءة",),
                      "عين_حجم_خط_قراءة", line)
        return set_value(h, "value",
                         int(_clamp(a[1], 12, 28)), line)

    def b_font_grow(a, line):
        arity(a, 1, 2, "كبر_خط_قراءة", line)
        h = as_handle(a[0], ("منتقي_حجم_خط_قراءة",),
                      "كبر_خط_قراءة", line)
        delta = int(_num(a[1])) if len(a) > 1 else 1
        return set_value(h, "value",
                         int(_clamp(h["value"] + delta, 12, 28)),
                         line)

    def spacing_label(value):
        if value <= 1.05:
            return "مضغوط"
        if value <= 1.35:
            return "مريح"
        if value <= 1.6:
            return "واسع"
        return "واسع جداً"

    def b_spacing(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_تباعد_أسطر", line)
        value = snap(a[1], LINE_SPACINGS_P) if len(a) > 1 else 1.3
        show(f"[منتقي تباعد أسطر: {_text(a[0])}]")
        return handle("منتقي_تباعد_أسطر", title=_text(a[0]),
                      value=_norm(value), __cb=cb)

    def b_spacing_set(a, line):
        arity(a, 2, 2, "عين_تباعد_أسطر", line)
        h = as_handle(a[0], ("منتقي_تباعد_أسطر",),
                      "عين_تباعد_أسطر", line)
        return set_value(h, "value",
                         _norm(snap(a[1], LINE_SPACINGS_P)), line)

    def coordinates_out(h):
        return {"خط_عرض": h["lat"], "خط_طول": h["lng"],
                "نص": format_coordinates(h["lat"], h["lng"])}

    def parse_coordinates(lat_raw, lng_raw, line):
        lat, lng = _num(lat_raw), _num(lng_raw)
        if not valid_coordinates(lat, lng):
            raise SahlError(
                "حقل_إحداثيات خارج نطاق خط العرض/الطول", line)
        return _round(lat, 6), _round(lng, 6)

    def b_coordinates(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "حقل_إحداثيات", line)
        lat, lng = parse_coordinates(
            a[1] if len(a) > 1 else 30.0444,
            a[2] if len(a) > 2 else 31.2357, line)
        show(f"[حقل إحداثيات: {_text(a[0])}]")
        return handle("حقل_إحداثيات", title=_text(a[0]),
                      lat=lat, lng=lng, __cb=cb)

    def b_coordinates_set(a, line):
        arity(a, 3, 3, "عين_إحداثيات", line)
        h = as_handle(a[0], ("حقل_إحداثيات",), "عين_إحداثيات", line)
        lat, lng = parse_coordinates(a[1], a[2], line)
        if (h["lat"], h["lng"]) != (lat, lng):
            h["lat"], h["lng"] = lat, lng
            fire(h, coordinates_out(h), line)
        return coordinates_out(h)

    def compass_out(h):
        return {"درجات": h["value"],
                "اتجاه": compass_direction(h["value"])}

    def normalize_degrees(value):
        return _round1(_num(value) % 360)

    def b_compass(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_اتجاه_بوصلة", line)
        degrees = normalize_degrees(a[1]) if len(a) > 1 else 0
        show(f"[منتقي اتجاه بوصلة: {_text(a[0])}]")
        return handle("منتقي_اتجاه_بوصلة", title=_text(a[0]),
                      value=degrees, __cb=cb)

    def b_compass_set(a, line):
        arity(a, 2, 2, "عين_اتجاه_بوصلة", line)
        h = as_handle(a[0], ("منتقي_اتجاه_بوصلة",),
                      "عين_اتجاه_بوصلة", line)
        degrees = normalize_degrees(a[1])
        if h["value"] != degrees:
            h["value"] = degrees
            fire(h, compass_out(h), line)
        return compass_out(h)

    def b_compass_rotate(a, line):
        arity(a, 2, 2, "ادر_بوصلة", line)
        h = as_handle(a[0], ("منتقي_اتجاه_بوصلة",),
                      "ادر_بوصلة", line)
        return b_compass_set([h, h["value"] + _num(a[1])], line)

    def speed_text(value):
        return f"{_text(_norm(value))}×"

    def b_speed(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_سرعة_تشغيل", line)
        value = snap(a[1], SPEEDS_P) if len(a) > 1 else 1
        show(f"[منتقي سرعة تشغيل: {_text(a[0])}]")
        return handle("منتقي_سرعة_تشغيل", title=_text(a[0]),
                      value=_norm(value), __cb=cb)

    def b_speed_set(a, line):
        arity(a, 2, 2, "عين_سرعة_تشغيل", line)
        h = as_handle(a[0], ("منتقي_سرعة_تشغيل",),
                      "عين_سرعة_تشغيل", line)
        return set_value(h, "value",
                         _norm(snap(a[1], SPEEDS_P)), line)

    # ---------- رسم حر وملاحظة ومقاعد ----------
    def freehand_out(h):
        return {"عنوان": h["title"], "لون": h["color"],
                "ضربات": len(h["strokes"]),
                "نقاط": sum(len(s) for s in h["strokes"])}

    def b_freehand(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "لوحة_رسم_حر", line)
        color = normalize_hex_p(a[1]) if len(a) > 1 else "#256B57"
        if not color:
            raise SahlError(
                f"لوحة_رسم_حر لون مش صالح «{_text(a[1])}»", line)
        show(f"[لوحة رسم حر: {_text(a[0])}]")
        return handle("لوحة_رسم_حر", title=_text(a[0]),
                      color=color, strokes=[], __cb=cb)

    def b_freehand_add(a, line):
        arity(a, 2, 2, "ضف_ضربة_رسم", line)
        h = as_handle(a[0], ("لوحة_رسم_حر",), "ضف_ضربة_رسم", line)
        if len(h["strokes"]) >= 200:
            raise SahlError("لوحة_رسم_حر وصلت 200 ضربة", line)
        h["strokes"].append(validate_stroke(a[1], line))
        fire(h, freehand_out(h), line)
        return freehand_out(h)

    def b_freehand_undo(a, line):
        arity(a, 1, 1, "تراجع_رسم_حر", line)
        h = as_handle(a[0], ("لوحة_رسم_حر",), "تراجع_رسم_حر", line)
        if h["strokes"]:
            h["strokes"].pop()
            fire(h, freehand_out(h), line)
        return freehand_out(h)

    def b_freehand_clear(a, line):
        arity(a, 1, 1, "امسح_رسم_حر", line)
        h = as_handle(a[0], ("لوحة_رسم_حر",), "امسح_رسم_حر", line)
        if h["strokes"]:
            h["strokes"] = []
            fire(h, freehand_out(h), line)
        return freehand_out(h)

    def note_out(h):
        words = len(h["text"].split()) if h["text"].strip() else 0
        return {"عنوان": h["title"], "نص": h["text"],
                "عريض": h["bold"], "مائل": h["italic"],
                "تحته_خط": h["underline"], "كلمات": words,
                "أحرف": len(h["text"])}

    def b_note(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "محرر_ملاحظة_منسقة", line)
        show(f"[محرر ملاحظة منسقة: {_text(a[0])}]")
        return handle("محرر_ملاحظة_منسقة", title=_text(a[0]),
                      text=_text(a[1]) if len(a) > 1 else "",
                      bold=False, italic=False, underline=False,
                      __cb=cb)

    def b_note_text(a, line):
        arity(a, 2, 2, "عين_نص_ملاحظة_منسقة", line)
        h = as_handle(a[0], ("محرر_ملاحظة_منسقة",),
                      "عين_نص_ملاحظة_منسقة", line)
        text = _text(a[1])
        if h["text"] != text:
            h["text"] = text
            fire(h, note_out(h), line)
        return note_out(h)

    _FORMATS = {"عريض": "bold", "bold": "bold",
                "مائل": "italic", "italic": "italic",
                "تحته_خط": "underline", "underline": "underline"}

    def b_note_format(a, line):
        arity(a, 2, 2, "بدل_تنسيق_ملاحظة", line)
        h = as_handle(a[0], ("محرر_ملاحظة_منسقة",),
                      "بدل_تنسيق_ملاحظة", line)
        key = _FORMATS.get(_text(a[1]))
        if key is None:
            raise SahlError(
                "تنسيق ملاحظة لازم عريض أو مائل أو تحته_خط", line)
        h[key] = not h[key]
        fire(h, note_out(h), line)
        return note_out(h)

    def b_seats(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 5, "منتقي_مقاعد", line)
        rows, cols, taken = validate_seats(
            a[1] if len(a) > 1 else 5,
            a[2] if len(a) > 2 else 8,
            a[3] if len(a) > 3 else [], line)
        maximum = int(_clamp(a[4], 1, 20)) if len(a) > 4 else 4
        show(f"[منتقي مقاعد: {_text(a[0])}]")
        return handle("منتقي_مقاعد", title=_text(a[0]), rows=rows,
                      cols=cols, occupied=taken, selected=[],
                      maximum=maximum, __cb=cb)

    def b_seat_toggle(a, line):
        arity(a, 2, 2, "بدل_مقعد", line)
        h = as_handle(a[0], ("منتقي_مقاعد",), "بدل_مقعد", line)
        label = _text(a[1]).strip().upper()
        valid = {seat_label(r, c) for r in range(h["rows"])
                 for c in range(h["cols"])}
        if label not in valid:
            raise SahlError(f"مقعد مش موجود «{label}»", line)
        if label in h["occupied"]:
            raise SahlError(f"مقعد مشغول «{label}»", line)
        if label in h["selected"]:
            h["selected"].remove(label)
        else:
            if len(h["selected"]) >= h["maximum"]:
                raise SahlError(
                    f"منتقي_مقاعد أقصى اختيار {h['maximum']}",
                    line)
            h["selected"].append(label)
            h["selected"].sort()
        fire(h, list(h["selected"]), line)
        return list(h["selected"])

    def b_seats_clear(a, line):
        arity(a, 1, 1, "امسح_مقاعد_مختارة", line)
        h = as_handle(a[0], ("منتقي_مقاعد",),
                      "امسح_مقاعد_مختارة", line)
        if h["selected"]:
            h["selected"] = []
            fire(h, [], line)
        return []

    def b_seats_available(a, line):
        arity(a, 1, 1, "مقاعد_متاحة", line)
        h = as_handle(a[0], ("منتقي_مقاعد",), "مقاعد_متاحة", line)
        return h["rows"] * h["cols"] - len(h["occupied"]) \
            - len(h["selected"])

    # ---------- جدول وطابور ومزاد ----------
    def b_schedule(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "جدول_حصص_أسبوعي", line)
        value = validate_schedule(a[0], line)
        show(f"[جدول حصص أسبوعي: {len(value)} حصة]")
        return handle("جدول_حصص_أسبوعي", value=value, __cb=cb)

    def b_schedule_add(a, line):
        arity(a, 2, 2, "ضف_حصة_جدول", line)
        h = as_handle(a[0], ("جدول_حصص_أسبوعي",),
                      "ضف_حصة_جدول", line)
        entry = _schedule_entry(a[1], line)
        key = (entry["يوم"], entry["مادة"], entry["بداية"])
        if any((e["يوم"], e["مادة"], e["بداية"]) == key
               for e in h["value"]):
            raise SahlError("حصة جدول_حصص_أسبوعي مكررة", line)
        if len(h["value"]) >= 40:
            raise SahlError("جدول_حصص_أسبوعي وصل 40 حصة", line)
        h["value"] = _sort_schedule(h["value"] + [entry])
        fire(h, copy_value(h["value"]), line)
        return copy_value(h["value"])

    def b_schedule_remove(a, line):
        arity(a, 2, 2, "احذف_حصة_جدول", line)
        h = as_handle(a[0], ("جدول_حصص_أسبوعي",),
                      "احذف_حصة_جدول", line)
        subjects = [e["مادة"] for e in h["value"]]
        index = index_of(subjects, a[1], line, "حصة")
        h["value"].pop(index)
        fire(h, copy_value(h["value"]), line)
        return copy_value(h["value"])

    def b_schedule_day(a, line):
        arity(a, 2, 2, "حصص_يوم", line)
        h = as_handle(a[0], ("جدول_حصص_أسبوعي",), "حصص_يوم", line)
        day = _text(a[1])
        if day not in WEEKDAYS_P:
            raise SahlError(f"يوم حصص مش معروف «{day}»", line)
        return [dict(e) for e in h["value"] if e["يوم"] == day]

    def b_queue(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "قائمة_انتظار_ذكية", line)
        value = validate_queue(a[0], line)
        show(f"[قائمة انتظار ذكية: {len(value)} منتظر]")
        return handle("قائمة_انتظار_ذكية", value=value, __cb=cb)

    def queue_sort(h):
        h["value"] = sorted(h["value"],
                             key=lambda p: -p["أولوية"])

    def b_queue_add(a, line):
        arity(a, 2, 2, "ضف_لطابور", line)
        h = as_handle(a[0], ("قائمة_انتظار_ذكية",),
                      "ضف_لطابور", line)
        person = _queue_person(a[1], line)
        if any(p["اسم"] == person["اسم"] for p in h["value"]):
            raise SahlError("اسم قائمة_انتظار_ذكية مكرر", line)
        if len(h["value"]) >= 50:
            raise SahlError("قائمة_انتظار_ذكية وصلت 50", line)
        h["value"].append(person)
        queue_sort(h)
        fire(h, copy_value(h["value"]), line)
        return copy_value(h["value"])

    def b_queue_remove(a, line):
        arity(a, 2, 2, "احذف_من_طابور", line)
        h = as_handle(a[0], ("قائمة_انتظار_ذكية",),
                      "احذف_من_طابور", line)
        names = [p["اسم"] for p in h["value"]]
        h["value"].pop(index_of(names, a[1], line, "منتظر"))
        fire(h, copy_value(h["value"]), line)
        return copy_value(h["value"])

    def b_queue_next(a, line):
        arity(a, 1, 1, "التالي_في_طابور", line)
        h = as_handle(a[0], ("قائمة_انتظار_ذكية",),
                      "التالي_في_طابور", line)
        return h["value"][0]["اسم"] if h["value"] else ""

    def b_queue_call(a, line):
        arity(a, 1, 1, "نادي_التالي_طابور", line)
        h = as_handle(a[0], ("قائمة_انتظار_ذكية",),
                      "نادي_التالي_طابور", line)
        if not h["value"]:
            return ""
        name = h["value"].pop(0)["اسم"]
        fire(h, copy_value(h["value"]), line)
        return name

    def auction_out(h):
        return {"عنوان": h["title"], "أعلى_مزايدة": h["current"],
                "زيادة_دنيا": h["increment"],
                "مزايدات": h["bids"],
                "أقل_مزايدة_تالية":
                    _norm(h["current"] + h["increment"])}

    def b_auction(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "مزاد_هادي", line)
        current = _num(a[1]) if len(a) > 1 else 0
        increment = _num(a[2]) if len(a) > 2 else 10
        if current < 0 or increment <= 0:
            raise SahlError(
                "مزاد_هادي الحالي ماينفعش سالب والزيادة موجبة",
                line)
        show(f"[مزاد هادي: {_text(a[0])}]")
        return handle("مزاد_هادي", title=_text(a[0]),
                      current=_norm(current),
                      increment=_norm(increment), bids=0, __cb=cb)

    def b_auction_bid(a, line):
        arity(a, 2, 2, "زايد_مزاد", line)
        h = as_handle(a[0], ("مزاد_هادي",), "زايد_مزاد", line)
        amount = _num(a[1])
        minimum = h["current"] + h["increment"]
        if amount < minimum:
            raise SahlError(
                f"مزايدة أقل من الحد الأدنى {_text(_norm(minimum))}",
                line)
        h["current"] = _norm(amount)
        h["bids"] += 1
        fire(h, auction_out(h), line)
        return auction_out(h)

    def b_auction_increment(a, line):
        arity(a, 2, 2, "عين_زيادة_مزاد", line)
        h = as_handle(a[0], ("مزاد_هادي",), "عين_زيادة_مزاد", line)
        increment = _num(a[1])
        if increment <= 0:
            raise SahlError("زيادة مزاد_هادي لازم موجبة", line)
        if h["increment"] != _norm(increment):
            h["increment"] = _norm(increment)
            fire(h, auction_out(h), line)
        return auction_out(h)

    # ---------- أهداف وعادة ووجبات ومباراة ----------
    def goals_out(h):
        return copy_value(h["value"])

    def refresh_goal(goal):
        goal["نسبة"] = _round1(goal["حالي"] / goal["هدف"] * 100)

    def b_goals(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "لوحة_أهداف_أسبوعية", line)
        value = validate_goals(a[0], line)
        show(f"[لوحة أهداف أسبوعية: {len(value)} هدف]")
        return handle("لوحة_أهداف_أسبوعية", value=value, __cb=cb)

    def goal_at(h, value, line):
        titles = [g["عنوان"] for g in h["value"]]
        return h["value"][index_of(titles, value, line, "هدف")]

    def b_goal_add(a, line):
        arity(a, 2, 3, "زود_هدف_أسبوعي", line)
        h = as_handle(a[0], ("لوحة_أهداف_أسبوعية",),
                      "زود_هدف_أسبوعي", line)
        goal = goal_at(h, a[1], line)
        delta = _num(a[2]) if len(a) > 2 else 1
        new = _clamp(goal["حالي"] + delta, 0, goal["هدف"])
        if goal["حالي"] != new:
            goal["حالي"] = new
            refresh_goal(goal)
            fire(h, goals_out(h), line)
        return goals_out(h)

    def b_goal_set(a, line):
        arity(a, 3, 3, "عين_تقدم_هدف", line)
        h = as_handle(a[0], ("لوحة_أهداف_أسبوعية",),
                      "عين_تقدم_هدف", line)
        goal = goal_at(h, a[1], line)
        new = _clamp(a[2], 0, goal["هدف"])
        if goal["حالي"] != new:
            goal["حالي"] = new
            refresh_goal(goal)
            fire(h, goals_out(h), line)
        return goals_out(h)

    def b_goals_percent(a, line):
        arity(a, 1, 1, "نسبة_أهداف_أسبوعية", line)
        h = as_handle(a[0], ("لوحة_أهداف_أسبوعية",),
                      "نسبة_أهداف_أسبوعية", line)
        total = sum(g["هدف"] for g in h["value"])
        done = sum(g["حالي"] for g in h["value"])
        return _round1(done / total * 100) if total else 0

    def habit_out(h):
        stats = habit_streaks(h["days"])
        return {"عنوان": h["title"], "أيام": list(h["days"]),
                "سلسلة_حالية": stats["حالية"],
                "أطول_سلسلة": stats["أطول"],
                "نسبة": stats["نسبة"]}

    def b_habit(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "متتبع_عادة_سلسلة", line)
        days = validate_habit_days(
            a[1] if len(a) > 1 else [False] * 7, line)
        show(f"[متتبع عادة سلسلة: {_text(a[0])}]")
        return handle("متتبع_عادة_سلسلة", title=_text(a[0]),
                      days=days, __cb=cb)

    def b_habit_toggle(a, line):
        arity(a, 2, 2, "بدل_يوم_عادة", line)
        h = as_handle(a[0], ("متتبع_عادة_سلسلة",),
                      "بدل_يوم_عادة", line)
        index = int(_num(a[1]))
        if not 0 <= index < len(h["days"]):
            raise SahlError("موضع يوم عادة بره النطاق", line)
        h["days"][index] = not h["days"][index]
        fire(h, habit_out(h), line)
        return habit_out(h)

    def b_habit_set(a, line):
        arity(a, 2, 2, "عين_أيام_عادة", line)
        h = as_handle(a[0], ("متتبع_عادة_سلسلة",),
                      "عين_أيام_عادة", line)
        days = validate_habit_days(a[1], line)
        if h["days"] != days:
            h["days"] = days
            fire(h, habit_out(h), line)
        return habit_out(h)

    def b_meals(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "مخطط_وجبات_أسبوعي", line)
        value = validate_meals(a[0], line)
        show(f"[مخطط وجبات أسبوعي: {len(value)} يوم]")
        return handle("مخطط_وجبات_أسبوعي", value=value, __cb=cb)

    _MEALS = {"فطار": "فطار", "breakfast": "فطار",
              "غدا": "غدا", "lunch": "غدا",
              "عشا": "عشا", "dinner": "عشا"}

    def meal_day(h, day, line, create=False):
        if day not in WEEKDAYS_P:
            raise SahlError(f"يوم وجبات مش معروف «{day}»", line)
        for entry in h["value"]:
            if entry["يوم"] == day:
                return entry
        if not create:
            raise SahlError(f"يوم وجبات مش موجود «{day}»", line)
        entry = {"يوم": day, "فطار": "", "غدا": "", "عشا": ""}
        h["value"].append(entry)
        h["value"].sort(key=lambda e: WEEKDAYS_P.index(e["يوم"]))
        return entry

    def b_meal_set(a, line):
        arity(a, 4, 4, "عين_وجبة", line)
        h = as_handle(a[0], ("مخطط_وجبات_أسبوعي",),
                      "عين_وجبة", line)
        meal = _MEALS.get(_text(a[2]))
        if meal is None:
            raise SahlError(
                "وجبة لازم فطار أو غدا أو عشا", line)
        entry = meal_day(h, _text(a[1]), line, create=True)
        text = _text(a[3])
        if entry[meal] != text:
            entry[meal] = text
            fire(h, copy_value(h["value"]), line)
        return copy_value(h["value"])

    def b_meal_clear(a, line):
        arity(a, 2, 2, "امسح_يوم_وجبات", line)
        h = as_handle(a[0], ("مخطط_وجبات_أسبوعي",),
                      "امسح_يوم_وجبات", line)
        entry = meal_day(h, _text(a[1]), line)
        if any(entry[k] for k in ("فطار", "غدا", "عشا")):
            for key in ("فطار", "غدا", "عشا"):
                entry[key] = ""
            fire(h, copy_value(h["value"]), line)
        return copy_value(h["value"])

    def match_out(h):
        status = "لم تبدأ" if h["minute"] == 0 else \
            "انتهت" if h["minute"] >= 90 else "جارية"
        return {"مضيف": h["home"], "ضيف": h["away"],
                "أهداف_مضيف": h["home_goals"],
                "أهداف_ضيف": h["away_goals"],
                "دقيقة": h["minute"], "حالة": status,
                "أحداث": list(h["events"])}

    def b_match(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "بطاقة_مباراة_مباشرة", line)
        home, away = _text(a[0]), _text(a[1])
        if not home or not away or home == away:
            raise SahlError(
                "بطاقة_مباراة_مباشرة لازم فريقين مختلفين", line)
        minute = int(_clamp(a[2], 0, 120)) if len(a) > 2 else 0
        show(f"[بطاقة مباراة مباشرة: {home} × {away}]")
        return handle("بطاقة_مباراة_مباشرة", home=home, away=away,
                      home_goals=0, away_goals=0, minute=minute,
                      events=[], __cb=cb)

    def b_match_goal(a, line):
        arity(a, 2, 2, "سجل_هدف_مباراة", line)
        h = as_handle(a[0], ("بطاقة_مباراة_مباشرة",),
                      "سجل_هدف_مباراة", line)
        side = _text(a[1])
        if side in ("مضيف", "home", h["home"]):
            h["home_goals"] += 1
            scorer = h["home"]
        elif side in ("ضيف", "away", h["away"]):
            h["away_goals"] += 1
            scorer = h["away"]
        else:
            raise SahlError(
                "هدف مباراة لازم مضيف أو ضيف أو اسم فريق", line)
        h["events"].append(f"هدف {scorer} {h['minute']}'")
        fire(h, match_out(h), line)
        return match_out(h)

    def b_match_advance(a, line):
        arity(a, 1, 2, "قدم_دقيقة_مباراة", line)
        h = as_handle(a[0], ("بطاقة_مباراة_مباشرة",),
                      "قدم_دقيقة_مباراة", line)
        delta = int(_num(a[1])) if len(a) > 1 else 1
        minute = int(_clamp(h["minute"] + delta, 0, 120))
        if minute != h["minute"]:
            h["minute"] = minute
            fire(h, match_out(h), line)
        return match_out(h)

    def b_match_reset(a, line):
        arity(a, 1, 1, "صفر_مباراة", line)
        h = as_handle(a[0], ("بطاقة_مباراة_مباشرة",),
                      "صفر_مباراة", line)
        if h["home_goals"] or h["away_goals"] or h["minute"] \
                or h["events"]:
            h["home_goals"] = h["away_goals"] = h["minute"] = 0
            h["events"] = []
            fire(h, match_out(h), line)
        return match_out(h)

    def getter(kind, name, key="value"):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return copy_value(
                as_handle(a[0], (kind,), name, line)[key])
        return fn

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    builtins = {
        "رسم_سانكي": chart("رسم_سانكي", "رسم سانكي",
                           validate_sankey),
        "sankey_chart": chart("رسم_سانكي", "رسم سانكي",
                              validate_sankey),
        "رسم_مساحات_شجرية": chart(
            "رسم_مساحات_شجرية", "رسم مساحات شجرية",
            validate_treemap),
        "treemap_chart": chart("رسم_مساحات_شجرية",
                               "رسم مساحات شجرية",
                               validate_treemap),
        "رسم_قطبي": chart("رسم_قطبي", "رسم قطبي", validate_polar),
        "polar_chart": chart("رسم_قطبي", "رسم قطبي",
                             validate_polar),
        "رسم_مصفوفة_ارتباط": b_correlation,
        "correlation_matrix": b_correlation,
        "منتقي_تدرج_لوني": b_gradient,
        "gradient_picker": b_gradient,
        "منتقي_حجم_خط_قراءة": b_font,
        "reading_font_picker": b_font,
        "منتقي_تباعد_أسطر": b_spacing,
        "line_spacing_picker": b_spacing,
        "حقل_إحداثيات": b_coordinates,
        "coordinate_input": b_coordinates,
        "منتقي_اتجاه_بوصلة": b_compass,
        "compass_picker": b_compass,
        "منتقي_سرعة_تشغيل": b_speed,
        "playback_speed_picker": b_speed,
        "لوحة_رسم_حر": b_freehand, "freehand_canvas": b_freehand,
        "محرر_ملاحظة_منسقة": b_note, "rich_note_editor": b_note,
        "منتقي_مقاعد": b_seats, "seat_picker": b_seats,
        "جدول_حصص_أسبوعي": b_schedule,
        "class_schedule": b_schedule,
        "قائمة_انتظار_ذكية": b_queue, "smart_queue": b_queue,
        "مزاد_هادي": b_auction, "calm_auction": b_auction,
        "لوحة_أهداف_أسبوعية": b_goals,
        "weekly_goals_board": b_goals,
        "متتبع_عادة_سلسلة": b_habit, "habit_streak": b_habit,
        "مخطط_وجبات_أسبوعي": b_meals, "meal_planner": b_meals,
        "بطاقة_مباراة_مباشرة": b_match,
        "live_match_card": b_match,
        "قيمة_سانكي": chart_value("رسم_سانكي", "قيمة_سانكي"),
        "حدث_سانكي": chart_update("رسم_سانكي", "حدث_سانكي",
                                   validate_sankey),
        "مجموع_تدفق_سانكي": b_sankey_total,
        "أقوى_تدفق_سانكي": b_sankey_strongest,
        "قيمة_مساحات_شجرية": chart_value(
            "رسم_مساحات_شجرية", "قيمة_مساحات_شجرية"),
        "حدث_مساحات_شجرية": chart_update(
            "رسم_مساحات_شجرية", "حدث_مساحات_شجرية",
            validate_treemap),
        "أكبر_مساحة_شجرية": b_treemap_largest,
        "قيمة_قطبي": chart_value("رسم_قطبي", "قيمة_قطبي"),
        "حدث_قطبي": chart_update("رسم_قطبي", "حدث_قطبي",
                                  validate_polar),
        "أعلى_قطاع_قطبي": b_polar_peak,
        "قيمة_ارتباط": lambda a, line: correlation_out(
            as_handle(a[0], ("رسم_مصفوفة_ارتباط",),
                      "قيمة_ارتباط", line)),
        "حدث_ارتباط": b_correlation_update,
        "قيمة_ارتباط_زوج": b_correlation_pair,
        "أقوى_ارتباط": lambda a, line: dict(
            as_handle(a[0], ("رسم_مصفوفة_ارتباط",),
                      "أقوى_ارتباط", line)["value"]["أقوى_زوج"]),
        "قيمة_تدرج_لوني": lambda a, line: gradient_out(
            as_handle(a[0], ("منتقي_تدرج_لوني",),
                      "قيمة_تدرج_لوني", line)),
        "عين_تدرج_لوني": b_gradient_set,
        "ألوان_تدرج_لوني": lambda a, line: gradient_out(
            as_handle(a[0], ("منتقي_تدرج_لوني",),
                      "ألوان_تدرج_لوني", line))["ألوان"],
        "قيمة_حجم_خط_قراءة": getter(
            "منتقي_حجم_خط_قراءة", "قيمة_حجم_خط_قراءة"),
        "عين_حجم_خط_قراءة": b_font_set,
        "كبر_خط_قراءة": b_font_grow,
        "مقياس_خط_قراءة": lambda a, line: _round(
            getter("منتقي_حجم_خط_قراءة",
                   "مقياس_خط_قراءة")(a, line) / 16, 3),
        "قيمة_تباعد_أسطر": getter("منتقي_تباعد_أسطر",
                                   "قيمة_تباعد_أسطر"),
        "عين_تباعد_أسطر": b_spacing_set,
        "وصف_تباعد_أسطر": lambda a, line: spacing_label(
            getter("منتقي_تباعد_أسطر",
                   "وصف_تباعد_أسطر")(a, line)),
        "قيمة_إحداثيات": lambda a, line: coordinates_out(
            as_handle(a[0], ("حقل_إحداثيات",),
                      "قيمة_إحداثيات", line)),
        "عين_إحداثيات": b_coordinates_set,
        "نص_إحداثيات": lambda a, line: coordinates_out(
            as_handle(a[0], ("حقل_إحداثيات",),
                      "نص_إحداثيات", line))["نص"],
        "قيمة_اتجاه_بوصلة": lambda a, line: compass_out(
            as_handle(a[0], ("منتقي_اتجاه_بوصلة",),
                      "قيمة_اتجاه_بوصلة", line)),
        "عين_اتجاه_بوصلة": b_compass_set,
        "ادر_بوصلة": b_compass_rotate,
        "قيمة_سرعة_تشغيل": getter("منتقي_سرعة_تشغيل",
                                   "قيمة_سرعة_تشغيل"),
        "عين_سرعة_تشغيل": b_speed_set,
        "نص_سرعة_تشغيل": lambda a, line: speed_text(
            getter("منتقي_سرعة_تشغيل",
                   "نص_سرعة_تشغيل")(a, line)),
        "قيمة_رسم_حر": lambda a, line: freehand_out(
            as_handle(a[0], ("لوحة_رسم_حر",),
                      "قيمة_رسم_حر", line)),
        "ضف_ضربة_رسم": b_freehand_add,
        "تراجع_رسم_حر": b_freehand_undo,
        "امسح_رسم_حر": b_freehand_clear,
        "قيمة_ملاحظة_منسقة": lambda a, line: note_out(
            as_handle(a[0], ("محرر_ملاحظة_منسقة",),
                      "قيمة_ملاحظة_منسقة", line)),
        "عين_نص_ملاحظة_منسقة": b_note_text,
        "بدل_تنسيق_ملاحظة": b_note_format,
        "قيمة_مقاعد": lambda a, line: list(
            as_handle(a[0], ("منتقي_مقاعد",),
                      "قيمة_مقاعد", line)["selected"]),
        "بدل_مقعد": b_seat_toggle,
        "امسح_مقاعد_مختارة": b_seats_clear,
        "مقاعد_متاحة": b_seats_available,
        "قيمة_جدول_حصص": getter("جدول_حصص_أسبوعي",
                                 "قيمة_جدول_حصص"),
        "ضف_حصة_جدول": b_schedule_add,
        "احذف_حصة_جدول": b_schedule_remove,
        "حصص_يوم": b_schedule_day,
        "قيمة_طابور": getter("قائمة_انتظار_ذكية", "قيمة_طابور"),
        "ضف_لطابور": b_queue_add,
        "احذف_من_طابور": b_queue_remove,
        "التالي_في_طابور": b_queue_next,
        "نادي_التالي_طابور": b_queue_call,
        "عدد_منتظرين": lambda a, line: len(
            as_handle(a[0], ("قائمة_انتظار_ذكية",),
                      "عدد_منتظرين", line)["value"]),
        "قيمة_مزاد": lambda a, line: auction_out(
            as_handle(a[0], ("مزاد_هادي",), "قيمة_مزاد", line)),
        "زايد_مزاد": b_auction_bid,
        "عين_زيادة_مزاد": b_auction_increment,
        "قيمة_أهداف_أسبوعية": getter(
            "لوحة_أهداف_أسبوعية", "قيمة_أهداف_أسبوعية"),
        "زود_هدف_أسبوعي": b_goal_add,
        "عين_تقدم_هدف": b_goal_set,
        "نسبة_أهداف_أسبوعية": b_goals_percent,
        "أهداف_مكتملة": lambda a, line: sum(
            1 for g in as_handle(
                a[0], ("لوحة_أهداف_أسبوعية",),
                "أهداف_مكتملة", line)["value"]
            if g["حالي"] >= g["هدف"]),
        "قيمة_عادة": lambda a, line: habit_out(
            as_handle(a[0], ("متتبع_عادة_سلسلة",),
                      "قيمة_عادة", line)),
        "بدل_يوم_عادة": b_habit_toggle,
        "عين_أيام_عادة": b_habit_set,
        "سلسلة_حالية_عادة": lambda a, line: habit_out(
            as_handle(a[0], ("متتبع_عادة_سلسلة",),
                      "سلسلة_حالية_عادة", line))["سلسلة_حالية"],
        "قيمة_وجبات": getter("مخطط_وجبات_أسبوعي", "قيمة_وجبات"),
        "عين_وجبة": b_meal_set,
        "امسح_يوم_وجبات": b_meal_clear,
        "وجبات_مملوءة": lambda a, line: sum(
            1 for e in as_handle(
                a[0], ("مخطط_وجبات_أسبوعي",),
                "وجبات_مملوءة", line)["value"]
            for k in ("فطار", "غدا", "عشا") if e[k]),
        "قيمة_مباراة": lambda a, line: match_out(
            as_handle(a[0], ("بطاقة_مباراة_مباشرة",),
                      "قيمة_مباراة", line)),
        "سجل_هدف_مباراة": b_match_goal,
        "قدم_دقيقة_مباراة": b_match_advance,
        "صفر_مباراة": b_match_reset,
        "نتيجة_مباراة": lambda a, line: (
            lambda v: f"{v['مضيف']} {v['أهداف_مضيف']} - "
                      f"{v['أهداف_ضيف']} {v['ضيف']}")(
            match_out(as_handle(
                a[0], ("بطاقة_مباراة_مباشرة",),
                "نتيجة_مباراة", line))),
        "تدفقات_سانكي": pure(sankey_flows, 1, 1, "تدفقات_سانكي"),
        "مساحات_شجرية": pure(treemap_areas, 1, 1, "مساحات_شجرية"),
        "قطاعات_قطبية": pure(polar_sectors, 1, 1, "قطاعات_قطبية"),
        "أقوى_ارتباط_من_مصفوفة": pure(
            strongest_correlation, 2, 2, "أقوى_ارتباط_من_مصفوفة"),
        "اتجاه_بوصلة": pure(compass_direction, 1, 1, "اتجاه_بوصلة"),
        "تنسيق_إحداثيات": pure(format_coordinates, 2, 2,
                                "تنسيق_إحداثيات"),
        "هل_إحداثيات_صحيحة": pure(valid_coordinates, 2, 2,
                                   "هل_إحداثيات_صحيحة"),
        "مدة_بسرعة_تشغيل": pure(duration_at_speed, 2, 2,
                                 "مدة_بسرعة_تشغيل"),
        "سلسلة_عادة_من_قائمة": pure(habit_streaks, 1, 1,
                                     "سلسلة_عادة_من_قائمة"),
        "مكونات_تدفق_قراءة_تنظيم": pure(
            lambda: list(WAVE_P_COMPONENTS), 0, 0,
            "مكونات_تدفق_قراءة_تنظيم"),
    }
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins and en not in builtins:
            builtins[en] = builtins[ar]
    return builtins
