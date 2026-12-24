"""موجة BN — أندرويد وتصميم: تكلفة صيانة دراجة شهرية بحصة
وتراكمي وهدف دقائق عزف بيانو بفرق ونسبة انحراف ومؤشر
هدوء مذاكرة مسائي بمستوى وتغير عن أول مساء وساعات نوم
ليل وقيلولة (Canvas)، منتقيات عرض بطاقة أفقية هادية
واستدارة شريط بحث هادي وحشوة قائمة جانبية وحجم أيقونة
تنقل رئيسي، حقلا رمز نادي قراءة شكلي وعرض مكتب دراسة
يدوي، وبطاقات ولوحات زجاجية (سباحة/خيمة تخييم/كمان/
استوديو تصوير/قارب بحيرة/تنس أرضي/نحت خشب/حقيبة مسبح
صباحي/رفوف مخزن مطبخ/خيوط غرز يدوية/إملاء همزات/
طوابع قديمة/عدة مبيت جبلي/إطارات دراجات).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveBN.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
سباحة ولا دروس كمان ولا تأجير خيمة أو استوديو ولا رحلة
قارب ولا حجز تنس ولا ورش نحت خشب ولا فحص إطارات
حقيقي، ومؤشر الهدوء وساعات النوم أرقام معطاة مش قياس
هدوء فعلي ولا تتبع نوم. المنتقيات قيم dp معلنة تطبقها
على مكوناتك، ورمز نادي القراءة تنسيق شكلي ABC123 مش
عضوية ولا تحقق من جهة، ووصف عرض مكتب الدراسة من رقم
مدخل يدوياً بالسنتيمتر ومرجع معلن 140 سم للمقارنة بس.
الزجاج تدرج شفاف بلمعة وحدود، والضبابية الخلفية
الحقيقية في زجاج_سائل (موجة 13) على API 31+.
لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي؛
الإثبات بناء APK واختبارات مفسر وتطابق Java على JVM فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_BN_ARITY", "WAVE_BN_CONTAINER", "check_wave_bn",
           "make_wave_bn_builtins", "bike_maintenance_total",
           "bike_maintenance_share", "bike_maintenance_label", "piano_minutes_diff",
           "piano_minutes_percent", "piano_minutes_direction", "evening_calm_gain",
           "evening_calm_level", "evening_calm_average",
           "sleep_day_total", "sleep_night_share", "sleep_day_state",
           "horizontal_card_width_dp", "search_bar_radius_dp",
           "side_list_padding_dp", "nav_icon_size_dp", "normalize_reading_club",
           "is_valid_reading_club", "reading_club_number", "study_desk_width_label",
           "study_desk_width_left", "swimming_left", "swimming_price",
           "morning_pool_bag_missing", "morning_pool_bag_percent_calc", "tent_total",
           "tent_share", "shelves_left", "shelves_percent",
           "violin_left", "violin_price",
           "stitch_threads_missing", "stitch_threads_percent", "wood_carving_left",
           "wood_carving_price", "hamza_dictation_left", "hamza_dictation_percent",
           "photo_studio_total", "photo_studio_balance", "stamps_left",
           "stamps_percent", "lake_boat_total", "lake_boat_share",
           "mountain_overnight_kit_missing", "mountain_overnight_kit_percent", "ground_tennis_total", "ground_tennis_share", "tire_overdue", "tire_next",
           "validate_bike_maintenance", "validate_piano_minutes",
           "validate_calm", "validate_sleep",
           "validate_morning_pool_bag", "validate_kitchen_shelves",
           "validate_hand_stitch_threads", "validate_hamza_dictation",
           "validate_old_stamps", "validate_mountain_overnight_kit",
           "validate_bike_tire", "ANDROID_BN_COMPONENTS",
           "HORIZONTAL_CARD_WIDTHS", "SEARCH_BAR_RADII",
           "SIDE_LIST_PADDINGS", "NAV_ICON_SIZES"]

HORIZONTAL_CARD_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("واسعة", 400)]
SEARCH_BAR_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
SIDE_LIST_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("واسعة", 24)]
NAV_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
                    ("كبير", 28), ("ضخم", 32)]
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
def bike_maintenance_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def bike_maintenance_share(count, total):
    """حصة بند صيانة دراجة من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def bike_maintenance_label(count, total):
    share = bike_maintenance_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def piano_minutes_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def piano_minutes_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def piano_minutes_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def evening_calm_gain(first, current):
    """تحسن مؤشر الهدوء عن أول مساء بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def evening_calm_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def evening_calm_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def sleep_day_total(night, nap):
    return _round1(max(0.0, _num(night))
                   + max(0.0, _num(nap)))


def sleep_night_share(night, nap):
    total = sleep_day_total(night, nap)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(night)) / total * 100)


def sleep_day_state(night, nap):
    total = sleep_day_total(night, nap)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def horizontal_card_width_dp(name):
    return _table(HORIZONTAL_CARD_WIDTHS, name)


def search_bar_radius_dp(name):
    return _table(SEARCH_BAR_RADII, name)


def side_list_padding_dp(name):
    return _table(SIDE_LIST_PADDINGS, name)


def nav_icon_size_dp(name):
    return _table(NAV_ICON_SIZES, name)


def normalize_reading_club(value):
    """رمز نادي قراءة حي شكلي ABC123؛ مش عضوية ولا تحقق من جهة."""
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


def is_valid_reading_club(value):
    return normalize_reading_club(value) != ""


def reading_club_number(value):
    code = normalize_reading_club(value)
    return int(code[3:]) if code else -1


def study_desk_width_label(centimeters):
    """وصف عرض مكتب دراسة مدخل يدوياً بالسنتيمتر؛ قياس يدوي بس."""
    v = _num(centimeters)
    if v < 80 or v > 200:
        return "غير محسوبة"
    if v <= 100:
        return "ضيق"
    if v <= 140:
        return "متوازن"
    if v <= 170:
        return "واسع"
    return "واسع جداً"


def study_desk_width_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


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


def tent_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def tent_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(tent_total(amount, price_per_hour, kits)
                   / _num(kits))


def violin_left(total, attended):
    return _session_left(total, attended)


def violin_price(total_price, total):
    return _session_price(total_price, total)


def wood_carving_left(total, used):
    return _session_left(total, used)


def wood_carving_price(total_price, total):
    return _session_price(total_price, total)


def photo_studio_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def photo_studio_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, photo_studio_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def lake_boat_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def lake_boat_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(lake_boat_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def ground_tennis_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def ground_tennis_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(ground_tennis_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def morning_pool_bag_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def morning_pool_bag_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def shelves_left(items):
    return _left_percent(items, "رفوف", "مرتبة", "shelves", "sorted")[0]


def shelves_percent(items):
    return _left_percent(items, "رفوف", "مرتبة", "shelves", "sorted")[1]


def stitch_threads_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def stitch_threads_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def hamza_dictation_left(items):
    return _left_percent(items, "كلمات", "أتقنت",
                         "words", "mastered")[0]


def hamza_dictation_percent(items):
    return _left_percent(items, "كلمات", "أتقنت",
                         "words", "mastered")[1]


def stamps_left(items):
    return _left_percent(items, "طوابع", "مرتبة", "stamps", "sorted")[0]


def stamps_percent(items):
    return _left_percent(items, "طوابع", "مرتبة", "stamps", "sorted")[1]


def mountain_overnight_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def mountain_overnight_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def tire_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def tire_next(items):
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


def validate_bike_maintenance(value, line=None):
    words = _named(value, 2, 12, "رسم_تكلفة_صيانة_دراجة_شهرية", line,
                  [("مبلغ", "amount", 0)])
    total = bike_maintenance_total(words)
    if total <= 0:
        raise SahlError(
            "تكلفة صيانة الدراجة لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": bike_maintenance_share(count, total),
                    "تراكمي": bike_maintenance_share(cumulative, total),
                    "وصف": bike_maintenance_label(count, total)})
    return out


def validate_piano_minutes(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_دقائق_عزف_بيانو", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف دقائق البيانو وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر دقائق البيانو لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": piano_minutes_diff(goal, done),
                    "نسبة_انحراف": piano_minutes_percent(
                        goal, done),
                    "اتجاه": piano_minutes_direction(
                        goal, done)})
    return out


def validate_calm(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_هدوء_مذاكرة_مسائي", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الهدوء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": evening_calm_gain(first, index),
                    "مستوى": evening_calm_level(index)})
    return out


def validate_sleep(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_نوم_ليل_قيلولة", line,
                  [("ليل", "night", 0),
                   ("قيلولة", "nap", 0)])
    out = []
    for r in words:
        night, nap = _num(r["ليل"]), _num(r["قيلولة"])
        if night < 0 or nap < 0:
            raise SahlError(
                "ساعات نوم الليل والقيلولة ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "ليل": _norm(night),
                    "قيلولة": _norm(nap),
                    "مجموع": sleep_day_total(night, nap),
                    "حصة_ليل": sleep_night_share(
                        night, nap),
                    "حالة": sleep_day_state(night, nap)})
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


def validate_morning_pool_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_مسبح_صباحي", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض المسبح الصباحي لازم موجب والجاهز بين صفر والعدد")


def validate_kitchen_shelves(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_رفوف_مخزن_مطبخ", "رفوف", "مرتبة",
        "shelves", "sorted", 6,
        "رفوف مخزن المطبخ لازم موجبة والمرتبة بين صفر وعددها")


def validate_hand_stitch_threads(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_خيوط_غرز_يدوية", "عدد", "متوفر",
        "count", "available", 10,
        "عدد خيوط الغرز اليدوية لازم موجب والمتوفر بين صفر والعدد")


def validate_hamza_dictation(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_تدريب_إملاء_همزات", "كلمات", "أتقنت",
        "words", "mastered", 24,
        "كلمات الإملاء لازم موجبة والمتقنة بين صفر وعددها")


def validate_old_stamps(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_طوابع_قديمة", "طوابع", "مرتبة",
        "stamps", "sorted", 20,
        "طوابع قديمة لازم موجبة والمرتبة بين صفر وعددها")


def validate_mountain_overnight_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_مبيت_جبلي", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض المبيت الجبلي لازم موجب والجاهز بين صفر والعدد")


def validate_bike_tire(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_إطارات_دراجات", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص الإطارات لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_تكلفة_صيانة_دراجة", "bike_maintenance_value", "bikeMaintenanceValue", 1, 1),
    ("حدث_تكلفة_صيانة_دراجة", "update_bike_maintenance", "updateBikeMaintenance", 2, 2),
    ("أكبر_بند_صيانة_دراجة", "bike_maintenance_biggest", "bikeMaintenanceBiggest", 1, 1),
    ("قيمة_هدف_بيانو", "piano_goal_value", "pianoGoalValue", 1, 1),
    ("حدث_هدف_بيانو", "update_piano_goal", "updatePianoGoal", 2, 2),
    ("أكبر_فرق_بيانو", "piano_minutes_best", "pianoMinutesBest", 1, 1),
    ("قيمة_هدوء_مسائي", "evening_calm_value", "eveningCalmValue", 1, 1),
    ("حدث_هدوء_مسائي", "update_evening_calm", "updateEveningCalm", 2, 2),
    ("أعلى_هدوء_مسائي", "evening_calm_top", "eveningCalmTop", 1, 1),
    ("قيمة_نوم_يوم", "night_nap_sleep_value", "nightNapSleepValue", 1, 1),
    ("حدث_نوم_ليل_قيلولة", "update_night_nap_sleep", "updateNightNapSleep", 2, 2),
    ("أعلى_نوم_يوم", "sleep_peak_day", "sleepPeakDay", 1, 1),
    ("قيمة_عرض_بطاقة_أفقية", "horizontal_card_width_value", "horizontalCardWidthValue", 1, 1),
    ("عين_عرض_بطاقة_أفقية", "set_horizontal_card_width", "setHorizontalCardWidth", 2, 2),
    ("عرض_بطاقة_أفقية_منتقي", "horizontal_card_width_of", "horizontalCardWidthOf", 1, 1),
    ("قيمة_استدارة_بحث", "search_bar_radius_value", "searchBarRadiusValue", 1, 1),
    ("عين_استدارة_بحث", "set_search_bar_radius", "setSearchBarRadius", 2, 2),
    ("استدارة_بحث_منتقي", "search_bar_radius_of", "searchBarRadiusOf", 1, 1),
    ("قيمة_حشوة_جانبية", "side_list_padding_value", "sideListPaddingValue", 1, 1),
    ("عين_حشوة_جانبية", "set_side_list_padding", "setSideListPadding", 2, 2),
    ("حشوة_جانبية_منتقي", "side_list_padding_of", "sideListPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_تنقل", "nav_icon_size_value", "navIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_تنقل", "set_nav_icon_size", "setNavIconSize", 2, 2),
    ("حجم_أيقونة_تنقل_منتقي", "nav_icon_size_of", "navIconSizeOf", 1, 1),
    ("قيمة_رمز_نادي_قراءة", "reading_club_code_value", "readingClubCodeValue", 1, 1),
    ("عين_رمز_نادي_قراءة", "set_reading_club_code", "setReadingClubCode", 2, 2),
    ("هل_رمز_نادي_قراءة_صحيح", "reading_club_code_valid", "readingClubCodeValid", 1, 1),
    ("قيمة_عرض_مكتب", "study_desk_width_value", "studyDeskWidthValue", 1, 1),
    ("عين_عرض_مكتب", "set_study_desk_width", "setStudyDeskWidth", 2, 2),
    ("وصف_عرض_مكتب_حقل", "study_desk_width_label_of", "studyDeskWidthLabelOf", 1, 1),
    ("قيمة_حصص_سباحة_هادية", "swimming_sessions_value", "swimmingValue", 1, 1),
    ("احضر_حصة_سباحة_هادية", "attend_calm_swimming", "attendSwimming", 1, 1),
    ("باقي_سباحة_هادية_بطاقة", "swimming_sessions_left_of", "swimmingLeftOf", 1, 1),
    ("قيمة_حقيبة_مسبح_صباحي", "morning_pool_bag_value", "morningPoolBagValue", 1, 1),
    ("جهز_غرض_مسبح_صباحي", "prepare_morning_pool_item", "prepareMorningPoolItem", 2, 3),
    ("ناقص_حقيبة_مسبح_صباحي_لوحة", "morning_pool_bag_missing_of", "morningPoolBagMissingOf", 1, 1),
    ("قيمة_خيمة_تخييم", "tent_rental_value", "tentRentalValue", 1, 1),
    ("بدل_جاهزية_خيمة_تخييم", "toggle_tent_rental_ready", "toggleTentRentalReady", 1, 1),
    ("إجمالي_خيمة_تخييم_بطاقة", "tent_rental_total_of", "tentRentalTotalOf", 1, 1),
    ("قيمة_رفوف_مطبخ", "kitchen_shelves_value", "kitchenShelvesValue", 1, 1),
    ("رتب_رف_مخزن_مطبخ", "sort_kitchen_shelves", "sortKitchenShelves", 2, 3),
    ("باقي_رفوف_مطبخ_لوحة", "kitchen_pantry_shelves_left_of", "kitchenPantryShelvesLeftOf", 1, 1),
    ("قيمة_دروس_كمان", "violin_value", "violinValue", 1, 1),
    ("احضر_درس_كمان", "attend_violin_lesson", "attendViolinLesson", 1, 1),
    ("باقي_دروس_كمان_بطاقة", "violin_left_of", "violinLeftOf", 1, 1),
    ("قيمة_خيوط_غرز_يدوية", "hand_stitch_threads_value", "handStitchThreadsValue", 1, 1),
    ("وفر_خيط_غرز_يدوي", "stock_hand_stitch_threads", "stockHandStitchThreads", 2, 3),
    ("ناقص_خيوط_غرز_يدوية_لوحة", "hand_stitch_stitch_threads_missing_of", "handStitchThreadsMissingOf", 1, 1),
    ("قيمة_ورش_نحت", "wood_carving_workshop_value", "woodCarvingValue", 1, 1),
    ("احضر_ورشة_نحت", "attend_wood_carving_workshop", "attendWoodCarvingWorkshop", 1, 1),
    ("باقي_ورش_نحت_بطاقة", "wood_carving_left_of", "woodCarvingLeftOf", 1, 1),
    ("قيمة_تدريب_إملاء_همزات", "hamza_dictation_value", "hamzaDictationValue", 1, 1),
    ("تقدم_كلمة_إملاء_همزات", "advance_hamza_dictation_word", "advanceHamzaDictationWord", 2, 3),
    ("باقي_كلمات_إملاء_همزات_لوحة", "hamza_hamza_dictation_left_of", "hamzaDictationLeftOf", 1, 1),
    ("قيمة_استوديو_تصوير", "photo_studio_value", "photoStudioValue", 1, 1),
    ("بدل_تأكيد_استوديو_تصوير", "toggle_photo_studio_confirm", "togglePhotoStudioConfirm", 1, 1),
    ("باقي_استوديو_تصوير_بطاقة", "photo_studio_balance_of", "photoStudioBalanceOf", 1, 1),
    ("قيمة_طوابع_قديمة", "old_stamps_value", "oldStampsValue", 1, 1),
    ("رتب_طابع_قديم", "sort_old_stamps", "sortOldStamps", 2, 3),
    ("باقي_طوابع_لوحة", "old_stamps_left_of", "oldStampsLeftOf", 1, 1),
    ("قيمة_قارب_بحيرة", "lake_boat_value", "lakeBoatValue", 1, 1),
    ("بدل_جاهزية_قارب_بحيرة", "toggle_lake_boat_ready", "toggleLakeBoatReady", 1, 1),
    ("إجمالي_قارب_بحيرة_بطاقة", "lake_boat_total_of", "lakeBoatTotalOf", 1, 1),
    ("قيمة_عدة_مبيت_جبلي", "mountain_overnight_kit_value", "mountainOvernightKitValue", 1, 1),
    ("جهز_غرض_مبيت_جبلي", "prepare_mountain_overnight_item", "prepareMountainOvernightItem", 2, 3),
    ("ناقص_عدة_مبيت_جبلي_لوحة", "mountain_overnight_kit_missing_of", "mountainOvernightKitMissingOf", 1, 1),
    ("قيمة_ملعب_تنس_أرضي", "ground_tennis_value", "groundTennisValue", 1, 1),
    ("بدل_تأكيد_تنس_أرضي", "toggle_ground_tennis_confirm", "toggleGroundTennisConfirm", 1, 1),
    ("إجمالي_تنس_أرضي_بطاقة", "ground_ground_tennis_total_of", "groundTennisTotalOf", 1, 1),
    ("قيمة_لوحة_إطارات", "bike_tire_value", "bikeTireValue", 1, 1),
    ("بدل_تم_فحص_إطار", "toggle_bike_tire_done", "toggleBikeTireDone", 2, 2),
    ("متأخرات_فحص_إطارات_لوحة", "bike_tire_overdue_of", "bikeTireOverdueOf", 1, 1),
    ("إجمالي_تكلفة_صيانة_دراجة", "bike_maintenance_total", "bikeMaintenanceTotal", 1, 1),
    ("حصة_بند_صيانة_دراجة", "bike_maintenance_share", "bikeMaintenanceShare", 2, 2),
    ("وصف_بند_صيانة_دراجة", "bike_maintenance_label", "bikeMaintenanceLabel", 2, 2),
    ("فرق_دقائق_بيانو", "piano_minutes_diff", "pianoMinutesDiff", 2, 2),
    ("نسبة_انحراف_بيانو", "piano_minutes_percent", "pianoMinutesPercent", 2, 2),
    ("اتجاه_انحراف_بيانو", "piano_minutes_direction", "pianoMinutesDirection", 2, 2),
    ("تغير_هدوء_مسائي", "evening_calm_gain", "eveningCalmGain", 2, 2),
    ("مستوى_هدوء_مذاكرة_مساء", "evening_calm_level", "eveningCalmLevel", 1, 1),
    ("متوسط_هدوء_مسائي", "evening_calm_average", "eveningCalmAverage", 1, 1),
    ("مجموع_نوم_يوم", "sleep_day_total", "sleepDayTotal", 2, 2),
    ("حصة_ليل_نوم", "sleep_night_share", "sleepNightShare", 2, 2),
    ("حالة_نوم_يوم", "sleep_day_state", "sleepDayState", 2, 2),
    ("عرض_بطاقة_أفقية_قيمة", "horizontal_card_width_dp", "horizontalCardWidthDp", 1, 1),
    ("استدارة_بحث_قيمة", "search_bar_radius_dp", "searchBarRadiusDp", 1, 1),
    ("حشوة_جانبية_قيمة", "side_list_padding_dp", "sideListPaddingDp", 1, 1),
    ("حجم_أيقونة_تنقل_قيمة", "nav_icon_size_dp", "navIconSizeDp", 1, 1),
    ("نظف_رمز_نادي_قراءة", "normalize_reading_club_code", "normalizeReadingClubCode", 1, 1),
    ("هل_رمز_نادي_قراءة_شكلي", "is_valid_reading_club_code", "isValidReadingClubCode", 1, 1),
    ("رقم_رمز_نادي_قراءة", "reading_club_code_number", "readingClubCodeNumber", 1, 1),
    ("وصف_عرض_مكتب_يدوي", "study_desk_width_label", "studyDeskWidthLabel", 1, 1),
    ("باقي_عن_مرجع_مكتب_دراسة", "study_desk_width_left", "studyDeskWidthLeft", 1, 1),
    ("حصص_سباحة_هادية_باقية", "swimming_sessions_remaining", "swimmingSessionsLeft", 2, 2),
    ("سعر_حصة_سباحة_هادية", "calm_swimming_class_price", "swimmingSessionPrice", 2, 2),
    ("أغراض_مسبح_صباحي_ناقصة", "morning_pool_items_missing", "morningPoolItemsMissing", 1, 1),
    ("نسبة_تجهيز_حقيبة_مسبح_صباحي", "morning_pool_bag_percent", "morningPoolBagPercent", 1, 1),
    ("إجمالي_استئجار_خيمة_تخييم", "tent_rental_total", "tentRentalTotal", 3, 3),
    ("نصيب_خيمة_تخييم", "tent_rental_share", "tentRentalShare", 3, 3),
    ("رفوف_مطبخ_باقية", "kitchen_pantry_shelves_left", "kitchenPantryShelvesLeft", 1, 1),
    ("نسبة_ترتيب_رفوف_مطبخ", "kitchen_shelves_percent", "kitchenShelvesPercent", 1, 1),
    ("دروس_كمان_باقية", "violin_left", "violinLeft", 2, 2),
    ("سعر_درس_كمان", "violin_price", "violinPrice", 2, 2),
    ("خيوط_غرز_يدوية_ناقصة", "hand_stitch_stitch_threads_missing", "handStitchThreadsMissing", 1, 1),
    ("نسبة_توفر_خيوط_غرز", "hand_stitch_threads_stock_percent", "handStitchThreadsStockPercent", 1, 1),
    ("ورش_نحت_باقية", "wood_carving_workshops_left", "woodCarvingWorkshopsLeft", 2, 2),
    ("سعر_ورشة_نحت", "wood_carving_workshop_price", "woodCarvingWorkshopPrice", 2, 2),
    ("كلمات_إملاء_همزات_باقية", "hamza_dictation_words_left", "hamzaDictationWordsLeft", 1, 1),
    ("نسبة_تدريب_إملاء_همزات", "hamza_dictation_percent", "hamzaDictationPercent", 1, 1),
    ("إجمالي_استوديو_تصوير_هادي", "photo_studio_total", "photoStudioTotal", 2, 2),
    ("باقي_حساب_استوديو_تصوير", "photo_studio_balance", "photoStudioBalance", 3, 3),
    ("طوابع_قديمة_باقية", "old_stamps_left", "oldStampsLeft", 1, 1),
    ("نسبة_ترتيب_طوابع", "old_stamps_percent", "oldStampsPercent", 1, 1),
    ("إجمالي_قارب_بحيرة_وجبات", "lake_boat_total", "lakeBoatTotal", 4, 4),
    ("نصيب_راكب_بحيرة", "lake_boat_passenger_share", "lakeBoatPassengerShare", 4, 4),
    ("أغراض_مبيت_جبلي_ناقصة", "mountain_overnight_items_missing", "mountainOvernightItemsMissing", 1, 1),
    ("نسبة_تجهيز_مبيت_جبلي", "mountain_overnight_kit_percent", "mountainOvernightKitPercent", 1, 1),
    ("إجمالي_حجز_تنس_أرضي", "ground_tennis_total", "groundTennisTotal", 3, 3),
    ("نصيب_ملعب_تنس_أرضي", "ground_tennis_share", "groundTennisShare", 3, 3),
    ("فحوص_إطارات_متأخرة", "bike_tires_overdue", "bikeTiresOverdue", 1, 1),
    ("أقرب_فحص_إطار", "bike_tire_next", "bikeTireNext", 1, 1),
    ("مكونات_أندرويد_بي_إن", "android_bn_components", "androidBnComponents", 0, 0),
]
WAVE_BN_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_BN_ARITY[_ar] = (_lo, _hi, f"SahlWaveBN.{_java}")
    WAVE_BN_ARITY[_en] = (_lo, _hi, f"SahlWaveBN.{_java}")

_CONTAINER_SPECS = [
    ("رسم_تكلفة_صيانة_دراجة_شهرية", "bike_maintenance_cost_chart", "bikeMaintenanceCostChart"),
    ("رسم_هدف_دقائق_عزف_بيانو", "piano_practice_goal_chart", "pianoPracticeGoalChart"),
    ("رسم_مؤشر_هدوء_مذاكرة_مسائي", "evening_study_calm_chart", "eveningStudyCalmChart"),
    ("رسم_ساعات_نوم_ليل_قيلولة", "night_nap_sleep_chart", "nightNapSleepChart"),
    ("منتقي_عرض_بطاقة_أفقية_هادية", "horizontal_card_width_picker", "horizontalCardWidthPicker"),
    ("منتقي_استدارة_شريط_بحث_هادي", "search_bar_radius_picker", "searchBarRadiusPicker"),
    ("منتقي_حشوة_قائمة_جانبية", "side_list_padding_picker", "sideListPaddingPicker"),
    ("منتقي_حجم_أيقونة_تنقل_رئيسي", "nav_icon_size_picker", "navIconSizePicker"),
    ("حقل_رمز_نادي_قراءة", "reading_club_code_input", "readingClubCodeInput"),
    ("حقل_عرض_مكتب_دراسة_يدوي", "study_desk_width_input", "studyDeskWidthInput"),
    ("بطاقة_حصص_سباحة_هادية", "swimming_card", "swimmingCard"),
    ("لوحة_تجهيز_حقيبة_مسبح_صباحي", "morning_pool_bag_board", "morningPoolBagBoard"),
    ("بطاقة_استئجار_خيمة_تخييم", "tent_rental_card", "tentRentalCard"),
    ("لوحة_تنظيم_رفوف_مخزن_مطبخ", "kitchen_shelves_board", "kitchenShelvesBoard"),
    ("بطاقة_دروس_كمان_مبتدئين", "violin_lessons_card", "violinLessonsCard"),
    ("لوحة_جرد_خيوط_غرز_يدوية", "hand_stitch_threads_board", "handStitchThreadsBoard"),
    ("بطاقة_ورش_نحت_خشب_هادية", "wood_carving_workshop_card", "woodCarvingWorkshopCard"),
    ("لوحة_متابعة_تدريب_إملاء_همزات", "hamza_dictation_board", "hamzaDictationBoard"),
    ("بطاقة_تأجير_استوديو_تصوير_هادي", "photo_studio_card", "photoStudioCard"),
    ("لوحة_ترتيب_طوابع_قديمة", "old_stamps_board", "oldStampsBoard"),
    ("بطاقة_رحلة_قارب_بحيرة_هادية", "lake_boat_card", "lakeBoatCard"),
    ("لوحة_تجهيز_عدة_مبيت_جبلي", "mountain_overnight_kit_board", "mountainOvernightKitBoard"),
    ("بطاقة_حجز_ملعب_تنس_أرضي", "ground_tennis_court_card", "groundTennisCourtCard"),
    ("لوحة_فحص_إطارات_دراجات", "bike_tire_board", "bikeTireBoard"),
]
WAVE_BN_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_BN_CONTAINER[_ar] = f"SahlWaveBN.{_java}"
    WAVE_BN_CONTAINER[_en] = f"SahlWaveBN.{_java}"
ANDROID_BN_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_bn(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات BN."""
    list_checks = {
        "رسم_تكلفة_صيانة_دراجة_شهرية": validate_bike_maintenance,
        "bike_maintenance_cost_chart": validate_bike_maintenance,
        "رسم_هدف_دقائق_عزف_بيانو": validate_piano_minutes,
        "piano_practice_goal_chart": validate_piano_minutes,
        "رسم_مؤشر_هدوء_مذاكرة_مسائي": validate_calm,
        "evening_study_calm_chart": validate_calm,
        "رسم_ساعات_نوم_ليل_قيلولة": validate_sleep,
        "night_nap_sleep_chart": validate_sleep,
        "لوحة_تجهيز_حقيبة_مسبح_صباحي": validate_morning_pool_bag,
        "morning_pool_bag_board": validate_morning_pool_bag,
        "لوحة_تنظيم_رفوف_مخزن_مطبخ": validate_kitchen_shelves,
        "kitchen_shelves_board": validate_kitchen_shelves,
        "لوحة_جرد_خيوط_غرز_يدوية": validate_hand_stitch_threads,
        "hand_stitch_threads_board": validate_hand_stitch_threads,
        "لوحة_متابعة_تدريب_إملاء_همزات": validate_hamza_dictation,
        "hamza_dictation_board": validate_hamza_dictation,
        "لوحة_ترتيب_طوابع_قديمة": validate_old_stamps,
        "old_stamps_board": validate_old_stamps,
        "لوحة_تجهيز_عدة_مبيت_جبلي": validate_mountain_overnight_kit,
        "mountain_overnight_kit_board": validate_mountain_overnight_kit,
        "لوحة_فحص_إطارات_دراجات": validate_bike_tire,
        "bike_tire_board": validate_bike_tire,
    }
    option_checks = {
        "منتقي_عرض_بطاقة_أفقية_هادية": lambda v: horizontal_card_width_dp(v) >= 0,
        "horizontal_card_width_picker":
            lambda v: horizontal_card_width_dp(v) >= 0,
        "منتقي_استدارة_شريط_بحث_هادي": lambda v: search_bar_radius_dp(v) >= 0,
        "search_bar_radius_picker": lambda v: search_bar_radius_dp(v) >= 0,
        "منتقي_حشوة_قائمة_جانبية": lambda v: side_list_padding_dp(v) >= 0,
        "side_list_padding_picker": lambda v: side_list_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_تنقل_رئيسي": lambda v: nav_icon_size_dp(v) >= 0,
        "nav_icon_size_picker": lambda v: nav_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_سباحة_هادية", "swimming_card"), 1,
         lambda v: v > 0, "حصص السباحة لازم تكون موجبة"),
        (("بطاقة_استئجار_خيمة_تخييم", "tent_rental_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار الخيمة لازم 1..12"),
        (("بطاقة_دروس_كمان_مبتدئين", "violin_lessons_card"), 1,
         lambda v: v > 0, "دروس الكمان لازم تكون موجبة"),
        (("بطاقة_ورش_نحت_خشب_هادية", "wood_carving_workshop_card"), 1,
         lambda v: v > 0, "ورش النحت لازم تكون موجبة"),
        (("بطاقة_تأجير_استوديو_تصوير_هادي", "photo_studio_card"), 1,
         lambda v: 1 <= v <= 30, "أشخاص استوديو التصوير لازم 1..30"),
        (("بطاقة_رحلة_قارب_بحيرة_هادية", "lake_boat_card"), 1,
         lambda v: 1 <= v <= 40, "ركاب رحلة القارب لازم 1..40"),
        (("بطاقة_حجز_ملعب_تنس_أرضي", "ground_tennis_court_card"), 1,
         lambda v: 1 <= v <= 8, "ساعات حجز التنس لازم 1..8"),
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
                if name in ("حقل_رمز_نادي_قراءة",
                            "reading_club_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_reading_club(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_نادي_قراءة رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_عرض_مكتب_دراسة_يدوي",
                            "study_desk_width_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "عرض مكتب الدراسة اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_bn_builtins(out=None, call_value=None):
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
        h = {"__uiBN": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiBN") in kinds:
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
     b_files_top) = chart("رسم_تكلفة_صيانة_دراجة_شهرية",
                        validate_bike_maintenance, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_دقائق_عزف_بيانو",
                          validate_piano_minutes, "فرق")
    (b_air, b_focus_index_value, b_air_update,
     b_focus_index_top) = chart("رسم_مؤشر_هدوء_مذاكرة_مسائي",
                         validate_calm, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_نوم_ليل_قيلولة",
                           validate_sleep, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_بطاقة_أفقية_هادية",
                                   HORIZONTAL_CARD_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_شريط_بحث_هادي",
                                 SEARCH_BAR_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_قائمة_جانبية", SIDE_LIST_PADDINGS)
    (b_reading, b_reading_value,
     b_reading_set) = option_picker("منتقي_حجم_أيقونة_تنقل_رئيسي",
                                NAV_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_workshop(a, line):
        arity(a, 1, 3, "حقل_رمز_نادي_قراءة", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_reading_club(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز نادي القراءة لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_نادي_قراءة: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_نادي_قراءة", title=title,
                      value=value, __cb=cb)

    def b_workshop_set(a, line):
        arity(a, 2, 2, "عين_رمز_نادي_قراءة", line)
        h = as_handle(a[0], ("حقل_رمز_نادي_قراءة",),
                      "عين_رمز_نادي_قراءة", line)
        raw = _text(a[1])
        value = normalize_reading_club(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز نادي القراءة لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_height(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "عرض مكتب الدراسة لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "عرض مكتب الدراسة اليدوي لازم 80..200", line)
        return _norm(v)

    def _height_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": study_desk_width_label(v),
                "باقي": study_desk_width_left(v), "مدخلة": True}

    def b_parcel(a, line):
        arity(a, 1, 3, "حقل_عرض_مكتب_دراسة_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_height(a[1], line) if len(a) > 1 else None
        show(f"[حقل_عرض_مكتب_دراسة_يدوي: {title} = "
             f"{_height_dict(v)['وصف']}]")
        return handle("حقل_عرض_مكتب_دراسة_يدوي", title=title,
                      value=v, __cb=cb)

    def b_parcel_value(a, line):
        arity(a, 1, 1, "قيمة_عرض_مكتب", line)
        h = as_handle(a[0], ("حقل_عرض_مكتب_دراسة_يدوي",),
                      "قيمة_عرض_مكتب", line)
        return _height_dict(h["value"])

    def b_parcel_set(a, line):
        arity(a, 2, 2, "عين_عرض_مكتب", line)
        h = as_handle(a[0], ("حقل_عرض_مكتب_دراسة_يدوي",),
                      "عين_عرض_مكتب", line)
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
        "لوحة_تجهيز_حقيبة_مسبح_صباحي", validate_morning_pool_bag, morning_pool_bag_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_رفوف_مخزن_مطبخ", validate_kitchen_shelves, shelves_left)
    (b_stained_glass, b_hand_stitch_threads_value, b_stained_glass_metric) = board(
        "لوحة_جرد_خيوط_غرز_يدوية", validate_hand_stitch_threads, stitch_threads_missing)
    (b_poem, b_poem_value, b_poem_metric) = board(
        "لوحة_متابعة_تدريب_إملاء_همزات", validate_hamza_dictation, hamza_dictation_left)
    (b_homelib, b_postcard_value, b_homelib_metric) = board(
        "لوحة_ترتيب_طوابع_قديمة", validate_old_stamps, stamps_left)
    (b_picnic, b_mountain_overnight_kit_value, b_picnic_metric) = board(
        "لوحة_تجهيز_عدة_مبيت_جبلي", validate_mountain_overnight_kit, mountain_overnight_kit_missing)
    (b_aircon, b_aircon_value, b_aircon_metric) = board(
        "لوحة_فحص_إطارات_دراجات", validate_bike_tire,
        tire_overdue)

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
        if kind == "بطاقة_حصص_سباحة_هادية":
            need(_num(s["دروس"]) > 0,
                 "حصص السباحة لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["دروس"]),
                 "حصص السباحة المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص السباحة ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_خيمة_تخييم":
            need(1 <= _num(s["ليالي"]) <= 12,
                 "ليالي استئجار الخيمة لازم 1..12")
            need(_num(s["سعر_ليلة"]) >= 0
                 and _num(s["خيام"]) > 0,
                 "سعر ليلة الخيمة وعدد الخيام لازم موجبين")
        elif kind == "بطاقة_دروس_كمان_مبتدئين":
            need(_num(s["حصص"]) > 0,
                 "دروس الكمان لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "دروس الكمان المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دروس الكمان ماينفعش سالباً")
        elif kind == "بطاقة_ورش_نحت_خشب_هادية":
            need(_num(s["حصص"]) > 0,
                 "ورش النحت لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش النحت المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش النحت ماينفعش سالباً")
        elif kind == "بطاقة_تأجير_استوديو_تصوير_هادي":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "أشخاص استوديو التصوير لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص استوديو التصوير ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= photo_studio_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون استوديو التصوير لازم بين صفر والإجمالي")
        elif kind == "بطاقة_رحلة_قارب_بحيرة_هادية":
            need(1 <= _num(s["ركاب"]) <= 40,
                 "ركاب رحلة القارب لازم 1..40")
            need(_num(s["سعر_راكب"]) >= 0
                 and _num(s["وجبات"]) >= 0
                 and _num(s["سعر_وجبة"]) >= 0,
                 "أسعار رحلة القارب ووجباتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_ملعب_تنس_أرضي":
            need(1 <= _num(s["ساعات"]) <= 8,
                 "ساعات حجز التنس لازم 1..8")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["ملاعب"]) > 0,
                 "سعر ساعة التنس وعدد الملاعب لازم موجبين")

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

    (b_calligraphy, b_swimming_sessions_value, b_calligraphy_act,
     b_calligraphy_metric) = card(
        "بطاقة_حصص_سباحة_هادية",
        ["دروس", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "دروس": int(_num(s["دروس"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": swimming_left(s["دروس"], s["حضر"]),
                   "سعر_حصة": swimming_price(s["سعر"],
                                              s["دروس"]),
                   "نسبة": _percent(s["حضر"], s["دروس"])},
        lambda s: swimming_left(s["دروس"], s["حضر"]),
        increment_field("حضر", "دروس"), False)
    (b_boat, b_boat_value, b_boat_act,
     b_boat_metric) = card(
        "بطاقة_استئجار_خيمة_تخييم",
        ["ليالي", "سعر_ليلة", "خيام", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ليالي": int(_num(s["ليالي"])),
                   "خيام": int(_num(s["خيام"])),
                   "إجمالي": tent_total(
                       s["ليالي"], s["سعر_ليلة"], s["خيام"]),
                   "نصيب_خيمة": tent_share(
                       s["ليالي"], s["سعر_ليلة"], s["خيام"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: tent_total(s["ليالي"], s["سعر_ليلة"],
                             s["خيام"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_دروس_كمان_مبتدئين",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": violin_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": violin_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: violin_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_pilates, b_stained_glass_value, b_pilates_act,
     b_pilates_metric) = card(
        "بطاقة_ورش_نحت_خشب_هادية",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": wood_carving_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_نحت": wood_carving_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: wood_carving_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_تأجير_استوديو_تصوير_هادي",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": photo_studio_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": photo_studio_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       photo_studio_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: photo_studio_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_sailboat, b_sailboat_value, b_sailboat_act,
     b_sailboat_metric) = card(
        "بطاقة_رحلة_قارب_بحيرة_هادية",
        ["ركاب", "سعر_راكب", "وجبات", "سعر_وجبة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ركاب": int(_num(s["ركاب"])),
                   "وجبات": int(_num(s["وجبات"])),
                   "إجمالي": lake_boat_total(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "نصيب_راكب": lake_boat_share(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: lake_boat_total(s["ركاب"], s["سعر_راكب"],
                              s["وجبات"], s["سعر_وجبة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_ground_tennis_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_ملعب_تنس_أرضي",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": ground_tennis_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_ملعب": ground_tennis_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: ground_tennis_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_تكلفة_صيانة_دراجة_شهرية"),
        (b_goal, "رسم_هدف_دقائق_عزف_بيانو"),
        (b_air, "رسم_مؤشر_هدوء_مذاكرة_مسائي"),
        (b_power, "رسم_ساعات_نوم_ليل_قيلولة"),
        (b_grid, "منتقي_عرض_بطاقة_أفقية_هادية"),
        (b_badge, "منتقي_استدارة_شريط_بحث_هادي"),
        (b_header, "منتقي_حشوة_قائمة_جانبية"),
        (b_reading, "منتقي_حجم_أيقونة_تنقل_رئيسي"),
        (b_workshop, "حقل_رمز_نادي_قراءة"),
        (b_parcel, "حقل_عرض_مكتب_دراسة_يدوي"),
        (b_calligraphy, "بطاقة_حصص_سباحة_هادية"),
        (b_tripbag, "لوحة_تجهيز_حقيبة_مسبح_صباحي"),
        (b_boat, "بطاقة_استئجار_خيمة_تخييم"),
        (b_drawers, "لوحة_تنظيم_رفوف_مخزن_مطبخ"),
        (b_pool, "بطاقة_دروس_كمان_مبتدئين"),
        (b_stained_glass, "لوحة_جرد_خيوط_غرز_يدوية"),
        (b_pilates, "بطاقة_ورش_نحت_خشب_هادية"),
        (b_poem, "لوحة_متابعة_تدريب_إملاء_همزات"),
        (b_hallcard, "بطاقة_تأجير_استوديو_تصوير_هادي"),
        (b_homelib, "لوحة_ترتيب_طوابع_قديمة"),
        (b_sailboat, "بطاقة_رحلة_قارب_بحيرة_هادية"),
        (b_picnic, "لوحة_تجهيز_عدة_مبيت_جبلي"),
        (b_studio, "بطاقة_حجز_ملعب_تنس_أرضي"),
        (b_aircon, "لوحة_فحص_إطارات_دراجات"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_تكلفة_صيانة_دراجة": b_files_value,
        "حدث_تكلفة_صيانة_دراجة": b_files_update,
        "أكبر_بند_صيانة_دراجة": b_files_top,
        "قيمة_هدف_بيانو": b_goal_value,
        "حدث_هدف_بيانو": b_goal_update,
        "أكبر_فرق_بيانو": b_goal_top,
        "قيمة_هدوء_مسائي": b_focus_index_value,
        "حدث_هدوء_مسائي": b_air_update,
        "أعلى_هدوء_مسائي": b_focus_index_top,
        "قيمة_نوم_يوم": b_power_value,
        "حدث_نوم_ليل_قيلولة": b_power_update,
        "أعلى_نوم_يوم": b_power_top,
        "قيمة_عرض_بطاقة_أفقية": b_grid_value,
        "عين_عرض_بطاقة_أفقية": b_grid_set,
        "عرض_بطاقة_أفقية_منتقي": derived(b_grid_value,
                                     horizontal_card_width_dp),
        "قيمة_استدارة_بحث": b_badge_value,
        "عين_استدارة_بحث": b_badge_set,
        "استدارة_بحث_منتقي": derived(b_badge_value, search_bar_radius_dp),
        "قيمة_حشوة_جانبية": b_header_value,
        "عين_حشوة_جانبية": b_header_set,
        "حشوة_جانبية_منتقي": derived(b_header_value, side_list_padding_dp),
        "قيمة_حجم_أيقونة_تنقل": b_reading_value,
        "عين_حجم_أيقونة_تنقل": b_reading_set,
        "حجم_أيقونة_تنقل_منتقي": derived(b_reading_value, nav_icon_size_dp),
        "قيمة_رمز_نادي_قراءة": lambda a, line: as_handle(
            a[0], ("حقل_رمز_نادي_قراءة",), "قيمة_رمز_نادي_قراءة",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_نادي_قراءة",
                                        line) else None,
        "عين_رمز_نادي_قراءة": b_workshop_set,
        "هل_رمز_نادي_قراءة_صحيح": lambda a, line: is_valid_reading_club(
            as_handle(a[0], ("حقل_رمز_نادي_قراءة",),
                      "هل_رمز_نادي_قراءة_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_نادي_قراءة_صحيح", line) else None,
        "قيمة_عرض_مكتب": b_parcel_value,
        "عين_عرض_مكتب": b_parcel_set,
        "وصف_عرض_مكتب_حقل": lambda a, line:
            b_parcel_value(a, line)["وصف"],
        "قيمة_حصص_سباحة_هادية": b_swimming_sessions_value,
        "احضر_حصة_سباحة_هادية": b_calligraphy_act,
        "باقي_سباحة_هادية_بطاقة": b_calligraphy_metric,
        "قيمة_حقيبة_مسبح_صباحي": b_tripbag_value,
        "جهز_غرض_مسبح_صباحي": add_amount(
            "لوحة_تجهيز_حقيبة_مسبح_صباحي", validate_morning_pool_bag,
            "جاهز", "عدد", "جهز_غرض_مسبح_صباحي"),
        "ناقص_حقيبة_مسبح_صباحي_لوحة": b_tripbag_metric,
        "قيمة_خيمة_تخييم": b_boat_value,
        "بدل_جاهزية_خيمة_تخييم": b_boat_act,
        "إجمالي_خيمة_تخييم_بطاقة": b_boat_metric,
        "قيمة_رفوف_مطبخ": b_drawers_value,
        "رتب_رف_مخزن_مطبخ": add_amount(
            "لوحة_تنظيم_رفوف_مخزن_مطبخ", validate_kitchen_shelves,
            "مرتبة", "رفوف", "رتب_رف_مخزن_مطبخ"),
        "باقي_رفوف_مطبخ_لوحة": b_drawers_metric,
        "قيمة_دروس_كمان": b_pool_value,
        "احضر_درس_كمان": b_pool_act,
        "باقي_دروس_كمان_بطاقة": b_pool_metric,
        "قيمة_خيوط_غرز_يدوية": b_hand_stitch_threads_value,
        "وفر_خيط_غرز_يدوي": add_amount(
            "لوحة_جرد_خيوط_غرز_يدوية", validate_hand_stitch_threads,
            "متوفر", "عدد", "وفر_خيط_غرز_يدوي"),
        "ناقص_خيوط_غرز_يدوية_لوحة": b_stained_glass_metric,
        "قيمة_ورش_نحت": b_stained_glass_value,
        "احضر_ورشة_نحت": b_pilates_act,
        "باقي_ورش_نحت_بطاقة": b_pilates_metric,
        "قيمة_تدريب_إملاء_همزات": b_poem_value,
        "تقدم_كلمة_إملاء_همزات": add_amount(
            "لوحة_متابعة_تدريب_إملاء_همزات", validate_hamza_dictation,
            "أتقنت", "كلمات", "تقدم_كلمة_إملاء_همزات"),
        "باقي_كلمات_إملاء_همزات_لوحة": b_poem_metric,
        "قيمة_استوديو_تصوير": b_hallcard_value,
        "بدل_تأكيد_استوديو_تصوير": b_hallcard_act,
        "باقي_استوديو_تصوير_بطاقة": b_hallcard_metric,
        "قيمة_طوابع_قديمة": b_postcard_value,
        "رتب_طابع_قديم": add_amount(
            "لوحة_ترتيب_طوابع_قديمة", validate_old_stamps,
            "مرتبة", "طوابع", "رتب_طابع_قديم"),
        "باقي_طوابع_لوحة": b_homelib_metric,
        "قيمة_قارب_بحيرة": b_sailboat_value,
        "بدل_جاهزية_قارب_بحيرة": b_sailboat_act,
        "إجمالي_قارب_بحيرة_بطاقة": b_sailboat_metric,
        "قيمة_عدة_مبيت_جبلي": b_mountain_overnight_kit_value,
        "جهز_غرض_مبيت_جبلي": add_amount(
            "لوحة_تجهيز_عدة_مبيت_جبلي", validate_mountain_overnight_kit,
            "جاهز", "عدد", "جهز_غرض_مبيت_جبلي"),
        "ناقص_عدة_مبيت_جبلي_لوحة": b_picnic_metric,
        "قيمة_ملعب_تنس_أرضي": b_ground_tennis_value,
        "بدل_تأكيد_تنس_أرضي": b_studio_act,
        "إجمالي_تنس_أرضي_بطاقة": b_studio_metric,
        "قيمة_لوحة_إطارات": b_aircon_value,
        "بدل_تم_فحص_إطار": toggle_done(
            "لوحة_فحص_إطارات_دراجات", validate_bike_tire, True),
        "متأخرات_فحص_إطارات_لوحة": b_aircon_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_تكلفة_صيانة_دراجة", bike_maintenance_total, 1),
        ("حصة_بند_صيانة_دراجة", bike_maintenance_share, 2),
        ("وصف_بند_صيانة_دراجة", bike_maintenance_label, 2),
        ("فرق_دقائق_بيانو", piano_minutes_diff, 2),
        ("نسبة_انحراف_بيانو", piano_minutes_percent, 2),
        ("اتجاه_انحراف_بيانو", piano_minutes_direction, 2),
        ("تغير_هدوء_مسائي", evening_calm_gain, 2),
        ("مستوى_هدوء_مذاكرة_مساء", evening_calm_level, 1),
        ("متوسط_هدوء_مسائي", evening_calm_average, 1),
        ("مجموع_نوم_يوم", sleep_day_total, 2),
        ("حصة_ليل_نوم", sleep_night_share, 2),
        ("حالة_نوم_يوم", sleep_day_state, 2),
        ("عرض_بطاقة_أفقية_قيمة", horizontal_card_width_dp, 1),
        ("استدارة_بحث_قيمة", search_bar_radius_dp, 1),
        ("حشوة_جانبية_قيمة", side_list_padding_dp, 1),
        ("حجم_أيقونة_تنقل_قيمة", nav_icon_size_dp, 1),
        ("نظف_رمز_نادي_قراءة", normalize_reading_club, 1),
        ("هل_رمز_نادي_قراءة_شكلي", is_valid_reading_club, 1),
        ("رقم_رمز_نادي_قراءة", reading_club_number, 1),
        ("وصف_عرض_مكتب_يدوي", study_desk_width_label, 1),
        ("باقي_عن_مرجع_مكتب_دراسة", study_desk_width_left, 1),
        ("حصص_سباحة_هادية_باقية", swimming_left, 2),
        ("سعر_حصة_سباحة_هادية", swimming_price, 2),
        ("أغراض_مسبح_صباحي_ناقصة", morning_pool_bag_missing, 1),
        ("نسبة_تجهيز_حقيبة_مسبح_صباحي", morning_pool_bag_percent_calc, 1),
        ("إجمالي_استئجار_خيمة_تخييم", tent_total, 3),
        ("نصيب_خيمة_تخييم", tent_share, 3),
        ("رفوف_مطبخ_باقية", shelves_left, 1),
        ("نسبة_ترتيب_رفوف_مطبخ", shelves_percent, 1),
        ("دروس_كمان_باقية", violin_left, 2),
        ("سعر_درس_كمان", violin_price, 2),
        ("خيوط_غرز_يدوية_ناقصة", stitch_threads_missing, 1),
        ("نسبة_توفر_خيوط_غرز", stitch_threads_percent, 1),
        ("ورش_نحت_باقية", wood_carving_left, 2),
        ("سعر_ورشة_نحت", wood_carving_price, 2),
        ("كلمات_إملاء_همزات_باقية", hamza_dictation_left, 1),
        ("نسبة_تدريب_إملاء_همزات", hamza_dictation_percent, 1),
        ("إجمالي_استوديو_تصوير_هادي", photo_studio_total, 2),
        ("باقي_حساب_استوديو_تصوير", photo_studio_balance, 3),
        ("طوابع_قديمة_باقية", stamps_left, 1),
        ("نسبة_ترتيب_طوابع", stamps_percent, 1),
        ("إجمالي_قارب_بحيرة_وجبات", lake_boat_total, 4),
        ("نصيب_راكب_بحيرة", lake_boat_share, 4),
        ("أغراض_مبيت_جبلي_ناقصة", mountain_overnight_kit_missing, 1),
        ("نسبة_تجهيز_مبيت_جبلي", mountain_overnight_kit_percent, 1),
        ("إجمالي_حجز_تنس_أرضي", ground_tennis_total, 3),
        ("نصيب_ملعب_تنس_أرضي", ground_tennis_share, 3),
        ("فحوص_إطارات_متأخرة", tire_overdue, 1),
        ("أقرب_فحص_إطار", tire_next, 1),
        ("مكونات_أندرويد_بي_إن",
         lambda: list(ANDROID_BN_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
