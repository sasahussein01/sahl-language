#!/usr/bin/env python3
# اختبارات سهل 1.0 موجة 2 — 15 برنامج مثال + فحص خصائص (property)
# بمقارنة المفسر ببايثون + فاز (fuzz) للمحلل: رموز عشوائية وبرامج معدّلة
# لازم تطلع خطأ عربي، مش كراش ولا تعليق. + انحدارات أخطاء اتصلحت.
# شغلها: python3 tests/test_programs_v10.py
import io
import os
import random
import signal
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError

ROOT = os.path.join(os.path.dirname(__file__), "..")
passed = failed = 0


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue().strip()


def check(name, code, expected):
    global passed, failed
    try:
        got = run(code)
        assert got == expected, f"expected {expected!r} got {got!r}"
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


def check_error(name, code, needle=None):
    """لازم خطأ سهل عربي — أي استثناء تاني = كراش = فشل."""
    global passed, failed
    try:
        run(code)
        failed += 1
        print(f"  ✗ {name}: كان لازم يطلع خطأ")
    except SahlError as e:
        if not any("\u0600" <= ch <= "\u06ff" for ch in str(e)):
            failed += 1
            print(f"  ✗ {name}: الخطأ مش عربي: {e!r}")
        elif needle and needle not in str(e):
            failed += 1
            print(f"  ✗ {name}: الخطأ {e!r} مش فيه {needle!r}")
        else:
            passed += 1
            print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: كراش {type(e).__name__}: {e}")


