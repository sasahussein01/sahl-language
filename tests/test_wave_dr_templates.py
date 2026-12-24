"""اختبارات موجة DR — قوالب سواحل وتضاريس داخلية وتسجيلها:
- 16 قالب شجرة كاملة جديدة (peninsula..meander) مسجلة في سقالة sahlc.py new فوق الـ464 القديمة
  (480 كلها): TEMPLATES و_VARIANTS متطابقين من غير تكرار، وvariant
  كل قالب مطابق لقالبِه (عنوان وسمة وصلاحيات ومفاتيح وحقل وحد صريح).
- حدود صريحة: تخطيط وحسابات محلية، مش تنفيذ فعلي من التطبيق
  ولا حجز ولا دفع — متأكدة في README والرئيسية والخدمة والإعدادات.
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر لكل قالب،
  وإنشاء فعلي بـsahlc.py new لكل قالب وفحص المشروع المتولد.
- تميّز فعلي عن القوالب القديمة: عناوين وألوان وأيقونات تنقل
  وأسماء دوال خدمة وعينات وقوائم تجهيز وشرائح وplaceholders
  ومفاتيح تخزين وحدود صريحة ومنحنيات نقاط وأهداف تقدم.
- 96 برنامج أمثلة في examples/programs-dr.
- أدوات dr_template_claim_audit, dr_example_coverage_audit,
  dr_template_tree_audit, dr_template_distinct_audit,
  dr_template_service_audit, dr_template_storage_audit,
  dr_template_manifest_audit, dr_template_docs_audit,
  dr_template_registration_audit مع كشف اصطناعي لكل كسر.
- APK إثبات dist/SahlWaveDR.apk لو اتبنى (بيتخطى بصراحة لو
  البناء محجوب بشغل موجة موازية، وده مذكور في docs/wave-dr.md).
شغلها: python3 tests/test_wave_dr_templates.py"""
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
from sahl_lang.scaffolder import AGENTS_MD, TEMPLATES, _VARIANTS  # noqa: E402

NEW_TEMPLATES = ('peninsula', 'isthmus', 'strait', 'cove', 'inlet', 'archipelago', 'shoal', 'sandbar', 'tombolo', 'bluff', 'escarpment', 'ravine', 'caldera', 'sinkhole', 'cavern', 'meander')
DOMAIN_FILES = {
    'peninsula': ('src/models/peninsula_coast.sahl',
               'src/components/peninsula_coast_card.sahl'),
    'isthmus': ('src/models/isthmus_neck.sahl',
               'src/components/isthmus_neck_card.sahl'),
    'strait': ('src/models/strait_passage.sahl',
               'src/components/strait_passage_card.sahl'),
    'cove': ('src/models/cove_inlet.sahl',
               'src/components/cove_inlet_card.sahl'),
    'inlet': ('src/models/inlet_channel.sahl',
               'src/components/inlet_channel_card.sahl'),
    'archipelago': ('src/models/archipelago_isles.sahl',
               'src/components/archipelago_isles_card.sahl'),
    'shoal': ('src/models/shoal_bank.sahl',
               'src/components/shoal_bank_card.sahl'),
    'sandbar': ('src/models/sandbar_ridge.sahl',
               'src/components/sandbar_ridge_card.sahl'),
    'tombolo': ('src/models/tombolo_link.sahl',
               'src/components/tombolo_link_card.sahl'),
    'bluff': ('src/models/bluff_face.sahl',
               'src/components/bluff_face_card.sahl'),
    'escarpment': ('src/models/escarpment_scarp.sahl',
               'src/components/escarpment_scarp_card.sahl'),
    'ravine': ('src/models/ravine_gully.sahl',
               'src/components/ravine_gully_card.sahl'),
    'caldera': ('src/models/caldera_rim.sahl',
               'src/components/caldera_rim_card.sahl'),
    'sinkhole': ('src/models/sinkhole_shaft.sahl',
               'src/components/sinkhole_shaft_card.sahl'),
    'cavern': ('src/models/cavern_chamber.sahl',
               'src/components/cavern_chamber_card.sahl'),
    'meander': ('src/models/meander_bend.sahl',
               'src/components/meander_bend_card.sahl'),
}
HONEST = "مش تنفيذ فعلي من التطبيق"
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")
NEW_TOOLS = ('dr_template_claim_audit', 'dr_example_coverage_audit',
             'dr_template_tree_audit', 'dr_template_distinct_audit',
             'dr_template_service_audit', 'dr_template_storage_audit',
             'dr_template_manifest_audit', 'dr_template_docs_audit',
             'dr_template_registration_audit')


