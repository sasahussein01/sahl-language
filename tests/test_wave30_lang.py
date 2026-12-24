#!/usr/bin/env python3
"""اختبارات موجة 30 — فجوات لغوية: أعضاء مشتركة (static)، نوع طقم
(set) من الدرجة الأولى، وإكمال kwargs (جامع **خيارات + معاملات
مسماة بس بعد * أو بعد ...باقي) بتطابق مفسر/Java + برامج programs6
+ تطبيق برهان wave30-showcase + تطابق JVM مضيف. أوفلاين.
شغلها: python3 tests/test_wave30_lang.py"""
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
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402


def run(src):
    out = io.StringIO()
    with redirect_stdout(io.StringIO()):
        Interpreter(out=out).run(src)
    return out.getvalue().splitlines()


def run_err(src):
    out = io.StringIO()
    try:
        with redirect_stdout(io.StringIO()):
            Interpreter(out=out).run(src)
    except SahlError as e:
        return str(e)
    raise AssertionError("expected SahlError, got output: "
                         + out.getvalue())


COUNTER = """
صنف عداد {
  مشترك متغير العدد = 0
  مشترك ثابت الحد = 100
  متغير ق = 0
  دالة انشئ(ق) { نفسه.ق = ق عداد.العدد = عداد.العدد + 1 }
  مشترك دالة كم() { رجع عداد.العدد }
  مشترك دالة من_قيمة(ق، *، مضاعف = 2) { رجع عداد(ق * مضاعف) }
}
"""


class StaticTest(unittest.TestCase):
    def test_static_field_and_factory(self):
        self.assertEqual(run(COUNTER + """
متغير أ = عداد(5)
متغير ب = عداد.من_قيمة(10، مضاعف = 3)
اطبع عداد.كم()
اطبع ب.ق
اطبع أ.العدد
اطبع عداد.الحد
"""), ["2", "30", "2", "100"])

    def test_static_assign_and_compound(self):
        self.assertEqual(run(COUNTER + """
عداد.العدد = 7
عداد.العدد += 3
متغير أ = عداد(1)
أ.العدد += 1
اطبع عداد.العدد
"""), ["12"])

    def test_static_inheritance_writes_owner(self):
        self.assertEqual(run("""
صنف أب {
  مشترك متغير العدد = 1
  مشترك دالة كم() { رجع أب.العدد }
}
صنف ابن يرث أب {
  دالة اقرا() { رجع الأب.العدد }
}
ابن.العدد = 9
اطبع أب.العدد
اطبع ابن.كم()
اطبع ابن().اقرا()
"""), ["9", "9", "9"])

    def test_static_child_shadow(self):
        self.assertEqual(run("""
صنف أب { مشترك متغير س = 1 }
صنف ابن يرث أب { مشترك متغير س = 2 }
اطبع أب.س
اطبع ابن.س
"""), ["1", "2"])

    def test_static_const_assign_rejected(self):
        self.assertIn("ثابت", run_err(COUNTER + "عداد.الحد = 5"))
        self.assertIn("ثابت", run_err(
            COUNTER + "متغير أ = عداد(1)\nأ.الحد = 5"))

    def test_instance_member_via_class_rejected(self):
        self.assertIn("مشترك", run_err(COUNTER + "اطبع عداد.ق"))

    def test_static_top_level_rejected(self):
        self.assertIn("مشترك", run_err("مشترك دالة ف() { رجع 1 }"))

    def test_static_abstract_rejected(self):
        self.assertIn("مجرد", run_err(
            "صنف س { مشترك مجرد دالة ف() }"))

    def test_static_interface_not_inherited(self):
        self.assertEqual(run("""
واجهة أداة {
  مشترك دالة وصف() { رجع "أداة" }
  دالة شغل()
}
صنف مطرقة ينفذ أداة {
  دالة شغل() { رجع "طرق" }
}
اطبع أداة.وصف()
اطبع مطرقة().شغل()
"""), ["أداة", "طرق"])
        self.assertIn("مفيهوش", run_err("""
واجهة أداة {
  مشترك دالة وصف() { رجع "أداة" }
  دالة شغل()
}
صنف مطرقة ينفذ أداة { دالة شغل() { رجع "طرق" } }
اطبع مطرقة.وصف()
"""))

    def test_static_enum_and_data(self):
        self.assertEqual(run("""
تعداد لون {
  احمر، اخضر
  مشترك متغير العدد = 2
  مشترك دالة كم() { رجع لون.العدد }
}
اطبع لون.كم()
اطبع لون.احمر
صنف_بيانات نقطة(س = 0، ص = 0) {
  مشترك متغير صنعت = 0
  مشترك دالة صفر() { رجع نقطة(0، 0) }
}
متغير ن = نقطة.صفر()
نقطة.صنعت = 5
اطبع ن.س + نقطة.صنعت
"""), ["2", "لون.احمر", "5"])

    def test_static_async(self):
        self.assertEqual(run("""
صنف خدمة {
  مشترك غير_متزامن دالة اجلب() { رجع 42 }
}
اطبع انتظر خدمة.اجلب()
"""), ["42"])

    def test_static_reflection(self):
        self.assertEqual(run("""
استورد انعكاس
صنف عداد {
  مشترك متغير العدد = 0
  مشترك دالة كم() { رجع عداد.العدد }
  متغير ق = 0
}
اطبع معلومات_صنف(عداد)["مشتركة"]
"""), ["[العدد، كم]"])


