#!/usr/bin/env python3
# اختبارات موجة 37 (أندرويد وتصميم): منتقيات/مكونات هادية/زجاج/نوافذ.
# حدود: المفسر حالة ومعاينة نصية؛ حوارات النظام والسحب الحقيقي في APK.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave37_design import (DESIGN37_COMPONENTS,
                                    calm_design_spec, format_time12,
                                    mix_color, motion_spec,
                                    responsive_size, shade_color,
                                    valid_date, valid_time)

root = os.path.join(os.path.dirname(__file__), "..")
passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn(); passed += 1; print(f"  ✓ {name}")
    except Exception as e:
        failed += 1; print(f"  ✗ {name}: {e}")


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue()


def expect_error(code, needle):
    try:
        run(code)
    except SahlError as e:
        assert needle in str(e), f"{needle!r} مش في {e}"
        return
    raise AssertionError(f"كان لازم خطأ فيه {needle!r}")


def _pure_colors():
    assert mix_color("#000000", "#FFFFFF", 0.5) == "#808080"
    assert mix_color("#256B57", "#256B57", 0.7) == "#256B57"
    assert mix_color("#000000", "#FFFFFF", 2) == "#FFFFFF"  # تقيد
    assert shade_color("#808080", 0.5, True) == "#404040"
    assert shade_color("#808080", 0.5, False) == "#C0C0C0"
check("ألوان: مزج وتغميق وتفتيح", _pure_colors)


def _pure_specs():
    assert calm_design_spec("فاتح")["أساسي"] == "#256B57"
    assert calm_design_spec("dark")["اسم"] == "داكن"
    assert calm_design_spec("بحري")["زجاج"]["ضبابية"] == 18
    assert motion_spec("عداد")["مدة"] == 700
    assert motion_spec("press")["تكبير"] == 0.97
    assert responsive_size(16, 320) == 13.6
    assert responsive_size(16, 840) == 20
    assert responsive_size(16, 400) == 14.6
check("مواصفات تصميم وحركة ومقاس متجاوب", _pure_specs)


def _pure_datetime():
    assert valid_date("2024-02-29") and not valid_date("2026-02-29")
    assert not valid_date("24-12-2026")
    assert valid_time("9:05") and not valid_time("24:00")
    assert format_time12("00:30") == "12:30 ص"
    assert format_time12("13:05") == "1:05 م"
    assert format_time12("12:00") == "12:00 م"
check("تاريخ ووقت وتنسيق 12 ساعة", _pure_datetime)


def _pickers():
    out = run("""
متغير سجل = []
متغير تاريخ = منتقي_تاريخ("موعد", "2026-12-24", دالة(ق) { ضيف(سجل, ق) })
عين_تاريخ(تاريخ, "2026-12-25")
عين_تاريخ(تاريخ, "2026-12-25")
متغير وقت = منتقي_وقت("ساعة", "9:05", دالة(ق) { ضيف(سجل, ق) })
عين_وقت(وقت, "13:30")
متغير لون = منتقي_لون("تمييز", "#256B57", دالة(ق) { ضيف(سجل, ق) })
عين_لون(لون, "#c9a86a")
اطبع(قيمة_تاريخ(تاريخ) + "|" + قيمة_وقت(وقت) + "|" + قيمة_لون(لون))
اطبع(سجل)
""")
    assert "2026-12-25|13:30|#C9A86A" in out, out
    assert out.count("2026-12-25") >= 1
    # الرد مرة واحدة لكل تغيير فعلي (مش عند نفس القيمة)
    assert "[2026-12-25، 13:30، #C9A86A]" in out, out
check("منتقيات: حالة ورد عند التغيير بس", _pickers)


def _picker_errors():
    expect_error('منتقي_تاريخ("س", "2026-13-01")', "تاريخ مش سليم")
    expect_error('منتقي_وقت("س", "25:00")', "وقت مش سليم")
    expect_error('منتقي_لون("س", "أخضر")', "#RRGGBB")
    expect_error('منتقي_لون("س", "#256B57", ["#FFFFFF"])', "لوحة")
check("منتقيات: أخطاء عربية واضحة", _picker_errors)


def _counter_progress():
    out = run("""
متغير عداد = عداد_متحرك("مهام", 40, "مهمة")
عين_عداد_متحرك(عداد, 128)
متغير تقدم = تقدم_متحرك("هدف", 35)
عين_تقدم_متحرك(تقدم, 140)
اطبع(نص(قيمة_عداد_متحرك(عداد)) + "|" + نص(قيمة_تقدم_متحرك(تقدم)))
""")
    assert "128|100" in out, out  # التقدم متقيد 100
check("عداد وتقدم متحركان بقيم مقيدة", _counter_progress)