# ============ 1) برامج الأمثلة الـ15 بمخرجاتها المتوقعة ============
EXPECTED = {
    'bank_account.sahl': 'محاولة سحب فشلت: الرصيد مش مكفي\nمصطفى: 1100 جنيه\nسارة: 400 جنيه',
    'calculator.sahl': '=== حاسبة سهل ===\n12 + 4 = 16\n12 - 4 = 8\n12 * 4 = 48\n12 / 4 = 3\n17 // 5 = 3\n17 % 5 = 2\n2 ^ 10 = 1024\n9 / 0 = خطأ: مينفعش نقسم على صفر\n3 ? 3 = خطأ: عملية مش معروفة: ?\nجذر 144 = 12',
    'chatbot.sahl': 'انت: سلام يا نور\nنور: أهلا بيك! عامل ايه النهارده؟\nانت: اسمك ايه؟\nنور: اسمي نور، مساعد مكتوب بلغة سهل\nانت: الجو عامل ايه النهارده؟\nنور: معنديش طقس حقيقي، بس شوف برنامج weather_mock\nانت: شكرا جدا\nنور: العفو، أي خدمة تانية؟\nانت: انت بتعرف تطبخ؟\nنور: مش فاهم قصدك، جرب تسألني عن اسمي أو تقولي سلام\nانت: باي\nنور: مع السلامة، أشوفك قريب',
    'expense_split.sahl': 'المجموع: 540 جنيه على 4 أشخاص\nنصيب الواحد: 135 جنيه\nمصطفى ليه 165 جنيه\nسارة ليه 15 جنيه\nعمر عليه 135 جنيه\nنور عليه 45 جنيه\n--- التسوية ---\nعمر يدفع 135 لـ مصطفى\nنور يدفع 30 لـ مصطفى\nنور يدفع 15 لـ سارة',
    'file_organizer.sahl': 'صورة_العيلة.jpg -> صور/\nأغنية.mp3 -> صوتيات/\nدرس_رياضيات.pdf -> مستندات/\nبرنامجي.sahl -> كود/\nفيديو_الرحلة.MP4 -> فيديو/\nملاحظات.txt -> مستندات/\nنسخة_احتياطية.zip -> أرشيف/\nملف_غامض.xyz -> أخرى/\nبدون_امتداد -> أخرى/\n--- الملخص ---\nصور: 1 ملف\nصوتيات: 1 ملف\nمستندات: 2 ملف\nكود: 1 ملف\nفيديو: 1 ملف\nأرشيف: 1 ملف\nأخرى: 2 ملف\nالمجموع: 9 ملف',
    'grades.sahl': 'مصطفى: متوسط 91.25 — امتياز\nسارة: متوسط 78.75 — جيد\nعمر: متوسط 56 — محتاج مذاكرة\nنور: متوسط 98.5 — امتياز\nالأول: نور بمتوسط 98.5\nالناجحين: 3 من 4',
    'guessing_game.sahl': 'الرقم السري بين 1 و 100، والكمبيوتر هيخمن:\n--- السر 42 ---\nمحاولة 1: 50 — أصغر من كده\nمحاولة 2: 25 — أكبر من كده\nمحاولة 3: 37 — أكبر من كده\nمحاولة 4: 43 — أصغر من كده\nمحاولة 5: 40 — أكبر من كده\nمحاولة 6: 41 — أكبر من كده\nمحاولة 7: 42 — صح!\n--- السر 7 ---\nمحاولة 1: 50 — أصغر من كده\nمحاولة 2: 25 — أصغر من كده\nمحاولة 3: 12 — أصغر من كده\nمحاولة 4: 6 — أكبر من كده\nمحاولة 5: 9 — أصغر من كده\nمحاولة 6: 7 — صح!\n--- السر 100 ---\nمحاولة 1: 50 — أكبر من كده\nمحاولة 2: 75 — أكبر من كده\nمحاولة 3: 88 — أكبر من كده\nمحاولة 4: 94 — أكبر من كده\nمحاولة 5: 97 — أكبر من كده\nمحاولة 6: 99 — أكبر من كده\nمحاولة 7: 100 — صح!\nمجموع المحاولات: 20',
    'password_gen.sahl': 'كلمة سر 1: yZWj2r4lcJg5 — قوية\nكلمة سر 2: ydaLCLiZAZov — متوسطة\nكلمة سر 3: GZylKfafi5Kh — قوية\nقصيرة: ضعيفة',
    'prime_sieve.sahl': 'الأعداد الأولية لحد 50:\n2، 3، 5، 7، 11، 13، 17، 19، 23، 29، 31، 37، 41، 43، 47\nعددها: 15\nمجموعها: 328\nتوأم: 3 و 5\nتوأم: 5 و 7\nتوأم: 11 و 13\nتوأم: 17 و 19\nتوأم: 29 و 31\nتوأم: 41 و 43\nعدد التوائم: 6',
    'quiz.sahl': 'سؤال 1: عاصمة مصر ايه؟\n  إجابتك: القاهرة — صح!\nسؤال 2: كام عدد أيام السنة الكبيسة؟\n  إجابتك: 365 — غلط، الصح: 366\nسؤال 3: أكبر كوكب في المجموعة الشمسية؟\n  إجابتك: المشتري — صح!\nسؤال 4: 5 + 7 * 2 = ؟\n  إجابتك: 19 — صح!\nنتيجتك: 3 من 4\nكويس، كمّل كده',
    'sorting_visualizer.sahl': 'قبل الترتيب:\n██████ 6\n██ 2\n████████ 8\n███ 3\n█████████ 9\n█ 1\n█████ 5\nبعد لفة 1: 2 6 3 8 1 5 9\nبعد لفة 2: 2 3 6 1 5 8 9\nبعد لفة 3: 2 3 1 5 6 8 9\nبعد لفة 4: 2 1 3 5 6 8 9\nبعد لفة 5: 1 2 3 5 6 8 9\nبعد لفة 6: 1 2 3 5 6 8 9\nبعد الترتيب:\n█ 1\n██ 2\n███ 3\n█████ 5\n██████ 6\n████████ 8\n█████████ 9\nاللفات: 6، التبديلات: 11\nللتأكد، مرتبة جاهزة: 1 2 3 5 6 8 9',
    'text_analyzer.sahl': 'عدد الكلمات: 11\nعدد الحروف (بالمسافات): 62\nأطول كلمة: والبرمجة (8 حروف)\nالكلمات المختلفة: 9\nأكتر كلمة اتكررت: سهل (3 مرات)',
    'todo.sahl': 'مهام النهارده:\n1. [خلصت] أذاكر رياضيات\n2. [لسه] أتمرن برمجة بسهل\n3. [خلصت] أشتري كراسة\nالباقي: 1 من 3',
    'unit_converter.sahl': '=== محول الوحدات ===\n10 كم = 6.21 ميل\n10 ميل = 16.09 كم\n0 مئوي = 32 فهرنهايت\n25 مئوي = 77 فهرنهايت\n37 مئوي = 98.6 فهرنهايت\n100 مئوي = 212 فهرنهايت\n212 فهرنهايت = 100 مئوي\n70 كيلو = 154.32 رطل\n20 لتر = 5.28 جالون',
    'weather_mock.sahl': 'القاهرة: 34 مئوي (93.2 فهرنهايت)، مشمس، رطوبة 30%\n  النصيحة: لبس صيفي خفيف\nالإسكندرية: 29 مئوي (84.2 فهرنهايت)، غائم جزئيا، رطوبة 65%\n  النصيحة: جو معتدل، لبس عادي\nأسوان: 41 مئوي (105.8 فهرنهايت)، مشمس جدا، رطوبة 15%\n  النصيحة: حر شديد، اشرب مية كتير وبلاش شمس الضهر\nالمنصورة: 31 مئوي (87.8 فهرنهايت)، مشمس، رطوبة 45%\n  النصيحة: لبس صيفي خفيف\nمتوسط الحرارة: 33.75 مئوي\nأحر مدينة: أسوان بـ 41 درجة',
}

