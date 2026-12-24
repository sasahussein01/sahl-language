"""موجة DY — أندرويد وتصميم: ميزانية أدوات ترميم مخطوطات أندلسية بحصة
وتراكمي وهدف حفظ أسماء قمم جبال الأطلس العالية محفوظة بفرق ونسبة انحراف ومؤشر
صفاء سماء مرصد فلكي صحراوي بمستوى وتغير عن أول جلسة وساعات تمرين_مبارزة
وتمرين_لياقة (Canvas)، منتقيات عرض واجهة معرض ساعات رملية نادرة واستدارة
بطاقة مهرجان فوانيس رمضانية وحشوة قائمة مشغل تطريز يدوي هادئ وحجم أيقونة لوحة تحكم قاطرة بخارية صغيرة، حقلا
رمز مرشد كهوف جليدية شمالية شكلي وطول عصا قياس ثلج عالي، وبطاقات ولوحات
زجاجية (زخرفة خزف أندلسي/عدة مراقبة طيور مهاجرة/قاعة حكواتي تراثي مسائي/رفوف خرائط جغرافية مطوية/تجليد دفاتر جلدية يدوية/صناديق بذور خضار بلدية/صباغة أقمشة قطنية طبيعية/حفظ أسماء أنهار آسيا الكبرى/قارب نهري بطيء/
عينات أوراق أشجار غابات/تسلق جدران داخلية/عدة تخييم شاطئ هادئ/تسجيل كتب صوتية/مظلات شاطئ موسمية ملونة).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveDY.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
زخرفة خزف أندلسي ولا ورش تجليد دفاتر جلدية يدوية ولا تأجير قاعة حكواتي تراثي مسائي أو قارب نهري بطيء ولا حجز
تسلق جدران داخلية أو تسجيل كتب صوتية ولا ورش صناعة صباغة قطن ولا فحص مظلات شاطئ موسمية ملونة
حقيقي، ومؤشر الصفاء وساعات تمرين المبارزة وتمرين اللياقة أرقام معطاة
مش قياس صفاء فعلي ولا تتبع تدريب. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز مرشد الكهوف الجليدية الشمالية تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول عصا قياس ارتفاع الثلج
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

__all__ = ["WAVE_DY_ARITY", "WAVE_DY_CONTAINER", "check_wave_dy",
           "make_wave_dy_builtins", "andalusian_manuscript_restoration_tools_total",
           "andalusian_manuscript_restoration_tools_share", "andalusian_manuscript_restoration_tools_label", "atlas_mountain_peaks_names_diff",
           "atlas_mountain_peaks_names_percent", "atlas_mountain_peaks_names_direction", "desert_observatory_sky_clarity_gain",
           "desert_observatory_sky_clarity_level", "desert_observatory_sky_clarity_average",
           "sport_fencing_training_day_total", "sport_fencing_drill_share", "sport_fencing_training_day_state",
           "rare_hourglasses_gallery_facade_width_dp", "ramadan_lanterns_festival_card_radius_dp",
           "quiet_hand_embroidery_workshop_list_padding_dp", "small_steam_locomotive_control_panel_icon_size_dp", "normalize_northern_ice_caves_guide",
           "is_valid_northern_ice_caves_guide", "northern_ice_caves_guide_number", "seasonal_snow_depth_pole_length_label",
           "seasonal_snow_depth_pole_length_left", "andalusian_ceramic_decoration_lessons_left", "andalusian_ceramic_decoration_lessons_price",
           "migratory_bird_watching_kit_missing", "migratory_bird_watching_kit_percent_calc", "heritage_storyteller_evening_total",
           "heritage_storyteller_evening_share", "folded_geographic_maps_records_left", "folded_geographic_maps_records_percent",
           "handmade_leather_notebook_binding_left", "handmade_leather_notebook_binding_price",
           "local_vegetable_seed_boxes_missing", "local_vegetable_seed_boxes_percent", "natural_cotton_fabric_dyeing_left",
           "natural_cotton_fabric_dyeing_price", "asia_great_rivers_names_memorization_left", "asia_great_rivers_names_memorization_percent",
           "slow_river_boat_trip_total", "slow_river_boat_trip_balance", "rainforest_tree_leaves_samples_left",
           "rainforest_tree_leaves_samples_percent", "indoor_wall_climbing_court_total", "indoor_wall_climbing_court_share",
           "quiet_beach_camping_kit_missing", "quiet_beach_camping_kit_percent", "children_audiobooks_recording_studio_total", "children_audiobooks_recording_studio_share", "seasonal_beach_umbrellas_check_overdue", "seasonal_beach_umbrellas_check_next",
           "validate_andalusian_manuscript_restoration_tools", "validate_atlas_mountain_peaks_names",
           "validate_desert_observatory_sky_clarity", "validate_sport_fencing_training",
           "validate_migratory_bird_watching_kit", "validate_folded_geographic_maps_shelves",
           "validate_local_vegetable_seed_boxes", "validate_asia_great_rivers_names_memorization",
           "validate_rainforest_tree_leaves_samples", "validate_quiet_beach_camping_kit",
           "validate_seasonal_beach_umbrellas_check", "ANDROID_DY_COMPONENTS",
           "RARE_HOURGLASSES_GALLERY_WIDTHS", "RAMADAN_LANTERNS_FESTIVAL_CARD_RADII",
           "QUIET_HAND_EMBROIDERY_WORKSHOP_LIST_PADDINGS", "SMALL_STEAM_LOCOMOTIVE_PANEL_ICON_SIZES"]

RARE_HOURGLASSES_GALLERY_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("طويلة", 400)]
RAMADAN_LANTERNS_FESTIVAL_CARD_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
QUIET_HAND_EMBROIDERY_WORKSHOP_LIST_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("طويلة", 24)]
SMALL_STEAM_LOCOMOTIVE_PANEL_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def andalusian_manuscript_restoration_tools_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def andalusian_manuscript_restoration_tools_share(count, total):
    """حصة بند أدوات أدوات_ترميم_المخطوطات_الأندلسية بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def andalusian_manuscript_restoration_tools_label(count, total):
    share = andalusian_manuscript_restoration_tools_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def atlas_mountain_peaks_names_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def atlas_mountain_peaks_names_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def atlas_mountain_peaks_names_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def desert_observatory_sky_clarity_gain(first, current):
    """تحسن مؤشر الصفاء عن أول فجر بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def desert_observatory_sky_clarity_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def desert_observatory_sky_clarity_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def sport_fencing_training_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def sport_fencing_drill_share(playing, notation):
    total = sport_fencing_training_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def sport_fencing_training_day_state(playing, notation):
    total = sport_fencing_training_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def rare_hourglasses_gallery_facade_width_dp(name):
    return _table(RARE_HOURGLASSES_GALLERY_WIDTHS, name)


def ramadan_lanterns_festival_card_radius_dp(name):
    return _table(RAMADAN_LANTERNS_FESTIVAL_CARD_RADII, name)


def quiet_hand_embroidery_workshop_list_padding_dp(name):
    return _table(QUIET_HAND_EMBROIDERY_WORKSHOP_LIST_PADDINGS, name)


def small_steam_locomotive_control_panel_icon_size_dp(name):
    return _table(SMALL_STEAM_LOCOMOTIVE_PANEL_ICON_SIZES, name)


def normalize_northern_ice_caves_guide(value):
    """رمز مرشد كهوف جليدية شمالية شكلي ABC123؛ مش عضوية ولا تحقق من جهة."""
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


def is_valid_northern_ice_caves_guide(value):
    return normalize_northern_ice_caves_guide(value) != ""


def northern_ice_caves_guide_number(value):
    code = normalize_northern_ice_caves_guide(value)
    return int(code[3:]) if code else -1


def seasonal_snow_depth_pole_length_label(centimeters):
    """وصف طول عصا قياس ثلج مدخل يدوياً بالسنتيمتر؛ قياس يدوي بس."""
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


def seasonal_snow_depth_pole_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def andalusian_ceramic_decoration_lessons_left(total, attended):
    return _session_left(total, attended)


def andalusian_ceramic_decoration_lessons_price(total_price, total):
    return _session_price(total_price, total)


def heritage_storyteller_evening_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def heritage_storyteller_evening_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(heritage_storyteller_evening_total(amount, price_per_hour, kits)
                   / _num(kits))


def handmade_leather_notebook_binding_left(total, attended):
    return _session_left(total, attended)


def handmade_leather_notebook_binding_price(total_price, total):
    return _session_price(total_price, total)


def natural_cotton_fabric_dyeing_left(total, used):
    return _session_left(total, used)


def natural_cotton_fabric_dyeing_price(total_price, total):
    return _session_price(total_price, total)


def slow_river_boat_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def slow_river_boat_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, slow_river_boat_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def indoor_wall_climbing_court_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def indoor_wall_climbing_court_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(indoor_wall_climbing_court_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def children_audiobooks_recording_studio_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def children_audiobooks_recording_studio_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(children_audiobooks_recording_studio_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def migratory_bird_watching_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def migratory_bird_watching_kit_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def folded_geographic_maps_records_left(items):
    return _left_percent(items, "رفوف", "مرتبة", "drawers", "sorted")[0]


def folded_geographic_maps_records_percent(items):
    return _left_percent(items, "رفوف", "مرتبة", "drawers", "sorted")[1]


def local_vegetable_seed_boxes_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def local_vegetable_seed_boxes_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def asia_great_rivers_names_memorization_left(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[0]


def asia_great_rivers_names_memorization_percent(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[1]


def rainforest_tree_leaves_samples_left(items):
    return _left_percent(items, "عينات", "مرتبة", "samples", "sorted")[0]


def rainforest_tree_leaves_samples_percent(items):
    return _left_percent(items, "عينات", "مرتبة", "samples", "sorted")[1]


def quiet_beach_camping_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def quiet_beach_camping_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def seasonal_beach_umbrellas_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def seasonal_beach_umbrellas_check_next(items):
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


def validate_andalusian_manuscript_restoration_tools(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية", line,
                  [("مبلغ", "amount", 0)])
    total = andalusian_manuscript_restoration_tools_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات أدوات_ترميم_المخطوطات_الأندلسية بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": andalusian_manuscript_restoration_tools_share(count, total),
                    "تراكمي": andalusian_manuscript_restoration_tools_share(cumulative, total),
                    "وصف": andalusian_manuscript_restoration_tools_label(count, total)})
    return out


def validate_atlas_mountain_peaks_names(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_حفظ_أسماء_قمم_جبال_الأطلس_العالية", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات قمم_جبال_الأطلس وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات قمم_جبال_الأطلس لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": atlas_mountain_peaks_names_diff(goal, done),
                    "نسبة_انحراف": atlas_mountain_peaks_names_percent(
                        goal, done),
                    "اتجاه": atlas_mountain_peaks_names_direction(
                        goal, done)})
    return out


def validate_desert_observatory_sky_clarity(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_صفاء_سماء_مرصد_فلكي_صحراوي", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الصفاء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": desert_observatory_sky_clarity_gain(first, index),
                    "مستوى": desert_observatory_sky_clarity_level(index)})
    return out


def validate_sport_fencing_training(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_تمرين_مبارزة_سيف_رياضية", line,
                  [("تمرين_مبارزة", "fencing_drill", 0),
                   ("تمرين_لياقة", "fitness_drill", 0)])
    out = []
    for r in words:
        playing, notation = _num(r["تمرين_مبارزة"]), _num(r["تمرين_لياقة"])
        if playing < 0 or notation < 0:
            raise SahlError(
                "ساعات تمرين المبارزة وتمرين اللياقة ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "تمرين_مبارزة": _norm(playing),
                    "تمرين_لياقة": _norm(notation),
                    "مجموع": sport_fencing_training_day_total(playing, notation),
                    "حصة_تمرين_مبارزة_سيف_رياضية": sport_fencing_drill_share(
                        playing, notation),
                    "حالة": sport_fencing_training_day_state(playing, notation)})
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


def validate_migratory_bird_watching_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_مراقبة_طيور_مهاجرة", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض تسلق الجبال الثلجية لازم موجب والجاهز بين صفر والعدد")


def validate_folded_geographic_maps_shelves(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_رفوف_خرائط_جغرافية_مطوية", "رفوف", "مرتبة",
        "drawers", "sorted", 6,
        "رفوف الكتب المصورة النادرة لازم موجبة والمرتبة بين صفر وعددها")


def validate_local_vegetable_seed_boxes(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_صناديق_بذور_خضار_بلدية", "عدد", "متوفر",
        "count", "available", 10,
        "عدد صناديق بذور الخضار لازم موجب والمتوفر بين صفر والعدد")


def validate_asia_great_rivers_names_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أسماء_أنهار_آسيا_الكبرى", "أسماء", "حفظت",
        "words", "mastered", 24,
        "أسماء أسماء_العواصم لازم موجبة والمحفوظة بين صفر وعددها")


def validate_rainforest_tree_leaves_samples(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_عينات_أوراق_أشجار_غابات", "عينات", "مرتبة",
        "samples", "sorted", 20,
        "عينات أوراق أشجار غابات لازم موجبة والمرتبة بين صفر وعددها")


def validate_quiet_beach_camping_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تخييم_شاطئ_هادئ", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض مراقبة النجوم الصحراوية لازم موجب والجاهز بين صفر والعدد")


def validate_seasonal_beach_umbrellas_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_مظلات_شاطئ_موسمية_ملونة", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص مظلات_الشاطئ الشمسية لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_أدوات_ترميم_مخطوطات_أندلسية", "andalusian_manuscript_restoration_tools_value", "andalusianManuscriptRestorationToolsValue", 1, 1),
    ("حدث_ميزانية_أدوات_ترميم_مخطوطات_أندلسية", "update_andalusian_manuscript_restoration_tools", "updateAndalusianManuscriptRestorationTools", 2, 2),
    ("أكبر_بند_أدوات_ترميم_مخطوطات_أندلسية", "andalusian_manuscript_restoration_tools_biggest", "andalusianManuscriptRestorationToolsBiggest", 1, 1),
    ("قيمة_هدف_قمم_جبال_الأطلس_العالية", "atlas_mountain_peaks_names_goal_value", "atlasMountainPeaksNamesGoalValue", 1, 1),
    ("حدث_هدف_قمم_جبال_الأطلس_العالية", "update_atlas_mountain_peaks_names_goal", "updateAtlasMountainPeaksNamesGoal", 2, 2),
    ("أكبر_فرق_قمة_الأطلس", "atlas_mountain_peaks_names_best", "atlasMountainPeaksNamesBest", 1, 1),
    ("قيمة_صفاء_سماء_مرصد_فلكي", "desert_observatory_sky_clarity_value", "desertObservatorySkyClarityValue", 1, 1),
    ("حدث_صفاء_سماء_مرصد_فلكي", "update_desert_observatory_sky_clarity", "updateDesertObservatorySkyClarity", 2, 2),
    ("أعلى_صفاء_سماء_مرصد_فلكي", "desert_observatory_sky_clarity_top", "desertObservatorySkyClarityTop", 1, 1),
    ("قيمة_مبارزة_سيف_يوم", "sport_fencing_training_value", "sportFencingTrainingValue", 1, 1),
    ("حدث_مبارزة_سيف", "update_sport_fencing_training", "updateSportFencingTraining", 2, 2),
    ("أعلى_مبارزة_سيف_يوم", "sport_fencing_training_peak_day", "sportFencingTrainingPeakDay", 1, 1),
    ("قيمة_عرض_معرض_ساعات_رملية", "rare_hourglasses_gallery_facade_width_value", "rareHourglassesGalleryFacadeWidthValue", 1, 1),
    ("عين_عرض_معرض_ساعات_رملية", "set_rare_hourglasses_gallery_facade_width", "setRareHourglassesGalleryFacadeWidth", 2, 2),
    ("عرض_معرض_ساعات_رملية_منتقي", "rare_hourglasses_gallery_facade_width_of", "rareHourglassesGalleryFacadeWidthOf", 1, 1),
    ("قيمة_استدارة_بطاقة_مهرجان_فوانيس", "ramadan_lanterns_festival_card_radius_value", "ramadanLanternsFestivalCardRadiusValue", 1, 1),
    ("عين_استدارة_بطاقة_مهرجان_فوانيس", "set_ramadan_lanterns_festival_card_radius", "setRamadanLanternsFestivalCardRadius", 2, 2),
    ("استدارة_بطاقة_مهرجان_فوانيس_منتقي", "ramadan_lanterns_festival_card_radius_of", "ramadanLanternsFestivalCardRadiusOf", 1, 1),
    ("قيمة_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ", "quiet_hand_embroidery_workshop_list_padding_value", "quietHandEmbroideryWorkshopListPaddingValue", 1, 1),
    ("عين_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ", "set_quiet_hand_embroidery_workshop_list_padding", "setQuietHandEmbroideryWorkshopListPadding", 2, 2),
    ("حشوة_قائمة_مشغل_تطريز_يدوي_هادئ_منتقي", "quiet_hand_embroidery_workshop_list_padding_of", "quietHandEmbroideryWorkshopListPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة", "small_steam_locomotive_control_panel_icon_size_value", "smallSteamLocomotiveControlPanelIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة", "set_small_steam_locomotive_control_panel_icon_size", "setSmallSteamLocomotiveControlPanelIconSize", 2, 2),
    ("حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة_منتقي", "small_steam_locomotive_control_panel_icon_size_of", "smallSteamLocomotiveControlPanelIconSizeOf", 1, 1),
    ("قيمة_رمز_مرشد_كهوف_جليدية_شمالية", "northern_ice_caves_guide_code_value", "northernIceCavesGuideCodeValue", 1, 1),
    ("عين_رمز_مرشد_كهوف_جليدية_شمالية", "set_northern_ice_caves_guide_code", "setNorthernIceCavesGuideCode", 2, 2),
    ("هل_رمز_مرشد_كهوف_جليدية_شمالية_صحيح", "northern_ice_caves_guide_code_valid", "northernIceCavesGuideCodeValid", 1, 1),
    ("قيمة_طول_عصا_قياس_ثلج", "seasonal_snow_depth_pole_length_value", "seasonalSnowDepthPoleLengthValue", 1, 1),
    ("عين_طول_عصا_قياس_ثلج", "set_seasonal_snow_depth_pole_length", "setSeasonalSnowDepthPoleLength", 2, 2),
    ("وصف_طول_عصا_قياس_ثلج_حقل", "seasonal_snow_depth_pole_length_label_of", "seasonalSnowDepthPoleLengthLabelOf", 1, 1),
    ("قيمة_حصص_تعليم_زخرفة_خزف_أندلسي", "andalusian_ceramic_decoration_lessons_sessions_value", "andalusianCeramicDecorationLessonsValue", 1, 1),
    ("احضر_حصة_زخرفة_خزف", "attend_andalusian_ceramic_decoration_lesson", "attendAndalusianCeramicDecorationLessons", 1, 1),
    ("باقي_زخرفة_خزف_بطاقة", "andalusian_ceramic_decoration_lessons_sessions_left_of", "andalusianCeramicDecorationLessonsLeftOf", 1, 1),
    ("قيمة_عدة_مراقبة_طيور_مهاجرة", "migratory_bird_watching_kit_value", "migratoryBirdWatchingKitValue", 1, 1),
    ("جهز_غرض_مراقبة_طيور_مهاجرة", "prepare_migratory_bird_watching_item", "prepareMigratoryBirdWatchingItem", 2, 3),
    ("ناقص_عدة_مراقبة_طيور_لوحة", "migratory_bird_watching_kit_missing_of", "migratoryBirdWatchingKitMissingOf", 1, 1),
    ("قيمة_قاعة_حكواتي_تراثي_مسائي", "heritage_storyteller_evening_hall_value", "heritageStorytellerEveningHallValue", 1, 1),
    ("بدل_جاهزية_قاعة_حكواتي_تراثي", "toggle_heritage_storyteller_evening_hall_ready", "toggleHeritageStorytellerEveningHallReady", 1, 1),
    ("إجمالي_قاعة_حكواتي_تراثي_بطاقة", "heritage_storyteller_evening_hall_total_of", "heritageStorytellerEveningHallTotalOf", 1, 1),
    ("قيمة_رفوف_خرائط_جغرافية_مطوية", "folded_geographic_maps_shelves_value", "foldedGeographicMapsShelvesValue", 1, 1),
    ("رتب_رف_خرائط_جغرافية_مطوية", "sort_folded_geographic_maps_shelves", "sortFoldedGeographicMapsShelves", 2, 3),
    ("باقي_رفوف_خرائط_جغرافية_مطوية_لوحة", "folded_geographic_maps_shelves_left_of", "foldedGeographicMapsShelvesLeftOf", 1, 1),
    ("قيمة_ورش_تجليد_دفاتر", "handmade_leather_notebook_binding_workshops_value", "handmadeLeatherNotebookBindingValue", 1, 1),
    ("احضر_ورشة_تجليد_دفاتر", "attend_handmade_leather_notebook_binding_lesson", "attendHandmadeLeatherNotebookBindingLesson", 1, 1),
    ("باقي_ورش_تجليد_دفاتر_بطاقة", "handmade_leather_notebook_binding_left_of", "handmadeLeatherNotebookBindingLeftOf", 1, 1),
    ("قيمة_صناديق_بذور_خضار", "local_vegetable_seed_boxes_value", "localVegetableSeedBoxesValue", 1, 1),
    ("وفر_صندوق_بذور_خضار", "stock_local_vegetable_seed_boxes", "stockLocalVegetableSeedBoxes", 2, 3),
    ("ناقص_صناديق_بذور_خضار_لوحة", "local_vegetable_seed_boxes_missing_of", "localVegetableSeedBoxesMissingOf", 1, 1),
    ("قيمة_ورش_صباغة_أقمشة_قطنية_طبيعية", "natural_cotton_fabric_dyeing_lesson_value", "naturalCottonFabricDyeingValue", 1, 1),
    ("احضر_ورشة_صباغة_قطن", "attend_natural_cotton_fabric_dyeing_workshop", "attendNaturalCottonFabricDyeingWorkshop", 1, 1),
    ("باقي_ورش_صباغة_أقمشة_قطنية_طبيعية_بطاقة", "natural_cotton_fabric_dyeing_left_of", "naturalCottonFabricDyeingLeftOf", 1, 1),
    ("قيمة_حفظ_أسماء_أنهار_آسيا_الكبرى", "asia_great_rivers_names_memorization_value", "asiaGreatRiversNamesMemorizationValue", 1, 1),
    ("تقدم_اسم_نهر_آسيوي", "advance_asia_great_rivers_names_memorization_word", "advanceAsiaGreatRiversNamesMemorizationWord", 2, 3),
    ("باقي_أسماء_أنهار_آسيا_لوحة", "asia_great_rivers_names_memorization_left_of", "asiaGreatRiversNamesMemorizationLeftOf", 1, 1),
    ("قيمة_قارب_نهري", "slow_river_boat_trip_value", "slowRiverBoatTripValue", 1, 1),
    ("بدل_تأكيد_قارب_نهري", "toggle_slow_river_boat_trip_confirm", "toggleSlowRiverBoatTripConfirm", 1, 1),
    ("باقي_قارب_نهري_بطاقة", "slow_river_boat_trip_balance_of", "slowRiverBoatTripBalanceOf", 1, 1),
    ("قيمة_عينات_أوراق_أشجار", "rainforest_tree_leaves_samples_value", "rainforestTreeLeavesSamplesValue", 1, 1),
    ("رتب_عينة_ورقة_شجرة", "sort_rainforest_tree_leaves_samples", "sortRainforestTreeLeavesSamples", 2, 3),
    ("باقي_عينات_أوراق_أشجار_لوحة", "rainforest_tree_leaves_samples_left_of", "rainforestTreeLeavesSamplesLeftOf", 1, 1),
    ("قيمة_صالة_تسلق_جدران", "indoor_wall_climbing_court_value", "indoorWallClimbingCourtValue", 1, 1),
    ("بدل_جاهزية_صالة_تسلق_جدران", "toggle_indoor_wall_climbing_court_ready", "toggleIndoorWallClimbingCourtReady", 1, 1),
    ("إجمالي_صالة_تسلق_جدران_بطاقة", "indoor_wall_climbing_court_total_of", "indoorWallClimbingCourtTotalOf", 1, 1),
    ("قيمة_عدة_تخييم_شاطئ_هادئ", "quiet_beach_camping_kit_value", "quietBeachCampingKitValue", 1, 1),
    ("جهز_غرض_تخييم_شاطئ", "prepare_quiet_beach_camping_item", "prepareQuietBeachCampingItem", 2, 3),
    ("ناقص_عدة_تخييم_شاطئ_هادئ_لوحة", "quiet_beach_camping_kit_missing_of", "quietBeachCampingKitMissingOf", 1, 1),
    ("قيمة_استوديو_تسجيل_كتب_صوتية", "children_audiobooks_recording_studio_value", "childrenAudiobooksRecordingStudioValue", 1, 1),
    ("بدل_تأكيد_استوديو_تسجيل_كتب_صوتية", "toggle_children_audiobooks_recording_studio_confirm", "toggleChildrenAudiobooksRecordingStudioConfirm", 1, 1),
    ("إجمالي_تسجيل_كتب_صوتية_بطاقة", "children_audiobooks_recording_studio_total_of", "childrenAudiobooksRecordingStudioTotalOf", 1, 1),
    ("قيمة_لوحة_مظلات_شاطئ", "seasonal_beach_umbrellas_check_value", "seasonalBeachUmbrellasCheckValue", 1, 1),
    ("بدل_تم_فحص_مظلة_شاطئ", "toggle_seasonal_beach_umbrellas_check_done", "toggleSeasonalBeachUmbrellasCheckDone", 2, 2),
    ("متأخرات_فحص_مظلات_شاطئ_لوحة", "seasonal_beach_umbrellas_check_overdue_of", "seasonalBeachUmbrellasCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_أدوات_ترميم_مخطوطات_أندلسية", "andalusian_manuscript_restoration_tools_total", "andalusianManuscriptRestorationToolsTotal", 1, 1),
    ("حصة_بند_أدوات_ترميم_مخطوطات_أندلسية", "andalusian_manuscript_restoration_tools_share", "andalusianManuscriptRestorationToolsShare", 2, 2),
    ("وصف_بند_أدوات_ترميم_مخطوطات_أندلسية", "andalusian_manuscript_restoration_tools_label", "andalusianManuscriptRestorationToolsLabel", 2, 2),
    ("فرق_قمم_جبال_الأطلس_العالية", "atlas_mountain_peaks_names_diff", "atlasMountainPeaksNamesDiff", 2, 2),
    ("نسبة_انحراف_قمة_الأطلس", "atlas_mountain_peaks_names_percent", "atlasMountainPeaksNamesPercent", 2, 2),
    ("اتجاه_انحراف_قمة_الأطلس", "atlas_mountain_peaks_names_direction", "atlasMountainPeaksNamesDirection", 2, 2),
    ("تغير_صفاء_سماء_مرصد_فلكي", "desert_observatory_sky_clarity_gain", "desertObservatorySkyClarityGain", 2, 2),
    ("مستوى_صفاء_سماء_مرصد_فلكي", "desert_observatory_sky_clarity_level", "desertObservatorySkyClarityLevel", 1, 1),
    ("متوسط_صفاء_سماء_مرصد_فلكي", "desert_observatory_sky_clarity_average", "desertObservatorySkyClarityAverage", 1, 1),
    ("مجموع_مبارزة_سيف_يوم", "sport_fencing_training_day_total", "sportFencingTrainingDayTotal", 2, 2),
    ("حصة_تمرين_مبارزة_سيف_رياضية", "sport_fencing_drill_share", "sportFencingDrillShare", 2, 2),
    ("حالة_مبارزة_سيف_يوم", "sport_fencing_training_day_state", "sportFencingTrainingDayState", 2, 2),
    ("عرض_معرض_ساعات_رملية_قيمة", "rare_hourglasses_gallery_facade_width_dp", "rareHourglassesGalleryFacadeWidthDp", 1, 1),
    ("استدارة_بطاقة_مهرجان_فوانيس_قيمة", "ramadan_lanterns_festival_card_radius_dp", "ramadanLanternsFestivalCardRadiusDp", 1, 1),
    ("حشوة_قائمة_مشغل_تطريز_يدوي_هادئ_قيمة", "quiet_hand_embroidery_workshop_list_padding_dp", "quietHandEmbroideryWorkshopListPaddingDp", 1, 1),
    ("حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة_قيمة", "small_steam_locomotive_control_panel_icon_size_dp", "smallSteamLocomotiveControlPanelIconSizeDp", 1, 1),
    ("نظف_رمز_مرشد_كهوف_جليدية_شمالية", "normalize_northern_ice_caves_guide_code", "normalizeNorthernIceCavesGuideCode", 1, 1),
    ("هل_رمز_مرشد_كهوف_جليدية_شمالية_شكلي", "is_valid_northern_ice_caves_guide_code", "isValidNorthernIceCavesGuideCode", 1, 1),
    ("رقم_رمز_مرشد_كهوف_جليدية_شمالية", "northern_ice_caves_guide_code_number", "northernIceCavesGuideCodeNumber", 1, 1),
    ("وصف_طول_عصا_قياس_ارتفاع_ثلج", "seasonal_snow_depth_pole_length_label", "seasonalSnowDepthPoleLengthLabel", 1, 1),
    ("باقي_عن_مرجع_عصا_قياس_ثلج", "seasonal_snow_depth_pole_length_left", "seasonalSnowDepthPoleLengthLeft", 1, 1),
    ("حصص_تعليم_زخرفة_خزف_أندلسي_باقية", "andalusian_ceramic_decoration_lessons_sessions_remaining", "andalusianCeramicDecorationLessonsSessionsLeft", 2, 2),
    ("سعر_حصة_زخرفة_خزف", "andalusian_ceramic_decoration_lessons_class_price", "andalusianCeramicDecorationLessonsSessionPrice", 2, 2),
    ("أغراض_مراقبة_طيور_مهاجرة_ناقصة", "migratory_bird_watching_items_missing", "migratory_bird_watchingItemsMissing", 1, 1),
    ("نسبة_تجهيز_عدة_مراقبة_طيور_مهاجرة", "migratory_bird_watching_kit_percent", "migratoryBirdWatchingKitPercent", 1, 1),
    ("إجمالي_استئجار_قاعة_حكواتي_تراثي_مسائي", "heritage_storyteller_evening_hall_total", "heritageStorytellerEveningHallTotal", 3, 3),
    ("نصيب_قاعة_حكواتي_تراثي", "heritage_storyteller_evening_hall_share", "heritageStorytellerEveningHallShare", 3, 3),
    ("رفوف_خرائط_جغرافية_مطوية_باقية", "folded_geographic_maps_shelves_left", "foldedGeographicMapsShelvesLeft", 1, 1),
    ("نسبة_ترتيب_رفوف_خرائط_جغرافية_مطوية", "folded_geographic_maps_shelves_percent", "foldedGeographicMapsShelvesPercent", 1, 1),
    ("ورش_تجليد_دفاتر_باقية", "handmade_leather_notebook_binding_left", "handmadeLeatherNotebookBindingLeft", 2, 2),
    ("سعر_ورشة_تجليد_دفاتر", "handmade_leather_notebook_binding_price", "handmadeLeatherNotebookBindingPrice", 2, 2),
    ("صناديق_بذور_خضار_ناقصة", "local_vegetable_seed_boxes_missing", "localVegetableSeedBoxesMissing", 1, 1),
    ("نسبة_توفر_صناديق_بذور_خضار", "local_vegetable_seed_boxes_stock_percent", "localVegetableSeedBoxesStockPercent", 1, 1),
    ("ورش_صباغة_أقمشة_قطنية_طبيعية_باقية", "natural_cotton_fabric_dyeing_workshops_left", "naturalCottonFabricDyeingWorkshopsLeft", 2, 2),
    ("سعر_ورشة_صباغة_قطن", "natural_cotton_fabric_dyeing_workshop_price", "naturalCottonFabricDyeingWorkshopPrice", 2, 2),
    ("أسماء_أنهار_آسيا_باقية", "asia_great_rivers_names_memorization_words_left", "asiaGreatRiversNamesMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أسماء_أنهار_آسيا_الكبرى", "asia_great_rivers_names_memorization_percent", "asiaGreatRiversNamesMemorizationPercent", 1, 1),
    ("إجمالي_قارب_نهري_سياحي", "slow_river_boat_trip_total", "slowRiverBoatTripTotal", 2, 2),
    ("باقي_حساب_قارب_نهري", "slow_river_boat_trip_balance", "slowRiverBoatTripBalance", 3, 3),
    ("عينات_أوراق_أشجار_باقية", "rainforest_tree_leaves_samples_left", "rainforestTreeLeavesSamplesLeft", 1, 1),
    ("نسبة_ترتيب_عينات_أوراق_أشجار_غابات", "rainforest_tree_leaves_samples_percent", "rainforestTreeLeavesSamplesPercent", 1, 1),
    ("إجمالي_صالة_تسلق_جدران_جلسات", "indoor_wall_climbing_court_total", "indoorWallClimbingCourtTotal", 4, 4),
    ("نصيب_متسلق_جدران", "indoor_wall_climbing_court_player_share", "indoorWallClimbingParticipantShare", 4, 4),
    ("أغراض_تخييم_شاطئ_ناقصة", "quiet_beach_camping_items_missing", "quietBeachCampingItemsMissing", 1, 1),
    ("نسبة_تجهيز_تخييم_شاطئ", "quiet_beach_camping_kit_percent", "quietBeachCampingKitPercent", 1, 1),
    ("إجمالي_حجز_تسجيل_كتب_صوتية", "children_audiobooks_recording_studio_total", "childrenAudiobooksRecordingStudioTotal", 3, 3),
    ("نصيب_استوديو_تسجيل_كتب_صوتية", "children_audiobooks_recording_studio_share", "childrenAudiobooksRecordingStudioShare", 3, 3),
    ("فحوص_مظلات_شاطئ_متأخرة", "seasonal_beach_umbrellas_checks_overdue", "seasonalBeachUmbrellasChecksOverdue", 1, 1),
    ("أقرب_فحص_مظلة_شاطئ", "seasonal_beach_umbrellas_check_next", "seasonalBeachUmbrellasCheckNext", 1, 1),
    ("مكونات_أندرويد_دي_واي", "android_dy_components", "androidDyComponents", 0, 0),
]
WAVE_DY_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_DY_ARITY[_ar] = (_lo, _hi, f"SahlWaveDY.{_java}")
    WAVE_DY_ARITY[_en] = (_lo, _hi, f"SahlWaveDY.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية", "andalusian_manuscript_restoration_tools_cost_chart", "andalusianManuscriptRestorationToolsCostChart"),
    ("رسم_هدف_حفظ_أسماء_قمم_جبال_الأطلس_العالية", "atlas_mountain_peaks_names_goal_chart", "atlasMountainPeaksNamesGoalChart"),
    ("رسم_مؤشر_صفاء_سماء_مرصد_فلكي_صحراوي", "desert_observatory_sky_clarity_chart", "desertObservatorySkyClarityChart"),
    ("رسم_ساعات_تمرين_مبارزة_سيف_رياضية", "sport_fencing_training_chart", "sportFencingTrainingChart"),
    ("منتقي_عرض_واجهة_معرض_ساعات_رملية_نادرة", "rare_hourglasses_gallery_facade_width_picker", "rareHourglassesGalleryFacadeWidthPicker"),
    ("منتقي_استدارة_بطاقة_مهرجان_فوانيس_رمضانية", "ramadan_lanterns_festival_card_radius_picker", "ramadanLanternsFestivalCardRadiusPicker"),
    ("منتقي_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ", "quiet_hand_embroidery_workshop_list_padding_picker", "quietHandEmbroideryWorkshopListPaddingPicker"),
    ("منتقي_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة", "small_steam_locomotive_control_panel_icon_size_picker", "smallSteamLocomotiveControlPanelIconSizePicker"),
    ("حقل_رمز_مرشد_كهوف_جليدية_شمالية", "northern_ice_caves_guide_code_input", "northernIceCavesGuideCodeInput"),
    ("حقل_طول_عصا_قياس_ارتفاع_ثلج", "seasonal_snow_depth_pole_length_input", "seasonalSnowDepthPoleLengthInput"),
    ("بطاقة_حصص_تعليم_زخرفة_خزف_أندلسي", "andalusian_ceramic_decoration_lessons_sessions_card", "andalusianCeramicDecorationLessonsCard"),
    ("لوحة_تجهيز_عدة_مراقبة_طيور_مهاجرة", "migratory_bird_watching_kit_board", "migratoryBirdWatchingKitBoard"),
    ("بطاقة_استئجار_قاعة_حكواتي_تراثي_مسائي", "heritage_storyteller_evening_hall_card", "heritageStorytellerEveningHallCard"),
    ("لوحة_تنظيم_رفوف_خرائط_جغرافية_مطوية", "folded_geographic_maps_shelves_board", "foldedGeographicMapsShelvesBoard"),
    ("بطاقة_ورش_تجليد_دفاتر_جلدية_يدوية", "handmade_leather_notebook_binding_workshops_card", "handmadeLeatherNotebookBindingCard"),
    ("لوحة_جرد_صناديق_بذور_خضار_بلدية", "local_vegetable_seed_boxes_board", "localVegetableSeedBoxesBoard"),
    ("بطاقة_ورش_صباغة_أقمشة_قطنية_طبيعية", "natural_cotton_fabric_dyeing_workshop_card", "naturalCottonFabricDyeingWorkshopCard"),
    ("لوحة_متابعة_حفظ_أسماء_أنهار_آسيا_الكبرى", "asia_great_rivers_names_memorization_board", "asiaGreatRiversNamesMemorizationBoard"),
    ("بطاقة_رحلة_قارب_نهري_بطيء", "slow_river_boat_trip_card", "slowRiverBoatTripCard"),
    ("لوحة_ترتيب_عينات_أوراق_أشجار_غابات", "rainforest_tree_leaves_samples_board", "rainforestTreeLeavesSamplesBoard"),
    ("بطاقة_حجز_صالة_تسلق_جدران_داخلية", "indoor_wall_climbing_court_card", "indoorWallClimbingCourtCard"),
    ("لوحة_تجهيز_عدة_تخييم_شاطئ_هادئ", "quiet_beach_camping_kit_board", "quietBeachCampingKitBoard"),
    ("بطاقة_حجز_استوديو_تسجيل_كتب_صوتية", "children_audiobooks_recording_studio_hall_card", "childrenAudiobooksRecordingStudioCard"),
    ("لوحة_فحص_مظلات_شاطئ_موسمية_ملونة", "seasonal_beach_umbrellas_check_board", "seasonalBeachUmbrellasCheckBoard"),
]
WAVE_DY_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_DY_CONTAINER[_ar] = f"SahlWaveDY.{_java}"
    WAVE_DY_CONTAINER[_en] = f"SahlWaveDY.{_java}"
ANDROID_DY_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_dy(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات DY."""
    list_checks = {
        "رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية": validate_andalusian_manuscript_restoration_tools,
        "andalusian_manuscript_restoration_tools_cost_chart": validate_andalusian_manuscript_restoration_tools,
        "رسم_هدف_حفظ_أسماء_قمم_جبال_الأطلس_العالية": validate_atlas_mountain_peaks_names,
        "atlas_mountain_peaks_names_goal_chart": validate_atlas_mountain_peaks_names,
        "رسم_مؤشر_صفاء_سماء_مرصد_فلكي_صحراوي": validate_desert_observatory_sky_clarity,
        "desert_observatory_sky_clarity_chart": validate_desert_observatory_sky_clarity,
        "رسم_ساعات_تمرين_مبارزة_سيف_رياضية": validate_sport_fencing_training,
        "sport_fencing_training_chart": validate_sport_fencing_training,
        "لوحة_تجهيز_عدة_مراقبة_طيور_مهاجرة": validate_migratory_bird_watching_kit,
        "migratory_bird_watching_kit_board": validate_migratory_bird_watching_kit,
        "لوحة_تنظيم_رفوف_خرائط_جغرافية_مطوية": validate_folded_geographic_maps_shelves,
        "folded_geographic_maps_shelves_board": validate_folded_geographic_maps_shelves,
        "لوحة_جرد_صناديق_بذور_خضار_بلدية": validate_local_vegetable_seed_boxes,
        "local_vegetable_seed_boxes_board": validate_local_vegetable_seed_boxes,
        "لوحة_متابعة_حفظ_أسماء_أنهار_آسيا_الكبرى": validate_asia_great_rivers_names_memorization,
        "asia_great_rivers_names_memorization_board": validate_asia_great_rivers_names_memorization,
        "لوحة_ترتيب_عينات_أوراق_أشجار_غابات": validate_rainforest_tree_leaves_samples,
        "rainforest_tree_leaves_samples_board": validate_rainforest_tree_leaves_samples,
        "لوحة_تجهيز_عدة_تخييم_شاطئ_هادئ": validate_quiet_beach_camping_kit,
        "quiet_beach_camping_kit_board": validate_quiet_beach_camping_kit,
        "لوحة_فحص_مظلات_شاطئ_موسمية_ملونة": validate_seasonal_beach_umbrellas_check,
        "seasonal_beach_umbrellas_check_board": validate_seasonal_beach_umbrellas_check,
    }
    option_checks = {
        "منتقي_عرض_واجهة_معرض_ساعات_رملية_نادرة": lambda v: rare_hourglasses_gallery_facade_width_dp(v) >= 0,
        "rare_hourglasses_gallery_facade_width_picker":
            lambda v: rare_hourglasses_gallery_facade_width_dp(v) >= 0,
        "منتقي_استدارة_بطاقة_مهرجان_فوانيس_رمضانية": lambda v: ramadan_lanterns_festival_card_radius_dp(v) >= 0,
        "ramadan_lanterns_festival_card_radius_picker": lambda v: ramadan_lanterns_festival_card_radius_dp(v) >= 0,
        "منتقي_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ": lambda v: quiet_hand_embroidery_workshop_list_padding_dp(v) >= 0,
        "quiet_hand_embroidery_workshop_list_padding_picker": lambda v: quiet_hand_embroidery_workshop_list_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة": lambda v: small_steam_locomotive_control_panel_icon_size_dp(v) >= 0,
        "small_steam_locomotive_control_panel_icon_size_picker": lambda v: small_steam_locomotive_control_panel_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_تعليم_زخرفة_خزف_أندلسي", "andalusian_ceramic_decoration_lessons_sessions_card"), 1,
         lambda v: v > 0, "حصص خط خشب الزيتون لازم تكون موجبة"),
        (("بطاقة_استئجار_قاعة_حكواتي_تراثي_مسائي", "heritage_storyteller_evening_hall_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار قاعة الحكواتي التراثي المسائي لازم 1..12"),
        (("بطاقة_ورش_تجليد_دفاتر_جلدية_يدوية", "handmade_leather_notebook_binding_workshops_card"), 1,
         lambda v: v > 0, "ورش صناعة زراعة الأعشاب لازم تكون موجبة"),
        (("بطاقة_ورش_صباغة_أقمشة_قطنية_طبيعية", "natural_cotton_fabric_dyeing_workshop_card"), 1,
         lambda v: v > 0, "ورش صباغة القطن لازم تكون موجبة"),
        (("بطاقة_رحلة_قارب_نهري_بطيء", "slow_river_boat_trip_card"), 1,
         lambda v: 1 <= v <= 30, "ركاب رحلة عبارة الجزر المرجانية لازم 1..30"),
        (("بطاقة_حجز_صالة_تسلق_جدران_داخلية", "indoor_wall_climbing_court_card"), 1,
         lambda v: 1 <= v <= 40, "مشاركو صالة تسلق جدران داخلية خارجي لازم 1..40"),
        (("بطاقة_حجز_استوديو_تسجيل_كتب_صوتية", "children_audiobooks_recording_studio_hall_card"), 1,
         lambda v: 1 <= v <= 8, "ساعات حجز استوديو تسجيل الكتب الصوتية لازم 1..8"),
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
                if name in ("حقل_رمز_مرشد_كهوف_جليدية_شمالية",
                            "northern_ice_caves_guide_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_northern_ice_caves_guide(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_مرشد_كهوف_جليدية_شمالية رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_عصا_قياس_ارتفاع_ثلج",
                            "seasonal_snow_depth_pole_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول عصا قياس ارتفاع الثلج اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_dy_builtins(out=None, call_value=None):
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
     b_files_top) = chart("رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية",
                        validate_andalusian_manuscript_restoration_tools, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_حفظ_أسماء_قمم_جبال_الأطلس_العالية",
                          validate_atlas_mountain_peaks_names, "فرق")
    (b_air, b_calm_index_value, b_air_update,
     b_calm_index_top) = chart("رسم_مؤشر_صفاء_سماء_مرصد_فلكي_صحراوي",
                         validate_desert_observatory_sky_clarity, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_تمرين_مبارزة_سيف_رياضية",
                           validate_sport_fencing_training, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_واجهة_معرض_ساعات_رملية_نادرة",
                                   RARE_HOURGLASSES_GALLERY_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_بطاقة_مهرجان_فوانيس_رمضانية",
                                 RAMADAN_LANTERNS_FESTIVAL_CARD_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ", QUIET_HAND_EMBROIDERY_WORKSHOP_LIST_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة",
                                SMALL_STEAM_LOCOMOTIVE_PANEL_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_pigeon(a, line):
        arity(a, 1, 3, "حقل_رمز_مرشد_كهوف_جليدية_شمالية", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_northern_ice_caves_guide(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مرشد الكهوف الجليدية الشمالية لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_مرشد_كهوف_جليدية_شمالية: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_مرشد_كهوف_جليدية_شمالية", title=title,
                      value=value, __cb=cb)

    def b_pigeon_set(a, line):
        arity(a, 2, 2, "عين_رمز_مرشد_كهوف_جليدية_شمالية", line)
        h = as_handle(a[0], ("حقل_رمز_مرشد_كهوف_جليدية_شمالية",),
                      "عين_رمز_مرشد_كهوف_جليدية_شمالية", line)
        raw = _text(a[1])
        value = normalize_northern_ice_caves_guide(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مرشد الكهوف الجليدية الشمالية لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_length(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول عصا قياس ارتفاع الثلج لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول عصا قياس ارتفاع الثلج اليدوي لازم 80..200", line)
        return _norm(v)

    def _length_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": seasonal_snow_depth_pole_length_label(v),
                "باقي": seasonal_snow_depth_pole_length_left(v), "مدخلة": True}

    def b_tall_date_harvest_ladder(a, line):
        arity(a, 1, 3, "حقل_طول_عصا_قياس_ارتفاع_ثلج", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_length(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_عصا_قياس_ارتفاع_ثلج: {title} = "
             f"{_length_dict(v)['وصف']}]")
        return handle("حقل_طول_عصا_قياس_ارتفاع_ثلج", title=title,
                      value=v, __cb=cb)

    def b_tall_date_harvest_ladder_value(a, line):
        arity(a, 1, 1, "قيمة_طول_عصا_قياس_ثلج", line)
        h = as_handle(a[0], ("حقل_طول_عصا_قياس_ارتفاع_ثلج",),
                      "قيمة_طول_عصا_قياس_ثلج", line)
        return _length_dict(h["value"])

    def b_tall_date_harvest_ladder_set(a, line):
        arity(a, 2, 2, "عين_طول_عصا_قياس_ثلج", line)
        h = as_handle(a[0], ("حقل_طول_عصا_قياس_ارتفاع_ثلج",),
                      "عين_طول_عصا_قياس_ثلج", line)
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
        "لوحة_تجهيز_عدة_مراقبة_طيور_مهاجرة", validate_migratory_bird_watching_kit, migratory_bird_watching_kit_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_رفوف_خرائط_جغرافية_مطوية", validate_folded_geographic_maps_shelves, folded_geographic_maps_records_left)
    (b_oilpaint, b_local_vegetable_seed_boxes_value, b_oilpaint_metric) = board(
        "لوحة_جرد_صناديق_بذور_خضار_بلدية", validate_local_vegetable_seed_boxes, local_vegetable_seed_boxes_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أسماء_أنهار_آسيا_الكبرى", validate_asia_great_rivers_names_memorization, asia_great_rivers_names_memorization_left)
    (b_coins, b_coins_value, b_coins_metric) = board(
        "لوحة_ترتيب_عينات_أوراق_أشجار_غابات", validate_rainforest_tree_leaves_samples, rainforest_tree_leaves_samples_left)
    (b_cave, b_quiet_beach_camping_kit_value, b_cave_metric) = board(
        "لوحة_تجهيز_عدة_تخييم_شاطئ_هادئ", validate_quiet_beach_camping_kit, quiet_beach_camping_kit_missing)
    (b_solar_pump, b_solar_pump_value, b_solar_pump_metric) = board(
        "لوحة_فحص_مظلات_شاطئ_موسمية_ملونة", validate_seasonal_beach_umbrellas_check,
        seasonal_beach_umbrellas_check_overdue)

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
        if kind == "بطاقة_حصص_تعليم_زخرفة_خزف_أندلسي":
            need(_num(s["حصص"]) > 0,
                 "حصص خط خشب الزيتون لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص خط خشب الزيتون المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص خط خشب الزيتون ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_قاعة_حكواتي_تراثي_مسائي":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار قاعة الحكواتي التراثي المسائي لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض القاعة حكواتي تراثي مسائي وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_تجليد_دفاتر_جلدية_يدوية":
            need(_num(s["حصص"]) > 0,
                 "ورش صناعة زراعة الأعشاب لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش صناعة زراعة الأعشاب المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش صناعة زراعة الأعشاب ماينفعش سالباً")
        elif kind == "بطاقة_ورش_صباغة_أقمشة_قطنية_طبيعية":
            need(_num(s["حصص"]) > 0,
                 "ورش صباغة القطن لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش صباغة القطن المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش صباغة القطن ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_قارب_نهري_بطيء":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "ركاب رحلة عبارة الجزر المرجانية لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة القارب الجبلي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= slow_river_boat_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة القارب الجبلي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_صالة_تسلق_جدران_داخلية":
            need(1 <= _num(s["مشاركون"]) <= 40,
                 "مشاركو صالة تسلق جدران داخلية خارجي لازم 1..40")
            need(_num(s["سعر_مشارك"]) >= 0
                 and _num(s["جلسات"]) >= 0
                 and _num(s["سعر_جلسة"]) >= 0,
                 "أسعار صالة تسلق جدران داخلية خارجي وجلساتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_استوديو_تسجيل_كتب_صوتية":
            need(1 <= _num(s["ساعات"]) <= 8,
                 "ساعات حجز استوديو تسجيل الكتب الصوتية لازم 1..8")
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

    (b_violin, b_andalusian_ceramic_decoration_lessons_sessions_value, b_violin_act,
     b_violin_metric) = card(
        "بطاقة_حصص_تعليم_زخرفة_خزف_أندلسي",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": andalusian_ceramic_decoration_lessons_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": andalusian_ceramic_decoration_lessons_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: andalusian_ceramic_decoration_lessons_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_cogRailway, b_cogRailway_value, b_cogRailway_act,
     b_cogRailway_metric) = card(
        "بطاقة_استئجار_قاعة_حكواتي_تراثي_مسائي",
        ["ساعات", "سعر_ساعة", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": heritage_storyteller_evening_total(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "نصيب_استوديو": heritage_storyteller_evening_share(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: heritage_storyteller_evening_total(s["ساعات"], s["سعر_ساعة"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_تجليد_دفاتر_جلدية_يدوية",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": handmade_leather_notebook_binding_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": handmade_leather_notebook_binding_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: handmade_leather_notebook_binding_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_coffee, b_coffee_value, b_coffee_act,
     b_coffee_metric) = card(
        "بطاقة_ورش_صباغة_أقمشة_قطنية_طبيعية",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": natural_cotton_fabric_dyeing_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_صباغة_قطن": natural_cotton_fabric_dyeing_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: natural_cotton_fabric_dyeing_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_قارب_نهري_بطيء",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": slow_river_boat_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": slow_river_boat_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       slow_river_boat_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: slow_river_boat_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_badminton, b_badminton_value, b_badminton_act,
     b_badminton_metric) = card(
        "بطاقة_حجز_صالة_تسلق_جدران_داخلية",
        ["مشاركون", "سعر_مشارك", "جلسات", "سعر_جلسة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مشاركون": int(_num(s["مشاركون"])),
                   "جلسات": int(_num(s["جلسات"])),
                   "إجمالي": indoor_wall_climbing_court_total(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "نصيب_مشارك": indoor_wall_climbing_court_share(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: indoor_wall_climbing_court_total(s["مشاركون"], s["سعر_مشارك"],
                              s["جلسات"], s["سعر_جلسة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_children_audiobooks_recording_studio_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_استوديو_تسجيل_كتب_صوتية",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": children_audiobooks_recording_studio_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_صالة": children_audiobooks_recording_studio_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: children_audiobooks_recording_studio_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_أدوات_ترميم_مخطوطات_أندلسية"),
        (b_goal, "رسم_هدف_حفظ_أسماء_قمم_جبال_الأطلس_العالية"),
        (b_air, "رسم_مؤشر_صفاء_سماء_مرصد_فلكي_صحراوي"),
        (b_power, "رسم_ساعات_تمرين_مبارزة_سيف_رياضية"),
        (b_grid, "منتقي_عرض_واجهة_معرض_ساعات_رملية_نادرة"),
        (b_badge, "منتقي_استدارة_بطاقة_مهرجان_فوانيس_رمضانية"),
        (b_header, "منتقي_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ"),
        (b_playing, "منتقي_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة"),
        (b_pigeon, "حقل_رمز_مرشد_كهوف_جليدية_شمالية"),
        (b_tall_date_harvest_ladder, "حقل_طول_عصا_قياس_ارتفاع_ثلج"),
        (b_violin, "بطاقة_حصص_تعليم_زخرفة_خزف_أندلسي"),
        (b_tripbag, "لوحة_تجهيز_عدة_مراقبة_طيور_مهاجرة"),
        (b_cogRailway, "بطاقة_استئجار_قاعة_حكواتي_تراثي_مسائي"),
        (b_drawers, "لوحة_تنظيم_رفوف_خرائط_جغرافية_مطوية"),
        (b_pool, "بطاقة_ورش_تجليد_دفاتر_جلدية_يدوية"),
        (b_oilpaint, "لوحة_جرد_صناديق_بذور_خضار_بلدية"),
        (b_coffee, "بطاقة_ورش_صباغة_أقمشة_قطنية_طبيعية"),
        (b_proverb, "لوحة_متابعة_حفظ_أسماء_أنهار_آسيا_الكبرى"),
        (b_hallcard, "بطاقة_رحلة_قارب_نهري_بطيء"),
        (b_coins, "لوحة_ترتيب_عينات_أوراق_أشجار_غابات"),
        (b_badminton, "بطاقة_حجز_صالة_تسلق_جدران_داخلية"),
        (b_cave, "لوحة_تجهيز_عدة_تخييم_شاطئ_هادئ"),
        (b_studio, "بطاقة_حجز_استوديو_تسجيل_كتب_صوتية"),
        (b_solar_pump, "لوحة_فحص_مظلات_شاطئ_موسمية_ملونة"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_أدوات_ترميم_مخطوطات_أندلسية": b_files_value,
        "حدث_ميزانية_أدوات_ترميم_مخطوطات_أندلسية": b_files_update,
        "أكبر_بند_أدوات_ترميم_مخطوطات_أندلسية": b_files_top,
        "قيمة_هدف_قمم_جبال_الأطلس_العالية": b_goal_value,
        "حدث_هدف_قمم_جبال_الأطلس_العالية": b_goal_update,
        "أكبر_فرق_قمة_الأطلس": b_goal_top,
        "قيمة_صفاء_سماء_مرصد_فلكي": b_calm_index_value,
        "حدث_صفاء_سماء_مرصد_فلكي": b_air_update,
        "أعلى_صفاء_سماء_مرصد_فلكي": b_calm_index_top,
        "قيمة_مبارزة_سيف_يوم": b_power_value,
        "حدث_مبارزة_سيف": b_power_update,
        "أعلى_مبارزة_سيف_يوم": b_power_top,
        "قيمة_عرض_معرض_ساعات_رملية": b_grid_value,
        "عين_عرض_معرض_ساعات_رملية": b_grid_set,
        "عرض_معرض_ساعات_رملية_منتقي": derived(b_grid_value,
                                     rare_hourglasses_gallery_facade_width_dp),
        "قيمة_استدارة_بطاقة_مهرجان_فوانيس": b_badge_value,
        "عين_استدارة_بطاقة_مهرجان_فوانيس": b_badge_set,
        "استدارة_بطاقة_مهرجان_فوانيس_منتقي": derived(b_badge_value, ramadan_lanterns_festival_card_radius_dp),
        "قيمة_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ": b_header_value,
        "عين_حشوة_قائمة_مشغل_تطريز_يدوي_هادئ": b_header_set,
        "حشوة_قائمة_مشغل_تطريز_يدوي_هادئ_منتقي": derived(b_header_value, quiet_hand_embroidery_workshop_list_padding_dp),
        "قيمة_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة": b_playing_value,
        "عين_حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة": b_playing_set,
        "حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة_منتقي": derived(b_playing_value, small_steam_locomotive_control_panel_icon_size_dp),
        "قيمة_رمز_مرشد_كهوف_جليدية_شمالية": lambda a, line: as_handle(
            a[0], ("حقل_رمز_مرشد_كهوف_جليدية_شمالية",), "قيمة_رمز_مرشد_كهوف_جليدية_شمالية",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_مرشد_كهوف_جليدية_شمالية",
                                        line) else None,
        "عين_رمز_مرشد_كهوف_جليدية_شمالية": b_pigeon_set,
        "هل_رمز_مرشد_كهوف_جليدية_شمالية_صحيح": lambda a, line: is_valid_northern_ice_caves_guide(
            as_handle(a[0], ("حقل_رمز_مرشد_كهوف_جليدية_شمالية",),
                      "هل_رمز_مرشد_كهوف_جليدية_شمالية_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_مرشد_كهوف_جليدية_شمالية_صحيح", line) else None,
        "قيمة_طول_عصا_قياس_ثلج": b_tall_date_harvest_ladder_value,
        "عين_طول_عصا_قياس_ثلج": b_tall_date_harvest_ladder_set,
        "وصف_طول_عصا_قياس_ثلج_حقل": lambda a, line:
            b_tall_date_harvest_ladder_value(a, line)["وصف"],
        "قيمة_حصص_تعليم_زخرفة_خزف_أندلسي": b_andalusian_ceramic_decoration_lessons_sessions_value,
        "احضر_حصة_زخرفة_خزف": b_violin_act,
        "باقي_زخرفة_خزف_بطاقة": b_violin_metric,
        "قيمة_عدة_مراقبة_طيور_مهاجرة": b_tripbag_value,
        "جهز_غرض_مراقبة_طيور_مهاجرة": add_amount(
            "لوحة_تجهيز_عدة_مراقبة_طيور_مهاجرة", validate_migratory_bird_watching_kit,
            "جاهز", "عدد", "جهز_غرض_مراقبة_طيور_مهاجرة"),
        "ناقص_عدة_مراقبة_طيور_لوحة": b_tripbag_metric,
        "قيمة_قاعة_حكواتي_تراثي_مسائي": b_cogRailway_value,
        "بدل_جاهزية_قاعة_حكواتي_تراثي": b_cogRailway_act,
        "إجمالي_قاعة_حكواتي_تراثي_بطاقة": b_cogRailway_metric,
        "قيمة_رفوف_خرائط_جغرافية_مطوية": b_drawers_value,
        "رتب_رف_خرائط_جغرافية_مطوية": add_amount(
            "لوحة_تنظيم_رفوف_خرائط_جغرافية_مطوية", validate_folded_geographic_maps_shelves,
            "مرتبة", "رفوف", "رتب_رف_خرائط_جغرافية_مطوية"),
        "باقي_رفوف_خرائط_جغرافية_مطوية_لوحة": b_drawers_metric,
        "قيمة_ورش_تجليد_دفاتر": b_pool_value,
        "احضر_ورشة_تجليد_دفاتر": b_pool_act,
        "باقي_ورش_تجليد_دفاتر_بطاقة": b_pool_metric,
        "قيمة_صناديق_بذور_خضار": b_local_vegetable_seed_boxes_value,
        "وفر_صندوق_بذور_خضار": add_amount(
            "لوحة_جرد_صناديق_بذور_خضار_بلدية", validate_local_vegetable_seed_boxes,
            "متوفر", "عدد", "وفر_صندوق_بذور_خضار"),
        "ناقص_صناديق_بذور_خضار_لوحة": b_oilpaint_metric,
        "قيمة_ورش_صباغة_أقمشة_قطنية_طبيعية": b_coffee_value,
        "احضر_ورشة_صباغة_قطن": b_coffee_act,
        "باقي_ورش_صباغة_أقمشة_قطنية_طبيعية_بطاقة": b_coffee_metric,
        "قيمة_حفظ_أسماء_أنهار_آسيا_الكبرى": b_proverb_value,
        "تقدم_اسم_نهر_آسيوي": add_amount(
            "لوحة_متابعة_حفظ_أسماء_أنهار_آسيا_الكبرى", validate_asia_great_rivers_names_memorization,
            "حفظت", "أسماء", "تقدم_اسم_نهر_آسيوي"),
        "باقي_أسماء_أنهار_آسيا_لوحة": b_proverb_metric,
        "قيمة_قارب_نهري": b_hallcard_value,
        "بدل_تأكيد_قارب_نهري": b_hallcard_act,
        "باقي_قارب_نهري_بطاقة": b_hallcard_metric,
        "قيمة_عينات_أوراق_أشجار": b_coins_value,
        "رتب_عينة_ورقة_شجرة": add_amount(
            "لوحة_ترتيب_عينات_أوراق_أشجار_غابات", validate_rainforest_tree_leaves_samples,
            "مرتبة", "عينات", "رتب_عينة_ورقة_شجرة"),
        "باقي_عينات_أوراق_أشجار_لوحة": b_coins_metric,
        "قيمة_صالة_تسلق_جدران": b_badminton_value,
        "بدل_جاهزية_صالة_تسلق_جدران": b_badminton_act,
        "إجمالي_صالة_تسلق_جدران_بطاقة": b_badminton_metric,
        "قيمة_عدة_تخييم_شاطئ_هادئ": b_quiet_beach_camping_kit_value,
        "جهز_غرض_تخييم_شاطئ": add_amount(
            "لوحة_تجهيز_عدة_تخييم_شاطئ_هادئ", validate_quiet_beach_camping_kit,
            "جاهز", "عدد", "جهز_غرض_تخييم_شاطئ"),
        "ناقص_عدة_تخييم_شاطئ_هادئ_لوحة": b_cave_metric,
        "قيمة_استوديو_تسجيل_كتب_صوتية": b_children_audiobooks_recording_studio_value,
        "بدل_تأكيد_استوديو_تسجيل_كتب_صوتية": b_studio_act,
        "إجمالي_تسجيل_كتب_صوتية_بطاقة": b_studio_metric,
        "قيمة_لوحة_مظلات_شاطئ": b_solar_pump_value,
        "بدل_تم_فحص_مظلة_شاطئ": toggle_done(
            "لوحة_فحص_مظلات_شاطئ_موسمية_ملونة", validate_seasonal_beach_umbrellas_check, True),
        "متأخرات_فحص_مظلات_شاطئ_لوحة": b_solar_pump_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_أدوات_ترميم_مخطوطات_أندلسية", andalusian_manuscript_restoration_tools_total, 1),
        ("حصة_بند_أدوات_ترميم_مخطوطات_أندلسية", andalusian_manuscript_restoration_tools_share, 2),
        ("وصف_بند_أدوات_ترميم_مخطوطات_أندلسية", andalusian_manuscript_restoration_tools_label, 2),
        ("فرق_قمم_جبال_الأطلس_العالية", atlas_mountain_peaks_names_diff, 2),
        ("نسبة_انحراف_قمة_الأطلس", atlas_mountain_peaks_names_percent, 2),
        ("اتجاه_انحراف_قمة_الأطلس", atlas_mountain_peaks_names_direction, 2),
        ("تغير_صفاء_سماء_مرصد_فلكي", desert_observatory_sky_clarity_gain, 2),
        ("مستوى_صفاء_سماء_مرصد_فلكي", desert_observatory_sky_clarity_level, 1),
        ("متوسط_صفاء_سماء_مرصد_فلكي", desert_observatory_sky_clarity_average, 1),
        ("مجموع_مبارزة_سيف_يوم", sport_fencing_training_day_total, 2),
        ("حصة_تمرين_مبارزة_سيف_رياضية", sport_fencing_drill_share, 2),
        ("حالة_مبارزة_سيف_يوم", sport_fencing_training_day_state, 2),
        ("عرض_معرض_ساعات_رملية_قيمة", rare_hourglasses_gallery_facade_width_dp, 1),
        ("استدارة_بطاقة_مهرجان_فوانيس_قيمة", ramadan_lanterns_festival_card_radius_dp, 1),
        ("حشوة_قائمة_مشغل_تطريز_يدوي_هادئ_قيمة", quiet_hand_embroidery_workshop_list_padding_dp, 1),
        ("حجم_أيقونة_لوحة_تحكم_قاطرة_بخارية_صغيرة_قيمة", small_steam_locomotive_control_panel_icon_size_dp, 1),
        ("نظف_رمز_مرشد_كهوف_جليدية_شمالية", normalize_northern_ice_caves_guide, 1),
        ("هل_رمز_مرشد_كهوف_جليدية_شمالية_شكلي", is_valid_northern_ice_caves_guide, 1),
        ("رقم_رمز_مرشد_كهوف_جليدية_شمالية", northern_ice_caves_guide_number, 1),
        ("وصف_طول_عصا_قياس_ارتفاع_ثلج", seasonal_snow_depth_pole_length_label, 1),
        ("باقي_عن_مرجع_عصا_قياس_ثلج", seasonal_snow_depth_pole_length_left, 1),
        ("حصص_تعليم_زخرفة_خزف_أندلسي_باقية", andalusian_ceramic_decoration_lessons_left, 2),
        ("سعر_حصة_زخرفة_خزف", andalusian_ceramic_decoration_lessons_price, 2),
        ("أغراض_مراقبة_طيور_مهاجرة_ناقصة", migratory_bird_watching_kit_missing, 1),
        ("نسبة_تجهيز_عدة_مراقبة_طيور_مهاجرة", migratory_bird_watching_kit_percent_calc, 1),
        ("إجمالي_استئجار_قاعة_حكواتي_تراثي_مسائي", heritage_storyteller_evening_total, 3),
        ("نصيب_قاعة_حكواتي_تراثي", heritage_storyteller_evening_share, 3),
        ("رفوف_خرائط_جغرافية_مطوية_باقية", folded_geographic_maps_records_left, 1),
        ("نسبة_ترتيب_رفوف_خرائط_جغرافية_مطوية", folded_geographic_maps_records_percent, 1),
        ("ورش_تجليد_دفاتر_باقية", handmade_leather_notebook_binding_left, 2),
        ("سعر_ورشة_تجليد_دفاتر", handmade_leather_notebook_binding_price, 2),
        ("صناديق_بذور_خضار_ناقصة", local_vegetable_seed_boxes_missing, 1),
        ("نسبة_توفر_صناديق_بذور_خضار", local_vegetable_seed_boxes_percent, 1),
        ("ورش_صباغة_أقمشة_قطنية_طبيعية_باقية", natural_cotton_fabric_dyeing_left, 2),
        ("سعر_ورشة_صباغة_قطن", natural_cotton_fabric_dyeing_price, 2),
        ("أسماء_أنهار_آسيا_باقية", asia_great_rivers_names_memorization_left, 1),
        ("نسبة_حفظ_أسماء_أنهار_آسيا_الكبرى", asia_great_rivers_names_memorization_percent, 1),
        ("إجمالي_قارب_نهري_سياحي", slow_river_boat_trip_total, 2),
        ("باقي_حساب_قارب_نهري", slow_river_boat_trip_balance, 3),
        ("عينات_أوراق_أشجار_باقية", rainforest_tree_leaves_samples_left, 1),
        ("نسبة_ترتيب_عينات_أوراق_أشجار_غابات", rainforest_tree_leaves_samples_percent, 1),
        ("إجمالي_صالة_تسلق_جدران_جلسات", indoor_wall_climbing_court_total, 4),
        ("نصيب_متسلق_جدران", indoor_wall_climbing_court_share, 4),
        ("أغراض_تخييم_شاطئ_ناقصة", quiet_beach_camping_kit_missing, 1),
        ("نسبة_تجهيز_تخييم_شاطئ", quiet_beach_camping_kit_percent, 1),
        ("إجمالي_حجز_تسجيل_كتب_صوتية", children_audiobooks_recording_studio_total, 3),
        ("نصيب_استوديو_تسجيل_كتب_صوتية", children_audiobooks_recording_studio_share, 3),
        ("فحوص_مظلات_شاطئ_متأخرة", seasonal_beach_umbrellas_check_overdue, 1),
        ("أقرب_فحص_مظلة_شاطئ", seasonal_beach_umbrellas_check_next, 1),
        ("مكونات_أندرويد_دي_واي",
         lambda: list(ANDROID_DY_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
