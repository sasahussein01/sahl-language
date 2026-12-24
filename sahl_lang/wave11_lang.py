"""موجة 1.1 — لغة وتصميم: شبكة/مطلق بكتل أبناء، جمع i18n،
ثلاثي الأبعاد برمجي، فيزياء أساسية، وتوكنات تصميم مصقولة.

الوحدة دي هي مصدر الدلالات المشترك: المفسر بيستخدم الدوال النقية
هنا مباشرة، والمترجم بيولّد نداءات SahlWave11Lang/SahlI18n في Java
بنفس الأسماء والأرقام (الثوابت متطابقة عمداً)، وi18n.py بيستخدم
قواعد الجمع والتحقق من صيغ الجمع لموارد أندرويد <plurals>.

حدود صريحة: ثلاثي الأبعاد رسم برمجي على Canvas (مكعب/منشور،
إسقاط منظوري وفرز وجوه وتظليل) مش OpenGL/Vulkan ولا نماذج
خارجية؛ الفيزياء أجسام مستطيلة بجاذبية وسرعة وارتداد وتصادم
AABB بسيط مش محرك فيزياء كامل؛ قواعد الجمع كاملة للعربي
والإنجليزي (CLDR) وباقي اللغات بتقع لقاعدة one/other.
"""
import math
import re

from .ast_utils import stmt_exprs, stmt_line, walk_exprs, walk_stmts
from .errors import SahlError

# ---------------------------------------------------------------- جمع i18n
PLURAL_CATEGORIES = ("zero", "one", "two", "few", "many", "other")
# أسماء عربية مقبولة لصيغ الجمع في sahl.json والقواميس المضمنة
PLURAL_CATEGORY_ALIASES = {
    "zero": "zero", "صفر": "zero", "لا_شيء": "zero",
    "one": "one", "واحد": "one", "مفرد": "one",
    "two": "two", "اثنان": "two", "مثنى": "two",
    "few": "few", "قليل": "few", "قليلة": "few",
    "many": "many", "كثير": "many", "كثيرة": "many",
    "other": "other", "أخرى": "other", "اخرى": "other", "عام": "other",
}


def _is_int_number(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) \
        and float(n) == int(float(n))


def plural_category(locale, count):
    """صيغة الجمع CLDR للعدد: ar كاملة، en one/other، غيرها one/other.

    عربي: 0 zero، 1 one، 2 two، ‏n%100 في 3..10 few،
    ‏n%100 في 11..99 many، غير كده other (100/102/200 other،
    103 few، 111 many). كسور عربية other. إنجليزي: 1 one وغيره other.
    """
    if not isinstance(count, (int, float)) or isinstance(count, bool):
        raise SahlError(f"عدد الجمع لازم يكون رقم، جاله {count!r}")
    lang = str(locale or "ar").split("-")[0].lower()
    n = abs(float(count))
    if lang == "ar":
        if not _is_int_number(n):
            return "other"
        i = int(n)
        if i == 0:
            return "zero"
        if i == 1:
            return "one"
        if i == 2:
            return "two"
        mod = i % 100
        if 3 <= mod <= 10:
            return "few"
        if 11 <= mod <= 99:
            return "many"
        return "other"
    # en وباقي اللغات: one للواحد الصحيح بس
    return "one" if _is_int_number(n) and int(n) == 1 else "other"


def normalize_plural_forms(forms, where="صيغ الجمع"):
    """قاموس صيغ جمع -> {category: نص} مطبّع، أو SahlError عربي."""
    if not isinstance(forms, dict) or not forms:
        raise SahlError(
            f"{where}: لازم قاموس صيغ جمع فيه other على الأقل، مثال: "
            "{\"one\": \"عنصر واحد\", \"other\": \"{عدد} عنصر\"}")
    out = {}
    for cat, text in forms.items():
        canon = PLURAL_CATEGORY_ALIASES.get(str(cat).strip())
        if canon is None:
            raise SahlError(
                f"{where}: صيغة جمع مش معروفة «{cat}» — المتاح: "
                "zero/one/two/few/many/other "
                "(أو صفر/واحد/اثنان/قليل/كثير/أخرى)")
        if not isinstance(text, str):
            raise SahlError(
                f"{where}: نص صيغة «{cat}» لازم يكون نص، "
                f"مش {type(text).__name__}")
        if canon in out:
            raise SahlError(f"{where}: صيغة «{canon}» مكررة")
        out[canon] = text
    if "other" not in out:
        raise SahlError(
            f"{where}: صيغة other إجبارية (احتياطي أي عدد)، "
            "ضيف \"other\": \"{عدد} ...\"")
    return out


def _count_text(count):
    if _is_int_number(count):
        return str(int(count))
    return ("%g" % float(count))


def substitute_plural(text, count, args=None):
    """استبدال {عدد}/{count}/{0} وباقي {اسم} من قاموس القيم."""
    out = str(text)
    for token in ("{عدد}", "{count}", "{0}"):
        out = out.replace(token, _count_text(count))
    if isinstance(args, dict):
        for name, value in args.items():
            out = out.replace("{" + str(name) + "}", _text(value))
    elif isinstance(args, list):
        for i, value in enumerate(args):
            out = out.replace("{" + str(i + 1) + "}", _text(value))
    return out


