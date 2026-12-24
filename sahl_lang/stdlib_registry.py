"""سجل المكتبة القياسية: رياضيات/نصوص/قوائم/وقت/تصميم/محادثة
+ (1.0) جيسون/تعبيرات/تشفير/شبكة ووقت أغنى. بتتفعل بـ «استورد».

كل دالة بتاخد (args, line) وبترمي SahlError برسالة عربية واضحة
عند غلط في عدد القيم أو نوعها أو قيمتها — مفيش استثناءات بايثون
بتتسرب للمستخدم في الوحدات الجديدة.
"""
import base64
import binascii
import datetime
import hashlib
import hmac
import json as _json
import math
import random
import re
import secrets
import urllib.parse
import uuid

from .builtins import to_text


def _ai_network():
    # كسول (موجة 19): عميل الذكاء/المقبس مش تمن بدء كل تشغيلة
    from . import ai_network
    return ai_network
from .errors import SahlError
from .stdlib_wave7 import (WAVE7_ALIASES, WAVE7_FUNCTION_DOCS,
                           WAVE7_MODULE_DOCS, WAVE7_MODULES,
                           make_wave7_modules)
from .stdlib_wave8 import (WAVE8_ALIASES, WAVE8_FUNCTION_DOCS,
                           WAVE8_MODULE_DOCS, WAVE8_MODULES, is_result,
                           make_result, make_wave8_modules)

MODULE_ALIASES = {"math": "رياضيات", "strings": "نصوص",
                  "lists": "قوائم", "time": "وقت",
                  "design": "تصميم", "chat": "محادثة",
                  "json": "جيسون", "regex": "تعبيرات",
                  "crypto": "تشفير", "http": "شبكة",
                  "network": "شبكة", "datetime": "وقت", "date": "وقت",
                  "ai": "ذكاء_اصطناعي", "ذكاء": "ذكاء_اصطناعي",
                  **WAVE7_ALIASES, **WAVE8_ALIASES}
STDLIB_MODULES = ("رياضيات", "نصوص", "قوائم", "وقت", "تصميم", "محادثة",
                  "جيسون", "تعبيرات", "تشفير", "شبكة", "ذكاء_اصطناعي",
                  *WAVE7_MODULES, *WAVE8_MODULES)


def canonical_module(name):
    return MODULE_ALIASES.get(name, name)


def is_stdlib_module(name):
    return canonical_module(name) in STDLIB_MODULES


def _sahl_equal(a, b):
    """مساواة سهل (صح != 1) لقوائم المكتبة — بايثون بتساويهم."""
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


def _list_items(args, name, line):
    _need(args, 1, 2, name, line)
    if not isinstance(args[0], (list, str)):
        raise SahlError(f"الدالة «{name}» بتاخد قائمة، جالها "
                        f"{type(args[0]).__name__}", line)
    return list(args[0])


def _list_sum(args, name, line):
    # زي SahlRT.sum في APK وزي صح + 1 في اللغة: المنطقي بيتحسب
    # 1/0، وغير الأرقام خطأ عربي (مش تسرب TypeError)
    total = 0
    for item in _list_items(args, name, line):
        if not isinstance(item, (int, float)):
            raise SahlError(f"«{name}» بيجمع أرقام بس", line)
        total += item
    return total


def _sort_key(value):
    if isinstance(value, bool):
        return (2, int(value))
    if isinstance(value, (int, float)):
        return (0, value)
    return (1, to_text(value))


def _split_text(args, line):
    _need(args, 1, 2, "قسم", line)
    if len(args) == 1:
        return to_text(args[0]).split()
    sep = to_text(args[1])
    if sep == "":
        raise SahlError("«قسم» الفاصل ماينفعش يكون نص فاضي — "
                        "قسم(نص) من غير فاصل بتقسم على المسافات", line)
    return to_text(args[0]).split(sep)


def _chat_title(value):
    s = " ".join(to_text(value).split())
    return s[:42].rstrip() + "…" if len(s) > 42 else s


# ---------------- مساعدات تحقق (الوحدات الجديدة) ----------------

def _need(args, lo, hi, name, line):
    if not lo <= len(args) <= hi:
        want = str(lo) if lo == hi else f"من {lo} لـ {hi}"
        raise SahlError(f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                        line)


def _text(args, i, name, line):
    if not isinstance(args[i], str):
        raise SahlError(f"الدالة «{name}» مستنية نص في القيمة رقم {i + 1}، "
                        f"جالها {type(args[i]).__name__}", line)
    return args[i]


def _num(args, i, name, line):
    v = args[i]
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise SahlError(f"الدالة «{name}» مستنية رقم في القيمة رقم {i + 1}",
                        line)
    return v


def _both(fn, *names):
    """نفس الدالة بأسماء عربي وإنجليزي."""
    return {name: fn for name in names}


# ---------------- جيسون (JSON) ----------------

def _json_parse(a, line):
    _need(a, 1, 1, "حلل_جيسون", line)
    text = _text(a, 0, "حلل_جيسون", line)
    try:
        return _json.loads(text)
    except ValueError as e:
        raise SahlError(f"نص جيسون غلط: {e}", line)


def _jsonable(value, line, name):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, list):
        return [_jsonable(v, line, name) for v in value]
    from .builtins import SahlSet
    if isinstance(value, SahlSet):
        # طقم -> مصفوفة جيسون بترتيب أول ظهور (زي Java)
        return [_jsonable(v, line, name) for v in value.items]
    if is_result(value):
        # نتيجة بتتسلسل نضيفة: {"ناجح": صح، "القيمة": ...}
        key = "القيمة" if value["ناجح"] else "الخطأ"
        return {"ناجح": value["ناجح"],
                key: _jsonable(value[key], line, name)}
    if isinstance(value, dict):
        return {to_text(k): _jsonable(v, line, name)
                for k, v in value.items()
                if not (isinstance(k, str) and k.startswith("__"))}
    if type(value).__name__ == "SahlEnumValue":
        return value.member
    if type(value).__name__ == "SahlInstance":
        # تسلسل تلقائي: حقول النسخة (صنف_بيانات أو صنف عادي) متداخلة
        return {k: _jsonable(v, line, name)
                for k, v in value.fields.items()}
    raise SahlError(f"الدالة «{name}» مش قادرة تحول القيمة دي لجيسون "
                    f"({type(value).__name__})", line)


