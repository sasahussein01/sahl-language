#!/usr/bin/env python3
"""اختبارات موجة D — مراجعة/أداء/أمان: تصادم أسماء Java وكلماتها
المحجوزة، حقن صلاحيات المانيفست، حدود الحزم/AAR (zip bomb)،
إحداثيات Maven المتعدية، XML آمن وخصائصه، بدائل يونيكود وعلامة
الدولار، أعداد حرفية ضخمة، let_multi في المشيات، بصمة المترجم
في كاش البناء، وكاشات مشي AST.
شغلها: python3 tests/test_wave_d_review.py"""
import glob
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang import SahlError  # noqa: E402
from sahl_lang.ast_utils import (child_blocks, stmt_exprs,  # noqa: E402
                                 walk_exprs, walk_stmts)
from sahl_lang.cache import BuildCache, compiler_fingerprint  # noqa: E402
from sahl_lang.codegen import java_ident, java_string, transpile  # noqa: E402
from sahl_lang.deps import (maven_url, parse_dependencies,  # noqa: E402
                            valid_coordinate, _cache_file)
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.packages import publish_package, read_package  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.project import (manifest_xml, normalize_permissions,  # noqa: E402
                               _extract_aar)
from sahl_lang.xml_safe import parse_xml_bytes  # noqa: E402


def run(src):
    out = io.StringIO()
    with redirect_stdout(io.StringIO()):
        Interpreter(out=out).run(src)
    return out.getvalue().splitlines()


class JavaIdentTest(unittest.TestCase):
    def test_hash_collision_pair_gets_distinct_names(self):
        # الزوج ده بيتصادم فعلاً على md5[:6] (v_89b21e)
        taken, used = {}, set()
        a = java_ident("متغير2767", taken, used)
        b = java_ident("متغير6286", taken, used)
        self.assertNotEqual(a, b)
        self.assertEqual(java_ident("متغير2767", taken, used), a)

    def test_ascii_name_colliding_with_hashed_name(self):
        taken, used = {}, set()
        arabic = java_ident("متغير2767", taken, used)
        ascii_name = java_ident(arabic, taken, used)
        self.assertNotEqual(ascii_name, arabic)
        taken2, used2 = {}, set()
        first = java_ident("v_89b21e", taken2, used2)
        second = java_ident("متغير2767", taken2, used2)
        self.assertEqual(first, "v_89b21e")
        self.assertNotEqual(second, first)

    def test_java_reserved_and_generated_names_renamed(self):
        for name in ("new", "int", "this", "super", "void", "true",
                     "_", "String", "savedInstanceState", "onCreate",
                     "toString", "__sahlCheckpoint"):
            taken, used = {}, set()
            self.assertNotEqual(java_ident(name, taken, used), name, name)
        taken, used = {}, set()
        self.assertEqual(java_ident("total", taken, used), "total")
        self.assertEqual(java_ident("x1", taken, used), "x1")

    def test_transpile_fields_unique(self):
        src = ("متغير new = 1\nمتغير String = 2\n"
               "متغير savedInstanceState = 3\n"
               "متغير متغير2767 = 4\nمتغير متغير6286 = 5\n"
               "متغير v_89b21e = 6\n"
               "اطبع new + String + savedInstanceState + متغير2767"
               " + متغير6286 + v_89b21e")
        self.assertEqual(run(src), ["21"])
        java, _app, _perms = transpile(src)
        fields = [ln.split()[2].rstrip(";") for ln in java.splitlines()
                  if ln.strip().startswith("private Object ")
                  and "//" in ln]
        self.assertEqual(len(fields), len(set(fields)), fields)
        self.assertNotIn("new", fields)
        self.assertNotIn("savedInstanceState", fields)

    def test_java_string_escapes_lone_surrogate(self):
        text = java_string("a\ud800b")
        text.encode("utf-8")  # مايقعش
        self.assertIn("\\ud800", text)


