#!/usr/bin/env python3
# اختبارات جودة سهل wave6 — تعميق جودة، مش ميزات جديدة:
# شغلها: python3 tests/test_quality_v10.py
#
# 1) طفرات (mutation): عينة عوامل مفسر/مولد كود بتتطفر واحدة واحدة
#    في نسخة معزولة مؤقتة، وبيتشتغل عليها اختبار النواة الحقيقي
#    (tests/test_core_v10.py) وبيتقاس معدل القتل. التقرير الموثق
#    في docs/mutation.md (بيتولد بـ SAHL_MUTATION_REPORT=docs/mutation.md).
# 2) خصائص (property): 2000 حالة مجموعات/نصوص مولدة ببذرة ثابتة
#    ومتقارنة بنتائج بايثون المرجعية.
# 3) ضغط تزامن: قنوات/مهام 1000، منتجين كتير، إلغاء جماعي، إغلاق
#    بيصحي المحجوبين، وسباق إرسال/إغلاق على مستوى بايثون.
# 4) تسرب ذاكرة: مفسرين جداد كتير + حلقة طويلة + مراجع ضعيفة +
#    خيوط ترجع لخط الأساس + مهام منتهية ماتحتفظش بإغلاقاتها.
# 5) انحدارات أخطاء لقيناها أثناء التعميق ده واتصلحت.
import gc
import io
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import weakref
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError  # noqa: E402
from sahl_lang.builtins import SahlChannel, SahlFlow  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {type(e).__name__}: {e}")


def run(code, interp=None):
    out = io.StringIO()
    (interp or Interpreter(out=out)).run(code)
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


# ================= 1) خصائص: 2000 حالة ضد بايثون =================
def _fmt(v):
    if v is True:
        return "صح"
    if v is False:
        return "غلط"
    if v is None:
        return "فاضي"
    if isinstance(v, list):
        return "[" + "، ".join(_fmt(x) for x in v) + "]"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _list_cases(rng, count):
    cases = []
    for i in range(count):
        xs = [rng.randint(-20, 20) for _ in range(rng.randint(0, 9))]
        lit = "[" + "، ".join(map(str, xs)) + "]"
        op = i % 20
        if op == 0:
            expr, exp = f"{lit}.مرتبة()", sorted(xs)
        elif op == 1:
            expr, exp = f"{lit}.مرتبة(صح)", sorted(xs, reverse=True)
        elif op == 2:
            expr, exp = f"{lit}.معكوسة()", xs[::-1]
        elif op == 3:
            expr, exp = (f"{lit}.حول(دالة(س) {{ رجع س * 3 - 1 }})",
                         [x * 3 - 1 for x in xs])
        elif op == 4:
            expr, exp = (f"{lit}.صفي(دالة(س) {{ رجع س % 2 == 0 }})",
                         [x for x in xs if x % 2 == 0])
        elif op == 5:
            expr, exp = f"{lit}.فريدة()", list(dict.fromkeys(xs))
        elif op == 6:
            expr, exp = f"{lit}.مجموع()", sum(xs)
        elif op == 7:
            a, b = rng.randint(-12, 12), rng.randint(-12, 12)
            expr, exp = f"{lit}[{a}:{b}]", xs[a:b]
        elif op == 8:
            a, b, st = (rng.randint(-12, 12), rng.randint(-12, 12),
                        rng.choice([-3, -2, -1, 1, 2, 3]))
            expr, exp = f"{lit}[{a}:{b}:{st}]", xs[a:b:st]
        elif op == 9:
            v = rng.randint(-20, 20)
            expr, exp = f"{v} في {lit}", v in xs
        elif op == 10:
            expr, exp = (f"{lit}.عدد(دالة(س) {{ رجع س > 0 }})",
                         sum(1 for x in xs if x > 0))
        elif op == 11:
            expr, exp = (f"{lit}.يوجد(دالة(س) {{ رجع س > 15 }})",
                         any(x > 15 for x in xs))
        elif op == 12:
            expr, exp = (f"{lit}.الكل(دالة(س) {{ رجع س >= -20 }})",
                         all(x >= -20 for x in xs))
        elif op == 13:
            expr, exp = (f"{lit}.اختزل(100، دالة(أ، ب) {{ رجع أ + ب }})",
                         100 + sum(xs))
        elif op == 14:
            ys = [rng.randint(-5, 5) for _ in range(rng.randint(0, 4))]
            ylit = "[" + "، ".join(map(str, ys)) + "]"
            expr, exp = f"{lit} + {ylit}", xs + ys
        elif op == 15:
            n = rng.randint(-1, 3)
            expr, exp = f"{lit} * {n}", xs * n
        elif op == 16:
            expr, exp = f"طول({lit})", len(xs)
        elif op == 17:
            if xs:
                idx = rng.randint(-len(xs), len(xs) - 1)
                expr, exp = f"{lit}[{idx}]", xs[idx]
            else:
                expr, exp = f"{lit}.طول", 0
        elif op == 18:
            expr, exp = (f"{lit}.حول(دالة(س) {{ رجع س + 1 }})"
                         f".صفي(دالة(س) {{ رجع س % 2 == 0 }}).مرتبة()",
                         sorted(x + 1 for x in xs if (x + 1) % 2 == 0))
        else:
            expr, exp = (f"{lit}.متوسط()",
                         sum(xs) / len(xs) if xs else 0)
        cases.append((expr, exp))
    return cases


