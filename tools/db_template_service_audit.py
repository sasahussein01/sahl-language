#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق خدمات قوالب موجة DB: 8 دوال نقية (4 حسابات مجال بحراسة صفر ونقاط ونسبة وعد تنازلي ووصف قرب)، منحنى نقاط معامل 313+ ومكافأة عشرين أكبر من عشرة، ومن غير شبكة.

قوالب موجة DB مسجلة في سقالة `sahlc.py new` فوق الـ400
القديمة (416 كلها)، فالأداة بتدقق الستة عشر قالب DB بالاسم
وبتبلغ حالة التسجيل بصراحة.

الاستخدام:
    python3 tools/db_template_service_audit.py [--json] [--check]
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


def audit_template(name, root=ROOT):
    issues = []
    service = _read(root, "templates", name, "src", "services",
                    name + ".sahl")
    if not service:
        return {"name": name, "issues": [f"خدمة {name} مفقودة"]}
    funcs = re.findall(r"(?m)^دالة\s+(\S+)\(", service)
    if len(funcs) != 8:
        issues.append(f"دوال خدمة {name}: {len(funcs)} مش 8")
    if "استورد رياضيات" not in service:
        issues.append(f"خدمة {name} من غير استورد رياضيات")
    guards = service.count("<= 0 { رجع 0 }")
    if guards < 5:
        issues.append(f"حراسات صفر خدمة {name}: {guards} أقل من 5")
    match = re.search(r"نقاط = \S+ \* (\d+).*?>= 10 \{ نقاط \+= (\d+)"
                      r".*?>= 20 \{ نقاط \+= (\d+)", service, re.S)
    if not match:
        issues.append(f"منحنى نقاط {name} مش موجود بصيغته المتوقعة")
    else:
        mult, bonus10, bonus20 = map(int, match.groups())
        if mult < 313:
            issues.append(f"معامل نقاط {name}: {mult} أقل من 313")
        if bonus20 <= bonus10:
            issues.append(f"مكافأة عشرين {name} مش أكبر من مكافأة عشرة")
    for token in ("http://", "https://", "جلب(", "طلب_شبكة"):
        if token in service:
            issues.append(f"نداء شبكة في خدمة {name}: {token}")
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
