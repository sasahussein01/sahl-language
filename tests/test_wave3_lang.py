#!/usr/bin/env python3
# اختبارات موجة 3: تجميع نصوص StringBuilder + مرتبة تنازلي بمفتاح +
# ثابت + شرائح + شرطي ? : + قوة ** — شغلها: python3 tests/test_wave3_lang.py
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError  # noqa: E402
from sahl_lang.codegen import Codegen, transpile  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.semantic import analyze  # noqa: E402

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
    global passed, failed
    try:
        run(code)
        failed += 1
        print(f"  ✗ {name}: كان لازم يطلع خطأ")
    except SahlError as e:
        if needle is None or needle in str(e):
            passed += 1
            print(f"  ✓ {name}")
        else:
            failed += 1
            print(f"  ✗ {name}: خطأ من غير «{needle}»: {e}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: خطأ غير متوقع {type(e).__name__}: {e}")


def check_semantic(name, code, should_error=True, needle=None):
    global passed, failed
    try:
        errors = analyze(Parser(tokenize(code)).parse())
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {type(e).__name__}: {e}")
        return
    if should_error and errors and (
            needle is None or any(needle in str(e) for e in errors)):
        passed += 1
        print(f"  ✓ {name}")
    elif not should_error and not errors:
        passed += 1
        print(f"  ✓ {name}")
    else:
        failed += 1
        print(f"  ✗ {name}: {[str(e) for e in errors]}")


def check_codegen_error(name, code, needle=None):
    """المولد نفسه يرفض حتى من غير فحص دلالي قبله."""
    global passed, failed
    try:
        Codegen().generate(source=code)
        failed += 1
        print(f"  ✗ {name}: كان لازم المولد يطلع خطأ")
    except SahlError as e:
        if needle is None or needle in str(e):
            passed += 1
            print(f"  ✓ {name}")
        else:
            failed += 1
            print(f"  ✗ {name}: خطأ من غير «{needle}»: {e}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: خطأ غير متوقع {type(e).__name__}: {e}")


def check_java(name, code, needles=(), absent=()):
    global passed, failed
    try:
        java, _app, _perms = transpile(code)
        for needle in needles:
            assert needle in java, f"مش موجود في Java: {needle!r}"
        for needle in absent:
            assert needle not in java, f"موجود في Java وماينفعش: {needle!r}"
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


# ---------- مرتبة: تنازلي بمفتاح ----------
KEYED = '''
متغير ق = [["أ", 2], ["ب", 1], ["ج", 2]]
متغير مفتاح = دالة(عنصر) { رجع عنصر[1] }
'''
check("مرتبة(مفتاح، صح) تنازلي ومستقر للمتساويين",
      KEYED + "اطبع ق.مرتبة(مفتاح، صح)",
      "[[أ، 2]، [ج، 2]، [ب، 1]]")
check("مرتبة(صح، مفتاح) ترتيب معكوس مقبول",
      KEYED + "اطبع ق.مرتبة(صح، مفتاح)",
      "[[أ، 2]، [ج، 2]، [ب، 1]]")
check("مرتبة العالمية بمفتاح وتنازلي",
      KEYED + "اطبع مرتبة(ق، مفتاح، صح)",
      "[[أ، 2]، [ج، 2]، [ب، 1]]")
check("مرتبة(صح) تنازلي من غير مفتاح",
      "اطبع [3, 1, 2].مرتبة(صح)", "[3، 2، 1]")
check("مرتبة(غلط) تصاعدي",
      "اطبع [3, 1, 2].مرتبة(غلط)", "[1، 2، 3]")
check("مرتبة kwargs تنازلي",
      "اطبع [3, 1, 2].مرتبة(تنازلي = صح)\n"
      "اطبع مرتبة([3, 1, 2], تنازلي = صح)",
      "[3، 2، 1]\n[3، 2، 1]")
check("مرتبة فاضي يعني وسيط مش مبعوت",
      "اطبع [3, 1, 2].مرتبة(فاضي، صح)", "[3، 2، 1]")
