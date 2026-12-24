#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق منحنى نقاط متابعة القوالب (موجة AC).

دالة النقاط في خدمة كل قالب حديث صيغتها: معامل لكل مرة
ومكافأة عند 10 ومكافأة أكبر عند 20. المعامل والمكافأتان
لازم يكونوا موجبين والمكافأة الثانية أكبر من الأولى،
ونقاط 20 أكبر من نقاط 10 فعلاً — غير كده كسر. منحنى
مكرر حرفياً بين قالبين ملاحظة تاريخية، وقالب من غير
صيغة نقاط حديثة ملاحظة مش كسر.

الاستخدام:
    python3 tools/template_points_curve_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

CURVE_RE = re.compile(
    r"نقاط = \S+ \* (\d+).*?>= 10 \{ نقاط \+= (\d+)"
    r".*?>= 20 \{ نقاط \+= (\d+)", re.S)


def audit_template(name, root=ROOT):
    path = os.path.join(root, "templates", name,
                        "src", "services", name + ".sahl")
    text = open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""
    issues, notes = [], []
    match = CURVE_RE.search(text)
    if not match:
        notes.append("من غير صيغة نقاط حديثة")
        return {"name": name, "curve": None, "points10": None,
                "points20": None, "issues": issues, "notes": notes}
    mult, bonus10, bonus20 = (int(match.group(i)) for i in (1, 2, 3))
    points10 = 10 * mult + bonus10
    points20 = 20 * mult + bonus10 + bonus20
    if mult <= 0 or bonus10 <= 0 or bonus20 <= 0:
        issues.append(f"منحنى نقاط غير موجب: {(mult, bonus10, bonus20)}")
    if bonus20 <= bonus10:
        issues.append(f"مكافأة 20 ({bonus20}) مش أكبر من مكافأة "
                      f"10 ({bonus10})")
    if points20 <= points10:
        issues.append(f"نقاط 20 ({points20}) مش أكبر من نقاط "
                      f"10 ({points10})")
    return {"name": name, "curve": [mult, bonus10, bonus20],
            "points10": points10, "points20": points20,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    by_curve = defaultdict(list)
    for row in rows:
        if row["curve"]:
            by_curve[tuple(row["curve"])].append(row["name"])
    duplicates = {str(curve): sorted(ns)
                  for curve, ns in by_curve.items() if len(ns) > 1}
    for row in rows:
        if row["curve"] and tuple(row["curve"]) in \
                {tuple(map(int, c.strip("()").split(", ")))
                 for c in duplicates}:
            row["notes"].append(f"منحنى نقاط مكرر تاريخياً: {row['curve']}")
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "with_curve": sum(1 for r in rows if r["curve"]),
        "distinct_curves": len(by_curve),
        "duplicate_curves": duplicates,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— منحنيات مميزة: {report['distinct_curves']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
