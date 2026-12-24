"""موجة 37 — أندرويد وتصميم: منتقيات حقيقية ومكونات هادية ونوافذ.

نفس الدلالات في runtime/com/sahl/runtime/SahlWave37.java:
- منتقي تاريخ/وقت بحوارات نظام حقيقية، منتقي لون بعينات، عداد
  وتقدم متحركان، صورة رمزية بحالة، بطاقة قابلة للسحب (حذف/أرشفة)،
  إجراءات سريعة بأيقونات Material، مؤشر نقاط، تنبيه هادي قابل
  للإغلاق، بحث باقتراحات حية، عارض ويب زجاجي بأزرار رجوع/تحديث،
  وشريط إجراء زجاجي وشارة حالة.
- تصميم نقي: مزج/تغميق/تفتيح ألوان، مواصفات تصميم هادية وحركة،
  مقاس متجاوب، تنسيق وقت 12 ساعة — بنفس النتائج في المفسر وJava.
- أندرويد: اهتزاز لمسي بأنماط، حالة/حواف نافذة، ألوان شريطي
  الحالة والتنقل، لوحة مفاتيح، قفل اتجاه، صورة داخل صورة،
  إعدادات إشعارات، وضع ليلي نظام، ومقاييس شاشة.

حدود صادقة: المفسر مابيرسمش ولا بيفتح حوارات نظام — بيحتفظ بحالة
المكون وينادي الرد عند التغيير من عين_*/اسحب_* بس. عارض الويب في
المفسر حالة «غير_متاح» صريحة. الصورة داخل صورة محتاجة دعم الجهاز
وإعلان المانيفست؛ لو مش متاحة بترجع غلط من غير ادعاء.
"""
import datetime
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE37_ARITY", "WAVE37_CONTAINER", "check_wave37",
           "make_wave37_builtins", "mix_color", "shade_color",
           "calm_design_spec", "motion_spec", "responsive_size",
           "format_time12", "valid_date", "valid_time",
           "normalize_status", "normalize_banner_kind",
           "normalize_haptic", "normalize_orientation",
           "DEFAULT_PALETTE", "STATUSES", "BANNER_KINDS"]

_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_TIME = re.compile(r"^(\d{1,2}):(\d{2})$")

DEFAULT_PALETTE = ["#256B57", "#4E8A74", "#8AA899", "#C9A86A",
                   "#7A8BA0", "#A9714B", "#5B7A99", "#3E4A44"]
STATUSES = {"متصل": "#2E7D5B", "مشغول": "#B3543F",
            "بعيد": "#C9A86A", "غير_متاح": "#9A9A94"}
_STATUS_ALIAS = {"online": "متصل", "busy": "مشغول", "away": "بعيد",
                 "offline": "غير_متاح", "متاح": "متصل"}
BANNER_KINDS = {"معلومة": ("info", "#E8EFEA", "#256B57"),
                "نجاح": ("check_circle", "#E3EFE9", "#256B57"),
                "تحذير": ("info", "#F5EEDD", "#8A6D2F"),
                "خطأ": ("info", "#F3E4DF", "#9C4A38")}
_BANNER_ALIAS = {"info": "معلومة", "success": "نجاح",
                 "warning": "تحذير", "error": "خطأ"}
HAPTICS = {"نقرة": 12, "نجاح": 35, "تحذير": 60, "خطأ": 90, "طويل": 160}
_HAPTIC_ALIAS = {"tap": "نقرة", "success": "نجاح", "warning": "تحذير",
                 "error": "خطأ", "long": "طويل"}
ORIENTATIONS = {"عمودي": "portrait", "أفقي": "landscape",
                "حر": "unspecified", "عمودي_عكسي": "reverse_portrait",
                "أفقي_عكسي": "reverse_landscape"}
_ORIENT_ALIAS = {v: k for k, v in ORIENTATIONS.items()}

CALM_SPECS = {
    "فاتح": {"خلفية": "#FBFBF9", "سطح": "#FFFFFF",
             "سطح_عالي": "#F1F1EE", "نص": "#1B1B19",
             "نص_باهت": "#6F6F6A", "أساسي": "#256B57",
             "أساسي_ناعم": "#E3EFE9", "حدود": "#E7E7E2",
             "حواف": 24, "مسافة": 16, "ظل": 2},
    "داكن": {"خلفية": "#141614", "سطح": "#1E211F",
             "سطح_عالي": "#2A2E2B", "نص": "#F2F2EE",
             "نص_باهت": "#A8ABA4", "أساسي": "#7FB8A2",
             "أساسي_ناعم": "#24352E", "حدود": "#333834",
             "حواف": 24, "مسافة": 16, "ظل": 2},
    "رملي": {"خلفية": "#FAF6EF", "سطح": "#FFFFFF",
             "سطح_عالي": "#F1E9DA", "نص": "#26211A",
             "نص_باهت": "#7A7264", "أساسي": "#8A6D3B",
             "أساسي_ناعم": "#F0E6D2", "حدود": "#E6DCC8",
             "حواف": 26, "مسافة": 16, "ظل": 2},
    "بحري": {"خلفية": "#F6F9FA", "سطح": "#FFFFFF",
             "سطح_عالي": "#E8EFF2", "نص": "#182227",
             "نص_باهت": "#63737C", "أساسي": "#2F6178",
             "أساسي_ناعم": "#DFEBF0", "حدود": "#DCE6EA",
             "حواف": 24, "مسافة": 16, "ظل": 2},
}
_CALM_ALIAS = {"light": "فاتح", "dark": "داكن", "sand": "رملي",
               "ocean": "بحري"}
