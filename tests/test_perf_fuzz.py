#!/usr/bin/env python3
# اختبارات موجة 4: أداء المفسر + فاز عميق + تفاضلي مفسر/Java.
# شغلها: python3 tests/test_perf_fuzz.py
#
# 1) أداء: المسارات الساخنة (بحث نطاق/عملية ثنائية/نداء دالة بسيطة/
#    نطاق حلقة) اتحسنت من غير تغيير دلالات — حراسة حتمية بعدد النداءات
#    (cProfile) + توقيت بحد واسع ضد الانهيار بس، لأن التوقيت تحت حمل
#    مش حتمي. الأرقام الموثقة في docs/benchmarks.md.
# 2) فاز عميق: 5000 برنامج (2500 مولدة بقواعد/قوالب خصائص + 2500
#    طفرات على بذور صالحة) — النتيجة لازم تكون نجاح أو SahlError عربي،
#    أبداً كراش بايثون. مهلة لكل برنامج ضد الحلقات اللانهائية من الطفرات.
# 3) تفاضلي: مجموعة فرعية (200 برنامج مولد + حالات ثابتة) بتتنفذ
#    بالمفسر وبـ Java المولدة (javac + انعكاس) ولازم النتائج تتطابق.
#    بره المجموعة الفرعية عمداً (فجوات تكافؤ معروفة وموثقة هنا):
#    - «و/او» على قيم غير منطقية: المفسر بيرجع المعامل نفسه
#      (0 او 7 = 7) وJava بترجع منطقي. المجموعة بتستخدمها منطقياً بس.
#    - نص(مدى): المفسر "1..3" وJava قائمة [1، 2، 3] (المدى قائمة هناك).
#    - أعداد ضخمة فوق long/double وتجميع نصوص ضخم: حدود تمثيل مختلفة.
import cProfile
import pstats
import io
import os
import random
import re
import signal
import statistics
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError  # noqa: E402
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


def run_err(code, needle=""):
    try:
        run(code)
    except SahlError as e:
        assert needle in str(e), f"رسالة الخطأ مش فيها «{needle}»: {e}"
        return str(e)
    raise AssertionError(f"كان لازم يرمي SahlError: {code!r}")


