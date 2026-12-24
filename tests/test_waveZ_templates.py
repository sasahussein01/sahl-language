#!/usr/bin/env python3
"""اختبارات موجة Z — قوالب ورش وحرف وأمثلة وأدوات:
- 12 قالب شجرة كاملة جديدة (woodturning/stainedglass/copperwork/
  silversmith/upholstery/quilting/macrame/resinart/cheesemaking/
  olivepress/roastery/lutherie) مسجلة في السقالة (100 كلها).
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- 72 برنامج أمثلة في examples/programs-waveZ وتطبيق
  examples/waveZ-studio سبع صفحات.
- أدوات template_description_audit وtemplate_progress_goal_audit
  وtemplate_countdown_chip_audit وtemplate_accent_soft_audit
  وtemplate_sample_days_audit وtemplate_readme_command_audit،
  مع كشف اصطناعي لكل كسر.
- وثيقة الموجة والدليلان وتوثيق القوالب في AGENTS.md والفهرس.
شغلها: python3 tests/test_waveZ_templates.py"""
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

NEW_TEMPLATES = ('woodturning', 'stainedglass', 'copperwork', 'silversmith', 'upholstery', 'quilting', 'macrame', 'resinart', 'cheesemaking', 'olivepress', 'roastery', 'lutherie')
DOMAIN_FILES = {'woodturning': ('src/models/turned_piece.sahl', 'src/services/woodturning.sahl', 'src/components/turned_piece_card.sahl'), 'stainedglass': ('src/models/stained_panel.sahl', 'src/services/stainedglass.sahl', 'src/components/stained_panel_card.sahl'), 'copperwork': ('src/models/copper_piece.sahl', 'src/services/copperwork.sahl', 'src/components/copper_piece_card.sahl'), 'silversmith': ('src/models/silver_piece.sahl', 'src/services/silversmith.sahl', 'src/components/silver_piece_card.sahl'), 'upholstery': ('src/models/upholstery_job.sahl', 'src/services/upholstery.sahl', 'src/components/upholstery_job_card.sahl'), 'quilting': ('src/models/quilt.sahl', 'src/services/quilting.sahl', 'src/components/quilt_card.sahl'), 'macrame': ('src/models/macrame_piece.sahl', 'src/services/macrame.sahl', 'src/components/macrame_piece_card.sahl'), 'resinart': ('src/models/resin_piece.sahl', 'src/services/resinart.sahl', 'src/components/resin_piece_card.sahl'), 'cheesemaking': ('src/models/cheese_wheel.sahl', 'src/services/cheesemaking.sahl', 'src/components/cheese_wheel_card.sahl'), 'olivepress': ('src/models/olive_batch.sahl', 'src/services/olivepress.sahl', 'src/components/olive_batch_card.sahl'), 'roastery': ('src/models/coffee_batch.sahl', 'src/services/roastery.sahl', 'src/components/coffee_batch_card.sahl'), 'lutherie': ('src/models/oud_instrument.sahl', 'src/services/lutherie.sahl', 'src/components/oud_instrument_card.sahl')}
HONEST_LIMITS = {'woodturning': 'مش ورشة خراطة حقيقية ولا طلب قطعة ولا ضمان سلامة مخرطة', 'stainedglass': 'مش ورشة زجاج معشق حقيقية ولا طلب لوحة ولا ضمان ثبات لحام', 'copperwork': 'مش ورشة نحاس حقيقية ولا طلب صينية ولا ضمان خامة', 'silversmith': 'مش صائغ فضة حقيقي ولا بيع مجوهرات ولا ضمان عيار', 'upholstery': 'مش ورشة تنجيد حقيقية ولا طلب كنبة ولا ضمان قماش', 'quilting': 'مش مشغل لحف حقيقي ولا طلب لحاف ولا ضمان مقاس', 'macrame': 'مش ورشة مكرمية حقيقية ولا طلب علاقة ولا ضمان ثبات عقد', 'resinart': 'مش معمل ريزن حقيقي ولا بيع قطع ولا ضمان سلامة كيميائية', 'cheesemaking': 'مش معمل ألبان حقيقي ولا بيع جبن ولا ضمان سلامة غذاء', 'olivepress': 'مش معصرة زيتون حقيقية ولا بيع زيت ولا ضمان نسبة عصر', 'roastery': 'مش محمصة قهوة حقيقية ولا بيع بن ولا ضمان طعم', 'lutherie': 'مش صانع أعواد حقيقي ولا طلب عود ولا ضمان صوت'}
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sahl(path):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wZ-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


