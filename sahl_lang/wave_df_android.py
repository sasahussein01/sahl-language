"""موجة DF — أندرويد وتصميم: ميزانية أصباغ زجاج معشق حرفية بحصة
وتراكمي وهدف حفظ أسماء نجوم ملاحة سماوية محفوظة بفرق ونسبة انحراف ومؤشر
نقاء هواء غابات صنوبر جبلية بمستوى وتغير عن أول جلسة وساعات تمرين_تسلق
وتمرين_قوة (Canvas)، منتقيات عرض رف معرض ساعات جيب أثرية واستدارة
بطاقة دعوة معرض نحت خشبي وحشوة صف جدول تمرين جمباز فني وحجم أيقونة شريط تحرير بودكاست وثائقي، حقلا
رمز فني معايرة محطات رصد زلزالي شكلي وطول عصا مشي جبلي قابلة للطي، وبطاقات ولوحات
زجاجية (خط ديواني/عدة رصد طيور مهاجرة موسمية/قاعة تدريب رقص فلكلوري/أدراج أزرار صدفية/صناعة سلال خوص يدوية/عبوات عطر ياسمين تقليدي/تجفيف أعشاب عطرية/حفظ أسماء جبال الأطلس/منطاد حراري سياحي/
صفحات ألبوم طوابع نادرة/بادل/عدة استكشاف وديان صخرية/دبلجة أفلام وثائقية/أجهزة صنع ضباب
منزلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveDF.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات والعصي حالة وردود من بيانات معطاة، مش حصص
خط ديواني ولا ورش صناعة سلال خوص يدوية ولا تأجير قاعة تدريب رقص فلكلوري أو منطاد حراري سياحي ولا حجز
بادل أو دبلجة أفلام وثائقية ولا ورش تجفيف أعشاب ولا فحص أجهزة صنع ضباب
حقيقي، ومؤشر النقاء وساعات تمرين التسلق وتمرين القوة أرقام معطاة
مش قياس نقاء فعلي ولا تتبع تدريب. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز فني معايرة محطات الرصد الزلزالي تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول عصا المشي الجبلي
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

__all__ = ["WAVE_DF_ARITY", "WAVE_DF_CONTAINER", "check_wave_df",
           "make_wave_df_builtins", "stained_glass_pigment_budget_total",
           "stained_glass_pigment_budget_share", "stained_glass_pigment_budget_label", "celestial_star_names_diff",
           "celestial_star_names_percent", "celestial_star_names_direction", "pine_forest_air_purity_gain",
           "pine_forest_air_purity_level", "pine_forest_air_purity_average",
           "indoor_climbing_training_day_total", "climbing_training_share", "indoor_climbing_training_day_state",
           "pocket_watch_shelf_width_dp", "wood_sculpture_exhibition_invitation_radius_dp",
           "artistic_gymnastics_schedule_row_padding_dp", "documentary_podcast_toolbar_icon_size_dp", "normalize_seismic_station_calibration_technician",
           "is_valid_seismic_station_calibration_technician", "seismic_station_calibration_technician_number", "folding_trekking_pole_length_label",
           "folding_trekking_pole_length_left", "diwani_calligraphy_lessons_left", "diwani_calligraphy_lessons_price",
           "migratory_birdwatching_kit_missing", "migratory_birdwatching_kit_percent_calc", "folk_dance_training_total",
           "folk_dance_training_share", "pearl_buttons_left", "pearl_buttons_percent",
           "palm_frond_basketry_left", "palm_frond_basketry_price",
           "jasmine_perfume_bottles_missing", "jasmine_perfume_bottles_percent", "aromatic_herb_drying_left",
           "aromatic_herb_drying_price", "atlas_mountains_names_memorization_left", "atlas_mountains_names_memorization_percent",
           "thermal_balloon_tour_trip_total", "thermal_balloon_tour_trip_balance", "rare_stamp_album_pages_left",
           "rare_stamp_album_pages_percent", "indoor_padel_court_total", "indoor_padel_court_share",
           "rocky_canyon_exploration_kit_missing", "rocky_canyon_exploration_kit_percent", "documentary_dubbing_studio_total", "documentary_dubbing_studio_share", "home_mist_maker_check_overdue", "home_mist_maker_check_next",
           "validate_stained_glass_pigment_budget", "validate_celestial_star_names",
           "validate_pine_forest_air_purity", "validate_indoor_climbing_training",
           "validate_migratory_birdwatching_kit", "validate_pearl_button_drawers",
           "validate_jasmine_perfume_bottles", "validate_atlas_mountains_names_memorization",
           "validate_rare_stamp_album_pages", "validate_rocky_canyon_exploration_kit",
           "validate_home_mist_maker_check", "ANDROID_DF_COMPONENTS",
           "POCKET_WATCH_SHELF_WIDTHS", "WOOD_SCULPTURE_EXHIBITION_INVITATION_RADII",
           "ARTISTIC_GYMNASTICS_SCHEDULE_ROW_PADDINGS", "DOCUMENTARY_PODCAST_TOOLBAR_ICON_SIZES"]

POCKET_WATCH_SHELF_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("واسعة", 400)]
WOOD_SCULPTURE_EXHIBITION_INVITATION_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
ARTISTIC_GYMNASTICS_SCHEDULE_ROW_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("واسعة", 24)]
DOCUMENTARY_PODCAST_TOOLBAR_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def stained_glass_pigment_budget_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def stained_glass_pigment_budget_share(count, total):
    """حصة بند أدوات أصباغ_الزجاج_المعشق_الحرفية بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def stained_glass_pigment_budget_label(count, total):
    share = stained_glass_pigment_budget_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def celestial_star_names_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def celestial_star_names_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def celestial_star_names_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def pine_forest_air_purity_gain(first, current):
    """تحسن مؤشر النقاء عن أول فجر بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def pine_forest_air_purity_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def pine_forest_air_purity_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def indoor_climbing_training_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def climbing_training_share(playing, notation):
    total = indoor_climbing_training_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def indoor_climbing_training_day_state(playing, notation):
    total = indoor_climbing_training_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def pocket_watch_shelf_width_dp(name):
    return _table(POCKET_WATCH_SHELF_WIDTHS, name)


def wood_sculpture_exhibition_invitation_radius_dp(name):
    return _table(WOOD_SCULPTURE_EXHIBITION_INVITATION_RADII, name)


def artistic_gymnastics_schedule_row_padding_dp(name):
    return _table(ARTISTIC_GYMNASTICS_SCHEDULE_ROW_PADDINGS, name)


def documentary_podcast_toolbar_icon_size_dp(name):
    return _table(DOCUMENTARY_PODCAST_TOOLBAR_ICON_SIZES, name)


def normalize_seismic_station_calibration_technician(value):
    """رمز فني محطات رصد زلزالي شكلي ABC123؛ مش عضوية ولا تحقق من جهة."""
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


def is_valid_seismic_station_calibration_technician(value):
    return normalize_seismic_station_calibration_technician(value) != ""


def seismic_station_calibration_technician_number(value):
    code = normalize_seismic_station_calibration_technician(value)
    return int(code[3:]) if code else -1


def folding_trekking_pole_length_label(centimeters):
    """وصف طول عصا مشي جبلي مدخل يدوياً بالسنتيمتر؛ قياس يدوي بس."""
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


def folding_trekking_pole_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def diwani_calligraphy_lessons_left(total, attended):
    return _session_left(total, attended)


def diwani_calligraphy_lessons_price(total_price, total):
    return _session_price(total_price, total)


def folk_dance_training_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def folk_dance_training_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(folk_dance_training_total(amount, price_per_hour, kits)
                   / _num(kits))


def palm_frond_basketry_left(total, attended):
    return _session_left(total, attended)


def palm_frond_basketry_price(total_price, total):
    return _session_price(total_price, total)


def aromatic_herb_drying_left(total, used):
    return _session_left(total, used)


def aromatic_herb_drying_price(total_price, total):
    return _session_price(total_price, total)


def thermal_balloon_tour_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def thermal_balloon_tour_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, thermal_balloon_tour_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def indoor_padel_court_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def indoor_padel_court_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(indoor_padel_court_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def documentary_dubbing_studio_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def documentary_dubbing_studio_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(documentary_dubbing_studio_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def migratory_birdwatching_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def migratory_birdwatching_kit_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def pearl_buttons_left(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[0]


def pearl_buttons_percent(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[1]


def jasmine_perfume_bottles_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def jasmine_perfume_bottles_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def atlas_mountains_names_memorization_left(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[0]


def atlas_mountains_names_memorization_percent(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[1]


def rare_stamp_album_pages_left(items):
    return _left_percent(items, "بطاقات", "مرتبة", "coins", "sorted")[0]


def rare_stamp_album_pages_percent(items):
    return _left_percent(items, "بطاقات", "مرتبة", "coins", "sorted")[1]


def rocky_canyon_exploration_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def rocky_canyon_exploration_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def home_mist_maker_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def home_mist_maker_check_next(items):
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


def validate_stained_glass_pigment_budget(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_أصباغ_زجاج_معشق_حرفية", line,
                  [("مبلغ", "amount", 0)])
    total = stained_glass_pigment_budget_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات أصباغ_الزجاج_المعشق_الحرفية بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": stained_glass_pigment_budget_share(count, total),
                    "تراكمي": stained_glass_pigment_budget_share(cumulative, total),
                    "وصف": stained_glass_pigment_budget_label(count, total)})
    return out


def validate_celestial_star_names(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_حفظ_أسماء_نجوم_ملاحة_سماوية", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات النجوم_السماوية وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات النجوم_السماوية لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": celestial_star_names_diff(goal, done),
                    "نسبة_انحراف": celestial_star_names_percent(
                        goal, done),
                    "اتجاه": celestial_star_names_direction(
                        goal, done)})
    return out


def validate_pine_forest_air_purity(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_نقاء_هواء_غابات_صنوبر_جبلية", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر النقاء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": pine_forest_air_purity_gain(first, index),
                    "مستوى": pine_forest_air_purity_level(index)})
    return out


def validate_indoor_climbing_training(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_تدريب_تسلق_جدران_داخلية", line,
                  [("تمرين_تسلق", "climbing_training", 0),
                   ("تمرين_قوة", "land_training", 0)])
    out = []
    for r in words:
        playing, notation = _num(r["تمرين_تسلق"]), _num(r["تمرين_قوة"])
        if playing < 0 or notation < 0:
            raise SahlError(
                "ساعات تمرين التسلق وتمرين القوة ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "تمرين_تسلق": _norm(playing),
                    "تمرين_قوة": _norm(notation),
                    "مجموع": indoor_climbing_training_day_total(playing, notation),
                    "حصة_تمرين_تسلق": climbing_training_share(
                        playing, notation),
                    "حالة": indoor_climbing_training_day_state(playing, notation)})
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


def validate_migratory_birdwatching_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض رصد الطيور المهاجرة لازم موجب والجاهز بين صفر والعدد")


def validate_pearl_button_drawers(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_أدراج_أزرار_صدفية_ملونة", "أدراج", "مرتبة",
        "drawers", "sorted", 6,
        "أدراج خيوط التطريز الحريري لازم موجبة والمرتبة بين صفر وعددها")


def validate_jasmine_perfume_bottles(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_عبوات_عطر_ياسمين_تقليدي", "عدد", "متوفر",
        "count", "available", 10,
        "عدد عبوات عطر الخطاطين لازم موجب والمتوفر بين صفر والعدد")


def validate_atlas_mountains_names_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أسماء_جبال_الأطلس", "أسماء", "حفظت",
        "words", "mastered", 24,
        "أسماء أسماء_الجبال لازم موجبة والمحفوظة بين صفر وعددها")


def validate_rare_stamp_album_pages(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_صفحات_ألبوم_طوابع_نادرة", "بطاقات", "مرتبة",
        "coins", "sorted", 20,
        "صفحات ألبوم طوابع نادرة لازم موجبة والمرتبة بين صفر وعددها")


def validate_rocky_canyon_exploration_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_استكشاف_وديان_صخرية", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض استكشاف الوديان الصخرية لازم موجب والجاهز بين صفر والعدد")


def validate_home_mist_maker_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_أجهزة_صنع_ضباب_منزلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص أجهزة_الضباب الشمسية لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_أصباغ_زجاج_معشق_حرفية", "stained_glass_pigment_budget_value", "stainedGlassPigmentBudgetValue", 1, 1),
    ("حدث_ميزانية_أصباغ_زجاج_معشق_حرفية", "update_stained_glass_pigment_budget", "updateStainedGlassPigmentBudget", 2, 2),
    ("أكبر_بند_أصباغ_زجاج_معشق_حرفية", "stained_glass_pigment_budget_biggest", "stainedGlassPigmentBudgetBiggest", 1, 1),
    ("قيمة_هدف_نجوم_ملاحة_سماوية", "celestial_star_names_goal_value", "celestialStarNamesGoalValue", 1, 1),
    ("حدث_هدف_نجوم_ملاحة_سماوية", "update_celestial_star_names_goal", "updateCelestialStarNamesGoal", 2, 2),
    ("أكبر_فرق_سماوي", "celestial_star_names_best", "celestialStarNamesBest", 1, 1),
    ("قيمة_نقاء_هواء_غابات_صنوبر", "pine_forest_air_purity_value", "pineForestAirPurityValue", 1, 1),
    ("حدث_نقاء_هواء_غابات_صنوبر", "update_pine_forest_air_purity", "updatePineForestAirPurity", 2, 2),
    ("أعلى_نقاء_هواء_غابات_صنوبر", "pine_forest_air_purity_top", "pineForestAirPurityTop", 1, 1),
    ("قيمة_تسلق_جدران_يوم", "indoor_climbing_training_value", "indoorClimbingTrainingValue", 1, 1),
    ("حدث_تسلق_جدران", "update_indoor_climbing_training", "updateIndoorClimbingTraining", 2, 2),
    ("أعلى_تسلق_جدران_يوم", "indoor_climbing_training_peak_day", "indoorClimbingTrainingPeakDay", 1, 1),
    ("قيمة_عرض_معرض_ساعات_جيب", "pocket_watch_shelf_width_value", "pocketWatchShelfWidthValue", 1, 1),
    ("عين_عرض_معرض_ساعات_جيب", "set_pocket_watch_shelf_width", "setPocketWatchShelfWidth", 2, 2),
    ("عرض_معرض_ساعات_جيب_منتقي", "pocket_watch_shelf_width_of", "pocketWatchShelfWidthOf", 1, 1),
    ("قيمة_استدارة_بطاقة_دعوة_معرض_نحت", "wood_sculpture_exhibition_invitation_radius_value", "woodSculptureExhibitionInvitationRadiusValue", 1, 1),
    ("عين_استدارة_بطاقة_دعوة_معرض_نحت", "set_wood_sculpture_exhibition_invitation_radius", "setWoodSculptureExhibitionInvitationRadius", 2, 2),
    ("استدارة_بطاقة_دعوة_معرض_نحت_منتقي", "wood_sculpture_exhibition_invitation_radius_of", "woodSculptureExhibitionInvitationRadiusOf", 1, 1),
    ("قيمة_حشوة_صف_جدول_تمرين_جمباز_فني", "artistic_gymnastics_schedule_row_padding_value", "artisticGymnasticsScheduleRowPaddingValue", 1, 1),
    ("عين_حشوة_صف_جدول_تمرين_جمباز_فني", "set_artistic_gymnastics_schedule_row_padding", "setArtisticGymnasticsScheduleRowPadding", 2, 2),
    ("حشوة_صف_جدول_تمرين_جمباز_فني_منتقي", "artistic_gymnastics_schedule_row_padding_of", "artisticGymnasticsScheduleRowPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي", "documentary_podcast_toolbar_icon_size_value", "documentaryPodcastToolbarIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي", "set_documentary_podcast_toolbar_icon_size", "setDocumentaryPodcastToolbarIconSize", 2, 2),
    ("حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي_منتقي", "documentary_podcast_toolbar_icon_size_of", "documentaryPodcastToolbarIconSizeOf", 1, 1),
    ("قيمة_رمز_فني_معايرة_محطات_رصد_زلزالي", "seismic_station_calibration_technician_code_value", "seismicStationCalibrationTechnicianCodeValue", 1, 1),
    ("عين_رمز_فني_معايرة_محطات_رصد_زلزالي", "set_seismic_station_calibration_technician_code", "setSeismicStationCalibrationTechnicianCode", 2, 2),
    ("هل_رمز_فني_معايرة_محطات_رصد_زلزالي_صحيح", "seismic_station_calibration_technician_code_valid", "seismicStationCalibrationTechnicianCodeValid", 1, 1),
    ("قيمة_طول_عصا_مشي_جبلي", "folding_trekking_pole_length_value", "foldingTrekkingPoleLengthValue", 1, 1),
    ("عين_طول_عصا_مشي_جبلي", "set_folding_trekking_pole_length", "setFoldingTrekkingPoleLength", 2, 2),
    ("وصف_طول_عصا_مشي_جبلي_حقل", "folding_trekking_pole_length_label_of", "foldingTrekkingPoleLengthLabelOf", 1, 1),
    ("قيمة_حصص_تعليم_خط_ديواني", "diwani_calligraphy_lessons_sessions_value", "diwaniCalligraphyLessonsValue", 1, 1),
    ("احضر_حصة_خط_ديواني", "attend_diwani_calligraphy_lesson", "attendDiwaniCalligraphyLessons", 1, 1),
    ("باقي_خط_ديواني_بطاقة", "diwani_calligraphy_lessons_sessions_left_of", "diwaniCalligraphyLessonsLeftOf", 1, 1),
    ("قيمة_عدة_رصد_طيور_مهاجرة", "migratory_birdwatching_kit_value", "migratoryBirdwatchingKitValue", 1, 1),
    ("جهز_غرض_رصد_طيور", "prepare_migratory_birdwatching_item", "prepareMigratoryBirdwatchingItem", 2, 3),
    ("ناقص_عدة_رصد_طيور_مهاجرة_لوحة", "migratory_birdwatching_kit_missing_of", "migratoryBirdwatchingKitMissingOf", 1, 1),
    ("قيمة_قاعة_تدريب_رقص_فلكلوري", "folk_dance_training_hall_value", "folkDanceTrainingHallValue", 1, 1),
    ("بدل_جاهزية_قاعة_رقص_فلكلوري", "toggle_folk_dance_training_hall_ready", "toggleFolkDanceTrainingHallReady", 1, 1),
    ("إجمالي_قاعة_رقص_فلكلوري_بطاقة", "folk_dance_training_hall_total_of", "folkDanceTrainingHallTotalOf", 1, 1),
    ("قيمة_أدراج_أزرار_صدفية", "pearl_button_drawers_value", "pearlButtonDrawersValue", 1, 1),
    ("رتب_درج_أزرار_صدفية", "sort_pearl_button_drawers", "sortPearlButtonDrawers", 2, 3),
    ("باقي_أدراج_أزرار_صدفية_لوحة", "pearl_button_drawers_left_of", "pearlButtonDrawersLeftOf", 1, 1),
    ("قيمة_ورش_سلال_خوص", "palm_frond_basketry_workshops_value", "palmFrondBasketryValue", 1, 1),
    ("احضر_ورشة_سلال_خوص", "attend_palm_frond_basketry_lesson", "attendPalmFrondBasketryLesson", 1, 1),
    ("باقي_ورش_سلال_خوص_بطاقة", "palm_frond_basketry_left_of", "palmFrondBasketryLeftOf", 1, 1),
    ("قيمة_عبوات_عطر_ياسمين", "jasmine_perfume_bottles_value", "jasminePerfumeBottlesValue", 1, 1),
    ("وفر_عبوة_عطر_ياسمين", "stock_jasmine_perfume_bottles", "stockJasminePerfumeBottles", 2, 3),
    ("ناقص_عبوات_عطر_ياسمين_لوحة", "jasmine_perfume_bottles_missing_of", "jasminePerfumeBottlesMissingOf", 1, 1),
    ("قيمة_ورش_تجفيف_أعشاب_عطرية", "aromatic_herb_drying_lesson_value", "aromaticHerbDryingValue", 1, 1),
    ("احضر_ورشة_تجفيف_أعشاب", "attend_aromatic_herb_drying_workshop", "attendAromaticHerbDryingWorkshop", 1, 1),
    ("باقي_ورش_تجفيف_أعشاب_عطرية_بطاقة", "aromatic_herb_drying_left_of", "aromaticHerbDryingLeftOf", 1, 1),
    ("قيمة_حفظ_أسماء_جبال_الأطلس", "atlas_mountains_names_memorization_value", "atlasMountainsNamesMemorizationValue", 1, 1),
    ("تقدم_اسم_جبل", "advance_atlas_mountains_names_memorization_word", "advanceAtlasMountainsNamesMemorizationWord", 2, 3),
    ("باقي_أسماء_جبال_الأطلس_لوحة", "atlas_mountains_names_memorization_left_of", "atlasMountainsNamesMemorizationLeftOf", 1, 1),
    ("قيمة_منطاد_حراري", "thermal_balloon_tour_trip_value", "thermalBalloonTourTripValue", 1, 1),
    ("بدل_تأكيد_منطاد_حراري", "toggle_thermal_balloon_tour_trip_confirm", "toggleThermalBalloonTourTripConfirm", 1, 1),
    ("باقي_منطاد_حراري_بطاقة", "thermal_balloon_tour_trip_balance_of", "thermalBalloonTourTripBalanceOf", 1, 1),
    ("قيمة_صفحات_ألبوم_طوابع", "rare_stamp_album_pages_value", "rareStampAlbumPagesValue", 1, 1),
    ("رتب_صفحة_ألبوم_طوابع", "sort_rare_stamp_album_pages", "sortRareStampAlbumPages", 2, 3),
    ("باقي_صفحات_ألبوم_طوابع_لوحة", "rare_stamp_album_pages_left_of", "rareStampAlbumPagesLeftOf", 1, 1),
    ("قيمة_صالة_بادل", "indoor_padel_court_value", "indoorPadelCourtValue", 1, 1),
    ("بدل_جاهزية_صالة_بادل", "toggle_indoor_padel_court_ready", "toggleIndoorPadelCourtReady", 1, 1),
    ("إجمالي_صالة_بادل_بطاقة", "indoor_padel_court_total_of", "indoorPadelCourtTotalOf", 1, 1),
    ("قيمة_عدة_استكشاف_وديان_صخرية", "rocky_canyon_exploration_kit_value", "rockyCanyonExplorationKitValue", 1, 1),
    ("جهز_غرض_استكشاف_وديان", "prepare_rocky_canyon_item", "prepareRockyCanyonExplorationItem", 2, 3),
    ("ناقص_عدة_استكشاف_وديان_صخرية_لوحة", "rocky_canyon_exploration_kit_missing_of", "rockyCanyonExplorationKitMissingOf", 1, 1),
    ("قيمة_استوديو_دبلجة_أفلام_وثائقية", "documentary_dubbing_studio_value", "documentaryDubbingStudioValue", 1, 1),
    ("بدل_تأكيد_استوديو_دبلجة_أفلام_وثائقية", "toggle_documentary_dubbing_studio_confirm", "toggleDocumentaryDubbingStudioConfirm", 1, 1),
    ("إجمالي_دبلجة_أفلام_وثائقية_بطاقة", "documentary_dubbing_studio_total_of", "documentaryDubbingStudioTotalOf", 1, 1),
    ("قيمة_لوحة_أجهزة_ضباب", "home_mist_maker_check_value", "homeMistMakerCheckValue", 1, 1),
    ("بدل_تم_فحص_جهاز_ضباب", "toggle_home_mist_maker_check_done", "toggleHomeMistMakerCheckDone", 2, 2),
    ("متأخرات_فحص_أجهزة_ضباب_لوحة", "home_mist_maker_check_overdue_of", "homeMistMakerCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_أصباغ_زجاج_معشق_حرفية", "stained_glass_pigment_budget_total", "stainedGlassPigmentBudgetTotal", 1, 1),
    ("حصة_بند_أصباغ_زجاج_معشق_حرفية", "stained_glass_pigment_budget_share", "stainedGlassPigmentBudgetShare", 2, 2),
    ("وصف_بند_أصباغ_زجاج_معشق_حرفية", "stained_glass_pigment_budget_label", "stainedGlassPigmentBudgetLabel", 2, 2),
    ("فرق_نجوم_ملاحة_سماوية", "celestial_star_names_diff", "celestialStarNamesDiff", 2, 2),
    ("نسبة_انحراف_سماوي", "celestial_star_names_percent", "celestialStarNamesPercent", 2, 2),
    ("اتجاه_انحراف_سماوي", "celestial_star_names_direction", "celestialStarNamesDirection", 2, 2),
    ("تغير_نقاء_هواء_غابات_صنوبر", "pine_forest_air_purity_gain", "pineForestAirPurityGain", 2, 2),
    ("مستوى_نقاء_هواء_غابات_صنوبر", "pine_forest_air_purity_level", "pineForestAirPurityLevel", 1, 1),
    ("متوسط_نقاء_هواء_غابات_صنوبر", "pine_forest_air_purity_average", "pineForestAirPurityAverage", 1, 1),
    ("مجموع_تسلق_جدران_يوم", "indoor_climbing_training_day_total", "indoorClimbingTrainingDayTotal", 2, 2),
    ("حصة_تمرين_تسلق", "climbing_training_share", "climbingTrainingShare", 2, 2),
    ("حالة_تسلق_جدران_يوم", "indoor_climbing_training_day_state", "indoorClimbingTrainingDayState", 2, 2),
    ("عرض_معرض_ساعات_جيب_قيمة", "pocket_watch_shelf_width_dp", "pocketWatchShelfWidthDp", 1, 1),
    ("استدارة_بطاقة_دعوة_معرض_نحت_قيمة", "wood_sculpture_exhibition_invitation_radius_dp", "woodSculptureExhibitionInvitationRadiusDp", 1, 1),
    ("حشوة_صف_جدول_تمرين_جمباز_فني_قيمة", "artistic_gymnastics_schedule_row_padding_dp", "artisticGymnasticsScheduleRowPaddingDp", 1, 1),
    ("حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي_قيمة", "documentary_podcast_toolbar_icon_size_dp", "documentaryPodcastToolbarIconSizeDp", 1, 1),
    ("نظف_رمز_فني_معايرة_محطات_رصد_زلزالي", "normalize_seismic_station_calibration_technician_code", "normalizeSeismicStationCalibrationTechnicianCode", 1, 1),
    ("هل_رمز_فني_معايرة_محطات_رصد_زلزالي_شكلي", "is_valid_seismic_station_calibration_technician_code", "isValidSeismicStationCalibrationTechnicianCode", 1, 1),
    ("رقم_رمز_فني_معايرة_محطات_رصد_زلزالي", "seismic_station_calibration_technician_code_number", "seismicStationCalibrationTechnicianCodeNumber", 1, 1),
    ("وصف_طول_عصا_مشي_جبلي_قابلة_للطي", "folding_trekking_pole_length_label", "foldingTrekkingPoleLengthLabel", 1, 1),
    ("باقي_عن_مرجع_عصا_مشي_جبلي", "folding_trekking_pole_length_left", "foldingTrekkingPoleLengthLeft", 1, 1),
    ("حصص_تعليم_خط_ديواني_باقية", "diwani_calligraphy_lessons_sessions_remaining", "diwaniCalligraphyLessonsSessionsLeft", 2, 2),
    ("سعر_حصة_خط_ديواني", "diwani_calligraphy_lessons_class_price", "diwaniCalligraphyLessonsSessionPrice", 2, 2),
    ("أغراض_رصد_طيور_ناقصة", "migratory_birdwatching_items_missing", "migratory_birdwatchingItemsMissing", 1, 1),
    ("نسبة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية", "migratory_birdwatching_kit_percent", "migratoryBirdwatchingKitPercent", 1, 1),
    ("إجمالي_استئجار_قاعة_تدريب_رقص_فلكلوري", "folk_dance_training_hall_total", "folkDanceTrainingHallTotal", 3, 3),
    ("نصيب_قاعة_رقص_فلكلوري", "folk_dance_training_hall_share", "folkDanceTrainingHallShare", 3, 3),
    ("أدراج_أزرار_صدفية_باقية", "pearl_button_drawers_left", "pearlButtonDrawersLeft", 1, 1),
    ("نسبة_ترتيب_أدراج_أزرار_صدفية", "pearl_button_drawers_percent", "pearlButtonDrawersPercent", 1, 1),
    ("ورش_سلال_خوص_باقية", "palm_frond_basketry_left", "palmFrondBasketryLeft", 2, 2),
    ("سعر_ورشة_سلال_خوص", "palm_frond_basketry_price", "palmFrondBasketryPrice", 2, 2),
    ("عبوات_عطر_ياسمين_ناقصة", "jasmine_perfume_bottles_missing", "jasminePerfumeBottlesMissing", 1, 1),
    ("نسبة_توفر_عبوات_عطر_ياسمين", "jasmine_perfume_bottles_stock_percent", "jasminePerfumeBottlesStockPercent", 1, 1),
    ("ورش_تجفيف_أعشاب_عطرية_باقية", "aromatic_herb_drying_workshops_left", "aromaticHerbDryingWorkshopsLeft", 2, 2),
    ("سعر_ورشة_تجفيف_أعشاب", "aromatic_herb_drying_workshop_price", "aromaticHerbDryingWorkshopPrice", 2, 2),
    ("أسماء_جبال_الأطلس_باقية", "atlas_mountains_names_memorization_words_left", "atlasMountainsNamesMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أسماء_جبال_الأطلس", "atlas_mountains_names_memorization_percent", "atlasMountainsNamesMemorizationPercent", 1, 1),
    ("إجمالي_منطاد_حراري_سياحي", "thermal_balloon_tour_trip_total", "thermalBalloonTourTripTotal", 2, 2),
    ("باقي_حساب_منطاد_حراري", "thermal_balloon_tour_trip_balance", "thermalBalloonTourTripBalance", 3, 3),
    ("صفحات_ألبوم_طوابع_باقية", "rare_stamp_album_pages_left", "rareStampAlbumPagesLeft", 1, 1),
    ("نسبة_ترتيب_صفحات_ألبوم_طوابع_نادرة", "rare_stamp_album_pages_percent", "rareStampAlbumPagesPercent", 1, 1),
    ("إجمالي_صالة_بادل_جلسات", "indoor_padel_court_total", "indoorPadelCourtTotal", 4, 4),
    ("نصيب_لاعب_بادل", "indoor_padel_court_player_share", "indoorPadelParticipantShare", 4, 4),
    ("أغراض_استكشاف_وديان_ناقصة", "rocky_canyon_items_missing", "rockyCanyonExplorationItemsMissing", 1, 1),
    ("نسبة_تجهيز_استكشاف_وديان", "rocky_canyon_exploration_kit_percent", "rockyCanyonExplorationKitPercent", 1, 1),
    ("إجمالي_حجز_دبلجة_أفلام_وثائقية", "documentary_dubbing_studio_total", "documentaryDubbingStudioTotal", 3, 3),
    ("نصيب_استوديو_دبلجة_أفلام_وثائقية", "documentary_dubbing_studio_share", "documentaryDubbingStudioShare", 3, 3),
    ("فحوص_أجهزة_ضباب_متأخرة", "home_mist_maker_checks_overdue", "homeMistMakerChecksOverdue", 1, 1),
    ("أقرب_فحص_جهاز_ضباب", "home_mist_maker_check_next", "homeMistMakerCheckNext", 1, 1),
    ("مكونات_أندرويد_دي_إف", "android_df_components", "androidDfComponents", 0, 0),
]
WAVE_DF_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_DF_ARITY[_ar] = (_lo, _hi, f"SahlWaveDF.{_java}")
    WAVE_DF_ARITY[_en] = (_lo, _hi, f"SahlWaveDF.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_أصباغ_زجاج_معشق_حرفية", "stained_glass_pigment_budget_cost_chart", "stainedGlassPigmentBudgetCostChart"),
    ("رسم_هدف_حفظ_أسماء_نجوم_ملاحة_سماوية", "celestial_star_names_goal_chart", "celestialStarNamesGoalChart"),
    ("رسم_مؤشر_نقاء_هواء_غابات_صنوبر_جبلية", "pine_forest_air_purity_chart", "pineForestAirPurityChart"),
    ("رسم_ساعات_تدريب_تسلق_جدران_داخلية", "indoor_climbing_training_chart", "indoorClimbingTrainingChart"),
    ("منتقي_عرض_رف_معرض_ساعات_جيب_أثرية", "pocket_watch_shelf_width_picker", "pocketWatchShelfWidthPicker"),
    ("منتقي_استدارة_بطاقة_دعوة_معرض_نحت_خشبي", "wood_sculpture_exhibition_invitation_radius_picker", "woodSculptureExhibitionInvitationRadiusPicker"),
    ("منتقي_حشوة_صف_جدول_تمرين_جمباز_فني", "artistic_gymnastics_schedule_row_padding_picker", "artisticGymnasticsScheduleRowPaddingPicker"),
    ("منتقي_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي", "documentary_podcast_toolbar_icon_size_picker", "documentaryPodcastToolbarIconSizePicker"),
    ("حقل_رمز_فني_معايرة_محطات_رصد_زلزالي", "seismic_station_calibration_technician_code_input", "seismicStationCalibrationTechnicianCodeInput"),
    ("حقل_طول_عصا_مشي_جبلي_قابلة_للطي", "folding_trekking_pole_length_input", "foldingTrekkingPoleLengthInput"),
    ("بطاقة_حصص_تعليم_خط_ديواني", "diwani_calligraphy_lessons_sessions_card", "diwaniCalligraphyLessonsCard"),
    ("لوحة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية", "migratory_birdwatching_kit_board", "migratoryBirdwatchingKitBoard"),
    ("بطاقة_استئجار_قاعة_تدريب_رقص_فلكلوري", "folk_dance_training_hall_card", "folkDanceTrainingHallCard"),
    ("لوحة_تنظيم_أدراج_أزرار_صدفية_ملونة", "pearl_button_drawers_board", "pearlButtonDrawersBoard"),
    ("بطاقة_ورش_صناعة_سلال_خوص_يدوية", "palm_frond_basketry_workshops_card", "palmFrondBasketryCard"),
    ("لوحة_جرد_عبوات_عطر_ياسمين_تقليدي", "jasmine_perfume_bottles_board", "jasminePerfumeBottlesBoard"),
    ("بطاقة_ورش_تجفيف_أعشاب_عطرية", "aromatic_herb_drying_workshop_card", "aromaticHerbDryingWorkshopCard"),
    ("لوحة_متابعة_حفظ_أسماء_جبال_الأطلس", "atlas_mountains_names_memorization_board", "atlasMountainsNamesMemorizationBoard"),
    ("بطاقة_رحلة_منطاد_حراري_سياحي", "thermal_balloon_tour_trip_card", "thermalBalloonTourTripCard"),
    ("لوحة_ترتيب_صفحات_ألبوم_طوابع_نادرة", "rare_stamp_album_pages_board", "rareStampAlbumPagesBoard"),
    ("بطاقة_حجز_صالة_بادل_داخلية_مغطاة", "indoor_padel_court_card", "indoorPadelCourtCard"),
    ("لوحة_تجهيز_عدة_استكشاف_وديان_صخرية", "rocky_canyon_exploration_kit_board", "rockyCanyonExplorationKitBoard"),
    ("بطاقة_حجز_استوديو_دبلجة_أفلام_وثائقية", "documentary_dubbing_studio_hall_card", "documentaryDubbingStudioCard"),
    ("لوحة_فحص_أجهزة_صنع_ضباب_منزلية", "home_mist_maker_check_board", "homeMistMakerCheckBoard"),
]
WAVE_DF_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_DF_CONTAINER[_ar] = f"SahlWaveDF.{_java}"
    WAVE_DF_CONTAINER[_en] = f"SahlWaveDF.{_java}"
ANDROID_DF_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_df(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات DF."""
    list_checks = {
        "رسم_ميزانية_أصباغ_زجاج_معشق_حرفية": validate_stained_glass_pigment_budget,
        "stained_glass_pigment_budget_cost_chart": validate_stained_glass_pigment_budget,
        "رسم_هدف_حفظ_أسماء_نجوم_ملاحة_سماوية": validate_celestial_star_names,
        "celestial_star_names_goal_chart": validate_celestial_star_names,
        "رسم_مؤشر_نقاء_هواء_غابات_صنوبر_جبلية": validate_pine_forest_air_purity,
        "pine_forest_air_purity_chart": validate_pine_forest_air_purity,
        "رسم_ساعات_تدريب_تسلق_جدران_داخلية": validate_indoor_climbing_training,
        "indoor_climbing_training_chart": validate_indoor_climbing_training,
        "لوحة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية": validate_migratory_birdwatching_kit,
        "migratory_birdwatching_kit_board": validate_migratory_birdwatching_kit,
        "لوحة_تنظيم_أدراج_أزرار_صدفية_ملونة": validate_pearl_button_drawers,
        "pearl_button_drawers_board": validate_pearl_button_drawers,
        "لوحة_جرد_عبوات_عطر_ياسمين_تقليدي": validate_jasmine_perfume_bottles,
        "jasmine_perfume_bottles_board": validate_jasmine_perfume_bottles,
        "لوحة_متابعة_حفظ_أسماء_جبال_الأطلس": validate_atlas_mountains_names_memorization,
        "atlas_mountains_names_memorization_board": validate_atlas_mountains_names_memorization,
        "لوحة_ترتيب_صفحات_ألبوم_طوابع_نادرة": validate_rare_stamp_album_pages,
        "rare_stamp_album_pages_board": validate_rare_stamp_album_pages,
        "لوحة_تجهيز_عدة_استكشاف_وديان_صخرية": validate_rocky_canyon_exploration_kit,
        "rocky_canyon_exploration_kit_board": validate_rocky_canyon_exploration_kit,
        "لوحة_فحص_أجهزة_صنع_ضباب_منزلية": validate_home_mist_maker_check,
        "home_mist_maker_check_board": validate_home_mist_maker_check,
    }
    option_checks = {
        "منتقي_عرض_رف_معرض_ساعات_جيب_أثرية": lambda v: pocket_watch_shelf_width_dp(v) >= 0,
        "pocket_watch_shelf_width_picker":
            lambda v: pocket_watch_shelf_width_dp(v) >= 0,
        "منتقي_استدارة_بطاقة_دعوة_معرض_نحت_خشبي": lambda v: wood_sculpture_exhibition_invitation_radius_dp(v) >= 0,
        "wood_sculpture_exhibition_invitation_radius_picker": lambda v: wood_sculpture_exhibition_invitation_radius_dp(v) >= 0,
        "منتقي_حشوة_صف_جدول_تمرين_جمباز_فني": lambda v: artistic_gymnastics_schedule_row_padding_dp(v) >= 0,
        "artistic_gymnastics_schedule_row_padding_picker": lambda v: artistic_gymnastics_schedule_row_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي": lambda v: documentary_podcast_toolbar_icon_size_dp(v) >= 0,
        "documentary_podcast_toolbar_icon_size_picker": lambda v: documentary_podcast_toolbar_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_تعليم_خط_ديواني", "diwani_calligraphy_lessons_sessions_card"), 1,
         lambda v: v > 0, "حصص الكمان البلدي لازم تكون موجبة"),
        (("بطاقة_استئجار_قاعة_تدريب_رقص_فلكلوري", "folk_dance_training_hall_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار قاعة رقص فلكلوري فرقة الرقص الفلكلوري لازم 1..12"),
        (("بطاقة_ورش_صناعة_سلال_خوص_يدوية", "palm_frond_basketry_workshops_card"), 1,
         lambda v: v > 0, "ورش صناعة سلال الخوص لازم تكون موجبة"),
        (("بطاقة_ورش_تجفيف_أعشاب_عطرية", "aromatic_herb_drying_workshop_card"), 1,
         lambda v: v > 0, "ورش البن الطبيعية لازم تكون موجبة"),
        (("بطاقة_رحلة_منطاد_حراري_سياحي", "thermal_balloon_tour_trip_card"), 1,
         lambda v: 1 <= v <= 30, "ركاب رحلة المنطاد الجبلي لازم 1..30"),
        (("بطاقة_حجز_صالة_بادل_داخلية_مغطاة", "indoor_padel_court_card"), 1,
         lambda v: 1 <= v <= 40, "مشاركو صالة بادل الريشة لازم 1..40"),
        (("بطاقة_حجز_استوديو_دبلجة_أفلام_وثائقية", "documentary_dubbing_studio_hall_card"), 1,
         lambda v: 1 <= v <= 8, "ساعات حجز استوديو التعليق الصوتي لازم 1..8"),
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
                if name in ("حقل_رمز_فني_معايرة_محطات_رصد_زلزالي",
                            "seismic_station_calibration_technician_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_seismic_station_calibration_technician(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_فني_معايرة_محطات_رصد_زلزالي رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_عصا_مشي_جبلي_قابلة_للطي",
                            "folding_trekking_pole_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول عصا المشي الجبلي اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_df_builtins(out=None, call_value=None):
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
     b_files_top) = chart("رسم_ميزانية_أصباغ_زجاج_معشق_حرفية",
                        validate_stained_glass_pigment_budget, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_حفظ_أسماء_نجوم_ملاحة_سماوية",
                          validate_celestial_star_names, "فرق")
    (b_air, b_calm_index_value, b_air_update,
     b_calm_index_top) = chart("رسم_مؤشر_نقاء_هواء_غابات_صنوبر_جبلية",
                         validate_pine_forest_air_purity, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_تدريب_تسلق_جدران_داخلية",
                           validate_indoor_climbing_training, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_رف_معرض_ساعات_جيب_أثرية",
                                   POCKET_WATCH_SHELF_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_بطاقة_دعوة_معرض_نحت_خشبي",
                                 WOOD_SCULPTURE_EXHIBITION_INVITATION_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_صف_جدول_تمرين_جمباز_فني", ARTISTIC_GYMNASTICS_SCHEDULE_ROW_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي",
                                DOCUMENTARY_PODCAST_TOOLBAR_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_pigeon(a, line):
        arity(a, 1, 3, "حقل_رمز_فني_معايرة_محطات_رصد_زلزالي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_seismic_station_calibration_technician(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز فني معايرة محطات الرصد الزلزالي لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_فني_معايرة_محطات_رصد_زلزالي: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_فني_معايرة_محطات_رصد_زلزالي", title=title,
                      value=value, __cb=cb)

    def b_pigeon_set(a, line):
        arity(a, 2, 2, "عين_رمز_فني_معايرة_محطات_رصد_زلزالي", line)
        h = as_handle(a[0], ("حقل_رمز_فني_معايرة_محطات_رصد_زلزالي",),
                      "عين_رمز_فني_معايرة_محطات_رصد_زلزالي", line)
        raw = _text(a[1])
        value = normalize_seismic_station_calibration_technician(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز فني معايرة محطات الرصد الزلزالي لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_length(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول عصا المشي الجبلي لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول عصا المشي الجبلي اليدوي لازم 80..200", line)
        return _norm(v)

    def _length_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": folding_trekking_pole_length_label(v),
                "باقي": folding_trekking_pole_length_left(v), "مدخلة": True}

    def b_folding_trekking_pole(a, line):
        arity(a, 1, 3, "حقل_طول_عصا_مشي_جبلي_قابلة_للطي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_length(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_عصا_مشي_جبلي_قابلة_للطي: {title} = "
             f"{_length_dict(v)['وصف']}]")
        return handle("حقل_طول_عصا_مشي_جبلي_قابلة_للطي", title=title,
                      value=v, __cb=cb)

    def b_folding_trekking_pole_value(a, line):
        arity(a, 1, 1, "قيمة_طول_عصا_مشي_جبلي", line)
        h = as_handle(a[0], ("حقل_طول_عصا_مشي_جبلي_قابلة_للطي",),
                      "قيمة_طول_عصا_مشي_جبلي", line)
        return _length_dict(h["value"])

    def b_folding_trekking_pole_set(a, line):
        arity(a, 2, 2, "عين_طول_عصا_مشي_جبلي", line)
        h = as_handle(a[0], ("حقل_طول_عصا_مشي_جبلي_قابلة_للطي",),
                      "عين_طول_عصا_مشي_جبلي", line)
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
        "لوحة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية", validate_migratory_birdwatching_kit, migratory_birdwatching_kit_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_أدراج_أزرار_صدفية_ملونة", validate_pearl_button_drawers, pearl_buttons_left)
    (b_oilpaint, b_jasmine_perfume_bottles_value, b_oilpaint_metric) = board(
        "لوحة_جرد_عبوات_عطر_ياسمين_تقليدي", validate_jasmine_perfume_bottles, jasmine_perfume_bottles_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أسماء_جبال_الأطلس", validate_atlas_mountains_names_memorization, atlas_mountains_names_memorization_left)
    (b_coins, b_coins_value, b_coins_metric) = board(
        "لوحة_ترتيب_صفحات_ألبوم_طوابع_نادرة", validate_rare_stamp_album_pages, rare_stamp_album_pages_left)
    (b_cave, b_rocky_canyon_exploration_kit_value, b_cave_metric) = board(
        "لوحة_تجهيز_عدة_استكشاف_وديان_صخرية", validate_rocky_canyon_exploration_kit, rocky_canyon_exploration_kit_missing)
    (b_solar_pump, b_solar_pump_value, b_solar_pump_metric) = board(
        "لوحة_فحص_أجهزة_صنع_ضباب_منزلية", validate_home_mist_maker_check,
        home_mist_maker_check_overdue)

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
        if kind == "بطاقة_حصص_تعليم_خط_ديواني":
            need(_num(s["حصص"]) > 0,
                 "حصص الكمان البلدي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص الكمان البلدي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص الكمان البلدي ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_قاعة_تدريب_رقص_فلكلوري":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار قاعة رقص فلكلوري فرقة الرقص الفلكلوري لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض القاعة تدريب رقص فلكلوري وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_صناعة_سلال_خوص_يدوية":
            need(_num(s["حصص"]) > 0,
                 "ورش صناعة سلال الخوص لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش صناعة سلال الخوص المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش صناعة سلال الخوص ماينفعش سالباً")
        elif kind == "بطاقة_ورش_تجفيف_أعشاب_عطرية":
            need(_num(s["حصص"]) > 0,
                 "ورش البن الطبيعية لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش البن الطبيعية المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش البن الطبيعية ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_منطاد_حراري_سياحي":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "ركاب رحلة المنطاد الجبلي لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة المركب الشراعي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= thermal_balloon_tour_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_صالة_بادل_داخلية_مغطاة":
            need(1 <= _num(s["مشاركون"]) <= 40,
                 "مشاركو صالة بادل الريشة لازم 1..40")
            need(_num(s["سعر_مشارك"]) >= 0
                 and _num(s["جلسات"]) >= 0
                 and _num(s["سعر_جلسة"]) >= 0,
                 "أسعار صالة بادل الريشة وجلساتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_استوديو_دبلجة_أفلام_وثائقية":
            need(1 <= _num(s["ساعات"]) <= 8,
                 "ساعات حجز استوديو التعليق الصوتي لازم 1..8")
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

    (b_violin, b_diwani_calligraphy_lessons_sessions_value, b_violin_act,
     b_violin_metric) = card(
        "بطاقة_حصص_تعليم_خط_ديواني",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": diwani_calligraphy_lessons_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": diwani_calligraphy_lessons_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: diwani_calligraphy_lessons_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_balloon, b_balloon_value, b_balloon_act,
     b_balloon_metric) = card(
        "بطاقة_استئجار_قاعة_تدريب_رقص_فلكلوري",
        ["ساعات", "سعر_ساعة", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": folk_dance_training_total(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "نصيب_استوديو": folk_dance_training_share(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: folk_dance_training_total(s["ساعات"], s["سعر_ساعة"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_صناعة_سلال_خوص_يدوية",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": palm_frond_basketry_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": palm_frond_basketry_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: palm_frond_basketry_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_coffee, b_coffee_value, b_coffee_act,
     b_coffee_metric) = card(
        "بطاقة_ورش_تجفيف_أعشاب_عطرية",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": aromatic_herb_drying_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_تجفيف_أعشاب": aromatic_herb_drying_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: aromatic_herb_drying_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_منطاد_حراري_سياحي",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": thermal_balloon_tour_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": thermal_balloon_tour_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       thermal_balloon_tour_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: thermal_balloon_tour_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_badminton, b_badminton_value, b_badminton_act,
     b_badminton_metric) = card(
        "بطاقة_حجز_صالة_بادل_داخلية_مغطاة",
        ["مشاركون", "سعر_مشارك", "جلسات", "سعر_جلسة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مشاركون": int(_num(s["مشاركون"])),
                   "جلسات": int(_num(s["جلسات"])),
                   "إجمالي": indoor_padel_court_total(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "نصيب_مشارك": indoor_padel_court_share(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: indoor_padel_court_total(s["مشاركون"], s["سعر_مشارك"],
                              s["جلسات"], s["سعر_جلسة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_documentary_dubbing_studio_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_استوديو_دبلجة_أفلام_وثائقية",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": documentary_dubbing_studio_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_صالة": documentary_dubbing_studio_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: documentary_dubbing_studio_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_أصباغ_زجاج_معشق_حرفية"),
        (b_goal, "رسم_هدف_حفظ_أسماء_نجوم_ملاحة_سماوية"),
        (b_air, "رسم_مؤشر_نقاء_هواء_غابات_صنوبر_جبلية"),
        (b_power, "رسم_ساعات_تدريب_تسلق_جدران_داخلية"),
        (b_grid, "منتقي_عرض_رف_معرض_ساعات_جيب_أثرية"),
        (b_badge, "منتقي_استدارة_بطاقة_دعوة_معرض_نحت_خشبي"),
        (b_header, "منتقي_حشوة_صف_جدول_تمرين_جمباز_فني"),
        (b_playing, "منتقي_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي"),
        (b_pigeon, "حقل_رمز_فني_معايرة_محطات_رصد_زلزالي"),
        (b_folding_trekking_pole, "حقل_طول_عصا_مشي_جبلي_قابلة_للطي"),
        (b_violin, "بطاقة_حصص_تعليم_خط_ديواني"),
        (b_tripbag, "لوحة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية"),
        (b_balloon, "بطاقة_استئجار_قاعة_تدريب_رقص_فلكلوري"),
        (b_drawers, "لوحة_تنظيم_أدراج_أزرار_صدفية_ملونة"),
        (b_pool, "بطاقة_ورش_صناعة_سلال_خوص_يدوية"),
        (b_oilpaint, "لوحة_جرد_عبوات_عطر_ياسمين_تقليدي"),
        (b_coffee, "بطاقة_ورش_تجفيف_أعشاب_عطرية"),
        (b_proverb, "لوحة_متابعة_حفظ_أسماء_جبال_الأطلس"),
        (b_hallcard, "بطاقة_رحلة_منطاد_حراري_سياحي"),
        (b_coins, "لوحة_ترتيب_صفحات_ألبوم_طوابع_نادرة"),
        (b_badminton, "بطاقة_حجز_صالة_بادل_داخلية_مغطاة"),
        (b_cave, "لوحة_تجهيز_عدة_استكشاف_وديان_صخرية"),
        (b_studio, "بطاقة_حجز_استوديو_دبلجة_أفلام_وثائقية"),
        (b_solar_pump, "لوحة_فحص_أجهزة_صنع_ضباب_منزلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_أصباغ_زجاج_معشق_حرفية": b_files_value,
        "حدث_ميزانية_أصباغ_زجاج_معشق_حرفية": b_files_update,
        "أكبر_بند_أصباغ_زجاج_معشق_حرفية": b_files_top,
        "قيمة_هدف_نجوم_ملاحة_سماوية": b_goal_value,
        "حدث_هدف_نجوم_ملاحة_سماوية": b_goal_update,
        "أكبر_فرق_سماوي": b_goal_top,
        "قيمة_نقاء_هواء_غابات_صنوبر": b_calm_index_value,
        "حدث_نقاء_هواء_غابات_صنوبر": b_air_update,
        "أعلى_نقاء_هواء_غابات_صنوبر": b_calm_index_top,
        "قيمة_تسلق_جدران_يوم": b_power_value,
        "حدث_تسلق_جدران": b_power_update,
        "أعلى_تسلق_جدران_يوم": b_power_top,
        "قيمة_عرض_معرض_ساعات_جيب": b_grid_value,
        "عين_عرض_معرض_ساعات_جيب": b_grid_set,
        "عرض_معرض_ساعات_جيب_منتقي": derived(b_grid_value,
                                     pocket_watch_shelf_width_dp),
        "قيمة_استدارة_بطاقة_دعوة_معرض_نحت": b_badge_value,
        "عين_استدارة_بطاقة_دعوة_معرض_نحت": b_badge_set,
        "استدارة_بطاقة_دعوة_معرض_نحت_منتقي": derived(b_badge_value, wood_sculpture_exhibition_invitation_radius_dp),
        "قيمة_حشوة_صف_جدول_تمرين_جمباز_فني": b_header_value,
        "عين_حشوة_صف_جدول_تمرين_جمباز_فني": b_header_set,
        "حشوة_صف_جدول_تمرين_جمباز_فني_منتقي": derived(b_header_value, artistic_gymnastics_schedule_row_padding_dp),
        "قيمة_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي": b_playing_value,
        "عين_حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي": b_playing_set,
        "حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي_منتقي": derived(b_playing_value, documentary_podcast_toolbar_icon_size_dp),
        "قيمة_رمز_فني_معايرة_محطات_رصد_زلزالي": lambda a, line: as_handle(
            a[0], ("حقل_رمز_فني_معايرة_محطات_رصد_زلزالي",), "قيمة_رمز_فني_معايرة_محطات_رصد_زلزالي",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_فني_معايرة_محطات_رصد_زلزالي",
                                        line) else None,
        "عين_رمز_فني_معايرة_محطات_رصد_زلزالي": b_pigeon_set,
        "هل_رمز_فني_معايرة_محطات_رصد_زلزالي_صحيح": lambda a, line: is_valid_seismic_station_calibration_technician(
            as_handle(a[0], ("حقل_رمز_فني_معايرة_محطات_رصد_زلزالي",),
                      "هل_رمز_فني_معايرة_محطات_رصد_زلزالي_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_فني_معايرة_محطات_رصد_زلزالي_صحيح", line) else None,
        "قيمة_طول_عصا_مشي_جبلي": b_folding_trekking_pole_value,
        "عين_طول_عصا_مشي_جبلي": b_folding_trekking_pole_set,
        "وصف_طول_عصا_مشي_جبلي_حقل": lambda a, line:
            b_folding_trekking_pole_value(a, line)["وصف"],
        "قيمة_حصص_تعليم_خط_ديواني": b_diwani_calligraphy_lessons_sessions_value,
        "احضر_حصة_خط_ديواني": b_violin_act,
        "باقي_خط_ديواني_بطاقة": b_violin_metric,
        "قيمة_عدة_رصد_طيور_مهاجرة": b_tripbag_value,
        "جهز_غرض_رصد_طيور": add_amount(
            "لوحة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية", validate_migratory_birdwatching_kit,
            "جاهز", "عدد", "جهز_غرض_رصد_طيور"),
        "ناقص_عدة_رصد_طيور_مهاجرة_لوحة": b_tripbag_metric,
        "قيمة_قاعة_تدريب_رقص_فلكلوري": b_balloon_value,
        "بدل_جاهزية_قاعة_رقص_فلكلوري": b_balloon_act,
        "إجمالي_قاعة_رقص_فلكلوري_بطاقة": b_balloon_metric,
        "قيمة_أدراج_أزرار_صدفية": b_drawers_value,
        "رتب_درج_أزرار_صدفية": add_amount(
            "لوحة_تنظيم_أدراج_أزرار_صدفية_ملونة", validate_pearl_button_drawers,
            "مرتبة", "أدراج", "رتب_درج_أزرار_صدفية"),
        "باقي_أدراج_أزرار_صدفية_لوحة": b_drawers_metric,
        "قيمة_ورش_سلال_خوص": b_pool_value,
        "احضر_ورشة_سلال_خوص": b_pool_act,
        "باقي_ورش_سلال_خوص_بطاقة": b_pool_metric,
        "قيمة_عبوات_عطر_ياسمين": b_jasmine_perfume_bottles_value,
        "وفر_عبوة_عطر_ياسمين": add_amount(
            "لوحة_جرد_عبوات_عطر_ياسمين_تقليدي", validate_jasmine_perfume_bottles,
            "متوفر", "عدد", "وفر_عبوة_عطر_ياسمين"),
        "ناقص_عبوات_عطر_ياسمين_لوحة": b_oilpaint_metric,
        "قيمة_ورش_تجفيف_أعشاب_عطرية": b_coffee_value,
        "احضر_ورشة_تجفيف_أعشاب": b_coffee_act,
        "باقي_ورش_تجفيف_أعشاب_عطرية_بطاقة": b_coffee_metric,
        "قيمة_حفظ_أسماء_جبال_الأطلس": b_proverb_value,
        "تقدم_اسم_جبل": add_amount(
            "لوحة_متابعة_حفظ_أسماء_جبال_الأطلس", validate_atlas_mountains_names_memorization,
            "حفظت", "أسماء", "تقدم_اسم_جبل"),
        "باقي_أسماء_جبال_الأطلس_لوحة": b_proverb_metric,
        "قيمة_منطاد_حراري": b_hallcard_value,
        "بدل_تأكيد_منطاد_حراري": b_hallcard_act,
        "باقي_منطاد_حراري_بطاقة": b_hallcard_metric,
        "قيمة_صفحات_ألبوم_طوابع": b_coins_value,
        "رتب_صفحة_ألبوم_طوابع": add_amount(
            "لوحة_ترتيب_صفحات_ألبوم_طوابع_نادرة", validate_rare_stamp_album_pages,
            "مرتبة", "بطاقات", "رتب_صفحة_ألبوم_طوابع"),
        "باقي_صفحات_ألبوم_طوابع_لوحة": b_coins_metric,
        "قيمة_صالة_بادل": b_badminton_value,
        "بدل_جاهزية_صالة_بادل": b_badminton_act,
        "إجمالي_صالة_بادل_بطاقة": b_badminton_metric,
        "قيمة_عدة_استكشاف_وديان_صخرية": b_rocky_canyon_exploration_kit_value,
        "جهز_غرض_استكشاف_وديان": add_amount(
            "لوحة_تجهيز_عدة_استكشاف_وديان_صخرية", validate_rocky_canyon_exploration_kit,
            "جاهز", "عدد", "جهز_غرض_استكشاف_وديان"),
        "ناقص_عدة_استكشاف_وديان_صخرية_لوحة": b_cave_metric,
        "قيمة_استوديو_دبلجة_أفلام_وثائقية": b_documentary_dubbing_studio_value,
        "بدل_تأكيد_استوديو_دبلجة_أفلام_وثائقية": b_studio_act,
        "إجمالي_دبلجة_أفلام_وثائقية_بطاقة": b_studio_metric,
        "قيمة_لوحة_أجهزة_ضباب": b_solar_pump_value,
        "بدل_تم_فحص_جهاز_ضباب": toggle_done(
            "لوحة_فحص_أجهزة_صنع_ضباب_منزلية", validate_home_mist_maker_check, True),
        "متأخرات_فحص_أجهزة_ضباب_لوحة": b_solar_pump_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_أصباغ_زجاج_معشق_حرفية", stained_glass_pigment_budget_total, 1),
        ("حصة_بند_أصباغ_زجاج_معشق_حرفية", stained_glass_pigment_budget_share, 2),
        ("وصف_بند_أصباغ_زجاج_معشق_حرفية", stained_glass_pigment_budget_label, 2),
        ("فرق_نجوم_ملاحة_سماوية", celestial_star_names_diff, 2),
        ("نسبة_انحراف_سماوي", celestial_star_names_percent, 2),
        ("اتجاه_انحراف_سماوي", celestial_star_names_direction, 2),
        ("تغير_نقاء_هواء_غابات_صنوبر", pine_forest_air_purity_gain, 2),
        ("مستوى_نقاء_هواء_غابات_صنوبر", pine_forest_air_purity_level, 1),
        ("متوسط_نقاء_هواء_غابات_صنوبر", pine_forest_air_purity_average, 1),
        ("مجموع_تسلق_جدران_يوم", indoor_climbing_training_day_total, 2),
        ("حصة_تمرين_تسلق", climbing_training_share, 2),
        ("حالة_تسلق_جدران_يوم", indoor_climbing_training_day_state, 2),
        ("عرض_معرض_ساعات_جيب_قيمة", pocket_watch_shelf_width_dp, 1),
        ("استدارة_بطاقة_دعوة_معرض_نحت_قيمة", wood_sculpture_exhibition_invitation_radius_dp, 1),
        ("حشوة_صف_جدول_تمرين_جمباز_فني_قيمة", artistic_gymnastics_schedule_row_padding_dp, 1),
        ("حجم_أيقونة_شريط_تحرير_بودكاست_وثائقي_قيمة", documentary_podcast_toolbar_icon_size_dp, 1),
        ("نظف_رمز_فني_معايرة_محطات_رصد_زلزالي", normalize_seismic_station_calibration_technician, 1),
        ("هل_رمز_فني_معايرة_محطات_رصد_زلزالي_شكلي", is_valid_seismic_station_calibration_technician, 1),
        ("رقم_رمز_فني_معايرة_محطات_رصد_زلزالي", seismic_station_calibration_technician_number, 1),
        ("وصف_طول_عصا_مشي_جبلي_قابلة_للطي", folding_trekking_pole_length_label, 1),
        ("باقي_عن_مرجع_عصا_مشي_جبلي", folding_trekking_pole_length_left, 1),
        ("حصص_تعليم_خط_ديواني_باقية", diwani_calligraphy_lessons_left, 2),
        ("سعر_حصة_خط_ديواني", diwani_calligraphy_lessons_price, 2),
        ("أغراض_رصد_طيور_ناقصة", migratory_birdwatching_kit_missing, 1),
        ("نسبة_تجهيز_عدة_رصد_طيور_مهاجرة_موسمية", migratory_birdwatching_kit_percent_calc, 1),
        ("إجمالي_استئجار_قاعة_تدريب_رقص_فلكلوري", folk_dance_training_total, 3),
        ("نصيب_قاعة_رقص_فلكلوري", folk_dance_training_share, 3),
        ("أدراج_أزرار_صدفية_باقية", pearl_buttons_left, 1),
        ("نسبة_ترتيب_أدراج_أزرار_صدفية", pearl_buttons_percent, 1),
        ("ورش_سلال_خوص_باقية", palm_frond_basketry_left, 2),
        ("سعر_ورشة_سلال_خوص", palm_frond_basketry_price, 2),
        ("عبوات_عطر_ياسمين_ناقصة", jasmine_perfume_bottles_missing, 1),
        ("نسبة_توفر_عبوات_عطر_ياسمين", jasmine_perfume_bottles_percent, 1),
        ("ورش_تجفيف_أعشاب_عطرية_باقية", aromatic_herb_drying_left, 2),
        ("سعر_ورشة_تجفيف_أعشاب", aromatic_herb_drying_price, 2),
        ("أسماء_جبال_الأطلس_باقية", atlas_mountains_names_memorization_left, 1),
        ("نسبة_حفظ_أسماء_جبال_الأطلس", atlas_mountains_names_memorization_percent, 1),
        ("إجمالي_منطاد_حراري_سياحي", thermal_balloon_tour_trip_total, 2),
        ("باقي_حساب_منطاد_حراري", thermal_balloon_tour_trip_balance, 3),
        ("صفحات_ألبوم_طوابع_باقية", rare_stamp_album_pages_left, 1),
        ("نسبة_ترتيب_صفحات_ألبوم_طوابع_نادرة", rare_stamp_album_pages_percent, 1),
        ("إجمالي_صالة_بادل_جلسات", indoor_padel_court_total, 4),
        ("نصيب_لاعب_بادل", indoor_padel_court_share, 4),
        ("أغراض_استكشاف_وديان_ناقصة", rocky_canyon_exploration_kit_missing, 1),
        ("نسبة_تجهيز_استكشاف_وديان", rocky_canyon_exploration_kit_percent, 1),
        ("إجمالي_حجز_دبلجة_أفلام_وثائقية", documentary_dubbing_studio_total, 3),
        ("نصيب_استوديو_دبلجة_أفلام_وثائقية", documentary_dubbing_studio_share, 3),
        ("فحوص_أجهزة_ضباب_متأخرة", home_mist_maker_check_overdue, 1),
        ("أقرب_فحص_جهاز_ضباب", home_mist_maker_check_next, 1),
        ("مكونات_أندرويد_دي_إف",
         lambda: list(ANDROID_DF_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