# ============ 1) دلالات المسارات السريعة (من غير تغيير) ============
def _fast_path_semantics():
    # نداء بسيط + افتراضي/مسمى (طريق بطيء) + أنواع + غير متزامن + طريقة/أب
    eq(run("دالة ف(أ، ب = 10) { رجع أ + ب } اطبع ف(1) اطبع ف(1، 2) "
           "اطبع ف(أ = 5)"), "11\n3\n15")
    eq(run("دالة ف(أ: رقم): رقم { رجع أ * 2 } اطبع ف(21)"), "42")
    run_err("دالة ف(أ: رقم) { رجع أ } اطبع ف(\"نص\")", "النوع غلط")
    run_err("دالة ف(أ) { رجع أ } اطبع ف()", "ناقصه قيمة المعامل")
    run_err("دالة ف(أ) { رجع أ } اطبع ف(1، 2)", "بياخد 1 قيمة")
    eq(run("غير_متزامن دالة ف(ن) { رجع ن + 1 } اطبع انتظر ف(41)"), "42")
    eq(run("""
صنف أساس { متغير ق = 0 دالة انشئ(س) { نفسه.ق = س }
           دالة قيمة() { رجع نفسه.ق } }
صنف فرع يرث أساس { دالة انشئ(س) { الأب(س + 1) }
                    دالة قيمة() { رجع الأب.قيمة() * 2 } }
اطبع فرع(20).قيمة()"""), "42")
    # ثابت يترفض قبل تقييم اليمين: مفيش أثر جانبي
    eq(run("""
متغير عداد = 0
دالة زود() { عداد += 1 رجع 9 }
ثابت س = 1
حاول { س = زود() } امسك خطأ { اطبع "اترفض" }
اطبع عداد"""), "اترفض\n0")
    # تعيين مركب: القيمة الحالية تتقرا بعد أثر اليمين الجانبي
    eq(run("""
متغير س = 10
دالة بدال() { س = 100 رجع 1 }
س += بدال()
اطبع س"""), "101")
    # تعيين بنوع معلن + ثابت في نطاق داخلي
    run_err("متغير س: رقم = 5 س = \"نص\"", "النوع غلط")
    run_err("ثابت س = 5 لو صح { س = 6 }", "ثابت")
    eq(run("متغير س = 5 لو صح { متغير س = 6 اطبع س } اطبع س"), "6\n5")
    # إغلاق على متغير حلقة: قيمة مستقلة لكل لفة
    eq(run("""
متغير دوال = []
كرر ع من 1 الى 3 { ضيف(دوال، دالة() { رجع ع }) }
اطبع دوال[0]() اطبع دوال[1]() اطبع دوال[2]()"""), "1\n2\n3")
    # تعريف داخل حلقة جديد كل لفة (ثابت مايتعارضش، ومش باين للفة الجاية)
    eq(run("كرر ع من 1 الى 3 { ثابت س = ع * 10 اطبع س }"), "10\n20\n30")
    run_err("كرر ع من 1 الى 2 { لو ع == 2 { اطبع س } متغير س = 5 }",
            "مش معرف")
    # عمليات رقمية/نصية على المسار السريع بنفس النتائج والأخطاء
    eq(run("اطبع -7 % 3 اطبع 7 % -3 اطبع -7 // 2 اطبع 7 / 2 "
           "اطبع 6 / 3 اطبع 2 ** 10"), "2\n-2\n-4\n3.5\n2\n1024")
    run_err("اطبع 1 / 0", "قسمة على صفر")
    run_err("اطبع 1 % 0", "قسمة على صفر")
    run_err("اطبع 1 // 0", "قسمة على صفر")
    eq(run("اطبع صح + 1 اطبع [1، 2] + [3] اطبع \"أ\" * 3 "
           "اطبع 1 == صح اطبع 1 == 1.0"), "2\n[1، 2، 3]\nأأأ\nغلط\nصح")
    eq(run("متغير س = \"\" كرر ع من 1 الى 4 { س += \"سهل\" } اطبع س"),
       "سهلسهلسهلسهل")
    # خطأ جوه دالة بسيطة: مكدس النداء العربي لسه موجود
    err = run_err("دالة ف(ن) { لو ن == 0 { رجع مش_معرف } رجع ف(ن - 1) } اطبع ف(3)")
    assert "مكدس النداء" in err and "في دالة «ف»" in err, err
    # اقطع/كمل جوه دالة من غير حلقة
    run_err("دالة ف() { اقطع } اطبع ف()", "اقطع")
    run_err("دالة ف() { كمل } اطبع ف()", "كمل")
check("دلالات المسارات السريعة ثابتة (نداء/ثابت/إغلاق/حساب/مكدس)",
      _fast_path_semantics)


def _trace_still_works():
    events = []
    out = io.StringIO()
    Interpreter(out=out, trace=events.append).run(
        "دالة ف(ن) { لو ن < 2 { رجع ن } رجع ف(ن - 1) }\nاطبع ف(3)")
    kinds = [e["kind"] for e in events]
    assert kinds.count("call") == 3 and kinds.count("return") == 3, kinds
    assert kinds.count("stmt") >= 6, kinds
    eq(out.getvalue().strip(), "1")
check("التتبع (مصحح) لسه بيسجل call/return/stmt", _trace_still_works)


def _allocation_guards():
    run_err("اطبع طول([0] * 20000000)", "كبير قوي")
    run_err("اطبع طول(\"أ\" * 20000000)", "كبير قوي")
    run_err("متغير س = \"أ\" كرر ع من 1 الى 30 { س = س + س } اطبع طول(س)",
            "كبير قوي")
    eq(run("اطبع طول([0] * 100) اطبع \"أ\" * 3"), "100\nأأأ")
    # تداخل عميق = خطأ عربي مش كراش
    run_err("اطبع " + "(" * 3000 + "1" + ")" * 3000, "التداخل عميق")
    run_err("دالة ف(ن) { رجع ف(ن + 1) } اطبع ف(0)", "التداخل عميق")
