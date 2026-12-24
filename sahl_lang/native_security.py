"""ناتيف (JNI/C) + أمان (تخزين مشفر/تثبيت شهادة/SBOM) لسهل 1.0.

إعدادات sahl.json:

    "native": {
      "library": "sahlnative",
      "sources": ["native/math.c"],
      "functions": ["add", "mul"],
      "abi": ["arm64-v8a"]
    },
    "security": {
      "certificate_pinning": {"api.example.com": ["sha256/<base64>"]}
    }

اتفاقية الـC: كل دالة معلنة في functions شكلها
`double name(double a, double b)` والمترجم بيولد جسر JNI
(sahl_native_bridge.c) بيوزع بالاسم، فمن سهل:
`ناتيف("add", 2, 3)` بترجع 5.

التجميع: NDK لو موجود (.toolchain/ndk* أو android-sdk/ndk/* أو
ANDROID_NDK_HOME) بيستخدم clang الـNDK بـlibc كاملة. من غير NDK
بيقع على clang المضيف cross-compile freestanding (-nostdlib +
jni.h من الـJDK): بيطلع .so arm64 حقيقي بس كود الـC ماينفعش
يستخدم libc (stdio/malloc/...) — لو فيه رموز غير محلولة البناء
بيفشل برسالة عربية صريحة بدل ما يطلع .so مكسور. C++ محتاج NDK.
"""
import base64
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import uuid
from datetime import datetime, timezone

from . import __version__
from .errors import SahlError

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_ABI_TRIPLE = {
    "arm64-v8a": "aarch64-linux-android",
    "armeabi-v7a": "armv7a-linux-androideabi",
    "x86_64": "x86_64-linux-android",
    "x86": "i686-linux-android",
}
_LIB_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_FN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_HOST_RE = re.compile(r"^(\*\.)?[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?"
                      r"(\.[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?)+$")


# ---------------- إعدادات sahl.json ----------------

def parse_native_config(raw, project_dir=None):
    """قسم native في sahl.json -> قاموس مطبّع أو None لو مش موجود."""
    if not isinstance(raw, dict) or "native" not in raw:
        return None
    cfg = raw["native"]
    if cfg is True:
        cfg = {}
    if cfg is False:
        return None
    if not isinstance(cfg, dict):
        raise SahlError("sahl.json: «native» لازم يكون قاموس "
                        "{library, sources, functions, abi} أو true")
    library = cfg.get("library", "sahlnative")
    if not isinstance(library, str) or not _LIB_RE.match(library):
        raise SahlError(f"sahl.json: native.library غلط «{library}» — "
                        "حروف وأرقام و_ بس، مثال: sahlnative")
    sources = cfg.get("sources")
    if sources is None:
        sources = []
        if project_dir:
            native_dir = os.path.join(project_dir, "native")
            if os.path.isdir(native_dir):
                sources = ["native/" + fn for fn in sorted(
                    os.listdir(native_dir))
                    if fn.endswith((".c", ".cpp", ".cc"))]
    if not isinstance(sources, list) or not sources or \
            not all(isinstance(s, str) for s in sources):
        raise SahlError("sahl.json: native.sources لازم تكون قائمة ملفات "
                        "C في native/، مثال: [\"native/math.c\"]")
    for src in sources:
        if os.path.isabs(src) or ".." in src.split("/"):
            raise SahlError(f"sahl.json: مصدر ناتيف بره المشروع «{src}»")
        if not src.endswith((".c", ".cpp", ".cc")):
            raise SahlError(f"sahl.json: مصدر ناتيف «{src}» لازم .c أو .cpp")
        if project_dir and not os.path.isfile(
                os.path.join(project_dir, src)):
            raise SahlError(f"ملف الناتيف مش موجود: {src} (من sahl.json)")
    functions = cfg.get("functions", [])
    if not isinstance(functions, list) or not functions or \
            not all(isinstance(f, str) and _FN_RE.match(f)
                    for f in functions):
        raise SahlError("sahl.json: native.functions لازم تكون قائمة أسماء "
                        "دوال C، مثال: [\"add\", \"mul\"] — كل دالة شكلها "
                        "double name(double, double)")
    abi = cfg.get("abi", ["arm64-v8a"])
    if isinstance(abi, str):
        abi = [abi]
    if not isinstance(abi, list) or not abi or \
            any(a not in _ABI_TRIPLE for a in abi):
        raise SahlError("sahl.json: native.abi لازم تكون من: "
                        + "، ".join(sorted(_ABI_TRIPLE)))
    min_api = cfg.get("min_api", 26)
    if not isinstance(min_api, int) or not 21 <= min_api <= 34:
        raise SahlError("sahl.json: native.min_api رقم بين 21 و34")
    return {"library": library, "sources": list(sources),
            "functions": list(functions), "abi": list(abi),
            "min_api": min_api}


