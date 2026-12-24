#!/usr/bin/env python3
# اختبارات موجة 19: أداء المترجم/المفسر/Java + فاز صحة وتفاضلي.
# شغلها: python3 tests/test_wave19_perf_fuzz.py
#
# إصلاحات اتوجدت بالفاز التفاضلي (89 جسم + 300 مولد):
# - التقاط متغير الحلقة في Java كان حقلاً مشتركاً (333 بدل 123):
#   خلية Object[] جديدة كل لفة لمتغير الحلقة والتعريفات المباشرة.
# - ارمي قيمة غير نصية كانت بتفقد نوعها في Java ("42"+1): SahlThrow.
# - تكرار القائمة [1]*3 كان ناقصاً في Java وسقف النص غايب.
# - فحص النداء الدلالي كان بيحكم بتوقيع أول تعريف بالاسم ويرفض
#   تظليل/تكرار أسماء في نطاقات مختلفة.
# - حرفي -9223372036854775808 كان بيكسر javac، و1<<64 كان بيلف
#   بصمت في Java (بقى خطأ صريح؛ الأرقام الضخمة حد تمثيل موثق).
# أداء (قياسات A/B متداخلة في docs/perf-fuzz-wave19.md):
# مفسر ~1.10x، تحويل 300 دالة ~2.2x، Java فيب/حلقة أضعاف.
import cProfile
import io
import os
import pstats
import random
import re
import signal
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import Interpreter, SahlError  # noqa: E402
from transpiler import transpile  # noqa: E402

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


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue().strip()


def eq(got, want):
    assert got == want, f"expected {want!r} got {got!r}"


# ============ 1) فحص دلالي: تظليل وتكرار أسماء ============
def _semantic_shadowing():
    cases = [
        # دالة داخلية بنفس الاسم في دالتين بتوقيعين مختلفين
        ("""
دالة أولى() { دالة ف(أ) { رجع أ } رجع ف(1) }
دالة تانية() { دالة ف(أ = 5) { رجع أ } رجع ف() }
اطبع أولى() اطبع تانية()""", "1\n5"),
        # معامل بيظلل دالة عامة وبيتنادى كدالة
        ("""
دالة ف(أ) { رجع أ }
دالة غ(ف) { رجع ف(1، 2، 3) }
اطبع غ(دالة(أ، ب، ج) { رجع أ + ب + ج })""", "6"),
        # متغير محلي بيظلل دالة عامة
        ("""
دالة ف(أ) { رجع أ }
دالة غ() { متغير ف = دالة(أ، ب) { رجع أ + ب } رجع ف(1، 2) }
اطبع غ()""", "3"),
        # صنف بنفس الاسم في نطاقين
        ("""
دالة أولى() { صنف نقطة { متغير س = 1 } رجع نقطة().س }
دالة تانية() { صنف نقطة { متغير س = 2 دالة انشئ(ق) { نفسه.س = ق } } رجع نقطة(9).س }
اطبع أولى() اطبع تانية()""", "1\n9"),
    ]
    for src, want in cases:
        eq(run(src), want)
        transpile(src + '\nتطبيق "س" { عنوان "س" }\n')  # مايترفضش دلالياً
    # الاسم الواضح الوحيد لسه بيتحقق ساكناً
    try:
        transpile('دالة ف(أ) { رجع أ } اطبع ف()\nتطبيق "س" { عنوان "س" }\n')
        raise AssertionError("كان لازم يترفض دلالياً")
    except SahlError as e:
        assert "ناقصه قيمة المعامل" in str(e), e
check("دلالي: تظليل/تكرار أسماء مايترفضش، والواضح لسه بيتحقق",
      _semantic_shadowing)


