#!/usr/bin/env python3
"""اختبارات موجة L — قوالب وأمثلة وأدوات:
- 8 قوالب شجرة كاملة جديدة (tailoring/florist/beekeeping/
  camping/printing/optics/stationery/veterinary) مسجلة في
  السقالة: 58 قالباً كلها على القرص.
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- 48 برنامج أمثلة في examples/programs18 (المجموع 368).
- أدوات template_palette_audit وtemplate_storage_key_audit
  وtemplate_permission_audit وexample_complexity_audit
  وdocs_wave_coverage، مع كشف اصطناعي لكل كسر.
- وثيقة الموجة والدليلان وتوثيق القوالب في AGENTS.md والدليل.
شغلها: python3 tests/test_waveL_templates.py"""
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

NEW_TEMPLATES = ("tailoring", "florist", "beekeeping", "camping",
                 "printing", "optics", "stationery", "veterinary")
DOMAIN_FILES = {
    "tailoring": ("src/models/garment_order.sahl",
                  "src/services/tailoring.sahl",
                  "src/components/garment_order_card.sahl"),
    "florist": ("src/models/bouquet_order.sahl",
                "src/services/florist.sahl",
                "src/components/bouquet_order_card.sahl"),
    "beekeeping": ("src/models/hive_record.sahl",
                   "src/services/beekeeping.sahl",
                   "src/components/hive_record_card.sahl"),
    "camping": ("src/models/camp_trip.sahl",
                "src/services/camping.sahl",
                "src/components/camp_trip_card.sahl"),
    "printing": ("src/models/print_job.sahl",
                 "src/services/printing.sahl",
                 "src/components/print_job_card.sahl"),
    "optics": ("src/models/glasses_order.sahl",
               "src/services/optics.sahl",
               "src/components/glasses_order_card.sahl"),
    "stationery": ("src/models/stationery_order.sahl",
                   "src/services/stationery.sahl",
                   "src/components/stationery_order_card.sahl"),
    "veterinary": ("src/models/pet_visit.sahl",
                   "src/services/veterinary.sahl",
                   "src/components/pet_visit_card.sahl"),
}
HONEST_LIMITS = {
    "tailoring": "مش محل خياطة حقيقي ولا حجز موعد قياس",
    "florist": "مش محل ورد حقيقي ولا توصيل بوكيه",
    "beekeeping": "مش إرشاد تربية نحل رسمي ولا بيع عسل",
    "camping": "مش حجز موقع تخييم ولا دليل سلامة برية",
    "printing": "مش مطبعة حقيقية ولا طلب طباعة أونلاين",
    "optics": "مش كشف نظر ولا تشخيص عين",
    "stationery": "مش محل قرطاسية حقيقي ولا طلب أونلاين",
    "veterinary": "مش تشخيص بيطري ولا وصف علاج",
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
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wL-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


class RegistrationTest(unittest.TestCase):
    def test_fifty_eight_registered_with_variants(self):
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


class Programs18Test(unittest.TestCase):
    def test_forty_eight_programs_all_run(self):
        runner = load_tool("example_runner")
        report = runner.run_examples(only="programs18")
        self.assertEqual(report["total"], 48)
        self.assertEqual(report["failed"], [], report["results"])
        self.assertEqual(report["passed"], 48)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs18/01-tailoring-fabric-meters.sahl":
                "قماش 4 فساتين في 3 متر: 12 متر",
            "examples/programs18/02-florist-stems-total.sahl":
                "سيقان 8 بوكيهات في 24: 192 ساق",
            "examples/programs18/03-beekeeping-honey-season.sahl":
                "عسل 20 خلية في 14 كيلو: 280 كيلو",
            "examples/programs18/04-camping-water-trip.sahl":
                "ماء 4 أشخاص 3 أيام في 3 لتر: 36 لتر",
            "examples/programs18/05-printing-paper-pages.sahl":
                "طباعة 250 نسخة في 40 صفحة: 10000 صفحة",
            "examples/programs18/06-optics-lenses-total.sahl":
                "عدسات 35 نظارة في 2: 70 عدسة",
            "examples/programs18/07-stationery-notebooks-total.sahl":
                "كشاكيل 45 طالب في 8: 360 كشكول",
            "examples/programs18/08-veterinary-vaccine-doses.sahl":
                "تطعيم 28 حيوان في 3 جرعات: 84 جرعة",
            "examples/programs18/29-printing-booklets.sahl":
                "كتاب 320 صفحة وملزمة 16: 20 ملزمة",
            "examples/programs18/48-veterinary-litter-kilos.sahl":
                "رمل 4 أسابيع في 3 كيلو: 12 كيلو",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_total_programs_368(self):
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
    def test_palette_audit_calm_and_detects_neon(self):
        tool = load_tool("template_palette_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], 58)
        self.assertEqual(report["calm"], 58)
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["min_accent_contrast"], 4.5)
        self.assertGreaterEqual(report["min_text_contrast"], 7.0)
        self.assertLessEqual(report["max_saturation"], 0.75)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
        self.assertAlmostEqual(
            tool.contrast_ratio("#000000", "#FFFFFF"), 21.0, places=1)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "templates", "neon", "design")
            os.makedirs(folder)
            json.dump({"color": {"accent": "#FF00FF",
                                 "accentSoft": "#FFCCFF",
                                 "background": "#FFFFFF",
                                 "surface": "#FFFFFF",
                                 "text": "#EEEEEE"}},
                      open(os.path.join(folder, "tokens.json"), "w"))
            bad = tool.build_report(root=tmp, templates=("neon",))
            self.assertEqual(bad["broken"], ["neon"])
            self.assertTrue(bad["templates"][0]["issues"])

    def test_storage_key_audit_isolated_and_detects_prefix(self):
        tool = load_tool("template_storage_key_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], 58)
        self.assertEqual(report["isolated"], 58)
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["full_key_collisions"], {})
        self.assertGreaterEqual(report["total_keys"], 281)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["prefix"], name + "_", name)
            self.assertEqual(row["key_count"], 5, name)
        with tempfile.TemporaryDirectory() as tmp:
            for name, prefix in (("alpha", "shared_"),
                                 ("beta", "shared_")):
                folder = os.path.join(tmp, "templates", name,
                                      "src", "services")
                os.makedirs(folder)
                open(os.path.join(folder, "storage.sahl"), "w",
                     encoding="utf-8").write(
                         f'دالة احفظ_قيمة(م، ق) {{\n'
                         f'    احفظ("{prefix}" + م، ق)\n}}\n')
                open(os.path.join(folder, "logic.sahl"), "w",
                     encoding="utf-8").write(
                         'احفظ_قيمة("عدد", "1")\n')
            bad = tool.build_report(root=tmp,
                                    templates=("alpha", "beta"))
            self.assertEqual(sorted(bad["broken"]), ["alpha", "beta"])
            self.assertIn("shared_عدد", bad["full_key_collisions"])

    def test_permission_audit_consistent_and_detects_mismatch(self):
        tool = load_tool("template_permission_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], 58)
        self.assertEqual(report["consistent"], 58)
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(
            report["permission_distribution"]["اهتزاز"], 57)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["permissions"],
                             ["اشعارات", "اهتزاز"], name)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "templates", "alpha")
            os.makedirs(os.path.join(folder, "config"))
            os.makedirs(os.path.join(folder, "src"))
            json.dump({"permissions": ["اهتزاز"]},
                      open(os.path.join(folder, "sahl.json"), "w"))
            json.dump({"permissions": ["اهتزاز", "انترنت"]},
                      open(os.path.join(folder, "config", "app.json"),
                           "w"))
            open(os.path.join(folder, "src", "main.sahl"), "w",
                 encoding="utf-8").write('تطبيق "أ" { صلاحية "اهتزاز" }\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])

    def test_example_complexity_no_thin_and_detects_thin(self):
        tool = load_tool("example_complexity_audit")
        report = tool.build_report()
        self.assertEqual(report["total_programs"], 368)
        self.assertEqual(report["thin"], [])
        self.assertGreaterEqual(report["with_function"], 303)
        new_rows = [r for r in report["programs"]
                    if "programs18" in r["path"]]
        self.assertEqual(len(new_rows), 48)
        for row in new_rows:
            self.assertEqual(row["functions"], 1, row["path"])
            self.assertEqual(row["prints"], 2, row["path"])
            self.assertFalse(row["thin"], row["path"])
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "examples", "programs")
            os.makedirs(folder)
            open(os.path.join(folder, "tiny.sahl"), "w",
                 encoding="utf-8").write('اطبع 1\n')
            open(os.path.join(folder, "real.sahl"), "w",
                 encoding="utf-8").write(
                     'دالة جمع_عددين(أ، ب) {\n    رجع أ + ب\n}\n'
                     'اطبع جمع_عددين(2, 3)\n')
            bad = tool.build_report(root=tmp)
            self.assertEqual(bad["thin"],
                             ["examples/programs/tiny.sahl"])

    def test_docs_wave_coverage_no_orphans_and_detects_orphan(self):
        tool = load_tool("docs_wave_coverage")
        report = tool.build_report()
        self.assertGreaterEqual(report["total_docs"], 118)
        self.assertEqual(report["orphans"], [])
        by_name = {r["name"]: r for r in report["docs"]}
        for name in ("waveL-templates.md", "guide-waveL-domains.md",
                     "guide-waveL-tools.md"):
            self.assertIn(name, by_name)
            self.assertFalse(by_name[name]["orphan"], name)
            self.assertTrue(by_name[name]["in_guides_index"], name)
        with tempfile.TemporaryDirectory() as tmp:
            docs = os.path.join(tmp, "docs")
            os.makedirs(docs)
            open(os.path.join(docs, "guides-index.md"), "w",
                 encoding="utf-8").write("[أ](a.md)\n")
            open(os.path.join(docs, "a.md"), "w",
                 encoding="utf-8").write("# أ\n")
            open(os.path.join(docs, "lonely.md"), "w",
                 encoding="utf-8").write("# وحيد\n")
            bad = tool.build_report(root=tmp)
            self.assertEqual(bad["orphans"], ["lonely.md"])


class DocsTest(unittest.TestCase):
    def test_wave_doc_and_templates_documented(self):
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "waveL-templates.md"),
                        encoding="utf-8").read()
        for needle in NEW_TEMPLATES + (
                "programs18", "368", "58 مسجلاً", "مش كشف نظر",
                "template_palette_audit",
                "template_storage_key_audit",
                "template_permission_audit",
                "example_complexity_audit", "docs_wave_coverage"):
            self.assertIn(needle, wave_doc, needle)
        guide = open(os.path.join(ROOT, "docs",
                                  "guide-waveL-domains.md"),
                     encoding="utf-8").read()
        for name in NEW_TEMPLATES:
            self.assertIn(f"--template {name}", guide, name)
        tools_guide = open(os.path.join(ROOT, "docs",
                                        "guide-waveL-tools.md"),
                           encoding="utf-8").read()
        for tool in ("template_palette_audit",
                     "template_storage_key_audit",
                     "template_permission_audit",
                     "example_complexity_audit", "docs_wave_coverage"):
            self.assertIn(tool, tools_guide, tool)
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
