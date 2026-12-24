"""موجة DW — مراجعة 12: ترتيب التقييم والآثار الجانبية في التعيين."""
import io
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class CompoundTargetOnceTest(unittest.TestCase):
    """الهدف المركب كان بيتقيم مرتين (قراءة وكتابة)."""

    def test_index_function_called_once(self):
        src = ("متغير ق=[10,20]\nمتغير i=0\n"
               "دالة ف() {\n i+=1\n رجع i-1\n}\n"
               "ق[ف()] += 5\nاطبع ق\nاطبع i")
        # قبل الإصلاح: [10، 15] و i=2 (قرا عنصر وكتب غيره)
        self.assertEqual(run(src), "[15، 20]\n1")

    def test_nested_index_once_each(self):
        src = ("متغير ق=[[10]]\nمتغير i=0\n"
               "دالة ف() {\n i+=1\n رجع 0\n}\n"
               "ق[ف()][ف()] += 5\nاطبع ق\nاطبع i")
        self.assertEqual(run(src), "[[15]]\n2")

    def test_member_receiver_once(self):
        src = ("صنف ص {\n متغير س=10\n}\nمتغير ص1=ص()\nمتغير i=0\n"
               "دالة ف() {\n i+=1\n رجع ص1\n}\n"
               "ف().س += 5\nاطبع ص1.س\nاطبع i")
        self.assertEqual(run(src), "15\n1")

    def test_dict_key_once_and_all_ops(self):
        for op, expected in [("+=", "15"), ("-=", "5"), ("*=", "20"),
                             ("**=", "100"), ("%=", "1"), ("//=", "3")]:
            src = ("متغير ق={\"أ\":10}\nمتغير i=0\n"
                   "دالة ف() {\n i+=1\n رجع \"أ\"\n}\n"
                   f"ق[ف()] {op} {'3' if op in ('%=','//=') else '2' if op in ('*=','**=') else '5'}\n"
                   "اطبع ق[\"أ\"]\nاطبع i")
            self.assertEqual(run(src), f"{expected}\n1", op)


class EvaluationOrderTest(unittest.TestCase):
    """ترتيب المفسر بقى زي Java المولدة: هدف، حالي، يمين."""

    def test_plain_assign_target_before_rhs(self):
        src = ("متغير ق=[10,20]\nمتغير سجل=\"\"\n"
               "دالة ج(قيمة) {\n سجل += نص(قيمة)\n رجع قيمة\n}\n"
               "ق[ج(1)] = ج(9)\nاطبع ق\nاطبع سجل")
        self.assertEqual(run(src), "[10، 9]\n19")

    def test_compound_current_before_rhs_var(self):
        # يمين بيغير المتغير نفسه: الأساس هو القيمة قبل اليمين
        src = ("متغير أ=10\nدالة ج() {\n أ=100\n رجع 5\n}\n"
               "أ += ج()\nاطبع أ")
        self.assertEqual(run(src), "15")

    def test_compound_current_before_rhs_index(self):
        src = ("متغير ق=[10]\nدالة ج() {\n ق[0]=100\n رجع 5\n}\n"
               "ق[0] += ج()\nاطبع ق")
        self.assertEqual(run(src), "[15]")

    def test_safe_assign_null_evaluates_key_and_rhs(self):
        src = ("متغير ق=فاضي\nمتغير سجل=\"\"\n"
               "دالة ج(قيمة) {\n سجل += نص(قيمة)\n رجع قيمة\n}\n"
               "ق?.[ج(0)] = ج(5)\nاطبع سجل\nاطبع ق")
        self.assertEqual(run(src), "05\nفاضي")

    def test_safe_compound_null_still_arabic_error(self):
        # زي Java المولدة حالياً (add على فاضي) — مش صامت
        with self.assertRaises(SahlError) as c:
            run("متغير ق=فاضي\nق?.س += 5")
        self.assertIn("فاضي", str(c.exception))

    def test_documented_orders_unchanged(self):
        # «في»: الحاوية الأول في المفسر وJava معاً
        src = ("متغير سجل=\"\"\n"
               "دالة ف(قيمة) {\n سجل += نص(قيمة)\n رجع قيمة\n}\n"
               "اطبع ف(1) في [ف(1)، ف(2)]\nاطبع سجل")
        self.assertEqual(run(src), "صح\n121")
        # متعدد/سلسلة: القيم الأول (مؤقتات Java) وبعدين الأهداف
        src = ("متغير ق=[0,0]\nمتغير سجل=\"\"\n"
               "دالة ف(قيمة) {\n سجل += نص(قيمة)\n رجع قيمة\n}\n"
               "ق[ف(0)]، ق[ف(1)] = ف(7)، ف(8)\nاطبع ق\nاطبع سجل")
        self.assertEqual(run(src), "[7، 8]\n7801")


class RegressionTest(unittest.TestCase):
    def test_normal_assign_and_compound(self):
        self.assertEqual(
            run("متغير ق=[1,2]\nق[0]+=10\nق[1]=7\n"
                "متغير أ=5\nأ*=3\nاطبع ق\nاطبع أ"),
            "[11، 7]\n15")
        self.assertEqual(
            run("متغير ق={}\nق[\"جديد\"]=1\nق[\"جديد\"]+=2\nاطبع ق"),
            "{جديد: 3}")
        self.assertEqual(
            run("صنف ص {\n مشترك متغير س=10\n}\nص.س+=5\nاطبع ص.س"),
            "15")
        self.assertEqual(
            run("متغير ق=[10]\nاطبع ق[0]++\nاطبع ق"),
            "10\n[11]")

    def test_const_field_compound_rejected(self):
        with self.assertRaises(SahlError):
            run("صنف ص {\n ثابت س=10\n}\nمتغير ص1=ص()\nص1.س+=1")


class FuzzTest(unittest.TestCase):
    def test_random_compound_index_once(self):
        rng = random.Random(20261224)
        for _ in range(30):
            n = rng.randint(2, 8)
            vals = [rng.randint(0, 50) for _ in range(n)]
            idx = rng.randrange(n)
            delta = rng.randint(1, 20)
            # دالة المفتاح بترجع idx أول مرة وغلط بعدها: أي تقييم
            # تاني كان هيكتب عنصر تاني أو يرمي بره النطاق
            src = (f"متغير ق={vals}\nمتغير i=0\n"
                   f"دالة ف() {{\n i+=1\n رجع {idx} + (i-1)*100\n}}\n"
                   f"ق[ف()] += {delta}\nاطبع ق\nاطبع i")
            expected = list(vals)
            expected[idx] += delta
            shown = "[" + "، ".join(str(v) for v in expected) + "]"
            self.assertEqual(run(src), f"{shown}\n1")


if __name__ == "__main__":
    unittest.main()
