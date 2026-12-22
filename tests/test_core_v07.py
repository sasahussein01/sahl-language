#!/usr/bin/env python3
# اختبارات نواة سهل 0.7 — وراثة/واجهات/مجرد/عام/تعداد/بيانات/فراغ/اسم_نوع/طابق/غير_متزامن
# شغلها: python3 tests/test_core_v07.py
import glob
import io
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.lexer import tokenize
from sahl_lang.parser import Parser
from sahl_lang.semantic import analyze
from transpiler import transpile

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


def check_error(name, code):
    global passed, failed
    try:
        run(code)
        failed += 1
        print(f"  ✗ {name}: كان لازم يطلع خطأ")
    except SahlError:
        passed += 1
        print(f"  ✓ {name}")


def check_semantic_error(name, code):
    global passed, failed
    errors = analyze(Parser(tokenize(code)).parse())
    if errors:
        passed += 1
        print(f"  ✓ {name}")
    else:
        failed += 1
        print(f"  ✗ {name}: الفحص الدلالي كان لازم يرفض")


def check_java(name, code, needles):
    global passed, failed
    try:
        java, _app, _perms = transpile(code)
        for needle in needles:
            assert needle in java, f"مش موجود في Java: {needle}"
        passed += 1
        print(f"  ✓ {name}")
        return java
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")
        return ""


ANIMAL = '''
واجهة صوتي {
  متغير تحية = "أهلا"
  دالة صوت(): نص
  دالة تحية_كاملة() { رجع صوتي.تحية + "!" }
}
مجرد صنف حيوان ينفذ صوتي {
  متغير الاسم: نص
  دالة انشئ(ن: نص) { نفسه.الاسم = ن }
  مجرد دالة صوت()
  دالة عرف() { رجع "أنا " + نفسه.الاسم + " وبقول " + نفسه.صوت() }
}
صنف كلب يرث حيوان {
  دالة انشئ(ن) { الأب(ن) }
  دالة صوت() { رجع "هوهو" }
  دالة عرف() { رجع الأب.عرف() + "!" }
}
'''

# ---- وراثة وواجهات ومجرد ----
check("وراثة + تجاوز + الأب.دالة", ANIMAL + 'متغير ك = كلب("ريكس")\nاطبع ك.عرف()',
      "أنا ريكس وبقول هوهو!")
check("ثابت واجهة + دالة افتراضية", ANIMAL + 'اطبع كلب("ب").تحية_كاملة()', "أهلا!")
check("من_نوع وراثة وواجهة",
      ANIMAL + 'متغير ك = كلب("ر")\nاطبع من_نوع(ك، "حيوان")، من_نوع(ك، "صوتي")، نوع(ك)',
      "صح صح كلب")
check("تمرير بناء الأب من غير انشئ ابن", '''
صنف أب { متغير س دالة انشئ(ق) { نفسه.س = ق } }
صنف ابن يرث أب { دالة ضعف() { رجع نفسه.س * 2 } }
اطبع ابن(21).ضعف()''', "42")
check("حقل موروث وتجاوز افتراضي", '''
صنف أب { متغير لون = "أبيض" }
صنف ابن يرث أب { متغير لون = "أسود" }
اطبع أب().لون، ابن().لون''', "أبيض أسود")
check_error("بناء صنف مجرد ممنوع", ANIMAL + 'متغير ح = حيوان("س")')
check_error("بناء واجهة ممنوع", ANIMAL + 'متغير ص = صوتي()')
check_error("ناقص تنفيذ واجهة", '''
واجهة صوتي { دالة صوت() }
صنف حجر ينفذ صوتي { }''')
check_error("ناقص تنفيذ مجرد", '''
مجرد صنف شكل { مجرد دالة مساحة() }
صنف مربع يرث شكل { }''')
check_error("انشئ ابن من غير الأب(...)", '''
صنف أب { دالة انشئ(ق) { } }
صنف ابن يرث أب { دالة انشئ() { } }
متغير س = ابن()''')
check_error("وراثة من واجهة ممنوعة", '''
واجهة صوتي { دالة صوت() }
صنف كلب يرث صوتي { دالة صوت() { رجع "ه" } }''')

