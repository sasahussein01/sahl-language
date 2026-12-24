#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق حقل إدخال الشاشة الرئيسية للقوالب (موجة AC).

القالب الحديث (فيه زر «ضيف العنصر») لازم يكون عنده حقل
إدخال بـplaceholder يبدأ بـ«اسم » وحارس فراغ قبل الحفظ
(`قيمة_الحقل(حقل_إدخال) == ""`) وحفظ لآخر عنصر بمفتاح
يبدأ بـ«اخر_». غياب أي جزء كسر؛ قالب من غير زر الإضافة
أو placeholder مكرر بين قالبين ملاحظة تاريخية.

الاستخدام:
    python3 tools/template_home_input_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

PLACEHOLDER_RE = re.compile(r'حقل_ادخال\("([^"]*)"\)')
LAST_KEY_RE = re.compile(r'احفظ_قيمة\("(اخر_[^"]+)"')


def audit_template(name, root=ROOT):
    path = os.path.join(root, "templates", name,
                        "src", "screens", "home.sahl")
    text = open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""
    issues, notes = [], []
    modern = 'زر "ضيف العنصر"' in text
    match = PLACEHOLDER_RE.search(text)
    placeholder = match.group(1) if match else None
    empty_guard = 'قيمة_الحقل(حقل_إدخال) == ""' in text
    last = LAST_KEY_RE.search(text)
    if modern:
        if not placeholder or not placeholder.startswith("اسم ") \
                or len(placeholder) < 5:
            issues.append(f"placeholder مش بصيغة «اسم ...»: {placeholder!r}")
        if not empty_guard:
            issues.append("من غير حارس فراغ قبل الحفظ")
        if not last:
            issues.append("من غير حفظ آخر عنصر بمفتاح اخر_")
    else:
        notes.append("قالب من غير زر ضيف العنصر الحديث")
    return {"name": name, "modern": modern, "placeholder": placeholder,
            "empty_guard": empty_guard,
            "last_key": last.group(1) if last else None,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    by_placeholder = defaultdict(list)
    for row in rows:
        if row["placeholder"]:
            by_placeholder[row["placeholder"]].append(row["name"])
    duplicates = {ph: sorted(ns) for ph, ns in by_placeholder.items()
                  if len(ns) > 1}
    for row in rows:
        if row["placeholder"] in duplicates:
            row["notes"].append(
                f"placeholder مكرر تاريخياً: {row['placeholder']}")
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "modern": sum(1 for r in rows if r["modern"]),
        "with_input": sum(1 for r in rows if r["placeholder"]),
        "duplicate_placeholders": duplicates,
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
              f"— حديثة بزر إضافة: {report['modern']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
