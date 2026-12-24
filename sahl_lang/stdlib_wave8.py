"""مكتبة سهل wave8: تحقق بالتعليقات (@تحقق)، نوع نتيجة (نجاح/فشل)،
مناطق زمنية، وإطار اختبار مدمج (تأكد/اختبار).

الانعكاس (أعضاء_صنف/دوال_صنف) والتسلسل التلقائي (الى_قاموس/من_قاموس)
محتاجين بيانات الأصناف، فبيتنفذوا في المفسر (interpreter.py) وفي
مساعدات مولدة في APK (codegen.py) بنفس الدلالات؛ الوحدات هنا
(انعكاس/تسلسل) بتتسجل في السجل وبيكملها المفسر/المولد.

- نتيجة: قاموس معلّم {"__result": صح، "ناجح": ...، "القيمة"/"الخطأ"}
  بنفس التمثيل في APK (SahlStd) — نوع() بيرجع «نتيجة» وطباعتها
  «نجاح(قيمة)»/«فشل(خطأ)».
- كل دالة بتاخد (args, line) وبترمي SahlError عربي؛ مفيش استثناءات
  بايثون بتتسرب.
"""
import datetime
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .builtins import to_text, truthy
from .errors import SahlError

# ================= تحقق بالتعليقات =================
# @تحقق(أدنى=0، أقصى=120) / @تحقق(0، 120) / @تحقق(طول_أدنى=2، نمط="...")
# أو تعليقات مفردة: @مطلوب @أدنى(0) @أقصى(9) @طول_أدنى(2) @نمط("...")
# @بريد @رابط @ضمن([قيم]) — بتتفرض عند بناء الصنف وتعيين الحقل
# ومن_قاموس، و«أخطاء_تحقق» بتجمعها من غير رمي.

_RULE_KEYS = {
    "أدنى": "min", "ادنى": "min", "min": "min", "الحد_الأدنى": "min",
    "أقصى": "max", "اقصى": "max", "max": "max", "الحد_الأقصى": "max",
    "طول_أدنى": "min_length", "طول_ادنى": "min_length",
    "min_length": "min_length", "minLength": "min_length",
    "طول_أقصى": "max_length", "طول_اقصى": "max_length",
    "max_length": "max_length", "maxLength": "max_length",
    "نمط": "pattern", "pattern": "pattern", "regex": "pattern",
    "مطلوب": "required", "required": "required",
    "بريد": "email", "email": "email",
    "رابط": "url", "url": "url",
    "ضمن": "choices", "خيارات": "choices", "choices": "choices",
    "رسالة": "message", "message": "message",
}
_SINGLE_ANNOTATIONS = {
    "مطلوب": "required", "required": "required",
    "أدنى": "min", "ادنى": "min", "min": "min",
    "أقصى": "max", "اقصى": "max", "max": "max",
    "طول_أدنى": "min_length", "طول_ادنى": "min_length",
    "طول_أقصى": "max_length", "طول_اقصى": "max_length",
    "نمط": "pattern", "pattern": "pattern",
    "بريد": "email", "email": "email",
    "رابط": "url", "url": "url",
    "ضمن": "choices", "choices": "choices",
}
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_URL_RE = re.compile(r"^https?://[^\s/]+(\.[^\s/]+)+(:\d+)?(/\S*)?$")


