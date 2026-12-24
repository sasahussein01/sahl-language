"""اختبارات موجة 17 — أدوات وتجربة وكلاء (CLI/LSP/REPL/fmt/lint/
doctor/cache/registry/designer/agent pipeline)."""
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_cli(argv):
    from sahl_lang.cli import main
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class Wave17Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sahl17-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text):
        path = os.path.join(self.tmp, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path


class FormatterLintTest(Wave17Base):
    def test_formatter_wave17_operators(self):
        from sahl_lang.tools import format_source
        cases = {
            "متغير ع = شرط?1:2\n": "متغير ع = شرط ? 1 : 2\n",
            "دالة ف(أ،...باقي) { رجع [...باقي] }\n":
                "دالة ف(أ، ...باقي) { رجع [...باقي] }\n",
            "متغير س = 1 .. 5\nمتغير ص = 1 ..< 5\n":
                "متغير س = 1..5\nمتغير ص = 1..<5\n",
            "متغير ص = س ?. طول ?: 0\n": "متغير ص = س?.طول ?: 0\n",
            "متغير س = 2**3\n": "متغير س = 2 ** 3\n",
            "متغير س = ق[1: 3]\n": "متغير س = ق[1:3]\n",
            'متغير ق = {"أ":1،"ب":2}\n': 'متغير ق = {"أ": 1، "ب": 2}\n',
        }
        for src, expected in cases.items():
            formatted = format_source(src)
            self.assertEqual(formatted, expected, src)
            self.assertEqual(format_source(formatted), formatted)

    def test_lint_new_rules(self):
        from sahl_lang.tools import lint_source
        src = ("دالة ف(أ، ب) {\n    رجع أ\n    اطبع أ\n}\n"
               "لو صح { اطبع 1 }\n"
               "متغير س = 1 / 0\n"
               "متغير طول = 5\n"
               "متغير س = 2\n"
               "دالة فاضية() { }\n"
               "اطبع س\nاطبع طول\nاطبع ف(1، 2)\n")
        codes = {i.code for i in lint_source(src)}
        self.assertTrue({"S016", "S017", "S018", "S019", "S020",
                         "S021", "S022"} <= codes, codes)

    def test_lint_fix_and_config(self):
        from sahl_lang.tools import fix_source, lint_target
        text, codes = fix_source("\tمتغير س = 1   \n\n\n\n\nاطبع س")
        self.assertEqual(text, "    متغير س = 1\n\n\nاطبع س\n")
        self.assertTrue({"S002", "S003", "S005", "S006"} <= set(codes))
        # نص متعدد الأسطر مبيتلمسش
        src = 'متغير س = """\nسطر   \n"""\nاطبع س\n'
        self.assertEqual(fix_source(src)[0], src)
        proj = os.path.join(self.tmp, "proj")
        os.makedirs(proj)
        self.write("proj/sahl.json",
                   json.dumps({"lint": {"disable": ["S015"],
                                        "max_line": 200}}))
        self.write("proj/main.sahl", "اطبع " + "1 + " * 40 + "1\n")
        codes = {i.code for i in lint_target(proj)}
        self.assertNotIn("S015", codes)
        self.assertNotIn("S004", codes)

    def test_fmt_diff_cli_json(self):
        path = self.write("a.sahl", "متغير س=1\nاطبع س\n")
        code, out, _ = run_cli(["fmt", path, "--diff"])
        self.assertEqual(code, 1)
        self.assertIn("-متغير س=1", out)
        self.assertIn("+متغير س = 1", out)
        code, out, _ = run_cli(["fmt", path, "--check", "--json"])
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(out)["ok"])
        code, out, _ = run_cli(["lint", path, "--fix", "--json"])
        self.assertIn("issues", json.loads(out))


