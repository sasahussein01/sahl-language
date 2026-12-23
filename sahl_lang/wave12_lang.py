"""موجة 1.2 — مسار A: مكتبة لغة/قياسية نقية (Track A).

الوحدة دي مصدر الدلالات المشترك لموجة 1.2: المفسر بيستخدم
الدوال النقية هنا مباشرة عن طريق ``make_wave12_builtins()``،
والمترجم (بعد الدمج) بيولّد نداءات ``SahlWave12Lang.<method>``
حسب ``WAVE12_ARITY``، ونص Java الكامل في ``JAVA_SOURCE``
(صنف ``com.sahl.runtime.SahlWave12Lang``، Java 8، من غير أي
اعتماد على أندرويد أو SahlRT عشان يتصرف لوحده بـjavac).

المحاور: فلوس عشرية دقيقة (نصوص عشرية، مفيش float في الحساب)،
تواريخ ISO، نصوص (رابط نصي/لف/مسافة تعديل/استخراج)، مجموعات
(قطع/نوافذ/أزواج/تجميع/تسطيح/فريد/تكرارات/بحث ثنائي/فرز
بمفتاح)، تحقق (موبايل مصري/إيميل/رابط/IBAN/رقم قومي بنيوياً)،
UUID/هاش/Base64/ترميز روابط، مسار JSON، تأخير إعادة محاولة،
محدد معدل (token bucket)، ذاكرة LRU، وآلة حالات — الأخيرة
الأربعة حالات نقية في قواميس صريحة والوقت بيتبعت صراحةً
(``now_ms``) عشان الدلالات قابلة للاختبار ومتطابقة.

حدود صريحة: الرقم القومي بيتحقق بنيوياً بس (طول/قرن/تاريخ
ميلاد/محافظة) — رقم التحقق الأخير خوارزميته مش موثقة رسمياً
فمش بنّدعي التحقق منه. IBAN بيتحقق mod-97 وطول عام (ومصر 29).
الهاش مش توقيع ولا تشفير كلمات سر.
"""
import base64
import binascii
import hashlib
import json
import re
import time
import unicodedata
import uuid as _uuid
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_DOWN, ROUND_HALF_EVEN
from decimal import ROUND_HALF_UP, ROUND_UP

from .errors import SahlError

__all__ = ["WAVE12_ARITY", "JAVA_SOURCE", "make_wave12_builtins"]


# ---------------------------------------------------------------- مساعدات
def _text(v):
    if v is None:
        return ""
    if v is True:
        return "صح"
    if v is False:
        return "غلط"
    if isinstance(v, float) and v == int(v) and abs(v) < 9e15:
        return str(int(v))
    return str(v)


def _err(msg, line=None):
    raise SahlError(msg, line)


def _need_text(v, name, line=None):
    if not isinstance(v, str):
        _err(f"«{name}» بتاخد نص، جالها {_text(v)!r}", line)
    return v


def _need_list(v, name, line=None):
    if not isinstance(v, list):
        _err(f"«{name}» بتاخد قائمة، جالها {_text(v)!r}", line)
    return v


def _need_dict(v, name, line=None):
    if not isinstance(v, dict):
        _err(f"«{name}» بتاخد قاموس، جالها {_text(v)!r}", line)
    return v


def _need_num(v, name, line=None):
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        _err(f"«{name}» بتاخد رقم، جالها {_text(v)!r}", line)
    return float(v)


def _need_int(v, name, line=None, lo=None, hi=None):
    n = _need_num(v, name, line)
    if n != int(n):
        _err(f"«{name}» بتاخد عدد صحيح، جالها {_text(v)}", line)
    n = int(n)
    if lo is not None and n < lo:
        _err(f"«{name}» لازم تكون {lo} أو أكتر، جالها {n}", line)
    if hi is not None and n > hi:
        _err(f"«{name}» لازم تكون {hi} أو أقل، جالها {n}", line)
    return n


def _clean_num(v):
    f = float(v)
    if f == int(f) and abs(f) < 9e15:
        return int(f)
    return f


_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
                           "01234567890123456789")


def _latin_digits(s):
    return str(s).translate(_AR_DIGITS)


# ---------------------------------------------------------------- فلوس دقيقة
# القيم العشرية بتتمثل كنصوص ("1234.50") عشان مفيش خطأ float.
# المدخلات المقبولة: نص عشري (أرقام عربية ماشي، وفاصلة آلاف
# اختيارية) أو رقم (بيتحول من تمثيله العشري القصير).
_MONEY_RE = re.compile(r"^[+-]?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?$|^[+-]?\.\d+$")
_ROUND_MODES = {
    "half_up": ROUND_HALF_UP, "نص_لفوق": ROUND_HALF_UP,
    "half_even": ROUND_HALF_EVEN, "نص_زوجي": ROUND_HALF_EVEN,
    "down": ROUND_DOWN, "لتحت": ROUND_DOWN, "قطع": ROUND_DOWN,
    "up": ROUND_UP, "لفوق": ROUND_UP,
}


def _decimal(v, name, line=None):
    if isinstance(v, bool):
        _err(f"«{name}» بتاخد مبلغ عشري، جالها {_text(v)!r}", line)
    if isinstance(v, (int, float)):
        try:
            d = Decimal(repr(v))
        except InvalidOperation:
            _err(f"«{name}» مبلغ مش صالح: {_text(v)!r}", line)
    elif isinstance(v, str):
        s = _latin_digits(v.strip()).replace(" ", "")
        if not _MONEY_RE.match(s):
            _err(f"«{name}» مبلغ عشري مش صالح: {v!r} — "
                 "مثال: \"1234.50\"", line)
        d = Decimal(s.replace(",", ""))
    else:
        _err(f"«{name}» بتاخد مبلغ عشري (نص أو رقم)، "
             f"جالها {_text(v)!r}", line)
    if not d.is_finite():
        _err(f"«{name}» مبلغ مش صالح: {_text(v)!r}", line)
    return d


def _scale(v, name, line=None, default=2):
    if v is None:
        return default
    return _need_int(v, name, line, lo=0, hi=12)


def _quantize(d, scale, mode=ROUND_HALF_UP):
    return d.quantize(Decimal(1).scaleb(-scale), rounding=mode)


def _money_str(d, scale=None):
    """نص عشري قانوني: من غير أصفار زايدة إلا لو scale مطلوب."""
    if scale is not None:
        d = _quantize(d, scale)
        s = f"{d:.{scale}f}"
    else:
        s = format(d.normalize(), "f") if d != 0 else "0"
    if s.startswith("-0") and Decimal(s) == 0:
        s = s[1:]
    return s


def money_add(a, b, scale=None, line=None):
    """جمع دقيق: اجمع_فلوس("0.1", "0.2") = "0.3" بالظبط."""
    d = _decimal(a, "اجمع_فلوس", line) + _decimal(b, "اجمع_فلوس", line)
    return _money_str(d, None if scale is None
                      else _scale(scale, "اجمع_فلوس", line))


def money_sub(a, b, scale=None, line=None):
    d = _decimal(a, "اطرح_فلوس", line) - _decimal(b, "اطرح_فلوس", line)
    return _money_str(d, None if scale is None
                      else _scale(scale, "اطرح_فلوس", line))


def money_mul(a, b, scale=None, line=None):
    d = _decimal(a, "اضرب_فلوس", line) * _decimal(b, "اضرب_فلوس", line)
    return _money_str(d, None if scale is None
                      else _scale(scale, "اضرب_فلوس", line))


def money_div(a, b, scale=2, line=None):
    """قسمة بمقياس صريح (افتراضي منزلتين) وتقريب نص لفوق."""
    x = _decimal(a, "اقسم_فلوس", line)
    y = _decimal(b, "اقسم_فلوس", line)
    if y == 0:
        _err("«اقسم_فلوس»: قسمة على صفر", line)
    sc = _scale(scale, "اقسم_فلوس", line)
    return _money_str(x / y, sc)


def money_round(a, scale=2, mode="half_up", line=None):
    m = _ROUND_MODES.get(_text(mode).strip())
    if m is None:
        _err(f"«قرب_فلوس» وضع تقريب مش معروف «{_text(mode)}» — "
             "المتاح: half_up/half_even/down/up "
             "(نص_لفوق/نص_زوجي/قطع/لفوق)", line)
    d = _quantize(_decimal(a, "قرب_فلوس", line),
                  _scale(scale, "قرب_فلوس", line), m)
    return _money_str(d, _scale(scale, "قرب_فلوس", line))


def money_format(a, currency="ج.م", scale=2, line=None):
    """تنسيق بفواصل آلاف: نسق_فلوس("1234567.5") = "1,234,567.50 ج.م"."""
    sc = _scale(scale, "نسق_فلوس", line)
    d = _quantize(_decimal(a, "نسق_فلوس", line), sc)
    s = f"{abs(d):,.{sc}f}"
    if d < 0:
        s = "-" + s
    cur = _text(currency).strip()
    return f"{s} {cur}" if cur else s


def money_split(a, parts, scale=2, line=None):
    """تقسيم عادل: المجموع = الأصل بالظبط، الباقي للأوائل."""
    n = _need_int(parts, "قسم_فلوس", line, lo=1, hi=100000)
    sc = _scale(scale, "قسم_فلوس", line)
    total = _quantize(_decimal(a, "قسم_فلوس", line), sc)
    unit = Decimal(1).scaleb(-sc)
    cents = int((total / unit).to_integral_value())
    sign = -1 if cents < 0 else 1
    base, rem = divmod(abs(cents), n)
    out = []
    for i in range(n):
        share = sign * (base + (1 if i < rem else 0)) * unit
        out.append(_money_str(share, sc))
    return out


def money_number(a, line=None):
    """تحويل لرقم سهل (للعرض/الحساب التقريبي بس)."""
    return _clean_num(_decimal(a, "فلوس_رقم", line))


# ---------------------------------------------------------------- تواريخ
_WEEKDAYS_AR = ("الاثنين", "الثلاثاء", "الأربعاء", "الخميس",
                "الجمعة", "السبت", "الأحد")
_MONTHS_AR = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
              "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر")
_DATE_RE = re.compile(
    r"^(\d{4})-(\d{1,2})-(\d{1,2})"
    r"(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?$")


def _parse_date(v, name, line=None):
    """(date, (h, m, s) أو None) من نص ISO؛ خطأ عربي لو مش صالح."""
    s = _latin_digits(_need_text(v, name, line).strip())
    m = _DATE_RE.match(s)
    if not m:
        _err(f"«{name}» بتاخد تاريخ ISO زي \"2026-12-23\" أو "
             f"\"2026-12-23 14:30:00\"، جالها {v!r}", line)
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        dt = date(y, mo, d)
    except ValueError:
        _err(f"«{name}» تاريخ مش موجود في التقويم: {v!r}", line)
    tod = None
    if m.group(4) is not None:
        h, mi, sec = (int(m.group(4)), int(m.group(5)),
                      int(m.group(6) or 0))
        if h > 23 or mi > 59 or sec > 59:
            _err(f"«{name}» وقت مش صالح في {v!r}", line)
        tod = (h, mi, sec)
    return dt, tod


def _fmt_date(dt, tod):
    s = f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}"
    if tod is not None:
        s += f" {tod[0]:02d}:{tod[1]:02d}:{tod[2]:02d}"
    return s


def date_add_days(v, days, line=None):
    dt, tod = _parse_date(v, "زود_أيام", line)
    n = _need_int(days, "زود_أيام", line)
    return _fmt_date(dt + timedelta(days=n), tod)


