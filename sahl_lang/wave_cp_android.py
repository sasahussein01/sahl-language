"""موجة CP — أندرويد وتصميم: ميزانية بلاطات فسيفساء حجرية ملونة بحصة
وتراكمي وهدف أمثال حكمة سومرية مترجمة بفرق ونسبة انحراف ومؤشر
هدوء حديقة شاي يابانية بمستوى وتغير عن أول جلسة وساعات خط
وتوازن وقفز (Canvas)، منتقيات عرض درج ملاحظات بحثية جانبي واستدارة
بطاقة دعوة_زفاف مطبخ وحشوة صف جدول حصص سباحة أطفال وحجم أيقونة شريط تحرير صور هادئ، حقلا
رمز مشغل صيانة مصاعد خشبية شكلي وطول منضدة نجارة ورشة يدوي، وبطاقات ولوحات
زجاجية (رقص صوفي/عدة تسلق صخور جبلية/استوديو تصوير منتجات/أدراج أدوات مائية
أطفال/نسيج نوبي/علب ألوان زيتية فنية/خزف راكو/حفظ أسماء أنهار/منطاد هواء ساخن/
طوابع بريدية نادرة/بينغ بونغ/عدة غوص حر بحرية/اسكواش زجاجي/أجهزة ترطيب
منزلية).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveCP.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حصص
رقص صوفي ولا ورش نسيج نوبي ولا تأجير استوديو تصوير منتجات أو منطاد هواء ساخن ولا حجز
بينغ بونغ أو اسكواش زجاجي ولا ورش خزف ولا فحص أجهزة ترطيب
حقيقي، ومؤشر الهدوء وساعات التوازن والقفز أرقام معطاة
مش قياس هدوء فعلي ولا تتبع تدريب. المنتقيات قيم dp
معلنة تطبقها على مكوناتك، ورمز مشغل ترميم الأيقونات تنسيق شكلي
ABC123 مش عضوية ولا تحقق من جهة، ووصف طول منضدة نجارة الورشة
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

__all__ = ["WAVE_CP_ARITY", "WAVE_CP_CONTAINER", "check_wave_cp",
           "make_wave_cp_builtins", "stone_mosaic_tile_budget_total",
           "stone_mosaic_tile_budget_share", "stone_mosaic_tile_budget_label", "sumerian_wisdom_proverbs_diff",
           "sumerian_wisdom_proverbs_percent", "sumerian_wisdom_proverbs_direction", "japanese_tea_garden_calm_gain",
           "japanese_tea_garden_calm_level", "japanese_tea_garden_calm_average",
           "circus_acrobat_training_day_total", "acrobat_balance_share", "circus_acrobat_training_day_state",
           "research_notes_drawer_width_dp", "rustic_wedding_invitation_radius_dp",
           "kids_swimming_schedule_row_padding_dp", "photo_editor_toolbar_icon_size_dp", "normalize_wooden_elevator_service",
           "is_valid_wooden_elevator_service", "wooden_elevator_service_number", "workshop_carpentry_bench_length_label",
           "workshop_carpentry_bench_length_left", "sufi_dance_lessons_left", "sufi_dance_lessons_price",
           "rock_climbing_kit_missing", "rock_climbing_kit_percent_calc", "product_photo_total",
           "product_photo_share", "watercolor_tools_left", "watercolor_tools_percent",
           "nubian_weaving_left", "nubian_weaving_price",
           "oil_paint_tubes_missing", "oil_paint_tubes_percent", "raku_pottery_left",
           "raku_pottery_price", "world_river_names_memorization_left", "world_river_names_memorization_percent",
           "hot_air_balloon_trip_total", "hot_air_balloon_trip_balance", "rare_stamps_left",
           "rare_stamps_percent", "table_tennis_hall_total", "table_tennis_hall_share",
           "freediving_kit_missing", "freediving_kit_percent", "glass_squash_court_total", "glass_squash_court_share", "air_humidifier_check_overdue", "air_humidifier_check_next",
           "validate_stone_mosaic_tile_budget", "validate_sumerian_wisdom_proverbs",
           "validate_tea_garden_calm", "validate_circus_acrobat_training",
           "validate_rock_climbing_kit", "validate_watercolor_tool_drawers",
           "validate_oil_paint_tubes", "validate_world_river_names_memorization",
           "validate_rare_postage_stamps", "validate_freediving_kit",
           "validate_air_humidifier_check", "ANDROID_CP_COMPONENTS",
           "RESEARCH_NOTES_DRAWER_WIDTHS", "RUSTIC_WEDDING_INVITATION_RADII",
           "KIDS_SWIMMING_SCHEDULE_ROW_PADDINGS", "PHOTO_EDITOR_TOOLBAR_ICON_SIZES"]

RESEARCH_NOTES_DRAWER_WIDTHS = [("مدمجة", 280), ("متوازنة", 320),
                      ("مريحة", 360), ("واسعة", 400)]
RUSTIC_WEDDING_INVITATION_RADII = [("هادئة", 12), ("متوازنة", 18),
                   ("مستديرة", 24), ("دائرية", 30)]
KIDS_SWIMMING_SCHEDULE_ROW_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                 ("مريحة", 20), ("واسعة", 24)]
PHOTO_EDITOR_TOOLBAR_ICON_SIZES = [("صغير", 20), ("متوازن", 24),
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
def stone_mosaic_tile_budget_total(items):
    words = _named_rows(items, [("مبلغ", "amount", 0)])
    return _round1(sum(max(0, _num(r["مبلغ"])) for r in words))


def stone_mosaic_tile_budget_share(count, total):
    """حصة بند أدوات الفسيفساء_الحجرية بالصدف من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def stone_mosaic_tile_budget_label(count, total):
    share = stone_mosaic_tile_budget_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def sumerian_wisdom_proverbs_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def sumerian_wisdom_proverbs_percent(goal, done):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal))
                   / abs(_num(goal)) * 100)


