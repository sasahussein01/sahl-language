"""اختبارات اكتمال المتصفح wave5: مجموعات/متخفي/بحث/سطح مكتب/
تنزيلات/سجل/مفضلة بمجلدات/أوفلاين/بروكسي/VPN صريح + Gecko
WebExtension (uBlock) برهان تجميع. أوفلاين بالكامل."""
import io
import os
import subprocess
import unittest
import zipfile

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sahl_lang import deps as D
from sahl_lang.codegen import transpile
from sahl_lang.interpreter import Interpreter
from sahl_lang.project import GECKO_BRIDGE_JAVA, doctor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue()


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class BrowserInterpreterTest(unittest.TestCase):
    def test_tab_groups(self):
        out = run('''
متغير م = متصفح("https://example.com")
تبويب_جديد(م, "https://example.org/news")
مجموعة_تبويب(م, "شغل")
انقل_تبويب_لمجموعة(م, 0, "شغل")
اطبع مجموعات_التبويبات(م)
اطبع مجموعة_التبويب_الحالي(م)
تبويب_جديد(م, "https://example.net")
اطبع اقفل_مجموعة(م, "شغل")
اطبع عدد_التبويبات(م)
اطبع رابط_الحالي(م)
''')
        self.assertIn("شغل\t2\t0,1", out)
        self.assertIn("شغل", out)
        self.assertIn("1", out)
        self.assertIn("https://example.net", out)

    def test_incognito_no_history_and_close(self):
        out = run('''
متغير م = متصفح("https://example.com")
تبويب_متخفي(م, "https://secret.example")
اطبع هل_متخفي(م)
اطبع طول(ابحث_في_السجل(م, "secret"))
نزل_رابط(م, "https://secret.example/x.pdf")
اطبع طول(التنزيلات(م))
اطبع اقفل_المتخفي(م)
اطبع هل_متخفي(م)
اطبع عدد_التبويبات(م)
''')
        lines = out.split()
        self.assertEqual(lines, ["صح", "0", "0", "1", "غلط", "1"])

    def test_history_search(self):
        out = run('''
متغير م = متصفح("https://example.com")
افتح_في_المتصفح(م, "https://news.example/story")
تبويب_جديد(م, "https://example.org")
اطبع طول(سجل_المتصفح(م))
اطبع طول(ابحث_في_السجل(م, "NEWS"))
اطبع طول(ابحث_في_السجل(م, "example"))
اطبع طول(ابحث_في_السجل(م, "مش-موجود"))
امسح_السجل(م)
اطبع طول(سجل_المتصفح(م))
''')
        self.assertEqual(out.split(), ["3", "1", "3", "0", "0"])

    def test_bookmark_folders(self):
        out = run('''
متغير م = متصفح("https://example.com")
ضيف_مفضلة_في_مجلد(م, "أخبار", "https://news.example", "قراءة")
ضيف_مفضلة_في_مجلد(م, "مقال", "https://blog.example", "قراءة")
ضيف_مفضلة(م, "رئيسي", "https://example.com")
اطبع مجلدات_المفضلة(م)
اطبع مفضلة_مجلد(م, "قراءة")
اطبع طول(المفضلة(م))
اطبع امسح_مجلد_مفضلة(م, "قراءة")
اطبع طول(المفضلة(م))
''')
        self.assertIn("قراءة\t2", out)
        self.assertIn("أخبار\thttps://news.example", out)
        self.assertIn("3", out)
        self.assertIn("2", out)
        self.assertTrue(out.rstrip().endswith("1"))

    def test_downloads_recorded(self):
        out = run('''
متغير م = متصفح("https://example.com")
نزل_رابط(م, "https://example.com/file.pdf")
اطبع التنزيلات(م)
امسح_التنزيلات(م)
اطبع طول(التنزيلات(م))
''')
        self.assertIn("file.pdf\thttps://example.com/file.pdf\tمسجل", out)
        self.assertTrue(out.rstrip().endswith("0"))

    def test_desktop_and_find_and_offline(self):
        out = run('''
متغير م = متصفح("https://example.com")
اطبع هل_سطح_مكتب(م)
وضع_سطح_المكتب(م, صح)
اطبع هل_سطح_مكتب(م)
اعداد_متصفح(م, "سطح_مكتب", غلط)
اطبع هل_سطح_مكتب(م)
اطبع ابحث_في_الصفحة(م, "سهل")
اطبع التالي_في_الصفحة(م)
اطبع السابق_في_الصفحة(م)
اطبع اقفل_بحث_الصفحة(م)
اطبع لعبة_اوفلاين(م)
اطبع هل_متصل()
اطبع في_بي_ان_شغال()
''')
        self.assertEqual(out.split(),
                         ["غلط", "صح", "غلط"] + ["صح"] * 6 + ["غلط"])

    def test_proxy_validation(self):
        out = run('''
متغير م = متصفح("https://example.com")
اطبع البروكسي(م) == ""
اطبع اعداد_بروكسي(م, "127.0.0.1:8080")
اطبع البروكسي(م)
اطبع اعداد_بروكسي(م, "من-غير-منفذ")
اطبع اعداد_بروكسي(م, "127.0.0.1:99999")
اطبع البروكسي(م)
امسح_بروكسي(م)
اطبع البروكسي(م) == ""
''')
        self.assertEqual(out.split(),
                         ["صح", "صح", "127.0.0.1:8080", "غلط", "غلط",
                          "127.0.0.1:8080", "صح"])

    def test_gecko_symbolic(self):
        out = run('''
متغير م = متصفح_جيكو("https://example.com")
اطبع سطح_مكتب_جيكو(م, صح)
اطبع ثبت_اضافة_جيكو(م)
اطبع اضافات_جيكو(م)
اطبع بروكسي_جيكو(م, "127.0.0.1:8080")
اطبع بروكسي_جيكو(م, "غلط")
متغير خ = متصفح_جيكو_متخفي("https://example.org")
افتح_في_جيكو(خ, "https://example.net")
اطبع "تمام"
''')
        self.assertIn("ublock-origin", out)
        self.assertIn("تمام", out)
        self.assertEqual(out.split().count("صح"), 3)
        self.assertIn("غلط", out)


