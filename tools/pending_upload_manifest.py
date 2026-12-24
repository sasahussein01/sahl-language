#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مانيفست رفع معلّق لسهل (موجة 41).

لما رفع GitHub يقف (حد معدل أو شبكة)، الأداة دي بتسجل
الملفات المطلوب رفعها ببصمة SHA-256 وحجمها في JSON، عشان
إعادة المحاولة تبقى من قائمة دقيقة مش من الذاكرة. الأداة
نفسها ما بترفعش حاجة ولا بتلمس الشبكة.

الاستخدام:
    python3 tools/pending_upload_manifest.py PATH [PATH...] [-o OUT.json]
    python3 tools/pending_upload_manifest.py templates/sports examples/programs15
من غير -o بيطبع JSON. بيرجع 2 لو مسار مش موجود.
"""
import hashlib
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SKIP_DIRS = {"__pycache__", ".toolchain", "build", "dist"}


def _entry(root, path):
    data = open(path, "rb").read()
    return {"path": os.path.relpath(path, root),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def build_manifest(paths, root=ROOT):
    files = []
    for raw in paths:
        path = raw if os.path.isabs(raw) else os.path.join(root, raw)
        if not os.path.exists(path):
            raise FileNotFoundError(raw)
        if os.path.isfile(path):
            files.append(_entry(root, path))
            continue
        for dirpath, dirs, filenames in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for fn in sorted(filenames):
                files.append(_entry(root, os.path.join(dirpath, fn)))
    files.sort(key=lambda e: e["path"])
    return {"repo": "sasahussein01/sahl-language",
            "files": files, "file_count": len(files),
            "total_bytes": sum(e["bytes"] for e in files)}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out = None
    if "-o" in argv:
        idx = argv.index("-o")
        out = argv[idx + 1]
        argv = argv[:idx] + argv[idx + 2:]
    if not argv:
        print("الاستخدام: pending_upload_manifest.py PATH... [-o OUT]",
              file=sys.stderr)
        return 2
    try:
        manifest = build_manifest(argv)
    except FileNotFoundError as exc:
        print(f"مسار مش موجود: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(manifest, ensure_ascii=False, indent=2)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"اتكتب {manifest['file_count']} ملف "
              f"({manifest['total_bytes']} بايت) في {out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
