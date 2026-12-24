"""موجة 16 — عمق مكتبة قياسية: بيانات وشبكة (wave3 of 12h mission).

مصدر الدلالات المشترك: المفسر يستخدم الدوال هنا مباشرة عبر
``make_wave16_builtins()``، والمترجم يولّد نداءات
``SahlWave16Data.<method>`` حسب ``WAVE16_ARITY``، ومرآة Java في
``runtime/com/sahl/runtime/SahlWave16Data.java`` (Java 8، من غير
اعتماد أندرويد — مجلد الملفات يتحقن بالانعكاس من ``init``).

المحاور (فجوات فوق الموجود فعلاً في wave7/8/12 وregistry):
- ملفات: نسخ/نقل/معلومات مفصلة/قائمة مفصلة/مجلد/بصمة ملف/
  أسطر/JSON في ملف — دايماً نسبي جوه مجلد التطبيق الخاص
  ($SAHL_FILES_DIR أو ./.sahl-files مفسراً، getFilesDir في APK)،
  مطلق وهروب «..» مرفوضين.
- JSON: جميل/مضغوط/مفاتيح مرتبة/دمج عميق/فرق مسارات/مساواة عميقة.
- HTTP بخيارات: مهلة/ترويسات/جسم JSON/تحويلات/حد بايت/كوكيز،
  ونسخة JSON كاملة، وحالة/اسم حالة، وخطة إعادة محاولة حتمية،
  وتحليل سلسلة استعلام وكوكيز من ترويسة.
- تواريخ: وقت نسبي عربي/مدة مقروءة/بداية ونهاية يوم وشهر/
  أيام عمل (عطلة مصر جمعة+سبت افتراضياً)/فرق ثواني.
- تعبيرات: أعلام i/m/s، مطابقة مفصلة، كل المطابقات بقاموس،
  استبدال $1 و${اسم}، تقسيم، مجموعات مسماة بصيغة Java (?<اسم>).
- تشفير: HMAC بخوارزمية + تحقق ثابت الوقت، PBKDF2، رمز آمن،
  مقارنة ثابتة، base64url.
- قاعدة جداول محلية: جداول/صفوف/استعلام بشروط مساواة وفرز وحد/
  تحديث/حذف/معاملات (بدء/تثبيت/تراجع) محفوظة JSON في مجلد
  التطبيق. دي مش SQL ولا SQLite — للـSQLite موجود احفظ_في_قاعدة
  وRoom؛ دي مخزن جداول بسيط عملية واحدة من غير فهارس ولا joins.
- سجل: مستويات عربية/إنجليزية + ترشيح + حلقة أخيرة + ملف سجل.
- اختبار: تأكد أكبر/أصغر/بين/نوع/فارغ + جاسوس نداءات.

حدود صريحة: طلب الشبكة حاجب (blocking) — في APK بيشتغل على
خيط خلفي داخلياً ويستنى النتيجة فمش بيوقع الشاشة، لكنه بيجمد
النداء لحد الرد/المهلة؛ للواجهة الحية استخدم اجلب_رابط بدالة رد.
مؤشرات التعبيرات بوحدات نصية (Java UTF-16 مقابل بايثون code
points — بيفرقوا بس مع رموز خارج BMP زي بعض الإيموجي).
"""
import base64
import binascii
import calendar as _calendar
import hashlib
import hmac as _hmac
import json as _json
import os
import re
import secrets
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

from .errors import SahlError

__all__ = ["WAVE16_ARITY", "make_wave16_builtins"]

MAX_FILE_BYTES = 20 * 1024 * 1024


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
        _err(f"«{name}» بتاخد نص، جالها «{_text(v)}»", line)
    return v


def _need_list(v, name, line=None):
    if not isinstance(v, list):
        _err(f"«{name}» بتاخد قائمة، جالها «{_text(v)}»", line)
    return v


def _need_dict(v, name, line=None):
    if not isinstance(v, dict):
        _err(f"«{name}» بتاخد قاموس، جالها «{_text(v)}»", line)
    return v


def _need_num(v, name, line=None):
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        _err(f"«{name}» بتاخد رقم، جالها «{_text(v)}»", line)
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


def _clean(v):
    if isinstance(v, float) and v == int(v) and abs(v) < 9e15:
        return int(v)
    return v


def _deep_copy(v):
    if isinstance(v, dict):
        return {k: _deep_copy(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_deep_copy(x) for x in v]
    from .builtins import SahlSet
    if isinstance(v, SahlSet):
        return SahlSet([_deep_copy(x) for x in v.items])
    return v


def deep_equal(a, b, line=None):
    """مساواة عميقة: قواميس/قوائم متداخلة، و1 يساوي 1.0."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) == float(b)
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        if set(a.keys()) != set(b.keys()):
            return False
        return all(deep_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(
            deep_equal(x, y) for x, y in zip(a, b))
    from .builtins import SahlSet
    if isinstance(a, SahlSet):
        return len(a.items) == len(b.items) and all(
            any(deep_equal(x, y) for y in b.items) for x in a.items)
    return a == b


# ---------------------------------------------------------------- JSON
def _json_number(v):
    if isinstance(v, int):
        return str(v)
    if v != v or v in (float("inf"), float("-inf")):
        _err("رقم مش صالح في جيسون (لانهاية/NaN)")
    if v == int(v) and abs(v) < 1e15:
        return f"{int(v)}.0"
    s = repr(float(v))
    if "e" in s or "E" in s:  # صيغة Java Double.toString
        mant, exp = re.split("[eE]", s)
        if "." not in mant:
            mant += ".0"
        return f"{mant}E{int(exp)}"
    return s


def _json_escape(s):
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\f":
            out.append("\\f")
        elif o < 0x20:
            out.append(f"\\u{o:04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _json_write(v, indent, sorted_keys, level=0, line=None):
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return _json_number(v)
    if isinstance(v, str):
        return _json_escape(v)
    pad = " " * (indent * (level + 1)) if indent else ""
    close_pad = " " * (indent * level) if indent else ""
    nl = "\n" if indent else ""
    sep = ", " if indent == 0 else ","
    if isinstance(v, list):
        if not v:
            return "[]"
        items = [_json_write(x, indent, sorted_keys, level + 1, line)
                 for x in v]
        if indent:
            return ("[" + nl + ",\n".join(pad + i for i in items)
                    + nl + close_pad + "]")
        return "[" + ",".join(items) + "]"
    if isinstance(v, dict):
        if not v:
            return "{}"
        keys = sorted(v.keys(), key=lambda k: _text(k)) \
            if sorted_keys else list(v.keys())
        items = []
        for k in keys:
            items.append(_json_escape(_text(k)) + (": " if indent else ":")
                         + _json_write(v[k], indent, sorted_keys,
                                       level + 1, line))
        if indent:
            return ("{" + nl + ",\n".join(pad + i for i in items)
                    + nl + close_pad + "}")
        return "{" + ",".join(items) + "}"
    _err(f"قيمة مش قابلة للتحويل لجيسون: «{_text(v)}»", line)


def json_pretty(v, indent=2, line=None):
    n = _need_int(indent, "جيسون_جميل", line, lo=0, hi=8)
    return _json_write(v, n if n else 0, False, line=line) \
        if n else _json_write(v, 0, False, line=line)


def json_compact(v, line=None):
    return _json_write(v, 0, False, line=line)


def json_sorted(v, line=None):
    """نص JSON مضغوط بمفاتيح مرتبة أبجدياً في كل المستويات."""
    return _json_write(v, 0, True, line=line)


def json_merge(a, b, line=None):
    """دمج عميق: القواميس بتندمج، وأي حاجة تانية التانية بتغلب."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = {k: _deep_copy(v) for k, v in a.items()}
        for k, v in b.items():
            out[k] = json_merge(out[k], v, line) if k in out \
                else _deep_copy(v)
        return out
    return _deep_copy(b)


def _diff(a, b, path, out):
    if deep_equal(a, b):
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=_text):
            p = f"{path}.{_text(k)}"
            if k not in a:
                out.append({"مسار": p, "نوع": "أضيف",
                            "قبل": None, "بعد": _deep_copy(b[k])})
            elif k not in b:
                out.append({"مسار": p, "نوع": "حذف",
                            "قبل": _deep_copy(a[k]), "بعد": None})
            else:
                _diff(a[k], b[k], p, out)
        return
    if isinstance(a, list) and isinstance(b, list):
        for i in range(max(len(a), len(b))):
            p = f"{path}[{i}]"
            if i >= len(a):
                out.append({"مسار": p, "نوع": "أضيف",
                            "قبل": None, "بعد": _deep_copy(b[i])})
            elif i >= len(b):
                out.append({"مسار": p, "نوع": "حذف",
                            "قبل": _deep_copy(a[i]), "بعد": None})
            else:
                _diff(a[i], b[i], p, out)
        return
    out.append({"مسار": path, "نوع": "تغير",
                "قبل": _deep_copy(a), "بعد": _deep_copy(b)})


