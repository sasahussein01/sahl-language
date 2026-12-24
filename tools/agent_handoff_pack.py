#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حزمة تسليم للوكيل التالي (موجة 42) — حالة الريبو من القرص.

بيجمع في تقرير واحد (نص أو JSON) اللي أي وكيل جديد محتاجه قبل
ما يشتغل: إصدار اللغة، عدد القوالب المسجلة وعلى القرص، برامج
الأمثلة بالمجلد، عدد الأدوات وملفات الاختبار والوثائق، وأحدث
وثائق موجات. كل الأرقام محسوبة من القرص وقت التشغيل، مش مكتوبة
يدوياً، فمفيش رقم قديم يضلل الوكيل. ما بيلمسش الشبكة ولا بيكتب.

الاستخدام:
    python3 tools/agent_handoff_pack.py [--json]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang import __version__  # noqa: E402
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

PROGRAM_DIR_RE = re.compile(r"^programs\d*$")
WAVE_DOC_RE = re.compile(r"^wave(\d+)-.*\.md$")


def _count_files(folder, suffix):
    if not os.path.isdir(folder):
        return 0
    return len([f for f in os.listdir(folder) if f.endswith(suffix)])


def build_pack(root=ROOT):
    templates_dir = os.path.join(root, "templates")
    on_disk = sorted(d for d in os.listdir(templates_dir)
                     if os.path.isdir(os.path.join(templates_dir, d))) \
        if os.path.isdir(templates_dir) else []
    programs_by_dir = {}
    examples = os.path.join(root, "examples")
    if os.path.isdir(examples):
        for name in sorted(os.listdir(examples)):
            if PROGRAM_DIR_RE.match(name):
                programs_by_dir[name] = _count_files(
                    os.path.join(examples, name), ".sahl")
    docs_dir = os.path.join(root, "docs")
    wave_docs = []
    if os.path.isdir(docs_dir):
        for fn in os.listdir(docs_dir):
            match = WAVE_DOC_RE.match(fn)
            if match:
                wave_docs.append((int(match.group(1)), fn))
    wave_docs.sort()
    tests_dir = os.path.join(root, "tests")
    return {
        "language_version": __version__,
        "templates_registered": len(TEMPLATES),
        "templates_on_disk": len(on_disk),
        "templates_missing_on_disk": [t for t in TEMPLATES
                                      if t not in on_disk],
        "templates_unregistered": [d for d in on_disk
                                   if d not in TEMPLATES],
        "programs_total": sum(programs_by_dir.values()),
        "programs_by_dir": programs_by_dir,
        "tools": _count_files(os.path.join(root, "tools"), ".py"),
        "test_files": len([f for f in os.listdir(tests_dir)
                           if f.startswith("test_")
                           and f.endswith(".py")])
        if os.path.isdir(tests_dir) else 0,
        "docs": _count_files(docs_dir, ".md"),
        "latest_wave_docs": [fn for _num, fn in wave_docs[-5:]],
        "entry_points": {
            "compiler": "python3 sahlc.py all <project> -o app.apk",
            "interpreter": "python3 sahl.py <file.sahl>",
            "new_project": "python3 sahlc.py new <name> --template <t>",
            "agent_guide": "AGENTS.md",
        },
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    pack = build_pack()
    if "--json" in argv:
        print(json.dumps(pack, ensure_ascii=False, indent=2))
    else:
        print(f"سهل {pack['language_version']} — قوالب: "
              f"{pack['templates_registered']} مسجلاً / "
              f"{pack['templates_on_disk']} على القرص — برامج أمثلة: "
              f"{pack['programs_total']} — أدوات: {pack['tools']} — "
              f"ملفات اختبار: {pack['test_files']} — وثائق: "
              f"{pack['docs']}")
        if pack["templates_missing_on_disk"]:
            print("  قوالب مسجلة ناقصة على القرص: "
                  + ", ".join(pack["templates_missing_on_disk"]))
        if pack["templates_unregistered"]:
            print("  مجلدات قوالب مش مسجلة: "
                  + ", ".join(pack["templates_unregistered"]))
        print("  أحدث وثائق موجات: "
              + ", ".join(pack["latest_wave_docs"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