def _json_stringify(a, line):
    _need(a, 1, 2, "الى_جيسون", line)
    pretty = bool(a[1]) if len(a) > 1 else False
    return _json.dumps(_jsonable(a[0], line, "الى_جيسون"),
                       ensure_ascii=False,
                       indent=2 if pretty else None,
                       separators=None if pretty else (", ", ": "))


def _json_is(a, line):
    _need(a, 1, 1, "هل_جيسون", line)
    if not isinstance(a[0], str):
        return False
    try:
        _json.loads(a[0])
        return True
    except ValueError:
        return False


def _json_get(a, line):
    _need(a, 2, 3, "قيمة_جيسون", line)
    path = _text(a, 1, "قيمة_جيسون", line)
    default = a[2] if len(a) > 2 else None
    cur = a[0]
    for part in path.split("."):
        if part == "":
            continue
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.lstrip("-").isdigit() \
                and -len(cur) <= int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return default
    return cur


# ---------------- تعبيرات نمطية (regex) ----------------

def _compile(a, i, name, line):
    pattern = _text(a, i, name, line)
    try:
        return re.compile(pattern)
    except re.error as e:
        raise SahlError(f"نمط تعبيري غلط «{pattern}»: {e}", line)


def _match_dict(m):
    if m is None:
        return None
    return {"النص": m.group(0), "text": m.group(0),
            "البداية": m.start(), "start": m.start(),
            "النهاية": m.end(), "end": m.end(),
            "المجموعات": list(m.groups()), "groups": list(m.groups())}


def _re_search(a, line):
    _need(a, 2, 2, "ابحث_بنمط", line)
    return _match_dict(_compile(a, 0, "ابحث_بنمط", line)
                       .search(_text(a, 1, "ابحث_بنمط", line)))


def _re_match(a, line):
    _need(a, 2, 2, "طابق_نمط", line)
    return _compile(a, 0, "طابق_نمط", line).fullmatch(
        _text(a, 1, "طابق_نمط", line)) is not None


def _re_findall(a, line):
    _need(a, 2, 2, "كل_المطابقات", line)
    found = _compile(a, 0, "كل_المطابقات", line).findall(
        _text(a, 1, "كل_المطابقات", line))
    return [list(x) if isinstance(x, tuple) else x for x in found]


def _re_replace(a, line):
    _need(a, 3, 4, "استبدل_بنمط", line)
    count = int(_num(a, 3, "استبدل_بنمط", line)) if len(a) > 3 else 0
    if count < 0:
        raise SahlError("الدالة «استبدل_بنمط» عدد الاستبدالات مايكونش سالب",
                        line)
    return _compile(a, 0, "استبدل_بنمط", line).sub(
        _text(a, 2, "استبدل_بنمط", line),
        _text(a, 1, "استبدل_بنمط", line), count=count)


def _re_split(a, line):
    _need(a, 2, 2, "قسم_بنمط", line)
    return _compile(a, 0, "قسم_بنمط", line).split(
        _text(a, 1, "قسم_بنمط", line))


# ---------------- تشفير وبصمات (crypto) ----------------

_HASH_ALGOS = ("sha256", "sha512", "sha1", "md5")


def _hash(a, line):
    # بصمة(عنوان، دالة) / بصمة() = بصمة حيوية (wave4)؛
    # بصمة(نص، خوارزمية?) = هاش تشفير — الدلالة القديمة محفوظة.
    # المفسر مفيهوش بصمة جهاز: الدالة بتستلم (غلط، سبب) بصراحة.
    _fn = a[-1] if a else None
    if not a or type(_fn).__name__ == "SahlFunction" or \
            (isinstance(_fn, tuple) and _fn and _fn[0] == "builtin"):
        if _fn is not None and (type(_fn).__name__ == "SahlFunction" or
                                isinstance(_fn, tuple)):
            return ("__sahl_call__", _fn,
                    [False, "البصمة الحيوية بتشتغل في الـAPK بس "
                            "(المفسر مفيهوش بصمة جهاز)"], line)
        return False
    _need(a, 1, 2, "بصمة", line)
    text = _text(a, 0, "بصمة", line)
    algo = _text(a, 1, "بصمة", line).lower() if len(a) > 1 else "sha256"
    if algo not in _HASH_ALGOS:
        raise SahlError(f"خوارزمية بصمة مش مدعومة «{algo}» — "
                        f"المتاح: {'، '.join(_HASH_ALGOS)}", line)
    return hashlib.new(algo, text.encode("utf-8")).hexdigest()


def _hmac(a, line):
    _need(a, 2, 2, "توقيع", line)
    key = _text(a, 0, "توقيع", line).encode("utf-8")
    msg = _text(a, 1, "توقيع", line).encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def _hash_equals(a, line):
    _need(a, 2, 2, "قارن_بصمة", line)
    return hmac.compare_digest(_text(a, 0, "قارن_بصمة", line),
                               _text(a, 1, "قارن_بصمة", line))


def _b64_encode(a, line):
    _need(a, 1, 1, "الى_اساس64", line)
    return base64.b64encode(
        _text(a, 0, "الى_اساس64", line).encode("utf-8")).decode("ascii")


def _b64_decode(a, line):
    _need(a, 1, 1, "من_اساس64", line)
    text = _text(a, 0, "من_اساس64", line)
    try:
        return base64.b64decode(text, validate=True).decode("utf-8")
    except (binascii.Error, ValueError, UnicodeDecodeError):
        raise SahlError("نص أساس64 (base64) غلط ومش قابل للفك", line)