class SetTest(unittest.TestCase):
    def test_literal_dedup_and_order(self):
        self.assertEqual(run("اطبع {1، 2، 2، 3، صح، 1.0}"),
                         ["{1، 2، 3، صح}"])

    def test_empty_set_and_dict_still_dict(self):
        self.assertEqual(run("""
اطبع طقم()
اطبع {}
اطبع نوع({1})
اطبع نوع({"أ": 1})
"""), ["طقم()", "{}", "طقم", "قاموس"])

    def test_set_ops(self):
        self.assertEqual(run("""
متغير أ = {1، 2، 3}
متغير ب = {3، 4}
اطبع أ | ب
اطبع أ & ب
اطبع أ - ب
اطبع أ ^ ب
اطبع أ + ب
اطبع {1، 2} <= أ
اطبع أ >= {1، 2}
اطبع {1} < أ
اطبع أ > {1}
اطبع {1، 9} <= أ
"""), ["{1، 2، 3، 4}", "{3}", "{1، 2}", "{1، 2، 4}",
       "{1، 2، 3، 4}", "صح", "صح", "صح", "صح", "غلط"])

    def test_set_methods(self):
        self.assertEqual(run("""
متغير ط = {1، 2}
ط.ضيف(3)
ط.ضيف(3)
اطبع ط
اطبع ط.احذف(2)
اطبع ط.احذف(9)
اطبع ط.اتحاد({5})
اطبع ط.تقاطع([1، 9])
اطبع ط.جزئي_من({1، 3، 7})
اطبع ط.يحتوي_الكل({1})
اطبع ط.الى_قائمة()
اطبع ط.طول
اطبع ط.يحتوي(3)
"""), ["{1، 2، 3}", "صح", "غلط", "{1، 3، 5}", "{1}",
       "صح", "صح", "[1، 3]", "2", "صح"])

    def test_set_contains_iterate_spread(self):
        self.assertEqual(run("""
متغير ط = {3، 1، 2}
اطبع 1 في ط
اطبع 9 مش في ط
كرر ع في ط { اطبع ع }
اطبع [...ط، 9]
اطبع {...ط، 2، 7}
"""), ["صح", "صح", "3", "1", "2", "[3، 1، 2، 9]",
       "{3، 1، 2، 7}"])

    def test_set_conversions(self):
        self.assertEqual(run("""
اطبع طقم([3، 3، 1])
اطبع طقم("أبا")
اطبع طقم({"أ": 1، "ب": 2})
اطبع قائمة({4، 5})
اطبع قائمة("أب")
اطبع set(1، 2، 2)
"""), ["{3، 1}", "{أ، ب، ا}", "{أ، ب}", "[4، 5]",
       "[أ، ب]", "{1، 2}"])

    def test_set_equality_unordered_and_assert(self):
        self.assertEqual(run("""
اطبع {1، 2} == {2، 1}
اطبع {1} == [1]
تأكد_يساوي({1، 2} | {2، 3}، {3، 2، 1})
اطبع مساواة_عميقة({1، {2}}، {{2}، 1})
"""), ["صح", "غلط", "صح"])

    def test_set_pipeline_and_type_hint(self):
        self.assertEqual(run("""
متغير ط: طقم<رقم> = {3، 1، 2}
اطبع مرتبة(ط)
اطبع حول(ط، دالة(س) { رجع س * 2 })
اطبع صفي(ط، دالة(س) { رجع س > 1 })
"""), ["[1، 2، 3]", "[6، 2، 4]", "[3، 2]"])
        self.assertIn("النوع غلط", run_err(
            'متغير ط: طقم<رقم> = {"أ"}'))

    def test_set_json_and_self_reference(self):
        self.assertEqual(run("""
استورد جيسون
اطبع الى_جيسون({1، 2})
متغير ط = {1}
ط.ضيف(ط)
اطبع ط
اطبع ط == ط
"""), ["[1, 2]", "{1، ...}", "صح"])

    def test_set_with_non_set_op_rejected(self):
        self.assertIn("طقم", run_err("اطبع {1} | [2]"))

    def test_set_compound_assign(self):
        self.assertEqual(run("""
متغير ط = {1}
ط |= {2، 1}
ط -= {1}
اطبع ط
"""), ["{2}"])


