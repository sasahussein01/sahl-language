#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بحث في أمثلة سهل — دور على برنامج مثال بكلمة عربي أو إنجليزي.

بيبحث في examples/programs*/*.sahl (وكل ملفات .sahl تحت examples/
لو --all) في: اسم الملف، أول تعليق عنواني، ونص الكود. النتيجة
لكل مثال: المسار، العنوان من أول تعليق، عدد الأسطر، وأمر التشغيل.
البحث من غير حساسية لحالة الحروف، وكل كلمات الاستعلام لازم تظهر
(AND) في مكان ما من الملف. ما بيعدلش ولا بيشغل حاجة.

الاستخدام:
    python3 tools/example_search.py <كلمات...> [--all] [--limit N] [--json]
بيرجع 0 لو فيه نتائج، 1 لو مفيش، 2 لخطأ استخدام.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROGRAM_DIR_RE = re.compile(r"^programs\d*$")


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _title(text):
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip()
        if stripped:
            break
    return ""


def candidate_paths(root=ROOT, include_all=False):
    """مسارات الأمثلة المرشحة نسبية لـroot، مرتبة."""
    examples_dir = os.path.join(root, "examples")
    if not os.path.isdir(examples_dir):
        return []
    if include_all:
        found = []
        for dirpath, dirs, filenames in os.walk(examples_dir):
            dirs[:] = sorted(d for d in dirs
                             if d not in ("build", "__pycache__"))
            for fn in sorted(filenames):
                if fn.endswith(".sahl"):
                    found.append(os.path.relpath(
                        os.path.join(dirpath, fn), root))
        return sorted(found)
    found = []
    for name in sorted(os.listdir(examples_dir)):
        if PROGRAM_DIR_RE.match(name):
            for path in sorted(glob.glob(
                    os.path.join(examples_dir, name, "*.sahl"))):
                found.append(os.path.relpath(path, root))
    return found


def search_examples(query, root=ROOT, include_all=False, limit=20):
    """يرجع قائمة نتائج: كل كلمات الاستعلام موجودة في الملف."""
    words = [w.lower() for w in query.split() if w.strip()]
    if not words:
        return []
    results = []
    for rel in candidate_paths(root, include_all):
        text = _read(os.path.join(root, rel))
        haystack = (rel + "\n" + text).lower()
        if not all(word in haystack for word in words):
            continue
        title = _title(text)
        score = sum(3 for w in words if w in rel.lower()) + \
            sum(2 for w in words if w in title.lower())
        results.append({
            "path": rel,
            "title": title,
            "lines": len(text.splitlines()),
            "score": score,
            "run_command": f"python3 sahlc.py run {rel}",
        })
    results.sort(key=lambda r: (-r["score"], r["path"]))
    return results[:limit] if limit > 0 else results


def main(argv):
    include_all, limit, words = False, 20, []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--all":
            include_all = True
            i += 1
        elif arg == "--json":
            i += 1
        elif arg == "--limit":
            if i + 1 >= len(argv):
                print("--limit محتاج رقم")
                return 2
            try:
                limit = int(argv[i + 1])
            except ValueError:
                print("--limit لازم رقم")
                return 2
            i += 2
        elif arg.startswith("--"):
            print(f"خيار مش معروف: {arg}")
            return 2
        else:
            words.append(arg)
            i += 1
    if not words:
        print("استخدام: example_search.py <كلمات...> [--all] "
              "[--limit N] [--json]")
        return 2
    results = search_examples(" ".join(words), include_all=include_all,
                              limit=limit)
    if "--json" in argv:
        print(json.dumps({"query": " ".join(words), "total": len(results),
                          "results": results},
                         ensure_ascii=False, indent=2))
    elif not results:
        print(f"مفيش أمثلة فيها: {' '.join(words)}")
    else:
        for r in results:
            print(f"- {r['path']} — {r['title']} ({r['lines']} سطر)")
            print(f"    {r['run_command']}")
        print(f"الإجمالي: {len(results)} مثال")
    return 0 if results else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
