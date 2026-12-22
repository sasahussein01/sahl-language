#!/usr/bin/env python3
# اختبارات ربط Maven/AAR الحقيقي — أوفلاين بالكامل (fetcher وهمي،
# مفيش شبكة): حل متعدي، بصمات قفل، دمج مانيفست، وبناء APK من AAR محلي
# لو الـtoolchain موجود. شغلها: python3 tests/test_maven_link.py
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import deps as D
from sahl_lang import project as P
from sahl_lang.errors import SahlError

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


def assert_true(cond):
    assert cond


def pom(group, artifact, version, packaging="aar", deps=(), props=None,
        managed=()):
    dep_xml = "".join(
        f"<dependency><groupId>{g}</groupId><artifactId>{a}</artifactId>"
        + (f"<version>{v}</version>" if v else "")
        + f"<scope>{scope}</scope>"
        + ("<optional>true</optional>" if optional else "")
        + (f"<exclusions><exclusion><groupId>{ex[0]}</groupId>"
           f"<artifactId>{ex[1]}</artifactId></exclusion></exclusions>"
           if ex else "")
        + "</dependency>"
        for g, a, v, scope, optional, ex in deps)
    props_xml = "".join(f"<{k}>{v}</{k}>" for k, v in (props or {}).items())
    managed_xml = ""
    if managed:
        managed_xml = ("<dependencyManagement><dependencies>" + "".join(
            f"<dependency><groupId>{g}</groupId><artifactId>{a}</artifactId>"
            f"<version>{v}</version></dependency>" for g, a, v in managed)
            + "</dependencies></dependencyManagement>")
    return (f'<?xml version="1.0"?><project '
            f'xmlns="http://maven.apache.org/POM/4.0.0">'
            f"<modelVersion>4.0.0</modelVersion><groupId>{group}</groupId>"
            f"<artifactId>{artifact}</artifactId><version>{version}</version>"
            f"<packaging>{packaging}</packaging>"
            f"<properties>{props_xml}</properties>{managed_xml}"
            f"<dependencies>{dep_xml}</dependencies></project>").encode()


