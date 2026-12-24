"""مصمم واجهة بصري أساسي (wave1.1): HTML مستقل سحب/إفلات -> كود سهل.

    python3 sahlc.py designer -o designer.html --app-name "تطبيقي"
    python3 sahlc.py designer --from-json design.json -o src/screens/home.sahl

الصفحة المتولدة ملف HTML واحد مستقل تماماً (CSS/JS جواه، مفيش أي
رابط خارجي ولا شبكة): لوحة مكونات على الجنب، سحب وإفلات على
اللوحة (أو ضغطة للإضافة — مهم على الموبايل)، إعادة ترتيب بالسحب
أو بأزرار فوق/تحت، تحرير خصائص المكون المحدد، وتصدير حي لكود
سهل (نسخ/تنزيل .sahl) + حفظ/استرجاع التصميم كـ JSON.

نفس منطق التصدير موجود في Python (``export_sahl``) وفي JS الصفحة،
والاختبارات بتتحقق إن كود Python بيتحلل وبيعدي الفحص الدلالي.

صفحات متعددة (موجة 32): تبويبات صفحات في الواجهة (إضافة/نسخ/
حذف/إعادة تسمية/أيقونة تنقل لكل صفحة)، وتصدير سهل/JSON متعدد
الصفحات بنفس منطق Python، واسترجاع الصيغة القديمة أحادية
الشاشة. شريط التنقل بياخد أول 5 صفحات (حد أندرويد العملي) وباقي
الصفحات بتتصدر وبتتوصل بـ«تنقل» — ده مكتوب تعليقاً في الكود
المصدّر، مش حذف صامت.

حدود صريحة: مكونات مسطحة جوه بطاقات — مفيش معاينة حية لشكل
أندرويد الحقيقي، ولا ربط أحداث غير اهتزاز الزر. مكون «بطاقة»
بيبدأ بطاقة جديدة وكل اللي بعده يدخل جواها لحد البطاقة اللي
بعدها.
"""
import html
import json
import os
import re

from .errors import SahlError

# نوع المكون -> (اسم عربي، خصائص قابلة للتحرير، قيم افتراضية)
COMPONENTS = {
    "title": ("عنوان", ["label"], {"label": "عنوان جديد"}),
    "description": ("وصف", ["label"], {"label": "وصف قصير هنا"}),
    "text": ("نص عرض", ["label", "var"],
             {"label": "نص يظهر للمستخدم", "var": "عرض_النص"}),
    "input": ("حقل إدخال", ["placeholder", "var"],
              {"placeholder": "اكتب هنا", "var": "حقل_الادخال"}),
    "button": ("زر", ["label", "icon"],
               {"label": "اضغط هنا", "icon": "add"}),
    "switch": ("مفتاح", ["label", "var"],
               {"label": "تفعيل الخيار", "var": "مفتاح_الخيار"}),
    "progress": ("شريط تقدم", ["value", "var"],
                 {"value": 40, "var": "شريط_التقدم"}),
    "spacer": ("مسافة", ["value"], {"value": 16}),
    "card": ("بطاقة جديدة", ["label"], {"label": "قسم جديد"}),
    # مكونات موجة 15 الغنية (موجة 17 في المصمم)
    "labeled_input": ("حقل موسوم", ["label", "placeholder", "var"],
                      {"label": "البريد الإلكتروني",
                       "placeholder": "name@example.com",
                       "var": "حقل_موسوم_1"}),
    "segmented": ("اختيار مقسم", ["options", "var"],
                  {"options": "يومي، أسبوعي، شهري", "var": "فترة_مختارة"}),
    "rating": ("تقييم نجوم", ["value", "var"],
               {"value": 4, "var": "تقييم_المستخدم"}),
    "stepper": ("عداد كمية", ["value", "var"],
                {"value": 1, "var": "الكمية"}),
    "slider": ("منزلق", ["label", "value", "var"],
               {"label": "السطوع", "value": 65, "var": "قيمة_المنزلق"}),
    "checkbox": ("مربع اختيار", ["label", "var"],
                 {"label": "أوافق على الشروط", "var": "الموافقة"}),
    "dropdown": ("قائمة منسدلة", ["label", "options", "var"],
                 {"label": "المدينة", "options": "القاهرة، الجيزة، الإسكندرية",
                  "var": "المدينة_المختارة"}),
    "chips": ("رقائق اختيار", ["options", "var"],
              {"options": "تقنية، سفر، طبخ", "var": "الاهتمامات"}),
    "stat": ("بطاقة إحصائية", ["label", "placeholder", "icon"],
             {"label": "المبيعات", "placeholder": "12,400",
              "icon": "bolt"}),
    "empty": ("حالة فارغة", ["label", "placeholder", "icon"],
              {"label": "مفيش نتائج", "placeholder": "جرّب بحث تاني",
               "icon": "search"}),
    "header": ("ترويسة صفحة", ["label", "placeholder", "icon"],
               {"label": "أهلا بيك", "placeholder": "وصف هادي",
                "icon": "home"}),
}

_VAR_RE = re.compile(r"^[^\W\d][\w]*$", re.UNICODE)
_ICON_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_RESERVED_VARS = {
    "تطبيق", "بطاقة", "صفحة", "زر", "عنوان", "وصف", "صف", "متغير",
    "دالة", "لو", "كرر", "رجع", "استورد", "حالة", "نص", "رقم",
}


def _quote(text):
    """نص سهل حرفي آمن: هروب الشرطة المائلة والتنصيص والأسطر."""
    escaped = (str(text).replace("\\", "\\\\").replace('"', '\\"')
               .replace("\n", "\\n").replace("\r", ""))
    return f'"{escaped}"'


def _clean_var(raw, fallback, used):
    var = re.sub(r"[^\w]", "_", str(raw or "").strip(), flags=re.UNICODE)
    if not var or var[0].isdigit() or not _VAR_RE.match(var) \
            or var in _RESERVED_VARS:
        var = fallback
    base, suffix = var, 2
    while var in used:
        var = f"{base}_{suffix}"
        suffix += 1
    used.add(var)
    return var


