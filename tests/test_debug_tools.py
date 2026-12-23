#!/usr/bin/env python3
# اختبارات موجة 4: مصحح + محلل أداء + تغطية + حزم محلية + ثبات المنسق
# شغلها: python3 tests/test_debug_tools.py
import io
import json
import os
import sys
import tempfile
import zipfile
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import tools as T
from sahl_lang.cli import main as cli_main
from sahl_lang.debug_tools import (DebuggerQuit, SahlDebugger,
                                   coverage_target, debug_file,
                                   format_coverage, format_profile,
                                   profile_file, profile_source)
from sahl_lang.errors import SahlError
from sahl_lang.packages import add_package, publish_package, read_package

passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


def eq(got, want):
    assert got == want, f"expected {want!r} got {got!r}"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


SRC = """متغير س = 5
دالة ضعف(ن) {
    متغير نتيجة = ن * 2
    رجع نتيجة
}
متغير ص = ضعف(س)
اطبع ص
"""

# ---------- المصحح ----------


def _debug_breakpoint_vars_print_bt():
    out = io.StringIO()
    dbg = SahlDebugger(
        breakpoints=[4],
        stdin=io.StringIO("vars\nprint نتيجة\nprint نتيجة + 1\n"
                          "backtrace\ncontinue\n"),
        stdout=out)
    dbg.run_source(SRC, filename="t.sahl")
    text = out.getvalue()
    eq(dbg.pauses, [("t.sahl", 4)])
    assert "ن = 5" in text and "نتيجة = 10" in text, text
    assert "نتيجة + 1 = 11" in text, text
    assert "في دالة «ضعف»" in text and "t.sahl:6" in text, text
    assert text.rstrip().endswith("10"), text
check("مصحح: نقطة توقف + vars/print/تعبير/backtrace", _debug_breakpoint_vars_print_bt)


def _debug_step_next():
    out = io.StringIO()
    dbg = SahlDebugger(
        breakpoints=[6],
        stdin=io.StringIO("step\ncontinue\n"), stdout=out)
    dbg.run_source(SRC, filename="t.sahl")
    # step من سطر النداء يدخل جسم الدالة (سطر 3)
    eq([line for _f, line in dbg.pauses], [6, 3])
    out = io.StringIO()
    dbg = SahlDebugger(
        breakpoints=[6],
        stdin=io.StringIO("next\nvars\ncontinue\n"), stdout=out)
    dbg.run_source(SRC, filename="t.sahl")
    # next يتخطى الدالة ويقف عند السطر اللي بعده وص محسوبة
    eq([line for _f, line in dbg.pauses], [6, 7])
    assert "ص = 10" in out.getvalue(), out.getvalue()
check("مصحح: step يدخل الدالة وnext يتخطاها", _debug_step_next)


def _debug_loop_breakpoint_and_quit():
    src = ("متغير مجموع = 0\n"
           "كرر ع في مدى(3) {\n"
           "    مجموع = مجموع + ع\n"
           "}\n"
           "اطبع مجموع\n")
    out = io.StringIO()
    dbg = SahlDebugger(breakpoints=[3],
                       stdin=io.StringIO("continue\ncontinue\ncontinue\n"),
                       stdout=out)
    dbg.run_source(src, filename="loop.sahl")
    eq(len(dbg.pauses), 3)          # كل لفة توقف من جديد
    assert out.getvalue().rstrip().endswith("3"), out.getvalue()
    # quit يوقف قبل ما البرنامج يكمل
    out = io.StringIO()
    dbg = SahlDebugger(breakpoints=[3], stdin=io.StringIO("quit\n"),
                       stdout=out)
    try:
        dbg.run_source(src, filename="loop.sahl")
        raise AssertionError("quit لازم يرفع DebuggerQuit")
    except DebuggerQuit:
        pass
    assert "اطبع" not in out.getvalue() and "\n3" not in out.getvalue()
    # EOF على stdin = استمرار للنهاية من غير تعليق
    out = io.StringIO()
    SahlDebugger(breakpoints=[3], stdin=io.StringIO(""),
                 stdout=out).run_source(src, filename="loop.sahl")
    assert out.getvalue().rstrip().endswith("3"), out.getvalue()