def date_add_months(v, months, line=None):
    """إضافة شهور مع لجم آخر الشهر (31 يناير + شهر = 28/29 فبراير)."""
    dt, tod = _parse_date(v, "زود_شهور", line)
    n = _need_int(months, "زود_شهور", line)
    total = (dt.year * 12 + dt.month - 1) + n
    y, mo = divmod(total, 12)
    if not 1 <= y <= 9999:
        _err("«زود_شهور» النتيجة بره نطاق السنين 1..9999", line)
    mo += 1
    # آخر يوم في الشهر الهدف
    nxt = date(y + (mo == 12), mo % 12 + 1, 1)
    last = (nxt - timedelta(days=1)).day
    return _fmt_date(date(y, mo, min(dt.day, last)), tod)


def date_diff_days(a, b, line=None):
    """أيام a ناقص b (الوقت بيتجاهل): فرق_أيام(أحدث، أقدم) موجب."""
    da, _ = _parse_date(a, "فرق_أيام", line)
    db, _ = _parse_date(b, "فرق_أيام", line)
    return (da - db).days


def date_weekday(v, line=None):
    dt, _ = _parse_date(v, "يوم_الأسبوع_تاريخ", line)
    return _WEEKDAYS_AR[dt.weekday()]


def date_format(v, pattern="%Y-%m-%d", line=None):
    """رموز: %Y %m %d %H %M %S و{شهر_اسم} {يوم_اسم}."""
    dt, tod = _parse_date(v, "نسق_تاريخ", line)
    h, mi, sec = tod or (0, 0, 0)
    out = _need_text(pattern, "نسق_تاريخ", line)
    out = out.replace("{شهر_اسم}", _MONTHS_AR[dt.month - 1])
    out = out.replace("{يوم_اسم}", _WEEKDAYS_AR[dt.weekday()])
    for token, val in (("%Y", f"{dt.year:04d}"), ("%m", f"{dt.month:02d}"),
                       ("%d", f"{dt.day:02d}"), ("%H", f"{h:02d}"),
                       ("%M", f"{mi:02d}"), ("%S", f"{sec:02d}")):
        out = out.replace(token, val)
    return out


def is_leap_year(v, line=None):
    if isinstance(v, str):
        y = _parse_date(v, "هل_سنة_كبيسة", line)[0].year
    else:
        y = _need_int(v, "هل_سنة_كبيسة", line, lo=1, hi=9999)
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


# ---------------------------------------------------------------- نصوص
def slugify(v, line=None):
    """رابط نصي: حروف (عربي/لاتيني) وأرقام وشرطات، صغير الحروف."""
    s = unicodedata.normalize("NFKC", _need_text(v, "رابط_نصي", line))
    s = _latin_digits(s).lower()
    out, dash = [], False
    for ch in s:
        if ch.isalnum():
            if dash and out:
                out.append("-")
            dash = False
            out.append(ch)
        else:
            dash = True
    return "".join(out)


def wrap_text(v, width, line=None):
    """لف كلمات لعرض أقصى؛ فقرات منفصلة بسطر فاضي بتتحفظ،
    والكلمة الأطول من العرض بتتقطع قسراً."""
    w = _need_int(width, "لف_نص", line, lo=1, hi=10000)
    text = _need_text(v, "لف_نص", line)
    lines = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            lines.append("")
            continue
        cur = ""
        for word in words:
            while len(word) > w:
                if cur:
                    lines.append(cur)
                    cur = ""
                lines.append(word[:w])
                word = word[w:]
            if not cur:
                cur = word
            elif len(cur) + 1 + len(word) <= w:
                cur += " " + word
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return "\n".join(lines)


def levenshtein(a, b, line=None):
    x = _need_text(a, "مسافة_تعديل", line)
    y = _need_text(b, "مسافة_تعديل", line)
    if len(x) > 2000 or len(y) > 2000:
        _err("«مسافة_تعديل» النص أطول من 2000 حرف", line)
    prev = list(range(len(y) + 1))
    for i, cx in enumerate(x, 1):
        cur = [i]
        for j, cy in enumerate(y, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (cx != cy)))
        prev = cur
    return prev[-1]


def text_similarity(a, b, line=None):
    """تشابه 0..1 من مسافة التعديل (1 = متطابق)."""
    x = _need_text(a, "تشابه_نص", line)
    y = _need_text(b, "تشابه_نص", line)
    if not x and not y:
        return 1
    dist = levenshtein(x, y, line)
    return round(1 - dist / max(len(x), len(y)), 4)


_NUM_RE = re.compile(r"[+-]?\d+(?:\.\d+)?")


def extract_numbers(v, line=None):
    """أرقام من نص حر؛ الأرقام العربية ٠١٢ بتتحول، والفاصلة
    العشرية العربية ٫ بتتقبل."""
    s = _latin_digits(_need_text(v, "استخرج_أرقام", line))
    s = s.replace("٫", ".")
    return [_clean_num(float(m)) for m in _NUM_RE.findall(s)]


_EMAIL_RE = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def extract_emails(v, line=None):
    s = _need_text(v, "استخرج_إيميلات", line)
    seen, out = set(), []
    for m in _EMAIL_RE.findall(s):
        low = m.lower()
        if low not in seen:
            seen.add(low)
            out.append(m)
    return out


# ---------------------------------------------------------------- مجموعات
def chunk_list(v, size, line=None):
    items = _need_list(v, "قطع_قائمة", line)
    n = _need_int(size, "قطع_قائمة", line, lo=1)
    return [list(items[i:i + n]) for i in range(0, len(items), n)]


def window_list(v, size, step=1, line=None):
    items = _need_list(v, "نوافذ_قائمة", line)
    n = _need_int(size, "نوافذ_قائمة", line, lo=1)
    st = _need_int(step, "نوافذ_قائمة", line, lo=1)
    return [list(items[i:i + n])
            for i in range(0, len(items) - n + 1, st)]


def zip_lists(a, b, line=None):
    x = _need_list(a, "ازوج_قوائم", line)
    y = _need_list(b, "ازوج_قوائم", line)
    return [[x[i], y[i]] for i in range(min(len(x), len(y)))]


def _key_of(item, key):
    if key is None:
        return item
    if isinstance(item, dict):
        return item.get(key)
    return None


def _hashable(v):
    if isinstance(v, float) and v == int(v) and abs(v) < 9e15:
        return int(v)  # 1 و1.0 نفس المفتاح زي Java
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    return _text(v)


def group_by_key(v, key, line=None):
    """تجميع قواميس حسب حقل؛ اللي مفيهوش الحقل تحت مفتاح فاضي."""
    items = _need_list(v, "جمع_حسب_مفتاح", line)
    k = _need_text(key, "جمع_حسب_مفتاح", line)
    out = {}
    for item in items:
        out.setdefault(_hashable(_key_of(item, k)), []).append(item)
    return out


def flatten_list(v, depth=1, line=None):
    """تسطيح مستوى واحد افتراضياً؛ عمق -1 = كلي."""
    items = _need_list(v, "بسط_قائمة", line)
    d = _need_int(depth, "بسط_قائمة", line, lo=-1)
    out = []

    def walk(seq, left):
        for item in seq:
            if isinstance(item, list) and left != 0:
                walk(item, left - 1 if left > 0 else -1)
            else:
                out.append(item)

    walk(items, d)
    return out


def unique_by(v, key=None, line=None):
    """أول ظهور بيكسب؛ من غير مفتاح على القيمة نفسها."""
    items = _need_list(v, "فريد_حسب", line)
    k = None if key is None else _need_text(key, "فريد_حسب", line)
    seen, out = set(), []
    for item in items:
        marker = _hashable(_key_of(item, k))
        # bool و1 متميزين في سهل
        marker = (type(marker).__name__, marker)
        if marker not in seen:
            seen.add(marker)
            out.append(item)
    return out


def frequencies(v, line=None):
    items = _need_list(v, "تكرارات_قائمة", line)
    out = {}
    for item in items:
        k = _hashable(item)
        out[k] = out.get(k, 0) + 1
    return out


def _cmp_values(a, b):
    """نفس ترتيب SahlRT.cmp: أرقام، نصوص، منطقي."""
    def rank(x):
        if isinstance(x, bool):
            return 2
        if isinstance(x, (int, float)):
            return 0
        return 1
    ra, rb = rank(a), rank(b)
    if ra != rb:
        return -1 if ra < rb else 1
    if ra == 0:
        return (float(a) > float(b)) - (float(a) < float(b))
    if ra == 2:
        return (a > b) - (a < b)
    sa, sb = _text(a), _text(b)
    return (sa > sb) - (sa < sb)


def binary_search(v, target, line=None):
    """موضع القيمة في قائمة مرتبة تصاعدياً أو -1."""
    items = _need_list(v, "بحث_ثنائي", line)
    lo, hi = 0, len(items) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        c = _cmp_values(items[mid], target)
        if c == 0:
            return mid
        if c < 0:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def sort_by_key(v, key, descending=False, line=None):
    """فرز ثابت حسب حقل قاموس؛ اللي مفيهوش الحقل آخر حاجة دايماً."""
    items = _need_list(v, "رتب_حسب_مفتاح", line)
    k = _need_text(key, "رتب_حسب_مفتاح", line)
    desc = bool(descending)
    present = [it for it in items if _key_of(it, k) is not None]
    missing = [it for it in items if _key_of(it, k) is None]
    from functools import cmp_to_key
    present.sort(key=cmp_to_key(
        lambda x, y: _cmp_values(_key_of(x, k), _key_of(y, k))),
        reverse=desc)
    return present + missing


# ---------------------------------------------------------------- تحقق
_EG_MOBILE_RE = re.compile(r"^01[0125]\d{8}$")


def _eg_mobile_digits(v, name, line=None):
    s = _latin_digits(_need_text(v, name, line))
    s = re.sub(r"[\s\-()]", "", s)
    if s.startswith("+20"):
        s = "0" + s[3:]
    elif s.startswith("0020"):
        s = "0" + s[4:]
    elif s.startswith("20") and len(s) == 12:
        s = "0" + s[2:]
    return s


def valid_egyptian_phone(v, line=None):
    if not isinstance(v, str):
        return False
    return bool(_EG_MOBILE_RE.match(
        _eg_mobile_digits(v, "هل_موبايل_مصري", line)))


def normalize_egyptian_phone(v, line=None):
    s = _eg_mobile_digits(v, "طبع_موبايل_مصري", line)
    if not _EG_MOBILE_RE.match(s):
        _err(f"«طبع_موبايل_مصري» مش رقم موبايل مصري صالح: {v!r} — "
             "لازم 11 رقم يبدأ 010/011/012/015", line)
    return "+20" + s[1:]


def valid_email(v, line=None):
    if not isinstance(v, str):
        return False
    s = v.strip()
    if len(s) > 254 or ".." in s:
        return False
    m = re.fullmatch(r"([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+)", s)
    if not m or m.group(1).startswith(".") or m.group(1).endswith("."):
        return False
    labels = m.group(2).split(".")
    return (len(labels) >= 2 and all(
        re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?", x)
        for x in labels) and re.fullmatch(r"[A-Za-z]{2,}", labels[-1])
        is not None)


def valid_url(v, line=None):
    if not isinstance(v, str):
        return False
    s = v.strip()
    m = re.fullmatch(
        r"(https?)://([A-Za-z0-9.-]+)(:\d{1,5})?([/?#]\S*)?", s)
    if not m or " " in s:
        return False
    host = m.group(2)
    if host == "localhost":
        return True
    labels = host.split(".")
    return (len(labels) >= 2 and all(
        re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?", x)
        for x in labels) and re.fullmatch(r"[A-Za-z]{2,}", labels[-1])
        is not None)


def valid_iban(v, line=None):
    """IBAN: بنية + mod-97؛ مصر EG طولها 29."""
    if not isinstance(v, str):
        return False
    s = re.sub(r"\s", "", v).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", s):
        return False
    if s.startswith("EG") and len(s) != 29:
        return False
    rearranged = s[4:] + s[:4]
    digits = "".join(str(int(c, 36)) if c.isalpha() else c
                     for c in rearranged)
    return int(digits) % 97 == 1