def fake_aar(marker=b"classes"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("classes.jar", marker)
        z.writestr("AndroidManifest.xml",
                   '<manifest xmlns:android="http://schemas.android.com/apk/res/android"'
                   ' package="com.example.fake"/>')
    return buf.getvalue()


def make_project(tmp, dependencies, repositories=None):
    cfg = {"name": "x", "package": "com.example.x",
           "entry": "src/main.sahl", "dependencies": dependencies}
    if repositories:
        cfg["repositories"] = repositories
    json.dump(cfg, open(os.path.join(tmp, "sahl.json"), "w"))
    return tmp


# ---------- روابط ومستودعات ----------
check("maven_url + google()/mavenCentral() aliases", lambda: (
    eq(D.maven_url(D.MAVEN_CENTRAL, "com.airbnb.android", "lottie",
                   "6.5.2", "aar"),
       "https://repo1.maven.org/maven2/com/airbnb/android/lottie/6.5.2/"
       "lottie-6.5.2.aar"),
    eq(D.repositories_for(D.parse_dependencies(
        {"repositories": ["google()", "https://maven.mozilla.org/maven2"]})),
       [D.GOOGLE_MAVEN, "https://maven.mozilla.org/maven2",
        D.MAVEN_CENTRAL])))

check("مقارنة إصدارات: الأعلى بيكسب", lambda: (
    assert_true(D._version_key("1.1.0") > D._version_key("1.0.0")),
    assert_true(D._version_key("1.0-rc1") < D._version_key("1.0"))))


# ---------- حل متعدي بـ fetcher وهمي ----------
def _fake_repo():
    files = {}
    def put(repo, g, a, v, ext, data):
        files[D.maven_url(repo, g, a, v, ext)] = data
    # lib 1.0 (aar) -> helper 2.0 (jar, compile) + runtime-lib (runtime)
    #              -> excluded 9.9 (مستبعد) + opt (optional) + tst (test)
    put(D.MAVEN_CENTRAL, "com.example", "lib", "1.0", "pom", pom(
        "com.example", "lib", "1.0", "aar", deps=[
            ("com.example", "helper", "${helper.version}", "compile",
             False, None),
            ("com.example", "runtime-lib", "1.5", "runtime", False, None),
            ("com.example", "excluded", "9.9", "compile", False, None),
            ("com.example", "opt", "1.0", "compile", True, None),
            ("com.example", "tst", "1.0", "test", False, None),
        ], props={"helper.version": "2.0"}))
    put(D.MAVEN_CENTRAL, "com.example", "lib", "1.0", "aar",
        fake_aar(b"lib-classes"))
    # helper 2.0 -> shared 1.0 ; runtime-lib -> shared 1.2 (الأعلى يكسب)
    put(D.GOOGLE_MAVEN, "com.example", "helper", "2.0", "pom", pom(
        "com.example", "helper", "2.0", "jar", deps=[
            ("com.example", "shared", "1.0", "compile", False, None)]))
    put(D.GOOGLE_MAVEN, "com.example", "helper", "2.0", "jar", b"helper-jar")
    put(D.MAVEN_CENTRAL, "com.example", "runtime-lib", "1.5", "pom", pom(
        "com.example", "runtime-lib", "1.5", "jar", deps=[
            ("com.example", "shared", "1.2", "compile", False, None)]))
    put(D.MAVEN_CENTRAL, "com.example", "runtime-lib", "1.5", "jar",
        b"runtime-jar")
    put(D.MAVEN_CENTRAL, "com.example", "excluded", "9.9", "pom",
        pom("com.example", "excluded", "9.9", "jar"))
    put(D.MAVEN_CENTRAL, "com.example", "excluded", "9.9", "jar",
        b"excluded")
    for v in ("1.0", "1.2"):
        put(D.MAVEN_CENTRAL, "com.example", "shared", v, "pom", pom(
            "com.example", "shared", v, "jar"))
        put(D.MAVEN_CENTRAL, "com.example", "shared", v, "jar",
            f"shared-{v}".encode())
    return files


def _resolve_fake():
    with tempfile.TemporaryDirectory() as tmp:
        make_project(tmp, [{
            "maven": "com.example:lib:1.0", "license": "Apache-2.0"}])
        # من غير fetch وكاش فاضي: خطأ واضح ومفيش شبكة
        try:
            D.resolve_dependencies(tmp)
            raise AssertionError("كان لازم يفشل أوفلاين")
        except SahlError as e:
            assert "--fetch" in str(e), e
        files = _fake_repo()
        resolved = D.resolve_dependencies(
            tmp, fetch=True, fetcher=lambda url: files[url])
        coords = {a.coordinate: a for a in resolved.artifacts}
        assert "com.example:lib:1.0" in coords, coords
        assert coords["com.example:lib:1.0"].packaging == "aar"
        assert coords["com.example:lib:1.0"].direct
        assert coords["com.example:helper:2.0"].compile
        assert coords["com.example:helper:2.0"].runtime
        # runtime scope: يدخل dex بس مش compile classpath
        rt = coords["com.example:runtime-lib:1.5"]
        assert rt.runtime and not rt.compile
        # تعارض متعدي: الأعلى (1.2) كسب
        assert "com.example:shared:1.2" in coords, coords
        assert "com.example:shared:1.0" not in coords
        # optional/test اتخطوا
        assert not any(":opt:" in c or ":tst:" in c for c in coords), coords
        # قفل بالبصمات + تحقق أوفلاين من الكاش بعدها
        _out, lock = D.write_lock(tmp, resolved=resolved)
        entry = lock["dependencies"][0]
        eq(entry["sha256"], hashlib.sha256(
            files[D.maven_url(D.MAVEN_CENTRAL, "com.example", "lib",
                              "1.0", "aar")]).hexdigest())
        assert len(lock["resolved"]) == len(resolved.artifacts)
        again = D.resolve_dependencies(tmp)   # أوفلاين من الكاش
        eq({a.coordinate for a in again.artifacts}, set(coords))
        problems, _w = D.verify_lock(tmp)
        eq(problems, [])
        # العبث بملف الكاش بيتمسك
        victim = coords["com.example:helper:2.0"].path
        open(victim, "wb").write(b"tampered")
        try:
            D.resolve_dependencies(tmp)
            raise AssertionError("كان لازم يمسك العبث")
        except SahlError as e:
            assert "بصمة" in str(e), e
check("حل متعدي وهمي: scopes/أعلى إصدار/قفل sha256/كاش/عبث", _resolve_fake)


def _exclusions_and_scopes():
    with tempfile.TemporaryDirectory() as tmp:
        make_project(tmp, [
            {"maven": "com.example:lib:1.0", "license": "MIT",
             "scope": "compileOnly"},
            {"maven": "com.example:helper:2.0", "license": "MIT",
             "scope": "testImplementation"},
        ])
        files = _fake_repo()
        resolved = D.resolve_dependencies(
            tmp, fetch=True, fetcher=lambda url: files[url])
        lib = [a for a in resolved.artifacts
               if a.coordinate == "com.example:lib:1.0"][0]
        assert lib.compile and not lib.runtime
        # testImplementation المباشرة بره، بس helper جت متعدية من lib
        helper = [a for a in resolved.artifacts
                  if a.coordinate == "com.example:helper:2.0"][0]
        assert not helper.direct
check("scopes: compileOnly بره dex وtestImplementation بره APK",
      _exclusions_and_scopes)


def _declared_sha_mismatch():
    with tempfile.TemporaryDirectory() as tmp:
        make_project(tmp, [{
            "maven": "com.example:lib:1.0", "license": "MIT",
            "sha256": "0" * 64}])
        files = _fake_repo()
        try:
            D.resolve_dependencies(tmp, fetch=True,
                                   fetcher=lambda url: files[url])
            raise AssertionError("كان لازم يرفض بصمة معلنة غلط")
        except SahlError as e:
            assert "sha256" in str(e), e
check("sha256 معلن غلط بيوقف الربط", _declared_sha_mismatch)


def _local_aar_resolve():
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "libs"))
        open(os.path.join(tmp, "libs", "mine.aar"), "wb").write(fake_aar())
        make_project(tmp, [{"path": "libs/mine.aar"}])
        resolved = D.resolve_dependencies(tmp)
        eq(len(resolved.artifacts), 1)
        eq(resolved.artifacts[0].packaging, "aar")
        assert resolved.artifacts[0].local and resolved.artifacts[0].sha256
