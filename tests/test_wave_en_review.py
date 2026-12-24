"""موجة EN — مراجعة 17: بند EG المؤجل (حفيد/إلغاء ابن في Java).

قبل EN: مهام Java المولدة كانت بتبدأ خيط الولد بمكدس نطاقات
فاضي ومن غير أب، فـ اطلق/مهمة جوه ولد (حفيد) بيهربوا من
نطاق_متزامن (النطاق يخلص قبلهم)، وإلغاء الأب مابيوصلش
لابنه، ودالة غير_متزامن (supplyAsync منفصلة) وخطوة مولد غير
متزامن بيهربوا من النطاق والأب معاً، واطلق جوه مولد بيهرب
(جسم المولد كان بيمسح مكدس النطاقات). المفسر أصلح ده في EG.
دلوقتي Java زي المفسر: الإطلاق بينقل النطاقات المحيطة والأب،
والإلغاء بينتشر للأولاد، وغير_متزامن/الخطوة مهام منظمة
نوعها «مستقبل»، واخيرا من غير نقاط إلغاء (finally_depth).
التحقق: مفسر + JVM مضيف (probe مولدة بالانعكاس). A72 غير مختبر.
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

PROGRAM = r'''
دالة probe1() {
 متغير سجل=""
 نطاق_متزامن { اطلق دالة(){ نام(20) اطلق دالة(){ نام(60) سجل += "حفيد," } سجل += "ولد," } }
 سجل += "النطاق خلص"
 رجع سجل
}
دالة probe2() {
 متغير سجل=""
 نطاق_متزامن { اطلق دالة(){ متغير م=مهمة(دالة(){ نام(50) سجل += "حفيد," }) } }
 سجل += "النطاق خلص"
 رجع سجل
}
دالة probe3() {
 متغير سجل=""
 دالة مولد() { اطلق دالة(){ نام(40) سجل += "من مولد," } ولد 1 }
 نطاق_متزامن { كرر ق في مولد() { سجل += نص(ق) + "," } }
 سجل += "النطاق خلص"
 رجع سجل
}
دالة probe4() {
 متغير سجل=""
 متغير أب=مهمة(دالة(){ مهمة(دالة(){ حاول { نام(300) سجل += "ابن كمل," } اخيرا { سجل += "ابن نضف," } }) نام(300) })
 نام(40)
 أب.الغ()
 حاول { أب.انتظر() } امسك ه { سجل += نص(ه) + "," }
 نام(120)
 سجل += "تم"
 رجع سجل
}
دالة probe5() {
 متغير سجل=""
 غير_متزامن دالة حفيد() { نام(60) سجل += "حفيد," }
 نطاق_متزامن { اطلق دالة(){ متغير م=حفيد() } }
 سجل += "النطاق خلص"
 رجع سجل
}
دالة probe6() {
 متغير سجل=""
 غير_متزامن دالة بطيئة() { حاول { نام(300) سجل += "كملت," } اخيرا { سجل += "نضفت," } }
 متغير أب=مهمة(دالة(){ متغير م=بطيئة() نام(300) })
 نام(40)
 أب.الغ()
 حاول { أب.انتظر() } امسك ه { سجل += "اتلغى," }
 نام(120)
 سجل += "تم"
 رجع سجل
}
دالة probe7() {
 متغير سجل=""
 غير_متزامن دالة بطيئة() { نام(500) رجع 1 }
 متغير م=بطيئة()
 سجل += نوع(م) + ","
 نام(20)
 م.الغ()
 حاول { اطبع انتظر م } امسك ه { سجل += "اتلغت," }
 سجل += نص(م.ملغاة)
 رجع سجل
}
دالة probe8() {
 متغير سجل=""
 متغير أب=مهمة(دالة(){
  نطاق_متزامن {
   اطلق دالة(){ اطلق دالة(){ حاول { نام(300) سجل += "حفيد كمل," } اخيرا { سجل += "حفيد نضف," } } نام(20) }
   نام(50)
   الغاء
  }
 })
 حاول { أب.انتظر() } امسك ه { سجل += "مسكت," }
 نام(80)
 سجل += "تم"
 رجع سجل
}
دالة probe9() {
 متغير سجل=""
 متغير أب=مهمة(دالة(){
   حاول { نام(300) } اخيرا {
     متغير م=مهمة(دالة(){ نام(30) سجل += "من اخيرا," })
     سجل += "اطلقت في اخيرا,"
     نام(60)
     سجل += "نامت في اخيرا,"
   }
 })
 نام(40)
 أب.الغ()
 نام(200)
 سجل += "تم"
 رجع سجل
}
دالة probe10() {
 متغير سجل=""
 غير_متزامن دالة مولد() { نام(50) سجل += "خطوة," ولد 1 }
 متغير خ=فاضي
 نطاق_متزامن {
   متغير م=مولد()
   خ=م.التالي()
 }
 سجل += "النطاق خلص,"
 رجع سجل + نص(انتظر خ)
}
دالة probe11() {
 متغير سجل=""
 غير_متزامن دالة مولد() { حاول { نام(300) سجل += "كمل," } اخيرا { سجل += "نضف," } ولد 1 }
 متغير م=مولد()
 متغير أب=مهمة(دالة(){ متغير خ=م.التالي() نام(300) })
 نام(40)
 أب.الغ()
 نام(150)
 سجل += "تم"
 رجع سجل
}
دالة probe12() {
 متغير سجل=""
 نطاق_متزامن {
   اطلق دالة(){
     نطاق_متزامن {
       اطلق دالة(){ نام(20) اطلق دالة(){ نام(60) سجل += "حفيد," } }
     }
     سجل += "الداخلي خلص,"
   }
 }
 سجل += "الخارجي خلص"
 رجع سجل
}

دالة probe13() {
 متغير سجل=""
 متغير ف = غير_متزامن دالة(س) { نام(50) سجل += "لامدا," رجع س * 2 }
 نطاق_متزامن { اطلق دالة(){ متغير م=ف(21) } }
 سجل += "النطاق خلص,"
 رجع سجل + نص(انتظر ف(2))
}
صنف خدمة {
 غير_متزامن دالة جيب() { نام(50) رجع 7 }
}
دالة probe14() {
 متغير سجل=""
 متغير خ=خدمة()
 نطاق_متزامن { اطلق دالة(){ متغير م=خ.جيب() } }
 سجل += "النطاق خلص,"
 رجع سجل + نص(انتظر خ.جيب())
}
دالة probe15() {
 متغير سجل=""
 غير_متزامن دالة مولد() { حاول { نام(30) ولد 1 نام(300) ولد 2 } اخيرا { سجل += "نضف," } }
 متغير م=مولد()
 نطاق_متزامن {
   سجل += نص(انتظر م.التالي()) + ","
   الغاء م
 }
 سجل += "النطاق خلص"
 رجع سجل
}
دالة probe16() {
 متغير سجل=""
 غير_متزامن دالة مولد() { نام(20) ولد 1 نام(20) ولد 2 }
 متغير م=مولد().حول(دالة(س){ رجع س * 10 })
 متغير خ=فاضي
 نطاق_متزامن {
   خ=م.الى_قائمة()
 }
 سجل += "النطاق خلص,"
 رجع سجل + نص(انتظر خ)
}
دالة probe17() {
 متغير سجل=""
 متغير أب=مهمة(دالة(){
   مهمة(دالة(){ حاول { طالما صح { متغير س=1 } } اخيرا { سجل += "ابن نضف," } })
   نام(300)
 })
 نام(40)
 أب.الغ()
 نام(150)
 سجل += "تم"
 رجع سجل
}
دالة probe18() {
 متغير سجل=""
 نطاق_متزامن {
   اطلق دالة(){
     اطلق دالة(){ نام(20) اطلق دالة(){ نام(50) سجل += "ابن حفيد," } }
   }
 }
 سجل += "النطاق خلص"
 رجع سجل
}
'''

EXPECTED = [
    "ولد,حفيد,النطاق خلص",        # 1 حفيد اطلق يستناه النطاق
    "حفيد,النطاق خلص",            # 2 حفيد مهمة
    "1,من مولد,النطاق خلص",       # 3 اطلق جوه مولد
    "ابن نضف,المهمة اتلغت قبل ما تخلص,تم",  # 4 إلغاء أب يوصل لابن
    "حفيد,النطاق خلص",            # 5 غير_متزامن جوه ولد
    "نضفت,اتلغى,تم",              # 6 إلغاء أب يوصل لغير_متزامن
    "مستقبل,اتلغت,صح",            # 7 مقبض غير_متزامن: نوع/الغ/ملغاة
    "حفيد نضف,مسكت,تم",           # 8 إلغاء نطاق يوصل للحفيد ويستناه
    "اطلقت في اخيرا,نامت في اخيرا,تم",  # 9 اطلق+نام جوه اخيرا ملغاة
    "خطوة,النطاق خلص,1",          # 10 خطوة مولد غير متزامن في نطاق
    "نضف,تم",                     # 11 إلغاء أب يقفل خطوة المولد
    "حفيد,الداخلي خلص,الخارجي خلص",  # 12 نطاق متداخل جوه ولد
    "لامدا,النطاق خلص,4",         # 13 لامدا غير_متزامن عند النداء
    "النطاق خلص,7",               # 14 طريقة صنف غير_متزامن في نطاق
    "1,نضف,النطاق خلص",           # 15 الغاء مولد: النطاق يستنى اخيرا
    "النطاق خلص,[10، 20]",        # 16 مولد مشتق الى_قائمة في نطاق
    "ابن نضف,تم",                 # 17 ابن في حلقة مشغولة يتلغي
    "ابن حفيد,النطاق خلص",        # 18 ابن الحفيد (3 مستويات)
]


def normalize(line):
    # المفسر بيسبق رسالة الخطأ بـ«سطر ن:» وJava لأ — السبب واحد
    return re.sub(r"سطر \d+: ", "", line)


def run_interpreter():
    src = PROGRAM + "\n" + "\n".join(
        f"اطبع probe{i}()" for i in range(1, len(EXPECTED) + 1))
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return [normalize(x) for x in out.getvalue().strip().splitlines()]


class GeneratedStructureTest(unittest.TestCase):
    def test_structured_launch_helpers(self):
        java, _app, _perms = transpile(PROGRAM)
        # نقل النطاقات والأب + انتشار الإلغاء للأولاد
        self.assertIn("parentScopes", java)
        self.assertIn("parent.children.add(task)", java)
        self.assertIn("for (__SahlTask child :", java)
        self.assertIn("__sahlLaunchFuture", java)
        self.assertIn("__sahlStepFuture(gen.submit", java)
        self.assertIn("__sahlFinallyEnter()", java)
        # مفيش خيط ولد بمكدس نطاقات فاضي ولا supplyAsync منفصلة
        # لغير_متزامن (supplyAsync اللي فاضلة جوه __sahlLaunch)
        self.assertNotIn(
            "__sahlScopeStack.set(new java.util.ArrayDeque<__SahlScope>());",
            java)
        self.assertEqual(java.count(".supplyAsync("), 1)


class InterpreterParityTest(unittest.TestCase):
    def test_expected(self):
        self.assertEqual(run_interpreter(), EXPECTED)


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
                System.out.println("ERR: " + e.getCause());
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
            lines = [normalize(x)
                     for x in proc.stdout.strip().splitlines()]
        self.assertEqual(lines, EXPECTED)
        self.assertEqual(lines, run_interpreter())


if __name__ == "__main__":
    unittest.main()
