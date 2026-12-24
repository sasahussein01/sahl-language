#!/usr/bin/env python3
"""اختبارات موجة 41 — قوالب وأمثلة وأدوات:
- 4 قوالب شجرة كاملة جديدة (sports/cinema/delivery/jobs)
  مسجلة في السقالة: 40 قالباً كلها على القرص.
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- 30 برنامج أمثلة في examples/programs15 (المجموع 254).
- أدوات template_coverage وexample_domain_stats
  وpending_upload_manifest.
- وثيقة الموجة وتوثيق القوالب في AGENTS.md والدليل.
شغلها: python3 tests/test_wave41_templates.py"""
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

NEW_TEMPLATES = ("sports", "cinema", "delivery", "jobs")
DOMAIN_FILES = {
    "sports": ("src/models/team.sahl", "src/services/sports.sahl",
               "src/components/match_card.sahl"),
    "cinema": ("src/models/movie.sahl", "src/services/cinema.sahl",
               "src/components/movie_card.sahl"),
    "delivery": ("src/models/order.sahl", "src/services/delivery.sahl",
                 "src/components/order_card.sahl"),
    "jobs": ("src/models/opportunity.sahl", "src/services/jobs.sahl",
             "src/components/job_card.sahl"),
}
HONEST_LIMITS = {
    "sports": "مش بث مباريات ولا نتائج مباشرة",
    "cinema": "مش حجز سينما ولا بث أفلام",
    "delivery": "مش تطبيق توصيل حقيقي ولا دفع",
    "jobs": "مش منصة توظيف ولا تقديم رسمي",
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
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-w41-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


class RegistrationTest(unittest.TestCase):
    def test_forty_registered_with_variants(self):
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


class Programs15Test(unittest.TestCase):
    def test_thirty_programs_all_run(self):
        runner = load_tool("example_runner")
        report = runner.run_examples(only="programs15")
        self.assertEqual(report["total"], 30)
        self.assertEqual(report["failed"], [], report["results"])
        self.assertEqual(report["passed"], 30)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs15/01-sports-team-points.sahl":
                "10 فوز و4 تعادل: 34 نقطة",
            "examples/programs15/02-cinema-ticket-cost.sahl":
                "4 تذاكر في 120 جنيه: 480 جنيه",
            "examples/programs15/03-delivery-order-total.sahl":
                "وجبة 250 ورسوم 40: 290 جنيه",
            "examples/programs15/04-jobs-reply-rate.sahl":
                "6 ردود من 20 تقديم: 30%",
            "examples/programs15/12-jobs-salary-net.sahl":
                "راتب 12000 وخصم 10%: صافي 10800 جنيه",
            "examples/programs15/21-sports-stadium-rows.sahl":
                "مدرج 25 صف في 40 كرسي: 1000 كرسي",
            "examples/programs15/27-delivery-discount-save.sahl":
                "طلب 400 وخصم 15%: توفير 60 جنيه",
            "examples/programs15/30-jobs-offer-compare.sahl":
                "عرض 15000 وعرض 13500: فرق 1500 جنيه",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_total_programs_254(self):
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
    def test_template_coverage_complete(self):
        report = load_tool("template_coverage").build_coverage()
        self.assertEqual(report["registered"], 58)
        self.assertEqual(report["complete"], 58)
        self.assertEqual(report["incomplete"], [])

    def test_example_domain_stats(self):
        stats = load_tool("example_domain_stats").build_stats()
        self.assertEqual(stats["total_programs"], 368)
        self.assertEqual(stats["by_dir"]["programs15"]["programs"], 30)
        self.assertGreaterEqual(stats["by_domain"]["sports"], 5)
        self.assertGreaterEqual(stats["by_domain"]["jobs"], 5)

    def test_pending_upload_manifest(self):
        tool = load_tool("pending_upload_manifest")
        manifest = tool.build_manifest(
            ["templates/sports", "examples/programs15"])
        self.assertEqual(manifest["repo"],
                         "sasahussein01/sahl-language")
        self.assertEqual(manifest["file_count"], 60)
        for entry in manifest["files"]:
            self.assertEqual(len(entry["sha256"]), 64)
            self.assertGreater(entry["bytes"], 0)
        with self.assertRaises(FileNotFoundError):
            tool.build_manifest(["templates/no-such-template"])


class DocsTest(unittest.TestCase):
    def test_wave_doc_and_templates_documented(self):
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "wave41-templates.md"),
                        encoding="utf-8").read()
        for needle in ("sports", "cinema", "delivery", "jobs",
                       "programs15", "254", "40 مسجلاً",
                       "مش منصة توظيف", "pending_upload_manifest"):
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