check("AAR محلي بيتحل من غير شبكة", _local_aar_resolve)


def _exclusion():
    with tempfile.TemporaryDirectory() as tmp:
        make_project(tmp, [{"maven": "com.example:top:1.0",
                            "license": "MIT"}])
        files = {}
        def put(g, a, v, ext, data):
            files[D.maven_url(D.MAVEN_CENTRAL, g, a, v, ext)] = data
        put("com.example", "top", "1.0", "pom", pom(
            "com.example", "top", "1.0", "jar", deps=[
                ("com.example", "mid", "1.0", "compile", False,
                 ("com.example", "leaf"))]))
        put("com.example", "top", "1.0", "jar", b"top")
        put("com.example", "mid", "1.0", "pom", pom(
            "com.example", "mid", "1.0", "jar", deps=[
                ("com.example", "leaf", "1.0", "compile", False, None)]))
        put("com.example", "mid", "1.0", "jar", b"mid")
        # leaf مش في الـrepo: لو الاستبعاد اتكسر التنزيل هيفشل
        resolved = D.resolve_dependencies(
            tmp, fetch=True, fetcher=lambda url: files[url])
        coords = {a.coordinate for a in resolved.artifacts}
        eq(coords, {"com.example:top:1.0", "com.example:mid:1.0"})
