"""اختبارات موجة 18 — أندرويد متقدم (وسائط/خرائط/إشعارات/خلفية/
ويدجت/نيات/صلاحيات/أمان).

ثلاث طبقات: نقي بايثون، برنامج سهل بالمفسر، ومرآة Java النقية
(SahlWave18Pure بلا أندرويد) متصرفة ومتشغلة على JVM بمقارنة JSON
قانوني. دوال الجهاز: تحقق + حالة مفسر صريحة + توليد كود ومانيفست
مشروط وصلاحيات — التشغيل الحقيقي على محاكي/جهاز بس.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from sahl_lang import wave18_android as w
from sahl_lang.android_plus import app_children_xml, collect_components
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang.lexer import tokenize
from sahl_lang.parser import Parser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAIRO = (30.0444, 31.2357)
ALEX = (31.2001, 29.9187)


def run_sahl(source):
    out = io.StringIO()
    Interpreter(out=out).run(source)
    return out.getvalue()


class PureTest(unittest.TestCase):
    def test_geo(self):
        self.assertEqual(w.geo_distance(*CAIRO, *ALEX), 179984)
        self.assertEqual(w.geo_bearing(*CAIRO, *ALEX), 315.9)
        dest = w.geo_destination(*CAIRO, 0, 1000)
        self.assertEqual(dest["خط_عرض"], 30.053393)
        self.assertEqual(dest["خط_طول"], 31.2357)
        self.assertTrue(w.geo_within(*CAIRO, *CAIRO, 10))
        self.assertFalse(w.geo_within(*ALEX, *CAIRO, 1000))
        with self.assertRaises(SahlError):
            w.geo_distance(91, 0, 0, 0)
        with self.assertRaises(SahlError):
            w.geo_destination(*CAIRO, 0, -5)

    def test_directions_url(self):
        url = w.directions_url(*ALEX, {"وضع": "مشي", "من": list(CAIRO),
                                       "نقاط": [[30.5, 31.0]]})
        self.assertEqual(
            url,
            "https://www.google.com/maps/dir/?api=1"
            "&destination=31.2001,29.9187&travelmode=walking"
            "&origin=30.0444,31.2357&waypoints=30.5,31")
        with self.assertRaises(SahlError):
            w.directions_url(*ALEX, {"وضع": "طيارة"})
        with self.assertRaises(SahlError):
            w.directions_url(*ALEX, {"نقاط": [[0, 0]] * 10})

    def test_password_and_totp(self):
        self.assertEqual(w.password_strength("123456")["درجة"], 0)
        self.assertEqual(
            w.password_strength("Sahl#2026xYz!long")["درجة"], 4)
        self.assertIn("8 حروف",
                      w.password_strength("abc")["ملاحظات"][0])
        # متجه RFC 6238: سر ASCII ‏12345678901234567890، وقت 59
        secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
        self.assertEqual(
            w.totp_code(secret, {"وقت": 59, "أرقام": 8}), "94287082")
        self.assertTrue(w.totp_verify(
            secret, "94287082", {"وقت": 59, "أرقام": 8}))
        self.assertTrue(w.totp_verify(
            secret, "94287082", {"وقت": 59 + 30, "أرقام": 8}))
        self.assertFalse(w.totp_verify(
            secret, "00000000", {"وقت": 59, "أرقام": 8}))
        with self.assertRaises(SahlError):
            w.totp_code("مش base32!")

    def test_permissions_and_intents(self):
        catalog = w.permission_catalog()
        self.assertEqual(len(catalog), 18)
        self.assertEqual(w.permission_info("كاميرا")["android"],
                         "android.permission.CAMERA")
        self.assertEqual(w.permission_info("موقع")["name"],
                         "fine_location")
        with self.assertRaises(SahlError):
            w.permission_info("طيران")
        entries = w.normalize_permissions(["كاميرا", "camera", "انترنت"])
        self.assertEqual(len(entries), 2)
        spec = w.intent_spec("إعدادات", {"شاشة": "واي_فاي"})
        self.assertEqual(spec["action"],
                         "android.settings.WIFI_SETTINGS")
        self.assertEqual(
            w.intent_spec("صفحة_متجر",
                          {"حزمة": "com.example.app"})["رابط"],
            "https://play.google.com/store/apps/details"
            "?id=com.example.app")
        with self.assertRaises(SahlError):
            w.intent_spec("رابط", {"رابط": "http://example.com"})
        with self.assertRaises(SahlError):
            w.intent_spec("فتح_تطبيق", {"حزمة": "مش حزمة"})

    def test_media_format(self):
        self.assertEqual(w.media_duration(125), "02:05")
        self.assertEqual(w.media_duration(3723), "1:02:03")
        self.assertEqual(w.aspect_ratio(1920, 1080)["نص"], "16:9")
        self.assertEqual(w.aspect_ratio(1080, 1920)["نسبة"], 0.5625)
        with self.assertRaises(SahlError):
            w.aspect_ratio(0, 10)


class InterpreterTest(unittest.TestCase):
    def test_program_exact(self):
        out = run_sahl(
            'اطبع(مسافة_جغرافية(30.0444، 31.2357، 31.2001، 29.9187))\n'
            'اطبع(اتجاه_جغرافي(30.0444، 31.2357، 31.2001، 29.9187))\n'
            'اطبع(رمز_تحقق_زمني("JBSWY3DPEHPK3PXP"، {"وقت": 1234567890}))\n'
            'اطبع(تنسيق_مدة_وسائط(3723))\n'
            'اطبع(نسبة_أبعاد(1920، 1080)["نص"])\n'
            'اطبع(معلومات_صلاحية("ميكروفون")["أندرويد"])\n')
        self.assertEqual(
            out,
            "179984\n315.9\n742275\n1:02:03\n16:9\n"
            "android.permission.RECORD_AUDIO\n")

    def test_device_unavailable_honest(self):
        out = run_sahl(
            'متغير ن = اختر_وسائط({"نوع": "صور"})\n'
            'اطبع(ن["ناجح"])\nاطبع(ن["سبب"])\n'
            'اطلب_صلاحيات(["كاميرا"]، دالة(ح) { اطبع(ح["سبب"]) })\n'
            'اطبع(حالة_تسجيل_صوت()["بيسجل"])\n')
        self.assertEqual(
            out, "غلط\nغير_متاح_في_المفسر\nغير_متاح_في_المفسر\nغلط\n")

    def test_device_validation_still_runs(self):
        with self.assertRaises(SahlError):
            run_sahl('نزل_ملف_نظام("http://example.com/x.zip")')
        with self.assertRaises(SahlError):
            run_sahl('اطلب_صلاحيات(["طيران"])')
        with self.assertRaises(SahlError):
            run_sahl('اشعار_برد("")')
        with self.assertRaises(SahlError):
            run_sahl('عين_مستوى_الصوت(150)')


class CodegenManifestTest(unittest.TestCase):
    SRC = ('تطبيق "تجربة" {\n'
           '    متغير س = مسافة_جغرافية(30.0، 31.0، 31.0، 32.0)\n'
           '    اشعار_برد("عنوان"، "نص")\n'
           '    منبه_اشعار(1893456000000، "منبه"، "نص")\n'
           '    سجل_صوت()\n'
           '    اطلب_صلاحيات(["كاميرا"، "ميكروفون"])\n'
           '}\n')

    def test_codegen_calls_and_permissions(self):
        java, _name, perms = transpile(self.SRC)
        self.assertIn("SahlWave18Pure.geoDistance", java)
        self.assertIn("SahlWave18Android.notifyWithReply", java)
        self.assertIn("SahlWave18Android.alarmNotify", java)
        self.assertIn("SahlWave18Android.init(this)", java)
        self.assertIn("handlePermissionResult", java)
        for perm in ("android.permission.POST_NOTIFICATIONS",
                     "android.permission.SCHEDULE_EXACT_ALARM",
                     "android.permission.RECORD_AUDIO",
                     "android.permission.CAMERA"):
            self.assertIn(perm, perms)

    def test_manifest_conditional_receivers(self):
        stmts = Parser(tokenize(self.SRC)).parse()
        components = collect_components({}, stmts)
        xml = app_children_xml(components, "com.example.app")
        self.assertIn("SahlWave18Android$ReplyReceiver", xml)
        self.assertIn("SahlWave18Android$AlarmReceiver", xml)
        self.assertIn("BOOT_COMPLETED", xml)
        plain = collect_components(
            {}, Parser(tokenize('تطبيق "عادي" { عنوان "أهلاً" }')).parse())
        self.assertNotIn("Wave18", app_children_xml(plain, "com.x.y"))
        self.assertEqual(plain["wave18"]["permissions"], [])


JAVA_HARNESS = r"""
import com.sahl.runtime.SahlWave18Pure;
import java.util.*;
public class Harness {
    static String json(Object v) {
        if (v == null) return "null";
        if (v instanceof Boolean || v instanceof Number) {
            if (v instanceof Double) {
                double d = (Double) v;
                if (d == Math.floor(d)) return String.valueOf((long) d);
            }
            return String.valueOf(v);
        }
        if (v instanceof String) {
            return "\"" + ((String) v).replace("\\", "\\\\")
                    .replace("\"", "\\\"") + "\"";
        }
        if (v instanceof List) {
            List<String> parts = new ArrayList<>();
            for (Object item : (List<?>) v) parts.add(json(item));
            return "[" + String.join(",", parts) + "]";
        }
        if (v instanceof Map) {
            Map<?, ?> m = (Map<?, ?>) v;
            List<String> keys = new ArrayList<>();
            for (Object k : m.keySet()) keys.add(String.valueOf(k));
            Collections.sort(keys);
            List<String> parts = new ArrayList<>();
            for (String k : keys) {
                parts.add(json(k) + ":" + json(m.get(k)));
            }
            return "{" + String.join(",", parts) + "}";
        }
        return json(String.valueOf(v));
    }
    static Map<String, Object> map(Object... p) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < p.length; i += 2) {
            m.put(String.valueOf(p[i]), p[i + 1]);
        }
        return m;
    }
    public static void main(String[] args) {
        List<Object> out = new ArrayList<>();
        out.add(SahlWave18Pure.geoDistance(30.0444, 31.2357, 31.2001, 29.9187));
        out.add(SahlWave18Pure.geoBearing(30.0444, 31.2357, 31.2001, 29.9187));
        out.add(SahlWave18Pure.geoDestination(30.0444, 31.2357, 45L, 5000L));
        out.add(SahlWave18Pure.geoWithin(30.05, 31.24, 30.0444, 31.2357, 2000L));
        out.add(SahlWave18Pure.directionsUrl(31.2001, 29.9187,
                map("وضع", "مشي", "من", Arrays.asList(30.0444, 31.2357),
                    "نقاط", Arrays.asList(Arrays.asList(30.5, 31.0)))));
        out.add(SahlWave18Pure.passwordStrength("Sahl#2026xYz!long"));
        out.add(SahlWave18Pure.passwordStrength("123456"));
        out.add(SahlWave18Pure.totpCode("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ",
                map("وقت", 59L, "أرقام", 8L)));
        out.add(SahlWave18Pure.totpVerify("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ",
                "94287082", map("وقت", 89L, "أرقام", 8L)));
        out.add(SahlWave18Pure.permissionInfo("كاميرا"));
        out.add(((List<?>) SahlWave18Pure.permissionCatalog()).size());
        out.add(SahlWave18Pure.intentSpec("إعدادات", map("شاشة", "واي_فاي")));
        out.add(SahlWave18Pure.intentSpec("صفحة_متجر",
                map("حزمة", "com.example.app")));
        out.add(SahlWave18Pure.mediaDuration(3723L));
        out.add(SahlWave18Pure.aspectRatio(1920L, 1080L));
        System.out.println(json(out));
    }
}
"""


class JavaParityTest(unittest.TestCase):
    def test_jvm_parity(self):
        javac = shutil.which("javac") or os.path.join(
            ROOT, ".toolchain", "jdk", "bin", "javac")
        java = shutil.which("java") or os.path.join(
            ROOT, ".toolchain", "jdk", "bin", "java")
        if not os.path.exists(javac):
            self.skipTest("javac مش موجود")
        tmp = tempfile.mkdtemp(prefix="sahl18-")
        try:
            with open(os.path.join(tmp, "Harness.java"), "w",
                      encoding="utf-8") as fh:
                fh.write(JAVA_HARNESS)
            pure = os.path.join(
                ROOT, "runtime", "com", "sahl", "runtime",
                "SahlWave18Pure.java")
            subprocess.run(
                [javac, "-encoding", "UTF-8", "-d", tmp, pure,
                 os.path.join(tmp, "Harness.java")],
                check=True, capture_output=True, text=True)
            got = subprocess.run([java, "-cp", tmp, "Harness"],
                                 check=True, capture_output=True,
                                 text=True).stdout.strip()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        expected = [
            w.geo_distance(*CAIRO, *ALEX),
            w.geo_bearing(*CAIRO, *ALEX),
            w.geo_destination(*CAIRO, 45, 5000),
            w.geo_within(30.05, 31.24, *CAIRO, 2000),
            w.directions_url(*ALEX, {"وضع": "مشي", "من": list(CAIRO),
                                     "نقاط": [[30.5, 31.0]]}),
            w.password_strength("Sahl#2026xYz!long"),
            w.password_strength("123456"),
            w.totp_code("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ",
                        {"وقت": 59, "أرقام": 8}),
            w.totp_verify("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ",
                          "94287082", {"وقت": 89, "أرقام": 8}),
            w.permission_info("كاميرا"),
            len(w.permission_catalog()),
            w.intent_spec("إعدادات", {"شاشة": "واي_فاي"}),
            w.intent_spec("صفحة_متجر", {"حزمة": "com.example.app"}),
            w.media_duration(3723),
            w.aspect_ratio(1920, 1080),
        ]
        self.assertEqual(
            got,
            json.dumps(expected, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")))


if __name__ == "__main__":
    unittest.main()
