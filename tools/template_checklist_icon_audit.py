#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق أيقونات قائمة تجهيز القوالب (موجة AI).

قائمة التجهيز في رئيسية القالب الحديث ثلاث خطوات، كل خطوة بأيقونة check_circle وتنبيه بنفس نص الخطوة حرفياً. اختلاف العدد أو الأيقونة أو النص كسر؛ القديم ملاحظة.

الاستخدام:
    python3 tools/template_checklist_icon_audit.py [--json] [--check]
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

ITEM_RE = re.compile(r'عنصر_قائمة "([^"]+)" ايقونة "([^"]+)" \{ تنبيه "([^"]+)" \}')


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    items = ITEM_RE.findall(home)
    if modern:
        if len(items) != 3:
            issues.append(f"خطوات تجهيز {len(items)} مش 3")
        for text, icon, alert in items:
            if icon != "check_circle":
                issues.append(f"أيقونة خطوة مش check_circle: {icon}")
            if text != alert:
                issues.append(f"تنبيه خطوة مختلف عن نصها: {text}")
        if len({i[0] for i in items}) != len(items):
            issues.append("خطوات تجهيز مكررة")
    else:
        notes.append("قالب قديم من غير قائمة تجهيز حديثة")
    return {"name": name, "modern": modern, "items": len(items),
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
