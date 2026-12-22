#!/usr/bin/env python3
# اختبارات سهل 1.0 wave2 — تزامن منظم (نطاق_متزامن/اطلق/الغاء/قناة/مهمة)،
# تدفق (ابث/اجمع)، وضع صارم (#صارم / وضع_صارم في sahl.json)، جودة أخطاء
# (عمود + قصدك؟ + مكدس نداء + تعليقات سطر في Java)، وتباين منتج/مستهلك.
# شغلها: python3 tests/test_concurrency_v10.py
import glob
import io
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.lexer import tokenize
from sahl_lang.parser import Parser
from sahl_lang.project import check_target, load_config
from sahl_lang.semantic import analyze, analyze_warnings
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


def check_error(name, code, needle=None):
    global passed, failed
    try:
        run(code)
        failed += 1
        print(f"  ✗ {name}: كان لازم يطلع خطأ")
    except SahlError as e:
        if needle and needle not in str(e):
            failed += 1
            print(f"  ✗ {name}: الخطأ {e!r} مش فيه {needle!r}")
        else:
            passed += 1
            print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: خطأ غير متوقع {type(e).__name__}: {e}")


def semantic_errors(code, **kw):
    return analyze(Parser(tokenize(code)).parse(), **kw)


def check_semantic(name, code, should_error=True, needle=None, **kw):
    global passed, failed
    errors = semantic_errors(code, **kw)
    if should_error and errors and (needle is None or
                                    any(needle in str(e) for e in errors)):
        passed += 1
        print(f"  ✓ {name}")
    elif not should_error and not errors:
        passed += 1
        print(f"  ✓ {name}")
    else:
        failed += 1
        print(f"  ✗ {name}: {[str(e) for e in errors]}")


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


# ---- نطاق_متزامن + اطلق: بيستنى كل الأولاد ----
check("نطاق بيستنى أولاده قبل ما يكمل", '''
نطاق_متزامن {
  اطلق دالة() { نام(40) اطبع "بطيء" }
  اطلق دالة() { اطبع "سريع" }
}
اطبع "خلص النطاق"''', "سريع\nبطيء\nخلص النطاق")

check("اطلق كتلة ونداء ودالة بالاسم", '''
دالة شغل() { اطبع "شغل" }
نطاق_متزامن {
  اطلق { اطبع "كتلة" }
  اطلق شغل()
  اطلق شغل
}''', "كتلة\nشغل\nشغل")

check("رجع جوه نطاق بيستنى الأولاد وبعدين يرجع", '''
دالة احسب() {
  نطاق_متزامن {
    اطلق دالة() { نام(20) اطبع "ولد" }
    رجع 5
  }
  رجع 9
}
اطبع احسب()''', "ولد\n5")

check("نطاق كتعبير بيرجع قيمة", '''
متغير ن = نطاق_متزامن {
  اطلق دالة() { نام(10) }
  رجع 3
}
اطبع ن''', "3")

check("خطأ ولد يلغي إخواته ويطلع من النطاق", '''
حاول {
  نطاق_متزامن {
    اطلق دالة() { نام(500) اطبع "بطيء" }
    اطلق دالة() { نام(10) ارمي "بووم" }
  }
} امسك خطأ { اطبع "مسكنا " + خطأ }
اطبع "بعد"''', "مسكنا بووم\nبعد")

check_semantic("دلالي: اطلق قيمة ثابتة غلط", "اطلق 5", needle="اطلق")
check_semantic("دلالي: الغاء من غير هدف بره نطاق", "الغاء", needle="نطاق_متزامن")
check_error("الغاء النطاق من جواه يلغي أولاده", '''
نطاق_متزامن {
  اطلق دالة() { نام(500) اطبع "مش هيطبع" }
  الغاء
}
اطبع "مش هيوصل"''', "اتلغى")

# ---- مهمة: مقبض انتظر/الغ ----
check("مهمة من اطلق: انتظر ومنتهية", '''
متغير م: مهمة = اطلق دالة() { نام(20) رجع 42 }
اطبع م.انتظر()، م.منتهية، م.ملغاة''', "42 صح غلط")

check("الغاء كاسم متغير قديم لسه شغال", '''
متغير الغاء = 5
الغاء = الغاء + 1
اطبع الغاء''', "6")

check("مهمة() مدمجة وانتظر ككلمة", '''
متغير م = مهمة(دالة(س) { رجع س * 2 }، 21)
اطبع انتظر م''', "42")

check("الغاء مهمة: اخيرا تنضف وانتظر يبلغ", '''
متغير م = اطلق دالة() {
  حاول { طالما صح { نام(5) } } اخيرا { اطبع "تنضيف" }
}
نام(30)
الغاء م
حاول { اطبع م.انتظر() } امسك خطأ { اطبع "اتلغت" }
اطبع م.ملغاة''', "تنضيف\nاتلغت\nصح")

