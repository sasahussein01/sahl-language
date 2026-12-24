"""موجة 43 — أندرويد وتصميم: رسوم توزيع وصندوق وشلال ووافل،
منتقيات يوم أسبوع ونطاق وقت وعملة وأيقونة، حقلا نسبة ولون
ست عشري، وزجاج أدوات وإشعارات ومنتج وفئات وحدث ومحادثات.
نفس الدلالات في runtime/com/sahl/runtime/SahlWave43.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير بس وبيطبع
سطر معاينة. الرسم واللمس والصور الحقيقية في APK بس.
الإشعارات والمنتج والحدث والمحادثات حالة وردود من بيانات
معطاة، مش خدمة إشعارات ولا متجر ولا حجز ولا مراسلة
حقيقية؛ الزجاج تدرج شفاف بلمعة وحدود، والضبابية الخلفية
الحقيقية في زجاج_سائل (موجة 13) على API 31+.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE43_ARITY", "WAVE43_CONTAINER", "check_wave43",
           "make_wave43_builtins", "histogram_bins", "box_summary",
           "waffle_cells", "normalize_hex", "is_valid_hex",
           "time_minutes", "minutes_time", "currency_symbol",
           "validate_values", "validate_waterfall",
           "validate_waffle", "validate_notifications",
           "validate_categories", "validate_chats",
           "ANDROID43_COMPONENTS", "WEEKDAYS", "CURRENCIES"]

WEEKDAYS = ["السبت", "الأحد", "الاثنين", "الثلاثاء",
            "الأربعاء", "الخميس", "الجمعة"]
CURRENCIES = [("EGP", "جنيه مصري", "ج.م"), ("USD", "دولار", "$"),
              ("EUR", "يورو", "€"), ("SAR", "ريال سعودي", "ر.س"),
              ("AED", "درهم إماراتي", "د.إ"), ("GBP", "جنيه إسترليني", "£"),
              ("KWD", "دينار كويتي", "د.ك")]
DEFAULT_ICONS = ["home", "star", "favorite", "schedule", "apps",
                 "settings", "search", "notifications", "map",
                 "photo_library", "check_circle", "bolt"]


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


def _round1(v):
    return _norm(math.floor(v * 10 + 0.5) / 10)


def _clamp(value, lo, hi):
    lo, hi = _num(lo), _num(hi)
    if lo > hi:
        lo, hi = hi, lo
    return _norm(max(lo, min(hi, _num(value))))


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def histogram_bins(values, bins=6):
    """فئات تكرارية: قائمة {بداية، نهاية، عدد} من الأدنى للأعلى."""
    vals = [_num(v) for v in values] \
        if isinstance(values, (list, tuple)) else []
    if not vals:
        return []
    count = max(1, min(20, int(_num(bins)) or 6))
    lo, hi = min(vals), max(vals)
    if lo == hi:
        return [{"بداية": _norm(lo), "نهاية": _norm(hi),
                 "عدد": len(vals)}]
    width = (hi - lo) / count
    out = []
    for i in range(count):
        start = lo + width * i
        end = lo + width * (i + 1)
        n = sum(1 for v in vals
                if start <= v < end or (i == count - 1 and v == hi))
        out.append({"بداية": _round1(start), "نهاية": _round1(end),
                    "عدد": n})
    return out


def _percentile(sorted_vals, p):
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = p * (len(sorted_vals) - 1)
    base = int(math.floor(pos))
    frac = pos - base
    nxt = min(base + 1, len(sorted_vals) - 1)
    return sorted_vals[base] + frac * (sorted_vals[nxt]
                                       - sorted_vals[base])


def box_summary(values):
    """ملخص صندوق: أدنى/ربع أول/وسيط/ربع ثالث/أعلى/عدد."""
    vals = sorted(_num(v) for v in values) \
        if isinstance(values, (list, tuple)) else []
    if not vals:
        return {"أدنى": 0, "ربع_أول": 0, "وسيط": 0,
                "ربع_ثالث": 0, "أعلى": 0, "عدد": 0}
    return {"أدنى": _norm(vals[0]),
            "ربع_أول": _round1(_percentile(vals, 0.25)),
            "وسيط": _round1(_percentile(vals, 0.5)),
            "ربع_ثالث": _round1(_percentile(vals, 0.75)),
            "أعلى": _norm(vals[-1]), "عدد": len(vals)}


def waffle_cells(values):
    """توزيع 100 خلية بأكبر باقي؛ المجموع دايماً 100."""
    vals = [max(0.0, _num(v)) for v in values] \
        if isinstance(values, (list, tuple)) else []
    total = sum(vals)
    if not vals or total <= 0:
        return [0] * len(vals)
    raw = [v / total * 100 for v in vals]
    cells = [int(math.floor(r)) for r in raw]
    rest = 100 - sum(cells)
    order = sorted(range(len(vals)),
                   key=lambda i: (-(raw[i] - cells[i]), i))
    for i in order[:rest]:
        cells[i] += 1
    return cells


_HEX_RE = re.compile(r"#?[0-9A-Fa-f]{3}([0-9A-Fa-f]{3})?")


def normalize_hex(value):
    """ينضف لوناً ست عشرياً لـ#RRGGBB كبير؛ الغلط = \"\"."""
    text = _text(value).strip()
    if not _HEX_RE.fullmatch(text):
        return ""
    digits = text.lstrip("#").upper()
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return "#" + digits


def is_valid_hex(value):
    return normalize_hex(value) != ""


def time_minutes(value):
    """دقائق من منتصف الليل لوقت HH:MM؛ الغلط = -1."""
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", _text(value).strip())
    if not m:
        return -1
    hours, minutes = int(m.group(1)), int(m.group(2))
    if hours > 23 or minutes > 59:
        return -1
    return hours * 60 + minutes


