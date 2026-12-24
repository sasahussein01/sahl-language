#!/usr/bin/env python3
"""اختبارات موجة M — مراجعة/مترجم/قلب اللغة:
تفكيك عند التعيين (متداخل/قاموس/عناصر/باقي) وتعيين متسلسل
بالمفسر وJava، تعليق كتلة متداخل ونص خام وفواصل عربية وهروب
\\x/\\U، استرداد أخطاء تحليل متعددة، تشخيصات مراجعة M001..M023
وفرض الأخطاء المؤكدة دلالياً، محسن طي ثوابت بمساواة دلالات،
مقاييس، منسق/مدقق/أمر review.
شغلها: python3 tests/test_wave_m.py"""
import glob
import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang import SahlError  # noqa: E402
from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.semantic import analyze  # noqa: E402
from sahl_lang.tools import format_source, lint_source  # noqa: E402
from sahl_lang.wave_m import (CODES, Diagnostic, fold_expr,  # noqa: E402
                              fold_stmts, format_diagnostic,
                              review_report, review_source,
                              source_metrics)


def run(src):
    out = io.StringIO()
    with redirect_stdout(io.StringIO()):
        Interpreter(out=out).run(src)
    return out.getvalue().splitlines()


def codes(src):
    return [d.code for d in review_source(src)]


class PatternAssignTest(unittest.TestCase):
    def test_swap_and_nested_and_rest(self):
        self.assertEqual(run(
            "متغير أ=1\nمتغير ب=2\n[أ، ب]=[ب، أ]\nاطبع أ\nاطبع ب"),
            ["2", "1"])
        self.assertEqual(run(
            "متغير س\nمتغير ص\nمتغير باقي\n"
            "[س، [ص، _]، ...باقي]=[10، [20، 30]، 40، 50]\n"
            "اطبع س+ص\nاطبع باقي"), ["30", "[40، 50]"])

    def test_dict_and_index_targets(self):
        self.assertEqual(run(
            "متغير اسم\nمتغير عمر\n"
            "{اسم، عمر}={\"اسم\": \"مصطفى\"، \"عمر\": 20}\n"
            "اطبع اسم\nاطبع عمر"), ["مصطفى", "20"])
        self.assertEqual(run(
            "متغير س\n{اسم: س}={\"اسم\": \"أ\"}\nاطبع س"), ["أ"])
        self.assertEqual(run(
            "متغير ق=[1،2،3]\n[ق[2]، ق[0]]=[ق[0]، ق[2]]\nاطبع ق"),
            ["[3، 2، 1]"])

    def test_chain_assign_evaluates_once(self):
        self.assertEqual(run(
            "متغير عداد=0\n"
            "دالة قيمة(){عداد+=1\nرجع 7}\n"
            "متغير أ\nمتغير ب\nأ = ب = قيمة()\n"
            "اطبع أ+ب\nاطبع عداد"), ["14", "1"])
        self.assertEqual(run(
            "متغير ق=[0،0]\nمتغير أ\nأ = ق[1] = 9\nاطبع أ\nاطبع ق"),
            ["9", "[0، 9]"])

    def test_pattern_errors(self):
        for src, needle in [
                ("ثابت س=1\n[س]=[2]", "ثابت"),
                ("متغير أ\n[أ]=[1،2]", "بالظبط"),
                ("متغير أ\n{مفقود: أ}={\"موجود\": 1}", "مفيش مفتاح"),
                ("[1، 2]=[3، 4]", "هدف التفكيك"),
                ("متغير أ\nأ = 5 = 6", "المتسلسل"),
                ("متغير أ\nمتغير ب\n[...أ، ب]=[1،2]", "آخر عنصر")]:
            with self.assertRaises(SahlError) as ctx:
                run(src)
            self.assertIn(needle, str(ctx.exception), src)

    def test_codegen_pattern_and_chain(self):
        java, _app, _perms = transpile(
            "متغير أ=1\nمتغير ب=2\n[أ، ب]=[ب، أ]\n"
            "متغير س\n{اسم: س}={\"اسم\": \"أ\"}\n"
            "متغير م\nمتغير ن\nم = ن = 7\nاطبع أ+م")
        self.assertIn("destructureList", java)
        self.assertIn("requireMap", java)
        self.assertIn("__chainValue", java)
        self.assertIn("__patternValue", java)

    def test_list_dict_exprs_still_work(self):
        self.assertEqual(run("اطبع [1،2]"), ["[1، 2]"])
        self.assertEqual(run("متغير د={\"أ\":1}\nاطبع د"), ["{أ: 1}"])


