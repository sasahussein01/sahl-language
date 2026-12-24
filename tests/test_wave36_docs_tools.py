"""اختبارات موجة 36 — أدلة مجالات + أدوات: تدقيق مشروع، عدّاد
إحصائيات صادق (استبعاد toolchain/build/dist)، مشغّل أمثلة،
وكتل كود الأدلة بتشتغل بالمفسر فعلاً."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import example_runner  # noqa: E402
import project_audit  # noqa: E402
import stats_counter  # noqa: E402

GUIDES = ("guide-language", "guide-ui", "guide-android", "guide-data",
          "guide-network", "guide-games", "guide-ai", "guide-security",
          "guide-publishing", "guide-agent-workflow", "guide-cookbook",
          "guides-index")


def read_doc(name):
    with open(os.path.join(ROOT, "docs", name + ".md"),
              encoding="utf-8") as f:
        return f.read()


def make_project(tmp, manifest=None, extra=None):
    proj = os.path.join(tmp, "proj")
    os.makedirs(os.path.join(proj, "src"))
    os.makedirs(os.path.join(proj, "tests"))
    data = manifest if manifest is not None else {
        "name": "proj", "package": "com.example.proj",
        "entry": "src/main.sahl", "version": "1.0.0",
        "permissions": ["انترنت"]}
    with open(os.path.join(proj, "sahl.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    with open(os.path.join(proj, "README.md"), "w", encoding="utf-8") as f:
        f.write("# proj\n")
    for i in range(5):
        with open(os.path.join(proj, "src", f"f{i}.sahl"), "w",
                  encoding="utf-8") as f:
            f.write('اطبع "x"\n')
    with open(os.path.join(proj, "src", "main.sahl"), "w",
              encoding="utf-8") as f:
        f.write('اطبع "main"\n')
    for rel, content in (extra or {}).items():
        path = os.path.join(proj, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    return proj


class GuidesTest(unittest.TestCase):
    def test_twelve_guides_substantial_with_honest_limits(self):
        total = 0
        for name in GUIDES:
            text = read_doc(name)
            lines = len(text.splitlines())
            total += lines
            self.assertGreaterEqual(lines, 45, name)
            self.assertTrue(text.startswith("# "), name)
        self.assertGreaterEqual(total, 700)

    def test_index_links_every_guide(self):
        index = read_doc("guides-index")
        for name in GUIDES[:-1]:
            self.assertIn(f"({name}.md)", index, name)
        for tool in ("project_audit.py", "stats_counter.py",
                     "example_runner.py", "docs_audit.py"):
            self.assertIn(tool, index)

    def test_domain_guides_state_limits(self):
        expectations = {
            "guide-network": "مفيش نفق VPN حقيقي",
            "guide-ai": "مفيش ذكاء محلي مزيف",
            "guide-games": "مش محرك",
            "guide-android": "مش بيشتغل بعد موت العملية",
            "guide-security": "يعتبر مكشوفاً",
            "guide-publishing": "محاكي مش",
        }
        for name, needle in expectations.items():
            self.assertIn(needle, read_doc(name), name)

    def test_all_sahl_blocks_in_guides_run(self):
        blocks = []
        for name in GUIDES:
            for block in re.findall(r"```sahl\n(.*?)```",
                                    read_doc(name), re.S):
                blocks.append((name, block))
        self.assertGreaterEqual(len(blocks), 15)
        env = dict(os.environ, SAHL_FILES_DIR="/tmp/sahl-wave36-test")
        for name, block in blocks:
            with tempfile.NamedTemporaryFile(
                    "w", suffix=".sahl", delete=False,
                    encoding="utf-8", dir="/tmp") as tmp:
                tmp.write(block)
                path = tmp.name
            try:
                result = subprocess.run(
                    [sys.executable, os.path.join(ROOT, "sahl.py"), path],
                    capture_output=True, text=True, timeout=20, env=env)
                self.assertEqual(result.returncode, 0,
                                 name + result.stderr)
                self.assertTrue(result.stdout.strip(), name)
            finally:
                os.unlink(path)

    def test_docs_audit_quick_clean_with_new_guides(self):
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools", "docs_audit.py"),
             "--quick"], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)


class ProjectAuditTest(unittest.TestCase):
    def test_clean_project_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = project_audit.audit_project(make_project(tmp))
            self.assertTrue(result["ok"], result)
            self.assertEqual(result["errors"], [])
            self.assertGreaterEqual(result["stats"]["sahl_files"], 5)
            self.assertTrue(result["checks"]["package_format"])
            self.assertTrue(result["checks"]["entry_exists"])

    def test_missing_dir_and_bad_manifest(self):
        result = project_audit.audit_project("/tmp/sahl-no-such-proj-36")
        self.assertFalse(result["ok"])
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, manifest={
                "name": "x", "package": "Bad Package",
                "entry": "src/nope.sahl"})
            result = project_audit.audit_project(proj)
            self.assertFalse(result["ok"])
            joined = " ".join(result["errors"])
            self.assertIn("اسم الحزمة", joined)
            self.assertIn("ملف الدخول", joined)
            self.assertIn("version", joined)

    def test_secret_and_handwritten_java_flagged_placeholder_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, extra={
                "src/secret.sahl": 'متغير api_key = "sk-live-1234567890abcdef"\n',
                "src/placeholder.sahl": 'متغير token = "YOUR_TOKEN_HERE_123"\n',
                "src/Main.java": "class Main {}\n",
                "build/Gen.java": "class Gen {}\n",
            })
            result = project_audit.audit_project(proj)
            self.assertFalse(result["ok"])
            joined = " ".join(result["errors"])
            self.assertIn("سر محتمل", joined)
            self.assertIn("Main.java", joined)
            self.assertNotIn("Gen.java", joined)
            self.assertEqual(joined.count("سر محتمل"), 1)

    def test_todo_and_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, extra={
                "src/todo.sahl": "# TODO لاحقاً\nاطبع 1\n"})
            result = project_audit.audit_project(proj)
            self.assertTrue(result["ok"])
            self.assertGreaterEqual(result["stats"]["todo_markers"], 1)
            cli = [sys.executable,
                   os.path.join(ROOT, "tools", "project_audit.py"), proj]
            self.assertEqual(subprocess.run(
                cli, capture_output=True, text=True).returncode, 0)
            self.assertEqual(subprocess.run(
                cli + ["--strict"], capture_output=True,
                text=True).returncode, 1)
            out = subprocess.run(cli + ["--json"], capture_output=True,
                                 text=True)
            self.assertIn("sahl_files", json.loads(out.stdout)["stats"])

    def test_real_showcase_audits_clean(self):
        result = project_audit.audit_project(
            os.path.join(ROOT, "examples", "wave24-showcase"))
        self.assertTrue(result["ok"], result["errors"])


class StatsCounterTest(unittest.TestCase):
    def test_excludes_toolchain_build_dist_honestly(self):
        with tempfile.TemporaryDirectory() as tmp:
            def write(rel, lines):
                path = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write("\n".join("x" for _ in range(lines)) + "\n")
            write("sahl_lang/a.py", 10)
            write("docs/b.md", 5)
            write(".toolchain/big.py", 1000)
            write("build/gen.py", 1000)
            write("dist/out.md", 1000)
            write("examples/app/build/Gen.py", 1000)
            write("examples/app/src/main.sahl", 3)
            with open(os.path.join(tmp, "blob.bin"), "wb") as f:
                f.write(b"\x00\x01\x02")
            stats = stats_counter.count_stats(tmp)
            self.assertEqual(stats["total_lines"], 18)
            self.assertEqual(stats["total_text_files"], 3)
            self.assertEqual(stats["binary_or_unknown_skipped"], 1)
            self.assertEqual(stats["by_area"]["compiler"]["lines"], 10)
            self.assertEqual(stats["by_area"]["examples"]["lines"], 3)
            self.assertGreaterEqual(stats["excluded_found_count"], 4)
            for name in (".toolchain", "build", "dist"):
                self.assertIn(name, stats["excluded_dirs"])

    def test_real_repo_stats_and_cli(self):
        stats = stats_counter.count_stats(ROOT)
        self.assertGreater(stats["total_lines"], 10000)
        self.assertIn("docs", stats["by_area"])
        self.assertGreaterEqual(stats["by_area"]["docs"]["files"], 70)
        out = subprocess.run(
            [sys.executable,
             os.path.join(ROOT, "tools", "stats_counter.py"), "--json"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("honesty_note", json.loads(out.stdout))
        bad = subprocess.run(
            [sys.executable,
             os.path.join(ROOT, "tools", "stats_counter.py"),
             "--root", "/tmp/sahl-no-such-root-36"],
            capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)


class ExampleRunnerTest(unittest.TestCase):
    def test_discover_real_examples(self):
        paths = example_runner.discover_examples(ROOT)
        self.assertGreaterEqual(len(paths), 74)
        self.assertTrue(all(p.endswith(".sahl") for p in paths))
        self.assertTrue(all("/programs" in p for p in paths))

    def test_discover_tmp_only_programs_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            for rel in ("examples/programs/a.sahl",
                        "examples/programs3/b.sahl",
                        "examples/other/c.sahl",
                        "examples/programs/readme.md"):
                path = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                open(path, "w").close()
            self.assertEqual(
                example_runner.discover_examples(tmp),
                ["examples/programs/a.sahl",
                 "examples/programs3/b.sahl"])

    def test_run_subset_passes_and_cli(self):
        report = example_runner.run_examples(
            ROOT, only="examples/programs/", limit=3, timeout=20)
        self.assertEqual(report["total"], 3)
        self.assertEqual(report["passed"], 3, report["failed"])
        self.assertTrue(all(r["first_line"] for r in report["results"]))
        out = subprocess.run(
            [sys.executable,
             os.path.join(ROOT, "tools", "example_runner.py"),
             "--list", "--limit", "2"],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("الإجمالي: 2", out.stdout)
        bad = subprocess.run(
            [sys.executable,
             os.path.join(ROOT, "tools", "example_runner.py"),
             "--nope"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
