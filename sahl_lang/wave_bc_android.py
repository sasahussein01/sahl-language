"""موجة BC — أندرويد وتصميم: توزيع وقت يومي بحصة
وتراكمي (إجمالي لا يعدي 24 ساعة) ومقارنة هدف/إنجاز
أسبوعي بفرق ونسبة انحراف ومؤشر تركيز جلسات بمستوى
وتغير عن أول جلسة وقراءة كتب صباحاً ومساءً بالصفحات
(Canvas)، منتقيات ارتفاع بطاقة ملخص وسمك شريط تقدم
ومسافة أيقونة ونص وحجم صورة رمزية قائمة، حقلا رمز
معمل علوم شكلي وطول قامة يدوي، وبطاقات ولوحات زجاجية
(سباحة أطفال/معدات تخييم/كاراتيه/قاعة اجتماعات/قطار
سياحي/ملعب باديل/تصوير فوتوغرافي/حقيبة رياضة/صناديق
تخزين/أدوات حديقة/جدول ضرب/مجلات شهرية/عدة خياطة/
صيانة دراجات هوائية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveBC.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش دروس
سباحة ولا كاراتيه ولا تأجير معدات أو قاعة ولا رحلة
قطار ولا حجز باديل ولا دورة تصوير ولا صيانة دراجات
حقيقية، ومؤشر التركيز وصفحات القراءة أرقام معطاة مش
قياس انتباه ولا تتبع قراءة. المنتقيات قيم dp معلنة
تطبقها على مكوناتك، ورمز المعمل تنسيق شكلي AB1234 مش
حجز ولا تحقق من جهة، ووصف طول القامة من رقم مدخل
يدوياً بالسنتيمتر ومرجع معلن 180 سم للمقارنة بس، مش
قياس طبي. الزجاج تدرج شفاف بلمعة وحدود، والضبابية
الخلفية الحقيقية في زجاج_سائل (موجة 13) على API 31+.
لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي؛
الإثبات بناء APK واختبارات مفسر وتطابق Java على JVM فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_BC_ARITY", "WAVE_BC_CONTAINER", "check_wave_bc",
           "make_wave_bc_builtins", "daily_time_total",
           "daily_share", "daily_time_label", "weekly_goal_diff",
           "weekly_goal_percent", "weekly_goal_direction", "focus_gain",
           "focus_level", "focus_average",
           "reading_day_total", "reading_morning_share", "reading_day_state",
           "summary_height_dp", "progress_thickness_dp",
           "icon_text_gap_dp", "list_avatar_dp", "normalize_lab",
           "is_valid_lab", "lab_number", "height_label",
           "height_left", "swimming_left", "swimming_price",
           "sports_missing", "sports_percent", "camping_total",
           "camping_share", "box_left", "box_percent",
           "karate_left", "karate_price",
           "garden_missing", "garden_percent", "photography_left",
           "photography_price", "multiplication_left", "multiplication_percent",
           "meeting_hall_total", "meeting_hall_balance", "magazine_left",
           "magazine_percent", "train_total", "train_share",
           "sewing_missing", "sewing_percent", "padel_total", "padel_share", "bicycle_overdue", "bicycle_next",
           "validate_daily_time", "validate_weekly_goal",
           "validate_focus", "validate_reading",
           "validate_sports_bag", "validate_storage_box",
           "validate_garden", "validate_multiplication",
           "validate_magazine", "validate_sewing",
           "validate_bicycle_service", "ANDROID_BC_COMPONENTS",
           "SUMMARY_HEIGHTS", "PROGRESS_THICKNESSES",
           "ICON_TEXT_GAPS", "LIST_AVATAR_SIZES"]

SUMMARY_HEIGHTS = [("مدمجة", 96), ("متوازنة", 112),
                      ("مريحة", 128), ("واسعة", 144)]
PROGRESS_THICKNESSES = [("رفيع", 4), ("متوازن", 6),
                   ("سميك", 8), ("أسمك", 10)]
ICON_TEXT_GAPS = [("مدمجة", 6), ("متوازنة", 8),
                 ("مريحة", 12), ("واسعة", 16)]
LIST_AVATAR_SIZES = [("صغيرة", 36), ("متوازنة", 40),
                    ("كبيرة", 48), ("ضخمة", 56)]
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
def daily_time_total(items):
    rows = _named_rows(items, [("ساعات", "hours", 0)])
    return _round1(sum(max(0, _num(r["ساعات"])) for r in rows))


def daily_share(count, total):
    """حصة فئة عمرية من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def daily_time_label(count, total):
    share = daily_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def weekly_goal_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def weekly_goal_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def weekly_goal_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def focus_gain(first, current):
    """تحسن المؤشر عن أول قياس بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def focus_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def focus_average(items):
    rows = _named_rows(items, [("مؤشر", "index", 0)])
    if not rows:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in rows) / len(rows))


def reading_day_total(morning, evening):
    return _round1(max(0.0, _num(morning))
                   + max(0.0, _num(evening)))


def reading_morning_share(morning, evening):
    total = reading_day_total(morning, evening)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(morning)) / total * 100)


def reading_day_state(morning, evening):
    total = reading_day_total(morning, evening)
    if total >= 30:
        return "مرتفع"
    if total >= 15:
        return "متوسط مرتفع"
    if total >= 5:
        return "متوازن"
    return "منخفض"


def summary_height_dp(name):
    return _table(SUMMARY_HEIGHTS, name)


def progress_thickness_dp(name):
    return _table(PROGRESS_THICKNESSES, name)


def icon_text_gap_dp(name):
    return _table(ICON_TEXT_GAPS, name)


def list_avatar_dp(name):
    return _table(LIST_AVATAR_SIZES, name)


def normalize_lab(value):
    """رمز معمل شكلي AB1234؛ مش حجز ولا تحقق من جهة."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s_-]+", "", text)
    m = re.fullmatch(r"([A-Z]{2})(\d{4})", text)
    if not m:
        m2 = re.fullmatch(r"(\d{4})([A-Z]{2})", text)
        if not m2:
            return ""
        letter, number = m2.group(2), int(m2.group(1))
    else:
        letter, number = m.group(1), int(m.group(2))
    if number < 1000 or number > 9999:
        return ""
    return f"{letter}{number}"


def is_valid_lab(value):
    return normalize_lab(value) != ""


def lab_number(value):
    code = normalize_lab(value)
    return int(code[2:]) if code else -1


