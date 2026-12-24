"""موجة DJ — أندرويد وتصميم: ميزانية أصباغ نسيج طبيعية تقليدية بحصة
وتراكمي وهدف حفظ أسماء سديم نصف الكرة الجنوبي محفوظة بفرق ونسبة انحراف ومؤشر
صفاء مياه ينابيع جبلية باردة بمستوى وتغير عن أول جلسة وساعات تمرين_مبارزة
وتمرين_لياقة (Canvas)، منتقيات عرض خزانة معرض مخطوطات فلكية أثرية واستدارة
شارة ورشة زجاج منفوخ ملون وحشوة صف جدول مسرح دمى قفازية وحجم أيقونة شريط تحرير مجلة أطفال مصورة، حقلا
رمز فني صيانة منارات ساحلية قديمة شكلي وطول مجداف كانو نهري خشبي، وبطاقات ولوحات
زجاجية (عزف طنبور/عدة تخييم ثلجي شتوي/قاعة بروفات جوقة أندلسية/رفوف أسطوانات شمعية/صناعة صابون غار تقليدي/قوارير زيت مسك طبيعي/ترميم فسيفساء حجرية/حفظ أسماء شلالات العالم الكبرى/قطار جبلي مسنن تراثي/
بطاقات نباتية مضغوطة نادرة/كريكيت/عدة تسلق جليد شتوية/تسجيل بودكاست تراثي/مصابيح زيتية تراثية
منزلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveDJ.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
عزف طنبور ولا ورش صناعة صابون غار تقليدي ولا تأجير قاعة بروفات جوقة أندلسية أو قطار جبلي مسنن تراثي ولا حجز
كريكيت أو تسجيل بودكاست تراثي ولا ورش ترميم فسيفساء ولا فحص مصابيح زيتية تراثية
حقيقي، ومؤشر الصفاء وساعات تمرين المبارزة وتمرين اللياقة أرقام معطاة
مش قياس صفاء فعلي ولا تتبع تدريب. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز فني صيانة المنارات الساحلية القديمة تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول مجداف الكانو النهري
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

__all__ = ["WAVE_DJ_ARITY", "WAVE_DJ_CONTAINER", "check_wave_dj",
           "make_wave_dj_builtins", "natural_textile_dye_budget_total",
           "natural_textile_dye_budget_share", "natural_textile_dye_budget_label", "southern_nebula_names_diff",
           "southern_nebula_names_percent", "southern_nebula_names_direction", "mountain_spring_water_clarity_gain",
           "mountain_spring_water_clarity_level", "mountain_spring_water_clarity_average",
           "historical_fencing_training_day_total", "fencing_drill_share", "historical_fencing_training_day_state",
           "astronomy_manuscript_case_width_dp", "blown_glass_workshop_badge_radius_dp",
           "glove_puppet_theatre_row_padding_dp", "illustrated_children_magazine_toolbar_icon_size_dp", "normalize_coastal_lighthouse_maintenance_technician",
           "is_valid_coastal_lighthouse_maintenance_technician", "coastal_lighthouse_maintenance_technician_number", "river_canoe_paddle_length_label",
           "river_canoe_paddle_length_left", "tanbur_playing_lessons_left", "tanbur_playing_lessons_price",
           "snowy_camping_kit_missing", "snowy_camping_kit_percent_calc", "andalusian_choir_rehearsal_total",
           "andalusian_choir_rehearsal_share", "wax_cylinders_left", "wax_cylinders_percent",
           "laurel_soap_making_left", "laurel_soap_making_price",
           "musk_oil_vials_missing", "musk_oil_vials_percent", "stone_mosaic_restoration_left",
           "stone_mosaic_restoration_price", "world_waterfalls_names_memorization_left", "world_waterfalls_names_memorization_percent",
           "heritage_cog_railway_trip_total", "heritage_cog_railway_trip_balance", "pressed_botanical_cards_left",
           "pressed_botanical_cards_percent", "outdoor_cricket_pitch_total", "outdoor_cricket_pitch_share",
           "ice_climbing_kit_missing", "ice_climbing_kit_percent", "heritage_podcast_studio_total", "heritage_podcast_studio_share", "oil_lamp_check_overdue", "oil_lamp_check_next",
           "validate_natural_textile_dye_budget", "validate_southern_nebula_names",
           "validate_mountain_spring_water_clarity", "validate_historical_fencing_training",
           "validate_snowy_camping_kit", "validate_wax_cylinder_shelves",
           "validate_musk_oil_vials", "validate_world_waterfalls_names_memorization",
           "validate_pressed_botanical_cards", "validate_ice_climbing_kit",
           "validate_oil_lamp_check", "ANDROID_DJ_COMPONENTS",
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
def natural_textile_dye_budget_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def natural_textile_dye_budget_share(count, total):
    """حصة بند أدوات أصباغ_النسيج_الطبيعية_التقليدية بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def natural_textile_dye_budget_label(count, total):
    share = natural_textile_dye_budget_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def southern_nebula_names_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def southern_nebula_names_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def southern_nebula_names_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def mountain_spring_water_clarity_gain(first, current):
    """تحسن مؤشر الصفاء عن أول فجر بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def mountain_spring_water_clarity_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def mountain_spring_water_clarity_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def historical_fencing_training_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def fencing_drill_share(playing, notation):
    total = historical_fencing_training_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def historical_fencing_training_day_state(playing, notation):
    total = historical_fencing_training_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def astronomy_manuscript_case_width_dp(name):
    return _table(ASTRONOMY_MANUSCRIPT_CASE_WIDTHS, name)


def blown_glass_workshop_badge_radius_dp(name):
    return _table(BLOWN_GLASS_WORKSHOP_BADGE_RADII, name)


def glove_puppet_theatre_row_padding_dp(name):
    return _table(GLOVE_PUPPET_THEATRE_ROW_PADDINGS, name)


def illustrated_children_magazine_toolbar_icon_size_dp(name):
    return _table(ILLUSTRATED_CHILDREN_MAGAZINE_TOOLBAR_ICON_SIZES, name)


def normalize_coastal_lighthouse_maintenance_technician(value):
    """رمز فني منارات ساحلية قديمة شكلي ABC123؛ مش عضوية ولا تحقق من جهة."""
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


def is_valid_coastal_lighthouse_maintenance_technician(value):
    return normalize_coastal_lighthouse_maintenance_technician(value) != ""


def coastal_lighthouse_maintenance_technician_number(value):
    code = normalize_coastal_lighthouse_maintenance_technician(value)
    return int(code[3:]) if code else -1


def river_canoe_paddle_length_label(centimeters):
    """وصف طول مجداف كانو نهري مدخل يدوياً بالسنتيمتر؛ قياس يدوي بس."""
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


def river_canoe_paddle_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def tanbur_playing_lessons_left(total, attended):
    return _session_left(total, attended)


def tanbur_playing_lessons_price(total_price, total):
    return _session_price(total_price, total)


def andalusian_choir_rehearsal_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def andalusian_choir_rehearsal_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(andalusian_choir_rehearsal_total(amount, price_per_hour, kits)
                   / _num(kits))


def laurel_soap_making_left(total, attended):
    return _session_left(total, attended)


def laurel_soap_making_price(total_price, total):
    return _session_price(total_price, total)


def stone_mosaic_restoration_left(total, used):
    return _session_left(total, used)


def stone_mosaic_restoration_price(total_price, total):
    return _session_price(total_price, total)


def heritage_cog_railway_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def heritage_cog_railway_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, heritage_cog_railway_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def outdoor_cricket_pitch_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def outdoor_cricket_pitch_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(outdoor_cricket_pitch_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def heritage_podcast_studio_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def heritage_podcast_studio_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(heritage_podcast_studio_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def snowy_camping_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def snowy_camping_kit_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def wax_cylinders_left(items):
    return _left_percent(items, "رفوف", "مرتبة", "drawers", "sorted")[0]


def wax_cylinders_percent(items):
    return _left_percent(items, "رفوف", "مرتبة", "drawers", "sorted")[1]


def musk_oil_vials_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def musk_oil_vials_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def world_waterfalls_names_memorization_left(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[0]


def world_waterfalls_names_memorization_percent(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[1]


def pressed_botanical_cards_left(items):
    return _left_percent(items, "بطاقات", "مرتبة", "coins", "sorted")[0]


def pressed_botanical_cards_percent(items):
    return _left_percent(items, "بطاقات", "مرتبة", "coins", "sorted")[1]


def ice_climbing_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def ice_climbing_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def oil_lamp_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def oil_lamp_check_next(items):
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


def validate_natural_textile_dye_budget(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية", line,
                  [("مبلغ", "amount", 0)])
    total = natural_textile_dye_budget_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات أصباغ_النسيج_الطبيعية_التقليدية بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": natural_textile_dye_budget_share(count, total),
                    "تراكمي": natural_textile_dye_budget_share(cumulative, total),
                    "وصف": natural_textile_dye_budget_label(count, total)})
    return out


def validate_southern_nebula_names(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_حفظ_أسماء_سديم_نصف_الكرة_الجنوبي", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات السديم_الجنوبي وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات السديم_الجنوبي لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": southern_nebula_names_diff(goal, done),
                    "نسبة_انحراف": southern_nebula_names_percent(
                        goal, done),
                    "اتجاه": southern_nebula_names_direction(
                        goal, done)})
    return out


def validate_mountain_spring_water_clarity(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_صفاء_مياه_ينابيع_جبلية_باردة", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الصفاء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": mountain_spring_water_clarity_gain(first, index),
                    "مستوى": mountain_spring_water_clarity_level(index)})
    return out


def validate_historical_fencing_training(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_تدريب_مبارزة_تاريخية_كلاسيكية", line,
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
                    "مجموع": historical_fencing_training_day_total(playing, notation),
                    "حصة_تمرين_مبارزة": fencing_drill_share(
                        playing, notation),
                    "حالة": historical_fencing_training_day_state(playing, notation)})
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


def validate_snowy_camping_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تخييم_ثلجي_شتوي", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض التخييم الثلجي الشتوي لازم موجب والجاهز بين صفر والعدد")


def validate_wax_cylinder_shelves(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_رفوف_أسطوانات_شمعية_قديمة", "رفوف", "مرتبة",
        "drawers", "sorted", 6,
        "رفوف الأسطوانات الشمعية القديمة لازم موجبة والمرتبة بين صفر وعددها")


def validate_musk_oil_vials(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_قوارير_زيت_مسك_طبيعي", "عدد", "متوفر",
        "count", "available", 10,
        "عدد عبوات زيت المسك لازم موجب والمتوفر بين صفر والعدد")


def validate_world_waterfalls_names_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أسماء_شلالات_العالم_الكبرى", "أسماء", "حفظت",
        "words", "mastered", 24,
        "أسماء أسماء_الشلالات لازم موجبة والمحفوظة بين صفر وعددها")


def validate_pressed_botanical_cards(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة", "بطاقات", "مرتبة",
        "coins", "sorted", 20,
        "بطاقات نباتية مضغوطة نادرة لازم موجبة والمرتبة بين صفر وعددها")


def validate_ice_climbing_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تسلق_جليد_شتوية", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض تسلق الجليد الشتوي لازم موجب والجاهز بين صفر والعدد")


def validate_oil_lamp_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_مصابيح_زيتية_تراثية_منزلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص المصابيح_الزيتية الشمسية لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_أصباغ_نسيج_طبيعية_تقليدية", "natural_textile_dye_budget_value", "naturalTextileDyeBudgetValue", 1, 1),
    ("حدث_ميزانية_أصباغ_نسيج_طبيعية_تقليدية", "update_natural_textile_dye_budget", "updateNaturalTextileDyeBudget", 2, 2),
    ("أكبر_بند_أصباغ_نسيج_طبيعية_تقليدية", "natural_textile_dye_budget_biggest", "naturalTextileDyeBudgetBiggest", 1, 1),
    ("قيمة_هدف_سديم_نصف_الكرة_الجنوبي", "southern_nebula_names_goal_value", "southernNebulaNamesGoalValue", 1, 1),
    ("حدث_هدف_سديم_نصف_الكرة_الجنوبي", "update_southern_nebula_names_goal", "updateSouthernNebulaNamesGoal", 2, 2),
    ("أكبر_فرق_سديمي", "southern_nebula_names_best", "southernNebulaNamesBest", 1, 1),
    ("قيمة_صفاء_مياه_ينابيع_جبلية", "mountain_spring_water_clarity_value", "mountainSpringWaterClarityValue", 1, 1),
    ("حدث_صفاء_مياه_ينابيع_جبلية", "update_mountain_spring_water_clarity", "updateMountainSpringWaterClarity", 2, 2),
    ("أعلى_صفاء_مياه_ينابيع_جبلية", "mountain_spring_water_clarity_top", "mountainSpringWaterClarityTop", 1, 1),
    ("قيمة_مبارزة_تاريخية_يوم", "historical_fencing_training_value", "historicalFencingTrainingValue", 1, 1),
    ("حدث_مبارزة_تاريخية", "update_historical_fencing_training", "updateHistoricalFencingTraining", 2, 2),
    ("أعلى_مبارزة_تاريخية_يوم", "historical_fencing_training_peak_day", "historicalFencingTrainingPeakDay", 1, 1),
    ("قيمة_عرض_معرض_مخطوطات_فلكية", "astronomy_manuscript_case_width_value", "astronomyManuscriptCaseWidthValue", 1, 1),
    ("عين_عرض_معرض_مخطوطات_فلكية", "set_astronomy_manuscript_case_width", "setAstronomyManuscriptCaseWidth", 2, 2),
    ("عرض_معرض_مخطوطات_فلكية_منتقي", "astronomy_manuscript_case_width_of", "astronomyManuscriptCaseWidthOf", 1, 1),
    ("قيمة_استدارة_شارة_ورشة_زجاج_منفوخ", "blown_glass_workshop_badge_radius_value", "blownGlassWorkshopBadgeRadiusValue", 1, 1),
    ("عين_استدارة_شارة_ورشة_زجاج_منفوخ", "set_blown_glass_workshop_badge_radius", "setBlownGlassWorkshopBadgeRadius", 2, 2),
    ("استدارة_شارة_ورشة_زجاج_منفوخ_منتقي", "blown_glass_workshop_badge_radius_of", "blownGlassWorkshopBadgeRadiusOf", 1, 1),
    ("قيمة_حشوة_صف_جدول_مسرح_دمى_قفازية", "glove_puppet_theatre_row_padding_value", "glovePuppetTheatreRowPaddingValue", 1, 1),
    ("عين_حشوة_صف_جدول_مسرح_دمى_قفازية", "set_glove_puppet_theatre_row_padding", "setGlovePuppetTheatreRowPadding", 2, 2),
    ("حشوة_صف_جدول_مسرح_دمى_قفازية_منتقي", "glove_puppet_theatre_row_padding_of", "glovePuppetTheatreRowPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة", "illustrated_children_magazine_toolbar_icon_size_value", "illustratedChildrenMagazineToolbarIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة", "set_illustrated_children_magazine_toolbar_icon_size", "setIllustratedChildrenMagazineToolbarIconSize", 2, 2),
    ("حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة_منتقي", "illustrated_children_magazine_toolbar_icon_size_of", "illustratedChildrenMagazineToolbarIconSizeOf", 1, 1),
    ("قيمة_رمز_فني_صيانة_منارات_ساحلية_قديمة", "coastal_lighthouse_maintenance_technician_code_value", "coastalLighthouseMaintenanceTechnicianCodeValue", 1, 1),
    ("عين_رمز_فني_صيانة_منارات_ساحلية_قديمة", "set_coastal_lighthouse_maintenance_technician_code", "setCoastalLighthouseMaintenanceTechnicianCode", 2, 2),
    ("هل_رمز_فني_صيانة_منارات_ساحلية_قديمة_صحيح", "coastal_lighthouse_maintenance_technician_code_valid", "coastalLighthouseMaintenanceTechnicianCodeValid", 1, 1),
    ("قيمة_طول_مجداف_كانو_نهري", "river_canoe_paddle_length_value", "riverCanoePaddleLengthValue", 1, 1),
    ("عين_طول_مجداف_كانو_نهري", "set_river_canoe_paddle_length", "setRiverCanoePaddleLength", 2, 2),
    ("وصف_طول_مجداف_كانو_نهري_حقل", "river_canoe_paddle_length_label_of", "riverCanoePaddleLengthLabelOf", 1, 1),
    ("قيمة_حصص_تعليم_عزف_طنبور_شرقي", "tanbur_playing_lessons_sessions_value", "tanburPlayingLessonsValue", 1, 1),
    ("احضر_حصة_عزف_طنبور", "attend_tanbur_playing_lesson", "attendTanburPlayingLessons", 1, 1),
    ("باقي_عزف_طنبور_بطاقة", "tanbur_playing_lessons_sessions_left_of", "tanburPlayingLessonsLeftOf", 1, 1),
    ("قيمة_عدة_تخييم_ثلجي", "snowy_camping_kit_value", "snowyCampingKitValue", 1, 1),
    ("جهز_غرض_تخييم_ثلجي", "prepare_snowy_camping_item", "prepareSnowyCampingItem", 2, 3),
    ("ناقص_عدة_تخييم_ثلجي_لوحة", "snowy_camping_kit_missing_of", "snowyCampingKitMissingOf", 1, 1),
    ("قيمة_قاعة_بروفات_جوقة_أندلسية", "andalusian_choir_rehearsal_hall_value", "andalusianChoirRehearsalHallValue", 1, 1),
    ("بدل_جاهزية_قاعة_جوقة_أندلسية", "toggle_andalusian_choir_rehearsal_hall_ready", "toggleAndalusianChoirRehearsalHallReady", 1, 1),
    ("إجمالي_قاعة_جوقة_أندلسية_بطاقة", "andalusian_choir_rehearsal_hall_total_of", "andalusianChoirRehearsalHallTotalOf", 1, 1),
    ("قيمة_رفوف_أسطوانات_شمعية", "wax_cylinder_shelves_value", "waxCylinderShelvesValue", 1, 1),
    ("رتب_رف_أسطوانات_شمعية", "sort_wax_cylinder_shelves", "sortWaxCylinderShelves", 2, 3),
    ("باقي_رفوف_أسطوانات_شمعية_لوحة", "wax_cylinder_shelves_left_of", "waxCylinderShelvesLeftOf", 1, 1),
    ("قيمة_ورش_صابون_غار", "laurel_soap_making_workshops_value", "laurelSoapMakingValue", 1, 1),
    ("احضر_ورشة_صابون_غار", "attend_laurel_soap_making_lesson", "attendLaurelSoapMakingLesson", 1, 1),
    ("باقي_ورش_صابون_غار_بطاقة", "laurel_soap_making_left_of", "laurelSoapMakingLeftOf", 1, 1),
    ("قيمة_قوارير_زيت_مسك", "musk_oil_vials_value", "muskOilVialsValue", 1, 1),
    ("وفر_قارورة_زيت_مسك", "stock_musk_oil_vials", "stockMuskOilVials", 2, 3),
    ("ناقص_قوارير_زيت_مسك_لوحة", "musk_oil_vials_missing_of", "muskOilVialsMissingOf", 1, 1),
    ("قيمة_ورش_ترميم_فسيفساء_حجرية", "stone_mosaic_restoration_lesson_value", "stoneMosaicRestorationValue", 1, 1),
    ("احضر_ورشة_ترميم_فسيفساء", "attend_stone_mosaic_restoration_workshop", "attendStoneMosaicRestorationWorkshop", 1, 1),
    ("باقي_ورش_ترميم_فسيفساء_حجرية_بطاقة", "stone_mosaic_restoration_left_of", "stoneMosaicRestorationLeftOf", 1, 1),
    ("قيمة_حفظ_أسماء_شلالات_العالم_الكبرى", "world_waterfalls_names_memorization_value", "worldWaterfallsNamesMemorizationValue", 1, 1),
    ("تقدم_اسم_شلال", "advance_world_waterfalls_names_memorization_word", "advanceWorldWaterfallsNamesMemorizationWord", 2, 3),
    ("باقي_أسماء_شلالات_العالم_لوحة", "world_waterfalls_names_memorization_left_of", "worldWaterfallsNamesMemorizationLeftOf", 1, 1),
    ("قيمة_قطار_جبلي_مسنن", "heritage_cog_railway_trip_value", "heritageCogRailwayTripValue", 1, 1),
    ("بدل_تأكيد_قطار_جبلي_مسنن", "toggle_heritage_cog_railway_trip_confirm", "toggleHeritageCogRailwayTripConfirm", 1, 1),
    ("باقي_قطار_جبلي_مسنن_بطاقة", "heritage_cog_railway_trip_balance_of", "heritageCogRailwayTripBalanceOf", 1, 1),
    ("قيمة_بطاقات_نباتية_مضغوطة", "pressed_botanical_cards_value", "pressedBotanicalCardsValue", 1, 1),
    ("رتب_بطاقة_نباتية_مضغوطة", "sort_pressed_botanical_cards", "sortPressedBotanicalCards", 2, 3),
    ("باقي_بطاقات_نباتية_مضغوطة_لوحة", "pressed_botanical_cards_left_of", "pressedBotanicalCardsLeftOf", 1, 1),
    ("قيمة_ملعب_كريكيت", "outdoor_cricket_pitch_value", "outdoorCricketPitchValue", 1, 1),
    ("بدل_جاهزية_ملعب_كريكيت", "toggle_outdoor_cricket_pitch_ready", "toggleOutdoorCricketPitchReady", 1, 1),
    ("إجمالي_ملعب_كريكيت_بطاقة", "outdoor_cricket_pitch_total_of", "outdoorCricketPitchTotalOf", 1, 1),
    ("قيمة_عدة_تسلق_جليد_شتوية", "ice_climbing_kit_value", "iceClimbingKitValue", 1, 1),
    ("جهز_غرض_تسلق_جليد", "prepare_ice_climbing_item", "prepareIceClimbingItem", 2, 3),
    ("ناقص_عدة_تسلق_جليد_شتوية_لوحة", "ice_climbing_kit_missing_of", "iceClimbingKitMissingOf", 1, 1),
    ("قيمة_استوديو_تسجيل_بودكاست_تراثي", "heritage_podcast_studio_value", "heritagePodcastStudioValue", 1, 1),
    ("بدل_تأكيد_استوديو_تسجيل_بودكاست_تراثي", "toggle_heritage_podcast_studio_confirm", "toggleHeritagePodcastStudioConfirm", 1, 1),
    ("إجمالي_تسجيل_بودكاست_تراثي_بطاقة", "heritage_podcast_studio_total_of", "heritagePodcastStudioTotalOf", 1, 1),
    ("قيمة_لوحة_مصابيح_زيتية", "oil_lamp_check_value", "oilLampCheckValue", 1, 1),
    ("بدل_تم_فحص_مصباح_زيتي", "toggle_oil_lamp_check_done", "toggleOilLampCheckDone", 2, 2),
    ("متأخرات_فحص_مصابيح_زيتية_لوحة", "oil_lamp_check_overdue_of", "oilLampCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_أصباغ_نسيج_طبيعية_تقليدية", "natural_textile_dye_budget_total", "naturalTextileDyeBudgetTotal", 1, 1),
    ("حصة_بند_أصباغ_نسيج_طبيعية_تقليدية", "natural_textile_dye_budget_share", "naturalTextileDyeBudgetShare", 2, 2),
    ("وصف_بند_أصباغ_نسيج_طبيعية_تقليدية", "natural_textile_dye_budget_label", "naturalTextileDyeBudgetLabel", 2, 2),
    ("فرق_سديم_نصف_الكرة_الجنوبي", "southern_nebula_names_diff", "southernNebulaNamesDiff", 2, 2),
    ("نسبة_انحراف_سديمي", "southern_nebula_names_percent", "southernNebulaNamesPercent", 2, 2),
    ("اتجاه_انحراف_سديمي", "southern_nebula_names_direction", "southernNebulaNamesDirection", 2, 2),
    ("تغير_صفاء_مياه_ينابيع_جبلية", "mountain_spring_water_clarity_gain", "mountainSpringWaterClarityGain", 2, 2),
    ("مستوى_صفاء_مياه_ينابيع_جبلية", "mountain_spring_water_clarity_level", "mountainSpringWaterClarityLevel", 1, 1),
    ("متوسط_صفاء_مياه_ينابيع_جبلية", "mountain_spring_water_clarity_average", "mountainSpringWaterClarityAverage", 1, 1),
    ("مجموع_مبارزة_تاريخية_يوم", "historical_fencing_training_day_total", "historicalFencingTrainingDayTotal", 2, 2),
    ("حصة_تمرين_مبارزة", "fencing_drill_share", "fencingDrillShare", 2, 2),
    ("حالة_مبارزة_تاريخية_يوم", "historical_fencing_training_day_state", "historicalFencingTrainingDayState", 2, 2),
    ("عرض_معرض_مخطوطات_فلكية_قيمة", "astronomy_manuscript_case_width_dp", "astronomyManuscriptCaseWidthDp", 1, 1),
    ("استدارة_شارة_ورشة_زجاج_منفوخ_قيمة", "blown_glass_workshop_badge_radius_dp", "blownGlassWorkshopBadgeRadiusDp", 1, 1),
    ("حشوة_صف_جدول_مسرح_دمى_قفازية_قيمة", "glove_puppet_theatre_row_padding_dp", "glovePuppetTheatreRowPaddingDp", 1, 1),
    ("حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة_قيمة", "illustrated_children_magazine_toolbar_icon_size_dp", "illustratedChildrenMagazineToolbarIconSizeDp", 1, 1),
    ("نظف_رمز_فني_صيانة_منارات_ساحلية_قديمة", "normalize_coastal_lighthouse_maintenance_technician_code", "normalizeCoastalLighthouseMaintenanceTechnicianCode", 1, 1),
    ("هل_رمز_فني_صيانة_منارات_ساحلية_قديمة_شكلي", "is_valid_coastal_lighthouse_maintenance_technician_code", "isValidCoastalLighthouseMaintenanceTechnicianCode", 1, 1),
    ("رقم_رمز_فني_صيانة_منارات_ساحلية_قديمة", "coastal_lighthouse_maintenance_technician_code_number", "coastalLighthouseMaintenanceTechnicianCodeNumber", 1, 1),
    ("وصف_طول_مجداف_كانو_نهري_خشبي", "river_canoe_paddle_length_label", "riverCanoePaddleLengthLabel", 1, 1),
    ("باقي_عن_مرجع_مجداف_كانو_نهري", "river_canoe_paddle_length_left", "riverCanoePaddleLengthLeft", 1, 1),
    ("حصص_تعليم_عزف_طنبور_شرقي_باقية", "tanbur_playing_lessons_sessions_remaining", "tanburPlayingLessonsSessionsLeft", 2, 2),
    ("سعر_حصة_عزف_طنبور", "tanbur_playing_lessons_class_price", "tanburPlayingLessonsSessionPrice", 2, 2),
    ("أغراض_تخييم_ثلجي_ناقصة", "snowy_camping_items_missing", "snowy_campingItemsMissing", 1, 1),
    ("نسبة_تجهيز_عدة_تخييم_ثلجي_شتوي", "snowy_camping_kit_percent", "snowyCampingKitPercent", 1, 1),
    ("إجمالي_استئجار_قاعة_بروفات_جوقة_أندلسية", "andalusian_choir_rehearsal_hall_total", "andalusianChoirRehearsalHallTotal", 3, 3),
    ("نصيب_قاعة_جوقة_أندلسية", "andalusian_choir_rehearsal_hall_share", "andalusianChoirRehearsalHallShare", 3, 3),
    ("رفوف_أسطوانات_شمعية_باقية", "wax_cylinder_shelves_left", "waxCylinderShelvesLeft", 1, 1),
    ("نسبة_ترتيب_رفوف_أسطوانات_شمعية", "wax_cylinder_shelves_percent", "waxCylinderShelvesPercent", 1, 1),
    ("ورش_صابون_غار_باقية", "laurel_soap_making_left", "laurelSoapMakingLeft", 2, 2),
    ("سعر_ورشة_صابون_غار", "laurel_soap_making_price", "laurelSoapMakingPrice", 2, 2),
    ("قوارير_زيت_مسك_ناقصة", "musk_oil_vials_missing", "muskOilVialsMissing", 1, 1),
    ("نسبة_توفر_قوارير_زيت_مسك", "musk_oil_vials_stock_percent", "muskOilVialsStockPercent", 1, 1),
    ("ورش_ترميم_فسيفساء_حجرية_باقية", "stone_mosaic_restoration_workshops_left", "stoneMosaicRestorationWorkshopsLeft", 2, 2),
    ("سعر_ورشة_ترميم_فسيفساء", "stone_mosaic_restoration_workshop_price", "stoneMosaicRestorationWorkshopPrice", 2, 2),
    ("أسماء_شلالات_العالم_باقية", "world_waterfalls_names_memorization_words_left", "worldWaterfallsNamesMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أسماء_شلالات_العالم_الكبرى", "world_waterfalls_names_memorization_percent", "worldWaterfallsNamesMemorizationPercent", 1, 1),
    ("إجمالي_قطار_جبلي_مسنن_سياحي", "heritage_cog_railway_trip_total", "heritageCogRailwayTripTotal", 2, 2),
    ("باقي_حساب_قطار_جبلي_مسنن", "heritage_cog_railway_trip_balance", "heritageCogRailwayTripBalance", 3, 3),
    ("بطاقات_نباتية_مضغوطة_باقية", "pressed_botanical_cards_left", "pressedBotanicalCardsLeft", 1, 1),
    ("نسبة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة", "pressed_botanical_cards_percent", "pressedBotanicalCardsPercent", 1, 1),
    ("إجمالي_ملعب_كريكيت_جلسات", "outdoor_cricket_pitch_total", "outdoorCricketPitchTotal", 4, 4),
    ("نصيب_لاعب_كريكيت", "outdoor_cricket_pitch_player_share", "outdoorCricketParticipantShare", 4, 4),
    ("أغراض_تسلق_جليد_ناقصة", "ice_climbing_items_missing", "iceClimbingItemsMissing", 1, 1),
    ("نسبة_تجهيز_تسلق_جليد", "ice_climbing_kit_percent", "iceClimbingKitPercent", 1, 1),
    ("إجمالي_حجز_تسجيل_بودكاست_تراثي", "heritage_podcast_studio_total", "heritagePodcastStudioTotal", 3, 3),
    ("نصيب_استوديو_تسجيل_بودكاست_تراثي", "heritage_podcast_studio_share", "heritagePodcastStudioShare", 3, 3),
    ("فحوص_مصابيح_زيتية_متأخرة", "oil_lamp_checks_overdue", "oilLampChecksOverdue", 1, 1),
    ("أقرب_فحص_مصباح_زيتي", "oil_lamp_check_next", "oilLampCheckNext", 1, 1),
    ("مكونات_أندرويد_دي_جي", "android_dj_components", "androidDjComponents", 0, 0),
]
WAVE_DJ_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_DJ_ARITY[_ar] = (_lo, _hi, f"SahlWaveDJ.{_java}")
    WAVE_DJ_ARITY[_en] = (_lo, _hi, f"SahlWaveDJ.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية", "natural_textile_dye_budget_cost_chart", "naturalTextileDyeBudgetCostChart"),
    ("رسم_هدف_حفظ_أسماء_سديم_نصف_الكرة_الجنوبي", "southern_nebula_names_goal_chart", "southernNebulaNamesGoalChart"),
    ("رسم_مؤشر_صفاء_مياه_ينابيع_جبلية_باردة", "mountain_spring_water_clarity_chart", "mountainSpringWaterClarityChart"),
    ("رسم_ساعات_تدريب_مبارزة_تاريخية_كلاسيكية", "historical_fencing_training_chart", "historicalFencingTrainingChart"),
    ("منتقي_عرض_خزانة_معرض_مخطوطات_فلكية", "astronomy_manuscript_case_width_picker", "astronomyManuscriptCaseWidthPicker"),
    ("منتقي_استدارة_شارة_ورشة_زجاج_منفوخ_ملون", "blown_glass_workshop_badge_radius_picker", "blownGlassWorkshopBadgeRadiusPicker"),
    ("منتقي_حشوة_صف_جدول_مسرح_دمى_قفازية", "glove_puppet_theatre_row_padding_picker", "glovePuppetTheatreRowPaddingPicker"),
    ("منتقي_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة", "illustrated_children_magazine_toolbar_icon_size_picker", "illustratedChildrenMagazineToolbarIconSizePicker"),
    ("حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة", "coastal_lighthouse_maintenance_technician_code_input", "coastalLighthouseMaintenanceTechnicianCodeInput"),
    ("حقل_طول_مجداف_كانو_نهري_خشبي", "river_canoe_paddle_length_input", "riverCanoePaddleLengthInput"),
    ("بطاقة_حصص_تعليم_عزف_طنبور_شرقي", "tanbur_playing_lessons_sessions_card", "tanburPlayingLessonsCard"),
    ("لوحة_تجهيز_عدة_تخييم_ثلجي_شتوي", "snowy_camping_kit_board", "snowyCampingKitBoard"),
    ("بطاقة_استئجار_قاعة_بروفات_جوقة_أندلسية", "andalusian_choir_rehearsal_hall_card", "andalusianChoirRehearsalHallCard"),
    ("لوحة_تنظيم_رفوف_أسطوانات_شمعية_قديمة", "wax_cylinder_shelves_board", "waxCylinderShelvesBoard"),
    ("بطاقة_ورش_صناعة_صابون_غار_تقليدي", "laurel_soap_making_workshops_card", "laurelSoapMakingCard"),
    ("لوحة_جرد_قوارير_زيت_مسك_طبيعي", "musk_oil_vials_board", "muskOilVialsBoard"),
    ("بطاقة_ورش_ترميم_فسيفساء_حجرية", "stone_mosaic_restoration_workshop_card", "stoneMosaicRestorationWorkshopCard"),
    ("لوحة_متابعة_حفظ_أسماء_شلالات_العالم_الكبرى", "world_waterfalls_names_memorization_board", "worldWaterfallsNamesMemorizationBoard"),
    ("بطاقة_رحلة_قطار_جبلي_مسنن_تراثي", "heritage_cog_railway_trip_card", "heritageCogRailwayTripCard"),
    ("لوحة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة", "pressed_botanical_cards_board", "pressedBotanicalCardsBoard"),
    ("بطاقة_حجز_ملعب_كريكيت_عشبي_مفتوح", "outdoor_cricket_pitch_card", "outdoorCricketPitchCard"),
    ("لوحة_تجهيز_عدة_تسلق_جليد_شتوية", "ice_climbing_kit_board", "iceClimbingKitBoard"),
    ("بطاقة_حجز_استوديو_تسجيل_بودكاست_تراثي", "heritage_podcast_studio_hall_card", "heritagePodcastStudioCard"),
    ("لوحة_فحص_مصابيح_زيتية_تراثية_منزلية", "oil_lamp_check_board", "oilLampCheckBoard"),
]
WAVE_DJ_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_DJ_CONTAINER[_ar] = f"SahlWaveDJ.{_java}"
    WAVE_DJ_CONTAINER[_en] = f"SahlWaveDJ.{_java}"
ANDROID_DJ_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_dj(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات DJ."""
    list_checks = {
        "رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية": validate_natural_textile_dye_budget,
        "natural_textile_dye_budget_cost_chart": validate_natural_textile_dye_budget,
        "رسم_هدف_حفظ_أسماء_سديم_نصف_الكرة_الجنوبي": validate_southern_nebula_names,
        "southern_nebula_names_goal_chart": validate_southern_nebula_names,
        "رسم_مؤشر_صفاء_مياه_ينابيع_جبلية_باردة": validate_mountain_spring_water_clarity,
        "mountain_spring_water_clarity_chart": validate_mountain_spring_water_clarity,
        "رسم_ساعات_تدريب_مبارزة_تاريخية_كلاسيكية": validate_historical_fencing_training,
        "historical_fencing_training_chart": validate_historical_fencing_training,
        "لوحة_تجهيز_عدة_تخييم_ثلجي_شتوي": validate_snowy_camping_kit,
        "snowy_camping_kit_board": validate_snowy_camping_kit,
        "لوحة_تنظيم_رفوف_أسطوانات_شمعية_قديمة": validate_wax_cylinder_shelves,
        "wax_cylinder_shelves_board": validate_wax_cylinder_shelves,
        "لوحة_جرد_قوارير_زيت_مسك_طبيعي": validate_musk_oil_vials,
        "musk_oil_vials_board": validate_musk_oil_vials,
        "لوحة_متابعة_حفظ_أسماء_شلالات_العالم_الكبرى": validate_world_waterfalls_names_memorization,
        "world_waterfalls_names_memorization_board": validate_world_waterfalls_names_memorization,
        "لوحة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة": validate_pressed_botanical_cards,
        "pressed_botanical_cards_board": validate_pressed_botanical_cards,
        "لوحة_تجهيز_عدة_تسلق_جليد_شتوية": validate_ice_climbing_kit,
        "ice_climbing_kit_board": validate_ice_climbing_kit,
        "لوحة_فحص_مصابيح_زيتية_تراثية_منزلية": validate_oil_lamp_check,
        "oil_lamp_check_board": validate_oil_lamp_check,
    }
    option_checks = {
        "منتقي_عرض_خزانة_معرض_مخطوطات_فلكية": lambda v: astronomy_manuscript_case_width_dp(v) >= 0,
        "astronomy_manuscript_case_width_picker":
            lambda v: astronomy_manuscript_case_width_dp(v) >= 0,
        "منتقي_استدارة_شارة_ورشة_زجاج_منفوخ_ملون": lambda v: blown_glass_workshop_badge_radius_dp(v) >= 0,
        "blown_glass_workshop_badge_radius_picker": lambda v: blown_glass_workshop_badge_radius_dp(v) >= 0,
        "منتقي_حشوة_صف_جدول_مسرح_دمى_قفازية": lambda v: glove_puppet_theatre_row_padding_dp(v) >= 0,
        "glove_puppet_theatre_row_padding_picker": lambda v: glove_puppet_theatre_row_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة": lambda v: illustrated_children_magazine_toolbar_icon_size_dp(v) >= 0,
        "illustrated_children_magazine_toolbar_icon_size_picker": lambda v: illustrated_children_magazine_toolbar_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_تعليم_عزف_طنبور_شرقي", "tanbur_playing_lessons_sessions_card"), 1,
         lambda v: v > 0, "حصص الطنبور الشرقي لازم تكون موجبة"),
        (("بطاقة_استئجار_قاعة_بروفات_جوقة_أندلسية", "andalusian_choir_rehearsal_hall_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار قاعة جوقة أندلسية فرقة الجوقة الأندلسية لازم 1..12"),
        (("بطاقة_ورش_صناعة_صابون_غار_تقليدي", "laurel_soap_making_workshops_card"), 1,
         lambda v: v > 0, "ورش صناعة صابون الغار لازم تكون موجبة"),
        (("بطاقة_ورش_ترميم_فسيفساء_حجرية", "stone_mosaic_restoration_workshop_card"), 1,
         lambda v: v > 0, "ورش الفسيفساء الحجرية لازم تكون موجبة"),
        (("بطاقة_رحلة_قطار_جبلي_مسنن_تراثي", "heritage_cog_railway_trip_card"), 1,
         lambda v: 1 <= v <= 30, "ركاب رحلة القطار الجبلي المسنن لازم 1..30"),
        (("بطاقة_حجز_ملعب_كريكيت_عشبي_مفتوح", "outdoor_cricket_pitch_card"), 1,
         lambda v: 1 <= v <= 40, "مشاركو ملعب كريكيت عشبي لازم 1..40"),
        (("بطاقة_حجز_استوديو_تسجيل_بودكاست_تراثي", "heritage_podcast_studio_hall_card"), 1,
         lambda v: 1 <= v <= 8, "ساعات حجز استوديو البودكاست التراثي لازم 1..8"),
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
                if name in ("حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة",
                            "coastal_lighthouse_maintenance_technician_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_coastal_lighthouse_maintenance_technician(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_مجداف_كانو_نهري_خشبي",
                            "river_canoe_paddle_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول مجداف الكانو النهري اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_dj_builtins(out=None, call_value=None):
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
     b_files_top) = chart("رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية",
                        validate_natural_textile_dye_budget, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_حفظ_أسماء_سديم_نصف_الكرة_الجنوبي",
                          validate_southern_nebula_names, "فرق")
    (b_air, b_calm_index_value, b_air_update,
     b_calm_index_top) = chart("رسم_مؤشر_صفاء_مياه_ينابيع_جبلية_باردة",
                         validate_mountain_spring_water_clarity, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_تدريب_مبارزة_تاريخية_كلاسيكية",
                           validate_historical_fencing_training, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_خزانة_معرض_مخطوطات_فلكية",
                                   ASTRONOMY_MANUSCRIPT_CASE_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_شارة_ورشة_زجاج_منفوخ_ملون",
                                 BLOWN_GLASS_WORKSHOP_BADGE_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_صف_جدول_مسرح_دمى_قفازية", GLOVE_PUPPET_THEATRE_ROW_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة",
                                ILLUSTRATED_CHILDREN_MAGAZINE_TOOLBAR_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_pigeon(a, line):
        arity(a, 1, 3, "حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_coastal_lighthouse_maintenance_technician(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز فني صيانة المنارات الساحلية القديمة لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة", title=title,
                      value=value, __cb=cb)

    def b_pigeon_set(a, line):
        arity(a, 2, 2, "عين_رمز_فني_صيانة_منارات_ساحلية_قديمة", line)
        h = as_handle(a[0], ("حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة",),
                      "عين_رمز_فني_صيانة_منارات_ساحلية_قديمة", line)
        raw = _text(a[1])
        value = normalize_coastal_lighthouse_maintenance_technician(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز فني صيانة المنارات الساحلية القديمة لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_length(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول مجداف الكانو النهري لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول مجداف الكانو النهري اليدوي لازم 80..200", line)
        return _norm(v)

    def _length_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": river_canoe_paddle_length_label(v),
                "باقي": river_canoe_paddle_length_left(v), "مدخلة": True}

    def b_river_canoe_paddle(a, line):
        arity(a, 1, 3, "حقل_طول_مجداف_كانو_نهري_خشبي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_length(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_مجداف_كانو_نهري_خشبي: {title} = "
             f"{_length_dict(v)['وصف']}]")
        return handle("حقل_طول_مجداف_كانو_نهري_خشبي", title=title,
                      value=v, __cb=cb)

    def b_river_canoe_paddle_value(a, line):
        arity(a, 1, 1, "قيمة_طول_مجداف_كانو_نهري", line)
        h = as_handle(a[0], ("حقل_طول_مجداف_كانو_نهري_خشبي",),
                      "قيمة_طول_مجداف_كانو_نهري", line)
        return _length_dict(h["value"])

    def b_river_canoe_paddle_set(a, line):
        arity(a, 2, 2, "عين_طول_مجداف_كانو_نهري", line)
        h = as_handle(a[0], ("حقل_طول_مجداف_كانو_نهري_خشبي",),
                      "عين_طول_مجداف_كانو_نهري", line)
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
        "لوحة_تجهيز_عدة_تخييم_ثلجي_شتوي", validate_snowy_camping_kit, snowy_camping_kit_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_رفوف_أسطوانات_شمعية_قديمة", validate_wax_cylinder_shelves, wax_cylinders_left)
    (b_oilpaint, b_musk_oil_vials_value, b_oilpaint_metric) = board(
        "لوحة_جرد_قوارير_زيت_مسك_طبيعي", validate_musk_oil_vials, musk_oil_vials_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أسماء_شلالات_العالم_الكبرى", validate_world_waterfalls_names_memorization, world_waterfalls_names_memorization_left)
    (b_coins, b_coins_value, b_coins_metric) = board(
        "لوحة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة", validate_pressed_botanical_cards, pressed_botanical_cards_left)
    (b_cave, b_ice_climbing_kit_value, b_cave_metric) = board(
        "لوحة_تجهيز_عدة_تسلق_جليد_شتوية", validate_ice_climbing_kit, ice_climbing_kit_missing)
    (b_solar_pump, b_solar_pump_value, b_solar_pump_metric) = board(
        "لوحة_فحص_مصابيح_زيتية_تراثية_منزلية", validate_oil_lamp_check,
        oil_lamp_check_overdue)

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
        if kind == "بطاقة_حصص_تعليم_عزف_طنبور_شرقي":
            need(_num(s["حصص"]) > 0,
                 "حصص الطنبور الشرقي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص الطنبور الشرقي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص الطنبور الشرقي ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_قاعة_بروفات_جوقة_أندلسية":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار قاعة جوقة أندلسية فرقة الجوقة الأندلسية لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض القاعة بروفات جوقة أندلسية وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_صناعة_صابون_غار_تقليدي":
            need(_num(s["حصص"]) > 0,
                 "ورش صناعة صابون الغار لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش صناعة صابون الغار المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش صناعة صابون الغار ماينفعش سالباً")
        elif kind == "بطاقة_ورش_ترميم_فسيفساء_حجرية":
            need(_num(s["حصص"]) > 0,
                 "ورش الفسيفساء الحجرية لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش الفسيفساء الحجرية المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش الفسيفساء الحجرية ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_قطار_جبلي_مسنن_تراثي":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "ركاب رحلة القطار الجبلي المسنن لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة المركب الشراعي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= heritage_cog_railway_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_ملعب_كريكيت_عشبي_مفتوح":
            need(1 <= _num(s["مشاركون"]) <= 40,
                 "مشاركو ملعب كريكيت عشبي لازم 1..40")
            need(_num(s["سعر_مشارك"]) >= 0
                 and _num(s["جلسات"]) >= 0
                 and _num(s["سعر_جلسة"]) >= 0,
                 "أسعار ملعب كريكيت عشبي وجلساتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_استوديو_تسجيل_بودكاست_تراثي":
            need(1 <= _num(s["ساعات"]) <= 8,
                 "ساعات حجز استوديو البودكاست التراثي لازم 1..8")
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

    (b_violin, b_tanbur_playing_lessons_sessions_value, b_violin_act,
     b_violin_metric) = card(
        "بطاقة_حصص_تعليم_عزف_طنبور_شرقي",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": tanbur_playing_lessons_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": tanbur_playing_lessons_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: tanbur_playing_lessons_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_cogRailway, b_cogRailway_value, b_cogRailway_act,
     b_cogRailway_metric) = card(
        "بطاقة_استئجار_قاعة_بروفات_جوقة_أندلسية",
        ["ساعات", "سعر_ساعة", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": andalusian_choir_rehearsal_total(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "نصيب_استوديو": andalusian_choir_rehearsal_share(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: andalusian_choir_rehearsal_total(s["ساعات"], s["سعر_ساعة"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_صناعة_صابون_غار_تقليدي",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": laurel_soap_making_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": laurel_soap_making_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: laurel_soap_making_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_coffee, b_coffee_value, b_coffee_act,
     b_coffee_metric) = card(
        "بطاقة_ورش_ترميم_فسيفساء_حجرية",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": stone_mosaic_restoration_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_ترميم_فسيفساء": stone_mosaic_restoration_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: stone_mosaic_restoration_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_قطار_جبلي_مسنن_تراثي",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": heritage_cog_railway_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": heritage_cog_railway_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       heritage_cog_railway_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: heritage_cog_railway_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_badminton, b_badminton_value, b_badminton_act,
     b_badminton_metric) = card(
        "بطاقة_حجز_ملعب_كريكيت_عشبي_مفتوح",
        ["مشاركون", "سعر_مشارك", "جلسات", "سعر_جلسة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مشاركون": int(_num(s["مشاركون"])),
                   "جلسات": int(_num(s["جلسات"])),
                   "إجمالي": outdoor_cricket_pitch_total(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "نصيب_مشارك": outdoor_cricket_pitch_share(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: outdoor_cricket_pitch_total(s["مشاركون"], s["سعر_مشارك"],
                              s["جلسات"], s["سعر_جلسة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_heritage_podcast_studio_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_استوديو_تسجيل_بودكاست_تراثي",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": heritage_podcast_studio_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_صالة": heritage_podcast_studio_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: heritage_podcast_studio_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_أصباغ_نسيج_طبيعية_تقليدية"),
        (b_goal, "رسم_هدف_حفظ_أسماء_سديم_نصف_الكرة_الجنوبي"),
        (b_air, "رسم_مؤشر_صفاء_مياه_ينابيع_جبلية_باردة"),
        (b_power, "رسم_ساعات_تدريب_مبارزة_تاريخية_كلاسيكية"),
        (b_grid, "منتقي_عرض_خزانة_معرض_مخطوطات_فلكية"),
        (b_badge, "منتقي_استدارة_شارة_ورشة_زجاج_منفوخ_ملون"),
        (b_header, "منتقي_حشوة_صف_جدول_مسرح_دمى_قفازية"),
        (b_playing, "منتقي_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة"),
        (b_pigeon, "حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة"),
        (b_river_canoe_paddle, "حقل_طول_مجداف_كانو_نهري_خشبي"),
        (b_violin, "بطاقة_حصص_تعليم_عزف_طنبور_شرقي"),
        (b_tripbag, "لوحة_تجهيز_عدة_تخييم_ثلجي_شتوي"),
        (b_cogRailway, "بطاقة_استئجار_قاعة_بروفات_جوقة_أندلسية"),
        (b_drawers, "لوحة_تنظيم_رفوف_أسطوانات_شمعية_قديمة"),
        (b_pool, "بطاقة_ورش_صناعة_صابون_غار_تقليدي"),
        (b_oilpaint, "لوحة_جرد_قوارير_زيت_مسك_طبيعي"),
        (b_coffee, "بطاقة_ورش_ترميم_فسيفساء_حجرية"),
        (b_proverb, "لوحة_متابعة_حفظ_أسماء_شلالات_العالم_الكبرى"),
        (b_hallcard, "بطاقة_رحلة_قطار_جبلي_مسنن_تراثي"),
        (b_coins, "لوحة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة"),
        (b_badminton, "بطاقة_حجز_ملعب_كريكيت_عشبي_مفتوح"),
        (b_cave, "لوحة_تجهيز_عدة_تسلق_جليد_شتوية"),
        (b_studio, "بطاقة_حجز_استوديو_تسجيل_بودكاست_تراثي"),
        (b_solar_pump, "لوحة_فحص_مصابيح_زيتية_تراثية_منزلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_أصباغ_نسيج_طبيعية_تقليدية": b_files_value,
        "حدث_ميزانية_أصباغ_نسيج_طبيعية_تقليدية": b_files_update,
        "أكبر_بند_أصباغ_نسيج_طبيعية_تقليدية": b_files_top,
        "قيمة_هدف_سديم_نصف_الكرة_الجنوبي": b_goal_value,
        "حدث_هدف_سديم_نصف_الكرة_الجنوبي": b_goal_update,
        "أكبر_فرق_سديمي": b_goal_top,
        "قيمة_صفاء_مياه_ينابيع_جبلية": b_calm_index_value,
        "حدث_صفاء_مياه_ينابيع_جبلية": b_air_update,
        "أعلى_صفاء_مياه_ينابيع_جبلية": b_calm_index_top,
        "قيمة_مبارزة_تاريخية_يوم": b_power_value,
        "حدث_مبارزة_تاريخية": b_power_update,
        "أعلى_مبارزة_تاريخية_يوم": b_power_top,
        "قيمة_عرض_معرض_مخطوطات_فلكية": b_grid_value,
        "عين_عرض_معرض_مخطوطات_فلكية": b_grid_set,
        "عرض_معرض_مخطوطات_فلكية_منتقي": derived(b_grid_value,
                                     astronomy_manuscript_case_width_dp),
        "قيمة_استدارة_شارة_ورشة_زجاج_منفوخ": b_badge_value,
        "عين_استدارة_شارة_ورشة_زجاج_منفوخ": b_badge_set,
        "استدارة_شارة_ورشة_زجاج_منفوخ_منتقي": derived(b_badge_value, blown_glass_workshop_badge_radius_dp),
        "قيمة_حشوة_صف_جدول_مسرح_دمى_قفازية": b_header_value,
        "عين_حشوة_صف_جدول_مسرح_دمى_قفازية": b_header_set,
        "حشوة_صف_جدول_مسرح_دمى_قفازية_منتقي": derived(b_header_value, glove_puppet_theatre_row_padding_dp),
        "قيمة_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة": b_playing_value,
        "عين_حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة": b_playing_set,
        "حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة_منتقي": derived(b_playing_value, illustrated_children_magazine_toolbar_icon_size_dp),
        "قيمة_رمز_فني_صيانة_منارات_ساحلية_قديمة": lambda a, line: as_handle(
            a[0], ("حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة",), "قيمة_رمز_فني_صيانة_منارات_ساحلية_قديمة",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_فني_صيانة_منارات_ساحلية_قديمة",
                                        line) else None,
        "عين_رمز_فني_صيانة_منارات_ساحلية_قديمة": b_pigeon_set,
        "هل_رمز_فني_صيانة_منارات_ساحلية_قديمة_صحيح": lambda a, line: is_valid_coastal_lighthouse_maintenance_technician(
            as_handle(a[0], ("حقل_رمز_فني_صيانة_منارات_ساحلية_قديمة",),
                      "هل_رمز_فني_صيانة_منارات_ساحلية_قديمة_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_فني_صيانة_منارات_ساحلية_قديمة_صحيح", line) else None,
        "قيمة_طول_مجداف_كانو_نهري": b_river_canoe_paddle_value,
        "عين_طول_مجداف_كانو_نهري": b_river_canoe_paddle_set,
        "وصف_طول_مجداف_كانو_نهري_حقل": lambda a, line:
            b_river_canoe_paddle_value(a, line)["وصف"],
        "قيمة_حصص_تعليم_عزف_طنبور_شرقي": b_tanbur_playing_lessons_sessions_value,
        "احضر_حصة_عزف_طنبور": b_violin_act,
        "باقي_عزف_طنبور_بطاقة": b_violin_metric,
        "قيمة_عدة_تخييم_ثلجي": b_tripbag_value,
        "جهز_غرض_تخييم_ثلجي": add_amount(
            "لوحة_تجهيز_عدة_تخييم_ثلجي_شتوي", validate_snowy_camping_kit,
            "جاهز", "عدد", "جهز_غرض_تخييم_ثلجي"),
        "ناقص_عدة_تخييم_ثلجي_لوحة": b_tripbag_metric,
        "قيمة_قاعة_بروفات_جوقة_أندلسية": b_cogRailway_value,
        "بدل_جاهزية_قاعة_جوقة_أندلسية": b_cogRailway_act,
        "إجمالي_قاعة_جوقة_أندلسية_بطاقة": b_cogRailway_metric,
        "قيمة_رفوف_أسطوانات_شمعية": b_drawers_value,
        "رتب_رف_أسطوانات_شمعية": add_amount(
            "لوحة_تنظيم_رفوف_أسطوانات_شمعية_قديمة", validate_wax_cylinder_shelves,
            "مرتبة", "رفوف", "رتب_رف_أسطوانات_شمعية"),
        "باقي_رفوف_أسطوانات_شمعية_لوحة": b_drawers_metric,
        "قيمة_ورش_صابون_غار": b_pool_value,
        "احضر_ورشة_صابون_غار": b_pool_act,
        "باقي_ورش_صابون_غار_بطاقة": b_pool_metric,
        "قيمة_قوارير_زيت_مسك": b_musk_oil_vials_value,
        "وفر_قارورة_زيت_مسك": add_amount(
            "لوحة_جرد_قوارير_زيت_مسك_طبيعي", validate_musk_oil_vials,
            "متوفر", "عدد", "وفر_قارورة_زيت_مسك"),
        "ناقص_قوارير_زيت_مسك_لوحة": b_oilpaint_metric,
        "قيمة_ورش_ترميم_فسيفساء_حجرية": b_coffee_value,
        "احضر_ورشة_ترميم_فسيفساء": b_coffee_act,
        "باقي_ورش_ترميم_فسيفساء_حجرية_بطاقة": b_coffee_metric,
        "قيمة_حفظ_أسماء_شلالات_العالم_الكبرى": b_proverb_value,
        "تقدم_اسم_شلال": add_amount(
            "لوحة_متابعة_حفظ_أسماء_شلالات_العالم_الكبرى", validate_world_waterfalls_names_memorization,
            "حفظت", "أسماء", "تقدم_اسم_شلال"),
        "باقي_أسماء_شلالات_العالم_لوحة": b_proverb_metric,
        "قيمة_قطار_جبلي_مسنن": b_hallcard_value,
        "بدل_تأكيد_قطار_جبلي_مسنن": b_hallcard_act,
        "باقي_قطار_جبلي_مسنن_بطاقة": b_hallcard_metric,
        "قيمة_بطاقات_نباتية_مضغوطة": b_coins_value,
        "رتب_بطاقة_نباتية_مضغوطة": add_amount(
            "لوحة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة", validate_pressed_botanical_cards,
            "مرتبة", "بطاقات", "رتب_بطاقة_نباتية_مضغوطة"),
        "باقي_بطاقات_نباتية_مضغوطة_لوحة": b_coins_metric,
        "قيمة_ملعب_كريكيت": b_badminton_value,
        "بدل_جاهزية_ملعب_كريكيت": b_badminton_act,
        "إجمالي_ملعب_كريكيت_بطاقة": b_badminton_metric,
        "قيمة_عدة_تسلق_جليد_شتوية": b_ice_climbing_kit_value,
        "جهز_غرض_تسلق_جليد": add_amount(
            "لوحة_تجهيز_عدة_تسلق_جليد_شتوية", validate_ice_climbing_kit,
            "جاهز", "عدد", "جهز_غرض_تسلق_جليد"),
        "ناقص_عدة_تسلق_جليد_شتوية_لوحة": b_cave_metric,
        "قيمة_استوديو_تسجيل_بودكاست_تراثي": b_heritage_podcast_studio_value,
        "بدل_تأكيد_استوديو_تسجيل_بودكاست_تراثي": b_studio_act,
        "إجمالي_تسجيل_بودكاست_تراثي_بطاقة": b_studio_metric,
        "قيمة_لوحة_مصابيح_زيتية": b_solar_pump_value,
        "بدل_تم_فحص_مصباح_زيتي": toggle_done(
            "لوحة_فحص_مصابيح_زيتية_تراثية_منزلية", validate_oil_lamp_check, True),
        "متأخرات_فحص_مصابيح_زيتية_لوحة": b_solar_pump_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_أصباغ_نسيج_طبيعية_تقليدية", natural_textile_dye_budget_total, 1),
        ("حصة_بند_أصباغ_نسيج_طبيعية_تقليدية", natural_textile_dye_budget_share, 2),
        ("وصف_بند_أصباغ_نسيج_طبيعية_تقليدية", natural_textile_dye_budget_label, 2),
        ("فرق_سديم_نصف_الكرة_الجنوبي", southern_nebula_names_diff, 2),
        ("نسبة_انحراف_سديمي", southern_nebula_names_percent, 2),
        ("اتجاه_انحراف_سديمي", southern_nebula_names_direction, 2),
        ("تغير_صفاء_مياه_ينابيع_جبلية", mountain_spring_water_clarity_gain, 2),
        ("مستوى_صفاء_مياه_ينابيع_جبلية", mountain_spring_water_clarity_level, 1),
        ("متوسط_صفاء_مياه_ينابيع_جبلية", mountain_spring_water_clarity_average, 1),
        ("مجموع_مبارزة_تاريخية_يوم", historical_fencing_training_day_total, 2),
        ("حصة_تمرين_مبارزة", fencing_drill_share, 2),
        ("حالة_مبارزة_تاريخية_يوم", historical_fencing_training_day_state, 2),
        ("عرض_معرض_مخطوطات_فلكية_قيمة", astronomy_manuscript_case_width_dp, 1),
        ("استدارة_شارة_ورشة_زجاج_منفوخ_قيمة", blown_glass_workshop_badge_radius_dp, 1),
        ("حشوة_صف_جدول_مسرح_دمى_قفازية_قيمة", glove_puppet_theatre_row_padding_dp, 1),
        ("حجم_أيقونة_شريط_تحرير_مجلة_أطفال_مصورة_قيمة", illustrated_children_magazine_toolbar_icon_size_dp, 1),
        ("نظف_رمز_فني_صيانة_منارات_ساحلية_قديمة", normalize_coastal_lighthouse_maintenance_technician, 1),
        ("هل_رمز_فني_صيانة_منارات_ساحلية_قديمة_شكلي", is_valid_coastal_lighthouse_maintenance_technician, 1),
        ("رقم_رمز_فني_صيانة_منارات_ساحلية_قديمة", coastal_lighthouse_maintenance_technician_number, 1),
        ("وصف_طول_مجداف_كانو_نهري_خشبي", river_canoe_paddle_length_label, 1),
        ("باقي_عن_مرجع_مجداف_كانو_نهري", river_canoe_paddle_length_left, 1),
        ("حصص_تعليم_عزف_طنبور_شرقي_باقية", tanbur_playing_lessons_left, 2),
        ("سعر_حصة_عزف_طنبور", tanbur_playing_lessons_price, 2),
        ("أغراض_تخييم_ثلجي_ناقصة", snowy_camping_kit_missing, 1),
        ("نسبة_تجهيز_عدة_تخييم_ثلجي_شتوي", snowy_camping_kit_percent_calc, 1),
        ("إجمالي_استئجار_قاعة_بروفات_جوقة_أندلسية", andalusian_choir_rehearsal_total, 3),
        ("نصيب_قاعة_جوقة_أندلسية", andalusian_choir_rehearsal_share, 3),
        ("رفوف_أسطوانات_شمعية_باقية", wax_cylinders_left, 1),
        ("نسبة_ترتيب_رفوف_أسطوانات_شمعية", wax_cylinders_percent, 1),
        ("ورش_صابون_غار_باقية", laurel_soap_making_left, 2),
        ("سعر_ورشة_صابون_غار", laurel_soap_making_price, 2),
        ("قوارير_زيت_مسك_ناقصة", musk_oil_vials_missing, 1),
        ("نسبة_توفر_قوارير_زيت_مسك", musk_oil_vials_percent, 1),
        ("ورش_ترميم_فسيفساء_حجرية_باقية", stone_mosaic_restoration_left, 2),
        ("سعر_ورشة_ترميم_فسيفساء", stone_mosaic_restoration_price, 2),
        ("أسماء_شلالات_العالم_باقية", world_waterfalls_names_memorization_left, 1),
        ("نسبة_حفظ_أسماء_شلالات_العالم_الكبرى", world_waterfalls_names_memorization_percent, 1),
        ("إجمالي_قطار_جبلي_مسنن_سياحي", heritage_cog_railway_trip_total, 2),
        ("باقي_حساب_قطار_جبلي_مسنن", heritage_cog_railway_trip_balance, 3),
        ("بطاقات_نباتية_مضغوطة_باقية", pressed_botanical_cards_left, 1),
        ("نسبة_ترتيب_بطاقات_نباتية_مضغوطة_نادرة", pressed_botanical_cards_percent, 1),
        ("إجمالي_ملعب_كريكيت_جلسات", outdoor_cricket_pitch_total, 4),
        ("نصيب_لاعب_كريكيت", outdoor_cricket_pitch_share, 4),
        ("أغراض_تسلق_جليد_ناقصة", ice_climbing_kit_missing, 1),
        ("نسبة_تجهيز_تسلق_جليد", ice_climbing_kit_percent, 1),
        ("إجمالي_حجز_تسجيل_بودكاست_تراثي", heritage_podcast_studio_total, 3),
        ("نصيب_استوديو_تسجيل_بودكاست_تراثي", heritage_podcast_studio_share, 3),
        ("فحوص_مصابيح_زيتية_متأخرة", oil_lamp_check_overdue, 1),
        ("أقرب_فحص_مصباح_زيتي", oil_lamp_check_next, 1),
        ("مكونات_أندرويد_دي_جي",
         lambda: list(ANDROID_DJ_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
