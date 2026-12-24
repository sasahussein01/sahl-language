#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تناظر حد variant السقالة مع القالب (موجة AX).

وصف home في variant السقالة شايل جملة الحد الصريح بعد «محفوظة محلياً،»؛ نفس الجملة لازم تظهر حرفياً في README القالب وشاشته الرئيسية، عشان المشروع المتولد من variant والقالب الكامل يعلنوا نفس الحد. اختلاف كسر؛ variant من غير الصيغة ملاحظة.

الاستخدام:
    python3 tools/template_variant_limit_sync_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES, _VARIANTS  # noqa: E402


def _read(root, *parts):
    path = os.path.join(root, *parts)
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def _modern(name, root):
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    details = _read(root, "templates", name, "src", "screens", "details.sahl")
    return 'زر "ضيف العنصر"' in home and 'شريحة "نص الهدف"' in details


LIMIT_RE = re.compile(r'محفوظة محلياً، (مش تنفيذ فعلي من التطبيق[^"]*)\."')
README_LIMIT_RE = re.compile(r"ده دفتر تخطيط وحسابات محلي، (.+?)؛", re.S)


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    variant = _VARIANTS.get(name, {})
    match = LIMIT_RE.search(variant.get("home", ""))
    if not modern or not match:
        notes.append("قالب من غير حد variant حديث")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    limit = match.group(1)
    readme = _read(root, "templates", name, "README.md")
    readme_match = README_LIMIT_RE.search(readme)
    readme_limit = (readme_match.group(1).replace("\n", " ")
                    if readme_match else "")
    if readme_limit != limit:
        issues.append(f"حد README مختلف عن variant: {readme_limit!r}")
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    if limit not in home:
        issues.append("حد variant غايب من الشاشة الرئيسية")
    return {"name": name, "modern": modern, "limit": limit,
            "issues": issues, "notes": notes}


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