def _options_literal(raw, fallback):
    """خيارات من قائمة أو نص مفصول بفواصل -> حرفي قائمة سهل."""
    if isinstance(raw, (list, tuple)):
        options = [str(o).strip() for o in raw if str(o).strip()]
    else:
        options = [o.strip() for o in re.split(r"[,،]", str(raw or ""))
                   if o.strip()]
    if not options:
        options = fallback
    return "[" + "، ".join(_quote(o) for o in options) + "]", options


def validate_design(components):
    """أخطاء تصميم واضحة بموضع المكون: [{index, error}] (فاضية = سليم)."""
    errors = []
    if not isinstance(components, list):
        return [{"index": -1, "error": "التصميم لازم يكون قائمة مكونات"}]
    for i, comp in enumerate(components):
        if not isinstance(comp, dict):
            errors.append({"index": i,
                           "error": f"مكون رقم {i} مش قاموس JSON"})
            continue
        kind = comp.get("type")
        if kind not in COMPONENTS:
            errors.append({"index": i,
                           "error": f"نوع مكون مش معروف «{kind}» — "
                                    f"الأنواع: {'، '.join(COMPONENTS)}"})
            continue
        _name, props, _defaults = COMPONENTS[kind]
        for key in comp:
            if key != "type" and key not in props:
                errors.append({"index": i,
                               "error": f"خاصية «{key}» مش معروفة لمكون "
                                        f"{kind} (المتاح: {'، '.join(props)})"})
        if "value" in props and "value" in comp:
            try:
                float(comp["value"])
            except (TypeError, ValueError):
                errors.append({"index": i,
                               "error": f"قيمة value في مكون {kind} لازم رقم"})
    return errors


def _component_lines(comp, indent, used_vars):
    """أسطر سهل لمكون واحد (من غير تجميع البطاقات)."""
    if not isinstance(comp, dict) or comp.get("type") not in COMPONENTS:
        raise SahlError(
            f"نوع مكون مش معروف في التصميم: "
            f"«{comp.get('type') if isinstance(comp, dict) else comp}» "
            f"— الأنواع: {'، '.join(COMPONENTS)}")
    kind = comp["type"]
    _label, _props, defaults = COMPONENTS[kind]
    get = lambda key: comp.get(key, defaults.get(key, ""))
    pad = " " * indent
    if kind == "title":
        return [f"{pad}عنوان {_quote(get('label'))}"]
    if kind == "description":
        return [f"{pad}وصف {_quote(get('label'))}"]
    if kind == "text":
        var = _clean_var(get("var"), "عرض_النص", used_vars)
        return [f"{pad}متغير {var} = نص_عرض({_quote(get('label'))})"]
    if kind == "input":
        var = _clean_var(get("var"), "حقل_الادخال", used_vars)
        return [f"{pad}متغير {var} = حقل_ادخال({_quote(get('placeholder'))})"]
    if kind == "button":
        icon = str(get("icon") or "").strip()
        icon_part = f' ايقونة "{icon}"' if _ICON_RE.match(icon) else ""
        return [f"{pad}زر {_quote(get('label'))}{icon_part} {{",
                f"{pad}    اهتز(30)",
                f"{pad}}}"]
    if kind == "switch":
        var = _clean_var(get("var"), "مفتاح_الخيار", used_vars)
        return [f"{pad}متغير {var} = مفتاح({_quote(get('label'))})"]
    if kind == "progress":
        var = _clean_var(get("var"), "شريط_التقدم", used_vars)
        try:
            value = max(0, min(100, int(float(get("value")))))
        except (TypeError, ValueError):
            value = 0
        return [f"{pad}متغير {var} = شريط_تقدم({value})"]
    if kind == "spacer":
        try:
            value = max(0, min(200, int(float(get("value")))))
        except (TypeError, ValueError):
            value = 16
        return [f"{pad}مسافة {value}"]
    if kind == "labeled_input":
        var = _clean_var(get("var"), "حقل_موسوم_1", used_vars)
        return [f"{pad}متغير {var} = حقل_موسوم({_quote(get('label'))}، "
                f"{_quote(get('placeholder'))})"]
    if kind == "segmented":
        var = _clean_var(get("var"), "فترة_مختارة", used_vars)
        literal, options = _options_literal(get("options"),
                                            ["يومي", "أسبوعي"])
        return [f"{pad}متغير {var} = اختيار_مقسم({literal}، "
                f"{_quote(options[0])})"]
    if kind == "rating":
        var = _clean_var(get("var"), "تقييم_المستخدم", used_vars)
        try:
            value = max(0, min(5, int(float(get("value")))))
        except (TypeError, ValueError):
            value = 0
        return [f"{pad}متغير {var} = تقييم_نجوم({value})"]
    if kind == "stepper":
        var = _clean_var(get("var"), "الكمية", used_vars)
        try:
            value = max(0, int(float(get("value"))))
        except (TypeError, ValueError):
            value = 1
        return [f"{pad}متغير {var} = عداد_كمية({value}، 0، 99)"]
    if kind == "slider":
        var = _clean_var(get("var"), "قيمة_المنزلق", used_vars)
        try:
            value = max(0, min(100, int(float(get("value")))))
        except (TypeError, ValueError):
            value = 50
        return [f"{pad}متغير {var} = منزلق({_quote(get('label'))}، "
                f"0، 100، {value})"]
    if kind == "checkbox":
        var = _clean_var(get("var"), "الموافقة", used_vars)
        return [f"{pad}متغير {var} = مربع_اختيار({_quote(get('label'))})"]
    if kind == "dropdown":
        var = _clean_var(get("var"), "المدينة_المختارة", used_vars)
        literal, _opts = _options_literal(get("options"), ["القاهرة"])
        return [f"{pad}متغير {var} = قائمة_منسدلة({_quote(get('label'))}، "
                f"{literal})"]
    if kind == "chips":
        var = _clean_var(get("var"), "الاهتمامات", used_vars)
        literal, _opts = _options_literal(get("options"), ["تقنية"])
        return [f"{pad}متغير {var} = رقائق_اختيار({literal}، [])"]
    if kind == "stat":
        icon = str(get("icon") or "bolt").strip()
        icon = icon if _ICON_RE.match(icon) else "bolt"
        return [f"{pad}بطاقة_إحصائية({_quote(get('label'))}، "
                f"{_quote(get('placeholder'))}، \"\"، \"{icon}\")"]
    if kind == "empty":
        icon = str(get("icon") or "search").strip()
        icon = icon if _ICON_RE.match(icon) else "search"
        return [f"{pad}حالة_فارغة(\"{icon}\"، {_quote(get('label'))}، "
                f"{_quote(get('placeholder'))})"]
    if kind == "header":
        icon = str(get("icon") or "home").strip()
        icon = icon if _ICON_RE.match(icon) else "home"
        return [f"{pad}ترويسة_صفحة({_quote(get('label'))}، "
                f"{_quote(get('placeholder'))}، \"{icon}\")"]
    raise SahlError(f"نوع مكون مش مدعوم هنا: {kind}")   # card بره


