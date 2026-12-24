#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كتالوج أمثلة سهل (موجة 38) — عدّ صادق لمجموعات البرامج.

بيعد كل مجموعة examples/programs* وبرامجها، ولكل برنامج:
العنوان من أول تعليق، عدد الأسطر، وهل فيه دالة معرّفة.
المشاكل بتتبلغ بالاسم من غير تجميل: ملف فاضي، برنامج من غير
عنوان تعليقي، اسم مكرر جوه نفس المجموعة، أو مجموعة من غير
README. الأداة قراءة بس: ما بتشغلش ولا بتعدل حاجة (التشغيل
شغل tools/example_runner.py).

الاستخدام:
    python3 tools/example_catalog.py [--only programs12] [--json]
                                     [--check]
--check بيرجع 1 لو فيه مشاكل (مجموعة من غير README مش خطأ
في --check، بتتبلغ كتحذير بس). بيرجع 2 لخطأ استخدام.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROGRAM_DIR_RE = re.compile(r"^programs\d*$")
FUNC_RE = re.compile(r"(?m)^دالة\s")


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


def describe_group(group_dir, root=ROOT):
    """وصف مجموعة برامج واحدة: برامجها ومشاكلها وتحذيراتها."""
    name = os.path.basename(group_dir)
    programs = []
    problems = []
    seen = {}
    for path in sorted(glob.glob(os.path.join(group_dir, "*.sahl"))):
        fn = os.path.basename(path)
        text = _read(path)
        title = _title(text)
        rel = os.path.relpath(path, root)
        if not text.strip():
            problems.append(f"{rel}: ملف فاضي")
        if not title:
            problems.append(f"{rel}: مفيش عنوان تعليقي في أول الملف")
        stem = re.sub(r"^\d+-", "", fn[:-5])
        if stem in seen:
            problems.append(f"{rel}: اسم مكرر مع {seen[stem]}")
        seen[stem] = rel
        programs.append({
            "path": rel, "title": title,
            "lines": len(text.splitlines()),
            "has_function": bool(FUNC_RE.search(text)),
            "run": f"python3 sahlc.py run {rel}",
        })
    warnings = []
    if not os.path.isfile(os.path.join(group_dir, "README.md")):
        warnings.append(f"{name}: مفيش README للمجموعة")
    return {"group": name, "count": len(programs),
            "lines": sum(p["lines"] for p in programs),
            "with_function": sum(1 for p in programs
                                 if p["has_function"]),
            "programs": programs, "problems": problems,
            "warnings": warnings}


def build_catalog(root=ROOT, only=None):
    """كتالوج كل مجموعات programs* (أو مجموعة واحدة بـonly)."""
    examples_dir = os.path.join(root, "examples")
    groups = []
    if os.path.isdir(examples_dir):
        for name in sorted(os.listdir(examples_dir)):
            if not PROGRAM_DIR_RE.match(name):
                continue
            if only and name != only:
                continue
            groups.append(describe_group(
                os.path.join(examples_dir, name), root=root))
    return {
        "groups": groups,
        "group_count": len(groups),
        "total_programs": sum(g["count"] for g in groups),
        "total_lines": sum(g["lines"] for g in groups),
        "problems": [p for g in groups for p in g["problems"]],
        "warnings": [w for g in groups for w in g["warnings"]],
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    check = "--check" in argv
    only = None
    if "--only" in argv:
        idx = argv.index("--only")
        if idx + 1 >= len(argv):
            print("استخدام: --only programs12", file=sys.stderr)
            return 2
        only = argv[idx + 1]
    catalog = build_catalog(only=only)
    if only and catalog["group_count"] == 0:
        print(f"مجموعة مش موجودة: {only}", file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps(catalog, ensure_ascii=False, indent=2))
    else:
        for g in catalog["groups"]:
            print(f"{g['group']}: {g['count']} برنامج، "
                  f"{g['lines']} سطر، {g['with_function']} بدالة")
            if only:
                for p in g["programs"]:
                    print(f"  {p['path']} — {p['title']}")
        for problem in catalog["problems"]:
            print("مشكلة: " + problem)
        for warning in catalog["warnings"]:
            print("تحذير: " + warning)
        print(f"الإجمالي: {catalog['total_programs']} برنامج في "
              f"{catalog['group_count']} مجموعة")
    if check and catalog["problems"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
