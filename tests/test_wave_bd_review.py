#!/usr/bin/env python3
"""اختبارات موجة BD — مراجعة عدائية للمترجم/المفسر/الأمان:
اسم مجهول كان بيولد Java مكسور، دالة مدمجة كقيمة، تداخل عميق
بيوقع المترجم بـRecursionError، «None» في أخطاء عربية، تسريب
تمثيل بايثون لدالة مدمجة، وحقن/هروب في الحزم والتبعيات
والمانيفست والتصدير + تحقق موجة BB + تطابق JVM مضيف.
شغلها: python3 tests/test_wave_bd_review.py"""
import glob
import hashlib
import io
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.deps import (  # noqa: E402
    _HttpsOnlyRedirect, gradle_lines, maven_url, parse_dependencies,
    valid_coordinate, valid_repository_url)
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.packages import (  # noqa: E402
    add_package, publish_package, read_package)
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.project import export_project, manifest_xml  # noqa: E402


def run(src):
    out = io.StringIO()
    with redirect_stdout(io.StringIO()):
        Interpreter(out=out).run(src)
    return out.getvalue().splitlines()


class ParserErrorTest(unittest.TestCase):
    def test_eof_is_arabic_not_none(self):
        for src in ("اطبع (1", "اطبع 1 +", "@", "لو صح {"):
            with self.assertRaises(SahlError) as ctx:
                Parser(tokenize(src)).parse()
            self.assertNotIn("None", str(ctx.exception), src)
            self.assertIn("نهاية الملف", str(ctx.exception), src)

    def test_deep_nesting_sahl_error_not_recursion_crash(self):
        for src in ("اطبع " + "(" * 200 + "1" + ")" * 200,
                    "اطبع " + "[" * 100 + "]" * 100):
            with self.assertRaises(SahlError):
                transpile(src)
            with self.assertRaises(SahlError):
                run(src)


class UnknownNameCodegenTest(unittest.TestCase):
    def test_unknown_var_read_assign_function(self):
        for src in ("اطبع مجهول_تماما", "مجهول2 = 5",
                    "اطبع زق(1)", "تعداد لون { أحمر }\nاطبع أحمر",
                    'تطبيق "x" { زر "ز" { عداد = عداد + 1 } }'):
            with self.assertRaises(SahlError, msg=src) as ctx:
                transpile(src)
            self.assertIn("مش معرف", str(ctx.exception), src)

    def test_legit_forward_and_handler_refs_still_compile(self):
        for src in ("دالة ف() { رجع س }\nمتغير س = 9\nاطبع ف()",
                    "صنف أ { متغير س = 7\n دالة ف() { رجع س } }"
                    "\nاطبع أ().ف()",
                    'تطبيق "x" { بطاقة { زر "ز" '
                    "{ عداد = عداد + 1 } متغير عداد = 0 } }",
                    "كرر ع في [1, 2] { اطبع ع }"):
            java, _app, _perms = transpile(src)
            self.assertIn("MainActivity", java)

    def test_builtin_as_value(self):
        java, _app, _perms = transpile(
            'متغير د = طول\nاطبع د("أب")')
        self.assertIn("SahlRT.len", java)
        self.assertIn("SahlFn", java)
        java, _app, _perms = transpile("متغير د = جذر\nاطبع د(81)")
        self.assertIn("SahlRT.sqrt", java)
        # عدد قيم متغير: خطأ عربي صريح بدل Java مكسور
        with self.assertRaises(SahlError):
            transpile("اطبع اكبر")

    def test_builtin_print_no_python_repr(self):
        lines = run("اطبع طول")
        self.assertEqual(lines, ["<دالة مدمجة>"])
        self.assertNotIn("0x", lines[0])
        self.assertEqual(run('متغير د = طول\nاطبع د("أب")'), ["2"])


