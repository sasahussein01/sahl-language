#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تهيئة حالة الشاشة الرئيسية للقوالب (موجة BA).

الشاشة الرئيسية الحديثة لازم تهيئ مقبض الحالة عرض_حالة_<slug> بنص_عرض بيبدأ بـ«عددك: » وبيعرض آخر عنصر محفوظ، عشان أول ما المستخدم يفتح يشوف عدده وآخر حاجة سجلها مش نص فاضي. غياب التهيئة أو اختلاف صيغتها كسر؛ قالب قديم ملاحظة.

الاستخدام:
    python3 tools/template_home_status_init_audit.py [--json] [--check]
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


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    if not modern:
        notes.append("قالب قديم من غير تهيئة حالة حديثة")
        return {"name": name, "modern": False, "issues": issues,
                "notes": notes}
    pattern = (r"عرض_حالة_" + re.escape(name)
               + r' = نص_عرض\("عددك: " \+')
    if not re.search(pattern, home):
        issues.append("تهيئة عرض الحالة بصيغة «عددك: » غايبة من الرئيسية")
    if "آخر عنصر: " not in home:
        issues.append("عرض آخر عنصر غايب من تهيئة حالة الرئيسية")
    return {"name": name, "modern": modern, "issues": issues,
            "notes": notes}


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
