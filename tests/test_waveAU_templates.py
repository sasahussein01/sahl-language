"""اختبارات موجة AU — قوالب ورش متخصصة وترفيه وأمثلة وأدوات:
- 16 قالب شجرة كاملة جديدة (padel/bowling/climbing/gokart/
  arcade/yogastudio/theatertroupe/podcast/
  photostudio/signshop/frameshop/aluminum/
  welding/ironing/phonerepair/skating) مسجلة في السقالة (208 كلها).
- حدود صريحة: تخطيط وحسابات محلية، مش تنفيذ فعلي من التطبيق
  ولا حجز ولا دفع ولا لعب فعلي — متأكدة في README
  والرئيسية والخدمة والإعدادات.
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر،
  وإنشاء مشروع من كل قالب جديد وفحصه وتشغيل دخانِه.
- تميّز فعلي عن القوالب القديمة: ألوان وأيقونات تنقل وأسماء
  دوال خدمة وعينات وقوائم تجهيز وشرائح وplaceholders ومفاتيح
  تخزين وحدود صريحة ومنحنيات نقاط وأهداف تقدم من غير تكرار.
- 96 برنامج أمثلة في examples/programs-waveAU وتطبيق
  examples/waveAU-studio تسع صفحات.
- أدوات specialist_template_claim_audit, specialist_example_coverage_audit, template_home_calc_chip_args_audit, template_details_near_chip_audit,
  template_card_counter_key_audit, template_model_display_line_audit, template_home_add_guard_audit, template_service_near_bands_audit،
  مع كشف اصطناعي لكل كسر، وكل أدوات تدقيق القوالب --check.
- وثيقة الموجة والدليلان وفهرس الأدلة.
شغلها: python3 tests/test_waveAU_templates.py"""
import glob
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.project import check_target, doctor  # noqa: E402
from sahl_lang.scaffolder import TEMPLATES, _VARIANTS, create_project  # noqa: E402

NEW_TEMPLATES = ('padel', 'bowling', 'climbing', 'gokart', 'arcade', 'yogastudio', 'theatertroupe', 'podcast', 'photostudio', 'signshop', 'frameshop', 'aluminum', 'welding', 'ironing', 'phonerepair', 'skating')
DOMAIN_FILES = {'padel': ('src/models/padel_match.sahl', 'src/components/padel_match_card.sahl'), 'bowling': ('src/models/bowling_game.sahl', 'src/components/bowling_game_card.sahl'), 'climbing': ('src/models/climbing_route.sahl', 'src/components/climbing_route_card.sahl'), 'gokart': ('src/models/kart_race.sahl', 'src/components/kart_race_card.sahl'), 'arcade': ('src/models/arcade_round.sahl', 'src/components/arcade_round_card.sahl'), 'yogastudio': ('src/models/yoga_session.sahl', 'src/components/yoga_session_card.sahl'), 'theatertroupe': ('src/models/theatre_show.sahl', 'src/components/theatre_show_card.sahl'), 'podcast': ('src/models/podcast_episode.sahl', 'src/components/podcast_episode_card.sahl'), 'photostudio': ('src/models/photo_session.sahl', 'src/components/photo_session_card.sahl'), 'signshop': ('src/models/sign_order.sahl', 'src/components/sign_order_card.sahl'), 'frameshop': ('src/models/frame_order.sahl', 'src/components/frame_order_card.sahl'), 'aluminum': ('src/models/aluminum_window.sahl', 'src/components/aluminum_window_card.sahl'), 'welding': ('src/models/welding_job.sahl', 'src/components/welding_job_card.sahl'), 'ironing': ('src/models/ironing_bundle.sahl', 'src/components/ironing_bundle_card.sahl'), 'phonerepair': ('src/models/phone_repair.sahl', 'src/components/phone_repair_card.sahl'), 'skating': ('src/models/skating_round.sahl', 'src/components/skating_round_card.sahl')}
HONEST = "مش تنفيذ فعلي من التطبيق"
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")
NEW_TOOLS = ('specialist_template_claim_audit', 'specialist_example_coverage_audit', 'template_home_calc_chip_args_audit', 'template_details_near_chip_audit', 'template_card_counter_key_audit', 'template_model_display_line_audit', 'template_home_add_guard_audit', 'template_service_near_bands_audit')


def load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sahl(path):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wAU-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=60, env=env)


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


