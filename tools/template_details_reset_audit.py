#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق مفتاح تصفير صفحة تقدم القوالب (موجة AC).

زر «ابدأ من جديد» في شاشة التفاصيل لازم يصفّر نفس مفتاح
التخزين اللي شريط التقدم بيقرأه (`شريط_تقدم(... اقرا_قيمة)`)،
وإلا التصفير شكلي والتقدم ما بيتصفرش فعلاً — اختلاف
المفتاحين كسر. مفتاح بطاقة «سجّل إنجاز» في المكونات لازم
يطابقهم في القوالب الحديثة، واختلافه ملاحظة تاريخية.
قالب من غير تصفير أو شريط تقدم ملاحظة مش كسر.

الاستخدام:
    python3 tools/template_details_reset_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

RESET_RE = re.compile(r'احفظ_قيمة\("([^"]+)", "0"\)')
BAR_RE = re.compile(r'شريط_تقدم\(.*?اقرا_قيمة\("([^"]+)"', re.S)
CARD_RE = re.compile(r'احفظ_قيمة\("([^"]+)", نص\(مرات')


def _read(path):
    return open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    details = _read(os.path.join(folder, "src", "screens", "details.sahl"))
    components = ""
    comp_dir = os.path.join(folder, "src", "components")
    if os.path.isdir(comp_dir):
        for fn in sorted(os.listdir(comp_dir)):
            if fn.endswith(".sahl"):
                components += _read(os.path.join(comp_dir, fn))
    issues, notes = [], []
    reset = RESET_RE.search(details)
    bar = BAR_RE.search(details)
    card = CARD_RE.search(components)
    reset_key = reset.group(1) if reset else None
    bar_key = bar.group(1) if bar else None
    card_key = card.group(1) if card else None
    if reset_key and bar_key:
        if reset_key != bar_key:
            issues.append(f"مفتاح التصفير {reset_key} غير مفتاح "
                          f"شريط التقدم {bar_key}")
    else:
        notes.append("من غير تصفير أو شريط تقدم حديث")
    if card_key and bar_key and card_key != bar_key:
        notes.append(f"مفتاح بطاقة التسجيل {card_key} غير مفتاح "
                     f"التقدم {bar_key} (تاريخي)")
    matched_all = bool(reset_key and reset_key == bar_key == card_key)
    return {"name": name, "reset_key": reset_key, "bar_key": bar_key,
            "card_key": card_key, "matched_all": matched_all,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "with_reset": sum(1 for r in rows if r["reset_key"]),
        "matched_all": sum(1 for r in rows if r["matched_all"]),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— مفاتيح متطابقة كلها: {report['matched_all']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
