#!/usr/bin/env python3
"""اختبارات موجة 31 — مولدات كسولة حقيقية (ولد/ولد من/ارسل/ارمي_في/
اقفل) بتطابق مفسر/Java + برامج programs7 + تطبيق wave31-showcase
+ تطابق JVM مضيف. الكسل بيتثبت بآثار جانبية، مش بفحص كود.
شغلها: python3 tests/test_wave31_generators.py"""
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
    raise AssertionError("expected SahlError, got: " + out.getvalue())


BASIC = """
دالة عد(ل) {
  متغير i = 1
  طالما i <= ل { ولد i i += 1 }
  رجع "خلص"
}
دالة لا_نهائي() { متغير i = 0 طالما صح { ولد i i += 1 } }
"""


class LazinessTest(unittest.TestCase):
    def test_body_does_not_run_at_call(self):
        self.assertEqual(run("""
متغير سجل = []
دالة عد() {
  ضيف(سجل، "بدأ")
  ولد 1
  ضيف(سجل، "تاني")
  ولد 2
}
متغير م = عد()
اطبع سجل
اطبع نوع(م)
اطبع م.بدأ
اطبع م.التالي()
اطبع سجل
اطبع م.بدأ
اطبع م.التالي()
اطبع سجل
"""), ["[]", "مولد", "غلط", "1", "[بدأ]", "صح", "2",
       "[بدأ، تاني]"])

    def test_infinite_partial_consumption(self):
        self.assertEqual(run(BASIC + """
اطبع قائمة(لا_نهائي().خد(4))
اطبع لا_نهائي().اول()
متغير م = لا_نهائي()
كرر ع في م {
  لو ع >= 2 { اقطع }
  اطبع ع
}
اطبع م.منتهي
"""), ["[0، 1، 2، 3]", "0", "0", "1", "صح"])

    def test_interleaved_instances_independent(self):
        self.assertEqual(run(BASIC + """
متغير أ = عد(2)
متغير ب = عد(5)
اطبع أ.التالي()
اطبع ب.التالي()
اطبع أ.التالي()
اطبع ب.التالي()
اطبع قائمة(أ)
اطبع قائمة(ب)
"""), ["1", "1", "2", "2", "[]", "[3، 4، 5]"])

    def test_return_value_and_step(self):
        self.assertEqual(run(BASIC + """
متغير م = عد(1)
اطبع م.خطوة()
اطبع م.خطوة()
اطبع م.نتيجة
اطبع م.التالي("بديل")
"""), ["{قيمة: 1، خلص: غلط، منتهي: غلط، value: 1، done: غلط}",
       "{قيمة: خلص، خلص: صح، منتهي: صح، value: خلص، done: صح}",
       "خلص", "بديل"])

    def test_exhausted_next_errors(self):
        err = run_err(BASIC + "متغير م = عد(0)\nاطبع م.التالي()")
        self.assertIn("خلص", err)

    def test_bare_yield_and_empty(self):
        self.assertEqual(run("""
دالة ف() { ولد
  ولد 2 }
اطبع قائمة(ف())
دالة فارغ() { لو غلط { ولد 1 } }
اطبع قائمة(فارغ())
"""), ["[فاضي، 2]", "[]"])


