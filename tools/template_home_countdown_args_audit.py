#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق وسائط عد تنازلي الشاشة الرئيسية (موجة AR).

شريحة العد التنازلي في home الحديثة: نص «متبقي ليوم T والنهاردة D» لازم يطابق وسائط دالة أيام_ل..._قادمة(T, D) حرفياً، والهدف أكبر من النهاردة وكلاهما في نطاق أيام معقول. اختلاف النص عن الوسائط بيكذب على المستخدم — كسر؛ قالب قديم ملاحظة.

الاستخدام:
    python3 tools/template_home_countdown_args_audit.py [--json] [--check]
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
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    match = re.search(r"متبقي ليوم (\d+) والنهاردة (\d+):.*?أيام_\w+\((\d+), (\d+)\)",
                      home, re.S)
    if not match:
        issues.append("شريحة عد تنازلي حديثة مش موجودة")
        return {"name": name, "modern": modern, "issues": issues, "notes": notes}
    text_target, text_today, arg_target, arg_today = (
        int(match.group(i)) for i in range(1, 5))
    if (text_target, text_today) != (arg_target, arg_today):
        issues.append(f"نص العد التنازلي {(text_target, text_today)} "
                      f"!= وسائط الدالة {(arg_target, arg_today)}")
    if not 1 <= arg_today < arg_target <= 45:
        issues.append(f"عد تنازلي خارج النطاق: هدف {arg_target} ونهاردة {arg_today}")
    return {"name": name, "modern": modern, "target": arg_target,
            "today": arg_today, "issues": issues, "notes": notes}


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
