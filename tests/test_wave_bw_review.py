#!/usr/bin/env python3
"""اختبارات موجة BW — مراجعة تالتة فاز/أمان/تفاضلي:
إطارات LSP ورسائل MCP مشوهة كانت بتقتل الخادم، manifest حزمة
بأنواع/مسارات غير مطبعة كان TypeError أو فك نص حالة، ومقارنة/
مساواة Java كانت بترتب الأنواع المختلطة بصمت عكس المفسر.
شغلها: python3 tests/test_wave_bw_review.py"""
import hashlib
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.lsp import (  # noqa: E402
    SahlLanguageServer, apply_change, read_message, word_at)
from sahl_lang.mcp_server import McpServer  # noqa: E402
from sahl_lang.packages import add_package, read_package  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.tools import format_source  # noqa: E402


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue().strip()


class LspFuzzTest(unittest.TestCase):
    def test_bad_frames_do_not_crash(self):
        for raw in (b"Content-Length: nope\r\n\r\n{}",
                    b"Content-Length: 999999999\r\n\r\n{}",
                    b"Content-Length: -1\r\n\r\n",
                    b"garbage\r\n\r\n",
                    b"X: " + b"a" * 9000 + b"\r\n\r\n"):
            self.assertIsNone(read_message(io.BytesIO(raw)), raw[:30])
        for body in (b"xx", b"\xff\xff", b"[1,2]"):
            raw = b"Content-Length: %d\r\n\r\n" % len(body) + body
            msg = read_message(io.BytesIO(raw))
            out = SahlLanguageServer().handle(msg)
            self.assertIn("error", out[0])

    def test_malformed_messages_do_not_crash(self):
        server = SahlLanguageServer()
        server.handle({"method": "textDocument/didOpen", "params": {
            "textDocument": {"uri": "file:///x.sahl",
                             "text": "متغير س = 1\nاطبع س\n"}}})
        rng = random.Random(20261224)
        junk = [None, True, 0, 1.5, "نص", [], [1], {}, {"a": []}]
        methods = ["initialize", "textDocument/completion",
                   "textDocument/hover", "textDocument/didChange",
                   "textDocument/rename", "textDocument/formatting",
                   "textDocument/foldingRange", "unknown", 7, None]
        for _ in range(300):
            msg = {"id": rng.choice(junk),
                   "method": rng.choice(methods),
                   "params": rng.choice(junk + [{
                       "textDocument": rng.choice(junk + [
                           {"uri": "file:///x.sahl"}]),
                       "position": rng.choice(junk + [
                           {"line": rng.choice(junk),
                            "character": rng.choice(junk)}]),
                       "contentChanges": rng.choice(junk + [[
                           {"text": rng.choice(junk),
                            "range": rng.choice(junk)}]]),
                       "options": rng.choice(junk + [
                           {"tabSize": rng.choice(junk)}]),
                       "context": rng.choice(junk),
                       "newName": rng.choice(junk)}])}
            self.assertIsInstance(server.handle(msg), list)
        self.assertEqual(word_at("abc", "x", None), "")
        self.assertEqual(apply_change("abc", {"text": 1}), "")
        self.assertEqual(
            apply_change("abc", {"text": "ز", "range": {
                "start": {"line": "x"}, "end": {}}}), "زabc")


class McpFuzzTest(unittest.TestCase):
    def test_malformed_requests_and_oversize_line(self):
        server = McpServer(root=ROOT)
        for req in ([], "x", {"method": 7},
                    {"method": "initialize", "params": [1]},
                    {"method": "tools/call", "params": [1]},
                    {"method": "tools/call", "params": {
                        "name": "sahl_read_file",
                        "arguments": {"path": [".."]}}},
                    {"method": "prompts/get", "params": {
                        "name": "sahl_new_project", "arguments": [1]}},
                    {"method": "resources/read",
                     "params": {"uri": ["sahl://docs/x.md"]}}):
            self.assertIsInstance(server.handle(req), dict, req)
        stdin = io.StringIO("x" * (1024 * 1024 + 10) + "\n"
                            '{"jsonrpc":"2.0","id":1,"method":"ping"}\n')
        stdout = io.StringIO()
        server.serve(stdin=stdin, stdout=stdout)
        lines = [json.loads(x) for x in stdout.getvalue().splitlines()]
        self.assertEqual(lines[0]["error"]["code"], -32600)
        self.assertEqual(lines[1]["result"], {})


