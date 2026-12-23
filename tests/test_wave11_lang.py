"""اختبارات موجة 1.1: شبكة/مطلق بكتل أبناء، جمع i18n (CLDR
عربي/إنجليزي + موارد <plurals>)، ثلاثي برمجي (مكعب/منشور/لمس)،
فيزياء (جاذبية/سرعة/تصادم)، وتوكنات تصميم مصقولة.
الدلالات واحدة في المفسر والـAPK؛ بناء APK للمعرض بيتحقق من
الموارد بـaapt2 لو سلسلة الأدوات موجودة."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.i18n import (generate_i18n_java, locale_resource_files,
                            parse_locales_config, resource_name, translate)
from sahl_lang.interpreter import Interpreter
from sahl_lang.parser import Parser
from sahl_lang.lexer import tokenize
from sahl_lang.project import build_apk, doctor, find_toolchain
from sahl_lang.wave11_lang import (DESIGN_TOKENS, bodies_collide,
                                   faces_3d, make_body, plural_category,
                                   resolve_collision, step_body)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOWCASE = os.path.join(ROOT, "examples", "wave11-showcase")

PLURALS_RAW = {
    "default_locale": "ar",
    "locales": {"ar": {"عنوان": "تطبيقي"}, "en": {"عنوان": "My App"}},
    "plurals": {
        "ar": {"عناصر": {"zero": "لا عناصر", "one": "عنصر واحد",
                         "two": "عنصران", "few": "{عدد} عناصر",
                         "many": "{عدد} عنصرًا", "other": "{عدد} عنصر"}},
        "en": {"عناصر": {"one": "{عدد} item", "other": "{عدد} items"}},
    },
}


def run(code, i18n_config=None):
    out = io.StringIO()
    interp = Interpreter(out=out)
    if i18n_config is not None:
        # الدوال المدمجة شايلة نفس قاموس الحالة بالإشارة
        interp._i18n["config"] = i18n_config
        interp._i18n["current"] = i18n_config["default"]
    interp.run(code)
    return out.getvalue()


def runtime_src(name):
    with open(os.path.join(ROOT, "runtime", "com", "sahl", "runtime", name),
              encoding="utf-8") as f:
        return f.read()


class GridAbsoluteBlockTest(unittest.TestCase):
    def test_parse_forms(self):
        cases = [
            ('شبكة { عنوان "أ" }', ("grid", None, None)),
            ('شبكة 2 { عنوان "أ" }', ("grid", 2, None)),
            ('شبكة 3, 16 { عنوان "أ" }', ("grid", 3, 16)),
            ('شبكة(2) { عنوان "أ" }', ("grid", 2, None)),
            ('grid 4 { عنوان "أ" }', ("grid", 4, None)),
            ('مطلق { عنوان "أ" }', ("absolute", None, None)),
            ('مطلق 260 { عنوان "أ" }', ("absolute", 260, None)),
            ('absolute(300) { عنوان "أ" }', ("absolute", 300, None)),
        ]
        for src, (kind, arg, gap) in cases:
            stmt = Parser(tokenize(src)).parse()[0]
            self.assertEqual(stmt[0], kind, src)
            self.assertEqual(stmt[1][1] if stmt[1] else None, arg, src)
            self.assertEqual(stmt[2][1] if stmt[2] else None, gap, src)
            self.assertEqual(len(stmt[3]), 1, src)

    def test_old_function_forms_still_parse_as_calls(self):
        for src in ("متغير ش = شبكة(2)", "متغير م = مطلق(220)",
                    "متغير ق = مطلق(-5)"):
            stmt = Parser(tokenize(src)).parse()[0]
            self.assertEqual(stmt[0], "let", src)

    def test_interpreter_executes_children(self):
        out = run('تطبيق "x" { شبكة 2 { بطاقة { عنوان "أ" } '
                  'بطاقة { عنوان "ب" } } مطلق 260 { عنوان "حر" } }')
        self.assertIn("[شبكة: 2]", out)
        self.assertIn("[مطلق: 260]", out)
        for text in ("أ", "ب", "حر"):
            self.assertIn(text, out)

    def test_codegen_grid_absolute(self):
        java, _, _ = transpile(
            'تطبيق "x" { شبكة 2 { بطاقة { عنوان "أ" } } '
            'مطلق 260 { متغير ش = شكل("دائرة", 64, "#256B57") '
            'وضع_مطلق(ش, 24, 24, 64, 64) } }')
        self.assertIn("SahlDesign.gridBlock(root, 2L, null)", java)
        self.assertIn("SahlDesign.finishGrid(grid", java)
        self.assertIn("android.widget.GridLayout", java)
        self.assertIn("SahlDesign.absoluteBlock(root, 260L)", java)
        self.assertIn("SahlDesign.finishAbsolute(absolute", java)
        self.assertIn("SahlDesign.placeAbsolute(", java)

    def test_semantic_bounds(self):
        for bad in ('شبكة 9 { عنوان "أ" }', 'شبكة 0 { عنوان "أ" }',
                    'مطلق 10 { عنوان "أ" }', 'مطلق 9000 { عنوان "أ" }'):
            with self.assertRaises(SahlError, msg=bad):
                transpile('تطبيق "x" { ' + bad + " }")

    def test_runtime_grid_polish(self):
        design = runtime_src("SahlDesign.java")
        self.assertIn("finishGrid", design)
        self.assertIn("GridLayout.spec(i % cols, 1f)", design)
        self.assertIn("finishAbsolute", design)
        ui = runtime_src("SahlUI.java")
        self.assertIn("ArrayDeque<ViewGroup> CONTAINER_STACK", ui)


class PluralRulesTest(unittest.TestCase):
    def test_arabic_cldr(self):
        expected = {0: "zero", 1: "one", 2: "two", 3: "few", 10: "few",
                    11: "many", 99: "many", 100: "other", 101: "other",
                    102: "other", 103: "few", 110: "few", 111: "many",
                    200: "other", 1000: "other", 1003: "few"}
        for n, cat in expected.items():
            self.assertEqual(plural_category("ar", n), cat, n)
            self.assertEqual(plural_category("ar-EG", n), cat, n)
        self.assertEqual(plural_category("ar", 3.5), "other")
        self.assertEqual(plural_category("ar", -5), "few")

    def test_english_cldr(self):
        self.assertEqual(plural_category("en", 1), "one")
        for n in (0, 2, 5, 1.5):
            self.assertEqual(plural_category("en", n), "other", n)

    def test_parse_plurals_section_and_inline_dict(self):
        cfg = parse_locales_config(PLURALS_RAW)
        self.assertEqual(cfg["locales"]["ar"]["عناصر"]["few"],
                         "{عدد} عناصر")
        cfg = parse_locales_config({"locales": {
            "ar": {"عناصر": {"واحد": "عنصر", "أخرى": "{عدد} عنصر"}}}})
        self.assertEqual(cfg["locales"]["ar"]["عناصر"],
                         {"one": "عنصر", "other": "{عدد} عنصر"})

    def test_parse_plurals_rejects_bad(self):
        for raw in (
                {"plurals": {"ar": {"عناصر": {"one": "عنصر"}}}},
                {"plurals": {"ar": {"عناصر": {"bogus": "x",
                                              "other": "y"}}}},
                {"locales": {"ar": {"عناصر": "نص"}},
                 "plurals": {"ar": {"عناصر": {"other": "y"}}}},
                {"plurals": {"ar": {"عناصر": {"other": 5}}}}):
            with self.assertRaises(SahlError, msg=str(raw)):
                parse_locales_config(raw)

    def test_resources_plurals_xml(self):
        cfg = parse_locales_config(PLURALS_RAW)
        files = locale_resource_files(cfg)
        ar = files["values-ar/strings.xml"]
        en = files["values-en/strings.xml"]
        ET.fromstring(ar); ET.fromstring(en)
        name = resource_name("عناصر")
        self.assertIn(f'<plurals name="{name}">', ar)
        for cat in ("zero", "one", "two", "few", "many", "other"):
            self.assertIn(f'quantity="{cat}"', ar)
        self.assertIn('quantity="one"', en)
        self.assertNotIn('quantity="few"', en)
        self.assertIn("<string", ar)  # العنوان العادي لسه موجود

    def test_generate_java_plural_table(self):
        java = generate_i18n_java(parse_locales_config(PLURALS_RAW))
        self.assertIn("PLURAL_TABLE", java)
        self.assertIn('"ar", "عناصر", "few", "{عدد} عناصر"', java)
        self.assertIn('"en", "عنوان", "My App"', java)

    def test_interpreter_plural_both_locales(self):
        cfg = parse_locales_config(PLURALS_RAW)
        out = run('اطبع جمع("عناصر", 0)\nاطبع جمع("عناصر", 2)\n'
                  'اطبع جمع("عناصر", 5)\nاطبع جمع("عناصر", 11)\n'
                  'اطبع جمع("عناصر", 100)\nبدل_اللغة("en")\n'
                  'اطبع جمع("عناصر", 1)\nاطبع جمع("عناصر", 5)\n'
                  'اطبع جمع("مفتاح_مجهول", 5)', cfg)
        self.assertEqual(out.splitlines(), [
            "لا عناصر", "عنصران", "5 عناصر", "11 عنصرًا", "100 عنصر",
            "1 item", "5 items", "مفتاح_مجهول"])

    def test_plural_text_and_category_builtins(self):
        out = run('اطبع صيغة_جمع(11)\nاطبع صيغة_جمع(1, "en")\n'
                  'اطبع جمع_نص(3, {"few": "{عدد} عناصر", '
                  '"other": "{عدد} عنصر"})\n'
                  'اطبع جمع_نص(1, {"one": "عنصر {اسم}", '
                  '"other": "{عدد}"}, {"اسم": "واحد"})')
        self.assertEqual(out.splitlines(),
                         ["many", "one", "3 عناصر", "عنصر واحد"])
        with self.assertRaises(SahlError):
            run('اطبع جمع_نص(3, {"few": "x"})')

    def test_translate_on_plural_key_uses_other(self):
        cfg = parse_locales_config(PLURALS_RAW)
        self.assertEqual(translate(cfg, "ar", "عناصر"), "{عدد} عنصر")

    def test_codegen_and_runtime_plural(self):
        java, _, _ = transpile(
            'تطبيق "x" { عنوان جمع("عناصر", 5) '
            'اطبع صيغة_جمع(5) اطبع جمع_نص(2, {"other": "{عدد}"}) }')
        self.assertIn('SahlI18n.plural("عناصر", 5L)', java)
        self.assertIn("SahlI18n.pluralCategory(5L)", java)
        self.assertIn("SahlI18n.pluralText(2L,", java)
        i18n = runtime_src("SahlI18n.java")
        self.assertIn("getQuantityString", i18n)
        self.assertIn("PLURAL_TABLE", i18n)
        self.assertIn('mod >= 3 && mod <= 10', i18n)


class ThreeDTest(unittest.TestCase):
    def test_faces_cube_prism_sorted_shaded(self):
        cube = faces_3d("مكعب", -18, 32)
        prism = faces_3d("منشور", -18, 32)
        self.assertEqual(len(cube), 6)
        self.assertEqual(len(prism), 5)
        depths = [f["عمق"] for f in cube]
        self.assertEqual(depths, sorted(depths, reverse=True))
        for face in cube + prism:
            self.assertTrue(0 <= face["تظليل"] <= 1)
            for x, y in face["نقاط"]:
                self.assertTrue(-1.2 <= x <= 1.2 and -1.2 <= y <= 1.2)
        with self.assertRaises(SahlError):
            faces_3d("كرة")

    def test_interpreter_view_state_step_drag(self):
        out = run('متغير م = منظر_ثلاثي(300, "منشور")\n'
                  'خطوة_ثلاثي(م, 1)\nاطبع حالة_ثلاثي(م)["دوران_ص"]\n'
                  'محاكاة_لمس_ثلاثي(م, 40, 10)\n'
                  'اطبع حالة_ثلاثي(م)["دوران_ص"]\n'
                  'اطبع حالة_ثلاثي(م)["لمسات"]\n'
                  'اوقف_ثلاثي(م)\nخطوة_ثلاثي(م, 1)\n'
                  'اطبع حالة_ثلاثي(م)["دوران_ص"]\n'
                  'اطبع طول(وجوه_ثلاثي("مكعب", -18, 32))')
        self.assertEqual(out.splitlines(), ["56", "76", "1", "76", "6"])

    def test_codegen_and_runtime_3d(self):
        java, _, _ = transpile(
            'تطبيق "x" { متغير م = منظر_ثلاثي(300, "مكعب") '
            'دور_ثلاثي(م, -18, 40) شكل_ثلاثي(م, "منشور") '
            'سرعة_ثلاثي(م, 72) اطبع حالة_ثلاثي(م) }')
        self.assertIn('SahlWave11Lang.view3d(root, 300L, "مكعب")', java)
        self.assertIn("SahlWave11Lang.rotate3d(", java)
        self.assertIn("SahlWave11Lang.pauseAll()", java)
        wave = runtime_src("SahlWave11Lang.java")
        for marker in ("class ThreeDView extends View", "onTouchEvent",
                       "inertia", "computeFaces", "drawOval",
                       "requestDisallowInterceptTouchEvent"):
            self.assertIn(marker, wave)
        with self.assertRaises(SahlError):
            transpile('تطبيق "x" { متغير م = منظر_ثلاثي(300, "كرة") }')


class PhysicsTest(unittest.TestCase):
    def test_gravity_step_exact(self):
        body = make_body(0, 0, 40, 40)
        step_body(body, 0.5)
        self.assertEqual(body["سرعة_ص"], 490)
        self.assertEqual(body["ص"], 245)

    def test_bounce_and_friction_on_floor(self):
        body = make_body(0, 190, 40, 40, vx=100, vy=400)
        step_body(body, 0.1, {"عرض": 320, "ارتفاع": 240})
        self.assertEqual(body["ص"], 200)          # على الأرض
        self.assertLess(body["سرعة_ص"], 0)        # ارتد لفوق
        self.assertLess(body["سرعة_س"], 100)      # احتكاك هدّاه

    def test_walls_static_and_force(self):
        body = make_body(300, 0, 40, 40, vx=200)
        step_body(body, 0.1, [320, 240])
        self.assertEqual(body["س"], 280)
        self.assertLess(body["سرعة_س"], 0)
        static = make_body(0, 0, 40, 40)
        static["ثابت"] = True
        step_body(static, 1)
        self.assertEqual(static["ص"], 0)
        out = run('متغير ج = جسم_فيزيائي(0, 0, 40, 40)\n'
                  'قوة_فيزيائية(ج, 0, -420)\nاطبع ج["سرعة_ص"]\n'
                  'اطبع مسافة_سقوط(0.5)\nاطبع سرعة_سقوط(0.5)')
        self.assertEqual(out.splitlines(), ["-420", "122.5", "490"])

    def test_collision_resolve(self):
        a = make_body(0, 0, 40, 40, vx=100)
        b = make_body(30, 0, 40, 40, vx=-100)
        self.assertTrue(bodies_collide(a, b))
        self.assertTrue(resolve_collision(a, b))
        self.assertFalse(bodies_collide(a, b))
        self.assertLess(a["سرعة_س"], 0)
        self.assertGreater(b["سرعة_س"], 0)
        far = make_body(500, 500, 10, 10)
        self.assertFalse(resolve_collision(a, far))

    def test_codegen_and_runtime_physics(self):
        java, _, _ = transpile(
            'تطبيق "x" { متغير ج = جسم_فيزيائي(0, 0, 40, 40) '
            'خطوة_فيزياء(ج, 0.016, {"عرض": 320, "ارتفاع": 240}) '
            'اطبع تصادم_أجسام(ج, ج) }')
        self.assertIn("SahlWave11Lang.body(0L, 0L, 40L, 40L)", java)
        self.assertIn("SahlWave11Lang.stepPhysics(", java)
        wave = runtime_src("SahlWave11Lang.java")
        self.assertIn("GRAVITY_DEFAULT = 980.0", wave)
        self.assertIn("resolveCollision", wave)


class DesignTokensTest(unittest.TestCase):
    def test_token_catalog(self):
        self.assertEqual(len(DESIGN_TOKENS), 48)  # 34 + 14 موجة 13
        out = run('اطبع قيمة_توكن("فجوة_شبكة")\n'
                  'اطبع قيمة_توكن("grid_gap")\n'
                  'طبق_توكنات({"حواف": 24, "لمس_أدنى": 10})\n'
                  'اطبع قيمة_توكن("حواف")\n'
                  'اطبع قيمة_توكن("لمس_أدنى")\n'
                  'توكن_تصميم("لون_اساسي", "#123456")\n'
                  'اطبع قيمة_توكن("accent")\n'
                  'اطبع طول(توكنات_تصميم())')
        # لمس_أدنى بيتلجم لـ40، والتوكنات عربي+إنجليزي = 96 مفتاح
        self.assertEqual(out.splitlines(),
                         ["12", "12", "24", "40", "#123456", "96"])

    def test_token_validation(self):
        with self.assertRaises(SahlError):
            run('توكن_تصميم("حواف", "كبير")')
        with self.assertRaises(SahlError):
            run('توكن_تصميم("لون_اساسي", "أخضر")')
        with self.assertRaises(SahlError):
            transpile('تطبيق "x" { توكن_تصميم("حواف", "كبير") }')
        # توكن مخصص حر مسموح وبيتحفظ
        out = run('توكن_تصميم("زاوية_بطاقة_خاصة", 18)\n'
                  'اطبع قيمة_توكن("زاوية_بطاقة_خاصة")')
        self.assertEqual(out.strip(), "18")

    def test_codegen_and_runtime_tokens(self):
        java, _, _ = transpile(
            'تطبيق "x" { طبق_توكنات({"حواف": 24}) '
            'اطبع قيمة_توكن("فجوة_شبكة") اطبع توكنات_تصميم() }')
        self.assertIn("SahlWave11Lang.applyTokens(", java)
        self.assertIn('SahlWave11Lang.token("فجوة_شبكة")', java)
        ui = runtime_src("SahlUI.java")
        for marker in ("GRID_GAP", "TOUCH_MIN", "MOTION_NORMAL",
                       "clampToken", "CUSTOM_TOKENS"):
            self.assertIn(marker, ui)


class ShowcaseTest(unittest.TestCase):
    def test_showcase_doctor_and_interpreter(self):
        self.assertTrue(doctor(SHOWCASE))
        out = run(open(os.path.join(SHOWCASE, "tests",
                                    "test_wave11_showcase.sahl"),
                       encoding="utf-8").read())
        self.assertIn("5 عناصر", out)

    def test_showcase_apk_plurals_resource(self):
        _javac, _keytool, sdk = find_toolchain()
        aapt2 = os.path.join(sdk, "build-tools", "34.0.0", "aapt2")
        if not os.path.exists(aapt2):
            self.skipTest("مفيش aapt2 في سلسلة الأدوات")
        with tempfile.TemporaryDirectory() as tmp:
            apk = os.path.join(tmp, "wave11.apk")
            _path, size, _name = build_apk(SHOWCASE, apk)
            self.assertGreater(size, 100_000)
            dump = subprocess.run([aapt2, "dump", "resources", apk],
                                  capture_output=True, text=True,
                                  timeout=120).stdout
            self.assertIn("type plurals", dump)
            self.assertIn('few="{عدد} عناصر"', dump)
            self.assertIn('other="{عدد} items"', dump)


if __name__ == "__main__":
    unittest.main()
