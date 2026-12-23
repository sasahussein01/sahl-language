#!/usr/bin/env python3
# اختبارات GeckoView + AAB — أوفلاين بالكامل (مفيش شبكة هنا).
# البرهان الشبكي الحقيقي موثق في examples/gecko-proof/README.md
# وdocs/dependencies.md: تنزيل geckoview-arm64-v8a (حوالي 94MB)
# وبناء APK، وتنزيل bundletool من GitHub وبناء AAB للـShowcase.
# لو الـartifacts الحقيقية موجودة محلياً الاختبارات الأخيرة بتفحصها
# (dex + native .so + apksigner / مدخلات AAB)، ولو مش موجودة بتتخطى
# بصراحة — عشان CI الأوفلاين يعدي من غير ما يدعي برهان معملهوش.
# شغلها: python3 tests/test_gecko_aab.py
import json
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import deps as D
from sahl_lang import project as P
from sahl_lang import release as R
from sahl_lang.builtins import make_builtins
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError

ROOT = os.path.join(os.path.dirname(__file__), "..")
GECKO_EXAMPLE = os.path.join(ROOT, "examples", "gecko-proof")
GECKO_APK = os.path.join(GECKO_EXAMPLE, "build", "GeckoProof.apk")
SHOWCASE_AAB = os.path.join(ROOT, "examples", "showcase", "build",
                            "Showcase-release.aab")

passed = failed = skipped = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


def skip(name, why):
    global skipped
    skipped += 1
    print(f"  ○ {name} — اتخطى: {why}")


def eq(got, want):
    assert got == want, f"expected {want!r} got {got!r}"


# ---------- GeckoView: إعلان وتبعية ----------
def _gecko_dep():
    report = D.parse_dependencies({
        "dependencies": [
            "org.mozilla.geckoview:geckoview-arm64-v8a:"
            "162.0.20261218144139"],
        "repositories": ["https://maven.mozilla.org/maven2",
                         "google()", "mavenCentral()"]})
    eq(report.errors, [])
    dep = report.dependencies[0]
    eq(dep.coordinate,
       "org.mozilla.geckoview:geckoview-arm64-v8a:162.0.20261218144139")
    eq(dep.catalog, "geckoview")
    eq(dep.license, "MPL-2.0")
    assert dep.pinned
    assert any("94MB" in w or "ضخم" in w for w in report.warnings), \
        report.warnings
    repos = D.repositories_for(report)
    eq(repos[0], "https://maven.mozilla.org/maven2")
    assert D.GOOGLE_MAVEN in repos and D.MAVEN_CENTRAL in repos
    url = D.maven_url(repos[0], dep.group, dep.artifact, dep.version, "aar")
    eq(url, "https://maven.mozilla.org/maven2/org/mozilla/geckoview/"
            "geckoview-arm64-v8a/162.0.20261218144139/"
            "geckoview-arm64-v8a-162.0.20261218144139.aar")


check("تبعية GeckoView arm64 مثبّتة + MPL + تحذير حجم + مستودع mozilla",
      _gecko_dep)


def _example_config():
    cfg = json.load(open(os.path.join(GECKO_EXAMPLE, "sahl.json"),
                         encoding="utf-8"))
    eq(cfg["abiFilters"], ["arm64-v8a"])
    assert "https://maven.mozilla.org/maven2" in cfg["repositories"]
    assert any("geckoview-arm64-v8a" in d for d in cfg["dependencies"])
    src = open(os.path.join(GECKO_EXAMPLE, "src", "main.sahl"),
               encoding="utf-8").read()
    assert "متصفح_جيكو(" in src
    report = D.load_project_deps(GECKO_EXAMPLE)
    eq(report.errors, [])
    assert report.dependencies[0].pinned


check("مثال gecko-proof: sahl.json مثبّت + abiFilters + متصفح_جيكو",
      _example_config)


