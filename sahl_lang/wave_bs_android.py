"""موجة BS — أندرويد وتصميم: ميزانية أدوات رسم زيتي بحصة
وتراكمي وهدف صفحات قراءة رواية بفرق ونسبة انحراف ومؤشر
تركيز برمجة صباحي بمستوى وتغير عن أول صباح وساعات قراءة
وكتابة (Canvas)، منتقيات عرض لوحة محتوى جانبية واستدارة
بطاقة محتوى وحشوة بطاقة محتوى وحجم أيقونة بطاقة، حقلا
رمز ورشة نجارة شكلي وطول رف أحذية يدوي، وبطاقات ولوحات
زجاجية (خط عربي/حقيبة رحلة بحرية/مسرح صغير/أدراج أدوات
خياطة/فخار/ألوان مائية/جيتار كلاسيك/حفظ قصائد/منطاد/
عملات قديمة/بلياردو/عدة رسم ميداني/تنس طاولة/مكيفات
منزلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveBS.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
خط عربي ولا ورش فخار ولا تأجير مسرح أو منطاد ولا حجز
بلياردو أو تنس طاولة ولا دروس جيتار ولا فحص مكيفات
حقيقي، ومؤشر التركيز وساعات القراءة والكتابة أرقام معطاة
مش قياس تركيز فعلي ولا تتبع قراءة. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز ورشة النجارة تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول رف الأحذية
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

__all__ = ["WAVE_BS_ARITY", "WAVE_BS_CONTAINER", "check_wave_bs",
           "make_wave_bs_builtins", "oil_paint_budget_total",
           "oil_paint_budget_share", "oil_paint_budget_label", "novel_pages_diff",
           "novel_pages_percent", "novel_pages_direction", "morning_coding_focus_gain",
           "morning_coding_focus_level", "morning_coding_focus_average",
           "reading_writing_day_total", "reading_reading_share", "reading_writing_day_state",
           "side_content_panel_width_dp", "content_card_radius_dp",
           "content_card_padding_dp", "card_icon_size_dp", "normalize_carpentry_workshop",
           "is_valid_carpentry_workshop", "carpentry_workshop_number", "shoe_rack_length_label",
           "shoe_rack_length_left", "calligraphy_left", "calligraphy_price",
           "sea_trip_bag_missing", "sea_trip_bag_percent_calc", "theatre_total",
           "theatre_share", "drawers_left", "drawers_percent",
           "pottery_left", "pottery_price",
           "watercolor_paints_missing", "watercolor_paints_percent", "classic_guitar_left",
           "classic_guitar_price", "poem_memorization_left", "poem_memorization_percent",
           "balloon_trip_total", "balloon_trip_balance", "coins_left",
           "coins_percent", "billiard_hall_total", "billiard_hall_share",
           "field_painting_kit_missing", "field_painting_kit_percent", "table_tennis_total", "table_tennis_share", "ac_check_overdue", "ac_check_next",
           "validate_oil_paint_budget", "validate_novel_pages",
           "validate_morning_focus", "validate_reading_writing",
           "validate_sea_trip_bag", "validate_sewing_drawers",
           "validate_watercolor_paints", "validate_poem_memorization",
           "validate_old_coins", "validate_field_painting_kit",
           "validate_home_ac_check", "ANDROID_BS_COMPONENTS",
           "SIDE_CONTENT_PANEL_WIDTHS", "CONTENT_CARD_RADII",
           "CONTENT_CARD_PADDINGS", "CARD_ICON_SIZES"]

SIDE_CONTENT_PANEL_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("واسعة", 400)]
CONTENT_CARD_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
CONTENT_CARD_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("واسعة", 24)]
CARD_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def oil_paint_budget_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def oil_paint_budget_share(count, total):
    """حصة بند أدوات الرسم الزيتي من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def oil_paint_budget_label(count, total):
    share = oil_paint_budget_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def novel_pages_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def novel_pages_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def novel_pages_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def morning_coding_focus_gain(first, current):
    """تحسن مؤشر التركيز عن أول صباح بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def morning_coding_focus_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def morning_coding_focus_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def reading_writing_day_total(reading, writing):
    return _round1(max(0.0, _num(reading))
                   + max(0.0, _num(writing)))


def reading_reading_share(reading, writing):
    total = reading_writing_day_total(reading, writing)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(reading)) / total * 100)


def reading_writing_day_state(reading, writing):
    total = reading_writing_day_total(reading, writing)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def side_content_panel_width_dp(name):
    return _table(SIDE_CONTENT_PANEL_WIDTHS, name)


def content_card_radius_dp(name):
    return _table(CONTENT_CARD_RADII, name)


def content_card_padding_dp(name):
    return _table(CONTENT_CARD_PADDINGS, name)


def card_icon_size_dp(name):
    return _table(CARD_ICON_SIZES, name)


def normalize_carpentry_workshop(value):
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


def is_valid_carpentry_workshop(value):
    return normalize_carpentry_workshop(value) != ""


def carpentry_workshop_number(value):
    code = normalize_carpentry_workshop(value)
    return int(code[3:]) if code else -1


def shoe_rack_length_label(centimeters):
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


def shoe_rack_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def calligraphy_left(total, attended):
    return _session_left(total, attended)


def calligraphy_price(total_price, total):
    return _session_price(total_price, total)


def theatre_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def theatre_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(theatre_total(amount, price_per_hour, kits)
                   / _num(kits))


def pottery_left(total, attended):
    return _session_left(total, attended)


def pottery_price(total_price, total):
    return _session_price(total_price, total)


def classic_guitar_left(total, used):
    return _session_left(total, used)


def classic_guitar_price(total_price, total):
    return _session_price(total_price, total)


def balloon_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def balloon_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, balloon_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def billiard_hall_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def billiard_hall_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(billiard_hall_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def table_tennis_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def table_tennis_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(table_tennis_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def sea_trip_bag_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def sea_trip_bag_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def drawers_left(items):
    return _left_percent(items, "أدراج", "مرتبة", "shelves", "sorted")[0]


def drawers_percent(items):
    return _left_percent(items, "أدراج", "مرتبة", "shelves", "sorted")[1]


def watercolor_paints_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def watercolor_paints_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def poem_memorization_left(items):
    return _left_percent(items, "أبيات", "حفظت",
                         "words", "mastered")[0]


def poem_memorization_percent(items):
    return _left_percent(items, "أبيات", "حفظت",
                         "words", "mastered")[1]


def coins_left(items):
    return _left_percent(items, "عملات", "مرتبة", "coins", "sorted")[0]


def coins_percent(items):
    return _left_percent(items, "عملات", "مرتبة", "coins", "sorted")[1]


def field_painting_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def field_painting_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def ac_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def ac_check_next(items):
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


def validate_oil_paint_budget(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_أدوات_رسم_زيتي", line,
                  [("مبلغ", "amount", 0)])
    total = oil_paint_budget_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات الرسم الزيتي لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": oil_paint_budget_share(count, total),
                    "تراكمي": oil_paint_budget_share(cumulative, total),
                    "وصف": oil_paint_budget_label(count, total)})
    return out


def validate_novel_pages(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_صفحات_قراءة_رواية", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات الرواية وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات الرواية لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": novel_pages_diff(goal, done),
                    "نسبة_انحراف": novel_pages_percent(
                        goal, done),
                    "اتجاه": novel_pages_direction(
                        goal, done)})
    return out


def validate_morning_focus(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_تركيز_برمجة_صباحي", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر التركيز لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": morning_coding_focus_gain(first, index),
                    "مستوى": morning_coding_focus_level(index)})
    return out


def validate_reading_writing(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_قراءة_وكتابة_هادية", line,
                  [("قراءة", "reading", 0),
                   ("كتابة", "writing", 0)])
    out = []
    for r in words:
        reading, writing = _num(r["قراءة"]), _num(r["كتابة"])
        if reading < 0 or writing < 0:
            raise SahlError(
                "ساعات القراءة والكتابة ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "قراءة": _norm(reading),
                    "كتابة": _norm(writing),
                    "مجموع": reading_writing_day_total(reading, writing),
                    "حصة_قراءة": reading_reading_share(
                        reading, writing),
                    "حالة": reading_writing_day_state(reading, writing)})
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


def validate_sea_trip_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_رحلة_بحرية", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض الرحلة البحرية لازم موجب والجاهز بين صفر والعدد")


def validate_sewing_drawers(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_أدراج_أدوات_خياطة", "أدراج", "مرتبة",
        "shelves", "sorted", 6,
        "أدراج أدوات الخياطة لازم موجبة والمرتبة بين صفر وعددها")


def validate_watercolor_paints(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_ألوان_مائية", "عدد", "متوفر",
        "count", "available", 10,
        "عدد الألوان المائية لازم موجب والمتوفر بين صفر والعدد")


def validate_poem_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_قصائد_هادي", "أبيات", "حفظت",
        "words", "mastered", 24,
        "أبيات القصائد لازم موجبة والمحفوظة بين صفر وعددها")


def validate_old_coins(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_عملات_قديمة", "عملات", "مرتبة",
        "coins", "sorted", 20,
        "عملات قديمة لازم موجبة والمرتبة بين صفر وعددها")


def validate_field_painting_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_رسم_ميداني", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض الرسم الميداني لازم موجب والجاهز بين صفر والعدد")


def validate_home_ac_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_مكيفات_منزلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص المكيفات لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_أدوات_رسم", "oil_paint_budget_value", "oilPaintBudgetValue", 1, 1),
    ("حدث_ميزانية_أدوات_رسم", "update_oil_paint_budget", "updateOilPaintBudget", 2, 2),
    ("أكبر_بند_أدوات_رسم", "oil_paint_budget_biggest", "oilPaintBudgetBiggest", 1, 1),
    ("قيمة_هدف_رواية", "novel_goal_value", "novelGoalValue", 1, 1),
    ("حدث_هدف_رواية", "update_novel_goal", "updateNovelGoal", 2, 2),
    ("أكبر_فرق_رواية", "novel_pages_best", "novelPagesBest", 1, 1),
    ("قيمة_تركيز_برمجة_صباحي", "morning_coding_focus_value", "morningCodingFocusValue", 1, 1),
    ("حدث_تركيز_برمجة_صباحي", "update_morning_coding_focus", "updateMorningCodingFocus", 2, 2),
    ("أعلى_تركيز_برمجة_صباحي", "morning_coding_focus_top", "morningCodingFocusTop", 1, 1),
    ("قيمة_قراءة_وكتابة_يوم", "reading_writing_value", "readingWritingValue", 1, 1),
    ("حدث_قراءة_وكتابة", "update_reading_writing", "updateReadingWriting", 2, 2),
    ("أعلى_قراءة_وكتابة_يوم", "reading_writing_peak_day", "readingWritingPeakDay", 1, 1),
    ("قيمة_عرض_لوحة_محتوى", "side_content_panel_width_value", "sideContentPanelWidthValue", 1, 1),
    ("عين_عرض_لوحة_محتوى", "set_side_content_panel_width", "setSideContentPanelWidth", 2, 2),
    ("عرض_لوحة_محتوى_منتقي", "side_content_panel_width_of", "sideContentPanelWidthOf", 1, 1),
    ("قيمة_استدارة_بطاقة_محتوى", "content_card_radius_value", "contentCardRadiusValue", 1, 1),
    ("عين_استدارة_بطاقة_محتوى", "set_content_card_radius", "setContentCardRadius", 2, 2),
    ("استدارة_بطاقة_محتوى_منتقي", "content_card_radius_of", "contentCardRadiusOf", 1, 1),
    ("قيمة_حشوة_بطاقة_محتوى", "content_card_padding_value", "contentCardPaddingValue", 1, 1),
    ("عين_حشوة_بطاقة_محتوى", "set_content_card_padding", "setContentCardPadding", 2, 2),
    ("حشوة_بطاقة_محتوى_منتقي", "content_card_padding_of", "contentCardPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_بطاقة", "card_icon_size_value", "cardIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_بطاقة", "set_card_icon_size", "setCardIconSize", 2, 2),
    ("حجم_أيقونة_بطاقة_منتقي", "card_icon_size_of", "cardIconSizeOf", 1, 1),
    ("قيمة_رمز_ورشة_نجارة", "carpentry_workshop_code_value", "carpentryWorkshopCodeValue", 1, 1),
    ("عين_رمز_ورشة_نجارة", "set_carpentry_workshop_code", "setCarpentryWorkshopCode", 2, 2),
    ("هل_رمز_ورشة_نجارة_صحيح", "carpentry_workshop_code_valid", "carpentryWorkshopCodeValid", 1, 1),
    ("قيمة_طول_رف_أحذية", "shoe_rack_length_value", "shoeRackLengthValue", 1, 1),
    ("عين_طول_رف_أحذية", "set_shoe_rack_length", "setShoeRackLength", 2, 2),
    ("وصف_طول_رف_أحذية_حقل", "shoe_rack_length_label_of", "shoeRackLengthLabelOf", 1, 1),
    ("قيمة_حصص_خط_عربي_هادية", "calligraphy_sessions_value", "calligraphyValue", 1, 1),
    ("احضر_حصة_خط_عربي_هادية", "attend_calligraphy_session", "attendCalligraphy", 1, 1),
    ("باقي_خط_عربي_هادي_بطاقة", "calligraphy_sessions_left_of", "calligraphyLeftOf", 1, 1),
    ("قيمة_حقيبة_رحلة_بحرية", "sea_trip_bag_value", "seaTripBagValue", 1, 1),
    ("جهز_غرض_رحلة_بحرية", "prepare_sea_trip_item", "prepareSeaTripItem", 2, 3),
    ("ناقص_حقيبة_رحلة_بحرية_لوحة", "sea_trip_bag_missing_of", "seaTripBagMissingOf", 1, 1),
    ("قيمة_مسرح_صغير", "small_theatre_value", "smallTheatreValue", 1, 1),
    ("بدل_جاهزية_مسرح_صغير", "toggle_small_theatre_ready", "toggleSmallTheatreReady", 1, 1),
    ("إجمالي_مسرح_صغير_بطاقة", "small_theatre_total_of", "smallTheatreTotalOf", 1, 1),
    ("قيمة_أدراج_خياطة", "sewing_drawers_value", "sewingDrawersValue", 1, 1),
    ("رتب_درج_أدوات_خياطة", "sort_sewing_drawers", "sortSewingDrawers", 2, 3),
    ("باقي_أدراج_خياطة_لوحة", "sewing_drawers_left_of", "sewingDrawersLeftOf", 1, 1),
    ("قيمة_ورش_فخار", "pottery_workshops_value", "potteryValue", 1, 1),
    ("احضر_ورشة_فخار", "attend_pottery_lesson", "attendPotteryLesson", 1, 1),
    ("باقي_ورش_فخار_بطاقة", "pottery_left_of", "potteryLeftOf", 1, 1),
    ("قيمة_ألوان_مائية", "watercolor_paints_value", "watercolorPaintsValue", 1, 1),
    ("وفر_لون_مائي", "stock_watercolor_paints", "stockWatercolorPaints", 2, 3),
    ("ناقص_ألوان_مائية_لوحة", "watercolor_paints_missing_of", "watercolorPaintsMissingOf", 1, 1),
    ("قيمة_دروس_جيتار", "classic_guitar_lesson_value", "classicGuitarValue", 1, 1),
    ("احضر_درس_جيتار", "attend_classic_guitar_lesson", "attendClassicGuitarWorkshop", 1, 1),
    ("باقي_دروس_جيتار_بطاقة", "classic_guitar_left_of", "classicGuitarLeftOf", 1, 1),
    ("قيمة_حفظ_قصائد_هادي", "poem_memorization_value", "poemMemorizationValue", 1, 1),
    ("تقدم_بيت_قصيدة", "advance_poem_memorization_word", "advancePoemMemorizationWord", 2, 3),
    ("باقي_أبيات_قصائد_لوحة", "poem_memorization_left_of", "poemMemorizationLeftOf", 1, 1),
    ("قيمة_منطاد", "balloon_trip_value", "balloonTripValue", 1, 1),
    ("بدل_تأكيد_منطاد", "toggle_balloon_trip_confirm", "toggleBalloonTripConfirm", 1, 1),
    ("باقي_منطاد_بطاقة", "balloon_trip_balance_of", "balloonTripBalanceOf", 1, 1),
    ("قيمة_عملات_قديمة", "old_coins_value", "oldCoinsValue", 1, 1),
    ("رتب_عملة_قديمة", "sort_old_coins", "sortOldCoins", 2, 3),
    ("باقي_عملات_لوحة", "old_coins_left_of", "oldCoinsLeftOf", 1, 1),
    ("قيمة_صالة_بلياردو", "billiard_hall_value", "billiardHallValue", 1, 1),
    ("بدل_جاهزية_صالة_بلياردو", "toggle_billiard_hall_ready", "toggleBilliardHallReady", 1, 1),
    ("إجمالي_صالة_بلياردو_بطاقة", "billiard_hall_total_of", "billiardHallTotalOf", 1, 1),
    ("قيمة_عدة_رسم_ميداني", "field_painting_kit_value", "fieldPaintingKitValue", 1, 1),
    ("جهز_غرض_رسم_ميداني", "prepare_field_painting_item", "prepareFieldPaintingItem", 2, 3),
    ("ناقص_عدة_رسم_ميداني_لوحة", "field_painting_kit_missing_of", "fieldPaintingKitMissingOf", 1, 1),
    ("قيمة_صالة_تنس_طاولة", "table_tennis_value", "tableTennisValue", 1, 1),
    ("بدل_تأكيد_تنس_طاولة", "toggle_table_tennis_confirm", "toggleTableTennisConfirm", 1, 1),
    ("إجمالي_تنس_طاولة_بطاقة", "table_tennis_total_of", "tableTennisTotalOf", 1, 1),
    ("قيمة_لوحة_مكيفات_منزلية", "home_ac_check_value", "homeAcCheckValue", 1, 1),
    ("بدل_تم_فحص_مكيف", "toggle_home_ac_check_done", "toggleHomeAcCheckDone", 2, 2),
    ("متأخرات_فحص_مكيفات_لوحة", "home_ac_check_overdue_of", "homeAcCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_أدوات_رسم", "oil_paint_budget_total", "oilPaintBudgetTotal", 1, 1),
    ("حصة_بند_أدوات_رسم", "oil_paint_budget_share", "oilPaintBudgetShare", 2, 2),
    ("وصف_بند_أدوات_رسم", "oil_paint_budget_label", "oilPaintBudgetLabel", 2, 2),
    ("فرق_صفحات_رواية", "novel_pages_diff", "novelPagesDiff", 2, 2),
    ("نسبة_انحراف_رواية", "novel_pages_percent", "novelPagesPercent", 2, 2),
    ("اتجاه_انحراف_رواية", "novel_pages_direction", "novelPagesDirection", 2, 2),
    ("تغير_تركيز_برمجة_صباحي", "morning_coding_focus_gain", "morningCodingFocusGain", 2, 2),
    ("مستوى_تركيز_برمجة_صباح", "morning_coding_focus_level", "morningCodingFocusLevel", 1, 1),
    ("متوسط_تركيز_برمجة_صباحي", "morning_coding_focus_average", "morningCodingFocusAverage", 1, 1),
    ("مجموع_قراءة_وكتابة_يوم", "reading_writing_day_total", "readingWritingDayTotal", 2, 2),
    ("حصة_قراءة", "reading_reading_share", "readingNightShare", 2, 2),
    ("حالة_قراءة_وكتابة_يوم", "reading_writing_day_state", "readingWritingDayState", 2, 2),
    ("عرض_لوحة_محتوى_قيمة", "side_content_panel_width_dp", "sideContentPanelWidthDp", 1, 1),
    ("استدارة_بطاقة_محتوى_قيمة", "content_card_radius_dp", "contentCardRadiusDp", 1, 1),
    ("حشوة_بطاقة_محتوى_قيمة", "content_card_padding_dp", "contentCardPaddingDp", 1, 1),
    ("حجم_أيقونة_بطاقة_قيمة", "card_icon_size_dp", "cardIconSizeDp", 1, 1),
    ("نظف_رمز_ورشة_نجارة", "normalize_carpentry_workshop_code", "normalizeCarpentryWorkshopCode", 1, 1),
    ("هل_رمز_ورشة_نجارة_شكلي", "is_valid_carpentry_workshop_code", "isValidCarpentryWorkshopCode", 1, 1),
    ("رقم_رمز_ورشة_نجارة", "carpentry_workshop_code_number", "carpentryWorkshopCodeNumber", 1, 1),
    ("وصف_طول_رف_أحذية_يدوي", "shoe_rack_length_label", "shoeRackLengthLabel", 1, 1),
    ("باقي_عن_مرجع_رف_أحذية", "shoe_rack_length_left", "shoeRackLengthLeft", 1, 1),
    ("حصص_خط_عربي_هادية_باقية", "calligraphy_sessions_remaining", "calligraphySessionsLeft", 2, 2),
    ("سعر_حصة_خط_هادية", "focus_calligraphy_class_price", "calligraphySessionPrice", 2, 2),
    ("أغراض_رحلة_بحرية_ناقصة", "sea_trip_items_missing", "seaTripItemsMissing", 1, 1),
    ("نسبة_تجهيز_حقيبة_رحلة_بحرية", "sea_trip_bag_percent", "seaTripBagPercent", 1, 1),
    ("إجمالي_استئجار_مسرح_صغير", "small_theatre_total", "smallTheatreTotal", 3, 3),
    ("نصيب_قاعة_مسرح", "small_theatre_share", "smallTheatreShare", 3, 3),
    ("أدراج_خياطة_باقية", "sewing_drawers_left", "sewingDrawersLeft", 1, 1),
    ("نسبة_ترتيب_أدراج_خياطة", "sewing_drawers_percent", "sewingDrawersPercent", 1, 1),
    ("ورش_فخار_باقية", "pottery_left", "potteryLeft", 2, 2),
    ("سعر_ورشة_فخار", "pottery_price", "potteryPrice", 2, 2),
    ("ألوان_مائية_ناقصة", "watercolor_paints_missing", "watercolorPaintsMissing", 1, 1),
    ("نسبة_توفر_ألوان_مائية", "watercolor_paints_stock_percent", "watercolorPaintsStockPercent", 1, 1),
    ("دروس_جيتار_باقية", "classic_guitar_lessons_left", "classicGuitarWorkshopsLeft", 2, 2),
    ("سعر_درس_جيتار", "classic_guitar_lesson_price", "classicGuitarWorkshopPrice", 2, 2),
    ("أبيات_قصائد_باقية", "poem_memorization_words_left", "poemMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_قصائد_هادي", "poem_memorization_percent", "poemMemorizationPercent", 1, 1),
    ("إجمالي_منطاد_هادي", "balloon_trip_total", "balloonTripTotal", 2, 2),
    ("باقي_حساب_منطاد", "balloon_trip_balance", "balloonTripBalance", 3, 3),
    ("عملات_قديمة_باقية", "old_coins_left", "oldCoinsLeft", 1, 1),
    ("نسبة_ترتيب_عملات", "old_coins_percent", "oldCoinsPercent", 1, 1),
    ("إجمالي_صالة_بلياردو_جولات", "billiard_hall_total", "billiardHallTotal", 4, 4),
    ("نصيب_لاعب_بلياردو", "billiard_hall_player_share", "billiardHallPassengerShare", 4, 4),
    ("أغراض_رسم_ميداني_ناقصة", "field_painting_items_missing", "fieldPaintingItemsMissing", 1, 1),
    ("نسبة_تجهيز_رسم_ميداني", "field_painting_kit_percent", "fieldPaintingKitPercent", 1, 1),
    ("إجمالي_حجز_تنس_طاولة", "table_tennis_total", "tableTennisTotal", 3, 3),
    ("نصيب_طاولة_تنس_طاولة", "table_tennis_share", "tableTennisShare", 3, 3),
    ("فحوص_مكيفات_متأخرة", "home_ac_checks_overdue", "homeAcChecksOverdue", 1, 1),
    ("أقرب_فحص_مكيف", "home_ac_check_next", "homeAcCheckNext", 1, 1),
    ("مكونات_أندرويد_بي_إس", "android_bs_components", "androidBnComponents", 0, 0),
]
WAVE_BS_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_BS_ARITY[_ar] = (_lo, _hi, f"SahlWaveBS.{_java}")
    WAVE_BS_ARITY[_en] = (_lo, _hi, f"SahlWaveBS.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_أدوات_رسم_زيتي", "oil_paint_budget_cost_chart", "oilPaintBudgetCostChart"),
    ("رسم_هدف_صفحات_قراءة_رواية", "novel_reading_goal_chart", "novelReadingGoalChart"),
    ("رسم_مؤشر_تركيز_برمجة_صباحي", "morning_coding_focus_chart", "morningCodingFocusChart"),
    ("رسم_ساعات_قراءة_وكتابة_هادية", "reading_writing_chart", "readingWritingChart"),
    ("منتقي_عرض_لوحة_محتوى_جانبية", "side_content_panel_width_picker", "sideContentPanelWidthPicker"),
    ("منتقي_استدارة_بطاقة_محتوى_هادية", "content_card_radius_picker", "contentCardRadiusPicker"),
    ("منتقي_حشوة_بطاقة_محتوى", "content_card_padding_picker", "contentCardPaddingPicker"),
    ("منتقي_حجم_أيقونة_بطاقة_هادية", "card_icon_size_picker", "cardIconSizePicker"),
    ("حقل_رمز_ورشة_نجارة", "carpentry_workshop_code_input", "carpentryWorkshopCodeInput"),
    ("حقل_طول_رف_أحذية_يدوي", "shoe_rack_length_input", "shoeRackLengthInput"),
    ("بطاقة_حصص_خط_عربي_هادية", "calligraphy_sessions_card", "calligraphyCard"),
    ("لوحة_تجهيز_حقيبة_رحلة_بحرية", "sea_trip_bag_board", "seaTripBagBoard"),
    ("بطاقة_استئجار_مسرح_صغير", "small_theatre_card", "smallTheatreCard"),
    ("لوحة_تنظيم_أدراج_أدوات_خياطة", "sewing_drawers_board", "sewingDrawersBoard"),
    ("بطاقة_ورش_فخار_هادية", "pottery_workshops_card", "potteryLessonsCard"),
    ("لوحة_جرد_ألوان_مائية", "watercolor_paints_board", "watercolorPaintsBoard"),
    ("بطاقة_دروس_جيتار_كلاسيك", "classic_guitar_lesson_card", "classicGuitarWorkshopCard"),
    ("لوحة_متابعة_حفظ_قصائد_هادي", "poem_memorization_board", "poemMemorizationBoard"),
    ("بطاقة_رحلة_منطاد_هادية", "balloon_trip_card", "balloonTripCard"),
    ("لوحة_ترتيب_عملات_قديمة", "old_coins_board", "oldCoinsBoard"),
    ("بطاقة_حجز_صالة_بلياردو_هادية", "billiard_hall_card", "billiardHallCard"),
    ("لوحة_تجهيز_عدة_رسم_ميداني", "field_painting_kit_board", "fieldPaintingKitBoard"),
    ("بطاقة_حجز_صالة_تنس_طاولة", "table_tennis_hall_card", "tableTennisCourtCard"),
    ("لوحة_فحص_مكيفات_منزلية", "home_ac_check_board", "homeAcCheckBoard"),
]
WAVE_BS_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_BS_CONTAINER[_ar] = f"SahlWaveBS.{_java}"
    WAVE_BS_CONTAINER[_en] = f"SahlWaveBS.{_java}"
ANDROID_BS_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_bs(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات BS."""
    list_checks = {
        "رسم_ميزانية_أدوات_رسم_زيتي": validate_oil_paint_budget,
        "oil_paint_budget_cost_chart": validate_oil_paint_budget,
        "رسم_هدف_صفحات_قراءة_رواية": validate_novel_pages,
        "novel_reading_goal_chart": validate_novel_pages,
        "رسم_مؤشر_تركيز_برمجة_صباحي": validate_morning_focus,
        "morning_coding_focus_chart": validate_morning_focus,
        "رسم_ساعات_قراءة_وكتابة_هادية": validate_reading_writing,
        "reading_writing_chart": validate_reading_writing,
        "لوحة_تجهيز_حقيبة_رحلة_بحرية": validate_sea_trip_bag,
        "sea_trip_bag_board": validate_sea_trip_bag,
        "لوحة_تنظيم_أدراج_أدوات_خياطة": validate_sewing_drawers,
        "sewing_drawers_board": validate_sewing_drawers,
        "لوحة_جرد_ألوان_مائية": validate_watercolor_paints,
        "watercolor_paints_board": validate_watercolor_paints,
        "لوحة_متابعة_حفظ_قصائد_هادي": validate_poem_memorization,
        "poem_memorization_board": validate_poem_memorization,
        "لوحة_ترتيب_عملات_قديمة": validate_old_coins,
        "old_coins_board": validate_old_coins,
        "لوحة_تجهيز_عدة_رسم_ميداني": validate_field_painting_kit,
        "field_painting_kit_board": validate_field_painting_kit,
        "لوحة_فحص_مكيفات_منزلية": validate_home_ac_check,
        "home_ac_check_board": validate_home_ac_check,
    }
    option_checks = {
        "منتقي_عرض_لوحة_محتوى_جانبية": lambda v: side_content_panel_width_dp(v) >= 0,
        "side_content_panel_width_picker":
            lambda v: side_content_panel_width_dp(v) >= 0,
        "منتقي_استدارة_بطاقة_محتوى_هادية": lambda v: content_card_radius_dp(v) >= 0,
        "content_card_radius_picker": lambda v: content_card_radius_dp(v) >= 0,
        "منتقي_حشوة_بطاقة_محتوى": lambda v: content_card_padding_dp(v) >= 0,
        "content_card_padding_picker": lambda v: content_card_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_بطاقة_هادية": lambda v: card_icon_size_dp(v) >= 0,
        "card_icon_size_picker": lambda v: card_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_خط_عربي_هادية", "calligraphy_sessions_card"), 1,
         lambda v: v > 0, "حصص الخط العربي لازم تكون موجبة"),
        (("بطاقة_استئجار_مسرح_صغير", "small_theatre_card"), 1,
         lambda v: 1 <= v <= 12, "عروض استئجار المسرح لازم 1..12"),
        (("بطاقة_ورش_فخار_هادية", "pottery_workshops_card"), 1,
         lambda v: v > 0, "ورش الفخار لازم تكون موجبة"),
        (("بطاقة_دروس_جيتار_كلاسيك", "classic_guitar_lesson_card"), 1,
         lambda v: v > 0, "دروس الجيتار لازم تكون موجبة"),
        (("بطاقة_رحلة_منطاد_هادية", "balloon_trip_card"), 1,
         lambda v: 1 <= v <= 30, "أشخاص رحلة المنطاد لازم 1..30"),
        (("بطاقة_حجز_صالة_بلياردو_هادية", "billiard_hall_card"), 1,
         lambda v: 1 <= v <= 40, "لاعبو صالة البلياردو لازم 1..40"),
        (("بطاقة_حجز_صالة_تنس_طاولة", "table_tennis_hall_card"), 1,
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
                if name in ("حقل_رمز_ورشة_نجارة",
                            "carpentry_workshop_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_carpentry_workshop(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_ورشة_نجارة رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_رف_أحذية_يدوي",
                            "shoe_rack_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول رف الأحذية اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_bs_builtins(out=None, call_value=None):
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
        h = {"__uiBS": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiBS") in kinds:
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
     b_files_top) = chart("رسم_ميزانية_أدوات_رسم_زيتي",
                        validate_oil_paint_budget, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_صفحات_قراءة_رواية",
                          validate_novel_pages, "فرق")
    (b_air, b_focus_index_value, b_air_update,
     b_focus_index_top) = chart("رسم_مؤشر_تركيز_برمجة_صباحي",
                         validate_morning_focus, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_قراءة_وكتابة_هادية",
                           validate_reading_writing, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_لوحة_محتوى_جانبية",
                                   SIDE_CONTENT_PANEL_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_بطاقة_محتوى_هادية",
                                 CONTENT_CARD_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_بطاقة_محتوى", CONTENT_CARD_PADDINGS)
    (b_reading, b_reading_value,
     b_reading_set) = option_picker("منتقي_حجم_أيقونة_بطاقة_هادية",
                                CARD_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_workshop(a, line):
        arity(a, 1, 3, "حقل_رمز_ورشة_نجارة", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_carpentry_workshop(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز ورشة النجارة لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_ورشة_نجارة: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_ورشة_نجارة", title=title,
                      value=value, __cb=cb)

    def b_workshop_set(a, line):
        arity(a, 2, 2, "عين_رمز_ورشة_نجارة", line)
        h = as_handle(a[0], ("حقل_رمز_ورشة_نجارة",),
                      "عين_رمز_ورشة_نجارة", line)
        raw = _text(a[1])
        value = normalize_carpentry_workshop(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز ورشة النجارة لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_height(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول رف الأحذية لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول رف الأحذية اليدوي لازم 80..200", line)
        return _norm(v)

    def _height_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": shoe_rack_length_label(v),
                "باقي": shoe_rack_length_left(v), "مدخلة": True}

    def b_parcel(a, line):
        arity(a, 1, 3, "حقل_طول_رف_أحذية_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_height(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_رف_أحذية_يدوي: {title} = "
             f"{_height_dict(v)['وصف']}]")
        return handle("حقل_طول_رف_أحذية_يدوي", title=title,
                      value=v, __cb=cb)

    def b_parcel_value(a, line):
        arity(a, 1, 1, "قيمة_طول_رف_أحذية", line)
        h = as_handle(a[0], ("حقل_طول_رف_أحذية_يدوي",),
                      "قيمة_طول_رف_أحذية", line)
        return _height_dict(h["value"])

    def b_parcel_set(a, line):
        arity(a, 2, 2, "عين_طول_رف_أحذية", line)
        h = as_handle(a[0], ("حقل_طول_رف_أحذية_يدوي",),
                      "عين_طول_رف_أحذية", line)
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
        "لوحة_تجهيز_حقيبة_رحلة_بحرية", validate_sea_trip_bag, sea_trip_bag_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_أدراج_أدوات_خياطة", validate_sewing_drawers, drawers_left)
    (b_stained_glass, b_watercolor_paints_value, b_stained_glass_metric) = board(
        "لوحة_جرد_ألوان_مائية", validate_watercolor_paints, watercolor_paints_missing)
    (b_poem, b_poem_value, b_poem_metric) = board(
        "لوحة_متابعة_حفظ_قصائد_هادي", validate_poem_memorization, poem_memorization_left)
    (b_homelib, b_postcard_value, b_homelib_metric) = board(
        "لوحة_ترتيب_عملات_قديمة", validate_old_coins, coins_left)
    (b_picnic, b_field_painting_kit_value, b_picnic_metric) = board(
        "لوحة_تجهيز_عدة_رسم_ميداني", validate_field_painting_kit, field_painting_kit_missing)
    (b_aircon, b_aircon_value, b_aircon_metric) = board(
        "لوحة_فحص_مكيفات_منزلية", validate_home_ac_check,
        ac_check_overdue)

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
        if kind == "بطاقة_حصص_خط_عربي_هادية":
            need(_num(s["حصص"]) > 0,
                 "حصص الخط العربي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص الخط العربي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص الخط العربي ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_مسرح_صغير":
            need(1 <= _num(s["عروض"]) <= 12,
                 "عروض استئجار المسرح لازم 1..12")
            need(_num(s["سعر_عرض"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض المسرح وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_فخار_هادية":
            need(_num(s["حصص"]) > 0,
                 "ورش الفخار لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش الفخار المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش الفخار ماينفعش سالباً")
        elif kind == "بطاقة_دروس_جيتار_كلاسيك":
            need(_num(s["حصص"]) > 0,
                 "دروس الجيتار لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "دروس الجيتار المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دروس الجيتار ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_منطاد_هادية":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "أشخاص رحلة المنطاد لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة المنطاد ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= balloon_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة المنطاد لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_صالة_بلياردو_هادية":
            need(1 <= _num(s["لاعبون"]) <= 40,
                 "لاعبو صالة البلياردو لازم 1..40")
            need(_num(s["سعر_لاعب"]) >= 0
                 and _num(s["جولات"]) >= 0
                 and _num(s["سعر_جولة"]) >= 0,
                 "أسعار صالة البلياردو وجولاتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_صالة_تنس_طاولة":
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

    (b_calligraphy, b_calligraphy_sessions_value, b_calligraphy_act,
     b_calligraphy_metric) = card(
        "بطاقة_حصص_خط_عربي_هادية",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": calligraphy_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": calligraphy_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: calligraphy_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_boat, b_boat_value, b_boat_act,
     b_boat_metric) = card(
        "بطاقة_استئجار_مسرح_صغير",
        ["عروض", "سعر_عرض", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "عروض": int(_num(s["عروض"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": theatre_total(
                       s["عروض"], s["سعر_عرض"], s["قاعات"]),
                   "نصيب_قاعة": theatre_share(
                       s["عروض"], s["سعر_عرض"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: theatre_total(s["عروض"], s["سعر_عرض"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_فخار_هادية",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": pottery_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": pottery_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: pottery_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_pilates, b_stained_glass_value, b_pilates_act,
     b_pilates_metric) = card(
        "بطاقة_دروس_جيتار_كلاسيك",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": classic_guitar_left(s["حصص"], s["حضر"]),
                   "سعر_درس_جيتار": classic_guitar_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: classic_guitar_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_منطاد_هادية",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": balloon_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": balloon_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       balloon_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: balloon_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_sailboat, b_sailboat_value, b_sailboat_act,
     b_sailboat_metric) = card(
        "بطاقة_حجز_صالة_بلياردو_هادية",
        ["لاعبون", "سعر_لاعب", "جولات", "سعر_جولة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "لاعبون": int(_num(s["لاعبون"])),
                   "جولات": int(_num(s["جولات"])),
                   "إجمالي": billiard_hall_total(
                       s["لاعبون"], s["سعر_لاعب"], s["جولات"],
                       s["سعر_جولة"]),
                   "نصيب_لاعب": billiard_hall_share(
                       s["لاعبون"], s["سعر_لاعب"], s["جولات"],
                       s["سعر_جولة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: billiard_hall_total(s["لاعبون"], s["سعر_لاعب"],
                              s["جولات"], s["سعر_جولة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_table_tennis_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_صالة_تنس_طاولة",
        ["ساعات", "سعر_ساعة", "طاولات", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "طاولات": int(_num(s["طاولات"])),
                   "إجمالي": table_tennis_total(
                       s["ساعات"], s["سعر_ساعة"], s["طاولات"]),
                   "نصيب_طاولة": table_tennis_share(
                       s["ساعات"], s["سعر_ساعة"], s["طاولات"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: table_tennis_total(s["ساعات"], s["سعر_ساعة"],
                               s["طاولات"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_أدوات_رسم_زيتي"),
        (b_goal, "رسم_هدف_صفحات_قراءة_رواية"),
        (b_air, "رسم_مؤشر_تركيز_برمجة_صباحي"),
        (b_power, "رسم_ساعات_قراءة_وكتابة_هادية"),
        (b_grid, "منتقي_عرض_لوحة_محتوى_جانبية"),
        (b_badge, "منتقي_استدارة_بطاقة_محتوى_هادية"),
        (b_header, "منتقي_حشوة_بطاقة_محتوى"),
        (b_reading, "منتقي_حجم_أيقونة_بطاقة_هادية"),
        (b_workshop, "حقل_رمز_ورشة_نجارة"),
        (b_parcel, "حقل_طول_رف_أحذية_يدوي"),
        (b_calligraphy, "بطاقة_حصص_خط_عربي_هادية"),
        (b_tripbag, "لوحة_تجهيز_حقيبة_رحلة_بحرية"),
        (b_boat, "بطاقة_استئجار_مسرح_صغير"),
        (b_drawers, "لوحة_تنظيم_أدراج_أدوات_خياطة"),
        (b_pool, "بطاقة_ورش_فخار_هادية"),
        (b_stained_glass, "لوحة_جرد_ألوان_مائية"),
        (b_pilates, "بطاقة_دروس_جيتار_كلاسيك"),
        (b_poem, "لوحة_متابعة_حفظ_قصائد_هادي"),
        (b_hallcard, "بطاقة_رحلة_منطاد_هادية"),
        (b_homelib, "لوحة_ترتيب_عملات_قديمة"),
        (b_sailboat, "بطاقة_حجز_صالة_بلياردو_هادية"),
        (b_picnic, "لوحة_تجهيز_عدة_رسم_ميداني"),
        (b_studio, "بطاقة_حجز_صالة_تنس_طاولة"),
        (b_aircon, "لوحة_فحص_مكيفات_منزلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_أدوات_رسم": b_files_value,
        "حدث_ميزانية_أدوات_رسم": b_files_update,
        "أكبر_بند_أدوات_رسم": b_files_top,
        "قيمة_هدف_رواية": b_goal_value,
        "حدث_هدف_رواية": b_goal_update,
        "أكبر_فرق_رواية": b_goal_top,
        "قيمة_تركيز_برمجة_صباحي": b_focus_index_value,
        "حدث_تركيز_برمجة_صباحي": b_air_update,
        "أعلى_تركيز_برمجة_صباحي": b_focus_index_top,
        "قيمة_قراءة_وكتابة_يوم": b_power_value,
        "حدث_قراءة_وكتابة": b_power_update,
        "أعلى_قراءة_وكتابة_يوم": b_power_top,
        "قيمة_عرض_لوحة_محتوى": b_grid_value,
        "عين_عرض_لوحة_محتوى": b_grid_set,
        "عرض_لوحة_محتوى_منتقي": derived(b_grid_value,
                                     side_content_panel_width_dp),
        "قيمة_استدارة_بطاقة_محتوى": b_badge_value,
        "عين_استدارة_بطاقة_محتوى": b_badge_set,
        "استدارة_بطاقة_محتوى_منتقي": derived(b_badge_value, content_card_radius_dp),
        "قيمة_حشوة_بطاقة_محتوى": b_header_value,
        "عين_حشوة_بطاقة_محتوى": b_header_set,
        "حشوة_بطاقة_محتوى_منتقي": derived(b_header_value, content_card_padding_dp),
        "قيمة_حجم_أيقونة_بطاقة": b_reading_value,
        "عين_حجم_أيقونة_بطاقة": b_reading_set,
        "حجم_أيقونة_بطاقة_منتقي": derived(b_reading_value, card_icon_size_dp),
        "قيمة_رمز_ورشة_نجارة": lambda a, line: as_handle(
            a[0], ("حقل_رمز_ورشة_نجارة",), "قيمة_رمز_ورشة_نجارة",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_ورشة_نجارة",
                                        line) else None,
        "عين_رمز_ورشة_نجارة": b_workshop_set,
        "هل_رمز_ورشة_نجارة_صحيح": lambda a, line: is_valid_carpentry_workshop(
            as_handle(a[0], ("حقل_رمز_ورشة_نجارة",),
                      "هل_رمز_ورشة_نجارة_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_ورشة_نجارة_صحيح", line) else None,
        "قيمة_طول_رف_أحذية": b_parcel_value,
        "عين_طول_رف_أحذية": b_parcel_set,
        "وصف_طول_رف_أحذية_حقل": lambda a, line:
            b_parcel_value(a, line)["وصف"],
        "قيمة_حصص_خط_عربي_هادية": b_calligraphy_sessions_value,
        "احضر_حصة_خط_عربي_هادية": b_calligraphy_act,
        "باقي_خط_عربي_هادي_بطاقة": b_calligraphy_metric,
        "قيمة_حقيبة_رحلة_بحرية": b_tripbag_value,
        "جهز_غرض_رحلة_بحرية": add_amount(
            "لوحة_تجهيز_حقيبة_رحلة_بحرية", validate_sea_trip_bag,
            "جاهز", "عدد", "جهز_غرض_رحلة_بحرية"),
        "ناقص_حقيبة_رحلة_بحرية_لوحة": b_tripbag_metric,
        "قيمة_مسرح_صغير": b_boat_value,
        "بدل_جاهزية_مسرح_صغير": b_boat_act,
        "إجمالي_مسرح_صغير_بطاقة": b_boat_metric,
        "قيمة_أدراج_خياطة": b_drawers_value,
        "رتب_درج_أدوات_خياطة": add_amount(
            "لوحة_تنظيم_أدراج_أدوات_خياطة", validate_sewing_drawers,
            "مرتبة", "أدراج", "رتب_درج_أدوات_خياطة"),
        "باقي_أدراج_خياطة_لوحة": b_drawers_metric,
        "قيمة_ورش_فخار": b_pool_value,
        "احضر_ورشة_فخار": b_pool_act,
        "باقي_ورش_فخار_بطاقة": b_pool_metric,
        "قيمة_ألوان_مائية": b_watercolor_paints_value,
        "وفر_لون_مائي": add_amount(
            "لوحة_جرد_ألوان_مائية", validate_watercolor_paints,
            "متوفر", "عدد", "وفر_لون_مائي"),
        "ناقص_ألوان_مائية_لوحة": b_stained_glass_metric,
        "قيمة_دروس_جيتار": b_stained_glass_value,
        "احضر_درس_جيتار": b_pilates_act,
        "باقي_دروس_جيتار_بطاقة": b_pilates_metric,
        "قيمة_حفظ_قصائد_هادي": b_poem_value,
        "تقدم_بيت_قصيدة": add_amount(
            "لوحة_متابعة_حفظ_قصائد_هادي", validate_poem_memorization,
            "حفظت", "أبيات", "تقدم_بيت_قصيدة"),
        "باقي_أبيات_قصائد_لوحة": b_poem_metric,
        "قيمة_منطاد": b_hallcard_value,
        "بدل_تأكيد_منطاد": b_hallcard_act,
        "باقي_منطاد_بطاقة": b_hallcard_metric,
        "قيمة_عملات_قديمة": b_postcard_value,
        "رتب_عملة_قديمة": add_amount(
            "لوحة_ترتيب_عملات_قديمة", validate_old_coins,
            "مرتبة", "عملات", "رتب_عملة_قديمة"),
        "باقي_عملات_لوحة": b_homelib_metric,
        "قيمة_صالة_بلياردو": b_sailboat_value,
        "بدل_جاهزية_صالة_بلياردو": b_sailboat_act,
        "إجمالي_صالة_بلياردو_بطاقة": b_sailboat_metric,
        "قيمة_عدة_رسم_ميداني": b_field_painting_kit_value,
        "جهز_غرض_رسم_ميداني": add_amount(
            "لوحة_تجهيز_عدة_رسم_ميداني", validate_field_painting_kit,
            "جاهز", "عدد", "جهز_غرض_رسم_ميداني"),
        "ناقص_عدة_رسم_ميداني_لوحة": b_picnic_metric,
        "قيمة_صالة_تنس_طاولة": b_table_tennis_value,
        "بدل_تأكيد_تنس_طاولة": b_studio_act,
        "إجمالي_تنس_طاولة_بطاقة": b_studio_metric,
        "قيمة_لوحة_مكيفات_منزلية": b_aircon_value,
        "بدل_تم_فحص_مكيف": toggle_done(
            "لوحة_فحص_مكيفات_منزلية", validate_home_ac_check, True),
        "متأخرات_فحص_مكيفات_لوحة": b_aircon_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_أدوات_رسم", oil_paint_budget_total, 1),
        ("حصة_بند_أدوات_رسم", oil_paint_budget_share, 2),
        ("وصف_بند_أدوات_رسم", oil_paint_budget_label, 2),
        ("فرق_صفحات_رواية", novel_pages_diff, 2),
        ("نسبة_انحراف_رواية", novel_pages_percent, 2),
        ("اتجاه_انحراف_رواية", novel_pages_direction, 2),
        ("تغير_تركيز_برمجة_صباحي", morning_coding_focus_gain, 2),
        ("مستوى_تركيز_برمجة_صباح", morning_coding_focus_level, 1),
        ("متوسط_تركيز_برمجة_صباحي", morning_coding_focus_average, 1),
        ("مجموع_قراءة_وكتابة_يوم", reading_writing_day_total, 2),
        ("حصة_قراءة", reading_reading_share, 2),
        ("حالة_قراءة_وكتابة_يوم", reading_writing_day_state, 2),
        ("عرض_لوحة_محتوى_قيمة", side_content_panel_width_dp, 1),
        ("استدارة_بطاقة_محتوى_قيمة", content_card_radius_dp, 1),
        ("حشوة_بطاقة_محتوى_قيمة", content_card_padding_dp, 1),
        ("حجم_أيقونة_بطاقة_قيمة", card_icon_size_dp, 1),
        ("نظف_رمز_ورشة_نجارة", normalize_carpentry_workshop, 1),
        ("هل_رمز_ورشة_نجارة_شكلي", is_valid_carpentry_workshop, 1),
        ("رقم_رمز_ورشة_نجارة", carpentry_workshop_number, 1),
        ("وصف_طول_رف_أحذية_يدوي", shoe_rack_length_label, 1),
        ("باقي_عن_مرجع_رف_أحذية", shoe_rack_length_left, 1),
        ("حصص_خط_عربي_هادية_باقية", calligraphy_left, 2),
        ("سعر_حصة_خط_هادية", calligraphy_price, 2),
        ("أغراض_رحلة_بحرية_ناقصة", sea_trip_bag_missing, 1),
        ("نسبة_تجهيز_حقيبة_رحلة_بحرية", sea_trip_bag_percent_calc, 1),
        ("إجمالي_استئجار_مسرح_صغير", theatre_total, 3),
        ("نصيب_قاعة_مسرح", theatre_share, 3),
        ("أدراج_خياطة_باقية", drawers_left, 1),
        ("نسبة_ترتيب_أدراج_خياطة", drawers_percent, 1),
        ("ورش_فخار_باقية", pottery_left, 2),
        ("سعر_ورشة_فخار", pottery_price, 2),
        ("ألوان_مائية_ناقصة", watercolor_paints_missing, 1),
        ("نسبة_توفر_ألوان_مائية", watercolor_paints_percent, 1),
        ("دروس_جيتار_باقية", classic_guitar_left, 2),
        ("سعر_درس_جيتار", classic_guitar_price, 2),
        ("أبيات_قصائد_باقية", poem_memorization_left, 1),
        ("نسبة_حفظ_قصائد_هادي", poem_memorization_percent, 1),
        ("إجمالي_منطاد_هادي", balloon_trip_total, 2),
        ("باقي_حساب_منطاد", balloon_trip_balance, 3),
        ("عملات_قديمة_باقية", coins_left, 1),
        ("نسبة_ترتيب_عملات", coins_percent, 1),
        ("إجمالي_صالة_بلياردو_جولات", billiard_hall_total, 4),
        ("نصيب_لاعب_بلياردو", billiard_hall_share, 4),
        ("أغراض_رسم_ميداني_ناقصة", field_painting_kit_missing, 1),
        ("نسبة_تجهيز_رسم_ميداني", field_painting_kit_percent, 1),
        ("إجمالي_حجز_تنس_طاولة", table_tennis_total, 3),
        ("نصيب_طاولة_تنس_طاولة", table_tennis_share, 3),
        ("فحوص_مكيفات_متأخرة", ac_check_overdue, 1),
        ("أقرب_فحص_مكيف", ac_check_next, 1),
        ("مكونات_أندرويد_بي_إس",
         lambda: list(ANDROID_BS_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
