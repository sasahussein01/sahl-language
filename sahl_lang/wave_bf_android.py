"""موجة BF — أندرويد وتصميم: نفقات مقهى أسبوعية بحصة
وتراكمي وخطة مراجعة دروس شهرية بفرق ونسبة انحراف
ومؤشر هدوء مسائي بمستوى وتغير عن أول مساء وتمارين
صباحاً ومساءً بالدقائق (Canvas)، منتقيات ارتفاع شريط
بحث وسمك خط فاصل قائمة ومسافة بطاقات أفقية وحجم
أيقونة زر دائري، حقلا رمز استوديو تصميم شكلي وارتفاع
مكتب يدوي، وبطاقات ولوحات زجاجية (تايكوندو/خيمة
شاطئ/بيانو/قاعة محاضرات/يخت نهري/اسكواش/نجارة/
حقيبة سباحة/أرفف مطبخ/خيوط تطريز/إملاء/أقراص
موسيقى/عدة تصوير خارجي/طفايات حريق).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveBF.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
تايكوندو ولا دروس بيانو ولا تأجير خيمة أو قاعة ولا رحلة
يخت ولا حجز اسكواش ولا ورش نجارة ولا فحص طفايات
حقيقي، ومؤشر الهدوء ودقائق التمارين أرقام معطاة مش
قياس حالة نفسية ولا تتبع لياقة. المنتقيات قيم dp معلنة
تطبقها على مكوناتك، ورمز الاستوديو تنسيق شكلي AB1234
مش حجز ولا تحقق من جهة، ووصف ارتفاع المكتب من رقم
مدخل يدوياً بالسنتيمتر ومرجع معلن 75 سم للمقارنة بس،
مش توصية أرجونومية. الزجاج تدرج شفاف بلمعة وحدود، والضبابية
الخلفية الحقيقية في زجاج_سائل (موجة 13) على API 31+.
لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي؛
الإثبات بناء APK واختبارات مفسر وتطابق Java على JVM فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_BF_ARITY", "WAVE_BF_CONTAINER", "check_wave_bf",
           "make_wave_bf_builtins", "cafe_spending_total",
           "cafe_share", "cafe_spending_label", "lesson_review_diff",
           "lesson_review_percent", "lesson_review_direction", "calm_gain",
           "calm_level", "calm_average",
           "exercise_day_total", "exercise_morning_share", "exercise_day_state",
           "search_bar_height_dp", "divider_thickness_dp",
           "card_row_gap_dp", "round_button_icon_dp", "normalize_studio",
           "is_valid_studio", "studio_number", "desk_height_label",
           "desk_height_left", "taekwondo_left", "taekwondo_price",
           "swim_missing", "swim_percent", "tent_total",
           "tent_share", "shelf_left", "shelf_percent",
           "piano_left", "piano_price",
           "embroidery_missing", "embroidery_percent", "carpentry_left",
           "carpentry_price", "dictation_left", "dictation_percent",
           "lecture_hall_total", "lecture_hall_balance", "disc_left",
           "disc_percent", "yacht_total", "yacht_share",
           "photo_kit_missing", "photo_kit_percent", "squash_total", "squash_share", "extinguisher_overdue", "extinguisher_next",
           "validate_cafe_spending", "validate_lesson_review",
           "validate_calm", "validate_exercise",
           "validate_swim_bag", "validate_kitchen_shelf",
           "validate_embroidery", "validate_dictation",
           "validate_music_disc", "validate_photo_kit",
           "validate_fire_extinguisher", "ANDROID_BF_COMPONENTS",
           "SEARCH_BAR_HEIGHTS", "DIVIDER_THICKNESSES",
           "CARD_ROW_GAPS", "ROUND_BUTTON_ICON_SIZES"]

SEARCH_BAR_HEIGHTS = [("مدمجة", 48), ("متوازنة", 56),
                      ("مريحة", 64), ("واسعة", 72)]
DIVIDER_THICKNESSES = [("رفيع", 1), ("متوازن", 2),
                   ("سميك", 3), ("أسمك", 4)]
CARD_ROW_GAPS = [("مدمجة", 8), ("متوازنة", 12),
                 ("مريحة", 16), ("واسعة", 20)]
ROUND_BUTTON_ICON_SIZES = [("صغيرة", 20), ("متوازنة", 24),
                    ("كبيرة", 28), ("ضخمة", 32)]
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
def cafe_spending_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def cafe_share(count, total):
    """حصة بند مقهى من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def cafe_spending_label(count, total):
    share = cafe_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def lesson_review_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def lesson_review_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def lesson_review_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def calm_gain(first, current):
    """تحسن مؤشر الهدوء عن أول مساء بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def calm_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def calm_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def exercise_day_total(morning, evening):
    return _round1(max(0.0, _num(morning))
                   + max(0.0, _num(evening)))


def exercise_morning_share(morning, evening):
    total = exercise_day_total(morning, evening)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(morning)) / total * 100)


def exercise_day_state(morning, evening):
    total = exercise_day_total(morning, evening)
    if total >= 90:
        return "مرتفع"
    if total >= 60:
        return "متوسط مرتفع"
    if total >= 30:
        return "متوازن"
    return "منخفض"


def search_bar_height_dp(name):
    return _table(SEARCH_BAR_HEIGHTS, name)


def divider_thickness_dp(name):
    return _table(DIVIDER_THICKNESSES, name)


def card_row_gap_dp(name):
    return _table(CARD_ROW_GAPS, name)


def round_button_icon_dp(name):
    return _table(ROUND_BUTTON_ICON_SIZES, name)


def normalize_studio(value):
    """رمز استوديو شكلي AB1234؛ مش حجز ولا تحقق من جهة."""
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


def is_valid_studio(value):
    return normalize_studio(value) != ""


def studio_number(value):
    code = normalize_studio(value)
    return int(code[2:]) if code else -1


def desk_height_label(centimeters):
    """وصف ارتفاع مكتب مدخل يدوياً بالسنتيمتر؛ مش توصية أرجونومية."""
    v = _num(centimeters)
    if v < 50 or v > 140:
        return "غير محسوبة"
    if v <= 65:
        return "منخفض"
    if v <= 85:
        return "متوازن"
    if v <= 110:
        return "مرتفع"
    return "مرتفع جداً"


def desk_height_left(centimeters):
    """الباقي عن مرجع معلن 75 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(75 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def taekwondo_left(total, attended):
    return _session_left(total, attended)


def taekwondo_price(total_price, total):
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


def piano_left(total, attended):
    return _session_left(total, attended)


def piano_price(total_price, total):
    return _session_price(total_price, total)


def carpentry_left(total, used):
    return _session_left(total, used)


def carpentry_price(total_price, total):
    return _session_price(total_price, total)


def lecture_hall_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def lecture_hall_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, lecture_hall_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def yacht_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def yacht_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(yacht_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def squash_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def squash_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(squash_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def swim_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def swim_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def shelf_left(items):
    return _left_percent(items, "أرفف", "مرتبة", "shelves", "sorted")[0]


def shelf_percent(items):
    return _left_percent(items, "أرفف", "مرتبة", "shelves", "sorted")[1]


def embroidery_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def embroidery_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def dictation_left(items):
    return _left_percent(items, "كلمات", "أتقنت",
                         "words", "mastered")[0]


def dictation_percent(items):
    return _left_percent(items, "كلمات", "أتقنت",
                         "words", "mastered")[1]


def disc_left(items):
    return _left_percent(items, "أقراص", "مرتبة", "discs", "sorted")[0]


def disc_percent(items):
    return _left_percent(items, "أقراص", "مرتبة", "discs", "sorted")[1]


def photo_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def photo_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def extinguisher_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def extinguisher_next(items):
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


def validate_cafe_spending(value, line=None):
    words = _named(value, 2, 12, "رسم_نفقات_مقهى_أسبوعية", line,
                  [("مبلغ", "amount", 0)])
    total = cafe_spending_total(words)
    if total <= 0:
        raise SahlError(
            "نفقات المقهى لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": cafe_share(count, total),
                    "تراكمي": cafe_share(cumulative, total),
                    "وصف": cafe_spending_label(count, total)})
    return out


def validate_lesson_review(value, line=None):
    words = _named(value, 1, 10, "رسم_خطة_مراجعة_دروس_شهرية", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم خطة المراجعة وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر مراجعة الدروس لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": lesson_review_diff(goal, done),
                    "نسبة_انحراف": lesson_review_percent(
                        goal, done),
                    "اتجاه": lesson_review_direction(
                        goal, done)})
    return out


def validate_calm(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_هدوء_مسائي", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الهدوء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": calm_gain(first, index),
                    "مستوى": calm_level(index)})
    return out