def _cards_lines(components, used_vars, base=4):
    """مكونات -> أسطر بطاقات بإزاحة base (تجميع card كما هو)."""
    errors = validate_design(components)
    if errors:
        raise SahlError("تصميم غلط: " + "؛ ".join(
            f"مكون {e['index']}: {e['error']}" for e in errors[:3]))
    cards, current = [], None
    for comp in components:
        if isinstance(comp, dict) and comp.get("type") == "card":
            label = str(comp.get("label") or "").strip()
            current = (label or None, [])
            cards.append(current)
            continue
        if current is None:
            current = (None, [])
            cards.append(current)
        current[1].extend(_component_lines(comp, base + 4, used_vars))
    if not cards:
        cards = [(None, [" " * (base + 4) +
                         'وصف "شاشة فاضية — ضيف مكونات من المصمم"'])]
    pad = " " * base
    lines = []
    for title, body in cards:
        lines.append(f"{pad}بطاقة {{")
        if title:
            lines.append(f"{pad}    عنوان {_quote(title)}")
        lines.extend(body)
        lines.append(f"{pad}}}")
    return lines


def export_sahl(components, app_name="تطبيقي"):
    """قائمة مكونات (dicts) -> كود تطبيق سهل كامل قابل للفحص والبناء.

    مكون ``card`` بيفتح بطاقة جديدة وكل المكونات اللي بعده تدخل
    جواها. أسماء المتغيرات بتتنضف وبتتفرد تلقائياً عبر الشاشة كلها.
    """
    if not isinstance(components, list):
        raise SahlError("التصميم لازم يكون قائمة مكونات")
    lines = ["# اتولد بمصمم سهل البصري — عدّل براحتك، ده كود سهل عادي",
             f"تطبيق {_quote(app_name or 'تطبيقي')} {{"]
    lines.extend(_cards_lines(components, set(), base=4))
    lines.append("}")
    return "\n".join(lines) + "\n"


MAX_PAGES = 20
NAV_MAX_PAGES = 5
_PAGE_KEYS = {"name", "icon", "components"}
_DESIGN_KEYS = {"app_name", "components", "pages"}


def validate_design_document(design):
    """أخطاء تصميم كامل: [{page, index, error}] (فاضية = سليم).

    بيفحص الصفحات نفسها (اسم فاضي/مكرر، أيقونة غلط، مفاتيح
    مجهولة، أكتر من MAX_PAGES) ومكونات كل صفحة بموضعها.
    """
    errors = []

    def err(page, index, message):
        errors.append({"page": page, "index": index, "error": message})

    if isinstance(design, list):
        for e in validate_design(design):
            err(0, e["index"], e["error"])
        return errors
    if not isinstance(design, dict):
        return [{"page": -1, "index": -1,
                 "error": "التصميم لازم قاموس أو قائمة مكونات"}]
    for key in design:
        if key not in _DESIGN_KEYS:
            err(-1, -1, f"مفتاح تصميم مش معروف «{key}» "
                        f"(المتاح: {'، '.join(sorted(_DESIGN_KEYS))})")
    pages = design.get("pages")
    if pages is None:
        for e in validate_design(design.get("components") or []):
            err(0, e["index"], e["error"])
        return errors
    if not isinstance(pages, list) or not pages:
        err(-1, -1, "pages في التصميم لازم قائمة صفحات غير فاضية")
        return errors
    if len(pages) > MAX_PAGES:
        err(-1, -1, f"التصميم فيه {len(pages)} صفحة والحد "
                    f"{MAX_PAGES} — قسّمه أو قلّل الصفحات")
    seen = set()
    for i, page in enumerate(pages):
        if not isinstance(page, dict):
            err(i, -1, f"صفحة رقم {i} مش قاموس JSON")
            continue
        for key in page:
            if key not in _PAGE_KEYS:
                err(i, -1, f"مفتاح صفحة مش معروف «{key}» "
                           f"(المتاح: {'، '.join(sorted(_PAGE_KEYS))})")
        name = str(page.get("name") or "").strip()
        if not name:
            err(i, -1, f"صفحة رقم {i} من غير اسم")
        elif name in seen:
            err(i, -1, f"اسم صفحة مكرر في التصميم: «{name}»")
        seen.add(name)
        icon = str(page.get("icon") or "home").strip()
        if not _ICON_RE.match(icon):
            err(i, -1, f"أيقونة صفحة «{name}» غلط: «{icon}» "
                       "(أيقونة Material بحروف صغيرة وشرطة سفلية)")
        components = page.get("components")
        if components is None:
            components = []
        if not isinstance(components, list):
            err(i, -1, f"components صفحة «{name}» لازم قائمة")
            continue
        for e in validate_design(components):
            err(i, e["index"],
                f"صفحة «{name}»: {e['error']}")
    return errors