check("مرتبة تنازلي نصوص ومختلط زي المفسر",
      'اطبع ["ب", "أ"].مرتبة(صح)\n'
      'اطبع [صح، "أ", 2، غلط، 1].مرتبة()',
      "[ب، أ]\n[1، 2، أ، غلط، صح]")
check_error("مرتبة برقم خطأ", "اطبع [2, 1].مرتبة(5)", "مرتبة")
check_error("مرتبة بمفتاحين خطأ",
            KEYED + "اطبع ق.مرتبة(مفتاح، مفتاح)", "مفتاح واحدة")
check_error("مرتبة بتنازلي مرتين خطأ",
            "اطبع [2, 1].مرتبة(صح، غلط)", "تنازلي واحدة")
check_semantic("دلالي: مرتبة برقم حرفي خطأ",
               "متغير ق = [2, 1]\nاطبع ق.مرتبة(5)", needle="مرتبة")
check_java("Java: مرتبة تنازلي بتروح لـ __sahlColl",
           "متغير ق = [3, 1, 2]\nمتغير ر = ق.مرتبة(صح)\nاطبع ر",
           needles=('__sahlColl(', '"sorted", true'))

# ---------- ثابت ----------
check("ثابت بيقرا عادي", "ثابت حد = 10\nاطبع حد", "10")
check("const الإنجليزية", "const حد = 10\nاطبع حد", "10")
check("ثابت قائمة: تعديل المحتوى مسموح (الربط ثابت مش المحتوى)",
      "ثابت ق = [1]\nضيف(ق، 2)\nق[0] = 9\nاطبع ق", "[9، 2]")
check("تظليل ثابت بمتغير داخلي مسموح",
      "ثابت س = 1\nلو صح { متغير س = 3 س = 4 اطبع س }\nاطبع س",
      "4\n1")
check("تظليل ثابت بمعامل دالة مسموح",
      "ثابت س = 1\nدالة ف(س) { س = س + 1 رجع س }\nاطبع ف(10)\nاطبع س",
      "11\n1")
check("تظليل ثابت بمتغير حلقة مسموح",
      "ثابت س = 9\nكرر س من 1 الى 2 { س = س + 10 اطبع س }\nاطبع س",
      "11\n12\n9")
check("حقل ثابت بيقرا من نفسه ومن الكائن",
      "صنف صندوق { ثابت سعة = 5 دالة اقرا() { رجع نفسه.سعة } }\n"
      "متغير ص = صندوق()\nاطبع ص.اقرا()\nاطبع ص.سعة",
      "5\n5")
check_error("إعادة تعيين ثابت خطأ", "ثابت س = 5\nس = 6", "ثابت")
check_error("ثابت += خطأ", "ثابت س = 5\nس += 1", "ثابت")
check_error("ثابت من غير قيمة خطأ", "ثابت س", "لازم ياخد قيمة")
check_error("إعادة تعريف ثابت بمتغير خطأ",
            "ثابت س = 1\nمتغير س = 2", "ثابت")
check_error("تعريف ثابت فوق اسم موجود خطأ",
            "متغير س = 1\nثابت س = 2", "ثابت")
check_error("دالة بتعين ثابت خارجي خطأ وقت النداء",
            "ثابت س = 1\nدالة غ() { س = 2 }\nغ()", "ثابت")
check_error("لامبدا بتعين ثابت خارجي خطأ وقت النداء",
            "ثابت س = 1\nمتغير غ = دالة() { س = 2 }\nغ()", "ثابت")
check_error("تعيين حقل ثابت من الكائن خطأ",
            "صنف صندوق { ثابت سعة = 5 }\nمتغير ص = صندوق()\nص.سعة = 6",
            "ثابت")
check_error("تعيين حقل ثابت من نفسه خطأ",
            "صنف صندوق { ثابت سعة = 5 دالة غ() { نفسه.سعة = 6 } }\n"
            "صندوق().غ()",
            "ثابت")
check_error("تعيين حقل ثابت من اسم الصنف خطأ",
            "صنف صندوق { ثابت سعة = 5 }\nصندوق.سعة = 6", "ثابت")
check_error("إعادة تعريف حقل ثابت موروث خطأ",
            "صنف أب { ثابت سعة = 5 }\nصنف ابن يرث أب { متغير سعة = 6 }",
            "ثابت")
