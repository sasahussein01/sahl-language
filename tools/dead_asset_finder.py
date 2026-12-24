#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كاشف الأصول الميتة (موجة 39) — صور/خطوط/لوتي محدش بيستخدمها.

بيجمع ملفات مجلد الأصول (من sahl.json: assets، أو assets/ افتراضياً،
زائد أيقونة icon لو بره المجلد) ويدور على مرجع لكل أصل في نصوص
المشروع (.sahl/.json/.md/.xml/.txt/.properties بره build/): بالمسار
الكامل، أو المسار من غير assets/ (زي "images/hero.jpg" في صورة())،
أو اسم الملف بس. وبيكشف النسخ المكررة بالبصمة SHA-256 وحجم الهدر.
ما بيحذفش أي حاجة أبداً — القرار والمسح بإيدك بعد المراجعة، لأن
اسم أصل ممكن يتبني ديناميكياً بدمج نصوص ومش هيبان هنا (بيتعلّم
«محتمل ديناميكي» لو جذع الاسم ظاهر في الكود).

الاستخدام:
    python3 tools/dead_asset_finder.py <project-dir> [--json] [--strict]
بيرجع 0 عادة، ومع --strict بيرجع 1 لو فيه أصول غير مستخدمة،
و2 لخطأ استخدام.
"""
import hashlib
import json
import os
import sys

EXCLUDED_DIRS = {"build", ".git", "__pycache__", ".toolchain", "dist",
                 "node_modules", ".gradle"}
TEXT_SUFFIXES = (".sahl", ".json", ".md", ".xml", ".txt", ".properties")
SKIP_NAMES = {"readme.md", ".gitkeep", ".ds_store", "ofl.txt",
              "license", "license.txt", "licence.txt"}  # تراخيص مش أصول ميتة
LARGE_BYTES = 500 * 1024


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


def _manifest(root):
    try:
        data = json.loads(_read(os.path.join(root, "sahl.json")))
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def _asset_files(root, manifest):
    assets_dir = manifest.get("assets") or "assets"
    if not isinstance(assets_dir, str):
        assets_dir = "assets"
    found = []
    base = os.path.join(root, assets_dir)
    if os.path.isdir(base):
        for full in _walk(base):
            if os.path.basename(full).lower() not in SKIP_NAMES:
                found.append(os.path.relpath(full, root))
    icon = manifest.get("icon")
    if isinstance(icon, str) and icon:
        icon_rel = os.path.normpath(icon)
        if (icon_rel not in found
                and os.path.isfile(os.path.join(root, icon_rel))):
            found.append(icon_rel)
    return sorted(found), assets_dir


def _sha256(path):
    digest = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                digest.update(chunk)
    except OSError:
        return ""
    return digest.hexdigest()


def find_dead_assets(path):
    root = os.path.abspath(path)
    result = {"path": root, "ok": False, "assets_dir": "assets",
              "used": [], "unused": [], "maybe_dynamic": [],
              "duplicates": [], "total_bytes": 0, "unused_bytes": 0,
              "duplicate_bytes": 0, "wasted_bytes": 0, "errors": []}
    if not os.path.isdir(root):
        result["errors"].append(f"«{path}» مش مجلد مشروع موجود")
        return result
    manifest = _manifest(root)
    assets, assets_dir = _asset_files(root, manifest)
    result["assets_dir"] = assets_dir
    asset_set = set(assets)

    corpus_parts = []
    for full in _walk(root):
        rel = os.path.relpath(full, root)
        if rel in asset_set or not full.endswith(TEXT_SUFFIXES):
            continue
        if rel == "sahl.json":
            # المانيفست بيعرّف مجلد الأصول والأيقونة بس؛ أي ذكر تاني
            # فيه (زي قائمة أصول) مرجع حقيقي، فبيتحسب عادي ما عدا
            # تعريف المجلد نفسه مش اسم ملف أصل أصلاً.
            pass
        corpus_parts.append(_read(full))
    corpus = "\n".join(corpus_parts)

    by_hash = {}
    for rel in assets:
        full = os.path.join(root, rel)
        try:
            size = os.path.getsize(full)
        except OSError:
            size = 0
        result["total_bytes"] += size
        digest = _sha256(full)
        if digest and size:
            by_hash.setdefault(digest, []).append(rel)
        name = os.path.basename(rel)
        stem = os.path.splitext(name)[0]
        without_assets = rel
        prefix = assets_dir.rstrip("/") + "/"
        if rel.startswith(prefix):
            without_assets = rel[len(prefix):]
        referenced = (rel in corpus or without_assets in corpus
                      or name in corpus)
        entry = {"path": rel, "bytes": size,
                 "large": size > LARGE_BYTES}
        if referenced:
            result["used"].append(entry)
        else:
            result["unused"].append(entry)
            result["unused_bytes"] += size
            if stem and len(stem) >= 3 and stem in corpus:
                result["maybe_dynamic"].append(rel)
    for digest, group in sorted(by_hash.items()):
        if len(group) > 1:
            size = os.path.getsize(os.path.join(root, group[0]))
            extra = size * (len(group) - 1)
            result["duplicate_bytes"] += extra
            result["duplicates"].append(
                {"sha256": digest[:16], "files": group,
                 "bytes_each": size, "extra_bytes": extra})
    result["wasted_bytes"] = (result["unused_bytes"]
                              + result["duplicate_bytes"])
    result["ok"] = True
    return result


def _kb(n):
    return f"{n / 1024:.1f}KB"


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    result = find_dead_assets(args[0])
    if "--json" in argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"أصول مشروع: {result['path']} ({result['assets_dir']}/)")
        print(f"مستخدم: {len(result['used'])}، غير مستخدم: "
              f"{len(result['unused'])} ({_kb(result['unused_bytes'])})، "
              f"إجمالي: {_kb(result['total_bytes'])}")
        for entry in result["unused"]:
            mark = " [كبير]" if entry["large"] else ""
            dyn = (" [محتمل ديناميكي: راجع قبل الحذف]"
                   if entry["path"] in result["maybe_dynamic"] else "")
            print(f"  ميت؟ {entry['path']} ({_kb(entry['bytes'])}){mark}{dyn}")
        for dup in result["duplicates"]:
            print(f"  مكرر x{len(dup['files'])}: "
                  + ", ".join(dup["files"])
                  + f" (هدر {_kb(dup['extra_bytes'])})")
        for error in result["errors"]:
            print("  خطأ:", error)
        print("ملحوظة: الأداة ما بتحذفش؛ راجع «محتمل ديناميكي» يدوياً.")
    if result["errors"]:
        return 1
    if "--strict" in argv and result["unused"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
