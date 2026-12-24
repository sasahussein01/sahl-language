"""موجة AZ — أندرويد وتصميم: توزيع أحجام ملفات بحصة
وتراكمي ومقارنة مخطط/فعلي بفرق ونسبة انحراف وجودة
هواء داخلي بمؤشر وتغير عن أول قراءة واستهلاك كهرباء
أسبوعي بنهار وليل (Canvas)، منتقيات حشوة بطاقة وسمك
حدود ومسافة فقرات وحجم أيقونة قائمة، حقلا رمز ورشة
شكلي ووزن طرد يدوي، وبطاقات ولوحات زجاجية (خط
عربي/حقيبة رحلة/قارب صغير/رفوف مخزن/مسبح حي/أدوات
نجارة/بيلاتس/حفظ قصيدة/قاعة ورشة/مكتبة منزلية/رحلة مركب شراعي/
عدة نزهة/استوديو تسجيل/صيانة مكيفات).
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveAZ.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش دروس
خط ولا مسبح ولا بيلاتس ولا تأجير قارب أو قاعة ولا رحلة
نيلية ولا استوديو تسجيل ولا صيانة مكيفات حقيقية،
ومؤشر الهواء واستهلاك الكهرباء أرقام معطاة مش حساسات
ولا عداد كهرباء. المنتقيات قيم معلنة تطبقها على
مكوناتك، ورمز الورشة تنسيق شكلي AB123 مش حجز ولا
تحقق من جهة، ووصف وزن الطرد من رقم مدخل يدوياً وحد
معلن 25 كجم للمقارنة بس، مش ميزان ولا شركة شحن.
الزجاج تدرج شفاف بلمعة وحدود، والضبابية الخلفية
الحقيقية في زجاج_سائل (موجة 13) على API 31+.
لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي؛
الإثبات بناء APK واختبارات مفسر وتطابق Java على JVM فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_AZ_ARITY", "WAVE_AZ_CONTAINER", "check_wave_az",
           "make_wave_az_builtins", "file_size_total",
           "file_share", "file_size_label", "planned_actual_diff",
           "planned_actual_percent", "planned_actual_direction", "air_gain",
           "air_level", "air_average",
           "power_day_total", "power_day_share", "power_day_state",
           "card_padding_dp", "border_thickness_dp",
           "paragraph_spacing_dp", "nav_icon_dp", "normalize_workshop",
           "is_valid_workshop", "workshop_number", "parcel_label",
           "parcel_left", "calligraphy_left", "calligraphy_price",
           "trip_missing", "trip_percent", "boat_total",
           "boat_share", "shelf_left", "shelf_percent",
           "pool_left", "pool_price",
           "carpentry_missing", "carpentry_percent", "pilates_left",
           "pilates_price", "poem_left", "poem_percent",
           "workshop_hall_total", "workshop_hall_balance", "home_library_left",
           "home_library_percent", "sailboat_total", "sailboat_share",
           "picnic_missing", "picnic_percent", "studio_total", "studio_share", "aircon_overdue", "aircon_next",
           "validate_file_size", "validate_planned_actual",
           "validate_air", "validate_power",
           "validate_trip_bag", "validate_storage_shelf",
           "validate_carpentry", "validate_poem",
           "validate_home_library", "validate_picnic",
           "validate_aircon_service", "ANDROID_AZ_COMPONENTS",
           "CARD_PADDINGS", "BORDER_THICKNESSES",
           "PARAGRAPH_SPACINGS", "MENU_ICON_SIZES"]

CARD_PADDINGS = [("مدمجة", 12), ("متوازنة", 16),
                      ("مريحة", 20), ("واسعة", 24)]
BORDER_THICKNESSES = [("رفيع", 1), ("متوازن", 2),
                   ("سميك", 3), ("أسمك", 4)]
PARAGRAPH_SPACINGS = [("مدمجة", 6), ("متوازنة", 10),
                 ("مريحة", 14), ("واسعة", 18)]
MENU_ICON_SIZES = [("صغيرة", 20), ("متوازنة", 24),
                    ("كبيرة", 28), ("ضخمة", 32)]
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
    rows = []
    if isinstance(items, (list, tuple)):
        for item in items:
            if isinstance(item, dict):
                rows.append({ar: item.get(ar, item.get(en, default))
                             for ar, en, default in fields})
            elif isinstance(item, (list, tuple)):
                row = {}
                for i, (ar, _en, default) in enumerate(fields):
                    row[ar] = item[i + 1] if i + 1 < len(item) else default
                rows.append(row)
    return rows


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def file_size_total(items):
    rows = _named_rows(items, [("حجم", "size_mb", 0)])
    return _round1(sum(max(0, _num(r["حجم"])) for r in rows))


def file_share(count, total):
    """حصة فئة عمرية من الإجمالي بالنسبة؛ مقصوصة 0..100."""
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def file_size_label(count, total):
    share = file_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def planned_actual_diff(planned, actual):
    return _round2(_num(actual) - _num(planned))


def planned_actual_percent(planned, actual):
    """نسبة التغير من قبل لبعد؛ صفر قبل يعني صفر إلا لو بعد موجب."""
    if _num(planned) == 0:
        return 100 if _num(actual) > 0 else 0
    return _round1((_num(actual) - _num(planned))
                   / abs(_num(planned)) * 100)


def planned_actual_direction(planned, actual):
    if _num(actual) > _num(planned):
        return "فوق المخطط"
    if _num(actual) < _num(planned):
        return "تحت المخطط"
    return "مطابق"


def air_gain(first, current):
    """تحسن المؤشر عن أول قياس بالنقاط المئوية."""
    return _round1(_num(current) - _num(first))


def air_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def air_average(items):
    rows = _named_rows(items, [("مؤشر", "index", 0)])
    if not rows:
        return 0
    return _round1(sum(max(0.0, min(100.0, _num(r["مؤشر"])))
                       for r in rows) / len(rows))


def power_day_total(daytime, night):
    return _round1(max(0.0, _num(daytime))
                   + max(0.0, _num(night)))


def power_day_share(daytime, night):
    total = power_day_total(daytime, night)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(daytime)) / total * 100)


def power_day_state(daytime, night):
    total = power_day_total(daytime, night)
    if total >= 30:
        return "مرتفع"
    if total >= 15:
        return "متوسط مرتفع"
    if total >= 5:
        return "متوازن"
    return "منخفض"


def card_padding_dp(name):
    return _table(CARD_PADDINGS, name)


def border_thickness_dp(name):
    return _table(BORDER_THICKNESSES, name)


def paragraph_spacing_dp(name):
    return _table(PARAGRAPH_SPACINGS, name)


def nav_icon_dp(name):
    return _table(MENU_ICON_SIZES, name)


def normalize_workshop(value):
    """رمز ورشة شكلي AB123؛ مش حجز ولا تحقق من جهة."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s_-]+", "", text)
    m = re.fullmatch(r"([A-Z]{2})(\d{3})", text)
    if not m:
        m2 = re.fullmatch(r"(\d{3})([A-Z]{2})", text)
        if not m2:
            return ""
        letter, number = m2.group(2), int(m2.group(1))
    else:
        letter, number = m.group(1), int(m.group(2))
    if number < 100 or number > 999:
        return ""
    return f"{letter}{number}"


def is_valid_workshop(value):
    return normalize_workshop(value) != ""


def workshop_number(value):
    code = normalize_workshop(value)
    return int(code[2:]) if code else -1


def parcel_label(kilograms):
    """وصف وزن مدخل يدوياً؛ مش ميزان ولا شركة شحن."""
    v = _num(kilograms)
    if v < 0 or v > 70:
        return "غير محسوبة"
    if v <= 2:
        return "خفيف"
    if v <= 10:
        return "متوسط"
    if v <= 25:
        return "ثقيل"
    return "شحن خاص"


