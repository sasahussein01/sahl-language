#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تنبيهات زر إضافة الرئيسية للقوالب (موجة BA).

زر «ضيف العنصر» في الرئيسية الحديثة لازم ينبه «اكتب الاسم الأول» لو الحقل فاضي و«اتضاف بنجاح» بعد الحفظ، مع اهتز(30)، عشان المستخدم يعرف نتيجة الضغطة في الحالتين. غياب أي تنبيه كسر؛ قالب قديم ملاحظة.

الاستخدام:
    python3 tools/template_home_add_toast_audit.py [--json] [--check]
"""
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
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    if not modern:
        notes.append("قالب قديم من غير زر إضافة حديث")
        return {"name": name, "modern": False, "issues": issues,
                "notes": notes}
    for token in ('تنبيه "اكتب الاسم الأول"', 'تنبيه "اتضاف بنجاح"',
                  "اهتز(30)"):
        if token not in home:
            issues.append(f"{token} غايب من زر إضافة الرئيسية")
    return {"name": name, "modern": modern, "issues": issues,
            "notes": notes}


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
    sys.exit(main())
