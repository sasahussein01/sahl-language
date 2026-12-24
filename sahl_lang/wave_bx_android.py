"""موجة BX — أندرويد وتصميم: ميزانية أدوات تطعيم خشب بالصدف بحصة
وتراكمي وهدف أبيات زجل شعبي بفرق ونسبة انحراف ومؤشر
انتباه حفظ خرائط مسائي بمستوى وتغير عن أول مساء وساعات عزف
وتدوين (Canvas)، منتقيات عرض قائمة فصول كتاب جانبية واستدارة
شارة إنجاز وحشوة صف قائمة مهام وحجم أيقونة تبويب سفلي، حقلا
رمز مشغل زجاج معشق شكلي وطول طاولة قص قماش يدوي، وبطاقات ولوحات
زجاجية (حفر نحاس/حقيبة رحلة قطار ليلي/صالة ندوات/رفوف بهارات
مطبخ/نسيج يدوي/بكرات خيط حرير/عود شرقي/حفظ أمثال شعبية/مركب شراعي/
طوابع بريدية قديمة/اسكواش/عدة تصوير ليلي/بادمنتون/سخانات مياه
منزلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveBX.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
حفر نحاس ولا ورش نسيج يدوي ولا تأجير صالة ندوات أو مركب شراعي ولا حجز
اسكواش أو بادمنتون ولا دروس عود ولا فحص سخانات مياه
حقيقي، ومؤشر الانتباه وساعات العزف والتدوين أرقام معطاة
مش قياس انتباه فعلي ولا تتبع عزف. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز مشغل الزجاج المعشق تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول طاولة قص القماش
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

__all__ = ["WAVE_BX_ARITY", "WAVE_BX_CONTAINER", "check_wave_bx",
           "make_wave_bx_builtins", "shell_inlay_budget_total",
           "shell_inlay_budget_share", "shell_inlay_budget_label", "zajal_lines_diff",
           "zajal_lines_percent", "zajal_lines_direction", "evening_map_attention_gain",
           "evening_map_attention_level", "evening_map_attention_average",
           "playing_notation_day_total", "playing_share", "playing_notation_day_state",
           "book_chapter_list_width_dp", "achievement_badge_radius_dp",
           "task_list_row_padding_dp", "bottom_tab_icon_size_dp", "normalize_stained_glass_studio",
           "is_valid_stained_glass_studio", "stained_glass_studio_number", "fabric_cutting_table_length_label",
           "fabric_cutting_table_length_left", "copper_engraving_left", "copper_engraving_price",
           "night_train_bag_missing", "night_train_bag_percent_calc", "seminar_total",
           "seminar_share", "shelves_left", "shelves_percent",
           "hand_weaving_left", "hand_weaving_price",
           "silk_thread_spools_missing", "silk_thread_spools_percent", "oriental_oud_left",
           "oriental_oud_price", "folk_proverb_memorization_left", "folk_proverb_memorization_percent",
           "nile_sailboat_trip_total", "nile_sailboat_trip_balance", "stamps_left",
           "stamps_percent", "squash_hall_total", "squash_hall_share",
           "night_photography_kit_missing", "night_photography_kit_percent", "shuttlecock_court_total", "shuttlecock_court_share", "heater_check_overdue", "heater_check_next",
           "validate_shell_inlay_budget", "validate_zajal_lines",
           "validate_evening_attention", "validate_playing_notation",
           "validate_night_train_bag", "validate_spice_shelves",
           "validate_silk_thread_spools", "validate_folk_proverb_memorization",
           "validate_postage_stamps", "validate_night_photography_kit",
           "validate_water_heater_check", "ANDROID_BX_COMPONENTS",
           "BOOK_CHAPTER_LIST_WIDTHS", "ACHIEVEMENT_BADGE_RADII",
           "TASK_LIST_ROW_PADDINGS", "BOTTOM_TAB_ICON_SIZES"]

BOOK_CHAPTER_LIST_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("واسعة", 400)]
ACHIEVEMENT_BADGE_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
TASK_LIST_ROW_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("واسعة", 24)]
BOTTOM_TAB_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def shell_inlay_budget_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def shell_inlay_budget_share(count, total):
    """حصة بند أدوات التطعيم بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def shell_inlay_budget_label(count, total):
    share = shell_inlay_budget_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def zajal_lines_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def zajal_lines_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def zajal_lines_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def evening_map_attention_gain(first, current):
    """تحسن مؤشر الانتباه عن أول مساء بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def evening_map_attention_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def evening_map_attention_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def playing_notation_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def playing_share(playing, notation):
    total = playing_notation_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def playing_notation_day_state(playing, notation):
    total = playing_notation_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def book_chapter_list_width_dp(name):
    return _table(BOOK_CHAPTER_LIST_WIDTHS, name)


def achievement_badge_radius_dp(name):
    return _table(ACHIEVEMENT_BADGE_RADII, name)


def task_list_row_padding_dp(name):
    return _table(TASK_LIST_ROW_PADDINGS, name)


def bottom_tab_icon_size_dp(name):
    return _table(BOTTOM_TAB_ICON_SIZES, name)


def normalize_stained_glass_studio(value):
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


def is_valid_stained_glass_studio(value):
    return normalize_stained_glass_studio(value) != ""


def stained_glass_studio_number(value):
    code = normalize_stained_glass_studio(value)
    return int(code[3:]) if code else -1


def fabric_cutting_table_length_label(centimeters):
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


def fabric_cutting_table_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def copper_engraving_left(total, attended):
    return _session_left(total, attended)


def copper_engraving_price(total_price, total):
    return _session_price(total_price, total)


def seminar_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def seminar_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(seminar_total(amount, price_per_hour, kits)
                   / _num(kits))


def hand_weaving_left(total, attended):
    return _session_left(total, attended)


def hand_weaving_price(total_price, total):
    return _session_price(total_price, total)


def oriental_oud_left(total, used):
    return _session_left(total, used)


def oriental_oud_price(total_price, total):
    return _session_price(total_price, total)


def nile_sailboat_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def nile_sailboat_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, nile_sailboat_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def squash_hall_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def squash_hall_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(squash_hall_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def shuttlecock_court_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def shuttlecock_court_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(shuttlecock_court_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def night_train_bag_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def night_train_bag_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def shelves_left(items):
    return _left_percent(items, "رفوف", "مرتبة", "shelves", "sorted")[0]


def shelves_percent(items):
    return _left_percent(items, "رفوف", "مرتبة", "shelves", "sorted")[1]


def silk_thread_spools_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def silk_thread_spools_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def folk_proverb_memorization_left(items):
    return _left_percent(items, "أمثال", "حفظت",
                         "words", "mastered")[0]


def folk_proverb_memorization_percent(items):
    return _left_percent(items, "أمثال", "حفظت",
                         "words", "mastered")[1]


def stamps_left(items):
    return _left_percent(items, "طوابع", "مرتبة", "coins", "sorted")[0]


def stamps_percent(items):
    return _left_percent(items, "طوابع", "مرتبة", "coins", "sorted")[1]


def night_photography_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def night_photography_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def heater_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def heater_check_next(items):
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


def validate_shell_inlay_budget(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف", line,
                  [("مبلغ", "amount", 0)])
    total = shell_inlay_budget_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات التطعيم بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": shell_inlay_budget_share(count, total),
                    "تراكمي": shell_inlay_budget_share(cumulative, total),
                    "وصف": shell_inlay_budget_label(count, total)})
    return out


def validate_zajal_lines(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_أبيات_زجل_شعبي", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات الزجل وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات الزجل لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": zajal_lines_diff(goal, done),
                    "نسبة_انحراف": zajal_lines_percent(
                        goal, done),
                    "اتجاه": zajal_lines_direction(
                        goal, done)})
    return out


def validate_evening_attention(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_انتباه_حفظ_خرائط_مسائي", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الانتباه لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": evening_map_attention_gain(first, index),
                    "مستوى": evening_map_attention_level(index)})
    return out


def validate_playing_notation(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_عزف_وتدوين_هادية", line,
                  [("عزف", "playing", 0),
                   ("تدوين", "notation", 0)])
    out = []
    for r in words:
        playing, notation = _num(r["عزف"]), _num(r["تدوين"])
        if playing < 0 or notation < 0:
            raise SahlError(
                "ساعات العزف والتدوين ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "عزف": _norm(playing),
                    "تدوين": _norm(notation),
                    "مجموع": playing_notation_day_total(playing, notation),
                    "حصة_عزف": playing_share(
                        playing, notation),
                    "حالة": playing_notation_day_state(playing, notation)})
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


def validate_night_train_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_رحلة_قطار_ليلي", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض الرحلة البحرية لازم موجب والجاهز بين صفر والعدد")


def validate_spice_shelves(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_رفوف_بهارات_مطبخ", "رفوف", "مرتبة",
        "shelves", "sorted", 6,
        "رفوف بهارات المطبخ لازم موجبة والمرتبة بين صفر وعددها")


def validate_silk_thread_spools(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_بكرات_خيط_حرير", "عدد", "متوفر",
        "count", "available", 10,
        "عدد الألوان المائية لازم موجب والمتوفر بين صفر والعدد")


def validate_folk_proverb_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أمثال_شعبية_هادي", "أمثال", "حفظت",
        "words", "mastered", 24,
        "أمثال الأمثال_شعبية لازم موجبة والمحفوظة بين صفر وعددها")


def validate_postage_stamps(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_طوابع_بريدية_قديمة", "طوابع", "مرتبة",
        "coins", "sorted", 20,
        "طوابع بريدية قديمة لازم موجبة والمرتبة بين صفر وعددها")


def validate_night_photography_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تصوير_ليلي", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض الرسم الميداني لازم موجب والجاهز بين صفر والعدد")


def validate_water_heater_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_سخانات_مياه_منزلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص سخانات المياه لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_أدوات_تطعيم", "shell_inlay_budget_value", "shellInlayBudgetValue", 1, 1),
    ("حدث_ميزانية_أدوات_تطعيم", "update_shell_inlay_budget", "updateOilPaintBudget", 2, 2),
    ("أكبر_بند_أدوات_تطعيم", "shell_inlay_budget_biggest", "shellInlayBudgetBiggest", 1, 1),
    ("قيمة_هدف_زجل", "zajal_goal_value", "zajalGoalValue", 1, 1),
    ("حدث_هدف_زجل", "update_zajal_goal", "updateNovelGoal", 2, 2),
    ("أكبر_فرق_زجل", "zajal_lines_best", "zajalLinesBest", 1, 1),
    ("قيمة_انتباه_حفظ_خرائط_مسائي", "evening_map_attention_value", "eveningMapAttentionValue", 1, 1),
    ("حدث_انتباه_حفظ_خرائط_مسائي", "update_evening_map_attention", "updateMorningCodingFocus", 2, 2),
    ("أعلى_انتباه_حفظ_خرائط_مسائي", "evening_map_attention_top", "eveningMapAttentionTop", 1, 1),
    ("قيمة_عزف_وتدوين_يوم", "playing_notation_value", "playingNotationValue", 1, 1),
    ("حدث_عزف_وتدوين", "update_playing_notation", "updatePlayingNotation", 2, 2),
    ("أعلى_عزف_وتدوين_يوم", "playing_notation_peak_day", "playingNotationPeakDay", 1, 1),
    ("قيمة_عرض_قائمة_فصول", "book_chapter_list_width_value", "bookChapterListWidthValue", 1, 1),
    ("عين_عرض_قائمة_فصول", "set_book_chapter_list_width", "setBookChapterListWidth", 2, 2),
    ("عرض_قائمة_فصول_منتقي", "book_chapter_list_width_of", "bookChapterListWidthOf", 1, 1),
    ("قيمة_استدارة_شارة_إنجاز", "achievement_badge_radius_value", "achievementBadgeRadiusValue", 1, 1),
    ("عين_استدارة_شارة_إنجاز", "set_achievement_badge_radius", "setAchievementBadgeRadius", 2, 2),
    ("استدارة_شارة_إنجاز_منتقي", "achievement_badge_radius_of", "achievementBadgeRadiusOf", 1, 1),
    ("قيمة_حشوة_صف_قائمة_مهام", "task_list_row_padding_value", "taskListRowPaddingValue", 1, 1),
    ("عين_حشوة_صف_قائمة_مهام", "set_task_list_row_padding", "setTaskListRowPadding", 2, 2),
    ("حشوة_صف_قائمة_مهام_منتقي", "task_list_row_padding_of", "taskListRowPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_تبويب_سفلي", "bottom_tab_icon_size_value", "bottomTabIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_تبويب_سفلي", "set_bottom_tab_icon_size", "setBottomTabIconSize", 2, 2),
    ("حجم_أيقونة_تبويب_سفلي_منتقي", "bottom_tab_icon_size_of", "bottomTabIconSizeOf", 1, 1),
    ("قيمة_رمز_مشغل_زجاج_معشق", "stained_glass_studio_code_value", "stainedGlassStudioCodeValue", 1, 1),
    ("عين_رمز_مشغل_زجاج_معشق", "set_stained_glass_studio_code", "setStainedGlassStudioCode", 2, 2),
    ("هل_رمز_مشغل_زجاج_معشق_صحيح", "stained_glass_studio_code_valid", "stainedGlassStudioCodeValid", 1, 1),
    ("قيمة_طول_طاولة_قص_قماش", "fabric_cutting_table_length_value", "fabricCuttingTableLengthValue", 1, 1),
    ("عين_طول_طاولة_قص_قماش", "set_fabric_cutting_table_length", "setFabricCuttingTableLength", 2, 2),
    ("وصف_طول_طاولة_قص_قماش_حقل", "fabric_cutting_table_length_label_of", "fabricCuttingTableLengthLabelOf", 1, 1),
    ("قيمة_حصص_حفر_نحاس_هادية", "copper_engraving_sessions_value", "copper_engravingValue", 1, 1),
    ("احضر_حصة_حفر_نحاس_هادية", "attend_copper_engraving_session", "attendCopperEngraving", 1, 1),
    ("باقي_حفر_نحاس_هادي_بطاقة", "copper_engraving_sessions_left_of", "copper_engravingLeftOf", 1, 1),
    ("قيمة_حقيبة_رحلة_قطار_ليلي", "night_train_bag_value", "nightTrainBagValue", 1, 1),
    ("جهز_غرض_رحلة_قطار_ليلي", "prepare_night_train_item", "prepareNightTrainItem", 2, 3),
    ("ناقص_حقيبة_رحلة_قطار_ليلي_لوحة", "night_train_bag_missing_of", "nightTrainBagMissingOf", 1, 1),
    ("قيمة_صالة_ندوات", "seminar_hall_value", "seminarHallValue", 1, 1),
    ("بدل_جاهزية_صالة_ندوات", "toggle_seminar_hall_ready", "toggleSeminarHallReady", 1, 1),
    ("إجمالي_صالة_ندوات_بطاقة", "seminar_hall_total_of", "seminarHallTotalOf", 1, 1),
    ("قيمة_رفوف_بهارات", "spice_shelves_value", "spiceShelvesValue", 1, 1),
    ("رتب_رف_بهارات_مطبخ", "sort_spice_shelves", "sortSpiceShelves", 2, 3),
    ("باقي_رفوف_بهارات_لوحة", "spice_shelves_left_of", "spiceShelvesLeftOf", 1, 1),
    ("قيمة_ورش_نسيج_يدوي", "hand_weaving_workshops_value", "hand_weavingValue", 1, 1),
    ("احضر_ورشة_نسيج_يدوي", "attend_hand_weaving_lesson", "attendHandWeavingLesson", 1, 1),
    ("باقي_ورش_نسيج_يدوي_بطاقة", "hand_weaving_left_of", "hand_weavingLeftOf", 1, 1),
    ("قيمة_بكرات_خيط_حرير", "silk_thread_spools_value", "silkThreadSpoolsValue", 1, 1),
    ("وفر_بكرة_خيط_حرير", "stock_silk_thread_spools", "stockSilkThreadSpools", 2, 3),
    ("ناقص_بكرات_خيط_حرير_لوحة", "silk_thread_spools_missing_of", "silkThreadSpoolsMissingOf", 1, 1),
    ("قيمة_دروس_عود_شرقي", "oriental_oud_lesson_value", "orientalOudValue", 1, 1),
    ("احضر_درس_عود_شرقي", "attend_oriental_oud_lesson", "attendOrientalOudWorkshop", 1, 1),
    ("باقي_دروس_عود_شرقي_بطاقة", "oriental_oud_left_of", "orientalOudLeftOf", 1, 1),
    ("قيمة_حفظ_أمثال_شعبية_هادي", "folk_proverb_memorization_value", "folkProverbMemorizationValue", 1, 1),
    ("تقدم_مثل_شعبي", "advance_folk_proverb_memorization_word", "advanceFolkProverbMemorizationWord", 2, 3),
    ("باقي_أمثال_شعبية_لوحة", "folk_proverb_memorization_left_of", "folkProverbMemorizationLeftOf", 1, 1),
    ("قيمة_مركب_شراعي", "nile_sailboat_trip_value", "nileSailboatTripValue", 1, 1),
    ("بدل_تأكيد_مركب_شراعي", "toggle_nile_sailboat_trip_confirm", "toggleNileSailboatTripConfirm", 1, 1),
    ("باقي_مركب_شراعي_بطاقة", "nile_sailboat_trip_balance_of", "nileSailboatTripBalanceOf", 1, 1),
    ("قيمة_طوابع_بريدية_قديمة", "postage_stamps_value", "postageStampsValue", 1, 1),
    ("رتب_طابع_بريدي_قديم", "sort_postage_stamps", "sortPostageStamps", 2, 3),
    ("باقي_طوابع_بريدية_لوحة", "postage_stamps_left_of", "postageStampsLeftOf", 1, 1),
    ("قيمة_صالة_اسكواش", "squash_hall_value", "squashHallValue", 1, 1),
    ("بدل_جاهزية_صالة_اسكواش", "toggle_squash_hall_ready", "toggleSquashHallReady", 1, 1),
    ("إجمالي_صالة_اسكواش_بطاقة", "squash_hall_total_of", "squashHallTotalOf", 1, 1),
    ("قيمة_عدة_تصوير_ليلي", "night_photography_kit_value", "nightPhotographyKitValue", 1, 1),
    ("جهز_غرض_تصوير_ليلي", "prepare_night_photography_item", "prepareNightPhotographyItem", 2, 3),
    ("ناقص_عدة_تصوير_ليلي_لوحة", "night_photography_kit_missing_of", "nightPhotographyKitMissingOf", 1, 1),
    ("قيمة_ملعب_بادمنتون", "shuttlecock_court_value", "shuttlecockCourtValue", 1, 1),
    ("بدل_تأكيد_بادمنتون", "toggle_shuttlecock_court_confirm", "toggleShuttlecockCourtConfirm", 1, 1),
    ("إجمالي_بادمنتون_بطاقة", "shuttlecock_court_total_of", "shuttlecockCourtTotalOf", 1, 1),
    ("قيمة_لوحة_سخانات_مياه_منزلية", "water_heater_check_value", "waterHeaterCheckValue", 1, 1),
    ("بدل_تم_فحص_سخان", "toggle_water_heater_check_done", "toggleWaterHeaterCheckDone", 2, 2),
    ("متأخرات_فحص_سخانات_لوحة", "water_heater_check_overdue_of", "waterHeaterCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_أدوات_تطعيم", "shell_inlay_budget_total", "shellInlayBudgetTotal", 1, 1),
    ("حصة_بند_أدوات_تطعيم", "shell_inlay_budget_share", "shellInlayBudgetShare", 2, 2),
    ("وصف_بند_أدوات_تطعيم", "shell_inlay_budget_label", "shellInlayBudgetLabel", 2, 2),
    ("فرق_أبيات_زجل", "zajal_lines_diff", "zajalLinesDiff", 2, 2),
    ("نسبة_انحراف_زجل", "zajal_lines_percent", "zajalLinesPercent", 2, 2),
    ("اتجاه_انحراف_زجل", "zajal_lines_direction", "zajalLinesDirection", 2, 2),
    ("تغير_انتباه_حفظ_خرائط_مسائي", "evening_map_attention_gain", "eveningMapAttentionGain", 2, 2),
    ("مستوى_انتباه_حفظ_خرائط_مسا", "evening_map_attention_level", "eveningMapAttentionLevel", 1, 1),
    ("متوسط_انتباه_حفظ_خرائط_مسائي", "evening_map_attention_average", "eveningMapAttentionAverage", 1, 1),
    ("مجموع_عزف_وتدوين_يوم", "playing_notation_day_total", "playingNotationDayTotal", 2, 2),
    ("حصة_عزف", "playing_share", "playingShare", 2, 2),
    ("حالة_عزف_وتدوين_يوم", "playing_notation_day_state", "playingNotationDayState", 2, 2),
    ("عرض_قائمة_فصول_قيمة", "book_chapter_list_width_dp", "bookChapterListWidthDp", 1, 1),
    ("استدارة_شارة_إنجاز_قيمة", "achievement_badge_radius_dp", "achievementBadgeRadiusDp", 1, 1),
    ("حشوة_صف_قائمة_مهام_قيمة", "task_list_row_padding_dp", "taskListRowPaddingDp", 1, 1),
    ("حجم_أيقونة_تبويب_سفلي_قيمة", "bottom_tab_icon_size_dp", "bottomTabIconSizeDp", 1, 1),
    ("نظف_رمز_مشغل_زجاج_معشق", "normalize_stained_glass_studio_code", "normalizeStainedGlassStudioCode", 1, 1),
    ("هل_رمز_مشغل_زجاج_معشق_شكلي", "is_valid_stained_glass_studio_code", "isValidStainedGlassStudioCode", 1, 1),
    ("رقم_رمز_مشغل_زجاج_معشق", "stained_glass_studio_code_number", "stainedGlassStudioCodeNumber", 1, 1),
    ("وصف_طول_طاولة_قص_قماش_يدوي", "fabric_cutting_table_length_label", "fabricCuttingTableLengthLabel", 1, 1),
    ("باقي_عن_مرجع_طاولة_قص_قماش", "fabric_cutting_table_length_left", "fabricCuttingTableLengthLeft", 1, 1),
    ("حصص_حفر_نحاس_هادية_باقية", "copper_engraving_sessions_remaining", "copperEngravingSessionsLeft", 2, 2),
    ("سعر_حصة_حفر_هادية", "copper_engraving_class_price", "copperEngravingSessionPrice", 2, 2),
    ("أغراض_رحلة_قطار_ليلي_ناقصة", "night_train_items_missing", "nightTrainItemsMissing", 1, 1),
    ("نسبة_تجهيز_حقيبة_رحلة_قطار_ليلي", "night_train_bag_percent", "nightTrainBagPercent", 1, 1),
    ("إجمالي_استئجار_صالة_ندوات_صغيرة", "seminar_hall_total", "seminarHallTotal", 3, 3),
    ("نصيب_صالة_ندوات", "seminar_hall_share", "seminarHallShare", 3, 3),
    ("رفوف_بهارات_باقية", "spice_shelves_left", "spiceShelvesLeft", 1, 1),
    ("نسبة_ترتيب_رفوف_بهارات", "spice_shelves_percent", "spiceShelvesPercent", 1, 1),
    ("ورش_نسيج_يدوي_باقية", "hand_weaving_left", "hand_weavingLeft", 2, 2),
    ("سعر_ورشة_نسيج_يدوي", "hand_weaving_price", "hand_weavingPrice", 2, 2),
    ("بكرات_خيط_حرير_ناقصة", "silk_thread_spools_missing", "silkThreadSpoolsMissing", 1, 1),
    ("نسبة_توفر_بكرات_خيط_حرير", "silk_thread_spools_stock_percent", "silkThreadSpoolsStockPercent", 1, 1),
    ("دروس_عود_شرقي_باقية", "oriental_oud_lessons_left", "orientalOudWorkshopsLeft", 2, 2),
    ("سعر_درس_عود_شرقي", "oriental_oud_lesson_price", "orientalOudWorkshopPrice", 2, 2),
    ("أمثال_شعبية_باقية", "folk_proverb_memorization_words_left", "folkProverbMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أمثال_شعبية_هادي", "folk_proverb_memorization_percent", "folkProverbMemorizationPercent", 1, 1),
    ("إجمالي_مركب_شراعي_هادي", "nile_sailboat_trip_total", "nileSailboatTripTotal", 2, 2),
    ("باقي_حساب_مركب_شراعي", "nile_sailboat_trip_balance", "nileSailboatTripBalance", 3, 3),
    ("طوابع_بريدية_قديمة_باقية", "postage_stamps_left", "postageStampsLeft", 1, 1),
    ("نسبة_ترتيب_طوابع_بريدية", "postage_stamps_percent", "postageStampsPercent", 1, 1),
    ("إجمالي_صالة_اسكواش_جولات", "squash_hall_total", "squashHallTotal", 4, 4),
    ("نصيب_لاعب_اسكواش", "squash_hall_player_share", "squashHallPassengerShare", 4, 4),
    ("أغراض_تصوير_ليلي_ناقصة", "night_photography_items_missing", "nightPhotographyItemsMissing", 1, 1),
    ("نسبة_تجهيز_تصوير_ليلي", "night_photography_kit_percent", "nightPhotographyKitPercent", 1, 1),
    ("إجمالي_حجز_بادمنتون", "shuttlecock_court_total", "shuttlecockCourtTotal", 3, 3),
    ("نصيب_ملعب_بادمنتون", "shuttlecock_court_share", "shuttlecockCourtShare", 3, 3),
    ("فحوص_سخانات_متأخرة", "water_heater_checks_overdue", "waterHeaterChecksOverdue", 1, 1),
    ("أقرب_فحص_سخان", "water_heater_check_next", "waterHeaterCheckNext", 1, 1),
    ("مكونات_أندرويد_بي_إكس", "android_bx_components", "androidBxComponents", 0, 0),
]
WAVE_BX_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_BX_ARITY[_ar] = (_lo, _hi, f"SahlWaveBX.{_java}")
    WAVE_BX_ARITY[_en] = (_lo, _hi, f"SahlWaveBX.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف", "shell_inlay_budget_cost_chart", "shellInlayBudgetCostChart"),
    ("رسم_هدف_أبيات_زجل_شعبي", "zajal_goal_chart", "zajalGoalChart"),
    ("رسم_مؤشر_انتباه_حفظ_خرائط_مسائي", "evening_map_attention_chart", "eveningMapAttentionChart"),
    ("رسم_ساعات_عزف_وتدوين_هادية", "playing_notation_chart", "playingNotationChart"),
    ("منتقي_عرض_قائمة_فصول_كتاب_جانبية", "book_chapter_list_width_picker", "bookChapterListWidthPicker"),
    ("منتقي_استدارة_شارة_إنجاز_هادية", "achievement_badge_radius_picker", "achievementBadgeRadiusPicker"),
    ("منتقي_حشوة_صف_قائمة_مهام", "task_list_row_padding_picker", "taskListRowPaddingPicker"),
    ("منتقي_حجم_أيقونة_تبويب_سفلي_هادية", "bottom_tab_icon_size_picker", "bottomTabIconSizePicker"),
    ("حقل_رمز_مشغل_زجاج_معشق", "stained_glass_studio_code_input", "stainedGlassStudioCodeInput"),
    ("حقل_طول_طاولة_قص_قماش_يدوي", "fabric_cutting_table_length_input", "fabricCuttingTableLengthInput"),
    ("بطاقة_حصص_حفر_نحاس_هادية", "copper_engraving_sessions_card", "copper_engravingCard"),
    ("لوحة_تجهيز_حقيبة_رحلة_قطار_ليلي", "night_train_bag_board", "nightTrainBagBoard"),
    ("بطاقة_استئجار_صالة_ندوات_صغيرة", "seminar_hall_card", "seminarHallCard"),
    ("لوحة_تنظيم_رفوف_بهارات_مطبخ", "spice_shelves_board", "spiceShelvesBoard"),
    ("بطاقة_ورش_نسيج_يدوي_هادية", "hand_weaving_workshops_card", "handWeavingLessonsCard"),
    ("لوحة_جرد_بكرات_خيط_حرير", "silk_thread_spools_board", "silkThreadSpoolsBoard"),
    ("بطاقة_دروس_عود_شرقي", "oriental_oud_lesson_card", "orientalOudWorkshopCard"),
    ("لوحة_متابعة_حفظ_أمثال_شعبية_هادي", "folk_proverb_memorization_board", "folkProverbMemorizationBoard"),
    ("بطاقة_رحلة_مركب_شراعي_هادية", "nile_sailboat_trip_card", "nileSailboatTripCard"),
    ("لوحة_ترتيب_طوابع_بريدية_قديمة", "postage_stamps_board", "postageStampsBoard"),
    ("بطاقة_حجز_صالة_اسكواش_هادية", "squash_hall_card", "squashHallCard"),
    ("لوحة_تجهيز_عدة_تصوير_ليلي", "night_photography_kit_board", "nightPhotographyKitBoard"),
    ("بطاقة_حجز_ملعب_بادمنتون", "shuttlecock_court_hall_card", "shuttlecockCourtCourtCard"),
    ("لوحة_فحص_سخانات_مياه_منزلية", "water_heater_check_board", "waterHeaterCheckBoard"),
]
WAVE_BX_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_BX_CONTAINER[_ar] = f"SahlWaveBX.{_java}"
    WAVE_BX_CONTAINER[_en] = f"SahlWaveBX.{_java}"
ANDROID_BX_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_bx(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات BX."""
    list_checks = {
        "رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف": validate_shell_inlay_budget,
        "shell_inlay_budget_cost_chart": validate_shell_inlay_budget,
        "رسم_هدف_أبيات_زجل_شعبي": validate_zajal_lines,
        "zajal_goal_chart": validate_zajal_lines,
        "رسم_مؤشر_انتباه_حفظ_خرائط_مسائي": validate_evening_attention,
        "evening_map_attention_chart": validate_evening_attention,
        "رسم_ساعات_عزف_وتدوين_هادية": validate_playing_notation,
        "playing_notation_chart": validate_playing_notation,
        "لوحة_تجهيز_حقيبة_رحلة_قطار_ليلي": validate_night_train_bag,
        "night_train_bag_board": validate_night_train_bag,
        "لوحة_تنظيم_رفوف_بهارات_مطبخ": validate_spice_shelves,
        "spice_shelves_board": validate_spice_shelves,
        "لوحة_جرد_بكرات_خيط_حرير": validate_silk_thread_spools,
        "silk_thread_spools_board": validate_silk_thread_spools,
        "لوحة_متابعة_حفظ_أمثال_شعبية_هادي": validate_folk_proverb_memorization,
        "folk_proverb_memorization_board": validate_folk_proverb_memorization,
        "لوحة_ترتيب_طوابع_بريدية_قديمة": validate_postage_stamps,
        "postage_stamps_board": validate_postage_stamps,
        "لوحة_تجهيز_عدة_تصوير_ليلي": validate_night_photography_kit,
        "night_photography_kit_board": validate_night_photography_kit,
        "لوحة_فحص_سخانات_مياه_منزلية": validate_water_heater_check,
        "water_heater_check_board": validate_water_heater_check,
    }
    option_checks = {
        "منتقي_عرض_قائمة_فصول_كتاب_جانبية": lambda v: book_chapter_list_width_dp(v) >= 0,
        "book_chapter_list_width_picker":
            lambda v: book_chapter_list_width_dp(v) >= 0,
        "منتقي_استدارة_شارة_إنجاز_هادية": lambda v: achievement_badge_radius_dp(v) >= 0,
        "achievement_badge_radius_picker": lambda v: achievement_badge_radius_dp(v) >= 0,
        "منتقي_حشوة_صف_قائمة_مهام": lambda v: task_list_row_padding_dp(v) >= 0,
        "task_list_row_padding_picker": lambda v: task_list_row_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_تبويب_سفلي_هادية": lambda v: bottom_tab_icon_size_dp(v) >= 0,
        "bottom_tab_icon_size_picker": lambda v: bottom_tab_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_حفر_نحاس_هادية", "copper_engraving_sessions_card"), 1,
         lambda v: v > 0, "حصص الخط العربي لازم تكون موجبة"),
        (("بطاقة_استئجار_صالة_ندوات_صغيرة", "seminar_hall_card"), 1,
         lambda v: 1 <= v <= 12, "عروض استئجار الصالة ندوات لازم 1..12"),
        (("بطاقة_ورش_نسيج_يدوي_هادية", "hand_weaving_workshops_card"), 1,
         lambda v: v > 0, "ورش النسيج يدوي لازم تكون موجبة"),
        (("بطاقة_دروس_عود_شرقي", "oriental_oud_lesson_card"), 1,
         lambda v: v > 0, "دروس العود لازم تكون موجبة"),
        (("بطاقة_رحلة_مركب_شراعي_هادية", "nile_sailboat_trip_card"), 1,
         lambda v: 1 <= v <= 30, "أشخاص رحلة المركب الشراعي لازم 1..30"),
        (("بطاقة_حجز_صالة_اسكواش_هادية", "squash_hall_card"), 1,
         lambda v: 1 <= v <= 40, "لاعبو صالة الاسكواش لازم 1..40"),
        (("بطاقة_حجز_ملعب_بادمنتون", "shuttlecock_court_hall_card"), 1,
         lambda v: 1 <= v <= 8, "ساعات حجز تنس الطاولة لازم 1..8"),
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
                if name in ("حقل_رمز_مشغل_زجاج_معشق",
                            "stained_glass_studio_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_stained_glass_studio(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_مشغل_زجاج_معشق رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_طاولة_قص_قماش_يدوي",
                            "fabric_cutting_table_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول طاولة قص القماش اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_bx_builtins(out=None, call_value=None):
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
        h = {"__uiBX": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiBX") in kinds:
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
     b_files_top) = chart("رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف",
                        validate_shell_inlay_budget, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_أبيات_زجل_شعبي",
                          validate_zajal_lines, "فرق")
    (b_air, b_focus_index_value, b_air_update,
     b_focus_index_top) = chart("رسم_مؤشر_انتباه_حفظ_خرائط_مسائي",
                         validate_evening_attention, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_عزف_وتدوين_هادية",
                           validate_playing_notation, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_قائمة_فصول_كتاب_جانبية",
                                   BOOK_CHAPTER_LIST_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_شارة_إنجاز_هادية",
                                 ACHIEVEMENT_BADGE_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_صف_قائمة_مهام", TASK_LIST_ROW_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_تبويب_سفلي_هادية",
                                BOTTOM_TAB_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_workshop(a, line):
        arity(a, 1, 3, "حقل_رمز_مشغل_زجاج_معشق", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_stained_glass_studio(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مشغل الزجاج المعشق لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_مشغل_زجاج_معشق: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_مشغل_زجاج_معشق", title=title,
                      value=value, __cb=cb)

    def b_workshop_set(a, line):
        arity(a, 2, 2, "عين_رمز_مشغل_زجاج_معشق", line)
        h = as_handle(a[0], ("حقل_رمز_مشغل_زجاج_معشق",),
                      "عين_رمز_مشغل_زجاج_معشق", line)
        raw = _text(a[1])
        value = normalize_stained_glass_studio(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مشغل الزجاج المعشق لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_height(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول طاولة قص القماش لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول طاولة قص القماش اليدوي لازم 80..200", line)
        return _norm(v)

    def _height_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": fabric_cutting_table_length_label(v),
                "باقي": fabric_cutting_table_length_left(v), "مدخلة": True}

    def b_parcel(a, line):
        arity(a, 1, 3, "حقل_طول_طاولة_قص_قماش_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_height(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_طاولة_قص_قماش_يدوي: {title} = "
             f"{_height_dict(v)['وصف']}]")
        return handle("حقل_طول_طاولة_قص_قماش_يدوي", title=title,
                      value=v, __cb=cb)

    def b_parcel_value(a, line):
        arity(a, 1, 1, "قيمة_طول_طاولة_قص_قماش", line)
        h = as_handle(a[0], ("حقل_طول_طاولة_قص_قماش_يدوي",),
                      "قيمة_طول_طاولة_قص_قماش", line)
        return _height_dict(h["value"])

    def b_parcel_set(a, line):
        arity(a, 2, 2, "عين_طول_طاولة_قص_قماش", line)
        h = as_handle(a[0], ("حقل_طول_طاولة_قص_قماش_يدوي",),
                      "عين_طول_طاولة_قص_قماش", line)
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
        "لوحة_تجهيز_حقيبة_رحلة_قطار_ليلي", validate_night_train_bag, night_train_bag_missing)
    (b_shelves, b_shelves_value, b_shelves_metric) = board(
        "لوحة_تنظيم_رفوف_بهارات_مطبخ", validate_spice_shelves, shelves_left)
    (b_stained_glass, b_silk_thread_spools_value, b_stained_glass_metric) = board(
        "لوحة_جرد_بكرات_خيط_حرير", validate_silk_thread_spools, silk_thread_spools_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أمثال_شعبية_هادي", validate_folk_proverb_memorization, folk_proverb_memorization_left)
    (b_homelib, b_postcard_value, b_homelib_metric) = board(
        "لوحة_ترتيب_طوابع_بريدية_قديمة", validate_postage_stamps, stamps_left)
    (b_picnic, b_night_photography_kit_value, b_picnic_metric) = board(
        "لوحة_تجهيز_عدة_تصوير_ليلي", validate_night_photography_kit, night_photography_kit_missing)
    (b_aircon, b_aircon_value, b_aircon_metric) = board(
        "لوحة_فحص_سخانات_مياه_منزلية", validate_water_heater_check,
        heater_check_overdue)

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
        if kind == "بطاقة_حصص_حفر_نحاس_هادية":
            need(_num(s["حصص"]) > 0,
                 "حصص الخط العربي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص الخط العربي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص الخط العربي ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_صالة_ندوات_صغيرة":
            need(1 <= _num(s["عروض"]) <= 12,
                 "عروض استئجار الصالة ندوات لازم 1..12")
            need(_num(s["سعر_عرض"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض الصالة ندوات وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_نسيج_يدوي_هادية":
            need(_num(s["حصص"]) > 0,
                 "ورش النسيج يدوي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش النسيج يدوي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش النسيج يدوي ماينفعش سالباً")
        elif kind == "بطاقة_دروس_عود_شرقي":
            need(_num(s["حصص"]) > 0,
                 "دروس العود لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "دروس العود المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دروس العود ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_مركب_شراعي_هادية":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "أشخاص رحلة المركب الشراعي لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة المركب الشراعي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= nile_sailboat_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_صالة_اسكواش_هادية":
            need(1 <= _num(s["لاعبون"]) <= 40,
                 "لاعبو صالة الاسكواش لازم 1..40")
            need(_num(s["سعر_لاعب"]) >= 0
                 and _num(s["جولات"]) >= 0
                 and _num(s["سعر_جولة"]) >= 0,
                 "أسعار صالة الاسكواش وجولاتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_ملعب_بادمنتون":
            need(1 <= _num(s["ساعات"]) <= 8,
                 "ساعات حجز تنس الطاولة لازم 1..8")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["طاولات"]) > 0,
                 "سعر ساعة تنس الطاولة وعدد الطاولات لازم موجبين")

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

    (b_copper, b_copper_engraving_sessions_value, b_copper_act,
     b_copper_metric) = card(
        "بطاقة_حصص_حفر_نحاس_هادية",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": copper_engraving_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": copper_engraving_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: copper_engraving_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_boat, b_boat_value, b_boat_act,
     b_boat_metric) = card(
        "بطاقة_استئجار_صالة_ندوات_صغيرة",
        ["عروض", "سعر_عرض", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "عروض": int(_num(s["عروض"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": seminar_total(
                       s["عروض"], s["سعر_عرض"], s["قاعات"]),
                   "نصيب_قاعة": seminar_share(
                       s["عروض"], s["سعر_عرض"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: seminar_total(s["عروض"], s["سعر_عرض"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_نسيج_يدوي_هادية",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": hand_weaving_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": hand_weaving_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: hand_weaving_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_pilates, b_stained_glass_value, b_pilates_act,
     b_pilates_metric) = card(
        "بطاقة_دروس_عود_شرقي",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": oriental_oud_left(s["حصص"], s["حضر"]),
                   "سعر_درس_عود_شرقي": oriental_oud_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: oriental_oud_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_مركب_شراعي_هادية",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": nile_sailboat_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": nile_sailboat_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       nile_sailboat_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: nile_sailboat_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_sailboat, b_sailboat_value, b_sailboat_act,
     b_sailboat_metric) = card(
        "بطاقة_حجز_صالة_اسكواش_هادية",
        ["لاعبون", "سعر_لاعب", "جولات", "سعر_جولة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "لاعبون": int(_num(s["لاعبون"])),
                   "جولات": int(_num(s["جولات"])),
                   "إجمالي": squash_hall_total(
                       s["لاعبون"], s["سعر_لاعب"], s["جولات"],
                       s["سعر_جولة"]),
                   "نصيب_لاعب": squash_hall_share(
                       s["لاعبون"], s["سعر_لاعب"], s["جولات"],
                       s["سعر_جولة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: squash_hall_total(s["لاعبون"], s["سعر_لاعب"],
                              s["جولات"], s["سعر_جولة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_shuttlecock_court_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_ملعب_بادمنتون",
        ["ساعات", "سعر_ساعة", "طاولات", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "طاولات": int(_num(s["طاولات"])),
                   "إجمالي": shuttlecock_court_total(
                       s["ساعات"], s["سعر_ساعة"], s["طاولات"]),
                   "نصيب_طاولة": shuttlecock_court_share(
                       s["ساعات"], s["سعر_ساعة"], s["طاولات"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: shuttlecock_court_total(s["ساعات"], s["سعر_ساعة"],
                               s["طاولات"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_أدوات_تطعيم_خشب_بالصدف"),
        (b_goal, "رسم_هدف_أبيات_زجل_شعبي"),
        (b_air, "رسم_مؤشر_انتباه_حفظ_خرائط_مسائي"),
        (b_power, "رسم_ساعات_عزف_وتدوين_هادية"),
        (b_grid, "منتقي_عرض_قائمة_فصول_كتاب_جانبية"),
        (b_badge, "منتقي_استدارة_شارة_إنجاز_هادية"),
        (b_header, "منتقي_حشوة_صف_قائمة_مهام"),
        (b_playing, "منتقي_حجم_أيقونة_تبويب_سفلي_هادية"),
        (b_workshop, "حقل_رمز_مشغل_زجاج_معشق"),
        (b_parcel, "حقل_طول_طاولة_قص_قماش_يدوي"),
        (b_copper, "بطاقة_حصص_حفر_نحاس_هادية"),
        (b_tripbag, "لوحة_تجهيز_حقيبة_رحلة_قطار_ليلي"),
        (b_boat, "بطاقة_استئجار_صالة_ندوات_صغيرة"),
        (b_shelves, "لوحة_تنظيم_رفوف_بهارات_مطبخ"),
        (b_pool, "بطاقة_ورش_نسيج_يدوي_هادية"),
        (b_stained_glass, "لوحة_جرد_بكرات_خيط_حرير"),
        (b_pilates, "بطاقة_دروس_عود_شرقي"),
        (b_proverb, "لوحة_متابعة_حفظ_أمثال_شعبية_هادي"),
        (b_hallcard, "بطاقة_رحلة_مركب_شراعي_هادية"),
        (b_homelib, "لوحة_ترتيب_طوابع_بريدية_قديمة"),
        (b_sailboat, "بطاقة_حجز_صالة_اسكواش_هادية"),
        (b_picnic, "لوحة_تجهيز_عدة_تصوير_ليلي"),
        (b_studio, "بطاقة_حجز_ملعب_بادمنتون"),
        (b_aircon, "لوحة_فحص_سخانات_مياه_منزلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_أدوات_تطعيم": b_files_value,
        "حدث_ميزانية_أدوات_تطعيم": b_files_update,
        "أكبر_بند_أدوات_تطعيم": b_files_top,
        "قيمة_هدف_زجل": b_goal_value,
        "حدث_هدف_زجل": b_goal_update,
        "أكبر_فرق_زجل": b_goal_top,
        "قيمة_انتباه_حفظ_خرائط_مسائي": b_focus_index_value,
        "حدث_انتباه_حفظ_خرائط_مسائي": b_air_update,
        "أعلى_انتباه_حفظ_خرائط_مسائي": b_focus_index_top,
        "قيمة_عزف_وتدوين_يوم": b_power_value,
        "حدث_عزف_وتدوين": b_power_update,
        "أعلى_عزف_وتدوين_يوم": b_power_top,
        "قيمة_عرض_قائمة_فصول": b_grid_value,
        "عين_عرض_قائمة_فصول": b_grid_set,
        "عرض_قائمة_فصول_منتقي": derived(b_grid_value,
                                     book_chapter_list_width_dp),
        "قيمة_استدارة_شارة_إنجاز": b_badge_value,
        "عين_استدارة_شارة_إنجاز": b_badge_set,
        "استدارة_شارة_إنجاز_منتقي": derived(b_badge_value, achievement_badge_radius_dp),
        "قيمة_حشوة_صف_قائمة_مهام": b_header_value,
        "عين_حشوة_صف_قائمة_مهام": b_header_set,
        "حشوة_صف_قائمة_مهام_منتقي": derived(b_header_value, task_list_row_padding_dp),
        "قيمة_حجم_أيقونة_تبويب_سفلي": b_playing_value,
        "عين_حجم_أيقونة_تبويب_سفلي": b_playing_set,
        "حجم_أيقونة_تبويب_سفلي_منتقي": derived(b_playing_value, bottom_tab_icon_size_dp),
        "قيمة_رمز_مشغل_زجاج_معشق": lambda a, line: as_handle(
            a[0], ("حقل_رمز_مشغل_زجاج_معشق",), "قيمة_رمز_مشغل_زجاج_معشق",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_مشغل_زجاج_معشق",
                                        line) else None,
        "عين_رمز_مشغل_زجاج_معشق": b_workshop_set,
        "هل_رمز_مشغل_زجاج_معشق_صحيح": lambda a, line: is_valid_stained_glass_studio(
            as_handle(a[0], ("حقل_رمز_مشغل_زجاج_معشق",),
                      "هل_رمز_مشغل_زجاج_معشق_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_مشغل_زجاج_معشق_صحيح", line) else None,
        "قيمة_طول_طاولة_قص_قماش": b_parcel_value,
        "عين_طول_طاولة_قص_قماش": b_parcel_set,
        "وصف_طول_طاولة_قص_قماش_حقل": lambda a, line:
            b_parcel_value(a, line)["وصف"],
        "قيمة_حصص_حفر_نحاس_هادية": b_copper_engraving_sessions_value,
        "احضر_حصة_حفر_نحاس_هادية": b_copper_act,
        "باقي_حفر_نحاس_هادي_بطاقة": b_copper_metric,
        "قيمة_حقيبة_رحلة_قطار_ليلي": b_tripbag_value,
        "جهز_غرض_رحلة_قطار_ليلي": add_amount(
            "لوحة_تجهيز_حقيبة_رحلة_قطار_ليلي", validate_night_train_bag,
            "جاهز", "عدد", "جهز_غرض_رحلة_قطار_ليلي"),
        "ناقص_حقيبة_رحلة_قطار_ليلي_لوحة": b_tripbag_metric,
        "قيمة_صالة_ندوات": b_boat_value,
        "بدل_جاهزية_صالة_ندوات": b_boat_act,
        "إجمالي_صالة_ندوات_بطاقة": b_boat_metric,
        "قيمة_رفوف_بهارات": b_shelves_value,
        "رتب_رف_بهارات_مطبخ": add_amount(
            "لوحة_تنظيم_رفوف_بهارات_مطبخ", validate_spice_shelves,
            "مرتبة", "رفوف", "رتب_رف_بهارات_مطبخ"),
        "باقي_رفوف_بهارات_لوحة": b_shelves_metric,
        "قيمة_ورش_نسيج_يدوي": b_pool_value,
        "احضر_ورشة_نسيج_يدوي": b_pool_act,
        "باقي_ورش_نسيج_يدوي_بطاقة": b_pool_metric,
        "قيمة_بكرات_خيط_حرير": b_silk_thread_spools_value,
        "وفر_بكرة_خيط_حرير": add_amount(
            "لوحة_جرد_بكرات_خيط_حرير", validate_silk_thread_spools,
            "متوفر", "عدد", "وفر_بكرة_خيط_حرير"),
        "ناقص_بكرات_خيط_حرير_لوحة": b_stained_glass_metric,
        "قيمة_دروس_عود_شرقي": b_stained_glass_value,
        "احضر_درس_عود_شرقي": b_pilates_act,
        "باقي_دروس_عود_شرقي_بطاقة": b_pilates_metric,
        "قيمة_حفظ_أمثال_شعبية_هادي": b_proverb_value,
        "تقدم_مثل_شعبي": add_amount(
            "لوحة_متابعة_حفظ_أمثال_شعبية_هادي", validate_folk_proverb_memorization,
            "حفظت", "أمثال", "تقدم_مثل_شعبي"),
        "باقي_أمثال_شعبية_لوحة": b_proverb_metric,
        "قيمة_مركب_شراعي": b_hallcard_value,
        "بدل_تأكيد_مركب_شراعي": b_hallcard_act,
        "باقي_مركب_شراعي_بطاقة": b_hallcard_metric,
        "قيمة_طوابع_بريدية_قديمة": b_postcard_value,
        "رتب_طابع_بريدي_قديم": add_amount(
            "لوحة_ترتيب_طوابع_بريدية_قديمة", validate_postage_stamps,
            "مرتبة", "طوابع", "رتب_طابع_بريدي_قديم"),
        "باقي_طوابع_بريدية_لوحة": b_homelib_metric,
        "قيمة_صالة_اسكواش": b_sailboat_value,
        "بدل_جاهزية_صالة_اسكواش": b_sailboat_act,
        "إجمالي_صالة_اسكواش_بطاقة": b_sailboat_metric,
        "قيمة_عدة_تصوير_ليلي": b_night_photography_kit_value,
        "جهز_غرض_تصوير_ليلي": add_amount(
            "لوحة_تجهيز_عدة_تصوير_ليلي", validate_night_photography_kit,
            "جاهز", "عدد", "جهز_غرض_تصوير_ليلي"),
        "ناقص_عدة_تصوير_ليلي_لوحة": b_picnic_metric,
        "قيمة_ملعب_بادمنتون": b_shuttlecock_court_value,
        "بدل_تأكيد_بادمنتون": b_studio_act,
        "إجمالي_بادمنتون_بطاقة": b_studio_metric,
        "قيمة_لوحة_سخانات_مياه_منزلية": b_aircon_value,
        "بدل_تم_فحص_سخان": toggle_done(
            "لوحة_فحص_سخانات_مياه_منزلية", validate_water_heater_check, True),
        "متأخرات_فحص_سخانات_لوحة": b_aircon_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_أدوات_تطعيم", shell_inlay_budget_total, 1),
        ("حصة_بند_أدوات_تطعيم", shell_inlay_budget_share, 2),
        ("وصف_بند_أدوات_تطعيم", shell_inlay_budget_label, 2),
        ("فرق_أبيات_زجل", zajal_lines_diff, 2),
        ("نسبة_انحراف_زجل", zajal_lines_percent, 2),
        ("اتجاه_انحراف_زجل", zajal_lines_direction, 2),
        ("تغير_انتباه_حفظ_خرائط_مسائي", evening_map_attention_gain, 2),
        ("مستوى_انتباه_حفظ_خرائط_مسا", evening_map_attention_level, 1),
        ("متوسط_انتباه_حفظ_خرائط_مسائي", evening_map_attention_average, 1),
        ("مجموع_عزف_وتدوين_يوم", playing_notation_day_total, 2),
        ("حصة_عزف", playing_share, 2),
        ("حالة_عزف_وتدوين_يوم", playing_notation_day_state, 2),
        ("عرض_قائمة_فصول_قيمة", book_chapter_list_width_dp, 1),
        ("استدارة_شارة_إنجاز_قيمة", achievement_badge_radius_dp, 1),
        ("حشوة_صف_قائمة_مهام_قيمة", task_list_row_padding_dp, 1),
        ("حجم_أيقونة_تبويب_سفلي_قيمة", bottom_tab_icon_size_dp, 1),
        ("نظف_رمز_مشغل_زجاج_معشق", normalize_stained_glass_studio, 1),
        ("هل_رمز_مشغل_زجاج_معشق_شكلي", is_valid_stained_glass_studio, 1),
        ("رقم_رمز_مشغل_زجاج_معشق", stained_glass_studio_number, 1),
        ("وصف_طول_طاولة_قص_قماش_يدوي", fabric_cutting_table_length_label, 1),
        ("باقي_عن_مرجع_طاولة_قص_قماش", fabric_cutting_table_length_left, 1),
        ("حصص_حفر_نحاس_هادية_باقية", copper_engraving_left, 2),
        ("سعر_حصة_حفر_هادية", copper_engraving_price, 2),
        ("أغراض_رحلة_قطار_ليلي_ناقصة", night_train_bag_missing, 1),
        ("نسبة_تجهيز_حقيبة_رحلة_قطار_ليلي", night_train_bag_percent_calc, 1),
        ("إجمالي_استئجار_صالة_ندوات_صغيرة", seminar_total, 3),
        ("نصيب_صالة_ندوات", seminar_share, 3),
        ("رفوف_بهارات_باقية", shelves_left, 1),
        ("نسبة_ترتيب_رفوف_بهارات", shelves_percent, 1),
        ("ورش_نسيج_يدوي_باقية", hand_weaving_left, 2),
        ("سعر_ورشة_نسيج_يدوي", hand_weaving_price, 2),
        ("بكرات_خيط_حرير_ناقصة", silk_thread_spools_missing, 1),
        ("نسبة_توفر_بكرات_خيط_حرير", silk_thread_spools_percent, 1),
        ("دروس_عود_شرقي_باقية", oriental_oud_left, 2),
        ("سعر_درس_عود_شرقي", oriental_oud_price, 2),
        ("أمثال_شعبية_باقية", folk_proverb_memorization_left, 1),
        ("نسبة_حفظ_أمثال_شعبية_هادي", folk_proverb_memorization_percent, 1),
        ("إجمالي_مركب_شراعي_هادي", nile_sailboat_trip_total, 2),
        ("باقي_حساب_مركب_شراعي", nile_sailboat_trip_balance, 3),
        ("طوابع_بريدية_قديمة_باقية", stamps_left, 1),
        ("نسبة_ترتيب_طوابع_بريدية", stamps_percent, 1),
        ("إجمالي_صالة_اسكواش_جولات", squash_hall_total, 4),
        ("نصيب_لاعب_اسكواش", squash_hall_share, 4),
        ("أغراض_تصوير_ليلي_ناقصة", night_photography_kit_missing, 1),
        ("نسبة_تجهيز_تصوير_ليلي", night_photography_kit_percent, 1),
        ("إجمالي_حجز_بادمنتون", shuttlecock_court_total, 3),
        ("نصيب_ملعب_بادمنتون", shuttlecock_court_share, 3),
        ("فحوص_سخانات_متأخرة", heater_check_overdue, 1),
        ("أقرب_فحص_سخان", heater_check_next, 1),
        ("مكونات_أندرويد_بي_إكس",
         lambda: list(ANDROID_BX_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