check("م.الغ() وانتظر_مهمة والغاء_مهمة", '''
متغير م = مهمة(دالة() { طالما صح { نام(5) } })
نام(20)
اطبع الغاء_مهمة(م)
حاول { اطبع انتظر_مهمة(م) } امسك خطأ { اطبع "تمام" }''', "صح\nتمام")

check("غير_متزامن قابل للإلغاء بمقبضه", '''
غير_متزامن دالة بطيئة() { نام(500) رجع 1 }
متغير م = بطيئة()
نام(20)
م.الغ()
حاول { اطبع انتظر م } امسك خطأ { اطبع "اتلغت" }''', "اتلغت")

check_error("مهمة من غير دالة", "متغير م = مهمة()", "مهمة")
check_semantic("دلالي: مهمة من غير دالة", "متغير م = مهمة()", needle="مهمة")
check_error("الغاء قيمة مش مهمة", "الغاء 5", "الغاء")
check_error("عضو مهمة مجهول مع اقتراح", '''
متغير م = اطلق دالة() { رجع 1 }
اطبع م.انتظار()''', "قصدك «انتظر»")

# ---- قناة ----
check("قناة: منتج ومستهلك في نطاق", '''
متغير ق: قناة = قناة()
نطاق_متزامن {
  اطلق دالة() { ق.ابعت(1) ق.ابعت(2) ق.اقفل() }
  كرر س في ق { اطبع س }
}
اطبع ق.مقفولة''', "1\n2\nصح")

check("قناة بسعة: حاول_ابعت على الممتلئة", '''
متغير ق = قناة(سعة = 1)
اطبع ق.ابعت("أ")، ق.حاول_ابعت("ب")، ق.طول
اطبع ق.استقبل()، ق.حاول_ابعت("ب")، ق.استقبل()
ق.اقفل()
اطبع ق.استقبل()''', "أ غلط 1\nأ صح ب\nفاضي")

check_error("ابعت على قناة مقفولة", '''
متغير ق = قناة()
ق.اقفل()
ق.ابعت(1)''', "مقفولة")
check_error("سعة قناة سالبة وقت التشغيل", "متغير ق = قناة(-1)", "سعة")
check_semantic("دلالي: سعة قناة سالبة", "متغير ق = قناة(-1)", needle="سعة")
check_semantic("دلالي: سعة قناة نص", 'متغير ق = قناة("كبيرة")', needle="سعة")

# ---- تدفق: ابث/اجمع ----
check("تدفق: باث.ابث وابث واجمع", '''
متغير ف: تدفق = تدفق(دالة(باث) { باث.ابث(1) ابث(2) ابث(3) })
متغير مجموع = 0
ف.اجمع(دالة(س) { مجموع += س })
اطبع مجموع''', "6")

check("تدفق: حول وصفي واجمع_قائمة وكرر في", '''
متغير ف = تدفق_من([1، 2، 3، 4])
اطبع ف.حول(دالة(س) { رجع س * 10 }).صفي(دالة(س) { رجع س > 20 }).اجمع_قائمة()
كرر س في تدفق_من(7، 8) { اطبع س }''', "[30، 40]\n7\n8")

check("تدفق بارد: المنتج يشتغل مع كل جمع", '''
متغير مرات = 0
متغير ف = تدفق(دالة(باث) { مرات += 1 باث.ابث(مرات) })
اطبع ف.اجمع_قائمة()، ف.اجمع_قائمة()''', "[1] [2]")

check_error("ابث بره تدفق", "ابث(1)", "تدفق")
check_semantic("دلالي: تدفق برقم", "متغير ف = تدفق(5)", needle="تدفق")
check_error("اجمع على تدفق بدالة بتفشل", '''
متغير ف = تدفق_من([1])
ف.اجمع(دالة(س) { ارمي "فشل جمع" })''', "فشل جمع")

# ---- وضع صارم ----
check_semantic("صارم: متغير من غير نوع خطأ", "#صارم\nمتغير س = 5",
               needle="الوضع الصارم")
check_semantic("من غير صارم: متغير من غير نوع عادي", "متغير س = 5",
               should_error=False)
check_semantic("صارم: معامل من غير نوع خطأ",
               "#صارم\nدالة ف(أ: رقم، ب) { رجع أ }", needle="المعامل «ب»")
check_semantic("صارم: معامل لامبدا من غير نوع",
               "#صارم\nمتغير ف: دالة = دالة(س) { رجع س }", needle="مجهولة")
check_semantic("صارم: تعيين فاضي لغير قابل للفراغ",
               '#صارم\nمتغير س: نص = "أ"\nس = فاضي', needle="مش قابل للفراغ")