class BrowserCodegenTest(unittest.TestCase):
    def test_webview_mappings_and_permissions(self):
        java, _name, perms = transpile('''
تطبيق "متصفحي" {
    متغير م = متصفح("https://example.com")
    زر "أ" { تبويب_متخفي(م, "https://example.org") }
    زر "ب" { مجموعة_تبويب(م, "شغل") }
    زر "ج" { ابحث_في_الصفحة(م, "سهل") }
    زر "د" { التالي_في_الصفحة(م) }
    زر "ه" { السابق_في_الصفحة(م) }
    زر "و" { وضع_سطح_المكتب(م, صح) }
    زر "ز" { افتح_التنزيلات(م) }
    زر "ح" { ابحث_في_السجل(م, "x") }
    زر "ط" { ضيف_مفضلة_في_مجلد(م, "أ", "https://a.example", "قراءة") }
    زر "ي" { اعداد_بروكسي(م, "127.0.0.1:8080") }
    زر "ك" { لو هل_متصل() == غلط { لعبة_اوفلاين(م) } }
    زر "ل" { تنبيه نص(في_بي_ان_شغال()) }
    زر "م" { اقفل_المتخفي(م) }
}
''')
        for needle in ("SahlWeb.browser", "SahlWeb.newIncognitoTab",
                       "SahlWeb.setTabGroup", "SahlWeb.findInPage",
                       "SahlWeb.findNextForward", "SahlWeb.findNextBack",
                       "SahlWeb.setDesktop", "SahlWeb.openDownloads",
                       "SahlWeb.searchHistory",
                       "SahlWeb.addBookmarkToFolder", "SahlWeb.setProxy",
                       "SahlWeb.isOnline()", "SahlWeb.offlineGame",
                       "SahlWeb.vpnActive()", "SahlWeb.closeIncognito"):
            self.assertIn(needle, java)
        self.assertIn("android.permission.INTERNET", perms)
        self.assertIn("android.permission.ACCESS_NETWORK_STATE", perms)

    def test_gecko_mappings(self):
        java, _name, perms = transpile('''
تطبيق "جيكو" {
    متغير م = متصفح_جيكو("https://example.com")
    متغير خ = متصفح_جيكو_متخفي("https://example.org")
    زر "ثبت" { ثبت_اضافة_جيكو(م) }
    زر "ثبت رابط" { ثبت_اضافة_جيكو(م, "https://example.com/x.xpi") }
    زر "قائمة" { اضافات_جيكو(م) }
    زر "سطح" { سطح_مكتب_جيكو(م, صح) }
    زر "بروكسي" { بروكسي_جيكو(م, "127.0.0.1:8080") }
}
''')
        for needle in ("com.sahl.deps.SahlGecko.browser(",
                       "com.sahl.deps.SahlGecko.browserPrivate(",
                       "com.sahl.deps.SahlGecko.installExtension(",
                       "com.sahl.deps.SahlGecko.listExtensions(",
                       "com.sahl.deps.SahlGecko.setDesktop(",
                       "com.sahl.deps.SahlGecko.setProxy("):
            self.assertIn(needle, java)
        self.assertIn("android.permission.INTERNET", perms)


class BrowserRuntimeSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.java = read("runtime", "com", "sahl", "runtime", "SahlWeb.java")

    def test_tab_groups_and_incognito(self):
        for needle in ("class Tab", "boolean incognito", "String group",
                       "setTabGroup", "moveTabToGroup", "tabGroups",
                       "closeGroup", "newIncognitoTab", "closeIncognito",
                       "LOAD_NO_CACHE", "setDomStorageEnabled(false)",
                       "setAcceptThirdPartyCookies(w, false)",
                       "clearFormData"):
            self.assertIn(needle, self.java)

    def test_find_desktop_downloads_history_bookmarks(self):
        for needle in ("findBar", "setFindListener", "findAllAsync",
                       "findNext", "DESKTOP_UA", "setDesktop",
                       "DownloadManager.Query", "downloadStatus",
                       "showDownloadsDialog", "searchHistory",
                       "showHistoryDialog", "addBookmarkToFolder",
                       "bookmarkFolders", "showBookmarksDialog",
                       "showMenu", "showTabsDialog"):
            self.assertIn(needle, self.java)

    def test_offline_proxy_vpn_honesty(self):
        for needle in ("offlineGameHtml", "onReceivedError",
                       "isOnline(getContext())", "NET_CAPABILITY_INTERNET",
                       "TRANSPORT_VPN", "androidx.webkit.ProxyController",
                       "PROXY_OVERRIDE", "validProxy",
                       "البروكسي مش VPN", "CookieManager",
                       "مش معزولة"):
            self.assertIn(needle, self.java)

    def test_runtime_compiles(self):
        javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
        android_jar = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.isfile(javac) and os.path.isfile(android_jar)):
            self.skipTest("toolchain مش موجود")
        runtime = os.path.join(ROOT, "runtime", "com", "sahl", "runtime")
        sources = [os.path.join(runtime, f) for f in os.listdir(runtime)
                   if f.endswith(".java")]
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android_jar,
                 "-d", tmp] + sources,
                capture_output=True, text=True, timeout=300)
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])


