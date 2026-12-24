#!/usr/bin/env python3
"""اختبارات موجة 40 — قوالب وأمثلة وإكمال الشجرة الكاملة:
- تحويل الـvariant-only الأربعة (browser/media/game/study)
  لشجرة كاملة على القرص (30 ملفاً) بمكونات حقيقية في
  الشاشة الرئيسية وحدود صريحة.
- تعميق القوالب الخفيفة الأربعة (app/expenses/todo/
  calculator) للهيكل القياسي: 3 صفحات وشريط تنقل وحالة
  وخدمة وبطاقة مجال واختبار دخان.
- 4 قوالب شجرة كاملة جديدة (astronomy/kids/volunteering/
  events) مسجلة في السقالة: 36 قالباً كلها على القرص
  وشجرة كاملة وصفر variant-only في الكتالوج.
- فحص دلالي وdoctor وتشغيل منطق ودخان ورئيسية بالمفسر
  للـ12 قالباً، وإنشاء مشروع من كل قالب من الـ36 وفحصه.
- 30 برنامج أمثلة في examples/programs14 بيشتغلوا كلهم
  بالمفسر ونواتج مختارة ثابتة حرفياً (المجموع 224).
- وثيقة الموجة وتوثيق القوالب في AGENTS.md ودليل القوالب
  مع تدقيق توثيق سريع.
شغلها: python3 tests/test_wave40_templates.py"""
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

CONVERTED = ("browser", "media", "game", "study")
DEEPENED = ("app", "expenses", "todo", "calculator")
NEW_TEMPLATES = ("astronomy", "kids", "volunteering", "events")
ALL_WAVE = CONVERTED + DEEPENED + NEW_TEMPLATES
DOMAIN_FILES = {
    "browser": ("src/models/bookmark.sahl", "src/services/browser.sahl",
                "src/components/bookmark_card.sahl"),
    "media": ("src/models/media_item.sahl", "src/services/media.sahl",
              "src/components/media_card.sahl"),
    "game": ("src/models/round.sahl", "src/services/game.sahl",
             "src/components/round_card.sahl"),
    "study": ("src/models/session.sahl", "src/services/study.sahl",
              "src/components/session_card.sahl"),
    "app": ("src/models/item.sahl", "src/services/app.sahl",
            "src/components/item_card.sahl"),
    "expenses": ("src/models/item.sahl", "src/services/expenses.sahl",
                 "src/components/expense_card.sahl"),
    "todo": ("src/models/item.sahl", "src/services/todo.sahl",
             "src/components/task_card.sahl"),
    "calculator": ("src/models/item.sahl",
                   "src/services/calculator.sahl",
                   "src/components/calc_card.sahl"),
    "astronomy": ("src/models/observation.sahl",
                  "src/services/astronomy.sahl",
                  "src/components/observation_card.sahl"),
    "kids": ("src/models/activity.sahl", "src/services/kids.sahl",
             "src/components/activity_card.sahl"),
    "volunteering": ("src/models/opportunity.sahl",
                     "src/services/volunteering.sahl",
                     "src/components/opportunity_card.sahl"),
    "events": ("src/models/event.sahl", "src/services/events.sahl",
               "src/components/event_card.sahl"),
}
HONEST_LIMITS = {
    "browser": "مش متصفح Gecko ولا إضافات فايرفوكس",
    "media": "مش مشغل احترافي ولا معرض صور حقيقي",
    "game": "مش محرك ألعاب ثلاثي ولا فيزياء كاملة",
    "study": "مش بديل مدرس ولا منهج رسمي",
    "astronomy": "مش تقويم فلكي دقيق ولا تلسكوب",
    "kids": "مش بديل طبيب أطفال ولا رقابة أبوية",
    "volunteering": "مش جمعية خيرية ولا تحويل تبرعات حقيقي",
    "events": "مش حجز قاعات ولا دفع حقيقي",
}
# مكونات حقيقية في الشاشة الرئيسية للـvariant-only المحولة
HOME_NEEDLES = {
    "browser": ('متصفح("https://duckduckgo.com")', "تبويب_متخفي",
                "سجل_المتصفح", "افتح_التنزيلات"),
    "media": ("رسم_بياني", "افتح_كاميرا", "اختر_ملف", "افتح_خرائط"),
    "game": ('زر "الهدف"', "مستوى_لعبة", "اعلى_نقاط"),
    "study": ("عنصر_قائمة", "رياضيات — 25 دقيقة", "مراجعة بطاقات"),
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
               SAHL_FILES_DIR=tempfile.mkdtemp(prefix="sahl-w40-"))
    return subprocess.run([sys.executable, os.path.join(ROOT, "sahl.py"),
                           path], capture_output=True, text=True,
                          timeout=30, env=env)


def template_files(name):
    folder = os.path.join(ROOT, "templates", name)
    found = []
    for dirpath, _dirs, filenames in os.walk(folder):
        for fn in filenames:
            rel = os.path.relpath(os.path.join(dirpath, fn), folder)
            if rel.startswith("build" + os.sep) and \
                    rel != os.path.join("build", "README.md"):
                continue  # مخرجات بناء قديمة، مش جزء من القالب
            found.append(rel)
    return folder, sorted(found)