def validate_exercise(value, line=None):
    words = _named(value, 1, 10, "رسم_تمارين_صباح_مساء_دقائق", line,
                  [("صباح", "morning", 0),
                   ("مساء", "evening", 0)])
    out = []
    for r in words:
        morning, evening = _num(r["صباح"]), _num(r["مساء"])
        if morning < 0 or evening < 0:
            raise SahlError(
                "دقائق تمارين الصباح والمساء ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "صباح": _norm(morning),
                    "مساء": _norm(evening),
                    "مجموع": exercise_day_total(morning, evening),
                    "حصة_صباح": exercise_morning_share(
                        morning, evening),
                    "حالة": exercise_day_state(morning, evening)})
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


def validate_swim_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_سباحة", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض السباحة لازم موجب والجاهز بين صفر والعدد")


def validate_kitchen_shelf(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_أرفف_مطبخ", "أرفف", "مرتبة",
        "shelves", "sorted", 6,
        "أرفف المطبخ لازم موجبة والمرتبة بين صفر وعددها")


def validate_embroidery(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_خيوط_تطريز", "عدد", "متوفر",
        "count", "available", 10,
        "عدد خيوط التطريز لازم موجب والمتوفر بين صفر والعدد")


def validate_dictation(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_تدريب_إملاء", "كلمات", "أتقنت",
        "words", "mastered", 24,
        "كلمات الإملاء لازم موجبة والمتقنة بين صفر وعددها")


def validate_music_disc(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_أقراص_موسيقى", "أقراص", "مرتبة",
        "discs", "sorted", 20,
        "أقراص الموسيقى لازم موجبة والمرتبة بين صفر وعددها")


def validate_photo_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تصوير_خارجي", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض التصوير لازم موجب والجاهز بين صفر والعدد")


