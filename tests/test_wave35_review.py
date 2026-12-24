#!/usr/bin/env python3
"""اختبارات موجة 35 — مراجعة عميقة بعد 2.0.0: انتظر على مولد
متزامن، تحليل رقم الصارم بالأرقام العربية، صيغة الأرقام
العشرية الكبيرة/الصغيرة، ومفاتيح القاموس — مفسر وJava
وJVM مضيف + برامج programs9.
شغلها: python3 tests/test_wave35_review.py"""
import glob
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
from sahl_lang.interpreter import Interpreter  # noqa: E402


def run(src):
    out = io.StringIO()
    with redirect_stdout(io.StringIO()):
        Interpreter(out=out).run(src)
    return out.getvalue().splitlines()


class AwaitGuardTest(unittest.TestCase):
    def test_await_sync_generator_rejected(self):
        lines = run("""
دالة عد() { ولد 1 }
حاول { اطبع انتظر عد() } امسك e { اطبع e }
اطبع قائمة(عد())
""")
        self.assertIn("مايستناش مولد متزامن", lines[0])
        self.assertEqual(lines[1], "[1]")

    def test_await_plain_value_still_passes(self):
        self.assertEqual(run("اطبع انتظر 5\nاطبع انتظر \"أ\""),
                         ["5", "أ"])

    def test_codegen_has_sync_generator_guard(self):
        java, _app, _perms = transpile(
            "دالة عد() { ولد 1 }\nاطبع انتظر عد()")
        self.assertIn("instanceof SahlRT.Generator", java)
        self.assertIn("مايستناش مولد متزامن", java)


class NumParsingTest(unittest.TestCase):
    def test_arabic_digits_and_separators(self):
        self.assertEqual(run("""
اطبع رقم("١٢٣")
اطبع رقم("١٢٫٥")
اطبع رقم("١٬٢٣٤")
اطبع رقم(" 42 ")
اطبع رقم("+7")
اطبع رقم(".5")
اطبع رقم("1e3")
"""), ["123", "12.5", "1234", "42", "7", "0.5", "1000"])

    def test_rejects_non_decimal_forms(self):
        for bad in ("inf", "Infinity", "nan", "1_000", "0x10",
                    "0x1p4", "", "12a"):
            lines = run(
                'حاول { اطبع رقم("' + bad + '") } '
                "امسك e { اطبع e }")
            self.assertIn("مش قادر أحول", lines[0], bad)

    def test_error_message_uses_sahl_text(self):
        lines = run("""
حاول { اطبع رقم(فاضي) } امسك e { اطبع e }
حاول { اطبع رقم({"a": 1}) } امسك e { اطبع e }
حاول { اطبع رقم([1]) } امسك e { اطبع e }
""")
        self.assertIn("«فاضي»", lines[0])
        self.assertIn("«{a: 1}»", lines[1])
        self.assertIn("«[1]»", lines[2])
        for line in lines:
            self.assertNotIn("None", line)


class FloatTextTest(unittest.TestCase):
    def test_large_small_and_special(self):
        self.assertEqual(run("""
اطبع 1e20
اطبع 0.00001
اطبع 0.000001
اطبع 1e999
اطبع -1e999
اطبع 1e999 - 1e999
اطبع نص([1.5، 2.0])
"""), ["100000000000000000000", "1e-05", "1e-06", "inf",
       "-inf", "nan", "[1.5، 2]"])


