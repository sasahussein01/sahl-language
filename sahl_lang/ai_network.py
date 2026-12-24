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

from .builtins import SECURE_STORE  # noqa: F401  (نفس قاموس builtins)
from .errors import SahlError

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
    "نموذج_تضمين": "embedding_model",
    "embedding_model": "embedding_model",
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
                "رابط_أساسي، نموذج، نموذج_تضمين، مفتاح_آمن، "
                "متغير_بيئة، حرارة، "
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

    embedding_model = cfg.get("embedding_model")
    if embedding_model is not None and not isinstance(
            embedding_model, str):
        raise SahlError(
            "إعداد الذكاء «نموذج_تضمين» لازم يكون نص", line)
    embedding_model = (embedding_model or "").strip()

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
    for bad in ("model", "messages", "stream", "tools"):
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
    if embedding_model:
        out["نموذج_تضمين"] = embedding_model
        out["embedding_model"] = embedding_model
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
        tool_calls = msg.get("tool_calls", msg.get("نداءات_أدوات"))
        if content is None and tool_calls:
            content = ""  # مساعد بينادي أداة: المحتوى ممكن يكون فاضي
        if not isinstance(content, str):
            raise SahlError(
                f"محتوى رسالة الذكاء رقم {i + 1} لازم يكون نص", line)
        item = {"role": roles[str(role)], "content": content}
        if msg.get("name") or msg.get("اسم"):
            item["name"] = str(msg.get("name") or msg.get("اسم"))
        if tool_calls:
            if not isinstance(tool_calls, list):
                raise SahlError(
                    "«نداءات_أدوات» في رسالة المساعد لازم تكون قائمة",
                    line)
            item["tool_calls"] = tool_calls
        tool_call_id = msg.get("tool_call_id",
                               msg.get("معرف_نداء_أداة"))
        if tool_call_id:
            item["tool_call_id"] = str(tool_call_id)
        out.append(item)
    return out


def _payload(cfg, messages, stream, tools=None):
    body = {"model": cfg["model"], "messages": messages,
            "stream": bool(stream)}
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"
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
    return _request_url(cfg, key, cfg["endpoint"], body, "POST")


def _request_url(cfg, key, url, body=None, method="POST"):
    headers = {"Content-Type": "application/json",
               "Accept": "application/json, text/event-stream",
               "User-Agent": "Sahl/1.0"}
    headers.update(cfg["headers"])
    if key:
        headers["Authorization"] = "Bearer " + key
    data = None
    if body is not None:
        data = _json.dumps(body, ensure_ascii=False).encode("utf-8")
    return urllib.request.Request(
        url, data=data, headers=headers, method=method)


def _api_url(cfg, suffix):
    """رابط نقطة API من الرابط الأساسي (بيشيل /chat/completions لو
    المستخدم حط نقطة المحادثة كاملة في الرابط الأساسي)."""
    base = cfg["base_url"]
    if base.endswith("/chat/completions"):
        base = base[: -len("/chat/completions")]
    return base + suffix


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


def _chat_once(cfg, key, msgs, tools, line):
    """طلب محادثة واحد بإعادة محاولة — بيرجع قاموس النتيجة."""
    body = _payload(cfg, msgs, stream=False, tools=tools)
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


def ai_chat(raw_config, messages, line=None):
    """محادثة_ذكاء(اعداد، رسائل) -> قاموس نص/نموذج/استخدام رموز."""
    cfg, key, msgs = _prepare(raw_config, messages, line)
    return _chat_once(cfg, key, msgs, None, line)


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
                merge_tool_call_deltas(tool_calls,
                                       delta["tool_calls"])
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


# ================= موجة 23: أدوات ذكاء/تضمين/نماذج/رموز =================
# نداء أدوات حقيقي (tool calling) بنفس شكل OpenAI: النموذج بيطلب
# أداة، سهل بتنفذ دالة سهل محلية وترجع نتيجتها للنموذج، لحد ما
# يرد رد نهائي أو تخلص الجولات. مفيش تنفيذ لأي كود جاي من النموذج
# غير الأدوات اللي المطور عرّفها بنفسه بـ«أداة_ذكاء».

_TOOL_NAME_RE = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
_SCHEMA_TYPES = {
    "نص": "string", "string": "string", "رقم": "number",
    "number": "number", "صحيح": "integer", "integer": "integer",
    "منطقي": "boolean", "boolean": "boolean", "قائمة": "array",
    "array": "array", "قاموس": "object", "object": "object",
}


