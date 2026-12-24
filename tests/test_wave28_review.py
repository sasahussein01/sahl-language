#!/usr/bin/env python3
"""اختبارات موجة 28 — مراجعة عميقة لموجات 14-27: إصلاحات أخطاء
حقيقية (إسقاط ثلاثي، إزاحة Java، JWT nbf، عملة سالبة، BCP47،
كوكيز، رابط عميق، قواعد تحقق، خيارات مكررة، جذر ملفات symlink)
+ 14 برنامجاً جديداً + تطبيق برهان + تطابق JVM مضيف. أوفلاين.
شغلها: python3 tests/test_wave28_review.py"""
import base64
import glob
import hashlib
import hmac as hmac_mod
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.wave15_ui import validate_options, validate_value  # noqa: E402
from sahl_lang.wave16_data import cookies_from_header  # noqa: E402
from sahl_lang.wave21_media import project_3d  # noqa: E402
from sahl_lang.wave22_security import make_jwt, verify_jwt  # noqa: E402
from sahl_lang.wave26_adaptive import (  # noqa: E402
    format_currency, format_number_locale, locale_direction,
    locale_fallback_chain)
from sahl_lang.wave27_arch import build_deep_link, deep_pattern_error  # noqa: E402

SECRET = "s" * 32


def craft_jwt(payload, secret=SECRET):
    def b64(raw):
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")
    head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = b64(json.dumps(payload).encode())
    sig = hmac_mod.new(secret.encode(), f"{head}.{body}".encode(),
                       hashlib.sha256).digest()
    return f"{head}.{body}.{b64(sig)}"