class LexerWaveMTest(unittest.TestCase):
    def test_block_comments(self):
        self.assertEqual(run("/* تعليق */ اطبع 1"), ["1"])
        self.assertEqual(run("اطبع 1 /* وسط */ + 2"), ["3"])
        self.assertEqual(run("/* أ /* ب */ ج */ اطبع 3"), ["3"])
        self.assertEqual(run("/* سطر\nسطر */\nاطبع 4"), ["4"])
        with self.assertRaises(SahlError) as ctx:
            run("/* مش مقفول")
        self.assertIn("مش مقفول", str(ctx.exception))

    def test_raw_strings(self):
        self.assertEqual(run(r'اطبع r"a\nb $س"'), [r"a\nb $س"])
        self.assertEqual(run(r'اطبع خام"مسار\ملف"'), [r"مسار\ملف"])
        self.assertEqual(run(r'اطبع r"""سطر\nتاني"""'),
                         [r"سطر\nتاني"])
        self.assertEqual(run("متغير r = 5\nاطبع r"), ["5"])

    def test_arabic_separators_and_escapes(self):
        self.assertEqual(run("اطبع ١٫٥"), ["1.5"])
        self.assertEqual(run("اطبع 1٬000٬000"), ["1000000"])
        self.assertEqual(run("اطبع ٫٥"), ["0.5"])
        self.assertEqual(run(r'اطبع "a\x41b"'), ["aAb"])
        self.assertEqual(run(r'اطبع "\U0001F600"'), ["\U0001F600"])
        for src in (r'اطبع "\x4"', r'اطبع "\U00110000"',
                    r'اطبع "\Ud8000000"'):
            with self.assertRaises(SahlError, msg=src):
                run(src)

    def test_formatter_preserves_block_comment_and_raw(self):
        src = ('/* تعليق { { {\nلسه تعليق } */\nاطبع 1\n'
               'متغير س = r"a{b}c"\nاطبع س\n'
               'متغير ص = خام"مسار\\ملف"\nاطبع ص\n')
        formatted = format_source(src)
        self.assertEqual(format_source(formatted), formatted)
        self.assertEqual(run(formatted), run(src))
        self.assertIn('r"a{b}c"', formatted)


class ParserRecoveryTest(unittest.TestCase):
    def test_multiple_syntax_errors(self):
        src = "متغير = 5\nاطبع 1\nدالة ({\nاطبع 2\nلو { اطبع 3"
        stmts, errors = Parser(tokenize(src)).parse_recover()
        self.assertGreaterEqual(len(errors), 2)
        diags = review_source(src)
        self.assertGreaterEqual(
            sum(1 for d in diags if d.code == "M000"), 2)

    def test_recover_never_hangs_on_garbage(self):
        for src in ("}}}}", "((((((", "متغير متغير متغير",
                    "[أ، = =", "دالة دالة دالة"):
            stmts, errors = Parser(tokenize(src)).parse_recover()
            self.assertTrue(errors or stmts, src)


