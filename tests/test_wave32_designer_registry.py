#!/usr/bin/env python3
"""اختبارات موجة 32 — مصمم متعدد الصفحات (تبويبات/أيقونات/تحقق/
تصدير JS=Python) + توقيع ناشر Ed25519 للسجل (keygen/sign/verify/
ثقة/رفض عبث) + برهان wave32-showcase وفهرس registry-demo الموقّع.
شغلها: python3 tests/test_wave32_designer_registry.py"""
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang import signing  # noqa: E402
from sahl_lang.cli import main as cli_main  # noqa: E402
from sahl_lang.designer import (  # noqa: E402
    default_design, export_design, generate_designer_html,
    normalize_design, validate_design_document)
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.packages import publish_package  # noqa: E402
from sahl_lang.project import load_source_program  # noqa: E402
from sahl_lang.registry import (  # noqa: E402
    RegistryClient, entry_payload, load_key_file, load_trusted_key,
    sign_entry, verify_entry, write_key_file)
from sahl_lang.semantic import analyze  # noqa: E402

SEED = bytes(range(32))          # بذرة اختبار معروفة، مش مفتاح حقيقي
PUB_HEX = ("03a107bff3ce10be1d70dd18e74bc09967e4d6309ba50d5f1ddc"
           "8664125531b8")
SIG_HELLO = ("292dfcf419c172509014f68878a43ee6e3420e709b081b62001"
             "e94a5a0c09e4b7e9022eec77765eadf52c0b0115d9466a1ecdb2ca6"
             "f6e6275fc5dbd8e9f5820f")


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli_main(argv)
    return code, out.getvalue(), err.getvalue()


class SigningTest(unittest.TestCase):
    def test_known_answer_openssl_verified(self):
        # نفس القيم اللي openssl pkeyutl طلعها لنفس البذرة/الرسالة
        self.assertEqual(signing.to_hex(signing.public_key(SEED)),
                         PUB_HEX)
        self.assertEqual(
            signing.to_hex(signing.sign(SEED, b"hello sahl")),
            SIG_HELLO)
        self.assertTrue(signing.verify(
            bytes.fromhex(PUB_HEX), b"hello sahl",
            bytes.fromhex(SIG_HELLO)))

    def test_roundtrip_and_tamper(self):
        seed = signing.generate_seed()
        pub = signing.public_key(seed)
        sig = signing.sign(seed, "رسالة".encode("utf-8"))
        self.assertTrue(signing.verify(pub, "رسالة".encode(), sig))
        self.assertFalse(signing.verify(pub, b"other", sig))
        bad = bytearray(sig)
        bad[10] ^= 1
        self.assertFalse(signing.verify(pub, "رسالة".encode(),
                                        bytes(bad)))
        other_pub = signing.public_key(signing.generate_seed())
        self.assertFalse(signing.verify(other_pub,
                                        "رسالة".encode(), sig))

    def test_rejects_malformed_and_small_order(self):
        pub = signing.public_key(SEED)
        sig = signing.sign(SEED, b"x")
        self.assertFalse(signing.verify(b"short", b"x", sig))
        self.assertFalse(signing.verify(pub, b"x", b"short"))
        identity = bytes([1]) + bytes(31)   # نقطة الهوية، ترتيب صغير
        self.assertFalse(signing.verify(identity, b"x", sig))
        s_too_big = sig[:32] + (2 ** 253).to_bytes(32, "little")
        self.assertFalse(signing.verify(pub, b"x", s_too_big))
        with self.assertRaises(ValueError):
            signing.public_key(b"short")

    def test_fingerprint_and_hex(self):
        pub = signing.public_key(SEED)
        self.assertEqual(len(signing.fingerprint(pub)), 16)
        self.assertTrue(signing.key_id(pub).startswith("ed25519:"))
        with self.assertRaises(ValueError):
            signing.from_hex("zz", 32)
        with self.assertRaises(ValueError):
            signing.from_hex("abcd", 32)


def make_entry(**over):
    entry = {"name": "lib", "version": "1.0.0", "url": "lib.sahlpkg",
             "sha256": "a" * 64, "description": "وصف",
             "dependencies": {"dep": "^1.0"}}
    entry.update(over)
    return entry


class RegistrySigningTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def write_index(self, entries, name="registry.json"):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"packages": entries}, f, ensure_ascii=False)
        return path

    def test_sign_verify_and_payload_binding(self):
        entry = make_entry()
        sign_entry(entry, SEED)
        status = verify_entry(entry)
        self.assertTrue(status["signed"] and status["valid"])
        self.assertEqual(status["public_key"], PUB_HEX)
        # الوصف عرض بس: تغييره مبيبطلش التوقيع
        self.assertTrue(verify_entry(
            dict(entry, description="وصف تاني"))["valid"])
        # أي حقل موقّع يتغير = عبث
        for over in ({"sha256": "b" * 64}, {"url": "evil.sahlpkg"},
                     {"version": "1.0.1"}, {"name": "other"},
                     {"dependencies": {}}, {"yanked": True},
                     {"deprecated": "مهجورة"}):
            self.assertFalse(verify_entry(dict(entry, **over))["valid"],
                             over)
        self.assertFalse(verify_entry(make_entry())["signed"])
        # الحمولة حتمية ومستقلة عن ترتيب المفاتيح
        shuffled = dict(reversed(list(make_entry().items())))
        self.assertEqual(entry_payload(make_entry()),
                         entry_payload(shuffled))

    def test_shorthand_and_malformed_signature(self):
        entry = make_entry()
        sig = sign_entry(entry, SEED)
        short = make_entry(signature=sig["signature"], signer=PUB_HEX)
        self.assertTrue(verify_entry(short)["valid"])
        for bad in ({"alg": "rsa", "public_key": PUB_HEX,
                     "signature": sig["signature"]},
                    {"alg": "ed25519", "public_key": "zz",
                     "signature": sig["signature"]},
                    {"alg": "ed25519", "public_key": PUB_HEX,
                     "signature": "abcd"}):
            status = verify_entry(make_entry(signature=bad))
            self.assertTrue(status["signed"])
            self.assertFalse(status["valid"], bad)

    def test_client_trust_policy(self):
        signed = make_entry()
        sign_entry(signed, SEED)
        index = self.write_index([signed])
        client = RegistryClient(index, cache_dir=self.tmp,
                                trusted_keys=[PUB_HEX],
                                require_signed=True)
        entry = client.entries()[0]
        self.assertTrue(entry["trusted"])
        self.assertEqual(entry["signer_fingerprint"],
                         signing.fingerprint(bytes.fromhex(PUB_HEX)))
        # مفتاح موثوق غلط + اشتراط = رفض
        with self.assertRaises(SahlError):
            RegistryClient(index, cache_dir=self.tmp,
                           trusted_keys=["00" * 32],
                           require_signed=True).entries()
        # غير موثوق من غير اشتراط = تحذير صريح، مش رفض صامت
        client = RegistryClient(index, cache_dir=self.tmp,
                                trusted_keys=["00" * 32])
        self.assertFalse(client.entries()[0]["trusted"])
        self.assertTrue(client.warnings)
        # غير موقع + اشتراط = رفض؛ من غير اشتراط بيعدي (توافق خلفي)
        unsigned = self.write_index([make_entry()], "unsigned.json")
        with self.assertRaises(SahlError):
            RegistryClient(unsigned, cache_dir=self.tmp,
                           require_signed=True).entries()
        self.assertFalse(RegistryClient(
            unsigned, cache_dir=self.tmp).entries()[0]["signed"])

    def test_invalid_signature_rejected_without_trust_config(self):
        entry = make_entry()
        sign_entry(entry, SEED)
        entry["sha256"] = "b" * 64          # عبث بعد التوقيع
        index = self.write_index([entry])
        with self.assertRaises(SahlError):
            RegistryClient(index, cache_dir=self.tmp).entries()
        # وضع verify غير الصارم بيميز بدل ما يوقع القراءة
        client = RegistryClient(index, cache_dir=self.tmp,
                                strict_signatures=False)
        self.assertFalse(client.entries()[0]["signature_valid"])

    def test_key_file_permissions_and_no_overwrite(self):
        path = os.path.join(self.tmp, "key.json")
        info = write_key_file(path, seed=SEED)
        self.assertEqual(info["public_key"], PUB_HEX)
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        self.assertEqual(load_key_file(path), SEED)
        with self.assertRaises(SahlError):
            write_key_file(path)
        write_key_file(path, seed=SEED, force=True)
        self.assertEqual(load_trusted_key(PUB_HEX), PUB_HEX)
        self.assertEqual(load_trusted_key(path), PUB_HEX)
        with self.assertRaises(SahlError):
            load_trusted_key("not-a-key")

    def test_cli_keygen_sign_verify(self):
        key = os.path.join(self.tmp, "key.json")
        code, out, _ = run_cli(["registry", "keygen", "-o", key,
                                "--json"])
        self.assertEqual(code, 0)
        report = json.loads(out)
        self.assertNotIn("seed", out)       # الخاص مبيتطبعش أبداً
        index = self.write_index([make_entry()])
        code, out, _ = run_cli(["registry", "verify", "--index", index,
                                "--require-signed", "--json"])
        self.assertEqual(code, 1)           # غير موقعة + اشتراط
        self.assertEqual(json.loads(out)["bad_count"], 1)
        code, out, _ = run_cli(["registry", "sign", "--index", index,
                                "--key", key, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["count"], 1)
        code, out, _ = run_cli(
            ["registry", "verify", "--index", index,
             "--trusted-key", report["public_key"],
             "--require-signed", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["packages"][0]["state"],
                         "موقعة موثوقة")
        # توقيع فهرس بعيد مرفوض (كود خروج غير صفري من CLI)
        code, _out, err = run_cli(
            ["registry", "sign",
             "--index", "https://example.com/registry.json",
             "--key", key])
        self.assertNotEqual(code, 0)

    def test_signed_install_records_signer(self):
        lib = os.path.join(self.tmp, "lib-src")
        os.makedirs(lib)
        with open(os.path.join(lib, "main.sahl"), "w",
                  encoding="utf-8") as f:
            f.write('دالة تحية() { رجع "أهلا" }\n')
        pkg = os.path.join(self.tmp, "lib-1.0.0.sahlpkg")
        publish_package(lib, pkg, name="lib", version="1.0.0")
        sha = hashlib.sha256(open(pkg, "rb").read()).hexdigest()
        entry = make_entry(url="lib-1.0.0.sahlpkg", sha256=sha,
                           dependencies={})
        sign_entry(entry, SEED)
        index = self.write_index([entry])
        project = os.path.join(self.tmp, "app")
        os.makedirs(project)
        with open(os.path.join(project, "sahl.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"name": "app"}, f)
        client = RegistryClient(index, cache_dir=self.tmp,
                                trusted_keys=[PUB_HEX],
                                require_signed=True)
        added = client.add("lib", project=project)
        self.assertTrue(added["signed"] and added["trusted"])
        config = json.load(open(os.path.join(project, "sahl.json"),
                                encoding="utf-8"))
        record = config["packages"]["lib"]
        self.assertEqual(record["signer_public_key"], PUB_HEX)
        self.assertTrue(os.path.isfile(
            os.path.join(project, "libs", "lib", "main.sahl")))

    def test_shipped_demo_index_verifies_and_installs(self):
        demo = os.path.join(ROOT, "examples", "wave32-showcase",
                            "registry-demo")
        code, out, _ = run_cli(
            ["registry", "verify",
             "--index", os.path.join(demo, "registry.json"),
             "--trusted-key",
             os.path.join(demo, "publisher-public-key.json"),
             "--require-signed", "--json"])
        self.assertEqual(code, 0, out)
        # مفيش مفتاح خاص مشحون في المثال
        for name in os.listdir(demo):
            if name.endswith(".json"):
                text = open(os.path.join(demo, name),
                            encoding="utf-8").read()
                self.assertNotIn("seed", text, name)


class DesignerMultiPageTest(unittest.TestCase):
    def test_validate_document_errors(self):
        design = {"pages": [
            {"name": "أ", "icon": "BAD ICON",
             "components": [{"type": "nope"}], "bogus": 1},
            {"name": "أ", "components": []},
            {"name": "", "components": []}]}
        errors = validate_design_document(design)
        messages = "؛ ".join(e["error"] for e in errors)
        for needle in ("أيقونة", "مش معروف", "مكرر", "من غير اسم"):
            self.assertIn(needle, messages)
        too_many = {"pages": [{"name": f"صفحة {i}", "components": []}
                              for i in range(21)]}
        self.assertTrue(any("20" in e["error"] for e in
                            validate_design_document(too_many)))
        self.assertEqual(validate_design_document(
            default_design("ت", 3)), [])
        with self.assertRaises(SahlError):
            export_design(design)

    def test_normalize_legacy_formats(self):
        for design in ([{"type": "title", "label": "x"}],
                       {"components": [{"type": "title"}]},
                       {"app_name": "ت", "pages": [
                           {"name": "رئيسية", "components": []}]}):
            normalized = normalize_design(design)
            self.assertEqual(len(normalized["pages"]), 1)
            self.assertEqual(normalized["pages"][0]["icon"], "home")

    def test_export_icons_nav_and_semantic(self):
        source = export_design(default_design("تجربة", 3))
        for needle in ('صفحة "الرئيسية"', 'صفحة "إحصائيات"',
                       'عنصر_تنقل "إحصائيات" ايقونة "bar_chart"',
                       'عنصر_تنقل "إعدادات" ايقونة "settings"',
                       "شريط_تنقل"):
            self.assertIn(needle, source)
        program = load_source_program(source)
        self.assertEqual([str(e) for e in analyze(program.stmts)], [])

    def test_export_over_five_pages_keeps_all_with_note(self):
        design = {"app_name": "كبير", "pages": [
            {"name": f"صفحة {i}", "icon": "home",
             "components": [{"type": "title", "label": f"عنوان {i}"}]}
            for i in range(1, 8)]}
        source = export_design(design)
        self.assertEqual(source.count("صفحة \""), 7)
        self.assertEqual(source.count("عنصر_تنقل"), 5)
        self.assertIn("بره شريط التنقل", source)
        self.assertIn("صفحة 7", source)
        program = load_source_program(source)
        self.assertEqual([str(e) for e in analyze(program.stmts)], [])

    def test_html_page_controls_standalone(self):
        page = generate_designer_html("تجربة", starter_pages=3)
        for needle in ('id="pageTabs"', 'id="addPage"',
                       'id="duplicatePage"', 'id="deletePage"',
                       'id="pageName"', 'id="pageIcon"',
                       "uniquePageName", "إحصائيات", "إعدادات",
                       "شريط_تنقل", "عنصر_تنقل"):
            self.assertIn(needle, page)
        self.assertNotIn("http://", page)
        self.assertNotIn("https://", page)
        self.assertNotIn("<script src", page)

    def test_js_export_matches_python(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node مش موجود لفحص تصدير JS")
        page = generate_designer_html("تجربة", starter_pages=3)
        script = re.search(r"<script>(.*)</script>", page, re.S).group(1)
        harness = """
const elems = {};
function mkEl(){ return {children:[], style:{}, dataset:{},
  classList:{add(){},remove(){}},
  appendChild(c){this.children.push(c); return c;},
  append(...c){this.children.push(...c);},
  addEventListener(){}, querySelector(){return mkEl();},
  set innerHTML(v){this._h=v; if(!v) this.children=[];},
  get innerHTML(){return this._h||"";},
  textContent:"", value:"", className:""}; }
global.document = { getElementById(id){ return elems[id] ??= mkEl(); },
  createElement(){ return mkEl(); }, activeElement:null };
elems.appName = mkEl(); elems.appName.value = "تجربة";
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "harness.js")
            with open(path, "w", encoding="utf-8") as f:
                f.write(harness + script +
                        "\nconsole.log(exportSahl());\n")
            result = subprocess.run([node, path], capture_output=True,
                                    text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(),
                         export_design(default_design("تجربة", 3)).strip())

    def test_cli_validate_and_starter_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "design.json")
            with open(good, "w", encoding="utf-8") as f:
                json.dump(default_design("ت", 3), f, ensure_ascii=False)
            code, out, _ = run_cli(["designer", "--validate", good,
                                    "--json"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["pages"], 3)
            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w", encoding="utf-8") as f:
                json.dump({"pages": [{"name": "أ"}, {"name": "أ"}]}, f,
                          ensure_ascii=False)
            code, out, _ = run_cli(["designer", "--validate", bad,
                                    "--json"])
            self.assertEqual(code, 1)
            self.assertFalse(json.loads(out)["ok"])
            html_out = os.path.join(tmp, "designer.html")
            code, out, _ = run_cli(["designer", "--starter-pages", "3",
                                    "-o", html_out, "--json"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["starter_pages"], 3)
            self.assertIn("pageTabs",
                          open(html_out, encoding="utf-8").read())

    def test_showcase_design_is_the_app(self):
        showcase = os.path.join(ROOT, "examples", "wave32-showcase")
        design = json.load(open(os.path.join(
            showcase, "design", "design.json"), encoding="utf-8"))
        main = open(os.path.join(showcase, "src", "main.sahl"),
                    encoding="utf-8").read()
        self.assertEqual(export_design(design), main)
        self.assertEqual(len(design["pages"]), 3)
        self.assertTrue(os.path.isfile(os.path.join(
            showcase, "design", "designer.html")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