def _random_token(a, line):
    _need(a, 0, 1, "رمز_عشوائي", line)
    n = int(_num(a, 0, "رمز_عشوائي", line)) if a else 16
    if not 1 <= n <= 512:
        raise SahlError("الدالة «رمز_عشوائي» الطول لازم يكون من 1 لـ 512",
                        line)
    return secrets.token_hex(n)


def _uuid(a, line):
    _need(a, 0, 0, "معرف_فريد", line)
    return str(uuid.uuid4())


# ---------------- وقت أغنى ----------------

def _now():
    return datetime.datetime.now()


def _timestamp(a, line):
    _need(a, 0, 0, "طابع_زمني", line)
    return int(_now().timestamp())


def _from_timestamp(a, line):
    _need(a, 1, 1, "تاريخ_من_طابع", line)
    ts = _num(a, 0, "تاريخ_من_طابع", line)
    try:
        dt = datetime.datetime.fromtimestamp(ts)
    except (OverflowError, OSError, ValueError):
        raise SahlError(f"طابع زمني بره النطاق المعقول: {ts}", line)
    return {"سنة": dt.year, "شهر": dt.month, "يوم": dt.day,
            "ساعة": dt.hour, "دقيقة": dt.minute, "ثانية": dt.second,
            "يوم_الاسبوع": dt.weekday(),  # 0 = الاثنين (اتفاق بايثون)
            "year": dt.year, "month": dt.month, "day": dt.day,
            "hour": dt.hour, "minute": dt.minute, "second": dt.second}


def _format_timestamp(a, line):
    _need(a, 1, 2, "نسق_طابع", line)
    ts = _num(a, 0, "نسق_طابع", line)
    fmt = _text(a, 1, "نسق_طابع", line) if len(a) > 1 else "%Y-%m-%d %H:%M:%S"
    try:
        return datetime.datetime.fromtimestamp(ts).strftime(fmt)
    except (OverflowError, OSError, ValueError):
        raise SahlError(f"طابع زمني بره النطاق المعقول: {ts}", line)


def _parse_date(a, line):
    _need(a, 1, 2, "حلل_تاريخ", line)
    text = _text(a, 0, "حلل_تاريخ", line).strip()
    fmts = [_text(a, 1, "حلل_تاريخ", line)] if len(a) > 1 else [
        "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
        "%d/%m/%Y", "%d-%m-%Y"]
    for fmt in fmts:
        try:
            dt = datetime.datetime.strptime(text, fmt)
            return int(dt.timestamp())
        except ValueError:
            continue
    raise SahlError(f"مش قادر أحلل التاريخ «{text}» — جرب صيغة "
                    f"2026-12-23 أو 2026-12-23 10:30", line)


def _add_to_timestamp(a, line, seconds_per, name):
    _need(a, 2, 2, name, line)
    return int(_num(a, 0, name, line)
               + _num(a, 1, name, line) * seconds_per)


def _timestamp_diff(a, line):
    _need(a, 2, 2, "فرق_طابعين", line)
    return int(_num(a, 0, "فرق_طابعين", line)
               - _num(a, 1, "فرق_طابعين", line))


# ---------------- شبكة (HTTP helpers) ----------------

def _url_encode(a, line):
    _need(a, 1, 1, "شفر_رابط", line)
    return urllib.parse.quote(_text(a, 0, "شفر_رابط", line), safe="")


def _url_decode(a, line):
    _need(a, 1, 1, "فك_رابط", line)
    return urllib.parse.unquote(_text(a, 0, "فك_رابط", line))


def _parse_url(a, line):
    _need(a, 1, 1, "حلل_رابط", line)
    url = _text(a, 0, "حلل_رابط", line)
    parts = urllib.parse.urlparse(url)
    if not parts.scheme or not parts.netloc:
        raise SahlError(f"رابط غلط «{url}» — لازم يبدأ بـ https:// أو http://",
                        line)
    query = {k: v[0] if len(v) == 1 else v
             for k, v in urllib.parse.parse_qs(parts.query).items()}
    return {"المخطط": parts.scheme, "scheme": parts.scheme,
            "المضيف": parts.hostname or "", "host": parts.hostname or "",
            "المنفذ": parts.port, "port": parts.port,
            "المسار": parts.path, "path": parts.path,
            "الاستعلام": query, "query": query,
            "الجزء": parts.fragment, "fragment": parts.fragment}


def _query_string(a, line):
    _need(a, 1, 1, "سلسلة_استعلام", line)
    if not isinstance(a[0], dict):
        raise SahlError("الدالة «سلسلة_استعلام» مستنية قاموس معاملات", line)
    return urllib.parse.urlencode(
        {to_text(k): to_text(v) for k, v in a[0].items()})


def _build_url(a, line):
    _need(a, 1, 2, "ابن_رابط", line)
    base = _text(a, 0, "ابن_رابط", line)
    if not urllib.parse.urlparse(base).scheme:
        raise SahlError(f"رابط أساسي غلط «{base}» — لازم يبدأ بـ https://",
                        line)
    if len(a) > 1 and a[1]:
        qs = _query_string([a[1]], line)
        base += ("&" if "?" in base else "?") + qs
    return base


