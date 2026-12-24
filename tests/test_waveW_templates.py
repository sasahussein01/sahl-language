#!/usr/bin/env python3
"""اختبارات موجة W — قوالب حرف يدوية وأمثلة وأدوات:
- 12 قالب شجرة كاملة جديدة (weaving/glassblowing/bookbinding/
  leatherwork/soapmaking/candles/mosaic/basketry/papermaking/
  dyeing/clockrepair/shoemaking) مسجلة في السقالة (88 كلها).
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- 72 برنامج أمثلة في examples/programs-waveW وتطبيق
  examples/waveW-studio سبع صفحات.
- أدوات template_page_title_audit وtemplate_model_shape_audit
  وtemplate_home_chip_audit وtemplate_card_sample_audit
  وtemplate_settings_shape_audit وdocs_template_command_audit،
  مع كشف اصطناعي لكل كسر.
- وثيقة الموجة والدليلان وتوثيق القوالب في AGENTS.md والفهرس.
شغلها: python3 tests/test_waveW_templates.py"""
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

NEW_TEMPLATES = ('weaving', 'glassblowing', 'bookbinding', 'leatherwork', 'soapmaking', 'candles', 'mosaic', 'basketry', 'papermaking', 'dyeing', 'clockrepair', 'shoemaking')
DOMAIN_FILES = {'weaving': ('src/models/loom_piece.sahl', 'src/services/weaving.sahl', 'src/components/loom_piece_card.sahl'), 'glassblowing': ('src/models/glass_piece.sahl', 'src/services/glassblowing.sahl', 'src/components/glass_piece_card.sahl'), 'bookbinding': ('src/models/bound_book.sahl', 'src/services/bookbinding.sahl', 'src/components/bound_book_card.sahl'), 'leatherwork': ('src/models/leather_piece.sahl', 'src/services/leatherwork.sahl', 'src/components/leather_piece_card.sahl'), 'soapmaking': ('src/models/soap_batch.sahl', 'src/services/soapmaking.sahl', 'src/components/soap_batch_card.sahl'), 'candles': ('src/models/candle_batch.sahl', 'src/services/candles.sahl', 'src/components/candle_batch_card.sahl'), 'mosaic': ('src/models/mosaic_panel.sahl', 'src/services/mosaic.sahl', 'src/components/mosaic_panel_card.sahl'), 'basketry': ('src/models/woven_basket.sahl', 'src/services/basketry.sahl', 'src/components/woven_basket_card.sahl'), 'papermaking': ('src/models/paper_sheet.sahl', 'src/services/papermaking.sahl', 'src/components/paper_sheet_card.sahl'), 'dyeing': ('src/models/dyed_cloth.sahl', 'src/services/dyeing.sahl', 'src/components/dyed_cloth_card.sahl'), 'clockrepair': ('src/models/clock_case.sahl', 'src/services/clockrepair.sahl', 'src/components/clock_case_card.sahl'), 'shoemaking': ('src/models/shoe_pair.sahl', 'src/services/shoemaking.sahl', 'src/components/shoe_pair_card.sahl')}
HONEST_LIMITS = {'weaving': 'مش مشغل نسيج حقيقي ولا طلب قماش ولا ضمان مقاس', 'glassblowing': 'مش ورشة زجاج حقيقية ولا حجز فرن ولا ضمان عدم الكسر', 'bookbinding': 'مش مطبعة تجليد حقيقية ولا طلب تجليد ولا ضمان جودة', 'leatherwork': 'مش ورشة جلد حقيقية ولا طلب تصنيع ولا ضمان خامة', 'soapmaking': 'مش معمل صابون حقيقي ولا بيع ولا ضمان سلامة بشرة', 'candles': 'مش مصنع شموع حقيقي ولا بيع ولا ضمان زمن احتراق', 'mosaic': 'مش ورشة فسيفساء حقيقية ولا طلب لوحة ولا ضمان ثبات', 'basketry': 'مش مشغل سلال حقيقي ولا طلب سلة ولا ضمان متانة', 'papermaking': 'مش مصنع ورق حقيقي ولا بيع أفرخ ولا ضمان سمك', 'dyeing': 'مش مصبغة حقيقية ولا طلب صباغة ولا ضمان ثبات لون', 'clockrepair': 'مش فني ساعات حقيقي ولا إصلاح ساعة ولا ضمان دقة', 'shoemaking': 'مش ورشة أحذية حقيقية ولا طلب حذاء ولا ضمان مقاس'}
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sahl(path):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wW-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


