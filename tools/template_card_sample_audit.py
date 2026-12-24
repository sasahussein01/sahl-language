#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق عينات بطاقات القوالب (موجة W).

بطاقات العينة في home (نداءات بطاقة_<model>("اسم"، أيام))
لازم أسماؤها تكون مميزة جوه القالب وبين القوالب كلها —
اسم عينة مكرر بين قالبين نسخ مقنّع. أيام العينة لازم
تكون موجبة ومميزة جوه القالب عشان حالات القرب تتعرض
بتنوع. قالب من غير بطاقات عينة ملاحظة مش كسر.

الاستخدام:
    python3 tools/template_card_sample_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

CARD_RE = re.compile(r'بطاقة_[a-z_]+\("([^"]+)"\s*,\s*(\d+)\)')


def audit_template(name, root=ROOT):
    home_path = os.path.join(root, "templates", name,
                             "src", "screens", "home.sahl")
    samples = []
    if os.path.isfile(home_path):
        samples = [(title, int(days)) for title, days in
                   CARD_RE.findall(open(home_path,
                                        encoding="utf-8").read())]
    issues = []
    titles = [t for t, _ in samples]
    repeated = [t for t, c in Counter(titles).items() if c > 1]
    if repeated:
        issues.append(f"أسماء عينات مكررة جوه القالب: {repeated}")
    days = [d for _, d in samples]
    if any(d <= 0 for d in days):
        issues.append(f"أيام عينة غير موجبة: {days}")
    if len(set(days)) != len(days):
        issues.append(f"أيام عينة مكررة جوه القالب: {days}")
    notes = [] if samples else ["من غير بطاقات عينة في home"]
    return {"name": name,
            "samples": [{"title": t, "days": d} for t, d in samples],
            "sample_count": len(samples),
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    owners = defaultdict(list)
    for row in rows:
        for sample in row["samples"]:
            owners[sample["title"]].append(row["name"])
    duplicates = {t: sorted(set(ts)) for t, ts in sorted(owners.items())
                  if len(set(ts)) > 1}
    broken = sorted({r["name"] for r in rows if r["issues"]}
                    | {t for ts in duplicates.values() for t in ts})
    return {
        "registered": len(names),
        "with_samples": len([r for r in rows if r["samples"]]),
        "broken": broken,
        "total_samples": sum(r["sample_count"] for r in rows),
        "duplicate_samples": duplicates,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — بعينات: "
              f"{report['with_samples']} — مكسورة: {len(report['broken'])} "
              f"— عينات كلية: {report['total_samples']} — عينات مكررة: "
              f"{len(report['duplicate_samples'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
        for title, ts in report["duplicate_samples"].items():
            print(f"  عينة مكررة «{title}»: {ts}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
