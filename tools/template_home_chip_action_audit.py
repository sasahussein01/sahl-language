#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق أفعال شرائح الرئيسية للقوالب (موجة AF).

القالب الحديث عنده ثلاث شرائح في الرئيسية (مجال وعد تنازلي
ونقاط) بأسماء مميزة، وكل شريحة تحدّث مقبض الحالة
عرض_حالة_<slug> بـحدث(...). شريحة من غير فعل أو اسم مكرر
كسر؛ القديم ملاحظة.

الاستخدام:
    python3 tools/template_home_chip_action_audit.py [--json] [--check]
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
    return open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""


CHIP_RE = re.compile(
    r'شريحة "([^"]+)" ايقونة "([^"]+)" \{(.*?)\n            \}',
    re.S)


def audit_template(name, root=ROOT):
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    modern = 'زر "ضيف العنصر"' in home
    chips = CHIP_RE.findall(home)
    labels = [c[0] for c in chips]
    issues, notes = [], []
    if modern:
        if len(chips) != 3:
            issues.append(f"شرائح رئيسية {len(chips)} مش 3")
        if len(set(labels)) != len(labels):
            issues.append(f"أسماء شرائح مكررة: {labels}")
        for label, _icon, body in chips:
            if f"حدث(عرض_حالة_{name}," not in body:
                issues.append(f"شريحة «{label}» مش بتحدث مقبض الحالة")
    else:
        notes.append("قالب قديم من غير زر ضيف العنصر الحديث")
    return {"name": name, "modern": modern, "chips": labels,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    report = {"registered": len(names),
              "consistent": len(rows) - len(broken),
              "broken": broken,
              "modern": sum(1 for r in rows if r["modern"]),
              "total_chips": sum(len(r["chips"]) for r in rows if r["modern"]),
              "templates": rows}
    return report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— شرائح حديثة: {report['total_chips']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