class SendThrowCloseTest(unittest.TestCase):
    def test_send_becomes_yield_value(self):
        self.assertEqual(run("""
دالة صدى() {
  متغير س = ولد "جاهز"
  متغير ص = ولد س
  رجع ص
}
متغير م = صدى()
اطبع م.التالي()
اطبع م.ارسل("أ")
اطبع م.ارسل("ب", "بديل")
اطبع م.نتيجة
"""), ["جاهز", "أ", "بديل", "ب"])

    def test_send_before_start_errors(self):
        err = run_err(BASIC + "اطبع عد(3).ارسل(5)")
        self.assertIn("لسه مابدأش", err)

    def test_throw_caught_and_recovers(self):
        self.assertEqual(run("""
دالة يمسك() {
  حاول { ولد 1 } امسك خطأ { ولد "مسكت " + خطأ }
  ولد 3
}
متغير م = يمسك()
اطبع م.التالي()
اطبع م.ارمي_في("بووم")
اطبع قائمة(م)
"""), ["1", "مسكت بووم", "[3]"])

    def test_throw_uncaught_preserves_type(self):
        self.assertEqual(run("""
دالة ف() { ولد 1 ولد 2 }
متغير م = ف()
اطبع م.التالي()
حاول { م.ارمي_في(42) } امسك خطأ { اطبع خطأ + 1 }
اطبع م.منتهي
"""), ["1", "43", "صح"])

    def test_throw_before_start_and_after_finish(self):
        self.assertEqual(run(BASIC + """
حاول { عد(3).ارمي_في("بدري") } امسك خطأ { اطبع خطأ }
متغير م = عد(0)
قائمة(م)
حاول { م.ارمي_في("متأخر") } امسك خطأ { اطبع خطأ }
"""), ["بدري", "متأخر"])

    def test_close_runs_finally_not_catch(self):
        self.assertEqual(run("""
دالة مورد() {
  حاول { ولد 1 ولد 2 }
  امسك خطأ { اطبع "امسك" }
  اخيرا { اطبع "تنضيف" }
}
متغير م = مورد()
اطبع م.التالي()
م.اقفل()
اطبع م.منتهي
م.اقفل()
اطبع "تمام"
"""), ["1", "تنضيف", "صح", "تمام"])

    def test_close_before_start_skips_body(self):
        self.assertEqual(run("""
دالة ف() {
  حاول { ولد 1 } اخيرا { اطبع "اخيرا" }
}
متغير م = ف()
م.اقفل()
اطبع م.منتهي
"""), ["صح"])

    def test_yield_during_close_errors(self):
        err = run_err("""
دالة ف() {
  حاول { ولد 1 } اخيرا { ولد 2 }
}
متغير م = ف()
م.التالي()
م.اقفل()
""")
        self.assertIn("أثناء الإغلاق", err)

    def test_body_error_propagates_and_finishes(self):
        self.assertEqual(run("""
دالة ف() { ولد 1 ارمي "غلط جوه" }
متغير م = ف()
اطبع م.التالي()
حاول { م.التالي() } امسك خطأ { اطبع خطأ }
اطبع م.منتهي
"""), ["1", "غلط جوه", "صح"])


class DelegationTest(unittest.TestCase):
    def test_yield_from_iterables(self):
        self.assertEqual(run("""
دالة ف() {
  ولد من [1، 2]
  ولد من "أب"
  ولد من مدى(3)
  ولد من طقم([9])
  ولد من {"س": 1}
}
اطبع قائمة(ف())
"""), ["[1، 2، أ، ب، 0، 1، 2، 9، س]"])

    def test_yield_from_sub_return_value(self):
        self.assertEqual(run("""
دالة داخلي() { ولد 1 ولد 2 رجع 9 }
دالة خارجي() { متغير ن = ولد من داخلي() ولد ن }
اطبع قائمة(خارجي())
"""), ["[1، 2، 9]"])

    def test_delegation_forwards_send_and_close(self):
        self.assertEqual(run("""
دالة داخلي() {
  حاول { متغير س = ولد 1 ولد س }
  اخيرا { اطبع "داخلي اتقفل" }
}
دالة خارجي() { ولد من داخلي() }
متغير م = خارجي()
اطبع م.التالي()
اطبع م.ارسل("مرحبا")
م.اقفل()
"""), ["1", "مرحبا", "داخلي اتقفل"])

    def test_delegation_forwards_throw(self):
        self.assertEqual(run("""
دالة داخلي() {
  حاول { ولد 1 } امسك خطأ { ولد "داخلي مسك " + خطأ }
}
دالة خارجي() { ولد من داخلي() ولد 3 }
متغير م = خارجي()
اطبع م.التالي()
اطبع م.ارمي_في("س")
اطبع قائمة(م)
"""), ["1", "داخلي مسك س", "[3]"])

    def test_recursive_generator(self):
        self.assertEqual(run("""
دالة شجرة(عقدة) {
  ولد عقدة[0]
  كرر ابن في عقدة[1] { ولد من شجرة(ابن) }
}
اطبع قائمة(شجرة(["أ"، [["ب"، [] ]، ["ج"، [["د"، [] ]]]]]))
"""), ["[أ، ب، ج، د]"])

    def test_yield_from_channel_and_flow(self):
        self.assertEqual(run("""
متغير ق = قناة(2)
ق.ابعت(1)
ق.ابعت(2)
ق.اقفل()
دالة من_قناة() { ولد من ق }
اطبع قائمة(من_قناة())
دالة من_تدفق() { ولد من تدفق_من([5، 6]) }
اطبع قائمة(من_تدفق())
"""), ["[1، 2]", "[5، 6]"])


