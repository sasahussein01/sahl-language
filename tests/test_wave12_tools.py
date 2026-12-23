#!/usr/bin/env python3
# اختبارات wave1.2 Track C: صحة/مقاييس/ميت/تكرار/أمان/وصول/i18n/
# صلاحيات/أصول/تبعيات/حجم/قياسات/محلل — بمشاريع مؤقتة بس.
# شغلها: python3 tests/test_wave12_tools.py
# قياس Java المولّدة الكامل (javac) اختياري: SAHL_WAVE12_JAVA_BENCH=1
import io
import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import wave12_tools as W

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


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(text, bytes) else "w"
    with open(path, mode, **({} if mode == "wb" else
                             {"encoding": "utf-8"})) as f:
        f.write(text)
    return path


def project(root, main, config=None, extra=None):
    cfg = {"name": "تست", "package": "com.mostafa.test",
           "entry": "src/main.sahl", "version": "1.0.0",
           "permissions": []}
    if config:
        cfg.update(config)
    write(root, "sahl.json", json.dumps(cfg, ensure_ascii=False))
    write(root, "src/main.sahl", main)
    for rel, text in (extra or {}).items():
        write(root, rel, text)
    return root


MAIN = '''# مشروع تست
استورد رياضيات
استورد نصوص
استورد "util.sahl"
# TODO: راجع الحساب
دالة احسب(أ، ب) {
    لو أ > 0 و ب > 0 { رجع أ + ب }
    ولا لو أ < 0 { رجع 0 }
    رجع جذر(أ)
}
دالة ميتة_خالص() {
    رجع 42
}
صنف حساب {
    دالة اودع(مبلغ) { رجع مبلغ }
    دالة طريقة_ميتة() { رجع 1 }
}
تطبيق "تست" {
    صلاحية "كاميرا"
    عنوان "أهلا"
    زر "احسب" ايقونة "add" {
        متغير ن = احسب(1، 2)
        اهتز(30)
    }
    زر "" ايقونة "delete" {
        متغير س = مساعد()
    }
    متغير ح = حقل_ادخال("")
}
'''


def _metrics_and_dead():
    with tempfile.TemporaryDirectory() as root:
        project(root, MAIN, extra={
            "src/util.sahl": "دالة مساعد() { رجع 1 }\n"
                             "دالة مساعد_ميت() { رجع 2 }\n"})
        m = W.code_metrics(root)
        assert m["totals"]["files"] == 2, m["totals"]
        assert m["totals"]["functions"] >= 5
        assert m["totals"]["classes"] == 1
        assert m["totals"]["max_complexity"] >= 3, m["functions"]
        assert m["totals"]["code_lines"] > 10
        json.dumps(m, ensure_ascii=False)  # JSON جاهز
        d = W.dead_code(root)
        names = {r["name"] for r in d["unused"]}
        assert "ميتة_خالص" in names, names
        assert "طريقة_ميتة" in names, names
        assert "احسب" not in names and "مساعد" not in names, names
        assert "اودع" in names  # طريقة مش مناداة في التست ده
        # util مستورد: تعريفاته واجهة عامة، مش ميتة
        exported = {r["name"] for r in d["exported_unused_internally"]}
        assert "مساعد_ميت" in exported, exported
        assert "مساعد_ميت" not in names


def _imports_todos():
    with tempfile.TemporaryDirectory() as root:
        project(root, MAIN, extra={
            "src/util.sahl": "دالة مساعد() { رجع 1 }\n"})
        imp = W.unused_imports(root)
        by_name = {r["import"]: r["status"] for r in imp["imports"]}
        eq(by_name.get("رياضيات"), "used")       # جذر مستخدمة
        eq(by_name.get("نصوص"), "unused")        # ولا دالة منها
        eq(by_name.get("util.sahl"), "used")     # مساعد مناداة
        todos = W.todo_scan(root)
        eq(todos["counts"].get("TODO"), 1)
        assert todos["items"][0]["line"] >= 1
    with tempfile.TemporaryDirectory() as root:
        project(root, 'استورد "مش_موجود.sahl"\nاطبع 1\n')
        imp = W.unused_imports(root)
        assert any(i["code"] == "W12-IMPORT-MISSING"
                   and i["severity"] == "error" for i in imp["issues"])


def _duplicates():
    block = "\n".join([
        "متغير أ = 1 + 2", "متغير ب = أ * 3", "متغير ج = ب - 4",
        "متغير د = ج / 2", "اطبع أ + ب", "اطبع ج + د",
        "متغير هـ = أ + ج"])
    with tempfile.TemporaryDirectory() as root:
        project(root, block + "\n" + block + "\n")
        dup = W.duplicate_blocks(root, min_lines=6)
        assert dup["groups"], dup
        assert dup["total_duplicated_lines"] >= 6
        assert dup["groups"][0]["occurrences"] >= 2


