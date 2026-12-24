#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق فروع إعدادات القوالب (موجة AF).

شاشة الإعدادات الحديثة لازم تحفظ كل مفتاح (إشعارات واهتزاز)
بقيمتين «1» و«0» في فرعي لو/ولا، وتقرأ قيمة المفتاحين،
وتسند مقبض عرض حالة الإعدادات. فرع ناقص كسر؛ غياب الشكل
الحديث ملاحظة تاريخية.

الاستخدام:
    python3 tools/template_settings_branch_audit.py [--json] [--check]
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


def audit_template(name, root=ROOT):
    text = _read(root, "templates", name, "src", "screens",
                 "settings.sahl")
    modern = f"مفتاح_اشعارات_{name}" in text
    issues, notes = [], []
    saved = {}
    if modern:
        for key in ("اشعارات", "اهتزاز"):
            saved[key] = [v for v in ("1", "0")
                          if f'احفظ_قيمة("{key}", "{v}")' in text]
            if saved[key] != ["1", "0"]:
                issues.append(f"مفتاح {key} مش بيتحفظ بـ1 و0 معاً")
        for var in (f"مفتاح_اشعارات_{name}", f"مفتاح_اهتزاز_{name}"):
            if f"قيمة_المفتاح({var})" not in text:
                issues.append(f"قيمة {var} مش بتتقرأ قبل الحفظ")
        if f"عرض_حالة_اعدادات_{name} =" not in text:
            issues.append("مقبض عرض حالة الإعدادات مش مسند")
    else:
        notes.append("إعدادات بشكل تاريخي من غير مفاتيح مسبوقة")
    return {"name": name, "modern": modern, "saved": saved,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    report = {"registered": len(names),
              "consistent": len(rows) - len(broken),
              "broken": broken,
              "modern": sum(1 for r in rows if r["modern"]),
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
              f"— حديثة: {report['modern']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
