"""موجة Y — أندرويد وتصميم: رسوم سداسيات كثافة وأقواس ارتباط
ومنحنى نبض ومصفوفة أوقات، منتقيات وضع تركيز وحجم بطاقة
واستدارة زوايا وكثافة واجهة، حقلا رقم طلب ومسار ملف،
بطاقات زجاجية مترو وملعب ودراجة ودرس موسيقى وقهوة وسينما،
ولوحات مزاج وروتين صباحي وشرب ماء وجلسات تركيز.
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveY.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات واللوحات حالة وحسابات محلية من بيانات معطاة،
مش مترو ولا ملعب ولا سينما ولا خدمة حقيقية، ومفيش حجز
ولا دفع ولا تتبع ولا قياس صحي. منتقيات الحجم والاستدارة
والكثافة قيم تصميم معلنة لحساباتك، مش تغيير تلقائي لكل
واجهة التطبيق. حقل مسار الملف بينضف نص مسار بس، مابيفتحش
ولا بيقرا ملفاً من الجهاز. الزجاج تدرج شفاف بلمعة وحدود،
والضبابية الخلفية الحقيقية في زجاج_سائل (موجة 13) API 31+.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_Y_ARITY", "WAVE_Y_CONTAINER", "check_wave_y",
           "make_wave_y_builtins", "hex_share", "arc_share",
           "pulse_peaks", "pulse_average", "time_cell_level",
           "focus_minutes", "card_height_dp", "corner_radius_dp",
           "density_padding_dp", "normalize_order_code",
           "is_valid_order_code", "order_code_prefix",
           "normalize_file_path", "file_path_extension",
           "file_path_name", "metro_trips_affordable",
           "stadium_fill_percent", "bike_service_due",
           "music_lesson_remaining", "coffee_total",
           "seat_row", "mood_score", "routine_percent",
           "water_percent", "focus_session_percent",
           "validate_hex", "validate_arcs", "validate_pulse",
           "validate_time_matrix", "ANDROID_Y_COMPONENTS",
           "FOCUS_MODES", "CARD_SIZES", "CORNER_STYLES",
           "DENSITIES", "MOODS"]

# (رمز, اسم عربي, دقائق)
FOCUS_MODES = [("مراجعة", "مراجعة", 15), ("هادئ", "هادئ", 25),
               ("إبداعي", "إبداعي", 40), ("عميق", "عميق", 50)]
# (رمز, اسم عربي, ارتفاع dp)
CARD_SIZES = [("صغير", "صغير", 96), ("متوسط", "متوسط", 128),
              ("كبير", "كبير", 160), ("واسع", "واسع", 192)]
# (رمز, اسم عربي, نصف قطر dp)
CORNER_STYLES = [("ناعمة", "ناعمة", 8), ("متوازنة", "متوازنة", 16),
                 ("كبيرة", "كبيرة", 24), ("دائرية", "دائرية", 32)]
# (رمز, اسم عربي, حشوة dp)
DENSITIES = [("مدمجة", "مدمجة", 8), ("متوازنة", "متوازنة", 12),
             ("مريحة", "مريحة", 16)]
# (رمز, اسم عربي, نقاط)
MOODS = [("متعب", "متعب", 2), ("قلق", "قلق", 3),
         ("هادئ", "هادئ", 4), ("سعيد", "سعيد", 5),
         ("متحمس", "متحمس", 5)]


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


def _round2(v):
    return _norm(math.floor(v * 100 + 0.5) / 100)


def _clamp(value, lo, hi):
    lo, hi = _num(lo), _num(hi)
    if lo > hi:
        lo, hi = hi, lo
    return _norm(max(lo, min(hi, _num(value))))


def _lookup(table, code):
    wanted = _text(code).strip()
    for row in table:
        if row[0] == wanted:
            return row[2]
    return 0


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def hex_share(value, total):
    """حصة خلية سداسية ٪ من المجموع؛ مجموع غير موجب = 0."""
    whole = _num(total)
    if whole <= 0:
        return 0
    return _round1(max(0.0, min(100.0, _num(value) / whole * 100)))


def arc_share(strength, total):
    """حصة قوس ارتباط ٪ من مجموع القوى."""
    return hex_share(strength, total)


def pulse_peaks(values):
    """عدد قمم محلية أعلى من جارتيها بصرامة؛ غير قائمة = 0."""
    if not isinstance(values, (list, tuple)) or len(values) < 3:
        return 0
    nums = [_num(v) for v in values]
    return sum(1 for i in range(1, len(nums) - 1)
               if nums[i] > nums[i - 1] and nums[i] > nums[i + 1])


def pulse_average(values):
    """متوسط منحنى النبض مقرباً لخانة؛ الفاضي = 0."""
    if not isinstance(values, (list, tuple)) or not values:
        return 0
    return _round1(sum(_num(v) for v in values) / len(values))


def time_cell_level(value, peak):
    """مستوى خلية وقت 0..4 نسبة للذروة."""
    top = _num(peak)
    if top <= 0 or _num(value) <= 0:
        return 0
    return max(1, min(4, int(math.ceil(_num(value) / top * 4))))


def focus_minutes(mode):
    """دقائق وضع التركيز؛ المجهول = 0."""
    return _lookup(FOCUS_MODES, mode)


def card_height_dp(size):
    """ارتفاع حجم البطاقة بـdp؛ المجهول = 0."""
    return _lookup(CARD_SIZES, size)


def corner_radius_dp(style):
    """نصف قطر استدارة الزوايا بـdp؛ المجهول = 0."""
    return _lookup(CORNER_STYLES, style)


def density_padding_dp(density):
    """حشوة كثافة الواجهة بـdp؛ المجهولة = 0."""
    return _lookup(DENSITIES, density)


_ORDER_RE = re.compile(r"([A-Za-z]{2})-?(\d{4})")


def normalize_order_code(value):
    """ينضف رقم طلب لحرفين وشرطة و4 أرقام بأحرف كبيرة."""
    raw = _text(value).strip().replace(" ", "")
    m = _ORDER_RE.fullmatch(raw)
    if not m:
        return ""
    return m.group(1).upper() + "-" + m.group(2)


def is_valid_order_code(value):
    return bool(normalize_order_code(value))


def order_code_prefix(value):
    """بادئة رقم الطلب بعد التنضيف؛ الغلط = \"\"."""
    clean = normalize_order_code(value)
    return clean[:2] if clean else ""


def normalize_file_path(value):
    """ينضف مساراً نصياً: شرطات موحدة ومن غير .. ولا محرك."""
    raw = _text(value).strip().replace("\\", "/")
    if not raw or re.match(r"^[A-Za-z]:", raw):
        return ""
    parts = []
    for part in raw.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            return ""
        parts.append(part)
    return "/".join(parts)


def file_path_extension(value):
    """امتداد مسار الملف بأحرف صغيرة من غير نقطة."""
    name = file_path_name(value)
    if "." not in name or name.startswith(".") and name.count(".") == 1:
        return ""
    return name.rsplit(".", 1)[1].lower()


def file_path_name(value):
    """اسم الملف من آخر جزء في المسار المنضف."""
    clean = normalize_file_path(value)
    return clean.rsplit("/", 1)[-1] if clean else ""


def metro_trips_affordable(balance, fare=8):
    """رحلات يقدر الرصيد يغطيها بسعر معطى؛ سعر غير موجب = 0."""
    price = _num(fare)
    if price <= 0:
        return 0
    return int(math.floor(max(0.0, _num(balance)) / price))


def stadium_fill_percent(players, capacity):
    """امتلاء الملعب ٪ مقصوصاً 0..100؛ سعة غير موجبة = 0."""
    cap = _num(capacity)
    if cap <= 0:
        return 0
    return _round1(max(0.0, min(100.0, _num(players) / cap * 100)))