check("سقوف ذاكرة وتداخل: خطأ عربي مش كراش/نفاد ذاكرة",
      _allocation_guards)


def _perf_counts_and_timing():
    src = ("دالة فيب(ن) { لو ن < 2 { رجع ن } "
           "رجع فيب(ن - 1) + فيب(ن - 2) }")
    interp = Interpreter(out=io.StringIO())
    interp.run(src)
    profile = cProfile.Profile()
    profile.enable()
    interp.run("اطبع فيب(15)")
    profile.disable()
    counts = {}
    for (_file, _line, name), (_cc, nc, _tt, _ct, _callers) in \
            pstats.Stats(profile).stats.items():
        counts[name] = counts.get(name, 0) + nc
    # قبل التحسين: eval ~17.7 ألف وEnv.get و_binop آلاف النداءات.
    # الأوراق والبحث والحساب الرقمي بقوا مضمنين، فالأعداد نزلت للنص.
    assert counts.get("eval", 0) <= 9000, counts
    assert counts.get("get", 0) == 0, counts
    assert counts.get("_binop", 0) == 0, counts
    assert counts.get("exec_block", 0) <= 10, counts

    def best_ms(code, reps=3):
        times = []
        for _ in range(reps):
            out = io.StringIO()
            start = time.perf_counter()
            Interpreter(out=out).run(code)
            times.append((time.perf_counter() - start) * 1000)
        return min(times), statistics.median(times), out.getvalue().strip()

    fib_min, fib_med, fib_res = best_ms(src + "\nاطبع فيب(20)")
    loop_min, loop_med, loop_res = best_ms(
        "دالة حلقة(ن) { متغير م = 0 كرر ع من 1 الى ن "
        "{ م = (م + ع * ع) % 1000003 } رجع م }\nاطبع حلقة(200000)")
    eq(fib_res, "6765")
    eq(loop_res, "664002")
    print(f"    fib(20): min {fib_min:.0f}ms median {fib_med:.0f}ms | "
          f"loop(200k): min {loop_min:.0f}ms median {loop_med:.0f}ms")
    # حد واسع ضد الانهيار بس (الأرقام الموثقة في benchmarks.md)
    assert fib_min < 900, fib_min
    assert loop_min < 1800, loop_min
check("أداء: عدد نداءات حتمي منخفض + توقيت fib/loop", _perf_counts_and_timing)


# ============ 2) مولد قواعد + قوالب خصائص + طفرات ============
STR_LITS = ['"سهل"', '"أهلا"', '"x"', '"نص"', '""', '"اب"']


