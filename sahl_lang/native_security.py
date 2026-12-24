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

اتفاقية الـC (موجة 25): الاسم القديم "add" يعني
`double add(double, double)`، أو توقيع مكتوب النوع
{"name": "sum", "args": ["double_array"], "returns": "double"}
بأنواع double/int/long/bool/string/double_array/callback/void.
المترجم بيولد جسر JNI مكتوب النوع (دالة لكل دالة معلنة) مع تحقق
قبل النداء ورد نداء سهل متزامن من C، فمن سهل:
`ناتيف("add", 2, 3)` بترجع 5. التفاصيل docs/native-wave25.md.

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


# أنواع الربط الناتيف الآمن (موجة 25): كل نوع ليه شكل C وJNI وJava
# محدد، والمترجم بيولد دالة JNI مكتوبة النوع لكل دالة معلنة بدل
# التوزيع بالاسم على double(double,double) بس. الشكل القديم
# "add" لسه شغال وبيعني double add(double, double).
NATIVE_TYPES = ("double", "int", "long", "bool", "string",
                "double_array", "callback", "void")
_TYPE_ALIASES = {
    "double": "double", "عدد": "double", "عشري": "double",
    "int": "int", "صحيح": "int",
    "long": "long", "صحيح_طويل": "long",
    "bool": "bool", "منطقي": "bool",
    "string": "string", "نص": "string",
    "double_array": "double_array", "مصفوفة_عدد": "double_array",
    "callback": "callback", "رد_نداء": "callback", "دالة_رد": "callback",
    "void": "void", "فارغ": "void", "لا_شيء": "void",
}
_C_KEYWORDS = {
    "auto", "break", "case", "char", "const", "continue", "default",
    "do", "else", "enum", "extern", "float", "for", "goto", "if",
    "inline", "int", "long", "register", "restrict", "return",
    "short", "signed", "sizeof", "static", "struct", "switch",
    "typedef", "union", "unsigned", "void", "volatile", "while",
    "main", "JNI_OnLoad", "JNI_OnUnload",
}
_RESERVED_LIBRARIES = {"c", "m", "dl", "log", "android", "jnigraphics",
                       "stdc++", "z"}
_NATIVE_KEYS = {"library", "sources", "functions", "abi", "min_api"}
_FN_KEYS = {"name", "الاسم", "args", "المعاملات", "returns", "يرجع"}


def _native_type(value, where):
    if not isinstance(value, str) or value not in _TYPE_ALIASES:
        raise SahlError(
            f"sahl.json: نوع ناتيف غلط «{value}» في {where} — الأنواع: "
            + "، ".join(NATIVE_TYPES)
            + " (أو بالعربي: عدد/صحيح/صحيح_طويل/منطقي/نص/"
              "مصفوفة_عدد/رد_نداء/فارغ)")
    return _TYPE_ALIASES[value]