check("مصحح: نقطة توقف في حلقة وquit وEOF", _debug_loop_breakpoint_and_quit)


def _debug_cli_and_file_scope():
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "lib.sahl"),
              "دالة ضعف(ن) {\n    رجع ن * 2\n}\n")
        main = write(os.path.join(tmp, "main.sahl"),
                     'استورد "lib.sahl"\nاطبع ضعف(21)\n')
        # نقطة سطر 2 في ملف الدخول بس — مش سطر 2 في المكتبة
        out = io.StringIO()
        dbg = SahlDebugger(breakpoints=[2],
                           stdin=io.StringIO("continue\n"), stdout=out)
        dbg.run_file(main)
        eq(dbg.pauses, [(os.path.abspath(main), 2)])
        assert "42" in out.getvalue(), out.getvalue()
        # CLI بأنبوب أوامر
        out = io.StringIO()
        old_stdin = sys.stdin
        sys.stdin = io.StringIO("vars\ncontinue\n")
        try:
            with redirect_stdout(out):
                eq(cli_main(["debug", main, "--break", "2"]), 0)
        finally:
            sys.stdin = old_stdin
        assert "توقف عند main.sahl:2" in out.getvalue(), out.getvalue()
        assert "42" in out.getvalue(), out.getvalue()
        eq(debug_file(main, breakpoints=[2],
                      stdin=io.StringIO("quit\n"), stdout=io.StringIO()),
           False)
check("مصحح: نطاق ملف الدخول وCLI", _debug_cli_and_file_scope)


# ---------- محلل الأداء ----------


def _profile_counts_and_hotspots():
    src = ("دالة ضعف(ن) {\n"
           "    رجع ن * 2\n"
           "}\n"
           "متغير مجموع = 0\n"
           "كرر ع في مدى(10) {\n"
           "    مجموع = مجموع + ضعف(ع)\n"
           "}\n"
           "اطبع مجموع\n")
    report = profile_source(src)
    fn = {f["name"]: f for f in report["functions"]}["ضعف"]
    eq(fn["calls"], 10)
    assert fn["total_ms"] >= fn["self_ms"] >= 0, fn
    assert report["total_ms"] >= 0 and report["statements"] > 20, report
    hot = report["lines"][0]
    eq(hot["count"], 10)            # سطر جسم الحلقة أو رجع
    assert hot["line"] in (2, 6), hot
    eq(report["output"], "90\n")
    text = format_profile(report)
    assert "ضعف: 10 نداء" in text and "أسطر سخنة" in text, text
check("محلل: نداءات/زمن دوال وأسطر سخنة", _profile_counts_and_hotspots)


def _profile_nested_and_cli():
    src = ("دالة داخلية(ن) { رجع ن + 1 }\n"
           "دالة خارجية(ن) { رجع داخلية(ن) * 2 }\n"
           "اطبع خارجية(20)\n")
    report = profile_source(src)
    names = {f["name"]: f for f in report["functions"]}
    eq(names["خارجية"]["calls"], 1)
    eq(names["داخلية"]["calls"], 1)
    assert names["خارجية"]["total_ms"] >= names["خارجية"]["self_ms"]
    with tempfile.TemporaryDirectory() as tmp:
        path = write(os.path.join(tmp, "a.sahl"), src)
        eq(profile_file(path)["output"], "42\n")
        out = io.StringIO()
        with redirect_stdout(out):
            eq(cli_main(["profile", path, "--json"]), 0)
        data = json.loads(out.getvalue())
        eq(data["output"], "42\n")
        assert data["functions"], data
check("محلل: دوال متداخلة وCLI JSON", _profile_nested_and_cli)


# ---------- التغطية ----------


def _make_project(tmp):
    write(os.path.join(tmp, "sahl.json"), json.dumps(
        {"name": "app", "package": "com.mostafa.app",
         "entry": "src/main.sahl", "version": "1.0.0"}))
    write(os.path.join(tmp, "src", "حساب.sahl"),
          "دالة ضعف(ن) {\n"
          "    رجع ن * 2\n"
          "}\n"
          "دالة ثلاثي(ن) {\n"
          "    رجع ن * 3\n"
          "}\n")
    write(os.path.join(tmp, "src", "main.sahl"),
          'استورد "حساب.sahl"\nاطبع ضعف(21)\n')
    write(os.path.join(tmp, "tests", "test_حساب.sahl"),
          'استورد "../src/حساب.sahl"\n'
          'لو ضعف(2) != 4 { ارمي "ضعف غلط" }\n'
          'اطبع "تمام"\n')
    return tmp


