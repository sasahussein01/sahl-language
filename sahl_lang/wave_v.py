"""موجة V — أندرويد وتصميم: رسوم موجات كثافة وحلقات متحدة
وأعمدة مرآة وخط درجي، منتقيات صعوبة وعائلة خط ودقة عرض
ومعدل إطارات، حقل رابط موقع وحقل قوة كلمة سر، وبطاقات
زجاجية كتاب مكتبة وموعد عيادة ومحصول مزرعة وإصلاح ورشة
وتذكرة متحف واشتراك نادٍ.
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveV.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
البطاقات حالة وحسابات محلية من بيانات معطاة، مش مكتبة
ولا عيادة ولا مزرعة ولا ورشة ولا متحف ولا نادٍ حقيقي،
ومفيش حجز ولا دفع ولا تتبع. حقل قوة كلمة السر بيقيس
الصيغة بس ومابيرجعش النص الخام في قيمته ولا رده، ومش
مصادقة ولا تخزين آمن — للمصادقة استعمل البصمة/التخزين
الآمن، ومتحفظش كلمة السر نفسها. منتقي عائلة الخط اختيار
اسم وسلسلة احتياطية، مش تنزيل خطوط؛ الخطوط الحقيقية من
أصول المشروع بـحزمة_خط. الدقة ومعدل الإطارات اختيار
قيم معلنة، مش تغيير دقة الشاشة ولا معدل تحديث الجهاز.
الزجاج تدرج شفاف بلمعة وحدود، والضبابية الخلفية
الحقيقية في زجاج_سائل (موجة 13) على API 31+.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_V_ARITY", "WAVE_V_CONTAINER", "check_wave_v",
           "make_wave_v_builtins", "density_peak_ratio",
           "ring_percent", "mirror_diff", "step_jump",
           "difficulty_factor", "font_fallback",
           "resolution_size", "resolution_megapixels",
           "frame_ms", "normalize_url", "is_valid_url",
           "url_host", "password_points", "password_level",
           "late_book_fine", "queue_wait_minutes",
           "irrigation_liters", "museum_group_discount",
           "gym_renewal_needed", "validate_density",
           "validate_rings", "validate_mirror", "validate_step",
           "ANDROID_V_COMPONENTS", "DIFFICULTIES",
           "FONT_FAMILIES", "RESOLUTIONS", "FRAME_RATES"]

# (رمز, اسم عربي, عامل)
DIFFICULTIES = [("سهل", "سهل", 1), ("متوسط", "متوسط", 1.5),
                ("صعب", "صعب", 2), ("خبير", "خبير", 3)]
# (رمز, اسم عربي, سلسلة احتياطية)
FONT_FAMILIES = [
    ("plex", "بليكس عربي",
     "IBM Plex Sans Arabic, Noto Sans Arabic, sans-serif"),
    ("rounded", "مستدير هادي",
     "Nunito, Noto Sans Arabic, sans-serif"),
    ("serif", "كلاسيكي",
     "Noto Naskh Arabic, Georgia, serif"),
    ("mono", "أحادي للكود",
     "JetBrains Mono, monospace")]
# (رمز, اسم عربي, عرض, ارتفاع)
RESOLUTIONS = [("720p", "720p", 1280, 720),
               ("1080p", "1080p", 1920, 1080),
               ("1440p", "1440p", 2560, 1440),
               ("4k", "4K", 3840, 2160)]
FRAME_RATES = [("24", "24 إطاراً"), ("30", "30 إطاراً"),
               ("60", "60 إطاراً"), ("120", "120 إطاراً")]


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


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def density_peak_ratio(values):
    """قمة السلسلة على متوسطها مقربة لخانتين؛ الفاضية = 0."""
    if not isinstance(values, (list, tuple)) or not values:
        return 0
    nums = [max(0.0, _num(v)) for v in values]
    mean = sum(nums) / len(nums)
    if mean <= 0:
        return 0
    return _round2(max(nums) / mean)


def ring_percent(value, target):
    """نسبة الحلقة ٪ مقصوصة 0..100؛ هدف غير موجب = 0."""
    goal = _num(target)
    if goal <= 0:
        return 0
    return _round1(max(0.0, min(100.0, _num(value) / goal * 100)))


def mirror_diff(right, left):
    """فرق المرآة: اليمين ناقص الشمال مقرب لخانة."""
    return _round1(_num(right) - _num(left))


def step_jump(previous, current):
    """قفزة الخط الدرجي: الحالي ناقص السابق مقربة لخانة."""
    return _round1(_num(current) - _num(previous))


def difficulty_factor(level):
    """عامل الصعوبة؛ المجهول = 0."""
    wanted = _text(level).strip()
    for code, _name, factor in DIFFICULTIES:
        if code == wanted:
            return _norm(factor)
    return 0


def font_fallback(family):
    """السلسلة الاحتياطية لعائلة الخط؛ المجهولة = \"\"."""
    wanted = _text(family).strip()
    for code, _name, stack in FONT_FAMILIES:
        if code == wanted:
            return stack
    return ""


def resolution_size(code):
    """أبعاد الدقة قاموس {رمز، عرض، ارتفاع}؛ المجهولة أصفار."""
    wanted = _text(code).strip().lower()
    for key, _name, width, height in RESOLUTIONS:
        if key == wanted:
            return {"رمز": key, "عرض": width, "ارتفاع": height}
    return {"رمز": "", "عرض": 0, "ارتفاع": 0}


def resolution_megapixels(code):
    """ميجابكسل الدقة مقربة لخانتين؛ المجهولة = 0."""
    size = resolution_size(code)
    return _round2(size["عرض"] * size["ارتفاع"] / 1000000)


def frame_ms(fps):
    """زمن الإطار بالملي ثانية؛ معدل غير موجب = 0."""
    rate = _num(fps)
    if rate <= 0:
        return 0
    return _round2(1000 / rate)


_HOST_RE = re.compile(
    r"[a-z0-9]([a-z0-9\-]*[a-z0-9])?"
    r"(\.[a-z0-9]([a-z0-9\-]*[a-z0-9])?)+")


