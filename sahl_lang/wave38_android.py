"""موجة 38 — أندرويد وتصميم: منتقيات متعددة ومكونات تفاعلية هادية.

نفس الدلالات في runtime/com/sahl/runtime/SahlWave38.java:
- منتقي ملف/صورة متعدد (زر + قائمة مختارات + مسح، منتقي نظام SAF
  في APK فوق اختر_ملفات)، عداد دائري بحلقة وأزرار +/−، أكورديون
  أقسام (قسم واحد مفتوح)، تبويبات سفلية زجاجية بشارات، بطاقة
  قابلة للقلب، شارة إشعار بعدّاد (99+)، قائمة سياق منبثقة،
  سحب للتحديث، مقياس دائري بقوس، منزلق نطاق بمقبضين، وعارض
  صورة قابل للتكبير بالقرص/النقر المزدوج.
- دوال نقية بنفس النتائج في المفسر وJava: تنسيق_عدد_شارة،
  نسبة_قيمة، تطبيع_نطاق، حد_قيمة.

حدود صادقة: المفسر مابيرسمش ولا بيفتح منتقي نظام ولا قائمة
منبثقة — بيحتفظ بحالة المكون وبينادي الرد عند التغيير من
عين_*/اضغط_*/اقلب_* بس، وبيطبع سطر معاينة. اختيار الملفات
الفعلي والسحب والقرص في APK بس. «زجاجي» هنا سطح شفاف هادي
بحدود وظل، مش ضبابية خلفية حقيقية (دي زجاج_سائل موجة 13).
المكونات اللي كانت موجودة قبل كده (تقييم_نجوم/خط_زمني/
مؤشر_خطوات/حلقة_تقدم موجة 15) مش مكررة هنا.
"""
import math

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE38_ARITY", "WAVE38_CONTAINER", "check_wave38",
           "make_wave38_builtins", "badge_count_text", "value_percent",
           "normalize_range", "clamp_value", "validate_sections",
           "validate_tabs", "validate_menu_items", "normalize_files",
           "ANDROID38_COMPONENTS"]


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


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def clamp_value(value, lo, hi):
    lo, hi = _num(lo), _num(hi)
    if lo > hi:
        lo, hi = hi, lo
    return _norm(max(lo, min(hi, _num(value))))


def badge_count_text(count):
    n = int(_num(count))
    if n <= 0:
        return ""
    return "99+" if n > 99 else str(n)


def value_percent(value, lo, hi):
    lo, hi, v = _num(lo), _num(hi), _num(value)
    if hi == lo:
        return 0
    pct = max(0.0, min(100.0, (v - lo) / (hi - lo) * 100))
    return _norm(math.floor(pct * 10 + 0.5) / 10)


def normalize_range(low, high, lo, hi):
    lo, hi = _num(lo), _num(hi)
    if lo > hi:
        lo, hi = hi, lo
    a = max(lo, min(hi, _num(low)))
    b = max(lo, min(hi, _num(high)))
    if a > b:
        a, b = b, a
    return [_norm(a), _norm(b)]


# ---------------- تحقق مدخلات المكونات ----------------
def _item_title_body(item, title_keys, body_keys):
    if isinstance(item, dict):
        title = ""
        for k in title_keys:
            if k in item:
                title = _text(item[k])
                break
        body = ""
        for k in body_keys:
            if k in item:
                body = _text(item[k])
                break
        return title, body, item
    if isinstance(item, (list, tuple)):
        title = _text(item[0]) if item else ""
        body = _text(item[1]) if len(item) > 1 else ""
        return title, body, {}
    return _text(item), "", {}


def validate_sections(value, line=None):
    if not isinstance(value, (list, tuple)) or not 1 <= len(value) <= 10:
        raise SahlError(
            "أكورديون بياخد قائمة من قسم لـ10 أقسام: "
            "[{\"عنوان\": \"سؤال\"، \"نص\": \"إجابة\"}]", line)
    out = []
    for item in value:
        title, body, _ = _item_title_body(
            item, ("عنوان", "title"), ("نص", "body", "محتوى"))
        if not title:
            raise SahlError("قسم أكورديون من غير عنوان", line)
        out.append({"عنوان": title, "نص": body})
    return out