def normalize_design(design, app_name=None):
    """أي صيغة تصميم مقبولة -> {app_name, pages:[{name, icon,
    components}]} موحدة. غلط = SahlError بأول أخطاء التحقق."""
    errors = validate_design_document(design)
    if errors:
        raise SahlError("تصميم غلط: " + "؛ ".join(
            e["error"] for e in errors[:3]))
    if isinstance(design, list):
        return {"app_name": app_name or "تطبيقي",
                "pages": [{"name": "الرئيسية", "icon": "home",
                           "components": design}]}
    name = app_name or design.get("app_name") or "تطبيقي"
    if not design.get("pages"):
        return {"app_name": name,
                "pages": [{"name": "الرئيسية", "icon": "home",
                           "components": design.get("components") or []}]}
    return {"app_name": name, "pages": [
        {"name": str(pg["name"]).strip(),
         "icon": str(pg.get("icon") or "home").strip(),
         "components": pg.get("components") or []}
        for pg in design["pages"]]}


def export_design(design, app_name=None):
    """تصميم كامل -> كود سهل. صيغ مقبولة::

        {"app_name": "...", "components": [...]}          # شاشة واحدة
        {"app_name": "...", "pages": [{"name": "الرئيسية",
                                        "icon": "home",
                                        "components": [...]}, ...]}
        [...]                                              # قائمة مباشرة

    متعدد الصفحات بيصدّر كتلة صفحة لكل صفحة + شريط تنقل بأيقونة
    كل صفحة (أول 5 صفحات؛ الباقي بيتوصل بـ«تنقل» وده مكتوب
    تعليقاً)، وأسماء المتغيرات متفردة عبر الصفحات كلها.
    """
    if isinstance(design, list) or (
            isinstance(design, dict) and not design.get("pages")):
        normalized = normalize_design(design, app_name)
        return export_sahl(normalized["pages"][0]["components"],
                           normalized["app_name"])
    normalized = normalize_design(design, app_name)
    pages = normalized["pages"]
    used_vars = set()
    lines = ["# اتولد بمصمم سهل البصري — عدّل براحتك، ده كود سهل عادي",
             f"تطبيق {_quote(normalized['app_name'])} {{"]
    for page in pages:
        lines.append(f"    صفحة {_quote(page['name'])} {{")
        lines.extend(_cards_lines(page["components"], used_vars, base=8))
        lines.append("    }")
    if len(pages) > 1:
        lines.append("    شريط_تنقل {")
        for page in pages[:NAV_MAX_PAGES]:
            lines.append(f"        عنصر_تنقل {_quote(page['name'])} "
                         f"ايقونة {_quote(page['icon'])}")
        lines.append("    }")
        extra = pages[NAV_MAX_PAGES:]
        if extra:
            names = "، ".join(p["name"] for p in extra)
            lines.append(
                f"    # صفحات بره شريط التنقل (الحد {NAV_MAX_PAGES}): "
                f"{names} — اوصلها بأمر تنقل لاسم الصفحة")
    lines.append("}")
    return "\n".join(lines) + "\n"


def default_design(app_name="تطبيقي", starter_pages=1):
    """تصميم بداية: صفحة واحدة، أو 3 صفحات جاهزة لو starter_pages>=3
    (رئيسية/إحصائيات/إعدادات) كنقطة انطلاق متعددة الصفحات."""
    pages = [{"name": "الرئيسية", "icon": "home",
              "components": default_components()}]
    if starter_pages and starter_pages >= 2:
        pages.append({"name": "إحصائيات", "icon": "bar_chart",
                      "components": [
                          {"type": "card", "label": "ملخص اليوم"},
                          {"type": "stat", "label": "المهام المنجزة",
                           "placeholder": "12", "icon": "task_alt"},
                          {"type": "progress", "value": 65,
                           "var": "تقدم_اليوم"},
                          {"type": "segmented",
                           "options": "يومي، أسبوعي، شهري",
                           "var": "فترة_الملخص"}]})
    if starter_pages and starter_pages >= 3:
        pages.append({"name": "إعدادات", "icon": "settings",
                      "components": [
                          {"type": "card", "label": "التفضيلات"},
                          {"type": "switch", "label": "الإشعارات",
                           "var": "مفتاح_الاشعارات"},
                          {"type": "slider", "label": "حجم الخط",
                           "value": 50, "var": "حجم_الخط_المختار"},
                          {"type": "dropdown", "label": "اللغة",
                           "options": "العربية، English",
                           "var": "اللغة_المختارة"}]})
    return {"app_name": app_name or "تطبيقي", "pages": pages}


def default_components():
    return [
        {"type": "card", "label": "أهلاً بيك"},
        {"type": "description", "label": "دي شاشة اتعملت بالمصمم البصري"},
        {"type": "input", "placeholder": "اسمك", "var": "حقل_الاسم"},
        {"type": "button", "label": "ابدأ", "icon": "play_arrow"},
    ]


def generate_designer_html(app_name="تطبيقي", components=None,
                           design=None, starter_pages=1):
    """صفحة المصمم كاملة كنص HTML مستقل (من غير أي مرجع خارجي).

    التصميم الابتدائي: ``design`` كامل (متعدد الصفحات) أو
    ``components`` لشاشة واحدة، أو تصميم بداية بـ``starter_pages``
    صفحة (1 أو 2 أو 3+). تحقق مبكر: تصميم غلط يفشل هنا مش في
    المتصفح.
    """
    palette = [{"type": kind, "name": name, "props": props,
                "defaults": defaults}
               for kind, (name, props, defaults) in COMPONENTS.items()]
    if design is not None:
        initial = normalize_design(design, app_name)
    elif components is not None:
        initial = normalize_design(
            {"app_name": app_name or "تطبيقي", "components": components})
    else:
        initial = default_design(app_name or "تطبيقي", starter_pages)
    export_design(initial)
    page = _TEMPLATE.replace("__APP_NAME__",
                             html.escape(initial["app_name"]))
    page = page.replace("__PALETTE_JSON__",
                        json.dumps(palette, ensure_ascii=False))
    page = page.replace("__INITIAL_JSON__",
                        json.dumps(initial, ensure_ascii=False))
    return page