def parse_native_signature(entry):
    """دالة معلنة -> {name, args, returns, legacy} مطبّعة ومفحوصة.

    "add" القديمة = double add(double, double). الشكل المكتوب:
    {"name": "sum", "args": ["double_array"], "returns": "double"}
    (مفاتيح عربية الاسم/المعاملات/يرجع شغالة كمان)."""
    if isinstance(entry, str):
        name, args, returns, legacy = entry, ["double", "double"], \
            "double", True
    elif isinstance(entry, dict):
        unknown = sorted(set(entry) - _FN_KEYS)
        if unknown:
            raise SahlError(
                "sahl.json: مفاتيح دالة ناتيف مش معروفة: "
                + "، ".join(unknown)
                + " — المعروف: name/args/returns")
        name = entry.get("name", entry.get("الاسم"))
        raw_args = entry.get("args", entry.get("المعاملات", []))
        if not isinstance(raw_args, list):
            raise SahlError(
                f"sahl.json: معاملات الدالة الناتيف «{name}» لازم "
                "تكون قائمة أنواع، مثال: [\"string\", \"int\"]")
        args = [_native_type(a, f"معاملات «{name}»") for a in raw_args]
        returns = _native_type(
            entry.get("returns", entry.get("يرجع", "double")),
            f"رجوع «{name}»")
        legacy = False
    else:
        raise SahlError(
            "sahl.json: كل دالة في native.functions لازم تكون اسم "
            "نص (double name(double, double)) أو قاموس "
            "{name, args, returns}")
    if not isinstance(name, str) or not _FN_RE.match(name):
        raise SahlError(
            f"sahl.json: اسم دالة ناتيف غلط «{name}» — حروف لاتينية "
            "وأرقام و_ وبيبدأ بحرف أو _")
    if name in _C_KEYWORDS or name.startswith("sahl_"):
        raise SahlError(
            f"sahl.json: اسم الدالة الناتيف «{name}» محجوز "
            "(كلمة C أو بادئة sahl_ بتاعة الجسر المولّد)")
    if len(args) > 6:
        raise SahlError(
            f"sahl.json: الدالة الناتيف «{name}» ليها {len(args)} "
            "معامل — الحد 6 عشان الربط يفضل آمن وبسيط")
    if "void" in args:
        raise SahlError(
            f"sahl.json: «void» مش نوع معامل في الدالة «{name}» — "
            "هي نوع رجوع بس")
    if args.count("callback") > 1:
        raise SahlError(
            f"sahl.json: الدالة الناتيف «{name}» فيها أكتر من "
            "رد_نداء — الحد رد نداء واحد لكل دالة (بيتنادى "
            "متزامناً على نفس الخيط وبيتسلسل بقفل)")
    if returns in ("double_array", "callback"):
        raise SahlError(
            f"sahl.json: الدالة الناتيف «{name}» ماينفعش ترجع "
            f"«{returns}» — ملكية الذاكرة مش آمنة عبر JNI؛ "
            "ارجع عدد/صحيح/منطقي/نص/فارغ")
    return {"name": name, "args": args, "returns": returns,
            "legacy": legacy}


def signature_text(sig):
    """add(double,double)->double — لعرض دوال_ناتيف والتوثيق."""
    return (f"{sig['name']}({','.join(sig['args'])})"
            f"->{sig['returns']}")


def normalize_signatures(functions):
    """قائمة أسماء قديمة أو توقيعات -> توقيعات مطبّعة (من غير تكرار)."""
    sigs, seen = [], set()
    for entry in functions or []:
        sig = entry if isinstance(entry, dict) and "legacy" in entry \
            else parse_native_signature(entry)
        if sig["name"] in seen:
            raise SahlError(
                f"sahl.json: الدالة الناتيف «{sig['name']}» معلنة "
                "مرتين في native.functions")
        seen.add(sig["name"])
        sigs.append(sig)
    if len(sigs) > 64:
        raise SahlError("sahl.json: native.functions حدها 64 دالة")
    return sigs