# أكواد محافظات الرقم القومي المعروفة (01 القاهرة ... 88 خارج الجمهورية)
_EG_GOVERNORATES = {
    "01", "02", "03", "04", "11", "12", "13", "14", "15", "16",
    "17", "18", "19", "21", "22", "23", "24", "25", "26", "27",
    "28", "29", "31", "32", "33", "34", "35", "88",
}


def _egyptian_id_parts(v, name, line=None):
    """(تاريخ ميلاد ISO، نوع، كود محافظة) أو None لو بنيوياً غلط.
    رقم التحقق الأخير مش بيتحقق منه (خوارزميته غير موثقة رسمياً)."""
    if not isinstance(v, str):
        return None
    s = _latin_digits(re.sub(r"\s", "", v))
    if not re.fullmatch(r"\d{14}", s) or s[0] not in "23":
        return None
    century = 1900 if s[0] == "2" else 2000
    try:
        birth = date(century + int(s[1:3]), int(s[3:5]), int(s[5:7]))
    except ValueError:
        return None
    if s[7:9] not in _EG_GOVERNORATES:
        return None
    gender = "ذكر" if int(s[12]) % 2 == 1 else "أنثى"
    return birth.isoformat(), gender, s[7:9]


def valid_egyptian_id(v, line=None):
    return _egyptian_id_parts(v, "هل_رقم_قومي_مصري", line) is not None


def egyptian_id_info(v, line=None):
    parts = _egyptian_id_parts(v, "معلومات_رقم_قومي", line)
    if parts is None:
        _err(f"«معلومات_رقم_قومي» رقم قومي بنيوياً مش صالح: {v!r} "
             "(14 رقم، قرن 2/3، تاريخ ميلاد ومحافظة صالحين)", line)
    return {"تاريخ_الميلاد": parts[0], "النوع": parts[1],
            "كود_المحافظة": parts[2]}


# ---------------------------------------------------------------- ترميز/هاش
def uuid_new(line=None):
    return str(_uuid.uuid4())


_HASH_ALGOS = ("md5", "sha1", "sha256", "sha512")


def hash_hex(v, algo="sha256", line=None):
    name = _text(algo).strip().lower().replace("-", "")
    if name not in _HASH_ALGOS:
        _err(f"«هاش_نص» خوارزمية مش معروفة «{_text(algo)}» — "
             "المتاح: md5/sha1/sha256/sha512", line)
    data = _need_text(v, "هاش_نص", line).encode("utf-8")
    return hashlib.new(name, data).hexdigest()


def base64_text(v, line=None):
    data = _need_text(v, "ترميز_اساس64_نص", line).encode("utf-8")
    return base64.b64encode(data).decode("ascii")


def base64_text_decode(v, line=None):
    s = _need_text(v, "فك_اساس64_نص", line).strip()
    try:
        return base64.b64decode(s, validate=True).decode("utf-8")
    except (binascii.Error, ValueError, UnicodeDecodeError):
        _err(f"«فك_اساس64_نص» مش Base64 صالح لنص UTF-8: {v!r}", line)


_URL_SAFE = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~")


def url_encode_component(v, line=None):
    data = _need_text(v, "ترميز_رابط_جزء", line).encode("utf-8")
    return "".join(chr(b) if chr(b) in _URL_SAFE else f"%{b:02X}"
                   for b in data)


def url_decode_component(v, line=None):
    """فك %XX (UTF-8)؛ + بتتفك مسافة (توافق نماذج الويب)."""
    s = _need_text(v, "فك_ترميز_رابط", line)
    out = bytearray()
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "%":
            hexpart = s[i + 1:i + 3]
            if len(hexpart) != 2 or not re.fullmatch(
                    r"[0-9A-Fa-f]{2}", hexpart):
                _err(f"«فك_ترميز_رابط» ترميز % ناقص عند الموضع {i}",
                     line)
            out.append(int(hexpart, 16))
            i += 3
        elif ch == "+":
            out.append(0x20)
            i += 1
        else:
            out.extend(ch.encode("utf-8"))
            i += 1
    try:
        return out.decode("utf-8")
    except UnicodeDecodeError:
        _err("«فك_ترميز_رابط» الناتج مش UTF-8 صالح", line)


# ---------------------------------------------------------------- مسار JSON
_PATH_TOKEN = re.compile(r"([^.\[\]]+)|\[(\d+)\]|\['([^']*)'\]|\[\"([^\"]*)\"\]")

def json_path_get(data, path, default=None, line=None):
    """قيمة_مسار_جيسون(بيانات، "مستخدم.عناوين[0].مدينة"[, بديل]).
    البيانات قاموس/قائمة أو نص JSON. المفقود بيرجع البديل (فاضي)."""
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except ValueError:
            _err("«قيمة_مسار_جيسون» النص مش JSON صالح", line)
    p = _need_text(path, "قيمة_مسار_جيسون", line).strip()
    if p in ("", "$"):
        return data
    if p.startswith("$."):
        p = p[2:]
    cur = data
    pos = 0
    for m in _PATH_TOKEN.finditer(p):
        if m.start() not in (pos, pos + 1) or (
                m.start() == pos + 1 and p[pos] != "."):
            _err(f"«قيمة_مسار_جيسون» مسار مش صالح: {path!r}", line)
        pos = m.end()
        key = next(g for g in m.groups() if g is not None)
        if m.group(2) is not None:
            idx = int(key)
            if not isinstance(cur, list) or idx >= len(cur):
                return default
            cur = cur[idx]
        else:
            if not isinstance(cur, dict) or key not in cur:
                return default
            cur = cur[key]
    if pos != len(p):
        _err(f"«قيمة_مسار_جيسون» مسار مش صالح: {path!r}", line)
    return cur


# ---------------------------------------------------------------- إعادة/معدل
def backoff_delay(attempt, base_ms=200, max_ms=30000, line=None):
    """تأخير أسي حتمي بالملي ثانية: base * 2^attempt ملجوم بـmax.
    مفيش عشوائية — اللي عايز jitter يزوده بنفسه."""
    n = _need_int(attempt, "تأخير_محاولة", line, lo=0, hi=60)
    base = _need_num(base_ms, "تأخير_محاولة", line)
    cap = _need_num(max_ms, "تأخير_محاولة", line)
    if base < 0 or cap < 0:
        _err("«تأخير_محاولة» القيم لازم تكون صفر أو أكتر", line)
    return _clean_num(min(cap, base * (2 ** n)))


def token_bucket(capacity, refill_per_sec, now_ms=None, line=None):
    """حالة محدد معدل نقية: {سعة، معدل_ثانية، رموز، آخر_ملي}."""
    cap = _need_num(capacity, "محدد_معدل", line)
    rate = _need_num(refill_per_sec, "محدد_معدل", line)
    if cap <= 0 or rate < 0:
        _err("«محدد_معدل» السعة لازم موجبة والمعدل صفر أو أكتر", line)
    now = (time.time() * 1000 if now_ms is None
           else _need_num(now_ms, "محدد_معدل", line))
    return {"سعة": _clean_num(cap), "معدل_ثانية": _clean_num(rate),
            "رموز": _clean_num(cap), "آخر_ملي": _clean_num(now)}


def token_bucket_take(bucket, now_ms=None, cost=1, line=None):
    """محاولة سحب: بتعدل الحالة وترجع {مسموح، متبقي، انتظار_ملي}."""
    b = _need_dict(bucket, "اسحب_رمز_معدل", line)
    for field in ("سعة", "معدل_ثانية", "رموز", "آخر_ملي"):
        if field not in b:
            _err("«اسحب_رمز_معدل» الحالة لازم تيجي من محدد_معدل()",
                 line)
    cap = _need_num(b["سعة"], "اسحب_رمز_معدل", line)
    rate = _need_num(b["معدل_ثانية"], "اسحب_رمز_معدل", line)
    tokens = _need_num(b["رموز"], "اسحب_رمز_معدل", line)
    last = _need_num(b["آخر_ملي"], "اسحب_رمز_معدل", line)
    c = _need_num(cost, "اسحب_رمز_معدل", line)
    if c <= 0:
        _err("«اسحب_رمز_معدل» التكلفة لازم موجبة", line)
    now = (time.time() * 1000 if now_ms is None
           else _need_num(now_ms, "اسحب_رمز_معدل", line))
    elapsed = max(0.0, now - last)
    tokens = min(cap, tokens + elapsed / 1000.0 * rate)
    allowed = tokens >= c
    if allowed:
        tokens -= c
        wait = 0
    elif rate > 0:
        wait = (c - tokens) / rate * 1000.0
    else:
        wait = -1  # مش هيتملى أبداً
    b["رموز"] = _clean_num(round(tokens, 6))
    b["آخر_ملي"] = _clean_num(now)
    return {"مسموح": allowed, "متبقي": _clean_num(round(tokens, 6)),
            "انتظار_ملي": _clean_num(round(wait, 3)) if wait >= 0 else -1}


# ---------------------------------------------------------------- LRU
def lru_cache(capacity, line=None):
    n = _need_int(capacity, "مخزن_محدود", line, lo=1, hi=1000000)
    return {"سعة": n, "عناصر": {}, "ترتيب": []}


def _lru_parts(cache, name, line):
    c = _need_dict(cache, name, line)
    if not isinstance(c.get("عناصر"), dict) \
            or not isinstance(c.get("ترتيب"), list) \
            or "سعة" not in c:
        _err(f"«{name}» المخزن لازم ييجي من مخزن_محدود()", line)
    return c


def lru_get(cache, key, default=None, line=None):
    """قراءة بتجدد حداثة المفتاح؛ المفقود بيرجع البديل."""
    c = _lru_parts(cache, "احصل_مخزن", line)
    k = _hashable(key)
    if k not in c["عناصر"]:
        return default
    if k in c["ترتيب"]:
        c["ترتيب"].remove(k)
    c["ترتيب"].append(k)
    return c["عناصر"][k]


def lru_put(cache, key, value, line=None):
    """كتابة؛ بترجع المفتاح المطرود (الأقدم) أو فاضي."""
    c = _lru_parts(cache, "ضع_مخزن", line)
    cap = _need_int(c["سعة"], "ضع_مخزن", line, lo=1)
    k = _hashable(key)
    if k in c["ترتيب"]:
        c["ترتيب"].remove(k)
    c["عناصر"][k] = value
    c["ترتيب"].append(k)
    evicted = None
    while len(c["ترتيب"]) > cap:
        evicted = c["ترتيب"].pop(0)
        c["عناصر"].pop(evicted, None)
    return evicted


# ---------------------------------------------------------------- آلة حالات
def state_machine(initial, transitions, line=None):
    """انتقالات: {"حالة:حدث": "حالة_جديدة"} أو متداخلة
    {"حالة": {"حدث": "جديدة"}}. الحالة قاموس صريح قابل للحفظ."""
    start = _need_text(initial, "آلة_حالات", line)
    raw = _need_dict(transitions, "آلة_حالات", line)
    flat = {}
    for k, v in raw.items():
        if isinstance(v, dict):
            for event, target in v.items():
                flat[f"{k}:{event}"] = _need_text(target, "آلة_حالات", line)
        elif ":" in _text(k):
            flat[_text(k)] = _need_text(v, "آلة_حالات", line)
        else:
            _err("«آلة_حالات» الانتقال لازم \"حالة:حدث\": \"جديدة\" "
                 "أو قاموس متداخل", line)
    return {"حالة": start, "انتقالات": flat, "سجل": []}


def _fsm_parts(machine, name, line):
    m = _need_dict(machine, name, line)
    if not isinstance(m.get("انتقالات"), dict) or "حالة" not in m:
        _err(f"«{name}» الآلة لازم تيجي من آلة_حالات()", line)
    return m


