"""موجة BK — أندرويد وتصميم: مصروفات مواصلات شهرية بحصة
وتراكمي وهدف صفحات قراءة أسبوعية بفرق ونسبة انحراف
ومؤشر تركيز صباحي بمستوى وتغير عن أول صباح وخطوات
نهار ومساء (Canvas)، منتقيات ارتفاع شريط تنقل سفلي
وسمك حد بطاقة هادية ومسافة أقسام رأسية وحجم عنوان
صفحة رئيسي، حقلا رمز مكتبة حي شكلي وطول رف كتب
يدوي، وبطاقات ولوحات زجاجية (يوغا/دراجة كورنيش/عود/
قاعة اجتماعات/مركب نيلي/ريشة طائرة/زجاج ملون/حقيبة
رحلة برية/أدراج مكتب دراسة/ألوان رسم/نطق إنجليزي/
بطاقات بريدية/عدة رسم خارجي/بطاريات كشافات).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveBK.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
يوغا ولا دروس عود ولا تأجير دراجة أو قاعة ولا رحلة
مركب ولا حجز ريشة ولا ورش زجاج ملون ولا فحص بطاريات
حقيقي، ومؤشر التركيز وخطوات النهار والمساء أرقام معطاة
مش قياس تركيز فعلي ولا تتبع لياقة. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز المكتبة تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول رف الكتب
من رقم مدخل يدوياً بالسنتيمتر ومرجع معلن 120 سم
للمقارنة بس. الزجاج تدرج شفاف بلمعة وحدود، والضبابية
الخلفية الحقيقية في زجاج_سائل (موجة 13) على API 31+.
لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي؛
الإثبات بناء APK واختبارات مفسر وتطابق Java على JVM فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_BK_ARITY", "WAVE_BK_CONTAINER", "check_wave_bk",
           "make_wave_bk_builtins", "transport_spending_total",
           "transport_share", "transport_spending_label", "reading_pages_diff",
           "reading_pages_percent", "reading_pages_direction", "morning_focus_gain",
           "morning_focus_level", "morning_focus_average",
           "steps_day_total", "steps_day_share", "steps_day_state",
           "bottom_nav_height_dp", "card_border_thickness_dp",
           "section_vertical_gap_dp", "page_title_size_dp", "normalize_library",
           "is_valid_library", "library_number", "bookshelf_length_label",
           "bookshelf_length_left", "yoga_left", "yoga_price",
           "desert_trip_missing", "desert_trip_percent", "bike_total",
           "bike_share", "drawers_left", "drawers_percent",
           "oud_left", "oud_price",
           "painting_colors_missing", "painting_colors_percent", "stained_glass_left",
           "stained_glass_price", "pronunciation_left", "pronunciation_percent",
           "meeting_room_total", "meeting_room_balance", "postcard_left",
           "postcard_percent", "nile_boat_total", "nile_boat_share",
           "sketch_kit_missing", "sketch_kit_percent", "badminton_total", "badminton_share", "battery_overdue", "battery_next",
           "validate_transport_spending", "validate_reading_pages",
           "validate_focus", "validate_steps",
           "validate_desert_trip_bag", "validate_study_desk_drawers",
           "validate_painting_colors", "validate_pronunciation",
           "validate_postcards", "validate_sketch_kit",
           "validate_flashlight_battery", "ANDROID_BK_COMPONENTS",
           "BOTTOM_NAV_HEIGHTS", "CARD_BORDER_THICKNESSES",
           "SECTION_VERTICAL_GAPS", "PAGE_TITLE_SIZES"]

BOTTOM_NAV_HEIGHTS = [("مدمجة", 56), ("متوازنة", 64),
                      ("مريحة", 72), ("واسعة", 80)]
CARD_BORDER_THICKNESSES = [("رفيع", 1), ("متوازن", 2),
                   ("سميك", 3), ("أسمك", 4)]
SECTION_VERTICAL_GAPS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("واسعة", 28)]
PAGE_TITLE_SIZES = [("صغير", 18), ("متوازن", 22),
                    ("كبير", 26), ("ضخم", 30)]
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
    words = []
    if isinstance(items, (list, tuple)):
        for item in items:
            if isinstance(item, dict):
                words.append({ar: item.get(ar, item.get(en, default))
                             for ar, en, default in fields})
            elif isinstance(item, (list, tuple)):
                row = {}
                for i, (ar, _en, default) in enumerate(fields):
                    row[ar] = item[i + 1] if i + 1 < len(item) else default
                words.append(row)
    return words


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def transport_spending_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def transport_share(count, total):
    """حصة بند مواصلات من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def transport_spending_label(count, total):
    share = transport_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def reading_pages_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def reading_pages_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def reading_pages_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def morning_focus_gain(first, current):
    """تحسن مؤشر التركيز عن أول صباح بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def morning_focus_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def morning_focus_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def steps_day_total(daytime, evening):
    return _round1(max(0.0, _num(daytime))
                   + max(0.0, _num(evening)))


def steps_day_share(daytime, evening):
    total = steps_day_total(daytime, evening)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(daytime)) / total * 100)


def steps_day_state(daytime, evening):
    total = steps_day_total(daytime, evening)
    if total >= 10000:
        return "مرتفع"
    if total >= 6000:
        return "متوسط مرتفع"
    if total >= 3000:
        return "متوازن"
    return "منخفض"


def bottom_nav_height_dp(name):
    return _table(BOTTOM_NAV_HEIGHTS, name)


def card_border_thickness_dp(name):
    return _table(CARD_BORDER_THICKNESSES, name)


def section_vertical_gap_dp(name):
    return _table(SECTION_VERTICAL_GAPS, name)


def page_title_size_dp(name):
    return _table(PAGE_TITLE_SIZES, name)


def normalize_library(value):
    """رمز مكتبة حي شكلي ABC123؛ مش عضوية ولا تحقق من جهة."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s_-]+", "", text)
    m = re.fullmatch(r"([A-Z]{3})(\d{3})", text)
    if not m:
        m2 = re.fullmatch(r"(\d{3})([A-Z]{3})", text)
        if not m2:
            return ""
        letter, number = m2.group(2), int(m2.group(1))
    else:
        letter, number = m.group(1), int(m.group(2))
    if number < 100 or number > 999:
        return ""
    return f"{letter}{number}"


def is_valid_library(value):
    return normalize_library(value) != ""


def library_number(value):
    code = normalize_library(value)
    return int(code[3:]) if code else -1


def bookshelf_length_label(centimeters):
    """وصف طول رف كتب مدخل يدوياً بالسنتيمتر؛ قياس يدوي بس."""
    v = _num(centimeters)
    if v < 40 or v > 240:
        return "غير محسوبة"
    if v <= 80:
        return "قصير"
    if v <= 140:
        return "متوازن"
    if v <= 200:
        return "طويل"
    return "طويل جداً"