def _string_cases(rng, count):
    alphabet = "abAB أبج-_,xyz"
    cases = []
    for i in range(count):
        s = "".join(rng.choice(alphabet)
                    for _ in range(rng.randint(0, 12)))
        q = '"' + s + '"'
        op = i % 20
        if op == 0:
            expr, exp = f"{q}.كبير()", s.upper()
        elif op == 1:
            expr, exp = f"{q}.صغير()", s.lower()
        elif op == 2:
            expr, exp = f"{q}.قص()", s.strip()
        elif op == 3:
            expr, exp = f"طول({q})", len(s)
        elif op == 4:
            a, b = rng.randint(-14, 14), rng.randint(-14, 14)
            expr, exp = f"{q}[{a}:{b}]", s[a:b]
        elif op == 5:
            a, b, st = (rng.randint(-14, 14), rng.randint(-14, 14),
                        rng.choice([-2, -1, 1, 2]))
            expr, exp = f"{q}[{a}:{b}:{st}]", s[a:b:st]
        elif op == 6:
            expr, exp = f'{q}.قسم("-")', s.split("-")
        elif op == 7:
            expr, exp = f"{q}.قسم()", s.split()
        elif op == 8:
            expr, exp = f'{q}.استبدل("a", "X")', s.replace("a", "X")
        elif op == 9:
            expr, exp = f'{q}.يبدأ_ب("a")', s.startswith("a")
        elif op == 10:
            expr, exp = f'{q}.ينتهي_ب("b")', s.endswith("b")
        elif op == 11:
            expr, exp = f'{q} + "!"', s + "!"
        elif op == 12:
            n = rng.randint(-1, 3)
            expr, exp = f"{q} * {n}", s * n
        elif op == 13:
            expr, exp = f"{q}.معكوسة()", list(s[::-1])
        elif op == 14:
            expr, exp = f'{q}.وصل("-")', "-".join(s)
        elif op == 15:
            sub = rng.choice(["a", "أ", "-", "zz", ""])
            expr, exp = f'"{sub}" في {q}', sub in s
        elif op == 16:
            if s:
                idx = rng.randint(-len(s), len(s) - 1)
                expr, exp = f"{q}[{idx}]", s[idx]
            else:
                expr, exp = f"{q}.طول", 0
        elif op == 17:
            expr, exp = (f"{q}.حول(دالة(ح) {{ رجع ح + ح }})",
                         [c + c for c in s])
        elif op == 18:
            expr, exp = f"{q}.مرتبة()", sorted(s)
        else:
            expr, exp = (f'{q}.قسم("-").وصل("+")',
                         "+".join(s.split("-")))
        cases.append((expr, exp))
    return cases


def _property():
    rng = random.Random(20261223)
    cases = _list_cases(rng, 1000) + _string_cases(rng, 1000)
    assert len(cases) == 2000
    # دفعات 100: سطر لكل حالة محاط بعلامتين عشان النص الفاضي يبان
    for start in range(0, len(cases), 100):
        batch = cases[start:start + 100]
        code = "\n".join(f'اطبع "«" + نص({expr}) + "»"'
                         for expr, _ in batch)
        lines = run(code).splitlines()
        assert len(lines) == len(batch), (start, len(lines))
        for (expr, exp), line in zip(batch, lines):
            want = "«" + _fmt(exp) + "»"
            assert line == want, f"حالة {expr}: متوقع {want!r} جالنا {line!r}"