def load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sahl(path):
    env = dict(os.environ,
               SAHL_FILES_DRR=tempfile.mkdtemp(prefix="sahl-wDR-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=60, env=env)


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


class RegistrationTest(unittest.TestCase):
    def test_dr_registered_above_464(self):
        self.assertGreaterEqual(len(TEMPLATES), 480)
        self.assertEqual(len(set(TEMPLATES)), len(TEMPLATES))
        self.assertEqual(set(TEMPLATES), set(_VARIANTS))
        on_disk = set(os.listdir(os.path.join(ROOT, "templates")))
        self.assertGreaterEqual(len(on_disk), 480)
        for name in NEW_TEMPLATES:
            self.assertIn(name, TEMPLATES, name)
            self.assertIn(name, on_disk, name)
            self.assertIn(f"|{name}", AGENTS_MD, name)
            cfg = json.loads(read(f"templates/{name}/sahl.json"))
            variant = _VARIANTS[name]
            self.assertEqual(variant["title"], cfg["nameAr"], name)
            self.assertEqual(variant["theme"], cfg["theme"], name)
            self.assertEqual(variant["permissions"],
                             cfg["permissions"], name)
            home = variant["home"]
            self.assertIn(HONEST, home, name)
            self.assertIn(f'عنوان "{cfg["nameAr"]}"', home, name)
            self.assertIsNone(EMOJI.search(home), name)
            template_home = read(
                f"templates/{name}/src/screens/home.sahl")
            for pattern in (r'اقرا_قيمة\("([^"]+)", "0"\)',
                            r'اقرا_قيمة\("(اخر_[^"]+)", "لسه مفيش"\)',
                            r'حقل_ادخال\("([^"]+)"\)'):
                match = re.search(pattern, template_home)
                self.assertIsNotNone(match, (name, pattern))
                self.assertIn(match.group(1), home, name)
            limit = re.search(r'وصف "[^"]*محفوظة محلياً\. ([^"]+)"',
                              template_home)
            self.assertIsNotNone(limit, name)
            self.assertIn(limit.group(1), home, name)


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
            for sub in ("assets/icons", "assets/images", "assets/fonts",
                        "assets/lottie", "design", "config", "build",
                        "docs", "tests", "src/screens", "src/components",
                        "src/services", "src/models", "src/themes"):
                self.assertTrue(os.path.isdir(
                    os.path.join(folder, sub)), (name, sub))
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
            self.assertIn("مسجل في سقالة", readme, name)
            main_src = read(f"templates/{name}/src/main.sahl")
            self.assertIsNone(EMOJI.search(main_src), name)
            self.assertEqual(
                len(re.findall(r'(?m)^\s+صفحة\s+"', main_src)), 3, name)
            self.assertIn(HONEST,
                          read(f"templates/{name}/src/screens/home.sahl"),
                          name)
            service = read(f"templates/{name}/src/services/{name}.sahl")
            self.assertIn(HONEST, service, name)
            self.assertIn(HONEST, read(
                f"templates/{name}/src/screens/settings.sahl"), name)
            self.assertEqual(
                len(re.findall(r"(?m)^دالة\s+", service)), 8, name)
            for token in ("http://", "https://", "جلب(", "طلب_شبكة"):
                self.assertNotIn(token, service, (name, token))

    def test_distinct_from_older_templates(self):
        on_disk = sorted(os.listdir(os.path.join(ROOT, "templates")))
        old = [n for n in on_disk if n not in NEW_TEMPLATES]
        self.assertGreaterEqual(len(old), 464)

        def accent(name):
            tokens = json.load(open(os.path.join(
                ROOT, "templates", name, "design", "tokens.json"),
                encoding="utf-8"))
            return tokens["color"]["accent"].upper()

        old_accents = {accent(n) for n in old}
        new_accents = [accent(n) for n in NEW_TEMPLATES]
        self.assertEqual(len(set(new_accents)), 16)
        self.assertTrue(old_accents.isdisjoint(new_accents))

        def title(name):
            manifest = json.load(open(os.path.join(
                ROOT, "templates", name, "sahl.json"), encoding="utf-8"))
            return manifest["nameAr"]

        old_titles = {title(n) for n in old}
        new_titles = [title(n) for n in NEW_TEMPLATES]
        self.assertEqual(len(set(new_titles)), 16)
        self.assertTrue(old_titles.isdisjoint(new_titles))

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
        old_icons, old_chips = set(), set()
        for n in old:
            samples, checklist, chips, placeholder, keys = home_bits(n)
            old_samples |= {s for s, _d in samples}
            old_check |= set(checklist)
            if chips:
                old_chips.add(chips[0])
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
        self.assertTrue(old_chips.isdisjoint(new_chips))
        self.assertEqual(len(set(new_place)), 16)
        self.assertTrue(old_place.isdisjoint(new_place))
        self.assertTrue(old_keys.isdisjoint(new_keys))
        self.assertEqual(len(set(new_days)), 16)
        self.assertEqual(len(set(new_icons)), 16)
        self.assertTrue(old_icons.isdisjoint(new_icons))
        self.assertEqual(len(set(new_goals)), 16)
        self.assertTrue(all(g >= 256 for g in new_goals))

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
            self.assertGreaterEqual(mult, 377)
            self.assertGreater(bonus20, bonus10)

        limits = []
        for n in NEW_TEMPLATES:
            readme = read(f"templates/{n}/README.md")
            match = re.search(r"ده دفتر تخطيط وحسابات محلي، (.+?)؛",
                              readme, re.S)
            limits.append(match.group(1).replace("\n", " "))
        self.assertEqual(len(set(limits)), 16)

    def test_check_doctor_and_run(self):
        jobs = []
        for name in NEW_TEMPLATES:
            folder = os.path.join(ROOT, "templates", name)
            self.assertEqual(doctor(folder)[0], [], name)
            self.assertEqual(check_target(folder)[2], [], name)
            for rel in ("tests/test_main.sahl", "tests/smoke.sahl",
                        "src/main.sahl"):
                jobs.append((name, rel, os.path.join(folder, rel)))
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda j: (j, run_sahl(j[2])), jobs))
        for (name, rel, _path), result in results:
            self.assertEqual(result.returncode, 0,
                             (name, rel, result.stderr))
            if rel == "tests/test_main.sahl":
                self.assertIn(f"نجحت اختبارات قالب {name}",
                              result.stdout)

    def test_sahlc_new_for_each_dr_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in NEW_TEMPLATES:
                result = subprocess.run(
                    [sys.executable, os.path.join(ROOT, "sahlc.py"),
                     "new", f"dr-{name}", "--template", name,
                     "--parent", tmp],
                    capture_output=True, text=True, timeout=120)
                self.assertEqual(result.returncode, 0,
                                 (name, result.stderr))
                dest = os.path.join(tmp, f"dr-{name}")
                self.assertEqual(doctor(dest)[0], [], name)
                self.assertEqual(check_target(dest)[2], [], name)
                with open(os.path.join(dest, "src", "screens",
                                       "home.sahl"),
                          encoding="utf-8") as fh:
                    home = fh.read()
                self.assertIn(HONEST, home, name)
                self.assertIn(_VARIANTS[name]["title"], home, name)
                self.assertTrue(os.path.isfile(os.path.join(
                    dest, "src", "services", name + ".sahl")), name)
                with open(os.path.join(dest, "AGENTS.md"),
                          encoding="utf-8") as fh:
                    agents = fh.read()
                self.assertIn(f"|{name}", agents, name)
                smoke = run_sahl(os.path.join(dest, "tests",
                                              "smoke.sahl"))
                self.assertEqual(smoke.returncode, 0,
                                 (name, smoke.stderr))


