"""موجة DL — مراجعة 11: سقوف النمو التدريجي + إكمال DD."""
import io
import os
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang import builtins as blt  # noqa: E402
from sahl_lang import interpreter as interp  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class GrowthCapTest(unittest.TestCase):
    """السقف كان على التجميع/التكرار بس؛ النمو خطوة-خطوة كان مفتوح."""

    def setUp(self):
        self._old = (interp._MAX_SEQUENCE, blt.MAX_SEQUENCE)
        interp._MAX_SEQUENCE = 5
        blt.MAX_SEQUENCE = 5

    def tearDown(self):
        interp._MAX_SEQUENCE, blt.MAX_SEQUENCE = self._old

    def test_append_list_and_set(self):
        with self.assertRaises(SahlError) as c:
            run("متغير ق=[1,2,3,4,5]\nضيف(ق,6)")
        self.assertIn("القائمة الناتجة كبيرة", str(c.exception))
        self.assertEqual(run("متغير ق=[1,2,3,4]\nضيف(ق,5)\nاطبع طول(ق)"),
                         "5")
        with self.assertRaises(SahlError) as c:
            run("متغير ط=طقم([1,2,3,4,5])\nضيف(ط,6)")
        self.assertIn("الطقم الناتج كبير", str(c.exception))
        # تكرار موجود عند السقف مش نمو — مسموح
        self.assertEqual(
            run("متغير ط=طقم([1,2,3,4,5])\nضيف(ط,5)\nاطبع طول(ط)"), "5")
        with self.assertRaises(SahlError):
            run("متغير ط=طقم([1,2,3,4,5])\nط.ضيف(6)")

    def test_dict_assign_growth(self):
        with self.assertRaises(SahlError) as c:
            run('متغير ق={"أ":1,"ب":2,"ج":3,"د":4,"ه":5}\nق["و"]=6')
        self.assertIn("القاموس الناتج كبير", str(c.exception))
        # تحديث مفتاح موجود عند السقف مسموح
        self.assertEqual(
            run('متغير ق={"أ":1,"ب":2,"ج":3,"د":4,"ه":5}\n'
                'ق["أ"]=9\nاطبع ق["أ"]'), "9")

    def test_case_expansion_method(self):
        with self.assertRaises(SahlError) as c:
            run('اطبع "ßßß".كبير()')  # 3 -> 6 > 5
        self.assertIn("النص الناتج كبير", str(c.exception))
        with self.assertRaises(SahlError):
            run('اطبع "İİİ".صغير()')
        self.assertEqual(run('اطبع "ßß".كبير()'), "SSSS")

    def test_generator_drain_cap(self):
        src = ("دالة م() { طالما صح { ولد 1 } }\n"
               "اطبع طول(قائمة(م()))")
        with self.assertRaises(SahlError) as c:
            run(src)
        self.assertIn("القائمة الناتجة كبيرة", str(c.exception))
        src2 = ("دالة م() { طالما صح { ولد 1 } }\n"
                "اطبع طول(م().الى_قائمة())")
        with self.assertRaises(SahlError):
            run(src2)
        # مولد منتهي تحت السقف شغال
        self.assertEqual(
            run("دالة م() { ولد 1\nولد 2 }\nاطبع قائمة(م())"),
            "[1، 2]")


class CaseExpansionGlobalTest(unittest.TestCase):
    def test_global_upper_lower_real_cap(self):
        with self.assertRaises(SahlError) as c:
            run('اطبع طول(كبير("ß" * 6000000))')
        self.assertIn("النص الناتج كبير", str(c.exception))
        with self.assertRaises(SahlError):
            run('اطبع طول(صغير("İ" * 6000000))')
        self.assertEqual(run('اطبع كبير("ßa")'), "SSA")


class DDCompletionTest(unittest.TestCase):
    """إكمال موجة DD: تعديلات جزئية من غير اختبار/توثيق — تتحقق هنا."""

    def test_dd_interpreter_side(self):
        self.assertEqual(run("اطبع [صح,1].مجموع()"), "2")
        self.assertEqual(run("اطبع [صح,1].متوسط()"), "1")
        self.assertEqual(run('اطبع رتب("جأب")'), "[أ، ب، ج]")
        self.assertEqual(run('اطبع اول("أب")'), "أ")
        with self.assertRaises(SahlError):
            run('اطبع مجموع(["5",1])')
        with self.assertRaises(SahlError):
            run('اطبع ["5"].مجموع()')
        self.assertEqual(run(r'اطبع قص(" أ ")'), "أ")
        self.assertEqual(run('اطبع "i".كبير()'), "I")
        # مقارنة بنقاط الترميز: 😀 (U+1F600) أكبر من � (U+FFFD)
        self.assertEqual(run(r'اطبع "😀" < "�"'), "غلط")


