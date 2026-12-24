#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق صلاحيات القوالب (موجة L) — اتساق ثلاثي المصادر.

صلاحيات كل قالب معلنة في ثلاثة أماكن لازم تتفق: sahl.json
وconfig/app.json وسطور `صلاحية "..."` في src/main.sahl.
الأداة بتقارن المجموعات الثلاث وبتبلغ أي اختلاف بالاسم،
وبتجمع توزيع الصلاحيات على القوالب كلها (أي صلاحية نادرة
أو زايدة عن اللزوم تبان). --check بيفشل عند أي اختلاف.

الاستخدام:
    python3 tools/template_permission_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

PERM_RE = re.compile(r'صلاحية\s+"([^"]+)"')


def _json_permissions(path):
    if not os.path.isfile(path):
        return None
    return sorted(json.load(open(path, encoding="utf-8"))
                  .get("permissions", []))


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    issues = []
    manifest = _json_permissions(os.path.join(folder, "sahl.json"))
    config = _json_permissions(os.path.join(folder, "config", "app.json"))
    main_path = os.path.join(folder, "src", "main.sahl")
    declared = None
    if os.path.isfile(main_path):
        declared = sorted(set(PERM_RE.findall(
            open(main_path, encoding="utf-8").read())))
    for label, value in (("sahl.json", manifest),
                         ("config/app.json", config),
                         ("src/main.sahl", declared)):
        if value is None:
            issues.append(f"{label} مفقود")
    if not issues and not (manifest == config == declared):
        issues.append(f"اختلاف صلاحيات: sahl.json={manifest} "
                      f"config={config} main={declared}")
    return {"name": name, "permissions": manifest or [],
            "issues": issues}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(name, root=root) for name in names]
    distribution = Counter()
    for row in rows:
        distribution.update(row["permissions"])
    broken = [r["name"] for r in rows if r["issues"]]
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "permission_distribution": dict(sorted(distribution.items())),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — صلاحيات متسقة: "
              f"{report['consistent']} — مكسورة: "
              f"{len(report['broken'])} — توزيع: "
              f"{report['permission_distribution']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
