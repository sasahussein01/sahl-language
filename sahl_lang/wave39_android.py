"""موجة 39 — أندرويد وتصميم: زجاج تفاعلي ومكونات حية هادية.

نفس الدلالات في runtime/com/sahl/runtime/SahlWave39.java:
- ورقة سفلية زجاجية بقائمة اختيارات، شريط بحث زجاجي بمسح، مؤشر
  صفحة زجاجي بنقاط ممتدة والتفاف، بطاقة سحب للحذف مع استعادة،
  شريط تقدم متموج، مقياس حرارة عمودي، رقائق أيقونات، قائمة
  أفقية بطاقات، مبدل أيقونة، زر نبضي، تلميح زجاجي، منتقي رقم
  عجلة (NumberPicker نظامي في APK)، شريط إحصائيات مصغر، وبطاقة
  عد تنازلي بمؤقت حقيقي في APK.
- دوال نقية بنفس النتائج في المفسر وJava: تنسيق_مدة_قصيرة،
  عد_كلمات، لون_حرارة، التفاف_مؤشر.

حدود صادقة: المفسر مابيرسمش ولا بيسحب ولا بيعد وقت حقيقي —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير من عين_*/اضغط_*/
تقدم_* بس، وبيطبع سطر معاينة. السحب الفعلي والعجلة والمؤقت
الثانية-بثانية في APK بس. «زجاجي» سطح شفاف هادي بحدود وظل،
مش ضبابية خلفية حقيقية (دي زجاج_سائل موجة 13). اللي كان موجود
قبل كده مش مكرر: بحث_اقتراحات/مؤشر_نقاط/بطاقة_قابلة_للسحب/
تقدم_متحرك (37)، رقائق_اختيار/معرض_أفقي/عداد_كمية (15)،
شيت/بحث/زر_عائم (الأساس) — مكونات 39 أشكال وحالات مختلفة.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE39_ARITY", "WAVE39_CONTAINER", "check_wave39",
           "make_wave39_builtins", "short_duration", "word_count",
           "heat_color", "wrap_index", "validate_sheet_items",
           "validate_icon_chips", "validate_rail_cards",
           "validate_mini_stats", "ANDROID39_COMPONENTS"]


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


def _clamp(value, lo, hi):
    lo, hi = _num(lo), _num(hi)
    if lo > hi:
        lo, hi = hi, lo
    return _norm(max(lo, min(hi, _num(value))))


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def short_duration(seconds):
    total = max(0, int(_num(seconds)))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def word_count(text):
    return len([w for w in re.split(r"\s+", _text(text).strip()) if w])


def _mix_channel(a, b, t):
    return int(math.floor(a + (b - a) * t + 0.5))


def heat_color(value, lo, hi):
    """تدرج هادي: مريمي بارد -> كهرماني -> طيني دافئ (من غير نيون)."""
    lo, hi = _num(lo), _num(hi)
    t = 0.0 if hi == lo else max(0.0, min(1.0,
                                          (_num(value) - lo) / (hi - lo)))
    cold, mid, hot = (0x4E, 0x8A, 0x74), (0xD9, 0xA4, 0x41), \
        (0xB3, 0x54, 0x3F)
    if t <= 0.5:
        a, b, u = cold, mid, t * 2
    else:
        a, b, u = mid, hot, (t - 0.5) * 2
    return "#%02X%02X%02X" % tuple(
        _mix_channel(a[i], b[i], u) for i in range(3))


def wrap_index(index, count):
    n = int(_num(count))
    if n <= 0:
        return -1
    return int(_num(index)) % n


# ---------------- تحقق مدخلات المكونات ----------------
def _item_fields(item, title_keys, body_keys=()):
    if isinstance(item, dict):
        title = next((_text(item[k]) for k in title_keys if k in item),
                     "")
        body = next((_text(item[k]) for k in body_keys if k in item), "")
        return title, body, item
    if isinstance(item, (list, tuple)):
        return (_text(item[0]) if item else "",
                _text(item[1]) if len(item) > 1 else "", {})
    return _text(item), "", {}


def _icon_of(raw):
    if isinstance(raw, dict):
        icon = _text(raw.get("أيقونة", raw.get("icon", "apps")))
        return icon or "apps"
    return "apps"


def validate_sheet_items(value, line=None):
    if not isinstance(value, (list, tuple)) or not 1 <= len(value) <= 12:
        raise SahlError(
            "ورقة_سفلية_زجاجية بتاخد قائمة من اختيار لـ12 اختياراً: "
            "[\"مشاركة\"، \"حفظ\"] أو [{\"عنوان\": \"مشاركة\"، "
            "\"أيقونة\": \"share\"}]", line)
    out = []
    for item in value:
        title, _b, raw = _item_fields(item, ("عنوان", "title"))
        if not title:
            raise SahlError("اختيار ورقة سفلية من غير عنوان", line)
        out.append({"عنوان": title, "أيقونة": _icon_of(raw)})
    return out


def validate_icon_chips(value, line=None):
    if not isinstance(value, (list, tuple)) or not 2 <= len(value) <= 10:
        raise SahlError(
            "رقائق_أيقونات بتاخد قائمة من رقاقتين لـ10: "
            "[{\"عنوان\": \"الكل\"، \"أيقونة\": \"apps\"}]", line)
    out = []
    for item in value:
        title, _b, raw = _item_fields(item, ("عنوان", "title"))
        if not title:
            raise SahlError("رقاقة أيقونة من غير عنوان", line)
        out.append({"عنوان": title, "أيقونة": _icon_of(raw)})
    return out


def validate_rail_cards(value, line=None):
    if not isinstance(value, (list, tuple)) or not 1 <= len(value) <= 20:
        raise SahlError(
            "قائمة_أفقية_بطاقات بتاخد قائمة من بطاقة لـ20 بطاقة: "
            "[{\"عنوان\": \"ساحل\"، \"نص\": \"وصف\"، "
            "\"أيقونة\": \"photo\"}]", line)
    out = []
    for item in value:
        title, body, raw = _item_fields(
            item, ("عنوان", "title"), ("نص", "body", "وصف"))
        if not title:
            raise SahlError("بطاقة أفقية من غير عنوان", line)
        out.append({"عنوان": title, "نص": body,
                    "أيقونة": _icon_of(raw)})
    return out


def validate_mini_stats(value, line=None):
    if not isinstance(value, (list, tuple)) or not 2 <= len(value) <= 4:
        raise SahlError(
            "شريط_إحصائيات_مصغر بياخد من إحصائيتين لـ4: "
            "[{\"عنوان\": \"مهام\"، \"قيمة\": 12، "
            "\"أيقونة\": \"check_circle\"}]", line)
    out = []
    for item in value:
        title, _b, raw = _item_fields(item, ("عنوان", "title"))
        if not title:
            raise SahlError("إحصائية مصغرة من غير عنوان", line)
        stat_value = raw.get("قيمة", raw.get("value", "")) \
            if isinstance(raw, dict) else ""
        out.append({"عنوان": title, "قيمة": stat_value,
                    "أيقونة": _icon_of(raw)})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_ورقة_سفلية", "glass_sheet_value", "glassSheetValue", 1, 1),
    ("اضغط_ورقة_سفلية", "press_glass_sheet", "pressGlassSheet", 2, 2),
    ("افتح_ورقة_سفلية", "open_glass_sheet", "openGlassSheet", 1, 1),
    ("اغلق_ورقة_سفلية", "close_glass_sheet", "closeGlassSheet", 1, 1),
    ("حالة_ورقة_سفلية", "glass_sheet_state", "glassSheetState", 1, 1),
    ("قيمة_بحث_زجاجي", "glass_search_value", "glassSearchValue", 1, 1),
    ("عين_بحث_زجاجي", "set_glass_search", "setGlassSearch", 2, 2),
    ("امسح_بحث_زجاجي", "clear_glass_search", "clearGlassSearch", 1, 1),
    ("قيمة_مؤشر_صفحة", "page_indicator_value",
     "pageIndicatorValue", 1, 1),
    ("عين_مؤشر_صفحة", "set_page_indicator", "setPageIndicator", 2, 2),
    ("التالي_مؤشر_صفحة", "next_page_indicator",
     "nextPageIndicator", 1, 1),
    ("السابق_مؤشر_صفحة", "prev_page_indicator",
     "prevPageIndicator", 1, 1),
    ("حالة_سحب_حذف", "swipe_delete_state", "swipeDeleteState", 1, 1),
    ("احذف_بطاقة_سحب", "delete_swipe_card", "deleteSwipeCard", 1, 1),
    ("استعد_بطاقة_سحب", "restore_swipe_card",
     "restoreSwipeCard", 1, 1),
    ("قيمة_تقدم_متموج", "wavy_progress_value",
     "wavyProgressValue", 1, 1),
    ("عين_تقدم_متموج", "set_wavy_progress", "setWavyProgress", 2, 2),
    ("قيمة_حرارة", "thermometer_value", "thermometerValue", 1, 1),
    ("عين_حرارة", "set_thermometer", "setThermometer", 2, 2),
    ("قيمة_رقائق_أيقونات", "icon_chips_value", "iconChipsValue", 1, 1),
    ("عين_رقائق_أيقونات", "set_icon_chips", "setIconChips", 2, 2),
    ("اضغط_رقاقة_أيقونة", "press_icon_chip", "pressIconChip", 2, 2),
    ("قيمة_قائمة_أفقية", "card_rail_value", "cardRailValue", 1, 1),
    ("اضغط_بطاقة_أفقية", "press_rail_card", "pressRailCard", 2, 2),
    ("مرر_لقائمة_أفقية", "scroll_card_rail", "scrollCardRail", 2, 2),
    ("قيمة_مبدل_أيقونة", "icon_toggle_value", "iconToggleValue", 1, 1),
    ("عين_مبدل_أيقونة", "set_icon_toggle", "setIconToggle", 2, 2),
    ("بدل_مبدل_أيقونة", "toggle_icon_toggle",
     "toggleIconToggle", 1, 1),
    ("قيمة_زر_نبضي", "pulse_button_value", "pulseButtonValue", 1, 1),
    ("اضغط_زر_نبضي", "press_pulse_button", "pressPulseButton", 1, 1),
    ("حالة_تلميح", "glass_tooltip_state", "glassTooltipState", 1, 1),
    ("اظهر_تلميح", "show_glass_tooltip", "showGlassTooltip", 1, 1),
    ("اخف_تلميح", "hide_glass_tooltip", "hideGlassTooltip", 1, 1),
    ("قيمة_عجلة_رقم", "wheel_picker_value", "wheelPickerValue", 1, 1),
    ("عين_عجلة_رقم", "set_wheel_picker", "setWheelPicker", 2, 2),
    ("زود_عجلة_رقم", "step_wheel_picker_up",
     "stepWheelPickerUp", 1, 1),
    ("نقص_عجلة_رقم", "step_wheel_picker_down",
     "stepWheelPickerDown", 1, 1),
    ("قيمة_إحصائيات_مصغرة", "mini_stats_value",
     "miniStatsValue", 1, 1),
    ("عين_إحصائية_مصغرة", "set_mini_stat", "setMiniStat", 3, 3),
    ("قيمة_عد_تنازلي", "countdown_value", "countdownValue", 1, 1),
    ("حالة_عد_تنازلي", "countdown_state", "countdownState", 1, 1),
    ("ابدأ_عد_تنازلي", "start_countdown", "startCountdown", 1, 1),
    ("اوقف_عد_تنازلي", "pause_countdown", "pauseCountdown", 1, 1),
    ("صفر_عد_تنازلي", "reset_countdown", "resetCountdown", 1, 1),
    ("تقدم_عد_تنازلي", "advance_countdown", "advanceCountdown", 2, 2),
    ("تنسيق_مدة_قصيرة", "short_duration", "shortDuration", 1, 1),
    ("عد_كلمات", "word_count", "wordCount", 1, 1),
    ("لون_حرارة", "heat_color", "heatColor", 3, 3),
    ("التفاف_مؤشر", "wrap_index", "wrapIndex", 2, 2),
    ("مكونات_أندرويد٣٩", "android39_components",
     "android39Components", 0, 0),
]
WAVE39_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE39_ARITY[_ar] = (_lo, _hi, f"SahlWave39.{_java}")
    WAVE39_ARITY[_en] = (_lo, _hi, f"SahlWave39.{_java}")

_CONTAINER_SPECS = [
    ("ورقة_سفلية_زجاجية", "glass_bottom_sheet", "glassBottomSheet"),
    ("شريط_بحث_زجاجي", "glass_search_bar", "glassSearchBar"),
    ("مؤشر_صفحة_زجاجي", "glass_page_indicator",
     "glassPageIndicator"),
    ("بطاقة_سحب_للحذف", "swipe_delete_card", "swipeDeleteCard"),
    ("شريط_تقدم_متموج", "wavy_progress", "wavyProgress"),
    ("مقياس_حرارة", "thermometer_gauge", "thermometerGauge"),
    ("رقائق_أيقونات", "icon_chips", "iconChips"),
    ("قائمة_أفقية_بطاقات", "horizontal_card_rail",
     "horizontalCardRail"),
    ("مبدل_أيقونة", "icon_toggle", "iconToggle"),
    ("زر_نبضي", "pulse_button", "pulseButton"),
    ("تلميح_زجاجي", "glass_tooltip", "glassTooltip"),
    ("منتقي_رقم_عجلة", "wheel_number_picker", "wheelNumberPicker"),
    ("شريط_إحصائيات_مصغر", "mini_stat_strip", "miniStatStrip"),
    ("بطاقة_عد_تنازلي", "countdown_card", "countdownCard"),
]
WAVE39_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE39_CONTAINER[_ar] = f"SahlWave39.{_java}"
    WAVE39_CONTAINER[_en] = f"SahlWave39.{_java}"
ANDROID39_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave39(stmts, errors):
    """فحص دلالي للحرفيات: قوائم المكونات وحدود العجلة/الحرارة/المؤشر."""
    list_checks = {
        "رقائق_أيقونات": (validate_icon_chips, 0),
        "icon_chips": (validate_icon_chips, 0),
        "قائمة_أفقية_بطاقات": (validate_rail_cards, 0),
        "horizontal_card_rail": (validate_rail_cards, 0),
        "شريط_إحصائيات_مصغر": (validate_mini_stats, 0),
        "mini_stat_strip": (validate_mini_stats, 0),
        "ورقة_سفلية_زجاجية": (validate_sheet_items, 1),
        "glass_bottom_sheet": (validate_sheet_items, 1),
    }
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                if name in list_checks:
                    fn, pos = list_checks[name]
                    if len(args) > pos:
                        lit = _literal(args[pos])
                        if lit is not _MISSING and lit is not None:
                            try:
                                fn(lit, node[3])
                            except SahlError as exc:
                                errors.append(exc)
                if name in ("منتقي_رقم_عجلة", "wheel_number_picker") \
                        and len(args) > 2:
                    lo, hi = _literal(args[1]), _literal(args[2])
                    if isinstance(lo, (int, float)) \
                            and isinstance(hi, (int, float)) \
                            and lo >= hi:
                        errors.append(SahlError(
                            "منتقي_رقم_عجلة الحد الأدنى لازم يكون "
                            "أصغر من الأقصى", node[3]))
                if name in ("مقياس_حرارة", "thermometer_gauge") \
                        and len(args) > 3:
                    lo, hi = _literal(args[2]), _literal(args[3])
                    if isinstance(lo, (int, float)) \
                            and isinstance(hi, (int, float)) \
                            and lo >= hi:
                        errors.append(SahlError(
                            "مقياس_حرارة الحد الأدنى لازم يكون أصغر "
                            "من الأقصى", node[3]))
                if name in ("مؤشر_صفحة_زجاجي",
                            "glass_page_indicator") and args:
                    count = _literal(args[0])
                    if isinstance(count, (int, float)) \
                            and not 1 <= count <= 20:
                        errors.append(SahlError(
                            "مؤشر_صفحة_زجاجي عدد الصفحات من 1 لـ20",
                            node[3]))


def make_wave39_builtins(out=None, call_value=None):
    """مفسر: حالة مكونات حقيقية + معاينة نصية؛ سحب/عجلة/مؤقت APK بس."""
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
        h = {"__ui39": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__ui39") in kinds:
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

    def getter(kind, name, key="value"):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return as_handle(a[0], (kind,), name, line)[key]
        return fn

    def index_of(items, value, name, line, label):
        if isinstance(value, str) \
                and not value.strip().lstrip("-").isdigit():
            titles = [i["عنوان"] for i in items]
            if value not in titles:
                raise SahlError(f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(items) - 1, int(_num(value))))

    # ---------- ورقة سفلية زجاجية ----------
    def b_sheet(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "ورقة_سفلية_زجاجية", line)
        items = validate_sheet_items(a[1], line)
        show(f"[ورقة سفلية زجاجية: {_text(a[0])}]")
        return handle("ورقة_سفلية_زجاجية", title=_text(a[0]),
                      items=items, value="", open=False, __cb=cb)

    def b_press_sheet(a, line):
        arity(a, 2, 2, "اضغط_ورقة_سفلية", line)
        h = as_handle(a[0], ("ورقة_سفلية_زجاجية",),
                      "اضغط_ورقة_سفلية", line)
        idx = index_of(h["items"], a[1], "اضغط_ورقة_سفلية", line,
                       "اختيار ورقة سفلية")
        title = h["items"][idx]["عنوان"]
        h["value"] = title
        h["open"] = False
        fire(h, title, line)
        return title

    def sheet_open(open_value, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("ورقة_سفلية_زجاجية",), name, line)
            h["open"] = open_value
            return open_value
        return fn

    # ---------- شريط بحث زجاجي ----------
    def b_search(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 2, "شريط_بحث_زجاجي", line)
        hint = _text(a[0]) if a else "ابحث"
        initial = _text(a[1]) if len(a) > 1 else ""
        show(f"[شريط بحث زجاجي: {hint}]")
        return handle("شريط_بحث_زجاجي", hint=hint, value=initial,
                      __cb=cb)

    def b_set_search(a, line):
        arity(a, 2, 2, "عين_بحث_زجاجي", line)
        h = as_handle(a[0], ("شريط_بحث_زجاجي",), "عين_بحث_زجاجي",
                      line)
        return set_value(h, "value", _text(a[1]), line)

    def b_clear_search(a, line):
        arity(a, 1, 1, "امسح_بحث_زجاجي", line)
        h = as_handle(a[0], ("شريط_بحث_زجاجي",), "امسح_بحث_زجاجي",
                      line)
        return set_value(h, "value", "", line)

    # ---------- مؤشر صفحة زجاجي ----------
    def b_indicator(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "مؤشر_صفحة_زجاجي", line)
        count = int(_num(a[0]))
        if not 1 <= count <= 20:
            raise SahlError(
                "مؤشر_صفحة_زجاجي عدد الصفحات من 1 لـ20", line)
        current = wrap_index(a[1], count) if len(a) > 1 else 0
        show(f"[مؤشر صفحة زجاجي: {current + 1}/{count}]")
        return handle("مؤشر_صفحة_زجاجي", count=count, value=current,
                      __cb=cb)

    def b_set_indicator(a, line):
        arity(a, 2, 2, "عين_مؤشر_صفحة", line)
        h = as_handle(a[0], ("مؤشر_صفحة_زجاجي",), "عين_مؤشر_صفحة",
                      line)
        return set_value(h, "value",
                         wrap_index(a[1], h["count"]), line)

    def indicator_step(delta, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("مؤشر_صفحة_زجاجي",), name, line)
            return set_value(
                h, "value",
                wrap_index(h["value"] + delta, h["count"]), line)
        return fn

    # ---------- بطاقة سحب للحذف ----------
    def b_swipe_delete(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "بطاقة_سحب_للحذف", line)
        show(f"[بطاقة سحب للحذف: {_text(a[0])}]")
        return handle("بطاقة_سحب_للحذف", title=_text(a[0]),
                      body=_text(a[1]) if len(a) > 1 else "",
                      value="ظاهرة", __cb=cb)

    def swipe_set(state, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("بطاقة_سحب_للحذف",), name, line)
            return set_value(h, "value", state, line)
        return fn

    # ---------- تقدم متموج وحرارة ----------
    def b_wavy(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "شريط_تقدم_متموج", line)
        hi = _num(a[2]) if len(a) > 2 else 100
        if hi <= 0:
            raise SahlError(
                "شريط_تقدم_متموج الأقصى لازم يكون موجباً", line)
        value = _clamp(a[1], 0, hi)
        show(f"[شريط تقدم متموج: {_text(a[0])} = {_text(value)}]")
        return handle("شريط_تقدم_متموج", label=_text(a[0]),
                      value=value, max=_norm(hi), __cb=cb)

    def b_set_wavy(a, line):
        arity(a, 2, 2, "عين_تقدم_متموج", line)
        h = as_handle(a[0], ("شريط_تقدم_متموج",), "عين_تقدم_متموج",
                      line)
        return set_value(h, "value", _clamp(a[1], 0, h["max"]), line)

    def b_thermo(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 5, "مقياس_حرارة", line)
        lo, hi = _num(a[2]), _num(a[3])
        if lo >= hi:
            raise SahlError(
                "مقياس_حرارة الحد الأدنى لازم يكون أصغر من الأقصى",
                line)
        value = _clamp(a[1], lo, hi)
        show(f"[مقياس حرارة: {_text(a[0])} = {_text(value)}]")
        return handle("مقياس_حرارة", label=_text(a[0]), value=value,
                      min=_norm(lo), max=_norm(hi),
                      unit=_text(a[4]) if len(a) > 4 else "°",
                      __cb=cb)

    def b_set_thermo(a, line):
        arity(a, 2, 2, "عين_حرارة", line)
        h = as_handle(a[0], ("مقياس_حرارة",), "عين_حرارة", line)
        return set_value(h, "value",
                         _clamp(a[1], h["min"], h["max"]), line)

    # ---------- رقائق أيقونات وقائمة أفقية ----------
    def b_chips(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "رقائق_أيقونات", line)
        chips = validate_icon_chips(a[0], line)
        current = index_of(chips, a[1], "رقائق_أيقونات", line,
                           "رقاقة أيقونة") if len(a) > 1 else 0
        show("[رقائق أيقونات: "
             + "، ".join(c["عنوان"] for c in chips) + "]")
        return handle("رقائق_أيقونات", items=chips, value=current,
                      __cb=cb)

    def chips_set(name, always_fire):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], ("رقائق_أيقونات",), name, line)
            idx = index_of(h["items"], a[1], name, line,
                           "رقاقة أيقونة")
            if always_fire:
                h["value"] = idx
                fire(h, idx, line)
                return idx
            return set_value(h, "value", idx, line)
        return fn

    def b_rail(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "قائمة_أفقية_بطاقات", line)
        cards = validate_rail_cards(a[0], line)
        show("[قائمة أفقية بطاقات: "
             + "، ".join(c["عنوان"] for c in cards) + "]")
        return handle("قائمة_أفقية_بطاقات", items=cards, value=-1,
                      __cb=cb)

    def rail_set(name, always_fire):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], ("قائمة_أفقية_بطاقات",), name, line)
            idx = index_of(h["items"], a[1], name, line,
                           "بطاقة أفقية")
            if always_fire:
                h["value"] = idx
                fire(h, idx, line)
                return idx
            return set_value(h, "value", idx, line)
        return fn

    # ---------- مبدل أيقونة وزر نبضي وتلميح ----------
    def b_toggle(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "مبدل_أيقونة", line)
        show(f"[مبدل أيقونة: {_text(a[0])}]")
        return handle(
            "مبدل_أيقونة", label=_text(a[0]), icon_on=_text(a[1]),
            icon_off=_text(a[2]) if len(a) > 2 else _text(a[1]),
            value=bool(a[3]) if len(a) > 3 else False, __cb=cb)

    def b_set_toggle(a, line):
        arity(a, 2, 2, "عين_مبدل_أيقونة", line)
        h = as_handle(a[0], ("مبدل_أيقونة",), "عين_مبدل_أيقونة", line)
        return set_value(h, "value", bool(a[1]), line)

    def b_flip_toggle(a, line):
        arity(a, 1, 1, "بدل_مبدل_أيقونة", line)
        h = as_handle(a[0], ("مبدل_أيقونة",), "بدل_مبدل_أيقونة", line)
        h["value"] = not h["value"]
        fire(h, h["value"], line)
        return h["value"]

    def b_pulse(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "زر_نبضي", line)
        show(f"[زر نبضي: {_text(a[0])}]")
        return handle("زر_نبضي", label=_text(a[0]),
                      icon=_text(a[1]) if len(a) > 1 else "bolt",
                      value=0, __cb=cb)

    def b_press_pulse(a, line):
        arity(a, 1, 1, "اضغط_زر_نبضي", line)
        h = as_handle(a[0], ("زر_نبضي",), "اضغط_زر_نبضي", line)
        h["value"] += 1
        fire(h, h["value"], line)
        return h["value"]

    def b_tooltip(a, line):
        arity(a, 2, 2, "تلميح_زجاجي", line)
        show(f"[تلميح زجاجي: {_text(a[0])}]")
        return handle("تلميح_زجاجي", anchor=_text(a[0]),
                      tip=_text(a[1]), value=False)

    def tooltip_set(state, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("تلميح_زجاجي",), name, line)
            h["value"] = state
            return state
        return fn

    # ---------- منتقي رقم عجلة ----------
    def wheel_snap(h, value):
        lo, hi, step = h["min"], h["max"], h["step"]
        snapped = lo + math.floor((_num(value) - lo) / step + 0.5) * step
        return _clamp(snapped, lo, hi)

    def b_wheel(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 5, "منتقي_رقم_عجلة", line)
        lo, hi = _num(a[1]), _num(a[2])
        if lo >= hi:
            raise SahlError(
                "منتقي_رقم_عجلة الحد الأدنى لازم يكون أصغر من الأقصى",
                line)
        step = _num(a[4]) if len(a) > 4 else 1
        if step <= 0:
            raise SahlError(
                "منتقي_رقم_عجلة الخطوة لازم تكون موجبة", line)
        h = handle("منتقي_رقم_عجلة", label=_text(a[0]),
                   min=_norm(lo), max=_norm(hi), step=_norm(step),
                   value=_norm(lo), __cb=cb)
        h["value"] = wheel_snap(h, a[3] if len(a) > 3 else lo)
        show(f"[منتقي رقم عجلة: {_text(a[0])} = {_text(h['value'])}]")
        return h

    def b_set_wheel(a, line):
        arity(a, 2, 2, "عين_عجلة_رقم", line)
        h = as_handle(a[0], ("منتقي_رقم_عجلة",), "عين_عجلة_رقم", line)
        return set_value(h, "value", wheel_snap(h, a[1]), line)

    def wheel_step(delta, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("منتقي_رقم_عجلة",), name, line)
            return set_value(
                h, "value",
                _clamp(h["value"] + delta * h["step"],
                       h["min"], h["max"]), line)
        return fn

    # ---------- إحصائيات مصغرة وعد تنازلي ----------
    def b_stats(a, line):
        arity(a, 1, 1, "شريط_إحصائيات_مصغر", line)
        stats = validate_mini_stats(a[0], line)
        show("[شريط إحصائيات مصغر: "
             + "، ".join(s["عنوان"] for s in stats) + "]")
        return handle("شريط_إحصائيات_مصغر", items=stats)

    def b_stats_value(a, line):
        arity(a, 1, 1, "قيمة_إحصائيات_مصغرة", line)
        h = as_handle(a[0], ("شريط_إحصائيات_مصغر",),
                      "قيمة_إحصائيات_مصغرة", line)
        return [dict(s) for s in h["items"]]

    def b_set_stat(a, line):
        arity(a, 3, 3, "عين_إحصائية_مصغرة", line)
        h = as_handle(a[0], ("شريط_إحصائيات_مصغر",),
                      "عين_إحصائية_مصغرة", line)
        idx = index_of(h["items"], a[1], "عين_إحصائية_مصغرة", line,
                       "إحصائية مصغرة")
        h["items"][idx]["قيمة"] = a[2]
        return a[2]

    def b_countdown(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "بطاقة_عد_تنازلي", line)
        total = int(_num(a[1]))
        if total <= 0:
            raise SahlError(
                "بطاقة_عد_تنازلي الثواني لازم تكون موجبة", line)
        show(f"[بطاقة عد تنازلي: {_text(a[0])} "
             f"{short_duration(total)}]")
        return handle("بطاقة_عد_تنازلي", label=_text(a[0]),
                      total=total, value=total, state="جاهز",
                      __cb=cb)

    def b_start_countdown(a, line):
        arity(a, 1, 1, "ابدأ_عد_تنازلي", line)
        h = as_handle(a[0], ("بطاقة_عد_تنازلي",), "ابدأ_عد_تنازلي",
                      line)
        if h["state"] == "خلص":
            h["value"] = h["total"]
        h["state"] = "شغال"
        return True

    def b_pause_countdown(a, line):
        arity(a, 1, 1, "اوقف_عد_تنازلي", line)
        h = as_handle(a[0], ("بطاقة_عد_تنازلي",), "اوقف_عد_تنازلي",
                      line)
        was = h["state"] == "شغال"
        if was:
            h["state"] = "موقوف"
        return was

    def b_reset_countdown(a, line):
        arity(a, 1, 1, "صفر_عد_تنازلي", line)
        h = as_handle(a[0], ("بطاقة_عد_تنازلي",), "صفر_عد_تنازلي",
                      line)
        h["value"] = h["total"]
        h["state"] = "جاهز"
        return h["value"]

    def b_advance_countdown(a, line):
        arity(a, 2, 2, "تقدم_عد_تنازلي", line)
        h = as_handle(a[0], ("بطاقة_عد_تنازلي",), "تقدم_عد_تنازلي",
                      line)
        step = max(0, int(_num(a[1])))
        h["value"] = max(0, h["value"] - step)
        if h["value"] == 0 and h["state"] != "خلص":
            h["state"] = "خلص"
            fire(h, 0, line)
        return h["value"]

    builtins = {
        "ورقة_سفلية_زجاجية": b_sheet, "glass_bottom_sheet": b_sheet,
        "شريط_بحث_زجاجي": b_search, "glass_search_bar": b_search,
        "مؤشر_صفحة_زجاجي": b_indicator,
        "glass_page_indicator": b_indicator,
        "بطاقة_سحب_للحذف": b_swipe_delete,
        "swipe_delete_card": b_swipe_delete,
        "شريط_تقدم_متموج": b_wavy, "wavy_progress": b_wavy,
        "مقياس_حرارة": b_thermo, "thermometer_gauge": b_thermo,
        "رقائق_أيقونات": b_chips, "icon_chips": b_chips,
        "قائمة_أفقية_بطاقات": b_rail,
        "horizontal_card_rail": b_rail,
        "مبدل_أيقونة": b_toggle, "icon_toggle": b_toggle,
        "زر_نبضي": b_pulse, "pulse_button": b_pulse,
        "تلميح_زجاجي": b_tooltip, "glass_tooltip": b_tooltip,
        "منتقي_رقم_عجلة": b_wheel, "wheel_number_picker": b_wheel,
        "شريط_إحصائيات_مصغر": b_stats, "mini_stat_strip": b_stats,
        "بطاقة_عد_تنازلي": b_countdown, "countdown_card": b_countdown,
        "قيمة_ورقة_سفلية": getter("ورقة_سفلية_زجاجية",
                                  "قيمة_ورقة_سفلية"),
        "glass_sheet_value": getter("ورقة_سفلية_زجاجية",
                                    "glass_sheet_value"),
        "اضغط_ورقة_سفلية": b_press_sheet,
        "press_glass_sheet": b_press_sheet,
        "افتح_ورقة_سفلية": sheet_open(True, "افتح_ورقة_سفلية"),
        "open_glass_sheet": sheet_open(True, "open_glass_sheet"),
        "اغلق_ورقة_سفلية": sheet_open(False, "اغلق_ورقة_سفلية"),
        "close_glass_sheet": sheet_open(False, "close_glass_sheet"),
        "حالة_ورقة_سفلية": getter("ورقة_سفلية_زجاجية",
                                  "حالة_ورقة_سفلية", "open"),
        "glass_sheet_state": getter("ورقة_سفلية_زجاجية",
                                    "glass_sheet_state", "open"),
        "قيمة_بحث_زجاجي": getter("شريط_بحث_زجاجي", "قيمة_بحث_زجاجي"),
        "glass_search_value": getter("شريط_بحث_زجاجي",
                                     "glass_search_value"),
        "عين_بحث_زجاجي": b_set_search, "set_glass_search": b_set_search,
        "امسح_بحث_زجاجي": b_clear_search,
        "clear_glass_search": b_clear_search,
        "قيمة_مؤشر_صفحة": getter("مؤشر_صفحة_زجاجي",
                                 "قيمة_مؤشر_صفحة"),
        "page_indicator_value": getter("مؤشر_صفحة_زجاجي",
                                       "page_indicator_value"),
        "عين_مؤشر_صفحة": b_set_indicator,
        "set_page_indicator": b_set_indicator,
        "التالي_مؤشر_صفحة": indicator_step(1, "التالي_مؤشر_صفحة"),
        "next_page_indicator": indicator_step(1, "next_page_indicator"),
        "السابق_مؤشر_صفحة": indicator_step(-1, "السابق_مؤشر_صفحة"),
        "prev_page_indicator": indicator_step(-1, "prev_page_indicator"),
        "حالة_سحب_حذف": getter("بطاقة_سحب_للحذف", "حالة_سحب_حذف"),
        "swipe_delete_state": getter("بطاقة_سحب_للحذف",
                                     "swipe_delete_state"),
        "احذف_بطاقة_سحب": swipe_set("محذوفة", "احذف_بطاقة_سحب"),
        "delete_swipe_card": swipe_set("محذوفة", "delete_swipe_card"),
        "استعد_بطاقة_سحب": swipe_set("ظاهرة", "استعد_بطاقة_سحب"),
        "restore_swipe_card": swipe_set("ظاهرة", "restore_swipe_card"),
        "قيمة_تقدم_متموج": getter("شريط_تقدم_متموج",
                                  "قيمة_تقدم_متموج"),
        "wavy_progress_value": getter("شريط_تقدم_متموج",
                                      "wavy_progress_value"),
        "عين_تقدم_متموج": b_set_wavy, "set_wavy_progress": b_set_wavy,
        "قيمة_حرارة": getter("مقياس_حرارة", "قيمة_حرارة"),
        "thermometer_value": getter("مقياس_حرارة",
                                    "thermometer_value"),
        "عين_حرارة": b_set_thermo, "set_thermometer": b_set_thermo,
        "قيمة_رقائق_أيقونات": getter("رقائق_أيقونات",
                                     "قيمة_رقائق_أيقونات"),
        "icon_chips_value": getter("رقائق_أيقونات", "icon_chips_value"),
        "عين_رقائق_أيقونات": chips_set("عين_رقائق_أيقونات", False),
        "set_icon_chips": chips_set("set_icon_chips", False),
        "اضغط_رقاقة_أيقونة": chips_set("اضغط_رقاقة_أيقونة", True),
        "press_icon_chip": chips_set("press_icon_chip", True),
        "قيمة_قائمة_أفقية": getter("قائمة_أفقية_بطاقات",
                                   "قيمة_قائمة_أفقية"),
        "card_rail_value": getter("قائمة_أفقية_بطاقات",
                                  "card_rail_value"),
        "اضغط_بطاقة_أفقية": rail_set("اضغط_بطاقة_أفقية", True),
        "press_rail_card": rail_set("press_rail_card", True),
        "مرر_لقائمة_أفقية": rail_set("مرر_لقائمة_أفقية", False),
        "scroll_card_rail": rail_set("scroll_card_rail", False),
        "قيمة_مبدل_أيقونة": getter("مبدل_أيقونة", "قيمة_مبدل_أيقونة"),
        "icon_toggle_value": getter("مبدل_أيقونة", "icon_toggle_value"),
        "عين_مبدل_أيقونة": b_set_toggle,
        "set_icon_toggle": b_set_toggle,
        "بدل_مبدل_أيقونة": b_flip_toggle,
        "toggle_icon_toggle": b_flip_toggle,
        "قيمة_زر_نبضي": getter("زر_نبضي", "قيمة_زر_نبضي"),
        "pulse_button_value": getter("زر_نبضي", "pulse_button_value"),
        "اضغط_زر_نبضي": b_press_pulse,
        "press_pulse_button": b_press_pulse,
        "حالة_تلميح": getter("تلميح_زجاجي", "حالة_تلميح"),
        "glass_tooltip_state": getter("تلميح_زجاجي",
                                      "glass_tooltip_state"),
        "اظهر_تلميح": tooltip_set(True, "اظهر_تلميح"),
        "show_glass_tooltip": tooltip_set(True, "show_glass_tooltip"),
        "اخف_تلميح": tooltip_set(False, "اخف_تلميح"),
        "hide_glass_tooltip": tooltip_set(False, "hide_glass_tooltip"),
        "قيمة_عجلة_رقم": getter("منتقي_رقم_عجلة", "قيمة_عجلة_رقم"),
        "wheel_picker_value": getter("منتقي_رقم_عجلة",
                                     "wheel_picker_value"),
        "عين_عجلة_رقم": b_set_wheel, "set_wheel_picker": b_set_wheel,
        "زود_عجلة_رقم": wheel_step(1, "زود_عجلة_رقم"),
        "step_wheel_picker_up": wheel_step(1, "step_wheel_picker_up"),
        "نقص_عجلة_رقم": wheel_step(-1, "نقص_عجلة_رقم"),
        "step_wheel_picker_down": wheel_step(-1,
                                             "step_wheel_picker_down"),
        "قيمة_إحصائيات_مصغرة": b_stats_value,
        "mini_stats_value": b_stats_value,
        "عين_إحصائية_مصغرة": b_set_stat, "set_mini_stat": b_set_stat,
        "قيمة_عد_تنازلي": getter("بطاقة_عد_تنازلي", "قيمة_عد_تنازلي"),
        "countdown_value": getter("بطاقة_عد_تنازلي", "countdown_value"),
        "حالة_عد_تنازلي": getter("بطاقة_عد_تنازلي", "حالة_عد_تنازلي",
                                 "state"),
        "countdown_state": getter("بطاقة_عد_تنازلي", "countdown_state",
                                  "state"),
        "ابدأ_عد_تنازلي": b_start_countdown,
        "start_countdown": b_start_countdown,
        "اوقف_عد_تنازلي": b_pause_countdown,
        "pause_countdown": b_pause_countdown,
        "صفر_عد_تنازلي": b_reset_countdown,
        "reset_countdown": b_reset_countdown,
        "تقدم_عد_تنازلي": b_advance_countdown,
        "advance_countdown": b_advance_countdown,
        "تنسيق_مدة_قصيرة": lambda a, ln: short_duration(a[0]),
        "short_duration": lambda a, ln: short_duration(a[0]),
        "عد_كلمات": lambda a, ln: word_count(a[0]),
        "word_count": lambda a, ln: word_count(a[0]),
        "لون_حرارة": lambda a, ln: heat_color(a[0], a[1], a[2]),
        "heat_color": lambda a, ln: heat_color(a[0], a[1], a[2]),
        "التفاف_مؤشر": lambda a, ln: wrap_index(a[0], a[1]),
        "wrap_index": lambda a, ln: wrap_index(a[0], a[1]),
        "مكونات_أندرويد٣٩": lambda a, ln: list(ANDROID39_COMPONENTS),
        "android39_components": lambda a, ln: list(
            ANDROID39_COMPONENTS),
    }
    return builtins