def _sahl_equal(a, b):
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(
            _sahl_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return len(a) == len(b) and all(
            k in b and _sahl_equal(v, b[k]) for k, v in a.items())
    from .builtins import SahlSet
    if isinstance(a, SahlSet) and isinstance(b, SahlSet):
        return len(a.items) == len(b.items) and all(
            any(_sahl_equal(x, y) for y in b.items) for x in a.items)
    return a == b


def validation_rules(annotations, line=None):
    """تعليقات مقيّمة [(اسم، [قيم]، {مسماة})] -> قاموس قواعد موحد.
    بيرمي SahlError عربي لو قاعدة/مفتاح غلط (عند تعريف الصنف)."""
    rules = {}
    for name, values, named in annotations or []:
        if name in ("تحقق", "validate", "validation"):
            if len(values) > 2:
                raise SahlError(
                    "«@تحقق» بياخد قيمتين بالكتير (أدنى، أقصى) أو "
                    "قواعد مسماة: @تحقق(أدنى=0، أقصى=120)", line)
            if values:
                rules["min"] = values[0]
            if len(values) > 1:
                rules["max"] = values[1]
            for key, value in (named or {}).items():
                canon = _RULE_KEYS.get(key)
                if canon is None:
                    raise SahlError(
                        f"قاعدة تحقق مش معروفة «{key}» — المتاح: أدنى، "
                        "أقصى، طول_أدنى، طول_أقصى، نمط، مطلوب، بريد، "
                        "رابط، ضمن، رسالة", line)
                rules[canon] = value
        elif name in _SINGLE_ANNOTATIONS:
            canon = _SINGLE_ANNOTATIONS[name]
            if canon in ("required", "email", "url"):
                rules[canon] = values[0] if values else True
            else:
                if len(values) != 1:
                    raise SahlError(
                        f"«@{name}» بياخد قيمة واحدة: @{name}(قيمة)", line)
                rules[canon] = values[0]
            for key, value in (named or {}).items():
                if key in ("رسالة", "message"):
                    rules["message"] = value
                else:
                    raise SahlError(
                        f"«@{name}» مابياخدش «{key}» — استخدم @تحقق "
                        "للقواعد المسماة", line)
    _check_rules(rules, line)
    return rules


def _check_rules(rules, line):
    for key in ("min", "max"):
        if key in rules and (isinstance(rules[key], bool)
                             or not isinstance(rules[key], (int, float))):
            raise SahlError(f"قاعدة «{key}» لازم تكون رقم", line)
    if "min" in rules and "max" in rules and rules["min"] > rules["max"]:
        raise SahlError("قاعدة التحقق: الأدنى أكبر من الأقصى", line)
    for key in ("min_length", "max_length"):
        if key in rules and (isinstance(rules[key], bool)
                             or not isinstance(rules[key], (int, float))
                             or int(rules[key]) != rules[key]
                             or rules[key] < 0):
            raise SahlError(f"قاعدة «{key}» لازم تكون رقم صحيح صفر أو أكتر",
                            line)
    if ("min_length" in rules and "max_length" in rules
            and rules["min_length"] > rules["max_length"]):
        raise SahlError("قاعدة التحقق: طول_أدنى أكبر من طول_أقصى", line)
    if "pattern" in rules:
        if not isinstance(rules["pattern"], str):
            raise SahlError("قاعدة «نمط» لازم تكون نص تعبير نمطي", line)
        try:
            re.compile(rules["pattern"])
        except re.error as e:
            raise SahlError(f"نمط تحقق غلط «{rules['pattern']}»: {e}", line)
    if "choices" in rules and not isinstance(rules["choices"], list):
        raise SahlError("قاعدة «ضمن» لازم تكون قائمة قيم مسموحة", line)
    if "message" in rules and not isinstance(rules["message"], str):
        raise SahlError("قاعدة «رسالة» لازم تكون نص", line)


def validation_errors(value, rules, field="القيمة"):
    """قائمة رسائل عربية (فاضية = صالح). فاضي من غير مطلوب = صالح
    وباقي القواعد بتتخطى."""
    if not rules:
        return []
    custom = rules.get("message")
    errors = []

    def fail(msg):
        errors.append(custom or f"«{field}» {msg}")

    if value is None or (rules.get("required")
                         and isinstance(value, str) and not value.strip()):
        if rules.get("required"):
            fail("مطلوب وماينفعش يكون فاضي")
        return errors
    if "min" in rules or "max" in rules:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            fail(f"لازم يكون رقم عشان يتحقق من الحدود، جاله "
                 f"«{to_text(value)}»")
        else:
            if "min" in rules and value < rules["min"]:
                fail(f"لازم يكون {to_text(rules['min'])} أو أكتر، "
                     f"جاله {to_text(value)}")
            if "max" in rules and value > rules["max"]:
                fail(f"لازم يكون {to_text(rules['max'])} أو أقل، "
                     f"جاله {to_text(value)}")
    if "min_length" in rules or "max_length" in rules:
        if not isinstance(value, (str, list, dict)):
            fail("لازم يكون نص أو قائمة أو قاموس عشان يتحقق من طوله")
        else:
            n = len(value)
            if "min_length" in rules and n < rules["min_length"]:
                fail(f"طوله لازم يكون {int(rules['min_length'])} على "
                     f"الأقل، جاله {n}")
            if "max_length" in rules and n > rules["max_length"]:
                fail(f"طوله لازم يكون {int(rules['max_length'])} على "
                     f"الأكثر، جاله {n}")
    if "pattern" in rules:
        if not isinstance(value, str) or not re.fullmatch(
                rules["pattern"], value):
            fail(f"لازم يطابق النمط «{rules['pattern']}»، "
                 f"جاله «{to_text(value)}»")
    if rules.get("email"):
        if not isinstance(value, str) or not _EMAIL_RE.match(value):
            fail(f"لازم يكون بريد إلكتروني سليم، جاله «{to_text(value)}»")
    if rules.get("url"):
        if not isinstance(value, str) or not _URL_RE.match(value):
            fail(f"لازم يكون رابط https سليم، جاله «{to_text(value)}»")
    if "choices" in rules:
        if not any(_sahl_equal(value, c) for c in rules["choices"]):
            allowed = "، ".join(to_text(c) for c in rules["choices"])
            fail(f"لازم يكون واحد من ({allowed})، جاله «{to_text(value)}»")
    return errors


def validate_value(value, annotations, field="القيمة", line=None):
    """بيفرض تعليقات التحقق على قيمة؛ يرجعها أو يرمي SahlError."""
    rules = validation_rules(annotations, line)
    errors = validation_errors(value, rules, field)
    if errors:
        raise SahlError("تحقق فشل: " + "؛ ".join(errors), line)
    return value


# ================= نتيجة نجاح/فشل =================

def make_result(ok, value=None, error=None):
    return {"__result": True, "ناجح": bool(ok), "ok": bool(ok),
            "القيمة": value if ok else None,
            "value": value if ok else None,
            "الخطأ": None if ok else error,
            "error": None if ok else error}


def is_result(value):
    return isinstance(value, dict) and value.get("__result") is True


def _need(args, lo, hi, name, line):
    if not lo <= len(args) <= hi:
        want = str(lo) if lo == hi else f"من {lo} لـ {hi}"
        raise SahlError(f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                        line)


def _text(args, i, name, line):
    if not isinstance(args[i], str):
        raise SahlError(f"الدالة «{name}» مستنية نص في القيمة رقم {i + 1}",
                        line)
    return args[i]


def _num(args, i, name, line):
    v = args[i]
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise SahlError(f"الدالة «{name}» مستنية رقم في القيمة رقم {i + 1}",
                        line)
    return v


def _both(fn, *names):
    return {name: fn for name in names}


def _as_result(value, name, line):
    if not is_result(value):
        raise SahlError(
            f"الدالة «{name}» مستنية نتيجة من نتيجة_نجاح/نتيجة_فشل، "
            f"جالها «{to_text(value)}»", line)
    return value


def _is_callable(v):
    return type(v).__name__ in ("SahlFunction", "BoundMethod", "SahlClass") \
        or (isinstance(v, tuple) and bool(v) and v[0] == "builtin")


def _callable_arg(args, i, name, line):
    if not _is_callable(args[i]):
        raise SahlError(f"الدالة «{name}» مستنية دالة في القيمة رقم {i + 1}",
                        line)
    return args[i]


def _error_text(exc):
    value = getattr(exc, "value", None)
    if value is not None:
        return to_text(value)
    return str(exc)


def _is_sahl_throw(exc):
    return type(exc).__name__ in ("SahlError", "SahlThrow")


# ================= مناطق زمنية =================

TZ_ALIASES = {
    "القاهرة": "Africa/Cairo", "مصر": "Africa/Cairo",
    "الرياض": "Asia/Riyadh", "السعودية": "Asia/Riyadh",
    "دبي": "Asia/Dubai", "الإمارات": "Asia/Dubai",
    "الكويت": "Asia/Kuwait", "الدوحة": "Asia/Qatar", "قطر": "Asia/Qatar",
    "بغداد": "Asia/Baghdad", "العراق": "Asia/Baghdad",
    "عمان": "Asia/Amman", "الأردن": "Asia/Amman",
    "بيروت": "Asia/Beirut", "دمشق": "Asia/Damascus",
    "القدس": "Asia/Jerusalem", "الجزائر": "Africa/Algiers",
    "المغرب": "Africa/Casablanca", "تونس": "Africa/Tunis",
    "لندن": "Europe/London", "باريس": "Europe/Paris",
    "برلين": "Europe/Berlin", "نيويورك": "America/New_York",
    "لوس_أنجلوس": "America/Los_Angeles", "شيكاغو": "America/Chicago",
    "طوكيو": "Asia/Tokyo", "غرينتش": "UTC", "عالمي": "UTC",
}
COMMON_ZONES = ["UTC", "Africa/Cairo", "Asia/Riyadh", "Asia/Dubai",
                "Asia/Kuwait", "Asia/Qatar", "Asia/Baghdad",
                "Asia/Amman", "Asia/Beirut", "Asia/Damascus",
                "Asia/Jerusalem", "Africa/Algiers", "Africa/Casablanca",
                "Africa/Tunis", "Europe/London", "Europe/Paris",
                "Europe/Berlin", "America/New_York", "America/Chicago",
                "America/Los_Angeles", "Asia/Tokyo", "Asia/Shanghai",
                "Australia/Sydney"]
_OFFSET_RE = re.compile(r"^([+-])(\d{1,2})(?::?(\d{2}))?$")


def resolve_zone(name, line=None):
    """اسم منطقة -> (tzinfo، الاسم القياسي). يقبل IANA وعربي و+02:00."""
    if not isinstance(name, str) or not name.strip():
        raise SahlError("اسم المنطقة الزمنية لازم يكون نص مش فاضي "
                        "(زي «Africa/Cairo» أو «القاهرة» أو «+02:00»)", line)
    text = name.strip()
    if text.upper() in ("UTC", "GMT", "Z"):
        return datetime.timezone.utc, "UTC"
    canonical = TZ_ALIASES.get(text, text)
    match = _OFFSET_RE.match(text)
    if match:
        sign = 1 if match.group(1) == "+" else -1
        hours, minutes = int(match.group(2)), int(match.group(3) or 0)
        if hours > 14 or minutes > 59 or (hours == 14 and minutes):
            raise SahlError(f"فرق منطقة زمنية بره النطاق: «{text}»", line)
        offset = datetime.timedelta(hours=hours, minutes=minutes) * sign
        label = f"{match.group(1)}{hours:02d}:{minutes:02d}"
        return datetime.timezone(offset, label), label
    try:
        return ZoneInfo(canonical), canonical
    except (ZoneInfoNotFoundError, ValueError, KeyError):
        raise SahlError(
            f"منطقة زمنية مش معروفة «{name}» — جرب اسم IANA زي "
            "«Africa/Cairo» أو عربي زي «القاهرة» أو فرق زي «+02:00» "
            "(مناطق_زمنية() بتوريك الشائع)", line)


def _zone_dict(dt, zone_name):
    offset = dt.utcoffset() or datetime.timedelta(0)
    minutes = int(offset.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    label = f"{sign}{abs(minutes) // 60:02d}:{abs(minutes) % 60:02d}"
    return {
        "سنة": dt.year, "شهر": dt.month, "يوم": dt.day,
        "ساعة": dt.hour, "دقيقة": dt.minute, "ثانية": dt.second,
        "يوم_الاسبوع": dt.weekday(),
        "المنطقة": zone_name, "zone": zone_name,
        "الفرق": label, "offset": label,
        "فرق_دقائق": minutes, "offset_minutes": minutes,
        "الاختصار": dt.tzname() or label,
        "طابع": int(dt.timestamp()),
        "year": dt.year, "month": dt.month, "day": dt.day,
        "hour": dt.hour, "minute": dt.minute, "second": dt.second,
    }


def _dt_in_zone(ts, zone_name, fn_name, line):
    tz, canonical = resolve_zone(zone_name, line)
    try:
        return datetime.datetime.fromtimestamp(ts, tz), canonical
    except (OverflowError, OSError, ValueError):
        raise SahlError(f"طابع زمني بره النطاق المعقول: {ts}", line)


# ================= إطار اختبار =================

class _TestState:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.failures = []  # [{الاسم، الخطأ}]


def _assert_fail(msg, line):
    raise SahlError(f"تأكد فشل: {msg}", line)


# ================= تسجيل الوحدات =================

WAVE8_MODULES = ("انعكاس", "تسلسل", "نتيجة", "اختبار")
WAVE8_ALIASES = {"reflection": "انعكاس", "reflect": "انعكاس",
                 "serialization": "تسلسل", "serialize": "تسلسل",
                 "result": "نتيجة", "testing": "اختبار", "test": "اختبار",
                 "assert": "اختبار", "timezone": "وقت", "tz": "وقت"}

WAVE8_MODULE_DOCS = {
    "انعكاس": "انعكاس أغنى: أعضاء_صنف، دوال_صنف، حقول_صنف، معلومات_صنف، "
              "احصل_عضو، عين_عضو، نادي_عضو",
    "تسلسل": "تسلسل تلقائي: الى_قاموس، من_قاموس، الى_جيسون_صنف، "
             "من_جيسون_صنف (صنف_بيانات متداخل + تحقق)",
    "نتيجة": "نوع نتيجة: نتيجة_نجاح، نتيجة_فشل، حول_نتيجة، اربط_نتيجة، "
             "حاول_نتيجة، فك_نتيجة",
    "اختبار": "إطار اختبار: تأكد، تأكد_يساوي، تأكد_يرمي، اختبار، "
              "ملخص_اختبارات",
}

WAVE8_FUNCTION_DOCS = {
    "أعضاء_صنف": "أعضاء_صنف(صنف/نسخة/اسم) — قائمة قواميس الاسم/النوع/المالك/التعليقات",
    "دوال_صنف": "دوال_صنف(صنف/نسخة) — دوال الصنف وأسلافه بمعاملاتها",
    "حقول_صنف": "حقول_صنف(صنف/نسخة) — حقول الصنف بأنواعها وتعليقاتها",
    "معلومات_صنف": "معلومات_صنف(صنف/نسخة) — الاسم/النوع/الأب/الواجهات/الحقول/الدوال",
    "هل_عنده_عضو": "هل_عنده_عضو(صنف/نسخة، اسم) — صح لو العضو موجود",
    "احصل_عضو": "احصل_عضو(نسخة، اسم) — قيمة حقل بالاسم",
    "عين_عضو": "عين_عضو(نسخة، اسم، قيمة) — تعيين حقل مع فرض النوع و@تحقق",
    "نادي_عضو": "نادي_عضو(نسخة، اسم، [قيم]?) — نداء دالة عضو بالاسم",
    "الى_قاموس": "الى_قاموس(نسخة) — قاموس من حقول صنف_بيانات (متداخل)",
    "من_قاموس": "من_قاموس(صنف، قاموس، صارم?) — نسخة من قاموس بأنواع وتحقق",
    "الى_جيسون_صنف": "الى_جيسون_صنف(نسخة، جميل?) — JSON تلقائي من الحقول",
    "من_جيسون_صنف": "من_جيسون_صنف(صنف، نص_جيسون) — نسخة من JSON",
    "أخطاء_تحقق": "أخطاء_تحقق(نسخة) — قائمة أخطاء @تحقق من غير رمي",
    "هل_صالح": "هل_صالح(نسخة) — صح لو مفيش أخطاء تحقق",
    "تحقق_من": "تحقق_من(نسخة) — يرمي لو فيه خطأ تحقق، وإلا يرجع النسخة",
    "نتيجة_نجاح": "نتيجة_نجاح(قيمة) — نتيجة ناجحة",
    "نتيجة_فشل": "نتيجة_فشل(خطأ) — نتيجة فاشلة",
    "هل_ناجحة": "هل_ناجحة(نتيجة) — صح لو نجاح",
    "هل_فاشلة": "هل_فاشلة(نتيجة) — صح لو فشل",
    "قيمة_نتيجة": "قيمة_نتيجة(نتيجة، بديل?) — القيمة أو البديل عند الفشل",
    "خطأ_نتيجة": "خطأ_نتيجة(نتيجة) — الخطأ أو فاضي عند النجاح",
    "حول_نتيجة": "حول_نتيجة(نتيجة، دالة) — تحويل قيمة النجاح بس",
    "اربط_نتيجة": "اربط_نتيجة(نتيجة، دالة_ترجع_نتيجة) — تسلسل نتائج",
    "نتيجة_او": "نتيجة_او(نتيجة، بديل) — القيمة أو البديل",
    "فك_نتيجة": "فك_نتيجة(نتيجة) — القيمة، أو يرمي الخطأ عند الفشل",
    "حاول_نتيجة": "حاول_نتيجة(دالة) — نجاح بالناتج أو فشل بالخطأ الممسوك",
    "وقت_في_منطقة": "وقت_في_منطقة(طابع، منطقة) — قاموس وقت في المنطقة",
    "نسق_في_منطقة": "نسق_في_منطقة(طابع، منطقة، صيغة?) — نص منسق في المنطقة",
    "حلل_تاريخ_في_منطقة": "حلل_تاريخ_في_منطقة(نص، منطقة، صيغة?) — طابع زمني",
    "منطقة_زمنية_الحالية": "منطقة_زمنية_الحالية() — منطقة الجهاز وفرقها",
    "مناطق_زمنية": "مناطق_زمنية() — أسماء IANA الشائعة (أي اسم IANA شغال)",
    "فرق_منطقة": "فرق_منطقة(منطقة، طابع?) — فرق الدقائق عن UTC",
    "الان_في_منطقة": "الان_في_منطقة(منطقة) — قاموس الوقت الحالي فيها",
    "تأكد": "تأكد(شرط، رسالة?) — يرمي «تأكد فشل» لو الشرط غلط",
    "تأكد_يساوي": "تأكد_يساوي(فعلي، متوقع، رسالة?) — مساواة عميقة",
    "تأكد_مش_يساوي": "تأكد_مش_يساوي(أ، ب، رسالة?)",
    "تأكد_قريب": "تأكد_قريب(فعلي، متوقع، سماحية?) — أرقام متقاربة",
    "تأكد_يرمي": "تأكد_يرمي(دالة، جزء_من_الرسالة?) — لازم ترمي خطأ سهل",
    "تأكد_يحتوي": "تأكد_يحتوي(مجموعة/نص/قاموس، عنصر، رسالة?)",
    "اختبار": "اختبار(اسم، دالة) — تشغيل فوري وتسجيل نجاح/فشل من غير إيقاف",
    "ملخص_اختبارات": "ملخص_اختبارات() — قاموس نجح/فشل/الكل/فاشلة",
    "صفر_اختبارات": "صفر_اختبارات() — تصفير عدادات الاختبار",
}


def make_wave8_modules(call_value=None):
    """{اسم المكتبة: {اسم الدالة: callable}} — نتيجة/اختبار/مناطق
    زمنية (امتداد وقت). انعكاس/تسلسل بيكملهم المفسر (بيانات أصناف)."""
    state = _TestState()

    # ---------- نتيجة ----------
    def result_ok(a, line):
        _need(a, 0, 1, "نتيجة_نجاح", line)
        return make_result(True, a[0] if a else None)

    def result_err(a, line):
        _need(a, 1, 1, "نتيجة_فشل", line)
        return make_result(False, error=a[0])

    def result_is_ok(a, line):
        _need(a, 1, 1, "هل_ناجحة", line)
        return bool(_as_result(a[0], "هل_ناجحة", line)["ناجح"])

    def result_is_err(a, line):
        _need(a, 1, 1, "هل_فاشلة", line)
        return not _as_result(a[0], "هل_فاشلة", line)["ناجح"]

    def result_value(a, line):
        _need(a, 1, 2, "قيمة_نتيجة", line)
        r = _as_result(a[0], "قيمة_نتيجة", line)
        if r["ناجح"]:
            return r["القيمة"]
        return a[1] if len(a) > 1 else None

    def result_error(a, line):
        _need(a, 1, 1, "خطأ_نتيجة", line)
        r = _as_result(a[0], "خطأ_نتيجة", line)
        return None if r["ناجح"] else r["الخطأ"]

    def result_map(a, line):
        _need(a, 2, 2, "حول_نتيجة", line)
        r = _as_result(a[0], "حول_نتيجة", line)
        fn = _callable_arg(a, 1, "حول_نتيجة", line)
        if not r["ناجح"]:
            return r
        if call_value is None:
            raise SahlError("حول_نتيجة محتاجة مفسر لنداء الدالة", line)
        return make_result(True, call_value(fn, [r["القيمة"]], line))

    def result_bind(a, line):
        _need(a, 2, 2, "اربط_نتيجة", line)
        r = _as_result(a[0], "اربط_نتيجة", line)
        fn = _callable_arg(a, 1, "اربط_نتيجة", line)
        if not r["ناجح"]:
            return r
        if call_value is None:
            raise SahlError("اربط_نتيجة محتاجة مفسر لنداء الدالة", line)
        out = call_value(fn, [r["القيمة"]], line)
        return _as_result(out, "اربط_نتيجة (الدالة لازم ترجع نتيجة)", line)

    def result_unwrap(a, line):
        _need(a, 1, 2, "فك_نتيجة", line)
        r = _as_result(a[0], "فك_نتيجة", line)
        if r["ناجح"]:
            return r["القيمة"]
        msg = _text(a, 1, "فك_نتيجة", line) if len(a) > 1 else None
        raise SahlError(msg or f"نتيجة فاشلة: {to_text(r['الخطأ'])}", line)

    def result_try(a, line):
        _need(a, 1, 1, "حاول_نتيجة", line)
        fn = _callable_arg(a, 0, "حاول_نتيجة", line)
        if call_value is None:
            raise SahlError("حاول_نتيجة محتاجة مفسر لنداء الدالة", line)
        try:
            return make_result(True, call_value(fn, [], line))
        except Exception as exc:  # خطأ سهل بس بيتحول لفشل
            if _is_sahl_throw(exc):
                return make_result(False, error=_error_text(exc))
            raise

    # ---------- مناطق زمنية ----------
    def tz_current(a, line):
        _need(a, 0, 0, "منطقة_زمنية_الحالية", line)
        now = datetime.datetime.now().astimezone()
        name = now.tzname() or "محلي"
        out = _zone_dict(now, name)
        out["الاسم"] = name
        out["name"] = name
        return out

    def tz_in_zone(a, line):
        _need(a, 2, 2, "وقت_في_منطقة", line)
        dt, canonical = _dt_in_zone(
            _num(a, 0, "وقت_في_منطقة", line),
            _text(a, 1, "وقت_في_منطقة", line), "وقت_في_منطقة", line)
        return _zone_dict(dt, canonical)

    def tz_now_in(a, line):
        _need(a, 1, 1, "الان_في_منطقة", line)
        tz, canonical = resolve_zone(_text(a, 0, "الان_في_منطقة", line), line)
        return _zone_dict(datetime.datetime.now(tz), canonical)

    def tz_format(a, line):
        _need(a, 2, 3, "نسق_في_منطقة", line)
        dt, _canonical = _dt_in_zone(
            _num(a, 0, "نسق_في_منطقة", line),
            _text(a, 1, "نسق_في_منطقة", line), "نسق_في_منطقة", line)
        fmt = _text(a, 2, "نسق_في_منطقة", line) if len(a) > 2 \
            else "%Y-%m-%d %H:%M:%S"
        try:
            return dt.strftime(fmt)
        except ValueError as e:
            raise SahlError(f"صيغة تاريخ غلط «{fmt}»: {e}", line)

    def tz_parse(a, line):
        _need(a, 2, 3, "حلل_تاريخ_في_منطقة", line)
        text = _text(a, 0, "حلل_تاريخ_في_منطقة", line).strip()
        tz, _canonical = resolve_zone(
            _text(a, 1, "حلل_تاريخ_في_منطقة", line), line)
        fmts = [_text(a, 2, "حلل_تاريخ_في_منطقة", line)] if len(a) > 2 else [
            "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
            "%d/%m/%Y", "%d-%m-%Y"]
        for fmt in fmts:
            try:
                dt = datetime.datetime.strptime(text, fmt)
            except ValueError:
                continue
            return int(dt.replace(tzinfo=tz).timestamp())
        raise SahlError(f"مش قادر أحلل التاريخ «{text}» — جرب صيغة "
                        "2026-12-23 أو 2026-12-23 10:30", line)

    def tz_offset(a, line):
        _need(a, 1, 2, "فرق_منطقة", line)
        tz, _canonical = resolve_zone(_text(a, 0, "فرق_منطقة", line), line)
        ts = _num(a, 1, "فرق_منطقة", line) if len(a) > 1 \
            else datetime.datetime.now().timestamp()
        try:
            dt = datetime.datetime.fromtimestamp(ts, tz)
        except (OverflowError, OSError, ValueError):
            raise SahlError(f"طابع زمني بره النطاق المعقول: {ts}", line)
        return int((dt.utcoffset() or datetime.timedelta(0))
                   .total_seconds() // 60)

    def tz_list(a, line):
        _need(a, 0, 0, "مناطق_زمنية", line)
        return list(COMMON_ZONES)

    # ---------- اختبار ----------
    def assert_true(a, line):
        _need(a, 1, 2, "تأكد", line)
        if not truthy(a[0]):
            msg = to_text(a[1]) if len(a) > 1 else \
                f"كنت مستني شرط صح، جالي «{to_text(a[0])}»"
            _assert_fail(msg, line)
        return True

    def assert_equal(a, line):
        _need(a, 2, 3, "تأكد_يساوي", line)
        if not _sahl_equal(a[0], a[1]):
            msg = to_text(a[2]) if len(a) > 2 else \
                (f"كنت مستني «{to_text(a[1])}» بس جالي «{to_text(a[0])}»")
            _assert_fail(msg, line)
        return True

    def assert_not_equal(a, line):
        _need(a, 2, 3, "تأكد_مش_يساوي", line)
        if _sahl_equal(a[0], a[1]):
            msg = to_text(a[2]) if len(a) > 2 else \
                f"«{to_text(a[0])}» ماينفعش يساوي «{to_text(a[1])}»"
            _assert_fail(msg, line)
        return True

    def assert_close(a, line):
        _need(a, 2, 3, "تأكد_قريب", line)
        actual = _num(a, 0, "تأكد_قريب", line)
        expected = _num(a, 1, "تأكد_قريب", line)
        tol = _num(a, 2, "تأكد_قريب", line) if len(a) > 2 else 1e-9
        if tol < 0:
            raise SahlError("سماحية «تأكد_قريب» ماينفعش تكون سالبة", line)
        if abs(actual - expected) > tol:
            _assert_fail(f"كنت مستني «{to_text(expected)}» ± "
                         f"{to_text(tol)} بس جالي «{to_text(actual)}»", line)
        return True

    def assert_contains(a, line):
        _need(a, 2, 3, "تأكد_يحتوي", line)
        container, item = a[0], a[1]
        if isinstance(container, str):
            ok = isinstance(item, str) and item in container
        elif isinstance(container, list):
            ok = any(_sahl_equal(x, item) for x in container)
        elif isinstance(container, dict):
            ok = item in container
        else:
            raise SahlError("«تأكد_يحتوي» بتشتغل على نص أو قائمة أو قاموس",
                            line)
        if not ok:
            msg = to_text(a[2]) if len(a) > 2 else \
                f"«{to_text(container)}» مش بيحتوي «{to_text(item)}»"
            _assert_fail(msg, line)
        return True

    def assert_throws(a, line):
        _need(a, 1, 2, "تأكد_يرمي", line)
        fn = _callable_arg(a, 0, "تأكد_يرمي", line)
        needle = _text(a, 1, "تأكد_يرمي", line) if len(a) > 1 else None
        if call_value is None:
            raise SahlError("تأكد_يرمي محتاجة مفسر لنداء الدالة", line)
        try:
            call_value(fn, [], line)
        except Exception as exc:
            if not _is_sahl_throw(exc):
                raise
            text = _error_text(exc)
            if needle and needle not in text:
                _assert_fail(f"الخطأ «{text}» مش فيه «{needle}»", line)
            return text
        _assert_fail("كنت مستني الدالة ترمي خطأ، بس خلصت عادي", line)

    def run_test(a, line):
        _need(a, 2, 2, "اختبار", line)
        name = _text(a, 0, "اختبار", line)
        fn = _callable_arg(a, 1, "اختبار", line)
        if call_value is None:
            raise SahlError("اختبار محتاجة مفسر لنداء الدالة", line)
        try:
            call_value(fn, [], line)
        except Exception as exc:
            if not _is_sahl_throw(exc):
                raise
            state.failed += 1
            state.failures.append(
                {"الاسم": name, "الخطأ": _error_text(exc),
                 "name": name, "error": _error_text(exc)})
            return False
        state.passed += 1
        return True

    def test_summary(a, line):
        _need(a, 0, 0, "ملخص_اختبارات", line)
        return {"نجح": state.passed, "فشل": state.failed,
                "الكل": state.passed + state.failed,
                "فاشلة": list(state.failures),
                "passed": state.passed, "failed": state.failed,
                "total": state.passed + state.failed,
                "failures": list(state.failures)}

    def test_reset(a, line):
        _need(a, 0, 0, "صفر_اختبارات", line)
        state.passed = state.failed = 0
        state.failures = []
        return True

    return {
        "وقت": {
            **_both(tz_current, "منطقة_زمنية_الحالية", "current_timezone"),
            **_both(tz_in_zone, "وقت_في_منطقة", "time_in_zone"),
            **_both(tz_now_in, "الان_في_منطقة", "now_in_zone"),
            **_both(tz_format, "نسق_في_منطقة", "format_in_zone"),
            **_both(tz_parse, "حلل_تاريخ_في_منطقة", "parse_date_in_zone"),
            **_both(tz_offset, "فرق_منطقة", "zone_offset"),
            **_both(tz_list, "مناطق_زمنية", "timezones"),
        },
        "نتيجة": {
            **_both(result_ok, "نتيجة_نجاح", "result_ok", "ok_result"),
            **_both(result_err, "نتيجة_فشل", "result_err", "err_result"),
            **_both(result_is_ok, "هل_ناجحة", "is_ok"),
            **_both(result_is_err, "هل_فاشلة", "is_err"),
            **_both(result_value, "قيمة_نتيجة", "result_value"),
            **_both(result_error, "خطأ_نتيجة", "result_error"),
            **_both(result_map, "حول_نتيجة", "result_map"),
            **_both(result_bind, "اربط_نتيجة", "result_bind"),
            **_both(result_value, "نتيجة_او", "result_or"),
            **_both(result_unwrap, "فك_نتيجة", "result_unwrap"),
            **_both(result_try, "حاول_نتيجة", "result_try"),
        },
        "اختبار": {
            **_both(assert_true, "تأكد", "assert_true", "assert"),
            **_both(assert_equal, "تأكد_يساوي", "assert_equal"),
            **_both(assert_not_equal, "تأكد_مش_يساوي", "assert_not_equal"),
            **_both(assert_close, "تأكد_قريب", "assert_close"),
            **_both(assert_contains, "تأكد_يحتوي", "assert_contains"),
            **_both(assert_throws, "تأكد_يرمي", "assert_throws"),
            **_both(run_test, "اختبار", "test_case"),
            **_both(test_summary, "ملخص_اختبارات", "test_summary"),
            **_both(test_reset, "صفر_اختبارات", "reset_tests"),
        },
        # انعكاس/تسلسل: المفسر بيحقن التنفيذ الحقيقي (بيانات أصناف)
        "انعكاس": {},
        "تسلسل": {},
    }