check_semantic("دلالي: إعادة تعيين ثابت",
               "ثابت س = 5\nس = 6", needle="ثابت")
check_semantic("دلالي: دالة قبل الثابت وبتعينه",
               "دالة غ() { س = 6 }\nثابت س = 5", needle="ثابت")
check_semantic("دلالي: لامبدا بتعين ثابت خارجي",
               "ثابت س = 5\nمتغير غ = دالة() { س = 6 }", needle="ثابت")
check_semantic("دلالي: زر بيعين ثابت",
               'ثابت س = 5\nتطبيق "أ" { زر "ز" { س = 6 } }',
               needle="ثابت")
check_semantic("دلالي: حقل ثابت من نفسه",
               "صنف صندوق { ثابت سعة = 5 دالة غ() { نفسه.سعة = 6 } }",
               needle="ثابت")
check_semantic("دلالي: حقل ثابت من كائن معروف النوع",
               "صنف صندوق { ثابت سعة = 5 }\nمتغير ص = صندوق()\nص.سعة = 6",
               needle="ثابت")
check_semantic("دلالي: تظليل ثابت سليم",
               "ثابت س = 1\nلو صح { متغير س = 3 س = 4 }",
               should_error=False)
check_semantic("دلالي: تعديل محتوى قائمة ثابت سليم",
               "ثابت ق = [1]\nضيف(ق، 2)\nق[0] = 9",
               should_error=False)
check_codegen_error("مولد: إعادة تعيين ثابت من غير دلالة",
                    "ثابت س = 5\nس = 6", needle="ثابت")
check_codegen_error("مولد: دالة قبل الثابت وبتعينه",
                    "دالة غ() { س = 6 }\nثابت س = 5", needle="ثابت")
check_codegen_error("مولد: ثابت بره وتطبيق جوه بيعيد تعريفه",
                    'ثابت س = 1\nتطبيق "أ" { متغير س = 2 }',
                    needle="ثابت")
check_java("Java: ثابت محلي وحقل ثابت بيبقوا final",
           "صنف صندوق { ثابت سعة = 5 دالة اقرا() { رجع نفسه.سعة } }\n"
           "دالة ف() { ثابت حد = 10 رجع حد }\n"
           'تطبيق "أ" { عنوان نص(ف()) }',
           needles=("final Object",))

# ---------- شرائح ----------
SLICES = "متغير ق = [0, 1, 2, 3, 4]\n"
check("شريحة قائمة أساسية ونهاية مش شاملة",
      SLICES + "اطبع ق[1:3]", "[1، 2]")
check("شريحة سالبة من الآخر",
      SLICES + "اطبع ق[-2:]\nاطبع ق[:-1]", "[3، 4]\n[0، 1، 2، 3]")
check("شريحة كاملة وخطوة وعكس",
      SLICES + "اطبع ق[:]\nاطبع ق[::2]\nاطبع ق[::-1]\n"
      "اطبع ق[::-2]\nاطبع ق[:-1:-1]",
      "[0، 1، 2، 3، 4]\n[0، 2، 4]\n[4، 3، 2، 1، 0]\n"
      "[4، 2، 0]\n[]")
check("شريحة بره الحدود بتتقص زي Python",
      SLICES + "اطبع ق[10:20]\nاطبع ق[-100:100]",
      "[]\n[0، 1، 2، 3، 4]")
check("شريحة نص عربي وسالب",
      'اطبع "أهلا"[1:3]\nاطبع "أهلا"[-1:]\nاطبع "أهلا"[::-1]',
      "هل\nا\nالهأ")
check("شريحة آمنة على فاضي",
      "متغير ف = فاضي\nاطبع ف?.[1:3]", "فاضي")
check("شريحة مدى بترجع قائمة",
      "اطبع (1..5)[1:3]", "[2، 3]")
check_error("شريحة خطوة صفر خطأ", "اطبع [1, 2][::0]", "صفر")
check_error("شريحة حد نصي خطأ",
            'متغير ق = [1, 2]\nاطبع ق["أ":2]', "أرقام صحيحة")
