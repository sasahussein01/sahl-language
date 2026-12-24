#!/usr/bin/env python3
"""اختبارات موجة 38 — قوالب وأمثلة وأدوات وكلاء:
- 4 قوالب شجرة كاملة جديدة (clinic/library/car/focus): تسجيل
  في السقالة (28 قالباً)، 30 ملفاً لكل قالب، ملفات مجال
  حقيقية، حدود صريحة، فحص دلالي وdoctor و3 صفحات، تشغيل
  منطق ودخان وشاشة رئيسية بالمفسر، وإنشاء مشروع من كل قالب.
- 30 برنامج أمثلة في examples/programs12 بيشتغلوا كلهم
  بالمفسر ونواتج مختارة ثابتة حرفياً.
- 3 أدوات وكلاء جديدة (فحص إنشاء قوالب، كتالوج أمثلة،
  لقطة نواتج وكشف انحراف) بوظائفها وحدودها.
- وثيقة الموجة و3 أدلة: موجودة، مربوطة في فهرس الأدلة،
  وكتل كودها بتشتغل فعلاً.
شغلها: python3 tests/test_wave38_templates.py"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.project import check_target, doctor  # noqa: E402
from sahl_lang.scaffolder import TEMPLATES, _VARIANTS, create_project  # noqa: E402

NEW_TEMPLATES = ("clinic", "library", "car", "focus")
DOMAIN_FILES = {
    "clinic": ("src/models/appointment.sahl",
               "src/services/clinic.sahl",
               "src/components/appointment_card.sahl"),
    "library": ("src/models/book.sahl", "src/services/library.sahl",
                "src/components/book_card.sahl"),
    "car": ("src/models/maintenance.sahl", "src/services/car.sahl",
            "src/components/service_card.sahl"),
    "focus": ("src/models/session.sahl", "src/services/focus.sahl",
              "src/components/session_card.sahl"),
}
HONEST_LIMITS = {
    "clinic": "مش حجز طبي حقيقي",
    "library": "مش مكتبة رقمية",
    "car": "مش بيتصل بعربيتك",
    "focus": "مش مؤقت بيقفل تطبيقات",
}
GUIDES = ("guide-clinic-library-car-focus.md",
          "guide-agent-tools-wave38.md",
          "guide-examples-programs12.md")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sahl(path):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-w38-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


def template_files(name):
    folder = os.path.join(ROOT, "templates", name)
    found = []
    for dirpath, _dirs, filenames in os.walk(folder):
        for fn in filenames:
            found.append(os.path.relpath(
                os.path.join(dirpath, fn), folder))
    return folder, sorted(found)


class NewTemplatesTest(unittest.TestCase):
    def test_registered_with_variants(self):
        self.assertEqual(len(TEMPLATES), 28)
        for name in NEW_TEMPLATES:
            self.assertIn(name, TEMPLATES)
            self.assertIn(name, _VARIANTS)
            self.assertTrue(_VARIANTS[name]["home"].strip(), name)
            self.assertTrue(_VARIANTS[name]["title"], name)

    def test_full_tree_domain_files_and_manifest(self):
        for name in NEW_TEMPLATES:
            folder, files = template_files(name)
            self.assertEqual(len(files), 30, (name, files))
            for rel in DOMAIN_FILES[name]:
                self.assertIn(rel, files, name)
            # سهل بس: مفيش Java/Kotlin ولا إيموجي في الشجرة
            self.assertFalse([f for f in files
                              if f.endswith((".java", ".kt"))], name)
            manifest = json.load(open(os.path.join(folder, "sahl.json"),
                                      encoding="utf-8"))
            self.assertEqual(manifest["name"], name)
            self.assertEqual(manifest["package"], f"com.mostafa.{name}")
            self.assertEqual(manifest["entry"], "src/main.sahl")
            self.assertEqual(manifest["language"], "sahl")
            self.assertEqual(manifest["direction"], "rtl")
            app_cfg = json.load(open(
                os.path.join(folder, "config", "app.json"),
                encoding="utf-8"))
            self.assertIs(app_cfg["rtl"], True, name)
            self.assertEqual(app_cfg["package"], manifest["package"],
                             name)
            tokens = json.load(open(
                os.path.join(folder, "design", "tokens.json"),
                encoding="utf-8"))
            self.assertEqual(tokens["radiusDp"]["card"], 26, name)
            readme = open(os.path.join(folder, "README.md"),
                          encoding="utf-8").read()
            self.assertIn(HONEST_LIMITS[name], readme, name)
            self.assertIn(f"--template {name}", readme, name)
            main_src = open(os.path.join(folder, "src", "main.sahl"),
                            encoding="utf-8").read()
            self.assertIsNone(EMOJI.search(main_src), name)
            self.assertIn("شريط_تنقل", main_src, name)
            self.assertEqual(
                len(re.findall(r'(?m)^\s+صفحة\s+"', main_src)), 3, name)
            imports = re.findall(r'استورد\s+"([^"]+)"', main_src)
            self.assertGreaterEqual(len(imports), 8, name)
            for imp in imports:
                self.assertTrue(os.path.isfile(
                    os.path.join(folder, "src", imp)),
                    f"{name}: استيراد مفقود {imp}")

    def test_check_doctor_and_run(self):
        for name in NEW_TEMPLATES:
            folder = os.path.join(ROOT, "templates", name)
            self.assertEqual(check_target(folder)[2], [], name)
            errors, _warnings, stats = doctor(folder)
            self.assertEqual(errors, [], name)
            self.assertEqual(stats["pages"], 3, name)
            self.assertGreaterEqual(stats["sahl_files"], 12, name)
            manifest = json.load(open(os.path.join(folder, "sahl.json"),
                                      encoding="utf-8"))
            main_run = run_sahl(os.path.join(folder, "src", "main.sahl"))
            self.assertEqual(main_run.returncode, 0,
                             name + main_run.stderr)
            self.assertIn(manifest["nameAr"], main_run.stdout, name)
            logic = run_sahl(os.path.join(folder, "tests",
                                          "test_main.sahl"))
            self.assertEqual(logic.returncode, 0, name + logic.stderr)
            self.assertEqual(logic.stdout.strip(),
                             f"نجحت اختبارات قالب {name}", name)
            smoke = run_sahl(os.path.join(folder, "tests", "smoke.sahl"))
            self.assertEqual(smoke.returncode, 0, name + smoke.stderr)
            self.assertTrue(smoke.stdout.strip(), name)

    def test_create_project_from_each(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in NEW_TEMPLATES:
                dest = create_project(f"my-{name}", template=name,
                                      parent=tmp)
                self.assertTrue(os.path.isfile(
                    os.path.join(dest, "src", "main.sahl")), name)
                self.assertTrue(os.path.isfile(
                    os.path.join(dest, "sahl.json")), name)
                for rel in DOMAIN_FILES[name]:
                    self.assertTrue(os.path.isfile(
                        os.path.join(dest, rel)), f"{name}: {rel}")
                self.assertEqual(check_target(dest)[2], [], name)
                self.assertEqual(doctor(dest)[0], [], name)
                smoke = run_sahl(os.path.join(dest, "tests",
                                              "smoke.sahl"))
                self.assertEqual(smoke.returncode, 0,
                                 name + smoke.stderr)


class Programs12Test(unittest.TestCase):
    def test_thirty_programs_all_run(self):
        runner = load_tool("example_runner")
        report = runner.run_examples(only="programs12")
        self.assertEqual(report["total"], 30)
        self.assertEqual(report["failed"], [], report["results"])
        self.assertEqual(report["passed"], 30)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs12/01-restaurant-bill.sahl":
                "فاتورة 800 وبقشيش 12% على 4: 224 جنيه للفرد",
            "examples/programs12/04-leap-year.sahl": "2024: كبيسة",
            "examples/programs12/09-factorial.sahl": "مضروب 5: 120",
            "examples/programs12/11-bubble-sort.sahl": "[1، 2، 3، 7، 8، 9]",
            "examples/programs12/20-league-points.sahl":
                "الأهلي: 33 نقطة",
            "examples/programs12/30-task-priority.sahl":
                "مذاكرة امتحان: 15 نقطة (عالية)",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_programs12_readme_and_titles(self):
        folder = os.path.join(ROOT, "examples", "programs12")
        self.assertTrue(os.path.isfile(os.path.join(folder,
                                                    "README.md")))
        files = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        self.assertEqual(len(files), 30)
        for fn in files:
            text = open(os.path.join(folder, fn),
                        encoding="utf-8").read()
            self.assertTrue(text.startswith("# "), fn)
            self.assertIn("دالة ", text, fn)


class AgentToolsTest(unittest.TestCase):
    def test_template_scaffold_check(self):
        tool = load_tool("template_scaffold_check")
        report = tool.check_templates(list(NEW_TEMPLATES))
        self.assertEqual(report["total"], 4)
        self.assertEqual(report["failed"], [], report["results"])
        self.assertEqual(report["passed"], 4)
        for result in report["results"]:
            self.assertGreaterEqual(result["files"], 30, result)
            self.assertTrue(result["smoke_first_line"], result)
        unknown = tool.check_template("مش-موجود")
        self.assertFalse(unknown["ok"])
        self.assertIn("مش معروف", unknown["errors"][0])
        self.assertEqual(tool.main(["--only", "مش-موجود"]), 2)

    def test_example_catalog(self):
        tool = load_tool("example_catalog")
        catalog = tool.build_catalog(only="programs12")
        self.assertEqual(catalog["group_count"], 1)
        self.assertEqual(catalog["total_programs"], 30)
        self.assertEqual(catalog["problems"], [])
        self.assertEqual(catalog["warnings"], [])
        group = catalog["groups"][0]
        self.assertEqual(group["with_function"], 30)
        self.assertGreater(group["lines"], 300)
        full = tool.build_catalog()
        self.assertGreaterEqual(full["group_count"], 12)
        self.assertGreaterEqual(full["total_programs"], 164)
        self.assertEqual(full["problems"], [])
        self.assertEqual(tool.main(["--only", "programs99"]), 2)
        # مجموعة مصطنعة بمشاكل: بتتبلغ بالاسم و--check بيفشل
        with tempfile.TemporaryDirectory() as tmp:
            group_dir = os.path.join(tmp, "examples", "programsX")
            os.makedirs(group_dir)
            open(os.path.join(group_dir, "01-empty.sahl"), "w").close()
            with open(os.path.join(group_dir, "02-notitle.sahl"), "w",
                      encoding="utf-8") as f:
                f.write('اطبع 1\n')
            bad = tool.describe_group(group_dir, root=tmp)
            joined = " ".join(bad["problems"])
            self.assertIn("ملف فاضي", joined)
            self.assertIn("عنوان تعليقي", joined)
            self.assertTrue(bad["warnings"])  # مفيش README

    def test_program_output_snapshot_and_drift(self):
        tool = load_tool("program_output_snapshot")
        snapshot = tool.take_snapshot("programs12")
        self.assertEqual(snapshot["total"], 30)
        self.assertEqual(snapshot["failed"], [])
        self.assertEqual(tool.compare_snapshot(snapshot, snapshot), [])
        # انحراف مصطنع: ناتج اتغير + برنامج اختفى + جديد
        import copy
        mutated = copy.deepcopy(snapshot)
        mutated["entries"][0]["sha256"] = "0" * 64
        mutated["entries"][0]["first_line"] = "ناتج مختلف"
        removed = mutated["entries"].pop(1)
        mutated["entries"].append({
            "path": "examples/programs12/99-new.sahl", "ok": True,
            "first_line": "جديد", "output_lines": 1,
            "sha256": "f" * 64, "error_tail": []})
        drift = tool.compare_snapshot(snapshot, mutated)
        kinds = {d["path"]: d["kind"] for d in drift}
        self.assertEqual(kinds[snapshot["entries"][0]["path"]],
                         "changed")
        self.assertEqual(kinds[removed["path"]], "missing")
        self.assertEqual(
            kinds["examples/programs12/99-new.sahl"], "new")
        self.assertEqual(tool.main(["--only", "programs99"]), 2)
        self.assertEqual(tool.discover("مش-مجموعة"), [])


class GuidesTest(unittest.TestCase):
    def test_wave_doc_and_guides_linked_code_runs(self):
        index = open(os.path.join(ROOT, "docs", "guides-index.md"),
                     encoding="utf-8").read()
        guide_tool = load_tool("guide_code_runner")
        for guide in GUIDES:
            path = os.path.join(ROOT, "docs", guide)
            self.assertTrue(os.path.isfile(path), guide)
            self.assertIn(f"({guide})", index, guide)
            report = guide_tool.check_guide(path)
            self.assertEqual(report["failed"], [],
                             (guide, report["results"]))
            self.assertGreaterEqual(report["passed"], 1, guide)
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "wave38-templates.md"),
                        encoding="utf-8").read()
        for needle in ("clinic", "library", "car", "focus",
                       "programs12", "template_scaffold_check.py",
                       "example_catalog.py",
                       "program_output_snapshot.py",
                       "مش حجز طبي حقيقي"):
            self.assertIn(needle, wave_doc, needle)

    def test_templates_documented_for_docs_audit(self):
        agents = open(os.path.join(ROOT, "AGENTS.md"),
                      encoding="utf-8").read()
        guide = open(os.path.join(
            ROOT, "docs", "templates-examples-wave24.md"),
            encoding="utf-8").read()
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", agents, name)
            self.assertIn(f"`{name}`", guide, name)
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools",
                                          "docs_audit.py"),
             "--quick"], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
