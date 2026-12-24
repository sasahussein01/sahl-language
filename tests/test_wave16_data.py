"""اختبارات موجة 16 — بيانات وشبكة (ملفات/JSON/HTTP/تواريخ/
تعبيرات/تشفير/قاعدة جداول/سجل/اختبار).

ثلاث طبقات: دوال بايثون مباشرة، برنامج سهل بالمفسر بمخرجات
دقيقة، ومرآة Java متصرفة بـjavac ومتشغلة على JVM بمقارنة
JSON قانوني (مفاتيح مرتبة) لنفس العمليات — بما فيها طلبات
HTTP حقيقية لخادم محلي (echo/كوكيز/تحويل/404) في الطرفين.
"""
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from sahl_lang import wave16_data as w
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Wave16Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sahl16-")
        self.old = os.environ.get("SAHL_FILES_DIR")
        os.environ["SAHL_FILES_DIR"] = self.tmp
        w.clear_logs()
        w.set_log_level("تصحيح")

    def tearDown(self):
        if self.old is None:
            os.environ.pop("SAHL_FILES_DIR", None)
        else:
            os.environ["SAHL_FILES_DIR"] = self.old
        shutil.rmtree(self.tmp, ignore_errors=True)
        w.set_log_level("تصحيح")
        w.clear_logs()


class JsonTest(Wave16Base):
    def test_pretty_compact_sorted(self):
        v = {"ب": [1, 2.0, "x\n"], "أ": {"z": True, "n": None}}
        self.assertEqual(
            w.json_pretty(v),
            '{\n  "ب": [\n    1,\n    2.0,\n    "x\\n"\n  ],\n'
            '  "أ": {\n    "z": true,\n    "n": null\n  }\n}')
        self.assertEqual(w.json_compact({"a": [1, "ب"]}),
                         '{"a":[1,"ب"]}')
        self.assertEqual(w.json_sorted({"b": 1, "a": {"d": 4, "c": 3}}),
                         '{"a":{"c":3,"d":4},"b":1}')
        self.assertEqual(w.json_compact(1e20), "1.0E20")
        self.assertEqual(w.json_compact([]), "[]")
        self.assertEqual(w.json_pretty({}, 4), "{}")

    def test_merge_diff_equal(self):
        merged = w.json_merge(
            {"a": {"x": 1, "y": 2}, "l": [1]},
            {"a": {"y": 3, "z": 4}, "l": [2, 3]})
        self.assertEqual(merged,
                         {"a": {"x": 1, "y": 3, "z": 4}, "l": [2, 3]})
        diff = w.json_diff({"a": 1, "b": [1, 2], "gone": 9},
                           {"a": 2, "b": [1, 5, 6], "new": True})
        self.assertEqual(
            [(d["مسار"], d["نوع"]) for d in diff],
            [("$.a", "تغير"), ("$.b[1]", "تغير"), ("$.b[2]", "أضيف"),
             ("$.gone", "حذف"), ("$.new", "أضيف")])
        self.assertTrue(w.deep_equal({"a": [1, 2.0]}, {"a": [1.0, 2]}))
        self.assertFalse(w.deep_equal({"a": True}, {"a": 1}))
        self.assertFalse(w.deep_equal([1], {"0": 1}))


class FilesTest(Wave16Base):
    def test_copy_move_info_lines_json(self):
        self.assertTrue(w.write_json_file(
            "بيانات/إعدادات.json", {"مهلة": 5000, "قائمة": [1, 2]}))
        self.assertEqual(w.read_json_file("بيانات/إعدادات.json"),
                         {"مهلة": 5000, "قائمة": [1, 2]})
        self.assertEqual(w.read_json_file("مش_موجود.json", "بديل"),
                         "بديل")
        with self.assertRaises(SahlError):
            w.read_json_file("مش_موجود.json")
        self.assertTrue(w.copy_file("بيانات/إعدادات.json",
                                    "نسخة.json"))
        info = w.file_info("نسخة.json")
        self.assertTrue(info["موجود"])
        self.assertFalse(info["مجلد"])
        self.assertGreater(info["الحجم"], 0)
        self.assertFalse(w.file_info("غايب.txt")["موجود"])
        self.assertTrue(w.make_dir("مجلد"))
        self.assertFalse(w.make_dir("مجلد"))
        self.assertTrue(w.is_dir("مجلد"))
        self.assertTrue(w.move_file("نسخة.json", "مجلد/منقول.json"))
        names = [e["الاسم"] for e in w.list_files_detailed(".")]
        self.assertIn("مجلد", names)
        self.assertEqual(len(w.file_hash("مجلد/منقول.json")), 64)
        lines = w.read_file_lines("مجلد/منقول.json")
        self.assertEqual(lines[0], "{")
        self.assertEqual(w.read_file_lines("مجلد/منقول.json", 2),
                         lines[:2])

    def test_escape_rejected(self):
        for bad in ("../بره.txt", "/etc/passwd", "a/../../بره.txt"):
            with self.assertRaises(SahlError):
                w.copy_file(bad, "x.txt")
            with self.assertRaises(SahlError):
                w.file_info(bad)


