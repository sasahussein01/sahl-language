#!/usr/bin/env python3
"""اختبارات موجة AC — قوالب حرف وخدمات مصرية وأمثلة وأدوات:
- 12 قالب شجرة كاملة جديدة (henna/pigeonry/aquarium/kitemaking/
  khayamiya/palmcraft/tannery/spiceblending/kunafa/bikerepair/
  gasdelivery/falconry) مسجلة في السقالة (112 كلها).
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- تميّز فعلي عن القوالب القديمة: ألوان أساسية وأسماء دوال
  خدمة وعينات وقوائم تجهيز وحدود صريحة من غير تكرار.
- 72 برنامج أمثلة في examples/programs-waveAC وتطبيق
  examples/waveAC-studio سبع صفحات.
- أدوات template_home_input_audit وtemplate_details_reset_audit
  وtemplate_service_guard_audit وtemplate_points_curve_audit
  وtemplate_theme_token_sync_audit وtemplate_docs_tree_audit،
  مع كشف اصطناعي لكل كسر، وكل أدوات تدقيق القوالب --check.
- وثيقة الموجة والدليلان وفهرس الأدلة.
شغلها: python3 tests/test_waveAC_templates.py"""
import glob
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

NEW_TEMPLATES = ('henna', 'pigeonry', 'aquarium', 'kitemaking',
                 'khayamiya', 'palmcraft', 'tannery', 'spiceblending',
                 'kunafa', 'bikerepair', 'gasdelivery', 'falconry')