check_semantic("صارم: تعيين قابل للفراغ لغير قابل",
               '#صارم\nمتغير س: نص = "أ"\nمتغير ع: نص؟ = فاضي\nس = ع',
               needle="ممكن يبقى فاضي")
check_semantic("صارم: رجوع فاضي من نوع غير قابل",
               "#صارم\nدالة ف(): نص { رجع فاضي }", needle="قيمة الرجوع")
check_semantic("صارم: كود مكتوب الأنواع سليم", '''
#صارم
متغير س: رقم = 5
متغير ع: نص؟ = فاضي
دالة ضاعف(ن: رقم): رقم { رجع ن * 2 }
اطبع ضاعف(س)''', should_error=False)
check("صارم: كود سليم بيشتغل", '''
#صارم
متغير س: رقم = 21
دالة ضاعف(ن: رقم): رقم { رجع ن * 2 }
اطبع ضاعف(س)''', "42")
check_error("صارم: المفسر يرفض قبل التشغيل", "#صارم\nمتغير س = 5\nاطبع س",
            "الوضع الصارم")
check_semantic("صارم من analyze(strict=True)",
               "متغير س = 5", needle="الوضع الصارم", strict=True)

try:
    warnings = analyze_warnings(Parser(tokenize("متغير س = 5")).parse())
    assert warnings and "الوضع الصارم" in str(warnings[0])
    passed += 1
    print("  ✓ تحذيرات الصارم متاحة من غير ما تبقى أخطاء")
except Exception as e:
    failed += 1
    print(f"  ✗ تحذيرات الصارم: {e}")

# وضع_صارم في sahl.json
try:
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "src"))
        with open(os.path.join(tmp, "sahl.json"), "w", encoding="utf-8") as f:
            json.dump({"name": "صارم", "package": "com.mostafa.strict",
                       "entry": "src/main.sahl", "وضع_صارم": True}, f,
                      ensure_ascii=False)
        with open(os.path.join(tmp, "src", "main.sahl"), "w",
                  encoding="utf-8") as f:
            f.write('تطبيق "صارم" { متغير س = 5 عنوان "أ" }')
        assert load_config(tmp).strict_mode is True
        _target, _program, errors = check_target(tmp)
        assert any("الوضع الصارم" in str(e) for e in errors), errors
    passed += 1
    print("  ✓ وضع_صارم في sahl.json بيتفعل في الفحص")
except Exception as e:
    failed += 1
    print(f"  ✗ وضع_صارم في sahl.json: {e}")

try:
    transpile("#صارم\nتطبيق \"س\" { متغير س = 5 عنوان \"أ\" }")
    failed += 1
    print("  ✗ صارم في المحول: كان لازم يرفض")
except SahlError as e:
    if "الوضع الصارم" in str(e):
        passed += 1
        print("  ✓ صارم في المحول يرفض الكود غير المكتوب الأنواع")
    else:
        failed += 1
        print(f"  ✗ صارم في المحول: {e}")

# ---- جودة الأخطاء: عمود + قصدك؟ + مكدس ----
check_error("خطأ محلل لفظي فيه عمود", "متغير س = 5 $", "عمود")
check_error("خطأ محلل نحوي فيه سطر وعمود", "متغير س = ", "سطر 1، عمود")
check_error("نص مش مقفول فيه عمود", 'اطبع "أهلا', "عمود")
check_error("قصدك؟ لمتغير قريب", '''
متغير العداد = 1
اطبع العدادد''', "قصدك «العداد»")
check_error("قصدك؟ لدالة قريبة", '''
دالة احسب_المجموع() { رجع 1 }
اطبع احسب_المجموعع()''', "قصدك «احسب_المجموع»")
check_error("قصدك؟ لعضو صنف", '''
صنف شخص { متغير الاسم = "أ" }
متغير ش = شخص()
اطبع ش.الاسمم''', "قصدك «الاسم»")
check_semantic("قصدك؟ لنوع مجهول قريب", "متغير س: نصص = 5", needle="قصدك «نص»")
check_error("مكدس نداء عربي بأسماء الدوال وأسطرها", '''
دالة داخلية() { رجع مجهول_تماما }
دالة خارجية() { رجع داخلية() }
اطبع خارجية()''', "مكدس النداء:\n    في دالة «خارجية» (سطر 4)\n"
            "    في دالة «داخلية» (سطر 3)")

try:
    transpile('تطبيق "س" { عنوان نص(احسب_المجموعع()) } '
              'دالة احسب_المجموع() { رجع 1 }')
    failed += 1
    print("  ✗ قصدك؟ في المحول: كان لازم يرفض")
except SahlError as e:
    if "قصدك «احسب_المجموع»" in str(e):
        passed += 1
        print("  ✓ قصدك؟ في المحول لدالة مجهولة قريبة")
    else:
        failed += 1
        print(f"  ✗ قصدك؟ في المحول: {e}")

