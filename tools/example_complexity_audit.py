#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تعقيد برامج الأمثلة (موجة L) — حارس ضد الأمثلة النحيفة.

لكل برنامج في examples/programs* (programs وprograms<رقم>)
بيعد: أسطر الكود (من غير تعليقات وفراغات)، الدوال، الفروع
(لو/ولا)، الحلقات (كرر/طالما)، ونداءات اطبع. البرنامج
«النحيف» هو اللي كوده أقل من 30 حرفاً أو من غير اطبع — ده
حشو مش مثال (برامج سطرين كثيفة زي programs10 مش نحيفة).
--check بيفشل لو فيه نحيف، و--min-chars N بيرفع الحد.

الاستخدام:
    python3 tools/example_complexity_audit.py [--json] [--check]
                                              [--min-chars N]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROGRAM_DIR_RE = re.compile(r"^programs\d*$")
FUNC_RE = re.compile(r"(?m)^\s*دالة\s+")
BRANCH_RE = re.compile(r"(?<![\w])لو\s|(?<![\w])ولا(?![\w])")
LOOP_RE = re.compile(r"(?<![\w])(كرر|طالما)(?![\w])")
PRINT_RE = re.compile(r"(?<![\w])اطبع(?![\w])")


def analyze_source(src):
    code_lines = [ln for ln in src.splitlines()
                  if ln.strip() and not ln.strip().startswith("#")]
    return {
        "code_lines": len(code_lines),
        "code_chars": sum(len(ln.strip()) for ln in code_lines),
        "functions": len(FUNC_RE.findall(src)),
        "branches": len(BRANCH_RE.findall(src)),
        "loops": len(LOOP_RE.findall(src)),
        "prints": len(PRINT_RE.findall(src)),
    }


def discover(root=ROOT):
    found = []
    examples = os.path.join(root, "examples")
    if not os.path.isdir(examples):
        return found
    for name in sorted(os.listdir(examples)):
        if PROGRAM_DIR_RE.match(name):
            for path in sorted(glob.glob(
                    os.path.join(examples, name, "*.sahl"))):
                found.append(os.path.relpath(path, root))
    return found


def build_report(root=ROOT, min_chars=30):
    rows = []
    for rel in discover(root):
        src = open(os.path.join(root, rel), encoding="utf-8").read()
        row = {"path": rel, **analyze_source(src)}
        row["thin"] = row["code_chars"] < min_chars or row["prints"] == 0
        rows.append(row)
    thin = [r["path"] for r in rows if r["thin"]]
    total = len(rows)
    return {
        "total_programs": total,
        "min_chars": min_chars,
        "thin": thin,
        "thin_count": len(thin),
        "with_function": sum(1 for r in rows if r["functions"] > 0),
        "with_branch": sum(1 for r in rows if r["branches"] > 0),
        "with_loop": sum(1 for r in rows if r["loops"] > 0),
        "avg_code_lines": round(
            sum(r["code_lines"] for r in rows) / total, 1) if total else 0,
        "max_code_lines": max((r["code_lines"] for r in rows), default=0),
        "programs": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    min_chars = 30
    if "--min-chars" in argv:
        min_chars = int(argv[argv.index("--min-chars") + 1])
    report = build_report(min_chars=min_chars)
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"برامج: {report['total_programs']} — نحيفة: "
              f"{report['thin_count']} — بدالة: "
              f"{report['with_function']} — بفرع: "
              f"{report['with_branch']} — بحلقة: "
              f"{report['with_loop']} — متوسط أسطر كود: "
              f"{report['avg_code_lines']}")
        for path in report["thin"]:
            print(f"  نحيف: {path}")
    if "--check" in argv and report["thin"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
