"""موجة CF — أندرويد وتصميم: ميزانية أدوات ترميم مخطوطات ورقية بحصة
وتراكمي وهدف صفحات ترجمة شعر فارسي بفرق ونسبة انحراف ومؤشر
صفاء ذهن تأمل فجري بمستوى وتغير عن أول فجر وساعات خط
وزخرفة (Canvas)، منتقيات عرض قائمة دروس صوتية جانبية واستدارة
بطاقة وصفة مطبخ وحشوة صف سجل مصروفات وحجم أيقونة شريط أدوات رسم، حقلا
رمز مشغل ترميم أيقونات شكلي وطول رف مكتبة أطفال يدوي، وبطاقات ولوحات
زجاجية (قانون شرقي/حقيبة تخييم جبلي/قاعة إلقاء مسرحي/رفوف كتب مصورة
أطفال/تطريز فلسطيني/بكرات خيط صوف شتوي/شمع عطري/حفظ أسماء نجوم/قارب تجديف نهري/
أزرار خياطة عتيقة/يوغا/عدة رسم طبيعة صامتة/كرة يد شاطئية/مراوح سقف
منزلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveCF.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
قانون شرقي ولا ورش تطريز فلسطيني ولا تأجير قاعة إلقاء مسرحي أو قارب تجديف نهري ولا حجز
يوغا أو كرة يد شاطئية ولا ورش شمع ولا فحص مراوح سقف
حقيقي، ومؤشر الصفاء وساعات الخط والزخرفة أرقام معطاة
مش قياس صفاء فعلي ولا تتبع خط. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز مشغل ترميم الأيقونات تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول رف مكتبة الأطفال
من رقم مدخل يدوياً بالسنتيمتر ومرجع معلن 140 سم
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

__all__ = ["WAVE_CF_ARITY", "WAVE_CF_CONTAINER", "check_wave_cf",
           "make_wave_cf_builtins", "manuscript_restoration_budget_total",
           "manuscript_restoration_budget_share", "manuscript_restoration_budget_label", "persian_poetry_lines_diff",
           "persian_poetry_lines_percent", "persian_poetry_lines_direction", "dawn_meditation_clarity_gain",
           "dawn_meditation_clarity_level", "dawn_meditation_clarity_average",
           "calligraphy_ornament_day_total", "calligraphy_share", "calligraphy_ornament_day_state",
           "audio_lesson_list_width_dp", "recipe_card_radius_dp",
           "expense_log_row_padding_dp", "drawing_toolbar_icon_size_dp", "normalize_icon_restoration_studio",
           "is_valid_icon_restoration_studio", "icon_restoration_studio_number", "kids_library_shelf_length_label",
           "kids_library_shelf_length_left", "qanun_lessons_left", "qanun_lessons_price",
           "mountain_camping_bag_missing", "mountain_camping_bag_percent_calc", "theatre_elocution_total",
           "theatre_elocution_share", "picture_books_left", "picture_books_percent",
           "palestinian_embroidery_left", "palestinian_embroidery_price",
           "wool_yarn_balls_missing", "wool_yarn_balls_percent", "scented_candle_left",
           "scented_candle_price", "star_names_memorization_left", "star_names_memorization_percent",
           "river_rowing_trip_total", "river_rowing_trip_balance", "vintage_buttons_left",
           "vintage_buttons_percent", "morning_yoga_hall_total", "morning_yoga_hall_share",
           "still_life_drawing_kit_missing", "still_life_drawing_kit_percent", "beach_handball_court_total", "beach_handball_court_share", "ceiling_fan_check_overdue", "ceiling_fan_check_next",
           "validate_manuscript_restoration_budget", "validate_persian_poetry_lines",
           "validate_evening_attention", "validate_calligraphy_ornament",
           "validate_mountain_camping_bag", "validate_picture_books_shelves",
           "validate_wool_yarn_balls", "validate_star_names_memorization",
           "validate_vintage_sewing_buttons", "validate_still_life_drawing_kit",
           "validate_ceiling_fan_check", "ANDROID_CF_COMPONENTS",
           "AUDIO_LESSON_LIST_WIDTHS", "RECIPE_CARD_RADII",
           "EXPENSE_LOG_ROW_PADDINGS", "DRAWING_TOOLBAR_ICON_SIZES"]

AUDIO_LESSON_LIST_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("واسعة", 400)]
RECIPE_CARD_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
EXPENSE_LOG_ROW_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("واسعة", 24)]
DRAWING_TOOLBAR_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def manuscript_restoration_budget_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def manuscript_restoration_budget_share(count, total):
    """حصة بند أدوات الترميم_مخطوطات بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def manuscript_restoration_budget_label(count, total):
    share = manuscript_restoration_budget_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def persian_poetry_lines_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def persian_poetry_lines_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def persian_poetry_lines_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def dawn_meditation_clarity_gain(first, current):
    """تحسن مؤشر الصفاء عن أول فجر بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def dawn_meditation_clarity_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def dawn_meditation_clarity_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def calligraphy_ornament_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def calligraphy_share(playing, notation):
    total = calligraphy_ornament_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def calligraphy_ornament_day_state(playing, notation):
    total = calligraphy_ornament_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def audio_lesson_list_width_dp(name):
    return _table(AUDIO_LESSON_LIST_WIDTHS, name)


def recipe_card_radius_dp(name):
    return _table(RECIPE_CARD_RADII, name)


def expense_log_row_padding_dp(name):
    return _table(EXPENSE_LOG_ROW_PADDINGS, name)


def drawing_toolbar_icon_size_dp(name):
    return _table(DRAWING_TOOLBAR_ICON_SIZES, name)


def normalize_icon_restoration_studio(value):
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


def is_valid_icon_restoration_studio(value):
    return normalize_icon_restoration_studio(value) != ""


def icon_restoration_studio_number(value):
    code = normalize_icon_restoration_studio(value)
    return int(code[3:]) if code else -1


def kids_library_shelf_length_label(centimeters):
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


def kids_library_shelf_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def qanun_lessons_left(total, attended):
    return _session_left(total, attended)


def qanun_lessons_price(total_price, total):
    return _session_price(total_price, total)


def theatre_elocution_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def theatre_elocution_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(theatre_elocution_total(amount, price_per_hour, kits)
                   / _num(kits))


def palestinian_embroidery_left(total, attended):
    return _session_left(total, attended)


def palestinian_embroidery_price(total_price, total):
    return _session_price(total_price, total)


def scented_candle_left(total, used):
    return _session_left(total, used)


def scented_candle_price(total_price, total):
    return _session_price(total_price, total)


def river_rowing_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def river_rowing_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, river_rowing_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def morning_yoga_hall_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def morning_yoga_hall_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(morning_yoga_hall_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def beach_handball_court_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def beach_handball_court_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(beach_handball_court_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def mountain_camping_bag_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def mountain_camping_bag_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def picture_books_left(items):
    return _left_percent(items, "رفوف", "مرتبة", "shelves", "sorted")[0]


def picture_books_percent(items):
    return _left_percent(items, "رفوف", "مرتبة", "shelves", "sorted")[1]


def wool_yarn_balls_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def wool_yarn_balls_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def star_names_memorization_left(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[0]


def star_names_memorization_percent(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[1]


def vintage_buttons_left(items):
    return _left_percent(items, "أزرار", "مرتبة", "coins", "sorted")[0]


def vintage_buttons_percent(items):
    return _left_percent(items, "أزرار", "مرتبة", "coins", "sorted")[1]


def still_life_drawing_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def still_life_drawing_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def ceiling_fan_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def ceiling_fan_check_next(items):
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


def validate_manuscript_restoration_budget(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية", line,
                  [("مبلغ", "amount", 0)])
    total = manuscript_restoration_budget_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات الترميم_مخطوطات بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": manuscript_restoration_budget_share(count, total),
                    "تراكمي": manuscript_restoration_budget_share(cumulative, total),
                    "وصف": manuscript_restoration_budget_label(count, total)})
    return out


def validate_persian_poetry_lines(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_صفحات_ترجمة_شعر_فارسي", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات الترجمة_شعر وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات الترجمة_شعر لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": persian_poetry_lines_diff(goal, done),
                    "نسبة_انحراف": persian_poetry_lines_percent(
                        goal, done),
                    "اتجاه": persian_poetry_lines_direction(
                        goal, done)})
    return out


def validate_evening_attention(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_صفاء_ذهن_تأمل_فجري", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الصفاء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": dawn_meditation_clarity_gain(first, index),
                    "مستوى": dawn_meditation_clarity_level(index)})
    return out


def validate_calligraphy_ornament(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_خط_عربي_وزخرفة_هادية", line,
                  [("خط", "playing", 0),
                   ("زخرفة", "notation", 0)])
    out = []
    for r in words:
        playing, notation = _num(r["خط"]), _num(r["زخرفة"])
        if playing < 0 or notation < 0:
            raise SahlError(
                "ساعات الخط والزخرفة ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "خط": _norm(playing),
                    "زخرفة": _norm(notation),
                    "مجموع": calligraphy_ornament_day_total(playing, notation),
                    "حصة_خط_وزخرفة": calligraphy_share(
                        playing, notation),
                    "حالة": calligraphy_ornament_day_state(playing, notation)})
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


def validate_mountain_camping_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_تخييم_جبلي", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض الرحلة البحرية لازم موجب والجاهز بين صفر والعدد")


def validate_picture_books_shelves(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_رفوف_كتب_مصورة_أطفال", "رفوف", "مرتبة",
        "shelves", "sorted", 6,
        "رفوف كتب مصورة المطبخ لازم موجبة والمرتبة بين صفر وعددها")


def validate_wool_yarn_balls(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_بكرات_خيط_صوف_شتوي", "عدد", "متوفر",
        "count", "available", 10,
        "عدد الألوان المائية لازم موجب والمتوفر بين صفر والعدد")


def validate_star_names_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أسماء_نجوم_سماء", "أسماء", "حفظت",
        "words", "mastered", 24,
        "أسماء الأسماء_نجوم لازم موجبة والمحفوظة بين صفر وعددها")


def validate_vintage_sewing_buttons(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_أزرار_خياطة_عتيقة", "أزرار", "مرتبة",
        "coins", "sorted", 20,
        "أزرار خياطة عتيقة لازم موجبة والمرتبة بين صفر وعددها")


def validate_still_life_drawing_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_رسم_طبيعة_صامتة", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض الرسم الميداني لازم موجب والجاهز بين صفر والعدد")


def validate_ceiling_fan_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_مراوح_سقف_منزلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص مراوح السقف لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_أدوات_ترميم_مخطوطات", "manuscript_restoration_budget_value", "manuscriptRestorationBudgetValue", 1, 1),
    ("حدث_ميزانية_أدوات_ترميم_مخطوطات", "update_manuscript_restoration_budget", "updateManuscriptRestorationBudget", 2, 2),
    ("أكبر_بند_أدوات_ترميم_مخطوطات", "manuscript_restoration_budget_biggest", "manuscriptRestorationBudgetBiggest", 1, 1),
    ("قيمة_هدف_ترجمة_شعر", "persian_poetry_goal_value", "persian_poetryGoalValue", 1, 1),
    ("حدث_هدف_ترجمة_شعر", "update_persian_poetry_goal", "updatePersianPoetryGoal", 2, 2),
    ("أكبر_فرق_ترجمة", "persian_poetry_lines_best", "persian_poetryLinesBest", 1, 1),
    ("قيمة_صفاء_ذهن_تأمل_فجري", "dawn_meditation_clarity_value", "dawnMeditationClarityValue", 1, 1),
    ("حدث_صفاء_ذهن_تأمل_فجري", "update_dawn_meditation_clarity", "updateDawnMeditationClarity", 2, 2),
    ("أعلى_صفاء_ذهن_تأمل_فجري", "dawn_meditation_clarity_top", "dawnMeditationClarityTop", 1, 1),
    ("قيمة_خط_وزخرفة_يوم", "calligraphy_ornament_value", "calligraphyOrnamentValue", 1, 1),
    ("حدث_خط_وزخرفة", "update_calligraphy_ornament", "updateCalligraphyOrnament", 2, 2),
    ("أعلى_خط_وزخرفة_يوم", "calligraphy_ornament_peak_day", "calligraphyOrnamentPeakDay", 1, 1),
    ("قيمة_عرض_قائمة_دروس_صوتية", "audio_lesson_list_width_value", "audioLessonListWidthValue", 1, 1),
    ("عين_عرض_قائمة_دروس_صوتية", "set_audio_lesson_list_width", "setAudioLessonListWidth", 2, 2),
    ("عرض_قائمة_دروس_صوتية_منتقي", "audio_lesson_list_width_of", "audioLessonListWidthOf", 1, 1),
    ("قيمة_استدارة_بطاقة_وصفة", "recipe_card_radius_value", "recipeCardRadiusValue", 1, 1),
    ("عين_استدارة_بطاقة_وصفة", "set_recipe_card_radius", "setRecipeCardRadius", 2, 2),
    ("استدارة_بطاقة_وصفة_منتقي", "recipe_card_radius_of", "recipeCardRadiusOf", 1, 1),
    ("قيمة_حشوة_صف_سجل_مصروفات", "expense_log_row_padding_value", "expenseLogRowPaddingValue", 1, 1),
    ("عين_حشوة_صف_سجل_مصروفات", "set_expense_log_row_padding", "setExpenseLogRowPadding", 2, 2),
    ("حشوة_صف_سجل_مصروفات_منتقي", "expense_log_row_padding_of", "expenseLogRowPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_شريط_أدوات_رسم", "drawing_toolbar_icon_size_value", "drawingToolbarIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_شريط_أدوات_رسم", "set_drawing_toolbar_icon_size", "setDrawingToolbarIconSize", 2, 2),
    ("حجم_أيقونة_شريط_أدوات_رسم_منتقي", "drawing_toolbar_icon_size_of", "drawingToolbarIconSizeOf", 1, 1),
    ("قيمة_رمز_مشغل_ترميم_أيقونات", "icon_restoration_studio_code_value", "iconRestorationStudioCodeValue", 1, 1),
    ("عين_رمز_مشغل_ترميم_أيقونات", "set_icon_restoration_studio_code", "setIconRestorationStudioCode", 2, 2),
    ("هل_رمز_مشغل_ترميم_أيقونات_صحيح", "icon_restoration_studio_code_valid", "iconRestorationStudioCodeValid", 1, 1),
    ("قيمة_طول_رف_مكتبة_أطفال", "kids_library_shelf_length_value", "kidsLibraryShelfLengthValue", 1, 1),
    ("عين_طول_رف_مكتبة_أطفال", "set_kids_library_shelf_length", "setKidsLibraryShelfLength", 2, 2),
    ("وصف_طول_رف_مكتبة_أطفال_حقل", "kids_library_shelf_length_label_of", "kidsLibraryShelfLengthLabelOf", 1, 1),
    ("قيمة_حصص_قانون_شرقي_هادية", "qanun_lessons_sessions_value", "qanunLessonsValue", 1, 1),
    ("احضر_حصة_قانون_شرقي", "attend_qanun_lesson", "attendQanunLessons", 1, 1),
    ("باقي_قانون_شرقي_هادي_بطاقة", "qanun_lessons_sessions_left_of", "qanunLessonsLeftOf", 1, 1),
    ("قيمة_حقيبة_تخييم_جبلي", "mountain_camping_bag_value", "mountainCampingBagValue", 1, 1),
    ("جهز_غرض_تخييم_جبلي", "prepare_mountain_camping_item", "prepareMountainCampingItem", 2, 3),
    ("ناقص_حقيبة_تخييم_جبلي_لوحة", "mountain_camping_bag_missing_of", "mountainCampingBagMissingOf", 1, 1),
    ("قيمة_قاعة_إلقاء", "theatre_elocution_hall_value", "theatreElocutionHallValue", 1, 1),
    ("بدل_جاهزية_قاعة_إلقاء", "toggle_theatre_elocution_hall_ready", "toggleTheatreElocutionHallReady", 1, 1),
    ("إجمالي_قاعة_إلقاء_بطاقة", "theatre_elocution_hall_total_of", "theatreElocutionHallTotalOf", 1, 1),
    ("قيمة_رفوف_كتب_مصورة", "picture_books_shelves_value", "pictureBooksShelvesValue", 1, 1),
    ("رتب_رف_كتب_مصورة", "sort_picture_books_shelves", "sortPictureBooksShelves", 2, 3),
    ("باقي_رفوف_كتب_مصورة_لوحة", "picture_books_picture_books_left_of", "pictureBooksShelvesLeftOf", 1, 1),
    ("قيمة_ورش_تطريز_فلسطيني", "palestinian_embroidery_workshops_value", "palestinianEmbroideryValue", 1, 1),
    ("احضر_ورشة_تطريز_فلسطيني", "attend_palestinian_embroidery_lesson", "attendPalestinianEmbroideryLesson", 1, 1),
    ("باقي_ورش_تطريز_فلسطيني_بطاقة", "palestinian_embroidery_left_of", "palestinianEmbroideryLeftOf", 1, 1),
    ("قيمة_بكرات_خيط_صوف", "wool_yarn_balls_value", "woolYarnBallsValue", 1, 1),
    ("وفر_بكرة_خيط_صوف", "stock_wool_yarn_balls", "stockWoolYarnBalls", 2, 3),
    ("ناقص_بكرات_خيط_صوف_لوحة", "wool_yarn_balls_missing_of", "woolYarnBallsMissingOf", 1, 1),
    ("قيمة_ورش_شمع_عطري", "scented_candle_lesson_value", "scentedCandleValue", 1, 1),
    ("احضر_ورشة_شمع_عطري", "attend_scented_candle_workshop", "attendScentedCandleWorkshop", 1, 1),
    ("باقي_ورش_شمع_عطري_بطاقة", "scented_candle_left_of", "scentedCandleLeftOf", 1, 1),
    ("قيمة_حفظ_أسماء_نجوم", "star_names_memorization_value", "starNamesMemorizationValue", 1, 1),
    ("تقدم_اسم_نجم", "advance_star_names_memorization_word", "advanceStarNamesMemorizationWord", 2, 3),
    ("باقي_أسماء_نجوم_لوحة", "star_names_memorization_left_of", "starNamesMemorizationLeftOf", 1, 1),
    ("قيمة_قارب_تجديف", "river_rowing_trip_value", "riverRowingTripValue", 1, 1),
    ("بدل_تأكيد_قارب_تجديف", "toggle_river_rowing_trip_confirm", "toggleRiverRowingTripConfirm", 1, 1),
    ("باقي_قارب_تجديف_بطاقة", "river_rowing_trip_balance_of", "riverRowingTripBalanceOf", 1, 1),
    ("قيمة_أزرار_خياطة_عتيقة", "vintage_sewing_buttons_value", "vintageSewingButtonsValue", 1, 1),
    ("رتب_زر_خياطة_عتيق", "sort_vintage_sewing_buttons", "sortVintageSewingButtons", 2, 3),
    ("باقي_أزرار_خياطة_لوحة", "vintage_sewing_buttons_left_of", "vintageSewingButtonsLeftOf", 1, 1),
    ("قيمة_قاعة_يوغا", "morning_yoga_hall_value", "morningYogaHallValue", 1, 1),
    ("بدل_جاهزية_قاعة_يوغا", "toggle_morning_yoga_hall_ready", "toggleMorningYogaHallReady", 1, 1),
    ("إجمالي_قاعة_يوغا_بطاقة", "morning_yoga_hall_total_of", "morningYogaHallTotalOf", 1, 1),
    ("قيمة_عدة_رسم_طبيعة_صامتة", "still_life_drawing_kit_value", "stillLifeDrawingKitValue", 1, 1),
    ("جهز_غرض_رسم_طبيعة", "prepare_still_life_drawing_item", "prepareStillLifeDrawingItem", 2, 3),
    ("ناقص_عدة_رسم_طبيعة_صامتة_لوحة", "still_life_drawing_kit_missing_of", "stillLifeDrawingKitMissingOf", 1, 1),
    ("قيمة_ملعب_كرة_يد", "beach_handball_court_value", "beachHandballCourtValue", 1, 1),
    ("بدل_تأكيد_كرة_يد", "toggle_beach_handball_court_confirm", "toggleBeachHandballCourtConfirm", 1, 1),
    ("إجمالي_كرة_يد_بطاقة", "beach_handball_court_total_of", "beachHandballCourtTotalOf", 1, 1),
    ("قيمة_لوحة_مراوح_سقف", "ceiling_fan_check_value", "ceilingFanCheckValue", 1, 1),
    ("بدل_تم_فحص_مروحة", "toggle_ceiling_fan_check_done", "toggleCeilingFanCheckDone", 2, 2),
    ("متأخرات_فحص_مراوح_لوحة", "ceiling_fan_check_overdue_of", "ceilingFanCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_أدوات_ترميم_مخطوطات", "manuscript_restoration_budget_total", "manuscriptRestorationBudgetTotal", 1, 1),
    ("حصة_بند_أدوات_ترميم_مخطوطات", "manuscript_restoration_budget_share", "manuscriptRestorationBudgetShare", 2, 2),
    ("وصف_بند_أدوات_ترميم_مخطوطات", "manuscript_restoration_budget_label", "manuscriptRestorationBudgetLabel", 2, 2),
    ("فرق_صفحات_ترجمة", "persian_poetry_lines_diff", "persian_poetryLinesDiff", 2, 2),
    ("نسبة_انحراف_ترجمة", "persian_poetry_lines_percent", "persian_poetryLinesPercent", 2, 2),
    ("اتجاه_انحراف_ترجمة", "persian_poetry_lines_direction", "persian_poetryLinesDirection", 2, 2),
    ("تغير_صفاء_ذهن_تأمل_فجري", "dawn_meditation_clarity_gain", "dawnMeditationClarityGain", 2, 2),
    ("مستوى_صفاء_ذهن_تأمل_فجر", "dawn_meditation_clarity_level", "dawnMeditationClarityLevel", 1, 1),
    ("متوسط_صفاء_ذهن_تأمل_فجري", "dawn_meditation_clarity_average", "dawnMeditationClarityAverage", 1, 1),
    ("مجموع_خط_وزخرفة_يوم", "calligraphy_ornament_day_total", "calligraphyOrnamentDayTotal", 2, 2),
    ("حصة_خط_وزخرفة", "calligraphy_share", "calligraphyShare", 2, 2),
    ("حالة_خط_وزخرفة_يوم", "calligraphy_ornament_day_state", "calligraphyOrnamentDayState", 2, 2),
    ("عرض_قائمة_دروس_صوتية_قيمة", "audio_lesson_list_width_dp", "audioLessonListWidthDp", 1, 1),
    ("استدارة_بطاقة_وصفة_قيمة", "recipe_card_radius_dp", "recipeCardRadiusDp", 1, 1),
    ("حشوة_صف_سجل_مصروفات_قيمة", "expense_log_row_padding_dp", "expenseLogRowPaddingDp", 1, 1),
    ("حجم_أيقونة_شريط_أدوات_رسم_قيمة", "drawing_toolbar_icon_size_dp", "drawingToolbarIconSizeDp", 1, 1),
    ("نظف_رمز_مشغل_ترميم_أيقونات", "normalize_icon_restoration_studio_code", "normalizeIconRestorationStudioCode", 1, 1),
    ("هل_رمز_مشغل_ترميم_أيقونات_شكلي", "is_valid_icon_restoration_studio_code", "isValidIconRestorationStudioCode", 1, 1),
    ("رقم_رمز_مشغل_ترميم_أيقونات", "icon_restoration_studio_code_number", "iconRestorationStudioCodeNumber", 1, 1),
    ("وصف_طول_رف_مكتبة_أطفال_يدوي", "kids_library_shelf_length_label", "kidsLibraryShelfLengthLabel", 1, 1),
    ("باقي_عن_مرجع_رف_مكتبة_أطفال", "kids_library_shelf_length_left", "kidsLibraryShelfLengthLeft", 1, 1),
    ("حصص_قانون_شرقي_هادية_باقية", "qanun_lessons_sessions_remaining", "qanunLessonsSessionsLeft", 2, 2),
    ("سعر_حصة_قانون_هادية", "qanun_lessons_class_price", "qanunLessonsSessionPrice", 2, 2),
    ("أغراض_تخييم_جبلي_ناقصة", "mountain_camping_items_missing", "mountainCampingItemsMissing", 1, 1),
    ("نسبة_تجهيز_حقيبة_تخييم_جبلي", "mountain_camping_bag_percent", "mountainCampingBagPercent", 1, 1),
    ("إجمالي_استئجار_قاعة_إلقاء_مسرحي", "theatre_elocution_hall_total", "theatreElocutionHallTotal", 3, 3),
    ("نصيب_قاعة_إلقاء", "theatre_elocution_hall_share", "theatreElocutionHallShare", 3, 3),
    ("رفوف_كتب_مصورة_باقية", "picture_books_picture_books_left", "pictureBooksShelvesLeft", 1, 1),
    ("نسبة_ترتيب_رفوف_كتب_مصورة", "picture_books_picture_books_percent", "pictureBooksShelvesPercent", 1, 1),
    ("ورش_تطريز_فلسطيني_باقية", "palestinian_embroidery_left", "palestinianEmbroideryLeft", 2, 2),
    ("سعر_ورشة_تطريز_فلسطيني", "palestinian_embroidery_price", "palestinianEmbroideryPrice", 2, 2),
    ("بكرات_خيط_صوف_ناقصة", "wool_yarn_balls_missing", "woolYarnBallsMissing", 1, 1),
    ("نسبة_توفر_بكرات_خيط_صوف", "wool_yarn_balls_stock_percent", "woolYarnBallsStockPercent", 1, 1),
    ("ورش_شمع_عطري_باقية", "scented_candle_workshops_left", "scentedCandleWorkshopsLeft", 2, 2),
    ("سعر_ورشة_شمع_عطري", "scented_candle_workshop_price", "scentedCandleWorkshopPrice", 2, 2),
    ("أسماء_نجوم_باقية", "star_names_memorization_words_left", "starNamesMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أسماء_نجوم", "star_names_memorization_percent", "starNamesMemorizationPercent", 1, 1),
    ("إجمالي_قارب_تجديف_نهري", "river_rowing_trip_total", "riverRowingTripTotal", 2, 2),
    ("باقي_حساب_قارب_تجديف", "river_rowing_trip_balance", "riverRowingTripBalance", 3, 3),
    ("أزرار_خياطة_عتيقة_باقية", "vintage_sewing_buttons_left", "vintageSewingButtonsLeft", 1, 1),
    ("نسبة_ترتيب_أزرار_خياطة", "vintage_sewing_buttons_percent", "vintageSewingButtonsPercent", 1, 1),
    ("إجمالي_قاعة_يوغا_جلسات", "morning_yoga_hall_total", "morningYogaHallTotal", 4, 4),
    ("نصيب_مشارك_يوغا", "morning_yoga_hall_player_share", "morningYogaParticipantShare", 4, 4),
    ("أغراض_رسم_طبيعة_ناقصة", "still_life_drawing_items_missing", "stillLifeDrawingItemsMissing", 1, 1),
    ("نسبة_تجهيز_رسم_طبيعة", "still_life_drawing_kit_percent", "stillLifeDrawingKitPercent", 1, 1),
    ("إجمالي_حجز_كرة_يد", "beach_handball_court_total", "beachHandballCourtTotal", 3, 3),
    ("نصيب_ملعب_كرة_يد", "beach_handball_court_share", "beachHandballCourtShare", 3, 3),
    ("فحوص_مراوح_متأخرة", "ceiling_fan_checks_overdue", "ceilingFanChecksOverdue", 1, 1),
    ("أقرب_فحص_مروحة", "ceiling_fan_check_next", "ceilingFanCheckNext", 1, 1),
    ("مكونات_أندرويد_سي_إف", "android_cf_components", "androidCfComponents", 0, 0),
]
WAVE_CF_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_CF_ARITY[_ar] = (_lo, _hi, f"SahlWaveCF.{_java}")
    WAVE_CF_ARITY[_en] = (_lo, _hi, f"SahlWaveCF.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية", "manuscript_restoration_budget_cost_chart", "manuscriptRestorationBudgetCostChart"),
    ("رسم_هدف_صفحات_ترجمة_شعر_فارسي", "persian_poetry_goal_chart", "persian_poetryGoalChart"),
    ("رسم_مؤشر_صفاء_ذهن_تأمل_فجري", "dawn_meditation_clarity_chart", "dawnMeditationClarityChart"),
    ("رسم_ساعات_خط_عربي_وزخرفة_هادية", "calligraphy_ornament_chart", "calligraphyOrnamentChart"),
    ("منتقي_عرض_قائمة_دروس_صوتية_جانبية", "audio_lesson_list_width_picker", "audioLessonListWidthPicker"),
    ("منتقي_استدارة_بطاقة_وصفة_مطبخ", "recipe_card_radius_picker", "recipeCardRadiusPicker"),
    ("منتقي_حشوة_صف_سجل_مصروفات", "expense_log_row_padding_picker", "expenseLogRowPaddingPicker"),
    ("منتقي_حجم_أيقونة_شريط_أدوات_رسم", "drawing_toolbar_icon_size_picker", "drawingToolbarIconSizePicker"),
    ("حقل_رمز_مشغل_ترميم_أيقونات", "icon_restoration_studio_code_input", "iconRestorationStudioCodeInput"),
    ("حقل_طول_رف_مكتبة_أطفال_يدوي", "kids_library_shelf_length_input", "kidsLibraryShelfLengthInput"),
    ("بطاقة_حصص_قانون_شرقي_هادية", "qanun_lessons_sessions_card", "qanunLessonsCard"),
    ("لوحة_تجهيز_حقيبة_تخييم_جبلي", "mountain_camping_bag_board", "mountainCampingBagBoard"),
    ("بطاقة_استئجار_قاعة_إلقاء_مسرحي", "theatre_elocution_hall_card", "theatreElocutionHallCard"),
    ("لوحة_تنظيم_رفوف_كتب_مصورة_أطفال", "picture_books_shelves_board", "pictureBooksShelvesBoard"),
    ("بطاقة_ورش_تطريز_فلسطيني_هادية", "palestinian_embroidery_workshops_card", "palestinianEmbroideryCard"),
    ("لوحة_جرد_بكرات_خيط_صوف_شتوي", "wool_yarn_balls_board", "woolYarnBallsBoard"),
    ("بطاقة_ورش_شمع_عطري", "scented_candle_workshop_card", "scentedCandleWorkshopCard"),
    ("لوحة_متابعة_حفظ_أسماء_نجوم_سماء", "star_names_memorization_board", "starNamesMemorizationBoard"),
    ("بطاقة_رحلة_قارب_تجديف_نهري", "river_rowing_trip_card", "riverRowingTripCard"),
    ("لوحة_ترتيب_أزرار_خياطة_عتيقة", "vintage_sewing_buttons_board", "vintageSewingButtonsBoard"),
    ("بطاقة_حجز_قاعة_يوغا_صباحية", "morning_yoga_hall_card", "morningYogaHallCard"),
    ("لوحة_تجهيز_عدة_رسم_طبيعة_صامتة", "still_life_drawing_kit_board", "stillLifeDrawingKitBoard"),
    ("بطاقة_حجز_ملعب_كرة_يد_شاطئية", "beach_handball_court_hall_card", "beachHandballCourtCard"),
    ("لوحة_فحص_مراوح_سقف_منزلية", "ceiling_fan_check_board", "ceilingFanCheckBoard"),
]
WAVE_CF_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_CF_CONTAINER[_ar] = f"SahlWaveCF.{_java}"
    WAVE_CF_CONTAINER[_en] = f"SahlWaveCF.{_java}"
ANDROID_CF_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_cf(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات CF."""
    list_checks = {
        "رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية": validate_manuscript_restoration_budget,
        "manuscript_restoration_budget_cost_chart": validate_manuscript_restoration_budget,
        "رسم_هدف_صفحات_ترجمة_شعر_فارسي": validate_persian_poetry_lines,
        "persian_poetry_goal_chart": validate_persian_poetry_lines,
        "رسم_مؤشر_صفاء_ذهن_تأمل_فجري": validate_evening_attention,
        "dawn_meditation_clarity_chart": validate_evening_attention,
        "رسم_ساعات_خط_عربي_وزخرفة_هادية": validate_calligraphy_ornament,
        "calligraphy_ornament_chart": validate_calligraphy_ornament,
        "لوحة_تجهيز_حقيبة_تخييم_جبلي": validate_mountain_camping_bag,
        "mountain_camping_bag_board": validate_mountain_camping_bag,
        "لوحة_تنظيم_رفوف_كتب_مصورة_أطفال": validate_picture_books_shelves,
        "picture_books_shelves_board": validate_picture_books_shelves,
        "لوحة_جرد_بكرات_خيط_صوف_شتوي": validate_wool_yarn_balls,
        "wool_yarn_balls_board": validate_wool_yarn_balls,
        "لوحة_متابعة_حفظ_أسماء_نجوم_سماء": validate_star_names_memorization,
        "star_names_memorization_board": validate_star_names_memorization,
        "لوحة_ترتيب_أزرار_خياطة_عتيقة": validate_vintage_sewing_buttons,
        "vintage_sewing_buttons_board": validate_vintage_sewing_buttons,
        "لوحة_تجهيز_عدة_رسم_طبيعة_صامتة": validate_still_life_drawing_kit,
        "still_life_drawing_kit_board": validate_still_life_drawing_kit,
        "لوحة_فحص_مراوح_سقف_منزلية": validate_ceiling_fan_check,
        "ceiling_fan_check_board": validate_ceiling_fan_check,
    }
    option_checks = {
        "منتقي_عرض_قائمة_دروس_صوتية_جانبية": lambda v: audio_lesson_list_width_dp(v) >= 0,
        "audio_lesson_list_width_picker":
            lambda v: audio_lesson_list_width_dp(v) >= 0,
        "منتقي_استدارة_بطاقة_وصفة_مطبخ": lambda v: recipe_card_radius_dp(v) >= 0,
        "recipe_card_radius_picker": lambda v: recipe_card_radius_dp(v) >= 0,
        "منتقي_حشوة_صف_سجل_مصروفات": lambda v: expense_log_row_padding_dp(v) >= 0,
        "expense_log_row_padding_picker": lambda v: expense_log_row_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_شريط_أدوات_رسم": lambda v: drawing_toolbar_icon_size_dp(v) >= 0,
        "drawing_toolbar_icon_size_picker": lambda v: drawing_toolbar_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_قانون_شرقي_هادية", "qanun_lessons_sessions_card"), 1,
         lambda v: v > 0, "حصص الخط العربي لازم تكون موجبة"),
        (("بطاقة_استئجار_قاعة_إلقاء_مسرحي", "theatre_elocution_hall_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار قاعة الإلقاء المسرحي لازم 1..12"),
        (("بطاقة_ورش_تطريز_فلسطيني_هادية", "palestinian_embroidery_workshops_card"), 1,
         lambda v: v > 0, "ورش التطريز فلسطيني لازم تكون موجبة"),
        (("بطاقة_ورش_شمع_عطري", "scented_candle_workshop_card"), 1,
         lambda v: v > 0, "دروس العود لازم تكون موجبة"),
        (("بطاقة_رحلة_قارب_تجديف_نهري", "river_rowing_trip_card"), 1,
         lambda v: 1 <= v <= 30, "أشخاص رحلة المركب الشراعي لازم 1..30"),
        (("بطاقة_حجز_قاعة_يوغا_صباحية", "morning_yoga_hall_card"), 1,
         lambda v: 1 <= v <= 40, "مشاركو قاعة اليوغا لازم 1..40"),
        (("بطاقة_حجز_ملعب_كرة_يد_شاطئية", "beach_handball_court_hall_card"), 1,
         lambda v: 1 <= v <= 8, "ساعات حجز ملعب كرة اليد الشاطئية لازم 1..8"),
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
                if name in ("حقل_رمز_مشغل_ترميم_أيقونات",
                            "icon_restoration_studio_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_icon_restoration_studio(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_مشغل_ترميم_أيقونات رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_رف_مكتبة_أطفال_يدوي",
                            "kids_library_shelf_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول رف مكتبة الأطفال اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_cf_builtins(out=None, call_value=None):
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
        h = {"__uiCF": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiCF") in kinds:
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
     b_files_top) = chart("رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية",
                        validate_manuscript_restoration_budget, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_صفحات_ترجمة_شعر_فارسي",
                          validate_persian_poetry_lines, "فرق")
    (b_air, b_focus_index_value, b_air_update,
     b_focus_index_top) = chart("رسم_مؤشر_صفاء_ذهن_تأمل_فجري",
                         validate_evening_attention, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_خط_عربي_وزخرفة_هادية",
                           validate_calligraphy_ornament, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_قائمة_دروس_صوتية_جانبية",
                                   AUDIO_LESSON_LIST_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_بطاقة_وصفة_مطبخ",
                                 RECIPE_CARD_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_صف_سجل_مصروفات", EXPENSE_LOG_ROW_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_شريط_أدوات_رسم",
                                DRAWING_TOOLBAR_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_workshop(a, line):
        arity(a, 1, 3, "حقل_رمز_مشغل_ترميم_أيقونات", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_icon_restoration_studio(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مشغل ترميم الأيقونات لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_مشغل_ترميم_أيقونات: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_مشغل_ترميم_أيقونات", title=title,
                      value=value, __cb=cb)

    def b_workshop_set(a, line):
        arity(a, 2, 2, "عين_رمز_مشغل_ترميم_أيقونات", line)
        h = as_handle(a[0], ("حقل_رمز_مشغل_ترميم_أيقونات",),
                      "عين_رمز_مشغل_ترميم_أيقونات", line)
        raw = _text(a[1])
        value = normalize_icon_restoration_studio(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مشغل ترميم الأيقونات لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_height(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول رف مكتبة الأطفال لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول رف مكتبة الأطفال اليدوي لازم 80..200", line)
        return _norm(v)

    def _height_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": kids_library_shelf_length_label(v),
                "باقي": kids_library_shelf_length_left(v), "مدخلة": True}

    def b_parcel(a, line):
        arity(a, 1, 3, "حقل_طول_رف_مكتبة_أطفال_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_height(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_رف_مكتبة_أطفال_يدوي: {title} = "
             f"{_height_dict(v)['وصف']}]")
        return handle("حقل_طول_رف_مكتبة_أطفال_يدوي", title=title,
                      value=v, __cb=cb)

    def b_parcel_value(a, line):
        arity(a, 1, 1, "قيمة_طول_رف_مكتبة_أطفال", line)
        h = as_handle(a[0], ("حقل_طول_رف_مكتبة_أطفال_يدوي",),
                      "قيمة_طول_رف_مكتبة_أطفال", line)
        return _height_dict(h["value"])

    def b_parcel_set(a, line):
        arity(a, 2, 2, "عين_طول_رف_مكتبة_أطفال", line)
        h = as_handle(a[0], ("حقل_طول_رف_مكتبة_أطفال_يدوي",),
                      "عين_طول_رف_مكتبة_أطفال", line)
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
        "لوحة_تجهيز_حقيبة_تخييم_جبلي", validate_mountain_camping_bag, mountain_camping_bag_missing)
    (b_shelves, b_shelves_value, b_shelves_metric) = board(
        "لوحة_تنظيم_رفوف_كتب_مصورة_أطفال", validate_picture_books_shelves, picture_books_left)
    (b_wool, b_wool_yarn_balls_value, b_wool_metric) = board(
        "لوحة_جرد_بكرات_خيط_صوف_شتوي", validate_wool_yarn_balls, wool_yarn_balls_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أسماء_نجوم_سماء", validate_star_names_memorization, star_names_memorization_left)
    (b_buttons, b_buttons_value, b_buttons_metric) = board(
        "لوحة_ترتيب_أزرار_خياطة_عتيقة", validate_vintage_sewing_buttons, vintage_buttons_left)
    (b_picnic, b_still_life_drawing_kit_value, b_picnic_metric) = board(
        "لوحة_تجهيز_عدة_رسم_طبيعة_صامتة", validate_still_life_drawing_kit, still_life_drawing_kit_missing)
    (b_fan, b_fan_value, b_fan_metric) = board(
        "لوحة_فحص_مراوح_سقف_منزلية", validate_ceiling_fan_check,
        ceiling_fan_check_overdue)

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
        if kind == "بطاقة_حصص_قانون_شرقي_هادية":
            need(_num(s["حصص"]) > 0,
                 "حصص الخط العربي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص الخط العربي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص الخط العربي ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_قاعة_إلقاء_مسرحي":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار قاعة الإلقاء المسرحي لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض القاعة إلقاء مسرحي وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_تطريز_فلسطيني_هادية":
            need(_num(s["حصص"]) > 0,
                 "ورش التطريز فلسطيني لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش التطريز فلسطيني المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش التطريز فلسطيني ماينفعش سالباً")
        elif kind == "بطاقة_ورش_شمع_عطري":
            need(_num(s["حصص"]) > 0,
                 "دروس العود لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "دروس العود المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دروس العود ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_قارب_تجديف_نهري":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "أشخاص رحلة المركب الشراعي لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة المركب الشراعي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= river_rowing_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_قاعة_يوغا_صباحية":
            need(1 <= _num(s["مشاركون"]) <= 40,
                 "مشاركو قاعة اليوغا لازم 1..40")
            need(_num(s["سعر_مشارك"]) >= 0
                 and _num(s["جلسات"]) >= 0
                 and _num(s["سعر_جلسة"]) >= 0,
                 "أسعار قاعة اليوغا وجلساتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_ملعب_كرة_يد_شاطئية":
            need(1 <= _num(s["ساعات"]) <= 8,
                 "ساعات حجز ملعب كرة اليد الشاطئية لازم 1..8")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["ملاعب"]) > 0,
                 "سعر ساعة كرة اليد وعدد الملاعب لازم موجبين")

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

    (b_qanun, b_qanun_lessons_sessions_value, b_qanun_act,
     b_qanun_metric) = card(
        "بطاقة_حصص_قانون_شرقي_هادية",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": qanun_lessons_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": qanun_lessons_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: qanun_lessons_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_boat, b_boat_value, b_boat_act,
     b_boat_metric) = card(
        "بطاقة_استئجار_قاعة_إلقاء_مسرحي",
        ["ساعات", "سعر_ساعة", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": theatre_elocution_total(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "نصيب_قاعة": theatre_elocution_share(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: theatre_elocution_total(s["ساعات"], s["سعر_ساعة"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_تطريز_فلسطيني_هادية",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": palestinian_embroidery_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": palestinian_embroidery_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: palestinian_embroidery_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_candle, b_candle_value, b_candle_act,
     b_candle_metric) = card(
        "بطاقة_ورش_شمع_عطري",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": scented_candle_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_شمع_عطري": scented_candle_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: scented_candle_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_قارب_تجديف_نهري",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": river_rowing_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": river_rowing_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       river_rowing_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: river_rowing_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_yoga, b_yoga_value, b_yoga_act,
     b_yoga_metric) = card(
        "بطاقة_حجز_قاعة_يوغا_صباحية",
        ["مشاركون", "سعر_مشارك", "جلسات", "سعر_جلسة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مشاركون": int(_num(s["مشاركون"])),
                   "جلسات": int(_num(s["جلسات"])),
                   "إجمالي": morning_yoga_hall_total(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "نصيب_مشارك": morning_yoga_hall_share(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: morning_yoga_hall_total(s["مشاركون"], s["سعر_مشارك"],
                              s["جلسات"], s["سعر_جلسة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_beach_handball_court_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_ملعب_كرة_يد_شاطئية",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": beach_handball_court_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_ملعب": beach_handball_court_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: beach_handball_court_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_أدوات_ترميم_مخطوطات_ورقية"),
        (b_goal, "رسم_هدف_صفحات_ترجمة_شعر_فارسي"),
        (b_air, "رسم_مؤشر_صفاء_ذهن_تأمل_فجري"),
        (b_power, "رسم_ساعات_خط_عربي_وزخرفة_هادية"),
        (b_grid, "منتقي_عرض_قائمة_دروس_صوتية_جانبية"),
        (b_badge, "منتقي_استدارة_بطاقة_وصفة_مطبخ"),
        (b_header, "منتقي_حشوة_صف_سجل_مصروفات"),
        (b_playing, "منتقي_حجم_أيقونة_شريط_أدوات_رسم"),
        (b_workshop, "حقل_رمز_مشغل_ترميم_أيقونات"),
        (b_parcel, "حقل_طول_رف_مكتبة_أطفال_يدوي"),
        (b_qanun, "بطاقة_حصص_قانون_شرقي_هادية"),
        (b_tripbag, "لوحة_تجهيز_حقيبة_تخييم_جبلي"),
        (b_boat, "بطاقة_استئجار_قاعة_إلقاء_مسرحي"),
        (b_shelves, "لوحة_تنظيم_رفوف_كتب_مصورة_أطفال"),
        (b_pool, "بطاقة_ورش_تطريز_فلسطيني_هادية"),
        (b_wool, "لوحة_جرد_بكرات_خيط_صوف_شتوي"),
        (b_candle, "بطاقة_ورش_شمع_عطري"),
        (b_proverb, "لوحة_متابعة_حفظ_أسماء_نجوم_سماء"),
        (b_hallcard, "بطاقة_رحلة_قارب_تجديف_نهري"),
        (b_buttons, "لوحة_ترتيب_أزرار_خياطة_عتيقة"),
        (b_yoga, "بطاقة_حجز_قاعة_يوغا_صباحية"),
        (b_picnic, "لوحة_تجهيز_عدة_رسم_طبيعة_صامتة"),
        (b_studio, "بطاقة_حجز_ملعب_كرة_يد_شاطئية"),
        (b_fan, "لوحة_فحص_مراوح_سقف_منزلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_أدوات_ترميم_مخطوطات": b_files_value,
        "حدث_ميزانية_أدوات_ترميم_مخطوطات": b_files_update,
        "أكبر_بند_أدوات_ترميم_مخطوطات": b_files_top,
        "قيمة_هدف_ترجمة_شعر": b_goal_value,
        "حدث_هدف_ترجمة_شعر": b_goal_update,
        "أكبر_فرق_ترجمة": b_goal_top,
        "قيمة_صفاء_ذهن_تأمل_فجري": b_focus_index_value,
        "حدث_صفاء_ذهن_تأمل_فجري": b_air_update,
        "أعلى_صفاء_ذهن_تأمل_فجري": b_focus_index_top,
        "قيمة_خط_وزخرفة_يوم": b_power_value,
        "حدث_خط_وزخرفة": b_power_update,
        "أعلى_خط_وزخرفة_يوم": b_power_top,
        "قيمة_عرض_قائمة_دروس_صوتية": b_grid_value,
        "عين_عرض_قائمة_دروس_صوتية": b_grid_set,
        "عرض_قائمة_دروس_صوتية_منتقي": derived(b_grid_value,
                                     audio_lesson_list_width_dp),
        "قيمة_استدارة_بطاقة_وصفة": b_badge_value,
        "عين_استدارة_بطاقة_وصفة": b_badge_set,
        "استدارة_بطاقة_وصفة_منتقي": derived(b_badge_value, recipe_card_radius_dp),
        "قيمة_حشوة_صف_سجل_مصروفات": b_header_value,
        "عين_حشوة_صف_سجل_مصروفات": b_header_set,
        "حشوة_صف_سجل_مصروفات_منتقي": derived(b_header_value, expense_log_row_padding_dp),
        "قيمة_حجم_أيقونة_شريط_أدوات_رسم": b_playing_value,
        "عين_حجم_أيقونة_شريط_أدوات_رسم": b_playing_set,
        "حجم_أيقونة_شريط_أدوات_رسم_منتقي": derived(b_playing_value, drawing_toolbar_icon_size_dp),
        "قيمة_رمز_مشغل_ترميم_أيقونات": lambda a, line: as_handle(
            a[0], ("حقل_رمز_مشغل_ترميم_أيقونات",), "قيمة_رمز_مشغل_ترميم_أيقونات",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_مشغل_ترميم_أيقونات",
                                        line) else None,
        "عين_رمز_مشغل_ترميم_أيقونات": b_workshop_set,
        "هل_رمز_مشغل_ترميم_أيقونات_صحيح": lambda a, line: is_valid_icon_restoration_studio(
            as_handle(a[0], ("حقل_رمز_مشغل_ترميم_أيقونات",),
                      "هل_رمز_مشغل_ترميم_أيقونات_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_مشغل_ترميم_أيقونات_صحيح", line) else None,
        "قيمة_طول_رف_مكتبة_أطفال": b_parcel_value,
        "عين_طول_رف_مكتبة_أطفال": b_parcel_set,
        "وصف_طول_رف_مكتبة_أطفال_حقل": lambda a, line:
            b_parcel_value(a, line)["وصف"],
        "قيمة_حصص_قانون_شرقي_هادية": b_qanun_lessons_sessions_value,
        "احضر_حصة_قانون_شرقي": b_qanun_act,
        "باقي_قانون_شرقي_هادي_بطاقة": b_qanun_metric,
        "قيمة_حقيبة_تخييم_جبلي": b_tripbag_value,
        "جهز_غرض_تخييم_جبلي": add_amount(
            "لوحة_تجهيز_حقيبة_تخييم_جبلي", validate_mountain_camping_bag,
            "جاهز", "عدد", "جهز_غرض_تخييم_جبلي"),
        "ناقص_حقيبة_تخييم_جبلي_لوحة": b_tripbag_metric,
        "قيمة_قاعة_إلقاء": b_boat_value,
        "بدل_جاهزية_قاعة_إلقاء": b_boat_act,
        "إجمالي_قاعة_إلقاء_بطاقة": b_boat_metric,
        "قيمة_رفوف_كتب_مصورة": b_shelves_value,
        "رتب_رف_كتب_مصورة": add_amount(
            "لوحة_تنظيم_رفوف_كتب_مصورة_أطفال", validate_picture_books_shelves,
            "مرتبة", "رفوف", "رتب_رف_كتب_مصورة"),
        "باقي_رفوف_كتب_مصورة_لوحة": b_shelves_metric,
        "قيمة_ورش_تطريز_فلسطيني": b_pool_value,
        "احضر_ورشة_تطريز_فلسطيني": b_pool_act,
        "باقي_ورش_تطريز_فلسطيني_بطاقة": b_pool_metric,
        "قيمة_بكرات_خيط_صوف": b_wool_yarn_balls_value,
        "وفر_بكرة_خيط_صوف": add_amount(
            "لوحة_جرد_بكرات_خيط_صوف_شتوي", validate_wool_yarn_balls,
            "متوفر", "عدد", "وفر_بكرة_خيط_صوف"),
        "ناقص_بكرات_خيط_صوف_لوحة": b_wool_metric,
        "قيمة_ورش_شمع_عطري": b_candle_value,
        "احضر_ورشة_شمع_عطري": b_candle_act,
        "باقي_ورش_شمع_عطري_بطاقة": b_candle_metric,
        "قيمة_حفظ_أسماء_نجوم": b_proverb_value,
        "تقدم_اسم_نجم": add_amount(
            "لوحة_متابعة_حفظ_أسماء_نجوم_سماء", validate_star_names_memorization,
            "حفظت", "أسماء", "تقدم_اسم_نجم"),
        "باقي_أسماء_نجوم_لوحة": b_proverb_metric,
        "قيمة_قارب_تجديف": b_hallcard_value,
        "بدل_تأكيد_قارب_تجديف": b_hallcard_act,
        "باقي_قارب_تجديف_بطاقة": b_hallcard_metric,
        "قيمة_أزرار_خياطة_عتيقة": b_buttons_value,
        "رتب_زر_خياطة_عتيق": add_amount(
            "لوحة_ترتيب_أزرار_خياطة_عتيقة", validate_vintage_sewing_buttons,
            "مرتبة", "أزرار", "رتب_زر_خياطة_عتيق"),
        "باقي_أزرار_خياطة_لوحة": b_buttons_metric,
        "قيمة_قاعة_يوغا": b_yoga_value,
        "بدل_جاهزية_قاعة_يوغا": b_yoga_act,
        "إجمالي_قاعة_يوغا_بطاقة": b_yoga_metric,
        "قيمة_عدة_رسم_طبيعة_صامتة": b_still_life_drawing_kit_value,
        "جهز_غرض_رسم_طبيعة": add_amount(
            "لوحة_تجهيز_عدة_رسم_طبيعة_صامتة", validate_still_life_drawing_kit,
            "جاهز", "عدد", "جهز_غرض_رسم_طبيعة"),
        "ناقص_عدة_رسم_طبيعة_صامتة_لوحة": b_picnic_metric,
        "قيمة_ملعب_كرة_يد": b_beach_handball_court_value,
        "بدل_تأكيد_كرة_يد": b_studio_act,
        "إجمالي_كرة_يد_بطاقة": b_studio_metric,
        "قيمة_لوحة_مراوح_سقف": b_fan_value,
        "بدل_تم_فحص_مروحة": toggle_done(
            "لوحة_فحص_مراوح_سقف_منزلية", validate_ceiling_fan_check, True),
        "متأخرات_فحص_مراوح_لوحة": b_fan_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_أدوات_ترميم_مخطوطات", manuscript_restoration_budget_total, 1),
        ("حصة_بند_أدوات_ترميم_مخطوطات", manuscript_restoration_budget_share, 2),
        ("وصف_بند_أدوات_ترميم_مخطوطات", manuscript_restoration_budget_label, 2),
        ("فرق_صفحات_ترجمة", persian_poetry_lines_diff, 2),
        ("نسبة_انحراف_ترجمة", persian_poetry_lines_percent, 2),
        ("اتجاه_انحراف_ترجمة", persian_poetry_lines_direction, 2),
        ("تغير_صفاء_ذهن_تأمل_فجري", dawn_meditation_clarity_gain, 2),
        ("مستوى_صفاء_ذهن_تأمل_فجر", dawn_meditation_clarity_level, 1),
        ("متوسط_صفاء_ذهن_تأمل_فجري", dawn_meditation_clarity_average, 1),
        ("مجموع_خط_وزخرفة_يوم", calligraphy_ornament_day_total, 2),
        ("حصة_خط_وزخرفة", calligraphy_share, 2),
        ("حالة_خط_وزخرفة_يوم", calligraphy_ornament_day_state, 2),
        ("عرض_قائمة_دروس_صوتية_قيمة", audio_lesson_list_width_dp, 1),
        ("استدارة_بطاقة_وصفة_قيمة", recipe_card_radius_dp, 1),
        ("حشوة_صف_سجل_مصروفات_قيمة", expense_log_row_padding_dp, 1),
        ("حجم_أيقونة_شريط_أدوات_رسم_قيمة", drawing_toolbar_icon_size_dp, 1),
        ("نظف_رمز_مشغل_ترميم_أيقونات", normalize_icon_restoration_studio, 1),
        ("هل_رمز_مشغل_ترميم_أيقونات_شكلي", is_valid_icon_restoration_studio, 1),
        ("رقم_رمز_مشغل_ترميم_أيقونات", icon_restoration_studio_number, 1),
        ("وصف_طول_رف_مكتبة_أطفال_يدوي", kids_library_shelf_length_label, 1),
        ("باقي_عن_مرجع_رف_مكتبة_أطفال", kids_library_shelf_length_left, 1),
        ("حصص_قانون_شرقي_هادية_باقية", qanun_lessons_left, 2),
        ("سعر_حصة_قانون_هادية", qanun_lessons_price, 2),
        ("أغراض_تخييم_جبلي_ناقصة", mountain_camping_bag_missing, 1),
        ("نسبة_تجهيز_حقيبة_تخييم_جبلي", mountain_camping_bag_percent_calc, 1),
        ("إجمالي_استئجار_قاعة_إلقاء_مسرحي", theatre_elocution_total, 3),
        ("نصيب_قاعة_إلقاء", theatre_elocution_share, 3),
        ("رفوف_كتب_مصورة_باقية", picture_books_left, 1),
        ("نسبة_ترتيب_رفوف_كتب_مصورة", picture_books_percent, 1),
        ("ورش_تطريز_فلسطيني_باقية", palestinian_embroidery_left, 2),
        ("سعر_ورشة_تطريز_فلسطيني", palestinian_embroidery_price, 2),
        ("بكرات_خيط_صوف_ناقصة", wool_yarn_balls_missing, 1),
        ("نسبة_توفر_بكرات_خيط_صوف", wool_yarn_balls_percent, 1),
        ("ورش_شمع_عطري_باقية", scented_candle_left, 2),
        ("سعر_ورشة_شمع_عطري", scented_candle_price, 2),
        ("أسماء_نجوم_باقية", star_names_memorization_left, 1),
        ("نسبة_حفظ_أسماء_نجوم", star_names_memorization_percent, 1),
        ("إجمالي_قارب_تجديف_نهري", river_rowing_trip_total, 2),
        ("باقي_حساب_قارب_تجديف", river_rowing_trip_balance, 3),
        ("أزرار_خياطة_عتيقة_باقية", vintage_buttons_left, 1),
        ("نسبة_ترتيب_أزرار_خياطة", vintage_buttons_percent, 1),
        ("إجمالي_قاعة_يوغا_جلسات", morning_yoga_hall_total, 4),
        ("نصيب_مشارك_يوغا", morning_yoga_hall_share, 4),
        ("أغراض_رسم_طبيعة_ناقصة", still_life_drawing_kit_missing, 1),
        ("نسبة_تجهيز_رسم_طبيعة", still_life_drawing_kit_percent, 1),
        ("إجمالي_حجز_كرة_يد", beach_handball_court_total, 3),
        ("نصيب_ملعب_كرة_يد", beach_handball_court_share, 3),
        ("فحوص_مراوح_متأخرة", ceiling_fan_check_overdue, 1),
        ("أقرب_فحص_مروحة", ceiling_fan_check_next, 1),
        ("مكونات_أندرويد_سي_إف",
         lambda: list(ANDROID_CF_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
