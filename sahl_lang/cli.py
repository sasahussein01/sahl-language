"""واجهة سطر أوامر سهل: sahlc (مشاريع/بناء) و sahl (مفسر/REPL)."""
import argparse
import os
import sys
import time

from . import __version__
from .errors import SahlError
from .interpreter import Interpreter
from .project import (build_apk, check_target, export_project, load_program,
                      resolve_target, write_preview)
from .scaffolder import TEMPLATES, create_project, gallery_source

_EPILOG = """أمثلة:
  python3 sahlc.py new myapp --template expenses
  python3 sahlc.py run myapp            # أو ملف .sahl
  python3 sahlc.py run myapp --watch    # hot reload: إعادة تشغيل عند الحفظ
  python3 sahlc.py check myapp
  python3 sahlc.py preview myapp        # يكتب build/preview.json
  python3 sahlc.py gallery myapp        # يولد src/screens/gallery.sahl
  python3 sahlc.py tree myapp
  python3 sahlc.py build myapp -o app.apk
  python3 sahlc.py export myapp -o myapp.zip
إعدادات المشروع في sahl.json: name/package/entry/version/permissions/theme
(theme: sage|night|sand|ocean أو قاموس ألوان) و hot_reload
({"enabled": true, "watch": ["src"], "debounce_ms": 300})."""


def _tree(path):
    target = resolve_target(path)
    root = target.project_dir or os.path.dirname(target.entry)
    counts = {"dirs": 0, "files": 0, "sahl_files": 0, "lines": 0}
    print(root)
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs
                         if d not in ("build", ".git", "__pycache__", ".toolchain"))
        level = os.path.relpath(dirpath, root)
        depth = 0 if level == "." else level.count(os.sep) + 1
        if depth:
            counts["dirs"] += 1
            print("  " * depth + os.path.basename(dirpath) + "/")
        for fn in sorted(files):
            counts["files"] += 1
            full = os.path.join(dirpath, fn)
            if fn.endswith(".sahl"):
                counts["sahl_files"] += 1
                counts["lines"] += open(full, encoding="utf-8").read().count("\n") + 1
            print("  " * (depth + 1) + fn)
    program = load_program(target.entry, project_mode=target.is_project)
    from .ast_utils import component_functions, icon_names, walk_stmts
    print(f"\nالمجلدات: {counts['dirs']} | الملفات: {counts['files']} | "
          f"ملفات سهل: {counts['sahl_files']} ({counts['lines']} سطر) | "
          f"محملة فعليا: {len(program.files)}")
    print(f"الصفحات: {sum(1 for s in walk_stmts(program.stmts) if s[0] == 'page')} | "
          f"المكونات: {len(component_functions(program.stmts))} | "
          f"الأيقونات: {len(icon_names(program.stmts))}")
    if target.config:
        cfg = target.config
        print(f"المشروع: {cfg.name} ({cfg.package}) إصدار {cfg.version} "
              f"سمة {cfg.theme} دخول {cfg.entry}")
    return 0