check_error("شريحة على رقم خطأ", "اطبع 5[1:2]", "شريحة")
check_error("تعيين لشريحة مرفوض",
            "متغير ق = [1, 2]\nق[0:1] = [9]", "شريحة")
check_semantic("دلالي: شريحة خطوة صفر حرفية",
               "متغير ق = [1, 2]\nاطبع ق[::0]", needle="صفر")
check_java("Java: شريحة بتروح لـ SahlRT.slice",
           "متغير ق = [0, 1, 2, 3]\nمتغير ش = ق[-2:]\nاطبع ش",
           needles=("SahlRT.slice(",))

# ---------- شرطي ? : ----------
check("شرطي بعلامة ?",
      'اطبع صح ? "أ" : "ب"\nاطبع غلط ? "أ" : "ب"', "أ\nب")
check("شرطي بعلامة ؟ العربية",
      'اطبع صح ؟ "أ" : "ب"\nاطبع غلط ؟ "أ" : "ب"', "أ\nب")
check("شرطي متداخل يمين التجميع",
      "اطبع صح ? غلط ? 1 : 2 : 3", "2")
check("الفرع المش مختار مايتقيمش",
      "متغير ع = 0\nدالة زود() { ع += 1 رجع ع }\n"
      'اطبع صح ? "ثابت" : زود()\nاطبع ع',
      "ثابت\n0")
check("شرطي مع قابل للفراغ وElvis وآمن",
      "متغير س: نص؟ = فاضي\nاطبع س?.طول ?: 7\n"
      'اطبع س == فاضي ? "فارغ" : س',
      "7\nفارغ")
check_error("شرطي ناقص : خطأ", "اطبع صح ? 1", "الشرطي")
check_java("Java: شرطي بأنواع مختلطة",
           'متغير ت = صح ? 1 : "أ"\nاطبع ت',
           needles=("SahlRT.truthy(", " ? "))

# ---------- قوة ** ----------
check("قوة أساسية", "اطبع 2 ** 3", "8")
check("قوة يمين التجميع", "اطبع 2 ** 3 ** 2", "512")
check("قوة أقوى من ضرب وسالب بره",
      "اطبع -2 ** 2\nاطبع 2 * 3 ** 2", "-4\n18")
check("أس سالب وكسري",
      "اطبع 2 ** -2\nاطبع 9 ** 0.5", "0.25\n3")
check("قوة مركبة **=",
      "متغير س = 3\nس **= 2\nاطبع س", "9")
check_error("قوة صفر بأس سالب خطأ", "اطبع 0 ** -1", "صفر")
check_error("قوة نص خطأ", 'اطبع "أ" ** 2', "للأرقام")
check_error("قوة منطقي خطأ", "اطبع صح ** 2", "للأرقام")
check_error("قوة سالب بأس كسري خطأ", "اطبع (-2) ** 0.5", "كسري")
check_error("قوة ناتج ضخم خطأ", "اطبع 10 ** 400", "كبير")
check_java("Java: قوة بتروح لـ SahlRT.pow يمين التجميع",
           "متغير ب = 2 ** 3 ** 2\nاطبع ب",
           needles=("SahlRT.pow(2L, SahlRT.pow(3L, 2L))",))

# ---------- تجميع نصوص: StringBuilder في المولد ----------
check("تجميع س = س + نص في حلقة: نتيجة المفسر",
      'متغير س = ""\nكرر ع من 1 الى 5 { س = س + "سهل" }\nاطبع طول(س)',
      "15")
check_java("Java: س = س + نص بيتحول StringBuilder",
           'دالة نصوص(ن) { متغير س = "" '
           'كرر ع من 1 الى ن { س = س + "سهل" } رجع طول(س) }\n'
           'تطبيق "أ" { عنوان نص(نصوص(3)) }',
           needles=("StringBuilder __sb", ".append(\"سهل\")",
                    ".toString()"))
check_java("Java: س += قيمة بيتحول StringBuilder",
           'دالة ف() { متغير س = "أ" متغير ع = 0 '
           'طالما ع < 3 { س += ع ع += 1 } رجع س }\n'
           'تطبيق "أ" { عنوان ف() }',
           needles=("StringBuilder __sb", ".append(SahlRT.text("))