def write_designer(out="designer.html", app_name="تطبيقي",
                   components=None, design=None, starter_pages=1):
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(generate_designer_html(app_name, components,
                                       design=design,
                                       starter_pages=starter_pages))
    return out


def main_designer(args):
    """تنفيذ أمر ``designer`` من CLI (انظر cli.py)."""
    if getattr(args, "validate", None):
        with open(args.validate, encoding="utf-8") as f:
            design = json.load(f)
        errors = validate_design_document(design)
        normalized = None
        if not errors:
            normalized = normalize_design(design)
        report = {"ok": not errors, "command": "designer validate",
                  "file": os.path.abspath(args.validate),
                  "errors": errors,
                  "pages": len(normalized["pages"]) if normalized else 0,
                  "page_names": [p["name"] for p in normalized["pages"]]
                  if normalized else []}
        if getattr(args, "json", False):
            print(json.dumps(report, ensure_ascii=False, indent=2))
        elif errors:
            for e in errors:
                print(f"غلط: {e['error']}")
        else:
            print(f"التصميم سليم: {report['pages']} صفحة "
                  f"({'، '.join(report['page_names'])})")
        return 0 if not errors else 1
    if args.from_json:
        with open(args.from_json, encoding="utf-8") as f:
            design = json.load(f)
        out = args.out or "main.sahl"
        parent = os.path.dirname(os.path.abspath(out))
        os.makedirs(parent, exist_ok=True)
        source = export_design(design, args.app_name)
        normalized = normalize_design(design, args.app_name)
        with open(out, "w", encoding="utf-8") as f:
            f.write(source)
        if getattr(args, "json", False):
            print(json.dumps({"ok": True, "command": "designer",
                              "out": os.path.abspath(out),
                              "pages": len(normalized["pages"]),
                              "page_names": [p["name"]
                                             for p in normalized["pages"]],
                              "bytes": len(source.encode("utf-8"))},
                             ensure_ascii=False, indent=2))
        else:
            print(f"اتصدّر كود سهل من التصميم: {out} "
                  f"({len(normalized['pages'])} صفحة)")
        return 0
    starter = getattr(args, "starter_pages", 1) or 1
    out = write_designer(args.out or "designer.html",
                         app_name=args.app_name or "تطبيقي",
                         starter_pages=starter)
    size_kb = os.path.getsize(out) / 1024
    if getattr(args, "json", False):
        print(json.dumps({"ok": True, "command": "designer",
                          "out": os.path.abspath(out),
                          "bytes": os.path.getsize(out),
                          "starter_pages": starter,
                          "components": sorted(COMPONENTS)},
                         ensure_ascii=False, indent=2))
        return 0
    print(f"مصمم سهل البصري: {out} ({size_kb:.1f}KB، ملف واحد مستقل)")
    print("افتحه في أي متصفح: بدّل بين الصفحات من التبويبات، اسحب "
          "المكونات أو اضغط عليها، عدّل خصائصها، وصدّر كود سهل من تحت")
    return 0


