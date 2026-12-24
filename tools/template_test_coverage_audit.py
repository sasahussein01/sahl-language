#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تغطية اختبارات القوالب (موجة Q) — دوال خدمة متمرنة.

لكل قالب مسجل: دوال خدمة المجال (src/services/*.sahl عدا storage)
وكام واحدة منها مذكورة فعلاً في tests/test_main.sahl، وعدد
تأكيدات تأكد(...)، ووجود tests/smoke.sahl. القالب المكسور هو
اللي من غير test_main أو smoke أو تأكيدات، أو تغطيته أقل من
--min-coverage (افتراضياً صفر، يعني التغطية تقرير مش بوابة).
--check بيفشل لو فيه قالب مكسور.

الاستخدام:
    python3 tools/template_test_coverage_audit.py [--json] [--check]
        [--min-coverage 0.5]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

FUNC_RE = re.compile(r"(?m)^دالة\s+([^\s(]+)\s*\(")
ASSERT_RE = re.compile(r"(?<![\w])تأكد\s*\(")


def _read(path):
    if not os.path.isfile(path):
        return None
    return open(path, encoding="utf-8").read()


def audit_template(name, root=ROOT, min_coverage=0.0):
    folder = os.path.join(root, "templates", name)
    issues = []
    services_dir = os.path.join(folder, "src", "services")
    domain_files = []
    if os.path.isdir(services_dir):
        domain_files = sorted(
            f for f in os.listdir(services_dir)
            if f.endswith(".sahl") and f != "storage.sahl")
    functions = []
    for fn in domain_files:
        functions.extend(FUNC_RE.findall(
            _read(os.path.join(services_dir, fn)) or ""))
    if not domain_files:
        issues.append("مفيش خدمة مجال في src/services")
    test_src = _read(os.path.join(folder, "tests", "test_main.sahl"))
    if test_src is None:
        issues.append("tests/test_main.sahl مفقود")
        test_src = ""
    smoke_src = _read(os.path.join(folder, "tests", "smoke.sahl"))
    if smoke_src is None:
        issues.append("tests/smoke.sahl مفقود")
    asserts = len(ASSERT_RE.findall(test_src))
    if test_src and asserts == 0:
        issues.append("مفيش تأكيدات تأكد(...) في test_main.sahl")
    covered = [fn for fn in functions if fn in test_src]
    uncovered = [fn for fn in functions if fn not in test_src]
    coverage = round(len(covered) / len(functions), 3) if functions else 0.0
    if functions and coverage < min_coverage:
        issues.append(f"تغطية {coverage} < {min_coverage}: "
                      f"غير متمرنة {uncovered}")
    return {"name": name, "functions": len(functions),
            "covered": len(covered), "uncovered": uncovered,
            "coverage": coverage, "asserts": asserts,
            "has_smoke": smoke_src is not None, "issues": issues}


def build_report(root=ROOT, templates=None, min_coverage=0.0):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(name, root=root, min_coverage=min_coverage)
            for name in names]
    broken = [r["name"] for r in rows if r["issues"]]
    measured = [r for r in rows if r["functions"]]
    return {
        "registered": len(names),
        "complete": len(rows) - len(broken),
        "broken": broken,
        "min_coverage": min_coverage,
        "avg_coverage": round(
            sum(r["coverage"] for r in measured) / len(measured), 3)
        if measured else 0.0,
        "total_functions": sum(r["functions"] for r in rows),
        "total_covered": sum(r["covered"] for r in rows),
        "total_asserts": sum(r["asserts"] for r in rows),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    min_coverage = 0.0
    if "--min-coverage" in argv:
        min_coverage = float(argv[argv.index("--min-coverage") + 1])
    report = build_report(min_coverage=min_coverage)
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — كاملة الاختبارات: "
              f"{report['complete']} — مكسورة: {len(report['broken'])} "
              f"— متوسط تغطية: {report['avg_coverage']} — دوال "
              f"{report['total_covered']}/{report['total_functions']} "
              f"— تأكيدات: {report['total_asserts']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