def _schema_from_params(params, line):
    """معاملات أداة -> JSON Schema. يقبل مخطط كامل (خصائص/مطلوب أو
    properties/required) أو اختصار {اسم: "نص"} / {اسم: {نوع، وصف}}."""
    if params is None:
        return {"type": "object", "properties": {}}
    if not isinstance(params, dict):
        raise SahlError(
            "معاملات «أداة_ذكاء» لازم تكون قاموس: "
            "{\"المدينة\": \"نص\"} أو مخطط خصائص/مطلوب", line)
    props = params.get("properties", params.get("خصائص"))
    if props is not None or "type" in params or "نوع" in params:
        if not isinstance(props, dict):
            raise SahlError("«خصائص» معاملات الأداة لازم تكون قاموس",
                            line)
        required = params.get("required", params.get("مطلوب")) or []
        schema = {"type": "object",
                  "properties": {str(k): _prop_schema(v, line)
                                 for k, v in props.items()}}
        if required:
            schema["required"] = [str(x) for x in required]
        return schema
    required = []
    properties = {}
    for name, spec in params.items():
        properties[str(name)] = _prop_schema(spec, line)
        if isinstance(spec, dict) and (spec.get("مطلوب")
                                       or spec.get("required")):
            required.append(str(name))
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return schema


def _prop_schema(spec, line):
    if isinstance(spec, str):
        kind = _SCHEMA_TYPES.get(spec.strip().lower())
        if kind is None:
            raise SahlError(
                f"نوع معامل أداة مش معروف «{spec}» — المتاح: نص، "
                "رقم، صحيح، منطقي، قائمة، قاموس", line)
        return {"type": kind}
    if isinstance(spec, dict):
        out = {}
        kind = spec.get("type", spec.get("نوع", "string"))
        kind = _SCHEMA_TYPES.get(str(kind).strip().lower())
        if kind is None:
            raise SahlError(f"نوع معامل أداة مش معروف «{kind}»", line)
        out["type"] = kind
        desc = spec.get("description", spec.get("وصف"))
        if desc:
            out["description"] = str(desc)
        enum = spec.get("enum", spec.get("قيم"))
        if isinstance(enum, list):
            out["enum"] = enum
        items = spec.get("items", spec.get("عناصر"))
        if items is not None:
            out["items"] = _prop_schema(items, line)
        return out
    raise SahlError("مواصفة معامل الأداة لازم تكون نص نوع أو قاموس",
                    line)


def make_ai_tool(name, description, params=None, fn=None, line=None):
    """أداة_ذكاء(اسم، وصف، معاملات؟، دالة؟) — تعريف أداة للنموذج.
    الاسم لازم حروف لاتينية/أرقام/_/- (قيد مزودي OpenAI-compatible)."""
    if not isinstance(name, str) or not _TOOL_NAME_RE.match(name):
        raise SahlError(
            f"اسم أداة الذكاء «{name}» غلط — المزود بيطلب حروف "
            "لاتينية وأرقام و_ و- بس (لحد 64)، زي get_weather. "
            "الوصف والمعاملات بالعربي عادي", line)
    if not isinstance(description, str) or not description.strip():
        raise SahlError(
            "«أداة_ذكاء» محتاجة وصف واضح للنموذج يفهم بيه امتى "
            "يستخدم الأداة", line)
    schema = _schema_from_params(params, line)
    return {"__ai_tool": True, "اسم": name, "name": name,
            "وصف": description, "description": description,
            "معاملات": schema, "parameters": schema, "دالة": fn}


def _tool_wire_specs(tools, line):
    """قائمة أدوات سهل -> (مواصفات سلك OpenAI، قاموس اسم->أداة)."""
    if not isinstance(tools, list) or not tools:
        raise SahlError(
            "«محادثة_ذكاء_بأدوات» محتاجة قائمة أدوات من "
            "«أداة_ذكاء(...)»", line)
    if len(tools) > 64:
        raise SahlError("أدوات الذكاء حدها 64 أداة في المحادثة", line)
    wire, by_name = [], {}
    for tool in tools:
        if not isinstance(tool, dict) or not tool.get("__ai_tool"):
            raise SahlError(
                "كل أداة لازم تتعرف بـ«أداة_ذكاء(اسم، وصف، "
                "معاملات، دالة)»", line)
        if tool["name"] in by_name:
            raise SahlError(
                f"أداة ذكاء مكررة الاسم «{tool['name']}»", line)
        if tool.get("دالة") is None:
            raise SahlError(
                f"الأداة «{tool['name']}» مفيهاش دالة تنفيذ — "
                "«محادثة_ذكاء_بأدوات» بتنفذ الأدوات محلياً، مرر "
                "الدالة رابع قيمة في «أداة_ذكاء»", line)
        by_name[tool["name"]] = tool
        wire.append({"type": "function", "function": {
            "name": tool["name"],
            "description": tool["description"],
            "parameters": tool["parameters"]}})
    return wire, by_name


