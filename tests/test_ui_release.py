#!/usr/bin/env python3
# اختبارات واجهة وإصدار سهل 1.0: حالة إعلانية، قائمة معاد تدويرها، تنقل،
# ألوان نظام، وصول، وبناء release موقّع + R8 + محاولة AAB.
# شغلها: python3 tests/test_ui_release.py
import json
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import SahlError  # noqa: E402
from sahl_lang import release as rel  # noqa: E402
from sahl_lang.project import check_target, find_toolchain  # noqa: E402
from transpiler import transpile  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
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


def expect_error(fn, needle=""):
    try:
        fn()
    except SahlError as e:
        assert needle in str(e), f"رسالة الخطأ مش فيها «{needle}»: {e}"
        return
    raise AssertionError("كان لازم يرمي SahlError")


def runtime_source():
    with open(os.path.join(ROOT, "runtime/com/sahl/runtime/SahlUI.java"),
              encoding="utf-8") as f:
        return f.read()


STATE_SRC = """
تطبيق "تجربة حالة" {
    متغير عداد = عداد_حالة(0)
    متغير رسالة = تفاعلي("أهلا")
    منطقة_تفاعلية(دالة() {
        متغير عرض = نص_عرض(نص(قيمة_الحالة(عداد)) + قيمة_الحالة(رسالة))
    })
    زر "زود" { زود_الحالة(عداد) }
    زر "عين" { عين_الحالة(عداد, 10) }
    متغير اشتراك = عند_تغير_الحالة(عداد, دالة(قيمة_جديدة) { اطبع قيمة_جديدة })
    متغير الغاء = الغ_اشتراك_الحالة(عداد, اشتراك)
    متغير تحديث = إعادة_بناء()
}
"""


def test_state_codegen():
    java, _name, _perms = transpile(STATE_SRC)
    for needle in ("SahlUI.state(0L)", "SahlUI.reactiveRegion(root",
                   "SahlUI.stateValue(", "SahlUI.incState(", ", 1L)",
                   "SahlUI.setState(", "SahlUI.onStateChange(",
                   "SahlUI.offStateChange(", "SahlUI.rebuildAll()",
                   "SahlUI.currentRoot()"):
        assert needle in java, needle


def test_state_runtime():
    src = runtime_source()
    for needle in ("class State", "class ReactiveRegion", "TRACKING",
                   "scheduleRebuild", "dependents", "guard < 10",
                   "Objects.equals"):
        assert needle in src, needle


def test_state_errors():
    expect_error(lambda: transpile(
        'تطبيق "ت" { متغير س = عين_الحالة(1) }'), "عين_الحالة")
    expect_error(lambda: transpile(
        'تطبيق "ت" { متغير س = قيمة_الحالة() }'), "قيمة_الحالة")
    expect_error(lambda: transpile(
        'تطبيق "ت" { منطقة_تفاعلية("نص") }'), "دالة بناء")
    expect_error(lambda: transpile(
        'تطبيق "ت" { منطقة_تفاعلية() }'), "منطقة_تفاعلية")


LIST_SRC = """
تطبيق "تجربة قائمة" {
    متغير عناصر = ["أ", "ب", "ج"]
    متغير ق = قائمة_معاد_تدويرها(عناصر, دالة(عنصر_الصف, موضع_الصف) {
        متغير عرض = نص_عرض(عنصر_الصف)
    }, 300)
    متغير ضغطة = عند_ضغط_عنصر(ق, دالة(عنصر_مضغوط, موضع_مضغوط) {
        تنبيه عنصر_مضغوط
    })
    متغير تحديث = حدث_قائمة_معاد_تدويرها(ق, ["س"])
}
"""


def test_recycling_codegen():
    java, _n, _p = transpile(LIST_SRC)
    for needle in ("SahlUI.recyclingList(root", "300L",
                   "SahlUI.onRecyclingItemClick(",
                   "SahlUI.updateRecyclingList("):
        assert needle in java, needle


def test_recycling_runtime():
    src = runtime_source()
    for needle in ("extends BaseAdapter", "convertView", "removeAllViews",
                   "notifyDataSetChanged", "ListView"):
        assert needle in src, needle


def test_recycling_errors():
    expect_error(lambda: transpile(
        'تطبيق "ت" { متغير ق = قائمة_معاد_تدويرها([1]) }'),
        "قائمة_معاد_تدويرها")
    expect_error(lambda: transpile(
        'تطبيق "ت" { متغير ق = قائمة_معاد_تدويرها([1], "نص") }'),
        "دالة صف")