MOTIONS = {
    "ظهور": {"مدة": 240, "تسارع": "تباطؤ", "انزلاق": 12,
             "شفافية_من": 0},
    "انزلاق": {"مدة": 280, "تسارع": "تباطؤ", "انزلاق": 28,
               "شفافية_من": 0},
    "نبض": {"مدة": 180, "تسارع": "مرن", "تكبير": 1.04},
    "ضغط": {"مدة": 120, "تسارع": "تباطؤ", "تكبير": 0.97},
    "عداد": {"مدة": 700, "تسارع": "تباطؤ"},
    "تقدم": {"مدة": 600, "تسارع": "تباطؤ"},
}
_MOTION_ALIAS = {"fade": "ظهور", "slide": "انزلاق", "pulse": "نبض",
                 "press": "ضغط", "counter": "عداد",
                 "progress": "تقدم"}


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


def parse_color(value, name="لون", line=None):
    raw = _text(value).strip().upper()
    if not _HEX.match(raw):
        raise SahlError(f"«{name}» لون #RRGGBB، جاله {value!r}", line)
    return raw


def mix_color(a, b, ratio=0.5, line=None):
    ca, cb = parse_color(a, line=line), parse_color(b, line=line)
    r = max(0.0, min(1.0, _num(ratio)))
    out = []
    for i in (1, 3, 5):
        va, vb = int(ca[i:i + 2], 16), int(cb[i:i + 2], 16)
        import math
        out.append(int(math.floor(va + (vb - va) * r + 0.5)))
    return "#%02X%02X%02X" % tuple(out)


def shade_color(color, amount, darken=True, line=None):
    target = "#000000" if darken else "#FFFFFF"
    return mix_color(color, target,
                     max(0.0, min(1.0, _num(amount))), line)


def calm_design_spec(name="فاتح", line=None):
    key = _CALM_ALIAS.get(_text(name).strip(), _text(name).strip())
    if key not in CALM_SPECS:
        raise SahlError(
            f"مواصفة تصميم مش معروفة «{name}» — المتاح: فاتح، داكن، "
            "رملي، بحري", line)
    out = dict(CALM_SPECS[key])
    out["اسم"] = key
    out["زجاج"] = {"شفافية": 0.55, "ضبابية": 18, "حواف": 28,
                   "لمعة": 0.35}
    return out


def motion_spec(name="ظهور", line=None):
    key = _MOTION_ALIAS.get(_text(name).strip(), _text(name).strip())
    if key not in MOTIONS:
        raise SahlError(
            f"حركة مش معروفة «{name}» — المتاح: ظهور، انزلاق، نبض، "
            "ضغط، عداد، تقدم", line)
    out = dict(MOTIONS[key])
    out["اسم"] = key
    return out


def responsive_size(value, width_dp=400, line=None):
    """مقاس بيكبر/يصغر بهدوء مع عرض الشاشة (320..840dp، سقف ±25%)."""
    v, w = _num(value), _num(width_dp)
    factor = max(0.85, min(1.25, 0.85 + (w - 320) / 520 * 0.4)) \
        if w > 320 else 0.85
    import math
    return _norm(math.floor(v * factor * 10 + 0.5) / 10)


def valid_date(value):
    m = _DATE.match(_text(value).strip())
    if not m:
        return False
    try:
        datetime.date(int(m.group(1)), int(m.group(2)),
                      int(m.group(3)))
        return True
    except ValueError:
        return False


def valid_time(value):
    m = _TIME.match(_text(value).strip())
    return bool(m) and int(m.group(1)) <= 23 and int(m.group(2)) <= 59


def normalize_date(value, line=None):
    raw = _text(value).strip()
    if not valid_date(raw):
        raise SahlError(
            f"تاريخ مش سليم «{value}» — الصيغة YYYY-MM-DD زي "
            "\"2026-12-24\"", line)
    return raw


def normalize_time(value, line=None):
    raw = _text(value).strip()
    if not valid_time(raw):
        raise SahlError(
            f"وقت مش سليم «{value}» — الصيغة HH:MM زي \"09:30\"", line)
    h, m = raw.split(":")
    return "%02d:%02d" % (int(h), int(m))


def format_time12(value, line=None):
    t = normalize_time(value, line)
    h, m = int(t[:2]), t[3:]
    suffix = "ص" if h < 12 else "م"
    h12 = h % 12 or 12
    return f"{h12}:{m} {suffix}"


def normalize_status(value, line=None):
    key = _STATUS_ALIAS.get(_text(value).strip(), _text(value).strip())
    if key not in STATUSES:
        raise SahlError(
            f"حالة مش معروفة «{value}» — المتاح: متصل، مشغول، بعيد، "
            "غير_متاح", line)
    return key


def normalize_banner_kind(value, line=None):
    key = _BANNER_ALIAS.get(_text(value).strip(), _text(value).strip())
    if key not in BANNER_KINDS:
        raise SahlError(
            f"نوع تنبيه مش معروف «{value}» — المتاح: معلومة، نجاح، "
            "تحذير، خطأ", line)
    return key