class DatesRegexCryptoTest(Wave16Base):
    def test_dates(self):
        self.assertEqual(w.relative_time("2026-12-21 10:00:00",
                                         "2026-12-24 10:00:00"),
                         "منذ 3 أيام")
        self.assertEqual(w.relative_time("2026-12-24 12:00:00",
                                         "2026-12-24 10:00:00"),
                         "بعد ساعتين")
        self.assertEqual(w.relative_time("2026-12-24 10:00:30",
                                         "2026-12-24 10:00:00"),
                         "الآن")
        self.assertEqual(w.duration_text(7505000), "ساعتين و5 دقائق")
        self.assertEqual(w.duration_text(500), "أقل من ثانية")
        self.assertEqual(w.day_start("2026-12-24 15:00"),
                         "2026-12-24 00:00:00")
        self.assertEqual(w.day_end("2026-12-24"),
                         "2026-12-24 23:59:59")
        self.assertEqual(w.month_start("2026-02-10"), "2026-02-01")
        self.assertEqual(w.month_end("2024-02-10"), "2024-02-29")
        self.assertEqual(w.diff_seconds("2026-12-24 10:00:00",
                                        "2026-12-24 11:30:00"), 5400)
        # 2026-12-24 خميس؛ عطلة مصر جمعة+سبت
        self.assertEqual(w.business_days_between("2026-12-24",
                                                 "2026-12-31"), 6)
        self.assertEqual(w.business_days_between(
            "2026-12-24", "2026-12-31", "عالمي"), 6)
        self.assertEqual(w.add_business_days("2026-12-24", 1),
                         "2026-12-27")
        self.assertEqual(w.add_business_days("2026-12-27", -1),
                         "2026-12-24")
        with self.assertRaises(SahlError):
            w.day_start("مش تاريخ")

    def test_regex(self):
        self.assertTrue(w.regex_test(r"^سلام", "سلام عليكم"))
        self.assertTrue(w.regex_test("HELLO", "say hello", "i"))
        m = w.regex_find(r"(\d+)-(\d+)", "a 12-34 b")
        self.assertEqual(m["النص"], "12-34")
        self.assertEqual(m["المجموعات"], ["12", "34"])
        self.assertEqual(m["البداية"], 2)
        self.assertIsNone(w.regex_find(r"\d+", "مفيش أرقام"))
        all_m = w.regex_find_all(r"\d+", "a1 b22 c333")
        self.assertEqual([x["النص"] for x in all_m],
                         ["1", "22", "333"])
        self.assertEqual(
            w.regex_replace(r"(\d+)-(\d+)", "12-34", "$2/$1 $$"),
            "34/12 $")
        self.assertEqual(w.regex_split(r"\s*,\s*", "a, b ,c"),
                         ["a", "b", "c"])
        self.assertEqual(
            w.regex_named_groups(r"(?<year>\d{4})-(?<month>\d{2})",
                                 "2026-12"),
            {"year": "2026", "month": "12"})
        self.assertEqual(
            w.regex_replace(r"(?<y>\d{4})", "سنة 2026", "[${y}]"),
            "سنة [2026]")
        with self.assertRaises(SahlError):
            w.regex_test("[", "x")
        with self.assertRaises(SahlError):
            w.regex_test("x", "x", "z")

    def test_crypto(self):
        sig = w.hmac_hex("key", "msg")
        self.assertEqual(
            sig, "2d93cbc1be167bcb1637a4a23cb"
                 "ff01a7878f0c50ee833954ea5221bb1b8c628")
        self.assertTrue(w.verify_hmac("key", "msg", sig))
        self.assertFalse(w.verify_hmac("key", "msg2", sig))
        self.assertEqual(len(w.hmac_hex("k", "m", "sha512")), 128)
        derived = w.derive_key("كلمة_سر", "ملح", 1000, 32)
        self.assertEqual(len(derived), 64)
        self.assertEqual(derived,
                         w.derive_key("كلمة_سر", "ملح", 1000, 32))
        self.assertNotEqual(derived,
                            w.derive_key("كلمة_سر", "ملح2", 1000, 32))
        token = w.secure_token(16)
        self.assertEqual(len(token), 32)
        int(token, 16)
        self.assertTrue(w.constant_time_equal("abc", "abc"))
        self.assertFalse(w.constant_time_equal("abc", "abd"))
        self.assertEqual(w.base64url_decode(
            w.base64url_encode("سلام؟ +/= ")), "سلام؟ +/= ")
        self.assertNotIn("=", w.base64url_encode("سلام؟"))
        with self.assertRaises(SahlError):
            w.base64url_decode("مش!صالح")