NAV_SRC = """
تطبيق "تجربة تنقل" {
    صفحة "الرئيسية" { عنوان "رئيسية" }
    صفحة "تفاصيل" {
        زر "رجوع" { ارجع }
        زر "للرئيسية" { متغير س = ارجع_لـ("الرئيسية") }
    }
    زر "روح" { متغير س = تنقل_بدون_رجوع("تفاصيل") }
    متغير صفحة_حاليا = الصفحة_الحالية()
    متغير عمق = عمق_التنقل()
    متغير مسح = امسح_مكدس_التنقل()
}
"""


def test_nav_codegen_and_runtime():
    java, _n, _p = transpile(NAV_SRC)
    for needle in ("SahlUI.navigateReplace(", "SahlUI.backTo(",
                   "SahlUI.currentPageName()", "SahlUI.navDepth()",
                   "SahlUI.clearNavStack()", "onBackPressed",
                   "SahlUI.handleBack()"):
        assert needle in java, needle
    src = runtime_source()
    for needle in ("NAV_STACK_MAX", "lastIndexOf", "handleBack",
                   "announceForAccessibility", "setSelected"):
        assert needle in src, needle


def test_dynamic_theme_and_dark_toggle():
    java, _n, _p = transpile("""
تطبيق "تجربة سمة" {
    سمة "ديناميكي"
    زر "ليلي" { متغير س = بدل_الوضع_الليلي() }
    متغير يدعم = يدعم_ألوان_النظام()
    متغير داكن = الوضع_الداكن()
}
""")
    for needle in ("SahlUI.toggleDarkMode()", "SahlUI.supportsDynamicColor()",
                   "SahlUI.isDarkMode()"):
        assert needle in java, needle
    src = runtime_source()
    for needle in ("system_accent1_600", "system_neutral1_900",
                   "SDK_INT >= 31", "UI_MODE_NIGHT_YES", "toggleDarkMode"):
        assert needle in src, needle
    # الحفظ موجود أصلاً في SahlDev (بدل_السمة بيحفظ ويعيد الإنشاء)
    with open(os.path.join(ROOT, "runtime/com/sahl/runtime/SahlDev.java"),
              encoding="utf-8") as f:
        dev = f.read()
    assert 'putString("sahl_theme"' in dev and "savedThemeOr" in dev


def test_accessibility():
    java, _n, _p = transpile("""
تطبيق "تجربة وصول" {
    متغير عرض = نص_عرض("نص")
    متغير نتيجة_وصف = وصف_وصول(عرض, "وصف لقارئ الشاشة")
    متغير عنوان_وصول_نتيجة = عنوان_وصول(عرض)
}
""")
    assert "SahlUI.describe(" in java
    assert "SahlUI.accessibilityHeading(" in java
    src = runtime_source()
    # أزرار/عناصر/أيقونات/حقول/مفاتيح/تنقل كلها بوصف وصول
    assert src.count("setContentDescription") >= 8
    assert src.count("a11y(") >= 8
    assert "IMPORTANT_FOR_ACCESSIBILITY_NO" in src  # زخرفي: مسافة/فاصل
    assert "setAccessibilityHeading" in src


def test_version_code():
    assert rel.version_code_of("1.0.0") == 10000
    assert rel.version_code_of("2.3.4") == 20304
    assert rel.version_code_of("1.2") == 10200
    assert rel.version_code_of("1.0.0", override=77) == 77
    expect_error(lambda: rel.version_code_of("إصدار"), "مش بصيغة")
    expect_error(lambda: rel.version_code_of("1.0.0", override=0), "موجب")


def test_release_manifest():
    xml = rel.release_manifest("com.example.app", "تطبيق", [], "@drawable/x",
                               "1.2.3", 10203)
    assert 'android:versionCode="10203"' in xml
    assert 'android:versionName="1.2.3"' in xml
    assert 'android:debuggable="false"' in xml


def test_keystore_errors():
    with tempfile.TemporaryDirectory() as tmp:
        ks = os.path.join(tmp, "rel.keystore")
        # من غير كلمة سر: خطأ واضح بيقول على متغير البيئة
        old = os.environ.pop("SAHL_KEYSTORE_PASSWORD", None)
        try:
            expect_error(lambda: rel.generate_keystore(ks),
                         "SAHL_KEYSTORE_PASSWORD")
            expect_error(lambda: rel.generate_keystore(
                ks, store_password="123"), "6 حروف")
        finally:
            if old is not None:
                os.environ["SAHL_KEYSTORE_PASSWORD"] = old


def toolchain_ready():
    javac, keytool, sdk = find_toolchain()
    return (os.path.exists(javac) and os.path.exists(keytool)
            and os.path.exists(os.path.join(
                sdk, "platforms", "android-34", "android.jar")))


