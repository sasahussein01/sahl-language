#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""موجز وكيل لمشروع سهل — ملخص قراءة فقط قبل ما الوكيل يعدّل أي حاجة.

وكيل جديد على مشروع قائم بيحتاج يعرف بسرعة: الاسم والحزمة ونقطة
الدخول والصلاحيات، الشاشات والمكونات والخدمات والنماذج الموجودة،
الصفحات المعلنة في main، عدد الملفات والأسطر، والتحذيرات (مشروع
ملف واحد، مفيش اختبارات، Java/Kotlin مكتوب يدوياً خارج build/،
أسرار محتملة من غير طبع قيمتها). الأداة ما بتعدلش أي ملف.

الاستخدام:
    python3 tools/agent_brief.py <project-dir> [--json]
بيرجع 0 لو المشروع موجود، 2 لخطأ استخدام/مجلد مش موجود.
الأوامر المقترحة في الموجز للتشغيل اليدوي، الأداة نفسها ما بتشغلهاش.
"""
import json
import os
import re
import sys

EXCLUDED_DIRS = {"build", ".git", "__pycache__", ".toolchain", "dist",
                 "node_modules", ".gradle"}
AREAS = ("screens", "components", "services", "models", "themes")
PAGE_RE = re.compile(r'صفحة\s+"([^"]+)"')
APP_RE = re.compile(r'تطبيق\s+"([^"]+)"')
SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|password|passwd|secret|token)\s*[:=]\s*"
    r"[\"']([^\"'\s]{12,})[\"']")
PLACEHOLDER_HINTS = ("example", "your_", "your-", "placeholder", "xxxx",
                     "changeme", "test_", "demo")


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def build_brief(path):
    """يرجع dict موجز المشروع، أو {'error': ...} لو مش مجلد."""
    root = os.path.abspath(path)
    if not os.path.isdir(root):
        return {"error": f"«{path}» مش مجلد مشروع موجود"}
    manifest = {}
    manifest_path = os.path.join(root, "sahl.json")
    if os.path.isfile(manifest_path):
        try:
            parsed = json.loads(_read(manifest_path))
            if isinstance(parsed, dict):
                manifest = parsed
        except (ValueError, json.JSONDecodeError):
            manifest = {"_invalid_json": True}
    entry = manifest.get("entry", "src/main.sahl")
    entry_path = os.path.join(root, entry)
    main_text = _read(entry_path) if os.path.isfile(entry_path) else ""

    areas = {area: [] for area in AREAS}
    sahl_files = sahl_lines = total_files = 0
    handwritten_native, secret_hits, test_files = [], [], []
    for dirpath, dirs, filenames in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for fn in sorted(filenames):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root)
            total_files += 1
            if fn.endswith((".java", ".kt")):
                handwritten_native.append(rel)
            if rel.startswith("tests" + os.sep) and fn.endswith(".sahl"):
                test_files.append(rel)
            if not fn.endswith((".sahl", ".json", ".md", ".txt")):
                continue
            text = _read(full)
            if fn.endswith(".sahl"):
                sahl_files += 1
                sahl_lines += len(text.splitlines())
                parts = rel.split(os.sep)
                if len(parts) >= 3 and parts[0] == "src" \
                        and parts[1] in areas:
                    areas[parts[1]].append(rel)
            for match in SECRET_RE.finditer(text):
                if any(h in match.group(2).lower()
                       for h in PLACEHOLDER_HINTS):
                    continue
                secret_hits.append(rel)  # المسار بس، القيمة ما بتتطبعش

    warnings = []
    if not manifest:
        warnings.append("مفيش sahl.json صالح في جذر المشروع")
    if manifest.get("_invalid_json"):
        warnings.append("sahl.json موجود لكنه مش JSON صالح")
    if not os.path.isfile(entry_path):
        warnings.append(f"ملف الدخول «{entry}» مش موجود")
    if sahl_files < 5:
        warnings.append(
            f"المشروع فيه {sahl_files} ملف .sahl بس — المشروع "
            "الاحترافي بيتقسم شاشات/مكونات/خدمات/نماذج")
    if not test_files:
        warnings.append("مفيش اختبارات tests/*.sahl")
    if not os.path.isfile(os.path.join(root, "README.md")):
        warnings.append("مفيش README.md")
    if handwritten_native:
        warnings.append("Java/Kotlin خارج build/ (ممنوع يدوياً في سهل): " +
                        ", ".join(handwritten_native))
    if secret_hits:
        warnings.append("أسرار محتملة مكشوفة في: " +
                        ", ".join(sorted(set(secret_hits))) +
                        " (القيم مش مطبوعة؛ انقلها لبيئة/خزنة)")

    app_match = APP_RE.search(main_text)
    return {
        "path": root,
        "name": manifest.get("name", os.path.basename(root)),
        "name_ar": manifest.get("nameAr", ""),
        "app_title": app_match.group(1) if app_match else "",
        "package": manifest.get("package", ""),
        "version": manifest.get("version", ""),
        "entry": entry,
        "entry_exists": os.path.isfile(entry_path),
        "theme": manifest.get("theme", ""),
        "permissions": manifest.get("permissions", []),
        "pages": PAGE_RE.findall(main_text),
        "areas": {k: sorted(v) for k, v in areas.items()},
        "tests": sorted(test_files),
        "stats": {"total_files": total_files, "sahl_files": sahl_files,
                  "sahl_lines": sahl_lines},
        "warnings": warnings,
        "suggested_commands": [
            f"python3 sahlc.py doctor {path}",
            f"python3 sahlc.py check {path}",
            f"python3 sahlc.py test {path}",
            f"python3 tools/project_audit.py {path}",
            f"python3 sahlc.py build {path} -o app.apk",
        ],
    }


def render_markdown(brief):
    lines = [f"# موجز مشروع: {brief['name']}"
             + (f" ({brief['name_ar']})" if brief["name_ar"] else ""), ""]
    lines.append(f"- المسار: `{brief['path']}`")
    if brief["package"]:
        lines.append(f"- الحزمة: `{brief['package']}` — إصدار "
                     f"{brief['version'] or '?'}")
    lines.append(f"- الدخول: `{brief['entry']}`"
                 + ("" if brief["entry_exists"] else " (مش موجود!)"))
    if brief["theme"]:
        lines.append(f"- الثيم: {brief['theme']}")
    if brief["permissions"]:
        lines.append("- الصلاحيات: " + "، ".join(brief["permissions"]))
    if brief["pages"]:
        lines.append("- الصفحات: " + "، ".join(brief["pages"]))
    stats = brief["stats"]
    lines.append(f"- ملفات: {stats['total_files']} كلية، "
                 f"{stats['sahl_files']} سهل ({stats['sahl_lines']} سطر)")
    labels = {"screens": "الشاشات", "components": "المكونات",
              "services": "الخدمات", "models": "النماذج",
              "themes": "الثيمات"}
    for area, files in brief["areas"].items():
        if files:
            lines.append(f"- {labels[area]}: " +
                         "، ".join(f"`{f}`" for f in files))
    if brief["tests"]:
        lines.append("- الاختبارات: " +
                     "، ".join(f"`{t}`" for t in brief["tests"]))
    if brief["warnings"]:
        lines += ["", "## تحذيرات"] + [f"- {w}" for w in brief["warnings"]]
    lines += ["", "## أوامر مقترحة (يدوياً، الأداة ما شغلتهاش)"] + \
        [f"- `{c}`" for c in brief["suggested_commands"]]
    return "\n".join(lines)


def main(argv):
    args = [a for a in argv if a != "--json"]
    if len(args) != 1:
        print("استخدام: agent_brief.py <project-dir> [--json]")
        return 2
    brief = build_brief(args[0])
    if "error" in brief:
        print(brief["error"])
        return 2
    if "--json" in argv:
        print(json.dumps(brief, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(brief))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
