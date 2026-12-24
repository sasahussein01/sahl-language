"""واجهة سطر أوامر سهل: sahlc (مشاريع/بناء) و sahl (مفسر/REPL)."""
import os
import sys
import time

from . import __version__
from .errors import SahlError
from .interpreter import Interpreter
# deps/project/scaffolder/tools بيستوردوا كسولاً جوه الدوال (موجة 19):
# sahl.py -e والمفسر مش لازم يدفعوا تمن استيراد المترجم كله.

_EPILOG = """أمثلة:
  python3 sahlc.py new myapp --template expenses
  python3 sahlc.py run myapp            # أو ملف .sahl
  python3 sahlc.py run myapp --watch    # hot reload: إعادة تشغيل عند الحفظ
  python3 sahlc.py check myapp
  python3 sahlc.py preview myapp        # يكتب build/preview.json
  python3 sahlc.py gallery myapp        # يولد src/screens/gallery.sahl
  python3 sahlc.py tree myapp
  python3 sahlc.py doctor myapp         # فحص شجرة المشروع الكاملة
  python3 sahlc.py all myapp            # doctor + check + build بأمر واحد
  python3 sahlc.py build myapp -o app.apk
  python3 sahlc.py release myapp -o app-release.apk --aab  # موقّع + R8 (كلمة السر SAHL_KEYSTORE_PASSWORD)
  python3 sahlc.py export myapp -o myapp.zip
  python3 sahlc.py deps myapp           # التبعيات: ترخيص/حجم/كاش أوفلاين
  python3 sahlc.py deps myapp --fetch   # تنزيل صريح من Maven + قفل sha256
  python3 sahlc.py build myapp --fetch-deps  # بناء مع تنزيل الناقص
  python3 sahlc.py build myapp --offline     # بناء من الكاش بس (افتراضي)
  python3 sahlc.py deps --catalog       # كتالوج المكتبات المعروفة
  python3 sahlc.py deps --presets       # إعدادات مكتبات جاهزة (lottie/media3/camerax/room/workmanager/gecko)
  python3 sahlc.py deps myapp --preset media3  # ضيف إحداثياتها المثبّتة لـsahl.json (من غير تنزيل)
  python3 sahlc.py lock myapp           # كتابة sahl.lock.json
  python3 sahlc.py sbom myapp           # قائمة مكونات CycloneDX (sbom.cdx.json)
  python3 sahlc.py secrets myapp        # مسح أسرار مكتوبة في المشروع (منقح)
  python3 sahlc.py keystore info --keystore release.keystore  # بصمة شهادة التوقيع
  python3 sahlc.py apk-audit dist/ --strict  # تدقيق APK (صلاحيات/توقيع/debuggable)
  python3 sahlc.py fmt myapp            # تنسيق ملفات .sahl (--check للفحص بس)
  python3 sahlc.py lint myapp           # تدقيق أسلوبي (--strict: التحذير يفشل)
  python3 sahlc.py test myapp           # تشغيل tests/*.sahl
  python3 sahlc.py debug app.sahl --break 5   # مصحح: step/next/print/vars/bt/continue
  python3 sahlc.py profile app.sahl     # محلل أداء: نداءات/زمن دوال وأسطر سخنة
  python3 sahlc.py coverage myapp       # تغطية tests/*.sahl لأسطر المصدر
  python3 sahlc.py publish mylib -o mylib.sahlpkg  # حزم مكتبة محلية
  python3 sahlc.py add mylib.sahlpkg myapp         # تثبيتها في myapp/libs + استورد "libs/mylib"
  python3 sahlc.py repl                 # REPL تفاعلي (:help / :exit)
  python3 sahlc.py lsp                  # خادم لغة LSP على stdio للمحررات
  python3 sahlc.py check myapp --incremental   # تخطي الفحص لو المصادر ثابتة
  python3 sahlc.py build myapp --incremental   # تخطي البناء لو المصادر ثابتة
  python3 sahlc.py registry list --index registry.json   # سجل حزم: فهرس JSON محلي/HTTPS
  python3 sahlc.py registry search خرائط --index https://example.com/index.json
  python3 sahlc.py registry add maps-lib myapp --index registry.json  # تنزيل + تحقق sha256 + تثبيت
  python3 sahlc.py designer -o designer.html   # مصمم واجهة بصري (HTML مستقل سحب/إفلات)
  python3 sahlc.py designer --from-json design.json -o main.sahl  # تصميم JSON -> كود سهل
  python3 sahlc.py agent plan myapp --preset huge --json       # خطة مشروع ضخم للوكلاء
  python3 sahlc.py agent scaffold myapp --preset commerce --json  # توليد مشروع ضخم متعدد الملفات
  python3 sahlc.py agent verify myapp --json                   # doctor + check + test
  python3 sahlc.py agent pipeline myapp -o app.apk --screenshot build/screen.png --json  # بناء+تثبيت+لقطة adb
  python3 sahlc.py screenshot -o build/screen.png --json       # لقطة محاكي/جهاز عبر adb
  python3 sahlc.py agent tools --json                          # مانيفست أدوات الوكلاء
  python3 sahlc.py check myapp --json    # فحص/doctor/fmt/lint/test/tree/deps كلها --json
  python3 sahlc.py doctor myapp --fix    # إنشاء الناقص من الشجرة (من غير لمس الموجود)
  python3 sahlc.py fmt myapp --diff      # فرق التنسيق من غير كتابة
  python3 sahlc.py lint myapp --fix      # إصلاحات lint الآمنة بس
  python3 sahlc.py cache status myapp --json  # كاش البناء: status/prune/clean
  python3 sahlc.py registry info maps-lib --index registry.json --json
  python3 sahlc.py registry outdated myapp --index registry.json --json
  python3 sahlc.py registry add maps-lib@^1.2 myapp --index registry.json --json
  python3 sahlc.py registry keygen -o key.json   # مفتاح ناشر Ed25519 (خاص 0600)
  python3 sahlc.py registry sign --index registry.json --key key.json
  python3 sahlc.py registry verify --index registry.json --trusted-key <hex> --require-signed
  python3 sahlc.py designer --starter-pages 3 -o designer.html  # مصمم متعدد الصفحات
  python3 sahlc.py designer --validate design.json --json
إعدادات المشروع في sahl.json: name/package/entry/version/permissions/theme
(theme: sage|night|sand|ocean أو قاموس ألوان) و hot_reload
({"enabled": true, "watch": ["src"], "debounce_ms": 300}) و dependencies
(Maven مثبّت/محلي/git — شوف docs/dependencies.md)."""