# ============ 2) تفاضلي مفسر/Java: أجسام ثابتة + مولدة ============
DIFF_BODIES = [
    # التقاط لكل لفة (خلايا)
    'متغير دوال = [] كرر ع من 1 الى 3 { ضيف(دوال، دالة() { رجع ع }) } رجع نص(دوال[0]()) + نص(دوال[1]()) + نص(دوال[2]())',
    'متغير دوال = [] كرر ع في [10،20،30] { متغير س = ع + 1 ضيف(دوال، دالة() { رجع س }) } رجع نص(دوال[0]()) + "|" + نص(دوال[2]())',
    'متغير دوال = [] متغير ع = 0 طالما ع < 3 { متغير س = ع * 10 ضيف(دوال، دالة() { رجع س }) ع += 1 } رجع نص(دوال[0]()) + "|" + نص(دوال[1]()) + "|" + نص(دوال[2]())',
    'متغير دوال = [] كرر ع من 1 الى 2 { كرر ص من 1 الى 2 { ضيف(دوال، دالة() { رجع ع * 10 + ص }) } } متغير م = "" كرر د في دوال { م += نص(د()) + "." } رجع م',
    # عداد إغلاق مشترك لسه مشترك (مش خلية حلقة)
    'دالة صانع() { متغير عداد = 0 رجع دالة() { عداد += 1 رجع عداد } } متغير ع = صانع() رجع نص(ع()) + نص(ع()) + نص(ع())',
    # معامل لامبدا بنفس اسم متغير الحلقة بيظلله
    'متغير دوال = [] كرر ع من 1 الى 2 { ضيف(دوال، دالة(ع) { رجع ع * 100 }) } رجع نص(دوال[0](7)) + "|" + نص(دوال[1](8))',
    # تعيين متغير الحلقة جوه اللامبدا بيأثر على خليته بس
    'متغير دوال = [] كرر ع من 1 الى 3 { ضيف(دوال، دالة() { ع += 10 رجع ع }) } رجع نص(دوال[0]()) + "|" + نص(دوال[0]()) + "|" + نص(دوال[1]())',
    # ارمي بقيمة بنوعها
    'حاول { ارمي 42 } امسك خطأ { رجع نص(خطأ + 1) }',
    'حاول { ارمي [1،2] } امسك خطأ { رجع نص(خطأ[0] + خطأ[1]) }',
    'حاول { ارمي صح } امسك خطأ { رجع نص(خطأ و "نعم") }',
    'حاول { متغير س = 1 / 0 رجع "لا" } امسك خطأ { رجع "اتمسك" }',
    # تكرار قائمة/نص
    'متغير ق = [[0]] * 3 ق[0][0] = 9 رجع نص(ق)',
    'رجع نص("اب" * 0) + "|" + نص(طول([1] * 0)) + "|" + نص("اب" * -1) + "|" + نص(3 * [7])',
    'حاول { رجع نص("أ" * 2.5) } امسك خطأ { رجع "اتمسك" }',
    'حاول { رجع نص(طول("أ" * 20000000)) } امسك خطأ { رجع "اتمسك" }',
    'حاول { رجع نص(طول([0] * 20000000)) } امسك خطأ { رجع "اتمسك" }',
    # أرقام حدودية
    'رجع نص(-9223372036854775808)',
    'حاول { رجع نص(1 << 64) } امسك خطأ { رجع "اتمسك" }',
    'رجع نص(1 << 62) + "|" + نص(9007199254740992 + 2)',
    # بتات ومركب وانتشار وتفكيك ومتغير عدد
    'متغير س = 12 س &= 10 س <<= 2 رجع نص(س) + "|" + نص(~س) + "|" + نص(صح ^ غلط)',
    'متغير [أ، ب، ...باقي] = [1،2،3،4] أ، ب = ب، أ رجع نص(أ) + "|" + نص(ب) + "|" + نص(باقي)',
    'دالة جمع(...قيم) { متغير م = 0 كرر ق في قيم { م += ق } رجع م } رجع نص(جمع(1،2،3)) + "|" + نص(جمع(...[4،5]))',
    'رجع نص(0 او 7) + "|" + نص(5 و 9) + "|" + نص([] او [1]) + "|" + نص(0 ?: 7)',
    'متغير س = 5 رجع نص(س++) + "|" + نص(++س) + "|" + نص(--س) + "|" + نص(س)',
    # دوال داخلية بنفس الاسم بتوقيعات مختلفة (نطاق لكل تعريف)
    'دالة أولى() { دالة مساعد(أ) { رجع أ } رجع مساعد(1) } دالة تانية() { دالة مساعد(أ = 5) { رجع أ } رجع مساعد() } رجع نص(أولى()) + "|" + نص(تانية())',
    'دالة مساعد(ن) { لو ن <= 1 { رجع 1 } رجع ن * مساعد(ن - 1) } رجع نص(مساعد(5))',
    'دالة أولى() { صنف نقطة { متغير س = 1 } رجع نقطة().س } دالة تانية() { صنف نقطة { متغير س = 2 دالة انشئ(ق) { نفسه.س = ق } } رجع نقطة(9).س } رجع نص(أولى()) + "|" + نص(تانية())',
]


