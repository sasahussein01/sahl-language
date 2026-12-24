"""موجة 15 (واجهة غنية): نماذج وتحقق، مكونات اختيار، حالات، قوائم غنية،
حركة وانتقال صفحات، سمة مخصصة، وصفات زجاج سائل، خطوط.

نفس الدلالات في runtime/com/sahl/runtime/SahlUI15.java:
- مكونات الحاوية بترجع مقبض (View على أندرويد، قاموس حالة في المفسر)
  ولكل مكون قيمة_*/عين_* بنفس السلوك، والنداء الراجع بيتنادى عند التغيير
  من المستخدم أو من عين_* (لو القيمة اتغيرت فعلاً).
- تحقق_قيمة/تحقق_نموذج/مواصفة_زجاج دوال نقية بنفس الرسائل عربياً في
  المفسر وJava (مختبرة بتطابق JVM).
- المفسر مابيرسمش: بيطبع سطر معاينة وبيحتفظ بالحالة بصدق.
"""
import re

from .ast_utils import stmt_exprs, stmt_line, walk_exprs, walk_stmts
from .errors import SahlError
from .wave13_design import validate_design_spec

_HEX = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
_EG_MOBILE = re.compile(r"^(?:\+20|0020|0)?1[0125]\d{8}$")
_URL = re.compile(r"^https?://[^\s]+\.[^\s]+$")

ANIM_KINDS = ("ظهور", "انزلاق", "نبض", "تكبير", "دوران", "اهتزاز",
              "fade", "slide", "pulse", "zoom", "rotate", "shake")
TRANSITIONS = ("ظهور", "انزلاق", "تكبير", "بدون",
               "fade", "slide", "zoom", "none")

GLASS_PRESETS = {
    "فاتح": {"شفافية": 0.55, "ضبابية": 18, "حواف": 28, "لمعة": 0.35,
             "لون": "#FFFFFF", "حركة": True, "ضغط": True},
    "light": None,  # بيتحل لـ«فاتح»
    "داكن": {"شفافية": 0.45, "ضبابية": 20, "حواف": 28, "لمعة": 0.22,
             "لون": "#1B1B19", "لون_حدود": "#FFFFFF", "حركة": True,
             "ضغط": True},
    "dark": None,
    "ملون": {"شفافية": 0.5, "ضبابية": 16, "حواف": 32, "لمعة": 0.4,
             "لون": "#E3EFE9", "لون_حدود": "#256B57", "حركة": True,
             "ضغط": True},
    "tinted": None,
    "خفيف": {"شفافية": 0.75, "ضبابية": 10, "حواف": 24, "لمعة": 0.25,
             "حركة": False, "ضغط": True},
    "subtle": None,
}
_PRESET_ALIAS = {"light": "فاتح", "dark": "داكن", "tinted": "ملون",
                 "subtle": "خفيف"}

# مفاتيح سمة مخصصة: عربي -> (إنجليزي، نوع)
THEME_SPEC = {
    "لون_اساسي": ("accent", "color"), "خلفية": ("background", "color"),
    "سطح": ("surface", "color"), "سطح_عالي": ("surface_high", "color"),
    "نص": ("text", "color"), "نص_باهت": ("text_dim", "color"),
    "حدود": ("outline", "color"), "أساسي_ناعم": ("accent_soft", "color"),
    "حواف": ("radius", "num"), "حجم_خط": ("font_scale", "num"),
    "مسافة_صفحة": ("page_padding", "num"),
}
_THEME_ALIASES = {}
for _ar, (_en, _t) in THEME_SPEC.items():
    _THEME_ALIASES[_ar] = _ar
    _THEME_ALIASES[_en] = _ar

RULE_NAMES = ("مطلوب", "بريد", "موبايل_مصري", "رقمي", "صحيح", "رابط",
              "يحتوي_رقم", "يحتوي_حرف", "طول_أدنى", "طول_أقصى",
              "أدنى", "أقصى", "required", "email", "eg_mobile",
              "numeric", "integer", "url", "has_digit", "has_letter",
              "min_length", "max_length", "min", "max")
_RULE_ALIAS = {"required": "مطلوب", "email": "بريد",
               "eg_mobile": "موبايل_مصري", "numeric": "رقمي",
               "integer": "صحيح", "url": "رابط",
               "has_digit": "يحتوي_رقم", "has_letter": "يحتوي_حرف",
               "min_length": "طول_أدنى", "max_length": "طول_أقصى",
               "min": "أدنى", "max": "أقصى"}
_PARAM_RULES = ("طول_أدنى", "طول_أقصى", "أدنى", "أقصى")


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


def _int_like(v):
    f = _num(v)
    return int(f) if f == int(f) else f


def parse_rule(rule, line=None):
    """قاعدة تحقق: «مطلوب» أو «طول_أدنى:3». ترجع (اسم عربي، معامل|None)."""
    raw = _text(rule).strip()
    if ":" in raw:
        name, _, param = raw.partition(":")
        name, param = name.strip(), param.strip()
    else:
        name, param = raw, None
    name = _RULE_ALIAS.get(name, name)
    if name not in RULE_NAMES:
        raise SahlError(
            f"قاعدة تحقق مش معروفة «{raw}» — المتاح: مطلوب، بريد، "
            "موبايل_مصري، رقمي، صحيح، رابط، يحتوي_رقم، يحتوي_حرف، "
            "طول_أدنى:N، طول_أقصى:N، أدنى:N، أقصى:N", line)
    if name in _PARAM_RULES:
        try:
            value = float(param)
        except (TypeError, ValueError):
            raise SahlError(
                f"قاعدة «{name}» محتاجة رقم: «{name}:3»", line)
        if name in ("طول_أدنى", "طول_أقصى") and (
                value < 0 or value != int(value)):
            raise SahlError(
                f"قاعدة «{name}» محتاجة عدد صحيح صفر أو أكتر: "
                f"«{name}:3»", line)
        return name, value
    if param is not None:
        raise SahlError(f"قاعدة «{name}» مابتاخدش معامل", line)
    return name, None


