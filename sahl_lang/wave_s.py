"""موجة S — أندرويد وتصميم: رسوم رصاصة هدف ومنحدر ودمبل
وأعمدة نقطية، منتقيات منطقة زمنية ولغة واجهة ونظام وحدات
وتباين، لوحة رمز سري وحقل رمز ترويجي، وبطاقات زجاجية
وصفة وفندق ودورة ومحفظة ورحلة طيران وطلب.
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveS.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
الوصفة والفندق والدورة والمحفظة والرحلة والطلب حالة
وحسابات محلية من بيانات معطاة، مش حجز ولا دفع ولا تتبع
ولا بنك حقيقي. لوحة الرمز حالة إدخال مقنعة بس، مش
مصادقة ولا تخزين آمن — للمصادقة استعمل البصمة/التخزين
الآمن. المناطق الزمنية قائمة ثابتة بإزاحات قياسية من
غير توقيت صيفي. الزجاج تدرج شفاف بلمعة وحدود،
والضبابية الخلفية الحقيقية في زجاج_سائل (موجة 13)
على API 31+.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_S_ARITY", "WAVE_S_CONTAINER", "check_wave_s",
           "make_wave_s_builtins", "bullet_attainment",
           "slope_change", "dumbbell_range", "timezone_offset",
           "language_direction", "convert_unit_system",
           "normalize_promo", "is_valid_promo",
           "flight_duration_minutes", "order_progress",
           "validate_bullet", "validate_slope",
           "validate_dumbbell", "validate_lollipop",
           "ANDROID_S_COMPONENTS", "TIMEZONES", "LANGUAGES",
           "UNIT_SYSTEMS", "CONTRASTS", "ORDER_STATUSES"]

# (رمز, اسم عربي, إزاحة قياسية بالدقائق من UTC — من غير صيفي)
TIMEZONES = [("Africa/Cairo", "القاهرة", 120),
             ("Asia/Riyadh", "الرياض", 180),
             ("Asia/Dubai", "دبي", 240),
             ("Asia/Kuwait", "الكويت", 180),
             ("Europe/London", "لندن", 0),
             ("Europe/Paris", "باريس", 60),
             ("America/New_York", "نيويورك", -300),
             ("Asia/Tokyo", "طوكيو", 540)]
LANGUAGES = [("ar-EG", "عربي مصري", "rtl"),
             ("ar", "عربي", "rtl"),
             ("en", "English", "ltr"),
             ("fr", "Français", "ltr"),
             ("de", "Deutsch", "ltr"),
             ("es", "Español", "ltr")]
UNIT_SYSTEMS = [("metric", "متري"), ("imperial", "إمبراطوري")]
CONTRASTS = [("عادي", 1), ("عالي", 1.25), ("أقصى", 1.5)]
ORDER_STATUSES = ["اتأكد", "بيتجهز", "في الطريق", "اتسلم"]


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
        return float(str(v).strip())
    except (ValueError, TypeError):
        return 0.0


def _norm(v):
    return int(v) if float(v) == int(v) and abs(v) < 9e15 else float(v)


def _round1(v):
    return _norm(math.floor(v * 10 + 0.5) / 10)


def _clamp(value, lo, hi):
    lo, hi = _num(lo), _num(hi)
    if lo > hi:
        lo, hi = hi, lo
    return _norm(max(lo, min(hi, _num(value))))


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def bullet_attainment(value, target):
    """نسبة تحقيق الهدف ٪ مقربة لخانة؛ هدف غير موجب = 0."""
    goal = _num(target)
    if goal <= 0:
        return 0
    return _round1(max(0.0, _num(value)) / goal * 100)


def slope_change(before, after):
    """فرق المنحدر: بعد ناقص قبل، مقرب لخانة."""
    return _round1(_num(after) - _num(before))


def dumbbell_range(low, high):
    """مدى الدمبل: الفرق المطلق بين الطرفين مقرب لخانة."""
    return _round1(abs(_num(high) - _num(low)))


def timezone_offset(zone):
    """إزاحة قياسية بالدقائق من UTC؛ المجهولة = 9999."""
    wanted = _text(zone).strip()
    for code, _name, offset in TIMEZONES:
        if code == wanted:
            return offset
    return 9999


def language_direction(lang):
    """اتجاه اللغة rtl/ltr؛ المجهولة = \"\"."""
    wanted = _text(lang).strip()
    for code, _name, direction in LANGUAGES:
        if code == wanted:
            return direction
    return ""


def convert_unit_system(value, kind):
    """تحويل بين النظامين: km_mi/mi_km/kg_lb/lb_kg/c_f/f_c."""
    amount = _num(value)
    mode = _text(kind).strip().lower()
    if mode == "km_mi":
        return _norm(math.floor(amount * 0.621371 * 100 + 0.5) / 100)
    if mode == "mi_km":
        return _norm(math.floor(amount / 0.621371 * 100 + 0.5) / 100)
    if mode == "kg_lb":
        return _norm(math.floor(amount * 2.20462 * 100 + 0.5) / 100)
    if mode == "lb_kg":
        return _norm(math.floor(amount / 2.20462 * 100 + 0.5) / 100)
    if mode == "c_f":
        return _round1(amount * 9 / 5 + 32)
    if mode == "f_c":
        return _round1((amount - 32) * 5 / 9)
    return 0


_PROMO_RE = re.compile(r"[A-Z0-9]{4,12}")


def normalize_promo(value):
    """ينضف رمزاً ترويجياً: مسافات وشرطات بره وحروف كبيرة."""
    return re.sub(r"[\s\-_]", "", _text(value)).upper()


def is_valid_promo(value):
    return bool(_PROMO_RE.fullmatch(normalize_promo(value)))


