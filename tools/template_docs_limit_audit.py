#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق حدود توثيق القوالب (موجة AL).

docs/README.md في القالب الحديث لازم يحمل وصف المانيفست حرفياً وقسم حدود صريحة وأوامر doctor وcheck. غياب أي عنصر كسر؛ القديم ملاحظة.

الاستخدام:
    python3 tools/template_docs_limit_audit.py [--json] [--check]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402


def _read(root, *parts):
    path = os.path.join(root, *parts)
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def _modern(name, root):
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    details = _read(root, "templates", name, "src", "screens", "details.sahl")
    return 'زر "ضيف العنصر"' in home and 'شريحة "نص الهدف"' in details



def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    if modern:
        manifest = {}
        path = os.path.join(root, "templates", name, "sahl.json")
        if os.path.isfile(path):
            manifest = json.load(open(path, encoding="utf-8"))
        docs = _read(root, "templates", name, "docs", "README.md")
        if manifest.get("description", "") not in docs:
            issues.append("وصف المانيفست غايب من docs/README.md")
        for token in ("## حدود صريحة", "doctor", "check"):
            if token not in docs:
                issues.append(f"docs/README.md من غير: {token}")
    else:
        notes.append("قالب قديم من غير توثيق حديث")
    return {"name": name, "modern": modern, "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(names), "consistent": len(rows) - len(broken),
            "broken": broken,
            "modern": sum(1 for r in rows if r["modern"]),
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— حديثة: {report['modern']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