def json_diff(a, b, line=None):
    """قائمة فروق بمسارات $.a.b[0] وأنواع أضيف/حذف/تغير."""
    out = []
    _diff(a, b, "$", out)
    return out


def _parse_json(text, name, line=None):
    try:
        return _json.loads(text)
    except (ValueError, TypeError):
        _err(f"«{name}»: نص جيسون غلط ومش قابل للتحليل", line)


# ---------------------------------------------------------------- ملفات
def _files_root():
    env = os.environ.get("SAHL_FILES_DIR")
    # realpath للجذر نفسه: لو فيه symlink في الطريق، المقارنة مع
    # المسار المحلول ماترفضش ملفات سليمة (زي canonical في Java)
    return os.path.realpath(env) if env else os.path.realpath(
        os.path.join(os.getcwd(), ".sahl-files"))


def _safe_path(name, fn, line=None, create_parent=False):
    if not isinstance(name, str) or not name.strip():
        _err(f"«{fn}» مستنية اسم ملف نصي مش فاضي", line)
    if "\x00" in name:
        _err(f"اسم الملف فيه حرف ممنوع: {name!r}", line)
    if os.path.isabs(name) or re.match(r"^[A-Za-z]:", name) \
            or name.startswith("\\\\"):
        _err(f"مسار مطلق مرفوض «{name}» — ملفات سهل نسبية جوه "
             "مجلد التطبيق الخاص بس", line)
    root = _files_root()
    full = os.path.realpath(os.path.join(root, name.replace("\\", "/")))
    if full != root and not full.startswith(root + os.sep):
        _err(f"المسار «{name}» بيهرب بره مجلد التطبيق الخاص — مرفوض",
             line)
    if create_parent:
        os.makedirs(os.path.dirname(full) or root, exist_ok=True)
    return full


def _rel(full):
    return os.path.relpath(full, _files_root()).replace(os.sep, "/")


def copy_file(src, dst, line=None):
    s = _safe_path(_need_text(src, "نسخ_ملف", line), "نسخ_ملف", line)
    d = _safe_path(_need_text(dst, "نسخ_ملف", line), "نسخ_ملف", line,
                   create_parent=True)
    if not os.path.isfile(s):
        _err(f"«نسخ_ملف»: الملف «{src}» مش موجود", line)
    if os.path.isdir(d):
        _err(f"«نسخ_ملف»: الهدف «{dst}» مجلد مش ملف", line)
    if os.path.getsize(s) > MAX_FILE_BYTES:
        _err("«نسخ_ملف»: الملف أكبر من حد 20MB", line)
    shutil.copyfile(s, d)
    return True


def move_file(src, dst, line=None):
    s = _safe_path(_need_text(src, "انقل_ملف", line), "انقل_ملف", line)
    d = _safe_path(_need_text(dst, "انقل_ملف", line), "انقل_ملف", line,
                   create_parent=True)
    if not os.path.exists(s):
        _err(f"«انقل_ملف»: «{src}» مش موجود", line)
    if os.path.isdir(d) and os.path.isfile(s):
        _err(f"«انقل_ملف»: الهدف «{dst}» مجلد مش ملف", line)
    if os.path.exists(d):
        if os.path.isdir(d):
            shutil.rmtree(d)
        else:
            os.remove(d)
    shutil.move(s, d)
    return True


def file_info(name, line=None):
    full = _safe_path(_need_text(name, "معلومات_ملف_مفصلة", line),
                      "معلومات_ملف_مفصلة", line)
    exists = os.path.exists(full)
    is_dir = os.path.isdir(full)
    return {
        "الاسم": os.path.basename(full.rstrip("/")) or _rel(full),
        "المسار": _rel(full) if full != _files_root() else ".",
        "موجود": exists,
        "مجلد": is_dir,
        "الحجم": 0 if (not exists or is_dir) else os.path.getsize(full),
        "تعديل_ملي": int(os.path.getmtime(full) * 1000) if exists else 0,
    }


def list_files_detailed(directory=".", line=None):
    full = _safe_path(_need_text(directory, "قائمة_ملفات_مفصلة", line),
                      "قائمة_ملفات_مفصلة", line)
    if not os.path.isdir(full):
        _err(f"«قائمة_ملفات_مفصلة»: «{directory}» مش مجلد موجود", line)
    out = []
    for entry in sorted(os.listdir(full)):
        p = os.path.join(full, entry)
        is_dir = os.path.isdir(p)
        out.append({"الاسم": entry, "مجلد": is_dir,
                    "الحجم": 0 if is_dir else os.path.getsize(p)})
    return out


def make_dir(name, line=None):
    full = _safe_path(_need_text(name, "مجلد_جديد", line),
                      "مجلد_جديد", line)
    if os.path.isdir(full):
        return False
    if os.path.exists(full):
        _err(f"«مجلد_جديد»: «{name}» موجود كملف مش مجلد", line)
    os.makedirs(full)
    return True


def is_dir(name, line=None):
    return os.path.isdir(_safe_path(
        _need_text(name, "هل_مجلد", line), "هل_مجلد", line))


_ALGOS = ("sha256", "sha512", "sha1", "md5")


def _algo(v, name, line=None):
    a = _need_text(v, name, line).strip().lower().replace("-", "")
    if a not in _ALGOS:
        _err(f"«{name}» خوارزمية مش مدعومة «{v}» — المتاح: "
             "sha256/sha512/sha1/md5", line)
    return a


