#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق مانيفست قوالب موجة CV: تزامن sahl.json وconfig/app.json وتوكنز التصميم وأيقونة SVG (حزمة ولون وإصدار واتجاه RTL وصلاحيات وثيم calm-light).

قوالب موجة CV مسجلة في سقالة `sahlc.py new` فوق الـ384
القديمة (400 كلها)، فالأداة بتدقق الستة عشر قالب CV بالاسم
وبتبلغ حالة التسجيل بصراحة.

الاستخدام:
    python3 tools/cv_template_manifest_audit.py [--json] [--check]
--check بيرجع 1 لو أي قالب CV فيه كسر.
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

CV_TEMPLATES = ('appleorchard', 'pearorchard', 'peachorchard', 'apricotorchard',
                'plumorchard', 'cherryorchard', 'almondgrove', 'walnutgrove',
                'pistachiogrove', 'hazelnutgrove', 'mulberrygrove', 'loquatorchard',
                'quinceorchard', 'persimmongrove', 'kiwiorchard', 'avocadoorchard')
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
    manifest = _json(root, "templates", name, "sahl.json")
    config = _json(root, "templates", name, "config", "app.json")
    tokens = _json(root, "templates", name, "design", "tokens.json")
    colors = tokens.get("color", {})
    accent, soft = colors.get("accent"), colors.get("accentSoft")
    if manifest.get("name") != name:
        issues.append(f"اسم مانيفست {name}: {manifest.get('name')!r}")
    if manifest.get("package") != f"com.mostafa.{name}":
        issues.append(f"حزمة مانيفست {name}: {manifest.get('package')!r}")
    if manifest.get("direction") != "rtl":
        issues.append(f"اتجاه مانيفست {name} مش rtl")
    if manifest.get("theme") != "calm-light":
        issues.append(f"ثيم مانيفست {name} مش calm-light")
    if manifest.get("permissions") != ["اهتزاز", "اشعارات"]:
        issues.append(f"صلاحيات مانيفست {name}: {manifest.get('permissions')!r}")
    if config.get("package") != manifest.get("package"):
        issues.append(f"حزمة config {name} مش متزامنة مع المانيفست")
    if config.get("versionName") != manifest.get("version"):
        issues.append(f"إصدار config {name} مش متزامن مع المانيفست")
    if config.get("versionCode") != 1:
        issues.append(f"versionCode config {name} مش 1")
    if config.get("orientation") != "portrait" or config.get("rtl") is not True:
        issues.append(f"اتجاه config {name} مش portrait/rtl")
    if (config.get("accent") or "").upper() != (accent or "").upper():
        issues.append(f"لون config {name} مش لون التوكنز")
    gradient = [str(c).upper() for c in
                manifest.get("icon", {}).get("gradient", [])]
    if gradient != [(accent or "").upper(), (soft or "").upper()]:
        issues.append(f"تدرج أيقونة {name} مش accent/accentSoft")
    svg = _read(root, "templates", name, "assets", "icon.svg")
    if not accent or accent.lower() not in svg.lower():
        issues.append(f"لون {name} الأساسي مش في assets/icon.svg")
    if 'viewBox="0 0 108 108"' not in svg:
        issues.append(f"viewBox أيقونة {name} مش 0 0 108 108")
    return {"name": name, "issues": issues}


def build_report(root=ROOT):
    rows = [audit_template(n, root=root) for n in CV_TEMPLATES]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(TEMPLATES), "cv": len(rows),
            "consistent": len(rows) - len(broken), "broken": broken,
            "registration_pending": [n for n in CV_TEMPLATES
                                     if n not in TEMPLATES],
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب CV: {report['cv']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— مسجلة في السقالة: {report['registered']} "
              f"— تسجيل CV المعلق: {len(report['registration_pending'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
