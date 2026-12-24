"""موجة 23 — ذكاء/بروتوكول أدوات/ويب أعمق (wave10 of 12h mission).

فوق الموجود (محادثة SSE متدفقة، WebSocket، متصفح WebView بتبويبات
ومتخفي وجسر JS وبطاقة ويب، GeckoView اختياري، مثال MCP):
- ذكاء: نداء أدوات حقيقي بحلقة تنفيذ محلية (أداة_ذكاء +
  محادثة_ذكاء_بأدوات)، تضمينات /embeddings، قائمة نماذج /models،
  تقدير رموز وقص محادثة وتشابه متجهات، ودمج أجزاء نداءات الأدوات
  المتدفقة بالفهرس (كانت بتتكدس خام).
- ويب: تنفيذ جافاسكربت بنتيجة راجعة، نص الصفحة ووضع قراءة،
  طباعة، مشاركة/نسخ رابط، دوال رد تقدم/خطأ/تنزيل، وسياسة أذونات
  ويب (كاميرا/ميكروفون/موقع — الرفض هو الافتراضي دايماً).
- MCP: خادم stdio حي في الأدوات (sahl_lang/mcp_server.py، أمر
  `sahlc mcp`) بأدوات قراءة بس محصورة في جذر، وموارد ومطالبات.

حدود صريحة: الذكاء محتاج مزود ومفتاح المستخدم (مفيش نموذج محلي
مزيف)؛ تقدير الرموز تقريبي مش عدّاد مزود؛ وضع القراءة استخراج
نص بسيط مش محرك Readability كامل؛ أذونات الويب سياسة تطبيق —
منح كاميرا/موقع فعلياً محتاج إذن نظام التطبيق نفسه كمان.
المفسر: الويب نموذج حالة رمزي بنفس الحدود، والتنفيذ في APK.
"""
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE23_ARITY", "make_wave23_builtins", "check_wave23",
           "WEB_PERMISSION_KINDS"]

# (عربي، إنجليزي، دالة Java، أدنى، أقصى)
_SPECS = [
    ("أداة_ذكاء", "ai_tool", "SahlAI.aiTool", 2, 4),
    ("محادثة_ذكاء_بأدوات", "ai_chat_tools", "SahlAI.aiChatTools", 3, 4),
    ("تضمين_ذكاء", "ai_embed", "SahlAI.aiEmbed", 2, 2),
    ("نماذج_ذكاء", "ai_models", "SahlAI.aiModels", 0, 1),
    ("تقدير_رموز", "estimate_tokens", "SahlAI.estimateTokens", 1, 1),
    ("قص_محادثة", "trim_messages", "SahlAI.trimMessages", 2, 2),
    ("تشابه_متجهات", "cosine_similarity", "SahlAI.cosineSimilarity",
     2, 2),
    ("نفذ_جافاسكربت", "eval_js", "SahlWeb.evalJs", 2, 3),
    ("نص_الصفحة", "page_text", "SahlWeb.pageText", 1, 2),
    ("وضع_قراءة", "reader_mode", "SahlWeb.readerMode", 1, 2),
    ("اطبع_صفحة", "print_page", "SahlWeb.printPage", 1, 1),
    ("شارك_رابط_متصفح", "share_browser_url", "SahlWeb.shareUrl", 1, 1),
    ("انسخ_رابط_متصفح", "copy_browser_url", "SahlWeb.copyUrl", 1, 1),
    ("عند_تقدم_صفحة", "on_page_progress", "SahlWeb.onProgress", 2, 2),
    ("عند_خطأ_صفحة", "on_page_error", "SahlWeb.onError", 2, 2),
    ("عند_تنزيل", "on_download", "SahlWeb.onDownload", 2, 2),
    ("اذونات_ويب", "web_permissions", "SahlWeb.webPermissions", 2, 3),
    ("حالة_اذونات_ويب", "web_permissions_state",
     "SahlWeb.webPermissionsState", 1, 1),
]
WAVE23_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE23_ARITY[_ar] = (_lo, _hi, _java)
    WAVE23_ARITY[_en] = (_lo, _hi, _java)

WEB_PERMISSION_KINDS = {
    "كاميرا": "camera", "camera": "camera",
    "ميكروفون": "microphone", "microphone": "microphone",
    "mic": "microphone",
    "موقع": "location", "location": "location",
    "geolocation": "location",
}


def _err(msg, line=None):
    raise SahlError(msg, line)


def _is_browser(v):
    return isinstance(v, dict) and "__tabs_list" in v


def _need_browser(v, name, line):
    if not _is_browser(v):
        _err(f"الدالة «{name}» مستنية متصفح/بطاقة ويب أول قيمة", line)
    return v


def _cur_url(b):
    tabs = b.get("__tabs_list") or []
    if not tabs:
        return ""
    return tabs[min(b.get("__current", 0), len(tabs) - 1)].get("url", "")


