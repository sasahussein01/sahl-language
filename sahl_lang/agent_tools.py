"""أدوات الوكلاء (wave13 / Task D): خطة + توليد مشروع ضخم + تحقق +
خط بناء/اختبار/لقطة شاشة + مخرجات JSON + مانيفست أدوات شبيه بـMCP.

الهدف: أي وكيل ذكاء اصطناعي يقدر يبني مشروع سهل ضخم متعدد الملفات،
يتحقق منه، يبني APK، يشغل اختباراته، ويصور من جوه التطبيق على محاكي/
جهاز حقيقي عبر adb — بأوامر واحدة ومخرجات JSON قابلة للقراءة الآلية.

حدود صريحة (مش ادعاءات):
- اللقطة من الجهاز/المحاكي بـ ``adb exec-out screencap -p``. مفيش API
  لقطة جوه التطبيق في رن تايم سهل حالياً، فمش بنخترع واحدة؛ لو مفيش
  adb أو مفيش جهاز متصل، الأمر بيفشل برسالة واضحة وسبب مصنّف
  (``adb_missing`` / ``no_device`` / ``unauthorized`` / ``offline``)
  ومبيعملش صورة وهمية أبداً.
- المانيفست ``tools/agent-tools.json`` شبيه بـMCP (أسماء + مخططات
  إدخال) عشان الوكلاء تكتشف الأوامر، لكنه مش خادم MCP حي.
- التبعيات المقترحة للميزات مش بتتضاف لوحدها (حصة النت وحجم APK):
  لازم ``--deps`` صراحة، والتنزيل نفسه بـ ``deps --fetch`` بس.
"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import time

from . import __version__
from .errors import SahlError
from .project import REPO_ROOT, WORKFLOW_YML, slugify

# ---------------------------------------------------------------- كتالوج الميزات
# كل ميزة: عنوان عربي، أيقونة Material من مجموعة سهل المعروفة، صلاحيات،
# وصف، عناصر قائمة بداية، وتبعيات مقترحة (مش مضافة تلقائياً).
# (slug, title, icon, permissions, description, items, suggested_deps)
_FEATURE_ROWS = [
    ("onboarding", "البداية", "rocket_launch", [],
     "شاشات ترحيب وشرح سريع قبل أول استخدام.",
     ["أهلا بيك", "إزاي تبدأ", "اختر اهتماماتك"], []),
    ("auth", "تسجيل الدخول", "security", [],
     "واجهة دخول وإنشاء حساب واستعادة كلمة سر (الربط بالخادم على الوكيل).",
     ["دخول", "حساب جديد", "نسيت كلمة السر"], []),
    ("profile", "البروفايل", "contacts", [],
     "بيانات المستخدم وتعديلها وصورته وحالته.",
     ["بياناتي", "تعديل البروفايل", "الحساب"], []),
    ("search", "البحث", "search", [],
     "بحث وفلاتر واقتراحات وسجل بحث.",
     ["ابحث هنا", "الأكثر بحثاً", "فلاتر"], []),
    ("favorites", "المفضلة", "favorite", [],
     "عناصر محفوظة ومجلدات مفضلة ومشاركتها.",
     ["المحفوظة", "مجلداتي", "مشاركة المفضلة"], []),
    ("notifications", "الإشعارات", "notifications", ["اشعارات"],
     "قائمة إشعارات وإعداداتها وتنبيهات مجدولة.",
     ["جديد", "سابقاً", "إعدادات التنبيه"], ["workmanager"]),
    ("store", "المتجر", "apps", ["انترنت"],
     "كتالوج منتجات وفئات وعروض وتفاصيل منتج.",
     ["المنتجات", "الفئات", "العروض"], []),
    ("cart", "سلة الشراء", "add", [],
     "عناصر السلة والكميات والإجمالي والخصومات.",
     ["عناصر السلة", "كود خصم", "الإجمالي"], []),
    ("checkout", "إتمام الشراء", "check_circle", ["انترنت"],
     "عنوان التوصيل ومراجعة الطلب (بوابة الدفع الحقيقية على الوكيل).",
     ["العنوان", "مراجعة الطلب", "تأكيد"], []),
    ("orders", "الطلبات", "schedule", ["انترنت"],
     "سجل الطلبات وحالتها وتتبعها وإعادة طلبها.",
     ["طلباتي", "قيد التنفيذ", "تم التوصيل"], []),
    ("chat", "المحادثة", "send", ["انترنت"],
     "محادثات ورسائل وحالة قراءة (الخادم على الوكيل).",
     ["المحادثات", "رسالة جديدة", "المجموعات"], []),
    ("ai", "المساعد الذكي", "bolt", ["انترنت"],
     "محادثة ذكاء اصطناعي؛ الرد الحقيقي محتاج مفتاح API من تخزين آمن.",
     ["اسأل المساعد", "اقتراحات", "سجل المحادثات"], []),
    ("browser", "المتصفح", "wifi", ["انترنت"],
     "متصفح ويب بتبويبات وسجل ومفضلة وتنزيلات.",
     ["افتح موقعاً", "المفضلة", "السجل"], ["webkit"]),
    ("maps", "الخرائط", "map", ["موقع", "انترنت"],
     "خريطة وموقع حالي وأماكن قريبة واتجاهات.",
     ["موقعي", "أماكن قريبة", "اتجاهات"], []),
    ("camera", "الكاميرا", "photo_library", ["كاميرا"],
     "التقاط صور ومعاينتها وحفظها ومشاركتها.",
     ["التقط صورة", "معرضي", "آخر صورة"], []),
    ("media", "الوسائط", "play_arrow", ["انترنت"],
     "فيديو وصوت وصور بقوائم تشغيل.",
     ["فيديو", "صوت", "صور"], ["media3"]),
    ("music", "الموسيقى", "mic", ["انترنت"],
     "مكتبة أغاني وقوائم تشغيل ومشغل.",
     ["أغانيّ", "قوائم التشغيل", "الأخيرة"], ["media3"]),
    ("files", "الملفات", "folder_open", [],
     "تصفح ملفات وفتحها ومشاركتها وحفظها.",
     ["ملفاتي", "الأخيرة", "المحفوظة"], []),
    ("charts", "الرسوم والإحصائيات", "calculate", [],
     "رسوم بيانية ومؤشرات وتقارير دورية.",
     ["اليوم", "الأسبوع", "الشهر"], []),
    ("tasks", "المهام", "check_circle", ["اهتزاز"],
     "مهام وأولويات ومواعيد وإنجاز يومي.",
     ["مهام اليوم", "القادمة", "المنجزة"], []),
    ("notes", "الملاحظات", "edit", [],
     "ملاحظات نصية وبحث وتثبيت وتصنيفات.",
     ["كل الملاحظات", "المثبتة", "ملاحظة جديدة"], []),
    ("expenses", "المصروفات", "calculate", ["اهتزاز"],
     "تسجيل مصروفات وفئات وميزانية شهرية.",
     ["مصروفات اليوم", "الفئات", "الميزانية"], []),
    ("weather", "الطقس", "cloud", ["انترنت", "موقع_تقريبي"],
     "طقس حالي وتوقعات أسبوعية وتنبيهات.",
     ["الآن", "اليوم", "الأسبوع"], []),
    ("game", "اللعبة", "touch_app", ["اهتزاز"],
     "لعبة 2D بلوحة رسم ونقاط ومستويات.",
     ["العب", "النقاط", "المستويات"], []),
    ("database", "البيانات المحلية", "storage", [],
     "حفظ منظم على الجهاز واسترجاع ونسخ احتياطي محلي.",
     ["السجلات", "بحث محلي", "نسخة احتياطية"], ["room"]),
    ("help", "المساعدة", "info", [],
     "أسئلة شائعة ودعم وشرح الاستخدام.",
     ["أسئلة شائعة", "تواصل معنا", "عن التطبيق"], []),
]

FEATURES = {
    slug: {"slug": slug, "title": title, "icon": icon,
           "permissions": list(perms), "description": desc,
           "items": list(items), "suggested_deps": list(deps)}
    for slug, title, icon, perms, desc, items, deps in _FEATURE_ROWS
}

PRESETS = {
    "minimal": [],
    "standard": ["search", "favorites", "notifications", "profile"],
    "productivity": ["tasks", "notes", "expenses", "charts",
                     "notifications", "search"],
    "commerce": ["store", "cart", "checkout", "orders", "favorites",
                 "search", "profile", "notifications"],
    "social": ["onboarding", "auth", "profile", "chat", "ai",
               "notifications", "search", "media"],
    "media": ["media", "music", "camera", "files", "browser", "favorites"],
    "huge": list(FEATURES),
    "all": list(FEATURES),
}

# إصدارات مثبّتة معروفة لتبعيات الكتالوج (المجرّبة في docs/dependencies.md)
_DEP_VERSIONS = {
    "material": "1.12.0", "lottie": "6.5.2", "media3": "1.11.2",
    "room": "2.8.5", "workmanager": "2.12.0", "webkit": "1.14.0",
    "credentials": "1.5.0",
}

_SLUG_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_COORD_RE = re.compile(r"^[\w.\-]+:[\w.\-]+:[\w.\-+]+$")


def _csv(value):
    """قائمة من نص مفصول بفواصل (أو قائمة جاهزة) من غير تكرار."""
    if value is None:
        return []
    parts = value if isinstance(value, (list, tuple)) else str(value).split(",")
    out = []
    for part in parts:
        part = str(part).strip()
        if part and part not in out:
            out.append(part)
    return out


def resolve_features(features=None, preset=None):
    """يدمج preset + features صريحة ويرجع قائمة slugs مرتبة بترتيب الكتالوج."""
    chosen = []
    if preset:
        if preset not in PRESETS:
            raise SahlError(
                f"preset مش معروف: «{preset}» — المتاح: {', '.join(PRESETS)}")
        chosen += PRESETS[preset]
    for slug in _csv(features):
        if slug not in FEATURES:
            raise SahlError(
                f"ميزة مش معروفة: «{slug}» — المتاح: {', '.join(FEATURES)}")
        chosen.append(slug)
    if not chosen and not preset and not features:
        chosen = list(PRESETS["standard"])
    return [slug for slug in FEATURES if slug in set(chosen)]


def _check_slugs(values, what):
    out = []
    for value in _csv(values):
        slug = value.replace("-", "_")
        if not _SLUG_RE.match(slug):
            raise SahlError(
                f"{what} لازم slug لاتيني صغير (a-z و0-9 و_): «{value}»")
        if slug not in out:
            out.append(slug)
    return out


def resolve_deps(deps):
    """أسماء كتالوج أو إحداثيات Maven مثبّتة -> قائمة إدخالات sahl.json."""
    from .deps import CATALOG
    out = []
    for dep in _csv(deps):
        if _COORD_RE.match(dep):
            entry = dep
        elif dep in CATALOG and dep in _DEP_VERSIONS:
            entry = {"name": dep, "version": _DEP_VERSIONS[dep]}
        elif dep in CATALOG:
            raise SahlError(
                f"التبعية «{dep}» محتاجة إصدار مثبّت صريح بصيغة "
                f"group:artifact:version (شوف docs/dependencies.md)")
        else:
            raise SahlError(
                f"تبعية مش معروفة: «{dep}» — أسماء الكتالوج: "
                f"{', '.join(sorted(CATALOG))} أو إحداثيات group:artifact:version")
        if entry not in out:
            out.append(entry)
    return out


def _permissions_for(slugs):
    perms = ["اهتزاز"]
    for slug in slugs:
        for perm in FEATURES[slug]["permissions"]:
            if perm not in perms:
                perms.append(perm)
    return perms


def _suggested_deps(slugs):
    out = []
    for slug in slugs:
        for dep in FEATURES[slug]["suggested_deps"]:
            if dep not in out:
                out.append(dep)
    return out


def _title_of(slug):
    return slug.replace("_", " ").title()


# ---------------------------------------------------------------- الخطة
def plan_project(name, features=None, preset=None, pages=None,
                 components=None, assets=None, deps=None):
    """خطة مشروع ضخم من غير كتابة أي ملف: شجرة وعدادات وأوامر وحدود."""
    slugs = resolve_features(features, preset)
    page_slugs = _check_slugs(pages, "الصفحة")
    comp_slugs = _check_slugs(components, "المكون")
    asset_list = _csv(assets)
    dep_entries = resolve_deps(deps)
    files = _project_files(name, slugs, page_slugs, comp_slugs, asset_list,
                           dep_entries)
    sahl_files = [f for f in files if f.endswith(".sahl")]
    return {
        "ok": True,
        "command": "agent plan",
        "name": name,
        "preset": preset or ("custom" if features else "standard"),
        "features": [{"slug": s, "title": FEATURES[s]["title"],
                      "icon": FEATURES[s]["icon"],
                      "permissions": FEATURES[s]["permissions"],
                      "suggested_deps": FEATURES[s]["suggested_deps"]}
                     for s in slugs],
        "extra_pages": page_slugs,
        "extra_components": comp_slugs,
        "assets": asset_list,
        "permissions": _permissions_for(slugs),
        "dependencies": dep_entries,
        "suggested_dependencies": _suggested_deps(slugs),
        "counts": {
            "files": len(files),
            "sahl_files": len(sahl_files),
            "features": len(slugs),
            "pages": 2 + len(slugs) + len(page_slugs),
            "tests": 1 + len(slugs),
        },
        "tree": sorted(files),
        "commands": [
            f"python3 sahlc.py agent scaffold {name} --preset "
            f"{preset or 'standard'}"
            + (f" --features {','.join(slugs)}" if slugs else "")
            + " --json",
            f"python3 sahlc.py agent verify {name} --json",
            f"python3 sahlc.py agent pipeline {name} -o app.apk --json",
            f"python3 sahlc.py agent pipeline {name} -o app.apk "
            f"--screenshot build/screen.png --json",
            "python3 sahlc.py agent tools --json",
        ],
        "notes": [
            "المشروع كله سهل بس؛ Java بتتولد في build/ من المترجم.",
            "التبعيات المقترحة مش مضافة لوحدها؛ ضيفها بـ --deps صراحة "
            "ونزّلها بـ deps --fetch (حجم وحصة نت).",
            "اللقطة محتاجة محاكي/جهاز متصل بـ adb؛ من غيره pipeline "
            "بيبلغ بفشل صريح ومبيخترعش صورة.",
            "صفحات الدفع/الدخول/الذكاء واجهات بداية؛ الربط الحقيقي "
            "(بوابة دفع/خادم/مفتاح API) على الوكيل ومش مدّعى جاهز.",
        ],
    }


# ---------------------------------------------------------------- توليد الملفات
def _feature_files(slug):
    f = FEATURES[slug]
    title, icon, items = f["title"], f["icon"], f["items"]
    items_sahl = "\n".join(
        f'            عنصر_قائمة "{item}" ايقونة "{icon}" '
        f'{{ تنبيه "{title}: {item}" }}' for item in items)
    return {
        f"src/features/{slug}/screen.sahl": f'''# شاشة «{title}» — {f["description"]}
دالة screen_{slug}() {{
    بطاقة {{
        عنوان "{title}"
        وصف ملخص_{slug}()
        قائمة {{
{items_sahl}
        }}
        زر "إجراء {title}" ايقونة "{icon}" {{
            تنبيه "اتنفذ إجراء {title}"
            اهتز(30)
        }}
    }}
    component_{slug}()
}}
''',
        f"src/features/{slug}/component.sahl": f'''# مكون واجهة قابل لإعادة الاستخدام لميزة «{title}»
دالة component_{slug}() {{
    بطاقة {{
        عنوان "{title} — ملخص"
        وصف "عدد عناصر {title}: " + نص(عدد_{slug}())
        شارة "جديد"
    }}
}}
''',
        f"src/features/{slug}/service.sahl": f'''# خدمة «{title}»: منطق نقي قابل للاختبار بالمفسر (من غير واجهة)
دالة ملخص_{slug}() {{
    رجع "{f["description"]}"
}}

دالة عدد_{slug}() {{
    رجع {len(items)}
}}

دالة تحقق_{slug}(قيمة_مدخلة) {{
    لو قيمة_مدخلة == "" {{
        رجع غلط
    }}
    رجع صح
}}
''',
        f"src/features/{slug}/model.sahl": f'''# نموذج بيانات «{title}»
صنف نموذج_{slug} {{
    متغير الاسم = ""
    متغير الحالة = "جديد"
    دالة انشئ(اسم_جديد) {{
        نفسه.الاسم = اسم_جديد
    }}
    دالة ملخص() {{
        رجع نفسه.الاسم + " (" + نفسه.الحالة + ")"
    }}
}}
''',
        f"tests/test_{slug}.sahl": f'''# اختبار ميزة «{title}» — خدمة ونموذج
استورد "../src/features/{slug}/service.sahl"
استورد "../src/features/{slug}/model.sahl"

لو عدد_{slug}() != {len(items)} {{
    ارمي "عدد عناصر {title} غلط"
}}
لو تحقق_{slug}("") != غلط {{
    ارمي "التحقق لازم يرفض الفاضي في {title}"
}}
لو تحقق_{slug}("قيمة") != صح {{
    ارمي "التحقق لازم يقبل قيمة في {title}"
}}
متغير عنصر_تجربة = نموذج_{slug}("تجربة")
لو عنصر_تجربة.ملخص() != "تجربة (جديد)" {{
    ارمي "ملخص نموذج {title} غلط"
}}
اطبع "ناجح: {title}"
''',
        f"assets/data/{slug}.json": json.dumps(
            {"feature": slug, "title": title, "items": items},
            ensure_ascii=False, indent=2) + "\n",
    }


def _project_files(name, slugs, page_slugs, comp_slugs, asset_list,
                   dep_entries, theme="calm-light", package=None):
    """قاموس {مسار نسبي: محتوى} لشجرة المشروع الضخم كاملة."""
    slug_name = slugify(name, fallback="")
    package = package or (
        f"com.mostafa.{slug_name.replace('-', '')}" if slug_name
        else "com.mostafa.sahlapp")
    perms = _permissions_for(slugs)
    config = {
        "name": name, "package": package, "entry": "src/main.sahl",
        "version": "1.0.0", "permissions": perms, "theme": theme,
        "hot_reload": {"enabled": True, "watch": ["src"], "debounce_ms": 300},
        "integrations": [], "assets": "assets",
        "icon": {"letter": name[:1] or "س", "gradient": ["#0F766E", "#F59E0B"]},
        "agent": {
            "generated_by": "sahlc agent scaffold",
            "features": slugs, "extra_pages": page_slugs,
            "extra_components": comp_slugs,
            "suggested_dependencies": _suggested_deps(slugs),
        },
    }
    if dep_entries:
        config["dependencies"] = dep_entries

    imports = ['استورد "state.sahl"', 'استورد "themes/theme.sahl"',
               'استورد "utils/format.sahl"', 'استورد "utils/validate.sahl"',
               'استورد "models/item.sahl"', 'استورد "models/user.sahl"',
               'استورد "services/storage.sahl"',
               'استورد "services/api.sahl"',
               'استورد "services/analytics.sahl"',
               'استورد "components/header.sahl"',
               'استورد "components/empty_state.sahl"',
               'استورد "components/stat_card.sahl"',
               'استورد "components/action_row.sahl"']
    for slug in slugs:
        imports += [f'استورد "features/{slug}/model.sahl"',
                    f'استورد "features/{slug}/service.sahl"',
                    f'استورد "features/{slug}/component.sahl"',
                    f'استورد "features/{slug}/screen.sahl"']
    for slug in comp_slugs:
        imports.append(f'استورد "components/{slug}.sahl"')
    imports += ['استورد "screens/home.sahl"']
    for slug in page_slugs:
        imports.append(f'استورد "screens/{slug}.sahl"')
    imports.append('استورد "screens/settings.sahl"')

    perm_lines = "\n".join(f'    صلاحية "{p}"' for p in perms)
    page_blocks = ['''    صفحة "الرئيسية" ايقونة "home" {
        screen_home()
    }''']
    for slug in slugs:
        f = FEATURES[slug]
        page_blocks.append(
            f'    صفحة "{f["title"]}" ايقونة "{f["icon"]}" {{\n'
            f'        screen_{slug}()\n    }}')
    for slug in page_slugs:
        page_blocks.append(
            f'    صفحة "{_title_of(slug)}" ايقونة "apps" {{\n'
            f'        screen_{slug}()\n    }}')
    page_blocks.append('''    صفحة "الإعدادات" ايقونة "settings" {
        screen_settings()
    }''')
    # شريط سفلي هادي: 5 عناصر بالكتير مهما كبر المشروع (باقي الصفحات
    # بتتفتح من قائمة الرئيسية) — النمو في العمق مش تكديس على الشاشة.
    nav = ['        عنصر_تنقل "الرئيسية" ايقونة "home"']
    for slug in slugs[:3]:
        f = FEATURES[slug]
        nav.append(f'        عنصر_تنقل "{f["title"]}" ايقونة "{f["icon"]}"')
    nav.append('        عنصر_تنقل "الإعدادات" ايقونة "settings"')

    home_items = "\n".join(
        f'            عنصر_قائمة "{FEATURES[s]["title"]}" '
        f'ايقونة "{FEATURES[s]["icon"]}" '
        f'{{ تنقل "{FEATURES[s]["title"]}" }}' for s in slugs)
    home_items += "".join(
        f'\n            عنصر_قائمة "{_title_of(s)}" ايقونة "apps" '
        f'{{ تنقل "{_title_of(s)}" }}' for s in page_slugs)

    feature_rows = "\n".join(
        f"| {s} | {FEATURES[s]['title']} | {FEATURES[s]['description']} | "
        f"{', '.join(FEATURES[s]['permissions']) or '—'} | "
        f"{', '.join(FEATURES[s]['suggested_deps']) or '—'} |"
        for s in slugs) or "| — | — | مشروع أساسي من غير ميزات إضافية | — | — |"

    files = {
        "sahl.json": json.dumps(config, ensure_ascii=False, indent=2) + "\n",
        "README.md": f"""# {name}

