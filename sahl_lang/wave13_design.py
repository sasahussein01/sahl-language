"""موجة 13 (تصميم غني): زجاج سائل، تدرجات، حزم خطوط.

الدلالات هنا هي نفس دلالات runtime/com/sahl/runtime/SahlDesign.java:
- «زجاج_سائل» كتلة أو تطبيق على عنصر: شفافية حقيقية + حدود متدرجة +
  لمعة متحركة + ظل. الضبابية الخلفية الحقيقية في الـAPK بلقطة من
  الخلفية ورا العنصر وRenderEffect على API 31+ بس؛ تحت كده أو من
  غير ضبابية بيبقى زجاج شفاف من غير ادعاء blur (يدعم_ضبابية_زجاج()).
- «خلفية_متدرجة/بطاقة_متدرجة/زر_متدرج/زر_زجاجي» تدرجات بألوان
  واتجاه، والافتراضي من توكنات التدرج الهادية.
- «حزمة_خط» أنماط مسماة من assets/fonts مع بديل آمن لو ملف ناقص.
المفسر بيتحقق من المواصفات ويرجع قيم رمزية صادقة (مفيش رسم عنده).
"""
import os
import re

from .ast_utils import stmt_exprs, stmt_line, walk_exprs, walk_stmts
from .errors import SahlError

_HEX = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")

# مفاتيح مواصفة الزجاج/التدرج: عربي -> (إنجليزي، نوع، أدنى، أقصى)
GLASS_SPEC = {
    "شفافية": ("opacity", "num", 0.05, 0.95),
    "ضبابية": ("blur", "num", 0, 64),
    "حواف": ("radius", "num", 0, 96),
    "ظل": ("shadow", "num", 0, 32),
    "لمعة": ("sheen", "num", 0, 1),
    "سمك_حدود": ("border_width", "num", 0, 8),
    "حشوة": ("padding", "num", 0, 64),
    "لون": ("tint", "color", None, None),
    "لون_حدود": ("border_color", "color", None, None),
    "حركة": ("animated", "bool", None, None),
    "ضغط": ("press", "bool", None, None),
}
GRADIENT_SPEC = {
    "ألوان": ("colors", "colors", None, None),
    "اتجاه": ("direction", "direction", None, None),
    "زاوية": ("angle", "num", 0, 360),
    "حواف": ("radius", "num", 0, 999),
    "ظل": ("shadow", "num", 0, 32),
    "حدود": ("stroke", "color", None, None),
    "سمك_حدود": ("border_width", "num", 0, 8),
    "حشوة": ("padding", "num", 0, 64),
    "نص": ("text_color", "color", None, None),
}
_SPEC_ALIASES = {}
for _table in (GLASS_SPEC, GRADIENT_SPEC):
    for _ar, (_en, *_rest) in _table.items():
        _SPEC_ALIASES[_ar] = _ar
        _SPEC_ALIASES[_en] = _ar
_SPEC_ALIASES.update({
    "alpha": "شفافية", "blur_radius": "ضبابية", "elevation": "ظل",
    "highlight": "لمعة", "tint_color": "لون", "orientation": "اتجاه",
    "stroke_color": "حدود", "color": "نص",
})
DIRECTIONS = ("قطري", "قطري_عكسي", "أفقي", "عمودي", "يمين", "يسار",
              "تحت", "فوق", "diagonal", "diagonal_reverse", "horizontal",
              "vertical", "right", "left", "down", "up",
              "tl_br", "tr_bl", "left_right", "top_bottom")

FONT_STYLES = {
    "عادي": "regular", "نص": "regular", "regular": "regular",
    "body": "regular",
    "عريض": "bold", "bold": "bold",
    "عنوان": "title", "title": "title", "heading": "title",
    "كبير": "display", "display": "display",
    "تعليق": "caption", "caption": "caption",
    "زر": "button", "button": "button",
    "أحادي": "mono", "احادي": "mono", "mono": "mono",
}
FONT_STYLE_AR = {"regular": "عادي", "bold": "عريض", "title": "عنوان",
                 "display": "كبير", "caption": "تعليق", "button": "زر",
                 "mono": "أحادي"}


def _text(v):
    if v is None:
        return ""
    if v is True:
        return "صح"
    if v is False:
        return "غلط"
    return str(v)


