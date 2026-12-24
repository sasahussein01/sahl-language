#!/usr/bin/env python3
"""اختبارات موجة 34 — مولدات غير متزامنة حقيقية
(غير_متزامن دالة + ولد): نداء كسول، خطوات قابلة للانتظار
متسلسلة FIFO، انتظر/نام جوه الجسم، ارسل/ارمي_في/اقفل،
ولد من، عمليات كسولة، إلغاء خطوة بيقفل، كرر في = async-for،
بتطابق مفسر/Java + برامج programs8 + تطبيق wave34-showcase
+ تطابق JVM مضيف.
شغلها: python3 tests/test_wave34_async_generators.py"""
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
غير_متزامن دالة عد(ل) {
  متغير i = 1
  طالما i <= ل { نام(2) ولد i i += 1 }
  رجع "خلص"
}
غير_متزامن دالة لا_نهائي() {
  متغير i = 0
  طالما صح { ولد i i += 1 }
}
"""


class LazinessTest(unittest.TestCase):
    def test_body_does_not_run_at_call_and_await_inside(self):
        self.assertEqual(run("""
متغير سجل = []
غير_متزامن دالة جيب(س) { نام(2) رجع س * 10 }
غير_متزامن دالة عد() {
  ضيف(سجل، "بدأ")
  ولد انتظر جيب(1)
  ضيف(سجل، "تاني")
  ولد انتظر جيب(2)
}
متغير م = عد()
اطبع سجل
اطبع نوع(م)
اطبع هل_مولد_غير_متزامن(م)
اطبع هل_مولد(م)
اطبع م.بدأ
اطبع انتظر م.التالي()
اطبع سجل
اطبع انتظر م.التالي()
اطبع سجل
اطبع م
"""), ["[]", "مولد_غير_متزامن", "صح", "غلط", "غلط", "10",
       "[بدأ]", "20", "[بدأ، تاني]",
       "<مولد غير متزامن عد>"])

    def test_step_return_and_exhausted(self):
        self.assertEqual(run(BASIC + """
متغير م = عد(1)
اطبع انتظر م.خطوة()
اطبع انتظر م.خطوة()
اطبع م.نتيجة
اطبع انتظر م.التالي("بديل")
اطبع م.منتهي
"""), ["{قيمة: 1، خلص: غلط، منتهي: غلط، value: 1، done: غلط}",
       "{قيمة: خلص، خلص: صح، منتهي: صح، value: خلص، done: صح}",
       "خلص", "بديل", "صح"])

    def test_infinite_take_and_async_for_break_closes(self):
        self.assertEqual(run(BASIC + """
اطبع انتظر لا_نهائي().خد(4).الى_قائمة()
غير_متزامن دالة مورد() {
  حاول { متغير i = 0 طالما صح { ولد i i += 1 } }
  اخيرا { اطبع "اتقفل" }
}
متغير م = مورد()
كرر ع في م {
  لو ع >= 2 { اقطع }
  اطبع ع
}
اطبع م.منتهي
"""), ["[0، 1، 2، 3]", "0", "1", "اتقفل", "صح"])

    def test_steps_queue_fifo(self):
        self.assertEqual(run(BASIC + """
متغير م = عد(3)
متغير أ = م.التالي()
متغير ب = م.التالي()
اطبع انتظر ب
اطبع انتظر أ
اطبع انتظر م.التالي()
"""), ["2", "1", "3"])

    def test_interleaved_instances_independent(self):
        self.assertEqual(run(BASIC + """
متغير أ = عد(2)
متغير ب = عد(5)
اطبع انتظر أ.التالي()
اطبع انتظر ب.التالي()
اطبع انتظر أ.الى_قائمة()
اطبع انتظر ب.الى_قائمة()
"""), ["1", "1", "[2]", "[2، 3، 4، 5]"])


class SendThrowCloseTest(unittest.TestCase):
    def test_send_becomes_yield_value(self):
        self.assertEqual(run("""
