"""إصدار إنتاجي (release) لسهل: APK موقّع بمفتاحك + R8 + محاولة AAB.

    python3 sahlc.py release myapp -o app-release.apk \
        --keystore release.keystore --alias sahl-release
    # كلمة سر المفتاح من البيئة بس (مش سطر أوامر عشان متتسجلش):
    SAHL_KEYSTORE_PASSWORD=... SAHL_KEY_PASSWORD=...

- لو الـkeystore مش موجود بيتولد بـkeytool (RSA 2048، صلاحية 10000 يوم).
- R8 (لو r8.jar موجود في SDK): تصغير/إزالة كود ميت حقيقي مع قواعد
  keep للمكونات اللي بتتنادى بالانعكاس (reflection) أو من المانيفست.
  لو R8 مش موجود أو فشل: بناء d8 عادي + تقرير أحجام صريح في التقرير.
- AAB: محاولة بـbundletool لو موجود (SAHL_BUNDLETOOL أو PATH)؛ لو مش
  موجود بيتسجل في التقرير بصراحة وبيتسلم APK موقّع (مش AAB مزيف).
- كلمات السر عمرها ما بتتطبع ولا بتتكتب في التقرير.
- موجة 33: تبعيات Maven المعلنة بتتربط في release زي build
  بالظبط (AAR/JAR في dex/res/manifest/assets/jni + جسور
  Lottie/Gecko/AndroidX) من الكاش الأوفلاين؛ التنزيل بس
  بـ--fetch-deps صراحة. حزم المكتبات بتفضل بأسمائها في R8
  (مكونات مانيفست/انعكاس المكتبة)، والتطبيق/runtime بيتعتموا.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

from . import __version__
from .ast_utils import component_functions, icon_names, walk_stmts
from .android_plus import (activity_filters_xml, app_children_xml,
                           collect_components, generated_files)
from .codegen import transpile
from .errors import SahlError
from .deps import load_project_deps, resolve_dependencies
from .project import (GECKO_BRIDGE_JAVA, LOTTIE_BRIDGE_JAVA, REPO_ROOT,
                      _extract_aar, _merge_library_manifests,
                      _project_assets, d8_command,
                      find_r8_jar, find_toolchain,
                      generate_app_icon, install_i18n_java,
                      integration_permissions, load_program,
                      manifest_xml, normalize_permissions, resolve_target,
                      slugify, write_hardening_res, write_i18n_res)
from .semantic import analyze

DEFAULT_ALIAS = "sahl-release"
DEFAULT_DNAME = "CN=Sahl, O=Mostafa, C=EG"


def version_code_of(version, override=None):
    """1.2.3 -> 10203. override يكسب دايماً؛ إصدار غلط = خطأ واضح."""
    if override is not None:
        code = int(override)
        if code <= 0:
            raise SahlError("versionCode لازم يكون رقم موجب")
        return code
    parts = str(version or "1.0.0").strip().split(".")
    nums = []
    for part in parts[:3]:
        m = re.match(r"^(\d+)", part)
        if not m:
            raise SahlError(
                f"إصدار «{version}» مش بصيغة أرقام (مثال 1.2.3) — "
                "صلحه في sahl.json أو مرر --version-code")
        nums.append(int(m.group(1)))
    while len(nums) < 3:
        nums.append(0)
    return nums[0] * 10000 + nums[1] * 100 + nums[2]


def _passwords(store_password=None, key_password=None):
    store = store_password or os.environ.get("SAHL_KEYSTORE_PASSWORD")
    key = key_password or os.environ.get("SAHL_KEY_PASSWORD") or store
    return store, key


def _run(cmd, what):
    """تشغيل أداة بناء؛ الفشل = SahlError بآخر سطور الخطأ (من غير أسرار)."""
    env = dict(os.environ)
    jdk = os.path.join(REPO_ROOT, ".toolchain", "jdk")
    if os.path.isdir(jdk):
        env["JAVA_HOME"] = jdk
        env["PATH"] = os.path.join(jdk, "bin") + os.pathsep + env.get("PATH", "")
    masked, hide_next = [], False
    for c in cmd:
        if hide_next:
            masked.append("***")
            hide_next = False
        elif c in ("-storepass", "-keypass", "--ks-pass", "--key-pass"):
            masked.append(c)
            hide_next = True
        elif "pass:" in c:
            masked.append(c.split("pass:")[0] + "pass:***")
        else:
            masked.append(c)
    print("+", " ".join(masked))
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        tail = (r.stderr or r.stdout or "").strip()[-1500:]
        raise SahlError(f"فشل {what}:\n{tail}")
    return r


def generate_keystore(keystore, alias=DEFAULT_ALIAS, store_password=None,
                      key_password=None, dname=DEFAULT_DNAME):
    """توليد keystore إنتاجي بـkeytool. يرجع المسار؛ موجود أصلاً = خطأ."""
    store, key = _passwords(store_password, key_password)
    if not store:
        raise SahlError(
            "محتاج كلمة سر للـkeystore: حطها في متغير البيئة "
            "SAHL_KEYSTORE_PASSWORD (وممكن SAHL_KEY_PASSWORD لو مختلفة) "
            "— مش بتتكتب في سطر الأوامر عشان متتسجلش في تاريخ الشل")
    if len(store) < 6:
        raise SahlError("كلمة سر الـkeystore لازم 6 حروف على الأقل (شرط keytool)")
    keystore = os.path.abspath(keystore)
    if os.path.exists(keystore):
        raise SahlError(f"الـkeystore موجود أصلاً: {keystore} — مش هنكتب فوقه")
    _javac, keytool, _sdk = find_toolchain()
    if not os.path.exists(keytool):
        raise SahlError(f"مش لاقي keytool: {keytool} — ثبت JDK 17")
    os.makedirs(os.path.dirname(keystore) or ".", exist_ok=True)
    _run([keytool, "-genkeypair", "-keystore", keystore,
          "-storepass", store, "-keypass", key or store,
          "-alias", alias, "-keyalg", "RSA", "-keysize", "2048",
          "-validity", "10000", "-dname", dname], "توليد keystore")
    return keystore


def ensure_keystore(keystore, alias=DEFAULT_ALIAS, store_password=None,
                    key_password=None, dname=DEFAULT_DNAME):
    """موجود؟ استخدمه. مش موجود؟ ولّده. يرجع (path, generated_bool)."""
    if keystore and os.path.isfile(keystore):
        store, _key = _passwords(store_password, key_password)
        if not store:
            raise SahlError(
                "الـkeystore موجود بس كلمة سره مش معروفة: حط "
                "SAHL_KEYSTORE_PASSWORD في البيئة")
        return os.path.abspath(keystore), False
    return generate_keystore(keystore, alias, store_password,
                             key_password, dname), True


def find_r8(sdk):
    """r8.jar من cmdline-tools أو build-tools؛ None لو مش موجود."""
    candidates = [
        find_r8_jar(),  # .toolchain/r8*.jar الحديث بيكسب القديم
        os.path.join(sdk, "cmdline-tools", "latest", "lib", "r8.jar"),
        os.path.join(sdk, "build-tools", "34.0.0", "lib", "r8.jar"),
    ]
    for cand in candidates:
        if cand and os.path.isfile(cand):
            return cand
    return None


def find_bundletool():
    """bundletool من SAHL_BUNDLETOOL أو PATH أو .toolchain/bundletool*.jar.

    الـjar الرسمي من GitHub releases (google/bundletool) بيتحط في
    .toolchain/ جنب JDK/SDK وبيتلقط لوحده من غير متغيرات بيئة."""
    cand = os.environ.get("SAHL_BUNDLETOOL")
    if cand and os.path.isfile(cand):
        return cand
    found = shutil.which("bundletool")
    if found:
        return found
    toolchain = os.path.join(REPO_ROOT, ".toolchain")
    if os.path.isdir(toolchain):
        jars = sorted(fn for fn in os.listdir(toolchain)
                      if fn.startswith("bundletool") and fn.endswith(".jar"))
        if jars:
            return os.path.join(toolchain, jars[-1])
    return None


def _bundletool_cmd(bundletool):
    if bundletool.endswith(".jar"):
        javac, _kt, _sdk = find_toolchain()
        java = os.path.join(os.path.dirname(javac), "java")
        return [java, "-jar", bundletool]
    return [bundletool]


def verify_aab(bundletool, aab_path):
    """تحقق حقيقي من AAB: مدخلات zip الأساسية + bundletool validate.
    يرجع dict بالتقرير؛ الفشل بيتسجل صريح مش بيعدي ساكت."""
    report = {"entries": [], "has_manifest": False, "has_dex": False,
              "has_resources_pb": False, "bundletool_validate": None}
    with zipfile.ZipFile(aab_path) as z:
        names = z.namelist()
    report["entries"] = names
    report["has_manifest"] = "base/manifest/AndroidManifest.xml" in names
    report["has_dex"] = any(re.match(r"base/dex/classes\d*\.dex$", n)
                            for n in names)
    report["has_resources_pb"] = "base/resources.pb" in names
    if bundletool:
        try:
            _run(_bundletool_cmd(bundletool) +
                 ["validate", f"--bundle={aab_path}"],
                 "bundletool validate")
            report["bundletool_validate"] = "ok"
        except SahlError as e:
            report["bundletool_validate"] = f"failed: {e}"
    return report


def r8_keep_rules(package, obfuscate=False, lib_packages=None):
    """قواعد keep: المانيفست والانعكاس بيحتاجوا الأسماء دي ثابتة.

    - MainActivity وكل أصناف حزمة التطبيق: مساعدات المترجم بتنادي
      حقول/دوال الأصناف المولدة بالانعكاس بأسماء محسوبة (v_<hash>).
    - SahlMedia$NotifyReceiver مذكور في المانيفست.
    باقي مكتبة runtime بتتقلص شجرياً (tree-shaking) بجد.

    مع obfuscate (موجة 22): أسماء أصناف runtime والتطبيق بتتغير
    (ما عدا المذكور في المانيفست/الانعكاس بالاسم: MainActivity،
    SahlWidgetProvider*، SahlAndroid$*، NotifyReceiver، وSahlNative
    عشان اسم JNI)، وأعضاء أصناف التطبيق بتفضل بأسمائها عشان
    memberField بينادي الحقول v_<hash> بالانعكاس. ملف mapping
    بيطلع جنب الـAPK لفك تقارير الأعطال — احتفظ بيه مع كل إصدار.
    """
    base = f"""-keep class {package}.MainActivity {{ *; }}