def _time_minutes(value):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", _text(value).strip())
    if not m:
        return -1
    hours, minutes = int(m.group(1)), int(m.group(2))
    if hours > 23 or minutes > 59:
        return -1
    return hours * 60 + minutes


def flight_duration_minutes(depart, arrive):
    """مدة رحلة بالدقائق مع عبور منتصف الليل؛ الغلط = -1."""
    start, end = _time_minutes(depart), _time_minutes(arrive)
    if start < 0 or end < 0:
        return -1
    if end < start:
        end += 1440
    return end - start


def order_progress(status):
    """نسبة تقدم حالة الطلب ٪؛ المجهولة = -1."""
    wanted = _text(status).strip()
    if wanted not in ORDER_STATUSES:
        return -1
    return _round1((ORDER_STATUSES.index(wanted) + 1)
                   / len(ORDER_STATUSES) * 100)


# ---------------- تحقق مدخلات المكونات ----------------
def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def _rows(value, lo, hi, label, line, fields):
    """صفوف {عنوان + حقول رقمية} أو قوائم موضعية بنفس الترتيب."""
    out, titles = [], set()
    for item in _items(value, lo, hi, label, line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            nums = [_num(item.get(ar, item.get(en, 0)))
                    for ar, en in fields]
        elif isinstance(item, (list, tuple)) \
                and len(item) >= 1 + len(fields):
            title = _text(item[0])
            nums = [_num(item[i + 1]) for i in range(len(fields))]
        else:
            raise SahlError(
                f"عنصر {label} لازم {{عنوان، "
                + "، ".join(ar for ar, _en in fields) + "}", line)
        if not title or title in titles:
            raise SahlError(
                f"عنصر {label} من غير عنوان أو عنوانه مكرر", line)
        titles.add(title)
        row = {"عنوان": title}
        for (ar, _en), amount in zip(fields, nums):
            row[ar] = _norm(amount)
        out.append(row)
    return out


def validate_bullet(value, line=None):
    rows = _rows(value, 2, 8, "رسم_رصاصة_هدف", line,
                 [("قيمة", "value"), ("هدف", "target")])
    for row in rows:
        if row["قيمة"] < 0 or row["هدف"] <= 0:
            raise SahlError(
                "رسم_رصاصة_هدف القيمة مش سالبة والهدف موجب", line)
        row["تحقق"] = bullet_attainment(row["قيمة"], row["هدف"])
    return rows


def validate_slope(value, line=None):
    rows = _rows(value, 2, 8, "رسم_منحدر", line,
                 [("قبل", "before"), ("بعد", "after")])
    for row in rows:
        row["فرق"] = slope_change(row["قبل"], row["بعد"])
    return rows


def validate_dumbbell(value, line=None):
    rows = _rows(value, 2, 8, "رسم_دمبل", line,
                 [("أدنى", "low"), ("أعلى", "high")])
    for row in rows:
        if row["أعلى"] < row["أدنى"]:
            raise SahlError(
                "رسم_دمبل الأعلى لازم أكبر من الأدنى أو يساويه", line)
        row["مدى"] = dumbbell_range(row["أدنى"], row["أعلى"])
    return rows


def validate_lollipop(value, line=None):
    rows = _rows(value, 2, 10, "رسم_أعمدة_نقطية", line,
                 [("قيمة", "value")])
    for row in rows:
        if row["قيمة"] < 0:
            raise SahlError(
                "قيم رسم_أعمدة_نقطية ماينفعش تكون سالبة", line)
    return rows


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_رصاصة", "bullet_value", "bulletValue", 1, 1),
    ("حدث_رصاصة", "update_bullet", "updateBullet", 2, 2),
    ("متوسط_تحقق_رصاصة", "bullet_average", "bulletAverage", 1, 1),
    ("قيمة_منحدر", "slope_value", "slopeValue", 1, 1),
    ("حدث_منحدر", "update_slope", "updateSlope", 2, 2),
    ("أكبر_صعود_منحدر", "slope_biggest_gain", "slopeBiggestGain", 1, 1),
    ("قيمة_دمبل", "dumbbell_value", "dumbbellValue", 1, 1),
    ("حدث_دمبل", "update_dumbbell", "updateDumbbell", 2, 2),
    ("أوسع_مدى_دمبل", "dumbbell_widest", "dumbbellWidest", 1, 1),
    ("قيمة_أعمدة_نقطية", "lollipop_value", "lollipopValue", 1, 1),
    ("حدث_أعمدة_نقطية", "update_lollipop", "updateLollipop", 2, 2),
    ("أعلى_عمود_نقطي", "lollipop_top", "lollipopTop", 1, 1),
    ("قيمة_منطقة_زمنية", "timezone_value", "timezoneValue", 1, 1),
    ("عين_منطقة_زمنية", "set_timezone", "setTimezone", 2, 2),
    ("إزاحة_منطقة_زمنية", "timezone_picker_offset",
     "timezonePickerOffset", 1, 1),
    ("قيمة_لغة_واجهة", "language_value", "languageValue", 1, 1),
    ("عين_لغة_واجهة", "set_language", "setLanguage", 2, 2),
    ("اتجاه_لغة_واجهة", "language_picker_direction",
     "languagePickerDirection", 1, 1),
    ("قيمة_نظام_وحدات", "unit_system_value", "unitSystemValue", 1, 1),
    ("عين_نظام_وحدات", "set_unit_system", "setUnitSystem", 2, 2),
    ("وحدة_مسافة_نظام", "unit_system_distance",
     "unitSystemDistance", 1, 1),
    ("قيمة_رمز_سري", "pin_value", "pinValue", 1, 1),
    ("اضغط_رقم_رمز", "press_pin_digit", "pressPinDigit", 2, 2),
    ("احذف_رقم_رمز", "backspace_pin_digit", "backspacePinDigit", 1, 1),
    ("امسح_كل_رمز", "clear_pin", "clearPin", 1, 1),
    ("هل_اكتمل_رمز", "pin_complete", "pinComplete", 1, 1),
    ("قيمة_رمز_ترويجي", "promo_value", "promoValue", 1, 1),
    ("عين_رمز_ترويجي", "set_promo", "setPromo", 2, 2),
    ("هل_رمز_ترويجي_صحيح", "promo_valid", "promoValid", 1, 1),
    ("قيمة_تباين_واجهة", "contrast_value", "contrastValue", 1, 1),
    ("عين_تباين_واجهة", "set_contrast", "setContrast", 2, 2),
    ("عامل_تباين_واجهة", "contrast_factor", "contrastFactor", 1, 1),
    ("قيمة_وصفة_زجاجية", "glass_recipe_value",
     "glassRecipeValue", 1, 1),
    ("بدل_مفضلة_وصفة", "toggle_recipe_favorite",
     "toggleRecipeFavorite", 1, 1),
    ("عين_حصص_وصفة_زجاجية", "set_glass_recipe_servings", "setGlassRecipeServings", 2, 2),
    ("قيمة_فندق_زجاجي", "glass_hotel_value", "glassHotelValue", 1, 1),
    ("عين_ليالي_فندق", "set_hotel_nights", "setHotelNights", 2, 2),
    ("إجمالي_فندق_زجاجي", "glass_hotel_total", "glassHotelTotal", 1, 1),
    ("قيمة_دورة_زجاجية", "glass_course_value",
     "glassCourseValue", 1, 1),
    ("أكمل_درس_دورة", "complete_course_lesson",
     "completeCourseLesson", 1, 1),
    ("نسبة_دورة_زجاجية", "glass_course_percent",
     "glassCoursePercent", 1, 1),
    ("قيمة_محفظة_زجاجية", "glass_wallet_value",
     "glassWalletValue", 1, 1),
    ("بدل_إخفاء_رصيد", "toggle_wallet_hidden",
     "toggleWalletHidden", 1, 1),
    ("حركة_محفظة_زجاجية", "glass_wallet_move", "glassWalletMove", 2, 2),
    ("قيمة_رحلة_زجاجية", "glass_flight_value",
     "glassFlightValue", 1, 1),
    ("مدة_رحلة_زجاجية", "glass_flight_minutes",
     "glassFlightMinutes", 1, 1),
    ("عين_مقعد_رحلة", "set_flight_seat", "setFlightSeat", 2, 2),
    ("قيمة_طلب_زجاجي", "glass_order_value", "glassOrderValue", 1, 1),
    ("قدم_حالة_طلب", "advance_order_status", "advanceOrderStatus", 1, 1),
    ("نسبة_طلب_زجاجي", "glass_order_percent", "glassOrderPercent", 1, 1),
    ("احسب_تحقق_هدف", "bullet_attainment", "bulletAttainment", 2, 2),
    ("فرق_منحدر", "slope_change", "slopeChange", 2, 2),
    ("مدى_دمبل", "dumbbell_range", "dumbbellRange", 2, 2),
    ("إزاحة_منطقة", "timezone_offset", "timezoneOffset", 1, 1),
    ("اتجاه_رمز_لغة", "language_code_direction",
     "languageCodeDirection", 1, 1),
    ("حول_وحدة_نظام", "convert_unit_system", "convertUnitSystem", 2, 2),
    ("نظف_رمز_ترويجي", "normalize_promo", "normalizePromo", 1, 1),
    ("هل_صيغة_ترويجي", "is_valid_promo", "isValidPromo", 1, 1),
    ("مدة_رحلة_دقائق", "flight_duration_minutes",
     "flightDurationMinutes", 2, 2),
    ("تقدم_حالة_طلب", "order_progress", "orderProgress", 1, 1),
    ("مكونات_أندرويد_س", "android_s_components",
     "androidSComponents", 0, 0),
]
WAVE_S_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_S_ARITY[_ar] = (_lo, _hi, f"SahlWaveS.{_java}")
    WAVE_S_ARITY[_en] = (_lo, _hi, f"SahlWaveS.{_java}")

