#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sahlc — مترجم لغة سهل
    python3 sahlc.py run examples/calculator.sahl
    python3 sahlc.py build examples/pro_app.sahl -o SahlPro.apk
    python3 sahlc.py export examples/pro_app.sahl -o my-project.zip
البناء: سهل -> Java -> javac -> d8 (dex) -> aapt2 -> zipalign -> apksigner
محتاج JDK 17 + Android SDK (platform 34 + build-tools) أو مجلد .toolchain جنب الملف.
"""
import argparse
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from transpiler import transpile  # noqa: E402
from sahl import Interpreter, SahlError  # noqa: E402

ICON_XML = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#2F6B45"
        android:pathData="M0,0h108v108h-108z"/>
    <path android:fillColor="#D5ECDC"
        android:pathData="M54,54m-30,0a30,30 0,1 1,60 0a30,30 0,1 1,-60 0"/>
    <path android:strokeColor="#2F6B45" android:strokeWidth="7"
        android:strokeLineCap="round" android:strokeLineJoin="round"
        android:pathData="M40,55 L50,65 L70,42"/>
</vector>
"""

WORKFLOW_YML = """name: Build Sahl APK
on: [push, workflow_dispatch]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: '17' }
      - name: Install Android SDK packages
        run: |
          yes | $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager --licenses > /dev/null || true
          $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager "platforms;android-34" "build-tools;34.0.0"
      - name: Build APK with Sahl compiler
        run: python3 sahlc.py build app.sahl -o app.apk
      - uses: actions/upload-artifact@v4
        with: { name: sahl-app-apk, path: app.apk }
"""


def find_toolchain():
    jdk = os.environ.get("SAHL_JDK") or os.path.join(HERE, ".toolchain", "jdk")
    sdk = os.environ.get("SAHL_SDK") or os.environ.get("ANDROID_SDK_ROOT") or \
        os.path.join(HERE, ".toolchain", "android-sdk")
    javac = os.path.join(jdk, "bin", "javac")
    if not os.path.exists(javac):
        javac = shutil.which("javac") or javac
    keytool = os.path.join(jdk, "bin", "keytool")
    if not os.path.exists(keytool):
        keytool = shutil.which("keytool") or keytool
    return javac, keytool, sdk


def run(cmd, **kw):
    print("+", " ".join(cmd))
    env = dict(os.environ)
    jdk = os.path.join(HERE, ".toolchain", "jdk")
    if os.path.isdir(jdk):
        env["JAVA_HOME"] = jdk
        env["PATH"] = os.path.join(jdk, "bin") + os.pathsep + env.get("PATH", "")
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, **kw)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:], file=sys.stderr)
        raise SystemExit(f"فشل الأمر: {cmd[0]}")
    return r


def manifest_xml(package, app_name, permissions, activity=".MainActivity"):
    perms = "\n".join(
        f'    <uses-permission android:name="{p}" />' for p in permissions)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{package}">
{perms}
    <application
        android:label="{app_name}"
        android:icon="@drawable/ic_launcher"
        android:supportsRtl="true"
        android:theme="@android:style/Theme.Material.Light.NoActionBar">
        <activity android:name="{activity}" android:exported="true"
            android:configChanges="orientation|screenSize|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