def plural_text(forms, count, locale="ar", args=None):
    """نص الجمع من قاموس صيغ مضمن: الصيغة -> other."""
    clean = normalize_plural_forms(forms, "جمع_نص")
    cat = plural_category(locale, count)
    return substitute_plural(clean.get(cat) or clean["other"], count, args)


def translate_plural(config, current, key, count, args=None):
    """دلالات جمع() في المفسر: الحالية (صيغة->other) ثم الافتراضية
    ثم المفتاح نفسه. قيمة نصية عادية في locales بتشتغل كقالب واحد."""
    if config:
        locales = config.get("locales") or {}
        chain = []
        for cand in (current, config.get("default")):
            if cand:
                for part in (cand, str(cand).split("-")[0]):
                    if part not in chain:
                        chain.append(part)
        for code in chain:
            if not code:
                continue
            table = locales.get(code) or {}
            if key not in table:
                continue
            value = table[key]
            if isinstance(value, dict):
                cat = plural_category(code, count)
                text = value.get(cat) or value.get("other")
                if text is not None:
                    return substitute_plural(text, count, args)
            else:
                return substitute_plural(value, count, args)
    return str(key)


# ---------------------------------------------------------------- توكنات تصميم
# canonical -> (قيمة افتراضية، اسم عربي، نوع: رقم/لون، أدنى، أقصى)
DESIGN_TOKENS = {
    "spacing_xs": (4, "مسافة_صغيرة_جدا", "num", 0, 64),
    "spacing_sm": (8, "مسافة_صغيرة", "num", 0, 64),
    "spacing_md": (16, "مسافة_متوسطة", "num", 0, 96),
    "spacing_lg": (24, "مسافة_كبيرة", "num", 0, 128),
    "spacing_xl": (32, "مسافة_كبيرة_جدا", "num", 0, 160),
    "grid_gap": (12, "فجوة_شبكة", "num", 0, 48),
    "page_padding": (20, "حشوة_الصفحة", "num", 0, 64),
    "radius_sm": (12, "حواف_صغيرة", "num", 0, 64),
    "radius": (20, "حواف", "num", 0, 64),
    "radius_lg": (28, "حواف_كبيرة", "num", 0, 96),
    "elevation": (2, "ظل", "num", 0, 24),
    "elevation_high": (6, "ظل_عالي", "num", 0, 32),
    "border_width": (1, "سمك_حدود", "num", 0, 8),
    "touch_min": (48, "لمس_أدنى", "num", 40, 72),
    "type_caption": (12, "خط_تعليق", "num", 10, 20),
    "type_body": (15, "خط_نص", "num", 12, 24),
    "type_title": (16, "خط_عنوان", "num", 13, 32),
    "type_display": (23, "خط_كبير", "num", 18, 48),
    "line_height": (1.5, "ارتفاع_سطر", "num", 1.0, 2.2),
    "motion_fast": (140, "حركة_سريعة", "num", 0, 1000),
    "motion_normal": (260, "حركة_عادية", "num", 0, 1500),
    "motion_slow": (420, "حركة_بطيئة", "num", 0, 2500),
    "opacity_disabled": (0.38, "شفافية_معطل", "num", 0, 1),
    "accent": ("#256B57", "لون_اساسي", "color", None, None),
    "on_accent": ("#FFFFFF", "على_الاساسي", "color", None, None),
    "accent_soft": ("#E3EFE9", "اساسي_ناعم", "color", None, None),
    "background": ("#FBFBF9", "خلفية", "color", None, None),
    "surface": ("#FFFFFF", "سطح", "color", None, None),
    "surface_high": ("#F1F1EE", "سطح_عالي", "color", None, None),
    "text": ("#1B1B19", "نص", "color", None, None),
    "text_dim": ("#6F6F6A", "نص_خافت", "color", None, None),
    "outline": ("#E7E7E2", "حدود", "color", None, None),
    "gradient_a": ("#256B57", "تدرج_أ", "color", None, None),
    "gradient_b": ("#4E8A74", "تدرج_ب", "color", None, None),
    # موجة 13: تدرج ثلاثي/زجاج سائل/ظلال وحواف أغنى/مقياس خط
    "gradient_c": ("#7FB894", "تدرج_ج", "color", None, None),
    "gradient_angle": (135, "زاوية_تدرج", "num", 0, 360),
    "glass_opacity": (0.55, "شفافية_زجاج", "num", 0.05, 0.95),
    "glass_blur": (18, "ضبابية_زجاج", "num", 0, 64),
    "glass_highlight": (0.35, "لمعة_زجاج", "num", 0, 1),
    "glass_border_alpha": (0.55, "شفافية_حدود_زجاج", "num", 0, 1),
    "glass_radius": (28, "حواف_زجاج", "num", 0, 96),
    "radius_xl": (36, "حواف_كبيرة_جدا", "num", 0, 128),
    "radius_pill": (999, "حواف_كبسولة", "num", 0, 999),
    "elevation_low": (1, "ظل_خفيف", "num", 0, 16),
    "shadow_soft": (10, "ظل_ناعم", "num", 0, 32),
    "shadow_color": ("#1B1B19", "لون_ظل", "color", None, None),
    "shadow_opacity": (0.18, "شفافية_ظل", "num", 0, 1),
    "font_scale": (1.0, "مقياس_خط", "num", 0.8, 1.4),
}
_TOKEN_ALIASES = {}
for _canon, (_val, _ar, _kind, _lo, _hi) in DESIGN_TOKENS.items():
    _TOKEN_ALIASES[_canon] = _canon
    _TOKEN_ALIASES[_ar] = _canon