غير_متزامن دالة صدى() {
  متغير س = ولد "جاهز"
  متغير ص = ولد س
  رجع ص
}
متغير م = صدى()
اطبع انتظر م.التالي()
اطبع انتظر م.ارسل("أ")
اطبع انتظر م.ارسل("ب", "بديل")
اطبع م.نتيجة
"""), ["جاهز", "أ", "بديل", "ب"])

    def test_send_before_start_fails_on_await(self):
        err = run_err(BASIC + "اطبع انتظر عد(3).ارسل(5)")
        self.assertIn("لسه مابدأش", err)

    def test_throw_caught_and_uncaught(self):
        self.assertEqual(run("""
غير_متزامن دالة يمسك() {
  حاول { ولد 1 } امسك خطأ { ولد "مسكت " + خطأ }
  ولد 3
}
متغير م = يمسك()
اطبع انتظر م.التالي()
اطبع انتظر م.ارمي_في("بووم")
اطبع انتظر م.الى_قائمة()
غير_متزامن دالة ف() { ولد 1 ولد 2 }
متغير ن = ف()
اطبع انتظر ن.التالي()
حاول { انتظر ن.ارمي_في(42) } امسك خطأ { اطبع خطأ + 1 }
اطبع ن.منتهي
"""), ["1", "مسكت بووم", "[3]", "1", "43", "صح"])

    def test_close_runs_finally_not_catch(self):
        self.assertEqual(run("""
غير_متزامن دالة مورد() {
  حاول { ولد 1 ولد 2 }
  امسك خطأ { اطبع "امسك" }
  اخيرا { اطبع "تنضيف" }
}
متغير م = مورد()
اطبع انتظر م.التالي()
انتظر م.اقفل()
اطبع م.منتهي
انتظر م.اقفل()
اطبع "تمام"
غير_متزامن دالة بدري() {
  حاول { ولد 1 } اخيرا { اطبع "اخيرا" }
}
متغير ن = بدري()
انتظر ن.اقفل()
اطبع ن.منتهي
"""), ["1", "تنضيف", "صح", "تمام", "صح"])

    def test_yield_during_close_errors(self):
        err = run_err("""
غير_متزامن دالة ف() {
  حاول { ولد 1 } اخيرا { ولد 2 }
}
متغير م = ف()
انتظر م.التالي()
انتظر م.اقفل()
""")
        self.assertIn("أثناء الإغلاق", err)

    def test_cancel_generator_closes(self):
        self.assertEqual(run("""
غير_متزامن دالة مورد() {
  حاول { ولد 1 ولد 2 } اخيرا { اطبع "تنضيف" }
}
متغير م = مورد()
اطبع انتظر م.التالي()
الغاء م
انتظر م.اقفل()
اطبع م.منتهي
"""), ["1", "تنضيف", "صح"])


class CancellationTest(unittest.TestCase):
    def test_cancel_inflight_step_closes_at_sleep(self):
        self.assertEqual(run("""
غير_متزامن دالة بطيء() {
  حاول {
    ولد 1
    نام(5000)
    ولد 2
  } اخيرا { اطبع "تنضيف" }
}
متغير م = بطيء()
اطبع انتظر م.التالي()
متغير سحبة = م.التالي()
نام(60)
الغاء سحبة
حاول { انتظر سحبة } امسك خطأ { اطبع "اتلغت" }
اطبع م.منتهي
"""), ["1", "تنضيف", "اتلغت", "صح"])

    def test_cancel_inflight_step_closes_at_await(self):
        self.assertEqual(run("""
غير_متزامن دالة شغل() { نام(5000) رجع 9 }
غير_متزامن دالة منتظر() {
  حاول {
    ولد 1
    متغير ق = انتظر شغل()
    ولد ق
  } اخيرا { اطبع "تنضيف" }
}
متغير م = منتظر()
اطبع انتظر م.التالي()
متغير سحبة = م.التالي()
نام(60)
الغاء سحبة
حاول { انتظر سحبة } امسك خطأ { اطبع "اتلغت" }
اطبع م.منتهي
"""), ["1", "تنضيف", "اتلغت", "صح"])

    def test_cancel_queued_step_leaves_generator(self):
        self.assertEqual(run("""