_CONTAINER_SPECS = [
    ("رسم_رصاصة_هدف", "bullet_chart", "bulletChart"),
    ("رسم_منحدر", "slope_chart", "slopeChart"),
    ("رسم_دمبل", "dumbbell_chart", "dumbbellChart"),
    ("رسم_أعمدة_نقطية", "lollipop_chart", "lollipopChart"),
    ("منتقي_منطقة_زمنية", "timezone_picker", "timezonePicker"),
    ("منتقي_لغة_واجهة", "language_picker", "languagePicker"),
    ("منتقي_نظام_وحدات", "unit_system_picker", "unitSystemPicker"),
    ("لوحة_رمز_سري", "pin_pad", "pinPad"),
    ("حقل_رمز_ترويجي", "promo_code_input", "promoCodeInput"),
    ("منتقي_تباين_واجهة", "contrast_picker", "contrastPicker"),
    ("بطاقة_وصفة_زجاجية", "glass_recipe_card", "glassRecipeCard"),
    ("بطاقة_فندق_زجاجية", "glass_hotel_card", "glassHotelCard"),
    ("بطاقة_دورة_زجاجية", "glass_course_card", "glassCourseCard"),
    ("بطاقة_محفظة_زجاجية", "glass_wallet_card", "glassWalletCard"),
    ("بطاقة_رحلة_زجاجية", "glass_flight_card", "glassFlightCard"),
    ("بطاقة_طلب_زجاجية", "glass_order_card", "glassOrderCard"),
]
WAVE_S_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_S_CONTAINER[_ar] = f"SahlWaveS.{_java}"
    WAVE_S_CONTAINER[_en] = f"SahlWaveS.{_java}"
