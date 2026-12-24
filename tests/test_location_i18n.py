"""اختبارات موجة 6: موقع GPS حقيقي + ترجمة locales + تحصين APK.

موقعي() بـLocationManager وإذن وقت تشغيل، ترجمة() من موارد
strings.xml مولّدة من sahl.json (values/values-ar/values-en)
مع تبديل لغة، وallowBackup=false + dataExtractionRules +
usesCleartextTraffic=false + تحصين WebView.
"""
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.i18n import (generate_i18n_java, locale_resource_files,
                            parse_locales_config, resource_name, translate)
from sahl_lang.interpreter import Interpreter
from sahl_lang.project import (DATA_EXTRACTION_RULES_XML,
                               NETWORK_SECURITY_CONFIG_XML, build_apk,
                               doctor, find_toolchain, manifest_xml,
                               normalize_permissions)
from sahl_lang.release import release_manifest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "examples", "maps-app")

LOCALES_RAW = {
    "default_locale": "ar",
    "locales": {
        "ar": {"عنوان": "خرائط سهل", "مرحباً": "أهلاً {اسم}",
               "نسبة": "100% جاهز"},
        "en": {"عنوان": "Sahl Maps", "مرحباً": "Hello {اسم}"},
    },
}


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue()


def runtime_src(name):
    with open(os.path.join(ROOT, "runtime", "com", "sahl", "runtime", name),
              encoding="utf-8") as f:
        return f.read()


class I18nConfigTest(unittest.TestCase):
    def test_parse_locales_ar_en(self):
        cfg = parse_locales_config(LOCALES_RAW)
        self.assertEqual(cfg["default"], "ar")
        self.assertEqual(sorted(cfg["locales"]), ["ar", "en"])
        self.assertEqual(cfg["locales"]["en"]["عنوان"], "Sahl Maps")

    def test_parse_locales_default_inside_and_arabic_keys(self):
        cfg = parse_locales_config(
            {"locales": {"default": "en", "ar": {"أ": "١"},
                         "en": {"أ": "1"}}})
        self.assertEqual(cfg["default"], "en")
        cfg = parse_locales_config({"ترجمات": {"ar": {"أ": "١"}}})
        self.assertEqual(cfg["default"], "ar")

    def test_parse_locales_rejects_bad_shapes(self):
        for raw in ({"locales": {}},
                    {"locales": {"arabic!": {"أ": "١"}}},
                    {"locales": {"ar": {"أ": 5}}},
                    {"locales": {"ar": "مش قاموس"}},
                    {"default_locale": "fr",
                     "locales": {"ar": {"أ": "١"}}}):
            with self.assertRaises(SahlError, msg=str(raw)):
                parse_locales_config(raw)
        self.assertIsNone(parse_locales_config({}))

    def test_resource_files_values_ar_en(self):
        cfg = parse_locales_config(LOCALES_RAW)
        files = locale_resource_files(cfg)
        self.assertEqual(sorted(files), ["values-ar/strings.xml",
                                         "values-en/strings.xml",
                                         "values/strings.xml"])
        # الافتراضية في values وvalues-ar بنفس المحتوى
        self.assertEqual(files["values/strings.xml"],
                         files["values-ar/strings.xml"])
        for content in files.values():
            ET.fromstring(content)  # XML سليم
        ar = files["values-ar/strings.xml"]
        en = files["values-en/strings.xml"]
        name = resource_name("عنوان")
        self.assertIn(f'name="{name}"', ar)
        self.assertIn("خرائط سهل", ar)
        self.assertIn("Sahl Maps", en)
        # % بتتضاعف لموارد أندرويد
        self.assertIn("100%% جاهز", ar)

    def test_strings_escaping(self):
        cfg = parse_locales_config({"locales": {"ar": {
            "أ": "it's @home\nسطر", "ب": "  مسافات  "}}})
        xml = locale_resource_files(cfg)["values/strings.xml"]
        ET.fromstring(xml)
        self.assertIn("it\\'s @home\\nسطر", xml)
        self.assertIn('"  مسافات  "', xml)

    def test_generate_i18n_java(self):
        java = generate_i18n_java(parse_locales_config(LOCALES_RAW))
        self.assertIn('DEFAULT_LOCALE = "ar"', java)
        self.assertIn('"en", "عنوان", "Sahl Maps"', java)
        self.assertNotIn("*/strings", java)  # تعليق مايقفلش نفسه

    def test_translate_fallback_and_placeholders(self):
        cfg = parse_locales_config(LOCALES_RAW)
        self.assertEqual(translate(cfg, "en", "عنوان"), "Sahl Maps")
        # مفتاح ناقص في en بيقع للافتراضية ar
        self.assertEqual(translate(cfg, "en", "نسبة"), "100% جاهز")
        # مفتاح مجهول بيرجع نفسه، مفيش نص مخترع
        self.assertEqual(translate(cfg, "en", "مجهول"), "مجهول")
        self.assertEqual(
            translate(cfg, "ar", "مرحباً", {"اسم": "مصطفى"}),
            "أهلاً مصطفى")