تطبيق أندرويد ضخم مكتوب بلغة سهل بس، اتولد بـ
`python3 sahlc.py agent scaffold` ({len(slugs)} ميزة،
{2 + len(slugs) + len(page_slugs)} صفحة).

## أوامر الوكيل
- خطة من غير كتابة: `python3 sahlc.py agent plan {name} --json`
- تحقق (doctor + check + test): `python3 sahlc.py agent verify . --json`
- بناء + اختبار: `python3 sahlc.py agent pipeline . -o app.apk --json`
- بناء + لقطة من المحاكي/الجهاز:
  `python3 sahlc.py agent pipeline . -o app.apk --screenshot build/screen.png --json`
- لقطة بس: `python3 sahlc.py screenshot -o build/screen.png --json`
- أدوات الوكيل (مانيفست): `python3 sahlc.py agent tools --json`

اللقطة محتاجة محاكي/جهاز متصل بـ adb؛ من غيره الأمر بيفشل برسالة
واضحة ومبيعملش صورة وهمية.
""",
        "AGENTS.md": f"""# دليل الوكلاء — {name}

1. المشروع كله سهل بس؛ ممنوع Java/Kotlin يدوياً (المترجم بيولدها في
   `build/`). الملفات المستوردة مفيهاش كتلة تطبيق.