# ---- تباين منتج/مستهلك ----
VARIANCE = '''
صنف حيوان { }
صنف كلب يرث حيوان { }
صنف مصدر<منتج نوع> { دالة جيب(): نوع { رجع فاضي } }
صنف مستقبل<مستهلك نوع> { دالة حط(ق: نوع) { } }
صنف صندوق<نوع> { متغير قيمة: نوع }
'''
check_semantic("تباين: منتج يقبل ابن ومستهلك يقبل أب", VARIANCE + '''
متغير أ: مصدر<حيوان> = مصدر<كلب>()
متغير ب: مستقبل<كلب> = مستقبل<حيوان>()''', should_error=False)
check_semantic("تباين: منتج مايقبلش أب", VARIANCE +
               "متغير أ: مصدر<كلب> = مصدر<حيوان>()", needle="تباين غلط")
check_semantic("تباين: مستهلك مايقبلش ابن", VARIANCE +
               "متغير ب: مستقبل<حيوان> = مستقبل<كلب>()", needle="تباين غلط")
check_semantic("تباين: ثابت لازم نفس النوع", VARIANCE +
               "متغير ص: صندوق<حيوان> = صندوق<كلب>()", needle="تباين غلط")
check_semantic("تباين: منتج في موضع معامل غلط",
               "صنف مصدر<منتج نوع> { دالة حط(ق: نوع) { } }",
               needle="منتج (out)")
check_semantic("تباين: مستهلك في موضع رجوع غلط",
               "صنف مستقبل<مستهلك نوع> { دالة جيب(): نوع { رجع فاضي } }",
               needle="مستهلك (in)")
check_semantic("تباين: منتج في حقل متغير غلط",
               "صنف مصدر<منتج نوع> { متغير قيمة: نوع }", needle="تباين غلط")
check_semantic("تباين: out/in بالإنجليزي",
               "صنف مصدر<out نوع> { دالة جيب(): نوع { رجع فاضي } }\n"
               "صنف مستقبل<in نوع> { دالة حط(ق: نوع) { } }",
               should_error=False)
check("تباين وقت التشغيل: منتج يقبل ابن", VARIANCE + '''
متغير أ: مصدر<حيوان> = مصدر<كلب>()
اطبع "تمام"''', "تمام")
check_error("تباين وقت التشغيل: منتج يرفض أب", VARIANCE + '''
متغير مصدر_حيوان = مصدر<حيوان>()
متغير أ: مصدر<كلب> = مصدر_حيوان''', "النوع غلط")

# ---- مولد Java: تزامن + تعليقات سطر + تباين ----
JAVA_CODE = '''
صنف حيوان { }
صنف كلب يرث حيوان { }
صنف مصدر<منتج نوع> { دالة جيب(): نوع { رجع فاضي } }
تطبيق "تزامن" {
  متغير ق: قناة = قناة(سعة = 1)
  متغير ف: تدفق = تدفق(دالة(باث) { باث.ابث(1) ابث(2) })
  متغير أ: مصدر<حيوان> = مصدر<كلب>()
  نطاق_متزامن {
    اطلق دالة() { ق.ابعت(7) }
    اطلق { نام(10) اطبع "ب" }
    اطبع ق.استقبل()
  }
  متغير م: مهمة = اطلق دالة() { رجع 42 }
  اطبع م.انتظر()
  اطبع ف.حول(دالة(س) { رجع س * 10 }).اجمع_قائمة()
  كرر س في ف { اطبع س }
  متغير ن = نطاق_متزامن { اطلق دالة() { نام(5) } رجع 3 }
  اطبع ن
  دالة شغل() { نطاق_متزامن { اطلق دالة() { نام(5) } رجع 9 } رجع 0 }
  اطبع شغل()
}
'''
java = check_java("Java: تزامن منظم كامل", JAVA_CODE, [
    "__SahlTask", "__SahlScope", "__SahlChannel", "__SahlFlow",
    "__sahlLaunch", "__sahlScopeAwait", "__sahlCancel", "__sahlSleep",
    "__sahlMemberCall", "__sahlFlowList", "__sahlCheckVariance",
    "// سطر 7", "// نطاق_متزامن (سطر",
])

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
                [javac, "-encoding", "UTF-8", "-source", "8", "-target", "8",
                 "-cp", android_jar, "-d", os.path.join(tmp, "classes")]
                + runtime + [os.path.join(src_dir, "MainActivity.java")],
                capture_output=True, text=True, timeout=300)
            assert proc.returncode == 0, proc.stderr[:2000]
        passed += 1
        print("  ✓ Java التزامن بيترجم بـ javac مع runtime + android.jar")
    except Exception as e:
        failed += 1
        print(f"  ✗ ترجمة Java التزامن بـ javac: {e}")
else:
    print("  - تخطي javac: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
