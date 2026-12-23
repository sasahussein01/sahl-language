"""عميل ذكاء اصطناعي (OpenAI-compatible) + عميل WebSocket للمفسر.

القواعد الأمنية الصريحة:
- مفتاح API مايتكتبش في كود سهل ولا في قاموس الإعدادات أبداً.
  بييجي بس من التخزين الآمن (احفظ_آمن) أو من متغير بيئة.
- قاموس الإعدادات اللي بيرجع للمستخدم مفيهوش المفتاح نفسه،
  فيه بس «مفتاح_موجود» (صح/غلط).
- الرابط الأساسي لازم https، ما عدا localhost/127.0.0.1 للتجربة
  المحلية (mock server / خادم محلي).
- رسائل الخطأ بتتنضف من المفتاح لو الخادم رجّعه في رده.

نفس الدلالات موجودة في APK في runtime/com/sahl/runtime/SahlAI.java.
"""
import base64
import hashlib
import json as _json
import os
import queue
import re
import socket
import ssl
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from .errors import SahlError

# مخزن آمن المفسر (ذاكرة مؤقتة بس — التشفير الحقيقي في APK عبر
# AndroidKeyStore). builtins بيستخدم نفس القاموس عشان احفظ_آمن
# وعميل الذكاء يشوفوا نفس القيم.
SECURE_STORE = {}

_DEFAULT_BASE = "https://api.openai.com/v1"
_DEFAULT_SECURE_KEY = "sahl_ai_api_key"
_DEFAULT_ENV = "SAHL_AI_API_KEY"
_RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}

# مفاتيح ممنوعة في الإعدادات: المفتاح نفسه مايعديش من هنا.
_FORBIDDEN_KEY_FIELDS = {
    "مفتاح", "مفتاح_واجهة", "مفتاح_الواجهة", "api_key", "apikey",
    "key", "authorization", "token", "رمز_الوصول",
}

_ALIASES = {
    "مزود": "provider", "provider": "provider",
    "رابط_أساسي": "base_url", "رابط_اساسي": "base_url",
    "base_url": "base_url", "base": "base_url", "url": "base_url",
    "نموذج": "model", "model": "model",
    "مفتاح_آمن": "secure_key", "اسم_المفتاح_الآمن": "secure_key",
    "secure_key": "secure_key",
    "متغير_بيئة": "env_var", "متغير_البيئة": "env_var",
    "env_var": "env_var", "env": "env_var",
    "حرارة": "temperature", "temperature": "temperature",
    "حد_رموز": "max_tokens", "max_tokens": "max_tokens",
    "محاولات": "retries", "retries": "retries",
    "مهلة": "timeout", "timeout": "timeout",
    "تأخير_ابتدائي": "retry_delay", "retry_delay": "retry_delay",
    "بدون_مفتاح": "allow_no_key", "allow_no_key": "allow_no_key",
    "ترويسات": "headers", "headers": "headers",
    "خيارات_اضافية": "extra", "خيارات_إضافية": "extra",
    "extra": "extra",
    # مفاتيح ناتج اعداد_ذكاء نفسه (عشان إعادة التطبيع تعدي)
    "مفتاح_موجود": "_key_present", "key_present": "_key_present",
    "نقطة_المحادثة": "_endpoint", "endpoint": "_endpoint",
}


def _is_local_host(host):
    return (host or "").lower() in _LOCAL_HOSTS


def _check_base_url(base, line):
    parts = urllib.parse.urlparse(base)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise SahlError(
            f"رابط أساسي غلط «{base}» — لازم يبدأ بـ https://", line)
    if parts.username or parts.password:
        raise SahlError(
            "الرابط الأساسي ماينفعش يكون فيه اسم مستخدم أو كلمة سر — "
            "المفتاح بييجي من التخزين الآمن أو متغير بيئة بس", line)
    if parts.query or parts.fragment:
        raise SahlError(
            "الرابط الأساسي ماينفعش يكون فيه استعلام أو جزء (#) — "
            "حط رابط المزود بس زي https://api.openai.com/v1", line)
    if parts.scheme == "http" and not _is_local_host(parts.hostname):
        raise SahlError(
            "الرابط الأساسي لازم https عشان المفتاح مايمشيش مكشوف — "
            "http مسموح لـ localhost بس للتجربة المحلية", line)
    return base.rstrip("/")


def _num_field(cfg, key, lo, hi, line, integer=False):
    v = cfg.get(key)
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise SahlError(f"إعداد الذكاء «{key}» لازم يكون رقم", line)
    if not lo <= v <= hi:
        raise SahlError(
            f"إعداد الذكاء «{key}» لازم يكون من {lo} لـ {hi}، جاله {v}",
            line)
    return int(v) if integer else v