class FixTest(unittest.TestCase):
    def test_project3d_behind_camera_no_crash(self):
        for z in (-3, -4, -100):
            with self.assertRaises(SahlError):
                project_3d(1, 1, z)
        with self.assertRaises(SahlError):
            project_3d(1, 1, 0, 0)
        self.assertEqual(project_3d(1, 1, 0, 100, 180, 240),
                         [280, 140, 1])

    def test_shift_right_huge_interpreter(self):
        out = io.StringIO()
        Interpreter(out=out).run(
            "اطبع -8 >> 64\nاطبع 255 >> 100\nاطبع -1 >> 4096")
        self.assertEqual(out.getvalue().splitlines(),
                         ["-1", "0", "-1"])

    def test_jwt_nbf_and_claim_types(self):
        with self.assertRaises(SahlError):  # nbf مستقبلي
            verify_jwt(make_jwt({"nbf": 9999999999}, SECRET), SECRET)
        with self.assertRaises(SahlError):  # exp نصي موقع صح
            verify_jwt(craft_jwt({"exp": "9999999999"}), SECRET)
        with self.assertRaises(SahlError):  # exp منطقي
            verify_jwt(craft_jwt({"exp": True}), SECRET)
        with self.assertRaises(SahlError):  # سر قصير في التحقق
            verify_jwt(craft_jwt({"sub": "1"}, "short"), "short")
        ok = verify_jwt(make_jwt({"sub": "1"}, SECRET), SECRET)
        self.assertEqual(ok["sub"], "1")

    def test_currency_negative_and_negative_zero(self):
        self.assertEqual(format_currency(-12.5, "USD", "en"), "-$12.50")
        self.assertEqual(format_currency(-12.5, "EGP", "en"),
                         "-EGP12.50")
        self.assertEqual(format_number_locale(-0.004, "en", 2), "0.00")
        self.assertEqual(format_number_locale(-0.004, "ar", 2), "٠٫٠٠")
        self.assertEqual(format_number_locale(-1.5, "en", 2), "-1.50")
        self.assertEqual(format_number_locale(-1000000, "en"),
                         "-1,000,000")

    def test_locale_bcp47_script_and_numeric_region(self):
        self.assertEqual(locale_fallback_chain("zh-Hant-TW", "en"),
                         ["zh-Hant-TW", "zh-Hant", "zh", "en"])
        self.assertEqual(locale_fallback_chain("sr-Latn-RS", "en"),
                         ["sr-Latn-RS", "sr-Latn", "sr", "en"])
        self.assertEqual(locale_fallback_chain("es-419", "en"),
                         ["es-419", "es", "en"])
        self.assertEqual(locale_fallback_chain("ar-EG-u-nu-latn", "en"),
                         ["ar-EG-u-nu-latn", "ar-EG", "ar", "en"])
        self.assertEqual(locale_direction("fa-IR"), "rtl")
        with self.assertRaises(SahlError):
            locale_fallback_chain("ar-EGY", "en")

    def test_cookies_cookie_and_set_cookie(self):
        self.assertEqual(
            cookies_from_header("a=1; b=x=y; c="),
            {"a": "1", "b": "x=y", "c": ""})
        self.assertEqual(
            cookies_from_header(
                ["sid=xyz; Path=/; HttpOnly; Secure",
                 "لغة=ar; Max-Age=3600; SameSite=Lax"]),
            {"sid": "xyz", "لغة": "ar"})

    def test_deep_link_scheme_and_empty_param(self):
        self.assertIsNotNone(
            deep_pattern_error("متجري://منتج/:معرف"))
        self.assertIsNotNone(
            deep_pattern_error("myapp://مضيف/:معرف"))
        self.assertIsNone(deep_pattern_error("myapp://item/:معرف"))
        with self.assertRaises(SahlError):
            build_deep_link("myapp://item/:معرف", {"معرف": ""})
        with self.assertRaises(SahlError):
            build_deep_link("myapp://item/:معرف", {"معرف": None})
        self.assertEqual(
            build_deep_link("myapp://item/:معرف", {"معرف": 42}),
            "myapp://item/42")

    def test_validation_rule_and_duplicate_options(self):
        for rule in ("طول_أدنى:-1", "طول_أقصى:2.5"):
            with self.assertRaises(SahlError):
                validate_value("س", [rule])
        self.assertEqual(validate_value("abc", ["طول_أدنى:3"]), "")
        with self.assertRaises(SahlError):
            validate_options(["يومي", "يومي"], "اختيار_مقسم")
        self.assertEqual(validate_options(["يومي", "أسبوعي"], "س"),
                         ["يومي", "أسبوعي"])

    def test_files_root_symlink(self):
        import sahl_lang.wave16_data as w16
        with tempfile.TemporaryDirectory() as td:
            real = os.path.join(td, "real")
            os.makedirs(real)
            link = os.path.join(td, "link")
            os.symlink(real, link)
            old = os.environ.get("SAHL_FILES_DIR")
            os.environ["SAHL_FILES_DIR"] = link
            try:
                w16.write_json_file("بيانات.json", {"أ": 1})
                self.assertEqual(
                    w16.read_json_file("بيانات.json"), {"أ": 1})
            finally:
                if old is None:
                    del os.environ["SAHL_FILES_DIR"]
                else:
                    os.environ["SAHL_FILES_DIR"] = old


class ProgramsTest(unittest.TestCase):
    def test_programs5_all_run(self):
        files = sorted(glob.glob(
            os.path.join(ROOT, "examples", "programs5", "*.sahl")))
        self.assertGreaterEqual(len(files), 14)
        for path in files:
            with open(path, encoding="utf-8") as f:
                src = f.read()
            out = io.StringIO()
            with redirect_stdout(io.StringIO()):
                Interpreter(out=out).run(src)
            self.assertTrue(out.getvalue().strip(),
                            f"no output: {path}")

    def test_wave28_showcase_tree(self):
        proj = os.path.join(ROOT, "examples", "wave28-showcase")
        for rel in ("sahl.json", "src/main.sahl", "tests/smoke.sahl",
                    "README.md", "AGENTS.md"):
            self.assertTrue(os.path.isfile(os.path.join(proj, rel)),
                            rel)