class KwargsTest(unittest.TestCase):
    def test_kwargs_collector(self):
        self.assertEqual(run("""
دالة ف(أ، *، ب = 2، **خيارات) { رجع [أ، ب، خيارات] }
اطبع ف(1، ج = 3، د = 4)
اطبع ف(1، ب = 9)
"""), ["[1، 2، {ج: 3، د: 4}]", "[1، 9، {}]"])

    def test_kwargs_after_variadic(self):
        self.assertEqual(run("""
دالة ج(أ، ...باقي، ك = 9، **خ) { رجع [أ، باقي، ك، خ] }
اطبع ج(1، 2، 3، ز = 5)
اطبع ج(1، ك = 1)
"""), ["[1، [2، 3]، 9، {ز: 5}]", "[1، []، 1، {}]"])

    def test_keyword_only_positional_rejected(self):
        self.assertIn("مسماة", run_err("""
دالة ف(أ، *، ب = 2) { رجع أ + ب }
اطبع ف(1، 5)
"""))

    def test_keyword_only_required_missing(self):
        self.assertIn("ب", run_err("""
دالة ف(أ، *، ب) { رجع أ + ب }
اطبع ف(1)
"""))

    def test_kwargs_name_itself_goes_to_dict(self):
        self.assertEqual(run("""
دالة ف(**خيارات) { رجع خيارات }
اطبع ف(خيارات = 5)
"""), ["{خيارات: 5}"])

    def test_lambda_and_fn_value_kwargs(self):
        self.assertEqual(run("""
متغير ف = دالة(أ، *، ب = 2، **خ) { رجع أ + ب + طول(خ) }
اطبع ف(1، ب = 10، ج = 5)
دالة ج(أ، *، ب) { رجع أ + ب }
متغير ح = ج
اطبع ح(1، ب = 2)
"""), ["12", "3"])

    def test_method_kwargs(self):
        self.assertEqual(run("""
صنف خدمة {
  دالة نفذ(اسم، *، مهلة = 30، **خيارات) {
    رجع اسم + ":" + نص(مهلة) + ":" + نص(طول(خيارات))
  }
}
اطبع خدمة().نفذ("جلب"، مهلة = 5، إعادة = 2)
"""), ["جلب:5:1"])

    def test_kwargs_must_be_last(self):
        self.assertIn("آخر", run_err(
            "دالة ف(**خ، أ) { رجع أ }"))


class CodegenTest(unittest.TestCase):
    SRC = COUNTER + """
تطبيق "اختبار" {
  صفحة "الرئيسية" {
    متغير أ = عداد(5)
    متغير ب = عداد.من_قيمة(10، مضاعف = 3)
    متغير ط = {1، 2، 2، 3}
    ط.ضيف(4)
    متغير ج = ط | {4، 5}
    وصف نص(عداد.كم()) + نص(ج) + نص(ب.ق)
    وصف نص({1، 2} <= ج) + نص(2 في ج) + نص(ج.طول)
  }
}
"""

    def test_codegen_static_set_kwargs(self):
        java, _app, _perms = transpile(self.SRC)
        self.assertIn("public static Object", java)
        self.assertIn("SahlRT.setLiteral", java)
        java1, _a, _p = transpile(
            'تطبيق "س" { صفحة "ر" { وصف نص({7}) } }')
        self.assertIn("SahlRT.setLiteral(7L)", java1)
        self.assertIn("SahlRT.cmpOp", java)
        self.assertIn("__sahlSetMethodCall", java)

    def test_codegen_compiles_on_host_jdk(self):
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        android = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and os.path.isfile(android)):
            self.skipTest("no host JDK/android.jar")
        java, _app, _perms = transpile(self.SRC)
        with tempfile.TemporaryDirectory() as td:
            pkg = os.path.join(td, "com", "mostafa", "sahlapp")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "MainActivity.java"), "w",
                      encoding="utf-8") as f:
                f.write(java)
            runtime = sorted(glob.glob(os.path.join(
                ROOT, "runtime", "com", "sahl", "runtime", "*.java")))
            proc = subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-cp", android, "-d", os.path.join(td, "out")]
                + runtime + [os.path.join(pkg, "MainActivity.java")],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])


