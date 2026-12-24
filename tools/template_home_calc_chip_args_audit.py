#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق وسائط شريحة حساب الرئيسية (موجة AU).

شريحة الحساب الأولى في الرئيسية الحديثة (أيقونة star) لازم تنده أول دالة خدمة بنفس وسائط أول تأكيد في اختبار المنطق، عشان الرقم المعروض هو الرقم المتختبر. غياب النمط الثنائي الوسائط في قالب قديم ملاحظة، واختلاف الدالة أو الوسائط كسر.

الاستخدام:
    python3 tools/template_home_calc_chip_args_audit.py [--json] [--check]
"""
import glob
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


CHIP_RE = re.compile(
    r'شريحة "[^"]+" ايقونة "star" \{\s*حدث\([^,]+, "[^"]*: " \+ '
    r'نص\((\w+)\((\d+)[،,]\s*(\d+)\)\)')
TEST_RE = re.compile(r"تأكد\((\w+)\((\d+)[،,]\s*(\d+)\) ==")


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    if not modern:
        notes.append("قالب مش حديث")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    service = _read(root, "templates", name, "src", "services", name + ".sahl")
    test = _read(root, "templates", name, "tests", "test_main.sahl")
    chip, first = CHIP_RE.search(home), TEST_RE.search(test)
    funcs = re.findall(r"(?m)^دالة\s+(\S+)\(", service)
    if not chip or not first or not funcs:
        notes.append("من غير نمط شريحة حساب ثنائية الوسائط")
        return {"name": name, "modern": modern, "issues": issues, "notes": notes}
    if chip.group(1) != funcs[0]:
        issues.append(f"شريحة الحساب بتنده {chip.group(1)} مش أول دالة {funcs[0]}")
    if chip.groups() != first.groups():
        issues.append(f"وسائط الشريحة {chip.groups()} != أول تأكيد {first.groups()}")
    return {"name": name, "modern": modern, "chip_call": list(chip.groups()),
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
    raise SystemExit(main())
