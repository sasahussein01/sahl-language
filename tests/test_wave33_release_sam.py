#!/usr/bin/env python3
"""اختبارات موجة 33 — ربط Maven في release (قواعد R8 للمكتبات،
مانيفست مدمج، أعلام CLI) + رد نداء SAM (Proxy حقيقي على JVM:
مقارن تلقائي، Runnable صريح، رفض غير-SAM، راجع فاضي لبدائي).
شغلها: python3 tests/test_wave33_release_sam.py"""
import inspect
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.release import (build_release, r8_keep_rules,  # noqa: E402
                               release_manifest)
from sahl_lang.semantic import analyze  # noqa: E402
from sahl_lang.project import load_source_program  # noqa: E402


def run_sahl(source):
    out = io.StringIO()
    Interpreter(out=out).run(source)
    return out.getvalue()


class SamInterpreterTest(unittest.TestCase):
    def test_callback_handle(self):
        out = run_sahl(
            'متغير ر = رد_جافا("java.lang.Runnable", '
            'دالة() { اطبع "تمام" })\nاطبع ر["واجهة"]\n')
        self.assertIn("java.lang.Runnable", out)

    def test_callback_rejects_non_function(self):
        with self.assertRaises(SahlError):
            run_sahl('متغير ر = رد_جافا("java.lang.Runnable", 5)\n')

    def test_callback_rejects_bad_name(self):
        with self.assertRaises(SahlError):
            run_sahl('متغير ر = رد_جافا("Runnable", دالة() {})\n')

    def test_sam_info_honest_in_interpreter(self):
        out = run_sahl(
            'اطبع معلومات_رد_جافا("java.util.Comparator")["سبب"]\n')
        self.assertIn("غير_متاح_في_المفسر", out)

    def test_semantic_literal_check(self):
        prog = load_source_program(
            'متغير ر = رد_جافا("Runnable", دالة() {})\n')
        errors = analyze(prog.stmts)
        self.assertTrue(any("اسم صنف جافا غلط" in str(e)
                            for e in errors))

    def test_codegen_mapping(self):
        java, _name, _perms = transpile(
            'تطبيق "س" { صفحة "ر" { زر "ب" { '
            'متغير م = رد_جافا("java.lang.Runnable", دالة() { اهتز(30) })\n'
            'متغير ع = معلومات_رد_جافا("java.util.Comparator") } } }',
            "com.x.y")
        self.assertIn("SahlJava.callback", java)
        self.assertIn("SahlJava.samInfo", java)


HARNESS = r'''
import com.sahl.runtime.SahlJava;
import com.sahl.runtime.SahlRT;
import java.util.*;

public class Harness {
    public static Comparator<Object> fieldCmp;
    static List<Object> list(Object... items) {
        return new ArrayList<>(Arrays.asList(items));
    }
    public static void main(String[] a) {
        // تحويل تلقائي: دالة سهل مكان Comparator في sort
        Object nums = SahlJava.construct("java.util.ArrayList", list());
        SahlJava.callInstance(nums, "add", list(3L));
        SahlJava.callInstance(nums, "add", list(1L));
        SahlJava.callInstance(nums, "add", list(2L));
        SahlRT.SahlFn cmp = args ->
            ((Number) args[0]).longValue()
            - ((Number) args[1]).longValue();
        SahlJava.callInstance(nums, "sort", list(cmp));
        System.out.println(SahlJava.callInstance(nums, "toString", list()));
        // رد صريح Runnable + تشغيله
        final long[] hits = {0};
        Object task = SahlJava.callback("java.lang.Runnable",
            (SahlRT.SahlFn) args -> { hits[0]++; return null; });
        SahlJava.callInstance(task, "run", list());
        System.out.println(hits[0]);
        System.out.println(SahlJava.typeName(task));
        System.out.println(SahlJava.isInstance(task, "java.lang.Runnable"));
        // معلومات SAM
        Map<?, ?> info = (Map<?, ?>) SahlJava.samInfo("java.util.Comparator");
        System.out.println(info.get("is_sam") + " " + info.get("method"));
        Map<?, ?> notSam = (Map<?, ?>) SahlJava.samInfo("java.util.Map");
        System.out.println(notSam.get("is_sam"));
        // غير SAM مرفوض
        try {
            SahlJava.callback("java.util.Map", cmp);
            System.out.println("FAIL-nonsam");
        } catch (RuntimeException e) { System.out.println("nonsam"); }
        // مش واجهة أصلاً مرفوض
        try {
            SahlJava.callback("java.lang.String", cmp);
            System.out.println("FAIL-class");
        } catch (RuntimeException e) { System.out.println("notiface"); }
        // راجع لا لدالة بدائية (compare بيرجع int)
        Object bad = SahlJava.callback("java.util.Comparator",
            (SahlRT.SahlFn) args -> null);
        try {
            ((Comparator) bad).compare(1L, 2L);
            System.out.println("FAIL-null");
        } catch (RuntimeException e) { System.out.println("nullprim"); }
        // حقل SAM بيتحول تلقائياً عند التعيين
        SahlJava.setField("Harness", "fieldCmp", cmp);
        System.out.println(fieldCmp.compare(5L, 2L) > 0);
        // هوية Proxy
        System.out.println(task.equals(task) + " "
            + task.toString().startsWith("رد_جافا("));
        // استثناء الدالة بيعدي زي ما هو
        Object boom = SahlJava.callback("java.lang.Runnable",
            (SahlRT.SahlFn) args -> {
                throw new IllegalStateException("بووم"); });
        try {
            ((Runnable) boom).run();
            System.out.println("FAIL-boom");
        } catch (IllegalStateException e) {
            System.out.println("boom:" + e.getMessage());
        }
    }
}
'''

