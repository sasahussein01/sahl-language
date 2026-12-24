"""موجة DO — أندرويد وتصميم: ميزانية قش قمح لنسج سلال حصاد بحصة
وتراكمي وهدف حفظ أسماء أقمار زحل الجليدية محفوظة بفرق ونسبة انحراف ومؤشر
رطوبة تربة مشتل زيتون جبلي بمستوى وتغير عن أول جلسة وساعات تمرين_تسلق
وتمرين_لياقة (Canvas)، منتقيات عرض واجهة متحف خرائط بحرية قديمة واستدارة
بطاقة مهرجان بالونات ملونة وحشوة قائمة مكتبة أطفال متنقلة وحجم أيقونة لوحة تحكم قارب شراعي صغير، حقلا
رمز مرشد مناجم فحم قديمة شكلي وطول سلم حصاد تمر عالي، وبطاقات ولوحات
زجاجية (نحت خشب زيتون/عدة غوص حر ضحل/قاعة عرض دمى ظل تقليدية/رفوف كتب مصورة نادرة/تطعيم أشجار حمضيات موسمي/عبوات بهارات سوق قديم/صناعة شموع عسل طبيعي/حفظ أسماء أنهار أفريقيا الكبرى/عبارة جزر مرجانية/
عينات صخور بركانية ملونة/بيكل بول/عدة مراقبة نجوم صحراوية/تصوير منتجات حرفية/أشرعة قوارب خشبية تقليدية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveDO.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
نحت خشب زيتون ولا ورش تطعيم أشجار حمضيات موسمي ولا تأجير قاعة عرض دمى ظل تقليدية أو عبارة جزر مرجانية ولا حجز
بيكل بول أو تصوير منتجات حرفية ولا ورش صناعة شموع عسل ولا فحص أشرعة قوارب خشبية تقليدية
حقيقي، ومؤشر الرطوبة وساعات تمرين التسلق وتمرين اللياقة أرقام معطاة
مش قياس رطوبة فعلي ولا تتبع تدريب. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز مرشد مناجم الفحم القديمة تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول سلم حصاد التمر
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

__all__ = ["WAVE_DO_ARITY", "WAVE_DO_CONTAINER", "check_wave_do",
           "make_wave_do_builtins", "harvest_wheat_straw_basket_weaving_total",
           "harvest_wheat_straw_basket_weaving_share", "harvest_wheat_straw_basket_weaving_label", "saturn_icy_moons_names_diff",
           "saturn_icy_moons_names_percent", "saturn_icy_moons_names_direction", "mountain_olive_nursery_soil_moisture_gain",
           "mountain_olive_nursery_soil_moisture_level", "mountain_olive_nursery_soil_moisture_average",
           "sandstone_rock_climbing_training_day_total", "climbing_drill_share", "sandstone_rock_climbing_training_day_state",
           "old_sea_maps_museum_facade_width_dp", "colorful_balloon_festival_card_radius_dp",
           "mobile_children_library_list_padding_dp", "small_sailboat_control_panel_icon_size_dp", "normalize_old_coal_mine_guide",
           "is_valid_old_coal_mine_guide", "old_coal_mine_guide_number", "tall_date_harvest_ladder_length_label",
           "tall_date_harvest_ladder_length_left", "olive_wood_carving_lessons_left", "olive_wood_carving_lessons_price",
           "shallow_freediving_kit_missing", "shallow_freediving_kit_percent_calc", "traditional_shadow_puppet_total",
           "traditional_shadow_puppet_share", "rare_illustrated_books_left", "rare_illustrated_books_percent",
           "seasonal_citrus_tree_grafting_left", "seasonal_citrus_tree_grafting_price",
           "old_market_spice_jars_missing", "old_market_spice_jars_percent", "natural_honey_candle_making_left",
           "natural_honey_candle_making_price", "africa_great_rivers_names_memorization_left", "africa_great_rivers_names_memorization_percent",
           "coral_islands_ferry_trip_total", "coral_islands_ferry_trip_balance", "colorful_volcanic_rock_samples_left",
           "colorful_volcanic_rock_samples_percent", "outdoor_pickleball_court_total", "outdoor_pickleball_court_share",
           "desert_stargazing_kit_missing", "desert_stargazing_kit_percent", "craft_product_photography_studio_total", "craft_product_photography_studio_share", "traditional_wooden_boat_sails_check_overdue", "traditional_wooden_boat_sails_check_next",
           "validate_harvest_wheat_straw_basket_weaving", "validate_saturn_icy_moons_names",
           "validate_mountain_olive_nursery_soil_moisture", "validate_sandstone_rock_climbing_training",
           "validate_shallow_freediving_kit", "validate_rare_illustrated_books_shelves",
           "validate_old_market_spice_jars", "validate_africa_great_rivers_names_memorization",
           "validate_colorful_volcanic_rock_samples", "validate_desert_stargazing_kit",
           "validate_traditional_wooden_boat_sails_check", "ANDROID_DO_COMPONENTS",
           "ASTRONOMY_MANUSCRIPT_CASE_WIDTHS", "BLOWN_GLASS_WORKSHOP_BADGE_RADII",
           "GLOVE_PUPPET_THEATRE_ROW_PADDINGS", "ILLUSTRATED_CHILDREN_MAGAZINE_TOOLBAR_ICON_SIZES"]

ASTRONOMY_MANUSCRIPT_CASE_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("طويلة", 400)]
BLOWN_GLASS_WORKSHOP_BADGE_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
GLOVE_PUPPET_THEATRE_ROW_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("طويلة", 24)]
ILLUSTRATED_CHILDREN_MAGAZINE_TOOLBAR_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def harvest_wheat_straw_basket_weaving_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def harvest_wheat_straw_basket_weaving_share(count, total):
    """حصة بند أدوات قش_القمح_لنسج_سلال_الحصاد بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def harvest_wheat_straw_basket_weaving_label(count, total):
    share = harvest_wheat_straw_basket_weaving_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def saturn_icy_moons_names_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def saturn_icy_moons_names_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def saturn_icy_moons_names_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def mountain_olive_nursery_soil_moisture_gain(first, current):
    """تحسن مؤشر الرطوبة عن أول فجر بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def mountain_olive_nursery_soil_moisture_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def mountain_olive_nursery_soil_moisture_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def sandstone_rock_climbing_training_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def climbing_drill_share(playing, notation):
    total = sandstone_rock_climbing_training_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def sandstone_rock_climbing_training_day_state(playing, notation):
    total = sandstone_rock_climbing_training_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def old_sea_maps_museum_facade_width_dp(name):
    return _table(ASTRONOMY_MANUSCRIPT_CASE_WIDTHS, name)


def colorful_balloon_festival_card_radius_dp(name):
    return _table(BLOWN_GLASS_WORKSHOP_BADGE_RADII, name)


def mobile_children_library_list_padding_dp(name):
    return _table(GLOVE_PUPPET_THEATRE_ROW_PADDINGS, name)


def small_sailboat_control_panel_icon_size_dp(name):
    return _table(ILLUSTRATED_CHILDREN_MAGAZINE_TOOLBAR_ICON_SIZES, name)


def normalize_old_coal_mine_guide(value):
    """رمز مرشد مناجم فحم قديمة شكلي ABC123؛ مش عضوية ولا تحقق من جهة."""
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


def is_valid_old_coal_mine_guide(value):
    return normalize_old_coal_mine_guide(value) != ""


def old_coal_mine_guide_number(value):
    code = normalize_old_coal_mine_guide(value)
    return int(code[3:]) if code else -1


def tall_date_harvest_ladder_length_label(centimeters):
    """وصف طول سلم حصاد تمر مدخل يدوياً بالسنتيمتر؛ قياس يدوي بس."""
    v = _num(centimeters)
    if v < 80 or v > 200:
        return "غير محسوبة"
    if v <= 100:
        return "قصير"
    if v <= 140:
        return "متوازن"
    if v <= 170:
        return "طويل"
    return "طويل جداً"


def tall_date_harvest_ladder_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def olive_wood_carving_lessons_left(total, attended):
    return _session_left(total, attended)


def olive_wood_carving_lessons_price(total_price, total):
    return _session_price(total_price, total)


def traditional_shadow_puppet_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def traditional_shadow_puppet_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(traditional_shadow_puppet_total(amount, price_per_hour, kits)
                   / _num(kits))


def seasonal_citrus_tree_grafting_left(total, attended):
    return _session_left(total, attended)


def seasonal_citrus_tree_grafting_price(total_price, total):
    return _session_price(total_price, total)


def natural_honey_candle_making_left(total, used):
    return _session_left(total, used)


def natural_honey_candle_making_price(total_price, total):
    return _session_price(total_price, total)


def coral_islands_ferry_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def coral_islands_ferry_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, coral_islands_ferry_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def outdoor_pickleball_court_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def outdoor_pickleball_court_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(outdoor_pickleball_court_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def craft_product_photography_studio_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def craft_product_photography_studio_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(craft_product_photography_studio_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def shallow_freediving_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def shallow_freediving_kit_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def rare_illustrated_books_left(items):
    return _left_percent(items, "رفوف", "مرتبة", "drawers", "sorted")[0]


def rare_illustrated_books_percent(items):
    return _left_percent(items, "رفوف", "مرتبة", "drawers", "sorted")[1]


def old_market_spice_jars_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def old_market_spice_jars_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def africa_great_rivers_names_memorization_left(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[0]


def africa_great_rivers_names_memorization_percent(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[1]


def colorful_volcanic_rock_samples_left(items):
    return _left_percent(items, "عينات", "مرتبة", "samples", "sorted")[0]


def colorful_volcanic_rock_samples_percent(items):
    return _left_percent(items, "عينات", "مرتبة", "samples", "sorted")[1]


def desert_stargazing_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def desert_stargazing_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def traditional_wooden_boat_sails_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def traditional_wooden_boat_sails_check_next(items):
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


def validate_harvest_wheat_straw_basket_weaving(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد", line,
                  [("مبلغ", "amount", 0)])
    total = harvest_wheat_straw_basket_weaving_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات قش_القمح_لنسج_سلال_الحصاد بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": harvest_wheat_straw_basket_weaving_share(count, total),
                    "تراكمي": harvest_wheat_straw_basket_weaving_share(cumulative, total),
                    "وصف": harvest_wheat_straw_basket_weaving_label(count, total)})
    return out


def validate_saturn_icy_moons_names(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_حفظ_أسماء_أقمار_زحل_الجليدية", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات أقمار_زحل وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات أقمار_زحل لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": saturn_icy_moons_names_diff(goal, done),
                    "نسبة_انحراف": saturn_icy_moons_names_percent(
                        goal, done),
                    "اتجاه": saturn_icy_moons_names_direction(
                        goal, done)})
    return out


def validate_mountain_olive_nursery_soil_moisture(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_رطوبة_تربة_مشتل_زيتون_جبلي", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الرطوبة لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": mountain_olive_nursery_soil_moisture_gain(first, index),
                    "مستوى": mountain_olive_nursery_soil_moisture_level(index)})
    return out


def validate_sandstone_rock_climbing_training(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_تمرين_تسلق_صخور_رملية_رياضي", line,
                  [("تمرين_تسلق", "climbing_drill", 0),
                   ("تمرين_لياقة", "fitness_drill", 0)])
    out = []
    for r in words:
        playing, notation = _num(r["تمرين_تسلق"]), _num(r["تمرين_لياقة"])
        if playing < 0 or notation < 0:
            raise SahlError(
                "ساعات تمرين التسلق وتمرين اللياقة ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "تمرين_تسلق": _norm(playing),
                    "تمرين_لياقة": _norm(notation),
                    "مجموع": sandstone_rock_climbing_training_day_total(playing, notation),
                    "حصة_تمرين_تسلق_صخور": climbing_drill_share(
                        playing, notation),
                    "حالة": sandstone_rock_climbing_training_day_state(playing, notation)})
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


def validate_shallow_freediving_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_غوص_حر_ضحل", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض الغوص الحر الضحل لازم موجب والجاهز بين صفر والعدد")


def validate_rare_illustrated_books_shelves(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_رفوف_كتب_مصورة_نادرة", "رفوف", "مرتبة",
        "drawers", "sorted", 6,
        "رفوف الكتب المصورة النادرة لازم موجبة والمرتبة بين صفر وعددها")


def validate_old_market_spice_jars(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_عبوات_بهارات_سوق_قديم", "عدد", "متوفر",
        "count", "available", 10,
        "عدد عبوات بهارات السوق لازم موجب والمتوفر بين صفر والعدد")


def validate_africa_great_rivers_names_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أسماء_أنهار_أفريقيا_الكبرى", "أسماء", "حفظت",
        "words", "mastered", 24,
        "أسماء أسماء_الأنهار لازم موجبة والمحفوظة بين صفر وعددها")


def validate_colorful_volcanic_rock_samples(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_عينات_صخور_بركانية_ملونة", "عينات", "مرتبة",
        "samples", "sorted", 20,
        "عينات صخور بركانية ملونة لازم موجبة والمرتبة بين صفر وعددها")


def validate_desert_stargazing_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_مراقبة_نجوم_صحراوية", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض مراقبة النجوم الصحراوية لازم موجب والجاهز بين صفر والعدد")


def validate_traditional_wooden_boat_sails_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_أشرعة_قوارب_خشبية_تقليدية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص أشرعة_القوارب الشمسية لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_قش_قمح_لنسج_سلال_حصاد", "harvest_wheat_straw_basket_weaving_value", "harvestWheatStrawBasketWeavingValue", 1, 1),
    ("حدث_ميزانية_قش_قمح_لنسج_سلال_حصاد", "update_harvest_wheat_straw_basket_weaving", "updateHarvestWheatStrawBasketWeaving", 2, 2),
    ("أكبر_بند_قش_قمح_لنسج_سلال_حصاد", "harvest_wheat_straw_basket_weaving_biggest", "harvestWheatStrawBasketWeavingBiggest", 1, 1),
    ("قيمة_هدف_أقمار_زحل_الجليدية", "saturn_icy_moons_names_goal_value", "saturnIcyMoonsNamesGoalValue", 1, 1),
    ("حدث_هدف_أقمار_زحل_الجليدية", "update_saturn_icy_moons_names_goal", "updateSaturnIcyMoonsNamesGoal", 2, 2),
    ("أكبر_فرق_قمر_زحل", "saturn_icy_moons_names_best", "saturnIcyMoonsNamesBest", 1, 1),
    ("قيمة_رطوبة_تربة_مشتل_زيتون", "mountain_olive_nursery_soil_moisture_value", "mountainOliveNurserySoilMoistureValue", 1, 1),
    ("حدث_رطوبة_تربة_مشتل_زيتون", "update_mountain_olive_nursery_soil_moisture", "updateMountainOliveNurserySoilMoisture", 2, 2),
    ("أعلى_رطوبة_تربة_مشتل_زيتون", "mountain_olive_nursery_soil_moisture_top", "mountainOliveNurserySoilMoistureTop", 1, 1),
    ("قيمة_تسلق_صخور_رملية_يوم", "sandstone_rock_climbing_training_value", "sandstoneRockClimbingTrainingValue", 1, 1),
    ("حدث_تسلق_صخور_رملية", "update_sandstone_rock_climbing_training", "updateSandstoneRockClimbingTraining", 2, 2),
    ("أعلى_تسلق_صخور_رملية_يوم", "sandstone_rock_climbing_training_peak_day", "sandstoneRockClimbingTrainingPeakDay", 1, 1),
    ("قيمة_عرض_متحف_خرائط_بحرية", "old_sea_maps_museum_facade_width_value", "oldSeaMapsMuseumFacadeWidthValue", 1, 1),
    ("عين_عرض_متحف_خرائط_بحرية", "set_old_sea_maps_museum_facade_width", "setOldSeaMapsMuseumFacadeWidth", 2, 2),
    ("عرض_متحف_خرائط_بحرية_منتقي", "old_sea_maps_museum_facade_width_of", "oldSeaMapsMuseumFacadeWidthOf", 1, 1),
    ("قيمة_استدارة_بطاقة_مهرجان_بالونات", "colorful_balloon_festival_card_radius_value", "colorfulBalloonFestivalCardRadiusValue", 1, 1),
    ("عين_استدارة_بطاقة_مهرجان_بالونات", "set_colorful_balloon_festival_card_radius", "setColorfulBalloonFestivalCardRadius", 2, 2),
    ("استدارة_بطاقة_مهرجان_بالونات_منتقي", "colorful_balloon_festival_card_radius_of", "colorfulBalloonFestivalCardRadiusOf", 1, 1),
    ("قيمة_حشوة_قائمة_مكتبة_أطفال_متنقلة", "mobile_children_library_list_padding_value", "mobileChildrenLibraryListPaddingValue", 1, 1),
    ("عين_حشوة_قائمة_مكتبة_أطفال_متنقلة", "set_mobile_children_library_list_padding", "setMobileChildrenLibraryListPadding", 2, 2),
    ("حشوة_قائمة_مكتبة_أطفال_متنقلة_منتقي", "mobile_children_library_list_padding_of", "mobileChildrenLibraryListPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير", "small_sailboat_control_panel_icon_size_value", "smallSailboatControlPanelIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير", "set_small_sailboat_control_panel_icon_size", "setSmallSailboatControlPanelIconSize", 2, 2),
    ("حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير_منتقي", "small_sailboat_control_panel_icon_size_of", "smallSailboatControlPanelIconSizeOf", 1, 1),
    ("قيمة_رمز_مرشد_مناجم_فحم_قديمة", "old_coal_mine_guide_code_value", "oldCoalMineGuideCodeValue", 1, 1),
    ("عين_رمز_مرشد_مناجم_فحم_قديمة", "set_old_coal_mine_guide_code", "setOldCoalMineGuideCode", 2, 2),
    ("هل_رمز_مرشد_مناجم_فحم_قديمة_صحيح", "old_coal_mine_guide_code_valid", "oldCoalMineGuideCodeValid", 1, 1),
    ("قيمة_طول_سلم_حصاد_تمر", "tall_date_harvest_ladder_length_value", "tallDateHarvestLadderLengthValue", 1, 1),
    ("عين_طول_سلم_حصاد_تمر", "set_tall_date_harvest_ladder_length", "setTallDateHarvestLadderLength", 2, 2),
    ("وصف_طول_سلم_حصاد_تمر_حقل", "tall_date_harvest_ladder_length_label_of", "tallDateHarvestLadderLengthLabelOf", 1, 1),
    ("قيمة_حصص_تعليم_نحت_خشب_زيتون", "olive_wood_carving_lessons_sessions_value", "oliveWoodCarvingLessonsValue", 1, 1),
    ("احضر_حصة_نحت_زيتون", "attend_olive_wood_carving_lesson", "attendOliveWoodCarvingLessons", 1, 1),
    ("باقي_نحت_زيتون_بطاقة", "olive_wood_carving_lessons_sessions_left_of", "oliveWoodCarvingLessonsLeftOf", 1, 1),
    ("قيمة_عدة_غوص_حر_ضحل", "shallow_freediving_kit_value", "shallowFreedivingKitValue", 1, 1),
    ("جهز_غرض_غوص_حر_ضحل", "prepare_shallow_freediving_item", "prepareShallowFreedivingItem", 2, 3),
    ("ناقص_عدة_غوص_حر_لوحة", "shallow_freediving_kit_missing_of", "shallowFreedivingKitMissingOf", 1, 1),
    ("قيمة_قاعة_عرض_دمى_ظل_تقليدية", "traditional_shadow_puppet_hall_value", "traditionalShadowPuppetHallValue", 1, 1),
    ("بدل_جاهزية_قاعة_دمى_ظل", "toggle_traditional_shadow_puppet_hall_ready", "toggleTraditionalShadowPuppetHallReady", 1, 1),
    ("إجمالي_قاعة_دمى_ظل_بطاقة", "traditional_shadow_puppet_hall_total_of", "traditionalShadowPuppetHallTotalOf", 1, 1),
    ("قيمة_رفوف_كتب_مصورة_نادرة", "rare_illustrated_books_shelves_value", "rareIllustratedBooksShelvesValue", 1, 1),
    ("رتب_رف_كتب_مصورة_نادرة", "sort_rare_illustrated_books_shelves", "sortRareIllustratedBooksShelves", 2, 3),
    ("باقي_رفوف_كتب_مصورة_نادرة_لوحة", "rare_illustrated_books_shelves_left_of", "rareIllustratedBooksShelvesLeftOf", 1, 1),
    ("قيمة_ورش_تطعيم_حمضيات", "seasonal_citrus_tree_grafting_workshops_value", "seasonalCitrusTreeGraftingValue", 1, 1),
    ("احضر_ورشة_تطعيم_حمضيات", "attend_seasonal_citrus_tree_grafting_lesson", "attendSeasonalCitrusTreeGraftingLesson", 1, 1),
    ("باقي_ورش_تطعيم_حمضيات_بطاقة", "seasonal_citrus_tree_grafting_left_of", "seasonalCitrusTreeGraftingLeftOf", 1, 1),
    ("قيمة_عبوات_بهارات_سوق", "old_market_spice_jars_value", "oldMarketSpiceJarsValue", 1, 1),
    ("وفر_عبوة_بهارات_سوق", "stock_old_market_spice_jars", "stockOldMarketSpiceJars", 2, 3),
    ("ناقص_عبوات_بهارات_سوق_لوحة", "old_market_spice_jars_missing_of", "oldMarketSpiceJarsMissingOf", 1, 1),
    ("قيمة_ورش_صناعة_شموع_عسل_طبيعي", "natural_honey_candle_making_lesson_value", "naturalHoneyCandleMakingValue", 1, 1),
    ("احضر_ورشة_شموع_عسل", "attend_natural_honey_candle_making_workshop", "attendNaturalHoneyCandleMakingWorkshop", 1, 1),
    ("باقي_ورش_صناعة_شموع_عسل_طبيعي_بطاقة", "natural_honey_candle_making_left_of", "naturalHoneyCandleMakingLeftOf", 1, 1),
    ("قيمة_حفظ_أسماء_أنهار_أفريقيا_الكبرى", "africa_great_rivers_names_memorization_value", "africaGreatRiversNamesMemorizationValue", 1, 1),
    ("تقدم_اسم_نهر_أفريقي", "advance_africa_great_rivers_names_memorization_word", "advanceAfricaGreatRiversNamesMemorizationWord", 2, 3),
    ("باقي_أسماء_أنهار_أفريقيا_لوحة", "africa_great_rivers_names_memorization_left_of", "africaGreatRiversNamesMemorizationLeftOf", 1, 1),
    ("قيمة_عبارة_جزر", "coral_islands_ferry_trip_value", "coralIslandsFerryTripValue", 1, 1),
    ("بدل_تأكيد_عبارة_جزر", "toggle_coral_islands_ferry_trip_confirm", "toggleCoralIslandsFerryTripConfirm", 1, 1),
    ("باقي_عبارة_جزر_بطاقة", "coral_islands_ferry_trip_balance_of", "coralIslandsFerryTripBalanceOf", 1, 1),
    ("قيمة_عينات_صخور_بركانية", "colorful_volcanic_rock_samples_value", "colorfulVolcanicRockSamplesValue", 1, 1),
    ("رتب_عينة_صخر_بركاني", "sort_colorful_volcanic_rock_samples", "sortColorfulVolcanicRockSamples", 2, 3),
    ("باقي_عينات_صخور_بركانية_لوحة", "colorful_volcanic_rock_samples_left_of", "colorfulVolcanicRockSamplesLeftOf", 1, 1),
    ("قيمة_ملعب_بيكل_بول", "outdoor_pickleball_court_value", "outdoorPickleballCourtValue", 1, 1),
    ("بدل_جاهزية_ملعب_بيكل_بول", "toggle_outdoor_pickleball_court_ready", "toggleOutdoorPickleballCourtReady", 1, 1),
    ("إجمالي_ملعب_بيكل_بول_بطاقة", "outdoor_pickleball_court_total_of", "outdoorPickleballCourtTotalOf", 1, 1),
    ("قيمة_عدة_مراقبة_نجوم_صحراوية", "desert_stargazing_kit_value", "desertStargazingKitValue", 1, 1),
    ("جهز_غرض_مراقبة_نجوم", "prepare_desert_stargazing_item", "prepareDesertStargazingItem", 2, 3),
    ("ناقص_عدة_مراقبة_نجوم_صحراوية_لوحة", "desert_stargazing_kit_missing_of", "desertStargazingKitMissingOf", 1, 1),
    ("قيمة_استوديو_تصوير_منتجات_حرفية", "craft_product_photography_studio_value", "craftProductPhotographyStudioValue", 1, 1),
    ("بدل_تأكيد_استوديو_تصوير_منتجات_حرفية", "toggle_craft_product_photography_studio_confirm", "toggleCraftProductPhotographyStudioConfirm", 1, 1),
    ("إجمالي_تصوير_منتجات_حرفية_بطاقة", "craft_product_photography_studio_total_of", "craftProductPhotographyStudioTotalOf", 1, 1),
    ("قيمة_لوحة_أشرعة_قوارب", "traditional_wooden_boat_sails_check_value", "traditionalWoodenBoatSailsCheckValue", 1, 1),
    ("بدل_تم_فحص_شراع_قارب", "toggle_traditional_wooden_boat_sails_check_done", "toggleTraditionalWoodenBoatSailsCheckDone", 2, 2),
    ("متأخرات_فحص_أشرعة_قوارب_لوحة", "traditional_wooden_boat_sails_check_overdue_of", "traditionalWoodenBoatSailsCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_قش_قمح_لنسج_سلال_حصاد", "harvest_wheat_straw_basket_weaving_total", "harvestWheatStrawBasketWeavingTotal", 1, 1),
    ("حصة_بند_قش_قمح_لنسج_سلال_حصاد", "harvest_wheat_straw_basket_weaving_share", "harvestWheatStrawBasketWeavingShare", 2, 2),
    ("وصف_بند_قش_قمح_لنسج_سلال_حصاد", "harvest_wheat_straw_basket_weaving_label", "harvestWheatStrawBasketWeavingLabel", 2, 2),
    ("فرق_أقمار_زحل_الجليدية", "saturn_icy_moons_names_diff", "saturnIcyMoonsNamesDiff", 2, 2),
    ("نسبة_انحراف_قمر_زحل", "saturn_icy_moons_names_percent", "saturnIcyMoonsNamesPercent", 2, 2),
    ("اتجاه_انحراف_قمر_زحل", "saturn_icy_moons_names_direction", "saturnIcyMoonsNamesDirection", 2, 2),
    ("تغير_رطوبة_تربة_مشتل_زيتون", "mountain_olive_nursery_soil_moisture_gain", "mountainOliveNurserySoilMoistureGain", 2, 2),
    ("مستوى_رطوبة_تربة_مشتل_زيتون", "mountain_olive_nursery_soil_moisture_level", "mountainOliveNurserySoilMoistureLevel", 1, 1),
    ("متوسط_رطوبة_تربة_مشتل_زيتون", "mountain_olive_nursery_soil_moisture_average", "mountainOliveNurserySoilMoistureAverage", 1, 1),
    ("مجموع_تسلق_صخور_رملية_يوم", "sandstone_rock_climbing_training_day_total", "sandstoneRockClimbingTrainingDayTotal", 2, 2),
    ("حصة_تمرين_تسلق_صخور", "climbing_drill_share", "climbingDrillShare", 2, 2),
    ("حالة_تسلق_صخور_رملية_يوم", "sandstone_rock_climbing_training_day_state", "sandstoneRockClimbingTrainingDayState", 2, 2),
    ("عرض_متحف_خرائط_بحرية_قيمة", "old_sea_maps_museum_facade_width_dp", "oldSeaMapsMuseumFacadeWidthDp", 1, 1),
    ("استدارة_بطاقة_مهرجان_بالونات_قيمة", "colorful_balloon_festival_card_radius_dp", "colorfulBalloonFestivalCardRadiusDp", 1, 1),
    ("حشوة_قائمة_مكتبة_أطفال_متنقلة_قيمة", "mobile_children_library_list_padding_dp", "mobileChildrenLibraryListPaddingDp", 1, 1),
    ("حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير_قيمة", "small_sailboat_control_panel_icon_size_dp", "smallSailboatControlPanelIconSizeDp", 1, 1),
    ("نظف_رمز_مرشد_مناجم_فحم_قديمة", "normalize_old_coal_mine_guide_code", "normalizeOldCoalMineGuideCode", 1, 1),
    ("هل_رمز_مرشد_مناجم_فحم_قديمة_شكلي", "is_valid_old_coal_mine_guide_code", "isValidOldCoalMineGuideCode", 1, 1),
    ("رقم_رمز_مرشد_مناجم_فحم_قديمة", "old_coal_mine_guide_code_number", "oldCoalMineGuideCodeNumber", 1, 1),
    ("وصف_طول_سلم_حصاد_تمر_عالي", "tall_date_harvest_ladder_length_label", "tallDateHarvestLadderLengthLabel", 1, 1),
    ("باقي_عن_مرجع_سلم_حصاد_تمر", "tall_date_harvest_ladder_length_left", "tallDateHarvestLadderLengthLeft", 1, 1),
    ("حصص_تعليم_نحت_خشب_زيتون_باقية", "olive_wood_carving_lessons_sessions_remaining", "oliveWoodCarvingLessonsSessionsLeft", 2, 2),
    ("سعر_حصة_نحت_زيتون", "olive_wood_carving_lessons_class_price", "oliveWoodCarvingLessonsSessionPrice", 2, 2),
    ("أغراض_غوص_حر_ضحل_ناقصة", "shallow_freediving_items_missing", "shallow_freedivingItemsMissing", 1, 1),
    ("نسبة_تجهيز_عدة_غوص_حر_ضحل", "shallow_freediving_kit_percent", "shallowFreedivingKitPercent", 1, 1),
    ("إجمالي_استئجار_قاعة_عرض_دمى_ظل_تقليدية", "traditional_shadow_puppet_hall_total", "traditionalShadowPuppetHallTotal", 3, 3),
    ("نصيب_قاعة_دمى_ظل", "traditional_shadow_puppet_hall_share", "traditionalShadowPuppetHallShare", 3, 3),
    ("رفوف_كتب_مصورة_نادرة_باقية", "rare_illustrated_books_shelves_left", "rareIllustratedBooksShelvesLeft", 1, 1),
    ("نسبة_ترتيب_رفوف_كتب_مصورة_نادرة", "rare_illustrated_books_shelves_percent", "rareIllustratedBooksShelvesPercent", 1, 1),
    ("ورش_تطعيم_حمضيات_باقية", "seasonal_citrus_tree_grafting_left", "seasonalCitrusTreeGraftingLeft", 2, 2),
    ("سعر_ورشة_تطعيم_حمضيات", "seasonal_citrus_tree_grafting_price", "seasonalCitrusTreeGraftingPrice", 2, 2),
    ("عبوات_بهارات_سوق_ناقصة", "old_market_spice_jars_missing", "oldMarketSpiceJarsMissing", 1, 1),
    ("نسبة_توفر_عبوات_بهارات_سوق", "old_market_spice_jars_stock_percent", "oldMarketSpiceJarsStockPercent", 1, 1),
    ("ورش_صناعة_شموع_عسل_طبيعي_باقية", "natural_honey_candle_making_workshops_left", "naturalHoneyCandleMakingWorkshopsLeft", 2, 2),
    ("سعر_ورشة_شموع_عسل", "natural_honey_candle_making_workshop_price", "naturalHoneyCandleMakingWorkshopPrice", 2, 2),
    ("أسماء_أنهار_أفريقيا_باقية", "africa_great_rivers_names_memorization_words_left", "africaGreatRiversNamesMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أسماء_أنهار_أفريقيا_الكبرى", "africa_great_rivers_names_memorization_percent", "africaGreatRiversNamesMemorizationPercent", 1, 1),
    ("إجمالي_عبارة_جزر_سياحي", "coral_islands_ferry_trip_total", "coralIslandsFerryTripTotal", 2, 2),
    ("باقي_حساب_عبارة_جزر", "coral_islands_ferry_trip_balance", "coralIslandsFerryTripBalance", 3, 3),
    ("عينات_صخور_بركانية_باقية", "colorful_volcanic_rock_samples_left", "colorfulVolcanicRockSamplesLeft", 1, 1),
    ("نسبة_ترتيب_عينات_صخور_بركانية_ملونة", "colorful_volcanic_rock_samples_percent", "colorfulVolcanicRockSamplesPercent", 1, 1),
    ("إجمالي_ملعب_بيكل_بول_جلسات", "outdoor_pickleball_court_total", "outdoorPickleballCourtTotal", 4, 4),
    ("نصيب_لاعب_بيكل_بول", "outdoor_pickleball_court_player_share", "outdoorPickleballParticipantShare", 4, 4),
    ("أغراض_مراقبة_نجوم_ناقصة", "desert_stargazing_items_missing", "desertStargazingItemsMissing", 1, 1),
    ("نسبة_تجهيز_مراقبة_نجوم", "desert_stargazing_kit_percent", "desertStargazingKitPercent", 1, 1),
    ("إجمالي_حجز_تصوير_منتجات_حرفية", "craft_product_photography_studio_total", "craftProductPhotographyStudioTotal", 3, 3),
    ("نصيب_استوديو_تصوير_منتجات_حرفية", "craft_product_photography_studio_share", "craftProductPhotographyStudioShare", 3, 3),
    ("فحوص_أشرعة_قوارب_متأخرة", "traditional_wooden_boat_sails_checks_overdue", "traditionalWoodenBoatSailsChecksOverdue", 1, 1),
    ("أقرب_فحص_شراع_قارب", "traditional_wooden_boat_sails_check_next", "traditionalWoodenBoatSailsCheckNext", 1, 1),
    ("مكونات_أندرويد_دي_أو", "android_do_components", "androidDoComponents", 0, 0),
]
WAVE_DO_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_DO_ARITY[_ar] = (_lo, _hi, f"SahlWaveDO.{_java}")
    WAVE_DO_ARITY[_en] = (_lo, _hi, f"SahlWaveDO.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد", "harvest_wheat_straw_basket_weaving_cost_chart", "harvestWheatStrawBasketWeavingCostChart"),
    ("رسم_هدف_حفظ_أسماء_أقمار_زحل_الجليدية", "saturn_icy_moons_names_goal_chart", "saturnIcyMoonsNamesGoalChart"),
    ("رسم_مؤشر_رطوبة_تربة_مشتل_زيتون_جبلي", "mountain_olive_nursery_soil_moisture_chart", "mountainOliveNurserySoilMoistureChart"),
    ("رسم_ساعات_تمرين_تسلق_صخور_رملية_رياضي", "sandstone_rock_climbing_training_chart", "sandstoneRockClimbingTrainingChart"),
    ("منتقي_عرض_واجهة_متحف_خرائط_بحرية_قديمة", "old_sea_maps_museum_facade_width_picker", "oldSeaMapsMuseumFacadeWidthPicker"),
    ("منتقي_استدارة_بطاقة_مهرجان_بالونات_ملونة", "colorful_balloon_festival_card_radius_picker", "colorfulBalloonFestivalCardRadiusPicker"),
    ("منتقي_حشوة_قائمة_مكتبة_أطفال_متنقلة", "mobile_children_library_list_padding_picker", "mobileChildrenLibraryListPaddingPicker"),
    ("منتقي_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير", "small_sailboat_control_panel_icon_size_picker", "smallSailboatControlPanelIconSizePicker"),
    ("حقل_رمز_مرشد_مناجم_فحم_قديمة", "old_coal_mine_guide_code_input", "oldCoalMineGuideCodeInput"),
    ("حقل_طول_سلم_حصاد_تمر_عالي", "tall_date_harvest_ladder_length_input", "tallDateHarvestLadderLengthInput"),
    ("بطاقة_حصص_تعليم_نحت_خشب_زيتون", "olive_wood_carving_lessons_sessions_card", "oliveWoodCarvingLessonsCard"),
    ("لوحة_تجهيز_عدة_غوص_حر_ضحل", "shallow_freediving_kit_board", "shallowFreedivingKitBoard"),
    ("بطاقة_استئجار_قاعة_عرض_دمى_ظل_تقليدية", "traditional_shadow_puppet_hall_card", "traditionalShadowPuppetHallCard"),
    ("لوحة_تنظيم_رفوف_كتب_مصورة_نادرة", "rare_illustrated_books_shelves_board", "rareIllustratedBooksShelvesBoard"),
    ("بطاقة_ورش_تطعيم_أشجار_حمضيات_موسمي", "seasonal_citrus_tree_grafting_workshops_card", "seasonalCitrusTreeGraftingCard"),
    ("لوحة_جرد_عبوات_بهارات_سوق_قديم", "old_market_spice_jars_board", "oldMarketSpiceJarsBoard"),
    ("بطاقة_ورش_صناعة_شموع_عسل_طبيعي", "natural_honey_candle_making_workshop_card", "naturalHoneyCandleMakingWorkshopCard"),
    ("لوحة_متابعة_حفظ_أسماء_أنهار_أفريقيا_الكبرى", "africa_great_rivers_names_memorization_board", "africaGreatRiversNamesMemorizationBoard"),
    ("بطاقة_رحلة_عبارة_جزر_مرجانية", "coral_islands_ferry_trip_card", "coralIslandsFerryTripCard"),
    ("لوحة_ترتيب_عينات_صخور_بركانية_ملونة", "colorful_volcanic_rock_samples_board", "colorfulVolcanicRockSamplesBoard"),
    ("بطاقة_حجز_ملعب_بيكل_بول_خارجي", "outdoor_pickleball_court_card", "outdoorPickleballCourtCard"),
    ("لوحة_تجهيز_عدة_مراقبة_نجوم_صحراوية", "desert_stargazing_kit_board", "desertStargazingKitBoard"),
    ("بطاقة_حجز_استوديو_تصوير_منتجات_حرفية", "craft_product_photography_studio_hall_card", "craftProductPhotographyStudioCard"),
    ("لوحة_فحص_أشرعة_قوارب_خشبية_تقليدية", "traditional_wooden_boat_sails_check_board", "traditionalWoodenBoatSailsCheckBoard"),
]
WAVE_DO_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_DO_CONTAINER[_ar] = f"SahlWaveDO.{_java}"
    WAVE_DO_CONTAINER[_en] = f"SahlWaveDO.{_java}"
ANDROID_DO_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_do(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات DO."""
    list_checks = {
        "رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد": validate_harvest_wheat_straw_basket_weaving,
        "harvest_wheat_straw_basket_weaving_cost_chart": validate_harvest_wheat_straw_basket_weaving,
        "رسم_هدف_حفظ_أسماء_أقمار_زحل_الجليدية": validate_saturn_icy_moons_names,
        "saturn_icy_moons_names_goal_chart": validate_saturn_icy_moons_names,
        "رسم_مؤشر_رطوبة_تربة_مشتل_زيتون_جبلي": validate_mountain_olive_nursery_soil_moisture,
        "mountain_olive_nursery_soil_moisture_chart": validate_mountain_olive_nursery_soil_moisture,
        "رسم_ساعات_تمرين_تسلق_صخور_رملية_رياضي": validate_sandstone_rock_climbing_training,
        "sandstone_rock_climbing_training_chart": validate_sandstone_rock_climbing_training,
        "لوحة_تجهيز_عدة_غوص_حر_ضحل": validate_shallow_freediving_kit,
        "shallow_freediving_kit_board": validate_shallow_freediving_kit,
        "لوحة_تنظيم_رفوف_كتب_مصورة_نادرة": validate_rare_illustrated_books_shelves,
        "rare_illustrated_books_shelves_board": validate_rare_illustrated_books_shelves,
        "لوحة_جرد_عبوات_بهارات_سوق_قديم": validate_old_market_spice_jars,
        "old_market_spice_jars_board": validate_old_market_spice_jars,
        "لوحة_متابعة_حفظ_أسماء_أنهار_أفريقيا_الكبرى": validate_africa_great_rivers_names_memorization,
        "africa_great_rivers_names_memorization_board": validate_africa_great_rivers_names_memorization,
        "لوحة_ترتيب_عينات_صخور_بركانية_ملونة": validate_colorful_volcanic_rock_samples,
        "colorful_volcanic_rock_samples_board": validate_colorful_volcanic_rock_samples,
        "لوحة_تجهيز_عدة_مراقبة_نجوم_صحراوية": validate_desert_stargazing_kit,
        "desert_stargazing_kit_board": validate_desert_stargazing_kit,
        "لوحة_فحص_أشرعة_قوارب_خشبية_تقليدية": validate_traditional_wooden_boat_sails_check,
        "traditional_wooden_boat_sails_check_board": validate_traditional_wooden_boat_sails_check,
    }
    option_checks = {
        "منتقي_عرض_واجهة_متحف_خرائط_بحرية_قديمة": lambda v: old_sea_maps_museum_facade_width_dp(v) >= 0,
        "old_sea_maps_museum_facade_width_picker":
            lambda v: old_sea_maps_museum_facade_width_dp(v) >= 0,
        "منتقي_استدارة_بطاقة_مهرجان_بالونات_ملونة": lambda v: colorful_balloon_festival_card_radius_dp(v) >= 0,
        "colorful_balloon_festival_card_radius_picker": lambda v: colorful_balloon_festival_card_radius_dp(v) >= 0,
        "منتقي_حشوة_قائمة_مكتبة_أطفال_متنقلة": lambda v: mobile_children_library_list_padding_dp(v) >= 0,
        "mobile_children_library_list_padding_picker": lambda v: mobile_children_library_list_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير": lambda v: small_sailboat_control_panel_icon_size_dp(v) >= 0,
        "small_sailboat_control_panel_icon_size_picker": lambda v: small_sailboat_control_panel_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_تعليم_نحت_خشب_زيتون", "olive_wood_carving_lessons_sessions_card"), 1,
         lambda v: v > 0, "حصص نحت خشب الزيتون لازم تكون موجبة"),
        (("بطاقة_استئجار_قاعة_عرض_دمى_ظل_تقليدية", "traditional_shadow_puppet_hall_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار قاعة دمى ظل فرقة دمى الظل لازم 1..12"),
        (("بطاقة_ورش_تطعيم_أشجار_حمضيات_موسمي", "seasonal_citrus_tree_grafting_workshops_card"), 1,
         lambda v: v > 0, "ورش صناعة تطعيم الحمضيات لازم تكون موجبة"),
        (("بطاقة_ورش_صناعة_شموع_عسل_طبيعي", "natural_honey_candle_making_workshop_card"), 1,
         lambda v: v > 0, "ورش شموع العسل لازم تكون موجبة"),
        (("بطاقة_رحلة_عبارة_جزر_مرجانية", "coral_islands_ferry_trip_card"), 1,
         lambda v: 1 <= v <= 30, "ركاب رحلة عبارة الجزر المرجانية لازم 1..30"),
        (("بطاقة_حجز_ملعب_بيكل_بول_خارجي", "outdoor_pickleball_court_card"), 1,
         lambda v: 1 <= v <= 40, "مشاركو ملعب بيكل بول خارجي لازم 1..40"),
        (("بطاقة_حجز_استوديو_تصوير_منتجات_حرفية", "craft_product_photography_studio_hall_card"), 1,
         lambda v: 1 <= v <= 8, "ساعات حجز استوديو تصوير المنتجات الحرفية لازم 1..8"),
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
                if name in ("حقل_رمز_مرشد_مناجم_فحم_قديمة",
                            "old_coal_mine_guide_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_old_coal_mine_guide(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_مرشد_مناجم_فحم_قديمة رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_سلم_حصاد_تمر_عالي",
                            "tall_date_harvest_ladder_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول سلم حصاد التمر اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_do_builtins(out=None, call_value=None):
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
        h = {"__uiCT": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiCT") in kinds:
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
     b_files_top) = chart("رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد",
                        validate_harvest_wheat_straw_basket_weaving, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_حفظ_أسماء_أقمار_زحل_الجليدية",
                          validate_saturn_icy_moons_names, "فرق")
    (b_air, b_calm_index_value, b_air_update,
     b_calm_index_top) = chart("رسم_مؤشر_رطوبة_تربة_مشتل_زيتون_جبلي",
                         validate_mountain_olive_nursery_soil_moisture, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_تمرين_تسلق_صخور_رملية_رياضي",
                           validate_sandstone_rock_climbing_training, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_واجهة_متحف_خرائط_بحرية_قديمة",
                                   ASTRONOMY_MANUSCRIPT_CASE_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_بطاقة_مهرجان_بالونات_ملونة",
                                 BLOWN_GLASS_WORKSHOP_BADGE_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_قائمة_مكتبة_أطفال_متنقلة", GLOVE_PUPPET_THEATRE_ROW_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير",
                                ILLUSTRATED_CHILDREN_MAGAZINE_TOOLBAR_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_pigeon(a, line):
        arity(a, 1, 3, "حقل_رمز_مرشد_مناجم_فحم_قديمة", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_old_coal_mine_guide(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مرشد مناجم الفحم القديمة لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_مرشد_مناجم_فحم_قديمة: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_مرشد_مناجم_فحم_قديمة", title=title,
                      value=value, __cb=cb)

    def b_pigeon_set(a, line):
        arity(a, 2, 2, "عين_رمز_مرشد_مناجم_فحم_قديمة", line)
        h = as_handle(a[0], ("حقل_رمز_مرشد_مناجم_فحم_قديمة",),
                      "عين_رمز_مرشد_مناجم_فحم_قديمة", line)
        raw = _text(a[1])
        value = normalize_old_coal_mine_guide(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مرشد مناجم الفحم القديمة لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_length(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول سلم حصاد التمر لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول سلم حصاد التمر اليدوي لازم 80..200", line)
        return _norm(v)

    def _length_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": tall_date_harvest_ladder_length_label(v),
                "باقي": tall_date_harvest_ladder_length_left(v), "مدخلة": True}

    def b_tall_date_harvest_ladder(a, line):
        arity(a, 1, 3, "حقل_طول_سلم_حصاد_تمر_عالي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_length(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_سلم_حصاد_تمر_عالي: {title} = "
             f"{_length_dict(v)['وصف']}]")
        return handle("حقل_طول_سلم_حصاد_تمر_عالي", title=title,
                      value=v, __cb=cb)

    def b_tall_date_harvest_ladder_value(a, line):
        arity(a, 1, 1, "قيمة_طول_سلم_حصاد_تمر", line)
        h = as_handle(a[0], ("حقل_طول_سلم_حصاد_تمر_عالي",),
                      "قيمة_طول_سلم_حصاد_تمر", line)
        return _length_dict(h["value"])

    def b_tall_date_harvest_ladder_set(a, line):
        arity(a, 2, 2, "عين_طول_سلم_حصاد_تمر", line)
        h = as_handle(a[0], ("حقل_طول_سلم_حصاد_تمر_عالي",),
                      "عين_طول_سلم_حصاد_تمر", line)
        v = _parse_length(a[1], line)
        if h["value"] != v:
            h["value"] = v
            fire(h, _length_dict(v), line)
        return _length_dict(v)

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
        "لوحة_تجهيز_عدة_غوص_حر_ضحل", validate_shallow_freediving_kit, shallow_freediving_kit_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_رفوف_كتب_مصورة_نادرة", validate_rare_illustrated_books_shelves, rare_illustrated_books_left)
    (b_oilpaint, b_old_market_spice_jars_value, b_oilpaint_metric) = board(
        "لوحة_جرد_عبوات_بهارات_سوق_قديم", validate_old_market_spice_jars, old_market_spice_jars_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أسماء_أنهار_أفريقيا_الكبرى", validate_africa_great_rivers_names_memorization, africa_great_rivers_names_memorization_left)
    (b_coins, b_coins_value, b_coins_metric) = board(
        "لوحة_ترتيب_عينات_صخور_بركانية_ملونة", validate_colorful_volcanic_rock_samples, colorful_volcanic_rock_samples_left)
    (b_cave, b_desert_stargazing_kit_value, b_cave_metric) = board(
        "لوحة_تجهيز_عدة_مراقبة_نجوم_صحراوية", validate_desert_stargazing_kit, desert_stargazing_kit_missing)
    (b_solar_pump, b_solar_pump_value, b_solar_pump_metric) = board(
        "لوحة_فحص_أشرعة_قوارب_خشبية_تقليدية", validate_traditional_wooden_boat_sails_check,
        traditional_wooden_boat_sails_check_overdue)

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
        if kind == "بطاقة_حصص_تعليم_نحت_خشب_زيتون":
            need(_num(s["حصص"]) > 0,
                 "حصص نحت خشب الزيتون لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص نحت خشب الزيتون المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص نحت خشب الزيتون ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_قاعة_عرض_دمى_ظل_تقليدية":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار قاعة دمى ظل فرقة دمى الظل لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض القاعة عرض دمى ظل تقليدية وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_تطعيم_أشجار_حمضيات_موسمي":
            need(_num(s["حصص"]) > 0,
                 "ورش صناعة تطعيم الحمضيات لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش صناعة تطعيم الحمضيات المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش صناعة تطعيم الحمضيات ماينفعش سالباً")
        elif kind == "بطاقة_ورش_صناعة_شموع_عسل_طبيعي":
            need(_num(s["حصص"]) > 0,
                 "ورش شموع العسل لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش شموع العسل المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش شموع العسل ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_عبارة_جزر_مرجانية":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "ركاب رحلة عبارة الجزر المرجانية لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة المركب الشراعي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= coral_islands_ferry_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_ملعب_بيكل_بول_خارجي":
            need(1 <= _num(s["مشاركون"]) <= 40,
                 "مشاركو ملعب بيكل بول خارجي لازم 1..40")
            need(_num(s["سعر_مشارك"]) >= 0
                 and _num(s["جلسات"]) >= 0
                 and _num(s["سعر_جلسة"]) >= 0,
                 "أسعار ملعب بيكل بول خارجي وجلساتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_استوديو_تصوير_منتجات_حرفية":
            need(1 <= _num(s["ساعات"]) <= 8,
                 "ساعات حجز استوديو تصوير المنتجات الحرفية لازم 1..8")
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

    (b_violin, b_olive_wood_carving_lessons_sessions_value, b_violin_act,
     b_violin_metric) = card(
        "بطاقة_حصص_تعليم_نحت_خشب_زيتون",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": olive_wood_carving_lessons_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": olive_wood_carving_lessons_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: olive_wood_carving_lessons_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_cogRailway, b_cogRailway_value, b_cogRailway_act,
     b_cogRailway_metric) = card(
        "بطاقة_استئجار_قاعة_عرض_دمى_ظل_تقليدية",
        ["ساعات", "سعر_ساعة", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": traditional_shadow_puppet_total(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "نصيب_استوديو": traditional_shadow_puppet_share(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: traditional_shadow_puppet_total(s["ساعات"], s["سعر_ساعة"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_تطعيم_أشجار_حمضيات_موسمي",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": seasonal_citrus_tree_grafting_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": seasonal_citrus_tree_grafting_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: seasonal_citrus_tree_grafting_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_coffee, b_coffee_value, b_coffee_act,
     b_coffee_metric) = card(
        "بطاقة_ورش_صناعة_شموع_عسل_طبيعي",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": natural_honey_candle_making_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_شموع_عسل": natural_honey_candle_making_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: natural_honey_candle_making_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_عبارة_جزر_مرجانية",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": coral_islands_ferry_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": coral_islands_ferry_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       coral_islands_ferry_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: coral_islands_ferry_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_badminton, b_badminton_value, b_badminton_act,
     b_badminton_metric) = card(
        "بطاقة_حجز_ملعب_بيكل_بول_خارجي",
        ["مشاركون", "سعر_مشارك", "جلسات", "سعر_جلسة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مشاركون": int(_num(s["مشاركون"])),
                   "جلسات": int(_num(s["جلسات"])),
                   "إجمالي": outdoor_pickleball_court_total(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "نصيب_مشارك": outdoor_pickleball_court_share(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: outdoor_pickleball_court_total(s["مشاركون"], s["سعر_مشارك"],
                              s["جلسات"], s["سعر_جلسة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_craft_product_photography_studio_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_استوديو_تصوير_منتجات_حرفية",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": craft_product_photography_studio_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_صالة": craft_product_photography_studio_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: craft_product_photography_studio_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_قش_قمح_لنسج_سلال_حصاد"),
        (b_goal, "رسم_هدف_حفظ_أسماء_أقمار_زحل_الجليدية"),
        (b_air, "رسم_مؤشر_رطوبة_تربة_مشتل_زيتون_جبلي"),
        (b_power, "رسم_ساعات_تمرين_تسلق_صخور_رملية_رياضي"),
        (b_grid, "منتقي_عرض_واجهة_متحف_خرائط_بحرية_قديمة"),
        (b_badge, "منتقي_استدارة_بطاقة_مهرجان_بالونات_ملونة"),
        (b_header, "منتقي_حشوة_قائمة_مكتبة_أطفال_متنقلة"),
        (b_playing, "منتقي_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير"),
        (b_pigeon, "حقل_رمز_مرشد_مناجم_فحم_قديمة"),
        (b_tall_date_harvest_ladder, "حقل_طول_سلم_حصاد_تمر_عالي"),
        (b_violin, "بطاقة_حصص_تعليم_نحت_خشب_زيتون"),
        (b_tripbag, "لوحة_تجهيز_عدة_غوص_حر_ضحل"),
        (b_cogRailway, "بطاقة_استئجار_قاعة_عرض_دمى_ظل_تقليدية"),
        (b_drawers, "لوحة_تنظيم_رفوف_كتب_مصورة_نادرة"),
        (b_pool, "بطاقة_ورش_تطعيم_أشجار_حمضيات_موسمي"),
        (b_oilpaint, "لوحة_جرد_عبوات_بهارات_سوق_قديم"),
        (b_coffee, "بطاقة_ورش_صناعة_شموع_عسل_طبيعي"),
        (b_proverb, "لوحة_متابعة_حفظ_أسماء_أنهار_أفريقيا_الكبرى"),
        (b_hallcard, "بطاقة_رحلة_عبارة_جزر_مرجانية"),
        (b_coins, "لوحة_ترتيب_عينات_صخور_بركانية_ملونة"),
        (b_badminton, "بطاقة_حجز_ملعب_بيكل_بول_خارجي"),
        (b_cave, "لوحة_تجهيز_عدة_مراقبة_نجوم_صحراوية"),
        (b_studio, "بطاقة_حجز_استوديو_تصوير_منتجات_حرفية"),
        (b_solar_pump, "لوحة_فحص_أشرعة_قوارب_خشبية_تقليدية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_قش_قمح_لنسج_سلال_حصاد": b_files_value,
        "حدث_ميزانية_قش_قمح_لنسج_سلال_حصاد": b_files_update,
        "أكبر_بند_قش_قمح_لنسج_سلال_حصاد": b_files_top,
        "قيمة_هدف_أقمار_زحل_الجليدية": b_goal_value,
        "حدث_هدف_أقمار_زحل_الجليدية": b_goal_update,
        "أكبر_فرق_قمر_زحل": b_goal_top,
        "قيمة_رطوبة_تربة_مشتل_زيتون": b_calm_index_value,
        "حدث_رطوبة_تربة_مشتل_زيتون": b_air_update,
        "أعلى_رطوبة_تربة_مشتل_زيتون": b_calm_index_top,
        "قيمة_تسلق_صخور_رملية_يوم": b_power_value,
        "حدث_تسلق_صخور_رملية": b_power_update,
        "أعلى_تسلق_صخور_رملية_يوم": b_power_top,
        "قيمة_عرض_متحف_خرائط_بحرية": b_grid_value,
        "عين_عرض_متحف_خرائط_بحرية": b_grid_set,
        "عرض_متحف_خرائط_بحرية_منتقي": derived(b_grid_value,
                                     old_sea_maps_museum_facade_width_dp),
        "قيمة_استدارة_بطاقة_مهرجان_بالونات": b_badge_value,
        "عين_استدارة_بطاقة_مهرجان_بالونات": b_badge_set,
        "استدارة_بطاقة_مهرجان_بالونات_منتقي": derived(b_badge_value, colorful_balloon_festival_card_radius_dp),
        "قيمة_حشوة_قائمة_مكتبة_أطفال_متنقلة": b_header_value,
        "عين_حشوة_قائمة_مكتبة_أطفال_متنقلة": b_header_set,
        "حشوة_قائمة_مكتبة_أطفال_متنقلة_منتقي": derived(b_header_value, mobile_children_library_list_padding_dp),
        "قيمة_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير": b_playing_value,
        "عين_حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير": b_playing_set,
        "حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير_منتقي": derived(b_playing_value, small_sailboat_control_panel_icon_size_dp),
        "قيمة_رمز_مرشد_مناجم_فحم_قديمة": lambda a, line: as_handle(
            a[0], ("حقل_رمز_مرشد_مناجم_فحم_قديمة",), "قيمة_رمز_مرشد_مناجم_فحم_قديمة",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_مرشد_مناجم_فحم_قديمة",
                                        line) else None,
        "عين_رمز_مرشد_مناجم_فحم_قديمة": b_pigeon_set,
        "هل_رمز_مرشد_مناجم_فحم_قديمة_صحيح": lambda a, line: is_valid_old_coal_mine_guide(
            as_handle(a[0], ("حقل_رمز_مرشد_مناجم_فحم_قديمة",),
                      "هل_رمز_مرشد_مناجم_فحم_قديمة_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_مرشد_مناجم_فحم_قديمة_صحيح", line) else None,
        "قيمة_طول_سلم_حصاد_تمر": b_tall_date_harvest_ladder_value,
        "عين_طول_سلم_حصاد_تمر": b_tall_date_harvest_ladder_set,
        "وصف_طول_سلم_حصاد_تمر_حقل": lambda a, line:
            b_tall_date_harvest_ladder_value(a, line)["وصف"],
        "قيمة_حصص_تعليم_نحت_خشب_زيتون": b_olive_wood_carving_lessons_sessions_value,
        "احضر_حصة_نحت_زيتون": b_violin_act,
        "باقي_نحت_زيتون_بطاقة": b_violin_metric,
        "قيمة_عدة_غوص_حر_ضحل": b_tripbag_value,
        "جهز_غرض_غوص_حر_ضحل": add_amount(
            "لوحة_تجهيز_عدة_غوص_حر_ضحل", validate_shallow_freediving_kit,
            "جاهز", "عدد", "جهز_غرض_غوص_حر_ضحل"),
        "ناقص_عدة_غوص_حر_لوحة": b_tripbag_metric,
        "قيمة_قاعة_عرض_دمى_ظل_تقليدية": b_cogRailway_value,
        "بدل_جاهزية_قاعة_دمى_ظل": b_cogRailway_act,
        "إجمالي_قاعة_دمى_ظل_بطاقة": b_cogRailway_metric,
        "قيمة_رفوف_كتب_مصورة_نادرة": b_drawers_value,
        "رتب_رف_كتب_مصورة_نادرة": add_amount(
            "لوحة_تنظيم_رفوف_كتب_مصورة_نادرة", validate_rare_illustrated_books_shelves,
            "مرتبة", "رفوف", "رتب_رف_كتب_مصورة_نادرة"),
        "باقي_رفوف_كتب_مصورة_نادرة_لوحة": b_drawers_metric,
        "قيمة_ورش_تطعيم_حمضيات": b_pool_value,
        "احضر_ورشة_تطعيم_حمضيات": b_pool_act,
        "باقي_ورش_تطعيم_حمضيات_بطاقة": b_pool_metric,
        "قيمة_عبوات_بهارات_سوق": b_old_market_spice_jars_value,
        "وفر_عبوة_بهارات_سوق": add_amount(
            "لوحة_جرد_عبوات_بهارات_سوق_قديم", validate_old_market_spice_jars,
            "متوفر", "عدد", "وفر_عبوة_بهارات_سوق"),
        "ناقص_عبوات_بهارات_سوق_لوحة": b_oilpaint_metric,
        "قيمة_ورش_صناعة_شموع_عسل_طبيعي": b_coffee_value,
        "احضر_ورشة_شموع_عسل": b_coffee_act,
        "باقي_ورش_صناعة_شموع_عسل_طبيعي_بطاقة": b_coffee_metric,
        "قيمة_حفظ_أسماء_أنهار_أفريقيا_الكبرى": b_proverb_value,
        "تقدم_اسم_نهر_أفريقي": add_amount(
            "لوحة_متابعة_حفظ_أسماء_أنهار_أفريقيا_الكبرى", validate_africa_great_rivers_names_memorization,
            "حفظت", "أسماء", "تقدم_اسم_نهر_أفريقي"),
        "باقي_أسماء_أنهار_أفريقيا_لوحة": b_proverb_metric,
        "قيمة_عبارة_جزر": b_hallcard_value,
        "بدل_تأكيد_عبارة_جزر": b_hallcard_act,
        "باقي_عبارة_جزر_بطاقة": b_hallcard_metric,
        "قيمة_عينات_صخور_بركانية": b_coins_value,
        "رتب_عينة_صخر_بركاني": add_amount(
            "لوحة_ترتيب_عينات_صخور_بركانية_ملونة", validate_colorful_volcanic_rock_samples,
            "مرتبة", "عينات", "رتب_عينة_صخر_بركاني"),
        "باقي_عينات_صخور_بركانية_لوحة": b_coins_metric,
        "قيمة_ملعب_بيكل_بول": b_badminton_value,
        "بدل_جاهزية_ملعب_بيكل_بول": b_badminton_act,
        "إجمالي_ملعب_بيكل_بول_بطاقة": b_badminton_metric,
        "قيمة_عدة_مراقبة_نجوم_صحراوية": b_desert_stargazing_kit_value,
        "جهز_غرض_مراقبة_نجوم": add_amount(
            "لوحة_تجهيز_عدة_مراقبة_نجوم_صحراوية", validate_desert_stargazing_kit,
            "جاهز", "عدد", "جهز_غرض_مراقبة_نجوم"),
        "ناقص_عدة_مراقبة_نجوم_صحراوية_لوحة": b_cave_metric,
        "قيمة_استوديو_تصوير_منتجات_حرفية": b_craft_product_photography_studio_value,
        "بدل_تأكيد_استوديو_تصوير_منتجات_حرفية": b_studio_act,
        "إجمالي_تصوير_منتجات_حرفية_بطاقة": b_studio_metric,
        "قيمة_لوحة_أشرعة_قوارب": b_solar_pump_value,
        "بدل_تم_فحص_شراع_قارب": toggle_done(
            "لوحة_فحص_أشرعة_قوارب_خشبية_تقليدية", validate_traditional_wooden_boat_sails_check, True),
        "متأخرات_فحص_أشرعة_قوارب_لوحة": b_solar_pump_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_قش_قمح_لنسج_سلال_حصاد", harvest_wheat_straw_basket_weaving_total, 1),
        ("حصة_بند_قش_قمح_لنسج_سلال_حصاد", harvest_wheat_straw_basket_weaving_share, 2),
        ("وصف_بند_قش_قمح_لنسج_سلال_حصاد", harvest_wheat_straw_basket_weaving_label, 2),
        ("فرق_أقمار_زحل_الجليدية", saturn_icy_moons_names_diff, 2),
        ("نسبة_انحراف_قمر_زحل", saturn_icy_moons_names_percent, 2),
        ("اتجاه_انحراف_قمر_زحل", saturn_icy_moons_names_direction, 2),
        ("تغير_رطوبة_تربة_مشتل_زيتون", mountain_olive_nursery_soil_moisture_gain, 2),
        ("مستوى_رطوبة_تربة_مشتل_زيتون", mountain_olive_nursery_soil_moisture_level, 1),
        ("متوسط_رطوبة_تربة_مشتل_زيتون", mountain_olive_nursery_soil_moisture_average, 1),
        ("مجموع_تسلق_صخور_رملية_يوم", sandstone_rock_climbing_training_day_total, 2),
        ("حصة_تمرين_تسلق_صخور", climbing_drill_share, 2),
        ("حالة_تسلق_صخور_رملية_يوم", sandstone_rock_climbing_training_day_state, 2),
        ("عرض_متحف_خرائط_بحرية_قيمة", old_sea_maps_museum_facade_width_dp, 1),
        ("استدارة_بطاقة_مهرجان_بالونات_قيمة", colorful_balloon_festival_card_radius_dp, 1),
        ("حشوة_قائمة_مكتبة_أطفال_متنقلة_قيمة", mobile_children_library_list_padding_dp, 1),
        ("حجم_أيقونة_لوحة_تحكم_قارب_شراعي_صغير_قيمة", small_sailboat_control_panel_icon_size_dp, 1),
        ("نظف_رمز_مرشد_مناجم_فحم_قديمة", normalize_old_coal_mine_guide, 1),
        ("هل_رمز_مرشد_مناجم_فحم_قديمة_شكلي", is_valid_old_coal_mine_guide, 1),
        ("رقم_رمز_مرشد_مناجم_فحم_قديمة", old_coal_mine_guide_number, 1),
        ("وصف_طول_سلم_حصاد_تمر_عالي", tall_date_harvest_ladder_length_label, 1),
        ("باقي_عن_مرجع_سلم_حصاد_تمر", tall_date_harvest_ladder_length_left, 1),
        ("حصص_تعليم_نحت_خشب_زيتون_باقية", olive_wood_carving_lessons_left, 2),
        ("سعر_حصة_نحت_زيتون", olive_wood_carving_lessons_price, 2),
        ("أغراض_غوص_حر_ضحل_ناقصة", shallow_freediving_kit_missing, 1),
        ("نسبة_تجهيز_عدة_غوص_حر_ضحل", shallow_freediving_kit_percent_calc, 1),
        ("إجمالي_استئجار_قاعة_عرض_دمى_ظل_تقليدية", traditional_shadow_puppet_total, 3),
        ("نصيب_قاعة_دمى_ظل", traditional_shadow_puppet_share, 3),
        ("رفوف_كتب_مصورة_نادرة_باقية", rare_illustrated_books_left, 1),
        ("نسبة_ترتيب_رفوف_كتب_مصورة_نادرة", rare_illustrated_books_percent, 1),
        ("ورش_تطعيم_حمضيات_باقية", seasonal_citrus_tree_grafting_left, 2),
        ("سعر_ورشة_تطعيم_حمضيات", seasonal_citrus_tree_grafting_price, 2),
        ("عبوات_بهارات_سوق_ناقصة", old_market_spice_jars_missing, 1),
        ("نسبة_توفر_عبوات_بهارات_سوق", old_market_spice_jars_percent, 1),
        ("ورش_صناعة_شموع_عسل_طبيعي_باقية", natural_honey_candle_making_left, 2),
        ("سعر_ورشة_شموع_عسل", natural_honey_candle_making_price, 2),
        ("أسماء_أنهار_أفريقيا_باقية", africa_great_rivers_names_memorization_left, 1),
        ("نسبة_حفظ_أسماء_أنهار_أفريقيا_الكبرى", africa_great_rivers_names_memorization_percent, 1),
        ("إجمالي_عبارة_جزر_سياحي", coral_islands_ferry_trip_total, 2),
        ("باقي_حساب_عبارة_جزر", coral_islands_ferry_trip_balance, 3),
        ("عينات_صخور_بركانية_باقية", colorful_volcanic_rock_samples_left, 1),
        ("نسبة_ترتيب_عينات_صخور_بركانية_ملونة", colorful_volcanic_rock_samples_percent, 1),
        ("إجمالي_ملعب_بيكل_بول_جلسات", outdoor_pickleball_court_total, 4),
        ("نصيب_لاعب_بيكل_بول", outdoor_pickleball_court_share, 4),
        ("أغراض_مراقبة_نجوم_ناقصة", desert_stargazing_kit_missing, 1),
        ("نسبة_تجهيز_مراقبة_نجوم", desert_stargazing_kit_percent, 1),
        ("إجمالي_حجز_تصوير_منتجات_حرفية", craft_product_photography_studio_total, 3),
        ("نصيب_استوديو_تصوير_منتجات_حرفية", craft_product_photography_studio_share, 3),
        ("فحوص_أشرعة_قوارب_متأخرة", traditional_wooden_boat_sails_check_overdue, 1),
        ("أقرب_فحص_شراع_قارب", traditional_wooden_boat_sails_check_next, 1),
        ("مكونات_أندرويد_دي_أو",
         lambda: list(ANDROID_DO_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
