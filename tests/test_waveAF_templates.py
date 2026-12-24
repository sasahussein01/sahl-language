#!/usr/bin/env python3
"""اختبارات موجة AF — قوالب حرف وخدمات مصرية وأمثلة وأدوات:
- 16 قالب شجرة كاملة جديدة (lanterns/papyrus/alabaster/pearlinlay/sailmaking/boatbuilding/naymaking/fezmaking/sugarcane/fulcart/pickles/prayerbeads/kahk/incense/reedmats/manuscripts)
  مسجلة في السقالة (128 كلها).
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه.
- تميّز فعلي عن القوالب القديمة: ألوان أساسية وأسماء دوال
  خدمة وعينات وقوائم تجهيز وشرائح وplaceholders ومفاتيح
  تخزين وحدود صريحة ومنحنيات نقاط من غير تكرار.
- 96 برنامج أمثلة في examples/programs-waveAF وتطبيق
  examples/waveAF-studio تسع صفحات.
- أدوات template_nav_icon_audit, template_state_handle_audit, template_storage_symmetry_audit, template_manifest_config_sync_audit, template_icon_svg_shape_audit, template_home_chip_action_audit, template_settings_branch_audit, template_main_import_audit،
  مع كشف اصطناعي لكل كسر، وكل أدوات تدقيق القوالب --check.
- وثيقة الموجة والدليلان وفهرس الأدلة.
شغلها: python3 tests/test_waveAF_templates.py"""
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

NEW_TEMPLATES = ('lanterns', 'papyrus', 'alabaster', 'pearlinlay', 'sailmaking', 'boatbuilding', 'naymaking', 'fezmaking', 'sugarcane', 'fulcart', 'pickles', 'prayerbeads', 'kahk', 'incense', 'reedmats', 'manuscripts')
DOMAIN_FILES = {'lanterns': ('src/models/lantern.sahl', 'src/services/lanterns.sahl', 'src/components/lantern_card.sahl'), 'papyrus': ('src/models/papyrus_sheet.sahl', 'src/services/papyrus.sahl', 'src/components/papyrus_sheet_card.sahl'), 'alabaster': ('src/models/alabaster_vase.sahl', 'src/services/alabaster.sahl', 'src/components/alabaster_vase_card.sahl'), 'pearlinlay': ('src/models/pearl_box.sahl', 'src/services/pearlinlay.sahl', 'src/components/pearl_box_card.sahl'), 'sailmaking': ('src/models/sail.sahl', 'src/services/sailmaking.sahl', 'src/components/sail_card.sahl'), 'boatbuilding': ('src/models/nile_boat.sahl', 'src/services/boatbuilding.sahl', 'src/components/nile_boat_card.sahl'), 'naymaking': ('src/models/nay_flute.sahl', 'src/services/naymaking.sahl', 'src/components/nay_flute_card.sahl'), 'fezmaking': ('src/models/fez.sahl', 'src/services/fezmaking.sahl', 'src/components/fez_card.sahl'), 'sugarcane': ('src/models/cane_batch.sahl', 'src/services/sugarcane.sahl', 'src/components/cane_batch_card.sahl'), 'fulcart': ('src/models/ful_pot.sahl', 'src/services/fulcart.sahl', 'src/components/ful_pot_card.sahl'), 'pickles': ('src/models/pickle_jar.sahl', 'src/services/pickles.sahl', 'src/components/pickle_jar_card.sahl'), 'prayerbeads': ('src/models/bead_string.sahl', 'src/services/prayerbeads.sahl', 'src/components/bead_string_card.sahl'), 'kahk': ('src/models/kahk_tray.sahl', 'src/services/kahk.sahl', 'src/components/kahk_tray_card.sahl'), 'incense': ('src/models/incense_mix.sahl', 'src/services/incense.sahl', 'src/components/incense_mix_card.sahl'), 'reedmats': ('src/models/reed_mat.sahl', 'src/services/reedmats.sahl', 'src/components/reed_mat_card.sahl'), 'manuscripts': ('src/models/manuscript.sahl', 'src/services/manuscripts.sahl', 'src/components/manuscript_card.sahl')}
HONEST_LIMITS = {'lanterns': 'مش ورشة فوانيس حقيقية ولا طلب فانوس ولا ضمان إضاءة', 'papyrus': 'مش ورشة بردي حقيقية ولا بيع لوحة ولا ضمان ثبات رسم', 'alabaster': 'مش ورشة ألباستر حقيقية ولا بيع فازة ولا ضمان عدم كسر', 'pearlinlay': 'مش ورشة صدف حقيقية ولا بيع علبة ولا ضمان ثبات تطعيم', 'sailmaking': 'مش ورشة أشرعة حقيقية ولا طلب شراع ولا ضمان إبحار', 'boatbuilding': 'مش ترسانة مراكب حقيقية ولا بيع مركب ولا ضمان طفو', 'naymaking': 'مش ورشة ناي حقيقية ولا بيع ناي ولا ضمان ضبط مقام', 'fezmaking': 'مش مصنع طرابيش حقيقي ولا بيع طربوش ولا ضمان مقاس', 'sugarcane': 'مش محل عصير حقيقي ولا طلب عصير ولا ضمان طعم', 'fulcart': 'مش عربية فول حقيقية ولا طلب سندويتش ولا ضمان طعم', 'pickles': 'مش محل مخلل حقيقي ولا بيع برطمان ولا ضمان حفظ', 'prayerbeads': 'مش محل سبح حقيقي ولا بيع سبحة ولا ضمان خامة', 'kahk': 'مش محل حلويات عيد حقيقي ولا طلب كحك ولا ضمان طعم', 'incense': 'مش محل بخور حقيقي ولا بيع خلطة ولا ضمان رائحة', 'reedmats': 'مش ورشة حصير حقيقية ولا بيع حصيرة ولا ضمان متانة', 'manuscripts': 'مش مركز ترميم حقيقي ولا بيع مخطوطة ولا ضمان أصالة'}
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sahl(path):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wAF-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


