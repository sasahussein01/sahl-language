#!/usr/bin/env python3
"""اختبارات موجة T — قوالب حرف ومهن وأمثلة وأدوات:
- 10 قوالب شجرة كاملة جديدة (barber/fishing/perfumery/
  jewelry/ceramics/calligraphy/locksmith/archery/
  blacksmith/embroidery) مسجلة في السقالة.
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- 60 برنامج أمثلة في examples/programs-waveT وتطبيق
  examples/waveT-studio ست صفحات.
- أدوات template_variant_home_audit و
  template_honest_limit_audit وtemplate_icon_gradient_audit
  وexample_program_import_audit وtemplate_checklist_audit،
  مع كشف اصطناعي لكل كسر.
- وثيقة الموجة والدليلان وتوثيق القوالب في AGENTS.md والدليل.
شغلها: python3 tests/test_waveT_templates.py"""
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

NEW_TEMPLATES = ("barber", "fishing", "perfumery", "jewelry",
                 "ceramics", "calligraphy", "locksmith", "archery",
                 "blacksmith", "embroidery")
DOMAIN_FILES = {
    "barber": ("src/models/barber_chair.sahl",
               "src/services/barber.sahl",
               "src/components/barber_chair_card.sahl"),
    "fishing": ("src/models/fishing_trip.sahl",
                "src/services/fishing.sahl",
                "src/components/fishing_trip_card.sahl"),
    "perfumery": ("src/models/perfume_blend.sahl",
                  "src/services/perfumery.sahl",
                  "src/components/perfume_blend_card.sahl"),
    "jewelry": ("src/models/jewelry_order.sahl",
                "src/services/jewelry.sahl",
                "src/components/jewelry_order_card.sahl"),
    "ceramics": ("src/models/ceramic_piece.sahl",
                 "src/services/ceramics.sahl",
                 "src/components/ceramic_piece_card.sahl"),
    "calligraphy": ("src/models/calligraphy_board.sahl",
                    "src/services/calligraphy.sahl",
                    "src/components/calligraphy_board_card.sahl"),
    "locksmith": ("src/models/lock_job.sahl",
                  "src/services/locksmith.sahl",
                  "src/components/lock_job_card.sahl"),
    "archery": ("src/models/archery_round.sahl",
                "src/services/archery.sahl",
                "src/components/archery_round_card.sahl"),
    "blacksmith": ("src/models/forge_job.sahl",
                   "src/services/blacksmith.sahl",
                   "src/components/forge_job_card.sahl"),
    "embroidery": ("src/models/embroidery_piece.sahl",
                   "src/services/embroidery.sahl",
                   "src/components/embroidery_piece_card.sahl"),
}
HONEST_LIMITS = {
    "barber": "مش صالون حلاقة حقيقي ولا حجز كرسي",
    "fishing": "مش رحلة صيد حقيقية ولا حجز قارب",
    "perfumery": "مش معمل عطور حقيقي ولا بيع",
    "jewelry": "مش محل مجوهرات حقيقي ولا تسعير ذهب رسمي",
    "ceramics": "مش ورشة خزف حقيقية ولا حجز فرن",
    "calligraphy": "مش دروس خط حقيقية ولا شهادة",
    "locksmith": "مش فني أقفال حقيقي ولا فتح باب",
    "archery": "مش نادي رماية حقيقي ولا حجز ميدان",
    "blacksmith": "مش ورشة حدادة حقيقية ولا طلب تصنيع",
    "embroidery": "مش مشغل تطريز حقيقي ولا طلب شغل",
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
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wT-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


class RegistrationTest(unittest.TestCase):
    def test_registered_with_variants_and_trees(self):
        self.assertGreaterEqual(len(TEMPLATES), 76)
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


class ProgramsWaveTTest(unittest.TestCase):
    def test_sixty_programs_all_run(self):
        runner = load_tool("example_runner")
        folder = os.path.join(ROOT, "examples", "programs-waveT")
        names = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        self.assertEqual(len(names), 60)
        for fn in names:
            result = runner.run_one(f"examples/programs-waveT/{fn}")
            self.assertTrue(result["ok"], (fn, result["error_tail"]))
            self.assertEqual(result["output_lines"], 2, fn)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs-waveT/01-barber-calc1.sahl":
                "دقائق كراسي: 350 دقيقة",
            "examples/programs-waveT/07-fishing-calc1.sahl":
                "وزن صيد كلي: 6300 جرام",
            "examples/programs-waveT/13-perfumery-calc1.sahl":
                "زيت عطري لازم: 288 ملي",
            "examples/programs-waveT/19-jewelry-calc1.sahl":
                "قيمة ذهب قطعة: 20400 جنيه",
            "examples/programs-waveT/25-ceramics-calc1.sahl":
                "طين لازم: 7200 جرام",
            "examples/programs-waveT/31-calligraphy-calc1.sahl":
                "حبر لازم: 63 ملي",
            "examples/programs-waveT/37-locksmith-calc1.sahl":
                "نسخ مفاتيح: 15 نسخة",
            "examples/programs-waveT/43-archery-calc1.sahl":
                "أسهم لازمة: 288 سهم",
            "examples/programs-waveT/49-blacksmith-calc1.sahl":
                "حديد لازم: 28 كيلو",
            "examples/programs-waveT/55-embroidery-calc1.sahl":
                "خيط لازم: 108 متر",
            "examples/programs-waveT/05-barber-points.sahl":
                "نقاط 12 متابعة: 280",
            "examples/programs-waveT/60-embroidery-progress.sahl":
                "تقدم 9 من 12: 75%",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_studio_check_doctor_and_run(self):
        folder = os.path.join(ROOT, "examples", "waveT-studio")
        self.assertEqual(check_target(folder)[2], [])
        errors, _warnings, stats = doctor(folder)
        self.assertEqual(errors, [])
        self.assertEqual(stats["pages"], 6)
        main_run = run_sahl(os.path.join(folder, "src", "main.sahl"))
        self.assertEqual(main_run.returncode, 0, main_run.stderr)
        self.assertIn("استوديو موجة T", main_run.stdout)
        logic = run_sahl(os.path.join(folder, "tests", "test_main.sahl"))
        self.assertEqual(logic.returncode, 0, logic.stderr)
        self.assertEqual(logic.stdout.strip(),
                         "نجحت اختبارات استوديو موجة T")
        smoke = run_sahl(os.path.join(folder, "tests", "smoke.sahl"))
        self.assertEqual(smoke.returncode, 0, smoke.stderr)
        self.assertIn("قصة بعد خصم: 170 جنيه", smoke.stdout)


class ToolsTest(unittest.TestCase):
    def test_variant_home_consistent_and_detects_missing(self):
        tool = load_tool("template_variant_home_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertEqual(len(row["variant_keys"]), 2, name)
        bad = tool.build_report(templates=("alpha",), variants={})
        self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_honest_limit_complete_and_detects_duplicate(self):
        tool = load_tool("template_honest_limit_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["with_limit"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["duplicate_limits"], {})
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("alpha", "beta"):
                folder = os.path.join(tmp, "templates", name)
                os.makedirs(folder)
                open(os.path.join(folder, "README.md"), "w",
                     encoding="utf-8").write(
                         "# قالب\n\n## حدود صريحة\n\n"
                         "مش خدمة حقيقية ولا حجز؛ أرقامك أنت.\n")
            bad = tool.build_report(root=tmp,
                                    templates=("alpha", "beta"))
            self.assertEqual(sorted(bad["broken"]), ["alpha", "beta"])
            self.assertEqual(len(bad["duplicate_limits"]), 1)

    def test_icon_gradient_consistent_and_detects_stale(self):
        tool = load_tool("template_icon_gradient_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["consistent"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["distinct_accents"], 60)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "templates", "alpha")
            os.makedirs(os.path.join(folder, "design"))
            os.makedirs(os.path.join(folder, "config"))
            os.makedirs(os.path.join(folder, "assets"))
            json.dump({"icon": {"letter": "أ",
                                "gradient": ["#FF0000", "#00FF00"]}},
                      open(os.path.join(folder, "sahl.json"), "w"))
            json.dump({"color": {"accent": "#38618C",
                                 "accentSoft": "#E1EBF3"}},
                      open(os.path.join(folder, "design",
                                        "tokens.json"), "w"))
            json.dump({"accent": "#38618C"},
                      open(os.path.join(folder, "config", "app.json"),
                           "w"))
            open(os.path.join(folder, "assets", "icon.svg"), "w",
                 encoding="utf-8").write(
                     '<svg><rect fill="#38618C"/>'
                     '<circle fill="#E1EBF3"/></svg>\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])

    def test_program_imports_clean_and_detects_broken(self):
        tool = load_tool("example_program_import_audit")
        report = tool.build_report()
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["programs"], 769)
        self.assertGreaterEqual(report["with_imports"], 328)
        wave_t = tool.build_report(folders=["programs-waveT"])
        self.assertEqual(wave_t["programs"], 60)
        self.assertEqual(wave_t["with_imports"], 60)
        self.assertEqual(wave_t["broken"], [])
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "examples", "programs-x")
            os.makedirs(folder)
            open(os.path.join(folder, "01-bad.sahl"), "w",
                 encoding="utf-8").write(
                     'استورد "مش_موجود.sahl"\nاطبع 1\n')
            open(os.path.join(folder, "lib.sahl"), "w",
                 encoding="utf-8").write(
                     "دالة حساب_خامل(ق) { رجع ق }\n")
            open(os.path.join(folder, "02-unused.sahl"), "w",
                 encoding="utf-8").write(
                     'استورد "lib.sahl"\nاطبع 2\n')
            bad = tool.build_report(root=tmp, folders=["programs-x"])
            self.assertEqual(len(bad["broken"]), 2)

    def test_checklist_distinct_and_detects_duplicate(self):
        tool = load_tool("template_checklist_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["duplicate_items"], {})
        self.assertGreaterEqual(report["total_items"], 135)
        for name in NEW_TEMPLATES:
            row = [r for r in report["templates"]
                   if r["name"] == name][0]
            self.assertEqual(row["item_count"], 3, name)
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("alpha", "beta"):
                screens = os.path.join(tmp, "templates", name,
                                       "src", "screens")
                os.makedirs(screens)
                open(os.path.join(screens, "home.sahl"), "w",
                     encoding="utf-8").write(
                         'عنصر_قائمة "خطوة مكررة" ايقونة "check_circle"'
                         ' { تنبيه "خطوة مكررة" }\n')
            bad = tool.build_report(root=tmp,
                                    templates=("alpha", "beta"))
            self.assertEqual(sorted(bad["broken"]), ["alpha", "beta"])


class DocsTest(unittest.TestCase):
    def test_wave_docs_and_guides_exist(self):
        for rel in ("docs/waveT-templates.md",
                    "docs/guide-waveT-crafts.md",
                    "docs/guide-waveT-tools.md"):
            path = os.path.join(ROOT, rel)
            self.assertTrue(os.path.isfile(path), rel)
            text = open(path, encoding="utf-8").read()
            self.assertIn("موجة T", text, rel)
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "waveT-templates.md"),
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
        self.assertIn("guide-waveT-crafts.md", index)
        self.assertIn("guide-waveT-tools.md", index)
        self.assertIn("waveT-templates.md", index)


if __name__ == "__main__":
    unittest.main(verbosity=2)
