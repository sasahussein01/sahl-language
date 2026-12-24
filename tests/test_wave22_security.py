"""اختبارات موجة 22 — أمان وإصدار: تشفير نص AES-GCM/JWT/كلمات سر/
تخزين مؤقت/تثبيت شهادة/مسح أسرار/قواعد R8 وتعتيم/بوابات إصدار."""
import base64
import io
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from sahl_lang import native_security as NS
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang.release import r8_keep_rules
from sahl_lang.wave22_security import (
    aes_gcm_decrypt, aes_gcm_encrypt, decrypt_text, encrypt_text,
    generate_password, host_pinned, is_common_password, make_jwt,
    scan_secrets, valid_pin, verify_jwt)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIN = "sha256/" + base64.b64encode(bytes(range(32))).decode()
PIN2 = "sha256/" + base64.b64encode(bytes(range(32, 64))).decode()


def run_sahl(source):
    out = io.StringIO()
    Interpreter(out=out).run(source)
    return out.getvalue()


class AesGcmTest(unittest.TestCase):
    def test_java_vector(self):
        # متجه متحقق منه بـjavax.crypto AES/GCM في Java مباشرة
        ct = aes_gcm_encrypt(bytes(range(32)), bytes(range(12)),
                             b"hello sahl security wave22!!")
        self.assertEqual(
            ct.hex(),
            "2f67ba77aac5b17ae52db7f8d48a0d1feaa2fe14871a29190a55c4a"
            "417cb9b36d8178a3cc0762039cad4fd67")
        self.assertEqual(aes_gcm_decrypt(bytes(range(32)),
                                         bytes(range(12)), ct),
                         b"hello sahl security wave22!!")

    def test_tamper_rejected(self):
        ct = bytearray(aes_gcm_encrypt(b"k" * 32, b"i" * 12, b"data"))
        ct[0] ^= 1
        with self.assertRaises(ValueError):
            aes_gcm_decrypt(b"k" * 32, b"i" * 12, bytes(ct))

    def test_text_roundtrip_and_wrong_password(self):
        blob = encrypt_text("سر مصري ١٢٣", "كلمة-سر-قوية-2026")
        self.assertTrue(blob.startswith("sahl1:"))
        self.assertEqual(decrypt_text(blob, "كلمة-سر-قوية-2026"),
                         "سر مصري ١٢٣")
        with self.assertRaises(SahlError):
            decrypt_text(blob, "كلمة-غلط-تماماً")
        with self.assertRaises(SahlError):
            decrypt_text("مش-مشفر", "x")

    def test_random_salt_differs(self):
        a = encrypt_text("نفس النص", "كلمة-سر-قوية-2026")
        b = encrypt_text("نفس النص", "كلمة-سر-قوية-2026")
        self.assertNotEqual(a, b)


class JwtTest(unittest.TestCase):
    def test_roundtrip(self):
        tok = make_jwt({"المستخدم": 7}, "سر-طويل-جدا-123456", 600)
        payload = verify_jwt(tok, "سر-طويل-جدا-123456")
        self.assertEqual(payload["المستخدم"], 7)
        self.assertGreater(payload["exp"], payload["iat"])

    def test_forged_and_alg_none_rejected(self):
        tok = make_jwt({"a": 1}, "سر-طويل-جدا-123456", 600)
        with self.assertRaises(SahlError):
            verify_jwt(tok, "سر-تاني-طويل-123456")
        head, body, _sig = tok.split(".")
        import json as _json
        none_head = base64.urlsafe_b64encode(_json.dumps(
            {"alg": "none", "typ": "JWT"}).encode()).decode().rstrip("=")
        with self.assertRaises(SahlError):
            verify_jwt(none_head + "." + body + ".", "سر-طويل-جدا-123456")

    def test_expired_and_short_secret(self):
        with self.assertRaises(SahlError):
            make_jwt({}, "قصير", 60)
        tok = make_jwt({"a": 1}, "سر-طويل-جدا-123456", 1)
        # انتهاء مصطنع: عدّل exp في الجسم من غير توقيع جديد = تزوير
        head, _body, sig = tok.split(".")
        import json as _json
        body = base64.urlsafe_b64encode(_json.dumps(
            {"a": 1, "exp": int(time.time()) - 10}).encode()
            ).decode().rstrip("=")
        with self.assertRaises(SahlError):
            verify_jwt(head + "." + body + "." + sig,
                       "سر-طويل-جدا-123456")