check("خصائص: 2000 حالة مجموعات/نصوص ضد بايثون (بذرة ثابتة)", _property)


def _property_invariants():
    # ثوابت بنيوية على نفس التوزيع: فرز تبديلة مرتبة، عكس العكس هوية،
    # قسم/وصل بيرجع الأصل لما الفاصل مش في النص
    eq(run("""
متغير ق = [5، 3، 9، 3، 1]
اطبع ق.مرتبة().معكوسة() == ق.مرتبة(صح)، ق.معكوسة().معكوسة() == ق
اطبع "أ-ب-ج".قسم("-").وصل("-") == "أ-ب-ج"
اطبع [1، 2، 2، 3].فريدة().طول == 3"""), "صح صح\nصح\nصح")


check("خصائص: ثوابت بنيوية (فرز/عكس/قسم-وصل/فريدة)",
      _property_invariants)

# ================= 2) انحدارات أخطاء اتصلحت =================


def _regressions():
    # باث متخزن بعد الجمع كان بيوصّل للجامع القديم بصمت
    run_err("""
متغير باث_محفوظ = فاضي
متغير مجموع = 0
متغير ف = تدفق(دالة(باث) { باث_محفوظ = باث باث.ابث(1) })
ف.اجمع(دالة(س) { مجموع += س })
باث_محفوظ.ابث(100)""", "الجمع ده خلص")
    # قسم بفاصل فاضي: رسالة عربية مش تسرب بايثون
    run_err('اطبع "أب".قسم("")', "الفاصل ماينفعش")
    run_err('استورد نصوص اطبع قسم("أب"، "")', "الفاصل ماينفعش")
    # قيم زايدة في عمليات المجموعات مابتتبلعش
    run_err('اطبع [1].حول(دالة(س) { رجع س }، 99)', "بتاخد 1 قيمة")
    run_err('اطبع "ab".كبير(1)', "بتاخد 0 قيمة")
    run_err("اطبع [1].اول(99)", "بتاخد 0 قيمة")
    run_err("اطبع [1].عدد(5)", "دالة شرط")
    run_err("اطبع [1].حول(5)", "دالة تحول")
    # مساواة عميقة بنفس دلالات السطحي: صح مش 1 حتى جوه قائمة
    eq(run("اطبع صح == 1، [1] == [صح]، [[صح]] == [[1]]، "
           "[1] == [1.0]، {\"أ\": 1} == {\"أ\": صح}"),
       "غلط غلط غلط صح غلط")
    # قيم بتشير لنفسها: عرض بـ «...» ومساواة آمنة، مش تداخل لا نهائي
    eq(run("متغير ق = [] ضيف(ق، ق) اطبع ق\n"
           "متغير ع = [] ضيف(ع، ع) اطبع ق == ع\n"
           "متغير م = {} م[\"نفسه\"] = م اطبع م"),
       "[...]\nصح\n{نفسه: ...}")
    # مكتبة قوائم بنفس دلالات اللغة (مساواة/مجموع/فرز مختلط)
    eq(run("استورد قوائم\n"
           "اطبع فيه([صح]، 1)، شيل([صح، 1، 2]، 1)، رتب([\"ب\"، 2، صح، 1])"),
       "غلط [صح، 2] [1، 2، ب، صح]")
    eq(run("استورد قوائم اطبع مجموع([صح، 1])"), "2")
    run_err('استورد قوائم اطبع مجموع(["أ"])', "أرقام بس")
    # سعة قناة كسرية مابتتقطعش بصمت، ونداءات الأعضاء بعدد قيم صارم
    run_err("متغير ق = قناة(1.5)", "رقم صحيح")
    run_err("متغير ق = قناة() ق.حاول_ابعت()", "حاول_ابعت")
    run_err("اطبع تدفق_من([1]).حول().اجمع_قائمة()", "حول")
    run_err("اطبع تدفق_من([1]).حول(5).اجمع_قائمة()", "بتاخد دالة")
    run_err("تدفق(دالة(ب) { ب.ابث() }).اجمع_قائمة()", "ابث")


check("انحدارات: باث بعد الجمع/قسم فاضي/قيم زايدة/مساواة عميقة/ذاتي الإشارة",
      _regressions)

