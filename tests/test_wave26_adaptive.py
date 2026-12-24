#!/usr/bin/env python3
"""اختبارات موجة 26 — وصول/تدويل/متكيف: تباين WCAG وهدف لمس وخط
مكيف، تنسيق محلي حتمي وسلسلة احتياط لغة وعزل ثنائي، فئات حجم
Material 3 وتخطيط متكيف، مانيفست adaptive (leanback/شاشات/
resizeable)، مفسر صادق، فحص دلالي حرفي، فحص a11y/i18n الثابت،
وتطابق Java النقي على JVM المضيف. أوفلاين.
شغلها: python3 tests/test_wave26_adaptive.py"""
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.i18n import translate  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.project import manifest_xml  # noqa: E402
from sahl_lang.wave11_lang import translate_plural  # noqa: E402
from sahl_lang.wave26_adaptive import (  # noqa: E402
    adaptive_font_size, adaptive_layout, bidi_isolate, contrast_ok,
    contrast_ratio, format_currency, format_date_locale,
    format_list_locale, format_number_locale, format_percent_locale,
    grid_columns, is_tablet_width, locale_direction,
    locale_fallback_chain, parse_adaptive_config, touch_target_ok,
    window_size_class)

EXAMPLE = os.path.join(ROOT, "examples", "wave26-showcase")


def run_sahl(source):
    out = io.StringIO()
    Interpreter(out=out).run(source)
    return out.getvalue().splitlines()


class ContrastTouchFontTest(unittest.TestCase):
    def test_contrast_wcag(self):
        self.assertEqual(contrast_ratio("#000000", "#FFFFFF"), 21.0)
        self.assertEqual(contrast_ratio("#FFF", "#FFF"), 1.0)
        self.assertEqual(contrast_ratio("#256B57", "#FFFFFF"), 6.33)
        self.assertTrue(contrast_ok("#256B57", "#FFFFFF"))
        self.assertFalse(contrast_ok("#AAAAAA", "#FFFFFF"))
        self.assertTrue(contrast_ok("#777777", "#FFFFFF", True))
        self.assertFalse(contrast_ok("#777777", "#FFFFFF"))
        with self.assertRaises(SahlError):
            contrast_ratio("أخضر", "#FFFFFF")

    def test_touch_and_font(self):
        self.assertTrue(touch_target_ok(48, 48))
        self.assertFalse(touch_target_ok(32, 48))
        self.assertTrue(touch_target_ok(56))
        self.assertEqual(adaptive_font_size(16, 1.0), 16)
        self.assertEqual(adaptive_font_size(16, 2.0), 20.8)  # سقف 1.3
        self.assertEqual(adaptive_font_size(16, 0.85), 13.6)
        with self.assertRaises(SahlError):
            adaptive_font_size(0)