class RegistrationTest(unittest.TestCase):
    def test_one_hundred_registered_with_variants(self):
        self.assertGreaterEqual(len(TEMPLATES), 100)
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


class ProgramsWaveZTest(unittest.TestCase):
    def test_seventy_two_programs_all_run(self):
        runner = load_tool("example_runner")
        folder = os.path.join(ROOT, "examples", "programs-waveZ")
        names = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        self.assertEqual(len(names), 72)
        for fn in names:
            result = runner.run_one(f"examples/programs-waveZ/{fn}")
            self.assertTrue(result["ok"], (fn, result["error_tail"]))
            self.assertEqual(result["output_lines"], 2, fn)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {'examples/programs-waveZ/01-woodturning-calc1.sahl': 'حجم كتلة خراطة: 5760 سم مكعب', 'examples/programs-waveZ/05-woodturning-points.sahl': 'نقاط 10 متابعة: 260', 'examples/programs-waveZ/06-woodturning-progress.sahl': 'تقدم 9 من 12: 75%', 'examples/programs-waveZ/07-stainedglass-calc1.sahl': 'قطع زجاج لوحة معشقة: 126 قطعة', 'examples/programs-waveZ/11-stainedglass-points.sahl': 'نقاط 10 متابعة: 320', 'examples/programs-waveZ/12-stainedglass-progress.sahl': 'تقدم 5 من 8: 62%', 'examples/programs-waveZ/13-copperwork-calc1.sahl': 'وزن لوح نحاس: 3560 جرام', 'examples/programs-waveZ/17-copperwork-points.sahl': 'نقاط 10 متابعة: 280', 'examples/programs-waveZ/18-copperwork-progress.sahl': 'تقدم 11 من 14: 78%', 'examples/programs-waveZ/19-silversmith-calc1.sahl': 'فضة صافية في العيار: 231 جرام', 'examples/programs-waveZ/23-silversmith-points.sahl': 'نقاط 10 متابعة: 360', 'examples/programs-waveZ/24-silversmith-progress.sahl': 'تقدم 7 من 10: 70%', 'examples/programs-waveZ/25-upholstery-calc1.sahl': 'أمتار قماش تنجيد: 17 متر', 'examples/programs-waveZ/29-upholstery-points.sahl': 'نقاط 10 متابعة: 240', 'examples/programs-waveZ/30-upholstery-progress.sahl': 'تقدم 6 من 9: 66%', 'examples/programs-waveZ/31-quilting-calc1.sahl': 'مربعات لحاف: 180 مربع', 'examples/programs-waveZ/35-quilting-points.sahl': 'نقاط 10 متابعة: 300', 'examples/programs-waveZ/36-quilting-progress.sahl': 'تقدم 8 من 11: 72%', 'examples/programs-waveZ/37-macrame-calc1.sahl': 'حبل مكرمية: 154 متر', 'examples/programs-waveZ/41-macrame-points.sahl': 'نقاط 10 متابعة: 220', 'examples/programs-waveZ/42-macrame-progress.sahl': 'تقدم 10 من 13: 76%', 'examples/programs-waveZ/43-resinart-calc1.sahl': 'ريزن قالب: 480 ملي', 'examples/programs-waveZ/47-resinart-points.sahl': 'نقاط 10 متابعة: 340', 'examples/programs-waveZ/48-resinart-progress.sahl': 'تقدم 12 من 15: 80%', 'examples/programs-waveZ/49-cheesemaking-calc1.sahl': 'جبن من لبن: 14 كيلو', 'examples/programs-waveZ/53-cheesemaking-points.sahl': 'نقاط 10 متابعة: 265', 'examples/programs-waveZ/54-cheesemaking-progress.sahl': 'تقدم 4 من 7: 57%', 'examples/programs-waveZ/55-olivepress-calc1.sahl': 'زيت زيتون من ثمار: 136 لتر', 'examples/programs-waveZ/59-olivepress-points.sahl': 'نقاط 10 متابعة: 380', 'examples/programs-waveZ/60-olivepress-progress.sahl': 'تقدم 3 من 6: 50%', 'examples/programs-waveZ/61-roastery-calc1.sahl': 'قهوة محمصة من خضراء: 4250 جرام', 'examples/programs-waveZ/65-roastery-points.sahl': 'نقاط 10 متابعة: 315', 'examples/programs-waveZ/66-roastery-progress.sahl': 'تقدم 13 من 16: 81%', 'examples/programs-waveZ/67-lutherie-calc1.sahl': 'شرائح جسم عود: 34 شريحة', 'examples/programs-waveZ/71-lutherie-points.sahl': 'نقاط 10 متابعة: 400', 'examples/programs-waveZ/72-lutherie-progress.sahl': 'تقدم 2 من 5: 40%'}
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_studio_check_doctor_and_run(self):
        folder = os.path.join(ROOT, "examples", "waveZ-studio")
        self.assertEqual(check_target(folder)[2], [])
        errors, _warnings, stats = doctor(folder)
        self.assertEqual(errors, [])
        self.assertEqual(stats["pages"], 7)
        main_run = run_sahl(os.path.join(folder, "src", "main.sahl"))
        self.assertEqual(main_run.returncode, 0, main_run.stderr)
        self.assertIn("استوديو موجة Z", main_run.stdout)
        logic = run_sahl(os.path.join(folder, "tests", "test_main.sahl"))
        self.assertEqual(logic.returncode, 0, logic.stderr)
        self.assertEqual(logic.stdout.strip(),
                         "نجحت اختبارات استوديو موجة Z")
        smoke = run_sahl(os.path.join(folder, "tests", "smoke.sahl"))
        self.assertEqual(smoke.returncode, 0, smoke.stderr)
        self.assertIn("حجم كتلة خراطة: 5760 سم مكعب", smoke.stdout)