check_java("Java: تجميع متسلسل س = س + أ + ب appends متتابعة",
           'دالة ف() { متغير س = "" '
           'كرر ع من 1 الى 3 { س = س + ع + "-" } رجع س }\n'
           'تطبيق "أ" { عنوان ف() }',
           needles=("StringBuilder __sb", '.append("-")'))
check_java("Java: قراءة المتغير جوه الحلقة تمنع التحويل",
           'دالة ف() { متغير س = "" '
           'كرر ع من 1 الى 3 { س += "أ" متغير ن = طول(س) } رجع س }\n'
           'تطبيق "أ" { عنوان ف() }',
           absent=("StringBuilder __sb",))
check_java("Java: نداء في جزء التجميع يمنع التحويل",
           'دالة قطعة() { رجع "ب" }\n'
           'دالة ف() { متغير س = "" '
           'كرر ع من 1 الى 3 { س += قطعة() } رجع س }\n'
           'تطبيق "أ" { عنوان ف() }',
           absent=("StringBuilder __sb",))
check_java("Java: متغير عام مع نداء في الحلقة مايتحولش",
           'متغير عام = ""\nمتغير عداد = 0\n'
           'دالة زود() { عداد += 1 }\n'
           'دالة ف() { كرر ع من 1 الى 3 { عام += "س" زود() } رجع عام }\n'
           'تطبيق "أ" { عنوان ف() }',
           absent=("StringBuilder __sb",))
check_java("Java: متغير محلي مع نداء جانبي بيتحول عادي",
           'متغير عداد = 0\nدالة زود() { عداد += 1 }\n'
           'دالة ف() { متغير س = "" '
           'كرر ع من 1 الى 3 { س += "أ" زود() } رجع س }\n'
           'تطبيق "أ" { عنوان ف() }',
           needles=("StringBuilder __sb",))
check("تجميع مع كمل واقطع: نتيجة المفسر",
      'متغير س = ""\n'
      'كرر ع من 1 الى 5 { لو ع == 3 { كمل } س += ع }\nاطبع س\n'
      'متغير ت = ""\n'
      'كرر ع من 1 الى 5 { لو ع == 3 { اقطع } ت += ع }\nاطبع ت',
      "1245\n12")
check("تجميع صفر لفات مايغيرش القيمة ولا نوعها",
      'متغير س = 5\nطالما غلط { س += "س" }\nاطبع س\nاطبع نوع(س)',
      "5\nرقم")
check("كرر نازل من غير خطوة وتعيين متغير الحلقة مايغيرش التسلسل",
      'متغير س = ""\nكرر ع من 3 الى 1 { س += ع }\nاطبع س\n'
      'متغير ت = ""\nكرر ع من 1 الى 3 { ع = 99 ت += ع }\nاطبع ت',
      "321\n999999")

