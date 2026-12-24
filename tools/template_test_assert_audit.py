#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تأكيدات اختبارات منطق القوالب (موجة AI).

اختبار منطق القالب الحديث بيستورد الثيم والنموذج والتخزين وخدمة المجال، وفيه 15 تأكيداً على الأقل، وبيختم بطباعة نجاح باسم القالب. نقص كسر؛ القديم ملاحظة.

الاستخدام:
    python3 tools/template_test_assert_audit.py [--json] [--check]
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
    test = _read(root, "templates", name, "tests", "test_main.sahl")
    asserts = len(re.findall(r"(?m)^تأكد\(", test))
    if modern:
        for imp in ("../src/themes/theme.sahl", "../src/models/",
                    "../src/services/storage.sahl", f"../src/services/{name}.sahl"):
            if imp not in test:
                issues.append(f"اختبار من غير استيراد {imp}")
        if asserts < 15:
            issues.append(f"تأكيدات {asserts} أقل من 15")
        if f"نجحت اختبارات قالب {name}" not in test:
            issues.append("اختبار من غير طباعة نجاح باسم القالب")
    else:
        notes.append("قالب قديم من غير اختبار منطق حديث")
    return {"name": name, "modern": modern, "asserts": asserts,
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
