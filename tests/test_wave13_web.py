"""اختبارات wave13 (Task B): بطاقة ويب مدمجة + إعدادات مكتبات جاهزة.

بطاقة_ويب/web_card فوق نفس SahlWeb.Browser (حواف مدورة/تقدم/
شريط عنوان/رجوع/تحديث/داكن/حالة خطأ وأوفلاين/جسر JS آمن)،
وpresets لـLottie/Media3/CameraX/Room بتكتب sahl.json بس.
أوفلاين بالكامل: مفيش تنزيل ولا شبكة في الاختبارات دي.
"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sahl_lang import deps as D
from sahl_lang.androidx_bridges import BRIDGES
from sahl_lang.cli import main as cli_main
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue()


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class WebCardInterpreterTest(unittest.TestCase):
    def test_card_options_and_state(self):
        out = run('''
متغير ب = بطاقة_ويب("https://example.com", {"ارتفاع": 9999, "داكن": صح, "عنوان": "مثال"})
اطبع حالة_بطاقة_ويب(ب)["ارتفاع"]
اطبع حالة_بطاقة_ويب(ب)["داكن"]
اطبع حالة_بطاقة_ويب(ب)["بطاقة"]
اطبع حالة_بطاقة_ويب(ب)["رابط"]
اطبع حالة_بطاقة_ويب(ب)["جسر"]
متغير ج = web_card("https://example.net", 240)
اطبع web_card_state(ج)["height"]
اطبع web_card_state(ج)["dark"]
متغير د = بطاقة_ويب("https://example.org")
اطبع حالة_بطاقة_ويب(د)["ارتفاع"]
''')
        self.assertEqual(out.split(),
                         ["720", "صح", "صح", "https://example.com",
                          "غلط", "240", "غلط", "320"])

    def test_card_reuses_browser_functions(self):
        out = run('''
متغير ب = بطاقة_ويب("https://example.com")
افتح_في_المتصفح(ب, "https://example.org/news")
اطبع رابط_الحالي(ب)
اطبع رجوع_متصفح(ب)
اطبع حدث_المتصفح(ب)
اعداد_متصفح(ب, "داكن", صح)
اطبع حالة_بطاقة_ويب(ب)["داكن"]
اطبع طول(سجل_المتصفح(ب))
''')
        lines = out.splitlines()
        self.assertEqual(lines[0], "https://example.org/news")
        self.assertEqual(lines[1:4], ["صح", "صح", "صح"])
        self.assertGreaterEqual(int(lines[4]), 1)

    def test_bridge_opt_in_and_remove(self):
        out = run('''
متغير ب = بطاقة_ويب("https://example.com", {"نطاقات_الجسر": ["example.com"]})
اطبع حالة_بطاقة_ويب(ب)["جسر"]
اطبع جسر_ويب(ب, دالة(رسالة، رابط) { اطبع رسالة })
اطبع حالة_بطاقة_ويب(ب)["جسر"]
اطبع اقفل_جسر_ويب(ب)
اطبع حالة_بطاقة_ويب(ب)["جسر"]
متغير ج = بطاقة_ويب("https://example.com", {"جسر": دالة(م، ر) { اطبع م }})
اطبع حالة_بطاقة_ويب(ج)["bridge"]
''')
        self.assertEqual(out.split(),
                         ["غلط", "صح", "صح", "صح", "غلط", "صح"])


class WebCardCodegenTest(unittest.TestCase):
    APP = '''
تطبيق "بطاقة" {
  صفحة "رئيسية" {
    متغير ب = بطاقة_ويب("https://example.com", {"ارتفاع": 320, "داكن": "تلقائي", "عنوان": "مثال"})
    جسر_ويب(ب, دالة(رسالة، رابط) { اطبع رسالة })
    متغير ح = حالة_بطاقة_ويب(ب)
    اقفل_جسر_ويب(ب)
  }
}
'''

    def test_codegen_emits_web_card_and_permissions(self):
        java, _name, perms = transpile(self.APP)
        self.assertIn("SahlWeb.webCard(", java)
        self.assertIn('"ارتفاع", 320L', java)
        self.assertIn("SahlWeb.webBridge(", java)
        self.assertIn("SahlWeb.removeWebBridge(", java)
        self.assertIn("SahlWeb.webCardState(", java)
        self.assertIn("android.permission.INTERNET", perms)
        self.assertIn("android.permission.ACCESS_NETWORK_STATE", perms)

    def test_codegen_height_number_and_arity(self):
        java, _n, _p = transpile(
            'تطبيق "x" { صفحة "p" { متغير ب = web_card('
            '"https://example.com", 280) } }')
        self.assertIn("SahlWeb.webCard(", java)
        self.assertIn("280L", java)
        with self.assertRaises(SahlError):
            transpile('تطبيق "x" { صفحة "p" { متغير ب = بطاقة_ويب() } }')
        with self.assertRaises(SahlError):
            transpile('تطبيق "x" { صفحة "p" { متغير ب = بطاقة_ويب('
                      '"https://a.example", 200, 300) } }')

    def test_runtime_card_features_present(self):
        java = read("runtime", "com", "sahl", "runtime", "SahlWeb.java")
        # بطاقة: حواف مدورة + قص + ارتفاع مقيد
        self.assertIn("setClipToOutline(true)", java)
        self.assertIn("o.setRoundRect", java)
        self.assertIn("clampHeight", java)
        # شريط هادي: تبويبات/قائمة مخفية في وضع البطاقة
        self.assertIn("if (card) tabLabel.setVisibility(View.GONE)", java)
        # تقدم ملوّن + حالة خطأ/أوفلاين بزر إعادة
        self.assertIn("setProgressTintList", java)
        self.assertIn("buildErrorPanel", java)
        self.assertIn("حاول تاني", java)
        self.assertIn("مفيش اتصال", java)
        # داكن تلقائي/مفروض على الصفحة
        self.assertIn("FORCE_DARK_ON", java)
        self.assertIn("wantsDark()", java)
        # SSL: إلغاء دايماً
        self.assertIn("onReceivedSslError", java)
        self.assertIn("handler.cancel()", java)
        # جسر آمن: https بس + حد حجم + نطاقات + إزالة صريحة
        self.assertIn("@JavascriptInterface", java)
        self.assertIn('addJavascriptInterface(new Bridge(), "Sahl")', java)
        self.assertIn('removeJavascriptInterface("Sahl")', java)
        self.assertIn("message.length() > 8192", java)
        self.assertIn('url.startsWith("https://")', java)
        self.assertIn("bridgeHosts", java)
        # الجسر مش بيتركب إلا لو bridgeFn موجود (opt-in)
        self.assertIn("if (bridgeFn != null)", java)


class PresetsTest(unittest.TestCase):
    def test_preset_coords_match_tested_bridges(self):
        # إحداثيات presets = نفس جسور AndroidX المجرّبة (منع انحراف)
        by_key = {b["key"]: b["coords"] for b in BRIDGES}
        for key in ("media3", "camerax", "room"):
            self.assertEqual(D.PRESETS[key]["dependencies"], by_key[key], key)
        # Lottie = نفس إصدار برهان examples/lottie-proof
        proof = json.loads(read("examples", "lottie-proof", "sahl.json"))
        self.assertEqual(proof["dependencies"],
                         [{"name": "lottie", "version": "6.5.2"}])
        self.assertEqual(D.PRESETS["lottie"]["dependencies"],
                         ["com.airbnb.android:lottie:6.5.2"])

    def test_apply_preset_adds_and_dedupes(self):
        config, added, already = D.apply_preset(
            {"name": "x", "dependencies": [
                "androidx.media3:media3-exoplayer:1.11.2"]}, "media3")
        self.assertEqual(added, ["androidx.media3:media3-ui:1.11.2"])
        self.assertEqual(already,
                         ["androidx.media3:media3-exoplayer:1.11.2"])
        self.assertIn("google()", config["repositories"])
        # تطبيق تاني: مفيش إضافة ولا تكرار
        config2, added2, already2 = D.apply_preset(config, "media3")
        self.assertEqual(added2, [])
        self.assertEqual(len(already2), 2)
        self.assertEqual(len(config2["dependencies"]), 2)
        self.assertEqual(D.parse_dependencies(config2).errors, [])

    def test_apply_preset_alias_and_all_four(self):
        config = {"name": "x"}
        for name in ("lottie", "media3", "camera", "room"):
            config, added, _already = D.apply_preset(config, name)
            self.assertTrue(added, name)
        report = D.parse_dependencies(config)
        self.assertEqual(report.errors, [])
        coords = {d.coordinate for d in report.dependencies}
        self.assertIn("androidx.camera:camera-view:1.7.0", coords)
        self.assertIn("androidx.tracing:tracing-ktx:1.3.0", coords)
        self.assertIn("androidx.room:room-runtime:2.8.5", coords)

    def test_apply_preset_conflict_and_unknown(self):
        with self.assertRaises(SahlError) as ctx:
            D.apply_preset({"dependencies": [
                {"name": "room", "version": "2.6.1"}]}, "room")
        self.assertIn("تعارض", str(ctx.exception))
        with self.assertRaises(SahlError):
            D.apply_preset({}, "سحر")

    def test_apply_preset_to_project_and_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "sahl.json"), "w",
                      encoding="utf-8") as f:
                json.dump({"name": "x", "package": "com.x.y"}, f)
            out = io.StringIO()
            with redirect_stdout(out):
                rc = cli_main(["deps", tmp, "--preset", "camerax"])
            self.assertEqual(rc, 0)
            self.assertIn("camera-core:1.7.0", out.getvalue())
            self.assertIn("--fetch", out.getvalue())
            with open(os.path.join(tmp, "sahl.json"),
                      encoding="utf-8") as f:
                config = json.load(f)
            self.assertEqual(len(config["dependencies"]), 6)
            self.assertEqual(D.parse_dependencies(config).errors, [])
            # من غير مشروع: خطأ واضح مش traceback
            err = io.StringIO()
            with redirect_stderr(err):
                rc = cli_main(["deps", "--preset", "room"])
            self.assertEqual(rc, 1)

    def test_cli_presets_listing(self):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = cli_main(["deps", "--presets"])
        self.assertEqual(rc, 0)
        text = out.getvalue()
        for name in ("lottie", "media3", "camerax", "room"):
            self.assertIn(name, text)
        self.assertIn("مشغل_احترافي", text)
        self.assertIn("قاعدة_روم", text)


class DocsTest(unittest.TestCase):
    def test_docs_cover_card_and_presets(self):
        browser = read("docs", "browser.md")
        self.assertIn("بطاقة_ويب", browser)
        self.assertIn("Sahl.postMessage", browser)
        self.assertIn("نطاقات_الجسر", browser)
        deps_doc = read("docs", "dependencies.md")
        self.assertIn("--presets", deps_doc)
        self.assertIn("--preset media3", deps_doc)


if __name__ == "__main__":
    unittest.main()
