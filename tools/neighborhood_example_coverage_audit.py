#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تغطية أمثلة محلات وورش الحي (موجة AR).

لكل قالب AR ستة برامج في examples/programs-waveAR (4 حسابات مجال ونقاط وتقدم/عد تنازلي)، كلها بتستورد خدمة القالب فعلياً وبتطبع سطرين، وبرامج الحسابات شايلة تعليق الحد الصريح. نقص أو اختلاف كسر؛ القوالب التانية ملاحظة.

الاستخدام:
    python3 tools/neighborhood_example_coverage_audit.py [--json] [--check]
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


AR_TEMPLATES = ('carwash', 'tireshop', 'glassshop', 'sweetshop', 'icecream', 'nutshop', 'herbshop', 'giftshop', 'beautysalon', 'nursery', 'martialarts', 'footballacademy', 'catering', 'homecleaning', 'waterfilter', 'marble')
KINDS = ("calc1", "calc2", "calc3", "calc4", "points", "progress")


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = name in AR_TEMPLATES
    if not modern:
        notes.append("قالب مش من موجة AR")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    folder = os.path.join(root, "examples", "programs-waveAR")
    files = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    mine = [f for f in files if f"-{name}-" in f]
    if len(mine) != 6:
        issues.append(f"برامج {name} في programs-waveAR: {len(mine)} مش 6")
    for kind in KINDS:
        match = [f for f in mine if f.endswith("-" + kind + ".sahl")]
        if len(match) != 1:
            issues.append(f"برنامج {kind} لقالب {name}: {len(match)}")
            continue
        text = _read(folder, match[0])
        if f"../../templates/{name}/src/services/{name}.sahl" not in text:
            issues.append(f"{match[0]} مش بيستورد خدمة القالب")
        if len(re.findall(r"(?m)^اطبع ", text)) != 2:
            issues.append(f"{match[0]} مش بيطبع سطرين")
        if kind.startswith("calc") and "مش حجز خدمة حقيقي" not in text:
            issues.append(f"{match[0]} من غير تعليق حد صريح")
    return {"name": name, "modern": modern, "programs": mine,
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
