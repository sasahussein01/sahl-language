#!/usr/bin/env python3
"""اختبارات موجة 36 — تطبيق الإثبات الضخم «ميجا سويت»
(examples/mega-suite): شجرة كاملة بسهل بس، سبع شاشات (رئيسية/
مالية/صحة/تعلم/سفر/وسائط وويب/إعدادات)، منطق نقي متحقق
بالمفسر، مكونات غنية موجودة أصلاً مستخدمة فعلاً، أصول حقيقية
(صور/خطوط/أيقونات/Lottie)، وفحص دلالي واختبارات المشروع.
أوفلاين، من غير بناء APK.
شغلها: python3 tests/test_wave36_mega.py"""
import glob
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "examples", "mega-suite")
sys.path.insert(0, ROOT)

SCREENS = ["home", "finance", "health", "learning", "travel",
           "media", "settings"]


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


class MegaTreeTest(unittest.TestCase):
    def test_complete_multi_file_tree(self):
        for rel in ["sahl.json", "README.md", "AGENTS.md",
                    "src/main.sahl", "src/state.sahl",
                    "src/themes/theme.sahl", "src/models/item.sahl",
                    "src/services/logic.sahl",
                    "src/services/catalog.sahl",
                    "src/components/cards.sahl",
                    "src/components/hero.sahl",
                    "tests/test_mega.sahl", "tests/README.md",
                    "assets/fonts/plex.ttf",
                    "assets/fonts/plex-semibold.ttf",
                    "assets/fonts/OFL.txt",
                    "assets/images/hero.jpg",
                    "assets/images/profile-cover.jpg",
                    "assets/icons/app-icon.png",
                    "assets/lottie/success.json",
                    "config/app.json", "design/tokens.json",
                    "docs/README.md", "docs/ASSETS.md"]:
            self.assertTrue(os.path.isfile(os.path.join(APP, rel)), rel)
        for screen in SCREENS:
            self.assertTrue(os.path.isfile(
                os.path.join(APP, "src", "screens", screen + ".sahl")),
                screen)
        self.assertGreaterEqual(len(all_sahl()), 15)
        images = glob.glob(os.path.join(APP, "assets", "images", "*.jpg"))
        icons = glob.glob(os.path.join(APP, "assets", "icons", "*.png"))
        self.assertGreaterEqual(len(images), 8)
        self.assertGreaterEqual(len(icons), 7)
        for path in images + icons:
            self.assertGreater(os.path.getsize(path), 1000, path)

    def test_sahl_only_no_java_kotlin_in_src(self):
        bad = glob.glob(os.path.join(APP, "src", "**", "*.java"),
                        recursive=True) + glob.glob(
            os.path.join(APP, "src", "**", "*.kt"), recursive=True)
        self.assertEqual(bad, [])
        joined = "\n".join(all_sahl().values())
        self.assertNotIn("import java", joined)

    def test_single_app_block_seven_pages_five_nav(self):
        main = read("src", "main.sahl")
        self.assertEqual(main.count('تطبيق "ميجا سويت"'), 1)
        for page in ["الرئيسية", "مالي", "صحتي", "تعلمي", "سفري",
                     "الوسائط", "الإعدادات"]:
            self.assertIn('صفحة "%s"' % page, main, page)
        for page in ["الرئيسية", "مالي", "صحتي", "تعلمي", "الإعدادات"]:
            self.assertIn('عنصر_تنقل "%s"' % page, main, page)
        # السفر والوسائط بيتوصلوا من قائمة أقسام الرئيسية
        home = read("src", "screens", "home.sahl")
        self.assertIn('تنقل "سفري"', home)
        self.assertIn('تنقل "الوسائط"', home)

    def test_sahl_json_features(self):
        cfg = json.loads(read("sahl.json"))
        self.assertEqual(cfg["package"], "com.mostafa.sahlmega")
        self.assertEqual(cfg["theme"], "calm-light")
        self.assertEqual(cfg["رابط_عميق"]["مخطط"], "sahl36")
        self.assertEqual(set(cfg["locales"]), {"ar", "en"})
        self.assertTrue(cfg["adaptive"]["tablet"])
        self.assertEqual(set(cfg["permissions"]),
                         {"اهتزاز", "انترنت", "اشعارات"})

    def test_rich_existing_components_actually_used(self):
        joined = "\n".join(all_sahl().values())
        for token in ["حزمة_خط", "سمة_مخصصة", "توكن_تصميم",
                      "زجاج_سائل", "مواصفة_زجاج", "زر_زجاجي",
                      "متدرجة", "خلفية_متدرجة", "شعار_متدرج",
                      "بطاقة_إحصائية", "حلقة_تقدم", "رسم_بياني",
                      "خط_زمني", "قائمة_غنية", "حقل_موسوم",
                      "قائمة_منسدلة", "عداد_كمية", "منزلق",
                      "رقائق_اختيار", "مربع_اختيار", "تقييم_نجوم",
                      "مؤشر_خطوات", "تقدم_مقسم", "اختيار_مقسم",
                      "قابل_للطي", "بطاقة_ويب", "متصفح(",
                      "افتح_في_المتصفح", "تبويب_جديد", "هل_متصل",
                      "متحرك", "ايقونة_ملف", "صورة(",
                      "مجموعة_اعدادات", "صف_مفتاح", "بروفايل",
                      "تفاعلي", "عداد_حالة", "منطقة_تفاعلية",
                      "تنسيق_عملة", "ترجمة", "بدل_السمة",
                      "تخطيط_متكيف", "نسبة_تباين", "شارك", "انسخ",
                      "احفظ", "اقرا"]:
            self.assertIn(token, joined, token)

    def test_calm_custom_design_no_emoji(self):
        theme = read("src", "themes", "theme.sahl")
        self.assertIn("#24584F", theme)
        self.assertIn("حزمة_خط", theme)
        joined = "\n".join(all_sahl().values())
        for ch in joined:
            self.assertFalse(0x1F300 <= ord(ch) <= 0x1FAFF,
                             "emoji in UI: %r" % ch)