class DerivedOpsTest(unittest.TestCase):
    def test_lazy_map_filter_distinct(self):
        self.assertEqual(run(BASIC + """
متغير سجل = []
دالة مصدر() {
  متغير i = 0
  طالما صح { ضيف(سجل، i) ولد i i += 1 }
}
متغير خط = مصدر().حول(دالة(س) { رجع س * 10 }).صفي(
  دالة(س) { رجع س > 0 })
اطبع سجل
اطبع خط.التالي()
اطبع سجل
اطبع قائمة(خط.خد(2))
دالة مكرر() { ولد 1 ولد 1 ولد 2 ولد 1 }
اطبع قائمة(مكرر().فريدة())
"""), ["[]", "10", "[0، 1]", "[20، 30]", "[1، 2]"])

    def test_take_drop_and_close_propagation(self):
        self.assertEqual(run("""
دالة مصدر() {
  حاول { متغير i = 0 طالما صح { ولد i i += 1 } }
  اخيرا { اطبع "المصدر اتقفل" }
}
اطبع قائمة(مصدر().اسقط(5).خد(2))
"""), ["المصدر اتقفل", "[5، 6]"])

    def test_global_collection_builtins_lazy(self):
        self.assertEqual(run(BASIC + """
اطبع حول(لا_نهائي(), دالة(س) { رجع س + 100 }).خد(2).الى_قائمة()
اطبع يوجد(لا_نهائي(), دالة(س) { رجع س == 3 })
اطبع الكل(عد(3), دالة(س) { رجع س > 0 })
اطبع 5 في لا_نهائي()
"""), ["[100، 101]", "صح", "صح", "صح"])

    def test_draining_ops(self):
        self.assertEqual(run(BASIC + """
اطبع عدد(عد(4))
اطبع عد(4).مجموع()
اطبع مرتبة(عد(3))
اطبع معكوسة(عد(3))
اطبع طقم(عد(3))
اطبع [...عد(2)، 9]
متغير [أ، ب، ...باقي] = عد(4)
اطبع أ
اطبع باقي
"""), ["4", "10", "[1، 2، 3]", "[3، 2، 1]", "{1، 2، 3}",
       "[1، 2، 9]", "1", "[3، 4]"])

    def test_exact_destructure_detects_extra(self):
        err = run_err(BASIC + "متغير [أ، ب] = عد(3)")
        self.assertIn("بالظبط", err)

    def test_length_errors(self):
        err = run_err(BASIC + "اطبع طول(عد(3))")
        self.assertIn("طوله مش معروف", err)
        err = run_err(BASIC + "اطبع عد(3).طول")
        self.assertIn("طوله مش معروف", err)

    def test_generator_conversion_and_predicate(self):
        self.assertEqual(run(BASIC + """
اطبع هل_مولد(عد(1))
اطبع هل_مولد([1])
اطبع قائمة(مولد([7، 8]))
اطبع من_نوع(عد(1)، "مولد<رقم>")
اطبع عد(1)
"""), ["صح", "غلط", "[7، 8]", "صح", "<مولد عد>"])