def normalize_haptic(value, line=None):
    key = _HAPTIC_ALIAS.get(_text(value).strip(), _text(value).strip())
    if key not in HAPTICS:
        raise SahlError(
            f"اهتزاز لمسي مش معروف «{value}» — المتاح: نقرة، نجاح، "
            "تحذير، خطأ، طويل", line)
    return key


def normalize_orientation(value, line=None):
    key = _ORIENT_ALIAS.get(_text(value).strip(), _text(value).strip())
    if key not in ORIENTATIONS:
        raise SahlError(
            f"اتجاه شاشة مش معروف «{value}» — المتاح: عمودي، أفقي، "
            "حر، عمودي_عكسي، أفقي_عكسي", line)
    return key


def validate_palette(value, line=None):
    if not isinstance(value, (list, tuple)) or not 2 <= len(value) <= 12:
        raise SahlError(
            "لوحة الألوان قائمة من لونين لـ12 لون #RRGGBB", line)
    return [parse_color(c, "لون لوحة", line) for c in value]


def validate_quick_items(value, line=None):
    if not isinstance(value, (list, tuple)) or not 1 <= len(value) <= 8:
        raise SahlError(
            "إجراءات_سريعة بتاخد قائمة من 1 لـ8 عناصر: "
            "[{\"عنوان\": \"جديد\"، \"أيقونة\": \"add\"}]", line)
    out = []
    for item in value:
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            icon = _text(item.get("أيقونة", item.get("icon", "apps")))
        else:
            title, icon = _text(item), "apps"
        if not title:
            raise SahlError("عنصر إجراء سريع من غير عنوان", line)
        out.append({"عنوان": title, "أيقونة": icon or "apps"})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_تاريخ", "date_value", "dateValue", 1, 1),
    ("عين_تاريخ", "set_date", "setDate", 2, 2),
    ("قيمة_وقت", "time_value", "timeValue", 1, 1),
    ("عين_وقت", "set_time", "setTime", 2, 2),
    ("قيمة_لون", "color_value", "colorValue", 1, 1),
    ("عين_لون", "set_color", "setColor", 2, 2),
    ("قيمة_عداد_متحرك", "counter_value", "counterValue", 1, 1),
    ("عين_عداد_متحرك", "set_counter", "setCounter", 2, 2),
    ("حالة_صورة_رمزية", "avatar_status_value", "avatarStatusValue", 1, 1),
    ("عين_حالة_رمزية", "set_avatar_status", "setAvatarStatus", 2, 2),
    ("اسحب_بطاقة", "swipe_card_action", "swipeCardAction", 2, 2),
    ("حالة_سحب", "swipe_state", "swipeState", 1, 1),
    ("قيمة_نقاط", "dots_value", "dotsValue", 1, 1),
    ("عين_نقاط", "set_dots", "setDots", 2, 2),
    ("قيمة_تقدم_متحرك", "animated_progress_value",
     "animatedProgressValue", 1, 1),
    ("عين_تقدم_متحرك", "set_animated_progress", "setAnimatedProgress",
     2, 2),
    ("حالة_تنبيه_هادي", "banner_state", "bannerState", 1, 1),
    ("اغلق_تنبيه_هادي", "dismiss_banner", "dismissBanner", 1, 1),
    ("قيمة_بحث_اقتراحات", "suggest_value", "suggestValue", 1, 1),
    ("عين_بحث_اقتراحات", "set_suggest", "setSuggest", 2, 2),
    ("حالة_عارض_زجاجي", "glass_web_state", "glassWebState", 1, 1),
    ("حدث_عارض_زجاجي", "reload_glass_web", "reloadGlassWeb", 1, 1),
    ("رجوع_عارض_زجاجي", "back_glass_web", "backGlassWeb", 1, 1),
    ("عين_شارة_حالة", "set_status_badge", "setStatusBadge", 2, 3),
    ("مزيج_لون", "mix_color", "mixColor", 2, 3),
    ("غمق_لون", "darken_color", "darkenColor", 1, 2),
    ("فتح_لون", "lighten_color", "lightenColor", 1, 2),
    ("مواصفة_تصميم_هادي", "calm_design_spec", "calmDesignSpec", 0, 1),
    ("مواصفة_حركة", "motion_spec", "motionSpec", 0, 1),
    ("مقاس_متجاوب", "responsive_size", "responsiveSize", 1, 2),
    ("صحة_تاريخ", "valid_date", "validDate", 1, 1),
    ("صحة_وقت", "valid_time", "validTime", 1, 1),
    ("وقت_١٢", "time12", "time12", 1, 1),
    ("اهتزاز_لمسي", "haptic", "haptic", 0, 1),
    ("حالة_نافذة", "window_state", "windowState", 0, 0),
    ("حواف_نافذة", "window_insets", "windowInsets", 0, 0),
    ("عين_لون_شريط_الحالة", "set_status_bar_color",
     "setStatusBarColor", 1, 2),
    ("عين_لون_شريط_التنقل", "set_nav_bar_color", "setNavBarColor", 1, 2),
    ("لوحة_مفاتيح_ظاهرة", "keyboard_visible", "keyboardVisible", 0, 0),
    ("اخفي_لوحة_مفاتيح", "hide_keyboard", "hideKeyboard", 0, 0),
    ("اظهر_لوحة_مفاتيح", "show_keyboard", "showKeyboard", 0, 1),
    ("قفل_اتجاه_شاشة", "lock_orientation", "lockOrientation", 1, 1),
    ("اتجاه_شاشة_حالي", "current_orientation", "currentOrientation",
     0, 0),
    ("صورة_داخل_صورة_متاحة", "pip_available", "pipAvailable", 0, 0),
    ("ادخل_صورة_داخل_صورة", "enter_pip", "enterPip", 0, 0),
    ("افتح_اعدادات_اشعارات", "open_notification_settings",
     "openNotificationSettings", 0, 0),
    ("وضع_ليلي_نظام", "system_dark_mode", "systemDarkMode", 0, 0),
    ("مقاييس_شاشة", "display_metrics", "displayMetrics", 0, 0),
    ("اضغط_إجراء_سريع", "press_quick_action", "pressQuickAction", 2, 2),
    ("اضغط_شريط_إجراء", "press_action_bar", "pressActionBar", 1, 1),
    ("مكونات_تصميم٣٧", "design37_components", "design37Components",
     0, 0),
]
WAVE37_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE37_ARITY[_ar] = (_lo, _hi, f"SahlWave37.{_java}")
    WAVE37_ARITY[_en] = (_lo, _hi, f"SahlWave37.{_java}")

