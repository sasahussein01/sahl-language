#!/usr/bin/env python3
# اختبارات موجة 1.2 أندرويد/تصميم: مشاركة واختصارات وتقييم/تحديث
# وسجل حافظة وقنوات وحالة جهاز ونافذة واهتزاز وتنبيهات وحوارات
# ومنتقيات ونيات. تحقق/حالة مفسر + مسح/مانيفست + تجميع Java ضد
# android.jar. شغلها: python3 tests/test_wave12_android.py
import io
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import wave12_android as W
from sahl_lang.errors import SahlError
from sahl_lang.lexer import tokenize
from sahl_lang.parser import Parser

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


def eq(got, want):
    assert got == want, f"expected {want!r} got {got!r}"


def raises(fn, needle):
    try:
        fn()
    except SahlError as e:
        assert needle in str(e), f"{needle!r} not in {e}"
        return
    raise AssertionError("expected SahlError")


# ---------- تحقق/تطبيع ----------
def t_share_validation():
    eq(W.normalize_share_text("سلام")["mime"], "text/plain")
    raises(lambda: W.normalize_share_text("  "), "مش فاضي")
    spec = W.normalize_share_file("docs/a.pdf", {"نوع": "application/pdf"})
    eq(spec["mime"], "application/pdf")
    raises(lambda: W.normalize_share_file("https://x.com/a.pdf"),
           "content://")
    raises(lambda: W.normalize_share_file("../secret.txt"), "..")
    raises(lambda: W.normalize_share_file("a.bin", {"نوع": "مش نوع"}),
           "MIME")


def t_shortcuts_validation():
    items = W.normalize_shortcuts([
        {"معرف": "b", "عنوان": "تاني", "ترتيب": 2},
        {"معرف": "a", "عنوان": "أول", "صفحة": "الرئيسية", "ترتيب": 1}])
    eq([s["id"] for s in items], ["a", "b"])
    raises(lambda: W.normalize_shortcuts([]), "مش فاضية")
    raises(lambda: W.normalize_shortcuts(
        [{"معرف": "x", "عنوان": "س"}] * 6), "بالكتير")
    raises(lambda: W.normalize_shortcuts(
        [{"معرف": "مش معرف!", "عنوان": "س"}]), "مش سليم")
    raises(lambda: W.normalize_shortcuts(
        [{"معرف": "x", "عنوان": "س"}, {"معرف": "x", "عنوان": "ص"}]),
        "مكرر")


def t_channel_validation():
    spec = W.normalize_channel("alerts", "تنبيهات", {"أهمية": "عالية"})
    eq(spec["importance"], 4)
    eq(W.normalize_channel({"معرف": "news", "اسم": "أخبار"})["importance"],
       3)
    raises(lambda: W.normalize_channel("معرف عربي", "س"), "مش سليم")
    raises(lambda: W.normalize_channel("x", "س", {"أهمية": "سحرية"}),
           "مش معروفة")
    raises(lambda: W.normalize_channel("x", "س", {"أهمية": 9}), "0 لـ 5")


def t_haptic_brightness_orientation():
    eq(W.normalize_haptic("نجاح")["timings"], [0, 40, 90, 60])
    eq(W.normalize_haptic(200)["timings"], [0, 200])
    raises(lambda: W.normalize_haptic("زلزال"), "مش معروف")
    raises(lambda: W.normalize_haptic([0, 99999]), "5000")
    eq(W.normalize_brightness(50), 0.5)
    eq(W.normalize_brightness("نظام"), -1.0)
    raises(lambda: W.normalize_brightness(0), "0.01")
    eq(W.normalize_orientation("عمودي"), "portrait")
    raises(lambda: W.normalize_orientation("مائل"), "مش معروف")


def t_crop_info_geometry():
    info = W.crop_info(1920, 1080, 1, 1)
    eq((info["x"], info["y"], info["crop_width"], info["crop_height"]),
       (420, 0, 1080, 1080))
    info = W.crop_info(1000, 1000, 16, 9, 800)
    eq((info["crop_width"], info["crop_height"]), (1000, 562))
    eq(info["output_width"], 800)
    raises(lambda: W.crop_info(0, 100), "موجب")


