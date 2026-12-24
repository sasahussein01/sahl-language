"""موجة AQ — أندرويد وتصميم: نقاط مقارنة زوجية وأعمدة
أفقية مرتبة وأشرطة نسبية مكدسة وهدف فعلي مدرج (Canvas)،
منتقيات ارتفاع شريط علوي وعرض قائمة جانبية وحجم زر عائم
ونسبة صورة بطاقة، حقلا كود خصم شكلي وحرارة غرفة يدوي،
وبطاقات ولوحات زجاجية (معرض كتاب/تنظيف مكتب/علاج
طبيعي/فحص سيارة/غرفة فندق/ملفات دراسية/دورة رسم/جرد
ورشة/دراجة هوائية/حقيبة أدوات رسم/طاولة مطعم/دروس
قيادة/نادي شطرنج/صور عائلية). نفس الدلالات في
runtime/com/sahl/runtime/SahlWaveAQ.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وردود من بيانات معطاة، مش حجز
فندق ولا مطعم ولا موعد علاج ولا معرض ولا دورة ولا نادي
حقيقي، وموعد العلاج الطبيعي مش نصيحة طبية. المنتقيات
قيم معلنة تطبقها على مكوناتك، وكود الخصم تنسيق شكلي مش
تحقق من متجر ولا نسبة خصم، ووصف حرارة الغرفة من رقم
مدخل يدوياً مش قياس حساس ولا تشخيص. الزجاج تدرج شفاف
بلمعة وحدود، والضبابية الخلفية الحقيقية في زجاج_سائل
(موجة 13) على API 31+. لم يتم اختبار هذه الموجة على
هاتف Galaxy A72 الحقيقي؛ الإثبات بناء APK واختبارات
مفسر وتطابق Java على JVM فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_AQ_ARITY", "WAVE_AQ_CONTAINER", "check_wave_aq",
           "make_wave_aq_builtins", "paired_diff",
           "paired_percent", "paired_direction", "ranked_share",
           "ranked_to_max", "ranked_total", "stacked_share",
           "stacked_total", "stacked_dominant", "target_percent",
           "target_left", "target_state", "top_bar_dp",
           "side_drawer_dp", "fab_size_dp", "image_ratio_percent",
           "normalize_discount", "is_valid_discount",
           "temperature_label", "temperature_diff",
           "book_fair_total", "book_fair_visitors", "desk_done",
           "desk_percent", "physio_balance",
           "physio_deposit_percent", "car_overdue", "car_next",
           "hotel_total", "hotel_guest_share", "study_files_left",
           "study_files_percent", "drawing_left", "drawing_price",
           "workshop_missing", "workshop_percent", "bike_total",
           "bike_share", "art_missing", "art_percent",
           "table_minimum", "table_balance", "driving_left",
           "driving_percent", "chess_left", "chess_price",
           "photos_left", "photos_percent", "validate_paired",
           "validate_ranked", "validate_stacked",
           "validate_target", "validate_desk", "validate_car",
           "validate_study_files", "validate_workshop",
           "validate_art_bag", "validate_driving",
           "validate_photos", "ANDROID_AQ_COMPONENTS",
           "TOP_BAR_HEIGHTS", "SIDE_DRAWER_WIDTHS", "FAB_SIZES",
           "IMAGE_RATIOS"]

TOP_BAR_HEIGHTS = [("مدمج", 52), ("متوازن", 60),
                   ("مريح", 68), ("واسع", 76)]
SIDE_DRAWER_WIDTHS = [("ضيقة", 240), ("متوازنة", 280),
                      ("واسعة", 320), ("فسيحة", 360)]
FAB_SIZES = [("صغير", 48), ("متوازن", 56),
             ("كبير", 64), ("ضخم", 72)]
IMAGE_RATIOS = [("مربعة", 100), ("كلاسيكية", 133),
                ("عريضة", 150), ("سينمائية", 178)]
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


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def paired_diff(start, end):
    return _round2(_num(end) - _num(start))


def paired_percent(start, end):
    """نسبة تغير النهاية عن البداية؛ صفر لو البداية صفر."""
    if _num(start) <= 0:
        return 0
    return _round1((_num(end) - _num(start)) / _num(start) * 100)


def paired_direction(start, end):
    if _num(end) > _num(start):
        return "صعود"
    if _num(end) < _num(start):
        return "هبوط"
    return "ثبات"


def ranked_share(value, total):
    return _percent(value, total)


def ranked_to_max(value, maximum):
    return _percent(value, maximum)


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


def ranked_total(items):
    rows = _named_rows(items, [("قيمة", "value", 0)])
    return _round2(sum(max(0.0, _num(r["قيمة"])) for r in rows))


def stacked_share(value, total):
    return _percent(value, total)


def stacked_total(first, second, third):
    return _round2(max(0.0, _num(first)) + max(0.0, _num(second))
                   + max(0.0, _num(third)))


def stacked_dominant(first, second, third):
    values = [max(0.0, _num(first)), max(0.0, _num(second)),
              max(0.0, _num(third))]
    return ("أول", "ثاني", "ثالث")[values.index(max(values))]


def target_percent(actual, target):
    """نسبة الإنجاز؛ ممكن تعدي 100 لو الفعلي أكبر من الهدف."""
    if _num(target) <= 0:
        return 0
    return _round1(max(0.0, _num(actual)) / _num(target) * 100)


def target_left(actual, target):
    return _round2(max(0.0, _num(target) - _num(actual)))


def target_state(actual, target):
    pct = target_percent(actual, target)
    if pct >= 100:
        return "وصل"
    if pct >= 80:
        return "قريب"
    return "لسه"


def top_bar_dp(name):
    return _table(TOP_BAR_HEIGHTS, name)


def side_drawer_dp(name):
    return _table(SIDE_DRAWER_WIDTHS, name)


def fab_size_dp(name):
    return _table(FAB_SIZES, name)


def image_ratio_percent(name):
    return _table(IMAGE_RATIOS, name)


def normalize_discount(value):
    """كود خصم شكلي SALE-2026؛ مش تحقق من متجر ولا نسبة."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s_]+", "", text)
    m = re.fullmatch(r"([A-Z]{3,8})-?(\d{2,4})", text)
    if not m:
        return ""
    return m.group(1) + "-" + m.group(2)


def is_valid_discount(value):
    return normalize_discount(value) != ""


def temperature_label(celsius):
    """وصف حرارة غرفة مدخلة يدوياً؛ مش حساس ولا تشخيص."""
    v = _num(celsius)
    if v < -10 or v > 50:
        return "غير محسوبة"
    if v < 16:
        return "باردة جداً"
    if v < 20:
        return "باردة"
    if v <= 26:
        return "مريحة"
    if v <= 30:
        return "دافئة"
    return "حارة"


def temperature_diff(celsius):
    """الفرق عن منتصف النطاق المريح المعلن (23°)."""
    return _round1(_num(celsius) - 23)


def book_fair_total(adults, children, adult_price, child_price):
    return _round2(max(0, int(_num(adults)))
                   * max(0.0, _num(adult_price))
                   + max(0, int(_num(children)))
                   * max(0.0, _num(child_price)))


def book_fair_visitors(adults, children):
    return max(0, int(_num(adults))) + max(0, int(_num(children)))


def desk_done(items):
    rows = _named_rows(items, [("دقائق", "minutes", 0),
                               ("تم", "done", False)])
    return _norm(sum(max(0.0, _num(r["دقائق"])) for r in rows
                     if r["تم"]))


def desk_percent(items):
    rows = _named_rows(items, [("دقائق", "minutes", 0)])
    total = sum(max(0.0, _num(r["دقائق"])) for r in rows)
    return _percent(desk_done(items), total)


def physio_balance(price, deposit):
    return _round2(max(0.0, _num(price) - _num(deposit)))


def physio_deposit_percent(deposit, price):
    return _percent(deposit, price)


def car_overdue(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 0),
                               ("تم", "done", False)])
    return sum(1 for r in rows
               if _num(r["أيام_باقية"]) < 0 and not r["تم"])