class RegistrationTest(unittest.TestCase):
    def test_two_hundred_eight_registered_with_variants(self):
        self.assertGreaterEqual(len(TEMPLATES), 208)
        for name in TEMPLATES:
            self.assertIn(name, _VARIANTS, name)
            self.assertTrue(_VARIANTS[name]["home"].strip(), name)
            self.assertTrue(os.path.isdir(
                os.path.join(ROOT, "templates", name)), name)
        for name in NEW_TEMPLATES:
            self.assertIn(name, TEMPLATES)
            self.assertIn(HONEST, _VARIANTS[name]["home"], name)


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
            self.assertIn(f"src/services/{name}.sahl", files, name)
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
            self.assertIn(HONEST, readme, name)
            main_src = read(f"templates/{name}/src/main.sahl")
            self.assertIsNone(EMOJI.search(main_src), name)
            self.assertEqual(
                len(re.findall(r'(?m)^\s+صفحة\s+"', main_src)), 3, name)
            home = read(f"templates/{name}/src/screens/home.sahl")
            self.assertIn(HONEST, home, name)
            service = read(f"templates/{name}/src/services/{name}.sahl")
            self.assertIn(HONEST, service, name)
            settings = read(f"templates/{name}/src/screens/settings.sahl")
            self.assertIn(HONEST, settings, name)
            self.assertEqual(
                len(re.findall(r"(?m)^دالة\s+", service)), 8, name)
            for token in ("http://", "https://", "جلب(", "طلب_شبكة"):
                self.assertNotIn(token, service, (name, token))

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

        old_funcs = set()
        for n in old:
            old_funcs |= service_functions(n)
        seen = set()
        for n in NEW_TEMPLATES:
            funcs = service_functions(n)
            self.assertEqual(len(funcs), 8, n)
            self.assertTrue(funcs.isdisjoint(old_funcs), n)
            self.assertTrue(funcs.isdisjoint(seen), n)
            seen |= funcs

        def home_bits(name):
            home = read(f"templates/{name}/src/screens/home.sahl")
            samples = re.findall(r'بطاقة_\w+\("([^"]+)", (\d+)\)', home)
            checklist = re.findall(
                r'عنصر_قائمة "([^"]+)" ايقونة "check_circle"', home)
            chips = re.findall(r'شريحة "([^"]+)"', home)
            placeholder = re.findall(r'حقل_ادخال\("([^"]+)"\)', home)
            keys = re.findall(r'(?:اقرا|احفظ)_قيمة\("([^"]+)"', home)
            return samples, checklist, chips, placeholder, keys

        old_samples, old_check, old_place, old_keys = set(), set(), set(), set()
        old_icons = set()
        for n in old:
            samples, checklist, _c, placeholder, keys = home_bits(n)
            old_samples |= {s for s, _d in samples}
            old_check |= set(checklist)
            old_place |= set(placeholder)
            old_keys |= set(keys)
            icons = re.findall(r'صفحة "[^"]+" ايقونة "([^"]+)"',
                               read(f"templates/{n}/src/main.sahl"))
            if icons:
                old_icons.add(icons[0])
        new_samples, new_check, new_place, new_keys = [], [], [], []
        new_chips, new_days, new_icons, new_goals = [], [], [], []
        for n in NEW_TEMPLATES:
            samples, checklist, chips, placeholder, keys = home_bits(n)
            self.assertEqual(len(samples), 3, n)
            self.assertEqual(len(checklist), 3, n)
            new_samples += [s for s, _d in samples]
            new_days.append(tuple(int(d) for _s, d in samples))
            new_check += checklist
            new_chips.append(chips[0] if chips else "")
            new_place += placeholder
            new_keys += keys
            main_src = read(f"templates/{n}/src/main.sahl")
            new_icons.append(re.findall(
                r'صفحة "[^"]+" ايقونة "([^"]+)"', main_src)[0])
            details = read(f"templates/{n}/src/screens/details.sahl")
            goal = re.search(r"هدف المتابعة (\d+) ", details)
            self.assertIsNotNone(goal, n)
            new_goals.append(int(goal.group(1)))
        self.assertEqual(len(set(new_samples)), 48)
        self.assertTrue(old_samples.isdisjoint(new_samples))
        self.assertEqual(len(set(new_check)), 48)
        self.assertTrue(old_check.isdisjoint(new_check))
        self.assertEqual(len(set(new_chips)), 16)
        self.assertEqual(len(set(new_place)), 16)
        self.assertTrue(old_place.isdisjoint(new_place))
        self.assertTrue(old_keys.isdisjoint(new_keys))
        self.assertEqual(len(set(new_days)), 16)
        self.assertEqual(len(set(new_icons)), 16)
        self.assertTrue(old_icons.isdisjoint(new_icons))
        self.assertEqual(len(set(new_goals)), 16)

        def curve(name):
            path = os.path.join(ROOT, "templates", name, "src",
                                "services", name + ".sahl")
            if not os.path.isfile(path):
                return None
            service = open(path, encoding="utf-8").read()
            match = re.search(
                r"نقاط = \S+ \* (\d+).*?>= 10 \{ نقاط \+= (\d+)"
                r".*?>= 20 \{ نقاط \+= (\d+)", service, re.S)
            return tuple(map(int, match.groups())) if match else None

        old_curves = {curve(n) for n in old if curve(n)}
        new_curves = [curve(n) for n in NEW_TEMPLATES]
        self.assertEqual(len(set(new_curves)), 16)
        self.assertTrue(old_curves.isdisjoint(new_curves))
        for mult, bonus10, bonus20 in new_curves:
            self.assertGreaterEqual(mult, 105)
            self.assertGreater(bonus20, bonus10)

        limits = []
        for n in NEW_TEMPLATES:
            readme = read(f"templates/{n}/README.md")
            match = re.search(r"ده دفتر تخطيط وحسابات محلي، (.+?)؛",
                              readme, re.S)
            limits.append(match.group(1).replace("\n", " "))
        self.assertEqual(len(set(limits)), 16)

    def test_check_doctor_and_run(self):
        for name in NEW_TEMPLATES:
            folder = os.path.join(ROOT, "templates", name)
            self.assertEqual(doctor(folder)[0], [], name)
            self.assertEqual(check_target(folder)[2], [], name)
            for rel in ("tests/test_main.sahl", "tests/smoke.sahl",
                        "src/main.sahl"):
                result = run_sahl(os.path.join(folder, rel))
                self.assertEqual(result.returncode, 0,
                                 (name, rel, result.stderr))
            result = run_sahl(os.path.join(folder, "tests/test_main.sahl"))
            self.assertIn(f"نجحت اختبارات قالب {name}", result.stdout)

    def test_create_project_from_new_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in NEW_TEMPLATES:
                dest = create_project(f"my-{name}", template=name,
                                      parent=tmp)
                self.assertEqual(doctor(dest)[0], [], name)
                self.assertEqual(check_target(dest)[2], [], name)
                self.assertTrue(os.path.isfile(
                    os.path.join(dest, "src", "services",
                                 name + ".sahl")), name)
                result = run_sahl(os.path.join(
                    dest, "tests", "smoke.sahl"))
                self.assertEqual(result.returncode, 0,
                                 (name, result.stderr))