def t_calendar_phone_email():
    event = W.normalize_calendar_event(
        {"عنوان": "درس", "بداية": 1000000})
    eq(event["end"], 1000000 + 3600000)
    raises(lambda: W.normalize_calendar_event(
        {"عنوان": "س", "بداية": 5, "نهاية": 4}), "بعد البداية")
    eq(W.normalize_phone("+20 100 123 4567"), "+201001234567")
    raises(lambda: W.normalize_phone("اتصل بيا"), "مش سليم")
    eq(W.normalize_email("a@b.com", "موضوع")["to"], ["a@b.com"])
    raises(lambda: W.normalize_email("مش بريد"), "مش سليم")


# ---------- مفسر: حالة حقيقية وحدود صريحة ----------
def t_interpreter_stateful():
    out = io.StringIO()
    f = W.make_wave12_android_builtins(out)
    eq(f["انسخ_بسجل"](["أول"], 1), True)
    f["انسخ_بسجل"](["تاني", "عنوان"], 1)
    f["انسخ_بسجل"](["أول"], 1)  # تكرار بيطلع لفوق مش بيتكرر
    history = f["سجل_الحافظة"]([], 1)
    eq([e["نص"] for e in history], ["أول", "تاني"])
    eq(f["امسح_سجل_الحافظة"]([], 1), True)
    eq(f["سجل_الحافظة"]([], 1), [])
    f["انشئ_قناة_اشعار"](["alerts", "تنبيهات"], 1)
    eq(len(f["قنوات_الاشعارات"]([], 1)), 1)
    eq(f["امسح_قناة_اشعار"](["alerts"], 1), True)
    eq(f["عرف_اختصارات"]([[{"معرف": "new", "عنوان": "جديد"}]], 1)["عدد"],
       1)
    eq(f["اختصارات_التطبيق"]([], 1)[0]["id"], "new")
    eq(f["عين_سطوع_النافذة"]([25], 1)["brightness"], 0.25)
    eq(f["قفل_الاتجاه"](["أفقي"], 1)["orientation"], "landscape")
    eq(f["تنبيه_بالدور"](["سلام"], 1)["queued"], 1)
    assert "سلام" in out.getvalue()


def t_interpreter_honest_unavailable():
    f = W.make_wave12_android_builtins(io.StringIO())
    eq(f["اطلب_تقييم_داخلي"]([], 1)["reason"], "needs_play_core")
    eq(f["حالة_تحديث_داخلي"]([], 1)["available"], False)
    raises(lambda: f["ابدأ_تحديث_داخلي"](["سحري"], 1), "مرن")
    share = f["شارك_نص"](["نص"], 1)
    eq(share["ok"], False)
    eq(share["reason"], "interpreter_only")
    eq(f["نوع_الشبكة"]([], 1)["type"], "unknown")
    assert f["احصاء_التخزين"]([], 1)["total_bytes"] > 0
    eq(f["اهتزاز_بنمط"](["نقرة"], 1)["ok"], False)
    raises(lambda: f["شارك_نص"]([], 1), "قيمة")
    raises(lambda: f["افتح_المتصل"](["غلط!"], 1), "مش سليم")


def t_arity_builtins_parity():
    builtins = W.make_wave12_android_builtins()
    eq(set(builtins), set(W.WAVE12_ANDROID_ARITY))
    eq(set(W.WAVE12_BUILTINS), set(W.WAVE12_ANDROID_ARITY))
    for name, (lo, hi, java_fn) in W.WAVE12_ANDROID_ARITY.items():
        assert 0 <= lo <= hi <= 5, name
        assert java_fn.startswith("SahlWave12Android."), name
        method = java_fn.split(".", 1)[1]
        assert f"public static Object {method}(Object... a)" \
            in W.JAVA_SOURCE, (name, method)
    # بعد دمج 1.2: الأسماء موجودة في المدمجات وANDROID_ARITY
    from sahl_lang.builtins import make_builtins
    from sahl_lang.codegen import ANDROID_ARITY
    existing = make_builtins(io.StringIO(), lambda *a: None,
                             lambda *a: None)
    eq(sorted(set(W.WAVE12_ANDROID_ARITY) & set(existing)),
       sorted(W.WAVE12_ANDROID_ARITY))
    eq(sorted(set(W.WAVE12_ANDROID_ARITY) & set(ANDROID_ARITY)),
       sorted(W.WAVE12_ANDROID_ARITY))


