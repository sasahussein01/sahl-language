#!/usr/bin/env python3
"""اختبارات موجة 27 — معمارية: مشتق/تأثير/دفعة، حراس تنقل
(منع/تحويل/حلقة/رجوع)، روابط عميقة بأنماط، نموذج عرض وحالة
بيانات، حاويات حقن ونطاقات وبدائل ودورات، مساعدات اختبار
واجهة، فحص دلالي، وتطابق Java على JVM المضيف. أوفلاين.
شغلها: python3 tests/test_wave27_arch.py"""
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.wave27_arch import (  # noqa: E402
    build_deep_link, deep_pattern_error, match_deep_link,
    normalize_guard_decision)

EXAMPLE = os.path.join(ROOT, "examples", "wave27-showcase")


def run_sahl(source):
    out = io.StringIO()
    Interpreter(out=out).run(source)
    return out.getvalue().splitlines()


class DeepPureTest(unittest.TestCase):
    def test_match_params_query_wildcard(self):
        self.assertEqual(
            match_deep_link("myapp://item/:معرف", "myapp://item/42"),
            {"معرف": "42"})
        self.assertIsNone(match_deep_link(
            "myapp://item/:معرف", "myapp://user/42"))
        self.assertIsNone(match_deep_link(
            "myapp://item/:معرف", "other://item/42"))
        self.assertEqual(
            match_deep_link("/docs/*باقي", "/docs/a/b/c"),
            {"باقي": "a/b/c"})
        self.assertEqual(
            match_deep_link("myapp://item/:اسم", "myapp://item/%D9%82%D9%84%D9%85"),
            {"اسم": "قلم"})

    def test_build_and_errors(self):
        self.assertEqual(
            build_deep_link("myapp://item/:معرف",
                            {"معرف": 7, "مصدر": "بحث"}),
            "myapp://item/7?%D9%85%D8%B5%D8%AF%D8%B1="
            "%D8%A8%D8%AD%D8%AB")
        with self.assertRaises(SahlError):
            build_deep_link("myapp://item/:معرف", {})
        self.assertIn("مكرر", deep_pattern_error("a://x/:id/:id"))
        self.assertIn("آخر جزء", deep_pattern_error("a://x/*/y"))
        self.assertIn("استعلام", deep_pattern_error("a://x?y=1"))
        self.assertIsNone(deep_pattern_error("a://x/:id"))

    def test_guard_decisions(self):
        self.assertTrue(normalize_guard_decision(True)["اسمح"])
        self.assertTrue(normalize_guard_decision(None)["اسمح"])
        self.assertFalse(normalize_guard_decision(False)["اسمح"])
        redirect = normalize_guard_decision("دخول")
        self.assertEqual(redirect["تحويل"], "دخول")
        denied = normalize_guard_decision(
            {"اسمح": False, "سبب": "ممنوع"})
        self.assertEqual(denied["سبب"], "ممنوع")
        with self.assertRaises(SahlError):
            normalize_guard_decision(42)


class ReactiveTest(unittest.TestCase):
    def test_computed_effect_batch_previous(self):
        out = run_sahl("""
متغير عدد = تفاعلي(2)
متغير ضعف = مشتق([عدد]، دالة(ق) { رجع ق * 2 })
اطبع قيمة_الحالة(ضعف)
تأثير([ضعف]، دالة(ق) { اطبع "تأثير " + نص(ق) })
عين_الحالة(عدد، 5)
اطبع قيمة_سابقة(عدد)
دفعة_حالة(دالة() { عين_الحالة(عدد، 6) عين_الحالة(عدد، 7) })
اطبع قيمة_الحالة(ضعف)
اطبع معلومات_حالة(ضعف)["مشتقة"]
""")
        self.assertEqual(out, ["4", "تأثير 4", "تأثير 10", "2",
                               "تأثير 14", "14", "صح"])

    def test_computed_readonly_and_effect_cleanup(self):
        out = run_sahl("""
متغير عدد = تفاعلي(1)
متغير ضعف = مشتق([عدد]، دالة(ق) { رجع ق * 2 })
حاول { عين_الحالة(ضعف، 9) } امسك خطأ { اطبع "مرفوض" }
متغير معرف = تأثير([عدد]، دالة(ق) {
    اطبع "شغل " + نص(ق)
    رجع دالة() { اطبع "نضف" }
})
عين_الحالة(عدد، 2)
الغ_تأثير(معرف)
عين_الحالة(عدد، 3)
اطبع "خلص"
""")
        self.assertEqual(out, ["مرفوض", "شغل 1", "نضف", "شغل 2",
                               "نضف", "خلص"])