class RegistrationTest(unittest.TestCase):
    def test_one_hundred_twenty_eight_registered_with_variants(self):
        self.assertGreaterEqual(len(TEMPLATES), 128)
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
        self.assertEqual(len(set(new_accents)), 16)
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

        # first chip label, placeholder and storage keys are distinct
        for pattern in (r'شريحة "([^"]+)"',
                        r'حقل_ادخال\("([^"]+)"\)'):
            old_first = {home_items(n, pattern)[0] for n in old
                          if home_items(n, pattern)}
            new_first = [home_items(n, pattern)[0]
                         for n in NEW_TEMPLATES]
            self.assertEqual(len(set(new_first)), 16, pattern)
            self.assertTrue(old_first.isdisjoint(new_first), pattern)

        def storage_keys(name):
            keys = set()
            for dirpath, _d, filenames in os.walk(
                    os.path.join(ROOT, "templates", name, "src")):
                for fn in filenames:
                    if fn.endswith(".sahl"):
                        keys |= set(re.findall(
                            r'(?:احفظ_قيمة|اقرا_قيمة)\("([^"]+)"',
                            open(os.path.join(dirpath, fn),
                                 encoding="utf-8").read()))
            return keys - {"اشعارات", "اهتزاز"}

        old_keys = set()
        for name in old:
            old_keys |= storage_keys(name)
        for name in NEW_TEMPLATES:
            keys = storage_keys(name)
            self.assertGreaterEqual(len(keys), 3, name)
            self.assertTrue(old_keys.isdisjoint(keys),
                            (name, old_keys & keys))

        def points_curve(name):
            path = os.path.join(ROOT, "templates", name,
                                "src", "services", name + ".sahl")
            if not os.path.isfile(path):
                return None
            service = open(path, encoding="utf-8").read()
            m = re.search(
                r"نقاط = عدد_مرات_متابعة \* (\d+).*?"
                r">= 10 \{ نقاط \+= (\d+).*?"
                r">= 20 \{ نقاط \+= (\d+)", service, re.S)
            return tuple(map(int, m.groups())) if m else None

        old_curves = {points_curve(n) for n in old} - {None}
        new_curves = [points_curve(n) for n in NEW_TEMPLATES]
        self.assertEqual(len(set(new_curves)), 16)
        self.assertTrue(old_curves.isdisjoint(new_curves))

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