class FuzzTest(unittest.TestCase):
    def test_random_growth_and_case(self):
        rng = random.Random(20261224)
        old = (interp._MAX_SEQUENCE, blt.MAX_SEQUENCE)
        interp._MAX_SEQUENCE = blt.MAX_SEQUENCE = 50
        try:
            for _ in range(40):
                n = rng.randint(0, 60)
                src = (f"متغير ق=مدى({n})\nضيف(ق, 999)\n"
                       "اطبع طول(ق)")
                try:
                    self.assertEqual(run(src), str(n + 1))
                    self.assertLessEqual(n, 49)
                except SahlError as e:
                    self.assertIn("كبيرة", str(e))
                    self.assertGreaterEqual(n, 50)
                s = "".join(rng.choice("ßİaأ") for _ in range(30))
                try:
                    out = run(f'اطبع "{s}".كبير()')
                    self.assertEqual(out, s.upper())
                    self.assertLessEqual(len(s.upper()), 50)
                except SahlError:
                    self.assertGreater(len(s.upper()), 50)
        finally:
            interp._MAX_SEQUENCE, blt.MAX_SEQUENCE = old


class JavaParityTest(unittest.TestCase):
    def test_java_caps_and_dd(self):
        javac = os.path.join(ROOT, ".toolchain/jdk/bin/javac")
        java = os.path.join(ROOT, ".toolchain/jdk/bin/java")
        android = os.path.join(
            ROOT, ".toolchain/android-sdk/platforms/android-34/android.jar")
        if not all(os.path.exists(p) for p in (javac, java, android)):
            self.skipTest("JDK/android.jar مش موجودين")
        main = r'''
import com.sahl.runtime.SahlRT;
import java.util.*;
public class MainDL {
    static void show(String n, java.util.concurrent.Callable<Object> c) {
        try { System.out.println(n + "=" + SahlRT.text(c.call())); }
        catch (Throwable e) { System.out.println(n + "!" + e.getMessage()); }
    }
    public static void main(String[] args) {
        List<Object> big = new ArrayList<>(
            Collections.nCopies(10000000, (Object) 1L));
        show("appendCap", () -> SahlRT.append(big, 2L));
        show("appendOk", () -> SahlRT.append(
            new ArrayList<>(Arrays.asList(1L)), 2L));
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < 6000000; i++) sb.append('ß');
        String sharp = sb.toString();
        show("upperCap", () -> SahlRT.upper(sharp));
        show("upperOk", () -> SahlRT.upper("ßa"));
        show("lowerOk", () -> SahlRT.text(SahlRT.lower("\u0130")).length());
        show("sigma", () -> SahlRT.lower("\u039F\u03A3 \u039F\u03A3\u0391"));
        // DD: مقارنة نقاط ترميز، قص يونيكود، مجموع صارم، فرز نص
        show("cmpCp", () -> SahlRT.cmpOp("\uD83D\uDE00", "\uFFFD", "<"));
        show("trimUni", () -> SahlRT.trim("\u00A0أ\u2003"));
        show("sumBool", () -> SahlRT.sum(Arrays.asList(true, 1L)));
        show("sumStr", () -> SahlRT.sum(Arrays.asList("5", 1L)));
        show("sortStr", () -> SahlRT.sort("جأب"));
        show("firstStr", () -> SahlRT.first("أب"));
    }
}
'''
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "MainDL.java"), "w",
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
                 os.path.join(td, "MainDL.java")],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            out = subprocess.run(
                [java, "-cp", td + os.pathsep + android, "MainDL"],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(out.returncode, 0, out.stderr)
        lines = dict(
            line.split("=", 1) if "=" in line else line.split("!", 1)
            for line in out.stdout.strip().splitlines())
        self.assertIn("القائمة الناتجة كبيرة", lines["appendCap"])
        self.assertEqual(lines["appendOk"], "[1، 2]")
        self.assertIn("النص الناتج كبير", lines["upperCap"])
        self.assertEqual(lines["upperOk"], "SSA")
        self.assertEqual(lines["lowerOk"], "2")
        self.assertEqual(lines["sigma"], "ος οσα")
        self.assertEqual(lines["cmpCp"], "غلط")
        self.assertEqual(lines["trimUni"], "أ")
        self.assertEqual(lines["sumBool"], "2")
        self.assertIn("بيجمع أرقام بس", lines["sumStr"])
        self.assertEqual(lines["sortStr"], "[أ، ب، ج]")
        self.assertEqual(lines["firstStr"], "أ")


if __name__ == "__main__":
    unittest.main()