class PackageSecurityTest(unittest.TestCase):
    def _pkg(self, td, manifest, files):
        path = os.path.join(td, "x.sahlpkg")
        with zipfile.ZipFile(path, "w") as zf:
            for arc, data in files.items():
                zf.writestr(arc, data)
            zf.writestr("sahl-package.json", json.dumps(manifest))
        return path

    def _manifest(self, file_map, **kw):
        manifest = {
            "name": "lib", "version": "1.0.0", "entry": "main.sahl",
            "files": [{"path": arc,
                       "sha256": hashlib.sha256(data).hexdigest(),
                       "size": len(data)}
                      for arc, data in file_map.items()]}
        manifest.update(kw)
        return manifest

    def test_manifest_wrong_types_arabic_error(self):
        good = {"main.sahl": b"x=1"}
        with tempfile.TemporaryDirectory() as td:
            for kw in ({"name": 123}, {"version": 123},
                       {"files": 42}):
                path = self._pkg(td, self._manifest(good, **kw), good)
                with self.assertRaises(SahlError, msg=str(kw)):
                    read_package(path)

    def test_arc_file_dir_conflict_rejected(self):
        files = {"main.sahl": b"x", "a": b"y", "a/b.sahl": b"z"}
        with tempfile.TemporaryDirectory() as td:
            path = self._pkg(td, self._manifest(files), files)
            with self.assertRaises(SahlError):
                read_package(path)

    def test_publish_non_utf8_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            lib = os.path.join(td, "lib")
            os.makedirs(lib)
            with open(os.path.join(lib, "main.sahl"), "wb") as f:
                f.write(b"\xff\xfe\x00bad")
            with self.assertRaises(SahlError):
                publish_package(lib, out=os.path.join(td, "o.sahlpkg"))

    def test_libs_symlink_does_not_escape_project(self):
        good = {"main.sahl": b"x=1"}
        with tempfile.TemporaryDirectory() as td:
            proj = os.path.join(td, "proj")
            outside = os.path.join(td, "outside")
            os.makedirs(proj)
            os.makedirs(outside)
            os.symlink(outside, os.path.join(proj, "libs"))
            path = self._pkg(td, self._manifest(good), good)
            add_package(path, proj)
            self.assertFalse(
                os.path.exists(os.path.join(outside, "lib")))
            self.assertTrue(os.path.isfile(
                os.path.join(proj, "libs", "lib", "main.sahl")))


class DepsSecurityTest(unittest.TestCase):
    def test_license_wrong_type_no_crash(self):
        report = parse_dependencies({"dependencies": [
            {"name": "material", "version": "1.12.0",
             "license": 123}]})
        self.assertTrue(report.errors)

    def test_repository_url_validation(self):
        for bad in ('https://x.example/"\n evil',
                    "https://x.example/maven?x=1",
                    "https://user:pass@x.example/maven",
                    "https://x.example/maven#frag",
                    "https://", "http://x.example/maven"):
            self.assertFalse(valid_repository_url(bad), bad)
            report = parse_dependencies({"repositories": [bad]})
            self.assertTrue(report.errors, bad)
            self.assertEqual(report.repositories, [])
        self.assertTrue(valid_repository_url(
            "https://dl.google.com/dl/android/maven2"))

    def test_gradle_lines_escape_injection(self):
        report = parse_dependencies({"dependencies": [
            {"path": 'x")\nmaliciousCode() //', "name": "l"}]})
        lines = gradle_lines(report)
        self.assertEqual(len(lines), 1)
        self.assertNotIn("\n", lines[0])
        self.assertIn('\\"', lines[0])
        report = parse_dependencies({"dependencies": [
            {"git": "https://x.example/r.git\nmalicious()",
             "ref": "v1"}]})
        lines = gradle_lines(report)
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("//"))

    def test_coordinate_and_ext_validation(self):
        self.assertFalse(valid_coordinate("g", "a", "1.0", "../x"))
        self.assertFalse(valid_coordinate("..", "a", "1.0"))
        with self.assertRaises(SahlError):
            maven_url("https://r.example", "g", "a", "1.0",
                      "jar/../../x")

    def test_https_redirect_downgrade_rejected(self):
        handler = _HttpsOnlyRedirect()
        with self.assertRaises(SahlError):
            handler.redirect_request(
                None, None, 302, "Found", {},
                "http://evil.example/pkg.jar")


