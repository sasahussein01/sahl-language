#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عدّاد إحصائيات صادق لمستودع سهل (موجة 36).

قواعد الصدق (عشان الأرقام ما تتضخمش):
- بيستبعد نهائياً: .toolchain/ وbuild/ وdist/ و.git/ و__pycache__/
  وnode_modules/ و.gradle/ — في أي مستوى، بما فيه examples/*/build.
  يعني كود Java المولّد وملفات APK والأدوات المنزلة مش بتتحسب.
- بيعد بس ملفات نصية معروفة الامتداد؛ الثنائيات بتتعد كملفات
  «binary_skipped» من غير أسطر.
- بيفصل: أسطر كلية / غير فارغة، وبيقسم حسب المنطقة
  (المترجم sahl_lang+tools، الاختبارات، التوثيق، الأمثلة، المكتبة).
- بيطبع قائمة المجلدات المستبعدة اللي لقاها فعلاً، عشان القارئ
  يعرف إيه اللي ما اتحسبش.

الاستخدام:
    python3 tools/stats_counter.py [--root DIR] [--json]
بيرجع 0 دايماً لو الجذر موجود، 2 لو مش موجود.
"""
import json
import os
import sys

EXCLUDED_DIRS = {".toolchain", "build", "dist", ".git", "__pycache__",
                 "node_modules", ".gradle"}
TEXT_EXTENSIONS = {
    ".py": "python", ".sahl": "sahl", ".md": "markdown",
    ".json": "json", ".ebnf": "grammar", ".xml": "xml",
    ".txt": "text", ".yml": "yaml", ".yaml": "yaml",
    ".toml": "toml", ".sh": "shell", ".html": "html", ".css": "css",
    ".js": "javascript", ".properties": "properties",
}
AREAS = (
    ("compiler", ("sahl_lang", "tools")),
    ("tests", ("tests",)),
    ("docs", ("docs",)),
    ("examples", ("examples",)),
    ("stdlib", ("stdlib",)),
    ("other", ()),
)


def _area(rel):
    top = rel.split(os.sep)[0]
    for name, prefixes in AREAS:
        if top in prefixes:
            return name
    return "other"


def count_stats(root):
    """يرجع dict إحصائيات صادقة عن الشجرة تحت root."""
    root = os.path.abspath(root)
    by_ext, by_area = {}, {}
    excluded_found = []
    total_files = total_lines = total_nonblank = 0
    binary_skipped = 0
    for dirpath, dirs, files in os.walk(root):
        kept = []
        for d in sorted(dirs):
            if d in EXCLUDED_DIRS:
                excluded_found.append(
                    os.path.relpath(os.path.join(dirpath, d), root))
            else:
                kept.append(d)
        dirs[:] = kept
        for fn in sorted(files):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root)
            ext = os.path.splitext(fn)[1].lower()
            kind = TEXT_EXTENSIONS.get(ext)
            if kind is None:
                binary_skipped += 1
                continue
            try:
                with open(full, encoding="utf-8", errors="strict") as f:
                    lines = f.read().splitlines()
            except (OSError, UnicodeDecodeError):
                binary_skipped += 1
                continue
            nonblank = sum(1 for line in lines if line.strip())
            total_files += 1
            total_lines += len(lines)
            total_nonblank += nonblank
            for bucket, key in ((by_ext, kind), (by_area, _area(rel))):
                entry = bucket.setdefault(
                    key, {"files": 0, "lines": 0, "nonblank_lines": 0})
                entry["files"] += 1
                entry["lines"] += len(lines)
                entry["nonblank_lines"] += nonblank
    return {
        "root": root,
        "total_text_files": total_files,
        "total_lines": total_lines,
        "total_nonblank_lines": total_nonblank,
        "binary_or_unknown_skipped": binary_skipped,
        "by_kind": dict(sorted(by_ext.items())),
        "by_area": dict(sorted(by_area.items())),
        "excluded_dirs": sorted(EXCLUDED_DIRS),
        "excluded_found_count": len(excluded_found),
        "excluded_found_sample": excluded_found[:10],
        "honesty_note": (
            "الأرقام دي من غير .toolchain/build/dist والكود المولد "
            "والثنائيات؛ مش حجم المشروع على القرص."),
    }


def main(argv):
    root = os.path.join(os.path.dirname(__file__), "..")
    if "--root" in argv:
        idx = argv.index("--root")
        if idx + 1 >= len(argv):
            print("استخدام: stats_counter.py [--root DIR] [--json]")
            return 2
        root = argv[idx + 1]
    if not os.path.isdir(root):
        print(f"الجذر «{root}» مش موجود")
        return 2
    stats = count_stats(root)
    if "--json" in argv:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
        return 0
    print(f"إحصائيات صادقة: {stats['root']}")
    print(f"ملفات نصية: {stats['total_text_files']}، "
          f"أسطر: {stats['total_lines']} "
          f"(غير فارغة: {stats['total_nonblank_lines']})، "
          f"ثنائيات متخطاة: {stats['binary_or_unknown_skipped']}")
    print("حسب المنطقة:")
    for area, entry in stats["by_area"].items():
        print(f"  {area}: {entry['files']} ملف، {entry['lines']} سطر")
    print("حسب النوع:")
    for kind, entry in stats["by_kind"].items():
        print(f"  {kind}: {entry['files']} ملف، {entry['lines']} سطر")
    print(f"مجلدات مستبعدة لقيناها: {stats['excluded_found_count']} "
          f"({', '.join(stats['excluded_dirs'])})")
    print(stats["honesty_note"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