class Gen:
    """مولد برامج صالحة غالباً بأنواع مضبوطة وحلقات محدودة.
    diff=True: مجموعة فرعية آمنة للتفاضلي (قسمة على حرفي غير صفري،
    قيم صغيرة، و/او منطقية بس) والدالة اسمها ف{uid} وبترجع نص."""

    def __init__(self, rng, diff=False, uid=0):
        self.rng, self.diff, self.uid = rng, diff, uid
        self.counter = 0

    def fresh(self, base="م"):
        self.counter += 1
        return f"{base}{self.counter}"

    def int_expr(self, vars_, depth=0):
        rng = self.rng
        if depth >= 3 or rng.random() < 0.35:
            if vars_ and rng.random() < 0.6:
                return rng.choice(vars_)
            return str(rng.randint(-20, 50))
        kind = rng.random()
        if kind < 0.55:
            op = rng.choice(["+", "-", "*", "%", "//", "/"])
            left = self.int_expr(vars_, depth + 1)
            if op in ("%", "//", "/"):
                if self.diff or rng.random() < 0.8:
                    right = str(rng.choice([2, 3, 4, 5, 7, 10, -3]))
                else:
                    right = self.int_expr(vars_, depth + 1)
            elif op == "*":
                right = str(rng.randint(-5, 9))
            else:
                right = self.int_expr(vars_, depth + 1)
            return f"({left} {op} {right})"
        if kind < 0.68:
            return f"طول({self.list_expr(vars_, depth + 1)})"
        if kind < 0.78:
            a = self.int_expr(vars_, depth + 1)
            if a.isdigit() or a in vars_:
                return f"({a} >= 0 ? {a} : 0 - {a})"
            return f"طول({self.list_expr(vars_, depth + 1)})"
        if kind < 0.86:
            return f"رقم(نص({self.int_expr(vars_, depth + 1)}))"
        if kind < 0.93:
            cond = self.bool_expr(vars_, depth + 1)
            return (f"({cond} ? {self.int_expr(vars_, depth + 1)}"
                    f" : {self.int_expr(vars_, depth + 1)})")
        items = "، ".join(str(rng.randint(-9, 30)) for _ in range(4))
        return f"[{items}][{rng.randint(0, 3)}]"

    def bool_expr(self, vars_, depth=0):
        rng = self.rng
        if depth >= 2 or rng.random() < 0.5:
            op = rng.choice(["<", ">", "<=", ">=", "==", "!="])
            return (f"({self.int_expr(vars_, depth + 1)} {op} "
                    f"{self.int_expr(vars_, depth + 1)})")
        kind = rng.random()
        if kind < 0.4:
            return (f"({self.bool_expr(vars_, depth + 1)} و "
                    f"{self.bool_expr(vars_, depth + 1)})")
        if kind < 0.7:
            return (f"({self.bool_expr(vars_, depth + 1)} او "
                    f"{self.bool_expr(vars_, depth + 1)})")
        if kind < 0.85:
            return f"(مش {self.bool_expr(vars_, depth + 1)})"
        return rng.choice(["صح", "غلط"])

    def str_expr(self, vars_, depth=0):
        rng = self.rng
        if depth >= 2 or rng.random() < 0.4:
            return rng.choice(STR_LITS)
        kind = rng.random()
        if kind < 0.5:
            return (f"({self.str_expr(vars_, depth + 1)} + "
                    f"{self.str_expr(vars_, depth + 1)})")
        if kind < 0.7:
            return f"نص({self.int_expr(vars_, depth + 1)})"
        if kind < 0.85:
            return (f"({self.str_expr(vars_, depth + 1)} + "
                    f"نص({self.int_expr(vars_, depth + 1)}))")
        return f'"قيمة=${{{self.int_expr(vars_, depth + 1)}}}"'

    def list_expr(self, vars_, depth=0):
        rng = self.rng
        n = rng.randint(1, 5)
        items = "، ".join(
            self.int_expr(vars_, depth + 2) if depth < 2
            else str(rng.randint(-9, 30)) for _ in range(n))
        base = f"[{items}]"
        if depth < 2 and rng.random() < 0.3:
            return f"{base}.{rng.choice(['مرتبة()', 'معكوسة()', 'فريدة()'])}"
        return base

    def stmts(self, vars_, depth=0, n=None):
        rng = self.rng
        out, local = [], list(vars_)
        for _ in range(n if n is not None else rng.randint(2, 4)):
            kind = rng.random()
            if kind < 0.30:
                name = self.fresh()
                out.append(f"متغير {name} = {self.int_expr(local)}")
                local.append(name)
            elif kind < 0.45 and local:
                name = rng.choice(local)
                op = rng.choice(["=", "+=", "-=", "*="])
                rhs = (str(rng.randint(-3, 5)) if op == "*="
                       else self.int_expr(local))
                out.append(f"{name} {op} {rhs}")
            elif kind < 0.60 and depth < 3:
                cond = self.bool_expr(local)
                then = self.stmts(local, depth + 1, rng.randint(1, 3))
                otherwise = self.stmts(local, depth + 1, rng.randint(1, 2))
                out.append(f"لو {cond} {{ {' '.join(then)} }} "
                           f"ولا {{ {' '.join(otherwise)} }}")
            elif kind < 0.75 and depth < 2:
                var = self.fresh("ع")
                body = self.stmts(local + [var], depth + 1,
                                  rng.randint(1, 3))
                out.append(f"كرر {var} من {rng.randint(-3, 3)} الى "
                           f"{rng.randint(4, 12)} {{ {' '.join(body)} }}")
            elif kind < 0.85 and depth < 2:
                var = self.fresh("عنصر")
                body = self.stmts(local + [var], depth + 1,
                                  rng.randint(1, 2))
                out.append(f"كرر {var} في {self.list_expr(local)} "
                           f"{{ {' '.join(body)} }}")
            elif kind < 0.93 and depth < 2:
                var = self.fresh("عداد")
                body = self.stmts(local, depth + 1, rng.randint(1, 2))
                out.append(f"متغير {var} = 0 طالما {var} < "
                           f"{rng.randint(2, 8)} "
                           f"{{ {' '.join(body)} {var} += 1 }}")
                local.append(var)
            else:
                out.append(f"متغير {self.fresh('نص')} = "
                           f"{self.str_expr(local)}")
        return out

    def program(self):
        rng = self.rng
        parts, helper = [], None
        if rng.random() < 0.5:
            helper = f"مساعد{self.uid}" if self.diff else "مساعد"
            parts.append(
                f"دالة {helper}(ن) {{ لو ن <= 0 {{ رجع {rng.randint(0, 5)} }} "
                f"رجع {helper}(ن - 1) + {self.int_expr(['ن'], 2)} }}")
        body = self.stmts([])
        result = self.fresh("نتيجة")
        body.append(f"متغير {result} = {self.int_expr([])}")
        if helper:
            body.append(f"{result} += {helper}({rng.randint(0, 8)})")
        body.append(f"{result} += {self.int_expr([])}")
        if self.diff:
            parts.append(f"دالة ف{self.uid}() {{ {' '.join(body)} "
                         f"رجع نص({result}) + \"|\" + {self.str_expr([])} }}")
            return "\n".join(parts)
        parts.extend(body)
        parts.append(f"اطبع {result}")
        return "\n".join(parts)