# ---------- تطابق Java فعلي: ترجمة وتشغيل ----------
PARITY = '''
صنف صندوق { ثابت سعة = 5 دالة اقرا() { رجع نفسه.سعة } }
متغير عداد = 0
دالة زود() { عداد += 1 رجع عداد }
دالة فحص_موجة3() {
    عداد = 0
    ثابت حد = 10
    متغير س = ""
    كرر ع من 1 الى 1000 { س = س + "سهل" }
    متغير ت = "أ"
    متغير ع = 0
    طالما ع < 3 { ت += ع ع += 1 }
    متغير صفر = 5
    طالما غلط { صفر += "س" }
    متغير نازل = ""
    كرر ع من 3 الى 1 { نازل += ع }
    متغير ثابت_لفة = ""
    كرر ع من 1 الى 3 { ع = 99 ثابت_لفة += ع }
    متغير مظلل = 1
    لو صح { متغير مظلل = 2 مظلل += 3 }
    متغير مكمل = ""
    كرر ع من 1 الى 5 { لو ع == 3 { كمل } مكمل += ع }
    متغير مقطوع = ""
    كرر ع من 1 الى 5 { لو ع == 3 { اقطع } مقطوع += ع }
    متغير بعد_خطأ = ""
    حاول {
        كرر ع من 1 الى 5 { بعد_خطأ += ع لو ع == 2 { ارمي "قف" } }
    } امسك خطأ { }
    متغير ذري = "أ"
    حاول {
        كرر ع من 1 الى 3 { ذري = ذري + "ب" + (1 / 0) }
    } امسك خطأ { }
    متغير ق = [["أ", 2], ["ب", 1], ["ج", 2]]
    متغير مفتاح = دالة(عنصر) { رجع عنصر[1] }
    متغير مرتب = ق.مرتبة(مفتاح، صح)
    متغير شريحة = [0, 1, 2, 3, 4][::-2]
    متغير حرف = "أ𐍈ب"[1:2]
    متغير شرطي = غلط ؟ "أ" : "ب"
    متغير قوة = 2 ** 3 ** 2
    متغير صندوق_جديد = صندوق()
    رجع نص(طول(س)) + "|" + ت + "|" + نص(صفر) + "|" + نازل + "|" +
        ثابت_لفة + "|" + نص(مظلل) + "|" + مكمل + "|" +
        مقطوع + "|" + بعد_خطأ + "|" + ذري + "|" + نص(مرتب) + "|" +
        نص(شريحة) + "|" + حرف + "|" + شرطي + "|" + نص(قوة) + "|" +
        نص(حد) + "|" + نص(صندوق_جديد.اقرا()) + "|" +
        نص(صح ? "ثابت" : زود()) + "|" + نص(عداد)
}
'''
EXPECTED_PARITY = (
    "3000|أ012|5|321|999999|1|1245|12|12|أ|"
    "[[أ، 2]، [ج، 2]، [ب، 1]]|[4، 2، 0]|𐍈|ب|512|10|5|ثابت|0")
check("تطابق: نتيجة المفسر للبرنامج الشامل",
      PARITY + "\nاطبع فحص_موجة3()", EXPECTED_PARITY)

root = os.path.join(os.path.dirname(__file__), "..")
javac = os.path.join(root, ".toolchain", "jdk", "bin", "javac")
java_bin = os.path.join(root, ".toolchain", "jdk", "bin", "java")
android_jar = os.path.join(
    root, ".toolchain", "android-sdk", "platforms", "android-34",
    "android.jar")
if os.path.exists(javac) and os.path.exists(java_bin) \
        and os.path.exists(android_jar):
    try:
        java_src, _app, _perms = transpile(PARITY)
        assert "StringBuilder __sb" in java_src
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة3",
                      java_src)
        assert m, "دالة الفحص المولدة مش موجودة"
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
    System.out.println(m.invoke(inst));
  }
}
"""
        runtime = []
        for dirpath, _dirs, files in os.walk(os.path.join(root, "runtime")):
            runtime += [os.path.join(dirpath, f) for f in files
                        if f.endswith(".java")]
        with tempfile.TemporaryDirectory() as tmp:
            pkg = os.path.join(tmp, "com", "mostafa", "sahlapp")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "MainActivity.java"), "w",
                      encoding="utf-8") as fh:
                fh.write(java_src)
            with open(os.path.join(tmp, "Harness.java"), "w",
                      encoding="utf-8") as fh:
                fh.write(harness)
            classes = os.path.join(tmp, "classes")
            os.makedirs(classes)
            proc = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android_jar,
                 "-d", classes] + runtime
                + [os.path.join(pkg, "MainActivity.java"),
                   os.path.join(tmp, "Harness.java")],
                capture_output=True, text=True, timeout=600)
            assert proc.returncode == 0, "javac فشل:\n" + proc.stderr[:3000]
            proc = subprocess.run(
                [java_bin, "-cp", classes + os.pathsep + android_jar,
                 "Harness", m.group(1)],
                capture_output=True, text=True, timeout=120)
            assert proc.returncode == 0, \
                "تشغيل Java فشل:\n" + proc.stderr[:2000]
            got = proc.stdout.strip()
            assert got == EXPECTED_PARITY, \
                f"Java {got!r} != متوقع {EXPECTED_PARITY!r}"
        passed += 1
        print("  ✓ تطابق Java فعلي: ترجمة وتشغيل البرنامج الشامل")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
