#!/usr/bin/env python3
# اختبارات انحدار wave9: صيد أخطاء تفاضلي 500 برنامج
# (عضو/أصناف/قواميس/تزامن/واجهة) مفسر ضد Java مولدة على JVM.
# العيوب اللي اتصلحت وبيغطيها الملف ده:
# 1) طريقة صنف كقيمة (متغير د = س.احسب) كانت بتطلع Java غير
#    صالحة ((Cls) س).طريقة من غير أقواس، وعلى مستقبل مجهول
#    كانت بترمي «مفيش عضو».
# 2) أنواع المتغيرات (var_types) كانت بتتسرب بين الدوال: نفس
#    الاسم في دالتين بصنفين مختلفين يطلع cast لصنف غلط.
# 3) مفتاح قاموس بنفس اسم عملية مجموعة ({"مفاتيح": 16}.مفاتيح())
#    كان بينادي العملية في Java بدل خطأ «مش دالة» زي المفسر.
# 4) م.منتهية/ملغاة على نتيجة دالة غير_متزامن (CompletableFuture)
#    وقناة.طول كانوا بيرموا في Java.
# 5) كرر س في قناة (متغير) كان cast لقائمة وينهار.
# 6) نوع(حالة/نسخة/مهمة/قناة) كان «عنصر واجهة» في Java.
# 7) عداد_حالة() من غير قيمة: فاضي في المفسر وصفر ضمني في Java.
# 8) انشئ الأب ماكانش بيتنفذ لما الابن يعرف انشئ وينادي
#    الأب(...) — النداء الافتراضي من منشئ الأب كان بيروح
#    لانشئ الابن الفارغ.
# 9) حقل مش معلن على متغير معروف النوع كان بيكسر javac بدل
#    خطأ عربي/سمة ديناميكية زي المفسر.
# شغلها: python3 tests/test_member_access_wave9.py
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


SRC = """
صنف كائن_و9 {
    متغير قيمة = 5
    دالة انشئ(ق = 5) { نفسه.قيمة = ق }
    دالة احسب(ض = 2) { رجع نفسه.قيمة * ض }
    دالة رابط() { متغير د = نفسه.احسب رجع د() }
}
صنف آخر_و9 { متغير زيادة = 7 }
دالة أولى_و9() { متغير س = كائن_و9(10) رجع نص(س.قيمة) }
دالة تانية_و9() { متغير س = آخر_و9() رجع نص(س.زيادة) }
صنف أساس_و9 {
    متغير ق = 24
    دالة انشئ(ق) { نفسه.ق = ق }
    دالة وصف() { رجع "أساس" + نص(نفسه.ق) }
}
صنف فرع_و9 يرث أساس_و9 {
    دالة انشئ(ق) { الأب(ق + 8) }
    دالة وصف() { رجع "فرع:" + الأب.وصف() }
}
غير_متزامن دالة جلب_و9(ق) { رجع ق + 1 }
دالة اختبار_و9() {
    متغير نتائج = []
    متغير س = كائن_و9(10)
    متغير د = س.احسب
    ضيف(نتائج, نص(د(3)))
    ضيف(نتائج, نص(د()))
    ضيف(نتائج, نص(س.رابط()))
    متغير قائمة = [كائن_و9(4)]
    متغير د2 = قائمة[0].احسب
    ضيف(نتائج, نص(د2(5)))
    دالة جلب_قائمة() { رجع [كائن_و9(6)] }
    ضيف(نتائج, نص(جلب_قائمة()[0].احسب()))
    ضيف(نتائج, أولى_و9() + "/" + تانية_و9())
    ضيف(نتائج, فرع_و9(24).وصف())
    متغير قاموس = {"مفاتيح": 16}
    حاول { ضيف(نتائج, نص(قاموس.مفاتيح())) } امسك خ { ضيف(نتائج, "خطأ مفاتيح") }
    متغير م = جلب_و9(41)
    ضيف(نتائج, نص(انتظر م) + "/" + نص(م.منتهية) + "/" + نص(م.ملغاة))
    متغير قناة_تجربة = قناة(سعة = 2)
    قناة_تجربة.ابعت(7)
    ضيف(نتائج, نص(قناة_تجربة.طول) + "/" + نص(قناة_تجربة.سعة)
         + "/" + نص(قناة_تجربة.مقفولة))
    قناة_تجربة.اقفل()
    متغير مجموع = 0
    كرر عنصر في قناة_تجربة { مجموع += عنصر }
    ضيف(نتائج, نص(مجموع))
    متغير ح = عداد_حالة()
    ضيف(نتائج, نص(قيمة_الحالة(ح)) + "/" + نص(زود_الحالة(ح, 3)))
    حاول { ضيف(نتائج, نص(زود_الحالة(تفاعلي(فاضي)))) }
    امسك خ { ضيف(نتائج, "خطأ حالة") }
    ضيف(نتائج, نوع(ح) + "/" + نوع(س) + "/" + نوع(قناة_تجربة)
         + "/" + نوع(تدفق_من([1])) + "/" + نوع(جلب_و9(1)))
    حاول { ضيف(نتائج, نص(س.مش_موجود)) } امسك خ { ضيف(نتائج, "خطأ حقل") }
    س.جديد = 9
    ضيف(نتائج, نص(س.جديد) + "/" + نص(س["جديد"]))
    متغير مفاتيح_قاموس = []
    كرر مفتاح في {"أ": 1، "ب": 2} { ضيف(مفاتيح_قاموس, مفتاح) }
    ضيف(نتائج, مفاتيح_قاموس.وصل(","))
    رجع نتائج.وصل(" | ")
}
"""