def validate_fire_extinguisher(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_طفايات_حريق", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص الطفايات لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_نفقات_مقهى", "cafe_spending_value", "cafeSpendingValue", 1, 1),
    ("حدث_نفقات_مقهى", "update_cafe_spending", "updateCafeSpending", 2, 2),
    ("أكبر_بند_مقهى", "cafe_spending_biggest", "cafeSpendingBiggest", 1, 1),
    ("قيمة_مراجعة_دروس", "lesson_review_value", "lessonReviewValue", 1, 1),
    ("حدث_مراجعة_دروس", "update_lesson_review", "updateLessonReview", 2, 2),
    ("أكبر_فرق_مراجعة", "lesson_review_best", "lessonReviewBest", 1, 1),
    ("قيمة_مؤشر_هدوء", "evening_calm_value", "eveningCalmValue", 1, 1),
    ("حدث_مؤشر_هدوء", "update_evening_calm", "updateEveningCalm", 2, 2),
    ("أعلى_مؤشر_هدوء", "evening_calm_top", "eveningCalmTop", 1, 1),
    ("قيمة_تمارين_يوم", "exercise_minutes_value", "exerciseMinutesValue", 1, 1),
    ("حدث_تمارين_يوم", "update_exercise_minutes", "updateExerciseMinutes", 2, 2),
    ("أعلى_تمارين_يوم", "exercise_peak_day", "exercisePeakDay", 1, 1),
    ("قيمة_ارتفاع_بحث", "search_bar_height_value", "searchBarHeightValue", 1, 1),
    ("عين_ارتفاع_بحث", "set_search_bar_height", "setSearchBarHeight", 2, 2),
    ("ارتفاع_بحث_منتقي", "search_bar_height_of", "searchBarHeightOf", 1, 1),
    ("قيمة_سمك_فاصل", "divider_thickness_value", "dividerThicknessValue", 1, 1),
    ("عين_سمك_فاصل", "set_divider_thickness", "setDividerThickness", 2, 2),
    ("سمك_فاصل_منتقي", "divider_thickness_of", "dividerThicknessOf", 1, 1),
    ("قيمة_مسافة_بطاقات", "card_row_gap_value", "cardRowGapValue", 1, 1),
    ("عين_مسافة_بطاقات", "set_card_row_gap", "setCardRowGap", 2, 2),
    ("مسافة_بطاقات_منتقي", "card_row_gap_of", "cardRowGapOf", 1, 1),
    ("قيمة_أيقونة_زر", "round_button_icon_value", "roundButtonIconValue", 1, 1),
    ("عين_أيقونة_زر", "set_round_button_icon", "setRoundButtonIcon", 2, 2),
    ("حجم_أيقونة_زر_منتقي", "round_button_icon_of", "roundButtonIconOf", 1, 1),
    ("قيمة_رمز_استوديو", "design_studio_code_value", "designStudioCodeValue", 1, 1),
    ("عين_رمز_استوديو", "set_design_studio_code", "setDesignStudioCode", 2, 2),
    ("هل_رمز_استوديو_صحيح", "design_studio_code_valid", "designStudioCodeValid", 1, 1),
    ("قيمة_ارتفاع_مكتب", "desk_height_value", "deskHeightValue", 1, 1),
    ("عين_ارتفاع_مكتب", "set_desk_height", "setDeskHeight", 2, 2),
    ("وصف_ارتفاع_مكتب_حقل", "desk_height_label_of", "deskHeightLabelOf", 1, 1),
    ("قيمة_حصص_تايكوندو", "taekwondo_value", "taekwondoValue", 1, 1),
    ("احضر_حصة_تايكوندو", "attend_taekwondo", "attendTaekwondo", 1, 1),
    ("باقي_حصص_تايكوندو_بطاقة", "taekwondo_left_of", "taekwondoLeftOf", 1, 1),
    ("قيمة_حقيبة_سباحة", "swim_bag_value", "swimBagValue", 1, 1),
    ("جهز_غرض_سباحة", "prepare_swim_item", "prepareSwimItem", 2, 3),
    ("ناقص_حقيبة_سباحة_لوحة", "swim_bag_missing_of", "swimBagMissingOf", 1, 1),
    ("قيمة_خيمة_شاطئ", "beach_tent_value", "beachTentValue", 1, 1),
    ("بدل_جاهزية_خيمة", "toggle_beach_tent_ready", "toggleBeachTentReady", 1, 1),
    ("إجمالي_خيمة_بطاقة", "beach_tent_total_of", "beachTentTotalOf", 1, 1),
    ("قيمة_أرفف_مطبخ", "kitchen_shelf_value", "kitchenShelfValue", 1, 1),
    ("رتب_رف_مطبخ", "sort_kitchen_shelf", "sortKitchenShelf", 2, 3),
    ("باقي_أرفف_لوحة", "kitchen_shelf_left_of", "kitchenShelfLeftOf", 1, 1),
    ("قيمة_دروس_بيانو", "piano_value", "pianoValue", 1, 1),
    ("احضر_درس_بيانو", "attend_piano_lesson", "attendPianoLesson", 1, 1),
    ("باقي_دروس_بيانو_بطاقة", "piano_left_of", "pianoLeftOf", 1, 1),
    ("قيمة_خيوط_تطريز", "embroidery_value", "embroideryValue", 1, 1),
    ("وفر_خيط_تطريز", "stock_embroidery_thread", "stockEmbroideryThread", 2, 3),
    ("ناقص_خيوط_تطريز_لوحة", "embroidery_missing_of", "embroideryMissingOf", 1, 1),
    ("قيمة_ورش_نجارة", "carpentry_workshop_value", "carpentryValue", 1, 1),
    ("احضر_ورشة_نجارة", "attend_carpentry_workshop", "attendCarpentryWorkshop", 1, 1),
    ("باقي_ورش_نجارة_بطاقة", "carpentry_left_of", "carpentryLeftOf", 1, 1),
    ("قيمة_تدريب_إملاء", "dictation_value", "dictationValue", 1, 1),
    ("تقدم_كلمة_إملاء", "advance_dictation_word", "advanceDictationWord", 2, 3),
    ("باقي_كلمات_إملاء_لوحة", "dictation_left_of", "dictationLeftOf", 1, 1),
    ("قيمة_قاعة_محاضرات", "lecture_hall_value", "lectureHallValue", 1, 1),
    ("بدل_تأكيد_قاعة_محاضرات", "toggle_lecture_hall_confirm", "toggleLectureHallConfirm", 1, 1),
    ("باقي_قاعة_محاضرات_بطاقة", "lecture_hall_balance_of", "lectureHallBalanceOf", 1, 1),
    ("قيمة_أقراص_موسيقى", "music_disc_value", "musicDiscValue", 1, 1),
    ("رتب_قرص_موسيقى", "sort_music_disc", "sortMusicDisc", 2, 3),
    ("باقي_أقراص_لوحة", "music_disc_left_of", "musicDiscLeftOf", 1, 1),
    ("قيمة_رحلة_يخت", "river_yacht_value", "riverYachtValue", 1, 1),
    ("بدل_جاهزية_يخت", "toggle_yacht_ready", "toggleYachtReady", 1, 1),
    ("إجمالي_رحلة_يخت_بطاقة", "river_yacht_total_of", "riverYachtTotalOf", 1, 1),
    ("قيمة_عدة_تصوير", "photo_kit_value", "photoKitValue", 1, 1),
    ("جهز_غرض_تصوير", "prepare_photo_item", "preparePhotoItem", 2, 3),
    ("ناقص_عدة_تصوير_لوحة", "photo_kit_missing_of", "photoKitMissingOf", 1, 1),
    ("قيمة_ملعب_اسكواش", "squash_value", "squashValue", 1, 1),
    ("بدل_تأكيد_اسكواش", "toggle_squash_confirm", "toggleSquashConfirm", 1, 1),
    ("إجمالي_اسكواش_بطاقة", "squash_total_of", "squashTotalOf", 1, 1),
    ("قيمة_لوحة_طفايات", "fire_extinguisher_value", "fireExtinguisherValue", 1, 1),
    ("بدل_تم_فحص_طفاية", "toggle_fire_extinguisher_done", "toggleFireExtinguisherDone", 2, 2),
    ("متأخرات_فحص_طفايات_لوحة", "fire_extinguisher_overdue_of", "fireExtinguisherOverdueOf", 1, 1),
    ("إجمالي_نفقات_مقهى", "cafe_spending_total", "cafeSpendingTotal", 1, 1),
    ("حصة_بند_مقهى", "cafe_share", "cafeShare", 2, 2),
    ("وصف_بند_مقهى", "cafe_spending_label", "cafeSpendingLabel", 2, 2),
    ("فرق_مراجعة_دروس", "lesson_review_diff", "lessonReviewDiff", 2, 2),
    ("نسبة_انحراف_مراجعة", "lesson_review_percent", "lessonReviewPercent", 2, 2),
    ("اتجاه_انحراف_مراجعة", "lesson_review_direction", "lessonReviewDirection", 2, 2),
    ("تغير_مؤشر_هدوء", "calm_gain", "calmGain", 2, 2),
    ("مستوى_هدوء_مساء", "calm_level", "calmLevel", 1, 1),
    ("متوسط_مؤشر_هدوء", "calm_average", "calmAverage", 1, 1),
    ("مجموع_دقائق_تمارين", "exercise_day_total", "exerciseDayTotal", 2, 2),
    ("حصة_صباح_تمارين", "exercise_morning_share", "exerciseMorningShare", 2, 2),
    ("حالة_تمارين_يوم", "exercise_day_state", "exerciseDayState", 2, 2),
    ("ارتفاع_بحث_قيمة", "search_bar_height_dp", "searchBarHeightDp", 1, 1),
    ("سمك_فاصل_قيمة", "divider_thickness_dp", "dividerThicknessDp", 1, 1),
    ("مسافة_بطاقات_قيمة", "card_row_gap_dp", "cardRowGapDp", 1, 1),
    ("حجم_أيقونة_زر_قيمة", "round_button_icon_dp", "roundButtonIconDp", 1, 1),
    ("نظف_رمز_استوديو", "normalize_design_studio_code", "normalizeDesignStudioCode", 1, 1),
    ("هل_رمز_استوديو_شكلي", "is_valid_design_studio_code", "isValidDesignStudioCode", 1, 1),
    ("رقم_رمز_استوديو", "design_studio_code_number", "designStudioCodeNumber", 1, 1),
    ("وصف_ارتفاع_مكتب_يدوي", "desk_height_label", "deskHeightLabel", 1, 1),
    ("باقي_عن_مرجع_مكتب", "desk_height_left", "deskHeightLeft", 1, 1),
    ("حصص_تايكوندو_باقية", "taekwondo_sessions_left", "taekwondoSessionsLeft", 2, 2),
    ("سعر_حصة_تايكوندو", "taekwondo_session_price", "taekwondoSessionPrice", 2, 2),
    ("أغراض_سباحة_ناقصة", "swim_items_missing", "swimItemsMissing", 1, 1),
    ("نسبة_تجهيز_حقيبة_سباحة", "swim_bag_percent", "swimBagPercent", 1, 1),
    ("إجمالي_استئجار_خيمة", "beach_tent_total", "beachTentTotal", 3, 3),
    ("نصيب_خيمة_شاطئ", "beach_tent_share", "beachTentShare", 3, 3),
    ("أرفف_مطبخ_باقية", "kitchen_shelves_left", "kitchenShelvesLeft", 1, 1),
    ("نسبة_ترتيب_أرفف", "kitchen_shelf_percent", "kitchenShelfPercent", 1, 1),
    ("دروس_بيانو_باقية", "piano_left", "pianoLeft", 2, 2),
    ("سعر_درس_بيانو", "piano_price", "pianoPrice", 2, 2),
    ("خيوط_تطريز_ناقصة", "embroidery_threads_missing", "embroideryThreadsMissing", 1, 1),
    ("نسبة_توفر_تطريز", "embroidery_stock_percent", "embroideryStockPercent", 1, 1),
    ("ورش_نجارة_باقية", "carpentry_workshops_left", "carpentryWorkshopsLeft", 2, 2),
    ("سعر_ورشة_نجارة", "carpentry_workshop_price", "carpentryWorkshopPrice", 2, 2),
    ("كلمات_إملاء_باقية", "dictation_words_left", "dictationWordsLeft", 1, 1),
    ("نسبة_تدريب_إملاء", "dictation_percent", "dictationPercent", 1, 1),
    ("إجمالي_قاعة_محاضرات", "lecture_hall_total", "lectureHallTotal", 2, 2),
    ("باقي_حساب_محاضرات", "lecture_hall_balance", "lectureHallBalance", 3, 3),
    ("أقراص_موسيقى_باقية", "music_discs_left", "musicDiscsLeft", 1, 1),
    ("نسبة_ترتيب_أقراص", "music_disc_percent", "musicDiscPercent", 1, 1),
    ("إجمالي_رحلة_يخت_وجبات", "river_yacht_total", "riverYachtTotal", 4, 4),
    ("نصيب_راكب_يخت", "yacht_passenger_share", "yachtPassengerShare", 4, 4),
    ("أغراض_تصوير_ناقصة", "photo_items_missing", "photoItemsMissing", 1, 1),
    ("نسبة_تجهيز_تصوير", "photo_kit_percent", "photoKitPercent", 1, 1),
    ("إجمالي_حجز_اسكواش", "squash_total", "squashTotal", 3, 3),
    ("نصيب_ملعب_اسكواش", "squash_share", "squashShare", 3, 3),
    ("فحوص_طفايات_متأخرة", "fire_extinguishers_overdue", "fireExtinguishersOverdue", 1, 1),
    ("أقرب_فحص_طفاية", "fire_extinguisher_next", "fireExtinguisherNext", 1, 1),
    ("مكونات_أندرويد_بي_إف", "android_bf_components", "androidBfComponents", 0, 0),
]
WAVE_BF_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_BF_ARITY[_ar] = (_lo, _hi, f"SahlWaveBF.{_java}")
    WAVE_BF_ARITY[_en] = (_lo, _hi, f"SahlWaveBF.{_java}")