def validate_tabs(value, line=None):
    if not isinstance(value, (list, tuple)) or not 2 <= len(value) <= 5:
        raise SahlError(
            "تبويبات_سفلية_زجاجية بتاخد قائمة من تبويبين لـ5: "
            "[{\"عنوان\": \"الرئيسية\"، \"أيقونة\": \"home\"}]", line)
    out = []
    for item in value:
        title, _body, raw = _item_title_body(
            item, ("عنوان", "title"), ())
        if not title:
            raise SahlError("تبويب سفلي من غير عنوان", line)
        icon = _text(raw.get("أيقونة", raw.get("icon", "apps"))) \
            if isinstance(raw, dict) else "apps"
        badge = int(_num(raw.get("شارة", raw.get("badge", 0)))) \
            if isinstance(raw, dict) else 0
        out.append({"عنوان": title, "أيقونة": icon or "apps",
                    "شارة": max(0, badge)})
    return out


def validate_menu_items(value, line=None):
    if not isinstance(value, (list, tuple)) \
            or not 1 <= len(value) <= 12:
        raise SahlError(
            "قائمة_سياق بتاخد قائمة من عنصر لـ12 عنصراً نصياً", line)
    out = []
    for item in value:
        title, _b, _r = _item_title_body(item, ("عنوان", "title"), ())
        if not title:
            raise SahlError("عنصر قائمة سياق من غير عنوان", line)
        out.append(title)
    return out


def normalize_files(value, line=None):
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise SahlError(
            "المختارات قائمة ملفات: [{\"اسم\": \"أ.pdf\"، "
            "\"رابط\": \"content://...\"}] أو أسماء نصية", line)
    out = []
    for item in value:
        if isinstance(item, dict):
            name = _text(item.get("اسم", item.get("name", "")))
            uri = _text(item.get("رابط", item.get("uri", "")))
            entry = dict(item)
            entry["اسم"] = name or uri
            entry["رابط"] = uri
            out.append(entry)
        else:
            out.append({"اسم": _text(item), "رابط": _text(item)})
    return out