def validate_colors(value, name="تدرج", line=None):
    if not isinstance(value, (list, tuple)) or not 2 <= len(value) <= 6:
        raise SahlError(
            f"«{name}» ألوانه قائمة من لونين لستة: "
            f"[\"#256B57\"، \"#4E8A74\"]", line)
    out = []
    for c in value:
        if not isinstance(c, str) or not _HEX.match(c.strip()):
            raise SahlError(
                f"لون تدرج لازم يكون #RRGGBB، جاله {c!r}", line)
        out.append(c.strip().upper())
    return out


def validate_design_spec(spec, kind="glass", line=None):
    """يتحقق من قاموس مواصفة ويرجعه بمفاتيح عربية وقيم مضبوطة."""
    if spec is None:
        return {}
    if not isinstance(spec, dict):
        raise SahlError(
            "مواصفة التصميم قاموس: {\"شفافية\": 0.55، \"ضبابية\": 18}"
            if kind == "glass" else
            "مواصفة التدرج قاموس: {\"ألوان\": [\"#256B57\"، \"#4E8A74\"]، "
            "\"اتجاه\": \"قطري\"}", line)
    table = GLASS_SPEC if kind == "glass" else GRADIENT_SPEC
    out = {}
    for key, value in spec.items():
        ar = _SPEC_ALIASES.get(str(key).strip())
        if ar is None or ar not in table:
            raise SahlError(
                f"مفتاح مواصفة مش معروف «{key}» — المتاح: "
                f"{'، '.join(table)}", line)
        _en, typ, lo, hi = table[ar]
        if typ == "num":
            if not isinstance(value, (int, float)) \
                    or isinstance(value, bool):
                raise SahlError(
                    f"«{ar}» رقم بين {lo} و{hi}، جاله {value!r}", line)
            value = max(lo, min(hi, value))
        elif typ == "color":
            if not isinstance(value, str) or not _HEX.match(value.strip()):
                raise SahlError(
                    f"«{ar}» لون #RRGGBB، جاله {value!r}", line)
            value = value.strip().upper()
        elif typ == "bool":
            if not isinstance(value, bool):
                raise SahlError(f"«{ar}» صح أو غلط، جاله {value!r}", line)
        elif typ == "colors":
            value = validate_colors(value, line=line)
        elif typ == "direction":
            if _text(value) not in DIRECTIONS:
                raise SahlError(
                    f"اتجاه تدرج مش معروف «{value}» — المتاح: قطري، "
                    "أفقي، عمودي، قطري_عكسي", line)
            value = _text(value)
        out[ar] = value
    return out


def validate_font_pack(spec, line=None):
    """حزمة خط: قاموس نمط -> مسار أو {ملف، حجم، عريض}. يرجع موحد."""
    if not isinstance(spec, dict) or not spec:
        raise SahlError(
            "حزمة_خط بتاخد قاموس أنماط: حزمة_خط(\"هادي\"، "
            "{\"عادي\": \"fonts/plex.ttf\"، "
            "\"عنوان\": \"fonts/kufi.ttf\"})", line)
    out = {}
    for style, value in spec.items():
        canon = FONT_STYLES.get(str(style).strip())
        if canon is None:
            raise SahlError(
                f"نمط خط مش معروف «{style}» — المتاح: عادي، عريض، "
                "عنوان، كبير، تعليق، زر، أحادي", line)
        entry = {}
        if isinstance(value, str):
            entry["ملف"] = value.strip()
        elif isinstance(value, dict):
            for k, v in value.items():
                key = {"ملف": "ملف", "file": "ملف", "path": "ملف",
                       "حجم": "حجم", "size": "حجم",
                       "عريض": "عريض", "bold": "عريض",
                       "تباعد": "تباعد", "letter_spacing": "تباعد",
                       }.get(str(k).strip())
                if key is None:
                    raise SahlError(
                        f"مفتاح نمط خط مش معروف «{k}» — المتاح: "
                        "ملف، حجم، عريض، تباعد", line)
                entry[key] = v
            if not isinstance(entry.get("ملف"), str) \
                    or not entry["ملف"].strip():
                raise SahlError(
                    f"نمط «{style}» محتاج ملف خط في assets/fonts", line)
            entry["ملف"] = entry["ملف"].strip()
            if "حجم" in entry and (not isinstance(entry["حجم"], (int, float))
                                   or isinstance(entry["حجم"], bool)
                                   or not 8 <= entry["حجم"] <= 72):
                raise SahlError("حجم نمط الخط رقم من 8 لـ72", line)
        else:
            raise SahlError(
                f"نمط «{style}» مسار خط أو قاموس {{ملف، حجم}}", line)
        path = entry["ملف"]
        if ".." in path.replace("\\", "/").split("/"):
            raise SahlError(
                "مسار الخط لازم يكون جوه assets/fonts من غير «..»", line)
        out[FONT_STYLE_AR[canon]] = entry
    return out