_SECURITY_KEYS = {"certificate_pinning", "pins", "تثبيت_شهادة",
                  "require_pinning", "تثبيت_إلزامي"}


def parse_security_config(raw):
    """قسم security في sahl.json -> {pins, warnings} مطبّع (موجة 22).

    مفاتيح غريبة = خطأ (غلطة كتابة ماتعديش ساكتة)، بصمات مكررة
    بتتشال، مضيف ببصمة واحدة بيتحذر (مفيش بصمة احتياطية لتدوير
    الشهادة)، وrequire_pinning بيفرض بصمات لمضيفين معلنين.
    """
    out = {"pins": {}, "warnings": []}
    if not isinstance(raw, dict) or "security" not in raw:
        return out
    cfg = raw["security"]
    if not isinstance(cfg, dict):
        raise SahlError("sahl.json: «security» لازم يكون قاموس "
                        "{certificate_pinning: {host: [\"sha256/...\"]}}")
    unknown = sorted(set(cfg) - _SECURITY_KEYS)
    if unknown:
        raise SahlError(
            "sahl.json: مفاتيح security مش معروفة: "
            + "، ".join(unknown)
            + " — المعروف: certificate_pinning وrequire_pinning")
    pins = None
    for key in ("certificate_pinning", "pins", "تثبيت_شهادة"):
        if key in cfg:
            pins = cfg[key]
            break
    if pins is None:
        pins = {}
    if not isinstance(pins, dict):
        raise SahlError("sahl.json: security.certificate_pinning لازم يكون "
                        "قاموس host -> قائمة بصمات sha256/<base64>")
    for host, values in pins.items():
        if not isinstance(host, str) or not _HOST_RE.match(host):
            raise SahlError(f"sahl.json: مضيف تثبيت شهادة غلط «{host}» — "
                            "مثال: api.example.com أو *.example.com")
        if isinstance(values, str):
            values = [values]
        if not isinstance(values, list) or not values:
            raise SahlError(f"sahl.json: بصمات «{host}» لازم تكون قائمة")
        for pin in values:
            ok = isinstance(pin, str) and pin.startswith("sha256/")
            if ok:
                try:
                    ok = len(base64.b64decode(pin[7:], validate=True)) == 32
                except Exception:
                    ok = False
            if not ok:
                raise SahlError(
                    f"sahl.json: بصمة شهادة غلط «{pin}» — الشكل: "
                    "sha256/<base64 لبصمة المفتاح العام 32 بايت> "
                    "(زي بصمات OkHttp)")
        deduped = list(dict.fromkeys(values))
        out["pins"][host.lower()] = deduped
        if len(deduped) == 1:
            out["warnings"].append(
                f"مضيف «{host.lower()}» ليه بصمة شهادة واحدة بس — "
                "ضيف بصمة احتياطية عشان تدوير الشهادة مايقفلش التطبيق")
    required = cfg.get("require_pinning", cfg.get("تثبيت_إلزامي", []))
    if isinstance(required, str):
        required = [required]
    if not isinstance(required, list) or not all(
            isinstance(h, str) and _HOST_RE.match(h) for h in required):
        raise SahlError(
            "sahl.json: security.require_pinning قائمة مضيفين، "
            "مثال: [\"api.example.com\"]")
    for host in required:
        if not any(_pin_pattern_matches(p, host) for p in out["pins"]):
            raise SahlError(
                f"sahl.json: المضيف «{host}» معلن تثبيت إلزامي "
                "(require_pinning) بس مفيش بصمات ليه في "
                "certificate_pinning")
    return out


def _pin_pattern_matches(pattern, host):
    pattern, host = pattern.lower(), host.lower()
    if pattern.startswith("*."):
        return host.endswith(pattern[1:]) and host != pattern[2:]
    return host == pattern