_TOKEN_ALIASES.update({"تدرج_1": "gradient_a", "تدرج_2": "gradient_b",
                       "تدرج_3": "gradient_c"})
_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")


def canonical_token(name):
    return _TOKEN_ALIASES.get(str(name).strip())


def validate_token(name, value, line=None):
    """(canonical, قيمة مضبوطة بالحدود) أو SahlError لو النوع غلط.
    اسم مش معروف بيرجع (None, value): توكنات مخصصة حرة مسموحة."""
    canon = canonical_token(name)
    if canon is None:
        return None, value
    _default, _ar, kind, lo, hi = DESIGN_TOKENS[canon]
    if kind == "color":
        if not isinstance(value, str) or not _HEX_COLOR.match(value.strip()):
            raise SahlError(
                f"توكن «{name}» لون لازم يكون #RRGGBB، جاله {value!r}", line)
        return canon, value.strip().upper()
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise SahlError(
            f"توكن «{name}» رقم بين {lo} و{hi}، جاله {value!r}", line)
    clamped = max(lo, min(hi, value))
    if _is_int_number(clamped) and canon not in (
            "line_height", "opacity_disabled", "glass_opacity",
            "glass_highlight", "glass_border_alpha", "shadow_opacity",
            "font_scale"):
        clamped = int(clamped)
    return canon, clamped


def default_tokens():
    """قاموس التوكنات الافتراضية بالمفاتيح الإنجليزية والعربية معاً."""
    out = {}
    for canon, (value, ar, _k, _lo, _hi) in DESIGN_TOKENS.items():
        out[canon] = value
        out[ar] = value
    return out


# ---------------------------------------------------------------- فيزياء
GRAVITY_DEFAULT = 980.0  # وحدة/ث² (dp) — نفس الرقم في Java


def _text(v):
    if v is None:
        return ""
    if v is True:
        return "صح"
    if v is False:
        return "غلط"
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v)


def _num(v, name, line=None):
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        raise SahlError(f"«{name}» بتاخد أرقام بس، جالها {_text(v)}", line)
    return float(v)


def _clean_num(v):
    return int(v) if float(v) == int(float(v)) else float(v)


def make_body(x=0, y=0, w=40, h=40, vx=0, vy=0, line=None):
    """جسم فيزيائي مستطيل: موضع/حجم/سرعة/جاذبية/ارتداد/احتكاك/كتلة."""
    body = {
        "__body": True,
        "س": _clean_num(_num(x, "جسم_فيزيائي", line)),
        "ص": _clean_num(_num(y, "جسم_فيزيائي", line)),
        "عرض": max(1, _clean_num(_num(w, "جسم_فيزيائي", line))),
        "ارتفاع": max(1, _clean_num(_num(h, "جسم_فيزيائي", line))),
        "سرعة_س": _clean_num(_num(vx, "جسم_فيزيائي", line)),
        "سرعة_ص": _clean_num(_num(vy, "جسم_فيزيائي", line)),
        "جاذبية": _clean_num(GRAVITY_DEFAULT),
        "ارتداد": 0.55,
        "احتكاك": 0.1,
        "احتكاك_هواء": 0,
        "كتلة": 1,
        "ثابت": False,
    }
    return body


def _body(v, name, line=None):
    if not isinstance(v, dict) or not v.get("__body"):
        raise SahlError(
            f"«{name}» محتاجة جسم من جسم_فيزيائي(س، ص، عرض، ارتفاع)",
            line)
    return v


def _get(body, key, default=0):
    v = body.get(key, default)
    return float(v) if isinstance(v, (int, float)) \
        and not isinstance(v, bool) else default


def _set(body, key, value):
    body[key] = _clean_num(value)


def _bounds(bounds, line=None):
    """حدود: قاموس {عرض، ارتفاع} أو قائمة [عرض، ارتفاع] أو فاضي."""
    if bounds is None:
        return None
    if isinstance(bounds, dict):
        w = bounds.get("عرض", bounds.get("width"))
        h = bounds.get("ارتفاع", bounds.get("height"))
    elif isinstance(bounds, list) and len(bounds) >= 2:
        w, h = bounds[0], bounds[1]
    else:
        raise SahlError(
            "حدود الفيزياء قاموس {\"عرض\": 360، \"ارتفاع\": 480} "
            "أو قائمة [360، 480]", line)
    if w is None or h is None:
        raise SahlError("حدود الفيزياء محتاجة عرض وارتفاع", line)
    return _num(w, "خطوة_فيزياء", line), _num(h, "خطوة_فيزياء", line)