class ManifestExportTest(unittest.TestCase):
    def test_manifest_control_chars_and_quote_injection(self):
        xml = manifest_xml(
            "com.x.y", 'a\x00b" android:exported="true',
            ['x" /><uses-permission '
             'android:name="android.permission.SEND_SMS'])
        root = ET.fromstring(xml)  # لازم يكون well-formed
        perms = [e for e in root if "permission" in e.tag]
        self.assertEqual(len(perms), 1)

    def test_export_skips_symlinked_file(self):
        with tempfile.TemporaryDirectory() as td:
            proj = os.path.join(td, "proj")
            os.makedirs(os.path.join(proj, "src"))
            with open(os.path.join(proj, "sahl.json"), "w") as f:
                json.dump({"name": "x", "package": "com.x.y",
                           "entry": "src/main.sahl"}, f)
            with open(os.path.join(proj, "src", "main.sahl"),
                      "w", encoding="utf-8") as f:
                f.write('تطبيق "x" { عنوان "hi" }\n')
            secret = os.path.join(td, "secret.txt")
            with open(secret, "w") as f:
                f.write("SECRET-DATA")
            os.symlink(secret, os.path.join(proj, "src", "leak.txt"))
            out = os.path.join(td, "out.zip")
            with redirect_stdout(io.StringIO()):
                export_project(proj, out)
            with zipfile.ZipFile(out) as zf:
                self.assertNotIn("src/leak.txt", zf.namelist())
                for name in zf.namelist():
                    self.assertNotIn(b"SECRET-DATA", zf.read(name))

    def test_export_outside_import_rejected_no_partial_zip(self):
        with tempfile.TemporaryDirectory() as td:
            sub = os.path.join(td, "sub")
            os.makedirs(sub)
            with open(os.path.join(td, "outside.sahl"), "w",
                      encoding="utf-8") as f:
                f.write("متغير سر = 1\n")
            with open(os.path.join(sub, "main.sahl"), "w",
                      encoding="utf-8") as f:
                f.write('استورد "../outside.sahl"\nاطبع سر\n')
            out = os.path.join(td, "out.zip")
            with self.assertRaises(SahlError):
                export_project(os.path.join(sub, "main.sahl"), out)
            self.assertFalse(os.path.exists(out))


class WaveBBTest(unittest.TestCase):
    def test_bb_modules_parse_and_programs_run(self):
        with open(os.path.join(ROOT, "docs", "wave-bb-stdlib.md"),
                  encoding="utf-8") as f:
            doc = f.read()
        modules = sorted(set(re.findall(r"stdlib/([^\s`]+\.sahl)",
                                         doc)))
        self.assertEqual(len(modules), 35)
        for module in modules:
            path = os.path.join(ROOT, "stdlib", module)
            self.assertTrue(os.path.isfile(path), module)
            with open(path, encoding="utf-8") as f:
                Parser(tokenize(f.read())).parse()
        programs = sorted(glob.glob(os.path.join(
            ROOT, "examples", "programs-waveBB", "*.sahl")))
        self.assertEqual(len(programs), 175)
        interp = Interpreter(out=io.StringIO())
        for path in programs[::5]:  # أول برنامج من كل وحدة
            interp.out = io.StringIO()
            interp.run_file(path)
            self.assertTrue(interp.out.getvalue().strip(), path)


