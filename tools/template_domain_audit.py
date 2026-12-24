#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق مجالات القوالب (موجة H) — دوال خدمة مميزة لكل قالب.

بيفحص كل قالب مسجل: ملف خدمة المجال (غير storage)، عدد دواله،
وأي اسم دالة خدمة مكرر بين قالبين مختلفين (نسخ مقنّع)، ووجود
حدود صريحة في README. بيبلغ النقص والتكرار من غير تجميل.

الاستخدام:
    python3 tools/template_domain_audit.py [--json] [--check]
--check بيرجع 1 لو فيه قالب بلا خدمة مجال أو دوال مكررة عبر القوالب.
"""
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

FUNC_RE = re.compile(r"(?m)^دالة\s+([^\s(]+)\s*\(")


def build_report(root=ROOT, templates=None):
    names = list(templates) if templates is not None else list(TEMPLATES)
    rows = []
    owners = defaultdict(list)
    for name in names:
        folder = os.path.join(root, "templates", name)
        services_dir = os.path.join(folder, "src", "services")
        domain_files = []
        if os.path.isdir(services_dir):
            domain_files = sorted(
                f for f in os.listdir(services_dir)
                if f.endswith(".sahl") and f != "storage.sahl")
        functions = []
        for fn in domain_files:
            src = open(os.path.join(services_dir, fn),
                       encoding="utf-8").read()
            functions.extend(FUNC_RE.findall(src))
        for fn_name in functions:
            owners[fn_name].append(name)
        readme_path = os.path.join(folder, "README.md")
        readme = ""
        if os.path.isfile(readme_path):
            readme = open(readme_path, encoding="utf-8").read()
        rows.append({
            "name": name,
            "domain_services": domain_files,
            "functions": functions,
            "function_count": len(functions),
            "has_limits": "حدود صريحة" in readme,
        })
    duplicates = {fn: sorted(set(ts)) for fn, ts in owners.items()
                  if len(set(ts)) > 1}
    missing = [r["name"] for r in rows if not r["domain_services"]]
    no_limits = [r["name"] for r in rows if not r["has_limits"]]
    return {
        "registered": len(names),
        "with_domain_service": len(names) - len(missing),
        "missing_domain_service": missing,
        "without_limits": no_limits,
        "duplicate_functions": duplicates,
        "total_domain_functions": sum(r["function_count"] for r in rows),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — بخدمة مجال: "
              f"{report['with_domain_service']} — دوال مجال: "
              f"{report['total_domain_functions']} — دوال مكررة عبر "
              f"القوالب: {len(report['duplicate_functions'])}")
        for name in report["missing_domain_service"]:
            print(f"  {name}: مفيش خدمة مجال")
        for fn, ts in sorted(report["duplicate_functions"].items()):
            print(f"  دالة مكررة {fn}: {', '.join(ts)}")
    if "--check" in argv and (report["missing_domain_service"]
                              or report["duplicate_functions"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