def validate_value(value, rules, line=None):
    """يرجع "" لو سليم، أو أول رسالة خطأ عربية. فاضي اختياري بيعدي
    كل القواعد ما عدا مطلوب (سلوك نماذج معتاد)."""
    if not isinstance(rules, (list, tuple)):
        raise SahlError(
            "تحقق_قيمة بتاخد قائمة قواعد: "
            "تحقق_قيمة(قيمة، [\"مطلوب\"، \"بريد\"])", line)
    parsed = [parse_rule(r, line) for r in rules]
    text = _text(value).strip()
    for name, param in parsed:
        if name == "مطلوب":
            if not text:
                return "الحقل ده مطلوب"
            continue
        if not text:
            continue  # اختياري وفاضي = سليم
        if name == "بريد" and not _EMAIL.match(text):
            return "اكتب بريد إلكتروني سليم"
        if name == "موبايل_مصري" and not _EG_MOBILE.match(
                text.replace(" ", "").replace("-", "")):
            return "اكتب رقم موبايل مصري سليم (01xxxxxxxxx)"
        if name == "رقمي":
            try:
                float(text)
            except ValueError:
                return "لازم يكون رقم"
        if name == "صحيح":
            try:
                if float(text) != int(float(text)):
                    return "لازم يكون رقم صحيح"
            except ValueError:
                return "لازم يكون رقم صحيح"
        if name == "رابط" and not _URL.match(text):
            return "اكتب رابط سليم بيبدأ بـ https://"
        if name == "يحتوي_رقم" and not any(c.isdigit() for c in text):
            return "لازم يحتوي على رقم"
        if name == "يحتوي_حرف" and not any(c.isalpha() for c in text):
            return "لازم يحتوي على حرف"
        if name == "طول_أدنى" and len(text) < param:
            return f"لازم يكون {int(param)} حروف على الأقل"
        if name == "طول_أقصى" and len(text) > param:
            return f"لازم يكون {int(param)} حروف على الأكثر"
        if name in ("أدنى", "أقصى"):
            try:
                n = float(text)
            except ValueError:
                return "لازم يكون رقم"
            if name == "أدنى" and n < param:
                return f"لازم يكون {_text(param)} على الأقل"
            if name == "أقصى" and n > param:
                return f"لازم يكون {_text(param)} على الأكثر"
    return ""


def validate_form(spec, line=None):
    """تحقق_نموذج({\"الاسم\": [قيمة، [قواعد]]}) -> {حقل: خطأ} للأخطاء بس."""
    if not isinstance(spec, dict):
        raise SahlError(
            "تحقق_نموذج بتاخد قاموس: تحقق_نموذج({\"الاسم\": "
            "[قيمة، [\"مطلوب\"]]})", line)
    errors = {}
    for field, entry in spec.items():
        if not isinstance(entry, (list, tuple)) or len(entry) != 2:
            raise SahlError(
                f"حقل «{field}» في تحقق_نموذج لازم يكون "
                "[قيمة، [قواعد]]", line)
        msg = validate_value(entry[0], entry[1], line)
        if msg:
            errors[_text(field)] = msg
    return errors


def glass_preset(name, line=None):
    key = _text(name).strip()
    key = _PRESET_ALIAS.get(key, key)
    if key not in GLASS_PRESETS or GLASS_PRESETS[key] is None:
        raise SahlError(
            f"وصفة زجاج مش معروفة «{name}» — المتاح: فاتح، داكن، "
            "ملون، خفيف", line)
    return validate_design_spec(dict(GLASS_PRESETS[key]), "glass", line)


def validate_custom_theme(spec, line=None):
    if not isinstance(spec, dict) or not spec:
        raise SahlError(
            "سمة_مخصصة بتاخد قاموس: سمة_مخصصة({\"لون_اساسي\": "
            "\"#256B57\"، \"خلفية\": \"#FBFBF9\"، \"حواف\": 24})", line)
    out = {}
    for key, value in spec.items():
        ar = _THEME_ALIASES.get(str(key).strip())
        if ar is None:
            raise SahlError(
                f"مفتاح سمة مش معروف «{key}» — المتاح: "
                f"{'، '.join(THEME_SPEC)}", line)
        _en, typ = THEME_SPEC[ar]
        if typ == "color":
            if not isinstance(value, str) or not _HEX.match(value.strip()):
                raise SahlError(f"«{ar}» لون #RRGGBB، جاله {value!r}", line)
            out[ar] = value.strip().upper()
        else:
            if not isinstance(value, (int, float)) \
                    or isinstance(value, bool):
                raise SahlError(f"«{ar}» رقم، جاله {value!r}", line)
            lo, hi = (0.8, 1.4) if ar == "حجم_خط" else (0, 64)
            out[ar] = max(lo, min(hi, value))
    return out


def validate_options(value, name, line=None, allow_empty=False):
    if not isinstance(value, (list, tuple)) \
            or (not value and not allow_empty):
        raise SahlError(
            f"«{name}» محتاجة قائمة خيارات: [\"يومي\"، \"أسبوعي\"]", line)
    opts = [_text(v) for v in value]
    if len(set(opts)) != len(opts):
        dup = next(o for o in opts if opts.count(o) > 1)
        raise SahlError(
            f"«{name}» فيها خيار مكرر «{dup}» — كل خيار مرة واحدة",
            line)
    return opts


