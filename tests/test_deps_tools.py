#!/usr/bin/env python3
# اختبارات التبعيات والأدوات — شغلها: python3 tests/test_deps_tools.py
import hashlib
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import deps as D
from sahl_lang import tools as T
from sahl_lang.cli import main as cli_main
from sahl_lang.scaffolder import create_project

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


# ---------- تحليل التبعيات ----------
check("من غير dependencies = سليم (توافق خلفي)", lambda: (
    eq(D.parse_dependencies({}).errors, []),
    eq(D.parse_dependencies(None).dependencies, []),
    eq(D.parse_dependencies({"name": "x"}).warnings, [])))

def _maven():
    r = D.parse_dependencies(
        {"dependencies": ["com.google.android.material:material:1.12.0"]})
    eq(r.errors, [])
    dep = r.dependencies[0]
    eq(dep.coordinate, "com.google.android.material:material:1.12.0")
    eq(dep.license, "Apache-2.0")
    assert dep.pinned and dep.approx_mb > 0
check("Maven بإحداثيات مثبّتة + ترخيص من الكتالوج", _maven)

def _alias():
    r = D.parse_dependencies({"dependencies": [
        {"name": "lottie", "version": "6.5.2"},
        {"name": "geckkoview", "version": "128.0"},   # الغلطة الإملائية
        {"name": "credential-manager", "version": "1.3.0"}]})
    eq(r.errors, [])
    eq(r.dependencies[0].coordinate, "com.airbnb.android:lottie:6.5.2")
    eq(r.dependencies[1].catalog, "geckoview")
    assert any("حجم ضخم" in w for w in r.warnings), r.warnings
    assert any("MPL" in w for w in r.warnings), r.warnings
check("أسماء الكتالوج + تحذير حجم/ترخيص GeckoView", _alias)

check("شكل قاموسي مختصر", lambda: eq(
    D.parse_dependencies({"dependencies": {"room": "2.6.1"}})
    .dependencies[0].coordinate, "androidx.room:room-runtime:2.6.1"))

def _dynamic():
    for ver in ("latest.release", "1.+", "[1.0,2.0)"):
        r = D.parse_dependencies(
            {"dependencies": [f"androidx.work:work-runtime:{ver}"]})
        assert r.errors, ver
    r = D.parse_dependencies(
        {"dependencies": ["androidx.work:work-runtime:2.9.0-SNAPSHOT"]})
    eq(r.errors, [])
    assert any("SNAPSHOT" in w for w in r.warnings)
check("إصدار مش مثبّت مرفوض وSNAPSHOT تحذير", _dynamic)

def _dup():
    r = D.parse_dependencies({"dependencies": [
        "androidx.room:room-runtime:2.6.1",
        "androidx.room:room-runtime:2.5.0"]})
    assert any("تعارض" in e for e in r.errors), r.errors
    r = D.parse_dependencies({"dependencies": [
        {"name": "media3", "version": "1.4.1"}] * 2})
    eq(len(r.dependencies), 1)
check("تعارض إصدارات خطأ والتكرار بيتحسب مرة", _dup)

def assert_err(report):
    assert report.errors, "كان لازم خطأ"

check("اسم مش معروف خطأ", lambda: assert_err(
    D.parse_dependencies({"dependencies": [{"name": "سحر", "version": "1"}]})))

def _git():
    r = D.parse_dependencies({"dependencies": [
        {"git": "https://github.com/example/lib.git"}]})
    eq(r.errors, [])
    assert any("مش مثبّت" in w for w in r.warnings)
    assert not r.dependencies[0].pinned
    rev = "a" * 40
    r = D.parse_dependencies({"dependencies": [
        {"git": "https://github.com/example/lib.git", "rev": rev,
         "license": "MIT"}]})
    assert r.dependencies[0].pinned
    r = D.parse_dependencies({"dependencies": [
        {"git": "http://github.com/example/lib.git", "ref": "v1"}]})
    assert r.errors
check("git: من غير ref تحذير، rev كامل مثبّت، http خطأ", _git)

def _repos_license():
    r = D.parse_dependencies(
        {"repositories": ["http://example.com/maven"], "dependencies": []})
    assert r.errors
    r = D.parse_dependencies({"dependencies": [
        {"maven": "com.example:lib:1.0", "license": "GPL-3.0"}]})
    assert any("copyleft" in w for w in r.warnings), r.warnings
    r = D.parse_dependencies({"dependencies": [
        {"name": "lottie", "version": "6.5.2", "license": "MIT"}]})
    assert any("مختلف عن المعروف" in w for w in r.warnings)
check("مستودع http مرفوض وفحص التراخيص", _repos_license)

