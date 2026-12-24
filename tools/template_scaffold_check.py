#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص إنشاء القوالب (موجة 38) — كل قالب لازم يولّد مشروعاً سليماً.

لكل قالب مسجل (أو اللي تختاره بـ--only): بينشئ مشروعاً مؤقتاً
بالسقالة، وبيشغل doctor وفحصاً دلالياً واختبار الدخان بالمفسر،
وبيعد ملفات المشروع الناتج وملفات سهل فيه. المشروع المؤقت
بيتمسح بعد الفحص إلا مع --keep (بيطبع مساره). الفشل بيظهر
باسم القالب وسببه — مفيش تخطي صامت.

الاستخدام:
    python3 tools/template_scaffold_check.py [--only clinic,library]
                                             [--json] [--keep]
بيرجع 0 لو كل القوالب المفحوصة سليمة، 1 لو أي قالب فشل،
2 لخطأ استخدام (قالب مش معروف).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from sahl_lang.project import check_target, doctor  # noqa: E402
from sahl_lang.scaffolder import TEMPLATES, create_project  # noqa: E402


def _count_files(base):
    total = sahl = 0
    for dirpath, dirs, filenames in os.walk(base):
        dirs[:] = [d for d in dirs if d not in ("build", "__pycache__")]
        for fn in filenames:
            total += 1
            if fn.endswith(".sahl"):
                sahl += 1
    return total, sahl


def check_template(name, keep=False, parent=None):
    """يفحص قالباً واحداً؛ يرجع dict بالنتيجة والأخطاء صراحة."""
    if name not in TEMPLATES:
        return {"template": name, "ok": False,
                "errors": [f"قالب مش معروف: {name}"]}
    tmp = parent or tempfile.mkdtemp(prefix="sahl-scaffold-check-")
    errors = []
    result = {"template": name, "ok": False, "errors": errors,
              "files": 0, "sahl_files": 0, "pages": 0,
              "smoke_first_line": ""}
    try:
        dest = create_project("check-" + name, template=name, parent=tmp)
        result["files"], result["sahl_files"] = _count_files(dest)
        problems, _warnings, stats = doctor(dest)
        result["pages"] = stats.get("pages", 0)
        errors.extend("doctor: " + p for p in problems)
        _target, _program, check_errors = check_target(dest)
        errors.extend("check: " + str(e) for e in check_errors)
        smoke = os.path.join(dest, "tests", "smoke.sahl")
        if not os.path.isfile(smoke):
            errors.append("smoke: tests/smoke.sahl مش موجود")
        else:
            env = dict(os.environ,
                       SAHL_FILES_DIR=tempfile.mkdtemp(
                           prefix="sahl-scaffold-files-"))
            run = subprocess.run(
                [sys.executable, os.path.join(ROOT, "sahl.py"), smoke],
                capture_output=True, text=True, timeout=30, env=env)
            lines = (run.stdout or "").strip().splitlines()
            result["smoke_first_line"] = lines[0] if lines else ""
            if run.returncode != 0:
                tail = (run.stderr or "").strip().splitlines()[-1:]
                errors.append("smoke: " + (tail[0] if tail else "فشل"))
            elif not lines:
                errors.append("smoke: مفيش إخراج")
        if keep:
            result["kept_at"] = dest
    except Exception as exc:  # فشل إنشاء/فحص يظهر باسمه، مش بيختفي
        errors.append(f"{type(exc).__name__}: {exc}")
    finally:
        if not keep and parent is None:
            shutil.rmtree(tmp, ignore_errors=True)
    result["ok"] = not errors
    return result


def check_templates(names=None, keep=False):
    """يفحص قائمة قوالب (الافتراضي: الكل) ويرجع تقريراً مجمعاً."""
    chosen = list(names) if names else list(TEMPLATES)
    results = [check_template(name, keep=keep) for name in chosen]
    return {"total": len(results),
            "passed": sum(1 for r in results if r["ok"]),
            "failed": [r["template"] for r in results if not r["ok"]],
            "results": results}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    keep = "--keep" in argv
    names = None
    if "--only" in argv:
        idx = argv.index("--only")
        if idx + 1 >= len(argv):
            print("استخدام: --only clinic,library", file=sys.stderr)
            return 2
        names = [n.strip() for n in argv[idx + 1].split(",") if n.strip()]
        unknown = [n for n in names if n not in TEMPLATES]
        if unknown:
            print("قوالب مش معروفة: " + ", ".join(unknown),
                  file=sys.stderr)
            return 2
    report = check_templates(names, keep=keep)
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for r in report["results"]:
            mark = "ناجح" if r["ok"] else "فاشل"
            print(f"[{mark}] {r['template']}: {r['files']} ملف، "
                  f"{r['sahl_files']} سهل، {r['pages']} صفحة — "
                  f"{r['smoke_first_line']}")
            for err in r["errors"]:
                print("   " + err)
            if "kept_at" in r:
                print("   محفوظ في: " + r["kept_at"])
        print(f"النتيجة: {report['passed']}/{report['total']} قالب سليم")
    return 0 if not report["failed"] else 1


if __name__ == "__main__":
    sys.exit(main())