class LocationI18nInterpreterTest(unittest.TestCase):
    def test_my_location_honest_failure_in_interpreter(self):
        out = run('موقعي(دالة(م) { اطبع م["ناجح"] اطبع م["سبب"] '
                  'اطبع م["خطأ"] })')
        self.assertIn("غلط", out)
        self.assertIn("مفسر", out)
        self.assertIn("GPS", out)

    def test_location_permission_and_recenter_interpreter(self):
        out = run('''
اطبع اذن_الموقع()
متغير خ = خريطة(30.04, 31.23, 12)
اطبع مركز_خريطة(خ, 29.98, 31.13, 15)
اطبع اوقف_الموقع()
''')
        self.assertIn("لا", out)
        self.assertIn("صح", out)

    def test_translate_without_locales_returns_key(self):
        out = run('اطبع ترجمة("عنوان")\nاطبع اللغة_الحالية()')
        self.assertIn("عنوان", out)
        self.assertIn("ar", out)

    def test_translate_and_switch_from_project_locales(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "src"))
            with open(os.path.join(tmp, "sahl.json"), "w",
                      encoding="utf-8") as f:
                json.dump({"name": "مترجم", "package": "com.x.y",
                           "entry": "src/main.sahl", **LOCALES_RAW},
                          f, ensure_ascii=False)
            with open(os.path.join(tmp, "src", "main.sahl"), "w",
                      encoding="utf-8") as f:
                f.write('''
اطبع ترجمة("عنوان")
اطبع ترجمة("مرحباً", {"اسم": "مصطفى"})
اطبع بدل_اللغة("en")
اطبع ترجمة("عنوان")
اطبع اللغة_الحالية()
اطبع بدل_اللغة("fr")
اطبع ترجمة("نسبة")
''')
            out = io.StringIO()
            Interpreter(out=out).run_file(tmp)
            text = out.getvalue()
            self.assertIn("خرائط سهل", text)
            self.assertIn("أهلاً مصطفى", text)
            self.assertIn("Sahl Maps", text)
            self.assertIn("en", text)
            self.assertIn("غلط", text)       # fr مش معلنة
            self.assertIn("100% جاهز", text)  # احتياطي الافتراضية