def file_hash(name, algo="sha256", line=None):
    full = _safe_path(_need_text(name, "بصمة_ملف", line),
                      "بصمة_ملف", line)
    if not os.path.isfile(full):
        _err(f"«بصمة_ملف»: الملف «{name}» مش موجود", line)
    h = hashlib.new(_algo(algo, "بصمة_ملف", line))
    with open(full, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_file_lines(name, limit=None, line=None):
    full = _safe_path(_need_text(name, "اقرا_أسطر_ملف", line),
                      "اقرا_أسطر_ملف", line)
    if not os.path.isfile(full):
        _err(f"«اقرا_أسطر_ملف»: الملف «{name}» مش موجود", line)
    lim = None if limit is None else _need_int(
        limit, "اقرا_أسطر_ملف", line, lo=0)
    with open(full, "rb") as f:
        raw = f.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES:
        _err("«اقرا_أسطر_ملف»: الملف أكبر من حد 20MB", line)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        _err(f"«اقرا_أسطر_ملف»: «{name}» مش نص UTF-8", line)
    if text == "":
        return []
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines if lim is None else lines[:lim]


def write_json_file(name, value, pretty=True, line=None):
    full = _safe_path(_need_text(name, "اكتب_جيسون_ملف", line),
                      "اكتب_جيسون_ملف", line, create_parent=True)
    text = json_pretty(value, 2, line) if pretty else json_compact(
        value, line)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    return True


class _Missing:
    pass


_MISSING = _Missing()


def read_json_file(name, default=_MISSING, line=None):
    # default sentinel: النداء من غير قيمة تانية بيرمي لو الملف غايب؛
    # التمييز بيتم في غلاف المدمجات بعدد القيم (انظر _SPECS الخاص).
    full = _safe_path(_need_text(name, "اقرا_جيسون_ملف", line),
                      "اقرا_جيسون_ملف", line)
    if not os.path.isfile(full):
        if default is not _MISSING:
            return default
        _err(f"«اقرا_جيسون_ملف»: الملف «{name}» مش موجود", line)
    with open(full, encoding="utf-8") as f:
        return _parse_json(f.read(), "اقرا_جيسون_ملف", line)


# ---------------------------------------------------------------- HTTP
_STATUS_NAMES = {
    100: "Continue", 101: "Switching Protocols", 200: "OK",
    201: "Created", 202: "Accepted", 204: "No Content",
    301: "Moved Permanently", 302: "Found", 303: "See Other",
    304: "Not Modified", 307: "Temporary Redirect",
    308: "Permanent Redirect", 400: "Bad Request",
    401: "Unauthorized", 403: "Forbidden", 404: "Not Found",
    405: "Method Not Allowed", 408: "Request Timeout",
    409: "Conflict", 410: "Gone", 422: "Unprocessable Entity",
    429: "Too Many Requests", 500: "Internal Server Error",
    501: "Not Implemented", 502: "Bad Gateway",
    503: "Service Unavailable", 504: "Gateway Timeout",
}
_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")


def http_status_ok(code, line=None):
    n = _need_int(code, "هل_حالة_ناجحة", line)
    return 200 <= n < 300


def http_status_name(code, line=None):
    n = _need_int(code, "اسم_حالة_شبكة", line)
    return _STATUS_NAMES.get(n, "")


def retry_plan(attempts, base_ms=500, cap_ms=30000, line=None):
    """خطة تأخيرات إعادة محاولة أسّية حتمية (من غير عشوائية)."""
    n = _need_int(attempts, "خطة_إعادة_محاولة", line, lo=0, hi=100)
    base = _need_int(base_ms, "خطة_إعادة_محاولة", line, lo=0)
    cap = _need_int(cap_ms, "خطة_إعادة_محاولة", line, lo=0)
    return [min(cap, base * (2 ** i)) for i in range(n)]


def parse_query(text, line=None):
    """حلل سلسلة استعلام أو رابط كامل لقاموس؛ المتكرر بيبقى قائمة."""
    s = _need_text(text, "حلل_سلسلة_استعلام", line).strip()
    if "://" in s:
        s = urllib.parse.urlparse(s).query
    elif s.startswith("?"):
        s = s[1:]
    out = {}
    if not s:
        return out
    for pair in s.split("&"):
        if not pair:
            continue
        k, _, v = pair.partition("=")
        k = urllib.parse.unquote_plus(k)
        v = urllib.parse.unquote_plus(v)
        if k in out:
            if isinstance(out[k], list):
                out[k].append(v)
            else:
                out[k] = [out[k], v]
        else:
            out[k] = v
    return out


_COOKIE_ATTRS = {"expires", "max-age", "path", "domain", "secure",
                 "httponly", "samesite", "partitioned"}


def cookies_from_header(value, line=None):
    """كوكيز من ترويسة Cookie («أ=1; ب=2») أو Set-Cookie (نص أو
    قائمة) لقاموس. سمات Set-Cookie (Path/Expires/...) بتتخطى،
    وقيمة فيها «=» بتفضل زي ما هي."""
    items = value if isinstance(value, list) else [value]
    out = {}
    for item in items:
        s = _need_text(item, "كوكيز_من_ترويسة", line)
        for part in s.split(";"):
            part = part.strip()
            if "=" not in part:
                continue
            k, _, v = part.partition("=")
            k = k.strip()
            if k and k.lower() not in _COOKIE_ATTRS:
                out[k] = v.strip()
    return out


def _opt(opts, *keys, default=None):
    for k in keys:
        if k in opts:
            return opts[k]
    return default


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_request_options(method, url, options=None, line=None):
    """طلب HTTP بخيارات قاموس: جسم/ترويسات/مهلة_ملي/جيسون/
    تتبع_تحويل/حد_بايت. أخطاء الحالة بترجع في القاموس، وفشل
    الاتصال نفسه بيرمي خطأ عربي. النداء حاجب لحد الرد/المهلة."""
    m = _need_text(method, "طلب_ويب_بخيارات", line).strip().upper()
    if m not in _METHODS:
        _err(f"«طلب_ويب_بخيارات» طريقة مش مدعومة «{method}» — "
             f"المتاح: {'/'.join(_METHODS)}", line)
    u = _need_text(url, "طلب_ويب_بخيارات", line).strip()
    if urllib.parse.urlparse(u).scheme not in ("http", "https"):
        _err(f"«طلب_ويب_بخيارات» رابط غلط «{url}» — لازم "
             "http:// أو https://", line)
    opts = {} if options is None else _need_dict(
        options, "طلب_ويب_بخيارات", line)
    timeout_ms = _need_int(_opt(opts, "مهلة_ملي", "timeout_ms",
                                 default=10000),
                            "طلب_ويب_بخيارات", line, lo=100, hi=120000)
    max_bytes = _need_int(_opt(opts, "حد_بايت", "max_bytes",
                                default=5 * 1024 * 1024),
                           "طلب_ويب_بخيارات", line, lo=1,
                           hi=50 * 1024 * 1024)
    follow = bool(_opt(opts, "تتبع_تحويل", "redirects", default=True))
    headers = {"User-Agent": "Sahl/1.6", "Accept": "*/*"}
    extra = _opt(opts, "ترويسات", "headers", default=None)
    if extra is not None:
        _need_dict(extra, "طلب_ويب_بخيارات", line)
        for k, v in extra.items():
            headers[_text(k)] = _text(v)
    body = _opt(opts, "جسم", "body", default=None)
    data = None
    if body is not None and m not in ("GET", "HEAD"):
        if bool(_opt(opts, "جيسون", "json", default=False)) or \
                isinstance(body, (dict, list)):
            data = json_compact(body, line).encode("utf-8")
            if not any(k.lower() == "content-type" for k in headers):
                headers["Content-Type"] = "application/json; charset=utf-8"
        else:
            data = _text(body).encode("utf-8")
    req = urllib.request.Request(u, data=data, headers=headers,
                                 method=m)
    opener = urllib.request.build_opener() if follow else \
        urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=timeout_ms / 1000.0) as resp:
            status = resp.status
            raw = resp.read(max_bytes + 1)
            resp_headers = resp.headers
    except urllib.error.HTTPError as e:
        status = e.code
        raw = e.read(max_bytes + 1)
        resp_headers = e.headers
    except (urllib.error.URLError, OSError) as e:
        _err(f"«طلب_ويب_بخيارات» مش قادر أوصل للرابط «{u}»: {e}",
             line)
    truncated = len(raw) > max_bytes
    text = raw[:max_bytes].decode("utf-8", "replace")
    headers_out = {}
    cookies = {}
    if resp_headers is not None:
        for k, v in resp_headers.items():
            lk = k.lower()
            if lk == "set-cookie":
                cookies.update(cookies_from_header(v, line))
            headers_out[lk] = (headers_out[lk] + ", " + v) \
                if lk in headers_out else v
    return {"الحالة": status, "status": status,
            "ناجح": 200 <= status < 300, "ok": 200 <= status < 300,
            "النص": text, "body": text,
            "الترويسات": headers_out, "headers": headers_out,
            "كوكيز": cookies, "cookies": cookies,
            "مقصوص": truncated, "truncated": truncated}