class NavigationTest(unittest.TestCase):
    APP = """
تطبيق "x" {
 صفحة "رئيسية" { وصف "أهلا" }
 صفحة "محمية" { وصف "سر" }
 صفحة "دخول" { وصف "سجل" }
 صفحة "تفاصيل" { وصف "تفاصيل" }
}
"""

    def test_guard_redirect_then_allow_and_back(self):
        out = run_sahl("""
متغير داخل = تفاعلي(غلط)
""" + self.APP + """
حارس_تنقل("محمية"، دالة(مصدر، هدف) {
    لو قيمة_الحالة(داخل) { رجع صح }
    رجع {"تحويل": "دخول"، "سبب": "لازم تسجل"}
})
تنقل "محمية"
اطبع الصفحة_الحالية()
اطبع سبب_منع_تنقل()
عين_الحالة(داخل، صح)
تنقل "محمية"
اطبع الصفحة_الحالية()
ارجع
اطبع الصفحة_الحالية()
اطبع آخر_تنقل()["نوع"]
""")
        self.assertIn("دخول", out)
        self.assertIn("لازم تسجل", out)
        self.assertIn("محمية", out)
        self.assertEqual(out[-2], "دخول")
        self.assertEqual(out[-1], "رجوع")

    def test_guard_deny_and_loop_cap(self):
        out = run_sahl(self.APP + """
حارس_عام(دالة(مصدر، هدف) {
    لو هدف == "محمية" { رجع {"اسمح": غلط، "سبب": "مقفولة"} }
    رجع صح
})
تنقل "محمية"
اطبع الصفحة_الحالية()
اطبع سبب_منع_تنقل()
امسح_حراس_التنقل()
حارس_تنقل("محمية"، دالة() { رجع "تفاصيل" })
حارس_تنقل("تفاصيل"، دالة() { رجع "محمية" })
تنقل "محمية"
اطبع الصفحة_الحالية()
""")
        self.assertIn("رئيسية", out)
        self.assertIn("مقفولة", out)
        self.assertTrue(any("حلقة تحويل" in line for line in out))

    def test_deep_link_open_typed_args(self):
        out = run_sahl(self.APP + """
عرف_مسار("تفاصيل"، {"معرف": "رقم"})
عرف_رابط_عميق("myapp://item/:معرف"، "تفاصيل")
اطبع حلل_رابط_عميق("myapp://item/42?مصدر=اشعار")["مطابق"]
اطبع افتح_رابط_عميق("myapp://item/42")
اطبع الصفحة_الحالية()
اطبع معامل_تنقل("معرف") + 1
اطبع افتح_رابط_عميق("myapp://user/42")
اطبع طول(روابط_عميقة_معرفة())
""")
        self.assertEqual(out[-6:], ["صح", "تفاصيل", "43",
                                    "[رابط عميق مش مطابق: "
                                    "myapp://user/42]", "غلط", "1"])