def normalize_url(value):
    """ينضف رابطاً: مسافات بره، http بيترقى https،
    ومن غير مخطط بيتحط https://، والمضيف حروف صغيرة."""
    raw = _text(value).strip()
    if not raw or any(ch.isspace() for ch in raw):
        return ""
    lowered = raw.lower()
    if lowered.startswith("https://"):
        rest = raw[8:]
    elif lowered.startswith("http://"):
        rest = raw[7:]
    elif "://" in raw:
        return ""
    else:
        rest = raw
    host, sep, tail = rest.partition("/")
    host = host.lower()
    if not _HOST_RE.fullmatch(host):
        return ""
    return "https://" + host + (sep + tail if sep else "")


def is_valid_url(value):
    return bool(normalize_url(value))


def url_host(value):
    """مضيف الرابط بعد التنضيف؛ الغلط = \"\"."""
    clean = normalize_url(value)
    if not clean:
        return ""
    return clean[8:].split("/")[0]


def password_points(password):
    """نقاط قوة الصيغة 0..100: طول لحد 40 وأربع فئات ×15."""
    text = _text(password)
    points = min(len(text), 16) / 16 * 40
    if any(ch.islower() for ch in text):
        points += 15
    if any(ch.isupper() for ch in text):
        points += 15
    if any(ch.isdigit() for ch in text):
        points += 15
    if any(not ch.isalnum() and not ch.isspace() for ch in text):
        points += 15
    return int(math.floor(min(100.0, points) + 0.5))


def password_level(password):
    """مستوى القوة من النقاط: ضعيفة/متوسطة/قوية/ممتازة."""
    points = password_points(password)
    if points >= 85:
        return "ممتازة"
    if points >= 65:
        return "قوية"
    if points >= 40:
        return "متوسطة"
    return "ضعيفة"


def late_book_fine(days):
    """غرامة تأخير كتاب: 5 جنيهات لليوم، والسالب = 0."""
    return _norm(max(0.0, _num(days)) * 5)


def queue_wait_minutes(queue, per_person=10):
    """انتظار الدور: اللي قبلك × دقائق الحالة، مقرب لخانة."""
    before = max(0.0, _num(queue) - 1)
    return _round1(before * max(0.0, _num(per_person)))


def irrigation_liters(area_feddan, moisture):
    """ماء ري تقريبي باللتر لرفع الرطوبة لهدف 70٪."""
    area = max(0.0, _num(area_feddan))
    gap = max(0.0, 70 - _num(moisture))
    return _norm(math.floor(area * gap / 70 * 4200 + 0.5))


def museum_group_discount(visitors):
    """خصم مجموعة المتحف ٪: 5 زوار 10٪ و10 زوار 20٪."""
    count = _num(visitors)
    if count >= 10:
        return 20
    if count >= 5:
        return 10
    return 0


def gym_renewal_needed(remaining, total):
    """التجديد قريب لو الباقي 20٪ أو أقل من الكل."""
    whole = _num(total)
    if whole <= 0:
        return False
    return _num(remaining) / whole <= 0.2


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


