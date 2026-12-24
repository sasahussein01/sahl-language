#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق توثيق قوالب موجة BG: README فيه أمر القالب والبناء والحد الصريح وملحوظة تسجيل السقالة المعلقة بصراحة، وتوثيق docs وAGENTS حاضرين بالحد الصريح.

قوالب موجة BG على القرص بشجرة كاملة ولسه مش مسجلة في سقالة
`sahlc.py new` (ملف السقالة مشترك وتسجيلها خطوة دمج)، فالأداة
بتدقق الستة عشر قالب BG بالاسم وبتبلغ حالة التسجيل بصراحة.

الاستخدام:
    python3 tools/bg_template_docs_audit.py [--json] [--check]
--check بيرجع 1 لو أي قالب BG فيه كسر.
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

BG_TEMPLATES = ('nilometer', 'sluicegate', 'canalcare', 'fountain', 'caravanserai', 'bathhouse', 'limekiln', 'charcoal', 'ropewalk', 'saddlery', 'granary', 'threshingfloor', 'quarry', 'observatory', 'sundial', 'puppetry')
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
    readme = _read(root, "templates", name, "README.md")
    for token in (f"--template {name}", f"build/{name}.apk", HONEST,
                  "تسجيله في سقالة", "خطوة دمج"):
        if token not in readme:
            issues.append(f"README {name} ناقصه: {token}")
    docs = _read(root, "templates", name, "docs", "README.md")
    if HONEST not in docs:
        issues.append(f"توثيق {name} من غير الحد الصريح")
    if f"src/services/{name}.sahl" not in docs:
        issues.append(f"توثيق {name} مش بيذكر خدمته")
    arch = _read(root, "templates", name, "docs", "architecture.md")
    if "src/main.sahl" not in arch:
        issues.append(f"معمارية {name} مش بتذكر نقطة الدخول")
    agents = _read(root, "templates", name, "AGENTS.md")
    if HONEST not in agents:
        issues.append(f"AGENTS {name} من غير الحد الصريح")
    if "ممنوع Java/Kotlin" not in agents:
        issues.append(f"AGENTS {name} من غير قاعدة سهل بس")
    return {"name": name, "issues": issues}


def build_report(root=ROOT):
    rows = [audit_template(n, root=root) for n in BG_TEMPLATES]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(TEMPLATES), "bg": len(rows),
            "consistent": len(rows) - len(broken), "broken": broken,
            "registration_pending": [n for n in BG_TEMPLATES
                                     if n not in TEMPLATES],
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب BG: {report['bg']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— مسجلة في السقالة: {report['registered']} "
              f"— تسجيل BG المعلق: {len(report['registration_pending'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