def _gen_body(rng, uid):
    a, b, c = (rng.randint(-20, 50) for _ in range(3))
    kind = rng.randrange(10)
    if kind == 0:
        return (f"متغير س = {a} س {rng.choice(['&=','|=','^=','<<=','>>=','%=','//='])} "
                f"{rng.randint(1, 7)} رجع نص(س)")
    if kind == 1:
        return (f"متغير ق = [{a}،{b}،{c}] متغير ر = [{rng.randint(0, 9)}، ...ق] "
                f"رجع نص(ر) + \"|\" + نص(طول(ر))")
    if kind == 2:
        return (f"متغير دوال = [] كرر ع من {rng.randint(0, 3)} الى {rng.randint(4, 7)} "
                f"{{ متغير س = ع * {rng.randint(2, 5)} ضيف(دوال، دالة() {{ رجع س }}) }} "
                f"متغير م = \"\" كرر د في دوال {{ م += نص(د()) + \".\" }} رجع م")
    if kind == 3:
        return (f"حاول {{ ارمي {rng.choice([str(a), '[1،2]', 'صح', 'فاضي'])} }} "
                f"امسك خطأ {{ رجع نص(خطأ) }}")
    if kind == 4:
        return (f"متغير ق = [{a}،{b}،{c}] رجع نص(ق * {rng.randint(0, 3)}) + \"|\" + "
                f"نص(\"اب\" * {rng.randint(-1, 3)})")
    if kind == 5:
        return (f"رجع نص({a} & {abs(b) + 1}) + \"|\" + نص({a} | {abs(c)}) + \"|\" + "
                f"نص({rng.randint(1, 9)} << {rng.randint(0, 20)})")
    if kind == 6:
        return (f"متغير ق = {{\"أ\": {a}، \"ب\": {b}}} متغير ر = {{...ق، \"ب\": {c}}} "
                f"رجع نص(ر[\"أ\"] + ر[\"ب\"])")
    if kind == 7:
        return (f"رجع نص({a} او {b}) + \"|\" + نص({a} و {b}) + \"|\" + "
                f"نص({rng.choice(['فاضي', '0', '[]', 'غلط'])} ?: {c})")
    if kind == 8:
        return (f"متغير ق = [{a}،{b}،{c}،{a}] رجع نص(ق.فريدة().مرتبة()) + \"|\" + "
                f"نص(ق.مجموع()) + \"|\" + نص(ق.متوسط())")
    return (f"دالة مساعد{uid}(أ، ...باقي) {{ متغير م = أ كرر ق في باقي {{ م += ق }} رجع م }} "
            f"رجع نص(مساعد{uid}({a}،{b}،{c}))")