def parse_native_config(raw, project_dir=None):
    """قسم native في sahl.json -> قاموس مطبّع أو None لو مش موجود.

    يرجع functions (أسماء، للتوافق) وsignatures (توقيعات مكتوبة
    النوع موجة 25). مفاتيح غريبة أو مكررة = خطأ صريح."""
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
    unknown = sorted(set(cfg) - _NATIVE_KEYS)
    if unknown:
        raise SahlError(
            "sahl.json: مفاتيح native مش معروفة: " + "، ".join(unknown)
            + " — المعروف: library/sources/functions/abi/min_api")
    library = cfg.get("library", "sahlnative")
    if not isinstance(library, str) or not _LIB_RE.match(library):
        raise SahlError(f"sahl.json: native.library غلط «{library}» — "
                        "حروف وأرقام و_ بس، مثال: sahlnative")
    if library in _RESERVED_LIBRARIES:
        raise SahlError(
            f"sahl.json: native.library «{library}» اسم مكتبة نظام "
            "محجوز — اختار اسم خاص بتطبيقك")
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
    if len(set(sources)) != len(sources):
        raise SahlError("sahl.json: native.sources فيها ملف مكرر — "
                        "التكرار بيعرّف نفس الرموز مرتين")
    for src in sources:
        if os.path.isabs(src) or ".." in src.split("/"):
            raise SahlError(f"sahl.json: مصدر ناتيف بره المشروع «{src}»")
        if not src.endswith((".c", ".cpp", ".cc")):
            raise SahlError(f"sahl.json: مصدر ناتيف «{src}» لازم .c أو .cpp")
        if project_dir and not os.path.isfile(
                os.path.join(project_dir, src)):
            raise SahlError(f"ملف الناتيف مش موجود: {src} (من sahl.json)")
    raw_functions = cfg.get("functions", [])
    if not isinstance(raw_functions, list) or not raw_functions:
        raise SahlError(
            "sahl.json: native.functions لازم تكون قائمة دوال C، "
            "مثال: [\"add\", {\"name\": \"sum\", "
            "\"args\": [\"double_array\"], \"returns\": \"double\"}]")
    signatures = normalize_signatures(raw_functions)
    abi = cfg.get("abi", ["arm64-v8a"])
    if isinstance(abi, str):
        abi = [abi]
    if not isinstance(abi, list) or not abi or \
            any(a not in _ABI_TRIPLE for a in abi):
        raise SahlError("sahl.json: native.abi لازم تكون من: "
                        + "، ".join(sorted(_ABI_TRIPLE)))
    abi = list(dict.fromkeys(abi))
    min_api = cfg.get("min_api", 26)
    if isinstance(min_api, bool) or not isinstance(min_api, int) \
            or not 21 <= min_api <= 34:
        raise SahlError("sahl.json: native.min_api رقم بين 21 و34")
    return {"library": library, "sources": list(sources),
            "functions": [sig["name"] for sig in signatures],
            "signatures": signatures,
            "abi": abi, "min_api": min_api}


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

_C_ARG = {"double": "double", "int": "int", "long": "long long",
          "bool": "int", "string": "const char *"}
_C_RET = dict(_C_ARG, void="void")
_JNI_TYPE = {"double": "jdouble", "int": "jint", "long": "jlong",
             "bool": "jboolean", "string": "jstring",
             "double_array": "jdoubleArray", "callback": "jobject",
             "void": "void"}
_JAVA_TYPE = {"double": "double", "int": "int", "long": "long",
              "bool": "boolean", "string": "String",
              "double_array": "double[]", "callback": "Object",
              "void": "void"}
_JNI_DEFAULT = {"double": "0", "int": "0", "long": "0",
                "bool": "JNI_FALSE", "string": "0", "void": ""}


def _jni_symbol(name):
    # JNI بيهرب _ على شكل _1 في اسم الرمز
    return ("Java_com_sahl_runtime_SahlNative_sahl_1n_1"
            + name.replace("_", "_1"))


def _c_decl(sig):
    params = []
    for i, t in enumerate(sig["args"]):
        if t == "double_array":
            params.append(f"const double *a{i}, int a{i}_len")
        elif t == "callback":
            params.append(f"double (*a{i})(double)")
        else:
            params.append(f"{_C_ARG[t]} a{i}")
    return (f"extern {_C_RET[sig['returns']]} {sig['name']}"
            f"({', '.join(params) if params else 'void'});")