def merge_tool_call_deltas(acc, deltas):
    """دمج أجزاء نداءات الأدوات المتدفقة بالفهرس: الاسم ومعاملات
    JSON بتيجي مقطعة على أجزاء SSE ولازم تتجمع مش تتكدس خام."""
    for delta in deltas or []:
        if not isinstance(delta, dict):
            continue
        idx = delta.get("index")
        if not isinstance(idx, int) or isinstance(idx, bool):
            idx = len(acc)
        while len(acc) <= idx:
            acc.append({"id": "", "type": "function",
                        "function": {"name": "", "arguments": ""}})
        slot = acc[idx]
        if delta.get("id"):
            slot["id"] = str(delta["id"])
        if delta.get("type"):
            slot["type"] = str(delta["type"])
        fn = delta.get("function") or {}
        if isinstance(fn, dict):
            if fn.get("name"):
                slot["function"]["name"] += str(fn["name"])
            if fn.get("arguments"):
                slot["function"]["arguments"] += str(fn["arguments"])
    return acc


def _tool_result_text(value):
    if isinstance(value, str):
        text = value
    elif value is None:
        text = ""
    elif isinstance(value, bool):
        text = "true" if value else "false"
    else:
        try:
            text = _json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError):
            text = str(value)
    return text[:8000]  # سقف نتيجة أداة واحدة عشان السياق ماينفجرش


def ai_chat_tools(raw_config, messages, tools, max_rounds=5,
                  line=None, call_value=None):
    """محادثة_ذكاء_بأدوات(اعداد، رسائل، أدوات، جولات؟): حلقة نداء
    أدوات كاملة. خطأ أداة/معاملات غلط بيرجع للنموذج كنتيجة أداة
    (مش بيوقع المحادثة) وبيتسجل في «سجل_أدوات»."""
    if isinstance(max_rounds, bool) or not isinstance(
            max_rounds, (int, float)) or int(max_rounds) != max_rounds \
            or not 1 <= max_rounds <= 20:
        raise SahlError("جولات «محادثة_ذكاء_بأدوات» من 1 لـ20", line)
    cfg, key, msgs = _prepare(raw_config, messages, line)
    wire, by_name = _tool_wire_specs(tools, line)
    history = list(msgs)
    log = []
    result = None
    for round_no in range(1, int(max_rounds) + 1):
        result = _chat_once(cfg, key, history, wire, line)
        calls = result.get("tool_calls") or []
        if not calls:
            result["سجل_أدوات"] = log
            result["tool_log"] = log
            result["جولات"] = round_no
            result["rounds"] = round_no
            result["رسائل"] = history + [
                {"role": "assistant", "content": result["text"]}]
            return result
        history.append({"role": "assistant",
                        "content": result["text"] or "",
                        "tool_calls": calls})
        for call in calls:
            fn_spec = (call.get("function") or {}) \
                if isinstance(call, dict) else {}
            name = str(fn_spec.get("name") or "")
            raw_args = fn_spec.get("arguments") or "{}"
            entry = {"أداة": name, "tool": name, "جولة": round_no,
                     "ناجحة": False, "ok": False}
            try:
                args = _json.loads(raw_args) \
                    if isinstance(raw_args, str) else raw_args
                if not isinstance(args, dict):
                    raise ValueError("معاملات الأداة لازم تكون قاموس")
            except ValueError as exc:
                args, error = {}, f"معاملات أداة مش JSON سليم: {exc}"
                entry["خطأ"] = error
                text = "خطأ: " + error
            else:
                entry["مدخلات"] = args
                entry["arguments"] = args
                tool = by_name.get(name)
                if tool is None:
                    text = (f"خطأ: أداة مش معروفة «{name}» — المتاح: "
                            + "، ".join(sorted(by_name)))
                    entry["خطأ"] = text
                else:
                    required = tool["parameters"].get("required") or []
                    missing = [r for r in required if r not in args]
                    if missing:
                        text = ("خطأ: معاملات ناقصة للأداة «" + name
                                + "»: " + "، ".join(missing))
                        entry["خطأ"] = text
                    else:
                        try:
                            fn = tool["دالة"]
                            if call_value is not None:
                                value = call_value(fn, [args], line)
                            elif callable(fn):
                                value = fn(args)
                            else:
                                raise SahlError(
                                    "دالة الأداة لازم تكون دالة سهل",
                                    line)
                            text = _tool_result_text(value)
                            entry["ناجحة"] = entry["ok"] = True
                            entry["ناتج"] = text
                            entry["result"] = text
                        except Exception as exc:  # خطأ أداة يرجع للنموذج
                            text = "خطأ أداة: " + str(
                                getattr(exc, "msg", exc))
                            entry["خطأ"] = text
            log.append(entry)
            history.append({
                "role": "tool", "content": text,
                "tool_call_id": str(call.get("id") or name)
                if isinstance(call, dict) else name})
    result["سجل_أدوات"] = log
    result["tool_log"] = log
    result["جولات"] = int(max_rounds)
    result["rounds"] = int(max_rounds)
    result["رسائل"] = history
    result["سبب_الانتهاء"] = "حد_الجولات"
    result["finish_reason"] = "tool_round_limit"
    return result


