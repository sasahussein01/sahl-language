"""اختبارات موجة BI — تسجيل قوالب موجة BG الستة عشر في السقالة:
- nilometer/sluicegate/canalcare/fountain/caravanserai/bathhouse/
  limekiln/charcoal/ropewalk/saddlery/granary/threshingfloor/
  quarry/observatory/sundial/puppetry كانت على القرص بشجرة كاملة
  فوق الـ240 المسجلة، وبقت مسجلة في TEMPLATES و_VARIANTS
  (256 كلها، من غير تكرار، والمسجل = اللي على القرص بالظبط).
- variant كل قالب مطابق لقالبِه: العنوان والسمة والصلاحيات من
  sahl.json، ومفاتيح التخزين وحقل الإدخال والحد الصريح
  «مش تنفيذ فعلي من التطبيق» من شاشته الرئيسية، واسمه في
  قائمة قوالب AGENTS المدمجة في السقالة.
- `sahlc.py new --template <slug>` بيشتغل فعلياً لكل قالب من
  الستة عشر، والمشروع المتولد بيعدي doctor وcheck وبيشغل
  دخانِه بالمفسر، وشاشته الرئيسية شايلة الحد الصريح وخدمة
  القالب وصلت معاه.
- أداة tools/bi_template_registration_audit.py نضيفة على الريبو
  الحقيقي وبتكشف كسر اصطناعي.
- وثيقة docs/wave-bi.md حاضرة بالعدد والحدود الصريحة.
شغلها: python3 tests/test_wave_bi_registration.py"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.project import check_target, doctor  # noqa: E402
from sahl_lang.scaffolder import AGENTS_MD, TEMPLATES, _VARIANTS  # noqa: E402

BG_TEMPLATES = ('nilometer', 'sluicegate', 'canalcare', 'fountain',
                'caravanserai', 'bathhouse', 'limekiln', 'charcoal',
                'ropewalk', 'saddlery', 'granary', 'threshingfloor',
                'quarry', 'observatory', 'sundial', 'puppetry')
HONEST = "مش تنفيذ فعلي من التطبيق"
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sahl(path):
    env = dict(os.environ,
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-wBI-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=60, env=env)


class RegistrationCountTest(unittest.TestCase):
    def test_two_hundred_fifty_six_registered(self):
        # موجة BM سجلت 16 فوق الـ256، فالعدد حد أدنى مش رقم ثابت
        self.assertGreaterEqual(len(TEMPLATES), 256)
        self.assertEqual(len(set(TEMPLATES)), len(TEMPLATES))
        self.assertEqual(set(TEMPLATES), set(_VARIANTS))
        for name in BG_TEMPLATES:
            self.assertIn(name, TEMPLATES)
        for name in TEMPLATES:
            self.assertTrue(_VARIANTS[name]["home"].strip(), name)
            self.assertTrue(os.path.isdir(
                os.path.join(ROOT, "templates", name)), name)

    def test_registered_equals_on_disk(self):
        on_disk = set(os.listdir(os.path.join(ROOT, "templates")))
        self.assertGreaterEqual(len(on_disk), 256)
        self.assertTrue(set(TEMPLATES) <= on_disk)

    def test_bg_variants_match_their_templates(self):
        for name in BG_TEMPLATES:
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
            self.assertIn(f"|{name}", AGENTS_MD, name)


class SahlcNewTest(unittest.TestCase):
    def test_sahlc_new_for_each_bg_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in BG_TEMPLATES:
                result = subprocess.run(
                    [sys.executable, os.path.join(ROOT, "sahlc.py"),
                     "new", f"bi-{name}", "--template", name,
                     "--parent", tmp],
                    capture_output=True, text=True, timeout=120)
                self.assertEqual(result.returncode, 0,
                                 (name, result.stderr))
                dest = os.path.join(tmp, f"bi-{name}")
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


class ToolsTest(unittest.TestCase):
    def test_registration_audit_clean_on_real_repo(self):
        module = load_tool("bi_template_registration_audit")
        report = module.build_report()
        self.assertEqual(report["broken"], [])
        self.assertEqual(report["global_issues"], [])
        self.assertGreaterEqual(report["registered"], 256)
        self.assertGreaterEqual(report["on_disk"], 256)
        self.assertEqual(report["bg"], 16)
        self.assertEqual(report["consistent"], 16)
        self.assertEqual(report["registration_pending"], [])
        self.assertEqual(report["unregistered_on_disk"], [])
        self.assertEqual(report["registered_missing_disk"], [])
        result = subprocess.run(
            [sys.executable, os.path.join(
                ROOT, "tools", "bi_template_registration_audit.py"),
             "--check", "--json"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreaterEqual(json.loads(result.stdout)["registered"], 256)

    def test_synthetic_break_detected(self):
        module = load_tool("bi_template_registration_audit")
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "root")
            shutil.copytree(os.path.join(ROOT, "templates",
                                         "nilometer"),
                            os.path.join(root, "templates",
                                         "nilometer"))
            cfg_path = os.path.join(root, "templates", "nilometer",
                                    "sahl.json")
            with open(cfg_path, encoding="utf-8") as fh:
                cfg = json.loads(fh.read())
            cfg["nameAr"] = "عنوان متغير"
            with open(cfg_path, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(cfg, ensure_ascii=False))
            row = module.audit_template("nilometer", root=root)
            self.assertTrue(row["issues"], row)


class DocsTest(unittest.TestCase):
    def test_wave_doc(self):
        wave = read("docs/wave-bi.md")
        for name in BG_TEMPLATES:
            self.assertIn(f"`{name}`", wave, name)
        self.assertIn("256", wave)
        self.assertIn("240", wave)
        self.assertIn(HONEST, wave)
        self.assertIn("bi_template_registration_audit", wave)
        self.assertIn("Galaxy A72", wave)


if __name__ == "__main__":
    unittest.main(verbosity=2)