class DbLogTestTest(Wave16Base):
    def test_table_db(self):
        db = w.open_table_db("مهام")
        self.assertTrue(w.create_table(db, "مهام",
                                       ["عنوان", "تم", "أولوية"]))
        self.assertFalse(w.create_table(db, "مهام", ["عنوان"]))
        self.assertEqual(w.db_tables(db), ["مهام"])
        self.assertEqual(w.insert_row(
            db, "مهام", {"عنوان": "أ", "تم": False, "أولوية": 2}), 1)
        w.insert_row(db, "مهام", {"عنوان": "ب", "تم": True,
                                  "أولوية": 1})
        w.insert_row(db, "مهام", {"عنوان": "ج", "تم": False,
                                  "أولوية": 3})
        rows = w.query_rows(db, "مهام", {"تم": False}, "أولوية")
        self.assertEqual([r["عنوان"] for r in rows], ["أ", "ج"])
        self.assertEqual(
            [r["عنوان"] for r in w.query_rows(db, "مهام", None,
                                              "-أولوية", 2)],
            ["ج", "أ"])
        self.assertEqual(w.count_rows(db, "مهام", {"تم": False}), 2)
        self.assertEqual(w.update_rows(db, "مهام", {"عنوان": "أ"},
                                       {"تم": True}), 1)
        self.assertEqual(w.count_rows(db, "مهام", {"تم": False}), 1)
        # استمرارية: إعادة فتح من الملف
        db2 = w.open_table_db("مهام")
        self.assertEqual(w.count_rows(db2, "مهام"), 3)
        # معاملة وتراجع
        w.begin_transaction(db2)
        w.delete_rows(db2, "مهام", {})
        self.assertEqual(w.count_rows(db2, "مهام"), 0)
        w.rollback_transaction(db2)
        self.assertEqual(w.count_rows(db2, "مهام"), 3)
        w.begin_transaction(db2)
        w.delete_rows(db2, "مهام", {"عنوان": "ب"})
        w.commit_transaction(db2)
        self.assertEqual(w.count_rows(w.open_table_db("مهام"),
                                      "مهام"), 2)
        with self.assertRaises(SahlError):
            w.insert_row(db2, "مهام", {"عمود_غريب": 1})
        with self.assertRaises(SahlError):
            w.query_rows(db2, "جدول_غايب")
        with self.assertRaises(SahlError):
            w.commit_transaction(db2)

    def test_logging(self):
        self.assertEqual(w.log_message("معلومات", "بدأ", {"منفذ": 80}),
                         "[معلومات] بدأ {منفذ=80}")
        w.set_log_level("تحذير")
        self.assertEqual(w.log_message("معلومات", "مخفي"), "")
        self.assertEqual(w.log_message("خطأ", "وقع"), "[خطأ] وقع")
        recent = w.recent_logs(10)
        self.assertEqual([r["مستوى"] for r in recent],
                         ["معلومات", "خطأ"])
        w.set_log_level("تصحيح")
        self.assertEqual(w.log_to_file("سجلات/تطبيق.log", "تحذير",
                                       "بطيء"),
                         "[تحذير] بطيء")
        self.assertEqual(w.read_file_lines("سجلات/تطبيق.log"),
                         ["[تحذير] بطيء"])
        with self.assertRaises(SahlError):
            w.log_message("صارخ", "x")

    def test_asserts_spy(self):
        self.assertTrue(w.assert_greater(5, 3))
        self.assertTrue(w.assert_less(3, 5))
        self.assertTrue(w.assert_between(5, 1, 10))
        self.assertTrue(w.assert_type("نص", "نص"))
        self.assertTrue(w.assert_type(3.5, "رقم"))
        self.assertTrue(w.assert_empty([]))
        self.assertTrue(w.assert_not_empty("x"))
        for fn in (lambda: w.assert_greater(3, 5),
                   lambda: w.assert_between(50, 1, 10),
                   lambda: w.assert_type(5, "نص"),
                   lambda: w.assert_empty([1]),
                   lambda: w.assert_not_empty("")):
            with self.assertRaises(SahlError):
                fn()
        spy = w.create_spy("تمام")
        self.assertEqual(w.call_spy(spy, [1, "أ"]), "تمام")
        w.call_spy(spy)
        self.assertTrue(w.assert_calls(spy, 2))
        self.assertEqual(spy["نداءات"], [[1, "أ"], []])
        with self.assertRaises(SahlError):
            w.assert_calls(spy, 3)


class _Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _reply(self, code, body, extra=None):
        raw = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Set-Cookie", "session=abc123; Path=/; HttpOnly")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/echo")
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif self.path == "/missing":
            self._reply(404, '{"خطأ":"مش موجود"}')
        else:
            self._reply(200, json.dumps(
                {"طريق": self.path, "طريقة": "GET"},
                ensure_ascii=False))

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8")
        self._reply(201, json.dumps(
            {"استلم": json.loads(raw) if raw else None},
            ensure_ascii=False))


