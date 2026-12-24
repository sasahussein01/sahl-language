"""موجة 42 (B) — أندرويد وتصميم: رسوم أفقية ومجوفة وشرارة
ومقارنة، حقول بريد ورابط وملاحظة واختيار متعدد ومستوى،
وزجاج ويب وشريط علوي وملف وأزرار ومهام وشبكة صور وقصص
دائرية. نفس الدلالات في runtime/com/sahl/runtime/SahlWave42.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيفتح WebView ولا
بيعرض صور أصول — بيحتفظ بحالة المكون وبينادي الرد عند
التغيير بس وبيطبع سطر معاينة. الرسم واللمس والصور وWebView
الحقيقي (https فقط، جافاسكربت مقفولة افتراضياً) في APK بس.
بطاقة الملف والمهام والقصص حالة وردود من بيانات معطاة، مش
خدمة حسابات ولا مزامنة؛ الزجاج تدرج شفاف بلمعة وحدود،
والضبابية الخلفية الحقيقية في زجاج_سائل (موجة 13) API 31+.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE42_ARITY", "WAVE42_CONTAINER", "check_wave42",
           "make_wave42_builtins", "is_valid_email",
           "normalize_email", "is_valid_url", "normalize_url",
           "part_percent", "values_trend", "validate_bars",
           "validate_donut", "validate_spark", "validate_compare",
           "validate_options", "validate_levels",
           "validate_actions", "validate_tasks",
           "validate_photos", "validate_rings",
           "ANDROID42_COMPONENTS"]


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
_EMAIL_RE = re.compile(
    r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def normalize_email(value):
    return _text(value).strip().lower()


def is_valid_email(value):
    text = normalize_email(value)
    if len(text) > 254 or ".." in text:
        return False
    if not _EMAIL_RE.fullmatch(text):
        return False
    local, domain = text.split("@")
    return not local.startswith(".") and not local.endswith(".") \
        and not domain.startswith("-") and not domain.startswith(".")


def normalize_url(value):
    """ينضف رابطاً: بيضيف https:// لو مفيش مخطط، ويرفض
    أي مخطط غير https (http بيترقى لـhttps). الغلط = \"\"."""
    text = _text(value).strip().replace(" ", "")
    if not text:
        return ""
    if text.lower().startswith("http://"):
        text = "https://" + text[7:]
    elif "://" in text:
        if not text.lower().startswith("https://"):
            return ""
    elif ":" in text.split("/")[0]:
        return ""
    else:
        text = "https://" + text
    rest = text[8:]
    host = rest.split("/")[0].split("?")[0].split("#")[0]
    if not host or "." not in host or host.startswith(".") \
            or host.endswith(".") or ".." in host:
        return ""
    if not re.fullmatch(r"[A-Za-z0-9.\-]+(:\d{1,5})?", host):
        return ""
    return text


def is_valid_url(value):
    return normalize_url(value) != ""


def part_percent(part, total):
    total = _num(total)
    if total <= 0:
        return 0
    pct = max(0.0, min(100.0, _num(part) / total * 100))
    return _norm(math.floor(pct * 10 + 0.5) / 10)


def values_trend(values):
    """اتجاه قيم: صاعد/هابط/ثابت من أول قيمة لآخرها (±1%)."""
    if not isinstance(values, (list, tuple)) or len(values) < 2:
        return "ثابت"
    first, last = _num(values[0]), _num(values[-1])
    base = max(1.0, abs(first))
    if last > first + base * 0.01:
        return "صاعد"
    if last < first - base * 0.01:
        return "هابط"
    return "ثابت"


