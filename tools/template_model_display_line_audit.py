#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق سطر عرض نموذج القالب (موجة AU).

دالة سطر_العرض في نموذج القالب الحديث لازم تجمع اسم العنصر وحقل الأيام وحقل المنجزة وحالة القرب في سطر واحد، عشان الدخان والبطاقات يعرضوا الحالة كاملة. نقص أي جزء كسر؛ قالب قديم ملاحظة.

الاستخدام:
    python3 tools/template_model_display_line_audit.py [--json] [--check]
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
    models = sorted(f for f in os.listdir(models_dir)
                    if f.endswith(".sahl")) if os.path.isdir(models_dir) else []
    model = _read(root, "templates", name, "src", "models",
                  models[0]) if models else ""
    if not models:
        notes.append("من غير نموذج")
        return {"name": name, "modern": modern, "issues": issues, "notes": notes}
    for token in ("دالة سطر_العرض()", "نفسه.اسم_العنصر", "حالة_قرب"):
        if token not in model:
            issues.append(f"سطر العرض ناقصه: {token}")
    days_field = re.search(r"متغير (أيام_\S+) = 0", model)
    done_field = re.search(r"متغير (\S+_منجزة) = 0", model)
    if days_field and f"نص(نفسه.{days_field.group(1)})" not in model:
        issues.append("سطر العرض مش بيطبع حقل الأيام")
    if done_field and f"نص(نفسه.{done_field.group(1)})" not in model:
        issues.append("سطر العرض مش بيطبع حقل المنجزة")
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