def car_next(items):
    rows = _named_rows(items, [("أيام_باقية", "days_left", 0),
                               ("تم", "done", False)])
    pending = [int(_num(r["أيام_باقية"])) for r in rows
               if not r["تم"]]
    return min(pending) if pending else 0


def hotel_total(nights, price_per_night):
    return _round2(max(0, int(_num(nights)))
                   * max(0.0, _num(price_per_night)))


def hotel_guest_share(nights, price_per_night, guests):
    if int(_num(guests)) <= 0:
        return 0
    return _round2(hotel_total(nights, price_per_night)
                   / int(_num(guests)))


def _left_percent(items, total_field, done_field, en_total, en_done):
    rows = _named_rows(items, [(total_field, en_total, 0),
                               (done_field, en_done, 0)])
    total = sum(max(0, int(_num(r[total_field]))) for r in rows)
    done = sum(max(0, int(_num(r[done_field]))) for r in rows)
    return total, done


def study_files_left(items):
    total, done = _left_percent(items, "ملفات", "مصنفة",
                                "files", "classified")
    return max(0, total - done)


def study_files_percent(items):
    total, done = _left_percent(items, "ملفات", "مصنفة",
                                "files", "classified")
    return _percent(done, total)


def drawing_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def drawing_price(total_price, total_sessions):
    if int(_num(total_sessions)) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price))
                   / int(_num(total_sessions)))


def workshop_missing(items):
    total, done = _left_percent(items, "عدد", "سليم",
                                "count", "sound")
    return max(0, total - done)


def workshop_percent(items):
    total, done = _left_percent(items, "عدد", "سليم",
                                "count", "sound")
    return _percent(done, total)


def bike_total(hours, price_per_hour, bikes):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour))
                   * max(0, int(_num(bikes))))


def bike_share(hours, price_per_hour, bikes):
    if int(_num(bikes)) <= 0:
        return 0
    return _round2(bike_total(hours, price_per_hour, bikes)
                   / int(_num(bikes)))


def art_missing(items):
    total, done = _left_percent(items, "عدد", "جاهز",
                                "count", "ready")
    return max(0, total - done)


def art_percent(items):
    total, done = _left_percent(items, "عدد", "جاهز",
                                "count", "ready")
    return _percent(done, total)


def table_minimum(people, minimum_per_person):
    return _round2(max(0, int(_num(people)))
                   * max(0.0, _num(minimum_per_person)))


def table_balance(people, minimum_per_person, deposit):
    return _round2(max(0.0, table_minimum(people,
                                          minimum_per_person)
                       - _num(deposit)))


def driving_left(items):
    total, done = _left_percent(items, "حصص", "حضر",
                                "lessons", "attended")
    return max(0, total - done)


def driving_percent(items):
    total, done = _left_percent(items, "حصص", "حضر",
                                "lessons", "attended")
    return _percent(done, total)


def chess_left(total, attended):
    return max(0, int(_num(total)) - int(_num(attended)))


def chess_price(total_price, total_meetings):
    if int(_num(total_meetings)) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price))
                   / int(_num(total_meetings)))


def photos_left(items):
    total, done = _left_percent(items, "صور", "مرتبة",
                                "photos", "sorted")
    return max(0, total - done)


def photos_percent(items):
    total, done = _left_percent(items, "صور", "مرتبة",
                                "photos", "sorted")
    return _percent(done, total)


# ---------------- تحقق مدخلات المكونات ----------------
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


def validate_paired(value, line=None):
    rows = _named(value, 2, 8, "رسم_نقاط_مقارنة_زوجية", line,
                  [("بداية", "start", 0), ("نهاية", "end", 0)])
    out = []
    for r in rows:
        start, end = _num(r["بداية"]), _num(r["نهاية"])
        if start < 0 or end < 0:
            raise SahlError(
                "قيم النقاط الزوجية ماينفعش تكون سالبة", line)
        if start == 0 and end == 0:
            raise SahlError(
                "عنصر النقاط الزوجية لازم قيمة موجبة على الأقل",
                line)
        out.append({"اسم": r["اسم"], "بداية": _norm(start),
                    "نهاية": _norm(end),
                    "فرق": paired_diff(start, end),
                    "نسبة": paired_percent(start, end),
                    "اتجاه": paired_direction(start, end)})
    return out


def validate_ranked(value, line=None):
    rows = _named(value, 2, 12, "رسم_أعمدة_أفقية_مرتبة", line,
                  [("قيمة", "value", 0)])
    for r in rows:
        if _num(r["قيمة"]) < 0:
            raise SahlError(
                "قيمة العمود المرتب ماينفعش تكون سالبة", line)
    total = sum(_num(r["قيمة"]) for r in rows)
    if total <= 0:
        raise SahlError(
            "مجموع الأعمدة المرتبة لازم يكون موجباً", line)
    maximum = max(_num(r["قيمة"]) for r in rows)
    ordered = sorted(rows, key=lambda r: -_num(r["قيمة"]))
    return [{"اسم": r["اسم"], "قيمة": _norm(_num(r["قيمة"])),
             "رتبة": i + 1,
             "حصة": ranked_share(r["قيمة"], total),
             "نسبة_للأكبر": ranked_to_max(r["قيمة"], maximum)}
            for i, r in enumerate(ordered)]


def validate_stacked(value, line=None):
    rows = _named(value, 2, 8, "رسم_أشرطة_نسبية_مكدسة", line,
                  [("أول", "first", 0), ("ثاني", "second", 0),
                   ("ثالث", "third", 0)])
    out = []
    for r in rows:
        vals = [_num(r["أول"]), _num(r["ثاني"]), _num(r["ثالث"])]
        if any(v < 0 for v in vals):
            raise SahlError(
                "قيم الشريط النسبي ماينفعش تكون سالبة", line)
        total = sum(vals)
        if total <= 0:
            raise SahlError(
                "مجموع الشريط النسبي لازم يكون موجباً", line)
        out.append({"اسم": r["اسم"], "أول": _norm(vals[0]),
                    "ثاني": _norm(vals[1]),
                    "ثالث": _norm(vals[2]),
                    "مجموع": stacked_total(*vals),
                    "حصة_أول": stacked_share(vals[0], total),
                    "حصة_ثاني": stacked_share(vals[1], total),
                    "حصة_ثالث": stacked_share(vals[2], total),
                    "مهيمن": stacked_dominant(*vals),
                    "هيمنة": stacked_share(max(vals), total)})
    return out


def validate_target(value, line=None):
    rows = _named(value, 1, 8, "رسم_هدف_فعلي_مدرج", line,
                  [("فعلي", "actual", 0), ("هدف", "target", 100)])
    out = []
    for r in rows:
        actual, target = _num(r["فعلي"]), _num(r["هدف"])
        if target <= 0:
            raise SahlError(
                "هدف الرسم المدرج لازم يكون موجباً", line)
        if actual < 0:
            raise SahlError(
                "الفعلي في رسم الهدف ماينفعش يكون سالباً", line)
        out.append({"اسم": r["اسم"], "فعلي": _norm(actual),
                    "هدف": _norm(target),
                    "نسبة": target_percent(actual, target),
                    "باقي": target_left(actual, target),
                    "حالة": target_state(actual, target),
                    "تجاوز": _round2(max(0.0, actual - target))})
    return out


def validate_desk(value, line=None):
    rows = _named(value, 1, 24, "لوحة_تنظيف_مكتب_أسبوعي", line,
                  [("دقائق", "minutes", 10), ("تم", "done", False)])
    out = []
    for r in rows:
        minutes = _num(r["دقائق"])
        if minutes <= 0 or minutes > 90:
            raise SahlError(
                "دقائق مهمة تنظيف المكتب لازم 1..90", line)
        out.append({"اسم": r["اسم"], "دقائق": _norm(minutes),
                    "تم": bool(r["تم"])})
    return out


def validate_car(value, line=None):
    rows = _named(value, 1, 20, "لوحة_فحص_سيارة_شهري", line,
                  [("أيام_باقية", "days_left", 30),
                   ("تم", "done", False)])
    out = []
    for r in rows:
        days = int(_num(r["أيام_باقية"]))
        if days < -365 or days > 365:
            raise SahlError(
                "أيام فحص السيارة لازم -365..365", line)
        done = bool(r["تم"])
        out.append({"اسم": r["اسم"], "أيام_باقية": days,
                    "تم": done, "متأخر": days < 0 and not done})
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