def validate_mime(value, line=None):
    mime = _text(value).strip()
    if "/" not in mime or " " in mime:
        raise SahlError(
            f"نوع ملف مش سليم «{value}» — الصيغة زي \"application/pdf\" "
            "أو \"image/*\" أو \"*/*\"", line)
    return mime


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ملفات_مختارة", "selected_files_value",
     "selectedFilesValue", 1, 1),
    ("عين_ملفات_مختارة", "set_selected_files",
     "setSelectedFiles", 2, 2),
    ("امسح_ملفات_مختارة", "clear_selected_files",
     "clearSelectedFiles", 1, 1),
    ("قيمة_صور_مختارة", "selected_images_value",
     "selectedImagesValue", 1, 1),
    ("عين_صور_مختارة", "set_selected_images",
     "setSelectedImages", 2, 2),
    ("امسح_صور_مختارة", "clear_selected_images",
     "clearSelectedImages", 1, 1),
    ("قيمة_عداد_دائري", "circular_counter_value",
     "circularCounterValue", 1, 1),
    ("عين_عداد_دائري", "set_circular_counter",
     "setCircularCounter", 2, 2),
    ("قيمة_أكورديون", "accordion_value", "accordionValue", 1, 1),
    ("قيمة_اكورديون", "accordion_value_alt", "accordionValue", 1, 1),
    ("افتح_أكورديون", "open_accordion", "openAccordion", 2, 2),
    ("افتح_اكورديون", "open_accordion_alt", "openAccordion", 2, 2),
    ("اغلق_أكورديون", "close_accordion", "closeAccordion", 1, 1),
    ("اغلق_اكورديون", "close_accordion_alt", "closeAccordion", 1, 1),
    ("قيمة_تبويبات_سفلية", "glass_tabs_value", "glassTabsValue", 1, 1),
    ("عين_تبويبات_سفلية", "set_glass_tabs", "setGlassTabs", 2, 2),
    ("اضغط_تبويب_سفلي", "press_glass_tab", "pressGlassTab", 2, 2),
    ("حالة_قلب", "flip_state", "flipState", 1, 1),
    ("اقلب_بطاقة", "flip_card_toggle", "flipCardToggle", 1, 1),
    ("قيمة_شارة_إشعار", "notif_badge_value", "notifBadgeValue", 1, 1),
    ("قيمة_شارة_اشعار", "notif_badge_value_alt",
     "notifBadgeValue", 1, 1),
    ("عين_شارة_إشعار", "set_notif_badge", "setNotifBadge", 2, 2),
    ("عين_شارة_اشعار", "set_notif_badge_alt", "setNotifBadge", 2, 2),
    ("قيمة_قائمة_سياق", "context_menu_value",
     "contextMenuValue", 1, 1),
    ("اضغط_قائمة_سياق", "press_context_menu",
     "pressContextMenu", 2, 2),
    ("افتح_قائمة_سياق", "open_context_menu", "openContextMenu", 1, 1),
    ("حدث_سحب_للتحديث", "trigger_pull_refresh",
     "triggerPullRefresh", 1, 1),
    ("انهي_سحب_للتحديث", "finish_pull_refresh",
     "finishPullRefresh", 1, 1),
    ("حالة_سحب_تحديث", "pull_refresh_state", "pullRefreshState", 1, 1),
    ("قيمة_مقياس_دائري", "gauge_value", "gaugeValue", 1, 1),
    ("عين_مقياس_دائري", "set_gauge", "setGauge", 2, 2),
    ("قيمة_نطاق", "range_value", "rangeValue", 1, 1),
    ("عين_نطاق", "set_range", "setRange", 3, 3),
    ("قيمة_تكبير_صورة", "image_zoom_value", "imageZoomValue", 1, 1),
    ("عين_تكبير_صورة", "set_image_zoom", "setImageZoom", 2, 2),
    ("حالة_عارض_صورة", "zoom_image_state", "zoomImageState", 1, 1),
    ("تنسيق_عدد_شارة", "badge_count_text", "badgeCountText", 1, 1),
    ("نسبة_قيمة", "value_percent", "valuePercent", 3, 3),
    ("تطبيع_نطاق", "normalize_range", "normalizeRange", 4, 4),
    ("حد_قيمة", "clamp_value", "clampValue", 3, 3),
    ("مكونات_أندرويد٣٨", "android38_components",
     "android38Components", 0, 0),
]
WAVE38_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE38_ARITY[_ar] = (_lo, _hi, f"SahlWave38.{_java}")
    WAVE38_ARITY[_en] = (_lo, _hi, f"SahlWave38.{_java}")

_CONTAINER_SPECS = [
    ("منتقي_ملف_متعدد", "multi_file_picker", "multiFilePicker"),
    ("منتقي_صورة_متعدد", "multi_image_picker", "multiImagePicker"),
    ("عداد_دائري", "circular_counter", "circularCounter"),
    ("أكورديون", "accordion", "accordion"),
    ("اكورديون", "accordion_alt", "accordion"),
    ("تبويبات_سفلية_زجاجية", "glass_bottom_tabs", "glassBottomTabs"),
    ("بطاقة_قابلة_للقلب", "flip_card", "flipCard"),
    ("شارة_إشعار", "notification_badge", "notificationBadge"),
    ("شارة_اشعار", "notification_badge_alt", "notificationBadge"),
    ("قائمة_سياق", "context_menu", "contextMenu"),
    ("سحب_للتحديث", "pull_to_refresh", "pullToRefresh"),
    ("مقياس_دائري", "circular_gauge", "circularGauge"),
    ("منزلق_نطاق", "range_slider", "rangeSlider"),
    ("عارض_صورة_مكبر", "zoomable_image", "zoomableImage"),
]
WAVE38_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE38_CONTAINER[_ar] = f"SahlWave38.{_java}"
    WAVE38_CONTAINER[_en] = f"SahlWave38.{_java}"
ANDROID38_COMPONENTS = [
    "منتقي_ملف_متعدد", "منتقي_صورة_متعدد", "عداد_دائري", "أكورديون",
    "تبويبات_سفلية_زجاجية", "بطاقة_قابلة_للقلب", "شارة_إشعار",
    "قائمة_سياق", "سحب_للتحديث", "مقياس_دائري", "منزلق_نطاق",
    "عارض_صورة_مكبر",
]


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