# اسم سهل -> (أدنى، أقصى، دالة Java) — من غير حاوية
WAVE15_ARITY = {
    "قيمة_مقسم": (1, 1, "SahlUI15.segmentedValue"),
    "segmented_value": (1, 1, "SahlUI15.segmentedValue"),
    "عين_مقسم": (2, 2, "SahlUI15.setSegmented"),
    "set_segmented": (2, 2, "SahlUI15.setSegmented"),
    "قيمة_تقييم": (1, 1, "SahlUI15.ratingValue"),
    "rating_value": (1, 1, "SahlUI15.ratingValue"),
    "عين_تقييم": (2, 2, "SahlUI15.setRating"),
    "set_rating": (2, 2, "SahlUI15.setRating"),
    "قيمة_كمية": (1, 1, "SahlUI15.stepperValue"),
    "stepper_value": (1, 1, "SahlUI15.stepperValue"),
    "عين_كمية": (2, 2, "SahlUI15.setStepper"),
    "set_stepper": (2, 2, "SahlUI15.setStepper"),
    "قيمة_منزلق": (1, 1, "SahlUI15.sliderValue"),
    "slider_value": (1, 1, "SahlUI15.sliderValue"),
    "عين_منزلق": (2, 2, "SahlUI15.setSlider"),
    "set_slider": (2, 2, "SahlUI15.setSlider"),
    "قيمة_مربع": (1, 1, "SahlUI15.checkboxValue"),
    "checkbox_value": (1, 1, "SahlUI15.checkboxValue"),
    "عين_مربع": (2, 2, "SahlUI15.setCheckbox"),
    "set_checkbox": (2, 2, "SahlUI15.setCheckbox"),
    "قيمة_اختيار": (1, 1, "SahlUI15.radioValue"),
    "radio_value": (1, 1, "SahlUI15.radioValue"),
    "عين_اختيار": (2, 2, "SahlUI15.setRadio"),
    "set_radio": (2, 2, "SahlUI15.setRadio"),
    "قيمة_منسدلة": (1, 1, "SahlUI15.dropdownValue"),
    "dropdown_value": (1, 1, "SahlUI15.dropdownValue"),
    "عين_منسدلة": (2, 2, "SahlUI15.setDropdown"),
    "set_dropdown": (2, 2, "SahlUI15.setDropdown"),
    "قيمة_رقائق": (1, 1, "SahlUI15.chipsValue"),
    "chips_value": (1, 1, "SahlUI15.chipsValue"),
    "عين_رقائق": (2, 2, "SahlUI15.setChips"),
    "set_chips": (2, 2, "SahlUI15.setChips"),
    "قيمة_حقل_موسوم": (1, 1, "SahlUI15.labeledValue"),
    "labeled_value": (1, 1, "SahlUI15.labeledValue"),
    "عين_قيمة_موسوم": (2, 2, "SahlUI15.setLabeledValue"),
    "set_labeled_value": (2, 2, "SahlUI15.setLabeledValue"),
    "عين_خطأ_حقل": (2, 2, "SahlUI15.setFieldError"),
    "set_field_error": (2, 2, "SahlUI15.setFieldError"),
    "امسح_خطأ_حقل": (1, 1, "SahlUI15.clearFieldError"),
    "clear_field_error": (1, 1, "SahlUI15.clearFieldError"),
    "خطأ_حقل": (1, 1, "SahlUI15.fieldError"),
    "field_error": (1, 1, "SahlUI15.fieldError"),
    "تحقق_قيمة": (2, 2, "SahlUI15.validateValue"),
    "validate_value": (2, 2, "SahlUI15.validateValue"),
    "تحقق_نموذج": (1, 1, "SahlUI15.validateForm"),
    "validate_form": (1, 1, "SahlUI15.validateForm"),
    "تنبيه_إجراء": (2, 3, "SahlUI15.snackbar"),
    "snackbar": (2, 3, "SahlUI15.snackbar"),
    "حرك_عنصر": (2, 3, "SahlUI15.animateElement"),
    "animate_element": (2, 3, "SahlUI15.animateElement"),
    "حرك_أبناء": (1, 2, "SahlUI15.staggerChildren"),
    "stagger_children": (1, 2, "SahlUI15.staggerChildren"),
    "انتقال_صفحة": (1, 1, "SahlUI15.pageTransition"),
    "page_transition": (1, 1, "SahlUI15.pageTransition"),
    "انتقال_الصفحة_الحالي": (0, 0, "SahlUI15.currentTransition"),
    "current_transition": (0, 0, "SahlUI15.currentTransition"),
    "سمة_مخصصة": (1, 1, "SahlUI15.customTheme"),
    "custom_theme": (1, 1, "SahlUI15.customTheme"),
    "مواصفة_زجاج": (1, 1, "SahlUI15.glassPreset"),
    "glass_preset": (1, 1, "SahlUI15.glassPreset"),
    "حجم_خط": (2, 2, "SahlUI15.setFontSize"),
    "set_font_size": (2, 2, "SahlUI15.setFontSize"),
    "تباعد_أسطر": (2, 2, "SahlUI15.setLineSpacing"),
    "set_line_spacing": (2, 2, "SahlUI15.setLineSpacing"),
    "وزن_خط": (2, 2, "SahlUI15.setFontWeight"),
    "set_font_weight": (2, 2, "SahlUI15.setFontWeight"),
    "عين_حلقة_تقدم": (2, 2, "SahlUI15.setProgressRing"),
    "set_progress_ring": (2, 2, "SahlUI15.setProgressRing"),
    "حدث_قائمة_غنية": (2, 2, "SahlUI15.updateRichList"),
    "update_rich_list": (2, 2, "SahlUI15.updateRichList"),
    "مكونات_واجهة": (0, 0, "SahlUI15.uiComponents"),
    "ui_components": (0, 0, "SahlUI15.uiComponents"),
}
# محتاجة حاوية (codegen بيمرر الحاوية الحالية أول معامل)
WAVE15_CONTAINER = {
    "حقل_موسوم": "SahlUI15.labeledField",
    "labeled_field": "SahlUI15.labeledField",
    "اختيار_مقسم": "SahlUI15.segmented",
    "segmented": "SahlUI15.segmented",
    "تقييم_نجوم": "SahlUI15.rating",
    "rating_stars": "SahlUI15.rating",
    "عداد_كمية": "SahlUI15.stepper",
    "quantity_stepper": "SahlUI15.stepper",
    "منزلق": "SahlUI15.slider",
    "slider": "SahlUI15.slider",
    "مربع_اختيار": "SahlUI15.checkbox",
    "checkbox": "SahlUI15.checkbox",
    "اختيار_واحد": "SahlUI15.radioGroup",
    "radio_group": "SahlUI15.radioGroup",
    "قائمة_منسدلة": "SahlUI15.dropdown",
    "dropdown": "SahlUI15.dropdown",
    "رقائق_اختيار": "SahlUI15.multiChips",
    "multi_chips": "SahlUI15.multiChips",
    "حالة_فارغة": "SahlUI15.emptyState",
    "empty_state": "SahlUI15.emptyState",
    "حالة_خطأ": "SahlUI15.errorState",
    "error_state": "SahlUI15.errorState",
    "هيكل_تحميل": "SahlUI15.skeleton",
    "skeleton": "SahlUI15.skeleton",
    "بطاقة_إحصائية": "SahlUI15.statCard",
    "stat_card": "SahlUI15.statCard",
    "حلقة_تقدم": "SahlUI15.progressRing",
    "progress_ring": "SahlUI15.progressRing",
    "خط_زمني": "SahlUI15.timeline",
    "timeline": "SahlUI15.timeline",
    "قابل_للطي": "SahlUI15.accordion",
    "accordion": "SahlUI15.accordion",
    "معرض_أفقي": "SahlUI15.carousel",
    "carousel": "SahlUI15.carousel",
    "قائمة_غنية": "SahlUI15.richList",
    "rich_list": "SahlUI15.richList",
    "عنوان_قسم": "SahlUI15.sectionHeader",
    "section_header": "SahlUI15.sectionHeader",
    "مؤشر_خطوات": "SahlUI15.stepIndicator",
    "step_indicator": "SahlUI15.stepIndicator",
    "مجموعة_صور_رمزية": "SahlUI15.avatarStack",
    "avatar_stack": "SahlUI15.avatarStack",
    "تقدم_مقسم": "SahlUI15.segmentedProgress",
    "segmented_progress": "SahlUI15.segmentedProgress",
    "زر_عائم": "SahlUI15.fab",
    "fab": "SahlUI15.fab",
    "ترويسة_صفحة": "SahlUI15.pageHeader",
    "page_header": "SahlUI15.pageHeader",
}
UI_COMPONENTS = sorted({k for k in WAVE15_CONTAINER
                        if not k.isascii()})


