#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق الحدود الصريحة في القوالب (موجة T).

كل قالب لازم يعلن حدوده بصراحة في README وdocs/README:
قسم «حدود صريحة» وجملة نفي «مش ...» بتقول اللي القالب
مش بيعمله. وجملة الحد الأولى لازم تكون مميزة — تكرارها
حرفياً بين قالبين معناه نسخ مقنّع وبيتكسر. القوالب القديمة
اللي حدودها بصياغة مختلفة بتتبلغ كملاحظة مش كسر لو فيها
نفي صريح في README.

الاستخدام:
    python3 tools/template_honest_limit_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

LIMIT_RE = re.compile(r"(?:مش|مفيش)\s+[^؛.\n]{4,80}")


def _read(path):
    if os.path.isfile(path):
        return open(path, encoding="utf-8").read()
    return ""


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    readme = _read(os.path.join(folder, "README.md"))
    docs = _read(os.path.join(folder, "docs", "README.md"))
    issues = []
    notes = []
    if not readme:
        issues.append("README.md مفقود")
    limit_match = LIMIT_RE.search(readme)
    limit = limit_match.group(0).strip() if limit_match else ""
    if readme and not limit:
        issues.append("README من غير جملة حد صريحة «مش ...»")
    if "حدود صريحة" not in readme:
        notes.append("README من غير عنوان «حدود صريحة»")
    if docs and "حدود صريحة" not in docs:
        notes.append("docs/README من غير «حدود صريحة»")
    if not docs:
        notes.append("docs/README.md مفقود")
    return {"name": name, "limit": limit, "issues": issues,
            "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    owners = defaultdict(list)
    for row in rows:
        if row["limit"]:
            owners[row["limit"]].append(row["name"])
    duplicates = {lim: sorted(ts) for lim, ts in sorted(owners.items())
                  if len(ts) > 1}
    broken = sorted({r["name"] for r in rows if r["issues"]}
                    | {t for ts in duplicates.values() for t in ts})
    return {
        "registered": len(names),
        "with_limit": len([r for r in rows if r["limit"]]),
        "broken": broken,
        "duplicate_limits": duplicates,
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — بحد صريح: "
              f"{report['with_limit']} — مكسورة: {len(report['broken'])} "
              f"— حدود مكررة: {len(report['duplicate_limits'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
        for limit, ts in report["duplicate_limits"].items():
            print(f"  حد مكرر «{limit}»: {ts}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
