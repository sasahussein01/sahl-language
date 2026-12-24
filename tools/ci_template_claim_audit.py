#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق ادعاءات قوالب موجة CI (بساتين وحقول وصوب). الحد الصريح «مش تنفيذ فعلي من التطبيق» لازم يظهر في README وAGENTS والتوثيق والرئيسية والخدمة والإعدادات، وممنوع عبارات تنفيذ/حجز/دفع فعلي أو نداءات شبكة.

قوالب موجة CI مسجلة في سقالة `sahlc.py new` فوق الـ336
القديمة (352 كلها)، فالأداة بتدقق الستة عشر قالب CI بالاسم
وبتبلغ حالة التسجيل بصراحة.

الاستخدام:
    python3 tools/ci_template_claim_audit.py [--json] [--check]
--check بيرجع 1 لو أي قالب CI فيه كسر.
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

CI_TEMPLATES = ('guavaorchard', 'datepalmgrove', 'bananagrove', 'grapevineyard',
                'strawberryfield', 'watermelonpatch', 'cucumberpatch', 'tomatogarden',
                'potatofield', 'onionfield', 'garlicfield', 'pepperpatch',
                'eggplantpatch', 'okrapatch', 'cornfield', 'wheatfield')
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
    if name not in CI_TEMPLATES:
        return {"name": name, "issues": [f"{name} مش من قوالب CI"]}
    for rel in ("README.md", "AGENTS.md", os.path.join("docs", "README.md"),
                os.path.join("src", "screens", "home.sahl"),
                os.path.join("src", "screens", "settings.sahl"),
                os.path.join("src", "services", name + ".sahl")):
        if HONEST not in _read(root, "templates", name, rel):
            issues.append(f"الحد الصريح غايب من {rel}")
    for rel in (os.path.join("src", "services", name + ".sahl"),
                os.path.join("src", "screens", "home.sahl")):
        text = _read(root, "templates", name, rel)
        for token in ("http://", "https://", "جلب(", "طلب_شبكة",
                      "احجز الآن", "ادفع الآن", "نفذ الآن", "حجز مؤكد",
                      "دفع إلكتروني شغال", "تنفيذ فوري"):
            if token in text:
                issues.append(f"ادعاء أو نداء ممنوع في {rel}: {token}")
    return {"name": name, "issues": issues}


def build_report(root=ROOT):
    rows = [audit_template(n, root=root) for n in CI_TEMPLATES]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(TEMPLATES), "ci": len(rows),
            "consistent": len(rows) - len(broken), "broken": broken,
            "registration_pending": [n for n in CI_TEMPLATES
                                     if n not in TEMPLATES],
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب CI: {report['ci']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— مسجلة في السقالة: {report['registered']} "
              f"— تسجيل CI المعلق: {len(report['registration_pending'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