def _prepare_no_model(raw_config, line):
    cfg = normalize_ai_config(raw_config, line)
    key = _resolve_key(cfg)
    if key is None and not cfg["allow_no_key"]:
        raise SahlError(
            "مفيش مفتاح API: احفظه بـ احفظ_آمن(\""
            + cfg["secure_key"] + "\"، المفتاح) أو حطه في متغير بيئة "
            + cfg["env_var"] + " — المفتاح مايتكتبش في الكود أبداً. "
            "لخادم محلي من غير مفتاح حط \"بدون_مفتاح\": صح", line)
    return cfg, key


def _api_json(cfg, key, url, body, method, line, what):
    """طلب API واحد (تضمين/نماذج) بنفس إعادة المحاولة والتنقيح."""
    last_error = None
    for attempt in range(cfg["retries"] + 1):
        try:
            with urllib.request.urlopen(
                    _request_url(cfg, key, url, body, method),
                    timeout=cfg["timeout"]) as resp:
                raw = resp.read().decode("utf-8", "replace")
            try:
                return _json.loads(raw)
            except ValueError:
                raise SahlError(
                    f"رد {what} مش JSON سليم: "
                    + _redact(raw.strip()[:200], key), line)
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


def ai_embed(raw_config, inputs, line=None):
    """تضمين_ذكاء(اعداد، نص/قائمة نصوص): متجهات /embeddings حقيقية
    من المزود (نموذج_تضمين أو نموذج المحادثة). مفيش تضمين محلي
    مزيف — من غير مزود بييجي خطأ صريح."""
    cfg, key = _prepare_no_model(raw_config, line)
    model = cfg.get("embedding_model") or cfg["model"]
    if not model:
        raise SahlError(
            "«تضمين_ذكاء» محتاج «نموذج_تضمين» في الإعدادات (أو "
            "«نموذج») — اسم نموذج التضمين عند مزودك", line)
    texts = [inputs] if isinstance(inputs, str) else inputs
    if not isinstance(texts, list) or not texts or len(texts) > 128 \
            or any(not isinstance(t, str) or not t.strip()
                   for t in texts):
        raise SahlError(
            "«تضمين_ذكاء» بتاخد نص أو قائمة نصوص (لحد 128، "
            "مفيهاش فاضي)", line)
    parsed = _api_json(cfg, key, _api_url(cfg, "/embeddings"),
                       {"model": model, "input": texts}, "POST",
                       line, "التضمين")
    rows = parsed.get("data") if isinstance(parsed, dict) else None
    if not isinstance(rows, list) or len(rows) != len(texts):
        raise SahlError(
            "رد التضمين مفيهوش متجه لكل نص — اتأكد إن المزود "
            "بيدعم /embeddings بنفس شكل OpenAI", line)
    vectors = []
    for row in sorted(rows, key=lambda r: r.get("index", 0)
                      if isinstance(r, dict) else 0):
        vec = row.get("embedding") if isinstance(row, dict) else None
        if not isinstance(vec, list) or not vec or any(
                isinstance(x, bool) or not isinstance(x, (int, float))
                for x in vec):
            raise SahlError("متجه تضمين غلط الشكل من المزود", line)
        vectors.append([float(x) for x in vec])
    usage = _usage_dict(parsed.get("usage"))
    return {"متجهات": vectors, "vectors": vectors,
            "أبعاد": len(vectors[0]), "dimensions": len(vectors[0]),
            "نموذج": parsed.get("model") or model,
            "model": parsed.get("model") or model,
            "استخدام": usage, "usage": usage}


