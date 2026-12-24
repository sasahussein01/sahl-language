#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تغطية قوالب سهل (موجة 41) — أي قالب ناقصه إيه بالاسم.

بيفحص كل قالب مسجل: وجود المجلد، ملفات المجال الثلاثة
(model/service/card)، صفحات main، اختبارات منطق ودخان،
وحدود صريحة في README. بيبلغ النقص من غير تجميل.

الاستخدام:
    python3 tools/template_coverage.py [--json] [--check]
--check بيرجع 1 لو أي قالب ناقص حاجة من الأساسيات.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402


def _files(folder, sub):
    path = os.path.join(folder, sub)
    if not os.path.isdir(path):
        return []
    return sorted(f for f in os.listdir(path) if f.endswith(".sahl"))


def build_coverage(root=ROOT):
    rows = []
    for name in TEMPLATES:
        folder = os.path.join(root, "templates", name)
        exists = os.path.isdir(folder)
        row = {"name": name, "exists": exists, "missing": []}
        if not exists:
            row["missing"].append("templates/" + name)
            rows.append(row)
            continue
        models = _files(folder, "src/models")
        services = [f for f in _files(folder, "src/services")
                    if f != "storage.sahl"]
        cards = [f for f in _files(folder, "src/components")
                 if f != "header.sahl"]
        row["models"] = models
        row["domain_services"] = services
        row["cards"] = cards
        if not models:
            row["missing"].append("src/models/*.sahl")
        if not services:
            row["missing"].append("src/services/<domain>.sahl")
        if not cards:
            row["missing"].append("src/components/<card>.sahl")
        for rel in ("tests/test_main.sahl", "tests/smoke.sahl",
                    "src/state.sahl", "assets/icon.svg"):
            if not os.path.isfile(os.path.join(folder, rel)):
                row["missing"].append(rel)
        main_path = os.path.join(folder, "src", "main.sahl")
        main_src = ""
        if os.path.isfile(main_path):
            main_src = open(main_path, encoding="utf-8").read()
        row["pages"] = len(re.findall(r'(?m)^\s+صفحة\s+"', main_src))
        if row["pages"] != 3:
            row["missing"].append(f"pages={row['pages']} (expected 3)")
        readme_path = os.path.join(folder, "README.md")
        readme = ""
        if os.path.isfile(readme_path):
            readme = open(readme_path, encoding="utf-8").read()
        row["has_limits"] = "حدود صريحة" in readme
        if not row["has_limits"]:
            row["missing"].append("README حدود صريحة")
        rows.append(row)
    incomplete = [r["name"] for r in rows if r["missing"]]
    return {"registered": len(TEMPLATES), "complete": len(rows) - len(incomplete),
            "incomplete": incomplete, "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_coverage()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب مسجلة: {report['registered']} — كاملة: "
              f"{report['complete']} — ناقصة: {len(report['incomplete'])}")
        for row in report["templates"]:
            if row["missing"]:
                print(f"  {row['name']}: ناقص {', '.join(row['missing'])}")
    if "--check" in argv and report["incomplete"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
