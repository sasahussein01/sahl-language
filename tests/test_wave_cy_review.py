#!/usr/bin/env python3
"""اختبارات موجة CY — مراجعة تاسعة فاز/أمان/تفاضلي:
بدائل متداخلة (a|a)+/(a|aa)+ كانت بتعدي حارس ReDoS وبتجمد
على 30 حرف، وبادئة (?: كانت بتاكل محتوى المجموعة فـ(?:a+)+
بيعدي، والجيسون كان مختلف بين المفسر وJava: NaN/Infinity
بيتقبلوا وبيتولدوا في المفسر بس، وعدد 5000 رقم بيوقع إنجليزي
خام في المفسر وبيبقى inf بصمت في Java، وJava بيقبل 0123/1./.5
وبيقع StackOverflow على تداخل عميق/مرجع ذاتي.
شغلها: python3 tests/test_wave_cy_review.py"""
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


class RegexAlternationTest(unittest.TestCase):
    def test_overlapping_alternation_rejected_fast(self):
        bad = ["(a|a)+$", "(a|aa)+$", "(aa|a)+$", "([a]|a)+$",
               "((a|a))+$", "(?:a|a)+$", "(?:a+)+$", "(a|a)*$",
               "(a|a){2,}$", "(\\\\w|a)+$", "([a-z]|a)+$",
               "(?i:a|a)+$", "(a|b|a)+$"]
        for pat in bad:
            src = f'اطبع طابق_نمط("{pat}", "' + "a" * 30 + '!")'
            with self.assertRaises(SahlError, msg=pat) as ctx:
                run(src)
            self.assertIn("ReDoS", str(ctx.exception), pat)
        # بدائل منفصلة لسه شغالة
        self.assertEqual(
            run('اطبع طابق_نمط("(a|b)+$", "abab")'), "صح")
        self.assertEqual(
            run('اطبع طابق_نمط("(ab|ac)+$", "abac")'), "صح")
        self.assertEqual(
            run('اطبع طابق_نمط("(foo|bar)+$", "foobar")'), "صح")
        self.assertEqual(
            run('اطبع طابق_نمط("(aa|aa)+$", "aaaa")'), "صح")


class JsonParityTest(unittest.TestCase):
    def test_json_strict_arabic_both_sides(self):
        for src, needle in (
                ('اطبع حلل_جيسون("NaN")', "مش جيسون صالح"),
                ('اطبع حلل_جيسون("Infinity")', "مش جيسون صالح"),
                ('اطبع حلل_جيسون("-Infinity")', "مش جيسون صالح"),
                ("اطبع الى_جيسون(1e999)", "مش قادرة تحول الرقم"),
                ("اطبع الى_جيسون([1e999 - 1e999])",
                 "مش قادرة تحول الرقم"),
                ('اطبع حلل_جيسون("' + "9" * 5000 + '")', "308"),
                ('اطبع حلل_جيسون("0123")', "نص جيسون غلط"),
                ('اطبع حلل_جيسون("{ناقص")', "نص جيسون غلط"),
                ('اطبع حلل_جيسون("' + "[" * 600 + "]" * 600 + '")',
                 "التداخل عميق قوي"),
                ('متغير ق = {}\nق["س"] = ق\nاطبع الى_جيسون(ق)',
                 "التداخل عميق قوي")):
            with self.assertRaises(SahlError, msg=src[:40]) as ctx:
                run(src)
            self.assertIn(needle, str(ctx.exception), src[:40])
            for leak in ("Exceeds", "Extra data", "Expecting"):
                self.assertNotIn(leak, str(ctx.exception), src[:40])
        self.assertEqual(run('اطبع هل_جيسون("NaN")'), "غلط")
        self.assertEqual(run('اطبع هل_جيسون("{\\"أ\\": 1}")'), "صح")
        self.assertEqual(run('اطبع حلل_جيسون("1.5e3")'), "1500")
        self.assertEqual(
            run('اطبع الى_جيسون({"أ": [1, صح، فاضي]})'),
            '{"أ": [1, true, null]}')

    def test_json_regex_fuzz_only_sahl_errors(self):
        rng = random.Random(20261224)
        pieces = ['{', '}', '[', ']', '"أ"', '1', 'NaN', 'Infinity',
                  ':', ',', 'true', 'null', '"', '\\u00', '9' * 400,
                  '1e999', '-', '.5', '0123']
        for _ in range(120):
            text = "".join(rng.choice(pieces)
                           for _ in range(rng.randint(1, 8)))
            src = 'اطبع حلل_جيسون("' + text.replace(
                "\\", "\\\\").replace('"', '\\"') + '")'
            try:
                run(src)
            except SahlError as e:
                self.assertNotIn("Exceeds", str(e), src)
                self.assertNotIn("Expecting", str(e), src)
        frags = ["a", "b", "|", "(", ")", "+", "*", "?", "[a]",
                 "(?:", "{2,}", r"\w", ".", "$", "^"]
        for _ in range(120):
            pat = "".join(rng.choice(frags)
                          for _ in range(rng.randint(1, 7)))
            src = ('اطبع طابق_نمط("' + pat.replace("\\", "\\\\")
                   + '", "aab!")')
            try:
                run(src)
            except SahlError:
                pass  # أي خطأ سهل مقبول؛ المهم مفيش تجميد/تسريب