def parcel_left(kilograms):
    """الباقي عن حد معلن 25 كجم للمقارنة؛ سالب يعني عداه."""
    return _round1(25 - _num(kilograms))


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


def boat_total(hours, price_per_hour, boats):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(boats))))


def boat_share(hours, price_per_hour, boats):
    if _num(boats) <= 0:
        return 0
    return _round2(boat_total(hours, price_per_hour, boats)
                   / _num(boats))


def pool_left(total, attended):
    return _session_left(total, attended)


def pool_price(total_price, total):
    return _session_price(total_price, total)


def pilates_left(total, used):
    return _session_left(total, used)


def pilates_price(total_price, total):
    return _session_price(total_price, total)


def workshop_hall_total(seats, price_per_seat):
    return _round2(max(0, int(_num(seats)))
                   * max(0.0, _num(price_per_seat)))


def workshop_hall_balance(seats, price_per_seat, deposit):
    return _round2(max(0.0, workshop_hall_total(seats, price_per_seat)
                       - max(0.0, _num(deposit))))


def sailboat_total(passengers, passenger_price, meals, meal_price):
    return _round2(max(0, int(_num(passengers)))
                   * max(0.0, _num(passenger_price))
                   + max(0, int(_num(meals)))
                   * max(0.0, _num(meal_price)))


def sailboat_share(passengers, passenger_price, meals, meal_price):
    if _num(passengers) <= 0:
        return 0
    return _round2(sailboat_total(passengers, passenger_price,
                              meals, meal_price)
                   / _num(passengers))


def studio_total(hours, price_per_hour, courts):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(courts))))


def studio_share(hours, price_per_hour, courts):
    if _num(courts) <= 0:
        return 0
    return _round2(studio_total(hours, price_per_hour, courts)
                   / _num(courts))


def _left_percent(items, total_field, done_field, en_total, en_done):
    rows = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in rows)
    done = sum(max(0, min(int(_num(r[total_field])),
                           int(_num(r[done_field])))) for r in rows)
    return total - done, _percent(done, total)


def trip_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def trip_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def shelf_left(items):
    return _left_percent(items, "رفوف", "مرتبة", "shelves", "sorted")[0]


def shelf_percent(items):
    return _left_percent(items, "رفوف", "مرتبة", "shelves", "sorted")[1]