def feature_program(rng):
    """قوالب خصائص صالحة بمعاملات عشوائية: أصناف/إغلاق/طابق/أخطاء/أنواع."""
    a, b, c = (rng.randint(-20, 50) for _ in range(3))
    kind = rng.randrange(12)
    if kind == 0:
        return f"""
صنف أساس {{ متغير ق = {a} دالة انشئ(س) {{ نفسه.ق = س }} دالة قيمة() {{ رجع نفسه.ق }} }}
صنف فرع يرث أساس {{ دالة انشئ(س) {{ الأب(س + {b}) }} دالة قيمة() {{ رجع الأب.قيمة() * 2 }} }}
متغير ك = فرع({c}) اطبع ك.قيمة()"""
    if kind == 1:
        return f"""
دالة صانع() {{ متغير عداد = {a} رجع دالة() {{ عداد += 1 رجع عداد }} }}
متغير ع = صانع() اطبع ع() اطبع ع()
متغير ق = [{a}، {b}، {c}] اطبع ق.حول(دالة(س) {{ رجع س + ع() }})"""
    if kind == 2:
        return f"""
متغير س = {a}
طابق س {{
  حالة 0 => اطبع "صفر"
  حالة ن لو ن > 10 => اطبع "كبير"
  حالة _ => اطبع "صغير"
}}
اطبع طابق س {{ حالة 0 => "صفر" حالة _ => "غير" }}"""
    if kind == 3:
        return f"""
حاول {{ لو {a} > 0 {{ ارمي "رسالة" }} اطبع "عدى" }}
امسك خطأ {{ اطبع "مسك: " + خطأ }}
اخيرا {{ اطبع "اخيرا" }}"""
    if kind == 4:
        return f"""
متغير ق = {{"أ": {a}، "ب": [{b}، {c}، 7]}}
اطبع ق["ب"][1:3] اطبع ق["أ"] اطبع فاضي?.طول() اطبع (فاضي ?: {a})"""
    if kind == 5:
        return f"""
دالة جمع(أ، ب = {b}، ج: رقم = {c}) {{ رجع أ + ب + ج }}
اطبع جمع({a}) اطبع جمع({a}، ج = 1) اطبع جمع(أ = 1، ب = 2، ج = 3)"""
    if kind == 6:
        return f"""
تعداد لون {{ أحمر، أخضر = {abs(a) + 1}، أزرق }}
صنف_بيانات نقطة(س، ص)
متغير ن = نقطة({a}، {b}) اطبع ن اطبع لون.أخضر.القيمة اطبع ن == نقطة({a}، {b})"""
    if kind == 7:
        return f"""
متغير س = "سهل {a}"
اطبع س.كبير() اطبع طول(س) اطبع {a} في {min(a, b) - 5}..{max(a, b) + 5}
متغير م = 0 كرر ع في 1..{rng.randint(2, 9)} {{ م += ع }} اطبع م"""
    if kind == 8:
        return f"""
متغير م = 0
كرر ع من 1 الى 6 {{ كرر ص من 1 الى 6 {{ لو ص == 3 {{ كمل }} لو ع + ص > {rng.randint(5, 11)} {{ اقطع }} م += ع * ص }} }}
اطبع م"""
    if kind == 9:
        return f"""
غير_متزامن دالة احسب(ن) {{ رجع ن * {rng.randint(2, 5)} }}
اطبع انتظر احسب({a})"""
    if kind == 10:
        return f"""
متغير ق: قائمة<رقم> = [{a}، {b}، {c}]
اطبع ق.مرتبة() اطبع ق.اختزل(دالة(م، س) {{ رجع م + س }}، 0)"""
    return f"""
استورد رياضيات
اطبع جذر({abs(a) + 1}) اطبع اكبر({a}، {b}، {c}) اطبع مطلق({a - b})"""


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


