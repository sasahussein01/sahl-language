#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مشغّل كتل كود الأدلة — كل كتلة ```sahl في دليل لازم تشتغل فعلاً.

دليل فيه كود ما اتجربش بيضلل الوكيل والمطور. الأداة دي بتستخرج
كتل ```sahl من ملف ماركداون (أو كل docs/*.md مع --all-docs)
وبتشغل كل كتلة بالمفسر في عملية منفصلة بمهلة ومجلد ملفات مؤقت
(SAHL_FILES_DIR)، وبتبلغ لكل كتلة: الملف، رقمها، أول سطر، نجحت
ولا فشلت وآخر سطر خطأ. كتلة فيها كلمة «تخطي» في أول تعليق بتتخطى
وتتعد معلنة، مش بتختفي.

الاستخدام:
    python3 tools/guide_code_runner.py <guide.md> [--list] [--json]
    python3 tools/guide_code_runner.py --all-docs [--json]
بيرجع 0 لو كل الكتل المشغلة نجحت، 1 لو فيه فشل، 2 لخطأ استخدام.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BLOCK_RE = re.compile(r"```sahl\n(.*?)```", re.S)
SKIP_MARK = "تخطي"


def extract_blocks(markdown_text):
    """قائمة كتل sahl: {index, code, first_line, skip}."""
    blocks = []
    for i, match in enumerate(BLOCK_RE.finditer(markdown_text)):
        code = match.group(1)
        lines = [ln.strip() for ln in code.splitlines() if ln.strip()]
        first = lines[0] if lines else ""
        blocks.append({
            "index": i,
            "code": code,
            "first_line": first[:80],
            "skip": first.startswith("#") and SKIP_MARK in first,
        })
    return blocks


def run_block(code, root=ROOT, timeout=20):
    """يشغل كتلة واحدة بالمفسر؛ يرجع {ok, first_output, error_tail}."""
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-guide-"))
    with tempfile.NamedTemporaryFile(
            "w", suffix=".sahl", delete=False, encoding="utf-8",
            dir="/tmp") as tmp:
        tmp.write(code)
        tmp_path = tmp.name
    try:
        result = subprocess.run(
            [sys.executable, os.path.join(root, "sahl.py"), tmp_path],
            capture_output=True, text=True, timeout=timeout, env=env)
        output = (result.stdout or "").strip().splitlines()
        error = (result.stderr or "").strip().splitlines()
        return {"ok": result.returncode == 0,
                "first_output": output[0] if output else "",
                "error_tail": error[-2:] if error else []}
    except subprocess.TimeoutExpired:
        return {"ok": False, "first_output": "",
                "error_tail": [f"مهلة {timeout} ثانية خلصت"]}
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def check_guide(path, root=ROOT, timeout=20, list_only=False):
    """يفحص دليل واحد؛ يرجع dict بالنتيجة لكل كتلة."""
    with open(path, encoding="utf-8") as f:
        blocks = extract_blocks(f.read())
    results = []
    for block in blocks:
        entry = {"index": block["index"],
                 "first_line": block["first_line"],
                 "skipped": block["skip"]}
        if block["skip"] or list_only:
            entry["ok"] = None
        else:
            entry.update(run_block(block["code"], root=root,
                                   timeout=timeout))
        results.append(entry)
    ran = [r for r in results if r["ok"] is not None]
    return {
        "path": os.path.relpath(os.path.abspath(path), root),
        "blocks": len(blocks),
        "skipped": sum(1 for r in results if r["skipped"]),
        "ran": len(ran),
        "passed": sum(1 for r in ran if r["ok"]),
        "failed": [r["index"] for r in ran if not r["ok"]],
        "results": results,
    }


def main(argv):
    list_only = "--list" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if "--all-docs" in argv:
        paths = sorted(glob.glob(os.path.join(ROOT, "docs", "*.md")))
    if not paths:
        print("استخدام: guide_code_runner.py <guide.md> [--list] [--json]"
              " أو --all-docs")
        return 2
    reports = []
    for path in paths:
        if not os.path.isfile(path):
            print(f"ملف مش موجود: {path}")
            return 2
        reports.append(check_guide(path, list_only=list_only))
    total_failed = sum(len(r["failed"]) for r in reports)
    if "--json" in argv:
        print(json.dumps({"guides": reports,
                          "total_blocks": sum(r["blocks"]
                                              for r in reports),
                          "total_passed": sum(r["passed"]
                                              for r in reports),
                          "total_failed": total_failed},
                         ensure_ascii=False, indent=2))
    else:
        for report in reports:
            if report["blocks"] == 0 and len(reports) > 1:
                continue
            print(f"{report['path']}: {report['blocks']} كتلة، "
                  f"اتشغل {report['ran']}، نجح {report['passed']}، "
                  f"اتخطى {report['skipped']}")
            for r in report["results"]:
                if list_only:
                    print(f"  [{r['index']}] {r['first_line']}")
                elif r["ok"] is False:
                    print(f"  فشلت كتلة {r['index']}: {r['first_line']}")
                    for line in r["error_tail"]:
                        print(f"      {line}")
    return 1 if total_failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
