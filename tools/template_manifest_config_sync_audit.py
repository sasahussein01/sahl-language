#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق مزامنة مانيفست وإعدادات القوالب (موجة AF).

sahl.json وconfig/app.json وdesign/tokens.json لازم يتفقوا
على الحزمة والصلاحيات ونقطة الدخول والاسم العربي ولون
الأساسي واتجاه RTL. اختلاف أي حقل كسر؛ اختلاف اسم الثيم
التاريخي (قبل calm-light) ملاحظة.

الاستخدام:
    python3 tools/template_manifest_config_sync_audit.py [--json] [--check]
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


def _json(root, *parts):
    path = os.path.join(root, *parts)
    if not os.path.isfile(path):
        return {}
    try:
        return json.load(open(path, encoding="utf-8"))
    except (ValueError, OSError):
        return {}


def audit_template(name, root=ROOT):
    manifest = _json(root, "templates", name, "sahl.json")
    config = _json(root, "templates", name, "config", "app.json")
    tokens = _json(root, "templates", name, "design", "tokens.json")
    accent = (tokens.get("color") or {}).get("accent", "")
    issues, notes = [], []
    if not manifest or not config:
        issues.append("sahl.json أو config/app.json مفقود/مكسور")
    checks = {
        "package": manifest.get("package") == config.get("package"),
        "permissions": manifest.get("permissions")
        == config.get("permissions"),
        "entry": manifest.get("entry") == config.get("entry"),
        "appName": config.get("appName") == manifest.get("nameAr"),
        "accent": str(config.get("accent", "")).upper()
        == str(accent).upper(),
        "rtl": config.get("rtl") is True,
    }
    for field, ok in checks.items():
        if not ok:
            issues.append(f"حقل {field} مش متزامن بين الملفات")
    theme_synced = manifest.get("theme") == config.get("theme")
    if not theme_synced:
        notes.append("اسم ثيم تاريخي مختلف في config/app.json")
    return {"name": name, "checks": checks,
            "synced": sum(checks.values()),
            "theme_synced": theme_synced,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    report = {"registered": len(names),
              "consistent": len(rows) - len(broken),
              "broken": broken,
              "fully_synced": sum(1 for r in rows if r["synced"] == 6),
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
              f"— متزامنة كلياً: {report['fully_synced']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