MAIN_JAVA = r"""
import com.sahl.runtime.*;
import java.util.*;
public class Main {
    public static void main(String[] args) {
        Object s = SahlRT.setLiteral(1L, 2L, 2L, 3L, true, 1.0);
        System.out.println("set=" + SahlRT.text(s));
        System.out.println("empty=" + SahlRT.text(SahlRT.setOf()));
        System.out.println("union=" + SahlRT.text(
            SahlRT.bitOr(SahlRT.setOf(1L, 2L), SahlRT.setOf(2L, 3L))));
        System.out.println("inter=" + SahlRT.text(
            SahlRT.bitAnd(SahlRT.setOf(1L, 2L), SahlRT.setOf(2L, 3L))));
        System.out.println("diff=" + SahlRT.text(
            SahlRT.sub(SahlRT.setOf(1L, 2L), SahlRT.setLiteral(2L))));
        System.out.println("subset=" + SahlRT.cmpOp(
            SahlRT.setLiteral(1L), SahlRT.setOf(1L, 2L), "<="));
        System.out.println("neither=" + SahlRT.cmpOp(
            SahlRT.setOf(1L, 9L), SahlRT.setOf(1L, 2L), "<="));
        System.out.println("eq=" + SahlRT.eq(
            SahlRT.setOf(1L, 2L), SahlRT.setOf(2.0, 1L)));
        System.out.println("bool-ne=" + SahlRT.eq(
            SahlRT.setLiteral(true), SahlRT.setLiteral(1L)));
        Object t = SahlRT.setLiteral(1L);
        SahlRT.setMethod(t, "ضيف", new Object[]{t});
        System.out.println("self=" + SahlRT.text(t));
        System.out.println("type=" + SahlRT.typeOf(s));
        System.out.println("len=" + SahlRT.len(s));
        System.out.println("ALL WAVE30 HOST OK");
    }
}
"""


class JavaParityTest(unittest.TestCase):
    def test_host_jvm_set_runtime(self):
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
                ROOT, "runtime", "com", "sahl", "runtime", "*.java")))
            proc = subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-cp", android, "-d", td] + runtime
                + [os.path.join(td, "Main.java")],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            proc = subprocess.run(
                [os.path.join(jdk, "java"), "-cp",
                 td + os.pathsep + android, "Main"],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            out = proc.stdout
            for expected in ("set={1، 2، 3، صح}", "empty=طقم()",
                             "union={1، 2، 3}", "inter={2}",
                             "diff={1}", "subset=true",
                             "neither=false", "eq=true",
                             "bool-ne=false", "self={1، ...}",
                             "type=طقم", "len=4",
                             "ALL WAVE30 HOST OK"):
                self.assertIn(expected, out)


class ProgramsTest(unittest.TestCase):
    def test_programs6_all_run(self):
        files = sorted(glob.glob(
            os.path.join(ROOT, "examples", "programs6", "*.sahl")))
        self.assertGreaterEqual(len(files), 4)
        for path in files:
            with open(path, encoding="utf-8") as f:
                src = f.read()
            out = io.StringIO()
            with redirect_stdout(io.StringIO()):
                Interpreter(out=out).run(src)
            self.assertTrue(out.getvalue().strip(),
                            f"no output: {path}")

    def test_wave30_showcase_tree(self):
        proj = os.path.join(ROOT, "examples", "wave30-showcase")
        for rel in ("sahl.json", "src/main.sahl", "src/models/item.sahl",
                    "src/services/storage.sahl",
                    "src/screens/home.sahl", "tests/smoke.sahl",
                    "README.md", "AGENTS.md"):
            self.assertTrue(os.path.isfile(os.path.join(proj, rel)),
                            rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
