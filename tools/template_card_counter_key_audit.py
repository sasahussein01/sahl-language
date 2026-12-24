#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق مفتاح عدّاد بطاقة المجال (موجة AU).

مفتاح التخزين اللي بطاقة النموذج بتقرأه وبتحفظه لازم يكون نفسه مفتاح شريط تقدم التفاصيل ومفتاح زر التصفير، عشان التسجيل والتقدم والتصفير على عدّاد واحد. اختلاف أي مفتاح كسر؛ قالب قديم ملاحظة.

الاستخدام:
    python3 tools/template_card_counter_key_audit.py [--json] [--check]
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


BAR_RE = re.compile(
    r'شريط_تقدم\(\w+\(رقم\(اقرا_قيمة\("([^"]+)"')
RESET_RE = re.compile(
    r'زر "ابدأ من جديد".*?احفظ_قيمة\("([^"]+)", "0"\)', re.S)


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    if not modern:
        notes.append("قالب مش حديث")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    comp_dir = os.path.join(root, "templates", name, "src", "components")
    cards = sorted(f for f in os.listdir(comp_dir)
                   if f.endswith("_card.sahl")) if os.path.isdir(comp_dir) else []
    card = _read(root, "templates", name, "src", "components",
                 cards[0]) if cards else ""
    details = _read(root, "templates", name, "src", "screens", "details.sahl")
    card_keys = set(re.findall(r'(?:اقرا|احفظ)_قيمة\("([^"]+)"', card))
    bar, reset = BAR_RE.search(details), RESET_RE.search(details)
    if not cards or not bar or not reset:
        notes.append("من غير بطاقة أو شريط تقدم أو تصفير قياسي")
        return {"name": name, "modern": modern, "issues": issues, "notes": notes}
    if card_keys != {bar.group(1)}:
        issues.append(f"مفاتيح البطاقة {sorted(card_keys)} != مفتاح التقدم {bar.group(1)}")
    if reset.group(1) != bar.group(1):
        issues.append(f"مفتاح التصفير {reset.group(1)} != مفتاح التقدم {bar.group(1)}")
    return {"name": name, "modern": modern, "counter_key": bar.group(1),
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
