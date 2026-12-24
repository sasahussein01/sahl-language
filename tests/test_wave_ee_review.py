"""موجة EE — مراجعة 14: نسخ ولصق (مسافات يونيكود/تنصيص ذكي/رموز)."""
import io
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class LineEndTest(unittest.TestCase):
    """قبل EE: تعليق # بعد CR/LS/NEL كان بيبلع باقي البرنامج بصمت."""

    def test_comment_ends_at_any_line_end(self):
        for end in ("\r", "\r\n", "\u0085", "\u2028", "\u2029"):
            self.assertEqual(run(f"# تعليق{end}اطبع 1{end}اطبع 2"),
                             "1\n2", repr(end))

    def test_error_line_after_cr(self):
        with self.assertRaises(SahlError) as c:
            run("اطبع 1\rاطبع @")
        self.assertIn("سطر 2", str(c.exception))
        toks = tokenize("اطبع 1\r\nاطبع 2")
        self.assertEqual([t.line for t in toks if t.type == "PRINT"],
                         [1, 2])


class CopyPasteTest(unittest.TestCase):
    def test_unicode_spaces_and_invisible(self):
        for sp in ("\u00a0", "\u2009", "\u2007", "\u3000", "\u200b",
                   "\u200e", "\u200f", "\u061c", "\v", "\f"):
            self.assertEqual(run(f"اطبع{sp}1"), "1", repr(sp))

    def test_smart_quotes(self):
        self.assertEqual(
            run("اطبع “سلام”\nاطبع ‘أهلا’\nاطبع «مرحبا»\n"
                "اطبع „سلام“"), "سلام\nأهلا\nمرحبا\nسلام")
        self.assertEqual(
            run("متغير س=7\nاطبع “القيمة $س و ${س+1}”"),
            "القيمة 7 و 8")
        self.assertEqual(run('اطبع "${“}”}"'), "}")
        self.assertEqual(run("اطبع خام“$س”"), "$س")
        with self.assertRaises(SahlError) as c:
            run("اطبع “سلام")
        self.assertIn("مش مقفول بـ ”", str(c.exception))

    def test_math_symbols(self):
        self.assertEqual(
            run("اطبع 2×3\nاطبع 6÷2\nاطبع 5−2\nاطبع 5 – 2\n"
                "اطبع 5٪2\nلو 1≤2 { اطبع 9 }\nلو 2≥2 { اطبع 8 }\n"
                "لو 1≠2 { اطبع 7 }"),
            "6\n3\n3\n3\n1\n9\n8\n7")
        self.assertEqual(run("متغير ق=[1،2]\nاطبع […ق،3]"),
                         "[1، 2، 3]")

    def test_fullwidth(self):
        self.assertEqual(run("اطبع طول（＂سلام＂）"), "4")
        self.assertEqual(run("متغير ａｂ=5\nاطبع ab＋１．５"), "6.5")
        self.assertEqual(run("اطبع 0ｘＦＦ"), "255")
        self.assertEqual(
            run("لو 1＝＝1 { اطبع 9 }\nلو 1！＝2 { اطبع 8 }"),
            "9\n8")
        self.assertEqual(run("متغير س=فاضي\nاطبع س？？7"), "7")
        self.assertEqual(run("اطبع ＂أ＼nب＂"), "أ\nب")

    def test_string_contents_untouched(self):
        # التطبيع بره النصوص بس: المحتوى حرفي
        self.assertEqual(run('اطبع "أ\u00a0ب “سلام” 2×3"'),
                         "أ\u00a0ب “سلام” 2×3")
        self.assertEqual(run('اطبع "أ\u202eب"'), "أ\u202eب")


class BidiControlTest(unittest.TestCase):
    """Trojan Source: تحكم اتجاه بره نص/في تعليق بيترفض بوضوح."""

    def test_rejected_outside_string_and_in_comment(self):
        for src in ("اطبع \u202a1\u202c", "# \u202eتعليق\nاطبع 1",
                    "/* \u2066 */ اطبع 1", "اطبع 1\x01"):
            with self.assertRaises(SahlError) as c:
                run(src)
            self.assertIn("مش مرئي", str(c.exception), repr(src))

    def test_unknown_symbol_hint(self):
        with self.assertRaises(SahlError) as c:
            run("اطبع √9")
        self.assertIn("جذر", str(c.exception))


class ParityFuzzTest(unittest.TestCase):
    def test_copied_and_plain_same_java(self):
        from sahl_lang.codegen import transpile
        plain = 'متغير س = 2 * 3\nاطبع "سلام"'
        copied = "متغير\u00a0س\u200f=\u00a02×3\rاطبع\u00a0“سلام”"
        self.assertEqual(transpile(plain)[0], transpile(copied)[0])

    def test_random_space_insertion(self):
        rng = random.Random(20261224)
        spaces = [" ", "\u00a0", "\u2009", "\u200b", "\u200f",
                  "\u3000", "\t"]
        for _ in range(20):
            sp = lambda: rng.choice(spaces)  # noqa: E731
            src = (f"متغير{sp()}س{sp()}={sp()}6{sp()}"
                   f"اطبع{sp()}س{sp()}×{sp()}7")
            self.assertEqual(run(src), "42", repr(src))


if __name__ == "__main__":
    unittest.main()
