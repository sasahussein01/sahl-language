#!/usr/bin/env python3
# اختبارات الناتيف (JNI/C) والأمان: إعدادات sahl.json، جسر مولّد،
# تجميع .so arm64 + إثبات مضيف بـctypes، تخزين آمن/تثبيت شهادة في
# الـruntime، وSBOM CycloneDX. أوفلاين بالكامل.
# شغلها: python3 tests/test_native_security.py
import base64
import ctypes
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import native_security as NS
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter

ROOT = os.path.join(os.path.dirname(__file__), "..")
EXAMPLE = os.path.join(ROOT, "examples", "native-proof")
PIN = "sha256/" + base64.b64encode(
    hashlib.sha256(b"test-key").digest()).decode()

passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


def eq(got, want):
    assert got == want, f"expected {want!r} got {got!r}"


def raises(fn, needle):
    try:
        fn()
    except SahlError as e:
        assert needle in str(e), f"{needle!r} not in {e}"
        return
    raise AssertionError("expected SahlError")


# ---------- إعدادات ----------
def t_parse_native_missing_source():
    raises(lambda: NS.parse_native_config(
        {"native": {"library": "mylib", "sources": ["native/a.c"],
                    "functions": ["add"]}}, EXAMPLE), "مش موجود")


def t_parse_native_example():
    raw = json.load(open(os.path.join(EXAMPLE, "sahl.json"),
                         encoding="utf-8"))
    cfg = NS.parse_native_config(raw, EXAMPLE)
    eq(cfg["library"], "sahlnative")
    eq(cfg["functions"], ["add", "mul", "hypot2"])
    eq(cfg["abi"], ["arm64-v8a"])
    eq(NS.parse_native_config({}, EXAMPLE), None)
    eq(NS.parse_native_config({"native": False}, EXAMPLE), None)


def t_parse_native_bad():
    raises(lambda: NS.parse_native_config(
        {"native": {"library": "bad-name", "sources": ["native/math.c"],
                    "functions": ["add"]}}, EXAMPLE), "native.library")
    raises(lambda: NS.parse_native_config(
        {"native": {"sources": ["../evil.c"], "functions": ["add"]}},
        EXAMPLE), "بره المشروع")
    raises(lambda: NS.parse_native_config(
        {"native": {"sources": ["native/math.c"], "functions": []}},
        EXAMPLE), "native.functions")
    raises(lambda: NS.parse_native_config(
        {"native": {"sources": ["native/math.c"], "functions": ["add"],
                    "abi": ["mips"]}}, EXAMPLE), "native.abi")


def t_parse_security():
    cfg = NS.parse_security_config(
        {"security": {"certificate_pinning":
                      {"API.Example.com": PIN, "*.example.org": [PIN]}}})
    eq(cfg["pins"]["api.example.com"], [PIN])
    eq(NS.parse_security_config({}), {"pins": {}, "warnings": []})
    raises(lambda: NS.parse_security_config(
        {"security": {"certificate_pinning": {"x.com": ["sha256/nope"]}}}),
        "بصمة شهادة غلط")
    raises(lambda: NS.parse_security_config(
        {"security": {"certificate_pinning": {"not a host": [PIN]}}}),
        "مضيف")


# ---------- توليد ----------
def t_bridge_c():
    c = NS.generate_bridge_c(["add", "mul"])
    # موجة 25: دالة JNI مكتوبة النوع لكل دالة معلنة بدل التوزيع بالاسم
    assert "Java_com_sahl_runtime_SahlNative_sahl_1n_1add" in c
    assert "Java_com_sahl_runtime_SahlNative_sahl_1n_1mul" in c
    assert "extern double add(double a0, double a1);" in c
    assert "add(double,double)->double" in c