EXPECTED = ("30 | 20 | 20 | 20 | 12 | 10/7 | فرع:أساس32 | خطأ مفاتيح | "
            "42/صح/غلط | 1/2/غلط | 7 | 0/3 | خطأ حالة | "
            "حالة/كائن_و9/قناة/تدفق/مستقبل | خطأ حقل | 9/9 | أ,ب")


def _interp():
    out = io.StringIO()
    Interpreter(out=out).run(SRC + "\nاطبع اختبار_و9()\n")
    got = out.getvalue().strip()
    assert got == EXPECTED, f"مفسر: {got!r} != {EXPECTED!r}"
check("مفسر: كل عيوب wave9", _interp)


def _java():
    javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
    java_bin = os.path.join(ROOT, ".toolchain", "jdk", "bin", "java")
    android_jar = os.path.join(
        ROOT, ".toolchain", "android-sdk", "platforms", "android-34",
        "android.jar")
    if not all(os.path.exists(p) for p in (javac, java_bin, android_jar)):
        print("    - تخطي تشغيل Java: الأدوات مش موجودة")
        return
    java, _app, _perms = transpile(
        SRC + '\nتطبيق "فحص" { عنوان اختبار_و9() }\n')
    match = re.search(r"private Object (v_\w+)\(\) \{ // اختبار_و9", java)
    assert match, "الدالة المولدة اختبار_و9 مش موجودة"
    harness = """
import java.lang.reflect.*;
import sun.misc.Unsafe;
public class Harness {
  public static void main(String[] a) throws Exception {
    Field f = Unsafe.class.getDeclaredField("theUnsafe");
    f.setAccessible(true);
    Unsafe u = (Unsafe) f.get(null);
    Class<?> c = Class.forName("com.mostafa.sahlapp.MainActivity");
    Object inst = u.allocateInstance(c);
    Method m = c.getDeclaredMethod(a[0]);
    m.setAccessible(true);
    try {
      System.out.println(m.invoke(inst));
    } catch (InvocationTargetException e) {
      System.out.println("ERR: " + e.getCause());
      System.exit(1);
    }
  }
}
"""
    runtime = []
    for dirpath, _dirs, files in os.walk(os.path.join(ROOT, "runtime")):
        runtime += [os.path.join(dirpath, f) for f in files
                    if f.endswith(".java")]
    with tempfile.TemporaryDirectory() as tmp:
        pkg = os.path.join(tmp, "com", "mostafa", "sahlapp")
        os.makedirs(pkg)
        with open(os.path.join(pkg, "MainActivity.java"), "w",
                  encoding="utf-8") as fh:
            fh.write(java)
        with open(os.path.join(tmp, "Harness.java"), "w") as fh:
            fh.write(harness)
        classes = os.path.join(tmp, "classes")
        proc = subprocess.run(
            [javac, "-encoding", "UTF-8", "-cp", android_jar, "-d", classes]
            + runtime + [os.path.join(pkg, "MainActivity.java"),
                         os.path.join(tmp, "Harness.java")],
            capture_output=True, text=True, timeout=600)
        assert proc.returncode == 0, f"javac فشل:\n{proc.stderr[:2000]}"
        proc = subprocess.run(
            [java_bin, "-cp", classes + ":" + android_jar,
             "Harness", match.group(1)],
            capture_output=True, text=True, timeout=120)
        got = proc.stdout.strip()
        assert got == EXPECTED, f"Java: {got!r} != {EXPECTED!r} {proc.stderr[:500]}"
check("Java مولدة: نفس ناتج المفسر بالظبط", _java)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
