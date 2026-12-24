#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق عناوين صفحات القوالب (موجة W).

عناوين `صفحة` في src/main.sahl لازم تطابق عناصر شريط التنقل
بالترتيب نفسه، وأول صفحة تحمل اسم التطبيق العربي من
المانيفست (nameAr) في القوالب الجديدة (انحراف القديمة ملاحظة)، ومفيش عنوان صفحة مكرر جوه القالب،
واسم التطبيق العربي مميز بين القوالب كلها. عدد صفحات غير
ثلاثة ملاحظة مش كسر (قوالب أساسية قديمة).

الاستخدام:
    python3 tools/template_page_title_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

PAGE_RE = re.compile(r'(?m)^\s+صفحة\s+"([^"]+)"')
NAV_RE = re.compile(r'عنصر_تنقل\s+"([^"]+)"')


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    main_path = os.path.join(folder, "src", "main.sahl")
    pages, nav, name_ar = [], [], None
    issues, notes = [], []
    if not os.path.isfile(main_path):
        issues.append("src/main.sahl مفقود")
    else:
        text = open(main_path, encoding="utf-8").read()
        pages = PAGE_RE.findall(text)
        nav = NAV_RE.findall(text)
    manifest_path = os.path.join(folder, "sahl.json")
    if os.path.isfile(manifest_path):
        try:
            name_ar = json.load(open(manifest_path,
                                     encoding="utf-8")).get("nameAr")
        except (ValueError, OSError):
            issues.append("sahl.json مش JSON صالح")
    if pages and nav and pages != nav:
        issues.append(f"عناوين الصفحات {pages} لا تطابق التنقل {nav}")
    if pages and name_ar and pages[0] != name_ar:
        notes.append(f"أول صفحة «{pages[0]}» لا تطابق nameAr «{name_ar}»")
    repeated = [t for t, c in Counter(pages).items() if c > 1]
    if repeated:
        issues.append(f"عناوين صفحات مكررة جوه القالب: {repeated}")
    if pages and len(pages) != 3:
        notes.append(f"عدد الصفحات {len(pages)} مش 3")
    if not name_ar:
        notes.append("من غير nameAr في المانيفست")
    return {"name": name, "name_ar": name_ar, "pages": pages,
            "nav": nav, "page_count": len(pages),
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    owners = defaultdict(list)
    for row in rows:
        if row["name_ar"]:
            owners[row["name_ar"]].append(row["name"])
    duplicates = {t: sorted(ts) for t, ts in sorted(owners.items())
                  if len(ts) > 1}
    broken = sorted({r["name"] for r in rows if r["issues"]}
                    | {t for ts in duplicates.values() for t in ts})
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "total_pages": sum(r["page_count"] for r in rows),
        "duplicate_names_ar": duplicates,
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
              f"— صفحات كلية: {report['total_pages']} — أسماء عربية "
              f"مكررة: {len(report['duplicate_names_ar'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
        for title, ts in report["duplicate_names_ar"].items():
            print(f"  اسم عربي مكرر «{title}»: {ts}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