programs_dir = os.path.join(ROOT, "examples", "programs")
on_disk = sorted(f for f in os.listdir(programs_dir) if f.endswith(".sahl"))
if on_disk == sorted(EXPECTED):
    passed += 1
    print(f"  ✓ 15 برنامج في examples/programs ({len(on_disk)})")
else:
    failed += 1
    print(f"  ✗ ملفات البرامج {on_disk} != المتوقع {sorted(EXPECTED)}")

for fname in sorted(EXPECTED):
    with open(os.path.join(programs_dir, fname), encoding="utf-8") as fh:
        check(f"برنامج {fname}", fh.read(), EXPECTED[fname])


# ============ 2) فحص خصائص: تعبيرات عشوائية سهل مقابل بايثون ============
class ExprGen:
    """بيولد تعبير سهل وقيمته في بايثون في نفس الوقت."""

    def __init__(self, rng):
        self.rng = rng

    def num(self, depth=0):
        rng = self.rng
        if depth >= 3 or rng.random() < 0.35:
            if rng.random() < 0.25:
                v = rng.choice([0.5, 1.5, 2.25, -3.5, 0.1, 7.75])
                return repr(v), v
            v = rng.randint(-20, 20)
            return f"({v})", v
        kind = rng.random()
        if kind < 0.15:
            src, v = self.num(depth + 1)
            return f"(-{src})", -v
        if kind < 0.25:  # طول نص أو قائمة
            src, v = (self.text(depth + 1) if rng.random() < 0.5
                      else self.lst(depth + 1))
            return f"طول({src})", len(v)
        a_src, a = self.num(depth + 1)
        b_src, b = self.num(depth + 1)
        op = rng.choice(["+", "-", "*", "/", "//", "%"])
        if op in ("/", "//", "%") and b == 0:
            b_src, b = "(2 + 1)", 3
        if op == "+":
            v = a + b
        elif op == "-":
            v = a - b
        elif op == "*":
            v = a * b
        elif op == "/":
            v = a / b
        elif op == "//":
            v = a // b
        else:
            v = a % b
        if abs(v) > 10 ** 12:  # خليك في حدود معقولة
            return "(7)", 7
        return f"({a_src} {op} {b_src})", v

    def text(self, depth=0):
        rng = self.rng
        pool = ["أهلا", "سلام", "abc", "AbC", "  مسافة  ", "", "سهل",
                "a,b,c", "x", "برمجة"]
        if depth >= 3 or rng.random() < 0.4:
            v = rng.choice(pool)
            return f'"{v}"', v
        kind = rng.random()
        src, v = self.text(depth + 1)
        if kind < 0.3:
            src2, v2 = self.text(depth + 1)
            return f"({src} + {src2})", v + v2
        if kind < 0.45:
            n = rng.randint(-1, 3)
            return f"({src} * ({n}))", v * n
        if kind < 0.6:
            method, fn = rng.choice([("كبير", str.upper), ("صغير", str.lower),
                                     ("قص", str.strip)])
            return f"{src}.{method}()", fn(v)
        if kind < 0.75:
            return f'{src}.استبدل("a", "X")', v.replace("a", "X")
        if v:  # فهرسة حرف، ممكن سالبة
            i = rng.randint(-len(v), len(v) - 1)
            return f"{src}[({i})]", v[i]
        return src, v

    def lst(self, depth=0):
        rng = self.rng
        if depth >= 3 or rng.random() < 0.45:
            if rng.random() < 0.6:
                v = [rng.randint(-9, 9) for _ in range(rng.randint(0, 6))]
            else:
                v = [rng.choice(["أ", "ب", "ج", "x"])
                     for _ in range(rng.randint(0, 5))]
            src = "[" + "، ".join(repr(x).replace("'", '"') for x in v) + "]"
            return src, v
        src, v = self.lst(depth + 1)
        kind = rng.random()
        if kind < 0.2 and v and isinstance(v[0], int):
            return (f"{src}.حول(دالة(س) {{ رجع س * 2 + 1 }})",
                    [x * 2 + 1 for x in v])
        if kind < 0.35 and v and isinstance(v[0], int):
            return (f"{src}.صفي(دالة(س) {{ رجع س % 2 == 0 }})",
                    [x for x in v if x % 2 == 0])
        if kind < 0.5:
            return f"{src}.مرتبة()", sorted(v)
        if kind < 0.6:
            return f"{src}.معكوسة()", list(reversed(v))
        if kind < 0.7:
            return f"{src}.فريدة()", list(dict.fromkeys(v))
        if kind < 0.8:
            n = rng.randint(0, 2)
            return f"({src} * ({n}))", v * n
        src2, v2 = self.lst(depth + 1)
        if bool(v) != bool(v2) or (v and v2 and
                                   isinstance(v[0], int) != isinstance(v2[0], int)):
            return src, v
        return f"({src} + {src2})", v + v2

    def boolean(self, depth=0):
        rng = self.rng
        if depth >= 2 or rng.random() < 0.45:
            kind = rng.random()
            if kind < 0.5:
                a_src, a = self.num(2)
                b_src, b = self.num(2)
                op = rng.choice(["<", ">", "<=", ">=", "==", "!="])
                v = {"<": a < b, ">": a > b, "<=": a <= b,
                     ">=": a >= b, "==": a == b, "!=": a != b}[op]
                return f"({a_src} {op} {b_src})", v
            if kind < 0.65:  # مقارنة متسلسلة زي بايثون
                a, b, c = (rng.randint(-5, 10) for _ in range(3))
                return f"({a} <= {b} <= {c})", a <= b <= c
            if kind < 0.8:
                src, v = self.lst(3)
                item = rng.randint(-9, 9)
                return f"({item} في {src})", item in v
            src, v = self.text(3)
            needle = rng.choice(["أ", "a", "سهل", "zz"])
            return f'("{needle}" في {src})', needle in v
        kind = rng.random()
        a_src, a = self.boolean(depth + 1)
        if kind < 0.35:
            return f"(مش {a_src})", not a
        b_src, b = self.boolean(depth + 1)
        if kind < 0.65:
            return f"({a_src} و {b_src})", a and b
        return f"({a_src} او {b_src})", a or b

    def any_expr(self):
        kind = self.rng.random()
        if kind < 0.4:
            return self.num()
        if kind < 0.6:
            return self.text()
        if kind < 0.8:
            return self.lst()
        return self.boolean()


