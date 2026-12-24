#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق عتبة قرب النموذج (موجة AR).

دالة هل_...قربت في نموذج القالب الحديث لازم ترجع حقل الأيام <= 3 بالضبط، عشان «قرب» في البطاقة والنموذج يبقى معناه واحد. عتبة مختلفة بتخلي العرض يكذب — كسر؛ قالب قديم ملاحظة.

الاستخدام:
    python3 tools/template_model_near_threshold_audit.py [--json] [--check]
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
    models_dir = os.path.join(root, "templates", name, "src", "models")
    text = ""
    if os.path.isdir(models_dir):
        for fn in sorted(os.listdir(models_dir)):
            if fn.endswith(".sahl"):
                text += _read(models_dir, fn)
    match = re.search(r"دالة (هل_\w+)\(\) \{\s+رجع نفسه\.(\w+) <= (\d+)\s+\}", text)
    if not match:
        issues.append("دالة هل_...قربت بعتبة أيام مش موجودة في النموذج")
        return {"name": name, "modern": modern, "issues": issues, "notes": notes}
    if int(match.group(3)) != 3:
        issues.append(f"عتبة قرب {match.group(1)} هي {match.group(3)} مش 3")
    return {"name": name, "modern": modern, "near_function": match.group(1),
            "days_field": match.group(2), "threshold": int(match.group(3)),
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
