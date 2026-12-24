#!/usr/bin/env python3
"""اختبارات موجة H — قوالب وأمثلة وأدوات:
- 6 قوالب شجرة كاملة جديدة (charity/bakery/workshop/museum/
  wedding/laundry) مسجلة في السقالة: 50 قالباً كلها على القرص.
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- 36 برنامج أمثلة في examples/programs17 (المجموع 320).
- أدوات template_domain_audit وexample_domain_balance
  وtemplate_starter_matrix وdocs_link_audit.
- وثيقة الموجة والدليل وتوثيق القوالب في AGENTS.md والدليل.
شغلها: python3 tests/test_waveH_templates.py"""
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

NEW_TEMPLATES = ("charity", "bakery", "workshop", "museum",
                 "wedding", "laundry")
DOMAIN_FILES = {
    "charity": ("src/models/campaign.sahl", "src/services/charity.sahl",
                "src/components/campaign_card.sahl"),
    "bakery": ("src/models/bake_order.sahl", "src/services/bakery.sahl",
               "src/components/bake_order_card.sahl"),
    "workshop": ("src/models/repair_job.sahl",
                 "src/services/workshop.sahl",
                 "src/components/repair_job_card.sahl"),
    "museum": ("src/models/exhibit.sahl", "src/services/museum.sahl",
               "src/components/exhibit_card.sahl"),
    "wedding": ("src/models/wedding_plan.sahl",
                "src/services/wedding.sahl",
                "src/components/wedding_plan_card.sahl"),
    "laundry": ("src/models/laundry_order.sahl",
                "src/services/laundry.sahl",
                "src/components/laundry_order_card.sahl"),
}
HONEST_LIMITS = {
    "charity": "مش جمع تبرعات رسمي ولا دفع",
    "bakery": "مش نظام مبيعات ولا مخزون رسمي",
    "workshop": "مش فاتورة رسمية ولا ضمان إصلاح",
    "museum": "مش حجز تذكرة رسمي",
    "wedding": "مش حجز قاعة ولا عقد مع مورد",
    "laundry": "مش مغسلة حقيقية ولا استلام وتسليم",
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
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wH-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


class RegistrationTest(unittest.TestCase):
    def test_fifty_registered_with_variants(self):
        self.assertEqual(len(TEMPLATES), 58)
        for name in TEMPLATES:
            self.assertIn(name, _VARIANTS, name)
            self.assertTrue(_VARIANTS[name]["home"].strip(), name)
            self.assertTrue(os.path.isdir(
                os.path.join(ROOT, "templates", name)), name)
        for name in NEW_TEMPLATES:
            self.assertIn(name, TEMPLATES)


class WaveTemplatesTest(unittest.TestCase):
    def test_full_tree_and_manifest(self):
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
            self.assertFalse([f for f in files
                              if f.endswith((".java", ".kt"))], name)
            manifest = json.load(open(os.path.join(folder, "sahl.json"),
                                      encoding="utf-8"))
            self.assertEqual(manifest["name"], name)
            self.assertEqual(manifest["package"], f"com.mostafa.{name}")
            self.assertEqual(manifest["direction"], "rtl")
            readme = open(os.path.join(folder, "README.md"),
                          encoding="utf-8").read()
            self.assertIn(f"--template {name}", readme, name)
            self.assertIn(HONEST_LIMITS[name], readme, name)
            main_src = open(os.path.join(folder, "src", "main.sahl"),
                            encoding="utf-8").read()
            self.assertIsNone(EMOJI.search(main_src), name)
            self.assertEqual(
                len(re.findall(r'(?m)^\s+صفحة\s+"', main_src)), 3, name)
            service = open(os.path.join(
                folder, "src", "services", name + ".sahl"),
                encoding="utf-8").read()
            self.assertEqual(
                len(re.findall(r"(?m)^دالة\s+", service)), 8, name)

    def test_check_doctor_and_run(self):
        for name in NEW_TEMPLATES:
            folder = os.path.join(ROOT, "templates", name)
            self.assertEqual(check_target(folder)[2], [], name)
            errors, _warnings, stats = doctor(folder)
            self.assertEqual(errors, [], name)
            self.assertEqual(stats["pages"], 3, name)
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

    def test_create_project_from_new_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in NEW_TEMPLATES:
                dest = create_project(f"my-{name}", template=name,
                                      parent=tmp)
                for rel in DOMAIN_FILES[name]:
                    self.assertTrue(os.path.isfile(
                        os.path.join(dest, rel)), f"{name}: {rel}")
                self.assertEqual(check_target(dest)[2], [], name)
                self.assertEqual(doctor(dest)[0], [], name)


class Programs17Test(unittest.TestCase):
    def test_thirty_six_programs_all_run(self):
        runner = load_tool("example_runner")
        report = runner.run_examples(only="programs17")
        self.assertEqual(report["total"], 36)
        self.assertEqual(report["failed"], [], report["results"])
        self.assertEqual(report["passed"], 36)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs17/01-charity-monthly-total.sahl":
                "تبرع 150 شهرياً لمدة 12 شهر: 1800 جنيه",
            "examples/programs17/02-bakery-flour-kilos.sahl":
                "دقيق 1000 رغيف في 80 جرام: 80 كيلو",
            "examples/programs17/03-workshop-total-bill.sahl":
                "أجرة 600 وقطع 1800: 2400 جنيه",
            "examples/programs17/04-museum-family-tickets.sahl":
                "تذاكر كبيرين و3 صغار: 210 جنيه",
            "examples/programs17/05-wedding-invitations.sahl":
                "دعوات 180 ضيف و20 احتياطي: 200 دعوة",
            "examples/programs17/06-laundry-week-cost.sahl":
                "غسيل 6 كيلو مرتين أسبوعياً: 300 جنيه",
            "examples/programs17/13-charity-goal-percent.sahl":
                "جمعنا 36000 من هدف 48000: 75 %",
            "examples/programs17/27-workshop-oil-change.sahl":
                "زيت 4 لتر في 220 جنيه ومصنعية 150: 1030 جنيه",
            "examples/programs17/36-laundry-curtains-area.sahl":
                "ستائر 12 متر في 55 جنيه: 660 جنيه",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_total_programs_320(self):
        total = 0
        examples = os.path.join(ROOT, "examples")
        for entry in sorted(os.listdir(examples)):
            if entry == "programs" or re.fullmatch(r"programs\d+",
                                                   entry):
                total += len([f for f in os.listdir(
                    os.path.join(examples, entry))
                    if f.endswith(".sahl")])
        self.assertEqual(total, 368)


class ToolsTest(unittest.TestCase):
    def test_domain_audit_no_duplicates(self):
        report = load_tool("template_domain_audit").build_report()
        self.assertEqual(report["registered"], 58)
        self.assertEqual(report["with_domain_service"], 58)
        self.assertEqual(report["missing_domain_service"], [])
        self.assertEqual(report["duplicate_functions"], {})
        self.assertGreaterEqual(report["total_domain_functions"], 250)
        for row in report["templates"]:
            if row["name"] in NEW_TEMPLATES:
                self.assertEqual(row["function_count"], 8, row["name"])
                self.assertTrue(row["has_limits"], row["name"])

    def test_domain_audit_detects_duplicate(self):
        tool = load_tool("template_domain_audit")
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("alpha", "beta"):
                folder = os.path.join(tmp, "templates", name,
                                      "src", "services")
                os.makedirs(folder)
                open(os.path.join(folder, name + ".sahl"), "w",
                     encoding="utf-8").write(
                         "دالة حساب_مشترك(قيمة) {\n    رجع قيمة\n}\n")
                open(os.path.join(tmp, "templates", name, "README.md"),
                     "w", encoding="utf-8").write("## حدود صريحة\n")
            report = tool.build_report(root=tmp,
                                       templates=("alpha", "beta"))
            self.assertEqual(
                report["duplicate_functions"],
                {"حساب_مشترك": ["alpha", "beta"]})

    def test_example_domain_balance(self):
        report = load_tool("example_domain_balance").build_report()
        self.assertEqual(report["total_programs"], 368)
        by_domain = {r["domain"]: r for r in report["domains"]}
        for name in NEW_TEMPLATES:
            self.assertEqual(by_domain[name]["count"], 6, name)
            self.assertEqual(by_domain[name]["dirs"], ["programs17"],
                             name)

    def test_starter_matrix(self):
        tool = load_tool("template_starter_matrix")
        matrix = tool.build_matrix()
        self.assertEqual(matrix["registered"], 58)
        self.assertEqual(matrix["full_tree_30"], 58)
        self.assertEqual(matrix["with_both_tests"], 58)
        markdown = tool.render_markdown(matrix)
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", markdown, name)
        for row in matrix["templates"]:
            if row["name"] in NEW_TEMPLATES:
                self.assertEqual(row["files"], 30, row["name"])
                self.assertEqual(row["pages"], 3, row["name"])
                self.assertEqual(row["domain_functions"], 8,
                                 row["name"])

    def test_docs_link_audit_clean_and_detects_broken(self):
        tool = load_tool("docs_link_audit")
        report = tool.build_report()
        self.assertEqual(report["broken"], [])
        self.assertGreater(report["relative_links_checked"], 0)
        with tempfile.TemporaryDirectory() as tmp:
            docs = os.path.join(tmp, "docs")
            os.makedirs(docs)
            open(os.path.join(docs, "a.md"), "w",
                 encoding="utf-8").write(
                     "[موجود](b.md) و[مكسور](missing.md) "
                     "و[خارجي](https://example.com)\n")
            open(os.path.join(docs, "b.md"), "w",
                 encoding="utf-8").write("# ب\n")
            synthetic = tool.build_report(root=tmp)
            self.assertEqual(synthetic["broken_count"], 1)
            self.assertEqual(synthetic["broken"][0]["target"],
                             "missing.md")
            self.assertEqual(synthetic["external_links_skipped"], 1)


class DocsTest(unittest.TestCase):
    def test_wave_doc_and_templates_documented(self):
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "waveH-templates.md"),
                        encoding="utf-8").read()
        for needle in NEW_TEMPLATES + (
                "programs17", "320", "50 مسجلاً", "مش جمع تبرعات رسمي",
                "template_domain_audit", "example_domain_balance",
                "template_starter_matrix", "docs_link_audit"):
            self.assertIn(needle, wave_doc, needle)
        guide = open(os.path.join(ROOT, "docs",
                                  "guide-waveH-domains.md"),
                     encoding="utf-8").read()
        for name in NEW_TEMPLATES:
            self.assertIn(f"--template {name}", guide, name)
        agents = open(os.path.join(ROOT, "AGENTS.md"),
                      encoding="utf-8").read()
        templates_doc = open(os.path.join(
            ROOT, "docs", "templates-examples-wave24.md"),
            encoding="utf-8").read()
        for name in TEMPLATES:
            self.assertIn(f"`{name}`", agents, name)
            self.assertIn(f"`{name}`", templates_doc, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