# ---------------- توليد الجسر (C + Java) ----------------

def generate_bridge_c(functions):
    decls = "\n".join(f"extern double {fn}(double a, double b);"
                      for fn in functions)
    cases = "\n".join(
        f'    if (sahl_eq(name, "{fn}")) result = {fn}(a, b);\n'
        f'    else' for fn in functions)
    return f"""/* مولّد تلقائياً من مترجم سهل — جسر JNI، متعدلش فيه يدوياً.
   بيوزع ناتيف("الاسم", أ, ب) على دوال C المعلنة في sahl.json. */
#include <jni.h>
{decls}

static int sahl_eq(const char *x, const char *y) {{
    while (*x && *x == *y) {{ x++; y++; }}
    return *x == *y;
}}

JNIEXPORT jdouble JNICALL
Java_com_sahl_runtime_SahlNative_nativeCall(
        JNIEnv *env, jclass clazz, jstring jname, jdouble a, jdouble b) {{
    (void) clazz;
    const char *name = (*env)->GetStringUTFChars(env, jname, 0);
    if (!name) return 0;
    double result = 0;
    int found = 1;
{cases}
        found = 0;
    (*env)->ReleaseStringUTFChars(env, jname, name);
    if (!found) {{
        jclass ex = (*env)->FindClass(env, "java/lang/RuntimeException");
        if (ex) (*env)->ThrowNew(env, ex,
            "دالة ناتيف مش معلنة في sahl.json (native.functions)");
        return 0;
    }}
    return result;
}}
"""


def generate_native_java(library="sahlnative"):
    return f"""package com.sahl.runtime;

/** جسر الناتيف (JNI): ناتيف("add", 2, 3) بتنادي دالة C في
 *  lib{library}.so. مولّد من المترجم حسب sahl.json (native.library). */
public final class SahlNative {{
    private static final String LIBRARY = "{library}";
    private static final boolean LOADED;
    static {{
        boolean ok = false;
        try {{ System.loadLibrary(LIBRARY); ok = true; }}
        catch (Throwable ignored) {{ }}
        LOADED = ok;
    }}
    private SahlNative() {{}}

    private static native double nativeCall(String name, double a, double b);

    /** مكتبة_ناتيف(): اسم المكتبة الناتيف المعلنة. */
    public static Object libraryName(Object... a) {{ return LIBRARY; }}

    /** ناتيف("add", أ، ب؟): نداء دالة C. */
    public static Object call(Object... a) {{
        if (a.length < 2 || a.length > 3)
            throw new RuntimeException(
                "الدالة «ناتيف» بتاخد من 2 لـ 3 قيمة، جالها " + a.length);
        if (!(a[0] instanceof String))
            throw new RuntimeException(
                "الدالة «ناتيف» أول قيمة لازم تكون اسم الدالة نص، "
                + "مثال: ناتيف(\\"add\\", 2, 3)");
        if (!LOADED)
            throw new RuntimeException(
                "المكتبة الناتيف «" + LIBRARY + "» مش محملة — اتأكد إن "
                + "sahl.json فيه قسم native وإن الـAPK فيه "
                + "lib/<abi>/lib" + LIBRARY + ".so لمعمارية الهاتف");
        double x = SahlRT.num(a[1]);
        double y = a.length > 2 ? SahlRT.num(a[2]) : 0;
        double r = nativeCall((String) a[0], x, y);
        if (r == Math.floor(r) && Math.abs(r) < 9e15) return (long) r;
        return r;
    }}
}}
"""


def generate_security_java(pins):
    rows = ",\n            ".join(
        "{" + json.dumps(host) + ", " + json.dumps(pin) + "}"
        for host in sorted(pins) for pin in pins[host])
    body = ("{\n            " + rows + "\n    }") if rows else "{}"
    return f"""package com.sahl.runtime;

/** إعدادات أمان مولّدة من sahl.json (security.certificate_pinning):
 *  كل صف {{host, "sha256/<base64>"}} بصمة مفتاح عام مثبتة. */
public final class SahlSecurityConfig {{
    public static final String[][] PINS = {body};
    private SahlSecurityConfig() {{}}
}}
"""


# ---------------- تجميع الناتيف ----------------

