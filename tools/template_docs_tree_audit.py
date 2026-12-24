#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق توثيق شجرة القوالب (موجة AC).

كل مسار `src/...` مذكور في توثيق القالب نفسه
(`docs/README.md` و`docs/architecture.md`) لازم يكون
موجوداً على القرص فعلاً — مسار موثق مفقود بيضلّل أي
وكيل يعدّل القالب، فهو كسر. الهيكل الأساسي (main وhome
وdetails وsettings وstate) موثق في القوالب الحديثة،
ونقص ذكره في قوالب قديمة ملاحظة تاريخية.

الاستخدام:
    python3 tools/template_docs_tree_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

PATH_RE = re.compile(r"`(src/[A-Za-z0-9_/.-]+)`")
CORE_PATHS = ("src/main.sahl", "src/screens/home.sahl",
              "src/screens/details.sahl", "src/screens/settings.sahl",
              "src/state.sahl")


def _read(path):
    return open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    issues, notes = [], []
    text = _read(os.path.join(folder, "docs", "README.md")) + "\n" + \
        _read(os.path.join(folder, "docs", "architecture.md"))
    mentioned = sorted(set(PATH_RE.findall(text)))
    # مسارات مجلدات بصيغة src/screens/ مش ملفات — تتفحص كمجلد
    missing = [rel for rel in mentioned
               if not os.path.exists(os.path.join(folder, rel))]
    if missing:
        issues.append(f"مسارات موثقة مفقودة: {missing}")
    undocumented = [rel for rel in CORE_PATHS if rel not in mentioned]
    if undocumented:
        notes.append(f"هيكل أساسي غير موثق تاريخياً: {undocumented}")
    return {"name": name, "mentioned_paths": mentioned,
            "missing_paths": missing,
            "full_tree": not undocumented,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "full_tree": sum(1 for r in rows if r["full_tree"]),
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
              f"— مسارات موثقة: {report['total_mentioned_paths']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
