#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق نصف قطر ومسافة ثيم القوالب (موجة AI).

نصف قطر البطاقة في التوكنز هو نصف_قطر_البطاقة في الثيم، ومسافة الصفحة من قيم spacingDp، واللون الأساسي واحد في الاتنين. اختلاف كسر؛ القديم ملاحظة.

الاستخدام:
    python3 tools/template_theme_radius_audit.py [--json] [--check]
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

def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    radius = None
    if modern:
        try:
            tokens = json.load(open(os.path.join(
                root, "templates", name, "design", "tokens.json"), encoding="utf-8"))
        except (OSError, ValueError):
            tokens = {}
            issues.append("توكنز التصميم مش مقروءة")
        theme = _read(root, "templates", name, "src", "themes", "theme.sahl")
        found = re.search(r"نصف_قطر_البطاقة = (\d+)", theme)
        radius = int(found.group(1)) if found else None
        if radius != tokens.get("radiusDp", {}).get("card"):
            issues.append("نصف قطر البطاقة مختلف بين التوكنز والثيم")
        spacing = re.search(r"مسافة_الصفحة = (\d+)", theme)
        if not spacing or int(spacing.group(1)) not in tokens.get("spacingDp", []):
            issues.append("مسافة الصفحة مش من قيم spacingDp")
        accent = tokens.get("color", {}).get("accent", "")
        if accent and accent not in theme:
            issues.append("اللون الأساسي مش موجود في الثيم")
    else:
        notes.append("قالب قديم من غير ثيم حديث")
    return {"name": name, "modern": modern, "radius": radius,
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
