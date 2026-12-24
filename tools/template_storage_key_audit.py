#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق مفاتيح تخزين القوالب (موجة L) — عزل بيانات كل قالب.

بيفحص لكل قالب مسجل: خدمة التخزين بتسبق كل مفتاح باسم
القالب (`احفظ("<name>_" + ...)`)، والمفاتيح المستعملة فعلاً
في src/**/*.sahl عبر احفظ_قيمة/اقرا_قيمة، وإن كل قالب عنده
مفتاح واحد على الأقل، وإن المفتاح الكامل (بعد البادئة) مش
متصادم بين قالبين. المفاتيح العامة زي «اشعارات» آمنة لأن
البادئة بتعزلها. --check بيفشل عند أي كسر.

الاستخدام:
    python3 tools/template_storage_key_audit.py [--json] [--check]
"""
import glob
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

KEY_RE = re.compile(r'(?:احفظ_قيمة|اقرا_قيمة)\("([^"]+)"')
PREFIX_RE = re.compile(r'احفظ\("([^"]+)"\s*\.\s*\+|احفظ\("([^"]+)"\s*\+')


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    issues = []
    storage = os.path.join(folder, "src", "services", "storage.sahl")
    prefix = None
    if not os.path.isfile(storage):
        issues.append("src/services/storage.sahl مفقود")
    else:
        src = open(storage, encoding="utf-8").read()
        match = PREFIX_RE.search(src)
        prefix = (match.group(1) or match.group(2)) if match else None
        if prefix != name + "_":
            issues.append(f"بادئة تخزين {prefix!r} != {name + '_'!r}")
    keys = set()
    for path in glob.glob(os.path.join(folder, "src", "**", "*.sahl"),
                          recursive=True):
        keys.update(KEY_RE.findall(open(path, encoding="utf-8").read()))
    if not keys:
        issues.append("مفيش مفاتيح تخزين مستعملة")
    return {"name": name, "prefix": prefix, "keys": sorted(keys),
            "key_count": len(keys), "issues": issues}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(name, root=root) for name in names]
    full_key_owners = defaultdict(list)
    for row in rows:
        if row["prefix"]:
            for key in row["keys"]:
                full_key_owners[row["prefix"] + key].append(row["name"])
    collisions = {k: v for k, v in sorted(full_key_owners.items())
                  if len(set(v)) > 1}
    broken = [r["name"] for r in rows if r["issues"]]
    return {
        "registered": len(names),
        "isolated": len(rows) - len(broken),
        "broken": broken,
        "total_keys": sum(r["key_count"] for r in rows),
        "full_key_collisions": collisions,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — معزولة التخزين: "
              f"{report['isolated']} — مفاتيح كلية: "
              f"{report['total_keys']} — تصادمات: "
              f"{len(report['full_key_collisions'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and (report["broken"]
                              or report["full_key_collisions"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
