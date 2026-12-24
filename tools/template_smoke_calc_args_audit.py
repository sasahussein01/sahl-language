#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق وسائط حساب دخان القوالب (موجة AX).

دخان القالب الحديث بيطبع ناتج أول دالة حساب بنفس وسائط أول تأكيد في اختبار المنطق، وعينة النموذج في الدخان هي نفس عينة الاختبار، عشان الدخان والاختبار يشهدوا على نفس الأرقام. اختلاف كسر؛ قالب قديم ملاحظة.

الاستخدام:
    python3 tools/template_smoke_calc_args_audit.py [--json] [--check]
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


CALC_RE = re.compile(r'نص\((\S+)\((\d+)[,،] (\d+)\)\)')
ASSERT_RE = re.compile(r"تأكد\((\S+)\((\d+)[,،] (\d+)\) ==")
SAMPLE_RE = re.compile(r'= \S+\("([^"]+)"[,،] 6\)')


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    smoke = _read(root, "templates", name, "tests", "smoke.sahl")
    test = _read(root, "templates", name, "tests", "test_main.sahl")
    if not modern:
        notes.append("قالب قديم من غير دخان حديث")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    smoke_calc = CALC_RE.search(smoke)
    test_calc = ASSERT_RE.search(test)
    if not smoke_calc or not test_calc:
        notes.append("دخان أو اختبار بصيغة حساب تاريخية")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    if smoke_calc.groups() != test_calc.groups():
        issues.append(f"وسائط حساب الدخان {smoke_calc.groups()} "
                      f"!= أول تأكيد {test_calc.groups()}")
    smoke_sample = SAMPLE_RE.search(smoke)
    test_sample = SAMPLE_RE.search(test)
    if not smoke_sample or not test_sample:
        notes.append("دخان أو اختبار بصيغة عينة تاريخية")
    elif smoke_sample.group(1) != test_sample.group(1):
        issues.append("عينة نموذج الدخان مختلفة عن عينة الاختبار")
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
    sys.exit(main())