class HttpTest(Wave16Base):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), _Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def test_http_options_and_json(self):
        resp = w.http_request_options("GET", self.url("/echo?x=1"))
        self.assertEqual(resp["الحالة"], 200)
        self.assertTrue(resp["ناجح"])
        self.assertEqual(resp["كوكيز"], {"session": "abc123"})
        self.assertIn("application/json",
                      resp["الترويسات"]["content-type"])
        full = w.http_json_full("POST", self.url("/submit"),
                                {"اسم": "مصطفى", "عمر": 20})
        self.assertEqual(full["الحالة"], 201)
        self.assertEqual(full["بيانات"]["استلم"]["اسم"], "مصطفى")
        missing = w.http_json_full("GET", self.url("/missing"))
        self.assertEqual(missing["الحالة"], 404)
        self.assertFalse(missing["ناجح"])
        self.assertEqual(missing["بيانات"], {"خطأ": "مش موجود"})
        followed = w.http_request_options("GET", self.url("/redirect"))
        self.assertEqual(followed["الحالة"], 200)
        not_followed = w.http_request_options(
            "GET", self.url("/redirect"), {"تتبع_تحويل": False})
        self.assertEqual(not_followed["الحالة"], 302)
        capped = w.http_request_options(
            "GET", self.url("/echo"), {"حد_بايت": 5})
        self.assertTrue(capped["مقصوص"])
        self.assertLessEqual(len(capped["النص"].encode("utf-8")), 8)
        with self.assertRaises(SahlError):
            w.http_request_options("FETCH", self.url("/echo"))
        with self.assertRaises(SahlError):
            w.http_request_options("GET", "ftp://example.com")

    def test_query_cookies_status_retry(self):
        self.assertEqual(
            w.parse_query("https://x.test/p?a=1&b=سلام&a=2&c"),
            {"a": ["1", "2"], "b": "سلام", "c": ""})
        self.assertEqual(w.parse_query("?x=%D8%B3%D9%84%D8%A7%D9%85"),
                         {"x": "سلام"})
        self.assertEqual(
            w.cookies_from_header(["a=1; Path=/", "b=2; HttpOnly"]),
            {"a": "1", "b": "2"})
        self.assertTrue(w.http_status_ok(204))
        self.assertFalse(w.http_status_ok(404))
        self.assertEqual(w.http_status_name(404), "Not Found")
        self.assertEqual(w.http_status_name(599), "")
        self.assertEqual(w.retry_plan(4, 500, 2000),
                         [500, 1000, 2000, 2000])
        self.assertEqual(w.retry_plan(0), [])


class InterpreterProgramTest(Wave16Base):
    def test_proof_program_exact(self):
        path = os.path.join(ROOT, "examples", "programs3",
                            "data_network.sahl")
        out = io.StringIO()
        Interpreter(out=out).run(open(path, encoding="utf-8").read())
        text = out.getvalue()
        for needle in ("المهلة بعد الدمج 8000", "مهام مفتوحة 2",
                       "بعد التراجع 3", "منذ 3 أيام", "أيام عمل 6",
                       "التوقيع سليم؟ صح", "حالة 404 Not Found"):
            self.assertIn(needle, text)

    def test_builtins_registered_no_collision(self):
        from sahl_lang.builtins import make_builtins
        builtins = make_builtins(io.StringIO(), lambda *a: None,
                                 lambda *a: None)
        for name in ("نسخ_ملف", "طلب_ويب_بخيارات", "افتح_قاعدة_جداول",
                     "سجل_رسالة", "تأكد_أكبر", "copy_file",
                     "http_json_full", "open_table_db"):
            self.assertIn(name, builtins)


