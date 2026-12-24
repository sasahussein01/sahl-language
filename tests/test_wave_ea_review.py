"""موجة EA — مراجعة 13: التشكيل العربي في الأسماء والكلمات."""
import io
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.lexer import normalize_ident, tokenize  # noqa: E402


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class TashkeelIdentTest(unittest.TestCase):
    """قبل EA: أي تشكيل في اسم كان «حرف مش مفهوم»."""

    def test_vocalized_and_plain_same_variable(self):
        self.assertEqual(
            run("متغير سَلام=5\nسلام=6\nاطبع سَلَام"), "6")

    def test_vocalized_keywords_and_builtin(self):
        src = ("مُتَغَيِّر العَدَد=٣\n"
               "لَوْ العَدَد فِي [١، ٢، ٣] {\n اِطْبَع طُول(\"سلام\")\n}"
               " وَالَا {\n اِطْبَع 0\n}")
        self.assertEqual(run(src), "4")
        self.assertEqual(run("اطبع صَح أَوْ غَلَط\nاطبع مِش صَح"),
                         "صح\nغلط")
        self.assertEqual(
            run("كَرِّر عَدَد مِنْ ١ إِلَى ٣ {\n اِطْبَع عَدَد\n}"),
            "1\n2\n3")

    def test_vocalized_function_class_member(self):
        src = ("دَالَّة جَمْع(أ، ب) {\n رَجِّع أ+ب\n}\n"
               "صَنْف شَخْص {\n مُتَغَيِّر الاِسْم=\"مصطفى\"\n}\n"
               "متغير ش=شخص()\nاطبع جمع(2،3)\nاطبع ش.الاسم")
        self.assertEqual(run(src), "5\nمصطفى")

    def test_interpolation_both_forms(self):
        self.assertEqual(
            run("متغير سَلام=7\nاطبع \"${سَلام+1} و $سلام\""), "8 و 7")

    def test_strings_not_stripped(self):
        # التجريد للأسماء بس: مفتاحا نص مشكّل وعادي مختلفان
        self.assertEqual(
            run("اطبع \"سَلام\"\n"
                "متغير ق={\"سَلام\":1، \"سلام\":2}\nاطبع ق"),
            "سَلام\n{سَلام: 1، سلام: 2}")


class UnicodeIdentTest(unittest.TestCase):
    def test_nfc_equivalence(self):
        # همزة مركبة (ا+ٔ) = أ، وcafé مفككة = مركبة
        self.assertEqual(run("متغير أحمد=5\nاطبع أحمد"), "5")
        self.assertEqual(run("متغير café=5\nاطبع café"), "5")

    def test_combining_and_joiners_inside_name(self):
        self.assertEqual(run("متغير سلامۖ=5\nاطبع سلامۖ"), "5")
        self.assertEqual(run("متغير कि=5\nاطبع कि"), "5")
        # ZWJ/ZWNJ والتطويل جزء من الهوية (مش بتتجرد)
        self.assertEqual(
            run("متغير أ‍ب=1\nمتغير أب=2\n"
                "متغير ســلام=3\nمتغير سلام=4\n"
                "اطبع أ‍ب\nاطبع أب\nاطبع ســلام\nاطبع سلام"),
            "1\n2\n3\n4")
        self.assertEqual(run("متغير می‌خواهم=9\nاطبع می‌خواهم"), "9")

    def test_stray_mark_arabic_error(self):
        for src in ("متغير َس=5", "اطبع 5 َ"):
            with self.assertRaises(SahlError) as c:
                run(src)
            self.assertIn("تشكيل", str(c.exception))

    def test_normalize_unit(self):
        self.assertEqual(normalize_ident("سَلَامٌ"), "سلام")
        self.assertEqual(normalize_ident("اِطْبَع"), "اطبع")
        self.assertEqual(normalize_ident("أَوْ"), "أو")
        toks = tokenize("اِطْبَع سَلام")
        self.assertEqual([(t.type, t.value) for t in toks[:2]],
                         [("PRINT", "اطبع"), ("IDENT", "سلام")])


class FuzzTest(unittest.TestCase):
    def test_random_vocalization_same_identity(self):
        rng = random.Random(20261224)
        marks = "ًٌٍَُِّْٰ"
        names = ["سلام", "عدد", "مدرسة", "كتاب", "نتيجة", "مستخدم"]
        for _ in range(30):
            name = rng.choice(names)
            def vocalize(word):
                return "".join(
                    ch + (rng.choice(marks) if rng.random() < 0.6
                          else "") for ch in word)
            value = rng.randint(0, 99)
            src = (f"متغير {vocalize(name)}={value}\n"
                   f"اطبع {vocalize(name)}")
            self.assertEqual(run(src), str(value), src)


if __name__ == "__main__":
    unittest.main()