# ---- عام (generics) ----
BOX = '''
صنف صندوق<نوع> {
  متغير قيمة: نوع
  دالة انشئ(ق: نوع) { نفسه.قيمة = ق }
  دالة جيب(): نوع { رجع نفسه.قيمة }
  دالة عين(ق: نوع) { نفسه.قيمة = ق }
}
'''
check("صندوق<رقم> صريح", BOX + "متغير ب = صندوق<رقم>(5)\nب.عين(7)\nاطبع ب.جيب()", "7")
check("استنتاج نوع الصندوق من القيمة", BOX + "متغير ب = صندوق(5)\nاطبع ب.جيب()", "5")
check_error("صندوق<رقم> بقيمة نص", BOX + 'متغير ب = صندوق<رقم>("نص")')
check_error("تعيين حقل عام بنوع غلط", BOX + 'متغير ب = صندوق<رقم>(5)\nب.عين("نص")')
check("دالة عامة صريحة ومستنتجة", '''
دالة هوية<نوع>(ق: نوع): نوع { رجع ق }
اطبع هوية<نص>("سلام")، هوية(42)''', "سلام 42")
check_error("دالة عامة بنوع غلط", '''
دالة هوية<نوع>(ق: نوع): نوع { رجع ق }
اطبع هوية<رقم>("نص")''')
check("تلميح صندوق<رقم>", BOX + "متغير ب: صندوق<رقم> = صندوق(3)\nاطبع ب.جيب()", "3")
check_error("تلميح صندوق<نص> لقيمة رقم",
            BOX + "متغير ب: صندوق<نص> = صندوق<رقم>(3)")

# ---- تعداد ----
ENUM = '''
تعداد لون {
  احمر، اخضر = 5، ازرق
  دالة وصف() { رجع "لون " + نفسه.الاسم }
}
'''
check("تعداد: قيمة وترتيب واسم",
      ENUM + "اطبع لون.احمر، لون.اخضر.القيمة، لون.ازرق.الترتيب",
      "لون.احمر 5 2")
check("تعداد: دالة عضو", ENUM + "اطبع لون.اخضر.وصف()", "لون اخضر")
check("تعداد: كل_القيم ومن_اسم",
      ENUM + 'اطبع طول(لون.كل_القيم())، لون.من_اسم("ازرق")', "3 لون.ازرق")
check("تعداد: مساواة بالهوية",
      ENUM + "اطبع لون.احمر == لون.احمر، لون.احمر == لون.اخضر", "صح غلط")
check_error("عضو تعداد ثابت", ENUM + "لون.احمر.القيمة = 9")
check_error("بناء تعداد ممنوع", ENUM + "متغير ل = لون()")

# ---- صنف بيانات ----
DATA = '''
صنف_بيانات نقطة(س: رقم، ص: رقم = 0) {
  دالة مجموع() { رجع نفسه.س + نفسه.ص }
}
'''
check("بيانات: افتراضي ومساواة ونص",
      DATA + "متغير ن = نقطة(1)\nاطبع ن، ن == نقطة(1، 0)، ن.مجموع()",
      "نقطة(س: 1، ص: 0) صح 1")
check("بيانات: انسخ بتعديل",
      DATA + 'اطبع نقطة(1، 2).انسخ({"ص": 9})', "نقطة(س: 1، ص: 9)")
check_error("بيانات: نوع حقل غلط", DATA + 'متغير ن = نقطة("أ")')
check_error("بيانات: عدد قيم غلط", DATA + "متغير ن = نقطة()")

# ---- قابل للفراغ واسم_نوع وأنواع معاملات/رجوع ----
check("نص؟ يقبل فاضي ونص", 'متغير س: نص؟ = فاضي\nاطبع س\nس = "أ"\nاطبع س',
      "فاضي\nأ")
check_error("نص من غير ؟ يرفض فاضي", "متغير س: نص = فاضي")
check_error("تعيين بعد تعريف بنوع غلط", 'متغير س: رقم = 5\nس = "نص"')
check("اسم_نوع قابل للفراغ", "اسم_نوع اسم_اختياري = نص؟\nمتغير س: اسم_اختياري = فاضي\nاطبع س",
      "فاضي")
