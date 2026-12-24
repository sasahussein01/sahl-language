"""اختبارات موجة 24 — قوالب/أمثلة/توثيق: 13 قالب إنشاء+doctor+
فحص دلالي+دخان، 12 برنامج programs4 بنواتج حرفية، تدقيق توثيق
ضد الكود، كتل كود دليل التعلم ودليل اللغة بتشتغل، عدّادات."""
import glob
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.project import check_target, doctor  # noqa: E402
from sahl_lang.scaffolder import TEMPLATES, create_project  # noqa: E402

NEW_TEMPLATES = ("store", "notes", "weather", "game", "study", "fitness")

PROGRAM_OUTPUTS = {
    "loan_calculator.sahl": "1100\n1000",
    "bmi.sahl": "22.9\nطبيعي",
    "caesar_cipher.sahl": "vdko odqjxdjh\nsahl language",
    "roman_numerals.sahl": "MMXXVI\nXLIX\nVIII",
    "binary_search.sahl": "3\n-1",
    "stack_queue.sahl": "ثاني\nسارة\n3",
    "graph_bfs.sahl": "[القاهرة، الجيزة، بنها، الفيوم، طنطا]",
    "csv_stats.sahl": "3\n88.33333333333333\n100",
    "password_strength.sahl": "0\n3\n4",
    "word_frequency.sahl": "2\n2\n5",
    "coin_change.sahl": "8\n1\n3",
    "matrix_multiply.sahl": "[[19، 22]، [43، 50]]",
}


def run_sahl(path):
    env = dict(os.environ, SAHL_FILES_DIR="/tmp/sahl-wave24-test")
    result = subprocess.run(
        [sys.executable, os.path.join(ROOT, "sahl.py"), path],
        capture_output=True, text=True, timeout=30, env=env)
    return result


class TemplatesTest(unittest.TestCase):
    def test_thirteen_templates_including_new_six(self):
        self.assertEqual(len(TEMPLATES), 36)  # +health/recipes/inventory/journal +clinic/library/car/focus (موجة 38) +garden/pets/photography/home (موجة 39) +astronomy/kids/volunteering/events (موجة 40)
        for template in NEW_TEMPLATES:
            self.assertIn(template, TEMPLATES)

    def test_every_template_scaffolds_doctor_check_smoke(self):
        for template in TEMPLATES:
            with tempfile.TemporaryDirectory() as tmp:
                dest = create_project("proj-" + template,
                                      template=template, parent=tmp)
                problems, _warnings, _stats = doctor(dest)
                self.assertEqual(problems, [], template)
                check_target(dest)  # يرمي لو فيه خطأ دلالي
                smoke = run_sahl(os.path.join(dest, "tests", "smoke.sahl"))
                self.assertEqual(smoke.returncode, 0,
                                 template + smoke.stderr)
                self.assertEqual(smoke.stdout.strip(), "مصروف: 50")

    def test_new_templates_honest_limits_in_home(self):
        # حدود صريحة جوه القالب نفسه، مش ادعاء منتج كامل
        expectations = {
            "store": "اربط API حقيقي قبل النشر",
            "weather": "عينة عرض",
            "fitness": "مش تتبع صحي طبي",
            "notes": "مش مزامنة سحابية",
        }
        for template, needle in expectations.items():
            with tempfile.TemporaryDirectory() as tmp:
                dest = create_project("p", template=template, parent=tmp)
                home = open(os.path.join(dest, "src", "screens",
                                         "home.sahl"),
                            encoding="utf-8").read()
                self.assertIn(needle, home, template)

    def test_wave24_showcase_project_and_apk(self):
        showcase = os.path.join(ROOT, "examples", "wave24-showcase")
        problems, _w, _s = doctor(showcase)
        self.assertEqual(problems, [])
        check_target(showcase)
        apk = os.path.join(ROOT, "dist", "SahlWave24.apk")
        self.assertTrue(os.path.isfile(apk))
        self.assertGreater(os.path.getsize(apk), 100_000)


class Programs4Test(unittest.TestCase):
    def test_twelve_programs_exact_outputs(self):
        files = sorted(glob.glob(os.path.join(
            ROOT, "examples", "programs4", "*.sahl")))
        self.assertEqual(len(files), 12)
        for path in files:
            name = os.path.basename(path)
            result = run_sahl(path)
            self.assertEqual(result.returncode, 0, name + result.stderr)
            self.assertEqual(result.stdout.strip(),
                             PROGRAM_OUTPUTS[name], name)

    def test_program_counts_total_74(self):
        total = 0
        for folder in ("programs", "programs2", "programs3", "programs4",
                       "programs5", "programs6", "programs7", "programs8",
                       "programs9"):
            total += len(glob.glob(os.path.join(
                ROOT, "examples", folder, "*.sahl")))
        self.assertEqual(total, 74)


class DocsAuditTest(unittest.TestCase):
    def test_docs_audit_quick_clean(self):
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools", "docs_audit.py"),
             "--quick"], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)

    def test_learn_and_language_guide_code_blocks_run(self):
        for doc in ("learn-in-30-minutes.md", "language-guide.md"):
            text = open(os.path.join(ROOT, "docs", doc),
                        encoding="utf-8").read()
            blocks = re.findall(r"```sahl\n(.*?)```", text, re.S)
            self.assertGreaterEqual(len(blocks), 8, doc)
            for i, block in enumerate(blocks):
                with tempfile.NamedTemporaryFile(
                        "w", suffix=".sahl", delete=False,
                        encoding="utf-8", dir="/tmp") as tmp:
                    tmp.write(block)
                    path = tmp.name
                try:
                    result = run_sahl(path)
                    self.assertEqual(
                        result.returncode, 0,
                        f"{doc} block {i}: {result.stderr}")
                finally:
                    os.unlink(path)

    def test_no_stale_template_or_program_counts(self):
        agents = open(os.path.join(ROOT, "AGENTS.md"),
                      encoding="utf-8").read()
        for template in TEMPLATES:
            self.assertIn(f"`{template}`", agents)
        coverage = open(os.path.join(ROOT, "docs", "coverage.md"),
                        encoding="utf-8").read()
        self.assertIn("74 برنامجاً", coverage)
        guide = open(os.path.join(ROOT, "docs", "language-guide.md"),
                     encoding="utf-8").read()
        self.assertNotIn("لسه مفيش وراثة", guide)


if __name__ == "__main__":
    unittest.main(verbosity=2)
