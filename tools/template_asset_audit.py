#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق أصول القوالب (موجة Q) — أيقونة واتساق ألوان ومجلدات.

لكل قالب مسجل بيتحقق: assets/icon.svg موجودة وبتحمل لوني
accent وaccentSoft من design/tokens.json حرفياً، ومجلدات
images/icons/fonts/lottie فيها README، وassets/README.md
موجود، ومفيش إيموجي في الأيقونة. حجم الأصول الكلي بيُبلَّغ
عشان باقة الإنترنت وحجم APK. --check بيفشل لو فيه مكسور.

الاستخدام:
    python3 tools/template_asset_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

ASSET_DIRS = ("images", "icons", "fonts", "lottie")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    issues = []
    tokens_path = os.path.join(folder, "design", "tokens.json")
    colors = {}
    if os.path.isfile(tokens_path):
        colors = json.load(open(tokens_path, encoding="utf-8")).get(
            "color", {})
    else:
        issues.append("design/tokens.json مفقود")
    icon_path = os.path.join(folder, "assets", "icon.svg")
    icon = ""
    if os.path.isfile(icon_path):
        icon = open(icon_path, encoding="utf-8").read()
    else:
        issues.append("assets/icon.svg مفقودة")
    for key in ("accent", "accentSoft"):
        value = colors.get(key)
        if icon and value and value not in icon:
            issues.append(f"الأيقونة مش بتحمل {key}={value}")
    if icon and EMOJI.search(icon):
        issues.append("إيموجي في الأيقونة")
    if not os.path.isfile(os.path.join(folder, "assets", "README.md")):
        issues.append("assets/README.md مفقود")
    for sub in ASSET_DIRS:
        if not os.path.isfile(os.path.join(folder, "assets", sub,
                                           "README.md")):
            issues.append(f"assets/{sub}/README.md مفقود")
    total_bytes = 0
    assets_dir = os.path.join(folder, "assets")
    if os.path.isdir(assets_dir):
        for dirpath, _dirs, filenames in os.walk(assets_dir):
            for fn in filenames:
                total_bytes += os.path.getsize(os.path.join(dirpath, fn))
    return {"name": name, "accent": colors.get("accent"),
            "asset_bytes": total_bytes, "issues": issues}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(name, root=root) for name in names]
    broken = [r["name"] for r in rows if r["issues"]]
    return {
        "registered": len(names),
        "complete": len(rows) - len(broken),
        "broken": broken,
        "total_asset_bytes": sum(r["asset_bytes"] for r in rows),
        "max_asset_bytes": max((r["asset_bytes"] for r in rows),
                               default=0),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — أصول كاملة: "
              f"{report['complete']} — مكسورة: {len(report['broken'])} "
              f"— بايتات أصول كلية: {report['total_asset_bytes']} "
              f"— أكبر قالب: {report['max_asset_bytes']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
