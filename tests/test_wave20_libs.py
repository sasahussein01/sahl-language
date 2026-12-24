"""اختبارات موجة 20 — مكتبات/تبعيات: presets workmanager/gecko
وتداخل جافا مكتوب النوع (SahlJava انعكاس حقيقي على JVM)."""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from sahl_lang import deps
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang.wave20_libs import (validate_class_name,
                                   validate_type_name)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_sahl(source):
    out = io.StringIO()
    Interpreter(out=out).run(source)
    return out.getvalue()


class PresetTest(unittest.TestCase):
    def test_workmanager_preset(self):
        cfg, added, already = deps.apply_preset({}, "workmanager")
        self.assertEqual(added, ["androidx.work:work-runtime:2.12.0"])
        self.assertEqual(already, [])
        cfg2, added2, already2 = deps.apply_preset(cfg, "work")
        self.assertEqual(added2, [])
        self.assertEqual(already2, added)

    def test_gecko_preset_config_merge(self):
        cfg, added, _ = deps.apply_preset(
            {"permissions": ["اهتزاز"]}, "gecko")
        self.assertEqual(
            added,
            ["org.mozilla.geckoview:geckoview-arm64-v8a:"
             "162.0.20261218144139"])
        self.assertEqual(cfg["abiFilters"], ["arm64-v8a"])
        self.assertEqual(cfg["permissions"], ["اهتزاز", "انترنت"])
        self.assertIn("https://maven.mozilla.org/maven2",
                      cfg["repositories"])

    def test_gecko_abi_conflict(self):
        with self.assertRaises(SahlError):
            deps.apply_preset({"abiFilters": ["x86_64"]}, "gecko")

    def test_preset_versions_match_bridges(self):
        from sahl_lang.androidx_bridges import WORK_VERSION
        self.assertIn(f"androidx.work:work-runtime:{WORK_VERSION}",
                      deps.PRESETS["workmanager"]["dependencies"])
        gecko = open(os.path.join(
            ROOT, "examples", "gecko-proof", "sahl.json"),
            encoding="utf-8").read()
        self.assertIn(deps.PRESETS["gecko"]["dependencies"][0], gecko)

    def test_all_presets_parse_clean(self):
        for name in deps.PRESETS:
            cfg, _, _ = deps.apply_preset({}, name)
            report = deps.parse_dependencies(cfg)
            self.assertEqual(report.errors, [], name)


class ValidateTest(unittest.TestCase):
    def test_class_names(self):
        self.assertEqual(validate_class_name("java.lang.Math"),
                         "java.lang.Math")
        for bad in ("Math", "java..Math", "", "9x.y", None):
            with self.assertRaises(SahlError):
                validate_class_name(bad)
        with self.assertRaises(SahlError):
            validate_class_name("java.lang.Runtime")

    def test_type_names(self):
        for ok in ("long", "java.lang.String[]", "نص", "int[]"):
            self.assertEqual(validate_type_name(ok), ok)
        with self.assertRaises(SahlError):
            validate_type_name("String")

    def test_interpreter_honest(self):
        out = run_sahl(
            'تطبيق "ت" {\n'
            '  متغير م = صنف_جافا("java.lang.Math")\n'
            '  اطبع جافا_نوع(م)\n'
            '  متغير ر = جافا_ثابت("java.lang.Math", "max", [3, 7])\n'
            '  اطبع ر["سبب"]\n'
            '}\n')
        self.assertIn("java.lang.Math", out)
        self.assertIn("غير_متاح_في_المفسر", out)

    def test_interpreter_rejects_bad(self):
        with self.assertRaises(SahlError):
            run_sahl('تطبيق "ت" { اطبع جافا_ثابت("Math", "max", [1]) }')
        with self.assertRaises(SahlError):
            run_sahl('تطبيق "ت" { اطبع جافا_ثابت_مكتوب('
                     '"java.lang.Math", "max", ["long"], [1, 2]) }')

    def test_semantic_literal_check(self):
        with self.assertRaises(SahlError):
            transpile('تطبيق "ت" { اطبع صنف_جافا("Math") }')
        with self.assertRaises(SahlError):
            transpile('تطبيق "ت" { اطبع جافا_ثابت_مكتوب('
                      '"java.lang.Math", "max", ["String"], [1]) }')

    def test_codegen_mapping(self):
        java, _, _ = transpile(
            'تطبيق "ت" {\n'
            '  اطبع جافا_ثابت_مكتوب("java.lang.Math", "max",'
            ' ["long", "long"], [3, 7])\n'
            '  اطبع كتالوج_جافا("java.lang.Math")\n'
            '}\n')
        self.assertIn("SahlJava.callStaticTyped", java)
        self.assertIn("SahlJava.catalog", java)
        self.assertIn("import com.sahl.runtime.SahlJava;", java)