class ExamplesTest(unittest.TestCase):
    def test_ninety_six_programs_run(self):
        folder = os.path.join(ROOT, "examples", "programs-waveAU")
        files = sorted(os.listdir(folder))
        self.assertEqual(len(files), 96)
        self.assertEqual([f[:2] for f in files],
                         [f"{i:02d}" for i in range(1, 97)])
        for name in NEW_TEMPLATES:
            mine = [f for f in files if f"-{name}-" in f]
            self.assertEqual(len(mine), 6, name)
        for fn in files:
            result = run_sahl(os.path.join(folder, fn))
            self.assertEqual(result.returncode, 0, (fn, result.stderr))
            self.assertEqual(
                len([l for l in result.stdout.splitlines() if l.strip()]),
                2, fn)

    def test_studio_nine_pages(self):
        folder = os.path.join(ROOT, "examples", "waveAU-studio")
        self.assertEqual(doctor(folder)[0], [])
        self.assertEqual(check_target(folder)[2], [])
        main_src = read("examples/waveAU-studio/src/main.sahl")
        self.assertEqual(
            len(re.findall(r'(?m)^\s+صفحة\s+"', main_src)), 9)
        self.assertIn(HONEST, read("examples/waveAU-studio/README.md"))
        for rel in ("tests/test_main.sahl", "tests/smoke.sahl",
                    "src/main.sahl"):
            result = run_sahl(os.path.join(folder, rel))
            self.assertEqual(result.returncode, 0, (rel, result.stderr))
        result = run_sahl(os.path.join(folder, "tests/test_main.sahl"))
        self.assertIn("نجحت اختبارات استوديو موجة AU", result.stdout)