def sumerian_wisdom_proverbs_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def japanese_tea_garden_calm_gain(first, current):
    """تحسن مؤشر الهدوء عن أول فجر بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def japanese_tea_garden_calm_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def japanese_tea_garden_calm_average(items):
    words = _named_rows(items, [("مؤشر", "index", 0)])
    if not words:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in words) / len(words))


def circus_acrobat_training_day_total(playing, notation):
    return _round1(max(0.0, _num(playing))
                   + max(0.0, _num(notation)))


def acrobat_balance_share(playing, notation):
    total = circus_acrobat_training_day_total(playing, notation)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(playing)) / total * 100)


def circus_acrobat_training_day_state(playing, notation):
    total = circus_acrobat_training_day_total(playing, notation)
    if total >= 9:
        return "طويل"
    if total >= 7.5:
        return "متوازن"
    if total >= 6:
        return "قصير"
    return "قصير جداً"


def research_notes_drawer_width_dp(name):
    return _table(RESEARCH_NOTES_DRAWER_WIDTHS, name)


def rustic_wedding_invitation_radius_dp(name):
    return _table(RUSTIC_WEDDING_INVITATION_RADII, name)


def kids_swimming_schedule_row_padding_dp(name):
    return _table(KIDS_SWIMMING_SCHEDULE_ROW_PADDINGS, name)


def photo_editor_toolbar_icon_size_dp(name):
    return _table(PHOTO_EDITOR_TOOLBAR_ICON_SIZES, name)


def normalize_wooden_elevator_service(value):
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


def is_valid_wooden_elevator_service(value):
    return normalize_wooden_elevator_service(value) != ""


def wooden_elevator_service_number(value):
    code = normalize_wooden_elevator_service(value)
    return int(code[3:]) if code else -1


def workshop_carpentry_bench_length_label(centimeters):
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


def workshop_carpentry_bench_length_left(centimeters):
    """الباقي عن مرجع معلن 140 سم للمقارنة؛ سالب يعني عداه."""
    return _round1(140 - _num(centimeters))


def _session_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def _session_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def sufi_dance_lessons_left(total, attended):
    return _session_left(total, attended)


def sufi_dance_lessons_price(total_price, total):
    return _session_price(total_price, total)


def product_photo_total(amount, price_per_hour, kits):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(kits))))


def product_photo_share(amount, price_per_hour, kits):
    if _num(kits) <= 0:
        return 0
    return _round2(product_photo_total(amount, price_per_hour, kits)
                   / _num(kits))


def nubian_weaving_left(total, attended):
    return _session_left(total, attended)


def nubian_weaving_price(total_price, total):
    return _session_price(total_price, total)


def raku_pottery_left(total, used):
    return _session_left(total, used)


def raku_pottery_price(total_price, total):
    return _session_price(total_price, total)


def hot_air_balloon_trip_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def hot_air_balloon_trip_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, hot_air_balloon_trip_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def table_tennis_hall_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def table_tennis_hall_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(table_tennis_hall_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def glass_squash_court_total(amount, price_per_hour, courts):
    return _round2(max(0.0, _num(amount))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def glass_squash_court_share(amount, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(glass_squash_court_total(amount, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    words = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in words)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in words)
    return total - done, _percent(done, total)


def rock_climbing_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def rock_climbing_kit_percent_calc(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def watercolor_tools_left(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[0]


def watercolor_tools_percent(items):
    return _left_percent(items, "أدراج", "مرتبة", "drawers", "sorted")[1]


def oil_paint_tubes_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def oil_paint_tubes_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def world_river_names_memorization_left(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[0]


def world_river_names_memorization_percent(items):
    return _left_percent(items, "أسماء", "حفظت",
                         "words", "mastered")[1]


def rare_stamps_left(items):
    return _left_percent(items, "طوابع", "مرتبة", "stamps", "sorted")[0]


def rare_stamps_percent(items):
    return _left_percent(items, "طوابع", "مرتبة", "stamps", "sorted")[1]


def freediving_kit_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def freediving_kit_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def air_humidifier_check_overdue(items):
    words = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in words
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def air_humidifier_check_next(items):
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


def validate_stone_mosaic_tile_budget(value, line=None):
    words = _named(value, 2, 12, "رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة", line,
                  [("مبلغ", "amount", 0)])
    total = stone_mosaic_tile_budget_total(words)
    if total <= 0:
        raise SahlError(
            "ميزانية أدوات الفسيفساء_الحجرية بالصدف لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in words:
        count = _num(r["مبلغ"])
        if count < 0:
            raise SahlError(
                "مبلغ النشاط ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "مبلغ": _norm(count),
                    "إجمالي": total,
                    "نسبة": stone_mosaic_tile_budget_share(count, total),
                    "تراكمي": stone_mosaic_tile_budget_share(cumulative, total),
                    "وصف": stone_mosaic_tile_budget_label(count, total)})
    return out


def validate_sumerian_wisdom_proverbs(value, line=None):
    words = _named(value, 1, 10, "رسم_هدف_أمثال_حكمة_سومرية_مترجمة", line,
                  [("هدف", "goal", 0), ("أنجز", "done", 0)])
    out = []
    for r in words:
        goal, done = _num(r["هدف"]), _num(r["أنجز"])
        if goal < 0 or done < 0:
            raise SahlError(
                "قيم هدف صفحات الحكمة_السومرية وإنجازها ماينفعش تكون سالبة", line)
        if goal == 0 and done == 0:
            raise SahlError(
                "عنصر صفحات الحكمة_السومرية لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                    "أنجز": _norm(done),
                    "فرق": sumerian_wisdom_proverbs_diff(goal, done),
                    "نسبة_انحراف": sumerian_wisdom_proverbs_percent(
                        goal, done),
                    "اتجاه": sumerian_wisdom_proverbs_direction(
                        goal, done)})
    return out


def validate_tea_garden_calm(value, line=None):
    words = _named(value, 2, 12, "رسم_مؤشر_هدوء_حديقة_شاي_يابانية", line,
                  [("مؤشر", "index", 0)])
    first = _num(words[0]["مؤشر"])
    out = []
    for r in words:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر الهدوء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": japanese_tea_garden_calm_gain(first, index),
                    "مستوى": japanese_tea_garden_calm_level(index)})
    return out


def validate_circus_acrobat_training(value, line=None):
    words = _named(value, 1, 10, "رسم_ساعات_تدريب_بهلوان_سيرك_هادئ", line,
                  [("توازن", "balance", 0),
                   ("قفز", "jump", 0)])
    out = []
    for r in words:
        playing, notation = _num(r["توازن"]), _num(r["قفز"])
        if playing < 0 or notation < 0:
            raise SahlError(
                "ساعات التوازن والقفز ماينفعش تكون سالبة",
                line)
        out.append({"اسم": r["اسم"], "توازن": _norm(playing),
                    "قفز": _norm(notation),
                    "مجموع": circus_acrobat_training_day_total(playing, notation),
                    "حصة_بهلوان_سيرك": acrobat_balance_share(
                        playing, notation),
                    "حالة": circus_acrobat_training_day_state(playing, notation)})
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


def validate_rock_climbing_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_تسلق_صخور_جبلية", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض الرحلة البحرية لازم موجب والجاهز بين صفر والعدد")


def validate_watercolor_tool_drawers(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_أدراج_أدوات_رسم_مائي", "أدراج", "مرتبة",
        "drawers", "sorted", 6,
        "أدراج أدوات مائية المطبخ لازم موجبة والمرتبة بين صفر وعددها")


def validate_oil_paint_tubes(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_علب_ألوان_زيتية_فنية", "عدد", "متوفر",
        "count", "available", 10,
        "عدد الألوان المائية لازم موجب والمتوفر بين صفر والعدد")


def validate_world_river_names_memorization(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية", "أسماء", "حفظت",
        "words", "mastered", 24,
        "أسماء الأسماء_أنهار لازم موجبة والمحفوظة بين صفر وعددها")


def validate_rare_postage_stamps(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_طوابع_بريدية_نادرة", "طوابع", "مرتبة",
        "stamps", "sorted", 20,
        "طوابع بريدية نادرة لازم موجبة والمرتبة بين صفر وعددها")


def validate_freediving_kit(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_غوص_حر_بحرية", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض الرسم الميداني لازم موجب والجاهز بين صفر والعدد")


def validate_air_humidifier_check(value, line=None):
    words = _named(value, 1, 24, "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in words:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام فحص أجهزة الترطيب لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ميزانية_بلاطات_فسيفساء_حجرية", "stone_mosaic_tile_budget_value", "stoneMosaicTileBudgetValue", 1, 1),
    ("حدث_ميزانية_بلاطات_فسيفساء_حجرية", "update_stone_mosaic_tile_budget", "updateManuscriptRestorationBudget", 2, 2),
    ("أكبر_بند_بلاطات_فسيفساء_حجرية", "stone_mosaic_tile_budget_biggest", "stoneMosaicTileBudgetBiggest", 1, 1),
    ("قيمة_هدف_حكمة_سومرية", "sumerian_wisdom_goal_value", "sumerianWisdomGoalValue", 1, 1),
    ("حدث_هدف_حكمة_سومرية", "update_sumerian_wisdom_goal", "updatePersianPoetryGoal", 2, 2),
    ("أكبر_فرق_حكمة", "sumerian_wisdom_proverbs_best", "sumerian_wisdomLinesBest", 1, 1),
    ("قيمة_هدوء_حديقة_شاي_يابانية", "japanese_tea_garden_calm_value", "japaneseTeaGardenCalmValue", 1, 1),
    ("حدث_هدوء_حديقة_شاي_يابانية", "update_japanese_tea_garden_calm", "updateDawnMeditationClarity", 2, 2),
    ("أعلى_هدوء_حديقة_شاي_يابانية", "japanese_tea_garden_calm_top", "japaneseTeaGardenCalmTop", 1, 1),
    ("قيمة_بهلوان_سيرك_يوم", "circus_acrobat_training_value", "circusAcrobatTrainingValue", 1, 1),
    ("حدث_بهلوان_سيرك", "update_circus_acrobat_training", "updateCalligraphyOrnament", 2, 2),
    ("أعلى_بهلوان_سيرك_يوم", "circus_acrobat_training_peak_day", "circusAcrobatTrainingPeakDay", 1, 1),
    ("قيمة_عرض_قائمة_ملاحظات_بحثية", "research_notes_drawer_width_value", "researchNotesDrawerWidthValue", 1, 1),
    ("عين_عرض_قائمة_ملاحظات_بحثية", "set_research_notes_drawer_width", "setAudioLessonListWidth", 2, 2),
    ("عرض_قائمة_ملاحظات_بحثية_منتقي", "research_notes_drawer_width_of", "researchNotesDrawerWidthOf", 1, 1),
    ("قيمة_استدارة_بطاقة_دعوة_زفاف", "rustic_wedding_invitation_radius_value", "rusticWeddingInvitationRadiusValue", 1, 1),
    ("عين_استدارة_بطاقة_دعوة_زفاف", "set_rustic_wedding_invitation_radius", "setRecipeCardRadius", 2, 2),
    ("استدارة_بطاقة_دعوة_زفاف_منتقي", "rustic_wedding_invitation_radius_of", "rusticWeddingInvitationRadiusOf", 1, 1),
    ("قيمة_حشوة_صف_جدول_حصص_سباحة_أطفال", "kids_swimming_schedule_row_padding_value", "kidsSwimmingScheduleRowPaddingValue", 1, 1),
    ("عين_حشوة_صف_جدول_حصص_سباحة_أطفال", "set_kids_swimming_schedule_row_padding", "setExpenseLogRowPadding", 2, 2),
    ("حشوة_صف_جدول_حصص_سباحة_أطفال_منتقي", "kids_swimming_schedule_row_padding_of", "kidsSwimmingScheduleRowPaddingOf", 1, 1),
    ("قيمة_حجم_أيقونة_شريط_تحرير_صور_هادئ", "photo_editor_toolbar_icon_size_value", "photoEditorToolbarIconSizeValue", 1, 1),
    ("عين_حجم_أيقونة_شريط_تحرير_صور_هادئ", "set_photo_editor_toolbar_icon_size", "setDrawingToolbarIconSize", 2, 2),
    ("حجم_أيقونة_شريط_تحرير_صور_هادئ_منتقي", "photo_editor_toolbar_icon_size_of", "photoEditorToolbarIconSizeOf", 1, 1),
    ("قيمة_رمز_مشغل_صيانة_مصاعد_خشبية", "wooden_elevator_service_code_value", "woodenElevatorServiceCodeValue", 1, 1),
    ("عين_رمز_مشغل_صيانة_مصاعد_خشبية", "set_wooden_elevator_service_code", "setIconRestorationStudioCode", 2, 2),
    ("هل_رمز_مشغل_صيانة_مصاعد_خشبية_صحيح", "wooden_elevator_service_code_valid", "woodenElevatorServiceCodeValid", 1, 1),
    ("قيمة_طول_منضدة_نجارة_ورشة", "workshop_carpentry_bench_length_value", "workshopCarpentryBenchLengthValue", 1, 1),
    ("عين_طول_منضدة_نجارة_ورشة", "set_workshop_carpentry_bench_length", "setKidsLibraryShelfLength", 2, 2),
    ("وصف_طول_منضدة_نجارة_ورشة_حقل", "workshop_carpentry_bench_length_label_of", "workshopCarpentryBenchLengthLabelOf", 1, 1),
    ("قيمة_حصص_رقص_صوفي_هادية", "sufi_dance_lessons_sessions_value", "sufiDanceLessonsValue", 1, 1),
    ("احضر_حصة_رقص_صوفي", "attend_sufi_dance_lesson", "attendQanunLessons", 1, 1),
    ("باقي_رقص_صوفي_هادئ_بطاقة", "sufi_dance_lessons_sessions_left_of", "sufiDanceLessonsLeftOf", 1, 1),
    ("قيمة_عدة_تسلق_صخور_جبلية", "rock_climbing_kit_value", "rockClimbingKitValue", 1, 1),
    ("جهز_غرض_تسلق_صخور", "prepare_rock_climbing_item", "prepareMountainCampingItem", 2, 3),
    ("ناقص_عدة_تسلق_صخور_جبلية_لوحة", "rock_climbing_kit_missing_of", "rockClimbingKitMissingOf", 1, 1),
    ("قيمة_استوديو_تصوير_منتجات", "product_photo_studio_value", "productPhotoStudioValue", 1, 1),
    ("بدل_جاهزية_استوديو_تصوير", "toggle_product_photo_studio_ready", "toggleTheatreElocutionHallReady", 1, 1),
    ("إجمالي_استوديو_تصوير_بطاقة", "product_photo_studio_total_of", "productPhotoStudioTotalOf", 1, 1),
    ("قيمة_أدراج_أدوات_مائية", "watercolor_tool_drawers_value", "watercolorToolDrawersValue", 1, 1),
    ("رتب_درج_أدوات_مائية", "sort_watercolor_tool_drawers", "sortPictureBooksShelves", 2, 3),
    ("باقي_أدراج_أدوات_مائية_لوحة", "watercolor_drawers_left_of", "watercolorToolDrawersLeftOf", 1, 1),
    ("قيمة_ورش_نسيج_نوبي", "nubian_weaving_workshops_value", "nubianWeavingValue", 1, 1),
    ("احضر_ورشة_نسيج_نوبي", "attend_nubian_weaving_lesson", "attendPalestinianEmbroideryLesson", 1, 1),
    ("باقي_ورش_نسيج_نوبي_بطاقة", "nubian_weaving_left_of", "nubianWeavingLeftOf", 1, 1),
    ("قيمة_علب_ألوان_زيتية", "oil_paint_tubes_value", "oilPaintTubesValue", 1, 1),
    ("وفر_علبة_ألوان_زيتية", "stock_oil_paint_tubes", "stockWoolYarnBalls", 2, 3),
    ("ناقص_علب_ألوان_زيتية_لوحة", "oil_paint_tubes_missing_of", "oilPaintTubesMissingOf", 1, 1),
    ("قيمة_ورش_خزف_راكو_ياباني", "raku_pottery_lesson_value", "rakuPotteryValue", 1, 1),
    ("احضر_ورشة_خزف_راكو", "attend_raku_pottery_workshop", "attendScentedCandleWorkshop", 1, 1),
    ("باقي_ورش_خزف_راكو_ياباني_بطاقة", "raku_pottery_left_of", "rakuPotteryLeftOf", 1, 1),
    ("قيمة_حفظ_أسماء_أنهار", "world_river_names_memorization_value", "worldRiverNamesMemorizationValue", 1, 1),
    ("تقدم_اسم_نهر", "advance_world_river_names_memorization_word", "advanceStarNamesMemorizationWord", 2, 3),
    ("باقي_أسماء_أنهار_لوحة", "world_river_names_memorization_left_of", "worldRiverNamesMemorizationLeftOf", 1, 1),
    ("قيمة_منطاد_هواء", "hot_air_balloon_trip_value", "hotAirBalloonTripValue", 1, 1),
    ("بدل_تأكيد_منطاد_هواء", "toggle_hot_air_balloon_trip_confirm", "toggleRiverRowingTripConfirm", 1, 1),
    ("باقي_منطاد_هواء_بطاقة", "hot_air_balloon_trip_balance_of", "hotAirBalloonTripBalanceOf", 1, 1),
    ("قيمة_طوابع_بريدية_نادرة", "rare_postage_stamps_value", "rarePostageStampsValue", 1, 1),
    ("رتب_طابع_بريدي_نادر", "sort_rare_postage_stamps", "sortVintageSewingButtons", 2, 3),
    ("باقي_طوابع_بريدية_نادرة_لوحة", "rare_postage_stamps_left_of", "rarePostageStampsLeftOf", 1, 1),
    ("قيمة_صالة_بينغ_بونغ", "table_tennis_hall_value", "tableTennisHallValue", 1, 1),
    ("بدل_جاهزية_صالة_بينغ_بونغ", "toggle_table_tennis_hall_ready", "toggleMorningYogaHallReady", 1, 1),
    ("إجمالي_صالة_بينغ_بونغ_بطاقة", "table_tennis_hall_total_of", "tableTennisHallTotalOf", 1, 1),
    ("قيمة_عدة_غوص_حر_بحرية", "freediving_kit_value", "freedivingKitValue", 1, 1),
    ("جهز_غرض_غوص_حر", "prepare_freediving_item", "prepareStillLifeDrawingItem", 2, 3),
    ("ناقص_عدة_غوص_حر_بحرية_لوحة", "freediving_kit_missing_of", "freedivingKitMissingOf", 1, 1),
    ("قيمة_ملعب_اسكواش_زجاجي", "glass_squash_court_value", "glassSquashCourtValue", 1, 1),
    ("بدل_تأكيد_اسكواش_زجاجي", "toggle_glass_squash_court_confirm", "toggleBeachHandballCourtConfirm", 1, 1),
    ("إجمالي_اسكواش_زجاجي_بطاقة", "glass_squash_court_total_of", "glassSquashCourtTotalOf", 1, 1),
    ("قيمة_لوحة_مرطبات_سقف", "air_humidifier_check_value", "airHumidifierCheckValue", 1, 1),
    ("بدل_تم_فحص_مرطب", "toggle_air_humidifier_check_done", "toggleCeilingFanCheckDone", 2, 2),
    ("متأخرات_فحص_مرطبات_لوحة", "air_humidifier_check_overdue_of", "airHumidifierCheckOverdueOf", 1, 1),
    ("إجمالي_ميزانية_بلاطات_فسيفساء_حجرية", "stone_mosaic_tile_budget_total", "stoneMosaicTileBudgetTotal", 1, 1),
    ("حصة_بند_بلاطات_فسيفساء_حجرية", "stone_mosaic_tile_budget_share", "stoneMosaicTileBudgetShare", 2, 2),
    ("وصف_بند_بلاطات_فسيفساء_حجرية", "stone_mosaic_tile_budget_label", "stoneMosaicTileBudgetLabel", 2, 2),
    ("فرق_أمثال_حكمة", "sumerian_wisdom_proverbs_diff", "sumerian_wisdomLinesDiff", 2, 2),
    ("نسبة_انحراف_حكمة", "sumerian_wisdom_proverbs_percent", "sumerian_wisdomLinesPercent", 2, 2),
    ("اتجاه_انحراف_حكمة", "sumerian_wisdom_proverbs_direction", "sumerian_wisdomLinesDirection", 2, 2),
    ("تغير_هدوء_حديقة_شاي_يابانية", "japanese_tea_garden_calm_gain", "japaneseTeaGardenCalmGain", 2, 2),
    ("مستوى_هدوء_حديقة_شاي", "japanese_tea_garden_calm_level", "japaneseTeaGardenCalmLevel", 1, 1),
    ("متوسط_هدوء_حديقة_شاي_يابانية", "japanese_tea_garden_calm_average", "japaneseTeaGardenCalmAverage", 1, 1),
    ("مجموع_بهلوان_سيرك_يوم", "circus_acrobat_training_day_total", "circusAcrobatTrainingDayTotal", 2, 2),
    ("حصة_بهلوان_سيرك", "acrobat_balance_share", "acrobatBalanceShare", 2, 2),
    ("حالة_بهلوان_سيرك_يوم", "circus_acrobat_training_day_state", "circusAcrobatTrainingDayState", 2, 2),
    ("عرض_قائمة_ملاحظات_بحثية_قيمة", "research_notes_drawer_width_dp", "researchNotesDrawerWidthDp", 1, 1),
    ("استدارة_بطاقة_دعوة_زفاف_قيمة", "rustic_wedding_invitation_radius_dp", "rusticWeddingInvitationRadiusDp", 1, 1),
    ("حشوة_صف_جدول_حصص_سباحة_أطفال_قيمة", "kids_swimming_schedule_row_padding_dp", "kidsSwimmingScheduleRowPaddingDp", 1, 1),
    ("حجم_أيقونة_شريط_تحرير_صور_هادئ_قيمة", "photo_editor_toolbar_icon_size_dp", "photoEditorToolbarIconSizeDp", 1, 1),
    ("نظف_رمز_مشغل_صيانة_مصاعد_خشبية", "normalize_wooden_elevator_service_code", "normalizeIconRestorationStudioCode", 1, 1),
    ("هل_رمز_مشغل_صيانة_مصاعد_خشبية_شكلي", "is_valid_wooden_elevator_service_code", "isValidIconRestorationStudioCode", 1, 1),
    ("رقم_رمز_مشغل_صيانة_مصاعد_خشبية", "wooden_elevator_service_code_number", "woodenElevatorServiceCodeNumber", 1, 1),
    ("وصف_طول_منضدة_نجارة_ورشة_يدوي", "workshop_carpentry_bench_length_label", "workshopCarpentryBenchLengthLabel", 1, 1),
    ("باقي_عن_مرجع_منضدة_نجارة_ورشة", "workshop_carpentry_bench_length_left", "workshopCarpentryBenchLengthLeft", 1, 1),
    ("حصص_رقص_صوفي_هادية_باقية", "sufi_dance_lessons_sessions_remaining", "sufiDanceLessonsSessionsLeft", 2, 2),
    ("سعر_حصة_رقص_هادئ", "sufi_dance_lessons_class_price", "sufiDanceLessonsSessionPrice", 2, 2),
    ("أغراض_تسلق_جبلي_ناقصة", "rock_climbing_items_missing", "mountainCampingItemsMissing", 1, 1),
    ("نسبة_تجهيز_عدة_تسلق_صخور_جبلية", "rock_climbing_kit_percent", "rockClimbingKitPercent", 1, 1),
    ("إجمالي_استئجار_استوديو_تصوير_منتجات", "product_photo_studio_total", "productPhotoStudioTotal", 3, 3),
    ("نصيب_استوديو_تصوير", "product_photo_studio_share", "productPhotoStudioShare", 3, 3),
    ("أدراج_أدوات_مائية_باقية", "watercolor_drawers_left", "watercolorToolDrawersLeft", 1, 1),
    ("نسبة_ترتيب_أدراج_أدوات_مائية", "watercolor_drawers_percent", "watercolorToolDrawersPercent", 1, 1),
    ("ورش_نسيج_نوبي_باقية", "nubian_weaving_left", "nubianWeavingLeft", 2, 2),
    ("سعر_ورشة_نسيج_نوبي", "nubian_weaving_price", "nubianWeavingPrice", 2, 2),
    ("علب_ألوان_زيتية_ناقصة", "oil_paint_tubes_missing", "oilPaintTubesMissing", 1, 1),
    ("نسبة_توفر_علب_ألوان_زيتية", "oil_paint_tubes_stock_percent", "oilPaintTubesStockPercent", 1, 1),
    ("ورش_خزف_راكو_ياباني_باقية", "raku_pottery_workshops_left", "rakuPotteryWorkshopsLeft", 2, 2),
    ("سعر_ورشة_خزف_راكو", "raku_pottery_workshop_price", "rakuPotteryWorkshopPrice", 2, 2),
    ("أسماء_أنهار_باقية", "world_river_names_memorization_words_left", "worldRiverNamesMemorizationWordsLeft", 1, 1),
    ("نسبة_حفظ_أسماء_أنهار", "world_river_names_memorization_percent", "worldRiverNamesMemorizationPercent", 1, 1),
    ("إجمالي_منطاد_هواء_نهري", "hot_air_balloon_trip_total", "hotAirBalloonTripTotal", 2, 2),
    ("باقي_حساب_منطاد_هواء", "hot_air_balloon_trip_balance", "hotAirBalloonTripBalance", 3, 3),
    ("طوابع_بريدية_نادرة_باقية", "rare_postage_stamps_left", "rarePostageStampsLeft", 1, 1),
    ("نسبة_ترتيب_طوابع_بريدية_نادرة", "rare_postage_stamps_percent", "rarePostageStampsPercent", 1, 1),
    ("إجمالي_صالة_بينغ_بونغ_جلسات", "table_tennis_hall_total", "tableTennisHallTotal", 4, 4),
    ("نصيب_لاعب_بينغ_بونغ", "table_tennis_hall_player_share", "morningYogaParticipantShare", 4, 4),
    ("أغراض_غوص_حر_ناقصة", "freediving_items_missing", "stillLifeDrawingItemsMissing", 1, 1),
    ("نسبة_تجهيز_غوص_حر", "freediving_kit_percent", "freedivingKitPercent", 1, 1),
    ("إجمالي_حجز_اسكواش_زجاجي", "glass_squash_court_total", "glassSquashCourtTotal", 3, 3),
    ("نصيب_ملعب_اسكواش_زجاجي", "glass_squash_court_share", "glassSquashCourtShare", 3, 3),
    ("فحوص_مرطبات_متأخرة", "air_humidifier_checks_overdue", "airHumidifierChecksOverdue", 1, 1),
    ("أقرب_فحص_مرطب", "air_humidifier_check_next", "airHumidifierCheckNext", 1, 1),
    ("مكونات_أندرويد_سي_بي", "android_cp_components", "androidCfComponents", 0, 0),
]
WAVE_CP_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_CP_ARITY[_ar] = (_lo, _hi, f"SahlWaveCP.{_java}")
    WAVE_CP_ARITY[_en] = (_lo, _hi, f"SahlWaveCP.{_java}")

_CONTAINER_SPECS = [
    ("رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة", "stone_mosaic_tile_budget_cost_chart", "stoneMosaicTileBudgetCostChart"),
    ("رسم_هدف_أمثال_حكمة_سومرية_مترجمة", "sumerian_wisdom_goal_chart", "sumerianWisdomGoalChart"),
    ("رسم_مؤشر_هدوء_حديقة_شاي_يابانية", "japanese_tea_garden_calm_chart", "japaneseTeaGardenCalmChart"),
    ("رسم_ساعات_تدريب_بهلوان_سيرك_هادئ", "circus_acrobat_training_chart", "circusAcrobatTrainingChart"),
    ("منتقي_عرض_درج_ملاحظات_بحثية_جانبي", "research_notes_drawer_width_picker", "researchNotesDrawerWidthPicker"),
    ("منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي", "rustic_wedding_invitation_radius_picker", "rusticWeddingInvitationRadiusPicker"),
    ("منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال", "kids_swimming_schedule_row_padding_picker", "kidsSwimmingScheduleRowPaddingPicker"),
    ("منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ", "photo_editor_toolbar_icon_size_picker", "photoEditorToolbarIconSizePicker"),
    ("حقل_رمز_مشغل_صيانة_مصاعد_خشبية", "wooden_elevator_service_code_input", "woodenElevatorServiceCodeInput"),
    ("حقل_طول_منضدة_نجارة_ورشة_يدوي", "workshop_carpentry_bench_length_input", "workshopCarpentryBenchLengthInput"),
    ("بطاقة_حصص_رقص_صوفي_هادية", "sufi_dance_lessons_sessions_card", "sufiDanceLessonsCard"),
    ("لوحة_تجهيز_عدة_تسلق_صخور_جبلية", "rock_climbing_kit_board", "rockClimbingKitBoard"),
    ("بطاقة_استئجار_استوديو_تصوير_منتجات", "product_photo_studio_card", "productPhotoStudioCard"),
    ("لوحة_تنظيم_أدراج_أدوات_رسم_مائي", "watercolor_tool_drawers_board", "watercolorToolDrawersBoard"),
    ("بطاقة_ورش_نسيج_نوبي_تقليدي", "nubian_weaving_workshops_card", "nubianWeavingCard"),
    ("لوحة_جرد_علب_ألوان_زيتية_فنية", "oil_paint_tubes_board", "oilPaintTubesBoard"),
    ("بطاقة_ورش_خزف_راكو_ياباني", "raku_pottery_workshop_card", "rakuPotteryWorkshopCard"),
    ("لوحة_متابعة_حفظ_أسماء_أنهار_عالمية", "world_river_names_memorization_board", "worldRiverNamesMemorizationBoard"),
    ("بطاقة_رحلة_منطاد_هواء_ساخن", "hot_air_balloon_trip_card", "hotAirBalloonTripCard"),
    ("لوحة_ترتيب_طوابع_بريدية_نادرة", "rare_postage_stamps_board", "rarePostageStampsBoard"),
    ("بطاقة_حجز_صالة_بينغ_بونغ_هادية", "calm_table_tennis_hall_card", "tableTennisHallCard"),
    ("لوحة_تجهيز_عدة_غوص_حر_بحرية", "freediving_kit_board", "freedivingKitBoard"),
    ("بطاقة_حجز_ملعب_اسكواش_زجاجي", "glass_squash_court_hall_card", "glassSquashCourtCard"),
    ("لوحة_فحص_أجهزة_ترطيب_هواء_منزلية", "air_humidifier_check_board", "airHumidifierCheckBoard"),
]
WAVE_CP_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_CP_CONTAINER[_ar] = f"SahlWaveCP.{_java}"
    WAVE_CP_CONTAINER[_en] = f"SahlWaveCP.{_java}"
ANDROID_CP_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_cp(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات CP."""
    list_checks = {
        "رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة": validate_stone_mosaic_tile_budget,
        "stone_mosaic_tile_budget_cost_chart": validate_stone_mosaic_tile_budget,
        "رسم_هدف_أمثال_حكمة_سومرية_مترجمة": validate_sumerian_wisdom_proverbs,
        "sumerian_wisdom_goal_chart": validate_sumerian_wisdom_proverbs,
        "رسم_مؤشر_هدوء_حديقة_شاي_يابانية": validate_tea_garden_calm,
        "japanese_tea_garden_calm_chart": validate_tea_garden_calm,
        "رسم_ساعات_تدريب_بهلوان_سيرك_هادئ": validate_circus_acrobat_training,
        "circus_acrobat_training_chart": validate_circus_acrobat_training,
        "لوحة_تجهيز_عدة_تسلق_صخور_جبلية": validate_rock_climbing_kit,
        "rock_climbing_kit_board": validate_rock_climbing_kit,
        "لوحة_تنظيم_أدراج_أدوات_رسم_مائي": validate_watercolor_tool_drawers,
        "watercolor_tool_drawers_board": validate_watercolor_tool_drawers,
        "لوحة_جرد_علب_ألوان_زيتية_فنية": validate_oil_paint_tubes,
        "oil_paint_tubes_board": validate_oil_paint_tubes,
        "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية": validate_world_river_names_memorization,
        "world_river_names_memorization_board": validate_world_river_names_memorization,
        "لوحة_ترتيب_طوابع_بريدية_نادرة": validate_rare_postage_stamps,
        "rare_postage_stamps_board": validate_rare_postage_stamps,
        "لوحة_تجهيز_عدة_غوص_حر_بحرية": validate_freediving_kit,
        "freediving_kit_board": validate_freediving_kit,
        "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية": validate_air_humidifier_check,
        "air_humidifier_check_board": validate_air_humidifier_check,
    }
    option_checks = {
        "منتقي_عرض_درج_ملاحظات_بحثية_جانبي": lambda v: research_notes_drawer_width_dp(v) >= 0,
        "research_notes_drawer_width_picker":
            lambda v: research_notes_drawer_width_dp(v) >= 0,
        "منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي": lambda v: rustic_wedding_invitation_radius_dp(v) >= 0,
        "rustic_wedding_invitation_radius_picker": lambda v: rustic_wedding_invitation_radius_dp(v) >= 0,
        "منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال": lambda v: kids_swimming_schedule_row_padding_dp(v) >= 0,
        "kids_swimming_schedule_row_padding_picker": lambda v: kids_swimming_schedule_row_padding_dp(v) >= 0,
        "منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ": lambda v: photo_editor_toolbar_icon_size_dp(v) >= 0,
        "photo_editor_toolbar_icon_size_picker": lambda v: photo_editor_toolbar_icon_size_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_حصص_رقص_صوفي_هادية", "sufi_dance_lessons_sessions_card"), 1,
         lambda v: v > 0, "حصص الخط العربي لازم تكون موجبة"),
        (("بطاقة_استئجار_استوديو_تصوير_منتجات", "product_photo_studio_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات استئجار قاعة الإلقاء المسرحي لازم 1..12"),
        (("بطاقة_ورش_نسيج_نوبي_تقليدي", "nubian_weaving_workshops_card"), 1,
         lambda v: v > 0, "ورش النسيج النوبي لازم تكون موجبة"),
        (("بطاقة_ورش_خزف_راكو_ياباني", "raku_pottery_workshop_card"), 1,
         lambda v: v > 0, "دروس العود لازم تكون موجبة"),
        (("بطاقة_رحلة_منطاد_هواء_ساخن", "hot_air_balloon_trip_card"), 1,
         lambda v: 1 <= v <= 30, "أشخاص رحلة المركب الشراعي لازم 1..30"),
        (("بطاقة_حجز_صالة_بينغ_بونغ_هادية", "calm_table_tennis_hall_card"), 1,
         lambda v: 1 <= v <= 40, "مشاركو صالة البينغ بونغ لازم 1..40"),
        (("بطاقة_حجز_ملعب_اسكواش_زجاجي", "glass_squash_court_hall_card"), 1,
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
                if name in ("حقل_رمز_مشغل_صيانة_مصاعد_خشبية",
                            "wooden_elevator_service_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_wooden_elevator_service(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_مشغل_صيانة_مصاعد_خشبية رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_طول_منضدة_نجارة_ورشة_يدوي",
                            "workshop_carpentry_bench_length_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 80 <= weight <= 200:
                        errors.append(SahlError(
                            "طول منضدة نجارة الورشة اليدوي لازم 80..200",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_cp_builtins(out=None, call_value=None):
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
        h = {"__uiCP": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiCP") in kinds:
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
     b_files_top) = chart("رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة",
                        validate_stone_mosaic_tile_budget, "نسبة")
    (b_goal, b_goal_value, b_goal_update,
     b_goal_top) = chart("رسم_هدف_أمثال_حكمة_سومرية_مترجمة",
                          validate_sumerian_wisdom_proverbs, "فرق")
    (b_air, b_calm_index_value, b_air_update,
     b_calm_index_top) = chart("رسم_مؤشر_هدوء_حديقة_شاي_يابانية",
                         validate_tea_garden_calm, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_ساعات_تدريب_بهلوان_سيرك_هادئ",
                           validate_circus_acrobat_training, "مجموع")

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
     b_grid_set) = option_picker("منتقي_عرض_درج_ملاحظات_بحثية_جانبي",
                                   RESEARCH_NOTES_DRAWER_WIDTHS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي",
                                 RUSTIC_WEDDING_INVITATION_RADII)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال", KIDS_SWIMMING_SCHEDULE_ROW_PADDINGS)
    (b_playing, b_playing_value,
     b_playing_set) = option_picker("منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ",
                                PHOTO_EDITOR_TOOLBAR_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_workshop(a, line):
        arity(a, 1, 3, "حقل_رمز_مشغل_صيانة_مصاعد_خشبية", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_wooden_elevator_service(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز مشغل ترميم الأيقونات لازم بصيغة ABC123", line)
        show(f"[حقل_رمز_مشغل_صيانة_مصاعد_خشبية: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_مشغل_صيانة_مصاعد_خشبية", title=title,
                      value=value, __cb=cb)

    def b_workshop_set(a, line):
        arity(a, 2, 2, "عين_رمز_مشغل_صيانة_مصاعد_خشبية", line)
        h = as_handle(a[0], ("حقل_رمز_مشغل_صيانة_مصاعد_خشبية",),
                      "عين_رمز_مشغل_صيانة_مصاعد_خشبية", line)
        raw = _text(a[1])
        value = normalize_wooden_elevator_service(raw) if raw else ""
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
                "طول منضدة نجارة الورشة لازم رقماً بين 80 و200", line)
        v = _num(value)
        if v < 80 or v > 200:
            raise SahlError(
                "طول منضدة نجارة الورشة اليدوي لازم 80..200", line)
        return _norm(v)

    def _height_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": workshop_carpentry_bench_length_label(v),
                "باقي": workshop_carpentry_bench_length_left(v), "مدخلة": True}

    def b_parcel(a, line):
        arity(a, 1, 3, "حقل_طول_منضدة_نجارة_ورشة_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_height(a[1], line) if len(a) > 1 else None
        show(f"[حقل_طول_منضدة_نجارة_ورشة_يدوي: {title} = "
             f"{_height_dict(v)['وصف']}]")
        return handle("حقل_طول_منضدة_نجارة_ورشة_يدوي", title=title,
                      value=v, __cb=cb)

    def b_parcel_value(a, line):
        arity(a, 1, 1, "قيمة_طول_منضدة_نجارة_ورشة", line)
        h = as_handle(a[0], ("حقل_طول_منضدة_نجارة_ورشة_يدوي",),
                      "قيمة_طول_منضدة_نجارة_ورشة", line)
        return _height_dict(h["value"])

    def b_parcel_set(a, line):
        arity(a, 2, 2, "عين_طول_منضدة_نجارة_ورشة", line)
        h = as_handle(a[0], ("حقل_طول_منضدة_نجارة_ورشة_يدوي",),
                      "عين_طول_منضدة_نجارة_ورشة", line)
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
        "لوحة_تجهيز_عدة_تسلق_صخور_جبلية", validate_rock_climbing_kit, rock_climbing_kit_missing)
    (b_drawers, b_drawers_value, b_drawers_metric) = board(
        "لوحة_تنظيم_أدراج_أدوات_رسم_مائي", validate_watercolor_tool_drawers, watercolor_tools_left)
    (b_oilpaint, b_oil_paint_tubes_value, b_oilpaint_metric) = board(
        "لوحة_جرد_علب_ألوان_زيتية_فنية", validate_oil_paint_tubes, oil_paint_tubes_missing)
    (b_proverb, b_proverb_value, b_proverb_metric) = board(
        "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية", validate_world_river_names_memorization, world_river_names_memorization_left)
    (b_stamps, b_stamps_value, b_stamps_metric) = board(
        "لوحة_ترتيب_طوابع_بريدية_نادرة", validate_rare_postage_stamps, rare_stamps_left)
    (b_picnic, b_freediving_kit_value, b_picnic_metric) = board(
        "لوحة_تجهيز_عدة_غوص_حر_بحرية", validate_freediving_kit, freediving_kit_missing)
    (b_humidifier, b_humidifier_value, b_humidifier_metric) = board(
        "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية", validate_air_humidifier_check,
        air_humidifier_check_overdue)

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
        if kind == "بطاقة_حصص_رقص_صوفي_هادية":
            need(_num(s["حصص"]) > 0,
                 "حصص الخط العربي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص الخط العربي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص الخط العربي ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_استوديو_تصوير_منتجات":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات استئجار قاعة الإلقاء المسرحي لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قاعات"]) > 0,
                 "سعر عرض الاستوديو تصوير منتجات وعدد القاعات لازم موجبين")
        elif kind == "بطاقة_ورش_نسيج_نوبي_تقليدي":
            need(_num(s["حصص"]) > 0,
                 "ورش النسيج النوبي لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "ورش النسيج النوبي المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر ورش النسيج النوبي ماينفعش سالباً")
        elif kind == "بطاقة_ورش_خزف_راكو_ياباني":
            need(_num(s["حصص"]) > 0,
                 "دروس العود لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "دروس العود المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دروس العود ماينفعش سالباً")
        elif kind == "بطاقة_رحلة_منطاد_هواء_ساخن":
            need(1 <= _num(s["أشخاص"]) <= 30,
                 "أشخاص رحلة المركب الشراعي لازم 1..30")
            need(_num(s["سعر_شخص"]) >= 0,
                 "سعر شخص رحلة المركب الشراعي ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= hot_air_balloon_trip_total(s["أشخاص"], s["سعر_شخص"]),
                 "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي")
        elif kind == "بطاقة_حجز_صالة_بينغ_بونغ_هادية":
            need(1 <= _num(s["مشاركون"]) <= 40,
                 "مشاركو صالة البينغ بونغ لازم 1..40")
            need(_num(s["سعر_مشارك"]) >= 0
                 and _num(s["جلسات"]) >= 0
                 and _num(s["سعر_جلسة"]) >= 0,
                 "أسعار صالة البينغ بونغ وجلساتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_ملعب_اسكواش_زجاجي":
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

    (b_sufi, b_sufi_dance_lessons_sessions_value, b_sufi_act,
     b_sufi_metric) = card(
        "بطاقة_حصص_رقص_صوفي_هادية",
        ["حصص", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": sufi_dance_lessons_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": sufi_dance_lessons_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: sufi_dance_lessons_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_balloon, b_balloon_value, b_balloon_act,
     b_balloon_metric) = card(
        "بطاقة_استئجار_استوديو_تصوير_منتجات",
        ["ساعات", "سعر_ساعة", "قاعات", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قاعات": int(_num(s["قاعات"])),
                   "إجمالي": product_photo_total(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "نصيب_استوديو": product_photo_share(
                       s["ساعات"], s["سعر_ساعة"], s["قاعات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: product_photo_total(s["ساعات"], s["سعر_ساعة"],
                             s["قاعات"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_ورش_نسيج_نوبي_تقليدي",
        ["حصص", "حضر", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": nubian_weaving_left(s["حصص"],
                                          s["حضر"]),
                   "سعر_الدرس": nubian_weaving_price(s["سعر"],
                                               s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: nubian_weaving_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_raku, b_raku_value, b_raku_act,
     b_raku_metric) = card(
        "بطاقة_ورش_خزف_راكو_ياباني",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": raku_pottery_left(s["حصص"], s["حضر"]),
                   "سعر_ورشة_خزف_راكو": raku_pottery_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: raku_pottery_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_رحلة_منطاد_هواء_ساخن",
        ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أشخاص": int(_num(s["أشخاص"])),
                   "إجمالي": hot_air_balloon_trip_total(
                       s["أشخاص"], s["سعر_شخص"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": hot_air_balloon_trip_balance(
                       s["أشخاص"], s["سعر_شخص"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       hot_air_balloon_trip_total(s["أشخاص"],
                                        s["سعر_شخص"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: hot_air_balloon_trip_balance(s["أشخاص"],
                                     s["سعر_شخص"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_tennis, b_tennis_value, b_tennis_act,
     b_tennis_metric) = card(
        "بطاقة_حجز_صالة_بينغ_بونغ_هادية",
        ["مشاركون", "سعر_مشارك", "جلسات", "سعر_جلسة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مشاركون": int(_num(s["مشاركون"])),
                   "جلسات": int(_num(s["جلسات"])),
                   "إجمالي": table_tennis_hall_total(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "نصيب_مشارك": table_tennis_hall_share(
                       s["مشاركون"], s["سعر_مشارك"], s["جلسات"],
                       s["سعر_جلسة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: table_tennis_hall_total(s["مشاركون"], s["سعر_مشارك"],
                              s["جلسات"], s["سعر_جلسة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_glass_squash_court_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_ملعب_اسكواش_زجاجي",
        ["ساعات", "سعر_ساعة", "ملاعب", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "ملاعب": int(_num(s["ملاعب"])),
                   "إجمالي": glass_squash_court_total(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "نصيب_ملعب": glass_squash_court_share(
                       s["ساعات"], s["سعر_ساعة"], s["ملاعب"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: glass_squash_court_total(s["ساعات"], s["سعر_ساعة"],
                               s["ملاعب"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة"),
        (b_goal, "رسم_هدف_أمثال_حكمة_سومرية_مترجمة"),
        (b_air, "رسم_مؤشر_هدوء_حديقة_شاي_يابانية"),
        (b_power, "رسم_ساعات_تدريب_بهلوان_سيرك_هادئ"),
        (b_grid, "منتقي_عرض_درج_ملاحظات_بحثية_جانبي"),
        (b_badge, "منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي"),
        (b_header, "منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال"),
        (b_playing, "منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ"),
        (b_workshop, "حقل_رمز_مشغل_صيانة_مصاعد_خشبية"),
        (b_parcel, "حقل_طول_منضدة_نجارة_ورشة_يدوي"),
        (b_sufi, "بطاقة_حصص_رقص_صوفي_هادية"),
        (b_tripbag, "لوحة_تجهيز_عدة_تسلق_صخور_جبلية"),
        (b_balloon, "بطاقة_استئجار_استوديو_تصوير_منتجات"),
        (b_drawers, "لوحة_تنظيم_أدراج_أدوات_رسم_مائي"),
        (b_pool, "بطاقة_ورش_نسيج_نوبي_تقليدي"),
        (b_oilpaint, "لوحة_جرد_علب_ألوان_زيتية_فنية"),
        (b_raku, "بطاقة_ورش_خزف_راكو_ياباني"),
        (b_proverb, "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية"),
        (b_hallcard, "بطاقة_رحلة_منطاد_هواء_ساخن"),
        (b_stamps, "لوحة_ترتيب_طوابع_بريدية_نادرة"),
        (b_tennis, "بطاقة_حجز_صالة_بينغ_بونغ_هادية"),
        (b_picnic, "لوحة_تجهيز_عدة_غوص_حر_بحرية"),
        (b_studio, "بطاقة_حجز_ملعب_اسكواش_زجاجي"),
        (b_humidifier, "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_ميزانية_بلاطات_فسيفساء_حجرية": b_files_value,
        "حدث_ميزانية_بلاطات_فسيفساء_حجرية": b_files_update,
        "أكبر_بند_بلاطات_فسيفساء_حجرية": b_files_top,
        "قيمة_هدف_حكمة_سومرية": b_goal_value,
        "حدث_هدف_حكمة_سومرية": b_goal_update,
        "أكبر_فرق_حكمة": b_goal_top,
        "قيمة_هدوء_حديقة_شاي_يابانية": b_calm_index_value,
        "حدث_هدوء_حديقة_شاي_يابانية": b_air_update,
        "أعلى_هدوء_حديقة_شاي_يابانية": b_calm_index_top,
        "قيمة_بهلوان_سيرك_يوم": b_power_value,
        "حدث_بهلوان_سيرك": b_power_update,
        "أعلى_بهلوان_سيرك_يوم": b_power_top,
        "قيمة_عرض_قائمة_ملاحظات_بحثية": b_grid_value,
        "عين_عرض_قائمة_ملاحظات_بحثية": b_grid_set,
        "عرض_قائمة_ملاحظات_بحثية_منتقي": derived(b_grid_value,
                                     research_notes_drawer_width_dp),
        "قيمة_استدارة_بطاقة_دعوة_زفاف": b_badge_value,
        "عين_استدارة_بطاقة_دعوة_زفاف": b_badge_set,
        "استدارة_بطاقة_دعوة_زفاف_منتقي": derived(b_badge_value, rustic_wedding_invitation_radius_dp),
        "قيمة_حشوة_صف_جدول_حصص_سباحة_أطفال": b_header_value,
        "عين_حشوة_صف_جدول_حصص_سباحة_أطفال": b_header_set,
        "حشوة_صف_جدول_حصص_سباحة_أطفال_منتقي": derived(b_header_value, kids_swimming_schedule_row_padding_dp),
        "قيمة_حجم_أيقونة_شريط_تحرير_صور_هادئ": b_playing_value,
        "عين_حجم_أيقونة_شريط_تحرير_صور_هادئ": b_playing_set,
        "حجم_أيقونة_شريط_تحرير_صور_هادئ_منتقي": derived(b_playing_value, photo_editor_toolbar_icon_size_dp),
        "قيمة_رمز_مشغل_صيانة_مصاعد_خشبية": lambda a, line: as_handle(
            a[0], ("حقل_رمز_مشغل_صيانة_مصاعد_خشبية",), "قيمة_رمز_مشغل_صيانة_مصاعد_خشبية",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_مشغل_صيانة_مصاعد_خشبية",
                                        line) else None,
        "عين_رمز_مشغل_صيانة_مصاعد_خشبية": b_workshop_set,
        "هل_رمز_مشغل_صيانة_مصاعد_خشبية_صحيح": lambda a, line: is_valid_wooden_elevator_service(
            as_handle(a[0], ("حقل_رمز_مشغل_صيانة_مصاعد_خشبية",),
                      "هل_رمز_مشغل_صيانة_مصاعد_خشبية_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_مشغل_صيانة_مصاعد_خشبية_صحيح", line) else None,
        "قيمة_طول_منضدة_نجارة_ورشة": b_parcel_value,
        "عين_طول_منضدة_نجارة_ورشة": b_parcel_set,
        "وصف_طول_منضدة_نجارة_ورشة_حقل": lambda a, line:
            b_parcel_value(a, line)["وصف"],
        "قيمة_حصص_رقص_صوفي_هادية": b_sufi_dance_lessons_sessions_value,
        "احضر_حصة_رقص_صوفي": b_sufi_act,
        "باقي_رقص_صوفي_هادئ_بطاقة": b_sufi_metric,
        "قيمة_عدة_تسلق_صخور_جبلية": b_tripbag_value,
        "جهز_غرض_تسلق_صخور": add_amount(
            "لوحة_تجهيز_عدة_تسلق_صخور_جبلية", validate_rock_climbing_kit,
            "جاهز", "عدد", "جهز_غرض_تسلق_صخور"),
        "ناقص_عدة_تسلق_صخور_جبلية_لوحة": b_tripbag_metric,
        "قيمة_استوديو_تصوير_منتجات": b_balloon_value,
        "بدل_جاهزية_استوديو_تصوير": b_balloon_act,
        "إجمالي_استوديو_تصوير_بطاقة": b_balloon_metric,
        "قيمة_أدراج_أدوات_مائية": b_drawers_value,
        "رتب_درج_أدوات_مائية": add_amount(
            "لوحة_تنظيم_أدراج_أدوات_رسم_مائي", validate_watercolor_tool_drawers,
            "مرتبة", "أدراج", "رتب_درج_أدوات_مائية"),
        "باقي_أدراج_أدوات_مائية_لوحة": b_drawers_metric,
        "قيمة_ورش_نسيج_نوبي": b_pool_value,
        "احضر_ورشة_نسيج_نوبي": b_pool_act,
        "باقي_ورش_نسيج_نوبي_بطاقة": b_pool_metric,
        "قيمة_علب_ألوان_زيتية": b_oil_paint_tubes_value,
        "وفر_علبة_ألوان_زيتية": add_amount(
            "لوحة_جرد_علب_ألوان_زيتية_فنية", validate_oil_paint_tubes,
            "متوفر", "عدد", "وفر_علبة_ألوان_زيتية"),
        "ناقص_علب_ألوان_زيتية_لوحة": b_oilpaint_metric,
        "قيمة_ورش_خزف_راكو_ياباني": b_raku_value,
        "احضر_ورشة_خزف_راكو": b_raku_act,
        "باقي_ورش_خزف_راكو_ياباني_بطاقة": b_raku_metric,
        "قيمة_حفظ_أسماء_أنهار": b_proverb_value,
        "تقدم_اسم_نهر": add_amount(
            "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية", validate_world_river_names_memorization,
            "حفظت", "أسماء", "تقدم_اسم_نهر"),
        "باقي_أسماء_أنهار_لوحة": b_proverb_metric,
        "قيمة_منطاد_هواء": b_hallcard_value,
        "بدل_تأكيد_منطاد_هواء": b_hallcard_act,
        "باقي_منطاد_هواء_بطاقة": b_hallcard_metric,
        "قيمة_طوابع_بريدية_نادرة": b_stamps_value,
        "رتب_طابع_بريدي_نادر": add_amount(
            "لوحة_ترتيب_طوابع_بريدية_نادرة", validate_rare_postage_stamps,
            "مرتبة", "طوابع", "رتب_طابع_بريدي_نادر"),
        "باقي_طوابع_بريدية_نادرة_لوحة": b_stamps_metric,
        "قيمة_صالة_بينغ_بونغ": b_tennis_value,
        "بدل_جاهزية_صالة_بينغ_بونغ": b_tennis_act,
        "إجمالي_صالة_بينغ_بونغ_بطاقة": b_tennis_metric,
        "قيمة_عدة_غوص_حر_بحرية": b_freediving_kit_value,
        "جهز_غرض_غوص_حر": add_amount(
            "لوحة_تجهيز_عدة_غوص_حر_بحرية", validate_freediving_kit,
            "جاهز", "عدد", "جهز_غرض_غوص_حر"),
        "ناقص_عدة_غوص_حر_بحرية_لوحة": b_picnic_metric,
        "قيمة_ملعب_اسكواش_زجاجي": b_glass_squash_court_value,
        "بدل_تأكيد_اسكواش_زجاجي": b_studio_act,
        "إجمالي_اسكواش_زجاجي_بطاقة": b_studio_metric,
        "قيمة_لوحة_مرطبات_سقف": b_humidifier_value,
        "بدل_تم_فحص_مرطب": toggle_done(
            "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية", validate_air_humidifier_check, True),
        "متأخرات_فحص_مرطبات_لوحة": b_humidifier_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_ميزانية_بلاطات_فسيفساء_حجرية", stone_mosaic_tile_budget_total, 1),
        ("حصة_بند_بلاطات_فسيفساء_حجرية", stone_mosaic_tile_budget_share, 2),
        ("وصف_بند_بلاطات_فسيفساء_حجرية", stone_mosaic_tile_budget_label, 2),
        ("فرق_أمثال_حكمة", sumerian_wisdom_proverbs_diff, 2),
        ("نسبة_انحراف_حكمة", sumerian_wisdom_proverbs_percent, 2),
        ("اتجاه_انحراف_حكمة", sumerian_wisdom_proverbs_direction, 2),
        ("تغير_هدوء_حديقة_شاي_يابانية", japanese_tea_garden_calm_gain, 2),
        ("مستوى_هدوء_حديقة_شاي", japanese_tea_garden_calm_level, 1),
        ("متوسط_هدوء_حديقة_شاي_يابانية", japanese_tea_garden_calm_average, 1),
        ("مجموع_بهلوان_سيرك_يوم", circus_acrobat_training_day_total, 2),
        ("حصة_بهلوان_سيرك", acrobat_balance_share, 2),
        ("حالة_بهلوان_سيرك_يوم", circus_acrobat_training_day_state, 2),
        ("عرض_قائمة_ملاحظات_بحثية_قيمة", research_notes_drawer_width_dp, 1),
        ("استدارة_بطاقة_دعوة_زفاف_قيمة", rustic_wedding_invitation_radius_dp, 1),
        ("حشوة_صف_جدول_حصص_سباحة_أطفال_قيمة", kids_swimming_schedule_row_padding_dp, 1),
        ("حجم_أيقونة_شريط_تحرير_صور_هادئ_قيمة", photo_editor_toolbar_icon_size_dp, 1),
        ("نظف_رمز_مشغل_صيانة_مصاعد_خشبية", normalize_wooden_elevator_service, 1),
        ("هل_رمز_مشغل_صيانة_مصاعد_خشبية_شكلي", is_valid_wooden_elevator_service, 1),
        ("رقم_رمز_مشغل_صيانة_مصاعد_خشبية", wooden_elevator_service_number, 1),
        ("وصف_طول_منضدة_نجارة_ورشة_يدوي", workshop_carpentry_bench_length_label, 1),
        ("باقي_عن_مرجع_منضدة_نجارة_ورشة", workshop_carpentry_bench_length_left, 1),
        ("حصص_رقص_صوفي_هادية_باقية", sufi_dance_lessons_left, 2),
        ("سعر_حصة_رقص_هادئ", sufi_dance_lessons_price, 2),
        ("أغراض_تسلق_جبلي_ناقصة", rock_climbing_kit_missing, 1),
        ("نسبة_تجهيز_عدة_تسلق_صخور_جبلية", rock_climbing_kit_percent_calc, 1),
        ("إجمالي_استئجار_استوديو_تصوير_منتجات", product_photo_total, 3),
        ("نصيب_استوديو_تصوير", product_photo_share, 3),
        ("أدراج_أدوات_مائية_باقية", watercolor_tools_left, 1),
        ("نسبة_ترتيب_أدراج_أدوات_مائية", watercolor_tools_percent, 1),
        ("ورش_نسيج_نوبي_باقية", nubian_weaving_left, 2),
        ("سعر_ورشة_نسيج_نوبي", nubian_weaving_price, 2),
        ("علب_ألوان_زيتية_ناقصة", oil_paint_tubes_missing, 1),
        ("نسبة_توفر_علب_ألوان_زيتية", oil_paint_tubes_percent, 1),
        ("ورش_خزف_راكو_ياباني_باقية", raku_pottery_left, 2),
        ("سعر_ورشة_خزف_راكو", raku_pottery_price, 2),
        ("أسماء_أنهار_باقية", world_river_names_memorization_left, 1),
        ("نسبة_حفظ_أسماء_أنهار", world_river_names_memorization_percent, 1),
        ("إجمالي_منطاد_هواء_نهري", hot_air_balloon_trip_total, 2),
        ("باقي_حساب_منطاد_هواء", hot_air_balloon_trip_balance, 3),
        ("طوابع_بريدية_نادرة_باقية", rare_stamps_left, 1),
        ("نسبة_ترتيب_طوابع_بريدية_نادرة", rare_stamps_percent, 1),
        ("إجمالي_صالة_بينغ_بونغ_جلسات", table_tennis_hall_total, 4),
        ("نصيب_لاعب_بينغ_بونغ", table_tennis_hall_share, 4),
        ("أغراض_غوص_حر_ناقصة", freediving_kit_missing, 1),
        ("نسبة_تجهيز_غوص_حر", freediving_kit_percent, 1),
        ("إجمالي_حجز_اسكواش_زجاجي", glass_squash_court_total, 3),
        ("نصيب_ملعب_اسكواش_زجاجي", glass_squash_court_share, 3),
        ("فحوص_مرطبات_متأخرة", air_humidifier_check_overdue, 1),
        ("أقرب_فحص_مرطب", air_humidifier_check_next, 1),
        ("مكونات_أندرويد_سي_بي",
         lambda: list(ANDROID_CP_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