class ProgramsWaveAFTest(unittest.TestCase):
    def test_ninety_six_programs_all_run(self):
        runner = load_tool("example_runner")
        folder = os.path.join(ROOT, "examples", "programs-waveAF")
        names = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        self.assertEqual(len(names), 96)
        for fn in names:
            result = runner.run_one(f"examples/programs-waveAF/{fn}")
            self.assertTrue(result["ok"], (fn, result["error_tail"]))
            self.assertEqual(result["output_lines"], 2, fn)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {'examples/programs-waveAF/01-lanterns-calc1.sahl': 'ألواح صاج فوانيس: 104 لوح', 'examples/programs-waveAF/05-lanterns-points.sahl': 'نقاط 10 متابعة: 405', 'examples/programs-waveAF/06-lanterns-progress.sahl': 'تقدم 9 من 12: 75%', 'examples/programs-waveAF/07-papyrus-calc1.sahl': 'سيقان بردي لازمة: 252 ساق', 'examples/programs-waveAF/11-papyrus-points.sahl': 'نقاط 10 متابعة: 420', 'examples/programs-waveAF/12-papyrus-progress.sahl': 'تقدم 7 من 10: 70%', 'examples/programs-waveAF/13-alabaster-calc1.sahl': 'كتل ألباستر لازمة: 5 كتلة', 'examples/programs-waveAF/17-alabaster-points.sahl': 'نقاط 10 متابعة: 438', 'examples/programs-waveAF/18-alabaster-progress.sahl': 'تقدم 6 من 8: 75%', 'examples/programs-waveAF/19-pearlinlay-calc1.sahl': 'قطع صدف لازمة: 1056 قطعة', 'examples/programs-waveAF/23-pearlinlay-points.sahl': 'نقاط 10 متابعة: 455', 'examples/programs-waveAF/24-pearlinlay-progress.sahl': 'تقدم 10 من 14: 71%', 'examples/programs-waveAF/25-sailmaking-calc1.sahl': 'أمتار قماش شراع: 102 متر', 'examples/programs-waveAF/29-sailmaking-points.sahl': 'نقاط 10 متابعة: 472', 'examples/programs-waveAF/30-sailmaking-progress.sahl': 'تقدم 4 من 6: 66%', 'examples/programs-waveAF/31-boatbuilding-calc1.sahl': 'ألواح هيكل مركب: 512 لوح', 'examples/programs-waveAF/35-boatbuilding-points.sahl': 'نقاط 10 متابعة: 490', 'examples/programs-waveAF/36-boatbuilding-progress.sahl': 'تقدم 3 من 5: 60%', 'examples/programs-waveAF/37-naymaking-calc1.sahl': 'عيدان غاب ناي: 68 عود', 'examples/programs-waveAF/41-naymaking-points.sahl': 'نقاط 10 متابعة: 508', 'examples/programs-waveAF/42-naymaking-progress.sahl': 'تقدم 12 من 16: 75%', 'examples/programs-waveAF/43-fezmaking-calc1.sahl': 'أمتار لباد طرابيش: 24 متر', 'examples/programs-waveAF/47-fezmaking-points.sahl': 'نقاط 10 متابعة: 525', 'examples/programs-waveAF/48-fezmaking-progress.sahl': 'تقدم 15 من 20: 75%', 'examples/programs-waveAF/49-sugarcane-calc1.sahl': 'عيدان قصب لازمة: 1080 عود', 'examples/programs-waveAF/53-sugarcane-points.sahl': 'نقاط 10 متابعة: 542', 'examples/programs-waveAF/54-sugarcane-progress.sahl': 'تقدم 13 من 18: 72%', 'examples/programs-waveAF/55-fulcart-calc1.sahl': 'كيلو فول قدرات: 204 كيلو', 'examples/programs-waveAF/59-fulcart-points.sahl': 'نقاط 10 متابعة: 560', 'examples/programs-waveAF/60-fulcart-progress.sahl': 'تقدم 11 من 15: 73%', 'examples/programs-waveAF/61-pickles-calc1.sahl': 'خضار مخلل لازم: 234 كيلو', 'examples/programs-waveAF/65-pickles-points.sahl': 'نقاط 10 متابعة: 578', 'examples/programs-waveAF/66-pickles-progress.sahl': 'تقدم 17 من 24: 70%', 'examples/programs-waveAF/67-prayerbeads-calc1.sahl': 'خرز سبح لازم: 4752 خرزة', 'examples/programs-waveAF/71-prayerbeads-points.sahl': 'نقاط 10 متابعة: 595', 'examples/programs-waveAF/72-prayerbeads-progress.sahl': 'تقدم 21 من 30: 70%', 'examples/programs-waveAF/73-kahk-calc1.sahl': 'دقيق كحك لازم: 90 كيلو', 'examples/programs-waveAF/77-kahk-points.sahl': 'نقاط 10 متابعة: 612', 'examples/programs-waveAF/78-kahk-progress.sahl': 'تقدم 9 من 13: 69%', 'examples/programs-waveAF/79-incense-calc1.sahl': 'راتنج بخور لازم: 6720 جرام', 'examples/programs-waveAF/83-incense-points.sahl': 'نقاط 10 متابعة: 630', 'examples/programs-waveAF/84-incense-progress.sahl': 'تقدم 12 من 17: 70%', 'examples/programs-waveAF/85-reedmats-calc1.sahl': 'حزم سمار لازمة: 420 حزمة', 'examples/programs-waveAF/89-reedmats-points.sahl': 'نقاط 10 متابعة: 648', 'examples/programs-waveAF/90-reedmats-progress.sahl': 'تقدم 16 من 22: 72%', 'examples/programs-waveAF/91-manuscripts-calc1.sahl': 'صفحات ترميم مخطوطات: 2520 صفحة', 'examples/programs-waveAF/95-manuscripts-points.sahl': 'نقاط 10 متابعة: 665', 'examples/programs-waveAF/96-manuscripts-progress.sahl': 'تقدم 7 من 9: 77%'}
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_studio_check_doctor_and_run(self):
        folder = os.path.join(ROOT, "examples", "waveAF-studio")
        self.assertEqual(check_target(folder)[2], [])
        errors, _warnings, stats = doctor(folder)
        self.assertEqual(errors, [])
        self.assertEqual(stats["pages"], 9)
        main_run = run_sahl(os.path.join(folder, "src", "main.sahl"))
        self.assertEqual(main_run.returncode, 0, main_run.stderr)
        self.assertIn("استوديو موجة AF", main_run.stdout)
        logic = run_sahl(os.path.join(folder, "tests", "test_main.sahl"))
        self.assertEqual(logic.returncode, 0, logic.stderr)
        self.assertEqual(logic.stdout.strip(),
                         "نجحت اختبارات استوديو موجة AF")
        smoke = run_sahl(os.path.join(folder, "tests", "smoke.sahl"))
        self.assertEqual(smoke.returncode, 0, smoke.stderr)
        self.assertIn('ألواح صاج فوانيس: 104 لوح', smoke.stdout)


