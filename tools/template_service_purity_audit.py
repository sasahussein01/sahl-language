#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق نقاء خدمات القوالب (موجة Q) — منطق نقي بلا واجهة.

خدمة المجال في كل قالب (src/services/*.sahl عدا storage) لازم
تكون حسابات نقية: مفيش عناصر واجهة (بطاقة/زر/صفحة/تنبيه/
اهتز) ولا تخزين مباشر (احفظ/اقرا) ولا شبكة (اجلب_رابط) —
دول مكانهم الشاشات وخدمة التخزين. كمان أسماء دوال الخدمات
مش مكررة بين قالبين، عشان الاستيراد المشترك ما يتصادمش.
--check بيفشل لو فيه خدمة غير نقية أو اسم مكرر.

الاستخدام:
    python3 tools/template_service_purity_audit.py [--json] [--check]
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
FORBIDDEN = ("بطاقة", "زر", "صفحة", "تنبيه", "اهتز", "احفظ", "اقرا",
             "اجلب_رابط", "حقل_ادخال", "نص_عرض", "شريط_تنقل")
FORBIDDEN_RE = {word: re.compile(r"(?<![\w])" + re.escape(word)
                                 + r"(?![\w])")
                for word in FORBIDDEN}


def audit_template(name, root=ROOT):
    services_dir = os.path.join(root, "templates", name, "src",
                                "services")
    domain_files = []
    if os.path.isdir(services_dir):
        domain_files = sorted(
            f for f in os.listdir(services_dir)
            if f.endswith(".sahl") and f != "storage.sahl")
    issues = []
    functions = []
    if not domain_files:
        issues.append("مفيش خدمة مجال في src/services")
    else:
        src = "\n".join(
            open(os.path.join(services_dir, fn), encoding="utf-8").read()
            for fn in domain_files)
        functions = FUNC_RE.findall(src)
        # التعليقات مش كود: شيلها قبل فحص الكلمات المحظورة
        code = "\n".join(ln for ln in src.splitlines()
                         if not ln.strip().startswith("#"))
        code = re.sub(r'"[^"]*"', '""', code)
        for word, pattern in FORBIDDEN_RE.items():
            if pattern.search(code):
                issues.append(f"خدمة غير نقية: فيها «{word}»")
        if not functions:
            issues.append("مفيش دوال خدمة معرفة")
    return {"name": name, "functions": functions,
            "function_count": len(functions), "issues": issues}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(name, root=root) for name in names]
    owners = defaultdict(list)
    for row in rows:
        for fn in row["functions"]:
            owners[fn].append(row["name"])
    duplicates = {fn: sorted(set(ts)) for fn, ts in sorted(owners.items())
                  if len(set(ts)) > 1}
    broken = sorted({r["name"] for r in rows if r["issues"]}
                    | {t for ts in duplicates.values() for t in ts})
    return {
        "registered": len(names),
        "pure": len(rows) - len([r for r in rows if r["issues"]]),
        "broken": broken,
        "total_functions": sum(r["function_count"] for r in rows),
        "duplicate_functions": duplicates,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — خدمات نقية: "
              f"{report['pure']} — مكسورة: {len(report['broken'])} "
              f"— دوال خدمة: {report['total_functions']} — أسماء "
              f"مكررة: {len(report['duplicate_functions'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
        for fn, ts in report["duplicate_functions"].items():
            print(f"  دالة مكررة {fn}: {ts}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
