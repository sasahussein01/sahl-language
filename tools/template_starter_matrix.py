#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مصفوفة بدايات القوالب (موجة H) — مقارنة سريعة قبل ما تختار.

لكل قالب مسجل: عدد الملفات، صفحات main، دوال خدمة المجال،
وجود اختبار منطق ودخان وأيقونة، والعنوان العربي من sahl.json.
الناتج نص أو JSON أو جدول ماركداون جاهز يتحط في توثيق.

الاستخدام:
    python3 tools/template_starter_matrix.py [--json] [--markdown]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

FUNC_RE = re.compile(r"(?m)^دالة\s+([^\s(]+)\s*\(")
PAGE_RE = re.compile(r'(?m)^\s+صفحة\s+"')


def build_matrix(root=ROOT, templates=None):
    names = list(templates) if templates is not None else list(TEMPLATES)
    rows = []
    for name in names:
        folder = os.path.join(root, "templates", name)
        files = []
        for dirpath, _dirs, filenames in os.walk(folder):
            for fn in filenames:
                files.append(os.path.relpath(
                    os.path.join(dirpath, fn), folder))
        manifest = {}
        manifest_path = os.path.join(folder, "sahl.json")
        if os.path.isfile(manifest_path):
            try:
                manifest = json.load(open(manifest_path,
                                          encoding="utf-8"))
            except (OSError, ValueError):
                manifest = {}
        main_src = ""
        main_path = os.path.join(folder, "src", "main.sahl")
        if os.path.isfile(main_path):
            main_src = open(main_path, encoding="utf-8").read()
        services_dir = os.path.join(folder, "src", "services")
        domain_funcs = 0
        if os.path.isdir(services_dir):
            for fn in os.listdir(services_dir):
                if fn.endswith(".sahl") and fn != "storage.sahl":
                    src = open(os.path.join(services_dir, fn),
                               encoding="utf-8").read()
                    domain_funcs += len(FUNC_RE.findall(src))
        rows.append({
            "name": name,
            "title_ar": manifest.get("nameAr", ""),
            "files": len(files),
            "pages": len(PAGE_RE.findall(main_src)),
            "domain_functions": domain_funcs,
            "has_logic_test": "tests/test_main.sahl" in files,
            "has_smoke_test": "tests/smoke.sahl" in files,
            "has_icon": "assets/icon.svg" in files,
            "permissions": manifest.get("permissions", []),
        })
    return {
        "registered": len(names),
        "full_tree_30": sum(1 for r in rows if r["files"] >= 30),
        "with_both_tests": sum(1 for r in rows
                               if r["has_logic_test"]
                               and r["has_smoke_test"]),
        "templates": rows,
    }


def render_markdown(matrix):
    lines = ["| القالب | التطبيق | ملفات | صفحات | دوال مجال |",
             "|---|---|---|---|---|"]
    for row in matrix["templates"]:
        lines.append(f"| `{row['name']}` | {row['title_ar']} | "
                     f"{row['files']} | {row['pages']} | "
                     f"{row['domain_functions']} |")
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    matrix = build_matrix()
    if "--json" in argv:
        print(json.dumps(matrix, ensure_ascii=False, indent=2))
    elif "--markdown" in argv:
        print(render_markdown(matrix))
    else:
        print(f"قوالب مسجلة: {matrix['registered']} — شجرة كاملة "
              f"(30+ ملف): {matrix['full_tree_30']} — باختبارين: "
              f"{matrix['with_both_tests']}")
        for row in matrix["templates"]:
            print(f"  {row['name']} ({row['title_ar']}): "
                  f"{row['files']} ملف، {row['pages']} صفحات، "
                  f"{row['domain_functions']} دالة مجال")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
