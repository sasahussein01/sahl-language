#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مشغّل أمثلة سهل (موجة 36) — يشغل برامج examples/programs* بالمفسر.

- الاكتشاف: examples/programs/*.sahl وprograms2..programs9 (أي مجلد
  اسمه programs أو programs<رقم>)، مرتبة أبجدياً.
- كل برنامج بيشتغل في عملية منفصلة بمهلة، وSAHL_FILES_DIR مؤقت
  عشان الأمثلة ما تلوثش ملفات حقيقية.
- النتيجة لكل برنامج: الاسم، كود الخروج، أول سطر إخراج، المدة.
  الفشل بيطبع آخر سطور الخطأ — مفيش إخفاء.

الاستخدام:
    python3 tools/example_runner.py [--list] [--only SUBSTR]
                                    [--limit N] [--timeout SEC] [--json]
بيرجع 0 لو كل اللي اشتغل نجح، 1 لو أي برنامج فشل، 2 لخطأ استخدام.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROGRAM_DIR_RE = re.compile(r"^programs\d*$")


def discover_examples(root=ROOT):
    """مسارات برامج الأمثلة مرتبة، نسبية لـroot."""
    found = []
    examples_dir = os.path.join(root, "examples")
    if not os.path.isdir(examples_dir):
        return found
    for name in sorted(os.listdir(examples_dir)):
        if not PROGRAM_DIR_RE.match(name):
            continue
        for path in sorted(glob.glob(
                os.path.join(examples_dir, name, "*.sahl"))):
            found.append(os.path.relpath(path, root))
    return found


def run_one(rel_path, root=ROOT, timeout=20):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-examples-"))
    start = time.monotonic()
    try:
        result = subprocess.run(
            [sys.executable, os.path.join(root, "sahl.py"),
             os.path.join(root, rel_path)],
            capture_output=True, text=True, timeout=timeout, env=env)
        output = (result.stdout or "").strip().splitlines()
        error_tail = (result.stderr or "").strip().splitlines()[-3:]
        return {"path": rel_path, "ok": result.returncode == 0,
                "returncode": result.returncode,
                "first_line": output[0] if output else "",
                "output_lines": len(output),
                "error_tail": error_tail,
                "seconds": round(time.monotonic() - start, 3)}
    except subprocess.TimeoutExpired:
        return {"path": rel_path, "ok": False, "returncode": None,
                "first_line": "", "output_lines": 0,
                "error_tail": [f"مهلة {timeout} ثانية خلصت"],
                "seconds": round(time.monotonic() - start, 3)}


def run_examples(root=ROOT, only="", limit=0, timeout=20):
    paths = [p for p in discover_examples(root) if only in p]
    if limit > 0:
        paths = paths[:limit]
    results = [run_one(p, root=root, timeout=timeout) for p in paths]
    return {"total": len(results),
            "passed": sum(1 for r in results if r["ok"]),
            "failed": [r["path"] for r in results if not r["ok"]],
            "results": results}


def main(argv):
    only, limit, timeout = "", 0, 20
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("--only", "--limit", "--timeout"):
            if i + 1 >= len(argv):
                print(f"{arg} محتاج قيمة")
                return 2
            value = argv[i + 1]
            i += 2
            if arg == "--only":
                only = value
            elif arg == "--limit":
                limit = int(value)
            else:
                timeout = int(value)
        elif arg in ("--list", "--json"):
            i += 1
        else:
            print(f"خيار مش معروف: {arg}")
            return 2
    if "--list" in argv:
        paths = [p for p in discover_examples() if only in p]
        if limit > 0:
            paths = paths[:limit]
        for path in paths:
            print(path)
        print(f"الإجمالي: {len(paths)} برنامج مثال")
        return 0
    report = run_examples(only=only, limit=limit, timeout=timeout)
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for r in report["results"]:
            mark = "ناجح" if r["ok"] else "فاشل"
            print(f"[{mark}] {r['path']} — {r['first_line'][:60]}")
            for line in r["error_tail"]:
                if not r["ok"]:
                    print("       ", line)
        print(f"النتيجة: {report['passed']}/{report['total']} نجح")
    return 0 if not report["failed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