غير_متزامن دالة عد() {
  نام(80)
  ولد 1
  ولد 2
}
متغير م = عد()
متغير أ = م.التالي()
متغير ب = م.التالي()
الغاء ب
اطبع انتظر أ
حاول { انتظر ب } امسك خطأ { اطبع "اتلغت" }
اطبع انتظر م.التالي()
"""), ["1", "اتلغت", "2"])


class DelegationTest(unittest.TestCase):
    def test_yield_from_async_sync_iterable(self):
        self.assertEqual(run("""
غير_متزامن دالة داخلي() { نام(2) ولد 1 ولد 2 رجع 9 }
دالة عادي() { ولد 3 ولد 4 }
غير_متزامن دالة خارجي() {
  متغير ن = ولد من داخلي()
  ولد ن
  ولد من عادي()
  ولد من [5، 6]
}
اطبع انتظر خارجي().الى_قائمة()
"""), ["[1، 2، 9، 3، 4، 5، 6]"])

    def test_delegation_forwards_send_throw_close(self):
        self.assertEqual(run("""
غير_متزامن دالة داخلي() {
  حاول {
    متغير س = ولد 1
    ولد س
    حاول { ولد 3 } امسك خطأ { ولد "مسك " + خطأ }
  } اخيرا { اطبع "داخلي اتقفل" }
}
غير_متزامن دالة خارجي() { ولد من داخلي() }
متغير م = خارجي()
اطبع انتظر م.التالي()
اطبع انتظر م.ارسل("مرحبا")
اطبع انتظر م.التالي()
اطبع انتظر م.ارمي_في("س")
انتظر م.اقفل()
"""), ["1", "مرحبا", "3", "مسك س", "داخلي اتقفل"])

    def test_sync_generator_cannot_delegate_async(self):
        err = run_err("""
غير_متزامن دالة داخلي() { ولد 1 }
دالة خارجي() { ولد من داخلي() }
اطبع قائمة(خارجي())
""")
        self.assertIn("غير_متزامن مولدة", err)

    def test_yield_from_channel_and_flow(self):
        self.assertEqual(run("""
متغير ق = قناة(2)
ق.ابعت(1)
ق.ابعت(2)
ق.اقفل()
غير_متزامن دالة من_قناة() { ولد من ق }
اطبع انتظر من_قناة().الى_قائمة()
غير_متزامن دالة من_تدفق() { ولد من تدفق_من([5، 6]) }
اطبع انتظر من_تدفق().الى_قائمة()
"""), ["[1، 2]", "[5، 6]"])


class DerivedOpsTest(unittest.TestCase):
    def test_lazy_map_filter_async_callback(self):
        self.assertEqual(run(BASIC + """
متغير سجل = []
غير_متزامن دالة مصدر() {
  متغير i = 0
  طالما صح { ضيف(سجل، i) ولد i i += 1 }
}
غير_متزامن دالة ضعف(س) { نام(1) رجع س * 10 }
متغير خط = مصدر().حول(ضعف).صفي(دالة(س) { رجع س > 0 })
اطبع سجل
اطبع انتظر خط.التالي()
اطبع سجل
اطبع انتظر خط.خد(2).الى_قائمة()
غير_متزامن دالة مكرر() { ولد 1 ولد 1 ولد 2 ولد 1 }
اطبع انتظر مكرر().فريدة().الى_قائمة()
اطبع انتظر عد(6).اسقط(4).الى_قائمة()
"""), ["[]", "10", "[0، 1]", "[20، 30]", "[1، 2]", "[5، 6]"])

    def test_terminal_ops_are_tasks(self):
        self.assertEqual(run(BASIC + """
