"""موجة 27 — معمارية تطبيق: حالة تفاعلية أعمق/تنقل/حقن/اختبار واجهة
(wave14 of 12h).

فوق الموجود (تفاعلي/قيمة_الحالة/منطقة_تفاعلية/مخزن، مكدس تنقل
بمعاملات مكتوبة، رابط_عميق في المانيفست+عند_رابط، سجل_خدمة/
احصل_خدمة الأساسي، تأكد_*/جاسوس):
- حالة: مشتق (computed من حالات معتمدة، للقراءة بس، بيتنبه بس
  لو الناتج اتغير)، تأثير (effect بيشتغل فوراً ومع كل تغير،
  ورجوعه دالة تنظيف اختيارية)، دفعة_حالة (تجميع إشعارات)،
  قيمة_سابقة/معلومات_حالة.
- تنقل: حراس عامة ولصفحة (حارس_تنقل/حارس_عام) بتشتغل على
  تنقل/تنقل_مع/بدون_رجوع/ارجع/ارجع_لـ وشريط التنقل، وقرارها
  صح/غلط/اسم صفحة بديلة/قاموس {اسمح، تحويل، سبب}؛ تحويلات
  متسلسلة بسقف 5 ضد الحلقات. روابط عميقة بأنماط :معامل
  (عرف_رابط_عميق/حلل/افتح/بني) مع استعلام، والرابط الوارد
  في APK بيفتح الصفحة المطابقة تلقائياً (بعد الحراس).
- نموذج عرض: نموذج_عرض(اسم، ابتدائي) مفرد بالاسم بيعدي التنقل
  بين الصفحات، حالة لكل مفتاح، لقطة/تصفير/تخلص/عند_تغير،
  وحالة_بيانات (خامل/تحميل/نجاح/خطأ) فوقه.
- حقن: حاويات ونطاقات وريثة فوق سجل_خدمة القديم (نفس الأسماء
  والدلالات الافتراضية)، مصنع كسول مفرد/عابر، بديل_خدمة
  للاختبار مع استعادة، كشف اعتماد دائري عبر النطاقات.
- اختبار واجهة: عناصر_واجهة/شجرة_واجهة/ابحث/تأكد/اضغط على
  الشجرة الحقيقية في APK، وعناصر مسجلة صراحة في المفسر.

حدود صريحة: نموذج العرض بيعدي التنقل مش موت العملية (مش
AndroidX ViewModel ولا SavedState)، الحراس متزامنة بس (مفيش
حارس async)، مساعدات الاختبار جوه العملية ومتزامنة (مش
Espresso/UIAutomator ولا انتظار خمول)، المشتق اعتمادياته
معلنة صراحة مش تتبع تلقائي، والمفسر مفيهوش شجرة واجهة حقيقية
فعناصره هي المسجلة بـسجل_عنصر_اختبار + الصفحات بس بصراحة.
"""
import re
from urllib.parse import parse_qsl, quote, unquote, urlsplit

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE27_ARITY", "WAVE27_SPECS", "check_wave27",
           "parse_deep_pattern", "match_deep_link", "build_deep_link",
           "normalize_guard_decision", "deep_pattern_error"]