class FunctionFormsTest(unittest.TestCase):
    def test_lambda_method_static_extension(self):
        self.assertEqual(run("""
متغير ف = دالة(س) { ولد س ولد س + 1 }
اطبع قائمة(ف(10))
صنف صندوق {
  متغير ق = 0
  دالة انشئ(ق) { نفسه.ق = ق }
  دالة قيم() { ولد نفسه.ق ولد نفسه.ق * 2 }
  مشترك دالة من_صفر() { ولد 0 ولد 1 }
}
اطبع قائمة(صندوق(3).قيم())
اطبع قائمة(صندوق.من_صفر())
دالة قائمة.مضاعفة() { كرر ع في نفسه { ولد ع * 2 } }
اطبع قائمة([1، 2].مضاعفة())
"""), ["[10، 11]", "[3، 6]", "[0، 1]", "[2، 4]"])

    def test_defaults_kwargs_variadic_keyword_only(self):
        self.assertEqual(run("""
دالة ف(أ، ب = 2، ...باقي، عامل = 10) {
  ولد (أ + ب) * عامل
  ولد عدد(باقي)
}
اطبع قائمة(ف(1، 3، 7، 8، عامل = 100))
"""), ["[400، 2]"])

    def test_param_type_checked_at_creation(self):
        err = run_err("""
دالة ف(س: رقم) { ولد س }
متغير م = ف("نص")
اطبع "مش هيوصل"
""")
        self.assertIn("النوع", err)

    def test_yield_type_checked(self):
        err = run_err("""
دالة ف(): مولد<رقم> { ولد "نص" }
اطبع ف().التالي()
""")
        self.assertIn("النوع", err)

    def test_rejections(self):
        for src, needle in [
                ("ولد 1", "جوه دالة"),
                # غير_متزامن + ولد بقت مولد غير متزامن (موجة 34)
                ("غير_متزامن دالة ف(): مولد<رقم> { ولد 1 } ف()",
                 "مولد_غير_متزامن<"),
                ("صنف س { دالة انشئ() { ولد 1 } } متغير ع = س()",
                 "انشئ"),
                ("دالة ف(): رقم { ولد 1 } ف()", "مولد<"),
                ("دالة ف(س = ولد 1) { رجع س } ف()", "مولدة")]:
            self.assertIn(needle, run_err(src), src)

    def test_function_as_value(self):
        self.assertEqual(run(BASIC + """
متغير ف = عد
اطبع قائمة(ف(2))
"""), ["[1، 2]"])


SRC = BASIC + """
دالة صدى() { متغير س = ولد "جاهز" ولد س }
دالة داخلي() { ولد 1 رجع 9 }
دالة خارجي() { متغير ن = ولد من داخلي() ولد ن }
صنف صندوق {
  متغير ق = 0
  دالة انشئ(ق) { نفسه.ق = ق }
  دالة قيم(): مولد<رقم> { ولد نفسه.ق }
}
متغير م = عد(3)
اطبع م.التالي()
كرر ع في م { اطبع ع }
اطبع قائمة(لا_نهائي().خد(3))
اطبع حول(لا_نهائي(), دالة(س) { رجع س * 2 }).خد(2).الى_قائمة()
اطبع قائمة(خارجي())
اطبع قائمة(صندوق(4).قيم())
متغير ص = صدى()
اطبع ص.التالي()
اطبع ص.ارسل("أ")
اطبع هل_مولد(عد(1))
اطبع نوع(عد(1))
"""


