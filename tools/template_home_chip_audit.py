#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق شرائح الشاشة الرئيسية للقوالب (موجة W).

أول شريحة في home هي شريحة المجال: لازم تكون مميزة حرفياً
بين القوالب كلها (تكرارها نسخ مقنّع). الشرائح العامة
(عد تنازلي، نقاط متابعة) مسموحة ومش بتتحسب تكراراً،
وشريحة مكررة جوه نفس الشاشة كسر. قالب من غير شرائح
ملاحظة مش كسر.

الاستخدام:
    python3 tools/template_home_chip_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

CHIP_RE = re.compile(r'شريحة\s+"([^"]+)"')
GENERIC_CHIPS = {"عد تنازلي", "نقاط متابعة", "نقاط"}


def audit_template(name, root=ROOT):
    home_path = os.path.join(root, "templates", name,
                             "src", "screens", "home.sahl")
    chips = []
    if os.path.isfile(home_path):
        chips = CHIP_RE.findall(open(home_path, encoding="utf-8").read())
    issues = []
    repeated = [c for c, n in Counter(chips).items() if n > 1]
    if repeated:
        issues.append(f"شرائح مكررة جوه الشاشة: {repeated}")
    notes = [] if chips else ["من غير شرائح في home"]
    domain_chip = chips[0] if chips else None
    if domain_chip in GENERIC_CHIPS:
        notes.append("أول شريحة عامة مش شريحة مجال")
        domain_chip = None
    return {"name": name, "chips": chips, "chip_count": len(chips),
            "domain_chip": domain_chip, "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    owners = defaultdict(list)
    for row in rows:
        if row["domain_chip"]:
            owners[row["domain_chip"]].append(row["name"])
    duplicates = {c: sorted(ts) for c, ts in sorted(owners.items())
                  if len(ts) > 1}
    broken = sorted({r["name"] for r in rows if r["issues"]}
                    | {t for ts in duplicates.values() for t in ts})
    return {
        "registered": len(names),
        "with_chips": len([r for r in rows if r["chips"]]),
        "with_domain_chip": len([r for r in rows if r["domain_chip"]]),
        "broken": broken,
        "total_chips": sum(r["chip_count"] for r in rows),
        "duplicate_domain_chips": duplicates,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — بشرائح: "
              f"{report['with_chips']} — بشريحة مجال: "
              f"{report['with_domain_chip']} — مكسورة: "
              f"{len(report['broken'])} — شرائح كلية: "
              f"{report['total_chips']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
        for chip, ts in report["duplicate_domain_chips"].items():
            print(f"  شريحة مجال مكررة «{chip}»: {ts}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
