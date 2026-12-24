#!/usr/bin/env python3
"""اختبارات موجة CH — مراجعة خامسة فاز/أمان/تفاضلي:
سقوف توسع الذاكرة في استبدل/وصل (كانت بتعدي سقف التجميع)،
جمع نص/قائمة في Java من غير سقف، تكرار فاضي بعدد inf كان
بيعلق في Java، و// مع inf كان بيلجم لـ Long.MAX بصمت.
شغلها: python3 tests/test_wave_ch_review.py"""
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


class ExpansionCapTest(unittest.TestCase):
    def test_replace_expansion_capped(self):
        # قبل CH: استبدل("أ"*100000,"أ","ب"*1000) = 100 مليون حرف
        with self.assertRaises(SahlError) as ctx:
            run('اطبع طول(استبدل("أ" * 100000, "أ", "ب" * 1000))')
        self.assertIn("10 مليون", str(ctx.exception))
        # فاصل فاضي: الإدخال بين كل حرفين بيتحسب برضه
        with self.assertRaises(SahlError):
            run('اطبع طول(استبدل("أ" * 100000, "", "ب" * 200))')
        # الاستبدال العادي والمنكمش شغالين زي ما هما
        self.assertEqual(run('اطبع استبدل("aaa", "a", "bb")'),
                         "bbbbbb")
        self.assertEqual(run('اطبع استبدل("aaa", "", "x")'),
                         "xaxaxax")

    def test_join_expansion_capped(self):
        # قبل CH: وصل نصين 9 مليون = 18 مليون حرف بلا سقف
        with self.assertRaises(SahlError) as ctx:
            run('اطبع طول(وصل(["أ" * 9000000, "ب" * 9000000]))')
        self.assertIn("10 مليون", str(ctx.exception))
        with self.assertRaises(SahlError):
            run('متغير ق = ["أ" * 9000000, "ب" * 9000000]\n'
                'اطبع طول(ق.وصل())')
        self.assertEqual(run('اطبع وصل(["أ", "ب"], "-")'), "أ-ب")

    def test_repeat_nonfinite_and_empty(self):
        for src in ('متغير ل = 1e308 * 10\nاطبع "" * ل',
                    'متغير ل = 1e308 * 10\nاطبع [] * ل',
                    'متغير ل = 1e308 * 10\nاطبع "أ" * (ل - ل)'):
            with self.assertRaises(SahlError, msg=src):
                run(src)
        self.assertEqual(run('اطبع طول("" * 1000000000000000000)'),
                         "0")
        self.assertEqual(run('اطبع [] * 1000000000000000000'), "[]")

    def test_idiv_infinity(self):
        self.assertEqual(
            run('متغير ل = 1e308 * 10\nاطبع ل // 2'), "nan")
        self.assertEqual(
            run('متغير ل = 1e308 * 10\nاطبع 5 // ل'), "0")
        self.assertEqual(run('اطبع -5 // 3'), "-2")

    def test_core_builtin_fuzz_no_crashes(self):
        # فاز ثابت البذرة على دوال قلب اللغة: SahlError بس،
        # صفر أعطال بايثون خام (نفس مفسر واحد لسرعة البدء)
        out = io.StringIO()
        interp = Interpreter(out=out)
        rng = random.Random(20261224)
        vals = ['1', '0', '-1', '2.5', '"أ"', '""', 'صح', 'فاضي',
                '[1, 2]', '[]', '{1: 2}', '"1,2"']
        fns = ['طول', 'نص', 'رقم', 'رتب', 'اعكس', 'مجموع',
               'متوسط', 'اول', 'اخر', 'قسم', 'كبير', 'صغير', 'قص']
        for fn in fns:
            for _ in range(60):
                src = f"اطبع {fn}({rng.choice(vals)})"
                out.truncate(0)
                out.seek(0)
                try:
                    interp.run(src)
                except SahlError:
                    pass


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
import java.util.*;
public class MainCH {
    static String big(int n) {
        char[] c = new char[n]; Arrays.fill(c, 'أ');
        return new String(c);
    }
    static void show(String n, java.util.concurrent.Callable<Object> c) {
        try { System.out.println(n + "=" + SahlRT.text(c.call())); }
        catch (Exception e) {
            System.out.println(n + "!" + e.getMessage()); }
    }
    public static void main(String[] args) {
        show("addStrCap", () -> SahlRT.text(
            SahlRT.add(big(9000000), big(9000000))).length());
        show("addListCap", () -> {
            List<Object> l = new ArrayList<>(
                Collections.nCopies(9000000, 1L));
            return SahlRT.add(l, l); });
        show("addOk", () -> SahlRT.add("أ", 1L));
        show("repeatEmptyInf", () -> SahlRT.mul(
            "", Double.POSITIVE_INFINITY));
        show("repeatEmptyHuge", () -> SahlRT.text(
            SahlRT.mul("", 1000000000000000000L)).length());
        show("repeatListInf", () -> SahlRT.mul(
            new ArrayList<>(), Double.POSITIVE_INFINITY));
        show("repeatNan", () -> SahlRT.mul("أ", Double.NaN));
        show("replaceCap", () -> SahlRT.text(SahlRT.replace(
            big(100000), "أ", big(1000))).length());
        show("replaceOk", () -> SahlRT.replace("aaa", "a", "bb"));
        show("joinCap", () -> SahlRT.text(SahlRT.join(
            Arrays.asList(big(9000000), big(9000000)))).length());
        show("joinOk", () -> SahlRT.join(
            Arrays.asList("أ", "ب"), "-"));
        show("idivInf", () -> SahlRT.idiv(
            Double.POSITIVE_INFINITY, 2L));
        show("idivByInf", () -> SahlRT.idiv(
            5L, Double.POSITIVE_INFINITY));
        show("idivHuge", () -> SahlRT.idiv(1e30, 1L));
        show("idivNeg", () -> SahlRT.idiv(-5L, 3L));
    }
}
'''
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "MainCH.java"), "w",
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
                 os.path.join(td, "MainCH.java")],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            out = subprocess.run(
                [java, "-cp", td + os.pathsep + android, "MainCH"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
        lines = dict(
            line.split("=", 1) if "=" in line else line.split("!", 1)
            for line in out.stdout.strip().splitlines())
        self.assertIn("10 مليون", lines["addStrCap"])
        self.assertIn("10 مليون", lines["addListCap"])
        self.assertEqual(lines["addOk"], "أ1")
        self.assertIn("مش قادر أعمل", lines["repeatEmptyInf"])
        self.assertEqual(lines["repeatEmptyHuge"], "0")
        self.assertIn("مش قادر أعمل", lines["repeatListInf"])
        self.assertIn("مش قادر أعمل", lines["repeatNan"])
        self.assertIn("10 مليون", lines["replaceCap"])
        self.assertEqual(lines["replaceOk"], "bbbbbb")
        self.assertIn("10 مليون", lines["joinCap"])
        self.assertEqual(lines["joinOk"], "أ-ب")
        self.assertEqual(lines["idivInf"], "nan")
        self.assertEqual(lines["idivByInf"], "0")
        self.assertIn("أكبر رقم صحيح", lines["idivHuge"])
        self.assertEqual(lines["idivNeg"], "-2")


if __name__ == "__main__":
    unittest.main(verbosity=2)