# (عربي، إنجليزي، دالة Java في SahlWave27، أدنى، أقصى)
WAVE27_SPECS = [
    ("مشتق", "computed_state", "computedState", 2, 2),
    ("حالة_مشتقة", "derived_state", "computedState", 2, 2),
    ("تأثير", "effect", "effect", 2, 2),
    ("الغ_تأثير", "cancel_effect", "cancelEffect", 1, 1),
    ("دفعة_حالة", "batch_state", "batchState", 1, 1),
    ("قيمة_سابقة", "previous_value", "previousValue", 1, 1),
    ("معلومات_حالة", "state_info", "stateInfo", 1, 1),
    ("حارس_تنقل", "nav_guard", "navGuard", 2, 2),
    ("حارس_عام", "global_guard", "globalGuard", 1, 1),
    ("الغ_حارس_تنقل", "remove_guard", "removeGuard", 0, 1),
    ("امسح_حراس_التنقل", "clear_guards", "clearGuards", 0, 0),
    ("حراس_التنقل", "list_guards", "listGuards", 0, 0),
    ("سبب_منع_تنقل", "guard_deny_reason", "guardDenyReason", 0, 0),
    ("آخر_تنقل", "last_navigation", "lastNavigation", 0, 0),
    ("عرف_رابط_عميق", "define_deep_route", "defineDeepRoute", 2, 2),
    ("حلل_رابط_عميق", "parse_deep_link", "parseDeepLink", 1, 1),
    ("افتح_رابط_عميق", "open_deep_link", "openDeepLink", 1, 1),
    ("بني_رابط_عميق", "build_deep_link", "buildDeepLink", 2, 2),
    ("روابط_عميقة_معرفة", "deep_routes", "deepRoutes", 0, 0),
    ("امسح_روابط_عميقة", "clear_deep_routes", "clearDeepRoutes", 0, 0),
    ("نموذج_عرض", "view_model", "viewModel", 1, 2),
    ("حالة_نموذج", "vm_state", "vmState", 2, 2),
    ("قيمة_نموذج", "vm_value", "vmValue", 2, 3),
    ("عين_قيمة_نموذج", "vm_set", "vmSet", 3, 3),
    ("حدث_نموذج", "vm_update", "vmUpdate", 2, 2),
    ("لقطة_نموذج", "vm_snapshot", "vmSnapshot", 1, 1),
    ("صفر_نموذج", "vm_reset", "vmReset", 1, 1),
    ("عند_تغير_نموذج", "vm_on_change", "vmOnChange", 2, 2),
    ("عند_مسح_نموذج", "vm_on_dispose", "vmOnDispose", 2, 2),
    ("تخلص_نموذج", "vm_dispose", "vmDispose", 1, 1),
    ("نماذج_عرض", "list_view_models", "listViewModels", 0, 0),
    ("حالة_بيانات", "data_state", "dataState", 0, 1),
    ("عين_تحميل", "set_loading", "setLoading", 1, 2),
    ("عين_نجاح_بيانات", "set_data_success", "setDataSuccess", 2, 2),
    ("عين_خطأ_بيانات", "set_data_error", "setDataError", 2, 2),
    ("حاوية_حقن", "di_container", "diContainer", 0, 1),
    ("نطاق_حقن", "di_scope", "diScope", 1, 2),
    ("سجل_خدمة", "register_service", "registerService", 2, 4),
    ("احصل_خدمة", "get_service", "getService", 1, 2),
    ("هل_خدمة", "has_service", "hasService", 1, 2),
    ("امسح_خدمة", "remove_service", "removeService", 1, 2),
    ("امسح_الخدمات", "clear_services", "clearServices", 0, 1),
    ("خدمات_مسجلة", "list_services", "listServices", 0, 1),
    ("بديل_خدمة", "override_service", "overrideService", 2, 3),
    ("استعد_خدمة", "restore_service", "restoreService", 1, 2),
    ("سجل_عنصر_اختبار", "register_test_node", "registerTestNode", 2, 2),
    ("عناصر_واجهة", "ui_nodes", "uiNodes", 0, 0),
    ("شجرة_واجهة", "ui_tree", "uiTree", 0, 0),
    ("ابحث_عنصر_واجهة", "find_ui_node", "findUiNode", 1, 1),
    ("تأكد_عنصر_موجود", "assert_ui_node", "assertUiNode", 1, 1),
    ("تأكد_نص_واجهة", "assert_ui_text", "assertUiText", 1, 1),
    ("اضغط_عنصر_واجهة", "click_ui_node", "clickUiNode", 1, 1),
    ("تأكد_صفحة", "assert_page", "assertPage", 1, 1),
    ("لقطة_اختبار", "test_snapshot", "testSnapshot", 0, 0),
    ("امسح_عناصر_اختبار", "clear_test_nodes", "clearTestNodes", 0, 0),
]
WAVE27_ARITY = {}
for _ar, _en, _java, _lo, _hi in WAVE27_SPECS:
    WAVE27_ARITY[_ar] = (_lo, _hi, f"SahlWave27.{_java}")
    WAVE27_ARITY[_en] = (_lo, _hi, f"SahlWave27.{_java}")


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


# ---------------- روابط عميقة بأنماط ----------------
_PARAM_RE = re.compile(r"^:([^\s/:?#]+)$")
_WILD_RE = re.compile(r"^\*([^\s/*?#]*)$")