check("exclusions بتقطع التبعية المتعدية", _exclusion)


# ---------- دمج مانيفست وفك AAR ----------
def _manifest_merge():
    with tempfile.TemporaryDirectory() as tmp:
        manifest = os.path.join(tmp, "AndroidManifest.xml")
        open(manifest, "w", encoding="utf-8").write(
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android"'
            ' xmlns:tools="http://schemas.android.com/tools"'
            ' package="com.example.lib">'
            '<permission android:name="${applicationId}.DYNAMIC"'
            ' android:protectionLevel="signature"/>'
            '<uses-permission android:name="${applicationId}.DYNAMIC"/>'
            '<uses-permission android:name="android.permission.INTERNET"/>'
            '<uses-feature android:name="android.hardware.camera"'
            ' android:required="false"/>'
            '<application android:label="lib">'
            '<activity android:name=".LibActivity">'
            '<intent-filter><action android:name="x.Y"/></intent-filter>'
            '</activity>'
            '<provider android:name="androidx.startup.InitializationProvider"'
            ' android:authorities="${applicationId}.androidx-startup"'
            ' tools:node="merge"/>'
            '<meta-data android:name="k" android:value="v"/>'
            '</application></manifest>')
        perms, top, children, warnings = P._merge_library_manifests(
            [(manifest, "com.example.lib")], "com.example.app",
            ["android.permission.VIBRATE"])
        assert "android.permission.INTERNET" in perms
        assert "com.example.app.DYNAMIC" in perms
        assert "com.example.app.DYNAMIC" in top  # إعلان <permission>
        assert "android.hardware.camera" in top
        assert "com.example.lib.LibActivity" in children
        assert 'android:exported="false"' in children
        assert "com.example.app.androidx-startup" in children
        assert "tools:" not in children and "label" not in children
        eq(warnings, [])
check("دمج مانيفست مكتبة: صلاحيات/مكونات/applicationId", _manifest_merge)


def _aar_extract_zip_slip():
    with tempfile.TemporaryDirectory() as tmp:
        evil = os.path.join(tmp, "evil.aar")
        with zipfile.ZipFile(evil, "w") as z:
            z.writestr("../escape.txt", "x")
            z.writestr("classes.jar", "x")
        try:
            P._extract_aar(evil, os.path.join(tmp, "out"))
            raise AssertionError("كان لازم يرفض zip-slip")
        except SahlError:
            pass
        assert not os.path.exists(os.path.join(tmp, "escape.txt"))
check("فك AAR بيصد zip-slip", _aar_extract_zip_slip)

check("جسر Lottie بيستخدم المكتبة الحقيقية", lambda: (
    assert_true("com.airbnb.lottie.LottieAnimationView"
                in P.LOTTIE_BRIDGE_JAVA),
    assert_true("setAnimation(asset)" in P.LOTTIE_BRIDGE_JAVA)))


