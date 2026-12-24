"""موجة CT — أندرويد وتصميم: ميزانية إضاءة مسرح عرائس ظل بحصة
وتراكمي وهدف أبيات شعر نبطي محفوظة بفرق ونسبة انحراف ومؤشر
نضج ثمار مانجو مزرعة بمستوى وتغير عن أول جلسة وساعات ربابة
وسمسمية (Canvas)، منتقيات عرض درج فهرس خرائط أطلس واستدارة
بطاقة دعوة معرض أزياء تراثية وحشوة صف جدول تدريب رماية قوس وحجم أيقونة شريط رسم خرائط ذهنية، حقلا
رمز مشغل صيانة أبراج حمام زاجل شكلي وطول لوح تزلج مائي يدوي، وبطاقات ولوحات
زجاجية (مزمار بلدي/عدة تصوير فلكي ليلي/قاعة بروفات فرقة نحاسية/أدراج خيوط حريرية/حفر أرابيسك/عبوات معجون ترميم لوحات/عطور طبيعية/حفظ أسماء كوكبات/تلفريك جبلي/
عملات معدنية تذكارية/كرة طائرة/عدة تخييم صحراوي ليلي/تعليق صوتي/مضخات ري شمسية
حقلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveCT.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
مزمار بلدي ولا ورش حفر أرابيسك ولا تأجير قاعة بروفات فرقة نحاسية أو تلفريك جبلي ولا حجز
كرة طائرة أو تعليق صوتي ولا ورش عطور ولا فحص مضخات ري شمسية
حقيقي، ومؤشر النضج وساعات الربابة والسمسمية أرقام معطاة
مش قياس نضج فعلي ولا تتبع عزف. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز مشغل صيانة أبراج الحمام الزاجل تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول لوح التزلج المائي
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

__all__ = ["WAVE_CT_ARITY", "WAVE_CT_CONTAINER", "check_wave_ct",
           "make_wave_ct_builtins", "shadow_puppet_lighting_budget_total",
           "shadow_puppet_lighting_budget_share", "shadow_puppet_lighting_budget_label", "nabati_poetry_verses_diff",
           "nabati_poetry_verses_percent", "nabati_poetry_verses_direction", "mango_farm_ripeness_gain",
           "mango_farm_ripeness_level", "mango_farm_ripeness_average",
           "rababa_simsimiyya_practice_day_total", "rababa_practice_share", "rababa_simsimiyya_practice_day_state",
           "atlas_maps_index_drawer_width_dp", "heritage_fashion_invitation_radius_dp",
           "archery_training_schedule_row_padding_dp", "mind_map_toolbar_icon_size_dp", "normalize_carrier_pigeon_tower_service",
           "is_valid_carrier_pigeon_tower_service", "carrier_pigeon_tower_service_number", "wakeboard_length_label",
           "wakeboard_length_left", "baladi_mizmar_lessons_left", "baladi_mizmar_lessons_price",
           "astrophotography_kit_missing", "astrophotography_kit_percent_calc", "brass_band_rehearsal_total",
           "brass_band_rehearsal_share", "silk_embroidery_threads_left", "silk_embroidery_threads_percent",
           "arabesque_wood_carving_left", "arabesque_wood_carving_price",
           "painting_restoration_paste_tubes_missing", "painting_restoration_paste_tubes_percent", "natural_perfume_left",
           "natural_perfume_price", "constellation_names_memorization_left", "constellation_names_memorization_percent",
           "mountain_cable_car_trip_total", "mountain_cable_car_trip_balance", "commemorative_coins_left",
           "commemorative_coins_percent", "beach_volleyball_court_total", "beach_volleyball_court_share",
           "desert_night_camping_kit_missing", "desert_night_camping_kit_percent", "voiceover_recording_studio_total", "voiceover_recording_studio_share", "solar_irrigation_pump_check_overdue", "solar_irrigation_pump_check_next",
           "validate_shadow_puppet_lighting_budget", "validate_nabati_poetry_verses",
           "validate_mango_ripeness", "validate_rababa_simsimiyya_practice",
           "validate_astrophotography_kit", "validate_silk_embroidery_thread_drawers",
           "validate_painting_restoration_paste_tubes", "validate_constellation_names_memorization",
           "validate_commemorative_coins", "validate_desert_night_camping_kit",
           "validate_solar_irrigation_pump_check", "ANDROID_CT_COMPONENTS",
           "ATLAS_MAPS_INDEX_DRAWER_WIDTHS", "HERITAGE_FASHION_INVITATION_RADII",
           "ARCHERY_TRAINING_SCHEDULE_ROW_PADDINGS", "MIND_MAP_TOOLBAR_ICON_SIZES"]

ATLAS_MAPS_INDEX_DRAWER_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("واسعة", 400)]
HERITAGE_FASHION_INVITATION_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
ARCHERY_TRAINING_SCHEDULE_ROW_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("واسعة", 24)]
MIND_MAP_TOOLBAR_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def shadow_puppet_lighting_budget_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def shadow_puppet_lighting_budget_share(count, total):
    """حصة بند أدوات إضاءة_عرائس_الظل بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def shadow_puppet_lighting_budget_label(count, total):
    share = shadow_puppet_lighting_budget_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def nabati_poetry_verses_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def nabati_poetry_verses_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def nabati_poetry_verses_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def mango_farm_ripeness_gain(first, current):
    """تحسن مؤشر النضج عن أول فجر بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def mango_farm_ripeness_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def mango_farm_ripeness_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def rababa_simsimiyya_practice_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def rababa_practice_share(playing, notation):
    total = rababa_simsimiyya_practice_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def rababa_simsimiyya_practice_day_state(playing, notation):
    total = rababa_simsimiyya_practice_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def atlas_maps_index_drawer_width_dp(name):
    return _table(ATLAS_MAPS_INDEX_DRAWER_WIDTHS, name)


def heritage_fashion_invitation_radius_dp(name):
    return _table(HERITAGE_FASHION_INVITATION_RADII, name)


def archery_training_schedule_row_padding_dp(name):
    return _table(ARCHERY_TRAINING_SCHEDULE_ROW_PADDINGS, name)


def mind_map_toolbar_icon_size_dp(name):
    return _table(MIND_MAP_TOOLBAR_ICON_SIZES, name)


def normalize_carrier_pigeon_tower_service(value):
    """رمز مشغل أبراج حمام زاجل شكلي ABC123؛ مش عضوية ولا تحقق من جهة."""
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


def is_valid_carrier_pigeon_tower_service(value):
    return normalize_carrier_pigeon_tower_service(value) != ""


def carrier_pigeon_tower_service_number(value):
    code = normalize_carrier_pigeon_tower_service(value)
    return int(code[3:]) if code else -1


def wakeboard_length_label(centimeters):
    """وصف طول لوح تزلج مائي مدخل يدوياً بالسنتيمتر؛ قياس يدوي بس."""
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


def wakeboard_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def baladi_mizmar_lessons_left(total, attended):
    return _session_left(total, attended)


def baladi_mizmar_lessons_price(total_price, total):
    return _session_price(total_price, total)


def brass_band_rehearsal_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def brass_band_rehearsal_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(brass_band_rehearsal_total(amount, price_per_hour, kits)
                   / _num(kits))


def arabesque_wood_carving_left(total, attended):
    return _session_left(total, attended)


def arabesque_wood_carving_price(total_price, total):
    return _session_price(total_price, total)


def natural_perfume_left(total, used):
    return _session_left(total, used)


def natural_perfume_price(total_price, total):
    return _session_price(total_price, total)


def mountain_cable_car_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def mountain_cable_car_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, mountain_cable_car_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def beach_volleyball_court_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def beach_volleyball_court_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(beach_volleyball_court_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def voiceover_recording_studio_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def voiceover_recording_studio_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(voiceover_recording_studio_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def astrophotography_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def astrophotography_kit_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def silk_embroidery_threads_left(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[0]


def silk_embroidery_threads_percent(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[1]


def painting_restoration_paste_tubes_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def painting_restoration_paste_tubes_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def constellation_names_memorization_left(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[0]


def constellation_names_memorization_percent(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[1]


def commemorative_coins_left(items):
    return _left_percent(items, "عملات", "مرتبة", "coins", "sorted")[0]


def commemorative_coins_percent(items):
    return _left_percent(items, "عملات", "مرتبة", "coins", "sorted")[1]


def desert_night_camping_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def desert_night_camping_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def solar_irrigation_pump_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def solar_irrigation_pump_check_next(items):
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


def validate_shadow_puppet_lighting_budget(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_إضاءة_مسرح_عرائس_ظل", line,
                  [("مبلغ", "amount", 0)])
    total = shadow_puppet_lighting_budget_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات إضاءة_عرائس_الظل بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": shadow_puppet_lighting_budget_share(count, total),
                    "تراكمي": shadow_puppet_lighting_budget_share(cumulative, total),
                    "وصف": shadow_puppet_lighting_budget_label(count, total)})
    return out


def validate_nabati_poetry_verses(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_حفظ_أبيات_شعر_نبطي", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات الشعر_النبطي وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات الشعر_النبطي لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": nabati_poetry_verses_diff(goal, done),
                    "نسبة_انحراف": nabati_poetry_verses_percent(
                        goal, done),
                    "اتجاه": nabati_poetry_verses_direction(
                        goal, done)})
    return out


def validate_mango_ripeness(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_نضج_ثمار_مانجو_مزرعة", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر النضج لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": mango_farm_ripeness_gain(first, index),
                    "مستوى": mango_farm_ripeness_level(index)})
    return out


def validate_rababa_simsimiyya_practice(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_عزف_ربابة_وسمسمية", line,
                  [("ربابة", "rababa", 0),
                   ("سمسمية", "simsimiyya", 0)])
    out = []
    for r in words:
        playing, notation = _num(r["ربابة"]), _num(r["سمسمية"])
        if playing < 0 or notation < 0:
            raise SahlError(
                "ساعات الربابة والسمسمية ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "ربابة": _norm(playing),
                    "سمسمية": _norm(notation),
                    "مجموع": rababa_simsimiyya_practice_day_total(playing, notation),
                    "حصة_ربابة": rababa_practice_share(
                        playing, notation),
                    "حالة": rababa_simsimiyya_practice_day_state(playing, notation)})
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


def validate_astrophotography_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض التصوير الفلكي لازم موجب والجاهز بين صفر والعدد")


def validate_silk_embroidery_thread_drawers(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري", "أدراج", "مرتبة",
        "drawers", "sorted", 6,
        "أدراج خيوط التطريز الحريري لازم موجبة والمرتبة بين صفر وعددها")


def validate_painting_restoration_paste_tubes(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_عبوات_معجون_ترميم_لوحات", "عدد", "متوفر",
        "count", "available", 10,
        "عدد عبوات معجون الترميم لازم موجب والمتوفر بين صفر والعدد")


def validate_constellation_names_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية", "أسماء", "حفظت",
        "words", "mastered", 24,
        "أسماء الأسماء_كوكبات لازم موجبة والمحفوظة بين صفر وعددها")


def validate_commemorative_coins(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_عملات_معدنية_تذكارية", "عملات", "مرتبة",
        "coins", "sorted", 20,
        "عملات معدنية تذكارية لازم موجبة والمرتبة بين صفر وعددها")


def validate_desert_night_camping_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض التخييم الصحراوي لازم موجب والجاهز بين صفر والعدد")


def validate_solar_irrigation_pump_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_مضخات_ري_شمسية_حقلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص المضخات الشمسية لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_إضاءة_مسرح_عرائس_ظل", "shadow_puppet_lighting_budget_value", "shadowPuppetLightingBudgetValue", 1, 1),
    ("حدث_ميزانية_إضاءة_مسرح_عرائس_ظل", "update_shadow_puppet_lighting_budget", "updateShadowPuppetLightingBudget", 2, 2),
    ("أكبر_بند_إضاءة_مسرح_عرائس_ظل", "shadow_puppet_lighting_budget_biggest", "shadowPuppetLightingBudgetBiggest", 1, 1),
    ("قيمة_هدف_شعر_نبطي", "nabati_poetry_goal_value", "nabatiPoetryGoalValue", 1, 1),
    ("حدث_هدف_شعر_نبطي", "update_nabati_poetry_goal", "updateNabatiPoetryGoal", 2, 2),
    ("أكبر_فرق_نبطي", "nabati_poetry_verses_best", "nabati_poetryLinesBest", 1, 1),
    ("قيمة_نضج_ثمار_مانجو_مزرعة", "mango_farm_ripeness_value", "mangoFarmRipenessValue", 1, 1),
    ("حدث_نضج_ثمار_مانجو_مزرعة", "update_mango_farm_ripeness", "updateMangoFarmRipeness", 2, 2),
    ("أعلى_نضج_ثمار_مانجو_مزرعة", "mango_farm_ripeness_top", "mangoFarmRipenessTop", 1, 1),
    ("قيمة_ربابة_وسمسمية_يوم", "rababa_simsimiyya_practice_value", "rababaSimsimiyyaPracticeValue", 1, 1),
    ("حدث_ربابة_وسمسمية", "update_rababa_simsimiyya_practice", "updateRababaSimsimiyyaPractice", 2, 2),
    ("أعلى_ربابة_وسمسمية_يوم", "rababa_simsimiyya_practice_peak_day", "rababaSimsimiyyaPracticePeakDay", 1, 1),
    ("قيمة_عرض_فهرس_خرائط_أطلس", "atlas_maps_index_drawer_width_value", "atlasMapsIndexDrawerWidthValue", 1, 1),
    ("عين_عرض_فهرس_خرائط_أطلس", "set_atlas_maps_index_drawer_width", "setAtlasMapsIndexDrawerWidth", 2, 2),
    ("عرض_فهرس_خرائط_أطلس_منتقي", "atlas_maps_index_drawer_width_of", "atlasMapsIndexDrawerWidthOf", 1, 1),
    ("قيمة_استدارة_بطاقة_دعوة_معرض_أزياء", "heritage_fashion_invitation_radius_value", "heritageFashionInvitationRadiusValue", 1, 1),
    ("عين_استدارة_بطاقة_دعوة_معرض_أزياء", "set_heritage_fashion_invitation_radius", "setHeritageFashionInvitationRadius", 2, 2),
    ("استدارة_بطاقة_دعوة_معرض_أزياء_منتقي", "heritage_fashion_invitation_radius_of", "heritageFashionInvitationRadiusOf", 1, 1),
    ("قيمة_حشوة_صف_جدول_تدريب_رماية_قوس", "archery_training_schedule_row_padding_value", "archeryTrainingScheduleRowPaddingValue", 1, 1),
    ("عين_حشوة_صف_جدول_تدريب_رماية_قوس", "set_archery_training_schedule_row_padding", "setArcheryTrainingScheduleRowPadding", 2, 2),
    ("حشوة_صف_جدول_تدريب_رماية_قوس_منتقي", "archery_training_schedule_row_padding_of", "archeryTrainingScheduleRowPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_شريط_رسم_خرائط_ذهنية", "mind_map_toolbar_icon_size_value", "mindMapToolbarIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_شريط_رسم_خرائط_ذهنية", "set_mind_map_toolbar_icon_size", "setMindMapToolbarIconSize", 2, 2),
    ("حجم_أيقونة_شريط_رسم_خرائط_ذهنية_منتقي", "mind_map_toolbar_icon_size_of", "mindMapToolbarIconSizeOf", 1, 1),
    ("قيمة_رمز_مشغل_صيانة_أبراج_حمام_زاجل", "carrier_pigeon_tower_service_code_value", "carrierPigeonTowerServiceCodeValue", 1, 1),
    ("عين_رمز_مشغل_صيانة_أبراج_حمام_زاجل", "set_carrier_pigeon_tower_service_code", "setCarrierPigeonTowerServiceCode", 2, 2),
    ("هل_رمز_مشغل_صيانة_أبراج_حمام_زاجل_صحيح", "carrier_pigeon_tower_service_code_valid", "carrierPigeonTowerServiceCodeValid", 1, 1),
    ("قيمة_طول_لوح_تزلج_مائي", "wakeboard_length_value", "wakeboardLengthValue", 1, 1),
    ("عين_طول_لوح_تزلج_مائي", "set_wakeboard_length", "setWakeboardLength", 2, 2),
    ("وصف_طول_لوح_تزلج_مائي_حقل", "wakeboard_length_label_of", "wakeboardLengthLabelOf", 1, 1),
    ("قيمة_حصص_تعليم_مزمار_بلدي", "baladi_mizmar_lessons_sessions_value", "baladiMizmarLessonsValue", 1, 1),
    ("احضر_حصة_مزمار_بلدي", "attend_baladi_mizmar_lesson", "attendBaladiMizmarLessons", 1, 1),
    ("باقي_مزمار_بلدي_بطاقة", "baladi_mizmar_lessons_sessions_left_of", "baladiMizmarLessonsLeftOf", 1, 1),
    ("قيمة_عدة_تصوير_فلكي_ليلي", "astrophotography_kit_value", "astrophotographyKitValue", 1, 1),
    ("جهز_غرض_تصوير_فلكي", "prepare_astrophotography_item", "prepareAstrophotographyItem", 2, 3),
    ("ناقص_عدة_تصوير_فلكي_ليلي_لوحة", "astrophotography_kit_missing_of", "astrophotographyKitMissingOf", 1, 1),
    ("قيمة_قاعة_بروفات_فرقة_نحاسية", "brass_band_rehearsal_hall_value", "brassBandRehearsalHallValue", 1, 1),
    ("بدل_جاهزية_قاعة_بروفات", "toggle_brass_band_rehearsal_hall_ready", "toggleBrassBandRehearsalHallReady", 1, 1),
    ("إجمالي_قاعة_بروفات_بطاقة", "brass_band_rehearsal_hall_total_of", "brassBandRehearsalHallTotalOf", 1, 1),
    ("قيمة_أدراج_خيوط_حريرية", "silk_embroidery_thread_drawers_value", "silkEmbroideryThreadDrawersValue", 1, 1),
    ("رتب_درج_خيوط_حريرية", "sort_silk_embroidery_thread_drawers", "sortSilkEmbroideryThreadDrawers", 2, 3),
    ("باقي_أدراج_خيوط_حريرية_لوحة", "silk_thread_drawers_left_of", "silkEmbroideryThreadDrawersLeftOf", 1, 1),
    ("قيمة_ورش_حفر_أرابيسك", "arabesque_wood_carving_workshops_value", "arabesqueWoodCarvingValue", 1, 1),
    ("احضر_ورشة_حفر_أرابيسك", "attend_arabesque_wood_carving_lesson", "attendArabesqueWoodCarvingLesson", 1, 1),
    ("باقي_ورش_حفر_أرابيسك_بطاقة", "arabesque_wood_carving_left_of", "arabesqueWoodCarvingLeftOf", 1, 1),
    ("قيمة_عبوات_معجون_ترميم", "painting_restoration_paste_tubes_value", "paintingRestorationPasteTubesValue", 1, 1),
    ("وفر_عبوة_معجون_ترميم", "stock_painting_restoration_paste_tubes", "stockPaintingRestorationPasteTubes", 2, 3),
    ("ناقص_عبوات_معجون_ترميم_لوحة", "painting_restoration_paste_tubes_missing_of", "paintingRestorationPasteTubesMissingOf", 1, 1),
    ("قيمة_ورش_صناعة_عطور_طبيعية", "natural_perfume_lesson_value", "naturalPerfumeValue", 1, 1),
    ("احضر_ورشة_عطور_طبيعية", "attend_natural_perfume_workshop", "attendNaturalPerfumeWorkshop", 1, 1),
    ("باقي_ورش_صناعة_عطور_طبيعية_بطاقة", "natural_perfume_left_of", "naturalPerfumeLeftOf", 1, 1),
    ("قيمة_حفظ_أسماء_كوكبات", "constellation_names_memorization_value", "constellationNamesMemorizationValue", 1, 1),
    ("تقدم_اسم_كوكبة", "advance_constellation_names_memorization_word", "advanceConstellationNamesMemorizationWord", 2, 3),
    ("باقي_أسماء_كوكبات_لوحة", "constellation_names_memorization_left_of", "constellationNamesMemorizationLeftOf", 1, 1),
    ("قيمة_تلفريك_جبلي", "mountain_cable_car_trip_value", "mountainCableCarTripValue", 1, 1),
    ("بدل_تأكيد_تلفريك_جبلي", "toggle_mountain_cable_car_trip_confirm", "toggleMountainCableCarTripConfirm", 1, 1),
    ("باقي_تلفريك_جبلي_بطاقة", "mountain_cable_car_trip_balance_of", "mountainCableCarTripBalanceOf", 1, 1),
    ("قيمة_عملات_معدنية_تذكارية", "commemorative_coins_value", "commemorativeCoinsValue", 1, 1),
    ("رتب_عملة_معدنية_تذكارية", "sort_commemorative_coins", "sortCommemorativeCoins", 2, 3),
    ("باقي_عملات_معدنية_تذكارية_لوحة", "commemorative_coins_left_of", "commemorativeCoinsLeftOf", 1, 1),
    ("قيمة_ملعب_كرة_طائرة", "beach_volleyball_court_value", "beachVolleyballCourtValue", 1, 1),
    ("بدل_جاهزية_ملعب_كرة_طائرة", "toggle_beach_volleyball_court_ready", "toggleBeachVolleyballHallReady", 1, 1),
    ("إجمالي_ملعب_كرة_طائرة_بطاقة", "beach_volleyball_court_total_of", "beachVolleyballCourtTotalOf", 1, 1),
    ("قيمة_عدة_تخييم_صحراوي_ليلي", "desert_night_camping_kit_value", "desertNightCampingKitValue", 1, 1),
    ("جهز_غرض_تخييم_صحراوي", "prepare_desert_camping_item", "prepareDesertNightCampingItem", 2, 3),
    ("ناقص_عدة_تخييم_صحراوي_ليلي_لوحة", "desert_night_camping_kit_missing_of", "desertNightCampingKitMissingOf", 1, 1),
    ("قيمة_استوديو_تسجيل_تعليق_صوتي", "voiceover_recording_studio_value", "voiceoverRecordingStudioValue", 1, 1),
    ("بدل_تأكيد_استوديو_تعليق_صوتي", "toggle_voiceover_recording_studio_confirm", "toggleVoiceoverRecordingStudioConfirm", 1, 1),
    ("إجمالي_تعليق_صوتي_بطاقة", "voiceover_recording_studio_total_of", "voiceoverRecordingStudioTotalOf", 1, 1),
    ("قيمة_لوحة_مضخات_شمسية", "solar_irrigation_pump_check_value", "solarIrrigationPumpCheckValue", 1, 1),
    ("بدل_تم_فحص_مضخة", "toggle_solar_irrigation_pump_check_done", "toggleSolarIrrigationPumpCheckDone", 2, 2),
    ("متأخرات_فحص_مضخةات_لوحة", "solar_irrigation_pump_check_overdue_of", "solarIrrigationPumpCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_إضاءة_مسرح_عرائس_ظل", "shadow_puppet_lighting_budget_total", "shadowPuppetLightingBudgetTotal", 1, 1),
    ("حصة_بند_إضاءة_مسرح_عرائس_ظل", "shadow_puppet_lighting_budget_share", "shadowPuppetLightingBudgetShare", 2, 2),
    ("وصف_بند_إضاءة_مسرح_عرائس_ظل", "shadow_puppet_lighting_budget_label", "shadowPuppetLightingBudgetLabel", 2, 2),
    ("فرق_أبيات_نبطية", "nabati_poetry_verses_diff", "nabati_poetryLinesDiff", 2, 2),
    ("نسبة_انحراف_نبطي", "nabati_poetry_verses_percent", "nabati_poetryLinesPercent", 2, 2),
    ("اتجاه_انحراف_نبطي", "nabati_poetry_verses_direction", "nabati_poetryLinesDirection", 2, 2),
    ("تغير_نضج_ثمار_مانجو_مزرعة", "mango_farm_ripeness_gain", "mangoFarmRipenessGain", 2, 2),
    ("مستوى_نضج_ثمار_مانجو", "mango_farm_ripeness_level", "mangoFarmRipenessLevel", 1, 1),
    ("متوسط_نضج_ثمار_مانجو_مزرعة", "mango_farm_ripeness_average", "mangoFarmRipenessAverage", 1, 1),
    ("مجموع_ربابة_وسمسمية_يوم", "rababa_simsimiyya_practice_day_total", "rababaSimsimiyyaPracticeDayTotal", 2, 2),
    ("حصة_ربابة", "rababa_practice_share", "rababaPracticeShare", 2, 2),
    ("حالة_ربابة_وسمسمية_يوم", "rababa_simsimiyya_practice_day_state", "rababaSimsimiyyaPracticeDayState", 2, 2),
    ("عرض_فهرس_خرائط_أطلس_قيمة", "atlas_maps_index_drawer_width_dp", "atlasMapsIndexDrawerWidthDp", 1, 1),
    ("استدارة_بطاقة_دعوة_معرض_أزياء_قيمة", "heritage_fashion_invitation_radius_dp", "heritageFashionInvitationRadiusDp", 1, 1),
    ("حشوة_صف_جدول_تدريب_رماية_قوس_قيمة", "archery_training_schedule_row_padding_dp", "archeryTrainingScheduleRowPaddingDp", 1, 1),
    ("حجم_أيقونة_شريط_رسم_خرائط_ذهنية_قيمة", "mind_map_toolbar_icon_size_dp", "mindMapToolbarIconSizeDp", 1, 1),
    ("نظف_رمز_مشغل_صيانة_أبراج_حمام_زاجل", "normalize_carrier_pigeon_tower_service_code", "normalizeCarrierPigeonTowerServiceCode", 1, 1),
    ("هل_رمز_مشغل_صيانة_أبراج_حمام_زاجل_شكلي", "is_valid_carrier_pigeon_tower_service_code", "isValidCarrierPigeonTowerServiceCode", 1, 1),
    ("رقم_رمز_مشغل_صيانة_أبراج_حمام_زاجل", "carrier_pigeon_tower_service_code_number", "carrierPigeonTowerServiceCodeNumber", 1, 1),
    ("وصف_طول_لوح_تزلج_مائي_يدوي", "wakeboard_length_label", "wakeboardLengthLabel", 1, 1),
    ("باقي_عن_مرجع_لوح_تزلج_مائي", "wakeboard_length_left", "wakeboardLengthLeft", 1, 1),
    ("حصص_تعليم_مزمار_بلدي_باقية", "baladi_mizmar_lessons_sessions_remaining", "baladiMizmarLessonsSessionsLeft", 2, 2),
    ("سعر_حصة_مزمار_بلدي", "baladi_mizmar_lessons_class_price", "baladiMizmarLessonsSessionPrice", 2, 2),
    ("أغراض_تصوير_فلكي_ناقصة", "astrophotography_items_missing", "astrophotographyItemsMissing", 1, 1),
    ("نسبة_تجهيز_عدة_تصوير_فلكي_ليلي", "astrophotography_kit_percent", "astrophotographyKitPercent", 1, 1),
    ("إجمالي_استئجار_قاعة_بروفات_فرقة_نحاسية", "brass_band_rehearsal_hall_total", "brassBandRehearsalHallTotal", 3, 3),
    ("نصيب_قاعة_بروفات", "brass_band_rehearsal_hall_share", "brassBandRehearsalHallShare", 3, 3),
    ("أدراج_خيوط_حريرية_باقية", "silk_thread_drawers_left", "silkEmbroideryThreadDrawersLeft", 1, 1),
    ("نسبة_ترتيب_أدراج_خيوط_حريرية", "silk_thread_drawers_percent", "silkEmbroideryThreadDrawersPercent", 1, 1),
    ("ورش_حفر_أرابيسك_باقية", "arabesque_wood_carving_left", "arabesqueWoodCarvingLeft", 2, 2),
    ("سعر_ورشة_حفر_أرابيسك", "arabesque_wood_carving_price", "arabesqueWoodCarvingPrice", 2, 2),
    ("عبوات_معجون_ترميم_ناقصة", "painting_restoration_paste_tubes_missing", "paintingRestorationPasteTubesMissing", 1, 1),
    ("نسبة_توفر_عبوات_معجون_ترميم", "painting_restoration_paste_tubes_stock_percent", "paintingRestorationPasteTubesStockPercent", 1, 1),
    ("ورش_صناعة_عطور_طبيعية_باقية", "natural_perfume_workshops_left", "naturalPerfumeWorkshopsLeft", 2, 2),
    ("سعر_ورشة_عطور_طبيعية", "natural_perfume_workshop_price", "naturalPerfumeWorkshopPrice", 2, 2),
    ("أسماء_كوكبات_باقية", "constellation_names_memorization_words_left", "constellationNamesMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أسماء_كوكبات", "constellation_names_memorization_percent", "constellationNamesMemorizationPercent", 1, 1),
    ("إجمالي_تلفريك_جبلي_نهري", "mountain_cable_car_trip_total", "mountainCableCarTripTotal", 2, 2),
    ("باقي_حساب_تلفريك_جبلي", "mountain_cable_car_trip_balance", "mountainCableCarTripBalance", 3, 3),
    ("عملات_معدنية_تذكارية_باقية", "commemorative_coins_left", "commemorativeCoinsLeft", 1, 1),
    ("نسبة_ترتيب_عملات_معدنية_تذكارية", "commemorative_coins_percent", "commemorativeCoinsPercent", 1, 1),
    ("إجمالي_ملعب_كرة_طائرة_جلسات", "beach_volleyball_court_total", "beachVolleyballCourtTotal", 4, 4),
    ("نصيب_لاعب_كرة_طائرة", "beach_volleyball_court_player_share", "beachVolleyballParticipantShare", 4, 4),
    ("أغراض_تخييم_صحراوي_ناقصة", "desert_camping_items_missing", "desertNightCampingItemsMissing", 1, 1),
    ("نسبة_تجهيز_تخييم_صحراوي", "desert_night_camping_kit_percent", "desertNightCampingKitPercent", 1, 1),
    ("إجمالي_حجز_تعليق_صوتي", "voiceover_recording_studio_total", "voiceoverRecordingStudioTotal", 3, 3),
    ("نصيب_استوديو_تسجيل_تعليق_صوتي", "voiceover_recording_studio_share", "voiceoverRecordingStudioShare", 3, 3),
    ("فحوص_مضخات_متأخرة", "solar_irrigation_pump_checks_overdue", "solarIrrigationPumpChecksOverdue", 1, 1),
    ("أقرب_فحص_مضخة", "solar_irrigation_pump_check_next", "solarIrrigationPumpCheckNext", 1, 1),
    ("مكونات_أندرويد_سي_تي", "android_ct_components", "androidCtComponents", 0, 0),
]
WAVE_CT_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_CT_ARITY[_ar] = (_lo, _hi, f"SahlWaveCT.{_java}")
    WAVE_CT_ARITY[_en] = (_lo, _hi, f"SahlWaveCT.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_إضاءة_مسرح_عرائس_ظل", "shadow_puppet_lighting_budget_cost_chart", "shadowPuppetLightingBudgetCostChart"),
    ("رسم_هدف_حفظ_أبيات_شعر_نبطي", "nabati_poetry_goal_chart", "nabatiPoetryGoalChart"),
    ("رسم_مؤشر_نضج_ثمار_مانجو_مزرعة", "mango_farm_ripeness_chart", "mangoFarmRipenessChart"),
    ("رسم_ساعات_عزف_ربابة_وسمسمية", "rababa_simsimiyya_practice_chart", "rababaSimsimiyyaPracticeChart"),
    ("منتقي_عرض_درج_فهرس_خرائط_أطلس", "atlas_maps_index_drawer_width_picker", "atlasMapsIndexDrawerWidthPicker"),
    ("منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية", "heritage_fashion_invitation_radius_picker", "heritageFashionInvitationRadiusPicker"),
    ("منتقي_حشوة_صف_جدول_تدريب_رماية_قوس", "archery_training_schedule_row_padding_picker", "archeryTrainingScheduleRowPaddingPicker"),
    ("منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية", "mind_map_toolbar_icon_size_picker", "mindMapToolbarIconSizePicker"),
    ("حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل", "carrier_pigeon_tower_service_code_input", "carrierPigeonTowerServiceCodeInput"),
    ("حقل_طول_لوح_تزلج_مائي_يدوي", "wakeboard_length_input", "wakeboardLengthInput"),
    ("بطاقة_حصص_تعليم_مزمار_بلدي", "baladi_mizmar_lessons_sessions_card", "baladiMizmarLessonsCard"),
    ("لوحة_تجهيز_عدة_تصوير_فلكي_ليلي", "astrophotography_kit_board", "astrophotographyKitBoard"),
    ("بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية", "brass_band_rehearsal_hall_card", "brassBandRehearsalHallCard"),
    ("لوحة_تنظيم_أدراج_خيوط_تطريز_حريري", "silk_embroidery_thread_drawers_board", "silkEmbroideryThreadDrawersBoard"),
    ("بطاقة_ورش_حفر_خشب_أرابيسك", "arabesque_wood_carving_workshops_card", "arabesqueWoodCarvingCard"),
    ("لوحة_جرد_عبوات_معجون_ترميم_لوحات", "painting_restoration_paste_tubes_board", "paintingRestorationPasteTubesBoard"),
    ("بطاقة_ورش_صناعة_عطور_طبيعية", "natural_perfume_workshop_card", "naturalPerfumeWorkshopCard"),
    ("لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية", "constellation_names_memorization_board", "constellationNamesMemorizationBoard"),
    ("بطاقة_رحلة_تلفريك_جبلي", "mountain_cable_car_trip_card", "mountainCableCarTripCard"),
    ("لوحة_ترتيب_عملات_معدنية_تذكارية", "commemorative_coins_board", "commemorativeCoinsBoard"),
    ("بطاقة_حجز_ملعب_كرة_طائرة_شاطئية", "beach_volleyball_court_card", "beachVolleyballCourtCard"),
    ("لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي", "desert_night_camping_kit_board", "desertNightCampingKitBoard"),
    ("بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي", "voiceover_recording_studio_hall_card", "voiceoverRecordingStudioCard"),
    ("لوحة_فحص_مضخات_ري_شمسية_حقلية", "solar_irrigation_pump_check_board", "solarIrrigationPumpCheckBoard"),
]
WAVE_CT_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_CT_CONTAINER[_ar] = f"SahlWaveCT.{_java}"
    WAVE_CT_CONTAINER[_en] = f"SahlWaveCT.{_java}"
ANDROID_CT_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_ct(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات CT."""
    list_checks = {
        "رسم_ميزانية_إضاءة_مسرح_عرائس_ظل": validate_shadow_puppet_lighting_budget,
        "shadow_puppet_lighting_budget_cost_chart": validate_shadow_puppet_lighting_budget,
        "رسم_هدف_حفظ_أبيات_شعر_نبطي": validate_nabati_poetry_verses,
        "nabati_poetry_goal_chart": validate_nabati_poetry_verses,
        "رسم_مؤشر_نضج_ثمار_مانجو_مزرعة": validate_mango_ripeness,
        "mango_farm_ripeness_chart": validate_mango_ripeness,
        "رسم_ساعات_عزف_ربابة_وسمسمية": validate_rababa_simsimiyya_practice,
        "rababa_simsimiyya_practice_chart": validate_rababa_simsimiyya_practice,
        "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي": validate_astrophotography_kit,
        "astrophotography_kit_board": validate_astrophotography_kit,
        "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري": validate_silk_embroidery_thread_drawers,
        "silk_embroidery_thread_drawers_board": validate_silk_embroidery_thread_drawers,
        "لوحة_جرد_عبوات_معجون_ترميم_لوحات": validate_painting_restoration_paste_tubes,
        "painting_restoration_paste_tubes_board": validate_painting_restoration_paste_tubes,
        "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية": validate_constellation_names_memorization,
        "constellation_names_memorization_board": validate_constellation_names_memorization,
        "لوحة_ترتيب_عملات_معدنية_تذكارية": validate_commemorative_coins,
        "commemorative_coins_board": validate_commemorative_coins,
        "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي": validate_desert_night_camping_kit,
        "desert_night_camping_kit_board": validate_desert_night_camping_kit,
        "لوحة_فحص_مضخات_ري_شمسية_حقلية": validate_solar_irrigation_pump_check,
        "solar_irrigation_pump_check_board": validate_solar_irrigation_pump_check,
    }
    option_checks = {
        "منتقي_عرض_درج_فهرس_خرائط_أطلس": lambda v: atlas_maps_index_drawer_width_dp(v) >= 0,
        "atlas_maps_index_drawer_width_picker":
            lambda v: atlas_maps_index_drawer_width_dp(v) >= 0,
        "منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية": lambda v: heritage_fashion_invitation_radius_dp(v) >= 0,
        "heritage_fashion_invitation_radius_picker": lambda v: heritage_fashion_invitation_radius_dp(v) >= 0,
        "منتقي_حشوة_صف_جدول_تدريب_رماية_قوس": lambda v: archery_training_schedule_row_padding_dp(v) >= 0,
        "archery_training_schedule_row_padding_picker": lambda v: archery_training_schedule_row_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية": lambda v: mind_map_toolbar_icon_size_dp(v) >= 0,
        "mind_map_toolbar_icon_size_picker": lambda v: mind_map_toolbar_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_تعليم_مزمار_بلدي", "baladi_mizmar_lessons_sessions_card"), 1,
         lambda v: v > 0, "حصص المزمار البلدي لازم تكون موجبة"),
        (("بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية", "brass_band_rehearsal_hall_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار قاعة بروفات الفرقة النحاسية لازم 1..12"),
        (("بطاقة_ورش_حفر_خشب_أرابيسك", "arabesque_wood_carving_workshops_card"), 1,
         lambda v: v > 0, "ورش حفر الأرابيسك لازم تكون موجبة"),
        (("بطاقة_ورش_صناعة_عطور_طبيعية", "natural_perfume_workshop_card"), 1,
         lambda v: v > 0, "ورش العطور الطبيعية لازم تكون موجبة"),
        (("بطاقة_رحلة_تلفريك_جبلي", "mountain_cable_car_trip_card"), 1,
         lambda v: 1 <= v <= 30, "ركاب رحلة التلفريك الجبلي لازم 1..30"),
        (("بطاقة_حجز_ملعب_كرة_طائرة_شاطئية", "beach_volleyball_court_card"), 1,
         lambda v: 1 <= v <= 40, "مشاركو صالة الكرة الطائرة لازم 1..40"),
        (("بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي", "voiceover_recording_studio_hall_card"), 1,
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
                if name in ("حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل",
                            "carrier_pigeon_tower_service_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_carrier_pigeon_tower_service(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_لوح_تزلج_مائي_يدوي",
                            "wakeboard_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول لوح التزلج المائي اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_ct_builtins(out=None, call_value=None):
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
     b_files_top) = chart("رسم_ميزانية_إضاءة_مسرح_عرائس_ظل",
                        validate_shadow_puppet_lighting_budget, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_حفظ_أبيات_شعر_نبطي",
                          validate_nabati_poetry_verses, "فرق")
    (b_air, b_calm_index_value, b_air_update,
     b_calm_index_top) = chart("رسم_مؤشر_نضج_ثمار_مانجو_مزرعة",
                         validate_mango_ripeness, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_عزف_ربابة_وسمسمية",
                           validate_rababa_simsimiyya_practice, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_درج_فهرس_خرائط_أطلس",
                                   ATLAS_MAPS_INDEX_DRAWER_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية",
                                 HERITAGE_FASHION_INVITATION_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_صف_جدول_تدريب_رماية_قوس", ARCHERY_TRAINING_SCHEDULE_ROW_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية",
                                MIND_MAP_TOOLBAR_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_pigeon(a, line):
        arity(a, 1, 3, "حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_carrier_pigeon_tower_service(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مشغل صيانة أبراج الحمام الزاجل لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل", title=title,
                      value=value, __cb=cb)

    def b_pigeon_set(a, line):
        arity(a, 2, 2, "عين_رمز_مشغل_صيانة_أبراج_حمام_زاجل", line)
        h = as_handle(a[0], ("حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل",),
                      "عين_رمز_مشغل_صيانة_أبراج_حمام_زاجل", line)
        raw = _text(a[1])
        value = normalize_carrier_pigeon_tower_service(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مشغل صيانة أبراج الحمام الزاجل لازم بصيغة ABC123", line)
        return set_value(h, "value", value, line)

    def _parse_length(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "طول لوح التزلج المائي لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول لوح التزلج المائي اليدوي لازم 80..200", line)
        return _norm(v)

    def _length_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": wakeboard_length_label(v),
                "باقي": wakeboard_length_left(v), "مدخلة": True}

    def b_wakeboard(a, line):
        arity(a, 1, 3, "حقل_طول_لوح_تزلج_مائي_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_length(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_لوح_تزلج_مائي_يدوي: {title} = "
             f"{_length_dict(v)['وصف']}]")
        return handle("حقل_طول_لوح_تزلج_مائي_يدوي", title=title,
                      value=v, __cb=cb)

    def b_wakeboard_value(a, line):
        arity(a, 1, 1, "قيمة_طول_لوح_تزلج_مائي", line)
        h = as_handle(a[0], ("حقل_طول_لوح_تزلج_مائي_يدوي",),
                      "قيمة_طول_لوح_تزلج_مائي", line)
        return _length_dict(h["value"])

    def b_wakeboard_set(a, line):
        arity(a, 2, 2, "عين_طول_لوح_تزلج_مائي", line)
        h = as_handle(a[0], ("حقل_طول_لوح_تزلج_مائي_يدوي",),
                      "عين_طول_لوح_تزلج_مائي", line)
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
        "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي", validate_astrophotography_kit, astrophotography_kit_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري", validate_silk_embroidery_thread_drawers, silk_embroidery_threads_left)
    (b_oilpaint, b_painting_restoration_paste_tubes_value, b_oilpaint_metric) = board(
        "لوحة_جرد_عبوات_معجون_ترميم_لوحات", validate_painting_restoration_paste_tubes, painting_restoration_paste_tubes_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية", validate_constellation_names_memorization, constellation_names_memorization_left)
    (b_coins, b_coins_value, b_coins_metric) = board(
        "لوحة_ترتيب_عملات_معدنية_تذكارية", validate_commemorative_coins, commemorative_coins_left)
    (b_camping, b_desert_night_camping_kit_value, b_camping_metric) = board(
        "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي", validate_desert_night_camping_kit, desert_night_camping_kit_missing)
    (b_solar_pump, b_solar_pump_value, b_solar_pump_metric) = board(
        "لوحة_فحص_مضخات_ري_شمسية_حقلية", validate_solar_irrigation_pump_check,
        solar_irrigation_pump_check_overdue)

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
        if kind == "بطاقة_حصص_تعليم_مزمار_بلدي":
            need(_num(s["حصص"]) > 0,
                 "حصص المزمار البلدي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص المزمار البلدي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص المزمار البلدي ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار قاعة بروفات الفرقة النحاسية لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض القاعة بروفات فرقة نحاسية وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_حفر_خشب_أرابيسك":
            need(_num(s["حصص"]) > 0,
                 "ورش حفر الأرابيسك لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش حفر الأرابيسك المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش حفر الأرابيسك ماينفعش سالباً")
        elif kind == "بطاقة_ورش_صناعة_عطور_طبيعية":
            need(_num(s["حصص"]) > 0,
                 "ورش العطور الطبيعية لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش العطور الطبيعية المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش العطور الطبيعية ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_تلفريك_جبلي":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "ركاب رحلة التلفريك الجبلي لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة المركب الشراعي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= mountain_cable_car_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_ملعب_كرة_طائرة_شاطئية":
            need(1 <= _num(s["مشاركون"]) <= 40,
                 "مشاركو صالة الكرة الطائرة لازم 1..40")
            need(_num(s["سعر_مشارك"]) >= 0
                 and _num(s["جلسات"]) >= 0
                 and _num(s["سعر_جلسة"]) >= 0,
                 "أسعار صالة الكرة الطائرة وجلساتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي":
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

    (b_mizmar, b_baladi_mizmar_lessons_sessions_value, b_mizmar_act,
     b_mizmar_metric) = card(
        "بطاقة_حصص_تعليم_مزمار_بلدي",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": baladi_mizmar_lessons_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": baladi_mizmar_lessons_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: baladi_mizmar_lessons_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_balloon, b_balloon_value, b_balloon_act,
     b_balloon_metric) = card(
        "بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية",
        ["ساعات", "سعر_ساعة", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": brass_band_rehearsal_total(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "نصيب_استوديو": brass_band_rehearsal_share(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: brass_band_rehearsal_total(s["ساعات"], s["سعر_ساعة"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_حفر_خشب_أرابيسك",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": arabesque_wood_carving_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": arabesque_wood_carving_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: arabesque_wood_carving_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_perfume, b_perfume_value, b_perfume_act,
     b_perfume_metric) = card(
        "بطاقة_ورش_صناعة_عطور_طبيعية",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": natural_perfume_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_عطور_طبيعية": natural_perfume_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: natural_perfume_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_تلفريك_جبلي",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": mountain_cable_car_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": mountain_cable_car_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       mountain_cable_car_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: mountain_cable_car_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_volleyball, b_volleyball_value, b_volleyball_act,
     b_volleyball_metric) = card(
        "بطاقة_حجز_ملعب_كرة_طائرة_شاطئية",
        ["مشاركون", "سعر_مشارك", "جلسات", "سعر_جلسة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مشاركون": int(_num(s["مشاركون"])),
                   "جلسات": int(_num(s["جلسات"])),
                   "إجمالي": beach_volleyball_court_total(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "نصيب_مشارك": beach_volleyball_court_share(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: beach_volleyball_court_total(s["مشاركون"], s["سعر_مشارك"],
                              s["جلسات"], s["سعر_جلسة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_voiceover_recording_studio_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": voiceover_recording_studio_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_ملعب": voiceover_recording_studio_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: voiceover_recording_studio_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_إضاءة_مسرح_عرائس_ظل"),
        (b_goal, "رسم_هدف_حفظ_أبيات_شعر_نبطي"),
        (b_air, "رسم_مؤشر_نضج_ثمار_مانجو_مزرعة"),
        (b_power, "رسم_ساعات_عزف_ربابة_وسمسمية"),
        (b_grid, "منتقي_عرض_درج_فهرس_خرائط_أطلس"),
        (b_badge, "منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية"),
        (b_header, "منتقي_حشوة_صف_جدول_تدريب_رماية_قوس"),
        (b_playing, "منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية"),
        (b_pigeon, "حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل"),
        (b_wakeboard, "حقل_طول_لوح_تزلج_مائي_يدوي"),
        (b_mizmar, "بطاقة_حصص_تعليم_مزمار_بلدي"),
        (b_tripbag, "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي"),
        (b_balloon, "بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية"),
        (b_drawers, "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري"),
        (b_pool, "بطاقة_ورش_حفر_خشب_أرابيسك"),
        (b_oilpaint, "لوحة_جرد_عبوات_معجون_ترميم_لوحات"),
        (b_perfume, "بطاقة_ورش_صناعة_عطور_طبيعية"),
        (b_proverb, "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية"),
        (b_hallcard, "بطاقة_رحلة_تلفريك_جبلي"),
        (b_coins, "لوحة_ترتيب_عملات_معدنية_تذكارية"),
        (b_volleyball, "بطاقة_حجز_ملعب_كرة_طائرة_شاطئية"),
        (b_camping, "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي"),
        (b_studio, "بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي"),
        (b_solar_pump, "لوحة_فحص_مضخات_ري_شمسية_حقلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_إضاءة_مسرح_عرائس_ظل": b_files_value,
        "حدث_ميزانية_إضاءة_مسرح_عرائس_ظل": b_files_update,
        "أكبر_بند_إضاءة_مسرح_عرائس_ظل": b_files_top,
        "قيمة_هدف_شعر_نبطي": b_goal_value,
        "حدث_هدف_شعر_نبطي": b_goal_update,
        "أكبر_فرق_نبطي": b_goal_top,
        "قيمة_نضج_ثمار_مانجو_مزرعة": b_calm_index_value,
        "حدث_نضج_ثمار_مانجو_مزرعة": b_air_update,
        "أعلى_نضج_ثمار_مانجو_مزرعة": b_calm_index_top,
        "قيمة_ربابة_وسمسمية_يوم": b_power_value,
        "حدث_ربابة_وسمسمية": b_power_update,
        "أعلى_ربابة_وسمسمية_يوم": b_power_top,
        "قيمة_عرض_فهرس_خرائط_أطلس": b_grid_value,
        "عين_عرض_فهرس_خرائط_أطلس": b_grid_set,
        "عرض_فهرس_خرائط_أطلس_منتقي": derived(b_grid_value,
                                     atlas_maps_index_drawer_width_dp),
        "قيمة_استدارة_بطاقة_دعوة_معرض_أزياء": b_badge_value,
        "عين_استدارة_بطاقة_دعوة_معرض_أزياء": b_badge_set,
        "استدارة_بطاقة_دعوة_معرض_أزياء_منتقي": derived(b_badge_value, heritage_fashion_invitation_radius_dp),
        "قيمة_حشوة_صف_جدول_تدريب_رماية_قوس": b_header_value,
        "عين_حشوة_صف_جدول_تدريب_رماية_قوس": b_header_set,
        "حشوة_صف_جدول_تدريب_رماية_قوس_منتقي": derived(b_header_value, archery_training_schedule_row_padding_dp),
        "قيمة_حجم_أيقونة_شريط_رسم_خرائط_ذهنية": b_playing_value,
        "عين_حجم_أيقونة_شريط_رسم_خرائط_ذهنية": b_playing_set,
        "حجم_أيقونة_شريط_رسم_خرائط_ذهنية_منتقي": derived(b_playing_value, mind_map_toolbar_icon_size_dp),
        "قيمة_رمز_مشغل_صيانة_أبراج_حمام_زاجل": lambda a, line: as_handle(
            a[0], ("حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل",), "قيمة_رمز_مشغل_صيانة_أبراج_حمام_زاجل",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_مشغل_صيانة_أبراج_حمام_زاجل",
                                        line) else None,
        "عين_رمز_مشغل_صيانة_أبراج_حمام_زاجل": b_pigeon_set,
        "هل_رمز_مشغل_صيانة_أبراج_حمام_زاجل_صحيح": lambda a, line: is_valid_carrier_pigeon_tower_service(
            as_handle(a[0], ("حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل",),
                      "هل_رمز_مشغل_صيانة_أبراج_حمام_زاجل_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_مشغل_صيانة_أبراج_حمام_زاجل_صحيح", line) else None,
        "قيمة_طول_لوح_تزلج_مائي": b_wakeboard_value,
        "عين_طول_لوح_تزلج_مائي": b_wakeboard_set,
        "وصف_طول_لوح_تزلج_مائي_حقل": lambda a, line:
            b_wakeboard_value(a, line)["وصف"],
        "قيمة_حصص_تعليم_مزمار_بلدي": b_baladi_mizmar_lessons_sessions_value,
        "احضر_حصة_مزمار_بلدي": b_mizmar_act,
        "باقي_مزمار_بلدي_بطاقة": b_mizmar_metric,
        "قيمة_عدة_تصوير_فلكي_ليلي": b_tripbag_value,
        "جهز_غرض_تصوير_فلكي": add_amount(
            "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي", validate_astrophotography_kit,
            "جاهز", "عدد", "جهز_غرض_تصوير_فلكي"),
        "ناقص_عدة_تصوير_فلكي_ليلي_لوحة": b_tripbag_metric,
        "قيمة_قاعة_بروفات_فرقة_نحاسية": b_balloon_value,
        "بدل_جاهزية_قاعة_بروفات": b_balloon_act,
        "إجمالي_قاعة_بروفات_بطاقة": b_balloon_metric,
        "قيمة_أدراج_خيوط_حريرية": b_drawers_value,
        "رتب_درج_خيوط_حريرية": add_amount(
            "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري", validate_silk_embroidery_thread_drawers,
            "مرتبة", "أدراج", "رتب_درج_خيوط_حريرية"),
        "باقي_أدراج_خيوط_حريرية_لوحة": b_drawers_metric,
        "قيمة_ورش_حفر_أرابيسك": b_pool_value,
        "احضر_ورشة_حفر_أرابيسك": b_pool_act,
        "باقي_ورش_حفر_أرابيسك_بطاقة": b_pool_metric,
        "قيمة_عبوات_معجون_ترميم": b_painting_restoration_paste_tubes_value,
        "وفر_عبوة_معجون_ترميم": add_amount(
            "لوحة_جرد_عبوات_معجون_ترميم_لوحات", validate_painting_restoration_paste_tubes,
            "متوفر", "عدد", "وفر_عبوة_معجون_ترميم"),
        "ناقص_عبوات_معجون_ترميم_لوحة": b_oilpaint_metric,
        "قيمة_ورش_صناعة_عطور_طبيعية": b_perfume_value,
        "احضر_ورشة_عطور_طبيعية": b_perfume_act,
        "باقي_ورش_صناعة_عطور_طبيعية_بطاقة": b_perfume_metric,
        "قيمة_حفظ_أسماء_كوكبات": b_proverb_value,
        "تقدم_اسم_كوكبة": add_amount(
            "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية", validate_constellation_names_memorization,
            "حفظت", "أسماء", "تقدم_اسم_كوكبة"),
        "باقي_أسماء_كوكبات_لوحة": b_proverb_metric,
        "قيمة_تلفريك_جبلي": b_hallcard_value,
        "بدل_تأكيد_تلفريك_جبلي": b_hallcard_act,
        "باقي_تلفريك_جبلي_بطاقة": b_hallcard_metric,
        "قيمة_عملات_معدنية_تذكارية": b_coins_value,
        "رتب_عملة_معدنية_تذكارية": add_amount(
            "لوحة_ترتيب_عملات_معدنية_تذكارية", validate_commemorative_coins,
            "مرتبة", "عملات", "رتب_عملة_معدنية_تذكارية"),
        "باقي_عملات_معدنية_تذكارية_لوحة": b_coins_metric,
        "قيمة_ملعب_كرة_طائرة": b_volleyball_value,
        "بدل_جاهزية_ملعب_كرة_طائرة": b_volleyball_act,
        "إجمالي_ملعب_كرة_طائرة_بطاقة": b_volleyball_metric,
        "قيمة_عدة_تخييم_صحراوي_ليلي": b_desert_night_camping_kit_value,
        "جهز_غرض_تخييم_صحراوي": add_amount(
            "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي", validate_desert_night_camping_kit,
            "جاهز", "عدد", "جهز_غرض_تخييم_صحراوي"),
        "ناقص_عدة_تخييم_صحراوي_ليلي_لوحة": b_camping_metric,
        "قيمة_استوديو_تسجيل_تعليق_صوتي": b_voiceover_recording_studio_value,
        "بدل_تأكيد_استوديو_تعليق_صوتي": b_studio_act,
        "إجمالي_تعليق_صوتي_بطاقة": b_studio_metric,
        "قيمة_لوحة_مضخات_شمسية": b_solar_pump_value,
        "بدل_تم_فحص_مضخة": toggle_done(
            "لوحة_فحص_مضخات_ري_شمسية_حقلية", validate_solar_irrigation_pump_check, True),
        "متأخرات_فحص_مضخةات_لوحة": b_solar_pump_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_إضاءة_مسرح_عرائس_ظل", shadow_puppet_lighting_budget_total, 1),
        ("حصة_بند_إضاءة_مسرح_عرائس_ظل", shadow_puppet_lighting_budget_share, 2),
        ("وصف_بند_إضاءة_مسرح_عرائس_ظل", shadow_puppet_lighting_budget_label, 2),
        ("فرق_أبيات_نبطية", nabati_poetry_verses_diff, 2),
        ("نسبة_انحراف_نبطي", nabati_poetry_verses_percent, 2),
        ("اتجاه_انحراف_نبطي", nabati_poetry_verses_direction, 2),
        ("تغير_نضج_ثمار_مانجو_مزرعة", mango_farm_ripeness_gain, 2),
        ("مستوى_نضج_ثمار_مانجو", mango_farm_ripeness_level, 1),
        ("متوسط_نضج_ثمار_مانجو_مزرعة", mango_farm_ripeness_average, 1),
        ("مجموع_ربابة_وسمسمية_يوم", rababa_simsimiyya_practice_day_total, 2),
        ("حصة_ربابة", rababa_practice_share, 2),
        ("حالة_ربابة_وسمسمية_يوم", rababa_simsimiyya_practice_day_state, 2),
        ("عرض_فهرس_خرائط_أطلس_قيمة", atlas_maps_index_drawer_width_dp, 1),
        ("استدارة_بطاقة_دعوة_معرض_أزياء_قيمة", heritage_fashion_invitation_radius_dp, 1),
        ("حشوة_صف_جدول_تدريب_رماية_قوس_قيمة", archery_training_schedule_row_padding_dp, 1),
        ("حجم_أيقونة_شريط_رسم_خرائط_ذهنية_قيمة", mind_map_toolbar_icon_size_dp, 1),
        ("نظف_رمز_مشغل_صيانة_أبراج_حمام_زاجل", normalize_carrier_pigeon_tower_service, 1),
        ("هل_رمز_مشغل_صيانة_أبراج_حمام_زاجل_شكلي", is_valid_carrier_pigeon_tower_service, 1),
        ("رقم_رمز_مشغل_صيانة_أبراج_حمام_زاجل", carrier_pigeon_tower_service_number, 1),
        ("وصف_طول_لوح_تزلج_مائي_يدوي", wakeboard_length_label, 1),
        ("باقي_عن_مرجع_لوح_تزلج_مائي", wakeboard_length_left, 1),
        ("حصص_تعليم_مزمار_بلدي_باقية", baladi_mizmar_lessons_left, 2),
        ("سعر_حصة_مزمار_بلدي", baladi_mizmar_lessons_price, 2),
        ("أغراض_تصوير_فلكي_ناقصة", astrophotography_kit_missing, 1),
        ("نسبة_تجهيز_عدة_تصوير_فلكي_ليلي", astrophotography_kit_percent_calc, 1),
        ("إجمالي_استئجار_قاعة_بروفات_فرقة_نحاسية", brass_band_rehearsal_total, 3),
        ("نصيب_قاعة_بروفات", brass_band_rehearsal_share, 3),
        ("أدراج_خيوط_حريرية_باقية", silk_embroidery_threads_left, 1),
        ("نسبة_ترتيب_أدراج_خيوط_حريرية", silk_embroidery_threads_percent, 1),
        ("ورش_حفر_أرابيسك_باقية", arabesque_wood_carving_left, 2),
        ("سعر_ورشة_حفر_أرابيسك", arabesque_wood_carving_price, 2),
        ("عبوات_معجون_ترميم_ناقصة", painting_restoration_paste_tubes_missing, 1),
        ("نسبة_توفر_عبوات_معجون_ترميم", painting_restoration_paste_tubes_percent, 1),
        ("ورش_صناعة_عطور_طبيعية_باقية", natural_perfume_left, 2),
        ("سعر_ورشة_عطور_طبيعية", natural_perfume_price, 2),
        ("أسماء_كوكبات_باقية", constellation_names_memorization_left, 1),
        ("نسبة_حفظ_أسماء_كوكبات", constellation_names_memorization_percent, 1),
        ("إجمالي_تلفريك_جبلي_نهري", mountain_cable_car_trip_total, 2),
        ("باقي_حساب_تلفريك_جبلي", mountain_cable_car_trip_balance, 3),
        ("عملات_معدنية_تذكارية_باقية", commemorative_coins_left, 1),
        ("نسبة_ترتيب_عملات_معدنية_تذكارية", commemorative_coins_percent, 1),
        ("إجمالي_ملعب_كرة_طائرة_جلسات", beach_volleyball_court_total, 4),
        ("نصيب_لاعب_كرة_طائرة", beach_volleyball_court_share, 4),
        ("أغراض_تخييم_صحراوي_ناقصة", desert_night_camping_kit_missing, 1),
        ("نسبة_تجهيز_تخييم_صحراوي", desert_night_camping_kit_percent, 1),
        ("إجمالي_حجز_تعليق_صوتي", voiceover_recording_studio_total, 3),
        ("نصيب_استوديو_تسجيل_تعليق_صوتي", voiceover_recording_studio_share, 3),
        ("فحوص_مضخات_متأخرة", solar_irrigation_pump_check_overdue, 1),
        ("أقرب_فحص_مضخة", solar_irrigation_pump_check_next, 1),
        ("مكونات_أندرويد_سي_تي",
         lambda: list(ANDROID_CT_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