def http_json_full(method, url, body=None, options=None, line=None):
    """زي طلب_ويب_بخيارات بس بيحلل الرد JSON في «بيانات»
    (فارغ لو الرد مش JSON) ومبيرميش على حالة خطأ."""
    opts = dict(options) if isinstance(options, dict) else {}
    if body is not None:
        opts.setdefault("جسم", body)
        opts.setdefault("جيسون", True)
    resp = http_request_options(method, url, opts, line)
    data = None
    if resp["النص"].strip():
        try:
            data = _json.loads(resp["النص"])
        except ValueError:
            data = None
    return {"الحالة": resp["الحالة"], "status": resp["status"],
            "ناجح": resp["ناجح"], "ok": resp["ok"],
            "بيانات": data, "data": data,
            "النص": resp["النص"], "body": resp["body"],
            "كوكيز": resp["كوكيز"], "cookies": resp["cookies"],
            "الترويسات": resp["الترويسات"],
            "headers": resp["headers"]}


# ---------------------------------------------------------------- تواريخ
def _parse_dt(v, name, line=None):
    s = _need_text(v, name, line).strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    _err(f"«{name}» تاريخ غلط «{v}» — الصيغة 2026-12-24 أو "
         "2026-12-24 10:30:00", line)


def _fmt_dt(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _fmt_d(dt):
    return dt.strftime("%Y-%m-%d")


def day_start(v, line=None):
    return _fmt_dt(_parse_dt(v, "بداية_يوم", line).replace(
        hour=0, minute=0, second=0))


def day_end(v, line=None):
    return _fmt_dt(_parse_dt(v, "نهاية_يوم", line).replace(
        hour=23, minute=59, second=59))


def month_start(v, line=None):
    return _fmt_d(_parse_dt(v, "بداية_شهر", line).replace(day=1))


def month_end(v, line=None):
    dt = _parse_dt(v, "نهاية_شهر", line)
    last = _calendar.monthrange(dt.year, dt.month)[1]
    return _fmt_d(dt.replace(day=last))


def diff_seconds(a, b, line=None):
    """ثواني ب ناقص أ (موجب لو ب بعد أ)."""
    da = _parse_dt(a, "فرق_ثواني", line)
    db = _parse_dt(b, "فرق_ثواني", line)
    return int((db - da).total_seconds())


_UNITS = [  # (ثواني, مفرد, مثنى, جمع)
    (365 * 86400, "سنة", "سنتين", "سنين"),
    (30 * 86400, "شهر", "شهرين", "شهور"),
    (7 * 86400, "أسبوع", "أسبوعين", "أسابيع"),
    (86400, "يوم", "يومين", "أيام"),
    (3600, "ساعة", "ساعتين", "ساعات"),
    (60, "دقيقة", "دقيقتين", "دقائق"),
    (1, "ثانية", "ثانيتين", "ثواني"),
]


def _unit_text(n, unit):
    _, one, two, many = unit
    if n == 1:
        return one
    if n == 2:
        return two
    return f"{n} {many}"


def relative_time(v, now=None, line=None):
    """«منذ 3 أيام» / «بعد ساعتين» / «الآن» (أقل من دقيقة)."""
    dt = _parse_dt(v, "وقت_نسبي", line)
    ref = _parse_dt(now, "وقت_نسبي", line) if now is not None \
        else datetime.now().replace(microsecond=0)
    diff = int((ref - dt).total_seconds())
    if abs(diff) < 60:
        return "الآن"
    past = diff > 0
    secs = abs(diff)
    for unit in _UNITS:
        if secs >= unit[0]:
            n = secs // unit[0]
            return ("منذ " if past else "بعد ") + _unit_text(n, unit)
    return "الآن"


def duration_text(ms, line=None):
    """مدة بالملي لوصف مقروء بأكبر وحدتين: «ساعتين و5 دقائق»."""
    total = _need_int(ms, "مدة_مقروءة", line, lo=0)
    secs = total // 1000
    if secs == 0:
        return "أقل من ثانية"
    parts = []
    rest = secs
    for unit in _UNITS:
        if rest >= unit[0] and len(parts) < 2:
            n = rest // unit[0]
            rest -= n * unit[0]
            parts.append(_unit_text(n, unit))
    return " و".join(parts)


def _weekend(v, name, line=None):
    if v is None:
        return (4, 5)  # مصر: جمعة وسبت (الاثنين=0)
    s = _need_text(v, name, line).strip().lower()
    if s in ("مصر", "egypt", "جمعة_سبت"):
        return (4, 5)
    if s in ("عالمي", "global", "سبت_أحد"):
        return (5, 6)
    _err(f"«{name}» عطلة مش معروفة «{v}» — المتاح: مصر/عالمي", line)


def business_days_between(a, b, weekend=None, line=None):
    """عدد أيام العمل شامل الطرفين؛ العطلة مصر افتراضياً."""
    da = _parse_dt(a, "أيام_عمل", line).date()
    db = _parse_dt(b, "أيام_عمل", line).date()
    wk = _weekend(weekend, "أيام_عمل", line)
    if db < da:
        da, db = db, da
    count = 0
    cur = da
    while cur <= db:
        if cur.weekday() not in wk:
            count += 1
        cur += timedelta(days=1)
    return count


def add_business_days(v, n, weekend=None, line=None):
    """زود أيام عمل متخطي العطلة (سالب بيرجع لورا)."""
    dt = _parse_dt(v, "زود_أيام_عمل", line).date()
    steps = _need_int(n, "زود_أيام_عمل", line)
    wk = _weekend(weekend, "زود_أيام_عمل", line)
    step = 1 if steps > 0 else -1
    remaining = abs(steps)
    cur = dt
    while remaining:
        cur += timedelta(days=step)
        if cur.weekday() not in wk:
            remaining -= 1
    return cur.strftime("%Y-%m-%d")


# ---------------------------------------------------------------- تعبيرات
def _compile(pattern, flags, name, line=None):
    p = _need_text(pattern, name, line)
    # صيغة Java للمجموعات المسماة (?<اسم>) -> بايثون (?P<اسم>)
    p_py = re.sub(r"\(\?<([A-Za-z_][A-Za-z0-9_]*)>", r"(?P<\1>", p)
    fl = 0
    if flags is not None:
        for ch in _need_text(flags, name, line):
            if ch == "i":
                fl |= re.IGNORECASE
            elif ch == "m":
                fl |= re.MULTILINE
            elif ch == "s":
                fl |= re.DOTALL
            else:
                _err(f"«{name}» علم تعبير مش معروف «{ch}» — "
                     "المتاح: i/m/s", line)
    try:
        return re.compile(p_py, fl)
    except re.error as e:
        _err(f"«{name}» نمط تعبيري غلط «{pattern}»: {e}", line)


def _match_dict(m):
    if m is None:
        return None
    return {"النص": m.group(0), "text": m.group(0),
            "البداية": m.start(), "start": m.start(),
            "النهاية": m.end(), "end": m.end(),
            "المجموعات": list(m.groups()), "groups": list(m.groups())}


def regex_test(pattern, text, flags=None, line=None):
    rx = _compile(pattern, flags, "هل_يطابق_تعبير", line)
    return rx.search(_need_text(text, "هل_يطابق_تعبير", line)) \
        is not None


def regex_find(pattern, text, flags=None, line=None):
    rx = _compile(pattern, flags, "طابق_تعبير", line)
    return _match_dict(rx.search(
        _need_text(text, "طابق_تعبير", line)))


def regex_find_all(pattern, text, flags=None, line=None):
    rx = _compile(pattern, flags, "كل_مطابقات_تعبير", line)
    s = _need_text(text, "كل_مطابقات_تعبير", line)
    out = []
    pos = 0
    while pos <= len(s) and len(out) < 1000:
        m = rx.search(s, pos)
        if m is None:
            break
        out.append(_match_dict(m))
        pos = m.end() if m.end() > m.start() else m.end() + 1
    return out


def regex_replace(pattern, text, replacement, flags=None, line=None):
    """استبدال بصيغة $1 و${اسم} و$$ (زي Java)."""
    rx = _compile(pattern, flags, "استبدل_تعبير", line)
    s = _need_text(text, "استبدل_تعبير", line)
    repl = _need_text(replacement, "استبدل_تعبير", line)

    def expand(m):
        out = []
        i = 0
        while i < len(repl):
            ch = repl[i]
            if ch == "$" and i + 1 < len(repl):
                nxt = repl[i + 1]
                if nxt == "$":
                    out.append("$")
                    i += 2
                    continue
                if nxt == "{":
                    j = repl.find("}", i + 2)
                    if j > i + 2:
                        name = repl[i + 2:j]
                        try:
                            out.append(m.group(name) or "")
                        except (IndexError, KeyError):
                            _err(f"«استبدل_تعبير» مجموعة مسماة "
                                 f"مش موجودة «{name}»", line)
                        i = j + 1
                        continue
                if nxt.isdigit():
                    j = i + 1
                    while j < len(repl) and repl[j].isdigit():
                        j += 1
                    num = int(repl[i + 1:j])
                    if num > (m.lastindex or 0) and num != 0:
                        # Java بياخد أطول رقم صالح؛ جرب رقم واحد
                        if int(nxt) <= (m.lastindex or 0):
                            out.append(m.group(int(nxt)) or "")
                            i += 2
                            continue
                        _err(f"«استبدل_تعبير» مجموعة رقم {num} "
                             "مش موجودة في النمط", line)
                    out.append(m.group(num) or "")
                    i = j
                    continue
            out.append(ch)
            i += 1
        return "".join(out)

    return rx.sub(expand, s)


def regex_split(pattern, text, flags=None, line=None):
    rx = _compile(pattern, flags, "قسم_تعبير", line)
    s = _need_text(text, "قسم_تعبير", line)
    out = []
    pos = 0
    while pos <= len(s):
        m = rx.search(s, pos)
        if m is None:
            break
        if m.start() == m.end() == pos and pos == 0 and s:
            # مطابقة فاضية في الأول: Java بتتجاهلها عملياً بالتقدم
            pos += 1
            continue
        out.append(s[pos:m.start()])
        pos = m.end() if m.end() > m.start() else m.end() + 1
        if len(out) > 10000:
            break
    out.append(s[pos:] if pos <= len(s) else "")
    return out


def regex_named_groups(pattern, text, flags=None, line=None):
    rx = _compile(pattern, flags, "مجموعات_مسماة", line)
    m = rx.search(_need_text(text, "مجموعات_مسماة", line))
    if m is None:
        return {}
    return {k: v for k, v in m.groupdict().items()}


# ---------------------------------------------------------------- تشفير
def hmac_hex(key, text, algo="sha256", line=None):
    a = _algo(algo, "توقيع_هاش", line)
    return _hmac.new(_need_text(key, "توقيع_هاش", line).encode("utf-8"),
                     _need_text(text, "توقيع_هاش", line).encode("utf-8"),
                     getattr(hashlib, a)).hexdigest()


def verify_hmac(key, text, signature, algo="sha256", line=None):
    expected = hmac_hex(key, text, algo, line)
    given = _need_text(signature, "تحقق_توقيع", line).strip().lower()
    return _hmac.compare_digest(expected, given)


def derive_key(password, salt, iterations=100000, length=32, line=None):
    """PBKDF2-HMAC-SHA256 كنص hex — لاشتقاق مفتاح من كلمة سر."""
    it = _need_int(iterations, "اشتق_مفتاح", line, lo=1, hi=2000000)
    ln = _need_int(length, "اشتق_مفتاح", line, lo=16, hi=64)
    raw = hashlib.pbkdf2_hmac(
        "sha256",
        _need_text(password, "اشتق_مفتاح", line).encode("utf-8"),
        _need_text(salt, "اشتق_مفتاح", line).encode("utf-8"),
        it, dklen=ln)
    return raw.hex()


def secure_token(nbytes=32, line=None):
    n = _need_int(nbytes, "رمز_آمن", line, lo=8, hi=512)
    return secrets.token_hex(n)


def constant_time_equal(a, b, line=None):
    return _hmac.compare_digest(
        _need_text(a, "مقارنة_ثابتة", line).encode("utf-8"),
        _need_text(b, "مقارنة_ثابتة", line).encode("utf-8"))


def base64url_encode(text, line=None):
    raw = _need_text(text, "ترميز_اساس64_رابط", line).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def base64url_decode(text, line=None):
    s = _need_text(text, "فك_اساس64_رابط", line).strip()
    pad = "=" * (-len(s) % 4)
    try:
        return base64.urlsafe_b64decode(s + pad).decode("utf-8")
    except (binascii.Error, ValueError, UnicodeDecodeError):
        _err("«فك_اساس64_رابط» نص base64url غلط ومش قابل للفك", line)


# ---------------------------------------------------------------- قاعدة جداول
# مقبض القاعدة قاموس صريح: {الملف، الجداول: {اسم: {أعمدة، صفوف،
# عداد}}, معاملة: نسخة احتياطية أو فارغ}. الحفظ JSON ذري تقريباً
# (كتابة مؤقت + استبدال) في مجلد التطبيق الخاص.
def _db_check(db, name, line=None):
    _need_dict(db, name, line)
    if "الجداول" not in db or "الملف" not in db:
        _err(f"«{name}» مستنية مقبض قاعدة من «افتح_قاعدة_جداول»", line)
    return db


def _db_persist(db, name, line=None):
    if db.get("معاملة") is not None:
        return  # جوه معاملة: الحفظ عند التثبيت بس
    full = _safe_path(db["الملف"], name, line, create_parent=True)
    tmp = full + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json_compact({"الجداول": db["الجداول"]}, line))
    os.replace(tmp, full)