class _CappedOut(io.StringIO):
    def __init__(self):
        super().__init__()
        self.total = 0

    def write(self, s):
        self.total += len(s)
        return super().write(s) if self.total <= 20000 else len(s)


def fuzz_run(src, timeout):
    """ok / sahl-error / timeout / crash:<النوع>"""
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        Interpreter(out=_CappedOut()).run(src)
        return "ok"
    except SahlError:
        return "sahl-error"
    except _Timeout:
        return "timeout"
    except BaseException as e:  # كراش حقيقي: أي حاجة غير SahlError
        return f"crash:{type(e).__name__}:{e}"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def _deep_fuzz():
    signal.signal(signal.SIGALRM, _alarm)
    rng = random.Random(20261223)
    seeds, outcomes, crashes = [], {}, []
    # 2500 مولدة: 1700 قواعد + 800 قوالب خصائص
    programs = [Gen(random.Random(rng.random())).program()
                for _ in range(1700)]
    programs += [feature_program(random.Random(rng.random()))
                 for _ in range(800)]
    for src in programs:
        seeds.append(src)
        result = fuzz_run(src, timeout=1.0)
        outcomes[result.split(":")[0]] = \
            outcomes.get(result.split(":")[0], 0) + 1
        if result.startswith("crash"):
            crashes.append((src, result))
    print(f"    مولدة 2500: {outcomes}")
    assert not crashes, crashes[:3]

    tokens = ["متغير", "ثابت", "اطبع", "لو", "ولا", "طالما", "كرر", "من",
              "الى", "في", "دالة", "رجع", "اقطع", "كمل", "صح", "غلط",
              "فاضي", "صنف", "حاول", "امسك", "ارمي", "و", "او", "مش",
              "س", "طول", "نص", "رقم", "0", "1", "7", "99", "3.5", '"أ"',
              "+", "-", "*", "/", "//", "%", "==", "!=", "<", ">", "=",
              "+=", "(", ")", "{", "}", "[", "]", "،", ":", ".", "..",
              "?.", "?:", "=>", "@", "؟", "!", ";", "نفسه", "الأب",
              "طابق", "حالة", "استورد", "رياضيات", "انتظر"]
    mrng = random.Random(987654321)
    outcomes, crashes = {}, []
    for _ in range(2500):
        toks = mrng.choice(seeds).replace("{", " { ").replace(
            "}", " } ").split()
        for _op in range(mrng.randint(1, 3)):
            if not toks:
                break
            op, pos = mrng.random(), mrng.randrange(len(toks))
            if op < 0.35:
                toks[pos] = mrng.choice(tokens)
            elif op < 0.55:
                del toks[pos]
            elif op < 0.75:
                toks.insert(pos, mrng.choice(tokens))
            elif op < 0.9:
                toks.insert(pos, toks[pos])
            else:
                pos2 = mrng.randrange(len(toks))
                toks[pos], toks[pos2] = toks[pos2], toks[pos]
        mutated = " ".join(toks)
        result = fuzz_run(mutated, timeout=0.5)
        outcomes[result.split(":")[0]] = \
            outcomes.get(result.split(":")[0], 0) + 1
        if result.startswith("crash"):
            crashes.append((mutated, result))
    print(f"    طفرات 2500: {outcomes}")
    assert not crashes, crashes[:3]
    # مهلات تحت حمل مش كراش، بس لازم تبقى نادرة جداً
    assert outcomes.get("timeout", 0) <= 10, outcomes