def _package(td, manifest, files):
    path = os.path.join(td, "x.sahlpkg")
    with zipfile.ZipFile(path, "w") as zf:
        for arc, data in files.items():
            zf.writestr(arc, data)
        zf.writestr("sahl-package.json", json.dumps(manifest))
    return path


class PackageFuzzTest(unittest.TestCase):
    def test_manifest_types_and_unnormalized_paths_rejected(self):
        data = b"print"
        digest = hashlib.sha256(data).hexdigest()
        base = {"name": "x", "version": "1.0.0", "entry": "main.sahl",
                "files": [{"path": "main.sahl", "sha256": digest,
                           "size": len(data)}]}
        cases = [
            ({**base, "entry": []}, {"main.sahl": data}),
            ({**base, "files": [{"path": [], "sha256": digest}]},
             {"main.sahl": data}),
            ({**base, "files": [{"path": "main.sahl", "sha256": 7}]},
             {"main.sahl": data}),
            ({**base, "files": [{"path": "main.sahl",
                                 "sha256": digest, "size": True}]},
             {"main.sahl": data}),
            ({**base, "entry": "./main.sahl",
              "files": [{"path": "./main.sahl", "sha256": digest}]},
             {"./main.sahl": data}),
            ({**base, "files": [
                {"path": "a/", "sha256": hashlib.sha256(b"").hexdigest()},
                *base["files"]]},
             {"a/": b"", "main.sahl": data}),
            ({**base, "entry": "a//main.sahl",
              "files": [{"path": "a//main.sahl", "sha256": digest}]},
             {"a//main.sahl": data}),
            ({**base, "entry": "a\\main.sahl",
              "files": [{"path": "a\\main.sahl", "sha256": digest}]},
             {"a\\main.sahl": data}),
        ]
        with tempfile.TemporaryDirectory() as td:
            for manifest, files in cases:
                with self.assertRaises(SahlError, msg=str(manifest)):
                    read_package(_package(td, manifest, files))

    def test_corrupt_member_and_bad_config_preserve_old_install(self):
        data = "اطبع 1\n".encode()
        manifest = {"name": "x", "version": "1.0.0",
                    "entry": "main.sahl",
                    "files": [{"path": "main.sahl",
                               "sha256": hashlib.sha256(data).hexdigest(),
                               "size": len(data)}]}
        with tempfile.TemporaryDirectory() as td:
            proj = os.path.join(td, "proj")
            os.makedirs(proj)
            with open(os.path.join(proj, "sahl.json"), "w") as f:
                f.write('{"name": "p"}')
            add_package(_package(td, manifest, {"main.sahl": data}), proj)
            installed = os.path.join(proj, "libs", "x", "main.sahl")
            # config تالف: يترفض قبل لمس النسخة المثبتة
            with open(os.path.join(proj, "sahl.json"), "wb") as f:
                f.write(b"\xff\xfe{")
            with self.assertRaises(SahlError):
                add_package(_package(td, manifest, {"main.sahl": data}),
                            proj)
            with open(installed, "rb") as f:
                self.assertEqual(f.read(), data)
            self.assertEqual(
                [n for n in os.listdir(os.path.join(proj, "libs"))
                 if n.startswith(".sahlpkg-")], [])
            # عضو zip تالف CRC: خطأ عربي مش BadZipFile إنجليزي
            path = os.path.join(td, "corrupt.sahlpkg")
            with zipfile.ZipFile(path, "w",
                                 zipfile.ZIP_STORED) as zf:
                zf.writestr("main.sahl", data)
                zf.writestr("sahl-package.json", json.dumps(manifest))
            with open(path, "rb") as f:
                raw = bytearray(f.read())
            raw[raw.index(data)] ^= 0xFF
            with open(path, "wb") as f:
                f.write(raw)
            with self.assertRaises(SahlError):
                read_package(path)


