"""موجة 26 — إمكانية وصول وتدويل وتخطيطات متكيفة (wave13 of 12h).

فوق الموجود (وصف_وصول/عنوان_وصول، ترجمة+جمع CLDR، supportsRtl،
فحص a11y/i18n الثابت في wave12):
- وصول: إعلان لقارئ الشاشة، منطقة حية، تركيز وصول، إخفاء عن
  القارئ، وصف حالة، إعدادات وصول الجهاز (TalkBack/خط/حركة
  مخففة/تباين عالي)، نسبة تباين WCAG وحكم كفاية، هدف لمس 48dp،
  حجم خط متكيف مع مقياس خط النظام بسقف.
- تدويل: سلسلة احتياط لغة (ar-EG -> ar -> الافتراضية) في ترجمة()
  وبدل_اللغة نفسها، اتجاه لغة، عزل ثنائي الاتجاه (bidi isolate)،
  تنسيق عدد/نسبة/عملة/تاريخ/قائمة محلي حتمي (نفس الناتج مفسر
  وJava — مش ICU كامل، لغات ar/en أساساً وأي لغة تانية بتاخد
  قواعد en مع كودها، وده معلن).
- متكيف: فئات حجم نافذة Material 3 (compact<600، medium<840،
  expanded<1200، large<1600، xlarge)، تخطيط متكيف (أعمدة/تنقل/
  حشوة/لوحتين)، أعمدة شبكة، كشف تابلت/تلفاز، معلومات تخطيط،
  رد نداء تغير تخطيط، حشوة منطقية بداية/نهاية واتجاه واجهة
  صريح، تركيز ريموت وحشوة overscan للتلفاز، وإعداد sahl.json
  «adaptive» للمانيفست (leanback اختياري، شاشات كبيرة،
  resizeable، configChanges موسعة).

حدود صريحة: كشف المفصلة/وضعية القابل للطي محتاج مكتبة
androidx.window مش موجودة هنا — معلومات_تخطيط بترجع
«قابل_طي_معروف: غلط» و«مفصلة: غير_معروف» بصراحة بدل تخمين،
والتخطيط المتكيف بيشتغل بعرض النافذة الحالي فبيغطي الطي/الفرد
عملياً. التلفاز أساسيات (leanback+ريموت+overscan) مش متجر
تلفاز ولا بانر 320x180 مولّد. المفسر مفيهوش جهاز: دوال الجهاز
بترجع غلط/قيم «مفسر» صادقة، والدوال النقية بنفس دلالات APK.
"""
import datetime
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE26_ARITY", "make_wave26_builtins", "check_wave26",
           "parse_adaptive_config", "adaptive_manifest_xml",
           "contrast_ratio", "window_size_class", "adaptive_layout",
           "locale_direction", "locale_fallback_chain",
           "format_number_locale", "format_currency",
           "format_date_locale", "format_list_locale", "bidi_isolate",
           "contrast_ok", "touch_target_ok", "adaptive_font_size",
           "format_percent_locale", "grid_columns", "is_tablet_width",
           "LIVE_REGION_KINDS", "DIRECTION_KINDS"]

# (عربي، إنجليزي، دالة Java في SahlWave26، أدنى، أقصى)
_SPECS = [
    ("نسبة_تباين", "contrast_ratio", "contrastRatio", 2, 2),
    ("هل_تباين_كافي", "contrast_ok", "contrastOk", 2, 3),
    ("هدف_لمس_كافي", "touch_target_ok", "touchTargetOk", 1, 2),
    ("حجم_خط_مكيف", "adaptive_font_size", "adaptiveFontSize", 1, 3),
    ("اعلن_وصول", "announce_a11y", "announce", 1, 2),
    ("منطقة_حية", "live_region", "liveRegion", 2, 2),
    ("تركيز_وصول", "a11y_focus", "a11yFocus", 1, 1),
    ("اخفي_عن_قارئ", "hide_from_reader", "hideFromReader", 1, 2),
    ("وصف_حالة", "state_description", "stateDescription", 2, 2),
    ("اعدادات_وصول", "a11y_settings", "a11ySettings", 0, 0),
    ("حركة_مخففة", "reduced_motion", "reducedMotion", 0, 0),
    ("اتجاه_لغة", "locale_direction", "localeDirection", 0, 1),
    ("هل_لغة_يمين", "is_rtl_locale", "isRtlLocale", 0, 1),
    ("سلسلة_احتياط_لغة", "locale_fallback_chain",
     "localeFallbackChain", 1, 2),
    ("عزل_ثنائي", "bidi_isolate", "bidiIsolate", 1, 2),
    ("تنسيق_عدد_محلي", "format_number_locale",
     "formatNumberLocale", 1, 3),
    ("تنسيق_نسبة_محلية", "format_percent_locale",
     "formatPercentLocale", 1, 2),
    ("تنسيق_عملة", "format_currency", "formatCurrency", 2, 3),
    ("تنسيق_تاريخ_محلي", "format_date_locale",
     "formatDateLocale", 1, 3),
    ("قائمة_محلية", "format_list_locale", "formatListLocale", 1, 2),
    ("فئة_حجم_شاشة", "window_size_class", "windowSizeClass", 0, 1),
    ("تخطيط_متكيف", "adaptive_layout", "adaptiveLayout", 0, 1),
    ("أعمدة_شبكة", "grid_columns", "gridColumns", 1, 3),
    ("هل_تابلت", "is_tablet", "isTablet", 0, 1),
    ("هل_تلفاز", "is_tv", "isTv", 0, 0),
    ("معلومات_تخطيط", "layout_info", "layoutInfo", 0, 0),
    ("عند_تغير_تخطيط", "on_layout_change", "onLayoutChange", 1, 1),
    ("اتجاه_واجهة", "layout_direction", "layoutDirection", 0, 1),
    ("عين_اتجاه_واجهة", "set_layout_direction",
     "setLayoutDirection", 2, 2),
    ("حشوة_منطقية", "logical_padding", "logicalPadding", 5, 5),
    ("تركيز_ريموت", "remote_focus", "remoteFocus", 1, 2),
    ("حشوة_تلفاز", "tv_overscan_padding", "tvOverscanPadding", 1, 2),
]
WAVE26_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE26_ARITY[_ar] = (_lo, _hi, f"SahlWave26.{_java}")
    WAVE26_ARITY[_en] = (_lo, _hi, f"SahlWave26.{_java}")

