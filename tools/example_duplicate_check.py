#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص تكرار برامج الأمثلة (موجة 42) — ضد الحشو بنسخ مكررة.

بيطبّع مصدر كل برنامج في examples/programs* (يشيل التعليقات
والأسطر الفاضية والمسافات الطرفية) ويبصمه SHA-256، وبيبلغ أي
مجموعة برامج متطابقة المصدر بعد التطبيع. كمان بيبلغ أسماء ملفات
مكررة عبر المجلدات (نفس الاسم في مجلدين) عشان الوكيل ما يلخبطش.

الاستخدام:
    python3 tools/example_duplicate_check.py [--json] [--check]
--check بيرجع 1 لو فيه أي تكرار مصدر أو اسم.
"""
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROGRAM_DIR_RE = re.compile(r"^programs\d*$")


def normalize_source(text):
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            lines.append(stripped)
    return "\n".join(lines)


def discover(root=ROOT):
    found = []
    examples = os.path.join(root, "examples")
    if not os.path.isdir(examples):
        return found
    for name in sorted(os.listdir(examples)):
        if not PROGRAM_DIR_RE.match(name):
            continue
        folder = os.path.join(examples, name)
        for fn in sorted(os.listdir(folder)):
            if fn.endswith(".sahl"):
                found.append(os.path.join("examples", name, fn))
    return found


def build_report(root=ROOT):
    by_hash = defaultdict(list)
    by_name = defaultdict(list)
    paths = discover(root)
    for rel in paths:
        text = open(os.path.join(root, rel), encoding="utf-8").read()
        digest = hashlib.sha256(
            normalize_source(text).encode("utf-8")).hexdigest()
        by_hash[digest].append(rel)
        by_name[os.path.basename(rel)].append(rel)
    duplicate_sources = [sorted(v) for v in by_hash.values() if len(v) > 1]
    duplicate_names = [sorted(v) for v in by_name.values() if len(v) > 1]
    return {"total_programs": len(paths),
            "unique_sources": len(by_hash),
            "duplicate_sources": sorted(duplicate_sources),
            "duplicate_names": sorted(duplicate_names)}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"برامج أمثلة: {report['total_programs']} — مصادر فريدة: "
              f"{report['unique_sources']} — مجموعات مكررة: "
              f"{len(report['duplicate_sources'])} — أسماء مكررة: "
              f"{len(report['duplicate_names'])}")
        for group in report["duplicate_sources"]:
            print("  مصدر مكرر: " + ", ".join(group))
        for group in report["duplicate_names"]:
            print("  اسم مكرر: " + ", ".join(group))
    if "--check" in argv and (report["duplicate_sources"]
                              or report["duplicate_names"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