STUB = """
package com.sahl.runtime;
public final class SahlRT {
    public interface SahlFn { Object call(Object... args); }
}
"""


class SamJvmTest(unittest.TestCase):
    def test_sam_real_jvm(self):
        javac = shutil.which("javac") or os.path.join(
            ROOT, ".toolchain", "jdk", "bin", "javac")
        java = shutil.which("java") or os.path.join(
            ROOT, ".toolchain", "jdk", "bin", "java")
        if not os.path.exists(javac):
            self.skipTest("مفيش JDK")
        with tempfile.TemporaryDirectory() as tmp:
            stub_dir = os.path.join(tmp, "com", "sahl", "runtime")
            os.makedirs(stub_dir)
            with open(os.path.join(stub_dir, "SahlRT.java"), "w",
                      encoding="utf-8") as f:
                f.write(STUB)
            harness = os.path.join(tmp, "Harness.java")
            with open(harness, "w", encoding="utf-8") as f:
                f.write(HARNESS)
            src = os.path.join(ROOT, "runtime", "com", "sahl",
                               "runtime", "SahlJava.java")
            subprocess.run([javac, "-encoding", "UTF-8", "-d", tmp,
                            src, os.path.join(stub_dir, "SahlRT.java"),
                            harness],
                           check=True, capture_output=True, text=True)
            out = subprocess.run([java, "-cp", tmp, "Harness"],
                                 check=True, capture_output=True,
                                 text=True).stdout
        self.assertEqual(out.strip().splitlines(), [
            "[1, 2, 3]", "1", "java.lang.Runnable", "true",
            "true compare", "false", "nonsam", "notiface",
            "nullprim", "true", "true true", "boom:بووم"])


class ReleaseMavenTest(unittest.TestCase):
    def test_r8_keep_lib_packages(self):
        rules = r8_keep_rules(
            "com.x.y", obfuscate=True,
            lib_packages=["androidx.room", "androidx.work"])
        self.assertIn("-keep class androidx.room.** { *; }", rules)
        self.assertIn("-dontwarn androidx.room.**", rules)
        self.assertIn("-keep class com.sahl.deps.** { *; }", rules)
        # التطبيق لسه بيتعتم (أعضاء بس محفوظة للانعكاس)
        self.assertIn("-keepclassmembers class com.x.y.**", rules)
        self.assertNotIn("-keep class com.x.y.**", rules)

    def test_r8_no_libs_unchanged_shape(self):
        rules = r8_keep_rules("com.x.y", obfuscate=False)
        self.assertIn("-keep class com.x.y.** { *; }", rules)

    def test_release_manifest_merged_lib_parts(self):
        xml = release_manifest(
            "com.x.y", "تطبيق", ["android.permission.VIBRATE"],
            "@drawable/ic_launcher", "1.0.0", 10000,
            extra_top_level='<uses-feature android:name="x" />',
            extra_app_children=(
                '<service android:name="androidx.work.impl.'
                'background.systemalarm.SystemAlarmService" />'))
        self.assertIn("SystemAlarmService", xml)
        self.assertIn("uses-feature", xml)
        self.assertIn('android:debuggable="false"', xml)
        self.assertIn('android:versionCode="10000"', xml)

    def test_build_release_fetch_offline_params(self):
        params = inspect.signature(build_release).parameters
        self.assertIn("fetch_deps", params)
        self.assertIn("offline", params)
        self.assertFalse(params["fetch_deps"].default)

    def test_release_no_longer_rejects_bridges(self):
        src = open(os.path.join(ROOT, "sahl_lang", "release.py"),
                   encoding="utf-8").read()
        self.assertNotIn("مش بيربط تبعيات لسه", src)
        self.assertIn("resolve_dependencies", src)
        self.assertIn("install_bridges", src)
        self.assertIn("_extract_aar", src)
        self.assertIn("_merge_library_manifests", src)

    def test_cli_release_flags(self):
        from sahl_lang.cli import main as cli_main
        out = io.StringIO()
        with self.assertRaises(SystemExit):
            with _redirect(out):
                cli_main(["release", "--help"])
        text = out.getvalue()
        self.assertIn("--fetch-deps", text)
        self.assertIn("--offline", text)


class _redirect:
    def __init__(self, buf):
        self.buf = buf

    def __enter__(self):
        self.old = sys.stdout
        sys.stdout = self.buf

    def __exit__(self, *exc):
        sys.stdout = self.old


class ShowcaseTest(unittest.TestCase):
    def test_wave33_showcase(self):
        base = os.path.join(ROOT, "examples", "wave33-showcase")
        cfg = json.load(open(os.path.join(base, "sahl.json"),
                             encoding="utf-8"))
        self.assertEqual(cfg["package"], "com.mostafa.wave33showcase")
        self.assertIn("androidx.room:room-runtime:2.8.5",
                      cfg["dependencies"])
        self.assertIn("androidx.work:work-runtime:2.12.0",
                      cfg["dependencies"])
        main = open(os.path.join(base, "src", "main.sahl"),
                    encoding="utf-8").read()
        for needle in ("قاعدة_روم", "عمل_وورك", "رد_جافا",
                       "معلومات_رد_جافا", '"sort"'):
            self.assertIn(needle, main)
        self.assertTrue(os.path.isfile(
            os.path.join(base, "sbom.cdx.json")))


if __name__ == "__main__":
    unittest.main(verbosity=1)