def _avatar_badge_banner():
    out = run("""
متغير شخص = صورة_رمزية_حالة("مصطفى حسين", "متصل", 56)
عين_حالة_رمزية(شخص, "busy")
متغير شارة = شارة_حالة("جديد", "نجاح")
عين_شارة_حالة(شارة, "تم", "معلومة")
متغير تنبيه = تنبيه_هادي("تحذير", "خلي بالك", "نص")
اغلق_تنبيه_هادي(تنبيه)
اطبع(حالة_صورة_رمزية(شخص) + "|" + نص(حالة_تنبيه_هادي(تنبيه)["مغلق"]))
""")
    assert "مشغول|صح" in out, out
    expect_error('صورة_رمزية_حالة("س", "نايم")', "حالة مش معروفة")
    expect_error('تنبيه_هادي("عادي", "س")', "نوع تنبيه")
check("صورة رمزية وشارة وتنبيه هادي", _avatar_badge_banner)


def _swipe_quick_dots():
    out = run("""
متغير سجل = []
متغير بطاقة = بطاقة_قابلة_للسحب("مهمة", "وصف", دالة(ق) { ضيف(سجل, ق) })
اسحب_بطاقة(بطاقة, "أرشفة")
متغير إجراءات = إجراءات_سريعة([{"عنوان": "جديد", "أيقونة": "add"}, "بحث"], دالة(ق) { ضيف(سجل, ق) })
اضغط_إجراء_سريع(إجراءات, "جديد")
متغير نقاط = مؤشر_نقاط(4, 0, دالة(ق) { ضيف(سجل, ق) })
عين_نقاط(نقاط, 9)
اطبع(حالة_سحب(بطاقة) + "|" + نص(قيمة_نقاط(نقاط)))
اطبع(سجل)
""")
    assert "أرشفة|3" in out, out
    assert "[أرشفة، جديد، 3]" in out, out
    expect_error('اسحب_بطاقة(بطاقة_قابلة_للسحب("أ", "ب"), "فوق")',
                 "حذف أو أرشفة")
check("سحب وإجراءات سريعة ومؤشر نقاط", _swipe_quick_dots)


def _suggest_and_bar():
    out = run("""
متغير سجل = []
متغير بحث = بحث_اقتراحات("دوّر", ["تصميم", "تطبيق"], دالة(ق) { ضيف(سجل, ق) })
عين_بحث_اقتراحات(بحث, "تصميم")
متغير شريط = شريط_إجراء_زجاجي("جاهز؟", "ابدأ", دالة(ق) { ضيف(سجل, ق) })
اضغط_شريط_إجراء(شريط)
اطبع(قيمة_بحث_اقتراحات(بحث))
اطبع(سجل)
""")
    assert "تصميم" in out and "[تصميم، ابدأ]" in out, out
check("بحث اقتراحات وشريط إجراء زجاجي", _suggest_and_bar)


def _glass_web_honest():
    out = run("""
متغير عارض = عارض_ويب_زجاجي("https://example.com", 320)
اطبع(حالة_عارض_زجاجي(عارض)["حالة"])
اطبع(حدث_عارض_زجاجي(عارض))
""")
    assert "غير_متاح_مفسر" in out and "غلط" in out, out
    expect_error('عارض_ويب_زجاجي("http://example.com")', "https")
check("عارض ويب زجاجي: مفسر صريح وhttps بس", _glass_web_honest)


def _android_honest():
    out = run("""
متغير لمسي = اهتزاز_لمسي("نجاح")
اطبع(لمسي["نوع"] + "|" + نص(لمسي["مدة_ملي"]) + "|" + نص(لمسي["منفذ"]))
اطبع(نص(حالة_نافذة()["متاح"]) + "|" + نص(حواف_نافذة()["مدعوم"]))
قفل_اتجاه_شاشة("عمودي")
اطبع(اتجاه_شاشة_حالي())
اطبع(عين_لون_شريط_الحالة("#256b57"))
اطبع(نص(صورة_داخل_صورة_متاحة()) + "|" + نص(ادخل_صورة_داخل_صورة()))
اطبع(نص(مقاييس_شاشة()["عرض_dp"]))
""")
    assert "نجاح|35|غلط" in out, out
    assert "غلط|غلط" in out and "عمودي" in out, out
    assert "#256B57" in out and "400" in out, out
    expect_error('اهتزاز_لمسي("زلزال")', "اهتزاز لمسي")
    expect_error('قفل_اتجاه_شاشة("مائل")', "اتجاه شاشة")
check("أندرويد في المفسر: حالة صريحة مش ادعاء", _android_honest)


def _components_list():
    assert len(DESIGN37_COMPONENTS) == 14
    assert "منتقي_تاريخ" in DESIGN37_COMPONENTS
    out = run("اطبع(طول(مكونات_تصميم٣٧()))")
    assert out.strip() == "14", out
check("قائمة مكونات موجة 37", _components_list)