_CONTAINER_SPECS = [
    ("رسم_نفقات_مقهى_أسبوعية", "cafe_spending_chart", "cafeSpendingChart"),
    ("رسم_خطة_مراجعة_دروس_شهرية", "lesson_review_chart", "lessonReviewChart"),
    ("رسم_مؤشر_هدوء_مسائي", "evening_calm_chart", "eveningCalmChart"),
    ("رسم_تمارين_صباح_مساء_دقائق", "exercise_minutes_chart", "exerciseMinutesChart"),
    ("منتقي_ارتفاع_شريط_بحث", "search_bar_height_picker", "searchBarHeightPicker"),
    ("منتقي_سمك_خط_فاصل_قائمة", "divider_thickness_picker", "dividerThicknessPicker"),
    ("منتقي_مسافة_بطاقات_أفقية", "card_row_gap_picker", "cardRowGapPicker"),
    ("منتقي_حجم_أيقونة_زر_دائري", "round_button_icon_picker", "roundButtonIconPicker"),
    ("حقل_رمز_استوديو_تصميم", "design_studio_code_input", "designStudioCodeInput"),
    ("حقل_ارتفاع_مكتب_يدوي", "desk_height_input", "deskHeightInput"),
    ("بطاقة_حصص_تايكوندو_هادية", "taekwondo_card", "taekwondoCard"),
    ("لوحة_تجهيز_حقيبة_سباحة", "swim_bag_board", "swimBagBoard"),
    ("بطاقة_استئجار_خيمة_شاطئ", "beach_tent_card", "beachTentCard"),
    ("لوحة_تنظيم_أرفف_مطبخ", "kitchen_shelf_board", "kitchenShelfBoard"),
    ("بطاقة_دروس_بيانو_أطفال", "piano_lessons_card", "pianoLessonsCard"),
    ("لوحة_جرد_خيوط_تطريز", "embroidery_thread_board", "embroideryThreadBoard"),
    ("بطاقة_ورش_نجارة_هادية", "carpentry_workshop_card", "carpentryWorkshopCard"),
    ("لوحة_متابعة_تدريب_إملاء", "dictation_board", "dictationBoard"),
    ("بطاقة_تأجير_قاعة_محاضرات_صغيرة", "lecture_hall_card", "lectureHallCard"),
    ("لوحة_ترتيب_أقراص_موسيقى", "music_disc_board", "musicDiscBoard"),
    ("بطاقة_رحلة_يخت_نهري", "river_yacht_card", "riverYachtCard"),
    ("لوحة_تجهيز_عدة_تصوير_خارجي", "outdoor_photo_kit_board", "outdoorPhotoKitBoard"),
    ("بطاقة_حجز_ملعب_اسكواش", "squash_court_card", "squashCourtCard"),
    ("لوحة_فحص_طفايات_حريق", "fire_extinguisher_board", "fireExtinguisherBoard"),
]
WAVE_BF_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_BF_CONTAINER[_ar] = f"SahlWaveBF.{_java}"
    WAVE_BF_CONTAINER[_en] = f"SahlWaveBF.{_java}"
