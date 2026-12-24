"""اختبارات موجة 39 (جزء D) — أدوات وكيل: رسم تبعيات، كاشف أصول
ميتة، تدقيق وصول، مولّد قائمة إصدار + أدلة ومصفوفة تغطية.
شاملة حالات فاز: مانيفست بايظ، بايتات عشوائية، دورات، خروج بره
الجذر، وملفات مفقودة — الأدوات لازم تبلّغ مش تنهار."""
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import accessibility_audit  # noqa: E402
import dead_asset_finder  # noqa: E402
import dependency_graph  # noqa: E402
import release_checklist  # noqa: E402

GUIDES = ("guide-wave39-dependency-graph", "guide-wave39-dead-assets",
          "guide-wave39-accessibility-audit",
          "guide-wave39-release-checklist")
TOOLS = ("dependency_graph.py", "dead_asset_finder.py",
         "accessibility_audit.py", "release_checklist.py")


def write(root, rel, content):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(content, bytes) else "w"
    with open(path, mode, **({} if mode == "wb"
                             else {"encoding": "utf-8"})) as f:
        f.write(content)
    return path


def make_project(tmp, manifest=None, files=None):
    proj = os.path.join(tmp, "proj")
    os.makedirs(proj)
    data = manifest if manifest is not None else {
        "name": "proj", "package": "com.example.proj",
        "entry": "src/main.sahl", "version": "1.0.0",
        "permissions": ["انترنت"], "icon": "assets/icons/app.png"}
    if data is not False:
        write(proj, "sahl.json",
              data if isinstance(data, str)
              else json.dumps(data, ensure_ascii=False))
    write(proj, "README.md", "# proj\n")
    write(proj, "assets/icons/app.png", b"PNGDATA")
    defaults = {
        "src/main.sahl": 'استورد "screens/home.sahl"\nاستورد رياضيات\n'
                         'تطبيق "proj" { صفحة "الرئيسية" { زر "افتح" { } } }\n',
        "src/screens/home.sahl": 'استورد "../services/logic.sahl"\n'
                                 'دالة شاشة() { صورة("images/hero.jpg", 170)\n'
                                 'وصف_وصول "صورة البطل" }\n',
        "src/services/logic.sahl": "دالة جمع(أ، ب) { رجع أ + ب }\n",
        "tests/test_logic.sahl": 'استورد "../src/services/logic.sahl"\n'
                                 'اطبع جمع(1، 2)\n',
        "assets/images/hero.jpg": b"JPEGDATA" * 10,
    }
    for rel, content in {**defaults, **(files or {})}.items():
        if content is None:
            continue
        write(proj, rel, content)
    return proj


def run_cli(tool, *args):
    return subprocess.run(
        [sys.executable, os.path.join(ROOT, "tools", tool), *args],
        capture_output=True, text=True, timeout=60)


class DependencyGraphTest(unittest.TestCase):
    def test_graph_modules_topo_orphans(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, files={
                "src/unused.sahl": "دالة يتيمة() { رجع 1 }\n"})
            result = dependency_graph.build_graph(proj)
            self.assertTrue(result["ok"], result)
            self.assertEqual(result["entry"], "src/main.sahl")
            self.assertIn("src/screens/home.sahl",
                          result["edges"]["src/main.sahl"])
            self.assertEqual(result["modules"]["src/main.sahl"], ["رياضيات"])
            self.assertEqual(result["orphans"], ["src/unused.sahl"])
            topo = result["topo_order"]
            self.assertLess(topo.index("src/services/logic.sahl"),
                            topo.index("src/screens/home.sahl"))
            self.assertLess(topo.index("src/screens/home.sahl"),
                            topo.index("src/main.sahl"))
            self.assertEqual(result["fan_in"]["src/services/logic.sahl"], 2)

    def test_cycle_and_self_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, files={
                "src/main.sahl": 'استورد "a.sahl"\n',
                "src/a.sahl": 'استورد "b.sahl"\n',
                "src/b.sahl": 'استورد "a.sahl"\nاستورد "b.sahl"\n'})
            result = dependency_graph.build_graph(proj)
            self.assertFalse(result["ok"])
            flat = [n for cycle in result["cycles"] for n in cycle]
            self.assertIn("src/a.sahl", flat)
            self.assertIn("src/b.sahl", flat)
            self.assertNotIn("src/a.sahl", result["topo_order"])

    def test_missing_and_escape_and_comment_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, files={
                "src/main.sahl": '# استورد "ghost.sahl"\n'
                                 'استورد "nope.sahl"\n'
                                 'استورد "../../etc/passwd.sahl"\n'})
            result = dependency_graph.build_graph(proj)
            self.assertFalse(result["ok"])
            targets = {m["target"] for m in result["missing"]}
            self.assertEqual(targets,
                             {"nope.sahl", "../../etc/passwd.sahl"})
            reasons = " ".join(m["reason"] for m in result["missing"])
            self.assertIn("بره جذر المشروع", reasons)

    def test_extensionless_and_src_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, files={
                "src/main.sahl": 'استورد "services/logic"\n'})
            result = dependency_graph.build_graph(proj)
            self.assertIn("src/services/logic.sahl",
                          result["edges"]["src/main.sahl"])

    def test_cli_json_dot_and_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp)
            ok = run_cli("dependency_graph.py", proj, "--json")
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertTrue(json.loads(ok.stdout)["ok"])
            dot = run_cli("dependency_graph.py", proj, "--dot")
            self.assertIn("digraph sahl_deps", dot.stdout)
            self.assertIn("stdlib:رياضيات", dot.stdout)
            self.assertEqual(run_cli("dependency_graph.py").returncode, 2)
            missing = run_cli("dependency_graph.py", "/no/such/dir")
            self.assertEqual(missing.returncode, 1)