def _http_request(a, line):
    """طلب_ويب(طريقة، رابط، جسم؟، ترويسات؟) -> قاموس حالة/نص/ترويسات.

    أخطاء HTTP (404/500...) بترجع في القاموس مش بترمي؛ اللي بيرمي
    هو فشل الاتصال نفسه أو رابط/طريقة غلط.
    """
    _need(a, 2, 4, "طلب_ويب", line)
    method = _text(a, 0, "طلب_ويب", line).upper()
    if method not in ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"):
        raise SahlError(f"طريقة HTTP مش مدعومة «{method}»", line)
    url = _text(a, 1, "طلب_ويب", line)
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        raise SahlError(f"رابط غلط «{url}» — لازم http:// أو https://", line)
    body = a[2] if len(a) > 2 else None
    headers = {"User-Agent": "Sahl/1.0"}
    if len(a) > 3 and a[3] is not None:
        if not isinstance(a[3], dict):
            raise SahlError("الدالة «طلب_ويب» الترويسات لازم تكون قاموس",
                            line)
        headers.update({to_text(k): to_text(v) for k, v in a[3].items()})
    data = None
    if body is not None:
        if isinstance(body, (dict, list)):
            data = _json.dumps(_jsonable(body, line, "طلب_ويب"),
                               ensure_ascii=False).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")
        else:
            data = to_text(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            status, raw, resp_headers = resp.status, resp.read(), resp.headers
    except urllib.error.HTTPError as e:
        status, raw, resp_headers = e.code, e.read(), e.headers
    except (urllib.error.URLError, OSError) as e:
        raise SahlError(f"مش قادر أوصل للرابط «{url}»: {e}", line)
    text = raw.decode("utf-8", "replace")
    return {"الحالة": status, "status": status,
            "النص": text, "body": text,
            "ناجح": 200 <= status < 300, "ok": 200 <= status < 300,
            "الترويسات": dict(resp_headers.items()) if resp_headers else {},
            "headers": dict(resp_headers.items()) if resp_headers else {}}


def _http_get_json(a, line):
    _need(a, 1, 2, "اجلب_جيسون", line)
    resp = _http_request(["GET", a[0], None] + ([a[1]] if len(a) > 1 else []),
                         line)
    if not resp["ok"]:
        raise SahlError(f"طلب الجيسون فشل بحالة {resp['status']}", line)
    return _json_parse([resp["body"]], line)


def _http_post_json(a, line):
    _need(a, 2, 3, "ارسل_جيسون", line)
    resp = _http_request(["POST", a[0], a[1]]
                         + ([a[2]] if len(a) > 2 else []), line)
    if not resp["ok"]:
        raise SahlError(f"إرسال الجيسون فشل بحالة {resp['status']}", line)
    return _json_parse([resp["body"]], line) if resp["body"].strip() else None


# ---------------- توثيق مختصر (LSP hover/completion) ----------------

MODULE_DOCS = {
    "رياضيات": "مكتبة الرياضيات: جذر، قوة، جيب/جيب_تمام/ظل، "
                "لوغاريتم، اسي، وتر، عشوائي، ثابتا باي/أويلر…",
    "نصوص": "مكتبة النصوص: قسم، وصل، كبير، صغير، استبدل…",
    "قوائم": "مكتبة القوائم: رتب، اعكس، مجموع، متوسط…",
    "وقت": "مكتبة الوقت والتاريخ: الان، تاريخ، طابع_زمني، حلل_تاريخ…",
    "تصميم": "توكنات التصميم الهادي: مسافة_تصميم، حجم_خط، لون_هادي",
    "محادثة": "أدوات المحادثة: عنوان_محادثة، كلمات_مفتاحية",
    "جيسون": "JSON: حلل_جيسون، الى_جيسون، هل_جيسون، قيمة_جيسون",
    "تعبيرات": "تعبيرات نمطية (regex): ابحث_بنمط، طابق_نمط، كل_المطابقات…",
    "تشفير": "بصمات وتوقيع: بصمة، توقيع، الى_اساس64، رمز_عشوائي، معرف_فريد",
    "شبكة": "HTTP: طلب_ويب، اجلب_جيسون، ارسل_جيسون، حلل_رابط، ابن_رابط…",
    "ذكاء_اصطناعي": "عميل OpenAI-compatible: اعداد_ذكاء، محادثة_ذكاء، "
                    "محادثة_ذكاء_متدفقة، أداة_ذكاء + محادثة_ذكاء_بأدوات، "
                    "تضمين_ذكاء، نماذج_ذكاء، تقدير_رموز/قص_محادثة "
                    "(المفتاح من تخزين آمن/بيئة بس)",
}

FUNCTION_DOCS = {
    "جيب": "جيب(راديان) — جيب الزاوية sin (بالراديان، حول_لراديان للدرجات)",
    "جيب_تمام": "جيب_تمام(راديان) — جيب تمام الزاوية cos",
    "ظل": "ظل(راديان) — ظل الزاوية tan",
    "قوس_جيب": "قوس_جيب(قيمة -1..1) — الزاوية بالراديان asin",
    "قوس_جيب_تمام": "قوس_جيب_تمام(قيمة -1..1) — الزاوية بالراديان acos",
    "قوس_ظل": "قوس_ظل(قيمة) — الزاوية بالراديان atan",
    "قوس_ظل2": "قوس_ظل2(ص، س) — زاوية النقطة (س، ص) بالراديان atan2",
    "جيب_زائدي": "جيب_زائدي(قيمة) — sinh",
    "جيب_تمام_زائدي": "جيب_تمام_زائدي(قيمة) — cosh",
    "ظل_زائدي": "ظل_زائدي(قيمة) — tanh",
    "لوغاريتم": "لوغاريتم(قيمة، أساس؟) — طبيعي ln، أو بأساس: لوغاريتم(8، 2) = 3",
    "لوغاريتم10": "لوغاريتم10(قيمة) — لوغاريتم عشري log10",
    "لوغاريتم2": "لوغاريتم2(قيمة) — لوغاريتم ثنائي log2",
    "اسي": "اسي(قيمة) — الأس الطبيعي e^قيمة (أسي نفسها)",
    "جذر_تكعيبي": "جذر_تكعيبي(قيمة) — يقبل السالب: جذر_تكعيبي(-8) = -2",
    "وتر": "وتر(أ، ب) — طول الوتر sqrt(أ²+ب²) من غير فيض وسيط",
    "حول_لدرجات": "حول_لدرجات(راديان) — تحويل لدرجات",
    "حول_لراديان": "حول_لراديان(درجات) — تحويل لراديان",
    "حلل_جيسون": "حلل_جيسون(نص) — يحول نص JSON لقيمة سهل (قاموس/قائمة/…)",
    "json_parse": "json_parse(text) — parse JSON text into a Sahl value",
    "الى_جيسون": "الى_جيسون(قيمة، جميل؟) — يحول قيمة سهل لنص JSON",
    "json_stringify": "json_stringify(value, pretty?) — value to JSON text",
    "هل_جيسون": "هل_جيسون(نص) — صح لو النص JSON سليم",
    "قيمة_جيسون": "قيمة_جيسون(قيمة، \"أ.ب.0\"، افتراضي؟) — قيمة بمسار نقطي",
    "ابحث_بنمط": "ابحث_بنمط(نمط، نص) — أول مطابقة كقاموس أو فاضي",
    "طابق_نمط": "طابق_نمط(نمط، نص) — صح لو النص كله بيطابق النمط",
    "كل_المطابقات": "كل_المطابقات(نمط، نص) — قائمة كل المطابقات",
    "استبدل_بنمط": "استبدل_بنمط(نمط، نص، بديل، عدد؟) — استبدال بالنمط",
    "قسم_بنمط": "قسم_بنمط(نمط، نص) — تقسيم النص بالنمط",
    "بصمة": "بصمة(نص، خوارزمية؟) — بصمة sha256 (أو sha512/sha1/md5) كنص سداسي",
    "hash_text": "hash_text(text, algo?) — hex digest, sha256 by default",
    "توقيع": "توقيع(مفتاح، نص) — توقيع HMAC-SHA256 سداسي",
    "قارن_بصمة": "قارن_بصمة(أ، ب) — مقارنة آمنة زمنياً لبصمتين",
    "الى_اساس64": "الى_اساس64(نص) — ترميز base64",
    "من_اساس64": "من_اساس64(نص) — فك base64",
    "رمز_عشوائي": "رمز_عشوائي(بايتات؟) — رمز عشوائي آمن سداسي",
    "معرف_فريد": "معرف_فريد() — UUID4 كنص",
    "طابع_زمني": "طابع_زمني() — ثواني من 1970 لدلوقتي",
    "تاريخ_من_طابع": "تاريخ_من_طابع(طابع) — قاموس سنة/شهر/يوم/ساعة/دقيقة/ثانية",
    "نسق_طابع": "نسق_طابع(طابع، صيغة؟) — تنسيق طابع زمني كنص",
    "حلل_تاريخ": "حلل_تاريخ(نص، صيغة؟) — نص تاريخ (2026-12-23) لطابع زمني",
    "طلب_ويب": "طلب_ويب(طريقة، رابط، جسم؟، ترويسات؟) — قاموس حالة/نص/ناجح/ترويسات",
    "http_request": "http_request(method, url, body?, headers?) — status/body/ok/headers",
    "اجلب_جيسون": "اجلب_جيسون(رابط) — GET ويحلل الرد كـ JSON",
    "ارسل_جيسون": "ارسل_جيسون(رابط، قيمة) — POST JSON ويحلل الرد",
    "حلل_رابط": "حلل_رابط(رابط) — قاموس مخطط/مضيف/مسار/استعلام",
    "ابن_رابط": "ابن_رابط(أساس، معاملات؟) — رابط كامل بسلسلة استعلام",
    "شفر_رابط": "شفر_رابط(نص) — ترميز URL",
    "فك_رابط": "فك_رابط(نص) — فك ترميز URL",
    "اعداد_ذكاء": "اعداد_ذكاء({رابط_أساسي، نموذج، مفتاح_آمن؟، متغير_بيئة؟}) "
                   "— إعدادات مطبعة من غير المفتاح نفسه",
    "ai_config": "ai_config({base_url, model, secure_key?, env_var?}) — "
                 "normalized config, never contains the key",
    "محادثة_ذكاء": "محادثة_ذكاء(اعداد، رسائل) — رد كامل + استخدام رموز، "
                   "مع إعادة محاولة وتراجع أسي",
    "ai_chat": "ai_chat(config, messages) — completion + token usage",
    "محادثة_ذكاء_متدفقة": "محادثة_ذكاء_متدفقة(اعداد، رسائل، دالة(جزء)?) "
                          "— تدفق SSE جزء جزء",
    "ai_chat_stream": "ai_chat_stream(config, messages, on_chunk?) — SSE",
    "هل_ذكاء_جاهز": "هل_ذكاء_جاهز(اعداد?) — صح لو فيه نموذج ومفتاح محفوظ",
    "أداة_ذكاء": "أداة_ذكاء(اسم_لاتيني، وصف، معاملات؟، دالة؟) — تعريف "
                  "أداة يناديها النموذج وتنفذها سهل محلياً",
    "ai_tool": "ai_tool(name, description, params?, fn?) — tool spec",
    "محادثة_ذكاء_بأدوات": "محادثة_ذكاء_بأدوات(اعداد، رسائل، أدوات، "
                           "جولات؟) — حلقة نداء أدوات + سجل_أدوات",
    "ai_chat_tools": "ai_chat_tools(config, messages, tools, rounds?)",
    "تضمين_ذكاء": "تضمين_ذكاء(اعداد، نص/قائمة) — متجهات /embeddings "
                   "من المزود (نموذج_تضمين)",
    "ai_embed": "ai_embed(config, text|list) — provider embeddings",
    "نماذج_ذكاء": "نماذج_ذكاء(اعداد?) — نماذج المزود من /models",
    "ai_models": "ai_models(config?) — provider model list",
    "تقدير_رموز": "تقدير_رموز(نص/رسائل) — تقدير تقريبي مش عدّاد مزود",
    "estimate_tokens": "estimate_tokens(text|messages) — rough estimate",
    "قص_محادثة": "قص_محادثة(رسائل، حد_رموز) — نظام + أحدث ما يكفي",
    "trim_messages": "trim_messages(messages, max_tokens)",
    "تشابه_متجهات": "تشابه_متجهات(أ، ب) — جيب تمام -1..1",
    "cosine_similarity": "cosine_similarity(a, b) — -1..1",
    "نفذ_جافاسكربت": "نفذ_جافاسكربت(متصفح، كود، دالة_نتيجة؟) — تنفيذ "
                      "في الصفحة ونتيجة JSON راجعة (APK)",
    "eval_js": "eval_js(browser, js, on_result?) — WebView eval",
    "نص_الصفحة": "نص_الصفحة(متصفح، دالة(نص)) — نص الصفحة المقروء",
    "page_text": "page_text(browser, on_text) — extracted page text",
    "وضع_قراءة": "وضع_قراءة(متصفح، شغال؟) — عرض قراءة نظيف للنص",
    "reader_mode": "reader_mode(browser, on?) — clean reading view",
    "اذونات_ويب": "اذونات_ويب(متصفح، كاميرا/ميكروفون/موقع، سماح؟) — "
                   "الرفض هو الافتراضي",
    "web_permissions": "web_permissions(browser, kind, allow?) — "
                       "deny by default",
    "مقبس_ويب": "مقبس_ويب(رابط، خيارات/دالة_رسالة?) — عميل WebSocket "
                "(ابعت_مقبس/استقبل_مقبس/اقفل_مقبس/حالة_مقبس)",
    "websocket": "websocket(url, options/on_message?) — WebSocket client",
}


MODULE_DOCS.update(WAVE7_MODULE_DOCS)
FUNCTION_DOCS.update(WAVE7_FUNCTION_DOCS)
MODULE_DOCS.update(WAVE8_MODULE_DOCS)
FUNCTION_DOCS.update(WAVE8_FUNCTION_DOCS)


def make_modules(call_value=None):
    """قاموس {اسم المكتبة: {اسم الدالة: callable(args, line)}}."""
    def num1(f):
        return lambda a, line: f(float(a[0]))

    def _sqrt(a, line):
        if not a or not isinstance(a[0], (int, float)) or \
                isinstance(a[0], bool):
            raise SahlError("«جذر» بتاخد رقم واحد: جذر(9) = 3", line)
        if a[0] < 0:
            raise SahlError(
                "«جذر» لعدد سالب مالهاش ناتج حقيقي — جذر(-1) مش رقم "
                "حقيقي", line)
        return math.sqrt(float(a[0]))

    def _power(a, line):
        result = float(a[0]) ** float(a[1])
        if isinstance(result, complex):
            raise SahlError(
                "«قوة» لعدد سالب بأس كسري مالهاش ناتج حقيقي", line)
        return result

    # موجة 40: مثلثات ولوغاريتمات (كانت فجوة جذرية — stdlib كانت
    # بتحسب لوغاريتم2 بالتنصيف وجيب بتقريب). نفس الدلالات ورسائل
    # الخطأ في SahlRT.java: رقم حقيقي منتهي بس (المنطقي والنص
    # مرفوضين)، ونطاق معرف، وناتج منتهي — مفيش NaN/Infinity
    # بيتسرب للمستخدم لا في المفسر ولا في APK.
    def _math(name, fn, lo=1, hi=1, domain=None):
        def run(a, line):
            if not lo <= len(a) <= hi or any(
                    not isinstance(v, (int, float))
                    or isinstance(v, bool) or not math.isfinite(v)
                    for v in a):
                raise SahlError(
                    f"«{name}» بتاخد "
                    + ("رقم واحد بس" if hi == 1 else
                       "رقم أو رقمين" if lo == 1 else "رقمين بس"),
                    line)
            if domain is not None:
                problem = domain([float(v) for v in a])
                if problem:
                    raise SahlError(problem, line)
            try:
                result = fn(*[float(v) for v in a])
            except OverflowError:
                raise SahlError(
                    f"«{name}» الناتج كبير قوي (أكبر من أكبر رقم)",
                    line)
            except ValueError:
                raise SahlError(
                    f"«{name}» مالهاش ناتج حقيقي للقيم دي", line)
            if not math.isfinite(result):
                raise SahlError(
                    f"«{name}» الناتج كبير قوي (أكبر من أكبر رقم)",
                    line)
            return result
        return run

    def _arc_domain(name):
        return lambda a: (
            f"«{name}» بتاخد رقم بين -1 و1 — بره النطاق ده مفيش "
            "زاوية حقيقية" if not -1 <= a[0] <= 1 else None)

    def _log_domain(name):
        def check(a):
            if a[0] <= 0:
                return (f"«{name}» لعدد صفر أو سالب مالهاش ناتج "
                        "حقيقي")
            if len(a) > 1 and (a[1] <= 0 or a[1] == 1):
                return "«لوغاريتم» الأساس لازم يكون موجب ومش 1"
            return None
        return check

    _exp = _math("اسي", math.exp)
    modules = {
        "رياضيات": {
            "جذر": _sqrt, "مطلق": num1(abs),
            "ارضية": num1(math.floor), "سقف": num1(math.ceil),
            "تقريب": lambda a, line: round(float(a[0])),
            "قوة": _power,
            "اكبر": lambda a, line: max(a), "اصغر": lambda a, line: min(a),
            "عشوائي": lambda a, line: random.randint(int(a[0]), int(a[1])) if len(a) > 1 else random.random(),
            # مثلثات بالراديان (حول_لراديان/حول_لدرجات للتحويل)
            "جيب": _math("جيب", math.sin),
            "جيب_تمام": _math("جيب_تمام", math.cos),
            "ظل": _math("ظل", math.tan),
            "قوس_جيب": _math("قوس_جيب", math.asin,
                              domain=_arc_domain("قوس_جيب")),
            "قوس_جيب_تمام": _math(
                "قوس_جيب_تمام", math.acos,
                domain=_arc_domain("قوس_جيب_تمام")),
            "قوس_ظل": _math("قوس_ظل", math.atan),
            "قوس_ظل2": _math("قوس_ظل2", math.atan2, lo=2, hi=2),
            "جيب_زائدي": _math("جيب_زائدي", math.sinh),
            "جيب_تمام_زائدي": _math("جيب_تمام_زائدي", math.cosh),
            "ظل_زائدي": _math("ظل_زائدي", math.tanh),
            # لوغاريتم طبيعي، وبأساس اختياري: لوغاريتم(8، 2) = 3
            "لوغاريتم": _math(
                "لوغاريتم",
                lambda x, base=math.e: math.log(x, base),
                lo=1, hi=2, domain=_log_domain("لوغاريتم")),
            "لوغاريتم10": _math("لوغاريتم10", math.log10,
                                 domain=_log_domain("لوغاريتم10")),
            "لوغاريتم2": _math("لوغاريتم2", math.log2,
                                domain=_log_domain("لوغاريتم2")),
            "اسي": _exp, "أسي": _exp,
            "جذر_تكعيبي": _math(
                "جذر_تكعيبي",
                getattr(math, "cbrt", lambda x: (
                    math.copysign(abs(x) ** (1 / 3), x)))),
            "وتر": _math("وتر", math.hypot, lo=2, hi=2),
            "حول_لدرجات": _math("حول_لدرجات", math.degrees),
            "حول_لراديان": _math("حول_لراديان", math.radians),
        },
        "نصوص": {
            "قسم": _split_text,
            "وصل": lambda a, line: to_text(a[1] if len(a) > 1 else "").join(to_text(x) for x in a[0]),
            "كبير": lambda a, line: to_text(a[0]).upper(),
            "صغير": lambda a, line: to_text(a[0]).lower(),
            "قص": lambda a, line: to_text(a[0]).strip(),
            "يحتوي": lambda a, line: to_text(a[1]) in to_text(a[0]),
            "استبدل": lambda a, line: to_text(a[0]).replace(to_text(a[1]), to_text(a[2])),
            "يبدأ_ب": lambda a, line: to_text(a[0]).startswith(to_text(a[1])),
            "ينتهي_ب": lambda a, line: to_text(a[0]).endswith(to_text(a[1])),
        },
        "قوائم": {
            # نفس دلالات طرق المجموعات: فرز مختلط الأنواع بمفتاح
            # سهل، مجموع أرقام بس (صح مش 1)، ومساواة سهل في فيه/شيل
            "رتب": lambda a, line: sorted(
                _list_items(a, "رتب", line), key=_sort_key),
            "اعكس": lambda a, line: list(
                reversed(_list_items(a, "اعكس", line))),
            "مجموع": lambda a, line: _list_sum(a, "مجموع", line),
            "متوسط": lambda a, line: (
                _list_sum(a, "متوسط", line) / len(a[0]) if a[0] else 0),
            "اول": lambda a, line: a[0][0] if a[0] else None,
            "اخر": lambda a, line: a[0][-1] if a[0] else None,
            "شيل": lambda a, line: [
                x for x in _list_items(a, "شيل", line)
                if not _sahl_equal(x, a[1])],
            "فيه": lambda a, line: any(
                _sahl_equal(x, a[1]) for x in _list_items(a, "فيه", line)),
        },

        "تصميم": {
            "مسافة_تصميم": lambda a, line: [4, 8, 12, 16, 24, 32][max(1, min(6, int(a[0]))) - 1],
            "حجم_خط": lambda a, line: {"صغير": 12, "caption": 12, "عنوان": 18,
                "title": 18, "كبير": 23, "display": 23}.get(to_text(a[0]), 15),
            "لون_هادي": lambda a, line: {
                ("خلفية", False): "#FBFBF9", ("خلفية", True): "#101010",
                ("سطح", False): "#FFFFFF", ("سطح", True): "#1A1A19",
                ("نص", False): "#1B1B19", ("نص", True): "#F2F2EF",
                ("خافت", False): "#6F6F6A", ("خافت", True): "#A6A6A0",
            }.get((to_text(a[0]), bool(a[1]) if len(a) > 1 else False),
                  "#8FC7B0" if len(a) > 1 and a[1] else "#256B57"),
        },
        "محادثة": {
            "عنوان_محادثة": lambda a, line: _chat_title(a[0]),
            "كلمات_مفتاحية": lambda a, line: list(dict.fromkeys(
                w for w in "".join(c if c.isalnum() or c.isspace() else " "
                                   for c in to_text(a[0])).split()
                if len(w) > 2 and w not in
                {"في", "من", "إلى", "على", "أن", "ما", "هو", "هي", "أنا",
                 "انت", "عايز", "عاوز", "لو", "مع", "ده", "دي"}))[:6],
        },
        "وقت": {
            "الان": lambda a, line: int(datetime.datetime.now().timestamp() * 1000),
            "تاريخ": lambda a, line: datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "سنة": lambda a, line: datetime.datetime.now().year,
            "شهر": lambda a, line: datetime.datetime.now().month,
            "يوم": lambda a, line: datetime.datetime.now().day,
            # ---- 1.0: وقت أغنى ----
            **_both(lambda a, line: _now().hour, "ساعة", "hour"),
            **_both(lambda a, line: _now().minute, "دقيقة", "minute"),
            **_both(lambda a, line: _now().second, "ثانية", "second"),
            **_both(_timestamp, "طابع_زمني", "timestamp"),
            **_both(_from_timestamp, "تاريخ_من_طابع", "from_timestamp"),
            **_both(_format_timestamp, "نسق_طابع", "format_timestamp"),
            **_both(_parse_date, "حلل_تاريخ", "parse_date"),
            **_both(lambda a, line: _add_to_timestamp(a, line, 1, "اضف_ثواني"),
                    "اضف_ثواني", "add_seconds"),
            **_both(lambda a, line: _add_to_timestamp(a, line, 86400, "اضف_ايام_لطابع"),
                    "اضف_ايام_لطابع", "add_days"),
            **_both(_timestamp_diff, "فرق_طابعين", "timestamp_diff"),
        },
        "جيسون": {
            **_both(_json_parse, "حلل_جيسون", "json_parse", "من_جيسون"),
            **_both(_json_stringify, "الى_جيسون", "json_stringify"),
            **_both(_json_is, "هل_جيسون", "is_json"),
            **_both(_json_get, "قيمة_جيسون", "json_get"),
        },
        "تعبيرات": {
            **_both(_re_search, "ابحث_بنمط", "regex_search"),
            **_both(_re_match, "طابق_نمط", "regex_match"),
            **_both(_re_findall, "كل_المطابقات", "regex_findall"),
            **_both(_re_replace, "استبدل_بنمط", "regex_replace"),
            **_both(_re_split, "قسم_بنمط", "regex_split"),
        },
        "تشفير": {
            **_both(_hash, "بصمة", "hash_text"),
            **_both(_hmac, "توقيع", "hmac_sign"),
            **_both(_hash_equals, "قارن_بصمة", "hash_equals"),
            **_both(_b64_encode, "الى_اساس64", "base64_encode"),
            **_both(_b64_decode, "من_اساس64", "base64_decode"),
            **_both(_random_token, "رمز_عشوائي", "random_token"),
            **_both(_uuid, "معرف_فريد", "uuid"),
        },
        "شبكة": {
            **_both(_http_request, "طلب_ويب", "http_request"),
            **_both(_http_get_json, "اجلب_جيسون", "http_get_json"),
            **_both(_http_post_json, "ارسل_جيسون", "http_post_json"),
            **_both(_parse_url, "حلل_رابط", "parse_url"),
            **_both(_build_url, "ابن_رابط", "build_url"),
            **_both(_query_string, "سلسلة_استعلام", "query_string"),
            **_both(_url_encode, "شفر_رابط", "url_encode"),
            **_both(_url_decode, "فك_رابط", "url_decode"),
        },
        "ذكاء_اصطناعي": {
            **_both(lambda a, line: _ai_network().normalize_ai_config(
                        a[0] if a else None, line)
                    if len(a) <= 1 else _need(a, 0, 1, "اعداد_ذكاء", line),
                    "اعداد_ذكاء", "ai_config"),
            **_both(lambda a, line: _ai_network().ai_chat(
                        a[0], a[1], line) if len(a) == 2
                    else _ai_network().ai_chat(None, a[0], line) if len(a) == 1
                    else _need(a, 1, 2, "محادثة_ذكاء", line),
                    "محادثة_ذكاء", "ai_chat"),
            **_both(lambda a, line: _ai_network().ai_chat_stream(
                        a[0], a[1], a[2] if len(a) > 2 else None,
                        line, call_value) if 2 <= len(a) <= 3
                    else _need(a, 2, 3, "محادثة_ذكاء_متدفقة", line),
                    "محادثة_ذكاء_متدفقة", "ai_chat_stream"),
            **_both(lambda a, line: _ai_network().ai_ready(a[0] if a else None, line)
                    if len(a) <= 1
                    else _need(a, 0, 1, "هل_ذكاء_جاهز", line),
                    "هل_ذكاء_جاهز", "ai_ready"),
            **_both(lambda a, line: _ai_network().make_ai_tool(
                        a[0], a[1], a[2] if len(a) > 2 else None,
                        a[3] if len(a) > 3 else None, line)
                    if 2 <= len(a) <= 4
                    else _need(a, 2, 4, "أداة_ذكاء", line),
                    "أداة_ذكاء", "ai_tool"),
            **_both(lambda a, line: _ai_network().ai_chat_tools(
                        a[0], a[1], a[2],
                        a[3] if len(a) > 3 else 5, line, call_value)
                    if 3 <= len(a) <= 4
                    else _need(a, 3, 4, "محادثة_ذكاء_بأدوات", line),
                    "محادثة_ذكاء_بأدوات", "ai_chat_tools"),
            **_both(lambda a, line: _ai_network().ai_embed(
                        a[0], a[1], line) if len(a) == 2
                    else _need(a, 2, 2, "تضمين_ذكاء", line),
                    "تضمين_ذكاء", "ai_embed"),
            **_both(lambda a, line: _ai_network().ai_models(
                        a[0] if a else None, line) if len(a) <= 1
                    else _need(a, 0, 1, "نماذج_ذكاء", line),
                    "نماذج_ذكاء", "ai_models"),
            **_both(lambda a, line: _ai_network().estimate_tokens(
                        a[0], line) if len(a) == 1
                    else _need(a, 1, 1, "تقدير_رموز", line),
                    "تقدير_رموز", "estimate_tokens"),
            **_both(lambda a, line: _ai_network().trim_messages(
                        a[0], a[1], line) if len(a) == 2
                    else _need(a, 2, 2, "قص_محادثة", line),
                    "قص_محادثة", "trim_messages"),
            **_both(lambda a, line: _ai_network().cosine_similarity(
                        a[0], a[1], line) if len(a) == 2
                    else _need(a, 2, 2, "تشابه_متجهات", line),
                    "تشابه_متجهات", "cosine_similarity"),
        },
    }
    # wave7: تقويم عربي يمتد «وقت» + ملفات/بيانات/صور/مستندات/حقن/حالة
    for mod_name, fns in make_wave7_modules(call_value).items():
        modules.setdefault(mod_name, {}).update(fns)
    # wave8: مناطق زمنية تمتد «وقت» + نتيجة/اختبار؛ انعكاس/تسلسل
    # بيكملهم المفسر ببيانات الأصناف (interpreter._install_wave8)
    for mod_name, fns in make_wave8_modules(call_value).items():
        modules.setdefault(mod_name, {}).update(fns)
    return modules