def _literal(node):
    kind = node[0]
    if kind in ("num", "str", "bool"):
        return node[1]
    if kind == "null":
        return None
    if kind == "list":
        vals = [_literal(i) for i in node[1]]
        return _MISSING if _MISSING in vals else vals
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


def check_wave15(stmts, errors):
    """فحص دلالي: قواعد تحقق/وصفات/سمات/حركات حرفية."""
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                try:
                    if name in ("تحقق_قيمة", "validate_value") \
                            and len(args) >= 2:
                        rules = _literal(args[1])
                        if rules is not _MISSING:
                            if not isinstance(rules, list):
                                raise SahlError(
                                    "تحقق_قيمة بتاخد قائمة قواعد: "
                                    "[\"مطلوب\"، \"بريد\"]", node[3])
                            for r in rules:
                                parse_rule(r, node[3])
                    elif name in ("مواصفة_زجاج", "glass_preset") \
                            and args and args[0][0] == "str":
                        glass_preset(args[0][1], node[3])
                    elif name in ("سمة_مخصصة", "custom_theme") and args:
                        spec = _literal(args[0])
                        if spec is not _MISSING:
                            validate_custom_theme(spec, node[3])
                    elif name in ("حرك_عنصر", "animate_element") \
                            and len(args) >= 2 and args[1][0] == "str" \
                            and args[1][1] not in ANIM_KINDS:
                        raise SahlError(
                            f"حركة مش معروفة «{args[1][1]}» — المتاح: "
                            "ظهور، انزلاق، نبض، تكبير، دوران، اهتزاز",
                            node[3])
                    elif name in ("انتقال_صفحة", "page_transition") \
                            and args and args[0][0] == "str" \
                            and args[0][1] not in TRANSITIONS:
                        raise SahlError(
                            f"انتقال صفحة مش معروف «{args[0][1]}» — "
                            "المتاح: ظهور، انزلاق، تكبير، بدون", node[3])
                    elif name in ("اختيار_مقسم", "segmented",
                                  "اختيار_واحد", "radio_group",
                                  "رقائق_اختيار", "multi_chips") and args:
                        opts = _literal(args[0])
                        if opts is not _MISSING:
                            validate_options(opts, name, node[3])
                except SahlError as exc:
                    errors.append(exc)


