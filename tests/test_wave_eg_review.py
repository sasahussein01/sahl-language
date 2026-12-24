"""موجة EG — مراجعة 15: خروج التزامن المنظم (حفيد/إلغاء أب/منفصل)."""
import glob
import io
import os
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


class ScopeEscapeTest(unittest.TestCase):
    """قبل EG: اطلق/مهمة جوه ولد كانوا بيهربوا من النطاق."""

    def test_grandchild_launch_waited(self):
        self.assertEqual(run(
            'نطاق_متزامن { اطلق دالة(){ نام(20) '
            'اطلق دالة(){ نام(60) اطبع "حفيد" } اطبع "ولد" } }\n'
            'اطبع "النطاق خلص"'), "ولد\nحفيد\nالنطاق خلص")

    def test_grandchild_task_waited(self):
        self.assertEqual(run(
            'نطاق_متزامن { اطلق دالة(){ '
            'متغير م=مهمة(دالة(){ نام(50) اطبع "حفيد" }) } }\n'
            'اطبع "النطاق خلص"'), "حفيد\nالنطاق خلص")

    def test_launch_inside_generator_waited(self):
        self.assertEqual(run(
            'دالة مولد() { اطلق دالة(){ نام(40) اطبع "من مولد" } '
            'ولد 1 }\n'
            'نطاق_متزامن { كرر ق في مولد() { اطبع ق } }\n'
            'اطبع "النطاق خلص"'), "1\nمن مولد\nالنطاق خلص")

    def test_parent_cancel_reaches_child(self):
        out = run(
            'متغير أب=مهمة(دالة(){ مهمة(دالة(){ حاول { نام(300) '
            'اطبع "ابن كمل" } اخيرا { اطبع "ابن نضف" } }) '
            'نام(300) })\nنام(40)\nأب.الغ()\n'
            'حاول { أب.انتظر() } امسك ه { اطبع ه }\n'
            'نام(120)\nاطبع "تم"')
        self.assertIn("ابن نضف", out)
        self.assertNotIn("ابن كمل", out)
        self.assertIn("المهمة اتلغت", out)


class DetachedTest(unittest.TestCase):
    """قبل EG: بعد/خلفية بلا تحقق وtraceback بايثون خام."""

    def test_callback_error_printed_arabic(self):
        out = run('خلفية(دالة(){ ارمي "بووم" })\n'
                  'بعد(0.01، دالة(){ متغير س=1/0 })\n'
                  'نام(250)\nاطبع "تم"')
        self.assertIn("خطأ: بووم", out)
        self.assertIn("قسمة على صفر", out)
        self.assertTrue(out.endswith("تم"))

    def test_validation(self):
        for src in ('بعد("س"، دالة(){})', 'بعد(-1، دالة(){})',
                    'بعد(1e100، دالة(){})', 'بعد(1، 5)', 'بعد(1)',
                    'خلفية(5)', 'خلفية()', 'مهمة(5)'):
            with self.assertRaises(SahlError, msg=src) as c:
                run(src)
            self.assertNotIn("could not", str(c.exception))
            self.assertNotIn("list index", str(c.exception))

    def test_sleep_infinite_nan(self):
        # قبل EG: نام(inf) تعليق للأبد، نام(nan) رجوع صامت
        out = run('حاول { نام(1e999) } امسك ه { اطبع ه }\n'
                  'متغير س=رقم("1e999")\n'
                  'حاول { نام(س-س) } امسك ه { اطبع ه }')
        self.assertEqual(out.count("«نام» بتاخد"), 2)


class LaunchCancelOperandTest(unittest.TestCase):
    """قبل EG: اطلق متغير_مش_دالة صامت، والغاء 5 بيلغي النطاق."""

    def test_launch_nonfn(self):
        # اطلق 5 الحرفي بيرفضه الفحص الدلالي أصلاً (wave2)؛
        # هنا متغير مش دالة كان بيعدي بصمت وقت التشغيل
        out = run('متغير س=5\n'
                  'حاول { نطاق_متزامن { اطلق س } } '
                  'امسك ه { اطبع ه }')
        self.assertIn("«اطلق» بتاخد دالة", out)

    def test_cancel_literal_does_not_cancel_scope(self):
        out = run('حاول { نطاق_متزامن { '
                  'اطلق دالة(){ نام(60) اطبع "ولد" } الغاء 5 } } '
                  'امسك ه { اطبع ه }\nاطبع "تم"')
        self.assertIn("«الغاء» بياخد مهمة", out)
        self.assertTrue(out.endswith("تم"))

    def test_cancel_as_variable_name(self):
        self.assertEqual(
            run('متغير الغاء=5\nاطبع الغاء-1\nالغاء+=1\nاطبع الغاء'),
            "4\n6")


MAIN_JAVA = r"""
import com.sahl.runtime.*;
public class Main {
    static String err(Runnable r) {
        try { r.run(); return "no-error"; }
        catch (RuntimeException e) { return e.getMessage(); }
    }
    public static void main(String[] args) {
        System.out.println(err(() -> SahlRT.after(-1.0,
                (SahlRT.SahlFn) a -> null)));
        System.out.println(err(() -> SahlRT.after(
                Double.POSITIVE_INFINITY,
                (SahlRT.SahlFn) a -> null)));
        System.out.println(err(() -> SahlRT.after(1.0, 5L)));
        System.out.println(err(() -> SahlRT.background(5L)));
    }
}
"""


class HostJvmTest(unittest.TestCase):
    def test_after_background_validation_parity(self):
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
            self.assertIn("«بعد» بتاخد ثواني", lines[0])
            self.assertIn("«بعد» بتاخد ثواني", lines[1])
            self.assertIn("«بعد» بتاخد دالة", lines[2])
            self.assertIn("«خلفية» بتاخد دالة", lines[3])


if __name__ == "__main__":
    unittest.main()