def height_label(centimeters):
    """وصف طول مدخل يدوياً بالسنتيمتر؛ مش قياس طبي."""
    v = _num(centimeters)
    if v < 50 or v > 250:
        return "غير محسوبة"
    if v <= 160:
        return "نطاق قصير"
    if v <= 180:
        return "نطاق متوسط"
    if v <= 200:
        return "نطاق طويل"
    return "نطاق طويل جداً"


def height_left(centimeters):
    """الباقي عن مرجع معلن 180 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(180 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def swimming_left(total, attended):
    return _session_left(total, attended)


def swimming_price(total_price, total):
    return _session_price(total_price, total)


def camping_total(hours, price_per_hour, kits):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def camping_share(hours, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(camping_total(hours, price_per_hour, kits)
                   / _num(kits))


def karate_left(total, attended):
    return _session_left(total, attended)


def karate_price(total_price, total):
    return _session_price(total_price, total)


def photography_left(total, used):
    return _session_left(total, used)


def photography_price(total_price, total):
    return _session_price(total_price, total)


def meeting_hall_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def meeting_hall_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, meeting_hall_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def train_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def train_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(train_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def padel_total(hours, price_per_hour, courts):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def padel_share(hours, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(padel_total(hours, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    rows = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in rows)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in rows)
    return total - done, _percent(done, total)


def sports_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def sports_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def box_left(items):
    return _left_percent(items, "صناديق", "مرتبة", "boxes", "sorted")[0]


def box_percent(items):
    return _left_percent(items, "صناديق", "مرتبة", "boxes", "sorted")[1]


def garden_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def garden_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def multiplication_left(items):
    return _left_percent(items, "صفوف", "حفظت",
                         "rows", "memorized")[0]


def multiplication_percent(items):
    return _left_percent(items, "صفوف", "حفظت",
                         "rows", "memorized")[1]


def magazine_left(items):
    return _left_percent(items, "مجلات", "مرتبة", "magazines", "sorted")[0]


def magazine_percent(items):
    return _left_percent(items, "مجلات", "مرتبة", "magazines", "sorted")[1]


def sewing_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def sewing_percent(items):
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


def validate_daily_time(value, line=None):
    rows = _named(value, 2, 12, "رسم_توزيع_وقت_يومي", line,
                  [("ساعات", "hours", 0)])
    total = daily_time_total(rows)
    if total <= 0:
        raise SahlError(
            "توزيع الوقت اليومي لازم إجمالي موجب", line)
    if total > 24:
        raise SahlError(
            "توزيع الوقت اليومي ماينفعش يعدي 24 ساعة", line)
    out, cumulative = [], 0
    for r in rows:
        count = _num(r["ساعات"])
        if count < 0:
            raise SahlError(
                "ساعات النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "ساعات": _norm(count),
                    "إجمالي": total,
                    "نسبة": daily_share(count, total),
                    "تراكمي": daily_share(cumulative, total),
                    "وصف": daily_time_label(count, total)})
    return out


def validate_weekly_goal(value, line=None):
    rows = _named(value, 1, 10, "رسم_مقارنة_هدف_إنجاز_أسبوعي", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in rows:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم الهدف والإنجاز ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر الهدف والإنجاز لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": weekly_goal_diff(goal, done),
                    "نسبة_انحراف": weekly_goal_percent(
                        goal, done),
                    "اتجاه": weekly_goal_direction(
                        goal, done)})
    return out


def validate_focus(value, line=None):
    rows = _named(value, 2, 12, "رسم_مؤشر_تركيز_جلسات", line,
                  [("مؤشر", "index", 0)])
    first = _num(rows[0]["مؤشر"])
    out = []
    for r in rows:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر التركيز لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": focus_gain(first, index),
                    "مستوى": focus_level(index)})
    return out


def validate_reading(value, line=None):
    rows = _named(value, 1, 10, "رسم_قراءة_كتب_صباح_مساء", line,
                  [("صباح", "morning", 0),
                   ("مساء", "evening", 0)])
    out = []
    for r in rows:
        morning, evening = _num(r["صباح"]), _num(r["مساء"])
        if morning < 0 or evening < 0:
            raise SahlError(
                "صفحات الصباح والمساء ماينفعش يكون سالباً",
                line)
        out.append({"اسم": r["اسم"], "صباح": _norm(morning),
                    "مساء": _norm(evening),
                    "مجموع": reading_day_total(morning, evening),
                    "حصة_صباح": reading_morning_share(
                        morning, evening),
                    "حالة": reading_day_state(morning, evening)})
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


def validate_sports_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_رياضة", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض الرياضة لازم موجب والجاهز بين صفر والعدد")


def validate_storage_box(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_صناديق_تخزين", "صناديق", "مرتبة",
        "boxes", "sorted", 6,
        "صناديق التخزين لازم موجبة والمرتبة بين صفر وعددها")


def validate_garden(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_أدوات_حديقة", "عدد", "متوفر",
        "count", "available", 10,
        "عدد أدوات الحديقة لازم موجب والمتوفر بين صفر والعدد")


def validate_multiplication(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_جدول_ضرب", "صفوف", "حفظت",
        "rows", "memorized", 24,
        "صفوف جدول الضرب لازم موجبة والمحفوظة بين صفر وعددها")


def validate_magazine(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_مجلات_شهرية", "مجلات", "مرتبة",
        "magazines", "sorted", 20,
        "المجلات الشهرية لازم موجبة والمرتبة بين صفر وعددها")


def validate_sewing(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_خياطة", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض الخياطة لازم موجب والجاهز بين صفر والعدد")


def validate_bicycle_service(value, line=None):
    rows = _named(value, 1, 24, "لوحة_صيانة_دراجات_هوائية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام صيانة الدراجات لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_توزيع_وقت", "daily_time_value", "dailyTimeValue", 1, 1),
    ("حدث_توزيع_وقت", "update_daily_time", "updateDailyTime", 2, 2),
    ("أكبر_نشاط_يومي", "daily_time_biggest", "dailyTimeBiggest", 1, 1),
    ("قيمة_هدف_إنجاز", "weekly_goal_value", "weeklyGoalValue", 1, 1),
    ("حدث_هدف_إنجاز", "update_weekly_goal", "updateWeeklyGoal", 2, 2),
    ("أكبر_فرق_هدف", "weekly_goal_best", "weeklyGoalBest", 1, 1),
    ("قيمة_مؤشر_تركيز", "focus_index_value", "focusIndexValue", 1, 1),
    ("حدث_مؤشر_تركيز", "update_focus_index", "updateFocusIndex", 2, 2),
    ("أعلى_مؤشر_تركيز", "focus_index_top", "focusIndexTop", 1, 1),
    ("قيمة_قراءة_كتب", "reading_pages_value", "readingPagesValue", 1, 1),
    ("حدث_قراءة_كتب", "update_reading_pages", "updateReadingPages", 2, 2),
    ("أعلى_قراءة_يوم", "reading_peak_day", "readingPeakDay", 1, 1),
    ("قيمة_ارتفاع_ملخص", "summary_height_value", "summaryHeightValue", 1, 1),
    ("عين_ارتفاع_ملخص", "set_summary_height", "setSummaryHeight", 2, 2),
    ("ارتفاع_ملخص_منتقي", "summary_height_of", "summaryHeightOf", 1, 1),
    ("قيمة_سمك_تقدم", "progress_thickness_value", "progressThicknessValue", 1, 1),
    ("عين_سمك_تقدم", "set_progress_thickness", "setProgressThickness", 2, 2),
    ("سمك_تقدم_منتقي", "progress_thickness_of", "progressThicknessOf", 1, 1),
    ("قيمة_مسافة_أيقونة", "icon_text_gap_value", "iconTextGapValue", 1, 1),
    ("عين_مسافة_أيقونة", "set_icon_text_gap", "setIconTextGap", 2, 2),
    ("مسافة_أيقونة_منتقي", "icon_text_gap_of", "iconTextGapOf", 1, 1),
    ("قيمة_صورة_رمزية", "list_avatar_value", "listAvatarValue", 1, 1),
    ("عين_صورة_رمزية", "set_list_avatar", "setListAvatar", 2, 2),
    ("حجم_صورة_رمزية_منتقي", "list_avatar_of", "listAvatarOf", 1, 1),
    ("قيمة_رمز_معمل", "lab_code_value", "labCodeValue", 1, 1),
    ("عين_رمز_معمل", "set_lab_code", "setLabCode", 2, 2),
    ("هل_رمز_معمل_صحيح", "lab_code_valid", "labCodeValid", 1, 1),
    ("قيمة_طول_قامة", "height_value", "heightValue", 1, 1),
    ("عين_طول_قامة", "set_height", "setHeight", 2, 2),
    ("وصف_طول_قامة_حقل", "height_label_of", "heightLabelOf", 1, 1),
    ("قيمة_دروس_سباحة", "swimming_lessons_value", "swimmingValue", 1, 1),
    ("احضر_درس_سباحة", "attend_swimming", "attendSwimming", 1, 1),
    ("باقي_دروس_سباحة_بطاقة", "swimming_lessons_left_of", "swimmingLeftOf", 1, 1),
    ("قيمة_حقيبة_رياضة", "sports_bag_value", "sportsBagValue", 1, 1),
    ("جهز_غرض_رياضة", "prepare_sports_item", "prepareSportsItem", 2, 3),
    ("ناقص_حقيبة_رياضة_لوحة", "sports_bag_missing_of", "sportsBagMissingOf", 1, 1),
    ("قيمة_معدات_تخييم", "camping_gear_value", "campingGearValue", 1, 1),
    ("بدل_جاهزية_معدات", "toggle_camping_gear_ready", "toggleCampingReady", 1, 1),
    ("إجمالي_معدات_بطاقة", "camping_gear_total_of", "campingGearTotalOf", 1, 1),
    ("قيمة_صناديق_تخزين", "storage_box_value", "storageBoxValue", 1, 1),
    ("رتب_صندوق_تخزين", "sort_storage_box", "sortStorageBox", 2, 3),
    ("باقي_صناديق_لوحة", "storage_box_left_of", "storageBoxLeftOf", 1, 1),
    ("قيمة_حصص_كاراتيه", "karate_value", "karateValue", 1, 1),
    ("احضر_حصة_كاراتيه", "attend_karate_class", "attendKarateClass", 1, 1),
    ("باقي_حصص_كاراتيه_بطاقة", "karate_left_of", "karateLeftOf", 1, 1),
    ("قيمة_أدوات_حديقة", "garden_value", "gardenValue", 1, 1),
    ("وفر_أداة_حديقة", "stock_garden_item", "stockGardenItem", 2, 3),
    ("ناقص_أدوات_حديقة_لوحة", "garden_missing_of", "gardenMissingOf", 1, 1),
    ("قيمة_دورة_تصوير", "photography_value", "photographyValue", 1, 1),
    ("احضر_جلسة_تصوير", "attend_photography_session", "attendPhotographySession", 1, 1),
    ("باقي_جلسات_تصوير_بطاقة", "photography_left_of", "photographyLeftOf", 1, 1),
    ("قيمة_حفظ_جدول_ضرب", "multiplication_value", "multiplicationValue", 1, 1),
    ("تقدم_صف_ضرب", "advance_multiplication_row", "advanceMultiplicationRow", 2, 3),
    ("باقي_صفوف_ضرب_لوحة", "multiplication_left_of", "multiplicationLeftOf", 1, 1),
    ("قيمة_قاعة_اجتماعات", "meeting_hall_value", "meetingHallValue", 1, 1),
    ("بدل_تأكيد_قاعة_اجتماعات", "toggle_meeting_hall_confirm", "toggleMeetingHallConfirm", 1, 1),
    ("باقي_قاعة_اجتماعات_بطاقة", "meeting_hall_balance_of", "meetingHallBalanceOf", 1, 1),
    ("قيمة_مجلات_شهرية", "monthly_magazine_value", "magazineValue", 1, 1),
    ("رتب_مجلة_شهرية", "sort_magazine", "sortMagazine", 2, 3),
    ("باقي_مجلات_لوحة", "monthly_magazine_left_of", "magazineLeftOf", 1, 1),
    ("قيمة_رحلة_قطار", "tourist_train_value", "touristTrainValue", 1, 1),
    ("بدل_جاهزية_قطار", "toggle_train_ready", "toggleTrainReady", 1, 1),
    ("إجمالي_رحلة_قطار_بطاقة", "tourist_train_total_of", "touristTrainTotalOf", 1, 1),
    ("قيمة_عدة_خياطة", "sewing_value", "sewingValue", 1, 1),
    ("جهز_غرض_خياطة", "prepare_sewing_item", "prepareSewingItem", 2, 3),
    ("ناقص_عدة_خياطة_لوحة", "sewing_missing_of", "sewingMissingOf", 1, 1),
    ("قيمة_ملعب_باديل", "padel_value", "padelValue", 1, 1),
    ("بدل_تأكيد_باديل", "toggle_padel_confirm", "togglePadelConfirm", 1, 1),
    ("إجمالي_باديل_بطاقة", "padel_total_of", "padelTotalOf", 1, 1),
    ("قيمة_لوحة_دراجات", "bicycle_service_value", "bicycleServiceValue", 1, 1),
    ("بدل_تم_صيانة_دراجة", "toggle_bicycle_service_done", "toggleBicycleServiceDone", 2, 2),
    ("متأخرات_صيانة_دراجات_لوحة", "bicycle_service_overdue_of", "bicycleOverdueOf", 1, 1),
    ("إجمالي_ساعات_يوم", "daily_time_total", "dailyTimeTotal", 1, 1),
    ("حصة_نشاط_يومي", "daily_share", "dailyShare", 2, 2),
    ("وصف_نشاط_يومي", "daily_time_label", "dailyTimeLabel", 2, 2),
    ("فرق_هدف_إنجاز", "weekly_goal_diff", "weeklyGoalDiff", 2, 2),
    ("نسبة_انحراف_هدف", "weekly_goal_percent", "weeklyGoalPercent", 2, 2),
    ("اتجاه_انحراف_هدف", "weekly_goal_direction", "weeklyGoalDirection", 2, 2),
    ("تغير_مؤشر_تركيز", "focus_gain", "focusGain", 2, 2),
    ("مستوى_تركيز_جلسة", "focus_level", "focusLevel", 1, 1),
    ("متوسط_مؤشر_تركيز", "focus_average", "focusAverage", 1, 1),
    ("مجموع_صفحات_يوم", "reading_day_total", "readingDayTotal", 2, 2),
    ("حصة_صباح_قراءة", "reading_morning_share", "readingMorningShare", 2, 2),
    ("حالة_قراءة_يوم", "reading_day_state", "readingDayState", 2, 2),
    ("ارتفاع_ملخص_قيمة", "summary_height_dp", "summaryHeightDp", 1, 1),
    ("سمك_تقدم_قيمة", "progress_thickness_dp", "progressThicknessDp", 1, 1),
    ("مسافة_أيقونة_قيمة", "icon_text_gap_dp", "iconTextGapDp", 1, 1),
    ("حجم_صورة_رمزية_قيمة", "list_avatar_dp", "listAvatarDp", 1, 1),
    ("نظف_رمز_معمل", "normalize_lab_code", "normalizeLabCode", 1, 1),
    ("هل_رمز_معمل_شكلي", "is_valid_lab_code", "isValidLabCode", 1, 1),
    ("رقم_رمز_معمل", "lab_code_number", "labCodeNumber", 1, 1),
    ("وصف_طول_قامة_يدوي", "height_label", "heightLabel", 1, 1),
    ("باقي_عن_مرجع_طول", "height_left", "heightLeft", 1, 1),
    ("دروس_سباحة_باقية", "swimming_sessions_left", "swimmingSessionsLeft", 2, 2),
    ("سعر_درس_سباحة", "swimming_session_price", "swimmingSessionPrice", 2, 2),
    ("أغراض_رياضة_ناقصة", "sports_items_missing", "sportsItemsMissing", 1, 1),
    ("نسبة_تجهيز_حقيبة_رياضة", "sports_bag_percent", "sportsBagPercent", 1, 1),
    ("إجمالي_استئجار_معدات", "camping_gear_total", "campingGearTotal", 3, 3),
    ("نصيب_طقم_تخييم", "camping_gear_share", "campingGearShare", 3, 3),
    ("صناديق_تخزين_باقية", "storage_boxes_left", "storageBoxesLeft", 1, 1),
    ("نسبة_ترتيب_صناديق", "storage_box_percent", "storageBoxPercent", 1, 1),
    ("حصص_كاراتيه_باقية", "karate_left", "karateLeft", 2, 2),
    ("سعر_حصة_كاراتيه", "karate_price", "karatePrice", 2, 2),
    ("أدوات_حديقة_ناقصة", "garden_items_missing", "gardenItemsMissing", 1, 1),
    ("نسبة_توفر_حديقة", "garden_stock_percent", "gardenStockPercent", 1, 1),
    ("جلسات_تصوير_باقية", "photography_sessions_left", "photographySessionsLeft", 2, 2),
    ("سعر_جلسة_تصوير", "photography_session_price", "photographySessionPrice", 2, 2),
    ("صفوف_ضرب_باقية", "multiplication_rows_left", "multiplicationRowsLeft", 1, 1),
    ("نسبة_حفظ_جدول_ضرب", "multiplication_percent", "multiplicationPercent", 1, 1),
    ("إجمالي_قاعة_اجتماعات", "meeting_hall_total", "meetingHallTotal", 2, 2),
    ("باقي_حساب_اجتماعات", "meeting_hall_balance", "meetingHallBalance", 3, 3),
    ("مجلات_شهرية_باقية", "magazine_left_count", "magazineLeftCount", 1, 1),
    ("نسبة_ترتيب_مجلات", "magazine_sorting_percent", "magazineSortingPercent", 1, 1),
    ("إجمالي_رحلة_قطار_وجبات", "tourist_train_total", "touristTrainTotal", 4, 4),
    ("نصيب_راكب_قطار", "train_passenger_share", "trainPassengerShare", 4, 4),
    ("أغراض_خياطة_ناقصة", "sewing_items_missing", "sewingItemsMissing", 1, 1),
    ("نسبة_تجهيز_خياطة", "sewing_kit_percent", "sewingKitPercent", 1, 1),
    ("إجمالي_حجز_باديل", "padel_total", "padelTotal", 3, 3),
    ("نصيب_ملعب_باديل", "padel_share", "padelShare", 3, 3),
    ("صيانات_دراجات_متأخرة", "bicycle_services_overdue", "bicycleServicesOverdue", 1, 1),
    ("أقرب_صيانة_دراجة", "bicycle_next_service", "bicycleNextService", 1, 1),
    ("مكونات_أندرويد_بي_سي", "android_bc_components", "androidBcComponents", 0, 0),
]
WAVE_BC_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_BC_ARITY[_ar] = (_lo, _hi, f"SahlWaveBC.{_java}")
    WAVE_BC_ARITY[_en] = (_lo, _hi, f"SahlWaveBC.{_java}")

_CONTAINER_SPECS = [
    ("رسم_توزيع_وقت_يومي", "daily_time_chart", "dailyTimeChart"),
    ("رسم_مقارنة_هدف_إنجاز_أسبوعي", "weekly_goal_chart", "weeklyGoalChart"),
    ("رسم_مؤشر_تركيز_جلسات", "focus_index_chart", "focusIndexChart"),
    ("رسم_قراءة_كتب_صباح_مساء", "reading_pages_chart", "readingPagesChart"),
    ("منتقي_ارتفاع_بطاقة_ملخص", "summary_height_picker", "summaryHeightPicker"),
    ("منتقي_سمك_شريط_تقدم", "progress_thickness_picker", "progressThicknessPicker"),
    ("منتقي_مسافة_أيقونة_نص", "icon_text_gap_picker", "iconTextGapPicker"),
    ("منتقي_حجم_صورة_رمزية_قائمة", "list_avatar_picker", "listAvatarPicker"),
    ("حقل_رمز_معمل_علوم", "lab_code_input", "labCodeInput"),
    ("حقل_طول_قامة_يدوي", "manual_height_input", "manualHeightInput"),
    ("بطاقة_دروس_سباحة_أطفال", "swimming_lessons_card", "swimmingLessonsCard"),
    ("لوحة_تجهيز_حقيبة_رياضة", "sports_bag_board", "sportsBagBoard"),
    ("بطاقة_استئجار_معدات_تخييم", "camping_gear_card", "campingGearCard"),
    ("لوحة_تنظيم_صناديق_تخزين", "storage_box_board", "storageBoxBoard"),
    ("بطاقة_حصص_كاراتيه_هادية", "karate_classes_card", "karateClassesCard"),
    ("لوحة_جرد_أدوات_حديقة", "garden_tools_board", "gardenToolsBoard"),
    ("بطاقة_دورة_تصوير_فوتوغرافي", "photography_course_card", "photographyCourseCard"),
    ("لوحة_متابعة_حفظ_جدول_ضرب", "multiplication_board", "multiplicationBoard"),
    ("بطاقة_تأجير_قاعة_اجتماعات", "meeting_hall_card", "meetingHallCard"),
    ("لوحة_ترتيب_مجلات_شهرية", "magazine_board", "magazineBoard"),
    ("بطاقة_رحلة_قطار_سياحي", "tourist_train_card", "touristTrainCard"),
    ("لوحة_تجهيز_عدة_خياطة", "sewing_kit_board", "sewingKitBoard"),
    ("بطاقة_حجز_ملعب_باديل", "padel_court_card", "padelCourtCard"),
    ("لوحة_صيانة_دراجات_هوائية", "bicycle_service_board", "bicycleServiceBoard"),
]
WAVE_BC_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_BC_CONTAINER[_ar] = f"SahlWaveBC.{_java}"
    WAVE_BC_CONTAINER[_en] = f"SahlWaveBC.{_java}"
ANDROID_BC_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_bc(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات BC."""
    list_checks = {
        "رسم_توزيع_وقت_يومي": validate_daily_time,
        "daily_time_chart": validate_daily_time,
        "رسم_مقارنة_هدف_إنجاز_أسبوعي": validate_weekly_goal,
        "weekly_goal_chart": validate_weekly_goal,
        "رسم_مؤشر_تركيز_جلسات": validate_focus,
        "focus_index_chart": validate_focus,
        "رسم_قراءة_كتب_صباح_مساء": validate_reading,
        "reading_pages_chart": validate_reading,
        "لوحة_تجهيز_حقيبة_رياضة": validate_sports_bag,
        "sports_bag_board": validate_sports_bag,
        "لوحة_تنظيم_صناديق_تخزين": validate_storage_box,
        "storage_box_board": validate_storage_box,
        "لوحة_جرد_أدوات_حديقة": validate_garden,
        "garden_tools_board": validate_garden,
        "لوحة_متابعة_حفظ_جدول_ضرب": validate_multiplication,
        "multiplication_board": validate_multiplication,
        "لوحة_ترتيب_مجلات_شهرية": validate_magazine,
        "magazine_board": validate_magazine,
        "لوحة_تجهيز_عدة_خياطة": validate_sewing,
        "sewing_kit_board": validate_sewing,
        "لوحة_صيانة_دراجات_هوائية": validate_bicycle_service,
        "bicycle_service_board": validate_bicycle_service,
    }
    option_checks = {
        "منتقي_ارتفاع_بطاقة_ملخص": lambda v: summary_height_dp(v) >= 0,
        "summary_height_picker":
            lambda v: summary_height_dp(v) >= 0,
        "منتقي_سمك_شريط_تقدم": lambda v: progress_thickness_dp(v) >= 0,
        "progress_thickness_picker": lambda v: progress_thickness_dp(v) >= 0,
        "منتقي_مسافة_أيقونة_نص": lambda v: icon_text_gap_dp(v) >= 0,
        "icon_text_gap_picker": lambda v: icon_text_gap_dp(v) >= 0,
        "منتقي_حجم_صورة_رمزية_قائمة": lambda v: list_avatar_dp(v) >= 0,
        "list_avatar_picker": lambda v: list_avatar_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_دروس_سباحة_أطفال", "swimming_lessons_card"), 1,
         lambda v: v > 0, "دروس السباحة لازم تكون موجبة"),
        (("بطاقة_استئجار_معدات_تخييم", "camping_gear_card"), 1,
         lambda v: 1 <= v <= 24, "ساعات استئجار المعدات لازم 1..24"),
        (("بطاقة_حصص_كاراتيه_هادية", "karate_classes_card"), 1,
         lambda v: v > 0, "حصص الكاراتيه لازم تكون موجبة"),
        (("بطاقة_دورة_تصوير_فوتوغرافي", "photography_course_card"), 1,
         lambda v: v > 0, "جلسات التصوير لازم تكون موجبة"),
        (("بطاقة_تأجير_قاعة_اجتماعات", "meeting_hall_card"), 1,
         lambda v: 1 <= v <= 40, "مقاعد قاعة الاجتماعات لازم 1..40"),
        (("بطاقة_رحلة_قطار_سياحي", "tourist_train_card"), 1,
         lambda v: 1 <= v <= 60, "ركاب رحلة القطار لازم 1..60"),
        (("بطاقة_حجز_ملعب_باديل", "padel_court_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات حجز الباديل لازم 1..12"),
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
                if name in ("حقل_رمز_معمل_علوم",
                            "lab_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_lab(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_معمل_علوم رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_قامة_يدوي",
                            "manual_height_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 50 <= weight <= 250:
                        errors.append(SahlError(
                            "طول القامة اليدوي لازم 50..250",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_bc_builtins(out=None, call_value=None):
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
        h = {"__uiBC": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiBC") in kinds:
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

    (b_files, b_files_value, b_files_update,
     b_files_top) = chart("رسم_توزيع_وقت_يومي",
                        validate_daily_time, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_مقارنة_هدف_إنجاز_أسبوعي",
                          validate_weekly_goal, "فرق")
    (b_air, b_focus_index_value, b_air_update,
     b_focus_index_top) = chart("رسم_مؤشر_تركيز_جلسات",
                         validate_focus, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_قراءة_كتب_صباح_مساء",
                           validate_reading, "مجموع")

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
     b_grid_set) = option_picker("منتقي_ارتفاع_بطاقة_ملخص",
                                   SUMMARY_HEIGHTS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_سمك_شريط_تقدم",
                                 PROGRESS_THICKNESSES)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_مسافة_أيقونة_نص", ICON_TEXT_GAPS)
    (b_reading, b_reading_value,
     b_reading_set) = option_picker("منتقي_حجم_صورة_رمزية_قائمة",
                                LIST_AVATAR_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_workshop(a, line):
        arity(a, 1, 3, "حقل_رمز_معمل_علوم", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_lab(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز المعمل لازم بصيغة AB1234", line)
        show(f"[حقل_رمز_معمل_علوم: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_معمل_علوم", title=title,
                      value=value, __cb=cb)

    def b_workshop_set(a, line):
        arity(a, 2, 2, "عين_رمز_معمل", line)
        h = as_handle(a[0], ("حقل_رمز_معمل_علوم",),
                      "عين_رمز_معمل", line)
        raw = _text(a[1])
        value = normalize_lab(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز المعمل لازم بصيغة AB1234", line)
        return set_value(h, "value", value, line)

    def _parse_height(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول القامة لازم رقماً بين 50 و250", line)
        v = _num(value)
        if v < 50 or v > 250:
            raise SahlError(
                "طول القامة اليدوي لازم 50..250", line)
        return _norm(v)

    def _height_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": height_label(v),
                "باقي": height_left(v), "مدخلة": True}

    def b_parcel(a, line):
        arity(a, 1, 3, "حقل_طول_قامة_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_height(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_قامة_يدوي: {title} = "
             f"{_height_dict(v)['وصف']}]")
        return handle("حقل_طول_قامة_يدوي", title=title,
                      value=v, __cb=cb)

    def b_parcel_value(a, line):
        arity(a, 1, 1, "قيمة_طول_قامة", line)
        h = as_handle(a[0], ("حقل_طول_قامة_يدوي",),
                      "قيمة_طول_قامة", line)
        return _height_dict(h["value"])

    def b_parcel_set(a, line):
        arity(a, 2, 2, "عين_طول_قامة", line)
        h = as_handle(a[0], ("حقل_طول_قامة_يدوي",),
                      "عين_طول_قامة", line)
        v = _parse_height(a[1], line)
        if h["value"] != v:
            h["value"] = v
            fire(h, _height_dict(v), line)
        return _height_dict(v)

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

    (b_tripbag, b_tripbag_value, b_tripbag_metric) = board(
        "لوحة_تجهيز_حقيبة_رياضة", validate_sports_bag, sports_missing)
    (b_shelf, b_shelf_value, b_shelf_metric) = board(
        "لوحة_تنظيم_صناديق_تخزين", validate_storage_box, box_left)
    (b_carpentry, b_garden_value, b_carpentry_metric) = board(
        "لوحة_جرد_أدوات_حديقة", validate_garden, garden_missing)
    (b_poem, b_poem_value, b_poem_metric) = board(
        "لوحة_متابعة_حفظ_جدول_ضرب", validate_multiplication, multiplication_left)
    (b_homelib, b_magazine_value, b_homelib_metric) = board(
        "لوحة_ترتيب_مجلات_شهرية", validate_magazine, magazine_left)
    (b_picnic, b_sewing_value, b_picnic_metric) = board(
        "لوحة_تجهيز_عدة_خياطة", validate_sewing, sewing_missing)
    (b_aircon, b_aircon_value, b_aircon_metric) = board(
        "لوحة_صيانة_دراجات_هوائية", validate_bicycle_service,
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
        if kind == "بطاقة_دروس_سباحة_أطفال":
            need(_num(s["دروس"]) > 0,
                 "دروس السباحة لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["دروس"]),
                 "دروس السباحة المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دروس السباحة ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_معدات_تخييم":
            need(1 <= _num(s["ساعات"]) <= 24,
                 "ساعات استئجار المعدات لازم 1..24")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["أطقم"]) > 0,
                 "سعر ساعة المعدات وعدد الأطقم لازم موجبين")
        elif kind == "بطاقة_حصص_كاراتيه_هادية":
            need(_num(s["حصص"]) > 0,
                 "حصص الكاراتيه لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص الكاراتيه المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص الكاراتيه ماينفعش سالباً")
        elif kind == "بطاقة_دورة_تصوير_فوتوغرافي":
            need(_num(s["حصص"]) > 0,
                 "جلسات التصوير لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "جلسات التصوير المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دورة التصوير ماينفعش سالباً")
        elif kind == "بطاقة_تأجير_قاعة_اجتماعات":
            need(1 <= _num(s["مقاعد"]) <= 40,
                 "مقاعد قاعة الاجتماعات لازم 1..40")
            need(_num(s["سعر_مقعد"]) >= 0,
                 "سعر مقعد قاعة الاجتماعات ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= meeting_hall_total(s["مقاعد"], s["سعر_مقعد"]),
                 "عربون قاعة الاجتماعات لازم بين صفر والإجمالي")
        elif kind == "بطاقة_رحلة_قطار_سياحي":
            need(1 <= _num(s["ركاب"]) <= 60,
                 "ركاب رحلة القطار لازم 1..60")
            need(_num(s["سعر_راكب"]) >= 0
                 and _num(s["وجبات"]) >= 0
                 and _num(s["سعر_وجبة"]) >= 0,
                 "أسعار رحلة القطار ووجباتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_ملعب_باديل":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات حجز الباديل لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["ملاعب"]) > 0,
                 "سعر ساعة الباديل وعدد الملاعب لازم موجبين")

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

    (b_calligraphy, b_swimming_value, b_calligraphy_act,
     b_calligraphy_metric) = card(
        "بطاقة_دروس_سباحة_أطفال",
        ["دروس", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "دروس": int(_num(s["دروس"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": swimming_left(s["دروس"], s["حضر"]),
                   "سعر_درس": swimming_price(s["سعر"],
                                              s["دروس"]),
                   "نسبة": _percent(s["حضر"], s["دروس"])},
        lambda s: swimming_left(s["دروس"], s["حضر"]),
        increment_field("حضر", "دروس"), False)
    (b_boat, b_boat_value, b_boat_act,
     b_boat_metric) = card(
        "بطاقة_استئجار_معدات_تخييم",
        ["ساعات", "سعر_ساعة", "أطقم", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "أطقم": int(_num(s["أطقم"])),
                   "إجمالي": camping_total(
                       s["ساعات"], s["سعر_ساعة"], s["أطقم"]),
                   "نصيب_طقم": camping_share(
                       s["ساعات"], s["سعر_ساعة"], s["أطقم"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: camping_total(s["ساعات"], s["سعر_ساعة"],
                             s["أطقم"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_حصص_كاراتيه_هادية",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": karate_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الحصة": karate_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: karate_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_pilates, b_photography_value, b_pilates_act,
     b_pilates_metric) = card(
        "بطاقة_دورة_تصوير_فوتوغرافي",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": photography_left(s["حصص"], s["حضر"]),
                   "سعر_جلسة_تصوير": photography_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: photography_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_تأجير_قاعة_اجتماعات",
        ["مقاعد", "سعر_مقعد", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مقاعد": int(_num(s["مقاعد"])),
                   "إجمالي": meeting_hall_total(
                       s["مقاعد"], s["سعر_مقعد"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": meeting_hall_balance(
                       s["مقاعد"], s["سعر_مقعد"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       meeting_hall_total(s["مقاعد"],
                                        s["سعر_مقعد"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: meeting_hall_balance(s["مقاعد"],
                                     s["سعر_مقعد"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_sailboat, b_sailboat_value, b_sailboat_act,
     b_sailboat_metric) = card(
        "بطاقة_رحلة_قطار_سياحي",
        ["ركاب", "سعر_راكب", "وجبات", "سعر_وجبة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ركاب": int(_num(s["ركاب"])),
                   "وجبات": int(_num(s["وجبات"])),
                   "إجمالي": train_total(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "نصيب_راكب": train_share(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: train_total(s["ركاب"], s["سعر_راكب"],
                              s["وجبات"], s["سعر_وجبة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_padel_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_ملعب_باديل",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": padel_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_ملعب": padel_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: padel_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_توزيع_وقت_يومي"),
        (b_goal, "رسم_مقارنة_هدف_إنجاز_أسبوعي"),
        (b_air, "رسم_مؤشر_تركيز_جلسات"),
        (b_power, "رسم_قراءة_كتب_صباح_مساء"),
        (b_grid, "منتقي_ارتفاع_بطاقة_ملخص"),
        (b_badge, "منتقي_سمك_شريط_تقدم"),
        (b_header, "منتقي_مسافة_أيقونة_نص"),
        (b_reading, "منتقي_حجم_صورة_رمزية_قائمة"),
        (b_workshop, "حقل_رمز_معمل_علوم"),
        (b_parcel, "حقل_طول_قامة_يدوي"),
        (b_calligraphy, "بطاقة_دروس_سباحة_أطفال"),
        (b_tripbag, "لوحة_تجهيز_حقيبة_رياضة"),
        (b_boat, "بطاقة_استئجار_معدات_تخييم"),
        (b_shelf, "لوحة_تنظيم_صناديق_تخزين"),
        (b_pool, "بطاقة_حصص_كاراتيه_هادية"),
        (b_carpentry, "لوحة_جرد_أدوات_حديقة"),
        (b_pilates, "بطاقة_دورة_تصوير_فوتوغرافي"),
        (b_poem, "لوحة_متابعة_حفظ_جدول_ضرب"),
        (b_hallcard, "بطاقة_تأجير_قاعة_اجتماعات"),
        (b_homelib, "لوحة_ترتيب_مجلات_شهرية"),
        (b_sailboat, "بطاقة_رحلة_قطار_سياحي"),
        (b_picnic, "لوحة_تجهيز_عدة_خياطة"),
        (b_studio, "بطاقة_حجز_ملعب_باديل"),
        (b_aircon, "لوحة_صيانة_دراجات_هوائية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_توزيع_وقت": b_files_value,
        "حدث_توزيع_وقت": b_files_update,
        "أكبر_نشاط_يومي": b_files_top,
        "قيمة_هدف_إنجاز": b_goal_value,
        "حدث_هدف_إنجاز": b_goal_update,
        "أكبر_فرق_هدف": b_goal_top,
        "قيمة_مؤشر_تركيز": b_focus_index_value,
        "حدث_مؤشر_تركيز": b_air_update,
        "أعلى_مؤشر_تركيز": b_focus_index_top,
        "قيمة_قراءة_كتب": b_power_value,
        "حدث_قراءة_كتب": b_power_update,
        "أعلى_قراءة_يوم": b_power_top,
        "قيمة_ارتفاع_ملخص": b_grid_value,
        "عين_ارتفاع_ملخص": b_grid_set,
        "ارتفاع_ملخص_منتقي": derived(b_grid_value,
                                     summary_height_dp),
        "قيمة_سمك_تقدم": b_badge_value,
        "عين_سمك_تقدم": b_badge_set,
        "سمك_تقدم_منتقي": derived(b_badge_value, progress_thickness_dp),
        "قيمة_مسافة_أيقونة": b_header_value,
        "عين_مسافة_أيقونة": b_header_set,
        "مسافة_أيقونة_منتقي": derived(b_header_value, icon_text_gap_dp),
        "قيمة_صورة_رمزية": b_reading_value,
        "عين_صورة_رمزية": b_reading_set,
        "حجم_صورة_رمزية_منتقي": derived(b_reading_value, list_avatar_dp),
        "قيمة_رمز_معمل": lambda a, line: as_handle(
            a[0], ("حقل_رمز_معمل_علوم",), "قيمة_رمز_معمل",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_معمل",
                                        line) else None,
        "عين_رمز_معمل": b_workshop_set,
        "هل_رمز_معمل_صحيح": lambda a, line: is_valid_lab(
            as_handle(a[0], ("حقل_رمز_معمل_علوم",),
                      "هل_رمز_معمل_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_معمل_صحيح", line) else None,
        "قيمة_طول_قامة": b_parcel_value,
        "عين_طول_قامة": b_parcel_set,
        "وصف_طول_قامة_حقل": lambda a, line:
            b_parcel_value(a, line)["وصف"],
        "قيمة_دروس_سباحة": b_swimming_value,
        "احضر_درس_سباحة": b_calligraphy_act,
        "باقي_دروس_سباحة_بطاقة": b_calligraphy_metric,
        "قيمة_حقيبة_رياضة": b_tripbag_value,
        "جهز_غرض_رياضة": add_amount(
            "لوحة_تجهيز_حقيبة_رياضة", validate_sports_bag,
            "جاهز", "عدد", "جهز_غرض_رياضة"),
        "ناقص_حقيبة_رياضة_لوحة": b_tripbag_metric,
        "قيمة_معدات_تخييم": b_boat_value,
        "بدل_جاهزية_معدات": b_boat_act,
        "إجمالي_معدات_بطاقة": b_boat_metric,
        "قيمة_صناديق_تخزين": b_shelf_value,
        "رتب_صندوق_تخزين": add_amount(
            "لوحة_تنظيم_صناديق_تخزين", validate_storage_box,
            "مرتبة", "صناديق", "رتب_صندوق_تخزين"),
        "باقي_صناديق_لوحة": b_shelf_metric,
        "قيمة_حصص_كاراتيه": b_pool_value,
        "احضر_حصة_كاراتيه": b_pool_act,
        "باقي_حصص_كاراتيه_بطاقة": b_pool_metric,
        "قيمة_أدوات_حديقة": b_garden_value,
        "وفر_أداة_حديقة": add_amount(
            "لوحة_جرد_أدوات_حديقة", validate_garden,
            "متوفر", "عدد", "وفر_أداة_حديقة"),
        "ناقص_أدوات_حديقة_لوحة": b_carpentry_metric,
        "قيمة_دورة_تصوير": b_photography_value,
        "احضر_جلسة_تصوير": b_pilates_act,
        "باقي_جلسات_تصوير_بطاقة": b_pilates_metric,
        "قيمة_حفظ_جدول_ضرب": b_poem_value,
        "تقدم_صف_ضرب": add_amount(
            "لوحة_متابعة_حفظ_جدول_ضرب", validate_multiplication,
            "حفظت", "صفوف", "تقدم_صف_ضرب"),
        "باقي_صفوف_ضرب_لوحة": b_poem_metric,
        "قيمة_قاعة_اجتماعات": b_hallcard_value,
        "بدل_تأكيد_قاعة_اجتماعات": b_hallcard_act,
        "باقي_قاعة_اجتماعات_بطاقة": b_hallcard_metric,
        "قيمة_مجلات_شهرية": b_magazine_value,
        "رتب_مجلة_شهرية": add_amount(
            "لوحة_ترتيب_مجلات_شهرية", validate_magazine,
            "مرتبة", "مجلات", "رتب_مجلة_شهرية"),
        "باقي_مجلات_لوحة": b_homelib_metric,
        "قيمة_رحلة_قطار": b_sailboat_value,
        "بدل_جاهزية_قطار": b_sailboat_act,
        "إجمالي_رحلة_قطار_بطاقة": b_sailboat_metric,
        "قيمة_عدة_خياطة": b_sewing_value,
        "جهز_غرض_خياطة": add_amount(
            "لوحة_تجهيز_عدة_خياطة", validate_sewing,
            "جاهز", "عدد", "جهز_غرض_خياطة"),
        "ناقص_عدة_خياطة_لوحة": b_picnic_metric,
        "قيمة_ملعب_باديل": b_padel_value,
        "بدل_تأكيد_باديل": b_studio_act,
        "إجمالي_باديل_بطاقة": b_studio_metric,
        "قيمة_لوحة_دراجات": b_aircon_value,
        "بدل_تم_صيانة_دراجة": toggle_done(
            "لوحة_صيانة_دراجات_هوائية", validate_bicycle_service, True),
        "متأخرات_صيانة_دراجات_لوحة": b_aircon_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ساعات_يوم", daily_time_total, 1),
        ("حصة_نشاط_يومي", daily_share, 2),
        ("وصف_نشاط_يومي", daily_time_label, 2),
        ("فرق_هدف_إنجاز", weekly_goal_diff, 2),
        ("نسبة_انحراف_هدف", weekly_goal_percent, 2),
        ("اتجاه_انحراف_هدف", weekly_goal_direction, 2),
        ("تغير_مؤشر_تركيز", focus_gain, 2),
        ("مستوى_تركيز_جلسة", focus_level, 1),
        ("متوسط_مؤشر_تركيز", focus_average, 1),
        ("مجموع_صفحات_يوم", reading_day_total, 2),
        ("حصة_صباح_قراءة", reading_morning_share, 2),
        ("حالة_قراءة_يوم", reading_day_state, 2),
        ("ارتفاع_ملخص_قيمة", summary_height_dp, 1),
        ("سمك_تقدم_قيمة", progress_thickness_dp, 1),
        ("مسافة_أيقونة_قيمة", icon_text_gap_dp, 1),
        ("حجم_صورة_رمزية_قيمة", list_avatar_dp, 1),
        ("نظف_رمز_معمل", normalize_lab, 1),
        ("هل_رمز_معمل_شكلي", is_valid_lab, 1),
        ("رقم_رمز_معمل", lab_number, 1),
        ("وصف_طول_قامة_يدوي", height_label, 1),
        ("باقي_عن_مرجع_طول", height_left, 1),
        ("دروس_سباحة_باقية", swimming_left, 2),
        ("سعر_درس_سباحة", swimming_price, 2),
        ("أغراض_رياضة_ناقصة", sports_missing, 1),
        ("نسبة_تجهيز_حقيبة_رياضة", sports_percent, 1),
        ("إجمالي_استئجار_معدات", camping_total, 3),
        ("نصيب_طقم_تخييم", camping_share, 3),
        ("صناديق_تخزين_باقية", box_left, 1),
        ("نسبة_ترتيب_صناديق", box_percent, 1),
        ("حصص_كاراتيه_باقية", karate_left, 2),
        ("سعر_حصة_كاراتيه", karate_price, 2),
        ("أدوات_حديقة_ناقصة", garden_missing, 1),
        ("نسبة_توفر_حديقة", garden_percent, 1),
        ("جلسات_تصوير_باقية", photography_left, 2),
        ("سعر_جلسة_تصوير", photography_price, 2),
        ("صفوف_ضرب_باقية", multiplication_left, 1),
        ("نسبة_حفظ_جدول_ضرب", multiplication_percent, 1),
        ("إجمالي_قاعة_اجتماعات", meeting_hall_total, 2),
        ("باقي_حساب_اجتماعات", meeting_hall_balance, 3),
        ("مجلات_شهرية_باقية", magazine_left, 1),
        ("نسبة_ترتيب_مجلات", magazine_percent, 1),
        ("إجمالي_رحلة_قطار_وجبات", train_total, 4),
        ("نصيب_راكب_قطار", train_share, 4),
        ("أغراض_خياطة_ناقصة", sewing_missing, 1),
        ("نسبة_تجهيز_خياطة", sewing_percent, 1),
        ("إجمالي_حجز_باديل", padel_total, 3),
        ("نصيب_ملعب_باديل", padel_share, 3),
        ("صيانات_دراجات_متأخرة", bicycle_overdue, 1),
        ("أقرب_صيانة_دراجة", bicycle_next, 1),
        ("مكونات_أندرويد_بي_سي",
         lambda: list(ANDROID_BC_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