اطبع انتظر لا_نهائي().اول()
اطبع انتظر يوجد(لا_نهائي(), دالة(س) { رجع س == 3 })
اطبع انتظر الكل(عد(3), دالة(س) { رجع س > 0 })
اطبع انتظر عد(4).عدد()
اطبع انتظر عد(4).مجموع()
اطبع انتظر مرتبة(عد(3))
متغير مجموع_جمع = 0
غير_متزامن دالة ضيف_مجموع(س) { نام(1) مجموع_جمع += س }
اطبع انتظر عد(3).اجمع(ضيف_مجموع)
اطبع مجموع_جمع
"""), ["0", "صح", "صح", "4", "10", "[1، 2، 3]", "3", "6"])

    def test_derived_close_closes_source(self):
        self.assertEqual(run("""
غير_متزامن دالة مصدر() {
  حاول { متغير i = 0 طالما صح { ولد i i += 1 } }
  اخيرا { اطبع "المصدر اتقفل" }
}
اطبع انتظر مصدر().اسقط(5).خد(2).الى_قائمة()
"""), ["المصدر اتقفل", "[5، 6]"])

    def test_conversion_and_type(self):
        self.assertEqual(run(BASIC + """
اطبع انتظر مولد_غير_متزامن([7، 8]).الى_قائمة()
دالة عادي() { ولد 1 ولد 2 }
اطبع انتظر مولد_غير_متزامن(عادي()).الى_قائمة()
اطبع من_نوع(عد(1), "مولد_غير_متزامن<رقم>")
اطبع من_نوع(عد(1), "مولد<رقم>")
متغير م: مولد_غير_متزامن<رقم> = عد(2)
اطبع انتظر م.الى_قائمة()
"""), ["[7، 8]", "[1، 2]", "صح", "غلط", "[1، 2]"])

    def test_sync_consumption_rejected(self):
        for src, needle in [
                ("اطبع قائمة(عد(3))", "الى_قائمة"),
                ("اطبع طول(عد(3))", "طوله مش معروف"),
                ("اطبع عد(3).طول", "طوله مش معروف"),
                ("اطبع 1 في عد(3)", "يوجد"),
                ("اطبع [...عد(3)]", "الى_قائمة"),
                ("اطبع طقم(عد(3))", "الى_قائمة"),
                ("اطبع انتظر عد(3)", "التالي"),
                ("اطبع مولد(عد(3))", "مايحولش")]:
            self.assertIn(needle, run_err(BASIC + src), src)


class FunctionFormsTest(unittest.TestCase):
    def test_lambda_method_static_extension(self):
        self.assertEqual(run("""
متغير ف = غير_متزامن دالة(س) { ولد س ولد س + 1 }
اطبع انتظر ف(10).الى_قائمة()
صنف صندوق {
  متغير ق = 0
  دالة انشئ(ق) { نفسه.ق = ق }
  غير_متزامن دالة قيم() { ولد نفسه.ق ولد نفسه.ق * 2 }
  مشترك غير_متزامن دالة من_صفر() { ولد 0 ولد 1 }
}
اطبع انتظر صندوق(3).قيم().الى_قائمة()
اطبع انتظر صندوق.من_صفر().الى_قائمة()
غير_متزامن دالة قائمة.مضاعفة() {
  كرر ع في نفسه { ولد ع * 2 }
}
اطبع انتظر [1، 2].مضاعفة().الى_قائمة()
"""), ["[10، 11]", "[3، 6]", "[0، 1]", "[2، 4]"])

    def test_defaults_kwargs_and_type_checks(self):
        self.assertEqual(run("""
غير_متزامن دالة ف(أ، ب = 2، ...باقي، عامل = 10):
    مولد_غير_متزامن<رقم> {
  ولد (أ + ب) * عامل
  ولد عدد(باقي)
}
اطبع انتظر ف(1، 3، 7، 8، عامل = 100).الى_قائمة()
"""), ["[400، 2]"])
        err = run_err("""
غير_متزامن دالة ف(س: رقم) { ولد س }
متغير م = ف("نص")
اطبع "مش هيوصل"
""")
        self.assertIn("النوع", err)
        err = run_err("""