# ================= 3) ضغط تزامن 1000 =================
BASE_THREADS = threading.active_count()


def _channel_1000():
    eq(run("""
متغير ق = قناة(سعة = 10)
متغير مستقبلة = []
نطاق_متزامن {
  اطلق دالة() { كرر ع من 1 الى 1000 { ق.ابعت(ع) } ق.اقفل() }
  كرر س في ق { ضيف(مستقبلة، س) }
}
متغير متوقعة = []
كرر ع من 1 الى 1000 { ضيف(متوقعة، ع) }
اطبع مستقبلة == متوقعة، مستقبلة.مجموع()، ق.مقفولة"""),
       "صح 500500 صح")


check("تزامن: قناة سعة 10 × 1000 قيمة بالترتيب", _channel_1000)


def _tasks_1000():
    out = io.StringIO()
    interp = Interpreter(out=out)
    interp.run("""
متغير مهام = []
كرر ع من 1 الى 1000 { ضيف(مهام، مهمة(دالة(ن) { رجع ن * ن }، ع)) }
متغير مجموع = 0
كرر م في مهام { مجموع += م.انتظر() }
اطبع مجموع""")
    eq(out.getvalue().strip(), "333833500")
    tasks = interp.globals.vars["مهام"]
    assert len(tasks) == 1000 and all(t.done for t in tasks)
    # مهمة منتهية ماتحتفظش بإغلاقها (ذاكرة)
    assert all(t.thunk is None for t in tasks)


check("تزامن: 1000 مهمة بمربعاتها ونتائجها", _tasks_1000)


def _launch_1000():
    eq(run("""
متغير ق = قناة(سعة = 50)
متغير مجموع = 0
نطاق_متزامن {
  كرر ع من 1 الى 1000 { اطلق دالة(ن) { ق.ابعت(ن) }(ع) }
  اطلق دالة() { كرر ع من 1 الى 1000 { مجموع += ق.استقبل() } }
}
اطبع مجموع"""), "500500")


check("تزامن: 1000 اطلق في نطاق عبر قناة", _launch_1000)


def _many_producers():
    eq(run("""
متغير ق = قناة(سعة = 5)
متغير منتهين = قناة(سعة = 10)
متغير مجموع = 0
متغير عدد = 0
نطاق_متزامن {
  كرر منتج من 0 الى 9 {
    اطلق دالة(بداية) {
      كرر ع من 1 الى 100 { ق.ابعت(بداية + ع) }
      منتهين.ابعت(1)
    }(منتج * 1000)
  }
  اطلق دالة() { كرر ع من 1 الى 10 { منتهين.استقبل() } ق.اقفل() }
  كرر س في ق { مجموع += س عدد += 1 }
}
اطبع عدد، مجموع"""), "1000 4550500")


check("تزامن: 10 منتجين × 100 على قناة سعة 5", _many_producers)


def _cancel_1000():
    # من غير حد زمني: تحت حمل متوازي إنشاء 1000 خيط بيبطأ،
    # والحكم هو إن الكل اتلغى فعلاً مش السرعة
    eq(run("""
متغير مهام = []
كرر ع من 1 الى 1000 { ضيف(مهام، مهمة(دالة() { نام(60000) رجع 1 })) }
نام(50)
كرر م في مهام { م.الغ() }
متغير ملغاة = 0
كرر م في مهام { حاول { م.انتظر() } امسك خطأ { ملغاة += 1 } }
اطبع ملغاة"""), "1000")


check("تزامن: إلغاء 1000 مهمة نايمة", _cancel_1000)


def _flow_1000():
    eq(run("""
متغير ف = تدفق(دالة(باث) { كرر ع من 1 الى 1000 { باث.ابث(ع) } })
متغير ق = ف.حول(دالة(س) { رجع س * 2 })
               .صفي(دالة(س) { رجع س % 4 == 0 }).اجمع_قائمة()
اطبع ق.طول، ق.مجموع(), ق.اول()، ق.اخر()"""), "500 501000 4 2000")


check("تزامن: تدفق 1000 مع حول/صفي", _flow_1000)


def _close_unblocks():
    eq(run("""
متغير ق = قناة(سعة = 1)
ق.ابعت(1)
نطاق_متزامن {
  اطلق دالة() { حاول { ق.ابعت(2) اطبع "بعت" } امسك خطأ { اطبع "اترفض" } }
  نام(30)
  ق.اقفل()
}
اطبع ق.استقبل()، ق.استقبل()"""), "اترفض\n1 فاضي")