def minutes_time(value):
    total = int(_num(value)) % 1440
    return f"{total // 60:02d}:{total % 60:02d}"


def currency_symbol(code):
    wanted = _text(code).strip().upper()
    for cur_code, _name, symbol in CURRENCIES:
        if cur_code == wanted:
            return symbol
    return ""


# ---------------- تحقق مدخلات المكونات ----------------
def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def validate_values(value, lo, hi, label, line=None):
    return [_norm(_num(v)) for v in _items(value, lo, hi, label, line)]


def _titled(value, lo, hi, label, line, signed=False):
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
        if not signed and amount < 0:
            raise SahlError(f"قيم {label} ماينفعش تكون سالبة", line)
        titles.add(title)
        out.append({"عنوان": title, "قيمة": _norm(amount)})
    return out


def validate_waterfall(value, line=None):
    out, total = [], 0.0
    for item in _titled(value, 2, 10, "رسم_شلال", line, signed=True):
        total += item["قيمة"]
        out.append({"عنوان": item["عنوان"], "قيمة": item["قيمة"],
                    "تراكمي": _norm(total)})
    return out


def validate_waffle(value, line=None):
    items = _titled(value, 2, 6, "رسم_وافل", line)
    if sum(i["قيمة"] for i in items) <= 0:
        raise SahlError("رسم_وافل مجموع قيمه لازم يكون موجباً", line)
    cells = waffle_cells([i["قيمة"] for i in items])
    return [{"عنوان": i["عنوان"], "قيمة": i["قيمة"], "خلايا": c}
            for i, c in zip(items, cells)]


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


