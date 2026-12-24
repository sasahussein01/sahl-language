#!/usr/bin/env python3
"""اختبارات موجة 36 — قوالب مشاريع حقيقية على القرص: 12 قالب
(chat/store/bank/maps/music/notes/fitness/education/restaurant/
travel/weather/tasks) كل واحد شجرة كاملة sahl.json + src
(screens/components/services/models/themes/state) + assets
(images/icons/fonts/lottie) + design/config/docs/tests/build،
سهل بس وتصميم هادي. تحقق: هيكل وdoctor وفحص دلالي وتشغيل
بالمفسر واختبارات منطق ودخان لكل قالب، إنشاء من السقالة
(create_project) لكل قالب، وبناء APK حقيقي لعدة قوالب.
شغلها: python3 tests/test_wave36_templates.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.project import build_apk, check_target, doctor  # noqa: E402
from sahl_lang.scaffolder import TEMPLATES, _VARIANTS, create_project  # noqa: E402

WAVE36 = ("chat", "store", "bank", "maps", "music", "notes", "fitness",
          "education", "restaurant", "travel", "weather", "tasks")

# نموذج وخدمة ومكون المجال لكل قالب (ملفات حقيقية مش نسخ عامة)
DOMAIN_FILES = {
    "chat": ("src/models/message.sahl", "src/services/replies.sahl",
             "src/components/chat_card.sahl"),
    "store": ("src/models/product.sahl", "src/services/cart.sahl",
              "src/components/product_card.sahl"),
    "bank": ("src/models/account.sahl", "src/services/banking.sahl",
             "src/components/account_card.sahl"),
    "maps": ("src/models/place.sahl", "src/services/places.sahl",
             "src/components/place_card.sahl"),
    "music": ("src/models/track.sahl", "src/services/playlist.sahl",
              "src/components/track_card.sahl"),
    "notes": ("src/models/note.sahl", "src/services/notes.sahl",
              "src/components/note_card.sahl"),
    "fitness": ("src/models/workout.sahl", "src/services/activity.sahl",
                "src/components/workout_card.sahl"),
    "education": ("src/models/lesson.sahl", "src/services/learning.sahl",
                  "src/components/lesson_card.sahl"),
    "restaurant": ("src/models/dish.sahl", "src/services/orders.sahl",
                   "src/components/dish_card.sahl"),
    "travel": ("src/models/trip.sahl", "src/services/trips.sahl",
               "src/components/trip_card.sahl"),
    "weather": ("src/models/city.sahl", "src/services/weather.sahl",
                "src/components/city_card.sahl"),
    "tasks": ("src/models/task.sahl", "src/services/tasks.sahl",
              "src/components/task_card.sahl"),
}

REQUIRED_TREE = [
    "sahl.json", "README.md", "AGENTS.md",
    "config/app.json", "config/README.md",
    "design/tokens.json", "design/colors.md",
    "docs/README.md", "docs/architecture.md",
    "build/README.md",
    "assets/README.md", "assets/icon.svg",
    "assets/images/README.md", "assets/icons/README.md",
    "assets/fonts/README.md", "assets/lottie/README.md",
    "src/main.sahl", "src/state.sahl",
    "src/screens/home.sahl", "src/screens/details.sahl",
    "src/screens/settings.sahl",
    "src/components/header.sahl",
    "src/services/storage.sahl",
    "src/themes/theme.sahl",
    "tests/test_main.sahl", "tests/smoke.sahl", "tests/README.md",
]

# حدود صريحة جوه كل قالب، مش ادعاء منتج كامل
HONEST_LIMITS = {
    "chat": "مش مراسلة حقيقية",
    "store": "الدفع مش مربوط بأي بوابة",
    "bank": "مش بنك حقيقي",
    "maps": "مش مسافة طريق ولا ملاحة",
    "music": "مش مشغل صوت فعلي",
    "notes": "مش مزامنة سحابية",
    "fitness": "مش تتبع صحي طبي",
    "education": "مش منهج معتمد",
    "restaurant": "مش بيوصلوا لمطبخ حقيقي",
    "travel": "مفيش حجز فعلي",
    "weather": "عينة عرض",
    "tasks": "مش قاعدة بيانات مهام كاملة",
}

EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def run_sahl(path):
    env = dict(os.environ, SAHL_FILES_DIR="/tmp/sahl-wave36-test")
    return subprocess.run(
        [sys.executable, os.path.join(ROOT, "sahl.py"), path],
        capture_output=True, text=True, timeout=60, env=env)


class RegistryTest(unittest.TestCase):
    def test_wave36_templates_registered(self):
        self.assertEqual(len(TEMPLATES), 58)  # +health/recipes/inventory/journal +clinic/library/car/focus (موجة 38) +garden/pets/photography/home (موجة 39) +astronomy/kids/volunteering/events (موجة 40)
        for name in WAVE36:
            self.assertIn(name, TEMPLATES)
            self.assertIn(name, _VARIANTS)
            self.assertTrue(
                os.path.isdir(os.path.join(ROOT, "templates", name)),
                name)


class TemplateTreesTest(unittest.TestCase):
    def test_complete_trees_and_manifests(self):
        for name in WAVE36:
            base = os.path.join(ROOT, "templates", name)
            required = REQUIRED_TREE + list(DOMAIN_FILES[name])
            missing = [r for r in required
                       if not os.path.isfile(os.path.join(base, r))]
            self.assertEqual(missing, [], name)
            total = sum(len(files) for _d, _dirs, files in os.walk(base)
                        if "build" not in _d or _d == base)
            self.assertGreaterEqual(total, 28, name)

            manifest = json.loads(read("templates", name, "sahl.json"))
            self.assertEqual(manifest["name"], name)
            self.assertEqual(manifest["entry"], "src/main.sahl")
            self.assertEqual(manifest["language"], "sahl")
            self.assertEqual(manifest["direction"], "rtl")
            self.assertTrue(manifest["nameAr"])
            self.assertTrue(manifest["description"])

            app_cfg = json.loads(
                read("templates", name, "config", "app.json"))
            self.assertIs(app_cfg["rtl"], True)
            self.assertEqual(app_cfg["package"], manifest["package"])

            tokens = json.loads(
                read("templates", name, "design", "tokens.json"))
            self.assertEqual(tokens["radiusDp"]["card"], 26)
            self.assertTrue(tokens["color"]["accent"].startswith("#"))

            readme = read("templates", name, "README.md")
            self.assertIn(HONEST_LIMITS[name], readme, name)
            self.assertIn(f"--template {name}", readme, name)

    def test_sahl_only_single_app_no_emoji_all_parse(self):
        for name in WAVE36:
            base = os.path.join(ROOT, "templates", name)
            for dirpath, dirs, files in os.walk(base):
                dirs[:] = [d for d in dirs
                           if d not in ("build", "__pycache__")]
                for fn in files:
                    self.assertFalse(
                        fn.endswith((".java", ".kt")),
                        f"{name}: {fn} مكتوب يدوياً")
                    if not fn.endswith(".sahl"):
                        continue
                    path = os.path.join(dirpath, fn)
                    with open(path, encoding="utf-8") as fh:
                        src = fh.read()
                    Parser(tokenize(src)).parse()  # يرمي لو مش بيتحلل
                    self.assertIsNone(EMOJI.search(src),
                                      f"{name}/{fn}: إيموجي في الواجهة")
                    is_main = path.endswith(
                        os.path.join("src", "main.sahl"))
                    apps = len(re.findall(r'(?m)^تطبيق\s+"', src))
                    self.assertEqual(apps, 1 if is_main else 0,
                                     f"{name}/{fn}")
            main_src = read("templates", name, "src", "main.sahl")
            imports = re.findall(r'استورد\s+"([^"]+)"', main_src)
            self.assertGreaterEqual(len(imports), 8, name)
            for imp in imports:
                self.assertTrue(
                    os.path.isfile(os.path.join(base, "src", imp)),
                    f"{name}: استيراد مفقود {imp}")
            self.assertIn("شريط_تنقل", main_src, name)
            self.assertEqual(
                len(re.findall(r'(?m)^\s+صفحة\s+"', main_src)), 3, name)

    def test_doctor_and_semantic_check_clean(self):
        for name in WAVE36:
            base = os.path.join(ROOT, "templates", name)
            problems, _warnings, stats = doctor(base)
            self.assertEqual(problems, [], name)
            self.assertGreaterEqual(stats["sahl_files"], 12, name)
            self.assertEqual(stats["pages"], 3, name)
            _target, _program, errors = check_target(base)
            self.assertEqual(errors, [], name)

    def test_run_main_logic_tests_and_smoke(self):
        for name in WAVE36:
            base = os.path.join(ROOT, "templates", name)
            manifest = json.loads(read("templates", name, "sahl.json"))
            main_run = run_sahl(os.path.join(base, "src", "main.sahl"))
            self.assertEqual(main_run.returncode, 0,
                             name + main_run.stderr)
            self.assertIn(manifest["nameAr"], main_run.stdout, name)
            self.assertIn("[شريط تنقل:", main_run.stdout, name)

            logic = run_sahl(os.path.join(base, "tests", "test_main.sahl"))
            self.assertEqual(logic.returncode, 0, name + logic.stderr)
            self.assertEqual(logic.stdout.strip(),
                             f"نجحت اختبارات قالب {name}", name)

            smoke = run_sahl(os.path.join(base, "tests", "smoke.sahl"))
            self.assertEqual(smoke.returncode, 0, name + smoke.stderr)
            self.assertTrue(smoke.stdout.strip(), name)


class ScaffoldTest(unittest.TestCase):
    def test_every_wave36_template_scaffolds_clean(self):
        for name in WAVE36:
            with tempfile.TemporaryDirectory() as tmp:
                dest = create_project("proj-" + name, template=name,
                                      parent=tmp)
                problems, _warnings, _stats = doctor(dest)
                self.assertEqual(problems, [], name)
                _target, _program, errors = check_target(dest)
                self.assertEqual(errors, [], name)
                # ملفات المجال من قالب القرص وصلت للمشروع الجديد
                for rel in DOMAIN_FILES[name] + ("src/screens/details.sahl",
                                                 "src/state.sahl"):
                    self.assertTrue(os.path.isfile(os.path.join(dest, rel)),
                                    f"{name}: {rel}")
                smoke = run_sahl(os.path.join(dest, "tests", "smoke.sahl"))
                self.assertEqual(smoke.returncode, 0, name + smoke.stderr)
                self.assertEqual(smoke.stdout.strip(), "مصروف: 50", name)


class BuildTest(unittest.TestCase):
    def test_build_apk_for_several_templates(self):
        # بناء حقيقي لثلاثة قوالب مختلفة المجال (نسخة مؤقتة عشان
        # مخرجات البناء ما تلوثش مجلد القالب نفسه)
        for name in ("chat", "bank", "travel"):
            with tempfile.TemporaryDirectory() as tmp:
                dest = os.path.join(tmp, name)
                shutil.copytree(os.path.join(ROOT, "templates", name),
                                dest)
                apk = os.path.join(tmp, name + ".apk")
                out_apk, size, _app_name = build_apk(dest, apk)
                self.assertTrue(os.path.isfile(out_apk), name)
                self.assertGreater(size, 100_000, name)
                with zipfile.ZipFile(out_apk) as zf:
                    names = zf.namelist()
                self.assertTrue(
                    any(n.endswith(".dex") for n in names), name)
                self.assertIn("AndroidManifest.xml", names, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
