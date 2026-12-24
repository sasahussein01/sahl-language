#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق شرائح صفحة تقدم القوالب (موجة AI).

صفحة التقدم الحديثة ثلاث شرائح بالترتيب: نص الهدف (schedule) والهدف كامل (star) وقربت (favorite)، وكل واحدة بتحدّث مقبض عرض التقدم. اختلاف كسر؛ القديم ملاحظة.

الاستخدام:
    python3 tools/template_details_chip_audit.py [--json] [--check]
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

CHIP_RE = re.compile(r'شريحة "([^"]+)" ايقونة "([^"]+)"')
EXPECTED = [("نص الهدف", "schedule"), ("الهدف كامل", "star"), ("قربت", "favorite")]


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    details = _read(root, "templates", name, "src", "screens", "details.sahl")
    chips = CHIP_RE.findall(details)
    if modern:
        if chips != EXPECTED:
            issues.append(f"شرائح تقدم مختلفة: {chips}")
        if details.count("حدث(عرض_حالة_تقدم_") < 3:
            issues.append("شرائح التقدم مش كلها بتحدّث مقبض التقدم")
    else:
        notes.append("قالب قديم من غير شرائح تقدم حديثة")
    return {"name": name, "modern": modern, "chips": chips,
            "issues": issues, "notes": notes}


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