# ---------- مسح/مانيفست/صلاحيات ----------
APP_SRC = """تطبيق "تجربة" {
    شارك_ملف_من_التطبيق("docs/report.pdf")
    اهتزاز_بنمط("نجاح")
    انشئ_قناة_اشعار("alerts", "تنبيهات")
    نوع_الشبكة()
    منبه_دقيق_مسموح()
    اطلب_استثناء_بطارية()
}
"""


def t_scan_collect_permissions():
    stmts = Parser(tokenize(APP_SRC)).parse()
    scan = W.scan_wave12(stmts)
    assert "share_file" in scan["groups"]
    comp = W.collect_wave12({}, stmts)
    assert comp["needs_share_provider"]
    for perm in ("android.permission.VIBRATE",
                 "android.permission.POST_NOTIFICATIONS",
                 "android.permission.ACCESS_NETWORK_STATE",
                 "android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS"):
        assert perm in comp["permissions"], perm
    # فحص المنبه الدقيق لوحده مايجرش صلاحية الطلب
    assert "android.permission.SCHEDULE_EXACT_ALARM" \
        not in comp["permissions"]
    xml = W.wave12_components_xml(comp, "com.mostafa.app")
    assert "SahlWave12Android$ShareProvider" in xml
    assert 'android:authorities="com.mostafa.app.sahlshare"' in xml
    ET.fromstring('<root xmlns:android='
                  '"http://schemas.android.com/apk/res/android">'
                  + xml + "</root>")
    plain = W.collect_wave12(
        {}, Parser(tokenize('تطبيق "س" { اطبع(1) }')).parse())
    eq(plain["groups"], [])
    eq(W.wave12_components_xml(plain, "com.mostafa.app"), "")


def t_collect_config_shortcuts_channels():
    comp = W.collect_wave12(
        {"اختصارات_ثابتة": [{"معرف": "new", "عنوان": "جديد",
                             "صفحة": "الرئيسية"}],
         "قنوات_اشعارات": [{"معرف": "alerts", "اسم": "تنبيهات"}]},
        Parser(tokenize('تطبيق "س" { اطبع(1) }')).parse())
    assert comp["static_shortcuts"]
    assert "android.permission.POST_NOTIFICATIONS" in comp["permissions"]
    xml = W.wave12_components_xml(comp, "com.mostafa.app")
    assert "@xml/sahl_shortcuts" in xml
    shortcuts_xml = W.wave12_shortcuts_xml(comp["shortcuts"],
                                           "com.mostafa.app")
    root = ET.fromstring(shortcuts_xml)
    assert root.tag == "shortcuts"
    assert "sahl_shortcut" in shortcuts_xml
    raises(lambda: W.collect_wave12(
        {"اختصارات": [{"معرف": "x", "عنوان": "س"}] * 6},
        Parser(tokenize('تطبيق "س" { اطبع(1) }')).parse()), "بالكتير")


# ---------- Java runtime ----------
def t_java_source_features():
    java = W.runtime_java_source()
    for needle in ("ACTION_SEND_MULTIPLE", "ShareProvider",
                   "FLAG_GRANT_READ_URI_PERMISSION",
                   "setDynamicShortcuts", "getManifestShortcuts",
                   "ReviewManagerFactory", "launchReviewFlow",
                   "AppUpdateManagerFactory", "startUpdateFlow",
                   "needs_play_core", "market://details",
                   "addPrimaryClipChangedListener", "clip_history",
                   "createNotificationChannel",
                   "areNotificationsEnabled",
                   "canScheduleExactAlarms",
                   "ACTION_REQUEST_SCHEDULE_EXACT_ALARM",
                   "isIgnoringBatteryOptimizations",
                   "isActiveNetworkMetered", "TRANSPORT_WIFI",
                   "StatFs", "getCurrentThermalStatus",
                   "MemoryInfo", "screenBrightness",
                   "FLAG_KEEP_SCREEN_ON", "WindowInsetsController",
                   "setRequestedOrientation", "createWaveform",
                   "VibratorManager", "queuedToast", "showSnackbar",
                   "optionsDialog", "optionsSheet", "confirmDialog",
                   "ACTION_PICK_IMAGES",
                   "com.android.camera.action.CROP", "crop_unsupported",
                   "ContactsContract", "CalendarContract",
                   "ACTION_DIAL", "smsto:", "mailto:",
                   "ACTION_APPLICATION_DETAILS_SETTINGS"):
        assert needle in java, needle
    # مفيش مكتبات خارجية إجبارية: الاستيرادات أندرويد/جافا بس
    for imp in re.findall(r"^import ([\w.]+);", java, re.M):
        assert imp.startswith(("android.", "java.", "org.json")), imp