def validate_notifications(value, line=None):
    out, titles = [], set()
    for item in _items(value, 1, 30, "قائمة_إشعارات_زجاجية", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            note = _text(item.get("نص", item.get("note", "")))
            when = _text(item.get("وقت", item.get("time", "")))
            icon = _text(item.get("أيقونة",
                                  item.get("icon", "notifications")))
            read = bool(item.get("مقروء", item.get("read", False)))
        else:
            title, note, when, icon, read = \
                _text(item), "", "", "notifications", False
        if not title or title in titles:
            raise SahlError(
                "إشعار زجاجي من غير عنوان أو عنوانه مكرر", line)
        titles.add(title)
        out.append({"عنوان": title, "نص": note, "وقت": when,
                    "أيقونة": icon or "notifications", "مقروء": read})
    return out


def validate_categories(value, line=None):
    out, titles = [], set()
    for item in _items(value, 2, 12, "شبكة_فئات_زجاجية", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            icon = _text(item.get("أيقونة", item.get("icon", "apps")))
            count = _norm(_num(item.get("عدد",
                                        item.get("count", 0))))
        else:
            title, icon, count = _text(item), "apps", 0
        if not title or title in titles:
            raise SahlError(
                "فئة زجاجية من غير عنوان أو عنوانها مكرر", line)
        if count < 0:
            raise SahlError("عدد الفئة ماينفعش يكون سالباً", line)
        titles.add(title)
        out.append({"عنوان": title, "أيقونة": icon or "apps",
                    "عدد": count})
    return out


def validate_chats(value, line=None):
    out, names = [], set()
    for item in _items(value, 1, 30, "قائمة_محادثات_زجاجية", line):
        if isinstance(item, dict):
            name = _text(item.get("اسم", item.get("name",
                                                   item.get("عنوان", ""))))
            message = _text(item.get("رسالة",
                                     item.get("message", "")))
            when = _text(item.get("وقت", item.get("time", "")))
            unread = int(_num(item.get("غير_مقروء",
                                       item.get("unread", 0))))
            image = _text(item.get("صورة", item.get("image", "")))
        else:
            name, message, when, unread, image = \
                _text(item), "", "", 0, ""
        if not name or name in names:
            raise SahlError(
                "محادثة زجاجية من غير اسم أو اسمها مكرر", line)
        if unread < 0:
            raise SahlError("غير المقروء ماينفعش يكون سالباً", line)
        names.add(name)
        out.append({"اسم": name, "رسالة": message, "وقت": when,
                    "غير_مقروء": unread, "صورة": image})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_توزيع", "histogram_value", "histogramValue", 1, 1),
    ("حدث_توزيع", "update_histogram", "updateHistogram", 2, 3),
    ("أكثر_فئة_تكرار", "histogram_peak", "histogramPeak", 1, 1),
    ("قيمة_صندوق", "box_plot_value", "boxPlotValue", 1, 1),
    ("حدث_صندوق", "update_box_plot", "updateBoxPlot", 2, 2),
    ("مدى_ربيعي", "box_iqr", "boxIqr", 1, 1),
    ("قيمة_شلال", "waterfall_value", "waterfallValue", 1, 1),
    ("حدث_شلال", "update_waterfall", "updateWaterfall", 2, 2),
    ("مجموع_شلال", "waterfall_total", "waterfallTotal", 1, 1),
    ("قيمة_وافل", "waffle_value", "waffleValue", 1, 1),
    ("حدث_وافل", "update_waffle", "updateWaffle", 2, 2),
    ("خلايا_وافل", "waffle_item_cells", "waffleItemCells", 2, 2),
    ("قيمة_يوم_أسبوع", "weekday_value", "weekdayValue", 1, 1),
    ("بدل_يوم_أسبوع", "toggle_weekday", "toggleWeekday", 2, 2),
    ("عين_أيام_أسبوع", "set_weekdays", "setWeekdays", 2, 2),
    ("عدد_أيام_مختارة", "weekday_count", "weekdayCount", 1, 1),
    ("قيمة_نطاق_وقت", "time_range_value", "timeRangeValue", 1, 1),
    ("عين_نطاق_وقت", "set_time_range", "setTimeRange", 3, 3),
    ("مدة_نطاق_وقت", "time_range_minutes", "timeRangeMinutes", 1, 1),
    ("قيمة_عملة_منتقي", "currency_picker_value",
     "currencyPickerValue", 1, 1),
    ("عين_عملة_منتقي", "set_currency_picker",
     "setCurrencyPicker", 2, 2),
    ("رمز_عملة_منتقي", "currency_picker_symbol",
     "currencyPickerSymbol", 1, 1),
    ("قيمة_نسبة_حقل", "percent_input_value", "percentInputValue", 1, 1),
    ("عين_نسبة_حقل", "set_percent_input", "setPercentInput", 2, 2),
    ("نسبة_عشرية_حقل", "percent_input_fraction",
     "percentInputFraction", 1, 1),
    ("قيمة_لون_ست", "hex_color_value", "hexColorValue", 1, 1),
    ("عين_لون_ست", "set_hex_color", "setHexColor", 2, 2),
    ("هل_لون_ست_صحيح", "hex_color_valid", "hexColorValid", 1, 1),
    ("قيمة_أيقونة_منتقي", "icon_picker_value", "iconPickerValue", 1, 1),
    ("عين_أيقونة_منتقي", "set_icon_picker", "setIconPicker", 2, 2),
    ("قيمة_أدوات_زجاجية", "glass_toolbar_value",
     "glassToolbarValue", 1, 1),
    ("اضغط_أداة_زجاجية", "press_glass_toolbar",
     "pressGlassToolbar", 2, 2),
    ("قيمة_إشعارات_زجاجية", "glass_notifications_value",
     "glassNotificationsValue", 1, 1),
    ("علم_إشعار_مقروء", "mark_notification_read",
     "markNotificationRead", 2, 2),
    ("علم_كل_إشعارات_مقروءة", "mark_all_notifications_read",
     "markAllNotificationsRead", 1, 1),
    ("عدد_إشعارات_جديدة", "glass_notifications_unread",
     "glassNotificationsUnread", 1, 1),
    ("قيمة_منتج_زجاجي", "glass_product_value", "glassProductValue", 1, 1),
    ("بدل_مفضلة_منتج", "toggle_product_favorite",
     "toggleProductFavorite", 1, 1),
    ("عين_سعر_منتج", "set_product_price", "setProductPrice", 2, 2),
    ("قيمة_فئات_زجاجية", "glass_category_value",
     "glassCategoryValue", 1, 1),
    ("عين_فئة_زجاجية", "set_glass_category", "setGlassCategory", 2, 2),
    ("قيمة_حدث_زجاجي", "glass_event_value", "glassEventValue", 1, 1),
    ("بدل_حضور_حدث", "toggle_event_attendance",
     "toggleEventAttendance", 1, 1),
    ("قيمة_محادثات_زجاجية", "glass_chats_value", "glassChatsValue", 1, 1),
    ("افتح_محادثة_زجاجية", "open_glass_chat", "openGlassChat", 2, 2),
    ("مجموع_غير_مقروء", "glass_chats_unread", "glassChatsUnread", 1, 1),
    ("فئات_تكرارية", "histogram_bins", "histogramBins", 1, 2),
    ("ملخص_صندوق", "box_summary", "boxSummary", 1, 1),
    ("توزيع_خلايا", "waffle_cells", "waffleCells", 1, 1),
    ("نظف_لون_ست", "normalize_hex", "normalizeHex", 1, 1),
    ("هل_لون_ست", "is_valid_hex", "isValidHex", 1, 1),
    ("دقائق_وقت", "time_minutes", "timeMinutes", 1, 1),
    ("وقت_من_دقائق", "minutes_time", "minutesTime", 1, 1),
    ("رمز_عملة", "currency_symbol", "currencySymbol", 1, 1),
    ("مكونات_أندرويد٤٣", "android43_components",
     "android43Components", 0, 0),
]
WAVE43_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE43_ARITY[_ar] = (_lo, _hi, f"SahlWave43.{_java}")
    WAVE43_ARITY[_en] = (_lo, _hi, f"SahlWave43.{_java}")

_CONTAINER_SPECS = [
    ("رسم_توزيع_تكراري", "histogram_chart", "histogramChart"),
    ("رسم_صندوق_إحصائي", "box_plot", "boxPlot"),
    ("رسم_شلال", "waterfall_chart", "waterfallChart"),
    ("رسم_وافل", "waffle_chart", "waffleChart"),
    ("منتقي_يوم_أسبوع", "weekday_picker", "weekdayPicker"),
    ("منتقي_نطاق_وقت", "time_range_picker", "timeRangePicker"),
    ("منتقي_عملة", "currency_picker", "currencyPicker"),
    ("حقل_نسبة", "percent_input", "percentInput"),
    ("حقل_لون_ست_عشري", "hex_color_input", "hexColorInput"),
    ("منتقي_أيقونة", "icon_picker", "iconPicker"),
    ("شريط_أدوات_زجاجي", "glass_toolbar", "glassToolbar"),
    ("قائمة_إشعارات_زجاجية", "glass_notification_list",
     "glassNotificationList"),
    ("بطاقة_منتج_زجاجية", "glass_product_card", "glassProductCard"),
    ("شبكة_فئات_زجاجية", "glass_category_grid", "glassCategoryGrid"),
    ("بطاقة_حدث_زجاجية", "glass_event_card", "glassEventCard"),
    ("قائمة_محادثات_زجاجية", "glass_chat_list", "glassChatList"),
]
WAVE43_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE43_CONTAINER[_ar] = f"SahlWave43.{_java}"
    WAVE43_CONTAINER[_en] = f"SahlWave43.{_java}"
ANDROID43_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave43(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/إشعارات/فئات/محادثات/أوقات/لون."""
    list_checks = {
        "رسم_شلال": validate_waterfall, "waterfall_chart": validate_waterfall,
        "رسم_وافل": validate_waffle, "waffle_chart": validate_waffle,
        "قائمة_إشعارات_زجاجية": validate_notifications,
        "glass_notification_list": validate_notifications,
        "شبكة_فئات_زجاجية": validate_categories,
        "glass_category_grid": validate_categories,
        "قائمة_محادثات_زجاجية": validate_chats,
        "glass_chat_list": validate_chats,
        "شريط_أدوات_زجاجي": lambda v, ln: validate_actions(
            v, 2, 6, "شريط_أدوات_زجاجي", ln),
        "glass_toolbar": lambda v, ln: validate_actions(
            v, 2, 6, "شريط_أدوات_زجاجي", ln),
        "رسم_توزيع_تكراري": lambda v, ln: validate_values(
            v, 2, 500, "رسم_توزيع_تكراري", ln),
        "histogram_chart": lambda v, ln: validate_values(
            v, 2, 500, "رسم_توزيع_تكراري", ln),
        "رسم_صندوق_إحصائي": lambda v, ln: validate_values(
            v, 4, 500, "رسم_صندوق_إحصائي", ln),
        "box_plot": lambda v, ln: validate_values(
            v, 4, 500, "رسم_صندوق_إحصائي", ln),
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
                if name in ("حقل_لون_ست_عشري", "hex_color_input") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not is_valid_hex(lit):
                        errors.append(SahlError(
                            f"حقل_لون_ست_عشري لون مش صالح «{lit}»",
                            node[3]))
                if name in ("منتقي_نطاق_وقت", "time_range_picker") \
                        and len(args) > 2:
                    start, end = _literal(args[1]), _literal(args[2])
                    if isinstance(start, str) and isinstance(end, str):
                        if time_minutes(start) < 0 \
                                or time_minutes(end) < 0:
                            errors.append(SahlError(
                                "منتقي_نطاق_وقت وقت بصيغة HH:MM",
                                node[3]))
                        elif time_minutes(end) <= time_minutes(start):
                            errors.append(SahlError(
                                "منتقي_نطاق_وقت النهاية لازم بعد البداية",
                                node[3]))
                if name in ("منتقي_عملة", "currency_picker") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not currency_symbol(lit):
                        errors.append(SahlError(
                            f"منتقي_عملة عملة مش معروفة «{lit}»",
                            node[3]))


def make_wave43_builtins(out=None, call_value=None):
    """مفسر: حالة حقيقية + معاينة نصية؛ رسم وصور APK بس."""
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
        h = {"__ui43": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__ui43") in kinds:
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
    def b_histogram(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "رسم_توزيع_تكراري", line)
        values = validate_values(a[0], 2, 500,
                                 "رسم_توزيع_تكراري", line)
        bins = int(_clamp(a[1], 2, 20)) if len(a) > 1 else 6
        show(f"[توزيع تكراري: {len(values)} قيمة]")
        return handle("رسم_توزيع_تكراري", values=values, bins=bins,
                      value=histogram_bins(values, bins), __cb=cb)

    def b_histogram_value(a, line):
        arity(a, 1, 1, "قيمة_توزيع", line)
        h = as_handle(a[0], ("رسم_توزيع_تكراري",), "قيمة_توزيع", line)
        return [dict(x) for x in h["value"]]

    def b_histogram_update(a, line):
        arity(a, 2, 3, "حدث_توزيع", line)
        h = as_handle(a[0], ("رسم_توزيع_تكراري",), "حدث_توزيع", line)
        h["values"] = validate_values(a[1], 2, 500,
                                      "رسم_توزيع_تكراري", line)
        if len(a) > 2:
            h["bins"] = int(_clamp(a[2], 2, 20))
        h["value"] = histogram_bins(h["values"], h["bins"])
        out = [dict(x) for x in h["value"]]
        fire(h, out, line)
        return out

    def b_histogram_peak(a, line):
        arity(a, 1, 1, "أكثر_فئة_تكرار", line)
        h = as_handle(a[0], ("رسم_توزيع_تكراري",),
                      "أكثر_فئة_تكرار", line)
        return dict(max(h["value"], key=lambda x: x["عدد"]))

    def b_box(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "رسم_صندوق_إحصائي", line)
        values = validate_values(a[0], 4, 500,
                                 "رسم_صندوق_إحصائي", line)
        show(f"[صندوق إحصائي: {len(values)} قيمة]")
        return handle("رسم_صندوق_إحصائي", values=values,
                      value=box_summary(values), __cb=cb)

    def b_box_value(a, line):
        arity(a, 1, 1, "قيمة_صندوق", line)
        return dict(as_handle(a[0], ("رسم_صندوق_إحصائي",),
                              "قيمة_صندوق", line)["value"])

    def b_box_update(a, line):
        arity(a, 2, 2, "حدث_صندوق", line)
        h = as_handle(a[0], ("رسم_صندوق_إحصائي",), "حدث_صندوق", line)
        h["values"] = validate_values(a[1], 4, 500,
                                      "رسم_صندوق_إحصائي", line)
        h["value"] = box_summary(h["values"])
        fire(h, dict(h["value"]), line)
        return dict(h["value"])

    def b_box_iqr(a, line):
        arity(a, 1, 1, "مدى_ربيعي", line)
        h = as_handle(a[0], ("رسم_صندوق_إحصائي",), "مدى_ربيعي", line)
        return _round1(h["value"]["ربع_ثالث"]
                       - h["value"]["ربع_أول"])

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
            return [dict(x) for x in h["value"]]
        return fn

    def chart_update(kind, name, validate):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            h["value"] = validate(a[1], line)
            out = [dict(x) for x in h["value"]]
            fire(h, out, line)
            return out
        return fn

    def b_waterfall_total(a, line):
        arity(a, 1, 1, "مجموع_شلال", line)
        h = as_handle(a[0], ("رسم_شلال",), "مجموع_شلال", line)
        return h["value"][-1]["تراكمي"]

    def b_waffle_cells(a, line):
        arity(a, 2, 2, "خلايا_وافل", line)
        h = as_handle(a[0], ("رسم_وافل",), "خلايا_وافل", line)
        idx = index_of([x["عنوان"] for x in h["value"]], a[1],
                       line, "عنصر وافل")
        return h["value"][idx]["خلايا"]

    # ---------- منتقيات وحقول ----------
    def weekday_set(h, selected, line):
        ordered = [d for d in WEEKDAYS if d in selected]
        if h["value"] != ordered:
            h["value"] = ordered
            fire(h, list(ordered), line)
        return list(h["value"])

    def b_weekday(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_يوم_أسبوع", line)
        selected = []
        if len(a) > 1 and a[1] is not None:
            if not isinstance(a[1], (list, tuple)):
                raise SahlError(
                    "منتقي_يوم_أسبوع المختار قائمة أيام", line)
            for raw in a[1]:
                day = _text(raw)
                if day not in WEEKDAYS:
                    raise SahlError(f"يوم مش معروف «{day}»", line)
                if day not in selected:
                    selected.append(day)
        show(f"[منتقي يوم أسبوع: {_text(a[0])}]")
        h = handle("منتقي_يوم_أسبوع", title=_text(a[0]),
                   value=[], __cb=cb)
        h["value"] = [d for d in WEEKDAYS if d in selected]
        return h

    def b_weekday_toggle(a, line):
        arity(a, 2, 2, "بدل_يوم_أسبوع", line)
        h = as_handle(a[0], ("منتقي_يوم_أسبوع",),
                      "بدل_يوم_أسبوع", line)
        day = WEEKDAYS[index_of(WEEKDAYS, a[1], line, "يوم")]
        if day in h["value"]:
            return weekday_set(
                h, [d for d in h["value"] if d != day], line)
        return weekday_set(h, h["value"] + [day], line)

    def b_weekday_set(a, line):
        arity(a, 2, 2, "عين_أيام_أسبوع", line)
        h = as_handle(a[0], ("منتقي_يوم_أسبوع",),
                      "عين_أيام_أسبوع", line)
        if not isinstance(a[1], (list, tuple)):
            raise SahlError("عين_أيام_أسبوع بياخد قائمة", line)
        selected = []
        for raw in a[1]:
            day = _text(raw)
            if day not in WEEKDAYS:
                raise SahlError(f"يوم مش معروف «{day}»", line)
            if day not in selected:
                selected.append(day)
        return weekday_set(h, selected, line)

    def b_weekday_count(a, line):
        arity(a, 1, 1, "عدد_أيام_مختارة", line)
        return len(as_handle(a[0], ("منتقي_يوم_أسبوع",),
                             "عدد_أيام_مختارة", line)["value"])

    def range_value(start, end):
        return {"بداية": minutes_time(start),
                "نهاية": minutes_time(end), "دقائق": end - start}

    def parse_range(start_raw, end_raw, line):
        start, end = time_minutes(start_raw), time_minutes(end_raw)
        if start < 0 or end < 0:
            raise SahlError(
                "منتقي_نطاق_وقت وقت بصيغة HH:MM", line)
        if end <= start:
            raise SahlError(
                "منتقي_نطاق_وقت النهاية لازم بعد البداية", line)
        return start, end

    def b_time_range(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "منتقي_نطاق_وقت", line)
        start, end = parse_range(
            a[1] if len(a) > 1 else "09:00",
            a[2] if len(a) > 2 else "17:00", line)
        show(f"[منتقي نطاق وقت: {_text(a[0])}]")
        return handle("منتقي_نطاق_وقت", title=_text(a[0]),
                      start=start, end=end,
                      value=range_value(start, end), __cb=cb)

    def b_time_range_set(a, line):
        arity(a, 3, 3, "عين_نطاق_وقت", line)
        h = as_handle(a[0], ("منتقي_نطاق_وقت",),
                      "عين_نطاق_وقت", line)
        h["start"], h["end"] = parse_range(a[1], a[2], line)
        value = range_value(h["start"], h["end"])
        if h["value"] != value:
            h["value"] = value
            fire(h, dict(value), line)
        return dict(h["value"])

    def b_currency(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_عملة", line)
        code = _text(a[1]).strip().upper() if len(a) > 1 else "EGP"
        if not currency_symbol(code):
            raise SahlError(f"منتقي_عملة عملة مش معروفة «{code}»",
                            line)
        show(f"[منتقي عملة: {_text(a[0])}]")
        return handle("منتقي_عملة", title=_text(a[0]), value=code,
                      __cb=cb)

    def b_currency_set(a, line):
        arity(a, 2, 2, "عين_عملة_منتقي", line)
        h = as_handle(a[0], ("منتقي_عملة",), "عين_عملة_منتقي", line)
        code = _text(a[1]).strip().upper()
        if not currency_symbol(code):
            raise SahlError(f"عين_عملة_منتقي عملة مش معروفة «{code}»",
                            line)
        return set_value(h, "value", code, line)

    def b_percent(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 4, "حقل_نسبة", line)
        lo = _num(a[2]) if len(a) > 2 else 0
        hi = _num(a[3]) if len(a) > 3 else 100
        if lo > hi:
            lo, hi = hi, lo
        value = _clamp(a[1] if len(a) > 1 else lo, lo, hi)
        show(f"[حقل نسبة: {_text(a[0])}]")
        return handle("حقل_نسبة", title=_text(a[0]), value=value,
                      minimum=_norm(lo), maximum=_norm(hi), __cb=cb)

    def b_percent_set(a, line):
        arity(a, 2, 2, "عين_نسبة_حقل", line)
        h = as_handle(a[0], ("حقل_نسبة",), "عين_نسبة_حقل", line)
        return set_value(
            h, "value",
            _clamp(a[1], h["minimum"], h["maximum"]), line)

    def b_percent_fraction(a, line):
        arity(a, 1, 1, "نسبة_عشرية_حقل", line)
        h = as_handle(a[0], ("حقل_نسبة",), "نسبة_عشرية_حقل", line)
        span = h["maximum"] - h["minimum"]
        if span <= 0:
            return 0
        return _norm(round((h["value"] - h["minimum"]) / span, 4))

    def b_hex(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_لون_ست_عشري", line)
        raw = a[1] if len(a) > 1 else "#256B57"
        value = normalize_hex(raw)
        if not value:
            raise SahlError(
                f"حقل_لون_ست_عشري لون مش صالح «{_text(raw)}»", line)
        show(f"[حقل لون ست عشري: {_text(a[0])}]")
        return handle("حقل_لون_ست_عشري", title=_text(a[0]),
                      value=value, __cb=cb)

    def b_hex_set(a, line):
        arity(a, 2, 2, "عين_لون_ست", line)
        h = as_handle(a[0], ("حقل_لون_ست_عشري",),
                      "عين_لون_ست", line)
        value = normalize_hex(a[1])
        if not value:
            raise SahlError(
                f"عين_لون_ست لون مش صالح «{_text(a[1])}»", line)
        return set_value(h, "value", value, line)

    def b_icon(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "منتقي_أيقونة", line)
        icons = list(DEFAULT_ICONS)
        if len(a) > 1 and a[1] is not None:
            icons, seen = [], set()
            for raw in _items(a[1], 2, 24, "منتقي_أيقونة", line):
                name = _text(raw).strip()
                if not name or name in seen:
                    raise SahlError("أيقونة فاضية أو مكررة", line)
                seen.add(name)
                icons.append(name)
        selected = _text(a[2]) if len(a) > 2 else icons[0]
        if selected not in icons:
            raise SahlError(f"أيقونة مش موجودة «{selected}»", line)
        show(f"[منتقي أيقونة: {_text(a[0])}]")
        return handle("منتقي_أيقونة", title=_text(a[0]),
                      icons=icons, value=selected, __cb=cb)

    def b_icon_set(a, line):
        arity(a, 2, 2, "عين_أيقونة_منتقي", line)
        h = as_handle(a[0], ("منتقي_أيقونة",),
                      "عين_أيقونة_منتقي", line)
        idx = index_of(h["icons"], a[1], line, "أيقونة")
        return set_value(h, "value", h["icons"][idx], line)

    # ---------- زجاج ----------
    def b_toolbar(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "شريط_أدوات_زجاجي", line)
        actions = validate_actions(a[0], 2, 6,
                                   "شريط_أدوات_زجاجي", line)
        show(f"[شريط أدوات زجاجي: {len(actions)} أداة]")
        return handle("شريط_أدوات_زجاجي", actions=actions,
                      value="", __cb=cb)

    def b_toolbar_press(a, line):
        arity(a, 2, 2, "اضغط_أداة_زجاجية", line)
        h = as_handle(a[0], ("شريط_أدوات_زجاجي",),
                      "اضغط_أداة_زجاجية", line)
        idx = index_of([x["عنوان"] for x in h["actions"]], a[1],
                       line, "أداة زجاجية")
        title = h["actions"][idx]["عنوان"]
        h["value"] = title
        fire(h, title, line)
        return title

    def b_notifications(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "قائمة_إشعارات_زجاجية", line)
        items = validate_notifications(a[0], line)
        show(f"[قائمة إشعارات زجاجية: {len(items)} إشعار]")
        return handle("قائمة_إشعارات_زجاجية", items=items, __cb=cb)

    def notifications_out(h):
        return [dict(x) for x in h["items"]]

    def b_notification_read(a, line):
        arity(a, 2, 2, "علم_إشعار_مقروء", line)
        h = as_handle(a[0], ("قائمة_إشعارات_زجاجية",),
                      "علم_إشعار_مقروء", line)
        idx = index_of([x["عنوان"] for x in h["items"]], a[1],
                       line, "إشعار")
        if not h["items"][idx]["مقروء"]:
            h["items"][idx]["مقروء"] = True
            fire(h, notifications_out(h), line)
        return notifications_out(h)

    def b_notifications_all_read(a, line):
        arity(a, 1, 1, "علم_كل_إشعارات_مقروءة", line)
        h = as_handle(a[0], ("قائمة_إشعارات_زجاجية",),
                      "علم_كل_إشعارات_مقروءة", line)
        if any(not x["مقروء"] for x in h["items"]):
            for item in h["items"]:
                item["مقروء"] = True
            fire(h, notifications_out(h), line)
        return notifications_out(h)

    def b_notifications_unread(a, line):
        arity(a, 1, 1, "عدد_إشعارات_جديدة", line)
        h = as_handle(a[0], ("قائمة_إشعارات_زجاجية",),
                      "عدد_إشعارات_جديدة", line)
        return sum(1 for x in h["items"] if not x["مقروء"])

    def b_product(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_منتج_زجاجية", line)
        price = _num(a[1])
        if price < 0:
            raise SahlError("سعر المنتج ماينفعش يكون سالباً", line)
        rating = _clamp(a[3], 0, 5) if len(a) > 3 else 0
        show(f"[بطاقة منتج زجاجية: {_text(a[0])}]")
        return handle("بطاقة_منتج_زجاجية", name=_text(a[0]),
                      price=_norm(price),
                      image=_text(a[2]) if len(a) > 2 else "",
                      rating=rating, favorite=False, __cb=cb)

    def product_value(h):
        return {"اسم": h["name"], "سعر": h["price"],
                "صورة": h["image"], "تقييم": h["rating"],
                "مفضلة": h["favorite"]}

    def b_product_favorite(a, line):
        arity(a, 1, 1, "بدل_مفضلة_منتج", line)
        h = as_handle(a[0], ("بطاقة_منتج_زجاجية",),
                      "بدل_مفضلة_منتج", line)
        h["favorite"] = not h["favorite"]
        fire(h, h["favorite"], line)
        return h["favorite"]

    def b_product_price(a, line):
        arity(a, 2, 2, "عين_سعر_منتج", line)
        h = as_handle(a[0], ("بطاقة_منتج_زجاجية",),
                      "عين_سعر_منتج", line)
        price = _num(a[1])
        if price < 0:
            raise SahlError("سعر المنتج ماينفعش يكون سالباً", line)
        if h["price"] != _norm(price):
            h["price"] = _norm(price)
            fire(h, product_value(h), line)
        return product_value(h)

    def b_categories(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "شبكة_فئات_زجاجية", line)
        categories = validate_categories(a[0], line)
        titles = [c["عنوان"] for c in categories]
        current = titles[index_of(titles, a[1], line, "فئة")] \
            if len(a) > 1 else titles[0]
        show(f"[شبكة فئات زجاجية: {len(categories)} فئة]")
        return handle("شبكة_فئات_زجاجية", categories=categories,
                      value=current, __cb=cb)

    def b_category_set(a, line):
        arity(a, 2, 2, "عين_فئة_زجاجية", line)
        h = as_handle(a[0], ("شبكة_فئات_زجاجية",),
                      "عين_فئة_زجاجية", line)
        titles = [c["عنوان"] for c in h["categories"]]
        return set_value(h, "value",
                         titles[index_of(titles, a[1], line, "فئة")],
                         line)

    def b_event(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_حدث_زجاجية", line)
        attendees = int(_num(a[3])) if len(a) > 3 else 0
        if attendees < 0:
            raise SahlError("عدد الحضور ماينفعش يكون سالباً", line)
        show(f"[بطاقة حدث زجاجية: {_text(a[0])}]")
        return handle("بطاقة_حدث_زجاجية", name=_text(a[0]),
                      date=_text(a[1]), place=_text(a[2]),
                      attendees=attendees, attending=False, __cb=cb)

    def event_value(h):
        return {"اسم": h["name"], "موعد": h["date"],
                "مكان": h["place"], "حضور": h["attendees"],
                "سأحضر": h["attending"]}

    def b_event_toggle(a, line):
        arity(a, 1, 1, "بدل_حضور_حدث", line)
        h = as_handle(a[0], ("بطاقة_حدث_زجاجية",),
                      "بدل_حضور_حدث", line)
        h["attending"] = not h["attending"]
        h["attendees"] += 1 if h["attending"] else -1
        fire(h, h["attending"], line)
        return h["attending"]

    def b_chats(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "قائمة_محادثات_زجاجية", line)
        chats = validate_chats(a[0], line)
        show(f"[قائمة محادثات زجاجية: {len(chats)} محادثة]")
        return handle("قائمة_محادثات_زجاجية", chats=chats,
                      value="", __cb=cb)

    def b_chat_open(a, line):
        arity(a, 2, 2, "افتح_محادثة_زجاجية", line)
        h = as_handle(a[0], ("قائمة_محادثات_زجاجية",),
                      "افتح_محادثة_زجاجية", line)
        idx = index_of([c["اسم"] for c in h["chats"]], a[1],
                       line, "محادثة")
        h["chats"][idx]["غير_مقروء"] = 0
        h["value"] = h["chats"][idx]["اسم"]
        fire(h, h["value"], line)
        return h["value"]

    def b_chats_unread(a, line):
        arity(a, 1, 1, "مجموع_غير_مقروء", line)
        h = as_handle(a[0], ("قائمة_محادثات_زجاجية",),
                      "مجموع_غير_مقروء", line)
        return sum(c["غير_مقروء"] for c in h["chats"])

    def getter(kind, name, key="value"):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            value = as_handle(a[0], (kind,), name, line)[key]
            if isinstance(value, list):
                return list(value)
            if isinstance(value, dict):
                return dict(value)
            return value
        return fn

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    builtins = {
        "رسم_توزيع_تكراري": b_histogram,
        "histogram_chart": b_histogram,
        "رسم_صندوق_إحصائي": b_box, "box_plot": b_box,
        "رسم_شلال": chart("رسم_شلال", "رسم شلال", validate_waterfall),
        "waterfall_chart": chart("رسم_شلال", "رسم شلال",
                                 validate_waterfall),
        "رسم_وافل": chart("رسم_وافل", "رسم وافل", validate_waffle),
        "waffle_chart": chart("رسم_وافل", "رسم وافل", validate_waffle),
        "منتقي_يوم_أسبوع": b_weekday, "weekday_picker": b_weekday,
        "منتقي_نطاق_وقت": b_time_range,
        "time_range_picker": b_time_range,
        "منتقي_عملة": b_currency, "currency_picker": b_currency,
        "حقل_نسبة": b_percent, "percent_input": b_percent,
        "حقل_لون_ست_عشري": b_hex, "hex_color_input": b_hex,
        "منتقي_أيقونة": b_icon, "icon_picker": b_icon,
        "شريط_أدوات_زجاجي": b_toolbar, "glass_toolbar": b_toolbar,
        "قائمة_إشعارات_زجاجية": b_notifications,
        "glass_notification_list": b_notifications,
        "بطاقة_منتج_زجاجية": b_product,
        "glass_product_card": b_product,
        "شبكة_فئات_زجاجية": b_categories,
        "glass_category_grid": b_categories,
        "بطاقة_حدث_زجاجية": b_event, "glass_event_card": b_event,
        "قائمة_محادثات_زجاجية": b_chats,
        "glass_chat_list": b_chats,
        "قيمة_توزيع": b_histogram_value, "حدث_توزيع": b_histogram_update,
        "أكثر_فئة_تكرار": b_histogram_peak,
        "قيمة_صندوق": b_box_value, "حدث_صندوق": b_box_update,
        "مدى_ربيعي": b_box_iqr,
        "قيمة_شلال": chart_value("رسم_شلال", "قيمة_شلال"),
        "حدث_شلال": chart_update("رسم_شلال", "حدث_شلال",
                                 validate_waterfall),
        "مجموع_شلال": b_waterfall_total,
        "قيمة_وافل": chart_value("رسم_وافل", "قيمة_وافل"),
        "حدث_وافل": chart_update("رسم_وافل", "حدث_وافل",
                                 validate_waffle),
        "خلايا_وافل": b_waffle_cells,
        "قيمة_يوم_أسبوع": getter("منتقي_يوم_أسبوع", "قيمة_يوم_أسبوع"),
        "بدل_يوم_أسبوع": b_weekday_toggle,
        "عين_أيام_أسبوع": b_weekday_set,
        "عدد_أيام_مختارة": b_weekday_count,
        "قيمة_نطاق_وقت": getter("منتقي_نطاق_وقت", "قيمة_نطاق_وقت"),
        "عين_نطاق_وقت": b_time_range_set,
        "مدة_نطاق_وقت": lambda a, line: getter(
            "منتقي_نطاق_وقت", "مدة_نطاق_وقت")(a, line)["دقائق"],
        "قيمة_عملة_منتقي": getter("منتقي_عملة", "قيمة_عملة_منتقي"),
        "عين_عملة_منتقي": b_currency_set,
        "رمز_عملة_منتقي": lambda a, line: currency_symbol(
            getter("منتقي_عملة", "رمز_عملة_منتقي")(a, line)),
        "قيمة_نسبة_حقل": getter("حقل_نسبة", "قيمة_نسبة_حقل"),
        "عين_نسبة_حقل": b_percent_set,
        "نسبة_عشرية_حقل": b_percent_fraction,
        "قيمة_لون_ست": getter("حقل_لون_ست_عشري", "قيمة_لون_ست"),
        "عين_لون_ست": b_hex_set,
        "هل_لون_ست_صحيح": lambda a, line: is_valid_hex(
            getter("حقل_لون_ست_عشري", "هل_لون_ست_صحيح")(a, line)),
        "قيمة_أيقونة_منتقي": getter("منتقي_أيقونة",
                                     "قيمة_أيقونة_منتقي"),
        "عين_أيقونة_منتقي": b_icon_set,
        "قيمة_أدوات_زجاجية": getter("شريط_أدوات_زجاجي",
                                     "قيمة_أدوات_زجاجية"),
        "اضغط_أداة_زجاجية": b_toolbar_press,
        "قيمة_إشعارات_زجاجية": lambda a, line: notifications_out(
            as_handle(a[0], ("قائمة_إشعارات_زجاجية",),
                      "قيمة_إشعارات_زجاجية", line)),
        "علم_إشعار_مقروء": b_notification_read,
        "علم_كل_إشعارات_مقروءة": b_notifications_all_read,
        "عدد_إشعارات_جديدة": b_notifications_unread,
        "قيمة_منتج_زجاجي": lambda a, line: product_value(
            as_handle(a[0], ("بطاقة_منتج_زجاجية",),
                      "قيمة_منتج_زجاجي", line)),
        "بدل_مفضلة_منتج": b_product_favorite,
        "عين_سعر_منتج": b_product_price,
        "قيمة_فئات_زجاجية": getter("شبكة_فئات_زجاجية",
                                    "قيمة_فئات_زجاجية"),
        "عين_فئة_زجاجية": b_category_set,
        "قيمة_حدث_زجاجي": lambda a, line: event_value(
            as_handle(a[0], ("بطاقة_حدث_زجاجية",),
                      "قيمة_حدث_زجاجي", line)),
        "بدل_حضور_حدث": b_event_toggle,
        "قيمة_محادثات_زجاجية": getter("قائمة_محادثات_زجاجية",
                                       "قيمة_محادثات_زجاجية"),
        "افتح_محادثة_زجاجية": b_chat_open,
        "مجموع_غير_مقروء": b_chats_unread,
        "فئات_تكرارية": pure(
            lambda v, b=6: histogram_bins(v, b), 1, 2, "فئات_تكرارية"),
        "ملخص_صندوق": pure(box_summary, 1, 1, "ملخص_صندوق"),
        "توزيع_خلايا": pure(waffle_cells, 1, 1, "توزيع_خلايا"),
        "نظف_لون_ست": pure(normalize_hex, 1, 1, "نظف_لون_ست"),
        "هل_لون_ست": pure(is_valid_hex, 1, 1, "هل_لون_ست"),
        "دقائق_وقت": pure(time_minutes, 1, 1, "دقائق_وقت"),
        "وقت_من_دقائق": pure(minutes_time, 1, 1, "وقت_من_دقائق"),
        "رمز_عملة": pure(currency_symbol, 1, 1, "رمز_عملة"),
        "مكونات_أندرويد٤٣": pure(lambda: list(ANDROID43_COMPONENTS),
                                 0, 0, "مكونات_أندرويد٤٣"),
    }
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins and en not in builtins:
            builtins[en] = builtins[ar]
    return builtins
