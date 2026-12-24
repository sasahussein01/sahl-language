#!/usr/bin/env python3
"""اختبارات موجة 39 — قوالب وأمثلة وتدقيق تغطية مجالات:
- 4 قوالب شجرة كاملة جديدة في مجالات كانت غايبة
  (garden/pets/photography/home): تسجيل في السقالة
  (32 قالباً)، 30 ملفاً لكل قالب، ملفات مجال حقيقية، حدود
  صريحة، فحص دلالي وdoctor و3 صفحات، تشغيل منطق ودخان
  وشاشة رئيسية بالمفسر، وإنشاء مشروع من كل قالب وفحصه.
- عدّادات كتالوج القوالب الصادقة بعد الموجة: 32 مسجلاً،
  28 على القرص، 24 شجرة كاملة، والـvariant-only الأربعة
  القدام لسه متبلغين كفجوة.
- 30 برنامج أمثلة في examples/programs13 بيشتغلوا كلهم
  بالمفسر ونواتج مختارة ثابتة حرفياً.
- وثيقة الموجة وتوثيق القوالب في AGENTS.md ودليل القوالب
  مع تدقيق توثيق سريع.
شغلها: python3 tests/test_wave39_templates.py"""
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

NEW_TEMPLATES = ("garden", "pets", "photography", "home")
DOMAIN_FILES = {
    "garden": ("src/models/plant.sahl", "src/services/garden.sahl",
               "src/components/plant_card.sahl"),
    "pets": ("src/models/pet.sahl", "src/services/pets.sahl",
             "src/components/pet_card.sahl"),
    "photography": ("src/models/photo.sahl",
                    "src/services/photography.sahl",
                    "src/components/photo_card.sahl"),
    "home": ("src/models/home_task.sahl", "src/services/home.sahl",
             "src/components/home_card.sahl"),
}
HONEST_LIMITS = {
    "garden": "مش حساس رطوبة ولا ري تلقائي",
    "pets": "مش بديل طبيب بيطري",
    "photography": "مش بيصور بنفسه",
    "home": "مش فني صيانة ولا دفع فواتير حقيقي",
}
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sahl(path):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-w39-"))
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
        self.assertEqual(len(TEMPLATES), 58)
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
                self.assertTrue(smoke.stdout.strip(), name)


class CoverageAuditTest(unittest.TestCase):
    def test_template_catalog_counts_after_wave(self):
        catalog = load_tool("template_catalog").build_catalog()
        self.assertEqual(catalog["registered"], 58)
        self.assertEqual(catalog["on_disk"], 58)
        self.assertEqual(catalog["full_tree"], 58)
        self.assertEqual(sorted(catalog["variant_only"]), [])  # موجة 40: مفيش variant-only
        self.assertEqual(catalog["unregistered_dirs"], [])
        self.assertEqual(catalog["problems"], [])
        by_name = {e["name"]: e for e in catalog["templates"]}
        for name in NEW_TEMPLATES:
            self.assertTrue(by_name[name]["full_tree"], name)
            self.assertEqual(by_name[name]["files"], 30, name)
            self.assertEqual(len(by_name[name]["pages"]), 3, name)


class Programs13Test(unittest.TestCase):
    def test_thirty_programs_all_run(self):
        runner = load_tool("example_runner")
        report = runner.run_examples(only="programs13")
        self.assertEqual(report["total"], 30)
        self.assertEqual(report["failed"], [], report["results"])
        self.assertEqual(report["passed"], 30)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs13/01-garden-water.sahl":
                "ري 6 نباتات بلترين: 12 لتر",
            "examples/programs13/02-pet-food.sahl":
                "قط 4 كجم: 80 جرام في اليوم",
            "examples/programs13/03-photo-storage.sahl":
                "25 صورة في 4 ميجا: 100 ميجا",
            "examples/programs13/04-home-budget.sahl":
                "دخل 20000 ونسبة 5%: 1000 جنيه",
            "examples/programs13/11-lens-focal.sahl":
                "عدسة 35مم: قياسية قريبة من العين",
            "examples/programs13/18-aquarium-volume.sahl":
                "حوض 60 في 30 في 40 سم: 72 لتر",
            "examples/programs13/23-golden-hour.sahl":
                "الساعة 16:30 والذهبية 17:30: متبقي 60 دقيقة",
            "examples/programs13/30-cleaning-rota.sahl":
                "مطبخ: 4 مهام",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_programs13_readme_and_titles(self):
        folder = os.path.join(ROOT, "examples", "programs13")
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


class DocsTest(unittest.TestCase):
    def test_wave_doc_and_templates_documented(self):
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "wave39-templates.md"),
                        encoding="utf-8").read()
        for needle in ("garden", "pets", "photography", "home",
                       "programs13", "variant-only",
                       "مش بديل طبيب بيطري", "194"):
            self.assertIn(needle, wave_doc, needle)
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