class MegaLogicTest(unittest.TestCase):
    def run_logic(self, code):
        from sahl_lang.interpreter import Interpreter
        import io
        out = io.StringIO()
        src = read("src", "services", "logic.sahl") + "\n" + code
        Interpreter(out=out).run(src)
        return out.getvalue().strip().splitlines()

    def test_logic_values(self):
        lines = self.run_logic(
            "اطبع نسبة_ميجا(3, 4)\n"
            "اطبع مجموع_ميجا([40, 60, 140])\n"
            "اطبع متوسط_ميجا([10, 20, 30])\n"
            "اطبع نسبة_ادخار_ميجا(1000, 700)\n"
            "اطبع تصنيف_ميزانية_ميجا(1000, 700)\n"
            "اطبع تصنيف_صحة_ميجا(22)\n"
            "اطبع هدف_مية_ميجا(70)\n"
            "اطبع نقاط_أسبوع_ميجا(3, 45, 2)\n"
            "اطبع تقدير_رحلة_ميجا(3, 800, 1200)\n"
            "اطبع طول(ابحث_ميجا(أسماء_وجهات_ميجا(), \"بحيرة\"))")
        self.assertEqual(lines, ["75", "240", "20", "30",
                                 "ادخار ممتاز", "في النطاق الطبيعي",
                                 "2450", "49", "3600", "1"])

    def test_project_check_and_tests_pass(self):
        for args in (["check"], ["test"]):
            proc = subprocess.run(
                [sys.executable, os.path.join(ROOT, "sahlc.py")] + args
                + [APP], capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 0,
                             proc.stdout + proc.stderr)

    def test_interpreter_run_renders_all_screens(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sahlc.py"), "run", APP],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        for marker in ["أهلاً مصطفى", "[صفحة: مالي]", "[صفحة: صحتي]",
                       "[صفحة: تعلمي]", "[صفحة: سفري]",
                       "[صفحة: الوسائط]", "[صفحة: الإعدادات]"]:
            self.assertIn(marker, proc.stdout, marker)


if __name__ == "__main__":
    unittest.main(verbosity=2)