# ---------- GeckoView: كودجين + مفسر + جسر ----------
def _codegen():
    src = ('تطبيق "x" {\n'
           '    متغير م = متصفح_جيكو("https://example.com")\n'
           '    زر "تحديث" { حدث_جيكو(م) }\n'
           '}\n')
    java, _name, perms = transpile(src, "com.example.x")
    assert "com.sahl.deps.SahlGecko.browser(root, " \
           '"https://example.com")' in java, java
    assert "com.sahl.deps.SahlGecko.reload(" in java
    assert "android.permission.INTERNET" in perms


check("كودجين متصفح_جيكو -> SahlGecko.browser + صلاحية INTERNET",
      _codegen)


def _interpreter():
    b = make_builtins([], lambda *a: None, lambda *a: None)
    view = b["متصفح_جيكو"](["https://example.com"], 1)
    eq(view, {"__gecko": "https://example.com"})
    eq(b["افتح_في_جيكو"]([view, "https://example.org"], 2),
       "https://example.org")
    eq(view["__gecko"], "https://example.org")
    eq(b["حدث_جيكو"]([view], 3), True)


check("مفسر متصفح_جيكو قيمة رمزية (التشغيل الحقيقي في APK)", _interpreter)


def _bridge():
    java = P.GECKO_BRIDGE_JAVA
    for needle in ("package com.sahl.deps;",
                   "org.mozilla.geckoview.GeckoRuntime",
                   "org.mozilla.geckoview.GeckoSession",
                   "org.mozilla.geckoview.GeckoView",
                   "GeckoRuntime.create(", "new GeckoSession()",
                   "session.open(", "view.setSession(session)",
                   "session.loadUri(", "session.goBack()",
                   "session.reload()"):
        assert needle in java, needle
    assert "WebView" not in java.replace("not WebView", "")


check("جسر SahlGecko: GeckoRuntime/GeckoSession/loadUri حقيقي", _bridge)


def _missing_dep_error():
    javac, _kt, sdk = P.find_toolchain()
    if not os.path.exists(javac):
        raise AssertionError("toolchain مش موجود — الفحص ده محتاجه")
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "src"))
        json.dump({"name": "x", "package": "com.example.x",
                   "entry": "src/main.sahl"},
                  open(os.path.join(tmp, "sahl.json"), "w"))
        with open(os.path.join(tmp, "src", "main.sahl"), "w",
                  encoding="utf-8") as f:
            f.write('تطبيق "x" { متصفح_جيكو("https://example.com") }\n')
        try:
            P.build_apk(tmp, os.path.join(tmp, "x.apk"))
        except SahlError as e:
            assert "متصفح_جيكو" in str(e) and "geckoview" in str(e), e
            assert "94MB" in str(e), e
        else:
            raise AssertionError("البناء عدى من غير تبعية GeckoView!")


check("متصفح_جيكو من غير تبعية = خطأ عربي واضح قبل javac",
      _missing_dep_error)


# ---------- AAB / bundletool ----------
def _find_bundletool_env():
    with tempfile.TemporaryDirectory() as tmp:
        jar = os.path.join(tmp, "bundletool-all-9.9.9.jar")
        open(jar, "wb").write(b"fake")
        old = os.environ.get("SAHL_BUNDLETOOL")
        os.environ["SAHL_BUNDLETOOL"] = jar
        try:
            eq(R.find_bundletool(), jar)
            cmd = R._bundletool_cmd(jar)
            assert cmd[1:] == ["-jar", jar], cmd
            eq(R._bundletool_cmd("/usr/bin/bundletool"),
               ["/usr/bin/bundletool"])
        finally:
            if old is None:
                del os.environ["SAHL_BUNDLETOOL"]
            else:
                os.environ["SAHL_BUNDLETOOL"] = old


check("find_bundletool: SAHL_BUNDLETOOL + أمر java -jar للـjar",
      _find_bundletool_env)


