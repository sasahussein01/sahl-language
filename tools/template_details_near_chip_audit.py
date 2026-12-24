#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق شريحة قربت في صفحة التقدم (موجة AU).

شريحة «قربت» في تفاصيل القالب الحديث لازم تنده دالة وصف قرب موجودة فعلاً في خدمة المجال وبوسيط أيام بين 0 و3، عشان تعرض فرع القرب الحقيقي مش فرعاً بعيداً. غياب الشريحة ملاحظة، ودالة غايبة أو وسيط بره النطاق كسر.

الاستخدام:
    python3 tools/template_details_near_chip_audit.py [--json] [--check]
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


NEAR_RE = re.compile(
    r'شريحة "قربت" ايقونة "favorite" \{\s*حدث\([^,]+, (\w+)\((\d+)\)\)')


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    if not modern:
        notes.append("قالب مش حديث")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    details = _read(root, "templates", name, "src", "screens", "details.sahl")
    service = _read(root, "templates", name, "src", "services", name + ".sahl")
    match = NEAR_RE.search(details)
    if not match:
        notes.append("من غير شريحة قربت قياسية")
        return {"name": name, "modern": modern, "issues": issues, "notes": notes}
    fn, days = match.group(1), int(match.group(2))
    if f"دالة {fn}(" not in service:
        issues.append(f"دالة القرب {fn} مش موجودة في الخدمة")
    if not 0 <= days <= 3:
        issues.append(f"وسيط قربت {days} بره 0..3")
    return {"name": name, "modern": modern, "near_fn": fn, "near_days": days,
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
