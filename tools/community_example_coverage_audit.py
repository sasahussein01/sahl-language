#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تغطية أمثلة المرافق المجتمعية (موجة BA).

برامج examples/programs-waveBA: 96 برنامجاً، 6 لكل قالب BA (4 حسابات ونقاط وتقدم)، كل برنامج يستورد خدمة قالبه فعلياً ويطبع ناتجين، وبرامج الحسابات شايلة تعليق الحد الصريح «مش تنفيذ فعلي من التطبيق». نقص أو كسر في التغطية كسر؛ قالب مش BA ملاحظة.

الاستخدام:
    python3 tools/community_example_coverage_audit.py [--json] [--check]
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
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def _modern(name, root):
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    details = _read(root, "templates", name, "src", "screens", "details.sahl")
    return 'زر "ضيف العنصر"' in home and 'شريحة "نص الهدف"' in details


BA_TEMPLATES = ('railwaystation', 'postoffice', 'recycling', 'composting', 'seedbank', 'fishfarm', 'poultry', 'coldstore', 'shipyard', 'brickkiln', 'roadworks', 'parkcare', 'zoocare', 'horsestable', 'boxinggym', 'laboratory')
KINDS = ("calc1", "calc2", "calc3", "calc4", "points", "progress")


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = name in BA_TEMPLATES
    if not modern:
        notes.append("قالب مش من موجة BA")
        return {"name": name, "modern": False, "programs": 0,
                "issues": issues, "notes": notes}
    folder = os.path.join(root, "examples", "programs-waveBA")
    files = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    mine = [f for f in files if "-%s-" % name in f]
    if len(mine) != 6:
        issues.append(f"برامج {name} عددها {len(mine)} مش 6")
    for kind in KINDS:
        if not any(f.endswith("-%s.sahl" % kind) for f in mine):
            issues.append(f"برنامج {kind} غايب لقالب {name}")
    for fn in mine:
        text = _read(root, "examples", "programs-waveBA", fn)
        if '../../templates/%s/src/services/%s.sahl' % (name, name) \
                not in text:
            issues.append(f"{fn} مش بيستورد خدمة قالبه")
        if len(re.findall(r"(?m)^اطبع ", text)) != 2:
            issues.append(f"{fn} مش بيطبع ناتجين بالظبط")
        if "-calc" in fn and "مش تنفيذ فعلي من التطبيق" not in text:
            issues.append(f"{fn} من غير تعليق الحد الصريح")
    return {"name": name, "modern": modern, "programs": len(mine),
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
    sys.exit(main())
