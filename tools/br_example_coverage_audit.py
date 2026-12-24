#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تغطية أمثلة موجة BR: 96 برنامجاً في examples/programs-br، 6 لكل قالب، كل برنامج بيستورد خدمة قالبه فعلياً وبيطبع ناتجين، وبرامج الحسابات شايلة تعليق الحد الصريح.

قوالب موجة BR مسجلة في سقالة `sahlc.py new` فوق الـ272
القديمة (288 كلها)، فالأداة بتدقق الستة عشر قالب BR بالاسم
وبتبلغ حالة التسجيل بصراحة.

الاستخدام:
    python3 tools/br_example_coverage_audit.py [--json] [--check]
--check بيرجع 1 لو أي قالب BR فيه كسر.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
try:
    from sahl_lang.scaffolder import TEMPLATES
except Exception:  # pragma: no cover
    TEMPLATES = ()

BR_TEMPLATES = ('kilim', 'feltmaking', 'bamboocraft', 'marquetry',
                'gilding', 'faience', 'terracotta', 'stucco',
                'mudbrick', 'thatchroof', 'bonsai', 'herbarium',
                'butterflyhouse', 'wormfarm', 'seaweedfarm', 'oysterfarm')
HONEST = "مش تنفيذ فعلي من التطبيق"


def _read(root, *parts):
    path = os.path.join(root, *parts)
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def _json(root, *parts):
    path = os.path.join(root, *parts)
    if not os.path.isfile(path):
        return {}
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return {}


def audit_template(name, root=ROOT):
    issues = []
    folder = os.path.join(root, "examples", "programs-br")
    files = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    mine = [f for f in files if f"-{name}-" in f]
    if len(mine) != 6:
        issues.append(f"برامج {name} في programs-br: {len(mine)} مش 6")
    for fn in mine:
        text = _read(root, "examples", "programs-br", fn)
        if f'استورد "../../templates/{name}/src/services/{name}.sahl"' not in text:
            issues.append(f"{fn} مش بيستورد خدمة {name}")
        prints = [l for l in text.splitlines() if l.startswith("اطبع ")]
        if len(prints) != 2:
            issues.append(f"{fn} فيه {len(prints)} طباعة مش 2")
        if "-calc" in fn and HONEST not in text:
            issues.append(f"{fn} من غير تعليق الحد الصريح")
    return {"name": name, "issues": issues}


def build_report(root=ROOT):
    rows = [audit_template(n, root=root) for n in BR_TEMPLATES]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(TEMPLATES), "br": len(rows),
            "consistent": len(rows) - len(broken), "broken": broken,
            "registration_pending": [n for n in BR_TEMPLATES
                                     if n not in TEMPLATES],
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب BR: {report['br']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— مسجلة في السقالة: {report['registered']} "
              f"— تسجيل BR المعلق: {len(report['registration_pending'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