class JavaParityTest(unittest.TestCase):
    def test_java_regex_json_guards(self):
        javac = os.path.join(ROOT, ".toolchain/jdk/bin/javac")
        java = os.path.join(ROOT, ".toolchain/jdk/bin/java")
        android = os.path.join(
            ROOT,
            ".toolchain/android-sdk/platforms/android-34/android.jar")
        if not all(os.path.exists(p) for p in (javac, java, android)):
            self.skipTest("JDK/android.jar مش موجودين")
        main = r'''
import com.sahl.runtime.SahlRT;
import com.sahl.runtime.SahlStd;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
public class MainCY {
    static void show(String n,
            java.util.concurrent.Callable<Object> c) {
        try { System.out.println(n + "=" + SahlRT.text(c.call())); }
        catch (Throwable e) {
            System.out.println(n + "!" + e.getMessage()); }
    }
    public static void main(String[] args) {
        String a30 = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa!";
        show("altAA", () -> SahlStd.regexMatch("(a|a)+$", a30));
        show("altPrefix", () -> SahlStd.regexMatch("(a|aa)+$", a30));
        show("altNonCap", () -> SahlStd.regexMatch("(?:a+)+$", a30));
        show("altOk", () -> SahlStd.regexMatch("(a|b)+$", "abab"));
        show("jsonNaN", () -> SahlStd.jsonParse("NaN"));
        show("jsonLead0", () -> SahlStd.jsonParse("0123"));
        show("jsonDot5", () -> SahlStd.jsonParse(".5"));
        show("jsonTrailDot", () -> SahlStd.jsonParse("1."));
        StringBuilder big = new StringBuilder();
        for (int i = 0; i < 5000; i++) big.append('9');
        show("jsonBigInt", () -> SahlStd.jsonParse(big.toString()));
        StringBuilder deep = new StringBuilder();
        for (int i = 0; i < 600; i++) deep.append('[');
        for (int i = 0; i < 600; i++) deep.append(']');
        show("jsonDeep", () -> SahlStd.jsonParse(deep.toString()));
        show("jsonOk", () -> SahlStd.jsonParse("1.5e3"));
        show("jsonInfOut",
            () -> SahlStd.jsonStringify(Double.POSITIVE_INFINITY));
        Map<String, Object> self = new LinkedHashMap<>();
        self.put("س", self);
        show("jsonSelfRef", () -> SahlStd.jsonStringify(self));
        List<Object> nested = new ArrayList<>();
        List<Object> cur = nested;
        for (int i = 0; i < 600; i++) {
            List<Object> next = new ArrayList<>();
            cur.add(next); cur = next;
        }
        show("jsonDeepOut", () -> SahlStd.jsonStringify(nested));
        show("jsonOutOk", () -> SahlStd.jsonStringify(
            new ArrayList<>(java.util.Arrays.asList(1L, true, null))));
    }
}
'''
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "MainCY.java"), "w",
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
                 os.path.join(runtime, "SahlStd.java"),
                 os.path.join(stub, "SahlSecurityConfig.java"),
                 os.path.join(td, "MainCY.java")],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            out = subprocess.run(
                [java, "-cp", td + os.pathsep + android, "MainCY"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
        lines = dict(
            line.split("=", 1) if "=" in line else line.split("!", 1)
            for line in out.stdout.strip().splitlines())
        for name in ("altAA", "altPrefix", "altNonCap"):
            self.assertIn("ReDoS", lines[name], name)
        self.assertEqual(lines["altOk"], "صح")
        for name in ("jsonNaN", "jsonLead0", "jsonDot5",
                     "jsonTrailDot"):
            self.assertIn("نص جيسون غلط", lines[name], name)
        self.assertIn("308", lines["jsonBigInt"])
        self.assertIn("التداخل عميق قوي", lines["jsonDeep"])
        self.assertEqual(lines["jsonOk"], "1500")
        self.assertIn("مش قادرة تحول الرقم", lines["jsonInfOut"])
        self.assertIn("التداخل عميق قوي", lines["jsonSelfRef"])
        self.assertIn("التداخل عميق قوي", lines["jsonDeepOut"])
        self.assertEqual(lines["jsonOutOk"], "[1, true, null]")


if __name__ == "__main__":
    unittest.main(verbosity=2)