def _coverage_report():
    with tempfile.TemporaryDirectory() as tmp:
        _make_project(tmp)
        report = coverage_target(tmp)
        eq([r["ok"] for r in report["tests"]], [True])
        by_name = {os.path.basename(f["file"]): f
                   for f in report["files"]}
        lib = by_name["حساب.sahl"]
        eq(lib["missing"], [5])     # ثلاثي ماتنادت
        eq(lib["percent"], 75.0)
        assert "main.sahl" in by_name, by_name   # مصدر ماتلمسش يظهر
        assert 0 < report["percent"] < 100, report
        text = format_coverage(report, base=tmp)
        assert "التغطية الكلية" in text and "✓" in text, text
        out = io.StringIO()
        with redirect_stdout(out):
            eq(cli_main(["coverage", tmp]), 0)
        assert "75.0%" in out.getvalue(), out.getvalue()
        # عتبة أعلى من الفعلي تفشل
        with redirect_stdout(io.StringIO()), \
                redirect_stderr(io.StringIO()):
            eq(cli_main(["coverage", tmp, "--fail-under", "99"]), 1)
check("تغطية: أسطر فايتة ونسبة و--fail-under", _coverage_report)


def _coverage_failing_test_and_none():
    with tempfile.TemporaryDirectory() as tmp:
        _make_project(tmp)
        write(os.path.join(tmp, "tests", "test_فاشل.sahl"),
              'ارمي "فشل مقصود"\n')
        report = coverage_target(tmp)
        eq(sorted(r["ok"] for r in report["tests"]), [False, True])
        with redirect_stdout(io.StringIO()):
            eq(cli_main(["coverage", tmp]), 1)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            coverage_target(tmp)
            raise AssertionError("من غير اختبارات لازم يفشل")
        except SahlError as e:
            assert "مفيش اختبارات" in str(e), e
check("تغطية: اختبار فاشل ومفيش اختبارات", _coverage_failing_test_and_none)


# ---------- الحزم المحلية ----------


def _publish_and_add():
    with tempfile.TemporaryDirectory() as tmp:
        lib = os.path.join(tmp, "حسابيات")
        write(os.path.join(lib, "main.sahl"),
              "دالة ضعف(ن) {\n    رجع ن * 2\n}\n")
        write(os.path.join(lib, "مساعد.sahl"),
              "دالة زود(ن) {\n    رجع ن + 1\n}\n")
        write(os.path.join(lib, "README.md"), "# حسابيات\n")
        pkg = os.path.join(tmp, "حسابيات.sahlpkg")
        out, manifest = publish_package(lib, out=pkg, name="حسابيات",
                                        version="1.2.0")
        eq(out, pkg)
        eq(manifest["entry"], "main.sahl")
        eq(sorted(f["path"] for f in manifest["files"]),
           ["README.md", "main.sahl", "مساعد.sahl"])
        assert all(len(f["sha256"]) == 64 for f in manifest["files"])
        eq(read_package(pkg)["name"], "حسابيات")
        # نشر حتمي: نفس المدخلات = نفس البايتات
        pkg2 = os.path.join(tmp, "again.sahlpkg")
        publish_package(lib, out=pkg2, name="حسابيات", version="1.2.0")
        eq(open(pkg, "rb").read(), open(pkg2, "rb").read())

        app = os.path.join(tmp, "app")
        write(os.path.join(app, "sahl.json"), json.dumps(
            {"name": "app", "package": "com.mostafa.app",
             "entry": "src/main.sahl", "version": "1.0.0"}))
        write(os.path.join(app, "src", "main.sahl"),
              'استورد "libs/حسابيات"\nاطبع ضعف(21)\n')
        added = add_package(pkg, app)
        eq(added["import_line"], 'استورد "libs/حسابيات"')
        assert os.path.isfile(os.path.join(
            app, "libs", "حسابيات", "sahl-package.json"))
        config = json.load(open(os.path.join(app, "sahl.json"),
                                encoding="utf-8"))
        eq(config["packages"]["حسابيات"]["version"], "1.2.0")
        eq(config["name"], "app")   # باقي الإعدادات محفوظة
        # الاستيراد شغال من src/ والمشروع سليم دلالياً
        out = io.StringIO()
        with redirect_stdout(out):
            eq(cli_main(["run", app]), 0)
        eq(out.getvalue(), "42\n")
        with redirect_stdout(io.StringIO()):
            eq(cli_main(["check", app]), 0)