LIVE_REGION_KINDS = {
    "مهذب": "polite", "polite": "polite",
    "عاجل": "assertive", "assertive": "assertive",
    "بدون": "none", "none": "none", "مقفل": "none",
}
DIRECTION_KINDS = {
    "يمين": "rtl", "rtl": "rtl", "من_اليمين": "rtl",
    "شمال": "ltr", "ltr": "ltr", "من_الشمال": "ltr",
    "تلقائي": "auto", "auto": "auto",
    "وراثة": "inherit", "inherit": "inherit",
}
_RTL_LANGS = {"ar", "fa", "ur", "he", "iw", "ps", "sd", "yi", "dv",
              "ckb", "ug", "azb", "mzn", "nqo"}
# BCP47 مختصر: لغة (-سكربت 4 حروف)? (-منطقة حرفين/3 أرقام)? (-u-nu-..)?
_LOCALE_RE = re.compile(
    r"^[a-z]{2,3}(-[a-z]{4})?(-([a-z]{2}|[0-9]{3}))?"
    r"(-u-nu-(latn|arab))?$", re.I)
_HEX_RE = re.compile(r"^#([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$")


def _err(msg, line=None):
    raise SahlError(msg, line)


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


def _num(v, name, line=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _err(f"«{name}» مستنية رقم، جالها «{_text(v)}»", line)
    if not math.isfinite(v):
        _err(f"«{name}» الرقم لازم يكون منتهي", line)
    return float(v)


def _int_like(f):
    return int(f) if f == int(f) else f


# ---------------- إمكانية وصول نقية ----------------

def _rgb(value, line=None):
    raw = _text(value).strip()
    m = _HEX_RE.match(raw)
    if not m:
        _err(f"لون غلط «{raw}» — المتاح #RGB أو #RRGGBB زي #256B57",
             line)
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _luminance(rgb):
    def chan(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (chan(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg, line=None):
    """نسبة تباين WCAG 2.x بين لونين (1..21)."""
    l1 = _luminance(_rgb(fg, line))
    l2 = _luminance(_rgb(bg, line))
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def contrast_ok(fg, bg, large=False, line=None):
    """WCAG AA: نص عادي 4.5:1، نص كبير (18pt+/14pt عريض) 3:1."""
    return contrast_ratio(fg, bg, line) >= (3.0 if large else 4.5)


def touch_target_ok(width_dp, height_dp=None, line=None):
    """هدف لمس أندرويد/Material: 48dp على الأقل في كل بعد معطى."""
    w = _num(width_dp, "هدف_لمس_كافي", line)
    if w < 0:
        _err("«هدف_لمس_كافي» الحجم مينفعش يكون سالب", line)
    if height_dp is None:
        return w >= 48
    h = _num(height_dp, "هدف_لمس_كافي", line)
    if h < 0:
        _err("«هدف_لمس_كافي» الحجم مينفعش يكون سالب", line)
    return w >= 48 and h >= 48


def adaptive_font_size(base_sp, font_scale=1.0, max_scale=1.3,
                       line=None):
    """حجم خط يحترم مقياس خط النظام بسقف، عشان التخطيط ميبوظش
    عند أكبر مقاييس؛ السقف قرار التطبيق وبيتعلن مش بيتلغي."""
    base = _num(base_sp, "حجم_خط_مكيف", line)
    scale = _num(font_scale, "حجم_خط_مكيف", line)
    cap = _num(max_scale, "حجم_خط_مكيف", line)
    if base <= 0 or scale <= 0 or cap <= 0:
        _err("«حجم_خط_مكيف» القيم لازم تكون موجبة", line)
    return _int_like(round(base * min(scale, cap), 2))


# ---------------- تدويل نقي ----------------

def _locale_parts(code, line=None):
    raw = _text(code).strip().replace("_", "-")
    if not _LOCALE_RE.match(raw):
        _err(f"كود لغة غلط «{raw}» — مثال: ar أو ar-EG أو en أو "
             "ar-EG-u-nu-latn", line)
    low = raw.lower()
    numbering = None
    if "-u-nu-" in low:
        low, numbering = low.split("-u-nu-", 1)
    parts = low.split("-")
    lang = parts[0]
    rest = parts[1:]
    script = None
    if rest and len(rest[0]) == 4 and rest[0].isalpha():
        script = rest.pop(0).title()  # Hant/Latn بصيغة BCP47
    region = rest[0].upper() if rest else None
    norm = lang
    if script:
        norm += "-" + script
    if region:
        norm += "-" + region
    if numbering:
        norm += "-u-nu-" + numbering
    return lang, region, numbering, norm


def locale_direction(code="ar", line=None):
    lang, _r, _n, _norm = _locale_parts(code, line)
    return "rtl" if lang in _RTL_LANGS else "ltr"


def locale_fallback_chain(code, default="ar", line=None):
    """ar-EG -> [ar-EG, ar, الافتراضية وسلسلتها] من غير تكرار."""
    _l, _r, _n, norm = _locale_parts(code, line)
    chain = []

    def add_chain(full):
        # zh-Hant-TW -> zh-Hant -> zh (تقصير تدريجي، مش قفز للغة)
        cand = full
        while cand:
            if cand not in chain:
                chain.append(cand)
            if "-u-nu-" in cand:
                cand = cand.split("-u-nu-")[0]
            elif "-" in cand:
                cand = cand.rsplit("-", 1)[0]
            else:
                break

    add_chain(norm)
    if default is not None and _text(default).strip():
        _l2, _r2, _n2, dnorm = _locale_parts(default, line)
        add_chain(dnorm)
    return chain


def bidi_isolate(text, direction="auto", line=None):
    """عزل نص مدخل (اسم/رقم) جوه جملة اتجاهها مختلف: FSI/RLI/LRI
    + PDI، عشان ترتيب العرض ميتلخبطش (Unicode bidi isolates)."""
    kind = DIRECTION_KINDS.get(_text(direction).strip().lower())
    if kind not in ("auto", "rtl", "ltr"):
        _err("«عزل_ثنائي» الاتجاه: تلقائي أو يمين أو شمال", line)
    opener = {"auto": "⁨", "rtl": "⁧", "ltr": "⁦"}[kind]
    return opener + _text(text) + "⁩"


_AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def _digits(text, arabic):
    if not arabic:
        return text
    return "".join(_AR_DIGITS[int(c)] if c.isdigit() else c
                   for c in text)


def _locale_style(code, line=None):
    """(عربي؟، أرقام عربية؟) — ar افتراضياً أرقام عربية مشرقية،
    و-u-nu-latn بيقلبها لاتينية (شائع في مصر) والعكس -arab."""
    lang, _r, numbering, _norm = _locale_parts(code, line)
    arabic = lang == "ar"
    arabic_digits = arabic
    if numbering == "latn":
        arabic_digits = False
    elif numbering == "arab":
        arabic_digits = True
    return arabic, arabic_digits


def format_number_locale(value, code="ar", decimals=None, line=None):
    """تجميع آلاف وفاصلة عشرية محلية حتمية: ar «١٬٢٣٤٫٥» و
    en «1,234.5». decimals اختياري (افتراضي: من غير كسور زايدة)."""
    n = _num(value, "تنسيق_عدد_محلي", line)
    arabic, arabic_digits = _locale_style(code, line)
    if decimals is None:
        dec = 0 if n == int(n) else 2
    else:
        dec_f = _num(decimals, "تنسيق_عدد_محلي", line)
        if dec_f != int(dec_f) or not 0 <= dec_f <= 6:
            _err("«تنسيق_عدد_محلي» المنازل العشرية 0..6", line)
        dec = int(dec_f)
    raw = f"{abs(n):,.{dec}f}"
    if decimals is None and dec:
        raw = raw.rstrip("0").rstrip(".")
    if arabic:
        raw = raw.replace(",", "٬").replace(".", "٫")
    # -0.004 بمنزلتين بتتقرب لصفر: «-0.00» شكل غلط، الصفر من غير إشارة
    if n < 0 and any(c in "123456789" for c in raw):
        raw = "-" + raw
    return _digits(raw, arabic_digits)


def format_percent_locale(value, code="ar", line=None):
    """نسبة من كسر (0.25) أو رقم جاهز؟ الكسر بس: 0.25 -> «٢٥٪»."""
    n = _num(value, "تنسيق_نسبة_محلية", line)
    arabic, _d = _locale_style(code, line)
    return format_number_locale(n * 100, code, None, line) + \
        ("٪" if arabic else "%")


_CURRENCIES = {
    "EGP": ("ج.م.", "EGP"), "USD": ("$", "$"), "EUR": ("€", "€"),
    "SAR": ("ر.س.", "SAR"), "AED": ("د.إ.", "AED"),
    "KWD": ("د.ك.", "KWD"), "GBP": ("£", "£"),
}


def format_currency(amount, currency="EGP", code="ar", line=None):
    """عملة برمز معروف أو كودها زي ما هو (مفيش رمز مخترع لعملة
    مش في الجدول). ar: الرقم ثم الرمز، en: الرمز ثم الرقم."""
    cur = _text(currency).strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", cur):
        _err(f"كود عملة غلط «{currency}» — 3 حروف زي EGP أو USD", line)
    arabic, _d = _locale_style(code, line)
    symbol = _CURRENCIES.get(cur, (cur, cur))[0 if arabic else 1]
    number = format_number_locale(amount, code, 2, line)
    if arabic:
        return f"{number} {symbol}"
    # السالب قبل الرمز: -$12.50 مش $-12.50
    if number.startswith("-"):
        return f"-{symbol}{number[1:]}"
    return f"{symbol}{number}"


_MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
              "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر",
              "ديسمبر"]
_MONTHS_EN = ["January", "February", "March", "April", "May",
              "June", "July", "August", "September", "October",
              "November", "December"]
_WEEKDAYS_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس",
                "الجمعة", "السبت", "الأحد"]
_WEEKDAYS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday",
                "Friday", "Saturday", "Sunday"]