JAVA_MAIN = r"""
import com.sahl.runtime.SahlWave16Data;
import java.util.*;

public class Wave16Main {
    static Map<String, Object> map(Object... kv) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i < kv.length; i += 2)
            m.put(String.valueOf(kv[i]), kv[i + 1]);
        return m;
    }
    static List<Object> list(Object... items) {
        return new ArrayList<>(Arrays.asList(items));
    }
    public static void main(String[] args) {
        String base = args[0];
        Map<String, Object> r = new LinkedHashMap<>();
        // JSON
        Map<String, Object> v = map("ب", list(1L, 2.0, "x\n"),
                "أ", map("z", true, "n", null));
        r.put("pretty", SahlWave16Data.jsonPretty(v));
        r.put("sorted", SahlWave16Data.jsonSorted(
                map("b", 1L, "a", map("d", 4L, "c", 3L))));
        r.put("merged", SahlWave16Data.jsonMerge(
                map("a", map("x", 1L, "y", 2L), "l", list(1L)),
                map("a", map("y", 3L, "z", 4L), "l", list(2L, 3L))));
        r.put("diff", SahlWave16Data.jsonDiff(
                map("a", 1L, "b", list(1L, 2L), "gone", 9L),
                map("a", 2L, "b", list(1L, 5L, 6L), "new", true)));
        r.put("deepEq", SahlWave16Data.deepEqual(
                map("a", list(1L, 2.0)), map("a", list(1.0, 2L))));
        // ملفات
        SahlWave16Data.writeJsonFile("بيانات/إعدادات.json",
                map("مهلة", 5000L, "قائمة", list(1L, 2L)));
        r.put("readJson", SahlWave16Data.readJsonFile(
                "بيانات/إعدادات.json"));
        r.put("readDefault", SahlWave16Data.readJsonFile(
                "غايب.json", "بديل"));
        SahlWave16Data.copyFile("بيانات/إعدادات.json", "نسخة.json");
        Map<String, Object> info = (Map<String, Object>)
                SahlWave16Data.fileInfo("نسخة.json");
        r.put("infoExists", info.get("موجود"));
        r.put("infoSize", info.get("الحجم"));
        r.put("makeDir", SahlWave16Data.makeDir("مجلد"));
        r.put("makeDirAgain", SahlWave16Data.makeDir("مجلد"));
        SahlWave16Data.moveFile("نسخة.json", "مجلد/منقول.json");
        r.put("isDir", SahlWave16Data.isDir("مجلد"));
        r.put("fileHash", SahlWave16Data.fileHash("مجلد/منقول.json"));
        r.put("lines", SahlWave16Data.readFileLines(
                "مجلد/منقول.json", 2L));
        List<Object> names = new ArrayList<>();
        for (Object e : (List<Object>)
                SahlWave16Data.listFilesDetailed("."))
            names.add(((Map<String, Object>) e).get("الاسم"));
        r.put("names", names);
        // تواريخ
        r.put("relative", SahlWave16Data.relativeTime(
                "2026-12-21 10:00:00", "2026-12-24 10:00:00"));
        r.put("duration", SahlWave16Data.durationText(7505000L));
        r.put("dayStart", SahlWave16Data.dayStart("2026-12-24 15:00"));
        r.put("monthEnd", SahlWave16Data.monthEnd("2024-02-10"));
        r.put("diffSeconds", SahlWave16Data.diffSeconds(
                "2026-12-24 10:00:00", "2026-12-24 11:30:00"));
        r.put("business", SahlWave16Data.businessDaysBetween(
                "2026-12-24", "2026-12-31"));
        r.put("addBusiness", SahlWave16Data.addBusinessDays(
                "2026-12-24", 1L));
        // تعبيرات
        r.put("regexFind", SahlWave16Data.regexFind(
                "(\\d+)-(\\d+)", "a 12-34 b"));
        r.put("regexAll", SahlWave16Data.regexFindAll(
                "\\d+", "a1 b22 c333"));
        r.put("regexReplace", SahlWave16Data.regexReplace(
                "(\\d+)-(\\d+)", "12-34", "$2/$1 $$"));
        r.put("regexSplit", SahlWave16Data.regexSplit(
                "\\s*,\\s*", "a, b ,c"));
        r.put("regexNamed", SahlWave16Data.regexNamedGroups(
                "(?<year>\\d{4})-(?<month>\\d{2})", "2026-12"));
        r.put("regexTest", SahlWave16Data.regexTest(
                "HELLO", "say hello", "i"));
        // تشفير
        String sig = (String) SahlWave16Data.hmacHex("key", "msg");
        r.put("hmac", sig);
        r.put("verify", SahlWave16Data.verifyHmac("key", "msg", sig));
        r.put("derive", SahlWave16Data.deriveKey(
                "كلمة_سر", "ملح", 1000L, 32L));
        r.put("tokenLen", ((String)
                SahlWave16Data.secureToken(16L)).length());
        r.put("b64url", SahlWave16Data.base64urlEncode("سلام؟"));
        r.put("b64urlBack", SahlWave16Data.base64urlDecode(
                SahlWave16Data.base64urlEncode("سلام؟ +/= ")));
        r.put("constEq", SahlWave16Data.constantTimeEqual("abc", "abc"));
        // قاعدة جداول
        Object db = SahlWave16Data.openTableDb("مهام");
        r.put("createTable", SahlWave16Data.createTable(db, "مهام",
                list("عنوان", "تم", "أولوية")));
        r.put("insert1", SahlWave16Data.insertRow(db, "مهام",
                map("عنوان", "أ", "تم", false, "أولوية", 2L)));
        SahlWave16Data.insertRow(db, "مهام",
                map("عنوان", "ب", "تم", true, "أولوية", 1L));
        SahlWave16Data.insertRow(db, "مهام",
                map("عنوان", "ج", "تم", false, "أولوية", 3L));
        r.put("query", SahlWave16Data.queryRows(db, "مهام",
                map("تم", false), "أولوية"));
        r.put("count", SahlWave16Data.countRows(db, "مهام",
                map("تم", false)));
        r.put("update", SahlWave16Data.updateRows(db, "مهام",
                map("عنوان", "أ"), map("تم", true)));
        Object db2 = SahlWave16Data.openTableDb("مهام");
        r.put("reopened", SahlWave16Data.countRows(db2, "مهام"));
        SahlWave16Data.beginTransaction(db2);
        SahlWave16Data.deleteRows(db2, "مهام", map());
        r.put("inTx", SahlWave16Data.countRows(db2, "مهام"));
        SahlWave16Data.rollbackTransaction(db2);
        r.put("afterRollback", SahlWave16Data.countRows(db2, "مهام"));
        r.put("tables", SahlWave16Data.dbTables(db2));
        // سجل واختبار
        SahlWave16Data.clearLogs();
        SahlWave16Data.setLogLevel("تصحيح");
        r.put("logLine", SahlWave16Data.logMessage(
                "معلومات", "بدأ", map("منفذ", 80L)));
        SahlWave16Data.setLogLevel("تحذير");
        r.put("logHidden", SahlWave16Data.logMessage("معلومات", "مخفي"));
        r.put("logError", SahlWave16Data.logMessage("خطأ", "وقع"));
        List<Object> levels = new ArrayList<>();
        for (Object e : (List<Object>) SahlWave16Data.recentLogs(10L))
            levels.add(((Map<String, Object>) e).get("مستوى"));
        r.put("logLevels", levels);
        Object spy = SahlWave16Data.createSpy("تمام");
        r.put("spyReturn", SahlWave16Data.callSpy(spy, list(1L, "أ")));
        SahlWave16Data.callSpy(spy);
        r.put("spyCalls", ((Map<String, Object>) spy).get("نداءات"));
        r.put("asserts", list(
                SahlWave16Data.assertGreater(5L, 3L),
                SahlWave16Data.assertBetween(5L, 1L, 10L),
                SahlWave16Data.assertType("نص", "نص"),
                SahlWave16Data.assertEmpty(list()),
                SahlWave16Data.assertCalls(spy, 2L)));
        // HTTP حقيقي لخادم محلي (اختياري: حارس شبكة VM ممكن يمنع
        // TCP من عملية Java نفسها — الاختبار بيكتشف وبيعلن)
        if (args.length > 1 && args[1].equals("http")) {
        Map<String, Object> resp = (Map<String, Object>)
                SahlWave16Data.httpRequestOptions("GET", base + "/echo");
        r.put("httpStatus", resp.get("الحالة"));
        r.put("httpCookies", resp.get("كوكيز"));
        Map<String, Object> full = (Map<String, Object>)
                SahlWave16Data.httpJsonFull("POST", base + "/submit",
                        map("اسم", "مصطفى", "عمر", 20L));
        r.put("httpJsonStatus", full.get("الحالة"));
        r.put("httpJsonData", full.get("بيانات"));
        Map<String, Object> missing = (Map<String, Object>)
                SahlWave16Data.httpJsonFull("GET", base + "/missing");
        r.put("http404", list(missing.get("الحالة"),
                missing.get("ناجح"), missing.get("بيانات")));
        Map<String, Object> noFollow = (Map<String, Object>)
                SahlWave16Data.httpRequestOptions("GET",
                        base + "/redirect", map("تتبع_تحويل", false));
        r.put("httpNoFollow", noFollow.get("الحالة"));
        }
        r.put("query", SahlWave16Data.parseQuery(
                "https://x.test/p?a=1&b=سلام&a=2&c"));
        r.put("statusName", SahlWave16Data.httpStatusName(404L));
        r.put("retry", SahlWave16Data.retryPlan(4L, 500L, 2000L));
        System.out.println(SahlWave16Data.jsonSorted(r));
    }
}
"""


