#!/usr/bin/env python3
# اختبارات لغة سهل — شغلها: python3 tests/test_sahl.py
import io, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError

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
        passed += 1; print(f"  ✓ {name}")
    except Exception as e:
        failed += 1; print(f"  ✗ {name}: {e}")

def check_error(name, code):
    global passed, failed
    try:
        run(code); failed += 1; print(f"  ✗ {name}: كان لازم يطلع خطأ")
    except SahlError:
        passed += 1; print(f"  ✓ {name}")

check("متغير وطباعة", 'متغير س = 5\nاطبع س', "5")
check("حساب وأولوية", 'اطبع 2 + 3 * 4', "14")
check("أقواس", 'اطبع (2 + 3) * 4', "20")
check("نص + رقم", 'اطبع "النتيجة: " + نص(7)', "النتيجة: 7")
check("لو/ولا", 'لو 10 > 5 { اطبع "كبير" } ولا { اطبع "صغير" }', "كبير")
check("ولا لو", 'متغير س = 3\nلو س == 1 { اطبع "واحد" } ولا لو س == 3 { اطبع "تلاتة" } ولا { اطبع "غير" }', "تلاتة")
check("كرر من الى", 'متغير مجموع = 0\nكرر i من 1 الى 5 { مجموع += i }\nاطبع مجموع', "15")
check("كرر خطوة", 'كرر i من 0 الى 10 خطوة 5 { اطبع i }', "0\n5\n10")
check("كرر في قائمة", 'كرر عنصر في ["أ", "ب"] { اطبع عنصر }', "أ\nب")
check("طالما", 'متغير i = 0\nطالما i < 3 { i += 1 }\nاطبع i', "3")
check("دالة", 'دالة جمع(أ، ب) { رجع أ + ب }\nاطبع جمع(3، 4)', "7")
check("تكرار ذاتي", 'دالة عاملي(ن) { لو ن <= 1 { رجع 1 } رجع ن * عاملي(ن - 1) }\nاطبع عاملي(5)', "120")
check("قائمة وفهرس", 'متغير ق = [10, 20, 30]\nاطبع ق[1]', "20")
check("ضيف وطول", 'متغير ق = [1]\nضيف(ق، 2)\nاطبع طول(ق)', "2")
check("قاموس", 'متغير شخص = {"الاسم": "مصطفى", "العمر": 19}\nاطبع شخص["الاسم"]', "مصطفى")
check("منطق و/او/مش", 'اطبع صح و غلط\nاطبع صح او غلط\nاطبع مش غلط', "غلط\nصح\nصح")
check("مقارنة", 'اطبع 5 >= 5\nاطبع 5 != 5', "صح\nغلط")
check("اقطع وكمل", 'كرر i من 1 الى 10 { لو i == 2 { كمل } لو i == 4 { اقطع } اطبع i }', "1\n3")
check("تعيين عنصر", 'متغير ق = [1, 2]\nق[0] = 99\nاطبع ق[0]', "99")
check("English aliases", 'let x = 6\nif x > 5 { print "big" } else { print "small" }', "big")
check("تعليق", '# تعليق\nاطبع "تمام" # تعليق تاني', "تمام")
check("قسمة عشرية", 'اطبع 7 / 2', "3.5")
check("باقي قسمة", 'اطبع 7 % 3', "1")
check_error("متغير مش معرف", 'اطبع مش_موجود')
check_error("قسمة على صفر", 'اطبع 1 / 0')
check_error("خطأ صياغة", 'لو { اطبع 1 }')

check("واجهة تطبيق", 'تطبيق "تجربة" { عنوان "أهلا" زر "اضغط" ايقونة "add" { اطبع "اتضغط" } }', "أهلا\n[زر: اضغط]")
check("صنف وطرق", 'صنف محفظة { متغير الرصيد = 0 دالة انشئ(بداية) { نفسه.الرصيد = بداية } دالة ضيف(م) { نفسه.الرصيد += م رجع نفسه.الرصيد } }\nمتغير م = محفظة(100)\nاطبع م.ضيف(50)\nاطبع م.الرصيد', "150\n150")
check("حاول/امسك/اخيرا", 'حاول { ارمي "غلطة" } امسك خطأ { اطبع "مسكنا " + خطأ } اخيرا { اطبع "خلصنا" }', "مسكنا غلطة\nخلصنا")
check("حاول مع خطأ حقيقي", 'حاول { اطبع 1 / 0 } امسك خطأ { اطبع "اتمسك" }', "اتمسك")
check("استورد رياضيات", 'استورد رياضيات\nاطبع جذر(16)\nاطبع اكبر(3، 9، 4)\nاطبع قوة(2، 10)', "4\n9\n1024")
check("استورد نصوص", 'استورد نصوص\nاطبع كبير("sahl")\nاطبع وصل(["أ"، "ب"]، "-")\nاطبع يحتوي("مصروفاتي"، "مصروف")', "SAHL\nأ-ب\nصح")
check("استورد قوائم", 'استورد قوائم\nاطبع مجموع([1، 2، 3])\nاطبع رتب([3، 1، 2])\nاطبع متوسط([10، 20])', "6\n[1، 2، 3]\n15")
check("دالة مجهولة", 'متغير ضعف = دالة(س) { رجع س * 2 }\nاطبع ضعف(21)', "42")
check("تلميح نوع صح", 'متغير س: رقم = 5\nاطبع س', "5")
check_error("تلميح نوع غلط", 'متغير س: رقم = "نص"')
check_error("استورد مكتبة مش موجودة", 'استورد سحر')

# transpiler checks
from transpiler import transpile
java, name, perms = transpile(open("examples/pro_app.sahl", encoding="utf-8").read())
assert name == "سهل برو", name
assert "android.permission.VIBRATE" in perms
assert "SahlUI.button" in java and "SahlRT.vibrate" in java and "SahlUI.lottie" in java
passed += 1; print("  ✓ محول أندرويد (transpiler)")

java2, name2, _ = transpile(open("examples/expenses.sahl", encoding="utf-8").read())
assert name2 == "مصروفاتي", name2
assert "SahlUI.progress" in java2 and "SahlUI.toggle" in java2
assert "try {" in java2 and "catch (RuntimeException" in java2
assert "SahlRT.min" in java2 and "SahlRT.checkType" in java2
passed += 1; print("  ✓ محول: مصروفاتي (تقدم/مفتاح/حاول)")

java3, _, _ = transpile(
    'صنف محفظة { متغير الرصيد = 0 دالة انشئ(ب) { نفسه.الرصيد = ب } '
    'دالة ضيف(م) { نفسه.الرصيد += م رجع نفسه.الرصيد } }\n'
    'تطبيق "تجربة" { متغير م = محفظة(100) عنوان نص(م.ضيف(50)) }')
assert "static class Cls_" in java3 and "this." in java3
passed += 1; print("  ✓ محول: أصناف")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