check("تزامن: إغلاق القناة بيصحي المرسل المحجوب", _close_unblocks)


def _channel_close_race():
    # سباق إرسال/إغلاق: بعد ما اقفل ترجع، مفيش قيمة تدخل القناة؛
    # عدد اللي في القناة = عدد الإرسالات الناجحة بالضبط
    for _round in range(20):
        ch = SahlChannel(capacity=100000)
        successes = []
        lock = threading.Lock()

        def sender(n):
            for i in range(200):
                try:
                    if ch.try_send((n, i)):
                        with lock:
                            successes.append(1)
                except SahlError:
                    return

        threads = [threading.Thread(target=sender, args=(n,))
                   for n in range(10)]
        for t in threads:
            t.start()
        time.sleep(0.001)
        ch.close()
        for t in threads:
            t.join()
        assert len(ch) == len(successes), (len(ch), len(successes))


check("تزامن: سباق ابعت/اقفل — مفيش إدخال بعد الإغلاق",
      _channel_close_race)

# ================= 4) تسرب ذاكرة =================


def _rss_mb():
    try:
        with open("/proc/self/status", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) / 1024
    except OSError:
        pass
    return 0


def _leak_fresh_interpreters():
    for _ in range(20):
        Interpreter(out=io.StringIO()).run("اطبع [1، 2، 3].مجموع()")
    gc.collect()
    rss0, objs0 = _rss_mb(), len(gc.get_objects())
    for _ in range(300):
        Interpreter(out=io.StringIO()).run(
            "متغير ق = [1، 2، 3] دالة ف(س) { رجع س * 2 } اطبع ق.حول(ف).مجموع()")
    gc.collect()
    assert len(gc.get_objects()) - objs0 < 3000, \
        f"كائنات زادت {len(gc.get_objects()) - objs0}"
    assert _rss_mb() - rss0 < 16, f"RSS زاد {_rss_mb() - rss0:.1f}MB"


check("ذاكرة: 300 مفسر جديد من غير نمو متراكم", _leak_fresh_interpreters)


def _leak_long_run():
    code = """
متغير مجموع = 0
كرر ع من 1 الى 100000 {
  متغير ق = [ع، ع + 1، "نص"]
  متغير م = {"س": ع}
  مجموع += ق[0] + م["س"]
}
اطبع مجموع"""
    run("كرر ع من 1 الى 5000 { متغير ق = [ع] }")  # تسخين
    gc.collect()
    rss0, objs0 = _rss_mb(), len(gc.get_objects())
    eq(run(code), "10000100000")
    gc.collect()
    assert len(gc.get_objects()) - objs0 < 3000, \
        f"كائنات زادت {len(gc.get_objects()) - objs0}"
    assert _rss_mb() - rss0 < 16, f"RSS زاد {_rss_mb() - rss0:.1f}MB"


check("ذاكرة: حلقة 100 ألف بتخصص قوائم/قواميس من غير تسرب",
      _leak_long_run)


def _leak_weakrefs_and_threads():
    refs = []
    interp = Interpreter(out=io.StringIO())
    refs.append(weakref.ref(interp))
    ch = SahlChannel(capacity=2)
    refs.append(weakref.ref(ch))
    flow = SahlFlow(items=[1, 2, 3])
    refs.append(weakref.ref(flow))
    del interp, ch, flow
    gc.collect()
    assert all(r() is None for r in refs), "كائنات لسه عايشة بعد الحذف"
    # خيوط المهام/القنوات رجعت لخط الأساس
    deadline = time.time() + 5
    while threading.active_count() > BASE_THREADS and time.time() < deadline:
        time.sleep(0.05)
    assert threading.active_count() <= BASE_THREADS, \
        f"خيوط متبقية: {[t.name for t in threading.enumerate()]}"


check("ذاكرة: مراجع ضعيفة بتموت والخيوط ترجع لخط الأساس",
      _leak_weakrefs_and_threads)


def _reuse_cache_bounded():
    out = io.StringIO()
    interp = Interpreter(out=out)
    interp._reuse_cache = {i: ((), True) for i in range(4096)}
    interp.run("متغير م = 0 كرر ع من 1 الى 3 { م += ع } اطبع م")
    eq(out.getvalue().strip(), "6")
    assert len(interp._reuse_cache) <= 4096


