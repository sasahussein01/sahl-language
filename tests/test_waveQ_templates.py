#!/usr/bin/env python3
"""اختبارات موجة Q — قوالب خدمات منزلية وأمثلة وأدوات:
- 8 قوالب شجرة كاملة جديدة (plumbing/carpentry/electrician/
  painting/moving/cooling/appliances/solar) مسجلة في السقالة.
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- 48 برنامج أمثلة في examples/programs-waveQ وتطبيق
  examples/waveQ-studio خمس صفحات.
- أدوات template_screen_flow_audit و
  template_test_coverage_audit وtemplate_asset_audit و
  example_program_naming_audit وtemplate_service_purity_audit،
  مع كشف اصطناعي لكل كسر.
- وثيقة الموجة والدليلان وتوثيق القوالب في AGENTS.md والدليل.
شغلها: python3 tests/test_waveQ_templates.py"""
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

NEW_TEMPLATES = ("plumbing", "carpentry", "electrician", "painting",
                 "moving", "cooling", "appliances", "solar")
DOMAIN_FILES = {
    "plumbing": ("src/models/plumbing_job.sahl",
                 "src/services/plumbing.sahl",
                 "src/components/plumbing_job_card.sahl"),
    "carpentry": ("src/models/carpentry_order.sahl",
                  "src/services/carpentry.sahl",
                  "src/components/carpentry_order_card.sahl"),
    "electrician": ("src/models/electrical_job.sahl",
                    "src/services/electrician.sahl",
                    "src/components/electrical_job_card.sahl"),
    "painting": ("src/models/painting_room.sahl",
                 "src/services/painting.sahl",
                 "src/components/painting_room_card.sahl"),
    "moving": ("src/models/moving_load.sahl",
               "src/services/moving.sahl",
               "src/components/moving_load_card.sahl"),
    "cooling": ("src/models/cooling_unit.sahl",
                "src/services/cooling.sahl",
                "src/components/cooling_unit_card.sahl"),
    "appliances": ("src/models/appliance_case.sahl",
                   "src/services/appliances.sahl",
                   "src/components/appliance_case_card.sahl"),
    "solar": ("src/models/solar_array.sahl",
              "src/services/solar.sahl",
              "src/components/solar_array_card.sahl"),
}
HONEST_LIMITS = {
    "plumbing": "مش سباك حقيقي ولا حجز زيارة",
    "carpentry": "مش نجار حقيقي ولا طلب تصنيع",
    "electrician": "مش كهربائي حقيقي ولا إرشاد توصيل",
    "painting": "مش نقاش حقيقي ولا معاينة",
    "moving": "مش شركة نقل حقيقية ولا حجز عربية",
    "cooling": "مش فني تكييف حقيقي ولا تشخيص عطل",
    "appliances": "مش مركز صيانة حقيقي ولا تشخيص عطل",
    "solar": "مش شركة طاقة شمسية ولا تركيب",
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
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wQ-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


class RegistrationTest(unittest.TestCase):
    def test_registered_with_variants_and_trees(self):
        self.assertGreaterEqual(len(TEMPLATES), 66)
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


class ProgramsWaveQTest(unittest.TestCase):
    def test_forty_eight_programs_all_run(self):
        runner = load_tool("example_runner")
        folder = os.path.join(ROOT, "examples", "programs-waveQ")
        names = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        self.assertEqual(len(names), 48)
        for fn in names:
            result = runner.run_one(f"examples/programs-waveQ/{fn}")
            self.assertTrue(result["ok"], (fn, result["error_tail"]))
            self.assertEqual(result["output_lines"], 2, fn)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs-waveQ/01-plumbing-calc1.sahl":
                "مواسير لازمة (6 و9): 54 متر",
            "examples/programs-waveQ/07-carpentry-calc1.sahl":
                "ألواح خشب (5 و8): 40 لوح",
            "examples/programs-waveQ/13-electrician-calc1.sahl":
                "أمتار سلك (18 و7): 126 متر",
            "examples/programs-waveQ/19-painting-calc1.sahl":
                "لترات دهان (9 و6): 54 لتر",
            "examples/programs-waveQ/25-moving-calc1.sahl":
                "كراتين نقل (12 و5): 60 كرتونة",
            "examples/programs-waveQ/31-cooling-calc1.sahl":
                "فلاتر سنوية (2 و9): 18 فلتر",
            "examples/programs-waveQ/37-appliances-calc1.sahl":
                "قطع غيار (3 و11): 33 قطعة",
            "examples/programs-waveQ/43-solar-calc1.sahl":
                "ألواح لازمة (8 و6): 48 لوح",
            "examples/programs-waveQ/05-plumbing-points.sahl":
                "نقاط 12 متابعة: 280",
            "examples/programs-waveQ/48-solar-progress.sahl":
                "تقدم 9 من 12: 75%",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_studio_check_doctor_and_run(self):
        folder = os.path.join(ROOT, "examples", "waveQ-studio")
        self.assertEqual(check_target(folder)[2], [])
        errors, _warnings, stats = doctor(folder)
        self.assertEqual(errors, [])
        self.assertEqual(stats["pages"], 5)
        main_run = run_sahl(os.path.join(folder, "src", "main.sahl"))
        self.assertEqual(main_run.returncode, 0, main_run.stderr)
        self.assertIn("استوديو موجة Q", main_run.stdout)
        logic = run_sahl(os.path.join(folder, "tests", "test_main.sahl"))
        self.assertEqual(logic.returncode, 0, logic.stderr)
        self.assertEqual(logic.stdout.strip(),
                         "نجحت اختبارات استوديو موجة Q")
        smoke = run_sahl(os.path.join(folder, "tests", "smoke.sahl"))
        self.assertEqual(smoke.returncode, 0, smoke.stderr)
        self.assertIn("مواسير لازمة: 54 متر", smoke.stdout)


class ToolsTest(unittest.TestCase):
    def test_screen_flow_consistent_and_detects_nav_mismatch(self):
        tool = load_tool("template_screen_flow_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["consistent"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["total_pages"], 198)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(len(row["pages"]), 3, name)
            self.assertEqual(row["pages"], row["nav"], name)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "templates", "alpha")
            os.makedirs(os.path.join(folder, "src", "screens"))
            for screen, func in (("home", "شاشة_الرئيسية"),
                                 ("details", "شاشة_التفاصيل"),
                                 ("settings", "شاشة_الإعدادات")):
                open(os.path.join(folder, "src", "screens",
                                  screen + ".sahl"), "w",
                     encoding="utf-8").write(
                         f"دالة {func}() {{}}\n")
            open(os.path.join(folder, "src", "main.sahl"), "w",
                 encoding="utf-8").write(
                     'استورد "screens/home.sahl"\n'
                     'استورد "screens/details.sahl"\n'
                     'استورد "screens/settings.sahl"\n'
                     'تطبيق "أ" {\n'
                     '    صفحة "الرئيسية" ايقونة "home" {}\n'
                     '    صفحة "تقدمي" ايقونة "star" {}\n'
                     '    صفحة "الإعدادات" ايقونة "settings" {}\n'
                     '    شريط_تنقل {\n'
                     '        عنصر_تنقل "الرئيسية" ايقونة "home"\n'
                     '    }\n}\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])

    def test_test_coverage_complete_and_detects_uncovered(self):
        tool = load_tool("template_test_coverage_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["complete"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["total_functions"], 384)
        self.assertGreaterEqual(report["avg_coverage"], 0.9)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["coverage"], 1.0, name)
            self.assertEqual(row["uncovered"], [], name)
            self.assertGreaterEqual(row["asserts"], 15, name)
            self.assertTrue(row["has_smoke"], name)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "templates", "alpha")
            os.makedirs(os.path.join(folder, "src", "services"))
            os.makedirs(os.path.join(folder, "tests"))
            open(os.path.join(folder, "src", "services", "alpha.sahl"),
                 "w", encoding="utf-8").write(
                     "دالة حساب_ألفا(ق) { رجع ق }\n"
                     "دالة حساب_بيتا(ق) { رجع ق }\n")
            open(os.path.join(folder, "tests", "test_main.sahl"), "w",
                 encoding="utf-8").write(
                     "تأكد(حساب_ألفا(1) == 1, \"أ\")\n")
            open(os.path.join(folder, "tests", "smoke.sahl"), "w",
                 encoding="utf-8").write("اطبع 1\n")
            bad = tool.build_report(root=tmp, templates=("alpha",),
                                    min_coverage=1.0)
            self.assertEqual(bad["broken"], ["alpha"])
            self.assertEqual(bad["templates"][0]["uncovered"],
                             ["حساب_بيتا"])

    def test_asset_audit_complete_and_detects_stale_icon(self):
        tool = load_tool("template_asset_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["complete"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreater(report["total_asset_bytes"], 0)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "templates", "alpha")
            os.makedirs(os.path.join(folder, "design"))
            os.makedirs(os.path.join(folder, "assets"))
            json.dump({"color": {"accent": "#38618C",
                                 "accentSoft": "#E1EBF3"}},
                      open(os.path.join(folder, "design", "tokens.json"),
                           "w"))
            open(os.path.join(folder, "assets", "icon.svg"), "w",
                 encoding="utf-8").write(
                     '<svg><rect fill="#FF0000"/></svg>\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
            self.assertTrue(any("accent" in issue for issue in
                                bad["templates"][0]["issues"]))

    def test_naming_audit_clean_and_detects_gap_and_duplicate(self):
        tool = load_tool("example_program_naming_audit")
        report = tool.build_report()
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["gaps"], {})
        self.assertEqual(report["duplicate_stems"], {})
        wave_q = [d for d in report["dirs"]
                  if d["name"] == "programs-waveQ"][0]
        self.assertEqual(wave_q["programs"], 48)
        self.assertEqual(wave_q["numbered"], 48)
        self.assertEqual(wave_q["max_number"], 48)
        with tempfile.TemporaryDirectory() as tmp:
            for dirname, files in (
                    ("programs", ["01-alpha.sahl", "03-beta.sahl"]),
                    ("programs2", ["01-alpha.sahl"])):
                folder = os.path.join(tmp, "examples", dirname)
                os.makedirs(folder)
                for fn in files:
                    open(os.path.join(folder, fn), "w",
                         encoding="utf-8").write("اطبع 1\n")
            bad = tool.build_report(root=tmp)
            self.assertEqual(bad["gaps"], {"programs": [2]})
            self.assertIn("01-alpha", bad["duplicate_stems"])
            self.assertIn("programs", bad["broken"])

    def test_service_purity_and_detects_ui_and_duplicate(self):
        tool = load_tool("template_service_purity_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["pure"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["duplicate_functions"], {})
        self.assertGreaterEqual(report["total_functions"], 384)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["function_count"], 8, name)
            self.assertEqual(row["issues"], [], name)
        with tempfile.TemporaryDirectory() as tmp:
            for name, body in (
                    ("alpha", "دالة حساب_مشترك(ق) { رجع ق }\n"
                              "دالة واجهة_ألفا() { بطاقة {} }\n"),
                    ("beta", "دالة حساب_مشترك(ق) { رجع ق }\n")):
                folder = os.path.join(tmp, "templates", name, "src",
                                      "services")
                os.makedirs(folder)
                open(os.path.join(folder, name + ".sahl"), "w",
                     encoding="utf-8").write(body)
            bad = tool.build_report(root=tmp,
                                    templates=("alpha", "beta"))
            self.assertEqual(sorted(bad["broken"]), ["alpha", "beta"])
            self.assertIn("حساب_مشترك", bad["duplicate_functions"])


class DocsTest(unittest.TestCase):
    def test_wave_docs_and_indexes(self):
        wave = open(os.path.join(ROOT, "docs", "waveQ-templates.md"),
                    encoding="utf-8").read()
        for needle in ("plumbing", "carpentry", "electrician",
                       "painting", "moving", "cooling", "appliances",
                       "solar", "programs-waveQ", "waveQ-studio",
                       "template_screen_flow_audit",
                       "example_program_naming_audit", "ولا حجز زيارة",
                       "Galaxy A72"):
            self.assertIn(needle, wave)
        guide = open(os.path.join(
            ROOT, "docs", "guide-waveQ-home-services.md"),
            encoding="utf-8").read()
        for needle in ("سباكتي", "نجارتي", "كهربتي", "دهانتي",
                       "نقليتي", "تكييفي", "أجهزتي", "شمسيتي",
                       "فصل التيار"):
            self.assertIn(needle, guide)
        tools_guide = open(os.path.join(
            ROOT, "docs", "guide-waveQ-tools.md"),
            encoding="utf-8").read()
        for needle in ("template_test_coverage_audit",
                       "template_asset_audit",
                       "template_service_purity_audit", "--check"):
            self.assertIn(needle, tools_guide)
        agents = open(os.path.join(ROOT, "AGENTS.md"),
                      encoding="utf-8").read()
        self.assertIn("`plumbing` سباكة", agents)
        self.assertIn("docs/waveQ-templates.md", agents)
        index = open(os.path.join(ROOT, "docs", "guides-index.md"),
                     encoding="utf-8").read()
        self.assertIn("guide-waveQ-home-services.md", index)
        self.assertIn("guide-waveQ-tools.md", index)
        self.assertIn("waveQ-templates.md", index)


if __name__ == "__main__":
    unittest.main(verbosity=2)