def make_wave15_builtins(out=None, call_value=None):
    """دوال المفسر: حالة حقيقية للمكونات + معاينة نصية صادقة."""
    state = {"transition": "ظهور", "theme": {}}

    def arity(a, lo, hi, name, line):
        if not lo <= len(a) <= hi:
            want = str(lo) if lo == hi else f"{lo}..{hi}"
            raise SahlError(
                f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(a)}", line)

    def show(text):
        if out is not None:
            print(text, file=out)

    def handle(kind, **kw):
        h = {"__ui15": kind}
        h.update(kw)
        return h

    def as_handle(v, kind, name, line):
        if isinstance(v, dict) and v.get("__ui15") == kind:
            return v
        raise SahlError(
            f"«{name}» محتاجة مكون {kind} من دالة إنشائه", line)

    def fire(h, value, line):
        cb = h.get("__cb")
        if cb is not None and call_value is not None:
            call_value(cb, [value], line)

    def split_cb(a):
        """آخر معامل دالة لو مش قيمة أساسية (قاموس/قائمة/نص/رقم/منطقي)."""
        if a and not isinstance(a[-1], (str, int, float, bool, list,
                                        dict, type(None))):
            return a[:-1], a[-1]
        return a, None

    # ---------- نماذج ----------
    def b_labeled(a, line):
        arity(a, 1, 3, "حقل_موسوم", line)
        label = _text(a[0])
        hint = _text(a[1]) if len(a) > 1 else ""
        opts = a[2] if len(a) > 2 and isinstance(a[2], dict) else {}
        show(f"[حقل: {label}]")
        return handle("حقل_موسوم", label=label, hint=hint,
                      value=_text(opts.get("قيمة", opts.get("value", ""))),
                      helper=_text(opts.get("مساعدة",
                                            opts.get("helper", ""))),
                      error="", secret=bool(opts.get(
                          "سري", opts.get("secret", False))))

    def b_segmented(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "اختيار_مقسم", line)
        opts = validate_options(a[0], "اختيار_مقسم", line)
        sel = _text(a[1]) if len(a) > 1 else opts[0]
        if sel not in opts:
            raise SahlError(
                f"«{sel}» مش من خيارات اختيار_مقسم: {'، '.join(opts)}",
                line)
        show(f"[مقسم: {' | '.join(opts)} = {sel}]")
        return handle("اختيار_مقسم", options=opts, value=sel, __cb=cb)

    def b_rating(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 2, "تقييم_نجوم", line)
        value = int(_num(a[0])) if a else 0
        maximum = int(_num(a[1])) if len(a) > 1 else 5
        if not 1 <= maximum <= 10:
            raise SahlError("تقييم_نجوم أقصاها من 1 لـ10", line)
        value = max(0, min(maximum, value))
        show(f"[تقييم: {value}/{maximum}]")
        return handle("تقييم_نجوم", value=value, max=maximum, __cb=cb)

    def b_stepper(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 3, "عداد_كمية", line)
        value = _num(a[0]) if a else 1
        lo = _num(a[1]) if len(a) > 1 else 0
        hi = _num(a[2]) if len(a) > 2 else 99
        if hi < lo:
            raise SahlError("عداد_كمية: الأقصى أصغر من الأدنى", line)
        value = max(lo, min(hi, value))
        show(f"[كمية: {_text(value)}]")
        return handle("عداد_كمية", value=_int_like(value),
                      min=_int_like(lo), max=_int_like(hi), __cb=cb)

    def b_slider(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 4, "منزلق", line)
        label = _text(a[0])
        lo = _num(a[1]) if len(a) > 1 else 0
        hi = _num(a[2]) if len(a) > 2 else 100
        value = _num(a[3]) if len(a) > 3 else lo
        if hi <= lo:
            raise SahlError("منزلق: الأقصى لازم يكون أكبر من الأدنى", line)
        value = max(lo, min(hi, value))
        show(f"[منزلق {label}: {_text(value)}]")
        return handle("منزلق", label=label, value=_int_like(value),
                      min=_int_like(lo), max=_int_like(hi), __cb=cb)

    def b_checkbox(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "مربع_اختيار", line)
        checked = bool(a[1]) if len(a) > 1 else False
        show(f"[مربع: {_text(a[0])} = {'صح' if checked else 'غلط'}]")
        return handle("مربع_اختيار", label=_text(a[0]), value=checked,
                      __cb=cb)

    def b_radio(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "اختيار_واحد", line)
        opts = validate_options(a[0], "اختيار_واحد", line)
        sel = _text(a[1]) if len(a) > 1 else opts[0]
        if sel not in opts:
            raise SahlError(
                f"«{sel}» مش من خيارات اختيار_واحد: {'، '.join(opts)}",
                line)
        show(f"[اختيار واحد: {sel}]")
        return handle("اختيار_واحد", options=opts, value=sel, __cb=cb)

    def b_dropdown(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "قائمة_منسدلة", line)
        opts = validate_options(a[1], "قائمة_منسدلة", line)
        sel = _text(a[2]) if len(a) > 2 else opts[0]
        if sel not in opts:
            raise SahlError(
                f"«{sel}» مش من خيارات قائمة_منسدلة: {'، '.join(opts)}",
                line)
        show(f"[منسدلة {_text(a[0])}: {sel}]")
        return handle("قائمة_منسدلة", label=_text(a[0]), options=opts,
                      value=sel, __cb=cb)

    def b_chips(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "رقائق_اختيار", line)
        opts = validate_options(a[0], "رقائق_اختيار", line)
        sel = validate_options(a[1], "رقائق_اختيار", line,
                               allow_empty=True) if len(a) > 1 else []
        bad = [s for s in sel if s not in opts]
        if bad:
            raise SahlError(
                f"«{bad[0]}» مش من خيارات رقائق_اختيار", line)
        show(f"[رقائق: {', '.join(sel)}]")
        return handle("رقائق_اختيار", options=opts, value=list(sel),
                      __cb=cb)

    # ---------- حالات وعرض ----------
    def b_empty(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "حالة_فارغة", line)
        show(f"[فارغ: {_text(a[1])}]")
        return handle("حالة_فارغة", icon=_text(a[0]), title=_text(a[1]),
                      desc=_text(a[2]) if len(a) > 2 else "",
                      action=_text(a[3]) if len(a) > 3 else "", __cb=cb)

    def b_error_state(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "حالة_خطأ", line)
        show(f"[خطأ: {_text(a[0])}]")
        return handle("حالة_خطأ", title=_text(a[0]),
                      desc=_text(a[1]) if len(a) > 1 else "",
                      action=_text(a[2]) if len(a) > 2 else "حاول تاني",
                      __cb=cb)

    def b_skeleton(a, line):
        arity(a, 0, 1, "هيكل_تحميل", line)
        lines = int(_num(a[0])) if a else 3
        lines = max(1, min(8, lines))
        show(f"[هيكل تحميل: {lines} سطور]")
        return handle("هيكل_تحميل", lines=lines)

    def b_stat(a, line):
        arity(a, 2, 4, "بطاقة_إحصائية", line)
        show(f"[إحصائية {_text(a[0])}: {_text(a[1])}]")
        return handle("بطاقة_إحصائية", label=_text(a[0]),
                      value=_text(a[1]),
                      delta=_text(a[2]) if len(a) > 2 else "",
                      icon=_text(a[3]) if len(a) > 3 else "")

    def b_ring(a, line):
        arity(a, 1, 2, "حلقة_تقدم", line)
        pct = max(0, min(100, _num(a[0])))
        show(f"[حلقة تقدم: {_text(pct)}٪]")
        return handle("حلقة_تقدم", value=_int_like(pct),
                      label=_text(a[1]) if len(a) > 1 else "")

    def _items(a, name, line):
        if not isinstance(a, (list, tuple)):
            raise SahlError(f"«{name}» محتاجة قائمة عناصر", line)
        out = []
        for it in a:
            if isinstance(it, dict):
                out.append({str(k): v for k, v in it.items()})
            else:
                out.append({"عنوان": _text(it)})
        return out

    def b_timeline(a, line):
        arity(a, 1, 1, "خط_زمني", line)
        events = _items(a[0], "خط_زمني", line)
        show(f"[خط زمني: {len(events)} حدث]")
        return handle("خط_زمني", events=events)

    def b_accordion(a, line):
        arity(a, 2, 3, "قابل_للطي", line)
        show(f"[قابل للطي: {_text(a[0])}]")
        return handle("قابل_للطي", title=_text(a[0]), body=_text(a[1]),
                      open=bool(a[2]) if len(a) > 2 else False)

    def b_carousel(a, line):
        arity(a, 1, 1, "معرض_أفقي", line)
        items = _items(a[0], "معرض_أفقي", line)
        show(f"[معرض أفقي: {len(items)} بطاقة]")
        return handle("معرض_أفقي", items=items)

    def b_rich_list(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "قائمة_غنية", line)
        items = _items(a[0], "قائمة_غنية", line)
        show(f"[قائمة غنية: {len(items)} عنصر]")
        return handle("قائمة_غنية", items=items, __cb=cb)

    def b_section(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "عنوان_قسم", line)
        show(f"[قسم: {_text(a[0])}]")
        return handle("عنوان_قسم", title=_text(a[0]),
                      action=_text(a[1]) if len(a) > 1 else "", __cb=cb)

    def b_steps(a, line):
        arity(a, 2, 2, "مؤشر_خطوات", line)
        steps = validate_options(a[0], "مؤشر_خطوات", line)
        cur = max(0, min(len(steps) - 1, int(_num(a[1]))))
        show(f"[خطوات: {cur + 1}/{len(steps)} {steps[cur]}]")
        return handle("مؤشر_خطوات", steps=steps, value=cur)

    def b_avatars(a, line):
        arity(a, 1, 1, "مجموعة_صور_رمزية", line)
        names = validate_options(a[0], "مجموعة_صور_رمزية", line,
                                 allow_empty=True)
        show(f"[صور رمزية: {len(names)}]")
        return handle("مجموعة_صور_رمزية", names=names)

    def b_seg_progress(a, line):
        arity(a, 1, 1, "تقدم_مقسم", line)
        if not isinstance(a[0], (list, tuple)) or not a[0]:
            raise SahlError("تقدم_مقسم محتاج قائمة نسب", line)
        vals = [max(0, min(100, _num(v))) for v in a[0]]
        show(f"[تقدم مقسم: {len(vals)} أجزاء]")
        return handle("تقدم_مقسم", values=[_int_like(v) for v in vals])

    def b_fab(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "زر_عائم", line)
        show(f"[زر عائم: {_text(a[1]) if len(a) > 1 else _text(a[0])}]")
        return handle("زر_عائم", icon=_text(a[0]),
                      label=_text(a[1]) if len(a) > 1 else "", __cb=cb)

    def b_header(a, line):
        arity(a, 1, 3, "ترويسة_صفحة", line)
        show(f"[ترويسة: {_text(a[0])}]")
        return handle("ترويسة_صفحة", title=_text(a[0]),
                      subtitle=_text(a[1]) if len(a) > 1 else "",
                      icon=_text(a[2]) if len(a) > 2 else "")

    # ---------- قيم/تعيين ----------
    def getter(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], kind, name, line)
            v = h.get("value")
            return list(v) if isinstance(v, list) else v
        return fn

    def setter(kind, name, convert):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], kind, name, line)
            value = convert(h, a[1], line)
            changed = h.get("value") != value
            h["value"] = value
            if changed:
                fire(h, list(value) if isinstance(value, list) else value,
                     line)
            return list(value) if isinstance(value, list) else value
        return fn

    def conv_option(h, v, line):
        sel = _text(v)
        if sel not in h["options"]:
            raise SahlError(
                f"«{sel}» مش من الخيارات: {'، '.join(h['options'])}", line)
        return sel

    def conv_chips(h, v, line):
        sel = validate_options(v, "عين_رقائق", line, allow_empty=True)
        bad = [s for s in sel if s not in h["options"]]
        if bad:
            raise SahlError(f"«{bad[0]}» مش من خيارات رقائق_اختيار", line)
        return sel

    def b_snackbar(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "تنبيه_إجراء", line)
        show(f"[تنبيه: {_text(a[0])} — {_text(a[1])}]")
        return True

    def b_animate(a, line):
        arity(a, 2, 3, "حرك_عنصر", line)
        kind = _text(a[1])
        if kind not in ANIM_KINDS:
            raise SahlError(
                f"حركة مش معروفة «{kind}» — المتاح: ظهور، انزلاق، "
                "نبض، تكبير، دوران، اهتزاز", line)
        return a[0]

    def b_transition(a, line):
        arity(a, 1, 1, "انتقال_صفحة", line)
        kind = _text(a[0])
        if kind not in TRANSITIONS:
            raise SahlError(
                f"انتقال صفحة مش معروف «{kind}» — المتاح: ظهور، "
                "انزلاق، تكبير، بدون", line)
        state["transition"] = kind
        return kind

    def b_theme(a, line):
        arity(a, 1, 1, "سمة_مخصصة", line)
        applied = validate_custom_theme(a[0], line)
        state["theme"] = applied
        return dict(applied)

    def b_font_size(a, line):
        arity(a, 2, 2, "حجم_خط", line)
        size = _num(a[1])
        if not 8 <= size <= 72:
            raise SahlError("حجم_خط من 8 لـ72", line)
        if isinstance(a[0], dict):
            a[0]["__font_size"] = _int_like(size)
        return a[0]

    def b_line_spacing(a, line):
        arity(a, 2, 2, "تباعد_أسطر", line)
        mult = _num(a[1])
        if not 1 <= mult <= 3:
            raise SahlError("تباعد_أسطر من 1 لـ3", line)
        if isinstance(a[0], dict):
            a[0]["__line_spacing"] = mult
        return a[0]

    def b_font_weight(a, line):
        arity(a, 2, 2, "وزن_خط", line)
        w = _text(a[1])
        if w not in ("عريض", "عادي", "bold", "regular"):
            raise SahlError("وزن_خط: عريض أو عادي", line)
        if isinstance(a[0], dict):
            a[0]["__font_weight"] = "عريض" if w in ("عريض", "bold") \
                else "عادي"
        return a[0]

    def b_set_ring(a, line):
        arity(a, 2, 2, "عين_حلقة_تقدم", line)
        h = as_handle(a[0], "حلقة_تقدم", "عين_حلقة_تقدم", line)
        h["value"] = _int_like(max(0, min(100, _num(a[1]))))
        return h["value"]

    def b_update_rich(a, line):
        arity(a, 2, 2, "حدث_قائمة_غنية", line)
        h = as_handle(a[0], "قائمة_غنية", "حدث_قائمة_غنية", line)
        h["items"] = _items(a[1], "حدث_قائمة_غنية", line)
        return len(h["items"])

    def b_set_error(a, line):
        arity(a, 2, 2, "عين_خطأ_حقل", line)
        h = as_handle(a[0], "حقل_موسوم", "عين_خطأ_حقل", line)
        h["error"] = _text(a[1])
        return h["error"]

    fns = {
        "حقل_موسوم": b_labeled, "labeled_field": b_labeled,
        "اختيار_مقسم": b_segmented, "segmented": b_segmented,
        "تقييم_نجوم": b_rating, "rating_stars": b_rating,
        "عداد_كمية": b_stepper, "quantity_stepper": b_stepper,
        "منزلق": b_slider, "slider": b_slider,
        "مربع_اختيار": b_checkbox, "checkbox": b_checkbox,
        "اختيار_واحد": b_radio, "radio_group": b_radio,
        "قائمة_منسدلة": b_dropdown, "dropdown": b_dropdown,
        "رقائق_اختيار": b_chips, "multi_chips": b_chips,
        "حالة_فارغة": b_empty, "empty_state": b_empty,
        "حالة_خطأ": b_error_state, "error_state": b_error_state,
        "هيكل_تحميل": b_skeleton, "skeleton": b_skeleton,
        "بطاقة_إحصائية": b_stat, "stat_card": b_stat,
        "حلقة_تقدم": b_ring, "progress_ring": b_ring,
        "خط_زمني": b_timeline, "timeline": b_timeline,
        "قابل_للطي": b_accordion, "accordion": b_accordion,
        "معرض_أفقي": b_carousel, "carousel": b_carousel,
        "قائمة_غنية": b_rich_list, "rich_list": b_rich_list,
        "عنوان_قسم": b_section, "section_header": b_section,
        "مؤشر_خطوات": b_steps, "step_indicator": b_steps,
        "مجموعة_صور_رمزية": b_avatars, "avatar_stack": b_avatars,
        "تقدم_مقسم": b_seg_progress, "segmented_progress": b_seg_progress,
        "زر_عائم": b_fab, "fab": b_fab,
        "ترويسة_صفحة": b_header, "page_header": b_header,
        "قيمة_مقسم": getter("اختيار_مقسم", "قيمة_مقسم"),
        "segmented_value": getter("اختيار_مقسم", "قيمة_مقسم"),
        "عين_مقسم": setter("اختيار_مقسم", "عين_مقسم", conv_option),
        "set_segmented": setter("اختيار_مقسم", "عين_مقسم", conv_option),
        "قيمة_تقييم": getter("تقييم_نجوم", "قيمة_تقييم"),
        "rating_value": getter("تقييم_نجوم", "قيمة_تقييم"),
        "عين_تقييم": setter("تقييم_نجوم", "عين_تقييم",
                            lambda h, v, line: max(
                                0, min(h["max"], int(_num(v))))),
        "set_rating": setter("تقييم_نجوم", "عين_تقييم",
                             lambda h, v, line: max(
                                 0, min(h["max"], int(_num(v))))),
        "قيمة_كمية": getter("عداد_كمية", "قيمة_كمية"),
        "stepper_value": getter("عداد_كمية", "قيمة_كمية"),
        "عين_كمية": setter("عداد_كمية", "عين_كمية",
                           lambda h, v, line: _int_like(max(
                               h["min"], min(h["max"], _num(v))))),
        "set_stepper": setter("عداد_كمية", "عين_كمية",
                              lambda h, v, line: _int_like(max(
                                  h["min"], min(h["max"], _num(v))))),
        "قيمة_منزلق": getter("منزلق", "قيمة_منزلق"),
        "slider_value": getter("منزلق", "قيمة_منزلق"),
        "عين_منزلق": setter("منزلق", "عين_منزلق",
                            lambda h, v, line: _int_like(max(
                                h["min"], min(h["max"], _num(v))))),
        "set_slider": setter("منزلق", "عين_منزلق",
                             lambda h, v, line: _int_like(max(
                                 h["min"], min(h["max"], _num(v))))),
        "قيمة_مربع": getter("مربع_اختيار", "قيمة_مربع"),
        "checkbox_value": getter("مربع_اختيار", "قيمة_مربع"),
        "عين_مربع": setter("مربع_اختيار", "عين_مربع",
                           lambda h, v, line: bool(v)),
        "set_checkbox": setter("مربع_اختيار", "عين_مربع",
                               lambda h, v, line: bool(v)),
        "قيمة_اختيار": getter("اختيار_واحد", "قيمة_اختيار"),
        "radio_value": getter("اختيار_واحد", "قيمة_اختيار"),
        "عين_اختيار": setter("اختيار_واحد", "عين_اختيار", conv_option),
        "set_radio": setter("اختيار_واحد", "عين_اختيار", conv_option),
        "قيمة_منسدلة": getter("قائمة_منسدلة", "قيمة_منسدلة"),
        "dropdown_value": getter("قائمة_منسدلة", "قيمة_منسدلة"),
        "عين_منسدلة": setter("قائمة_منسدلة", "عين_منسدلة", conv_option),
        "set_dropdown": setter("قائمة_منسدلة", "عين_منسدلة", conv_option),
        "قيمة_رقائق": getter("رقائق_اختيار", "قيمة_رقائق"),
        "chips_value": getter("رقائق_اختيار", "قيمة_رقائق"),
        "عين_رقائق": setter("رقائق_اختيار", "عين_رقائق", conv_chips),
        "set_chips": setter("رقائق_اختيار", "عين_رقائق", conv_chips),
        "قيمة_حقل_موسوم": getter("حقل_موسوم", "قيمة_حقل_موسوم"),
        "labeled_value": getter("حقل_موسوم", "قيمة_حقل_موسوم"),
        "عين_قيمة_موسوم": setter("حقل_موسوم", "عين_قيمة_موسوم",
                                 lambda h, v, line: _text(v)),
        "set_labeled_value": setter("حقل_موسوم", "عين_قيمة_موسوم",
                                    lambda h, v, line: _text(v)),
        "عين_خطأ_حقل": b_set_error, "set_field_error": b_set_error,
        "امسح_خطأ_حقل": lambda a, line: (
            arity(a, 1, 1, "امسح_خطأ_حقل", line),
            as_handle(a[0], "حقل_موسوم", "امسح_خطأ_حقل",
                      line).update(error=""), "")[-1],
        "clear_field_error": lambda a, line: (
            as_handle(a[0], "حقل_موسوم", "امسح_خطأ_حقل",
                      line).update(error=""), "")[-1],
        "خطأ_حقل": lambda a, line: as_handle(
            a[0], "حقل_موسوم", "خطأ_حقل", line).get("error", ""),
        "field_error": lambda a, line: as_handle(
            a[0], "حقل_موسوم", "خطأ_حقل", line).get("error", ""),
        "تحقق_قيمة": lambda a, line: (
            arity(a, 2, 2, "تحقق_قيمة", line),
            validate_value(a[0], a[1], line))[-1],
        "validate_value": lambda a, line: validate_value(a[0], a[1], line),
        "تحقق_نموذج": lambda a, line: (
            arity(a, 1, 1, "تحقق_نموذج", line),
            validate_form(a[0], line))[-1],
        "validate_form": lambda a, line: validate_form(a[0], line),
        "تنبيه_إجراء": b_snackbar, "snackbar": b_snackbar,
        "حرك_عنصر": b_animate, "animate_element": b_animate,
        "حرك_أبناء": lambda a, line: (
            arity(a, 1, 2, "حرك_أبناء", line), a[0])[-1],
        "stagger_children": lambda a, line: a[0],
        "انتقال_صفحة": b_transition, "page_transition": b_transition,
        "انتقال_الصفحة_الحالي": lambda a, line: state["transition"],
        "current_transition": lambda a, line: state["transition"],
        "سمة_مخصصة": b_theme, "custom_theme": b_theme,
        "مواصفة_زجاج": lambda a, line: (
            arity(a, 1, 1, "مواصفة_زجاج", line),
            glass_preset(a[0], line))[-1],
        "glass_preset": lambda a, line: glass_preset(a[0], line),
        "حجم_خط": b_font_size, "set_font_size": b_font_size,
        "تباعد_أسطر": b_line_spacing, "set_line_spacing": b_line_spacing,
        "وزن_خط": b_font_weight, "set_font_weight": b_font_weight,
        "عين_حلقة_تقدم": b_set_ring, "set_progress_ring": b_set_ring,
        "حدث_قائمة_غنية": b_update_rich,
        "update_rich_list": b_update_rich,
        "مكونات_واجهة": lambda a, line: list(UI_COMPONENTS),
        "ui_components": lambda a, line: list(UI_COMPONENTS),
    }
    return fns