class PasswordTest(unittest.TestCase):
    def test_generate_classes_and_length(self):
        for _ in range(20):
            pw = generate_password(18)
            self.assertEqual(len(pw), 18)
            self.assertTrue(any(c.islower() for c in pw))
            self.assertTrue(any(c.isupper() for c in pw))
            self.assertTrue(any(c.isdigit() for c in pw))
        self.assertEqual(len(generate_password(12, False)), 12)
        with self.assertRaises(SahlError):
            generate_password(4)

    def test_common(self):
        self.assertTrue(is_common_password("password"))
        self.assertTrue(is_common_password("123456"))
        self.assertTrue(is_common_password("aaaaaa"))
        self.assertFalse(is_common_password("Xq9!mZ2#vL8p"))


class PinningTest(unittest.TestCase):
    def test_valid_pin_and_host(self):
        self.assertTrue(valid_pin(PIN))
        self.assertFalse(valid_pin("sha256/nope"))
        self.assertFalse(valid_pin("md5/" + PIN[7:]))
        self.assertTrue(host_pinned("api.example.com",
                                    ["*.example.com"]))
        self.assertFalse(host_pinned("example.com", ["*.example.com"]))
        self.assertFalse(host_pinned("api.example.com", None))

    def test_config_strictness(self):
        cfg = NS.parse_security_config({"security": {
            "certificate_pinning": {"api.example.com": [PIN, PIN, PIN2]},
            "require_pinning": ["api.example.com"]}})
        self.assertEqual(cfg["pins"]["api.example.com"], [PIN, PIN2])
        self.assertEqual(cfg["warnings"], [])
        single = NS.parse_security_config({"security": {
            "certificate_pinning": {"api.example.com": [PIN]}}})
        self.assertEqual(len(single["warnings"]), 1)
        with self.assertRaises(SahlError):  # مفتاح غلط الكتابة
            NS.parse_security_config({"security": {
                "certificate_pinnig": {"api.example.com": [PIN]}}})
        with self.assertRaises(SahlError):  # إلزامي من غير بصمات
            NS.parse_security_config({"security": {
                "require_pinning": ["api.example.com"]}})


class SecureStoreTest(unittest.TestCase):
    def test_ttl_keys_wipe_status(self):
        out = run_sahl("""
امسح_كل_آمن()
احفظ_آمن_مؤقت("جلسة", "رمز123", 60)
احفظ_آمن("دائم", "قيمة")
اطبع(اقرا_آمن("جلسة"))
اطبع(هل_آمن_موجود("جلسة"))
اطبع(مفاتيح_آمنة())
اطبع(حالة_تخزين_آمن()["عدد"])
اطبع(جدد_مفتاح_آمن()["مدور"])
اطبع(امسح_كل_آمن())
اطبع(هل_آمن_موجود("دائم"))
""")
        self.assertEqual(out.strip().splitlines(),
                         ["رمز123", "صح", "[جلسة، دائم]", "2",
                          "غلط", "2", "غلط"])

    def test_expired_ttl(self):
        from sahl_lang.builtins import SECURE_STORE
        from sahl_lang.wave22_security import secure_envelope
        SECURE_STORE["منتهي"] = secure_envelope(
            "قديم", 1, now_ms=(time.time() - 10) * 1000)
        out = run_sahl('اطبع(اقرا_آمن("منتهي", "افتراضي"))\n'
                       'اطبع(هل_آمن_موجود("منتهي"))')
        self.assertEqual(out.strip().splitlines(), ["افتراضي", "غلط"])