def values_match(sahl_value, py_value):
    if isinstance(py_value, bool):
        return isinstance(sahl_value, bool) and sahl_value == py_value
    if isinstance(py_value, list):
        return (isinstance(sahl_value, list)
                and len(sahl_value) == len(py_value)
                and all(values_match(s, p)
                        for s, p in zip(sahl_value, py_value)))
    if isinstance(py_value, (int, float)):
        return (isinstance(sahl_value, (int, float))
                and not isinstance(sahl_value, bool)
                and sahl_value == py_value)
    return sahl_value == py_value


gen = ExprGen(random.Random(20261223))
mismatches = []
for i in range(600):
    src, expected = gen.any_expr()
    interp = Interpreter(out=io.StringIO())
    try:
        interp.run(f"متغير نتيجة_فحص = {src}")
        got = interp.globals.vars.get("نتيجة_فحص", "<مفيش>")
    except Exception as e:
        mismatches.append(f"{src} -> {type(e).__name__}: {e}")
        continue
    if not values_match(got, expected):
        mismatches.append(f"{src} -> سهل {got!r} != بايثون {expected!r}")
if mismatches:
    failed += 1
    print(f"  ✗ خصائص التعبيرات: {len(mismatches)}/600 غلط، أولها:")
    for m in mismatches[:5]:
        print(f"      {m}")
else:
    passed += 1
    print("  ✓ خصائص التعبيرات: 600 تعبير عشوائي (حساب/نصوص/قوائم/منطق) "
          "طابقوا بايثون")


# ============ 3) فاز المحلل: خطأ عربي أو نجاح، أبدا كراش/تعليق ============
class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


