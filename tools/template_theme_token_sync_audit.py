#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق مزامنة ثيم وتوكنز القوالب (موجة AC).

لونا الأساسي والأساسي الناعم في `src/themes/theme.sahl`
ونصف قطر البطاقة ومسافة الصفحة لازم يطابقوا
`design/tokens.json`، ولون الأساسي مذكور في
`design/colors.md` — اختلاف أي قيمة منها كسر، لأن
الواجهة هتتلون بلون والتوثيق والتوكنز بلون تاني.
المحايدات (خلفية وسطح ونص وحدود) اختلافها أو غياب
متغير في ثيم قديم ملاحظة تاريخية.

الاستخدام:
    python3 tools/template_theme_token_sync_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

COLOR_VARS = {
    "لون_الخلفية": "background",
    "لون_السطح": "surface",
    "لون_النص": "text",
    "لون_النص_الخافت": "textDim",
    "لون_الحدود": "outline",
    "لون_الأساسي": "accent",
    "لون_الأساسي_الناعم": "accentSoft",
}


def _read(path):
    return open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    issues, notes = [], []
    tokens_path = os.path.join(folder, "design", "tokens.json")
    tokens = json.load(open(tokens_path, encoding="utf-8")) \
        if os.path.isfile(tokens_path) else {}
    colors = tokens.get("color", {})
    theme = _read(os.path.join(folder, "src", "themes", "theme.sahl"))
    synced = 0
    for var, key in COLOR_VARS.items():
        match = re.search(re.escape(var) + r'\s*=\s*"(#[0-9A-Fa-f]{6})"',
                          theme)
        if not match:
            notes.append(f"متغير ثيم ناقص تاريخياً: {var}")
            continue
        if key in colors and match.group(1).upper() != colors[key].upper():
            message = (f"{var} {match.group(1)} غير توكن {key} "
                       f"{colors[key]}")
            if key in ("accent", "accentSoft"):
                issues.append(message)
            else:
                notes.append(message + " (محايد تاريخي)")
        else:
            synced += 1
    radius = re.search(r"نصف_قطر_البطاقة\s*=\s*(\d+)", theme)
    card_radius = tokens.get("radiusDp", {}).get("card")
    if radius and card_radius is not None:
        if int(radius.group(1)) != card_radius:
            issues.append(f"نصف قطر البطاقة {radius.group(1)} غير "
                          f"التوكن {card_radius}")
        else:
            synced += 1
    spacing = re.search(r"مسافة_الصفحة\s*=\s*(\d+)", theme)
    if spacing and tokens.get("spacingDp"):
        if int(spacing.group(1)) not in tokens["spacingDp"]:
            issues.append(f"مسافة الصفحة {spacing.group(1)} مش في "
                          f"توكنز المسافات {tokens['spacingDp']}")
        else:
            synced += 1
    colors_md = _read(os.path.join(folder, "design", "colors.md"))
    accent = colors.get("accent", "")
    if accent and accent.upper() not in colors_md.upper():
        issues.append(f"لون الأساسي {accent} مش مذكور في colors.md")
    return {"name": name, "synced": synced, "accent": accent or None,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "fully_synced": sum(1 for r in rows if r["synced"] == 9),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— متزامنة كلياً: {report['fully_synced']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
