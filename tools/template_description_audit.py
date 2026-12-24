#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق وصف القوالب (موجة Z).

وصف المانيفست (description) لازم يكون موجوداً ومميزاً بين
القوالب كلها وبطول معقول، ووصف الترويسة والرئيسية يطابقاه
في القوالب الحديثة (انحراف القديمة ملاحظة مش كسر).

الاستخدام:
    python3 tools/template_description_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

DESC_RE = re.compile(r'وصف "([^"]+)"')


def _first_desc(path):
    if not os.path.isfile(path):
        return None
    match = DESC_RE.search(open(path, encoding="utf-8").read())
    return match.group(1) if match else None


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    description = None
    issues, notes = [], []
    manifest_path = os.path.join(folder, "sahl.json")
    if os.path.isfile(manifest_path):
        try:
            description = json.load(
                open(manifest_path, encoding="utf-8")).get("description")
        except (ValueError, OSError):
            issues.append("sahl.json مش JSON صالح")
    if not description:
        issues.append("من غير description في المانيفست")
    elif not 15 <= len(description) <= 160:
        issues.append(f"طول الوصف {len(description)} خارج 15..160")
    header = _first_desc(os.path.join(
        folder, "src", "components", "header.sahl"))
    home = _first_desc(os.path.join(
        folder, "src", "screens", "home.sahl"))
    if description and header and header != description:
        notes.append("وصف الترويسة مختلف عن وصف المانيفست")
    if description and home and home != description:
        notes.append("وصف الرئيسية مختلف عن وصف المانيفست")
    return {"name": name, "description": description,
            "length": len(description) if description else 0,
            "header_matches": header == description,
            "home_matches": home == description,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    from collections import defaultdict
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    owners = defaultdict(list)
    for row in rows:
        if row["description"]:
            owners[row["description"]].append(row["name"])
    duplicates = {d: sorted(ts) for d, ts in sorted(owners.items())
                  if len(ts) > 1}
    broken = sorted({r["name"] for r in rows if r["issues"]}
                    | {t for ts in duplicates.values() for t in ts})
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "duplicate_descriptions": duplicates,
        "header_matches": sum(1 for r in rows if r["header_matches"]),
        "home_matches": sum(1 for r in rows if r["home_matches"]),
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
              f"— أوصاف مكررة: {len(report['duplicate_descriptions'])} "
              f"— ترويسة مطابقة: {report['header_matches']} "
              f"— رئيسية مطابقة: {report['home_matches']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
        for desc, ts in report["duplicate_descriptions"].items():
            print(f"  وصف مكرر «{desc}»: {ts}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