def _security():
    secret = "sk-" + "a" * 24
    src = (
        f'متغير مفتاح = "{secret}"\n'
        'متغير رابط = "http://example.com/api"\n'
        'متغير محلي = "http://localhost:8080/x"\n'
        'متغير مثال = "api_key = \\"example-placeholder\\""\n'
        'نفذ_امر("ls")\n')
    with tempfile.TemporaryDirectory() as root:
        project(root, src)
        sec = W.security_scan(root)
        codes = {f["code"] for f in sec["findings"]}
        assert "W12-SEC-KEY" in codes, codes
        assert "W12-SEC-EVAL" in codes, codes
        http = [f for f in sec["findings"] if f["code"] == "W12-SEC-HTTP"]
        eq(len(http), 2)
        assert {f["severity"] for f in http} == {"warning", "info"}
        # السر نفسه ميظهرش في التقرير أبداً
        assert secret not in json.dumps(sec, ensure_ascii=False)


def _a11y_permissions():
    with tempfile.TemporaryDirectory() as root:
        project(root, MAIN, config={"permissions": ["موقع"]},
                extra={"src/util.sahl": "دالة مساعد() { رجع 1 }\n"})
        a11y = W.accessibility_lint(root)
        codes = {f["code"] for f in a11y["findings"]}
        assert "W12-A11Y-LABEL" in codes, codes       # زر فاضي
        assert "W12-A11Y-ICONONLY" in codes, codes
        assert "W12-A11Y-HINT" in codes, codes        # حقل فاضي
        assert a11y["checked_elements"] >= 4
        perm = W.permission_audit(root)
        assert "android.permission.CAMERA" in \
            {d["permission"] for d in perm["declared"]}
        # كاميرا معلنة ومش مستخدمة، اهتزاز مستخدم ومش معلن في json
        assert "android.permission.CAMERA" in perm["declared_unused"]
        assert "android.permission.VIBRATE" in perm["used_undeclared"]
        assert "android.permission.ACCESS_FINE_LOCATION" in \
            perm["declared_unused"]


def _i18n():
    cfg = {"locales": {
        "ar": {"عنوان": "أهلا {اسم}", "وداع": "مع السلامة"},
        "en": {"عنوان": "Hello {name}"}},
        "default_locale": "ar"}
    src = ('متغير أ = ترجمة("عنوان")\n'
           'متغير ب = ترجمة("مش_معرف")\n'
           'تطبيق "ت" { عنوان "حرفي" }\n')
    with tempfile.TemporaryDirectory() as root:
        project(root, src, config=cfg)
        rep = W.i18n_check(root)
        eq(rep["missing_by_locale"].get("en"), ["وداع"])
        eq(rep["used_undefined"], ["مش_معرف"])
        assert "وداع" in rep["defined_unused"]
        assert rep["placeholder_issues"], rep  # {اسم} مقابل {name}
        assert rep["hardcoded_ui_strings"] >= 1


def _assets_deps_size():
    cfg = {"dependencies": [
        {"name": "lottie", "version": "6.5.2"},
        "com.example:unknown-lib:1.0.0"]}
    with tempfile.TemporaryDirectory() as root:
        project(root, 'تطبيق "ت" { عنوان "أهلا" }\n'
                      'متغير ص = "assets/images/logo.png"\n'
                      'متغير ن = "assets/images/missing.png"\n',
                config=cfg)
        write(root, "assets/images/logo.png", b"\x89PNG" + b"x" * 100)
        write(root, "assets/images/copy.png", b"\x89PNG" + b"x" * 100)
        write(root, "assets/fonts/big.ttf", b"y" * (600 * 1024))
        assets = W.asset_audit(root)
        assert assets["total_bytes"] > 600 * 1024
        assert assets["duplicates"], assets
        assert any("missing.png" in r
                   for r in assets["missing_references"]), assets
        assert any(i["code"] == "W12-ASSET-BIG" for i in assets["issues"])
        deps = W.dependency_report(root)
        assert deps["dependencies"], deps
        lottie = [d for d in deps["dependencies"]
                  if "lottie" in str(d["name"])]
        assert lottie and lottie[0]["license"] == "Apache-2.0", deps
        assert deps["total_approx_mb"] >= 0.4
        size = W.build_size_estimate(root)
        est = size["estimate"]
        assert est["debug_bytes"] > est["release_bytes"] > 0
        assert est["release_range"][0] < est["release_bytes"] \
            < est["release_range"][1]
        assert size["breakdown"]["assets_raw"] == assets["total_bytes"]