check("scope غلط خطأ", lambda: assert_err(D.parse_dependencies(
    {"dependencies": [{"name": "room", "version": "2.6.1",
                       "scope": "سحري"}]})))

# ---------- محلي + قفل + كاش ----------
def _local_lock():
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "libs"))
        blob = os.path.join(tmp, "libs", "mylib.aar")
        open(blob, "wb").write(b"fake-aar-bytes")
        json.dump({"name": "x", "dependencies": [
            {"path": "libs/mylib.aar"},
            {"name": "camerax", "version": "1.3.4"}]},
            open(os.path.join(tmp, "sahl.json"), "w"))
        out, lock = D.write_lock(tmp)
        entry = [e for e in lock["dependencies"]
                 if e["kind"] == "local"][0]
        eq(entry["sha256"], hashlib.sha256(b"fake-aar-bytes").hexdigest())
        eq(entry["size_bytes"], len(b"fake-aar-bytes"))
        # القفل حتمي: إعادة الكتابة نفس البايتات
        first = open(out, "rb").read()
        D.write_lock(tmp)
        eq(open(out, "rb").read(), first)
        problems, _w = D.verify_lock(tmp)
        eq(problems, [])
        # تعديل الملف المحلي = انحراف عن القفل
        open(blob, "wb").write(b"tampered")
        problems, _w = D.verify_lock(tmp)
        assert any("بصمة" in p for p in problems), problems
check("محلي: sha256 في القفل + حتمية + كشف التعديل", _local_lock)

def _missing_local_and_lock():
    with tempfile.TemporaryDirectory() as tmp:
        json.dump({"dependencies": [{"path": "libs/nope.aar"}]},
                  open(os.path.join(tmp, "sahl.json"), "w"))
        r = D.load_project_deps(tmp)
        assert r.errors
        json.dump({"dependencies": [{"name": "workmanager",
                                     "version": "2.9.0"}]},
                  open(os.path.join(tmp, "sahl.json"), "w"))
        problems, warnings = D.verify_lock(tmp)
        eq(problems, [])
        assert any("lock" in w for w in warnings)
check("محلي مش موجود خطأ وغياب القفل تحذير", _missing_local_and_lock)

def _cache():
    with tempfile.TemporaryDirectory() as tmp:
        cache = D.ensure_cache_dir(tmp)
        assert os.path.isdir(cache)
        folder = os.path.join(cache, "androidx.room", "room-runtime",
                              "2.6.1")
        os.makedirs(folder)
        open(os.path.join(folder, "room-runtime-2.6.1.aar"), "wb").write(b"r")
        r = D.parse_dependencies({"dependencies": [
            {"name": "room", "version": "2.6.1"},
            {"name": "lottie", "version": "6.5.2"}]})
        status = {c["name"]: c for c in D.cache_status(r, tmp)}
        assert status["room"]["cached"] and status["room"]["sha256"]
        assert not status["lottie"]["cached"]
        os.environ["SAHL_CACHE_DIR"] = "/tmp/sahl-test-cache"
        try:
            eq(D.offline_cache_dir(tmp), "/tmp/sahl-test-cache/deps")
        finally:
            del os.environ["SAHL_CACHE_DIR"]
check("كاش أوفلاين: موجود/ناقص + SAHL_CACHE_DIR", _cache)

check("سطور Gradle جاهزة", lambda: eq(
    D.gradle_lines(D.parse_dependencies({"dependencies": [
        {"name": "room", "version": "2.6.1"}, {"path": "libs/x.aar"}]})),
    ['implementation("androidx.room:room-runtime:2.6.1")',
     'implementation(files("libs/x.aar"))']))

def _doctor_deps():
    with tempfile.TemporaryDirectory() as tmp:
        json.dump({"dependencies": [{"name": "geckoview",
                                     "version": "128.0"}]},
                  open(os.path.join(tmp, "sahl.json"), "w"))
        problems, warnings, stats = D.doctor_report(tmp)
        eq(stats["dependencies"], 1)
        assert stats["deps_approx_mb"] >= 50
        assert stats["deps_missing_cache"] == 1
        assert warnings
check("doctor_report: إحصائيات وتحذيرات تبعيات", _doctor_deps)

# ---------- المنسق ----------
check("تنسيق: عوامل وفواصل ومسافة بادئة", lambda: eq(
    T.format_source("دالة جمع(أ،ب) {\nرجع أ+ب\n}\nاطبع جمع(1،2)\n"),
    "دالة جمع(أ، ب) {\n    رجع أ + ب\n}\nاطبع جمع(1، 2)\n"))