class RegistrationTest(unittest.TestCase):
    def test_eighty_eight_registered_with_variants(self):
        self.assertGreaterEqual(len(TEMPLATES), 88)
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
            self.assertEqual(manifest["permissions"],
                             ["اهتزاز", "اشعارات"], name)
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


class ProgramsWaveWTest(unittest.TestCase):
    def test_seventy_two_programs_all_run(self):
        runner = load_tool("example_runner")
        folder = os.path.join(ROOT, "examples", "programs-waveW")
        names = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        self.assertEqual(len(names), 72)
        for fn in names:
            result = runner.run_one(f"examples/programs-waveW/{fn}")
            self.assertTrue(result["ok"], (fn, result["error_tail"]))
            self.assertEqual(result["output_lines"], 2, fn)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {'examples/programs-waveW/01-weaving-calc1.sahl': 'خيوط سدى: 480 خيط', 'examples/programs-waveW/05-weaving-points.sahl': 'نقاط 10 متابعة: 300', 'examples/programs-waveW/06-weaving-progress.sahl': 'تقدم 7 من 10: 70%', 'examples/programs-waveW/07-glassblowing-calc1.sahl': 'وزن زجاج قطع: 3960 جرام', 'examples/programs-waveW/11-glassblowing-points.sahl': 'نقاط 14 متابعة: 364', 'examples/programs-waveW/12-glassblowing-progress.sahl': 'تقدم 11 من 14: 78%', 'examples/programs-waveW/13-bookbinding-calc1.sahl': 'صفحات ملازم: 192 صفحة', 'examples/programs-waveW/17-bookbinding-points.sahl': 'نقاط 8 متابعة: 286', 'examples/programs-waveW/18-bookbinding-progress.sahl': 'تقدم 5 من 8: 62%', 'examples/programs-waveW/19-leatherwork-calc1.sahl': 'مساحة قطعة جلد: 840 سم مربع', 'examples/programs-waveW/23-leatherwork-points.sahl': 'نقاط 12 متابعة: 334', 'examples/programs-waveW/24-leatherwork-progress.sahl': 'تقدم 9 من 12: 75%', 'examples/programs-waveW/25-soapmaking-calc1.sahl': 'وزن دفعة صابون: 2640 جرام', 'examples/programs-waveW/29-soapmaking-points.sahl': 'نقاط 9 متابعة: 295', 'examples/programs-waveW/30-soapmaking-progress.sahl': 'تقدم 6 من 9: 66%', 'examples/programs-waveW/31-candles-calc1.sahl': 'شمع دفعة شموع: 5400 جرام', 'examples/programs-waveW/35-candles-points.sahl': 'نقاط 15 متابعة: 375', 'examples/programs-waveW/36-candles-progress.sahl': 'تقدم 12 من 15: 80%', 'examples/programs-waveW/37-mosaic-calc1.sahl': 'بلاطات لوحة فسيفساء: 616 بلاطة', 'examples/programs-waveW/41-mosaic-points.sahl': 'نقاط 7 متابعة: 273', 'examples/programs-waveW/42-mosaic-progress.sahl': 'تقدم 4 من 7: 57%', 'examples/programs-waveW/43-basketry-calc1.sahl': 'أعواد خوص سلال: 432 عود', 'examples/programs-waveW/47-basketry-points.sahl': 'نقاط 11 متابعة: 334', 'examples/programs-waveW/48-basketry-progress.sahl': 'تقدم 8 من 11: 72%', 'examples/programs-waveW/49-papermaking-calc1.sahl': 'لب أفرخ ورق: 1000 جرام', 'examples/programs-waveW/53-papermaking-points.sahl': 'نقاط 16 متابعة: 384', 'examples/programs-waveW/54-papermaking-progress.sahl': 'تقدم 13 من 16: 81%', 'examples/programs-waveW/55-dyeing-calc1.sahl': 'صبغة قماش: 80 جرام', 'examples/programs-waveW/59-dyeing-points.sahl': 'نقاط 13 متابعة: 369', 'examples/programs-waveW/60-dyeing-progress.sahl': 'تقدم 10 من 13: 76%', 'examples/programs-waveW/61-clockrepair-calc1.sahl': 'دقائق فحص ساعات: 455 دقيقة', 'examples/programs-waveW/65-clockrepair-points.sahl': 'نقاط 10 متابعة: 330', 'examples/programs-waveW/66-clockrepair-progress.sahl': 'تقدم 7 من 10: 70%', 'examples/programs-waveW/67-shoemaking-calc1.sahl': 'جلد أزواج أحذية: 12600 سم مربع', 'examples/programs-waveW/71-shoemaking-points.sahl': 'نقاط 6 متابعة: 256', 'examples/programs-waveW/72-shoemaking-progress.sahl': 'تقدم 3 من 6: 50%'}
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_studio_check_doctor_and_run(self):
        folder = os.path.join(ROOT, "examples", "waveW-studio")
        self.assertEqual(check_target(folder)[2], [])
        errors, _warnings, stats = doctor(folder)
        self.assertEqual(errors, [])
        self.assertEqual(stats["pages"], 7)
        main_run = run_sahl(os.path.join(folder, "src", "main.sahl"))
        self.assertEqual(main_run.returncode, 0, main_run.stderr)
        self.assertIn("استوديو موجة W", main_run.stdout)
        logic = run_sahl(os.path.join(folder, "tests", "test_main.sahl"))
        self.assertEqual(logic.returncode, 0, logic.stderr)
        self.assertEqual(logic.stdout.strip(),
                         "نجحت اختبارات استوديو موجة W")
        smoke = run_sahl(os.path.join(folder, "tests", "smoke.sahl"))
        self.assertEqual(smoke.returncode, 0, smoke.stderr)
        self.assertIn("طول سدى مع هالك: 560 سم", smoke.stdout)


