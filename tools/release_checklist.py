#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مولّد قائمة إصدار (موجة 39) — ايه ناقص قبل ما تنشر APK/AAB.

بيفحص المشروع فحصاً ثابتاً ويولّد قائمة ماركداون بثلاثة أقسام:
- موانع (blockers): مانيفست ناقص/بايظ، حزمة أو إصدار بصيغة غلط،
  ملف دخول أو أيقونة مفقودين، مفتاح توقيع جوه المشروع، سر مكشوف
  محتمل، debuggable مفعّل في المانيفست.
- المفروض يتعمل (should): README، اختبارات، CHANGELOG، سياسة
  خصوصية لو فيه صلاحيات حساسة، علامات TODO، حجم الأصول، locales.
- يدوي (manual): تجربة على هاتف حقيقي، لقطات متجر، وصف متجر،
  توقيع بمفتاحك — حاجات الأداة ما تقدرش تثبتها وبتفضل فاضية
  بصراحة لحد ما تعملها بنفسك.
ما بيكتبش ملف إلا لو طلبت --output صراحة، ومش بيكتب فوق ملف موجود
إلا بـ--force. قيمة أي سر مش بتتطبع أبداً.

الاستخدام:
    python3 tools/release_checklist.py <project-dir> [--json]
        [--output FILE] [--force] [--strict]