# اسم سهل -> (أدنى، أقصى، دالة Java) — من غير حاوية
WAVE13_ARITY = {
    "زجاج_سائل": (1, 2, "SahlDesign.applyLiquidGlass"),
    "liquid_glass": (1, 2, "SahlDesign.applyLiquidGlass"),
    "خلفية_متدرجة": (0, 3, "SahlDesign.gradientBackground"),
    "gradient_background": (0, 3, "SahlDesign.gradientBackground"),
    "حزمة_خط": (1, 2, "SahlDesign.fontPack"),
    "font_pack": (1, 2, "SahlDesign.fontPack"),
    "طبق_خط": (2, 2, "SahlDesign.applyFontStyle"),
    "apply_font_style": (2, 2, "SahlDesign.applyFontStyle"),
    "حزم_خطوط": (0, 0, "SahlDesign.fontPacks"),
    "font_packs": (0, 0, "SahlDesign.fontPacks"),
    "حزمة_الخط_الحالية": (0, 0, "SahlDesign.currentFontPack"),
    "current_font_pack": (0, 0, "SahlDesign.currentFontPack"),
    "يدعم_ضبابية_زجاج": (0, 0, "SahlDesign.supportsGlassBlur"),
    "supports_glass_blur": (0, 0, "SahlDesign.supportsGlassBlur"),
}
# محتاجة حاوية (codegen بيمرر الحاوية الحالية)
WAVE13_CONTAINER = ("زر_متدرج", "gradient_button", "زر_زجاجي",
                    "glass_button", "بطاقة_متدرجة", "gradient_card_fn",
                    "بطاقة_زجاجية", "liquid_glass_card")


def _literal(node):
    """قيمة حرفية من عقدة AST أو _MISSING لو مش حرفية."""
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


def check_wave13(stmts, errors):
    """فحص دلالي: مواصفات حرفية للزجاج/التدرج/حزم الخطوط."""
    for stmt in walk_stmts(stmts):
        line = stmt_line(stmt)
        if stmt[0] in ("liquidglass", "glass", "gradientcard") \
                and len(stmt) > 2 and stmt[1] is not None:
            spec = _literal(stmt[1])
            if spec is not _MISSING:
                kind = "gradient" if stmt[0] == "gradientcard" else "glass"
                try:
                    validate_design_spec(spec, kind, line)
                except SahlError as exc:
                    errors.append(exc)
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                try:
                    if name in ("حزمة_خط", "font_pack") and len(args) >= 2:
                        spec = _literal(args[1])
                        if spec is not _MISSING:
                            validate_font_pack(spec, node[3])
                    elif name in ("خلفية_متدرجة", "gradient_background"):
                        for arg in args:
                            val = _literal(arg)
                            if isinstance(val, list):
                                validate_colors(val, line=node[3])
                            elif isinstance(val, dict):
                                validate_design_spec(
                                    val, "gradient", node[3])
                    elif name in ("زجاج_سائل", "liquid_glass") \
                            and len(args) >= 2:
                        spec = _literal(args[1])
                        if spec is not _MISSING:
                            validate_design_spec(spec, "glass", node[3])
                    elif name in ("طبق_خط", "apply_font_style") \
                            and len(args) >= 2 and args[1][0] == "str" \
                            and args[1][1] not in FONT_STYLES:
                        raise SahlError(
                            f"نمط خط مش معروف «{args[1][1]}» — المتاح: "
                            "عادي، عريض، عنوان، كبير، تعليق، زر، أحادي",
                            node[3])
                except SahlError as exc:
                    errors.append(exc)


