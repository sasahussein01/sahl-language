#!/usr/bin/env python3
"""اختبارات موجة أدوات+أمثلة+قوالب+أدلة فوق 2.1.0:
- 4 قوالب شجرة كاملة جديدة (health/recipes/inventory/journal):
  تسجيل في السقالة، 30 ملفاً، ملفات مجال حقيقية، فحص دلالي،
  اختبارات منطق ودخان بالمفسر، وإنشاء مشروع من كل قالب.
- 30 برنامج أمثلة في examples/programs11 بيشتغلوا كلهم بالمفسر
  ونواتج مختارة ثابتة حرفياً.
- 4 أدوات وكلاء جديدة في tools/ (موجز مشروع، كتالوج قوالب،
  بحث أمثلة، مشغّل كتل كود أدلة) بوظائفها وحدودها الصريحة.
- 5 أدلة جديدة كتل كودها بتشتغل وروابطها في فهرس الأدلة.
شغلها: python3 tests/test_tools_examples_templates_wave.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.project import check_target, doctor  # noqa: E402
from sahl_lang.scaffolder import TEMPLATES, _VARIANTS, create_project  # noqa: E402

NEW_TEMPLATES = ("health", "recipes", "inventory", "journal")
DOMAIN_FILES = {
    "health": ("src/models/measurement.sahl", "src/services/health.sahl",
               "src/components/habit_card.sahl"),
    "recipes": ("src/models/recipe.sahl", "src/services/recipes.sahl",
                "src/components/recipe_card.sahl"),
    "inventory": ("src/models/item.sahl", "src/services/inventory.sahl",
                  "src/components/item_card.sahl"),
    "journal": ("src/models/entry.sahl", "src/services/journal.sahl",
                "src/components/entry_card.sahl"),
}
GUIDES = ("guide-new-templates.md", "guide-agent-tools.md",
          "guide-examples-programs11.md", "guide-health-app.md",
          "guide-recipes-inventory-journal.md")


def load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sahl(path):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-test-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


class NewTemplatesTest(unittest.TestCase):
    def test_registered_with_variants(self):
        self.assertEqual(len(TEMPLATES), 28)
        for name in NEW_TEMPLATES:
            self.assertIn(name, TEMPLATES)
            self.assertIn(name, _VARIANTS)
            self.assertTrue(_VARIANTS[name]["home"].strip())

    def test_full_tree_and_domain_files(self):
        for name in NEW_TEMPLATES:
            folder = os.path.join(ROOT, "templates", name)
            files = []
            for dirpath, _dirs, filenames in os.walk(folder):
                for fn in filenames:
                    files.append(os.path.relpath(
                        os.path.join(dirpath, fn), folder))
            self.assertEqual(len(files), 30, (name, sorted(files)))
            for rel in DOMAIN_FILES[name]:
                self.assertIn(rel, files, name)
            manifest = json.load(open(os.path.join(folder, "sahl.json"),
                                      encoding="utf-8"))
            self.assertEqual(manifest["package"], f"com.mostafa.{name}")
            self.assertEqual(manifest["entry"], "src/main.sahl")
            # سهل بس: مفيش Java/Kotlin في شجرة القالب
            self.assertFalse([f for f in files
                              if f.endswith((".java", ".kt"))], name)

    def test_check_doctor_and_logic_tests(self):
        for name in NEW_TEMPLATES:
            folder = os.path.join(ROOT, "templates", name)
            self.assertEqual(check_target(folder)[2], [], name)
            errors, warnings, stats = doctor(folder)
            self.assertEqual(errors, [], name)
            self.assertEqual(stats["pages"], 3, name)
            for test_file in ("test_main.sahl", "smoke.sahl"):
                result = run_sahl(os.path.join(folder, "tests", test_file))
                self.assertEqual(result.returncode, 0,
                                 name + test_file + result.stderr)
                self.assertTrue(result.stdout.strip(), name + test_file)

    def test_create_project_from_each(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in NEW_TEMPLATES:
                dest = create_project(f"my-{name}", template=name,
                                      parent=tmp)
                self.assertTrue(os.path.isfile(
                    os.path.join(dest, "src", "main.sahl")), name)
                self.assertTrue(os.path.isfile(
                    os.path.join(dest, "sahl.json")), name)
                self.assertEqual(check_target(dest)[2], [], name)


class Programs11Test(unittest.TestCase):
    def test_thirty_programs_all_run(self):
        runner = load_tool("example_runner")
        report = runner.run_examples(only="programs11")
        self.assertEqual(report["total"], 30)
        self.assertEqual(report["failed"], [], report["results"])
        self.assertEqual(report["passed"], 30)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs11/01-savings-goal.sahl":
                "هدف 12000 بادخار 1500: 8 شهور",
            "examples/programs11/04-collatz.sahl":
                "6 وصل لواحد في 8 خطوة",
            "examples/programs11/16-binary-search.sahl": "مكان 19: 3",
            "examples/programs11/28-roman-numerals.sahl": "4 = IV",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)


class AgentToolsTest(unittest.TestCase):
    def test_template_catalog_honest_counts(self):
        catalog_tool = load_tool("template_catalog")
        catalog = catalog_tool.build_catalog()
        self.assertEqual(catalog["registered"], 28)
        self.assertEqual(catalog["on_disk"], 24)
        self.assertGreaterEqual(catalog["full_tree"], 20)
        self.assertEqual(sorted(catalog["variant_only"]),
                         ["browser", "game", "media", "study"])
        self.assertEqual(catalog["problems"], [])
        by_name = {e["name"]: e for e in catalog["templates"]}
        for name in NEW_TEMPLATES:
            self.assertTrue(by_name[name]["full_tree"], name)
            self.assertEqual(by_name[name]["files"], 30, name)
            self.assertEqual(len(by_name[name]["pages"]), 3, name)
        # القوالب القديمة الأخف متبلغة بناقصها، مش متجملة
        self.assertFalse(by_name["app"]["full_tree"])
        self.assertTrue(by_name["app"]["missing_standard"])

    def test_agent_brief_health_and_warnings(self):
        brief_tool = load_tool("agent_brief")
        brief = brief_tool.build_brief(
            os.path.join(ROOT, "templates", "health"))
        self.assertEqual(brief["package"], "com.mostafa.health")
        self.assertEqual(brief["pages"],
                         ["الرئيسية", "القياسات", "الإعدادات"])
        self.assertEqual(len(brief["areas"]["screens"]), 3)
        self.assertEqual(brief["warnings"], [])
        self.assertIn("doctor", brief["suggested_commands"][0])
        # مشروع ناقص: تحذيرات صريحة وسر من غير طبع قيمته
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "main.sahl"), "w",
                      encoding="utf-8") as f:
                f.write('متغير مفتاح = "api_key = \''
                        'sk-live-1234567890abcdef\'"\n')
            weak = brief_tool.build_brief(tmp)
            joined = " ".join(weak["warnings"])
            self.assertIn("sahl.json", joined)
            self.assertIn("أسرار محتملة", joined)
            self.assertNotIn("sk-live", json.dumps(weak,
                                                    ensure_ascii=False))
        self.assertIn("error", brief_tool.build_brief(
            os.path.join(ROOT, "مش-موجود")))

    def test_example_search(self):
        search_tool = load_tool("example_search")
        collatz = search_tool.search_examples("كولاتز")
        self.assertEqual([r["path"] for r in collatz],
                         ["examples/programs11/04-collatz.sahl"])
        bmi = search_tool.search_examples("مؤشر كتلة")
        self.assertIn("examples/programs11/21-bmi-report.sahl",
                      [r["path"] for r in bmi])
        self.assertEqual(search_tool.search_examples("كلمة-مش-موجودة-خالص"),
                         [])
        self.assertEqual(search_tool.search_examples(""), [])

    def test_guide_code_runner(self):
        guide_tool = load_tool("guide_code_runner")
        blocks = guide_tool.extract_blocks(
            "# دليل\n\n```sahl\nاطبع 1\n```\n\n"
            "```sahl\n# تخطي: مثال واجهة\nاطبع 2\n```\n")
        self.assertEqual(len(blocks), 2)
        self.assertFalse(blocks[0]["skip"])
        self.assertTrue(blocks[1]["skip"])
        report = guide_tool.check_guide(
            os.path.join(ROOT, "docs", "guide-health-app.md"))
        self.assertEqual(report["blocks"], 3)
        self.assertEqual(report["passed"], 3)
        self.assertEqual(report["failed"], [])


class GuidesTest(unittest.TestCase):
    def test_guides_exist_linked_and_code_runs(self):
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

    def test_templates_documented_for_docs_audit(self):
        agents = open(os.path.join(ROOT, "AGENTS.md"),
                      encoding="utf-8").read()
        guide = open(os.path.join(
            ROOT, "docs", "templates-examples-wave24.md"),
            encoding="utf-8").read()
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", agents, name)
            self.assertIn(f"`{name}`", guide, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