class DictKeyTest(unittest.TestCase):
    def test_bool_and_composite_keys_rejected(self):
        lines = run("""
متغير س = {}
حاول { س[صح] = 1 } امسك e { اطبع e }
حاول { س[[1]] = 1 } امسك e { اطبع e }
حاول { س[{"a": 1}] = 1 } امسك e { اطبع e }
حاول { س[{1، 2}] = 1 } امسك e { اطبع e }
حاول { اطبع س[صح] } امسك e { اطبع e }
حاول { اطبع صح في س } امسك e { اطبع e }
حاول { متغير ق = {صح: 1} } امسك e { اطبع e }
اطبع طول(س)
""")
        for line in lines[:7]:
            self.assertIn("مفتاح القاموس لازم", line)
        self.assertEqual(lines[7], "0")

    def test_string_number_null_keys_still_work(self):
        self.assertEqual(run("""
متغير س = {}
س["أ"] = 1
س[1] = 2
س[1.0] = 3
س[فاضي] = 4
اطبع س
اطبع طول(س)
اطبع "أ" في س
"""), ["{أ: 1، 1: 3، فاضي: 4}", "3", "صح"])

    def test_missing_key_message_no_python_repr(self):
        lines = run(
            'حاول { اطبع {"a": 1}["b"] } امسك e { اطبع e }')
        self.assertIn("مفيش عنصر b هنا", lines[0])
        self.assertNotIn("'b'", lines[0])


MAIN_JAVA = r"""
import com.sahl.runtime.*;
import java.util.*;
public class Main {
    static String err(Runnable r) {
        try { r.run(); return "no-error"; }
        catch (RuntimeException e) { return e.getMessage(); }
    }
    public static void main(String[] args) {
        System.out.println(SahlRT.text(1e20));
        System.out.println(SahlRT.text(0.00001));
        System.out.println(SahlRT.text(Double.POSITIVE_INFINITY));
        System.out.println(SahlRT.text(Double.NaN));
        System.out.println(SahlRT.text(SahlRT.num("١٢٫٥")));
        System.out.println(SahlRT.text(SahlRT.num("١٬٢٣٤")));
        System.out.println(err(() -> SahlRT.num("Infinity")));
        System.out.println(err(() -> SahlRT.num("1_000")));
        System.out.println(err(() -> SahlRT.num(null)));
        System.out.println(err(() -> SahlRT.map(true, 1L)));
        System.out.println(err(() -> SahlRT.map(
                new ArrayList<>(List.of(1L)), 1L)));
        Map<Object, Object> m = SahlRT.map("أ", 1L, null, 4L);
        System.out.println(SahlRT.text(m));
        System.out.println(err(() -> SahlRT.get(m, true)));
        System.out.println(err(() -> SahlRT.set(m, true, 1L)));
    }
}
"""


class HostJvmTest(unittest.TestCase):
    def test_host_jvm_parity(self):
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        android = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and os.path.isfile(android)):
            self.skipTest("no host JDK/android.jar")
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "Main.java"), "w",
                      encoding="utf-8") as f:
                f.write(MAIN_JAVA)
            runtime = sorted(glob.glob(os.path.join(
                ROOT, "runtime", "com", "sahl", "runtime",
                "*.java")))
            out = os.path.join(td, "out")
            proc = subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-cp", android, "-d", out]
                + runtime + [os.path.join(td, "Main.java")],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            proc = subprocess.run(
                [os.path.join(jdk, "java"), "-cp",
                 out + os.pathsep + android, "Main"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            lines = proc.stdout.splitlines()
            self.assertEqual(lines[:6], [
                "100000000000000000000", "1e-05", "inf", "nan",
                "12.5", "1234"])
            for line in lines[6:9]:
                self.assertIn("مش قادر أحول", line)
            self.assertIn("«فاضي»", lines[8])
            for line in lines[9:11]:
                self.assertIn("مفتاح القاموس لازم", line)
            self.assertEqual(lines[11], "{أ: 1، فاضي: 4}")
            for line in lines[12:14]:
                self.assertIn("مفتاح القاموس لازم", line)


class ProgramsTest(unittest.TestCase):
    def test_programs9_exist_and_run(self):
        folder = os.path.join(ROOT, "examples", "programs9")
        files = sorted(glob.glob(os.path.join(folder, "*.sahl")))
        self.assertEqual(len(files), 5)
        for path in files:
            with open(path, encoding="utf-8") as f:
                src = f.read()
            self.assertTrue(run(src), path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