class ExamplesTest(unittest.TestCase):
    def test_ninety_six_programs_run(self):
        folder = os.path.join(ROOT, "examples", "programs-dr")
        files = sorted(os.listdir(folder))
        self.assertEqual(len(files), 96)
        self.assertEqual([f[:2] for f in files],
                         [f"{i:02d}" for i in range(1, 97)])
        for name in NEW_TEMPLATES:
            mine = [f for f in files if f"-{name}-" in f]
            self.assertEqual(len(mine), 6, name)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(
                lambda fn: (fn, run_sahl(os.path.join(folder, fn))),
                files))
        for fn, result in results:
            self.assertEqual(result.returncode, 0, (fn, result.stderr))
            self.assertEqual(
                len([l for l in result.stdout.splitlines() if l.strip()]),
                2, fn)

    def test_apk_strict_audit(self):
        apk = os.path.join(ROOT, "dist", "SahlWaveDR.apk")
        self.assertTrue(os.path.isfile(apk), "APK إثبات DR مفقود")
        self.assertGreater(os.path.getsize(apk), 50000)
        with open(apk, "rb") as fh:
            self.assertEqual(fh.read(2), b"PK")
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools", "audit_apks.py"),
             "--strict", "--json", apk],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        row = json.loads(result.stdout)[0]
        self.assertEqual(row["package"], "com.mostafa.peninsula")
        self.assertEqual(row["min_sdk"], 26)
        self.assertEqual(row["target_sdk"], 34)
        self.assertFalse(row["debuggable"])
        self.assertEqual(row["problems"], [])
        self.assertEqual(set(row["permissions"]),
                         {"android.permission.VIBRATE",
                          "android.permission.POST_NOTIFICATIONS"})
        self.assertIn("v2", row["signature_schemes"])
        self.assertIn("v3", row["signature_schemes"])

