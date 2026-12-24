#!/usr/bin/env python3
"""اختبارات موجة CC — مراجعة رابعة فاز/أمان/تفاضلي:
فشل test_tools_v10 (استيراد REPL اختفى من user_names بعد مقدمة
BP)، NaN في الفرز، فهرس 1.0/«1»، مفتاح قاموس 1/1.0 وnan،
ومدى بخطوة/سقف/أرقام منتهية في المفسر وJava.
شغلها: python3 tests/test_wave_cc_review.py"""
import io
import os
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.repl import SahlRepl  # noqa: E402


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class ReplReviewTest(unittest.TestCase):
    def test_imported_names_visible_despite_prelude(self):
        # سبب فشل test_tools_v10: مقدمة BP حطت أسماء المكتبة
        # كلها في globals من البداية، فالاستيراد مابقاش يبان
        # في فرق user_names — دلوقتي بيتتبع صراحة
        r = SahlRepl()
        self.assertNotIn("حلل_جيسون", r.user_names())
        self.assertEqual(r.feed("استورد جيسون"), "")
        self.assertIn("حلل_جيسون", r.user_names())
        self.assertIn("حلل_جيسون", r.feed(":vars"))
        r.feed(":clear")
        self.assertNotIn("حلل_جيسون", r.user_names())
        r.feed("استورد رياضيات")
        self.assertIn("باي", r.user_names())

    def test_deep_nesting_arabic_error_session_survives(self):
        r = SahlRepl()
        out = r.feed("اطبع " + "(" * 3000 + "1" + ")" * 3000)
        self.assertIn("التداخل عميق", out)
        self.assertNotIn("RecursionError", out)
        self.assertEqual(r.feed("1 + 1"), "2\n")

    def test_repl_and_parser_fuzz_no_crashes(self):
        rng = random.Random(20261224)
        pieces = list('abcس12{}[]()"\'#:=+-*/.,: ') + [
            "متغير ", "اطبع ", "دالة ", "استورد ", "جيسون",
            ":help", ":vars", ":clear", ":cancel", ":type ",
            ":doc ", ":complete ", "خروج"]
        for _ in range(120):
            repl = SahlRepl()
            for _ in range(10):
                line = "".join(rng.choice(pieces)
                               for _ in range(rng.randint(0, 8)))
                self.assertIsInstance(repl.feed(line), str)
        toks = ["متغير", "س", "=", "1", "+", "{", "}", "(", ")",
                "[", "]", "اطبع", '"نص"', "دالة", "رجع", "،",
                ":", "\n", "صح", "فاضي", "..", "?.", "**", "//",
                "%", "==", "و", "أو", "@", '"مفتوح', "١٢٣", "😀"]
        for _ in range(3000):
            src = " ".join(rng.choice(toks)
                           for _ in range(rng.randint(1, 25)))
            try:
                Parser(tokenize(src)).parse()
            except (SahlError, RecursionError):
                pass


