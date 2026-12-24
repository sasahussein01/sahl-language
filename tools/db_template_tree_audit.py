#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق شجرة قوالب موجة DB: 30 ملفاً بالظبط لكل قالب، مجلدات كاملة (شاشات ومكونات وخدمات ونماذج وثيم وأصول وتصميم وإعدادات وتوثيق واختبارات وبناء)، ومن غير Java/Kotlin مكتوبة يدوياً.

قوالب موجة DB مسجلة في سقالة `sahlc.py new` فوق الـ400
القديمة (416 كلها)، فالأداة بتدقق الستة عشر قالب DB بالاسم
وبتبلغ حالة التسجيل بصراحة.

الاستخدام:
    python3 tools/db_template_tree_audit.py [--json] [--check]
--check بيرجع 1 لو أي قالب DB فيه كسر.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
try:
    from sahl_lang.scaffolder import TEMPLATES
except Exception:  # pragma: no cover
    TEMPLATES = ()

DB_TEMPLATES = ('papayaorchard', 'pineapplefield', 'coconutgrove', 'passionfruitvine',
                'dragonfruitpatch', 'lycheegrove', 'rambutangrove', 'mangosteengrove',
                'duriangrove', 'jackfruitorchard', 'breadfruitorchard', 'tamarindgrove',
                'carambolagrove', 'sapodillagrove', 'custardappleorchard', 'soursopgrove')
HONEST = "مش تنفيذ فعلي من التطبيق"


def _read(root, *parts):
    path = os.path.join(root, *parts)
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def _json(root, *parts):
    path = os.path.join(root, *parts)
    if not os.path.isfile(path):
        return {}
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return {}


def audit_template(name, root=ROOT):
    issues = []
    folder = os.path.join(root, "templates", name)
    if not os.path.isdir(folder):
        return {"name": name, "issues": [f"مجلد القالب {name} مفقود"]}
    files = []
    for dirpath, _dirs, filenames in os.walk(folder):
        for fn in filenames:
            files.append(os.path.relpath(os.path.join(dirpath, fn), folder))
    if len(files) != 30:
        issues.append(f"عدد ملفات {name}: {len(files)} مش 30")
    for sub in ("assets/icons", "assets/images", "assets/fonts",
                "assets/lottie", "design", "config", "build", "docs",
                "tests", "src/screens", "src/components", "src/services",
                "src/models", "src/themes"):
        if not os.path.isdir(os.path.join(folder, sub)):
            issues.append(f"مجلد {sub} مفقود في {name}")
    for rel in ("sahl.json", "README.md", "AGENTS.md", "src/main.sahl",
                "src/state.sahl", "src/screens/home.sahl",
                "src/screens/details.sahl", "src/screens/settings.sahl",
                "src/components/header.sahl", "src/services/storage.sahl",
                f"src/services/{name}.sahl", "src/themes/theme.sahl",
                "tests/test_main.sahl", "tests/smoke.sahl",
                "design/tokens.json", "config/app.json", "assets/icon.svg"):
        if rel not in files:
            issues.append(f"ملف {rel} مفقود في {name}")
    if not [f for f in files if f.startswith("src/models/")
            and f.endswith(".sahl")]:
        issues.append(f"نموذج src/models مفقود في {name}")
    if not [f for f in files if f.startswith("src/components/")
            and f.endswith("_card.sahl")]:
        issues.append(f"بطاقة src/components مفقودة في {name}")
    bad = [f for f in files if f.endswith((".java", ".kt"))]
    if bad:
        issues.append(f"Java/Kotlin يدوية في {name}: {bad}")
    return {"name": name, "issues": issues}


def build_report(root=ROOT):
    rows = [audit_template(n, root=root) for n in DB_TEMPLATES]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(TEMPLATES), "db": len(rows),
            "consistent": len(rows) - len(broken), "broken": broken,
            "registration_pending": [n for n in DB_TEMPLATES
                                     if n not in TEMPLATES],
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب DB: {report['db']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— مسجلة في السقالة: {report['registered']} "
              f"— تسجيل DB المعلق: {len(report['registration_pending'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