2. شجرة كاملة: كل ميزة في `src/features/<slug>/`
   (screen/component/service/model) واختبارها في `tests/test_<slug>.sahl`
   وبياناتها في `assets/data/<slug>.json`.
3. قبل التسليم: `python3 sahlc.py agent pipeline . -o app.apk --json`
   (verify + build + test). للقطة حقيقية من جوه التطبيق:
   `python3 sahlc.py agent pipeline . -o app.apk --screenshot build/screen.png --json`
   — محتاجة adb ومحاكي/جهاز؛ لو فشلت قول السبب زي ما هو، متخترعش صورة.
4. التصميم هادي: سمة {theme}، أيقونات Material رسمية، ممنوع إيموجي،
   الشريط السفلي 5 عناصر بالكتير وباقي الصفحات من قائمة الرئيسية.
5. التبعيات المقترحة في `docs/features.md` مش مضافة؛ ضيفها بس بطلب
   صريح (`--deps`) واذكر حجمها قبل ما تكبّر الـAPK.
6. صفحات الدفع/الدخول/الذكاء واجهات بداية؛ الربط الحقيقي على الوكيل
   ومفتاح أي API من تخزين آمن أو بيئة بس، ممنوع في الكود.
""",
        ".gitignore": "build/\ndist/\n*.apk\n__pycache__/\n",
        ".github/workflows/build.yml": WORKFLOW_YML.replace("{target}", "."),
        "build/README.md": "# مجلد البناء\n\nالمترجم بيولد هنا Java وAPK "
                           "وتقارير ولقطات. متعدلش فيه يدوياً.\n",
        "design/tokens.json": json.dumps(
            {"theme": theme, "radius": 20, "spacing": 16},
            ensure_ascii=False, indent=2) + "\n",
        "config/app.example.json": json.dumps(
            {"name": name, "theme": theme, "hot_reload": True},
            ensure_ascii=False, indent=2) + "\n",
        "config/features.json": json.dumps(
            {"features": slugs, "extra_pages": page_slugs,
             "extra_components": comp_slugs,
             "suggested_dependencies": _suggested_deps(slugs)},
            ensure_ascii=False, indent=2) + "\n",
        "docs/README.md": f"# توثيق {name}\n\n- `architecture.md`: الهيكل والطبقات.\n"
                          "- `features.md`: الميزات والصلاحيات والتبعيات المقترحة.\n",
        "docs/architecture.md": """# المعمارية