check("فاز عميق 5000 برنامج: نجاح/SahlError بس، من غير كراش", _deep_fuzz)


# ============ 3) تفاضلي مفسر مقابل Java المولدة ============
DIFF_EXPRS = [
    "-7 % 3", "7 % -3", "-5.5 % 2", "-7 // 2", "7 // -2", "7 / 2",
    "6 / 3", "2 ** 10", "2 ** -1", "9 ** 0.5", "1 == 1.0", "1 == صح",
    "0 == غلط", '"أ" + 5', '5 + "أ"', '"أ" * 3', "[1, 2] + [3]",
    'طول("سهل")', "مش 0", "مش []", "مش {}", "5 > 3 و 2 < 4",
    "[3,1,2][1]", '"سهل"[0]', "نص(3.0)", "نص(3.5)", "نص(صح)",
    "نص(فاضي)", 'رقم("42")', "طول([1,2,3])", "5 في [1,5,9]",
    "5 في 1..10", '"س" في "سهل"', "(5 > 3) ? 10 : 20", "فاضي ?: 7",
    "5 ?: 7", "صح ?: 7", '"نص" ?: 7', "[1,2,3,4][1:3]", '"سهلا"[0:2]',
    "1 <= 2 <= 3", "3 <= 2 <= 3", "[3,1,2].مرتبة()", "[3,1,2].معكوسة()",
    "[1,1,2].فريدة()", "طول(1..5)", "10 / 4", "1 / 3", "0.1 + 0.2",
    "نص([1, [2, 3]])", '(صح ? "أ" : 5)', '(غلط ? "أ" : 5)',
    "فاضي?.طول()",
]
DIFF_BODIES = [
    'متغير ق = [3،1،2] ضيف(ق، 0) رجع نص(ق)',
    'متغير م = 0 كرر ع في [1،2،3] { م += ع } رجع نص(م)',
    'متغير م = 0 كرر ع من 5 الى 1 { م += ع } رجع نص(م)',
    'متغير ق = {"أ": 1، "ب": 2} رجع نص(ق["أ"] + ق["ب"])',
    # كل الفروع بترجع: return null بعدها كان unreachable عند javac
    'حاول { متغير س = 1 / 0 رجع "لا" } امسك خطأ { رجع "اتمسك" }',
    'طابق 2 { حالة 1 => رجع "واحد" حالة 2 => رجع "اتنين" حالة _ => رجع "غير" }',
    'لو صح { رجع "أ" } ولا { رجع "ب" }',
    'ارمي "خطأ مقصود"',
    # كود ميت بعد خروج مؤكد مايتولدش (javac unreachable)
    'رجع "بدري" اطبع "ميت"',
    'متغير م = 0 كرر ع من 1 الى 5 { لو ع == 3 { اقطع اطبع "ميت" } م += ع } رجع نص(م)',
    'متغير ف = دالة(س) { رجع س * 2 } رجع نص(ف(21))',
    'متغير ق = [1،2،3] رجع نص(ق.حول(دالة(س) { رجع س + 1 }))',
    'متغير ق = [1،2،3،4] رجع نص(ق.صفي(دالة(س) { رجع س % 2 == 0 }))',
    'متغير س = 5 رجع "القيمة $س و ${س + 1}"',
    'لو {} { رجع "أ" } ولا { رجع "ب" }',
    'متغير ع = 0 طالما ع < 3 { ع += 1 } رجع نص(ع)',
]