_TEMPLATE = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>مصمم سهل البصري — __APP_NAME__</title>
<style>
  :root { --bg:#f4f6f3; --surface:#ffffff; --ink:#1d2521; --muted:#5c6a62;
          --line:#d8e0d9; --accent:#2e6f5e; --accent-ink:#ffffff; }
  * { box-sizing:border-box; font-family:system-ui,"Segoe UI",Tahoma,sans-serif; }
  body { margin:0; background:var(--bg); color:var(--ink); }
  header { padding:14px 18px; background:var(--surface);
           border-bottom:1px solid var(--line); display:flex; gap:10px;
           align-items:center; flex-wrap:wrap; }
  header h1 { font-size:18px; margin:0; }
  header input { flex:1; min-width:140px; padding:8px 10px; font-size:15px;
                 border:1px solid var(--line); border-radius:10px; }
  main { display:grid; grid-template-columns:190px 1fr 230px; gap:14px;
         padding:14px; align-items:start; }
  @media (max-width:820px){ main{grid-template-columns:1fr;} }
  section { background:var(--surface); border:1px solid var(--line);
            border-radius:16px; padding:12px; }
  section h2 { font-size:14px; margin:0 0 10px; color:var(--muted); }
  .palette-item { border:1px solid var(--line); border-radius:12px;
                  padding:10px; margin-bottom:8px; cursor:grab;
                  background:#fbfcfb; user-select:none; }
  .palette-item:active { cursor:grabbing; }
  #canvas { min-height:320px; border:2px dashed var(--line);
            border-radius:14px; padding:10px; }
  #canvas.over { border-color:var(--accent); }
  .comp { border:1px solid var(--line); border-radius:12px; padding:10px;
          margin-bottom:8px; background:#fbfcfb; cursor:pointer; }
  .comp.selected { border-color:var(--accent);
                   box-shadow:0 0 0 2px rgba(46,111,94,.25); }
  .comp .kind { font-size:11px; color:var(--muted); }
  .comp .preview { font-size:16px; margin-top:2px; }
  .comp.card { background:#eef4f0; border-style:solid; }
  .comp button, .actions button { border:1px solid var(--line);
      background:var(--surface); border-radius:9px; padding:5px 10px;
      cursor:pointer; font-size:13px; }
  .actions { display:flex; gap:8px; flex-wrap:wrap; margin-top:10px; }
  .actions button.primary { background:var(--accent);
                            color:var(--accent-ink); border-color:var(--accent); }
  label.field { display:block; font-size:13px; color:var(--muted);
                margin:10px 0 4px; }
  #props input { width:100%; padding:8px 10px; border:1px solid var(--line);
                 border-radius:10px; font-size:14px; }
  #export { width:100%; min-height:220px; direction:rtl; text-align:right;
            font-family:ui-monospace,Consolas,monospace; font-size:14px;
            border:1px solid var(--line); border-radius:12px; padding:10px; }
  .hint { font-size:12px; color:var(--muted); }
  .page-tabs { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:10px; }
  .page-tab { border:1px solid var(--line); background:#fbfcfb;
              border-radius:999px; padding:6px 14px; cursor:pointer;
              font-size:14px; }
  .page-tab.active { background:var(--accent); color:var(--accent-ink);
                     border-color:var(--accent); }
  .page-fields { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px; }
  .page-fields input { flex:1; min-width:110px; padding:7px 10px;
                       border:1px solid var(--line); border-radius:10px;
                       font-size:14px; }
</style>
</head>
<body>
<header>
  <h1>مصمم سهل البصري</h1>
  <input id="appName" value="__APP_NAME__" aria-label="اسم التطبيق">
</header>
<main>
  <section>
    <h2>المكونات — اسحب أو اضغط</h2>
    <div id="palette"></div>
  </section>
  <section>
    <h2>الصفحات</h2>
    <div class="page-tabs" id="pageTabs"></div>
    <div class="page-fields">
      <input id="pageName" aria-label="اسم الصفحة" placeholder="اسم الصفحة">
      <input id="pageIcon" aria-label="أيقونة التنقل" placeholder="home"
             dir="ltr">
    </div>
    <div class="actions" style="margin:0 0 10px">
      <button id="addPage">صفحة جديدة</button>
      <button id="duplicatePage">نسخ الصفحة</button>
      <button id="deletePage">حذف الصفحة</button>
    </div>
    <p class="hint" id="pageHint"></p>
    <h2>الشاشة</h2>
    <div id="canvas"></div>
    <p class="hint">اسحب أي مكون لإعادة ترتيبه، أو اضغط عليه لتحريره.
       «بطاقة جديدة» بتفتح بطاقة وكل اللي بعدها يدخل جواها.</p>
  </section>
  <section>
    <h2>الخصائص</h2>
    <div id="props"><p class="hint">اختار مكون من الشاشة</p></div>
  </section>
</main>
<section style="margin:0 14px 18px">
  <h2>كود سهل المصدّر</h2>
  <textarea id="export" readonly></textarea>
  <div class="actions">
    <button class="primary" id="downloadSahl">تنزيل .sahl</button>
    <button id="copySahl">نسخ الكود</button>
    <button id="downloadJson">حفظ التصميم JSON</button>
    <label class="hint">استرجاع: <input type="file" id="importJson"
           accept=".json,application/json"></label>
  </div>
</section>
<script>
"use strict";
const PALETTE = __PALETTE_JSON__;
const PROP_NAMES = {label:"النص", placeholder:"نص التلميح", icon:"الأيقونة (Material)",
                    var:"اسم المتغير", value:"القيمة",
                    options:"الخيارات (بفواصل)"};
const INITIAL = __INITIAL_JSON__;
let pages = INITIAL.pages;
let currentPage = 0;
let selected = -1;
const comps = () => pages[currentPage].components;
const $ = id => document.getElementById(id);
const specOf = type => PALETTE.find(p => p.type === type);

function quote(text){ return '"' + String(text ?? "")
  .replace(/\\/g,"\\\\").replace(/"/g,'\\"').replace(/\n/g,"\\n") + '"'; }
function cleanVar(raw, fallback, used){
  let v = String(raw || "").trim().replace(/[^\p{L}\p{N}_]/gu, "_");
  if (!v || /^[0-9]/.test(v)) v = fallback;
  const base = v; let n = 2;
  while (used.has(v)) v = base + "_" + (n++);
  used.add(v); return v;
}
function opts(raw, fallback){
  const list = Array.isArray(raw) ? raw.map(String)
    : String(raw || "").split(/[,،]/).map(x => x.trim()).filter(Boolean);
  return list.length ? list : fallback;
}
function listLit(list){ return "[" + list.map(quote).join("، ") + "]"; }
function exportSahl(){
  const used = new Set();
  const line = (c, pad) => {
    const d = specOf(c.type).defaults, g = k => c[k] ?? d[k] ?? "";
    switch (c.type) {
      case "title": return pad + "عنوان " + quote(g("label"));
      case "description": return pad + "وصف " + quote(g("label"));
      case "text": return pad + "متغير " + cleanVar(g("var"),"عرض_النص",used)
                          + " = نص_عرض(" + quote(g("label")) + ")";
      case "input": return pad + "متغير " + cleanVar(g("var"),"حقل_الادخال",used)
                           + " = حقل_ادخال(" + quote(g("placeholder")) + ")";
      case "switch": return pad + "متغير " + cleanVar(g("var"),"مفتاح_الخيار",used)
                            + " = مفتاح(" + quote(g("label")) + ")";
      case "progress": return pad + "متغير " + cleanVar(g("var"),"شريط_التقدم",used)
        + " = شريط_تقدم(" + Math.max(0, Math.min(100, parseInt(g("value")) || 0)) + ")";
      case "spacer": return pad + "مسافة "
        + Math.max(0, Math.min(200, parseInt(g("value")) || 0));
      case "labeled_input": return pad + "متغير " + cleanVar(g("var"),"حقل_موسوم_1",used)
        + " = حقل_موسوم(" + quote(g("label")) + "، " + quote(g("placeholder")) + ")";
      case "segmented": { const o = opts(g("options"), ["يومي","أسبوعي"]);
        return pad + "متغير " + cleanVar(g("var"),"فترة_مختارة",used)
        + " = اختيار_مقسم(" + listLit(o) + "، " + quote(o[0]) + ")"; }
      case "rating": return pad + "متغير " + cleanVar(g("var"),"تقييم_المستخدم",used)
        + " = تقييم_نجوم(" + Math.max(0, Math.min(5, parseInt(g("value")) || 0)) + ")";
      case "stepper": return pad + "متغير " + cleanVar(g("var"),"الكمية",used)
        + " = عداد_كمية(" + Math.max(0, parseInt(g("value")) || 1) + "، 0، 99)";
      case "slider": return pad + "متغير " + cleanVar(g("var"),"قيمة_المنزلق",used)
        + " = منزلق(" + quote(g("label")) + "، 0، 100، "
        + Math.max(0, Math.min(100, parseInt(g("value")) || 50)) + ")";
      case "checkbox": return pad + "متغير " + cleanVar(g("var"),"الموافقة",used)
        + " = مربع_اختيار(" + quote(g("label")) + ")";
      case "dropdown": return pad + "متغير " + cleanVar(g("var"),"المدينة_المختارة",used)
        + " = قائمة_منسدلة(" + quote(g("label")) + "، "
        + listLit(opts(g("options"), ["القاهرة"])) + ")";
      case "chips": return pad + "متغير " + cleanVar(g("var"),"الاهتمامات",used)
        + " = رقائق_اختيار(" + listLit(opts(g("options"), ["تقنية"])) + "، [])";
      case "stat": return pad + "بطاقة_إحصائية(" + quote(g("label")) + "، "
        + quote(g("placeholder")) + "، \"\"، \""
        + (/^[a-z][a-z0-9_]*$/.test(g("icon")) ? g("icon") : "bolt") + "\")";
      case "empty": return pad + "حالة_فارغة(\""
        + (/^[a-z][a-z0-9_]*$/.test(g("icon")) ? g("icon") : "search") + "\"، "
        + quote(g("label")) + "، " + quote(g("placeholder")) + ")";
      case "header": return pad + "ترويسة_صفحة(" + quote(g("label")) + "، "
        + quote(g("placeholder")) + "، \""
        + (/^[a-z][a-z0-9_]*$/.test(g("icon")) ? g("icon") : "home") + "\")";
      case "button": {
        const icon = /^[a-z][a-z0-9_]*$/.test(g("icon")) ? ' ايقونة "' + g("icon") + '"' : "";
        return pad + "زر " + quote(g("label")) + icon + " {\n"
             + pad + "    اهتز(30)\n" + pad + "}";
      }
    }
    return "";
  };
  const cardsOf = list => {
    const cards = []; let current = null;
    for (const c of list) {
      if (c.type === "card") { current = {title:(c.label||"").trim(), body:[]};
                               cards.push(current); continue; }
      if (!current) { current = {title:"", body:[]}; cards.push(current); }
      current.body.push(c);
    }
    if (!cards.length) cards.push({title:"", body:[]});
    return cards;
  };
  let out = "# اتولد بمصمم سهل البصري — عدّل براحتك، ده كود سهل عادي\nتطبيق "
          + quote($("appName").value || "تطبيقي") + " {\n";
  if (pages.length === 1) {
    for (const card of cardsOf(pages[0].components)) {
      out += "    بطاقة {\n";
      if (card.title) out += "        عنوان " + quote(card.title) + "\n";
      const body = card.body.map(c => line(c, "        "));
      if (!body.length && !card.title)
        body.push('        وصف "شاشة فاضية — ضيف مكونات من المصمم"');
      out += body.join("\n") + (body.length ? "\n" : "") + "    }\n";
    }
    return out + "}\n";
  }
  for (const page of pages) {
    out += "    صفحة " + quote(page.name) + " {\n";
    for (const card of cardsOf(page.components)) {
      out += "        بطاقة {\n";
      if (card.title) out += "            عنوان " + quote(card.title) + "\n";
      const body = card.body.map(c => line(c, "            "));
      if (!body.length && !card.title)
        body.push('            وصف "شاشة فاضية — ضيف مكونات من المصمم"');
      out += body.join("\n") + (body.length ? "\n" : "") + "        }\n";
    }
    out += "    }\n";
  }
  out += "    شريط_تنقل {\n";
  for (const page of pages.slice(0, 5)) {
    const icon = /^[a-z][a-z0-9_]*$/.test(page.icon || "") ? page.icon : "home";
    out += "        عنصر_تنقل " + quote(page.name)
         + ' ايقونة "' + icon + '"\n';
  }
  out += "    }\n";
  if (pages.length > 5)
    out += "    # صفحات بره شريط التنقل (الحد 5): "
         + pages.slice(5).map(p => p.name).join("، ")
         + " — اوصلها بأمر تنقل لاسم الصفحة\n";
  return out + "}\n";
}
function previewText(c){
  return c.label || c.placeholder || (c.type === "spacer" ? "مسافة " + (c.value ?? 16)
         : c.type === "progress" ? "تقدم " + (c.value ?? 40) + "%" : specOf(c.type).name);
}
function renderTabs(){
  const tabs = $("pageTabs"); tabs.innerHTML = "";
  pages.forEach((page, i) => {
    const tab = document.createElement("button");
    tab.className = "page-tab" + (i === currentPage ? " active" : "");
    tab.textContent = page.name;
    tab.addEventListener("click", () => {
      currentPage = i; selected = -1; render(); });
    tabs.appendChild(tab);
  });
  if (document.activeElement !== $("pageName"))
    $("pageName").value = pages[currentPage].name;
  if (document.activeElement !== $("pageIcon"))
    $("pageIcon").value = pages[currentPage].icon || "home";
  $("pageHint").textContent = pages.length > 5
    ? "شريط التنقل بياخد أول 5 صفحات؛ الباقي بيتوصل بأمر تنقل"
    : pages.length + " صفحة";
}
function uniquePageName(base){
  let name = base, n = 2;
  while (pages.some(p => p.name === name)) name = base + " " + (n++);
  return name;
}
function render(){
  renderTabs();
  const canvas = $("canvas"); canvas.innerHTML = "";
  comps().forEach((c, i) => {
    const el = document.createElement("div");
    el.className = "comp" + (c.type === "card" ? " card" : "")
                 + (i === selected ? " selected" : "");
    el.draggable = true; el.dataset.index = i;
    el.innerHTML = '<div class="kind"></div><div class="preview"></div>';
    el.querySelector(".kind").textContent = specOf(c.type).name;
    el.querySelector(".preview").textContent = previewText(c);
    el.addEventListener("click", () => { selected = i; render(); });
    el.addEventListener("dragstart", e =>
      e.dataTransfer.setData("text/plain", JSON.stringify({move:i})));
    el.addEventListener("dragover", e => e.preventDefault());
    el.addEventListener("drop", e => { e.preventDefault(); dropAt(e, i); });
    canvas.appendChild(el);
  });
  renderProps();
  $("export").value = exportSahl();
}
function renderProps(){
  const box = $("props"); box.innerHTML = "";
  if (selected < 0 || !comps()[selected]) {
    box.innerHTML = '<p class="hint">اختار مكون من الشاشة</p>'; return;
  }
  const c = comps()[selected];
  for (const prop of specOf(c.type).props) {
    const lab = document.createElement("label");
    lab.className = "field"; lab.textContent = PROP_NAMES[prop] || prop;
    const input = document.createElement("input");
    input.value = c[prop] ?? specOf(c.type).defaults[prop] ?? "";
    input.addEventListener("input", () => {
      c[prop] = prop === "value" ? Number(input.value) : input.value;
      render();
    });
    box.append(lab, input);
  }
  const actions = document.createElement("div"); actions.className = "actions";
  const mk = (text, fn) => { const b = document.createElement("button");
    b.textContent = text; b.addEventListener("click", fn); return b; };
  actions.append(
    mk("فوق", () => move(selected, selected - 1)),
    mk("تحت", () => move(selected, selected + 1)),
    mk("نسخ", () => { comps().splice(selected + 1, 0,
                        JSON.parse(JSON.stringify(c))); selected++; render(); }),
    mk("حذف", () => { comps().splice(selected, 1); selected = -1; render(); }));
  box.appendChild(actions);
}
function move(from, to){
  if (to < 0 || to >= comps().length) return;
  const [item] = comps().splice(from, 1);
  comps().splice(to, 0, item); selected = to; render();
}
function addComponent(type, at){
  const item = Object.assign({type}, JSON.parse(JSON.stringify(specOf(type).defaults)));
  comps().splice(at ?? comps().length, 0, item);
  selected = at ?? comps().length - 1; render();
}
function dropAt(event, at){
  let data; try { data = JSON.parse(event.dataTransfer.getData("text/plain")); }
  catch { return; }
  if (data.add) addComponent(data.add, at);
  else if (typeof data.move === "number") move(data.move, at);
}
for (const spec of PALETTE) {
  const el = document.createElement("div");
  el.className = "palette-item"; el.textContent = spec.name; el.draggable = true;
  el.addEventListener("dragstart", e =>
    e.dataTransfer.setData("text/plain", JSON.stringify({add:spec.type})));
  el.addEventListener("click", () => addComponent(spec.type));
  $("palette").appendChild(el);
}
const canvas = $("canvas");
canvas.addEventListener("dragover", e => { e.preventDefault();
                                            canvas.classList.add("over"); });
canvas.addEventListener("dragleave", () => canvas.classList.remove("over"));
canvas.addEventListener("drop", e => { e.preventDefault();
  canvas.classList.remove("over"); dropAt(e, comps().length); });
$("appName").addEventListener("input", render);
function download(name, text, type){
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], {type}));
  a.download = name; a.click(); URL.revokeObjectURL(a.href);
}
$("downloadSahl").addEventListener("click", () =>
  download("main.sahl", exportSahl(), "text/plain;charset=utf-8"));