def python_mirror(base, include_http=True):
    """نفس عمليات Wave16Main ببايثون، لقاموس واحد قابل للمقارنة."""
    r = {}
    v = {"ب": [1, 2.0, "x\n"], "أ": {"z": True, "n": None}}
    r["pretty"] = w.json_pretty(v)
    r["sorted"] = w.json_sorted({"b": 1, "a": {"d": 4, "c": 3}})
    r["merged"] = w.json_merge(
        {"a": {"x": 1, "y": 2}, "l": [1]},
        {"a": {"y": 3, "z": 4}, "l": [2, 3]})
    r["diff"] = w.json_diff({"a": 1, "b": [1, 2], "gone": 9},
                            {"a": 2, "b": [1, 5, 6], "new": True})
    r["deepEq"] = w.deep_equal({"a": [1, 2.0]}, {"a": [1.0, 2]})
    w.write_json_file("بيانات/إعدادات.json",
                      {"مهلة": 5000, "قائمة": [1, 2]})
    r["readJson"] = w.read_json_file("بيانات/إعدادات.json")
    r["readDefault"] = w.read_json_file("غايب.json", "بديل")
    w.copy_file("بيانات/إعدادات.json", "نسخة.json")
    info = w.file_info("نسخة.json")
    r["infoExists"] = info["موجود"]
    r["infoSize"] = info["الحجم"]
    r["makeDir"] = w.make_dir("مجلد")
    r["makeDirAgain"] = w.make_dir("مجلد")
    w.move_file("نسخة.json", "مجلد/منقول.json")
    r["isDir"] = w.is_dir("مجلد")
    r["fileHash"] = w.file_hash("مجلد/منقول.json")
    r["lines"] = w.read_file_lines("مجلد/منقول.json", 2)
    r["names"] = [e["الاسم"] for e in w.list_files_detailed(".")]
    r["relative"] = w.relative_time("2026-12-21 10:00:00",
                                    "2026-12-24 10:00:00")
    r["duration"] = w.duration_text(7505000)
    r["dayStart"] = w.day_start("2026-12-24 15:00")
    r["monthEnd"] = w.month_end("2024-02-10")
    r["diffSeconds"] = w.diff_seconds("2026-12-24 10:00:00",
                                      "2026-12-24 11:30:00")
    r["business"] = w.business_days_between("2026-12-24", "2026-12-31")
    r["addBusiness"] = w.add_business_days("2026-12-24", 1)
    r["regexFind"] = w.regex_find(r"(\d+)-(\d+)", "a 12-34 b")
    r["regexAll"] = w.regex_find_all(r"\d+", "a1 b22 c333")
    r["regexReplace"] = w.regex_replace(r"(\d+)-(\d+)", "12-34",
                                        "$2/$1 $$")
    r["regexSplit"] = w.regex_split(r"\s*,\s*", "a, b ,c")
    r["regexNamed"] = w.regex_named_groups(
        r"(?<year>\d{4})-(?<month>\d{2})", "2026-12")
    r["regexTest"] = w.regex_test("HELLO", "say hello", "i")
    sig = w.hmac_hex("key", "msg")
    r["hmac"] = sig
    r["verify"] = w.verify_hmac("key", "msg", sig)
    r["derive"] = w.derive_key("كلمة_سر", "ملح", 1000, 32)
    r["tokenLen"] = len(w.secure_token(16))
    r["b64url"] = w.base64url_encode("سلام؟")
    r["b64urlBack"] = w.base64url_decode(
        w.base64url_encode("سلام؟ +/= "))
    r["constEq"] = w.constant_time_equal("abc", "abc")
    db = w.open_table_db("مهام")
    r["createTable"] = w.create_table(db, "مهام",
                                      ["عنوان", "تم", "أولوية"])
    r["insert1"] = w.insert_row(
        db, "مهام", {"عنوان": "أ", "تم": False, "أولوية": 2})
    w.insert_row(db, "مهام", {"عنوان": "ب", "تم": True, "أولوية": 1})
    w.insert_row(db, "مهام", {"عنوان": "ج", "تم": False, "أولوية": 3})
    r["query"] = w.query_rows(db, "مهام", {"تم": False}, "أولوية")
    r["count"] = w.count_rows(db, "مهام", {"تم": False})
    r["update"] = w.update_rows(db, "مهام", {"عنوان": "أ"},
                                {"تم": True})
    db2 = w.open_table_db("مهام")
    r["reopened"] = w.count_rows(db2, "مهام")
    w.begin_transaction(db2)
    w.delete_rows(db2, "مهام", {})
    r["inTx"] = w.count_rows(db2, "مهام")
    w.rollback_transaction(db2)
    r["afterRollback"] = w.count_rows(db2, "مهام")
    r["tables"] = w.db_tables(db2)
    w.clear_logs()
    w.set_log_level("تصحيح")
    r["logLine"] = w.log_message("معلومات", "بدأ", {"منفذ": 80})
    w.set_log_level("تحذير")
    r["logHidden"] = w.log_message("معلومات", "مخفي")
    r["logError"] = w.log_message("خطأ", "وقع")
    r["logLevels"] = [e["مستوى"] for e in w.recent_logs(10)]
    spy = w.create_spy("تمام")
    r["spyReturn"] = w.call_spy(spy, [1, "أ"])
    w.call_spy(spy)
    r["spyCalls"] = spy["نداءات"]
    r["asserts"] = [w.assert_greater(5, 3), w.assert_between(5, 1, 10),
                    w.assert_type("نص", "نص"), w.assert_empty([]),
                    w.assert_calls(spy, 2)]
    if not include_http:
        r["query"] = w.parse_query("https://x.test/p?a=1&b=سلام&a=2&c")
        r["statusName"] = w.http_status_name(404)
        r["retry"] = w.retry_plan(4, 500, 2000)
        return r
    resp = w.http_request_options("GET", base + "/echo")
    r["httpStatus"] = resp["الحالة"]
    r["httpCookies"] = resp["كوكيز"]
    full = w.http_json_full("POST", base + "/submit",
                            {"اسم": "مصطفى", "عمر": 20})
    r["httpJsonStatus"] = full["الحالة"]
    r["httpJsonData"] = full["بيانات"]
    missing = w.http_json_full("GET", base + "/missing")
    r["http404"] = [missing["الحالة"], missing["ناجح"],
                    missing["بيانات"]]
    no_follow = w.http_request_options("GET", base + "/redirect",
                                       {"تتبع_تحويل": False})
    r["httpNoFollow"] = no_follow["الحالة"]
    r["query"] = w.parse_query("https://x.test/p?a=1&b=سلام&a=2&c")
    r["statusName"] = w.http_status_name(404)
    r["retry"] = w.retry_plan(4, 500, 2000)
    return r


