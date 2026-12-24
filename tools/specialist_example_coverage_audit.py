#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تغطية أمثلة الورش المتخصصة والترفيه (موجة AU).

برامج examples/programs-waveAU: 96 برنامجاً، 6 لكل قالب AU (4 حسابات ونقاط وتقدم)، كل برنامج يستورد خدمة قالبه فعلياً ويطبع ناتجين، وبرامج الحسابات شايلة تعليق الحد الصريح «مش تنفيذ فعلي من التطبيق». نقص أو كسر في التغطية كسر؛ قالب مش AU ملاحظة.

الاستخدام:
    python3 tools/specialist_example_coverage_audit.py [--json] [--check]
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


AU_TEMPLATES = ('padel', 'bowling', 'climbing', 'gokart', 'arcade', 'yogastudio', 'theatertroupe', 'podcast', 'photostudio', 'signshop', 'frameshop', 'aluminum', 'welding', 'ironing', 'phonerepair', 'skating')


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = name in AU_TEMPLATES
    if not modern:
        notes.append("قالب مش من موجة AU")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    folder = os.path.join(root, "examples", "programs-waveAU")
    files = sorted(f for f in os.listdir(folder)
                   if f"-{name}-" in f) if os.path.isdir(folder) else []
    if len(files) != 6:
        issues.append(f"برامج {name} عددها {len(files)} مش 6")
    for fn in files:
        text = _read(root, "examples", "programs-waveAU", fn)
        if f'"../../templates/{name}/src/services/{name}.sahl"' not in text:
            issues.append(f"{fn} مش بيستورد خدمة القالب")
        if len(re.findall(r"(?m)^اطبع ", text)) != 2:
            issues.append(f"{fn} مش بيطبع ناتجين بالضبط")
        if "-calc" in fn and "مش تنفيذ فعلي من التطبيق" not in text:
            issues.append(f"{fn} من غير تعليق حد صريح")
    return {"name": name, "modern": modern, "programs": files,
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