class ToolsTest(unittest.TestCase):
    def test_new_tools_clean_on_real_repo(self):
        for name in NEW_TOOLS:
            module = load_tool(name)
            report = module.build_report()
            self.assertEqual(report["broken"], [], name)
            self.assertEqual(report["dr"], 16, name)
            self.assertGreaterEqual(report["registered"], 480, name)
            self.assertEqual(report["registration_pending"], [], name)
            if "global_issues" in report:
                self.assertEqual(report["global_issues"], [], name)
            for tpl in NEW_TEMPLATES:
                row = module.audit_template(tpl)
                self.assertEqual(row["issues"], [], (name, tpl))

    def _synthetic_root(self, tmp):
        root = os.path.join(tmp, "root")
        for tpl in ("peninsula", "isthmus"):
            shutil.copytree(
                os.path.join(ROOT, "templates", tpl),
                os.path.join(root, "templates", tpl))
        shutil.copytree(os.path.join(ROOT, "examples", "programs-dr"),
                        os.path.join(root, "examples", "programs-dr"))
        return root

    def _mutate(self, root, rel, old, new):
        path = os.path.join(root, rel)
        text = open(path, encoding="utf-8").read()
        self.assertIn(old, text, rel)
        open(path, "w", encoding="utf-8").write(text.replace(old, new, 1))

    def test_synthetic_breaks_detected(self):
        cases = [
            ("dr_template_claim_audit",
             "templates/peninsula/README.md",
             HONEST, "تنفيذ شغال فعلاً"),
            ("dr_template_tree_audit",
             "templates/peninsula/docs/architecture.md",
             "src/main.sahl", "src/other.sahl"),
            ("dr_template_service_audit",
             "templates/peninsula/src/services/peninsula.sahl",
             "عدد_مرات_متابعة * 377", "عدد_مرات_متابعة * 100"),
            ("dr_template_storage_audit",
             "templates/peninsula/src/services/storage.sahl",
             'احفظ("peninsula_"', 'احفظ("x_"'),
            ("dr_template_manifest_audit",
             "templates/peninsula/config/app.json",
             '"orientation": "portrait"', '"orientation": "landscape"'),
            ("dr_template_docs_audit",
             "templates/peninsula/README.md",
             "مسجل في سقالة", "مسجل"),
        ]
        for tool, rel, old, new in cases:
            with tempfile.TemporaryDirectory() as tmp:
                root = self._synthetic_root(tmp)
                if tool == "dr_template_tree_audit":
                    os.remove(os.path.join(root, rel))
                else:
                    self._mutate(root, rel, old, new)
                module = load_tool(tool)
                row = module.audit_template("peninsula", root=root)
                self.assertTrue(row["issues"], (tool, row))
        with tempfile.TemporaryDirectory() as tmp:
            root = self._synthetic_root(tmp)
            os.remove(os.path.join(
                root, "examples", "programs-dr",
                "01-peninsula-calc1.sahl"))
            module = load_tool("dr_example_coverage_audit")
            row = module.audit_template("peninsula", root=root)
            self.assertTrue(row["issues"], row)
        with tempfile.TemporaryDirectory() as tmp:
            root = self._synthetic_root(tmp)
            accent = json.load(open(os.path.join(
                ROOT, "templates", "peninsula", "design",
                "tokens.json"), encoding="utf-8"))["color"]["accent"]
            other = json.load(open(os.path.join(
                ROOT, "templates", "isthmus", "design",
                "tokens.json"), encoding="utf-8"))["color"]["accent"]
            self._mutate(root, "templates/isthmus/design/tokens.json",
                         other, accent)
            module = load_tool("dr_template_distinct_audit")
            row = module.audit_template("peninsula", root=root)
            self.assertTrue(row["issues"], row)
        with tempfile.TemporaryDirectory() as tmp:
            root = self._synthetic_root(tmp)
            cfg_path = os.path.join(root, "templates", "peninsula",
                                    "sahl.json")
            cfg = json.load(open(cfg_path, encoding="utf-8"))
            cfg["nameAr"] = "عنوان متغير"
            open(cfg_path, "w", encoding="utf-8").write(
                json.dumps(cfg, ensure_ascii=False))
            module = load_tool("dr_template_registration_audit")
            row = module.audit_template("peninsula", root=root)
            self.assertTrue(row["issues"], row)


class DocsTest(unittest.TestCase):
    def test_wave_doc(self):
        wave = read("docs/wave-dr.md")
        for name in NEW_TEMPLATES:
            self.assertIn(f"`{name}`", wave, name)
        self.assertIn(HONEST, wave)
        self.assertIn("96", wave)
        self.assertIn("464", wave)
        self.assertIn("480", wave)
        self.assertIn("Galaxy A72", wave)
        self.assertIn("لسه", wave)
        for tool in NEW_TOOLS:
            self.assertIn(tool, wave, tool)


if __name__ == "__main__":
    unittest.main(verbosity=2)
