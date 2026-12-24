#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تأكيد لون ثيم اختبارات القوالب (موجة BA).

اختبار منطق القالب الحديث لازم يؤكد إن لون_الأساسي يساوي accent في design/tokens.json حرفياً، عشان تغيير لون الثيم من غير التوكنز (أو العكس) يتكشف في الاختبار. غياب التأكيد أو اختلاف اللون كسر؛ قالب قديم ملاحظة.

الاستخدام:
    python3 tools/template_test_theme_assert_audit.py [--json] [--check]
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


ASSERT_RE = re.compile(r'لون_الأساسي == "(#[0-9A-Fa-f]{6})"')


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    if not modern:
        notes.append("قالب قديم من غير تأكيد ثيم حديث")
        return {"name": name, "modern": False, "issues": issues,
                "notes": notes}
    test = _read(root, "templates", name, "tests", "test_main.sahl")
    match = ASSERT_RE.search(test)
    tokens_path = os.path.join(root, "templates", name, "design",
                               "tokens.json")
    accent = None
    if os.path.isfile(tokens_path):
        try:
            accent = json.load(open(tokens_path, encoding="utf-8")).get(
                "color", {}).get("accent")
        except ValueError:
            accent = None
    if not match:
        issues.append("تأكيد لون_الأساسي غايب من اختبار المنطق")
    elif accent and match.group(1).upper() != accent.upper():
        issues.append(f"لون التأكيد {match.group(1)} != accent {accent}")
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