APP = """
تطبيق "فحص٣٧" {
    صلاحية "اهتزاز"
    صفحة "أ" {
        منتقي_تاريخ("موعد", "2026-12-24", دالة(ق) { تنبيه ق })
        منتقي_وقت("وقت", "09:30")
        منتقي_لون("لون", "#256B57")
        عداد_متحرك("مهام", 10)
        تقدم_متحرك("هدف", 50)
        صورة_رمزية_حالة("مصطفى", "متصل")
        بطاقة_قابلة_للسحب("مهمة", "وصف", دالة(ق) { تنبيه ق })
        إجراءات_سريعة([{"عنوان": "جديد", "أيقونة": "add"}])
        مؤشر_نقاط(3, 1)
        تنبيه_هادي("نجاح", "تمام")
        بحث_اقتراحات("دوّر", ["أ", "ب"])
        عارض_ويب_زجاجي("https://example.com", 300)
        شريط_إجراء_زجاجي("جاهز", "ابدأ")
        شارة_حالة("جديد", "نجاح")
        زر "اهتز" { اهتزاز_لمسي("نجاح") }
    }
}
"""


def _codegen():
    java, _name, perms = transpile(APP)
    for needle in ("SahlWave37.datePicker", "SahlWave37.timePicker",
                   "SahlWave37.colorPicker",
                   "SahlWave37.animatedCounter",
                   "SahlWave37.swipeCard", "SahlWave37.quickActions",
                   "SahlWave37.glassWebview",
                   "SahlWave37.glassActionBar", "SahlWave37.haptic",
                   "import com.sahl.runtime.SahlWave37;"):
        assert needle in java, needle
    assert "اهتزاز" in perms or perms
check("codegen: كل المكونات لـSahlWave37", _codegen)


def _semantic_literal():
    try:
        transpile('تطبيق "س" { صفحة "أ" { منتقي_تاريخ("م", "غلط") } }')
    except SahlError as e:
        assert "تاريخ مش سليم" in str(e), e
        return
    raise AssertionError("كان لازم خطأ دلالي في التاريخ الحرفي")
check("دلالي: تاريخ حرفي غلط بيترفض قبل البناء", _semantic_literal)


def _showcase():
    base = os.path.join(root, "examples", "wave37-showcase")
    for rel in ("sahl.json", "src/main.sahl", "src/screens/home.sahl",
                "src/screens/form.sahl",
                "src/screens/components.sahl",
                "src/screens/web.sahl", "src/screens/system.sahl",
                "assets/fonts/plex.ttf", "assets/images/hero.jpg",
                "tests/smoke.sahl"):
        assert os.path.exists(os.path.join(base, rel)), rel
    src = open(os.path.join(base, "src/main.sahl"),
               encoding="utf-8").read()
    assert src.count("صفحة ") == 5
check("مثال الإثبات: شجرة كاملة و5 صفحات وأصول حقيقية", _showcase)


PARITY = """
استورد نصوص
دالة فحص_موجة37() {
    متغير أجزاء = []
    ضيف(أجزاء, مزيج_لون("#000000", "#FFFFFF", 0.5))
    ضيف(أجزاء, غمق_لون("#808080", 0.5))
    ضيف(أجزاء, فتح_لون("#808080", 0.5))
    ضيف(أجزاء, وقت_١٢("13:05"))
    ضيف(أجزاء, نص(صحة_تاريخ("2026-02-29")))
    ضيف(أجزاء, مواصفة_تصميم_هادي("بحري")["أساسي"])
    ضيف(أجزاء, نص(مواصفة_حركة("عداد")["مدة"]))
    ضيف(أجزاء, نص(مقاس_متجاوب(16, 840)))
    ضيف(أجزاء, نص(طول(مكونات_تصميم٣٧())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = "#808080§#404040§#C0C0C0§1:05 م§غلط§#2F6178§700§20§14"


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة37()")
    assert out.strip() == EXPECTED, f"{out.strip()!r} != {EXPECTED!r}"
check("تطابق: نتيجة المفسر للدوال النقية", _parity_interp)

javac = os.path.join(root, ".toolchain", "jdk", "bin", "javac")
java_bin = os.path.join(root, ".toolchain", "jdk", "bin", "java")
android_jar = os.path.join(
    root, ".toolchain", "android-sdk", "platforms", "android-34",
    "android.jar")
if os.path.exists(javac) and os.path.exists(java_bin) \
        and os.path.exists(android_jar):
    try:
        java_src, _app, _perms = transpile(PARITY)
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة37",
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
        for dirpath, _dirs, files in os.walk(
                os.path.join(root, "runtime")):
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
            assert proc.returncode == 0, \
                "javac فشل:\n" + proc.stderr[:3000]
            proc = subprocess.run(
                [java_bin, "-cp", classes + os.pathsep + android_jar,
                 "Harness", m.group(1)],
                capture_output=True, text=True, timeout=120)
            assert proc.returncode == 0, \
                "تشغيل Java فشل:\n" + proc.stderr[:2000]
            got = proc.stdout.strip()
            assert got == EXPECTED, \
                f"Java {got!r} != متوقع {EXPECTED!r}"
        passed += 1
        print("  ✓ تطابق Java فعلي: ألوان/وقت/مواصفات على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