def normalize_ai_config(raw=None, line=None):
    """قاموس إعدادات (عربي أو إنجليزي) -> إعدادات مطبعة من غير مفتاح."""
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise SahlError(
            "اعداد_ذكاء بتاخد قاموس إعدادات: "
            "اعداد_ذكاء({\"رابط_أساسي\": \"...\"، \"نموذج\": \"...\"})", line)
    cfg = {}
    for k, v in raw.items():
        key = str(k)
        if key in _FORBIDDEN_KEY_FIELDS:
            raise SahlError(
                "ممنوع تحط مفتاح API في الكود أو الإعدادات — احفظه بـ "
                "احفظ_آمن(\"sahl_ai_api_key\"، المفتاح) أو حطه في متغير "
                "بيئة، واعداد_ذكاء هياخده من هناك", line)
        canon = _ALIASES.get(key)
        if canon is None:
            raise SahlError(
                f"إعداد ذكاء مش معروف «{key}» — المتاح: مزود، "
                "رابط_أساسي، نموذج، مفتاح_آمن، متغير_بيئة، حرارة، "
                "حد_رموز، محاولات، مهلة، تأخير_ابتدائي، بدون_مفتاح، "
                "ترويسات، خيارات_اضافية", line)
        if canon.startswith("_"):
            continue  # ناتج تطبيع سابق: بيتحسب من جديد
        if canon not in cfg:  # أول صيغة (عربي غالباً) هي اللي تكسب
            cfg[canon] = v

    provider = str(cfg.get("provider") or "openai-compatible").strip()
    if provider not in ("openai-compatible", "openai",
                        "متوافق_مع_اوبن_اي", "متوافق"):
        raise SahlError(
            f"مزود ذكاء مش مدعوم «{provider}» — المدعوم دلوقتي "
            "«openai-compatible» بس (أي مزود بيقدم /chat/completions "
            "بنفس شكل OpenAI)", line)
    provider = "openai-compatible"

    base = cfg.get("base_url") or os.environ.get("SAHL_AI_BASE_URL") \
        or _DEFAULT_BASE
    if not isinstance(base, str):
        raise SahlError("إعداد الذكاء «رابط_أساسي» لازم يكون نص", line)
    base = _check_base_url(base.strip(), line)

    model = cfg.get("model")
    if model is None:
        model = os.environ.get("SAHL_AI_MODEL", "")
    if not isinstance(model, str):
        raise SahlError("إعداد الذكاء «نموذج» لازم يكون نص", line)
    model = model.strip()

    secure_key = cfg.get("secure_key") or _DEFAULT_SECURE_KEY
    env_var = cfg.get("env_var") or _DEFAULT_ENV
    if not isinstance(secure_key, str) or not secure_key.strip():
        raise SahlError("إعداد الذكاء «مفتاح_آمن» لازم يكون اسم نصي", line)
    if not isinstance(env_var, str) \
            or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", env_var):
        raise SahlError(
            f"اسم متغير بيئة غلط «{env_var}» — حروف وأرقام و_ بس", line)

    headers = cfg.get("headers") or {}
    if not isinstance(headers, dict):
        raise SahlError("إعداد الذكاء «ترويسات» لازم يكون قاموس", line)
    clean_headers = {}
    for k, v in headers.items():
        if str(k).lower() in ("authorization", "api-key", "x-api-key"):
            raise SahlError(
                "ممنوع تحط ترويسة Authorization بنفسك — المفتاح بييجي "
                "من التخزين الآمن أو متغير بيئة وبيتحط تلقائياً", line)
        clean_headers[str(k)] = str(v)

    extra = cfg.get("extra") or {}
    if not isinstance(extra, dict):
        raise SahlError("إعداد الذكاء «خيارات_اضافية» لازم يكون قاموس",
                        line)
    for bad in ("model", "messages", "stream"):
        if bad in extra:
            raise SahlError(
                f"خيارات_اضافية ماينفعش تغير «{bad}» — دي بتتظبط من "
                "الإعدادات والرسائل نفسها", line)

    temperature = _num_field(cfg, "temperature", 0, 2, line)
    max_tokens = _num_field(cfg, "max_tokens", 1, 1000000, line,
                            integer=True)
    retries = _num_field(cfg, "retries", 0, 5, line, integer=True)
    timeout = _num_field(cfg, "timeout", 1, 300, line)
    retry_delay = _num_field(cfg, "retry_delay", 0, 30, line)

    endpoint = base if base.endswith("/chat/completions") \
        else base + "/chat/completions"
    out = {
        "مزود": provider, "provider": provider,
        "رابط_أساسي": base, "base_url": base,
        "نقطة_المحادثة": endpoint, "endpoint": endpoint,
        "نموذج": model, "model": model,
        "مفتاح_آمن": secure_key, "secure_key": secure_key,
        "متغير_بيئة": env_var, "env_var": env_var,
        "محاولات": 2 if retries is None else retries,
        "retries": 2 if retries is None else retries,
        "مهلة": 30 if timeout is None else timeout,
        "timeout": 30 if timeout is None else timeout,
        "تأخير_ابتدائي": 0.5 if retry_delay is None else retry_delay,
        "retry_delay": 0.5 if retry_delay is None else retry_delay,
        "بدون_مفتاح": bool(cfg.get("allow_no_key")),
        "allow_no_key": bool(cfg.get("allow_no_key")),
        "ترويسات": clean_headers, "headers": clean_headers,
        "خيارات_اضافية": dict(extra), "extra": dict(extra),
    }
    if temperature is not None:
        out["حرارة"] = temperature
        out["temperature"] = temperature
    if max_tokens is not None:
        out["حد_رموز"] = max_tokens
        out["max_tokens"] = max_tokens
    present = _resolve_key(out) is not None
    out["مفتاح_موجود"] = present
    out["key_present"] = present
    return out