def make_wave13_builtins(out=None):
    """دوال المفسر: تحقق حقيقي من المواصفات وقيم رمزية للرسم."""
    packs = {}
    current = {"name": None}

    def arity(a, lo, hi, name, line):
        if not lo <= len(a) <= hi:
            want = str(lo) if lo == hi else f"{lo}..{hi}"
            raise SahlError(
                f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(a)}", line)

    def b_apply_glass(a, line):
        arity(a, 1, 2, "زجاج_سائل", line)
        spec = validate_design_spec(
            a[1] if len(a) > 1 else None, "glass", line)
        view = a[0]
        if isinstance(view, dict):
            view["__liquid_glass"] = spec
        return view

    def b_gradient_bg(a, line):
        arity(a, 0, 3, "خلفية_متدرجة", line)
        spec = {}
        for arg in a:
            if isinstance(arg, list):
                spec["ألوان"] = validate_colors(arg, line=line)
            elif isinstance(arg, dict) and "__" not in str(
                    next(iter(arg), "")):
                spec.update(validate_design_spec(arg, "gradient", line))
            elif isinstance(arg, str):
                if arg not in DIRECTIONS:
                    raise SahlError(
                        f"اتجاه تدرج مش معروف «{arg}»", line)
                spec["اتجاه"] = arg
        return {"__gradient_background": spec}

    def b_font_pack(a, line):
        arity(a, 1, 2, "حزمة_خط", line)
        name = _text(a[0]).strip()
        if not name:
            raise SahlError("حزمة_خط محتاجة اسم للحزمة", line)
        if len(a) == 1:
            if name not in packs:
                return {"اسم": name, "مطبق": False,
                        "سبب": f"حزمة خط «{name}» مش مسجلة"}
            current["name"] = name
            return {"اسم": name, "مطبق": True,
                    "أنماط": list(packs[name])}
        styles = validate_font_pack(a[1], line)
        loaded, missing = [], []
        for style, entry in styles.items():
            path = entry["ملف"]
            candidates = [path, os.path.join("assets", path)]
            if "/" not in path:
                candidates += [os.path.join("assets", "fonts", path + ext)
                               for ext in (".ttf", ".otf")]
            # المفسر مالوش assets تطبيق: بيتحقق من وجود الملف على
            # القرص لو متاح، والباقي بيتحسم في الـAPK مع بديل آمن.
            if any(os.path.isfile(c) for c in candidates):
                loaded.append(style)
            else:
                missing.append(style)
        packs[name] = styles
        current["name"] = name
        return {"اسم": name, "مطبق": True, "أنماط": list(styles),
                "محمل": loaded, "مفقود": missing}

    def b_apply_font(a, line):
        arity(a, 2, 2, "طبق_خط", line)
        style = _text(a[1]).strip()
        canon = FONT_STYLES.get(style)
        if canon is None:
            raise SahlError(
                f"نمط خط مش معروف «{style}» — المتاح: عادي، عريض، "
                "عنوان، كبير، تعليق، زر، أحادي", line)
        view = a[0]
        if isinstance(view, dict):
            view["__font_style"] = FONT_STYLE_AR[canon]
        return view

    def b_button(kind):
        def fn(a, line):
            arity(a, 1, 3, kind, line)
            label = _text(a[0])
            if out is not None:
                print(f"[زر: {label}]", file=out)
            return {f"__{kind}": label}
        return fn

    def b_card(kind):
        def fn(a, line):
            arity(a, 0, 1, kind, line)
            spec = validate_design_spec(
                a[0] if a else None,
                "glass" if "زجاج" in kind or "glass" in kind
                else "gradient", line)
            return {f"__{kind}": spec}
        return fn

    return {
        "زجاج_سائل": b_apply_glass, "liquid_glass": b_apply_glass,
        "خلفية_متدرجة": b_gradient_bg,
        "gradient_background": b_gradient_bg,
        "حزمة_خط": b_font_pack, "font_pack": b_font_pack,
        "طبق_خط": b_apply_font, "apply_font_style": b_apply_font,
        "حزم_خطوط": lambda a, line: (arity(a, 0, 0, "حزم_خطوط", line),
                                     list(packs))[-1],
        "font_packs": lambda a, line: list(packs),
        "حزمة_الخط_الحالية": lambda a, line: current["name"],
        "current_font_pack": lambda a, line: current["name"],
        # المفسر مالوش RenderEffect: الصادق إنه مش مدعوم عنده
        "يدعم_ضبابية_زجاج": lambda a, line: False,
        "supports_glass_blur": lambda a, line: False,
        "زر_متدرج": b_button("زر_متدرج"),
        "gradient_button": b_button("gradient_button"),
        "زر_زجاجي": b_button("زر_زجاجي"),
        "glass_button": b_button("glass_button"),
        "بطاقة_متدرجة": b_card("بطاقة_متدرجة"),
        "gradient_card_fn": b_card("gradient_card_fn"),
        "بطاقة_زجاجية": b_card("بطاقة_زجاجية"),
        "liquid_glass_card": b_card("liquid_glass_card"),
    }
