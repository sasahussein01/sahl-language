#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق شريحة العد التنازلي في القوالب (موجة Z).

نص «متبقي ليوم X والنهاردة Y» في الرئيسية لازم يطابق وسيطي
دالة العد التنازلي بنفس الترتيب، والهدف بعد اليوم الحالي
والفرق بين 1 و30 يوماً. غياب الشريحة في القديمة ملاحظة.

الاستخدام:
    python3 tools/template_countdown_chip_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

CHIP_RE = re.compile(
    r'متبقي ليوم (\d+) والنهاردة (\d+): " \+ نص\(\w+\((\d+), (\d+)\)\)')


def audit_template(name, root=ROOT):
    path = os.path.join(root, "templates", name,
                        "src", "screens", "home.sahl")
    text = open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""
    match = CHIP_RE.search(text)
    issues, notes = [], []
    target = current = remaining = None
    if not match:
        notes.append("من غير شريحة عد تنازلي حديثة")
    else:
        text_target, text_current, arg_target, arg_current = \
            (int(g) for g in match.groups())
        target, current = text_target, text_current
        remaining = target - current
        if (text_target, text_current) != (arg_target, arg_current):
            issues.append(
                f"نص العد ({text_target}, {text_current}) != "
                f"وسيطا الدالة ({arg_target}, {arg_current})")
        if not 1 <= remaining <= 30:
            issues.append(f"متبقي {remaining} يوم خارج 1..30")
    return {"name": name, "target_day": target, "current_day": current,
            "remaining": remaining, "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "with_countdown": sum(1 for r in rows
                              if r["remaining"] is not None),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — بعد تنازلي: "
              f"{report['with_countdown']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
