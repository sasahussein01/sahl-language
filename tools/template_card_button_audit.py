#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق زر بطاقة نموذج القوالب (موجة AI).

بطاقة النموذج الحديثة زرها «سجّل إنجاز» بأيقونة check_circle، ومفتاح عدّادها هو نفسه مفتاح تصفير صفحة التقدم، وبتعرض نقاط المتابعة. مفتاح مختلف كسر؛ القديم ملاحظة.

الاستخدام:
    python3 tools/template_card_button_audit.py [--json] [--check]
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
    cards = sorted(glob.glob(os.path.join(
        root, "templates", name, "src", "components", "*_card.sahl")))
    details = _read(root, "templates", name, "src", "screens", "details.sahl")
    key = None
    if modern:
        if len(cards) != 1:
            issues.append(f"بطاقات نموذج {len(cards)} مش واحدة")
        card = open(cards[0], encoding="utf-8").read() if cards else ""
        if 'زر "سجّل إنجاز" ايقونة "check_circle"' not in card:
            issues.append("زر البطاقة مش سجّل إنجاز/check_circle")
        found = re.search(r'اقرا_قيمة\("([^"]+)", "0"\)', card)
        key = found.group(1) if found else None
        reset = re.search(r'احفظ_قيمة\("([^"]+)", "0"\)', details)
        if not key or not reset or key != reset.group(1):
            issues.append("مفتاح عدّاد البطاقة مختلف عن مفتاح التصفير")
        if "نقاط_" not in card:
            issues.append("البطاقة مش بتعرض نقاط المتابعة")
    else:
        notes.append("قالب قديم من غير بطاقة نموذج حديثة")
    return {"name": name, "modern": modern, "counter_key": key,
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
