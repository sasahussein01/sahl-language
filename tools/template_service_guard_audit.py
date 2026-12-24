#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق حراس صفر دوال خدمة القوالب (موجة AC).

خدمة القالب الحديث (`src/services/<name>.sahl` بثماني
دوال: 4 حسابات مجال ونقاط ونسبة وعد تنازلي ووصف قرب)
كل دالة فيها ما عدا وصف القرب النصي لازم تحرس المدخلات
غير الموجبة بـ`رجع 0`، عشان صفر أو سالب ما يطلعش رقم
وهمي في الواجهة. دالة حديثة من غير حارس كسر؛ خدمة بعدد
دوال مختلف ملاحظة تاريخية.

الاستخدام:
    python3 tools/template_service_guard_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

FUNC_RE = re.compile(
    r"(?m)^دالة\s+(\S+)\(([^)]*)\)\s*\{(.*?)(?=^دالة\s+|\Z)", re.S)


def audit_template(name, root=ROOT):
    path = os.path.join(root, "templates", name,
                        "src", "services", name + ".sahl")
    issues, notes = [], []
    if not os.path.isfile(path):
        return {"name": name, "functions": 0, "modern": False,
                "guarded": 0, "unguarded": [],
                "issues": [], "notes": ["من غير ملف خدمة مجال تاريخياً"]}
    text = open(path, encoding="utf-8").read()
    functions = FUNC_RE.findall(text)
    modern = len(functions) == 8
    unguarded = [fn for fn, _params, body in functions
                 if not fn.startswith("وصف_") and "رجع 0" not in body]
    if modern:
        for fn in unguarded:
            issues.append(f"دالة {fn} من غير حارس رجع 0")
    else:
        notes.append(f"خدمة بعدد دوال تاريخي: {len(functions)}")
    return {"name": name, "functions": len(functions), "modern": modern,
            "guarded": len(functions) - len(unguarded),
            "unguarded": unguarded, "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "modern": sum(1 for r in rows if r["modern"]),
        "total_functions": sum(r["functions"] for r in rows),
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
              f"— خدمات حديثة: {report['modern']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