# ---------------- تحقق مدخلات المكونات ----------------
def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def _titled(value, lo, hi, label, line):
    """عناصر {عنوان، قيمة} أو [عنوان، قيمة] بعناوين فريدة."""
    out, titles = [], set()
    for item in _items(value, lo, hi, label, line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            amount = _num(item.get("قيمة", item.get("value", 0)))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            title, amount = _text(item[0]), _num(item[1])
        else:
            raise SahlError(f"عنصر {label} لازم {{عنوان، قيمة}}", line)
        if not title or title in titles:
            raise SahlError(
                f"عنصر {label} من غير عنوان أو عنوانه مكرر", line)
        titles.add(title)
        out.append({"عنوان": title, "قيمة": _norm(amount)})
    return out


def validate_bars(value, line=None):
    out = _titled(value, 1, 12, "رسم_أعمدة_أفقية", line)
    if any(i["قيمة"] < 0 for i in out):
        raise SahlError(
            "الأعمدة الأفقية قيمها ماينفعش تكون سالبة", line)
    return out


def validate_donut(value, line=None):
    out = _titled(value, 2, 8, "رسم_دائري_مجوف", line)
    if any(i["قيمة"] <= 0 for i in out):
        raise SahlError(
            "شرائح الرسم المجوف لازم تكون موجبة", line)
    return out


def validate_spark(value, line=None):
    vals = [_norm(_num(v)) for v in
            _items(value, 2, 60, "رسم_شرارة", line)]
    return vals


def validate_compare(value, line=None):
    out, titles = [], set()
    for item in _items(value, 1, 8, "رسم_مقارنة", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            before = _num(item.get("قبل", item.get("before", 0)))
            after = _num(item.get("بعد", item.get("after", 0)))
        elif isinstance(item, (list, tuple)) and len(item) >= 3:
            title = _text(item[0])
            before, after = _num(item[1]), _num(item[2])
        else:
            raise SahlError(
                "عنصر رسم_مقارنة لازم {عنوان، قبل، بعد}", line)
        if not title or title in titles:
            raise SahlError(
                "عنصر مقارنة من غير عنوان أو عنوانه مكرر", line)
        if before < 0 or after < 0:
            raise SahlError(
                "قيم المقارنة ماينفعش تكون سالبة", line)
        titles.add(title)
        out.append({"عنوان": title, "قبل": _norm(before),
                    "بعد": _norm(after)})
    return out


def validate_options(value, line=None):
    out, seen = [], set()
    for raw in _items(value, 2, 20, "اختيار_متعدد", line):
        title = _text(raw.get("عنوان", raw.get("title", ""))) \
            if isinstance(raw, dict) else _text(raw)
        if not title or title in seen:
            raise SahlError(
                "خيار اختيار متعدد فاضي أو مكرر", line)
        seen.add(title)
        out.append(title)
    return out


def validate_levels(value, line=None):
    if value is None:
        return ["منخفض", "متوسط", "عالي"]
    out, seen = [], set()
    for raw in _items(value, 2, 6, "منتقي_مستوى", line):
        title = _text(raw)
        if not title or title in seen:
            raise SahlError("مستوى فاضي أو مكرر", line)
        seen.add(title)
        out.append(title)
    return out


def validate_actions(value, lo, hi, label, line=None):
    out, titles = [], set()
    for item in _items(value, lo, hi, label, line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            icon = _text(item.get("أيقونة", item.get("icon", "apps")))
        else:
            title, icon = _text(item), "apps"
        if not title or title in titles:
            raise SahlError(
                f"إجراء {label} من غير عنوان أو عنوانه مكرر", line)
        titles.add(title)
        out.append({"عنوان": title, "أيقونة": icon or "apps"})
    return out


def validate_tasks(value, line=None):
    out, titles = [], set()
    for item in _items(value, 1, 30, "قائمة_مهام_زجاجية", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            done = bool(item.get("تم", item.get("done", False)))
            note = _text(item.get("نص", item.get("note", "")))
        else:
            title, done, note = _text(item), False, ""
        if not title or title in titles:
            raise SahlError(
                "مهمة زجاجية من غير عنوان أو عنوانها مكرر", line)
        titles.add(title)
        out.append({"عنوان": title, "تم": done, "نص": note})
    return out


def validate_photos(value, line=None):
    out, titles = [], set()
    for item in _items(value, 1, 24, "شبكة_صور_زجاجية", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            path = _text(item.get("صورة",
                                  item.get("image",
                                           item.get("path", ""))))
        else:
            title, path = _text(item), ""
        if not title or title in titles:
            raise SahlError(
                "صورة شبكة من غير عنوان أو عنوانها مكرر", line)
        titles.add(title)
        out.append({"عنوان": title, "صورة": path})
    return out


def validate_rings(value, line=None):
    out, titles = [], set()
    for item in _items(value, 1, 20, "شريط_قصص_دائري", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            path = _text(item.get("صورة",
                                  item.get("image",
                                           item.get("path", ""))))
            seen = bool(item.get("شوهدت", item.get("seen", False)))
        else:
            title, path, seen = _text(item), "", False
        if not title or title in titles:
            raise SahlError(
                "قصة دائرية من غير عنوان أو عنوانها مكرر", line)
        titles.add(title)
        out.append({"عنوان": title, "صورة": path, "شوهدت": seen})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_أفقية", "horizontal_bars_value", "horizontalBarsValue", 1, 1),
    ("حدث_أفقية", "update_horizontal_bars", "updateHorizontalBars", 2, 2),
    ("قيمة_مجوف", "donut_value", "donutValue", 1, 1),
    ("حدث_مجوف", "update_donut", "updateDonut", 2, 2),
    ("نسبة_شريحة", "donut_percent", "donutPercent", 2, 2),
    ("مجموع_مجوف", "donut_total", "donutTotal", 1, 1),
    ("قيمة_شرارة", "sparkline_value", "sparklineValue", 1, 1),
    ("حدث_شرارة", "update_sparkline", "updateSparkline", 2, 2),
    ("اتجاه_شرارة", "sparkline_trend", "sparklineTrend", 1, 1),
    ("قيمة_مقارنة", "compare_value", "compareValue", 1, 1),
    ("حدث_مقارنة", "update_compare", "updateCompare", 2, 2),
    ("فرق_مقارنة", "compare_delta", "compareDelta", 2, 2),
    ("قيمة_بريد", "email_value", "emailValue", 1, 1),
    ("عين_بريد", "set_email", "setEmail", 2, 2),
    ("هل_بريد_حقل_صحيح", "email_field_valid", "emailFieldValid", 1, 1),
    ("قيمة_رابط", "url_value", "urlValue", 1, 1),
    ("عين_رابط", "set_url", "setUrl", 2, 2),
    ("هل_رابط_حقل_صحيح", "url_field_valid", "urlFieldValid", 1, 1),
    ("قيمة_اختيار_متعدد", "multi_select_value", "multiSelectValue", 1, 1),
    ("بدل_اختيار", "toggle_multi_select", "toggleMultiSelect", 2, 2),
    ("عين_اختيار_متعدد", "set_multi_select", "setMultiSelect", 2, 2),
    ("امسح_اختيار_متعدد", "clear_multi_select", "clearMultiSelect", 1, 1),
    ("قيمة_مستوى", "level_value", "levelValue", 1, 1),
    ("عين_مستوى", "set_level", "setLevel", 2, 2),
    ("رقم_مستوى", "level_index", "levelIndex", 1, 1),
    ("قيمة_ملاحظة", "note_value", "noteValue", 1, 1),
    ("عين_ملاحظة", "set_note", "setNote", 2, 2),
    ("باقي_ملاحظة", "note_remaining", "noteRemaining", 1, 1),
    ("قيمة_ويب_زجاجي", "glass_web_value", "glassWebValue", 1, 1),
    ("افتح_ويب_زجاجي", "open_glass_web", "openGlassWeb", 2, 2),
    ("ارجع_ويب_زجاجي", "back_glass_web", "backGlassWeb", 1, 1),
    ("حدث_ويب_زجاجي", "reload_glass_web", "reloadGlassWeb", 1, 1),
    ("قيمة_شريط_علوي", "glass_top_bar_value", "glassTopBarValue", 1, 1),
    ("عين_عنوان_شريط_علوي", "set_glass_top_title",
     "setGlassTopTitle", 2, 2),
    ("قيمة_ملف_زجاجي", "glass_profile_value", "glassProfileValue", 1, 1),
    ("بدل_متابعة_زجاجية", "toggle_glass_follow",
     "toggleGlassFollow", 1, 1),
    ("حدث_ملف_زجاجي", "update_glass_profile",
     "updateGlassProfile", 3, 3),
    ("قيمة_أزرار_زجاجية", "glass_grid_value", "glassGridValue", 1, 1),
    ("اضغط_زر_زجاجي", "press_glass_grid", "pressGlassGrid", 2, 2),
    ("قيمة_مهام_زجاجية", "glass_tasks_value", "glassTasksValue", 1, 1),
    ("بدل_مهمة_زجاجية", "toggle_glass_task", "toggleGlassTask", 2, 2),
    ("ضف_مهمة_زجاجية", "add_glass_task", "addGlassTask", 2, 2),
    ("تقدم_مهام_زجاجية", "glass_tasks_progress",
     "glassTasksProgress", 1, 1),
    ("قيمة_شبكة_صور", "photo_grid_value", "photoGridValue", 1, 1),
    ("عين_صورة_شبكة", "set_photo_grid", "setPhotoGrid", 2, 2),
    ("صورة_شبكة_حالية", "photo_grid_item", "photoGridItem", 1, 1),
    ("قيمة_قصص_دائرية", "story_rings_value", "storyRingsValue", 1, 1),
    ("افتح_قصة_دائرية", "open_story_ring", "openStoryRing", 2, 2),
    ("عدد_قصص_جديدة", "story_rings_unseen", "storyRingsUnseen", 1, 1),
    ("هل_بريد_صحيح", "is_valid_email", "isValidEmail", 1, 1),
    ("نظف_بريد", "normalize_email", "normalizeEmail", 1, 1),
    ("هل_رابط_صحيح", "is_valid_url", "isValidUrl", 1, 1),
    ("نظف_رابط", "normalize_url", "normalizeUrl", 1, 1),
    ("نسبة_جزء", "part_percent", "partPercent", 2, 2),
    ("اتجاه_قيم", "values_trend", "valuesTrend", 1, 1),
    ("مكونات_أندرويد٤٢", "android42_components",
     "android42Components", 0, 0),
]
WAVE42_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE42_ARITY[_ar] = (_lo, _hi, f"SahlWave42.{_java}")
    WAVE42_ARITY[_en] = (_lo, _hi, f"SahlWave42.{_java}")

_CONTAINER_SPECS = [
    ("رسم_أعمدة_أفقية", "horizontal_bar_chart", "horizontalBarChart"),
    ("رسم_دائري_مجوف", "donut_chart", "donutChart"),
    ("رسم_شرارة", "sparkline_chart", "sparklineChart"),
    ("رسم_مقارنة", "before_after_chart", "beforeAfterChart"),
    ("حقل_بريد", "email_input", "emailInput"),
    ("حقل_رابط", "url_input", "urlInput"),
    ("اختيار_متعدد", "multi_select", "multiSelect"),
    ("منتقي_مستوى", "level_picker", "levelPicker"),
    ("حقل_ملاحظة", "note_input", "noteInput"),
    ("بطاقة_ويب_زجاجية", "glass_web_card", "glassWebCard"),
    ("شريط_علوي_زجاجي", "glass_top_bar", "glassTopBar"),
    ("بطاقة_ملف_زجاجية", "glass_profile_card", "glassProfileCard"),
    ("لوحة_أزرار_زجاجية", "glass_action_grid", "glassActionGrid"),
    ("قائمة_مهام_زجاجية", "glass_task_list", "glassTaskList"),
    ("شبكة_صور_زجاجية", "glass_photo_grid", "glassPhotoGrid"),
    ("شريط_قصص_دائري", "story_ring_rail", "storyRingRail"),
]
WAVE42_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE42_CONTAINER[_ar] = f"SahlWave42.{_java}"
    WAVE42_CONTAINER[_en] = f"SahlWave42.{_java}"
ANDROID42_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave42(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/خيارات/مهام/صور/قصص/روابط."""
    list_checks = {
        "رسم_أعمدة_أفقية": validate_bars,
        "horizontal_bar_chart": validate_bars,
        "رسم_دائري_مجوف": validate_donut, "donut_chart": validate_donut,
        "رسم_شرارة": validate_spark, "sparkline_chart": validate_spark,
        "رسم_مقارنة": validate_compare,
        "before_after_chart": validate_compare,
        "قائمة_مهام_زجاجية": validate_tasks,
        "glass_task_list": validate_tasks,
        "شبكة_صور_زجاجية": validate_photos,
        "glass_photo_grid": validate_photos,
        "شريط_قصص_دائري": validate_rings,
        "story_ring_rail": validate_rings,
        "لوحة_أزرار_زجاجية": lambda v, ln: validate_actions(
            v, 2, 12, "لوحة_أزرار_زجاجية", ln),
        "glass_action_grid": lambda v, ln: validate_actions(
            v, 2, 12, "لوحة_أزرار_زجاجية", ln),
        "شريط_علوي_زجاجي": None,  # العنوان نص، الإجراءات تاني قيمة
    }
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                check = list_checks.get(name)
                if check and args:
                    lit = _literal(args[0])
                    if lit is not _MISSING and lit is not None:
                        try:
                            check(lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("اختيار_متعدد", "multi_select") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if lit is not _MISSING and lit is not None:
                        try:
                            validate_options(lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("بطاقة_ويب_زجاجية", "glass_web_card") \
                        and args:
                    lit = _literal(args[0])
                    if isinstance(lit, str) and lit \
                            and not is_valid_url(lit):
                        errors.append(SahlError(
                            "بطاقة_ويب_زجاجية رابط https بس: "
                            f"«{lit}»", node[3]))
                if name in ("حقل_ملاحظة", "note_input") \
                        and len(args) > 2:
                    maximum = _literal(args[2])
                    if isinstance(maximum, (int, float)) \
                            and not 10 <= maximum <= 2000:
                        errors.append(SahlError(
                            "حقل_ملاحظة الحد الأقصى من 10 لـ2000",
                            node[3]))


def make_wave42_builtins(out=None, call_value=None):
    """مفسر: حالة حقيقية + معاينة نصية؛ رسم/WebView/صور APK بس."""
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
        h = {"__ui42": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__ui42") in kinds:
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

    def index_of(titles, value, line, label):
        if isinstance(value, str) \
                and not value.strip().lstrip("-").isdigit():
            if value not in titles:
                raise SahlError(f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(titles) - 1, int(_num(value))))

    # ---------- رسوم ----------
    def chart(kind, label, validate):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 1, kind, line)
            value = validate(a[0], line)
            show(f"[{label}: {len(value)} عنصر]")
            return handle(kind, value=value, __cb=cb)
        return make

    def chart_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return [dict(x) if isinstance(x, dict) else x
                    for x in h["value"]]
        return fn

    def chart_update(kind, name, validate):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            h["value"] = validate(a[1], line)
            out = [dict(x) if isinstance(x, dict) else x
                   for x in h["value"]]
            fire(h, out, line)
            return out
        return fn

    def b_donut_percent(a, line):
        arity(a, 2, 2, "نسبة_شريحة", line)
        h = as_handle(a[0], ("رسم_دائري_مجوف",), "نسبة_شريحة", line)
        idx = index_of([s["عنوان"] for s in h["value"]], a[1],
                       line, "شريحة")
        total = sum(s["قيمة"] for s in h["value"])
        return part_percent(h["value"][idx]["قيمة"], total)

    def b_donut_total(a, line):
        arity(a, 1, 1, "مجموع_مجوف", line)
        h = as_handle(a[0], ("رسم_دائري_مجوف",), "مجموع_مجوف", line)
        return _norm(sum(s["قيمة"] for s in h["value"]))

    def b_spark_trend(a, line):
        arity(a, 1, 1, "اتجاه_شرارة", line)
        h = as_handle(a[0], ("رسم_شرارة",), "اتجاه_شرارة", line)
        return values_trend(h["value"])

    def b_compare_delta(a, line):
        arity(a, 2, 2, "فرق_مقارنة", line)
        h = as_handle(a[0], ("رسم_مقارنة",), "فرق_مقارنة", line)
        idx = index_of([s["عنوان"] for s in h["value"]], a[1],
                       line, "عنصر مقارنة")
        item = h["value"][idx]
        return _norm(item["بعد"] - item["قبل"])

    # ---------- حقول واختيار ----------
    def text_field(kind, label, normalize):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 2, kind, line)
            value = normalize(a[1]) if len(a) > 1 else ""
            show(f"[{label}: {_text(a[0])}]")
            return handle(kind, title=_text(a[0]), value=value,
                          __cb=cb)
        return make

    def b_email_set(a, line):
        arity(a, 2, 2, "عين_بريد", line)
        h = as_handle(a[0], ("حقل_بريد",), "عين_بريد", line)
        return set_value(h, "value", normalize_email(a[1]), line)

    def b_email_valid(a, line):
        arity(a, 1, 1, "هل_بريد_حقل_صحيح", line)
        h = as_handle(a[0], ("حقل_بريد",), "هل_بريد_حقل_صحيح", line)
        return is_valid_email(h["value"])

    def b_url_set(a, line):
        arity(a, 2, 2, "عين_رابط", line)
        h = as_handle(a[0], ("حقل_رابط",), "عين_رابط", line)
        value = normalize_url(a[1])
        if _text(a[1]).strip() and not value:
            raise SahlError(
                f"عين_رابط رابط مش https صالح «{_text(a[1])}»", line)
        return set_value(h, "value", value, line)

    def b_url_valid(a, line):
        arity(a, 1, 1, "هل_رابط_حقل_صحيح", line)
        h = as_handle(a[0], ("حقل_رابط",), "هل_رابط_حقل_صحيح", line)
        return is_valid_url(h["value"])

    def b_multi(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "اختيار_متعدد", line)
        options = validate_options(a[1], line)
        selected = []
        if len(a) > 2 and a[2] is not None:
            if not isinstance(a[2], (list, tuple)):
                raise SahlError(
                    "اختيار_متعدد المختار الابتدائي قائمة", line)
            for raw in a[2]:
                title = _text(raw)
                if title not in options:
                    raise SahlError(
                        f"خيار مختار مش موجود «{title}»", line)
                if title not in selected:
                    selected.append(title)
        maximum = int(_num(a[3])) if len(a) > 3 else len(options)
        if not 1 <= maximum <= len(options):
            raise SahlError(
                "اختيار_متعدد الحد الأقصى من 1 لعدد الخيارات", line)
        if len(selected) > maximum:
            raise SahlError(
                "اختيار_متعدد المختار أكتر من الحد الأقصى", line)
        show(f"[اختيار متعدد: {_text(a[0])}]")
        return handle("اختيار_متعدد", title=_text(a[0]),
                      options=options, value=selected,
                      maximum=maximum, __cb=cb)

    def multi_set(h, selected, line):
        ordered = [o for o in h["options"] if o in selected]
        if h["value"] != ordered:
            h["value"] = ordered
            fire(h, list(ordered), line)
        return list(h["value"])

    def b_multi_toggle(a, line):
        arity(a, 2, 2, "بدل_اختيار", line)
        h = as_handle(a[0], ("اختيار_متعدد",), "بدل_اختيار", line)
        idx = index_of(h["options"], a[1], line, "خيار")
        title = h["options"][idx]
        if title in h["value"]:
            return multi_set(
                h, [x for x in h["value"] if x != title], line)
        if len(h["value"]) >= h["maximum"]:
            raise SahlError(
                f"اختيار_متعدد وصل لآخره {h['maximum']} خياراً", line)
        return multi_set(h, h["value"] + [title], line)

    def b_multi_set(a, line):
        arity(a, 2, 2, "عين_اختيار_متعدد", line)
        h = as_handle(a[0], ("اختيار_متعدد",),
                      "عين_اختيار_متعدد", line)
        if not isinstance(a[1], (list, tuple)):
            raise SahlError("عين_اختيار_متعدد بياخد قائمة", line)
        selected = []
        for raw in a[1]:
            title = _text(raw)
            if title not in h["options"]:
                raise SahlError(f"خيار مش موجود «{title}»", line)
            if title not in selected:
                selected.append(title)
        if len(selected) > h["maximum"]:
            raise SahlError(
                "عين_اختيار_متعدد أكتر من الحد الأقصى", line)
        return multi_set(h, selected, line)

    def b_multi_clear(a, line):
        arity(a, 1, 1, "امسح_اختيار_متعدد", line)
        h = as_handle(a[0], ("اختيار_متعدد",),
                      "امسح_اختيار_متعدد", line)
        return multi_set(h, [], line)

    def b_level(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "منتقي_مستوى", line)
        levels = validate_levels(a[1] if len(a) > 1 else None, line)
        current = int(_clamp(a[2], 0, len(levels) - 1)) \
            if len(a) > 2 else 0
        show(f"[منتقي مستوى: {_text(a[0])}]")
        return handle("منتقي_مستوى", title=_text(a[0]),
                      levels=levels, index=current,
                      value=levels[current], __cb=cb)

    def b_level_set(a, line):
        arity(a, 2, 2, "عين_مستوى", line)
        h = as_handle(a[0], ("منتقي_مستوى",), "عين_مستوى", line)
        idx = index_of(h["levels"], a[1], line, "مستوى")
        h["index"] = idx
        return set_value(h, "value", h["levels"][idx], line)

    def b_level_index(a, line):
        arity(a, 1, 1, "رقم_مستوى", line)
        return as_handle(a[0], ("منتقي_مستوى",),
                         "رقم_مستوى", line)["index"]

    def b_note(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "حقل_ملاحظة", line)
        maximum = int(_num(a[2])) if len(a) > 2 else 280
        if not 10 <= maximum <= 2000:
            raise SahlError(
                "حقل_ملاحظة الحد الأقصى من 10 لـ2000", line)
        value = _text(a[1])[:maximum] if len(a) > 1 else ""
        show(f"[حقل ملاحظة: {_text(a[0])}]")
        return handle("حقل_ملاحظة", title=_text(a[0]), value=value,
                      maximum=maximum, __cb=cb)

    def b_note_set(a, line):
        arity(a, 2, 2, "عين_ملاحظة", line)
        h = as_handle(a[0], ("حقل_ملاحظة",), "عين_ملاحظة", line)
        return set_value(h, "value",
                         _text(a[1])[:h["maximum"]], line)

    def b_note_remaining(a, line):
        arity(a, 1, 1, "باقي_ملاحظة", line)
        h = as_handle(a[0], ("حقل_ملاحظة",), "باقي_ملاحظة", line)
        return h["maximum"] - len(h["value"])

    # ---------- زجاج وويب ----------
    def b_glass_web(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "بطاقة_ويب_زجاجية", line)
        url = normalize_url(a[0])
        if not url:
            raise SahlError(
                "بطاقة_ويب_زجاجية رابط https بس: "
                f"«{_text(a[0])}»", line)
        height = int(_clamp(a[1], 160, 900)) if len(a) > 1 else 320
        show(f"[بطاقة ويب زجاجية: {url}]")
        return handle("بطاقة_ويب_زجاجية", value=url, height=height,
                      history=[url], reloads=0, __cb=cb)

    def b_glass_web_open(a, line):
        arity(a, 2, 2, "افتح_ويب_زجاجي", line)
        h = as_handle(a[0], ("بطاقة_ويب_زجاجية",),
                      "افتح_ويب_زجاجي", line)
        url = normalize_url(a[1])
        if not url:
            raise SahlError(
                f"افتح_ويب_زجاجي رابط https بس «{_text(a[1])}»",
                line)
        if url != h["value"]:
            h["history"].append(url)
        return set_value(h, "value", url, line)

    def b_glass_web_back(a, line):
        arity(a, 1, 1, "ارجع_ويب_زجاجي", line)
        h = as_handle(a[0], ("بطاقة_ويب_زجاجية",),
                      "ارجع_ويب_زجاجي", line)
        if len(h["history"]) > 1:
            h["history"].pop()
            return set_value(h, "value", h["history"][-1], line)
        return h["value"]

    def b_glass_web_reload(a, line):
        arity(a, 1, 1, "حدث_ويب_زجاجي", line)
        h = as_handle(a[0], ("بطاقة_ويب_زجاجية",),
                      "حدث_ويب_زجاجي", line)
        h["reloads"] += 1
        return h["value"]

    def b_top_bar(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "شريط_علوي_زجاجي", line)
        actions = validate_actions(a[1], 0, 4, "شريط_علوي_زجاجي",
                                   line) if len(a) > 1 \
            and a[1] is not None else []
        show(f"[شريط علوي زجاجي: {_text(a[0])}]")
        return handle("شريط_علوي_زجاجي", value=_text(a[0]),
                      actions=actions, __cb=cb)

    def b_top_title(a, line):
        arity(a, 2, 2, "عين_عنوان_شريط_علوي", line)
        h = as_handle(a[0], ("شريط_علوي_زجاجي",),
                      "عين_عنوان_شريط_علوي", line)
        return set_value(h, "value", _text(a[1]), line)

    def b_profile(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_ملف_زجاجية", line)
        raw_stats = a[3] if len(a) > 3 else []
        stats = []
        if raw_stats:
            seen = set()
            for item in _items(raw_stats, 1, 4, "إحصائيات ملف", line):
                if not isinstance(item, dict):
                    raise SahlError(
                        "إحصائية ملف لازم قاموس {عنوان، قيمة}", line)
                title = _text(item.get("عنوان",
                                       item.get("title", "")))
                if not title or title in seen:
                    raise SahlError(
                        "إحصائية ملف من غير عنوان أو مكررة", line)
                seen.add(title)
                stats.append({
                    "عنوان": title,
                    "قيمة": item.get("قيمة", item.get("value", "")),
                    "أيقونة": _text(item.get(
                        "أيقونة", item.get("icon", "apps"))) or "apps"})
        show(f"[بطاقة ملف زجاجية: {_text(a[0])}]")
        return handle("بطاقة_ملف_زجاجية", name=_text(a[0]),
                      role=_text(a[1]),
                      image=_text(a[2]) if len(a) > 2 else "",
                      stats=stats, following=False, __cb=cb)

    def profile_value(h):
        return {"اسم": h["name"], "وصف": h["role"],
                "صورة": h["image"], "متابعة": h["following"],
                "إحصائيات": [dict(s) for s in h["stats"]]}

    def b_profile_value(a, line):
        arity(a, 1, 1, "قيمة_ملف_زجاجي", line)
        return profile_value(as_handle(
            a[0], ("بطاقة_ملف_زجاجية",), "قيمة_ملف_زجاجي", line))

    def b_profile_follow(a, line):
        arity(a, 1, 1, "بدل_متابعة_زجاجية", line)
        h = as_handle(a[0], ("بطاقة_ملف_زجاجية",),
                      "بدل_متابعة_زجاجية", line)
        h["following"] = not h["following"]
        fire(h, h["following"], line)
        return h["following"]

    def b_profile_update(a, line):
        arity(a, 3, 3, "حدث_ملف_زجاجي", line)
        h = as_handle(a[0], ("بطاقة_ملف_زجاجية",),
                      "حدث_ملف_زجاجي", line)
        h["name"], h["role"] = _text(a[1]), _text(a[2])
        fire(h, profile_value(h), line)
        return profile_value(h)

    def b_grid(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "لوحة_أزرار_زجاجية", line)
        actions = validate_actions(a[0], 2, 12,
                                   "لوحة_أزرار_زجاجية", line)
        show(f"[لوحة أزرار زجاجية: {len(actions)} زر]")
        return handle("لوحة_أزرار_زجاجية", actions=actions,
                      value="", __cb=cb)

    def b_grid_value(a, line):
        arity(a, 1, 1, "قيمة_أزرار_زجاجية", line)
        return as_handle(a[0], ("لوحة_أزرار_زجاجية",),
                         "قيمة_أزرار_زجاجية", line)["value"]

    def b_grid_press(a, line):
        arity(a, 2, 2, "اضغط_زر_زجاجي", line)
        h = as_handle(a[0], ("لوحة_أزرار_زجاجية",),
                      "اضغط_زر_زجاجي", line)
        idx = index_of([x["عنوان"] for x in h["actions"]], a[1],
                       line, "زر زجاجي")
        title = h["actions"][idx]["عنوان"]
        h["value"] = title
        fire(h, title, line)
        return title

    def b_tasks(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "قائمة_مهام_زجاجية", line)
        tasks = validate_tasks(a[0], line)
        show(f"[قائمة مهام زجاجية: {len(tasks)} مهمة]")
        return handle("قائمة_مهام_زجاجية", tasks=tasks, __cb=cb)

    def tasks_out(h):
        return [dict(t) for t in h["tasks"]]

    def b_tasks_value(a, line):
        arity(a, 1, 1, "قيمة_مهام_زجاجية", line)
        return tasks_out(as_handle(
            a[0], ("قائمة_مهام_زجاجية",), "قيمة_مهام_زجاجية", line))

    def b_task_toggle(a, line):
        arity(a, 2, 2, "بدل_مهمة_زجاجية", line)
        h = as_handle(a[0], ("قائمة_مهام_زجاجية",),
                      "بدل_مهمة_زجاجية", line)
        idx = index_of([t["عنوان"] for t in h["tasks"]], a[1],
                       line, "مهمة")
        h["tasks"][idx]["تم"] = not h["tasks"][idx]["تم"]
        fire(h, tasks_out(h), line)
        return tasks_out(h)

    def b_task_add(a, line):
        arity(a, 2, 2, "ضف_مهمة_زجاجية", line)
        h = as_handle(a[0], ("قائمة_مهام_زجاجية",),
                      "ضف_مهمة_زجاجية", line)
        title = _text(a[1]).strip()
        if not title:
            raise SahlError("ضف_مهمة_زجاجية عنوان فاضي", line)
        if any(t["عنوان"] == title for t in h["tasks"]):
            raise SahlError(f"مهمة موجودة أصلاً «{title}»", line)
        if len(h["tasks"]) >= 30:
            raise SahlError(
                "قائمة_مهام_زجاجية آخرها 30 مهمة", line)
        h["tasks"].append({"عنوان": title, "تم": False, "نص": ""})
        fire(h, tasks_out(h), line)
        return tasks_out(h)

    def b_tasks_progress(a, line):
        arity(a, 1, 1, "تقدم_مهام_زجاجية", line)
        h = as_handle(a[0], ("قائمة_مهام_زجاجية",),
                      "تقدم_مهام_زجاجية", line)
        done = sum(1 for t in h["tasks"] if t["تم"])
        return part_percent(done, len(h["tasks"]))

    def b_photos(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "شبكة_صور_زجاجية", line)
        photos = validate_photos(a[0], line)
        current = int(_clamp(a[1], 0, len(photos) - 1)) \
            if len(a) > 1 else 0
        show(f"[شبكة صور زجاجية: {len(photos)} صورة]")
        return handle("شبكة_صور_زجاجية", photos=photos,
                      value=current, __cb=cb)

    def b_photo_set(a, line):
        arity(a, 2, 2, "عين_صورة_شبكة", line)
        h = as_handle(a[0], ("شبكة_صور_زجاجية",),
                      "عين_صورة_شبكة", line)
        idx = index_of([p["عنوان"] for p in h["photos"]], a[1],
                       line, "صورة شبكة")
        return set_value(h, "value", idx, line)

    def b_photo_item(a, line):
        arity(a, 1, 1, "صورة_شبكة_حالية", line)
        h = as_handle(a[0], ("شبكة_صور_زجاجية",),
                      "صورة_شبكة_حالية", line)
        return dict(h["photos"][h["value"]])

    def b_rings(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "شريط_قصص_دائري", line)
        rings = validate_rings(a[0], line)
        show(f"[شريط قصص دائري: {len(rings)} قصة]")
        return handle("شريط_قصص_دائري", rings=rings, value=-1,
                      __cb=cb)

    def b_rings_value(a, line):
        arity(a, 1, 1, "قيمة_قصص_دائرية", line)
        return as_handle(a[0], ("شريط_قصص_دائري",),
                         "قيمة_قصص_دائرية", line)["value"]

    def b_ring_open(a, line):
        arity(a, 2, 2, "افتح_قصة_دائرية", line)
        h = as_handle(a[0], ("شريط_قصص_دائري",),
                      "افتح_قصة_دائرية", line)
        idx = index_of([r["عنوان"] for r in h["rings"]], a[1],
                       line, "قصة دائرية")
        h["rings"][idx]["شوهدت"] = True
        h["value"] = idx
        fire(h, idx, line)
        return idx

    def b_rings_unseen(a, line):
        arity(a, 1, 1, "عدد_قصص_جديدة", line)
        h = as_handle(a[0], ("شريط_قصص_دائري",),
                      "عدد_قصص_جديدة", line)
        return sum(1 for r in h["rings"] if not r["شوهدت"])

    def getter(kind, name, key="value"):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            value = as_handle(a[0], (kind,), name, line)[key]
            return list(value) if isinstance(value, list) else value
        return fn

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    builtins = {
        "رسم_أعمدة_أفقية": chart("رسم_أعمدة_أفقية", "أعمدة أفقية",
                                  validate_bars),
        "horizontal_bar_chart": chart("رسم_أعمدة_أفقية",
                                      "أعمدة أفقية", validate_bars),
        "رسم_دائري_مجوف": chart("رسم_دائري_مجوف", "دائري مجوف",
                                 validate_donut),
        "donut_chart": chart("رسم_دائري_مجوف", "دائري مجوف",
                             validate_donut),
        "رسم_شرارة": chart("رسم_شرارة", "رسم شرارة", validate_spark),
        "sparkline_chart": chart("رسم_شرارة", "رسم شرارة",
                                 validate_spark),
        "رسم_مقارنة": chart("رسم_مقارنة", "رسم مقارنة",
                            validate_compare),
        "before_after_chart": chart("رسم_مقارنة", "رسم مقارنة",
                                    validate_compare),
        "حقل_بريد": text_field("حقل_بريد", "حقل بريد",
                               normalize_email),
        "email_input": text_field("حقل_بريد", "حقل بريد",
                                  normalize_email),
        "حقل_رابط": text_field("حقل_رابط", "حقل رابط",
                               lambda v: normalize_url(v)
                               or _text(v).strip()),
        "url_input": text_field("حقل_رابط", "حقل رابط",
                                lambda v: normalize_url(v)
                                or _text(v).strip()),
        "اختيار_متعدد": b_multi, "multi_select": b_multi,
        "منتقي_مستوى": b_level, "level_picker": b_level,
        "حقل_ملاحظة": b_note, "note_input": b_note,
        "بطاقة_ويب_زجاجية": b_glass_web,
        "glass_web_card": b_glass_web,
        "شريط_علوي_زجاجي": b_top_bar, "glass_top_bar": b_top_bar,
        "بطاقة_ملف_زجاجية": b_profile,
        "glass_profile_card": b_profile,
        "لوحة_أزرار_زجاجية": b_grid, "glass_action_grid": b_grid,
        "قائمة_مهام_زجاجية": b_tasks, "glass_task_list": b_tasks,
        "شبكة_صور_زجاجية": b_photos, "glass_photo_grid": b_photos,
        "شريط_قصص_دائري": b_rings, "story_ring_rail": b_rings,
        "قيمة_أفقية": chart_value("رسم_أعمدة_أفقية", "قيمة_أفقية"),
        "حدث_أفقية": chart_update("رسم_أعمدة_أفقية", "حدث_أفقية",
                                   validate_bars),
        "قيمة_مجوف": chart_value("رسم_دائري_مجوف", "قيمة_مجوف"),
        "حدث_مجوف": chart_update("رسم_دائري_مجوف", "حدث_مجوف",
                                  validate_donut),
        "نسبة_شريحة": b_donut_percent, "مجموع_مجوف": b_donut_total,
        "قيمة_شرارة": chart_value("رسم_شرارة", "قيمة_شرارة"),
        "حدث_شرارة": chart_update("رسم_شرارة", "حدث_شرارة",
                                   validate_spark),
        "اتجاه_شرارة": b_spark_trend,
        "قيمة_مقارنة": chart_value("رسم_مقارنة", "قيمة_مقارنة"),
        "حدث_مقارنة": chart_update("رسم_مقارنة", "حدث_مقارنة",
                                    validate_compare),
        "فرق_مقارنة": b_compare_delta,
        "قيمة_بريد": getter("حقل_بريد", "قيمة_بريد"),
        "عين_بريد": b_email_set, "هل_بريد_حقل_صحيح": b_email_valid,
        "قيمة_رابط": getter("حقل_رابط", "قيمة_رابط"),
        "عين_رابط": b_url_set, "هل_رابط_حقل_صحيح": b_url_valid,
        "قيمة_اختيار_متعدد": getter("اختيار_متعدد",
                                     "قيمة_اختيار_متعدد"),
        "بدل_اختيار": b_multi_toggle,
        "عين_اختيار_متعدد": b_multi_set,
        "امسح_اختيار_متعدد": b_multi_clear,
        "قيمة_مستوى": getter("منتقي_مستوى", "قيمة_مستوى"),
        "عين_مستوى": b_level_set, "رقم_مستوى": b_level_index,
        "قيمة_ملاحظة": getter("حقل_ملاحظة", "قيمة_ملاحظة"),
        "عين_ملاحظة": b_note_set, "باقي_ملاحظة": b_note_remaining,
        "قيمة_ويب_زجاجي": getter("بطاقة_ويب_زجاجية",
                                  "قيمة_ويب_زجاجي"),
        "افتح_ويب_زجاجي": b_glass_web_open,
        "ارجع_ويب_زجاجي": b_glass_web_back,
        "حدث_ويب_زجاجي": b_glass_web_reload,
        "قيمة_شريط_علوي": getter("شريط_علوي_زجاجي",
                                  "قيمة_شريط_علوي"),
        "عين_عنوان_شريط_علوي": b_top_title,
        "قيمة_ملف_زجاجي": b_profile_value,
        "بدل_متابعة_زجاجية": b_profile_follow,
        "حدث_ملف_زجاجي": b_profile_update,
        "قيمة_أزرار_زجاجية": b_grid_value,
        "اضغط_زر_زجاجي": b_grid_press,
        "قيمة_مهام_زجاجية": b_tasks_value,
        "بدل_مهمة_زجاجية": b_task_toggle,
        "ضف_مهمة_زجاجية": b_task_add,
        "تقدم_مهام_زجاجية": b_tasks_progress,
        "قيمة_شبكة_صور": getter("شبكة_صور_زجاجية",
                                 "قيمة_شبكة_صور"),
        "عين_صورة_شبكة": b_photo_set,
        "صورة_شبكة_حالية": b_photo_item,
        "قيمة_قصص_دائرية": b_rings_value,
        "افتح_قصة_دائرية": b_ring_open,
        "عدد_قصص_جديدة": b_rings_unseen,
        "هل_بريد_صحيح": pure(is_valid_email, 1, 1, "هل_بريد_صحيح"),
        "نظف_بريد": pure(normalize_email, 1, 1, "نظف_بريد"),
        "هل_رابط_صحيح": pure(is_valid_url, 1, 1, "هل_رابط_صحيح"),
        "نظف_رابط": pure(normalize_url, 1, 1, "نظف_رابط"),
        "نسبة_جزء": pure(part_percent, 2, 2, "نسبة_جزء"),
        "اتجاه_قيم": pure(values_trend, 1, 1, "اتجاه_قيم"),
        "مكونات_أندرويد٤٢": pure(lambda: list(ANDROID42_COMPONENTS),
                                 0, 0, "مكونات_أندرويد٤٢"),
    }
    # أسماء إنجليزية للدوال غير الحاوية
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins and en not in builtins:
            builtins[en] = builtins[ar]
    return builtins
