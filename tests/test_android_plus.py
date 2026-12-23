#!/usr/bin/env python3
# اختبارات أندرويد المتقدم (wave4): ويدجت، خدمة أمامية، عمل مجدول،
# إشعارات غنية، روابط عميقة، هدف مشاركة، بصمة حيوية، حافظة/SAF.
# إعدادات + توليد مانيفست/موارد + مترجم + مفسر + بناء APK حقيقي.
# شغلها: python3 tests/test_android_plus.py
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import android_plus as AP
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang.project import build_apk, find_toolchain, load_config, \
    manifest_xml

ROOT = os.path.join(os.path.dirname(__file__), "..")
EXAMPLE = os.path.join(ROOT, "examples", "android-plus")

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


def run_interp(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue()


# ---------- إعدادات الويدجت ----------
def t_widget_defaults():
    w = AP.normalize_widgets({"ويدجت": True}, "تطبيقي")[0]
    eq(w["title"], "تطبيقي")
    eq((w["width"], w["height"], w["update_minutes"]), (2, 1, 30))


def t_widget_arabic_config():
    w = AP.normalize_widgets({"ويدجت": {
        "عنوان": "مهامي", "نص": "افتح", "عرض": 4, "ارتفاع": 2,
        "تحديث_دقائق": 0, "صفحة": "الرئيسية"}})[0]
    eq((w["title"], w["width"], w["height"], w["page"]),
       ("مهامي", 4, 2, "الرئيسية"))


def t_widget_list_two():
    ws = AP.normalize_widgets({"widget": [{}, {"title": "تاني"}]})
    eq(len(ws), 2)
    eq(ws[1]["index"], 1)


def t_widget_bad_dims():
    raises(lambda: AP.normalize_widgets({"ويدجت": {"عرض": 9}}), "من 1 لـ 5")
    raises(lambda: AP.normalize_widgets({"ويدجت": {"ارتفاع": 0}}),
           "من 1 لـ 5")


def t_widget_bad_update():
    # أندرويد نفسه بيرفض updatePeriodMillis أقل من 30 دقيقة
    raises(lambda: AP.normalize_widgets({"ويدجت": {"تحديث_دقائق": 5}}),
           "30")


def t_widget_bad_color_and_shape():
    raises(lambda: AP.normalize_widgets({"ويدجت": {"خلفية": "أحمر"}}),
           "#RRGGBB")
    raises(lambda: AP.normalize_widgets({"ويدجت": "نص"}), "قاموس")


# ---------- روابط عميقة وهدف مشاركة ----------
def t_deep_link_dict_and_string():
    eq(AP.normalize_deep_links({"رابط_عميق": {
        "مخطط": "myapp", "مضيف": "open", "مسار": "/item"}}),
        [{"scheme": "myapp", "host": "open", "path": "/item",
          "auto_verify": False}])
    eq(AP.normalize_deep_links({"deep_link": "myapp://open/x"})[0]["host"],
       "open")


def t_deep_link_errors():
    raises(lambda: AP.normalize_deep_links(
        {"رابط_عميق": {"مخطط": "1bad"}}), "مخطط")
    raises(lambda: AP.normalize_deep_links(
        {"رابط_عميق": {"مخطط": "https"}}), "مضيف")
    raises(lambda: AP.normalize_deep_links(
        {"رابط_عميق": {"مخطط": "myapp", "مسار": "item"}}), "يبدأ بـ /")
    raises(lambda: AP.normalize_deep_links({"رابط_عميق": "مش رابط"}),
           "مخطط://مضيف")


def t_share_target():
    eq(AP.normalize_share_target({"هدف_مشاركة": True}),
       {"types": ["text/plain"], "multiple": False})
    eq(AP.normalize_share_target({"هدف_مشاركة": {
        "أنواع": ["image/*"], "متعدد": True}})["multiple"], True)
    eq(AP.normalize_share_target({}), None)


def t_share_target_bad_mime():
    raises(lambda: AP.normalize_share_target(
        {"هدف_مشاركة": {"أنواع": ["مش نوع"]}}), "MIME")


# ---------- مسح الكود + تجميع المكونات ----------
def _stmts(src):
    from sahl_lang.lexer import tokenize
    from sahl_lang.parser import Parser
    return Parser(tokenize(src)).parse()


def t_scan_literal_deep_link_and_share():
    comp = AP.collect_components({}, _stmts(
        'تطبيق "س" { متغير ر = رابط_عميق("myapp", "open", "/x") '
        'عند_مشاركة(دالة(ب) { اطبع(ب) }) }'))
    eq(comp["deep_links"][0]["scheme"], "myapp")
    eq(comp["share"], {"types": ["text/plain"], "multiple": False})


def t_scan_permissions_from_usage():
    comp = AP.collect_components({}, _stmts(
        'تطبيق "س" { خدمة_خلفية("ع", "ن") عمل_دوري("م", 30, "ع", "ن") '
        'اشعار_غني("ع", "ن") بصمة_حيوية("ع", دالة(ن، س) { اطبع(ن) }) }'))
    for perm in ("FOREGROUND_SERVICE", "FOREGROUND_SERVICE_DATA_SYNC",
                 "RECEIVE_BOOT_COMPLETED", "POST_NOTIFICATIONS",
                 "USE_BIOMETRIC"):
        assert any(perm in p for p in comp["permissions"]), perm


def t_scan_basma_hash_no_biometric_perm():
    comp = AP.collect_components({}, _stmts(
        'تطبيق "س" { متغير ه = بصمة("abc") }'))
    assert not any("BIOMETRIC" in p for p in comp["permissions"])


def t_scan_basma_callback_biometric_perm():
    comp = AP.collect_components({}, _stmts(
        'تطبيق "س" { بصمة("تأكيد", دالة(ن، س) { اطبع(ن) }) }'))
    assert any("USE_BIOMETRIC" in p for p in comp["permissions"])


# ---------- توليد المانيفست والموارد ----------
def _example_components():
    raw = json.load(open(os.path.join(EXAMPLE, "sahl.json"),
                         encoding="utf-8"))
    return AP.collect_components(raw, [], "أندرويد بلس")


def t_manifest_components():
    comp = _example_components()
    xml = manifest_xml("com.mostafa.androidplus", "أندرويد بلس",
                       comp["permissions"],
                       extra_app_children=AP.app_children_xml(comp),
                       activity_filters=AP.activity_filters_xml(comp))
    ET.fromstring(xml)  # XML سليم
    for needle in ("SahlWidgetProvider", "APPWIDGET_UPDATE",
                   "android.appwidget.provider", "@xml/sahl_widget_info",
                   "ForegroundService", 'foregroundServiceType="dataSync"',
                   "JobSvc", "BIND_JOB_SERVICE", "ActionReceiver",
                   'android:scheme="sahlplus"', 'android:host="open"',
                   'android:pathPrefix="/item"',
                   "android.intent.action.SEND",
                   "android.intent.action.SEND_MULTIPLE",
                   'android:mimeType="image/*"', 'launchMode="singleTop"'):
        assert needle in xml, needle


def t_manifest_default_runtime_components():
    # حتى من غير إعداد: الخدمة والعمل المجدول معلنين دايماً
    xml = manifest_xml("com.x.y", "س", [])
    assert "ForegroundService" in xml and "JobSvc" in xml


def t_widget_generated_files():
    comp = _example_components()
    java_files, res_files = AP.generated_files(
        comp, "com.mostafa.androidplus")
    provider = java_files[
        "com/mostafa/androidplus/SahlWidgetProvider.java"]
    assert "extends AppWidgetProvider" in provider
    assert "RemoteViews" in provider and "sahl_widget_page" in provider
    layout = res_files["layout/sahl_widget.xml"]
    ET.fromstring(layout)
    assert "sahl_widget_title" in layout
    info = res_files["xml/sahl_widget_info.xml"]
    ET.fromstring(info)
    assert 'updatePeriodMillis="1800000"' in info
    assert 'initialLayout="@layout/sahl_widget"' in info
    assert "drawable/sahl_widget_bg.xml" in res_files


def t_widget_escapes_xml():
    comp = AP.collect_components(
        {"ويدجت": {"عنوان": 'أ "ب" <ج>', "نص": "x & y"}}, [])
    _java, res = AP.generated_files(comp, "com.x.y")
    ET.fromstring(res["layout/sahl_widget.xml"])
    assert "&amp;" in res["layout/sahl_widget.xml"]


def t_load_config_validates_android_plus():
    with tempfile.TemporaryDirectory() as td:
        with open(os.path.join(td, "sahl.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"name": "س", "package": "com.x.y",
                       "ويدجت": {"عرض": 99}}, f, ensure_ascii=False)
        raises(lambda: load_config(td), "من 1 لـ 5")


# ---------- المترجم ----------
SRC_ALL = '''تطبيق "تجربة" {
    عند_رابط(دالة(ر) { اطبع(ر) })
    عند_مشاركة(دالة(م) { اطبع(م) })
    متغير ه = بصمة("abc")
    بصمة("تأكيد", دالة(نجح، سبب) { اطبع(نجح) })
    متغير متاح = بصمة_متاحة()
    اشعار_غني("عنوان", "نص", {"تقدم": 40, "أزرار": ["افتح"]})
    خدمة_خلفية("شغال", "في الخلفية")
    اوقف_خدمة_خلفية()
    عمل_مجدول("تذكير", 60, "عنوان", "نص")
    عمل_دوري("مزامنة", 30, "عنوان", "نص")
    الغ_عمل("تذكير")
    متغير اعمال = اعمال_مجدولة()
    متغير رابط = رابط_عميق("myapp", "open", "/item/5")
    انسخ("نص")
    متغير ل = الصق()
    اختر_ملف("text/plain", دالة(ملف) { اطبع(ملف) })
    اختر_ملفات("*/*", دالة(ملفات) { اطبع(ملفات) })
    انشئ_ملف("a.txt", "text/plain", "محتوى")
    حدث_ويدجت("عنوان", "نص")
}'''


def t_codegen_android_builtins():
    java, _name, perms = transpile(SRC_ALL)
    for needle in ("SahlAndroid.foregroundService",
                   "SahlAndroid.scheduleWork",
                   "SahlAndroid.periodicWork",
                   "SahlAndroid.richNotify",
                   "SahlAndroid.biometricOrHash",
                   "SahlAndroid.biometricAvailable",
                   "SahlAndroid.onDeepLink", "SahlAndroid.onShare",
                   "SahlAndroid.deepLink", "SahlAndroid.copy",
                   "SahlAndroid.paste", "SahlAndroid.pickFile",
                   "SahlAndroid.pickFiles", "SahlAndroid.createFile",
                   "SahlAndroid.updateWidget",
                   "SahlAndroid.handleIntent(this, getIntent())",
                   "onNewIntent", "onActivityResult",
                   "import com.sahl.runtime.SahlAndroid;"):
        assert needle in java, needle
    for perm in ("POST_NOTIFICATIONS", "USE_BIOMETRIC",
                 "FOREGROUND_SERVICE", "RECEIVE_BOOT_COMPLETED"):
        assert any(perm in p for p in perms), perm


def t_codegen_arity_errors():
    raises(lambda: transpile(
        'تطبيق "س" { عمل_دوري("م") }'), "عمل_دوري")
    raises(lambda: transpile(
        'تطبيق "س" { عند_رابط("نص") }'), "دالة رد")
    raises(lambda: transpile(
        'تطبيق "س" { بصمة("أ", "ب", "ج", "د") }'), "بصمة")
    raises(lambda: transpile(
        'تطبيق "س" { خدمة_خلفية("أ", "ب", "ج", "د") }'), "خدمة_خلفية")


def t_codegen_hash_still_hash():
    java, _n, perms = transpile(
        'تطبيق "س" { متغير ه = بصمة("abc", "sha512") }')
    assert "biometricOrHash" in java  # التمييز وقت التشغيل بنوع القيمة
    assert not any("BIOMETRIC" in p for p in perms)


# ---------- المفسر ----------
def t_interp_clipboard_and_hash():
    out = run_interp('انسخ("سلام")\nاطبع(الصق())\nاطبع(بصمة("abc"))')
    assert "سلام" in out
    assert hashlib.sha256(b"abc").hexdigest() in out


def t_interp_biometric_honest_callback():
    out = run_interp(
        'بصمة("تأكيد", دالة(نجح، سبب) { اطبع(نجح) })\n'
        'اطبع(بصمة_متاحة())')
    assert "غلط" in out


def t_interp_work_and_notify():
    out = run_interp(
        'عمل_مجدول("ت", 60, "ع", "ن")\n'
        'عمل_دوري("م", 30, "ع", "ن")\n'
        'اطبع(طول(اعمال_مجدولة()))\n'
        'الغ_عمل("ت")\n'
        'اطبع(طول(اعمال_مجدولة()))\n'
        'اطبع(اشعار_غني("ع", "ن", {"تقدم": 50}))')
    assert "2" in out and "1" in out


def t_interp_errors():
    raises(lambda: run_interp('عمل_دوري("م", 5, "ع", "ن")'), "15 دقيقة")
    raises(lambda: run_interp('اشعار_غني("ع", "ن", {"تقدم": 150})'),
           "0 لـ 100")
    raises(lambda: run_interp('عمل_مجدول("م", -5, "ع", "ن")'), "سالب")
    raises(lambda: run_interp('اطبع(بصمة("abc", "خوارزمية_غلط"))'),
           "مش مدعومة")


def t_interp_deep_link_and_service():
    out = run_interp(
        'اطبع(رابط_عميق("myapp", "open", "/x"))\n'
        'خدمة_خلفية("شغال", "نص")\n'
        'اطبع(خدمة_شغالة())\n'
        'اوقف_خدمة_خلفية()\n'
        'اطبع(خدمة_شغالة())')
    assert "myapp://open/x" in out
    assert "صح" in out and "غلط" in out


def t_interp_pick_file_callback_none():
    out = run_interp(
        'اختر_ملف("*/*", دالة(ملف) { اطبع(ملف == فاضي) })')
    assert "صح" in out


# ---------- runtime Java ----------
def t_runtime_source_components():
    src = open(os.path.join(
        ROOT, "runtime/com/sahl/runtime/SahlAndroid.java"),
        encoding="utf-8").read()
    for needle in ("class ForegroundService extends Service",
                   "startForegroundService", "class JobSvc extends JobService",
                   "JobScheduler", "setPeriodic", "setPersisted(true)",
                   "BigTextStyle", "setProgress", "addAction",
                   "BiometricPrompt", "canAuthenticate",
                   "ACTION_OPEN_DOCUMENT", "ACTION_CREATE_DOCUMENT",
                   "takePersistableUriPermission", "ClipboardManager",
                   "ACTION_SEND_MULTIPLE", "handleIntent",
                   "handleActivityResult"):
        assert needle in src, needle


# ---------- مثال + بناء APK حقيقي ----------
def t_example_project_shape():
    cfg = load_config(EXAMPLE)
    eq(cfg.package, "com.mostafa.androidplus")
    comp = _example_components()
    eq(len(comp["widgets"]), 1)
    eq(comp["deep_links"][0]["scheme"], "sahlplus")
    assert comp["share"]["multiple"]


def t_build_apk_manifest_components():
    javac, _kt, sdk = find_toolchain()
    android_jar = os.path.join(sdk, "platforms", "android-34",
                               "android.jar")
    if not (os.path.exists(javac) and os.path.exists(android_jar)):
        print("    (تخطي: مفيش toolchain)")
        return
    with tempfile.TemporaryDirectory() as td:
        apk = os.path.join(td, "AndroidPlus.apk")
        out_apk, size, _name = build_apk(EXAMPLE, apk)
        assert size > 50000
        names = zipfile.ZipFile(out_apk).namelist()
        for entry in ("res/layout/sahl_widget.xml",
                      "res/xml/sahl_widget_info.xml",
                      "res/drawable/sahl_widget_bg.xml",
                      "classes.dex"):
            assert entry in names, entry
        aapt2 = os.path.join(sdk, "build-tools", "34.0.0", "aapt2")
        dump = subprocess.run(
            [aapt2, "dump", "xmltree", out_apk, "--file",
             "AndroidManifest.xml"], capture_output=True, text=True)
        eq(dump.returncode, 0)
        for needle in ("SahlWidgetProvider", "ForegroundService",
                       "JobSvc", "ActionReceiver", "sahlplus",
                       "APPWIDGET_UPDATE", "SEND_MULTIPLE",
                       "USE_BIOMETRIC", "FOREGROUND_SERVICE_DATA_SYNC",
                       "RECEIVE_BOOT_COMPLETED"):
            assert needle in dump.stdout, needle
        # تقرير البناء بيذكر المكونات
        report = json.load(open(os.path.join(
            EXAMPLE, "build", "reports", "build-report.json"),
            encoding="utf-8"))
        eq(report["android_components"]["widgets"], 1)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("t_") and callable(fn):
            check(name, fn)
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