def state_can(machine, event, line=None):
    m = _fsm_parts(machine, "هل_يقبل_حدث", line)
    return f"{m['حالة']}:{_text(event)}" in m["انتقالات"]


def state_current(machine, line=None):
    return _fsm_parts(machine, "حالة_حالية", line)["حالة"]


def state_send(machine, event, line=None):
    """تنفيذ حدث: بيرجع الحالة الجديدة؛ حدث مرفوض = خطأ عربي
    بيعدد الأحداث المقبولة من الحالة الحالية."""
    m = _fsm_parts(machine, "أرسل_حدث", line)
    ev = _need_text(event, "أرسل_حدث", line)
    key = f"{m['حالة']}:{ev}"
    if key not in m["انتقالات"]:
        allowed = sorted(k.split(":", 1)[1] for k in m["انتقالات"]
                         if k.startswith(f"{m['حالة']}:"))
        _err(f"«أرسل_حدث» الحدث «{ev}» مش مقبول من الحالة "
             f"«{m['حالة']}» — المقبول: "
             f"{'، '.join(allowed) if allowed else 'مفيش'}", line)
    m["حالة"] = m["انتقالات"][key]
    if isinstance(m.get("سجل"), list):
        m["سجل"].append(ev)
    return m["حالة"]


# ---------------------------------------------------------------- تسجيل المترجم
# (عربي، إنجليزي، دالة Java، أدنى، أقصى، دالة بايثون)
# الأسماء مختارة من غير أي تعارض مع المدمجات الحالية (هاش_نص
# بدل بصمة، معرف_عالمي بدل معرف_فريد، إلخ) عشان الدمج مايظللش
# دلالات قديمة مهما كان ترتيب الفحص في codegen.
_SPECS = [
    ("اجمع_فلوس", "money_add", "moneyAdd", 2, 3, money_add),
    ("اطرح_فلوس", "money_sub", "moneySub", 2, 3, money_sub),
    ("اضرب_فلوس", "money_mul", "moneyMul", 2, 3, money_mul),
    ("اقسم_فلوس", "money_div", "moneyDiv", 2, 3, money_div),
    ("قرب_فلوس", "money_round", "moneyRound", 1, 3, money_round),
    ("نسق_فلوس", "money_format", "moneyFormat", 1, 3, money_format),
    ("قسم_فلوس", "money_split", "moneySplit", 2, 3, money_split),
    ("فلوس_رقم", "money_number", "moneyNumber", 1, 1, money_number),
    ("زود_أيام", "date_add_days", "dateAddDays", 2, 2, date_add_days),
    ("زود_شهور", "date_add_months", "dateAddMonths", 2, 2,
     date_add_months),
    ("فرق_أيام", "date_diff_days", "dateDiffDays", 2, 2, date_diff_days),
    ("يوم_الأسبوع_تاريخ", "date_weekday", "dateWeekday", 1, 1,
     date_weekday),
    ("نسق_تاريخ", "date_format", "dateFormat", 1, 2, date_format),
    ("هل_سنة_كبيسة", "is_leap_year", "isLeapYear", 1, 1, is_leap_year),
    ("رابط_نصي", "slugify", "slugify", 1, 1, slugify),
    ("لف_نص", "wrap_text", "wrapText", 2, 2, wrap_text),
    ("مسافة_تعديل", "levenshtein", "levenshtein", 2, 2, levenshtein),
    ("تشابه_نص", "text_similarity", "textSimilarity", 2, 2,
     text_similarity),
    ("استخرج_أرقام", "extract_numbers", "extractNumbers", 1, 1,
     extract_numbers),
    ("استخرج_إيميلات", "extract_emails", "extractEmails", 1, 1,
     extract_emails),
    ("قطع_قائمة", "chunk_list", "chunkList", 2, 2, chunk_list),
    ("نوافذ_قائمة", "window_list", "windowList", 2, 3, window_list),
    ("ازوج_قوائم", "zip_lists", "zipLists", 2, 2, zip_lists),
    ("جمع_حسب_مفتاح", "group_by_key", "groupByKey", 2, 2, group_by_key),
    ("بسط_قائمة", "flatten_list", "flattenList", 1, 2, flatten_list),
    ("فريد_حسب", "unique_by", "uniqueBy", 1, 2, unique_by),
    ("تكرارات_قائمة", "frequencies", "frequencies", 1, 1, frequencies),
    ("بحث_ثنائي", "binary_search", "binarySearch", 2, 2, binary_search),
    ("رتب_حسب_مفتاح", "sort_by_key", "sortByKey", 2, 3, sort_by_key),
    ("هل_موبايل_مصري", "valid_egyptian_phone", "validEgyptianPhone",
     1, 1, valid_egyptian_phone),
    ("طبع_موبايل_مصري", "normalize_egyptian_phone",
     "normalizeEgyptianPhone", 1, 1, normalize_egyptian_phone),
    ("هل_إيميل_صالح", "valid_email", "validEmail", 1, 1, valid_email),
    ("هل_رابط_صالح", "valid_url", "validUrl", 1, 1, valid_url),
    ("هل_ايبان_صالح", "valid_iban", "validIban", 1, 1, valid_iban),
    ("هل_رقم_قومي_مصري", "valid_egyptian_id", "validEgyptianId",
     1, 1, valid_egyptian_id),
    ("معلومات_رقم_قومي", "egyptian_id_info", "egyptianIdInfo",
     1, 1, egyptian_id_info),
    ("معرف_عالمي", "uuid_new", "uuidNew", 0, 0, uuid_new),
    ("هاش_نص", "hash_hex", "hashHex", 1, 2, hash_hex),
    ("ترميز_اساس64_نص", "base64_text", "base64Text", 1, 1, base64_text),
    ("فك_اساس64_نص", "base64_text_decode", "base64TextDecode",
     1, 1, base64_text_decode),
    ("ترميز_رابط_جزء", "url_encode_component", "urlEncodeComponent",
     1, 1, url_encode_component),
    ("فك_ترميز_رابط", "url_decode_component", "urlDecodeComponent",
     1, 1, url_decode_component),
    ("قيمة_مسار_جيسون", "json_path_get", "jsonPathGet", 2, 3,
     json_path_get),
    ("تأخير_محاولة", "backoff_delay", "backoffDelay", 1, 3,
     backoff_delay),
    ("محدد_معدل", "token_bucket", "tokenBucket", 2, 3, token_bucket),
    ("اسحب_رمز_معدل", "token_bucket_take", "tokenBucketTake",
     1, 3, token_bucket_take),
    ("مخزن_محدود", "lru_cache", "lruCache", 1, 1, lru_cache),
    ("احصل_مخزن", "lru_get", "lruGet", 2, 3, lru_get),
    ("ضع_مخزن", "lru_put", "lruPut", 3, 3, lru_put),
    ("آلة_حالات", "state_machine", "stateMachine", 2, 2, state_machine),
    ("أرسل_حدث", "state_send", "stateSend", 2, 2, state_send),
    ("حالة_حالية", "state_current", "stateCurrent", 1, 1, state_current),
    ("هل_يقبل_حدث", "state_can", "stateCan", 2, 2, state_can),
]

# اسم سهل -> (أدنى قيم، أقصى قيم، دالة Java) — نفس عقد WAVE11_ARITY
WAVE12_ARITY = {}
for _ar, _en, _java, _lo, _hi, _fn in _SPECS:
    WAVE12_ARITY[_ar] = (_lo, _hi, f"SahlWave12Lang.{_java}")
    WAVE12_ARITY[_en] = (_lo, _hi, f"SahlWave12Lang.{_java}")


def make_wave12_builtins():
    """دوال موجة 1.2 للمفسر: {اسم: دالة(args, line)} بنفس
    دلالات Java. الدمج: builtins.update(make_wave12_builtins())."""
    out = {}
    for ar, en, _java, lo, hi, fn in _SPECS:
        def make(fn=fn, lo=lo, hi=hi, name=ar):
            def builtin(a, line):
                if not lo <= len(a) <= hi:
                    want = str(lo) if lo == hi else f"{lo}..{hi}"
                    raise SahlError(
                        f"الدالة «{name}» بتاخد {want} قيمة، "
                        f"جالها {len(a)}", line)
                return fn(*a, line=line)
            return builtin
        out[ar] = out[en] = make()
    return out