class PermissionInjectionTest(unittest.TestCase):
    EVIL = 'x"/><uses-permission android:name="android.permission.SEND_SMS'

    def test_codegen_rejects_injected_permission(self):
        with self.assertRaises(SahlError):
            transpile('تطبيق "x" { صلاحية "' +
                      self.EVIL.replace('"', '\\"') + '" }')

    def test_normalize_rejects_and_maps(self):
        with self.assertRaises(SahlError):
            normalize_permissions([self.EVIL])
        self.assertEqual(normalize_permissions(["انترنت"]),
                         ["android.permission.INTERNET"])
        self.assertEqual(
            normalize_permissions(["com.example.permission.CUSTOM"]),
            ["com.example.permission.CUSTOM"])

    def test_manifest_escapes_permission_attr(self):
        xml = manifest_xml("com.x.y", "app", ['a"/><evil/>'])
        self.assertIn("&quot;", xml)
        self.assertNotIn('"/><evil', xml)


class LexerEdgeTest(unittest.TestCase):
    def test_surrogate_pair_combined(self):
        self.assertEqual(run(r'اطبع طول("\ud83d\ude00")'), ["1"])
        self.assertEqual(run(r'اطبع "\ud83d\ude00"'), ["\U0001F600"])

    def test_lone_surrogate_rejected_as_sahl_error(self):
        for src in (r'اطبع "\ud800"', r'اطبع "\udc00"',
                    r'اطبع "\ud83dx"'):
            with self.assertRaises(SahlError, msg=src):
                run(src)

    def test_huge_int_literals_are_sahl_errors(self):
        for src in ("اطبع 0x" + "f" * 10000,
                    "اطبع 0b" + "1" * 10000,
                    "اطبع " + "9" * 10000):
            with self.assertRaises(SahlError, msg=src[:16]) as ctx:
                run(src)
            self.assertLess(len(str(ctx.exception)), 300)

    def test_literal_private_use_char_not_dollar(self):
        self.assertEqual(run('اطبع "\ue000"'), ["\ue000"])
        self.assertEqual(run(r'اطبع "\$"'), ["$"])
        self.assertEqual(
            run('متغير س = 5\nاطبع "\\$س $س \ue000"'), ["$س 5 \ue000"])


class AstWalkTest(unittest.TestCase):
    def test_let_multi_value_visible_to_walks(self):
        stmts = Parser(tokenize(
            "متغير [د] = [دالة(){ اطبع 1 }]")).parse()
        self.assertEqual([e[0] for e in stmt_exprs(stmts[0])], ["list"])
        self.assertEqual([s[0] for s in walk_stmts(stmts)],
                         ["let_multi", "print"])

    def test_walk_exprs_order_and_cache_isolation(self):
        stmts = Parser(tokenize("متغير ق = 1 + 2 * 3")).parse()
        expr = stmt_exprs(stmts[0])[0]
        kinds = [e[0] for e in walk_exprs(expr)]
        self.assertEqual(kinds, ["bin", "num", "bin", "num", "num"])
        self.assertEqual([e[0] for e in walk_exprs(expr)], kinds)
        # تعديل نتيجة stmt_exprs/child_blocks مايلوثش الكاش
        exprs = stmt_exprs(stmts[0])
        exprs.append(("num", 99, 1))
        self.assertEqual(len(stmt_exprs(stmts[0])), 1)
        blocks = child_blocks(stmts[0])
        blocks.append([])
        self.assertEqual(child_blocks(stmts[0]), [])


def make_pkg(path, files, manifest_files=None):
    manifest = {
        "name": "lib", "version": "1.0.0", "entry": "main.sahl",
        "files": manifest_files or [
            {"path": k, "sha256": hashlib.sha256(v).hexdigest(),
             "size": len(v)} for k, v in files.items()]}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in files.items():
            z.writestr(k, v)
        z.writestr("sahl-package.json", json.dumps(manifest))


