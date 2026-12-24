#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""لقطة نواتج برامج الأمثلة (موجة 38) — كشف انحراف النواتج.

بيشغل برامج مجموعة examples/programs* بالمفسر وبيسجل لكل
برنامج: أول سطر إخراج، عدد سطور الإخراج، وبصمة SHA-256
للإخراج الكامل. تقدر تحفظ اللقطة JSON بـ--write، وبعد أي
تعديل في اللغة تقارن بـ--check: أي برنامج ناتجه اتغير أو
وقع أو اختفى بيظهر بالاسم والقيمتين (القديمة والجديدة).

الاستخدام:
    python3 tools/program_output_snapshot.py --only programs12
    python3 tools/program_output_snapshot.py --only programs12 \
        --write /tmp/programs12-snapshot.json
    python3 tools/program_output_snapshot.py --only programs12 \
        --check /tmp/programs12-snapshot.json [--json]
بيرجع 0 لو اللقطة مطابقة (أو اتكتبت)، 1 لو فيه انحراف أو
فشل تشغيل، 2 لخطأ استخدام. التشغيل في عملية منفصلة لكل
برنامج وبمجلد ملفات مؤقت، زي example_runner.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROGRAM_DIR_RE = re.compile(r"^programs\d*$")


def discover(only, root=ROOT):
    """مسارات برامج مجموعة واحدة نسبية لـroot، مرتبة."""
    if not PROGRAM_DIR_RE.match(only or ""):
        return []
    group_dir = os.path.join(root, "examples", only)
    return [os.path.relpath(p, root)
            for p in sorted(glob.glob(os.path.join(group_dir,
                                                    "*.sahl")))]


def snapshot_one(rel_path, root=ROOT, timeout=20):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-snapshot-"))
    try:
        result = subprocess.run(
            [sys.executable, os.path.join(root, "sahl.py"),
             os.path.join(root, rel_path)],
            capture_output=True, text=True, timeout=timeout, env=env)
        output = result.stdout or ""
        lines = output.strip().splitlines()
        error_tail = (result.stderr or "").strip().splitlines()[-1:]
        return {"path": rel_path, "ok": result.returncode == 0,
                "first_line": lines[0] if lines else "",
                "output_lines": len(lines),
                "sha256": hashlib.sha256(
                    output.encode("utf-8")).hexdigest(),
                "error_tail": error_tail if result.returncode else []}
    except subprocess.TimeoutExpired:
        return {"path": rel_path, "ok": False, "first_line": "",
                "output_lines": 0, "sha256": "",
                "error_tail": [f"مهلة {timeout} ثانية خلصت"]}


def take_snapshot(only, root=ROOT):
    """لقطة كاملة لمجموعة: {group, total, failed, entries}."""
    entries = [snapshot_one(p, root=root) for p in discover(only, root)]
    return {"group": only, "total": len(entries),
            "failed": [e["path"] for e in entries if not e["ok"]],
            "entries": entries}


def compare_snapshot(old, new):
    """قائمة انحرافات بين لقطتين: اتغير/اختفى/جديد/وقع."""
    old_by = {e["path"]: e for e in old.get("entries", [])}
    new_by = {e["path"]: e for e in new.get("entries", [])}
    drift = []
    for path in sorted(set(old_by) | set(new_by)):
        if path not in new_by:
            drift.append({"path": path, "kind": "missing",
                          "old_first_line": old_by[path]["first_line"],
                          "new_first_line": ""})
        elif path not in old_by:
            drift.append({"path": path, "kind": "new",
                          "old_first_line": "",
                          "new_first_line": new_by[path]["first_line"]})
        elif not new_by[path]["ok"]:
            drift.append({"path": path, "kind": "failed",
                          "old_first_line": old_by[path]["first_line"],
                          "new_first_line": "",
                          "error_tail": new_by[path]["error_tail"]})
        elif old_by[path]["sha256"] != new_by[path]["sha256"]:
            drift.append({"path": path, "kind": "changed",
                          "old_first_line": old_by[path]["first_line"],
                          "new_first_line": new_by[path]["first_line"]})
    return drift


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    only = write_path = check_path = None
    for flag in ("--only", "--write", "--check"):
        if flag in argv:
            idx = argv.index(flag)
            if idx + 1 >= len(argv):
                print(f"استخدام: {flag} <قيمة>", file=sys.stderr)
                return 2
            if flag == "--only":
                only = argv[idx + 1]
            elif flag == "--write":
                write_path = argv[idx + 1]
            else:
                check_path = argv[idx + 1]
    if not only or not discover(only):
        print("استخدام: --only programs12 (مجموعة موجودة فعلاً)",
              file=sys.stderr)
        return 2
    snapshot = take_snapshot(only)
    if write_path:
        with open(write_path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=2)
        print(f"اتكتبت لقطة {snapshot['total']} برنامج في {write_path}")
        return 1 if snapshot["failed"] else 0
    if check_path:
        try:
            with open(check_path, encoding="utf-8") as f:
                old = json.load(f)
        except (OSError, ValueError) as exc:
            print(f"مش قادر أقرأ اللقطة: {exc}", file=sys.stderr)
            return 2
        drift = compare_snapshot(old, snapshot)
        if as_json:
            print(json.dumps({"group": only, "drift": drift},
                             ensure_ascii=False, indent=2))
        elif drift:
            for d in drift:
                print(f"انحراف [{d['kind']}] {d['path']}: "
                      f"«{d['old_first_line']}» -> "
                      f"«{d['new_first_line']}»")
        else:
            print(f"مفيش انحراف: {snapshot['total']} برنامج "
                  "نواتجهم زي اللقطة بالحرف")
        return 1 if drift else 0
    if as_json:
        print(json.dumps(snapshot, ensure_ascii=False, indent=2))
    else:
        for e in snapshot["entries"]:
            mark = "ناجح" if e["ok"] else "فاشل"
            print(f"[{mark}] {e['path']} — {e['first_line']}")
        print(f"النتيجة: {snapshot['total'] - len(snapshot['failed'])}"
              f"/{snapshot['total']} نجح")
    return 1 if snapshot["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