def validate_density(value, line=None):
    """سلاسل {عنوان، قيم} أو [عنوان، [قيم]]: 2..6 × 3..24."""
    out, titles = [], set()
    for item in _items(value, 2, 6, "رسم_موجات_كثافة", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            raw = item.get("قيم", item.get("values"))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            title, raw = _text(item[0]), item[1]
        else:
            raise SahlError(
                "عنصر رسم_موجات_كثافة لازم {عنوان، قيم}", line)
        if not title or title in titles:
            raise SahlError(
                "عنصر رسم_موجات_كثافة من غير عنوان أو مكرر", line)
        if not isinstance(raw, (list, tuple)) \
                or not 3 <= len(raw) <= 24:
            raise SahlError(
                "سلسلة رسم_موجات_كثافة من 3 لـ24 قيمة", line)
        values = [_norm(_num(v)) for v in raw]
        if any(v < 0 for v in values):
            raise SahlError(
                "قيم رسم_موجات_كثافة ماينفعش تكون سالبة", line)
        titles.add(title)
        out.append({"عنوان": title, "قيم": values,
                    "مجموع": _norm(sum(values)),
                    "متوسط": _round1(sum(values) / len(values)),
                    "قمة": _norm(max(values))})
    return out


def validate_rings(value, line=None):
    rows = _rows(value, 2, 6, "رسم_حلقات_متحدة", line,
                 [("قيمة", "value"), ("هدف", "target")])
    for row in rows:
        if row["قيمة"] < 0 or row["هدف"] <= 0:
            raise SahlError(
                "رسم_حلقات_متحدة القيمة مش سالبة والهدف موجب", line)
        row["نسبة"] = ring_percent(row["قيمة"], row["هدف"])
    return rows


def validate_mirror(value, line=None):
    rows = _rows(value, 2, 8, "رسم_أعمدة_مرآة", line,
                 [("يمين", "right"), ("شمال", "left")])
    for row in rows:
        if row["يمين"] < 0 or row["شمال"] < 0:
            raise SahlError(
                "قيم رسم_أعمدة_مرآة ماينفعش تكون سالبة", line)
        row["فرق"] = mirror_diff(row["يمين"], row["شمال"])
        row["مجموع"] = _norm(row["يمين"] + row["شمال"])
    return rows


def validate_step(value, line=None):
    rows = _rows(value, 2, 12, "رسم_خط_درجي", line,
                 [("قيمة", "value")])
    previous = None
    for row in rows:
        row["تغير"] = 0 if previous is None else step_jump(
            previous, row["قيمة"])
        previous = row["قيمة"]
    return rows


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_موجات_كثافة", "density_value", "densityValue", 1, 1),
    ("حدث_موجات_كثافة", "update_density", "updateDensity", 2, 2),
    ("أقوى_موجة_كثافة", "density_strongest", "densityStrongest", 1, 1),
    ("قيمة_حلقات", "rings_value", "ringsValue", 1, 1),
    ("حدث_حلقات", "update_rings", "updateRings", 2, 2),
    ("أكمل_حلقة", "rings_fullest", "ringsFullest", 1, 1),
    ("قيمة_مرآة", "mirror_value", "mirrorValue", 1, 1),
    ("حدث_مرآة", "update_mirror", "updateMirror", 2, 2),
    ("أكبر_فرق_مرآة", "mirror_biggest_diff", "mirrorBiggestDiff", 1, 1),
    ("قيمة_درجي", "step_value", "stepValue", 1, 1),
    ("حدث_درجي", "update_step", "updateStep", 2, 2),
    ("أكبر_قفزة_درجية", "step_biggest_jump", "stepBiggestJump", 1, 1),
    ("قيمة_مستوى_صعوبة", "difficulty_value", "difficultyValue", 1, 1),
    ("عين_مستوى_صعوبة", "set_difficulty", "setDifficulty", 2, 2),
    ("عامل_صعوبة_منتقي", "difficulty_picker_factor",
     "difficultyPickerFactor", 1, 1),
    ("قيمة_عائلة_خط", "font_family_value", "fontFamilyValue", 1, 1),
    ("عين_عائلة_خط", "set_font_family", "setFontFamily", 2, 2),
    ("احتياطي_عائلة_خط", "font_family_fallback",
     "fontFamilyFallback", 1, 1),
    ("قيمة_دقة_عرض", "resolution_value", "resolutionValue", 1, 1),
    ("عين_دقة_عرض", "set_resolution", "setResolution", 2, 2),
    ("أبعاد_دقة_منتقي", "resolution_picker_size",
     "resolutionPickerSize", 1, 1),
    ("قيمة_معدل_إطارات", "frame_rate_value", "frameRateValue", 1, 1),
    ("عين_معدل_إطارات", "set_frame_rate", "setFrameRate", 2, 2),
    ("زمن_إطار_منتقي", "frame_rate_ms", "frameRateMs", 1, 1),
    ("قيمة_رابط_موقع", "url_value", "urlValue", 1, 1),
    ("عين_رابط_موقع", "set_url", "setUrl", 2, 2),
    ("هل_رابط_موقع_صحيح", "url_valid", "urlValid", 1, 1),
    ("مضيف_رابط_موقع", "url_picker_host", "urlPickerHost", 1, 1),
    ("قيمة_قوة_كلمة_سر", "password_strength_value",
     "passwordStrengthValue", 1, 1),
    ("عين_قوة_كلمة_سر", "set_password_strength",
     "setPasswordStrength", 2, 2),
    ("نقاط_حقل_كلمة_سر", "password_field_points",
     "passwordFieldPoints", 1, 1),
    ("قيمة_كتاب_مكتبة", "glass_library_book_value",
     "glassLibraryBookValue", 1, 1),
    ("بدل_استعارة_كتاب", "toggle_book_borrowed",
     "toggleBookBorrowed", 1, 1),
    ("مدد_إعارة_كتاب", "extend_book_loan", "extendBookLoan", 1, 1),
    ("قيمة_موعد_عيادة", "glass_clinic_value", "glassClinicValue", 1, 1),
    ("بدل_تأكيد_موعد", "toggle_clinic_confirmed",
     "toggleClinicConfirmed", 1, 1),
    ("قدم_دور_عيادة", "advance_clinic_queue",
     "advanceClinicQueue", 1, 1),
    ("قيمة_محصول_مزرعة", "glass_farm_crop_value",
     "glassFarmCropValue", 1, 1),
    ("عين_رطوبة_محصول", "set_crop_moisture", "setCropMoisture", 2, 2),
    ("حالة_محصول_مزرعة", "glass_farm_crop_status",
     "glassFarmCropStatus", 1, 1),
    ("قيمة_إصلاح_ورشة", "glass_workshop_value",
     "glassWorkshopValue", 1, 1),
    ("قدم_إصلاح_ورشة", "advance_workshop_repair",
     "advanceWorkshopRepair", 1, 1),
    ("عين_تكلفة_إصلاح", "set_workshop_cost", "setWorkshopCost", 2, 2),
    ("قيمة_تذكرة_متحف", "glass_museum_value", "glassMuseumValue", 1, 1),
    ("عين_زوار_متحف", "set_museum_visitors", "setMuseumVisitors", 2, 2),
    ("إجمالي_تذكرة_متحف", "glass_museum_total",
     "glassMuseumTotal", 1, 1),
    ("قيمة_اشتراك_نادي", "glass_gym_value", "glassGymValue", 1, 1),
    ("استخدم_حصة_نادي", "use_gym_session", "useGymSession", 1, 1),
    ("حصص_باقية_نادي", "glass_gym_remaining",
     "glassGymRemaining", 1, 1),
    ("قمة_كثافة_نسبية", "density_peak_ratio", "densityPeakRatio", 1, 1),
    ("نسبة_حلقة", "ring_percent", "ringPercent", 2, 2),
    ("فرق_مرآة", "mirror_diff", "mirrorDiff", 2, 2),
    ("قفزة_درجية", "step_jump", "stepJump", 2, 2),
    ("عامل_مستوى_صعوبة", "difficulty_factor", "difficultyFactor", 1, 1),
    ("خط_احتياطي_عائلة", "font_fallback", "fontFallback", 1, 1),
    ("أبعاد_دقة", "resolution_size", "resolutionSize", 1, 1),
    ("ميجابكسل_دقة", "resolution_megapixels",
     "resolutionMegapixels", 1, 1),
    ("زمن_إطار_ملي", "frame_ms", "frameMs", 1, 1),
    ("نظف_رابط_موقع", "normalize_url", "normalizeUrl", 1, 1),
    ("هل_صيغة_رابط_موقع", "is_valid_url", "isValidUrl", 1, 1),
    ("مضيف_رابط", "url_host", "urlHost", 1, 1),
    ("نقاط_قوة_كلمة_سر", "password_points", "passwordPoints", 1, 1),
    ("مستوى_قوة_كلمة_سر", "password_level", "passwordLevel", 1, 1),
    ("غرامة_تأخير_كتاب", "late_book_fine", "lateBookFine", 1, 1),
    ("انتظار_دور_عيادة", "queue_wait_minutes",
     "queueWaitMinutes", 1, 2),
    ("ماء_ري_محصول", "irrigation_liters", "irrigationLiters", 2, 2),
    ("خصم_مجموعة_متحف", "museum_group_discount",
     "museumGroupDiscount", 1, 1),
    ("هل_تجديد_نادي_قريب", "gym_renewal_needed",
     "gymRenewalNeeded", 2, 2),
    ("مكونات_أندرويد_ف", "android_v_components",
     "androidVComponents", 0, 0),
]
WAVE_V_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_V_ARITY[_ar] = (_lo, _hi, f"SahlWaveV.{_java}")
    WAVE_V_ARITY[_en] = (_lo, _hi, f"SahlWaveV.{_java}")