class ToolsTest(unittest.TestCase):
    def row_for(self, report, name):
        return [r for r in report["templates"] if r["name"] == name][0]

    def assert_tool_clean(self, tool_name):
        tool = load_tool(tool_name)
        report = tool.build_report()
        self.assertEqual(report["registered"], len(TEMPLATES))
        self.assertEqual(report["broken"], [], tool_name)
        for name in NEW_TEMPLATES:
            row = self.row_for(report, name)
            self.assertEqual(row["issues"], [], (tool_name, name))
            self.assertEqual(row["notes"], [], (tool_name, name))
        self.assertEqual(tool.main(["--check"]), 0, tool_name)
        return tool, report

    def synthetic(self, files):
        tmp = tempfile.mkdtemp(prefix="sahl-wAF-tool-")
        for rel, text in files.items():
            path = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w", encoding="utf-8").write(text)
        return tmp

    def test_nav_icon_and_detects_mismatch(self):
        tool, report = self.assert_tool_clean("template_nav_icon_audit")
        self.assertGreaterEqual(report["total_pages"], 384)
        tmp = self.synthetic({"templates/alpha/src/main.sahl":
            'صفحة "ألفا" ايقونة "home" { }\n'
            'شريط_تنقل { عنصر_تنقل "ألفا" ايقونة "star" }\n'})
        bad = tool.build_report(root=tmp, templates=("alpha",))
        self.assertEqual(bad["broken"], ["alpha"])

    def test_state_handles_and_detects_missing(self):
        tool, report = self.assert_tool_clean(
            "template_state_handle_audit")
        self.assertGreaterEqual(report["modern"], 79)
        tmp = self.synthetic({"templates/alpha/src/screens/home.sahl":
            'زر "ضيف العنصر" ايقونة "save" { }\n'})
        bad = tool.build_report(root=tmp, templates=("alpha",))
        self.assertEqual(bad["broken"], ["alpha"])
        self.assertEqual(len(bad["templates"][0]["issues"]), 4)

    def test_storage_symmetry_and_detects_read_prefix(self):
        tool, _report = self.assert_tool_clean(
            "template_storage_symmetry_audit")
        tmp = self.synthetic({"templates/alpha/src/services/storage.sahl":
            'دالة احفظ_قيمة(مفتاح_الحفظ، قيمة_الحفظ) {\n'
            '    احفظ("alpha_" + مفتاح_الحفظ, قيمة_الحفظ)\n'
            '    رجع قيمة_الحفظ\n}\n'
            'دالة اقرا_قيمة(مفتاح_القراءة، قيمة_افتراضية) {\n'
            '    رجع اقرا("other_" + مفتاح_القراءة, قيمة_افتراضية)\n}\n'})
        bad = tool.build_report(root=tmp, templates=("alpha",))
        self.assertEqual(bad["broken"], ["alpha"])

    def test_manifest_sync_and_detects_package_mismatch(self):
        tool, report = self.assert_tool_clean(
            "template_manifest_config_sync_audit")
        self.assertGreaterEqual(report["fully_synced"], 128)
        manifest = {"package": "com.mostafa.alpha",
                    "permissions": ["اهتزاز"], "entry": "src/main.sahl",
                    "nameAr": "ألفا", "theme": "calm-light"}
        config = {"package": "com.mostafa.other",
                  "permissions": ["اهتزاز"], "entry": "src/main.sahl",
                  "appName": "ألفا", "accent": "#33566B", "rtl": True,
                  "theme": "calm-light"}
        tokens = {"color": {"accent": "#33566B"}}
        tmp = self.synthetic({
            "templates/alpha/sahl.json": json.dumps(manifest),
            "templates/alpha/config/app.json": json.dumps(config),
            "templates/alpha/design/tokens.json": json.dumps(tokens)})
        bad = tool.build_report(root=tmp, templates=("alpha",))
        self.assertEqual(bad["broken"], ["alpha"])

    def test_icon_svg_shape_and_detects_missing_soft(self):
        tool, report = self.assert_tool_clean(
            "template_icon_svg_shape_audit")
        self.assertGreaterEqual(report["modern"], 84)
        tmp = self.synthetic({
            "templates/alpha/assets/icon.svg":
                '<svg viewBox="0 0 108 108"><rect rx="24" '
                'fill="#33566B"/><circle fill="#FFFFFF"/>'
                '<rect fill="#FFFFFF"/></svg>',
            "templates/alpha/sahl.json": json.dumps(
                {"icon": {"letter": "أ",
                          "gradient": ["#33566B", "#E8EFF4"]}})})
        bad = tool.build_report(root=tmp, templates=("alpha",))
        self.assertEqual(bad["broken"], ["alpha"])

    def test_home_chip_action_and_detects_dead_chip(self):
        tool, report = self.assert_tool_clean(
            "template_home_chip_action_audit")
        self.assertGreaterEqual(report["modern"], 79)
        tmp = self.synthetic({"templates/alpha/src/screens/home.sahl":
            'زر "ضيف العنصر" ايقونة "save" { }\n'
            '            شريحة "مجال" ايقونة "star" {\n'
            '                حدث(عرض_حالة_alpha, "x")\n'
            '            }\n'
            '            شريحة "ميتة" ايقونة "star" {\n'
            '                تنبيه "x"\n'
            '            }\n'})
        bad = tool.build_report(root=tmp, templates=("alpha",))
        self.assertEqual(bad["broken"], ["alpha"])

    def test_settings_branch_and_detects_missing_zero(self):
        tool, report = self.assert_tool_clean(
            "template_settings_branch_audit")
        self.assertGreaterEqual(report["modern"], 127)
        tmp = self.synthetic({"templates/alpha/src/screens/settings.sahl":
            'مفتاح_اشعارات_alpha = مفتاح("تفعيل الإشعارات")\n'
            'احفظ_قيمة("اشعارات", "1")\n'})
        bad = tool.build_report(root=tmp, templates=("alpha",))
        self.assertEqual(bad["broken"], ["alpha"])

    def test_main_imports_and_detects_missing_service(self):
        tool, report = self.assert_tool_clean(
            "template_main_import_audit")
        self.assertGreaterEqual(report["modern"], 79)
        tmp = self.synthetic({
            "templates/alpha/src/screens/home.sahl":
                'زر "ضيف العنصر" ايقونة "save" { }\n',
            "templates/alpha/src/main.sahl":
                'استورد "themes/theme.sahl"\n'
                'استورد "screens/home.sahl"\n'})
        bad = tool.build_report(root=tmp, templates=("alpha",))
        self.assertEqual(bad["broken"], ["alpha"])

    def test_all_template_audit_tools_check_clean(self):
        tools = sorted(glob.glob(os.path.join(
            ROOT, "tools", "template_*_audit.py")))
        self.assertGreaterEqual(len(tools), 38)
        for path in tools:
            name = os.path.basename(path)[:-3]
            tool = load_tool(name)
            self.assertEqual(tool.main(["--check"]), 0, name)


