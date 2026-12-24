#!/usr/bin/env python3
"""اختبارات موجة BP — مراجعة تانية: إغلاق فجوة أسماء المكتبة
القياسية من غير «استورد» (كانت بتشتغل في المترجم وتقع في
المفسر — BD/BL)، حارس ReDoS للأنماط المتداخلة التكرار في
المفسر وSahlStd.java، تحقق عربي للدوال الأساسية القديمة
(تقريب بقت Math.round مش مصرفي)، وفاز ثابت.
شغلها: python3 tests/test_wave_bp_review.py"""
import io
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import sahl_lang.codegen as codegen  # noqa: E402
from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.stdlib_registry import (  # noqa: E402
    PRELUDE_MODULES, _catastrophic_pattern, make_modules)


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class PreludeTest(unittest.TestCase):
    def test_every_module_name_in_interpreter_and_codegen(self):
        # حارس انحراف: اسم وحدة جديد لازم يتربط في جداول المترجم
        # ويظهر في globals المفسر، وإلا ترجع الفجوة في اتجاه ما
        known = set()
        for key, value in vars(codegen).items():
            if isinstance(value, dict) and (
                    key == "BUILTINS" or key.endswith("_ARITY")
                    or key.endswith("_CONTAINER")):
                known |= set(value)
        globals_ = Interpreter(out=io.StringIO()).globals.vars
        modules = make_modules()
        self.assertEqual(set(PRELUDE_MODULES), set(modules))
        for mod, fns in modules.items():
            for name in fns:
                self.assertIn(name, globals_, f"{mod}.{name} مفسر")
                self.assertIn(name, known, f"{mod}.{name} مترجم")
        self.assertIn("باي", globals_)
        self.assertIn("أويلر", globals_)

    def test_stdlib_names_without_import_both_sides(self):
        cases = [
            ("اطبع جذر(144)", "12"),
            ("اطبع اكبر(3, 9, 4)", "9"),
            ("اطبع رتب([3, 1, 2])", "[1، 2، 3]"),
            ("اطبع استبدل(\"سلام\", \"ا\", \"و\")", "سلوم"),
            ("اطبع يحتوي(\"سلام\", \"لا\")", "صح"),
            ("اطبع تقريب(2.6)", "3"),
            ("اطبع حلل_جيسون(\"{\\\"a\\\": 1}\")", "{a: 1}"),
            ("متغير د = جذر\nاطبع د(25)", "5"),
        ]
        for src, want in cases:
            self.assertEqual(run(src), want, src)
            transpile(src)  # المترجم بيقبلها من غير استورد برضه
        self.assertTrue(run("اطبع باي").startswith("3.14159"))
        transpile("اطبع باي")
        # ذكاء_اصطناعي برضه مقدمة (المترجم بيربطها في STD_ARITY)
        self.assertIn("openai-compatible", run("اطبع اعداد_ذكاء({})"))
        transpile("اطبع اعداد_ذكاء({})")

    def test_import_still_works_and_shadowing(self):
        self.assertEqual(run("استورد رياضيات\nاطبع جذر(16)"), "4")
        self.assertEqual(run("متغير جذر = 5\nاطبع جذر"), "5")
        self.assertEqual(run("ثابت جذر = 5\nاطبع جذر"), "5")
        self.assertEqual(run("ثابت باي = 3\nاطبع باي"), "3")
        self.assertEqual(
            run("دالة جذر(س) { رجع س + 1 }\nاطبع جذر(1)"), "2")
        # بعد أول تعريف مستخدم الاسم بيبقى محمي زي أي اسم عادي
        with self.assertRaises(SahlError):
            run("متغير باي = 3\nثابت باي = 4")
        # باي في المترجم: ثابت افتراضي، ومتغير المستخدم بيظلله
        java, _, _ = transpile("اطبع باي")
        self.assertIn("Math.PI", java)
        java, _, _ = transpile("متغير باي = 3\nاطبع باي")
        self.assertNotIn("SahlRT.print(Math.PI)", java)


