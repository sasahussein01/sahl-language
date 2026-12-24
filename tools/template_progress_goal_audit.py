#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق هدف تقدم القوالب (موجة Z).

في شاشة التفاصيل الحديثة: رقم «هدف المتابعة N» لازم يطابق
مقام شريط التقدم وهدف شريحة نص الهدف ونقاط الهدف الكامل،
ونص الهدف نصف الرقم مقرباً لتحت. غياب النمط في القوالب
القديمة ملاحظة، واختلاف الأرقام كسر.

الاستخدام:
    python3 tools/template_progress_goal_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

GOAL_RE = re.compile(r"هدف المتابعة (\d+)")
BAR_RE = re.compile(
    r'شريط_تقدم\(\w+\(رقم\(اقرا_قيمة\("[^"]+", "0"\)\), (\d+)\)\)')
HALF_RE = re.compile(r"نسبة_\w+\((\d+), (\d+)\)")
FULL_RE = re.compile(r"الهدف خلص — نقاط: \" \+ نص\(\w+\((\d+)\)\)")


def audit_template(name, root=ROOT):
    path = os.path.join(root, "templates", name,
                        "src", "screens", "details.sahl")
    text = open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""
    goal = GOAL_RE.search(text)
    bar = BAR_RE.search(text)
    half = HALF_RE.search(text)
    full = FULL_RE.search(text)
    issues, notes = [], []
    goal_n = int(goal.group(1)) if goal else None
    bar_n = int(bar.group(1)) if bar else None
    half_pair = (int(half.group(1)), int(half.group(2))) if half else None
    full_n = int(full.group(1)) if full else None
    if goal_n is None:
        notes.append("من غير نمط هدف متابعة حديث")
    else:
        if bar_n != goal_n:
            issues.append(f"مقام شريط التقدم {bar_n} != الهدف {goal_n}")
        if half_pair != (goal_n // 2, goal_n):
            issues.append(
                f"شريحة نص الهدف {half_pair} != ({goal_n // 2}, {goal_n})")
        if full_n != goal_n:
            issues.append(f"نقاط الهدف الكامل {full_n} != الهدف {goal_n}")
        if not 3 <= goal_n <= 30:
            issues.append(f"هدف {goal_n} خارج 3..30")
    return {"name": name, "goal": goal_n, "bar_denominator": bar_n,
            "half_pair": list(half_pair) if half_pair else None,
            "full_points_goal": full_n,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "with_goal_pattern": sum(1 for r in rows if r["goal"] is not None),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "goals": sorted({r["goal"] for r in rows if r["goal"] is not None}),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — بنمط هدف: "
              f"{report['with_goal_pattern']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
