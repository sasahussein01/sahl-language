#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تسمية برامج الأمثلة (موجة Q) — ترقيم وتكرار أسماء.

بيفحص كل مجلدات examples/programs* (المرقمة ومجلدات الموجات
programs-wave*): البرامج المرقمة NN- لازم تكون متسلسلة من 01
من غير فجوات ولا تكرار رقم، وأسماء الملفات (stem) مش مكررة
بين مجلدين. البرامج غير المرقمة بتتعدّ كملاحظة مش كسر،
وغياب README في مجلد ملاحظة برضه. --check بيفشل لو فيه
فجوة ترقيم أو اسم مكرر.

الاستخدام:
    python3 tools/example_program_naming_audit.py [--json] [--check]
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROGRAM_DIR_RE = re.compile(r"^programs(\d+|-wave\w+)?$")
NUMBERED_RE = re.compile(r"^(\d+)-(.+)\.sahl$")


def discover_dirs(root=ROOT):
    examples = os.path.join(root, "examples")
    if not os.path.isdir(examples):
        return []
    return [name for name in sorted(os.listdir(examples))
            if PROGRAM_DIR_RE.match(name)
            and os.path.isdir(os.path.join(examples, name))]


def build_report(root=ROOT):
    dirs = []
    stems = defaultdict(list)
    gaps = {}
    duplicate_numbers = {}
    total = 0
    unnumbered = 0
    missing_readme = []
    for name in discover_dirs(root):
        folder = os.path.join(root, "examples", name)
        files = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        total += len(files)
        numbers = []
        for fn in files:
            stems[fn[:-5]].append(f"examples/{name}/{fn}")
            match = NUMBERED_RE.match(fn)
            if match:
                numbers.append(int(match.group(1)))
            else:
                unnumbered += 1
        if numbers:
            expected = list(range(1, max(numbers) + 1))
            missing = [n for n in expected if n not in numbers]
            if missing:
                gaps[name] = missing
            dup = [n for n, count in Counter(numbers).items()
                   if count > 1]
            if dup:
                duplicate_numbers[name] = sorted(dup)
        if not os.path.isfile(os.path.join(folder, "README.md")):
            missing_readme.append(name)
        dirs.append({"name": name, "programs": len(files),
                     "numbered": len(numbers),
                     "max_number": max(numbers) if numbers else 0})
    duplicate_stems = {stem: paths for stem, paths in sorted(stems.items())
                       if len(paths) > 1}
    broken = sorted(set(gaps) | set(duplicate_numbers)
                    | {p.split("/")[1] for paths in duplicate_stems.values()
                       for p in paths})
    return {
        "dirs": dirs,
        "total_programs": total,
        "unnumbered": unnumbered,
        "gaps": gaps,
        "duplicate_numbers": duplicate_numbers,
        "duplicate_stems": duplicate_stems,
        "missing_readme": missing_readme,
        "broken": broken,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"مجلدات برامج: {len(report['dirs'])} — برامج: "
              f"{report['total_programs']} — غير مرقمة: "
              f"{report['unnumbered']} — فجوات: {report['gaps']} — "
              f"أسماء مكررة: {len(report['duplicate_stems'])} — "
              f"من غير README: {report['missing_readme']}")
        for stem, paths in report["duplicate_stems"].items():
            print(f"  مكرر {stem}: {paths}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