def _differential():
    javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
    java_bin = os.path.join(ROOT, ".toolchain", "jdk", "bin", "java")
    android_jar = os.path.join(
        ROOT, ".toolchain", "android-sdk", "platforms", "android-34",
        "android.jar")
    if not all(os.path.exists(p) for p in (javac, java_bin, android_jar)):
        print("    - تخطي التفاضلي: أدوات Java مش موجودة")
        return
    rng = random.Random(777)
    funcs, names = [], []
    for i in range(200):
        funcs.append(Gen(random.Random(rng.random()),
                         diff=True, uid=i).program())
        names.append(f"ف{i}")
    for i, expr in enumerate(DIFF_EXPRS):
        funcs.append(f"دالة ت{i}() {{ رجع نص({expr}) }}")
        names.append(f"ت{i}")
    for i, body in enumerate(DIFF_BODIES):
        funcs.append(f"دالة ج{i}() {{ {body} }}")
        names.append(f"ج{i}")
    funcs.append(
        'صنف نقطة { متغير س = 0 دالة انشئ(ق) { نفسه.س = ق } '
        'دالة ضعف() { رجع نفسه.س * 2 } }')
    funcs.append('دالة ج99() { متغير ن = نقطة(21) رجع نص(ن.ضعف()) }')
    names.append("ج99")
    src = "\n".join(funcs)
    interp_src = src + "\n" + "\n".join(
        f'حاول {{ اطبع {name}() }} امسك خطأ {{ اطبع "ERR" }}'
        for name in names)
    interp_lines = run(interp_src).split("\n")
    assert len(interp_lines) == len(names), \
        (len(interp_lines), len(names))

    java, _app, _perms = transpile(
        src + '\nتطبيق "فحص" { عنوان نص(ف0()) }\n')
    methods = {}
    for name in names:
        match = re.search(r"private Object (v_\w+)\(\) \{ // "
                          + re.escape(name) + r"(?: \(سطر \d+\))?\n", java)
        assert match, f"الدالة المولدة {name} مش موجودة"
        methods[name] = match.group(1)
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
        assert proc.returncode == 0, \
            "javac فشل:\n" + proc.stderr[:3000]
        proc = subprocess.run(
            [java_bin, "-cp", classes + os.pathsep + android_jar, "Harness"]
            + [methods[name] for name in names],
            capture_output=True, text=True, timeout=300)
        assert proc.returncode == 0, proc.stderr[:2000]
        java_lines = proc.stdout.strip().split("\n")
    assert len(java_lines) == len(names), (len(java_lines), len(names))
    diffs = [(names[i], interp_lines[i], java_lines[i])
             for i in range(len(names))
             if interp_lines[i] != java_lines[i]]
    assert not diffs, f"اختلافات مفسر/Java: {diffs[:5]}"
    print(f"    تفاضلي: {len(names)} برنامج متطابق مفسر/Java")
check("تفاضلي مفسر/Java: 200 مولد + حالات ثابتة متطابقة", _differential)

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