def t_java_compiles_against_android_jar():
    javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
    android_jar = os.path.join(
        ROOT, ".toolchain", "android-sdk", "platforms", "android-34",
        "android.jar")
    if not (os.path.exists(javac) and os.path.exists(android_jar)):
        print("    (تخطي: مفيش toolchain)")
        return
    with tempfile.TemporaryDirectory() as td:
        stub_dir = os.path.join(td, "com", "sahl", "runtime")
        os.makedirs(stub_dir)
        with open(os.path.join(stub_dir, "SahlRT.java"), "w",
                  encoding="utf-8") as fh:
            fh.write(
                "package com.sahl.runtime;\n"
                "import android.app.Activity;\n"
                "public final class SahlRT {\n"
                "  public static Activity activity;\n"
                "  public interface SahlFn { Object call(Object... a); }\n"
                "  public static Object callFn(Object fn, Object... a) {\n"
                "    return ((SahlFn) fn).call(a); }\n"
                "  public static String text(Object v) {\n"
                "    return v == null ? \"\" : String.valueOf(v); }\n"
                "  public static boolean truthy(Object v) {\n"
                "    return Boolean.TRUE.equals(v); }\n"
                "}\n")
        source = os.path.join(stub_dir, "SahlWave12Android.java")
        W.write_runtime_java(source)
        result = subprocess.run(
            [javac, "-encoding", "UTF-8", "-cp", android_jar,
             "-d", os.path.join(td, "classes"),
             os.path.join(stub_dir, "SahlRT.java"), source],
            capture_output=True, text=True)
        assert result.returncode == 0, result.stderr[:3000]
        for cls in ("SahlWave12Android.class",
                    "SahlWave12Android$ShareProvider.class"):
            assert os.path.exists(os.path.join(
                td, "classes", "com", "sahl", "runtime", cls)), cls


def t_showcase_tree_complete():
    base = os.path.join(ROOT, "examples", "wave12-showcase")
    for rel in ("sahl.json", "README.md", "AGENTS.md",
                "src/main.sahl", "src/screens/home.sahl",
                "src/screens/device.sahl", "src/components/actions.sahl",
                "src/services/device_service.sahl",
                "src/models/device_state.sahl",
                "src/themes/theme.sahl", "tests/test_wave12_showcase.sahl",
                "docs/README.md", "config/app.json",
                "design/tokens.json"):
        assert os.path.exists(os.path.join(base, rel)), rel
    for folder in ("assets/images", "assets/icons", "assets/fonts",
                   "assets/lottie"):
        assert os.path.isdir(os.path.join(base, folder)), folder
    sources = ""
    for dirpath, _dirs, files in os.walk(os.path.join(base, "src")):
        for name in files:
            if name.endswith(".sahl"):
                sources += open(os.path.join(dirpath, name),
                                encoding="utf-8").read()
    for needle in ("شارك_نص", "عرف_اختصارات", "انشئ_قناة_اشعار",
                   "نوع_الشبكة", "احصاء_التخزين", "عين_سطوع_النافذة",
                   "اهتزاز_بنمط", "رسالة_سفلية", "شيت_خيارات",
                   "معلومات_قص_صورة"):
        assert needle in sources, needle


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("t_") and callable(fn):
            check(name, fn)
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
