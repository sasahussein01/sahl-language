"""موجة DT — أندرويد وتصميم: ميزانية خيوط ألباكا لنسج بطانيات شتوية بحصة
وتراكمي وهدف حفظ أسماء براكين آيسلندا الخامدة محفوظة بفرق ونسبة انحراف ومؤشر
صفاء مياه بركة لوتس آسيوية بمستوى وتغير عن أول جلسة وساعات تمرين_تجديف
وتمرين_لياقة (Canvas)، منتقيات عرض واجهة معرض عملات معدنية نادرة واستدارة
بطاقة مهرجان طائرات ورقية ملونة وحشوة قائمة مقهى قطط هادئ وحجم أيقونة لوحة تحكم غواصة استكشافية صغيرة، حقلا
رمز مرشد أبراج مراقبة ساحلية شكلي وطول عصا قياس منسوب عالي، وبطاقات ولوحات
زجاجية (خط عربي بالحبر/عدة تسلق جبال ضحل/قاعة عرض أزياء تراثية/رفوف أسطوانات جاز قديمة/زراعة أعشاب عطرية منزلية/عبوات مخلل خضار موسمي/صناعة صابون زيت غار/حفظ أسماء عواصم دول البلقان/قطار جبلي بانورامي/
عينات أصداف شاطئ رملي/كرة يد رملية/عدة رصد فراشات جبلية ملونة/تسجيل بودكاست تاريخي/حبال جسور معلقة جبلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveDT.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
خط عربي بالحبر ولا ورش زراعة أعشاب عطرية منزلية ولا تأجير قاعة عرض أزياء تراثية أو قطار جبلي بانورامي ولا حجز
كرة يد رملية أو تسجيل بودكاست تاريخي ولا ورش صناعة صابون غار ولا فحص حبال جسور معلقة جبلية
حقيقي، ومؤشر الصفاء وساعات تمرين التجديف وتمرين اللياقة أرقام معطاة
مش قياس صفاء فعلي ولا تتبع تدريب. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز مرشد أبراج المراقبة الساحلية تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول عصا قياس منسوب النهر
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

__all__ = ["WAVE_DT_ARITY", "WAVE_DT_CONTAINER", "check_wave_dt",
           "make_wave_dt_builtins", "alpaca_yarn_winter_blanket_weaving_total",
           "alpaca_yarn_winter_blanket_weaving_share", "alpaca_yarn_winter_blanket_weaving_label", "iceland_dormant_volcanoes_names_diff",
           "iceland_dormant_volcanoes_names_percent", "iceland_dormant_volcanoes_names_direction", "asian_lotus_pond_water_clarity_gain",
           "asian_lotus_pond_water_clarity_level", "asian_lotus_pond_water_clarity_average",
           "dragon_boat_rowing_training_day_total", "rowing_drill_share", "dragon_boat_rowing_training_day_state",
           "rare_metal_coins_gallery_facade_width_dp", "colorful_kite_festival_card_radius_dp",
           "quiet_cat_cafe_list_padding_dp", "small_exploration_submarine_control_panel_icon_size_dp", "normalize_old_coastal_watchtower_guide",
           "is_valid_old_coastal_watchtower_guide", "old_coastal_watchtower_guide_number", "seasonal_river_level_pole_length_label",
           "seasonal_river_level_pole_length_left", "arabic_calligraphy_ink_lessons_left", "arabic_calligraphy_ink_lessons_price",
           "snowy_mountain_climbing_kit_missing", "snowy_mountain_climbing_kit_percent_calc", "heritage_fashion_show_total",
           "heritage_fashion_show_share", "old_jazz_vinyl_records_left", "old_jazz_vinyl_records_percent",
           "home_aromatic_herbs_planting_left", "home_aromatic_herbs_planting_price",
           "seasonal_pickled_vegetable_jars_missing", "seasonal_pickled_vegetable_jars_percent", "laurel_oil_soap_making_left",
           "laurel_oil_soap_making_price", "balkan_capitals_names_memorization_left", "balkan_capitals_names_memorization_percent",
           "panoramic_mountain_train_trip_total", "panoramic_mountain_train_trip_balance", "sandy_beach_seashell_samples_left",
           "sandy_beach_seashell_samples_percent", "sand_handball_court_total", "sand_handball_court_share",
           "colorful_mountain_butterfly_watching_kit_missing", "colorful_mountain_butterfly_watching_kit_percent", "historical_podcast_recording_studio_total", "historical_podcast_recording_studio_share", "mountain_suspension_bridge_ropes_check_overdue", "mountain_suspension_bridge_ropes_check_next",
           "validate_alpaca_yarn_winter_blanket_weaving", "validate_iceland_dormant_volcanoes_names",
           "validate_asian_lotus_pond_water_clarity", "validate_dragon_boat_rowing_training",
           "validate_snowy_mountain_climbing_kit", "validate_old_jazz_vinyl_shelves",
           "validate_seasonal_pickled_vegetable_jars", "validate_balkan_capitals_names_memorization",
           "validate_sandy_beach_seashell_samples", "validate_colorful_mountain_butterfly_watching_kit",
           "validate_mountain_suspension_bridge_ropes_check", "ANDROID_DT_COMPONENTS",
           "RARE_METAL_COINS_GALLERY_WIDTHS", "COLORFUL_KITE_FESTIVAL_CARD_RADII",
           "QUIET_CAT_CAFE_LIST_PADDINGS", "SMALL_EXPLORATION_SUBMARINE_PANEL_ICON_SIZES"]

RARE_METAL_COINS_GALLERY_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("طويلة", 400)]
COLORFUL_KITE_FESTIVAL_CARD_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
QUIET_CAT_CAFE_LIST_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("طويلة", 24)]
SMALL_EXPLORATION_SUBMARINE_PANEL_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def alpaca_yarn_winter_blanket_weaving_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def alpaca_yarn_winter_blanket_weaving_share(count, total):
    """حصة بند أدوات خيوط_الألباكا_لنسج_بطانيات_شتوية بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def alpaca_yarn_winter_blanket_weaving_label(count, total):
    share = alpaca_yarn_winter_blanket_weaving_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def iceland_dormant_volcanoes_names_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def iceland_dormant_volcanoes_names_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def iceland_dormant_volcanoes_names_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def asian_lotus_pond_water_clarity_gain(first, current):
    """تحسن مؤشر الصفاء عن أول فجر بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def asian_lotus_pond_water_clarity_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def asian_lotus_pond_water_clarity_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def dragon_boat_rowing_training_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def rowing_drill_share(playing, notation):
    total = dragon_boat_rowing_training_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def dragon_boat_rowing_training_day_state(playing, notation):
    total = dragon_boat_rowing_training_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def rare_metal_coins_gallery_facade_width_dp(name):
    return _table(RARE_METAL_COINS_GALLERY_WIDTHS, name)


def colorful_kite_festival_card_radius_dp(name):
    return _table(COLORFUL_KITE_FESTIVAL_CARD_RADII, name)


def quiet_cat_cafe_list_padding_dp(name):
    return _table(QUIET_CAT_CAFE_LIST_PADDINGS, name)


def small_exploration_submarine_control_panel_icon_size_dp(name):
    return _table(SMALL_EXPLORATION_SUBMARINE_PANEL_ICON_SIZES, name)


def normalize_old_coastal_watchtower_guide(value):
    """رمز مرشد أبراج مراقبة ساحلية شكلي ABC123؛ مش عضوية ولا تحقق من جهة."""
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


def is_valid_old_coastal_watchtower_guide(value):
    return normalize_old_coastal_watchtower_guide(value) != ""


def old_coastal_watchtower_guide_number(value):
    code = normalize_old_coastal_watchtower_guide(value)
    return int(code[3:]) if code else -1


def seasonal_river_level_pole_length_label(centimeters):
    """وصف طول عصا قياس منسوب مدخل يدوياً بالسنتيمتر؛ قياس يدوي بس."""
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


def seasonal_river_level_pole_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def arabic_calligraphy_ink_lessons_left(total, attended):
    return _session_left(total, attended)


def arabic_calligraphy_ink_lessons_price(total_price, total):
    return _session_price(total_price, total)


def heritage_fashion_show_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def heritage_fashion_show_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(heritage_fashion_show_total(amount, price_per_hour, kits)
                   / _num(kits))


def home_aromatic_herbs_planting_left(total, attended):
    return _session_left(total, attended)


def home_aromatic_herbs_planting_price(total_price, total):
    return _session_price(total_price, total)


def laurel_oil_soap_making_left(total, used):
    return _session_left(total, used)


def laurel_oil_soap_making_price(total_price, total):
    return _session_price(total_price, total)


def panoramic_mountain_train_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def panoramic_mountain_train_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, panoramic_mountain_train_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def sand_handball_court_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def sand_handball_court_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(sand_handball_court_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def historical_podcast_recording_studio_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def historical_podcast_recording_studio_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(historical_podcast_recording_studio_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def snowy_mountain_climbing_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def snowy_mountain_climbing_kit_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def old_jazz_vinyl_records_left(items):
    return _left_percent(items, "رفوف", "مرتبة", "drawers", "sorted")[0]


def old_jazz_vinyl_records_percent(items):
    return _left_percent(items, "رفوف", "مرتبة", "drawers", "sorted")[1]


def seasonal_pickled_vegetable_jars_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def seasonal_pickled_vegetable_jars_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def balkan_capitals_names_memorization_left(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[0]


def balkan_capitals_names_memorization_percent(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[1]


def sandy_beach_seashell_samples_left(items):
    return _left_percent(items, "عينات", "مرتبة", "samples", "sorted")[0]


def sandy_beach_seashell_samples_percent(items):
    return _left_percent(items, "عينات", "مرتبة", "samples", "sorted")[1]


def colorful_mountain_butterfly_watching_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def colorful_mountain_butterfly_watching_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def mountain_suspension_bridge_ropes_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def mountain_suspension_bridge_ropes_check_next(items):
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


def validate_alpaca_yarn_winter_blanket_weaving(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية", line,
                  [("مبلغ", "amount", 0)])
    total = alpaca_yarn_winter_blanket_weaving_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات خيوط_الألباكا_لنسج_بطانيات_شتوية بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": alpaca_yarn_winter_blanket_weaving_share(count, total),
                    "تراكمي": alpaca_yarn_winter_blanket_weaving_share(cumulative, total),
                    "وصف": alpaca_yarn_winter_blanket_weaving_label(count, total)})
    return out


def validate_iceland_dormant_volcanoes_names(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_حفظ_أسماء_براكين_آيسلندا_الخامدة", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات براكين_آيسلندا وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات براكين_آيسلندا لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": iceland_dormant_volcanoes_names_diff(goal, done),
                    "نسبة_انحراف": iceland_dormant_volcanoes_names_percent(
                        goal, done),
                    "اتجاه": iceland_dormant_volcanoes_names_direction(
                        goal, done)})
    return out


def validate_asian_lotus_pond_water_clarity(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_صفاء_مياه_بركة_لوتس_آسيوية", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الصفاء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": asian_lotus_pond_water_clarity_gain(first, index),
                    "مستوى": asian_lotus_pond_water_clarity_level(index)})
    return out


def validate_dragon_boat_rowing_training(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_تمرين_تجديف_قوارب_تنين_رياضي", line,
                  [("تمرين_تجديف", "rowing_drill", 0),
                   ("تمرين_لياقة", "fitness_drill", 0)])
    out = []
    for r in words:
        playing, notation = _num(r["تمرين_تجديف"]), _num(r["تمرين_لياقة"])
        if playing < 0 or notation < 0:
            raise SahlError(
                "ساعات تمرين التجديف وتمرين اللياقة ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "تمرين_تجديف": _norm(playing),
                    "تمرين_لياقة": _norm(notation),
                    "مجموع": dragon_boat_rowing_training_day_total(playing, notation),
                    "حصة_تمرين_تجديف_قوارب": rowing_drill_share(
                        playing, notation),
                    "حالة": dragon_boat_rowing_training_day_state(playing, notation)})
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


def validate_snowy_mountain_climbing_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تسلق_جبال_ثلجية", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض تسلق الجبال الثلجية لازم موجب والجاهز بين صفر والعدد")


def validate_old_jazz_vinyl_shelves(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_رفوف_أسطوانات_جاز_قديمة", "رفوف", "مرتبة",
        "drawers", "sorted", 6,
        "رفوف الكتب المصورة النادرة لازم موجبة والمرتبة بين صفر وعددها")


def validate_seasonal_pickled_vegetable_jars(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_عبوات_مخلل_خضار_موسمي", "عدد", "متوفر",
        "count", "available", 10,
        "عدد عبوات مخلل الخضار لازم موجب والمتوفر بين صفر والعدد")


def validate_balkan_capitals_names_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أسماء_عواصم_دول_البلقان", "أسماء", "حفظت",
        "words", "mastered", 24,
        "أسماء أسماء_العواصم لازم موجبة والمحفوظة بين صفر وعددها")


def validate_sandy_beach_seashell_samples(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_عينات_أصداف_شاطئ_رملي", "عينات", "مرتبة",
        "samples", "sorted", 20,
        "عينات أصداف شاطئ رملي لازم موجبة والمرتبة بين صفر وعددها")


def validate_colorful_mountain_butterfly_watching_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_رصد_فراشات_جبلية", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض مراقبة النجوم الصحراوية لازم موجب والجاهز بين صفر والعدد")


def validate_mountain_suspension_bridge_ropes_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_حبال_جسور_معلقة_جبلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص حبال_الجسور الشمسية لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية", "alpaca_yarn_winter_blanket_weaving_value", "harvestWheatStrawBasketWeavingValue", 1, 1),
    ("حدث_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية", "update_alpaca_yarn_winter_blanket_weaving", "updateAlpacaYarnWinterBlanketWeaving", 2, 2),
    ("أكبر_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية", "alpaca_yarn_winter_blanket_weaving_biggest", "harvestWheatStrawBasketWeavingBiggest", 1, 1),
    ("قيمة_هدف_براكين_آيسلندا_الخامدة", "iceland_dormant_volcanoes_names_goal_value", "saturnIcyMoonsNamesGoalValue", 1, 1),
    ("حدث_هدف_براكين_آيسلندا_الخامدة", "update_iceland_dormant_volcanoes_names_goal", "updateIcelandDormantVolcanoesNamesGoal", 2, 2),
    ("أكبر_فرق_بركان_آيسلندا", "iceland_dormant_volcanoes_names_best", "saturnIcyMoonsNamesBest", 1, 1),
    ("قيمة_صفاء_مياه_بركة_لوتس", "asian_lotus_pond_water_clarity_value", "mountainOliveNurserySoilMoistureValue", 1, 1),
    ("حدث_صفاء_مياه_بركة_لوتس", "update_asian_lotus_pond_water_clarity", "updateAsianLotusPondWaterClarity", 2, 2),
    ("أعلى_صفاء_مياه_بركة_لوتس", "asian_lotus_pond_water_clarity_top", "mountainOliveNurserySoilMoistureTop", 1, 1),
    ("قيمة_تجديف_قوارب_تنين_يوم", "dragon_boat_rowing_training_value", "sandstoneRockClimbingTrainingValue", 1, 1),
    ("حدث_تجديف_قوارب_تنين", "update_dragon_boat_rowing_training", "updateDragonBoatRowingTraining", 2, 2),
    ("أعلى_تجديف_قوارب_تنين_يوم", "dragon_boat_rowing_training_peak_day", "sandstoneRockClimbingTrainingPeakDay", 1, 1),
    ("قيمة_عرض_معرض_عملات_معدنية", "rare_metal_coins_gallery_facade_width_value", "oldSeaMapsMuseumFacadeWidthValue", 1, 1),
    ("عين_عرض_معرض_عملات_معدنية", "set_rare_metal_coins_gallery_facade_width", "setRareMetalCoinsGalleryFacadeWidth", 2, 2),
    ("عرض_معرض_عملات_معدنية_منتقي", "rare_metal_coins_gallery_facade_width_of", "oldSeaMapsMuseumFacadeWidthOf", 1, 1),
    ("قيمة_استدارة_بطاقة_مهرجان_طائرات", "colorful_kite_festival_card_radius_value", "colorfulBalloonFestivalCardRadiusValue", 1, 1),
    ("عين_استدارة_بطاقة_مهرجان_طائرات", "set_colorful_kite_festival_card_radius", "setColorfulKiteFestivalCardRadius", 2, 2),
    ("استدارة_بطاقة_مهرجان_طائرات_منتقي", "colorful_kite_festival_card_radius_of", "colorfulBalloonFestivalCardRadiusOf", 1, 1),
    ("قيمة_حشوة_قائمة_مقهى_قطط_هادئ", "quiet_cat_cafe_list_padding_value", "mobileChildrenLibraryListPaddingValue", 1, 1),
    ("عين_حشوة_قائمة_مقهى_قطط_هادئ", "set_quiet_cat_cafe_list_padding", "setQuietCatCafeListPadding", 2, 2),
    ("حشوة_قائمة_مقهى_قطط_هادئ_منتقي", "quiet_cat_cafe_list_padding_of", "mobileChildrenLibraryListPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة", "small_exploration_submarine_control_panel_icon_size_value", "smallSailboatControlPanelIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة", "set_small_exploration_submarine_control_panel_icon_size", "setSmallExplorationSubmarineControlPanelIconSize", 2, 2),
    ("حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة_منتقي", "small_exploration_submarine_control_panel_icon_size_of", "smallSailboatControlPanelIconSizeOf", 1, 1),
    ("قيمة_رمز_مرشد_أبراج_مراقبة_ساحلية", "old_coastal_watchtower_guide_code_value", "oldCoalMineGuideCodeValue", 1, 1),
    ("عين_رمز_مرشد_أبراج_مراقبة_ساحلية", "set_old_coastal_watchtower_guide_code", "setOldCoastalWatchtowerGuideCode", 2, 2),
    ("هل_رمز_مرشد_أبراج_مراقبة_ساحلية_صحيح", "old_coastal_watchtower_guide_code_valid", "oldCoalMineGuideCodeValid", 1, 1),
    ("قيمة_طول_عصا_قياس_منسوب", "seasonal_river_level_pole_length_value", "tallDateHarvestLadderLengthValue", 1, 1),
    ("عين_طول_عصا_قياس_منسوب", "set_seasonal_river_level_pole_length", "setSeasonalRiverLevelPoleLength", 2, 2),
    ("وصف_طول_عصا_قياس_منسوب_حقل", "seasonal_river_level_pole_length_label_of", "tallDateHarvestLadderLengthLabelOf", 1, 1),
    ("قيمة_حصص_تعليم_خط_عربي_بالحبر", "arabic_calligraphy_ink_lessons_sessions_value", "oliveWoodCarvingLessonsValue", 1, 1),
    ("احضر_حصة_خط_عربي", "attend_olive_wood_carving_lesson", "attendArabicCalligraphyInkLessons", 1, 1),
    ("باقي_خط_عربي_بطاقة", "arabic_calligraphy_ink_lessons_sessions_left_of", "oliveWoodCarvingLessonsLeftOf", 1, 1),
    ("قيمة_عدة_تسلق_جبال_ثلجية", "snowy_mountain_climbing_kit_value", "shallowFreedivingKitValue", 1, 1),
    ("جهز_غرض_تسلق_جبال_ثلجية", "prepare_snowy_mountain_climbing_item", "prepareSnowyMountainClimbingItem", 2, 3),
    ("ناقص_عدة_تسلق_جبال_لوحة", "snowy_mountain_climbing_kit_missing_of", "shallowFreedivingKitMissingOf", 1, 1),
    ("قيمة_قاعة_عرض_أزياء_تراثية", "heritage_fashion_show_hall_value", "traditionalShadowPuppetHallValue", 1, 1),
    ("بدل_جاهزية_قاعة_أزياء_تراثية", "toggle_heritage_fashion_show_hall_ready", "toggleHeritageFashionShowHallReady", 1, 1),
    ("إجمالي_قاعة_أزياء_تراثية_بطاقة", "heritage_fashion_show_hall_total_of", "traditionalShadowPuppetHallTotalOf", 1, 1),
    ("قيمة_رفوف_أسطوانات_جاز_قديمة", "old_jazz_vinyl_shelves_value", "rareIllustratedBooksShelvesValue", 1, 1),
    ("رتب_رف_أسطوانات_جاز_قديمة", "sort_old_jazz_vinyl_shelves", "sortOldJazzVinylShelves", 2, 3),
    ("باقي_رفوف_أسطوانات_جاز_قديمة_لوحة", "old_jazz_vinyl_shelves_left_of", "rareIllustratedBooksShelvesLeftOf", 1, 1),
    ("قيمة_ورش_زراعة_أعشاب", "home_aromatic_herbs_planting_workshops_value", "seasonalCitrusTreeGraftingValue", 1, 1),
    ("احضر_ورشة_زراعة_أعشاب", "attend_home_aromatic_herbs_planting_lesson", "attendHomeAromaticHerbsPlantingLesson", 1, 1),
    ("باقي_ورش_زراعة_أعشاب_بطاقة", "home_aromatic_herbs_planting_left_of", "seasonalCitrusTreeGraftingLeftOf", 1, 1),
    ("قيمة_عبوات_مخلل_خضار", "seasonal_pickled_vegetable_jars_value", "oldMarketSpiceJarsValue", 1, 1),
    ("وفر_عبوة_مخلل_خضار", "stock_seasonal_pickled_vegetable_jars", "stockSeasonalPickledVegetableJars", 2, 3),
    ("ناقص_عبوات_مخلل_خضار_لوحة", "seasonal_pickled_vegetable_jars_missing_of", "oldMarketSpiceJarsMissingOf", 1, 1),
    ("قيمة_ورش_صناعة_صابون_زيت_غار", "laurel_oil_soap_making_lesson_value", "naturalHoneyCandleMakingValue", 1, 1),
    ("احضر_ورشة_صابون_غار", "attend_laurel_oil_soap_making_workshop", "attendLaurelOilSoapMakingWorkshop", 1, 1),
    ("باقي_ورش_صناعة_صابون_زيت_غار_بطاقة", "laurel_oil_soap_making_left_of", "naturalHoneyCandleMakingLeftOf", 1, 1),
    ("قيمة_حفظ_أسماء_عواصم_دول_البلقان", "balkan_capitals_names_memorization_value", "africaGreatRiversNamesMemorizationValue", 1, 1),
    ("تقدم_اسم_عاصمة_بلقانية", "advance_balkan_capitals_names_memorization_word", "advanceBalkanCapitalsNamesMemorizationWord", 2, 3),
    ("باقي_أسماء_عواصم_البلقان_لوحة", "balkan_capitals_names_memorization_left_of", "africaGreatRiversNamesMemorizationLeftOf", 1, 1),
    ("قيمة_قطار_جبلي", "panoramic_mountain_train_trip_value", "coralIslandsFerryTripValue", 1, 1),
    ("بدل_تأكيد_قطار_جبلي", "toggle_panoramic_mountain_train_trip_confirm", "togglePanoramicMountainTrainTripConfirm", 1, 1),
    ("باقي_قطار_جبلي_بطاقة", "panoramic_mountain_train_trip_balance_of", "coralIslandsFerryTripBalanceOf", 1, 1),
    ("قيمة_عينات_أصداف_شاطئ", "sandy_beach_seashell_samples_value", "colorfulVolcanicRockSamplesValue", 1, 1),
    ("رتب_عينة_صدفة_شاطئ", "sort_sandy_beach_seashell_samples", "sortSandyBeachSeashellSamples", 2, 3),
    ("باقي_عينات_أصداف_شاطئ_لوحة", "sandy_beach_seashell_samples_left_of", "colorfulVolcanicRockSamplesLeftOf", 1, 1),
    ("قيمة_ملعب_كرة_يد", "sand_handball_court_value", "outdoorPickleballCourtValue", 1, 1),
    ("بدل_جاهزية_ملعب_كرة_يد", "toggle_sand_handball_court_ready", "toggleSandHandballCourtReady", 1, 1),
    ("إجمالي_ملعب_كرة_يد_بطاقة", "sand_handball_court_total_of", "outdoorPickleballCourtTotalOf", 1, 1),
    ("قيمة_عدة_رصد_فراشات_جبلية", "colorful_mountain_butterfly_watching_kit_value", "desertStargazingKitValue", 1, 1),
    ("جهز_غرض_رصد_فراشات", "prepare_colorful_mountain_butterfly_watching_item", "prepareColorfulMountainButterflyWatchingItem", 2, 3),
    ("ناقص_عدة_رصد_فراشات_جبلية_لوحة", "colorful_mountain_butterfly_watching_kit_missing_of", "desertStargazingKitMissingOf", 1, 1),
    ("قيمة_استوديو_تسجيل_بودكاست_تاريخي", "historical_podcast_recording_studio_value", "craftProductPhotographyStudioValue", 1, 1),
    ("بدل_تأكيد_استوديو_تسجيل_بودكاست_تاريخي", "toggle_historical_podcast_recording_studio_confirm", "toggleHistoricalPodcastRecordingStudioConfirm", 1, 1),
    ("إجمالي_تسجيل_بودكاست_تاريخي_بطاقة", "historical_podcast_recording_studio_total_of", "craftProductPhotographyStudioTotalOf", 1, 1),
    ("قيمة_لوحة_حبال_جسور", "mountain_suspension_bridge_ropes_check_value", "traditionalWoodenBoatSailsCheckValue", 1, 1),
    ("بدل_تم_فحص_حبل_جسر", "toggle_mountain_suspension_bridge_ropes_check_done", "toggleMountainSuspensionBridgeRopesCheckDone", 2, 2),
    ("متأخرات_فحص_حبال_جسور_لوحة", "mountain_suspension_bridge_ropes_check_overdue_of", "traditionalWoodenBoatSailsCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية", "alpaca_yarn_winter_blanket_weaving_total", "harvestWheatStrawBasketWeavingTotal", 1, 1),
    ("حصة_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية", "alpaca_yarn_winter_blanket_weaving_share", "harvestWheatStrawBasketWeavingShare", 2, 2),
    ("وصف_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية", "alpaca_yarn_winter_blanket_weaving_label", "harvestWheatStrawBasketWeavingLabel", 2, 2),
    ("فرق_براكين_آيسلندا_الخامدة", "iceland_dormant_volcanoes_names_diff", "saturnIcyMoonsNamesDiff", 2, 2),
    ("نسبة_انحراف_بركان_آيسلندا", "iceland_dormant_volcanoes_names_percent", "saturnIcyMoonsNamesPercent", 2, 2),
    ("اتجاه_انحراف_بركان_آيسلندا", "iceland_dormant_volcanoes_names_direction", "saturnIcyMoonsNamesDirection", 2, 2),
    ("تغير_صفاء_مياه_بركة_لوتس", "asian_lotus_pond_water_clarity_gain", "mountainOliveNurserySoilMoistureGain", 2, 2),
    ("مستوى_صفاء_مياه_بركة_لوتس", "asian_lotus_pond_water_clarity_level", "mountainOliveNurserySoilMoistureLevel", 1, 1),
    ("متوسط_صفاء_مياه_بركة_لوتس", "asian_lotus_pond_water_clarity_average", "mountainOliveNurserySoilMoistureAverage", 1, 1),
    ("مجموع_تجديف_قوارب_تنين_يوم", "dragon_boat_rowing_training_day_total", "sandstoneRockClimbingTrainingDayTotal", 2, 2),
    ("حصة_تمرين_تجديف_قوارب", "rowing_drill_share", "climbingDrillShare", 2, 2),
    ("حالة_تجديف_قوارب_تنين_يوم", "dragon_boat_rowing_training_day_state", "sandstoneRockClimbingTrainingDayState", 2, 2),
    ("عرض_معرض_عملات_معدنية_قيمة", "rare_metal_coins_gallery_facade_width_dp", "oldSeaMapsMuseumFacadeWidthDp", 1, 1),
    ("استدارة_بطاقة_مهرجان_طائرات_قيمة", "colorful_kite_festival_card_radius_dp", "colorfulBalloonFestivalCardRadiusDp", 1, 1),
    ("حشوة_قائمة_مقهى_قطط_هادئ_قيمة", "quiet_cat_cafe_list_padding_dp", "mobileChildrenLibraryListPaddingDp", 1, 1),
    ("حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة_قيمة", "small_exploration_submarine_control_panel_icon_size_dp", "smallSailboatControlPanelIconSizeDp", 1, 1),
    ("نظف_رمز_مرشد_أبراج_مراقبة_ساحلية", "normalize_old_coastal_watchtower_guide_code", "normalizeOldCoastalWatchtowerGuideCode", 1, 1),
    ("هل_رمز_مرشد_أبراج_مراقبة_ساحلية_شكلي", "is_valid_old_coastal_watchtower_guide_code", "isValidOldCoastalWatchtowerGuideCode", 1, 1),
    ("رقم_رمز_مرشد_أبراج_مراقبة_ساحلية", "old_coastal_watchtower_guide_code_number", "oldCoalMineGuideCodeNumber", 1, 1),
    ("وصف_طول_عصا_قياس_منسوب_نهر", "seasonal_river_level_pole_length_label", "tallDateHarvestLadderLengthLabel", 1, 1),
    ("باقي_عن_مرجع_عصا_قياس_منسوب", "seasonal_river_level_pole_length_left", "tallDateHarvestLadderLengthLeft", 1, 1),
    ("حصص_تعليم_خط_عربي_بالحبر_باقية", "arabic_calligraphy_ink_lessons_sessions_remaining", "oliveWoodCarvingLessonsSessionsLeft", 2, 2),
    ("سعر_حصة_خط_عربي", "arabic_calligraphy_ink_lessons_class_price", "oliveWoodCarvingLessonsSessionPrice", 2, 2),
    ("أغراض_تسلق_جبال_ثلجية_ناقصة", "snowy_mountain_climbing_items_missing", "snowy_mountain_climbingItemsMissing", 1, 1),
    ("نسبة_تجهيز_عدة_تسلق_جبال_ثلجية", "snowy_mountain_climbing_kit_percent", "shallowFreedivingKitPercent", 1, 1),
    ("إجمالي_استئجار_قاعة_عرض_أزياء_تراثية", "heritage_fashion_show_hall_total", "traditionalShadowPuppetHallTotal", 3, 3),
    ("نصيب_قاعة_أزياء_تراثية", "heritage_fashion_show_hall_share", "traditionalShadowPuppetHallShare", 3, 3),
    ("رفوف_أسطوانات_جاز_قديمة_باقية", "old_jazz_vinyl_shelves_left", "rareIllustratedBooksShelvesLeft", 1, 1),
    ("نسبة_ترتيب_رفوف_أسطوانات_جاز_قديمة", "old_jazz_vinyl_shelves_percent", "rareIllustratedBooksShelvesPercent", 1, 1),
    ("ورش_زراعة_أعشاب_باقية", "home_aromatic_herbs_planting_left", "seasonalCitrusTreeGraftingLeft", 2, 2),
    ("سعر_ورشة_زراعة_أعشاب", "home_aromatic_herbs_planting_price", "seasonalCitrusTreeGraftingPrice", 2, 2),
    ("عبوات_مخلل_خضار_ناقصة", "seasonal_pickled_vegetable_jars_missing", "oldMarketSpiceJarsMissing", 1, 1),
    ("نسبة_توفر_عبوات_مخلل_خضار", "seasonal_pickled_vegetable_jars_stock_percent", "oldMarketSpiceJarsStockPercent", 1, 1),
    ("ورش_صناعة_صابون_زيت_غار_باقية", "laurel_oil_soap_making_workshops_left", "naturalHoneyCandleMakingWorkshopsLeft", 2, 2),
    ("سعر_ورشة_صابون_غار", "laurel_oil_soap_making_workshop_price", "naturalHoneyCandleMakingWorkshopPrice", 2, 2),
    ("أسماء_عواصم_البلقان_باقية", "balkan_capitals_names_memorization_words_left", "africaGreatRiversNamesMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أسماء_عواصم_دول_البلقان", "balkan_capitals_names_memorization_percent", "africaGreatRiversNamesMemorizationPercent", 1, 1),
    ("إجمالي_قطار_جبلي_سياحي", "panoramic_mountain_train_trip_total", "coralIslandsFerryTripTotal", 2, 2),
    ("باقي_حساب_قطار_جبلي", "panoramic_mountain_train_trip_balance", "coralIslandsFerryTripBalance", 3, 3),
    ("عينات_أصداف_شاطئ_باقية", "sandy_beach_seashell_samples_left", "colorfulVolcanicRockSamplesLeft", 1, 1),
    ("نسبة_ترتيب_عينات_أصداف_شاطئ_رملي", "sandy_beach_seashell_samples_percent", "colorfulVolcanicRockSamplesPercent", 1, 1),
    ("إجمالي_ملعب_كرة_يد_جلسات", "sand_handball_court_total", "outdoorPickleballCourtTotal", 4, 4),
    ("نصيب_لاعب_كرة_يد", "sand_handball_court_player_share", "outdoorPickleballParticipantShare", 4, 4),
    ("أغراض_رصد_فراشات_ناقصة", "colorful_mountain_butterfly_watching_items_missing", "desertStargazingItemsMissing", 1, 1),
    ("نسبة_تجهيز_رصد_فراشات", "colorful_mountain_butterfly_watching_kit_percent", "desertStargazingKitPercent", 1, 1),
    ("إجمالي_حجز_تسجيل_بودكاست_تاريخي", "historical_podcast_recording_studio_total", "craftProductPhotographyStudioTotal", 3, 3),
    ("نصيب_استوديو_تسجيل_بودكاست_تاريخي", "historical_podcast_recording_studio_share", "craftProductPhotographyStudioShare", 3, 3),
    ("فحوص_حبال_جسور_متأخرة", "mountain_suspension_bridge_ropes_checks_overdue", "traditionalWoodenBoatSailsChecksOverdue", 1, 1),
    ("أقرب_فحص_حبل_جسر", "mountain_suspension_bridge_ropes_check_next", "traditionalWoodenBoatSailsCheckNext", 1, 1),
    ("مكونات_أندرويد_دي_تي", "android_dt_components", "androidDtComponents", 0, 0),
]
WAVE_DT_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_DT_ARITY[_ar] = (_lo, _hi, f"SahlWaveDT.{_java}")
    WAVE_DT_ARITY[_en] = (_lo, _hi, f"SahlWaveDT.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية", "alpaca_yarn_winter_blanket_weaving_cost_chart", "harvestWheatStrawBasketWeavingCostChart"),
    ("رسم_هدف_حفظ_أسماء_براكين_آيسلندا_الخامدة", "iceland_dormant_volcanoes_names_goal_chart", "saturnIcyMoonsNamesGoalChart"),
    ("رسم_مؤشر_صفاء_مياه_بركة_لوتس_آسيوية", "asian_lotus_pond_water_clarity_chart", "mountainOliveNurserySoilMoistureChart"),
    ("رسم_ساعات_تمرين_تجديف_قوارب_تنين_رياضي", "dragon_boat_rowing_training_chart", "sandstoneRockClimbingTrainingChart"),
    ("منتقي_عرض_واجهة_معرض_عملات_معدنية_نادرة", "rare_metal_coins_gallery_facade_width_picker", "oldSeaMapsMuseumFacadeWidthPicker"),
    ("منتقي_استدارة_بطاقة_مهرجان_طائرات_ورقية", "colorful_kite_festival_card_radius_picker", "colorfulBalloonFestivalCardRadiusPicker"),
    ("منتقي_حشوة_قائمة_مقهى_قطط_هادئ", "quiet_cat_cafe_list_padding_picker", "mobileChildrenLibraryListPaddingPicker"),
    ("منتقي_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة", "small_exploration_submarine_control_panel_icon_size_picker", "smallSailboatControlPanelIconSizePicker"),
    ("حقل_رمز_مرشد_أبراج_مراقبة_ساحلية", "old_coastal_watchtower_guide_code_input", "oldCoalMineGuideCodeInput"),
    ("حقل_طول_عصا_قياس_منسوب_نهر", "seasonal_river_level_pole_length_input", "tallDateHarvestLadderLengthInput"),
    ("بطاقة_حصص_تعليم_خط_عربي_بالحبر", "arabic_calligraphy_ink_lessons_sessions_card", "oliveWoodCarvingLessonsCard"),
    ("لوحة_تجهيز_عدة_تسلق_جبال_ثلجية", "snowy_mountain_climbing_kit_board", "shallowFreedivingKitBoard"),
    ("بطاقة_استئجار_قاعة_عرض_أزياء_تراثية", "heritage_fashion_show_hall_card", "traditionalShadowPuppetHallCard"),
    ("لوحة_تنظيم_رفوف_أسطوانات_جاز_قديمة", "old_jazz_vinyl_shelves_board", "rareIllustratedBooksShelvesBoard"),
    ("بطاقة_ورش_زراعة_أعشاب_عطرية_منزلية", "home_aromatic_herbs_planting_workshops_card", "seasonalCitrusTreeGraftingCard"),
    ("لوحة_جرد_عبوات_مخلل_خضار_موسمي", "seasonal_pickled_vegetable_jars_board", "oldMarketSpiceJarsBoard"),
    ("بطاقة_ورش_صناعة_صابون_زيت_غار", "laurel_oil_soap_making_workshop_card", "naturalHoneyCandleMakingWorkshopCard"),
    ("لوحة_متابعة_حفظ_أسماء_عواصم_دول_البلقان", "balkan_capitals_names_memorization_board", "africaGreatRiversNamesMemorizationBoard"),
    ("بطاقة_رحلة_قطار_جبلي_بانورامي", "panoramic_mountain_train_trip_card", "coralIslandsFerryTripCard"),
    ("لوحة_ترتيب_عينات_أصداف_شاطئ_رملي", "sandy_beach_seashell_samples_board", "colorfulVolcanicRockSamplesBoard"),
    ("بطاقة_حجز_ملعب_كرة_يد_رملية", "sand_handball_court_card", "outdoorPickleballCourtCard"),
    ("لوحة_تجهيز_عدة_رصد_فراشات_جبلية", "colorful_mountain_butterfly_watching_kit_board", "desertStargazingKitBoard"),
    ("بطاقة_حجز_استوديو_تسجيل_بودكاست_تاريخي", "historical_podcast_recording_studio_hall_card", "craftProductPhotographyStudioCard"),
    ("لوحة_فحص_حبال_جسور_معلقة_جبلية", "mountain_suspension_bridge_ropes_check_board", "traditionalWoodenBoatSailsCheckBoard"),
]
WAVE_DT_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_DT_CONTAINER[_ar] = f"SahlWaveDT.{_java}"
    WAVE_DT_CONTAINER[_en] = f"SahlWaveDT.{_java}"
ANDROID_DT_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_dt(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات DT."""
    list_checks = {
        "رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية": validate_alpaca_yarn_winter_blanket_weaving,
        "alpaca_yarn_winter_blanket_weaving_cost_chart": validate_alpaca_yarn_winter_blanket_weaving,
        "رسم_هدف_حفظ_أسماء_براكين_آيسلندا_الخامدة": validate_iceland_dormant_volcanoes_names,
        "iceland_dormant_volcanoes_names_goal_chart": validate_iceland_dormant_volcanoes_names,
        "رسم_مؤشر_صفاء_مياه_بركة_لوتس_آسيوية": validate_asian_lotus_pond_water_clarity,
        "asian_lotus_pond_water_clarity_chart": validate_asian_lotus_pond_water_clarity,
        "رسم_ساعات_تمرين_تجديف_قوارب_تنين_رياضي": validate_dragon_boat_rowing_training,
        "dragon_boat_rowing_training_chart": validate_dragon_boat_rowing_training,
        "لوحة_تجهيز_عدة_تسلق_جبال_ثلجية": validate_snowy_mountain_climbing_kit,
        "snowy_mountain_climbing_kit_board": validate_snowy_mountain_climbing_kit,
        "لوحة_تنظيم_رفوف_أسطوانات_جاز_قديمة": validate_old_jazz_vinyl_shelves,
        "old_jazz_vinyl_shelves_board": validate_old_jazz_vinyl_shelves,
        "لوحة_جرد_عبوات_مخلل_خضار_موسمي": validate_seasonal_pickled_vegetable_jars,
        "seasonal_pickled_vegetable_jars_board": validate_seasonal_pickled_vegetable_jars,
        "لوحة_متابعة_حفظ_أسماء_عواصم_دول_البلقان": validate_balkan_capitals_names_memorization,
        "balkan_capitals_names_memorization_board": validate_balkan_capitals_names_memorization,
        "لوحة_ترتيب_عينات_أصداف_شاطئ_رملي": validate_sandy_beach_seashell_samples,
        "sandy_beach_seashell_samples_board": validate_sandy_beach_seashell_samples,
        "لوحة_تجهيز_عدة_رصد_فراشات_جبلية": validate_colorful_mountain_butterfly_watching_kit,
        "colorful_mountain_butterfly_watching_kit_board": validate_colorful_mountain_butterfly_watching_kit,
        "لوحة_فحص_حبال_جسور_معلقة_جبلية": validate_mountain_suspension_bridge_ropes_check,
        "mountain_suspension_bridge_ropes_check_board": validate_mountain_suspension_bridge_ropes_check,
    }
    option_checks = {
        "منتقي_عرض_واجهة_معرض_عملات_معدنية_نادرة": lambda v: rare_metal_coins_gallery_facade_width_dp(v) >= 0,
        "rare_metal_coins_gallery_facade_width_picker":
            lambda v: rare_metal_coins_gallery_facade_width_dp(v) >= 0,
        "منتقي_استدارة_بطاقة_مهرجان_طائرات_ورقية": lambda v: colorful_kite_festival_card_radius_dp(v) >= 0,
        "colorful_kite_festival_card_radius_picker": lambda v: colorful_kite_festival_card_radius_dp(v) >= 0,
        "منتقي_حشوة_قائمة_مقهى_قطط_هادئ": lambda v: quiet_cat_cafe_list_padding_dp(v) >= 0,
        "quiet_cat_cafe_list_padding_picker": lambda v: quiet_cat_cafe_list_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة": lambda v: small_exploration_submarine_control_panel_icon_size_dp(v) >= 0,
        "small_exploration_submarine_control_panel_icon_size_picker": lambda v: small_exploration_submarine_control_panel_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_تعليم_خط_عربي_بالحبر", "arabic_calligraphy_ink_lessons_sessions_card"), 1,
         lambda v: v > 0, "حصص خط خشب الزيتون لازم تكون موجبة"),
        (("بطاقة_استئجار_قاعة_عرض_أزياء_تراثية", "heritage_fashion_show_hall_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار قاعة أزياء تراثية عرض الأزياء التراثية لازم 1..12"),
        (("بطاقة_ورش_زراعة_أعشاب_عطرية_منزلية", "home_aromatic_herbs_planting_workshops_card"), 1,
         lambda v: v > 0, "ورش صناعة زراعة الأعشاب لازم تكون موجبة"),
        (("بطاقة_ورش_صناعة_صابون_زيت_غار", "laurel_oil_soap_making_workshop_card"), 1,
         lambda v: v > 0, "ورش صابون الغار لازم تكون موجبة"),
        (("بطاقة_رحلة_قطار_جبلي_بانورامي", "panoramic_mountain_train_trip_card"), 1,
         lambda v: 1 <= v <= 30, "ركاب رحلة عبارة الجزر المرجانية لازم 1..30"),
        (("بطاقة_حجز_ملعب_كرة_يد_رملية", "sand_handball_court_card"), 1,
         lambda v: 1 <= v <= 40, "مشاركو ملعب كرة يد رملية خارجي لازم 1..40"),
        (("بطاقة_حجز_استوديو_تسجيل_بودكاست_تاريخي", "historical_podcast_recording_studio_hall_card"), 1,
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
                if name in ("حقل_رمز_مرشد_أبراج_مراقبة_ساحلية",
                            "old_coastal_watchtower_guide_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_old_coastal_watchtower_guide(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_مرشد_أبراج_مراقبة_ساحلية رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_عصا_قياس_منسوب_نهر",
                            "seasonal_river_level_pole_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول عصا قياس منسوب النهر اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_dt_builtins(out=None, call_value=None):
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
     b_files_top) = chart("رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية",
                        validate_alpaca_yarn_winter_blanket_weaving, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_حفظ_أسماء_براكين_آيسلندا_الخامدة",
                          validate_iceland_dormant_volcanoes_names, "فرق")
    (b_air, b_calm_index_value, b_air_update,
     b_calm_index_top) = chart("رسم_مؤشر_صفاء_مياه_بركة_لوتس_آسيوية",
                         validate_asian_lotus_pond_water_clarity, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_تمرين_تجديف_قوارب_تنين_رياضي",
                           validate_dragon_boat_rowing_training, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_واجهة_معرض_عملات_معدنية_نادرة",
                                   RARE_METAL_COINS_GALLERY_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_بطاقة_مهرجان_طائرات_ورقية",
                                 COLORFUL_KITE_FESTIVAL_CARD_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_قائمة_مقهى_قطط_هادئ", QUIET_CAT_CAFE_LIST_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة",
                                SMALL_EXPLORATION_SUBMARINE_PANEL_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_pigeon(a, line):
        arity(a, 1, 3, "حقل_رمز_مرشد_أبراج_مراقبة_ساحلية", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_old_coastal_watchtower_guide(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مرشد أبراج المراقبة الساحلية لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_مرشد_أبراج_مراقبة_ساحلية: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_مرشد_أبراج_مراقبة_ساحلية", title=title,
                      value=value, __cb=cb)

    def b_pigeon_set(a, line):
        arity(a, 2, 2, "عين_رمز_مرشد_أبراج_مراقبة_ساحلية", line)
        h = as_handle(a[0], ("حقل_رمز_مرشد_أبراج_مراقبة_ساحلية",),
                      "عين_رمز_مرشد_أبراج_مراقبة_ساحلية", line)
        raw = _text(a[1])
        value = normalize_old_coastal_watchtower_guide(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مرشد أبراج المراقبة الساحلية لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_length(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول عصا قياس منسوب النهر لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول عصا قياس منسوب النهر اليدوي لازم 80..200", line)
        return _norm(v)

    def _length_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": seasonal_river_level_pole_length_label(v),
                "باقي": seasonal_river_level_pole_length_left(v), "مدخلة": True}

    def b_tall_date_harvest_ladder(a, line):
        arity(a, 1, 3, "حقل_طول_عصا_قياس_منسوب_نهر", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_length(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_عصا_قياس_منسوب_نهر: {title} = "
             f"{_length_dict(v)['وصف']}]")
        return handle("حقل_طول_عصا_قياس_منسوب_نهر", title=title,
                      value=v, __cb=cb)

    def b_tall_date_harvest_ladder_value(a, line):
        arity(a, 1, 1, "قيمة_طول_عصا_قياس_منسوب", line)
        h = as_handle(a[0], ("حقل_طول_عصا_قياس_منسوب_نهر",),
                      "قيمة_طول_عصا_قياس_منسوب", line)
        return _length_dict(h["value"])

    def b_tall_date_harvest_ladder_set(a, line):
        arity(a, 2, 2, "عين_طول_عصا_قياس_منسوب", line)
        h = as_handle(a[0], ("حقل_طول_عصا_قياس_منسوب_نهر",),
                      "عين_طول_عصا_قياس_منسوب", line)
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
        "لوحة_تجهيز_عدة_تسلق_جبال_ثلجية", validate_snowy_mountain_climbing_kit, snowy_mountain_climbing_kit_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_رفوف_أسطوانات_جاز_قديمة", validate_old_jazz_vinyl_shelves, old_jazz_vinyl_records_left)
    (b_oilpaint, b_seasonal_pickled_vegetable_jars_value, b_oilpaint_metric) = board(
        "لوحة_جرد_عبوات_مخلل_خضار_موسمي", validate_seasonal_pickled_vegetable_jars, seasonal_pickled_vegetable_jars_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أسماء_عواصم_دول_البلقان", validate_balkan_capitals_names_memorization, balkan_capitals_names_memorization_left)
    (b_coins, b_coins_value, b_coins_metric) = board(
        "لوحة_ترتيب_عينات_أصداف_شاطئ_رملي", validate_sandy_beach_seashell_samples, sandy_beach_seashell_samples_left)
    (b_cave, b_colorful_mountain_butterfly_watching_kit_value, b_cave_metric) = board(
        "لوحة_تجهيز_عدة_رصد_فراشات_جبلية", validate_colorful_mountain_butterfly_watching_kit, colorful_mountain_butterfly_watching_kit_missing)
    (b_solar_pump, b_solar_pump_value, b_solar_pump_metric) = board(
        "لوحة_فحص_حبال_جسور_معلقة_جبلية", validate_mountain_suspension_bridge_ropes_check,
        mountain_suspension_bridge_ropes_check_overdue)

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
        if kind == "بطاقة_حصص_تعليم_خط_عربي_بالحبر":
            need(_num(s["حصص"]) > 0,
                 "حصص خط خشب الزيتون لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص خط خشب الزيتون المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص خط خشب الزيتون ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_قاعة_عرض_أزياء_تراثية":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار قاعة أزياء تراثية عرض الأزياء التراثية لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض القاعة عرض أزياء تراثية وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_زراعة_أعشاب_عطرية_منزلية":
            need(_num(s["حصص"]) > 0,
                 "ورش صناعة زراعة الأعشاب لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش صناعة زراعة الأعشاب المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش صناعة زراعة الأعشاب ماينفعش سالباً")
        elif kind == "بطاقة_ورش_صناعة_صابون_زيت_غار":
            need(_num(s["حصص"]) > 0,
                 "ورش صابون الغار لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش صابون الغار المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش صابون الغار ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_قطار_جبلي_بانورامي":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "ركاب رحلة عبارة الجزر المرجانية لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة القطار الجبلي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= panoramic_mountain_train_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة القطار الجبلي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_ملعب_كرة_يد_رملية":
            need(1 <= _num(s["مشاركون"]) <= 40,
                 "مشاركو ملعب كرة يد رملية خارجي لازم 1..40")
            need(_num(s["سعر_مشارك"]) >= 0
                 and _num(s["جلسات"]) >= 0
                 and _num(s["سعر_جلسة"]) >= 0,
                 "أسعار ملعب كرة يد رملية خارجي وجلساتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_استوديو_تسجيل_بودكاست_تاريخي":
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

    (b_violin, b_arabic_calligraphy_ink_lessons_sessions_value, b_violin_act,
     b_violin_metric) = card(
        "بطاقة_حصص_تعليم_خط_عربي_بالحبر",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": arabic_calligraphy_ink_lessons_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": arabic_calligraphy_ink_lessons_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: arabic_calligraphy_ink_lessons_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_cogRailway, b_cogRailway_value, b_cogRailway_act,
     b_cogRailway_metric) = card(
        "بطاقة_استئجار_قاعة_عرض_أزياء_تراثية",
        ["ساعات", "سعر_ساعة", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": heritage_fashion_show_total(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "نصيب_استوديو": heritage_fashion_show_share(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: heritage_fashion_show_total(s["ساعات"], s["سعر_ساعة"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_زراعة_أعشاب_عطرية_منزلية",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": home_aromatic_herbs_planting_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": home_aromatic_herbs_planting_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: home_aromatic_herbs_planting_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_coffee, b_coffee_value, b_coffee_act,
     b_coffee_metric) = card(
        "بطاقة_ورش_صناعة_صابون_زيت_غار",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": laurel_oil_soap_making_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_صابون_غار": laurel_oil_soap_making_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: laurel_oil_soap_making_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_قطار_جبلي_بانورامي",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": panoramic_mountain_train_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": panoramic_mountain_train_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       panoramic_mountain_train_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: panoramic_mountain_train_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_badminton, b_badminton_value, b_badminton_act,
     b_badminton_metric) = card(
        "بطاقة_حجز_ملعب_كرة_يد_رملية",
        ["مشاركون", "سعر_مشارك", "جلسات", "سعر_جلسة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مشاركون": int(_num(s["مشاركون"])),
                   "جلسات": int(_num(s["جلسات"])),
                   "إجمالي": sand_handball_court_total(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "نصيب_مشارك": sand_handball_court_share(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: sand_handball_court_total(s["مشاركون"], s["سعر_مشارك"],
                              s["جلسات"], s["سعر_جلسة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_historical_podcast_recording_studio_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_استوديو_تسجيل_بودكاست_تاريخي",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": historical_podcast_recording_studio_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_صالة": historical_podcast_recording_studio_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: historical_podcast_recording_studio_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية"),
        (b_goal, "رسم_هدف_حفظ_أسماء_براكين_آيسلندا_الخامدة"),
        (b_air, "رسم_مؤشر_صفاء_مياه_بركة_لوتس_آسيوية"),
        (b_power, "رسم_ساعات_تمرين_تجديف_قوارب_تنين_رياضي"),
        (b_grid, "منتقي_عرض_واجهة_معرض_عملات_معدنية_نادرة"),
        (b_badge, "منتقي_استدارة_بطاقة_مهرجان_طائرات_ورقية"),
        (b_header, "منتقي_حشوة_قائمة_مقهى_قطط_هادئ"),
        (b_playing, "منتقي_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة"),
        (b_pigeon, "حقل_رمز_مرشد_أبراج_مراقبة_ساحلية"),
        (b_tall_date_harvest_ladder, "حقل_طول_عصا_قياس_منسوب_نهر"),
        (b_violin, "بطاقة_حصص_تعليم_خط_عربي_بالحبر"),
        (b_tripbag, "لوحة_تجهيز_عدة_تسلق_جبال_ثلجية"),
        (b_cogRailway, "بطاقة_استئجار_قاعة_عرض_أزياء_تراثية"),
        (b_drawers, "لوحة_تنظيم_رفوف_أسطوانات_جاز_قديمة"),
        (b_pool, "بطاقة_ورش_زراعة_أعشاب_عطرية_منزلية"),
        (b_oilpaint, "لوحة_جرد_عبوات_مخلل_خضار_موسمي"),
        (b_coffee, "بطاقة_ورش_صناعة_صابون_زيت_غار"),
        (b_proverb, "لوحة_متابعة_حفظ_أسماء_عواصم_دول_البلقان"),
        (b_hallcard, "بطاقة_رحلة_قطار_جبلي_بانورامي"),
        (b_coins, "لوحة_ترتيب_عينات_أصداف_شاطئ_رملي"),
        (b_badminton, "بطاقة_حجز_ملعب_كرة_يد_رملية"),
        (b_cave, "لوحة_تجهيز_عدة_رصد_فراشات_جبلية"),
        (b_studio, "بطاقة_حجز_استوديو_تسجيل_بودكاست_تاريخي"),
        (b_solar_pump, "لوحة_فحص_حبال_جسور_معلقة_جبلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية": b_files_value,
        "حدث_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية": b_files_update,
        "أكبر_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية": b_files_top,
        "قيمة_هدف_براكين_آيسلندا_الخامدة": b_goal_value,
        "حدث_هدف_براكين_آيسلندا_الخامدة": b_goal_update,
        "أكبر_فرق_بركان_آيسلندا": b_goal_top,
        "قيمة_صفاء_مياه_بركة_لوتس": b_calm_index_value,
        "حدث_صفاء_مياه_بركة_لوتس": b_air_update,
        "أعلى_صفاء_مياه_بركة_لوتس": b_calm_index_top,
        "قيمة_تجديف_قوارب_تنين_يوم": b_power_value,
        "حدث_تجديف_قوارب_تنين": b_power_update,
        "أعلى_تجديف_قوارب_تنين_يوم": b_power_top,
        "قيمة_عرض_معرض_عملات_معدنية": b_grid_value,
        "عين_عرض_معرض_عملات_معدنية": b_grid_set,
        "عرض_معرض_عملات_معدنية_منتقي": derived(b_grid_value,
                                     rare_metal_coins_gallery_facade_width_dp),
        "قيمة_استدارة_بطاقة_مهرجان_طائرات": b_badge_value,
        "عين_استدارة_بطاقة_مهرجان_طائرات": b_badge_set,
        "استدارة_بطاقة_مهرجان_طائرات_منتقي": derived(b_badge_value, colorful_kite_festival_card_radius_dp),
        "قيمة_حشوة_قائمة_مقهى_قطط_هادئ": b_header_value,
        "عين_حشوة_قائمة_مقهى_قطط_هادئ": b_header_set,
        "حشوة_قائمة_مقهى_قطط_هادئ_منتقي": derived(b_header_value, quiet_cat_cafe_list_padding_dp),
        "قيمة_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة": b_playing_value,
        "عين_حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة": b_playing_set,
        "حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة_منتقي": derived(b_playing_value, small_exploration_submarine_control_panel_icon_size_dp),
        "قيمة_رمز_مرشد_أبراج_مراقبة_ساحلية": lambda a, line: as_handle(
            a[0], ("حقل_رمز_مرشد_أبراج_مراقبة_ساحلية",), "قيمة_رمز_مرشد_أبراج_مراقبة_ساحلية",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_مرشد_أبراج_مراقبة_ساحلية",
                                        line) else None,
        "عين_رمز_مرشد_أبراج_مراقبة_ساحلية": b_pigeon_set,
        "هل_رمز_مرشد_أبراج_مراقبة_ساحلية_صحيح": lambda a, line: is_valid_old_coastal_watchtower_guide(
            as_handle(a[0], ("حقل_رمز_مرشد_أبراج_مراقبة_ساحلية",),
                      "هل_رمز_مرشد_أبراج_مراقبة_ساحلية_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_مرشد_أبراج_مراقبة_ساحلية_صحيح", line) else None,
        "قيمة_طول_عصا_قياس_منسوب": b_tall_date_harvest_ladder_value,
        "عين_طول_عصا_قياس_منسوب": b_tall_date_harvest_ladder_set,
        "وصف_طول_عصا_قياس_منسوب_حقل": lambda a, line:
            b_tall_date_harvest_ladder_value(a, line)["وصف"],
        "قيمة_حصص_تعليم_خط_عربي_بالحبر": b_arabic_calligraphy_ink_lessons_sessions_value,
        "احضر_حصة_خط_عربي": b_violin_act,
        "باقي_خط_عربي_بطاقة": b_violin_metric,
        "قيمة_عدة_تسلق_جبال_ثلجية": b_tripbag_value,
        "جهز_غرض_تسلق_جبال_ثلجية": add_amount(
            "لوحة_تجهيز_عدة_تسلق_جبال_ثلجية", validate_snowy_mountain_climbing_kit,
            "جاهز", "عدد", "جهز_غرض_تسلق_جبال_ثلجية"),
        "ناقص_عدة_تسلق_جبال_لوحة": b_tripbag_metric,
        "قيمة_قاعة_عرض_أزياء_تراثية": b_cogRailway_value,
        "بدل_جاهزية_قاعة_أزياء_تراثية": b_cogRailway_act,
        "إجمالي_قاعة_أزياء_تراثية_بطاقة": b_cogRailway_metric,
        "قيمة_رفوف_أسطوانات_جاز_قديمة": b_drawers_value,
        "رتب_رف_أسطوانات_جاز_قديمة": add_amount(
            "لوحة_تنظيم_رفوف_أسطوانات_جاز_قديمة", validate_old_jazz_vinyl_shelves,
            "مرتبة", "رفوف", "رتب_رف_أسطوانات_جاز_قديمة"),
        "باقي_رفوف_أسطوانات_جاز_قديمة_لوحة": b_drawers_metric,
        "قيمة_ورش_زراعة_أعشاب": b_pool_value,
        "احضر_ورشة_زراعة_أعشاب": b_pool_act,
        "باقي_ورش_زراعة_أعشاب_بطاقة": b_pool_metric,
        "قيمة_عبوات_مخلل_خضار": b_seasonal_pickled_vegetable_jars_value,
        "وفر_عبوة_مخلل_خضار": add_amount(
            "لوحة_جرد_عبوات_مخلل_خضار_موسمي", validate_seasonal_pickled_vegetable_jars,
            "متوفر", "عدد", "وفر_عبوة_مخلل_خضار"),
        "ناقص_عبوات_مخلل_خضار_لوحة": b_oilpaint_metric,
        "قيمة_ورش_صناعة_صابون_زيت_غار": b_coffee_value,
        "احضر_ورشة_صابون_غار": b_coffee_act,
        "باقي_ورش_صناعة_صابون_زيت_غار_بطاقة": b_coffee_metric,
        "قيمة_حفظ_أسماء_عواصم_دول_البلقان": b_proverb_value,
        "تقدم_اسم_عاصمة_بلقانية": add_amount(
            "لوحة_متابعة_حفظ_أسماء_عواصم_دول_البلقان", validate_balkan_capitals_names_memorization,
            "حفظت", "أسماء", "تقدم_اسم_عاصمة_بلقانية"),
        "باقي_أسماء_عواصم_البلقان_لوحة": b_proverb_metric,
        "قيمة_قطار_جبلي": b_hallcard_value,
        "بدل_تأكيد_قطار_جبلي": b_hallcard_act,
        "باقي_قطار_جبلي_بطاقة": b_hallcard_metric,
        "قيمة_عينات_أصداف_شاطئ": b_coins_value,
        "رتب_عينة_صدفة_شاطئ": add_amount(
            "لوحة_ترتيب_عينات_أصداف_شاطئ_رملي", validate_sandy_beach_seashell_samples,
            "مرتبة", "عينات", "رتب_عينة_صدفة_شاطئ"),
        "باقي_عينات_أصداف_شاطئ_لوحة": b_coins_metric,
        "قيمة_ملعب_كرة_يد": b_badminton_value,
        "بدل_جاهزية_ملعب_كرة_يد": b_badminton_act,
        "إجمالي_ملعب_كرة_يد_بطاقة": b_badminton_metric,
        "قيمة_عدة_رصد_فراشات_جبلية": b_colorful_mountain_butterfly_watching_kit_value,
        "جهز_غرض_رصد_فراشات": add_amount(
            "لوحة_تجهيز_عدة_رصد_فراشات_جبلية", validate_colorful_mountain_butterfly_watching_kit,
            "جاهز", "عدد", "جهز_غرض_رصد_فراشات"),
        "ناقص_عدة_رصد_فراشات_جبلية_لوحة": b_cave_metric,
        "قيمة_استوديو_تسجيل_بودكاست_تاريخي": b_historical_podcast_recording_studio_value,
        "بدل_تأكيد_استوديو_تسجيل_بودكاست_تاريخي": b_studio_act,
        "إجمالي_تسجيل_بودكاست_تاريخي_بطاقة": b_studio_metric,
        "قيمة_لوحة_حبال_جسور": b_solar_pump_value,
        "بدل_تم_فحص_حبل_جسر": toggle_done(
            "لوحة_فحص_حبال_جسور_معلقة_جبلية", validate_mountain_suspension_bridge_ropes_check, True),
        "متأخرات_فحص_حبال_جسور_لوحة": b_solar_pump_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_خيوط_ألباكا_لنسج_بطانيات_شتوية", alpaca_yarn_winter_blanket_weaving_total, 1),
        ("حصة_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية", alpaca_yarn_winter_blanket_weaving_share, 2),
        ("وصف_بند_خيوط_ألباكا_لنسج_بطانيات_شتوية", alpaca_yarn_winter_blanket_weaving_label, 2),
        ("فرق_براكين_آيسلندا_الخامدة", iceland_dormant_volcanoes_names_diff, 2),
        ("نسبة_انحراف_بركان_آيسلندا", iceland_dormant_volcanoes_names_percent, 2),
        ("اتجاه_انحراف_بركان_آيسلندا", iceland_dormant_volcanoes_names_direction, 2),
        ("تغير_صفاء_مياه_بركة_لوتس", asian_lotus_pond_water_clarity_gain, 2),
        ("مستوى_صفاء_مياه_بركة_لوتس", asian_lotus_pond_water_clarity_level, 1),
        ("متوسط_صفاء_مياه_بركة_لوتس", asian_lotus_pond_water_clarity_average, 1),
        ("مجموع_تجديف_قوارب_تنين_يوم", dragon_boat_rowing_training_day_total, 2),
        ("حصة_تمرين_تجديف_قوارب", rowing_drill_share, 2),
        ("حالة_تجديف_قوارب_تنين_يوم", dragon_boat_rowing_training_day_state, 2),
        ("عرض_معرض_عملات_معدنية_قيمة", rare_metal_coins_gallery_facade_width_dp, 1),
        ("استدارة_بطاقة_مهرجان_طائرات_قيمة", colorful_kite_festival_card_radius_dp, 1),
        ("حشوة_قائمة_مقهى_قطط_هادئ_قيمة", quiet_cat_cafe_list_padding_dp, 1),
        ("حجم_أيقونة_لوحة_تحكم_غواصة_استكشافية_صغيرة_قيمة", small_exploration_submarine_control_panel_icon_size_dp, 1),
        ("نظف_رمز_مرشد_أبراج_مراقبة_ساحلية", normalize_old_coastal_watchtower_guide, 1),
        ("هل_رمز_مرشد_أبراج_مراقبة_ساحلية_شكلي", is_valid_old_coastal_watchtower_guide, 1),
        ("رقم_رمز_مرشد_أبراج_مراقبة_ساحلية", old_coastal_watchtower_guide_number, 1),
        ("وصف_طول_عصا_قياس_منسوب_نهر", seasonal_river_level_pole_length_label, 1),
        ("باقي_عن_مرجع_عصا_قياس_منسوب", seasonal_river_level_pole_length_left, 1),
        ("حصص_تعليم_خط_عربي_بالحبر_باقية", arabic_calligraphy_ink_lessons_left, 2),
        ("سعر_حصة_خط_عربي", arabic_calligraphy_ink_lessons_price, 2),
        ("أغراض_تسلق_جبال_ثلجية_ناقصة", snowy_mountain_climbing_kit_missing, 1),
        ("نسبة_تجهيز_عدة_تسلق_جبال_ثلجية", snowy_mountain_climbing_kit_percent_calc, 1),
        ("إجمالي_استئجار_قاعة_عرض_أزياء_تراثية", heritage_fashion_show_total, 3),
        ("نصيب_قاعة_أزياء_تراثية", heritage_fashion_show_share, 3),
        ("رفوف_أسطوانات_جاز_قديمة_باقية", old_jazz_vinyl_records_left, 1),
        ("نسبة_ترتيب_رفوف_أسطوانات_جاز_قديمة", old_jazz_vinyl_records_percent, 1),
        ("ورش_زراعة_أعشاب_باقية", home_aromatic_herbs_planting_left, 2),
        ("سعر_ورشة_زراعة_أعشاب", home_aromatic_herbs_planting_price, 2),
        ("عبوات_مخلل_خضار_ناقصة", seasonal_pickled_vegetable_jars_missing, 1),
        ("نسبة_توفر_عبوات_مخلل_خضار", seasonal_pickled_vegetable_jars_percent, 1),
        ("ورش_صناعة_صابون_زيت_غار_باقية", laurel_oil_soap_making_left, 2),
        ("سعر_ورشة_صابون_غار", laurel_oil_soap_making_price, 2),
        ("أسماء_عواصم_البلقان_باقية", balkan_capitals_names_memorization_left, 1),
        ("نسبة_حفظ_أسماء_عواصم_دول_البلقان", balkan_capitals_names_memorization_percent, 1),
        ("إجمالي_قطار_جبلي_سياحي", panoramic_mountain_train_trip_total, 2),
        ("باقي_حساب_قطار_جبلي", panoramic_mountain_train_trip_balance, 3),
        ("عينات_أصداف_شاطئ_باقية", sandy_beach_seashell_samples_left, 1),
        ("نسبة_ترتيب_عينات_أصداف_شاطئ_رملي", sandy_beach_seashell_samples_percent, 1),
        ("إجمالي_ملعب_كرة_يد_جلسات", sand_handball_court_total, 4),
        ("نصيب_لاعب_كرة_يد", sand_handball_court_share, 4),
        ("أغراض_رصد_فراشات_ناقصة", colorful_mountain_butterfly_watching_kit_missing, 1),
        ("نسبة_تجهيز_رصد_فراشات", colorful_mountain_butterfly_watching_kit_percent, 1),
        ("إجمالي_حجز_تسجيل_بودكاست_تاريخي", historical_podcast_recording_studio_total, 3),
        ("نصيب_استوديو_تسجيل_بودكاست_تاريخي", historical_podcast_recording_studio_share, 3),
        ("فحوص_حبال_جسور_متأخرة", mountain_suspension_bridge_ropes_check_overdue, 1),
        ("أقرب_فحص_حبل_جسر", mountain_suspension_bridge_ropes_check_next, 1),
        ("مكونات_أندرويد_دي_تي",
         lambda: list(ANDROID_DT_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
