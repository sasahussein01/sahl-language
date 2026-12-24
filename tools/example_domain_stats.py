#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إحصاء برامج أمثلة سهل بالمجال (موجة 41).

بيعد برامج examples/programs* كلها، وبيصنفها بمجلدها وبأول
كلمة مجال في اسم الملف (sports/cinema/delivery/jobs/browser...)
وبيحسب أسطر كل مجموعة. أرقام صادقة من القرص بس.

الاستخدام:
    python3 tools/example_domain_stats.py [--json]
"""
import json
import os
import re
import sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROGRAM_DIR_RE = re.compile(r"^programs\d*$")
DOMAIN_RE = re.compile(r"^\d+-(.+?)(?:-|$)")


def build_stats(root=ROOT):
    examples = os.path.join(root, "examples")
    by_dir, by_domain = {}, Counter()
    total, total_lines = 0, 0
    for entry in sorted(os.listdir(examples)):
        folder = os.path.join(examples, entry)
        if not PROGRAM_DIR_RE.match(entry) or not os.path.isdir(folder):
            continue
        files = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        lines = 0
        for fn in files:
            text = open(os.path.join(folder, fn), encoding="utf-8").read()
            lines += len(text.splitlines())
            match = DOMAIN_RE.match(fn)
            if match:
                by_domain[match.group(1)] += 1
        by_dir[entry] = {"programs": len(files), "lines": lines}
        total += len(files)
        total_lines += lines
    return {"total_programs": total, "total_lines": total_lines,
            "by_dir": by_dir,
            "by_domain": dict(sorted(by_domain.items(),
                                     key=lambda kv: -kv[1]))}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    stats = build_stats()
    if "--json" in argv:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print(f"برامج: {stats['total_programs']} — أسطر: "
              f"{stats['total_lines']}")
        for name, row in stats["by_dir"].items():
            print(f"  {name}: {row['programs']} برنامج، "
                  f"{row['lines']} سطر")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
