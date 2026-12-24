#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تدفق شاشات القوالب (موجة Q) — صفحات وتنقل واستيراد.

لكل قالب مسجل بيتحقق: شاشات home/details/settings موجودة،
وmain.sahl بيستوردها، وعدد الصفحات يساوي عناصر شريط التنقل،
وعناوين الصفحات هي نفسها عناوين التنقل بنفس الترتيب، ودوال
الشاشات الثلاث معرفة. صفحة من غير عنصر تنقل (أو العكس) كسر.
--check بيفشل لو فيه قالب مكسور.

الاستخدام:
    python3 tools/template_screen_flow_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

SCREENS = ("home", "details", "settings")
SCREEN_FUNCS = {"home": "شاشة_الرئيسية", "details": "شاشة_التفاصيل",
                "settings": "شاشة_الإعدادات"}
PAGE_RE = re.compile(r'(?m)^\s+صفحة\s+"([^"]+)"')
NAV_RE = re.compile(r'عنصر_تنقل\s+"([^"]+)"')
IMPORT_RE = re.compile(r'استورد\s+"screens/(\w+)\.sahl"')


def audit_template(name, root=ROOT):
    folder = os.path.join(root, "templates", name)
    issues = []
    main_path = os.path.join(folder, "src", "main.sahl")
    main_src = ""
    if os.path.isfile(main_path):
        main_src = open(main_path, encoding="utf-8").read()
    else:
        issues.append("src/main.sahl مفقود")
    imported = IMPORT_RE.findall(main_src)
    for screen in SCREENS:
        path = os.path.join(folder, "src", "screens", screen + ".sahl")
        if not os.path.isfile(path):
            issues.append(f"src/screens/{screen}.sahl مفقودة")
            continue
        src = open(path, encoding="utf-8").read()
        func = SCREEN_FUNCS[screen]
        pattern = (r"(?m)^دالة\s+شاشة_[^\s(]+\s*\(" if screen == "home"
                   else r"(?m)^دالة\s+" + re.escape(func) + r"\s*\(")
        if not re.search(pattern, src):
            issues.append(f"دالة {func} مش معرفة في {screen}.sahl")
        if screen not in imported:
            issues.append(f"main.sahl مش بيستورد screens/{screen}.sahl")
    pages = PAGE_RE.findall(main_src)
    nav = NAV_RE.findall(main_src)
    if len(pages) != len(nav):
        issues.append(f"صفحات {len(pages)} != عناصر تنقل {len(nav)}")
    elif pages != nav:
        issues.append(f"عناوين الصفحات {pages} != التنقل {nav}")
    if len(pages) < 3:
        issues.append(f"صفحات قليلة: {len(pages)} (المتوقع 3 على الأقل)")
    return {"name": name, "pages": pages, "nav": nav,
            "imported_screens": imported, "issues": issues}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(name, root=root) for name in names]
    broken = [r["name"] for r in rows if r["issues"]]
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "total_pages": sum(len(r["pages"]) for r in rows),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — تدفق سليم: "
              f"{report['consistent']} — مكسورة: "
              f"{len(report['broken'])} — صفحات كلية: "
              f"{report['total_pages']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