def carpentry_missing(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[0]


def carpentry_percent(items):
    return _left_percent(items, "عدد", "متوفر",
                         "count", "available")[1]


def poem_left(items):
    return _left_percent(items, "أبيات", "حفظت",
                         "verses", "memorized")[0]


def poem_percent(items):
    return _left_percent(items, "أبيات", "حفظت",
                         "verses", "memorized")[1]


def home_library_left(items):
    return _left_percent(items, "كتب", "مرتبة", "books", "sorted")[0]


def home_library_percent(items):
    return _left_percent(items, "كتب", "مرتبة", "books", "sorted")[1]


def picnic_missing(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[0]


def picnic_percent(items):
    return _left_percent(items, "عدد", "جاهز", "count", "ready")[1]


def aircon_overdue(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    return sum(1 for r in rows
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def aircon_next(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])
    pending = [int(_num(r["أيام_باقية"])) for r in rows if not r["تم"]]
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


def validate_file_size(value, line=None):
    rows = _named(value, 2, 12, "رسم_توزيع_أحجام_ملفات", line,
                  [("حجم", "size_mb", 0)])
    total = file_size_total(rows)
    if total <= 0:
        raise SahlError(
            "توزيع أحجام الملفات لازم إجمالي موجب", line)
    out, cumulative = [], 0
    for r in rows:
        count = _num(r["حجم"])
        if count < 0:
            raise SahlError(
                "حجم الملف ماينفعش سالباً", line)
        cumulative += count
        out.append({"اسم": r["اسم"], "حجم": _norm(count),
                    "إجمالي": total,
                    "نسبة": file_share(count, total),
                    "تراكمي": file_share(cumulative, total),
                    "وصف": file_size_label(count, total)})
    return out


def validate_planned_actual(value, line=None):
    rows = _named(value, 1, 10, "رسم_مقارنة_مخطط_فعلي", line,
                  [("مخطط", "planned", 0), ("فعلي", "actual", 0)])
    out = []
    for r in rows:
        planned, actual = _num(r["مخطط"]), _num(r["فعلي"])
        if planned < 0 or actual < 0:
            raise SahlError(
                "قيم المخطط والفعلي ماينفعش تكون سالبة", line)
        if planned == 0 and actual == 0:
            raise SahlError(
                "عنصر المخطط والفعلي لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "مخطط": _norm(planned),
                    "فعلي": _norm(actual),
                    "فرق": planned_actual_diff(planned, actual),
                    "نسبة_انحراف": planned_actual_percent(
                        planned, actual),
                    "اتجاه": planned_actual_direction(
                        planned, actual)})
    return out


def validate_air(value, line=None):
    rows = _named(value, 2, 12, "رسم_جودة_هواء_داخلي", line,
                  [("مؤشر", "index", 0)])
    first = _num(rows[0]["مؤشر"])
    out = []
    for r in rows:
        index = _num(r["مؤشر"])
        if index < 0 or index > 100:
            raise SahlError(
                "مؤشر جودة الهواء لازم 0..100", line)
        out.append({"اسم": r["اسم"], "مؤشر": _norm(index),
                    "تغير_عن_أول": air_gain(first, index),
                    "مستوى": air_level(index)})
    return out


def validate_power(value, line=None):
    rows = _named(value, 1, 10, "رسم_استهلاك_كهرباء_أسبوعي", line,
                  [("نهار", "daytime", 0),
                   ("ليل", "night", 0)])
    out = []
    for r in rows:
        daytime, night = _num(r["نهار"]), _num(r["ليل"])
        if daytime < 0 or night < 0:
            raise SahlError(
                "استهلاك النهار والليل ماينفعش يكون سالباً",
                line)
        out.append({"اسم": r["اسم"], "نهار": _norm(daytime),
                    "ليل": _norm(night),
                    "مجموع": power_day_total(daytime, night),
                    "حصة_نهار": power_day_share(
                        daytime, night),
                    "حالة": power_day_state(daytime, night)})
    return out


def _validate_progress(value, line, label, total_field, done_field,
                       en_total, en_done, default_total, message):
    rows = _named(value, 1, 30, label, line,
                  [(total_field, en_total, default_total),
                   (done_field, en_done, 0)])
    out = []
    for r in rows:
        total = int(_num(r[total_field]))
        done = int(_num(r[done_field]))
        if total <= 0 or done < 0 or done > total:
            raise SahlError(message, line)
        out.append({"اسم": r["اسم"], total_field: total,
                    done_field: done, "باقي": total - done,
                    "نسبة": _percent(done, total)})
    return out


def validate_trip_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_رحلة", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أغراض الرحلة لازم موجب والجاهز بين صفر والعدد")


def validate_storage_shelf(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_رفوف_مخزن", "رفوف", "مرتبة",
        "shelves", "sorted", 6,
        "رفوف المخزن لازم موجبة والمرتبة بين صفر وعددها")


def validate_carpentry(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_أدوات_نجارة", "عدد", "متوفر",
        "count", "available", 10,
        "عدد أدوات النجارة لازم موجب والمتوفر بين صفر والعدد")


def validate_poem(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_حفظ_قصيدة", "أبيات", "حفظت",
        "verses", "memorized", 24,
        "أبيات القصيدة لازم موجبة والمحفوظة بين صفر وعددها")


def validate_home_library(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_مكتبة_منزلية", "كتب", "مرتبة",
        "books", "sorted", 20,
        "كتب المكتبة لازم موجبة والمرتبة بين صفر وعددها")


def validate_picnic(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_عدة_نزهة", "عدد", "جاهز",
        "count", "ready", 8,
        "عدد أغراض النزهة لازم موجب والجاهز بين صفر والعدد")


def validate_aircon_service(value, line=None):
    rows = _named(value, 1, 24, "لوحة_صيانة_مكيفات", line,
                  [("أيام_باقية", "days_left", 90),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 730:
            raise SahlError(
                "أيام صيانة المكيفات لازم -365..730", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_توزيع_أحجام", "file_size_value", "fileSizeValue", 1, 1),
    ("حدث_توزيع_أحجام", "update_file_size", "updateFileSize", 2, 2),
    ("أكبر_حجم_ملف", "file_biggest", "fileBiggest", 1, 1),
    ("قيمة_مخطط_فعلي", "planned_actual_value", "plannedActualValue", 1, 1),
    ("حدث_مخطط_فعلي", "update_planned_actual", "updatePlannedActual", 2, 2),
    ("أكبر_فرق_مخطط", "planned_actual_best", "plannedActualBest", 1, 1),
    ("قيمة_جودة_هواء", "air_quality_value", "airQualityValue", 1, 1),
    ("حدث_جودة_هواء", "update_air_quality", "updateAirQuality", 2, 2),
    ("أعلى_مؤشر_هواء", "air_quality_top", "airQualityTop", 1, 1),
    ("قيمة_استهلاك_كهرباء", "weekly_power_value", "weeklyPowerValue", 1, 1),
    ("حدث_استهلاك_كهرباء", "update_weekly_power", "updateWeeklyPower", 2, 2),
    ("أعلى_استهلاك_يوم", "weekly_peak_day", "weeklyPeakDay", 1, 1),
    ("قيمة_حشوة_بطاقة", "card_padding_value", "cardPaddingValue", 1, 1),
    ("عين_حشوة_بطاقة", "set_card_padding", "setCardPadding", 2, 2),
    ("حشوة_بطاقة_منتقي", "card_padding_of", "cardPaddingOf", 1, 1),
    ("قيمة_سمك_حدود", "border_thickness_value", "borderThicknessValue", 1, 1),
    ("عين_سمك_حدود", "set_border_thickness", "setBorderThickness", 2, 2),
    ("سمك_حدود_منتقي", "border_thickness_of", "borderThicknessOf", 1, 1),
    ("قيمة_مسافة_فقرات", "paragraph_spacing_value", "paragraphSpacingValue", 1, 1),
    ("عين_مسافة_فقرات", "set_paragraph_spacing", "setParagraphSpacing", 2, 2),
    ("مسافة_فقرات_منتقي", "paragraph_spacing_of", "paragraphSpacingOf", 1, 1),
    ("قيمة_أيقونة_شريط", "nav_icon_value", "navIconValue", 1, 1),
    ("عين_أيقونة_شريط", "set_nav_icon", "setMenuIcon", 2, 2),
    ("حجم_أيقونة_شريط_منتقي", "nav_icon_of", "navIconOf", 1, 1),
    ("قيمة_رمز_ورشة", "workshop_code_value", "workshopCodeValue", 1, 1),
    ("عين_رمز_ورشة", "set_workshop_code", "setWorkshopCode", 2, 2),
    ("هل_رمز_ورشة_صحيح", "workshop_code_valid", "workshopCodeValid", 1, 1),
    ("قيمة_وزن_طرد", "parcel_weight_value", "parcelWeightValue", 1, 1),
    ("عين_وزن_طرد", "set_parcel_weight", "setParcelWeight", 2, 2),
    ("وصف_وزن_طرد_حقل", "parcel_label_of", "parcelLabelOf", 1, 1),
    ("قيمة_دروس_خط", "calligraphy_value", "calligraphyValue", 1, 1),
    ("احضر_درس_خط", "attend_calligraphy", "attendCalligraphy", 1, 1),
    ("باقي_دروس_خط_بطاقة", "calligraphy_left_of", "calligraphyLeftOf", 1, 1),
    ("قيمة_حقيبة_رحلة", "trip_bag_value", "tripBagValue", 1, 1),
    ("جهز_غرض_رحلة", "prepare_trip_item", "prepareTripItem", 2, 3),
    ("ناقص_حقيبة_رحلة_لوحة", "trip_bag_missing_of", "tripBagMissingOf", 1, 1),
    ("قيمة_استئجار_قارب", "small_boat_value", "smallBoatValue", 1, 1),
    ("بدل_جاهزية_قارب", "toggle_small_boat_ready", "toggleSmallBoatReady", 1, 1),
    ("إجمالي_قارب_بطاقة", "small_boat_total_of", "smallBoatTotalOf", 1, 1),
    ("قيمة_رفوف_مخزن", "storage_shelf_value", "storageShelfValue", 1, 1),
    ("رتب_رف_مخزن", "sort_storage_shelf", "sortStorageShelf", 2, 3),
    ("باقي_رفوف_لوحة", "storage_shelf_left_of", "storageShelfLeftOf", 1, 1),
    ("قيمة_مسبح_حي", "neighborhood_pool_value", "neighborhoodPoolValue", 1, 1),
    ("استخدم_زيارة_حمام_سباحة", "use_pool_visit", "usePoolVisit", 1, 1),
    ("باقي_زيارات_حمام_بطاقة", "neighborhood_pool_left_of", "neighborhoodPoolLeftOf", 1, 1),
    ("قيمة_أدوات_نجارة", "carpentry_value", "carpentryValue", 1, 1),
    ("وفر_أداة_نجارة", "stock_carpentry_item", "stockCarpentryItem", 2, 3),
    ("ناقص_أدوات_نجارة_لوحة", "carpentry_missing_of", "carpentryMissingOf", 1, 1),
    ("قيمة_حصص_بيلاتس", "pilates_value", "pilatesValue", 1, 1),
    ("احضر_حصة_بيلاتس", "attend_pilates_class", "attendPilatesClass", 1, 1),
    ("باقي_حصص_بيلاتس_بطاقة", "pilates_left_of", "pilatesLeftOf", 1, 1),
    ("قيمة_حفظ_قصيدة", "poem_board_value", "poemBoardValue", 1, 1),
    ("تقدم_بيت_قصيدة", "advance_poem_verse", "advancePoemVerse", 2, 3),
    ("باقي_أبيات_قصيدة_لوحة", "poem_board_left_of", "poemBoardLeftOf", 1, 1),
    ("قيمة_قاعة_ورشة", "workshop_hall_value", "workshopHallValue", 1, 1),
    ("بدل_تأكيد_قاعة_ورشة", "toggle_workshop_hall_confirm", "toggleWorkshopHallConfirm", 1, 1),
    ("باقي_قاعة_بطاقة", "workshop_hall_balance_of", "workshopHallBalanceOf", 1, 1),
    ("قيمة_مكتبة_منزلية", "home_library_value", "homeLibraryValue", 1, 1),
    ("رتب_كتاب_مكتبة", "sort_library_book", "sortLibraryBook", 2, 3),
    ("باقي_مكتبة_لوحة", "home_library_left_of", "homeLibraryLeftOf", 1, 1),
    ("قيمة_رحلة_مركب", "sailboat_trip_value", "sailboatTripValue", 1, 1),
    ("بدل_جاهزية_مركب", "toggle_sailboat_ready", "toggleSailboatReady", 1, 1),
    ("إجمالي_رحلة_مركب_بطاقة", "sailboat_total_of", "sailboatTotalOf", 1, 1),
    ("قيمة_عدة_نزهة", "picnic_value", "picnicValue", 1, 1),
    ("جهز_غرض_نزهة", "prepare_picnic_item", "preparePicnicItem", 2, 3),
    ("ناقص_عدة_نزهة_لوحة", "picnic_missing_of", "picnicMissingOf", 1, 1),
    ("قيمة_استوديو_تسجيل", "studio_value", "studioValue", 1, 1),
    ("بدل_تأكيد_استوديو", "toggle_studio_confirm", "toggleStudioConfirm", 1, 1),
    ("إجمالي_استوديو_بطاقة", "studio_total_of", "studioTotalOf", 1, 1),
    ("قيمة_لوحة_مكيفات", "aircon_service_value", "airconServiceValue", 1, 1),
    ("بدل_تم_صيانة_مكيف", "toggle_aircon_service_done", "toggleAirconServiceDone", 2, 2),
    ("متأخرات_صيانة_مكيفات_لوحة", "aircon_overdue_of", "airconOverdueOf", 1, 1),
    ("إجمالي_أحجام_ملفات", "file_size_total", "fileSizeTotal", 1, 1),
    ("حصة_حجم_ملف", "file_share", "fileShare", 2, 2),
    ("وصف_حجم_ملف", "file_size_label", "fileSizeLabel", 2, 2),
    ("فرق_مخطط_فعلي", "planned_actual_diff", "plannedActualDiff", 2, 2),
    ("نسبة_انحراف_مخطط", "planned_actual_percent", "plannedActualPercent", 2, 2),
    ("اتجاه_انحراف_مخطط", "planned_actual_direction", "plannedActualDirection", 2, 2),
    ("تغير_مؤشر_هواء", "air_gain", "airGain", 2, 2),
    ("مستوى_جودة_هواء", "air_level", "airLevel", 1, 1),
    ("متوسط_مؤشر_هواء", "air_average", "airAverage", 1, 1),
    ("مجموع_كهرباء_يوم", "power_day_total", "powerDayTotal", 2, 2),
    ("حصة_نهار_كهرباء", "power_day_share", "powerDayShare", 2, 2),
    ("حالة_استهلاك_كهرباء", "power_day_state", "powerDayState", 2, 2),
    ("حشوة_بطاقة_قيمة", "card_padding_dp", "cardPaddingDp", 1, 1),
    ("سمك_حدود_قيمة", "border_thickness_dp", "borderThicknessDp", 1, 1),
    ("مسافة_فقرات_قيمة", "paragraph_spacing_dp", "paragraphSpacingDp", 1, 1),
    ("حجم_أيقونة_شريط_قيمة", "nav_icon_dp", "navIconDp", 1, 1),
    ("نظف_رمز_ورشة", "normalize_workshop_code", "normalizeWorkshopCode", 1, 1),
    ("هل_رمز_ورشة_شكلي", "is_valid_workshop_code", "isValidWorkshopCode", 1, 1),
    ("رقم_رمز_ورشة", "workshop_code_number", "workshopCodeNumber", 1, 1),
    ("وصف_وزن_طرد_يدوي", "parcel_label", "parcelLabel", 1, 1),
    ("باقي_عن_حد_طرد", "parcel_left", "parcelLeft", 1, 1),
    ("دروس_خط_باقية", "calligraphy_sessions_left", "calligraphySessionsLeft", 2, 2),
    ("سعر_درس_خط", "calligraphy_session_price", "calligraphySessionPrice", 2, 2),
    ("أغراض_رحلة_ناقصة", "trip_items_missing", "tripItemsMissing", 1, 1),
    ("نسبة_تجهيز_حقيبة_رحلة", "trip_bag_percent", "tripBagPercent", 1, 1),
    ("إجمالي_استئجار_قارب", "small_boat_total", "smallBoatTotal", 3, 3),
    ("نصيب_قارب_استئجار", "small_boat_share", "smallBoatShare", 3, 3),
    ("رفوف_مخزن_باقية", "storage_shelves_left", "storageShelvesLeft", 1, 1),
    ("نسبة_ترتيب_رفوف", "storage_shelf_percent", "storageShelfPercent", 1, 1),
    ("زيارات_حمام_باقية", "pool_left", "poolLeft", 2, 2),
    ("سعر_زيارة_حمام", "pool_price", "poolPrice", 2, 2),
    ("أدوات_نجارة_ناقصة", "carpentry_items_missing", "carpentryItemsMissing", 1, 1),
    ("نسبة_توفر_نجارة", "carpentry_stock_percent", "carpentryStockPercent", 1, 1),
    ("حصص_بيلاتس_باقية", "pilates_classes_left", "pilatesClassesLeft", 2, 2),
    ("سعر_حصة_بيلاتس", "pilates_class_price", "pilatesClassPrice", 2, 2),
    ("أبيات_قصيدة_باقية", "poem_verses_left", "poemVersesLeft", 1, 1),
    ("نسبة_حفظ_قصيدة", "poem_percent", "poemPercent", 1, 1),
    ("إجمالي_قاعة_ورشة", "workshop_hall_total", "workshopHallTotal", 2, 2),
    ("باقي_حساب_قاعة", "workshop_hall_balance", "workshopHallBalance", 3, 3),
    ("كتب_مكتبة_باقية", "home_library_left_count", "homeLibraryLeftCount", 1, 1),
    ("نسبة_ترتيب_مكتبة", "home_library_sorting_percent", "homeLibrarySortingPercent", 1, 1),
    ("إجمالي_رحلة_مركب_وجبات", "sailboat_trip_total", "sailboatTripTotal", 4, 4),
    ("نصيب_راكب_مركب", "sailboat_passenger_share", "sailboatPassengerShare", 4, 4),
    ("أغراض_نزهة_ناقصة", "picnic_items_missing", "picnicItemsMissing", 1, 1),
    ("نسبة_تجهيز_نزهة", "picnic_kit_percent", "picnicKitPercent", 1, 1),
    ("إجمالي_حجز_استوديو", "studio_total", "studioTotal", 3, 3),
    ("نصيب_غرفة_تسجيل", "studio_share", "studioShare", 3, 3),
    ("صيانات_مكيفات_متأخرة", "aircon_services_overdue", "airconServicesOverdue", 1, 1),
    ("أقرب_صيانة_مكيف", "aircon_next_service", "airconNextService", 1, 1),
    ("مكونات_أندرويد_أز", "android_az_components", "androidAzComponents", 0, 0),
]
WAVE_AZ_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_AZ_ARITY[_ar] = (_lo, _hi, f"SahlWaveAZ.{_java}")
    WAVE_AZ_ARITY[_en] = (_lo, _hi, f"SahlWaveAZ.{_java}")

_CONTAINER_SPECS = [
    ("رسم_توزيع_أحجام_ملفات", "file_size_chart", "fileSizeChart"),
    ("رسم_مقارنة_مخطط_فعلي", "planned_actual_chart", "plannedActualChart"),
    ("رسم_جودة_هواء_داخلي", "air_quality_chart", "airQualityChart"),
    ("رسم_استهلاك_كهرباء_أسبوعي", "weekly_power_chart", "weeklyPowerChart"),
    ("منتقي_حشوة_بطاقة", "card_padding_picker", "cardPaddingPicker"),
    ("منتقي_سمك_حدود_بطاقة", "border_thickness_picker", "borderThicknessPicker"),
    ("منتقي_مسافة_فقرات", "paragraph_spacing_picker", "paragraphSpacingPicker"),
    ("منتقي_حجم_أيقونة_شريط_تنقل", "nav_icon_picker", "navIconPicker"),
    ("حقل_رمز_ورشة", "workshop_code_input", "workshopCodeInput"),
    ("حقل_وزن_طرد_يدوي", "manual_parcel_input", "manualParcelInput"),
    ("بطاقة_دروس_خط_عربي", "calligraphy_card", "calligraphyCard"),
    ("لوحة_تجهيز_حقيبة_رحلة", "trip_bag_board", "tripBagBoard"),
    ("بطاقة_استئجار_قارب_صغير", "small_boat_card", "smallBoatCard"),
    ("لوحة_تنظيم_رفوف_مخزن", "storage_shelf_board", "storageShelfBoard"),
    ("بطاقة_اشتراك_مسبح_حي", "neighborhood_pool_card", "neighborhoodPoolCard"),
    ("لوحة_جرد_أدوات_نجارة", "carpentry_tools_board", "carpentryToolsBoard"),
    ("بطاقة_حصص_بيلاتس_هادية", "pilates_classes_card", "pilatesClassesCard"),
    ("لوحة_متابعة_حفظ_قصيدة", "poem_memorize_board", "poemMemorizeBoard"),
    ("بطاقة_تأجير_قاعة_ورشة", "workshop_hall_card", "workshopHallCard"),
    ("لوحة_ترتيب_مكتبة_منزلية", "home_library_board", "homeLibraryBoard"),
    ("بطاقة_رحلة_مركب_شراعي", "sailboat_trip_card", "sailboatTripCard"),
    ("لوحة_تجهيز_عدة_نزهة", "picnic_kit_board", "picnicKitBoard"),
    ("بطاقة_حجز_استوديو_تسجيل", "recording_studio_card", "recordingStudioCard"),
    ("لوحة_صيانة_مكيفات", "aircon_service_board", "airconServiceBoard"),
]
WAVE_AZ_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_AZ_CONTAINER[_ar] = f"SahlWaveAZ.{_java}"
    WAVE_AZ_CONTAINER[_en] = f"SahlWaveAZ.{_java}"
ANDROID_AZ_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_az(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات AZ."""
    list_checks = {
        "رسم_توزيع_أحجام_ملفات": validate_file_size,
        "file_size_chart": validate_file_size,
        "رسم_مقارنة_مخطط_فعلي": validate_planned_actual,
        "planned_actual_chart": validate_planned_actual,
        "رسم_جودة_هواء_داخلي": validate_air,
        "air_quality_chart": validate_air,
        "رسم_استهلاك_كهرباء_أسبوعي": validate_power,
        "weekly_power_chart": validate_power,
        "لوحة_تجهيز_حقيبة_رحلة": validate_trip_bag,
        "trip_bag_board": validate_trip_bag,
        "لوحة_تنظيم_رفوف_مخزن": validate_storage_shelf,
        "storage_shelf_board": validate_storage_shelf,
        "لوحة_جرد_أدوات_نجارة": validate_carpentry,
        "carpentry_tools_board": validate_carpentry,
        "لوحة_متابعة_حفظ_قصيدة": validate_poem,
        "poem_memorize_board": validate_poem,
        "لوحة_ترتيب_مكتبة_منزلية": validate_home_library,
        "home_library_board": validate_home_library,
        "لوحة_تجهيز_عدة_نزهة": validate_picnic,
        "picnic_kit_board": validate_picnic,
        "لوحة_صيانة_مكيفات": validate_aircon_service,
        "aircon_service_board": validate_aircon_service,
    }
    option_checks = {
        "منتقي_حشوة_بطاقة": lambda v: card_padding_dp(v) >= 0,
        "card_padding_picker":
            lambda v: card_padding_dp(v) >= 0,
        "منتقي_سمك_حدود_بطاقة": lambda v: border_thickness_dp(v) >= 0,
        "border_thickness_picker": lambda v: border_thickness_dp(v) >= 0,
        "منتقي_مسافة_فقرات": lambda v: paragraph_spacing_dp(v) >= 0,
        "paragraph_spacing_picker": lambda v: paragraph_spacing_dp(v) >= 0,
        "منتقي_حجم_أيقونة_شريط_تنقل": lambda v: nav_icon_dp(v) >= 0,
        "nav_icon_picker": lambda v: nav_icon_dp(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_دروس_خط_عربي", "calligraphy_card"), 1,
         lambda v: v > 0, "دروس الخط لازم تكون موجبة"),
        (("بطاقة_استئجار_قارب_صغير", "small_boat_card"), 1,
         lambda v: 1 <= v <= 24, "ساعات استئجار القارب لازم 1..24"),
        (("بطاقة_اشتراك_مسبح_حي", "neighborhood_pool_card"), 1,
         lambda v: v > 0, "زيارات مسبح الحي لازم تكون موجبة"),
        (("بطاقة_حصص_بيلاتس_هادية", "pilates_classes_card"), 1,
         lambda v: v > 0, "حصص البيلاتس لازم تكون موجبة"),
        (("بطاقة_تأجير_قاعة_ورشة", "workshop_hall_card"), 1,
         lambda v: 1 <= v <= 20, "مقاعد قاعة الورشة لازم 1..20"),
        (("بطاقة_رحلة_مركب_شراعي", "sailboat_trip_card"), 1,
         lambda v: 1 <= v <= 60, "ركاب رحلة المركب لازم 1..60"),
        (("بطاقة_حجز_استوديو_تسجيل", "recording_studio_card"), 1,
         lambda v: 1 <= v <= 12, "ساعات حجز الاستوديو لازم 1..12"),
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
                if name in ("حقل_رمز_ورشة",
                            "workshop_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_workshop(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_ورشة رمز مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_وزن_طرد_يدوي",
                            "manual_parcel_input") \
                        and len(args) > 1:
                    weight = _literal(args[1])
                    if isinstance(weight, (int, float)) \
                            and not 0 <= weight <= 70:
                        errors.append(SahlError(
                            "وزن الطرد اليدوي لازم 0..70",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_az_builtins(out=None, call_value=None):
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
        h = {"__uiAZ": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiAZ") in kinds:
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
            rows = validator(a[0], line)
            show(f"[{kind}: {len(rows)} عنصراً — الرسم في APK]")
            return handle(kind, value=rows, __cb=cb)

        def value(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            return copy.deepcopy(h["value"])

        def update(a, line):
            arity(a, 2, 2, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            rows = validator(a[1], line)
            h["value"] = rows
            fire(h, copy.deepcopy(rows), line)
            return copy.deepcopy(rows)

        def metric(a, line):
            arity(a, 1, 1, kind, line)
            h = as_handle(a[0], (kind,), kind, line)
            rows = h["value"]
            if metric_mode == "abs":
                best = max(rows,
                           key=lambda r: abs(_num(r[metric_key])))
            elif metric_mode == "min":
                best = min(rows, key=lambda r: _num(r[metric_key]))
            else:
                best = max(rows, key=lambda r: _num(r[metric_key]))
            return copy.deepcopy(best)
        return create, value, update, metric

    (b_files, b_files_value, b_files_update,
     b_files_top) = chart("رسم_توزيع_أحجام_ملفات",
                        validate_file_size, "نسبة")
    (b_planned, b_planned_value, b_planned_update,
     b_planned_top) = chart("رسم_مقارنة_مخطط_فعلي",
                          validate_planned_actual, "فرق")
    (b_air, b_air_quality_value, b_air_update,
     b_air_quality_top) = chart("رسم_جودة_هواء_داخلي",
                         validate_air, "مؤشر")
    (b_power, b_power_value, b_power_update,
     b_power_top) = chart("رسم_استهلاك_كهرباء_أسبوعي",
                           validate_power, "مجموع")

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
     b_grid_set) = option_picker("منتقي_حشوة_بطاقة",
                                   CARD_PADDINGS)
    (b_badge, b_badge_value,
     b_badge_set) = option_picker("منتقي_سمك_حدود_بطاقة",
                                 BORDER_THICKNESSES)
    (b_header, b_header_value,
     b_header_set) = option_picker("منتقي_مسافة_فقرات", PARAGRAPH_SPACINGS)
    (b_reading, b_reading_value,
     b_reading_set) = option_picker("منتقي_حجم_أيقونة_شريط_تنقل",
                                MENU_ICON_SIZES)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_workshop(a, line):
        arity(a, 1, 3, "حقل_رمز_ورشة", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_workshop(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز الورشة لازم بصيغة AB123", line)
        show(f"[حقل_رمز_ورشة: {title} = {value or 'فاضي'}]")
        return handle("حقل_رمز_ورشة", title=title,
                      value=value, __cb=cb)

    def b_workshop_set(a, line):
        arity(a, 2, 2, "عين_رمز_ورشة", line)
        h = as_handle(a[0], ("حقل_رمز_ورشة",),
                      "عين_رمز_ورشة", line)
        raw = _text(a[1])
        value = normalize_workshop(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "رمز الورشة لازم بصيغة AB123", line)
        return set_value(h, "value", value, line)

    def _parse_parcel(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "وزن الطرد لازم رقماً بين 0 و70", line)
        v = _num(value)
        if v < 0 or v > 70:
            raise SahlError(
                "وزن الطرد اليدوي لازم 0..70", line)
        return _norm(v)

    def _parcel_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": parcel_label(v),
                "باقي": parcel_left(v), "مدخلة": True}

    def b_parcel(a, line):
        arity(a, 1, 3, "حقل_وزن_طرد_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_parcel(a[1], line) if len(a) > 1 else None
        show(f"[حقل_وزن_طرد_يدوي: {title} = "
             f"{_parcel_dict(v)['وصف']}]")
        return handle("حقل_وزن_طرد_يدوي", title=title,
                      value=v, __cb=cb)

    def b_parcel_value(a, line):
        arity(a, 1, 1, "قيمة_وزن_طرد", line)
        h = as_handle(a[0], ("حقل_وزن_طرد_يدوي",),
                      "قيمة_وزن_طرد", line)
        return _parcel_dict(h["value"])

    def b_parcel_set(a, line):
        arity(a, 2, 2, "عين_وزن_طرد", line)
        h = as_handle(a[0], ("حقل_وزن_طرد_يدوي",),
                      "عين_وزن_طرد", line)
        v = _parse_parcel(a[1], line)
        if h["value"] != v:
            h["value"] = v
            fire(h, _parcel_dict(v), line)
        return _parcel_dict(v)

    # ---------- لوحات ----------
    def board(kind, validator, metric_fn):
        def create(a, line):
            arity(a, 1, 2, kind, line)
            a, cb = split_cb(a)
            if not a:
                raise SahlError(f"{kind} محتاجة عناصر", line)
            rows = validator(a[0], line)
            show(f"[{kind}: {len(rows)} عنصراً — العرض في APK]")
            return handle(kind, value=rows, __cb=cb)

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
        "لوحة_تجهيز_حقيبة_رحلة", validate_trip_bag, trip_missing)
    (b_shelf, b_shelf_value, b_shelf_metric) = board(
        "لوحة_تنظيم_رفوف_مخزن", validate_storage_shelf, shelf_left)
    (b_carpentry, b_carpentry_value, b_carpentry_metric) = board(
        "لوحة_جرد_أدوات_نجارة", validate_carpentry, carpentry_missing)
    (b_poem, b_poem_value, b_poem_metric) = board(
        "لوحة_متابعة_حفظ_قصيدة", validate_poem, poem_left)
    (b_homelib, b_home_library_value, b_homelib_metric) = board(
        "لوحة_ترتيب_مكتبة_منزلية", validate_home_library, home_library_left)
    (b_picnic, b_picnic_value, b_picnic_metric) = board(
        "لوحة_تجهيز_عدة_نزهة", validate_picnic, picnic_missing)
    (b_aircon, b_aircon_value, b_aircon_metric) = board(
        "لوحة_صيانة_مكيفات", validate_aircon_service,
        aircon_overdue)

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
        if kind == "بطاقة_دروس_خط_عربي":
            need(_num(s["دروس"]) > 0,
                 "دروس الخط لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["دروس"]),
                 "دروس الخط المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دروس الخط ماينفعش سالباً")
        elif kind == "بطاقة_استئجار_قارب_صغير":
            need(1 <= _num(s["ساعات"]) <= 24,
                 "ساعات استئجار القارب لازم 1..24")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["قوارب"]) > 0,
                 "سعر ساعة القارب وعدد القوارب لازم موجبين")
        elif kind == "بطاقة_اشتراك_مسبح_حي":
            need(_num(s["زيارات"]) > 0,
                 "زيارات مسبح الحي لازم تكون موجبة")
            need(0 <= _num(s["استخدم"]) <= _num(s["زيارات"]),
                 "زيارات مسبح الحي المستخدمة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر اشتراك مسبح الحي ماينفعش سالباً")
        elif kind == "بطاقة_حصص_بيلاتس_هادية":
            need(_num(s["حصص"]) > 0,
                 "حصص البيلاتس لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص البيلاتس المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر حصص البيلاتس ماينفعش سالباً")
        elif kind == "بطاقة_تأجير_قاعة_ورشة":
            need(1 <= _num(s["مقاعد"]) <= 20,
                 "مقاعد قاعة الورشة لازم 1..20")
            need(_num(s["سعر_مقعد"]) >= 0,
                 "سعر مقعد قاعة الورشة ماينفعش سالباً")
            need(0 <= _num(s["عربون"])
                 <= workshop_hall_total(s["مقاعد"], s["سعر_مقعد"]),
                 "عربون قاعة الورشة لازم بين صفر والإجمالي")
        elif kind == "بطاقة_رحلة_مركب_شراعي":
            need(1 <= _num(s["ركاب"]) <= 60,
                 "ركاب رحلة المركب لازم 1..60")
            need(_num(s["سعر_راكب"]) >= 0
                 and _num(s["وجبات"]) >= 0
                 and _num(s["سعر_وجبة"]) >= 0,
                 "أسعار رحلة المركب ووجباتها ماينفعش سالبة")
        elif kind == "بطاقة_حجز_استوديو_تسجيل":
            need(1 <= _num(s["ساعات"]) <= 12,
                 "ساعات حجز الاستوديو لازم 1..12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["غرف"]) > 0,
                 "سعر ساعة الاستوديو وعدد الغرف لازم موجبين")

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

    (b_calligraphy, b_calligraphy_value, b_calligraphy_act,
     b_calligraphy_metric) = card(
        "بطاقة_دروس_خط_عربي",
        ["دروس", "حضر", "سعر"], [10, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "دروس": int(_num(s["دروس"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": calligraphy_left(s["دروس"], s["حضر"]),
                   "سعر_درس": calligraphy_price(s["سعر"],
                                              s["دروس"]),
                   "نسبة": _percent(s["حضر"], s["دروس"])},
        lambda s: calligraphy_left(s["دروس"], s["حضر"]),
        increment_field("حضر", "دروس"), False)
    (b_boat, b_boat_value, b_boat_act,
     b_boat_metric) = card(
        "بطاقة_استئجار_قارب_صغير",
        ["ساعات", "سعر_ساعة", "قوارب", "جاهز"], [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "قوارب": int(_num(s["قوارب"])),
                   "إجمالي": boat_total(
                       s["ساعات"], s["سعر_ساعة"], s["قوارب"]),
                   "نصيب_قارب": boat_share(
                       s["ساعات"], s["سعر_ساعة"], s["قوارب"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: boat_total(s["ساعات"], s["سعر_ساعة"],
                             s["قوارب"]),
        toggle_field("جاهز"), True)
    (b_pool, b_pool_value, b_pool_act,
     b_pool_metric) = card(
        "بطاقة_اشتراك_مسبح_حي",
        ["زيارات", "استخدم", "سعر"], [24, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "زيارات": int(_num(s["زيارات"])),
                   "استخدم": int(_num(s["استخدم"])),
                   "باقية": pool_left(s["زيارات"],
                                          s["استخدم"]),
                   "سعر_الزيارة": pool_price(s["سعر"],
                                               s["زيارات"]),
                   "نسبة": _percent(s["استخدم"], s["زيارات"])},
        lambda s: pool_left(s["زيارات"], s["استخدم"]),
        increment_field("استخدم", "زيارات"), False)
    (b_pilates, b_pilates_value, b_pilates_act,
     b_pilates_metric) = card(
        "بطاقة_حصص_بيلاتس_هادية",
        ["حصص", "حضر", "سعر"], [20, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": pilates_left(s["حصص"], s["حضر"]),
                   "سعر_حصة_بيلاتس": pilates_price(s["سعر"],
                                              s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: pilates_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_hallcard, b_hallcard_value, b_hallcard_act,
     b_hallcard_metric) = card(
        "بطاقة_تأجير_قاعة_ورشة",
        ["مقاعد", "سعر_مقعد", "عربون", "مؤكد"], [4, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "مقاعد": int(_num(s["مقاعد"])),
                   "إجمالي": workshop_hall_total(
                       s["مقاعد"], s["سعر_مقعد"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": workshop_hall_balance(
                       s["مقاعد"], s["سعر_مقعد"], s["عربون"]),
                   "نسبة_عربون": _percent(
                       s["عربون"],
                       workshop_hall_total(s["مقاعد"],
                                        s["سعر_مقعد"])),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: workshop_hall_balance(s["مقاعد"],
                                     s["سعر_مقعد"],
                                     s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_sailboat, b_sailboat_value, b_sailboat_act,
     b_sailboat_metric) = card(
        "بطاقة_رحلة_مركب_شراعي",
        ["ركاب", "سعر_راكب", "وجبات", "سعر_وجبة", "جاهز"],
        [4, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ركاب": int(_num(s["ركاب"])),
                   "وجبات": int(_num(s["وجبات"])),
                   "إجمالي": sailboat_total(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "نصيب_راكب": sailboat_share(
                       s["ركاب"], s["سعر_راكب"], s["وجبات"],
                       s["سعر_وجبة"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: sailboat_total(s["ركاب"], s["سعر_راكب"],
                              s["وجبات"], s["سعر_وجبة"]),
        toggle_field("جاهز"), True)
    (b_studio, b_studio_value, b_studio_act,
     b_studio_metric) = card(
        "بطاقة_حجز_استوديو_تسجيل",
        ["ساعات", "سعر_ساعة", "غرف", "مؤكد"],
        [2, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": int(_num(s["ساعات"])),
                   "غرف": int(_num(s["غرف"])),
                   "إجمالي": studio_total(
                       s["ساعات"], s["سعر_ساعة"], s["غرف"]),
                   "نصيب_غرفة": studio_share(
                       s["ساعات"], s["سعر_ساعة"], s["غرف"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: studio_total(s["ساعات"], s["سعر_ساعة"],
                               s["غرف"]),
        toggle_field("مؤكد"), True)

    builtins = {}
    containers = [
        (b_files, "رسم_توزيع_أحجام_ملفات"),
        (b_planned, "رسم_مقارنة_مخطط_فعلي"),
        (b_air, "رسم_جودة_هواء_داخلي"),
        (b_power, "رسم_استهلاك_كهرباء_أسبوعي"),
        (b_grid, "منتقي_حشوة_بطاقة"),
        (b_badge, "منتقي_سمك_حدود_بطاقة"),
        (b_header, "منتقي_مسافة_فقرات"),
        (b_reading, "منتقي_حجم_أيقونة_شريط_تنقل"),
        (b_workshop, "حقل_رمز_ورشة"),
        (b_parcel, "حقل_وزن_طرد_يدوي"),
        (b_calligraphy, "بطاقة_دروس_خط_عربي"),
        (b_tripbag, "لوحة_تجهيز_حقيبة_رحلة"),
        (b_boat, "بطاقة_استئجار_قارب_صغير"),
        (b_shelf, "لوحة_تنظيم_رفوف_مخزن"),
        (b_pool, "بطاقة_اشتراك_مسبح_حي"),
        (b_carpentry, "لوحة_جرد_أدوات_نجارة"),
        (b_pilates, "بطاقة_حصص_بيلاتس_هادية"),
        (b_poem, "لوحة_متابعة_حفظ_قصيدة"),
        (b_hallcard, "بطاقة_تأجير_قاعة_ورشة"),
        (b_homelib, "لوحة_ترتيب_مكتبة_منزلية"),
        (b_sailboat, "بطاقة_رحلة_مركب_شراعي"),
        (b_picnic, "لوحة_تجهيز_عدة_نزهة"),
        (b_studio, "بطاقة_حجز_استوديو_تسجيل"),
        (b_aircon, "لوحة_صيانة_مكيفات"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_توزيع_أحجام": b_files_value,
        "حدث_توزيع_أحجام": b_files_update,
        "أكبر_حجم_ملف": b_files_top,
        "قيمة_مخطط_فعلي": b_planned_value,
        "حدث_مخطط_فعلي": b_planned_update,
        "أكبر_فرق_مخطط": b_planned_top,
        "قيمة_جودة_هواء": b_air_quality_value,
        "حدث_جودة_هواء": b_air_update,
        "أعلى_مؤشر_هواء": b_air_quality_top,
        "قيمة_استهلاك_كهرباء": b_power_value,
        "حدث_استهلاك_كهرباء": b_power_update,
        "أعلى_استهلاك_يوم": b_power_top,
        "قيمة_حشوة_بطاقة": b_grid_value,
        "عين_حشوة_بطاقة": b_grid_set,
        "حشوة_بطاقة_منتقي": derived(b_grid_value,
                                     card_padding_dp),
        "قيمة_سمك_حدود": b_badge_value,
        "عين_سمك_حدود": b_badge_set,
        "سمك_حدود_منتقي": derived(b_badge_value, border_thickness_dp),
        "قيمة_مسافة_فقرات": b_header_value,
        "عين_مسافة_فقرات": b_header_set,
        "مسافة_فقرات_منتقي": derived(b_header_value, paragraph_spacing_dp),
        "قيمة_أيقونة_شريط": b_reading_value,
        "عين_أيقونة_شريط": b_reading_set,
        "حجم_أيقونة_شريط_منتقي": derived(b_reading_value, nav_icon_dp),
        "قيمة_رمز_ورشة": lambda a, line: as_handle(
            a[0], ("حقل_رمز_ورشة",), "قيمة_رمز_ورشة",
            line)["value"] if not arity(a, 1, 1, "قيمة_رمز_ورشة",
                                        line) else None,
        "عين_رمز_ورشة": b_workshop_set,
        "هل_رمز_ورشة_صحيح": lambda a, line: is_valid_workshop(
            as_handle(a[0], ("حقل_رمز_ورشة",),
                      "هل_رمز_ورشة_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_رمز_ورشة_صحيح", line) else None,
        "قيمة_وزن_طرد": b_parcel_value,
        "عين_وزن_طرد": b_parcel_set,
        "وصف_وزن_طرد_حقل": lambda a, line:
            b_parcel_value(a, line)["وصف"],
        "قيمة_دروس_خط": b_calligraphy_value,
        "احضر_درس_خط": b_calligraphy_act,
        "باقي_دروس_خط_بطاقة": b_calligraphy_metric,
        "قيمة_حقيبة_رحلة": b_tripbag_value,
        "جهز_غرض_رحلة": add_amount(
            "لوحة_تجهيز_حقيبة_رحلة", validate_trip_bag,
            "جاهز", "عدد", "جهز_غرض_رحلة"),
        "ناقص_حقيبة_رحلة_لوحة": b_tripbag_metric,
        "قيمة_استئجار_قارب": b_boat_value,
        "بدل_جاهزية_قارب": b_boat_act,
        "إجمالي_قارب_بطاقة": b_boat_metric,
        "قيمة_رفوف_مخزن": b_shelf_value,
        "رتب_رف_مخزن": add_amount(
            "لوحة_تنظيم_رفوف_مخزن", validate_storage_shelf,
            "مرتبة", "رفوف", "رتب_رف_مخزن"),
        "باقي_رفوف_لوحة": b_shelf_metric,
        "قيمة_مسبح_حي": b_pool_value,
        "استخدم_زيارة_حمام_سباحة": b_pool_act,
        "باقي_زيارات_حمام_بطاقة": b_pool_metric,
        "قيمة_أدوات_نجارة": b_carpentry_value,
        "وفر_أداة_نجارة": add_amount(
            "لوحة_جرد_أدوات_نجارة", validate_carpentry,
            "متوفر", "عدد", "وفر_أداة_نجارة"),
        "ناقص_أدوات_نجارة_لوحة": b_carpentry_metric,
        "قيمة_حصص_بيلاتس": b_pilates_value,
        "احضر_حصة_بيلاتس": b_pilates_act,
        "باقي_حصص_بيلاتس_بطاقة": b_pilates_metric,
        "قيمة_حفظ_قصيدة": b_poem_value,
        "تقدم_بيت_قصيدة": add_amount(
            "لوحة_متابعة_حفظ_قصيدة", validate_poem,
            "حفظت", "أبيات", "تقدم_بيت_قصيدة"),
        "باقي_أبيات_قصيدة_لوحة": b_poem_metric,
        "قيمة_قاعة_ورشة": b_hallcard_value,
        "بدل_تأكيد_قاعة_ورشة": b_hallcard_act,
        "باقي_قاعة_بطاقة": b_hallcard_metric,
        "قيمة_مكتبة_منزلية": b_home_library_value,
        "رتب_كتاب_مكتبة": add_amount(
            "لوحة_ترتيب_مكتبة_منزلية", validate_home_library,
            "مرتبة", "كتب", "رتب_كتاب_مكتبة"),
        "باقي_مكتبة_لوحة": b_homelib_metric,
        "قيمة_رحلة_مركب": b_sailboat_value,
        "بدل_جاهزية_مركب": b_sailboat_act,
        "إجمالي_رحلة_مركب_بطاقة": b_sailboat_metric,
        "قيمة_عدة_نزهة": b_picnic_value,
        "جهز_غرض_نزهة": add_amount(
            "لوحة_تجهيز_عدة_نزهة", validate_picnic,
            "جاهز", "عدد", "جهز_غرض_نزهة"),
        "ناقص_عدة_نزهة_لوحة": b_picnic_metric,
        "قيمة_استوديو_تسجيل": b_studio_value,
        "بدل_تأكيد_استوديو": b_studio_act,
        "إجمالي_استوديو_بطاقة": b_studio_metric,
        "قيمة_لوحة_مكيفات": b_aircon_value,
        "بدل_تم_صيانة_مكيف": toggle_done(
            "لوحة_صيانة_مكيفات", validate_aircon_service, True),
        "متأخرات_صيانة_مكيفات_لوحة": b_aircon_metric,
    }
    builtins.update(helpers)

    pure_fns = [
        ("إجمالي_أحجام_ملفات", file_size_total, 1),
        ("حصة_حجم_ملف", file_share, 2),
        ("وصف_حجم_ملف", file_size_label, 2),
        ("فرق_مخطط_فعلي", planned_actual_diff, 2),
        ("نسبة_انحراف_مخطط", planned_actual_percent, 2),
        ("اتجاه_انحراف_مخطط", planned_actual_direction, 2),
        ("تغير_مؤشر_هواء", air_gain, 2),
        ("مستوى_جودة_هواء", air_level, 1),
        ("متوسط_مؤشر_هواء", air_average, 1),
        ("مجموع_كهرباء_يوم", power_day_total, 2),
        ("حصة_نهار_كهرباء", power_day_share, 2),
        ("حالة_استهلاك_كهرباء", power_day_state, 2),
        ("حشوة_بطاقة_قيمة", card_padding_dp, 1),
        ("سمك_حدود_قيمة", border_thickness_dp, 1),
        ("مسافة_فقرات_قيمة", paragraph_spacing_dp, 1),
        ("حجم_أيقونة_شريط_قيمة", nav_icon_dp, 1),
        ("نظف_رمز_ورشة", normalize_workshop, 1),
        ("هل_رمز_ورشة_شكلي", is_valid_workshop, 1),
        ("رقم_رمز_ورشة", workshop_number, 1),
        ("وصف_وزن_طرد_يدوي", parcel_label, 1),
        ("باقي_عن_حد_طرد", parcel_left, 1),
        ("دروس_خط_باقية", calligraphy_left, 2),
        ("سعر_درس_خط", calligraphy_price, 2),
        ("أغراض_رحلة_ناقصة", trip_missing, 1),
        ("نسبة_تجهيز_حقيبة_رحلة", trip_percent, 1),
        ("إجمالي_استئجار_قارب", boat_total, 3),
        ("نصيب_قارب_استئجار", boat_share, 3),
        ("رفوف_مخزن_باقية", shelf_left, 1),
        ("نسبة_ترتيب_رفوف", shelf_percent, 1),
        ("زيارات_حمام_باقية", pool_left, 2),
        ("سعر_زيارة_حمام", pool_price, 2),
        ("أدوات_نجارة_ناقصة", carpentry_missing, 1),
        ("نسبة_توفر_نجارة", carpentry_percent, 1),
        ("حصص_بيلاتس_باقية", pilates_left, 2),
        ("سعر_حصة_بيلاتس", pilates_price, 2),
        ("أبيات_قصيدة_باقية", poem_left, 1),
        ("نسبة_حفظ_قصيدة", poem_percent, 1),
        ("إجمالي_قاعة_ورشة", workshop_hall_total, 2),
        ("باقي_حساب_قاعة", workshop_hall_balance, 3),
        ("كتب_مكتبة_باقية", home_library_left, 1),
        ("نسبة_ترتيب_مكتبة", home_library_percent, 1),
        ("إجمالي_رحلة_مركب_وجبات", sailboat_total, 4),
        ("نصيب_راكب_مركب", sailboat_share, 4),
        ("أغراض_نزهة_ناقصة", picnic_missing, 1),
        ("نسبة_تجهيز_نزهة", picnic_percent, 1),
        ("إجمالي_حجز_استوديو", studio_total, 3),
        ("نصيب_غرفة_تسجيل", studio_share, 3),
        ("صيانات_مكيفات_متأخرة", aircon_overdue, 1),
        ("أقرب_صيانة_مكيف", aircon_next, 1),
        ("مكونات_أندرويد_أز",
         lambda: list(ANDROID_AZ_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