class DocsTest(unittest.TestCase):
    def test_wave_docs_and_guides_exist(self):
        for rel in ("docs/waveAF-templates.md",
                    "docs/guide-waveAF-crafts.md",
                    "docs/guide-waveAF-tools.md"):
            path = os.path.join(ROOT, rel)
            self.assertTrue(os.path.isfile(path), rel)
            text = read(rel)
            self.assertIn("موجة AF", text, rel)
        wave_doc = read("docs/waveAF-templates.md")
        guide = read("docs/guide-waveAF-crafts.md")
        tools_guide = read("docs/guide-waveAF-tools.md")
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", wave_doc, name)
            self.assertIn(HONEST_LIMITS[name], wave_doc, name)
            self.assertIn(f"--template {name}", guide, name)
            self.assertIn(HONEST_LIMITS[name], guide, name)
        for tool_name in ['template_nav_icon_audit', 'template_state_handle_audit', 'template_storage_symmetry_audit', 'template_manifest_config_sync_audit', 'template_icon_svg_shape_audit', 'template_home_chip_action_audit', 'template_settings_branch_audit', 'template_main_import_audit']:
            self.assertIn(tool_name, tools_guide, tool_name)
        index = read("docs/guides-index.md")
        self.assertIn("guide-waveAF-crafts.md", index)
        self.assertIn("guide-waveAF-tools.md", index)
        self.assertIn("waveAF-templates.md", index)


if __name__ == "__main__":
    unittest.main(verbosity=2)