class FuzzSmokeTest(unittest.TestCase):
    def test_token_soup_no_python_crashes(self):
        tokens = ["متغير", "اطبع", "لو", "ولا", "كرر", "في", "دالة",
                  "رجع", "صح", "غلط", "فاضي", "صنف", "حاول", "امسك",
                  "س", "ق", "طول", "نص", "1", "0", '"أ"', "[", "]",
                  "{", "}", "(", ")", ",", ":", ".", "=", "==",
                  "<", "+", "-", "*", "/", "%", "**", "و", "او",
                  "مش", "\n", "استورد", "رياضيات"]
        rng = random.Random(20261224)
        interp = Interpreter(out=io.StringIO())
        for _ in range(400):
            src = " ".join(rng.choice(tokens)
                           for _ in range(rng.randint(1, 20)))
            interp.out = io.StringIO()
            try:
                interp.run(src)
            except SahlError:
                pass


MAIN_JAVA = r"""
import com.sahl.runtime.*;
import java.util.*;
public class Main {
    static String err(Runnable r) {
        try { r.run(); return "no-error"; }
        catch (RuntimeException e) { return e.getMessage(); }
    }
    public static void main(String[] args) {
        System.out.println(err(() -> SahlRT.pow(-8L, 1.0 / 3)));
        System.out.println(err(() -> SahlRT.pow(10L, 400L)));
        System.out.println(err(() -> SahlRT.shiftLeft(1L, -1L)));
        System.out.println(err(() -> SahlRT.bitAnd(5L, 3.5)));
        System.out.println(SahlRT.text(SahlRT.mod(-7L, 3L)));
        System.out.println(SahlRT.text(SahlRT.mod(7L, -3L)));
        System.out.println(SahlRT.text(SahlRT.idiv(-5L, 2L)));
        System.out.println(err(() -> SahlRT.map(true, 1L)));
    }
}
"""


class HostJvmTest(unittest.TestCase):
    def test_runtime_parity_and_generated_compiles(self):
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        android = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and os.path.isfile(android)):
            self.skipTest("no host JDK/android.jar")
        # مفسر: نفس العمليات ونفس الرسائل تقريباً
        self.assertEqual(run("اطبع -7 % 3\nاطبع 7 % -3\nاطبع -5 // 2"),
                         ["2", "-2", "-3"])
        with tempfile.TemporaryDirectory() as td:
            sources = []
            with open(os.path.join(td, "Main.java"), "w",
                      encoding="utf-8") as f:
                f.write(MAIN_JAVA)
            sources.append(os.path.join(td, "Main.java"))
            # كود مولد كان مكسور قبل موجة BD لازم يترجم دلوقتي
            cases = ['متغير د = طول\nاطبع د("أب")',
                     "متغير د = جذر\nاطبع د(81)",
                     "دالة ف() { رجع س }\nمتغير س = 9\nاطبع ف()"]
            for i, src in enumerate(cases):
                java, _app, _perms = transpile(
                    src, package=f"com.bd.c{i}")
                folder = os.path.join(td, f"c{i}")
                os.makedirs(folder)
                path = os.path.join(folder, "MainActivity.java")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(java)
                sources.append(path)
            runtime = sorted(glob.glob(os.path.join(
                ROOT, "runtime", "com", "sahl", "runtime", "*.java")))
            out = os.path.join(td, "out")
            proc = subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-cp", android, "-d", out] + runtime + sources,
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            proc = subprocess.run(
                [os.path.join(jdk, "java"), "-cp",
                 out + os.pathsep + android, "Main"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            lines = proc.stdout.splitlines()
            self.assertIn("أس كسري", lines[0])
            self.assertIn("كبير قوي", lines[1])
            self.assertIn("سالب", lines[2])
            self.assertIn("صحيحة بس", lines[3])
            self.assertEqual(lines[4:7], ["2", "-2", "-3"])
            self.assertIn("مفتاح القاموس", lines[7])


if __name__ == "__main__":
    unittest.main(verbosity=2)