def _differential():
    javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
    java_bin = os.path.join(ROOT, ".toolchain", "jdk", "bin", "java")
    android_jar = os.path.join(
        ROOT, ".toolchain", "android-sdk", "platforms", "android-34",
        "android.jar")
    if not all(os.path.exists(p) for p in (javac, java_bin, android_jar)):
        print("    - تخطي التفاضلي: أدوات Java مش موجودة")
        return
    rng = random.Random(424242)
    bodies = DIFF_BODIES + [_gen_body(rng, i) for i in range(200)]
    names = [f"ف{i}" for i in range(len(bodies))]
    src = "\n".join(f"دالة {n}() {{ {b} }}" for n, b in zip(names, bodies))
    interp_src = src + "\n" + "\n".join(
        f'حاول {{ اطبع {n}() }} امسك خطأ {{ اطبع "ERR" }}' for n in names)
    interp_lines = run(interp_src).split("\n")
    java, _app, _perms = transpile(
        src + '\nتطبيق "فحص" { عنوان "س" }\n')
    methods = {}
    for name in names:
        m = re.search(r"private Object (v_\w+)\(\) \{ // "
                      + re.escape(name) + r"(?: \(سطر \d+\))?\n", java)
        assert m, name
        methods[name] = m.group(1)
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
    for (String name : a) {
      try {
        Method m = c.getDeclaredMethod(name);
        m.setAccessible(true);
        System.out.println(m.invoke(inst));
      } catch (InvocationTargetException e) {
        System.out.println("ERR");
      }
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
            [java_bin, "-cp", classes + os.pathsep + android_jar, "Harness"]
            + [methods[n] for n in names],
            capture_output=True, text=True, timeout=300)
        assert proc.returncode == 0, proc.stderr[:2000]
        java_lines = proc.stdout.strip().split("\n")
    # حد تمثيل معروف: 1<<64 المفسر بيطلع الرقم الضخم وJava خطأ صريح
    diffs = [(names[i], interp_lines[i], java_lines[i])
             for i in range(len(names))
             if interp_lines[i] != java_lines[i]
             and not (interp_lines[i] == "18446744073709551616"
                      and java_lines[i] == "اتمسك")]
    assert not diffs, f"اختلافات مفسر/Java: {diffs[:5]}"
    print(f"    تفاضلي: {len(names)} برنامج متطابق (عدا حد 1<<64 الموثق)")
check("تفاضلي مفسر/Java: خلايا التقاط/ارمي/تكرار/بتات + 200 مولد",
      _differential)