class DeadAssetFinderTest(unittest.TestCase):
    def test_used_unused_duplicate_dynamic(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, files={
                "assets/images/dead.jpg": b"DEAD" * 100,
                "assets/images/copy1.png": b"SAMEBYTES",
                "assets/icons/copy2.png": b"SAMEBYTES",
                "assets/lottie/success.json": b"{}",
                "src/screens/home.sahl":
                    'دالة شاشة() { صورة("images/hero.jpg", 170)\n'
                    'متغير اسم = "success" }\n'})
            result = dead_asset_finder.find_dead_assets(proj)
            self.assertTrue(result["ok"], result)
            used = {e["path"] for e in result["used"]}
            unused = {e["path"] for e in result["unused"]}
            self.assertIn("assets/images/hero.jpg", used)
            self.assertIn("assets/icons/app.png", used)  # أيقونة المانيفست
            self.assertIn("assets/images/dead.jpg", unused)
            self.assertIn("assets/lottie/success.json",
                          result["maybe_dynamic"])
            self.assertEqual(len(result["duplicates"]), 1)
            self.assertEqual(result["duplicate_bytes"], len(b"SAMEBYTES"))
            self.assertGreater(result["wasted_bytes"], 0)

    def test_license_not_dead_and_strict_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, files={
                "assets/fonts/OFL.txt": "license text",
                "assets/images/dead.jpg": b"x"})
            result = dead_asset_finder.find_dead_assets(proj)
            paths = {e["path"] for e in result["unused"]}
            self.assertNotIn("assets/fonts/OFL.txt", paths)
            self.assertEqual(
                run_cli("dead_asset_finder.py", proj).returncode, 0)
            self.assertEqual(
                run_cli("dead_asset_finder.py", proj,
                        "--strict").returncode, 1)

    def test_no_assets_dir_is_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, manifest={
                "name": "p", "package": "com.example.p",
                "entry": "src/main.sahl", "version": "0.1.0"})
            os.remove(os.path.join(proj, "assets/images/hero.jpg"))
            os.remove(os.path.join(proj, "assets/icons/app.png"))
            result = dead_asset_finder.find_dead_assets(proj)
            self.assertTrue(result["ok"])
            self.assertEqual(result["unused"], [])


class AccessibilityAuditTest(unittest.TestCase):
    def test_contrast_known_values(self):
        self.assertAlmostEqual(
            accessibility_audit.contrast_ratio("#000000", "#FFFFFF"),
            21.0, places=1)
        self.assertAlmostEqual(
            accessibility_audit.contrast_ratio("#FFFFFF", "#FFFFFF"),
            1.0, places=6)
        self.assertLess(
            accessibility_audit.contrast_ratio("#AAAAAA", "#FFFFFF"), 4.5)

    def test_all_rules_fire(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, files={
                "src/main.sahl":
                    'تطبيق "p" { صفحة "" { زر "" { } }\n'
                    'زر_عائم("add")\n'
                    'صورة("images/hero.jpg", 170)\n'
                    'حجم_خط(9)\n'
                    'وصف نص(هدف_لمس_كافي(32, 48))\n'
                    'وصف نص(نسبة_تباين("#AAAAAA", "#FFFFFF"))\n'
                    'صف_مفتاح("", صح)\n'
                    'زر "تمام \U0001F600" { } }\n'})
            result = accessibility_audit.audit_accessibility(proj)
            rules = {f["rule"] for f in result["findings"]}
            self.assertTrue(
                {"empty-label", "fab-no-label", "image-no-alt",
                 "small-font", "small-touch-target", "low-contrast",
                 "emoji-ui"} <= rules, rules)
            self.assertGreaterEqual(result["errors"], 3)
            self.assertLess(result["score"], 100)
            self.assertFalse(result["ok"])

    def test_clean_project_and_field_error_arg_not_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, files={
                "src/screens/home.sahl":
                    'دالة شاشة() { صورة("images/hero.jpg", 170)\n'
                    'وصف_وصول "البطل"\nحقل(حقل_مبلغ, "")\n'
                    'زر_عائم("add", "مهمة", دالة() { })\n'
                    'حجم_خط(14) }\n'})
            result = accessibility_audit.audit_accessibility(proj)
            self.assertEqual(result["findings"], [], result["findings"])
            self.assertEqual(result["score"], 100)
            strict = run_cli("accessibility_audit.py", proj, "--strict")
            self.assertEqual(strict.returncode, 0, strict.stdout)


