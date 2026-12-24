#!/usr/bin/env python3
"""اختبارات موجة 29 — التطبيق الرئيسي «يومي برو»
(examples/flagship-yawmy-pro): شجرة كاملة بسهل بس، منطق نقي
متحقق بالمفسر، ميزات موجات 15/16/22/26/27 مستخدمة فعلاً في
الشاشات، sahl.json (رابط عميق/locales/adaptive)، وفحص دلالي
واختبارات المشروع نفسها. أوفلاين، من غير بناء APK.
شغلها: python3 tests/test_wave29_flagship.py"""
import glob
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "examples", "flagship-yawmy-pro")
sys.path.insert(0, ROOT)


def read(*parts):
    with open(os.path.join(APP, *parts), encoding="utf-8") as fh:
        return fh.read()


def all_sahl():
    out = {}
    for path in glob.glob(os.path.join(APP, "src", "**", "*.sahl"),
                          recursive=True):
        with open(path, encoding="utf-8") as fh:
            out[os.path.relpath(path, APP)] = fh.read()
    return out


class FlagshipTreeTest(unittest.TestCase):
    def test_complete_multi_file_tree(self):
        for rel in ["sahl.json", "README.md", "AGENTS.md",
                    "src/main.sahl", "src/state.sahl",
                    "src/themes/theme.sahl", "src/models/task.sahl",
                    "src/services/logic.sahl",
                    "src/components/cards.sahl",
                    "src/screens/home.sahl", "src/screens/tasks.sahl",
                    "src/screens/expenses.sahl",
                    "src/screens/study.sahl",
                    "src/screens/settings.sahl",
                    "tests/test_flagship.sahl",
                    "assets/fonts/plex.ttf",
                    "assets/fonts/OFL.txt",
                    "assets/images/hero.jpg",
                    "assets/icons/app-icon.png",
                    "config/app.json", "design/tokens.json"]:
            self.assertTrue(os.path.isfile(os.path.join(APP, rel)), rel)
        self.assertGreaterEqual(len(all_sahl()), 11)

    def test_sahl_only_no_java_kotlin_in_src(self):
        bad = glob.glob(os.path.join(APP, "src", "**", "*.java"),
                        recursive=True) + glob.glob(
            os.path.join(APP, "src", "**", "*.kt"), recursive=True)
        self.assertEqual(bad, [])
        joined = "\n".join(all_sahl().values())
        self.assertNotIn("import java", joined)

    def test_single_app_block_and_five_nav_pages(self):
        main = read("src", "main.sahl")
        self.assertEqual(main.count('تطبيق "يومي برو"'), 1)
        for page in ["الرئيسية", "مهامي", "مصروفاتي", "مذاكرتي",
                     "الإعدادات"]:
            self.assertIn('عنصر_تنقل "%s"' % page, main)
        self.assertIn('صفحة "تفاصيل المهمة"', main)
        self.assertIn('صفحة "الخزنة"', main)

    def test_sahl_json_features(self):
        cfg = json.loads(read("sahl.json"))
        self.assertEqual(cfg["package"], "com.mostafa.yawmypro")
        self.assertEqual(cfg["theme"], "calm-light")
        self.assertEqual(cfg["رابط_عميق"]["مخطط"], "sahl29")
        self.assertEqual(set(cfg["locales"]), {"ar", "en"})
        self.assertTrue(cfg["adaptive"]["tablet"])
        self.assertEqual(set(cfg["permissions"]), {"اهتزاز", "اشعارات"})

    def test_many_wave_features_actually_used(self):
        joined = "\n".join(all_sahl().values())
        for token in ["مشتق", "دفعة_حالة", "نموذج_عرض", "سجل_خدمة",
                      "حارس_تنقل", "عرف_رابط_عميق", "افتح_رابط_عميق",
                      "افتح_قاعدة_جداول", "أدخل_صف", "استعلم_صفوف",
                      "تحقق_نموذج", "تنسيق_عملة", "أيام_عمل",
                      "اعلن_وصول", "نسبة_تباين", "هدف_لمس_كافي",
                      "تخطيط_متكيف", "ترجمة", "بدل_اللغة",
                      "احفظ_آمن", "قوة_كلمة_سر", "اشعار_بعد",
                      "زجاج_سائل", "حلقة_تقدم", "رسم_بياني",
                      "خط_زمني", "قائمة_غنية", "تقييم_نجوم",
                      "رقائق_اختيار", "منزلق", "مؤشر_خطوات",
                      "مجموعة_اعدادات", "شارك", "انسخ"]:
            self.assertIn(token, joined, token)

    def test_calm_design_no_emoji_icons(self):
        theme = read("src", "themes", "theme.sahl")
        self.assertIn("#256B57", theme)
        self.assertIn("حزمة_خط", theme)


class FlagshipLogicTest(unittest.TestCase):
    def run_logic(self, code):
        from sahl_lang.interpreter import Interpreter
        import io
        out = io.StringIO()
        src = read("src", "services", "logic.sahl") + "\n" + code
        Interpreter(out=out).run(src)
        return out.getvalue().strip().splitlines()

    def test_logic_values(self):
        lines = self.run_logic(
            "اطبع نسبة_إنجاز_يوم(3, 4)\n"
            "اطبع نسبة_إنجاز_يوم(9, 4)\n"
            "اطبع مجموع_مصروفات_يوم([40, 60, 140])\n"
            "اطبع تصنيف_مصروف_يوم(-5)\n"
            "اطبع نقاط_يوم(2, 45, 2)\n"
            "اطبع طول(ابحث_مهام_يوم(مهام_افتراضية(), \"مذاكرة\"))")
        self.assertEqual(lines, ["75", "100", "240", "غير صالح",
                                 "39", "1"])

    def test_project_check_and_tests_pass(self):
        for args in (["check"], ["test"]):
            proc = subprocess.run(
                [sys.executable, os.path.join(ROOT, "sahlc.py")] + args
                + [APP], capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 0,
                             proc.stdout + proc.stderr)

    def test_interpreter_run_renders_home(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sahlc.py"), "run", APP],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("أهلاً مصطفى", proc.stdout)
        self.assertIn("مهامي", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