# ---------- بناء APK حقيقي من AAR محلي (لو toolchain موجود) ----------
def _apk_with_local_aar():
    javac = os.path.join(P.REPO_ROOT, ".toolchain", "jdk", "bin", "javac")
    android_jar = os.path.join(P.REPO_ROOT, ".toolchain", "android-sdk",
                               "platforms", "android-34", "android.jar")
    if not (os.path.isfile(javac) and os.path.isfile(android_jar)):
        print("    (اتخطى: مفيش toolchain)")
        return
    with tempfile.TemporaryDirectory() as tmp:
        # مكتبة صغيرة: كلاس + موارد + مانيفست بصلاحية وmeta-data
        src = os.path.join(tmp, "libsrc", "com", "example", "fake")
        os.makedirs(src)
        open(os.path.join(src, "FakeLib.java"), "w").write(
            "package com.example.fake;\n"
            "public final class FakeLib {\n"
            "  public static String hello() { return \"fake-lib-hello\"; }\n"
            "  public static int resId() { return R.string.fake_lib_name; }\n"
            "}\n")
        classes = os.path.join(tmp, "libclasses")
        os.makedirs(classes)
        # R.java وهمي للتجميع بس (القيم الحقيقية من aapt2 وقت الربط،
        # وR.class بيتمسح من الـAAR زي المكتبات الحقيقية)
        open(os.path.join(src, "R.java"), "w").write(
            "package com.example.fake;\n"
            "public final class R { public static final class string {"
            " public static int fake_lib_name = 0x7f000001; } }\n")
        subprocess.run([javac, "-cp", android_jar, "-d", classes,
                        os.path.join(src, "R.java"),
                        os.path.join(src, "FakeLib.java")],
                       check=True, capture_output=True)
        os.remove(os.path.join(classes, "com", "example", "fake",
                               "R.class"))
        os.remove(os.path.join(classes, "com", "example", "fake",
                               "R$string.class"))
        classes_jar = io.BytesIO()
        with zipfile.ZipFile(classes_jar, "w") as z:
            z.write(os.path.join(classes, "com", "example", "fake",
                                 "FakeLib.class"),
                    "com/example/fake/FakeLib.class")
        proj = os.path.join(tmp, "app")
        os.makedirs(os.path.join(proj, "src"))
        os.makedirs(os.path.join(proj, "libs"))
        with zipfile.ZipFile(os.path.join(proj, "libs", "fake.aar"), "w") as z:
            z.writestr("classes.jar", classes_jar.getvalue())
            z.writestr("AndroidManifest.xml",
                       '<manifest xmlns:android="http://schemas.android.com/apk/res/android"'
                       ' package="com.example.fake">'
                       '<permission android:name="${applicationId}.DYNAMIC"'
            ' android:protectionLevel="signature"/>'
            '<uses-permission android:name="${applicationId}.DYNAMIC"/>'
            '<uses-permission android:name="android.permission.INTERNET"/>'
                       '<application><meta-data android:name="fake.lib"'
                       ' android:value="yes"/></application></manifest>')
            z.writestr("res/values/strings.xml",
                       '<?xml version="1.0" encoding="utf-8"?>'
                       '<resources><string name="fake_lib_name">FakeLib'
                       '</string></resources>')
            z.writestr("assets/fake.txt", "from-aar")
        json.dump({"name": "برهان", "package": "com.example.proof",
                   "entry": "src/main.sahl",
                   "dependencies": [{"path": "libs/fake.aar"}]},
                  open(os.path.join(proj, "sahl.json"), "w",
                       encoding="utf-8"), ensure_ascii=False)
        open(os.path.join(proj, "src", "main.sahl"), "w",
             encoding="utf-8").write(
            'تطبيق "برهان" {\n    عنوان "أهلا"\n}\n')
        apk = os.path.join(tmp, "proof.apk")
        P.build_apk(proj, apk)
        with zipfile.ZipFile(apk) as z:
            names = z.namelist()
            assert "classes.dex" in names, names
            assert "resources.arsc" in names, names
            assert "assets/fake.txt" in names, names
            dex = z.read("classes.dex")
            # كلاس المكتبة وR بتاعها جوه الـdex فعلاً
            assert b"Lcom/example/fake/FakeLib;" in dex
            assert b"fake-lib-hello" in dex
            assert b"Lcom/example/fake/R$string;" in dex
        aapt2 = os.path.join(P.REPO_ROOT, ".toolchain", "android-sdk",
                             "build-tools", "34.0.0", "aapt2")
        dump = subprocess.run([aapt2, "dump", "xmltree", apk,
                               "--file", "AndroidManifest.xml"],
                              capture_output=True, text=True).stdout
        assert "android.permission.INTERNET" in dump, dump
        assert "fake.lib" in dump, dump
        res_dump = subprocess.run([aapt2, "dump", "resources", apk],
                                  capture_output=True, text=True).stdout
        assert "fake_lib_name" in res_dump, res_dump[:2000]
check("بناء APK من AAR محلي: dex + موارد + مانيفست مدمج",
      _apk_with_local_aar)

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