check("حزم: publish حتمي + add في libs + استورد", _publish_and_add)


def _publish_single_file_and_cli():
    with tempfile.TemporaryDirectory() as tmp:
        single = write(os.path.join(tmp, "أدوات.sahl"),
                       "دالة ضعف(ن) { رجع ن * 2 }\n")
        out = io.StringIO()
        with redirect_stdout(out):
            eq(cli_main(["publish", single, "-o",
                         os.path.join(tmp, "أدوات.sahlpkg"),
                         "--version", "0.1.0"]), 0)
        assert "اتحزمت مكتبة" in out.getvalue(), out.getvalue()
        manifest = read_package(os.path.join(tmp, "أدوات.sahlpkg"))
        eq(manifest["name"], "أدوات")
        eq(manifest["entry"], "أدوات.sahl")
        app = os.path.join(tmp, "app")
        os.makedirs(app)
        out = io.StringIO()
        with redirect_stdout(out):
            eq(cli_main(["add", os.path.join(tmp, "أدوات.sahlpkg"),
                         app]), 0)
        assert 'استورد "libs/أدوات"' in out.getvalue(), out.getvalue()
check("حزم: ملف واحد وCLI publish/add", _publish_single_file_and_cli)


def _package_tamper_and_bad_input():
    with tempfile.TemporaryDirectory() as tmp:
        lib = os.path.join(tmp, "lib")
        write(os.path.join(lib, "main.sahl"), "دالة ضعف(ن) { رجع ن * 2 }\n")
        pkg = os.path.join(tmp, "lib.sahlpkg")
        publish_package(lib, out=pkg, name="lib", version="1.0.0")
        # تعديل ملف جوه الحزمة بعد النشر = بصمة بايظة
        tampered = os.path.join(tmp, "tampered.sahlpkg")
        with zipfile.ZipFile(pkg) as zin, \
                zipfile.ZipFile(tampered, "w") as zout:
            for item in zin.namelist():
                data = zin.read(item)
                if item == "main.sahl":
                    data = "دالة ضعف(ن) { رجع ن * 3 }\n".encode("utf-8")
                zout.writestr(item, data)
        try:
            add_package(tampered, tmp)
            raise AssertionError("حزمة متعدلة لازم تترفض")
        except SahlError as e:
            assert "بصمة" in str(e), e
        # مدخلات غلط
        for fn in (lambda: publish_package(lib, name="a/b"),
                   lambda: publish_package(lib, name="lib",
                                           version="واحد"),
                   lambda: publish_package(os.path.join(tmp, "مفيش")),
                   lambda: read_package(os.path.join(tmp, "مفيش.sahlpkg"))):
            try:
                fn()
                raise AssertionError("مدخل غلط لازم يفشل")
            except SahlError:
                pass
        broken = write(os.path.join(tmp, "broken.sahl"), "دالة ( {\n")
        try:
            publish_package(broken)
            raise AssertionError("مصدر مكسور مايتنشرش")
        except SahlError:
            pass
check("حزم: رفض التعديل والمدخلات الغلط", _package_tamper_and_bad_input)


# ---------- ثبات المنسق على كل الأمثلة ----------


def _fmt_idempotent_all_examples():
    files = T.iter_sahl_files(os.path.join(ROOT, "examples"))
    assert len(files) >= 100, len(files)
    bad = []
    for path in files:
        source = open(path, encoding="utf-8").read()
        once = T.format_source(source)
        if T.format_source(once) != once:
            bad.append(os.path.relpath(path, ROOT))
    eq(bad, [])
check("منسق: idempotent على كل ملفات examples", _fmt_idempotent_all_examples)


print(f"\n{passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