def make_wave23_builtins(call_value=None):
    """دوال موجة 23 للمفسر: ذكاء حقيقي (شبكة) + ويب رمزي بنفس حدود
    الـAPK (التنفيذ الفعلي للصفحة في WebView بس)."""
    from . import ai_network as ai

    def b_ai_tool(a, line):
        return ai.make_ai_tool(
            a[0], a[1], a[2] if len(a) > 2 else None,
            a[3] if len(a) > 3 else None, line)

    def b_chat_tools(a, line):
        return ai.ai_chat_tools(
            a[0], a[1], a[2], a[3] if len(a) > 3 else 5,
            line, call_value)

    def b_eval_js(a, line):
        # المفسر مفيهوش صفحة: بيسجل الطلب ويرجع غلط بصراحة،
        # ودالة النتيجة مش بتتنادى (مفيش نتيجة مزيفة).
        b = _need_browser(a[0], "نفذ_جافاسكربت", line)
        if not isinstance(a[1], str) or not a[1].strip():
            _err("«نفذ_جافاسكربت» محتاجة كود جافاسكربت نصي", line)
        if len(a[1]) > 65536:
            _err("كود «نفذ_جافاسكربت» حدّه 64KB", line)
        b.setdefault("__js_evals", []).append(a[1])
        return False

    def b_page_text(a, line):
        b = _need_browser(a[0], "نص_الصفحة", line)
        b["__page_text_requested"] = True
        return False  # النص الحقيقي من WebView في APK بس

    def b_reader(a, line):
        b = _need_browser(a[0], "وضع_قراءة", line)
        on = bool(a[1]) if len(a) > 1 else True
        b["__reader_mode"] = on
        return on

    def b_print(a, line):
        _need_browser(a[0], "اطبع_صفحة", line)
        return False  # الطباعة من نظام أندرويد في APK بس

    def b_share_url(a, line):
        b = _need_browser(a[0], "شارك_رابط_متصفح", line)
        return _cur_url(b)

    def b_copy_url(a, line):
        b = _need_browser(a[0], "انسخ_رابط_متصفح", line)
        b["__copied_url"] = _cur_url(b)
        return b["__copied_url"]

    def _callback(key, name):
        def fn(a, line):
            b = _need_browser(a[0], name, line)
            b[key] = a[1]
            return a[1]
        return fn

    def b_permissions(a, line):
        b = _need_browser(a[0], "اذونات_ويب", line)
        kind = WEB_PERMISSION_KINDS.get(str(a[1]).strip().lower())
        if kind is None:
            _err(f"إذن ويب مش معروف «{a[1]}» — المتاح: كاميرا، "
                 "ميكروفون، موقع (الرفض هو الافتراضي)", line)
        perms = b.setdefault("__web_permissions", {
            "camera": False, "microphone": False, "location": False})
        if len(a) > 2:
            perms[kind] = bool(a[2])
        return perms[kind]

    def b_permissions_state(a, line):
        b = _need_browser(a[0], "حالة_اذونات_ويب", line)
        perms = b.get("__web_permissions", {})
        return {"كاميرا": bool(perms.get("camera")),
                "camera": bool(perms.get("camera")),
                "ميكروفون": bool(perms.get("microphone")),
                "microphone": bool(perms.get("microphone")),
                "موقع": bool(perms.get("location")),
                "location": bool(perms.get("location"))}

    fns = {
        "أداة_ذكاء": b_ai_tool,
        "محادثة_ذكاء_بأدوات": b_chat_tools,
        "تضمين_ذكاء": lambda a, line: ai.ai_embed(a[0], a[1], line),
        "نماذج_ذكاء": lambda a, line: ai.ai_models(
            a[0] if a else None, line),
        "تقدير_رموز": lambda a, line: ai.estimate_tokens(a[0], line),
        "قص_محادثة": lambda a, line: ai.trim_messages(
            a[0], a[1], line),
        "تشابه_متجهات": lambda a, line: ai.cosine_similarity(
            a[0], a[1], line),
        "نفذ_جافاسكربت": b_eval_js,
        "نص_الصفحة": b_page_text,
        "وضع_قراءة": b_reader,
        "اطبع_صفحة": b_print,
        "شارك_رابط_متصفح": b_share_url,
        "انسخ_رابط_متصفح": b_copy_url,
        "عند_تقدم_صفحة": _callback("__on_progress", "عند_تقدم_صفحة"),
        "عند_خطأ_صفحة": _callback("__on_error", "عند_خطأ_صفحة"),
        "عند_تنزيل": _callback("__on_download", "عند_تنزيل"),
        "اذونات_ويب": b_permissions,
        "حالة_اذونات_ويب": b_permissions_state,
    }
    out = {}
    for ar, en, _java, lo, hi in _SPECS:
        fn = fns[ar]

        def make(fn=fn, lo=lo, hi=hi, name=ar):
            def builtin(a, line):
                if not lo <= len(a) <= hi:
                    want = str(lo) if lo == hi else f"{lo}..{hi}"
                    _err(f"الدالة «{name}» بتاخد {want} قيمة، "
                         f"جالها {len(a)}", line)
                return fn(a, line)
            return builtin
        out[ar] = out[en] = make()
    return out


def _literal_str(node):
    if isinstance(node, tuple) and node and node[0] == "str":
        return node[1]
    return None


def check_wave23(stmts, errors):
    """فحص دلالي حرفي: اسم أداة ذكاء غلط الشكل ونوع إذن ويب مش
    معروف بيتلقطوا قبل البناء."""
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                line = node[3] if len(node) > 3 else None
                if name in ("أداة_ذكاء", "ai_tool") and args:
                    val = _literal_str(args[0])
                    if val is not None and not re.fullmatch(
                            r"[A-Za-z0-9_-]{1,64}", val):
                        errors.append(SahlError(
                            f"اسم أداة الذكاء «{val}» غلط — المزود "
                            "بيطلب حروف لاتينية وأرقام و_ و- بس، "
                            "زي get_weather", line))
                if name in ("اذونات_ويب", "web_permissions") \
                        and len(args) > 1:
                    val = _literal_str(args[1])
                    if val is not None and val.strip().lower() \
                            not in WEB_PERMISSION_KINDS:
                        errors.append(SahlError(
                            f"إذن ويب مش معروف «{val}» — المتاح: "
                            "كاميرا، ميكروفون، موقع", line))