def find_ndk(repo_root=None):
    """مجلد NDK لو موجود: env أو .toolchain أو android-sdk/ndk."""
    repo_root = repo_root or REPO_ROOT
    candidates = [os.environ.get("ANDROID_NDK_HOME"),
                  os.environ.get("ANDROID_NDK_ROOT"),
                  os.environ.get("NDK_HOME")]
    toolchain = os.path.join(repo_root, ".toolchain")
    candidates += sorted(glob.glob(os.path.join(toolchain, "ndk*")))
    candidates += sorted(glob.glob(os.path.join(
        toolchain, "android-sdk", "ndk", "*")))
    candidates.append(os.path.join(toolchain, "android-sdk", "ndk-bundle"))
    for cand in candidates:
        if cand and os.path.isdir(os.path.join(
                cand, "toolchains", "llvm", "prebuilt")):
            return cand
    return None


def _ndk_clang(ndk, abi, min_api, cpp=False):
    triple = _ABI_TRIPLE[abi]
    name = f"{triple}{min_api}-clang" + ("++" if cpp else "")
    hits = glob.glob(os.path.join(
        ndk, "toolchains", "llvm", "prebuilt", "*", "bin", name))
    return hits[0] if hits else None


def _jni_include(repo_root):
    for base in (os.path.join(repo_root, ".toolchain", "jdk"),
                 os.environ.get("JAVA_HOME") or ""):
        inc = os.path.join(base, "include")
        if base and os.path.isfile(os.path.join(inc, "jni.h")):
            return inc
    return None


def compile_native(project_dir, cfg, work_dir, repo_root=None):
    """يجمع مصادر native/ + الجسر المولّد لكل abi.

    يرجع (libs, info): libs قائمة (مسار .so، arcname في APK)،
    info قاموس تقرير (المترجم المستخدم وصدق الـfallback)."""
    repo_root = repo_root or REPO_ROOT
    os.makedirs(work_dir, exist_ok=True)
    bridge = os.path.join(work_dir, "sahl_native_bridge.c")
    with open(bridge, "w", encoding="utf-8") as f:
        f.write(generate_bridge_c(cfg["functions"]))
    sources = [os.path.join(project_dir, s) for s in cfg["sources"]]
    cpp = any(s.endswith((".cpp", ".cc")) for s in sources)
    ndk = find_ndk(repo_root)
    host_clang = shutil.which("clang")
    libs, compilers = [], []
    for abi in cfg["abi"]:
        out = os.path.join(work_dir, abi, f"lib{cfg['library']}.so")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        ndk_cc = _ndk_clang(ndk, abi, cfg["min_api"], cpp) if ndk else None
        if ndk_cc:
            cmd = [ndk_cc, "-shared", "-fPIC", "-O2",
                   f"-Wl,-soname,lib{cfg['library']}.so",
                   "-o", out] + sources + [bridge]
            if cpp:
                cmd.append("-static-libstdc++")
            compilers.append(f"NDK clang ({os.path.basename(ndk_cc)})")
        elif host_clang:
            if cpp:
                raise SahlError(
                    "مصادر C++ ناتيف محتاجة Android NDK (libc++) ومفيش "
                    "NDK في .toolchain — ثبت NDK أو اكتب C")
            jni = _jni_include(repo_root)
            if not jni:
                raise SahlError(
                    "مفيش NDK ومفيش jni.h في JDK الـ.toolchain — "
                    "مش قادر أجمع الناتيف")
            shim = os.path.join(work_dir, "shim")
            os.makedirs(shim, exist_ok=True)
            with open(os.path.join(shim, "stdio.h"), "w") as f:
                f.write("#pragma once\ntypedef struct FILE FILE;\n")
            triple = f"{_ABI_TRIPLE[abi]}{cfg['min_api']}"
            cmd = [host_clang, "-target", triple, "-shared", "-fPIC",
                   "-nostdlib", "-fno-stack-protector", "-O2",
                   f"-Wl,-soname,lib{cfg['library']}.so",
                   "-I" + shim, "-I" + jni,
                   "-I" + os.path.join(jni, "linux"),
                   "-o", out] + sources + [bridge]
            compilers.append(
                f"host clang cross freestanding ({triple}, من غير NDK)")
        else:
            raise SahlError(
                "مفيش NDK ولا clang لتجميع الناتيف — ثبت Android NDK "
                "في .toolchain/ndk أو clang على الجهاز")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            hint = ""
            if not ndk_cc:
                hint = ("\nملحوظة: مفيش Android NDK في .toolchain، "
                        "فالـfallback freestanding بس (من غير libc "
                        "headers) — ثبت NDK عشان كود C كامل بـlibc")
            raise SahlError(
                "تجميع الناتيف فشل:\n"
                + (proc.stderr or proc.stdout)[:2000] + hint)
        if not ndk_cc:
            _check_undefined(out)
        libs.append((out, f"lib/{abi}/lib{cfg['library']}.so"))
    info = {"library": cfg["library"], "functions": cfg["functions"],
            "abi": cfg["abi"], "sources": cfg["sources"],
            "compiler": compilers[0] if compilers else None,
            "ndk": bool(ndk),
            "so_bytes": sum(os.path.getsize(p) for p, _a in libs)}
    return libs, info