class LocationI18nCodegenTest(unittest.TestCase):
    CODE = '''
تطبيق "خرائط" {
    صفحة "الخريطة" ايقونة "map" {
        متغير خ = خريطة(30.04, 31.23, 12)
        عنوان ترجمة("عنوان")
        زر "موقعي" ايقونة "my_location" {
            موقعي(دالة(موقع) {
                لو موقع["ناجح"] {
                    مركز_خريطة(خ, موقع["خط_العرض"],
                        موقع["خط_الطول"], 15)
                } ولا { تنبيه موقع["خطأ"] }
            })
        }
        زر "EN" ايقونة "language" { بدل_اللغة("en") }
    }
}
'''

    def test_codegen_location_i18n_and_permissions(self):
        java, _name, perms = transpile(self.CODE)
        for needle in ("SahlLocation.myLocation", "SahlMedia.recenterMap",
                       "SahlI18n.tr", "SahlI18n.setLocale",
                       "SahlI18n.applySaved(this)",
                       "onRequestPermissionsResult",
                       "SahlLocation.handlePermissionResult"):
            self.assertIn(needle, java)
        # الدقيق والتقريبي معاً (اختيار الدقة أندرويد 12+)
        self.assertIn("android.permission.ACCESS_FINE_LOCATION", perms)
        self.assertIn("android.permission.ACCESS_COARSE_LOCATION", perms)

    def test_permission_statement_location_adds_coarse(self):
        _java, _name, perms = transpile(
            'تطبيق "س" { صلاحية "موقع" بطاقة { عنوان "أ" } }')
        self.assertIn("android.permission.ACCESS_FINE_LOCATION", perms)
        self.assertIn("android.permission.ACCESS_COARSE_LOCATION", perms)
        self.assertEqual(
            normalize_permissions(["موقع"]),
            ["android.permission.ACCESS_FINE_LOCATION",
             "android.permission.ACCESS_COARSE_LOCATION"])

    def test_location_callback_must_be_function(self):
        with self.assertRaises(SahlError):
            transpile('تطبيق "س" { بطاقة { زر "أ" { موقعي("نص") } } }')
        with self.assertRaises(SahlError):
            transpile('تطبيق "س" { بطاقة { زر "أ" { ترجمة() } } }')


class HardeningTest(unittest.TestCase):
    def test_manifest_hardening_attrs(self):
        xml = manifest_xml("com.x.y", "س", [])
        ET.fromstring(xml)
        for needle in ('android:allowBackup="false"',
                       'android:fullBackupContent="false"',
                       'android:dataExtractionRules='
                       '"@xml/sahl_data_extraction_rules"',
                       'android:usesCleartextTraffic="false"',
                       'android:networkSecurityConfig='
                       '"@xml/sahl_network_security_config"'):
            self.assertIn(needle, xml)

    def test_release_manifest_inherits_hardening(self):
        xml = release_manifest("com.x.y", "س", [], "@drawable/ic_launcher",
                               "1.0.0", 10000)
        self.assertIn('android:allowBackup="false"', xml)
        self.assertIn('android:usesCleartextTraffic="false"', xml)
        self.assertIn('android:debuggable="false"', xml)

    def test_data_extraction_rules_exclude_everything(self):
        root = ET.fromstring(DATA_EXTRACTION_RULES_XML)
        self.assertEqual(root.tag, "data-extraction-rules")
        for section in ("cloud-backup", "device-transfer"):
            el = root.find(section)
            self.assertIsNotNone(el, section)
            domains = {e.get("domain") for e in el.findall("exclude")}
            self.assertEqual(domains, {"root", "file", "database",
                                       "sharedpref", "external"})

    def test_network_security_config_cleartext_false(self):
        root = ET.fromstring(NETWORK_SECURITY_CONFIG_XML)
        base = root.find("base-config")
        self.assertEqual(base.get("cleartextTrafficPermitted"), "false")
        domains = [d.text for d in root.iter("domain")]
        self.assertEqual(sorted(domains), ["127.0.0.1", "localhost"])

    def test_webview_hardening_in_runtime(self):
        src = runtime_src("SahlWeb.java")
        for needle in ("setAllowFileAccess(false)",
                       "setAllowContentAccess(false)",
                       "setAllowFileAccessFromFileURLs(false)",
                       "setAllowUniversalAccessFromFileURLs(false)",
                       "MIXED_CONTENT_NEVER_ALLOW",
                       # موجة 23: موقع الويب رفض افتراضي، والسماح
                       # الصريح بـاذونات_ويب بس بيفتحه
                       "boolean allowLocation;",
                       "setGeolocationEnabled(allowLocation)",
                       "onGeolocationPermissionsShowPrompt",
                       "callback.invoke(origin, allowLocation, false)",
                       "setSafeBrowsingEnabled(true)",
                       "setWebContentsDebuggingEnabled(false)"):
            self.assertIn(needle, src)

    def test_location_runtime_real_gps(self):
        src = runtime_src("SahlLocation.java")
        for needle in ("LocationManager", "GPS_PROVIDER",
                       "NETWORK_PROVIDER", "requestPermissions",
                       "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION",
                       "getLastKnownLocation", "removeUpdates",
                       "handlePermissionResult"):
            self.assertIn(needle, src)

    def test_i18n_runtime_reads_resources_and_switches(self):
        src = runtime_src("SahlI18n.java")
        for needle in ("getIdentifier", "resourceName", "recreate()",
                       "setLayoutDirection", "applySaved"):
            self.assertIn(needle, src)

    def test_cleartext_guard_in_network_runtime(self):
        self.assertIn("requireHttps", runtime_src("SahlSecure.java"))
        self.assertIn("SahlSecure.requireHttps", runtime_src("SahlStd.java"))
        self.assertIn("SahlSecure.requireHttps", runtime_src("SahlRT.java"))


