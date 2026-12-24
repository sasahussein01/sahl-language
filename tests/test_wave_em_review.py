"""موجة EM — مراجعة 16: بند DW المؤجل (هدف المركب في Java).

قبل EM: Java المولدة كانت بتقيم هدف التعيين المركب العام مرتين
(قراءة وكتابة): set(obj, key, add(get(obj, key), rhs)) فدالة
كائن/مفتاح بآثار جانبية بتتنادى مرتين وممكن تقرا عنصر وتكتب
غيره، بينما المفسر (موجة DW) بيقيم كائن، مفتاح، حالي، يمين
مرة واحدة لكل واحد. دلوقتي codegen بيطلع مؤقتات بنفس الترتيب.
التحقق: مفسر + JVM مضيف (probe مولدة بتتنادى بالانعكاس على
نسخة MainActivity من غير onCreate/Android). A72 غير مختبر.
"""
import glob
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402

PROGRAM = """
صنف ص {
 متغير س=10
 مشترك متغير ع=10
 دالة زود() {
  نفسه.س += 5
  رجع نفسه.س
 }
}
دالة probe1() {
 متغير ق=[10,20]
 متغير i=0
 دالة ف() {
  i+=1
  رجع i-1
 }
 ق[ف()] += 5
 رجع نص(ق) + "/" + نص(i)
}
دالة probe2() {
 متغير ق=[[10]]
 متغير i=0
 دالة ف() {
  i+=1
  رجع 0
 }
 ق[ف()][ف()] += 5
 رجع نص(ق) + "/" + نص(i)
}
دالة probe3() {
 متغير ص1=ص()
 متغير i=0
 دالة ف() {
  i+=1
  رجع ص1
 }
 ف().س += 5
 رجع نص(ص1.س) + "/" + نص(i)
}
دالة probe4() {
 متغير ق={"أ":10}
 متغير i=0
 دالة ف() {
  i+=1
  رجع "أ"
 }
 ق[ف()] += 5
 ق[ف()] -= 3
 ق[ف()] *= 2
 ق[ف()] **= 2
 رجع نص(ق["أ"]) + "/" + نص(i)
}
دالة probe5() {
 متغير ق=[10,20]
 متغير سجل=""
 دالة ج(قيمة) {
  سجل += نص(قيمة)
  رجع قيمة
 }
 ق[ج(1)] += ج(9)
 رجع نص(ق) + "/" + سجل
}
دالة probe6() {
 متغير ق=[10]
 دالة ج() {
  ق[0]=100
  رجع 5
 }
 دالة ف() {
  رجع 0
 }
 ق[ف()] += ج()
 رجع نص(ق)
}
دالة probe7() {
 متغير ق=[10]
 متغير قديمة=ق
 دالة ف() {
  ق=[99]
  رجع 0
 }
 ق[ف()] += 5
 رجع نص(قديمة) + "/" + نص(ق)
}
دالة probe8() {
 متغير ق=[10,20]
 متغير م=0
 دالة ج() {
  م=1
  رجع 5
 }
 دالة ف() {
  رجع ق
 }
 ف()[م] += ج()
 رجع نص(ق) + "/" + نص(م)
}
دالة probe9() {
 متغير ص1=ص()
 متغير i=0
 دالة ف() {
  i+=1
  رجع ص1
 }
 ف()?.س += 5
 رجع نص(ص1.س) + "/" + نص(i)
}
دالة probe10() {
 متغير ق=فاضي
 متغير سجل=""
 دالة ج(قيمة) {
  سجل += نص(قيمة)
  رجع قيمة
 }
 حاول {
  ق?.[ج(0)] += ج(5)
  رجع "no-error/" + سجل
 } امسك ه {
  رجع سجل + "/" + نص(ه)
 }
}
دالة probe11() {
 متغير ق=[10,20]
 متغير i=0
 دالة ف() {
  i+=1
  رجع i-1
 }
 ق?.[ف()] += 5
 رجع نص(ق) + "/" + نص(i)
}
دالة probe12() {
 متغير ص1=ص()
 ص1.س += 5
 ص.ع += 5
 رجع نص(ص1.س) + "/" + نص(ص.ع) + "/" + نص(ص1.زود())
}
دالة probe13() {
 متغير ق=[10,20]
 متغير سجل=""
 دالة ج(قيمة) {
  سجل += نص(قيمة)
  رجع قيمة
 }
 ق[ج(1)] = ج(9)
 متغير أ=10
 دالة ه() {
  أ=100
  رجع 5
 }
 أ += ه()
 رجع نص(ق) + "/" + سجل + "/" + نص(أ)
}
دالة probe14() {
 متغير ق={"أ":"س"}
 متغير i=0
 دالة ف() {
  i+=1
  رجع "أ"
 }
 ق[ف()] += "لام"
 رجع ق["أ"] + "/" + نص(i)
}
"""