MAIN_JAVA = r"""
import com.sahl.runtime.*;
import java.util.*;
public class Main {
    static void expectErr(String label, Runnable r) {
        try { r.run(); System.out.println(label + "=NO-ERROR"); }
        catch (RuntimeException e) {
            System.out.println(label + "=ERR"); }
    }
    public static void main(String[] args) {
        System.out.println("shift=" + SahlRT.shiftRight(-8L, 64L));
        System.out.println("shift2=" + SahlRT.shiftRight(255L, 100L));
        System.out.println("currency=" + SahlWave26.formatCurrency(-12.5, "USD", "en"));
        System.out.println("negzero=" + SahlWave26.formatNumberLocale(-0.004, "en", 2L));
        System.out.println("chain=" + SahlWave26.localeFallbackChain("zh-Hant-TW", "en"));
        System.out.println("cookies=" + SahlWave16Data.cookiesFromHeader("a=1; b=x=y"));
        System.out.println("cookies2=" + SahlWave16Data.cookiesFromHeader(
            Arrays.asList("sid=xyz; Path=/; HttpOnly")));
        Map<String, Object> claims = new LinkedHashMap<>();
        claims.put("nbf", 9999999999L);
        Object tok = SahlWave22.makeJwt(claims, "ssssssssssssssssssssssssssssssss", 3600L);
        expectErr("jwt-nbf", () -> SahlWave22.verifyJwt(tok, "ssssssssssssssssssssssssssssssss"));
        expectErr("project", () -> SahlWave21.project3d(1L, 1L, -3L));
        Map<String, Object> params = new LinkedHashMap<>();
        params.put("معرف", "");
        expectErr("deep-empty", () -> SahlWave27.buildDeepLink("myapp://item/:معرف", params));
        expectErr("rule", () -> SahlUI15.validateValue("س", Arrays.asList("طول_أدنى:-1")));
        System.out.println("ALL WAVE28 HOST OK");
    }
}
"""

BASE64_STUB = r"""
package android.util;
public final class Base64 {
    public static final int NO_WRAP = 2;
    public static final int URL_SAFE = 8;
    public static final int NO_PADDING = 1;
    public static String encodeToString(byte[] in, int flags) {
        java.util.Base64.Encoder e = (flags & URL_SAFE) != 0
            ? java.util.Base64.getUrlEncoder()
            : java.util.Base64.getEncoder();
        if ((flags & NO_PADDING) != 0) e = e.withoutPadding();
        return e.encodeToString(in);
    }
    public static byte[] decode(String in, int flags) {
        return ((flags & URL_SAFE) != 0
            ? java.util.Base64.getUrlDecoder()
            : java.util.Base64.getDecoder()).decode(in);
    }
}
"""


class JavaParityTest(unittest.TestCase):
    def test_host_jvm_fixes(self):
        jdk = os.path.join(ROOT, ".toolchain", "jdk", "bin")
        android_jar = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(os.path.join(jdk, "javac"))
                and os.path.isfile(android_jar)):
            self.skipTest("no jdk/android.jar")
        runtime = os.path.join(ROOT, "runtime", "com", "sahl",
                               "runtime")
        sources = [os.path.join(runtime, fn)
                   for fn in sorted(os.listdir(runtime))
                   if fn.endswith(".java")]
        with tempfile.TemporaryDirectory() as td:
            main = os.path.join(td, "Main.java")
            with open(main, "w", encoding="utf-8") as f:
                f.write(MAIN_JAVA)
            # android.jar stubs throw on host: real Base64 shim first
            stub_dir = os.path.join(td, "android", "util")
            os.makedirs(stub_dir)
            stub = os.path.join(stub_dir, "Base64.java")
            with open(stub, "w", encoding="utf-8") as f:
                f.write(BASE64_STUB)
            classes = os.path.join(td, "classes")
            os.makedirs(classes)
            proc = subprocess.run(
                [os.path.join(jdk, "javac"), "-encoding", "UTF-8",
                 "-cp", android_jar, "-d", classes] + sources + [main, stub],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0,
                             proc.stdout[-2000:] + proc.stderr[-2000:])
            proc = subprocess.run(
                [os.path.join(jdk, "java"), "-cp",
                 classes + os.pathsep + android_jar, "Main"],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 0,
                             proc.stdout + proc.stderr)
            for needle in ("shift=-1", "shift2=0",
                           "currency=-$12.50", "negzero=0.00",
                           "chain=[zh-Hant-TW, zh-Hant, zh, en]",
                           "cookies={a=1, b=x=y}",
                           "cookies2={sid=xyz}", "jwt-nbf=ERR",
                           "project=ERR", "deep-empty=ERR", "rule=ERR",
                           "ALL WAVE28 HOST OK"):
                self.assertIn(needle, proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
