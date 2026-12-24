#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق مقاييس توكنز القوالب (موجة AO).

توكنز القالب الحديث لازم تحمل مقاييس موحدة: مسافات 4..32 وأنصاف أقطار بطاقة 26 وإدخال 28 وزر 999 وخطوط وحركة، عشان كل القوالب تتكلم نفس لغة التصميم الهادية. اختلاف كسر؛ القديم ملاحظة.

الاستخدام:
    python3 tools/template_tokens_scale_audit.py [--json] [--check]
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
        tokens = {}
        path = os.path.join(root, "templates", name, "design", "tokens.json")
        if os.path.isfile(path):
            tokens = json.load(open(path, encoding="utf-8"))
        if tokens.get("spacingDp") != [4, 8, 12, 16, 20, 24, 32]:
            issues.append("مقياس مسافات التوكنز مختلف")
        if tokens.get("radiusDp") != {"card": 26, "input": 28, "button": 999}:
            issues.append("أنصاف أقطار التوكنز مختلفة")
        for key in ("typographySp", "motionMs"):
            if not tokens.get(key):
                issues.append(f"توكنز {key} غايبة")
    else:
        notes.append("قالب قديم من غير توكنز حديثة")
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