class I18nPureTest(unittest.TestCase):
    def test_direction_and_chain(self):
        self.assertEqual(locale_direction("ar-EG"), "rtl")
        self.assertEqual(locale_direction("he"), "rtl")
        self.assertEqual(locale_direction("en-US"), "ltr")
        self.assertEqual(locale_fallback_chain("ar-EG", "en"),
                         ["ar-EG", "ar", "en"])
        self.assertEqual(locale_fallback_chain("ar", "ar"), ["ar"])
        with self.assertRaises(SahlError):
            locale_direction("عربي!")

    def test_bidi_isolate(self):
        self.assertEqual(bidi_isolate("Mostafa"), "⁨Mostafa⁩")
        self.assertEqual(bidi_isolate("123", "يمين"), "⁧123⁩")
        with self.assertRaises(SahlError):
            bidi_isolate("x", "وراثة")

    def test_number_currency_percent(self):
        self.assertEqual(format_number_locale(1234.5, "ar"),
                         "١٬٢٣٤٫٥")
        self.assertEqual(
            format_number_locale(1234.5, "ar-EG-u-nu-latn"),
            "1٬234٫5")
        self.assertEqual(format_number_locale(1234.5, "en"),
                         "1,234.5")
        self.assertEqual(format_number_locale(-1000000, "en"),
                         "-1,000,000")
        self.assertEqual(format_number_locale(3.14159, "en", 2),
                         "3.14")
        self.assertEqual(format_percent_locale(0.25, "ar"), "٢٥٪")
        self.assertEqual(format_currency(1234.5, "EGP", "ar"),
                         "١٬٢٣٤٫٥٠ ج.م.")
        self.assertEqual(format_currency(9.99, "USD", "en"), "$9.99")
        self.assertEqual(format_currency(5, "XYZ", "en"), "XYZ5.00")
        with self.assertRaises(SahlError):
            format_currency(5, "جنيه", "ar")

    def test_date_and_list(self):
        self.assertEqual(format_date_locale("2026-12-24", "ar"),
                         "الخميس ٢٤ ديسمبر ٢٠٢٦")
        self.assertEqual(format_date_locale("2026-12-24", "en"),
                         "Thursday, December 24, 2026")
        self.assertEqual(
            format_date_locale("2026-12-24", "ar", "قصير"),
            "٢٤/١٢/٢٠٢٦")
        with self.assertRaises(SahlError):
            format_date_locale("2026-02-30", "ar")
        self.assertEqual(
            format_list_locale(["قاهرة", "جيزة", "إسكندرية"], "ar"),
            "قاهرة، جيزة و إسكندرية")
        self.assertEqual(format_list_locale(["a", "b", "c"], "en"),
                         "a, b, and c")
        self.assertEqual(format_list_locale([], "ar"), "")

    def test_translate_fallback_chain(self):
        cfg = {"default": "en",
               "locales": {"ar": {"عنوان": "عنوان عربي"},
                           "en": {"عنوان": "Title",
                                  "فقط": "Only"}}}
        # ar-EG مش معلنة لكن ar موجودة في السلسلة
        self.assertEqual(translate(cfg, "ar-EG", "عنوان"),
                         "عنوان عربي")
        self.assertEqual(translate(cfg, "ar-EG", "فقط"), "Only")
        plural_cfg = {"default": "en",
                      "locales": {"ar": {"عناصر": {"one": "عنصر",
                                                    "other": "{عدد} عنصر"}}}}
        self.assertEqual(
            translate_plural(plural_cfg, "ar-EG", "عناصر", 5),
            "5 عنصر")


class AdaptivePureTest(unittest.TestCase):
    def test_size_classes(self):
        self.assertEqual(window_size_class(360), "compact")
        self.assertEqual(window_size_class(600), "medium")
        self.assertEqual(window_size_class(840), "expanded")
        self.assertEqual(window_size_class(1280), "large")
        self.assertEqual(window_size_class(1920), "xlarge")
        with self.assertRaises(SahlError):
            window_size_class(0)

    def test_layout_and_columns(self):
        phone = adaptive_layout(360)
        self.assertEqual(phone["تنقل"], "شريط_سفلي")
        self.assertFalse(phone["لوحتين"])
        tablet = adaptive_layout(1280)
        self.assertEqual(tablet["فئة"], "large")
        self.assertTrue(tablet["لوحتين"])
        self.assertEqual(tablet["أعمدة"], 7)
        self.assertEqual(grid_columns(360), 2)
        self.assertEqual(grid_columns(100, 160, 16), 1)
        self.assertTrue(is_tablet_width(800))
        self.assertFalse(is_tablet_width(411))

    def test_adaptive_config_and_manifest(self):
        self.assertEqual(parse_adaptive_config({}),
                         {"tv": False, "tablet": True,
                          "foldable": True, "resizeable": True})
        cfg = parse_adaptive_config({"adaptive": {"tv": True}})
        self.assertTrue(cfg["tv"])
        self.assertTrue(parse_adaptive_config({"تلفاز": True})["tv"])
        with self.assertRaises(SahlError):
            parse_adaptive_config({"adaptive": {"watch": True}})
        with self.assertRaises(SahlError):
            parse_adaptive_config({"adaptive": {"tv": "yes"}})
        tv = manifest_xml("com.x.y", "تطبيق", [], adaptive=cfg)
        self.assertIn("android.software.leanback", tv)
        self.assertIn("LEANBACK_LAUNCHER", tv)
        self.assertIn('android:largeScreens="true"', tv)
        self.assertIn('android:resizeableActivity="true"', tv)
        self.assertIn("smallestScreenSize", tv)
        self.assertIn('android:supportsRtl="true"', tv)
        plain = manifest_xml("com.x.y", "تطبيق", [])
        self.assertNotIn("leanback", plain)