class RegistrationTest(unittest.TestCase):
    def test_thirty_six_registered_with_variants(self):
        self.assertEqual(len(TEMPLATES), 36)
        for name in TEMPLATES:
            self.assertIn(name, _VARIANTS, name)
            self.assertTrue(_VARIANTS[name]["home"].strip(), name)
            self.assertTrue(_VARIANTS[name]["title"], name)
            self.assertTrue(os.path.isdir(
                os.path.join(ROOT, "templates", name)), name)
        for name in NEW_TEMPLATES:
            self.assertIn(name, TEMPLATES)


class WaveTemplatesTest(unittest.TestCase):
    def test_full_tree_domain_files_and_manifest(self):
        for name in ALL_WAVE:
            folder, files = template_files(name)
            # app محتفظ بـexplore/bottom_nav فوق القياسي (32)
            self.assertEqual(len(files), 32 if name == "app" else 30,
                             (name, files))
            for rel in DOMAIN_FILES[name]:
                self.assertIn(rel, files, name)
            for rel in ("src/state.sahl", "src/screens/details.sahl",
                        "src/screens/settings.sahl", "tests/smoke.sahl",
                        "AGENTS.md", "assets/icon.svg"):
                self.assertIn(rel, files, f"{name}: {rel}")
            self.assertFalse([f for f in files
                              if f.endswith((".java", ".kt"))], name)
            manifest = json.load(open(os.path.join(folder, "sahl.json"),
                                      encoding="utf-8"))
            self.assertEqual(manifest["name"], name)
            self.assertEqual(manifest["entry"], "src/main.sahl")
            self.assertEqual(manifest["language"], "sahl")
            self.assertEqual(manifest["direction"], "rtl")
            if name in CONVERTED + NEW_TEMPLATES:
                self.assertEqual(manifest["package"],
                                 f"com.mostafa.{name}", name)
            app_cfg = json.load(open(
                os.path.join(folder, "config", "app.json"),
                encoding="utf-8"))
            self.assertIs(app_cfg["rtl"], True, name)
            self.assertEqual(app_cfg["package"], manifest["package"],
                             name)
            tokens = json.load(open(
                os.path.join(folder, "design", "tokens.json"),
                encoding="utf-8"))
            self.assertEqual(tokens["radiusDp"]["card"], 26, name)
            readme = open(os.path.join(folder, "README.md"),
                          encoding="utf-8").read()
            self.assertIn(f"--template {name}", readme, name)
            if name in HONEST_LIMITS:
                self.assertIn(HONEST_LIMITS[name], readme, name)
            main_src = open(os.path.join(folder, "src", "main.sahl"),
                            encoding="utf-8").read()
            self.assertIsNone(EMOJI.search(main_src), name)
            self.assertIn("شريط_تنقل", main_src, name)
            self.assertEqual(
                len(re.findall(r'(?m)^\s+صفحة\s+"', main_src)), 3, name)
            imports = re.findall(r'استورد\s+"([^"]+)"', main_src)
            self.assertGreaterEqual(len(imports), 8, name)
            for imp in imports:
                self.assertTrue(os.path.isfile(
                    os.path.join(folder, "src", imp)),
                    f"{name}: استيراد مفقود {imp}")
            if name in HOME_NEEDLES:
                home_src = open(os.path.join(
                    folder, "src", "screens", "home.sahl"),
                    encoding="utf-8").read()
                for needle in HOME_NEEDLES[name]:
                    self.assertIn(needle, home_src, f"{name}: {needle}")

    def test_check_doctor_and_run(self):
        for name in ALL_WAVE:
            folder = os.path.join(ROOT, "templates", name)
            self.assertEqual(check_target(folder)[2], [], name)
            errors, _warnings, stats = doctor(folder)
            self.assertEqual(errors, [], name)
            self.assertEqual(stats["pages"], 3, name)
            self.assertGreaterEqual(stats["sahl_files"], 13, name)
            manifest = json.load(open(os.path.join(folder, "sahl.json"),
                                      encoding="utf-8"))
            main_run = run_sahl(os.path.join(folder, "src", "main.sahl"))
            self.assertEqual(main_run.returncode, 0,
                             name + main_run.stderr)
            self.assertIn(manifest["nameAr"], main_run.stdout, name)
            self.assertIn("[شريط تنقل:", main_run.stdout, name)
            logic = run_sahl(os.path.join(folder, "tests",
                                          "test_main.sahl"))
            self.assertEqual(logic.returncode, 0, name + logic.stderr)
            self.assertEqual(logic.stdout.strip(),
                             f"نجحت اختبارات قالب {name}", name)
            smoke = run_sahl(os.path.join(folder, "tests", "smoke.sahl"))
            self.assertEqual(smoke.returncode, 0, name + smoke.stderr)
            self.assertTrue(smoke.stdout.strip(), name)

    def test_create_project_from_wave_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ALL_WAVE:
                dest = create_project(f"my-{name}", template=name,
                                      parent=tmp)
                for rel in DOMAIN_FILES[name]:
                    self.assertTrue(os.path.isfile(
                        os.path.join(dest, rel)), f"{name}: {rel}")
                self.assertEqual(check_target(dest)[2], [], name)
                self.assertEqual(doctor(dest)[0], [], name)
                smoke = run_sahl(os.path.join(dest, "tests",
                                              "smoke.sahl"))
                self.assertEqual(smoke.returncode, 0,
                                 name + smoke.stderr)
                self.assertTrue(smoke.stdout.strip(), name)