def _check_undefined(so_path):
    """fallback من غير libc: أي رمز غير محلول = .so هيقع عند التحميل."""
    nm = shutil.which("nm") or shutil.which("llvm-nm")
    if not nm:
        return
    proc = subprocess.run([nm, "-D", "-u", so_path],
                          capture_output=True, text=True)
    undef = [ln.split()[-1] for ln in proc.stdout.splitlines()
             if ln.strip() and " U " in ln]
    if undef:
        raise SahlError(
            "كود الناتيف بيستخدم رموز libc (" + "، ".join(undef[:8]) +
            ") ومفيش Android NDK في .toolchain — الـfallback الحالي "
            "freestanding بس. ثبت NDK عشان libc كاملة، أو شيل "
            "استخدام libc من كود الـC")


def compile_native_host(project_dir, cfg, work_dir):
    """إثبات مضيف: نفس المصادر والجسر كـ.so لمعمارية الجهاز الحالي
    (تتحمل بـctypes في الاختبارات وتنادي الدوال المعلنة مباشرة)."""
    os.makedirs(work_dir, exist_ok=True)
    bridge = os.path.join(work_dir, "sahl_native_bridge.c")
    with open(bridge, "w", encoding="utf-8") as f:
        f.write(generate_bridge_c(cfg["functions"]))
    jni = _jni_include(REPO_ROOT)
    out = os.path.join(work_dir, f"lib{cfg['library']}.so")
    cc = shutil.which("clang") or shutil.which("gcc") or shutil.which("cc")
    if not cc or not jni:
        raise SahlError("مفيش مترجم C أو jni.h لإثبات المضيف")
    cmd = [cc, "-shared", "-fPIC", "-O2", "-I" + jni,
           "-I" + os.path.join(jni, "linux"), "-o", out] + \
        [os.path.join(project_dir, s) for s in cfg["sources"]] + [bridge]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SahlError("تجميع إثبات المضيف فشل:\n" + proc.stderr[:2000])
    return out


# ---------------- SBOM (CycloneDX) ----------------