check("اسم_نوع صنف", ANIMAL + 'اسم_نوع حيوان_اليف = كلب\nمتغير ك: حيوان_اليف = كلب("ر")\nاطبع ك.الاسم',
      "ر")
check("أنواع معاملات ورجوع", '''
دالة جمع(أ: رقم، ب: رقم): رقم { رجع أ + ب }
اطبع جمع(2، 3)''', "5")
check_error("معامل بنوع غلط", '''
دالة جمع(أ: رقم): رقم { رجع أ }
اطبع جمع("نص")''')
check_error("رجوع بنوع غلط", '''
دالة غلط(): رقم { رجع "نص" }
اطبع غلط()''')
check("قائمة<رقم>", "متغير ق: قائمة<رقم> = [1، 2، 3]\nاطبع ق", "[1، 2، 3]")
check_error("قائمة<رقم> فيها نص", 'متغير ق: قائمة<رقم> = [1، "أ"]')

# ---- طابق ----
check("طابق تعداد", ENUM + '''
طابق لون.اخضر {
  حالة لون.احمر { اطبع "أحمر" }
  حالة لون.اخضر { اطبع "أخضر" }
  حالة _ { اطبع "غير" }
}''', "أخضر")
check("طابق حرفي و أو وشامل", '''
دالة وصف(ن) {
  طابق ن {
    حالة 1 أو 2 { رجع "صغير" }
    حالة "أ" { رجع "حرف" }
    حالة _ { رجع "غير" }
  }
}
اطبع وصف(2)، وصف("أ")، وصف(9)''', "صغير حرف غير")
check("طابق ربط وحارس", '''
طابق 7 {
  حالة رقم ن لو ن > 5 { اطبع "كبير " + ن }
  حالة _ { اطبع "صغير" }
}''', "كبير 7")
check("طابق نوع صنف", ANIMAL + '''
طابق كلب("ريكس") {
  حالة كلب ك { اطبع ك.الاسم }
  حالة _ { اطبع "مش كلب" }
}''', "ريكس")
check("طابق قائمة", '''
طابق [1، "أ"] {
  حالة [1، نص ت] { اطبع ت }
  حالة _ { اطبع "لا" }
}''', "أ")
check("طابق من غير مطابقة يعدي", "طابق 5 { حالة 1 { اطبع 1 } }\nاطبع \"تمام\"", "تمام")

# ---- غير متزامن ----
check("غير_متزامن + انتظر", '''
غير_متزامن دالة احسب(ن: رقم): رقم { رجع ن * 2 }
اطبع انتظر احسب(21)''', "42")
check("غير متزامن طريقة ولامبدا", '''
صنف خدمة { غير_متزامن دالة جيب() { رجع "بيانات" } }
متغير ض = غير_متزامن دالة(ن) { رجع ن + 1 }
اطبع انتظر خدمة().جيب()، انتظر ض(1)''', "بيانات 2")
check("انتظر قيمة عادية", "اطبع انتظر 5", "5")
check("خطأ غير متزامن يوصل لـ انتظر ويمسك", '''
غير_متزامن دالة تفشل() { ارمي "بووم" }
حاول { اطبع انتظر تفشل() } امسك خطأ { اطبع "مسكنا " + خطأ }''', "مسكنا بووم")

# ---- إنجليزي ----
check("English aliases", '''
interface Speaker { fun speak(): string }
abstract class Animal implements Speaker {
  let name: string
  fun init(n: string) { this.name = n }
  abstract fun speak()
}
class Dog extends Animal {
  fun init(n) { super(n) }
  fun speak() { return "woof " + this.name }
}
enum Color { red, green }
dataclass Point(x: number, y: number = 0)
typealias MaybeName = string?
async fun calc(n) { return n * 3 }
let d = Dog("rex")
print d.speak()
match Color.green { case Color.green { print "green" } case _ { print "other" } }
print Point(1, 2)
print await calc(14)'''.replace("fun init", "fun انشئ").replace("super(n)", "الأب(n)"),
      "woof rex\ngreen\nPoint(x: 1، y: 2)\n42")