def _verify_aab_synthetic():
    with tempfile.TemporaryDirectory() as tmp:
        aab = os.path.join(tmp, "x.aab")
        with zipfile.ZipFile(aab, "w") as z:
            z.writestr("base/manifest/AndroidManifest.xml", "<manifest/>")
            z.writestr("base/dex/classes.dex", b"dex")
            z.writestr("base/dex/classes2.dex", b"dex2")
            z.writestr("base/resources.pb", b"pb")
            z.writestr("BundleConfig.pb", b"cfg")
        report = R.verify_aab(None, aab)
        assert report["has_manifest"] and report["has_dex"]
        assert report["has_resources_pb"]
        eq(report["bundletool_validate"], None)


check("verify_aab: مدخلات base/manifest+dex+resources.pb", _verify_aab_synthetic)


def _aab_without_bundletool():
    made, note = R._attempt_aab(
        None, tempfile.mkdtemp(), "m.xml", "res", "android.jar",
        "dex", [], "ks", "alias", "store", "key", "x.aab")
    eq(made, None)
    assert "bundletool" in note and "مزيف" in note, note


check("AAB من غير bundletool = رفض صريح، مش AAB مزيف",
      _aab_without_bundletool)


def _release_manifest():
    xml = R.release_manifest("com.example.x", "x", [], "@drawable/i",
                             "1.2.3", R.version_code_of("1.2.3"))
    assert 'android:versionCode="10203"' in xml
    assert 'android:debuggable="false"' in xml


check("مانيفست release: versionCode + debuggable=false", _release_manifest)


def _d8_command():
    # d8 بتاع build-tools 34 (R8 8.2) بيقع NPE على classfiles حديثة
    # (GeckoView 162/AndroidX 1.19) — r8.jar حديث في .toolchain بيكسب
    with tempfile.TemporaryDirectory() as tmp:
        jar = os.path.join(tmp, "r8-9.6.3.jar")
        open(jar, "wb").write(b"fake")
        old = os.environ.get("SAHL_R8_JAR")
        os.environ["SAHL_R8_JAR"] = jar
        try:
            eq(P.find_r8_jar(), jar)
            cmd = P.d8_command("build-tools", "/jdk/bin/javac")
            eq(cmd[1:], ["-cp", jar, "com.android.tools.r8.D8"])
            eq(R.find_r8("/nonexistent-sdk"), jar)
        finally:
            if old is None:
                del os.environ["SAHL_R8_JAR"]
            else:
                os.environ["SAHL_R8_JAR"] = old


check("d8/R8 حديث من SAHL_R8_JAR بيكسب d8 القديم", _d8_command)


# ---------- برهان شبكي حقيقي (لو الـartifacts موجودة) ----------
if os.path.isfile(GECKO_APK):
    def _gecko_apk_real():
        assert os.path.getsize(GECKO_APK) > 50 * 1024 * 1024, \
            os.path.getsize(GECKO_APK)
        with zipfile.ZipFile(GECKO_APK) as z:
            names = z.namelist()
        assert any(n.startswith("classes") and n.endswith(".dex")
                   for n in names), names[:20]
        native = [n for n in names
                  if n.startswith("lib/arm64-v8a/") and n.endswith(".so")]
        assert native, "مفيش native .so arm64 في APK جيكو"
        assert not any(n.startswith("lib/armeabi") or
                       n.startswith("lib/x86") for n in names), names
    check("برهان حقيقي: GeckoProof.apk فيه dex + .so arm64 بس",
          _gecko_apk_real)
else:
    skip("برهان GeckoProof.apk",
         "مش موجود محلياً (محتاج تنزيل 94MB صريح — شوف README المثال)")

if os.path.isfile(SHOWCASE_AAB):
    def _showcase_aab_real():
        report = R.verify_aab(R.find_bundletool(), SHOWCASE_AAB)
        assert report["has_manifest"] and report["has_dex"], report
        assert report["has_resources_pb"], report
        if R.find_bundletool():
            eq(report["bundletool_validate"], "ok")
    check("برهان حقيقي: Showcase-release.aab + bundletool validate",
          _showcase_aab_real)
else:
    skip("برهان Showcase AAB",
         "مش موجود محلياً (محتاج bundletool — شوف docs/building-apk.md)")

print(f"\n{passed} نجح، {failed} فشل، {skipped} اتخطى")
sys.exit(1 if failed else 0)
