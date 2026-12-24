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

حدود صريحة: ده مصمم أساسي لشاشة واحدة بمكونات مسطحة — مفيش
معاينة حية لشكل أندرويد الحقيقي، ولا ربط أحداث غير اهتزاز الزر،
ولا صفحات متعددة. مكون «بطاقة» بيبدأ بطاقة جديدة وكل اللي بعده
يدخل جواها لحد البطاقة اللي بعدها.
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


def export_design(design, app_name=None):
    """تصميم كامل -> كود سهل. صيغ مقبولة (موجة 17)::

        {"app_name": "...", "components": [...]}          # شاشة واحدة
        {"app_name": "...", "pages": [{"name": "الرئيسية",
                                        "components": [...]}, ...]}
        [...]                                              # قائمة مباشرة

    متعدد الصفحات بيصدّر كتلة صفحة لكل صفحة + شريط تنقل لو أكتر
    من صفحة، وأسماء المتغيرات متفردة عبر الصفحات كلها.
    """
    if isinstance(design, list):
        return export_sahl(design, app_name or "تطبيقي")
    if not isinstance(design, dict):
        raise SahlError("التصميم لازم قاموس أو قائمة مكونات")
    name = app_name or design.get("app_name") or "تطبيقي"
    pages = design.get("pages")
    if not pages:
        return export_sahl(design.get("components") or [], name)
    if not isinstance(pages, list) or not all(
            isinstance(pg, dict) for pg in pages):
        raise SahlError("pages في التصميم لازم قائمة قواميس {name, components}")
    used_vars = set()
    lines = ["# اتولد بمصمم سهل البصري — عدّل براحتك، ده كود سهل عادي",
             f"تطبيق {_quote(name)} {{"]
    page_names = []
    for i, page in enumerate(pages):
        page_name = str(page.get("name") or f"صفحة {i + 1}").strip()
        if page_name in page_names:
            raise SahlError(f"اسم صفحة مكرر في التصميم: «{page_name}»")
        page_names.append(page_name)
        lines.append(f"    صفحة {_quote(page_name)} {{")
        lines.extend(_cards_lines(page.get("components") or [],
                                  used_vars, base=8))
        lines.append("    }")
    if len(page_names) > 1:
        lines.append("    شريط_تنقل {")
        for page_name in page_names[:5]:
            lines.append(f'        عنصر_تنقل {_quote(page_name)} '
                         'ايقونة "home"')
        lines.append("    }")
    lines.append("}")
    return "\n".join(lines) + "\n"


def default_components():
    return [
        {"type": "card", "label": "أهلاً بيك"},
        {"type": "description", "label": "دي شاشة اتعملت بالمصمم البصري"},
        {"type": "input", "placeholder": "اسمك", "var": "حقل_الاسم"},
        {"type": "button", "label": "ابدأ", "icon": "play_arrow"},
    ]


def generate_designer_html(app_name="تطبيقي", components=None):
    """صفحة المصمم كاملة كنص HTML مستقل (من غير أي مرجع خارجي)."""
    palette = [{"type": kind, "name": name, "props": props,
                "defaults": defaults}
               for kind, (name, props, defaults) in COMPONENTS.items()]
    initial = components if components is not None else default_components()
    # تحقق مبكر: تصميم غلط يفشل هنا مش في المتصفح
    export_sahl(initial, app_name)
    page = _TEMPLATE.replace("__APP_NAME__", html.escape(app_name or "تطبيقي"))
    page = page.replace("__PALETTE_JSON__",
                        json.dumps(palette, ensure_ascii=False))
    page = page.replace("__INITIAL_JSON__",
                        json.dumps(initial, ensure_ascii=False))
    return page


def write_designer(out="designer.html", app_name="تطبيقي", components=None):
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(generate_designer_html(app_name, components))
    return out


