#!/usr/bin/env python3
"""اختبارات موجة CW — مراجعة ثامنة فاز/أمان/تفاضلي:
تربيع عدد 512 رقم كان بينمو بلا سقف وبيوقع ValueError إنجليزي
خام من الطباعة (حد تحويل Python النصي)، والمسار السريع
والإسناد المركب كانوا بيعدوا أي فحص، وJava ++ كان بيلف
سالب عند الفيض، وشريحة inf كانت بتتلجم بصمت، والقوائم
المتداخلة العميقة كانت StackOverflow في نص/مساواة/مقارنة.
شغلها: python3 tests/test_wave_cw_review.py"""
import io
import os
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.builtins import to_text  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402

BIG = "9" * 512


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class BigIntCapTest(unittest.TestCase):
    def test_squaring_capped_arabic_not_english_crash(self):
        for src in (
                f"متغير س = {BIG}\nكرر i من 1 الى 4 {{ س = س * س }}\nاطبع س",
                f"متغير س = {BIG}\nس *= س\nس *= س\nس *= س\nاطبع س",
                "اطبع (1 << 4096) << 4096",
                "اطبع 2 ** (10 ** 300)"):
            with self.assertRaises(SahlError, msg=src[:40]) as ctx:
                run(src)
            self.assertIn("كبير قوي", str(ctx.exception), src[:40])
            self.assertNotIn("Exceeds", str(ctx.exception))
        # تحت السقف لسه دقيق بالكامل
        self.assertEqual(
            run(f"متغير س = {BIG}\nكرر i من 1 الى 2 "
                "{ س = س * س }\nاطبع طول(نص(س))"), "2048")
        self.assertEqual(run("اطبع طول(نص(1 << 4096))"), "1234")

    def test_huge_int_text_and_num_no_english_leak(self):
        # قيمة ضخمة من بره الحساب (مكتبة): عرض عربي مش كراش
        self.assertIn("رقم صحيح ضخم", to_text(10 ** 5000))
        self.assertEqual(
            run(f"متغير س = {BIG}\nكرر i من 1 الى 2 "
                "{ س = س * س }\nاطبع رقم(س)"), "inf")
        with self.assertRaises(SahlError) as ctx:
            run('اطبع "abc"[0:1e999]')
        self.assertIn("حدود الشريحة", str(ctx.exception))

    def test_bigint_ops_fuzz_only_sahl_errors(self):
        rng = random.Random(20261224)
        atoms = ["0", "2", "-3", "1e100", "1e999", "(1 << 4096)",
                 f"({BIG})", '"5"', "صح", "فاضي", "[1]"]
        for _ in range(200):
            op = rng.choice(["+", "-", "*", "**", "<<", ">>", "&",
                             "/", "//", "%", "<", "=="])
            src = f"اطبع {rng.choice(atoms)} {op} {rng.choice(atoms)}"
            try:
                run(src)
            except SahlError as e:
                self.assertNotIn("Exceeds", str(e), src)
                self.assertNotIn("too large", str(e), src)


class JavaParityTest(unittest.TestCase):
    def test_java_inc_slice_deep_guards(self):
        javac = os.path.join(ROOT, ".toolchain/jdk/bin/javac")
        java = os.path.join(ROOT, ".toolchain/jdk/bin/java")
        android = os.path.join(
            ROOT,
            ".toolchain/android-sdk/platforms/android-34/android.jar")
        if not all(os.path.exists(p) for p in (javac, java, android)):
            self.skipTest("JDK/android.jar مش موجودين")
        main = r'''
import com.sahl.runtime.SahlRT;
import java.util.ArrayList;
import java.util.List;
public class MainCW {
    static void show(String n,
            java.util.concurrent.Callable<Object> c) {
        try { System.out.println(n + "=" + SahlRT.text(c.call())); }
        catch (Exception e) {
            System.out.println(n + "!" + e.getMessage()); }
    }
    static List<Object> deep(int n) {
        List<Object> cur = new ArrayList<>(); cur.add(1L);
        for (int i = 0; i < n; i++) {
            List<Object> next = new ArrayList<>();
            next.add(cur); cur = next;
        }
        return cur;
    }
    public static void main(String[] args) {
        show("incMax", () -> SahlRT.inc(Long.MAX_VALUE, 1L));
        show("incBackMin",
            () -> SahlRT.incBack(Long.MIN_VALUE, 1L));
        show("incOk", () -> SahlRT.inc(5L, 1L));
        show("sliceInf", () -> SahlRT.slice("abc", 0L,
            Double.POSITIVE_INFINITY, null));
        show("sliceOk", () -> SahlRT.slice("abc", 0L, 2L, null));
        show("deepText", () -> SahlRT.text(deep(600)));
        show("deepEq", () -> SahlRT.eq(deep(600), deep(600)));
        show("deepCmp", () -> SahlRT.cmpOp(deep(600), deep(600), "<"));
        show("deepOk", () -> SahlRT.eq(deep(50), deep(50)));
        show("textOk", () -> SahlRT.text(deep(50)).length());
    }
}
'''
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "MainCW.java"), "w",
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
                 os.path.join(td, "MainCW.java")],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            out = subprocess.run(
                [java, "-cp", td + os.pathsep + android, "MainCW"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
        lines = dict(
            line.split("=", 1) if "=" in line else line.split("!", 1)
            for line in out.stdout.strip().splitlines())
        # فيض ++/--: تقريب double زي + بدل لف سالب صامت
        self.assertFalse(lines["incMax"].startswith("-"), lines)
        self.assertFalse(lines["incBackMin"].startswith("9223"), lines)
        self.assertEqual(lines["incOk"], "6")
        self.assertIn("حدود الشريحة", lines["sliceInf"])
        self.assertEqual(lines["sliceOk"], "ab")
        for name in ("deepText", "deepEq", "deepCmp"):
            self.assertIn("التداخل عميق قوي", lines[name], name)
        self.assertEqual(lines["deepOk"], "صح")
        self.assertEqual(lines["textOk"], "103")


if __name__ == "__main__":
    unittest.main(verbosity=2)