def validate_study_files(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تنظيم_ملفات_دراسية", "ملفات", "مصنفة",
        "files", "classified", 20,
        "ملفات المجموعة لازم موجبة والمصنفة بين صفر وعددها")


def validate_workshop(value, line=None):
    return _validate_progress(
        value, line, "لوحة_جرد_أدوات_ورشة", "عدد", "سليم",
        "count", "sound", 10,
        "عدد أدوات الورشة لازم موجب والسليم بين صفر والعدد")


def validate_art_bag(value, line=None):
    return _validate_progress(
        value, line, "لوحة_تجهيز_حقيبة_أدوات_رسم", "عدد", "جاهز",
        "count", "ready", 5,
        "عدد أدوات الرسم لازم موجب والجاهز بين صفر والعدد")


def validate_driving(value, line=None):
    return _validate_progress(
        value, line, "لوحة_متابعة_دروس_قيادة", "حصص", "حضر",
        "lessons", "attended", 10,
        "حصص القيادة لازم موجبة والمحضورة بين صفر وعددها")


def validate_photos(value, line=None):
    return _validate_progress(
        value, line, "لوحة_ترتيب_صور_عائلية", "صور", "مرتبة",
        "photos", "sorted", 50,
        "صور المجموعة لازم موجبة والمرتبة بين صفر وعددها")


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_نقاط_زوجية", "paired_dots_value", "pairedDotsValue", 1, 1),
    ("حدث_نقاط_زوجية", "update_paired_dots", "updatePairedDots", 2, 2),
    ("أوسع_نقاط_زوجية", "paired_dots_widest", "pairedDotsWidest", 1, 1),
    ("قيمة_أعمدة_مرتبة", "ranked_bars_value", "rankedBarsValue", 1, 1),
    ("حدث_أعمدة_مرتبة", "update_ranked_bars", "updateRankedBars", 2, 2),
    ("أعلى_عمود_مرتب", "ranked_bars_top", "rankedBarsTop", 1, 1),
    ("قيمة_أشرطة_نسبية", "stacked_bars_value", "stackedBarsValue", 1, 1),
    ("حدث_أشرطة_نسبية", "update_stacked_bars", "updateStackedBars", 2, 2),
    ("أكبر_شريط_نسبي", "stacked_bars_top", "stackedBarsTop", 1, 1),
    ("قيمة_هدف_فعلي", "target_actual_value", "targetActualValue", 1, 1),
    ("حدث_هدف_فعلي", "update_target_actual", "updateTargetActual", 2, 2),
    ("أقرب_هدف_فعلي", "target_actual_closest", "targetActualClosest", 1, 1),
    ("قيمة_ارتفاع_شريط", "top_bar_value", "topBarValue", 1, 1),
    ("عين_ارتفاع_شريط", "set_top_bar", "setTopBar", 2, 2),
    ("ارتفاع_شريط_منتقي", "top_bar_dp_of", "topBarDpOf", 1, 1),
    ("قيمة_عرض_قائمة_جانبية", "side_drawer_value", "sideDrawerValue", 1, 1),
    ("عين_عرض_قائمة_جانبية", "set_side_drawer", "setSideDrawer", 2, 2),
    ("عرض_قائمة_جانبية_منتقي", "side_drawer_dp_of", "sideDrawerDpOf", 1, 1),
    ("قيمة_حجم_زر_عائم", "fab_size_value", "fabSizeValue", 1, 1),
    ("عين_حجم_زر_عائم", "set_fab_size", "setFabSize", 2, 2),
    ("حجم_زر_عائم_منتقي", "fab_size_dp_of", "fabSizeDpOf", 1, 1),
    ("قيمة_نسبة_صورة", "image_ratio_value", "imageRatioValue", 1, 1),
    ("عين_نسبة_صورة", "set_image_ratio", "setImageRatio", 2, 2),
    ("نسبة_صورة_منتقي", "image_ratio_of", "imageRatioOf", 1, 1),
    ("قيمة_كود_خصم", "discount_code_value", "discountCodeValue", 1, 1),
    ("عين_كود_خصم", "set_discount_code", "setDiscountCode", 2, 2),
    ("هل_كود_خصم_صحيح", "discount_code_valid", "discountCodeValid", 1, 1),
    ("قيمة_حرارة_غرفة", "room_temperature_value", "roomTemperatureValue", 1, 1),
    ("عين_حرارة_غرفة", "set_room_temperature", "setRoomTemperature", 2, 2),
    ("وصف_حرارة_غرفة_حقل", "room_temperature_label_of", "roomTemperatureLabelOf", 1, 1),
    ("قيمة_تذكرة_معرض", "book_fair_value", "bookFairValue", 1, 1),
    ("بدل_جاهزية_معرض", "toggle_book_fair_ready", "toggleBookFairReady", 1, 1),
    ("إجمالي_معرض_بطاقة", "book_fair_total_of", "bookFairTotalOf", 1, 1),
    ("قيمة_تنظيف_مكتب", "desk_cleaning_value", "deskCleaningValue", 1, 1),
    ("بدل_تم_تنظيف_مكتب", "toggle_desk_cleaning_done", "toggleDeskCleaningDone", 2, 2),
    ("دقائق_تنظيف_مكتب_لوحة", "desk_cleaning_minutes_of", "deskCleaningMinutesOf", 1, 1),
    ("قيمة_موعد_علاج", "physiotherapy_value", "physiotherapyValue", 1, 1),
    ("بدل_تأكيد_علاج", "toggle_physiotherapy_confirm", "togglePhysiotherapyConfirm", 1, 1),
    ("باقي_علاج_بطاقة", "physiotherapy_balance_of", "physiotherapyBalanceOf", 1, 1),
    ("قيمة_فحص_سيارة", "car_check_value", "carCheckValue", 1, 1),
    ("بدل_تم_فحص_سيارة", "toggle_car_check_done", "toggleCarCheckDone", 2, 2),
    ("متأخرات_فحص_سيارة_لوحة", "car_overdue_of", "carOverdueOf", 1, 1),
    ("قيمة_غرفة_فندق", "hotel_room_value", "hotelRoomValue", 1, 1),
    ("بدل_تأكيد_فندق", "toggle_hotel_confirm", "toggleHotelConfirm", 1, 1),
    ("إجمالي_فندق_بطاقة", "hotel_total_of", "hotelTotalOf", 1, 1),
    ("قيمة_ملفات_دراسية", "study_files_value", "studyFilesValue", 1, 1),
    ("صنف_ملف_دراسي", "classify_study_file", "classifyStudyFile", 2, 3),
    ("باقي_ملفات_دراسية_لوحة", "study_files_left_of", "studyFilesLeftOf", 1, 1),
    ("قيمة_دورة_رسم", "drawing_course_value", "drawingCourseValue", 1, 1),
    ("احضر_حصة_رسم", "attend_drawing_session", "attendDrawingSession", 1, 1),
    ("باقي_حصص_رسم_بطاقة", "drawing_left_of", "drawingLeftOf", 1, 1),
    ("قيمة_جرد_ورشة", "workshop_value", "workshopValue", 1, 1),
    ("زود_أدوات_سليمة", "add_sound_tools", "addSoundTools", 2, 3),
    ("ناقص_أدوات_ورشة_لوحة", "workshop_missing_of", "workshopMissingOf", 1, 1),
    ("قيمة_دراجة_هوائية", "bike_value", "bikeValue", 1, 1),
    ("بدل_جاهزية_دراجة", "toggle_bike_ready", "toggleBikeReady", 1, 1),
    ("إجمالي_دراجة_بطاقة", "bike_total_of", "bikeTotalOf", 1, 1),
    ("قيمة_حقيبة_أدوات_رسم", "art_bag_value", "artBagValue", 1, 1),
    ("جهز_أداة_رسم", "prepare_art_tool", "prepareArtTool", 2, 3),
    ("ناقص_أدوات_رسم_لوحة", "art_missing_of", "artMissingOf", 1, 1),
    ("قيمة_طاولة_مطعم", "restaurant_table_value", "restaurantTableValue", 1, 1),
    ("بدل_تأكيد_طاولة", "toggle_table_confirm", "toggleTableConfirm", 1, 1),
    ("باقي_طاولة_مطعم_بطاقة", "table_balance_of", "tableBalanceOf", 1, 1),
    ("قيمة_دروس_قيادة", "driving_lessons_value", "drivingLessonsValue", 1, 1),
    ("احضر_حصة_قيادة", "attend_driving_lesson", "attendDrivingLesson", 2, 3),
    ("باقي_حصص_قيادة_لوحة", "driving_left_of", "drivingLeftOf", 1, 1),
    ("قيمة_نادي_شطرنج", "chess_club_value", "chessClubValue", 1, 1),
    ("احضر_لقاء_شطرنج", "attend_chess_meeting", "attendChessMeeting", 1, 1),
    ("لقاءات_شطرنج_بطاقة", "chess_left_of", "chessLeftOf", 1, 1),
    ("قيمة_صور_عائلية", "family_photos_value", "familyPhotosValue", 1, 1),
    ("رتب_صور_عائلية", "sort_family_photos", "sortFamilyPhotos", 2, 3),
    ("باقي_صور_عائلية_لوحة", "photos_left_of", "photosLeftOf", 1, 1),
    ("فرق_نقاط_زوجية", "paired_dots_diff", "pairedDotsDiff", 2, 2),
    ("نسبة_نقاط_زوجية", "paired_dots_percent", "pairedDotsPercent", 2, 2),
    ("اتجاه_نقاط_زوجية", "paired_dots_direction", "pairedDotsDirection", 2, 2),
    ("حصة_عمود_مرتب", "ranked_bar_share", "rankedBarShare", 2, 2),
    ("نسبة_لأكبر_مرتب", "ranked_to_max_percent", "rankedToMaxPercent", 2, 2),
    ("مجموع_أعمدة_مرتبة", "ranked_bars_total", "rankedBarsTotal", 1, 1),
    ("حصة_شريط_نسبي", "stacked_bar_share", "stackedBarShare", 2, 2),
    ("مجموع_شريط_نسبي", "stacked_bar_total", "stackedBarTotal", 3, 3),
    ("مهيمن_شريط_نسبي", "stacked_bar_dominant", "stackedBarDominant", 3, 3),
    ("نسبة_هدف_فعلي", "target_actual_percent", "targetActualPercent", 2, 2),
    ("باقي_هدف_فعلي", "target_actual_left", "targetActualLeft", 2, 2),
    ("حالة_هدف_فعلي", "target_actual_state", "targetActualState", 2, 2),
    ("ارتفاع_شريط_علوي_قيمة", "top_bar_height_dp", "topBarHeightDp", 1, 1),
    ("عرض_قائمة_جانبية_قيمة", "side_drawer_width_dp", "sideDrawerWidthDp", 1, 1),
    ("حجم_زر_عائم_قيمة", "fab_size_dp", "fabSizeDp", 1, 1),
    ("نسبة_صورة_بطاقة_قيمة", "image_ratio_percent", "imageRatioPercent", 1, 1),
    ("نظف_كود_خصم_شكلي", "normalize_discount_code", "normalizeDiscountCode", 1, 1),
    ("هل_كود_خصم_شكلي", "is_valid_discount_code", "isValidDiscountCode", 1, 1),
    ("وصف_حرارة_غرفة_يدوي", "room_temperature_label", "roomTemperatureLabel", 1, 1),
    ("فرق_حرارة_عن_مريح", "temperature_diff", "temperatureDiff", 1, 1),
    ("إجمالي_تذاكر_معرض_كتاب", "book_fair_total", "bookFairTotal", 4, 4),
    ("عدد_زوار_معرض_كتاب", "book_fair_visitors", "bookFairVisitors", 2, 2),
    ("دقائق_تنظيف_مكتب_منجزة", "desk_cleaning_done", "deskCleaningDone", 1, 1),
    ("نسبة_تنظيف_مكتب", "desk_cleaning_percent", "deskCleaningPercent", 1, 1),
    ("باقي_حساب_علاج_طبيعي", "physiotherapy_balance", "physiotherapyBalance", 2, 2),
    ("نسبة_عربون_علاج_طبيعي", "physiotherapy_deposit_percent", "physiotherapyDepositPercent", 2, 2),
    ("فحوص_سيارة_متأخرة", "car_checks_overdue", "carChecksOverdue", 1, 1),
    ("أقرب_فحص_سيارة", "car_next_check", "carNextCheck", 1, 1),
    ("إجمالي_غرفة_فندق", "hotel_room_total", "hotelRoomTotal", 2, 2),
    ("نصيب_ضيف_فندق", "hotel_guest_share", "hotelGuestShare", 3, 3),
    ("ملفات_دراسية_باقية", "study_files_left", "studyFilesLeft", 1, 1),
    ("نسبة_تصنيف_ملفات", "study_files_percent", "studyFilesPercent", 1, 1),
    ("حصص_رسم_باقية", "drawing_sessions_left", "drawingSessionsLeft", 2, 2),
    ("سعر_حصة_رسم", "drawing_session_price", "drawingSessionPrice", 2, 2),
    ("أدوات_ورشة_ناقصة", "workshop_tools_missing", "workshopToolsMissing", 1, 1),
    ("نسبة_أدوات_سليمة", "workshop_sound_percent", "workshopSoundPercent", 1, 1),
    ("إجمالي_تأجير_دراجة", "bike_rental_total", "bikeRentalTotal", 3, 3),
    ("نصيب_راكب_دراجة", "bike_rider_share", "bikeRiderShare", 3, 3),
    ("أدوات_رسم_ناقصة", "art_tools_missing", "artToolsMissing", 1, 1),
    ("نسبة_تجهيز_أدوات_رسم", "art_tools_percent", "artToolsPercent", 1, 1),
    ("حد_أدنى_طاولة_مطعم", "restaurant_table_minimum", "restaurantTableMinimum", 2, 2),
    ("باقي_حد_طاولة_مطعم", "restaurant_table_balance", "restaurantTableBalance", 3, 3),
    ("حصص_قيادة_باقية", "driving_lessons_left", "drivingLessonsLeft", 1, 1),
    ("نسبة_حصص_قيادة", "driving_lessons_percent", "drivingLessonsPercent", 1, 1),
    ("لقاءات_شطرنج_باقية", "chess_meetings_left", "chessMeetingsLeft", 2, 2),
    ("سعر_لقاء_شطرنج", "chess_meeting_price", "chessMeetingPrice", 2, 2),
    ("صور_عائلية_باقية", "family_photos_left", "familyPhotosLeft", 1, 1),
    ("نسبة_ترتيب_صور", "family_photos_percent", "familyPhotosPercent", 1, 1),
    ("مكونات_أندرويد_أق", "android_aq_components", "androidAqComponents", 0, 0),
]
WAVE_AQ_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_AQ_ARITY[_ar] = (_lo, _hi, f"SahlWaveAQ.{_java}")
    WAVE_AQ_ARITY[_en] = (_lo, _hi, f"SahlWaveAQ.{_java}")