_CONTAINER_SPECS = [
    ("رسم_موجات_كثافة", "density_ridges", "densityRidges"),
    ("رسم_حلقات_متحدة", "concentric_rings", "concentricRings"),
    ("رسم_أعمدة_مرآة", "mirror_bars", "mirrorBars"),
    ("رسم_خط_درجي", "step_line", "stepLine"),
    ("منتقي_مستوى_صعوبة", "difficulty_picker", "difficultyPicker"),
    ("منتقي_عائلة_خط", "font_family_picker", "fontFamilyPicker"),
    ("منتقي_دقة_عرض", "resolution_picker", "resolutionPicker"),
    ("منتقي_معدل_إطارات", "frame_rate_picker", "frameRatePicker"),
    ("حقل_رابط_موقع", "url_input", "urlInput"),
    ("حقل_قوة_كلمة_سر", "password_strength_input",
     "passwordStrengthInput"),
    ("بطاقة_كتاب_مكتبة", "glass_library_book_card",
     "glassLibraryBookCard"),
    ("بطاقة_موعد_عيادة", "glass_clinic_card", "glassClinicCard"),
    ("بطاقة_محصول_مزرعة", "glass_farm_crop_card",
     "glassFarmCropCard"),
    ("بطاقة_إصلاح_ورشة", "glass_workshop_card",
     "glassWorkshopCard"),
    ("بطاقة_تذكرة_متحف", "glass_museum_card", "glassMuseumCard"),
    ("بطاقة_اشتراك_نادي", "glass_gym_card", "glassGymCard"),
]
WAVE_V_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_V_CONTAINER[_ar] = f"SahlWaveV.{_java}"
    WAVE_V_CONTAINER[_en] = f"SahlWaveV.{_java}"