def bike_service_due(kilometers, limit):
    """الصيانة مستحقة لو الكيلومترات وصلت الحد الموجب."""
    cap = _num(limit)
    return cap > 0 and _num(kilometers) >= cap


def music_lesson_remaining(minutes, progress):
    """دقائق الدرس الباقية من التقدم ٪ مقربة لخانة."""
    done = max(0.0, min(100.0, _num(progress)))
    return _round1(max(0.0, _num(minutes)) * (100 - done) / 100)


def coffee_total(price, quantity, sugar=False):
    """إجمالي القهوة؛ السكر بيضيف جنيهين للكوب."""
    qty = max(0.0, _num(quantity))
    extra = 2 if sugar is True or _text(sugar) == "صح" else 0
    return _round1((max(0.0, _num(price)) + extra) * qty)


_SEAT_RE = re.compile(r"([A-Za-z])(\d{1,2})")


def seat_row(seat):
    """صف مقعد السينما حرفاً كبيراً؛ الغلط = \"\"."""
    m = _SEAT_RE.fullmatch(_text(seat).strip())
    return m.group(1).upper() if m else ""


def mood_score(mood):
    """نقاط المزاج 2..5؛ المجهول = 0."""
    return _lookup(MOODS, mood)


def routine_percent(done, total):
    """نسبة إنجاز الروتين ٪؛ مجموع غير موجب = 0."""
    whole = _num(total)
    if whole <= 0:
        return 0
    return _round1(max(0.0, min(100.0, _num(done) / whole * 100)))


def water_percent(current, goal):
    """نسبة شرب الماء من الهدف ٪ مقصوصة 0..100."""
    return routine_percent(current, goal)


def focus_session_percent(done, goal):
    """نسبة جلسات التركيز من الهدف ٪ مقصوصة 0..100."""
    return routine_percent(done, goal)


def _time_minutes(value):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", _text(value).strip())
    if not m:
        return -1
    hours, minutes = int(m.group(1)), int(m.group(2))
    if hours > 23 or minutes > 59:
        return -1
    return hours * 60 + minutes