class RegexGuardTest(unittest.TestCase):
    def test_catastrophic_patterns_rejected(self):
        for pattern in ("(a+)+$", "(a*)*", "([a-z]+)*$", "(a?)+",
                        "((a)+)+", "(a{2,})+", "(?i)(a+)+"):
            self.assertTrue(_catastrophic_pattern(pattern), pattern)
            with self.assertRaises(SahlError) as ctx:
                run(f'اطبع ابحث_بنمط("{pattern}", "aaaaaaaaaaaaaaaaaaaaab")')
            self.assertIn("ReDoS", str(ctx.exception))

    def test_normal_patterns_accepted(self):
        for pattern in ("(?:ab)+", "[a+]+", "(a|b)+", "(a+)?",
                        r"\d{2,4}", "(?P<n>a)+", "(ab|cd)+",
                        r"^[^@\s]+@[^@\s]+\.[^@\s]+$"):
            self.assertFalse(_catastrophic_pattern(pattern), pattern)
        self.assertIn("abab", run('اطبع ابحث_بنمط("(?:ab)+", "abab")'))

    def test_java_guard_present(self):
        path = os.path.join(
            ROOT, "runtime", "com", "sahl", "runtime", "SahlStd.java")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        self.assertIn("catastrophicPattern", source)
        self.assertIn("ReDoS", source)


class CoreValidationTest(unittest.TestCase):
    def test_round_matches_java_math_round(self):
        self.assertEqual(run("اطبع تقريب(2.5)"), "3")
        self.assertEqual(run("اطبع تقريب(-2.5)"), "-2")
        self.assertEqual(run("اطبع تقريب(2.4)"), "2")

    def test_arabic_errors_not_english_leaks(self):
        for src in ("اطبع اكبر()", "اطبع عشوائي(5, 1)",
                    "اطبع قوة(0, -1)", "اطبع قوة(10, 400)",
                    "اطبع وصل(5)", "اطبع استبدل(\"أ\")",
                    "اطبع ارضية(\"نص\")", "اطبع متوسط()",
                    "اطبع شيل([1])"):
            with self.assertRaises(SahlError, msg=src) as ctx:
                run(src)
            message = str(ctx.exception)
            self.assertNotIn("list index", message, src)
            self.assertNotIn("empty range", message, src)
            self.assertNotIn("Numerical result", message, src)

    def test_hash_equals_arabic_text(self):
        self.assertEqual(run('اطبع قارن_بصمة("أ", "أ")'), "صح")
        self.assertEqual(run('اطبع قارن_بصمة("أ", "ب")'), "غلط")


class FuzzTest(unittest.TestCase):
    def test_parser_token_soup(self):
        rng = random.Random(20261224)
        toks = ["متغير", "ثابت", "دالة", "اذا", "والا", "كرر", "في",
                "اطبع", "رجع", "حاول", "امسك", "صنف", "تطبيق",
                "بطاقة", "زر", "س", "ص", "1", "2.5", '"نص"', "صح",
                "فاضي", "+", "-", "*", "/", "%", "^", "==", "!=",
                "<", ">", "(", ")", "{", "}", "[", "]", "،", ":",
                ".", "=", "استورد", "رياضيات", "جذر", "باي", "\n"]
        for _ in range(600):
            src = " ".join(rng.choice(toks)
                           for _ in range(rng.randint(1, 40)))
            try:
                Parser(tokenize(src)).parse()
            except (SahlError, RecursionError):
                pass

    def test_prelude_arg_fuzz_only_sahl_errors(self):
        modules = make_modules()
        weird = [None, True, False, 0, -1, 1.5, float("inf"),
                 float("nan"), "", "نص", [], [1, "أ", None], {},
                 10 ** 30]
        for mod in ("رياضيات", "نصوص", "قوائم", "جيسون", "تعبيرات",
                    "تشفير", "تصميم", "محادثة"):
            for name, fn in modules[mod].items():
                for value in weird:
                    for args in ([value], [value, value],
                                 [value, value, value], []):
                        try:
                            fn(list(args), 1)
                        except SahlError:
                            pass
                        except BaseException as exc:  # noqa: BLE001
                            self.fail(
                                f"{mod}.{name}{args!r} -> "
                                f"{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
