#!/usr/bin/env python3
"""اختبارات موجة 42 — قوالب وأمثلة وأدوات:
- 4 قوالب شجرة كاملة جديدة (pharmacy/housing/farming/freelance)
  مسجلة في السقالة: 44 قالباً كلها على القرص.
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- 30 برنامج أمثلة في examples/programs16 (المجموع 284).
- أدوات example_duplicate_check وtemplate_icon_audit
  وagent_handoff_pack.
- وثيقة الموجة وتوثيق القوالب في AGENTS.md والدليل.
شغلها: python3 tests/test_wave42_templates.py"""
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

NEW_TEMPLATES = ("pharmacy", "housing", "farming", "freelance")
DOMAIN_FILES = {
    "pharmacy": ("src/models/medicine.sahl", "src/services/pharmacy.sahl",
                 "src/components/medicine_card.sahl"),
    "housing": ("src/models/apartment.sahl", "src/services/housing.sahl",
                "src/components/apartment_card.sahl"),
    "farming": ("src/models/crop.sahl", "src/services/farming.sahl",
                "src/components/crop_card.sahl"),
    "freelance": ("src/models/project.sahl", "src/services/freelance.sahl",
                  "src/components/project_card.sahl"),
}
HONEST_LIMITS = {
    "pharmacy": "مش نصيحة طبية ولا طلب دواء",
    "housing": "مش سمسرة ولا حجز شقة",
    "farming": "مش إرشاد زراعي رسمي",
    "freelance": "مش منصة عمل حر ولا دفع",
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
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-w42-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


class RegistrationTest(unittest.TestCase):
    def test_forty_four_registered_with_variants(self):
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


class Programs16Test(unittest.TestCase):
    def test_thirty_programs_all_run(self):
        runner = load_tool("example_runner")
        report = runner.run_examples(only="programs16")
        self.assertEqual(report["total"], 30)
        self.assertEqual(report["failed"], [], report["results"])
        self.assertEqual(report["passed"], 30)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs16/01-pharmacy-dose-total.sahl":
                "3 مرات يومياً لمدة 14 يوم: 42 جرعة",
            "examples/programs16/02-housing-rent-year.sahl":
                "إيجار 4500 في الشهر: 54000 جنيه في السنة",
            "examples/programs16/03-farming-water-rows.sahl":
                "ري 8 صفوف في 120 لتر: 960 لتر",
            "examples/programs16/04-freelance-hourly-pay.sahl":
                "20 ساعة في 250 جنيه: 5000 جنيه",
            "examples/programs16/06-housing-deposit.sahl":
                "مقدم 20% من شقة 900000: 180000 جنيه",
            "examples/programs16/09-pharmacy-adherence-rate.sahl":
                "24 جرعة من 30: التزام 80%",
            "examples/programs16/27-farming-crop-profit.sahl":
                "بيع 60000 وتكلفة 38000: ربح 22000 جنيه",
            "examples/programs16/30-housing-savings-goal.sahl":
                "هدف مقدم 180000 بادخار 15000 شهرياً: 12 شهر",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_total_programs_284(self):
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
    def test_no_duplicate_examples(self):
        report = load_tool("example_duplicate_check").build_report()
        self.assertEqual(report["total_programs"], 368)
        self.assertEqual(report["unique_sources"], 368)
        self.assertEqual(report["duplicate_sources"], [])
        self.assertEqual(report["duplicate_names"], [])

    def test_duplicate_check_detects_copy(self):
        tool = load_tool("example_duplicate_check")
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "examples", "programs")
            os.makedirs(folder)
            src = 'اطبع "أهلا"\n'
            open(os.path.join(folder, "a.sahl"), "w",
                 encoding="utf-8").write("# تعليق\n" + src)
            open(os.path.join(folder, "b.sahl"), "w",
                 encoding="utf-8").write(src + "\n")
            report = tool.build_report(root=tmp)
            self.assertEqual(report["total_programs"], 2)
            self.assertEqual(len(report["duplicate_sources"]), 1)

    def test_template_icons_consistent(self):
        report = load_tool("template_icon_audit").build_report()
        self.assertEqual(report["registered"], 58)
        self.assertEqual(report["consistent"], 58)
        self.assertEqual(report["broken"], [])

    def test_agent_handoff_pack(self):
        pack = load_tool("agent_handoff_pack").build_pack()
        self.assertEqual(pack["templates_registered"], 58)
        self.assertEqual(pack["templates_on_disk"], 58)
        self.assertEqual(pack["templates_missing_on_disk"], [])
        self.assertEqual(pack["templates_unregistered"], [])
        self.assertEqual(pack["programs_total"], 368)
        self.assertEqual(pack["programs_by_dir"]["programs16"], 30)
        self.assertGreaterEqual(pack["tools"], 26)
        self.assertIn("wave42-templates.md", pack["latest_wave_docs"])


class DocsTest(unittest.TestCase):
    def test_wave_doc_and_templates_documented(self):
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "wave42-templates.md"),
                        encoding="utf-8").read()
        for needle in ("pharmacy", "housing", "farming", "freelance",
                       "programs16", "284", "44 مسجلاً",
                       "مش نصيحة طبية", "agent_handoff_pack"):
            self.assertIn(needle, wave_doc, needle)
        agents = open(os.path.join(ROOT, "AGENTS.md"),
                      encoding="utf-8").read()
        guide = open(os.path.join(
            ROOT, "docs", "templates-examples-wave24.md"),
            encoding="utf-8").read()
        for name in TEMPLATES:
            self.assertIn(f"`{name}`", agents, name)
            self.assertIn(f"`{name}`", guide, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