def open_table_db(name, line=None):
    """افتح/انشئ قاعدة جداول محلية (ملف JSON في مجلد التطبيق)."""
    base = _need_text(name, "افتح_قاعدة_جداول", line).strip()
    if not base:
        _err("«افتح_قاعدة_جداول» اسم القاعدة مش فاضي", line)
    rel = base if base.endswith(".sahldb.json") else base + ".sahldb.json"
    full = _safe_path(rel, "افتح_قاعدة_جداول", line)
    tables = {}
    if os.path.isfile(full):
        with open(full, encoding="utf-8") as f:
            data = _parse_json(f.read(), "افتح_قاعدة_جداول", line)
        if isinstance(data, dict) and isinstance(
                data.get("الجداول"), dict):
            tables = data["الجداول"]
    return {"الملف": rel, "الجداول": tables, "معاملة": None}


def _table(db, table, name, line=None):
    _db_check(db, name, line)
    t = _need_text(table, name, line)
    if t not in db["الجداول"]:
        _err(f"«{name}» الجدول «{t}» مش موجود — انشئه بـ«انشئ_جدول»",
             line)
    return t, db["الجداول"][t]


def create_table(db, table, columns, line=None):
    _db_check(db, "انشئ_جدول", line)
    t = _need_text(table, "انشئ_جدول", line).strip()
    cols = _need_list(columns, "انشئ_جدول", line)
    if not t:
        _err("«انشئ_جدول» اسم الجدول مش فاضي", line)
    names = [_need_text(c, "انشئ_جدول", line) for c in cols]
    if len(set(names)) != len(names):
        _err("«انشئ_جدول» أسماء الأعمدة مكررة", line)
    if t in db["الجداول"]:
        return False
    db["الجداول"][t] = {"أعمدة": names, "صفوف": [], "عداد": 0}
    _db_persist(db, "انشئ_جدول", line)
    return True