def _coerce_date(value, line=None):
    if isinstance(value, str):
        raw = value.strip()
        m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", raw)
        if not m:
            _err("«تنسيق_تاريخ_محلي» النص لازم YYYY-MM-DD، أو طابع "
                 "زمني بالثواني (UTC)", line)
        try:
            return datetime.date(*(int(x) for x in m.groups()))
        except ValueError:
            _err(f"تاريخ مش حقيقي «{raw}»", line)
    ts = _num(value, "تنسيق_تاريخ_محلي", line)
    try:
        return datetime.datetime.fromtimestamp(
            ts, datetime.timezone.utc).date()
    except (OverflowError, OSError, ValueError):
        _err("«تنسيق_تاريخ_محلي» الطابع الزمني بره المدى", line)


def format_date_locale(value, code="ar", style="طويل", line=None):
    """تاريخ محلي: طويل «الخميس 24 ديسمبر 2026» / قصير
    «24/12/2026» (أرقام حسب اللغة). الطابع الزمني بيتفسر UTC
    حتمياً في المفسر وJava — المنطقة الزمنية مسؤولية التطبيق."""
    d = _coerce_date(value, line)
    arabic, arabic_digits = _locale_style(code, line)
    kind = _text(style).strip().lower()
    if kind in ("قصير", "short"):
        raw = f"{d.day:02d}/{d.month:02d}/{d.year}"
        return _digits(raw, arabic_digits)
    if kind not in ("طويل", "long", "متوسط", "medium"):
        _err("«تنسيق_تاريخ_محلي» الأسلوب: طويل أو قصير", line)
    if arabic:
        raw = (f"{_WEEKDAYS_AR[d.weekday()]} {d.day} "
               f"{_MONTHS_AR[d.month - 1]} {d.year}")
    else:
        raw = (f"{_WEEKDAYS_EN[d.weekday()]}, "
               f"{_MONTHS_EN[d.month - 1]} {d.day}, {d.year}")
    return _digits(raw, arabic_digits)