_CALLBACK_C = r"""
/* رد النداء: دالة سهل بتتنادى من C متزامناً على نفس الخيط.
   السياق عام واحد بيتحفظ ويترجع حوالين كل نداء (تداخل على نفس
   الخيط شغال)، وJava بيسلسل نداءات رد النداء بقفل فمفيش خيطين
   بيكتبوا السياق في نفس الوقت. ممنوع C يخزن مؤشر رد النداء أو
   يناديه من خيط تاني أو بعد ما الدالة ترجع. */
typedef struct { JNIEnv *env; jobject fn; } SahlCbCtx;
static SahlCbCtx *sahl_cb_ctx = 0;

static double sahl_callback_trampoline(double x) {
    SahlCbCtx *ctx = sahl_cb_ctx;
    if (!ctx || !ctx->env || !ctx->fn) return 0;
    JNIEnv *env = ctx->env;
    if ((*env)->ExceptionCheck(env)) return 0;
    jclass rt = (*env)->FindClass(env, "com/sahl/runtime/SahlRT");
    if (!rt) return 0;
    jmethodID call_fn = (*env)->GetStaticMethodID(
        env, rt, "callFn",
        "(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;");
    jclass obj_cls = (*env)->FindClass(env, "java/lang/Object");
    jclass dbl_cls = (*env)->FindClass(env, "java/lang/Double");
    if (!call_fn || !obj_cls || !dbl_cls) return 0;
    jmethodID value_of = (*env)->GetStaticMethodID(
        env, dbl_cls, "valueOf", "(D)Ljava/lang/Double;");
    if (!value_of) return 0;
    jobject boxed = (*env)->CallStaticObjectMethod(
        env, dbl_cls, value_of, (jdouble) x);
    jobjectArray argv = (*env)->NewObjectArray(env, 1, obj_cls, boxed);
    if (!argv) return 0;
    jobject result = (*env)->CallStaticObjectMethod(
        env, rt, call_fn, ctx->fn, argv);
    double out = 0;
    if (!(*env)->ExceptionCheck(env)) {
        jclass num_cls = (*env)->FindClass(env, "java/lang/Number");
        if (result && num_cls &&
                (*env)->IsInstanceOf(env, result, num_cls)) {
            jmethodID double_value = (*env)->GetMethodID(
                env, num_cls, "doubleValue", "()D");
            if (double_value)
                out = (*env)->CallDoubleMethod(env, result, double_value);
        } else {
            jclass ex = (*env)->FindClass(
                env, "java/lang/RuntimeException");
            if (ex) (*env)->ThrowNew(env, ex,
                "رد نداء الناتيف لازم يرجع عدد");
        }
    }
    if (result) (*env)->DeleteLocalRef(env, result);
    (*env)->DeleteLocalRef(env, argv);
    if (boxed) (*env)->DeleteLocalRef(env, boxed);
    return out;
}
"""