class MapsAppGpsTest(unittest.TestCase):
    def test_maps_app_uses_gps_i18n_and_doctor_clean(self):
        with open(os.path.join(MAPS, "sahl.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertEqual(sorted(cfg["locales"]), ["ar", "en"])
        self.assertEqual(cfg["default_locale"], "ar")
        src = ""
        for dirpath, _dirs, files in os.walk(os.path.join(MAPS, "src")):
            for fn in files:
                with open(os.path.join(dirpath, fn),
                          encoding="utf-8") as f:
                    src += f.read()
        for needle in ("موقعي(دالة(موقع)", "مركز_خريطة(خريطة_الرئيسية",
                       'ترجمة("عنوان_الخريطة")', 'بدل_اللغة("en")',
                       "اذن_الموقع()"):
            self.assertIn(needle, src)
        self.assertNotIn("مفيش GPS حقيقي", src)
        problems, _w, _stats = doctor(MAPS)
        self.assertEqual(problems, [])


class MapsApkManifestTest(unittest.TestCase):
    def test_build_maps_apk_verify_manifest_and_strings(self):
        _javac, _keytool, sdk = find_toolchain()
        aapt2 = os.path.join(sdk, "build-tools", "34.0.0", "aapt2")
        if not os.path.exists(aapt2):
            self.skipTest("مفيش Android SDK في .toolchain")
        with tempfile.TemporaryDirectory() as tmp:
            apk = os.path.join(tmp, "maps.apk")
            build_apk(MAPS, apk)
            self.assertTrue(os.path.getsize(apk) > 50_000)
            tree = subprocess.run(
                [aapt2, "dump", "xmltree", apk, "--file",
                 "AndroidManifest.xml"],
                capture_output=True, text=True).stdout
            for needle in ("allowBackup", "usesCleartextTraffic",
                           "dataExtractionRules", "networkSecurityConfig",
                           "ACCESS_FINE_LOCATION",
                           "ACCESS_COARSE_LOCATION"):
                self.assertIn(needle, tree)
            self.assertIn("allowBackup(0x01010280)=false", tree)
            self.assertIn("usesCleartextTraffic(0x010104ec)=false", tree)
            resources = subprocess.run(
                [aapt2, "dump", "resources", apk],
                capture_output=True, text=True).stdout
            self.assertIn("sahl_data_extraction_rules", resources)
            self.assertIn("sahl_network_security_config", resources)
            # ترجمات ar/en حقيقية في resources.arsc
            self.assertIn('"Map"', resources)
            self.assertIn("(en)", resources)
            self.assertIn("(ar)", resources)


if __name__ == "__main__":
    unittest.main()