def _run_watch(path):
    target = resolve_target(path)
    debounce = 0.3
    if target.config:
        debounce = max(0.05, target.config.hot_reload.get("debounce_ms", 300) / 1000)
    print("hot reload شغال — احفظ أي ملف وهيتعاد التشغيل (Ctrl+C للخروج)")
    last = None
    try:
        while True:
            program = load_program(target.entry, project_mode=target.is_project)
            stamp = {f: os.path.getmtime(f) for f in program.files}
            if stamp != last:
                if last is not None:
                    time.sleep(debounce)
                    print("\n--- إعادة تشغيل (hot reload) ---")
                last = stamp
                try:
                    Interpreter().run_file(path)
                except SahlError as e:
                    print("خطأ في سهل:", e, file=sys.stderr)
            time.sleep(0.25)
    except KeyboardInterrupt:
        print("\nوقف hot reload")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="مترجم لغة سهل Sahl", epilog=_EPILOG,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", "-v", action="version",
                    version=f"Sahl سهل {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new", help="إنشاء مشروع جديد متعدد المجلدات")
    p.add_argument("name")
    p.add_argument("--template", choices=TEMPLATES, default="app")
    p.add_argument("--parent", default=".", help="المجلد الأب (افتراضي الحالي)")
    p = sub.add_parser("run", help="تشغيل ملف أو مشروع بالمفسر")
    p.add_argument("file")
    p.add_argument("--watch", action="store_true", help="hot reload عند الحفظ")
    p = sub.add_parser("check", help="فحص دلالي لملف أو مشروع")
    p.add_argument("file")
    p = sub.add_parser("preview", help="كتابة build/preview.json للمعاينة الحية")
    p.add_argument("file")
    p.add_argument("-o", "--out", default=None)
    p = sub.add_parser("gallery", help="توليد ملف معرض مكونات")
    p.add_argument("project", nargs="?", default=None)
    p.add_argument("-o", "--out", default=None)
    p = sub.add_parser("tree", help="عرض هيكل المشروع وعدّاداته")
    p.add_argument("file")
    p = sub.add_parser("build", help="بناء APK حقيقي من ملف أو مشروع")
    p.add_argument("file")
    p.add_argument("-o", "--out", default="app.apk")
    p.add_argument("--package", default=None)
    p = sub.add_parser("export", help="تصدير مشروع + GitHub Actions")
    p.add_argument("file")
    p.add_argument("-o", "--out", default="sahl-project.zip")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "new":
            dest = create_project(args.name, template=args.template, parent=args.parent)
            print(f"اتعمل مشروع سهل: {dest} (قالب {args.template})")
            print(f"شغله: python3 sahlc.py run {dest}")
        elif args.cmd == "run":
            if args.watch:
                return _run_watch(args.file)
            Interpreter().run_file(args.file)
        elif args.cmd == "check":
            _target, program, errors = check_target(args.file)
            if errors:
                for e in errors:
                    print("خطأ دلالي:", e, file=sys.stderr)
                return 1
            print(f"سليم: {len(program.files)} ملف، مفيش أخطاء دلالية")
        elif args.cmd == "preview":
            out, meta = write_preview(args.file, args.out)
            print(f"معاينة: {out} — {meta['counts']['screens']} شاشة، "
                  f"{meta['counts']['components']} مكون، {meta['counts']['icons']} أيقونة")
            if meta["errors"]:
                for e in meta["errors"]:
                    print("خطأ دلالي:", e, file=sys.stderr)
                return 1
        elif args.cmd == "gallery":
            if args.out:
                out = args.out
            elif args.project and os.path.isdir(args.project):
                out = os.path.join(args.project, "src", "screens", "gallery.sahl")
            else:
                out = "gallery.sahl"
            os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
            with open(out, "w", encoding="utf-8") as f:
                f.write(gallery_source())
            print(f"معرض المكونات: {out}")
        elif args.cmd == "tree":
            return _tree(args.file)
        elif args.cmd == "build":
            build_apk(args.file, args.out, args.package)
        elif args.cmd == "export":
            export_project(args.file, args.out)
    except SahlError as e:
        print("خطأ في سهل:", e, file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f"الملف مش موجود: {e.filename}", file=sys.stderr)
        return 1
    return 0


def interpreter_main(argv):
    """CLI المفسر القديم: sahl.py [-e كود | ملف] أو REPL."""
    if "--version" in argv or "-v" in argv:
        print(f"Sahl سهل {__version__}")
        return 0
    interp = Interpreter()
    try:
        if len(argv) >= 3 and argv[1] == "-e":
            interp.run(argv[2])
        elif len(argv) >= 2:
            interp.run_file(argv[1])
        else:
            print(f"لغة سهل {__version__} — اكتب كود واضغط Enter، واكتب «خروج» للخروج")
            while True:
                try:
                    line = input("سهل> ")
                except EOFError:
                    break
                if line.strip() in ("خروج", "exit", "quit"):
                    break
                if line.strip():
                    try:
                        interp.run(line)
                    except SahlError as e:
                        print("خطأ:", e)
    except SahlError as e:
        print("خطأ في سهل:", e, file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"الملف مش موجود: {argv[1]}", file=sys.stderr)
        return 1
    return 0