class ToolsTest(unittest.TestCase):
    def test_page_titles_consistent_and_detects_breaks(self):
        tool = load_tool("template_page_title_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["total_pages"], 264)
        self.assertEqual(report["duplicate_names_ar"], {})
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertEqual(row["pages"][0], row["name_ar"], name)
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("alpha", "beta"):
                folder = os.path.join(tmp, "templates", name, "src")
                os.makedirs(folder)
                open(os.path.join(folder, "main.sahl"), "w",
                     encoding="utf-8").write(
                         'تطبيق "س" {\n'
                         '    صفحة "نفس الاسم" ايقونة "home" { }\n'
                         '    شريط_تنقل {\n'
                         '        عنصر_تنقل "عنوان مختلف" '
                         'ايقونة "home"\n    }\n}\n')
                json.dump({"nameAr": "نفس الاسم"},
                          open(os.path.join(tmp, "templates", name,
                                            "sahl.json"), "w"),
                          ensure_ascii=False)
            bad = tool.build_report(root=tmp,
                                    templates=("alpha", "beta"))
            self.assertEqual(sorted(bad["broken"]), ["alpha", "beta"])
            self.assertEqual(len(bad["duplicate_names_ar"]), 1)
        self.assertEqual(tool.main(["--check"]), 0)

    def test_model_shape_and_detects_missing(self):
        tool = load_tool("template_model_shape_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["with_model"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["standard_shape"], 63)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertTrue(row["standard_shape"], name)
            self.assertEqual(len(row["fields"]), 3, name)
            self.assertEqual(len(row["methods"]), 4, name)
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "templates", "alpha"))
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
            models = os.path.join(tmp, "templates", "beta",
                                  "src", "models")
            os.makedirs(models)
            open(os.path.join(models, "item.sahl"), "w",
                 encoding="utf-8").write(
                     "صنف عنصر {\n    متغير حقل = 0\n"
                     "    متغير حقل = 1\n}\n")
            bad = tool.build_report(root=tmp, templates=("beta",))
            self.assertEqual(bad["broken"], ["beta"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_home_chips_distinct_and_detects_duplicate(self):
        tool = load_tool("template_home_chip_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["duplicate_domain_chips"], {})
        self.assertGreaterEqual(report["with_domain_chip"], 73)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["chip_count"], 3, name)
            self.assertTrue(row["domain_chip"], name)
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("alpha", "beta"):
                screens = os.path.join(tmp, "templates", name,
                                       "src", "screens")
                os.makedirs(screens)
                open(os.path.join(screens, "home.sahl"), "w",
                     encoding="utf-8").write(
                         'شريحة "شريحة مكررة" ايقونة "star" { }\n')
            bad = tool.build_report(root=tmp,
                                    templates=("alpha", "beta"))
            self.assertEqual(sorted(bad["broken"]), ["alpha", "beta"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_card_samples_distinct_and_detects_duplicate(self):
        tool = load_tool("template_card_sample_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["duplicate_samples"], {})
        self.assertGreaterEqual(report["total_samples"], 132)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["sample_count"], 3, name)
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("alpha", "beta"):
                screens = os.path.join(tmp, "templates", name,
                                       "src", "screens")
                os.makedirs(screens)
                open(os.path.join(screens, "home.sahl"), "w",
                     encoding="utf-8").write(
                         'بطاقة_item("عينة مكررة", 4)\n'
                         'بطاقة_item("عينة تانية", 4)\n')
            bad = tool.build_report(root=tmp,
                                    templates=("alpha", "beta"))
            self.assertEqual(sorted(bad["broken"]), ["alpha", "beta"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_settings_shape_and_detects_missing_switch(self):
        tool = load_tool("template_settings_shape_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["total_switches"],
                         2 * len(TEMPLATES))
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertEqual(row["storage_keys"],
                             ["اشعارات", "اهتزاز"], name)
        with tempfile.TemporaryDirectory() as tmp:
            screens = os.path.join(tmp, "templates", "alpha",
                                   "src", "screens")
            os.makedirs(screens)
            open(os.path.join(screens, "settings.sahl"), "w",
                 encoding="utf-8").write(
                     'مفتاح_اشعارات_alpha = مفتاح("تفعيل الإشعارات")\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_docs_commands_valid_and_detects_fake(self):
        tool = load_tool("docs_template_command_audit")
        report = tool.build_report()
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["template_command_count"], 57)
        self.assertGreaterEqual(report["program_path_count"], 21)
        mentioned = {c["template"]
                     for c in report["template_commands"]}
        for name in NEW_TEMPLATES:
            self.assertIn(name, mentioned, name)
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "docs"))
            open(os.path.join(tmp, "docs", "guide.md"), "w",
                 encoding="utf-8").write(
                     "python3 sahlc.py new x --template nosuchtemplate\n"
                     "python3 sahlc.py run "
                     "examples/programs-waveW/99-missing.sahl\n")
            bad = tool.build_report(root=tmp)
            self.assertEqual(len(bad["broken"]), 2)
        self.assertEqual(tool.main(["--check"]), 0)


class DocsTest(unittest.TestCase):
    def test_wave_docs_and_guides_exist(self):
        for rel in ("docs/waveW-templates.md",
                    "docs/guide-waveW-crafts.md",
                    "docs/guide-waveW-tools.md"):
            path = os.path.join(ROOT, rel)
            self.assertTrue(os.path.isfile(path), rel)
            text = open(path, encoding="utf-8").read()
            self.assertIn("موجة W", text, rel)
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "waveW-templates.md"),
                        encoding="utf-8").read()
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", wave_doc, name)
            self.assertIn(HONEST_LIMITS[name], wave_doc, name)
        agents = open(os.path.join(ROOT, "AGENTS.md"),
                      encoding="utf-8").read()
        self.assertIn("القوالب (", agents)
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", agents, name)
        index = open(os.path.join(ROOT, "docs", "guides-index.md"),
                     encoding="utf-8").read()
        self.assertIn("guide-waveW-crafts.md", index)
        self.assertIn("guide-waveW-tools.md", index)
        self.assertIn("waveW-templates.md", index)


if __name__ == "__main__":
    unittest.main(verbosity=2)