def db_tables(db, line=None):
    _db_check(db, "جداول_قاعدة", line)
    return sorted(db["الجداول"].keys())


def insert_row(db, table, row, line=None):
    """أدخل صف قاموس؛ بيرجع المعرف التلقائي (_معرف)."""
    t, tbl = _table(db, table, "أدخل_صف", line)
    _need_dict(row, "أدخل_صف", line)
    unknown = [k for k in row if k not in tbl["أعمدة"]]
    if unknown:
        _err(f"«أدخل_صف» أعمدة مش في جدول «{t}»: "
             f"{'، '.join(_text(k) for k in unknown)}", line)
    tbl["عداد"] = int(tbl.get("عداد", 0)) + 1
    record = {"_معرف": tbl["عداد"]}
    for col in tbl["أعمدة"]:
        record[col] = _deep_copy(row.get(col))
    tbl["صفوف"].append(record)
    _db_persist(db, "أدخل_صف", line)
    return tbl["عداد"]


def _matches(record, where):
    if not where:
        return True
    for k, v in where.items():
        if not deep_equal(record.get(k), v):
            return False
    return True


def _sort_key(v):
    if v is None:
        return (0, 0.0, "")
    if isinstance(v, bool):
        return (1, 1.0 if v else 0.0, "")
    if isinstance(v, (int, float)):
        return (2, float(v), "")
    return (3, 0.0, _text(v))


def query_rows(db, table, where=None, order_by=None, limit=None,
               line=None):
    """صفوف مطابقة لشروط مساواة، فرز اختياري بعمود، وحد اختياري.
    «-عمود» فرز تنازلي."""
    t, tbl = _table(db, table, "استعلم_صفوف", line)
    cond = {} if where is None else _need_dict(
        where, "استعلم_صفوف", line)
    rows = [_deep_copy(r) for r in tbl["صفوف"] if _matches(r, cond)]
    if order_by is not None:
        col = _need_text(order_by, "استعلم_صفوف", line)
        desc = col.startswith("-")
        col = col[1:] if desc else col
        rows.sort(key=lambda r: _sort_key(r.get(col)), reverse=desc)
    if limit is not None:
        n = _need_int(limit, "استعلم_صفوف", line, lo=0)
        rows = rows[:n]
    return rows


def count_rows(db, table, where=None, line=None):
    t, tbl = _table(db, table, "عد_صفوف", line)
    cond = {} if where is None else _need_dict(where, "عد_صفوف", line)
    return sum(1 for r in tbl["صفوف"] if _matches(r, cond))


def update_rows(db, table, where, changes, line=None):
    t, tbl = _table(db, table, "حدث_صفوف", line)
    cond = _need_dict(where, "حدث_صفوف", line)
    ch = _need_dict(changes, "حدث_صفوف", line)
    unknown = [k for k in ch if k not in tbl["أعمدة"]]
    if unknown:
        _err(f"«حدث_صفوف» أعمدة مش في جدول «{t}»: "
             f"{'، '.join(_text(k) for k in unknown)}", line)
    n = 0
    for r in tbl["صفوف"]:
        if _matches(r, cond):
            for k, v in ch.items():
                r[k] = _deep_copy(v)
            n += 1
    if n:
        _db_persist(db, "حدث_صفوف", line)
    return n


def delete_rows(db, table, where, line=None):
    t, tbl = _table(db, table, "امسح_صفوف", line)
    cond = _need_dict(where, "امسح_صفوف", line)
    before = len(tbl["صفوف"])
    tbl["صفوف"] = [r for r in tbl["صفوف"] if not _matches(r, cond)]
    n = before - len(tbl["صفوف"])
    if n:
        _db_persist(db, "امسح_صفوف", line)
    return n


def begin_transaction(db, line=None):
    _db_check(db, "ابدأ_معاملة", line)
    if db.get("معاملة") is not None:
        _err("«ابدأ_معاملة» فيه معاملة مفتوحة أصلاً", line)
    db["معاملة"] = _deep_copy(db["الجداول"])
    return True


def commit_transaction(db, line=None):
    _db_check(db, "ثبت_معاملة", line)
    if db.get("معاملة") is None:
        _err("«ثبت_معاملة» مفيش معاملة مفتوحة", line)
    db["معاملة"] = None
    _db_persist(db, "ثبت_معاملة", line)
    return True


def rollback_transaction(db, line=None):
    _db_check(db, "تراجع_معاملة", line)
    if db.get("معاملة") is None:
        _err("«تراجع_معاملة» مفيش معاملة مفتوحة", line)
    db["الجداول"] = db["معاملة"]
    db["معاملة"] = None
    return True


# ---------------------------------------------------------------- سجل
_LEVELS = {"تصحيح": 0, "debug": 0, "معلومات": 1, "info": 1,
           "تحذير": 2, "warn": 2, "warning": 2,
           "خطأ": 3, "error": 3}