# ============ 3) فاز طفرات: مفسر + محول، من غير كراش بايثون ============
class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def _mutation_fuzz():
    signal.signal(signal.SIGALRM, _alarm)
    seeds = [
        'دالة ف(أ، ب = 2) { رجع أ * ب } اطبع ف(21)',
        'متغير ق = [3،1،2] اطبع ق.مرتبة() اطبع ق.حول(دالة(س) { رجع س + 1 })',
        'صنف نقطة { متغير س = 0 دالة انشئ(ق) { نفسه.س = ق } } اطبع نقطة(21).س',
        'متغير [أ، ...باقي] = [1،2،3] اطبع أ اطبع باقي',
        'حاول { ارمي [1،2] } امسك خطأ { اطبع خطأ } اخيرا { اطبع "تم" }',
        'متغير س = 5 س++ اطبع س اطبع 12 & 10 اطبع 1 << 8',
        'طابق [1،2] { حالة [أ، ب] لو أ < ب => اطبع "أصغر" حالة _ => اطبع "غير" }',
        'دالة جمع(...قيم) { رجع قيم } اطبع جمع(...[1،2،3])',
        'متغير ق = {"أ": {"ب": [1،2،3]}} اطبع ق["أ"]["ب"][1:3]',
        'تعداد لون { أحمر، أخضر = 5 } اطبع لون.أخضر.القيمة',
        'غير_متزامن دالة ف() { رجع 42 } اطبع انتظر ف()',
        'متغير ق: قائمة<رقم> = [1،2] متغير س: رقم|نص = "أ" اطبع ق اطبع س',
    ]
    tokens = ["متغير", "ثابت", "اطبع", "لو", "ولا", "طالما", "كرر", "من",
              "الى", "في", "دالة", "رجع", "اقطع", "صح", "غلط", "فاضي",
              "صنف", "حاول", "امسك", "ارمي", "و", "او", "مش", "س", "ق",
              "طول", "نص", "0", "1", "99", "3.5", "1e999", "0xFF", '"أ"',
              "+", "-", "*", "/", "//", "%", "**", "==", "<", "=", "+=",
              "&=", "<<", "&", "|", "~", "(", ")", "{", "}", "[", "]",
              "،", ":", ".", "..", "?.", "?:", "=>", "@", "؟", "!", ";",
              "نفسه", "طابق", "حالة", "استورد", "انتظر", "...", "++",
              "$", "#", "\\", "'", "<رقم>", "خطوة", "تعداد"]
    rng = random.Random(20261224)
    outcomes, crashes = {}, []
    for _ in range(1500):
        toks = rng.choice(seeds).replace("{", " { ").replace(
            "}", " } ").replace("(", " ( ").replace(")", " ) ").split()
        for _op in range(rng.randint(1, 4)):
            if not toks:
                break
            op, pos = rng.random(), rng.randrange(len(toks))
            if op < 0.35:
                toks[pos] = rng.choice(tokens)
            elif op < 0.55:
                del toks[pos]
            elif op < 0.75:
                toks.insert(pos, rng.choice(tokens))
            elif op < 0.9:
                toks.insert(pos, toks[pos])
            else:
                pos2 = rng.randrange(len(toks))
                toks[pos], toks[pos2] = toks[pos2], toks[pos]
        src = " ".join(toks)
        signal.setitimer(signal.ITIMER_REAL, 0.5)
        try:
            Interpreter(out=io.StringIO()).run(src)
            result = "interp-ok"
        except SahlError:
            result = "interp-err"
        except _Timeout:
            result = "interp-timeout"
        except BaseException as e:
            result = f"CRASH-interp:{type(e).__name__}:{e}"
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        outcomes[result.split(":")[0]] = \
            outcomes.get(result.split(":")[0], 0) + 1
        if result.startswith("CRASH"):
            crashes.append((src, result))
            continue
        signal.setitimer(signal.ITIMER_REAL, 2.0)
        try:
            transpile(src + '\nتطبيق "فحص" { عنوان "س" }\n')
            result = "transpile-ok"
        except SahlError:
            result = "transpile-err"
        except _Timeout:
            result = "transpile-timeout"
        except BaseException as e:
            result = f"CRASH-transpile:{type(e).__name__}:{e}"
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        outcomes[result.split(":")[0]] = \
            outcomes.get(result.split(":")[0], 0) + 1
        if result.startswith("CRASH"):
            crashes.append((src, result))
    print(f"    طفرات 1500: {outcomes}")
    assert not crashes, crashes[:3]
    assert outcomes.get("interp-timeout", 0) <= 5, outcomes
check("فاز طفرات 1500: مفسر+محول، SahlError بس من غير كراش",
      _mutation_fuzz)


def _unicode_fuzz():
    signal.signal(signal.SIGALRM, _alarm)
    rng = random.Random(777)
    crashes = []
    for _ in range(1000):
        src = "".join(
            chr(rng.choice([rng.randint(0, 0x2fff),
                            rng.randint(0x600, 0x6ff),
                            rng.randint(32, 126)]))
            for _ in range(rng.randint(1, 60)))
        signal.setitimer(signal.ITIMER_REAL, 0.5)
        try:
            Interpreter(out=io.StringIO()).run(src)
        except (SahlError, _Timeout):
            pass
        except BaseException as e:
            crashes.append((src, f"{type(e).__name__}:{e}"))
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    assert not crashes, crashes[:3]
check("فاز يونيكود عشوائي 1000: من غير كراش", _unicode_fuzz)