class DifferentialTest(unittest.TestCase):
    def test_interpreter_comparison_and_equality_baseline(self):
        self.assertEqual(run("اطبع [2] < [10]"), "صح")
        self.assertEqual(run("اطبع [1] == [1.0]"), "صح")
        self.assertEqual(run("اطبع [صح] == [1]"), "غلط")
        self.assertEqual(run("متغير س = صح\nاطبع س < 2"), "صح")
        for src in ("متغير س = 0\nمتغير ص = \"أ\"\nاطبع س < ص",
                    "اطبع فاضي < فاضي",
                    "اطبع {\"أ\": 1} < {\"أ\": 2}"):
            with self.assertRaises(SahlError, msg=src):
                run(src)

    def test_formatter_generated_snippets_idempotent(self):
        rng = random.Random(99)
        for i in range(200):
            src = (f"دالة ف{i}(س) {{\nرجع س*{rng.randint(2, 9)}+"
                   f"{rng.randint(0, 9)}\n}}\n"
                   f"متغير ق=[{rng.randint(0, 9)},{rng.randint(0, 9)}]\n"
                   f"اطبع ف{i}(ق[0]) # تعليق\n")
            once = format_source(src)
            Parser(tokenize(once)).parse()
            self.assertEqual(format_source(once), once)

    def test_java_runtime_matches_interpreter(self):
        javac = os.path.join(ROOT, ".toolchain/jdk/bin/javac")
        java = os.path.join(ROOT, ".toolchain/jdk/bin/java")
        android = os.path.join(
            ROOT, ".toolchain/android-sdk/platforms/android-34/android.jar")
        if not all(os.path.exists(p) for p in (javac, java, android)):
            self.skipTest("JDK/android.jar مش موجودين")
        main = r'''
import com.sahl.runtime.SahlRT;
import java.util.*;
public class MainBW {
    static void cmp(String n, Object a, Object b, String op) {
        try { System.out.println(n + "=" + SahlRT.cmpOp(a, b, op)); }
        catch (RuntimeException e) {
            System.out.println(n + "!" + e.getMessage()); }
    }
    public static void main(String[] args) {
        System.out.println("listEq=" + SahlRT.eq(
            Arrays.asList(1L), Arrays.asList(1.0)));
        System.out.println("boolEq=" + SahlRT.eq(
            Arrays.asList(true), Arrays.asList(1L)));
        Map<Object,Object> m1 = new LinkedHashMap<>();
        Map<Object,Object> m2 = new LinkedHashMap<>();
        m1.put("أ", 1L); m2.put("أ", 1.0);
        System.out.println("mapEq=" + SahlRT.eq(m1, m2));
        List<Object> self1 = new ArrayList<>(), self2 = new ArrayList<>();
        self1.add(self1); self2.add(self2);
        System.out.println("selfEq=" + SahlRT.eq(self1, self2));
        System.out.println("nanEq=" + SahlRT.eq(Double.NaN, Double.NaN));
        cmp("listLt", Arrays.asList(2L), Arrays.asList(10L), "<");
        cmp("boolLt", true, 2L, "<");
        cmp("mixed", 0L, "أ", "<");
        cmp("nulls", null, null, "<");
        cmp("maps", m1, m2, "<");
        cmp("nanLt", Double.NaN, 1L, "<");
        cmp("nanList", Arrays.asList(Double.NaN),
            Arrays.asList(1L), ">");
    }
}
'''
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "MainBW.java"), "w",
                      encoding="utf-8") as f:
                f.write(main)
            stub = os.path.join(td, "com/sahl/runtime")
            os.makedirs(stub)
            with open(os.path.join(stub, "SahlSecurityConfig.java"),
                      "w") as f:
                f.write("package com.sahl.runtime;\n"
                        "public final class SahlSecurityConfig {"
                        " public static final String[][] PINS ="
                        " new String[0][]; }\n")
            runtime = os.path.join(ROOT, "runtime/com/sahl/runtime")
            comp = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android, "-d", td,
                 os.path.join(runtime, "SahlRT.java"),
                 os.path.join(runtime, "SahlSecure.java"),
                 os.path.join(stub, "SahlSecurityConfig.java"),
                 os.path.join(td, "MainBW.java")],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            out = subprocess.run(
                [java, "-cp", td + os.pathsep + android, "MainBW"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
        lines = dict(
            line.split("=", 1) if "=" in line else line.split("!", 1)
            for line in out.stdout.strip().splitlines())
        self.assertEqual(lines["listEq"], "true")
        self.assertEqual(lines["boolEq"], "false")
        self.assertEqual(lines["mapEq"], "true")
        self.assertEqual(lines["selfEq"], "true")
        self.assertEqual(lines["nanEq"], "false")
        self.assertEqual(lines["listLt"], "true")
        self.assertEqual(lines["boolLt"], "true")
        self.assertIn("مش قادر أعمل", lines["mixed"])
        self.assertIn("مش قادر أعمل", lines["nulls"])
        self.assertIn("مش قادر أعمل", lines["maps"])
        self.assertEqual(lines["nanLt"], "false")
        self.assertEqual(lines["nanList"], "false")


if __name__ == "__main__":
    unittest.main(verbosity=2)
