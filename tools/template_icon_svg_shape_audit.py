#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق شكل أيقونة SVG للقوالب (موجة AF).

الأيقونة الحديثة: خلفية مستديرة rx=24 بلون الأساسي، دائرة
وشريط بلون الأساسي الناعم، وviewBox ثابت 0 0 108 108.
غياب لون أو viewBox غلط كسر؛ شكل قديم مختلف ملاحظة.

الاستخدام:
    python3 tools/template_icon_svg_shape_audit.py [--json] [--check]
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


SHAPE_RE = re.compile(r"<(\w+)")


def audit_template(name, root=ROOT):
    svg = _read(root, "templates", name, "assets", "icon.svg")
    manifest_path = os.path.join(root, "templates", name, "sahl.json")
    gradient = []
    if os.path.isfile(manifest_path):
        try:
            manifest = json.load(open(manifest_path, encoding="utf-8"))
            gradient = [str(c).lower() for c in
                        (manifest.get("icon") or {}).get("gradient", [])]
        except ValueError:
            gradient = []
    shape = SHAPE_RE.findall(svg)
    modern = shape == ["svg", "rect", "circle", "rect"]
    issues, notes = [], []
    if not svg:
        issues.append("assets/icon.svg مفقود")
    if 'viewBox="0 0 108 108"' not in svg:
        issues.append("viewBox مش 0 0 108 108")
    for color in gradient:
        if color not in svg.lower():
            issues.append(f"لون تدرج {color} مش في رسم الأيقونة")
    if modern and 'rx="24"' not in svg:
        issues.append("خلفية الأيقونة الحديثة من غير rx=24")
    if not modern:
        notes.append(f"شكل أيقونة قديم: {shape}")
    return {"name": name, "modern": modern, "shape": shape,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    report = {"registered": len(names),
              "consistent": len(rows) - len(broken),
              "broken": broken,
              "modern": sum(1 for r in rows if r["modern"]),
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
              f"— بشكل حديث: {report['modern']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