def _bridge_fn_c(sig):
    name, args, ret = sig["name"], sig["args"], sig["returns"]
    jparams = ", ".join(f"{_JNI_TYPE[t]} a{i}"
                        for i, t in enumerate(args))
    lines = [
        f"JNIEXPORT {_JNI_TYPE[ret]} JNICALL {_jni_symbol(name)}(",
        f"        JNIEnv *env, jclass clazz"
        + (f", {jparams}" if jparams else "") + ") {",
        "    (void) clazz;",
    ]
    c_args, cleanup = [], []
    for i, t in enumerate(args):
        if t == "string":
            lines.append(
                f"    const char *c{i} = a{i} ? "
                f"(*env)->GetStringUTFChars(env, a{i}, 0) : 0;")
            lines.append(
                f"    if (a{i} && !c{i}) return "
                f"{_JNI_DEFAULT[ret]};".rstrip())
            c_args.append(f"c{i}")
            cleanup.append(
                f"    if (c{i}) (*env)->ReleaseStringUTFChars"
                f"(env, a{i}, c{i});")
        elif t == "double_array":
            lines.append(
                f"    jsize len{i} = a{i} ? "
                f"(*env)->GetArrayLength(env, a{i}) : 0;")
            lines.append(
                f"    jdouble *elems{i} = a{i} ? "
                f"(*env)->GetDoubleArrayElements(env, a{i}, 0) : 0;")
            lines.append(
                f"    if (a{i} && len{i} > 0 && !elems{i}) "
                f"return {_JNI_DEFAULT[ret]};".rstrip())
            c_args += [f"elems{i}", f"(int) len{i}"]
            cleanup.append(
                f"    if (elems{i}) (*env)->ReleaseDoubleArrayElements"
                f"(env, a{i}, elems{i}, JNI_ABORT);")
        elif t == "callback":
            lines.append(f"    SahlCbCtx ctx{i};")
            lines.append(f"    ctx{i}.env = env; ctx{i}.fn = a{i};")
            lines.append(
                f"    SahlCbCtx *prev{i} = sahl_cb_ctx;")
            lines.append(f"    sahl_cb_ctx = a{i} ? &ctx{i} : 0;")
            c_args.append("sahl_callback_trampoline")
            cleanup.append(f"    sahl_cb_ctx = prev{i};")
        elif t == "bool":
            c_args.append(f"(a{i} ? 1 : 0)")
        elif t == "long":
            c_args.append(f"(long long) a{i}")
        elif t == "int":
            c_args.append(f"(int) a{i}")
        else:
            c_args.append(f"(double) a{i}")
    call = f"{name}({', '.join(c_args)})"
    if ret == "void":
        lines.append(f"    {call};")
    elif ret == "string":
        lines.append(f"    const char *r = {call};")
    elif ret == "bool":
        lines.append(f"    int r = {call};")
    else:
        lines.append(f"    {_C_RET[ret]} r = {call};")
    if ret == "string":
        # النسخ قبل تحرير مدخلات النص: الراجع ممكن يشاور جوه مدخل
        lines += [
            "    jstring jr = 0;",
            "    if (!(*env)->ExceptionCheck(env)) {",
            "        if (!r) {",
            '            jclass ex = (*env)->FindClass(env,'
            ' "java/lang/RuntimeException");',
            "            if (ex) (*env)->ThrowNew(env, ex,",
            f'                "الدالة الناتيف «{name}» رجعت نص فارغ '
            '(NULL)");',
            "        } else {",
            "            jr = (*env)->NewStringUTF(env, r);",
            "        }",
            "    }",
        ]
        lines += cleanup
        lines.append("    return jr;")
    elif ret == "void":
        lines += cleanup
    elif ret == "bool":
        lines += cleanup
        lines.append("    return r ? JNI_TRUE : JNI_FALSE;")
    elif ret == "long":
        lines += cleanup
        lines.append("    return (jlong) r;")
    elif ret == "int":
        lines += cleanup
        lines.append("    return (jint) r;")
    else:
        lines += cleanup
        lines.append("    return (jdouble) r;")
    lines.append("}")
    return "\n".join(lines)


def generate_bridge_c(functions):
    """جسر JNI مكتوب النوع: دالة JNI لكل دالة معلنة (موجة 25).

    functions أسماء قديمة أو توقيعات. عقد الأمان: مؤشرات النص
    والمصفوفة ورد النداء صالحة أثناء النداء بس؛ النص الراجع
    بيتنسخ فوراً فماينفعش يكون ذاكرة محتاجة تحرير."""
    sigs = normalize_signatures(functions)
    parts = [
        "/* مولّد تلقائياً من مترجم سهل — جسر JNI مكتوب النوع،"
        " متعدلش فيه يدوياً.",
        "   توقيعات معلنة في sahl.json (native.functions):",
    ]
    parts += [f"   {signature_text(sig)}" for sig in sigs]
    parts += ["*/", "#include <jni.h>", ""]
    parts += [_c_decl(sig) for sig in sigs]
    if any("callback" in sig["args"] for sig in sigs):
        parts.append(_CALLBACK_C)
    parts += ["", "\n\n".join(_bridge_fn_c(sig) for sig in sigs), ""]
    return "\n".join(parts)


