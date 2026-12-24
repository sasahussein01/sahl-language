#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق أيقونات القوالب (موجة 42) — اتساق الأيقونة مع التوكنز.

لكل قالب مسجل بيفحص: وجود assets/icon.svg، إنه XML صالح،
viewBox ثابت 0 0 108 108، لون accent من design/tokens.json
موجود فعلاً في رسم الأيقونة، وتدرج icon في sahl.json بيبدأ
بنفس accent وينتهي بـaccentSoft. بيبلغ أي كسر بالاسم.

الاستخدام:
    python3 tools/template_icon_audit.py [--json] [--check]
--check بيرجع 1 لو أي قالب أيقونته مش متسقة.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    issues = []
    tokens_path = os.path.join(folder, "design", "tokens.json")
    manifest_path = os.path.join(folder, "sahl.json")
    icon_path = os.path.join(folder, "assets", "icon.svg")
    accent = soft = None
    if os.path.isfile(tokens_path):
        colors = json.load(open(tokens_path, encoding="utf-8")).get(
            "color", {})
        accent, soft = colors.get("accent"), colors.get("accentSoft")
    else:
        issues.append("design/tokens.json مفقود")
    if not os.path.isfile(icon_path):
        issues.append("assets/icon.svg مفقود")
    else:
        svg = open(icon_path, encoding="utf-8").read()
        try:
            root_el = ET.fromstring(svg)
            if root_el.get("viewBox") != "0 0 108 108":
                issues.append(f"viewBox={root_el.get('viewBox')!r}")
        except ET.ParseError as exc:
            issues.append(f"icon.svg مش XML صالح: {exc}")
        if accent and accent.lower() not in svg.lower():
            issues.append(f"accent {accent} مش في رسم الأيقونة")
    if os.path.isfile(manifest_path):
        icon = json.load(open(manifest_path, encoding="utf-8")).get("icon")
        if not icon:
            issues.append("sahl.json من غير icon")
        else:
            gradient = [str(c).lower() for c in icon.get("gradient", [])]
            expected = [c.lower() for c in (accent, soft) if c]
            if expected and gradient != expected:
                issues.append(
                    f"تدرج icon {gradient} != توكنز {expected}")
            if not icon.get("letter"):
                issues.append("icon من غير letter")
    else:
        issues.append("sahl.json مفقود")
    return {"name": name, "accent": accent, "issues": issues}


def build_report(root=ROOT):
    rows = [audit_template(name, root) for name in TEMPLATES]
    broken = [r["name"] for r in rows if r["issues"]]
    return {"registered": len(TEMPLATES),
            "consistent": len(rows) - len(broken),
            "broken": broken, "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب مسجلة: {report['registered']} — أيقونات متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
