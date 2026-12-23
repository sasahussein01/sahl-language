#!/usr/bin/env python3
# اختبارات wave13 Task D: أدوات الوكلاء — خطة/توليد ضخم/تحقق/خط
# بناء ولقطة/مانيفست أدوات/JSON. بمشاريع مؤقتة وadb وهمي (runner محقون).
# شغلها: python3 tests/test_wave13_agent.py
# بناء APK حقيقي اختياري (بطيء): SAHL_WAVE13_BUILD=1 python3 tests/test_wave13_agent.py
import io
import json
import os
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import agent_tools as A
from sahl_lang.cli import main as cli_main
from sahl_lang.errors import SahlError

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


PNG = b"\x89PNG\r\n\x1a\n" + b"fake-png-body"


def fake_runner(devices="emulator-5554\tdevice\n", screencap=PNG,
                install_ok=True):
    calls = []

    def runner(cmd, capture_output=True, timeout=60):
        calls.append(cmd)
        if cmd[1:] == ["devices"]:
            out = ("List of devices attached\n" + devices).encode()
            return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr=b"")
        if "screencap" in cmd:
            return subprocess.CompletedProcess(cmd, 0, stdout=screencap,
                                               stderr=b"")
        if "install" in cmd:
            out = b"Success\n" if install_ok else b"Failure [INSTALL_FAILED]\n"
            return subprocess.CompletedProcess(
                cmd, 0 if install_ok else 1, stdout=out, stderr=b"")
        if "am" in cmd:
            return subprocess.CompletedProcess(
                cmd, 0, stdout=b"Starting: Intent", stderr=b"")
        return subprocess.CompletedProcess(cmd, 0, stdout=b"", stderr=b"")

    runner.calls = calls
    return runner


def fake_adb_file(td):
    path = os.path.join(td, "adb")
    with open(path, "w") as f:
        f.write("#!/bin/sh\nexit 0\n")
    os.chmod(path, 0o755)
    return path


# ---------------------------------------------------------------- الخطة
def t_plan_huge():
    plan = A.plan_project("demo", preset="huge")
    eq(plan["counts"]["features"], len(A.FEATURES))
    assert plan["counts"]["files"] >= 180, plan["counts"]
    assert plan["counts"]["pages"] >= 28
    assert "src/features/store/screen.sahl" in plan["tree"]
    assert "انترنت" in plan["permissions"]
    assert "room" in plan["suggested_dependencies"]
    json.dumps(plan, ensure_ascii=False)  # قابل JSON فعلاً


def t_plan_custom():
    plan = A.plan_project("demo", features="store,cart", pages="reports",
                          components="price_tag",
                          assets="images/hero.png", deps="lottie")
    eq([f["slug"] for f in plan["features"]], ["store", "cart"])
    eq(plan["dependencies"], [{"name": "lottie", "version": "6.5.2"}])
    assert "src/screens/reports.sahl" in plan["tree"]
    assert "src/components/price_tag.sahl" in plan["tree"]
    # أصل ثنائي: ملحوظة صريحة مش بايتات وهمية
    assert "assets/images/hero.png.README.md" in plan["tree"]


def t_plan_rejects_unknown():
    for kwargs in ({"features": "nope"}, {"preset": "nope"},
                   {"pages": "صفحة عربي"}, {"deps": "nope-lib"},
                   {"deps": "geckoview"}):
        try:
            A.plan_project("demo", **kwargs)
        except SahlError:
            continue
        raise AssertionError(f"كان لازم يرفض {kwargs}")


# ---------------------------------------------------------------- التوليد والتحقق
def t_scaffold_verify_huge():
    with tempfile.TemporaryDirectory() as td:
        r = A.scaffold_huge("bigapp", parent=td, preset="huge",
                            pages="reports", components="price_tag",
                            assets="images/hero.png,lottie/success.json")
        assert r["counts"]["files"] >= 190, r["counts"]
        assert r["counts"]["tests"] == 1 + len(A.FEATURES)
        for rel in ("sahl.json", "AGENTS.md", "src/main.sahl",
                    "src/features/chat/service.sahl",
                    "tests/test_chat.sahl", "assets/data/chat.json",
                    "docs/features.md", "config/features.json"):
            assert os.path.isfile(os.path.join(r["project"], rel)), rel
        cfg = json.load(open(os.path.join(r["project"], "sahl.json"),
                             encoding="utf-8"))
        eq(cfg["agent"]["features"], list(A.FEATURES))
        assert "dependencies" not in cfg  # المقترحة مش مضافة لوحدها
        v = A.verify_project(r["project"])
        assert v["ok"], json.dumps(v, ensure_ascii=False)[:1500]
        steps = {s["name"]: s for s in v["steps"]}
        eq(steps["test"]["detail"]["passed"], 1 + len(A.FEATURES))
        # رفض الكتابة فوق مشروع موجود من غير --force
        try:
            A.scaffold_huge("bigapp", parent=td, preset="minimal")
            raise AssertionError("كان لازم يرفض المجلد الموجود")
        except SahlError:
            pass


