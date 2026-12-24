#!/usr/bin/env python3
"""اختبارات موجة CS — مراجعة سابعة فاز/أمان/تفاضلي:
مدى(1e100) كان بيوقع OverflowError إنجليزي قبل سقف 10 مليون،
وعشوائي بحدود ضخمة/معكوسة كان بيختلف مفسر/Java بصمت،
وJava ارضية/سقف/تقريب لغير المنتهي كانت بترجع inf/تلجم
بدل رفض المفسر العربي، واكبر() الفاضية كانت ArrayIndex خام.
شغلها: python3 tests/test_wave_cs_review.py"""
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


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class RangeOverflowTest(unittest.TestCase):
    def test_huge_range_arabic_cap_not_english_overflow(self):
        for src in ("اطبع مدى(1e100)", "اطبع مدى(-1e100, 1e100)",
                    "اطبع طول(مدى(0, 20000000))",
                    "اطبع مدى(0, 30000001, 3)"):
            with self.assertRaises(SahlError, msg=src) as ctx:
                run(src)
            self.assertIn("10 مليون", str(ctx.exception), src)
            self.assertNotIn("Python", str(ctx.exception), src)
        # خطوة ضخمة مع مدى صغير وحدود ضخمة بعدد صغير لسه شغالة
        self.assertEqual(run("اطبع مدى(0, 10, 1e100)"), "[0]")
        self.assertEqual(run("اطبع مدى(5, 0, -2)"), "[5، 3، 1]")
        self.assertEqual(run("اطبع طول(مدى(0, 10000000, 1000000))"),
                         "10")

    def test_range_random_bounds_fuzz_only_sahl_errors(self):
        rng = random.Random(20261224)
        atoms = ["0", "5", "-5", "1e100", "-1e100", "1e20", "2.5",
                 '"5"', "صح", "فاضي", "[1]"]
        for _ in range(240):
            fn = rng.choice(["مدى", "عشوائي", "ارضية", "سقف",
                             "تقريب", "اكبر", "اصغر"])
            args = "، ".join(rng.choice(atoms)
                              for _ in range(rng.randint(0, 3)))
            try:
                run(f"اطبع {fn}({args})")
            except SahlError as e:
                self.assertNotIn("Python int", str(e))
                self.assertNotIn("Traceback", str(e))


class RandomBoundsTest(unittest.TestCase):
    def test_random_bounds_parity_rules(self):
        for src, needle in (
                ("اطبع عشوائي(10, 5)", "الحد الأعلى أصغر"),
                ("اطبع عشوائي(0, 1e100)", "الحدود كبيرة قوي"),
                ("اطبع عشوائي(-1e20, 1e20)", "الحدود كبيرة قوي"),
                ("اطبع عشوائي(1, 2, 3)", "من 0 لـ 2")):
            with self.assertRaises(SahlError, msg=src) as ctx:
                run(src)
            self.assertIn(needle, str(ctx.exception), src)
        self.assertEqual(run("اطبع عشوائي(5, 5)"), "5")
        for _ in range(50):
            v = int(run("اطبع عشوائي(1, 6)"))
            self.assertTrue(1 <= v <= 6)

    def test_finite_only_interpreter(self):
        for fn in ("ارضية", "سقف", "تقريب"):
            with self.assertRaises(SahlError) as ctx:
                run(f"متغير س = 1e308 * 10\nاطبع {fn}(س)")
            self.assertIn("رقم منتهي", str(ctx.exception))
        for fn in ("اكبر", "اصغر"):
            with self.assertRaises(SahlError) as ctx:
                run(f"اطبع {fn}()")
            self.assertIn("قيمة واحدة على الأقل", str(ctx.exception))


class JavaParityTest(unittest.TestCase):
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
public class MainCS {
    static void show(String n, java.util.concurrent.Callable<Object> c) {
        try { System.out.println(n + "=" + SahlRT.text(c.call())); }
        catch (Exception e) {
            System.out.println(n + "!" + e.getMessage()); }
    }
    public static void main(String[] args) {
        show("rangeHuge", () -> SahlRT.range(1e100));
        show("rangeStepHuge", () -> SahlRT.range(0L, 10L, 1e100));
        show("rangeNeg", () -> SahlRT.range(5L, 0L, -2L));
        show("randRev", () -> SahlRT.random(10L, 5L));
        show("randHuge", () -> SahlRT.random(0L, 1e100));
        show("randInf", () -> SahlRT.random(0L,
            Double.POSITIVE_INFINITY));
        show("rand3", () -> SahlRT.random(1L, 2L, 3L));
        show("randSame", () -> SahlRT.random(5L, 5L));
        show("floorInf", () -> SahlRT.floor(
            Double.POSITIVE_INFINITY));
        show("ceilNan", () -> SahlRT.ceil(Double.NaN));
        show("roundInf", () -> SahlRT.round(
            Double.POSITIVE_INFINITY));
        show("roundNan", () -> SahlRT.round(Double.NaN));
        show("floorOk", () -> SahlRT.floor(5.7));
        show("roundOk", () -> SahlRT.round(2.5));
        show("maxEmpty", () -> SahlRT.max());
        show("minEmpty", () -> SahlRT.min());
        show("maxOk", () -> SahlRT.max(1L, 9L, 3L));
    }
}
'''
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "MainCS.java"), "w",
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
                 os.path.join(td, "MainCS.java")],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            out = subprocess.run(
                [java, "-cp", td + os.pathsep + android, "MainCS"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
        lines = dict(
            line.split("=", 1) if "=" in line else line.split("!", 1)
            for line in out.stdout.strip().splitlines())
        self.assertIn("10 مليون", lines["rangeHuge"])
        self.assertEqual(lines["rangeStepHuge"], "[0]")
        self.assertEqual(lines["rangeNeg"], "[5، 3، 1]")
        self.assertIn("الحد الأعلى أصغر", lines["randRev"])
        self.assertIn("الحدود كبيرة قوي", lines["randHuge"])
        self.assertIn("أرقام منتهية", lines["randInf"])
        self.assertIn("من 0 لـ 2", lines["rand3"])
        self.assertEqual(lines["randSame"], "5")
        for name in ("floorInf", "ceilNan", "roundInf", "roundNan"):
            self.assertIn("رقم منتهي", lines[name], name)
        self.assertEqual(lines["floorOk"], "5")
        self.assertEqual(lines["roundOk"], "3")
        self.assertIn("قيمة واحدة على الأقل", lines["maxEmpty"])
        self.assertIn("قيمة واحدة على الأقل", lines["minEmpty"])
        self.assertEqual(lines["maxOk"], "9")


if __name__ == "__main__":
    unittest.main(verbosity=2)
