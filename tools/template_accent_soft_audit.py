#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق اللون الأساسي الناعم في القوالب (موجة Z).

accentSoft في التوكنز لازم يطابق لون_الأساسي_الناعم في
الثيم والطرف الثاني من تدرج أيقونة المانيفست، ونص القالب
عليه بتباين 7 على الأقل، وهو أفتح من الأساسي (ثلاثة
قوالب قديمة ملاحظة). اختلاف المصادر أو التباين كسر.

الاستخدام:
    python3 tools/template_accent_soft_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

SOFT_RE = re.compile(r'لون_الأساسي_الناعم = "(#[0-9A-Fa-f]{6})"')


def _rgb(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) / 255
                 for i in (1, 3, 5))


def _luminance(hex_color):
    channels = []
    for value in _rgb(hex_color):
        channels.append(value / 12.92 if value <= 0.03928
                        else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] \
        + 0.0722 * channels[2]


def contrast_ratio(first, second):
    high = max(_luminance(first), _luminance(second))
    low = min(_luminance(first), _luminance(second))
    return (high + 0.05) / (low + 0.05)


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    issues, notes = [], []
    accent = soft = text_color = None
    tokens_path = os.path.join(folder, "design", "tokens.json")
    if os.path.isfile(tokens_path):
        try:
            colors = json.load(
                open(tokens_path, encoding="utf-8")).get("color", {})
            accent = colors.get("accent")
            soft = colors.get("accentSoft")
            text_color = colors.get("text")
        except (ValueError, OSError):
            issues.append("design/tokens.json مش JSON صالح")
    theme_path = os.path.join(folder, "src", "themes", "theme.sahl")
    theme_soft = None
    if os.path.isfile(theme_path):
        match = SOFT_RE.search(open(theme_path, encoding="utf-8").read())
        theme_soft = match.group(1) if match else None
    gradient = []
    manifest_path = os.path.join(folder, "sahl.json")
    if os.path.isfile(manifest_path):
        try:
            gradient = (json.load(open(manifest_path, encoding="utf-8"))
                        .get("icon") or {}).get("gradient") or []
        except (ValueError, OSError):
            issues.append("sahl.json مش JSON صالح")
    if not soft:
        issues.append("من غير accentSoft في التوكنز")
    else:
        if theme_soft != soft:
            issues.append(
                f"ناعم الثيم {theme_soft} != ناعم التوكنز {soft}")
        if gradient != [accent, soft]:
            issues.append(f"تدرج الأيقونة {gradient} != [{accent}, {soft}]")
        if accent and _luminance(soft) <= _luminance(accent):
            notes.append("الناعم مش أفتح من الأساسي")
    text_contrast = None
    if soft and text_color:
        text_contrast = round(contrast_ratio(text_color, soft), 2)
        if text_contrast < 7:
            issues.append(f"تباين نص على الناعم {text_contrast} < 7")
    return {"name": name, "accent": accent, "accent_soft": soft,
            "theme_soft": theme_soft, "gradient": gradient,
            "text_on_soft_contrast": text_contrast,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    contrasts = [r["text_on_soft_contrast"] for r in rows
                 if r["text_on_soft_contrast"] is not None]
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "min_text_on_soft_contrast": min(contrasts) if contrasts else None,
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
              f"— أقل تباين نص على الناعم: "
              f"{report['min_text_on_soft_contrast']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