DOMAIN_FILES = {
    'henna': ('src/models/henna_design.sahl', 'src/services/henna.sahl',
              'src/components/henna_design_card.sahl'),
    'pigeonry': ('src/models/pigeon_pair.sahl', 'src/services/pigeonry.sahl',
                 'src/components/pigeon_pair_card.sahl'),
    'aquarium': ('src/models/fish_tank.sahl', 'src/services/aquarium.sahl',
                 'src/components/fish_tank_card.sahl'),
    'kitemaking': ('src/models/paper_kite.sahl',
                   'src/services/kitemaking.sahl',
                   'src/components/paper_kite_card.sahl'),
    'khayamiya': ('src/models/khayamiya_panel.sahl',
                  'src/services/khayamiya.sahl',
                  'src/components/khayamiya_panel_card.sahl'),
    'palmcraft': ('src/models/palm_basket.sahl',
                  'src/services/palmcraft.sahl',
                  'src/components/palm_basket_card.sahl'),
    'tannery': ('src/models/hide_batch.sahl', 'src/services/tannery.sahl',
                'src/components/hide_batch_card.sahl'),
    'spiceblending': ('src/models/spice_blend.sahl',
                      'src/services/spiceblending.sahl',
                      'src/components/spice_blend_card.sahl'),
    'kunafa': ('src/models/kunafa_tray.sahl', 'src/services/kunafa.sahl',
               'src/components/kunafa_tray_card.sahl'),
    'bikerepair': ('src/models/bicycle_job.sahl',
                   'src/services/bikerepair.sahl',
                   'src/components/bicycle_job_card.sahl'),
    'gasdelivery': ('src/models/gas_order.sahl',
                    'src/services/gasdelivery.sahl',
                    'src/components/gas_order_card.sahl'),
    'falconry': ('src/models/falcon.sahl', 'src/services/falconry.sahl',
                 'src/components/falcon_card.sahl'),
}
HONEST_LIMITS = {
    'henna': 'مش صالون حنة حقيقي ولا حجز نقش ولا ضمان ثبات لون',
    'pigeonry': 'مش برج حمام حقيقي ولا بيع حمام ولا ضمان سباق',
    'aquarium': 'مش محل سمك زينة حقيقي ولا بيع سمك ولا ضمان صحة ماء',
    'kitemaking': 'مش ورشة طيارات ورق حقيقية ولا بيع طيارة ولا ضمان طيران',
    'khayamiya': 'مش ورشة خيامية حقيقية ولا طلب لوحة ولا ضمان ثبات غرزة',
    'palmcraft': 'مش ورشة خوص حقيقية ولا طلب سلة ولا ضمان متانة ضفيرة',
    'tannery': 'مش مدبغة حقيقية ولا بيع جلد ولا ضمان سلامة كيميائية',
    'spiceblending': 'مش محل عطارة حقيقي ولا بيع خلطة ولا ضمان طعم أو علاج',
    'kunafa': 'مش محل حلويات حقيقي ولا طلب صينية ولا ضمان طعم',
    'bikerepair': 'مش ورشة عجل حقيقية ولا حجز تصليح ولا ضمان سلامة فرامل',
    'gasdelivery': 'مش خدمة توصيل أنابيب حقيقية ولا طلب أنبوبة ولا ضمان سعر',
    'falconry': 'مش مربي صقور حقيقي ولا بيع صقر ولا ضمان صيد',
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
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wAC-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


class RegistrationTest(unittest.TestCase):
    def test_one_hundred_twelve_registered_with_variants(self):
        self.assertGreaterEqual(len(TEMPLATES), 112)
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
            readme = read(f"templates/{name}/README.md")
            self.assertIn(f"--template {name}", readme, name)
            self.assertIn(HONEST_LIMITS[name], readme, name)
            main_src = read(f"templates/{name}/src/main.sahl")
            self.assertIsNone(EMOJI.search(main_src), name)
            self.assertEqual(
                len(re.findall(r'(?m)^\s+صفحة\s+"', main_src)), 3, name)
            service = read(f"templates/{name}/src/services/{name}.sahl")
            self.assertEqual(
                len(re.findall(r"(?m)^دالة\s+", service)), 8, name)

    def test_distinct_from_older_templates(self):
        old = [n for n in TEMPLATES if n not in NEW_TEMPLATES]

        def accent(name):
            tokens = json.load(open(os.path.join(
                ROOT, "templates", name, "design", "tokens.json"),
                encoding="utf-8"))
            return tokens["color"]["accent"].upper()

        old_accents = {accent(n) for n in old}
        new_accents = [accent(n) for n in NEW_TEMPLATES]
        self.assertEqual(len(set(new_accents)), 12)
        self.assertTrue(old_accents.isdisjoint(new_accents))

        def service_functions(name):
            path = os.path.join(ROOT, "templates", name,
                                "src", "services", name + ".sahl")
            if not os.path.isfile(path):
                return set()
            return set(re.findall(r"(?m)^دالة\s+(\S+)\(",
                                  open(path, encoding="utf-8").read()))

        old_functions = set()
        for name in old:
            old_functions |= service_functions(name)
        for name in NEW_TEMPLATES:
            functions = service_functions(name)
            self.assertEqual(len(functions), 8, name)
            self.assertTrue(old_functions.isdisjoint(functions),
                            (name, old_functions & functions))

        def home_items(name, pattern):
            path = os.path.join(ROOT, "templates", name,
                                "src", "screens", "home.sahl")
            if not os.path.isfile(path):
                return []
            return re.findall(pattern,
                              open(path, encoding="utf-8").read())

        for pattern in (r'عنصر_قائمة\s+"([^"]+)"',
                        r'بطاقة_[a-z_]+\("([^"]+)"\s*,\s*\d+\)'):
            old_items = set()
            for name in old:
                old_items |= set(home_items(name, pattern))
            for name in NEW_TEMPLATES:
                items = home_items(name, pattern)
                self.assertEqual(len(items), 3, (name, pattern))
                self.assertTrue(old_items.isdisjoint(items),
                                (name, pattern, old_items & set(items)))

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


class ProgramsWaveACTest(unittest.TestCase):
    def test_seventy_two_programs_all_run(self):
        runner = load_tool("example_runner")
        folder = os.path.join(ROOT, "examples", "programs-waveAC")
        names = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        self.assertEqual(len(names), 72)
        for fn in names:
            result = runner.run_one(f"examples/programs-waveAC/{fn}")
            self.assertTrue(result["ok"], (fn, result["error_tail"]))
            self.assertEqual(result["output_lines"], 2, fn)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {'examples/programs-waveAC/01-henna-calc1.sahl': 'أقماع حنة لازمة: 15 قمع', 'examples/programs-waveAC/05-henna-points.sahl': 'نقاط 10 متابعة: 265', 'examples/programs-waveAC/06-henna-progress.sahl': 'تقدم 6 من 8: 75%', 'examples/programs-waveAC/07-pigeonry-calc1.sahl': 'علف حمام يومي: 2100 جرام', 'examples/programs-waveAC/11-pigeonry-points.sahl': 'نقاط 10 متابعة: 235', 'examples/programs-waveAC/12-pigeonry-progress.sahl': 'تقدم 7 من 10: 70%', 'examples/programs-waveAC/13-aquarium-calc1.sahl': 'ماء حوض سمك: 112 لتر', 'examples/programs-waveAC/17-aquarium-points.sahl': 'نقاط 10 متابعة: 295', 'examples/programs-waveAC/18-aquarium-progress.sahl': 'تقدم 4 من 6: 66%', 'examples/programs-waveAC/19-kitemaking-calc1.sahl': 'ورق طيارات لازم: 36 فرخ', 'examples/programs-waveAC/23-kitemaking-points.sahl': 'نقاط 10 متابعة: 215', 'examples/programs-waveAC/24-kitemaking-progress.sahl': 'تقدم 9 من 14: 64%', 'examples/programs-waveAC/25-khayamiya-calc1.sahl': 'أمتار قماش خيامية: 25 متر', 'examples/programs-waveAC/29-khayamiya-points.sahl': 'نقاط 10 متابعة: 325', 'examples/programs-waveAC/30-khayamiya-progress.sahl': 'تقدم 5 من 8: 62%', 'examples/programs-waveAC/31-palmcraft-calc1.sahl': 'سعف سلال خوص: 468 سعفة', 'examples/programs-waveAC/35-palmcraft-points.sahl': 'نقاط 10 متابعة: 248', 'examples/programs-waveAC/36-palmcraft-progress.sahl': 'تقدم 8 من 11: 72%', 'examples/programs-waveAC/37-tannery-calc1.sahl': 'جير دباغة: 92 كيلو', 'examples/programs-waveAC/41-tannery-points.sahl': 'نقاط 10 متابعة: 355', 'examples/programs-waveAC/42-tannery-progress.sahl': 'تقدم 3 من 6: 50%', 'examples/programs-waveAC/43-spiceblending-calc1.sahl': 'خلطة توابل: 5760 جرام', 'examples/programs-waveAC/47-spiceblending-points.sahl': 'نقاط 10 متابعة: 282', 'examples/programs-waveAC/48-spiceblending-progress.sahl': 'تقدم 10 من 13: 76%', 'examples/programs-waveAC/49-kunafa-calc1.sahl': 'عجينة كنافة: 21 كيلو', 'examples/programs-waveAC/53-kunafa-points.sahl': 'نقاط 10 متابعة: 318', 'examples/programs-waveAC/54-kunafa-progress.sahl': 'تقدم 7 من 9: 77%', 'examples/programs-waveAC/55-bikerepair-calc1.sahl': 'داخلي عجل لازم: 32 داخلي', 'examples/programs-waveAC/59-bikerepair-points.sahl': 'نقاط 10 متابعة: 198', 'examples/programs-waveAC/60-bikerepair-progress.sahl': 'تقدم 11 من 15: 73%', 'examples/programs-waveAC/61-gasdelivery-calc1.sahl': 'مشاوير أنابيب لازمة: 7 مشوار', 'examples/programs-waveAC/65-gasdelivery-points.sahl': 'نقاط 10 متابعة: 385', 'examples/programs-waveAC/66-gasdelivery-progress.sahl': 'تقدم 12 من 16: 75%', 'examples/programs-waveAC/67-falconry-calc1.sahl': 'غذاء صقور يومي: 765 جرام', 'examples/programs-waveAC/71-falconry-points.sahl': 'نقاط 10 متابعة: 382', 'examples/programs-waveAC/72-falconry-progress.sahl': 'تقدم 2 من 7: 28%'}
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_studio_check_doctor_and_run(self):
        folder = os.path.join(ROOT, "examples", "waveAC-studio")
        self.assertEqual(check_target(folder)[2], [])
        errors, _warnings, stats = doctor(folder)
        self.assertEqual(errors, [])
        self.assertEqual(stats["pages"], 7)
        main_run = run_sahl(os.path.join(folder, "src", "main.sahl"))
        self.assertEqual(main_run.returncode, 0, main_run.stderr)
        self.assertIn("استوديو موجة AC", main_run.stdout)
        logic = run_sahl(os.path.join(folder, "tests", "test_main.sahl"))
        self.assertEqual(logic.returncode, 0, logic.stderr)
        self.assertEqual(logic.stdout.strip(),
                         "نجحت اختبارات استوديو موجة AC")
        smoke = run_sahl(os.path.join(folder, "tests", "smoke.sahl"))
        self.assertEqual(smoke.returncode, 0, smoke.stderr)
        self.assertIn("أقماع حنة لازمة: 15 قمع", smoke.stdout)


class ToolsTest(unittest.TestCase):
    def row_for(self, report, name):
        return [r for r in report["templates"] if r["name"] == name][0]

    def test_home_input_and_detects_missing_guard(self):
        tool = load_tool("template_home_input_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["modern"], 63)
        for name in NEW_TEMPLATES:
            row = self.row_for(report, name)
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertTrue(row["placeholder"].startswith("اسم "), name)
            self.assertTrue(row["empty_guard"], name)
        with tempfile.TemporaryDirectory() as tmp:
            screens = os.path.join(tmp, "templates", "alpha",
                                   "src", "screens")
            os.makedirs(screens)
            open(os.path.join(screens, "home.sahl"), "w",
                 encoding="utf-8").write(
                     'متغير حقل_إدخال = حقل_ادخال("اكتب هنا")\n'
                     'زر "ضيف العنصر" ايقونة "save" {\n'
                     '    احفظ_قيمة("عدد", "1")\n}\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
            self.assertEqual(len(bad["templates"][0]["issues"]), 3)
        self.assertEqual(tool.main(["--check"]), 0)

    def test_details_reset_and_detects_key_mismatch(self):
        tool = load_tool("template_details_reset_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["matched_all"], 87)
        for name in NEW_TEMPLATES:
            row = self.row_for(report, name)
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertTrue(row["matched_all"], name)
        with tempfile.TemporaryDirectory() as tmp:
            screens = os.path.join(tmp, "templates", "alpha",
                                   "src", "screens")
            os.makedirs(screens)
            open(os.path.join(screens, "details.sahl"), "w",
                 encoding="utf-8").write(
                     'متغير شريط_التقدم = شريط_تقدم('
                     'نسبة_منجزة(رقم(اقرا_قيمة("منجز", "0")), 8))\n'
                     'زر "ابدأ من جديد" ايقونة "refresh" {\n'
                     '    احفظ_قيمة("عدد", "0")\n}\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_service_guards_and_detects_unguarded(self):
        tool = load_tool("template_service_guard_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["modern"], 68)
        for name in NEW_TEMPLATES:
            row = self.row_for(report, name)
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertEqual(row["functions"], 8, name)
            self.assertEqual(row["unguarded"], [], name)
        with tempfile.TemporaryDirectory() as tmp:
            services = os.path.join(tmp, "templates", "alpha",
                                    "src", "services")
            os.makedirs(services)
            body = "\n".join(
                f"دالة حساب_{i}(قيمة_{i}) {{\n"
                + ("    رجع قيمة_%d\n}" % i if i == 3 else
                   "    لو قيمة_%d <= 0 { رجع 0 }\n"
                   "    رجع قيمة_%d\n}" % (i, i))
                for i in range(7))
            body += ('\nدالة وصف_قرب_ألفا(أيام_متبقية) {\n'
                     '    رجع "قرب"\n}\n')
            open(os.path.join(services, "alpha.sahl"), "w",
                 encoding="utf-8").write(body)
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
            self.assertEqual(bad["templates"][0]["unguarded"],
                             ["حساب_3"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_points_curves_and_detects_flat_bonus(self):
        tool = load_tool("template_points_curve_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["distinct_curves"], 27)
        curves = []
        for name in NEW_TEMPLATES:
            row = self.row_for(report, name)
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertGreater(row["points20"], row["points10"], name)
            curves.append(tuple(row["curve"]))
        self.assertEqual(len(set(curves)), 12)
        with tempfile.TemporaryDirectory() as tmp:
            services = os.path.join(tmp, "templates", "alpha",
                                    "src", "services")
            os.makedirs(services)
            open(os.path.join(services, "alpha.sahl"), "w",
                 encoding="utf-8").write(
                     "دالة نقاط_ألفا(عدد_مرات_متابعة) {\n"
                     "    لو عدد_مرات_متابعة <= 0 { رجع 0 }\n"
                     "    متغير نقاط = عدد_مرات_متابعة * 10\n"
                     "    لو عدد_مرات_متابعة >= 10 { نقاط += 200 }\n"
                     "    لو عدد_مرات_متابعة >= 20 { نقاط += 150 }\n"
                     "    رجع نقاط\n}\n")
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_theme_token_sync_and_detects_mismatch(self):
        tool = load_tool("template_theme_token_sync_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["fully_synced"], 110)
        for name in NEW_TEMPLATES:
            row = self.row_for(report, name)
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertEqual(row["synced"], 9, name)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "templates", "alpha")
            os.makedirs(os.path.join(folder, "design"))
            os.makedirs(os.path.join(folder, "src", "themes"))
            json.dump({"color": {"accent": "#6B4A2B",
                                 "accentSoft": "#EFE7DC"},
                       "radiusDp": {"card": 26},
                       "spacingDp": [4, 8, 12, 16, 20, 24, 32]},
                      open(os.path.join(folder, "design",
                                        "tokens.json"), "w"))
            open(os.path.join(folder, "design", "colors.md"), "w",
                 encoding="utf-8").write("# ألوان\n\nالأساسي `#6B4A2B`\n")
            open(os.path.join(folder, "src", "themes", "theme.sahl"),
                 "w", encoding="utf-8").write(
                     'متغير لون_الأساسي = "#33566B"\n'
                     'متغير لون_الأساسي_الناعم = "#EFE7DC"\n'
                     'متغير نصف_قطر_البطاقة = 26\n'
                     'متغير مسافة_الصفحة = 20\n')
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_docs_tree_and_detects_missing_path(self):
        tool = load_tool("template_docs_tree_audit")
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [])
        self.assertGreaterEqual(report["total_mentioned_paths"], 1700)
        for name in NEW_TEMPLATES:
            row = self.row_for(report, name)
            self.assertEqual(row["issues"], [], name)
            self.assertEqual(row["notes"], [], name)
            self.assertTrue(row["full_tree"], name)
            self.assertIn(f"src/services/{name}.sahl",
                          row["mentioned_paths"], name)
        with tempfile.TemporaryDirectory() as tmp:
            docs = os.path.join(tmp, "templates", "alpha", "docs")
            os.makedirs(docs)
            open(os.path.join(docs, "README.md"), "w",
                 encoding="utf-8").write(
                     "# ألفا\n\nالمنطق في `src/services/missing.sahl`.\n")
            bad = tool.build_report(root=tmp, templates=("alpha",))
            self.assertEqual(bad["broken"], ["alpha"])
            self.assertEqual(bad["templates"][0]["missing_paths"],
                             ["src/services/missing.sahl"])
        self.assertEqual(tool.main(["--check"]), 0)

    def test_all_template_audit_tools_check_clean(self):
        tools = sorted(glob.glob(os.path.join(
            ROOT, "tools", "template_*_audit.py")))
        self.assertGreaterEqual(len(tools), 30)
        for path in tools:
            name = os.path.basename(path)[:-3]
            tool = load_tool(name)
            self.assertEqual(tool.main(["--check"]), 0, name)


class DocsTest(unittest.TestCase):
    def test_wave_docs_and_guides_exist(self):
        for rel in ("docs/waveAC-templates.md",
                    "docs/guide-waveAC-crafts.md",
                    "docs/guide-waveAC-tools.md"):
            path = os.path.join(ROOT, rel)
            self.assertTrue(os.path.isfile(path), rel)
            text = read(rel)
            self.assertIn("موجة AC", text, rel)
        wave_doc = read("docs/waveAC-templates.md")
        guide = read("docs/guide-waveAC-crafts.md")
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", wave_doc, name)
            self.assertIn(HONEST_LIMITS[name], wave_doc, name)
            self.assertIn(f"--template {name}", guide, name)
            self.assertIn(HONEST_LIMITS[name], guide, name)
        index = read("docs/guides-index.md")
        self.assertIn("guide-waveAC-crafts.md", index)
        self.assertIn("guide-waveAC-tools.md", index)
        self.assertIn("waveAC-templates.md", index)


if __name__ == "__main__":
    unittest.main(verbosity=2)
