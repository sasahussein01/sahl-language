#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق أيقونات تنقل القوالب (موجة AF).

كل صفحة في main.sahl لازم يقابلها عنصر شريط تنقل بنفس
العنوان ونفس أيقونة Material وبنفس الترتيب، عشان المستخدم
يشوف نفس الأيقونة في الصفحة والشريط. اختلاف عنوان أو
أيقونة أو عدد كسر.

الاستخدام:
    python3 tools/template_nav_icon_audit.py [--json] [--check]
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


PAGE_RE = re.compile(r'صفحة "([^"]+)" ايقونة "([^"]+)"')
NAV_RE = re.compile(r'عنصر_تنقل "([^"]+)" ايقونة "([^"]+)"')


def audit_template(name, root=ROOT):
    main = _read(root, "templates", name, "src", "main.sahl")
    pages = PAGE_RE.findall(main)
    nav = NAV_RE.findall(main)
    issues, notes = [], []
    if not pages:
        issues.append("main.sahl من غير صفحات بأيقونات")
    if pages != nav:
        issues.append(f"صفحات/تنقل مش متطابقين: {pages} != {nav}")
    return {"name": name, "pages": len(pages), "nav": len(nav),
            "icons": [icon for _t, icon in pages],
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    report = {"registered": len(names),
              "consistent": len(rows) - len(broken),
              "broken": broken,
              "total_pages": sum(r["pages"] for r in rows),
              "templates": rows}
    return report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— صفحات كلية: {report['total_pages']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