-keep class com.sahl.runtime.SahlMedia$NotifyReceiver {{ *; }}
-keep class com.sahl.runtime.SahlAndroid$* {{ *; }}
-keepattributes Signature,Exceptions,InnerClasses,EnclosingMethod
-dontwarn android.**
"""
    # حزم المكتبات المربوطة بأسمائها: مكونات مانيفستها وانعكاسها
    # الداخلي (WorkManager/Room...) بيحتاجوا الاسم؛ قواعد
    # consumer-rules بتاعة الـAAR مش بتتقرا (حد صريح) فالاحتفاظ
    # بالحزمة هو البديل الآمن، والتطبيق/runtime بيتعتموا عادي.
    for lib_pkg in lib_packages or []:
        base += f"-keep class {lib_pkg}.** {{ *; }}\n"
        # تبعيات اختيارية للمكتبة (Room->paging مثلاً) مش مربوطة:
        # dontwarn بدل فشل R8 كله والرجوع d8 من غير تعتيم.
        base += f"-dontwarn {lib_pkg}.**\n"
    base += "-keep class com.sahl.deps.** { *; }\n"
    if not obfuscate:
        return base + f"-keep class {package}.** {{ *; }}\n"
    return base + f"""-keep class {package}.SahlWidgetProvider* {{ *; }}