class SecretScanTest(unittest.TestCase):
    def test_scan_redacted(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "main.sahl"), "w",
                      encoding="utf-8") as f:
                f.write('متغير م = "sk-' + "a" * 30 + '"\n')
                f.write('متغير آمن = "sk-' + "b" * 30
                        + '" # sahl:allow-secret\n')
            with open(os.path.join(tmp, "release.keystore"), "wb") as f:
                f.write(b"fake")
            findings = scan_secrets(tmp)
            kinds = {(f["ملف"], f["خطورة"]) for f in findings}
            self.assertIn(("main.sahl", "عالي"), kinds)
            self.assertIn(("release.keystore", "عالي"), kinds)
            self.assertEqual(len(findings), 2)
            self.assertNotIn("a" * 30, str(findings))  # السر نفسه مش في التقرير

    def test_showcase_clean(self):
        findings = scan_secrets(
            os.path.join(ROOT, "examples", "wave22-showcase"))
        self.assertEqual(
            [f for f in findings if f["خطورة"] == "عالي"], [])


class ReleaseRulesTest(unittest.TestCase):
    def test_obfuscate_rules(self):
        plain = r8_keep_rules("com.example.app")
        self.assertIn("-keep class com.example.app.**", plain)
        obf = r8_keep_rules("com.example.app", obfuscate=True)
        self.assertNotIn("-keep class com.example.app.**", obf)
        self.assertIn("-keepclassmembers class com.example.app.**", obf)
        self.assertIn("SahlWidgetProvider*", obf)
        self.assertIn("com.sahl.runtime.SahlNative", obf)
        self.assertIn("MainActivity", obf)
        self.assertIn("-repackageclasses", obf)

    def test_codegen_wave22(self):
        java, _name, _perms = transpile(
            'تطبيق "أمان" { صفحة "رئيسية" { عنوان "x" } }\n'
            'متغير م = شفر_نص("نص", "كلمة-سر-قوية")\n',
            "com.example.app")
        self.assertIn("SahlWave22.encryptText", java)
        self.assertIn("import com.sahl.runtime.SahlWave22;", java)

    def test_semantic_literal_checks(self):
        from sahl_lang.lexer import tokenize
        from sahl_lang.parser import Parser
        from sahl_lang.semantic import analyze
        errors = analyze(Parser(tokenize(
            'متغير ب = بصمة_شهادة_صحيحة("sha256/nope")\n'
            'متغير م = شفر_نص("نص", "password")\n')).parse())
        msgs = " ".join(str(e) for e in errors)
        self.assertIn("بصمة شهادة غلط", msgs)
        self.assertIn("شائعة", msgs)


class JavaSourceTest(unittest.TestCase):
    def test_runtime_sources(self):
        wave22 = open(os.path.join(
            ROOT, "runtime/com/sahl/runtime/SahlWave22.java"),
            encoding="utf-8").read()
        for needle in ("AES/GCM/NoPadding", "PBKDF2WithHmacSHA256",
                       "210000", "HS256", "SecureRandom",
                       "SahlSecurityConfig.PINS"):
            self.assertIn(needle, wave22)
        secure = open(os.path.join(
            ROOT, "runtime/com/sahl/runtime/SahlSecure.java"),
            encoding="utf-8").read()
        for needle in ("saveTtl", "rotateKey", "wipeAll", "sahlttl",
                       "deleteEntry"):
            self.assertIn(needle, secure)

    def test_showcase_tree(self):
        base = os.path.join(ROOT, "examples", "wave22-showcase")
        for rel in ("sahl.json", "src/main.sahl", "sbom.cdx.json",
                    "tests/smoke.sahl", "AGENTS.md", "README.md"):
            self.assertTrue(os.path.isfile(os.path.join(base, rel)), rel)
        import json
        cfg = json.load(open(os.path.join(base, "sahl.json"),
                             encoding="utf-8"))
        self.assertEqual(len(cfg["security"]["certificate_pinning"]
                             ["api.example.com"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