class ReleaseChecklistTest(unittest.TestCase):
    def test_healthy_project_no_blockers_manual_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, files={"CHANGELOG.md": "# 1.0.0\n"})
            result = release_checklist.build_checklist(proj)
            self.assertTrue(result["ok"], result["items"])
            self.assertEqual(result["blockers"], 0)
            manual = [i for i in result["items"]
                      if i["section"] == "manual"]
            self.assertTrue(manual)
            self.assertTrue(all(i["status"] == "todo" for i in manual))
            md = release_checklist.to_markdown(result)
            self.assertIn("قائمة إصدار", md)
            self.assertIn("- [ ] تجربة التثبيت", md)

    def test_blockers_keystore_secret_bad_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(
                tmp,
                manifest={"name": "p", "package": "Bad Package",
                          "entry": "src/ghost.sahl", "version": "1.0",
                          "debuggable": True,
                          "permissions": ["موقع"]},
                files={"release.keystore": b"KEY",
                       "src/main.sahl":
                           'متغير api_key = "sk-live-1234567890abcdef"\n'})
            result = release_checklist.build_checklist(proj)
            self.assertFalse(result["ok"])
            self.assertGreaterEqual(result["blockers"], 5)
            md = release_checklist.to_markdown(result)
            self.assertNotIn("sk-live", md)  # قيمة السر ما بتتطبعش
            self.assertIn("سياسة خصوصية", md)  # صلاحية موقع حساسة

    def test_output_refuses_overwrite_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp)
            out = os.path.join(tmp, "CHECKLIST.md")
            first = run_cli("release_checklist.py", proj,
                            "--output", out)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertTrue(os.path.isfile(out))
            again = run_cli("release_checklist.py", proj,
                            "--output", out)
            self.assertEqual(again.returncode, 2)
            forced = run_cli("release_checklist.py", proj,
                             "--output", out, "--force")
            self.assertEqual(forced.returncode, 0, forced.stderr)

    def test_missing_project_is_blocker_not_crash(self):
        result = release_checklist.build_checklist("/no/such/project")
        self.assertFalse(result["ok"])
        self.assertEqual(result["blockers"], 1)


class FuzzTest(unittest.TestCase):
    def test_random_bytes_and_broken_manifest_never_crash(self):
        rng = random.Random(39)
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, manifest="{broken json,,,",
                                files={
                                    "src/main.sahl": bytes(
                                        rng.randrange(256)
                                        for _ in range(4096)),
                                    "assets/images/blob.bin": bytes(
                                        rng.randrange(256)
                                        for _ in range(2048))})
            for tool in TOOLS:
                result = run_cli(tool, proj, "--json")
                self.assertIn(result.returncode, (0, 1),
                              tool + result.stderr)
                json.loads(result.stdout)  # JSON صالح دايماً

    def test_empty_dir_all_tools_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            for tool in TOOLS:
                result = run_cli(tool, tmp, "--json")
                self.assertIn(result.returncode, (0, 1), tool)
                json.loads(result.stdout)


class GuidesAndMatrixTest(unittest.TestCase):
    def read_doc(self, name):
        with open(os.path.join(ROOT, "docs", name + ".md"),
                  encoding="utf-8") as f:
            return f.read()

    def test_four_guides_substantial_with_limits(self):
        for name, tool in zip(GUIDES, TOOLS):
            text = self.read_doc(name)
            self.assertGreaterEqual(len(text.splitlines()), 45, name)
            self.assertTrue(text.startswith("# "), name)
            self.assertIn(f"tools/{tool}", text, name)
            self.assertIn("حدود", text, name)

    def test_coverage_matrix_covers_every_area(self):
        text = self.read_doc("coverage-matrix-wave39")
        for status in ("مختبَر", "جزئي", "حد منصة"):
            self.assertIn(status, text)
        for tool in TOOLS:
            self.assertIn(tool, text)
        # كل أداة وكل وحدة مكتبة قياسية وكل وحدة مترجم مذكورة بالاسم
        for folder, suffix in (("tools", ".py"), ("stdlib", ".sahl"),
                               ("sahl_lang", ".py")):
            for fn in sorted(os.listdir(os.path.join(ROOT, folder))):
                if fn.endswith(suffix) and fn != "__init__.py":
                    self.assertIn(fn, text, f"{folder}/{fn}")

    def test_docs_audit_quick_clean(self):
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools", "docs_audit.py"),
             "--quick"], capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