def t_generated_java():
    java = NS.generate_native_java("mylib")
    assert 'System.loadLibrary(LIBRARY)' in java
    assert '"mylib"' in java and "SahlNative" in java
    sec = NS.generate_security_java({"api.example.com": [PIN]})
    assert "api.example.com" in sec and PIN in sec
    # الـruntime الافتراضي متزامن مع المولّد
    rt = open(os.path.join(ROOT, "runtime/com/sahl/runtime/"
                           "SahlNative.java"), encoding="utf-8").read()
    eq(rt, NS.generate_native_java())


def t_codegen_builtins():
    java, _name, _perms = transpile(
        'تطبيق "س" { متغير ن = ناتيف("add", 2, 3)\n'
        'احفظ_آمن("k", "v")\nمتغير ق = اقرا_آمن("k")\n'
        'متغير م = مكتبة_ناتيف() }')
    assert 'SahlNative.call("add", 2L, 3L)' in java
    assert 'SahlSecure.save("k", "v")' in java
    assert 'SahlSecure.load("k")' in java
    assert "SahlNative.libraryName()" in java
    assert "import com.sahl.runtime.SahlNative;" in java
    assert "import com.sahl.runtime.SahlSecure;" in java


def t_interpreter_fallback():
    raises(lambda: Interpreter().run('اطبع(ناتيف("add", 2, 3))'),
           "بتشتغل في الـAPK بس")
    raises(lambda: Interpreter().run('اطبع(مكتبة_ناتيف())'), "الـAPK")
    out = io.StringIO()
    with redirect_stdout(out):
        Interpreter(out=out).run(
            'احفظ_آمن("مفتاح", "سر")\nاطبع(اقرا_آمن("مفتاح"))\n'
            'اطبع(اقرا_آمن("مش_موجود", "افتراضي"))')
    assert "سر" in out.getvalue() and "افتراضي" in out.getvalue()


# ---------- تجميع فعلي ----------
def _example_cfg():
    raw = json.load(open(os.path.join(EXAMPLE, "sahl.json"),
                         encoding="utf-8"))
    return NS.parse_native_config(raw, EXAMPLE)


def t_host_proof():
    if not (shutil.which("clang") or shutil.which("gcc")):
        raise AssertionError("no C compiler")
    with tempfile.TemporaryDirectory() as td:
        so = NS.compile_native_host(EXAMPLE, _example_cfg(), td)
        lib = ctypes.CDLL(so)
        for fn in ("add", "mul", "hypot2"):
            f = getattr(lib, fn)
            f.argtypes = [ctypes.c_double, ctypes.c_double]
            f.restype = ctypes.c_double
        eq(lib.add(20.0, 22.0), 42.0)
        eq(lib.mul(6.0, 7.0), 42.0)
        assert abs(lib.hypot2(3.0, 4.0) - 5.0) < 1e-9


def t_arm64_so():
    with tempfile.TemporaryDirectory() as td:
        libs, info = NS.compile_native(EXAMPLE, _example_cfg(), td)
        eq(len(libs), 1)
        path, arc = libs[0]
        eq(arc, "lib/arm64-v8a/libsahlnative.so")
        data = open(path, "rb").read()
        eq(data[:4], b"\x7fELF")
        e_machine = struct.unpack("<H", data[18:20])[0]
        eq(e_machine, 0xB7)  # AArch64
        assert b"Java_com_sahl_runtime_SahlNative_sahl_1n_1add" in data
        assert info["so_bytes"] > 0 and info["compiler"]


def t_libc_needs_ndk():
    if NS.find_ndk():
        return  # مع NDK الـlibc مسموحة أصلاً
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "native"))
        with open(os.path.join(td, "native", "x.c"), "w") as f:
            f.write('#include <string.h>\n'
                    'double add(double a, double b) '
                    '{ return a + b + strlen("x"); }\n')
        cfg = {"library": "x", "sources": ["native/x.c"],
               "functions": ["add"], "abi": ["arm64-v8a"], "min_api": 26}
        raises(lambda: NS.compile_native(td, cfg,
                                         os.path.join(td, "work")),
               "NDK")