def t_scaffold_deps_explicit():
    with tempfile.TemporaryDirectory() as td:
        r = A.scaffold_huge("depapp", parent=td, features="media",
                            deps="media3,com.example:lib:1.0.0")
        cfg = json.load(open(os.path.join(r["project"], "sahl.json"),
                             encoding="utf-8"))
        eq(cfg["dependencies"],
           [{"name": "media3", "version": "1.11.2"},
            "com.example:lib:1.0.0"])


def t_verify_broken_project():
    with tempfile.TemporaryDirectory() as td:
        r = A.scaffold_huge("broken", parent=td, preset="minimal")
        with open(os.path.join(r["project"], "tests", "test_core.sahl"),
                  "a", encoding="utf-8") as f:
            f.write('\nارمي "كسر مقصود للاختبار"\n')
        v = A.verify_project(r["project"])
        assert not v["ok"]
        assert any(not s["ok"] for s in v["steps"])


# ---------------------------------------------------------------- اللقطة
def t_screenshot_fake_device():
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "build", "screen.png")
        r = A.capture_screenshot(out, adb=fake_adb_file(td),
                                 runner=fake_runner())
        assert r["ok"], r
        eq(open(out, "rb").read(), PNG)
        eq(r["serial"], "emulator-5554")


def t_screenshot_honest_failures():
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "screen.png")
        adb = fake_adb_file(td)
        r = A.capture_screenshot(out, adb="/no/such/adb")
        eq((r["ok"], r["reason"]), (False, "adb_missing"))
        r = A.capture_screenshot(out, adb=adb, runner=fake_runner(devices=""))
        eq((r["ok"], r["reason"]), (False, "no_device"))
        r = A.capture_screenshot(
            out, adb=adb,
            runner=fake_runner(devices="emulator-5554\tunauthorized\n"))
        eq((r["ok"], r["reason"]), (False, "unauthorized"))
        r = A.capture_screenshot(out, adb=adb,
                                 runner=fake_runner(screencap=b"not png"))
        eq((r["ok"], r["reason"]), (False, "screencap_failed"))
        assert not os.path.exists(out)  # مفيش صورة وهمية أبداً


# ---------------------------------------------------------------- الخط الكامل
def t_pipeline_install_launch_screenshot():
    with tempfile.TemporaryDirectory() as td:
        r = A.scaffold_huge("pipeapp", parent=td, preset="standard")
        apk = os.path.join(td, "app.apk")
        open(apk, "wb").write(b"PK fake apk")
        shot = os.path.join(td, "screen.png")
        runner = fake_runner()
        p = A.pipeline(r["project"], out_apk=apk, do_build=False,
                       screenshot=shot, adb=fake_adb_file(td),
                       runner=runner, wait_seconds=0)
        assert p["ok"], json.dumps(p, ensure_ascii=False)[:1500]
        eq(p["package"], "com.mostafa.pipeapp")
        assert os.path.isfile(shot)
        joined = [" ".join(c) for c in runner.calls]
        assert any("install -r" in c for c in joined), joined
        assert any("am start" in c and "com.mostafa.pipeapp/.MainActivity" in c
                   for c in joined), joined


def t_pipeline_screenshot_failure_is_reported():
    with tempfile.TemporaryDirectory() as td:
        r = A.scaffold_huge("pipeapp", parent=td, preset="minimal")
        p = A.pipeline(r["project"], out_apk=os.path.join(td, "app.apk"),
                       do_build=False,
                       screenshot=os.path.join(td, "screen.png"),
                       adb=fake_adb_file(td),
                       runner=fake_runner(devices=""), wait_seconds=0)
        assert not p["ok"]
        assert "اللقطة" in p["error"]
        assert not os.path.exists(os.path.join(td, "screen.png"))