$("copySahl").addEventListener("click", () =>
  navigator.clipboard && navigator.clipboard.writeText(exportSahl()));
$("addPage").addEventListener("click", () => {
  if (pages.length >= 20) { $("pageHint").textContent =
    "الحد الأقصى 20 صفحة"; return; }
  pages.push({name: uniquePageName("صفحة جديدة"), icon:"home",
              components:[{type:"card", label:"قسم جديد"},
                          {type:"description",
                           label:"وصف قصير هنا"}]});
  currentPage = pages.length - 1; selected = -1; render();
});
$("duplicatePage").addEventListener("click", () => {
  if (pages.length >= 20) { $("pageHint").textContent =
    "الحد الأقصى 20 صفحة"; return; }
  const copy = JSON.parse(JSON.stringify(pages[currentPage]));
  copy.name = uniquePageName(copy.name + " نسخة");
  pages.splice(currentPage + 1, 0, copy);
  currentPage++; selected = -1; render();
});
$("deletePage").addEventListener("click", () => {
  if (pages.length <= 1) { $("pageHint").textContent =
    "لازم صفحة واحدة على الأقل"; return; }
  pages.splice(currentPage, 1);
  currentPage = Math.max(0, currentPage - 1);
  selected = -1; render();
});
$("pageName").addEventListener("input", e => {
  const name = e.target.value.trim();
  if (!name) return;
  if (pages.some((p, i) => i !== currentPage && p.name === name)) {
    $("pageHint").textContent = "اسم الصفحة مكرر — اختار اسم تاني";
    return;
  }
  pages[currentPage].name = name; render();
});
$("pageIcon").addEventListener("input", e => {
  pages[currentPage].icon = e.target.value.trim() || "home";
  render();
});
$("downloadJson").addEventListener("click", () =>
  download("design.json", JSON.stringify(
    {app_name:$("appName").value, pages}, null, 2), "application/json"));
$("importJson").addEventListener("change", async e => {
  const design = JSON.parse(await e.target.files[0].text());
  if (Array.isArray(design))
    pages = [{name:"الرئيسية", icon:"home", components:design}];
  else if (Array.isArray(design.pages) && design.pages.length)
    pages = design.pages.map(p => ({name:p.name || "صفحة",
      icon:p.icon || "home", components:p.components || []}));
  else
    pages = [{name:"الرئيسية", icon:"home",
              components:design.components || []}];
  if (design.app_name) $("appName").value = design.app_name;
  currentPage = 0; selected = -1; render();
});
render();
</script>
</body>
</html>
"""