_LEVEL_AR = {0: "تصحيح", 1: "معلومات", 2: "تحذير", 3: "خطأ"}
_log_state = {"level": 0, "ring": []}
_LOG_CAP = 500


def _level(v, name, line=None):
    s = _need_text(v, name, line).strip().lower()
    if s not in _LEVELS:
        _err(f"«{name}» مستوى سجل مش معروف «{v}» — المتاح: "
             "تصحيح/معلومات/تحذير/خطأ", line)
    return _LEVELS[s]


def set_log_level(level, line=None):
    _log_state["level"] = _level(level, "عين_مستوى_سجل", line)
    return _LEVEL_AR[_log_state["level"]]


def log_message(level, message, context=None, line=None):
    """سجل رسالة بمستوى وسياق قاموس اختياري؛ بيرجع السطر المنسق
    أو نص فاضي لو المستوى تحت الحد المعين."""
    lv = _level(level, "سجل_رسالة", line)
    msg = _text(message)
    ctx = None if context is None else _need_dict(
        context, "سجل_رسالة", line)
    suffix = ""
    if ctx:
        suffix = " {" + "، ".join(
            f"{_text(k)}={_text(v)}" for k, v in ctx.items()) + "}"
    formatted = f"[{_LEVEL_AR[lv]}] {msg}{suffix}"
    if lv < _log_state["level"]:
        return ""
    _log_state["ring"].append({
        "مستوى": _LEVEL_AR[lv], "رسالة": msg,
        "سياق": _deep_copy(ctx) if ctx else {},
        "وقت_ملي": int(time.time() * 1000),
        "سطر": formatted})
    if len(_log_state["ring"]) > _LOG_CAP:
        del _log_state["ring"][:len(_log_state["ring"]) - _LOG_CAP]
    return formatted


def recent_logs(count=20, line=None):
    n = _need_int(count, "سجلات_أخيرة", line, lo=0)
    ring = _log_state["ring"]
    return _deep_copy(ring[-n:]) if n else []


def clear_logs(line=None):
    _log_state["ring"] = []
    return True


def log_to_file(name, level, message, line=None):
    """سجل في ملف (إلحاق سطر) جوه مجلد التطبيق + الحلقة."""
    formatted = log_message(level, message, None, line)
    if not formatted:
        return ""
    full = _safe_path(_need_text(name, "سجل_في_ملف", line),
                      "سجل_في_ملف", line, create_parent=True)
    with open(full, "a", encoding="utf-8") as f:
        f.write(formatted + "\n")
    return formatted


# ---------------------------------------------------------------- اختبار
def _assert_fail(name, detail, line=None):
    _err(f"تأكد فشل في «{name}»: {detail}", line)


def assert_greater(a, b, message=None, line=None):
    x = _need_num(a, "تأكد_أكبر", line)
    y = _need_num(b, "تأكد_أكبر", line)
    if not x > y:
        _assert_fail("تأكد_أكبر",
                     _text(message) if message else
                     f"{_text(a)} مش أكبر من {_text(b)}", line)
    return True


def assert_less(a, b, message=None, line=None):
    x = _need_num(a, "تأكد_أصغر", line)
    y = _need_num(b, "تأكد_أصغر", line)
    if not x < y:
        _assert_fail("تأكد_أصغر",
                     _text(message) if message else
                     f"{_text(a)} مش أصغر من {_text(b)}", line)
    return True


def assert_between(v, lo, hi, line=None):
    x = _need_num(v, "تأكد_بين", line)
    a = _need_num(lo, "تأكد_بين", line)
    b = _need_num(hi, "تأكد_بين", line)
    if not a <= x <= b:
        _assert_fail("تأكد_بين",
                     f"{_text(v)} بره النطاق {_text(lo)}..{_text(hi)}",
                     line)
    return True


_TYPE_NAMES = {"نص": str, "قائمة": list, "قاموس": dict}


def assert_type(v, type_name, line=None):
    t = _need_text(type_name, "تأكد_نوع", line).strip()
    ok = None
    if t in _TYPE_NAMES:
        ok = isinstance(v, _TYPE_NAMES[t])
    elif t == "رقم":
        ok = isinstance(v, (int, float)) and not isinstance(v, bool)
    elif t == "منطقي":
        ok = isinstance(v, bool)
    elif t == "فارغ":
        ok = v is None
    else:
        _err(f"«تأكد_نوع» نوع مش معروف «{type_name}» — المتاح: "
             "نص/رقم/قائمة/قاموس/منطقي/فارغ", line)
    if not ok:
        _assert_fail("تأكد_نوع", f"القيمة «{_text(v)}» مش {t}", line)
    return True


def assert_empty(v, line=None):
    if v is None:
        return True
    if isinstance(v, (str, list, dict)) and len(v) == 0:
        return True
    _assert_fail("تأكد_فارغ", f"القيمة «{_text(v)}» مش فارغة", line)


def assert_not_empty(v, line=None):
    if v is not None and not (isinstance(v, (str, list, dict))
                              and len(v) == 0):
        return True
    _assert_fail("تأكد_مش_فارغ", "القيمة فارغة", line)


def create_spy(return_value=None, line=None):
    """جاسوس نداءات للاختبار: سجل نداءات بـ«نادي_جاسوس»."""
    return {"نداءات": [], "قيمة_رجوع": _deep_copy(return_value)}


def call_spy(spy, args=None, line=None):
    _need_dict(spy, "نادي_جاسوس", line)
    if "نداءات" not in spy:
        _err("«نادي_جاسوس» مستنية جاسوس من «انشئ_جاسوس»", line)
    recorded = [] if args is None else _deep_copy(
        _need_list(args, "نادي_جاسوس", line))
    spy["نداءات"].append(recorded)
    return _deep_copy(spy.get("قيمة_رجوع"))


def assert_calls(spy, count, line=None):
    _need_dict(spy, "تأكد_نداءات", line)
    n = _need_int(count, "تأكد_نداءات", line, lo=0)
    actual = len(spy.get("نداءات", []))
    if actual != n:
        _assert_fail("تأكد_نداءات",
                     f"اتنادى {actual} مرة، المتوقع {n}", line)
    return True