class ViewModelDiTest(unittest.TestCase):
    def test_view_model_lifecycle(self):
        out = run_sahl("""
متغير سلة = نموذج_عرض("سلة"، {"عدد": 1، "اسم": "قلم"})
عند_تغير_نموذج(سلة، دالة(مفتاح، قيمة، لقطة) {
    اطبع مفتاح + "=" + نص(قيمة)
})
عين_قيمة_نموذج(سلة، "عدد"، 3)
حدث_نموذج(سلة، {"عدد": 4، "اسم": "كتاب"})
اطبع لقطة_نموذج(سلة)["عدد"]
اطبع قيمة_نموذج(نموذج_عرض("سلة")، "اسم")
صفر_نموذج(سلة)
اطبع قيمة_نموذج(سلة، "عدد")
عند_مسح_نموذج(سلة، دالة() { اطبع "اتمسح" })
تخلص_نموذج(سلة)
اطبع طول(نماذج_عرض())
""")
        self.assertEqual(out[:3], ["عدد=3", "عدد=4", "اسم=كتاب"])
        self.assertEqual(out[3:], ["4", "كتاب", "عدد=1", "اسم=قلم",
                                   "1", "اتمسح", "0"])

    def test_data_state(self):
        out = run_sahl("""
متغير بيانات = حالة_بيانات()
اطبع قيمة_نموذج(بيانات، "وضع")
عين_تحميل(بيانات)
اطبع قيمة_نموذج(بيانات، "وضع")
عين_نجاح_بيانات(بيانات، [1، 2])
اطبع قيمة_نموذج(بيانات، "وضع")
اطبع طول(قيمة_نموذج(بيانات، "بيانات"))
عين_خطأ_بيانات(بيانات، "الشبكة وقعت")
اطبع قيمة_نموذج(بيانات، "خطأ")
""")
        self.assertEqual(out, ["خامل", "تحميل", "نجاح", "2",
                               "الشبكة وقعت"])

    def test_di_container_scope_override_cycle(self):
        out = run_sahl("""
سجل_خدمة("اعدادات"، دالة() { رجع {"عملة": "جنيه"} })
اطبع احصل_خدمة("اعدادات")["عملة"]
بديل_خدمة("اعدادات"، {"عملة": "دولار"})
اطبع احصل_خدمة("اعدادات")["عملة"]
استعد_خدمة("اعدادات")
اطبع احصل_خدمة("اعدادات")["عملة"]
متغير نطاق = نطاق_حقن("طلب")
سجل_خدمة(نطاق، "ساعة"، دالة() { رجع 9 })
اطبع احصل_خدمة(نطاق، "ساعة")
اطبع احصل_خدمة(نطاق، "اعدادات")["عملة"]
اطبع هل_خدمة("ساعة")
متغير حاوية = حاوية_حقن("معزولة")
سجل_خدمة(حاوية، "أ"، دالة(ح) { رجع احصل_خدمة(ح، "ب") })
سجل_خدمة(حاوية، "ب"، دالة(ح) { رجع احصل_خدمة(ح، "أ") })
حاول { احصل_خدمة(حاوية، "أ") } امسك خطأ { اطبع "دورة" }
""")
        self.assertEqual(out, ["جنيه", "دولار", "جنيه", "9",
                               "جنيه", "غلط", "دورة"])

    def test_di_transient_vs_singleton(self):
        out = run_sahl("""
متغير عد = تفاعلي(0)
سجل_خدمة("مفرد"، دالة() { زود_الحالة(عد) رجع قيمة_الحالة(عد) })
اطبع احصل_خدمة("مفرد")
اطبع احصل_خدمة("مفرد")
سجل_خدمة("عابر"، دالة() { زود_الحالة(عد) رجع قيمة_الحالة(عد) }، غلط)
اطبع احصل_خدمة("عابر")
اطبع احصل_خدمة("عابر")
""")
        self.assertEqual(out, ["1", "1", "2", "3"])


class UiTestHelpersTest(unittest.TestCase):
    def test_registered_nodes_and_asserts(self):
        out = run_sahl("""
تطبيق "x" {
 صفحة "رئيسية" { وصف "أهلا" }
 صفحة "تانية" { وصف "سلام" }
}
سجل_عنصر_اختبار("زر_شراء"، دالة() { اطبع "اتضغط" })
اطبع تأكد_عنصر_موجود("زر_شراء")
اطبع ابحث_عنصر_واجهة("رئيسية")["نوع"]
اطبع اضغط_عنصر_واجهة("زر_شراء")
اطبع اضغط_عنصر_واجهة("تانية")
اطبع الصفحة_الحالية()
اطبع تأكد_صفحة("تانية")
اطبع لقطة_اختبار()["مصدر"]
حاول { تأكد_عنصر_موجود("مش_موجود") } امسك خطأ { اطبع "فشل صح" }
""")
        self.assertIn("اتضغط", out)
        self.assertEqual(out[-4:], ["تانية", "صح", "مفسر", "فشل صح"])


class SemanticCodegenExampleTest(unittest.TestCase):
    def test_semantic_literal_errors(self):
        from sahl_lang.lexer import tokenize
        from sahl_lang.parser import Parser
        from sahl_lang.semantic import analyze
        for src, needle in [
                ('عرف_رابط_عميق("a://x/:id/:id"، "تفاصيل")', "مكرر"),
                ('حارس_تنقل(""، دالة() { رجع صح })', "فاضي"),
                ('نموذج_عرض("")', "فاضي")]:
            errors = analyze(Parser(tokenize(src)).parse())
            self.assertTrue(errors, src)
            self.assertIn(needle, str(errors[0]), src)

    def test_codegen_and_example(self):
        java, _name, _perms = transpile(
            'تطبيق "x" { صفحة "أ" { متغير ع = تفاعلي(1) '
            'متغير ض = مشتق([ع]، دالة(ق) { رجع ق * 2 }) '
            'وصف نص(قيمة_الحالة(ض)) } }', "com.x.y")
        self.assertIn("SahlWave27.computedState", java)
        self.assertIn("import com.sahl.runtime.SahlWave27;", java)
        with open(os.path.join(EXAMPLE, "src", "main.sahl"),
                  encoding="utf-8") as f:
            src = f.read()
        for needle in ("مشتق", "حارس_تنقل", "عرف_رابط_عميق",
                       "نموذج_عرض", "بديل_خدمة", "تأكد_نص_واجهة"):
            self.assertIn(needle, src)
        buf = io.StringIO()
        with redirect_stdout(buf):
            Interpreter().run_file(EXAMPLE)
        self.assertIn("الإجمالي المشتق: 150", buf.getvalue())