class ReviewTest(unittest.TestCase):
    def test_error_codes(self):
        self.assertIn("M001", codes('متغير ق={"أ":1، "أ":2}'))
        self.assertIn("M002", codes(
            "طابق 1 {حالة 1 {اطبع 1} حالة 1 {اطبع 2}}"))
        self.assertIn("M003", codes(
            "طابق 1 {حالة _ {اطبع 0} حالة 1 {اطبع 1}}"))
        self.assertIn("M005", codes("اطبع 1/0"))
        self.assertIn("M007", codes('اطبع 1 < "أ"'))
        self.assertIn("M007", codes('اطبع -"أ"'))
        self.assertIn("M008", codes(
            "دالة ف(): نص {رجع 5}\nاطبع ف()"))
        self.assertIn("M008", codes(
            "دالة ف(): رقم {رجع فاضي}\nاطبع ف()"))

    def test_warning_and_info_codes(self):
        self.assertIn("M004", codes("متغير س=1\nس=س\nاطبع س"))
        self.assertIn("M006", codes("متغير س=انتظر 5\nاطبع س"))
        self.assertIn("M010", codes("اطبع اسم_مش_موجود_خالص"))
        self.assertIn("M011", codes("لو 5 {اطبع 1}"))
        self.assertIn("M012", codes(
            'حاول {ارمي "x"} امسك ه {}'))
        self.assertIn("M013", codes("ارمي فاضي"))
        self.assertIn("M015", codes(
            "كرر س من 1 الى 3 {س = 9\nاطبع س}"))
        self.assertIn("M017", codes("متغير أ\n[أ، أ]=[1،2]"))
        self.assertIn("M019", codes("متغير س=1\nاطبع س == فاضي"))
        self.assertIn("M020", codes(
            "دالة ف(){رجع 1\nاطبع 2}\nاطبع ف()"))
        self.assertIn("M021", codes(
            "دالة ف(س){متغير ص=1\nرجع س}\nاطبع ف(2)"))
        self.assertIn("M023", codes("لو صح {اطبع 1} ولا {اطبع 2}"))

    def test_unknown_name_suggestion_and_known_names(self):
        diags = review_source("متغير العداد=1\nاطبع العدادد")
        unknown = [d for d in diags if d.code == "M010"]
        self.assertTrue(unknown)
        self.assertIn("قصدك", unknown[0].message)
        # مدمجات ومكتبة قياسية وأسماء معلنة مش مجهولة
        self.assertNotIn("M010", codes(
            "استورد رياضيات\nاطبع جذر(9) + طول(\"أب\")"))

    def test_override_arity(self):
        self.assertIn("M009", codes(
            "صنف أ {دالة ف(س){رجع س}}\n"
            "صنف ب يرث أ {دالة ف(){رجع 1}}"))
        self.assertNotIn("M009", codes(
            "صنف أ {دالة ف(س){رجع س}}\n"
            "صنف ب يرث أ {دالة ف(س، ص=2){رجع س+ص}}"))

    def test_semantic_enforces_only_confirmed_errors(self):
        for src in ('متغير ق={"أ":1، "أ":2}', "اطبع 1/0",
                    'اطبع 1 < "أ"',
                    "طابق 1 {حالة _ {اطبع 0} حالة 1 {اطبع 1}}"):
            errors = analyze(Parser(tokenize(src)).parse())
            self.assertTrue(errors, src)
        # تحذيرات المراجعة مابتمنعش البناء
        for src in ("متغير س=1\nس=س\nاطبع س", "لو 5 {اطبع 1}"):
            errors = analyze(Parser(tokenize(src)).parse())
            self.assertEqual(errors, [], src)

    def test_report_and_format(self):
        report = review_report('متغير ق={"أ":1، "أ":2}\nاطبع ق\n',
                               filename="x.sahl")
        self.assertFalse(report["ok"])
        self.assertEqual(report["counts"]["error"], 1)
        json.dumps(report, ensure_ascii=False)
        text = format_diagnostic(
            "اطبع 1\nاطبع 2\n",
            Diagnostic("M010", "warning", 2, "رسالة", column=6))
        self.assertIn("2 | اطبع 2", text)
        self.assertIn("^", text)
        self.assertTrue(all(code in CODES for code in
                            ("M001", "M010", "M023")))

    def test_metrics(self):
        metrics = source_metrics(
            "دالة ف(س){لو س>0 {رجع 1} ولا {رجع 0}}\nاطبع ف(1)\n")
        self.assertTrue(metrics["parse_ok"])
        self.assertEqual(metrics["functions"], 1)
        self.assertGreaterEqual(
            metrics["most_complex_function"]["complexity"], 2)
        self.assertFalse(source_metrics("دالة ({")["parse_ok"])

    def test_lint_integration_no_duplicates(self):
        issues = lint_source('متغير ق={"أ":1، "أ":2}\nاطبع 1/0\n')
        found = [i.code for i in issues]
        self.assertIn("M001", found)
        self.assertEqual(found.count("S020"), 1)
        self.assertNotIn("M005", found)