EXPECTED = [
    "[15، 20]/1",          # مفتاح مرة واحدة (كان [10، 15]/2)
    "[[15]]/2",             # متداخل: كل مستوى مرة
    "15/1",                 # مستقبل عضو مرة واحدة
    "576/4",                # كل عملية مركبة: مفتاح مرة
    "[10، 29]/19",         # ترتيب: مفتاح قبل يمين
    "[15]",                 # الحالي قبل اليمين
    "[15]/[99]",            # الكائن الملتقط قبل ما المفتاح يبدله
    "[15، 20]/1",          # المفتاح الملتقط قبل ما اليمين يبدله
    "15/1",                 # آمن: مستقبل مرة واحدة
    None,                   # آمن على فاضي: خطأ بعد المفتاح واليمين
    "[15، 20]/1",          # آمن بمفتاح: مرة واحدة
    "15/15/20",             # نوع معروف/مشترك/نفسه (مسارات خاصة)
    "[10، 9]/19/15",       # عادي ومركب متغير (انحدار)
    "سلام/1",               # نص مركب
]


def run_interpreter():
    src = PROGRAM + "\n" + "\n".join(
        f"اطبع probe{i}()" for i in range(1, len(EXPECTED) + 1))
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip().splitlines()


class GeneratedStructureTest(unittest.TestCase):
    def test_compound_target_temps_single_eval(self):
        java, _app, _perms = transpile(PROGRAM)
        # الكتابة بالمؤقتات، ومفيش set(add(get(...))) بهدف مكرر
        self.assertRegex(
            java, r"SahlRT\.set\(__assignObj\d+, __assignKey\d+, "
                  r"__assignVal\d+\);")
        self.assertRegex(
            java, r"__sahlSetMember\(__assignObj\d+,")
        self.assertRegex(
            java, r"__sahlSafeSetIndex\(__assignObj\d+, __assignKey\d+,")
        self.assertNotRegex(
            java, r"SahlRT\.set\([^;]*SahlRT\.add\(SahlRT\.get\(")


class InterpreterParityTest(unittest.TestCase):
    def test_expected(self):
        lines = run_interpreter()
        self.assertEqual(len(lines), len(EXPECTED))
        for got, want in zip(lines, EXPECTED):
            if want is None:
                self.assertTrue(got.startswith("05/"), got)
                self.assertIn("فاضي", got)
            else:
                self.assertEqual(got, want)


HARNESS = r"""
import java.lang.reflect.*;
public class Harness {
    public static void main(String[] args) throws Exception {
        Class<?> c = Class.forName("com.mostafa.sahlapp.MainActivity");
        sun.misc.Unsafe u = null;
        for (Field f : sun.misc.Unsafe.class.getDeclaredFields()) {
            if (f.getType() == sun.misc.Unsafe.class) {
                f.setAccessible(true);
                u = (sun.misc.Unsafe) f.get(null);
            }
        }
        Object inst = u.allocateInstance(c);
        for (int i = 1; i <= %d; i++) {
            Method m = c.getDeclaredMethod("probe" + i);
            m.setAccessible(true);
            try {
                System.out.println(m.invoke(inst));
            } catch (InvocationTargetException e) {
                System.out.println("ERR: " + e.getCause().getMessage());
            }
        }
    }
}
""" % len(EXPECTED)


class HostJvmParityTest(unittest.TestCase):
    def test_generated_java_matches_interpreter(self):
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        android = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and os.path.isfile(android)):
            self.skipTest("no host JDK/android.jar")
        java_src, _app, _perms = transpile(PROGRAM)
        with tempfile.TemporaryDirectory() as td:
            pkg = os.path.join(td, "com", "mostafa", "sahlapp")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "MainActivity.java"), "w",
                      encoding="utf-8") as f:
                f.write(java_src)
            with open(os.path.join(td, "Harness.java"), "w",
                      encoding="utf-8") as f:
                f.write(HARNESS)
            runtime = sorted(glob.glob(os.path.join(
                ROOT, "runtime", "com", "sahl", "runtime", "*.java")))
            out = os.path.join(td, "out")
            proc = subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-cp", android, "-d", out] + runtime
                + [os.path.join(pkg, "MainActivity.java"),
                   os.path.join(td, "Harness.java")],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            proc = subprocess.run(
                [os.path.join(jdk, "java"), "-cp",
                 out + os.pathsep + android, "Harness"],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            lines = proc.stdout.strip().splitlines()
        interp = run_interpreter()
        self.assertEqual(len(lines), len(EXPECTED), lines)
        for got, want, mine in zip(lines, EXPECTED, interp):
            if want is None:
                # رسالة الخطأ ممكن تختلف صياغتها؛ الترتيب والسبب لأ
                self.assertTrue(got.startswith("05/"), got)
                self.assertIn("فاضي", got)
            else:
                self.assertEqual(got, want)
                self.assertEqual(got, mine)


if __name__ == "__main__":
    unittest.main()