def step_body(body, dt, bounds=None, line=None):
    """خطوة فيزياء واحدة (Euler شبه ضمني): جاذبية ثم حركة ثم حدود.

    ص لتحت موجب زي إحداثيات الشاشة. الاصطدام بالأرض/الحيطان
    بيعكس السرعة مضروبة في الارتداد، والاحتكاك بيهدي سرعة س
    عند لمس الأرض. بيرجع نفس الجسم بعد التعديل."""
    _body(body, "خطوة_فيزياء", line)
    dt = _num(dt, "خطوة_فيزياء", line)
    if dt < 0 or dt > 5:
        raise SahlError(
            "فرق وقت الفيزياء بين 0 و5 ثواني (استخدم 1/60 للإطار)", line)
    if body.get("ثابت") or dt == 0:
        return body
    vx, vy = _get(body, "سرعة_س"), _get(body, "سرعة_ص")
    vy += _get(body, "جاذبية", GRAVITY_DEFAULT) * dt
    drag = max(0.0, 1.0 - _get(body, "احتكاك_هواء") * dt)
    vx, vy = vx * drag, vy * drag
    x = _get(body, "س") + vx * dt
    y = _get(body, "ص") + vy * dt
    w, h = _get(body, "عرض", 1), _get(body, "ارتفاع", 1)
    rest = max(0.0, min(1.0, _get(body, "ارتداد", 0.55)))
    friction = max(0.0, min(1.0, _get(body, "احتكاك", 0.1)))
    limit = _bounds(bounds, line)
    if limit:
        bw, bh = limit
        if x < 0:
            x, vx = 0.0, -vx * rest
        elif x + w > bw:
            x, vx = bw - w, -vx * rest
        if y < 0:
            y, vy = 0.0, -vy * rest
        elif y + h > bh:
            y = bh - h
            vy = -vy * rest if abs(vy) > 24 else 0.0
            vx *= (1.0 - friction)
            if abs(vx) < 1:
                vx = 0.0
    _set(body, "س", x); _set(body, "ص", y)
    _set(body, "سرعة_س", vx); _set(body, "سرعة_ص", vy)
    return body


def apply_force(body, fx, fy, dt=None, line=None):
    """قوة/دفعة: من غير مدة دفعة فورية، وبمدة تسارع = قوة/كتلة."""
    _body(body, "قوة_فيزيائية", line)
    mass = max(0.001, _get(body, "كتلة", 1))
    scale = 1.0 if dt is None else _num(dt, "قوة_فيزيائية", line)
    _set(body, "سرعة_س", _get(body, "سرعة_س")
         + _num(fx, "قوة_فيزيائية", line) / mass * scale)
    _set(body, "سرعة_ص", _get(body, "سرعة_ص")
         + _num(fy, "قوة_فيزيائية", line) / mass * scale)
    return body


def bodies_collide(a, b, line=None):
    _body(a, "تصادم_أجسام", line); _body(b, "تصادم_أجسام", line)
    return (_get(a, "س") < _get(b, "س") + _get(b, "عرض")
            and _get(a, "س") + _get(a, "عرض") > _get(b, "س")
            and _get(a, "ص") < _get(b, "ص") + _get(b, "ارتفاع")
            and _get(a, "ص") + _get(a, "ارتفاع") > _get(b, "ص"))


def resolve_collision(a, b, line=None):
    """فصل جسمين متداخلين على محور أقل تداخل وتبديل سرعته
    مضروبة في متوسط الارتداد. الثابت مبيتحركش. بيرجع صح لو حصل."""
    if not bodies_collide(a, b, line):
        return False
    overlap_x = min(_get(a, "س") + _get(a, "عرض"),
                    _get(b, "س") + _get(b, "عرض")) \
        - max(_get(a, "س"), _get(b, "س"))
    overlap_y = min(_get(a, "ص") + _get(a, "ارتفاع"),
                    _get(b, "ص") + _get(b, "ارتفاع")) \
        - max(_get(a, "ص"), _get(b, "ص"))
    rest = max(0.0, min(1.0, (_get(a, "ارتداد", 0.55)
                              + _get(b, "ارتداد", 0.55)) / 2))
    a_static, b_static = bool(a.get("ثابت")), bool(b.get("ثابت"))
    if overlap_x <= overlap_y:
        direction = 1 if (_get(a, "س") + _get(a, "عرض") / 2
                          < _get(b, "س") + _get(b, "عرض") / 2) else -1
        _push(a, b, "س", overlap_x, direction, a_static, b_static)
        va, vb = _get(a, "سرعة_س"), _get(b, "سرعة_س")
        if not a_static:
            _set(a, "سرعة_س", vb * rest if not b_static else -va * rest)
        if not b_static:
            _set(b, "سرعة_س", va * rest if not a_static else -vb * rest)
    else:
        direction = 1 if (_get(a, "ص") + _get(a, "ارتفاع") / 2
                          < _get(b, "ص") + _get(b, "ارتفاع") / 2) else -1
        _push(a, b, "ص", overlap_y, direction, a_static, b_static)
        va, vb = _get(a, "سرعة_ص"), _get(b, "سرعة_ص")
        if not a_static:
            _set(a, "سرعة_ص", vb * rest if not b_static else -va * rest)
        if not b_static:
            _set(b, "سرعة_ص", va * rest if not a_static else -vb * rest)
    return True


def _push(a, b, key, overlap, direction, a_static, b_static):
    if a_static and b_static:
        return
    if a_static:
        _set(b, key, _get(b, key) + direction * overlap)
    elif b_static:
        _set(a, key, _get(a, key) - direction * overlap)
    else:
        _set(a, key, _get(a, key) - direction * overlap / 2)
        _set(b, key, _get(b, key) + direction * overlap / 2)


def fall_distance(t, gravity=GRAVITY_DEFAULT, line=None):
    t = _num(t, "مسافة_سقوط", line)
    return _clean_num(0.5 * _num(gravity, "مسافة_سقوط", line) * t * t)


def fall_speed(t, gravity=GRAVITY_DEFAULT, initial=0, line=None):
    return _clean_num(_num(initial, "سرعة_سقوط", line)
                      + _num(gravity, "سرعة_سقوط", line)
                      * _num(t, "سرعة_سقوط", line))


