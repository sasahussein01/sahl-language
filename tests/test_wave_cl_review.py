#!/usr/bin/env python3
"""اختبارات موجة CL — مراجعة سادسة فاز/أمان/تفاضلي:
علامة المنسق كانت بتتصادم مع متغير __SAHLSTR0__ فتستبدله
بالنص، وحساب Java كان بيحول نص رقمي "5" - 1 = 4 عكس
المفسر، وسقف تكرار Java كان بيلف overflow مع عدد ضخم.
شغلها: python3 tests/test_wave_cl_review.py"""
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
from sahl_lang.signing import sign, public_key, verify  # noqa: E402
from sahl_lang.tools import format_source  # noqa: E402


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class FormatterCollisionTest(unittest.TestCase):
    def test_placeholder_identifier_not_replaced(self):
        # قبل CL: اطبع __SAHLSTR0__ + "أ" كانت بتتنسق "أ" + "أ"
        src = 'متغير __SAHLSTR0__ = 5\nاطبع __SAHLSTR0__ + "أ"\n'
        self.assertEqual(format_source(src), src)
        # نص محتواه شكل علامة تانية مبيتستبدلش في الاسترجاع
        src2 = 'اطبع "__SAHLSTR1__" + "ب"\n'
        self.assertEqual(format_source(src2), src2)
        # متغير فيه العلامة جزء من اسمه مبيتفصلش بمسافة
        src3 = 'متغير س__SAHLSTR0__ = 5\nاطبع س__SAHLSTR0__\n'
        self.assertEqual(format_source(src3), src3)
        # التنسيق العادي لسه شغال: كلمة ملزوقة في نص بتتفصل
        self.assertEqual(format_source('اطبع زر"نص"\n'),
                         'اطبع زر "نص"\n')

    def test_formatter_fuzz_idempotent_and_strings_intact(self):
        rng = random.Random(20261224)
        atoms = ['__SAHLSTR0__', '__SAHLSTRZ1__', 'س', '5', '"أ"',
                 '"__SAHLSTR0__"', '"س + ص"', '[1, 2]', 'صح']
        ops = [' + ', '+', ' - ', ' * ', ' == ']
        for _ in range(300):
            src = ("اطبع " + rng.choice(ops).join(
                rng.choice(atoms) for _ in range(rng.randint(1, 4)))
                + "\n")
            once = format_source(src)
            self.assertEqual(format_source(once), once, src)
            # كل نص حرفي في المصدر يفضل موجوداً حرفياً بعد التنسيق
            for atom in atoms:
                if atom.startswith('"'):
                    self.assertEqual(once.count(atom),
                                     src.count(atom), src)


class ArithStrictTest(unittest.TestCase):
    def test_interpreter_rejects_numeric_strings(self):
        for src in ('اطبع "5" - 1', 'اطبع "5" / 2', 'اطبع "10" // 3',
                    'اطبع "5" * "2"', 'اطبع -"5"', 'اطبع [1] + 1',
                    'اطبع فاضي - 1'):
            with self.assertRaises(SahlError, msg=src):
                run(src)
        with self.assertRaises(SahlError) as ctx:
            run('اطبع "5" % 2')
        self.assertIn("باقي قسمة", str(ctx.exception))
        # المنطقي والجمع النصي والتكرار زي ما هما
        self.assertEqual(run('اطبع صح - 1'), "0")
        self.assertEqual(run('اطبع "5" + 1'), "51")
        self.assertEqual(run('اطبع "5" * 2'), "55")
        self.assertEqual(run('اطبع -صح'), "-1")

    def test_signing_verify_fuzz_never_crashes(self):
        seed = bytes(range(32))
        pub, msg = public_key(seed), b"wave-cl"
        sig = sign(seed, msg)
        self.assertTrue(verify(pub, msg, sig))
        rng = random.Random(7)
        for _ in range(60):
            bad_pub = bytes(rng.randrange(256) for _ in range(32))
            bad_sig = bytes(rng.randrange(256) for _ in range(64))
            self.assertFalse(verify(bad_pub, msg, bad_sig))
            mutated = bytearray(sig)
            mutated[rng.randrange(64)] ^= 1 << rng.randrange(8)
            self.assertFalse(verify(pub, msg, bytes(mutated)))
        for bad in (None, "x", 5, b"short", [1] * 32):
            self.assertFalse(verify(bad, msg, sig))
            self.assertFalse(verify(pub, msg, bad))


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
public class MainCL {
    static void show(String n, java.util.concurrent.Callable<Object> c) {
        try { System.out.println(n + "=" + SahlRT.text(c.call())); }
        catch (Exception e) {
            System.out.println(n + "!" + e.getMessage()); }
    }
    public static void main(String[] args) {
        show("subStr", () -> SahlRT.sub("5", 1L));
        show("divStr", () -> SahlRT.div("5", 2L));
        show("idivStr", () -> SahlRT.idiv("10", 3L));
        show("modStr", () -> SahlRT.mod("5", 2L));
        show("mulStrStr", () -> SahlRT.mul("5", "2"));
        show("negStr", () -> SahlRT.neg("5"));
        show("addListNum", () -> SahlRT.add(
            new ArrayList<>(Arrays.asList(1L)), 1L));
        show("subBool", () -> SahlRT.sub(true, 1L));
        show("addStrNum", () -> SahlRT.add("5", 1L));
        show("repeatStr", () -> SahlRT.mul("5", 2L));
        show("negBool", () -> SahlRT.neg(true));
        // قبل CL: طول 2 × Long.MAX لف سالب وعدى السقف لحلقة بلا حد
        show("repeatOverflow", () -> SahlRT.text(
            SahlRT.mul("أب", 1e300)).length());
        show("repeatListOverflow", () -> SahlRT.mul(
            new ArrayList<>(Arrays.asList(1L, 2L)), 1e300));
        show("repeatOk", () -> SahlRT.mul("أب", 3L));
    }
}
'''
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "MainCL.java"), "w",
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
                 os.path.join(td, "MainCL.java")],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            out = subprocess.run(
                [java, "-cp", td + os.pathsep + android, "MainCL"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
        lines = dict(
            line.split("=", 1) if "=" in line else line.split("!", 1)
            for line in out.stdout.strip().splitlines())
        for name in ("subStr", "divStr", "idivStr", "mulStrStr",
                     "addListNum"):
            self.assertIn("مش قادر أعمل", lines[name], name)
        self.assertIn("أعكس إشارة", lines["negStr"])
        self.assertIn("باقي قسمة", lines["modStr"])
        self.assertEqual(lines["subBool"], "0")
        self.assertEqual(lines["addStrNum"], "51")
        self.assertEqual(lines["repeatStr"], "55")
        self.assertEqual(lines["negBool"], "-1")
        self.assertIn("10 مليون", lines["repeatOverflow"])
        self.assertIn("10 مليون", lines["repeatListOverflow"])
        self.assertEqual(lines["repeatOk"], "أبأبأب")


if __name__ == "__main__":
    unittest.main(verbosity=2)
