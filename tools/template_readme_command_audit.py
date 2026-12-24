#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق أوامر README القوالب (موجة Z).

README كل قالب لازم يذكر أمر إنشاء القالب نفسه
(--template <name>) ومسار APK باسمه (build/<name>.apk)
وعنوان حدود صريحة، وأي مسار src/... مذكور فيه موجود على
القرص فعلاً. غياب أمر أو مسار مذكور مفقود كسر.

الاستخدام:
    python3 tools/template_readme_command_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

PATH_RE = re.compile(r"`(src/[A-Za-z0-9_/.-]+)`")


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    path = os.path.join(folder, "README.md")
    text = open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""
    issues, notes = [], []
    if not text:
        issues.append("README.md مفقود أو فاضي")
    if f"--template {name}" not in text:
        issues.append(f"من غير أمر --template {name}")
    if f"build/{name}.apk" not in text:
        issues.append(f"من غير مسار build/{name}.apk")
    if "حدود صريحة" not in text:
        issues.append("من غير عنوان حدود صريحة")
    mentioned = sorted(set(PATH_RE.findall(text)))
    missing = [rel for rel in mentioned
               if not os.path.exists(os.path.join(folder, rel))]
    if missing:
        issues.append(f"مسارات مذكورة مفقودة: {missing}")
    return {"name": name, "mentioned_paths": mentioned,
            "missing_paths": missing,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "total_mentioned_paths": sum(len(r["mentioned_paths"])
                                     for r in rows),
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
              f"— مسارات مذكورة: {report['total_mentioned_paths']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
