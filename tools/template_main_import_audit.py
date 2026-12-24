#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق استيرادات نقطة دخول القوالب (موجة AF).

القالب الحديث main.sahl بيستورد بالترتيب: الثيم، الحالة،
النموذج، التخزين، خدمة المجال، الترويسة، بطاقة النموذج،
ثم الشاشات الثلاث أخيراً — وكل مستورد موجود فعلاً على
القرص ومن غير تكرار. استيراد مفقود/مكسور كسر؛ القديم ملاحظة.

الاستخدام:
    python3 tools/template_main_import_audit.py [--json] [--check]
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
    return open(path, encoding="utf-8").read() \
        if os.path.isfile(path) else ""


IMPORT_RE = re.compile(r'استورد "([^"]+)"')


def audit_template(name, root=ROOT):
    main = _read(root, "templates", name, "src", "main.sahl")
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    modern = 'زر "ضيف العنصر"' in home
    imports = IMPORT_RE.findall(main)
    issues, notes = [], []
    if modern:
        if len(imports) < 10:
            issues.append(f"استيرادات {len(imports)} أقل من 10")
        if imports[:2] != ["themes/theme.sahl", "state.sahl"]:
            issues.append("أول استيرادين مش ثيم ثم حالة")
        if imports[-3:] != ["screens/home.sahl",
                            "screens/details.sahl",
                            "screens/settings.sahl"]:
            issues.append("الشاشات الثلاث مش آخر الاستيرادات")
        if f"services/{name}.sahl" not in imports:
            issues.append("خدمة المجال مش مستوردة في main")
        if "services/storage.sahl" not in imports:
            issues.append("خدمة التخزين مش مستوردة في main")
        if len(set(imports)) != len(imports):
            issues.append("استيراد مكرر في main")
        for rel in imports:
            if not os.path.isfile(os.path.join(
                    root, "templates", name, "src", rel)):
                issues.append(f"مستورد مش موجود على القرص: {rel}")
    else:
        notes.append("قالب قديم من غير زر ضيف العنصر الحديث")
    return {"name": name, "modern": modern, "imports": imports,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    report = {"registered": len(names),
              "consistent": len(rows) - len(broken),
              "broken": broken,
              "modern": sum(1 for r in rows if r["modern"]),
              "total_imports": sum(len(r["imports"]) for r in rows),
              "templates": rows}
    return report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— استيرادات: {report['total_imports']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