class PackageSecurityTest(unittest.TestCase):
    def test_zip_bomb_file_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "bomb.sahlpkg")
            make_pkg(path, {"main.sahl": b"x" * (21 * 1024 * 1024)})
            with self.assertRaises(SahlError):
                read_package(path)

    def test_backslash_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "evil.sahlpkg")
            make_pkg(path, {"main.sahl": b"1", "..\\evil.sahl": b"2"})
            with self.assertRaises(SahlError):
                read_package(path)

    def test_duplicate_entries_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "dup.sahlpkg")
            data = b"1"
            manifest = {"name": "lib", "version": "1.0.0",
                        "entry": "main.sahl",
                        "files": [{"path": "main.sahl",
                                   "sha256": hashlib.sha256(data).hexdigest(),
                                   "size": 1}]}
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("main.sahl", data)
                z.writestr("main.sahl", data)
                z.writestr("sahl-package.json", json.dumps(manifest))
            with self.assertRaises(SahlError):
                read_package(path)

    def test_declared_size_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "size.sahlpkg")
            make_pkg(path, {"main.sahl": b"12345"},
                     manifest_files=[{
                         "path": "main.sahl",
                         "sha256": hashlib.sha256(b"12345").hexdigest(),
                         "size": 999}])
            with self.assertRaises(SahlError):
                read_package(path)

    def test_publish_skips_symlinked_files(self):
        with tempfile.TemporaryDirectory() as td:
            lib = os.path.join(td, "lib")
            os.makedirs(lib)
            with open(os.path.join(lib, "main.sahl"), "w",
                      encoding="utf-8") as f:
                f.write("دالة أ() { رجع 1 }")
            secret = os.path.join(td, "secret.txt")
            with open(secret, "w") as f:
                f.write("SECRET")
            try:
                os.symlink(secret, os.path.join(lib, "README.md"))
            except OSError:
                self.skipTest("no symlink support")
            _out, manifest = publish_package(
                lib, os.path.join(td, "o.sahlpkg"))
            self.assertEqual([f["path"] for f in manifest["files"]],
                             ["main.sahl"])

    def test_aar_declared_bomb_rejected_before_write(self):
        with tempfile.TemporaryDirectory() as td:
            aar = os.path.join(td, "x.aar")
            with zipfile.ZipFile(aar, "w", zipfile.ZIP_DEFLATED) as z:
                with z.open("classes.jar", "w") as f:
                    chunk = b"\0" * (1024 * 1024)
                    for _ in range(513):
                        f.write(chunk)
            dest = os.path.join(td, "dest")
            with self.assertRaises(SahlError):
                _extract_aar(aar, dest)
            self.assertFalse(os.path.exists(dest))


class DepsSecurityTest(unittest.TestCase):
    def test_dotdot_coordinate_rejected(self):
        report = parse_dependencies({"dependencies": ["..:..:1.0"]})
        self.assertTrue(report.errors)
        self.assertFalse(valid_coordinate("com.x", "..", "1.0"))
        self.assertFalse(valid_coordinate("..", "lib", "1.0"))
        self.assertFalse(valid_coordinate("com.x", "lib", "../1.0"))
        self.assertFalse(valid_coordinate(
            "com.x", "lib", "1.0", classifier="../../evil"))
        self.assertTrue(valid_coordinate(
            "com.google.android.material", "material", "1.12.0"))
        self.assertTrue(valid_coordinate(
            "org.mozilla.geckoview", "geckoview-arm64-v8a",
            "128.0.2024", classifier="sources"))

    def test_maven_url_and_cache_file_refuse_traversal(self):
        with self.assertRaises(SahlError):
            maven_url("https://repo.example/maven2", "..", "..", "1.0",
                      "aar")
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(SahlError):
                _cache_file(td, "com.x", "../../evil", "1.0", "aar")
            ok = _cache_file(td, "com.x", "lib", "1.0", "aar")
            self.assertTrue(ok.startswith(os.path.abspath(td) + os.sep))