_JAVA_HELPERS = r"""
    private static RuntimeException bad(String msg) {
        return new RuntimeException(msg);
    }

    private static double numArg(Object v, String fn, int i) {
        if (v instanceof Boolean || !(v instanceof Number))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون عدد");
        double d = ((Number) v).doubleValue();
        if (Double.isNaN(d) || Double.isInfinite(d))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " عدد غير منتهي (NaN/لانهاية) مرفوض");
        return d;
    }

    private static int intArg(Object v, String fn, int i) {
        double d = numArg(v, fn, i);
        if (d != Math.floor(d) || d < Integer.MIN_VALUE
                || d > Integer.MAX_VALUE)
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون صحيح في مدى int");
        return (int) d;
    }

    private static long longArg(Object v, String fn, int i) {
        if (v instanceof Boolean || !(v instanceof Number))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون صحيح طويل");
        Number n = (Number) v;
        double d = n.doubleValue();
        if (Double.isNaN(d) || Double.isInfinite(d)
                || d != Math.floor(d))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون صحيح طويل");
        return n.longValue();
    }

    private static boolean boolArg(Object v, String fn, int i) {
        if (!(v instanceof Boolean))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون منطقي (صح/غلط)");
        return (Boolean) v;
    }

    private static String stringArg(Object v, String fn, int i) {
        if (!(v instanceof String))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون نص");
        String s = (String) v;
        if (s.length() > 4194304)
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " نص أطول من 4 مليون حرف مرفوض");
        if (s.indexOf(0) >= 0)
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " فيه حرف صفري NUL مرفوض في نص C");
        return s;
    }

    private static double[] arrayArg(Object v, String fn, int i) {
        if (v instanceof double[]) return (double[]) v;
        if (!(v instanceof java.util.List))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون قائمة أعداد (مصفوفة_عدد)");
        java.util.List<?> list = (java.util.List<?>) v;
        if (list.size() > 1000000)
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " مصفوفة أكبر من مليون عدد مرفوضة");
        double[] out = new double[list.size()];
        for (int k = 0; k < list.size(); k++)
            out[k] = numArg(list.get(k), fn, i);
        return out;
    }

    private static Object callbackArg(Object v, String fn, int i) {
        if (!(v instanceof SahlRT.SahlFn))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون دالة سهل (رد_نداء: عدد -> عدد)");
        return v;
    }

    private static Object wrapDouble(double r) {
        if (r == Math.floor(r) && Math.abs(r) < 9e15) return (long) r;
        return r;
    }

    private static void arity(Object[] a, String fn, int want,
                              boolean legacy) {
        int got = a.length - 1;
        boolean ok = legacy ? (got == want || got == want - 1)
                            : got == want;
        if (!ok)
            throw bad("الدالة الناتيف «" + fn + "» بتاخد " + want
                    + " معامل، جالها " + got);
    }

    private static Object argAt(Object[] a, int i) {
        return i + 1 < a.length ? a[i + 1] : 0L;
    }
"""


def _java_convert(t, i, fn):
    helper = {"double": "numArg", "int": "intArg", "long": "longArg",
              "bool": "boolArg", "string": "stringArg",
              "double_array": "arrayArg",
              "callback": "callbackArg"}[t]
    return f'{helper}(argAt(a, {i}), "{fn}", {i})'


