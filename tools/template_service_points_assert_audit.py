#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تأكيدات نقاط خدمة القوالب (موجة AX).

منحنى نقاط الخدمة (معامل ومكافأة 10 ومكافأة 20) لازم اختبار المنطق يؤكد قيمه الفعلية عند 0 و10 بالضبط، وعند 20 لو أكدها، عشان تغيير المنحنى من غير تحديث الاختبار يبان. اختلاف كسر؛ قالب من غير منحنى حديث ملاحظة.

الاستخدام:
    python3 tools/template_service_points_assert_audit.py [--json] [--check]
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


CURVE_RE = re.compile(
    r"دالة (نقاط_\S+)\(عدد_مرات_متابعة\).*?نقاط = \S+ \* (\d+)"
    r".*?>= 10 \{ نقاط \+= (\d+).*?>= 20 \{ نقاط \+= (\d+)", re.S)


def audit_template(name, root=ROOT):
    issues, notes = [], []
    modern = _modern(name, root)
    service = _read(root, "templates", name, "src", "services", name + ".sahl")
    test = _read(root, "templates", name, "tests", "test_main.sahl")
    match = CURVE_RE.search(service)
    if not modern or not match:
        notes.append("قالب من غير منحنى نقاط حديث")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    func = match.group(1)
    mult, bonus10, bonus20 = (int(match.group(i)) for i in (2, 3, 4))
    expected = {0: 0, 10: 10 * mult + bonus10,
                20: 20 * mult + bonus10 + bonus20}
    for count, value in expected.items():
        asserted = re.search(
            rf"تأكد\({re.escape(func)}\({count}\) == (\d+)[,،]", test)
        if count in (0, 10) and not asserted:
            issues.append(f"تأكيد نقاط {count} غايب من اختبار المنطق")
        elif asserted and int(asserted.group(1)) != value:
            issues.append(f"تأكيد نقاط {count} مش {value} في اختبار المنطق")
    return {"name": name, "modern": modern, "curve": [mult, bonus10, bonus20],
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