_CONTAINER_SPECS = [
    ("رسم_نقاط_مقارنة_زوجية", "paired_comparison_dots", "pairedComparisonDots"),
    ("رسم_أعمدة_أفقية_مرتبة", "ranked_horizontal_bars", "rankedHorizontalBars"),
    ("رسم_أشرطة_نسبية_مكدسة", "stacked_percent_bars", "stackedPercentBars"),
    ("رسم_هدف_فعلي_مدرج", "graded_target_actual", "gradedTargetActual"),
    ("منتقي_ارتفاع_شريط_علوي", "top_bar_height_picker", "topBarHeightPicker"),
    ("منتقي_عرض_قائمة_جانبية", "side_drawer_width_picker", "sideDrawerWidthPicker"),
    ("منتقي_حجم_زر_عائم", "fab_size_picker", "fabSizePicker"),
    ("منتقي_نسبة_صورة_بطاقة", "image_ratio_picker", "imageRatioPicker"),
    ("حقل_كود_خصم_شكلي", "formal_discount_code_input", "formalDiscountCodeInput"),
    ("حقل_حرارة_غرفة_يدوي", "manual_room_temperature_input", "manualRoomTemperatureInput"),
    ("بطاقة_تذكرة_معرض_كتاب", "book_fair_ticket_card", "bookFairTicketCard"),
    ("لوحة_تنظيف_مكتب_أسبوعي", "weekly_desk_cleaning_board", "weeklyDeskCleaningBoard"),
    ("بطاقة_موعد_علاج_طبيعي", "physiotherapy_appointment_card", "physiotherapyAppointmentCard"),
    ("لوحة_فحص_سيارة_شهري", "monthly_car_check_board", "monthlyCarCheckBoard"),
    ("بطاقة_حجز_غرفة_فندق", "hotel_room_card", "hotelRoomCard"),
    ("لوحة_تنظيم_ملفات_دراسية", "study_files_board", "studyFilesBoard"),
    ("بطاقة_اشتراك_دورة_رسم", "drawing_course_card", "drawingCourseCard"),
    ("لوحة_جرد_أدوات_ورشة", "workshop_inventory_board", "workshopInventoryBoard"),
    ("بطاقة_تأجير_دراجة_هوائية", "bike_rental_card", "bikeRentalCard"),
    ("لوحة_تجهيز_حقيبة_أدوات_رسم", "art_tools_bag_board", "artToolsBagBoard"),
    ("بطاقة_حجز_طاولة_مطعم", "restaurant_table_card", "restaurantTableCard"),
    ("لوحة_متابعة_دروس_قيادة", "driving_lessons_board", "drivingLessonsBoard"),
    ("بطاقة_اشتراك_نادي_شطرنج", "chess_club_card", "chessClubCard"),
    ("لوحة_ترتيب_صور_عائلية", "family_photos_board", "familyPhotosBoard"),
]
WAVE_AQ_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_AQ_CONTAINER[_ar] = f"SahlWaveAQ.{_java}"
    WAVE_AQ_CONTAINER[_en] = f"SahlWaveAQ.{_java}"
