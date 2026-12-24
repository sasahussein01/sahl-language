#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق استيرادات برامج الأمثلة (موجة T).

كل برنامج في examples/programs* اللي بيستورد ملفاً نسبياً
لازم الاستيراد يتحل لملف موجود فعلاً، والبرنامج يستخدم
دالة واحدة على الأقل معرفة في الملف المستورد (مش استيراد
زينة). البرامج من غير استيراد نسبي ملاحظة مش كسر.
الاستيرادات من مكتبة قياسية (استورد رياضيات) بره الفحص.

الاستخدام:
    python3 tools/example_program_import_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

IMPORT_RE = re.compile(r'(?m)^استورد\s+"([^"]+)"')
FUNC_RE = re.compile(r"(?m)^دالة\s+([^\s(]+)\s*\(")


def audit_program(path, root=ROOT):
    full = os.path.join(root, path)
    src = open(full, encoding="utf-8").read()
    issues = []
    imports = IMPORT_RE.findall(src)
    used = 0
    for rel in imports:
        target = os.path.normpath(os.path.join(os.path.dirname(full), rel))
        if not os.path.isfile(target):
            # استيرادات المكتبة القياسية بتتحل من جذر الريبو
            alt = os.path.normpath(os.path.join(root, rel))
            if os.path.isfile(alt):
                target = alt
        if not os.path.isfile(target):
            issues.append(f"استيراد مش موجود: {rel}")
            continue
        defined = FUNC_RE.findall(open(target, encoding="utf-8").read())
        body = IMPORT_RE.sub("", src)
        hits = [fn for fn in defined
                if re.search(re.escape(fn) + r"\s*\(", body)]
        if defined and not hits:
            issues.append(f"استيراد {rel} من غير استخدام أي دالة منه")
        used += len(hits)
    return {"path": path, "imports": imports, "used_functions": used,
            "issues": issues}


def build_report(root=ROOT, folders=None):
    examples = os.path.join(root, "examples")
    if folders is None:
        folders = sorted(
            d for d in os.listdir(examples)
            if d.startswith("programs")
            and os.path.isdir(os.path.join(examples, d)))
    rows = []
    for folder in folders:
        folder_path = os.path.join(examples, folder)
        for fn in sorted(os.listdir(folder_path)):
            if fn.endswith(".sahl"):
                rows.append(audit_program(
                    f"examples/{folder}/{fn}", root=root))
    broken = sorted(r["path"] for r in rows if r["issues"])
    return {
        "folders": len(folders),
        "programs": len(rows),
        "with_imports": len([r for r in rows if r["imports"]]),
        "broken": broken,
        "total_used_functions": sum(r["used_functions"] for r in rows),
        "programs_detail": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"مجلدات: {report['folders']} — برامج: {report['programs']} "
              f"— باستيراد نسبي: {report['with_imports']} — مكسورة: "
              f"{len(report['broken'])} — دوال مستخدمة من الاستيرادات: "
              f"{report['total_used_functions']}")
        for row in report["programs_detail"]:
            for issue in row["issues"]:
                print(f"  {row['path']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
