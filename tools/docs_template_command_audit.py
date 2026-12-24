#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق أوامر القوالب والأمثلة في التوثيق (موجة W).

كل أمر `--template <name>` مذكور في docs/*.md لازم يكون
قالباً مسجلاً فعلاً في السقالة، وكل مسار برنامج أمثلة
`examples/programs*/<file>.sahl` مذكور في التوثيق لازم
يكون ملفاً موجوداً على القرص. أمر قالب وهمي أو مسار
مكسور في دليل بيضلّل أي وكيل يقرأه، فبيكسّر --check.

الاستخدام:
    python3 tools/docs_template_command_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

TEMPLATE_CMD_RE = re.compile(r"--template\s+([a-z][a-z0-9_-]*)")
PROGRAM_PATH_RE = re.compile(
    r"examples/programs[a-zA-Z0-9_-]*/[A-Za-z0-9_.-]+\.sahl")


def build_report(root=ROOT, templates=None, docs_dir="docs"):
    registered = set(templates) if templates is not None else set(TEMPLATES)
    folder = os.path.join(root, docs_dir)
    docs = sorted(f for f in os.listdir(folder)
                  if f.endswith(".md")) if os.path.isdir(folder) else []
    template_commands, program_paths = [], []
    broken = []
    for fn in docs:
        text = open(os.path.join(folder, fn), encoding="utf-8").read()
        for name in TEMPLATE_CMD_RE.findall(text):
            ok = name in registered
            template_commands.append(
                {"doc": fn, "template": name, "ok": ok})
            if not ok:
                broken.append(f"{fn}: قالب غير مسجل «{name}»")
        for path in PROGRAM_PATH_RE.findall(text):
            ok = os.path.isfile(os.path.join(root, path))
            program_paths.append({"doc": fn, "path": path, "ok": ok})
            if not ok:
                broken.append(f"{fn}: مسار برنامج مفقود «{path}»")
    return {
        "docs": len(docs),
        "registered_templates": len(registered),
        "template_commands": template_commands,
        "template_command_count": len(template_commands),
        "distinct_templates_mentioned": len(
            {c["template"] for c in template_commands}),
        "program_paths": program_paths,
        "program_path_count": len(program_paths),
        "broken": sorted(broken),
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"وثائق: {report['docs']} — أوامر قوالب: "
              f"{report['template_command_count']} "
              f"({report['distinct_templates_mentioned']} قالباً مميزاً) "
              f"— مسارات برامج: {report['program_path_count']} "
              f"— مكسورة: {len(report['broken'])}")
        for issue in report["broken"]:
            print(f"  {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