class CliJsonTest(Wave17Base):
    def test_check_doctor_test_tree_deps_json(self):
        from sahl_lang.scaffolder import create_project
        proj = create_project("jsonapp", template="app", parent=self.tmp)
        for argv in (["check", proj, "--json"],
                     ["doctor", proj, "--json"],
                     ["tree", proj, "--json"],
                     ["deps", proj, "--json"],
                     ["test", proj, "--json"]):
            code, out, err = run_cli(argv)
            report = json.loads(out)      # JSON نقي من غير خلط
            self.assertEqual(code, 0, (argv, out, err))
            self.assertTrue(report["ok"], (argv, report))
        code, out, _ = run_cli(["check", os.path.join(self.tmp, "nope"),
                                "--json"])
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(out)["ok"])

    def test_doctor_fix_creates_missing_only(self):
        proj = os.path.join(self.tmp, "broken")
        os.makedirs(os.path.join(proj, "src"))
        self.write("broken/src/main.sahl",
                   'تطبيق "كس" { صفحة "ر" { عنوان "س" } }\n')
        self.write("broken/README.md", "# بتاعي أنا\n")
        code, out, _ = run_cli(["doctor", proj, "--fix", "--json"])
        report = json.loads(out)
        self.assertIn("sahl.json", report["fixed"])
        self.assertIn("src/screens", report["fixed"])
        self.assertNotIn("README.md", report["fixed"])
        with open(os.path.join(proj, "README.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "# بتاعي أنا\n")
        # لسه ناقص ملفات سهل (أقل من 5) فـdoctor بيقولها صراحة
        self.assertFalse(report["ok"])

    def test_interpreter_help(self):
        from sahl_lang.cli import interpreter_main
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(interpreter_main(["sahl.py", "--help"]), 0)
        self.assertIn("REPL", out.getvalue())
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(interpreter_main(["sahl.py", "-e"]), 2)
            self.assertEqual(interpreter_main(["sahl.py", "--nope"]), 2)


class ReplTest(Wave17Base):
    def test_repl_commands_and_continuation(self):
        from sahl_lang.repl import SahlRepl
        repl = SahlRepl()
        self.assertEqual(repl.feed("متغير س = 1 +"), "")
        self.assertEqual(repl.feed("2"), "")
        self.assertEqual(repl.feed("س"), "3\n")
        self.assertEqual(repl.feed("_ + 10"), "13\n")
        self.assertEqual(repl.feed("النتيجة"), "13\n")
        self.assertIn("رقم", repl.feed(":type س"))
        self.assertIn("طول(قيمة)", repl.feed(":doc طول"))
        self.assertIn("طول", repl.feed(":complete طو"))
        self.assertIn("متغير س", repl.feed(":history"))
        self.assertIn("ملي ثانية", repl.feed(":time اطبع 1"))
        # إلغاء كتلة
        self.assertEqual(repl.feed("دالة ف(ن) {"), "")
        self.assertIn("اتلغت", repl.feed(":cancel"))
        self.assertEqual(repl.feed("1"), "1\n")
        # حفظ وتحميل
        saved = os.path.join(self.tmp, "session.sahl")
        self.assertIn("اتحفظ", repl.feed(f":save {saved}"))
        other = SahlRepl()
        self.assertIn("خطأ", other.feed(":load /nope/x.sahl"))
        path = self.write("lib.sahl", "متغير من_ملف = 7\n")
        other.feed(f":load {path}")
        self.assertEqual(other.feed("من_ملف"), "7\n")
        self.assertTrue(repl.completions("طو"))


class LspTest(Wave17Base):
    def _server(self):
        from sahl_lang.lsp import SahlLanguageServer
        srv = SahlLanguageServer()
        uri = "file:///tmp/w17.sahl"
        src = ("دالة ضعف(ن) {\n    رجع ن * 2\n}\n"
               "متغير س = ضعف(21)\nاطبع س\n")
        srv.handle({"id": 1, "method": "initialize", "params": {}})
        srv.handle({"method": "textDocument/didOpen", "params": {
            "textDocument": {"uri": uri, "text": src}}})
        return srv, uri

    def test_definition_references_rename_formatting(self):
        srv, uri = self._server()
        caps = srv.handle({"id": 9, "method": "initialize",
                           "params": {}})[0]["result"]["capabilities"]
        self.assertTrue(caps["definitionProvider"])
        self.assertTrue(caps["renameProvider"]["prepareProvider"])
        pos = {"textDocument": {"uri": uri},
               "position": {"line": 3, "character": 11}}
        definition = srv.handle({"id": 2, "method": "textDocument/definition",
                                 "params": pos})[0]["result"]
        self.assertEqual(definition[0]["range"]["start"]["line"], 0)
        refs = srv.handle({"id": 3, "method": "textDocument/references",
                           "params": dict(pos, context={
                               "includeDeclaration": True})})[0]["result"]
        self.assertEqual(len(refs), 2)
        prepared = srv.handle({"id": 4,
                               "method": "textDocument/prepareRename",
                               "params": pos})[0]["result"]
        self.assertEqual(prepared["start"]["line"], 3)
        renamed = srv.handle({"id": 5, "method": "textDocument/rename",
                              "params": dict(pos, newName="مضاعفة")})[0]
        edits = renamed["result"]["changes"][uri]
        self.assertEqual(len(edits), 2)
        self.assertTrue(all(e["newText"] == "مضاعفة" for e in edits))
        bad = srv.handle({"id": 6, "method": "textDocument/rename",
                          "params": dict(pos, newName="دالة")})[0]
        self.assertIn("error", bad)
        folding = srv.handle({"id": 7,
                              "method": "textDocument/foldingRange",
                              "params": {"textDocument": {"uri": uri}}})[0]
        self.assertEqual(folding["result"][0]["startLine"], 0)

    def test_incremental_change_and_formatting(self):
        srv, uri = self._server()
        # استبدال 21 بـ 5 بمدى تزايدي
        srv.handle({"method": "textDocument/didChange", "params": {
            "textDocument": {"uri": uri},
            "contentChanges": [{"range": {
                "start": {"line": 3, "character": 14},
                "end": {"line": 3, "character": 16}}, "text": "5"}]}})
        self.assertIn("ضعف(5)", srv.documents[uri])
        srv.handle({"method": "textDocument/didOpen", "params": {
            "textDocument": {"uri": uri, "text": "متغير س=1\nاطبع س\n"}}})
        edits = srv.handle({"id": 8, "method": "textDocument/formatting",
                            "params": {"textDocument": {"uri": uri},
                                       "options": {"tabSize": 4,
                                                   "insertSpaces": True}}
                            })[0]["result"]
        self.assertIn("متغير س = 1", edits[0]["newText"])
        # إكمال مفلتر بالبادئة المكتوبة
        srv.handle({"method": "textDocument/didOpen", "params": {
            "textDocument": {"uri": uri, "text": "طو\n"}}})
        items = srv.handle({"id": 10, "method": "textDocument/completion",
                            "params": {"textDocument": {"uri": uri},
                                       "position": {"line": 0,
                                                    "character": 2}}
                            })[0]["result"]
        self.assertTrue(items)
        self.assertTrue(all(i["label"].startswith("طو") for i in items))


class CacheTest(Wave17Base):
    def test_build_inputs_output_hash_status_prune(self):
        from sahl_lang.cache import BuildCache, target_sources
        proj = os.path.join(self.tmp, "app")
        self.write("app/src/main.sahl", 'تطبيق "س" { }\n')
        self.write("app/sahl.json", '{"name": "س"}\n')
        self.write("app/assets/images/hero.png", "fake-png-v1")
        self.write("app/libs/mylib/lib.sahl", "دالة مساعدة() { رجع 1 }\n")
        build_sources = target_sources(proj, "build")
        check_sources = target_sources(proj, "check")
        self.assertTrue(any(p.endswith("hero.png") for p in build_sources))
        self.assertFalse(any(p.endswith("hero.png") for p in check_sources))
        apk = self.write("app.apk", "apk-v1")
        cache = BuildCache(proj)
        cache.record("build", key="k", outputs=[apk])
        self.assertTrue(cache.plan("build", key="k", outputs=[apk])["fresh"])
        # تغيير أصل يبطل البناء
        self.write("app/assets/images/hero.png", "fake-png-v2-longer")
        plan = cache.plan("build", key="k", outputs=[apk])
        self.assertFalse(plan["fresh"])
        self.assertEqual(plan["code"], "sources_changed")
        cache.record("build", key="k", outputs=[apk])
        # تعديل المخرج نفسه يبطل التخطي
        self.write("app.apk", "apk-tampered")
        plan = cache.plan("build", key="k", outputs=[apk])
        self.assertEqual(plan["code"], "output_changed")
        status = cache.status()
        self.assertEqual(status["steps"][0]["step"], "build")
        self.assertEqual(cache.prune(max_age_days=-1), ["build"])
        code, out, _ = run_cli(["cache", "status", proj, "--json"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["ok"])


class RegistryTest(Wave17Base):
    def _package(self, name, version, body="دالة قيمة() { رجع 1 }\n"):
        from sahl_lang.packages import publish_package
        lib = os.path.join(self.tmp, f"{name}-{version}")
        os.makedirs(lib)
        with open(os.path.join(lib, "lib.sahl"), "w", encoding="utf-8") as f:
            f.write(body)
        out = os.path.join(self.tmp, f"{name}-{version}.sahlpkg")
        publish_package(lib, out=out, name=name, version=version,
                        entry="lib.sahl")
        return out

    def _index(self, entries):
        path = os.path.join(self.tmp, "registry.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"packages": entries}, f, ensure_ascii=False)
        return path

    def _entry(self, pkg_path, name, version, **extra):
        data = open(pkg_path, "rb").read()
        entry = {"name": name, "version": version,
                 "description": extra.pop("description", "حزمة اختبار"),
                 "url": os.path.basename(pkg_path),
                 "sha256": hashlib.sha256(data).hexdigest()}
        entry.update(extra)
        return entry

    def test_constraints_transitive_outdated_search(self):
        from sahl_lang.registry import RegistryClient, satisfies
        self.assertTrue(satisfies("1.5.0", "^1.2"))
        self.assertFalse(satisfies("2.0.0", "^1.2"))
        self.assertTrue(satisfies("1.2.9", "~1.2"))
        self.assertFalse(satisfies("1.3.0", "~1.2"))
        self.assertTrue(satisfies("1.9.0", ">=1.0 <2.0"))
        self.assertTrue(satisfies("1.7.0", "1.x"))
        base1 = self._package("base-lib", "1.0.0")
        base2 = self._package("base-lib", "1.5.0")
        base3 = self._package("base-lib", "2.0.0")
        top = self._package("top-lib", "1.0.0")
        index = self._index([
            self._entry(base1, "base-lib", "1.0.0"),
            self._entry(base2, "base-lib", "1.5.0",
                        description="خرائط وأماكن"),
            self._entry(base3, "base-lib", "2.0.0", yanked=True),
            self._entry(top, "top-lib", "1.0.0",
                        dependencies={"base-lib": "^1.0"}),
        ])
        proj = os.path.join(self.tmp, "proj")
        os.makedirs(proj)
        self.write("proj/sahl.json", '{"name": "proj", "packages": {}}\n')
        client = RegistryClient(index,
                                cache_dir=os.path.join(self.tmp, "cache"))
        # بحث عربي مطبّع (من غير همزة/تشكيل)
        self.assertEqual(client.search("خرايط")[0]["name"], "base-lib")
        # أحدث غير مسحوب = 1.5.0 مش 2.0.0 المسحوبة
        self.assertEqual(client.get("base-lib")["version"], "1.5.0")
        self.assertEqual(client.info("base-lib")["latest"], "1.5.0")
        added = client.add("top-lib@^1.0", project=proj)
        self.assertEqual(added["dependencies"],
                         [{"name": "base-lib", "version": "1.5.0"}])
        self.assertTrue(os.path.isfile(
            os.path.join(proj, "libs", "base-lib", "lib.sahl")))
        outdated = client.outdated(proj)
        self.assertEqual(outdated["outdated_count"], 0)
        # CLI info/outdated/add --json نقي
        code, out, _ = run_cli(["registry", "info", "base-lib",
                                "--index", index, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["latest"], "1.5.0")

    def test_dependency_cycle_and_conflict(self):
        from sahl_lang.errors import SahlError
        from sahl_lang.registry import RegistryClient
        a = self._package("a-lib", "1.0.0")
        b = self._package("b-lib", "1.0.0")
        index = self._index([
            self._entry(a, "a-lib", "1.0.0",
                        dependencies={"b-lib": "^1.0"}),
            self._entry(b, "b-lib", "1.0.0",
                        dependencies={"a-lib": "^1.0"}),
        ])
        client = RegistryClient(index,
                                cache_dir=os.path.join(self.tmp, "c2"))
        with self.assertRaises(SahlError):
            client.resolve_plan("a-lib")


class DesignerTest(Wave17Base):
    def test_wave15_components_and_multipage(self):
        from sahl_lang.designer import (COMPONENTS, export_design,
                                        generate_designer_html,
                                        validate_design)
        from sahl_lang.project import load_source_program
        from sahl_lang.semantic import analyze
        design = {"app_name": "اختبار", "pages": [
            {"name": "الرئيسية", "components": [
                {"type": "header", "label": "أهلا"}, {"type": "stat"},
                {"type": "segmented"}, {"type": "rating"},
                {"type": "empty"}]},
            {"name": "النموذج", "components": [
                {"type": "labeled_input"}, {"type": "dropdown"},
                {"type": "chips"}, {"type": "checkbox"},
                {"type": "slider"}, {"type": "stepper"}]}]}
        source = export_design(design)
        self.assertIn("شريط_تنقل", source)
        program = load_source_program(source)
        self.assertEqual([str(e) for e in analyze(program.stmts)], [])
        self.assertGreaterEqual(len(COMPONENTS), 20)
        html = generate_designer_html()
        self.assertIn("اختيار_مقسم", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        errors = validate_design([{"type": "nope"},
                                  {"type": "rating", "bogus": 1}])
        self.assertEqual(len(errors), 2)
        # CLI from-json متعدد الصفحات
        design_path = self.write("design.json", json.dumps(design,
                                                           ensure_ascii=False))
        out_path = os.path.join(self.tmp, "main.sahl")
        code, out, _ = run_cli(["designer", "--from-json", design_path,
                                "-o", out_path, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["pages"], 2)


class AgentPipelineTest(Wave17Base):
    def test_verify_fmt_and_pipeline_report_incremental(self):
        from sahl_lang.agent_tools import pipeline, png_dimensions, \
            tools_manifest, verify_project
        from sahl_lang.scaffolder import create_project
        proj = create_project("pipeapp", template="app", parent=self.tmp)
        report = verify_project(proj, fmt=True, lint=True)
        self.assertTrue(report["ok"], report)
        self.assertIn("fmt", [s["name"] for s in report["steps"]])
        apk = os.path.join(self.tmp, "pipe.apk")
        report_path = os.path.join(self.tmp, "report.json")
        first = pipeline(proj, out_apk=apk, incremental=True,
                         report_path=report_path)
        self.assertTrue(first["ok"], first)
        self.assertTrue(os.path.isfile(apk))
        self.assertEqual(len(first["apk_sha256"]), 64)
        with open(report_path, encoding="utf-8") as f:
            self.assertTrue(json.load(f)["ok"])
        second = pipeline(proj, out_apk=apk, incremental=True)
        self.assertTrue(second["ok"], second)
        build_steps = [s for s in second["steps"] if s["name"] == "build"]
        self.assertEqual(len(build_steps), 1)
        self.assertTrue(build_steps[0]["detail"]["cached"])
        # PNG dimensions
        png = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + \
            struct.pack(">II", 1080, 2400) + b"\x08\x06\x00\x00\x00"
        self.assertEqual(png_dimensions(png), (1080, 2400))
        self.assertIsNone(png_dimensions(b"not png"))
        names = {t["name"] for t in tools_manifest()["tools"]}
        self.assertTrue({"sahl_fmt", "sahl_lint", "sahl_cache",
                         "sahl_registry", "sahl_lsp"} <= names)


if __name__ == "__main__":
    unittest.main(verbosity=2)
