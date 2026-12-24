"""موجة CZ — أندرويد وتصميم: ميزانية أدوات تجليد كتب أثرية بحصة
وتراكمي وهدف حفظ مقامات موسيقية أندلسية محفوظة بفرق ونسبة انحراف ومؤشر
صفاء مياه برك زنابق مزرعة بمستوى وتغير عن أول جلسة وساعات تمرين_مائي
وتمرين_أرضي (Canvas)، منتقيات عرض درج أرشيف صور فوتوغرافية قديمة واستدارة
بطاقة دعوة مهرجان خط عربي وحشوة صف جدول تدريب قفز مظلي حر وحجم أيقونة شريط مزج أصوات طبيعة، حقلا
رمز فني صيانة توربينات رياح بحرية شكلي وطول مجداف قارب تجديف نهري يدوي، وبطاقات ولوحات
زجاجية (كمان شرقي/عدة غوص استكشاف حطام سفن/قاعة تدريب باليه كلاسيكي/أدراج خرز ملون/صناعة فخار ريفي/عبوات حبر خطاطين تقليدي/تحميص بن مختص/حفظ أسماء بحيرات العالم/غواصة سياحية زجاجية/
بطاقات بريدية مصورة قديمة/تنس ريشة/عدة استكشاف كهوف ملحية/تصوير أطعمة مطاعم/أجهزة تنقية هواء
حقلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveCZ.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات والمجدافات حالة وردود من بيانات معطاة، مش حصص
كمان شرقي ولا ورش صناعة فخار ريفي ولا تأجير قاعة تدريب باليه كلاسيكي أو غواصة سياحية زجاجية ولا حجز
تنس ريشة أو تصوير أطعمة مطاعم ولا ورش تحميص بن ولا فحص أجهزة تنقية هواء
حقيقي، ومؤشر الصفاء وساعات التمرين_مائي والتمرين_أرضي أرقام معطاة
مش قياس صفاء فعلي ولا تتبع تدريب. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز فني صيانة توربينات الرياح البحرية تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول مجداف التجديف النهري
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

__all__ = ["WAVE_CZ_ARITY", "WAVE_CZ_CONTAINER", "check_wave_cz",
           "make_wave_cz_builtins", "antique_bookbinding_tools_budget_total",
           "antique_bookbinding_tools_budget_share", "antique_bookbinding_tools_budget_label", "andalusian_maqam_diff",
           "andalusian_maqam_percent", "andalusian_maqam_direction", "water_lily_pond_clarity_gain",
           "water_lily_pond_clarity_level", "water_lily_pond_clarity_average",
           "synchronized_swimming_training_day_total", "water_training_share", "synchronized_swimming_training_day_state",
           "vintage_photo_archive_drawer_width_dp", "calligraphy_festival_invitation_radius_dp",
           "skydiving_training_schedule_row_padding_dp", "nature_sound_mixer_toolbar_icon_size_dp", "normalize_offshore_wind_turbine_technician",
           "is_valid_offshore_wind_turbine_technician", "offshore_wind_turbine_technician_number", "river_rowing_oar_length_label",
           "river_rowing_oar_length_left", "oriental_violin_lessons_left", "oriental_violin_lessons_price",
           "shipwreck_diving_kit_missing", "shipwreck_diving_kit_percent_calc", "classical_ballet_training_total",
           "classical_ballet_training_share", "colored_embroidery_beads_left", "colored_embroidery_beads_percent",
           "rural_pottery_left", "rural_pottery_price",
           "calligraphers_ink_bottles_missing", "calligraphers_ink_bottles_percent", "specialty_coffee_roasting_left",
           "specialty_coffee_roasting_price", "world_lakes_names_memorization_left", "world_lakes_names_memorization_percent",
           "glass_tourist_submarine_trip_total", "glass_tourist_submarine_trip_balance", "vintage_illustrated_postcards_left",
           "vintage_illustrated_postcards_percent", "indoor_badminton_hall_total", "indoor_badminton_hall_share",
           "salt_cave_exploration_kit_missing", "salt_cave_exploration_kit_percent", "restaurant_food_photography_studio_total", "restaurant_food_photography_studio_share", "home_air_purifier_check_overdue", "home_air_purifier_check_next",
           "validate_antique_bookbinding_tools_budget", "validate_andalusian_maqam",
           "validate_water_lily_clarity", "validate_synchronized_swimming_training",
           "validate_shipwreck_diving_kit", "validate_colored_embroidery_bead_drawers",
           "validate_calligraphers_ink_bottles", "validate_world_lakes_names_memorization",
           "validate_vintage_illustrated_postcards", "validate_salt_cave_exploration_kit",
           "validate_home_air_purifier_check", "ANDROID_CZ_COMPONENTS",
           "VINTAGE_PHOTO_ARCHIVE_DRAWER_WIDTHS", "CALLIGRAPHY_FESTIVAL_INVITATION_RADII",
           "SKYDIVING_TRAINING_SCHEDULE_ROW_PADDINGS", "NATURE_SOUND_MIXER_TOOLBAR_ICON_SIZES"]

VINTAGE_PHOTO_ARCHIVE_DRAWER_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("واسعة", 400)]
CALLIGRAPHY_FESTIVAL_INVITATION_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
SKYDIVING_TRAINING_SCHEDULE_ROW_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("واسعة", 24)]
NATURE_SOUND_MIXER_TOOLBAR_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def antique_bookbinding_tools_budget_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def antique_bookbinding_tools_budget_share(count, total):
    """حصة بند أدوات أدوات_تجليد_الكتب_الأثرية بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def antique_bookbinding_tools_budget_label(count, total):
    share = antique_bookbinding_tools_budget_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def andalusian_maqam_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def andalusian_maqam_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def andalusian_maqam_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def water_lily_pond_clarity_gain(first, current):
    """تحسن مؤشر الصفاء عن أول فجر بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def water_lily_pond_clarity_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def water_lily_pond_clarity_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def synchronized_swimming_training_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def water_training_share(playing, notation):
    total = synchronized_swimming_training_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def synchronized_swimming_training_day_state(playing, notation):
    total = synchronized_swimming_training_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def vintage_photo_archive_drawer_width_dp(name):
    return _table(VINTAGE_PHOTO_ARCHIVE_DRAWER_WIDTHS, name)


def calligraphy_festival_invitation_radius_dp(name):
    return _table(CALLIGRAPHY_FESTIVAL_INVITATION_RADII, name)


def skydiving_training_schedule_row_padding_dp(name):
    return _table(SKYDIVING_TRAINING_SCHEDULE_ROW_PADDINGS, name)


def nature_sound_mixer_toolbar_icon_size_dp(name):
    return _table(NATURE_SOUND_MIXER_TOOLBAR_ICON_SIZES, name)


def normalize_offshore_wind_turbine_technician(value):
    """رمز فني توربينات رياح بحرية شكلي ABC123؛ مش عضوية ولا تحقق من جهة."""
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


def is_valid_offshore_wind_turbine_technician(value):
    return normalize_offshore_wind_turbine_technician(value) != ""


def offshore_wind_turbine_technician_number(value):
    code = normalize_offshore_wind_turbine_technician(value)
    return int(code[3:]) if code else -1


def river_rowing_oar_length_label(centimeters):
    """وصف طول مجداف قارب تجديف نهري مدخل يدوياً بالسنتيمتر؛ قياس يدوي بس."""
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


def river_rowing_oar_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def oriental_violin_lessons_left(total, attended):
    return _session_left(total, attended)


def oriental_violin_lessons_price(total_price, total):
    return _session_price(total_price, total)


def classical_ballet_training_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def classical_ballet_training_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(classical_ballet_training_total(amount, price_per_hour, kits)
                   / _num(kits))


def rural_pottery_left(total, attended):
    return _session_left(total, attended)


def rural_pottery_price(total_price, total):
    return _session_price(total_price, total)


def specialty_coffee_roasting_left(total, used):
    return _session_left(total, used)


def specialty_coffee_roasting_price(total_price, total):
    return _session_price(total_price, total)


def glass_tourist_submarine_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def glass_tourist_submarine_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, glass_tourist_submarine_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def indoor_badminton_hall_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def indoor_badminton_hall_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(indoor_badminton_hall_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def restaurant_food_photography_studio_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def restaurant_food_photography_studio_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(restaurant_food_photography_studio_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def shipwreck_diving_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def shipwreck_diving_kit_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def colored_embroidery_beads_left(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[0]


def colored_embroidery_beads_percent(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[1]


def calligraphers_ink_bottles_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def calligraphers_ink_bottles_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def world_lakes_names_memorization_left(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[0]


def world_lakes_names_memorization_percent(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[1]


def vintage_illustrated_postcards_left(items):
    return _left_percent(items, "بطاقات", "مرتبة", "coins", "sorted")[0]


def vintage_illustrated_postcards_percent(items):
    return _left_percent(items, "بطاقات", "مرتبة", "coins", "sorted")[1]


def salt_cave_exploration_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def salt_cave_exploration_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def home_air_purifier_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def home_air_purifier_check_next(items):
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


def validate_antique_bookbinding_tools_budget(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_أدوات_تجليد_كتب_أثرية", line,
                  [("مبلغ", "amount", 0)])
    total = antique_bookbinding_tools_budget_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات أدوات_تجليد_الكتب_الأثرية بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": antique_bookbinding_tools_budget_share(count, total),
                    "تراكمي": antique_bookbinding_tools_budget_share(cumulative, total),
                    "وصف": antique_bookbinding_tools_budget_label(count, total)})
    return out


def validate_andalusian_maqam(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_حفظ_مقامات_موسيقية_أندلسية", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات المقامات_الأندلسية وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات المقامات_الأندلسية لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": andalusian_maqam_diff(goal, done),
                    "نسبة_انحراف": andalusian_maqam_percent(
                        goal, done),
                    "اتجاه": andalusian_maqam_direction(
                        goal, done)})
    return out


def validate_water_lily_clarity(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_صفاء_مياه_برك_زنابق_مائية", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الصفاء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": water_lily_pond_clarity_gain(first, index),
                    "مستوى": water_lily_pond_clarity_level(index)})
    return out


def validate_synchronized_swimming_training(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_تدريب_سباحة_متزامنة_إيقاعية", line,
                  [("تمرين_مائي", "water_training", 0),
                   ("تمرين_أرضي", "land_training", 0)])
    out = []
    for r in words:
        playing, notation = _num(r["تمرين_مائي"]), _num(r["تمرين_أرضي"])
        if playing < 0 or notation < 0:
            raise SahlError(
                "ساعات التمرين_مائي والتمرين_أرضي ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "تمرين_مائي": _norm(playing),
                    "تمرين_أرضي": _norm(notation),
                    "مجموع": synchronized_swimming_training_day_total(playing, notation),
                    "حصة_تمرين_مائي": water_training_share(
                        playing, notation),
                    "حالة": synchronized_swimming_training_day_state(playing, notation)})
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


def validate_shipwreck_diving_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_غوص_استكشاف_حطام_سفن", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض غوص الحطام لازم موجب والجاهز بين صفر والعدد")


def validate_colored_embroidery_bead_drawers(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_أدراج_خرز_تطريز_ملون", "أدراج", "مرتبة",
        "drawers", "sorted", 6,
        "أدراج خيوط التطريز الحريري لازم موجبة والمرتبة بين صفر وعددها")


def validate_calligraphers_ink_bottles(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_عبوات_حبر_خطاطين_تقليدي", "عدد", "متوفر",
        "count", "available", 10,
        "عدد عبوات حبر الخطاطين لازم موجب والمتوفر بين صفر والعدد")


def validate_world_lakes_names_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أسماء_بحيرات_العالم", "أسماء", "حفظت",
        "words", "mastered", 24,
        "أسماء أسماء_البحيرات لازم موجبة والمحفوظة بين صفر وعددها")


def validate_vintage_illustrated_postcards(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_بطاقات_بريدية_مصورة_قديمة", "بطاقات", "مرتبة",
        "coins", "sorted", 20,
        "بطاقات بريدية مصورة قديمة لازم موجبة والمرتبة بين صفر وعددها")


def validate_salt_cave_exploration_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_استكشاف_كهوف_ملحية", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض استكشاف الكهوف الملحية لازم موجب والجاهز بين صفر والعدد")


def validate_home_air_purifier_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_أجهزة_تنقية_هواء_منزلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص الأجهزة_تنقية الشمسية لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_أدوات_تجليد_كتب_أثرية", "antique_bookbinding_tools_budget_value", "antiqueBookbindingToolsBudgetValue", 1, 1),
    ("حدث_ميزانية_أدوات_تجليد_كتب_أثرية", "update_antique_bookbinding_tools_budget", "updateAntiqueBookbindingToolsBudget", 2, 2),
    ("أكبر_بند_أدوات_تجليد_كتب_أثرية", "antique_bookbinding_tools_budget_biggest", "antiqueBookbindingToolsBudgetBiggest", 1, 1),
    ("قيمة_هدف_مقامات_أندلسية", "andalusian_maqam_goal_value", "andalusianMaqamGoalValue", 1, 1),
    ("حدث_هدف_مقامات_أندلسية", "update_andalusian_maqam_goal", "updateAndalusianMaqamGoal", 2, 2),
    ("أكبر_فرق_أندلسي", "andalusian_maqam_best", "andalusianMaqamBest", 1, 1),
    ("قيمة_صفاء_مياه_برك_زنابق", "water_lily_pond_clarity_value", "waterLilyPondClarityValue", 1, 1),
    ("حدث_صفاء_مياه_برك_زنابق", "update_water_lily_pond_clarity", "updateWaterLilyPondClarity", 2, 2),
    ("أعلى_صفاء_مياه_برك_زنابق", "water_lily_pond_clarity_top", "waterLilyPondClarityTop", 1, 1),
    ("قيمة_سباحة_متزامنة_يوم", "synchronized_swimming_training_value", "synchronizedSwimmingTrainingValue", 1, 1),
    ("حدث_سباحة_متزامنة", "update_synchronized_swimming_training", "updateSynchronizedSwimmingTraining", 2, 2),
    ("أعلى_سباحة_متزامنة_يوم", "synchronized_swimming_training_peak_day", "synchronizedSwimmingTrainingPeakDay", 1, 1),
    ("قيمة_عرض_أرشيف_صور_قديمة", "vintage_photo_archive_drawer_width_value", "vintagePhotoArchiveDrawerWidthValue", 1, 1),
    ("عين_عرض_أرشيف_صور_قديمة", "set_vintage_photo_archive_drawer_width", "setVintagePhotoArchiveDrawerWidth", 2, 2),
    ("عرض_أرشيف_صور_قديمة_منتقي", "vintage_photo_archive_drawer_width_of", "vintagePhotoArchiveDrawerWidthOf", 1, 1),
    ("قيمة_استدارة_بطاقة_دعوة_مهرجان_خط", "calligraphy_festival_invitation_radius_value", "calligraphyFestivalInvitationRadiusValue", 1, 1),
    ("عين_استدارة_بطاقة_دعوة_مهرجان_خط", "set_calligraphy_festival_invitation_radius", "setCalligraphyFestivalInvitationRadius", 2, 2),
    ("استدارة_بطاقة_دعوة_مهرجان_خط_منتقي", "calligraphy_festival_invitation_radius_of", "calligraphyFestivalInvitationRadiusOf", 1, 1),
    ("قيمة_حشوة_صف_جدول_تدريب_قفز_مظلي_حر", "skydiving_training_schedule_row_padding_value", "skydivingTrainingScheduleRowPaddingValue", 1, 1),
    ("عين_حشوة_صف_جدول_تدريب_قفز_مظلي_حر", "set_skydiving_training_schedule_row_padding", "setSkydivingTrainingScheduleRowPadding", 2, 2),
    ("حشوة_صف_جدول_تدريب_قفز_مظلي_حر_منتقي", "skydiving_training_schedule_row_padding_of", "skydivingTrainingScheduleRowPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_شريط_مزج_أصوات_طبيعة", "nature_sound_mixer_toolbar_icon_size_value", "natureSoundMixerToolbarIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_شريط_مزج_أصوات_طبيعة", "set_nature_sound_mixer_toolbar_icon_size", "setNatureSoundMixerToolbarIconSize", 2, 2),
    ("حجم_أيقونة_شريط_مزج_أصوات_طبيعة_منتقي", "nature_sound_mixer_toolbar_icon_size_of", "natureSoundMixerToolbarIconSizeOf", 1, 1),
    ("قيمة_رمز_فني_صيانة_توربينات_رياح_بحرية", "offshore_wind_turbine_technician_code_value", "offshoreWindTurbineTechnicianCodeValue", 1, 1),
    ("عين_رمز_فني_صيانة_توربينات_رياح_بحرية", "set_offshore_wind_turbine_technician_code", "setOffshoreWindTurbineTechnicianCode", 2, 2),
    ("هل_رمز_فني_صيانة_توربينات_رياح_بحرية_صحيح", "offshore_wind_turbine_technician_code_valid", "offshoreWindTurbineTechnicianCodeValid", 1, 1),
    ("قيمة_طول_مجداف_قارب_تجديف_نهري", "river_rowing_oar_length_value", "riverRowingOarLengthValue", 1, 1),
    ("عين_طول_مجداف_قارب_تجديف_نهري", "set_river_rowing_oar_length", "setRiverRowingOarLength", 2, 2),
    ("وصف_طول_مجداف_قارب_تجديف_نهري_حقل", "river_rowing_oar_length_label_of", "riverRowingOarLengthLabelOf", 1, 1),
    ("قيمة_حصص_تعليم_كمان_شرقي", "oriental_violin_lessons_sessions_value", "orientalViolinLessonsValue", 1, 1),
    ("احضر_حصة_كمان_شرقي", "attend_oriental_violin_lesson", "attendOrientalViolinLessons", 1, 1),
    ("باقي_كمان_شرقي_بطاقة", "oriental_violin_lessons_sessions_left_of", "orientalViolinLessonsLeftOf", 1, 1),
    ("قيمة_عدة_غوص_حطام_سفن", "shipwreck_diving_kit_value", "shipwreckDivingKitValue", 1, 1),
    ("جهز_غرض_غوص_حطام", "prepare_shipwreck_diving_item", "prepareShipwreckDivingItem", 2, 3),
    ("ناقص_عدة_غوص_حطام_سفن_لوحة", "shipwreck_diving_kit_missing_of", "shipwreckDivingKitMissingOf", 1, 1),
    ("قيمة_قاعة_تدريب_باليه_كلاسيكي", "classical_ballet_training_hall_value", "classicalBalletTrainingHallValue", 1, 1),
    ("بدل_جاهزية_قاعة_باليه", "toggle_classical_ballet_training_hall_ready", "toggleClassicalBalletTrainingHallReady", 1, 1),
    ("إجمالي_قاعة_باليه_بطاقة", "classical_ballet_training_hall_total_of", "classicalBalletTrainingHallTotalOf", 1, 1),
    ("قيمة_أدراج_خرز_ملون", "colored_embroidery_bead_drawers_value", "coloredEmbroideryBeadDrawersValue", 1, 1),
    ("رتب_درج_خرز_ملون", "sort_colored_embroidery_bead_drawers", "sortColoredEmbroideryBeadDrawers", 2, 3),
    ("باقي_أدراج_خرز_ملون_لوحة", "colored_bead_drawers_left_of", "coloredEmbroideryBeadDrawersLeftOf", 1, 1),
    ("قيمة_ورش_فخار_ريفي", "rural_pottery_workshops_value", "ruralPotteryValue", 1, 1),
    ("احضر_ورشة_فخار_ريفي", "attend_rural_pottery_lesson", "attendRuralPotteryLesson", 1, 1),
    ("باقي_ورش_فخار_ريفي_بطاقة", "rural_pottery_left_of", "ruralPotteryLeftOf", 1, 1),
    ("قيمة_عبوات_حبر_خطاطين", "calligraphers_ink_bottles_value", "calligraphersInkBottlesValue", 1, 1),
    ("وفر_عبوة_حبر_خطاطين", "stock_calligraphers_ink_bottles", "stockCalligraphersInkBottles", 2, 3),
    ("ناقص_عبوات_حبر_خطاطين_لوحة", "calligraphers_ink_bottles_missing_of", "calligraphersInkBottlesMissingOf", 1, 1),
    ("قيمة_ورش_تحميص_بن_مختص", "specialty_coffee_roasting_lesson_value", "specialtyCoffeeRoastingValue", 1, 1),
    ("احضر_ورشة_تحميص_بن", "attend_specialty_coffee_roasting_workshop", "attendSpecialtyCoffeeRoastingWorkshop", 1, 1),
    ("باقي_ورش_تحميص_بن_مختص_بطاقة", "specialty_coffee_roasting_left_of", "specialtyCoffeeRoastingLeftOf", 1, 1),
    ("قيمة_حفظ_أسماء_بحيرات_العالم", "world_lakes_names_memorization_value", "worldRiversNamesMemorizationValue", 1, 1),
    ("تقدم_اسم_بحيرة", "advance_world_lakes_names_memorization_word", "advanceWorldLakeNamesMemorizationWord", 2, 3),
    ("باقي_أسماء_بحيرات_لوحة", "world_lakes_names_memorization_left_of", "worldRiversNamesMemorizationLeftOf", 1, 1),
    ("قيمة_غواصة_سياحية", "glass_tourist_submarine_trip_value", "glassTouristSubmarineTripValue", 1, 1),
    ("بدل_تأكيد_غواصة_سياحية", "toggle_glass_tourist_submarine_trip_confirm", "toggleGlassTouristSubmarineTripConfirm", 1, 1),
    ("باقي_غواصة_سياحية_بطاقة", "glass_tourist_submarine_trip_balance_of", "glassTouristSubmarineTripBalanceOf", 1, 1),
    ("قيمة_بطاقات_بريدية_مصورة", "vintage_illustrated_postcards_value", "vintageIllustratedPostcardsValue", 1, 1),
    ("رتب_بطاقة_بريدية_مصورة", "sort_vintage_illustrated_postcards", "sortVintageIllustratedPostcards", 2, 3),
    ("باقي_بطاقات_بريدية_مصورة_لوحة", "vintage_illustrated_postcards_left_of", "vintageIllustratedPostcardsLeftOf", 1, 1),
    ("قيمة_صالة_تنس_ريشة", "indoor_badminton_hall_value", "indoorBadmintonHallValue", 1, 1),
    ("بدل_جاهزية_صالة_تنس_ريشة", "toggle_indoor_badminton_hall_ready", "toggleIndoorBadmintonHallReady", 1, 1),
    ("إجمالي_صالة_تنس_ريشة_بطاقة", "indoor_badminton_hall_total_of", "indoorBadmintonHallTotalOf", 1, 1),
    ("قيمة_عدة_استكشاف_كهوف_ملحية", "salt_cave_exploration_kit_value", "saltCaveExplorationKitValue", 1, 1),
    ("جهز_غرض_استكشاف_كهوف", "prepare_salt_cave_item", "prepareSaltCaveExplorationItem", 2, 3),
    ("ناقص_عدة_استكشاف_كهوف_ملحية_لوحة", "salt_cave_exploration_kit_missing_of", "saltCaveExplorationKitMissingOf", 1, 1),
    ("قيمة_استوديو_تصوير_أطعمة_مطاعم", "restaurant_food_photography_studio_value", "restaurantFoodPhotographyStudioValue", 1, 1),
    ("بدل_تأكيد_استوديو_تصوير_أطعمة", "toggle_restaurant_food_photography_studio_confirm", "toggleRestaurantFoodPhotographyStudioConfirm", 1, 1),
    ("إجمالي_تصوير_أطعمة_بطاقة", "restaurant_food_photography_studio_total_of", "restaurantFoodPhotographyStudioTotalOf", 1, 1),
    ("قيمة_لوحة_أجهزة_تنقية", "home_air_purifier_check_value", "homeAirPurifierCheckValue", 1, 1),
    ("بدل_تم_فحص_جهاز_تنقية", "toggle_home_air_purifier_check_done", "toggleHomeAirPurifierCheckDone", 2, 2),
    ("متأخرات_فحص_أجهزة_تنقية_لوحة", "home_air_purifier_check_overdue_of", "homeAirPurifierCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_أدوات_تجليد_كتب_أثرية", "antique_bookbinding_tools_budget_total", "antiqueBookbindingToolsBudgetTotal", 1, 1),
    ("حصة_بند_أدوات_تجليد_كتب_أثرية", "antique_bookbinding_tools_budget_share", "antiqueBookbindingToolsBudgetShare", 2, 2),
    ("وصف_بند_أدوات_تجليد_كتب_أثرية", "antique_bookbinding_tools_budget_label", "antiqueBookbindingToolsBudgetLabel", 2, 2),
    ("فرق_مقامات_أندلسية", "andalusian_maqam_diff", "andalusianMaqamDiff", 2, 2),
    ("نسبة_انحراف_أندلسي", "andalusian_maqam_percent", "andalusianMaqamPercent", 2, 2),
    ("اتجاه_انحراف_أندلسي", "andalusian_maqam_direction", "andalusianMaqamDirection", 2, 2),
    ("تغير_صفاء_مياه_برك_زنابق", "water_lily_pond_clarity_gain", "waterLilyPondClarityGain", 2, 2),
    ("مستوى_صفاء_مياه_برك_زنابق", "water_lily_pond_clarity_level", "waterLilyPondClarityLevel", 1, 1),
    ("متوسط_صفاء_مياه_برك_زنابق", "water_lily_pond_clarity_average", "waterLilyPondClarityAverage", 1, 1),
    ("مجموع_سباحة_متزامنة_يوم", "synchronized_swimming_training_day_total", "synchronizedSwimmingTrainingDayTotal", 2, 2),
    ("حصة_تمرين_مائي", "water_training_share", "waterTrainingShare", 2, 2),
    ("حالة_سباحة_متزامنة_يوم", "synchronized_swimming_training_day_state", "synchronizedSwimmingTrainingDayState", 2, 2),
    ("عرض_أرشيف_صور_قديمة_قيمة", "vintage_photo_archive_drawer_width_dp", "vintagePhotoArchiveDrawerWidthDp", 1, 1),
    ("استدارة_بطاقة_دعوة_مهرجان_خط_قيمة", "calligraphy_festival_invitation_radius_dp", "calligraphyFestivalInvitationRadiusDp", 1, 1),
    ("حشوة_صف_جدول_تدريب_قفز_مظلي_حر_قيمة", "skydiving_training_schedule_row_padding_dp", "skydivingTrainingScheduleRowPaddingDp", 1, 1),
    ("حجم_أيقونة_شريط_مزج_أصوات_طبيعة_قيمة", "nature_sound_mixer_toolbar_icon_size_dp", "natureSoundMixerToolbarIconSizeDp", 1, 1),
    ("نظف_رمز_فني_صيانة_توربينات_رياح_بحرية", "normalize_offshore_wind_turbine_technician_code", "normalizeOffshoreWindTurbineTechnicianCode", 1, 1),
    ("هل_رمز_فني_صيانة_توربينات_رياح_بحرية_شكلي", "is_valid_offshore_wind_turbine_technician_code", "isValidOffshoreWindTurbineTechnicianCode", 1, 1),
    ("رقم_رمز_فني_صيانة_توربينات_رياح_بحرية", "offshore_wind_turbine_technician_code_number", "offshoreWindTurbineTechnicianCodeNumber", 1, 1),
    ("وصف_طول_مجداف_قارب_تجديف_نهري_يدوي", "river_rowing_oar_length_label", "riverRowingOarLengthLabel", 1, 1),
    ("باقي_عن_مرجع_مجداف_تجديف_نهري", "river_rowing_oar_length_left", "riverRowingOarLengthLeft", 1, 1),
    ("حصص_تعليم_كمان_شرقي_باقية", "oriental_violin_lessons_sessions_remaining", "orientalViolinLessonsSessionsLeft", 2, 2),
    ("سعر_حصة_كمان_شرقي", "oriental_violin_lessons_class_price", "orientalViolinLessonsSessionPrice", 2, 2),
    ("أغراض_غوص_حطام_ناقصة", "shipwreck_diving_items_missing", "shipwreck_divingItemsMissing", 1, 1),
    ("نسبة_تجهيز_عدة_غوص_استكشاف_حطام_سفن", "shipwreck_diving_kit_percent", "shipwreckDivingKitPercent", 1, 1),
    ("إجمالي_استئجار_قاعة_تدريب_باليه_كلاسيكي", "classical_ballet_training_hall_total", "classicalBalletTrainingHallTotal", 3, 3),
    ("نصيب_قاعة_باليه", "classical_ballet_training_hall_share", "classicalBalletTrainingHallShare", 3, 3),
    ("أدراج_خرز_ملون_باقية", "colored_bead_drawers_left", "coloredEmbroideryBeadDrawersLeft", 1, 1),
    ("نسبة_ترتيب_أدراج_خرز_ملون", "colored_bead_drawers_percent", "coloredEmbroideryBeadDrawersPercent", 1, 1),
    ("ورش_فخار_ريفي_باقية", "rural_pottery_left", "ruralPotteryLeft", 2, 2),
    ("سعر_ورشة_فخار_ريفي", "rural_pottery_price", "ruralPotteryPrice", 2, 2),
    ("عبوات_حبر_خطاطين_ناقصة", "calligraphers_ink_bottles_missing", "calligraphersInkBottlesMissing", 1, 1),
    ("نسبة_توفر_عبوات_حبر_خطاطين", "calligraphers_ink_bottles_stock_percent", "calligraphersInkBottlesStockPercent", 1, 1),
    ("ورش_تحميص_بن_مختص_باقية", "specialty_coffee_roasting_workshops_left", "specialtyCoffeeRoastingWorkshopsLeft", 2, 2),
    ("سعر_ورشة_تحميص_بن", "specialty_coffee_roasting_workshop_price", "specialtyCoffeeRoastingWorkshopPrice", 2, 2),
    ("أسماء_بحيرات_باقية", "world_lakes_names_memorization_words_left", "worldRiversNamesMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أسماء_بحيرات_العالم", "world_lakes_names_memorization_percent", "worldRiversNamesMemorizationPercent", 1, 1),
    ("إجمالي_غواصة_سياحية_زجاجية", "glass_tourist_submarine_trip_total", "glassTouristSubmarineTripTotal", 2, 2),
    ("باقي_حساب_غواصة_سياحية", "glass_tourist_submarine_trip_balance", "glassTouristSubmarineTripBalance", 3, 3),
    ("بطاقات_بريدية_مصورة_باقية", "vintage_illustrated_postcards_left", "vintageIllustratedPostcardsLeft", 1, 1),
    ("نسبة_ترتيب_بطاقات_بريدية_مصورة_قديمة", "vintage_illustrated_postcards_percent", "vintageIllustratedPostcardsPercent", 1, 1),
    ("إجمالي_صالة_تنس_ريشة_جلسات", "indoor_badminton_hall_total", "indoorBadmintonHallTotal", 4, 4),
    ("نصيب_لاعب_تنس_ريشة", "indoor_badminton_hall_player_share", "indoorBadmintonParticipantShare", 4, 4),
    ("أغراض_استكشاف_كهوف_ناقصة", "salt_cave_items_missing", "saltCaveExplorationItemsMissing", 1, 1),
    ("نسبة_تجهيز_استكشاف_كهوف", "salt_cave_exploration_kit_percent", "saltCaveExplorationKitPercent", 1, 1),
    ("إجمالي_حجز_تصوير_أطعمة", "restaurant_food_photography_studio_total", "restaurantFoodPhotographyStudioTotal", 3, 3),
    ("نصيب_استوديو_تصوير_أطعمة_مطاعم", "restaurant_food_photography_studio_share", "restaurantFoodPhotographyStudioShare", 3, 3),
    ("فحوص_أجهزة_تنقية_متأخرة", "home_air_purifier_checks_overdue", "homeAirPurifierChecksOverdue", 1, 1),
    ("أقرب_فحص_جهاز_تنقية", "home_air_purifier_check_next", "homeAirPurifierCheckNext", 1, 1),
    ("مكونات_أندرويد_سي_زد", "android_cz_components", "androidCzComponents", 0, 0),
]
WAVE_CZ_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_CZ_ARITY[_ar] = (_lo, _hi, f"SahlWaveCZ.{_java}")
    WAVE_CZ_ARITY[_en] = (_lo, _hi, f"SahlWaveCZ.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_أدوات_تجليد_كتب_أثرية", "antique_bookbinding_tools_budget_cost_chart", "antiqueBookbindingToolsBudgetCostChart"),
    ("رسم_هدف_حفظ_مقامات_موسيقية_أندلسية", "andalusian_maqam_goal_chart", "andalusianMaqamGoalChart"),
    ("رسم_مؤشر_صفاء_مياه_برك_زنابق_مائية", "water_lily_pond_clarity_chart", "waterLilyPondClarityChart"),
    ("رسم_ساعات_تدريب_سباحة_متزامنة_إيقاعية", "synchronized_swimming_training_chart", "synchronizedSwimmingTrainingChart"),
    ("منتقي_عرض_درج_أرشيف_صور_فوتوغرافية_قديمة", "vintage_photo_archive_drawer_width_picker", "vintagePhotoArchiveDrawerWidthPicker"),
    ("منتقي_استدارة_بطاقة_دعوة_مهرجان_خط_عربي", "calligraphy_festival_invitation_radius_picker", "calligraphyFestivalInvitationRadiusPicker"),
    ("منتقي_حشوة_صف_جدول_تدريب_قفز_مظلي_حر", "skydiving_training_schedule_row_padding_picker", "skydivingTrainingScheduleRowPaddingPicker"),
    ("منتقي_حجم_أيقونة_شريط_مزج_أصوات_طبيعة", "nature_sound_mixer_toolbar_icon_size_picker", "natureSoundMixerToolbarIconSizePicker"),
    ("حقل_رمز_فني_صيانة_توربينات_رياح_بحرية", "offshore_wind_turbine_technician_code_input", "offshoreWindTurbineTechnicianCodeInput"),
    ("حقل_طول_مجداف_قارب_تجديف_نهري_يدوي", "river_rowing_oar_length_input", "riverRowingOarLengthInput"),
    ("بطاقة_حصص_تعليم_كمان_شرقي", "oriental_violin_lessons_sessions_card", "orientalViolinLessonsCard"),
    ("لوحة_تجهيز_عدة_غوص_استكشاف_حطام_سفن", "shipwreck_diving_kit_board", "shipwreckDivingKitBoard"),
    ("بطاقة_استئجار_قاعة_تدريب_باليه_كلاسيكي", "classical_ballet_training_hall_card", "classicalBalletTrainingHallCard"),
    ("لوحة_تنظيم_أدراج_خرز_تطريز_ملون", "colored_embroidery_bead_drawers_board", "coloredEmbroideryBeadDrawersBoard"),
    ("بطاقة_ورش_صناعة_فخار_ريفي", "rural_pottery_workshops_card", "ruralPotteryCard"),
    ("لوحة_جرد_عبوات_حبر_خطاطين_تقليدي", "calligraphers_ink_bottles_board", "calligraphersInkBottlesBoard"),
    ("بطاقة_ورش_تحميص_بن_مختص", "specialty_coffee_roasting_workshop_card", "specialtyCoffeeRoastingWorkshopCard"),
    ("لوحة_متابعة_حفظ_أسماء_بحيرات_العالم", "world_lakes_names_memorization_board", "worldRiversNamesMemorizationBoard"),
    ("بطاقة_رحلة_غواصة_سياحية_زجاجية", "glass_tourist_submarine_trip_card", "glassTouristSubmarineTripCard"),
    ("لوحة_ترتيب_بطاقات_بريدية_مصورة_قديمة", "vintage_illustrated_postcards_board", "vintageIllustratedPostcardsBoard"),
    ("بطاقة_حجز_صالة_تنس_ريشة_داخلية", "indoor_badminton_hall_card", "indoorBadmintonHallCard"),
    ("لوحة_تجهيز_عدة_استكشاف_كهوف_ملحية", "salt_cave_exploration_kit_board", "saltCaveExplorationKitBoard"),
    ("بطاقة_حجز_استوديو_تصوير_أطعمة_مطاعم", "restaurant_food_photography_studio_hall_card", "restaurantFoodPhotographyStudioCard"),
    ("لوحة_فحص_أجهزة_تنقية_هواء_منزلية", "home_air_purifier_check_board", "homeAirPurifierCheckBoard"),
]
WAVE_CZ_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_CZ_CONTAINER[_ar] = f"SahlWaveCZ.{_java}"
    WAVE_CZ_CONTAINER[_en] = f"SahlWaveCZ.{_java}"
ANDROID_CZ_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_cz(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات CZ."""
    list_checks = {
        "رسم_ميزانية_أدوات_تجليد_كتب_أثرية": validate_antique_bookbinding_tools_budget,
        "antique_bookbinding_tools_budget_cost_chart": validate_antique_bookbinding_tools_budget,
        "رسم_هدف_حفظ_مقامات_موسيقية_أندلسية": validate_andalusian_maqam,
        "andalusian_maqam_goal_chart": validate_andalusian_maqam,
        "رسم_مؤشر_صفاء_مياه_برك_زنابق_مائية": validate_water_lily_clarity,
        "water_lily_pond_clarity_chart": validate_water_lily_clarity,
        "رسم_ساعات_تدريب_سباحة_متزامنة_إيقاعية": validate_synchronized_swimming_training,
        "synchronized_swimming_training_chart": validate_synchronized_swimming_training,
        "لوحة_تجهيز_عدة_غوص_استكشاف_حطام_سفن": validate_shipwreck_diving_kit,
        "shipwreck_diving_kit_board": validate_shipwreck_diving_kit,
        "لوحة_تنظيم_أدراج_خرز_تطريز_ملون": validate_colored_embroidery_bead_drawers,
        "colored_embroidery_bead_drawers_board": validate_colored_embroidery_bead_drawers,
        "لوحة_جرد_عبوات_حبر_خطاطين_تقليدي": validate_calligraphers_ink_bottles,
        "calligraphers_ink_bottles_board": validate_calligraphers_ink_bottles,
        "لوحة_متابعة_حفظ_أسماء_بحيرات_العالم": validate_world_lakes_names_memorization,
        "world_lakes_names_memorization_board": validate_world_lakes_names_memorization,
        "لوحة_ترتيب_بطاقات_بريدية_مصورة_قديمة": validate_vintage_illustrated_postcards,
        "vintage_illustrated_postcards_board": validate_vintage_illustrated_postcards,
        "لوحة_تجهيز_عدة_استكشاف_كهوف_ملحية": validate_salt_cave_exploration_kit,
        "salt_cave_exploration_kit_board": validate_salt_cave_exploration_kit,
        "لوحة_فحص_أجهزة_تنقية_هواء_منزلية": validate_home_air_purifier_check,
        "home_air_purifier_check_board": validate_home_air_purifier_check,
    }
    option_checks = {
        "منتقي_عرض_درج_أرشيف_صور_فوتوغرافية_قديمة": lambda v: vintage_photo_archive_drawer_width_dp(v) >= 0,
        "vintage_photo_archive_drawer_width_picker":
            lambda v: vintage_photo_archive_drawer_width_dp(v) >= 0,
        "منتقي_استدارة_بطاقة_دعوة_مهرجان_خط_عربي": lambda v: calligraphy_festival_invitation_radius_dp(v) >= 0,
        "calligraphy_festival_invitation_radius_picker": lambda v: calligraphy_festival_invitation_radius_dp(v) >= 0,
        "منتقي_حشوة_صف_جدول_تدريب_قفز_مظلي_حر": lambda v: skydiving_training_schedule_row_padding_dp(v) >= 0,
        "skydiving_training_schedule_row_padding_picker": lambda v: skydiving_training_schedule_row_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_شريط_مزج_أصوات_طبيعة": lambda v: nature_sound_mixer_toolbar_icon_size_dp(v) >= 0,
        "nature_sound_mixer_toolbar_icon_size_picker": lambda v: nature_sound_mixer_toolbar_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_تعليم_كمان_شرقي", "oriental_violin_lessons_sessions_card"), 1,
         lambda v: v > 0, "حصص الكمان البلدي لازم تكون موجبة"),
        (("بطاقة_استئجار_قاعة_تدريب_باليه_كلاسيكي", "classical_ballet_training_hall_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار قاعة باليه فرقة الباليه لازم 1..12"),
        (("بطاقة_ورش_صناعة_فخار_ريفي", "rural_pottery_workshops_card"), 1,
         lambda v: v > 0, "ورش صناعة فخار الفخار_ريفي لازم تكون موجبة"),
        (("بطاقة_ورش_تحميص_بن_مختص", "specialty_coffee_roasting_workshop_card"), 1,
         lambda v: v > 0, "ورش البن الطبيعية لازم تكون موجبة"),
        (("بطاقة_رحلة_غواصة_سياحية_زجاجية", "glass_tourist_submarine_trip_card"), 1,
         lambda v: 1 <= v <= 30, "ركاب رحلة الغواصة الجبلي لازم 1..30"),
        (("بطاقة_حجز_صالة_تنس_ريشة_داخلية", "indoor_badminton_hall_card"), 1,
         lambda v: 1 <= v <= 40, "مشاركو صالة تنس الريشة لازم 1..40"),
        (("بطاقة_حجز_استوديو_تصوير_أطعمة_مطاعم", "restaurant_food_photography_studio_hall_card"), 1,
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
                if name in ("حقل_رمز_فني_صيانة_توربينات_رياح_بحرية",
                            "offshore_wind_turbine_technician_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_offshore_wind_turbine_technician(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_فني_صيانة_توربينات_رياح_بحرية رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_مجداف_قارب_تجديف_نهري_يدوي",
                            "river_rowing_oar_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول مجداف التجديف النهري اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_cz_builtins(out=None, call_value=None):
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
     b_files_top) = chart("رسم_ميزانية_أدوات_تجليد_كتب_أثرية",
                        validate_antique_bookbinding_tools_budget, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_حفظ_مقامات_موسيقية_أندلسية",
                          validate_andalusian_maqam, "فرق")
    (b_air, b_calm_index_value, b_air_update,
     b_calm_index_top) = chart("رسم_مؤشر_صفاء_مياه_برك_زنابق_مائية",
                         validate_water_lily_clarity, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_تدريب_سباحة_متزامنة_إيقاعية",
                           validate_synchronized_swimming_training, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_درج_أرشيف_صور_فوتوغرافية_قديمة",
                                   VINTAGE_PHOTO_ARCHIVE_DRAWER_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_بطاقة_دعوة_مهرجان_خط_عربي",
                                 CALLIGRAPHY_FESTIVAL_INVITATION_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_صف_جدول_تدريب_قفز_مظلي_حر", SKYDIVING_TRAINING_SCHEDULE_ROW_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_شريط_مزج_أصوات_طبيعة",
                                NATURE_SOUND_MIXER_TOOLBAR_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_pigeon(a, line):
        arity(a, 1, 3, "حقل_رمز_فني_صيانة_توربينات_رياح_بحرية", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_offshore_wind_turbine_technician(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز فني صيانة توربينات الرياح البحرية لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_فني_صيانة_توربينات_رياح_بحرية: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_فني_صيانة_توربينات_رياح_بحرية", title=title,
                      value=value, __cb=cb)

    def b_pigeon_set(a, line):
        arity(a, 2, 2, "عين_رمز_فني_صيانة_توربينات_رياح_بحرية", line)
        h = as_handle(a[0], ("حقل_رمز_فني_صيانة_توربينات_رياح_بحرية",),
                      "عين_رمز_فني_صيانة_توربينات_رياح_بحرية", line)
        raw = _text(a[1])
        value = normalize_offshore_wind_turbine_technician(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز فني صيانة توربينات الرياح البحرية لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_length(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول مجداف التجديف النهري لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول مجداف التجديف النهري اليدوي لازم 80..200", line)
        return _norm(v)

    def _length_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": river_rowing_oar_length_label(v),
                "باقي": river_rowing_oar_length_left(v), "مدخلة": True}

    def b_river_rowing_oar(a, line):
        arity(a, 1, 3, "حقل_طول_مجداف_قارب_تجديف_نهري_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_length(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_مجداف_قارب_تجديف_نهري_يدوي: {title} = "
             f"{_length_dict(v)['وصف']}]")
        return handle("حقل_طول_مجداف_قارب_تجديف_نهري_يدوي", title=title,
                      value=v, __cb=cb)

    def b_river_rowing_oar_value(a, line):
        arity(a, 1, 1, "قيمة_طول_مجداف_قارب_تجديف_نهري", line)
        h = as_handle(a[0], ("حقل_طول_مجداف_قارب_تجديف_نهري_يدوي",),
                      "قيمة_طول_مجداف_قارب_تجديف_نهري", line)
        return _length_dict(h["value"])

    def b_river_rowing_oar_set(a, line):
        arity(a, 2, 2, "عين_طول_مجداف_قارب_تجديف_نهري", line)
        h = as_handle(a[0], ("حقل_طول_مجداف_قارب_تجديف_نهري_يدوي",),
                      "عين_طول_مجداف_قارب_تجديف_نهري", line)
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
        "لوحة_تجهيز_عدة_غوص_استكشاف_حطام_سفن", validate_shipwreck_diving_kit, shipwreck_diving_kit_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_أدراج_خرز_تطريز_ملون", validate_colored_embroidery_bead_drawers, colored_embroidery_beads_left)
    (b_oilpaint, b_calligraphers_ink_bottles_value, b_oilpaint_metric) = board(
        "لوحة_جرد_عبوات_حبر_خطاطين_تقليدي", validate_calligraphers_ink_bottles, calligraphers_ink_bottles_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أسماء_بحيرات_العالم", validate_world_lakes_names_memorization, world_lakes_names_memorization_left)
    (b_coins, b_coins_value, b_coins_metric) = board(
        "لوحة_ترتيب_بطاقات_بريدية_مصورة_قديمة", validate_vintage_illustrated_postcards, vintage_illustrated_postcards_left)
    (b_cave, b_salt_cave_exploration_kit_value, b_cave_metric) = board(
        "لوحة_تجهيز_عدة_استكشاف_كهوف_ملحية", validate_salt_cave_exploration_kit, salt_cave_exploration_kit_missing)
    (b_solar_pump, b_solar_pump_value, b_solar_pump_metric) = board(
        "لوحة_فحص_أجهزة_تنقية_هواء_منزلية", validate_home_air_purifier_check,
        home_air_purifier_check_overdue)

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
        if kind == "بطاقة_حصص_تعليم_كمان_شرقي":
            need(_num(s["حصص"]) > 0,
                 "حصص الكمان البلدي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص الكمان البلدي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص الكمان البلدي ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_قاعة_تدريب_باليه_كلاسيكي":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار قاعة باليه فرقة الباليه لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض القاعة تدريب باليه كلاسيكي وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_صناعة_فخار_ريفي":
            need(_num(s["حصص"]) > 0,
                 "ورش صناعة فخار الفخار_ريفي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش صناعة فخار الفخار_ريفي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش صناعة فخار الفخار_ريفي ماينفعش سالباً")
        elif kind == "بطاقة_ورش_تحميص_بن_مختص":
            need(_num(s["حصص"]) > 0,
                 "ورش البن الطبيعية لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش البن الطبيعية المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش البن الطبيعية ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_غواصة_سياحية_زجاجية":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "ركاب رحلة الغواصة الجبلي لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة المركب الشراعي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= glass_tourist_submarine_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_صالة_تنس_ريشة_داخلية":
            need(1 <= _num(s["مشاركون"]) <= 40,
                 "مشاركو صالة تنس الريشة لازم 1..40")
            need(_num(s["سعر_مشارك"]) >= 0
                 and _num(s["جلسات"]) >= 0
                 and _num(s["سعر_جلسة"]) >= 0,
                 "أسعار صالة تنس الريشة وجلساتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_استوديو_تصوير_أطعمة_مطاعم":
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

    (b_violin, b_oriental_violin_lessons_sessions_value, b_violin_act,
     b_violin_metric) = card(
        "بطاقة_حصص_تعليم_كمان_شرقي",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": oriental_violin_lessons_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": oriental_violin_lessons_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: oriental_violin_lessons_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_balloon, b_balloon_value, b_balloon_act,
     b_balloon_metric) = card(
        "بطاقة_استئجار_قاعة_تدريب_باليه_كلاسيكي",
        ["ساعات", "سعر_ساعة", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": classical_ballet_training_total(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "نصيب_استوديو": classical_ballet_training_share(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: classical_ballet_training_total(s["ساعات"], s["سعر_ساعة"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_صناعة_فخار_ريفي",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": rural_pottery_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": rural_pottery_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: rural_pottery_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_coffee, b_coffee_value, b_coffee_act,
     b_coffee_metric) = card(
        "بطاقة_ورش_تحميص_بن_مختص",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": specialty_coffee_roasting_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_تحميص_بن": specialty_coffee_roasting_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: specialty_coffee_roasting_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_غواصة_سياحية_زجاجية",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": glass_tourist_submarine_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": glass_tourist_submarine_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       glass_tourist_submarine_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: glass_tourist_submarine_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_badminton, b_badminton_value, b_badminton_act,
     b_badminton_metric) = card(
        "بطاقة_حجز_صالة_تنس_ريشة_داخلية",
        ["مشاركون", "سعر_مشارك", "جلسات", "سعر_جلسة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مشاركون": int(_num(s["مشاركون"])),
                   "جلسات": int(_num(s["جلسات"])),
                   "إجمالي": indoor_badminton_hall_total(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "نصيب_مشارك": indoor_badminton_hall_share(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: indoor_badminton_hall_total(s["مشاركون"], s["سعر_مشارك"],
                              s["جلسات"], s["سعر_جلسة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_restaurant_food_photography_studio_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_استوديو_تصوير_أطعمة_مطاعم",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": restaurant_food_photography_studio_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_صالة": restaurant_food_photography_studio_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: restaurant_food_photography_studio_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_أدوات_تجليد_كتب_أثرية"),
        (b_goal, "رسم_هدف_حفظ_مقامات_موسيقية_أندلسية"),
        (b_air, "رسم_مؤشر_صفاء_مياه_برك_زنابق_مائية"),
        (b_power, "رسم_ساعات_تدريب_سباحة_متزامنة_إيقاعية"),
        (b_grid, "منتقي_عرض_درج_أرشيف_صور_فوتوغرافية_قديمة"),
        (b_badge, "منتقي_استدارة_بطاقة_دعوة_مهرجان_خط_عربي"),
        (b_header, "منتقي_حشوة_صف_جدول_تدريب_قفز_مظلي_حر"),
        (b_playing, "منتقي_حجم_أيقونة_شريط_مزج_أصوات_طبيعة"),
        (b_pigeon, "حقل_رمز_فني_صيانة_توربينات_رياح_بحرية"),
        (b_river_rowing_oar, "حقل_طول_مجداف_قارب_تجديف_نهري_يدوي"),
        (b_violin, "بطاقة_حصص_تعليم_كمان_شرقي"),
        (b_tripbag, "لوحة_تجهيز_عدة_غوص_استكشاف_حطام_سفن"),
        (b_balloon, "بطاقة_استئجار_قاعة_تدريب_باليه_كلاسيكي"),
        (b_drawers, "لوحة_تنظيم_أدراج_خرز_تطريز_ملون"),
        (b_pool, "بطاقة_ورش_صناعة_فخار_ريفي"),
        (b_oilpaint, "لوحة_جرد_عبوات_حبر_خطاطين_تقليدي"),
        (b_coffee, "بطاقة_ورش_تحميص_بن_مختص"),
        (b_proverb, "لوحة_متابعة_حفظ_أسماء_بحيرات_العالم"),
        (b_hallcard, "بطاقة_رحلة_غواصة_سياحية_زجاجية"),
        (b_coins, "لوحة_ترتيب_بطاقات_بريدية_مصورة_قديمة"),
        (b_badminton, "بطاقة_حجز_صالة_تنس_ريشة_داخلية"),
        (b_cave, "لوحة_تجهيز_عدة_استكشاف_كهوف_ملحية"),
        (b_studio, "بطاقة_حجز_استوديو_تصوير_أطعمة_مطاعم"),
        (b_solar_pump, "لوحة_فحص_أجهزة_تنقية_هواء_منزلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_أدوات_تجليد_كتب_أثرية": b_files_value,
        "حدث_ميزانية_أدوات_تجليد_كتب_أثرية": b_files_update,
        "أكبر_بند_أدوات_تجليد_كتب_أثرية": b_files_top,
        "قيمة_هدف_مقامات_أندلسية": b_goal_value,
        "حدث_هدف_مقامات_أندلسية": b_goal_update,
        "أكبر_فرق_أندلسي": b_goal_top,
        "قيمة_صفاء_مياه_برك_زنابق": b_calm_index_value,
        "حدث_صفاء_مياه_برك_زنابق": b_air_update,
        "أعلى_صفاء_مياه_برك_زنابق": b_calm_index_top,
        "قيمة_سباحة_متزامنة_يوم": b_power_value,
        "حدث_سباحة_متزامنة": b_power_update,
        "أعلى_سباحة_متزامنة_يوم": b_power_top,
        "قيمة_عرض_أرشيف_صور_قديمة": b_grid_value,
        "عين_عرض_أرشيف_صور_قديمة": b_grid_set,
        "عرض_أرشيف_صور_قديمة_منتقي": derived(b_grid_value,
                                     vintage_photo_archive_drawer_width_dp),
        "قيمة_استدارة_بطاقة_دعوة_مهرجان_خط": b_badge_value,
        "عين_استدارة_بطاقة_دعوة_مهرجان_خط": b_badge_set,
        "استدارة_بطاقة_دعوة_مهرجان_خط_منتقي": derived(b_badge_value, calligraphy_festival_invitation_radius_dp),
        "قيمة_حشوة_صف_جدول_تدريب_قفز_مظلي_حر": b_header_value,
        "عين_حشوة_صف_جدول_تدريب_قفز_مظلي_حر": b_header_set,
        "حشوة_صف_جدول_تدريب_قفز_مظلي_حر_منتقي": derived(b_header_value, skydiving_training_schedule_row_padding_dp),
        "قيمة_حجم_أيقونة_شريط_مزج_أصوات_طبيعة": b_playing_value,
        "عين_حجم_أيقونة_شريط_مزج_أصوات_طبيعة": b_playing_set,
        "حجم_أيقونة_شريط_مزج_أصوات_طبيعة_منتقي": derived(b_playing_value, nature_sound_mixer_toolbar_icon_size_dp),
        "قيمة_رمز_فني_صيانة_توربينات_رياح_بحرية": lambda a, line: as_handle(
            a[0], ("حقل_رمز_فني_صيانة_توربينات_رياح_بحرية",), "قيمة_رمز_فني_صيانة_توربينات_رياح_بحرية",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_فني_صيانة_توربينات_رياح_بحرية",
                                        line) else None,
        "عين_رمز_فني_صيانة_توربينات_رياح_بحرية": b_pigeon_set,
        "هل_رمز_فني_صيانة_توربينات_رياح_بحرية_صحيح": lambda a, line: is_valid_offshore_wind_turbine_technician(
            as_handle(a[0], ("حقل_رمز_فني_صيانة_توربينات_رياح_بحرية",),
                      "هل_رمز_فني_صيانة_توربينات_رياح_بحرية_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_فني_صيانة_توربينات_رياح_بحرية_صحيح", line) else None,
        "قيمة_طول_مجداف_قارب_تجديف_نهري": b_river_rowing_oar_value,
        "عين_طول_مجداف_قارب_تجديف_نهري": b_river_rowing_oar_set,
        "وصف_طول_مجداف_قارب_تجديف_نهري_حقل": lambda a, line:
            b_river_rowing_oar_value(a, line)["وصف"],
        "قيمة_حصص_تعليم_كمان_شرقي": b_oriental_violin_lessons_sessions_value,
        "احضر_حصة_كمان_شرقي": b_violin_act,
        "باقي_كمان_شرقي_بطاقة": b_violin_metric,
        "قيمة_عدة_غوص_حطام_سفن": b_tripbag_value,
        "جهز_غرض_غوص_حطام": add_amount(
            "لوحة_تجهيز_عدة_غوص_استكشاف_حطام_سفن", validate_shipwreck_diving_kit,
            "جاهز", "عدد", "جهز_غرض_غوص_حطام"),
        "ناقص_عدة_غوص_حطام_سفن_لوحة": b_tripbag_metric,
        "قيمة_قاعة_تدريب_باليه_كلاسيكي": b_balloon_value,
        "بدل_جاهزية_قاعة_باليه": b_balloon_act,
        "إجمالي_قاعة_باليه_بطاقة": b_balloon_metric,
        "قيمة_أدراج_خرز_ملون": b_drawers_value,
        "رتب_درج_خرز_ملون": add_amount(
            "لوحة_تنظيم_أدراج_خرز_تطريز_ملون", validate_colored_embroidery_bead_drawers,
            "مرتبة", "أدراج", "رتب_درج_خرز_ملون"),
        "باقي_أدراج_خرز_ملون_لوحة": b_drawers_metric,
        "قيمة_ورش_فخار_ريفي": b_pool_value,
        "احضر_ورشة_فخار_ريفي": b_pool_act,
        "باقي_ورش_فخار_ريفي_بطاقة": b_pool_metric,
        "قيمة_عبوات_حبر_خطاطين": b_calligraphers_ink_bottles_value,
        "وفر_عبوة_حبر_خطاطين": add_amount(
            "لوحة_جرد_عبوات_حبر_خطاطين_تقليدي", validate_calligraphers_ink_bottles,
            "متوفر", "عدد", "وفر_عبوة_حبر_خطاطين"),
        "ناقص_عبوات_حبر_خطاطين_لوحة": b_oilpaint_metric,
        "قيمة_ورش_تحميص_بن_مختص": b_coffee_value,
        "احضر_ورشة_تحميص_بن": b_coffee_act,
        "باقي_ورش_تحميص_بن_مختص_بطاقة": b_coffee_metric,
        "قيمة_حفظ_أسماء_بحيرات_العالم": b_proverb_value,
        "تقدم_اسم_بحيرة": add_amount(
            "لوحة_متابعة_حفظ_أسماء_بحيرات_العالم", validate_world_lakes_names_memorization,
            "حفظت", "أسماء", "تقدم_اسم_بحيرة"),
        "باقي_أسماء_بحيرات_لوحة": b_proverb_metric,
        "قيمة_غواصة_سياحية": b_hallcard_value,
        "بدل_تأكيد_غواصة_سياحية": b_hallcard_act,
        "باقي_غواصة_سياحية_بطاقة": b_hallcard_metric,
        "قيمة_بطاقات_بريدية_مصورة": b_coins_value,
        "رتب_بطاقة_بريدية_مصورة": add_amount(
            "لوحة_ترتيب_بطاقات_بريدية_مصورة_قديمة", validate_vintage_illustrated_postcards,
            "مرتبة", "بطاقات", "رتب_بطاقة_بريدية_مصورة"),
        "باقي_بطاقات_بريدية_مصورة_لوحة": b_coins_metric,
        "قيمة_صالة_تنس_ريشة": b_badminton_value,
        "بدل_جاهزية_صالة_تنس_ريشة": b_badminton_act,
        "إجمالي_صالة_تنس_ريشة_بطاقة": b_badminton_metric,
        "قيمة_عدة_استكشاف_كهوف_ملحية": b_salt_cave_exploration_kit_value,
        "جهز_غرض_استكشاف_كهوف": add_amount(
            "لوحة_تجهيز_عدة_استكشاف_كهوف_ملحية", validate_salt_cave_exploration_kit,
            "جاهز", "عدد", "جهز_غرض_استكشاف_كهوف"),
        "ناقص_عدة_استكشاف_كهوف_ملحية_لوحة": b_cave_metric,
        "قيمة_استوديو_تصوير_أطعمة_مطاعم": b_restaurant_food_photography_studio_value,
        "بدل_تأكيد_استوديو_تصوير_أطعمة": b_studio_act,
        "إجمالي_تصوير_أطعمة_بطاقة": b_studio_metric,
        "قيمة_لوحة_أجهزة_تنقية": b_solar_pump_value,
        "بدل_تم_فحص_جهاز_تنقية": toggle_done(
            "لوحة_فحص_أجهزة_تنقية_هواء_منزلية", validate_home_air_purifier_check, True),
        "متأخرات_فحص_أجهزة_تنقية_لوحة": b_solar_pump_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_أدوات_تجليد_كتب_أثرية", antique_bookbinding_tools_budget_total, 1),
        ("حصة_بند_أدوات_تجليد_كتب_أثرية", antique_bookbinding_tools_budget_share, 2),
        ("وصف_بند_أدوات_تجليد_كتب_أثرية", antique_bookbinding_tools_budget_label, 2),
        ("فرق_مقامات_أندلسية", andalusian_maqam_diff, 2),
        ("نسبة_انحراف_أندلسي", andalusian_maqam_percent, 2),
        ("اتجاه_انحراف_أندلسي", andalusian_maqam_direction, 2),
        ("تغير_صفاء_مياه_برك_زنابق", water_lily_pond_clarity_gain, 2),
        ("مستوى_صفاء_مياه_برك_زنابق", water_lily_pond_clarity_level, 1),
        ("متوسط_صفاء_مياه_برك_زنابق", water_lily_pond_clarity_average, 1),
        ("مجموع_سباحة_متزامنة_يوم", synchronized_swimming_training_day_total, 2),
        ("حصة_تمرين_مائي", water_training_share, 2),
        ("حالة_سباحة_متزامنة_يوم", synchronized_swimming_training_day_state, 2),
        ("عرض_أرشيف_صور_قديمة_قيمة", vintage_photo_archive_drawer_width_dp, 1),
        ("استدارة_بطاقة_دعوة_مهرجان_خط_قيمة", calligraphy_festival_invitation_radius_dp, 1),
        ("حشوة_صف_جدول_تدريب_قفز_مظلي_حر_قيمة", skydiving_training_schedule_row_padding_dp, 1),
        ("حجم_أيقونة_شريط_مزج_أصوات_طبيعة_قيمة", nature_sound_mixer_toolbar_icon_size_dp, 1),
        ("نظف_رمز_فني_صيانة_توربينات_رياح_بحرية", normalize_offshore_wind_turbine_technician, 1),
        ("هل_رمز_فني_صيانة_توربينات_رياح_بحرية_شكلي", is_valid_offshore_wind_turbine_technician, 1),
        ("رقم_رمز_فني_صيانة_توربينات_رياح_بحرية", offshore_wind_turbine_technician_number, 1),
        ("وصف_طول_مجداف_قارب_تجديف_نهري_يدوي", river_rowing_oar_length_label, 1),
        ("باقي_عن_مرجع_مجداف_تجديف_نهري", river_rowing_oar_length_left, 1),
        ("حصص_تعليم_كمان_شرقي_باقية", oriental_violin_lessons_left, 2),
        ("سعر_حصة_كمان_شرقي", oriental_violin_lessons_price, 2),
        ("أغراض_غوص_حطام_ناقصة", shipwreck_diving_kit_missing, 1),
        ("نسبة_تجهيز_عدة_غوص_استكشاف_حطام_سفن", shipwreck_diving_kit_percent_calc, 1),
        ("إجمالي_استئجار_قاعة_تدريب_باليه_كلاسيكي", classical_ballet_training_total, 3),
        ("نصيب_قاعة_باليه", classical_ballet_training_share, 3),
        ("أدراج_خرز_ملون_باقية", colored_embroidery_beads_left, 1),
        ("نسبة_ترتيب_أدراج_خرز_ملون", colored_embroidery_beads_percent, 1),
        ("ورش_فخار_ريفي_باقية", rural_pottery_left, 2),
        ("سعر_ورشة_فخار_ريفي", rural_pottery_price, 2),
        ("عبوات_حبر_خطاطين_ناقصة", calligraphers_ink_bottles_missing, 1),
        ("نسبة_توفر_عبوات_حبر_خطاطين", calligraphers_ink_bottles_percent, 1),
        ("ورش_تحميص_بن_مختص_باقية", specialty_coffee_roasting_left, 2),
        ("سعر_ورشة_تحميص_بن", specialty_coffee_roasting_price, 2),
        ("أسماء_بحيرات_باقية", world_lakes_names_memorization_left, 1),
        ("نسبة_حفظ_أسماء_بحيرات_العالم", world_lakes_names_memorization_percent, 1),
        ("إجمالي_غواصة_سياحية_زجاجية", glass_tourist_submarine_trip_total, 2),
        ("باقي_حساب_غواصة_سياحية", glass_tourist_submarine_trip_balance, 3),
        ("بطاقات_بريدية_مصورة_باقية", vintage_illustrated_postcards_left, 1),
        ("نسبة_ترتيب_بطاقات_بريدية_مصورة_قديمة", vintage_illustrated_postcards_percent, 1),
        ("إجمالي_صالة_تنس_ريشة_جلسات", indoor_badminton_hall_total, 4),
        ("نصيب_لاعب_تنس_ريشة", indoor_badminton_hall_share, 4),
        ("أغراض_استكشاف_كهوف_ناقصة", salt_cave_exploration_kit_missing, 1),
        ("نسبة_تجهيز_استكشاف_كهوف", salt_cave_exploration_kit_percent, 1),
        ("إجمالي_حجز_تصوير_أطعمة", restaurant_food_photography_studio_total, 3),
        ("نصيب_استوديو_تصوير_أطعمة_مطاعم", restaurant_food_photography_studio_share, 3),
        ("فحوص_أجهزة_تنقية_متأخرة", home_air_purifier_check_overdue, 1),
        ("أقرب_فحص_جهاز_تنقية", home_air_purifier_check_next, 1),
        ("مكونات_أندرويد_سي_زد",
         lambda: list(ANDROID_CZ_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