def check_wave38(stmts, errors):
    """فحص دلالي للحرفيات: أقسام/تبويبات/قائمة/نوع ملف/نطاق منزلق."""
    list_checks = {
        "أكورديون": validate_sections, "اكورديون": validate_sections,
        "accordion": validate_sections,
        "تبويبات_سفلية_زجاجية": validate_tabs,
        "glass_bottom_tabs": validate_tabs,
    }
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                if name in list_checks and args:
                    lit = _literal(args[0])
                    if lit is not _MISSING and lit is not None:
                        try:
                            list_checks[name](lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("قائمة_سياق", "context_menu") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if lit is not _MISSING and lit is not None:
                        try:
                            validate_menu_items(lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("منتقي_ملف_متعدد", "multi_file_picker"):
                    for arg in args:
                        if arg[0] == "str" and "/" in arg[1] \
                                and " " in arg[1]:
                            try:
                                validate_mime(arg[1], node[3])
                            except SahlError as exc:
                                errors.append(exc)
                if name in ("منزلق_نطاق", "range_slider") \
                        and len(args) > 2:
                    lo, hi = _literal(args[1]), _literal(args[2])
                    if isinstance(lo, (int, float)) \
                            and isinstance(hi, (int, float)) \
                            and lo >= hi:
                        errors.append(SahlError(
                            "منزلق_نطاق الحد الأدنى لازم يكون أصغر "
                            "من الأقصى", node[3]))


def make_wave38_builtins(out=None, call_value=None):
    """مفسر: حالة مكونات حقيقية + معاينة نصية؛ اختيار/سحب/قرص APK بس."""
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
        h = {"__ui38": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__ui38") in kinds:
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

    # ---------- منتقيات متعددة ----------
    def make_picker(kind, default_label, default_mime):
        def fn(a, line):
            a, cb = split_cb(a)
            arity(a, 0, 2, kind, line)
            label, mime = default_label, default_mime
            for arg in a:
                text = _text(arg)
                if "/" in text:
                    mime = validate_mime(text, line)
                else:
                    label = text
            if kind == "منتقي_صورة_متعدد":
                mime = "image/*"
            show(f"[{kind}: {label} ({mime})]")
            return handle(kind, label=label, mime=mime, files=[],
                          __cb=cb)
        return fn

    def picker_getter(name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("منتقي_ملف_متعدد",
                                 "منتقي_صورة_متعدد"), name, line)
            return [dict(f) for f in h["files"]]
        return fn

    def picker_setter(name):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], ("منتقي_ملف_متعدد",
                                 "منتقي_صورة_متعدد"), name, line)
            files = normalize_files(a[1], line)
            if h["files"] != files:
                h["files"] = files
                fire(h, [dict(f) for f in files], line)
            return [dict(f) for f in h["files"]]
        return fn

    def picker_clear(name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("منتقي_ملف_متعدد",
                                 "منتقي_صورة_متعدد"), name, line)
            if h["files"]:
                h["files"] = []
                fire(h, [], line)
            return []
        return fn

    # ---------- عداد/مقياس دائري ----------
    def b_counter(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 5, "عداد_دائري", line)
        lo = _num(a[2]) if len(a) > 2 else 0
        hi = _num(a[3]) if len(a) > 3 else 100
        if lo >= hi:
            raise SahlError(
                "عداد_دائري الحد الأدنى لازم يكون أصغر من الأقصى", line)
        step = _num(a[4]) if len(a) > 4 else 1
        if step <= 0:
            raise SahlError("عداد_دائري الخطوة لازم تكون موجبة", line)
        value = clamp_value(a[1], lo, hi)
        show(f"[عداد دائري: {_text(a[0])} = {_text(value)}]")
        return handle("عداد_دائري", label=_text(a[0]), value=value,
                      min=_norm(lo), max=_norm(hi), step=_norm(step),
                      __cb=cb)

    def b_gauge(a, line):
        arity(a, 2, 4, "مقياس_دائري", line)
        hi = _num(a[2]) if len(a) > 2 else 100
        if hi <= 0:
            raise SahlError("مقياس_دائري الأقصى لازم يكون موجباً", line)
        value = clamp_value(a[1], 0, hi)
        show(f"[مقياس دائري: {_text(a[0])} = {_text(value)}"
             f"/{_norm(hi)}]")
        return handle("مقياس_دائري", label=_text(a[0]), value=value,
                      max=_norm(hi),
                      unit=_text(a[3]) if len(a) > 3 else "")

    def ranged_getter(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return as_handle(a[0], (kind,), name, line)["value"]
        return fn

    def ranged_setter(kind, name, lo_key):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            lo = h[lo_key] if lo_key else 0
            return set_value(h, "value",
                             clamp_value(a[1], lo, h["max"]), line)
        return fn

    # ---------- أكورديون وتبويبات وقائمة سياق ----------
    def b_accordion(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "أكورديون", line)
        sections = validate_sections(a[0], line)
        open_idx = int(_num(a[1])) if len(a) > 1 else -1
        open_idx = open_idx if 0 <= open_idx < len(sections) else -1
        show("[أكورديون: "
             + "، ".join(s["عنوان"] for s in sections) + "]")
        return handle("أكورديون", sections=sections, value=open_idx,
                      __cb=cb)

    def b_open_accordion(a, line):
        arity(a, 2, 2, "افتح_أكورديون", line)
        h = as_handle(a[0], ("أكورديون",), "افتح_أكورديون", line)
        idx = int(_num(a[1]))
        if not -1 <= idx < len(h["sections"]):
            raise SahlError(
                f"افتح_أكورديون موضع بره الأقسام: {idx}", line)
        return set_value(h, "value", idx, line)

    def b_close_accordion(a, line):
        arity(a, 1, 1, "اغلق_أكورديون", line)
        h = as_handle(a[0], ("أكورديون",), "اغلق_أكورديون", line)
        return set_value(h, "value", -1, line)

    def b_tabs(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "تبويبات_سفلية_زجاجية", line)
        tabs = validate_tabs(a[0], line)
        current = int(_num(a[1])) if len(a) > 1 else 0
        current = max(0, min(len(tabs) - 1, current))
        show("[تبويبات سفلية: "
             + "، ".join(t["عنوان"] for t in tabs) + "]")
        return handle("تبويبات_سفلية_زجاجية", tabs=tabs,
                      value=current, __cb=cb)

    def tab_index(h, value, name, line):
        if isinstance(value, str) and not value.strip().lstrip(
                "-").isdigit():
            titles = [t["عنوان"] for t in h["tabs"]]
            if value not in titles:
                raise SahlError(f"تبويب سفلي مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(h["tabs"]) - 1, int(_num(value))))

    def b_set_tabs(a, line):
        arity(a, 2, 2, "عين_تبويبات_سفلية", line)
        h = as_handle(a[0], ("تبويبات_سفلية_زجاجية",),
                      "عين_تبويبات_سفلية", line)
        return set_value(h, "value",
                         tab_index(h, a[1], "عين_تبويبات_سفلية", line),
                         line)

    def b_press_tab(a, line):
        arity(a, 2, 2, "اضغط_تبويب_سفلي", line)
        h = as_handle(a[0], ("تبويبات_سفلية_زجاجية",),
                      "اضغط_تبويب_سفلي", line)
        idx = tab_index(h, a[1], "اضغط_تبويب_سفلي", line)
        h["value"] = idx
        fire(h, idx, line)
        return idx

    def b_context(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "قائمة_سياق", line)
        items = validate_menu_items(a[1], line)
        show(f"[قائمة سياق: {_text(a[0])}]")
        return handle("قائمة_سياق", title=_text(a[0]), items=items,
                      value="", __cb=cb)

    def b_press_context(a, line):
        arity(a, 2, 2, "اضغط_قائمة_سياق", line)
        h = as_handle(a[0], ("قائمة_سياق",), "اضغط_قائمة_سياق", line)
        item = _text(a[1])
        if item not in h["items"]:
            raise SahlError(f"عنصر قائمة سياق مش موجود «{item}»", line)
        h["value"] = item
        fire(h, item, line)
        return item

    # ---------- قلب وشارة وسحب ----------
    def b_flip(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_قابلة_للقلب", line)
        show(f"[بطاقة قلب: {_text(a[0])}]")
        return handle(
            "بطاقة_قابلة_للقلب", front_title=_text(a[0]),
            front_body=_text(a[1]),
            back_title=_text(a[2]) if len(a) > 2 else _text(a[0]),
            back_body=_text(a[3]) if len(a) > 3 else "",
            value="أمامي", __cb=cb)

    def b_flip_toggle(a, line):
        arity(a, 1, 1, "اقلب_بطاقة", line)
        h = as_handle(a[0], ("بطاقة_قابلة_للقلب",), "اقلب_بطاقة", line)
        h["value"] = "خلفي" if h["value"] == "أمامي" else "أمامي"
        fire(h, h["value"], line)
        return h["value"]

    def b_badge(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "شارة_إشعار", line)
        count = max(0, int(_num(a[1]))) if len(a) > 1 else 0
        show(f"[شارة إشعار: {_text(a[0])} ({badge_count_text(count)})]")
        return handle("شارة_إشعار", label=_text(a[0]), value=count,
                      __cb=cb)

    def b_set_badge(a, line):
        arity(a, 2, 2, "عين_شارة_إشعار", line)
        h = as_handle(a[0], ("شارة_إشعار",), "عين_شارة_إشعار", line)
        return set_value(h, "value", max(0, int(_num(a[1]))), line)

    def b_pull(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 1, "سحب_للتحديث", line)
        label = _text(a[0]) if a else "اسحب للتحديث"
        show(f"[سحب للتحديث: {label}]")
        return handle("سحب_للتحديث", label=label, refreshing=False,
                      __cb=cb)

    def b_trigger_pull(a, line):
        arity(a, 1, 1, "حدث_سحب_للتحديث", line)
        h = as_handle(a[0], ("سحب_للتحديث",), "حدث_سحب_للتحديث", line)
        if h["refreshing"]:
            return False
        h["refreshing"] = True
        fire(h, True, line)
        return True

    def b_finish_pull(a, line):
        arity(a, 1, 1, "انهي_سحب_للتحديث", line)
        h = as_handle(a[0], ("سحب_للتحديث",), "انهي_سحب_للتحديث", line)
        was = h["refreshing"]
        h["refreshing"] = False
        return was

    # ---------- منزلق نطاق وعارض صورة ----------
    def b_range(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 5, "منزلق_نطاق", line)
        lo, hi = _num(a[1]), _num(a[2])
        if lo >= hi:
            raise SahlError(
                "منزلق_نطاق الحد الأدنى لازم يكون أصغر من الأقصى", line)
        low = _num(a[3]) if len(a) > 3 else lo
        high = _num(a[4]) if len(a) > 4 else hi
        low, high = normalize_range(low, high, lo, hi)
        show(f"[منزلق نطاق: {_text(a[0])} {low}..{high}]")
        return handle("منزلق_نطاق", label=_text(a[0]), min=_norm(lo),
                      max=_norm(hi), low=low, high=high, __cb=cb)

    def range_dict(h):
        return {"من": h["low"], "إلى": h["high"]}

    def b_range_value(a, line):
        arity(a, 1, 1, "قيمة_نطاق", line)
        return range_dict(as_handle(a[0], ("منزلق_نطاق",),
                                    "قيمة_نطاق", line))

    def b_set_range(a, line):
        arity(a, 3, 3, "عين_نطاق", line)
        h = as_handle(a[0], ("منزلق_نطاق",), "عين_نطاق", line)
        low, high = normalize_range(a[1], a[2], h["min"], h["max"])
        if (h["low"], h["high"]) != (low, high):
            h["low"], h["high"] = low, high
            fire(h, range_dict(h), line)
        return range_dict(h)

    def b_zoom(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "عارض_صورة_مكبر", line)
        source = _text(a[0]).strip()
        if not source:
            raise SahlError(
                "عارض_صورة_مكبر بياخد مسار صورة من assets أو رابط "
                "content/https", line)
        if source.startswith("http://"):
            raise SahlError(
                "عارض_صورة_مكبر بياخد https بس مش http مكشوف", line)
        show(f"[عارض صورة مكبر: {source}]")
        return handle("عارض_صورة_مكبر", source=source,
                      height=_norm(_num(a[1])) if len(a) > 1 else 280,
                      value=1, __cb=cb)

    def b_set_zoom(a, line):
        arity(a, 2, 2, "عين_تكبير_صورة", line)
        h = as_handle(a[0], ("عارض_صورة_مكبر",), "عين_تكبير_صورة", line)
        return set_value(h, "value",
                         clamp_value(a[1], 1, 5), line)

    def b_zoom_state(a, line):
        arity(a, 1, 1, "حالة_عارض_صورة", line)
        h = as_handle(a[0], ("عارض_صورة_مكبر",), "حالة_عارض_صورة", line)
        return {"مصدر": h["source"], "تكبير": h["value"],
                "حالة": "غير_متاح_مفسر"}

    builtins = {
        "منتقي_ملف_متعدد": make_picker(
            "منتقي_ملف_متعدد", "اختر ملفات", "*/*"),
        "multi_file_picker": make_picker(
            "منتقي_ملف_متعدد", "اختر ملفات", "*/*"),
        "منتقي_صورة_متعدد": make_picker(
            "منتقي_صورة_متعدد", "اختر صوراً", "image/*"),
        "multi_image_picker": make_picker(
            "منتقي_صورة_متعدد", "اختر صوراً", "image/*"),
        "عداد_دائري": b_counter, "circular_counter": b_counter,
        "أكورديون": b_accordion, "اكورديون": b_accordion,
        "accordion": b_accordion, "accordion_alt": b_accordion,
        "تبويبات_سفلية_زجاجية": b_tabs, "glass_bottom_tabs": b_tabs,
        "بطاقة_قابلة_للقلب": b_flip, "flip_card": b_flip,
        "شارة_إشعار": b_badge, "شارة_اشعار": b_badge,
        "notification_badge": b_badge,
        "notification_badge_alt": b_badge,
        "قائمة_سياق": b_context, "context_menu": b_context,
        "سحب_للتحديث": b_pull, "pull_to_refresh": b_pull,
        "مقياس_دائري": b_gauge, "circular_gauge": b_gauge,
        "منزلق_نطاق": b_range, "range_slider": b_range,
        "عارض_صورة_مكبر": b_zoom, "zoomable_image": b_zoom,
        "قيمة_ملفات_مختارة": picker_getter("قيمة_ملفات_مختارة"),
        "selected_files_value": picker_getter("selected_files_value"),
        "عين_ملفات_مختارة": picker_setter("عين_ملفات_مختارة"),
        "set_selected_files": picker_setter("set_selected_files"),
        "امسح_ملفات_مختارة": picker_clear("امسح_ملفات_مختارة"),
        "clear_selected_files": picker_clear("clear_selected_files"),
        "قيمة_صور_مختارة": picker_getter("قيمة_صور_مختارة"),
        "selected_images_value": picker_getter("selected_images_value"),
        "عين_صور_مختارة": picker_setter("عين_صور_مختارة"),
        "set_selected_images": picker_setter("set_selected_images"),
        "امسح_صور_مختارة": picker_clear("امسح_صور_مختارة"),
        "clear_selected_images": picker_clear("clear_selected_images"),
        "قيمة_عداد_دائري": ranged_getter("عداد_دائري",
                                         "قيمة_عداد_دائري"),
        "circular_counter_value": ranged_getter(
            "عداد_دائري", "circular_counter_value"),
        "عين_عداد_دائري": ranged_setter("عداد_دائري",
                                        "عين_عداد_دائري", "min"),
        "set_circular_counter": ranged_setter(
            "عداد_دائري", "set_circular_counter", "min"),
        "قيمة_أكورديون": ranged_getter("أكورديون", "قيمة_أكورديون"),
        "قيمة_اكورديون": ranged_getter("أكورديون", "قيمة_اكورديون"),
        "accordion_value": ranged_getter("أكورديون", "accordion_value"),
        "accordion_value_alt": ranged_getter("أكورديون",
                                            "accordion_value"),
        "افتح_أكورديون": b_open_accordion,
        "افتح_اكورديون": b_open_accordion,
        "open_accordion": b_open_accordion,
        "open_accordion_alt": b_open_accordion,
        "اغلق_أكورديون": b_close_accordion,
        "اغلق_اكورديون": b_close_accordion,
        "close_accordion": b_close_accordion,
        "close_accordion_alt": b_close_accordion,
        "قيمة_تبويبات_سفلية": ranged_getter(
            "تبويبات_سفلية_زجاجية", "قيمة_تبويبات_سفلية"),
        "glass_tabs_value": ranged_getter(
            "تبويبات_سفلية_زجاجية", "glass_tabs_value"),
        "عين_تبويبات_سفلية": b_set_tabs,
        "set_glass_tabs": b_set_tabs,
        "اضغط_تبويب_سفلي": b_press_tab,
        "press_glass_tab": b_press_tab,
        "حالة_قلب": ranged_getter("بطاقة_قابلة_للقلب", "حالة_قلب"),
        "flip_state": ranged_getter("بطاقة_قابلة_للقلب", "flip_state"),
        "اقلب_بطاقة": b_flip_toggle, "flip_card_toggle": b_flip_toggle,
        "قيمة_شارة_إشعار": ranged_getter("شارة_إشعار",
                                         "قيمة_شارة_إشعار"),
        "قيمة_شارة_اشعار": ranged_getter("شارة_إشعار",
                                         "قيمة_شارة_اشعار"),
        "notif_badge_value": ranged_getter("شارة_إشعار",
                                          "notif_badge_value"),
        "notif_badge_value_alt": ranged_getter("شارة_إشعار",
                                              "notif_badge_value"),
        "عين_شارة_إشعار": b_set_badge, "عين_شارة_اشعار": b_set_badge,
        "set_notif_badge": b_set_badge,
        "set_notif_badge_alt": b_set_badge,
        "قيمة_قائمة_سياق": ranged_getter("قائمة_سياق",
                                         "قيمة_قائمة_سياق"),
        "context_menu_value": ranged_getter("قائمة_سياق",
                                           "context_menu_value"),
        "اضغط_قائمة_سياق": b_press_context,
        "press_context_menu": b_press_context,
        "افتح_قائمة_سياق": lambda a, ln: (
            as_handle(a[0], ("قائمة_سياق",), "افتح_قائمة_سياق", ln),
            False)[1],
        "open_context_menu": lambda a, ln: (
            as_handle(a[0], ("قائمة_سياق",), "open_context_menu", ln),
            False)[1],
        "حدث_سحب_للتحديث": b_trigger_pull,
        "trigger_pull_refresh": b_trigger_pull,
        "انهي_سحب_للتحديث": b_finish_pull,
        "finish_pull_refresh": b_finish_pull,
        "حالة_سحب_تحديث": lambda a, ln: as_handle(
            a[0], ("سحب_للتحديث",), "حالة_سحب_تحديث", ln)["refreshing"],
        "pull_refresh_state": lambda a, ln: as_handle(
            a[0], ("سحب_للتحديث",), "pull_refresh_state", ln)["refreshing"],
        "قيمة_مقياس_دائري": ranged_getter("مقياس_دائري",
                                          "قيمة_مقياس_دائري"),
        "gauge_value": ranged_getter("مقياس_دائري", "gauge_value"),
        "عين_مقياس_دائري": ranged_setter("مقياس_دائري",
                                         "عين_مقياس_دائري", None),
        "set_gauge": ranged_setter("مقياس_دائري", "set_gauge", None),
        "قيمة_نطاق": b_range_value, "range_value": b_range_value,
        "عين_نطاق": b_set_range, "set_range": b_set_range,
        "قيمة_تكبير_صورة": ranged_getter("عارض_صورة_مكبر",
                                         "قيمة_تكبير_صورة"),
        "image_zoom_value": ranged_getter("عارض_صورة_مكبر",
                                          "image_zoom_value"),
        "عين_تكبير_صورة": b_set_zoom, "set_image_zoom": b_set_zoom,
        "حالة_عارض_صورة": b_zoom_state,
        "zoom_image_state": b_zoom_state,
        "تنسيق_عدد_شارة": lambda a, ln: badge_count_text(a[0]),
        "badge_count_text": lambda a, ln: badge_count_text(a[0]),
        "نسبة_قيمة": lambda a, ln: value_percent(a[0], a[1], a[2]),
        "value_percent": lambda a, ln: value_percent(a[0], a[1], a[2]),
        "تطبيع_نطاق": lambda a, ln: normalize_range(
            a[0], a[1], a[2], a[3]),
        "normalize_range": lambda a, ln: normalize_range(
            a[0], a[1], a[2], a[3]),
        "حد_قيمة": lambda a, ln: clamp_value(a[0], a[1], a[2]),
        "clamp_value": lambda a, ln: clamp_value(a[0], a[1], a[2]),
        "مكونات_أندرويد٣٨": lambda a, ln: list(ANDROID38_COMPONENTS),
        "android38_components": lambda a, ln: list(
            ANDROID38_COMPONENTS),
    }
    return builtins