class InterpreterTest(unittest.TestCase):
    def test_program(self):
        out = run_sahl("""
اطبع نسبة_تباين("#000000", "#FFFFFF")
اطبع تنسيق_عدد_محلي(1234.5, "ar")
اطبع فئة_حجم_شاشة(1280)
اطبع تخطيط_متكيف(840)["لوحتين"]
اطبع اتجاه_لغة("ar-EG")
اطبع هل_تلفاز()
اطبع معلومات_تخطيط()["مفصلة"]
اطبع اعدادات_وصول()["مصدر"]
متغير منطقة = نص_عرض("حالة")
اطبع منطقة_حية(منطقة, "عاجل")
اطبع اعلن_وصول("أهلا")
اطبع حشوة_منطقية(منطقة, 24, 12, 8, 12)
اطبع عين_اتجاه_واجهة(منطقة, "شمال")
""")
        self.assertEqual(out[0], "21")
        self.assertEqual(out[1], "١٬٢٣٤٫٥")
        self.assertEqual(out[2], "large")
        self.assertEqual(out[3], "صح")
        self.assertEqual(out[4], "rtl")
        self.assertEqual(out[5], "غلط")  # مفسر: مفيش تلفاز
        self.assertEqual(out[6], "غير_معروف")  # مفصلة بصراحة
        self.assertEqual(out[7], "مفسر")
        self.assertEqual(out[8], "assertive")
        self.assertEqual(out[9], "غلط")  # مفيش قارئ شاشة في المفسر
        self.assertIn("24", out[10])
        self.assertEqual(out[11], "ltr")

    def test_semantic_literal_errors(self):
        for src, needle in [
                ('اطبع نسبة_تباين("أخضر", "#FFFFFF")', "لون تباين"),
                ('متغير ع = نص_عرض("ن")\nمنطقة_حية(ع, "سريع")',
                 "منطقة حية"),
                ('اطبع اتجاه_لغة("عربي!")', "كود لغة"),
                ('اطبع تنسيق_عملة(5, "جنيه")', "كود عملة"),
                ('اطبع فئة_حجم_شاشة(-10)', "موجب")]:
            from sahl_lang.lexer import tokenize
            from sahl_lang.parser import Parser
            from sahl_lang.semantic import analyze
            errors = analyze(Parser(tokenize(src)).parse())
            self.assertTrue(errors, src)
            self.assertIn(needle, str(errors[0]), src)

    def test_codegen_and_example(self):
        java, _name, _perms = transpile(
            'تطبيق "x" { صفحة "أ" { وصف نص(نسبة_تباين("#000", '
            '"#FFF")) } }', "com.x.y")
        self.assertIn("SahlWave26.contrastRatio", java)
        self.assertIn("import com.sahl.runtime.SahlWave26;", java)
        with open(os.path.join(EXAMPLE, "src", "main.sahl"),
                  encoding="utf-8") as f:
            src = f.read()
        for needle in ("اعلن_وصول", "منطقة_حية", "تنسيق_عدد_محلي",
                       "تخطيط_متكيف", "حشوة_منطقية", "حشوة_تلفاز"):
            self.assertIn(needle, src)
        buf = io.StringIO()
        with redirect_stdout(buf):
            Interpreter().run_file(EXAMPLE)
        self.assertIn("إمكانية الوصول", buf.getvalue())


class StaticChecksTest(unittest.TestCase):
    def test_a11y_contrast_and_i18n_regional(self):
        from sahl_lang.wave12_tools import (accessibility_lint,
                                            i18n_check)
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "src"))
            with open(os.path.join(td, "sahl.json"), "w",
                      encoding="utf-8") as f:
                f.write('{"name": "x", "package": "com.x.y",'
                        ' "entry": "src/main.sahl",'
                        ' "locales": {"ar": {"عنوان": "أ"},'
                        ' "ar-EG": {}, "en": {"عنوان": "A"}}}')
            with open(os.path.join(td, "src", "main.sahl"), "w",
                      encoding="utf-8") as f:
                f.write('تطبيق "x" { صفحة "أ" { وصف '
                        'نص(هل_تباين_كافي("#AAAAAA", "#FFFFFF")) '
                        'عنوان ترجمة("عنوان") } }')
            a11y = accessibility_lint(td)
            codes = [i["code"] for i in a11y["issues"]]
            self.assertIn("W26-A11Y-CONTRAST", codes)
            i18n = i18n_check(td)
            # ar-EG فاضية لكن ar بتغطيها: مش ناقصة
            self.assertNotIn("ar-EG", i18n["missing_by_locale"])