def deep_pattern_error(pattern):
    """رسالة خطأ عربية لو النمط غلط، أو None لو سليم."""
    raw = _text(pattern).strip()
    if not raw:
        return "نمط الرابط العميق فاضي — مثال: \"myapp://item/:معرف\""
    if " " in raw:
        return f"نمط الرابط العميق «{raw}» فيه مسافات"
    if "?" in raw or "#" in raw:
        return (f"نمط الرابط العميق «{raw}» مينفعش فيه استعلام/جزء "
                "(؟/#) — الاستعلام بييجي من الرابط نفسه")
    if "://" in raw:
        scheme, rest = raw.split("://", 1)
        host = rest.split("/", 1)[0]
        # المخطط والمضيف ASCII بس (RFC 3986): مخطط عربي كان بيعدي
        # التعريف وبعدين مايطابقش أي رابط أبداً بصمت (موجة 28)
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9+.-]*", scheme):
            return (f"مخطط الرابط العميق «{scheme}» لازم حروف لاتينية "
                    "تبدأ بحرف، مثال: myapp://item/:معرف")
        if host and not re.fullmatch(r"[A-Za-z0-9.-]+", host):
            return (f"مضيف الرابط العميق «{host}» لازم حروف لاتينية "
                    "وأرقام ونقط وشرط، مثال: myapp://item/:معرف")
    seen = set()
    parts = [p for p in raw.split("/") if p != ""]
    # مخطط://مضيف/مسار: أول جزأين بعد تفريغ // هما مخطط ومضيف
    for i, part in enumerate(parts):
        m = _PARAM_RE.match(part)
        if part.startswith(":") and not m:
            return f"معامل رابط عميق غلط «{part}» — الشكل :اسم"
        if m:
            if m.group(1) in seen:
                return f"معامل رابط عميق مكرر «:{m.group(1)}»"
            seen.add(m.group(1))
        if part.startswith("*"):
            if not _WILD_RE.match(part):
                return f"جزء شامل غلط «{part}» — الشكل * أو *باقي"
            if i != len(parts) - 1:
                return "الجزء الشامل (*) لازم يكون آخر جزء في النمط"
            name = part[1:] or "باقي"
            if name in seen:
                return f"معامل رابط عميق مكرر «{name}»"
            seen.add(name)
    return None


def parse_deep_pattern(pattern, line=None):
    """يفكك نمط: {مخطط، مضيف، أجزاء:[(نوع، قيمة)]} — نوع ثابت/
    معامل/شامل. مخطط أو مضيف فاضي = أي قيمة تطابق."""
    err = deep_pattern_error(pattern)
    if err:
        raise SahlError(err, line)
    raw = _text(pattern).strip()
    scheme = host = ""
    rest = raw
    if "://" in raw:
        scheme, rest = raw.split("://", 1)
        host, _, rest = rest.partition("/")
    segments = []
    for part in rest.split("/"):
        if part == "":
            continue
        if part.startswith(":"):
            segments.append(("معامل", part[1:]))
        elif part.startswith("*"):
            segments.append(("شامل", part[1:] or "باقي"))
        else:
            segments.append(("ثابت", unquote(part)))
    return {"نمط": raw, "scheme": scheme.lower(), "host": host.lower(),
            "أجزاء": segments}


def _split_url(url):
    raw = _text(url).strip()
    if not raw:
        return None
    if "://" not in raw and not raw.startswith("/"):
        raw = "/" + raw
    split = urlsplit(raw)
    query = {}
    for key, value in parse_qsl(split.query, keep_blank_values=True):
        query[key] = value
    path = [unquote(p) for p in split.path.split("/") if p != ""]
    return {"رابط": _text(url).strip(), "scheme": split.scheme.lower(),
            "host": (split.hostname or "").lower(), "أجزاء": path,
            "استعلام": query}


def match_deep_link(pattern, url, line=None):
    """يطابق رابط ضد نمط واحد: قاموس معاملات أو None."""
    spec = parse_deep_pattern(pattern, line)
    parsed = _split_url(url)
    if parsed is None:
        return None
    if spec["scheme"] and spec["scheme"] != parsed["scheme"]:
        return None
    if spec["host"] and spec["host"] != parsed["host"]:
        return None
    params = {}
    parts = parsed["أجزاء"]
    segs = spec["أجزاء"]
    for i, (kind, value) in enumerate(segs):
        if kind == "شامل":
            params[value] = "/".join(parts[i:])
            return params
        if i >= len(parts):
            return None
        if kind == "ثابت" and parts[i] != value:
            return None
        if kind == "معامل":
            params[value] = parts[i]
    if len(parts) != len(segs):
        return None
    return params


