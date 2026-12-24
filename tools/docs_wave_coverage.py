#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تغطية وثائق الموجات (موجة L) — أي وثيقة يتيمة بلا فهرس؟

بيجرد docs/*.md كلها، وبيصنفها: وثائق موجات (wave*/stdlib-wave*/
lang-wave*/guide-wave*) وأدلة (guide-*) وباقي. وبيفحص إن كل
وثيقة مذكورة بالاسم في فهرس الأدلة docs/guides-index.md أو
في وثيقة أخرى على الأقل — الوثيقة اللي محدش بيشاور عليها
يتيمة وغالباً منسية. --check بيفشل لو فيه يتيمة.

الاستخدام:
    python3 tools/docs_wave_coverage.py [--json] [--check]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WAVE_RE = re.compile(r"^(wave|stdlib-wave|lang-wave|guide-wave|"
                     r"coverage.*wave|review.*wave|release.*wave|"
                     r"native-wave|media-wave|ui-wave|libs-wave|"
                     r"math-tools-wave|security-wave|perf-fuzz-wave|"
                     r"templates-examples-wave|tools-wave)")
GUIDE_RE = re.compile(r"^guide-")


def classify(name):
    if WAVE_RE.match(name):
        return "wave"
    if GUIDE_RE.match(name):
        return "guide"
    return "other"


def build_report(root=ROOT):
    docs_dir = os.path.join(root, "docs")
    names = sorted(os.path.basename(p)
                   for p in glob.glob(os.path.join(docs_dir, "*.md")))
    texts = {}
    for name in names:
        texts[name] = open(os.path.join(docs_dir, name),
                           encoding="utf-8").read()
    index_text = texts.get("guides-index.md", "")
    rows = []
    for name in names:
        mentioned_in = [other for other in names
                        if other != name and name in texts[other]]
        rows.append({
            "name": name,
            "kind": classify(name),
            "lines": texts[name].count("\n") + 1,
            "in_guides_index": name in index_text,
            "mentioned_by": len(mentioned_in),
            "orphan": name != "guides-index.md" and not mentioned_in,
        })
    orphans = [r["name"] for r in rows if r["orphan"]]
    by_kind = {}
    for row in rows:
        by_kind[row["kind"]] = by_kind.get(row["kind"], 0) + 1
    return {
        "total_docs": len(rows),
        "by_kind": by_kind,
        "in_guides_index": sum(1 for r in rows if r["in_guides_index"]),
        "orphans": orphans,
        "orphan_count": len(orphans),
        "total_lines": sum(r["lines"] for r in rows),
        "docs": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"وثائق: {report['total_docs']} — بأنواع: "
              f"{report['by_kind']} — في الفهرس: "
              f"{report['in_guides_index']} — يتيمة: "
              f"{report['orphan_count']}")
        for name in report["orphans"]:
            print(f"  يتيمة: {name}")
    if "--check" in argv and report["orphans"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