def _health_and_format():
    with tempfile.TemporaryDirectory() as root:
        project(root, MAIN, extra={
            "src/util.sahl": "دالة مساعد() { رجع 1 }\n"})
        health = W.project_health(root)
        assert 0 <= health["score"] <= 100
        assert health["grade"]
        for section in ("metrics", "imports", "todos", "permissions",
                        "assets", "dependencies", "dead_code",
                        "duplicates", "security", "accessibility",
                        "i18n", "size"):
            assert section in health["sections"], section
        assert health["file_sizes"]["total_sahl_bytes"] > 0
        text = W.format_arabic(health)
        assert "صحة المشروع" in text and str(health["score"]) in text
        json.dumps(health, ensure_ascii=False)
    # مشروع نضيف صغير درجته عالية
    with tempfile.TemporaryDirectory() as root:
        project(root, 'تطبيق "ت" { عنوان "أهلا بيك" '
                      'زر "ابدأ" ايقونة "play_arrow" { متغير أ = 1 } }\n')
        health = W.project_health(root)
        assert health["score"] >= 90, health["issues"]


def _benchmarks_quick():
    rep = W.run_benchmarks(quick=True, reps=2, include_java=False,
                           include_kotlin=False)
    assert rep["all_valid"], rep["workloads"]
    eq(len(rep["workloads"]), 4)
    for row in rep["workloads"]:
        assert row["sahl_interpreter"]["median_ms"] > 0
        assert row["python_baseline"]["median_ms"] > 0
        assert row["result"] is not None
    # التخطي الصريح بيتقال، مش بيختفي
    assert rep["java_generated"]["available"] is False
    assert "اتخطت" in rep["java_generated"]["reason"]
    text = W.format_arabic(rep)
    assert "مفسر سهل" in text and "Python" in text
    # Kotlin: متاح بس لو kotlinc موجود فعلاً
    kotlin = W._bench_kotlin({"fib": 10}, 1)
    if shutil.which("kotlinc"):
        assert kotlin["available"] in (True, False)
    else:
        eq(kotlin["available"], False)
        assert "kotlinc" in kotlin["reason"]
        assert "يدوي" in kotlin["label"]


def _benchmarks_java_optin():
    if os.environ.get("SAHL_WAVE12_JAVA_BENCH") != "1":
        print("    (تخطي javac: SAHL_WAVE12_JAVA_BENCH=1 للتشغيل الكامل)")
        return
    rep = W.run_benchmarks(quick=True, reps=2, include_kotlin=False)
    assert rep["all_valid"], rep
    if rep["java_generated"]["available"]:
        assert "java_generated" in rep["workloads"][0]
    else:
        assert rep["java_generated"]["reason"]


def _profiler():
    src = ("دالة اجمع(ن) {\n"
           "    متغير مجموع = 0\n"
           "    كرر ع من 1 الى ن { مجموع = مجموع + ع }\n"
           "    رجع مجموع\n"
           "}\n"
           "اطبع اجمع(1000)\n")
    with tempfile.TemporaryDirectory() as root:
        path = write(root, "app.sahl", src)
        rep = W.profiler_summary(path, top=5)
        assert rep["statements"] > 0
        assert rep["hottest_function"]["name"] == "اجمع"
        assert rep["suggestions"]
        assert "500500" in rep["output_preview"]
        assert "محلل" in W.format_arabic(rep)


def _cli_main():
    with tempfile.TemporaryDirectory() as root:
        project(root, 'تطبيق "ت" { عنوان "أهلا بيك" }\n')
        out = io.StringIO()
        with redirect_stdout(out):
            code = W.cli_main(["health", root])
        eq(code, 0)
        assert "صحة المشروع" in out.getvalue()
        out = io.StringIO()
        with redirect_stdout(out):
            code = W.cli_main(["metrics", root, "--json"])
        eq(code, 0)
        eq(json.loads(out.getvalue())["kind"], "wave12_metrics")
        out = io.StringIO()
        with redirect_stdout(out):
            code = W.cli_main(["health", root, "--fail-under", "101"])
        eq(code, 1)
        eq(W.cli_main(["health", os.path.join(root, "nope")]), 2)


if __name__ == "__main__":
    check("مقاييس + كود ميت + واجهة عامة", _metrics_and_dead)
    check("استيرادات غير مستخدمة/ناقصة + TODO", _imports_todos)
    check("كتل مكررة", _duplicates)
    check("أمان: أسرار مقنعة/http/eval", _security)
    check("وصول + صلاحيات معلنة/مستخدمة", _a11y_permissions)
    check("i18n مفاتيح ناقصة ومتغيرات", _i18n)
    check("أصول + تبعيات/تراخيص + تقدير حجم", _assets_deps_size)
    check("صحة شاملة + تنسيق عربي + JSON", _health_and_format)
    check("قياسات سريعة مفسر×Python وKotlin بصراحة", _benchmarks_quick)
    check("قياس Java مولّدة (اختياري بالبيئة)", _benchmarks_java_optin)
    check("ملخص محلل أداء", _profiler)
    check("cli_main أوامر وخروج", _cli_main)
    print(f"\nwave12 tools: {passed} passed, {failed} failed")
    raise SystemExit(1 if failed else 0)