ANDROID_BF_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_bf(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات BF."""
    list_checks = {
        "رسم_نفقات_مقهى_أسبوعية": validate_cafe_spending,
        "cafe_spending_chart": validate_cafe_spending,
        "رسم_خطة_مراجعة_دروس_شهرية": validate_lesson_review,
        "lesson_review_chart": validate_lesson_review,
        "رسم_مؤشر_هدوء_مسائي": validate_calm,
        "evening_calm_chart": validate_calm,
        "رسم_تمارين_صباح_مساء_دقائق": validate_exercise,
        "exercise_minutes_chart": validate_exercise,
        "لوحة_تجهيز_حقيبة_سباحة": validate_swim_bag,
        "swim_bag_board": validate_swim_bag,
        "لوحة_تنظيم_أرفف_مطبخ": validate_kitchen_shelf,
        "kitchen_shelf_board": validate_kitchen_shelf,
        "لوحة_جرد_خيوط_تطريز": validate_embroidery,
        "embroidery_thread_board": validate_embroidery,
        "لوحة_متابعة_تدريب_إملاء": validate_dictation,
        "dictation_board": validate_dictation,
        "لوحة_ترتيب_أقراص_موسيقى": validate_music_disc,
        "music_disc_board": validate_music_disc,
        "لوحة_تجهيز_عدة_تصوير_خارجي": validate_photo_kit,
        "outdoor_photo_kit_board": validate_photo_kit,
        "لوحة_فحص_طفايات_حريق": validate_fire_extinguisher,
        "fire_extinguisher_board": validate_fire_extinguisher,
    }
    option_checks = {
        "منتقي_ارتفاع_شريط_بحث": lambda v: search_bar_height_dp(v) >= 0,
        "search_bar_height_picker":
            lambda v: search_bar_height_dp(v) >= 0,
        "منتقي_سمك_خط_فاصل_قائمة": lambda v: divider_thickness_dp(v) >= 0,
        "divider_thickness_picker": lambda v: divider_thickness_dp(v) >= 0,
        "منتقي_مسافة_بطاقات_أفقية": lambda v: card_row_gap_dp(v) >= 0,
        "card_row_gap_picker": lambda v: card_row_gap_dp(v) >= 0,
        "منتقي_حجم_أيقونة_زر_دائري": lambda v: round_button_icon_dp(v) >= 0,
        "round_button_icon_picker": lambda v: round_button_icon_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_تايكوندو_هادية", "taekwondo_card"), 1,
         lambda v: v > 0, "حصص التايكوندو لازم تكون موجبة"),
        (("بطاقة_استئجار_خيمة_شاطئ", "beach_tent_card"), 1,
         lambda v: 1 <= v <= 24, "ساعات استئجار الخيمة لازم 1..24"),
        (("بطاقة_دروس_بيانو_أطفال", "piano_lessons_card"), 1,
         lambda v: v > 0, "دروس البيانو لازم تكون موجبة"),
        (("بطاقة_ورش_نجارة_هادية", "carpentry_workshop_card"), 1,
         lambda v: v > 0, "ورش النجارة لازم تكون موجبة"),
        (("بطاقة_تأجير_قاعة_محاضرات_صغيرة", "lecture_hall_card"), 1,
         lambda v: 1 <= v <= 40, "مقاعد قاعة المحاضرات لازم 1..40"),
        (("بطاقة_رحلة_يخت_نهري", "river_yacht_card"), 1,
         lambda v: 1 <= v <= 60, "ركاب رحلة اليخت لازم 1..60"),
        (("بطاقة_حجز_ملعب_اسكواش", "squash_court_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات حجز الاسكواش لازم 1..12"),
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
                if name in ("حقل_رمز_استوديو_تصميم",
                            "design_studio_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_studio(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_استوديو_تصميم رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_ارتفاع_مكتب_يدوي",
                            "desk_height_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 50 <= weight <= 140:
                        errors.append(SahlError(
                            "ارتفاع المكتب اليدوي لازم 50..140",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_bf_builtins(out=None, call_value=None):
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
        h = {"__uiBF": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiBF") in kinds:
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
     b_files_top) = chart("رسم_نفقات_مقهى_أسبوعية",
                        validate_cafe_spending, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_خطة_مراجعة_دروس_شهرية",
                          validate_lesson_review, "فرق")
    (b_air, b_focus_index_value, b_air_update,
     b_focus_index_top) = chart("رسم_مؤشر_هدوء_مسائي",
                         validate_calm, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_تمارين_صباح_مساء_دقائق",
                           validate_exercise, "مجموع")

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
     b_grid_set) = option_picker("منتقي_ارتفاع_شريط_بحث",
                                   SEARCH_BAR_HEIGHTS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_سمك_خط_فاصل_قائمة",
                                 DIVIDER_THICKNESSES)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_مسافة_بطاقات_أفقية", CARD_ROW_GAPS)
    (b_reading, b_reading_value,
     b_reading_set) = option_picker("منتقي_حجم_أيقونة_زر_دائري",
                                ROUND_BUTTON_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_workshop(a, line):
        arity(a, 1, 3, "حقل_رمز_استوديو_تصميم", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_studio(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز الاستوديو لازم بصيغة AB1234", line)
        show(f"[حقل_رمز_استوديو_تصميم: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_استوديو_تصميم", title=title,
                      value=value, __cb=cb)

    def b_workshop_set(a, line):
        arity(a, 2, 2, "عين_رمز_استوديو", line)
        h = as_handle(a[0], ("حقل_رمز_استوديو_تصميم",),
                      "عين_رمز_استوديو", line)
        raw = _text(a[1])
        value = normalize_studio(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز الاستوديو لازم بصيغة AB1234", line)
        return set_value(h, "value", value, line)

    def _parse_height(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "ارتفاع المكتب لازم رقماً بين 50 و140", line)
        v = _num(value)
        if v < 50 or v > 140:
            raise SahlError(
                "ارتفاع المكتب اليدوي لازم 50..140", line)
        return _norm(v)

    def _height_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": desk_height_label(v),
                "باقي": desk_height_left(v), "مدخلة": True}

    def b_parcel(a, line):
        arity(a, 1, 3, "حقل_ارتفاع_مكتب_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_height(a[1], line) if len(a) > 1 else None
        show(f"[حقل_ارتفاع_مكتب_يدوي: {title} = "
             f"{_height_dict(v)['وصف']}]")
        return handle("حقل_ارتفاع_مكتب_يدوي", title=title,
                      value=v, __cb=cb)

    def b_parcel_value(a, line):
        arity(a, 1, 1, "قيمة_ارتفاع_مكتب", line)
        h = as_handle(a[0], ("حقل_ارتفاع_مكتب_يدوي",),
                      "قيمة_ارتفاع_مكتب", line)
        return _height_dict(h["value"])

    def b_parcel_set(a, line):
        arity(a, 2, 2, "عين_ارتفاع_مكتب", line)
        h = as_handle(a[0], ("حقل_ارتفاع_مكتب_يدوي",),
                      "عين_ارتفاع_مكتب", line)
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
        "لوحة_تجهيز_حقيبة_سباحة", validate_swim_bag, swim_missing)
    (b_shelf, b_shelf_value, b_shelf_metric) = board(
        "لوحة_تنظيم_أرفف_مطبخ", validate_kitchen_shelf, shelf_left)
    (b_carpentry, b_embroidery_value, b_carpentry_metric) = board(
        "لوحة_جرد_خيوط_تطريز", validate_embroidery, embroidery_missing)
    (b_poem, b_poem_value, b_poem_metric) = board(
        "لوحة_متابعة_تدريب_إملاء", validate_dictation, dictation_left)
    (b_homelib, b_disc_value, b_homelib_metric) = board(
        "لوحة_ترتيب_أقراص_موسيقى", validate_music_disc, disc_left)
    (b_picnic, b_photo_kit_value, b_picnic_metric) = board(
        "لوحة_تجهيز_عدة_تصوير_خارجي", validate_photo_kit, photo_kit_missing)
    (b_aircon, b_aircon_value, b_aircon_metric) = board(
        "لوحة_فحص_طفايات_حريق", validate_fire_extinguisher,
        extinguisher_overdue)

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
        if kind == "بطاقة_حصص_تايكوندو_هادية":
            need(_num(s["دروس"]) > 0,
                 "حصص التايكوندو لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["دروس"]),
                 "حصص التايكوندو المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص التايكوندو ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_خيمة_شاطئ":
            need(1 <= _num(s["ساعات"]) <= 24,
                 "ساعات استئجار الخيمة لازم 1..24")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["خيام"]) > 0,
                 "سعر ساعة الخيمة وعدد الخيام لازم موجبين")
        elif kind == "بطاقة_دروس_بيانو_أطفال":
            need(_num(s["حصص"]) > 0,
                 "دروس البيانو لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "دروس البيانو المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دروس البيانو ماينفعش سالباً")
        elif kind == "بطاقة_ورش_نجارة_هادية":
            need(_num(s["حصص"]) > 0,
                 "ورش النجارة لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش النجارة المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش النجارة ماينفعش سالباً")
        elif kind == "بطاقة_تأجير_قاعة_محاضرات_صغيرة":
            need(1 <= _num(s["مقاعد"]) <= 40,
                 "مقاعد قاعة المحاضرات لازم 1..40")
            need(_num(s["سعر_مقعد"]) >= 0,
                 "سعر مقعد قاعة المحاضرات ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= lecture_hall_total(s["مقاعد"], s["سعر_مقعد"]),
                 "عربون قاعة المحاضرات لازم بين صفر والإجمالي")
        elif kind == "بطاقة_رحلة_يخت_نهري":
            need(1 <= _num(s["ركاب"]) <= 60,
                 "ركاب رحلة اليخت لازم 1..60")
            need(_num(s["سعر_راكب"]) >= 0
                 and _num(s["وجبات"]) >= 0
                 and _num(s["سعر_وجبة"]) >= 0,
                 "أسعار رحلة اليخت ووجباتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_ملعب_اسكواش":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات حجز الاسكواش لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["ملاعب"]) > 0,
                 "سعر ساعة الاسكواش وعدد الملاعب لازم موجبين")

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

    (b_calligraphy, b_taekwondo_value, b_calligraphy_act,
     b_calligraphy_metric) = card(
        "بطاقة_حصص_تايكوندو_هادية",
        ["دروس", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "دروس": int(_num(s["دروس"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": taekwondo_left(s["دروس"], s["حضر"]),
                   "سعر_حصة": taekwondo_price(s["سعر"],
                                              s["دروس"]),
                   "نسبة": _percent(s["حضر"], s["دروس"])},
        lambda s: taekwondo_left(s["دروس"], s["حضر"]),
        increment_field("حضر", "دروس"), False)
    (b_boat, b_boat_value, b_boat_act,
     b_boat_metric) = card(
        "بطاقة_استئجار_خيمة_شاطئ",
        ["ساعات", "سعر_ساعة", "خيام", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "خيام": int(_num(s["خيام"])),
                   "إجمالي": tent_total(
                       s["ساعات"], s["سعر_ساعة"], s["خيام"]),
                   "نصيب_خيمة": tent_share(
                       s["ساعات"], s["سعر_ساعة"], s["خيام"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: tent_total(s["ساعات"], s["سعر_ساعة"],
                             s["خيام"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_دروس_بيانو_أطفال",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": piano_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": piano_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: piano_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_pilates, b_carpentry_value, b_pilates_act,
     b_pilates_metric) = card(
        "بطاقة_ورش_نجارة_هادية",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": carpentry_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_نجارة": carpentry_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: carpentry_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_تأجير_قاعة_محاضرات_صغيرة",
        ["مقاعد", "سعر_مقعد", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مقاعد": int(_num(s["مقاعد"])),
                   "إجمالي": lecture_hall_total(
                       s["مقاعد"], s["سعر_مقعد"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": lecture_hall_balance(
                       s["مقاعد"], s["سعر_مقعد"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       lecture_hall_total(s["مقاعد"],
                                        s["سعر_مقعد"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: lecture_hall_balance(s["مقاعد"],
                                     s["سعر_مقعد"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_sailboat, b_sailboat_value, b_sailboat_act,
     b_sailboat_metric) = card(
        "بطاقة_رحلة_يخت_نهري",
        ["ركاب", "سعر_راكب", "وجبات", "سعر_وجبة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ركاب": int(_num(s["ركاب"])),
                   "وجبات": int(_num(s["وجبات"])),
                   "إجمالي": yacht_total(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "نصيب_راكب": yacht_share(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: yacht_total(s["ركاب"], s["سعر_راكب"],
                              s["وجبات"], s["سعر_وجبة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_squash_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_ملعب_اسكواش",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": squash_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_ملعب": squash_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: squash_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_نفقات_مقهى_أسبوعية"),
        (b_goal, "رسم_خطة_مراجعة_دروس_شهرية"),
        (b_air, "رسم_مؤشر_هدوء_مسائي"),
        (b_power, "رسم_تمارين_صباح_مساء_دقائق"),
        (b_grid, "منتقي_ارتفاع_شريط_بحث"),
        (b_badge, "منتقي_سمك_خط_فاصل_قائمة"),
        (b_header, "منتقي_مسافة_بطاقات_أفقية"),
        (b_reading, "منتقي_حجم_أيقونة_زر_دائري"),
        (b_workshop, "حقل_رمز_استوديو_تصميم"),
        (b_parcel, "حقل_ارتفاع_مكتب_يدوي"),
        (b_calligraphy, "بطاقة_حصص_تايكوندو_هادية"),
        (b_tripbag, "لوحة_تجهيز_حقيبة_سباحة"),
        (b_boat, "بطاقة_استئجار_خيمة_شاطئ"),
        (b_shelf, "لوحة_تنظيم_أرفف_مطبخ"),
        (b_pool, "بطاقة_دروس_بيانو_أطفال"),
        (b_carpentry, "لوحة_جرد_خيوط_تطريز"),
        (b_pilates, "بطاقة_ورش_نجارة_هادية"),
        (b_poem, "لوحة_متابعة_تدريب_إملاء"),
        (b_hallcard, "بطاقة_تأجير_قاعة_محاضرات_صغيرة"),
        (b_homelib, "لوحة_ترتيب_أقراص_موسيقى"),
        (b_sailboat, "بطاقة_رحلة_يخت_نهري"),
        (b_picnic, "لوحة_تجهيز_عدة_تصوير_خارجي"),
        (b_studio, "بطاقة_حجز_ملعب_اسكواش"),
        (b_aircon, "لوحة_فحص_طفايات_حريق"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_نفقات_مقهى": b_files_value,
        "حدث_نفقات_مقهى": b_files_update,
        "أكبر_بند_مقهى": b_files_top,
        "قيمة_مراجعة_دروس": b_goal_value,
        "حدث_مراجعة_دروس": b_goal_update,
        "أكبر_فرق_مراجعة": b_goal_top,
        "قيمة_مؤشر_هدوء": b_focus_index_value,
        "حدث_مؤشر_هدوء": b_air_update,
        "أعلى_مؤشر_هدوء": b_focus_index_top,
        "قيمة_تمارين_يوم": b_power_value,
        "حدث_تمارين_يوم": b_power_update,
        "أعلى_تمارين_يوم": b_power_top,
        "قيمة_ارتفاع_بحث": b_grid_value,
        "عين_ارتفاع_بحث": b_grid_set,
        "ارتفاع_بحث_منتقي": derived(b_grid_value,
                                     search_bar_height_dp),
        "قيمة_سمك_فاصل": b_badge_value,
        "عين_سمك_فاصل": b_badge_set,
        "سمك_فاصل_منتقي": derived(b_badge_value, divider_thickness_dp),
        "قيمة_مسافة_بطاقات": b_header_value,
        "عين_مسافة_بطاقات": b_header_set,
        "مسافة_بطاقات_منتقي": derived(b_header_value, card_row_gap_dp),
        "قيمة_أيقونة_زر": b_reading_value,
        "عين_أيقونة_زر": b_reading_set,
        "حجم_أيقونة_زر_منتقي": derived(b_reading_value, round_button_icon_dp),
        "قيمة_رمز_استوديو": lambda a, line: as_handle(
            a[0], ("حقل_رمز_استوديو_تصميم",), "قيمة_رمز_استوديو",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_استوديو",
                                        line) else None,
        "عين_رمز_استوديو": b_workshop_set,
        "هل_رمز_استوديو_صحيح": lambda a, line: is_valid_studio(
            as_handle(a[0], ("حقل_رمز_استوديو_تصميم",),
                      "هل_رمز_استوديو_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_استوديو_صحيح", line) else None,
        "قيمة_ارتفاع_مكتب": b_parcel_value,
        "عين_ارتفاع_مكتب": b_parcel_set,
        "وصف_ارتفاع_مكتب_حقل": lambda a, line:
            b_parcel_value(a, line)["وصف"],
        "قيمة_حصص_تايكوندو": b_taekwondo_value,
        "احضر_حصة_تايكوندو": b_calligraphy_act,
        "باقي_حصص_تايكوندو_بطاقة": b_calligraphy_metric,
        "قيمة_حقيبة_سباحة": b_tripbag_value,
        "جهز_غرض_سباحة": add_amount(
            "لوحة_تجهيز_حقيبة_سباحة", validate_swim_bag,
            "جاهز", "عدد", "جهز_غرض_سباحة"),
        "ناقص_حقيبة_سباحة_لوحة": b_tripbag_metric,
        "قيمة_خيمة_شاطئ": b_boat_value,
        "بدل_جاهزية_خيمة": b_boat_act,
        "إجمالي_خيمة_بطاقة": b_boat_metric,
        "قيمة_أرفف_مطبخ": b_shelf_value,
        "رتب_رف_مطبخ": add_amount(
            "لوحة_تنظيم_أرفف_مطبخ", validate_kitchen_shelf,
            "مرتبة", "أرفف", "رتب_رف_مطبخ"),
        "باقي_أرفف_لوحة": b_shelf_metric,
        "قيمة_دروس_بيانو": b_pool_value,
        "احضر_درس_بيانو": b_pool_act,
        "باقي_دروس_بيانو_بطاقة": b_pool_metric,
        "قيمة_خيوط_تطريز": b_embroidery_value,
        "وفر_خيط_تطريز": add_amount(
            "لوحة_جرد_خيوط_تطريز", validate_embroidery,
            "متوفر", "عدد", "وفر_خيط_تطريز"),
        "ناقص_خيوط_تطريز_لوحة": b_carpentry_metric,
        "قيمة_ورش_نجارة": b_carpentry_value,
        "احضر_ورشة_نجارة": b_pilates_act,
        "باقي_ورش_نجارة_بطاقة": b_pilates_metric,
        "قيمة_تدريب_إملاء": b_poem_value,
        "تقدم_كلمة_إملاء": add_amount(
            "لوحة_متابعة_تدريب_إملاء", validate_dictation,
            "أتقنت", "كلمات", "تقدم_كلمة_إملاء"),
        "باقي_كلمات_إملاء_لوحة": b_poem_metric,
        "قيمة_قاعة_محاضرات": b_hallcard_value,
        "بدل_تأكيد_قاعة_محاضرات": b_hallcard_act,
        "باقي_قاعة_محاضرات_بطاقة": b_hallcard_metric,
        "قيمة_أقراص_موسيقى": b_disc_value,
        "رتب_قرص_موسيقى": add_amount(
            "لوحة_ترتيب_أقراص_موسيقى", validate_music_disc,
            "مرتبة", "أقراص", "رتب_قرص_موسيقى"),
        "باقي_أقراص_لوحة": b_homelib_metric,
        "قيمة_رحلة_يخت": b_sailboat_value,
        "بدل_جاهزية_يخت": b_sailboat_act,
        "إجمالي_رحلة_يخت_بطاقة": b_sailboat_metric,
        "قيمة_عدة_تصوير": b_photo_kit_value,
        "جهز_غرض_تصوير": add_amount(
            "لوحة_تجهيز_عدة_تصوير_خارجي", validate_photo_kit,
            "جاهز", "عدد", "جهز_غرض_تصوير"),
        "ناقص_عدة_تصوير_لوحة": b_picnic_metric,
        "قيمة_ملعب_اسكواش": b_squash_value,
        "بدل_تأكيد_اسكواش": b_studio_act,
        "إجمالي_اسكواش_بطاقة": b_studio_metric,
        "قيمة_لوحة_طفايات": b_aircon_value,
        "بدل_تم_فحص_طفاية": toggle_done(
            "لوحة_فحص_طفايات_حريق", validate_fire_extinguisher, True),
        "متأخرات_فحص_طفايات_لوحة": b_aircon_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_نفقات_مقهى", cafe_spending_total, 1),
        ("حصة_بند_مقهى", cafe_share, 2),
        ("وصف_بند_مقهى", cafe_spending_label, 2),
        ("فرق_مراجعة_دروس", lesson_review_diff, 2),
        ("نسبة_انحراف_مراجعة", lesson_review_percent, 2),
        ("اتجاه_انحراف_مراجعة", lesson_review_direction, 2),
        ("تغير_مؤشر_هدوء", calm_gain, 2),
        ("مستوى_هدوء_مساء", calm_level, 1),
        ("متوسط_مؤشر_هدوء", calm_average, 1),
        ("مجموع_دقائق_تمارين", exercise_day_total, 2),
        ("حصة_صباح_تمارين", exercise_morning_share, 2),
        ("حالة_تمارين_يوم", exercise_day_state, 2),
        ("ارتفاع_بحث_قيمة", search_bar_height_dp, 1),
        ("سمك_فاصل_قيمة", divider_thickness_dp, 1),
        ("مسافة_بطاقات_قيمة", card_row_gap_dp, 1),
        ("حجم_أيقونة_زر_قيمة", round_button_icon_dp, 1),
        ("نظف_رمز_استوديو", normalize_studio, 1),
        ("هل_رمز_استوديو_شكلي", is_valid_studio, 1),
        ("رقم_رمز_استوديو", studio_number, 1),
        ("وصف_ارتفاع_مكتب_يدوي", desk_height_label, 1),
        ("باقي_عن_مرجع_مكتب", desk_height_left, 1),
        ("حصص_تايكوندو_باقية", taekwondo_left, 2),
        ("سعر_حصة_تايكوندو", taekwondo_price, 2),
        ("أغراض_سباحة_ناقصة", swim_missing, 1),
        ("نسبة_تجهيز_حقيبة_سباحة", swim_percent, 1),
        ("إجمالي_استئجار_خيمة", tent_total, 3),
        ("نصيب_خيمة_شاطئ", tent_share, 3),
        ("أرفف_مطبخ_باقية", shelf_left, 1),
        ("نسبة_ترتيب_أرفف", shelf_percent, 1),
        ("دروس_بيانو_باقية", piano_left, 2),
        ("سعر_درس_بيانو", piano_price, 2),
        ("خيوط_تطريز_ناقصة", embroidery_missing, 1),
        ("نسبة_توفر_تطريز", embroidery_percent, 1),
        ("ورش_نجارة_باقية", carpentry_left, 2),
        ("سعر_ورشة_نجارة", carpentry_price, 2),
        ("كلمات_إملاء_باقية", dictation_left, 1),
        ("نسبة_تدريب_إملاء", dictation_percent, 1),
        ("إجمالي_قاعة_محاضرات", lecture_hall_total, 2),
        ("باقي_حساب_محاضرات", lecture_hall_balance, 3),
        ("أقراص_موسيقى_باقية", disc_left, 1),
        ("نسبة_ترتيب_أقراص", disc_percent, 1),
        ("إجمالي_رحلة_يخت_وجبات", yacht_total, 4),
        ("نصيب_راكب_يخت", yacht_share, 4),
        ("أغراض_تصوير_ناقصة", photo_kit_missing, 1),
        ("نسبة_تجهيز_تصوير", photo_kit_percent, 1),
        ("إجمالي_حجز_اسكواش", squash_total, 3),
        ("نصيب_ملعب_اسكواش", squash_share, 3),
        ("فحوص_طفايات_متأخرة", extinguisher_overdue, 1),
        ("أقرب_فحص_طفاية", extinguisher_next, 1),
        ("مكونات_أندرويد_بي_إف",
         lambda: list(ANDROID_BF_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