def _resolve_key(cfg):
    """المفتاح من التخزين الآمن الأول، وبعدين متغير البيئة. أو None."""
    value = SECURE_STORE.get(cfg["secure_key"])
    if isinstance(value, str) and value.strip():
        return value.strip()
    value = os.environ.get(cfg["env_var"], "")
    if value.strip():
        return value.strip()
    return None


def ai_ready(raw=None, line=None):
    cfg = normalize_ai_config(raw, line)
    return bool(cfg["model"]) and (cfg["key_present"]
                                   or cfg["allow_no_key"])


def _normalize_messages(messages, line):
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    if not isinstance(messages, list) or not messages:
        raise SahlError(
            "رسائل الذكاء لازم تكون نص أو قائمة رسائل: "
            "[{\"دور\": \"user\"، \"محتوى\": \"أهلا\"}]", line)
    roles = {"system": "system", "نظام": "system",
             "user": "user", "مستخدم": "user",
             "assistant": "assistant", "مساعد": "assistant",
             "tool": "tool", "أداة": "tool", "اداة": "tool"}
    out = []
    for i, msg in enumerate(messages):
        if isinstance(msg, str):
            out.append({"role": "user", "content": msg})
            continue
        if not isinstance(msg, dict):
            raise SahlError(
                f"رسالة الذكاء رقم {i + 1} لازم تكون قاموس دور/محتوى",
                line)
        role = msg.get("role", msg.get("دور", "user"))
        content = msg.get("content", msg.get("محتوى", msg.get("نص")))
        if str(role) not in roles:
            raise SahlError(
                f"دور رسالة مش معروف «{role}» — المتاح: system/user/"
                "assistant/tool (أو نظام/مستخدم/مساعد)", line)
        if not isinstance(content, str):
            raise SahlError(
                f"محتوى رسالة الذكاء رقم {i + 1} لازم يكون نص", line)
        item = {"role": roles[str(role)], "content": content}
        if msg.get("name") or msg.get("اسم"):
            item["name"] = str(msg.get("name") or msg.get("اسم"))
        out.append(item)
    return out


def _payload(cfg, messages, stream):
    body = {"model": cfg["model"], "messages": messages,
            "stream": bool(stream)}
    if "temperature" in cfg:
        body["temperature"] = cfg["temperature"]
    if "max_tokens" in cfg:
        body["max_tokens"] = cfg["max_tokens"]
    if stream:
        body["stream_options"] = {"include_usage": True}
    body.update(cfg["extra"])
    return body


def _redact(text, key):
    text = str(text)
    if key:
        text = text.replace(key, "***")
    return text


def _error_from_body(status, raw, key, line):
    detail = ""
    code = ""
    try:
        parsed = _json.loads(raw)
        err = parsed.get("error") if isinstance(parsed, dict) else None
        if isinstance(err, dict):
            detail = str(err.get("message") or "")
            code = str(err.get("code") or err.get("type") or "")
        elif isinstance(err, str):
            detail = err
    except (ValueError, AttributeError):
        detail = raw.strip()[:300]
    detail = _redact(detail, key)
    hint = ""
    if status in (401, 403):
        hint = " — راجع إن المفتاح المحفوظ صح ولسه شغال"
    elif status == 404:
        hint = " — راجع الرابط الأساسي واسم النموذج"
    elif status == 429:
        hint = " — المزود بيقول استنى شوية (حد معدل/رصيد)"
    msg = f"طلب الذكاء فشل بحالة {status}"
    if code:
        msg += f" ({code})"
    if detail:
        msg += f": {detail}"
    return SahlError(msg + hint, line)