class JavaParityTest(unittest.TestCase):
    def test_host_jvm_pure_parity(self):
        """نفس SahlWave26.java على JVM المضيف (stubs صغيرة للـRT)."""
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        android_jar = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and os.path.isfile(android_jar)):
            self.skipTest("no jdk/android.jar")
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "src", "com", "sahl", "runtime")
            os.makedirs(src)
            with open(os.path.join(
                    ROOT, "runtime", "com", "sahl", "runtime",
                    "SahlWave26.java"), encoding="utf-8") as f:
                wave26 = f.read()
            files = {
                "SahlWave26.java": wave26,
                "SahlRT.java": """package com.sahl.runtime;
import android.app.Activity;
public final class SahlRT {
    public static Activity activity;
    public static String text(Object v) {
        if (v == null) return "فاضي";
        if (v instanceof Boolean) return (Boolean) v ? "صح" : "غلط";
        if (v instanceof Double) {
            double d = (Double) v;
            if (d == Math.floor(d)) return String.valueOf((long) d);
        }
        return String.valueOf(v);
    }
    public static Object callFn(Object fn, Object... a) { return null; }
}
""",
                "SahlI18n.java": """package com.sahl.runtime;
public final class SahlI18n {
    public static String currentCode() { return "ar"; }
}
""",
                "SahlI18nConfig.java": """package com.sahl.runtime;
public final class SahlI18nConfig {
    public static final String DEFAULT_LOCALE = "ar";
}
""",
            }
            for name, content in files.items():
                with open(os.path.join(src, name), "w",
                          encoding="utf-8") as f:
                    f.write(content)
            with open(os.path.join(td, "src", "Main.java"), "w",
                      encoding="utf-8") as f:
                f.write(MAIN_JAVA)
            sources = [os.path.join(dp, fn)
                       for dp, _dn, fns in os.walk(
                           os.path.join(td, "src"))
                       for fn in fns if fn.endswith(".java")]
            classes = os.path.join(td, "classes")
            os.makedirs(classes)
            subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-cp", android_jar, "-d", classes] + sources,
                check=True, capture_output=True, text=True)
            proc = subprocess.run(
                [os.path.join(jdk, "java"), "-cp",
                 classes + os.pathsep + android_jar, "Main"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0,
                             proc.stdout + proc.stderr)
            for needle in ("contrast=21.0", "contrast-ar=6.33",
                           "number-ar=١٬٢٣٤٫٥",
                           "currency=١٬٢٣٤٫٥٠ ج.م.",
                           "date=الخميس ٢٤ ديسمبر ٢٠٢٦",
                           "list=قاهرة، جيزة و إسكندرية",
                           "class=large", "cols=7", "chain=[ar-EG, ar, en]",
                           "ALL WAVE26 HOST OK"):
                self.assertIn(needle, proc.stdout)


MAIN_JAVA = r"""
import com.sahl.runtime.*;
import java.util.*;
public class Main {
    public static void main(String[] args) {
        System.out.println("contrast=" + SahlWave26.contrastRatio("#000000", "#FFFFFF"));
        System.out.println("contrast-ar=" + SahlWave26.contrastRatio("#256B57", "#FFFFFF"));
        System.out.println("number-ar=" + SahlWave26.formatNumberLocale(1234.5, "ar"));
        System.out.println("currency=" + SahlWave26.formatCurrency(1234.5, "EGP", "ar"));
        System.out.println("date=" + SahlWave26.formatDateLocale("2026-12-24", "ar"));
        System.out.println("list=" + SahlWave26.formatListLocale(
            Arrays.asList("قاهرة", "جيزة", "إسكندرية"), "ar"));
        System.out.println("class=" + SahlWave26.windowSizeClass(1280L));
        System.out.println("cols=" + SahlWave26.gridColumns(1280L));
        System.out.println("chain=" + SahlWave26.localeFallbackChain("ar-EG", "en"));
        System.out.println("ALL WAVE26 HOST OK");
    }
}
"""

if __name__ == "__main__":
    unittest.main(verbosity=2)