class DifferentialTest(unittest.TestCase):
    def test_nan_sorts_last_among_numbers(self):
        # Java Double.compare: NaN أكبر من inf؛ بايثون الخام
        # كان بيخلي القائمة من غير فرز فعلي
        self.assertEqual(
            run("متغير ل=1e308*10\nمتغير ن=ل-ل\n"
                "اطبع رتب([2,ن,1,-ل,ل])"),
            "[-inf، 1، 2، inf، nan]")
        self.assertEqual(
            run("متغير ل=1e308*10\nمتغير ن=ل-ل\n"
                "متغير ق=[2,ن,1]\nاطبع ق.مرتبة()"),
            "[1، 2، nan]")

    def test_integral_float_index_both_sides(self):
        self.assertEqual(run("اطبع [10,20,30][1.0]"), "20")
        self.assertEqual(run('اطبع "abc"[1.0]'), "b")
        self.assertEqual(
            run("متغير ق=[10,20]\nق[1.0]=99\nاطبع ق"), "[10، 99]")
        for src in ('اطبع [10,20]["1"]', "اطبع [10,20][1.5]",
                    "متغير ق=[10,20]\nق[1.5]=99"):
            with self.assertRaises(SahlError, msg=src):
                run(src)

    def test_dict_numeric_key_and_nan_key(self):
        self.assertEqual(run('اطبع {1:"أ"}[1.0]'), "أ")
        self.assertEqual(run('اطبع {1.0:"ب"}[1]'), "ب")
        self.assertEqual(
            run('متغير ق={1:"أ"}\nق[1.0]="ج"\nاطبع طول(ق)'), "1")
        with self.assertRaises(SahlError):
            run("متغير ل=1e308*10\nمتغير ن=ل-ل\n"
                "متغير ق={ن:1}\nاطبع ق")

    def test_range_step_cap_finite(self):
        self.assertEqual(run("اطبع مدى(5,0,-1)"), "[5، 4، 3، 2، 1]")
        self.assertEqual(run("اطبع مدى(0,10,3)"), "[0، 3، 6، 9]")
        for src in ("اطبع مدى(0,20000000)",
                    "متغير ل=1e308*10\nاطبع مدى(ل)",
                    "متغير ل=1e308*10\nاطبع مدى(ل-ل)",
                    "اطبع مدى(صح)", 'اطبع مدى("3")',
                    "اطبع مدى(0,5,0)"):
            with self.assertRaises(SahlError, msg=src):
                run(src)

    def test_java_runtime_matches_interpreter(self):
        javac = os.path.join(ROOT, ".toolchain/jdk/bin/javac")
        java = os.path.join(ROOT, ".toolchain/jdk/bin/java")
        android = os.path.join(
            ROOT,
            ".toolchain/android-sdk/platforms/android-34/android.jar")
        if not all(os.path.exists(p) for p in (javac, java, android)):
            self.skipTest("JDK/android.jar مش موجودين")
        main = r'''
import com.sahl.runtime.SahlRT;
import java.util.*;
public class MainCC {
    static void show(String n, java.util.concurrent.Callable<Object> c) {
        try { System.out.println(n + "=" + SahlRT.text(c.call())); }
        catch (Exception e) {
            System.out.println(n + "!" + e.getMessage()); }
    }
    public static void main(String[] args) {
        show("rangeStep", () -> SahlRT.range(5L, 0L, -1L));
        show("rangeHuge", () -> SahlRT.range(0L, 20000000L));
        show("rangeInf", () -> SahlRT.range(Double.POSITIVE_INFINITY));
        show("rangeBool", () -> SahlRT.range(true));
        show("rangeZeroStep", () -> SahlRT.range(0L, 5L, 0L));
        show("indexFloat", () -> SahlRT.get(
            Arrays.asList(10L, 20L, 30L), 1.0));
        show("indexText", () -> SahlRT.get(
            Arrays.asList(10L, 20L), "1"));
        show("dictKey", () -> SahlRT.get(
            SahlRT.mapSpread(1L, "أ"), 1.0));
        show("dictKey2", () -> SahlRT.get(
            SahlRT.mapSpread(1.0, "ب"), 1L));
        show("dictNan", () -> SahlRT.mapSpread(Double.NaN, 1L));
        show("sortNan", () -> SahlRT.sort(Arrays.asList(
            2L, Double.NaN, 1L,
            Double.NEGATIVE_INFINITY, Double.POSITIVE_INFINITY)));
    }
}
'''
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "MainCC.java"), "w",
                      encoding="utf-8") as f:
                f.write(main)
            stub = os.path.join(td, "com/sahl/runtime")
            os.makedirs(stub)
            with open(os.path.join(stub, "SahlSecurityConfig.java"),
                      "w") as f:
                f.write("package com.sahl.runtime;\n"
                        "public final class SahlSecurityConfig {"
                        " public static final String[][] PINS ="
                        " new String[0][]; }\n")
            runtime = os.path.join(ROOT, "runtime/com/sahl/runtime")
            comp = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android, "-d", td,
                 os.path.join(runtime, "SahlRT.java"),
                 os.path.join(runtime, "SahlSecure.java"),
                 os.path.join(stub, "SahlSecurityConfig.java"),
                 os.path.join(td, "MainCC.java")],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            out = subprocess.run(
                [java, "-cp", td + os.pathsep + android, "MainCC"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
        lines = dict(
            line.split("=", 1) if "=" in line else line.split("!", 1)
            for line in out.stdout.strip().splitlines())
        self.assertEqual(lines["rangeStep"], "[5، 4، 3، 2، 1]")
        self.assertIn("10 مليون", lines["rangeHuge"])
        self.assertIn("منتهية", lines["rangeInf"])
        self.assertIn("أرقام بس", lines["rangeBool"])
        self.assertIn("صفر", lines["rangeZeroStep"])
        self.assertEqual(lines["indexFloat"], "20")
        self.assertIn("مفيش عنصر", lines["indexText"])
        self.assertEqual(lines["dictKey"], "أ")
        self.assertEqual(lines["dictKey2"], "ب")
        self.assertIn("nan", lines["dictNan"])
        self.assertEqual(lines["sortNan"],
                         "[-inf، 1، 2، inf، nan]")


if __name__ == "__main__":
    unittest.main(verbosity=2)