def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def generate_sbom(project_dir):
    """CycloneDX 1.5 SBOM من sahl.json + sahl.lock.json + native.

    التبعيات المباشرة من الإعلان، والمتعدية وبصماتها من القفل لو
    موجود (من غير شبكة ومن غير تنزيل)."""
    from .deps import load_project_deps
    cfg_path = os.path.join(project_dir, "sahl.json")
    if not os.path.isfile(cfg_path):
        raise SahlError(f"sbom محتاجة مجلد مشروع فيه sahl.json: {project_dir}")
    raw = json.load(open(cfg_path, encoding="utf-8"))
    report = load_project_deps(project_dir)
    if report.errors:
        raise SahlError("تبعيات فيها أخطاء:\n- " + "\n- ".join(report.errors))
    lock = {}
    lock_path = os.path.join(project_dir, "sahl.lock.json")
    if os.path.isfile(lock_path):
        lock = json.load(open(lock_path, encoding="utf-8"))
    lock_by_coord = {e.get("coordinate"): e
                     for e in lock.get("dependencies", [])
                     if e.get("coordinate")}
    components, seen_refs = [], set()

    def add_component(comp):
        ref = comp["bom-ref"]
        if ref not in seen_refs:
            seen_refs.add(ref)
            components.append(comp)

    for dep in report.dependencies:
        comp = {"type": "library", "name": dep.artifact or dep.name,
                "bom-ref": dep.coordinate or f"{dep.kind}:{dep.name}",
                "properties": [{"name": "sahl:direct", "value": "true"},
                               {"name": "sahl:scope", "value": dep.scope}]}
        if dep.version:
            comp["version"] = dep.version
        if dep.group:
            comp["group"] = dep.group
        if dep.coordinate:
            comp["purl"] = (f"pkg:maven/{dep.group}/{dep.artifact}"
                            f"@{dep.version}")
        if dep.license:
            comp["licenses"] = [{"license": {"id": dep.license}}]
        entry = lock_by_coord.get(dep.coordinate) or {}
        sha = entry.get("sha256") or dep.sha256
        if sha:
            comp["hashes"] = [{"alg": "SHA-256", "content": sha}]
        if dep.url:
            comp["externalReferences"] = [{"type": "vcs", "url": dep.url}]
        add_component(comp)
    for entry in lock.get("resolved", []):
        coord = entry.get("coordinate")
        if not coord or coord in seen_refs:
            continue
        comp = {"type": "library", "name": entry.get("artifact") or coord,
                "bom-ref": coord,
                "properties": [{"name": "sahl:direct", "value": "false"}]}
        if entry.get("version"):
            comp["version"] = entry["version"]
        if entry.get("group"):
            comp["group"] = entry["group"]
            comp["purl"] = (f"pkg:maven/{entry['group']}/"
                            f"{entry.get('artifact')}@{entry.get('version')}")
        if entry.get("sha256"):
            comp["hashes"] = [{"alg": "SHA-256",
                               "content": entry["sha256"]}]
        # ترخيص المتعدية من كتالوج التبعيات لو الإحداثيات معروفة فيه
        from .deps import CATALOG
        for known in CATALOG.values():
            if any(coord.startswith(p) for p in known["prefixes"]):
                comp["licenses"] = [{"license": {"id": known["license"]}}]
                break
        add_component(comp)
    # مكتبة تشغيل سهل نفسها داخلة كل APK — لازم تبقى في الـSBOM بترخيصها
    add_component({
        "type": "library", "name": "sahl-runtime",
        "bom-ref": f"sahl-runtime:{__version__}", "version": __version__,
        "licenses": [{"license": {"id": "MIT"}}],
        "properties": [{"name": "sahl:direct", "value": "true"},
                       {"name": "sahl:scope", "value": "runtime"}]})
    # خطوط مضمنة بترخيص OFL جنبها (assets/fonts/OFL.txt)
    ofl = os.path.join(project_dir, "assets", "fonts", "OFL.txt")
    if os.path.isfile(ofl):
        add_component({
            "type": "file", "name": "bundled-fonts",
            "bom-ref": "assets:fonts",
            "licenses": [{"license": {"id": "OFL-1.1"}}],
            "hashes": [{"alg": "SHA-256", "content": _sha256_file(ofl)}],
            "properties": [{"name": "sahl:direct", "value": "true"}]})
    native = parse_native_config(raw, project_dir)
    if native:
        hashes = []
        for src in native["sources"]:
            full = os.path.join(project_dir, src)
            if os.path.isfile(full):
                hashes.append({"alg": "SHA-256",
                               "content": _sha256_file(full)})
        add_component({
            "type": "library", "name": f"lib{native['library']}.so",
            "bom-ref": f"native:{native['library']}",
            "hashes": hashes,
            "properties": [
                {"name": "sahl:native-abi",
                 "value": ",".join(native["abi"])},
                {"name": "sahl:native-functions",
                 "value": ",".join(native["functions"])}]})
    app_ref = f"app:{raw.get('package', 'com.mostafa.sahlapp')}"
    return {
        "bomFormat": "CycloneDX", "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}", "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "tools": [{"vendor": "Sahl", "name": "sahlc",
                       "version": __version__}],
            "component": {"type": "application",
                          "name": raw.get("name", "تطبيق سهل"),
                          "version": raw.get("version", "1.0.0"),
                          "bom-ref": app_ref}},
        "components": components,
        "dependencies": [{"ref": app_ref,
                          "dependsOn": [c["bom-ref"]
                                        for c in components]}]}


def write_sbom(project_dir, out=None):
    sbom = generate_sbom(project_dir)
    out = out or os.path.join(project_dir, "sbom.cdx.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(sbom, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out, sbom
