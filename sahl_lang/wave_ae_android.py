"""موجة AE — أندرويد وتصميم: أعمدة لوغاريتمية ومتوسط متحرك
ونقاط زمنية وشريط حصص مقسم، منتقيات خط عربي وتباعد بطاقات
وحجم أيقونة وسرعة حركة، حقلا معرف طالب ووزن جسم، وبطاقات
ولوحات زجاجية (ورشة/قاعة/صيانة منزلية/ادخار أسبوعي/عادات
شهرية/نوم أسبوعي/تذكرة قطار/مراجعة امتحان/درجات مواد/باقة
انترنت). نفس الدلالات في runtime/com/sahl/runtime/SahlWaveAE.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
الورشة والقاعة والصيانة والادخار والعادات والنوم والقطار
والمراجعة والدرجات والباقة حالة وردود من بيانات معطاة،
مش حجز ولا صيانة ولا بنك ولا قياس صحي ولا سكك حديد ولا
مدرسة ولا شركة اتصالات حقيقية؛ منتقي الخط ملف معلن لازم
التطبيق يوفره في الأصول، والتباعد وحجم الأيقونة وسرعة
الحركة قيم معلنة تطبقها على مكوناتك، ومؤشر كتلة الجسم
حساب تقريبي مش تشخيص طبي؛ الزجاج تدرج شفاف بلمعة وحدود،
والضبابية الخلفية الحقيقية في زجاج_سائل (موجة 13) API 31+.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_AE_ARITY", "WAVE_AE_CONTAINER", "check_wave_ae",
           "make_wave_ae_builtins", "log_scale", "moving_averages",
           "timeline_titles", "share_percents", "arabic_font_profile",
           "card_spacing_dp", "normalize_student_id",
           "is_valid_student_id", "body_mass_index", "body_weight_label",
           "icon_size_dp", "motion_duration_ms", "workshop_seats_left",
           "hall_booking_total", "maintenance_due_count",
           "weekly_saving_needed", "habit_month_percent",
           "sleep_week_average", "train_ticket_total",
           "exam_review_percent", "subject_grades_average",
           "internet_bundle_left", "validate_log_bars",
           "validate_moving", "validate_timeline", "validate_shares",
           "validate_maintenance", "validate_exam_review",
           "validate_grades", "ANDROID_AE_COMPONENTS",
           "ARABIC_FONTS", "CARD_SPACINGS", "ICON_SIZES",
           "MOTION_SPEEDS"]

# خط عربي: الاسم -> (ملف أصول معلن، وزن)
ARABIC_FONTS = [("هادي", "fonts/plex.ttf", 400),
                ("كلاسيكي", "fonts/plex-classic.ttf", 400),
                ("عريض", "fonts/plex-semibold.ttf", 600),
                ("خفيف", "fonts/plex-light.ttf", 300)]
CARD_SPACINGS = [("مضغوط", 8), ("متوازن", 16), ("واسع", 24),
                 ("فسيح", 32)]
ICON_SIZES = [("صغيرة", 18), ("عادية", 24), ("كبيرة", 32),
              ("ضخمة", 40)]
MOTION_SPEEDS = [("هادئة", 450), ("عادية", 300), ("سريعة", 180),
                 ("فورية", 0)]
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
    return _norm(math.floor(v * 10 + 0.5) / 10)


def _round2(v):
    return _norm(math.floor(v * 100 + 0.5) / 100)


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def log_scale(value, maximum):
    """نسبة طول عمود لوغاريتمي 0..100؛ قيمة أو أعلى <=1 = 0/100."""
    v, top = _num(value), _num(maximum)
    if top <= 1:
        return 100 if v >= top and v > 0 else 0
    if v <= 1:
        return 0
    return _round1(max(0.0, min(1.0, math.log10(v) / math.log10(top)))
                   * 100)


def moving_averages(values, window):
    """متوسطات متحركة بنافذة ثابتة؛ نافذة غلط = قائمة فاضية."""
    if not isinstance(values, (list, tuple)):
        return []
    vals = [_num(v) for v in values]
    w = int(_num(window))
    if w < 1 or w > len(vals):
        return []
    return [_round2(sum(vals[i:i + w]) / w)
            for i in range(len(vals) - w + 1)]


def timeline_titles(events):
    """عناوين أحداث زمنية مرتبة باليوم تصاعدياً."""
    rows = []
    if isinstance(events, (list, tuple)):
        for item in events:
            if isinstance(item, dict):
                title = _text(item.get("عنوان", item.get("title", "")))
                day = _num(item.get("يوم", item.get("day", 0)))
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                title, day = _text(item[0]), _num(item[1])
            else:
                continue
            if title:
                rows.append((day, title))
    rows.sort(key=lambda r: r[0])
    return [t for _d, t in rows]


def share_percents(values):
    """نسب حصص من مجموعها (تقريب لعشر؛ المجموع قد لا يساوي 100)."""
    if not isinstance(values, (list, tuple)):
        return []
    vals = [max(0.0, _num(v)) for v in values]
    total = sum(vals)
    if total <= 0:
        return [0 for _v in vals]
    return [_round1(v / total * 100) for v in vals]


def arabic_font_profile(name):
    wanted = _text(name).strip()
    for font, path, weight in ARABIC_FONTS:
        if font == wanted:
            return {"اسم": font, "ملف": path, "وزن": weight}
    return {"اسم": "", "ملف": "", "وزن": 0}


def card_spacing_dp(name):
    wanted = _text(name).strip()
    for spacing, dp in CARD_SPACINGS:
        if spacing == wanted:
            return dp
    return -1


def normalize_student_id(value):
    """معرف طالب ST-YYYY-NNNN؛ بينضف حروف ومسافات وأرقام عربية."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s_]+", "-", text)
    m = re.fullmatch(r"ST-(\d{4})-(\d{1,6})", text)
    if not m:
        return ""
    return f"ST-{m.group(1)}-{int(m.group(2)):04d}"


def is_valid_student_id(value):
    return normalize_student_id(value) != ""


def body_mass_index(weight_kg, height_cm):
    """مؤشر كتلة جسم تقريبي؛ طول غلط = 0. مش تشخيص طبي."""
    height = _num(height_cm) / 100
    if height <= 0 or _num(weight_kg) <= 0:
        return 0
    return _round1(_num(weight_kg) / (height * height))


def body_weight_label(bmi):
    value = _num(bmi)
    if value <= 0:
        return "غير محسوب"
    if value < 18.5:
        return "أقل من الطبيعي"
    if value < 25:
        return "طبيعي"
    if value < 30:
        return "زائد"
    return "سمنة"


def icon_size_dp(name):
    wanted = _text(name).strip()
    for size, dp in ICON_SIZES:
        if size == wanted:
            return dp
    return -1


def motion_duration_ms(name):
    wanted = _text(name).strip()
    for speed, ms in MOTION_SPEEDS:
        if speed == wanted:
            return ms
    return -1


def workshop_seats_left(total, taken):
    return max(0, int(_num(total)) - int(_num(taken)))


def hall_booking_total(hours, price_per_hour):
    return _round2(max(0.0, _num(hours))
                   * max(0.0, _num(price_per_hour)))


def maintenance_due_count(items):
    count = 0
    if isinstance(items, (list, tuple)):
        for item in items:
            if isinstance(item, dict):
                every = _num(item.get("كل_أيام", item.get("every", 0)))
                passed = _num(item.get("مر_أيام",
                                       item.get("passed", 0)))
                if every > 0 and passed >= every:
                    count += 1
    return count


def weekly_saving_needed(goal, saved, weeks):
    """المطلوب أسبوعياً لإكمال الهدف؛ اكتمل أو أسابيع غلط = 0."""
    left = _num(goal) - _num(saved)
    if left <= 0 or int(_num(weeks)) <= 0:
        return 0
    return _round2(left / int(_num(weeks)))


def habit_month_percent(done, total):
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(done)))
                   / _num(total) * 100)


def sleep_week_average(values):
    if not isinstance(values, (list, tuple)) or not values:
        return 0
    vals = [max(0.0, _num(v)) for v in values]
    return _round1(sum(vals) / len(vals))


def train_ticket_total(price, seats):
    return _round2(max(0.0, _num(price))
                   * max(0, int(_num(seats))))