class CappedOut(io.StringIO):
    def __init__(self):
        super().__init__()
        self.total = 0

    def write(self, s):
        self.total += len(s)
        if self.total <= 20000:
            return super().write(s)
        return len(s)


def fuzz_run(src, timeout=0.5):
    """يرجع: ok / arabic-error / timeout / crash:<النوع>"""
    signal.signal(signal.SIGALRM, _alarm)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        Interpreter(out=CappedOut()).run(src)
        return "ok"
    except SahlError as e:
        arabic = any("\u0600" <= ch <= "\u06ff" for ch in str(e))
        return "arabic-error" if arabic else f"non-arabic-error:{e}"
    except _Timeout:
        return "timeout"
    except RecursionError:
        return "crash:RecursionError"
    except Exception as e:
        return f"crash:{type(e).__name__}:{e}"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


TOKEN_POOL = [
    "متغير", "ثابت", "اطبع", "لو", "ولا", "طالما", "كرر", "من", "الى",
    "في", "خطوة", "دالة", "رجع", "اقطع", "كمل", "صح", "غلط", "فاضي",
    "صنف", "حاول", "امسك", "ارمي", "استورد", "و", "او", "مش", "طابق",
    "حالة", "نفسه", "انشئ", "س", "ق", "اسم", "طول", "ضيف", "نص", "رقم",
    "0", "1", "5", "42", "3.5", '"أهلا"', '"x"', "+", "-", "*", "/",
    "//", "%", "==", "!=", "<", ">", "<=", ">=", "=", "+=", "(", ")",
    "{", "}", "[", "]", ",", "،", ":", ".", "..", "?.", "?:", "=>",
    "@", "؟", "!", "#تعليق\n", "😀", "^", "$س", ";", "؛",
]
rng = random.Random(987654321)
outcomes = {}
bad = []
for i in range(1500):
    src = " ".join(rng.choices(TOKEN_POOL, k=rng.randint(1, 24)))
    result = fuzz_run(src)
    outcomes[result.split(":")[0]] = outcomes.get(result.split(":")[0], 0) + 1
    if result not in ("ok", "arabic-error"):
        bad.append((src, result))
if bad:
    failed += 1
    print(f"  ✗ فاز رموز عشوائية: {len(bad)} نتيجة وحشة {outcomes}، أولها:")
    for src, result in bad[:5]:
        print(f"      {result} :: {src!r}")
else:
    passed += 1
    print(f"  ✓ فاز رموز عشوائية: 1500 برنامج {outcomes} — "
          "مفيش كراش ولا تعليق ولا خطأ غير عربي")

# برامج سليمة معدّلة عشوائيا (حذف/تكرار/تبديل/استبدال رمز)
SEED_PROGRAMS = [
    "متغير س = 0 كرر ع من 1 الى 5 { س += ع } اطبع س",
    "دالة ضعف(ن) { رجع ن * 2 } اطبع ضعف(21)",
    "متغير ق = [3، 1، 2] اطبع ق.مرتبة()، طول(ق)",
    "لو 1 < 2 { اطبع \"أصغر\" } ولا { اطبع \"أكبر\" }",
    "صنف نقطة { متغير س دالة انشئ(قيمة) { نفسه.س = قيمة } } "
    "اطبع نقطة(7).س",
    "حاول { اطبع 1 / 0 } امسك خطأ { اطبع خطأ }",
    "متغير د = {\"أ\": 1} اطبع د[\"أ\"]",
    "متغير ع = 0 طالما ع < 3 { ع += 1 } اطبع ع",
]
outcomes = {}
bad = []
for i in range(800):
    tokens = rng.choice(SEED_PROGRAMS).split(" ")
    for _ in range(rng.randint(1, 3)):
        if not tokens:
            break
        action = rng.random()
        pos = rng.randrange(len(tokens))
        if action < 0.35:
            tokens.pop(pos)
        elif action < 0.55:
            tokens.insert(pos, tokens[pos])
        elif action < 0.75 and len(tokens) > 1:
            other = rng.randrange(len(tokens))
            tokens[pos], tokens[other] = tokens[other], tokens[pos]
        else:
            tokens[pos] = rng.choice(TOKEN_POOL)
    src = " ".join(tokens)
    result = fuzz_run(src)
    outcomes[result.split(":")[0]] = outcomes.get(result.split(":")[0], 0) + 1
    # تعديل ممكن يعمل حلقة لا نهائية سليمة نحويا (طالما من غير تقدم) —
    # دي مش غلطة محلل، بايثون نفسها بتعلق فيها؛ بنعدها لوحدها
    if result not in ("ok", "arabic-error", "timeout"):
        bad.append((src, result))
