#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق ادعاءات قوالب المرافق المجتمعية (موجة BA).

قوالب موجة BA دفاتر تخطيط وحسابات محلية: الحد الصريح «مش تنفيذ فعلي من التطبيق» لازم يظهر في README والشاشة الرئيسية والخدمة والإعدادات، وممنوع عبارات تنفيذ أو حجز أو دفع فعلي أو نداءات شبكة في الخدمة. أي ادعاء زائد كسر؛ القوالب التانية ملاحظة.

الاستخدام:
    python3 tools/community_template_claim_audit.py [--json] [--check]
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
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def _modern(name, root):
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    details = _read(root, "templates", name, "src", "screens", "details.sahl")
    return 'زر "ضيف العنصر"' in home and 'شريحة "نص الهدف"' in details


BA_TEMPLATES = ('railwaystation', 'postoffice', 'recycling', 'composting', 'seedbank', 'fishfarm', 'poultry', 'coldstore', 'shipyard', 'brickkiln', 'roadworks', 'parkcare', 'zoocare', 'horsestable', 'boxinggym', 'laboratory')


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = name in BA_TEMPLATES
    if not modern:
        notes.append("قالب مش من موجة BA")
        return {"name": name, "modern": False, "issues": issues,
                "notes": notes}
    for rel in ("README.md", os.path.join("src", "screens", "home.sahl"),
                os.path.join("src", "screens", "settings.sahl"),
                os.path.join("src", "services", name + ".sahl")):
        if "مش تنفيذ فعلي من التطبيق" not in _read(
                root, "templates", name, rel):
            issues.append(f"الحد الصريح غايب من {rel}")
    service = _read(root, "templates", name, "src", "services",
                    name + ".sahl")
    for token in ("http://", "https://", "جلب(", "طلب_شبكة",
                  "احجز الآن", "ادفع الآن", "نفذ الآن",
                  "حجز مؤكد", "دفع إلكتروني شغال", "تنفيذ فوري"):
        if token in service:
            issues.append(f"ادعاء أو نداء ممنوع في الخدمة: {token}")
    return {"name": name, "modern": modern, "issues": issues,
            "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(names), "consistent": len(rows) - len(broken),
            "broken": broken,
            "modern": sum(1 for r in rows if r["modern"]),
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— حديثة: {report['modern']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