def exam_review_percent(done, total):
    return habit_month_percent(done, total)


def subject_grades_average(items):
    """متوسط درجات موزون بوزن كل مادة (الافتراضي 1)."""
    total, weights = 0.0, 0.0
    if isinstance(items, (list, tuple)):
        for item in items:
            if isinstance(item, dict):
                grade = _num(item.get("درجة", item.get("grade", 0)))
                weight = _num(item.get("وزن", item.get("weight", 1)))
            else:
                grade, weight = _num(item), 1.0
            if weight > 0:
                total += grade * weight
                weights += weight
    if weights <= 0:
        return 0
    return _round1(total / weights)


def internet_bundle_left(total_gb, used_gb):
    return _round2(max(0.0, _num(total_gb) - _num(used_gb)))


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


def validate_log_bars(value, line=None):
    rows = _named(value, 2, 12, "رسم_أعمدة_لوغاريتمية", line,
                  [("قيمة", "value", 0)])
    vals = [_num(r["قيمة"]) for r in rows]
    if any(v < 1 for v in vals):
        raise SahlError(
            "قيم الأعمدة اللوغاريتمية لازم تكون 1 أو أكتر", line)
    top = max(vals)
    return [{"عنوان": r["اسم"], "قيمة": _norm(v),
             "لوغاريتم": _round2(math.log10(v)),
             "نسبة": log_scale(v, top)}
            for r, v in zip(rows, vals)]


def validate_moving(values, window=3, line=None):
    vals = [_norm(_num(v)) for v in
            _items(values, 3, 60, "رسم_متوسط_متحرك", line)]
    if any(v < 0 for v in vals):
        raise SahlError(
            "قيم المتوسط المتحرك ماينفعش تكون سالبة", line)
    w = int(_num(window)) if window is not None else 3
    if not 2 <= w <= min(10, len(vals)):
        raise SahlError(
            "نافذة المتوسط المتحرك لازم 2..10 وبحد عدد القيم", line)
    averages = moving_averages(vals, w)
    return {"قيم": vals, "نافذة": w, "متوسطات": averages,
            "آخر": averages[-1], "أعلى_متوسط": max(averages)}


def validate_timeline(value, line=None):
    rows = _named(value, 2, 12, "رسم_نقاط_زمنية", line,
                  [("يوم", "day", 0)])
    out = []
    for r in rows:
        day = _num(r["يوم"])
        if day < 0 or day > 365:
            raise SahlError("يوم الحدث الزمني لازم 0..365", line)
        out.append({"عنوان": r["اسم"], "يوم": _norm(day)})
    out.sort(key=lambda x: x["يوم"])
    previous = None
    for entry in out:
        entry["بعد_السابق"] = 0 if previous is None else \
            _norm(entry["يوم"] - previous)
        previous = entry["يوم"]
    return out


def validate_shares(value, line=None):
    rows = _named(value, 2, 8, "رسم_شريط_حصص_مقسم", line,
                  [("قيمة", "value", 0)])
    vals = [_num(r["قيمة"]) for r in rows]
    if any(v <= 0 for v in vals):
        raise SahlError("قيم الحصص لازم تكون موجبة", line)
    percents = share_percents(vals)
    return [{"اسم": r["اسم"], "قيمة": _norm(v), "نسبة": p}
            for r, v, p in zip(rows, vals, percents)]


def validate_maintenance(value, line=None):
    rows = _named(value, 1, 20, "لوحة_صيانة_منزلية", line,
                  [("كل_أيام", "every", 30),
                   ("مر_أيام", "passed", 0)])
    out = []
    for r in rows:
        every, passed = int(_num(r["كل_أيام"])), \
            int(_num(r["مر_أيام"]))
        if every <= 0 or passed < 0:
            raise SahlError(
                "أيام الصيانة لازم كل_أيام موجب ومر_أيام غير سالب",
                line)
        out.append({"اسم": r["اسم"], "كل_أيام": every,
                    "مر_أيام": passed,
                    "مستحقة": passed >= every,
                    "باقي_أيام": max(0, every - passed)})
    return out


def validate_exam_review(value, line=None):
    rows = _named(value, 1, 30, "قائمة_مراجعة_امتحان", line,
                  [("تم", "done", False)])
    return [{"اسم": r["اسم"], "تم": bool(r["تم"])} for r in rows]


