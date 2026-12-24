#!/usr/bin/env python3
"""اختبارات موجة 25 — ناتيف مكتوب النوع ورد نداء: توقيعات
sahl.json (أنواع/رفض/توافق قديم)، جسر C/Java مولّد، تجميع arm64
+ تحقق ELF/رموز، وتشغيل فعلي على JVM المضيف بنفس الجسر (نداءات
مكتوبة النوع + رد نداء سهل من C + رفض مدخلات غلط)، ومفسر صادق.
أوفلاين بالكامل. شغلها: python3 tests/test_wave25_native.py"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang import native_security as NS  # noqa: E402
from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402

EXAMPLE = os.path.join(ROOT, "examples", "wave25-showcase")

TYPED_C = """
double add(double a, double b) { return a + b; }
double sum_array(const double *a, int len) {
    double s = 0; for (int i = 0; i < len; i++) s += a[i]; return s;
}
double apply_twice(double (*cb)(double), double x) { return cb(cb(x)); }
int text_len(const char *s) { int n = 0; while (s && s[n]) n++; return n; }
const char *echo_label(const char *s, int n) { (void) n; return s; }
int is_positive(double x) { return x > 0; }
long long square_long(long long x) { return x * x; }
static int counter = 0;
void bump(void) { counter++; }
int counter_value(void) { return counter; }
"""

FUNCTIONS = [
    "add",
    {"name": "sum_array", "args": ["double_array"],
     "returns": "double"},
    {"name": "apply_twice", "args": ["callback", "double"],
     "returns": "double"},
    {"name": "text_len", "args": ["string"], "returns": "int"},
    {"name": "echo_label", "args": ["string", "int"],
     "returns": "string"},
    {"name": "is_positive", "args": ["double"], "returns": "bool"},
    {"name": "square_long", "args": ["long"], "returns": "long"},
    {"name": "bump", "args": [], "returns": "void"},
    {"name": "counter_value", "args": [], "returns": "int"},
]


def make_project(td, functions=FUNCTIONS, library="sahltyped"):
    os.makedirs(os.path.join(td, "native"), exist_ok=True)
    with open(os.path.join(td, "native", "typed.c"), "w") as f:
        f.write(TYPED_C)
    raw = {"native": {"library": library,
                      "sources": ["native/typed.c"],
                      "functions": functions,
                      "abi": ["arm64-v8a"]}}
    return NS.parse_native_config(raw, td)


class SignaturesTest(unittest.TestCase):
    def test_legacy_and_typed_and_arabic(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = make_project(td, [
                "add",
                {"الاسم": "sum_array",
                 "المعاملات": ["مصفوفة_عدد"], "يرجع": "عدد"},
                {"name": "apply_twice",
                 "args": ["رد_نداء", "double"],
                 "returns": "double"}])
        self.assertEqual(cfg["functions"],
                         ["add", "sum_array", "apply_twice"])
        self.assertTrue(cfg["signatures"][0]["legacy"])
        self.assertEqual(
            NS.signature_text(cfg["signatures"][1]),
            "sum_array(double_array)->double")
        self.assertEqual(cfg["signatures"][2]["args"],
                         ["callback", "double"])

    def test_rejections(self):
        bad = [
            (["add", "add"], "معلنة مرتين"),
            ([{"name": "f", "args": ["float"]}], "نوع ناتيف غلط"),
            ([{"name": "f", "args": ["void"]}], "مش نوع معامل"),
            ([{"name": "f", "args": ["callback", "callback"]}],
             "رد نداء واحد"),
            ([{"name": "f", "returns": "double_array"}],
             "ماينفعش ترجع"),
            ([{"name": "main"}], "محجوز"),
            ([{"name": "sahl_x"}], "محجوز"),
            ([{"name": "f", "args": ["double"] * 7}], "الحد 6"),
            ([{"name": "f", "bogus": 1}], "مش معروفة"),
        ]
        for functions, needle in bad:
            with tempfile.TemporaryDirectory() as td:
                with self.assertRaises(SahlError) as ctx:
                    make_project(td, functions)
            self.assertIn(needle, str(ctx.exception), functions)

    def test_config_hardening(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "native"))
            open(os.path.join(td, "native", "typed.c"), "w").write(
                TYPED_C)
            base = {"library": "x", "sources": ["native/typed.c"],
                    "functions": ["add"]}
            for mutate, needle in [
                    ({"bogus": 1}, "مفاتيح native مش معروفة"),
                    ({"library": "c"}, "مكتبة نظام"),
                    ({"sources": ["native/typed.c"] * 2}, "مكرر"),
                    ({"min_api": True}, "min_api")]:
                cfg = dict(base, **mutate)
                with self.assertRaises(SahlError) as ctx:
                    NS.parse_native_config({"native": cfg}, td)
                self.assertIn(needle, str(ctx.exception))
            cfg = NS.parse_native_config(
                {"native": dict(base, abi=["arm64-v8a"] * 2)}, td)
            self.assertEqual(cfg["abi"], ["arm64-v8a"])


class GeneratedBridgeTest(unittest.TestCase):
    def test_bridge_c_typed(self):
        c = NS.generate_bridge_c(FUNCTIONS)
        self.assertIn("extern double sum_array(const double *a0, "
                      "int a0_len);", c)
        self.assertIn("extern double apply_twice("
                      "double (*a0)(double), double a1);", c)
        self.assertIn("Java_com_sahl_runtime_SahlNative_"
                      "sahl_1n_1apply_1twice", c)
        self.assertIn("sahl_callback_trampoline", c)
        self.assertIn("ReleaseDoubleArrayElements", c)
        self.assertIn("JNI_ABORT", c)
        # نسخ النص الراجع قبل تحرير المدخلات (جوه echo_label)
        echo = c[c.index("sahl_1n_1echo_1label"):]
        self.assertLess(echo.index("NewStringUTF"),
                        echo.index("ReleaseStringUTFChars"))
        # من غير رد نداء مفيش trampoline
        self.assertNotIn("trampoline",
                         NS.generate_bridge_c(["add"]))

    def test_java_typed_and_validation(self):
        java = NS.generate_native_java("sahltyped", FUNCTIONS)
        self.assertIn("private static native double "
                      "sahl_n_sum_array(double[] a0);", java)
        self.assertIn("synchronized (CALLBACK_LOCK)", java)
        self.assertIn("حرف صفري NUL", java)
        self.assertIn("عدد غير منتهي", java)
        self.assertIn("apply_twice(callback,double)->double", java)
        self.assertIn("LOAD_ERROR", java)
        # الـruntime الافتراضي متزامن مع المولّد
        rt = open(os.path.join(
            ROOT, "runtime/com/sahl/runtime/SahlNative.java"),
            encoding="utf-8").read()
        self.assertEqual(rt, NS.generate_native_java())

    def test_codegen_and_interpreter(self):
        java, _name, _perms = transpile(
            'تطبيق "س" { متغير ن = ناتيف("sum_array", [1, 2])\n'
            'متغير م = هل_ناتيف_محمل()\n'
            'متغير د = دوال_ناتيف()\n'
            'متغير ع = معلومات_ناتيف() }')
        self.assertIn('SahlNative.call("sum_array"', java)
        self.assertIn("SahlNative.loaded()", java)
        self.assertIn("SahlNative.functions()", java)
        self.assertIn("SahlNative.info()", java)
        out = io.StringIO()
        with redirect_stdout(out):
            Interpreter(out=out).run(
                "اطبع(هل_ناتيف_محمل())\nاطبع(دوال_ناتيف())")
        self.assertIn("غلط", out.getvalue())
        self.assertIn("[]", out.getvalue())


class CompileTest(unittest.TestCase):
    def test_arm64_so_verified(self):
        if not shutil.which("clang"):
            self.skipTest("no clang")
        with tempfile.TemporaryDirectory() as td:
            cfg = make_project(td)
            libs, info = NS.compile_native(td, cfg,
                                           os.path.join(td, "work"))
            self.assertEqual(libs[0][1],
                             "lib/arm64-v8a/libsahltyped.so")
            head = open(libs[0][0], "rb").read(20)
            self.assertEqual(head[:4], b"\x7fELF")
            self.assertEqual(int.from_bytes(head[18:20], "little"),
                             183)
            self.assertIn("sum_array(double_array)->double",
                          info["signatures"])
            # تحقق ABI بيرفض معمارية غلط
            with self.assertRaises(SahlError):
                NS._verify_so(libs[0][0], "x86_64",
                              cfg["signatures"])

    def test_host_jvm_typed_calls_and_callback(self):
        """تشغيل فعلي: نفس الجسر المولّد على JVM المضيف."""
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and shutil.which("clang")):
            self.skipTest("no jdk/clang")
        with tempfile.TemporaryDirectory() as td:
            cfg = make_project(td)
            so = NS.compile_native_host(td, cfg,
                                        os.path.join(td, "build"))
            src = os.path.join(td, "src", "com", "sahl", "runtime")
            os.makedirs(src)
            with open(os.path.join(src, "SahlNative.java"), "w",
                      encoding="utf-8") as f:
                f.write(NS.generate_native_java("sahltyped",
                                                cfg["signatures"]))
            with open(os.path.join(src, "SahlRT.java"), "w") as f:
                f.write(
                    "package com.sahl.runtime;\n"
                    "public final class SahlRT {\n"
                    "  public interface SahlFn "
                    "{ Object call(Object... a); }\n"
                    "  public static Object callFn(Object fn,"
                    " Object... a) {\n"
                    "    if (fn instanceof SahlFn)"
                    " return ((SahlFn) fn).call(a);\n"
                    "    throw new RuntimeException(\"not fn\");"
                    " } }\n")
            with open(os.path.join(td, "src", "Main.java"), "w") as f:
                f.write(MAIN_JAVA)
            classes = os.path.join(td, "classes")
            sources = [os.path.join(dp, fn)
                       for dp, _dn, fns in os.walk(
                           os.path.join(td, "src"))
                       for fn in fns if fn.endswith(".java")]
            subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-d", classes] + sources,
                check=True, capture_output=True, text=True)
            proc = subprocess.run(
                [os.path.join(jdk, "java"),
                 "-Djava.library.path=" + os.path.dirname(so),
                 "-cp", classes, "Main"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0,
                             proc.stdout + proc.stderr)
            for needle in ("add=42", "sum_array=6.5",
                           "callback=42", "text_len=4",
                           "long=10000000000", "counter=1",
                           "reject-string", "reject-nul",
                           "reject-undeclared", "reject-callback",
                           "reject-cb-return", "cb-exception",
                           "ALL HOST PROOF OK"):
                self.assertIn(needle, proc.stdout)


MAIN_JAVA = r"""
import com.sahl.runtime.*;
import java.util.*;
public class Main {
    static void eq(Object got, Object want, String name) {
        if (!Objects.equals(got, want))
            throw new AssertionError(name + " got=" + got);
        System.out.println(name + "=" + got);
    }
    static void rejects(Runnable r, String name) {
        try { r.run(); }
        catch (RuntimeException e) {
            System.out.println("reject-" + name); return;
        }
        throw new AssertionError(name + " accepted");
    }
    public static void main(String[] a) {
        eq(SahlNative.loaded(), true, "loaded");
        eq(SahlNative.call("add", 20L, 22L), 42L, "add");
        eq(SahlNative.call("add", 5L), 5L, "add-legacy-pad");
        eq(SahlNative.call("sum_array", Arrays.asList(1L, 2L, 3.5)),
           6.5, "sum_array");
        SahlRT.SahlFn inc =
            args -> ((Number) args[0]).doubleValue() + 1;
        eq(SahlNative.call("apply_twice", inc, 40L), 42L, "callback");
        eq(SahlNative.call("text_len", "sahl"), 4L, "text_len");
        eq(SahlNative.call("echo_label", "label", 1L), "label", "echo");
        eq(SahlNative.call("is_positive", 3L), true, "bool");
        eq(SahlNative.call("square_long", 100000L), 10000000000L,
           "long");
        eq(SahlNative.call("bump"), null, "void");
        eq(SahlNative.call("counter_value"), 1L, "counter");
        rejects(() -> SahlNative.call("add", "x", 1L), "string");
        rejects(() -> SahlNative.call("text_len", "a\0b"), "nul");
        rejects(() -> SahlNative.call("nope", 1L), "undeclared");
        rejects(() -> SahlNative.call("apply_twice", "notfn", 1L),
                "callback");
        SahlRT.SahlFn badRet = args -> "text";
        rejects(() -> SahlNative.call("apply_twice", badRet, 1L),
                "cb-return");
        SahlRT.SahlFn boom = args -> {
            throw new RuntimeException("cb boom"); };
        try {
            SahlNative.call("apply_twice", boom, 1L);
            throw new AssertionError("cb ex swallowed");
        } catch (RuntimeException e) {
            if (!"cb boom".equals(e.getMessage())) throw e;
            System.out.println("cb-exception");
        }
        System.out.println("ALL HOST PROOF OK");
    }
}
"""


class ShowcaseTest(unittest.TestCase):
    def test_showcase_config_and_apk(self):
        raw = json.load(open(os.path.join(EXAMPLE, "sahl.json"),
                             encoding="utf-8"))
        cfg = NS.parse_native_config(raw, EXAMPLE)
        self.assertEqual(len(cfg["signatures"]), 9)
        sbom = NS.generate_sbom(EXAMPLE)
        native = [c for c in sbom["components"]
                  if c["name"] == "libsahltyped.so"]
        self.assertTrue(native)
        props = {p["name"]: p["value"]
                 for p in native[0]["properties"]}
        self.assertIn("apply_twice(callback,double)->double",
                      props["sahl:native-signatures"])
        apk = os.path.join(ROOT, "dist", "SahlWave25.apk")
        if os.path.isfile(apk):
            names = zipfile.ZipFile(apk).namelist()
            self.assertIn("lib/arm64-v8a/libsahltyped.so", names)


if __name__ == "__main__":
    unittest.main(verbosity=1)