غير_متزامن دالة ف(): مولد_غير_متزامن<رقم> { ولد "نص" }
اطبع انتظر ف().التالي()
""")
        self.assertIn("النوع", err)

    def test_annotation_rejections(self):
        for src, needle in [
                ("غير_متزامن دالة ف(): مولد<رقم> { ولد 1 } ف()",
                 "مولد_غير_متزامن<"),
                ("دالة ف(): مولد_غير_متزامن<رقم> { ولد 1 } ف()",
                 "مولد<"),
                ("غير_متزامن دالة ف(): مولد_غير_متزامن<رقم> "
                 "{ رجع 1 } ف()", "مفيهوش ولد"),
                ("صنف س { غير_متزامن دالة انشئ() { ولد 1 } } "
                 "متغير ع = س()", "انشئ")]:
            self.assertIn(needle, run_err(src), src)


SRC = BASIC + """
غير_متزامن دالة صدى() { متغير س = ولد "جاهز" ولد س }
غير_متزامن دالة داخلي() { ولد 1 رجع 9 }
غير_متزامن دالة خارجي() { متغير ن = ولد من داخلي() ولد ن }
صنف صندوق {
  متغير ق = 0
  دالة انشئ(ق) { نفسه.ق = ق }
  غير_متزامن دالة قيم(): مولد_غير_متزامن<رقم> {
    نام(1)
    ولد نفسه.ق
  }
}
متغير م = عد(3)
اطبع انتظر م.التالي()
كرر ع في م { اطبع ع }
اطبع انتظر لا_نهائي().خد(3).الى_قائمة()
اطبع انتظر حول(لا_نهائي(), دالة(س) { رجع س * 2 })
  .خد(2).الى_قائمة()