# ---------------------------------------------------------------- ثلاثي الأبعاد
SHAPES_3D = {"مكعب": "cube", "cube": "cube",
             "منشور": "prism", "prism": "prism"}
# رؤوس ووجوه بنفس أرقام Java (SahlWave11Lang) — وحدة مكعب/منشور مثلث
_CUBE_V = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
           (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
_CUBE_F = [(0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7),
           (1, 5, 6, 2), (4, 5, 1, 0), (3, 2, 6, 7)]
_PRISM_V = [(-1, 0.8, -0.9), (1, 0.8, -0.9), (0, -0.9, -0.9),
            (-1, 0.8, 0.9), (1, 0.8, 0.9), (0, -0.9, 0.9)]
_PRISM_F = [(0, 1, 2), (4, 3, 5), (3, 0, 2, 5),
            (1, 4, 5, 2), (0, 3, 4, 1)]


def shape_3d_name(shape, line=None):
    canon = SHAPES_3D.get(str(shape).strip()) if shape is not None else "cube"
    if canon is None:
        raise SahlError(
            f"شكل ثلاثي مش معروف «{shape}» — المتاح: مكعب، منشور", line)
    return canon


def faces_3d(shape="مكعب", rot_x=0, rot_y=0, line=None):
    """وجوه الشكل بعد الدوران والإسقاط المنظوري، مرتبة من الأبعد.

    كل وجه قاموس {نقاط: [[س، ص]...] بإحداثيات -1.2..1.2 تقريباً،
    عمق، تظليل: 0..1} — نفس حساب رسم Canvas في الـAPK."""
    canon = shape_3d_name(shape, line)
    verts, faces = (_CUBE_V, _CUBE_F) if canon == "cube" \
        else (_PRISM_V, _PRISM_F)
    ax = math.radians(_num(rot_x, "وجوه_ثلاثي", line))
    ay = math.radians(_num(rot_y, "وجوه_ثلاثي", line))
    rotated = []
    for x, y, z in verts:
        y1 = y * math.cos(ax) - z * math.sin(ax)
        z1 = y * math.sin(ax) + z * math.cos(ax)
        x2 = x * math.cos(ay) + z1 * math.sin(ay)
        z2 = -x * math.sin(ay) + z1 * math.cos(ay)
        rotated.append((x2, y1, z2))
    out = []
    for face in faces:
        pts = [rotated[i] for i in face]
        depth = sum(p[2] for p in pts) / len(pts)
        # عمودي الوجه لتظليل بسيط من نور فوق-شمال-قدام
        ux, uy, uz = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1],
                      pts[1][2] - pts[0][2])
        vx, vy, vz = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1],
                      pts[2][2] - pts[0][2])
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        norm = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        light = abs((nx * -0.35 + ny * -0.75 + nz * 0.55) / norm)
        projected = []
        for x, y, z in pts:
            scale = 2.6 / (2.6 + z)  # منظور: الأقرب أكبر
            projected.append([round(x * scale * 0.5, 4),
                              round(y * scale * 0.5, 4)])
        out.append({"نقاط": projected, "عمق": round(depth, 4),
                    "تظليل": round(0.35 + 0.65 * light, 4)})
    out.sort(key=lambda f: -f["عمق"])  # الأبعد الأول (painter)
    return out


def make_3d_view(height=280, shape="مكعب", line=None):
    canon = shape_3d_name(shape, line)
    return {"__3d": True,
            "شكل": "مكعب" if canon == "cube" else "منشور",
            "ارتفاع": max(120, _clean_num(_num(height, "منظر_ثلاثي", line))),
            "دوران_س": -18, "دوران_ص": 32, "سرعة": 24,
            "لون": "#256B57", "لمسات": 0, "موقوف": False}


def _view(v, name, line=None):
    if not isinstance(v, dict) or not v.get("__3d"):
        raise SahlError(
            f"«{name}» محتاجة منظر من منظر_ثلاثي(ارتفاع، شكل)", line)
    return v


def step_3d(view, dt, line=None):
    _view(view, "خطوة_ثلاثي", line)
    dt = _num(dt, "خطوة_ثلاثي", line)
    if not view.get("موقوف"):
        view["دوران_ص"] = _clean_num(
            (_get(view, "دوران_ص") + _get(view, "سرعة", 24) * dt) % 360)
    return view


def drag_3d(view, dx, dy, line=None):
    """محاكاة سحب لمس: نفس معاملات لمس الـAPK (0.5 درجة/وحدة)."""
    _view(view, "محاكاة_لمس_ثلاثي", line)
    view["دوران_ص"] = _clean_num(
        (_get(view, "دوران_ص") + _num(dx, "محاكاة_لمس_ثلاثي", line) * 0.5)
        % 360)
    view["دوران_س"] = _clean_num(max(-85.0, min(85.0,
        _get(view, "دوران_س") + _num(dy, "محاكاة_لمس_ثلاثي", line) * 0.5)))
    view["لمسات"] = int(view.get("لمسات", 0)) + 1
    return view


