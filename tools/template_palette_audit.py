#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق لوحات ألوان القوالب (موجة L) — تباين وتشبع هادي.

لكل قالب مسجل بيقرأ design/tokens.json وبيحسب: تباين WCAG
للون الأساسي (accent) على السطح، وتباين النص على الخلفية،
وتشبع HSV للأساسي (حارس ضد النيون). الأساسي المكرر بين
قالبين بيُبلَّغ كملاحظة مش كسر (قوالب قديمة بتتشارك ألواناً).
--check بيفشل لو تباين أساسي < 4.5 أو نص < 7 أو تشبع > 0.75
أو توكنز ناقصة/مش hex.

الاستخدام:
    python3 tools/template_palette_audit.py [--json] [--check]
"""
import colorsys
import json
import os
import re
import sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
MIN_ACCENT_CONTRAST = 4.5
MIN_TEXT_CONTRAST = 7.0
MAX_SATURATION = 0.75


def _rgb(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))


def _luminance(hex_color):
    channels = []
    for value in _rgb(hex_color):
        channels.append(value / 12.92 if value <= 0.03928
                        else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] \
        + 0.0722 * channels[2]


def contrast_ratio(first, second):
    """نسبة تباين WCAG بين لونين hex."""
    high, low = sorted((_luminance(first), _luminance(second)),
                       reverse=True)
    return (high + 0.05) / (low + 0.05)


def audit_template(name, root=ROOT):
    path = os.path.join(root, "templates", name, "design", "tokens.json")
    issues = []
    colors = {}
    if not os.path.isfile(path):
        issues.append("design/tokens.json مفقود")
    else:
        colors = json.load(open(path, encoding="utf-8")).get("color", {})
    for key in ("accent", "accentSoft", "background", "surface", "text"):
        if not HEX_RE.match(str(colors.get(key, ""))):
            issues.append(f"color.{key} مش hex صالح: {colors.get(key)!r}")
    row = {"name": name, "accent": colors.get("accent"),
           "accent_contrast": None, "text_contrast": None,
           "saturation": None, "issues": issues}
    if issues:
        return row
    row["accent_contrast"] = round(
        contrast_ratio(colors["accent"], colors["surface"]), 2)
    row["text_contrast"] = round(
        contrast_ratio(colors["text"], colors["background"]), 2)
    row["saturation"] = round(
        colorsys.rgb_to_hsv(*_rgb(colors["accent"]))[1], 3)
    if row["accent_contrast"] < MIN_ACCENT_CONTRAST:
        issues.append(f"تباين أساسي {row['accent_contrast']} < 4.5")
    if row["text_contrast"] < MIN_TEXT_CONTRAST:
        issues.append(f"تباين نص {row['text_contrast']} < 7")
    if row["saturation"] > MAX_SATURATION:
        issues.append(f"تشبع أساسي {row['saturation']} > 0.75 (نيون؟)")
    return row


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(name, root=root) for name in names]
    accents = Counter(r["accent"] for r in rows if r["accent"])
    broken = [r["name"] for r in rows if r["issues"]]
    measured = [r for r in rows if r["accent_contrast"] is not None]
    return {
        "registered": len(names),
        "calm": len(rows) - len(broken),
        "broken": broken,
        "duplicate_accents": {c: n for c, n in sorted(accents.items())
                              if n > 1},
        "min_accent_contrast": min(
            (r["accent_contrast"] for r in measured), default=None),
        "min_text_contrast": min(
            (r["text_contrast"] for r in measured), default=None),
        "max_saturation": max(
            (r["saturation"] for r in measured), default=None),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — لوحات هادية: "
              f"{report['calm']} — مكسورة: {len(report['broken'])} — "
              f"أقل تباين أساسي: {report['min_accent_contrast']} — "
              f"أقل تباين نص: {report['min_text_contrast']} — "
              f"أعلى تشبع: {report['max_saturation']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