check("ذاكرة: كاش إعادة استخدام النطاق محدود بـ 4096", _reuse_cache_bounded)

# ================= 5) طفرات العوامل =================
# (ملف، وصف، أصل، طفرة) — الأصل لازم يظهر مرة واحدة بالضبط
MUTANTS = [
    ("interpreter", "جمع رقمي + → -",
     'if op == "+":\n                    return lv + rv',
     'if op == "+":\n                    return lv - rv'),
    ("interpreter", "طرح رقمي - → +", "return lv - rv", "return lv + rv"),
    ("interpreter", "ضرب رقمي * → +", "return lv * rv", "return lv + rv"),
    ("interpreter", "أصغر < → >", "return lv < rv", "return lv > rv"),
    ("interpreter", "أكبر > → <", "return lv > rv", "return lv < rv"),
    ("interpreter", "أصغر أو يساوي <= → <", "return lv <= rv",
     "return lv < rv"),
    ("interpreter", "أكبر أو يساوي >= → >", "return lv >= rv",
     "return lv > rv"),
    ("interpreter", "مساواة == → !=", "return lv == rv", "return lv != rv"),
    ("interpreter", "عدم مساواة != → ==", "return lv != rv",
     "return lv == rv"),
    ("interpreter", "باقي % → //", "return lv % rv", "return lv // rv"),
    ("interpreter", "قسمة صحيحة // → %", "return lv // rv",
     "return lv % rv"),
    ("interpreter", "قسمة / → //", "r = lv / rv", "r = lv // rv"),
    ("interpreter", "قوة ** → *", "r = a ** b", "r = a * b"),
    ("interpreter", "تجميع نصوص يعكس الترتيب", "return left + right",
     "return right + left"),
    ("interpreter", "و يعكس الشرط",
     "return self.eval(right, env) if truthy(lv) else lv",
     "return self.eval(right, env) if not truthy(lv) else lv"),
    ("interpreter", "او يعكس الشرط",
     "return lv if truthy(lv) else self.eval(right, env)",
     "return lv if not truthy(lv) else self.eval(right, env)"),
    ("interpreter", "في/مش في يتبدلوا",
     'return found if op == "in" else not found',
     'return found if op == "notin" else not found'),
    ("interpreter", "مش تتشال", "return not truthy(v)", "return truthy(v)"),
    ("interpreter", "شرطي ? : يبدل الفرعين",
     "branch = node[2] if truthy(self.eval(node[1], env)) else node[3]",
     "branch = node[3] if truthy(self.eval(node[1], env)) else node[2]"),
    ("interpreter", "إلفيس ?: يعكس الفراغ",
     "return value if value is not None else self.eval(node[2], env)",
     "return value if value is None else self.eval(node[2], env)"),
    ("interpreter", "كبير → صغير", "return receiver.upper()",
     "return receiver.lower()"),
    ("interpreter", "صغير → كبير", "return receiver.lower()",
     "return receiver.upper()"),
    ("interpreter", "قص بلا تشذيب", "return receiver.strip()",
     "return receiver"),
    ("interpreter", "صفي يعكس الشرط",
     "if truthy(self._call_value(fn, [item], line))]",
     "if not truthy(self._call_value(fn, [item], line))]"),
    ("interpreter", "مرتبة بمفتاح تعكس الاتجاه",
     "items, reverse=reverse,\n                        key=lambda item:",
     "items, reverse=not reverse,\n                        key=lambda item:"),
    ("interpreter", "معكوسة بلا عكس", "return list(reversed(items))",
     "return list(items)"),
    ("interpreter", "مجموع يطرح", "total += item", "total -= item"),
    ("interpreter", "اول/اخر يتبدلوا",
     'return items[0] if op == "first" else items[-1]',
     'return items[-1] if op == "first" else items[0]'),
    ("interpreter", "وصل بلا فاصل",
     "return sep.join(self.fmt(item) for item in items)",
     'return "".join(self.fmt(item) for item in items)'),
    ("interpreter", "فيه يعكس", "return self._contains(receiver, args[0], line)",
     "return not self._contains(receiver, args[0], line)"),
    ("interpreter", "حول بلا تحويل",
     "return [self._call_value(fn, [item], line) for item in items]",
     "return list(items)"),
    ("interpreter", "فريدة بلا إزالة تكرار",
     "if not any(self._values_equal(item, seen) for seen in out):",
     "if True:"),
    ("interpreter", "متوسط يضرب بدل يقسم",
     'return self.collection_op("sum", receiver, [], line, name) / len(items)',
     'return self.collection_op("sum", receiver, [], line, name) * len(items)'),
    ("interpreter", "عدد يعد صفر",
     "return sum(1 for item in items", "return sum(0 for item in items"),
    ("codegen", "Java: + → sub", '"+": f"SahlRT.add({l}, {r})"',
     '"+": f"SahlRT.sub({l}, {r})"'),
    ("codegen", "Java: - → add", '"-": f"SahlRT.sub({l}, {r})"',
     '"-": f"SahlRT.add({l}, {r})"'),
    ("codegen", "Java: * → add", '"*": f"SahlRT.mul({l}, {r})"',
     '"*": f"SahlRT.add({l}, {r})"'),
    ("codegen", "Java: ** → mul", '"**": f"SahlRT.pow({l}, {r})"',
     '"**": f"SahlRT.mul({l}, {r})"'),
    ("codegen", "Java: / → idiv", '"/": f"SahlRT.div({l}, {r})"',
     '"/": f"SahlRT.idiv({l}, {r})"'),
    ("codegen", "Java: // → div", '"//": f"SahlRT.idiv({l}, {r})"',
     '"//": f"SahlRT.div({l}, {r})"'),
    ("codegen", "Java: % → div", '"%": f"SahlRT.mod({l}, {r})"',
     '"%": f"SahlRT.div({l}, {r})"'),
    ("codegen", "Java: == ينفي", '"==": f"SahlRT.eq({l}, {r})"',
     '"==": f"(!SahlRT.eq({l}, {r}))"'),
    ("codegen", "Java: != بلا نفي", '"!=": f"(!SahlRT.eq({l}, {r}))"',
     '"!=": f"SahlRT.eq({l}, {r})"'),
    ("codegen", "Java: < → >", '"<": f"(SahlRT.cmp({l}, {r}) < 0)"',
     '"<": f"(SahlRT.cmp({l}, {r}) > 0)"'),
    ("codegen", "Java: > → <", '">": f"(SahlRT.cmp({l}, {r}) > 0)"',
     '">": f"(SahlRT.cmp({l}, {r}) < 0)"'),
    ("codegen", "Java: <= → <", '"<=": f"(SahlRT.cmp({l}, {r}) <= 0)"',
     '"<=": f"(SahlRT.cmp({l}, {r}) < 0)"'),
    ("codegen", "Java: >= → >", '">=": f"(SahlRT.cmp({l}, {r}) >= 0)"',
     '">=": f"(SahlRT.cmp({l}, {r}) > 0)"'),
    ("codegen", "Java: و → ||",
     '"and": f"(SahlRT.truthy({l}) && SahlRT.truthy({r}))"',
     '"and": f"(SahlRT.truthy({l}) || SahlRT.truthy({r}))"'),
    ("codegen", "Java: او → &&",
     '"or": f"(SahlRT.truthy({l}) || SahlRT.truthy({r}))"',
     '"or": f"(SahlRT.truthy({l}) && SahlRT.truthy({r}))"'),
    ("codegen", "Java: في ينفي",
     'return f"__sahlContains({r}, {l})"',
     'return f"(!__sahlContains({r}, {l}))"'),
    ("codegen", "Java: مش في بلا نفي",
     'return f"(!__sahlContains({r}, {l}))"',
     'return f"__sahlContains({r}, {l})"'),
    ("codegen", "Java: سالب أحادي → truthy",
     'return f"SahlRT.neg({self.expr(sub, container)})"',
     'return f"SahlRT.truthy({self.expr(sub, container)})"'),
]