timeouts = outcomes.get("timeout", 0)
if bad or timeouts > 16:  # أكتر من 2% تعليق = مشكلة حقيقية
    failed += 1
    print(f"  ✗ فاز برامج معدّلة: {len(bad)} نتيجة وحشة {outcomes}، أولها:")
    for src, result in bad[:5]:
        print(f"      {result} :: {src!r}")
else:
    passed += 1
    print(f"  ✓ فاز برامج معدّلة: 800 تعديل {outcomes} — "
          "مفيش كراش ولا خطأ غير عربي "
          f"(و{timeouts} حلقة لا نهائية سليمة نحويا)")


# ============ 4) انحدارات: كراشات كانت بتطلع استثناءات بايثون ============
check_error("طول رقم", "اطبع طول(5)", "طول")
check_error("طول فاضي", "اطبع طول(فاضي)")
check_error("ضيف لرقم", "ضيف(5، 1)", "ضيف")
check_error("ضيف لنص", 'ضيف("أب"، "ج")')
check_error("مدى من غير قيم", "اطبع مدى()", "مدى")
check_error("مدى قيم زيادة", "اطبع مدى(1، 2، 3، 4)")
check_error("مدى خطوة صفر", "اطبع مدى(1، 5، 0)", "صفر")
check_error("مدى نص", 'اطبع مدى("أ")')
check_error("جذر سالب", "استورد رياضيات اطبع جذر(-1)")
check_error("اكبر من غير قيم", "استورد رياضيات اطبع اكبر()")
check_error("اكبر مخلوط", 'استورد رياضيات اطبع اكبر("أ"، 1)')
check_error("عشوائي معكوس", "استورد رياضيات اطبع عشوائي(5، 1)")
check_error("قوة مركبة", "استورد رياضيات اطبع قوة(-2، 0.5)", "قوة")
check_error("ارضية نص", 'استورد رياضيات اطبع ارضية("أ")')
# رتب مخلوط: كان كراش بايثون، ودلوقتي بيترتب بمفتاح سهل زي مرتبة()
# وزي SahlRT.sort في APK (أرقام، نصوص، منطقي) — تكافؤ مفسر/APK
check("رتب مخلوط من المكتبة", 'استورد قوائم اطبع رتب(["ب"، 1، صح])',
      "[1، ب، صح]")
check_error("قسم بفاصل فاضي", 'اطبع "أب".قسم("")')
check_error("مفتاح قاموس قائمة", "متغير د = {[1]: 2}", "مفتاح")
check_error("اقطع بره حلقة", "اقطع", "اقطع")
check_error("كمل بره حلقة", "كمل", "كمل")
check_error("رجع بره دالة", "رجع 5", "رجع")
check_error("اقطع جوه دالة جوه حلقة",
            "دالة ف() { اقطع } كرر س من 1 الى 3 { ف() اطبع س }", "اقطع")
check_error("كرر من نص", 'كرر س من "أ" الى 3 { اطبع س }')
check_error("كرر خطوة نص", 'كرر س من 1 الى 3 خطوة "أ" { اطبع س }')
check_error("تكرار ذاتي عميق",
            "دالة ف(ن) { رجع ف(ن + 1) } اطبع ف(0)", "عميق")
check_error("أقواس عميقة قوي", "اطبع " + "(" * 300 + "1" + ")" * 300,
            "عميق")
check_error("معامل مكرر", "دالة ف(أ، أ) { رجع أ } اطبع ف(1، 2)", "مكرر")
check_error("باقي قسمة على نص", 'اطبع "أ%sب" % "ج"', "%")
check_error("ارمي من غير ما يتمسك", 'ارمي "بووم"', "امسك")

# سلوكيات اتصلحت لقيم صح
check("مقارنة متسلسلة", "اطبع 3 > 2 > 1، 1 <= 5 <= 10، 1 <= 50 <= 10",
      "صح صح غلط")
check("ترميز علمي وفواصل أرقام", "اطبع 1e3، 1.5e-2، 1_000_000",
      "1000 0.015 1000000")
check("BOM وفاصلة منقوطة عربية", "﻿اطبع 1؛ اطبع 2", "1\n2")
check("طول مدى لسه شغال", "اطبع طول(1..5)، طول(مدى(3))", "5 3")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