_CONTAINER_SPECS = [
    ("منتقي_تاريخ", "date_picker", "datePicker"),
    ("منتقي_وقت", "time_picker", "timePicker"),
    ("منتقي_لون", "color_picker", "colorPicker"),
    ("عداد_متحرك", "animated_counter", "animatedCounter"),
    ("صورة_رمزية_حالة", "avatar_status", "avatarStatus"),
    ("شريط_إجراء_زجاجي", "glass_action_bar", "glassActionBar"),
    ("بطاقة_قابلة_للسحب", "swipe_card", "swipeCard"),
    ("إجراءات_سريعة", "quick_actions", "quickActions"),
    ("مؤشر_نقاط", "page_dots", "pageDots"),
    ("تقدم_متحرك", "animated_progress", "animatedProgress"),
    ("تنبيه_هادي", "calm_banner", "calmBanner"),
    ("بحث_اقتراحات", "suggest_search", "suggestSearch"),
    ("عارض_ويب_زجاجي", "glass_webview", "glassWebview"),
    ("شارة_حالة", "status_badge", "statusBadge"),
]
WAVE37_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE37_CONTAINER[_ar] = f"SahlWave37.{_java}"
    WAVE37_CONTAINER[_en] = f"SahlWave37.{_java}"
DESIGN37_COMPONENTS = sorted({k for k in WAVE37_CONTAINER
                              if not k.isascii()})


def _literal(node):
    kind = node[0]
    if kind in ("num", "str", "bool"):
        return node[1]
    if kind == "null":
        return None
    if kind == "list":
        vals = [_literal(i) for i in node[1]]
        return None if any(v is _MISSING for v in vals) else vals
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


class _Missing:
    pass


_MISSING = _Missing()


def check_wave37(stmts, errors):
    """فحص دلالي للحرفيات: تواريخ/أوقات/ألوان/حالات/أنواع معروفة."""
    checks = {
        "منتقي_تاريخ": (1, lambda v, ln: normalize_date(v, ln)),
        "عين_تاريخ": (1, lambda v, ln: normalize_date(v, ln)),
        "منتقي_وقت": (1, lambda v, ln: normalize_time(v, ln)),
        "عين_وقت": (1, lambda v, ln: normalize_time(v, ln)),
        "وقت_١٢": (0, lambda v, ln: normalize_time(v, ln)),
        "منتقي_لون": (1, lambda v, ln: parse_color(v, line=ln)),
        "عين_لون": (1, lambda v, ln: parse_color(v, line=ln)),
        "مزيج_لون": (0, lambda v, ln: parse_color(v, line=ln)),
        "صورة_رمزية_حالة": (1, lambda v, ln: normalize_status(v, ln)),
        "تنبيه_هادي": (0, lambda v, ln: normalize_banner_kind(v, ln)),
        "شارة_حالة": (1, lambda v, ln: normalize_banner_kind(v, ln)),
        "اهتزاز_لمسي": (0, lambda v, ln: normalize_haptic(v, ln)),
        "قفل_اتجاه_شاشة": (0, lambda v, ln: normalize_orientation(v, ln)),
        "مواصفة_تصميم_هادي": (0, lambda v, ln: calm_design_spec(v, ln)),
        "مواصفة_حركة": (0, lambda v, ln: motion_spec(v, ln)),
    }
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                spec = checks.get(name)
                if spec and len(args) > spec[0] \
                        and args[spec[0]][0] == "str":
                    try:
                        spec[1](args[spec[0]][1], node[3])
                    except SahlError as exc:
                        errors.append(exc)
                if name in ("إجراءات_سريعة", "quick_actions") and args:
                    lit = _literal(args[0])
                    if lit is not _MISSING and lit is not None:
                        try:
                            validate_quick_items(lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)