class ToolsTest(unittest.TestCase):
    def test_descriptions_distinct_and_detects_duplicate(self):
        tool = load_tool("template_description_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["duplicate_descriptions"], {})
        self.assertGreaterEqual(report["header_matches"], 56)
        self.assertGreaterEqual(report["home_matches"], 64)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertTrue(row["header_matches"], name)
            self.assertTrue(row["home_matches"], name)
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("alpha", "beta"):
                folder = os.path.join(tmp, "templates", name)
                os.makedirs(folder)
                json.dump({"description": "وصف مكرر بين قالبين للاختبار"},
                          open(os.path.join(folder, "sahl.json"), "w"),
                          ensure_ascii=False)
            bad = tool.build_report(root=tmp,
                                    templates=("alpha", "beta"))
            self.assertEqual(sorted(bad["broken"]), ["alpha", "beta"])
            self.assertEqual(len(bad["duplicate_descriptions"]), 1)
        self.assertEqual(tool.main(["--check"]), 0)

    def test_progress_goals_consistent_and_detects_mismatch(self):
        tool = load_tool("template_progress_goal_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["with_goal_pattern"], 60)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertEqual(row["bar_denominator"], row["goal"], name)
            self.assertEqual(row["half_pair"],
                             [row["goal"] // 2, row["goal"]], name)
        with tempfile.TemporaryDirectory() as tmp:
            screens = os.path.join(tmp, "templates", "alpha",
                                   "src", "screens")
            os.makedirs(screens)
            open(os.path.join(screens, "details.sahl"), "w",
                 encoding="utf-8").write(
                     'وصف "هدف المتابعة 10 عنصر"\n'
                     'متغير شريط_التقدم = شريط_تقدم('
                     'نسبة_أعمال_منجزة(رقم(اقرا_قيمة("عدد", "0")), 12))\n'
                     'حدث(عرض, "تقدمك: " + نص(نسبة_أعمال_منجزة(5, 10))'
                     ' + "%")\n'
                     'حدث(عرض, "الهدف خلص — نقاط: " + '
                     'نص(نقاط_متابعة(10)))\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_countdown_chips_consistent_and_detects_mismatch(self):
        tool = load_tool("template_countdown_chip_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["with_countdown"], 64)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertTrue(1 <= row["remaining"] <= 30, name)
        with tempfile.TemporaryDirectory() as tmp:
            screens = os.path.join(tmp, "templates", "alpha",
                                   "src", "screens")
            os.makedirs(screens)
            open(os.path.join(screens, "home.sahl"), "w",
                 encoding="utf-8").write(
                     'حدث(عرض, "متبقي ليوم 20 والنهاردة 6: " + '
                     'نص(أيام_لميعاد_قادم(18, 6)) + " يوم")\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_accent_soft_consistent_and_detects_mismatch(self):
        tool = load_tool("template_accent_soft_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["min_text_on_soft_contrast"], 7)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertEqual(row["gradient"],
                             [row["accent"], row["accent_soft"]], name)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "templates", "alpha")
            os.makedirs(os.path.join(folder, "design"))
            os.makedirs(os.path.join(folder, "src", "themes"))
            json.dump({"color": {"accent": "#6B4A2B",
                                 "accentSoft": "#EFE7DC",
                                 "text": "#1E2A33"}},
                      open(os.path.join(folder, "design",
                                        "tokens.json"), "w"))
            json.dump({"icon": {"gradient": ["#6B4A2B", "#FFFFFF"]}},
                      open(os.path.join(folder, "sahl.json"), "w"))
            open(os.path.join(folder, "src", "themes", "theme.sahl"),
                 "w", encoding="utf-8").write(
                     'متغير لون_الأساسي_الناعم = "#EFE7DC"\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_sample_days_standard_and_detects_bad_count(self):
        tool = load_tool("template_sample_days_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["with_samples"], 78)
        self.assertGreaterEqual(report["standard_shape"], 38)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertTrue(row["standard_shape"], name)
            self.assertEqual(row["sample_count"], 3, name)
        with tempfile.TemporaryDirectory() as tmp:
            screens = os.path.join(tmp, "templates", "alpha",
                                   "src", "screens")
            os.makedirs(screens)
            open(os.path.join(screens, "home.sahl"), "w",
                 encoding="utf-8").write(
                     'بطاقة_item("عينة أولى", 4)\n'
                     'بطاقة_item("عينة تانية", 0)\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_readme_commands_and_detects_missing_path(self):
        tool = load_tool("template_readme_command_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["total_mentioned_paths"], 604)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["missing_paths"], [], name)
            self.assertIn(f"src/services/{name}.sahl",
                          row["mentioned_paths"], name)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "templates", "alpha")
            os.makedirs(folder)
            open(os.path.join(folder, "README.md"), "w",
                 encoding="utf-8").write(
                     "# ألفا\n\n"
                     "python3 sahlc.py new x --template alpha\n"
                     "python3 sahlc.py build . -o build/alpha.apk\n"
                     "## حدود صريحة\n\n"
                     "المنطق في `src/services/missing.sahl`.\n")
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
            self.assertEqual(bad["templates"][0]["missing_paths"],
                             ["src/services/missing.sahl"])
        self.assertEqual(tool.main(["--check"]), 0)


class DocsTest(unittest.TestCase):
    def test_wave_docs_and_guides_exist(self):
        for rel in ("docs/waveZ-templates.md",
                    "docs/guide-waveZ-crafts.md",
                    "docs/guide-waveZ-tools.md"):
            path = os.path.join(ROOT, rel)
            self.assertTrue(os.path.isfile(path), rel)
            text = open(path, encoding="utf-8").read()
            self.assertIn("موجة Z", text, rel)
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "waveZ-templates.md"),
                        encoding="utf-8").read()
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", wave_doc, name)
            self.assertIn(HONEST_LIMITS[name], wave_doc, name)
        agents = open(os.path.join(ROOT, "AGENTS.md"),
                      encoding="utf-8").read()
        self.assertIn("القوالب (100)", agents)
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", agents, name)
        index = open(os.path.join(ROOT, "docs", "guides-index.md"),
                     encoding="utf-8").read()
        self.assertIn("guide-waveZ-crafts.md", index)
        self.assertIn("guide-waveZ-tools.md", index)
        self.assertIn("waveZ-templates.md", index)


if __name__ == "__main__":
    unittest.main(verbosity=2)