- `src/main.sahl`: نقطة الدخول الوحيدة (كتلة تطبيق + صفحات + شريط تنقل).
- `src/state.sahl`: حالة عامة. `src/themes/`: السمة والألوان.
- `src/features/<slug>/`: كل ميزة معزولة (screen/component/service/model).
- `src/screens/`: الرئيسية والإعدادات وصفحات إضافية.
- `src/components/` مكونات مشتركة، `src/services/` حفظ/API/تحليلات،
  `src/models/` نماذج، `src/utils/` أدوات نقية.
- `tests/test_<slug>.sahl`: اختبار خدمة ونموذج كل ميزة بالمفسر.
الملفات المستوردة مفيهاش كتلة تطبيق؛ دوال وأصناف ومتغيرات بس.
""",
        "docs/features.md": "# الميزات\n\n| slug | العنوان | الوصف | صلاحيات | "
                            "تبعيات مقترحة (مش مضافة) |\n|---|---|---|---|---|\n"
                            + feature_rows + "\n",
        "assets/README.md": "# الأصول\n\n- `images/` صور: `صورة(\"images/hero.png\", 180)`\n"
                            "- `icons/` أيقونات PNG وأيقونة التطبيق `app-icon.png`\n"
                            "- `fonts/` خطوط TTF/OTF\n- `lottie/` حركة JSON\n"
                            "- `data/` بيانات بداية لكل ميزة (JSON)\n"
                            "كلها بتدخل الـAPK تلقائياً وقت البناء.\n",
        "assets/images/README.md": "# صور\nحط PNG/JPG هنا.\n",
        "assets/icons/README.md": "# أيقونات\nحط PNG هنا، و`app-icon.png` أيقونة التطبيق.\n",
        "assets/fonts/README.md": "# خطوط\nحط TTF/OTF هنا.\n",
        "assets/lottie/README.md": "# Lottie\nملفات JSON للحركة.\n",
        "assets/data/README.md": "# بيانات بداية\nملف JSON لكل ميزة.\n",
        "assets/icon.svg": '<svg xmlns="http://www.w3.org/2000/svg" '
                           'viewBox="0 0 108 108"><rect width="108" '
                           'height="108" rx="24" fill="#0F766E"/>'
                           '<circle cx="54" cy="54" r="30" '
                           'fill="#D5ECDC"/></svg>\n',
        "src/main.sahl": f"# {name} — نقطة الدخول (الملف الوحيد اللي فيه كتلة تطبيق)\n"
                         + "\n".join(imports)
                         + f'\n\nتطبيق "{name}" {{\n{perm_lines}\n\n'
                         + "\n".join(page_blocks)
                         + "\n    شريط_تنقل {\n" + "\n".join(nav) + "\n    }\n}\n",
        "src/state.sahl": '# حالة عامة للمشروع\nمتغير اسم_المستخدم = "مستخدم سهل"\n'
                          "متغير تنبيهات_مفعلة = صح\nمتغير عدد_الزيارات = 0\n",
        "src/themes/theme.sahl": f'# سمة المشروع: هادية احترافية\nسمة "{theme}"\n'
                                 'متغير لون_اساسي = "#0F766E"\n'
                                 'متغير لون_خلفية = "#F5F8F4"\n'
                                 'متغير لون_نص = "#181D18"\n',
        "src/utils/format.sahl": '''# أدوات تنسيق نقية
دالة تنسيق_عدد_بسيط(قيمة_رقمية) {
    رجع نص(قيمة_رقمية)
}

دالة عنوان_قصير(نص_طويل) {
    لو طول(نص_طويل) > 40 {
        رجع نص_طويل[0:40] + "..."
    }
    رجع نص_طويل
}
''',
        "src/utils/validate.sahl": '''# أدوات تحقق نقية
دالة نص_صالح(قيمة_نصية) {
    لو قيمة_نصية == "" {
        رجع غلط
    }
    رجع صح
}

دالة رقم_في_نطاق(قيمة_رقمية، ادنى، اقصى) {
    لو قيمة_رقمية < ادنى {
        رجع غلط
    }
    لو قيمة_رقمية > اقصى {
        رجع غلط
    }
    رجع صح
}
''',
        "src/models/item.sahl": '''# نموذج عنصر عام
صنف عنصر_عام {
    متغير الاسم = ""
    متغير القيمة = 0
    دالة انشئ(اسم_جديد، قيمة_جديدة) {
        نفسه.الاسم = اسم_جديد
        نفسه.القيمة = قيمة_جديدة
    }
    دالة ملخص() {
        رجع نفسه.الاسم + ": " + نص(نفسه.القيمة)
    }
}
''',
        "src/models/user.sahl": '''# نموذج مستخدم
صنف مستخدم_عام {
    متغير الاسم = ""
    متغير البريد = ""
    دالة انشئ(اسم_جديد، بريد_جديد) {
        نفسه.الاسم = اسم_جديد
        نفسه.البريد = بريد_جديد
    }
    دالة ملخص() {
        رجع نفسه.الاسم + " <" + نفسه.البريد + ">"
    }
}
''',
        "src/services/storage.sahl": '''# خدمة حفظ على الهاتف (مفاتيح موحدة)
دالة احفظ_قيمة(مفتاح_حفظ، قيمة_حفظ) {
    احفظ("app_" + مفتاح_حفظ, قيمة_حفظ)
}

دالة اقرا_قيمة(مفتاح_حفظ، افتراضي) {
    رجع اقرا("app_" + مفتاح_حفظ, افتراضي)
}
''',
        "src/services/api.sahl": '''# خدمة API: عناوين بس هنا؛ النداء الحقيقي بـ اجلب_رابط عند الحاجة
دالة رابط_اساسي() {
    رجع "https://example.com/api"
}

دالة رابط_ميزة(اسم_ميزة) {
    رجع رابط_اساسي() + "/" + اسم_ميزة
}
''',
        "src/services/analytics.sahl": '''# تحليلات محلية بسيطة (من غير إرسال لأي خادم)
دالة سجل_حدث(اسم_حدث) {
    عدد_الزيارات += 1
    رجع اسم_حدث + ":" + نص(عدد_الزيارات)
}
''',
        "src/components/header.sahl": f'''# ترويسة مشتركة
دالة ترويسة_عامة() {{
    حرك "ظهور" {{
        بروفايل "{name}" "تطبيق سهل"
        شارة "جديد"
    }}
}}
''',
        "src/components/empty_state.sahl": '''# حالة فارغة مشتركة
دالة حالة_فارغة_عامة(رسالة_فارغة) {
    بطاقة {
        عنوان "مفيش حاجة هنا لسه"
        وصف رسالة_فارغة
    }
}
''',
        "src/components/stat_card.sahl": '''# بطاقة رقم/مؤشر مشتركة
دالة بطاقة_مؤشر(عنوان_مؤشر، قيمة_مؤشر) {
    بطاقة {
        عنوان عنوان_مؤشر
        وصف قيمة_مؤشر
    }
}
''',
        "src/components/action_row.sahl": '''# صف إجراءات مشترك
دالة صف_اجراءات_عام() {
    صف {
        زر "بحث" ايقونة "search" { تنبيه "بحث" }
        زر "مشاركة" ايقونة "share" { شارك("تطبيق سهل") }
    }
}
''',
        "src/screens/home.sahl": f'''# الشاشة الرئيسية: ملخص + كل الصفحات في قائمة واحدة هادية
دالة screen_home() {{
    ترويسة_عامة()
    بطاقة {{
        عنوان "أهلا بيك في {name}"
        وصف "اختر قسماً من القائمة؛ الشريط السفلي للأقسام الأساسية بس."
        صف_اجراءات_عام()
    }}
    بطاقة {{
        عنوان "الأقسام"
        قائمة {{
{home_items if home_items else '            عنصر_قائمة "الإعدادات" ايقونة "settings" { تنقل "الإعدادات" }'}
        }}
    }}
}}
''',
        "src/screens/settings.sahl": '''# شاشة الإعدادات
دالة screen_settings() {
    بطاقة {
        عنوان "الإعدادات"
        متغير مفتاح_التنبيهات = مفتاح("التنبيهات")
        فاصل
        عنصر_قائمة "عن التطبيق" ايقونة "info" {
            حوار "عن التطبيق" "اتعمل بلغة سهل — عربي مصري بيبني أندرويد حقيقي." {
                زر "تمام" { }
            }
        }
        زر "ارجع للرئيسية" ايقونة "home" { تنقل "الرئيسية" }
    }
}
''',
        "tests/test_core.sahl": '''# اختبار النواة: أدوات ونماذج وخدمة API
استورد "../src/utils/format.sahl"
استورد "../src/utils/validate.sahl"
استورد "../src/models/item.sahl"
استورد "../src/services/api.sahl"

لو نص_صالح("") != غلط {
    ارمي "النص الفاضي لازم يترفض"
}
لو رقم_في_نطاق(5, 1, 10) != صح {
    ارمي "5 جوه النطاق 1..10"
}
لو عنوان_قصير("قصير") != "قصير" {
    ارمي "العنوان القصير لازم يفضل زي ما هو"
}
لو رابط_ميزة("store") != "https://example.com/api/store" {
    ارمي "رابط الميزة غلط"
}
متغير عنصر_نواة = عنصر_عام("تجربة", 7)
لو عنصر_نواة.ملخص() != "تجربة: 7" {
    ارمي "ملخص العنصر غلط"
}
اطبع "ناجح: النواة"
''',
        "tests/README.md": "# الاختبارات\n\nشغلها: "
                           "`python3 sahlc.py agent verify . --json` أو "
                           "`python3 sahlc.py test .`\n",
    }
    for slug in slugs:
        files.update(_feature_files(slug))
    for slug in page_slugs:
        files[f"src/screens/{slug}.sahl"] = f'''# صفحة إضافية: {_title_of(slug)}
دالة screen_{slug}() {{
    بطاقة {{
        عنوان "{_title_of(slug)}"
        وصف "صفحة {_title_of(slug)} — املأها بمنطقك في سهل."
        زر "ارجع للرئيسية" ايقونة "home" {{ تنقل "الرئيسية" }}
    }}
}}
'''
    for slug in comp_slugs:
        files[f"src/components/{slug}.sahl"] = f'''# مكون إضافي: {_title_of(slug)}
دالة component_{slug}() {{
    بطاقة {{
        عنوان "{_title_of(slug)}"
        وصف "مكون {_title_of(slug)} قابل لإعادة الاستخدام."
    }}
}}
'''
    for asset in asset_list:
        rel = asset.lstrip("/")
        if ".." in rel.split("/"):
            raise SahlError(f"مسار أصل مش آمن: «{asset}»")
        if not rel.startswith("assets/"):
            rel = "assets/" + rel
        ext = os.path.splitext(rel)[1].lower()
        if ext == ".json":
            files[rel] = "{}\n"
        elif ext == ".svg":
            files[rel] = files["assets/icon.svg"]
        elif ext in (".md", ".txt"):
            files[rel] = f"# {os.path.basename(rel)}\n\nأصل نصي بداية.\n"
        else:
            # أصل ثنائي (صورة/خط/صوت): منخترعش بايتات وهمية؛ ملحوظة
            # صريحة إن الوكيل لازم يحط الملف الحقيقي هنا.
            files[rel + ".README.md"] = (
                f"# أصل ناقص: {rel}\n\nحط الملف الحقيقي `{rel}` هنا "
                "قبل البناء؛ المولّد مبيعملش أصول ثنائية وهمية.\n")
    return files


def scaffold_huge(name, parent=".", features=None, preset=None, pages=None,
                  components=None, assets=None, deps=None,
                  theme="calm-light", package=None, force=False):
    """ينشئ مشروع سهل ضخم متعدد الملفات ويرجع تقرير JSON-able."""
    if not name or "/" in name or "\\" in name:
        raise SahlError("اسم المشروع لازم يكون اسم مجلد واحد")
    slugs = resolve_features(features, preset)
    page_slugs = _check_slugs(pages, "الصفحة")
    comp_slugs = _check_slugs(components, "المكون")
    dep_entries = resolve_deps(deps)
    files = _project_files(name, slugs, page_slugs, comp_slugs, _csv(assets),
                           dep_entries, theme=theme, package=package)
    dest = os.path.abspath(os.path.join(parent, name))
    if os.path.isdir(dest) and os.listdir(dest) and not force:
        raise SahlError(
            f"المجلد موجود ومش فاضي: {dest} — اختر اسماً تانياً أو --force "
            "(بيكتب فوق الملفات المولّدة بس)")
    for rel, content in files.items():
        target = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(content)
    return {
        "ok": True, "command": "agent scaffold", "project": dest,
        "name": name, "features": slugs, "extra_pages": page_slugs,
        "extra_components": comp_slugs, "permissions": _permissions_for(slugs),
        "dependencies": dep_entries,
        "suggested_dependencies": _suggested_deps(slugs),
        "counts": {"files": len(files),
                   "sahl_files": sum(1 for f in files if f.endswith(".sahl")),
                   "pages": 2 + len(slugs) + len(page_slugs),
                   "tests": 1 + len(slugs)},
        "files": sorted(files),
        "next": [f"python3 sahlc.py agent verify {dest} --json",
                 f"python3 sahlc.py agent pipeline {dest} -o app.apk --json"],
    }


# ---------------------------------------------------------------- التحقق
def verify_project(path, run_tests=True, lint=False, fmt=False):
    """doctor + check + test (+lint اختياري) في تقرير واحد من غير طباعة."""
    from .deps import doctor_report as deps_doctor
    from .project import check_target, doctor
    from .tools import lint_target, run_project_tests

    steps = []

    def step(name, fn):
        started = time.time()
        try:
            ok, detail = fn()
        except Exception as exc:  # أي فشل = خطوة فاشلة بتقرير، مش انهيار
            ok, detail = False, {"error": f"{type(exc).__name__}: {exc}"}
        steps.append({"name": name, "ok": bool(ok), "detail": detail,
                      "seconds": round(time.time() - started, 3)})
        return ok

    def _doctor():
        problems, warnings, stats = doctor(path)
        if os.path.isdir(path):
            d_problems, d_warnings, d_stats = deps_doctor(path)
            problems, warnings = problems + d_problems, warnings + d_warnings
            stats.update(d_stats)
        return not problems, {"problems": problems, "warnings": warnings,
                              "stats": stats}

    def _check():
        _target, program, errors = check_target(path)
        return not errors, {"files": len(program.files),
                            "errors": [str(e) for e in errors],
                            "structured_errors": [
                                {"file": getattr(e, "filename", None),
                                 "line": getattr(e, "line", None),
                                 "message": getattr(e, "msg", str(e))}
                                for e in errors]}

    ok = step("doctor", _doctor)
    ok = step("check", _check) and ok
    if run_tests:
        def _tests():
            results = run_project_tests(path)
            failed = [r for r in results if not r["ok"]]
            return bool(results) and not failed, {
                "total": len(results), "passed": len(results) - len(failed),
                "failed": [{"file": os.path.basename(r["file"]),
                            "error": r["error"]} for r in failed],
                "output": "\n".join(r["output"].strip() for r in results
                                    if r["output"].strip())}
        ok = step("test", _tests) and ok
    if fmt:
        def _fmt():
            from .tools import format_target
            changed = format_target(path, check=True)
            return not changed, {"unformatted": changed}
        ok = step("fmt", _fmt) and ok
    if lint:
        def _lint():
            issues = lint_target(path)
            errors = [str(i) for i in issues if i.severity == "error"]
            return not errors, {"errors": errors,
                                "issues": [{"file": i.file, "line": i.line,
                                            "code": i.code,
                                            "severity": i.severity,
                                            "message": i.message}
                                           for i in issues],
                                "warnings": sum(1 for i in issues
                                                if i.severity == "warning")}
        ok = step("lint", _lint) and ok
    return {"ok": ok, "command": "agent verify", "project": os.path.abspath(path),
            "steps": steps}


# ---------------------------------------------------------------- adb / اللقطة
def find_adb(explicit=None):
    """مسار adb: صريح، SAHL_ADB، PATH، أو .toolchain جنب المترجم."""
    if explicit:  # مسار صريح غلط = فشل صريح، مش سقوط لبديل صامت
        return explicit if (os.path.isfile(explicit)
                            and os.access(explicit, os.X_OK)) else None
    candidates = [os.environ.get("SAHL_ADB"), shutil.which("adb")]
    for root in (os.environ.get("ANDROID_SDK_ROOT"),
                 os.environ.get("ANDROID_HOME"),
                 os.path.join(REPO_ROOT, ".toolchain", "android-sdk")):
        if root:
            candidates.append(os.path.join(root, "platform-tools", "adb"))
    for cand in candidates:
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def _run(cmd, runner=None, timeout=60):
    if runner is not None:
        return runner(cmd, capture_output=True, timeout=timeout)
    # ملفات مؤقتة بدل pipes: ديمون adb بيورث الـpipe وبيعلّق
    # subprocess.run حتى بعد ما العميل يخلص (اتثبت بالتجربة).
    import tempfile
    with tempfile.TemporaryFile() as out_f, \
            tempfile.TemporaryFile() as err_f:
        proc = subprocess.run(cmd, stdout=out_f, stderr=err_f,
                              timeout=timeout)
        out_f.seek(0)
        err_f.seek(0)
        return subprocess.CompletedProcess(
            cmd, proc.returncode, stdout=out_f.read(), stderr=err_f.read())


def adb_devices(adb, runner=None):
    """[{serial, state}] من `adb devices`."""
    proc = _run([adb, "devices"], runner=runner, timeout=30)
    text = (proc.stdout or b"").decode("utf-8", "replace")
    devices = []
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            devices.append({"serial": parts[0], "state": parts[1]})
    return devices


def _pick_device(adb, serial=None, runner=None):
    """يرجع (serial, error_dict) — اختيار صريح أو أول جهاز جاهز."""
    try:
        devices = adb_devices(adb, runner=runner)
    except Exception as exc:
        return None, {"reason": "adb_failed",
                      "error": f"adb devices فشل: {exc}"}
    if serial:
        match = [d for d in devices if d["serial"] == serial]
        if not match:
            return None, {"reason": "no_device", "devices": devices,
                          "error": f"الجهاز «{serial}» مش متصل بـ adb"}
        if match[0]["state"] != "device":
            return None, {"reason": match[0]["state"], "devices": devices,
                          "error": f"الجهاز «{serial}» حالته "
                                   f"{match[0]['state']} (مش جاهز)"}
        return serial, None
    ready = [d for d in devices if d["state"] == "device"]
    if ready:
        return ready[0]["serial"], None
    if devices:
        state = devices[0]["state"]
        return None, {"reason": state, "devices": devices,
                      "error": f"فيه جهاز بس حالته {state} — وافق على "
                               "تصحيح USB على الجهاز أو استنى المحاكي يقلع"}
    return None, {"reason": "no_device", "devices": [],
                  "error": "مفيش محاكي/جهاز متصل بـ adb — شغّل محاكي أو "
                           "وصّل هاتفاً بتصحيح USB وبعدين كرر"}


def capture_screenshot(out, serial=None, adb=None, runner=None, timeout=30):
    """لقطة PNG حقيقية من محاكي/جهاز عبر adb، أو فشل صريح مصنّف.

    مفيش API لقطة جوه التطبيق في رن تايم سهل حالياً؛ دي لقطة الشاشة
    الحالية للجهاز (التطبيق المفتوح عليه) بـ screencap، وبيتتحقق من
    توقيع PNG قبل ما تتسمى ناجحة.
    """
    result = {"ok": False, "command": "screenshot", "out": os.path.abspath(out)}
    adb_path = find_adb(adb)
    if not adb_path:
        result.update(reason="adb_missing",
                      error="adb مش موجود — ثبت Android platform-tools أو "
                            "حط SDK في .toolchain أو عيّن SAHL_ADB")
        return result
    result["adb"] = adb_path
    chosen, error = _pick_device(adb_path, serial=serial, runner=runner)
    if error:
        result.update(error)
        return result
    result["serial"] = chosen
    try:
        proc = _run([adb_path, "-s", chosen, "exec-out", "screencap", "-p"],
                    runner=runner, timeout=timeout)
    except Exception as exc:
        result.update(reason="adb_failed", error=f"screencap فشل: {exc}")
        return result
    data = proc.stdout or b""
    if proc.returncode != 0 or not data.startswith(b"\x89PNG"):
        stderr = (proc.stderr or b"").decode("utf-8", "replace").strip()
        result.update(reason="screencap_failed",
                      error=f"screencap مرجعش PNG سليم"
                            + (f": {stderr}" if stderr else ""))
        return result
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(data)
    result.update(ok=True, bytes=len(data),
                  note="لقطة شاشة الجهاز/المحاكي الحالية عبر adb screencap")
    dims = png_dimensions(data)
    if dims:
        result["width"], result["height"] = dims
    return result


def png_dimensions(data):
    """(عرض، ارتفاع) من ترويسة IHDR في PNG، أو None لو مش سليمة."""
    import struct
    if len(data) < 24 or not data.startswith(b"\x89PNG\r\n\x1a\n") \
            or data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return (width, height) if width and height else None


def install_and_launch(apk, package, serial=None, adb=None, runner=None,
                       wait_seconds=3):
    """تثبيت APK وفتحه على الجهاز/المحاكي قبل اللقطة."""
    result = {"ok": False, "apk": os.path.abspath(apk), "package": package}
    adb_path = find_adb(adb)
    if not adb_path:
        result.update(reason="adb_missing", error="adb مش موجود")
        return result
    chosen, error = _pick_device(adb_path, serial=serial, runner=runner)
    if error:
        result.update(error)
        return result
    result["serial"] = chosen
    try:
        proc = _run([adb_path, "-s", chosen, "install", "-r",
                     os.path.abspath(apk)], runner=runner, timeout=300)
        out = ((proc.stdout or b"") + (proc.stderr or b"")).decode(
            "utf-8", "replace")
        if proc.returncode != 0 or "Success" not in out:
            result.update(reason="install_failed",
                          error="تثبيت APK فشل: " + out.strip()[-500:])
            return result
        proc = _run([adb_path, "-s", chosen, "shell", "am", "start", "-n",
                     f"{package}/.MainActivity"], runner=runner, timeout=60)
        out = ((proc.stdout or b"") + (proc.stderr or b"")).decode(
            "utf-8", "replace")
        if proc.returncode != 0 or "Error" in out:
            result.update(reason="launch_failed",
                          error="فتح التطبيق فشل: " + out.strip()[-500:])
            return result
    except Exception as exc:
        result.update(reason="adb_failed", error=f"adb فشل: {exc}")
        return result
    if wait_seconds:
        time.sleep(wait_seconds)
    result["ok"] = True
    return result


# ---------------------------------------------------------------- الخط الكامل
def pipeline(path, out_apk="app.apk", do_build=True, do_test=True,
             screenshot=None, serial=None, adb=None, install=True,
             wait_seconds=3, fetch_deps=False, offline=False, runner=None,
             incremental=False, report_path=None, lint=False, fmt=False):
    """verify -> build -> (install+launch) -> screenshot، بتقرير واحد.

    أي خطوة مطلوبة تفشل = ``ok: False`` مع سببها؛ اللقطة الفاشلة
    مبتتلغيش ولا بتتغطى بصورة وهمية، والـAPK المبني بيبقى مذكور بحجمه.
    """
    from .project import build_apk, load_config

    report = {"ok": True, "command": "agent pipeline",
              "project": os.path.abspath(path), "steps": []}
    verify = verify_project(path, run_tests=do_test, lint=lint,
                            fmt=fmt)
    report["steps"].append({"name": "verify", "ok": verify["ok"],
                            "detail": verify["steps"]})
    if not verify["ok"]:
        report["ok"] = False
        report["error"] = "التحقق فشل — صلح الأخطاء فوق وكرر"
        return _finish_pipeline(report, report_path)

    package = None
    if os.path.isdir(path):
        try:
            package = load_config(path).package
        except SahlError:
            package = None
    report["package"] = package

    if do_build:
        buffer = io.StringIO()
        started = time.time()
        cache = None
        cache_key = f"out={os.path.abspath(out_apk)}|package="
        try:
            if incremental:
                from .cache import BuildCache
                cache = BuildCache(path)
                plan = cache.plan("build", key=cache_key,
                                  outputs=[out_apk])
                if plan["fresh"]:
                    report["steps"].append({
                        "name": "build", "ok": True,
                        "detail": {"apk": os.path.abspath(out_apk),
                                   "bytes": os.path.getsize(out_apk),
                                   "cached": True, "plan": plan},
                        "seconds": round(time.time() - started, 3)})
                    report["apk"] = os.path.abspath(out_apk)
                    report["apk_bytes"] = os.path.getsize(out_apk)
                    do_build = False
            if do_build:
                with contextlib.redirect_stdout(buffer):
                    apk, size, app_name = build_apk(
                        path, out_apk, fetch_deps=fetch_deps,
                        offline=offline)
                if cache is not None:
                    cache.record("build", key=cache_key,
                                 outputs=[out_apk])
            if do_build:
                report["steps"].append({
                    "name": "build", "ok": True,
                    "detail": {"apk": os.path.abspath(apk), "bytes": size,
                               "app_name": app_name, "cached": False,
                               "log_tail": buffer.getvalue()[-2000:]},
                    "seconds": round(time.time() - started, 3)})
                report["apk"] = os.path.abspath(apk)
                report["apk_bytes"] = size
        except (Exception, SystemExit) as exc:
            report["steps"].append({
                "name": "build", "ok": False,
                "detail": {"error": f"{type(exc).__name__}: {exc}",
                           "log_tail": buffer.getvalue()[-2000:]},
                "seconds": round(time.time() - started, 3)})
            report["ok"] = False
            report["error"] = "بناء APK فشل"
            return _finish_pipeline(report, report_path)
    elif os.path.isfile(out_apk):
        report["apk"] = os.path.abspath(out_apk)
        report["apk_bytes"] = os.path.getsize(out_apk)

    if screenshot:
        if install and report.get("apk") and package:
            launched = install_and_launch(
                report["apk"], package, serial=serial, adb=adb,
                runner=runner, wait_seconds=wait_seconds)
            report["steps"].append({"name": "install_launch",
                                    "ok": launched["ok"], "detail": launched})
            if not launched["ok"]:
                report["ok"] = False
                report["error"] = ("اللقطة متاخدتش: " +
                                   launched.get("error", "تثبيت/فتح فشل"))
                return _finish_pipeline(report, report_path)
            serial = launched.get("serial", serial)
        shot = capture_screenshot(screenshot, serial=serial, adb=adb,
                                  runner=runner)
        report["steps"].append({"name": "screenshot", "ok": shot["ok"],
                                "detail": shot})
        if shot["ok"]:
            report["screenshot"] = shot["out"]
        else:
            report["ok"] = False
            report["error"] = "اللقطة فشلت: " + shot.get("error", "")
    return _finish_pipeline(report, report_path)


def _finish_pipeline(report, report_path):
    """يكتب تقرير JSON لو اتطلب، ويضيف بصمة APK للتقرير."""
    apk = report.get("apk")
    if apk and os.path.isfile(apk):
        import hashlib
        digest = hashlib.sha256()
        with open(apk, "rb") as fh:
            for chunk in iter(lambda: fh.read(262144), b""):
                digest.update(chunk)
        report["apk_sha256"] = digest.hexdigest()
    if report_path:
        parent = os.path.dirname(os.path.abspath(report_path))
        os.makedirs(parent, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        report["report"] = os.path.abspath(report_path)
    return report


# ---------------------------------------------------------------- مانيفست الأدوات
def _tool(name, description, command, properties, required=()):
    return {"name": name, "description": description, "command": command,
            "inputSchema": {"type": "object", "properties": properties,
                            "required": list(required),
                            "additionalProperties": False}}


_STR = {"type": "string"}
_BOOL = {"type": "boolean"}
_CSV = {"type": "string", "description": "قائمة مفصولة بفواصل"}


def tools_manifest():
    """مانيفست أدوات شبيه بـMCP: اكتشاف الأوامر ومخططاتها للوكلاء.

    ده ملف/مخرج اكتشاف، مش خادم MCP حي — التنفيذ الفعلي بأوامر sahlc.
    """
    return {
        "name": "sahl-agent-tools",
        "version": __version__,
        "protocol": "mcp-like manifest (discovery); live MCP server: python3 sahlc.py mcp --root <project>",
        "features": sorted(FEATURES),
        "presets": {k: v for k, v in PRESETS.items() if k != "all"},
        "tools": [
            _tool("sahl_agent_plan",
                  "خطة مشروع ضخم (ميزات/صفحات/مكونات/أصول/تبعيات) من غير كتابة ملفات",
                  "python3 sahlc.py agent plan <name> [--preset huge] "
                  "[--features a,b] [--pages x,y] [--components c] "
                  "[--assets images/hero.png] [--deps lottie] --json",
                  {"name": _STR, "preset": _STR, "features": _CSV,
                   "pages": _CSV, "components": _CSV, "assets": _CSV,
                   "deps": _CSV}, ["name"]),
            _tool("sahl_agent_scaffold",
                  "توليد مشروع سهل ضخم متعدد الملفات (ميزة = screen/component/service/model/test/data)",
                  "python3 sahlc.py agent scaffold <name> --preset huge --json",
                  {"name": _STR, "parent": _STR, "preset": _STR,
                   "features": _CSV, "pages": _CSV, "components": _CSV,
                   "assets": _CSV, "deps": _CSV, "theme": _STR,
                   "package": _STR, "force": _BOOL}, ["name"]),
            _tool("sahl_agent_verify",
                  "doctor + check + test (+lint) في تقرير JSON واحد",
                  "python3 sahlc.py agent verify <project> --json",
                  {"project": _STR, "lint": _BOOL, "no_test": _BOOL},
                  ["project"]),
            _tool("sahl_agent_pipeline",
                  "verify + build APK + تثبيت/فتح على محاكي أو جهاز + لقطة شاشة حقيقية عبر adb",
                  "python3 sahlc.py agent pipeline <project> -o app.apk "
                  "--screenshot build/screen.png --json",
                  {"project": _STR, "out": _STR, "screenshot": _STR,
                   "serial": _STR, "no_build": _BOOL, "no_test": _BOOL,
                   "no_install": _BOOL, "fetch_deps": _BOOL,
                   "offline": _BOOL}, ["project"]),
            _tool("sahl_screenshot",
                  "لقطة PNG من محاكي/جهاز متصل بـ adb (فشل صريح مصنّف لو مفيش جهاز)",
                  "python3 sahlc.py screenshot -o build/screen.png --json",
                  {"out": _STR, "serial": _STR, "adb": _STR,
                   "timeout": {"type": "number"}}, ["out"]),
            _tool("sahl_agent_tools",
                  "مانيفست الأدوات ده نفسه (اكتشاف للوكلاء)",
                  "python3 sahlc.py agent tools --json", {}),
            _tool("sahl_check", "فحص دلالي لملف أو مشروع",
                  "python3 sahlc.py check <project>", {"project": _STR},
                  ["project"]),
            _tool("sahl_build", "بناء APK حقيقي",
                  "python3 sahlc.py build <project> -o app.apk",
                  {"project": _STR, "out": _STR}, ["project"]),
            _tool("sahl_test", "تشغيل tests/*.sahl بالمفسر",
                  "python3 sahlc.py test <project>", {"project": _STR},
                  ["project"]),
            _tool("sahl_doctor", "فحص شجرة المشروع الكاملة (+ --fix لإنشاء الناقص)",
                  "python3 sahlc.py doctor <project> [--fix] [--json]",
                  {"project": _STR, "fix": _BOOL}, ["project"]),
            _tool("sahl_check_json", "فحص دلالي بمخرجات JSON منظمة",
                  "python3 sahlc.py check <project> --json",
                  {"project": _STR}, ["project"]),
            _tool("sahl_fmt", "تنسيق ملفات سهل (--check/--diff/--json)",
                  "python3 sahlc.py fmt <project> [--check] [--diff] [--json]",
                  {"project": _STR, "check": _BOOL, "diff": _BOOL},
                  ["project"]),
            _tool("sahl_lint", "تدقيق أسلوبي S001-S022 (--fix الآمن/--strict/--json)",
                  "python3 sahlc.py lint <project> [--fix] [--strict] [--json]",
                  {"project": _STR, "fix": _BOOL, "strict": _BOOL},
                  ["project"]),
            _tool("sahl_test_json", "اختبارات المشروع بمخرجات JSON",
                  "python3 sahlc.py test <project> --json",
                  {"project": _STR}, ["project"]),
            _tool("sahl_cache", "كاش البناء التزايدي: حالة/تنظيف",
                  "python3 sahlc.py cache status|prune|clean <project> --json",
                  {"project": _STR, "action": _STR}, ["project"]),
            _tool("sahl_registry", "سجل حزم: list/search/info/outdated/add بقيود إصدار وتبعيات متعدية",
                  "python3 sahlc.py registry add <name>@^1.2 <project> --index <index> --json",
                  {"name": _STR, "project": _STR, "index": _STR},
                  ["name"]),
            _tool("sahl_designer", "مصمم واجهة بصري / تصدير تصميم JSON (متعدد الصفحات) لكود سهل",
                  "python3 sahlc.py designer [--from-json design.json] -o out --json",
                  {"from_json": _STR, "out": _STR}),
            _tool("sahl_lsp", "خادم لغة LSP: تشخيص/إكمال/تعريف/مراجع/إعادة تسمية/تنسيق",
                  "python3 sahlc.py lsp", {}),
            _tool("sahl_repl", "REPL تفاعلي (:history/:type/:load/:doc/:complete)",
                  "python3 sahlc.py repl", {}),
        ],
    }


def write_tools_manifest(path=None):
    path = path or os.path.join(REPO_ROOT, "tools", "agent-tools.json")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    manifest = tools_manifest()
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return path, manifest


# ---------------------------------------------------------------- واجهة CLI
def _add_plan_args(p, scaffold=False):
    p.add_argument("name")
    p.add_argument("--preset", choices=sorted(PRESETS), default=None,
                   help="minimal|standard|productivity|commerce|social|media|huge")
    p.add_argument("--features", default=None,
                   help="ميزات مفصولة بفواصل: " + ",".join(FEATURES))
    p.add_argument("--pages", default=None, help="صفحات إضافية (slugs بفواصل)")
    p.add_argument("--components", default=None,
                   help="مكونات إضافية (slugs بفواصل)")
    p.add_argument("--assets", default=None,
                   help="أصول بفواصل، مثال: images/hero.png,fonts/kufi.ttf")
    p.add_argument("--deps", default=None,
                   help="تبعيات صريحة بفواصل (اسم كتالوج أو group:artifact:version)")
    if scaffold:
        p.add_argument("--parent", default=".", help="المجلد الأب")
        p.add_argument("--theme", default="calm-light")
        p.add_argument("--package", default=None)
        p.add_argument("--force", action="store_true",
                       help="اكتب فوق الملفات المولّدة لو المجلد موجود")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")


def _add_screenshot_args(p):
    p.add_argument("-o", "--out", default="build/screen.png")
    p.add_argument("--serial", default=None, help="سيريال جهاز/محاكي adb")
    p.add_argument("--adb", default=None, help="مسار adb صريح")
    p.add_argument("--timeout", type=float, default=30,
                   help="مهلة screencap بالثواني")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")


def add_cli(sub):
    """يسجل agent (plan/scaffold/verify/pipeline/screenshot/tools)
    + أسماء مختصرة scaffold وscreenshot على مستوى sahlc."""
    p = sub.add_parser("agent", help="أدوات الوكلاء: خطة/توليد ضخم/تحقق/"
                                     "خط بناء ولقطة/مانيفست أدوات")
    agent_sub = p.add_subparsers(dest="agent_cmd", required=True)
    _add_plan_args(agent_sub.add_parser(
        "plan", help="خطة مشروع ضخم من غير كتابة ملفات"))
    _add_plan_args(agent_sub.add_parser(
        "scaffold", help="توليد مشروع سهل ضخم متعدد الملفات"), scaffold=True)
    pv = agent_sub.add_parser("verify", help="doctor + check + test بتقرير واحد")
    pv.add_argument("project", nargs="?", default=".")
    pv.add_argument("--lint", action="store_true")
    pv.add_argument("--fmt", action="store_true",
                    help="زود خطوة fmt --check للتحقق")
    pv.add_argument("--no-test", action="store_true")
    pv.add_argument("--json", action="store_true")
    pp = agent_sub.add_parser(
        "pipeline", help="verify + build + تثبيت/فتح + لقطة من المحاكي/الجهاز")
    pp.add_argument("project", nargs="?", default=".")
    pp.add_argument("-o", "--out", default="app.apk")
    pp.add_argument("--screenshot", default=None, metavar="PNG",
                    help="لقطة بعد التثبيت والفتح على محاكي/جهاز adb")
    pp.add_argument("--serial", default=None)
    pp.add_argument("--adb", default=None)
    pp.add_argument("--wait", type=float, default=3,
                    help="ثواني انتظار بعد فتح التطبيق قبل اللقطة")
    pp.add_argument("--no-build", action="store_true")
    pp.add_argument("--no-test", action="store_true")
    pp.add_argument("--no-install", action="store_true",
                    help="صوّر الشاشة الحالية من غير تثبيت/فتح")
    pp.add_argument("--fetch-deps", action="store_true")
    pp.add_argument("--offline", action="store_true")
    pp.add_argument("--incremental", action="store_true",
                    help="تخطي البناء لو كاش البناء طازج (أصول وكل المدخلات)")
    pp.add_argument("--report", default=None, metavar="JSON",
                    help="اكتب تقرير الخط الكامل في ملف JSON")
    pp.add_argument("--lint", action="store_true")
    pp.add_argument("--fmt", action="store_true")
    pp.add_argument("--json", action="store_true")
    _add_screenshot_args(agent_sub.add_parser(
        "screenshot", help="لقطة PNG من محاكي/جهاز عبر adb"))
    pt = agent_sub.add_parser("tools", help="مانيفست أدوات الوكلاء (شبيه MCP)")
    pt.add_argument("-o", "--out", default=None,
                    help="اكتب المانيفست في ملف (افتراضي tools/agent-tools.json "
                         "مع --write)")
    pt.add_argument("--write", action="store_true",
                    help="اكتب tools/agent-tools.json")
    pt.add_argument("--json", action="store_true")

    _add_plan_args(sub.add_parser(
        "scaffold", help="مختصر agent scaffold: مشروع ضخم متعدد الملفات"),
        scaffold=True)
    _add_screenshot_args(sub.add_parser(
        "screenshot", help="لقطة PNG من محاكي/جهاز عبر adb"))


def _emit(report, as_json, human_lines):
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for line in human_lines:
            print(line)
    return 0 if report.get("ok", True) else 1


def cli_main(args):
    """تنفيذ أوامر agent/scaffold/screenshot؛ يرجع كود خروج."""
    cmd = getattr(args, "agent_cmd", None) or args.cmd
    as_json = getattr(args, "json", False)
    try:
        if cmd == "plan":
            report = plan_project(args.name, features=args.features,
                                  preset=args.preset, pages=args.pages,
                                  components=args.components,
                                  assets=args.assets, deps=args.deps)
            c = report["counts"]
            return _emit(report, as_json, [
                f"خطة «{args.name}»: {c['features']} ميزة، {c['pages']} صفحة، "
                f"{c['files']} ملف ({c['sahl_files']} سهل)، {c['tests']} اختبار",
                "الصلاحيات: " + ", ".join(report["permissions"]),
                "الأوامر:"] + ["  " + c_ for c_ in report["commands"]])
        if cmd == "scaffold":
            report = scaffold_huge(
                args.name, parent=args.parent, features=args.features,
                preset=args.preset, pages=args.pages,
                components=args.components, assets=args.assets, deps=args.deps,
                theme=args.theme, package=args.package, force=args.force)
            c = report["counts"]
            return _emit(report, as_json, [
                f"اتعمل مشروع ضخم: {report['project']} "
                f"({c['files']} ملف، {c['sahl_files']} سهل، {c['pages']} صفحة، "
                f"{c['tests']} اختبار)",
                "التالي:"] + ["  " + n for n in report["next"]])
        if cmd == "verify":
            report = verify_project(args.project,
                                    run_tests=not args.no_test,
                                    lint=args.lint,
                                    fmt=getattr(args, "fmt", False))
            lines = [f"{'✓' if s['ok'] else '✗'} {s['name']}"
                     for s in report["steps"]]
            lines.append("التحقق " + ("ناجح" if report["ok"] else "فشل"))
            return _emit(report, as_json, lines)
        if cmd == "pipeline":
            report = pipeline(
                args.project, out_apk=args.out, do_build=not args.no_build,
                do_test=not args.no_test, screenshot=args.screenshot,
                serial=args.serial, adb=args.adb,
                install=not args.no_install, wait_seconds=args.wait,
                fetch_deps=args.fetch_deps, offline=args.offline,
                incremental=getattr(args, "incremental", False),
                report_path=getattr(args, "report", None),
                lint=getattr(args, "lint", False),
                fmt=getattr(args, "fmt", False))
            lines = [f"{'✓' if s['ok'] else '✗'} {s['name']}"
                     for s in report["steps"]]
            if report.get("apk"):
                lines.append(f"APK: {report['apk']} "
                             f"({report.get('apk_bytes', 0) / 1024:.0f}KB)")
            if report.get("screenshot"):
                lines.append(f"اللقطة: {report['screenshot']}")
            if report.get("error"):
                lines.append(report["error"])
            return _emit(report, as_json, lines)
        if cmd == "screenshot":
            report = capture_screenshot(args.out, serial=args.serial,
                                        adb=args.adb, timeout=args.timeout)
            lines = ([f"اللقطة: {report['out']} ({report['bytes']} بايت) "
                      f"من {report['serial']}"] if report["ok"]
                     else [f"اللقطة فشلت ({report.get('reason')}): "
                           f"{report.get('error')}"])
            return _emit(report, as_json, lines)
        if cmd == "tools":
            if args.write or args.out:
                path, manifest = write_tools_manifest(args.out)
                manifest = dict(manifest, written_to=os.path.abspath(path),
                                ok=True)
            else:
                manifest = dict(tools_manifest(), ok=True)
            if as_json or not (args.write or args.out):
                print(json.dumps(manifest, ensure_ascii=False, indent=2))
            else:
                print(f"مانيفست الأدوات: {manifest['written_to']} "
                      f"({len(manifest['tools'])} أداة)")
            return 0
    except SahlError as exc:
        if as_json:
            print(json.dumps({"ok": False, "command": cmd,
                              "error": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print("خطأ في سهل:", exc)
        return 1
    return 1