def format_list_locale(items, code="ar", line=None):
    """قائمة بشرية: ar «أ، ب و ج» وen «a, b, and c»."""
    if not isinstance(items, (list, tuple)):
        _err("«قائمة_محلية» مستنية قائمة", line)
    parts = [_text(x) for x in items]
    arabic, _d = _locale_style(code, line)
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    if arabic:
        return "، ".join(parts[:-1]) + " و " + parts[-1]
    if len(parts) == 2:
        return parts[0] + " and " + parts[1]
    return ", ".join(parts[:-1]) + ", and " + parts[-1]


# ---------------- تخطيط متكيف نقي ----------------

def window_size_class(width_dp, line=None):
    """فئة حجم نافذة Material 3 من العرض بـdp."""
    w = _num(width_dp, "فئة_حجم_شاشة", line)
    if w <= 0:
        _err("«فئة_حجم_شاشة» العرض لازم يكون موجب (dp)", line)
    if w < 600:
        return "compact"
    if w < 840:
        return "medium"
    if w < 1200:
        return "expanded"
    if w < 1600:
        return "large"
    return "xlarge"


def grid_columns(width_dp, min_card_dp=160, gap_dp=16, line=None):
    """أعمدة شبكة: أكبر عدد بطاقات بعرض أدنى وفجوة، على الأقل 1."""
    w = _num(width_dp, "أعمدة_شبكة", line)
    card = _num(min_card_dp, "أعمدة_شبكة", line)
    gap = _num(gap_dp, "أعمدة_شبكة", line)
    if w <= 0 or card <= 0 or gap < 0:
        _err("«أعمدة_شبكة» العرض والبطاقة موجبين والفجوة مش سالبة",
             line)
    return max(1, int((w + gap) // (card + gap)))


_LAYOUTS = {
    # فئة: (تنقل، حشوة dp، عرض محتوى أقصى dp، لوحتين؟)
    "compact": ("شريط_سفلي", 16, 600, False),
    "medium": ("سكة_جانبية", 24, 840, False),
    "expanded": ("سكة_جانبية", 24, 1040, True),
    "large": ("درج_جانبي", 32, 1200, True),
    "xlarge": ("درج_جانبي", 32, 1440, True),
}
_NAV_EN = {"شريط_سفلي": "bottom_bar", "سكة_جانبية": "rail",
           "درج_جانبي": "drawer"}


def adaptive_layout(width_dp, line=None):
    """قرارات تخطيط جاهزة من عرض النافذة: فئة/أعمدة/تنقل/حشوة/
    عرض محتوى أقصى/لوحتين — التطبيق بيطبقها على مكوناته."""
    w = _num(width_dp, "تخطيط_متكيف", line)
    cls = window_size_class(w, line)
    nav, pad, max_w, two = _LAYOUTS[cls]
    cols = grid_columns(w, 160, 16, line)
    return {
        "فئة": cls, "class": cls,
        "عرض": _int_like(w), "width_dp": _int_like(w),
        "أعمدة": cols, "columns": cols,
        "تنقل": nav, "navigation": _NAV_EN[nav],
        "حشوة": pad, "padding_dp": pad,
        "عرض_محتوى_أقصى": max_w, "max_content_dp": max_w,
        "لوحتين": two, "two_pane": two,
    }


def is_tablet_width(smallest_width_dp, line=None):
    """تابلت تقليدياً: أصغر عرض >= 600dp."""
    w = _num(smallest_width_dp, "هل_تابلت", line)
    if w <= 0:
        _err("«هل_تابلت» العرض لازم يكون موجب (dp)", line)
    return w >= 600


# ---------------- إعداد مانيفست adaptive ----------------

_ADAPTIVE_KEYS = {
    "tv": "tv", "تلفاز": "tv", "leanback": "tv",
    "tablet": "tablet", "تابلت": "tablet",
    "foldable": "foldable", "قابل_طي": "foldable",
    "resizeable": "resizeable", "قابل_تغيير_حجم": "resizeable",
}


def parse_adaptive_config(raw):
    """قسم adaptive/شاشات في sahl.json (أو tv:true فوق) مطبّع.

    الافتراضي: تابلت+قابل طي+قابل تغيير حجم شغالين (تخطيط
    متكيف من غير ما التطبيق يترفض على شاشة كبيرة)، والتلفاز
    مقفل لحد ما يعلن صراحة (leanback بيغير شكل الإدراج)."""
    cfg = {"tv": False, "tablet": True, "foldable": True,
           "resizeable": True}
    if not isinstance(raw, dict):
        return cfg
    section = None
    for key in ("adaptive", "شاشات", "تخطيط_متكيف"):
        if key in raw:
            section = raw[key]
            break
    if section is not None:
        if not isinstance(section, dict):
            raise SahlError(
                "sahl.json: «adaptive» لازم يكون قاموس زي "
                "{\"tv\": true, \"tablet\": true}")
        for key, value in section.items():
            norm = _ADAPTIVE_KEYS.get(str(key).strip().lower())
            if norm is None:
                raise SahlError(
                    f"sahl.json: مفتاح adaptive مش معروف «{key}» — "
                    "المتاح: tv, tablet, foldable, resizeable")
            if not isinstance(value, bool):
                raise SahlError(
                    f"sahl.json: «adaptive.{key}» لازم true/false")
            cfg[norm] = value
    for key in ("tv", "تلفاز"):
        if key in raw:
            if not isinstance(raw[key], bool):
                raise SahlError("sahl.json: «tv» لازم true/false")
            cfg["tv"] = raw[key]
    return cfg


def adaptive_manifest_xml(cfg):
    """(extra_top_level, activity_attrs, extra_filters) للمانيفست.

    - supports-screens بشاشات كبيرة/ضخمة حسب tablet (من غيرها
      أندرويد ممكن يعمل وضع توافق مكبّر على التابلت).
    - resizeableActivity حسب resizeable/foldable (وضع نافذتين
      وطي/فرد من غير إعادة تشغيل قسرية).
    - tv: uses-feature leanback وتاتش required=false (التلفاز
      مفيهوش لمس) + LEANBACK_LAUNCHER عشان يظهر في واجهة التلفاز.
    configChanges الموسعة في manifest_xml نفسها لكل التطبيقات.
    """
    cfg = cfg or parse_adaptive_config(None)
    top = []
    large = "true" if cfg.get("tablet") else "false"
    top.append(
        '    <supports-screens android:smallScreens="true"\n'
        '        android:normalScreens="true"\n'
        f'        android:largeScreens="{large}"\n'
        f'        android:xlargeScreens="{large}"\n'
        f'        android:resizeable="'
        f'{"true" if cfg.get("resizeable") else "false"}" />')
    if cfg.get("tv"):
        top.append(
            '    <uses-feature android:name="android.software.leanback"\n'
            '        android:required="false" />')
        top.append(
            '    <uses-feature android:name="android.hardware.touchscreen"\n'
            '        android:required="false" />')
    attrs = ""
    if cfg.get("resizeable") or cfg.get("foldable"):
        attrs = ' android:resizeableActivity="true"'
    filters = ""
    if cfg.get("tv"):
        filters = (
            "\n            <intent-filter>\n"
            '                <action android:name='
            '"android.intent.action.MAIN" />\n'
            '                <category android:name='
            '"android.intent.category.LEANBACK_LAUNCHER" />\n'
            "            </intent-filter>")
    return "\n".join(top), attrs, filters


# ---------------- دوال المفسر ----------------

def make_wave26_builtins(out=None, i18n_state=None):
    """دوال موجة 26 للمفسر: النقي بنفس دلالات APK، ودوال الجهاز
    صادقة (مفيش TalkBack/شاشة في المفسر فبترجع غلط/«مفسر»)."""
    _i18n = i18n_state if i18n_state is not None else {
        "config": None, "current": None}

    def current_locale():
        cfg = _i18n.get("config")
        return _i18n.get("current") or (cfg["default"] if cfg else "ar")

    def view_state(v, name, line):
        if not isinstance(v, dict):
            _err(f"«{name}» مستنية عنصر واجهة أول قيمة", line)
        return v

    def b_announce(a, line):
        text = a[-1]
        if not _text(text).strip():
            _err("«اعلن_وصول» النص فاضي — مفيش حاجة تتقال لقارئ "
                 "الشاشة", line)
        if len(a) == 2:
            view_state(a[0], "اعلن_وصول", line)[
                "__a11y_announced"] = _text(text)
        return False  # مفيش قارئ شاشة في المفسر

    def b_live(a, line):
        kind = LIVE_REGION_KINDS.get(_text(a[1]).strip().lower())
        if kind is None:
            _err("«منطقة_حية» النوع: مهذب أو عاجل أو بدون", line)
        view_state(a[0], "منطقة_حية", line)["__live_region"] = kind
        return kind

    def b_focus(a, line):
        view_state(a[0], "تركيز_وصول", line)["__a11y_focus"] = True
        return False

    def b_hide(a, line):
        hide = bool(a[1]) if len(a) > 1 else True
        view_state(a[0], "اخفي_عن_قارئ", line)[
            "__hidden_from_reader"] = hide
        return hide

    def b_state_desc(a, line):
        view_state(a[0], "وصف_حالة", line)[
            "__state_description"] = _text(a[1])
        return False  # setStateDescription أندرويد 11+ في APK بس

    def b_settings(a, line):
        return {
            "مصدر": "مفسر", "source": "interpreter",
            "قارئ_شاشة": False, "screen_reader": False,
            "استكشاف_لمس": False, "touch_exploration": False,
            "حجم_خط_نظام": 1, "font_scale": 1,
            "حركة_مخففة": False, "reduced_motion": False,
            "تباين_عالي": False, "high_contrast": False,
        }

    def b_direction(a, line):
        code = a[0] if a else current_locale()
        return locale_direction(code, line)

    def b_is_rtl(a, line):
        return b_direction(a, line) == "rtl"

    def b_chain(a, line):
        cfg = _i18n.get("config")
        default = a[1] if len(a) > 1 else (
            cfg["default"] if cfg else "ar")
        return locale_fallback_chain(a[0], default, line)

    def b_window_class(a, line):
        if not a:
            return "غير_معروف"  # المفسر مفيهوش نافذة
        return window_size_class(a[0], line)

    def b_layout(a, line):
        if not a:
            return {"فئة": "غير_معروف", "class": "unknown",
                    "أعمدة": "غير_معروف", "columns": "unknown",
                    "تنقل": "غير_معروف", "navigation": "unknown",
                    "حشوة": "غير_معروف", "padding_dp": "unknown",
                    "لوحتين": False, "two_pane": False,
                    "مصدر": "مفسر", "source": "interpreter"}
        return adaptive_layout(a[0], line)

    def b_tablet(a, line):
        if not a:
            return False
        return is_tablet_width(a[0], line)

    def b_layout_info(a, line):
        return {
            "مصدر": "مفسر", "source": "interpreter",
            "فئة": "غير_معروف", "class": "unknown",
            "نوع_جهاز": "غير_معروف", "device_type": "unknown",
            "اتجاه_لغة": locale_direction(current_locale(), line),
            "locale": current_locale(),
            "قابل_طي_معروف": False, "foldable_known": False,
            "مفصلة": "غير_معروف", "hinge": "unknown",
        }

    def b_on_layout(a, line):
        if not callable(a[0]) and not (
                isinstance(a[0], tuple) and a[0]
                and a[0][0] in ("builtin",)):
            # دالة سهل بتيجي كائن SahlFunction مش callable بايثون
            if type(a[0]).__name__ != "SahlFunction":
                _err("«عند_تغير_تخطيط» مستنية دالة رد", line)
        return False  # مفيش نافذة تتغير في المفسر

    def b_layout_dir(a, line):
        if a:
            v = view_state(a[0], "اتجاه_واجهة", line)
            return v.get("__layout_direction",
                         locale_direction(current_locale(), line))
        return locale_direction(current_locale(), line)

    def b_set_dir(a, line):
        kind = DIRECTION_KINDS.get(_text(a[1]).strip().lower())
        if kind is None:
            _err("«عين_اتجاه_واجهة» الاتجاه: يمين أو شمال أو تلقائي "
                 "أو وراثة", line)
        view_state(a[0], "عين_اتجاه_واجهة", line)[
            "__layout_direction"] = kind
        return kind

    def b_padding(a, line):
        vals = [_num(x, "حشوة_منطقية", line) for x in a[1:]]
        if any(v < 0 for v in vals):
            _err("«حشوة_منطقية» القيم مينفعش تكون سالبة (dp)", line)
        view_state(a[0], "حشوة_منطقية", line)[
            "__logical_padding"] = [_int_like(v) for v in vals]
        return [_int_like(v) for v in vals]

    def b_remote(a, line):
        view_state(a[0], "تركيز_ريموت", line)["__remote_focus"] = True
        return False  # مفيش ريموت/تركيز حقيقي في المفسر

    def b_overscan(a, line):
        pct = _num(a[1], "حشوة_تلفاز", line) if len(a) > 1 else 5.0
        if not 0 <= pct <= 15:
            _err("«حشوة_تلفاز» النسبة 0..15٪ من كل ناحية", line)
        view_state(a[0], "حشوة_تلفاز", line)["__tv_overscan"] = pct
        return False  # التطبيق الفعلي على تلفاز في APK بس

    fns = {
        "نسبة_تباين": lambda a, line: contrast_ratio(a[0], a[1], line),
        "هل_تباين_كافي": lambda a, line: contrast_ok(
            a[0], a[1], bool(a[2]) if len(a) > 2 else False, line),
        "هدف_لمس_كافي": lambda a, line: touch_target_ok(
            a[0], a[1] if len(a) > 1 else None, line),
        "حجم_خط_مكيف": lambda a, line: adaptive_font_size(
            a[0], a[1] if len(a) > 1 else 1.0,
            a[2] if len(a) > 2 else 1.3, line),
        "اعلن_وصول": b_announce,
        "منطقة_حية": b_live,
        "تركيز_وصول": b_focus,
        "اخفي_عن_قارئ": b_hide,
        "وصف_حالة": b_state_desc,
        "اعدادات_وصول": b_settings,
        "حركة_مخففة": lambda a, line: False,
        "اتجاه_لغة": b_direction,
        "هل_لغة_يمين": b_is_rtl,
        "سلسلة_احتياط_لغة": b_chain,
        "عزل_ثنائي": lambda a, line: bidi_isolate(
            a[0], a[1] if len(a) > 1 else "auto", line),
        "تنسيق_عدد_محلي": lambda a, line: format_number_locale(
            a[0], a[1] if len(a) > 1 else current_locale(),
            a[2] if len(a) > 2 else None, line),
        "تنسيق_نسبة_محلية": lambda a, line: format_percent_locale(
            a[0], a[1] if len(a) > 1 else current_locale(), line),
        "تنسيق_عملة": lambda a, line: format_currency(
            a[0], a[1], a[2] if len(a) > 2 else current_locale(),
            line),
        "تنسيق_تاريخ_محلي": lambda a, line: format_date_locale(
            a[0], a[1] if len(a) > 1 else current_locale(),
            a[2] if len(a) > 2 else "طويل", line),
        "قائمة_محلية": lambda a, line: format_list_locale(
            a[0], a[1] if len(a) > 1 else current_locale(), line),
        "فئة_حجم_شاشة": b_window_class,
        "تخطيط_متكيف": b_layout,
        "أعمدة_شبكة": lambda a, line: grid_columns(
            a[0], a[1] if len(a) > 1 else 160,
            a[2] if len(a) > 2 else 16, line),
        "هل_تابلت": b_tablet,
        "هل_تلفاز": lambda a, line: False,
        "معلومات_تخطيط": b_layout_info,
        "عند_تغير_تخطيط": b_on_layout,
        "اتجاه_واجهة": b_layout_dir,
        "عين_اتجاه_واجهة": b_set_dir,
        "حشوة_منطقية": b_padding,
        "تركيز_ريموت": b_remote,
        "حشوة_تلفاز": b_overscan,
    }
    result = {}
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
        result[ar] = result[en] = make()
    return result


def _literal(node):
    if isinstance(node, tuple) and node:
        if node[0] == "str":
            return node[1]
        if node[0] == "num":
            return node[1]
        if node[0] == "unary" and node[1] == "-":
            inner = _literal(node[2])
            return -inner if isinstance(inner, (int, float)) else None
    return None


def check_wave26(stmts, errors):
    """فحص حرفي قبل البناء: لون تباين غلط، نوع منطقة حية/اتجاه
    مش معروف، كود لغة/عملة غلط الشكل، عرض شاشة سالب."""
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                line = node[3] if len(node) > 3 else None
                vals = [_literal(x) for x in args]
                if name in ("نسبة_تباين", "contrast_ratio",
                            "هل_تباين_كافي", "contrast_ok"):
                    for v in vals[:2]:
                        if isinstance(v, str) and not _HEX_RE.match(
                                v.strip()):
                            errors.append(SahlError(
                                f"لون تباين غلط «{v}» — المتاح #RGB "
                                "أو #RRGGBB زي #256B57", line))
                if name in ("منطقة_حية", "live_region") \
                        and len(vals) > 1 \
                        and isinstance(vals[1], str) \
                        and vals[1].strip().lower() \
                        not in LIVE_REGION_KINDS:
                    errors.append(SahlError(
                        "نوع منطقة حية مش معروف "
                        f"«{vals[1]}» — المتاح: مهذب، عاجل، بدون",
                        line))
                if name in ("عين_اتجاه_واجهة", "set_layout_direction") \
                        and len(vals) > 1 \
                        and isinstance(vals[1], str) \
                        and vals[1].strip().lower() \
                        not in DIRECTION_KINDS:
                    errors.append(SahlError(
                        f"اتجاه واجهة مش معروف «{vals[1]}» — المتاح: "
                        "يمين، شمال، تلقائي، وراثة", line))
                if name in ("عزل_ثنائي", "bidi_isolate") \
                        and len(vals) > 1 \
                        and isinstance(vals[1], str) \
                        and DIRECTION_KINDS.get(
                            vals[1].strip().lower()) \
                        not in ("auto", "rtl", "ltr"):
                    errors.append(SahlError(
                        "اتجاه عزل ثنائي مش معروف "
                        f"«{vals[1]}» — المتاح: تلقائي، يمين، شمال",
                        line))
                if name in ("اتجاه_لغة", "locale_direction",
                            "هل_لغة_يمين", "is_rtl_locale",
                            "سلسلة_احتياط_لغة",
                            "locale_fallback_chain") and vals \
                        and isinstance(vals[0], str) \
                        and not _LOCALE_RE.match(
                            vals[0].strip().replace("_", "-")):
                    errors.append(SahlError(
                        f"كود لغة غلط «{vals[0]}» — مثال: ar أو "
                        "ar-EG أو en", line))
                if name in ("تنسيق_عملة", "format_currency") \
                        and len(vals) > 1 \
                        and isinstance(vals[1], str) \
                        and not re.fullmatch(
                            r"[A-Za-z]{3}", vals[1].strip()):
                    errors.append(SahlError(
                        f"كود عملة غلط «{vals[1]}» — 3 حروف زي EGP",
                        line))
                if name in ("فئة_حجم_شاشة", "window_size_class",
                            "تخطيط_متكيف", "adaptive_layout",
                            "أعمدة_شبكة", "grid_columns",
                            "هل_تابلت", "is_tablet") and vals \
                        and isinstance(vals[0], (int, float)) \
                        and vals[0] <= 0:
                    errors.append(SahlError(
                        f"«{name}» العرض لازم يكون موجب (dp)", line))