def main_designer(args):
    """تنفيذ أمر ``designer`` من CLI (انظر cli.py)."""
    if args.from_json:
        with open(args.from_json, encoding="utf-8") as f:
            design = json.load(f)
        out = args.out or "main.sahl"
        parent = os.path.dirname(os.path.abspath(out))
        os.makedirs(parent, exist_ok=True)
        source = export_design(design, args.app_name)
        with open(out, "w", encoding="utf-8") as f:
            f.write(source)
        if getattr(args, "json", False):
            pages = design.get("pages") if isinstance(design, dict) else None
            print(json.dumps({"ok": True, "command": "designer",
                              "out": os.path.abspath(out),
                              "pages": len(pages) if pages else 1,
                              "bytes": len(source.encode("utf-8"))},
                             ensure_ascii=False, indent=2))
        else:
            print(f"اتصدّر كود سهل من التصميم: {out}")
        return 0
    out = write_designer(args.out or "designer.html",
                         app_name=args.app_name or "تطبيقي")
    size_kb = os.path.getsize(out) / 1024
    if getattr(args, "json", False):
        print(json.dumps({"ok": True, "command": "designer",
                          "out": os.path.abspath(out),
                          "bytes": os.path.getsize(out),
                          "components": sorted(COMPONENTS)},
                         ensure_ascii=False, indent=2))
        return 0
    print(f"مصمم سهل البصري: {out} ({size_kb:.1f}KB، ملف واحد مستقل)")
    print("افتحه في أي متصفح: اسحب المكونات أو اضغط عليها، "
          "عدّل خصائصها، وصدّر كود سهل من تحت")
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
let components = __INITIAL_JSON__;
let selected = -1;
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
  const used = new Set(); const cards = []; let current = null;
  const line = c => {
    const d = specOf(c.type).defaults, g = k => c[k] ?? d[k] ?? "";
    switch (c.type) {
      case "title": return "        عنوان " + quote(g("label"));
      case "description": return "        وصف " + quote(g("label"));
      case "text": return "        متغير " + cleanVar(g("var"),"عرض_النص",used)
                          + " = نص_عرض(" + quote(g("label")) + ")";
      case "input": return "        متغير " + cleanVar(g("var"),"حقل_الادخال",used)
                           + " = حقل_ادخال(" + quote(g("placeholder")) + ")";
      case "switch": return "        متغير " + cleanVar(g("var"),"مفتاح_الخيار",used)
                            + " = مفتاح(" + quote(g("label")) + ")";
      case "progress": return "        متغير " + cleanVar(g("var"),"شريط_التقدم",used)
        + " = شريط_تقدم(" + Math.max(0, Math.min(100, parseInt(g("value")) || 0)) + ")";
      case "spacer": return "        مسافة "
        + Math.max(0, Math.min(200, parseInt(g("value")) || 0));
      case "labeled_input": return "        متغير " + cleanVar(g("var"),"حقل_موسوم_1",used)
        + " = حقل_موسوم(" + quote(g("label")) + "، " + quote(g("placeholder")) + ")";
      case "segmented": { const o = opts(g("options"), ["يومي","أسبوعي"]);
        return "        متغير " + cleanVar(g("var"),"فترة_مختارة",used)
        + " = اختيار_مقسم(" + listLit(o) + "، " + quote(o[0]) + ")"; }
      case "rating": return "        متغير " + cleanVar(g("var"),"تقييم_المستخدم",used)
        + " = تقييم_نجوم(" + Math.max(0, Math.min(5, parseInt(g("value")) || 0)) + ")";
      case "stepper": return "        متغير " + cleanVar(g("var"),"الكمية",used)
        + " = عداد_كمية(" + Math.max(0, parseInt(g("value")) || 1) + "، 0، 99)";
      case "slider": return "        متغير " + cleanVar(g("var"),"قيمة_المنزلق",used)
        + " = منزلق(" + quote(g("label")) + "، 0، 100، "
        + Math.max(0, Math.min(100, parseInt(g("value")) || 50)) + ")";
      case "checkbox": return "        متغير " + cleanVar(g("var"),"الموافقة",used)
        + " = مربع_اختيار(" + quote(g("label")) + ")";
      case "dropdown": return "        متغير " + cleanVar(g("var"),"المدينة_المختارة",used)
        + " = قائمة_منسدلة(" + quote(g("label")) + "، "
        + listLit(opts(g("options"), ["القاهرة"])) + ")";
      case "chips": return "        متغير " + cleanVar(g("var"),"الاهتمامات",used)
        + " = رقائق_اختيار(" + listLit(opts(g("options"), ["تقنية"])) + "، [])";
      case "stat": return "        بطاقة_إحصائية(" + quote(g("label")) + "، "
        + quote(g("placeholder")) + "، \"\"، \""
        + (/^[a-z][a-z0-9_]*$/.test(g("icon")) ? g("icon") : "bolt") + "\")";
      case "empty": return "        حالة_فارغة(\""
        + (/^[a-z][a-z0-9_]*$/.test(g("icon")) ? g("icon") : "search") + "\"، "
        + quote(g("label")) + "، " + quote(g("placeholder")) + ")";
      case "header": return "        ترويسة_صفحة(" + quote(g("label")) + "، "
        + quote(g("placeholder")) + "، \""
        + (/^[a-z][a-z0-9_]*$/.test(g("icon")) ? g("icon") : "home") + "\")";
      case "button": {
        const icon = /^[a-z][a-z0-9_]*$/.test(g("icon")) ? ' ايقونة "' + g("icon") + '"' : "";
        return "        زر " + quote(g("label")) + icon + " {\n"
             + "            اهتز(30)\n        }";
      }
    }
    return "";
  };
  for (const c of components) {
    if (c.type === "card") { current = {title:(c.label||"").trim(), body:[]};
                             cards.push(current); continue; }
    if (!current) { current = {title:"", body:[]}; cards.push(current); }
    current.body.push(line(c));
  }
  if (!cards.length) cards.push({title:"", body:['        وصف "شاشة فاضية"']});
  let out = "# اتولد بمصمم سهل البصري\nتطبيق "
          + quote($("appName").value || "تطبيقي") + " {\n";
  for (const card of cards) {
    out += "    بطاقة {\n";
    if (card.title) out += "        عنوان " + quote(card.title) + "\n";
    out += card.body.join("\n") + (card.body.length ? "\n" : "") + "    }\n";
  }
  return out + "}\n";
}
function previewText(c){
  return c.label || c.placeholder || (c.type === "spacer" ? "مسافة " + (c.value ?? 16)
         : c.type === "progress" ? "تقدم " + (c.value ?? 40) + "%" : specOf(c.type).name);
}
function render(){
  const canvas = $("canvas"); canvas.innerHTML = "";
  components.forEach((c, i) => {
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
  if (selected < 0 || !components[selected]) {
    box.innerHTML = '<p class="hint">اختار مكون من الشاشة</p>'; return;
  }
  const c = components[selected];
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
    mk("نسخ", () => { components.splice(selected + 1, 0,
                        JSON.parse(JSON.stringify(c))); selected++; render(); }),
    mk("حذف", () => { components.splice(selected, 1); selected = -1; render(); }));
  box.appendChild(actions);
}
function move(from, to){
  if (to < 0 || to >= components.length) return;
  const [item] = components.splice(from, 1);
  components.splice(to, 0, item); selected = to; render();
}
function addComponent(type, at){
  const item = Object.assign({type}, JSON.parse(JSON.stringify(specOf(type).defaults)));
  components.splice(at ?? components.length, 0, item);
  selected = at ?? components.length - 1; render();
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
  canvas.classList.remove("over"); dropAt(e, components.length); });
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
$("downloadJson").addEventListener("click", () =>
  download("design.json", JSON.stringify(
    {app_name:$("appName").value, components}, null, 2), "application/json"));
$("importJson").addEventListener("change", async e => {
  const design = JSON.parse(await e.target.files[0].text());
  components = design.components || design;
  if (design.app_name) $("appName").value = design.app_name;
  selected = -1; render();
});
render();
</script>
</body>
</html>
"""