def _prepare(raw_config, messages, line):
    cfg = normalize_ai_config(raw_config, line)
    if not cfg["model"]:
        raise SahlError(
            "إعداد الذكاء ناقص «نموذج» — حط اسم النموذج عند مزودك في "
            "الإعدادات أو في متغير بيئة SAHL_AI_MODEL", line)
    key = _resolve_key(cfg)
    if key is None and not cfg["allow_no_key"]:
        raise SahlError(
            "مفيش مفتاح API: احفظه بـ احفظ_آمن(\""
            + cfg["secure_key"] + "\"، المفتاح) أو حطه في متغير بيئة "
            + cfg["env_var"] + " — المفتاح مايتكتبش في الكود أبداً. "
            "لخادم محلي من غير مفتاح حط \"بدون_مفتاح\": صح", line)
    return cfg, key, _normalize_messages(messages, line)


def _request(cfg, key, body):
    headers = {"Content-Type": "application/json",
               "Accept": "application/json, text/event-stream",
               "User-Agent": "Sahl/1.0"}
    headers.update(cfg["headers"])
    if key:
        headers["Authorization"] = "Bearer " + key
    return urllib.request.Request(
        cfg["endpoint"],
        data=_json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers=headers, method="POST")


def _sleep_backoff(cfg, attempt, retry_after=None):
    delay = cfg["retry_delay"] * (2 ** attempt)
    if retry_after:
        try:
            delay = max(delay, min(float(retry_after), 30.0))
        except (TypeError, ValueError):
            pass
    if delay > 0:
        time.sleep(delay)


def _content_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and part.get("type") in (
                    "text", "output_text", None):
                parts.append(str(part.get("text") or ""))
            elif isinstance(part, str):
                parts.append(part)
        return "".join(parts)
    return "" if content is None else str(content)


def _usage_dict(usage):
    usage = usage if isinstance(usage, dict) else {}
    prompt = usage.get("prompt_tokens", usage.get("input_tokens", 0)) or 0
    completion = usage.get(
        "completion_tokens", usage.get("output_tokens", 0)) or 0
    total = usage.get("total_tokens") or (prompt + completion)
    return {"رموز_الادخال": prompt, "prompt_tokens": prompt,
            "رموز_الاخراج": completion, "completion_tokens": completion,
            "رموز_كلية": total, "total_tokens": total}


def _result_dict(text, model, finish, usage, raw_id="", chunks=None,
                 tool_calls=None):
    out = {"نص": text, "text": text,
           "نموذج": model, "model": model,
           "سبب_الانتهاء": finish, "finish_reason": finish,
           "استخدام": _usage_dict(usage), "usage": _usage_dict(usage),
           "معرف": raw_id, "id": raw_id}
    if chunks is not None:
        out["أجزاء"] = chunks
        out["chunks"] = chunks
    if tool_calls:
        out["نداءات_أدوات"] = tool_calls
        out["tool_calls"] = tool_calls
    return out


def _parse_completion(raw, cfg, key, line):
    try:
        parsed = _json.loads(raw)
    except ValueError:
        raise SahlError(
            "رد مزود الذكاء مش JSON سليم: "
            + _redact(raw.strip()[:200], key), line)
    if not isinstance(parsed, dict) or not parsed.get("choices"):
        err = parsed.get("error") if isinstance(parsed, dict) else None
        if err:
            raise _error_from_body(200, raw, key, line)
        raise SahlError("رد مزود الذكاء مفيهوش choices — "
                        "اتأكد إن المزود متوافق مع OpenAI", line)
    choice = parsed["choices"][0] or {}
    message = choice.get("message") or choice.get("delta") or {}
    return _result_dict(
        _content_text(message.get("content")),
        parsed.get("model") or cfg["model"],
        choice.get("finish_reason") or "",
        parsed.get("usage"), parsed.get("id") or "",
        tool_calls=message.get("tool_calls"))


def ai_chat(raw_config, messages, line=None):
    """محادثة_ذكاء(اعداد، رسائل) -> قاموس نص/نموذج/استخدام رموز."""
    cfg, key, msgs = _prepare(raw_config, messages, line)
    body = _payload(cfg, msgs, stream=False)
    last_error = None
    for attempt in range(cfg["retries"] + 1):
        try:
            with urllib.request.urlopen(
                    _request(cfg, key, body),
                    timeout=cfg["timeout"]) as resp:
                raw = resp.read().decode("utf-8", "replace")
            return _parse_completion(raw, cfg, key, line)
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace") if e.fp else ""
            last_error = _error_from_body(e.code, raw, key, line)
            if e.code not in _RETRY_STATUS or attempt >= cfg["retries"]:
                raise last_error
            _sleep_backoff(cfg, attempt,
                           e.headers.get("Retry-After") if e.headers
                           else None)
        except (urllib.error.URLError, OSError) as e:
            last_error = SahlError(
                "مش قادر أوصل لمزود الذكاء «" + cfg["base_url"] + "»: "
                + _redact(getattr(e, "reason", e), key), line)
            if attempt >= cfg["retries"]:
                raise last_error
            _sleep_backoff(cfg, attempt)
    raise last_error  # pragma: no cover