def generate_native_java(library="sahlnative", signatures=None):
    """SahlNative.java مولّد: توزيع مكتوب النوع + تحقق صارم قبل
    أي نداء JNI (أنواع/مدى/حدود)، ورد النداء متسلسل بقفل."""
    sigs = normalize_signatures(signatures or [])
    sig_rows = ",\n            ".join(
        json.dumps(signature_text(sig), ensure_ascii=False)
        for sig in sigs)
    native_decls = "\n".join(
        f"    private static native {_JAVA_TYPE[sig['returns']]} "
        f"sahl_n_{sig['name']}("
        + ", ".join(f"{_JAVA_TYPE[t]} a{i}"
                    for i, t in enumerate(sig["args"]))
        + ");"
        for sig in sigs)
    cases = []
    for sig in sigs:
        conv = ", ".join(_java_convert(t, i, sig["name"])
                         for i, t in enumerate(sig["args"]))
        call = f"sahl_n_{sig['name']}({conv})"
        if sig["returns"] == "void":
            stmt = f"{call}; return null;"
        elif sig["returns"] == "double":
            stmt = f"return wrapDouble({call});"
        elif sig["returns"] in ("int", "long"):
            stmt = f"return (long) {call};"
        elif sig["returns"] == "string":
            stmt = (f"String r = {call}; if (r == null) throw bad("
                    f"\"الدالة الناتيف «{sig['name']}» رجعت نص "
                    f"فارغ\"); return r;")
        else:
            stmt = f"return {call};"
        if "callback" in sig["args"]:
            stmt = "synchronized (CALLBACK_LOCK) { " + stmt + " }"
        cases.append(
            f'            case "{sig["name"]}":\n'
            f'                arity(a, "{sig["name"]}", '
            f'{len(sig["args"])}, '
            f'{"true" if sig["legacy"] else "false"});\n'
            f"                {stmt}")
    switch_body = "\n".join(cases) if cases else \
        "            default: break;"
    if cases:
        switch_body += "\n            default: break;"
    template = r"""package com.sahl.runtime;

/** جسر الناتيف (JNI) مكتوب النوع: ناتيف("add", 2, 3) بتنادي دالة
 *  C في lib__LIBRARY__.so حسب توقيعات sahl.json. مولّد من المترجم.
 *  التحقق (نوع/مدى/حدود) بيحصل هنا قبل أي نداء ناتيف، ورد النداء
 *  بيتنادى متزامناً على نفس الخيط ومتسلسل بقفل. */
public final class SahlNative {
    private static final String LIBRARY = "__LIBRARY__";
    private static final String[] SIGNATURES = {__SIG_ROWS__};
    private static final Object CALLBACK_LOCK = new Object();
    private static final boolean LOADED;
    private static final String LOAD_ERROR;
    static {
        boolean ok = false;
        String error = "";
        try { System.loadLibrary(LIBRARY); ok = true; }
        catch (Throwable e) {
            error = e.getClass().getSimpleName() + ": "
                    + String.valueOf(e.getMessage());
        }
        LOADED = ok;
        LOAD_ERROR = error;
    }
    private SahlNative() {}

__NATIVE_DECLS__
__HELPERS__
    /** مكتبة_ناتيف(): اسم المكتبة الناتيف المعلنة. */
    public static Object libraryName(Object... a) { return LIBRARY; }

    /** هل_ناتيف_محمل(): هل الـ.so اتحملت فعلاً؟ */
    public static Object loaded(Object... a) { return LOADED; }

    /** دوال_ناتيف(): التوقيعات المعلنة كنصوص. */
    public static Object functions(Object... a) {
        return new java.util.ArrayList<>(
                java.util.Arrays.asList(SIGNATURES));
    }

    /** معلومات_ناتيف(): مكتبة/محمل/دوال/معمارية/خطأ تحميل. */
    public static Object info(Object... a) {
        java.util.Map<String, Object> out =
                new java.util.LinkedHashMap<>();
        out.put("المكتبة", LIBRARY);
        out.put("محمل", LOADED);
        out.put("الدوال", functions());
        out.put("المعمارية",
                System.getProperty("os.arch", ""));
        if (!LOADED) out.put("خطأ_تحميل", LOAD_ERROR);
        return out;
    }

    /** ناتيف("الاسم"، معاملات...): نداء دالة C معلنة ومكتوبة النوع. */
    public static Object call(Object... a) {
        if (a.length < 1 || !(a[0] instanceof String))
            throw bad("الدالة «ناتيف» أول قيمة لازم تكون اسم الدالة "
                    + "نص، مثال: ناتيف(\"add\", 2, 3)");
        String name = (String) a[0];
        if (!LOADED)
            throw bad("المكتبة الناتيف «" + LIBRARY + "» مش محملة ("
                    + LOAD_ERROR + ") — اتأكد إن sahl.json فيه قسم "
                    + "native وإن الـAPK فيه lib/<abi>/lib" + LIBRARY
                    + ".so لمعمارية الهاتف");
        switch (name) {
__SWITCH__
        }
        throw bad("دالة ناتيف مش معلنة في sahl.json "
                + "(native.functions): «" + name + "» — المعلن: "
                + String.join("، ", SIGNATURES));
    }
}
"""
    return (template.replace("__LIBRARY__", library)
            .replace("__SIG_ROWS__",
                     ("\n            " + sig_rows + "\n    ")
                     if sig_rows else "")
            .replace("__NATIVE_DECLS__", native_decls)
            .replace("__HELPERS__", _JAVA_HELPERS)
            .replace("__SWITCH__", switch_body))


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
        sigs = cfg.get("signatures") or normalize_signatures(
        cfg["functions"])
    with open(bridge, "w", encoding="utf-8") as f:
        f.write(generate_bridge_c(sigs))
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
                   "-fvisibility=hidden", "-fstack-protector-strong",
                   "-D_FORTIFY_SOURCE=2",
                   "-Wl,-z,relro,-z,now", "-Wl,--no-undefined",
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
                   "-fvisibility=hidden",
                   "-Wl,-z,relro,-z,now", "-Wl,--no-undefined",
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
        _verify_so(out, abi, sigs)
        libs.append((out, f"lib/{abi}/lib{cfg['library']}.so"))
    info = {"library": cfg["library"], "functions": cfg["functions"],
            "signatures": [signature_text(sig) for sig in sigs],
            "abi": cfg["abi"], "sources": cfg["sources"],
            "compiler": compilers[0] if compilers else None,
            "ndk": bool(ndk),
            "so_bytes": sum(os.path.getsize(p) for p, _a in libs)}
    return libs, info