class ToolsTest(unittest.TestCase):
    def test_new_tools_clean_on_real_repo(self):
        for name in NEW_TOOLS:
            module = load_tool(name)
            report = module.build_report()
            self.assertEqual(report["broken"], [], name)
            self.assertEqual(report["registered"], len(TEMPLATES), name)
            for tpl in NEW_TEMPLATES:
                row = module.audit_template(tpl)
                self.assertEqual(row["issues"], [], (name, tpl))

    def _synthetic_root(self, tmp):
        root = os.path.join(tmp, "root")
        shutil.copytree(os.path.join(ROOT, "templates", "padel"),
                        os.path.join(root, "templates", "padel"))
        shutil.copytree(os.path.join(ROOT, "examples", "programs-waveAU"),
                        os.path.join(root, "examples", "programs-waveAU"))
        return root

    def _mutate(self, root, rel, old, new):
        path = os.path.join(root, rel)
        text = open(path, encoding="utf-8").read()
        self.assertIn(old, text, rel)
        open(path, "w", encoding="utf-8").write(text.replace(old, new, 1))

    def test_synthetic_breaks_detected(self):
        cases = [
            ("specialist_template_claim_audit",
             "templates/padel/README.md",
             HONEST, "تنفيذ شغال فعلاً"),
            ("template_home_calc_chip_args_audit",
             "templates/padel/src/screens/home.sahl",
             "ساعات_ملاعب_بادل(4، 6)", "ساعات_ملاعب_بادل(5، 6)"),
            ("template_details_near_chip_audit",
             "templates/padel/src/screens/details.sahl",
             "وصف_قرب_مباريات_بادل(2)", "وصف_قرب_مباريات_بادل(9)"),
            ("template_card_counter_key_audit",
             "templates/padel/src/components/padel_match_card.sahl",
             'اقرا_قيمة("مباريات_بادل"', 'اقرا_قيمة("حاجة_تانية"'),
            ("template_model_display_line_audit",
             "templates/padel/src/models/padel_match.sahl",
             "دالة سطر_العرض()", "دالة سطر_العرض_تاني()"),
            ("template_home_add_guard_audit",
             "templates/padel/src/screens/home.sahl",
             'تنبيه "اكتب الاسم الأول"', 'تنبيه "اكتب أي حاجة"'),
            ("template_service_near_bands_audit",
             "templates/padel/src/services/padel.sahl",
             "<= 14", "<= 21"),
        ]
        for tool, rel, old, new in cases:
            with tempfile.TemporaryDirectory() as tmp:
                root = self._synthetic_root(tmp)
                self._mutate(root, rel, old, new)
                module = load_tool(tool)
                row = module.audit_template("padel", root=root)
                self.assertTrue(row["issues"], (tool, row))
        with tempfile.TemporaryDirectory() as tmp:
            root = self._synthetic_root(tmp)
            os.remove(os.path.join(
                root, "examples", "programs-waveAU",
                "01-padel-calc1.sahl"))
            module = load_tool("specialist_example_coverage_audit")
            row = module.audit_template("padel", root=root)
            self.assertTrue(row["issues"], row)

    def test_all_template_audits_check_clean(self):
        tools = sorted(glob.glob(os.path.join(
            ROOT, "tools", "template_*.py")))
        tools += [os.path.join(ROOT, "tools", name + ".py")
                  for name in NEW_TOOLS
                  if not name.startswith("template_")]
        self.assertGreaterEqual(len(tools), 74)

        def run(tool):
            result = subprocess.run(
                [sys.executable, tool, "--check"],
                capture_output=True, text=True, timeout=900)
            return tool, result.returncode, result.stdout[-500:]

        with ThreadPoolExecutor(max_workers=8) as pool:
            for tool, code, tail in pool.map(run, tools):
                self.assertEqual(code, 0, (tool, tail))


class DocsTest(unittest.TestCase):
    def test_wave_docs_and_index(self):
        wave = read("docs/waveAU-templates.md")
        guide = read("docs/guide-waveAU-specialist.md")
        tools_guide = read("docs/guide-waveAU-tools.md")
        index = read("docs/guides-index.md")
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", wave, name)
            self.assertIn(f"--template {name}", guide, name)
        self.assertIn(HONEST, wave)
        self.assertIn("208", wave)
        self.assertIn("96", wave)
        for tool in NEW_TOOLS:
            self.assertIn(tool, wave, tool)
            self.assertIn(tool, tools_guide, tool)
        for doc in ("waveAU-templates.md", "guide-waveAU-specialist.md",
                    "guide-waveAU-tools.md"):
            self.assertIn(doc, index, doc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