class XmlSecurityTest(unittest.TestCase):
    def test_doctype_rejected(self):
        billion = (b'<?xml version="1.0"?><!DOCTYPE r '
                   b'[<!ENTITY a "xxxxxxxxxx">]><r>&a;</r>')
        with self.assertRaises(ValueError):
            parse_xml_bytes(billion)
        self.assertEqual(parse_xml_bytes("<r a='1'>x</r>".encode()).tag,
                         "r")

    def test_to_xml_attr_name_injection_rejected(self):
        src = ('استورد بيانات\nحاول { اطبع الى_xml({"الوسم": "أ", "الخصائص": '
               '{"x\\" onload=\\"evil": "1"}, "النص": "ن"}) } '
               'امسك e { اطبع e }')
        lines = run(src)
        self.assertIn("اسم خاصية XML غلط", lines[0])
        ok = run('استورد بيانات\nاطبع الى_xml({"الوسم": "أ", "الخصائص": '
                 '{"xmlns:android": "urn:x", "id": "1"}, "النص": "ن"})')
        self.assertIn('xmlns:android="urn:x"', ok[1])


class BuildCacheFingerprintTest(unittest.TestCase):
    def test_fingerprint_stable_and_invalidates(self):
        self.assertEqual(compiler_fingerprint(), compiler_fingerprint())
        self.assertEqual(len(compiler_fingerprint()), 64)
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "sahl.json"), "w") as f:
                f.write('{"name": "x", "entry": "src/main.sahl"}')
            os.makedirs(os.path.join(td, "src"))
            with open(os.path.join(td, "src", "main.sahl"), "w",
                      encoding="utf-8") as f:
                f.write("اطبع 1")
            apk = os.path.join(td, "app.apk")
            with open(apk, "wb") as f:
                f.write(b"apk")
            cache = BuildCache(td)
            cache.record("build", key="k", outputs=[apk])
            self.assertTrue(
                cache.plan("build", key="k", outputs=[apk])["fresh"])
            cache.data["steps"]["build"]["compiler_fingerprint"] = "0" * 64
            plan = cache.plan("build", key="k", outputs=[apk])
            self.assertFalse(plan["fresh"])
            self.assertEqual(plan["code"], "compiler_changed")


class HostJvmTest(unittest.TestCase):
    def test_generated_java_compiles_and_xml_attr_guard(self):
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        android = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and os.path.isfile(android)):
            self.skipTest("no host JDK/android.jar")
        src = ("متغير new = 1\nمتغير int = 2\nمتغير String = 3\n"
               "متغير savedInstanceState = 4\n"
               "متغير متغير2767 = 5\nمتغير متغير6286 = 6\n"
               "دالة onBackPressed() { رجع 7 }\n"
               "اطبع new + int + String + savedInstanceState"
               " + متغير2767 + متغير6286 + onBackPressed()")
        java, _app, _perms = transpile(src)
        with tempfile.TemporaryDirectory() as td:
            pkg_dir = os.path.join(td, "com", "mostafa", "sahlapp")
            os.makedirs(pkg_dir)
            with open(os.path.join(pkg_dir, "MainActivity.java"), "w",
                      encoding="utf-8") as f:
                f.write(java)
            with open(os.path.join(td, "Main.java"), "w",
                      encoding="utf-8") as f:
                f.write("""
import com.sahl.runtime.SahlStd;
import java.util.*;
public class Main {
    public static void main(String[] args) {
        Map<Object,Object> attrs = new LinkedHashMap<>();
        attrs.put("x\\" onload=\\"evil", "1");
        Map<Object,Object> node = new LinkedHashMap<>();
        node.put("الوسم", "أ"); node.put("الخصائص", attrs);
        node.put("النص", "ن");
        try { System.out.println(SahlStd.toXml(node)); }
        catch (RuntimeException e) { System.out.println(e.getMessage()); }
    }
}
""")
            runtime = sorted(glob.glob(os.path.join(
                ROOT, "runtime", "com", "sahl", "runtime", "*.java")))
            out = os.path.join(td, "out")
            proc = subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-cp", android, "-d", out] + runtime +
                [os.path.join(pkg_dir, "MainActivity.java"),
                 os.path.join(td, "Main.java")],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            proc = subprocess.run(
                [os.path.join(jdk, "java"), "-cp",
                 out + os.pathsep + android, "Main"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            self.assertIn("اسم خاصية XML غلط", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