def _emit_json(report):
    import json
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("ok", True) else 1


def _tree(path):
    from .project import load_program, resolve_target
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
    from .project import load_program, resolve_target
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


def _doctor_all(path):
    """doctor الشجرة + تقرير التبعيات (ترخيص/حجم/قفل/كاش) في نتيجة واحدة."""
    from .deps import doctor_report as deps_doctor
    from .project import doctor
    problems, warnings, stats = doctor(path)
    if os.path.isdir(path):
        d_problems, d_warnings, d_stats = deps_doctor(path)
        problems += d_problems
        warnings += d_warnings
        stats.update(d_stats)
    return problems, warnings, stats


def _deps(path, catalog=False, fetch=False, presets=False, preset=None):
    from .deps import (CATALOG, PRESETS, apply_preset_to_project,
                       cache_status, load_project_deps, offline_cache_dir,
                       resolve_dependencies, write_lock)
    if presets:
        print("إعدادات مكتبات سهل الجاهزة (إصدارات مثبّتة مجرّبة، "
              "الحجم تقريبي للمكتبة نفسها):")
        for name in sorted(PRESETS):
            e = PRESETS[name]
            print(f"  {name}: {e['title']} | ~{e['approx_mb']}MB")
            for coord in e["dependencies"]:
                print(f"      {coord}")
            print(f"      الاستخدام: {e['usage']}")
            print(f"      {e['notes']}")
        print("التطبيق: python3 sahlc.py deps <project> --preset <name> "
              "(بيعدل sahl.json بس؛ التنزيل بعده بـ--fetch صراحة)")
        return 0
    if preset:
        if not path or not os.path.isdir(path):
            print("deps --preset محتاجة مجلد مشروع فيه sahl.json",
                  file=sys.stderr)
            return 1
        result = apply_preset_to_project(path, preset)
        if result["added"]:
            print(f"اتطبق إعداد {result['preset']} على {path}/sahl.json "
                  f"(~{result['approx_mb']}MB تقريبياً) — اتضاف:")
            for coord in result["added"]:
                print(f"  {coord}")
        else:
            print(f"إعداد {result['preset']} موجود أصلاً في "
                  f"{path}/sahl.json — مفيش حاجة اتضافت")
        for coord in result["already"]:
            print(f"  موجودة: {coord}")
        print(f"الاستخدام:\n{result['usage']}")
        print(result["notes"])
        print("الخطوة الجاية (تنزيل صريح بياكل من الحصة): "
              f"python3 sahlc.py deps {path} --fetch")
        return 0
    if catalog:
        print("كتالوج مكتبات سهل المعروفة (الحجم تقريبي):")
        for name in sorted(CATALOG):
            e = CATALOG[name]
            print(f"  {name}: {e['coordinate']}:<version> | "
                  f"{e['license']} | ~{e['approx_mb']}MB")
            print(f"      {e['notes']}")
        return 0
    if not path or not os.path.isdir(path):
        print("deps محتاجة مجلد مشروع فيه sahl.json", file=sys.stderr)
        return 1
    report = load_project_deps(path)
    if fetch:
        if report.errors:
            for e in report.errors:
                print("مشكلة:", e, file=sys.stderr)
            return 1
        resolved = resolve_dependencies(path, report=report, fetch=True)
        out, _lock = write_lock(path, report=report, resolved=resolved)
        print(f"اتنزلت واتربطت {len(resolved.artifacts)} مكتبة "
              f"({resolved.total_bytes / 1048576:.2f}MB) في الكاش، "
              f"والبصمات اتقفلت في {out}")
        for art in resolved.artifacts:
            print(f"  {'مباشرة' if art.direct else 'متعدية'} "
                  f"{art.coordinate} [{art.packaging}] "
                  f"{(art.size_bytes or 0) / 1024:.0f}KB "
                  f"sha256:{(art.sha256 or '')[:12]}…")
        for w in resolved.warnings:
            if w not in report.warnings:
                print("تحذير:", w)
        return 0
    if not report.dependencies and not report.errors:
        print("مفيش تبعيات معلنة في sahl.json — المشروع بيشتغل بمكتبة سهل بس")
    cached = {c["coordinate"]: c for c in cache_status(report, path)}
    for dep in report.dependencies:
        what = dep.coordinate or dep.path or dep.url
        extra = ""
        if dep.approx_mb:
            extra += f" | ~{dep.approx_mb}MB"
        if dep.kind == "maven":
            extra += " | في الكاش" if cached.get(
                dep.coordinate, {}).get("cached") else " | مش في الكاش"
        print(f"  {dep.name} [{dep.kind}] {what} | "
              f"{dep.license or 'ترخيص غير معروف'}{extra}")
    if report.repositories:
        print("المستودعات:", ", ".join(report.repositories))
    if report.dependencies:
        print(f"الإجمالي: {len(report.dependencies)} تبعية، حجم تقريبي "
              f"{report.approx_mb}MB، الكاش الأوفلاين: "
              f"{offline_cache_dir(path)}")
    for w in report.warnings:
        print("تحذير:", w)
    for e in report.errors:
        print("مشكلة:", e, file=sys.stderr)
    return 1 if report.errors else 0