# ---- فحص دلالي ----
check_semantic_error("دلالي: أب مش معرف", "صنف ابن يرث مجهول { }")
check_semantic_error("دلالي: نوع مش معروف", "متغير س: مجهول = 5")
check_semantic_error("دلالي: ناقص تنفيذ واجهة",
                     "واجهة ص { دالة صوت() }\nصنف ح ينفذ ص { }")
check_semantic_error("دلالي: انشئ من غير الأب",
                     "صنف أ { دالة انشئ(ق) { } }\nصنف ب يرث أ { دالة انشئ() { } }")
check_semantic_error("دلالي: حالة مش هتتوصل",
                     "طابق 1 { حالة _ { اطبع 1 } حالة 1 { اطبع 2 } }")
check_semantic_error("دلالي: عضو تعداد مش موجود",
                     ENUM + "طابق لون.احمر { حالة لون.اصفر { اطبع 1 } }")
check_semantic_error("دلالي: وسائط نوع غلط العدد",
                     BOX + "متغير ب = صندوق<رقم، نص>(5)")

# ---- توافق AST خلفي ----
try:
    old_class = Parser(tokenize("صنف أ { متغير س = 1 }")).parse()[0]
    old_fun = Parser(tokenize("دالة ف(س) { رجع س }")).parse()[0]
    assert old_class[:3] == ("class", "أ", old_class[2]) and len(old_class) == 4
    assert old_fun[:4] == ("fun", "ف", ["س"], old_fun[3]) and len(old_fun) == 5
    passed += 1
    print("  ✓ توافق AST خلفي (عقد قديمة زي ما هي)")
except Exception as e:
    failed += 1
    print(f"  ✗ توافق AST خلفي: {e}")

# ---- توليد Java ----
FULL = ANIMAL + BOX + ENUM + DATA + '''
اسم_نوع اسم_اختياري = نص؟
دالة هوية<نوع>(ق: نوع): نوع { رجع ق }
غير_متزامن دالة احسب(ن: رقم): رقم { رجع ن * 2 }
تطبيق "تجربة" {
  متغير ك: حيوان = كلب("ريكس")
  عنوان ك.عرف()
  متغير ب = صندوق<رقم>(5)
  ب.عين(7)
  عنوان نص(ب.جيب())
  عنوان هوية<نص>("سلام")
  متغير ل = لون.اخضر
  عنوان ل.وصف()
  متغير ن1 = نقطة(1، 2)
  عنوان نص(ن1.انسخ({"ص": 9}).مجموع())
  متغير س: اسم_اختياري = فاضي
  عنوان نص(انتظر احسب(21))
  طابق ل {
    حالة لون.اخضر { عنوان "أخضر" }
    حالة _ { عنوان "غير" }
  }
}
'''
java = check_java("توليد Java شامل", FULL, [
    "static interface Iface_", "abstract static class Cls_",
    "extends Cls_", "implements Iface_", "enum Enum_",
    "CompletableFuture.supplyAsync", "__sahlAwait", "__sahlCheckType",
    "__sahlBindType", "super(", "public abstract Object",
    "public boolean equals", "instanceof",
])

# ---- ترجمة Java الناتج بـ javac (لو الأدوات موجودة) ----
root = os.path.join(os.path.dirname(__file__), "..")
javac = os.path.join(root, ".toolchain", "jdk", "bin", "javac")
android_jar = os.path.join(root, ".toolchain", "android-sdk", "platforms",
                           "android-34", "android.jar")
if java and os.path.exists(javac) and os.path.exists(android_jar):
    try:
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "com", "mostafa", "sahlapp")
            os.makedirs(src_dir)
            with open(os.path.join(src_dir, "MainActivity.java"), "w",
                      encoding="utf-8") as f:
                f.write(java)
            runtime = glob.glob(os.path.join(root, "runtime", "**", "*.java"),
                                recursive=True)
            proc = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android_jar,
                 "-d", os.path.join(tmp, "classes")] + runtime +
                [os.path.join(src_dir, "MainActivity.java")],
                capture_output=True, text=True, timeout=300)
            assert proc.returncode == 0, proc.stderr[:2000]
        passed += 1
        print("  ✓ Java الناتج بيترجم بـ javac مع runtime + android.jar")
    except Exception as e:
        failed += 1
        print(f"  ✗ ترجمة Java بـ javac: {e}")
else:
    print("  - تخطي javac: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