def t_pipeline_build_real():
    if os.environ.get("SAHL_WAVE13_BUILD") != "1":
        print("    (تخطي بناء حقيقي — SAHL_WAVE13_BUILD=1 لتفعيله)")
        return
    with tempfile.TemporaryDirectory() as td:
        r = A.scaffold_huge("buildapp", parent=td, preset="commerce")
        p = A.pipeline(r["project"], out_apk=os.path.join(td, "app.apk"))
        assert p["ok"], json.dumps(p, ensure_ascii=False)[:2000]
        assert p["apk_bytes"] > 50_000, p["apk_bytes"]


# ---------------------------------------------------------------- المانيفست وCLI
def t_tools_manifest():
    manifest = A.tools_manifest()
    names = [t["name"] for t in manifest["tools"]]
    for name in ("sahl_agent_plan", "sahl_agent_scaffold",
                 "sahl_agent_verify", "sahl_agent_pipeline",
                 "sahl_screenshot", "sahl_agent_tools"):
        assert name in names, names
    for tool in manifest["tools"]:
        assert tool["inputSchema"]["type"] == "object"
        assert "sahlc.py" in tool["command"]
    # الملف المكتوب في الريبو مطابق للمولّد
    path = os.path.join(os.path.dirname(__file__), "..",
                        "tools", "agent-tools.json")
    on_disk = json.load(open(path, encoding="utf-8"))
    eq(on_disk["tools"], manifest["tools"])
    eq(on_disk["features"], manifest["features"])


def t_cli_json():
    with tempfile.TemporaryDirectory() as td:
        out = io.StringIO()
        with redirect_stdout(out):
            rc = cli_main(["agent", "plan", "demo", "--preset", "commerce",
                           "--json"])
        eq(rc, 0)
        eq(json.loads(out.getvalue())["counts"]["features"], 8)

        out = io.StringIO()
        with redirect_stdout(out):
            rc = cli_main(["scaffold", "cliapp", "--parent", td,
                           "--features", "tasks,notes", "--json"])
        eq(rc, 0)
        report = json.loads(out.getvalue())
        assert report["ok"] and os.path.isdir(report["project"])

        out = io.StringIO()
        with redirect_stdout(out):
            rc = cli_main(["agent", "verify", report["project"], "--json"])
        eq(rc, 0)
        assert json.loads(out.getvalue())["ok"]

        out = io.StringIO()
        with redirect_stdout(out):
            rc = cli_main(["agent", "tools", "--json"])
        eq(rc, 0)
        assert json.loads(out.getvalue())["tools"]

        # لقطة من غير adb صريح غلط: JSON فشل + كود خروج 1
        out = io.StringIO()
        with redirect_stdout(out):
            rc = cli_main(["screenshot", "-o", os.path.join(td, "s.png"),
                           "--adb", "/no/such/adb", "--json"])
        eq(rc, 1)
        eq(json.loads(out.getvalue())["reason"], "adb_missing")


for name, fn in [
        ("خطة huge: ميزات وملفات وصلاحيات", t_plan_huge),
        ("خطة مخصصة: صفحات/مكونات/أصول/تبعيات", t_plan_custom),
        ("رفض ميزة/preset/صفحة/تبعية غير معروفة", t_plan_rejects_unknown),
        ("توليد huge + تحقق كامل (doctor/check/27 اختبار)",
         t_scaffold_verify_huge),
        ("تبعيات صريحة بس في sahl.json", t_scaffold_deps_explicit),
        ("تحقق مشروع مكسور بيفشل بتقرير", t_verify_broken_project),
        ("لقطة من جهاز وهمي (runner محقون)", t_screenshot_fake_device),
        ("فشل لقطة صريح مصنّف من غير صورة وهمية",
         t_screenshot_honest_failures),
        ("pipeline: تثبيت وفتح ولقطة", t_pipeline_install_launch_screenshot),
        ("pipeline: فشل اللقطة بيبلغ ومبيتغطاش",
         t_pipeline_screenshot_failure_is_reported),
        ("pipeline: بناء APK حقيقي (اختياري)", t_pipeline_build_real),
        ("مانيفست أدوات مطابق للملف", t_tools_manifest),
        ("CLI --json: plan/scaffold/verify/tools/screenshot", t_cli_json)]:
    check(name, fn)

print(f"\nwave13 agent: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
