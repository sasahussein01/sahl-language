#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تميّز قوالب موجة DB عن كل القوالب التانية على القرص: لون أساسي وأيقونة تنقل أولى وعنوان عربي وأسماء دوال خدمة من غير تكرار مع أي قالب تاني.

قوالب موجة DB مسجلة في سقالة `sahlc.py new` فوق الـ400
القديمة (416 كلها)، فالأداة بتدقق الستة عشر قالب DB بالاسم
وبتبلغ حالة التسجيل بصراحة.

الاستخدام:
    python3 tools/db_template_distinct_audit.py [--json] [--check]
--check بيرجع 1 لو أي قالب DB فيه كسر.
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

DB_TEMPLATES = ('papayaorchard', 'pineapplefield', 'coconutgrove', 'passionfruitvine',
                'dragonfruitpatch', 'lycheegrove', 'rambutangrove', 'mangosteengrove',
                'duriangrove', 'jackfruitorchard', 'breadfruitorchard', 'tamarindgrove',
                'carambolagrove', 'sapodillagrove', 'custardappleorchard', 'soursopgrove')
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


def _bits(root, name):
    tokens = _json(root, "templates", name, "design", "tokens.json")
    accent = (tokens.get("color", {}).get("accent") or "").upper()
    main = _read(root, "templates", name, "src", "main.sahl")
    icons = re.findall(r'صفحة "[^"]+" ايقونة "([^"]+)"', main)
    manifest = _json(root, "templates", name, "sahl.json")
    service = _read(root, "templates", name, "src", "services",
                    name + ".sahl")
    funcs = set(re.findall(r"(?m)^دالة\s+(\S+)\(", service))
    return accent, (icons[0] if icons else ""), manifest.get("nameAr"), funcs


def audit_template(name, root=ROOT):
    issues = []
    accent, icon, title, funcs = _bits(root, name)
    if not accent or not icon or not title:
        issues.append(f"لون أو أيقونة أو عنوان ناقص في {name}")
    templates_dir = os.path.join(root, "templates")
    others = [d for d in sorted(os.listdir(templates_dir))
              if d != name and os.path.isdir(os.path.join(templates_dir, d))] \
        if os.path.isdir(templates_dir) else []
    for other in others:
        o_accent, o_icon, o_title, o_funcs = _bits(root, other)
        if accent and accent == o_accent:
            issues.append(f"لون {name} مكرر مع {other}: {accent}")
        if icon and icon == o_icon:
            issues.append(f"أيقونة {name} مكررة مع {other}: {icon}")
        if title and title == o_title:
            issues.append(f"عنوان {name} مكرر مع {other}: {title}")
        shared = funcs & o_funcs
        if shared:
            issues.append(f"دوال خدمة {name} مكررة مع {other}: {sorted(shared)}")
    return {"name": name, "issues": issues}


def build_report(root=ROOT):
    rows = [audit_template(n, root=root) for n in DB_TEMPLATES]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(TEMPLATES), "db": len(rows),
            "consistent": len(rows) - len(broken), "broken": broken,
            "registration_pending": [n for n in DB_TEMPLATES
                                     if n not in TEMPLATES],
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب DB: {report['db']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— مسجلة في السقالة: {report['registered']} "
              f"— تسجيل DB المعلق: {len(report['registration_pending'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