# ---------------------------------------------------------------- المواصفات
# (عربي، إنجليزي، طريقة Java، أقل قيم، أكتر قيم، دالة بايثون)
_SPECS = [
    ("نسخ_ملف", "copy_file", "copyFile", 2, 2, copy_file),
    ("انقل_ملف", "move_file", "moveFile", 2, 2, move_file),
    ("معلومات_ملف_مفصلة", "file_info", "fileInfo", 1, 1, file_info),
    ("قائمة_ملفات_مفصلة", "list_files_detailed", "listFilesDetailed",
     0, 1, list_files_detailed),
    ("مجلد_جديد", "make_dir", "makeDir", 1, 1, make_dir),
    ("هل_مجلد", "is_dir", "isDir", 1, 1, is_dir),
    ("بصمة_ملف", "file_hash", "fileHash", 1, 2, file_hash),
    ("اقرا_أسطر_ملف", "read_file_lines", "readFileLines", 1, 2,
     read_file_lines),
    ("اكتب_جيسون_ملف", "write_json_file", "writeJsonFile", 2, 3,
     write_json_file),
    ("جيسون_جميل", "json_pretty", "jsonPretty", 1, 2, json_pretty),
    ("جيسون_مضغوط", "json_compact", "jsonCompact", 1, 1, json_compact),
    ("جيسون_مفاتيح_مرتبة", "json_sorted", "jsonSorted", 1, 1,
     json_sorted),
    ("دمج_جيسون", "json_merge", "jsonMerge", 2, 2, json_merge),
    ("فرق_جيسون", "json_diff", "jsonDiff", 2, 2, json_diff),
    ("مساواة_عميقة", "deep_equal", "deepEqual", 2, 2, deep_equal),
    ("طلب_ويب_بخيارات", "http_request_options", "httpRequestOptions",
     2, 3, http_request_options),
    ("طلب_جيسون_كامل", "http_json_full", "httpJsonFull", 2, 4,
     http_json_full),
    ("هل_حالة_ناجحة", "http_status_ok", "httpStatusOk", 1, 1,
     http_status_ok),
    ("اسم_حالة_شبكة", "http_status_name", "httpStatusName", 1, 1,
     http_status_name),
    ("خطة_إعادة_محاولة", "retry_plan", "retryPlan", 1, 3, retry_plan),
    ("حلل_سلسلة_استعلام", "parse_query", "parseQuery", 1, 1,
     parse_query),
    ("كوكيز_من_ترويسة", "cookies_from_header", "cookiesFromHeader",
     1, 1, cookies_from_header),
    ("وقت_نسبي", "relative_time", "relativeTime", 1, 2, relative_time),
    ("مدة_مقروءة", "duration_text", "durationText", 1, 1,
     duration_text),
    ("بداية_يوم", "day_start", "dayStart", 1, 1, day_start),
    ("نهاية_يوم", "day_end", "dayEnd", 1, 1, day_end),
    ("بداية_شهر", "month_start", "monthStart", 1, 1, month_start),
    ("نهاية_شهر", "month_end", "monthEnd", 1, 1, month_end),
    ("فرق_ثواني", "diff_seconds", "diffSeconds", 2, 2, diff_seconds),
    ("أيام_عمل", "business_days_between", "businessDaysBetween", 2, 3,
     business_days_between),
    ("زود_أيام_عمل", "add_business_days", "addBusinessDays", 2, 3,
     add_business_days),
    ("هل_يطابق_تعبير", "regex_test", "regexTest", 2, 3, regex_test),
    ("طابق_تعبير", "regex_find", "regexFind", 2, 3, regex_find),
    ("كل_مطابقات_تعبير", "regex_find_all", "regexFindAll", 2, 3,
     regex_find_all),
    ("استبدل_تعبير", "regex_replace", "regexReplace", 3, 4,
     regex_replace),
    ("قسم_تعبير", "regex_split", "regexSplit", 2, 3, regex_split),
    ("مجموعات_مسماة", "regex_named_groups", "regexNamedGroups", 2, 3,
     regex_named_groups),
    ("توقيع_هاش", "hmac_hex", "hmacHex", 2, 3, hmac_hex),
    ("تحقق_توقيع", "verify_hmac", "verifyHmac", 3, 4, verify_hmac),
    ("اشتق_مفتاح", "derive_key", "deriveKey", 2, 4, derive_key),
    ("رمز_آمن", "secure_token", "secureToken", 0, 1, secure_token),
    ("مقارنة_ثابتة", "constant_time_equal", "constantTimeEqual", 2, 2,
     constant_time_equal),
    ("ترميز_اساس64_رابط", "base64url_encode", "base64urlEncode", 1, 1,
     base64url_encode),
    ("فك_اساس64_رابط", "base64url_decode", "base64urlDecode", 1, 1,
     base64url_decode),
    ("افتح_قاعدة_جداول", "open_table_db", "openTableDb", 1, 1,
     open_table_db),
    ("انشئ_جدول", "create_table", "createTable", 3, 3, create_table),
    ("جداول_قاعدة", "db_tables", "dbTables", 1, 1, db_tables),
    ("أدخل_صف", "insert_row", "insertRow", 3, 3, insert_row),
    ("استعلم_صفوف", "query_rows", "queryRows", 2, 5, query_rows),
    ("عد_صفوف", "count_rows", "countRows", 2, 3, count_rows),
    ("حدث_صفوف", "update_rows", "updateRows", 4, 4, update_rows),
    ("امسح_صفوف", "delete_rows", "deleteRows", 3, 3, delete_rows),
    ("ابدأ_معاملة", "begin_transaction", "beginTransaction", 1, 1,
     begin_transaction),
    ("ثبت_معاملة", "commit_transaction", "commitTransaction", 1, 1,
     commit_transaction),
    ("تراجع_معاملة", "rollback_transaction", "rollbackTransaction",
     1, 1, rollback_transaction),
    ("سجل_رسالة", "log_message", "logMessage", 2, 3, log_message),
    ("عين_مستوى_سجل", "set_log_level", "setLogLevel", 1, 1,
     set_log_level),
    ("سجلات_أخيرة", "recent_logs", "recentLogs", 0, 1, recent_logs),
    ("امسح_سجلات", "clear_logs", "clearLogs", 0, 0, clear_logs),
    ("سجل_في_ملف", "log_to_file", "logToFile", 3, 3, log_to_file),
    ("تأكد_أكبر", "assert_greater", "assertGreater", 2, 3,
     assert_greater),
    ("تأكد_أصغر", "assert_less", "assertLess", 2, 3, assert_less),
    ("تأكد_بين", "assert_between", "assertBetween", 3, 3,
     assert_between),
    ("تأكد_نوع", "assert_type", "assertType", 2, 2, assert_type),
    ("تأكد_فارغ", "assert_empty", "assertEmpty", 1, 1, assert_empty),
    ("تأكد_مش_فارغ", "assert_not_empty", "assertNotEmpty", 1, 1,
     assert_not_empty),
    ("انشئ_جاسوس", "create_spy", "createSpy", 0, 1, create_spy),
    ("نادي_جاسوس", "call_spy", "callSpy", 1, 2, call_spy),
    ("تأكد_نداءات", "assert_calls", "assertCalls", 2, 2, assert_calls),
]

WAVE16_ARITY = {}
for _ar, _en, _java, _lo, _hi, _fn in _SPECS:
    WAVE16_ARITY[_ar] = (_lo, _hi, f"SahlWave16Data.{_java}")
    WAVE16_ARITY[_en] = (_lo, _hi, f"SahlWave16Data.{_java}")
# اقرا_جيسون_ملف بره الجدول عشان قيمة افتراضية اختيارية بتمييز
# «مش متبعتة» عن «فارغ» صراحة في المفسر وJava معاً.
WAVE16_ARITY["اقرا_جيسون_ملف"] = (1, 2, "SahlWave16Data.readJsonFile")
WAVE16_ARITY["read_json_file"] = (1, 2, "SahlWave16Data.readJsonFile")


def make_wave16_builtins():
    """دوال موجة 16 للمفسر: {اسم: دالة(args, line)}."""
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

    def read_json_builtin(a, line):
        if not 1 <= len(a) <= 2:
            raise SahlError(
                f"الدالة «اقرا_جيسون_ملف» بتاخد 1..2 قيمة، "
                f"جالها {len(a)}", line)
        return read_json_file(
            a[0], a[1] if len(a) > 1 else _MISSING, line=line)

    out["اقرا_جيسون_ملف"] = out["read_json_file"] = read_json_builtin
    return out