def _call_chunk(callback, call_value, chunk, line):
    if callback is None:
        return
    if call_value is not None:
        call_value(callback, [chunk], line)
    elif callable(callback):
        callback(chunk)
    else:
        raise SahlError(
            "دالة جزء التدفق لازم تكون دالة: "
            "محادثة_ذكاء_متدفقة(اعداد، رسائل، دالة(جزء) { ... })", line)


def ai_chat_stream(raw_config, messages, callback=None, line=None,
                   call_value=None):
    """محادثة متدفقة SSE: الدالة بتستلم كل جزء نصي أول ما يوصل.

    إعادة المحاولة بتحصل بس قبل أول جزء (أخطاء HTTP/اتصال)؛ لو
    التدفق اتقطع بعد أجزاء وصلت، بنرمي خطأ فيه النص الجزئي بدل
    ما نعيد ونكرر الرد.
    """
    cfg, key, msgs = _prepare(raw_config, messages, line)
    body = _payload(cfg, msgs, stream=True)
    for attempt in range(cfg["retries"] + 1):
        chunks = []
        try:
            with urllib.request.urlopen(
                    _request(cfg, key, body),
                    timeout=cfg["timeout"]) as resp:
                ctype = (resp.headers.get("Content-Type") or "")
                if "text/event-stream" not in ctype:
                    raw = resp.read().decode("utf-8", "replace")
                    result = _parse_completion(raw, cfg, key, line)
                    if result["text"]:
                        _call_chunk(callback, call_value,
                                    result["text"], line)
                        result["أجزاء"] = [result["text"]]
                        result["chunks"] = [result["text"]]
                    return result
                return _read_sse(resp, cfg, key, callback, call_value,
                                 line)
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace") if e.fp else ""
            error = _error_from_body(e.code, raw, key, line)
            if e.code not in _RETRY_STATUS or attempt >= cfg["retries"]:
                raise error
            _sleep_backoff(cfg, attempt,
                           e.headers.get("Retry-After") if e.headers
                           else None)
        except (urllib.error.URLError, OSError) as e:
            error = SahlError(
                "مش قادر أوصل لمزود الذكاء «" + cfg["base_url"] + "»: "
                + _redact(getattr(e, "reason", e), key), line)
            if attempt >= cfg["retries"]:
                raise error
            _sleep_backoff(cfg, attempt)
    raise SahlError("طلب الذكاء المتدفق فشل", line)  # pragma: no cover


def _read_sse(resp, cfg, key, callback, call_value, line):
    chunks = []
    usage = None
    finish = ""
    model = cfg["model"]
    raw_id = ""
    tool_calls = []
    data_lines = []

    def dispatch():
        nonlocal usage, finish, model, raw_id
        if not data_lines:
            return False
        data = "\n".join(data_lines)
        data_lines.clear()
        if data.strip() == "[DONE]":
            return True
        try:
            event = _json.loads(data)
        except ValueError:
            raise SahlError(
                "جزء تدفق ذكاء مش JSON سليم: "
                + _redact(data.strip()[:200], key), line)
        if isinstance(event, dict) and event.get("error"):
            raise _error_from_body(200, data, key, line)
        model = event.get("model") or model
        raw_id = event.get("id") or raw_id
        if event.get("usage"):
            usage = event["usage"]
        for choice in event.get("choices") or []:
            delta = choice.get("delta") or choice.get("message") or {}
            piece = _content_text(delta.get("content"))
            if piece:
                chunks.append(piece)
                _call_chunk(callback, call_value, piece, line)
            if delta.get("tool_calls"):
                tool_calls.extend(delta["tool_calls"])
            if choice.get("finish_reason"):
                finish = choice["finish_reason"]
        return False

    try:
        for raw_line in resp:
            text = raw_line.decode("utf-8", "replace").rstrip("\r\n")
            if text == "":
                if dispatch():
                    break
            elif text.startswith(":"):
                continue  # تعليق/نبضة SSE
            elif text.startswith("data:"):
                data_lines.append(text[5:].lstrip())
            # event:/id:/retry: بتتتجاهل — البيانات في data بس
        else:
            dispatch()
    except SahlError:
        raise
    except (OSError, urllib.error.URLError) as e:
        partial = "".join(chunks)
        raise SahlError(
            "تدفق الذكاء اتقطع في النص: " + _redact(e, key)
            + (f" — النص الجزئي: {partial[:200]}" if partial else ""),
            line)
    return _result_dict("".join(chunks), model, finish, usage, raw_id,
                        chunks=chunks, tool_calls=tool_calls or None)


# ================= WebSocket (مقبس_ويب) =================

_WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
_WS_MAX_MESSAGE = 4 * 1024 * 1024


class _BufferedSocket:
    def __init__(self, sock, leftover=b""):
        self.sock = sock
        self.buf = bytearray(leftover)

    def read_exact(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(max(4096, n - len(self.buf)))
            if not chunk:
                raise ConnectionError("الاتصال اتقفل من الطرف التاني")
            self.buf += chunk
        out = bytes(self.buf[:n])
        del self.buf[:n]
        return out


class SahlWebSocket:
    """مقبض مقبس ويب في المفسر: خيط قارئ + طابور رسائل + دوال رد."""

    def __init__(self, url, options, call_value, line):
        self.url = url
        self.state = "connecting"
        self.error = ""
        self.protocol = ""
        self._queue = queue.Queue()
        self._send_lock = threading.Lock()
        self._closed = threading.Event()
        self._call_value = call_value
        self._line = line
        self._on_message = options.get("on_message")
        self._on_open = options.get("on_open")
        self._on_error = options.get("on_error")
        self._on_close = options.get("on_close")
        self._connect(options)
        self.state = "open"
        self._reader = threading.Thread(target=self._read_loop,
                                        daemon=True, name="sahl-websocket")
        self._reader.start()
        self._fire(self._on_open, [])

    def __repr__(self):
        return f"<مقبس_ويب {self.state} {self.url}>"

    def _fire(self, fn, args):
        if fn is None:
            return
        try:
            if self._call_value is not None:
                self._call_value(fn, args, self._line)
            elif callable(fn):
                fn(*args)
        except Exception as e:  # دالة رد المستخدم ماتوقعش القارئ
            self.error = f"دالة رد مقبس الويب رمت خطأ: {e}"

    def _connect(self, options):
        parts = urllib.parse.urlparse(self.url)
        if parts.scheme not in ("ws", "wss") or not parts.hostname:
            raise SahlError(
                f"رابط مقبس ويب غلط «{self.url}» — لازم يبدأ بـ "
                "ws:// أو wss://", self._line)
        if parts.username or parts.password or parts.fragment:
            raise SahlError(
                "رابط مقبس الويب ماينفعش يكون فيه كلمة سر أو جزء (#) — "
                "المفتاح من التخزين الآمن في خيارات المقبس", self._line)
        secure = parts.scheme == "wss"
        port = parts.port or (443 if secure else 80)
        timeout = options.get("timeout", 15)
        try:
            sock = socket.create_connection((parts.hostname, port),
                                            timeout=timeout)
            if secure:
                context = ssl.create_default_context()
                sock = context.wrap_socket(sock,
                                           server_hostname=parts.hostname)
        except OSError as e:
            raise SahlError(
                f"مش قادر أوصل لمقبس الويب «{self.url}»: {e}", self._line)
        sock.settimeout(timeout)
        self._sock = sock
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        ws_key = base64.b64encode(os.urandom(16)).decode("ascii")
        host_header = parts.hostname
        if (secure and port != 443) or (not secure and port != 80):
            host_header += f":{port}"
        lines = [
            f"GET {path} HTTP/1.1",
            f"Host: {host_header}",
            "Upgrade: websocket",
            "Connection: Upgrade",
            f"Sec-WebSocket-Key: {ws_key}",
            "Sec-WebSocket-Version: 13",
            "User-Agent: Sahl/1.0",
        ]
        protocols = options.get("protocols") or []
        if protocols:
            lines.append("Sec-WebSocket-Protocol: "
                         + ", ".join(str(p) for p in protocols))
        for k, v in (options.get("headers") or {}).items():
            lines.append(f"{k}: {v}")
        try:
            sock.sendall(("\r\n".join(lines) + "\r\n\r\n")
                         .encode("utf-8"))
            raw = b""
            while b"\r\n\r\n" not in raw:
                chunk = sock.recv(4096)
                if not chunk:
                    raise ConnectionError("الخادم قفل قبل ما يكمل المصافحة")
                raw += chunk
                if len(raw) > 65536:
                    raise ConnectionError("رد مصافحة مقبس الويب كبير زيادة")
        except OSError as e:
            sock.close()
            raise SahlError(
                f"مصافحة مقبس الويب فشلت مع «{self.url}»: {e}",
                self._line)
        head, _, leftover = raw.partition(b"\r\n\r\n")
        status_line = head.split(b"\r\n", 1)[0].decode("latin-1")
        if " 101" not in status_line:
            sock.close()
            raise SahlError(
                f"الخادم رفض مقبس الويب ({status_line.strip()}) — "
                "اتأكد إن الرابط WebSocket فعلاً", self._line)
        expected = base64.b64encode(hashlib.sha1(
            (ws_key + _WS_GUID).encode("ascii")).digest()).decode("ascii")
        headers = {}
        for row in head.split(b"\r\n")[1:]:
            if b":" in row:
                k, v = row.split(b":", 1)
                headers[k.strip().lower().decode("latin-1")] = \
                    v.strip().decode("latin-1")
        if headers.get("sec-websocket-accept") != expected:
            sock.close()
            raise SahlError(
                "مصافحة مقبس الويب غلط: Sec-WebSocket-Accept مش مطابقة",
                self._line)
        self.protocol = headers.get("sec-websocket-protocol", "")
        sock.settimeout(None)
        self._io = _BufferedSocket(sock, leftover)

    def _send_frame(self, opcode, payload):
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        length = len(payload)
        if length < 126:
            header = struct.pack("!BB", 0x80 | opcode, 0x80 | length)
        elif length <= 0xFFFF:
            header = struct.pack("!BBH", 0x80 | opcode, 0x80 | 126, length)
        else:
            header = struct.pack("!BBQ", 0x80 | opcode, 0x80 | 127, length)
        with self._send_lock:
            self._sock.sendall(header + mask + masked)

    def send(self, text, line=None):
        if self.state != "open":
            raise SahlError(
                f"مقبس الويب مش مفتوح (حالته {self.state}) — "
                "ماينفعش تبعت عليه", line)
        try:
            data = str(text).encode("utf-8")
            # رسائل كبيرة بتتقسم إطارات متتابعة (continuation)
            first = True
            while True:
                chunk, data = data[:65536], data[65536:]
                opcode = 0x1 if first else 0x0
                if data:
                    # إطار مش أخير: FIN=0
                    self._send_frame_fin(opcode, chunk, fin=False)
                else:
                    self._send_frame(opcode, chunk)
                    break
                first = False
        except OSError as e:
            self._fail(f"إرسال مقبس الويب فشل: {e}")
            raise SahlError(self.error, line)
        return True

    def _send_frame_fin(self, opcode, payload, fin):
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        length = len(payload)
        b0 = (0x80 if fin else 0) | opcode
        if length < 126:
            header = struct.pack("!BB", b0, 0x80 | length)
        elif length <= 0xFFFF:
            header = struct.pack("!BBH", b0, 0x80 | 126, length)
        else:
            header = struct.pack("!BBQ", b0, 0x80 | 127, length)
        with self._send_lock:
            self._sock.sendall(header + mask + masked)

    def _fail(self, message):
        if self.state == "open":
            self.state = "error"
        self.error = message
        self._fire(self._on_error, [message])

    def _read_loop(self):
        fragments = bytearray()
        fragment_opcode = None
        try:
            while not self._closed.is_set():
                b0, b1 = self._io.read_exact(2)
                fin = bool(b0 & 0x80)
                opcode = b0 & 0x0F
                masked = bool(b1 & 0x80)
                length = b1 & 0x7F
                if length == 126:
                    length = struct.unpack("!H",
                                           self._io.read_exact(2))[0]
                elif length == 127:
                    length = struct.unpack("!Q",
                                           self._io.read_exact(8))[0]
                if length > _WS_MAX_MESSAGE:
                    raise ConnectionError(
                        "رسالة مقبس ويب أكبر من حد 4MB — الاتصال اتقفل")
                mask = self._io.read_exact(4) if masked else None
                payload = self._io.read_exact(length) if length else b""
                if mask:
                    payload = bytes(b ^ mask[i % 4]
                                    for i, b in enumerate(payload))
                if opcode == 0x9:      # ping -> pong
                    self._send_frame(0xA, payload)
                    continue
                if opcode == 0xA:      # pong: تجاهل
                    continue
                if opcode == 0x8:      # close
                    break
                if opcode in (0x1, 0x2):
                    fragments = bytearray(payload)
                    fragment_opcode = opcode
                elif opcode == 0x0:
                    fragments += payload
                else:
                    raise ConnectionError(
                        f"إطار مقبس ويب مش معروف (opcode {opcode})")
                if len(fragments) > _WS_MAX_MESSAGE:
                    raise ConnectionError(
                        "رسالة مقبس ويب أكبر من حد 4MB — الاتصال اتقفل")
                if fin and fragment_opcode is not None:
                    text = bytes(fragments).decode("utf-8", "replace")
                    fragments = bytearray()
                    fragment_opcode = None
                    self._queue.put(text)
                    self._fire(self._on_message, [text])
        except (ConnectionError, OSError) as e:
            if not self._closed.is_set():
                self._fail(str(e))
        finally:
            if self.state == "open":
                self.state = "closed"
            self._closed.set()
            try:
                self._sock.close()
            except OSError:
                pass
            self._fire(self._on_close, [])

    def receive(self, timeout=5):
        try:
            return self._queue.get(timeout=max(0.0, float(timeout)))
        except queue.Empty:
            return None

    def close(self):
        if self.state == "open":
            self.state = "closed"
            try:
                self._send_frame(0x8, b"")
            except OSError:
                pass
        self._closed.set()
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self._sock.close()
        except OSError:
            pass
        return True

    def status(self):
        return {"الحالة": self.state, "state": self.state,
                "الرابط": self.url, "url": self.url,
                "خطأ": self.error, "error": self.error,
                "بروتوكول": self.protocol, "protocol": self.protocol,
                "رسائل_منتظرة": self._queue.qsize(),
                "queued": self._queue.qsize()}


_WS_OPTION_ALIASES = {
    "ترويسات": "headers", "headers": "headers",
    "مهلة": "timeout", "timeout": "timeout",
    "بروتوكولات": "protocols", "protocols": "protocols",
    "عند_رسالة": "on_message", "on_message": "on_message",
    "عند_فتح": "on_open", "on_open": "on_open",
    "عند_خطأ": "on_error", "عند_خطا": "on_error",
    "on_error": "on_error",
    "عند_اغلاق": "on_close", "عند_إغلاق": "on_close",
    "on_close": "on_close",
    "مفتاح_آمن": "secure_key", "secure_key": "secure_key",
    "متغير_بيئة": "env_var", "env_var": "env_var",
}


def open_websocket(url, options=None, callback=None, line=None,
                   call_value=None):
    if not isinstance(url, str):
        raise SahlError("مقبس_ويب بتاخد رابط نصي ws:// أو wss://", line)
    opts = {}
    if isinstance(options, dict):
        for k, v in options.items():
            canon = _WS_OPTION_ALIASES.get(str(k))
            if canon is None:
                raise SahlError(
                    f"خيار مقبس ويب مش معروف «{k}» — المتاح: ترويسات، "
                    "مهلة، بروتوكولات، عند_رسالة، عند_فتح، عند_خطأ، "
                    "عند_اغلاق، مفتاح_آمن، متغير_بيئة", line)
            opts.setdefault(canon, v)
    elif options is not None:
        if callback is None:
            callback = options
        else:
            raise SahlError(
                "مقبس_ويب: القيمة التانية يا قاموس خيارات يا دالة رسالة",
                line)
    if callback is not None:
        opts["on_message"] = callback
    if opts.get("headers") is not None \
            and not isinstance(opts["headers"], dict):
        raise SahlError("خيار مقبس الويب «ترويسات» لازم يكون قاموس", line)
    timeout = opts.get("timeout", 15)
    if isinstance(timeout, bool) \
            or not isinstance(timeout, (int, float)) \
            or not 1 <= timeout <= 120:
        raise SahlError("خيار مقبس الويب «مهلة» لازم رقم من 1 لـ 120",
                        line)
    opts["timeout"] = timeout
    if opts.get("secure_key") or opts.get("env_var"):
        cfg = {"secure_key": opts.get("secure_key") or _DEFAULT_SECURE_KEY,
               "env_var": opts.get("env_var") or _DEFAULT_ENV}
        key = _resolve_key(cfg)
        if key is None:
            raise SahlError(
                "مفيش مفتاح لمقبس الويب في التخزين الآمن أو متغير "
                "البيئة — احفظه بـ احفظ_آمن الأول", line)
        headers = dict(opts.get("headers") or {})
        headers.setdefault("Authorization", "Bearer " + key)
        opts["headers"] = headers
    return SahlWebSocket(url, opts, call_value, line)


def _need_ws(value, name, line):
    if not isinstance(value, SahlWebSocket):
        raise SahlError(
            f"الدالة «{name}» مستنية مقبس من مقبس_ويب(...) أول قيمة",
            line)
    return value


def ws_send(a, line):
    if len(a) != 2:
        raise SahlError("ابعت_مقبس بتاخد مقبس ونص", line)
    return _need_ws(a[0], "ابعت_مقبس", line).send(a[1], line)


def ws_receive(a, line):
    if not 1 <= len(a) <= 2:
        raise SahlError("استقبل_مقبس بتاخد مقبس ومهلة اختيارية", line)
    timeout = a[1] if len(a) > 1 else 5
    if isinstance(timeout, bool) \
            or not isinstance(timeout, (int, float)) \
            or not 0 <= timeout <= 300:
        raise SahlError("مهلة استقبل_مقبس لازم رقم من 0 لـ 300 ثانية",
                        line)
    return _need_ws(a[0], "استقبل_مقبس", line).receive(timeout)


def ws_close(a, line):
    if len(a) != 1:
        raise SahlError("اقفل_مقبس بتاخد مقبس واحد", line)
    return _need_ws(a[0], "اقفل_مقبس", line).close()


def ws_status(a, line):
    if len(a) != 1:
        raise SahlError("حالة_مقبس بتاخد مقبس واحد", line)
    return _need_ws(a[0], "حالة_مقبس", line).status()