def make_wave37_builtins(out=None, call_value=None):
    """مفسر: حالة مكونات حقيقية + معاينة نصية؛ أندرويد صريح غير متاح."""
    state = {"orientation": "حر", "keyboard": False,
             "status_bar": "", "nav_bar": ""}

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
        h = {"__ui37": _kind}
        h.update(kw)
        return h

    def as_handle(v, kind, name, line):
        if isinstance(v, dict) and v.get("__ui37") == kind:
            return v
        raise SahlError(
            f"«{name}» محتاجة مكون {kind} من دالة إنشائه", line)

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

    # ---------- مكونات ----------
    def b_date(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_تاريخ", line)
        value = normalize_date(a[1], line) if len(a) > 1 \
            else datetime.date.today().isoformat()
        show(f"[منتقي تاريخ: {_text(a[0])} = {value}]")
        return handle("منتقي_تاريخ", label=_text(a[0]), value=value,
                      __cb=cb)

    def b_time(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_وقت", line)
        value = normalize_time(a[1], line) if len(a) > 1 else "09:00"
        show(f"[منتقي وقت: {_text(a[0])} = {value}]")
        return handle("منتقي_وقت", label=_text(a[0]), value=value,
                      __cb=cb)

    def b_color(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "منتقي_لون", line)
        value, palette = DEFAULT_PALETTE[0], list(DEFAULT_PALETTE)
        for arg in a[1:]:
            if isinstance(arg, (list, tuple)):
                palette = validate_palette(arg, line)
            else:
                value = parse_color(arg, line=line)
        show(f"[منتقي لون: {_text(a[0])} = {value}]")
        return handle("منتقي_لون", label=_text(a[0]), value=value,
                      palette=palette, __cb=cb)

    def b_counter(a, line):
        arity(a, 2, 3, "عداد_متحرك", line)
        show(f"[عداد: {_text(a[0])} = {_text(a[1])}]")
        return handle("عداد_متحرك", label=_text(a[0]),
                      value=_norm(_num(a[1])),
                      suffix=_text(a[2]) if len(a) > 2 else "")

    def b_avatar(a, line):
        arity(a, 1, 3, "صورة_رمزية_حالة", line)
        status = normalize_status(a[1], line) if len(a) > 1 else "متصل"
        show(f"[صورة رمزية: {_text(a[0])} ({status})]")
        return handle("صورة_رمزية_حالة", name=_text(a[0]),
                      status=status,
                      size=_norm(_num(a[2])) if len(a) > 2 else 52)

    def b_action_bar(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "شريط_إجراء_زجاجي", line)
        show(f"[شريط إجراء: {_text(a[0])} — {_text(a[1])}]")
        return handle("شريط_إجراء_زجاجي", title=_text(a[0]),
                      button=_text(a[1]), __cb=cb)

    def b_swipe(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "بطاقة_قابلة_للسحب", line)
        show(f"[بطاقة سحب: {_text(a[0])}]")
        return handle("بطاقة_قابلة_للسحب", title=_text(a[0]),
                      body=_text(a[1]), state="ظاهرة", __cb=cb)

    def b_quick(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "إجراءات_سريعة", line)
        items = validate_quick_items(a[0], line)
        show("[إجراءات سريعة: "
             + "، ".join(i["عنوان"] for i in items) + "]")
        return handle("إجراءات_سريعة", items=items, __cb=cb)

    def b_dots(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "مؤشر_نقاط", line)
        count = int(_num(a[0]))
        if not 1 <= count <= 12:
            raise SahlError("مؤشر_نقاط عدد النقاط من 1 لـ12", line)
        current = int(_num(a[1])) if len(a) > 1 else 0
        current = max(0, min(count - 1, current))
        show(f"[نقاط: {current + 1}/{count}]")
        return handle("مؤشر_نقاط", count=count, value=current, __cb=cb)

    def b_progress(a, line):
        arity(a, 2, 2, "تقدم_متحرك", line)
        value = max(0, min(100, _num(a[1])))
        show(f"[تقدم: {_text(a[0])} {_norm(value)}%]")
        return handle("تقدم_متحرك", label=_text(a[0]),
                      value=_norm(value))

    def b_banner(a, line):
        arity(a, 2, 3, "تنبيه_هادي", line)
        kind = normalize_banner_kind(a[0], line)
        show(f"[تنبيه {kind}: {_text(a[1])}]")
        return handle("تنبيه_هادي", kind=kind, title=_text(a[1]),
                      body=_text(a[2]) if len(a) > 2 else "",
                      dismissed=False)

    def b_suggest(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "بحث_اقتراحات", line)
        if not isinstance(a[1], (list, tuple)):
            raise SahlError(
                "بحث_اقتراحات بتاخد تلميح وقائمة اقتراحات", line)
        suggestions = [_text(s) for s in a[1]]
        show(f"[بحث اقتراحات: {_text(a[0])}]")
        return handle("بحث_اقتراحات", hint=_text(a[0]),
                      suggestions=suggestions, value="", __cb=cb)

    def b_glass_web(a, line):
        arity(a, 1, 2, "عارض_ويب_زجاجي", line)
        url = _text(a[0]).strip()
        if not url.startswith("https://"):
            raise SahlError(
                "عارض_ويب_زجاجي بياخد رابط https بس", line)
        show(f"[عارض ويب زجاجي: {url}]")
        return handle("عارض_ويب_زجاجي", url=url,
                      height=_norm(_num(a[1])) if len(a) > 1 else 320)

    def b_badge(a, line):
        arity(a, 1, 2, "شارة_حالة", line)
        kind = normalize_banner_kind(a[1], line) if len(a) > 1 \
            else "معلومة"
        show(f"[شارة: {_text(a[0])}]")
        return handle("شارة_حالة", text=_text(a[0]), kind=kind)

    def getter(kind, key, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return as_handle(a[0], kind, name, line)[key]
        return fn

    def setter(kind, key, name, convert):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], kind, name, line)
            return set_value(h, key, convert(a[1], line), line)
        return fn

    def b_swipe_action(a, line):
        arity(a, 2, 2, "اسحب_بطاقة", line)
        h = as_handle(a[0], "بطاقة_قابلة_للسحب", "اسحب_بطاقة", line)
        action = _text(a[1]).strip()
        action = {"حذف": "حذف", "delete": "حذف",
                  "أرشفة": "أرشفة", "archive": "أرشفة"}.get(action)
        if action is None:
            raise SahlError(
                "اسحب_بطاقة الاتجاه حذف أو أرشفة", line)
        h["state"] = action
        fire(h, action, line)
        return action

    def b_banner_state(a, line):
        arity(a, 1, 1, "حالة_تنبيه_هادي", line)
        h = as_handle(a[0], "تنبيه_هادي", "حالة_تنبيه_هادي", line)
        return {"نوع": h["kind"], "عنوان": h["title"],
                "مغلق": h["dismissed"]}

    def b_dismiss(a, line):
        arity(a, 1, 1, "اغلق_تنبيه_هادي", line)
        h = as_handle(a[0], "تنبيه_هادي", "اغلق_تنبيه_هادي", line)
        h["dismissed"] = True
        return True

    def b_web_state(a, line):
        arity(a, 1, 1, "حالة_عارض_زجاجي", line)
        h = as_handle(a[0], "عارض_ويب_زجاجي", "حالة_عارض_زجاجي", line)
        return {"رابط": h["url"], "حالة": "غير_متاح_مفسر",
                "يقدر_يرجع": False}

    def b_web_noop(name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            as_handle(a[0], "عارض_ويب_زجاجي", name, line)
            return False
        return fn

    def b_set_badge(a, line):
        arity(a, 2, 3, "عين_شارة_حالة", line)
        h = as_handle(a[0], "شارة_حالة", "عين_شارة_حالة", line)
        h["text"] = _text(a[1])
        if len(a) > 2:
            h["kind"] = normalize_banner_kind(a[2], line)
        return h["text"]

    # ---------- نقي وأندرويد ----------
    def b_haptic(a, line):
        arity(a, 0, 1, "اهتزاز_لمسي", line)
        kind = normalize_haptic(a[0], line) if a else "نقرة"
        return {"نوع": kind, "مدة_ملي": HAPTICS[kind],
                "منفذ": False, "سبب": "المفسر مفيهوش جهاز"}

    def b_window_state(a, line):
        arity(a, 0, 0, "حالة_نافذة", line)
        return {"متاح": False, "اتجاه": state["orientation"],
                "لوحة_مفاتيح": state["keyboard"],
                "لون_شريط_الحالة": state["status_bar"],
                "لون_شريط_التنقل": state["nav_bar"]}

    def b_insets(a, line):
        arity(a, 0, 0, "حواف_نافذة", line)
        return {"مدعوم": False, "أعلى": 0, "أسفل": 0,
                "بداية": 0, "نهاية": 0}

    def bar_setter(key, name):
        def fn(a, line):
            arity(a, 1, 2, name, line)
            state[key] = parse_color(a[0], line=line)
            return state[key]
        return fn

    def b_lock(a, line):
        arity(a, 1, 1, "قفل_اتجاه_شاشة", line)
        state["orientation"] = normalize_orientation(a[0], line)
        return state["orientation"]

    def b_press_quick(a, line):
        arity(a, 2, 2, "اضغط_إجراء_سريع", line)
        h = as_handle(a[0], "إجراءات_سريعة", "اضغط_إجراء_سريع", line)
        title = _text(a[1])
        if title not in [i["عنوان"] for i in h["items"]]:
            raise SahlError(f"إجراء سريع مش موجود «{title}»", line)
        fire(h, title, line)
        return title

    def b_press_bar(a, line):
        arity(a, 1, 1, "اضغط_شريط_إجراء", line)
        h = as_handle(a[0], "شريط_إجراء_زجاجي", "اضغط_شريط_إجراء", line)
        fire(h, h["button"], line)
        return h["button"]

    builtins = {
        "منتقي_تاريخ": b_date, "date_picker": b_date,
        "منتقي_وقت": b_time, "time_picker": b_time,
        "منتقي_لون": b_color, "color_picker": b_color,
        "عداد_متحرك": b_counter, "animated_counter": b_counter,
        "صورة_رمزية_حالة": b_avatar, "avatar_status": b_avatar,
        "شريط_إجراء_زجاجي": b_action_bar,
        "glass_action_bar": b_action_bar,
        "بطاقة_قابلة_للسحب": b_swipe, "swipe_card": b_swipe,
        "إجراءات_سريعة": b_quick, "quick_actions": b_quick,
        "مؤشر_نقاط": b_dots, "page_dots": b_dots,
        "تقدم_متحرك": b_progress, "animated_progress": b_progress,
        "تنبيه_هادي": b_banner, "calm_banner": b_banner,
        "بحث_اقتراحات": b_suggest, "suggest_search": b_suggest,
        "عارض_ويب_زجاجي": b_glass_web, "glass_webview": b_glass_web,
        "شارة_حالة": b_badge, "status_badge": b_badge,
        "قيمة_تاريخ": getter("منتقي_تاريخ", "value", "قيمة_تاريخ"),
        "date_value": getter("منتقي_تاريخ", "value", "date_value"),
        "عين_تاريخ": setter("منتقي_تاريخ", "value", "عين_تاريخ",
                            lambda v, ln: normalize_date(v, ln)),
        "set_date": setter("منتقي_تاريخ", "value", "set_date",
                           lambda v, ln: normalize_date(v, ln)),
        "قيمة_وقت": getter("منتقي_وقت", "value", "قيمة_وقت"),
        "time_value": getter("منتقي_وقت", "value", "time_value"),
        "عين_وقت": setter("منتقي_وقت", "value", "عين_وقت",
                          lambda v, ln: normalize_time(v, ln)),
        "set_time": setter("منتقي_وقت", "value", "set_time",
                           lambda v, ln: normalize_time(v, ln)),
        "قيمة_لون": getter("منتقي_لون", "value", "قيمة_لون"),
        "color_value": getter("منتقي_لون", "value", "color_value"),
        "عين_لون": setter("منتقي_لون", "value", "عين_لون",
                          lambda v, ln: parse_color(v, line=ln)),
        "set_color": setter("منتقي_لون", "value", "set_color",
                            lambda v, ln: parse_color(v, line=ln)),
        "قيمة_عداد_متحرك": getter("عداد_متحرك", "value",
                                  "قيمة_عداد_متحرك"),
        "counter_value": getter("عداد_متحرك", "value", "counter_value"),
        "عين_عداد_متحرك": setter(
            "عداد_متحرك", "value", "عين_عداد_متحرك",
            lambda v, ln: _norm(_num(v))),
        "set_counter": setter("عداد_متحرك", "value", "set_counter",
                              lambda v, ln: _norm(_num(v))),
        "حالة_صورة_رمزية": getter("صورة_رمزية_حالة", "status",
                                  "حالة_صورة_رمزية"),
        "avatar_status_value": getter("صورة_رمزية_حالة", "status",
                                      "avatar_status_value"),
        "عين_حالة_رمزية": setter(
            "صورة_رمزية_حالة", "status", "عين_حالة_رمزية",
            lambda v, ln: normalize_status(v, ln)),
        "set_avatar_status": setter(
            "صورة_رمزية_حالة", "status", "set_avatar_status",
            lambda v, ln: normalize_status(v, ln)),
        "اسحب_بطاقة": b_swipe_action,
        "swipe_card_action": b_swipe_action,
        "حالة_سحب": getter("بطاقة_قابلة_للسحب", "state", "حالة_سحب"),
        "swipe_state": getter("بطاقة_قابلة_للسحب", "state",
                              "swipe_state"),
        "قيمة_نقاط": getter("مؤشر_نقاط", "value", "قيمة_نقاط"),
        "dots_value": getter("مؤشر_نقاط", "value", "dots_value"),
        "عين_نقاط": setter("مؤشر_نقاط", "value", "عين_نقاط",
                           lambda v, ln: int(_num(v))),
        "set_dots": setter("مؤشر_نقاط", "value", "set_dots",
                           lambda v, ln: int(_num(v))),
        "قيمة_تقدم_متحرك": getter("تقدم_متحرك", "value",
                                  "قيمة_تقدم_متحرك"),
        "animated_progress_value": getter(
            "تقدم_متحرك", "value", "animated_progress_value"),
        "عين_تقدم_متحرك": setter(
            "تقدم_متحرك", "value", "عين_تقدم_متحرك",
            lambda v, ln: _norm(max(0, min(100, _num(v))))),
        "set_animated_progress": setter(
            "تقدم_متحرك", "value", "set_animated_progress",
            lambda v, ln: _norm(max(0, min(100, _num(v))))),
        "حالة_تنبيه_هادي": b_banner_state,
        "banner_state": b_banner_state,
        "اغلق_تنبيه_هادي": b_dismiss, "dismiss_banner": b_dismiss,
        "قيمة_بحث_اقتراحات": getter("بحث_اقتراحات", "value",
                                    "قيمة_بحث_اقتراحات"),
        "suggest_value": getter("بحث_اقتراحات", "value",
                                "suggest_value"),
        "عين_بحث_اقتراحات": setter("بحث_اقتراحات", "value",
                                   "عين_بحث_اقتراحات",
                                   lambda v, ln: _text(v)),
        "set_suggest": setter("بحث_اقتراحات", "value", "set_suggest",
                              lambda v, ln: _text(v)),
        "حالة_عارض_زجاجي": b_web_state,
        "glass_web_state": b_web_state,
        "حدث_عارض_زجاجي": b_web_noop("حدث_عارض_زجاجي"),
        "reload_glass_web": b_web_noop("reload_glass_web"),
        "رجوع_عارض_زجاجي": b_web_noop("رجوع_عارض_زجاجي"),
        "back_glass_web": b_web_noop("back_glass_web"),
        "عين_شارة_حالة": b_set_badge,
        "set_status_badge": b_set_badge,
        "مزيج_لون": lambda a, ln: mix_color(
            a[0], a[1], a[2] if len(a) > 2 else 0.5, ln),
        "mix_color": lambda a, ln: mix_color(
            a[0], a[1], a[2] if len(a) > 2 else 0.5, ln),
        "غمق_لون": lambda a, ln: shade_color(
            a[0], a[1] if len(a) > 1 else 0.2, True, ln),
        "darken_color": lambda a, ln: shade_color(
            a[0], a[1] if len(a) > 1 else 0.2, True, ln),
        "فتح_لون": lambda a, ln: shade_color(
            a[0], a[1] if len(a) > 1 else 0.2, False, ln),
        "lighten_color": lambda a, ln: shade_color(
            a[0], a[1] if len(a) > 1 else 0.2, False, ln),
        "مواصفة_تصميم_هادي": lambda a, ln: calm_design_spec(
            a[0] if a else "فاتح", ln),
        "calm_design_spec": lambda a, ln: calm_design_spec(
            a[0] if a else "فاتح", ln),
        "مواصفة_حركة": lambda a, ln: motion_spec(
            a[0] if a else "ظهور", ln),
        "motion_spec": lambda a, ln: motion_spec(
            a[0] if a else "ظهور", ln),
        "مقاس_متجاوب": lambda a, ln: responsive_size(
            a[0], a[1] if len(a) > 1 else 400, ln),
        "responsive_size": lambda a, ln: responsive_size(
            a[0], a[1] if len(a) > 1 else 400, ln),
        "صحة_تاريخ": lambda a, ln: valid_date(a[0]),
        "valid_date": lambda a, ln: valid_date(a[0]),
        "صحة_وقت": lambda a, ln: valid_time(a[0]),
        "valid_time": lambda a, ln: valid_time(a[0]),
        "وقت_١٢": lambda a, ln: format_time12(a[0], ln),
        "time12": lambda a, ln: format_time12(a[0], ln),
        "اهتزاز_لمسي": b_haptic, "haptic": b_haptic,
        "حالة_نافذة": b_window_state, "window_state": b_window_state,
        "حواف_نافذة": b_insets, "window_insets": b_insets,
        "عين_لون_شريط_الحالة": bar_setter(
            "status_bar", "عين_لون_شريط_الحالة"),
        "set_status_bar_color": bar_setter(
            "status_bar", "set_status_bar_color"),
        "عين_لون_شريط_التنقل": bar_setter(
            "nav_bar", "عين_لون_شريط_التنقل"),
        "set_nav_bar_color": bar_setter(
            "nav_bar", "set_nav_bar_color"),
        "لوحة_مفاتيح_ظاهرة": lambda a, ln: state["keyboard"],
        "keyboard_visible": lambda a, ln: state["keyboard"],
        "اخفي_لوحة_مفاتيح": lambda a, ln: state.update(
            keyboard=False) or True,
        "hide_keyboard": lambda a, ln: state.update(
            keyboard=False) or True,
        "اظهر_لوحة_مفاتيح": lambda a, ln: state.update(
            keyboard=True) or True,
        "show_keyboard": lambda a, ln: state.update(
            keyboard=True) or True,
        "قفل_اتجاه_شاشة": b_lock, "lock_orientation": b_lock,
        "اتجاه_شاشة_حالي": lambda a, ln: state["orientation"],
        "current_orientation": lambda a, ln: state["orientation"],
        "صورة_داخل_صورة_متاحة": lambda a, ln: False,
        "pip_available": lambda a, ln: False,
        "ادخل_صورة_داخل_صورة": lambda a, ln: False,
        "enter_pip": lambda a, ln: False,
        "افتح_اعدادات_اشعارات": lambda a, ln: False,
        "open_notification_settings": lambda a, ln: False,
        "وضع_ليلي_نظام": lambda a, ln: False,
        "system_dark_mode": lambda a, ln: False,
        "مقاييس_شاشة": lambda a, ln: {
            "متاح": False, "عرض_dp": 400, "ارتفاع_dp": 800,
            "كثافة": 2, "مقياس_خط": 1},
        "display_metrics": lambda a, ln: {
            "متاح": False, "عرض_dp": 400, "ارتفاع_dp": 800,
            "كثافة": 2, "مقياس_خط": 1},
        "اضغط_إجراء_سريع": b_press_quick,
        "press_quick_action": b_press_quick,
        "اضغط_شريط_إجراء": b_press_bar,
        "press_action_bar": b_press_bar,
        "مكونات_تصميم٣٧": lambda a, ln: list(DESIGN37_COMPONENTS),
        "design37_components": lambda a, ln: list(
            DESIGN37_COMPONENTS),
    }
    # نقاط: عين_نقاط لازم تتقيد بعدد النقاط (المفسر وJava)
    def b_set_dots(a, line):
        arity(a, 2, 2, "عين_نقاط", line)
        h = as_handle(a[0], "مؤشر_نقاط", "عين_نقاط", line)
        value = max(0, min(h["count"] - 1, int(_num(a[1]))))
        return set_value(h, "value", value, line)

    builtins["عين_نقاط"] = b_set_dots
    builtins["set_dots"] = b_set_dots
    return builtins