def _lint(path, strict=False):
    from .tools import lint_target
    issues = lint_target(path)
    for issue in issues:
        print(issue)
    errors = sum(1 for i in issues if i.severity == "error")
    warnings = sum(1 for i in issues if i.severity == "warning")
    print(f"lint: {errors} خطأ، {warnings} تحذير، "
          f"{len(issues) - errors - warnings} ملحوظة")
    return 1 if errors or (strict and warnings) else 0


def _test(path):
    from .tools import run_project_tests
    results = run_project_tests(path)
    if not results:
        print("مفيش اختبارات: حط ملفات .sahl في tests/ في المشروع",
              file=sys.stderr)
        return 1
    failed = 0
    for r in results:
        name = os.path.basename(r["file"])
        if r["ok"]:
            print(f"  ✓ {name}")
            if r["output"].strip():
                print("   ", r["output"].strip().replace("\n", "\n    "))
        else:
            failed += 1
            print(f"  ✗ {name}: {r['error']}", file=sys.stderr)
    print(f"test: {len(results) - failed}/{len(results)} نجح")
    return 1 if failed else 0


def main(argv=None):
    from .deps import (CATALOG, PRESETS, cache_status, load_project_deps,
                       offline_cache_dir, resolve_dependencies, write_lock)
    from .project import (build_apk, check_target, export_project,
                          load_program, resolve_target, write_preview)
    from .scaffolder import TEMPLATES, create_project, gallery_source
    from .tools import format_target, lint_target, run_project_tests
    import argparse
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
    p.add_argument("--incremental", action="store_true",
                   help="تخطي الفحص لو بصمات المصادر ثابتة (كاش تزايدي)")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("preview", help="كتابة build/preview.json للمعاينة الحية")
    p.add_argument("file")
    p.add_argument("-o", "--out", default=None)
    p = sub.add_parser("gallery", help="توليد ملف معرض مكونات")
    p.add_argument("project", nargs="?", default=None)
    p.add_argument("-o", "--out", default=None)
    p = sub.add_parser("tree", help="عرض هيكل المشروع وعدّاداته")
    p.add_argument("file")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("build", help="بناء APK حقيقي من ملف أو مشروع")
    p.add_argument("file")
    p.add_argument("-o", "--out", default="app.apk")
    p.add_argument("--package", default=None)
    p.add_argument("--fetch-deps", action="store_true",
                   help="تنزيل التبعيات الناقصة من Maven (شبكة صريحة)")
    p.add_argument("--offline", action="store_true",
                   help="كاش أوفلاين بس، من غير شبكة")
    p.add_argument("--incremental", action="store_true",
                   help="تخطي البناء لو المصادر ثابتة والمخرج موجود")
    p = sub.add_parser("release", help="إصدار إنتاجي موقّع بمفتاحك + R8 + محاولة AAB")
    p.add_argument("file")
    p.add_argument("-o", "--out", default="app-release.apk")
    p.add_argument("--keystore", default=None,
                   help="مسار keystore (بيتولد لو مش موجود؛ كلمة السر من SAHL_KEYSTORE_PASSWORD)")
    p.add_argument("--alias", default="sahl-release")
    p.add_argument("--dname", default="CN=Sahl, O=Mostafa, C=EG")
    p.add_argument("--version-code", type=int, default=None)
    p.add_argument("--no-minify", action="store_true", help="من غير R8")
    p.add_argument("--aab", action="store_true", help="محاولة AAB بـbundletool لو موجود")
    p.add_argument("--aab-out", default=None)
    p.add_argument("--no-obfuscate", action="store_true",
                   help="من غير تغيير أسماء R8 (افتراضياً التعتيم شغال وmapping جنب الـAPK)")
    p.add_argument("--expect-cert", default=None, metavar="SHA256",
                   help="بصمة شهادة توقيع متوقعة — البناء يفشل لو المفتاح مختلف")
    p.add_argument("--allow-debug-key", action="store_true",
                   help="اسمح بمفتاح debug في الإصدار (مش للنشر)")
    p.add_argument("--allow-secrets", action="store_true",
                   help="عدي بوابة مسح الأسرار (النتائج بتتسجل في التقرير)")
    p.add_argument("--fetch-deps", action="store_true",
                   help="تنزيل التبعيات الناقصة من Maven (شبكة صريحة)؛ "
                        "الافتراضي كاش أوفلاين والتبعيات بتتربط في release")
    p.add_argument("--offline", action="store_true",
                   help="كاش أوفلاين بس، من غير شبكة")
    p = sub.add_parser("doctor", help="فحص شجرة المشروع الكاملة (مش ملف واحد)")
    p.add_argument("file")
    p.add_argument("--fix", action="store_true",
                   help="إنشاء الناقص من الشجرة القياسية (من غير لمس الموجود)")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("all", help="doctor + check + build بأمر واحد")
    p.add_argument("file")
    p.add_argument("-o", "--out", default="app.apk")
    p.add_argument("--no-build", action="store_true", help="فحص بس من غير بناء")
    p.add_argument("--full", action="store_true",
                   help="زود lint + test قبل البناء")
    p.add_argument("--fetch-deps", action="store_true",
                   help="تنزيل التبعيات الناقصة من Maven (شبكة صريحة)")
    p.add_argument("--offline", action="store_true",
                   help="كاش أوفلاين بس، من غير شبكة")
    p = sub.add_parser("export", help="تصدير مشروع + GitHub Actions")
    p.add_argument("file")
    p.add_argument("-o", "--out", default="sahl-project.zip")
    p = sub.add_parser("deps", help="عرض/فحص تبعيات sahl.json والكاش")
    p.add_argument("file", nargs="?", default=None)
    p.add_argument("--catalog", action="store_true",
                   help="عرض كتالوج المكتبات المعروفة")
    p.add_argument("--presets", action="store_true",
                   help="عرض إعدادات المكتبات الجاهزة "
                        "(lottie/media3/camerax/room/workmanager/gecko)")
    p.add_argument("--preset", default=None, metavar="NAME",
                   help="تطبيق إعداد مكتبة جاهز على sahl.json المشروع "
                        "(من غير تنزيل؛ التنزيل بـ--fetch)")
    p.add_argument("--fetch", action="store_true",
                   help="تنزيل التبعيات (+المتعدية) من google()/mavenCentral() "
                        "للكاش وكتابة بصماتها في sahl.lock.json")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("lock", help="كتابة sahl.lock.json من التبعيات")
    p.add_argument("file")
    p = sub.add_parser("sbom", help="توليد SBOM بصيغة CycloneDX من التبعيات والقفل")
    p.add_argument("file")
    p.add_argument("-o", "--out", default=None,
                   help="مسار المخرج (افتراضي: <project>/sbom.cdx.json)")
    p = sub.add_parser("secrets", help="مسح أسرار مكتوبة في شجرة مشروع (تقرير منقح)")
    p.add_argument("file", nargs="?", default=".")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("keystore", help="معلومات/توليد keystore توقيع (كلمة السر من البيئة)")
    ks_sub = p.add_subparsers(dest="keystore_cmd", required=True)
    for _name, _help in (("info", "بصمة الشهادة والصلاحية من غير أسرار"),
                         ("create", "توليد keystore إنتاجي جديد (مبيكتبش فوق موجود)")):
        kp = ks_sub.add_parser(_name, help=_help)
        kp.add_argument("--keystore", required=True)
        kp.add_argument("--alias", default="sahl-release")
        kp.add_argument("--dname", default="CN=Sahl, O=Mostafa, C=EG")
        kp.add_argument("--json", action="store_true")
    p = sub.add_parser("apk-audit", help="تدقيق APK: صلاحيات/debuggable/توقيع/أحجام")
    p.add_argument("paths", nargs="+")
    p.add_argument("--json", action="store_true")
    p.add_argument("--markdown", action="store_true")
    p.add_argument("--strict", action="store_true",
                   help="يفشل لو debuggable/غير موقّع/صلاحية خطيرة غير متوقعة")
    p = sub.add_parser("fmt", help="تنسيق ملفات .sahl")
    p.add_argument("file")
    p.add_argument("--check", action="store_true",
                   help="فحص بس: يفشل لو فيه ملف محتاج تنسيق")
    p.add_argument("--diff", action="store_true",
                   help="عرض فرق التنسيق من غير كتابة (يفشل لو فيه فرق)")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("lint", help="تدقيق أسلوبي لملفات .sahl")
    p.add_argument("file")
    p.add_argument("--strict", action="store_true",
                   help="التحذيرات تفشل الأمر كمان")
    p.add_argument("--fix", action="store_true",
                   help="إصلاحات آمنة بس (مسافات/Tab/أسطر فاضية/سطر أخير)")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("review",
                       help="مراجعة ثابتة عميقة (موجة M): أخطاء حرفية "
                            "مؤكدة وأسماء مجهولة ومقاييس")
    p.add_argument("file")
    p.add_argument("--strict", action="store_true",
                   help="التحذيرات تفشل الأمر كمان")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("test", help="تشغيل tests/*.sahl بالمفسر")
    p.add_argument("file", nargs="?", default=".")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("debug", help="مصحح تفاعلي بنقاط توقف بالسطر (المفسر)")
    p.add_argument("file")
    p.add_argument("--break", dest="breakpoints", action="append",
                   default=[], metavar="LINE",
                   help="نقطة توقف عند سطر (قابلة للتكرار أو فواصل: 3,7)")
    p.add_argument("--step", action="store_true",
                   help="توقف عند أول جملة")
    p = sub.add_parser("profile", help="محلل أداء: دوال وأسطر سخنة (المفسر)")
    p.add_argument("file")
    p.add_argument("--top", type=int, default=20)
    p.add_argument("--json", action="store_true", help="تقرير JSON")
    p = sub.add_parser("coverage", help="تغطية tests/*.sahl لأسطر المصدر")
    p.add_argument("file", nargs="?", default=".")
    p.add_argument("--json", action="store_true", help="تقرير JSON")
    p.add_argument("--fail-under", type=float, default=None,
                   help="يفشل لو التغطية الكلية أقل من النسبة دي")
    p = sub.add_parser("publish", help="حزم مكتبة .sahl في .sahlpkg محلية")
    p.add_argument("file", help="مجلد مكتبة أو ملف .sahl واحد")
    p.add_argument("-o", "--out", default=None)
    p.add_argument("--name", default=None)
    p.add_argument("--version", default=None)
    p.add_argument("--entry", default=None, help="ملف الدخول جوه المكتبة")
    p = sub.add_parser("add", help="تثبيت حزمة محلية .sahlpkg في libs/ المشروع")
    p.add_argument("package")
    p.add_argument("project", nargs="?", default=".")
    p = sub.add_parser("registry",
                       help="سجل حزم: فهرس JSON محلي أو HTTPS (list/search/add)")
    reg = p.add_subparsers(dest="registry_cmd", required=True)
    for _name, _help in (("list", "عرض حزم الفهرس"),
                         ("search", "بحث في الفهرس"),
                         ("info", "كل إصدارات حزمة وتبعياتها"),
                         ("outdated", "حزم المشروع القديمة مقابل السجل"),
                         ("add", "تنزيل حزمة وتبعياتها والتحقق من sha256 وتثبيتها"),
                         ("keygen", "توليد مفتاح ناشر Ed25519 (موجة 32)"),
                         ("sign", "توقيع عناصر فهرس محلي بمفتاح الناشر"),
                         ("verify", "فحص توقيعات عناصر الفهرس")):
        rp = reg.add_parser(_name, help=_help)
        if _name == "keygen":
            rp.add_argument("-o", "--out", default=None,
                            help="ملف المفتاح (افتراضي sahl-registry-key.json)")
            rp.add_argument("--force", action="store_true",
                            help="الكتابة فوق ملف مفتاح موجود")
            rp.add_argument("--json", action="store_true")
            continue
        rp.add_argument("--index", default=None,
                        help="ملف فهرس JSON أو رابط HTTPS "
                             "(أو SAHL_REGISTRY_INDEX أو ./registry.json)")
        rp.add_argument("--cache-dir", default=None)
        rp.add_argument("--refresh", action="store_true",
                        help="تجاهل كاش الفهرس واجلبه من جديد")
        rp.add_argument("--trusted-key", action="append", default=[],
                        metavar="HEX|FILE",
                        help="مفتاح عام موثوق (يتكرر) — hex أو ملف")
        rp.add_argument("--require-signed", action="store_true",
                        help="رفض غير الموقع أو الموقع بمفتاح غير موثوق")
        if _name == "list":
            rp.add_argument("--all-versions", action="store_true")
            rp.add_argument("--json", action="store_true")
        elif _name == "search":
            rp.add_argument("query")
            rp.add_argument("--json", action="store_true")
        elif _name == "info":
            rp.add_argument("name")
            rp.add_argument("--json", action="store_true")
        elif _name == "outdated":
            rp.add_argument("project", nargs="?", default=".")
            rp.add_argument("--json", action="store_true")
        elif _name == "verify":
            rp.add_argument("--json", action="store_true")
        elif _name == "sign":
            rp.add_argument("--key", required=True,
                            help="ملف مفتاح الناشر الخاص")
            rp.add_argument("--name", default=None,
                            help="توقيع حزمة واحدة بس (الافتراضي: الكل)")
            rp.add_argument("--version", default=None,
                            help="توقيع إصدار واحد بس")
            rp.add_argument("--json", action="store_true")
        else:
            rp.add_argument("name", help="اسم الحزمة أو name@^1.2 بقيد إصدار")
            rp.add_argument("project", nargs="?", default=".")
            rp.add_argument("--version", default=None,
                            help="إصدار دقيق أو قيد (^1.2، ~1.2، >=1.0 <2.0، 1.x)")
            rp.add_argument("--json", action="store_true")
    p = sub.add_parser("designer",
                       help="مصمم واجهة بصري: HTML مستقل سحب/إفلات يصدّر كود سهل")
    p.add_argument("-o", "--out", default=None)
    p.add_argument("--app-name", default=None)
    p.add_argument("--from-json", default=None,
                   help="تصدير كود سهل من ملف تصميم JSON بدل توليد المصمم")
    p.add_argument("--starter-pages", type=int, default=1,
                   help="صفحات بداية في المصمم (1 أو 2 أو 3+)")
    p.add_argument("--validate", default=None, metavar="DESIGN_JSON",
                   help="فحص ملف تصميم (صفحات/مكونات) من غير تصدير")
    p.add_argument("--json", action="store_true", help="مخرجات JSON للوكلاء")
    p = sub.add_parser("cache", help="كاش البناء التزايدي: status/prune/clean")
    cache_sub = p.add_subparsers(dest="cache_cmd", required=True)
    for _name, _help in (("status", "حالة الكاش وخطواته"),
                         ("prune", "شيل تسجيلات قديمة أو مخرجاتها اختفت"),
                         ("clean", "مسح كل تسجيلات الكاش")):
        cp = cache_sub.add_parser(_name, help=_help)
        cp.add_argument("file", nargs="?", default=".")
        cp.add_argument("--max-age-days", type=float, default=None,
                        help="لـprune: أقصى عمر للتسجيل بالأيام")
        cp.add_argument("--json", action="store_true")
    for _name, _help in [("health", "تقرير صحة مشروع ودرجة (1.2)"),
            ("audit", "تدقيق مشروع شامل (1.2)"),
            ("metrics", "مقاييس كود وتعقيد تقريبي (1.2)"),
            ("deadcode", "دوال/أصناف غير مستخدمة (1.2)"),
            ("duplicates", "كتل مكررة (1.2)"),
            ("security", "مسح أسرار/http/تنفيذ كود (1.2)"),
            ("a11y", "فحص إمكانية وصول ثابت (1.2)"),
            ("i18n", "مفاتيح ترجمة ناقصة/زايدة (1.2)"),
            ("size", "تقدير حجم APK (1.2)"),
            ("bench", "قياسات مفسر/Python/Java مولّدة (1.2)")]:
        p = sub.add_parser(_name, help=_help)
        p.add_argument("target", nargs="?", default=".")
        p.add_argument("--json", action="store_true")
        p.add_argument("--quick", action="store_true")
        p.add_argument("--fail-under", type=float, default=None)
    from .agent_tools import add_cli as _agent_add_cli
    _agent_add_cli(sub)
    sub.add_parser("repl", help="REPL تفاعلي ببيئة ثابتة (:help / :exit)")
    sub.add_parser("lsp", help="خادم لغة LSP على stdio للمحررات")
    p = sub.add_parser(
        "mcp", help="خادم MCP حي على stdio (أدوات قراءة بس محصورة "
                    "في جذر، موارد توثيق، مطالبات)")
    p.add_argument("--root", default=None,
                   help="مجلد الجذر المسموح (الافتراضي الحالي)")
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
        elif args.cmd == "debug":
            from .debug_tools import DebuggerQuit, SahlDebugger
            breakpoints = []
            for chunk in args.breakpoints:
                for piece in chunk.replace("،", ",").split(","):
                    piece = piece.strip()
                    if piece:
                        breakpoints.append(int(piece))
            debugger = SahlDebugger(breakpoints=breakpoints,
                                    stdin=sys.stdin, stdout=sys.stdout,
                                    step=args.step)
            try:
                debugger.run_file(args.file)
            except DebuggerQuit:
                print("المصحح: البرنامج اتوقف بـ quit")
        elif args.cmd == "profile":
            from .debug_tools import format_profile, profile_file
            report = profile_file(args.file, top=args.top)
            if args.json:
                import json
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                if report["output"]:
                    print(report["output"], end="")
                print(format_profile(report))
        elif args.cmd == "coverage":
            from .debug_tools import coverage_target, format_coverage
            report = coverage_target(args.file)
            if args.json:
                import json
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                base = os.path.abspath(args.file) \
                    if os.path.isdir(args.file) else None
                print(format_coverage(report, base=base))
            failed = [r for r in report["tests"] if not r["ok"]]
            if failed:
                return 1
            if args.fail_under is not None and \
                    report["percent"] < args.fail_under:
                print(f"التغطية {report['percent']}% أقل من "
                      f"{args.fail_under}%", file=sys.stderr)
                return 1
        elif args.cmd == "publish":
            from .packages import publish_package
            out, manifest = publish_package(
                args.file, out=args.out, name=args.name,
                version=args.version, entry=args.entry)
            size_kb = os.path.getsize(out) / 1024
            print(f"اتحزمت مكتبة «{manifest['name']}» "
                  f"{manifest['version']}: {out} ({size_kb:.1f}KB، "
                  f"{len(manifest['files'])} ملف، دخول {manifest['entry']})")
        elif args.cmd == "add":
            from .packages import add_package
            added = add_package(args.package, args.project)
            print(f"اتثبتت «{added['name']}» {added['version']} في "
                  f"{added['dir']}")
            print(f"استخدمها: {added['import_line']}")
        elif args.cmd == "registry":
            from .registry import main_registry
            return main_registry(args)
        elif args.cmd == "designer":
            from .designer import main_designer
            return main_designer(args)
        elif args.cmd in ("agent", "scaffold", "screenshot"):
            from .agent_tools import cli_main as _agent_cli
            return _agent_cli(args)
        elif args.cmd == "repl":
            from .repl import run_repl
            return run_repl()
        elif args.cmd == "lsp":
            from .lsp import serve
            return serve()
        elif args.cmd == "mcp":
            from .mcp_server import McpServer
            McpServer(root=args.root).serve()
            return 0
        elif args.cmd == "check":
            cache = None
            plan = None
            if args.incremental:
                from .cache import BuildCache, format_plan
                cache = BuildCache(args.file)
                plan = cache.plan("check")
                if not args.json:
                    print(format_plan("check", plan))
                if plan["fresh"]:
                    if args.json:
                        return _emit_json({"ok": True, "command": "check",
                                           "target": args.file,
                                           "cached": True, "plan": plan,
                                           "errors": []})
                    print("سليم (من الكاش): المصادر ثابتة من آخر فحص ناجح")
                    return 0
            _target, program, errors = check_target(args.file)
            if args.json:
                if not errors and cache is not None:
                    cache.record("check")
                return _emit_json({
                    "ok": not errors, "command": "check",
                    "target": args.file, "files": len(program.files),
                    "cached": False, "plan": plan,
                    "errors": [{"file": getattr(e, "filename", None),
                                "line": getattr(e, "line", None),
                                "message": getattr(e, "msg", str(e))}
                               for e in errors]})
            if errors:
                for e in errors:
                    print("خطأ دلالي:", e, file=sys.stderr)
                return 1
            if cache is not None:
                cache.record("check")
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
            if args.json:
                from .tools import iter_sahl_files
                target = resolve_target(args.file)
                root = target.project_dir or os.path.dirname(target.entry)
                files = []
                for dirpath, dirs, filenames in os.walk(root):
                    dirs[:] = sorted(d for d in dirs if d not in
                                     ("build", ".git", "__pycache__",
                                      ".toolchain", ".sahl-cache"))
                    for fn in sorted(filenames):
                        files.append(os.path.relpath(
                            os.path.join(dirpath, fn), root))
                program = load_program(target.entry,
                                       project_mode=target.is_project)
                from .ast_utils import component_functions, icon_names, walk_stmts
                return _emit_json({
                    "ok": True, "command": "tree", "root": root,
                    "files": files,
                    "counts": {"files": len(files),
                               "sahl_files": len(iter_sahl_files(root)),
                               "loaded_files": len(program.files),
                               "pages": sum(1 for st in
                                            walk_stmts(program.stmts)
                                            if st[0] == "page"),
                               "components": len(component_functions(
                                   program.stmts)),
                               "icons": len(icon_names(program.stmts))},
                    "project": ({"name": target.config.name,
                                 "package": target.config.package,
                                 "version": target.config.version,
                                 "theme": target.config.theme,
                                 "entry": target.config.entry}
                                if target.config else None)})
            return _tree(args.file)
        elif args.cmd == "doctor":
            fixed = []
            if args.fix:
                from .project import fix_tree
                fixed = fix_tree(args.file)
            problems, warnings, stats = _doctor_all(args.file)
            if args.json:
                return _emit_json({"ok": not problems, "command": "doctor",
                                   "target": args.file, "fixed": fixed,
                                   "problems": problems,
                                   "warnings": warnings, "stats": stats})
            for rel in fixed:
                print("اتعمل الناقص:", rel)
            for w in warnings:
                print("تحذير:", w)
            if problems:
                for prob in problems:
                    print("مشكلة:", prob, file=sys.stderr)
                return 1
            print(f"المشروع سليم: شجرة كاملة، {stats.get('sahl_files', 0)} ملف سهل، "
                  f"{stats.get('loaded_files', 0)} محمل، {stats.get('pages', 0)} صفحة، "
                  f"{stats.get('dependencies', 0)} تبعية "
                  f"(~{stats.get('deps_approx_mb', 0)}MB)")
        elif args.cmd == "all":
            problems, warnings, stats = _doctor_all(args.file)
            for w in warnings:
                print("تحذير:", w)
            if problems:
                for prob in problems:
                    print("مشكلة:", prob, file=sys.stderr)
                return 1
            print(f"doctor: سليم ({stats.get('sahl_files', 0)} ملف سهل، "
                  f"{stats.get('dependencies', 0)} تبعية)")
            if args.full:
                if _lint(args.file):
                    return 1
                if _test(args.file):
                    return 1
            _target, program, errors = check_target(args.file)
            if errors:
                for e in errors:
                    print("خطأ دلالي:", e, file=sys.stderr)
                return 1
            print(f"check: سليم ({len(program.files)} ملف محمل)")
            if not args.no_build:
                build_apk(args.file, args.out, fetch_deps=args.fetch_deps,
                          offline=args.offline)
        elif args.cmd == "build":
            cache = None
            key = f"out={os.path.abspath(args.out)}|package={args.package or ''}"
            if args.incremental:
                from .cache import BuildCache, format_plan
                cache = BuildCache(args.file)
                plan = cache.plan("build", key=key, outputs=[args.out])
                print(format_plan("build", plan))
                if plan["fresh"]:
                    print(f"البناء ثابت: {args.out} موجود والمصادر ماتغيرتش")
                    return 0
            build_apk(args.file, args.out, args.package,
                      fetch_deps=args.fetch_deps, offline=args.offline)
            if cache is not None:
                cache.record("build", key=key, outputs=[args.out])
        elif args.cmd == "release":
            from .release import main_release
            return main_release(args)
        elif args.cmd == "export":
            export_project(args.file, args.out)
        elif args.cmd == "deps":
            if args.json and not args.fetch and not args.preset:
                if args.catalog:
                    return _emit_json({"ok": True, "command": "deps catalog",
                                       "catalog": {k: CATALOG[k] for k in
                                                   sorted(CATALOG)}})
                if args.presets:
                    return _emit_json({"ok": True, "command": "deps presets",
                                       "presets": PRESETS})
                if not args.file or not os.path.isdir(args.file):
                    return _emit_json({"ok": False, "command": "deps",
                                       "error": "deps محتاجة مجلد مشروع فيه sahl.json"})
                report = load_project_deps(args.file)
                cached = {c["coordinate"]: c
                          for c in cache_status(report, args.file)}
                return _emit_json({
                    "ok": not report.errors, "command": "deps",
                    "project": args.file,
                    "dependencies": [
                        {"name": d.name, "kind": d.kind,
                         "coordinate": d.coordinate, "path": d.path,
                         "url": d.url, "license": d.license,
                         "approx_mb": d.approx_mb,
                         "cached": cached.get(d.coordinate, {}).get(
                             "cached") if d.kind == "maven" else None}
                        for d in report.dependencies],
                    "repositories": report.repositories,
                    "approx_mb": report.approx_mb,
                    "offline_cache": offline_cache_dir(args.file),
                    "warnings": report.warnings,
                    "errors": report.errors})
            return _deps(args.file, catalog=args.catalog, fetch=args.fetch,
                         presets=args.presets, preset=args.preset)
        elif args.cmd == "lock":
            if not os.path.isdir(args.file):
                print("lock محتاجة مجلد مشروع فيه sahl.json", file=sys.stderr)
                return 1
            # قفل من الكاش الحالي (من غير شبكة): البصمات الموجودة تتسجل
            resolved = resolve_dependencies(args.file, fetch=False,
                                            missing_ok=True)
            out, lock = write_lock(args.file, resolved=resolved)
            print(f"اتقفلت {len(lock['dependencies'])} تبعية في {out} "
                  f"(حجم تقريبي {lock['approx_total_mb']}MB)")
        elif args.cmd == "sbom":
            if not os.path.isdir(args.file):
                print("sbom محتاجة مجلد مشروع فيه sahl.json", file=sys.stderr)
                return 1
            from .native_security import write_sbom
            out, sbom = write_sbom(args.file, args.out)
            print(f"SBOM: {out} — {len(sbom['components'])} مكوّن "
                  f"(CycloneDX {sbom['specVersion']})")
        elif args.cmd == "secrets":
            from .wave22_security import scan_secrets
            findings = scan_secrets(args.file)
            high = [f for f in findings if f["خطورة"] == "عالي"]
            if args.json:
                return _emit_json({"ok": not high, "command": "secrets",
                                   "target": args.file,
                                   "findings": findings})
            if not findings:
                print("مسح الأسرار: نضيف — مفيش أسرار مكتوبة ملقاة")
            for f in findings:
                print(f"{f['خطورة']}: {f['ملف']}:{f['سطر']} {f['نوع']}")
            return 1 if high else 0
        elif args.cmd == "keystore":
            from .release import generate_keystore, keystore_info
            if args.keystore_cmd == "create":
                path = generate_keystore(args.keystore, args.alias,
                                         dname=args.dname)
                print(f"اتولد keystore إنتاجي: {path} "
                      f"(alias {args.alias}) — احفظه وكلمة سره بره المشروع")
            info = keystore_info(args.keystore, args.alias)
            if args.json:
                return _emit_json({"ok": True, "command": "keystore",
                                   **info})
            for k, v in info.items():
                print(f"{k}: {v}")
            if info.get("is_debug_key"):
                print("تحذير: ده مفتاح debug — مش صالح لنشر إنتاجي")
        elif args.cmd == "apk-audit":
            import importlib.util
            tool = os.path.join(os.path.dirname(os.path.dirname(
                os.path.abspath(__file__))), "tools", "audit_apks.py")
            spec = importlib.util.spec_from_file_location(
                "sahl_audit_apks", tool)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            argv = list(args.paths)
            if args.json:
                argv.append("--json")
            if args.markdown:
                argv.append("--markdown")
            if args.strict:
                argv.append("--strict")
            return mod.main(argv)
        elif args.cmd == "fmt":
            if args.diff:
                from .tools import format_diff
                diff = format_diff(args.file)
                if args.json:
                    return _emit_json({"ok": not diff, "command": "fmt",
                                       "target": args.file, "diff": diff})
                if diff:
                    print(diff, end="")
                    return 1
                print("كل الملفات منسقة")
            else:
                changed = format_target(args.file, check=args.check)
                if args.json:
                    return _emit_json({
                        "ok": not (args.check and changed),
                        "command": "fmt", "target": args.file,
                        "check": args.check, "changed": changed})
                for path in changed:
                    print(("محتاج تنسيق: " if args.check else "اتنسق: ") + path)
                if not changed:
                    print("كل الملفات منسقة")
                elif args.check:
                    return 1
                else:
                    print(f"fmt: اتنسق {len(changed)} ملف")
        elif args.cmd == "lint":
            fixed = []
            if args.fix:
                from .tools import fix_target
                fixed = fix_target(args.file)
            issues = lint_target(args.file)
            errors = sum(1 for i in issues if i.severity == "error")
            warnings = sum(1 for i in issues if i.severity == "warning")
            ok = not errors and not (args.strict and warnings)
            if args.json:
                return _emit_json({
                    "ok": ok, "command": "lint", "target": args.file,
                    "strict": args.strict, "fixed": fixed,
                    "counts": {"errors": errors, "warnings": warnings,
                               "info": len(issues) - errors - warnings},
                    "issues": [{"file": i.file, "line": i.line,
                                "code": i.code, "severity": i.severity,
                                "message": i.message} for i in issues]})
            for item in fixed:
                print(f"اتصلح: {item['file']} ({'، '.join(item['codes'])})")
            for issue in issues:
                print(issue)
            print(f"lint: {errors} خطأ، {warnings} تحذير، "
                  f"{len(issues) - errors - warnings} ملحوظة")
            return 0 if ok else 1
        elif args.cmd == "review":
            from .tools import iter_sahl_files
            from .wave_m import format_diagnostic, review_report
            reports = []
            for path in iter_sahl_files(args.file):
                with open(path, encoding="utf-8") as fh:
                    reports.append((path, review_report(
                        fh.read(), filename=path)))
            errors = sum(r["counts"]["error"] for _p, r in reports)
            warnings = sum(r["counts"]["warning"] for _p, r in reports)
            infos = sum(r["counts"]["info"] for _p, r in reports)
            ok = not errors and not (args.strict and warnings)
            if args.json:
                return _emit_json({
                    "ok": ok, "command": "review", "target": args.file,
                    "strict": args.strict,
                    "counts": {"errors": errors, "warnings": warnings,
                               "info": infos},
                    "files": [r for _p, r in reports]})
            for path, report in reports:
                with open(path, encoding="utf-8") as fh:
                    source = fh.read()
                for diag in report["diagnostics"]:
                    from .wave_m import Diagnostic
                    print(format_diagnostic(source, Diagnostic(
                        diag["code"], diag["severity"], diag["line"],
                        diag["message"], diag["hint"],
                        column=diag["column"], filename=path)))
                m = report["metrics"]
                print(f"{path}: {m['lines']} سطر، "
                      f"{m['statements']} جملة، {m['functions']} دالة، "
                      f"أعمق تداخل {m['max_depth']}")
            print(f"review: {errors} خطأ، {warnings} تحذير، "
                  f"{infos} ملحوظة في {len(reports)} ملف")
            return 0 if ok else 1
        elif args.cmd == "test":
            if args.json:
                results = run_project_tests(args.file)
                failed = [r for r in results if not r["ok"]]
                return _emit_json({
                    "ok": bool(results) and not failed, "command": "test",
                    "target": args.file, "total": len(results),
                    "passed": len(results) - len(failed),
                    "results": results})
            return _test(args.file)
        elif args.cmd == "cache":
            from .cache import BuildCache
            cache = BuildCache(args.file)
            if args.cache_cmd == "status":
                report = cache.status()
            elif args.cache_cmd == "prune":
                removed = cache.prune(max_age_days=args.max_age_days)
                report = dict(cache.status(), command="cache prune",
                              removed=removed)
            else:
                cache.invalidate()
                report = dict(cache.status(), command="cache clean",
                              removed="all")
            if args.json:
                return _emit_json(report)
            print(f"الكاش: {report['cache_dir']} ({report['bytes']} بايت، "
                  f"إصدار {report['version']})")
            for step in report["steps"]:
                print(f"  {step['step']}: {step['sources']} مصدر، "
                      f"منذ {step['age_seconds']} ثانية")
            if report.get("removed"):
                print("اتشال:", report["removed"])
            return 0
        elif args.cmd in ("health", "audit", "metrics", "deadcode",
                          "duplicates", "security", "a11y", "i18n",
                          "size", "bench"):
            from .wave12_tools import cli_main as _wave12_cli
            _argv = [args.cmd, args.target]
            if args.json:
                _argv.append("--json")
            if args.quick:
                _argv.append("--quick")
            if args.fail_under is not None:
                _argv += ["--fail-under", str(args.fail_under)]
            return _wave12_cli(_argv)
    except SahlError as e:
        if getattr(args, "json", False):
            return _emit_json({"ok": False, "command": args.cmd,
                               "error": str(e),
                               "line": getattr(e, "line", None),
                               "file": getattr(e, "filename", None)})
        print("خطأ في سهل:", e, file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        if getattr(args, "json", False):
            return _emit_json({"ok": False, "command": args.cmd,
                               "error": f"الملف مش موجود: {e.filename}"})
        print(f"الملف مش موجود: {e.filename}", file=sys.stderr)
        return 1
    return 0



from .interpreter import interpreter_main  # noqa: E402,F401  (توافق)