# ---------------------------------------------------------------- تسجيل المترجم
# اسم سهل -> (أدنى قيم، أقصى قيم، دالة Java)
WAVE11_ARITY = {
    "جمع": (2, 3, "SahlI18n.plural"),
    "ترجمة_جمع": (2, 3, "SahlI18n.plural"),
    "plural": (2, 3, "SahlI18n.plural"),
    "صيغة_جمع": (1, 2, "SahlI18n.pluralCategory"),
    "plural_category": (1, 2, "SahlI18n.pluralCategory"),
    "جمع_نص": (2, 3, "SahlI18n.pluralText"),
    "plural_text": (2, 3, "SahlI18n.pluralText"),
    "قيمة_توكن": (1, 1, "SahlWave11Lang.token"),
    "token_value": (1, 1, "SahlWave11Lang.token"),
    "توكنات_تصميم": (0, 0, "SahlWave11Lang.tokens"),
    "design_tokens": (0, 0, "SahlWave11Lang.tokens"),
    "طبق_توكنات": (1, 1, "SahlWave11Lang.applyTokens"),
    "apply_tokens": (1, 1, "SahlWave11Lang.applyTokens"),
    "دور_ثلاثي": (3, 3, "SahlWave11Lang.rotate3d"),
    "rotate_3d": (3, 3, "SahlWave11Lang.rotate3d"),
    "شكل_ثلاثي": (2, 2, "SahlWave11Lang.shape3d"),
    "shape_3d": (2, 2, "SahlWave11Lang.shape3d"),
    "لون_ثلاثي": (2, 2, "SahlWave11Lang.color3d"),
    "color_3d": (2, 2, "SahlWave11Lang.color3d"),
    "سرعة_ثلاثي": (2, 2, "SahlWave11Lang.speed3d"),
    "speed_3d": (2, 2, "SahlWave11Lang.speed3d"),
    "اوقف_ثلاثي": (1, 2, "SahlWave11Lang.pause3d"),
    "pause_3d": (1, 2, "SahlWave11Lang.pause3d"),
    "خطوة_ثلاثي": (2, 2, "SahlWave11Lang.step3d"),
    "step_3d": (2, 2, "SahlWave11Lang.step3d"),
    "محاكاة_لمس_ثلاثي": (3, 3, "SahlWave11Lang.drag3d"),
    "drag_3d": (3, 3, "SahlWave11Lang.drag3d"),
    "حالة_ثلاثي": (1, 1, "SahlWave11Lang.state3d"),
    "state_3d": (1, 1, "SahlWave11Lang.state3d"),
    "وجوه_ثلاثي": (1, 3, "SahlWave11Lang.faces3d"),
    "faces_3d": (1, 3, "SahlWave11Lang.faces3d"),
    "جسم_فيزيائي": (0, 6, "SahlWave11Lang.body"),
    "physics_body": (0, 6, "SahlWave11Lang.body"),
    "خطوة_فيزياء": (2, 3, "SahlWave11Lang.stepPhysics"),
    "step_physics": (2, 3, "SahlWave11Lang.stepPhysics"),
    "قوة_فيزيائية": (3, 4, "SahlWave11Lang.applyForce"),
    "apply_force": (3, 4, "SahlWave11Lang.applyForce"),
    "سرعة_فيزياء": (1, 3, "SahlWave11Lang.velocity"),
    "velocity": (1, 3, "SahlWave11Lang.velocity"),
    "جاذبية_فيزياء": (1, 2, "SahlWave11Lang.gravity"),
    "gravity": (1, 2, "SahlWave11Lang.gravity"),
    "تصادم_أجسام": (2, 2, "SahlWave11Lang.bodiesCollide"),
    "bodies_collide": (2, 2, "SahlWave11Lang.bodiesCollide"),
    "حل_تصادم": (2, 2, "SahlWave11Lang.resolveCollision"),
    "resolve_collision": (2, 2, "SahlWave11Lang.resolveCollision"),
    "مسافة_سقوط": (1, 2, "SahlWave11Lang.fallDistance"),
    "fall_distance": (1, 2, "SahlWave11Lang.fallDistance"),
    "سرعة_سقوط": (1, 3, "SahlWave11Lang.fallSpeed"),
    "fall_speed": (1, 3, "SahlWave11Lang.fallSpeed"),
}
# منظر_ثلاثي محتاج حاوية (زي لوحة_لعبة) — codegen بيعالجه لوحده
WAVE11_CONTAINER = ("منظر_ثلاثي", "view_3d", "scene_3d")


def check_wave11(stmts, errors):
    """فحص دلالي موجة 1.1: حدود حرفية للشبكة/المطلق/التوكن/الشكل."""
    for stmt in walk_stmts(stmts):
        line = stmt_line(stmt)
        if stmt[0] == "grid" and stmt[1] is not None \
                and stmt[1][0] == "num":
            cols = stmt[1][1]
            if not _is_int_number(cols) or not 1 <= cols <= 6:
                errors.append(SahlError(
                    "شبكة بتاخد عدد أعمدة صحيح من 1 لـ6: شبكة 2 { ... }",
                    line))
        if stmt[0] == "absolute" and stmt[1] is not None \
                and stmt[1][0] == "num" and not 60 <= stmt[1][1] <= 1600:
            errors.append(SahlError(
                "مطلق بياخد ارتفاع من 60 لـ1600: مطلق 260 { ... }", line))
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                if name in ("توكن_تصميم", "design_token") and len(args) >= 2 \
                        and args[0][0] == "str" \
                        and args[1][0] in ("num", "str"):
                    try:
                        validate_token(args[0][1], args[1][1], node[3])
                    except SahlError as exc:
                        errors.append(exc)
                if name in WAVE11_CONTAINER and len(args) >= 2 \
                        and args[1][0] == "str" \
                        and args[1][1] not in SHAPES_3D:
                    errors.append(SahlError(
                        f"شكل ثلاثي مش معروف «{args[1][1]}» — "
                        "المتاح: مكعب، منشور", node[3]))
                if name in ("شكل_ثلاثي", "shape_3d") and len(args) >= 2 \
                        and args[1][0] == "str" \
                        and args[1][1] not in SHAPES_3D:
                    errors.append(SahlError(
                        f"شكل ثلاثي مش معروف «{args[1][1]}» — "
                        "المتاح: مكعب، منشور", node[3]))


