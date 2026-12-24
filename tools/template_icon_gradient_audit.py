#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق أيقونة وتدرج القوالب (موجة T).

لكل قالب مسجل: تدرج أيقونة sahl.json لازم يساوي
[accent, accentSoft] من design/tokens.json بالترتيب،
وحرف الأيقونة حرف واحد، ولون accent في config/app.json
يساوي accent التوكنز، وأيقونة SVG بتحمل اللونين.
أي اختلاف كسر — الأيقونة اللي بتتولد لازم تطابق الهوية.

الاستخدام:
    python3 tools/template_icon_gradient_audit.py [--json] [--check]
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402


def _json(path):
    if os.path.isfile(path):
        return json.load(open(path, encoding="utf-8"))
    return None


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    issues = []
    manifest = _json(os.path.join(folder, "sahl.json")) or {}
    tokens = (_json(os.path.join(folder, "design", "tokens.json"))
              or {}).get("color", {})
    config = _json(os.path.join(folder, "config", "app.json")) or {}
    accent = tokens.get("accent", "")
    soft = tokens.get("accentSoft", "")
    icon = manifest.get("icon", {})
    if icon.get("gradient") != [accent, soft]:
        issues.append(
            f"تدرج الأيقونة {icon.get('gradient')} != "
            f"[{accent}, {soft}] من التوكنز")
    if len(icon.get("letter", "")) != 1:
        issues.append(f"حرف الأيقونة مش حرف واحد: {icon.get('letter')!r}")
    if config.get("accent") and config["accent"] != accent:
        issues.append("accent في config/app.json مختلف عن التوكنز")
    svg_path = os.path.join(folder, "assets", "icon.svg")
    if os.path.isfile(svg_path):
        svg = open(svg_path, encoding="utf-8").read()
        for color in (accent, soft):
            if color and color not in svg:
                issues.append(f"أيقونة SVG من غير اللون {color}")
    else:
        issues.append("assets/icon.svg مفقودة")
    return {"name": name, "accent": accent, "accent_soft": soft,
            "letter": icon.get("letter", ""), "issues": issues}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "distinct_accents": len({r["accent"] for r in rows if r["accent"]}),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — أيقونة متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— ألوان أساسية مميزة: {report['distinct_accents']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
