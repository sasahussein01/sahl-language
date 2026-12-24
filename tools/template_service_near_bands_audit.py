#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق نطاقات وصف قرب خدمة القالب (موجة AU).

آخر دالة وصف في خدمة القالب الحديث لازم ترتب نطاقاتها: النهاردة (<= 0) ثم قرب (<= 3) ثم أسبوعين (<= 14) ثم البعيد، بترتيب تصاعدي. غياب نطاق أو ترتيب غلط كسر؛ قالب قديم ملاحظة.

الاستخدام:
    python3 tools/template_service_near_bands_audit.py [--json] [--check]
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
    if not modern:
        notes.append("قالب مش حديث")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    service = _read(root, "templates", name, "src", "services", name + ".sahl")
    starts = [m.start() for m in re.finditer(r"(?m)^دالة وصف_\S+\(", service)]
    if not starts:
        notes.append("من غير دالة وصف قرب")
        return {"name": name, "modern": modern, "issues": issues, "notes": notes}
    tail = service[starts[-1]:]
    positions = [tail.find(f"<= {band}") for band in (0, 3, 14)]
    if any(pos < 0 for pos in positions):
        issues.append(f"نطاقات وصف القرب ناقصة: {positions}")
    elif positions != sorted(positions):
        issues.append(f"نطاقات وصف القرب مش مرتبة: {positions}")
    if tail.count("رجع") < 4:
        issues.append("وصف القرب أقل من أربع نتائج")
    return {"name": name, "modern": modern, "band_positions": positions,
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