def test_keystore_generate_and_no_overwrite():
    if not toolchain_ready():
        print("    (تخطي: مفيش toolchain)")
        return
    with tempfile.TemporaryDirectory() as tmp:
        ks = os.path.join(tmp, "rel.keystore")
        made = rel.generate_keystore(ks, store_password="test-pass-123")
        assert os.path.isfile(made) and os.path.getsize(made) > 0
        expect_error(lambda: rel.generate_keystore(
            ks, store_password="test-pass-123"), "موجود أصلاً")
        path, generated = rel.ensure_keystore(
            ks, store_password="test-pass-123")
        assert path == ks and generated is False


def test_release_build_signed_r8_aab_attempt():
    if not toolchain_ready():
        print("    (تخطي: مفيش toolchain)")
        return
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "app.sahl")
        with open(src, "w", encoding="utf-8") as f:
            f.write('تطبيق "إصدار تجريبي" {\n'
                    '    متغير عداد = عداد_حالة(0)\n'
                    '    منطقة_تفاعلية(دالة() {\n'
                    '        متغير عرض = نص_عرض(نص(قيمة_الحالة(عداد)))\n'
                    '    })\n'
                    '    زر "زود" { زود_الحالة(عداد) }\n'
                    '}\n')
        out = os.path.join(tmp, "app-release.apk")
        ks = os.path.join(tmp, "release.keystore")
        report = rel.build_release(
            src, out, keystore=ks, store_password="test-pass-123",
            want_aab=True)
        assert os.path.isfile(out) and report["apk_size_bytes"] > 0
        assert report["signature_verified"] is True
        assert report["signer_cert_sha256"]
        assert report["debuggable"] is False
        assert report["keystore_generated"] is True
        assert report["version_code"] == 10000
        # R8 لو متاح: dex أصغر أو مساوي؛ لو مش متاح: ملحوظة صريحة
        if report["minify"]["tool"] == "r8":
            assert (report["minify"]["dex_bytes_after"]
                    <= report["minify"]["dex_bytes_before"])
        else:
            assert report["minify"]["note"]
        # AAB: يا اتعمل يا سبب صريح — عمره ما يكون ادعاء كاذب
        if report["aab"]["path"]:
            assert os.path.isfile(report["aab"]["path"])
        else:
            assert "bundletool" in report["aab"]["note"] \
                or "فشلت" in report["aab"]["note"]
        # التقرير مفيهوش كلمة السر
        report_path = os.path.splitext(out)[0] + "-release-report.json"
        with open(report_path, encoding="utf-8") as f:
            assert "test-pass-123" not in f.read()
        with zipfile.ZipFile(out) as z:
            assert "classes.dex" in z.namelist()
        # كلمة سر غلط على keystore موجود: فشل واضح مش APK نص كم
        expect_error(lambda: rel.build_release(
            src, os.path.join(tmp, "bad.apk"), keystore=ks,
            store_password="wrong-pass-123"), "apksigner")


def test_showcase_project():
    _target, program, errors = check_target(
        os.path.join(ROOT, "examples", "showcase"))
    assert not errors, errors
    joined = "\n".join(program.sources.values())
    for needle in ("عداد_حالة", "منطقة_تفاعلية", "قائمة_معاد_تدويرها",
                   "ارجع_لـ", "بدل_الوضع_الليلي", "يدعم_ألوان_النظام"):
        assert needle in joined, needle


if __name__ == "__main__":
    for name, fn in [
        ("حالة إعلانية: توليد كود", test_state_codegen),
        ("حالة إعلانية: runtime", test_state_runtime),
        ("حالة إعلانية: أخطاء عدد القيم", test_state_errors),
        ("قائمة معاد تدويرها: توليد كود", test_recycling_codegen),
        ("قائمة معاد تدويرها: adapter وإعادة استخدام", test_recycling_runtime),
        ("قائمة معاد تدويرها: أخطاء", test_recycling_errors),
        ("تنقل: مكدس رجوع وزر الجهاز", test_nav_codegen_and_runtime),
        ("ألوان نظام + وضع ليلي محفوظ", test_dynamic_theme_and_dark_toggle),
        ("إمكانية وصول contentDescription", test_accessibility),
        ("versionCode من الإصدار", test_version_code),
        ("مانيفست إنتاجي", test_release_manifest),
        ("keystore: أخطاء كلمة السر", test_keystore_errors),
        ("keystore: توليد وعدم كتابة فوقه", test_keystore_generate_and_no_overwrite),
        ("release: APK موقّع + R8 + محاولة AAB", test_release_build_signed_r8_aab_attempt),
        ("مثال showcase سليم", test_showcase_project),
    ]:
        check(name, fn)
    print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
    sys.exit(1 if failed else 0)