ANDROID_AQ_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_aq(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات AQ."""
    list_checks = {
        "رسم_نقاط_مقارنة_زوجية": validate_paired,
        "paired_comparison_dots": validate_paired,
        "رسم_أعمدة_أفقية_مرتبة": validate_ranked,
        "ranked_horizontal_bars": validate_ranked,
        "رسم_أشرطة_نسبية_مكدسة": validate_stacked,
        "stacked_percent_bars": validate_stacked,
        "رسم_هدف_فعلي_مدرج": validate_target,
        "graded_target_actual": validate_target,
        "لوحة_تنظيف_مكتب_أسبوعي": validate_desk,
        "weekly_desk_cleaning_board": validate_desk,
        "لوحة_فحص_سيارة_شهري": validate_car,
        "monthly_car_check_board": validate_car,
        "لوحة_تنظيم_ملفات_دراسية": validate_study_files,
        "study_files_board": validate_study_files,
        "لوحة_جرد_أدوات_ورشة": validate_workshop,
        "workshop_inventory_board": validate_workshop,
        "لوحة_تجهيز_حقيبة_أدوات_رسم": validate_art_bag,
        "art_tools_bag_board": validate_art_bag,
        "لوحة_متابعة_دروس_قيادة": validate_driving,
        "driving_lessons_board": validate_driving,
        "لوحة_ترتيب_صور_عائلية": validate_photos,
        "family_photos_board": validate_photos,
    }
    option_checks = {
        "منتقي_ارتفاع_شريط_علوي": lambda v: top_bar_dp(v) >= 0,
        "top_bar_height_picker": lambda v: top_bar_dp(v) >= 0,
        "منتقي_عرض_قائمة_جانبية": lambda v: side_drawer_dp(v) >= 0,
        "side_drawer_width_picker": lambda v: side_drawer_dp(v) >= 0,
        "منتقي_حجم_زر_عائم": lambda v: fab_size_dp(v) >= 0,
        "fab_size_picker": lambda v: fab_size_dp(v) >= 0,
        "منتقي_نسبة_صورة_بطاقة":
            lambda v: image_ratio_percent(v) >= 0,
        "image_ratio_picker": lambda v: image_ratio_percent(v) >= 0,
    }
    numeric_checks = [
        (("بطاقة_موعد_علاج_طبيعي",
          "physiotherapy_appointment_card"), 3,
         lambda v: 10 <= v <= 180,
         "مدة جلسة العلاج الطبيعي لازم 10..180 دقيقة"),
        (("بطاقة_حجز_غرفة_فندق", "hotel_room_card"), 1,
         lambda v: 1 <= v <= 60, "ليالي غرفة الفندق لازم 1..60"),
        (("بطاقة_حجز_غرفة_فندق", "hotel_room_card"), 3,
         lambda v: 1 <= v <= 20, "ضيوف غرفة الفندق لازم 1..20"),
        (("بطاقة_اشتراك_دورة_رسم", "drawing_course_card"), 1,
         lambda v: v > 0, "حصص دورة الرسم لازم تكون موجبة"),
        (("بطاقة_تأجير_دراجة_هوائية", "bike_rental_card"), 1,
         lambda v: 0 < v <= 12,
         "ساعات تأجير الدراجة لازم أكبر من صفر ولحد 12"),
        (("بطاقة_حجز_طاولة_مطعم", "restaurant_table_card"), 1,
         lambda v: 1 <= v <= 30, "أفراد طاولة المطعم لازم 1..30"),
        (("بطاقة_اشتراك_نادي_شطرنج", "chess_club_card"), 1,
         lambda v: v > 0, "لقاءات نادي الشطرنج لازم تكون موجبة"),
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
                if name in ("حقل_كود_خصم_شكلي",
                            "formal_discount_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_discount(lit):
                        errors.append(SahlError(
                            f"حقل_كود_خصم_شكلي كود مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_حرارة_غرفة_يدوي",
                            "manual_room_temperature_input") \
                        and len(args) > 1:
                    temp = _literal(args[1])
                    if isinstance(temp, (int, float)) \
                            and not -10 <= temp <= 50:
                        errors.append(SahlError(
                            "حرارة الغرفة اليدوية لازم -10..50",
                            node[3]))
                for names, index, ok, message in numeric_checks:
                    if name in names and len(args) > index:
                        lit = _literal(args[index])
                        if isinstance(lit, (int, float)) \
                                and not ok(lit):
                            errors.append(SahlError(message, node[3]))


def make_wave_aq_builtins(out=None, call_value=None):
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
        h = {"__uiAQ": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiAQ") in kinds:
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
    def chart(kind, validator, metric_key, metric_abs=False):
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
            if metric_abs:
                best = max(rows,
                           key=lambda r: abs(_num(r[metric_key])))
            else:
                best = max(rows, key=lambda r: _num(r[metric_key]))
            return copy.deepcopy(best)
        return create, value, update, metric

    (b_paired, b_paired_value, b_paired_update,
     b_paired_top) = chart("رسم_نقاط_مقارنة_زوجية",
                           validate_paired, "فرق", True)
    (b_ranked, b_ranked_value, b_ranked_update,
     b_ranked_top) = chart("رسم_أعمدة_أفقية_مرتبة",
                           validate_ranked, "قيمة")
    (b_stacked, b_stacked_value, b_stacked_update,
     b_stacked_top) = chart("رسم_أشرطة_نسبية_مكدسة",
                            validate_stacked, "مجموع")
    (b_target, b_target_value, b_target_update,
     b_target_top) = chart("رسم_هدف_فعلي_مدرج",
                           validate_target, "نسبة")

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

    (b_topbar, b_topbar_value,
     b_topbar_set) = option_picker("منتقي_ارتفاع_شريط_علوي",
                                   TOP_BAR_HEIGHTS)
    (b_drawer, b_drawer_value,
     b_drawer_set) = option_picker("منتقي_عرض_قائمة_جانبية",
                                   SIDE_DRAWER_WIDTHS)
    (b_fab, b_fab_value,
     b_fab_set) = option_picker("منتقي_حجم_زر_عائم", FAB_SIZES)
    (b_ratio, b_ratio_value,
     b_ratio_set) = option_picker("منتقي_نسبة_صورة_بطاقة",
                                  IMAGE_RATIOS)

    def derived(getter, fn):
        def run(a, line):
            return fn(getter(a, line))
        return run

    # ---------- حقول ----------
    def b_discount(a, line):
        arity(a, 1, 3, "حقل_كود_خصم_شكلي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        raw = _text(a[1]) if len(a) > 1 and a[1] else ""
        value = normalize_discount(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "كود الخصم لازم بصيغة SALE-2026", line)
        show(f"[حقل_كود_خصم_شكلي: {title} = {value or 'فاضي'}]")
        return handle("حقل_كود_خصم_شكلي", title=title,
                      value=value, __cb=cb)

    def b_discount_set(a, line):
        arity(a, 2, 2, "عين_كود_خصم", line)
        h = as_handle(a[0], ("حقل_كود_خصم_شكلي",),
                      "عين_كود_خصم", line)
        raw = _text(a[1])
        value = normalize_discount(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                "كود الخصم لازم بصيغة SALE-2026", line)
        return set_value(h, "value", value, line)

    def _parse_temperature(value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"-?\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                "حرارة الغرفة لازم رقماً بين -10 و50", line)
        v = _num(value)
        if v < -10 or v > 50:
            raise SahlError(
                "حرارة الغرفة اليدوية لازم -10..50", line)
        return _norm(v)

    def _temperature_dict(v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "فرق": None, "مدخلة": False}
        return {"قيمة": v, "وصف": temperature_label(v),
                "فرق": temperature_diff(v), "مدخلة": True}

    def b_temperature(a, line):
        arity(a, 1, 3, "حقل_حرارة_غرفة_يدوي", line)
        a, cb = split_cb(a)
        title = _text(a[0])
        v = _parse_temperature(a[1], line) if len(a) > 1 else None
        show(f"[حقل_حرارة_غرفة_يدوي: {title} = "
             f"{_temperature_dict(v)['وصف']}]")
        return handle("حقل_حرارة_غرفة_يدوي", title=title,
                      value=v, __cb=cb)

    def b_temperature_value(a, line):
        arity(a, 1, 1, "قيمة_حرارة_غرفة", line)
        h = as_handle(a[0], ("حقل_حرارة_غرفة_يدوي",),
                      "قيمة_حرارة_غرفة", line)
        return _temperature_dict(h["value"])

    def b_temperature_set(a, line):
        arity(a, 2, 2, "عين_حرارة_غرفة", line)
        h = as_handle(a[0], ("حقل_حرارة_غرفة_يدوي",),
                      "عين_حرارة_غرفة", line)
        v = _parse_temperature(a[1], line)
        if h["value"] != v:
            h["value"] = v
            fire(h, _temperature_dict(v), line)
        return _temperature_dict(v)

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

    (b_desk, b_desk_value, b_desk_metric) = board(
        "لوحة_تنظيف_مكتب_أسبوعي", validate_desk, desk_done)
    (b_car, b_car_value, b_car_metric) = board(
        "لوحة_فحص_سيارة_شهري", validate_car, car_overdue)
    (b_files, b_files_value, b_files_metric) = board(
        "لوحة_تنظيم_ملفات_دراسية", validate_study_files,
        study_files_left)
    (b_workshop, b_workshop_value, b_workshop_metric) = board(
        "لوحة_جرد_أدوات_ورشة", validate_workshop,
        workshop_missing)
    (b_art, b_art_value, b_art_metric) = board(
        "لوحة_تجهيز_حقيبة_أدوات_رسم", validate_art_bag,
        art_missing)
    (b_driving, b_driving_value, b_driving_metric) = board(
        "لوحة_متابعة_دروس_قيادة", validate_driving, driving_left)
    (b_photos, b_photos_value, b_photos_metric) = board(
        "لوحة_ترتيب_صور_عائلية", validate_photos, photos_left)

    # ---------- بطاقات ----------
    def card(kind, fields, defaults, value_fn, metric_fn,
             action, fire_bool):
        """fields: أسماء الحقول بعد العنوان (رقمية/نصية/منطقية)."""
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
        if kind == "بطاقة_تذكرة_معرض_كتاب":
            need(_num(s["كبار"]) >= 0 and _num(s["أطفال"]) >= 0
                 and _num(s["كبار"]) + _num(s["أطفال"]) > 0,
                 "تذاكر معرض الكتاب لازم زائر واحد على الأقل")
            need(_num(s["سعر_كبير"]) >= 0
                 and _num(s["سعر_طفل"]) >= 0,
                 "أسعار تذاكر معرض الكتاب ماينفعش سالبة")
        elif kind == "بطاقة_موعد_علاج_طبيعي":
            need(10 <= _num(s["دقائق"]) <= 180,
                 "مدة جلسة العلاج الطبيعي لازم 10..180 دقيقة")
            need(_num(s["سعر"]) >= 0
                 and 0 <= _num(s["عربون"]) <= _num(s["سعر"]),
                 "عربون العلاج الطبيعي لازم بين صفر والسعر")
        elif kind == "بطاقة_حجز_غرفة_فندق":
            need(1 <= _num(s["ليالي"]) <= 60,
                 "ليالي غرفة الفندق لازم 1..60")
            need(_num(s["سعر_ليلة"]) >= 0,
                 "سعر ليلة الفندق ماينفعش سالباً")
            need(1 <= _num(s["ضيوف"]) <= 20,
                 "ضيوف غرفة الفندق لازم 1..20")
        elif kind == "بطاقة_اشتراك_دورة_رسم":
            need(_num(s["حصص"]) > 0,
                 "حصص دورة الرسم لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
                 "حصص دورة الرسم المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر دورة الرسم ماينفعش سالباً")
        elif kind == "بطاقة_تأجير_دراجة_هوائية":
            need(0 < _num(s["ساعات"]) <= 12,
                 "ساعات تأجير الدراجة لازم أكبر من صفر ولحد 12")
            need(_num(s["سعر_ساعة"]) >= 0
                 and _num(s["دراجات"]) > 0,
                 "سعر ساعة الدراجة وعددها لازم موجبين")
        elif kind == "بطاقة_حجز_طاولة_مطعم":
            need(1 <= _num(s["أفراد"]) <= 30,
                 "أفراد طاولة المطعم لازم 1..30")
            need(_num(s["حد_أدنى_للفرد"]) >= 0
                 and _num(s["عربون"]) >= 0,
                 "حد طاولة المطعم وعربونها ماينفعش سالبين")
        elif kind == "بطاقة_اشتراك_نادي_شطرنج":
            need(_num(s["لقاءات"]) > 0,
                 "لقاءات نادي الشطرنج لازم تكون موجبة")
            need(0 <= _num(s["حضر"]) <= _num(s["لقاءات"]),
                 "لقاءات نادي الشطرنج المحضورة لازم بين صفر والكل")
            need(_num(s["سعر"]) >= 0,
                 "سعر نادي الشطرنج ماينفعش سالباً")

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

    (b_fair, b_fair_value, b_fair_act, b_fair_metric) = card(
        "بطاقة_تذكرة_معرض_كتاب",
        ["كبار", "أطفال", "سعر_كبير", "سعر_طفل", "جاهز"],
        [1, 0, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "كبار": int(_num(s["كبار"])),
                   "أطفال": int(_num(s["أطفال"])),
                   "زوار": book_fair_visitors(s["كبار"],
                                              s["أطفال"]),
                   "إجمالي": book_fair_total(
                       s["كبار"], s["أطفال"], s["سعر_كبير"],
                       s["سعر_طفل"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: book_fair_total(
            s["كبار"], s["أطفال"], s["سعر_كبير"], s["سعر_طفل"]),
        toggle_field("جاهز"), True)
    (b_physio, b_physio_value, b_physio_act,
     b_physio_metric) = card(
        "بطاقة_موعد_علاج_طبيعي",
        ["خدمة", "سعر", "دقائق", "عربون", "مؤكد"],
        ["جلسة متابعة", 0, 45, 0, False],
        lambda s: {"عنوان": s["عنوان"], "خدمة": _text(s["خدمة"]),
                   "سعر": _norm(_num(s["سعر"])),
                   "دقائق": int(_num(s["دقائق"])),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": physio_balance(s["سعر"], s["عربون"]),
                   "نسبة_عربون": physio_deposit_percent(
                       s["عربون"], s["سعر"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: physio_balance(s["سعر"], s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_hotel, b_hotel_value, b_hotel_act, b_hotel_metric) = card(
        "بطاقة_حجز_غرفة_فندق",
        ["ليالي", "سعر_ليلة", "ضيوف", "مؤكد"], [1, 0, 2, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ليالي": int(_num(s["ليالي"])),
                   "ضيوف": int(_num(s["ضيوف"])),
                   "إجمالي": hotel_total(s["ليالي"],
                                         s["سعر_ليلة"]),
                   "نصيب_ضيف": hotel_guest_share(
                       s["ليالي"], s["سعر_ليلة"], s["ضيوف"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: hotel_total(s["ليالي"], s["سعر_ليلة"]),
        toggle_field("مؤكد"), True)
    (b_drawing, b_drawing_value, b_drawing_act,
     b_drawing_metric) = card(
        "بطاقة_اشتراك_دورة_رسم",
        ["حصص", "حضر", "سعر"], [12, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "حصص": int(_num(s["حصص"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": drawing_left(s["حصص"], s["حضر"]),
                   "سعر_حصة": drawing_price(s["سعر"], s["حصص"]),
                   "نسبة": _percent(s["حضر"], s["حصص"])},
        lambda s: drawing_left(s["حصص"], s["حضر"]),
        increment_field("حضر", "حصص"), False)
    (b_bike, b_bike_value, b_bike_act, b_bike_metric) = card(
        "بطاقة_تأجير_دراجة_هوائية",
        ["ساعات", "سعر_ساعة", "دراجات", "جاهز"], [1, 0, 1, False],
        lambda s: {"عنوان": s["عنوان"],
                   "ساعات": _norm(_num(s["ساعات"])),
                   "دراجات": int(_num(s["دراجات"])),
                   "إجمالي": bike_total(s["ساعات"],
                                        s["سعر_ساعة"],
                                        s["دراجات"]),
                   "نصيب_دراجة": bike_share(s["ساعات"],
                                             s["سعر_ساعة"],
                                             s["دراجات"]),
                   "جاهز": bool(s.get("جاهز"))},
        lambda s: bike_total(s["ساعات"], s["سعر_ساعة"],
                             s["دراجات"]),
        toggle_field("جاهز"), True)
    (b_table, b_table_value, b_table_act, b_table_metric) = card(
        "بطاقة_حجز_طاولة_مطعم",
        ["أفراد", "حد_أدنى_للفرد", "عربون", "مؤكد"],
        [2, 0, 0, False],
        lambda s: {"عنوان": s["عنوان"],
                   "أفراد": int(_num(s["أفراد"])),
                   "حد_أدنى": table_minimum(
                       s["أفراد"], s["حد_أدنى_للفرد"]),
                   "عربون": _norm(_num(s["عربون"])),
                   "باقي": table_balance(
                       s["أفراد"], s["حد_أدنى_للفرد"],
                       s["عربون"]),
                   "مؤكد": bool(s.get("مؤكد"))},
        lambda s: table_balance(s["أفراد"],
                                s["حد_أدنى_للفرد"], s["عربون"]),
        toggle_field("مؤكد"), True)
    (b_chess, b_chess_value, b_chess_act, b_chess_metric) = card(
        "بطاقة_اشتراك_نادي_شطرنج",
        ["لقاءات", "حضر", "سعر"], [12, 0, 0],
        lambda s: {"عنوان": s["عنوان"],
                   "لقاءات": int(_num(s["لقاءات"])),
                   "حضر": int(_num(s["حضر"])),
                   "باقية": chess_left(s["لقاءات"], s["حضر"]),
                   "سعر_لقاء": chess_price(s["سعر"],
                                           s["لقاءات"]),
                   "نسبة": _percent(s["حضر"], s["لقاءات"])},
        lambda s: chess_left(s["لقاءات"], s["حضر"]),
        increment_field("حضر", "لقاءات"), False)

    builtins = {}
    containers = [
        (b_paired, "رسم_نقاط_مقارنة_زوجية"),
        (b_ranked, "رسم_أعمدة_أفقية_مرتبة"),
        (b_stacked, "رسم_أشرطة_نسبية_مكدسة"),
        (b_target, "رسم_هدف_فعلي_مدرج"),
        (b_topbar, "منتقي_ارتفاع_شريط_علوي"),
        (b_drawer, "منتقي_عرض_قائمة_جانبية"),
        (b_fab, "منتقي_حجم_زر_عائم"),
        (b_ratio, "منتقي_نسبة_صورة_بطاقة"),
        (b_discount, "حقل_كود_خصم_شكلي"),
        (b_temperature, "حقل_حرارة_غرفة_يدوي"),
        (b_fair, "بطاقة_تذكرة_معرض_كتاب"),
        (b_desk, "لوحة_تنظيف_مكتب_أسبوعي"),
        (b_physio, "بطاقة_موعد_علاج_طبيعي"),
        (b_car, "لوحة_فحص_سيارة_شهري"),
        (b_hotel, "بطاقة_حجز_غرفة_فندق"),
        (b_files, "لوحة_تنظيم_ملفات_دراسية"),
        (b_drawing, "بطاقة_اشتراك_دورة_رسم"),
        (b_workshop, "لوحة_جرد_أدوات_ورشة"),
        (b_bike, "بطاقة_تأجير_دراجة_هوائية"),
        (b_art, "لوحة_تجهيز_حقيبة_أدوات_رسم"),
        (b_table, "بطاقة_حجز_طاولة_مطعم"),
        (b_driving, "لوحة_متابعة_دروس_قيادة"),
        (b_chess, "بطاقة_اشتراك_نادي_شطرنج"),
        (b_photos, "لوحة_ترتيب_صور_عائلية"),
    ]
    for fn, ar in containers:
        builtins[ar] = fn
    for ar, en, _java in _CONTAINER_SPECS:
        builtins[en] = builtins[ar]

    helpers = {
        "قيمة_نقاط_زوجية": b_paired_value,
        "حدث_نقاط_زوجية": b_paired_update,
        "أوسع_نقاط_زوجية": b_paired_top,
        "قيمة_أعمدة_مرتبة": b_ranked_value,
        "حدث_أعمدة_مرتبة": b_ranked_update,
        "أعلى_عمود_مرتب": b_ranked_top,
        "قيمة_أشرطة_نسبية": b_stacked_value,
        "حدث_أشرطة_نسبية": b_stacked_update,
        "أكبر_شريط_نسبي": b_stacked_top,
        "قيمة_هدف_فعلي": b_target_value,
        "حدث_هدف_فعلي": b_target_update,
        "أقرب_هدف_فعلي": b_target_top,
        "قيمة_ارتفاع_شريط": b_topbar_value,
        "عين_ارتفاع_شريط": b_topbar_set,
        "ارتفاع_شريط_منتقي": derived(b_topbar_value, top_bar_dp),
        "قيمة_عرض_قائمة_جانبية": b_drawer_value,
        "عين_عرض_قائمة_جانبية": b_drawer_set,
        "عرض_قائمة_جانبية_منتقي": derived(b_drawer_value,
                                           side_drawer_dp),
        "قيمة_حجم_زر_عائم": b_fab_value,
        "عين_حجم_زر_عائم": b_fab_set,
        "حجم_زر_عائم_منتقي": derived(b_fab_value, fab_size_dp),
        "قيمة_نسبة_صورة": b_ratio_value,
        "عين_نسبة_صورة": b_ratio_set,
        "نسبة_صورة_منتقي": derived(b_ratio_value,
                                    image_ratio_percent),
        "قيمة_كود_خصم": lambda a, line: as_handle(
            a[0], ("حقل_كود_خصم_شكلي",), "قيمة_كود_خصم",
            line)["value"] if not arity(a, 1, 1, "قيمة_كود_خصم",
                                        line) else None,
        "عين_كود_خصم": b_discount_set,
        "هل_كود_خصم_صحيح": lambda a, line: is_valid_discount(
            as_handle(a[0], ("حقل_كود_خصم_شكلي",),
                      "هل_كود_خصم_صحيح", line)["value"])
        if not arity(a, 1, 1, "هل_كود_خصم_صحيح", line) else None,
        "قيمة_حرارة_غرفة": b_temperature_value,
        "عين_حرارة_غرفة": b_temperature_set,
        "وصف_حرارة_غرفة_حقل": lambda a, line:
            b_temperature_value(a, line)["وصف"],
        "قيمة_تذكرة_معرض": b_fair_value,
        "بدل_جاهزية_معرض": b_fair_act,
        "إجمالي_معرض_بطاقة": b_fair_metric,
        "قيمة_تنظيف_مكتب": b_desk_value,
        "بدل_تم_تنظيف_مكتب": toggle_done(
            "لوحة_تنظيف_مكتب_أسبوعي", validate_desk),
        "دقائق_تنظيف_مكتب_لوحة": b_desk_metric,
        "قيمة_موعد_علاج": b_physio_value,
        "بدل_تأكيد_علاج": b_physio_act,
        "باقي_علاج_بطاقة": b_physio_metric,
        "قيمة_فحص_سيارة": b_car_value,
        "بدل_تم_فحص_سيارة": toggle_done(
            "لوحة_فحص_سيارة_شهري", validate_car, True),
        "متأخرات_فحص_سيارة_لوحة": b_car_metric,
        "قيمة_غرفة_فندق": b_hotel_value,
        "بدل_تأكيد_فندق": b_hotel_act,
        "إجمالي_فندق_بطاقة": b_hotel_metric,
        "قيمة_ملفات_دراسية": b_files_value,
        "صنف_ملف_دراسي": add_amount(
            "لوحة_تنظيم_ملفات_دراسية", validate_study_files,
            "مصنفة", "ملفات", "صنف_ملف_دراسي"),
        "باقي_ملفات_دراسية_لوحة": b_files_metric,
        "قيمة_دورة_رسم": b_drawing_value,
        "احضر_حصة_رسم": b_drawing_act,
        "باقي_حصص_رسم_بطاقة": b_drawing_metric,
        "قيمة_جرد_ورشة": b_workshop_value,
        "زود_أدوات_سليمة": add_amount(
            "لوحة_جرد_أدوات_ورشة", validate_workshop,
            "سليم", "عدد", "زود_أدوات_سليمة"),
        "ناقص_أدوات_ورشة_لوحة": b_workshop_metric,
        "قيمة_دراجة_هوائية": b_bike_value,
        "بدل_جاهزية_دراجة": b_bike_act,
        "إجمالي_دراجة_بطاقة": b_bike_metric,
        "قيمة_حقيبة_أدوات_رسم": b_art_value,
        "جهز_أداة_رسم": add_amount(
            "لوحة_تجهيز_حقيبة_أدوات_رسم", validate_art_bag,
            "جاهز", "عدد", "جهز_أداة_رسم"),
        "ناقص_أدوات_رسم_لوحة": b_art_metric,
        "قيمة_طاولة_مطعم": b_table_value,
        "بدل_تأكيد_طاولة": b_table_act,
        "باقي_طاولة_مطعم_بطاقة": b_table_metric,
        "قيمة_دروس_قيادة": b_driving_value,
        "احضر_حصة_قيادة": add_amount(
            "لوحة_متابعة_دروس_قيادة", validate_driving,
            "حضر", "حصص", "احضر_حصة_قيادة"),
        "باقي_حصص_قيادة_لوحة": b_driving_metric,
        "قيمة_نادي_شطرنج": b_chess_value,
        "احضر_لقاء_شطرنج": b_chess_act,
        "لقاءات_شطرنج_بطاقة": b_chess_metric,
        "قيمة_صور_عائلية": b_photos_value,
        "رتب_صور_عائلية": add_amount(
            "لوحة_ترتيب_صور_عائلية", validate_photos,
            "مرتبة", "صور", "رتب_صور_عائلية"),
        "باقي_صور_عائلية_لوحة": b_photos_metric,
    }
    # احضر_حصة_قيادة إجراء لوحة باسم العنصر؛ الكمية اختيارية
    # في المفسر وJava بنفس الدلالة (افتراضي 1، سقف الحصص).
    builtins.update(helpers)

    pure_fns = [
        ("فرق_نقاط_زوجية", paired_diff, 2),
        ("نسبة_نقاط_زوجية", paired_percent, 2),
        ("اتجاه_نقاط_زوجية", paired_direction, 2),
        ("حصة_عمود_مرتب", ranked_share, 2),
        ("نسبة_لأكبر_مرتب", ranked_to_max, 2),
        ("مجموع_أعمدة_مرتبة", ranked_total, 1),
        ("حصة_شريط_نسبي", stacked_share, 2),
        ("مجموع_شريط_نسبي", stacked_total, 3),
        ("مهيمن_شريط_نسبي", stacked_dominant, 3),
        ("نسبة_هدف_فعلي", target_percent, 2),
        ("باقي_هدف_فعلي", target_left, 2),
        ("حالة_هدف_فعلي", target_state, 2),
        ("ارتفاع_شريط_علوي_قيمة", top_bar_dp, 1),
        ("عرض_قائمة_جانبية_قيمة", side_drawer_dp, 1),
        ("حجم_زر_عائم_قيمة", fab_size_dp, 1),
        ("نسبة_صورة_بطاقة_قيمة", image_ratio_percent, 1),
        ("نظف_كود_خصم_شكلي", normalize_discount, 1),
        ("هل_كود_خصم_شكلي", is_valid_discount, 1),
        ("وصف_حرارة_غرفة_يدوي", temperature_label, 1),
        ("فرق_حرارة_عن_مريح", temperature_diff, 1),
        ("إجمالي_تذاكر_معرض_كتاب", book_fair_total, 4),
        ("عدد_زوار_معرض_كتاب", book_fair_visitors, 2),
        ("دقائق_تنظيف_مكتب_منجزة", desk_done, 1),
        ("نسبة_تنظيف_مكتب", desk_percent, 1),
        ("باقي_حساب_علاج_طبيعي", physio_balance, 2),
        ("نسبة_عربون_علاج_طبيعي", physio_deposit_percent, 2),
        ("فحوص_سيارة_متأخرة", car_overdue, 1),
        ("أقرب_فحص_سيارة", car_next, 1),
        ("إجمالي_غرفة_فندق", hotel_total, 2),
        ("نصيب_ضيف_فندق", hotel_guest_share, 3),
        ("ملفات_دراسية_باقية", study_files_left, 1),
        ("نسبة_تصنيف_ملفات", study_files_percent, 1),
        ("حصص_رسم_باقية", drawing_left, 2),
        ("سعر_حصة_رسم", drawing_price, 2),
        ("أدوات_ورشة_ناقصة", workshop_missing, 1),
        ("نسبة_أدوات_سليمة", workshop_percent, 1),
        ("إجمالي_تأجير_دراجة", bike_total, 3),
        ("نصيب_راكب_دراجة", bike_share, 3),
        ("أدوات_رسم_ناقصة", art_missing, 1),
        ("نسبة_تجهيز_أدوات_رسم", art_percent, 1),
        ("حد_أدنى_طاولة_مطعم", table_minimum, 2),
        ("باقي_حد_طاولة_مطعم", table_balance, 3),
        ("حصص_قيادة_باقية", driving_left, 1),
        ("نسبة_حصص_قيادة", driving_percent, 1),
        ("لقاءات_شطرنج_باقية", chess_left, 2),
        ("سعر_لقاء_شطرنج", chess_price, 2),
        ("صور_عائلية_باقية", photos_left, 1),
        ("نسبة_ترتيب_صور", photos_percent, 1),
        ("مكونات_أندرويد_أق",
         lambda: list(ANDROID_AQ_COMPONENTS), 0),
    ]
    for ar, fn, count in pure_fns:
        builtins[ar] = pure(fn, count, count, ar)
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