# ---------------------------------------------------------------- Java للـAPK
# نص كامل جاهز يتحط في runtime/com/sahl/runtime/SahlWave12Lang.java
# وقت الدمج. Java 8، من غير أندرويد ولا SahlRT (بيتصرف لوحده)،
# وBase64/JSON/حساب التواريخ مكتوبين يدوياً عشان مايعتمدش على
# APIs أندرويد حديثة (java.util.Base64 محتاج API 26+).
JAVA_SOURCE = r'''package com.sahl.runtime;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * موجة 1.2 (مسار A) في سهل: مكتبة قياسية نقية — فلوس عشرية
 * دقيقة، تواريخ ISO، نصوص، مجموعات، تحقق مصري/عام، ترميز،
 * مسار JSON، تأخير إعادة، محدد معدل، ذاكرة LRU، آلة حالات.
 * مرآة sahl_lang/wave12_lang.py بنفس الدلالات والأخطاء العربية.
 * حدود: الرقم القومي تحقق بنيوي بس (رقم التحقق الأخير مش
 * موثق رسمياً)، والهاش مش توقيع ولا تشفير كلمات سر.
 */
public final class SahlWave12Lang {
    private SahlWave12Lang() {}

    // ---------- مساعدات ----------
    private static String text(Object v) {
        if (v == null) return "";
        if (v instanceof Boolean) return (Boolean) v ? "صح" : "غلط";
        if (v instanceof Double) {
            double d = (Double) v;
            if (d == Math.floor(d) && Math.abs(d) < 9e15)
                return String.valueOf((long) d);
        }
        return String.valueOf(v);
    }

    private static Object norm(double d) {
        if (d == Math.floor(d) && Math.abs(d) < 9e15) return (long) d;
        return d;
    }

    private static double num(Object v, String name) {
        if (!(v instanceof Number) || v instanceof Boolean)
            throw new RuntimeException("«" + name + "» بتاخد رقم، جالها «"
                    + text(v) + "»");
        return ((Number) v).doubleValue();
    }

    private static long intNum(Object v, String name, long lo, long hi) {
        double d = num(v, name);
        if (d != Math.floor(d))
            throw new RuntimeException("«" + name
                    + "» بتاخد عدد صحيح، جالها " + text(v));
        long n = (long) d;
        if (n < lo) throw new RuntimeException("«" + name + "» لازم تكون "
                + lo + " أو أكتر، جالها " + n);
        if (n > hi) throw new RuntimeException("«" + name + "» لازم تكون "
                + hi + " أو أقل، جالها " + n);
        return n;
    }

    private static String needText(Object v, String name) {
        if (!(v instanceof String))
            throw new RuntimeException("«" + name + "» بتاخد نص، جالها «"
                    + text(v) + "»");
        return (String) v;
    }

    @SuppressWarnings("unchecked")
    private static List<Object> needList(Object v, String name) {
        if (!(v instanceof List))
            throw new RuntimeException("«" + name + "» بتاخد قائمة، جالها «"
                    + text(v) + "»");
        return (List<Object>) v;
    }

    @SuppressWarnings("unchecked")
    private static Map<Object, Object> needMap(Object v, String name) {
        if (!(v instanceof Map))
            throw new RuntimeException("«" + name + "» بتاخد قاموس، جالها «"
                    + text(v) + "»");
        return (Map<Object, Object>) v;
    }

    private static String latinDigits(String s) {
        StringBuilder sb = new StringBuilder(s.length());
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c >= '٠' && c <= '٩') sb.append((char) ('0' + c - '٠'));
            else if (c >= '۰' && c <= '۹') sb.append((char) ('0' + c - '۰'));
            else sb.append(c);
        }
        return sb.toString();
    }

    private static Object hashable(Object v) {
        if (v instanceof Double || v instanceof Float) {
            double d = ((Number) v).doubleValue();
            if (d == Math.floor(d) && Math.abs(d) < 9e15) return (long) d;
            return v;
        }
        if (v == null || v instanceof String || v instanceof Number
                || v instanceof Boolean) return v;
        return text(v);
    }

    // ---------- فلوس دقيقة ----------
    private static final Pattern MONEY_RE = Pattern.compile(
            "^[+-]?(\\d{1,3}(,\\d{3})+|\\d+)(\\.\\d+)?$|^[+-]?\\.\\d+$");

    private static BigDecimal decimal(Object v, String name) {
        if (v instanceof Number && !(v instanceof Boolean)) {
            if (v instanceof Double || v instanceof Float) {
                double d = ((Number) v).doubleValue();
                if (Double.isNaN(d) || Double.isInfinite(d))
                    throw new RuntimeException("«" + name
                            + "» مبلغ مش صالح: «" + text(v) + "»");
                return BigDecimal.valueOf(d);
            }
            return BigDecimal.valueOf(((Number) v).longValue());
        }
        if (v instanceof String) {
            String s = latinDigits(((String) v).trim()).replace(" ", "");
            if (!MONEY_RE.matcher(s).matches())
                throw new RuntimeException("«" + name
                        + "» مبلغ عشري مش صالح: «" + v
                        + "» — مثال: \"1234.50\"");
            return new BigDecimal(s.replace(",", ""));
        }
        throw new RuntimeException("«" + name
                + "» بتاخد مبلغ عشري (نص أو رقم)، جالها «" + text(v) + "»");
    }

    private static int scale(Object v, String name) {
        return (int) intNum(v, name, 0, 12);
    }

    private static String moneyStr(BigDecimal d, Integer sc) {
        if (sc != null)
            return d.setScale(sc, RoundingMode.HALF_UP).toPlainString();
        if (d.signum() == 0) return "0";
        return d.stripTrailingZeros().toPlainString();
    }

    public static Object moneyAdd(Object a, Object b, Object... rest) {
        BigDecimal d = decimal(a, "اجمع_فلوس").add(decimal(b, "اجمع_فلوس"));
        return moneyStr(d, rest.length > 0 ? scale(rest[0], "اجمع_فلوس") : null);
    }

    public static Object moneySub(Object a, Object b, Object... rest) {
        BigDecimal d = decimal(a, "اطرح_فلوس")
                .subtract(decimal(b, "اطرح_فلوس"));
        return moneyStr(d, rest.length > 0 ? scale(rest[0], "اطرح_فلوس") : null);
    }

    public static Object moneyMul(Object a, Object b, Object... rest) {
        BigDecimal d = decimal(a, "اضرب_فلوس")
                .multiply(decimal(b, "اضرب_فلوس"));
        return moneyStr(d, rest.length > 0 ? scale(rest[0], "اضرب_فلوس") : null);
    }

    public static Object moneyDiv(Object a, Object b, Object... rest) {
        BigDecimal x = decimal(a, "اقسم_فلوس");
        BigDecimal y = decimal(b, "اقسم_فلوس");
        if (y.signum() == 0)
            throw new RuntimeException("«اقسم_فلوس»: قسمة على صفر");
        int sc = rest.length > 0 ? scale(rest[0], "اقسم_فلوس") : 2;
        return x.divide(y, sc, RoundingMode.HALF_UP).toPlainString();
    }

    public static Object moneyRound(Object a, Object... rest) {
        int sc = rest.length > 0 ? scale(rest[0], "قرب_فلوس") : 2;
        String mode = rest.length > 1 ? text(rest[1]).trim() : "half_up";
        RoundingMode rm;
        if (mode.equals("half_up") || mode.equals("نص_لفوق"))
            rm = RoundingMode.HALF_UP;
        else if (mode.equals("half_even") || mode.equals("نص_زوجي"))
            rm = RoundingMode.HALF_EVEN;
        else if (mode.equals("down") || mode.equals("لتحت")
                || mode.equals("قطع")) rm = RoundingMode.DOWN;
        else if (mode.equals("up") || mode.equals("لفوق"))
            rm = RoundingMode.UP;
        else throw new RuntimeException("«قرب_فلوس» وضع تقريب مش معروف «"
                + mode + "» — المتاح: half_up/half_even/down/up "
                + "(نص_لفوق/نص_زوجي/قطع/لفوق)");
        return decimal(a, "قرب_فلوس").setScale(sc, rm).toPlainString();
    }

    public static Object moneyFormat(Object a, Object... rest) {
        String currency = rest.length > 0 ? text(rest[0]).trim() : "ج.م";
        int sc = rest.length > 1 ? scale(rest[1], "نسق_فلوس") : 2;
        BigDecimal d = decimal(a, "نسق_فلوس")
                .setScale(sc, RoundingMode.HALF_UP);
        String plain = d.abs().toPlainString();
        String intPart = plain, fracPart = "";
        int dot = plain.indexOf('.');
        if (dot >= 0) {
            intPart = plain.substring(0, dot);
            fracPart = plain.substring(dot);
        }
        StringBuilder grouped = new StringBuilder();
        for (int i = 0; i < intPart.length(); i++) {
            if (i > 0 && (intPart.length() - i) % 3 == 0) grouped.append(',');
            grouped.append(intPart.charAt(i));
        }
        String s = (d.signum() < 0 ? "-" : "") + grouped + fracPart;
        return currency.isEmpty() ? s : s + " " + currency;
    }

    public static Object moneySplit(Object a, Object parts, Object... rest) {
        long n = intNum(parts, "قسم_فلوس", 1, 100000);
        int sc = rest.length > 0 ? scale(rest[0], "قسم_فلوس") : 2;
        BigDecimal total = decimal(a, "قسم_فلوس")
                .setScale(sc, RoundingMode.HALF_UP);
        if (total.abs().compareTo(new BigDecimal("9000000000000000")) > 0)
            throw new RuntimeException(
                    "«قسم_فلوس» المبلغ أكبر من حد التقسيم الدقيق");
        BigDecimal unit = BigDecimal.ONE.scaleByPowerOfTen(-sc);
        long cents = total.divide(unit).longValueExact();
        long sign = cents < 0 ? -1 : 1;
        long base = Math.abs(cents) / n, rem = Math.abs(cents) % n;
        List<Object> out = new ArrayList<Object>();
        for (long i = 0; i < n; i++) {
            BigDecimal share = unit.multiply(BigDecimal.valueOf(
                    sign * (base + (i < rem ? 1 : 0))));
            out.add(share.setScale(sc).toPlainString());
        }
        return out;
    }

    public static Object moneyNumber(Object a) {
        return norm(decimal(a, "فلوس_رقم").doubleValue());
    }

    // ---------- تواريخ (حساب مدني من غير مناطق زمنية) ----------
    private static final String[] WEEKDAYS = {"الاثنين", "الثلاثاء",
            "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"};
    private static final String[] MONTHS = {"يناير", "فبراير", "مارس",
            "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر",
            "أكتوبر", "نوفمبر", "ديسمبر"};
    private static final Pattern DATE_RE = Pattern.compile(
            "^(\\d{4})-(\\d{1,2})-(\\d{1,2})"
            + "(?:[ T](\\d{1,2}):(\\d{2})(?::(\\d{2}))?)?$");

    private static boolean leap(int y) {
        return y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);
    }

    private static int daysInMonth(int y, int m) {
        int[] d = {31, leap(y) ? 29 : 28, 31, 30, 31, 30,
                   31, 31, 30, 31, 30, 31};
        return d[m - 1];
    }

    /** {سنة، شهر، يوم، ساعة، دقيقة، ثانية، فيه_وقت} */
    private static int[] parseDate(Object v, String name) {
        String s = latinDigits(needText(v, name).trim());
        Matcher m = DATE_RE.matcher(s);
        if (!m.matches())
            throw new RuntimeException("«" + name
                    + "» بتاخد تاريخ ISO زي \"2026-12-23\" أو "
                    + "\"2026-12-23 14:30:00\"، جالها «" + v + "»");
        int y = Integer.parseInt(m.group(1));
        int mo = Integer.parseInt(m.group(2));
        int d = Integer.parseInt(m.group(3));
        if (y < 1 || mo < 1 || mo > 12 || d < 1 || d > daysInMonth(y, mo))
            throw new RuntimeException("«" + name
                    + "» تاريخ مش موجود في التقويم: «" + v + "»");
        int[] out = {y, mo, d, 0, 0, 0, 0};
        if (m.group(4) != null) {
            out[3] = Integer.parseInt(m.group(4));
            out[4] = Integer.parseInt(m.group(5));
            out[5] = m.group(6) == null ? 0 : Integer.parseInt(m.group(6));
            out[6] = 1;
            if (out[3] > 23 || out[4] > 59 || out[5] > 59)
                throw new RuntimeException("«" + name
                        + "» وقت مش صالح في «" + v + "»");
        }
        return out;
    }

    private static long daysFromCivil(int y, int m, int d) {
        int yy = m <= 2 ? y - 1 : y;
        long era = Math.floorDiv(yy, 400);
        int yoe = (int) (yy - era * 400);
        int mp = (m + 9) % 12;
        int doy = (153 * mp + 2) / 5 + d - 1;
        int doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
        return era * 146097 + doe - 719468;
    }

    private static int[] civilFromDays(long z) {
        z += 719468;
        long era = Math.floorDiv(z, 146097);
        int doe = (int) (z - era * 146097);
        int yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
        int y = (int) (yoe + era * 400);
        int doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
        int mp = (5 * doy + 2) / 153;
        int d = doy - (153 * mp + 2) / 5 + 1;
        int m = mp < 10 ? mp + 3 : mp - 9;
        return new int[]{m <= 2 ? y + 1 : y, m, d};
    }

    private static String fmtDate(int y, int mo, int d, int[] tod) {
        String s = String.format("%04d-%02d-%02d", y, mo, d);
        if (tod != null && tod[6] == 1)
            s += String.format(" %02d:%02d:%02d", tod[3], tod[4], tod[5]);
        return s;
    }

    public static Object dateAddDays(Object v, Object days) {
        int[] p = parseDate(v, "زود_أيام");
        long n = intNum(days, "زود_أيام",
                Long.MIN_VALUE / 2, Long.MAX_VALUE / 2);
        int[] c = civilFromDays(daysFromCivil(p[0], p[1], p[2]) + n);
        return fmtDate(c[0], c[1], c[2], p);
    }

    public static Object dateAddMonths(Object v, Object months) {
        int[] p = parseDate(v, "زود_شهور");
        long n = intNum(months, "زود_شهور",
                Long.MIN_VALUE / 2, Long.MAX_VALUE / 2);
        long total = (long) p[0] * 12 + p[1] - 1 + n;
        long y = Math.floorDiv(total, 12);
        int mo = (int) Math.floorMod(total, 12) + 1;
        if (y < 1 || y > 9999)
            throw new RuntimeException(
                    "«زود_شهور» النتيجة بره نطاق السنين 1..9999");
        int d = Math.min(p[2], daysInMonth((int) y, mo));
        return fmtDate((int) y, mo, d, p);
    }

    public static Object dateDiffDays(Object a, Object b) {
        int[] pa = parseDate(a, "فرق_أيام");
        int[] pb = parseDate(b, "فرق_أيام");
        return daysFromCivil(pa[0], pa[1], pa[2])
                - daysFromCivil(pb[0], pb[1], pb[2]);
    }

    public static Object dateWeekday(Object v) {
        int[] p = parseDate(v, "يوم_الأسبوع_تاريخ");
        long days = daysFromCivil(p[0], p[1], p[2]);
        return WEEKDAYS[(int) Math.floorMod(days + 3, 7)];
    }

    public static Object dateFormat(Object v, Object... rest) {
        int[] p = parseDate(v, "نسق_تاريخ");
        String out = rest.length > 0
                ? needText(rest[0], "نسق_تاريخ") : "%Y-%m-%d";
        long days = daysFromCivil(p[0], p[1], p[2]);
        out = out.replace("{شهر_اسم}", MONTHS[p[1] - 1]);
        out = out.replace("{يوم_اسم}",
                WEEKDAYS[(int) Math.floorMod(days + 3, 7)]);
        out = out.replace("%Y", String.format("%04d", p[0]));
        out = out.replace("%m", String.format("%02d", p[1]));
        out = out.replace("%d", String.format("%02d", p[2]));
        out = out.replace("%H", String.format("%02d", p[3]));
        out = out.replace("%M", String.format("%02d", p[4]));
        out = out.replace("%S", String.format("%02d", p[5]));
        return out;
    }

    public static Object isLeapYear(Object v) {
        int y = v instanceof String
                ? parseDate(v, "هل_سنة_كبيسة")[0]
                : (int) intNum(v, "هل_سنة_كبيسة", 1, 9999);
        return leap(y);
    }

    // ---------- نصوص ----------
    public static Object slugify(Object v) {
        String s = latinDigits(needText(v, "رابط_نصي")).toLowerCase();
        StringBuilder out = new StringBuilder();
        boolean dash = false;
        for (int i = 0; i < s.length();) {
            int cp = s.codePointAt(i);
            i += Character.charCount(cp);
            if (Character.isLetterOrDigit(cp)) {
                if (dash && out.length() > 0) out.append('-');
                dash = false;
                out.appendCodePoint(cp);
            } else dash = true;
        }
        return out.toString();
    }

    public static Object wrapText(Object v, Object width) {
        int w = (int) intNum(width, "لف_نص", 1, 10000);
        String text = needText(v, "لف_نص");
        List<String> lines = new ArrayList<String>();
        for (String para : text.split("\n", -1)) {
            String[] words = para.trim().isEmpty()
                    ? new String[0] : para.trim().split("\\s+");
            if (words.length == 0) { lines.add(""); continue; }
            String cur = "";
            for (String word : words) {
                while (word.length() > w) {
                    if (!cur.isEmpty()) { lines.add(cur); cur = ""; }
                    lines.add(word.substring(0, w));
                    word = word.substring(w);
                }
                if (cur.isEmpty()) cur = word;
                else if (cur.length() + 1 + word.length() <= w)
                    cur += " " + word;
                else { lines.add(cur); cur = word; }
            }
            if (!cur.isEmpty()) lines.add(cur);
        }
        return String.join("\n", lines);
    }

    public static Object levenshtein(Object a, Object b) {
        int[] x = needText(a, "مسافة_تعديل").codePoints().toArray();
        int[] y = needText(b, "مسافة_تعديل").codePoints().toArray();
        if (x.length > 2000 || y.length > 2000)
            throw new RuntimeException(
                    "«مسافة_تعديل» النص أطول من 2000 حرف");
        int[] prev = new int[y.length + 1];
        for (int j = 0; j <= y.length; j++) prev[j] = j;
        for (int i = 1; i <= x.length; i++) {
            int[] cur = new int[y.length + 1];
            cur[0] = i;
            for (int j = 1; j <= y.length; j++) {
                cur[j] = Math.min(Math.min(prev[j] + 1, cur[j - 1] + 1),
                        prev[j - 1] + (x[i - 1] == y[j - 1] ? 0 : 1));
            }
            prev = cur;
        }
        return (long) prev[y.length];
    }

    public static Object textSimilarity(Object a, Object b) {
        String x = needText(a, "تشابه_نص");
        String y = needText(b, "تشابه_نص");
        int lx = x.codePointCount(0, x.length());
        int ly = y.codePointCount(0, y.length());
        if (lx == 0 && ly == 0) return 1L;
        long dist = (Long) levenshtein(x, y);
        double ratio = 1.0 - (double) dist / Math.max(lx, ly);
        return norm(Math.round(ratio * 10000.0) / 10000.0);
    }

    public static Object extractNumbers(Object v) {
        String s = latinDigits(needText(v, "استخرج_أرقام"))
                .replace('٫', '.');
        Matcher m = Pattern.compile("[+-]?\\d+(?:\\.\\d+)?").matcher(s);
        List<Object> out = new ArrayList<Object>();
        while (m.find()) out.add(norm(Double.parseDouble(m.group())));
        return out;
    }

    public static Object extractEmails(Object v) {
        String s = needText(v, "استخرج_إيميلات");
        Matcher m = Pattern.compile(
                "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}")
                .matcher(s);
        List<Object> out = new ArrayList<Object>();
        java.util.Set<String> seen = new java.util.HashSet<String>();
        while (m.find()) {
            if (seen.add(m.group().toLowerCase())) out.add(m.group());
        }
        return out;
    }

    // ---------- مجموعات ----------
    public static Object chunkList(Object v, Object size) {
        List<Object> items = needList(v, "قطع_قائمة");
        int n = (int) intNum(size, "قطع_قائمة", 1, Integer.MAX_VALUE);
        List<Object> out = new ArrayList<Object>();
        for (int i = 0; i < items.size(); i += n)
            out.add(new ArrayList<Object>(
                    items.subList(i, Math.min(items.size(), i + n))));
        return out;
    }

    public static Object windowList(Object v, Object size, Object... rest) {
        List<Object> items = needList(v, "نوافذ_قائمة");
        int n = (int) intNum(size, "نوافذ_قائمة", 1, Integer.MAX_VALUE);
        int step = rest.length > 0
                ? (int) intNum(rest[0], "نوافذ_قائمة", 1, Integer.MAX_VALUE)
                : 1;
        List<Object> out = new ArrayList<Object>();
        for (int i = 0; i + n <= items.size(); i += step)
            out.add(new ArrayList<Object>(items.subList(i, i + n)));
        return out;
    }

    public static Object zipLists(Object a, Object b) {
        List<Object> x = needList(a, "ازوج_قوائم");
        List<Object> y = needList(b, "ازوج_قوائم");
        List<Object> out = new ArrayList<Object>();
        for (int i = 0; i < Math.min(x.size(), y.size()); i++) {
            List<Object> pair = new ArrayList<Object>();
            pair.add(x.get(i)); pair.add(y.get(i));
            out.add(pair);
        }
        return out;
    }

    private static Object keyOf(Object item, String key) {
        if (key == null) return item;
        if (item instanceof Map) return ((Map<?, ?>) item).get(key);
        return null;
    }

    public static Object groupByKey(Object v, Object key) {
        List<Object> items = needList(v, "جمع_حسب_مفتاح");
        String k = needText(key, "جمع_حسب_مفتاح");
        Map<Object, Object> out = new LinkedHashMap<Object, Object>();
        for (Object item : items) {
            Object gk = hashable(keyOf(item, k));
            @SuppressWarnings("unchecked")
            List<Object> bucket = (List<Object>) out.get(gk);
            if (bucket == null) {
                bucket = new ArrayList<Object>();
                out.put(gk, bucket);
            }
            bucket.add(item);
        }
        return out;
    }

    private static void flattenInto(List<Object> items, long depth,
                                    List<Object> out) {
        for (Object item : items) {
            if (item instanceof List && depth != 0) {
                @SuppressWarnings("unchecked")
                List<Object> sub = (List<Object>) item;
                flattenInto(sub, depth > 0 ? depth - 1 : -1, out);
            } else out.add(item);
        }
    }

    public static Object flattenList(Object v, Object... rest) {
        List<Object> items = needList(v, "بسط_قائمة");
        long depth = rest.length > 0
                ? intNum(rest[0], "بسط_قائمة", -1, Integer.MAX_VALUE) : 1;
        List<Object> out = new ArrayList<Object>();
        flattenInto(items, depth, out);
        return out;
    }

    public static Object uniqueBy(Object v, Object... rest) {
        List<Object> items = needList(v, "فريد_حسب");
        String k = rest.length > 0 ? needText(rest[0], "فريد_حسب") : null;
        java.util.Set<String> seen = new java.util.HashSet<String>();
        List<Object> out = new ArrayList<Object>();
        for (Object item : items) {
            Object marker = hashable(keyOf(item, k));
            String tag = (marker == null ? "null"
                    : marker.getClass().getSimpleName()) + ":" + text(marker);
            if (seen.add(tag)) out.add(item);
        }
        return out;
    }

    public static Object frequencies(Object v) {
        List<Object> items = needList(v, "تكرارات_قائمة");
        Map<Object, Object> out = new LinkedHashMap<Object, Object>();
        for (Object item : items) {
            Object k = hashable(item);
            Long count = (Long) out.get(k);
            out.put(k, count == null ? 1L : count + 1);
        }
        return out;
    }

    private static int cmpValues(Object a, Object b) {
        int ra = a instanceof Boolean ? 2 : a instanceof Number ? 0 : 1;
        int rb = b instanceof Boolean ? 2 : b instanceof Number ? 0 : 1;
        if (ra != rb) return Integer.compare(ra, rb);
        if (ra == 0) return Double.compare(
                ((Number) a).doubleValue(), ((Number) b).doubleValue());
        if (ra == 2) return Boolean.compare((Boolean) a, (Boolean) b);
        return text(a).compareTo(text(b));
    }

    public static Object binarySearch(Object v, Object target) {
        List<Object> items = needList(v, "بحث_ثنائي");
        int lo = 0, hi = items.size() - 1;
        while (lo <= hi) {
            int mid = (lo + hi) >>> 1;
            int c = cmpValues(items.get(mid), target);
            if (c == 0) return (long) mid;
            if (c < 0) lo = mid + 1; else hi = mid - 1;
        }
        return -1L;
    }

    public static Object sortByKey(Object v, Object key, Object... rest) {
        List<Object> items = needList(v, "رتب_حسب_مفتاح");
        final String k = needText(key, "رتب_حسب_مفتاح");
        final boolean desc = rest.length > 0 && rest[0] != null
                && !Boolean.FALSE.equals(rest[0])
                && !(rest[0] instanceof Number
                        && ((Number) rest[0]).doubleValue() == 0)
                && !(rest[0] instanceof String
                        && ((String) rest[0]).isEmpty());
        List<Object> present = new ArrayList<Object>();
        List<Object> missing = new ArrayList<Object>();
        for (Object item : items) {
            if (keyOf(item, k) == null) missing.add(item);
            else present.add(item);
        }
        Collections.sort(present, new Comparator<Object>() {
            public int compare(Object x, Object y) {
                int c = cmpValues(keyOf(x, k), keyOf(y, k));
                return desc ? -c : c;
            }
        });
        present.addAll(missing);
        return present;
    }

    // ---------- تحقق ----------
    private static final Pattern EG_MOBILE =
            Pattern.compile("^01[0125]\\d{8}$");

    private static String egMobileDigits(Object v, String name) {
        String s = latinDigits(needText(v, name))
                .replaceAll("[\\s\\-()]", "");
        if (s.startsWith("+20")) s = "0" + s.substring(3);
        else if (s.startsWith("0020")) s = "0" + s.substring(4);
        else if (s.startsWith("20") && s.length() == 12)
            s = "0" + s.substring(2);
        return s;
    }

    public static Object validEgyptianPhone(Object v) {
        return v instanceof String
                && EG_MOBILE.matcher(egMobileDigits(v, "هل_موبايل_مصري"))
                        .matches();
    }

    public static Object normalizeEgyptianPhone(Object v) {
        String s = egMobileDigits(v, "طبع_موبايل_مصري");
        if (!EG_MOBILE.matcher(s).matches())
            throw new RuntimeException("«طبع_موبايل_مصري» مش رقم موبايل "
                    + "مصري صالح: «" + v + "» — لازم 11 رقم يبدأ "
                    + "010/011/012/015");
        return "+20" + s.substring(1);
    }

    private static boolean validLabels(String[] labels) {
        Pattern label = Pattern.compile(
                "[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?");
        if (labels.length < 2) return false;
        for (String x : labels)
            if (!label.matcher(x).matches()) return false;
        return Pattern.compile("[A-Za-z]{2,}")
                .matcher(labels[labels.length - 1]).matches();
    }

    public static Object validEmail(Object v) {
        if (!(v instanceof String)) return false;
        String s = ((String) v).trim();
        if (s.length() > 254 || s.contains("..")) return false;
        Matcher m = Pattern.compile(
                "([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+)").matcher(s);
        if (!m.matches() || m.group(1).startsWith(".")
                || m.group(1).endsWith(".")) return false;
        return validLabels(m.group(2).split("\\."));
    }

    public static Object validUrl(Object v) {
        if (!(v instanceof String)) return false;
        String s = ((String) v).trim();
        Matcher m = Pattern.compile(
                "(https?)://([A-Za-z0-9.-]+)(:\\d{1,5})?([/?#]\\S*)?")
                .matcher(s);
        if (!m.matches() || s.contains(" ")) return false;
        if (m.group(2).equals("localhost")) return true;
        return validLabels(m.group(2).split("\\."));
    }

    public static Object validIban(Object v) {
        if (!(v instanceof String)) return false;
        String s = ((String) v).replaceAll("\\s", "").toUpperCase();
        if (!Pattern.compile("[A-Z]{2}\\d{2}[A-Z0-9]{11,30}")
                .matcher(s).matches()) return false;
        if (s.startsWith("EG") && s.length() != 29) return false;
        String rearranged = s.substring(4) + s.substring(0, 4);
        long mod = 0;
        for (int i = 0; i < rearranged.length(); i++) {
            char c = rearranged.charAt(i);
            if (Character.isLetter(c)) {
                int val = c - 'A' + 10;
                mod = (mod * 10 + val / 10) % 97;
                mod = (mod * 10 + val % 10) % 97;
            } else mod = (mod * 10 + (c - '0')) % 97;
        }
        return mod == 1;
    }

    private static final java.util.Set<String> GOVERNORATES =
            new java.util.HashSet<String>(java.util.Arrays.asList(
                    "01", "02", "03", "04", "11", "12", "13", "14", "15",
                    "16", "17", "18", "19", "21", "22", "23", "24", "25",
                    "26", "27", "28", "29", "31", "32", "33", "34", "35",
                    "88"));

    /** {ميلاد ISO، نوع، محافظة} أو null — بنيوي بس. */
    private static String[] egyptianIdParts(Object v) {
        if (!(v instanceof String)) return null;
        String s = latinDigits(((String) v).replaceAll("\\s", ""));
        if (!Pattern.compile("\\d{14}").matcher(s).matches()
                || (s.charAt(0) != '2' && s.charAt(0) != '3')) return null;
        int year = (s.charAt(0) == '2' ? 1900 : 2000)
                + Integer.parseInt(s.substring(1, 3));
        int mo = Integer.parseInt(s.substring(3, 5));
        int d = Integer.parseInt(s.substring(5, 7));
        if (mo < 1 || mo > 12 || d < 1 || d > daysInMonth(year, mo))
            return null;
        String gov = s.substring(7, 9);
        if (!GOVERNORATES.contains(gov)) return null;
        String gender = (s.charAt(12) - '0') % 2 == 1 ? "ذكر" : "أنثى";
        return new String[]{String.format("%04d-%02d-%02d", year, mo, d),
                gender, gov};
    }

    public static Object validEgyptianId(Object v) {
        return egyptianIdParts(v) != null;
    }

    public static Object egyptianIdInfo(Object v) {
        String[] parts = egyptianIdParts(v);
        if (parts == null)
            throw new RuntimeException("«معلومات_رقم_قومي» رقم قومي "
                    + "بنيوياً مش صالح: «" + v + "» (14 رقم، قرن 2/3، "
                    + "تاريخ ميلاد ومحافظة صالحين)");
        Map<Object, Object> out = new LinkedHashMap<Object, Object>();
        out.put("تاريخ_الميلاد", parts[0]);
        out.put("النوع", parts[1]);
        out.put("كود_المحافظة", parts[2]);
        return out;
    }

    // ---------- ترميز/هاش ----------
    public static Object uuidNew() {
        return UUID.randomUUID().toString();
    }

    public static Object hashHex(Object v, Object... rest) {
        String algo = (rest.length > 0 ? text(rest[0]) : "sha256")
                .trim().toLowerCase().replace("-", "");
        String jca;
        if (algo.equals("md5")) jca = "MD5";
        else if (algo.equals("sha1")) jca = "SHA-1";
        else if (algo.equals("sha256")) jca = "SHA-256";
        else if (algo.equals("sha512")) jca = "SHA-512";
        else throw new RuntimeException("«هاش_نص» خوارزمية مش معروفة «"
                + algo + "» — المتاح: md5/sha1/sha256/sha512");
        try {
            byte[] digest = MessageDigest.getInstance(jca).digest(
                    needText(v, "هاش_نص").getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : digest) sb.append(String.format("%02x", b));
            return sb.toString();
        } catch (java.security.NoSuchAlgorithmException e) {
            throw new RuntimeException("«هاش_نص» الخوارزمية مش متاحة");
        }
    }

    private static final String B64 =
            "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
            + "0123456789+/";

    public static Object base64Text(Object v) {
        byte[] data = needText(v, "ترميز_اساس64_نص")
                .getBytes(StandardCharsets.UTF_8);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < data.length; i += 3) {
            int b0 = data[i] & 0xFF;
            int b1 = i + 1 < data.length ? data[i + 1] & 0xFF : 0;
            int b2 = i + 2 < data.length ? data[i + 2] & 0xFF : 0;
            sb.append(B64.charAt(b0 >> 2));
            sb.append(B64.charAt(((b0 & 3) << 4) | (b1 >> 4)));
            sb.append(i + 1 < data.length
                    ? B64.charAt(((b1 & 15) << 2) | (b2 >> 6)) : '=');
            sb.append(i + 2 < data.length ? B64.charAt(b2 & 63) : '=');
        }
        return sb.toString();
    }

    public static Object base64TextDecode(Object v) {
        String s = needText(v, "فك_اساس64_نص").trim();
        try {
            if (s.length() % 4 != 0) throw new IllegalArgumentException();
            java.io.ByteArrayOutputStream out =
                    new java.io.ByteArrayOutputStream();
            for (int i = 0; i < s.length(); i += 4) {
                int[] q = new int[4];
                int pad = 0;
                for (int j = 0; j < 4; j++) {
                    char c = s.charAt(i + j);
                    if (c == '=') { q[j] = 0; pad++; }
                    else {
                        q[j] = B64.indexOf(c);
                        if (q[j] < 0 || pad > 0)
                            throw new IllegalArgumentException();
                    }
                }
                if (pad > 2 || (pad > 0 && i + 4 != s.length()))
                    throw new IllegalArgumentException();
                out.write((q[0] << 2) | (q[1] >> 4));
                if (pad < 2) out.write(((q[1] & 15) << 4) | (q[2] >> 2));
                if (pad < 1) out.write(((q[2] & 3) << 6) | q[3]);
            }
            java.nio.charset.CharsetDecoder decoder =
                    StandardCharsets.UTF_8.newDecoder();
            decoder.onMalformedInput(
                    java.nio.charset.CodingErrorAction.REPORT);
            return decoder.decode(
                    java.nio.ByteBuffer.wrap(out.toByteArray())).toString();
        } catch (Exception e) {
            throw new RuntimeException("«فك_اساس64_نص» مش Base64 صالح "
                    + "لنص UTF-8: «" + v + "»");
        }
    }

    private static boolean urlSafe(int b) {
        return b >= 'A' && b <= 'Z' || b >= 'a' && b <= 'z'
                || b >= '0' && b <= '9' || b == '-' || b == '_'
                || b == '.' || b == '~';
    }

    public static Object urlEncodeComponent(Object v) {
        byte[] data = needText(v, "ترميز_رابط_جزء")
                .getBytes(StandardCharsets.UTF_8);
        StringBuilder sb = new StringBuilder();
        for (byte b : data) {
            int u = b & 0xFF;
            if (urlSafe(u)) sb.append((char) u);
            else sb.append(String.format("%%%02X", u));
        }
        return sb.toString();
    }

    public static Object urlDecodeComponent(Object v) {
        String s = needText(v, "فك_ترميز_رابط");
        java.io.ByteArrayOutputStream out =
                new java.io.ByteArrayOutputStream();
        for (int i = 0; i < s.length();) {
            char c = s.charAt(i);
            if (c == '%') {
                if (i + 2 >= s.length())
                    throw new RuntimeException("«فك_ترميز_رابط» ترميز % "
                            + "ناقص عند الموضع " + i);
                int hi = Character.digit(s.charAt(i + 1), 16);
                int lo = Character.digit(s.charAt(i + 2), 16);
                if (hi < 0 || lo < 0)
                    throw new RuntimeException("«فك_ترميز_رابط» ترميز % "
                            + "ناقص عند الموضع " + i);
                out.write(hi * 16 + lo);
                i += 3;
            } else if (c == '+') {
                out.write(0x20);
                i++;
            } else {
                int cp = s.codePointAt(i);
                byte[] bytes = new String(Character.toChars(cp))
                        .getBytes(StandardCharsets.UTF_8);
                out.write(bytes, 0, bytes.length);
                i += Character.charCount(cp);
            }
        }
        try {
            java.nio.charset.CharsetDecoder decoder =
                    StandardCharsets.UTF_8.newDecoder();
            decoder.onMalformedInput(
                    java.nio.charset.CodingErrorAction.REPORT);
            return decoder.decode(
                    java.nio.ByteBuffer.wrap(out.toByteArray())).toString();
        } catch (Exception e) {
            throw new RuntimeException(
                    "«فك_ترميز_رابط» الناتج مش UTF-8 صالح");
        }
    }

    // ---------- مسار JSON ----------
    private static final class JsonParser {
        private final String s;
        private int pos;
        JsonParser(String s) { this.s = s; }
        private void ws() {
            while (pos < s.length()
                    && Character.isWhitespace(s.charAt(pos))) pos++;
        }
        private char peek() {
            ws();
            if (pos >= s.length()) throw new IllegalArgumentException();
            return s.charAt(pos);
        }
        Object parse() {
            Object v = value();
            ws();
            if (pos != s.length()) throw new IllegalArgumentException();
            return v;
        }
        private Object value() {
            char c = peek();
            if (c == '{') {
                pos++;
                Map<Object, Object> map =
                        new LinkedHashMap<Object, Object>();
                if (peek() == '}') { pos++; return map; }
                while (true) {
                    String key = string();
                    if (peek() != ':') throw new IllegalArgumentException();
                    pos++;
                    map.put(key, value());
                    char next = peek();
                    pos++;
                    if (next == '}') return map;
                    if (next != ',') throw new IllegalArgumentException();
                }
            }
            if (c == '[') {
                pos++;
                List<Object> list = new ArrayList<Object>();
                if (peek() == ']') { pos++; return list; }
                while (true) {
                    list.add(value());
                    char next = peek();
                    pos++;
                    if (next == ']') return list;
                    if (next != ',') throw new IllegalArgumentException();
                }
            }
            if (c == '"') return string();
            if (s.startsWith("true", pos)) { pos += 4; return Boolean.TRUE; }
            if (s.startsWith("false", pos)) {
                pos += 5; return Boolean.FALSE;
            }
            if (s.startsWith("null", pos)) { pos += 4; return null; }
            Matcher m = Pattern.compile(
                    "-?\\d+(\\.\\d+)?([eE][+-]?\\d+)?")
                    .matcher(s.substring(pos));
            if (!m.lookingAt()) throw new IllegalArgumentException();
            String numText = m.group();
            pos += numText.length();
            try {
                return Long.parseLong(numText);
            } catch (NumberFormatException e) {
                return Double.parseDouble(numText);
            }
        }
        private String string() {
            if (peek() != '"') throw new IllegalArgumentException();
            pos++;
            StringBuilder sb = new StringBuilder();
            while (pos < s.length()) {
                char c = s.charAt(pos++);
                if (c == '"') return sb.toString();
                if (c == '\\') {
                    if (pos >= s.length())
                        throw new IllegalArgumentException();
                    char esc = s.charAt(pos++);
                    switch (esc) {
                        case '"': sb.append('"'); break;
                        case '\\': sb.append('\\'); break;
                        case '/': sb.append('/'); break;
                        case 'b': sb.append('\b'); break;
                        case 'f': sb.append('\f'); break;
                        case 'n': sb.append('\n'); break;
                        case 'r': sb.append('\r'); break;
                        case 't': sb.append('\t'); break;
                        case 'u':
                            if (pos + 4 > s.length())
                                throw new IllegalArgumentException();
                            sb.append((char) Integer.parseInt(
                                    s.substring(pos, pos + 4), 16));
                            pos += 4;
                            break;
                        default: throw new IllegalArgumentException();
                    }
                } else sb.append(c);
            }
            throw new IllegalArgumentException();
        }
    }

    private static final Pattern PATH_TOKEN = Pattern.compile(
            "([^.\\[\\]]+)|\\[(\\d+)\\]|\\['([^']*)'\\]|\\[\"([^\"]*)\"\\]");

    public static Object jsonPathGet(Object data, Object path,
                                     Object... rest) {
        Object cur = data;
        if (cur instanceof String) {
            try {
                cur = new JsonParser((String) cur).parse();
            } catch (Exception e) {
                throw new RuntimeException(
                        "«قيمة_مسار_جيسون» النص مش JSON صالح");
            }
        }
        Object fallback = rest.length > 0 ? rest[0] : null;
        String p = needText(path, "قيمة_مسار_جيسون").trim();
        if (p.isEmpty() || p.equals("$")) return cur;
        if (p.startsWith("$.")) p = p.substring(2);
        Matcher m = PATH_TOKEN.matcher(p);
        int pos = 0;
        while (m.find()) {
            if (m.start() != pos && !(m.start() == pos + 1
                    && p.charAt(pos) == '.'))
                throw new RuntimeException(
                        "«قيمة_مسار_جيسون» مسار مش صالح: «" + path + "»");
            pos = m.end();
            if (m.group(2) != null) {
                int idx = Integer.parseInt(m.group(2));
                if (!(cur instanceof List)
                        || idx >= ((List<?>) cur).size()) return fallback;
                cur = ((List<?>) cur).get(idx);
            } else {
                String key = m.group(1) != null ? m.group(1)
                        : m.group(3) != null ? m.group(3) : m.group(4);
                if (!(cur instanceof Map)
                        || !((Map<?, ?>) cur).containsKey(key))
                    return fallback;
                cur = ((Map<?, ?>) cur).get(key);
            }
        }
        if (pos != p.length())
            throw new RuntimeException(
                    "«قيمة_مسار_جيسون» مسار مش صالح: «" + path + "»");
        return cur;
    }

    // ---------- إعادة محاولة / محدد معدل ----------
    public static Object backoffDelay(Object attempt, Object... rest) {
        long n = intNum(attempt, "تأخير_محاولة", 0, 60);
        double base = rest.length > 0 ? num(rest[0], "تأخير_محاولة") : 200;
        double cap = rest.length > 1 ? num(rest[1], "تأخير_محاولة") : 30000;
        if (base < 0 || cap < 0)
            throw new RuntimeException(
                    "«تأخير_محاولة» القيم لازم تكون صفر أو أكتر");
        return norm(Math.min(cap, base * Math.pow(2, n)));
    }

    public static Object tokenBucket(Object capacity, Object refillPerSec,
                                     Object... rest) {
        double cap = num(capacity, "محدد_معدل");
        double rate = num(refillPerSec, "محدد_معدل");
        if (cap <= 0 || rate < 0)
            throw new RuntimeException(
                    "«محدد_معدل» السعة لازم موجبة والمعدل صفر أو أكتر");
        double now = rest.length > 0 ? num(rest[0], "محدد_معدل")
                : System.currentTimeMillis();
        Map<Object, Object> b = new LinkedHashMap<Object, Object>();
        b.put("سعة", norm(cap));
        b.put("معدل_ثانية", norm(rate));
        b.put("رموز", norm(cap));
        b.put("آخر_ملي", norm(now));
        return b;
    }

    public static Object tokenBucketTake(Object bucket, Object... rest) {
        Map<Object, Object> b = needMap(bucket, "اسحب_رمز_معدل");
        for (String field : new String[]{"سعة", "معدل_ثانية", "رموز",
                "آخر_ملي"}) {
            if (!b.containsKey(field))
                throw new RuntimeException("«اسحب_رمز_معدل» الحالة لازم "
                        + "تيجي من محدد_معدل()");
        }
        double cap = num(b.get("سعة"), "اسحب_رمز_معدل");
        double rate = num(b.get("معدل_ثانية"), "اسحب_رمز_معدل");
        double tokens = num(b.get("رموز"), "اسحب_رمز_معدل");
        double last = num(b.get("آخر_ملي"), "اسحب_رمز_معدل");
        double now = rest.length > 0 && rest[0] != null
                ? num(rest[0], "اسحب_رمز_معدل")
                : System.currentTimeMillis();
        double cost = rest.length > 1 ? num(rest[1], "اسحب_رمز_معدل") : 1;
        if (cost <= 0)
            throw new RuntimeException(
                    "«اسحب_رمز_معدل» التكلفة لازم موجبة");
        double elapsed = Math.max(0, now - last);
        tokens = Math.min(cap, tokens + elapsed / 1000.0 * rate);
        boolean allowed = tokens >= cost;
        double wait;
        if (allowed) { tokens -= cost; wait = 0; }
        else if (rate > 0) wait = (cost - tokens) / rate * 1000.0;
        else wait = -1;
        double roundedTokens = Math.round(tokens * 1e6) / 1e6;
        b.put("رموز", norm(roundedTokens));
        b.put("آخر_ملي", norm(now));
        Map<Object, Object> out = new LinkedHashMap<Object, Object>();
        out.put("مسموح", allowed);
        out.put("متبقي", norm(roundedTokens));
        out.put("انتظار_ملي", wait >= 0
                ? norm(Math.round(wait * 1000.0) / 1000.0) : -1L);
        return out;
    }

    // ---------- ذاكرة LRU ----------
    public static Object lruCache(Object capacity) {
        long n = intNum(capacity, "مخزن_محدود", 1, 1000000);
        Map<Object, Object> c = new LinkedHashMap<Object, Object>();
        c.put("سعة", n);
        c.put("عناصر", new LinkedHashMap<Object, Object>());
        c.put("ترتيب", new ArrayList<Object>());
        return c;
    }

    @SuppressWarnings("unchecked")
    private static Map<Object, Object> lruParts(Object cache, String name) {
        Map<Object, Object> c = needMap(cache, name);
        if (!(c.get("عناصر") instanceof Map)
                || !(c.get("ترتيب") instanceof List)
                || !c.containsKey("سعة"))
            throw new RuntimeException("«" + name
                    + "» المخزن لازم ييجي من مخزن_محدود()");
        return c;
    }

    @SuppressWarnings("unchecked")
    public static Object lruGet(Object cache, Object key, Object... rest) {
        Map<Object, Object> c = lruParts(cache, "احصل_مخزن");
        Map<Object, Object> items =
                (Map<Object, Object>) c.get("عناصر");
        List<Object> order = (List<Object>) c.get("ترتيب");
        Object k = hashable(key);
        if (!items.containsKey(k))
            return rest.length > 0 ? rest[0] : null;
        order.remove(k);
        order.add(k);
        return items.get(k);
    }

    @SuppressWarnings("unchecked")
    public static Object lruPut(Object cache, Object key, Object value) {
        Map<Object, Object> c = lruParts(cache, "ضع_مخزن");
        long cap = intNum(c.get("سعة"), "ضع_مخزن", 1, Integer.MAX_VALUE);
        Map<Object, Object> items =
                (Map<Object, Object>) c.get("عناصر");
        List<Object> order = (List<Object>) c.get("ترتيب");
        Object k = hashable(key);
        order.remove(k);
        items.put(k, value);
        order.add(k);
        Object evicted = null;
        while (order.size() > cap) {
            evicted = order.remove(0);
            items.remove(evicted);
        }
        return evicted;
    }

    // ---------- آلة حالات ----------
    public static Object stateMachine(Object initial, Object transitions) {
        String start = needText(initial, "آلة_حالات");
        Map<Object, Object> raw = needMap(transitions, "آلة_حالات");
        Map<Object, Object> flat = new LinkedHashMap<Object, Object>();
        for (Map.Entry<Object, Object> e : raw.entrySet()) {
            if (e.getValue() instanceof Map) {
                for (Map.Entry<?, ?> inner
                        : ((Map<?, ?>) e.getValue()).entrySet()) {
                    flat.put(text(e.getKey()) + ":" + text(inner.getKey()),
                            needText(inner.getValue(), "آلة_حالات"));
                }
            } else if (text(e.getKey()).contains(":")) {
                flat.put(text(e.getKey()),
                        needText(e.getValue(), "آلة_حالات"));
            } else throw new RuntimeException("«آلة_حالات» الانتقال لازم "
                    + "\"حالة:حدث\": \"جديدة\" أو قاموس متداخل");
        }
        Map<Object, Object> m = new LinkedHashMap<Object, Object>();
        m.put("حالة", start);
        m.put("انتقالات", flat);
        m.put("سجل", new ArrayList<Object>());
        return m;
    }

    private static Map<Object, Object> fsmParts(Object machine,
                                                String name) {
        Map<Object, Object> m = needMap(machine, name);
        if (!(m.get("انتقالات") instanceof Map)
                || !m.containsKey("حالة"))
            throw new RuntimeException("«" + name
                    + "» الآلة لازم تيجي من آلة_حالات()");
        return m;
    }

    public static Object stateCan(Object machine, Object event) {
        Map<Object, Object> m = fsmParts(machine, "هل_يقبل_حدث");
        return ((Map<?, ?>) m.get("انتقالات"))
                .containsKey(text(m.get("حالة")) + ":" + text(event));
    }

    public static Object stateCurrent(Object machine) {
        return fsmParts(machine, "حالة_حالية").get("حالة");
    }

    @SuppressWarnings("unchecked")
    public static Object stateSend(Object machine, Object event) {
        Map<Object, Object> m = fsmParts(machine, "أرسل_حدث");
        String ev = needText(event, "أرسل_حدث");
        Map<Object, Object> transitions =
                (Map<Object, Object>) m.get("انتقالات");
        String key = text(m.get("حالة")) + ":" + ev;
        if (!transitions.containsKey(key)) {
            List<String> allowed = new ArrayList<String>();
            String prefix = text(m.get("حالة")) + ":";
            for (Object k : transitions.keySet()) {
                String ks = text(k);
                if (ks.startsWith(prefix))
                    allowed.add(ks.substring(prefix.length()));
            }
            Collections.sort(allowed);
            throw new RuntimeException("«أرسل_حدث» الحدث «" + ev
                    + "» مش مقبول من الحالة «" + text(m.get("حالة"))
                    + "» — المقبول: " + (allowed.isEmpty() ? "مفيش"
                            : String.join("، ", allowed)));
        }
        m.put("حالة", transitions.get(key));
        if (m.get("سجل") instanceof List)
            ((List<Object>) m.get("سجل")).add(ev);
        return m.get("حالة");
    }
}
'''
