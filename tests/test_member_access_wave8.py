#!/usr/bin/env python3
# اختبار انحدار wave8: كراش موسيقى سهل عند الفتح
# RuntimeException مفيش عنصر «اسم_المقطع» في onCreate.
#
# السبب: وصول لحقل نسخة صنف عبر متغير نوعه مش معروف للمترجم
# (جاي من دالة/قائمة، زي مقطع_عند(0) في examples/music) كان
# بيتحول في codegen لـ SahlRT.get(نسخة, "اسم_المقطع") وهي بتشتغل
# على قاموس/قائمة/نص بس، فترمي على أي نسخة صنف. المفسر كان
# بيقرا الحقل عادي، فاختبار الدخان بالمفسر عدّى والـAPK وقع.
# الإصلاح: codegen بيطلع __sahlGetMember/__sahlSetMember لأي
# وصول بنقطة، وSahlRT.get/set فيهم احتياطي انعكاس للمفتاح
# الديناميكي. الاختبار ده بيشغل نفس البرنامج بالمفسر وبـJava
# المولدة فعلياً (javac + JVM) وبيقارن، وبيأكد شكل الكود
# المولد عشان تراجع codegen مايتغطاش باحتياطي الـruntime.
# شغلها: python3 tests/test_member_access_wave8.py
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


# نفس نمط الموسيقى بالظبط: صنف + قائمة نسخ + دالة بترجع عنصر
# + متغير من غير نوع معلن بيقرا/يكتب حقول، زائد معامل مستقبل،
# وحقل موروث، وقاموس بنقطة، ومفتاح ديناميكي، ووصول آمن.
SRC = """
صنف مقطع_موسيقي {
    متغير اسم_المقطع = ""
    متغير فنان_المقطع = ""
    متغير عدد_التشغيل = 0
    دالة انشئ(اسم_جديد، فنان_جديد) {
        نفسه.اسم_المقطع = اسم_جديد
        نفسه.فنان_المقطع = فنان_جديد
    }
    دالة سطر_العرض() { رجع نفسه.اسم_المقطع + " — " + نفسه.فنان_المقطع }
}
صنف مقطع_مميز يرث مقطع_موسيقي {
    متغير شارة_المقطع = "مميز"
}
دالة كل_المقاطع() {
    رجع [مقطع_موسيقي("أغنية أولى", "فنان أ"),
         مقطع_مميز("أغنية تانية", "فنان ب")]
}
دالة مقطع_عند(مؤشر_المطلوب) {
    متغير مقاطع_القائمة = كل_المقاطع()
    رجع مقاطع_القائمة[مؤشر_المطلوب % طول(مقاطع_القائمة)]
}
دالة اسم_من_معامل(مقطع_معامل) { رجع مقطع_معامل.اسم_المقطع }
دالة طبق_على(دالة_معامل، قيمة_معامل) { رجع دالة_معامل(قيمة_معامل) }
دالة ضعف_قيمة(قيمة_ضعف) { رجع قيمة_ضعف * 2 }
دالة اختبار_العضو() {
    متغير مقطع_البطاقة = مقطع_عند(0)
    متغير نتائج = []
    ضيف(نتائج, مقطع_البطاقة.اسم_المقطع)
    ضيف(نتائج, مقطع_البطاقة.فنان_المقطع)
    ضيف(نتائج, مقطع_البطاقة.سطر_العرض())
    مقطع_البطاقة.اسم_المقطع = "اسم متعدل"
    مقطع_البطاقة.عدد_التشغيل += 3
    ضيف(نتائج, مقطع_البطاقة.اسم_المقطع)
    ضيف(نتائج, نص(مقطع_البطاقة.عدد_التشغيل))
    ضيف(نتائج, اسم_من_معامل(مقطع_عند(1)))
    متغير مميز_حالي = مقطع_عند(1)
    ضيف(نتائج, مميز_حالي.اسم_المقطع)
    ضيف(نتائج, مميز_حالي.شارة_المقطع)
    مميز_حالي.فنان_المقطع = "فنان موروث متعدل"
    ضيف(نتائج, مميز_حالي.فنان_المقطع)
    متغير مفتاح_ديناميكي = "اسم_المقطع"
    ضيف(نتائج, مقطع_البطاقة[مفتاح_ديناميكي])
    مقطع_البطاقة[مفتاح_ديناميكي] = "اسم ديناميكي"
    ضيف(نتائج, مقطع_البطاقة.اسم_المقطع)
    متغير قاموس_تجربة = {"عنوان": "قيمة قاموس", "عدد": 7}
    ضيف(نتائج, قاموس_تجربة.عنوان)
    قاموس_تجربة.عنوان = "قاموس متعدل"
    ضيف(نتائج, قاموس_تجربة.عنوان)
    ضيف(نتائج, نص(قاموس_تجربة["عدد"]))
    متغير قاموس_طول = {"طول": 5}
    ضيف(نتائج, نص(قاموس_طول.طول))
    متغير قائمة_تجربة = [3, 1, 2]
    ضيف(نتائج, نص(قائمة_تجربة.طول))
    ضيف(نتائج, نص(قائمة_تجربة.مرتبة()))
    متغير دالة_ترتيب = قائمة_تجربة.مرتبة
    ضيف(نتائج, نص(دالة_ترتيب()))
    ضيف(نتائج, نص(طبق_على(دالة(س) { رجع س + 1 }, 41)))
    متغير دالة_مستعارة = ضعف_قيمة
    ضيف(نتائج, نص(دالة_مستعارة(21)))
    ضيف(نتائج, نص(طبق_على(ضعف_قيمة, 10)))
    متغير صنف_مستعار = مقطع_موسيقي
    متغير مقطع_مستعار = صنف_مستعار("من صنف مستعار", "فنان ج")
    ضيف(نتائج, مقطع_مستعار.اسم_المقطع)
    متغير فاضي_تجربة = فاضي
    ضيف(نتائج, نص(فاضي_تجربة?.اسم_المقطع))
    ضيف(نتائج, مقطع_البطاقة?.اسم_المقطع)
    حاول {
        متغير مفقود = مقطع_البطاقة.حقل_مش_موجود
        ضيف(نتائج, "مفيش خطأ؟")
    } امسك خطأ_تجربة {
        ضيف(نتائج, "خطأ حقل مفقود")
    }
    حاول {
        متغير مفقود_قاموس = قاموس_تجربة.مفتاح_مش_موجود
        ضيف(نتائج, "مفيش خطأ قاموس؟")
    } امسك خطأ_تجربة {
        ضيف(نتائج, "خطأ مفتاح مفقود")
    }
    رجع نتائج.وصل(" | ")
}
"""