اطبع انتظر خارجي().الى_قائمة()
اطبع انتظر صندوق(4).قيم().الى_قائمة()
متغير ص = صدى()
اطبع انتظر ص.التالي()
اطبع انتظر ص.ارسل("أ")
اطبع هل_مولد_غير_متزامن(عد(1))
اطبع نوع(عد(1))
"""


class CodegenTest(unittest.TestCase):
    def test_codegen_shape(self):
        java, _app, _perms = transpile(SRC)
        self.assertIn("__sahlAsyncGenerator(", java)
        self.assertIn("__sahlAsyncGenMethod(", java)
        self.assertIn("SahlRT.AsyncGenerator", java)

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
import java.util.concurrent.*;
public class Main {
    public static void main(String[] args) throws Exception {
        List<Object> log = Collections.synchronizedList(
                new ArrayList<>());
        SahlRT.AsyncGenerator gen = new SahlRT.AsyncGenerator(
                "عد", a -> {
            log.add("بدأ");
            Object sent = SahlRT.yieldValue(1L);
            log.add("وصل " + sent);
            SahlRT.yieldValue(2L);
            return "خلص";
        });
        System.out.println("before=" + log + " started="
                + gen.started());
        System.out.println("first=" + gen.nextValue(new Object[0])
                .join() + " log=" + log);
        System.out.println("send=" + gen.sendValue(
                new Object[]{"أ"}).join() + " log=" + log);
        System.out.println("step=" + SahlRT.text(
                gen.stepMap().join()));
        System.out.println("done=" + gen.finished() + " result="
                + gen.returnValue() + " type=" + SahlRT.typeOf(gen)
                + " text=" + SahlRT.text(gen));
        // خطوات FIFO: نداءين ورا بعض مايتصادموش
        SahlRT.AsyncGenerator fifo = new SahlRT.AsyncGenerator(
                "طابور", a -> {
            SahlRT.yieldValue(1L);
            SahlRT.yieldValue(2L);
            return null;
        });
        CompletableFuture<Object> f1 = fifo.nextValue(new Object[0]);
        CompletableFuture<Object> f2 = fifo.nextValue(new Object[0]);
        System.out.println("fifo=" + f2.join() + "," + f1.join());
        // لا نهائي + خد
        SahlRT.AsyncGenerator inf = new SahlRT.AsyncGenerator(
                "لا", a -> {
            long i = 0;
            while (true) { SahlRT.yieldValue(i); i++; }
        });
        System.out.println("take=" + SahlRT.text(
                inf.takeDrop("خد", 3L, true).drainAsync().join()));
        // اقفل بيشغل اخيرا ومش امسك
        List<Object> events = Collections.synchronizedList(
                new ArrayList<>());
        SahlRT.AsyncGenerator res = new SahlRT.AsyncGenerator(
                "مورد", a -> {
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
        res.nextValue(new Object[0]).join();
        res.closeAsync().join();
        System.out.println("close=" + events);
        // ارمي_في بيمسك بالقيمة
        SahlRT.AsyncGenerator catcher = new SahlRT.AsyncGenerator(
                "يمسك", a -> {
            try {
                SahlRT.yieldValue(1L);
            } catch (SahlRT.GeneratorThrow t) {
                SahlRT.yieldValue("مسكت " + t.value);
            }
            return null;
        });
        catcher.nextValue(new Object[0]).join();
        System.out.println("throw="
                + catcher.throwValue("بووم").join());
        // إلغاء خطوة شغالة بيقفل عند الولد الجاي
        List<Object> cancelEvents = Collections.synchronizedList(
                new ArrayList<>());
        SahlRT.AsyncGenerator slow = new SahlRT.AsyncGenerator(
                "بطيء", a -> {
            try {
                SahlRT.yieldValue(1L);
                Thread.sleep(300);
                SahlRT.yieldValue(2L);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            } finally {
                cancelEvents.add("تنضيف");
            }
            return null;
        });
        slow.nextValue(new Object[0]).join();
        CompletableFuture<Object> step =
                slow.nextValue(new Object[0]);
        Thread.sleep(60);
        step.cancel(true);
        String cancelled;
        try {
            step.join();
            cancelled = "لا";
        } catch (CancellationException e) {
            cancelled = "اتلغت";
        }
        for (int i = 0; i < 100 && !slow.finished(); i++) {
            Thread.sleep(20);
        }
        System.out.println("cancel=" + cancelled + " events="
                + cancelEvents + " finished=" + slow.finished());
        // إلغاء خطوة في الطابور مايلمسش المولد
        SahlRT.AsyncGenerator queued = new SahlRT.AsyncGenerator(
                "منتظر", a -> {
            try { Thread.sleep(150); }
            catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            SahlRT.yieldValue(1L);
            SahlRT.yieldValue(2L);
            return null;
        });
        CompletableFuture<Object> q1 =
                queued.nextValue(new Object[0]);
        CompletableFuture<Object> q2 =
                queued.nextValue(new Object[0]);
        q2.cancel(true);
        System.out.println("queued=" + q1.join() + ","
                + queued.nextValue(new Object[0]).join());
    }
}
"""


class HostJvmTest(unittest.TestCase):
    def test_host_jvm_async_generator_runtime(self):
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
                "done=true result=خلص "
                "type=مولد_غير_متزامن "
                "text=<مولد غير متزامن عد>",
                "fifo=2,1",
                "take=[0، 1، 2]",
                "close=[تنضيف]",
                "throw=مسكت بووم",
                "cancel=اتلغت events=[تنضيف] finished=true",
                "queued=1,2",
            ])


class ProgramsTest(unittest.TestCase):
    def test_programs8_exist_and_run(self):
        folder = os.path.join(ROOT, "examples", "programs8")
        files = sorted(glob.glob(os.path.join(folder, "*.sahl")))
        self.assertGreaterEqual(len(files), 4)
        for path in files:
            with open(path, encoding="utf-8") as f:
                src = f.read()
            out = run(src)
            self.assertTrue(out, path)

    def test_showcase_tree(self):
        base = os.path.join(ROOT, "examples", "wave34-showcase")
        for rel in ("sahl.json", "src/main.sahl", "README.md"):
            self.assertTrue(os.path.isfile(os.path.join(base, rel)),
                            rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