def bookshelf_length_left(centimeters):
    """الباقي عن مرجع معلن 120 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(120 - _num(centimeters))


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


def bike_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def bike_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(bike_total(amount, price_per_hour, kits)
                   / _num(kits))


def oud_left(total, attended):
    return _session_left(total, attended)


def oud_price(total_price, total):
    return _session_price(total_price, total)


def stained_glass_left(total, used):
    return _session_left(total, used)


def stained_glass_price(total_price, total):
    return _session_price(total_price, total)


def meeting_room_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def meeting_room_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, meeting_room_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def nile_boat_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def nile_boat_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(nile_boat_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def badminton_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def badminton_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(badminton_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def desert_trip_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def desert_trip_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def drawers_left(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[0]


def drawers_percent(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[1]


def painting_colors_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def painting_colors_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def pronunciation_left(items):
    return _left_percent(items, "كلمات", "أتقنت",
                         "words", "mastered")[0]


def pronunciation_percent(items):
    return _left_percent(items, "كلمات", "أتقنت",
                         "words", "mastered")[1]


def postcard_left(items):
    return _left_percent(items, "بطاقات", "مرتبة", "postcards", "sorted")[0]


def postcard_percent(items):
    return _left_percent(items, "بطاقات", "مرتبة", "postcards", "sorted")[1]


def sketch_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def sketch_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def battery_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def battery_next(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    pending = [int(_num(r["أيام_باقية"])) for r in words if not r["تم"]]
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


def validate_transport_spending(value, line=None):
    words = _named(value, 2, 12, "رسم_مصروفات_مواصلات_شهرية", line,
                  [("مبلغ", "amount", 0)])
    total = transport_spending_total(words)
    if total <= 0:
        raise SahlError(
            "مصروفات المواصلات لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": transport_share(count, total),
                    "تراكمي": transport_share(cumulative, total),
                    "وصف": transport_spending_label(count, total)})
    return out


def validate_reading_pages(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_صفحات_قراءة_أسبوعية", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف الصفحات وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات القراءة لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": reading_pages_diff(goal, done),
                    "نسبة_انحراف": reading_pages_percent(
                        goal, done),
                    "اتجاه": reading_pages_direction(
                        goal, done)})
    return out


def validate_focus(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_تركيز_صباحي", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر التركيز لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": morning_focus_gain(first, index),
                    "مستوى": morning_focus_level(index)})
    return out


def validate_steps(value, line=None):
    words = _named(value, 1, 10, "رسم_خطوات_نهار_مساء", line,
                  [("نهار", "daytime", 0),
                   ("مساء", "evening", 0)])
    out = []
    for r in words:
        daytime, evening = _num(r["نهار"]), _num(r["مساء"])
        if daytime < 0 or evening < 0:
            raise SahlError(
                "خطوات النهار والمساء ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "نهار": _norm(daytime),
                    "مساء": _norm(evening),
                    "مجموع": steps_day_total(daytime, evening),
                    "حصة_نهار": steps_day_share(
                        daytime, evening),
                    "حالة": steps_day_state(daytime, evening)})
    return out


def _validate_progress(value, line, label, total_field, done_field,
                       en_total, en_done, default_total, message):
    words = _named(value, 1, 30, label, line,
                  [(total_field, en_total, default_total),
                   (done_field, en_done, 0)])
    out = []
    for r in words:
        total = int(_num(r[total_field]))
        done = int(_num(r[done_field]))
        if total <= 0 or done < 0 or done > total:
            raise SahlError(message, line)
        out.append({"اسم": r["اسم"], total_field: total,
                    done_field: done, "باقي": total - done,
                    "نسبة": _percent(done, total)})
    return out


def validate_desert_trip_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_رحلة_برية", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض الرحلة لازم موجب والجاهز بين صفر والعدد")


def validate_study_desk_drawers(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_أدراج_مكتب_دراسة", "أدراج", "مرتبة",
        "drawers", "sorted", 6,
        "أدراج مكتب الدراسة لازم موجبة والمرتبة بين صفر وعددها")


def validate_painting_colors(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_ألوان_رسم", "عدد", "متوفر",
        "count", "available", 10,
        "عدد ألوان الرسم لازم موجب والمتوفر بين صفر والعدد")


def validate_pronunciation(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_تدريب_نطق_إنجليزي", "كلمات", "أتقنت",
        "words", "mastered", 24,
        "كلمات النطق لازم موجبة والمتقنة بين صفر وعددها")


def validate_postcards(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_بطاقات_بريدية", "بطاقات", "مرتبة",
        "postcards", "sorted", 20,
        "بطاقات بريدية لازم موجبة والمرتبة بين صفر وعددها")


def validate_sketch_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_رسم_خارجي", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض الرسم لازم موجب والجاهز بين صفر والعدد")


def validate_flashlight_battery(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_بطاريات_كشافات", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص البطاريات لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_مصروفات_مواصلات", "transport_spending_value", "transportSpendingValue", 1, 1),
    ("حدث_مصروفات_مواصلات", "update_transport_spending", "updateTransportSpending", 2, 2),
    ("أكبر_بند_مواصلات", "transport_spending_biggest", "transportSpendingBiggest", 1, 1),
    ("قيمة_هدف_صفحات", "reading_goal_value", "readingPagesValue", 1, 1),
    ("حدث_هدف_صفحات", "update_reading_goal", "updateReadingPages", 2, 2),
    ("أكبر_فرق_صفحات", "reading_pages_best", "readingPagesBest", 1, 1),
    ("قيمة_تركيز_صباحي", "morning_focus_value", "morningFocusValue", 1, 1),
    ("حدث_تركيز_صباحي", "update_morning_focus", "updateMorningFocus", 2, 2),
    ("أعلى_تركيز_صباحي", "morning_focus_top", "morningFocusTop", 1, 1),
    ("قيمة_خطوات_يوم", "day_evening_steps_value", "dayEveningStepsValue", 1, 1),
    ("حدث_خطوات_نهار_مساء", "update_day_evening_steps", "updateDayEveningSteps", 2, 2),
    ("أعلى_خطوات_يوم", "steps_peak_day", "stepsPeakDay", 1, 1),
    ("قيمة_ارتفاع_تنقل", "bottom_nav_height_value", "bottomNavHeightValue", 1, 1),
    ("عين_ارتفاع_تنقل", "set_bottom_nav_height", "setBottomNavHeight", 2, 2),
    ("ارتفاع_تنقل_منتقي", "bottom_nav_height_of", "bottomNavHeightOf", 1, 1),
    ("قيمة_سمك_حد_بطاقة", "card_border_thickness_value", "cardBorderThicknessValue", 1, 1),
    ("عين_سمك_حد_بطاقة", "set_card_border_thickness", "setCardBorderThickness", 2, 2),
    ("سمك_حد_منتقي", "card_border_thickness_of", "cardBorderThicknessOf", 1, 1),
    ("قيمة_مسافة_أقسام", "section_vertical_gap_value", "sectionVerticalGapValue", 1, 1),
    ("عين_مسافة_أقسام", "set_section_vertical_gap", "setSectionVerticalGap", 2, 2),
    ("مسافة_أقسام_منتقي", "section_vertical_gap_of", "sectionVerticalGapOf", 1, 1),
    ("قيمة_حجم_عنوان_رئيسي", "page_title_size_value", "pageTitleSizeValue", 1, 1),
    ("عين_حجم_عنوان_رئيسي", "set_page_title_size", "setPageTitleSize", 2, 2),
    ("حجم_عنوان_رئيسي_منتقي", "page_title_size_of", "pageTitleSizeOf", 1, 1),
    ("قيمة_رمز_مكتبة", "neighborhood_library_code_value", "neighborhoodLibraryCodeValue", 1, 1),
    ("عين_رمز_مكتبة", "set_neighborhood_library_code", "setNeighborhoodLibraryCode", 2, 2),
    ("هل_رمز_مكتبة_صحيح", "neighborhood_library_code_valid", "neighborhoodLibraryCodeValid", 1, 1),
    ("قيمة_طول_رف", "bookshelf_length_value", "bookshelfLengthValue", 1, 1),
    ("عين_طول_رف", "set_bookshelf_length", "setBookshelfLength", 2, 2),
    ("وصف_طول_رف_حقل", "bookshelf_length_label_of", "bookshelfLengthLabelOf", 1, 1),
    ("قيمة_حصص_يوغا_هادية", "yoga_sessions_value", "yogaValue", 1, 1),
    ("احضر_حصة_يوغا_هادية", "attend_calm_yoga", "attendYoga", 1, 1),
    ("باقي_يوغا_هادية_بطاقة", "yoga_sessions_left_of", "yogaLeftOf", 1, 1),
    ("قيمة_حقيبة_برية", "desert_trip_bag_value", "desertTripBagValue", 1, 1),
    ("جهز_غرض_رحلة_برية", "prepare_desert_trip_item", "prepareDesertTripItem", 2, 3),
    ("ناقص_حقيبة_برية_لوحة", "desert_trip_bag_missing_of", "desertTripBagMissingOf", 1, 1),
    ("قيمة_دراجة_كورنيش", "corniche_bike_value", "cornicheBikeValue", 1, 1),
    ("بدل_جاهزية_دراجة_كورنيش", "toggle_corniche_bike_ready", "toggleCornicheBikeReady", 1, 1),
    ("إجمالي_دراجة_كورنيش_بطاقة", "corniche_bike_total_of", "cornicheBikeTotalOf", 1, 1),
    ("قيمة_أدراج_دراسة", "study_desk_drawers_value", "studyDeskDrawersValue", 1, 1),
    ("رتب_درج_دراسة", "sort_study_desk_drawers", "sortStudyDeskDrawers", 2, 3),
    ("باقي_أدراج_دراسة_لوحة", "study_desk_drawers_left_of", "studyDeskDrawersLeftOf", 1, 1),
    ("قيمة_دروس_عود", "oud_value", "oudValue", 1, 1),
    ("احضر_درس_عود", "attend_oud_lesson", "attendOudLesson", 1, 1),
    ("باقي_دروس_عود_بطاقة", "oud_left_of", "oudLeftOf", 1, 1),
    ("قيمة_ألوان_رسم", "painting_colors_value", "paintingColorsValue", 1, 1),
    ("وفر_لون_رسم", "stock_painting_colors", "stockPaintingColors", 2, 3),
    ("ناقص_ألوان_رسم_لوحة", "painting_colors_missing_of", "paintingColorsMissingOf", 1, 1),
    ("قيمة_ورش_زجاج", "stained_glass_workshop_value", "stainedGlassValue", 1, 1),
    ("احضر_ورشة_زجاج", "attend_stained_glass_workshop", "attendStainedGlassWorkshop", 1, 1),
    ("باقي_ورش_زجاج_بطاقة", "stained_glass_left_of", "stainedGlassLeftOf", 1, 1),
    ("قيمة_تدريب_نطق", "pronunciation_value", "pronunciationValue", 1, 1),
    ("تقدم_كلمة_نطق", "advance_pronunciation_word", "advancePronunciationWord", 2, 3),
    ("باقي_كلمات_نطق_لوحة", "pronunciation_left_of", "pronunciationLeftOf", 1, 1),
    ("قيمة_قاعة_هادية", "meeting_room_value", "meetingRoomValue", 1, 1),
    ("بدل_تأكيد_قاعة_هادية", "toggle_meeting_room_confirm", "toggleMeetingRoomConfirm", 1, 1),
    ("باقي_قاعة_هادية_بطاقة", "meeting_room_balance_of", "meetingRoomBalanceOf", 1, 1),
    ("قيمة_بطاقات_بريدية", "postcards_value", "postcardsValue", 1, 1),
    ("رتب_بطاقة_بريدية", "sort_postcards", "sortPostcards", 2, 3),
    ("باقي_بطاقات_لوحة", "postcards_left_of", "postcardsLeftOf", 1, 1),
    ("قيمة_مركب_نيلي", "nile_boat_value", "nileBoatValue", 1, 1),
    ("بدل_جاهزية_مركب_نيلي", "toggle_nile_boat_ready", "toggleNileBoatReady", 1, 1),
    ("إجمالي_مركب_نيلي_بطاقة", "nile_boat_total_of", "nileBoatTotalOf", 1, 1),
    ("قيمة_عدة_رسم", "sketch_kit_value", "sketchKitValue", 1, 1),
    ("جهز_غرض_رسم", "prepare_sketch_item", "prepareSketchItem", 2, 3),
    ("ناقص_عدة_رسم_لوحة", "sketch_kit_missing_of", "sketchKitMissingOf", 1, 1),
    ("قيمة_ملعب_ريشة", "badminton_value", "badmintonValue", 1, 1),
    ("بدل_تأكيد_ريشة", "toggle_badminton_confirm", "toggleBadmintonConfirm", 1, 1),
    ("إجمالي_ريشة_بطاقة", "badminton_total_of", "badmintonTotalOf", 1, 1),
    ("قيمة_لوحة_بطاريات", "flashlight_battery_value", "flashlightBatteryValue", 1, 1),
    ("بدل_تم_فحص_بطارية", "toggle_flashlight_battery_done", "toggleFlashlightBatteryDone", 2, 2),
    ("متأخرات_فحص_بطاريات_لوحة", "flashlight_battery_overdue_of", "flashlightBatteryOverdueOf", 1, 1),
    ("إجمالي_مصروفات_مواصلات", "transport_spending_total", "transportSpendingTotal", 1, 1),
    ("حصة_بند_مواصلات", "transport_share", "transportShare", 2, 2),
    ("وصف_بند_مواصلات", "transport_spending_label", "transportSpendingLabel", 2, 2),
    ("فرق_صفحات_قراءة", "reading_pages_diff", "readingPagesDiff", 2, 2),
    ("نسبة_انحراف_صفحات", "reading_pages_percent", "readingPagesPercent", 2, 2),
    ("اتجاه_انحراف_صفحات", "reading_pages_direction", "readingPagesDirection", 2, 2),
    ("تغير_تركيز_صباحي", "morning_focus_gain", "focusGain", 2, 2),
    ("مستوى_تركيز_صباح", "morning_focus_level", "focusLevel", 1, 1),
    ("متوسط_تركيز_صباحي", "morning_focus_average", "focusAverage", 1, 1),
    ("مجموع_خطوات_يوم", "steps_day_total", "stepsDayTotal", 2, 2),
    ("حصة_نهار_خطوات", "steps_day_share", "stepsDayShare", 2, 2),
    ("حالة_خطوات_يوم", "steps_day_state", "stepsDayState", 2, 2),
    ("ارتفاع_تنقل_قيمة", "bottom_nav_height_dp", "bottomNavHeightDp", 1, 1),
    ("سمك_حد_قيمة", "card_border_thickness_dp", "cardBorderThicknessDp", 1, 1),
    ("مسافة_أقسام_قيمة", "section_vertical_gap_dp", "sectionVerticalGapDp", 1, 1),
    ("حجم_عنوان_قيمة", "page_title_size_dp", "pageTitleSizeDp", 1, 1),
    ("نظف_رمز_مكتبة", "normalize_neighborhood_library_code", "normalizeNeighborhoodLibraryCode", 1, 1),
    ("هل_رمز_مكتبة_شكلي", "is_valid_neighborhood_library_code", "isValidNeighborhoodLibraryCode", 1, 1),
    ("رقم_رمز_مكتبة", "neighborhood_library_code_number", "neighborhoodLibraryCodeNumber", 1, 1),
    ("وصف_طول_رف_يدوي", "bookshelf_length_label", "bookshelfLengthLabel", 1, 1),
    ("باقي_عن_مرجع_رف", "bookshelf_length_left", "bookshelfLengthLeft", 1, 1),
    ("حصص_يوغا_هادية_باقية", "yoga_sessions_remaining", "yogaSessionsLeft", 2, 2),
    ("سعر_حصة_يوغا_هادية", "calm_yoga_class_price", "yogaSessionPrice", 2, 2),
    ("أغراض_برية_ناقصة", "desert_trip_items_missing", "desertTripItemsMissing", 1, 1),
    ("نسبة_تجهيز_حقيبة_برية", "desert_trip_bag_percent", "desertTripBagPercent", 1, 1),
    ("إجمالي_استئجار_دراجة", "corniche_bike_total", "cornicheBikeTotal", 3, 3),
    ("نصيب_دراجة_كورنيش", "corniche_bike_share", "cornicheBikeShare", 3, 3),
    ("أدراج_دراسة_باقية", "study_desk_drawers_left", "kitchenShelvesLeft", 1, 1),
    ("نسبة_ترتيب_أدراج_دراسة", "study_desk_drawers_percent", "studyDeskDrawersPercent", 1, 1),
    ("دروس_عود_باقية", "oud_left", "oudLeft", 2, 2),
    ("سعر_درس_عود", "oud_price", "oudPrice", 2, 2),
    ("ألوان_رسم_ناقصة", "painting_colorss_missing", "paintingColorsMissing", 1, 1),
    ("نسبة_توفر_ألوان", "painting_colors_stock_percent", "paintingColorsStockPercent", 1, 1),
    ("ورش_زجاج_باقية", "stained_glass_workshops_left", "stainedGlassWorkshopsLeft", 2, 2),
    ("سعر_ورشة_زجاج", "stained_glass_workshop_price", "stainedGlassWorkshopPrice", 2, 2),
    ("كلمات_نطق_باقية", "pronunciation_words_left", "pronunciationWordsLeft", 1, 1),
    ("نسبة_تدريب_نطق", "pronunciation_percent", "pronunciationPercent", 1, 1),
    ("إجمالي_قاعة_اجتماعات_هادية", "meeting_room_total", "meetingRoomTotal", 2, 2),
    ("باقي_حساب_قاعة_هادية", "meeting_room_balance", "meetingRoomBalance", 3, 3),
    ("بطاقات_بريدية_باقية", "postcards_left", "postcardsLeft", 1, 1),
    ("نسبة_ترتيب_بطاقات", "postcards_percent", "postcardsPercent", 1, 1),
    ("إجمالي_مركب_نيلي_وجبات", "nile_boat_total", "nileBoatTotal", 4, 4),
    ("نصيب_راكب_نيلي", "nile_boat_passenger_share", "nileBoatPassengerShare", 4, 4),
    ("أغراض_رسم_ناقصة", "sketch_items_missing", "sketchItemsMissing", 1, 1),
    ("نسبة_تجهيز_رسم", "sketch_kit_percent", "sketchKitPercent", 1, 1),
    ("إجمالي_حجز_ريشة", "badminton_total", "badmintonTotal", 3, 3),
    ("نصيب_ملعب_ريشة", "badminton_share", "badmintonShare", 3, 3),
    ("فحوص_بطاريات_متأخرة", "flashlight_batteries_overdue", "flashlightBatteriesOverdue", 1, 1),
    ("أقرب_فحص_بطارية", "flashlight_battery_next", "flashlightBatteryNext", 1, 1),
    ("مكونات_أندرويد_بي_كي", "android_bk_components", "androidBkComponents", 0, 0),
]
WAVE_BK_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_BK_ARITY[_ar] = (_lo, _hi, f"SahlWaveBK.{_java}")
    WAVE_BK_ARITY[_en] = (_lo, _hi, f"SahlWaveBK.{_java}")

_CONTAINER_SPECS = [
    ("رسم_مصروفات_مواصلات_شهرية", "transport_spending_chart", "transportSpendingChart"),
    ("رسم_هدف_صفحات_قراءة_أسبوعية", "reading_pages_goal_chart", "readingPagesGoalChart"),
    ("رسم_مؤشر_تركيز_صباحي", "morning_focus_chart", "morningFocusChart"),
    ("رسم_خطوات_نهار_مساء", "day_evening_steps_chart", "dayEveningStepsChart"),
    ("منتقي_ارتفاع_شريط_تنقل_سفلي", "bottom_nav_height_picker", "bottomNavHeightPicker"),
    ("منتقي_سمك_حد_بطاقة_هادية", "card_border_thickness_picker", "cardBorderThicknessPicker"),
    ("منتقي_مسافة_أقسام_رأسية", "section_vertical_gap_picker", "sectionVerticalGapPicker"),
    ("منتقي_حجم_عنوان_صفحة_رئيسي", "page_title_size_picker", "pageTitleSizePicker"),
    ("حقل_رمز_مكتبة_حي", "neighborhood_library_code_input", "neighborhoodLibraryCodeInput"),
    ("حقل_طول_رف_كتب_يدوي", "bookshelf_length_input", "bookshelfLengthInput"),
    ("بطاقة_حصص_يوغا_هادية", "yoga_card", "yogaCard"),
    ("لوحة_تجهيز_حقيبة_رحلة_برية", "desert_trip_bag_board", "desertTripBagBoard"),
    ("بطاقة_استئجار_دراجة_كورنيش", "corniche_bike_card", "cornicheBikeCard"),
    ("لوحة_تنظيم_أدراج_مكتب_دراسة", "study_desk_drawers_board", "studyDeskDrawersBoard"),
    ("بطاقة_دروس_عود_مبتدئين", "oud_lessons_card", "oudLessonsCard"),
    ("لوحة_جرد_ألوان_رسم", "painting_colors_board", "paintingColorsBoard"),
    ("بطاقة_ورش_زجاج_ملون", "stained_glass_workshop_card", "stainedGlassWorkshopCard"),
    ("لوحة_متابعة_تدريب_نطق_إنجليزي", "english_pronunciation_board", "englishPronunciationBoard"),
    ("بطاقة_تأجير_قاعة_اجتماعات_هادية", "meeting_room_card", "meetingRoomCard"),
    ("لوحة_ترتيب_بطاقات_بريدية", "postcards_board", "postcardsBoard"),
    ("بطاقة_رحلة_مركب_نيلي", "nile_boat_card", "nileBoatCard"),
    ("لوحة_تجهيز_عدة_رسم_خارجي", "outdoor_sketch_kit_board", "outdoorSketchKitBoard"),
    ("بطاقة_حجز_ملعب_ريشة_طائرة", "badminton_court_card", "badmintonCourtCard"),
    ("لوحة_فحص_بطاريات_كشافات", "flashlight_battery_board", "flashlightBatteryBoard"),
]
WAVE_BK_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_BK_CONTAINER[_ar] = f"SahlWaveBK.{_java}"
    WAVE_BK_CONTAINER[_en] = f"SahlWaveBK.{_java}"
ANDROID_BK_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_bk(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات BK."""
    list_checks = {
        "رسم_مصروفات_مواصلات_شهرية": validate_transport_spending,
        "transport_spending_chart": validate_transport_spending,
        "رسم_هدف_صفحات_قراءة_أسبوعية": validate_reading_pages,
        "reading_pages_goal_chart": validate_reading_pages,
        "رسم_مؤشر_تركيز_صباحي": validate_focus,
        "morning_focus_chart": validate_focus,
        "رسم_خطوات_نهار_مساء": validate_steps,
        "day_evening_steps_chart": validate_steps,
        "لوحة_تجهيز_حقيبة_رحلة_برية": validate_desert_trip_bag,
        "desert_trip_bag_board": validate_desert_trip_bag,
        "لوحة_تنظيم_أدراج_مكتب_دراسة": validate_study_desk_drawers,
        "study_desk_drawers_board": validate_study_desk_drawers,
        "لوحة_جرد_ألوان_رسم": validate_painting_colors,
        "painting_colors_board": validate_painting_colors,
        "لوحة_متابعة_تدريب_نطق_إنجليزي": validate_pronunciation,
        "english_pronunciation_board": validate_pronunciation,
        "لوحة_ترتيب_بطاقات_بريدية": validate_postcards,
        "postcards_board": validate_postcards,
        "لوحة_تجهيز_عدة_رسم_خارجي": validate_sketch_kit,
        "outdoor_sketch_kit_board": validate_sketch_kit,
        "لوحة_فحص_بطاريات_كشافات": validate_flashlight_battery,
        "flashlight_battery_board": validate_flashlight_battery,
    }
    option_checks = {
        "منتقي_ارتفاع_شريط_تنقل_سفلي": lambda v: bottom_nav_height_dp(v) >= 0,
        "bottom_nav_height_picker":
            lambda v: bottom_nav_height_dp(v) >= 0,
        "منتقي_سمك_حد_بطاقة_هادية": lambda v: card_border_thickness_dp(v) >= 0,
        "card_border_thickness_picker": lambda v: card_border_thickness_dp(v) >= 0,
        "منتقي_مسافة_أقسام_رأسية": lambda v: section_vertical_gap_dp(v) >= 0,
        "section_vertical_gap_picker": lambda v: section_vertical_gap_dp(v) >= 0,
        "منتقي_حجم_عنوان_صفحة_رئيسي": lambda v: page_title_size_dp(v) >= 0,
        "page_title_size_picker": lambda v: page_title_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_يوغا_هادية", "yoga_card"), 1,
         lambda v: v > 0, "حصص اليوغا لازم تكون موجبة"),
        (("بطاقة_استئجار_دراجة_كورنيش", "corniche_bike_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار الدراجة لازم 1..12"),
        (("بطاقة_دروس_عود_مبتدئين", "oud_lessons_card"), 1,
         lambda v: v > 0, "دروس العود لازم تكون موجبة"),
        (("بطاقة_ورش_زجاج_ملون", "stained_glass_workshop_card"), 1,
         lambda v: v > 0, "ورش الزجاج لازم تكون موجبة"),
        (("بطاقة_تأجير_قاعة_اجتماعات_هادية", "meeting_room_card"), 1,
         lambda v: 1 <= v <= 30, "مقاعد قاعة الاجتماعات لازم 1..30"),
        (("بطاقة_رحلة_مركب_نيلي", "nile_boat_card"), 1,
         lambda v: 1 <= v <= 40, "ركاب رحلة المركب لازم 1..40"),
        (("بطاقة_حجز_ملعب_ريشة_طائرة", "badminton_court_card"), 1,
         lambda v: 1 <= v <= 8, "ساعات حجز الريشة لازم 1..8"),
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
                if name in ("حقل_رمز_مكتبة_حي",
                            "neighborhood_library_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_library(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_مكتبة_حي رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_رف_كتب_يدوي",
                            "bookshelf_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 40 <= weight <= 240:
                        errors.append(SahlError(
                            "طول رف الكتب اليدوي لازم 40..240",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_bk_builtins(out=None, call_value=None):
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
        h = {"__uiBK": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiBK") in kinds:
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
            words = validator(a[0], line)
            show(f"[{kind}: {len(words)} عنصراً — الرسم في APK]")
            return handle(kind, value=words, __cb=cb)

        def value(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            return copy.deepcopy(h["value"])

        def update(a, line):
            arity(a, 2, 2, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            words = validator(a[1], line)
            h["value"] = words
            fire(h, copy.deepcopy(words), line)
            return copy.deepcopy(words)

        def metric(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            words = h["value"]
            if metric_mode == "abs":
                best = max(words,
                           key=lambda r: abs(_num(r[metric_key])))
            elif metric_mode == "min":
                best = min(words, key=lambda r: _num(r[metric_key]))
            else:
                best = max(words, key=lambda r: _num(r[metric_key]))
            return copy.deepcopy(best)
        return create, value, update, metric

    (b_files, b_files_value, b_files_update,
     b_files_top) = chart("رسم_مصروفات_مواصلات_شهرية",
                        validate_transport_spending, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_صفحات_قراءة_أسبوعية",
                          validate_reading_pages, "فرق")
    (b_air, b_focus_index_value, b_air_update,
     b_focus_index_top) = chart("رسم_مؤشر_تركيز_صباحي",
                         validate_focus, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_خطوات_نهار_مساء",
                           validate_steps, "مجموع")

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
     b_grid_set) = option_picker("منتقي_ارتفاع_شريط_تنقل_سفلي",
                                   BOTTOM_NAV_HEIGHTS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_سمك_حد_بطاقة_هادية",
                                 CARD_BORDER_THICKNESSES)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_مسافة_أقسام_رأسية", SECTION_VERTICAL_GAPS)
    (b_reading, b_reading_value,
     b_reading_set) = option_picker("منتقي_حجم_عنوان_صفحة_رئيسي",
                                PAGE_TITLE_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_workshop(a, line):
        arity(a, 1, 3, "حقل_رمز_مكتبة_حي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_library(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز المكتبة لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_مكتبة_حي: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_مكتبة_حي", title=title,
                      value=value, __cb=cb)

    def b_workshop_set(a, line):
        arity(a, 2, 2, "عين_رمز_مكتبة", line)
        h = as_handle(a[0], ("حقل_رمز_مكتبة_حي",),
                      "عين_رمز_مكتبة", line)
        raw = _text(a[1])
        value = normalize_library(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز المكتبة لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_height(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول رف الكتب لازم رقماً بين 40 و240", line)
        v = _num(value)
        if v < 40 or v > 240:
            raise SahlError(
                "طول رف الكتب اليدوي لازم 40..240", line)
        return _norm(v)

    def _height_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": bookshelf_length_label(v),
                "باقي": bookshelf_length_left(v), "مدخلة": True}

    def b_parcel(a, line):
        arity(a, 1, 3, "حقل_طول_رف_كتب_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_height(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_رف_كتب_يدوي: {title} = "
             f"{_height_dict(v)['وصف']}]")
        return handle("حقل_طول_رف_كتب_يدوي", title=title,
                      value=v, __cb=cb)

    def b_parcel_value(a, line):
        arity(a, 1, 1, "قيمة_طول_رف", line)
        h = as_handle(a[0], ("حقل_طول_رف_كتب_يدوي",),
                      "قيمة_طول_رف", line)
        return _height_dict(h["value"])

    def b_parcel_set(a, line):
        arity(a, 2, 2, "عين_طول_رف", line)
        h = as_handle(a[0], ("حقل_طول_رف_كتب_يدوي",),
                      "عين_طول_رف", line)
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
            words = validator(a[0], line)
            show(f"[{kind}: {len(words)} عنصراً — العرض في APK]")
            return handle(kind, value=words, __cb=cb)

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
        "لوحة_تجهيز_حقيبة_رحلة_برية", validate_desert_trip_bag, desert_trip_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_أدراج_مكتب_دراسة", validate_study_desk_drawers, drawers_left)
    (b_stained_glass, b_painting_colors_value, b_stained_glass_metric) = board(
        "لوحة_جرد_ألوان_رسم", validate_painting_colors, painting_colors_missing)
    (b_poem, b_poem_value, b_poem_metric) = board(
        "لوحة_متابعة_تدريب_نطق_إنجليزي", validate_pronunciation, pronunciation_left)
    (b_homelib, b_postcard_value, b_homelib_metric) = board(
        "لوحة_ترتيب_بطاقات_بريدية", validate_postcards, postcard_left)
    (b_picnic, b_sketch_kit_value, b_picnic_metric) = board(
        "لوحة_تجهيز_عدة_رسم_خارجي", validate_sketch_kit, sketch_kit_missing)
    (b_aircon, b_aircon_value, b_aircon_metric) = board(
        "لوحة_فحص_بطاريات_كشافات", validate_flashlight_battery,
        battery_overdue)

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
        if kind == "بطاقة_حصص_يوغا_هادية":
            need(_num(s["دروس"]) > 0,
                 "حصص اليوغا لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["دروس"]),
                 "حصص اليوغا المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص اليوغا ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_دراجة_كورنيش":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار الدراجة لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["دراجات"]) > 0,
                 "سعر ساعة الدراجة وعدد الدراجات لازم موجبين")
        elif kind == "بطاقة_دروس_عود_مبتدئين":
            need(_num(s["حصص"]) > 0,
                 "دروس العود لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "دروس العود المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دروس العود ماينفعش سالباً")
        elif kind == "بطاقة_ورش_زجاج_ملون":
            need(_num(s["حصص"]) > 0,
                 "ورش الزجاج لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش الزجاج المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش الزجاج ماينفعش سالباً")
        elif kind == "بطاقة_تأجير_قاعة_اجتماعات_هادية":
            need(1 <= _num(s["مقاعد"]) <= 30,
                 "مقاعد قاعة الاجتماعات لازم 1..30")
            need(_num(s["سعر_مقعد"]) >= 0,
                 "سعر مقعد قاعة الاجتماعات ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= meeting_room_total(s["مقاعد"], s["سعر_مقعد"]),
                 "عربون قاعة الاجتماعات لازم بين صفر والإجمالي")
        elif kind == "بطاقة_رحلة_مركب_نيلي":
            need(1 <= _num(s["ركاب"]) <= 40,
                 "ركاب رحلة المركب لازم 1..40")
            need(_num(s["سعر_راكب"]) >= 0
                 and _num(s["وجبات"]) >= 0
                 and _num(s["سعر_وجبة"]) >= 0,
                 "أسعار رحلة المركب ووجباتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_ملعب_ريشة_طائرة":
            need(1 <= _num(s["ساعات"]) <= 8,
                 "ساعات حجز الريشة لازم 1..8")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["ملاعب"]) > 0,
                 "سعر ساعة الريشة وعدد الملاعب لازم موجبين")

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

    (b_calligraphy, b_yoga_sessions_value, b_calligraphy_act,
     b_calligraphy_metric) = card(
        "بطاقة_حصص_يوغا_هادية",
        ["دروس", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "دروس": int(_num(s["دروس"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": yoga_left(s["دروس"], s["حضر"]),
                   "سعر_حصة": yoga_price(s["سعر"],
                                              s["دروس"]),
                   "نسبة": _percent(s["حضر"], s["دروس"])},
        lambda s: yoga_left(s["دروس"], s["حضر"]),
        increment_field("حضر", "دروس"), False)
    (b_boat, b_boat_value, b_boat_act,
     b_boat_metric) = card(
        "بطاقة_استئجار_دراجة_كورنيش",
        ["ساعات", "سعر_ساعة", "دراجات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "دراجات": int(_num(s["دراجات"])),
                   "إجمالي": bike_total(
                       s["ساعات"], s["سعر_ساعة"], s["دراجات"]),
                   "نصيب_دراجة": bike_share(
                       s["ساعات"], s["سعر_ساعة"], s["دراجات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: bike_total(s["ساعات"], s["سعر_ساعة"],
                             s["دراجات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_دروس_عود_مبتدئين",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": oud_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": oud_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: oud_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_pilates, b_stained_glass_value, b_pilates_act,
     b_pilates_metric) = card(
        "بطاقة_ورش_زجاج_ملون",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": stained_glass_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_زجاج": stained_glass_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: stained_glass_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_تأجير_قاعة_اجتماعات_هادية",
        ["مقاعد", "سعر_مقعد", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مقاعد": int(_num(s["مقاعد"])),
                   "إجمالي": meeting_room_total(
                       s["مقاعد"], s["سعر_مقعد"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": meeting_room_balance(
                       s["مقاعد"], s["سعر_مقعد"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       meeting_room_total(s["مقاعد"],
                                        s["سعر_مقعد"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: meeting_room_balance(s["مقاعد"],
                                     s["سعر_مقعد"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_sailboat, b_sailboat_value, b_sailboat_act,
     b_sailboat_metric) = card(
        "بطاقة_رحلة_مركب_نيلي",
        ["ركاب", "سعر_راكب", "وجبات", "سعر_وجبة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ركاب": int(_num(s["ركاب"])),
                   "وجبات": int(_num(s["وجبات"])),
                   "إجمالي": nile_boat_total(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "نصيب_راكب": nile_boat_share(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: nile_boat_total(s["ركاب"], s["سعر_راكب"],
                              s["وجبات"], s["سعر_وجبة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_badminton_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_ملعب_ريشة_طائرة",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": badminton_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_ملعب": badminton_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: badminton_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_مصروفات_مواصلات_شهرية"),
        (b_goal, "رسم_هدف_صفحات_قراءة_أسبوعية"),
        (b_air, "رسم_مؤشر_تركيز_صباحي"),
        (b_power, "رسم_خطوات_نهار_مساء"),
        (b_grid, "منتقي_ارتفاع_شريط_تنقل_سفلي"),
        (b_badge, "منتقي_سمك_حد_بطاقة_هادية"),
        (b_header, "منتقي_مسافة_أقسام_رأسية"),
        (b_reading, "منتقي_حجم_عنوان_صفحة_رئيسي"),
        (b_workshop, "حقل_رمز_مكتبة_حي"),
        (b_parcel, "حقل_طول_رف_كتب_يدوي"),
        (b_calligraphy, "بطاقة_حصص_يوغا_هادية"),
        (b_tripbag, "لوحة_تجهيز_حقيبة_رحلة_برية"),
        (b_boat, "بطاقة_استئجار_دراجة_كورنيش"),
        (b_drawers, "لوحة_تنظيم_أدراج_مكتب_دراسة"),
        (b_pool, "بطاقة_دروس_عود_مبتدئين"),
        (b_stained_glass, "لوحة_جرد_ألوان_رسم"),
        (b_pilates, "بطاقة_ورش_زجاج_ملون"),
        (b_poem, "لوحة_متابعة_تدريب_نطق_إنجليزي"),
        (b_hallcard, "بطاقة_تأجير_قاعة_اجتماعات_هادية"),
        (b_homelib, "لوحة_ترتيب_بطاقات_بريدية"),
        (b_sailboat, "بطاقة_رحلة_مركب_نيلي"),
        (b_picnic, "لوحة_تجهيز_عدة_رسم_خارجي"),
        (b_studio, "بطاقة_حجز_ملعب_ريشة_طائرة"),
        (b_aircon, "لوحة_فحص_بطاريات_كشافات"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_مصروفات_مواصلات": b_files_value,
        "حدث_مصروفات_مواصلات": b_files_update,
        "أكبر_بند_مواصلات": b_files_top,
        "قيمة_هدف_صفحات": b_goal_value,
        "حدث_هدف_صفحات": b_goal_update,
        "أكبر_فرق_صفحات": b_goal_top,
        "قيمة_تركيز_صباحي": b_focus_index_value,
        "حدث_تركيز_صباحي": b_air_update,
        "أعلى_تركيز_صباحي": b_focus_index_top,
        "قيمة_خطوات_يوم": b_power_value,
        "حدث_خطوات_نهار_مساء": b_power_update,
        "أعلى_خطوات_يوم": b_power_top,
        "قيمة_ارتفاع_تنقل": b_grid_value,
        "عين_ارتفاع_تنقل": b_grid_set,
        "ارتفاع_تنقل_منتقي": derived(b_grid_value,
                                     bottom_nav_height_dp),
        "قيمة_سمك_حد_بطاقة": b_badge_value,
        "عين_سمك_حد_بطاقة": b_badge_set,
        "سمك_حد_منتقي": derived(b_badge_value, card_border_thickness_dp),
        "قيمة_مسافة_أقسام": b_header_value,
        "عين_مسافة_أقسام": b_header_set,
        "مسافة_أقسام_منتقي": derived(b_header_value, section_vertical_gap_dp),
        "قيمة_حجم_عنوان_رئيسي": b_reading_value,
        "عين_حجم_عنوان_رئيسي": b_reading_set,
        "حجم_عنوان_رئيسي_منتقي": derived(b_reading_value, page_title_size_dp),
        "قيمة_رمز_مكتبة": lambda a, line: as_handle(
            a[0], ("حقل_رمز_مكتبة_حي",), "قيمة_رمز_مكتبة",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_مكتبة",
                                        line) else None,
        "عين_رمز_مكتبة": b_workshop_set,
        "هل_رمز_مكتبة_صحيح": lambda a, line: is_valid_library(
            as_handle(a[0], ("حقل_رمز_مكتبة_حي",),
                      "هل_رمز_مكتبة_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_مكتبة_صحيح", line) else None,
        "قيمة_طول_رف": b_parcel_value,
        "عين_طول_رف": b_parcel_set,
        "وصف_طول_رف_حقل": lambda a, line:
            b_parcel_value(a, line)["وصف"],
        "قيمة_حصص_يوغا_هادية": b_yoga_sessions_value,
        "احضر_حصة_يوغا_هادية": b_calligraphy_act,
        "باقي_يوغا_هادية_بطاقة": b_calligraphy_metric,
        "قيمة_حقيبة_برية": b_tripbag_value,
        "جهز_غرض_رحلة_برية": add_amount(
            "لوحة_تجهيز_حقيبة_رحلة_برية", validate_desert_trip_bag,
            "جاهز", "عدد", "جهز_غرض_رحلة_برية"),
        "ناقص_حقيبة_برية_لوحة": b_tripbag_metric,
        "قيمة_دراجة_كورنيش": b_boat_value,
        "بدل_جاهزية_دراجة_كورنيش": b_boat_act,
        "إجمالي_دراجة_كورنيش_بطاقة": b_boat_metric,
        "قيمة_أدراج_دراسة": b_drawers_value,
        "رتب_درج_دراسة": add_amount(
            "لوحة_تنظيم_أدراج_مكتب_دراسة", validate_study_desk_drawers,
            "مرتبة", "أدراج", "رتب_درج_دراسة"),
        "باقي_أدراج_دراسة_لوحة": b_drawers_metric,
        "قيمة_دروس_عود": b_pool_value,
        "احضر_درس_عود": b_pool_act,
        "باقي_دروس_عود_بطاقة": b_pool_metric,
        "قيمة_ألوان_رسم": b_painting_colors_value,
        "وفر_لون_رسم": add_amount(
            "لوحة_جرد_ألوان_رسم", validate_painting_colors,
            "متوفر", "عدد", "وفر_لون_رسم"),
        "ناقص_ألوان_رسم_لوحة": b_stained_glass_metric,
        "قيمة_ورش_زجاج": b_stained_glass_value,
        "احضر_ورشة_زجاج": b_pilates_act,
        "باقي_ورش_زجاج_بطاقة": b_pilates_metric,
        "قيمة_تدريب_نطق": b_poem_value,
        "تقدم_كلمة_نطق": add_amount(
            "لوحة_متابعة_تدريب_نطق_إنجليزي", validate_pronunciation,
            "أتقنت", "كلمات", "تقدم_كلمة_نطق"),
        "باقي_كلمات_نطق_لوحة": b_poem_metric,
        "قيمة_قاعة_هادية": b_hallcard_value,
        "بدل_تأكيد_قاعة_هادية": b_hallcard_act,
        "باقي_قاعة_هادية_بطاقة": b_hallcard_metric,
        "قيمة_بطاقات_بريدية": b_postcard_value,
        "رتب_بطاقة_بريدية": add_amount(
            "لوحة_ترتيب_بطاقات_بريدية", validate_postcards,
            "مرتبة", "بطاقات", "رتب_بطاقة_بريدية"),
        "باقي_بطاقات_لوحة": b_homelib_metric,
        "قيمة_مركب_نيلي": b_sailboat_value,
        "بدل_جاهزية_مركب_نيلي": b_sailboat_act,
        "إجمالي_مركب_نيلي_بطاقة": b_sailboat_metric,
        "قيمة_عدة_رسم": b_sketch_kit_value,
        "جهز_غرض_رسم": add_amount(
            "لوحة_تجهيز_عدة_رسم_خارجي", validate_sketch_kit,
            "جاهز", "عدد", "جهز_غرض_رسم"),
        "ناقص_عدة_رسم_لوحة": b_picnic_metric,
        "قيمة_ملعب_ريشة": b_badminton_value,
        "بدل_تأكيد_ريشة": b_studio_act,
        "إجمالي_ريشة_بطاقة": b_studio_metric,
        "قيمة_لوحة_بطاريات": b_aircon_value,
        "بدل_تم_فحص_بطارية": toggle_done(
            "لوحة_فحص_بطاريات_كشافات", validate_flashlight_battery, True),
        "متأخرات_فحص_بطاريات_لوحة": b_aircon_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_مصروفات_مواصلات", transport_spending_total, 1),
        ("حصة_بند_مواصلات", transport_share, 2),
        ("وصف_بند_مواصلات", transport_spending_label, 2),
        ("فرق_صفحات_قراءة", reading_pages_diff, 2),
        ("نسبة_انحراف_صفحات", reading_pages_percent, 2),
        ("اتجاه_انحراف_صفحات", reading_pages_direction, 2),
        ("تغير_تركيز_صباحي", morning_focus_gain, 2),
        ("مستوى_تركيز_صباح", morning_focus_level, 1),
        ("متوسط_تركيز_صباحي", morning_focus_average, 1),
        ("مجموع_خطوات_يوم", steps_day_total, 2),
        ("حصة_نهار_خطوات", steps_day_share, 2),
        ("حالة_خطوات_يوم", steps_day_state, 2),
        ("ارتفاع_تنقل_قيمة", bottom_nav_height_dp, 1),
        ("سمك_حد_قيمة", card_border_thickness_dp, 1),
        ("مسافة_أقسام_قيمة", section_vertical_gap_dp, 1),
        ("حجم_عنوان_قيمة", page_title_size_dp, 1),
        ("نظف_رمز_مكتبة", normalize_library, 1),
        ("هل_رمز_مكتبة_شكلي", is_valid_library, 1),
        ("رقم_رمز_مكتبة", library_number, 1),
        ("وصف_طول_رف_يدوي", bookshelf_length_label, 1),
        ("باقي_عن_مرجع_رف", bookshelf_length_left, 1),
        ("حصص_يوغا_هادية_باقية", yoga_left, 2),
        ("سعر_حصة_يوغا_هادية", yoga_price, 2),
        ("أغراض_برية_ناقصة", desert_trip_missing, 1),
        ("نسبة_تجهيز_حقيبة_برية", desert_trip_percent, 1),
        ("إجمالي_استئجار_دراجة", bike_total, 3),
        ("نصيب_دراجة_كورنيش", bike_share, 3),
        ("أدراج_دراسة_باقية", drawers_left, 1),
        ("نسبة_ترتيب_أدراج_دراسة", drawers_percent, 1),
        ("دروس_عود_باقية", oud_left, 2),
        ("سعر_درس_عود", oud_price, 2),
        ("ألوان_رسم_ناقصة", painting_colors_missing, 1),
        ("نسبة_توفر_ألوان", painting_colors_percent, 1),
        ("ورش_زجاج_باقية", stained_glass_left, 2),
        ("سعر_ورشة_زجاج", stained_glass_price, 2),
        ("كلمات_نطق_باقية", pronunciation_left, 1),
        ("نسبة_تدريب_نطق", pronunciation_percent, 1),
        ("إجمالي_قاعة_اجتماعات_هادية", meeting_room_total, 2),
        ("باقي_حساب_قاعة_هادية", meeting_room_balance, 3),
        ("بطاقات_بريدية_باقية", postcard_left, 1),
        ("نسبة_ترتيب_بطاقات", postcard_percent, 1),
        ("إجمالي_مركب_نيلي_وجبات", nile_boat_total, 4),
        ("نصيب_راكب_نيلي", nile_boat_share, 4),
        ("أغراض_رسم_ناقصة", sketch_kit_missing, 1),
        ("نسبة_تجهيز_رسم", sketch_kit_percent, 1),
        ("إجمالي_حجز_ريشة", badminton_total, 3),
        ("نصيب_ملعب_ريشة", badminton_share, 3),
        ("فحوص_بطاريات_متأخرة", battery_overdue, 1),
        ("أقرب_فحص_بطارية", battery_next, 1),
        ("مكونات_أندرويد_بي_كي",
         lambda: list(ANDROID_BK_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