def build_deep_link(pattern, params, line=None):
    """يبني رابط من نمط وقاموس معاملات (ترميز URL، ناقص = خطأ)."""
    spec = parse_deep_pattern(pattern, line)
    if not isinstance(params, dict):
        raise SahlError("«بني_رابط_عميق» مستنية قاموس معاملات تاني قيمة",
                        line)
    values = {_text(k): v for k, v in params.items()}
    out = []
    used = set()
    for kind, value in spec["أجزاء"]:
        if kind == "ثابت":
            out.append(quote(value, safe=""))
        elif kind == "معامل":
            if value not in values:
                raise SahlError(
                    f"معامل رابط عميق ناقص «{value}» لبناء «{pattern}»",
                    line)
            if values[value] is None or _text(values[value]) == "":
                raise SahlError(
                    f"معامل رابط عميق «{value}» فاضي — المقطع الفاضي "
                    "مش هيطابق النمط لما الرابط يفتح", line)
            used.add(value)
            out.append(quote(_text(values[value]), safe=""))
        else:  # شامل: أجزاء مفصولة بـ/ بتفضل زي ما هي مرمزة جزء جزء
            rest = _text(values.get(value, ""))
            used.add(value)
            if rest:
                out.extend(quote(p, safe="") for p in rest.split("/"))
    base = ""
    if spec["scheme"]:
        base = spec["scheme"] + "://" + spec["host"]
    url = base + "/" + "/".join(out) if out else (base or "/")
    extra = {k: v for k, v in values.items() if k not in used}
    if extra:
        url += "?" + "&".join(
            f"{quote(k, safe='')}={quote(_text(v), safe='')}"
            for k, v in extra.items())
    return url


# ---------------- قرار حارس التنقل ----------------
def normalize_guard_decision(decision, line=None):
    """قرار الحارس -> {اسمح، تحويل، سبب}: صح/فارغ سماح، غلط منع،
    نص = تحويل لصفحة، قاموس {اسمح/allow، تحويل/صفحة/redirect،
    سبب/reason}. أي شكل تاني خطأ عربي واضح."""
    if decision is None or decision is True:
        return {"اسمح": True, "تحويل": "", "سبب": ""}
    if decision is False:
        return {"اسمح": False, "تحويل": "", "سبب": "الحارس منع التنقل"}
    if isinstance(decision, str):
        target = decision.strip()
        if not target:
            return {"اسمح": True, "تحويل": "", "سبب": ""}
        return {"اسمح": False, "تحويل": target,
                "سبب": f"الحارس حول التنقل لـ«{target}»"}
    if isinstance(decision, dict):
        allow = decision.get("اسمح", decision.get("allow"))
        redirect = _text(decision.get(
            "تحويل", decision.get("صفحة",
                                  decision.get("redirect", "")))).strip()
        reason = _text(decision.get(
            "سبب", decision.get("reason", ""))).strip()
        if redirect:
            return {"اسمح": False, "تحويل": redirect,
                    "سبب": reason or f"الحارس حول التنقل لـ«{redirect}»"}
        if allow is None:
            allow = True
        return {"اسمح": bool(allow), "تحويل": "",
                "سبب": reason or ("" if allow else "الحارس منع التنقل")}
    raise SahlError(
        "قرار حارس التنقل لازم يكون صح/غلط/اسم صفحة بديلة/قاموس "
        "{اسمح، تحويل، سبب}، جاله «" + _text(decision) + "»", line)


# ---------------- فحص دلالي حرفي ----------------
def _literal(node):
    if isinstance(node, tuple) and node and node[0] == "str":
        return node[1]
    return None


def check_wave27(stmts, errors):
    """فحص قبل البناء: نمط رابط عميق حرفي غلط، اسم خدمة/نموذج/
    صفحة حارس فاضي حرفياً."""
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                line = node[3] if len(node) > 3 else None
                vals = [_literal(x) for x in args]
                if name in ("عرف_رابط_عميق", "define_deep_route",
                            "بني_رابط_عميق", "build_deep_link") and vals \
                        and isinstance(vals[0], str):
                    err = deep_pattern_error(vals[0])
                    if err:
                        errors.append(SahlError(err, line))
                if name in ("حارس_تنقل", "nav_guard") and vals \
                        and isinstance(vals[0], str) \
                        and not vals[0].strip():
                    errors.append(SahlError(
                        "«حارس_تنقل» اسم الصفحة فاضي", line))
                if name in ("نموذج_عرض", "view_model") and vals \
                        and isinstance(vals[0], str) \
                        and not vals[0].strip():
                    errors.append(SahlError(
                        "«نموذج_عرض» الاسم فاضي", line))
                if name in ("سجل_خدمة", "register_service",
                            "بديل_خدمة", "override_service") and vals \
                        and isinstance(vals[0], str) \
                        and not vals[0].strip():
                    errors.append(SahlError(
                        f"«{name}» اسم الخدمة فاضي", line))