class CodegenTest(unittest.TestCase):
    def test_codegen_shape(self):
        java, _app, _perms = transpile(SRC)
        self.assertIn("__sahlGenerator(", java)
        self.assertIn("__sahlYieldChecked(", java)
        self.assertIn("__sahlYieldFrom(", java)
        self.assertIn("SahlRT.Generator", java)

    def test_codegen_compiles_on_host_jdk(self):
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        android = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and os.path.isfile(android)):
            self.skipTest("no host JDK/android.jar")
        java, _app, _perms = transpile(SRC)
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
        List<Object> log = new ArrayList<>();
        SahlRT.Generator gen = new SahlRT.Generator("عد", a -> {
            log.add("بدأ");
            Object sent = SahlRT.yieldValue(1L);
            log.add("وصل " + sent);
            SahlRT.yieldValue(2L);
            return "خلص";
        });
        System.out.println("before=" + log + " started="
                + gen.started());
        System.out.println("first=" + gen.nextValue(new Object[0])
                + " log=" + log);
        System.out.println("send=" + gen.sendValue(
                new Object[]{"أ"}) + " log=" + log);
        System.out.println("step=" + SahlRT.text(gen.stepMap()));
        System.out.println("done=" + gen.finished() + " result="
                + gen.returnValue() + " type=" + SahlRT.typeOf(gen)
                + " text=" + SahlRT.text(gen));
        // لا نهائي + خد
        SahlRT.Generator inf = new SahlRT.Generator("لا", a -> {
            long i = 0;
            while (true) { SahlRT.yieldValue(i); i++; }
        });
        Object take = SahlRT.generatorMethod(inf, "خد", 3L);
        System.out.println("take=" + SahlRT.text(
                ((SahlRT.Generator) take).drain()));
        // اقفل بيشغل اخيرا ومش امسك
        List<Object> events = new ArrayList<>();
        SahlRT.Generator res = new SahlRT.Generator("مورد", a -> {
            try {
                SahlRT.yieldValue(1L);
                SahlRT.yieldValue(2L);
            } catch (SahlRT.GeneratorThrow t) {
                events.add("امسك");
            } finally {
                events.add("تنضيف");
            }
            return null;
        });
        res.nextValue(new Object[0]);
        res.close();
        System.out.println("close=" + events);
        // ارمي_في بيمسك بالقيمة
        SahlRT.Generator catcher = new SahlRT.Generator("يمسك", a -> {
            try {
                SahlRT.yieldValue(1L);
            } catch (SahlRT.GeneratorThrow t) {
                SahlRT.yieldValue("مسكت " + t.value);
            }
            return null;
        });
        catcher.nextValue(new Object[0]);
        System.out.println("throw=" + catcher.throwValue("بووم"));
        System.out.println("list=" + SahlRT.text(SahlRT.listOf(
                new SahlRT.Generator("س", a -> {
                    SahlRT.yieldValue(7L);
                    return null;
                }))));
    }
}
"""


class HostJvmTest(unittest.TestCase):
    def test_host_jvm_generator_runtime(self):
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
            self.assertEqual(lines, [
                "before=[] started=false",
                "first=1 log=[بدأ]",
                "send=2 log=[بدأ, وصل أ]",
                "step={قيمة: خلص، خلص: صح، منتهي: صح، "
                "value: خلص، done: صح}",
                "done=true result=خلص type=مولد text=<مولد عد>",
                "take=[0، 1، 2]",
                "close=[تنضيف]",
                "throw=مسكت بووم",
                "list=[7]",
            ])


class ProgramsTest(unittest.TestCase):
    def test_programs7_exist_and_run(self):
        folder = os.path.join(ROOT, "examples", "programs7")
        files = sorted(glob.glob(os.path.join(folder, "*.sahl")))
        self.assertGreaterEqual(len(files), 4)
        for path in files:
            with open(path, encoding="utf-8") as f:
                src = f.read()
            out = run(src)
            self.assertTrue(out, path)

    def test_showcase_tree(self):
        base = os.path.join(ROOT, "examples", "wave31-showcase")
        for rel in ("sahl.json", "src/main.sahl", "README.md"):
            self.assertTrue(os.path.isfile(os.path.join(base, rel)),
                            rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