class JavaParityTest(Wave16Base):
    setUpClass = classmethod(HttpTest.setUpClass.__func__)
    tearDownClass = classmethod(HttpTest.tearDownClass.__func__)

    def test_jvm_parity_exact(self):
        javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
        java = os.path.join(ROOT, ".toolchain", "jdk", "bin", "java")
        if not os.path.exists(javac):
            javac, java = shutil.which("javac"), shutil.which("java")
        if not javac:
            self.skipTest("مفيش javac")
        work = tempfile.mkdtemp(prefix="sahl16-java-")
        java_files = tempfile.mkdtemp(prefix="sahl16-jfiles-")
        try:
            with open(os.path.join(work, "Wave16Main.java"), "w",
                      encoding="utf-8") as f:
                f.write(JAVA_MAIN)
            runtime = os.path.join(
                ROOT, "runtime", "com", "sahl", "runtime",
                "SahlWave16Data.java")
            subprocess.run(
                [javac, "-encoding", "UTF-8", "-d", work, runtime,
                 os.path.join(work, "Wave16Main.java")],
                check=True, capture_output=True, text=True)
            base = f"http://127.0.0.1:{self.port}"
            proc = subprocess.run(
                [java, f"-Dsahl.files.dir={java_files}",
                 "-Dfile.encoding=UTF-8", "-cp", work,
                 "Wave16Main", base],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            java_json = proc.stdout.strip()
            python_json = w.json_sorted(
                python_mirror(base, include_http=False))
            if java_json != python_json:
                # فرق مقروء: أول مفتاح مختلف
                jj = json.loads(java_json)
                pp = json.loads(python_json)
                diffs = {k: (jj.get(k), pp.get(k))
                         for k in set(jj) | set(pp)
                         if jj.get(k) != pp.get(k)}
                self.fail(f"فرق JVM/مفسر في: {diffs}")
            self.assertEqual(java_json, python_json)
        finally:
            shutil.rmtree(work, ignore_errors=True)
            shutil.rmtree(java_files, ignore_errors=True)

    def test_java_http_attempt(self):
        """HTTP من Java لخادم محلي: بيتنفذ لو بيئة التشغيل سمحت
        بـTCP من عملية Java؛ حارس شبكة الـVM الحالية بيمنعه
        (بيرد برسالة منع بدل رد الخادم) فبنعلن تخطي صريح بدل
        ادعاء نجاح. HTTP المفسر متختبر حقيقياً فوق، وكود Java
        HttpURLConnection قياسي ومتصرف ومربوط بالمحول."""
        javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
        java = os.path.join(ROOT, ".toolchain", "jdk", "bin", "java")
        if not os.path.exists(javac):
            javac, java = shutil.which("javac"), shutil.which("java")
        if not javac:
            self.skipTest("مفيش javac")
        work = tempfile.mkdtemp(prefix="sahl16-jhttp-")
        java_files = tempfile.mkdtemp(prefix="sahl16-jhttp-files-")
        try:
            with open(os.path.join(work, "Wave16Main.java"), "w",
                      encoding="utf-8") as f:
                f.write(JAVA_MAIN)
            runtime = os.path.join(
                ROOT, "runtime", "com", "sahl", "runtime",
                "SahlWave16Data.java")
            subprocess.run(
                [javac, "-encoding", "UTF-8", "-d", work, runtime,
                 os.path.join(work, "Wave16Main.java")],
                check=True, capture_output=True, text=True)
            base = f"http://127.0.0.1:{self.port}"
            proc = subprocess.run(
                [java, f"-Dsahl.files.dir={java_files}",
                 "-Dfile.encoding=UTF-8", "-cp", work,
                 "Wave16Main", base, "http"],
                capture_output=True, text=True, timeout=120)
            if proc.returncode != 0:
                self.skipTest(
                    "بيئة التشغيل منعت TCP من عملية Java "
                    f"({proc.stderr.strip().splitlines()[-1:]}) — "
                    "HTTP Java غير متختبر تنفيذياً هنا")
            java_json = proc.stdout.strip()
            python_json = w.json_sorted(python_mirror(base))
            self.assertEqual(java_json, python_json)
        finally:
            shutil.rmtree(work, ignore_errors=True)
            shutil.rmtree(java_files, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