def ai_models(raw_config=None, line=None):
    """نماذج_ذكاء(اعداد؟): قائمة نماذج المزود من GET /models."""
    cfg, key = _prepare_no_model(raw_config, line)
    parsed = _api_json(cfg, key, _api_url(cfg, "/models"), None,
                       "GET", line, "النماذج")
    rows = parsed.get("data") if isinstance(parsed, dict) else None
    if not isinstance(rows, list):
        raise SahlError(
            "رد النماذج مفيهوش قائمة data — اتأكد إن المزود بيدعم "
            "/models بنفس شكل OpenAI", line)
    out = []
    for row in rows:
        if isinstance(row, dict) and row.get("id"):
            owner = str(row.get("owned_by") or "")
            out.append({"معرف": str(row["id"]), "id": str(row["id"]),
                        "مملوك_من": owner, "owned_by": owner})
    return out


def estimate_tokens(value, line=None):
    """تقدير_رموز(نص/رسائل): تقدير تقريبي بس (مش عدّاد مزود):
    العربي ~حرفين/رمز، اللاتيني ~4 حروف/رمز، +4 لكل رسالة."""
    if isinstance(value, list):
        total = 0
        for msg in value:
            if isinstance(msg, dict):
                content = msg.get("content",
                                  msg.get("محتوى", msg.get("نص", "")))
                total += 4 + estimate_tokens(str(content or ""), line)
            else:
                total += 4 + estimate_tokens(str(msg), line)
        return total
    if not isinstance(value, str):
        raise SahlError(
            "«تقدير_رموز» بتاخد نص أو قائمة رسائل", line)
    arabic = sum(1 for ch in value if "\u0600" <= ch <= "\u06ff")
    other = len(value) - arabic
    est = arabic / 2.0 + other / 4.0
    return int(est) + (1 if est > int(est) else 0)


def trim_messages(messages, max_tokens, line=None):
    """قص_محادثة(رسائل، حد_رموز): بيحتفظ برسائل النظام وبأحدث
    رسائل تكفي الحد التقديري، ويرجع رسائل بنفس صيغة الدور/المحتوى."""
    if isinstance(max_tokens, bool) or not isinstance(
            max_tokens, (int, float)) or max_tokens < 1:
        raise SahlError("حد «قص_محادثة» لازم رقم رموز موجب", line)
    msgs = _normalize_messages(messages, line)
    system = [m for m in msgs if m["role"] == "system"]
    rest = [m for m in msgs if m["role"] != "system"]
    budget = int(max_tokens) - estimate_tokens(system, line)
    kept, used = [], 0
    for msg in reversed(rest):
        cost = estimate_tokens([msg], line)
        if kept and used + cost > budget:
            break
        kept.append(msg)
        used += cost
    kept.reverse()
    # رسالة أداة يتيمة من غير نداء مساعد قبلها بتترفض عند مزودين
    while kept and kept[0]["role"] == "tool":
        kept.pop(0)
    return [{"دور": m["role"], "محتوى": m["content"],
             **({"نداءات_أدوات": m["tool_calls"]}
                if m.get("tool_calls") else {}),
             **({"معرف_نداء_أداة": m["tool_call_id"]}
                if m.get("tool_call_id") else {})}
            for m in system + kept]


def cosine_similarity(a, b, line=None):
    """تشابه_متجهات(أ، ب): تشابه جيب تمام -1..1 لمتجهات التضمين."""
    def vec(v, name):
        if not isinstance(v, list) or not v or any(
                isinstance(x, bool)
                or not isinstance(x, (int, float)) for x in v):
            raise SahlError(
                f"«تشابه_متجهات» {name} لازم قائمة أرقام مش فاضية",
                line)
        return [float(x) for x in v]
    va, vb = vec(a, "الأول"), vec(b, "الثاني")
    if len(va) != len(vb):
        raise SahlError(
            f"أبعاد المتجهين مختلفة: {len(va)} و{len(vb)}", line)
    dot = sum(x * y for x, y in zip(va, vb))
    na = sum(x * x for x in va) ** 0.5
    nb = sum(y * y for y in vb) ** 0.5
    if na == 0 or nb == 0:
        raise SahlError("متجه صفري مفيهوش اتجاه للتشابه", line)
    return max(-1.0, min(1.0, dot / (na * nb)))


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