class CoverageAuditTest(unittest.TestCase):
    def test_template_catalog_all_full_tree(self):
        catalog = load_tool("template_catalog").build_catalog()
        self.assertEqual(catalog["registered"], 36)
        self.assertEqual(catalog["on_disk"], 36)
        self.assertEqual(catalog["full_tree"], 36)
        self.assertEqual(catalog["variant_only"], [])
        self.assertEqual(catalog["unregistered_dirs"], [])
        self.assertEqual(catalog["problems"], [])
        by_name = {e["name"]: e for e in catalog["templates"]}
        for name in TEMPLATES:
            self.assertTrue(by_name[name]["full_tree"], name)
            self.assertEqual(by_name[name]["missing_standard"], [], name)
            self.assertEqual(len(by_name[name]["pages"]), 3, name)


class Programs14Test(unittest.TestCase):
    def test_thirty_programs_all_run(self):
        runner = load_tool("example_runner")
        report = runner.run_examples(only="programs14")
        self.assertEqual(report["total"], 30)
        self.assertEqual(report["failed"], [], report["results"])
        self.assertEqual(report["passed"], 30)

    def test_spot_outputs_exact(self):
        runner = load_tool("example_runner")
        expected = {
            "examples/programs14/01-browser-tabs-memory.sahl":
                "12 تبويب في 80 ميجا: 960 ميجا",
            "examples/programs14/05-moon-phase-light.sahl":
                "قمر عمره 7 أيام: إضاءة 50%",
            "examples/programs14/08-event-guest-cost.sahl":
                "50 ضيف في 200 جنيه: 10000 جنيه",
            "examples/programs14/13-telescope-magnification.sahl":
                "تلسكوب 900مم وعدسة 25مم: تكبير 36 مرة",
            "examples/programs14/17-browser-bookmark-folders.sahl":
                "47 علامة في مجلدات 10: 5 مجلدات",
            "examples/programs14/20-study-grade-needed.sahl":
                "متوسط 85 في 5 مواد ومجموعك 340: محتاج 85 في الأخيرة",
            "examples/programs14/24-event-seating-tables.sahl":
                "85 ضيف وطاولات 10: 9 طاولات",
            "examples/programs14/30-event-budget-split.sahl":
                "ميزانية 20000 على 5 بنود: 4000 جنيه للبند",
        }
        for path, first_line in expected.items():
            result = runner.run_one(path)
            self.assertTrue(result["ok"], path)
            self.assertEqual(result["first_line"], first_line, path)

    def test_programs14_readme_titles_and_total(self):
        folder = os.path.join(ROOT, "examples", "programs14")
        self.assertTrue(os.path.isfile(os.path.join(folder,
                                                    "README.md")))
        files = sorted(f for f in os.listdir(folder)
                       if f.endswith(".sahl"))
        self.assertEqual(len(files), 30)
        for fn in files:
            text = open(os.path.join(folder, fn),
                        encoding="utf-8").read()
            self.assertTrue(text.startswith("# "), fn)
            self.assertIn("دالة ", text, fn)
        total = 0
        examples = os.path.join(ROOT, "examples")
        for entry in sorted(os.listdir(examples)):
            if entry == "programs" or re.fullmatch(r"programs\d+",
                                                   entry):
                total += len([f for f in os.listdir(
                    os.path.join(examples, entry))
                    if f.endswith(".sahl")])
        self.assertEqual(total, 224)


class DocsTest(unittest.TestCase):
    def test_wave_doc_and_templates_documented(self):
        wave_doc = open(os.path.join(ROOT, "docs",
                                     "wave40-templates.md"),
                        encoding="utf-8").read()
        for needle in ("browser", "media", "game", "study",
                       "astronomy", "kids", "volunteering", "events",
                       "programs14", "variant-only", "224",
                       "مش بديل طبيب أطفال", "36 مسجلاً"):
            self.assertIn(needle, wave_doc, needle)
        agents = open(os.path.join(ROOT, "AGENTS.md"),
                      encoding="utf-8").read()
        guide = open(os.path.join(
            ROOT, "docs", "templates-examples-wave24.md"),
            encoding="utf-8").read()
        for name in TEMPLATES:
            self.assertIn(f"`{name}`", agents, name)
            self.assertIn(f"`{name}`", guide, name)
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools",
                                          "docs_audit.py"),
             "--quick"], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
