#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تناظر تخزين القوالب (موجة AF).

خدمة التخزين لازم تسبق مفاتيح الحفظ والقراءة بنفس البادئة
«<slug>_» بالضبط: احفظ_قيمة تحفظ بـ«<slug>_» وترجع القيمة،
واقرا_قيمة تقرأ بنفس البادئة. بادئة قراءة مختلفة معناها
بيانات بتتكتب ومش بتتقرأ — كسر.

الاستخدام:
    python3 tools/template_storage_symmetry_audit.py [--json] [--check]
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
    return open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""


def audit_template(name, root=ROOT):
    text = _read(root, "templates", name, "src", "services",
                 "storage.sahl")
    prefix = f'"{name}_"'
    issues, notes = [], []
    if "دالة احفظ_قيمة(" not in text:
        issues.append("احفظ_قيمة مش معرّفة")
    if "دالة اقرا_قيمة(" not in text:
        issues.append("اقرا_قيمة مش معرّفة")
    if f"احفظ({prefix}" not in text:
        issues.append("بادئة الحفظ مش باسم القالب")
    if f"اقرا({prefix}" not in text:
        issues.append("بادئة القراءة مش باسم القالب")
    if "رجع قيمة_الحفظ" not in text:
        issues.append("احفظ_قيمة مش بترجع القيمة المحفوظة")
    return {"name": name, "prefix": name + "_",
            "prefix_count": text.count(prefix),
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    report = {"registered": len(names),
              "consistent": len(rows) - len(broken),
              "broken": broken,
              "templates": rows}
    return report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