class GeckoBridgeTest(unittest.TestCase):
    def test_webextension_ublock_install(self):
        for needle in ("WebExtensionController",
                       "getWebExtensionController().install(",
                       "ublock-origin/latest.xpi",
                       "addons.mozilla.org",
                       "PermissionPromptResponse",
                       "setPromptDelegate",
                       "installExtension", "listExtensions"):
            self.assertIn(needle, GECKO_BRIDGE_JAVA)

    def test_private_desktop_proxy_prefs(self):
        for needle in ("usePrivateMode(true)", "browserPrivate",
                       "USER_AGENT_MODE_DESKTOP", "setDesktop",
                       "network.proxy.type", "network.proxy.http",
                       "configFilePath", "setProxy",
                       "البروكسي مش VPN"):
            self.assertIn(needle, GECKO_BRIDGE_JAVA)

    def test_webkit_catalog_entry(self):
        report = D.parse_dependencies(
            {"dependencies": ["androidx.webkit:webkit:1.12.1"]})
        self.assertEqual(report.errors, [])
        self.assertEqual(report.dependencies[0].catalog, "webkit")
        self.assertEqual(report.dependencies[0].license, "Apache-2.0")

    def test_gecko_apk_proof_if_present(self):
        apk = os.path.join(ROOT, "examples", "gecko-proof", "build",
                           "GeckoProof.apk")
        if not os.path.isfile(apk):
            self.skipTest("GeckoProof.apk مش موجود (تنزيل 94MB صريح)")
        self.assertGreater(os.path.getsize(apk), 50 * 1024 * 1024)
        with zipfile.ZipFile(apk) as z:
            names = z.namelist()
        self.assertTrue(any(n.endswith(".dex") for n in names))
        self.assertTrue(any(n.startswith("lib/arm64-v8a/")
                            and n.endswith(".so") for n in names))
        # الـAPK الضخم في build/ المثال بس، مش dist
        dist = os.path.join(ROOT, "dist")
        if os.path.isdir(dist):
            self.assertFalse(any("gecko" in f.lower()
                                 for f in os.listdir(dist)))


class BrowserExampleDocsTest(unittest.TestCase):
    def test_browser_example_doctor_and_features(self):
        problems, _w, stats = doctor(os.path.join(ROOT, "examples",
                                                  "browser"))
        self.assertEqual(problems, [])
        self.assertEqual(stats["pages"], 3)
        home = read("examples", "browser", "src", "screens", "home.sahl")
        library = read("examples", "browser", "src", "screens",
                       "library.sahl")
        settings = read("examples", "browser", "src", "screens",
                        "settings.sahl")
        for needle in ("تبويب_متخفي", "ابحث_في_الصفحة", "وضع_سطح_المكتب",
                       "هل_متصل", "لعبة_اوفلاين", "ضيف_مفضلة_في_مجلد"):
            self.assertIn(needle, home)
        for needle in ("ابحث_في_السجل", "مجلدات_المفضلة",
                       "افتح_التنزيلات"):
            self.assertIn(needle, library)
        for needle in ("اعداد_بروكسي", "مجموعات_التبويبات",
                       "اقفل_المتخفي"):
            self.assertIn(needle, settings)

    def test_gecko_example_features(self):
        src = read("examples", "gecko-proof", "src", "main.sahl")
        for needle in ("متصفح_جيكو_متخفي", "ثبت_اضافة_جيكو",
                       "اضافات_جيكو", "سطح_مكتب_جيكو", "بروكسي_جيكو"):
            self.assertIn(needle, src)

    def test_docs_honesty(self):
        doc = read("docs", "browser.md")
        for needle in ("مفيهاش VPN", "البروكسي مش VPN", "VpnService",
                       "مش معزولة", "ProxyController", "uBlock Origin",
                       "مش** تجربة", "في_بي_ان_شغال"):
            self.assertIn(needle, doc)
        self.assertIn("docs/browser.md", read("docs", "coverage.md"))
        self.assertIn("docs/browser.md", read("docs", "roadmap.md"))

    def test_browser_apk_proof_if_present(self):
        apk = os.path.join(ROOT, "examples", "browser", "build",
                           "SahlBrowser.apk")
        if not os.path.isfile(apk):
            self.skipTest("SahlBrowser.apk مش مبني محلياً")
        with zipfile.ZipFile(apk) as z:
            self.assertIn("classes.dex", z.namelist())


if __name__ == "__main__":
    unittest.main()