def validate_grades(value, line=None):
    rows = _named(value, 1, 20, "لوحة_درجات_مواد", line,
                  [("درجة", "grade", 0), ("وزن", "weight", 1)])
    out = []
    for r in rows:
        grade, weight = _num(r["درجة"]), _num(r["وزن"])
        if grade < 0 or grade > 100:
            raise SahlError("درجة المادة لازم 0..100", line)
        if weight <= 0:
            raise SahlError("وزن المادة لازم يكون موجباً", line)
        out.append({"اسم": r["اسم"], "درجة": _norm(grade),
                    "وزن": _norm(weight)})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_أعمدة_لوغاريتمية", "log_bars_value", "logBarsValue", 1, 1),
    ("حدث_أعمدة_لوغاريتمية", "update_log_bars", "updateLogBars", 2, 2),
    ("أعلى_عمود_لوغاريتمي", "log_bars_top", "logBarsTop", 1, 1),
    ("قيمة_متوسط_متحرك", "moving_average_value",
     "movingAverageValue", 1, 1),
    ("حدث_متوسط_متحرك", "update_moving_average",
     "updateMovingAverage", 2, 3),
    ("آخر_متوسط_متحرك", "moving_average_last",
     "movingAverageLast", 1, 1),
    ("قيمة_نقاط_زمنية", "timeline_value", "timelineValue", 1, 1),
    ("حدث_نقاط_زمنية", "update_timeline", "updateTimeline", 2, 2),
    ("أقرب_حدث_زمني", "timeline_next", "timelineNext", 1, 1),
    ("قيمة_حصص_مقسم", "shares_value", "sharesValue", 1, 1),
    ("حدث_حصص_مقسم", "update_shares", "updateShares", 2, 2),
    ("أكبر_حصة_مقسمة", "shares_top", "sharesTop", 1, 1),
    ("قيمة_خط_عربي", "arabic_font_value", "arabicFontValue", 1, 1),
    ("عين_خط_عربي", "set_arabic_font", "setArabicFont", 2, 2),
    ("ملف_خط_منتقي", "arabic_font_profile_of",
     "arabicFontProfileOf", 1, 1),
    ("قيمة_تباعد_بطاقات", "card_spacing_value",
     "cardSpacingValue", 1, 1),
    ("عين_تباعد_بطاقات", "set_card_spacing", "setCardSpacing", 2, 2),
    ("تباعد_بطاقات_منتقي", "card_spacing_dp_of",
     "cardSpacingDpOf", 1, 1),
    ("قيمة_معرف_طالب", "student_id_value", "studentIdValue", 1, 1),
    ("عين_معرف_طالب", "set_student_id", "setStudentId", 2, 2),
    ("هل_معرف_طالب_صحيح", "student_id_valid",
     "studentIdValid", 1, 1),
    ("قيمة_وزن_جسم", "body_weight_value", "bodyWeightValue", 1, 1),
    ("عين_وزن_جسم", "set_body_weight", "setBodyWeight", 2, 2),
    ("مؤشر_وزن_حقل", "body_weight_bmi", "bodyWeightBmi", 1, 1),
    ("قيمة_حجم_أيقونة", "icon_size_value", "iconSizeValue", 1, 1),
    ("عين_حجم_أيقونة", "set_icon_size", "setIconSize", 2, 2),
    ("مقاس_أيقونة_منتقي", "icon_size_dp_of", "iconSizeDpOf", 1, 1),
    ("قيمة_سرعة_حركة", "motion_speed_value", "motionSpeedValue", 1, 1),
    ("عين_سرعة_حركة", "set_motion_speed", "setMotionSpeed", 2, 2),
    ("مدة_حركة_منتقي", "motion_duration_of",
     "motionDurationOf", 1, 1),
    ("قيمة_ورشة_عمل", "workshop_value", "workshopValue", 1, 1),
    ("بدل_حجز_ورشة", "toggle_workshop_booking",
     "toggleWorkshopBooking", 1, 1),
    ("مقاعد_ورشة_بطاقة", "workshop_seats_of", "workshopSeatsOf", 1, 1),
    ("قيمة_حجز_قاعة", "hall_booking_value", "hallBookingValue", 1, 1),
    ("بدل_تأكيد_قاعة", "toggle_hall_confirm",
     "toggleHallConfirm", 1, 1),
    ("سعر_قاعة_بطاقة", "hall_total_of", "hallTotalOf", 1, 1),
    ("قيمة_صيانة_منزلية", "maintenance_value",
     "maintenanceValue", 1, 1),
    ("أكمل_صيانة_منزلية", "complete_maintenance",
     "completeMaintenance", 2, 2),
    ("عدد_صيانة_مستحقة", "maintenance_due_of",
     "maintenanceDueOf", 1, 1),
    ("قيمة_ادخار_أسبوعي", "weekly_saving_value",
     "weeklySavingValue", 1, 1),
    ("ضف_ادخار_أسبوعي", "add_weekly_saving",
     "addWeeklySaving", 2, 2),
    ("متبقي_ادخار_أسبوعي", "weekly_saving_left",
     "weeklySavingLeft", 1, 1),
    ("قيمة_عادات_شهرية", "habit_month_value", "habitMonthValue", 1, 1),
    ("بدل_يوم_عادة_شهرية", "toggle_habit_day",
     "toggleHabitDay", 2, 2),
    ("نسبة_عادات_متتبع", "habit_month_percent_of",
     "habitMonthPercentOf", 1, 1),
    ("قيمة_نوم_أسبوعي", "sleep_week_value", "sleepWeekValue", 1, 1),
    ("عين_ليلة_نوم", "set_sleep_night", "setSleepNight", 3, 3),
    ("متوسط_نوم_لوحة", "sleep_week_average_of",
     "sleepWeekAverageOf", 1, 1),
    ("قيمة_تذكرة_قطار", "train_ticket_value",
     "trainTicketValue", 1, 1),
    ("بدل_حجز_قطار", "toggle_train_booking",
     "toggleTrainBooking", 1, 1),
    ("سعر_قطار_بطاقة", "train_total_of", "trainTotalOf", 1, 1),
    ("قيمة_مراجعة_امتحان", "exam_review_value",
     "examReviewValue", 1, 1),
    ("بدل_تم_مراجعة", "toggle_exam_review_done",
     "toggleExamReviewDone", 2, 2),
    ("عدد_تم_مراجعة", "exam_review_done_count",
     "examReviewDoneCount", 1, 1),
    ("نسبة_مراجعة_قائمة", "exam_review_percent_of",
     "examReviewPercentOf", 1, 1),
    ("قيمة_درجات_مواد", "grades_value", "gradesValue", 1, 1),
    ("عين_درجة_مادة", "set_subject_grade", "setSubjectGrade", 3, 3),
    ("متوسط_درجات_لوحة", "grades_average_of",
     "gradesAverageOf", 1, 1),
    ("قيمة_باقة_انترنت", "internet_bundle_value",
     "internetBundleValue", 1, 1),
    ("استهلك_جيجا_باقة", "use_bundle_gb", "useBundleGb", 2, 2),
    ("جيجا_باقة_بطاقة", "bundle_left_of", "bundleLeftOf", 1, 1),
    ("مقياس_لوغاريتمي", "log_scale", "logScale", 2, 2),
    ("متوسطات_متحركة", "moving_averages", "movingAverages", 2, 2),
    ("ترتيب_أحداث_زمنية", "timeline_titles", "timelineTitles", 1, 1),
    ("حصص_نسبية", "share_percents", "sharePercents", 1, 1),
    ("ملف_خط_عربي", "arabic_font_profile", "arabicFontProfile", 1, 1),
    ("تباعد_بطاقات_قيمة", "card_spacing_dp", "cardSpacingDp", 1, 1),
    ("نظف_معرف_طالب", "normalize_student_id",
     "normalizeStudentId", 1, 1),
    ("هل_معرف_طالب", "is_valid_student_id", "isValidStudentId", 1, 1),
    ("مؤشر_كتلة_جسم", "body_mass_index", "bodyMassIndex", 2, 2),
    ("وصف_وزن_جسم", "body_weight_label", "bodyWeightLabel", 1, 1),
    ("مقاس_أيقونة_واجهة", "icon_size_dp", "iconSizeDp", 1, 1),
    ("مدة_حركة_واجهة", "motion_duration_ms",
     "motionDurationMs", 1, 1),
    ("مقاعد_ورشة_باقية", "workshop_seats_left",
     "workshopSeatsLeft", 2, 2),
    ("إجمالي_حجز_قاعة", "hall_booking_total",
     "hallBookingTotal", 2, 2),
    ("صيانة_مستحقة_عدد", "maintenance_due_count",
     "maintenanceDueCount", 1, 1),
    ("ادخار_أسبوعي_مطلوب", "weekly_saving_needed",
     "weeklySavingNeeded", 3, 3),
    ("نسبة_عادات_شهرية", "habit_month_percent",
     "habitMonthPercent", 2, 2),
    ("متوسط_نوم_أسبوعي", "sleep_week_average",
     "sleepWeekAverage", 1, 1),
    ("سعر_تذكرة_قطار", "train_ticket_total",
     "trainTicketTotal", 2, 2),
    ("نسبة_مراجعة_امتحان", "exam_review_percent",
     "examReviewPercent", 2, 2),
    ("متوسط_درجات_مواد", "subject_grades_average",
     "subjectGradesAverage", 1, 1),
    ("جيجا_باقة_باقية", "internet_bundle_left",
     "internetBundleLeft", 2, 2),
    ("مكونات_أندرويد_أي", "android_ae_components",
     "androidAeComponents", 0, 0),
]
WAVE_AE_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_AE_ARITY[_ar] = (_lo, _hi, f"SahlWaveAE.{_java}")
    WAVE_AE_ARITY[_en] = (_lo, _hi, f"SahlWaveAE.{_java}")

_CONTAINER_SPECS = [
    ("رسم_أعمدة_لوغاريتمية", "log_bar_chart", "logBarChart"),
    ("رسم_متوسط_متحرك", "moving_average_chart", "movingAverageChart"),
    ("رسم_نقاط_زمنية", "timeline_dots_chart", "timelineDotsChart"),
    ("رسم_شريط_حصص_مقسم", "segmented_share_bar", "segmentedShareBar"),
    ("منتقي_خط_عربي_واجهة", "arabic_font_picker", "arabicFontPicker"),
    ("منتقي_تباعد_بطاقات", "card_spacing_picker", "cardSpacingPicker"),
    ("حقل_معرف_طالب", "student_id_input", "studentIdInput"),
    ("حقل_وزن_جسم", "body_weight_input", "bodyWeightInput"),
    ("منتقي_حجم_أيقونة_واجهة", "icon_size_picker", "iconSizePicker"),
    ("منتقي_سرعة_حركة_واجهة", "motion_speed_picker",
     "motionSpeedPicker"),
    ("بطاقة_ورشة_عمل_زجاجية", "glass_workshop_card",
     "glassWorkshopCard"),
    ("بطاقة_حجز_قاعة_زجاجية", "glass_hall_booking_card",
     "glassHallBookingCard"),
    ("لوحة_صيانة_منزلية", "home_maintenance_board",
     "homeMaintenanceBoard"),
    ("مخطط_ادخار_أسبوعي", "weekly_saving_plan", "weeklySavingPlan"),
    ("متتبع_عادات_شهرية", "monthly_habit_tracker",
     "monthlyHabitTracker"),
    ("لوحة_نوم_أسبوعي", "sleep_week_board", "sleepWeekBoard"),
    ("بطاقة_تذكرة_قطار_زجاجية", "glass_train_ticket_card",
     "glassTrainTicketCard"),
    ("قائمة_مراجعة_امتحان", "exam_review_list", "examReviewList"),
    ("لوحة_درجات_مواد", "subject_grades_board", "subjectGradesBoard"),
    ("بطاقة_باقة_انترنت_زجاجية", "glass_internet_bundle_card",
     "glassInternetBundleCard"),
]
WAVE_AE_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_AE_CONTAINER[_ar] = f"SahlWaveAE.{_java}"
    WAVE_AE_CONTAINER[_en] = f"SahlWaveAE.{_java}"