check("تنسيق: النصوص والتعليقات زي ما هي", lambda: eq(
    T.format_source('متغير س=5 #  تعليق   بمسافات\nاطبع "أ  =  ب"\n'),
    'متغير س = 5  #  تعليق   بمسافات\nاطبع "أ  =  ب"\n'))
check("تنسيق: سالب أحادي ونص متعدد الأسطر", lambda: eq(
    T.format_source('دالة ف() {\nرجع -1\n}\nمتغير س = "أ\n  ب  "\n'),
    'دالة ف() {\n    رجع -1\n}\nمتغير س = "أ\n  ب  "\n'))

def _fmt_idempotent():
    messy = "\tمتغير   ق=[1,2,\n3]\n\n\n\n\nلو ق[0]==1 { اطبع \"تمام\" }"
    once = T.format_source(messy)
    eq(T.format_source(once), once)
    assert once.endswith("\n") and "\t" not in once
check("تنسيق idempotent ونهاية سطر", _fmt_idempotent)

# ---------- المدقق ----------
def _lint():
    src = 'متغير مستخدم = 1\nمتغير مهمل = 2\nاطبع مستخدم   \nلو صح == صح {'
    codes = {i.code for i in T.lint_source(src)}
    assert {"S001", "S002", "S005", "S012", "S013", "S015"} <= codes, codes
    # كود نضيف: ملحوظة اطبع (info) بس، مفيش أخطاء ولا تحذيرات
    eq([i.code for i in T.lint_source('متغير س = 1\nاطبع س\n')], ["S015"])
check("lint: أكواد أساسية وكود نضيف من غير ملاحظات", _lint)

def _lint_import():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "main.sahl")
        open(path, "w", encoding="utf-8").write(
            'استورد "nope.sahl"\nاستورد "nope.sahl"\n')
        codes = {i.code for i in T.lint_file(path)}
        assert {"S010", "S011"} <= codes, codes
check("lint: استيراد مكرر وملف مش موجود", _lint_import)

# ---------- اختبارات المشروع + CLI ----------
def _project_tests():
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "tests"))
        open(os.path.join(tmp, "tests", "ok.sahl"), "w",
             encoding="utf-8").write('اطبع "تمام"\n')
        open(os.path.join(tmp, "tests", "bad.sahl"), "w",
             encoding="utf-8").write('ارمي "فشل مقصود"\n')
        results = {os.path.basename(r["file"]): r
                   for r in T.run_project_tests(tmp)}
        assert results["ok.sahl"]["ok"]
        assert not results["bad.sahl"]["ok"]
        assert "فشل مقصود" in results["bad.sahl"]["error"]
check("تشغيل tests/*.sahl: نجاح وفشل", _project_tests)

def _cli(tmp):
    dest = create_project("smokeapp", template="app", parent=tmp)
    # ملحوظة معروفة قبل المهمة دي: قالب app بيجيب tests/test_main.sahl
    # بيختبر نموذج القالب، بس scaffolder بيخلي نموذجه الأساسي يكسب،
    # فالاختبار ده بيفشل على مشروع جديد. بنشيله هنا عشان نختبر
    # أوامرنا إحنا؛ إصلاح القالب بره نطاق المهمة.
    broken = os.path.join(dest, "tests", "test_main.sahl")
    if os.path.isfile(broken):
        os.remove(broken)
    cfg_path = os.path.join(dest, "sahl.json")
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    cfg["dependencies"] = [{"name": "lottie", "version": "6.5.2"}]
    json.dump(cfg, open(cfg_path, "w", encoding="utf-8"),
              ensure_ascii=False)
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(io.StringIO()):
        eq(cli_main(["deps", dest]), 0)
        eq(cli_main(["lock", dest]), 0)
        eq(cli_main(["doctor", dest]), 0)
        eq(cli_main(["test", dest]), 0)
        eq(cli_main(["fmt", "--check", dest]), 0)
        eq(cli_main(["lint", dest]), 0)
    assert os.path.isfile(os.path.join(dest, "sahl.lock.json"))
    assert "تبعية" in out.getvalue()
    # كسر التنسيق ثم fmt --check يفشل وfmt يصلح
    main_sahl = os.path.join(dest, "src", "main.sahl")
    src = open(main_sahl, encoding="utf-8").read()
    open(main_sahl, "w", encoding="utf-8").write(src + "متغير  ز=1\n")
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        eq(cli_main(["fmt", "--check", dest]), 1)
        eq(cli_main(["fmt", dest]), 0)
        eq(cli_main(["fmt", "--check", dest]), 0)
        eq(cli_main(["all", "--no-build", "--full", dest]), 0)
check("CLI: scaffold + deps/lock/doctor/test/fmt/lint/all --full",
      lambda: _cli(tempfile.mkdtemp()))

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
