#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق أيام عينات البطاقات في القوالب (موجة Z).

عينات بطاقة_<نموذج>("اسم", أيام) في الرئيسية: العدد ثلاث
عينات والأيام موجبة، والشكل القياسي الحديث أيام مميزة
تصاعدية بين 1 و31 (انحراف القديمة ملاحظة). عدد غير ثلاث
أو أيام صفر/سالبة كسر.

الاستخدام:
    python3 tools/template_sample_days_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

SAMPLE_RE = re.compile(r'بطاقة_\w+\("([^"]+)", (-?\d+)\)')


def audit_template(name, root=ROOT):
    path = os.path.join(root, "templates", name,
                        "src", "screens", "home.sahl")
    text = open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""
    samples = [(label, int(days)) for label, days in SAMPLE_RE.findall(text)]
    days = [d for _label, d in samples]
    issues, notes = [], []
    if samples and len(samples) != 3:
        issues.append(f"عدد العينات {len(samples)} مش 3")
    if any(d <= 0 for d in days):
        issues.append(f"أيام عينة غير موجبة: {days}")
    standard = (len(days) == 3 and days == sorted(days)
                and len(set(days)) == 3 and 1 <= days[0]
                and days[-1] <= 31)
    if samples and not standard and not issues:
        notes.append(f"أيام عينات غير قياسية: {days}")
    if not samples:
        notes.append("من غير عينات بطاقات")
    return {"name": name, "sample_count": len(samples),
            "sample_days": days, "standard_shape": standard,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "with_samples": sum(1 for r in rows if r["sample_count"]),
        "standard_shape": sum(1 for r in rows if r["standard_shape"]),
        "total_samples": sum(r["sample_count"] for r in rows),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — بعينات: "
              f"{report['with_samples']} — شكل قياسي: "
              f"{report['standard_shape']} — مكسورة: "
              f"{len(report['broken'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
