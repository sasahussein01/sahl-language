#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق شكل نماذج القوالب (موجة W).

كل قالب لازم يكون عنده نموذج صنف في src/models/ فيه دالة
`انشئ` وحقول ودوال، من غير حقل أو دالة مكررة جوه النموذج
نفسه. الشكل القياسي الجديد (3 حقول و4 دوال: انشئ وتسجيل
وقرب وسطر عرض) بيُبلَّغ، والانحراف عنه في القوالب القديمة
ملاحظة مش كسر. أسماء الحقول والدوال المميزة للمجال بتتجمع
عبر القوالب وتكرارها بيُبلَّغ كملاحظة تاريخية.

الاستخدام:
    python3 tools/template_model_shape_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

CLASS_RE = re.compile(r"(?m)^صنف\s+(\S+)\s*\{")
FIELD_RE = re.compile(r"(?m)^    متغير\s+(\S+)\s*=")
METHOD_RE = re.compile(r"(?m)^    دالة\s+(\S+)\s*\(")
GENERIC_FIELDS = {"اسم_العنصر"}
GENERIC_METHODS = {"انشئ", "سطر_العرض"}


def audit_template(name, root=ROOT):
    models_dir = os.path.join(root, "templates", name, "src", "models")
    files = []
    if os.path.isdir(models_dir):
        files = sorted(f for f in os.listdir(models_dir)
                       if f.endswith(".sahl"))
    classes, fields, methods = [], [], []
    for fn in files:
        text = open(os.path.join(models_dir, fn), encoding="utf-8").read()
        classes += CLASS_RE.findall(text)
        fields += FIELD_RE.findall(text)
        methods += METHOD_RE.findall(text)
    issues, notes = [], []
    if not files:
        issues.append("مفيش نموذج في src/models/")
    if files and not classes:
        issues.append("النموذج من غير صنف")
    if files and "انشئ" not in methods:
        issues.append("النموذج من غير دالة انشئ")
    for label, values in (("حقول", fields), ("دوال", methods)):
        repeated = [v for v, c in Counter(values).items()
                    if c > 1 and v != "انشئ"]
        if repeated:
            issues.append(f"{label} مكررة جوه النموذج: {repeated}")
    standard = len(fields) == 3 and len(methods) == 4
    if files and not standard:
        notes.append(f"شكل غير قياسي: {len(fields)} حقل و"
                     f"{len(methods)} دالة (القياسي 3 و4)")
    return {"name": name, "model_files": files, "classes": classes,
            "fields": fields, "methods": methods,
            "standard_shape": standard, "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    field_owners, method_owners = defaultdict(list), defaultdict(list)
    for row in rows:
        for field in set(row["fields"]) - GENERIC_FIELDS:
            field_owners[field].append(row["name"])
        for method in set(row["methods"]) - GENERIC_METHODS:
            method_owners[method].append(row["name"])
    duplicate_fields = {f: sorted(ts) for f, ts
                        in sorted(field_owners.items()) if len(ts) > 1}
    duplicate_methods = {m: sorted(ts) for m, ts
                         in sorted(method_owners.items()) if len(ts) > 1}
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "with_model": len([r for r in rows if r["model_files"]]),
        "standard_shape": len([r for r in rows if r["standard_shape"]]),
        "broken": broken,
        "total_fields": sum(len(r["fields"]) for r in rows),
        "total_methods": sum(len(r["methods"]) for r in rows),
        "duplicate_fields": duplicate_fields,
        "duplicate_methods": duplicate_methods,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — بنموذج: "
              f"{report['with_model']} — شكل قياسي: "
              f"{report['standard_shape']} — مكسورة: "
              f"{len(report['broken'])} — حقول: {report['total_fields']} "
              f"— دوال: {report['total_methods']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