# ---------------------------------------------------------------- مفسر
def make_wave11_builtins(i18n_state=None):
    """دوال موجة 1.1 للمفسر بنفس دلالات Java."""
    state = i18n_state if i18n_state is not None else {
        "config": None, "current": None}
    tokens = default_tokens()

    def arity(a, lo, hi, name, line):
        if not lo <= len(a) <= hi:
            want = str(lo) if lo == hi else f"{lo}..{hi}"
            raise SahlError(
                f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(a)}", line)

    def current_locale():
        cfg = state.get("config")
        return state.get("current") or (cfg["default"] if cfg else "ar")

    def b_plural(a, line):
        arity(a, 2, 3, "جمع", line)
        _num(a[1], "جمع", line)
        return translate_plural(state.get("config"), current_locale(),
                                _text(a[0]), a[1],
                                a[2] if len(a) > 2 else None)

    def b_plural_category(a, line):
        arity(a, 1, 2, "صيغة_جمع", line)
        _num(a[0], "صيغة_جمع", line)
        locale = _text(a[1]) if len(a) > 1 else current_locale()
        return plural_category(locale, a[0])

    def b_plural_text(a, line):
        arity(a, 2, 3, "جمع_نص", line)
        _num(a[0], "جمع_نص", line)
        return plural_text(a[1], a[0], current_locale(),
                           a[2] if len(a) > 2 else None)

    def b_set_token(a, line):
        arity(a, 2, 2, "توكن_تصميم", line)
        canon, value = validate_token(_text(a[0]), a[1], line)
        tokens[_text(a[0])] = value
        if canon:
            tokens[canon] = value
            tokens[DESIGN_TOKENS[canon][1]] = value
        return a[1]

    def b_token(a, line):
        arity(a, 1, 1, "قيمة_توكن", line)
        canon = canonical_token(_text(a[0]))
        if canon:
            return tokens[canon]
        return tokens.get(_text(a[0]))

    def b_apply_tokens(a, line):
        arity(a, 1, 1, "طبق_توكنات", line)
        if not isinstance(a[0], dict):
            raise SahlError(
                "«طبق_توكنات» بتاخد قاموس: طبق_توكنات({\"حواف\": 24})", line)
        for name, value in a[0].items():
            b_set_token([name, value], line)
        return True

    def b_view(a, line):
        arity(a, 0, 2, "منظر_ثلاثي", line)
        height = a[0] if a and isinstance(a[0], (int, float)) else 280
        shape = a[1] if len(a) > 1 else "مكعب"
        if a and isinstance(a[0], str):  # منظر_ثلاثي("منشور")
            height, shape = 280, a[0]
        return make_3d_view(height, shape, line)

    def b_rotate(a, line):
        arity(a, 3, 3, "دور_ثلاثي", line)
        view = _view(a[0], "دور_ثلاثي", line)
        view["دوران_س"] = _clean_num(max(-85.0, min(85.0,
                                     _num(a[1], "دور_ثلاثي", line))))
        view["دوران_ص"] = _clean_num(_num(a[2], "دور_ثلاثي", line) % 360)
        return view

    def b_shape(a, line):
        arity(a, 2, 2, "شكل_ثلاثي", line)
        view = _view(a[0], "شكل_ثلاثي", line)
        view["شكل"] = "مكعب" if shape_3d_name(a[1], line) == "cube" \
            else "منشور"
        return view

    def b_color(a, line):
        arity(a, 2, 2, "لون_ثلاثي", line)
        view = _view(a[0], "لون_ثلاثي", line)
        if not isinstance(a[1], str) or not _HEX_COLOR.match(a[1].strip()):
            raise SahlError("لون_ثلاثي بياخد لون #RRGGBB", line)
        view["لون"] = a[1].strip().upper()
        return view

    def b_speed(a, line):
        arity(a, 2, 2, "سرعة_ثلاثي", line)
        view = _view(a[0], "سرعة_ثلاثي", line)
        view["سرعة"] = _clean_num(max(-360.0, min(360.0,
                                      _num(a[1], "سرعة_ثلاثي", line))))
        return view

    def b_pause(a, line):
        arity(a, 1, 2, "اوقف_ثلاثي", line)
        view = _view(a[0], "اوقف_ثلاثي", line)
        view["موقوف"] = bool(a[1]) if len(a) > 1 else True
        return view

    def b_state(a, line):
        arity(a, 1, 1, "حالة_ثلاثي", line)
        view = _view(a[0], "حالة_ثلاثي", line)
        return {k: view[k] for k in
                ("شكل", "ارتفاع", "دوران_س", "دوران_ص", "سرعة",
                 "لون", "لمسات", "موقوف")}

    def b_faces(a, line):
        arity(a, 1, 3, "وجوه_ثلاثي", line)
        return faces_3d(a[0], a[1] if len(a) > 1 else 0,
                        a[2] if len(a) > 2 else 0, line)

    def b_body(a, line):
        arity(a, 0, 6, "جسم_فيزيائي", line)
        vals = list(a) + [0, 0, 40, 40, 0, 0][len(a):]
        return make_body(*vals, line=line)

    def b_velocity(a, line):
        arity(a, 1, 3, "سرعة_فيزياء", line)
        body = _body(a[0], "سرعة_فيزياء", line)
        if len(a) == 1:
            return {"س": body["سرعة_س"], "ص": body["سرعة_ص"]}
        _set(body, "سرعة_س", _num(a[1], "سرعة_فيزياء", line))
        if len(a) > 2:
            _set(body, "سرعة_ص", _num(a[2], "سرعة_فيزياء", line))
        return body

    def b_gravity(a, line):
        arity(a, 1, 2, "جاذبية_فيزياء", line)
        body = _body(a[0], "جاذبية_فيزياء", line)
        if len(a) == 1:
            return body["جاذبية"]
        _set(body, "جاذبية", _num(a[1], "جاذبية_فيزياء", line))
        return body

    return {
        "جمع": b_plural, "ترجمة_جمع": b_plural, "plural": b_plural,
        "صيغة_جمع": b_plural_category,
        "plural_category": b_plural_category,
        "جمع_نص": b_plural_text, "plural_text": b_plural_text,
        "توكن_تصميم": b_set_token, "design_token": b_set_token,
        "قيمة_توكن": b_token, "token_value": b_token,
        "توكنات_تصميم": lambda a, line: (arity(a, 0, 0, "توكنات_تصميم", line),
                                         dict(tokens))[-1],
        "design_tokens": lambda a, line: dict(tokens),
        "طبق_توكنات": b_apply_tokens, "apply_tokens": b_apply_tokens,
        "منظر_ثلاثي": b_view, "view_3d": b_view, "scene_3d": b_view,
        "دور_ثلاثي": b_rotate, "rotate_3d": b_rotate,
        "شكل_ثلاثي": b_shape, "shape_3d": b_shape,
        "لون_ثلاثي": b_color, "color_3d": b_color,
        "سرعة_ثلاثي": b_speed, "speed_3d": b_speed,
        "اوقف_ثلاثي": b_pause, "pause_3d": b_pause,
        "خطوة_ثلاثي": lambda a, line: (arity(a, 2, 2, "خطوة_ثلاثي", line),
                                       step_3d(a[0], a[1], line))[-1],
        "step_3d": lambda a, line: step_3d(a[0], a[1], line),
        "محاكاة_لمس_ثلاثي": lambda a, line: (
            arity(a, 3, 3, "محاكاة_لمس_ثلاثي", line),
            drag_3d(a[0], a[1], a[2], line))[-1],
        "drag_3d": lambda a, line: drag_3d(a[0], a[1], a[2], line),
        "حالة_ثلاثي": b_state, "state_3d": b_state,
        "وجوه_ثلاثي": b_faces, "faces_3d": b_faces,
        "جسم_فيزيائي": b_body, "physics_body": b_body,
        "خطوة_فيزياء": lambda a, line: (
            arity(a, 2, 3, "خطوة_فيزياء", line),
            step_body(a[0], a[1], a[2] if len(a) > 2 else None, line))[-1],
        "step_physics": lambda a, line: step_body(
            a[0], a[1], a[2] if len(a) > 2 else None, line),
        "قوة_فيزيائية": lambda a, line: (
            arity(a, 3, 4, "قوة_فيزيائية", line),
            apply_force(a[0], a[1], a[2],
                        a[3] if len(a) > 3 else None, line))[-1],
        "apply_force": lambda a, line: apply_force(
            a[0], a[1], a[2], a[3] if len(a) > 3 else None, line),
        "سرعة_فيزياء": b_velocity, "velocity": b_velocity,
        "جاذبية_فيزياء": b_gravity, "gravity": b_gravity,
        "تصادم_أجسام": lambda a, line: (
            arity(a, 2, 2, "تصادم_أجسام", line),
            bodies_collide(a[0], a[1], line))[-1],
        "bodies_collide": lambda a, line: bodies_collide(a[0], a[1], line),
        "حل_تصادم": lambda a, line: (
            arity(a, 2, 2, "حل_تصادم", line),
            resolve_collision(a[0], a[1], line))[-1],
        "resolve_collision": lambda a, line: resolve_collision(a[0], a[1], line),
        "مسافة_سقوط": lambda a, line: (
            arity(a, 1, 2, "مسافة_سقوط", line),
            fall_distance(a[0], a[1] if len(a) > 1 else GRAVITY_DEFAULT,
                          line))[-1],
        "fall_distance": lambda a, line: fall_distance(
            a[0], a[1] if len(a) > 1 else GRAVITY_DEFAULT, line),
        "سرعة_سقوط": lambda a, line: (
            arity(a, 1, 3, "سرعة_سقوط", line),
            fall_speed(a[0], a[1] if len(a) > 1 else GRAVITY_DEFAULT,
                       a[2] if len(a) > 2 else 0, line))[-1],
        "fall_speed": lambda a, line: fall_speed(
            a[0], a[1] if len(a) > 1 else GRAVITY_DEFAULT,
            a[2] if len(a) > 2 else 0, line),
    }
