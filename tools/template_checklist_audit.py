#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق قوائم تجهيز القوالب (موجة T).

عناصر قائمة التجهيز (عنصر_قائمة) في شاشة home لكل قالب
لازم تكون مميزة: مفيش عنصر مكرر جوه القالب، ومفيش عنصر
بنفس النص في قالبين مختلفين (نسخ مقنّع). القوالب اللي
من غير قائمة تجهيز ملاحظة مش كسر، وعدد العناصر بيتبلغ.

الاستخدام:
    python3 tools/template_checklist_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

ITEM_RE = re.compile(r'عنصر_قائمة\s+"([^"]+)"')


def audit_template(name, root=ROOT):
    home_path = os.path.join(root, "templates", name,
                             "src", "screens", "home.sahl")
    items = []
    if os.path.isfile(home_path):
        items = ITEM_RE.findall(open(home_path, encoding="utf-8").read())
    issues = []
    repeated = [item for item, count in Counter(items).items()
                if count > 1]
    if repeated:
        issues.append(f"عناصر تجهيز مكررة جوه القالب: {repeated}")
    notes = [] if items else ["من غير قائمة تجهيز في home"]
    return {"name": name, "items": items, "item_count": len(items),
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    owners = defaultdict(list)
    for row in rows:
        for item in set(row["items"]):
            owners[item].append(row["name"])
    duplicates = {item: sorted(ts) for item, ts in sorted(owners.items())
                  if len(ts) > 1}
    broken = sorted({r["name"] for r in rows if r["issues"]}
                    | {t for ts in duplicates.values() for t in ts})
    return {
        "registered": len(names),
        "with_checklist": len([r for r in rows if r["items"]]),
        "broken": broken,
        "total_items": sum(r["item_count"] for r in rows),
        "duplicate_items": duplicates,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — بقائمة تجهيز: "
              f"{report['with_checklist']} — مكسورة: {len(report['broken'])} "
              f"— عناصر كلية: {report['total_items']} — عناصر مكررة: "
              f"{len(report['duplicate_items'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
        for item, ts in report["duplicate_items"].items():
            print(f"  عنصر مكرر «{item}»: {ts}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