# ---------------- تحقق مدخلات المكونات ----------------
def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def validate_hex(value, line=None):
    """خلايا {عنوان، قيمة} أو [عنوان، قيمة]: 3..18 غير سالبة."""
    out, titles = [], set()
    for item in _items(value, 3, 18, "رسم_سداسيات_كثافة", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            amount = _num(item.get("قيمة", item.get("value", 0)))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            title, amount = _text(item[0]), _num(item[1])
        else:
            raise SahlError(
                "عنصر رسم_سداسيات_كثافة لازم {عنوان، قيمة}", line)
        if not title or title in titles:
            raise SahlError(
                "عنصر رسم_سداسيات_كثافة من غير عنوان أو مكرر", line)
        if amount < 0:
            raise SahlError(
                "قيم رسم_سداسيات_كثافة ماينفعش تكون سالبة", line)
        titles.add(title)
        out.append({"عنوان": title, "قيمة": _norm(amount)})
    total = sum(row["قيمة"] for row in out)
    for row in out:
        row["حصة"] = hex_share(row["قيمة"], total)
    return out


def validate_arcs(value, line=None):
    """أقواس {من، إلى، قوة} أو [من، إلى، قوة]: 2..12."""
    out = []
    for item in _items(value, 2, 12, "رسم_أقواس_ارتباط", line):
        if isinstance(item, dict):
            src = _text(item.get("من", item.get("from", "")))
            dst = _text(item.get("إلى", item.get("to", "")))
            strength = _num(item.get("قوة", item.get("strength", 0)))
        elif isinstance(item, (list, tuple)) and len(item) >= 3:
            src, dst, strength = _text(item[0]), _text(item[1]), \
                _num(item[2])
        else:
            raise SahlError(
                "عنصر رسم_أقواس_ارتباط لازم {من، إلى، قوة}", line)
        if not src or not dst or src == dst:
            raise SahlError(
                "قوس الارتباط محتاج طرفين مختلفين", line)
        if strength <= 0:
            raise SahlError("قوة قوس الارتباط لازم تكون موجبة", line)
        out.append({"من": src, "إلى": dst, "قوة": _norm(strength)})
    total = sum(row["قوة"] for row in out)
    for row in out:
        row["حصة"] = arc_share(row["قوة"], total)
    return out


def validate_pulse(value, line=None):
    """قيم نبض رقمية 5..60؛ بيرجع قاموس ملخص بقيمه."""
    raw = _items(value, 5, 60, "رسم_منحنى_نبض", line)
    values = [_norm(_num(v)) for v in raw]
    return {"قيم": values, "أدنى": _norm(min(values)),
            "أعلى": _norm(max(values)),
            "متوسط": pulse_average(values),
            "قمم": pulse_peaks(values)}


def validate_time_matrix(value, line=None):
    """صفوف {عنوان، قيم[7]} أو [عنوان، [قيم]]: 2..7 صفوف."""
    out, titles = [], set()
    for item in _items(value, 2, 7, "رسم_مصفوفة_أوقات", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            raw = item.get("قيم", item.get("values"))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            title, raw = _text(item[0]), item[1]
        else:
            raise SahlError(
                "عنصر رسم_مصفوفة_أوقات لازم {عنوان، قيم}", line)
        if not title or title in titles:
            raise SahlError(
                "عنصر رسم_مصفوفة_أوقات من غير عنوان أو مكرر", line)
        if not isinstance(raw, (list, tuple)) or len(raw) != 7:
            raise SahlError(
                "صف رسم_مصفوفة_أوقات لازم 7 قيم بالضبط", line)
        values = [_norm(_num(v)) for v in raw]
        if any(v < 0 for v in values):
            raise SahlError(
                "قيم رسم_مصفوفة_أوقات ماينفعش تكون سالبة", line)
        titles.add(title)
        peak = max(values)
        out.append({"عنوان": title, "قيم": values,
                    "مجموع": _norm(sum(values)),
                    "متوسط": _round1(sum(values) / 7),
                    "ذروة": values.index(peak),
                    "مستويات": [time_cell_level(v, peak)
                                 for v in values]})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_سداسيات", "hex_value", "hexValue", 1, 1),
    ("حدث_سداسيات", "update_hex", "updateHex", 2, 2),
    ("أقوى_خلية_سداسية", "hex_strongest", "hexStrongest", 1, 1),
    ("قيمة_أقواس", "arcs_value", "arcsValue", 1, 1),
    ("حدث_أقواس", "update_arcs", "updateArcs", 2, 2),
    ("أقوى_قوس_ارتباط", "arcs_strongest", "arcsStrongest", 1, 1),
    ("قيمة_نبض", "pulse_value", "pulseValue", 1, 1),
    ("حدث_نبض", "update_pulse", "updatePulse", 2, 2),
    ("قمم_منحنى_نبض", "pulse_chart_peaks", "pulseChartPeaks", 1, 1),
    ("قيمة_مصفوفة_أوقات", "time_matrix_value", "timeMatrixValue", 1, 1),
    ("حدث_مصفوفة_أوقات", "update_time_matrix", "updateTimeMatrix", 2, 2),
    ("أنشط_صف_أوقات", "time_matrix_busiest", "timeMatrixBusiest", 1, 1),
    ("قيمة_وضع_تركيز", "focus_mode_value", "focusModeValue", 1, 1),
    ("عين_وضع_تركيز", "set_focus_mode", "setFocusMode", 2, 2),
    ("دقائق_وضع_منتقي", "focus_picker_minutes", "focusPickerMinutes", 1, 1),
    ("قيمة_حجم_بطاقة", "card_size_value", "cardSizeValue", 1, 1),
    ("عين_حجم_بطاقة", "set_card_size", "setCardSize", 2, 2),
    ("ارتفاع_بطاقة_منتقي", "card_picker_height", "cardPickerHeight", 1, 1),
    ("قيمة_استدارة_زوايا", "corner_value", "cornerValue", 1, 1),
    ("عين_استدارة_زوايا", "set_corner", "setCorner", 2, 2),
    ("نصف_قطر_منتقي", "corner_picker_radius", "cornerPickerRadius", 1, 1),
    ("قيمة_كثافة_واجهة", "ui_density_value", "uiDensityValue", 1, 1),
    ("عين_كثافة_واجهة", "set_ui_density", "setUiDensity", 2, 2),
    ("حشوة_كثافة_منتقي", "ui_density_picker_padding", "uiDensityPickerPadding", 1, 1),
    ("قيمة_رقم_طلب", "order_code_value", "orderCodeValue", 1, 1),
    ("عين_رقم_طلب", "set_order_code", "setOrderCode", 2, 2),
    ("هل_حقل_رقم_طلب_صحيح", "order_code_field_valid", "orderCodeFieldValid", 1, 1),
    ("بادئة_حقل_طلب", "order_code_field_prefix", "orderCodeFieldPrefix", 1, 1),
    ("قيمة_مسار_ملف", "file_path_value", "filePathValue", 1, 1),
    ("عين_مسار_ملف", "set_file_path", "setFilePath", 2, 2),
    ("امتداد_حقل_مسار", "file_path_field_extension", "filePathFieldExtension", 1, 1),
    ("اسم_حقل_مسار", "file_path_field_name", "filePathFieldName", 1, 1),
    ("قيمة_اشتراك_مترو", "metro_value", "metroValue", 1, 1),
    ("استخدم_رحلة_مترو", "use_metro_trip", "useMetroTrip", 1, 1),
    ("اشحن_رصيد_مترو", "top_up_metro", "topUpMetro", 2, 2),
    ("قيمة_حجز_ملعب", "stadium_value", "stadiumValue", 1, 1),
    ("بدل_تأكيد_ملعب", "toggle_stadium_confirmed", "toggleStadiumConfirmed", 1, 1),
    ("ضيف_لاعب_ملعب", "add_stadium_player", "addStadiumPlayer", 1, 1),
    ("قيمة_صيانة_دراجة", "bike_value", "bikeValue", 1, 1),
    ("زود_كيلومترات_دراجة", "add_bike_kilometers", "addBikeKilometers", 2, 2),
    ("صفر_صيانة_دراجة", "reset_bike_service", "resetBikeService", 1, 1),
    ("قيمة_درس_موسيقى", "music_lesson_value", "musicLessonValue", 1, 1),
    ("قدم_درس_موسيقى", "advance_music_lesson", "advanceMusicLesson", 1, 1),
    ("عين_دقائق_درس", "set_music_minutes", "setMusicMinutes", 2, 2),
    ("قيمة_طلب_قهوة", "coffee_value", "coffeeValue", 1, 1),
    ("زود_كمية_قهوة", "add_coffee_cup", "addCoffeeCup", 1, 1),
    ("بدل_سكر_قهوة", "toggle_coffee_sugar", "toggleCoffeeSugar", 1, 1),
    ("قيمة_تذكرة_سينما", "cinema_value", "cinemaValue", 1, 1),
    ("بدل_حجز_سينما", "toggle_cinema_reserved", "toggleCinemaReserved", 1, 1),
    ("عين_مقعد_سينما", "set_cinema_seat", "setCinemaSeat", 2, 2),
    ("قيمة_مزاج_يومي", "daily_mood_value", "dailyMoodValue", 1, 1),
    ("عين_مزاج_يومي", "set_mood", "setMood", 2, 2),
    ("نقاط_لوحة_مزاج", "mood_board_score", "moodBoardScore", 1, 1),
    ("قيمة_روتين_صباحي", "routine_value", "routineValue", 1, 1),
    ("بدل_خطوة_روتين", "toggle_routine_step", "toggleRoutineStep", 2, 2),
    ("نسبة_روتين_صباحي", "routine_board_percent", "routineBoardPercent", 1, 1),
    ("قيمة_شرب_ماء", "water_value", "waterValue", 1, 1),
    ("اشرب_ماء", "drink_water", "drinkWater", 2, 2),
    ("صفر_شرب_ماء", "reset_water", "resetWater", 1, 1),
    ("قيمة_جلسات_تركيز", "focus_sessions_value", "focusSessionsValue", 1, 1),
    ("اكمل_جلسة_تركيز", "complete_focus_session", "completeFocusSession", 1, 1),
    ("صفر_جلسات_تركيز", "reset_focus_sessions", "resetFocusSessions", 1, 1),
    ("حصة_خلية_سداسية", "hex_share", "hexShare", 2, 2),
    ("حصة_قوس_ارتباط", "arc_share", "arcShare", 2, 2),
    ("عدد_قمم_نبض", "pulse_peaks", "pulsePeaks", 1, 1),
    ("متوسط_نبض", "pulse_average", "pulseAverage", 1, 1),
    ("مستوى_خلية_وقت", "time_cell_level", "timeCellLevel", 2, 2),
    ("دقائق_وضع_تركيز", "focus_minutes", "focusMinutes", 1, 1),
    ("ارتفاع_حجم_بطاقة", "card_height_dp", "cardHeightDp", 1, 1),
    ("نصف_قطر_استدارة", "corner_radius_dp", "cornerRadiusDp", 1, 1),
    ("حشوة_كثافة_واجهة", "density_padding_dp", "densityPaddingDp", 1, 1),
    ("نظف_رقم_طلب", "normalize_order_code", "normalizeOrderCode", 1, 1),
    ("هل_صيغة_رقم_طلب", "is_valid_order_code", "isValidOrderCode", 1, 1),
    ("بادئة_رقم_طلب", "order_code_prefix", "orderCodePrefix", 1, 1),
    ("نظف_مسار_ملف", "normalize_file_path", "normalizeFilePath", 1, 1),
    ("امتداد_مسار_ملف", "file_path_extension", "filePathExtension", 1, 1),
    ("اسم_ملف_مسار", "file_path_name", "filePathName", 1, 1),
    ("رحلات_مترو_ممكنة", "metro_trips_affordable", "metroTripsAffordable", 1, 2),
    ("نسبة_امتلاء_ملعب", "stadium_fill_percent", "stadiumFillPercent", 2, 2),
    ("هل_صيانة_دراجة_مستحقة", "bike_service_due", "bikeServiceDue", 2, 2),
    ("دقائق_درس_باقية", "music_lesson_remaining", "musicLessonRemaining", 2, 2),
    ("إجمالي_طلب_قهوة", "coffee_total", "coffeeTotal", 2, 3),
    ("صف_مقعد_سينما", "seat_row", "seatRow", 1, 1),
    ("نقاط_مزاج", "mood_score", "moodScore", 1, 1),
    ("نسبة_إنجاز_روتين", "routine_percent", "routinePercent", 2, 2),
    ("نسبة_شرب_ماء", "water_percent", "waterPercent", 2, 2),
    ("نسبة_جلسات_تركيز", "focus_session_percent", "focusSessionPercent", 2, 2),
    ("مكونات_أندرويد_ي", "android_y_components", "androidYComponents", 0, 0),
]
WAVE_Y_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_Y_ARITY[_ar] = (_lo, _hi, f"SahlWaveY.{_java}")
    WAVE_Y_ARITY[_en] = (_lo, _hi, f"SahlWaveY.{_java}")

_CONTAINER_SPECS = [
    ("رسم_سداسيات_كثافة", "hex_density", "hexDensity"),
    ("رسم_أقواس_ارتباط", "arc_links", "arcLinks"),
    ("رسم_منحنى_نبض", "pulse_curve", "pulseCurve"),
    ("رسم_مصفوفة_أوقات", "time_matrix", "timeMatrix"),
    ("منتقي_وضع_تركيز", "focus_mode_picker", "focusModePicker"),
    ("منتقي_حجم_بطاقة", "card_size_picker", "cardSizePicker"),
    ("منتقي_استدارة_زوايا", "corner_picker", "cornerPicker"),
    ("منتقي_كثافة_واجهة", "density_picker", "densityPicker"),
    ("حقل_رقم_طلب", "order_code_input", "orderCodeInput"),
    ("حقل_مسار_ملف", "file_path_input", "filePathInput"),
    ("بطاقة_اشتراك_مترو", "metro_card", "metroCard"),
    ("بطاقة_حجز_ملعب", "stadium_card", "stadiumCard"),
    ("بطاقة_صيانة_دراجة", "bike_card", "bikeCard"),
    ("بطاقة_درس_موسيقى", "music_lesson_card", "musicLessonCard"),
    ("بطاقة_طلب_قهوة", "coffee_card", "coffeeCard"),
    ("بطاقة_تذكرة_سينما", "cinema_card", "cinemaCard"),
    ("لوحة_مزاج_يومي", "mood_board", "moodBoard"),
    ("مخطط_روتين_صباحي", "morning_routine", "morningRoutine"),
    ("متتبع_شرب_ماء", "water_tracker", "waterTracker"),
    ("لوحة_جلسات_تركيز", "focus_sessions_board", "focusSessionsBoard"),
]
WAVE_Y_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_Y_CONTAINER[_ar] = f"SahlWaveY.{_java}"
    WAVE_Y_CONTAINER[_en] = f"SahlWaveY.{_java}"
ANDROID_Y_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_y(stmts, errors):
    """فحص دلالي للحرفيات: رسوم ومنتقيات وحقول وبطاقات ولوحات."""
    list_checks = {
        "رسم_سداسيات_كثافة": validate_hex, "hex_density": validate_hex,
        "رسم_أقواس_ارتباط": validate_arcs, "arc_links": validate_arcs,
        "رسم_منحنى_نبض": validate_pulse, "pulse_curve": validate_pulse,
        "رسم_مصفوفة_أوقات": validate_time_matrix,
        "time_matrix": validate_time_matrix,
    }
    known = {}
    for ar, en, table, label in (
            ("منتقي_وضع_تركيز", "focus_mode_picker", FOCUS_MODES,
             "وضع تركيز مش معروف"),
            ("منتقي_حجم_بطاقة", "card_size_picker", CARD_SIZES,
             "حجم بطاقة مش معروف"),
            ("منتقي_استدارة_زوايا", "corner_picker", CORNER_STYLES,
             "استدارة زوايا مش معروفة"),
            ("منتقي_كثافة_واجهة", "density_picker", DENSITIES,
             "كثافة واجهة مش معروفة"),
            ("لوحة_مزاج_يومي", "mood_board", MOODS,
             "مزاج مش معروف")):
        known[ar] = ([c for c, _n, _v in table], label)
        known[en] = known[ar]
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
                if name in ("حقل_رقم_طلب", "order_code_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_order_code(lit):
                        errors.append(SahlError(
                            f"حقل_رقم_طلب رقم طلب مش صالح «{lit}»",
                            node[3]))
                if name in ("حقل_مسار_ملف", "file_path_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not normalize_file_path(lit):
                        errors.append(SahlError(
                            f"حقل_مسار_ملف مسار مش صالح «{lit}»",
                            node[3]))
                if name in ("بطاقة_حجز_ملعب", "stadium_card",
                            "بطاقة_تذكرة_سينما", "cinema_card") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and _time_minutes(lit) < 0:
                        errors.append(SahlError(
                            f"{name} وقت بصيغة HH:MM", node[3]))
                if name in ("بطاقة_تذكرة_سينما", "cinema_card") \
                        and len(args) > 2:
                    lit = _literal(args[2])
                    if isinstance(lit, str) and lit \
                            and not seat_row(lit):
                        errors.append(SahlError(
                            "بطاقة_تذكرة_سينما مقعد بصيغة حرف ورقم",
                            node[3]))
                if name in ("مخطط_روتين_صباحي", "morning_routine") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, list) and lit is not _MISSING:
                        titles = [_text(v) for v in lit]
                        if not 3 <= len(titles) <= 10 \
                                or len(set(titles)) != len(titles) \
                                or any(not t for t in titles):
                            errors.append(SahlError(
                                "مخطط_روتين_صباحي من 3 لـ10 خطوات "
                                "مختلفة", node[3]))


def make_wave_y_builtins(out=None, call_value=None):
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
    def copy_rows(rows):
        out = []
        for row in rows:
            copied = dict(row)
            for key in ("قيم", "مستويات"):
                if isinstance(copied.get(key), list):
                    copied[key] = list(copied[key])
            out.append(copied)
        return out

    def chart(kind, label, validate):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 1, kind, line)
            value = validate(a[0], line)
            count = len(value["قيم"]) if isinstance(value, dict) \
                else len(value)
            show(f"[{label}: {count} عنصر]")
            return handle(kind, value=value, __cb=cb)
        return make

    def chart_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            if isinstance(h["value"], dict):
                copied = dict(h["value"])
                copied["قيم"] = list(copied["قيم"])
                return copied
            return copy_rows(h["value"])
        return fn

    def chart_update(kind, name, validate):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            h["value"] = validate(a[1], line)
            out = chart_value(kind, name)([h], line)
            fire(h, out, line)
            return out
        return fn

    def chart_best(kind, name, key):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return copy_rows([max(h["value"], key=lambda r: r[key])])[0]
        return fn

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
            if isinstance(a[1], str) and a[1] not in options \
                    and not a[1].strip().lstrip("-").isdigit():
                raise SahlError(f"{name} {label} «{_text(a[1])}»", line)
            value = options[index_of(options, a[1], line, label)]
            return set_value(h, "value", value, line)
        return fn

    def text_input(kind, label, normalize, error):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 2, kind, line)
            raw = _text(a[1]) if len(a) > 1 else ""
            value = normalize(raw) if raw else ""
            if raw and not value:
                raise SahlError(f"{kind} {error} «{raw}»", line)
            show(f"[{label}: {_text(a[0])}]")
            return handle(kind, title=_text(a[0]), value=value,
                          __cb=cb)
        return make

    def text_input_set(kind, name, normalize, error):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            raw = _text(a[1])
            value = normalize(raw) if raw else ""
            if raw and not value:
                raise SahlError(f"{name} {error} «{raw}»", line)
            return set_value(h, "value", value, line)
        return fn

    # ---------- بطاقات زجاجية ----------
    def b_metro(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_اشتراك_مترو", line)
        balance, trips = _num(a[1]), int(_num(a[2]))
        if balance < 0 or trips < 0:
            raise SahlError(
                "رصيد ورحلات المترو ماينفعش تكون سالبة", line)
        show(f"[بطاقة اشتراك مترو: {_text(a[0])}]")
        return handle("بطاقة_اشتراك_مترو", name=_text(a[0]),
                      balance=_norm(balance), trips=trips,
                      image=_text(a[3]) if len(a) > 3 else "", __cb=cb)

    def metro_value(h):
        return {"اسم": h["name"], "رصيد": h["balance"],
                "رحلات": h["trips"], "صورة": h["image"],
                "رحلات_ممكنة": metro_trips_affordable(h["balance"]),
                "أجرة": 8}

    def b_metro_use(a, line):
        arity(a, 1, 1, "استخدم_رحلة_مترو", line)
        h = as_handle(a[0], ("بطاقة_اشتراك_مترو",),
                      "استخدم_رحلة_مترو", line)
        if h["trips"] > 0 and h["balance"] >= 8:
            h["trips"] -= 1
            h["balance"] = _norm(h["balance"] - 8)
            fire(h, metro_value(h), line)
        return metro_value(h)

    def b_metro_top(a, line):
        arity(a, 2, 2, "اشحن_رصيد_مترو", line)
        h = as_handle(a[0], ("بطاقة_اشتراك_مترو",),
                      "اشحن_رصيد_مترو", line)
        amount = _num(a[1])
        if amount <= 0:
            raise SahlError("مبلغ شحن المترو لازم يكون موجباً", line)
        h["balance"] = _norm(h["balance"] + amount)
        fire(h, metro_value(h), line)
        return metro_value(h)

    def b_stadium(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 6, "بطاقة_حجز_ملعب", line)
        if _time_minutes(a[1]) < 0:
            raise SahlError("بطاقة_حجز_ملعب وقت بصيغة HH:MM", line)
        players, capacity = int(_num(a[2])), int(_num(a[3]))
        if capacity <= 0 or players < 0 or players > capacity:
            raise SahlError(
                "لاعبو الملعب من 0 للسعة والسعة موجبة", line)
        show(f"[بطاقة حجز ملعب: {_text(a[0])}]")
        return handle("بطاقة_حجز_ملعب", name=_text(a[0]),
                      time=_text(a[1]), players=players,
                      capacity=capacity,
                      image=_text(a[4]) if len(a) > 4 else "",
                      confirmed=bool(a[5]) if len(a) > 5 else False,
                      __cb=cb)

    def stadium_value(h):
        return {"اسم": h["name"], "وقت": h["time"],
                "لاعبون": h["players"], "سعة": h["capacity"],
                "أماكن_فاضية": h["capacity"] - h["players"],
                "امتلاء": stadium_fill_percent(h["players"],
                                               h["capacity"]),
                "صورة": h["image"], "مؤكد": h["confirmed"]}

    def b_stadium_toggle(a, line):
        arity(a, 1, 1, "بدل_تأكيد_ملعب", line)
        h = as_handle(a[0], ("بطاقة_حجز_ملعب",),
                      "بدل_تأكيد_ملعب", line)
        h["confirmed"] = not h["confirmed"]
        fire(h, h["confirmed"], line)
        return h["confirmed"]

    def b_stadium_add(a, line):
        arity(a, 1, 1, "ضيف_لاعب_ملعب", line)
        h = as_handle(a[0], ("بطاقة_حجز_ملعب",),
                      "ضيف_لاعب_ملعب", line)
        if h["players"] < h["capacity"]:
            h["players"] += 1
            fire(h, stadium_value(h), line)
        return stadium_value(h)

    def b_bike(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_صيانة_دراجة", line)
        km, limit = _num(a[1]), _num(a[2])
        if km < 0 or limit <= 0:
            raise SahlError(
                "كيلومترات الدراجة مش سالبة وحدها موجب", line)
        show(f"[بطاقة صيانة دراجة: {_text(a[0])}]")
        return handle("بطاقة_صيانة_دراجة", name=_text(a[0]),
                      km=_norm(km), limit=_norm(limit),
                      image=_text(a[3]) if len(a) > 3 else "", __cb=cb)

    def bike_value(h):
        due = bike_service_due(h["km"], h["limit"])
        return {"اسم": h["name"], "كيلومترات": h["km"],
                "حد": h["limit"], "صورة": h["image"],
                "باقي": _norm(max(0.0, h["limit"] - h["km"])),
                "مستحقة": due,
                "حالة": "صيانة مستحقة" if due else "جاهزة"}

    def b_bike_add(a, line):
        arity(a, 2, 2, "زود_كيلومترات_دراجة", line)
        h = as_handle(a[0], ("بطاقة_صيانة_دراجة",),
                      "زود_كيلومترات_دراجة", line)
        amount = _num(a[1])
        if amount <= 0:
            raise SahlError("الكيلومترات المضافة لازم تكون موجبة", line)
        h["km"] = _norm(h["km"] + amount)
        fire(h, bike_value(h), line)
        return bike_value(h)

    def b_bike_reset(a, line):
        arity(a, 1, 1, "صفر_صيانة_دراجة", line)
        h = as_handle(a[0], ("بطاقة_صيانة_دراجة",),
                      "صفر_صيانة_دراجة", line)
        if h["km"] != 0:
            h["km"] = 0
            fire(h, bike_value(h), line)
        return bike_value(h)

    def b_music(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 5, "بطاقة_درس_موسيقى", line)
        minutes = _num(a[2])
        if minutes <= 0:
            raise SahlError("دقائق درس الموسيقى لازم تكون موجبة", line)
        show(f"[بطاقة درس موسيقى: {_text(a[0])}]")
        return handle("بطاقة_درس_موسيقى", name=_text(a[0]),
                      teacher=_text(a[1]), minutes=_norm(minutes),
                      progress=_clamp(a[3], 0, 100),
                      image=_text(a[4]) if len(a) > 4 else "", __cb=cb)

    def music_value(h):
        return {"اسم": h["name"], "معلم": h["teacher"],
                "دقائق": h["minutes"], "تقدم": h["progress"],
                "صورة": h["image"],
                "باقي_دقائق": music_lesson_remaining(h["minutes"],
                                                     h["progress"]),
                "حالة": "خلص" if h["progress"] >= 100 else "جاري"}

    def b_music_advance(a, line):
        arity(a, 1, 1, "قدم_درس_موسيقى", line)
        h = as_handle(a[0], ("بطاقة_درس_موسيقى",),
                      "قدم_درس_موسيقى", line)
        if h["progress"] < 100:
            h["progress"] = _clamp(h["progress"] + 10, 0, 100)
            fire(h, music_value(h), line)
        return music_value(h)

    def b_music_minutes(a, line):
        arity(a, 2, 2, "عين_دقائق_درس", line)
        h = as_handle(a[0], ("بطاقة_درس_موسيقى",),
                      "عين_دقائق_درس", line)
        minutes = _num(a[1])
        if minutes <= 0:
            raise SahlError("دقائق درس الموسيقى لازم تكون موجبة", line)
        if h["minutes"] != _norm(minutes):
            h["minutes"] = _norm(minutes)
            fire(h, music_value(h), line)
        return music_value(h)

    def b_coffee(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_طلب_قهوة", line)
        price = _num(a[1])
        if price < 0:
            raise SahlError("سعر القهوة ماينفعش يكون سالباً", line)
        show(f"[بطاقة طلب قهوة: {_text(a[0])}]")
        return handle("بطاقة_طلب_قهوة", name=_text(a[0]),
                      price=_norm(price),
                      quantity=int(_clamp(a[2], 1, 20))
                      if len(a) > 2 else 1,
                      image=_text(a[3]) if len(a) > 3 else "",
                      sugar=False, __cb=cb)

    def coffee_value(h):
        return {"اسم": h["name"], "سعر": h["price"],
                "كمية": h["quantity"], "صورة": h["image"],
                "سكر": h["sugar"],
                "إجمالي": coffee_total(h["price"], h["quantity"],
                                       h["sugar"])}

    def b_coffee_add(a, line):
        arity(a, 1, 1, "زود_كمية_قهوة", line)
        h = as_handle(a[0], ("بطاقة_طلب_قهوة",), "زود_كمية_قهوة", line)
        if h["quantity"] < 20:
            h["quantity"] += 1
            fire(h, coffee_value(h), line)
        return coffee_value(h)

    def b_coffee_sugar(a, line):
        arity(a, 1, 1, "بدل_سكر_قهوة", line)
        h = as_handle(a[0], ("بطاقة_طلب_قهوة",), "بدل_سكر_قهوة", line)
        h["sugar"] = not h["sugar"]
        fire(h, h["sugar"], line)
        return h["sugar"]

    def b_cinema(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 6, "بطاقة_تذكرة_سينما", line)
        if _time_minutes(a[1]) < 0:
            raise SahlError("بطاقة_تذكرة_سينما وقت بصيغة HH:MM", line)
        if not seat_row(a[2]):
            raise SahlError(
                "بطاقة_تذكرة_سينما مقعد بصيغة حرف ورقم", line)
        price = _num(a[3])
        if price < 0:
            raise SahlError("سعر تذكرة السينما ماينفعش يكون سالباً",
                            line)
        show(f"[بطاقة تذكرة سينما: {_text(a[0])}]")
        return handle("بطاقة_تذكرة_سينما", name=_text(a[0]),
                      time=_text(a[1]),
                      seat=_text(a[2]).strip().upper(),
                      price=_norm(price),
                      image=_text(a[4]) if len(a) > 4 else "",
                      reserved=bool(a[5]) if len(a) > 5 else False,
                      __cb=cb)

    def cinema_value(h):
        return {"اسم": h["name"], "وقت": h["time"],
                "مقعد": h["seat"], "صف": seat_row(h["seat"]),
                "سعر": h["price"], "صورة": h["image"],
                "محجوزة": h["reserved"]}

    def b_cinema_toggle(a, line):
        arity(a, 1, 1, "بدل_حجز_سينما", line)
        h = as_handle(a[0], ("بطاقة_تذكرة_سينما",),
                      "بدل_حجز_سينما", line)
        h["reserved"] = not h["reserved"]
        fire(h, h["reserved"], line)
        return h["reserved"]

    def b_cinema_seat(a, line):
        arity(a, 2, 2, "عين_مقعد_سينما", line)
        h = as_handle(a[0], ("بطاقة_تذكرة_سينما",),
                      "عين_مقعد_سينما", line)
        if not seat_row(a[1]):
            raise SahlError("مقعد السينما بصيغة حرف ورقم", line)
        seat = _text(a[1]).strip().upper()
        if h["seat"] != seat:
            h["seat"] = seat
            fire(h, cinema_value(h), line)
        return cinema_value(h)

    # ---------- لوحات تفاعلية ----------
    mood_codes = [c for c, _n, _v in MOODS]

    def b_mood(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "لوحة_مزاج_يومي", line)
        value = _text(a[1]) if len(a) > 1 else "هادئ"
        if value not in mood_codes:
            raise SahlError(f"لوحة_مزاج_يومي مزاج مش معروف «{value}»",
                            line)
        show(f"[لوحة مزاج يومي: {_text(a[0])}]")
        return handle("لوحة_مزاج_يومي", title=_text(a[0]),
                      value=value, __cb=cb)

    def mood_value(h):
        return {"عنوان": h["title"], "مزاج": h["value"],
                "نقاط": mood_score(h["value"])}

    def b_mood_set(a, line):
        arity(a, 2, 2, "عين_مزاج_يومي", line)
        h = as_handle(a[0], ("لوحة_مزاج_يومي",), "عين_مزاج_يومي", line)
        if isinstance(a[1], str) and a[1] not in mood_codes \
                and not a[1].strip().lstrip("-").isdigit():
            raise SahlError(f"عين_مزاج_يومي مزاج مش معروف «{_text(a[1])}»",
                            line)
        value = mood_codes[index_of(mood_codes, a[1], line,
                                    "مزاج مش معروف")]
        if h["value"] != value:
            h["value"] = value
            fire(h, mood_value(h), line)
        return mood_value(h)

    def b_routine(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "مخطط_روتين_صباحي", line)
        if not isinstance(a[1], (list, tuple)):
            raise SahlError(
                "مخطط_روتين_صباحي خطواته قائمة نصوص", line)
        titles = [_text(v) for v in a[1]]
        if not 3 <= len(titles) <= 10 \
                or len(set(titles)) != len(titles) \
                or any(not t for t in titles):
            raise SahlError(
                "مخطط_روتين_صباحي من 3 لـ10 خطوات مختلفة", line)
        show(f"[مخطط روتين صباحي: {_text(a[0])}]")
        return handle("مخطط_روتين_صباحي", title=_text(a[0]),
                      steps=[{"عنوان": t, "تم": False}
                             for t in titles], __cb=cb)

    def routine_value(h):
        done = sum(1 for s in h["steps"] if s["تم"])
        return {"عنوان": h["title"],
                "خطوات": [dict(s) for s in h["steps"]],
                "تم": done, "كل": len(h["steps"]),
                "نسبة": routine_percent(done, len(h["steps"]))}

    def b_routine_toggle(a, line):
        arity(a, 2, 2, "بدل_خطوة_روتين", line)
        h = as_handle(a[0], ("مخطط_روتين_صباحي",),
                      "بدل_خطوة_روتين", line)
        titles = [s["عنوان"] for s in h["steps"]]
        idx = index_of(titles, a[1], line, "خطوة روتين")
        h["steps"][idx]["تم"] = not h["steps"][idx]["تم"]
        fire(h, routine_value(h), line)
        return routine_value(h)

    def b_water(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "متتبع_شرب_ماء", line)
        goal = _num(a[0])
        if goal <= 0:
            raise SahlError("هدف شرب الماء لازم يكون موجباً", line)
        show("[متتبع شرب ماء]")
        return handle("متتبع_شرب_ماء", goal=_norm(goal),
                      current=_clamp(a[1], 0, goal * 2)
                      if len(a) > 1 else 0, __cb=cb)

    def water_value(h):
        return {"هدف_مل": h["goal"], "حالي_مل": h["current"],
                "باقي_مل": _norm(max(0.0, h["goal"] - h["current"])),
                "نسبة": water_percent(h["current"], h["goal"])}

    def b_water_drink(a, line):
        arity(a, 2, 2, "اشرب_ماء", line)
        h = as_handle(a[0], ("متتبع_شرب_ماء",), "اشرب_ماء", line)
        amount = _num(a[1])
        if amount <= 0:
            raise SahlError("كمية الماء لازم تكون موجبة", line)
        h["current"] = _clamp(h["current"] + amount, 0, h["goal"] * 2)
        fire(h, water_value(h), line)
        return water_value(h)

    def b_water_reset(a, line):
        arity(a, 1, 1, "صفر_شرب_ماء", line)
        h = as_handle(a[0], ("متتبع_شرب_ماء",), "صفر_شرب_ماء", line)
        if h["current"] != 0:
            h["current"] = 0
            fire(h, water_value(h), line)
        return water_value(h)

    def b_sessions(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "لوحة_جلسات_تركيز", line)
        goal = int(_num(a[0]))
        if goal <= 0:
            raise SahlError("هدف جلسات التركيز لازم يكون موجباً", line)
        show("[لوحة جلسات تركيز]")
        return handle("لوحة_جلسات_تركيز", goal=goal,
                      done=int(_clamp(a[1], 0, goal))
                      if len(a) > 1 else 0, __cb=cb)

    def sessions_value(h):
        return {"هدف": h["goal"], "تم": h["done"],
                "باقي": h["goal"] - h["done"],
                "نسبة": focus_session_percent(h["done"], h["goal"])}

    def b_sessions_complete(a, line):
        arity(a, 1, 1, "اكمل_جلسة_تركيز", line)
        h = as_handle(a[0], ("لوحة_جلسات_تركيز",),
                      "اكمل_جلسة_تركيز", line)
        if h["done"] < h["goal"]:
            h["done"] += 1
            fire(h, sessions_value(h), line)
        return sessions_value(h)

    def b_sessions_reset(a, line):
        arity(a, 1, 1, "صفر_جلسات_تركيز", line)
        h = as_handle(a[0], ("لوحة_جلسات_تركيز",),
                      "صفر_جلسات_تركيز", line)
        if h["done"] != 0:
            h["done"] = 0
            fire(h, sessions_value(h), line)
        return sessions_value(h)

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

    def value_of(kind, name, fn):
        def wrapped(a, line):
            arity(a, 1, 1, name, line)
            return fn(as_handle(a[0], (kind,), name, line))
        return wrapped

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    focus_codes = [c for c, _n, _v in FOCUS_MODES]
    size_codes = [c for c, _n, _v in CARD_SIZES]
    corner_codes = [c for c, _n, _v in CORNER_STYLES]
    density_codes = [c for c, _n, _v in DENSITIES]

    builtins = {
        "رسم_سداسيات_كثافة": chart("رسم_سداسيات_كثافة",
                                   "سداسيات كثافة", validate_hex),
        "hex_density": chart("رسم_سداسيات_كثافة", "سداسيات كثافة",
                             validate_hex),
        "رسم_أقواس_ارتباط": chart("رسم_أقواس_ارتباط", "أقواس ارتباط",
                                  validate_arcs),
        "arc_links": chart("رسم_أقواس_ارتباط", "أقواس ارتباط",
                           validate_arcs),
        "رسم_منحنى_نبض": chart("رسم_منحنى_نبض", "منحنى نبض",
                               validate_pulse),
        "pulse_curve": chart("رسم_منحنى_نبض", "منحنى نبض",
                             validate_pulse),
        "رسم_مصفوفة_أوقات": chart("رسم_مصفوفة_أوقات", "مصفوفة أوقات",
                                  validate_time_matrix),
        "time_matrix": chart("رسم_مصفوفة_أوقات", "مصفوفة أوقات",
                             validate_time_matrix),
        "منتقي_وضع_تركيز": picker("منتقي_وضع_تركيز", focus_codes,
                                  "هادئ", "منتقي وضع تركيز",
                                  "وضع تركيز مش معروف"),
        "focus_mode_picker": picker("منتقي_وضع_تركيز", focus_codes,
                                    "هادئ", "منتقي وضع تركيز",
                                    "وضع تركيز مش معروف"),
        "منتقي_حجم_بطاقة": picker("منتقي_حجم_بطاقة", size_codes,
                                  "متوسط", "منتقي حجم بطاقة",
                                  "حجم بطاقة مش معروف"),
        "card_size_picker": picker("منتقي_حجم_بطاقة", size_codes,
                                   "متوسط", "منتقي حجم بطاقة",
                                   "حجم بطاقة مش معروف"),
        "منتقي_استدارة_زوايا": picker("منتقي_استدارة_زوايا",
                                      corner_codes, "متوازنة",
                                      "منتقي استدارة زوايا",
                                      "استدارة زوايا مش معروفة"),
        "corner_picker": picker("منتقي_استدارة_زوايا", corner_codes,
                                "متوازنة", "منتقي استدارة زوايا",
                                "استدارة زوايا مش معروفة"),
        "منتقي_كثافة_واجهة": picker("منتقي_كثافة_واجهة",
                                    density_codes, "متوازنة",
                                    "منتقي كثافة واجهة",
                                    "كثافة واجهة مش معروفة"),
        "density_picker": picker("منتقي_كثافة_واجهة", density_codes,
                                 "متوازنة", "منتقي كثافة واجهة",
                                 "كثافة واجهة مش معروفة"),
        "حقل_رقم_طلب": text_input("حقل_رقم_طلب", "حقل رقم طلب",
                                  normalize_order_code,
                                  "رقم طلب مش صالح"),
        "order_code_input": text_input("حقل_رقم_طلب", "حقل رقم طلب",
                                       normalize_order_code,
                                       "رقم طلب مش صالح"),
        "حقل_مسار_ملف": text_input("حقل_مسار_ملف", "حقل مسار ملف",
                                   normalize_file_path,
                                   "مسار مش صالح"),
        "file_path_input": text_input("حقل_مسار_ملف", "حقل مسار ملف",
                                      normalize_file_path,
                                      "مسار مش صالح"),
        "بطاقة_اشتراك_مترو": b_metro, "metro_card": b_metro,
        "بطاقة_حجز_ملعب": b_stadium, "stadium_card": b_stadium,
        "بطاقة_صيانة_دراجة": b_bike, "bike_card": b_bike,
        "بطاقة_درس_موسيقى": b_music, "music_lesson_card": b_music,
        "بطاقة_طلب_قهوة": b_coffee, "coffee_card": b_coffee,
        "بطاقة_تذكرة_سينما": b_cinema, "cinema_card": b_cinema,
        "لوحة_مزاج_يومي": b_mood, "mood_board": b_mood,
        "مخطط_روتين_صباحي": b_routine, "morning_routine": b_routine,
        "متتبع_شرب_ماء": b_water, "water_tracker": b_water,
        "لوحة_جلسات_تركيز": b_sessions,
        "focus_sessions_board": b_sessions,
        "قيمة_سداسيات": chart_value("رسم_سداسيات_كثافة", "قيمة_سداسيات"),
        "حدث_سداسيات": chart_update("رسم_سداسيات_كثافة",
                                    "حدث_سداسيات", validate_hex),
        "أقوى_خلية_سداسية": chart_best("رسم_سداسيات_كثافة",
                                       "أقوى_خلية_سداسية", "قيمة"),
        "قيمة_أقواس": chart_value("رسم_أقواس_ارتباط", "قيمة_أقواس"),
        "حدث_أقواس": chart_update("رسم_أقواس_ارتباط", "حدث_أقواس",
                                  validate_arcs),
        "أقوى_قوس_ارتباط": chart_best("رسم_أقواس_ارتباط",
                                      "أقوى_قوس_ارتباط", "قوة"),
        "قيمة_نبض": chart_value("رسم_منحنى_نبض", "قيمة_نبض"),
        "حدث_نبض": chart_update("رسم_منحنى_نبض", "حدث_نبض",
                                validate_pulse),
        "قمم_منحنى_نبض": lambda a, line: chart_value(
            "رسم_منحنى_نبض", "قمم_منحنى_نبض")(a, line)["قمم"],
        "قيمة_مصفوفة_أوقات": chart_value("رسم_مصفوفة_أوقات",
                                         "قيمة_مصفوفة_أوقات"),
        "حدث_مصفوفة_أوقات": chart_update("رسم_مصفوفة_أوقات",
                                         "حدث_مصفوفة_أوقات",
                                         validate_time_matrix),
        "أنشط_صف_أوقات": chart_best("رسم_مصفوفة_أوقات",
                                    "أنشط_صف_أوقات", "مجموع"),
        "قيمة_وضع_تركيز": getter("منتقي_وضع_تركيز", "قيمة_وضع_تركيز"),
        "عين_وضع_تركيز": picker_set("منتقي_وضع_تركيز", focus_codes,
                                    "عين_وضع_تركيز",
                                    "وضع تركيز مش معروف"),
        "دقائق_وضع_منتقي": lambda a, line: focus_minutes(
            getter("منتقي_وضع_تركيز", "دقائق_وضع_منتقي")(a, line)),
        "قيمة_حجم_بطاقة": getter("منتقي_حجم_بطاقة", "قيمة_حجم_بطاقة"),
        "عين_حجم_بطاقة": picker_set("منتقي_حجم_بطاقة", size_codes,
                                    "عين_حجم_بطاقة",
                                    "حجم بطاقة مش معروف"),
        "ارتفاع_بطاقة_منتقي": lambda a, line: card_height_dp(
            getter("منتقي_حجم_بطاقة", "ارتفاع_بطاقة_منتقي")(a, line)),
        "قيمة_استدارة_زوايا": getter("منتقي_استدارة_زوايا",
                                     "قيمة_استدارة_زوايا"),
        "عين_استدارة_زوايا": picker_set("منتقي_استدارة_زوايا",
                                        corner_codes,
                                        "عين_استدارة_زوايا",
                                        "استدارة زوايا مش معروفة"),
        "نصف_قطر_منتقي": lambda a, line: corner_radius_dp(
            getter("منتقي_استدارة_زوايا", "نصف_قطر_منتقي")(a, line)),
        "قيمة_كثافة_واجهة": getter("منتقي_كثافة_واجهة",
                                   "قيمة_كثافة_واجهة"),
        "عين_كثافة_واجهة": picker_set("منتقي_كثافة_واجهة",
                                      density_codes,
                                      "عين_كثافة_واجهة",
                                      "كثافة واجهة مش معروفة"),
        "حشوة_كثافة_منتقي": lambda a, line: density_padding_dp(
            getter("منتقي_كثافة_واجهة", "حشوة_كثافة_منتقي")(a, line)),
        "قيمة_رقم_طلب": getter("حقل_رقم_طلب", "قيمة_رقم_طلب"),
        "عين_رقم_طلب": text_input_set("حقل_رقم_طلب", "عين_رقم_طلب",
                                      normalize_order_code,
                                      "رقم طلب مش صالح"),
        "هل_حقل_رقم_طلب_صحيح": lambda a, line: is_valid_order_code(
            getter("حقل_رقم_طلب", "هل_حقل_رقم_طلب_صحيح")(a, line)),
        "بادئة_حقل_طلب": lambda a, line: order_code_prefix(
            getter("حقل_رقم_طلب", "بادئة_حقل_طلب")(a, line)),
        "قيمة_مسار_ملف": getter("حقل_مسار_ملف", "قيمة_مسار_ملف"),
        "عين_مسار_ملف": text_input_set("حقل_مسار_ملف", "عين_مسار_ملف",
                                       normalize_file_path,
                                       "مسار مش صالح"),
        "امتداد_حقل_مسار": lambda a, line: file_path_extension(
            getter("حقل_مسار_ملف", "امتداد_حقل_مسار")(a, line)),
        "اسم_حقل_مسار": lambda a, line: file_path_name(
            getter("حقل_مسار_ملف", "اسم_حقل_مسار")(a, line)),
        "قيمة_اشتراك_مترو": value_of("بطاقة_اشتراك_مترو",
                                     "قيمة_اشتراك_مترو", metro_value),
        "استخدم_رحلة_مترو": b_metro_use,
        "اشحن_رصيد_مترو": b_metro_top,
        "قيمة_حجز_ملعب": value_of("بطاقة_حجز_ملعب", "قيمة_حجز_ملعب",
                                  stadium_value),
        "بدل_تأكيد_ملعب": b_stadium_toggle,
        "ضيف_لاعب_ملعب": b_stadium_add,
        "قيمة_صيانة_دراجة": value_of("بطاقة_صيانة_دراجة",
                                     "قيمة_صيانة_دراجة", bike_value),
        "زود_كيلومترات_دراجة": b_bike_add,
        "صفر_صيانة_دراجة": b_bike_reset,
        "قيمة_درس_موسيقى": value_of("بطاقة_درس_موسيقى",
                                    "قيمة_درس_موسيقى", music_value),
        "قدم_درس_موسيقى": b_music_advance,
        "عين_دقائق_درس": b_music_minutes,
        "قيمة_طلب_قهوة": value_of("بطاقة_طلب_قهوة", "قيمة_طلب_قهوة",
                                   coffee_value),
        "زود_كمية_قهوة": b_coffee_add,
        "بدل_سكر_قهوة": b_coffee_sugar,
        "قيمة_تذكرة_سينما": value_of("بطاقة_تذكرة_سينما",
                                     "قيمة_تذكرة_سينما", cinema_value),
        "بدل_حجز_سينما": b_cinema_toggle,
        "عين_مقعد_سينما": b_cinema_seat,
        "قيمة_مزاج_يومي": value_of("لوحة_مزاج_يومي", "قيمة_مزاج_يومي",
                                   mood_value),
        "عين_مزاج_يومي": b_mood_set,
        "نقاط_لوحة_مزاج": lambda a, line: value_of(
            "لوحة_مزاج_يومي", "نقاط_لوحة_مزاج", mood_value)(a, line)["نقاط"],
        "قيمة_روتين_صباحي": value_of("مخطط_روتين_صباحي",
                                     "قيمة_روتين_صباحي", routine_value),
        "بدل_خطوة_روتين": b_routine_toggle,
        "نسبة_روتين_صباحي": lambda a, line: value_of(
            "مخطط_روتين_صباحي", "نسبة_روتين_صباحي",
            routine_value)(a, line)["نسبة"],
        "قيمة_شرب_ماء": value_of("متتبع_شرب_ماء", "قيمة_شرب_ماء",
                                 water_value),
        "اشرب_ماء": b_water_drink,
        "صفر_شرب_ماء": b_water_reset,
        "قيمة_جلسات_تركيز": value_of("لوحة_جلسات_تركيز",
                                     "قيمة_جلسات_تركيز", sessions_value),
        "اكمل_جلسة_تركيز": b_sessions_complete,
        "صفر_جلسات_تركيز": b_sessions_reset,
    }
    pure_specs = [
        ("حصة_خلية_سداسية", hex_share, 2, 2),
        ("حصة_قوس_ارتباط", arc_share, 2, 2),
        ("عدد_قمم_نبض", pulse_peaks, 1, 1),
        ("متوسط_نبض", pulse_average, 1, 1),
        ("مستوى_خلية_وقت", time_cell_level, 2, 2),
        ("دقائق_وضع_تركيز", focus_minutes, 1, 1),
        ("ارتفاع_حجم_بطاقة", card_height_dp, 1, 1),
        ("نصف_قطر_استدارة", corner_radius_dp, 1, 1),
        ("حشوة_كثافة_واجهة", density_padding_dp, 1, 1),
        ("نظف_رقم_طلب", normalize_order_code, 1, 1),
        ("هل_صيغة_رقم_طلب", is_valid_order_code, 1, 1),
        ("بادئة_رقم_طلب", order_code_prefix, 1, 1),
        ("نظف_مسار_ملف", normalize_file_path, 1, 1),
        ("امتداد_مسار_ملف", file_path_extension, 1, 1),
        ("اسم_ملف_مسار", file_path_name, 1, 1),
        ("رحلات_مترو_ممكنة", metro_trips_affordable, 1, 2),
        ("نسبة_امتلاء_ملعب", stadium_fill_percent, 2, 2),
        ("هل_صيانة_دراجة_مستحقة", bike_service_due, 2, 2),
        ("دقائق_درس_باقية", music_lesson_remaining, 2, 2),
        ("إجمالي_طلب_قهوة", coffee_total, 2, 3),
        ("صف_مقعد_سينما", seat_row, 1, 1),
        ("نقاط_مزاج", mood_score, 1, 1),
        ("نسبة_إنجاز_روتين", routine_percent, 2, 2),
        ("نسبة_شرب_ماء", water_percent, 2, 2),
        ("نسبة_جلسات_تركيز", focus_session_percent, 2, 2),
    ]
    for name, fn, lo, hi in pure_specs:
        builtins[name] = pure(fn, lo, hi, name)
    # أسماء إنجليزية للدوال غير الحاوية من جدول المواصفات
    ar_by_en = {en: ar for ar, en, _j, _lo, _hi in _SPECS}
    for en, ar in ar_by_en.items():
        if ar in builtins and en not in builtins:
            builtins[en] = builtins[ar]
    builtins["مكونات_أندرويد_ي"] = lambda a, line: (
        arity(a, 0, 0, "مكونات_أندرويد_ي", line)
        or list(ANDROID_Y_COMPONENTS))
    builtins["android_y_components"] = builtins["مكونات_أندرويد_ي"]
    return builtins