HARNESS = r"""
import com.sahl.runtime.SahlJava;
import java.util.*;
public class Harness {
    static List<Object> list(Object... v) {
        return new ArrayList<>(Arrays.asList(v));
    }
    public static void main(String[] a) {
        System.out.println(SahlJava.callStaticTyped("java.lang.Math",
            "max", list("long", "long"), list(42L, 7L)));
        System.out.println(SahlJava.callStatic("java.lang.Math",
            "max", list(3L, 7L)));
        System.out.println(SahlJava.callStatic("java.lang.Math",
            "sqrt", list(144.0)));
        Object sb = SahlJava.construct("java.lang.StringBuilder",
            list("سهل"));
        SahlJava.callInstance(sb, "append", list(" مكتبات"));
        System.out.println(SahlJava.callInstance(sb, "toString", list()));
        System.out.println(SahlJava.typeName(sb));
        System.out.println(SahlJava.isInstance(sb,
            "java.lang.CharSequence"));
        System.out.println(SahlJava.getField("java.lang.Integer",
            "MAX_VALUE"));
        Object fmt = SahlJava.callStaticTyped("java.lang.String",
            "format", list("java.lang.String", "java.lang.Object[]"),
            list("%s-%d", list("x", 5L)));
        System.out.println(fmt);
        Map<?, ?> cat = (Map<?, ?>) SahlJava.catalog("java.lang.Math");
        System.out.println(((List<?>) cat.get("دوال")).size() > 10);
        try {
            SahlJava.callStatic("java.lang.Runtime", "getRuntime", list());
            System.out.println("DENIED-FAIL");
        } catch (RuntimeException e) { System.out.println("denied"); }
        try {
            SahlJava.callStatic("java.lang.Math", "nope", list());
            System.out.println("MISSING-FAIL");
        } catch (RuntimeException e) { System.out.println("missing"); }
        try {
            SahlJava.setField("java.lang.Integer", "MAX_VALUE", 1L);
            System.out.println("FINAL-FAIL");
        } catch (RuntimeException e) { System.out.println("final"); }
        Object arr = SahlJava.callStatic("java.util.Arrays", "asList",
            list(list("أ", "ب")));
        System.out.println(arr);
    }
}
"""


class JvmTest(unittest.TestCase):
    def test_sahljava_real_jvm(self):
        javac = shutil.which("javac") or os.path.join(
            ROOT, ".toolchain", "jdk", "bin", "javac")
        java = shutil.which("java") or os.path.join(
            ROOT, ".toolchain", "jdk", "bin", "java")
        if not os.path.exists(javac):
            self.skipTest("مفيش JDK")
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(
                ROOT, "runtime", "com", "sahl", "runtime",
                "SahlJava.java")
            harness = os.path.join(tmp, "Harness.java")
            with open(harness, "w", encoding="utf-8") as f:
                f.write(HARNESS)
            subprocess.run([javac, "-encoding", "UTF-8", "-d", tmp,
                            src, harness], check=True,
                           capture_output=True, text=True)
            out = subprocess.run([java, "-cp", tmp, "Harness"],
                                 check=True, capture_output=True,
                                 text=True).stdout
        lines = out.strip().splitlines()
        self.assertEqual(lines[0], "42")
        self.assertEqual(lines[1], "7")
        self.assertEqual(lines[2], "12.0")
        self.assertEqual(lines[3], "سهل مكتبات")
        self.assertEqual(lines[4], "java.lang.StringBuilder")
        self.assertEqual(lines[5], "true")
        self.assertEqual(lines[6], "2147483647")
        self.assertEqual(lines[7], "x-5")
        self.assertEqual(lines[8], "true")
        self.assertEqual(lines[9:], ["denied", "missing", "final",
                                     "[أ, ب]"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