class OptimizerTest(unittest.TestCase):
    def assert_fold_same(self, src):
        stmts = Parser(tokenize(src)).parse()
        folded, _count = fold_stmts(stmts)
        self.assertEqual(run(src), self._run_stmts(folded), src)
        return folded

    def _run_stmts(self, stmts):
        out = io.StringIO()
        interp = Interpreter(out=out)
        try:
            with redirect_stdout(io.StringIO()):
                interp.exec_block(stmts, interp.globals)
        except SahlError as exc:
            return [f"ERR:{exc.msg}"]
        return out.getvalue().splitlines()

    def test_fold_arithmetic_and_logic(self):
        folded = self.assert_fold_same("اطبع 1 + 2 * 3")
        self.assertEqual(folded[0][1][0][:2], ("num", 7))
        self.assert_fold_same("اطبع غلط و مجهول()")
        self.assert_fold_same("اطبع صح او مجهول()")
        self.assert_fold_same("اطبع فاضي ؟: 5")
        self.assert_fold_same("اطبع صح ؟ 1 : مجهول()")
        self.assert_fold_same('اطبع "أ" + 1 + صح')
        self.assert_fold_same("اطبع [1] + [2، 3]")
        self.assert_fold_same('اطبع "ab" * 3')
        self.assert_fold_same("اطبع 2 في [1، 2، 3]")
        self.assert_fold_same("اطبع غلط ^ صح")
        self.assert_fold_same("اطبع 1 == صح")
        self.assert_fold_same('متغير س=3\nاطبع "قيمة ${1+2} و $س"')

    def test_fold_never_folds_errors(self):
        for src in ("اطبع 1/0", "اطبع 5 % 0", "اطبع (-2) ** 0.5",
                    'اطبع 1 < "أ"', 'اطبع -"أ"'):
            stmts = Parser(tokenize(src)).parse()
            folded, _n = fold_stmts(stmts)
            self.assertEqual(self._run_stmts(stmts),
                             self._run_stmts(folded), src)
            self.assertTrue(
                self._run_stmts(folded)[0].startswith("ERR:"), src)

    def test_fold_does_not_mutate_original(self):
        stmts = Parser(tokenize("اطبع 1 + 2")).parse()
        before = repr(stmts)
        fold_stmts(stmts)
        self.assertEqual(repr(stmts), before)
        node, count = fold_expr(stmts[0][1][0])
        self.assertEqual((node[0], node[1], count), ("num", 3, 1))


class ExamplesAndCliTest(unittest.TestCase):
    def test_wave_m_examples_run_and_review_clean(self):
        files = sorted(glob.glob(os.path.join(
            ROOT, "examples", "programs-waveM", "*.sahl")))
        self.assertGreaterEqual(len(files), 3)
        for path in files:
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            run(src)
            errors = [d for d in review_source(src)
                      if d.severity == "error"]
            self.assertEqual(errors, [], path)
            transpile(src)

    def test_review_cli(self):
        path = os.path.join(ROOT, "examples", "programs-waveM",
                            "03-review-clean.sahl")
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sahlc.py"),
             "review", path, "--json"],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(report["command"], "review")


if __name__ == "__main__":
    unittest.main(verbosity=2)