class JavaParityTest(unittest.TestCase):
    def test_host_jvm_parity(self):
        """نفس SahlWave27.java على JVM المضيف (stubs للـRT/UI)."""
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        android_jar = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and os.path.isfile(android_jar)):
            self.skipTest("no jdk/android.jar")
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "src", "com", "sahl", "runtime")
            os.makedirs(src)
            with open(os.path.join(
                    ROOT, "runtime", "com", "sahl", "runtime",
                    "SahlWave27.java"), encoding="utf-8") as f:
                wave27 = f.read()
            files = {"SahlWave27.java": wave27,
                     "SahlRT.java": STUB_RT, "SahlUI.java": STUB_UI}
            for name, content in files.items():
                with open(os.path.join(src, name), "w",
                          encoding="utf-8") as f:
                    f.write(content)
            with open(os.path.join(src, "Main.java"), "w",
                      encoding="utf-8") as f:
                f.write(MAIN_JAVA)
            sources = [os.path.join(dp, fn)
                       for dp, _dn, fns in os.walk(
                           os.path.join(td, "src"))
                       for fn in fns if fn.endswith(".java")]
            classes = os.path.join(td, "classes")
            os.makedirs(classes)
            subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-cp", android_jar, "-d", classes] + sources,
                check=True, capture_output=True, text=True)
            proc = subprocess.run(
                [os.path.join(jdk, "java"), "-cp",
                 classes + os.pathsep + android_jar,
                 "com.sahl.runtime.Main"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0,
                             proc.stdout + proc.stderr)
            for needle in ("computed=10", "effect=14", "guard=دخول/true",
                           "deep=42", "vm=3", "di=دولار",
                           "data=نجاح", "ui=true",
                           "ALL WAVE27 HOST OK"):
                self.assertIn(needle, proc.stdout)


STUB_RT = r"""
package com.sahl.runtime;
public final class SahlRT {
    public interface SahlFn { Object call(Object... args); }
    public static Object callFn(Object fn, Object... a) {
        return ((SahlFn) fn).call(a);
    }
    public static String text(Object v) {
        if (v == null) return "فاضي";
        if (v instanceof Boolean) return (Boolean) v ? "صح" : "غلط";
        if (v instanceof Double) {
            double d = (Double) v;
            if (d == Math.floor(d)) return String.valueOf((long) d);
        }
        return String.valueOf(v);
    }
    public static boolean truthy(Object v) {
        return v != null && !Boolean.FALSE.equals(v);
    }
    public static double num(Object v) {
        return ((Number) v).doubleValue();
    }
    public static Object print(Object... a) {
        System.out.println(text(a.length > 0 ? a[0] : null));
        return null;
    }
}
"""

STUB_UI = r"""
package com.sahl.runtime;
import android.view.ViewGroup;
import java.util.*;
public final class SahlUI {
    public static final class ReactiveRegion {
        void scheduleRebuild() {}
    }
    public static final class State {
        Object value; Object previous; boolean computed;
        final LinkedHashSet<ReactiveRegion> dependents =
                new LinkedHashSet<>();
        final LinkedHashMap<Long, Object> listeners =
                new LinkedHashMap<>();
        long nextListener = 1;
        final ArrayList<Runnable> derived = new ArrayList<>();
        State(Object initial) { value = initial; }
    }
    public static Object state(Object initial) {
        return new State(initial);
    }
    public static Object stateValue(Object o) {
        return ((State) o).value;
    }
    public static Object setState(Object o, Object value) {
        State st = (State) o;
        if (st.computed)
            throw new RuntimeException("الحالة المشتقة للقراءة بس");
        return setStateInternal(st, value);
    }
    static Object setStateInternal(State st, Object value) {
        if (Objects.equals(st.value, value)) return value;
        st.previous = st.value;
        st.value = value;
        if (SahlWave27.batching()) {
            SahlWave27.queueBatch(st);
            return value;
        }
        SahlWave27.notifyState(st);
        return value;
    }
    public static void toast(Object text) {}
    static String current = "رئيسية";
    static Map<String, Object> args = new LinkedHashMap<>();
    public static Object navigateWith(Object page, Object a) {
        current = SahlRT.text(page);
        args = a instanceof Map
                ? new LinkedHashMap<>((Map<String, Object>) a)
                : new LinkedHashMap<>();
        return true;
    }
    static Map<String, String> navRouteSpec(String page) {
        if (!"تفاصيل".equals(page)) return null;
        Map<String, String> spec = new LinkedHashMap<>();
        spec.put("معرف", "رقم");
        return spec;
    }
    public static Object currentPageName() { return current; }
    public static Object navDepth() { return 0L; }
    public static Object navArgs() {
        return new LinkedHashMap<>(args);
    }
    public static ViewGroup currentRoot() { return null; }
}
"""

MAIN_JAVA = r"""
package com.sahl.runtime;
import java.util.*;
public class Main {
    public static void main(String[] args) {
        Object count = SahlUI.state(2L);
        Object doubled = SahlWave27.computedState(
                Arrays.asList(count),
                (SahlRT.SahlFn) a -> ((Number) a[0]).longValue() * 2);
        final long[] seen = {0};
        SahlWave27.effect(Arrays.asList(doubled),
                (SahlRT.SahlFn) a -> {
                    seen[0] = ((Number) a[0]).longValue();
                    return null;
                });
        SahlUI.setState(count, 5L);
        System.out.println("computed=" + SahlUI.stateValue(doubled));
        SahlWave27.batchState((SahlRT.SahlFn) a -> {
            SahlUI.setState(count, 6L);
            SahlUI.setState(count, 7L);
            return null;
        });
        System.out.println("effect=" + seen[0]);

        SahlWave27.navGuard("محمية", (SahlRT.SahlFn) a -> {
            Map<String, Object> d = new LinkedHashMap<>();
            d.put("تحويل", "دخول");
            d.put("سبب", "لازم تسجل");
            return d;
        });
        Boolean gated = SahlWave27.guardGate(
                "رئيسية", "محمية", null, "تنقل");
        System.out.println("guard=" + SahlUI.currentPageName()
                + "/" + gated);
        SahlWave27.defineDeepRoute("myapp://item/:معرف", "تفاصيل");
        Object parsed = SahlWave27.parseDeepLink("myapp://item/42");
        System.out.println("deep=" + ((Map<?, ?>) ((Map<?, ?>) parsed)
                .get("معاملات")).get("معرف"));
        SahlWave27.openDeepLink("myapp://item/42");
        System.out.println("page=" + SahlUI.currentPageName()
                + " arg=" + ((Map<?, ?>) SahlUI.navArgs()).get("معرف"));

        Map<String, Object> initial = new LinkedHashMap<>();
        initial.put("عدد", 1L);
        Object vm = SahlWave27.viewModel("سلة", initial);
        SahlWave27.vmSet(vm, "عدد", 3L);
        System.out.println("vm=" + SahlWave27.vmValue(vm, "عدد"));
        System.out.println("vm-same=" + (SahlWave27.viewModel("سلة")
                == vm));

        SahlWave27.registerService("عملة",
                (SahlRT.SahlFn) a -> "جنيه");
        SahlWave27.overrideService("عملة", "دولار");
        System.out.println("di=" + SahlWave27.getService("عملة"));
        SahlWave27.restoreService("عملة");
        System.out.println("di-restored="
                + SahlWave27.getService("عملة"));

        Object data = SahlWave27.dataState();
        SahlWave27.setLoading(data);
        SahlWave27.setDataSuccess(data, Arrays.asList(1L, 2L));
        System.out.println("data=" + SahlWave27.vmValue(data, "وضع"));

        final boolean[] clicked = {false};
        SahlWave27.registerTestNode("زر",
                (SahlRT.SahlFn) a -> { clicked[0] = true; return null; });
        System.out.println("ui=" + SahlWave27.clickUiNode("زر")
                + "/" + clicked[0]);
        System.out.println("build=" + SahlWave27.buildDeepLink(
                "myapp://item/:معرف",
                Collections.singletonMap("معرف", 7L)));
        System.out.println("ALL WAVE27 HOST OK");
    }
}
"""

if __name__ == "__main__":
    unittest.main(verbosity=2)