-keep class com.sahl.runtime.SahlNative {{ *; }}
-keepclassmembers class {package}.** {{ *; }}
-keepclassmembers enum * {{ public static **[] values(); public static ** valueOf(java.lang.String); }}
-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile
-repackageclasses ''
-allowaccessmodification
"""


def keystore_info(keystore, alias=DEFAULT_ALIAS, store_password=None):
    """معلومات keystore من غير أسرار: alias/بصمة الشهادة/الصلاحية.

    بيقرا بـkeytool -list -v وكلمة السر من البيئة بس. يرجع dict
    أو يرمي SahlError عربي لو الملف/كلمة السر/الـalias غلط.
    """
    store, _key = _passwords(store_password)
    if not store:
        raise SahlError(
            "محتاج SAHL_KEYSTORE_PASSWORD في البيئة لقراءة الـkeystore")
    if not os.path.isfile(keystore):
        raise SahlError(f"الـkeystore مش موجود: {keystore}")
    _javac, keytool, _sdk = find_toolchain()
    r = _run([keytool, "-list", "-v", "-keystore", keystore,
              "-storepass", store, "-alias", alias],
             "keytool -list (اتأكد من كلمة السر والـalias)")
    info = {"keystore": os.path.abspath(keystore), "alias": alias}
    m = re.search(r"SHA256:\s*([0-9A-Fa-f:]+)", r.stdout)
    if m:
        info["cert_sha256"] = m.group(1).replace(":", "").lower()
    m = re.search(r"Owner:\s*(.+)", r.stdout)
    if m:
        info["owner"] = m.group(1).strip()
    m = re.search(r"Valid from:\s*(.+?)\s+until:\s*(.+)", r.stdout)
    if m:
        info["valid_from"] = m.group(1).strip()
        info["valid_until"] = m.group(2).strip()
    m = re.search(r"Signature algorithm name:\s*(\S+)", r.stdout)
    if m:
        info["signature_algorithm"] = m.group(1)
    info["is_debug_key"] = alias == "androiddebugkey" or \
        "CN=Android Debug" in info.get("owner", "")
    return info


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def release_manifest(package, app_name, permissions, icon, version_name,
                     version_code, components=None, adaptive=None,
                     extra_top_level="", extra_app_children=""):
    """مانيفست إنتاجي: versionCode/Name + debuggable=false صريح."""
    children = "\n".join(
        x for x in (app_children_xml(components or {}, package),
                    extra_app_children) if x)
    xml = manifest_xml(
        package, app_name, permissions, icon=icon,
        extra_top_level=extra_top_level,
        extra_app_children=children,
        activity_filters=activity_filters_xml(components or {}),
        adaptive=adaptive)
    xml = xml.replace(
        f'package="{package}">',
        f'package="{package}"\n    android:versionCode="{version_code}"\n'
        f'    android:versionName="{version_name}">', 1)
    xml = xml.replace("<application\n",
                      '<application\n        android:debuggable="false"\n', 1)
    return xml


def apk_entry_report(apk_path):
    """أحجام مدخلات الـAPK (تقرير تصغير/موارد صريح)."""
    entries = []
    with zipfile.ZipFile(apk_path) as z:
        for info in z.infolist():
            entries.append({"name": info.filename,
                            "size_bytes": info.file_size,
                            "compressed_bytes": info.compress_size})
    entries.sort(key=lambda e: -e["compressed_bytes"])
    return {
        "total_bytes": os.path.getsize(apk_path),
        "dex_bytes": sum(e["compressed_bytes"] for e in entries
                         if e["name"].endswith(".dex")),
        "resources_bytes": sum(e["compressed_bytes"] for e in entries
                               if e["name"].startswith(("res/", "resources"))),
        "assets_bytes": sum(e["compressed_bytes"] for e in entries
                            if e["name"].startswith("assets/")),
        "largest_entries": entries[:10],
    }


def _attempt_aab(bundletool, work, manifest, res_dir, android_jar,
                 dex_dir, assets, keystore, alias, store, key, out_aab,
                 lib_res_dirs=(), lib_packages=()):
    """محاولة AAB حقيقية بـbundletool. أي فشل يرجع (None, سبب) بصراحة."""
    if not bundletool:
        return None, ("bundletool مش موجود (حط SAHL_BUNDLETOOL أو ثبته في PATH) "
                      "— اتسلم APK موقّع بدل AAB، مفيش AAB مزيف")
    try:
        build_tools = os.path.dirname(os.path.dirname(android_jar))
        # android_jar = sdk/platforms/android-34/android.jar
        sdk = os.path.dirname(os.path.dirname(os.path.dirname(android_jar)))
        aapt2 = os.path.join(sdk, "build-tools", "34.0.0", "aapt2")
        compiled = os.path.join(work, "res-proto.zip")
        _run([aapt2, "compile", "--dir", res_dir, "-o", compiled],
             "aapt2 compile (AAB)")
        compiled_res = [compiled]
        for i, (_art, lib_res) in enumerate(lib_res_dirs):
            out_zip = os.path.join(work, f"res-proto-lib-{i}.zip")
            _run([aapt2, "compile", "--dir", lib_res, "-o", out_zip],
                 "aapt2 compile مكتبة (AAB)")
            compiled_res.append(out_zip)
        proto_apk = os.path.join(work, "proto.apk")
        link_cmd = [aapt2, "link", "--proto-format", "-o", proto_apk,
                    "-I", android_jar, "--manifest", manifest,
                    "--min-sdk-version", "26",
                    "--target-sdk-version", "34"]
        if lib_res_dirs:
            link_cmd.append("--auto-add-overlay")
            if lib_packages:
                link_cmd += ["--extra-packages",
                             ":".join(lib_packages)]
        _run(link_cmd + compiled_res, "aapt2 link proto (AAB)")
        module_dir = os.path.join(work, "aab-module")
        if os.path.isdir(module_dir):
            shutil.rmtree(module_dir)
        os.makedirs(os.path.join(module_dir, "manifest"))
        os.makedirs(os.path.join(module_dir, "dex"))
        with zipfile.ZipFile(proto_apk) as z:
            for name in z.namelist():
                if name == "AndroidManifest.xml":
                    dest = os.path.join(module_dir, "manifest", name)
                elif name == "resources.pb":
                    dest = os.path.join(module_dir, name)
                elif name.startswith("res/"):
                    dest = os.path.join(module_dir, name)
                else:
                    continue
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as f:
                    f.write(z.read(name))
        dex_files = sorted(fn for fn in os.listdir(dex_dir)
                           if re.match(r"classes\d*\.dex$", fn))
        if not dex_files:
            return None, "مفيش dex في مجلد البناء — AAB مستحيل"
        for fn in dex_files:
            shutil.copy(os.path.join(dex_dir, fn),
                        os.path.join(module_dir, "dex", fn))
        for full, arc in assets:
            dest = os.path.join(module_dir, arc)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(full, dest)
        module_zip = os.path.join(work, "base.zip")
        with zipfile.ZipFile(module_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for root, _dirs, files in os.walk(module_dir):
                for fn in files:
                    full = os.path.join(root, fn)
                    z.write(full, os.path.relpath(full, module_dir))
        cmd = _bundletool_cmd(bundletool) + [
            "build-bundle", f"--modules={module_zip}",
            f"--output={out_aab}"]
        if os.path.exists(out_aab):
            os.remove(out_aab)  # bundletool بيرفض يكتب فوق موجود
        _run(cmd, "bundletool build-bundle")
        # build-bundle بيطلع AAB غير موقّع؛ توقيع AAB الرسمي jarsigner
        javac, _kt, _sdk = find_toolchain()
        jarsigner = os.path.join(os.path.dirname(javac), "jarsigner")
        _run([jarsigner, "-keystore", keystore,
              "-storepass", store, "-keypass", key,
              "-sigalg", "SHA256withRSA", "-digestalg", "SHA-256",
              out_aab, alias], "jarsigner sign (AAB)")
        return out_aab, None
    except (SahlError, OSError, zipfile.BadZipFile) as e:
        return None, f"محاولة AAB فشلت: {e}"


def build_release(source_path, out_apk, keystore=None, alias=DEFAULT_ALIAS,
                  store_password=None, key_password=None,
                  dname=DEFAULT_DNAME, version_code=None, minify=True,
                  want_aab=False, out_aab=None, obfuscate=True,
                  expect_cert_sha256=None, allow_debug_key=False,
                  allow_secrets=False, fetch_deps=False, offline=False):
    """بناء إصدار إنتاجي موقّع. يرجع تقرير dict (وبيكتبه جنب الـAPK)."""
    started = time.time()
    target = resolve_target(source_path)
    cfg = target.config
    package = cfg.package if cfg else "com.mostafa.sahlapp"
    version_name = cfg.version if cfg else "1.0.0"
    vcode = version_code_of(version_name, version_code)
    store, key = _passwords(store_password, key_password)
    if not keystore:
        base = target.project_dir or os.getcwd()
        keystore = os.path.join(base, "build", "release.keystore")
    keystore, keystore_generated = ensure_keystore(
        keystore, alias, store, key, dname)

    # بوابات أمان الإصدار (موجة 22): مفتاح debug مرفوض، بصمة شهادة
    # متوقعة بتتفحص قبل البناء، ومسح أسرار في شجرة المشروع.
    ks_info = keystore_info(keystore, alias, store)
    if ks_info.get("is_debug_key") and not allow_debug_key:
        raise SahlError(
            "ده مفتاح debug (androiddebugkey) — إصدار الإنتاج لازم "
            "مفتاحك الخاص، أو مرر --allow-debug-key لو قاصد فعلاً")
    if expect_cert_sha256:
        want = expect_cert_sha256.replace(":", "").strip().lower()
        if ks_info.get("cert_sha256") != want:
            raise SahlError(
                "بصمة شهادة الـkeystore مش مطابقة للمتوقعة "
                f"(--expect-cert): المتوقعة {want[:16]}… والفعلية "
                f"{str(ks_info.get('cert_sha256'))[:16]}… — "
                "اتأكد إنك بتوقع بالمفتاح الصح قبل النشر")
    secret_findings = []
    if target.project_dir:
        from .wave22_security import scan_secrets
        secret_findings = scan_secrets(target.project_dir)
        high = [f for f in secret_findings if f["خطورة"] == "عالي"]
        if high and not allow_secrets:
            lines = "\n".join(
                f"- {f['ملف']}:{f['سطر']} {f['نوع']}" for f in high[:10])
            raise SahlError(
                "مسح الأسرار لقى أسرار عالية الخطورة في المشروع "
                "والبناء وقف:\n" + lines
                + "\nشيل السر وحطه في «احفظ_آمن»/بيئة، أو علّم السطر "
                "بـsahl:allow-secret لو مثال وهمي، أو --allow-secrets")

    javac, _keytool, sdk = find_toolchain()
    android_jar = os.path.join(sdk, "platforms", "android-34", "android.jar")
    build_tools = os.path.join(sdk, "build-tools", "34.0.0")
    for p in (javac, android_jar, os.path.join(build_tools, "aapt2"),
              os.path.join(build_tools, "apksigner")):
        if not os.path.exists(p):
            raise SahlError(
                f"مش لاقي أداة البناء: {p}\nثبت JDK 17 وAndroid SDK "
                "(platform 34 + build-tools 34) أو حطهم في .toolchain")

    program = load_program(target.entry, project_mode=target.is_project)
    strict = program.strict or bool(cfg is not None and cfg.strict_mode)
    errors = analyze(program.stmts, project_mode=target.is_project,
                     imported_stmts=program.imported_stmts, strict=strict)
    if errors:
        raise errors[0]
    java_code, app_name, permissions = transpile(
        program.sources[target.entry], package,
        base_dir=os.path.dirname(target.entry), filename=target.entry,
        project_mode=target.is_project, theme=cfg.theme if cfg else None,
        _program=program, strict=strict)
    if cfg and not program.app_name:
        app_name = cfg.name
    for perm in normalize_permissions(cfg.permissions if cfg else []) + \
            integration_permissions(cfg.integrations if cfg else []):
        if perm not in permissions:
            permissions.append(perm)
    android_components = collect_components(
        cfg.raw if cfg else {}, program.stmts, app_name)
    for perm in android_components["permissions"]:
        if perm not in permissions:
            permissions.append(perm)
    # ---- تبعيات Maven (موجة 33): نفس ربط build بالظبط ----
    # كاش أوفلاين افتراضياً؛ التنزيل بس بـfetch_deps صراحة.
    resolved = None
    abi_filters = None
    if target.is_project:
        deps_report = load_project_deps(target.project_dir)
        if deps_report.dependencies:
            if fetch_deps and offline:
                raise SahlError("--fetch-deps و--offline عكس بعض — اختار واحد")
            resolved = resolve_dependencies(
                target.project_dir, report=deps_report,
                fetch=fetch_deps and not offline)
            for w in resolved.warnings:
                if w not in deps_report.warnings:
                    print("تحذير تبعيات:", w)
            print(f"تبعيات مربوطة في release: "
                  f"{len(resolved.artifacts)} مكتبة، "
                  f"{resolved.total_bytes / 1048576:.2f}MB قبل الحزم")
            for art in resolved.artifacts:
                print(f"  {'مباشرة' if art.direct else 'متعدية'} "
                      f"{art.coordinate} [{art.packaging}] "
                      f"{(art.size_bytes or 0) / 1024:.0f}KB")
        raw_abi = (cfg.raw or {}).get("abiFilters") if cfg else None
        if isinstance(raw_abi, list) and raw_abi:
            abi_filters = [str(a) for a in raw_abi]

    build_base = target.project_dir or REPO_ROOT
    # مجلد عمل فريد لكل عملية: بناءان متوازيان ميدوسوش على بعض
    work = os.path.join(build_base, "build",
                        f"{slugify(app_name)}-release-{os.getpid()}")
    if os.path.isdir(work):
        shutil.rmtree(work)
    src_dir = os.path.join(work, "src")
    pkg_dir = os.path.join(src_dir, *package.split("."))
    os.makedirs(pkg_dir)
    final_source = java_code
    has_lottie = resolved is not None and any(
        a.group == "com.airbnb.android" and a.artifact.startswith("lottie")
        and a.runtime for a in resolved.artifacts)
    if has_lottie and "SahlUI.lottie(" in final_source:
        final_source = final_source.replace(
            "SahlUI.lottie(", "com.sahl.deps.SahlLottie.lottie(")
        bridge_dir = os.path.join(src_dir, "com", "sahl", "deps")
        os.makedirs(bridge_dir, exist_ok=True)
        with open(os.path.join(bridge_dir, "SahlLottie.java"), "w",
                  encoding="utf-8") as f:
            f.write(LOTTIE_BRIDGE_JAVA)
        print("متحرك: مربوط بمكتبة Lottie الحقيقية في release")
    has_gecko = resolved is not None and any(
        a.group == "org.mozilla.geckoview" and a.runtime
        for a in resolved.artifacts)
    if "com.sahl.deps.SahlGecko." in final_source:
        if not has_gecko:
            raise SahlError(
                "«متصفح_جيكو» محتاج تبعية GeckoView مربوطة فعلاً — "
                "ضيف repositories فيها "
                "\"https://maven.mozilla.org/maven2\" وdependencies "
                "فيها \"org.mozilla.geckoview:geckoview-arm64-v8a:"
                "<إصدار مثبّت>\" و\"abiFilters\": [\"arm64-v8a\"]، "
                "وبعدين python3 sahlc.py deps <project> --fetch "
                "(حوالي 94MB تنزيل — قرار حصة، مش تلقائي أبداً).")
        bridge_dir = os.path.join(src_dir, "com", "sahl", "deps")
        os.makedirs(bridge_dir, exist_ok=True)
        with open(os.path.join(bridge_dir, "SahlGecko.java"), "w",
                  encoding="utf-8") as f:
            f.write(GECKO_BRIDGE_JAVA)
        print("متصفح_جيكو: مربوط بمحرك GeckoView الحقيقي في release")
    from .androidx_bridges import install_bridges as _install_androidx
    _install_androidx(final_source, resolved, src_dir)
    with open(os.path.join(pkg_dir, "MainActivity.java"), "w",
              encoding="utf-8") as f:
        f.write(final_source)
    _widget_java, _widget_res = generated_files(android_components, package)
    for _rel, _content in _widget_java.items():
        _dest = os.path.join(src_dir, _rel)
        os.makedirs(os.path.dirname(_dest), exist_ok=True)
        with open(_dest, "w", encoding="utf-8") as f:
            f.write(_content)
    java_dirs = [os.path.join(REPO_ROOT, "runtime")]
    if cfg and cfg.integrations:
        for cand in (os.path.join(target.project_dir, "integrations", "android"),
                     os.path.join(REPO_ROOT, "integrations", "android")):
            if os.path.isdir(cand) and cand not in java_dirs:
                java_dirs.append(cand)
    for extra in java_dirs:
        for root, _dirs, files in os.walk(extra):
            for fn in files:
                if fn.endswith(".java"):
                    dest = os.path.join(
                        src_dir, os.path.relpath(os.path.join(root, fn), extra))
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    shutil.copy(os.path.join(root, fn), dest)
    install_i18n_java(src_dir, cfg)
    # تثبيت الشهادة والناتيف في release زي build العادي (موجة 22:
    # قبل كده release كان بيهملهم ساكت فالتثبيت مبيتطبقش في الإنتاج)
    native_libs = []
    if cfg is not None and cfg.security.get("pins"):
        from .native_security import generate_security_java
        gen_sec = os.path.join(
            src_dir, "com", "sahl", "runtime", "SahlSecurityConfig.java")
        with open(gen_sec, "w", encoding="utf-8") as f:
            f.write(generate_security_java(cfg.security["pins"]))
        print("تثبيت شهادة: " + "، ".join(sorted(cfg.security["pins"])))
    if cfg is not None and cfg.native:
        from .native_security import (compile_native,
                                      generate_native_java)
        native_libs, _native_info = compile_native(
            target.project_dir, cfg.native,
            os.path.join(work, "native"), repo_root=REPO_ROOT)
        gen_native = os.path.join(
            src_dir, "com", "sahl", "runtime", "SahlNative.java")
        with open(gen_native, "w", encoding="utf-8") as f:
            f.write(generate_native_java(
                cfg.native["library"],
                cfg.native.get("signatures")))
        print(f"ناتيف: lib{cfg.native['library']}.so "
              f"({', '.join(cfg.native['abi'])})")

    res_dir = os.path.join(work, "res")
    drawable = os.path.join(res_dir, "drawable")
    os.makedirs(drawable)
    from .project import ICON_XML
    with open(os.path.join(drawable, "ic_launcher.xml"), "w",
              encoding="utf-8") as f:
        f.write(ICON_XML)
    icon_ref = generate_app_icon(target.project_dir, cfg, drawable) \
        or "@drawable/ic_launcher"
    for _rel, _content in _widget_res.items():
        _dest = os.path.join(res_dir, _rel)
        os.makedirs(os.path.dirname(_dest), exist_ok=True)
        with open(_dest, "w", encoding="utf-8") as f:
            f.write(_content)
    # تحصين (allowBackup/cleartext) + strings.xml من locales
    write_hardening_res(res_dir)
    write_i18n_res(res_dir, cfg)

    # ---- فك الـAARs وتجميع أجزاء الربط (زي build، موجة 33) ----
    compile_jars, runtime_jars = [], []
    lib_res_dirs, lib_manifests, lib_packages = [], [], []
    aar_assets, aar_native_libs = [], []
    if resolved is not None:
        for art in resolved.artifacts:
            if art.packaging == "aar":
                dest = os.path.join(
                    work, "deps",
                    f"{art.group}-{art.artifact}-{art.version}")
                parts = _extract_aar(art.path, dest)
                jars = parts["jars"]
                if art.runtime:
                    if parts["res"]:
                        lib_res_dirs.append((art, parts["res"]))
                    if parts["manifest"]:
                        lib_manifests.append((parts["manifest"],
                                              parts["package"]))
                    if parts["package"] and parts["package"] != package \
                            and parts["package"] not in lib_packages:
                        lib_packages.append(parts["package"])
                    if parts["assets"]:
                        for root, _d, files in os.walk(parts["assets"]):
                            for fn in sorted(files):
                                full = os.path.join(root, fn)
                                rel = os.path.relpath(full, parts["assets"])
                                aar_assets.append(
                                    (full, "assets/"
                                     + rel.replace(os.sep, "/")))
                    if parts["jni"]:
                        for abi in sorted(os.listdir(parts["jni"])):
                            if abi_filters and abi not in abi_filters:
                                continue
                            abi_dir = os.path.join(parts["jni"], abi)
                            if not os.path.isdir(abi_dir):
                                continue
                            for fn in sorted(os.listdir(abi_dir)):
                                if fn.endswith(".so"):
                                    aar_native_libs.append(
                                        (os.path.join(abi_dir, fn),
                                         f"lib/{abi}/{fn}"))
            else:
                jars = [art.path]
            if art.compile:
                compile_jars += jars
            if art.runtime:
                runtime_jars += jars
    native_libs = native_libs + aar_native_libs
    extra_top, extra_children = "", ""
    if lib_manifests:
        permissions, extra_top, extra_children, mw = \
            _merge_library_manifests(lib_manifests, package, permissions)
        for w in mw:
            print("تحذير مانيفست:", w)
    manifest = os.path.join(work, "AndroidManifest.xml")
    with open(manifest, "w", encoding="utf-8") as f:
        f.write(release_manifest(package, app_name, permissions, icon_ref,
                                 version_name, vcode,
                                 components=android_components,
                                 adaptive=cfg.adaptive if cfg else None,
                                 extra_top_level=extra_top,
                                 extra_app_children=extra_children))

    # ---- موارد: compile لكل res (تطبيق + مكتبات) ثم link واحد ----
    # قبل javac عشان R.java بتاعة حزم المكتبات تبقى متاحة.
    aapt2 = os.path.join(build_tools, "aapt2")
    compiled_res = []
    compiled = os.path.join(work, "res.zip")
    _run([aapt2, "compile", "--dir", res_dir, "-o", compiled],
         "aapt2 compile")
    compiled_res.append(compiled)
    for i, (_art, lib_res) in enumerate(lib_res_dirs):
        out_zip = os.path.join(work, f"res-lib-{i}.zip")
        _run([aapt2, "compile", "--dir", lib_res, "-o", out_zip],
             "aapt2 compile مكتبة")
        compiled_res.append(out_zip)
    unsigned = os.path.join(work, "unsigned.apk")
    gen_dir = os.path.join(work, "gen")
    link_cmd = [aapt2, "link", "-o", unsigned,
                "-I", android_jar, "--manifest", manifest,
                "--min-sdk-version", "26", "--target-sdk-version", "34",
                "--version-code", str(vcode),
                "--version-name", version_name]
    if lib_res_dirs:
        os.makedirs(gen_dir, exist_ok=True)
        link_cmd += ["--auto-add-overlay", "--java", gen_dir]
        if lib_packages:
            link_cmd += ["--extra-packages", ":".join(lib_packages)]
    _run(link_cmd + compiled_res, "aapt2 link")

    classes = os.path.join(work, "classes")
    os.makedirs(classes)
    java_files = [os.path.join(root, fn) for root, _d, files in os.walk(src_dir)
                  for fn in files if fn.endswith(".java")]
    if lib_res_dirs and os.path.isdir(gen_dir):
        java_files += [os.path.join(root, fn)
                       for root, _d, files in os.walk(gen_dir)
                       for fn in files if fn.endswith(".java")]
    classpath = os.pathsep.join([android_jar] + compile_jars)
    _run([javac, "-encoding", "UTF-8", "-source", "8", "-target", "8",
          "-cp", classpath, "-d", classes] + java_files, "javac")
    class_files = [os.path.join(root, fn)
                   for root, _d, files in os.walk(classes)
                   for fn in files if fn.endswith(".class")]

    # dex: R8 تصغير حقيقي لو متاح، وإلا d8 + تقرير صريح
    dex_dir = os.path.join(work, "dex")
    os.makedirs(dex_dir)
    r8_jar = find_r8(sdk) if minify else None
    minify_report = {"requested": bool(minify), "tool": None,
                     "r8_jar": r8_jar, "note": None,
                     "obfuscated": bool(obfuscate and r8_jar),
                     "mapping_file": None}
    plain_dex_dir = os.path.join(work, "dex-plain")
    os.makedirs(plain_dex_dir)
    _run(d8_command(build_tools, javac) + ["--lib", android_jar,
          "--min-api", "26", "--output", plain_dex_dir]
         + class_files + runtime_jars, "d8")

    def _dex_files(folder):
        return sorted(fn for fn in os.listdir(folder)
                      if re.match(r"classes\d*\.dex$", fn))

    plain_dex_files = _dex_files(plain_dex_dir)
    if not plain_dex_files:
        raise SahlError("d8 ماطلعش أي dex")
    plain_dex = sum(os.path.getsize(os.path.join(plain_dex_dir, fn))
                    for fn in plain_dex_files)
    if r8_jar:
        rules = os.path.join(work, "r8-rules.pro")
        with open(rules, "w", encoding="utf-8") as f:
            f.write(r8_keep_rules(package, obfuscate=obfuscate,
                                  lib_packages=lib_packages))
        java = os.path.join(os.path.dirname(javac), "java")
        try:
            _run([java, "-cp", r8_jar, "com.android.tools.r8.R8",
                  "--release", "--min-api", "26", "--lib", android_jar,
                  "--pg-conf", rules, "--output", dex_dir]
                 + (["--pg-map-output",
                     os.path.join(work, "mapping.txt")]
                    if obfuscate else [])
                 + class_files + runtime_jars,
                 "R8")
            minify_report["tool"] = "r8"
        except SahlError as e:
            minify_report["note"] = f"R8 فشل، رجعنا d8: {e}"
            for fn in plain_dex_files:
                shutil.copy(os.path.join(plain_dex_dir, fn),
                            os.path.join(dex_dir, fn))
    else:
        minify_report["note"] = ("R8 مش متاح أو التصغير مقفول — dex عادي "
                                 "من d8، وتقرير الأحجام تحت بيبين التوزيع")
        for fn in plain_dex_files:
            shutil.copy(os.path.join(plain_dex_dir, fn),
                        os.path.join(dex_dir, fn))
    dex_files = _dex_files(dex_dir)
    if not dex_files:
        raise SahlError("مفيش dex بعد التصغير")
    minify_report["dex_files"] = dex_files
    minify_report["dex_bytes_before"] = plain_dex
    minify_report["dex_bytes_after"] = sum(
        os.path.getsize(os.path.join(dex_dir, fn)) for fn in dex_files)

    assets = _project_assets(target.project_dir, cfg)
    written = set()
    with zipfile.ZipFile(unsigned, "a") as z:
        # ضغط حقيقي للـdex والأصول زي build_apk: من غيره الخطوط
        # والأصول بتتخزن خام وrelease نور بيطلع أكبر من dist
        # رغم R8 (اتقاس 753KB مقابل 505KB قبل الإصلاح، موجة 9).
        for fn in dex_files:
            z.write(os.path.join(dex_dir, fn), fn,
                    compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
            written.add(fn)
        # أصول المشروع تكسب أي تعارض مع أصول المكتبات
        for full, arc in assets + aar_assets + native_libs:
            if arc in written:
                print(f"تحذير: {arc} مكرر — اتساب الأول واتخطى التاني")
                continue
            z.write(full, arc, compress_type=zipfile.ZIP_DEFLATED,
                    compresslevel=6)
            written.add(arc)
    aligned = os.path.join(work, "aligned.apk")
    align_cmd = [os.path.join(build_tools, "zipalign"), "-f"]
    if native_libs:
        align_cmd.append("-p")   # محاذاة صفحات للـ.so
    _run(align_cmd + ["4", unsigned, aligned], "zipalign")
    out_apk = os.path.abspath(out_apk)
    os.makedirs(os.path.dirname(out_apk) or ".", exist_ok=True)
    _run([os.path.join(build_tools, "apksigner"), "sign", "--ks", keystore,
          "--ks-key-alias", alias, "--ks-pass", f"pass:{store}",
          "--key-pass", f"pass:{key}", "--out", out_apk, aligned],
         "apksigner sign (اتأكد من كلمة السر والـalias)")
    verify = _run([os.path.join(build_tools, "apksigner"), "verify",
                   "--verbose", "--print-certs", out_apk], "apksigner verify")
    cert_sha = None
    m = re.search(r"Signer #1 certificate SHA-256 digest: ([0-9a-fA-F]+)",
                  verify.stdout)
    if m:
        cert_sha = m.group(1)

    aab_report = {"requested": bool(want_aab), "path": None, "note": None}
    if want_aab:
        aab_path = os.path.abspath(out_aab or
                                   os.path.splitext(out_apk)[0] + ".aab")
        made, note = _attempt_aab(
            find_bundletool(), work, manifest, res_dir,
            android_jar, dex_dir,
            assets + aar_assets + native_libs, keystore,
            alias, store, key, aab_path,
            lib_res_dirs=lib_res_dirs, lib_packages=lib_packages)
        aab_report.update({"path": made, "note": note,
                           "bundletool": find_bundletool(),
                           "size_bytes": os.path.getsize(made) if made else None})
        if made:
            aab_report["verify"] = verify_aab(find_bundletool(), made)

    if minify_report["tool"] == "r8" and obfuscate:
        mapping_src = os.path.join(work, "mapping.txt")
        if os.path.isfile(mapping_src):
            mapping_out = os.path.splitext(out_apk)[0] + "-mapping.txt"
            shutil.copy(mapping_src, mapping_out)
            minify_report["mapping_file"] = mapping_out

    report = {
        "app_name": app_name, "package": package,
        "version_name": version_name, "version_code": vcode,
        "sahl_version": __version__, "release": True, "debuggable": False,
        "apk": out_apk, "apk_size_bytes": os.path.getsize(out_apk),
        "keystore": keystore, "keystore_generated": keystore_generated,
        "alias": alias, "signer_cert_sha256": cert_sha,
        "signature_verified": True,
        "minify": minify_report, "aab": aab_report,
        "keystore_info": {k: v for k, v in ks_info.items()
                          if k != "keystore"},
        "certificate_pinning": sorted(
            (cfg.security.get("pins") or {}).keys()) if cfg else [],
        "security_warnings": (cfg.security.get("warnings") or [])
        if cfg else [],
        "secret_scan": {"findings": secret_findings,
                        "high": sum(1 for f in secret_findings
                                    if f["خطورة"] == "عالي")},
        "apk_sha256": _sha256_file(out_apk),
        "entries": apk_entry_report(out_apk),
        "permissions": permissions,
        "dependencies": [a.to_lock_entry() for a in resolved.artifacts]
        if resolved is not None else [],
        "deps_total_bytes": resolved.total_bytes if resolved else 0,
        "abi_filters": abi_filters,
        "dex_files": dex_files,
        "counts": {
            "source_files": len(program.files),
            "java_files": len(java_files),
            "components": len(component_functions(program.stmts)),
            "pages": sum(1 for s in walk_stmts(program.stmts)
                         if s[0] == "page"),
            "icons": len(icon_names(program.stmts)),
        },
        "duration_ms": int((time.time() - started) * 1000),
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    for report_path in (os.path.join(work, "release-report.json"),
                        os.path.splitext(out_apk)[0] + "-release-report.json"):
        os.makedirs(os.path.dirname(report_path) or ".", exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    # بيان مصدر (provenance) غير موقّع بصراحة: بصمات المخرجات
    # وبيئة البناء — مش توقيع SLSA ولا بديل عنه.
    provenance = {
        "_type": "https://in-toto.io/Statement/v1",
        "subject": [{"name": os.path.basename(out_apk),
                     "digest": {"sha256": report["apk_sha256"]}}]
        + ([{"name": os.path.basename(aab_report["path"]),
             "digest": {"sha256": _sha256_file(aab_report["path"])}}]
           if aab_report.get("path") else []),
        "predicateType": "https://slsa.dev/provenance/v1",
        "predicate": {
            "buildDefinition": {
                "buildType": "sahl-release",
                "externalParameters": {
                    "package": package, "version_name": version_name,
                    "version_code": vcode,
                    "sahl_version": __version__,
                    "obfuscated": minify_report["obfuscated"],
                    "certificate_pinning":
                        report["certificate_pinning"],
                    "dependencies": [
                        a.coordinate for a in resolved.artifacts]
                    if resolved is not None else []}},
            "runDetails": {"builder": {"id": "sahlc release"},
                           "metadata": {"built_at": report["built_at"]}}},
        "signed": False,
        "note": "بيان مصدر محلي غير موقّع — البصمات للتحقق اليدوي، "
                "مش شهادة SLSA موقعة",
    }
    provenance_path = os.path.splitext(out_apk)[0] + "-provenance.json"
    with open(provenance_path, "w", encoding="utf-8") as f:
        json.dump(provenance, f, ensure_ascii=False, indent=2)
    report["provenance_file"] = provenance_path
    if target.project_dir:
        try:
            from .native_security import write_sbom
            sbom_path, _sbom = write_sbom(
                target.project_dir,
                os.path.splitext(out_apk)[0] + "-sbom.cdx.json")
            report["sbom_file"] = sbom_path
        except Exception as e:  # SBOM فشل ميوثقش ساكت
            report["sbom_file"] = None
            report["sbom_error"] = str(e)
    # إعادة كتابة التقرير بعد إضافة provenance/SBOM عشان الملف كامل
    for report_path in (os.path.join(work, "release-report.json"),
                        os.path.splitext(out_apk)[0]
                        + "-release-report.json"):
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"تم بناء إصدار إنتاجي موقّع: {out_apk} "
          f"({report['apk_size_bytes']/1024:.0f} KB) — {app_name} "
          f"{version_name} ({vcode})")
    if minify_report["tool"] == "r8":
        print(f"R8: dex من {plain_dex/1024:.0f}KB لـ"
              f"{minify_report['dex_bytes_after']/1024:.0f}KB")
    elif minify_report["note"]:
        print(minify_report["note"])
    if want_aab and not aab_report["path"]:
        print(aab_report["note"])
    return report


def main_release(args):
    """نقطة دخول CLI (cli.py بيناديها بسطرين)."""
    try:
        build_release(args.file, args.out, keystore=args.keystore,
                      alias=args.alias, dname=args.dname,
                      version_code=args.version_code,
                      minify=not args.no_minify, want_aab=args.aab,
                      out_aab=args.aab_out,
                      obfuscate=not getattr(args, "no_obfuscate", False),
                      expect_cert_sha256=getattr(
                          args, "expect_cert", None),
                      allow_debug_key=getattr(
                          args, "allow_debug_key", False),
                      allow_secrets=getattr(args, "allow_secrets", False),
                      fetch_deps=getattr(args, "fetch_deps", False),
                      offline=getattr(args, "offline", False))
    except SahlError as e:
        print("خطأ في سهل:", e, file=sys.stderr)
        return 1
    return 0