def t_apk_proof():
    apk = os.path.join(EXAMPLE, "NativeProof.apk")
    if not os.path.isfile(apk):
        # ابنِه لو مش موجود والـtoolchain جاهز
        from sahl_lang.project import build_apk
        build_apk(EXAMPLE, apk)
    z = zipfile.ZipFile(apk)
    names = z.namelist()
    assert "lib/arm64-v8a/libsahlnative.so" in names, names
    assert "classes.dex" in names
    so = z.read("lib/arm64-v8a/libsahlnative.so")
    eq(struct.unpack("<H", so[18:20])[0], 0xB7)
    dex = z.read("classes.dex")
    assert b"SahlNative" in dex and b"SahlSecure" in dex
    assert b"api.example.com" in dex  # بصمة التثبيت مولّدة جوه الـAPK


# ---------- runtime أمان ----------
def t_secure_runtime_source():
    src = open(os.path.join(ROOT, "runtime/com/sahl/runtime/"
                            "SahlSecure.java"), encoding="utf-8").read()
    for needle in ("AndroidKeyStore", "AES/GCM/NoPadding",
                   "KeyGenParameterSpec", "setKeySize(256)",
                   "X509ExtendedTrustManager", "applyPinning",
                   "getPublicKey().getEncoded()"):
        assert needle in src, needle
    for f in ("SahlRT.java", "SahlStd.java"):
        s = open(os.path.join(ROOT, "runtime/com/sahl/runtime", f),
                 encoding="utf-8").read()
        assert "SahlSecure.applyPinning(conn)" in s, f


# ---------- SBOM ----------
def t_sbom_example():
    sbom = NS.generate_sbom(EXAMPLE)
    eq(sbom["bomFormat"], "CycloneDX")
    eq(sbom["specVersion"], "1.5")
    refs = [c["bom-ref"] for c in sbom["components"]]
    assert "native:sahlnative" in refs
    native = [c for c in sbom["components"]
              if c["bom-ref"] == "native:sahlnative"][0]
    assert native["hashes"][0]["alg"] == "SHA-256"
    eq(sbom["dependencies"][0]["dependsOn"], refs)


def t_sbom_deps_and_lock():
    with tempfile.TemporaryDirectory() as td:
        json.dump({"name": "س", "package": "com.x.y",
                   "dependencies": [{"name": "lottie",
                                     "version": "6.5.2"}]},
                  open(os.path.join(td, "sahl.json"), "w"))
        json.dump({"dependencies": [{
            "coordinate": "com.airbnb.android:lottie:6.5.2",
            "sha256": "a" * 64}],
            "resolved": [{
                "coordinate": "androidx.core:core:1.13.1",
                "group": "androidx.core", "artifact": "core",
                "version": "1.13.1", "sha256": "b" * 64}]},
            open(os.path.join(td, "sahl.lock.json"), "w"))
        sbom = NS.generate_sbom(td)
        by_ref = {c["bom-ref"]: c for c in sbom["components"]}
        lottie = by_ref["com.airbnb.android:lottie:6.5.2"]
        eq(lottie["purl"],
           "pkg:maven/com.airbnb.android/lottie@6.5.2")
        eq(lottie["hashes"][0]["content"], "a" * 64)
        assert lottie["licenses"]
        core = by_ref["androidx.core:core:1.13.1"]
        eq(core["properties"][0]["value"], "false")  # متعدية
        out, _ = NS.write_sbom(td)
        assert os.path.isfile(out)


def t_cli_sbom():
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "sbom.json")
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sahlc.py"), "sbom",
             EXAMPLE, "-o", out], capture_output=True, text=True)
        eq(proc.returncode, 0)
        assert "SBOM" in proc.stdout
        eq(json.load(open(out))["bomFormat"], "CycloneDX")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("t_") and callable(fn):
            check(name, fn)
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