# ============ 4) حراسات أداء حتمية + توقيت واسع ============
def _perf_guards():
    # lookup_annots مايتناداش في حلقة من غير تعليقات @
    interp = Interpreter(out=io.StringIO())
    profile = cProfile.Profile()
    profile.enable()
    interp.run("متغير م = 0 كرر ع من 1 الى 50000 { م += ع } اطبع م")
    profile.disable()
    counts = {}
    for (_f, _l, name), (_cc, nc, _tt, _ct, _callers) in \
            pstats.Stats(profile).stats.items():
        counts[name] = counts.get(name, 0) + nc
    assert counts.get("lookup_annots", 0) == 0, counts
    # فرع لو من غير تعريفات مايعملش Env كل نداء
    interp2 = Interpreter(out=io.StringIO())
    interp2.run("دالة ف(ن) { لو ن < 2 { رجع ن } رجع ف(ن - 1) + ف(ن - 2) }")
    profile = cProfile.Profile()
    profile.enable()
    interp2.run("اطبع ف(15)")
    profile.disable()
    import inspect
    from sahl_lang.interpreter import Env
    env_line = inspect.getsourcelines(Env.__init__)[1]
    env_inits = 0
    for (fname, line_no, name), (_cc, nc, _tt, _ct, _callers) in \
            pstats.Stats(profile).stats.items():
        if name == "__init__" and fname.endswith("interpreter.py") \
                and line_no == env_line:
            env_inits += nc
    # نداءات ف(15) = 1973 نطاق دالة + قليل؛ قبل موجة 19 كان فيه
    # Env فرع إضافي لكل نداء تقريباً (الضعف)
    assert env_inits < 2600, env_inits
    # stmt_exprs: جدول ثابت مش قاموس جديد كل نداء
    from sahl_lang import ast_utils
    assert ast_utils._STMT_EXPR_IDX["assign"] == (1, 3)
    eq(ast_utils.stmt_exprs(("assign", ("var", "س", 1), "=",
                             ("num", 5, 1), 1)),
       [("var", "س", 1), ("num", 5, 1)])
    # تحويل 300 دالة: حد واسع ضد الانهيار (القياس في الوثيقة)
    src = "\n".join(
        f"دالة ف{i}(أ، ب) {{ متغير س = أ * ب + {i} لو س > 10 {{ س -= 1 }} رجع س }}"
        for i in range(300)) + '\nتطبيق "س" { عنوان نص(ف0(1،2)) }\n'
    start = time.perf_counter()
    java, _a, _p = transpile(src)
    elapsed = (time.perf_counter() - start) * 1000
    print(f"    transpile300: {elapsed:.0f}ms")
    assert elapsed < 1500, elapsed
    assert len(java) > 100000
check("أداء: بوابة تعليقات/نطاق لو/جدول stmt_exprs/تحويل 300 دالة",
      _perf_guards)


def _startup_lazy():
    code = (
        "import sys; sys.path.insert(0, %r); import sahl; "
        "print('cli' , 'sahl_lang.cli' in sys.modules); "
        "print('ai', 'sahl_lang.ai_network' in sys.modules); "
        "print('urllib_request', 'urllib.request' in sys.modules)"
        % os.path.abspath(ROOT))
    proc = subprocess.run([sys.executable, "-c", code],
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr[-1000:]
    assert "cli False" in proc.stdout, proc.stdout
    assert "ai False" in proc.stdout, proc.stdout
    assert "urllib_request False" in proc.stdout, proc.stdout
check("بدء تشغيل: استيراد sahl من غير cli/ai_network/urllib.request",
      _startup_lazy)


def _annots_still_work():
    # بوابة التعليقات ماتكسرش التحقق لما التعليقات موجودة فعلاً
    eq(run("""
@تحقق(أدنى = 0، أقصى = 120)
متغير عمر = 30
حاول { عمر = 200 اطبع "لا" } امسك خطأ { اطبع "اترفض" }
اطبع عمر"""), "اترفض\n30")
check("تعليقات @تحقق لسه بتفرض بعد بوابة الأداء", _annots_still_work)


print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