ANDROID_V_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_v(stmts, errors):
    """فحص دلالي للحرفيات: رسوم ومنتقيات وحقول وبطاقات."""
    list_checks = {
        "رسم_موجات_كثافة": validate_density,
        "density_ridges": validate_density,
        "رسم_حلقات_متحدة": validate_rings,
        "concentric_rings": validate_rings,
        "رسم_أعمدة_مرآة": validate_mirror, "mirror_bars": validate_mirror,
        "رسم_خط_درجي": validate_step, "step_line": validate_step,
    }
    known = {
        "منتقي_مستوى_صعوبة": ([c for c, _n, _f in DIFFICULTIES],
                               "مستوى صعوبة مش معروف"),
        "difficulty_picker": ([c for c, _n, _f in DIFFICULTIES],
                              "مستوى صعوبة مش معروف"),
        "منتقي_عائلة_خط": ([c for c, _n, _s in FONT_FAMILIES],
                            "عائلة خط مش معروفة"),
        "font_family_picker": ([c for c, _n, _s in FONT_FAMILIES],
                               "عائلة خط مش معروفة"),
        "منتقي_دقة_عرض": ([c for c, _n, _w, _h in RESOLUTIONS],
                           "دقة عرض مش معروفة"),
        "resolution_picker": ([c for c, _n, _w, _h in RESOLUTIONS],
                              "دقة عرض مش معروفة"),
        "منتقي_معدل_إطارات": ([c for c, _n in FRAME_RATES],
                               "معدل إطارات مش معروف"),
        "frame_rate_picker": ([c for c, _n in FRAME_RATES],
                              "معدل إطارات مش معروف"),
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
                if name in ("حقل_رابط_موقع", "url_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_url(lit):
                        errors.append(SahlError(
                            f"حقل_رابط_موقع رابط مش صالح «{lit}»",
                            node[3]))
                if name in ("بطاقة_موعد_عيادة", "glass_clinic_card") \
                        and len(args) > 2:
                    lit = _literal(args[2])
                    if isinstance(lit, str) and lit \
                            and _time_minutes(lit) < 0:
                        errors.append(SahlError(
                            "بطاقة_موعد_عيادة وقت بصيغة HH:MM",
                            node[3]))
                if name in ("بطاقة_كتاب_مكتبة",
                            "glass_library_book_card") \
                        and len(args) > 2:
                    lit = _literal(args[2])
                    if isinstance(lit, (int, float)) and lit <= 0:
                        errors.append(SahlError(
                            "عدد صفحات الكتاب لازم يكون موجباً",
                            node[3]))


def make_wave_v_builtins(out=None, call_value=None):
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

    def copy_rows(rows):
        out = []
        for row in rows:
            copied = dict(row)
            if isinstance(copied.get("قيم"), list):
                copied["قيم"] = list(copied["قيم"])
            out.append(copied)
        return out

    def chart_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return copy_rows(h["value"])
        return fn

    def chart_update(kind, name, validate):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            h["value"] = validate(a[1], line)
            out = copy_rows(h["value"])
            fire(h, out, line)
            return out
        return fn

    def chart_best(kind, name, key, absolute=False):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            score = (lambda r: abs(r[key])) if absolute \
                else (lambda r: r[key])
            return copy_rows([max(h["value"], key=score)])[0]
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

    def b_url(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_رابط_موقع", line)
        raw = _text(a[1]) if len(a) > 1 else ""
        value = normalize_url(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                f"حقل_رابط_موقع رابط مش صالح «{raw}»", line)
        show(f"[حقل رابط موقع: {_text(a[0])}]")
        return handle("حقل_رابط_موقع", title=_text(a[0]),
                      value=value, __cb=cb)

    def b_url_set(a, line):
        arity(a, 2, 2, "عين_رابط_موقع", line)
        h = as_handle(a[0], ("حقل_رابط_موقع",), "عين_رابط_موقع", line)
        raw = _text(a[1])
        value = normalize_url(raw) if raw else ""
        if raw and not value:
            raise SahlError(
                f"عين_رابط_موقع رابط مش صالح «{raw}»", line)
        return set_value(h, "value", value, line)

    def password_value(h):
        # النص الخام مابيطلعش بره المكون أبداً: قوة ومقنع بس
        secret = h["secret"]
        return {"طول": len(secret),
                "نقاط": password_points(secret),
                "مستوى": password_level(secret),
                "مقنع": "•" * len(secret)}

    def b_password(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_قوة_كلمة_سر", line)
        show(f"[حقل قوة كلمة سر: {_text(a[0])}]")
        return handle("حقل_قوة_كلمة_سر", title=_text(a[0]),
                      secret=_text(a[1]) if len(a) > 1 else "",
                      __cb=cb)

    def b_password_set(a, line):
        arity(a, 2, 2, "عين_قوة_كلمة_سر", line)
        h = as_handle(a[0], ("حقل_قوة_كلمة_سر",),
                      "عين_قوة_كلمة_سر", line)
        secret = _text(a[1])
        if h["secret"] != secret:
            h["secret"] = secret
            fire(h, password_value(h), line)
        return password_value(h)

    # ---------- زجاج ----------
    def b_book(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 5, "بطاقة_كتاب_مكتبة", line)
        pages = int(_num(a[2])) if len(a) > 2 else 0
        if len(a) > 2 and pages <= 0:
            raise SahlError("عدد صفحات الكتاب لازم يكون موجباً", line)
        show(f"[بطاقة كتاب مكتبة: {_text(a[0])}]")
        return handle("بطاقة_كتاب_مكتبة", name=_text(a[0]),
                      author=_text(a[1]), pages=pages,
                      image=_text(a[3]) if len(a) > 3 else "",
                      borrowed=bool(a[4]) if len(a) > 4 else False,
                      days=14 if len(a) > 4 and a[4] else 0, __cb=cb)

    def book_value(h):
        return {"اسم": h["name"], "مؤلف": h["author"],
                "صفحات": h["pages"], "صورة": h["image"],
                "مستعار": h["borrowed"], "أيام": h["days"]}

    def b_book_toggle(a, line):
        arity(a, 1, 1, "بدل_استعارة_كتاب", line)
        h = as_handle(a[0], ("بطاقة_كتاب_مكتبة",),
                      "بدل_استعارة_كتاب", line)
        h["borrowed"] = not h["borrowed"]
        h["days"] = 14 if h["borrowed"] else 0
        fire(h, h["borrowed"], line)
        return h["borrowed"]

    def b_book_extend(a, line):
        arity(a, 1, 1, "مدد_إعارة_كتاب", line)
        h = as_handle(a[0], ("بطاقة_كتاب_مكتبة",),
                      "مدد_إعارة_كتاب", line)
        if h["borrowed"]:
            h["days"] = int(_clamp(h["days"] + 7, 0, 60))
            fire(h, book_value(h), line)
        return book_value(h)

    def b_clinic(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 6, "بطاقة_موعد_عيادة", line)
        if _time_minutes(a[2]) < 0:
            raise SahlError(
                "بطاقة_موعد_عيادة وقت بصيغة HH:MM", line)
        queue = int(_num(a[3]))
        if queue < 1:
            raise SahlError("رقم دور العيادة لازم يبدأ من 1", line)
        show(f"[بطاقة موعد عيادة: {_text(a[0])}]")
        return handle("بطاقة_موعد_عيادة", name=_text(a[0]),
                      doctor=_text(a[1]), time=_text(a[2]),
                      queue=queue,
                      image=_text(a[4]) if len(a) > 4 else "",
                      confirmed=bool(a[5]) if len(a) > 5 else False,
                      __cb=cb)

    def clinic_value(h):
        return {"اسم": h["name"], "طبيب": h["doctor"],
                "وقت": h["time"], "دور": h["queue"],
                "قبل_دورك": max(0, h["queue"] - 1),
                "انتظار_دقائق": queue_wait_minutes(h["queue"]),
                "صورة": h["image"], "مؤكد": h["confirmed"]}

    def b_clinic_toggle(a, line):
        arity(a, 1, 1, "بدل_تأكيد_موعد", line)
        h = as_handle(a[0], ("بطاقة_موعد_عيادة",),
                      "بدل_تأكيد_موعد", line)
        h["confirmed"] = not h["confirmed"]
        fire(h, h["confirmed"], line)
        return h["confirmed"]

    def b_clinic_advance(a, line):
        arity(a, 1, 1, "قدم_دور_عيادة", line)
        h = as_handle(a[0], ("بطاقة_موعد_عيادة",),
                      "قدم_دور_عيادة", line)
        if h["queue"] > 1:
            h["queue"] -= 1
            fire(h, clinic_value(h), line)
        return clinic_value(h)

    def crop_status(moisture):
        if moisture < 30:
            return "جاف"
        if moisture < 70:
            return "مناسب"
        return "رطب"

    def b_crop(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_محصول_مزرعة", line)
        area = _num(a[1])
        if area <= 0:
            raise SahlError("مساحة المحصول لازم تكون موجبة", line)
        show(f"[بطاقة محصول مزرعة: {_text(a[0])}]")
        return handle("بطاقة_محصول_مزرعة", name=_text(a[0]),
                      area=_norm(area),
                      moisture=_clamp(a[2], 0, 100),
                      image=_text(a[3]) if len(a) > 3 else "",
                      __cb=cb)

    def crop_value(h):
        return {"اسم": h["name"], "مساحة_فدان": h["area"],
                "رطوبة": h["moisture"], "صورة": h["image"],
                "حالة": crop_status(h["moisture"]),
                "ماء_ري_لتر": irrigation_liters(h["area"],
                                                h["moisture"])}

    def b_crop_moisture(a, line):
        arity(a, 2, 2, "عين_رطوبة_محصول", line)
        h = as_handle(a[0], ("بطاقة_محصول_مزرعة",),
                      "عين_رطوبة_محصول", line)
        moisture = _clamp(a[1], 0, 100)
        if h["moisture"] != moisture:
            h["moisture"] = moisture
            fire(h, crop_value(h), line)
        return crop_value(h)

    def b_workshop(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_إصلاح_ورشة", line)
        cost = _num(a[1])
        if cost < 0:
            raise SahlError("تكلفة الإصلاح ماينفعش تكون سالبة", line)
        show(f"[بطاقة إصلاح ورشة: {_text(a[0])}]")
        return handle("بطاقة_إصلاح_ورشة", name=_text(a[0]),
                      cost=_norm(cost),
                      progress=_clamp(a[2], 0, 100),
                      image=_text(a[3]) if len(a) > 3 else "",
                      __cb=cb)

    def workshop_value(h):
        return {"اسم": h["name"], "تكلفة": h["cost"],
                "تقدم": h["progress"], "صورة": h["image"],
                "حالة": "خلص" if h["progress"] >= 100 else "جاري"}

    def b_workshop_advance(a, line):
        arity(a, 1, 1, "قدم_إصلاح_ورشة", line)
        h = as_handle(a[0], ("بطاقة_إصلاح_ورشة",),
                      "قدم_إصلاح_ورشة", line)
        if h["progress"] < 100:
            h["progress"] = _clamp(h["progress"] + 10, 0, 100)
            fire(h, workshop_value(h), line)
        return workshop_value(h)

    def b_workshop_cost(a, line):
        arity(a, 2, 2, "عين_تكلفة_إصلاح", line)
        h = as_handle(a[0], ("بطاقة_إصلاح_ورشة",),
                      "عين_تكلفة_إصلاح", line)
        cost = _num(a[1])
        if cost < 0:
            raise SahlError("تكلفة الإصلاح ماينفعش تكون سالبة", line)
        if h["cost"] != _norm(cost):
            h["cost"] = _norm(cost)
            fire(h, workshop_value(h), line)
        return workshop_value(h)

    def b_museum(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_تذكرة_متحف", line)
        price = _num(a[1])
        if price < 0:
            raise SahlError("سعر التذكرة ماينفعش يكون سالباً", line)
        show(f"[بطاقة تذكرة متحف: {_text(a[0])}]")
        return handle("بطاقة_تذكرة_متحف", name=_text(a[0]),
                      price=_norm(price),
                      visitors=int(_clamp(a[2], 1, 50))
                      if len(a) > 2 else 1,
                      image=_text(a[3]) if len(a) > 3 else "",
                      __cb=cb)

    def museum_value(h):
        discount = museum_group_discount(h["visitors"])
        total = _round1(h["price"] * h["visitors"]
                        * (100 - discount) / 100)
        return {"اسم": h["name"], "سعر": h["price"],
                "زوار": h["visitors"], "صورة": h["image"],
                "خصم": discount, "إجمالي": total}

    def b_museum_visitors(a, line):
        arity(a, 2, 2, "عين_زوار_متحف", line)
        h = as_handle(a[0], ("بطاقة_تذكرة_متحف",),
                      "عين_زوار_متحف", line)
        visitors = int(_clamp(a[1], 1, 50))
        if h["visitors"] != visitors:
            h["visitors"] = visitors
            fire(h, museum_value(h), line)
        return museum_value(h)

    def b_gym(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_اشتراك_نادي", line)
        total = int(_num(a[1]))
        if total <= 0:
            raise SahlError("حصص الاشتراك لازم تكون موجبة", line)
        used = int(_clamp(a[2], 0, total)) if len(a) > 2 else 0
        show(f"[بطاقة اشتراك نادي: {_text(a[0])}]")
        return handle("بطاقة_اشتراك_نادي", name=_text(a[0]),
                      total=total, used=used,
                      image=_text(a[3]) if len(a) > 3 else "",
                      __cb=cb)

    def gym_value(h):
        remaining = h["total"] - h["used"]
        return {"اسم": h["name"], "حصص": h["total"],
                "مستخدم": h["used"], "باقي": remaining,
                "صورة": h["image"],
                "نسبة_مستخدم": _round1(h["used"] / h["total"] * 100),
                "تجديد_قريب": gym_renewal_needed(remaining,
                                                  h["total"])}

    def b_gym_use(a, line):
        arity(a, 1, 1, "استخدم_حصة_نادي", line)
        h = as_handle(a[0], ("بطاقة_اشتراك_نادي",),
                      "استخدم_حصة_نادي", line)
        if h["used"] < h["total"]:
            h["used"] += 1
            fire(h, gym_value(h), line)
        return gym_value(h)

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

    difficulty_codes = [c for c, _n, _f in DIFFICULTIES]
    font_codes = [c for c, _n, _s in FONT_FAMILIES]
    resolution_codes = [c for c, _n, _w, _h in RESOLUTIONS]
    frame_codes = [c for c, _n in FRAME_RATES]

    builtins = {
        "رسم_موجات_كثافة": chart("رسم_موجات_كثافة", "موجات كثافة",
                                 validate_density),
        "density_ridges": chart("رسم_موجات_كثافة", "موجات كثافة",
                                validate_density),
        "رسم_حلقات_متحدة": chart("رسم_حلقات_متحدة", "حلقات متحدة",
                                 validate_rings),
        "concentric_rings": chart("رسم_حلقات_متحدة", "حلقات متحدة",
                                  validate_rings),
        "رسم_أعمدة_مرآة": chart("رسم_أعمدة_مرآة", "أعمدة مرآة",
                                validate_mirror),
        "mirror_bars": chart("رسم_أعمدة_مرآة", "أعمدة مرآة",
                             validate_mirror),
        "رسم_خط_درجي": chart("رسم_خط_درجي", "خط درجي",
                              validate_step),
        "step_line": chart("رسم_خط_درجي", "خط درجي", validate_step),
        "منتقي_مستوى_صعوبة": picker(
            "منتقي_مستوى_صعوبة", difficulty_codes, "متوسط",
            "منتقي مستوى صعوبة", "مستوى صعوبة مش معروف"),
        "difficulty_picker": picker(
            "منتقي_مستوى_صعوبة", difficulty_codes, "متوسط",
            "منتقي مستوى صعوبة", "مستوى صعوبة مش معروف"),
        "منتقي_عائلة_خط": picker(
            "منتقي_عائلة_خط", font_codes, "plex",
            "منتقي عائلة خط", "عائلة خط مش معروفة"),
        "font_family_picker": picker(
            "منتقي_عائلة_خط", font_codes, "plex",
            "منتقي عائلة خط", "عائلة خط مش معروفة"),
        "منتقي_دقة_عرض": picker(
            "منتقي_دقة_عرض", resolution_codes, "1080p",
            "منتقي دقة عرض", "دقة عرض مش معروفة"),
        "resolution_picker": picker(
            "منتقي_دقة_عرض", resolution_codes, "1080p",
            "منتقي دقة عرض", "دقة عرض مش معروفة"),
        "منتقي_معدل_إطارات": picker(
            "منتقي_معدل_إطارات", frame_codes, "60",
            "منتقي معدل إطارات", "معدل إطارات مش معروف"),
        "frame_rate_picker": picker(
            "منتقي_معدل_إطارات", frame_codes, "60",
            "منتقي معدل إطارات", "معدل إطارات مش معروف"),
        "حقل_رابط_موقع": b_url, "url_input": b_url,
        "حقل_قوة_كلمة_سر": b_password,
        "password_strength_input": b_password,
        "بطاقة_كتاب_مكتبة": b_book,
        "glass_library_book_card": b_book,
        "بطاقة_موعد_عيادة": b_clinic, "glass_clinic_card": b_clinic,
        "بطاقة_محصول_مزرعة": b_crop, "glass_farm_crop_card": b_crop,
        "بطاقة_إصلاح_ورشة": b_workshop,
        "glass_workshop_card": b_workshop,
        "بطاقة_تذكرة_متحف": b_museum, "glass_museum_card": b_museum,
        "بطاقة_اشتراك_نادي": b_gym, "glass_gym_card": b_gym,
        "قيمة_موجات_كثافة": chart_value("رسم_موجات_كثافة",
                                        "قيمة_موجات_كثافة"),
        "حدث_موجات_كثافة": chart_update("رسم_موجات_كثافة",
                                        "حدث_موجات_كثافة",
                                        validate_density),
        "أقوى_موجة_كثافة": chart_best("رسم_موجات_كثافة",
                                      "أقوى_موجة_كثافة", "مجموع"),
        "قيمة_حلقات": chart_value("رسم_حلقات_متحدة", "قيمة_حلقات"),
        "حدث_حلقات": chart_update("رسم_حلقات_متحدة", "حدث_حلقات",
                                  validate_rings),
        "أكمل_حلقة": chart_best("رسم_حلقات_متحدة", "أكمل_حلقة",
                                "نسبة"),
        "قيمة_مرآة": chart_value("رسم_أعمدة_مرآة", "قيمة_مرآة"),
        "حدث_مرآة": chart_update("رسم_أعمدة_مرآة", "حدث_مرآة",
                                 validate_mirror),
        "أكبر_فرق_مرآة": chart_best("رسم_أعمدة_مرآة",
                                    "أكبر_فرق_مرآة", "فرق", True),
        "قيمة_درجي": chart_value("رسم_خط_درجي", "قيمة_درجي"),
        "حدث_درجي": chart_update("رسم_خط_درجي", "حدث_درجي",
                                 validate_step),
        "أكبر_قفزة_درجية": chart_best("رسم_خط_درجي",
                                      "أكبر_قفزة_درجية", "تغير", True),
        "قيمة_مستوى_صعوبة": getter("منتقي_مستوى_صعوبة",
                                    "قيمة_مستوى_صعوبة"),
        "عين_مستوى_صعوبة": picker_set(
            "منتقي_مستوى_صعوبة", difficulty_codes,
            "عين_مستوى_صعوبة", "مستوى صعوبة مش معروف"),
        "عامل_صعوبة_منتقي": lambda a, line: difficulty_factor(
            getter("منتقي_مستوى_صعوبة", "عامل_صعوبة_منتقي")(a, line)),
        "قيمة_عائلة_خط": getter("منتقي_عائلة_خط", "قيمة_عائلة_خط"),
        "عين_عائلة_خط": picker_set(
            "منتقي_عائلة_خط", font_codes, "عين_عائلة_خط",
            "عائلة خط مش معروفة"),
        "احتياطي_عائلة_خط": lambda a, line: font_fallback(
            getter("منتقي_عائلة_خط", "احتياطي_عائلة_خط")(a, line)),
        "قيمة_دقة_عرض": getter("منتقي_دقة_عرض", "قيمة_دقة_عرض"),
        "عين_دقة_عرض": picker_set(
            "منتقي_دقة_عرض", resolution_codes, "عين_دقة_عرض",
            "دقة عرض مش معروفة"),
        "أبعاد_دقة_منتقي": lambda a, line: resolution_size(
            getter("منتقي_دقة_عرض", "أبعاد_دقة_منتقي")(a, line)),
        "قيمة_معدل_إطارات": getter("منتقي_معدل_إطارات",
                                    "قيمة_معدل_إطارات"),
        "عين_معدل_إطارات": picker_set(
            "منتقي_معدل_إطارات", frame_codes, "عين_معدل_إطارات",
            "معدل إطارات مش معروف"),
        "زمن_إطار_منتقي": lambda a, line: frame_ms(
            getter("منتقي_معدل_إطارات", "زمن_إطار_منتقي")(a, line)),
        "قيمة_رابط_موقع": getter("حقل_رابط_موقع", "قيمة_رابط_موقع"),
        "عين_رابط_موقع": b_url_set,
        "هل_رابط_موقع_صحيح": lambda a, line: is_valid_url(
            getter("حقل_رابط_موقع", "هل_رابط_موقع_صحيح")(a, line)),
        "مضيف_رابط_موقع": lambda a, line: url_host(
            getter("حقل_رابط_موقع", "مضيف_رابط_موقع")(a, line)),
        "قيمة_قوة_كلمة_سر": lambda a, line: password_value(
            as_handle(a[0], ("حقل_قوة_كلمة_سر",),
                      "قيمة_قوة_كلمة_سر", line)),
        "عين_قوة_كلمة_سر": b_password_set,
        "نقاط_حقل_كلمة_سر": lambda a, line: password_value(
            as_handle(a[0], ("حقل_قوة_كلمة_سر",),
                      "نقاط_حقل_كلمة_سر", line))["نقاط"],
        "قيمة_كتاب_مكتبة": lambda a, line: book_value(
            as_handle(a[0], ("بطاقة_كتاب_مكتبة",),
                      "قيمة_كتاب_مكتبة", line)),
        "بدل_استعارة_كتاب": b_book_toggle,
        "مدد_إعارة_كتاب": b_book_extend,
        "قيمة_موعد_عيادة": lambda a, line: clinic_value(
            as_handle(a[0], ("بطاقة_موعد_عيادة",),
                      "قيمة_موعد_عيادة", line)),
        "بدل_تأكيد_موعد": b_clinic_toggle,
        "قدم_دور_عيادة": b_clinic_advance,
        "قيمة_محصول_مزرعة": lambda a, line: crop_value(
            as_handle(a[0], ("بطاقة_محصول_مزرعة",),
                      "قيمة_محصول_مزرعة", line)),
        "عين_رطوبة_محصول": b_crop_moisture,
        "حالة_محصول_مزرعة": lambda a, line: crop_value(
            as_handle(a[0], ("بطاقة_محصول_مزرعة",),
                      "حالة_محصول_مزرعة", line))["حالة"],
        "قيمة_إصلاح_ورشة": lambda a, line: workshop_value(
            as_handle(a[0], ("بطاقة_إصلاح_ورشة",),
                      "قيمة_إصلاح_ورشة", line)),
        "قدم_إصلاح_ورشة": b_workshop_advance,
        "عين_تكلفة_إصلاح": b_workshop_cost,
        "قيمة_تذكرة_متحف": lambda a, line: museum_value(
            as_handle(a[0], ("بطاقة_تذكرة_متحف",),
                      "قيمة_تذكرة_متحف", line)),
        "عين_زوار_متحف": b_museum_visitors,
        "إجمالي_تذكرة_متحف": lambda a, line: museum_value(
            as_handle(a[0], ("بطاقة_تذكرة_متحف",),
                      "إجمالي_تذكرة_متحف", line))["إجمالي"],
        "قيمة_اشتراك_نادي": lambda a, line: gym_value(
            as_handle(a[0], ("بطاقة_اشتراك_نادي",),
                      "قيمة_اشتراك_نادي", line)),
        "استخدم_حصة_نادي": b_gym_use,
        "حصص_باقية_نادي": lambda a, line: gym_value(
            as_handle(a[0], ("بطاقة_اشتراك_نادي",),
                      "حصص_باقية_نادي", line))["باقي"],
        "قمة_كثافة_نسبية": pure(density_peak_ratio, 1, 1,
                                 "قمة_كثافة_نسبية"),
        "نسبة_حلقة": pure(ring_percent, 2, 2, "نسبة_حلقة"),
        "فرق_مرآة": pure(mirror_diff, 2, 2, "فرق_مرآة"),
        "قفزة_درجية": pure(step_jump, 2, 2, "قفزة_درجية"),
        "عامل_مستوى_صعوبة": pure(difficulty_factor, 1, 1,
                                  "عامل_مستوى_صعوبة"),
        "خط_احتياطي_عائلة": pure(font_fallback, 1, 1,
                                  "خط_احتياطي_عائلة"),
        "أبعاد_دقة": pure(resolution_size, 1, 1, "أبعاد_دقة"),
        "ميجابكسل_دقة": pure(resolution_megapixels, 1, 1,
                              "ميجابكسل_دقة"),
        "زمن_إطار_ملي": pure(frame_ms, 1, 1, "زمن_إطار_ملي"),
        "نظف_رابط_موقع": pure(normalize_url, 1, 1, "نظف_رابط_موقع"),
        "هل_صيغة_رابط_موقع": pure(is_valid_url, 1, 1,
                                   "هل_صيغة_رابط_موقع"),
        "مضيف_رابط": pure(url_host, 1, 1, "مضيف_رابط"),
        "نقاط_قوة_كلمة_سر": pure(password_points, 1, 1,
                                  "نقاط_قوة_كلمة_سر"),
        "مستوى_قوة_كلمة_سر": pure(password_level, 1, 1,
                                   "مستوى_قوة_كلمة_سر"),
        "غرامة_تأخير_كتاب": pure(late_book_fine, 1, 1,
                                  "غرامة_تأخير_كتاب"),
        "انتظار_دور_عيادة": pure(queue_wait_minutes, 1, 2,
                                 "انتظار_دور_عيادة"),
        "ماء_ري_محصول": pure(irrigation_liters, 2, 2, "ماء_ري_محصول"),
        "خصم_مجموعة_متحف": pure(museum_group_discount, 1, 1,
                                 "خصم_مجموعة_متحف"),
        "هل_تجديد_نادي_قريب": pure(gym_renewal_needed, 2, 2,
                                    "هل_تجديد_نادي_قريب"),
        "مكونات_أندرويد_ف": pure(lambda: list(ANDROID_V_COMPONENTS),
                                 0, 0, "مكونات_أندرويد_ف"),
    }
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins and en not in builtins:
            builtins[en] = builtins[ar]
    return builtins