ANDROID_S_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_s(stmts, errors):
    """فحص دلالي للحرفيات: رسوم ومنتقيات وبطاقات زجاجية."""
    list_checks = {
        "رسم_رصاصة_هدف": validate_bullet, "bullet_chart": validate_bullet,
        "رسم_منحدر": validate_slope, "slope_chart": validate_slope,
        "رسم_دمبل": validate_dumbbell,
        "dumbbell_chart": validate_dumbbell,
        "رسم_أعمدة_نقطية": validate_lollipop,
        "lollipop_chart": validate_lollipop,
    }
    known = {
        "منتقي_منطقة_زمنية": ([c for c, _n, _o in TIMEZONES],
                               "منطقة زمنية مش معروفة"),
        "timezone_picker": ([c for c, _n, _o in TIMEZONES],
                            "منطقة زمنية مش معروفة"),
        "منتقي_لغة_واجهة": ([c for c, _n, _d in LANGUAGES],
                             "لغة واجهة مش معروفة"),
        "language_picker": ([c for c, _n, _d in LANGUAGES],
                            "لغة واجهة مش معروفة"),
        "منتقي_نظام_وحدات": ([c for c, _n in UNIT_SYSTEMS],
                              "نظام وحدات مش معروف"),
        "unit_system_picker": ([c for c, _n in UNIT_SYSTEMS],
                               "نظام وحدات مش معروف"),
        "منتقي_تباين_واجهة": ([c for c, _f in CONTRASTS],
                               "تباين مش معروف"),
        "contrast_picker": ([c for c, _f in CONTRASTS],
                            "تباين مش معروف"),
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
                if name in known and len(args) > 1:
                    lit = _literal(args[1])
                    options, label = known[name]
                    if isinstance(lit, str) and lit \
                            and lit not in options:
                        errors.append(SahlError(
                            f"{name} {label} «{lit}»", node[3]))
                if name in ("حقل_رمز_ترويجي", "promo_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_promo(lit):
                        errors.append(SahlError(
                            f"حقل_رمز_ترويجي صيغة مش صالحة «{lit}»",
                            node[3]))
                if name in ("بطاقة_رحلة_زجاجية", "glass_flight_card") \
                        and len(args) > 3:
                    depart, arrive = _literal(args[2]), _literal(args[3])
                    if isinstance(depart, str) \
                            and isinstance(arrive, str) \
                            and flight_duration_minutes(
                                depart, arrive) < 0:
                        errors.append(SahlError(
                            "بطاقة_رحلة_زجاجية وقت بصيغة HH:MM",
                            node[3]))
                if name in ("بطاقة_طلب_زجاجية", "glass_order_card") \
                        and len(args) > 2:
                    lit = _literal(args[2])
                    if isinstance(lit, str) and lit \
                            and order_progress(lit) < 0:
                        errors.append(SahlError(
                            f"بطاقة_طلب_زجاجية حالة مش معروفة «{lit}»",
                            node[3]))


def make_wave_s_builtins(out=None, call_value=None):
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
        h = {"__uis": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__uis") in kinds:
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

    # ---------- رسوم ----------
    def chart(kind, label, validate):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 1, kind, line)
            value = validate(a[0], line)
            show(f"[{label}: {len(value)} عنصر]")
            return handle(kind, value=value, __cb=cb)
        return make

    def chart_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return [dict(x) for x in h["value"]]
        return fn

    def chart_update(kind, name, validate):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            h["value"] = validate(a[1], line)
            out = [dict(x) for x in h["value"]]
            fire(h, out, line)
            return out
        return fn

    def b_bullet_average(a, line):
        arity(a, 1, 1, "متوسط_تحقق_رصاصة", line)
        h = as_handle(a[0], ("رسم_رصاصة_هدف",),
                      "متوسط_تحقق_رصاصة", line)
        return _round1(sum(r["تحقق"] for r in h["value"])
                       / len(h["value"]))

    def b_slope_gain(a, line):
        arity(a, 1, 1, "أكبر_صعود_منحدر", line)
        h = as_handle(a[0], ("رسم_منحدر",), "أكبر_صعود_منحدر", line)
        return dict(max(h["value"], key=lambda r: r["فرق"]))

    def b_dumbbell_widest(a, line):
        arity(a, 1, 1, "أوسع_مدى_دمبل", line)
        h = as_handle(a[0], ("رسم_دمبل",), "أوسع_مدى_دمبل", line)
        return dict(max(h["value"], key=lambda r: r["مدى"]))

    def b_lollipop_top(a, line):
        arity(a, 1, 1, "أعلى_عمود_نقطي", line)
        h = as_handle(a[0], ("رسم_أعمدة_نقطية",),
                      "أعلى_عمود_نقطي", line)
        return dict(max(h["value"], key=lambda r: r["قيمة"]))

    # ---------- منتقيات وحقول ----------
    def picker(kind, options, default, label, error_label):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 2, kind, line)
            value = _text(a[1]) if len(a) > 1 else default
            if value not in options:
                raise SahlError(
                    f"{kind} {error_label} «{value}»", line)
            show(f"[{label}: {_text(a[0])}]")
            return handle(kind, title=_text(a[0]), value=value,
                          __cb=cb)
        return make

    def picker_set(kind, options, name, label):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            value = options[index_of(options, a[1], line, label)] \
                if not isinstance(a[1], str) or a[1] in options \
                else None
            if value is None:
                raise SahlError(f"{name} {label} «{_text(a[1])}»", line)
            return set_value(h, "value", value, line)
        return fn

    def b_pin(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "لوحة_رمز_سري", line)
        length = int(_clamp(a[1], 4, 8)) if len(a) > 1 else 4
        show(f"[لوحة رمز سري: {_text(a[0])}]")
        return handle("لوحة_رمز_سري", title=_text(a[0]),
                      digits="", length=length, __cb=cb)

    def pin_value(h):
        return {"مقنع": "•" * len(h["digits"]),
                "عدد": len(h["digits"]), "طول": h["length"],
                "اكتمل": len(h["digits"]) >= h["length"]}

    def pin_fire(h, line):
        fire(h, pin_value(h), line)
        return pin_value(h)

    def b_pin_press(a, line):
        arity(a, 2, 2, "اضغط_رقم_رمز", line)
        h = as_handle(a[0], ("لوحة_رمز_سري",), "اضغط_رقم_رمز", line)
        digit = _text(a[1]).strip()
        if len(digit) != 1 or not digit.isdigit():
            raise SahlError("اضغط_رقم_رمز بياخد رقماً واحداً", line)
        if len(h["digits"]) < h["length"]:
            h["digits"] += digit
            return pin_fire(h, line)
        return pin_value(h)

    def b_pin_backspace(a, line):
        arity(a, 1, 1, "احذف_رقم_رمز", line)
        h = as_handle(a[0], ("لوحة_رمز_سري",), "احذف_رقم_رمز", line)
        if h["digits"]:
            h["digits"] = h["digits"][:-1]
            return pin_fire(h, line)
        return pin_value(h)

    def b_pin_clear(a, line):
        arity(a, 1, 1, "امسح_كل_رمز", line)
        h = as_handle(a[0], ("لوحة_رمز_سري",), "امسح_كل_رمز", line)
        if h["digits"]:
            h["digits"] = ""
            return pin_fire(h, line)
        return pin_value(h)

    def b_promo(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_رمز_ترويجي", line)
        value = normalize_promo(a[1]) if len(a) > 1 else ""
        if value and not is_valid_promo(value):
            raise SahlError(
                f"حقل_رمز_ترويجي صيغة مش صالحة «{value}»", line)
        show(f"[حقل رمز ترويجي: {_text(a[0])}]")
        return handle("حقل_رمز_ترويجي", title=_text(a[0]),
                      value=value, __cb=cb)

    def b_promo_set(a, line):
        arity(a, 2, 2, "عين_رمز_ترويجي", line)
        h = as_handle(a[0], ("حقل_رمز_ترويجي",),
                      "عين_رمز_ترويجي", line)
        value = normalize_promo(a[1])
        if value and not is_valid_promo(value):
            raise SahlError(
                f"عين_رمز_ترويجي صيغة مش صالحة «{value}»", line)
        return set_value(h, "value", value, line)

    # ---------- زجاج ----------
    def b_recipe(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 5, "بطاقة_وصفة_زجاجية", line)
        minutes = int(_num(a[1]))
        if minutes <= 0:
            raise SahlError("وقت الوصفة لازم يكون موجباً", line)
        servings = int(_clamp(a[3], 1, 24)) if len(a) > 3 else 2
        show(f"[بطاقة وصفة زجاجية: {_text(a[0])}]")
        return handle("بطاقة_وصفة_زجاجية", name=_text(a[0]),
                      minutes=minutes,
                      image=_text(a[2]) if len(a) > 2 else "",
                      servings=servings,
                      level=_text(a[4]) if len(a) > 4 else "سهلة",
                      favorite=False, __cb=cb)

    def recipe_value(h):
        return {"اسم": h["name"], "دقائق": h["minutes"],
                "صورة": h["image"], "حصص": h["servings"],
                "مستوى": h["level"], "مفضلة": h["favorite"]}

    def b_recipe_favorite(a, line):
        arity(a, 1, 1, "بدل_مفضلة_وصفة", line)
        h = as_handle(a[0], ("بطاقة_وصفة_زجاجية",),
                      "بدل_مفضلة_وصفة", line)
        h["favorite"] = not h["favorite"]
        fire(h, h["favorite"], line)
        return h["favorite"]

    def b_recipe_servings(a, line):
        arity(a, 2, 2, "عين_حصص_وصفة_زجاجية", line)
        h = as_handle(a[0], ("بطاقة_وصفة_زجاجية",),
                      "عين_حصص_وصفة_زجاجية", line)
        servings = int(_clamp(a[1], 1, 24))
        if h["servings"] != servings:
            h["servings"] = servings
            fire(h, recipe_value(h), line)
        return recipe_value(h)

    def b_hotel(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 5, "بطاقة_فندق_زجاجية", line)
        price = _num(a[1])
        if price < 0:
            raise SahlError("سعر الليلة ماينفعش يكون سالباً", line)
        nights = int(_clamp(a[3], 1, 60)) if len(a) > 3 else 1
        stars = _clamp(a[4], 0, 5) if len(a) > 4 else 0
        show(f"[بطاقة فندق زجاجية: {_text(a[0])}]")
        return handle("بطاقة_فندق_زجاجية", name=_text(a[0]),
                      price=_norm(price),
                      image=_text(a[2]) if len(a) > 2 else "",
                      nights=nights, stars=stars, __cb=cb)

    def hotel_value(h):
        return {"اسم": h["name"], "سعر_ليلة": h["price"],
                "صورة": h["image"], "ليالي": h["nights"],
                "نجوم": h["stars"],
                "إجمالي": _norm(h["price"] * h["nights"])}

    def b_hotel_nights(a, line):
        arity(a, 2, 2, "عين_ليالي_فندق", line)
        h = as_handle(a[0], ("بطاقة_فندق_زجاجية",),
                      "عين_ليالي_فندق", line)
        nights = int(_clamp(a[1], 1, 60))
        if h["nights"] != nights:
            h["nights"] = nights
            fire(h, hotel_value(h), line)
        return hotel_value(h)

    def b_course(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_دورة_زجاجية", line)
        total = int(_num(a[1]))
        if total <= 0:
            raise SahlError("عدد دروس الدورة لازم يكون موجباً", line)
        done = int(_clamp(a[2], 0, total)) if len(a) > 2 else 0
        show(f"[بطاقة دورة زجاجية: {_text(a[0])}]")
        return handle("بطاقة_دورة_زجاجية", name=_text(a[0]),
                      total=total, done=done,
                      image=_text(a[3]) if len(a) > 3 else "",
                      __cb=cb)

    def course_value(h):
        return {"اسم": h["name"], "دروس": h["total"],
                "منجز": h["done"], "صورة": h["image"],
                "نسبة": _round1(h["done"] / h["total"] * 100)}

    def b_course_complete(a, line):
        arity(a, 1, 1, "أكمل_درس_دورة", line)
        h = as_handle(a[0], ("بطاقة_دورة_زجاجية",),
                      "أكمل_درس_دورة", line)
        if h["done"] < h["total"]:
            h["done"] += 1
            fire(h, course_value(h), line)
        return course_value(h)

    def b_wallet(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "بطاقة_محفظة_زجاجية", line)
        show(f"[بطاقة محفظة زجاجية: {_text(a[0])}]")
        return handle("بطاقة_محفظة_زجاجية", name=_text(a[0]),
                      balance=_norm(_num(a[1])),
                      currency=_text(a[2]) if len(a) > 2 else "ج.م",
                      hidden=False, __cb=cb)

    def wallet_value(h):
        return {"اسم": h["name"], "رصيد": h["balance"],
                "عملة": h["currency"], "مخفي": h["hidden"],
                "عرض": "••••" if h["hidden"]
                else f"{_text(h['balance'])} {h['currency']}"}

    def b_wallet_hidden(a, line):
        arity(a, 1, 1, "بدل_إخفاء_رصيد", line)
        h = as_handle(a[0], ("بطاقة_محفظة_زجاجية",),
                      "بدل_إخفاء_رصيد", line)
        h["hidden"] = not h["hidden"]
        fire(h, h["hidden"], line)
        return h["hidden"]

    def b_wallet_move(a, line):
        arity(a, 2, 2, "حركة_محفظة_زجاجية", line)
        h = as_handle(a[0], ("بطاقة_محفظة_زجاجية",),
                      "حركة_محفظة_زجاجية", line)
        delta = _num(a[1])
        if delta != 0:
            h["balance"] = _norm(h["balance"] + delta)
            fire(h, wallet_value(h), line)
        return wallet_value(h)

    def b_flight(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 6, "بطاقة_رحلة_زجاجية", line)
        minutes = flight_duration_minutes(a[2], a[3])
        if minutes < 0:
            raise SahlError(
                "بطاقة_رحلة_زجاجية وقت بصيغة HH:MM", line)
        show(f"[بطاقة رحلة زجاجية: {_text(a[0])}]")
        return handle("بطاقة_رحلة_زجاجية", route=_text(a[0]),
                      airline=_text(a[1]), depart=_text(a[2]),
                      arrive=_text(a[3]), minutes=minutes,
                      seat=_text(a[4]) if len(a) > 4 else "",
                      image=_text(a[5]) if len(a) > 5 else "",
                      __cb=cb)

    def flight_value(h):
        return {"مسار": h["route"], "شركة": h["airline"],
                "إقلاع": h["depart"], "وصول": h["arrive"],
                "دقائق": h["minutes"], "مقعد": h["seat"],
                "صورة": h["image"]}

    def b_flight_seat(a, line):
        arity(a, 2, 2, "عين_مقعد_رحلة", line)
        h = as_handle(a[0], ("بطاقة_رحلة_زجاجية",),
                      "عين_مقعد_رحلة", line)
        seat = _text(a[1]).strip().upper()
        if h["seat"] != seat:
            h["seat"] = seat
            fire(h, flight_value(h), line)
        return flight_value(h)

    def b_order(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_طلب_زجاجية", line)
        total = _num(a[1])
        if total < 0:
            raise SahlError("إجمالي الطلب ماينفعش يكون سالباً", line)
        status = _text(a[2]) if len(a) > 2 else ORDER_STATUSES[0]
        if order_progress(status) < 0:
            raise SahlError(
                f"بطاقة_طلب_زجاجية حالة مش معروفة «{status}»", line)
        items = int(_clamp(a[3], 0, 999)) if len(a) > 3 else 0
        show(f"[بطاقة طلب زجاجية: {_text(a[0])}]")
        return handle("بطاقة_طلب_زجاجية", code=_text(a[0]),
                      total=_norm(total), status=status,
                      items=items, __cb=cb)

    def order_value(h):
        return {"رمز": h["code"], "إجمالي": h["total"],
                "حالة": h["status"], "أصناف": h["items"],
                "نسبة": order_progress(h["status"])}

    def b_order_advance(a, line):
        arity(a, 1, 1, "قدم_حالة_طلب", line)
        h = as_handle(a[0], ("بطاقة_طلب_زجاجية",),
                      "قدم_حالة_طلب", line)
        idx = ORDER_STATUSES.index(h["status"])
        if idx < len(ORDER_STATUSES) - 1:
            h["status"] = ORDER_STATUSES[idx + 1]
            fire(h, order_value(h), line)
        return order_value(h)

    def getter(kind, name, key="value"):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            value = as_handle(a[0], (kind,), name, line)[key]
            if isinstance(value, list):
                return list(value)
            if isinstance(value, dict):
                return dict(value)
            return value
        return fn

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    tz_codes = [c for c, _n, _o in TIMEZONES]
    lang_codes = [c for c, _n, _d in LANGUAGES]
    unit_codes = [c for c, _n in UNIT_SYSTEMS]
    contrast_codes = [c for c, _f in CONTRASTS]

    builtins = {
        "رسم_رصاصة_هدف": chart("رسم_رصاصة_هدف", "رسم رصاصة هدف",
                               validate_bullet),
        "bullet_chart": chart("رسم_رصاصة_هدف", "رسم رصاصة هدف",
                              validate_bullet),
        "رسم_منحدر": chart("رسم_منحدر", "رسم منحدر", validate_slope),
        "slope_chart": chart("رسم_منحدر", "رسم منحدر", validate_slope),
        "رسم_دمبل": chart("رسم_دمبل", "رسم دمبل", validate_dumbbell),
        "dumbbell_chart": chart("رسم_دمبل", "رسم دمبل",
                                validate_dumbbell),
        "رسم_أعمدة_نقطية": chart("رسم_أعمدة_نقطية", "أعمدة نقطية",
                                 validate_lollipop),
        "lollipop_chart": chart("رسم_أعمدة_نقطية", "أعمدة نقطية",
                                validate_lollipop),
        "منتقي_منطقة_زمنية": picker(
            "منتقي_منطقة_زمنية", tz_codes, "Africa/Cairo",
            "منتقي منطقة زمنية",
            "منطقة زمنية مش معروفة"),
        "timezone_picker": picker(
            "منتقي_منطقة_زمنية", tz_codes, "Africa/Cairo",
            "منتقي منطقة زمنية",
            "منطقة زمنية مش معروفة"),
        "منتقي_لغة_واجهة": picker(
            "منتقي_لغة_واجهة", lang_codes, "ar-EG", "منتقي لغة واجهة", "لغة واجهة مش معروفة"),
        "language_picker": picker(
            "منتقي_لغة_واجهة", lang_codes, "ar-EG", "منتقي لغة واجهة", "لغة واجهة مش معروفة"),
        "منتقي_نظام_وحدات": picker(
            "منتقي_نظام_وحدات", unit_codes, "metric",
            "منتقي نظام وحدات",
            "نظام وحدات مش معروف"),
        "unit_system_picker": picker(
            "منتقي_نظام_وحدات", unit_codes, "metric",
            "منتقي نظام وحدات",
            "نظام وحدات مش معروف"),
        "لوحة_رمز_سري": b_pin, "pin_pad": b_pin,
        "حقل_رمز_ترويجي": b_promo, "promo_code_input": b_promo,
        "منتقي_تباين_واجهة": picker(
            "منتقي_تباين_واجهة", contrast_codes, "عادي",
            "منتقي تباين واجهة", "تباين مش معروف"),
        "contrast_picker": picker(
            "منتقي_تباين_واجهة", contrast_codes, "عادي",
            "منتقي تباين واجهة", "تباين مش معروف"),
        "بطاقة_وصفة_زجاجية": b_recipe, "glass_recipe_card": b_recipe,
        "بطاقة_فندق_زجاجية": b_hotel, "glass_hotel_card": b_hotel,
        "بطاقة_دورة_زجاجية": b_course, "glass_course_card": b_course,
        "بطاقة_محفظة_زجاجية": b_wallet, "glass_wallet_card": b_wallet,
        "بطاقة_رحلة_زجاجية": b_flight, "glass_flight_card": b_flight,
        "بطاقة_طلب_زجاجية": b_order, "glass_order_card": b_order,
        "قيمة_رصاصة": chart_value("رسم_رصاصة_هدف", "قيمة_رصاصة"),
        "حدث_رصاصة": chart_update("رسم_رصاصة_هدف", "حدث_رصاصة",
                                  validate_bullet),
        "متوسط_تحقق_رصاصة": b_bullet_average,
        "قيمة_منحدر": chart_value("رسم_منحدر", "قيمة_منحدر"),
        "حدث_منحدر": chart_update("رسم_منحدر", "حدث_منحدر",
                                  validate_slope),
        "أكبر_صعود_منحدر": b_slope_gain,
        "قيمة_دمبل": chart_value("رسم_دمبل", "قيمة_دمبل"),
        "حدث_دمبل": chart_update("رسم_دمبل", "حدث_دمبل",
                                 validate_dumbbell),
        "أوسع_مدى_دمبل": b_dumbbell_widest,
        "قيمة_أعمدة_نقطية": chart_value("رسم_أعمدة_نقطية",
                                        "قيمة_أعمدة_نقطية"),
        "حدث_أعمدة_نقطية": chart_update("رسم_أعمدة_نقطية",
                                        "حدث_أعمدة_نقطية",
                                        validate_lollipop),
        "أعلى_عمود_نقطي": b_lollipop_top,
        "قيمة_منطقة_زمنية": getter("منتقي_منطقة_زمنية",
                                   "قيمة_منطقة_زمنية"),
        "عين_منطقة_زمنية": picker_set(
            "منتقي_منطقة_زمنية", tz_codes, "عين_منطقة_زمنية",
            "منطقة زمنية مش معروفة"),
        "إزاحة_منطقة_زمنية": lambda a, line: timezone_offset(
            getter("منتقي_منطقة_زمنية", "إزاحة_منطقة_زمنية")(a, line)),
        "قيمة_لغة_واجهة": getter("منتقي_لغة_واجهة", "قيمة_لغة_واجهة"),
        "عين_لغة_واجهة": picker_set(
            "منتقي_لغة_واجهة", lang_codes, "عين_لغة_واجهة",
            "لغة واجهة مش معروفة"),
        "اتجاه_لغة_واجهة": lambda a, line: language_direction(
            getter("منتقي_لغة_واجهة", "اتجاه_لغة_واجهة")(a, line)),
        "قيمة_نظام_وحدات": getter("منتقي_نظام_وحدات",
                                   "قيمة_نظام_وحدات"),
        "عين_نظام_وحدات": picker_set(
            "منتقي_نظام_وحدات", unit_codes, "عين_نظام_وحدات",
            "نظام وحدات مش معروف"),
        "وحدة_مسافة_نظام": lambda a, line: (
            "كم" if getter("منتقي_نظام_وحدات",
                           "وحدة_مسافة_نظام")(a, line) == "metric"
            else "ميل"),
        "قيمة_رمز_سري": lambda a, line: pin_value(
            as_handle(a[0], ("لوحة_رمز_سري",), "قيمة_رمز_سري", line)),
        "اضغط_رقم_رمز": b_pin_press,
        "احذف_رقم_رمز": b_pin_backspace,
        "امسح_كل_رمز": b_pin_clear,
        "هل_اكتمل_رمز": lambda a, line: pin_value(
            as_handle(a[0], ("لوحة_رمز_سري",), "هل_اكتمل_رمز",
                      line))["اكتمل"],
        "قيمة_رمز_ترويجي": getter("حقل_رمز_ترويجي",
                                   "قيمة_رمز_ترويجي"),
        "عين_رمز_ترويجي": b_promo_set,
        "هل_رمز_ترويجي_صحيح": lambda a, line: is_valid_promo(
            getter("حقل_رمز_ترويجي", "هل_رمز_ترويجي_صحيح")(a, line)),
        "قيمة_تباين_واجهة": getter("منتقي_تباين_واجهة",
                                    "قيمة_تباين_واجهة"),
        "عين_تباين_واجهة": picker_set(
            "منتقي_تباين_واجهة", contrast_codes, "عين_تباين_واجهة",
            "تباين مش معروف"),
        "عامل_تباين_واجهة": lambda a, line: dict(CONTRASTS)[
            getter("منتقي_تباين_واجهة", "عامل_تباين_واجهة")(a, line)],
        "قيمة_وصفة_زجاجية": lambda a, line: recipe_value(
            as_handle(a[0], ("بطاقة_وصفة_زجاجية",),
                      "قيمة_وصفة_زجاجية", line)),
        "بدل_مفضلة_وصفة": b_recipe_favorite,
        "عين_حصص_وصفة_زجاجية": b_recipe_servings,
        "قيمة_فندق_زجاجي": lambda a, line: hotel_value(
            as_handle(a[0], ("بطاقة_فندق_زجاجية",),
                      "قيمة_فندق_زجاجي", line)),
        "عين_ليالي_فندق": b_hotel_nights,
        "إجمالي_فندق_زجاجي": lambda a, line: hotel_value(
            as_handle(a[0], ("بطاقة_فندق_زجاجية",),
                      "إجمالي_فندق_زجاجي", line))["إجمالي"],
        "قيمة_دورة_زجاجية": lambda a, line: course_value(
            as_handle(a[0], ("بطاقة_دورة_زجاجية",),
                      "قيمة_دورة_زجاجية", line)),
        "أكمل_درس_دورة": b_course_complete,
        "نسبة_دورة_زجاجية": lambda a, line: course_value(
            as_handle(a[0], ("بطاقة_دورة_زجاجية",),
                      "نسبة_دورة_زجاجية", line))["نسبة"],
        "قيمة_محفظة_زجاجية": lambda a, line: wallet_value(
            as_handle(a[0], ("بطاقة_محفظة_زجاجية",),
                      "قيمة_محفظة_زجاجية", line)),
        "بدل_إخفاء_رصيد": b_wallet_hidden,
        "حركة_محفظة_زجاجية": b_wallet_move,
        "قيمة_رحلة_زجاجية": lambda a, line: flight_value(
            as_handle(a[0], ("بطاقة_رحلة_زجاجية",),
                      "قيمة_رحلة_زجاجية", line)),
        "مدة_رحلة_زجاجية": lambda a, line: flight_value(
            as_handle(a[0], ("بطاقة_رحلة_زجاجية",),
                      "مدة_رحلة_زجاجية", line))["دقائق"],
        "عين_مقعد_رحلة": b_flight_seat,
        "قيمة_طلب_زجاجي": lambda a, line: order_value(
            as_handle(a[0], ("بطاقة_طلب_زجاجية",),
                      "قيمة_طلب_زجاجي", line)),
        "قدم_حالة_طلب": b_order_advance,
        "نسبة_طلب_زجاجي": lambda a, line: order_value(
            as_handle(a[0], ("بطاقة_طلب_زجاجية",),
                      "نسبة_طلب_زجاجي", line))["نسبة"],
        "احسب_تحقق_هدف": pure(bullet_attainment, 2, 2,
                               "احسب_تحقق_هدف"),
        "فرق_منحدر": pure(slope_change, 2, 2, "فرق_منحدر"),
        "مدى_دمبل": pure(dumbbell_range, 2, 2, "مدى_دمبل"),
        "إزاحة_منطقة": pure(timezone_offset, 1, 1, "إزاحة_منطقة"),
        "اتجاه_رمز_لغة": pure(language_direction, 1, 1,
                               "اتجاه_رمز_لغة"),
        "حول_وحدة_نظام": pure(convert_unit_system, 2, 2,
                               "حول_وحدة_نظام"),
        "نظف_رمز_ترويجي": pure(normalize_promo, 1, 1,
                                "نظف_رمز_ترويجي"),
        "هل_صيغة_ترويجي": pure(is_valid_promo, 1, 1,
                                "هل_صيغة_ترويجي"),
        "مدة_رحلة_دقائق": pure(flight_duration_minutes, 2, 2,
                                "مدة_رحلة_دقائق"),
        "تقدم_حالة_طلب": pure(order_progress, 1, 1, "تقدم_حالة_طلب"),
        "مكونات_أندرويد_س": pure(lambda: list(ANDROID_S_COMPONENTS),
                                 0, 0, "مكونات_أندرويد_س"),
    }
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins and en not in builtins:
            builtins[en] = builtins[ar]
    return builtins
