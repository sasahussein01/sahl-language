#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق مشروع سهل (موجة 36) — فحص بنية/سلامة مشروع قبل البناء أو النشر.

بيفحص من غير ما يبني ولا يعدل أي ملف:
- وجود مجلد المشروع وملف sahl.json صالح (name/package/entry/version).
- صيغة اسم الحزمة ووجود ملف الدخول فعلاً.
- عدد ملفات .sahl خارج build/ (تحذير لو أقل من 5: مشروع ملف واحد).
- لا Java/Kotlin مكتوب يدوياً خارج build/ (قاعدة سهل: الكود سهل بس).
- أسرار مكشوفة محتملة (api_key/password/token = قيمة طويلة حرفية)،
  مع تجاهل القيم التوضيحية زي "example"/"YOUR_KEY"/فارغ.
- علامات TODO/FIXME، ملفات .sahl فارغة، ملفات كبيرة (>5MB) خارج build/.
- وجود README واختبارات (تحذير لو ناقصين، مش خطأ).
- إيموجي في ملفات .sahl (تحذير: الواجهة بأيقونات رسمية، مش إيموجي).

الاستخدام:
    python3 tools/project_audit.py <project-dir> [--json] [--strict]
بيرجع 0 لو مفيش أخطاء (ومع --strict: ولا تحذيرات)، 1 لو فيه، 2 لخطأ استخدام.
"""
import json
import os
import re
import sys

EXCLUDED_DIRS = {"build", ".git", "__pycache__", ".toolchain", "dist",
                 "node_modules", ".gradle"}
PACKAGE_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|password|passwd|secret|token)\s*[:=]\s*"
    r"[\"']([^\"'\s]{12,})[\"']")
PLACEHOLDER_HINTS = ("example", "your_", "your-", "placeholder", "xxxx",
                     "changeme", "test_", "demo")
TODO_RE = re.compile(r"\b(TODO|FIXME|XXX)\b")
EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF☀-➿]")
LARGE_FILE_BYTES = 5 * 1024 * 1024
TEXT_SUFFIXES = (".sahl", ".json", ".md", ".txt", ".xml", ".properties")


def _walk(root):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for fn in sorted(files):
            yield os.path.join(dirpath, fn)


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def audit_project(path):
    """يرجع dict: {path, ok, errors, warnings, stats, checks}."""
    errors, warnings = [], []
    stats = {"sahl_files": 0, "sahl_lines": 0, "total_files": 0,
             "todo_markers": 0, "large_files": 0, "handwritten_native": 0}
    checks = {}
    root = os.path.abspath(path)
    if not os.path.isdir(root):
        return {"path": root, "ok": False,
                "errors": [f"«{path}» مش مجلد مشروع موجود"],
                "warnings": [], "stats": stats, "checks": {"exists": False}}
    checks["exists"] = True

    # --- sahl.json ---
    manifest_path = os.path.join(root, "sahl.json")
    manifest = {}
    if not os.path.isfile(manifest_path):
        errors.append("ناقص sahl.json في جذر المشروع")
        checks["manifest"] = False
    else:
        try:
            manifest = json.loads(_read(manifest_path))
            if not isinstance(manifest, dict):
                raise ValueError("مش كائن JSON")
            checks["manifest"] = True
        except (ValueError, json.JSONDecodeError) as exc:
            errors.append(f"sahl.json مش JSON صالح: {exc}")
            checks["manifest"] = False
    for field in ("name", "package", "entry", "version"):
        if checks.get("manifest") and not manifest.get(field):
            errors.append(f"sahl.json ناقصه حقل «{field}»")
    package = manifest.get("package", "")
    if package and not PACKAGE_RE.match(str(package)):
        errors.append(f"اسم الحزمة «{package}» مش بصيغة com.example.app")
    checks["package_format"] = bool(package and PACKAGE_RE.match(str(package)))
    entry = manifest.get("entry", "")
    if entry:
        entry_ok = os.path.isfile(os.path.join(root, entry))
        checks["entry_exists"] = entry_ok
        if not entry_ok:
            errors.append(f"ملف الدخول «{entry}» مش موجود")
    permissions = manifest.get("permissions", [])
    if permissions is not None and not (
            isinstance(permissions, list)
            and all(isinstance(p, str) for p in permissions)):
        errors.append("permissions في sahl.json لازم قائمة نصوص")
    stats["permissions"] = len(permissions) if isinstance(
        permissions, list) else 0

    # --- ملفات المشروع ---
    has_readme = os.path.isfile(os.path.join(root, "README.md"))
    has_tests = os.path.isdir(os.path.join(root, "tests"))
    checks["readme"] = has_readme
    checks["tests_dir"] = has_tests
    if not has_readme:
        warnings.append("مفيش README.md — اشرح المشروع وطريقة تشغيله")
    if not has_tests:
        warnings.append("مفيش مجلد tests/ — ضيف اختبار دخان على الأقل")

    for full in _walk(root):
        rel = os.path.relpath(full, root)
        stats["total_files"] += 1
        try:
            size = os.path.getsize(full)
        except OSError:
            size = 0
        if size > LARGE_FILE_BYTES:
            stats["large_files"] += 1
            warnings.append(
                f"ملف كبير ({size // (1024 * 1024)}MB) خارج build/: {rel}")
        if full.endswith((".java", ".kt")):
            stats["handwritten_native"] += 1
            errors.append(
                f"كود Java/Kotlin خارج build/ (ممنوع يدوياً في سهل): {rel}")
        if not full.endswith(TEXT_SUFFIXES):
            continue
        text = _read(full)
        if full.endswith(".sahl"):
            stats["sahl_files"] += 1
            stats["sahl_lines"] += len(text.splitlines())
            if not text.strip():
                warnings.append(f"ملف سهل فارغ: {rel}")
            if EMOJI_RE.search(text):
                warnings.append(
                    f"إيموجي في {rel} — استخدم أيقونة رسمية بدلها")
        stats["todo_markers"] += len(TODO_RE.findall(text))
        for match in SECRET_RE.finditer(text):
            value = match.group(2).lower()
            if any(hint in value for hint in PLACEHOLDER_HINTS):
                continue
            errors.append(
                f"سر محتمل مكشوف في {rel}: {match.group(1)} "
                "(انقله لمتغير بيئة/خزنة، وغيّره لو اتنشر)")
    checks["no_handwritten_native"] = stats["handwritten_native"] == 0
    checks["no_secrets"] = not any("سر محتمل" in e for e in errors)
    if stats["sahl_files"] < 5:
        warnings.append(
            f"المشروع فيه {stats['sahl_files']} ملف .sahl بس — المشروع "
            "الاحترافي بيتقسم شاشات/مكونات/خدمات/نماذج (5+ ملفات)")
    checks["multi_file"] = stats["sahl_files"] >= 5
    if stats["todo_markers"]:
        warnings.append(
            f"فيه {stats['todo_markers']} علامة TODO/FIXME لسه مفتوحة")
    return {"path": root, "ok": not errors, "errors": errors,
            "warnings": warnings, "stats": stats, "checks": checks}


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    result = audit_project(args[0])
    if "--json" in argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"تدقيق مشروع: {result['path']}")
        print(f"ملفات سهل: {result['stats']['sahl_files']} "
              f"({result['stats']['sahl_lines']} سطر)، "
              f"إجمالي الملفات (بدون build): {result['stats']['total_files']}")
        for error in result["errors"]:
            print("  خطأ:", error)
        for warning in result["warnings"]:
            print("  تحذير:", warning)
        print("النتيجة:", "سليم" if result["ok"] and not result["warnings"]
              else "أخطاء لازم تتصلح" if not result["ok"]
              else "مفيش أخطاء، فيه تحذيرات")
    if not result["ok"]:
        return 1
    if "--strict" in argv and result["warnings"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