ANDROID_AE_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_ae(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات AE."""
    list_checks = {
        "رسم_أعمدة_لوغاريتمية": validate_log_bars,
        "log_bar_chart": validate_log_bars,
        "رسم_نقاط_زمنية": validate_timeline,
        "timeline_dots_chart": validate_timeline,
        "رسم_شريط_حصص_مقسم": validate_shares,
        "segmented_share_bar": validate_shares,
        "لوحة_صيانة_منزلية": validate_maintenance,
        "home_maintenance_board": validate_maintenance,
        "قائمة_مراجعة_امتحان": validate_exam_review,
        "exam_review_list": validate_exam_review,
        "لوحة_درجات_مواد": validate_grades,
        "subject_grades_board": validate_grades,
    }
    option_checks = {
        "منتقي_خط_عربي_واجهة":
            lambda v: arabic_font_profile(v)["اسم"] != "",
        "arabic_font_picker":
            lambda v: arabic_font_profile(v)["اسم"] != "",
        "منتقي_تباعد_بطاقات": lambda v: card_spacing_dp(v) >= 0,
        "card_spacing_picker": lambda v: card_spacing_dp(v) >= 0,
        "منتقي_حجم_أيقونة_واجهة": lambda v: icon_size_dp(v) >= 0,
        "icon_size_picker": lambda v: icon_size_dp(v) >= 0,
        "منتقي_سرعة_حركة_واجهة":
            lambda v: motion_duration_ms(v) >= 0,
        "motion_speed_picker": lambda v: motion_duration_ms(v) >= 0,
    }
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
                if name in ("رسم_متوسط_متحرك",
                            "moving_average_chart") and args:
                    lit = _literal(args[0])
                    win = _literal(args[1]) if len(args) > 1 else 3
                    if lit is not _MISSING and lit is not None \
                            and isinstance(win, (int, float)):
                        try:
                            validate_moving(lit, win, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                opt = option_checks.get(name)
                if opt and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit and not opt(lit):
                        errors.append(SahlError(
                            f"{name} اختيار مش معروف «{lit}»", node[3]))
                if name in ("حقل_معرف_طالب", "student_id_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_student_id(lit):
                        errors.append(SahlError(
                            f"حقل_معرف_طالب معرف مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_وزن_جسم", "body_weight_input") \
                        and len(args) > 1:
                    kg = _literal(args[1])
                    if isinstance(kg, (int, float)) \
                            and not 20 <= kg <= 400:
                        errors.append(SahlError(
                            "وزن الجسم لازم 20..400 كيلو", node[3]))
                if name in ("بطاقة_ورشة_عمل_زجاجية",
                            "glass_workshop_card") and len(args) > 2:
                    total, taken = _literal(args[1]), \
                        _literal(args[2])
                    if all(isinstance(x, (int, float))
                           for x in (total, taken)) \
                            and (total <= 0 or taken < 0
                                 or taken > total):
                        errors.append(SahlError(
                            "مقاعد الورشة مش صالحة", node[3]))
                if name in ("بطاقة_حجز_قاعة_زجاجية",
                            "glass_hall_booking_card") \
                        and len(args) > 3:
                    cap, hours, price = (_literal(args[1]),
                                         _literal(args[2]),
                                         _literal(args[3]))
                    if isinstance(cap, (int, float)) and cap <= 0:
                        errors.append(SahlError(
                            "سعة القاعة لازم تكون موجبة", node[3]))
                    if isinstance(hours, (int, float)) \
                            and not 0 < hours <= 24:
                        errors.append(SahlError(
                            "ساعات حجز القاعة لازم 1..24", node[3]))
                    if isinstance(price, (int, float)) and price < 0:
                        errors.append(SahlError(
                            "سعر ساعة القاعة ماينفعش يكون سالباً",
                            node[3]))
                if name in ("مخطط_ادخار_أسبوعي",
                            "weekly_saving_plan") and len(args) > 2:
                    goal, weeks = _literal(args[1]), \
                        _literal(args[2])
                    if isinstance(goal, (int, float)) and goal <= 0:
                        errors.append(SahlError(
                            "هدف الادخار لازم يكون موجباً", node[3]))
                    if isinstance(weeks, (int, float)) \
                            and not 1 <= weeks <= 260:
                        errors.append(SahlError(
                            "أسابيع الادخار لازم 1..260", node[3]))
                if name in ("متتبع_عادات_شهرية",
                            "monthly_habit_tracker") and len(args) > 1:
                    days = _literal(args[1])
                    if isinstance(days, (int, float)) \
                            and not 28 <= days <= 31:
                        errors.append(SahlError(
                            "أيام شهر العادات لازم 28..31", node[3]))
                if name in ("بطاقة_باقة_انترنت_زجاجية",
                            "glass_internet_bundle_card") \
                        and len(args) > 2:
                    total, used = _literal(args[1]), \
                        _literal(args[2])
                    if all(isinstance(x, (int, float))
                           for x in (total, used)) \
                            and (total <= 0 or used < 0
                                 or used > total):
                        errors.append(SahlError(
                            "جيجا باقة الانترنت مش صالحة", node[3]))


def make_wave_ae_builtins(out=None, call_value=None):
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
        h = {"__uiAE": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uiAE") in kinds:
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
                raise SahlError(f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(titles) - 1, int(_num(value))))

    def copy_value(value):
        if isinstance(value, list):
            return [dict(x) if isinstance(x, dict) else x
                    for x in value]
        if isinstance(value, dict):
            return {k: list(v) if isinstance(v, list) else v
                    for k, v in value.items()}
        return value

    # ---------- رسوم ----------
    def chart(kind, label, validate):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 1, kind, line)
            value = validate(a[0], line)
            show(f"[{label}]")
            return handle(kind, value=value, __cb=cb)
        return make

    def chart_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return copy_value(
                as_handle(a[0], (kind,), name, line)["value"])
        return fn

    def chart_update(kind, name, validate):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            h["value"] = validate(a[1], line)
            out = copy_value(h["value"])
            fire(h, out, line)
            return out
        return fn

    def b_log_top(a, line):
        arity(a, 1, 1, "أعلى_عمود_لوغاريتمي", line)
        h = as_handle(a[0], ("رسم_أعمدة_لوغاريتمية",),
                      "أعلى_عمود_لوغاريتمي", line)
        return dict(max(h["value"], key=lambda x: x["قيمة"]))

    def b_moving(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "رسم_متوسط_متحرك", line)
        value = validate_moving(
            a[0], a[1] if len(a) > 1 else 3, line)
        show("[متوسط متحرك]")
        return handle("رسم_متوسط_متحرك", value=value, __cb=cb)

    def b_moving_update(a, line):
        arity(a, 2, 3, "حدث_متوسط_متحرك", line)
        h = as_handle(a[0], ("رسم_متوسط_متحرك",),
                      "حدث_متوسط_متحرك", line)
        window = a[2] if len(a) > 2 else h["value"]["نافذة"]
        h["value"] = validate_moving(a[1], window, line)
        out = copy_value(h["value"])
        fire(h, out, line)
        return out

    def b_moving_last(a, line):
        arity(a, 1, 1, "آخر_متوسط_متحرك", line)
        h = as_handle(a[0], ("رسم_متوسط_متحرك",),
                      "آخر_متوسط_متحرك", line)
        return h["value"]["آخر"]

    def b_timeline_next(a, line):
        arity(a, 1, 1, "أقرب_حدث_زمني", line)
        h = as_handle(a[0], ("رسم_نقاط_زمنية",),
                      "أقرب_حدث_زمني", line)
        return dict(h["value"][0])

    def b_shares_top(a, line):
        arity(a, 1, 1, "أكبر_حصة_مقسمة", line)
        h = as_handle(a[0], ("رسم_شريط_حصص_مقسم",),
                      "أكبر_حصة_مقسمة", line)
        return dict(max(h["value"], key=lambda x: x["قيمة"]))

    # ---------- منتقيات وحقول ----------
    def option_picker(kind, options, default, normalize, label):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 2, kind, line)
            value = normalize(a[1]) if len(a) > 1 else default
            if value is None:
                raise SahlError(
                    f"{kind} اختيار مش معروف «{_text(a[1])}»", line)
            show(f"[{label}: {_text(a[0])}]")
            return handle(kind, title=_text(a[0]), options=options,
                          value=value, __cb=cb)
        return make

    def option_set(kind, name, normalize):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            value = normalize(a[1])
            if value is None:
                raise SahlError(
                    f"{name} اختيار مش معروف «{_text(a[1])}»", line)
            return set_value(h, "value", value, line)
        return fn

    def norm_font(v):
        name = _text(v).strip()
        return name if arabic_font_profile(name)["اسم"] else None

    def norm_spacing(v):
        name = _text(v).strip()
        return name if card_spacing_dp(name) >= 0 else None

    def norm_icon(v):
        name = _text(v).strip()
        return name if icon_size_dp(name) >= 0 else None

    def norm_motion(v):
        name = _text(v).strip()
        return name if motion_duration_ms(name) >= 0 else None

    def b_student(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_معرف_طالب", line)
        raw = a[1] if len(a) > 1 else "ST-2026-0001"
        value = normalize_student_id(raw)
        if not value:
            raise SahlError(
                f"حقل_معرف_طالب قيمة مش صالحة «{_text(raw)}»", line)
        show(f"[حقل معرف طالب: {_text(a[0])}]")
        return handle("حقل_معرف_طالب", title=_text(a[0]),
                      value=value, __cb=cb)

    def b_student_set(a, line):
        arity(a, 2, 2, "عين_معرف_طالب", line)
        h = as_handle(a[0], ("حقل_معرف_طالب",),
                      "عين_معرف_طالب", line)
        value = normalize_student_id(a[1])
        if not value:
            raise SahlError(
                f"عين_معرف_طالب قيمة مش صالحة «{_text(a[1])}»",
                line)
        return set_value(h, "value", value, line)

    def parse_weight(kg, height, line):
        kg, height = _num(kg), _num(height)
        if not 20 <= kg <= 400:
            raise SahlError("وزن الجسم لازم 20..400 كيلو", line)
        if not 80 <= height <= 250:
            raise SahlError("طول الجسم لازم 80..250 سم", line)
        return _norm(kg), _norm(height)

    def weight_value(h):
        bmi = body_mass_index(h["kg"], h["height"])
        return {"وزن": h["kg"], "طول": h["height"],
                "مؤشر": bmi, "وصف": body_weight_label(bmi)}

    def b_weight(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "حقل_وزن_جسم", line)
        kg, height = parse_weight(
            a[1] if len(a) > 1 else 70,
            a[2] if len(a) > 2 else 170, line)
        show(f"[حقل وزن جسم: {_text(a[0])}]")
        return handle("حقل_وزن_جسم", title=_text(a[0]), kg=kg,
                      height=height, __cb=cb)

    def b_weight_set(a, line):
        arity(a, 2, 2, "عين_وزن_جسم", line)
        h = as_handle(a[0], ("حقل_وزن_جسم",), "عين_وزن_جسم", line)
        kg, _height = parse_weight(a[1], h["height"], line)
        if h["kg"] != kg:
            h["kg"] = kg
            fire(h, weight_value(h), line)
        return weight_value(h)

    # ---------- بطاقات ولوحات ----------
    def workshop_value(h):
        return {"اسم": h["name"], "مقاعد": h["total"],
                "محجوزة": h["taken"],
                "باقية": workshop_seats_left(h["total"], h["taken"]),
                "سعر": h["price"], "حجزت": h["booked"]}

    def b_workshop(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_ورشة_عمل_زجاجية", line)
        total, taken = int(_num(a[1])), int(_num(a[2]))
        if total <= 0 or taken < 0 or taken > total:
            raise SahlError("مقاعد الورشة مش صالحة", line)
        price = _num(a[3]) if len(a) > 3 else 0
        if price < 0:
            raise SahlError(
                "سعر الورشة ماينفعش يكون سالباً", line)
        show(f"[بطاقة ورشة عمل زجاجية: {_text(a[0])}]")
        return handle("بطاقة_ورشة_عمل_زجاجية", name=_text(a[0]),
                      total=total, taken=taken,
                      price=_norm(price), booked=False, __cb=cb)

    def b_workshop_toggle(a, line):
        arity(a, 1, 1, "بدل_حجز_ورشة", line)
        h = as_handle(a[0], ("بطاقة_ورشة_عمل_زجاجية",),
                      "بدل_حجز_ورشة", line)
        if h["booked"]:
            h["booked"] = False
            h["taken"] = max(0, h["taken"] - 1)
        elif h["taken"] < h["total"]:
            h["booked"] = True
            h["taken"] += 1
        else:
            raise SahlError("مقاعد الورشة اكتملت", line)
        fire(h, h["booked"], line)
        return h["booked"]

    def hall_value(h):
        return {"اسم": h["name"], "سعة": h["capacity"],
                "ساعات": h["hours"], "سعر_ساعة": h["price"],
                "إجمالي": hall_booking_total(h["hours"], h["price"]),
                "صورة": h["image"], "مؤكدة": h["confirmed"]}

    def b_hall(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 5, "بطاقة_حجز_قاعة_زجاجية", line)
        capacity, hours, price = int(_num(a[1])), _num(a[2]), \
            _num(a[3])
        if capacity <= 0:
            raise SahlError("سعة القاعة لازم تكون موجبة", line)
        if not 0 < hours <= 24:
            raise SahlError("ساعات حجز القاعة لازم 1..24", line)
        if price < 0:
            raise SahlError(
                "سعر ساعة القاعة ماينفعش يكون سالباً", line)
        show(f"[بطاقة حجز قاعة زجاجية: {_text(a[0])}]")
        return handle("بطاقة_حجز_قاعة_زجاجية", name=_text(a[0]),
                      capacity=capacity, hours=_norm(hours),
                      price=_norm(price),
                      image=_text(a[4]) if len(a) > 4 else "",
                      confirmed=False, __cb=cb)

    def b_hall_toggle(a, line):
        arity(a, 1, 1, "بدل_تأكيد_قاعة", line)
        h = as_handle(a[0], ("بطاقة_حجز_قاعة_زجاجية",),
                      "بدل_تأكيد_قاعة", line)
        h["confirmed"] = not h["confirmed"]
        fire(h, h["confirmed"], line)
        return h["confirmed"]

    def board(kind, label, validate):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 1, kind, line)
            items = validate(a[0], line)
            show(f"[{label}: {len(items)} عنصر]")
            return handle(kind, items=items, __cb=cb)
        return make

    def board_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return [dict(x) for x in h["items"]]
        return fn

    def b_maintenance_done(a, line):
        arity(a, 2, 2, "أكمل_صيانة_منزلية", line)
        h = as_handle(a[0], ("لوحة_صيانة_منزلية",),
                      "أكمل_صيانة_منزلية", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "بند صيانة")
        item = h["items"][idx]
        if item["مر_أيام"] != 0:
            item["مر_أيام"] = 0
            item["مستحقة"] = False
            item["باقي_أيام"] = item["كل_أيام"]
            fire(h, [dict(x) for x in h["items"]], line)
        return [dict(x) for x in h["items"]]

    def saving_value(h):
        left = _round2(max(0.0, h["goal"] - h["saved"]))
        return {"اسم": h["name"], "هدف": h["goal"],
                "أسابيع": h["weeks"], "مدخر": h["saved"],
                "متبقي": left,
                "أسبوعي_مطلوب": weekly_saving_needed(
                    h["goal"], h["saved"], h["weeks"]),
                "نسبة": habit_month_percent(h["saved"], h["goal"])}

    def b_saving(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "مخطط_ادخار_أسبوعي", line)
        goal, weeks = _num(a[1]), int(_num(a[2]))
        if goal <= 0:
            raise SahlError("هدف الادخار لازم يكون موجباً", line)
        if not 1 <= weeks <= 260:
            raise SahlError("أسابيع الادخار لازم 1..260", line)
        saved = _num(a[3]) if len(a) > 3 else 0
        if saved < 0 or saved > goal:
            raise SahlError("المدخر مش صالح", line)
        show(f"[مخطط ادخار أسبوعي: {_text(a[0])}]")
        return handle("مخطط_ادخار_أسبوعي", name=_text(a[0]),
                      goal=_norm(goal), weeks=weeks,
                      saved=_norm(saved), __cb=cb)

    def b_saving_add(a, line):
        arity(a, 2, 2, "ضف_ادخار_أسبوعي", line)
        h = as_handle(a[0], ("مخطط_ادخار_أسبوعي",),
                      "ضف_ادخار_أسبوعي", line)
        amount = _num(a[1])
        if amount <= 0:
            raise SahlError(
                "مبلغ الادخار لازم يكون موجباً", line)
        new = min(h["goal"], _round2(h["saved"] + amount))
        if new != h["saved"]:
            h["saved"] = new
            fire(h, saving_value(h), line)
        return saving_value(h)

    def habit_value(h):
        return {"اسم": h["name"], "أيام_شهر": h["days"],
                "منجزة": sorted(h["done"]),
                "عدد": len(h["done"]),
                "نسبة": habit_month_percent(len(h["done"]),
                                            h["days"])}

    def b_habit(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "متتبع_عادات_شهرية", line)
        days = int(_num(a[1]))
        if not 28 <= days <= 31:
            raise SahlError("أيام شهر العادات لازم 28..31", line)
        done = set()
        if len(a) > 2 and a[2] is not None:
            if not isinstance(a[2], (list, tuple)):
                raise SahlError(
                    "أيام العادات المنجزة لازم قائمة", line)
            for v in a[2]:
                day = int(_num(v))
                if not 1 <= day <= days:
                    raise SahlError(
                        "يوم العادة لازم جوه الشهر", line)
                done.add(day)
        show(f"[متتبع عادات شهرية: {_text(a[0])}]")
        return handle("متتبع_عادات_شهرية", name=_text(a[0]),
                      days=days, done=done, __cb=cb)

    def b_habit_toggle(a, line):
        arity(a, 2, 2, "بدل_يوم_عادة_شهرية", line)
        h = as_handle(a[0], ("متتبع_عادات_شهرية",),
                      "بدل_يوم_عادة_شهرية", line)
        day = int(_num(a[1]))
        if not 1 <= day <= h["days"]:
            raise SahlError("يوم العادة لازم جوه الشهر", line)
        if day in h["done"]:
            h["done"].discard(day)
        else:
            h["done"].add(day)
        out = habit_value(h)
        fire(h, out, line)
        return out

    def sleep_value(h):
        return {"هدف": h["goal"], "ليالي": list(h["nights"]),
                "متوسط": sleep_week_average(h["nights"]),
                "ليالي_هدف": sum(1 for v in h["nights"]
                                   if v >= h["goal"])}

    def b_sleep(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "لوحة_نوم_أسبوعي", line)
        goal = _num(a[0])
        if not 0 < goal <= 16:
            raise SahlError("هدف النوم لازم 1..16 ساعة", line)
        nights = [0] * 7
        if len(a) > 1 and a[1] is not None:
            raw = _items(a[1], 7, 7, "لوحة_نوم_أسبوعي", line)
            nights = [_norm(_num(v)) for v in raw]
            if any(v < 0 or v > 16 for v in nights):
                raise SahlError(
                    "ساعات النوم لازم 0..16", line)
        show("[لوحة نوم أسبوعي]")
        return handle("لوحة_نوم_أسبوعي", goal=_norm(goal),
                      nights=nights, __cb=cb)

    def b_sleep_set(a, line):
        arity(a, 3, 3, "عين_ليلة_نوم", line)
        h = as_handle(a[0], ("لوحة_نوم_أسبوعي",),
                      "عين_ليلة_نوم", line)
        idx = max(0, min(6, int(_num(a[1]))))
        hours = _num(a[2])
        if hours < 0 or hours > 16:
            raise SahlError("ساعات النوم لازم 0..16", line)
        if h["nights"][idx] != _norm(hours):
            h["nights"][idx] = _norm(hours)
            fire(h, sleep_value(h), line)
        return sleep_value(h)

    def train_value(h):
        return {"من": h["from_city"], "إلى": h["to_city"],
                "سعر": h["price"], "مقاعد": h["seats"],
                "إجمالي": train_ticket_total(h["price"], h["seats"]),
                "صورة": h["image"], "محجوزة": h["booked"]}

    def b_train(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 5, "بطاقة_تذكرة_قطار_زجاجية", line)
        price = _num(a[2])
        if price < 0:
            raise SahlError(
                "سعر تذكرة القطار ماينفعش يكون سالباً", line)
        seats = int(_num(a[3])) if len(a) > 3 else 1
        if not 1 <= seats <= 10:
            raise SahlError("مقاعد القطار لازم 1..10", line)
        show(f"[بطاقة تذكرة قطار زجاجية: {_text(a[0])}]")
        return handle("بطاقة_تذكرة_قطار_زجاجية",
                      from_city=_text(a[0]), to_city=_text(a[1]),
                      price=_norm(price), seats=seats,
                      image=_text(a[4]) if len(a) > 4 else "",
                      booked=False, __cb=cb)

    def b_train_toggle(a, line):
        arity(a, 1, 1, "بدل_حجز_قطار", line)
        h = as_handle(a[0], ("بطاقة_تذكرة_قطار_زجاجية",),
                      "بدل_حجز_قطار", line)
        h["booked"] = not h["booked"]
        fire(h, h["booked"], line)
        return h["booked"]

    def b_review_toggle(a, line):
        arity(a, 2, 2, "بدل_تم_مراجعة", line)
        h = as_handle(a[0], ("قائمة_مراجعة_امتحان",),
                      "بدل_تم_مراجعة", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "عنصر مراجعة")
        h["items"][idx]["تم"] = not h["items"][idx]["تم"]
        out = [dict(x) for x in h["items"]]
        fire(h, out, line)
        return out

    def b_grade_set(a, line):
        arity(a, 3, 3, "عين_درجة_مادة", line)
        h = as_handle(a[0], ("لوحة_درجات_مواد",),
                      "عين_درجة_مادة", line)
        grade = _num(a[2])
        if grade < 0 or grade > 100:
            raise SahlError("درجة المادة لازم 0..100", line)
        idx = index_of([x["اسم"] for x in h["items"]], a[1],
                       line, "مادة")
        item = h["items"][idx]
        if item["درجة"] != _norm(grade):
            item["درجة"] = _norm(grade)
            fire(h, [dict(x) for x in h["items"]], line)
        return [dict(x) for x in h["items"]]

    def bundle_value(h):
        return {"اسم": h["name"], "كلية": h["total"],
                "مستخدمة": h["used"],
                "باقية": internet_bundle_left(h["total"], h["used"]),
                "نسبة_مستخدمة": habit_month_percent(h["used"],
                                                    h["total"]),
                "سعر": h["price"],
                "سعر_جيجا": _round2(h["price"] / h["total"])
                if h["total"] else 0}

    def b_bundle(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_باقة_انترنت_زجاجية", line)
        total, used = _num(a[1]), _num(a[2])
        if total <= 0 or used < 0 or used > total:
            raise SahlError("جيجا باقة الانترنت مش صالحة", line)
        price = _num(a[3]) if len(a) > 3 else 0
        if price < 0:
            raise SahlError(
                "سعر الباقة ماينفعش يكون سالباً", line)
        show(f"[بطاقة باقة انترنت زجاجية: {_text(a[0])}]")
        return handle("بطاقة_باقة_انترنت_زجاجية", name=_text(a[0]),
                      total=_norm(total), used=_norm(used),
                      price=_norm(price), __cb=cb)

    def b_bundle_use(a, line):
        arity(a, 2, 2, "استهلك_جيجا_باقة", line)
        h = as_handle(a[0], ("بطاقة_باقة_انترنت_زجاجية",),
                      "استهلك_جيجا_باقة", line)
        amount = _num(a[1])
        if amount <= 0:
            raise SahlError(
                "الجيجا المستهلكة لازم تكون موجبة", line)
        new = min(h["total"], _round2(h["used"] + amount))
        if new != h["used"]:
            h["used"] = new
            fire(h, bundle_value(h), line)
        return bundle_value(h)

    def getter(kind, name, key="value"):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return copy_value(
                as_handle(a[0], (kind,), name, line)[key])
        return fn

    def value_of(kind, name, build):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return build(as_handle(a[0], (kind,), name, line))
        return fn

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    builtins = {
        "رسم_أعمدة_لوغاريتمية": chart(
            "رسم_أعمدة_لوغاريتمية", "أعمدة لوغاريتمية",
            validate_log_bars),
        "log_bar_chart": chart("رسم_أعمدة_لوغاريتمية",
                               "أعمدة لوغاريتمية", validate_log_bars),
        "رسم_متوسط_متحرك": b_moving,
        "moving_average_chart": b_moving,
        "رسم_نقاط_زمنية": chart("رسم_نقاط_زمنية", "نقاط زمنية",
                                 validate_timeline),
        "timeline_dots_chart": chart("رسم_نقاط_زمنية",
                                     "نقاط زمنية", validate_timeline),
        "رسم_شريط_حصص_مقسم": chart("رسم_شريط_حصص_مقسم",
                                    "شريط حصص مقسم", validate_shares),
        "segmented_share_bar": chart("رسم_شريط_حصص_مقسم",
                                     "شريط حصص مقسم", validate_shares),
        "منتقي_خط_عربي_واجهة": option_picker(
            "منتقي_خط_عربي_واجهة", [n for n, _p, _w in ARABIC_FONTS],
            "هادي", norm_font, "منتقي خط عربي"),
        "arabic_font_picker": option_picker(
            "منتقي_خط_عربي_واجهة", [n for n, _p, _w in ARABIC_FONTS],
            "هادي", norm_font, "منتقي خط عربي"),
        "منتقي_تباعد_بطاقات": option_picker(
            "منتقي_تباعد_بطاقات", [n for n, _d in CARD_SPACINGS],
            "متوازن", norm_spacing, "منتقي تباعد بطاقات"),
        "card_spacing_picker": option_picker(
            "منتقي_تباعد_بطاقات", [n for n, _d in CARD_SPACINGS],
            "متوازن", norm_spacing, "منتقي تباعد بطاقات"),
        "حقل_معرف_طالب": b_student, "student_id_input": b_student,
        "حقل_وزن_جسم": b_weight, "body_weight_input": b_weight,
        "منتقي_حجم_أيقونة_واجهة": option_picker(
            "منتقي_حجم_أيقونة_واجهة", [n for n, _d in ICON_SIZES],
            "عادية", norm_icon, "منتقي حجم أيقونة"),
        "icon_size_picker": option_picker(
            "منتقي_حجم_أيقونة_واجهة", [n for n, _d in ICON_SIZES],
            "عادية", norm_icon, "منتقي حجم أيقونة"),
        "منتقي_سرعة_حركة_واجهة": option_picker(
            "منتقي_سرعة_حركة_واجهة", [n for n, _m in MOTION_SPEEDS],
            "عادية", norm_motion, "منتقي سرعة حركة"),
        "motion_speed_picker": option_picker(
            "منتقي_سرعة_حركة_واجهة", [n for n, _m in MOTION_SPEEDS],
            "عادية", norm_motion, "منتقي سرعة حركة"),
        "بطاقة_ورشة_عمل_زجاجية": b_workshop,
        "glass_workshop_card": b_workshop,
        "بطاقة_حجز_قاعة_زجاجية": b_hall,
        "glass_hall_booking_card": b_hall,
        "لوحة_صيانة_منزلية": board(
            "لوحة_صيانة_منزلية", "لوحة صيانة منزلية",
            validate_maintenance),
        "home_maintenance_board": board(
            "لوحة_صيانة_منزلية", "لوحة صيانة منزلية",
            validate_maintenance),
        "مخطط_ادخار_أسبوعي": b_saving,
        "weekly_saving_plan": b_saving,
        "متتبع_عادات_شهرية": b_habit,
        "monthly_habit_tracker": b_habit,
        "لوحة_نوم_أسبوعي": b_sleep, "sleep_week_board": b_sleep,
        "بطاقة_تذكرة_قطار_زجاجية": b_train,
        "glass_train_ticket_card": b_train,
        "قائمة_مراجعة_امتحان": board(
            "قائمة_مراجعة_امتحان", "قائمة مراجعة امتحان",
            validate_exam_review),
        "exam_review_list": board(
            "قائمة_مراجعة_امتحان", "قائمة مراجعة امتحان",
            validate_exam_review),
        "لوحة_درجات_مواد": board("لوحة_درجات_مواد",
                                  "لوحة درجات مواد", validate_grades),
        "subject_grades_board": board(
            "لوحة_درجات_مواد", "لوحة درجات مواد", validate_grades),
        "بطاقة_باقة_انترنت_زجاجية": b_bundle,
        "glass_internet_bundle_card": b_bundle,
        "قيمة_أعمدة_لوغاريتمية": chart_value(
            "رسم_أعمدة_لوغاريتمية", "قيمة_أعمدة_لوغاريتمية"),
        "حدث_أعمدة_لوغاريتمية": chart_update(
            "رسم_أعمدة_لوغاريتمية", "حدث_أعمدة_لوغاريتمية",
            validate_log_bars),
        "أعلى_عمود_لوغاريتمي": b_log_top,
        "قيمة_متوسط_متحرك": chart_value("رسم_متوسط_متحرك",
                                         "قيمة_متوسط_متحرك"),
        "حدث_متوسط_متحرك": b_moving_update,
        "آخر_متوسط_متحرك": b_moving_last,
        "قيمة_نقاط_زمنية": chart_value("رسم_نقاط_زمنية",
                                        "قيمة_نقاط_زمنية"),
        "حدث_نقاط_زمنية": chart_update("رسم_نقاط_زمنية",
                                        "حدث_نقاط_زمنية",
                                        validate_timeline),
        "أقرب_حدث_زمني": b_timeline_next,
        "قيمة_حصص_مقسم": chart_value("رسم_شريط_حصص_مقسم",
                                       "قيمة_حصص_مقسم"),
        "حدث_حصص_مقسم": chart_update("رسم_شريط_حصص_مقسم",
                                       "حدث_حصص_مقسم",
                                       validate_shares),
        "أكبر_حصة_مقسمة": b_shares_top,
        "قيمة_خط_عربي": getter("منتقي_خط_عربي_واجهة",
                                "قيمة_خط_عربي"),
        "عين_خط_عربي": option_set("منتقي_خط_عربي_واجهة",
                                   "عين_خط_عربي", norm_font),
        "ملف_خط_منتقي": lambda a, line: arabic_font_profile(
            getter("منتقي_خط_عربي_واجهة", "ملف_خط_منتقي")(a, line)),
        "قيمة_تباعد_بطاقات": getter("منتقي_تباعد_بطاقات",
                                     "قيمة_تباعد_بطاقات"),
        "عين_تباعد_بطاقات": option_set("منتقي_تباعد_بطاقات",
                                        "عين_تباعد_بطاقات",
                                        norm_spacing),
        "تباعد_بطاقات_منتقي": lambda a, line: card_spacing_dp(
            getter("منتقي_تباعد_بطاقات",
                   "تباعد_بطاقات_منتقي")(a, line)),
        "قيمة_معرف_طالب": getter("حقل_معرف_طالب", "قيمة_معرف_طالب"),
        "عين_معرف_طالب": b_student_set,
        "هل_معرف_طالب_صحيح": lambda a, line: is_valid_student_id(
            getter("حقل_معرف_طالب", "هل_معرف_طالب_صحيح")(a, line)),
        "قيمة_وزن_جسم": value_of("حقل_وزن_جسم", "قيمة_وزن_جسم",
                                  weight_value),
        "عين_وزن_جسم": b_weight_set,
        "مؤشر_وزن_حقل": lambda a, line: value_of(
            "حقل_وزن_جسم", "مؤشر_وزن_حقل", weight_value)(a, line)["مؤشر"],
        "قيمة_حجم_أيقونة": getter("منتقي_حجم_أيقونة_واجهة",
                                   "قيمة_حجم_أيقونة"),
        "عين_حجم_أيقونة": option_set("منتقي_حجم_أيقونة_واجهة",
                                      "عين_حجم_أيقونة", norm_icon),
        "مقاس_أيقونة_منتقي": lambda a, line: icon_size_dp(
            getter("منتقي_حجم_أيقونة_واجهة",
                   "مقاس_أيقونة_منتقي")(a, line)),
        "قيمة_سرعة_حركة": getter("منتقي_سرعة_حركة_واجهة",
                                  "قيمة_سرعة_حركة"),
        "عين_سرعة_حركة": option_set("منتقي_سرعة_حركة_واجهة",
                                     "عين_سرعة_حركة", norm_motion),
        "مدة_حركة_منتقي": lambda a, line: motion_duration_ms(
            getter("منتقي_سرعة_حركة_واجهة",
                   "مدة_حركة_منتقي")(a, line)),
        "قيمة_ورشة_عمل": value_of("بطاقة_ورشة_عمل_زجاجية",
                                   "قيمة_ورشة_عمل", workshop_value),
        "بدل_حجز_ورشة": b_workshop_toggle,
        "مقاعد_ورشة_بطاقة": lambda a, line: value_of(
            "بطاقة_ورشة_عمل_زجاجية", "مقاعد_ورشة_بطاقة",
            workshop_value)(a, line)["باقية"],
        "قيمة_حجز_قاعة": value_of("بطاقة_حجز_قاعة_زجاجية",
                                   "قيمة_حجز_قاعة", hall_value),
        "بدل_تأكيد_قاعة": b_hall_toggle,
        "سعر_قاعة_بطاقة": lambda a, line: value_of(
            "بطاقة_حجز_قاعة_زجاجية", "سعر_قاعة_بطاقة",
            hall_value)(a, line)["إجمالي"],
        "قيمة_صيانة_منزلية": board_value("لوحة_صيانة_منزلية",
                                          "قيمة_صيانة_منزلية"),
        "أكمل_صيانة_منزلية": b_maintenance_done,
        "عدد_صيانة_مستحقة": lambda a, line: sum(
            1 for x in board_value("لوحة_صيانة_منزلية",
                                   "عدد_صيانة_مستحقة")(a, line)
            if x["مستحقة"]),
        "قيمة_ادخار_أسبوعي": value_of("مخطط_ادخار_أسبوعي",
                                       "قيمة_ادخار_أسبوعي",
                                       saving_value),
        "ضف_ادخار_أسبوعي": b_saving_add,
        "متبقي_ادخار_أسبوعي": lambda a, line: value_of(
            "مخطط_ادخار_أسبوعي", "متبقي_ادخار_أسبوعي",
            saving_value)(a, line)["متبقي"],
        "قيمة_عادات_شهرية": value_of("متتبع_عادات_شهرية",
                                      "قيمة_عادات_شهرية", habit_value),
        "بدل_يوم_عادة_شهرية": b_habit_toggle,
        "نسبة_عادات_متتبع": lambda a, line: value_of(
            "متتبع_عادات_شهرية", "نسبة_عادات_متتبع",
            habit_value)(a, line)["نسبة"],
        "قيمة_نوم_أسبوعي": value_of("لوحة_نوم_أسبوعي",
                                     "قيمة_نوم_أسبوعي", sleep_value),
        "عين_ليلة_نوم": b_sleep_set,
        "متوسط_نوم_لوحة": lambda a, line: value_of(
            "لوحة_نوم_أسبوعي", "متوسط_نوم_لوحة",
            sleep_value)(a, line)["متوسط"],
        "قيمة_تذكرة_قطار": value_of("بطاقة_تذكرة_قطار_زجاجية",
                                     "قيمة_تذكرة_قطار", train_value),
        "بدل_حجز_قطار": b_train_toggle,
        "سعر_قطار_بطاقة": lambda a, line: value_of(
            "بطاقة_تذكرة_قطار_زجاجية", "سعر_قطار_بطاقة",
            train_value)(a, line)["إجمالي"],
        "قيمة_مراجعة_امتحان": board_value("قائمة_مراجعة_امتحان",
                                           "قيمة_مراجعة_امتحان"),
        "بدل_تم_مراجعة": b_review_toggle,
        "عدد_تم_مراجعة": lambda a, line: sum(
            1 for x in board_value("قائمة_مراجعة_امتحان",
                                   "عدد_تم_مراجعة")(a, line)
            if x["تم"]),
        "نسبة_مراجعة_قائمة": lambda a, line: exam_review_percent(
            sum(1 for x in board_value("قائمة_مراجعة_امتحان",
                                       "نسبة_مراجعة_قائمة")(a, line)
                if x["تم"]),
            len(board_value("قائمة_مراجعة_امتحان",
                            "نسبة_مراجعة_قائمة")(a, line))),
        "قيمة_درجات_مواد": board_value("لوحة_درجات_مواد",
                                        "قيمة_درجات_مواد"),
        "عين_درجة_مادة": b_grade_set,
        "متوسط_درجات_لوحة": lambda a, line: subject_grades_average(
            board_value("لوحة_درجات_مواد",
                        "متوسط_درجات_لوحة")(a, line)),
        "قيمة_باقة_انترنت": value_of("بطاقة_باقة_انترنت_زجاجية",
                                      "قيمة_باقة_انترنت", bundle_value),
        "استهلك_جيجا_باقة": b_bundle_use,
        "جيجا_باقة_بطاقة": lambda a, line: value_of(
            "بطاقة_باقة_انترنت_زجاجية", "جيجا_باقة_بطاقة",
            bundle_value)(a, line)["باقية"],
        "مقياس_لوغاريتمي": pure(log_scale, 2, 2, "مقياس_لوغاريتمي"),
        "متوسطات_متحركة": pure(moving_averages, 2, 2,
                                "متوسطات_متحركة"),
        "ترتيب_أحداث_زمنية": pure(timeline_titles, 1, 1,
                                   "ترتيب_أحداث_زمنية"),
        "حصص_نسبية": pure(share_percents, 1, 1, "حصص_نسبية"),
        "ملف_خط_عربي": pure(arabic_font_profile, 1, 1, "ملف_خط_عربي"),
        "تباعد_بطاقات_قيمة": pure(card_spacing_dp, 1, 1,
                                   "تباعد_بطاقات_قيمة"),
        "نظف_معرف_طالب": pure(normalize_student_id, 1, 1,
                               "نظف_معرف_طالب"),
        "هل_معرف_طالب": pure(is_valid_student_id, 1, 1,
                              "هل_معرف_طالب"),
        "مؤشر_كتلة_جسم": pure(body_mass_index, 2, 2, "مؤشر_كتلة_جسم"),
        "وصف_وزن_جسم": pure(body_weight_label, 1, 1, "وصف_وزن_جسم"),
        "مقاس_أيقونة_واجهة": pure(icon_size_dp, 1, 1,
                                   "مقاس_أيقونة_واجهة"),
        "مدة_حركة_واجهة": pure(motion_duration_ms, 1, 1,
                                "مدة_حركة_واجهة"),
        "مقاعد_ورشة_باقية": pure(workshop_seats_left, 2, 2,
                                  "مقاعد_ورشة_باقية"),
        "إجمالي_حجز_قاعة": pure(hall_booking_total, 2, 2,
                                 "إجمالي_حجز_قاعة"),
        "صيانة_مستحقة_عدد": pure(maintenance_due_count, 1, 1,
                                  "صيانة_مستحقة_عدد"),
        "ادخار_أسبوعي_مطلوب": pure(weekly_saving_needed, 3, 3,
                                    "ادخار_أسبوعي_مطلوب"),
        "نسبة_عادات_شهرية": pure(habit_month_percent, 2, 2,
                                  "نسبة_عادات_شهرية"),
        "متوسط_نوم_أسبوعي": pure(sleep_week_average, 1, 1,
                                  "متوسط_نوم_أسبوعي"),
        "سعر_تذكرة_قطار": pure(train_ticket_total, 2, 2,
                                "سعر_تذكرة_قطار"),
        "نسبة_مراجعة_امتحان": pure(exam_review_percent, 2, 2,
                                    "نسبة_مراجعة_امتحان"),
        "متوسط_درجات_مواد": pure(subject_grades_average, 1, 1,
                                  "متوسط_درجات_مواد"),
        "جيجا_باقة_باقية": pure(internet_bundle_left, 2, 2,
                                 "جيجا_باقة_باقية"),
        "مكونات_أندرويد_أي": pure(
            lambda: list(ANDROID_AE_COMPONENTS), 0, 0,
            "مكونات_أندرويد_أي"),
    }
    # أسماء إنجليزية للدوال غير الحاوية
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins:
            builtins[en] = builtins[ar]
    return builtins