_ABI_ELF_MACHINE = {"arm64-v8a": 183, "armeabi-v7a": 40,
                    "x86_64": 62, "x86": 3}


def _verify_so(so_path, abi, sigs):
    """تحقق ABI بعد التجميع: ELF machine مطابق للـabi المعلنة وكل
    رمز JNI مولّد موجود ومصدّر — .so غلط المعمارية أو ناقص رمز
    بيفشل البناء برسالة عربية بدل ما يقع على الهاتف."""
    with open(so_path, "rb") as f:
        head = f.read(20)
    if len(head) < 20 or head[:4] != b"\x7fELF":
        raise SahlError(f"المكتبة الناتيف {so_path} مش ELF صالح")
    machine = int.from_bytes(head[18:20], "little")
    want = _ABI_ELF_MACHINE[abi]
    if machine != want:
        raise SahlError(
            f"المكتبة الناتيف معمارية ELF {machine} مش مطابقة "
            f"لـabi المعلنة {abi} ({want})")
    nm = shutil.which("nm") or shutil.which("llvm-nm")
    if not nm:
        return
    proc = subprocess.run([nm, "-D", "--defined-only", so_path],
                          capture_output=True, text=True)
    exported = {ln.split()[-1] for ln in proc.stdout.splitlines()
                if ln.strip()}
    missing = [_jni_symbol(sig["name"]) for sig in sigs
               if _jni_symbol(sig["name"]) not in exported]
    if missing:
        raise SahlError(
            "رموز JNI ناقصة من المكتبة الناتيف: "
            + "، ".join(missing))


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
    sigs = cfg.get("signatures") or normalize_signatures(
        cfg["functions"])
    with open(bridge, "w", encoding="utf-8") as f:
        f.write(generate_bridge_c(sigs))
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
                 "value": ",".join(native["functions"])},
                {"name": "sahl:native-signatures",
                 "value": ";".join(
                     signature_text(sig)
                     for sig in native["signatures"])}]})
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