بيرجع 0 لو مفيش موانع (ومع --strict: ولا بنود should مفتوحة)،
1 لو فيه، 2 لخطأ استخدام.
"""
import json
import os
import re
import sys

EXCLUDED_DIRS = {"build", ".git", "__pycache__", ".toolchain", "dist",
                 "node_modules", ".gradle"}
PACKAGE_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|password|passwd|secret|token)\s*[:=]\s*"
    r"[\"']([^\"'\s]{12,})[\"']")
PLACEHOLDER_HINTS = ("example", "your_", "your-", "placeholder", "xxxx",
                     "changeme", "test_", "demo")
TODO_RE = re.compile(r"\b(TODO|FIXME|XXX)\b")
SENSITIVE_PERMISSIONS = ("موقع", "كاميرا", "ميكروفون", "جهات", "رسائل",
                         "location", "camera", "microphone", "contacts")
TEXT_SUFFIXES = (".sahl", ".json", ".md", ".txt", ".xml", ".properties")
MANUAL_ITEMS = (
    "تجربة التثبيت والفتح على هاتف حقيقي (مش محاكي بس) وتسجيل النتيجة",
    "لقطات شاشة حقيقية من جوه التطبيق لصفحة المتجر",
    "وصف متجر واسم معروض نهائيين",
    "توقيع الإصدار بمفتاحك الخاص وحفظه بره المشروع مع نسخة احتياطية",
    "مراجعة صلاحيات التطبيق النهائية في APK المبني (مش المانيفست بس)",
)


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _walk(root):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for fn in sorted(files):
            yield os.path.join(dirpath, fn)


def build_checklist(path):
    root = os.path.abspath(path)
    items = []

    def add(section, text, done):
        items.append({"section": section, "text": text,
                      "status": "done" if done else "todo"})

    result = {"path": root, "ok": False, "items": items,
              "blockers": 0, "should_open": 0, "manual": len(MANUAL_ITEMS),
              "app": {}}
    if not os.path.isdir(root):
        add("blocker", f"مجلد المشروع موجود ({path})", False)
        result["blockers"] = 1
        return result

    manifest = {}
    manifest_ok = False
    manifest_path = os.path.join(root, "sahl.json")
    if os.path.isfile(manifest_path):
        try:
            data = json.loads(_read(manifest_path))
            if isinstance(data, dict):
                manifest, manifest_ok = data, True
        except ValueError:
            pass
    add("blocker", "sahl.json موجود وJSON صالح", manifest_ok)
    for field in ("name", "package", "entry", "version"):
        add("blocker", f"sahl.json فيه حقل «{field}»",
            bool(manifest.get(field)))
    package = str(manifest.get("package", ""))
    add("blocker", f"اسم الحزمة بصيغة com.example.app ({package or '؟'})",
        bool(PACKAGE_RE.match(package)))
    version = str(manifest.get("version", ""))
    add("blocker", f"الإصدار بصيغة semver X.Y.Z ({version or '؟'})",
        bool(SEMVER_RE.match(version)))
    entry = str(manifest.get("entry", ""))
    add("blocker", f"ملف الدخول موجود ({entry or '؟'})",
        bool(entry) and os.path.isfile(os.path.join(root, entry)))
    icon = str(manifest.get("icon", "") or "")
    add("blocker", f"أيقونة التطبيق موجودة ({icon or 'مش معلنة'})",
        bool(icon) and os.path.isfile(os.path.join(root, icon)))
    add("blocker", "debuggable مش مفعّل في المانيفست",
        not manifest.get("debuggable"))
    result["app"] = {"name": manifest.get("name"), "package": package,
                     "version": version}

    sahl_files = todo_markers = secrets = 0
    keystores, assets_bytes = [], 0
    for full in _walk(root):
        rel = os.path.relpath(full, root)
        if full.endswith((".keystore", ".jks")):
            keystores.append(rel)
        if rel.startswith("assets" + os.sep):
            try:
                assets_bytes += os.path.getsize(full)
            except OSError:
                pass
        if not full.endswith(TEXT_SUFFIXES):
            continue
        text = _read(full)
        if full.endswith(".sahl"):
            sahl_files += 1
        todo_markers += len(TODO_RE.findall(text))
        for match in SECRET_RE.finditer(text):
            if not any(h in match.group(2).lower()
                       for h in PLACEHOLDER_HINTS):
                secrets += 1
    add("blocker", "مفيش مفتاح توقيع (.keystore/.jks) جوه المشروع",
        not keystores)
    add("blocker", "مفيش أسرار مكشوفة محتملة في النصوص", secrets == 0)

    tests_dir = os.path.join(root, "tests")
    test_files = 0
    if os.path.isdir(tests_dir):
        test_files = sum(1 for _ in _walk(tests_dir))
    add("should", "README.md بيشرح المشروع وتشغيله",
        os.path.isfile(os.path.join(root, "README.md")))
    add("should", f"اختبارات موجودة (tests/ فيه {test_files} ملف)",
        test_files > 0)
    add("should", "CHANGELOG.md بيوثق الإصدار",
        os.path.isfile(os.path.join(root, "CHANGELOG.md")))
    add("should", f"مشروع متعدد الملفات ({sahl_files} ملف .sahl، الهدف 5+)",
        sahl_files >= 5)
    add("should", f"مفيش علامات TODO/FIXME مفتوحة ({todo_markers})",
        todo_markers == 0)
    permissions = manifest.get("permissions") or []
    if not isinstance(permissions, list):
        permissions = []
    sensitive = [p for p in permissions if isinstance(p, str)
                 and any(s in p.lower() for s in SENSITIVE_PERMISSIONS)]
    if sensitive:
        privacy = any(os.path.isfile(os.path.join(root, name)) for name in
                      ("PRIVACY.md", "docs/privacy.md", "privacy.md"))
        add("should",
            f"سياسة خصوصية لصلاحيات حساسة ({', '.join(sensitive)})",
            privacy)
    add("should",
        f"حجم الأصول معقول ({assets_bytes // 1024}KB، راجع الميت منها)",
        assets_bytes <= 20 * 1024 * 1024)
    if manifest.get("locales"):
        add("should", "locales معلنة وفيه default_locale",
            bool(manifest.get("default_locale")))

    for text in MANUAL_ITEMS:
        add("manual", text, False)
    result["blockers"] = sum(1 for i in items
                             if i["section"] == "blocker"
                             and i["status"] == "todo")
    result["should_open"] = sum(1 for i in items
                                if i["section"] == "should"
                                and i["status"] == "todo")
    result["ok"] = result["blockers"] == 0
    return result


def to_markdown(result):
    app = result.get("app") or {}
    title = app.get("name") or os.path.basename(result["path"])
    lines = [f"# قائمة إصدار — {title}",
             f"الحزمة: {app.get('package') or '؟'} — "
             f"الإصدار: {app.get('version') or '؟'}", ""]
    headings = {"blocker": "## موانع (لازم تخلص قبل النشر)",
                "should": "## المفروض يتعمل",
                "manual": "## يدوي (الأداة ما تقدرش تثبته)"}
    for section in ("blocker", "should", "manual"):
        lines.append(headings[section])
        for item in result["items"]:
            if item["section"] == section:
                box = "x" if item["status"] == "done" else " "
                lines.append(f"- [{box}] {item['text']}")
        lines.append("")
    lines.append(f"الموانع المفتوحة: {result['blockers']} — "
                 f"بنود should مفتوحة: {result['should_open']}")
    return "\n".join(lines) + "\n"


def main(argv):
    args, output = [], None
    i = 0
    while i < len(argv):
        if argv[i] == "--output" and i + 1 < len(argv):
            output = argv[i + 1]
            i += 2
        elif argv[i].startswith("--"):
            i += 1
        else:
            args.append(argv[i])
            i += 1
    if len(args) != 1:
        print(__doc__)
        return 2
    result = build_checklist(args[0])
    if output:
        if os.path.exists(output) and "--force" not in argv:
            print(f"«{output}» موجود أصلاً — استخدم --force للكتابة فوقه")
            return 2
        with open(output, "w", encoding="utf-8") as f:
            f.write(to_markdown(result))
        print(f"اتكتبت القائمة في {output}")
    elif "--json" in argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(to_markdown(result), end="")
    if not result["ok"]:
        return 1
    if "--strict" in argv and result["should_open"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