EXPECTED = ("أغنية أولى | فنان أ | أغنية أولى — فنان أ | اسم متعدل | 3 | "
            "أغنية تانية | أغنية تانية | مميز | فنان موروث متعدل | "
            "اسم متعدل | اسم ديناميكي | قيمة قاموس | قاموس متعدل | 7 | "
            "5 | 3 | [1، 2، 3] | [1، 2، 3] | 42 | 42 | 20 | "
            "من صنف مستعار | "
            "فاضي | اسم ديناميكي | خطأ حقل مفقود | خطأ مفتاح مفقود")


def run_interp():
    out = io.StringIO()
    Interpreter(out=out).run(SRC + "\nاطبع اختبار_العضو()\n")
    return out.getvalue().strip()


def _interp():
    got = run_interp()
    assert got == EXPECTED, f"مفسر: {got!r} != {EXPECTED!r}"
check("مفسر: حقل نسخة من دالة/قائمة قراءة وكتابة وموروث وديناميكي",
      _interp)


def generated_java():
    java, _app, _perms = transpile(
        SRC + '\nتطبيق "فحص" { عنوان اختبار_العضو() }\n')
    return java


def _codegen_shape():
    java = generated_java()
    # تراجع codegen لشكل الكراش الأصلي لازم يفشل هنا حتى لو
    # احتياطي SahlRT غطاه وقت التشغيل
    bad_get = re.findall(r'SahlRT\.get\([^,]+, "[^"]*"\)', java)
    assert not bad_get, f"SahlRT.get بمفتاح حرفي لسه موجود: {bad_get}"
    bad_set = re.findall(r'SahlRT\.set\([^,]+, "[^"]*"', java)
    assert not bad_set, f"SahlRT.set بمفتاح حرفي لسه موجود: {bad_set}"
    assert "__sahlGetMember(" in java, "مفيش __sahlGetMember في المولد"
    assert "__sahlSetMember(" in java, "مفيش __sahlSetMember في المولد"
check("codegen: وصول بنقطة بيطلع __sahlGetMember/__sahlSetMember",
      _codegen_shape)


def _java_run():
    javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
    java_bin = os.path.join(ROOT, ".toolchain", "jdk", "bin", "java")
    android_jar = os.path.join(
        ROOT, ".toolchain", "android-sdk", "platforms", "android-34",
        "android.jar")
    if not all(os.path.exists(p) for p in (javac, java_bin, android_jar)):
        print("    - تخطي تشغيل Java: الأدوات مش موجودة")
        return
    java = generated_java()
    match = re.search(r"private Object (v_\w+)\(\) \{ // اختبار_العضو"
                      r"(?: \(سطر \d+\))?\n", java)
    assert match, "الدالة المولدة اختبار_العضو مش موجودة"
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
        assert proc.returncode == 0, "javac فشل:\n" + proc.stderr[:3000]
        proc = subprocess.run(
            [java_bin, "-cp", classes + os.pathsep + android_jar, "Harness",
             match.group(1)],
            capture_output=True, text=True, timeout=300)
        assert proc.returncode == 0, \
            f"Java المولدة وقعت: {proc.stdout} {proc.stderr[:2000]}"
        got = proc.stdout.strip()
    assert got == EXPECTED, f"Java: {got!r} != {EXPECTED!r}"
    assert got == run_interp(), "Java والمفسر مش متطابقين"
check("Java مولدة بتتنفذ: نفس نتيجة المفسر بالظبط (نمط كراش الموسيقى)",
      _java_run)

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