def _mutation_copy(base, mutant=None):
    """نسخة معزولة: حزمة + نواة الاختبار بس (من غير toolchain فـ
    javac بيتخطى) — الطفرة على ملف واحد، والأصل مايتلمسش."""
    work = tempfile.mkdtemp(prefix="sahl-mutant-", dir=base)
    shutil.copy(os.path.join(ROOT, "sahl.py"), work)
    shutil.copy(os.path.join(ROOT, "transpiler.py"), work)
    shutil.copytree(os.path.join(ROOT, "sahl_lang"),
                    os.path.join(work, "sahl_lang"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    os.makedirs(os.path.join(work, "tests"))
    shutil.copy(os.path.join(ROOT, "tests", "test_core_v10.py"),
                os.path.join(work, "tests"))
    if mutant is not None:
        module, _desc, old, new = mutant
        path = os.path.join(work, "sahl_lang", module + ".py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        assert source.count(old) == 1, \
            f"مرساة الطفرة مش وحيدة في {module}: {_desc}"
        with open(path, "w", encoding="utf-8") as f:
            f.write(source.replace(old, new))
    return work


def _run_core(work):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        proc = subprocess.run(
            [sys.executable, os.path.join("tests", "test_core_v10.py")],
            cwd=work, env=env, capture_output=True, text=True, timeout=60)
        return proc.returncode, proc.stdout + proc.stderr
    except subprocess.TimeoutExpired:
        return None, "timeout"


def _mutation():
    with tempfile.TemporaryDirectory(prefix="sahl-mutation-") as base:
        code, out = _run_core(_mutation_copy(base))
        assert code == 0, f"خط الأساس (من غير طفرة) فشل:\n{out[-1500:]}"

        def one(mutant):
            work = _mutation_copy(base, mutant)
            code, _out = _run_core(work)
            # مقتولة = النواة فشلت أو علّقت؛ ناجية = عدّت كلها
            return mutant, code != 0

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(one, MUTANTS))
    killed = [m for m, dead in results if dead]
    survived = [m for m, dead in results if not dead]
    rate = len(killed) / len(results)
    print(f"    طفرات: {len(killed)}/{len(results)} مقتولة "
          f"({rate:.0%}) باختبار النواة")
    for module, desc, _old, _new in survived:
        print(f"    ناجية: [{module}] {desc}")
    report = os.environ.get("SAHL_MUTATION_REPORT")
    if report:
        lines = [
            "# اختبار الطفرات — عوامل المفسر ومولد الكود (wave6)",
            "",
            "عينة طفرات عامل واحد في كل مرة (استبدال عامل بغيره) على",
            "`sahl_lang/interpreter.py` و`sahl_lang/codegen.py`، في نسخة",
            "معزولة مؤقتة، وبيتشتغل عليها اختبار النواة الحقيقي",
            "`tests/test_core_v10.py` (من غير javac — الأدوات مش في النسخة",
            "المعزولة). الطفرة «مقتولة» لو النواة فشلت أو علّقت، و«ناجية»",
            "لو عدّت كلها. خط الأساس من غير طفرة ناجح قبل القياس.",
            "إعادة التوليد:",
            "`SAHL_MUTATION_REPORT=docs/mutation.md python3 tests/test_quality_v10.py`",
            "",
            f"**النتيجة: {len(killed)}/{len(results)} مقتولة "
            f"({rate:.1%})** — مفسر: "
            f"{sum(1 for m in killed if m[0] == 'interpreter')}/"
            f"{sum(1 for m in MUTANTS if m[0] == 'interpreter')}، "
            f"مولد كود: "
            f"{sum(1 for m in killed if m[0] == 'codegen')}/"
            f"{sum(1 for m in MUTANTS if m[0] == 'codegen')}.",
            "",
            "| الملف | الطفرة | النتيجة |",
            "|---|---|---|",
        ]
        for (module, desc, _o, _n), dead in results:
            lines.append(f"| {module}.py | {desc} | "
                         f"{'مقتولة' if dead else '**ناجية**'} |")
        lines += [
            "",
            "## قراءة صريحة",
            "",
            "- دي عينة عوامل مختارة، مش طفرات كل سطر في المشروع؛",
            "  المعدل بيقيس قوة اختبار النواة على العوامل دي بس.",
            "- طفرات مولد الكود بتتقتل بفحص نص Java المولد في النواة",
            "  (كل عامل ونداؤه)، مش بتشغيل Java — التشغيل الفعلي",
            "  متغطي في اختبارات التكافؤ والمحاكي.",
            "- أي طفرة ناجية فوق معناها ثغرة تغطية حقيقية في النواة",
            "  تستاهل حالة اختبار، مش رقم يتخبى.",
            "",
        ]
        with open(report, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    assert rate >= 0.9, f"معدل قتل الطفرات {rate:.0%} أقل من 90%"


check(f"طفرات: {len(MUTANTS)} عامل مفسر/مولد ضد اختبار النواة", _mutation)

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