"""


def build_apk(source_path, out_apk, package, extra_java_dirs=None,
              activity_source=None, app_name_override=None, permissions_extra=None):
    javac, keytool, sdk = find_toolchain()
    android_jar = os.path.join(sdk, "platforms", "android-34", "android.jar")
    build_tools = os.path.join(sdk, "build-tools", "34.0.0")
    for p in (javac, android_jar, os.path.join(build_tools, "aapt2")):
        if not os.path.exists(p):
            raise SystemExit(
                f"مش لاقي أداة البناء: {p}\n"
                "ثبت JDK 17 وAndroid SDK (platform 34 + build-tools 34) "
                "أو حطهم في .toolchain جنب sahlc.py")

    with open(source_path, encoding="utf-8") as f:
        source = f.read()
    java_code, app_name, permissions = transpile(source, package)
    if app_name_override:
        app_name = app_name_override
    if permissions_extra:
        for p in permissions_extra:
            if p not in permissions:
                permissions.append(p)

    work = os.path.join(HERE, "build", os.path.splitext(os.path.basename(out_apk))[0])
    if os.path.isdir(work):
        shutil.rmtree(work)
    src_dir = os.path.join(work, "src")
    pkg_dir = os.path.join(src_dir, *package.split("."))
    os.makedirs(pkg_dir)
    with open(os.path.join(pkg_dir, "MainActivity.java"), "w", encoding="utf-8") as f:
        f.write(activity_source or java_code)
    # runtime
    runtime_src = os.path.join(HERE, "runtime")
    for root, _dirs, files in os.walk(runtime_src):
        for fn in files:
            if fn.endswith(".java"):
                rel = os.path.relpath(os.path.join(root, fn), runtime_src)
                dest = os.path.join(src_dir, rel)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copy(os.path.join(root, fn), dest)
    for extra in (extra_java_dirs or []):
        for root, _dirs, files in os.walk(extra):
            for fn in files:
                if fn.endswith(".java"):
                    rel = os.path.relpath(os.path.join(root, fn), extra)
                    dest = os.path.join(src_dir, rel)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    shutil.copy(os.path.join(root, fn), dest)

    res_dir = os.path.join(work, "res", "drawable")
    os.makedirs(res_dir)
    with open(os.path.join(res_dir, "ic_launcher.xml"), "w", encoding="utf-8") as f:
        f.write(ICON_XML)
    manifest = os.path.join(work, "AndroidManifest.xml")
    with open(manifest, "w", encoding="utf-8") as f:
        f.write(manifest_xml(package, app_name, permissions))

    classes = os.path.join(work, "classes")
    os.makedirs(classes)
    java_files = []
    for root, _dirs, files in os.walk(src_dir):
        for fn in files:
            if fn.endswith(".java"):
                java_files.append(os.path.join(root, fn))
    run([javac, "-encoding", "UTF-8", "-source", "8", "-target", "8",
         "-cp", android_jar, "-d", classes] + java_files)

    dex_dir = os.path.join(work, "dex")
    os.makedirs(dex_dir)
    class_files = []
    for root, _dirs, files in os.walk(classes):
        for fn in files:
            if fn.endswith(".class"):
                class_files.append(os.path.join(root, fn))
    run([os.path.join(build_tools, "d8"), "--lib", android_jar,
         "--min-api", "26", "--output", dex_dir] + class_files)

    compiled = os.path.join(work, "res.zip")
    run([os.path.join(build_tools, "aapt2"), "compile", "--dir",
         os.path.join(work, "res"), "-o", compiled])
    unsigned = os.path.join(work, "unsigned.apk")
    run([os.path.join(build_tools, "aapt2"), "link", "-o", unsigned,
         "-I", android_jar, "--manifest", manifest,
         "--min-sdk-version", "26", "--target-sdk-version", "34", compiled])
    with zipfile.ZipFile(unsigned, "a") as z:
        z.write(os.path.join(dex_dir, "classes.dex"), "classes.dex")

    aligned = os.path.join(work, "aligned.apk")
    run([os.path.join(build_tools, "zipalign"), "-f", "4", unsigned, aligned])

    keystore = os.path.join(HERE, "build", "sahl-debug.keystore")
    if not os.path.exists(keystore):
        os.makedirs(os.path.dirname(keystore), exist_ok=True)
        run([keytool, "-genkeypair", "-keystore", keystore, "-storepass", "android",
             "-keypass", "android", "-alias", "sahl", "-keyalg", "RSA",
             "-keysize", "2048", "-validity", "10000",
             "-dname", "CN=Sahl, O=Mostafa, C=EG"])
    out_apk = os.path.abspath(out_apk)
    os.makedirs(os.path.dirname(out_apk) or ".", exist_ok=True)
    run([os.path.join(build_tools, "apksigner"), "sign", "--ks", keystore,
         "--ks-pass", "pass:android", "--key-pass", "pass:android",
         "--out", out_apk, aligned])
    size = os.path.getsize(out_apk)
    print(f"تم بناء APK: {out_apk} ({size/1024:.0f} KB) — {app_name}")
    return out_apk, size, app_name


def export_project(source_path, out_zip):
    with open(source_path, encoding="utf-8") as f:
        source = f.read()
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("app.sahl", source)
        for name in ("sahl.py", "transpiler.py", "sahlc.py", "README.md"):
            p = os.path.join(HERE, name)
            if os.path.exists(p):
                z.write(p, name)
        for root, _dirs, files in os.walk(os.path.join(HERE, "runtime")):
            for fn in files:
                full = os.path.join(root, fn)
                z.write(full, os.path.relpath(full, HERE))
        z.writestr(".github/workflows/build.yml", WORKFLOW_YML)
    print(f"تم تصدير المشروع: {out_zip} ({os.path.getsize(out_zip)/1024:.0f} KB)")
    print("ارفعه على GitHub وفعّل Actions وهيتبني APK على السحابة من موبايلك.")


def main():
    ap = argparse.ArgumentParser(description="مترجم لغة سهل Sahl")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_run = sub.add_parser("run", help="تشغيل برنامج سهل بالمفسر")
    p_run.add_argument("file")
    p_build = sub.add_parser("build", help="بناء APK حقيقي")
    p_build.add_argument("file")
    p_build.add_argument("-o", "--out", default="app.apk")
    p_build.add_argument("--package", default="com.mostafa.sahlapp")
    p_exp = sub.add_parser("export", help="تصدير مشروع + GitHub Actions")
    p_exp.add_argument("file")
    p_exp.add_argument("-o", "--out", default="sahl-project.zip")
    args = ap.parse_args()
    try:
        if args.cmd == "run":
            with open(args.file, encoding="utf-8") as f:
                Interpreter().run(f.read())
        elif args.cmd == "build":
            build_apk(args.file, args.out, args.package)
        elif args.cmd == "export":
            export_project(args.file, args.out)
    except SahlError as e:
        print("خطأ في سهل:", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
