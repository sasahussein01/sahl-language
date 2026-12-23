"""اختبارات موجة 1.2 مسار A (لغة/قياسية نقية).

قبل الدمج: الدوال النقية وقاموس المدمجات مباشرة، وحقن
المدمجات في المفسر لتشغيل كود سهل والمثال، وتصريف
JAVA_SOURCE بـjavac (من .toolchain لو موجود) وتشغيل مرآة
Java ومقارنتها بنفس القيم المتوقعة من بايثون.
"""
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sahl_lang.builtins import make_builtins
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang import wave12_lang as w

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_sahl(code):
    """تشغيل بالمفسر مع حقن مدمجات موجة 1.2 (قبل الدمج)."""
    out = io.StringIO()
    interp = Interpreter(out=out)
    for name, fn in w.make_wave12_builtins().items():
        interp.globals.set(name, ("builtin", fn))
    interp.run(code)
    return out.getvalue()


class MoneyTest(unittest.TestCase):
    def test_exact_decimal(self):
        self.assertEqual(w.money_add("0.1", "0.2"), "0.3")
        self.assertEqual(w.money_add("1,234.50", "٠.٥"), "1235")
        self.assertEqual(w.money_sub("5", "5.25"), "-0.25")
        self.assertEqual(w.money_mul("19.99", 3), "59.97")
        self.assertEqual(w.money_mul("0.1", "0.1"), "0.01")
        self.assertEqual(w.money_add("1.005", "0", 2), "1.01")

    def test_div_round_modes(self):
        self.assertEqual(w.money_div("10", "3"), "3.33")
        self.assertEqual(w.money_div("10", "3", 4), "3.3333")
        self.assertEqual(w.money_round("2.5", 0), "3")
        self.assertEqual(w.money_round("2.5", 0, "half_even"), "2")
        self.assertEqual(w.money_round("3.5", 0, "نص_زوجي"), "4")
        self.assertEqual(w.money_round("-1.99", 1, "قطع"), "-1.9")
        self.assertEqual(w.money_round("1.21", 1, "up"), "1.3")
        with self.assertRaises(SahlError):
            w.money_div("1", "0")
        with self.assertRaises(SahlError):
            w.money_round("1", 2, "تقريب_سحري")
        with self.assertRaises(SahlError):
            w.money_add("مش فلوس", "1")

    def test_format_and_split(self):
        self.assertEqual(w.money_format("1234567.5"),
                         "1,234,567.50 ج.م")
        self.assertEqual(w.money_format("-99.9", "$"), "-99.90 $")
        self.assertEqual(w.money_format("5", ""), "5.00")
        parts = w.money_split("100", 3)
        self.assertEqual(parts, ["33.34", "33.33", "33.33"])
        self.assertEqual(w.money_add(w.money_add(parts[0], parts[1]),
                                     parts[2]), "100")
        self.assertEqual(w.money_split("-10", 3),
                         ["-3.34", "-3.33", "-3.33"])
        self.assertEqual(w.money_number("12.50"), 12.5)
        self.assertEqual(w.money_number("12.00"), 12)


class DateTest(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(w.date_add_days("2026-12-23", 10), "2027-01-02")
        self.assertEqual(w.date_add_days("2024-02-28", 1), "2024-02-29")
        self.assertEqual(w.date_add_days("2026-01-01 14:30:00", -1),
                         "2025-12-31 14:30:00")
        self.assertEqual(w.date_add_months("2024-01-31", 1), "2024-02-29")
        self.assertEqual(w.date_add_months("2026-03-31", -1), "2026-02-28")
        self.assertEqual(w.date_diff_days("2027-01-01", "2026-12-23"), 9)
        self.assertEqual(w.date_diff_days("2026-12-23", "2027-01-01"), -9)

    def test_weekday_format_leap(self):
        self.assertEqual(w.date_weekday("2026-12-23"), "الأربعاء")
        self.assertEqual(w.date_weekday("1970-01-01"), "الخميس")
        self.assertEqual(
            w.date_format("2026-12-23", "{يوم_اسم} %d {شهر_اسم} %Y"),
            "الأربعاء 23 ديسمبر 2026")
        self.assertEqual(w.date_format("2026-01-02 03:04:05",
                                       "%Y/%m/%d %H:%M:%S"),
                         "2026/01/02 03:04:05")
        self.assertTrue(w.is_leap_year(2024))
        self.assertFalse(w.is_leap_year(1900))
        self.assertTrue(w.is_leap_year("2000-06-01"))
        for bad in ("2026-02-30", "23/12/2026", "2026-13-01", 20261223):
            with self.assertRaises(SahlError, msg=repr(bad)):
                w.date_add_days(bad, 1)


class TextTest(unittest.TestCase):
    def test_slug_wrap(self):
        self.assertEqual(w.slugify("أهلا بالعالم! Hello World"),
                         "أهلا-بالعالم-hello-world")
        self.assertEqual(w.slugify("  --A__B--  "), "a-b")
        self.assertEqual(w.wrap_text("واحد اثنين ثلاثة أربعة", 11),
                         "واحد اثنين\nثلاثة أربعة")
        self.assertEqual(w.wrap_text("كلمةطويلةجدا هنا", 5),
                         "كلمةط\nويلةج\nدا\nهنا")
        self.assertEqual(w.wrap_text("أ ب\n\nج", 10), "أ ب\n\nج")

    def test_distance_extract(self):
        self.assertEqual(w.levenshtein("kitten", "sitting"), 3)
        self.assertEqual(w.levenshtein("", "أهلا"), 4)
        self.assertEqual(w.text_similarity("أهلا", "أهلا"), 1)
        self.assertEqual(w.text_similarity("", ""), 1)
        self.assertEqual(w.extract_numbers("عندي ٣ كتب بـ 12.5 و -4"),
                         [3, 12.5, -4])
        self.assertEqual(
            w.extract_emails("راسل a@b.com أو A@b.com و c@d.org"),
            ["a@b.com", "c@d.org"])


class CollectionsTest(unittest.TestCase):
    def test_chunk_window_zip(self):
        self.assertEqual(w.chunk_list([1, 2, 3, 4, 5], 2),
                         [[1, 2], [3, 4], [5]])
        self.assertEqual(w.chunk_list([], 3), [])
        self.assertEqual(w.window_list([1, 2, 3, 4], 2),
                         [[1, 2], [2, 3], [3, 4]])
        self.assertEqual(w.window_list([1, 2, 3, 4, 5], 2, 2),
                         [[1, 2], [3, 4]])
        self.assertEqual(w.zip_lists(["أ", "ب"], [1, 2, 3]),
                         [["أ", 1], ["ب", 2]])
        with self.assertRaises(SahlError):
            w.chunk_list([1], 0)

    def test_group_flatten_unique_freq(self):
        rows = [{"ن": "أ", "ق": 1}, {"ق": 2}, {"ن": "أ", "ق": 3}]
        grouped = w.group_by_key(rows, "ن")
        self.assertEqual([r["ق"] for r in grouped["أ"]], [1, 3])
        self.assertEqual(grouped[None], [{"ق": 2}])
        self.assertEqual(w.flatten_list([[1, [2]], 3]), [1, [2], 3])
        self.assertEqual(w.flatten_list([[1, [2]], 3], -1), [1, 2, 3])
        # 1 و1.0 نفس القيمة؛ صح متميزة عن 1
        self.assertEqual(w.unique_by([1, 1, 2, True, 1.0]), [1, 2, True])
        self.assertEqual(
            [r["ق"] for r in w.unique_by(rows, "ن")], [1, 2])
        self.assertEqual(w.frequencies(["أ", "ب", "أ"]), {"أ": 2, "ب": 1})

    def test_search_sort(self):
        self.assertEqual(w.binary_search([1, 3, 5, 7], 5), 2)
        self.assertEqual(w.binary_search([1, 3, 5, 7], 4), -1)
        self.assertEqual(w.binary_search(["أ", "ب", "ج"], "ب"), 1)
        rows = [{"اسم": "قلم", "سعر": 5}, {"اسم": "كشكول", "سعر": 20},
                {"اسم": "مسطرة", "سعر": 5}, {"اسم": "من غير سعر"}]
        asc = w.sort_by_key(rows, "سعر")
        self.assertEqual([r["اسم"] for r in asc],
                         ["قلم", "مسطرة", "كشكول", "من غير سعر"])
        desc = w.sort_by_key(rows, "سعر", True)
        self.assertEqual([r["اسم"] for r in desc],
                         ["كشكول", "قلم", "مسطرة", "من غير سعر"])


class ValidationTest(unittest.TestCase):
    def test_egyptian_phone(self):
        for good in ("01001234567", "+20 100 123 4567", "00201112345678",
                     "01512345678", "٠١٠٠١٢٣٤٥٦٧"):
            self.assertTrue(w.valid_egyptian_phone(good), good)
        for bad in ("01301234567", "0100123456", "0223456789", 1001234567):
            self.assertFalse(w.valid_egyptian_phone(bad), bad)
        self.assertEqual(w.normalize_egyptian_phone("0100 123 4567"),
                         "+201001234567")
        with self.assertRaises(SahlError):
            w.normalize_egyptian_phone("123")

    def test_email_url_iban(self):
        self.assertTrue(w.valid_email("mostafa.sahl@example.com"))
        self.assertFalse(w.valid_email("a@b"))
        self.assertFalse(w.valid_email(".a@b.com"))
        self.assertFalse(w.valid_email("a..b@c.com"))
        self.assertTrue(w.valid_url("https://example.com/path?q=1"))
        self.assertTrue(w.valid_url("http://localhost:8080/x"))
        self.assertFalse(w.valid_url("ftp://example.com"))
        self.assertFalse(w.valid_url("https://example"))
        # مثال IBAN مصري معروف البنية (mod-97 صالح)
        self.assertTrue(w.valid_iban("EG38 0019 0005 0000 0000 2631 8000 2"))
        self.assertFalse(w.valid_iban("EG390019000500000000263180002"))
        self.assertFalse(w.valid_iban("EG3800190005000000002631800"))

    def test_egyptian_id_structural(self):
        self.assertTrue(w.valid_egyptian_id("29001011234567"))
        info = w.egyptian_id_info("29001011234567")
        self.assertEqual(info, {"تاريخ_الميلاد": "1990-01-01",
                                "النوع": "أنثى", "كود_المحافظة": "12"})
        self.assertEqual(w.egyptian_id_info("30506220112355")["النوع"],
                         "ذكر")
        for bad in ("19001011234567", "29002301234567", "29001019934567",
                    "2900101123456", "2900101123456a"):
            self.assertFalse(w.valid_egyptian_id(bad), bad)
        with self.assertRaises(SahlError):
            w.egyptian_id_info("123")


class EncodingTest(unittest.TestCase):
    def test_uuid_hash_base64_url(self):
        uid = w.uuid_new()
        self.assertRegex(uid, r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-"
                              r"[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
        self.assertEqual(
            w.hash_hex("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        self.assertEqual(w.hash_hex("abc", "md5"),
                         "900150983cd24fb0d6963f7d28e17f72")
        with self.assertRaises(SahlError):
            w.hash_hex("abc", "sha999")
        self.assertEqual(w.base64_text("أهلا"), "2KPZh9mE2Kc=")
        self.assertEqual(w.base64_text_decode("2KPZh9mE2Kc="), "أهلا")
        with self.assertRaises(SahlError):
            w.base64_text_decode("مش!base64")
        self.assertEqual(w.url_encode_component("أهلا بالعالم"),
                         "%D8%A3%D9%87%D9%84%D8%A7%20"
                         "%D8%A8%D8%A7%D9%84%D8%B9%D8%A7%D9%84%D9%85")
        self.assertEqual(
            w.url_decode_component("%D8%A3%D9%87%D9%84%D8%A7+"
                                   "%D8%A8%D8%A7%D9%84%D8%B9%D8%A7%D9%84%D9%85"),
            "أهلا بالعالم")
        with self.assertRaises(SahlError):
            w.url_decode_component("%D8%A")


class JsonPathTest(unittest.TestCase):
    def test_paths(self):
        data = {"مستخدم": {"عناوين": [{"مدينة": "القاهرة"}],
                           "اسم": "مصطفى"}}
        self.assertEqual(w.json_path_get(data, "مستخدم.عناوين[0].مدينة"),
                         "القاهرة")
        self.assertEqual(w.json_path_get(data, "$.مستخدم.اسم"), "مصطفى")
        self.assertIsNone(w.json_path_get(data, "مستخدم.هاتف"))
        self.assertEqual(w.json_path_get(data, "مستخدم.هاتف", "مفيش"),
                         "مفيش")
        self.assertEqual(w.json_path_get('{"a": [10, 20]}', "a[1]"), 20)
        self.assertEqual(w.json_path_get(data, ""), data)
        with self.assertRaises(SahlError):
            w.json_path_get("{مش json", "a")
        with self.assertRaises(SahlError):
            w.json_path_get(data, "مستخدم..اسم")


class PureStateTest(unittest.TestCase):
    def test_backoff(self):
        self.assertEqual([w.backoff_delay(i) for i in range(5)],
                         [200, 400, 800, 1600, 3200])
        self.assertEqual(w.backoff_delay(20), 30000)
        self.assertEqual(w.backoff_delay(2, 100, 250), 250)

    def test_token_bucket(self):
        bucket = w.token_bucket(2, 1, 0)
        self.assertEqual(w.token_bucket_take(bucket, 0),
                         {"مسموح": True, "متبقي": 1, "انتظار_ملي": 0})
        self.assertTrue(w.token_bucket_take(bucket, 0)["مسموح"])
        denied = w.token_bucket_take(bucket, 0)
        self.assertEqual(denied, {"مسموح": False, "متبقي": 0,
                                  "انتظار_ملي": 1000})
        self.assertTrue(w.token_bucket_take(bucket, 1000)["مسموح"])
        never = w.token_bucket(1, 0, 0)
        w.token_bucket_take(never, 0)
        self.assertEqual(w.token_bucket_take(never, 99999)["انتظار_ملي"],
                         -1)

    def test_lru(self):
        cache = w.lru_cache(2)
        self.assertIsNone(w.lru_put(cache, "أ", 1))
        self.assertIsNone(w.lru_put(cache, "ب", 2))
        self.assertEqual(w.lru_get(cache, "أ"), 1)  # أ بقت الأحدث
        self.assertEqual(w.lru_put(cache, "ج", 3), "ب")
        self.assertIsNone(w.lru_get(cache, "ب"))
        self.assertEqual(w.lru_get(cache, "ب", "مفيش"), "مفيش")
        self.assertEqual(cache["ترتيب"], ["أ", "ج"])

    def test_state_machine(self):
        machine = w.state_machine(
            "جديد", {"جديد": {"ادفع": "مدفوع"},
                     "مدفوع:اشحن": "مشحون", "مدفوع:الغي": "ملغي"})
        self.assertEqual(w.state_current(machine), "جديد")
        self.assertTrue(w.state_can(machine, "ادفع"))
        self.assertFalse(w.state_can(machine, "اشحن"))
        with self.assertRaises(SahlError) as ctx:
            w.state_send(machine, "اشحن")
        self.assertIn("ادفع", str(ctx.exception))
        self.assertEqual(w.state_send(machine, "ادفع"), "مدفوع")
        self.assertEqual(w.state_send(machine, "اشحن"), "مشحون")
        self.assertEqual(machine["سجل"], ["ادفع", "اشحن"])


class BuiltinsContractTest(unittest.TestCase):
    def test_arity_table_and_factory(self):
        builtins = w.make_wave12_builtins()
        self.assertEqual(set(builtins), set(w.WAVE12_ARITY))
        self.assertEqual(len(builtins), 106)
        for name, (lo, hi, java_fn) in w.WAVE12_ARITY.items():
            self.assertLessEqual(lo, hi, name)
            self.assertTrue(java_fn.startswith("SahlWave12Lang."), name)
            method = java_fn.split(".", 1)[1]
            self.assertIn(f"public static Object {method}(",
                          w.JAVA_SOURCE, name)
        # نداء فعلي من القاموس بنفس عقد المفسر (args, line)
        self.assertEqual(builtins["اجمع_فلوس"](["0.1", "0.2"], 1), "0.3")
        self.assertEqual(builtins["money_add"](["0.1", "0.2"], 1), "0.3")
        with self.assertRaises(SahlError) as ctx:
            builtins["اجمع_فلوس"](["1"], 7)
        self.assertIn("بتاخد 2..3 قيمة", str(ctx.exception))

    def test_no_collision_with_existing_builtins(self):
        # بعد دمج 1.2: كل أسماء wave12 موجودة في المدمجات،
        # ومفيش اسم منها كان بيظلل دلالة أقدم (الأسماء مختارة غير متصادمة)
        existing = make_builtins(io.StringIO(), lambda *a: None,
                                 lambda *a: None)
        overlap = set(existing) & set(w.WAVE12_ARITY)
        self.assertEqual(overlap, set(w.WAVE12_ARITY))

    def test_interpreter_injected_and_example(self):
        out = run_sahl('اطبع اجمع_فلوس("0.1"، "0.2")\n'
                       'اطبع money_format("1234.5")\n'
                       'اطبع يوم_الأسبوع_تاريخ("2026-12-23")')
        self.assertEqual(out.splitlines(),
                         ["0.3", "1,234.50 ج.م", "الأربعاء"])
        with open(os.path.join(ROOT, "examples", "wave12-lang.sahl"),
                  encoding="utf-8") as f:
            example_out = run_sahl(f.read())
        for expected in ("0.3", "59.97 ج.م", "2027-01-02",
                         "الأربعاء 23 ديسمبر 2026", "القاهرة",
                         "+201001234567", "مدفوع"):
            self.assertIn(expected, example_out)


def find_javac():
    bundled = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
    if os.path.exists(bundled):
        return bundled
    return shutil.which("javac")


JAVA_MAIN = r"""
import com.sahl.runtime.SahlWave12Lang;
import java.util.*;
public class Main {
    static Map<Object, Object> map(Object... kv) {
        Map<Object, Object> m = new LinkedHashMap<Object, Object>();
        for (int i = 0; i < kv.length; i += 2) m.put(kv[i], kv[i + 1]);
        return m;
    }
    public static void main(String[] args) {
        System.out.println(SahlWave12Lang.moneyAdd("0.1", "0.2"));
        System.out.println(SahlWave12Lang.moneyDiv("10", "3"));
        System.out.println(SahlWave12Lang.moneyFormat("1234567.5"));
        System.out.println(SahlWave12Lang.moneySplit("100", 3L));
        System.out.println(SahlWave12Lang.dateAddDays("2026-12-23", 10L));
        System.out.println(SahlWave12Lang.dateAddMonths("2024-01-31", 1L));
        System.out.println(SahlWave12Lang.dateWeekday("2026-12-23"));
        System.out.println(SahlWave12Lang.slugify("أهلا بالعالم! Hello"));
        System.out.println(SahlWave12Lang.levenshtein("kitten", "sitting"));
        System.out.println(SahlWave12Lang.extractNumbers("عندي ٣ كتب بـ 12.5"));
        System.out.println(SahlWave12Lang.chunkList(
                Arrays.asList(1L, 2L, 3L, 4L, 5L), 2L));
        System.out.println(SahlWave12Lang.groupByKey(Arrays.asList(
                map("ن", "أ", "ق", 1L), map("ق", 2L)), "ن"));
        System.out.println(SahlWave12Lang.validEgyptianPhone(
                "+20 100 123 4567"));
        System.out.println(SahlWave12Lang.normalizeEgyptianPhone(
                "01001234567"));
        System.out.println(SahlWave12Lang.validIban(
                "EG380019000500000000263180002"));
        System.out.println(SahlWave12Lang.egyptianIdInfo("29001011234567"));
        System.out.println(SahlWave12Lang.hashHex("abc"));
        System.out.println(SahlWave12Lang.base64TextDecode(
                SahlWave12Lang.base64Text("أهلا")));
        System.out.println(SahlWave12Lang.urlDecodeComponent(
                SahlWave12Lang.urlEncodeComponent("أهلا بالعالم")));
        System.out.println(SahlWave12Lang.jsonPathGet(
                "{\"a\": {\"b\": [10, 20]}}", "a.b[1]"));
        System.out.println(SahlWave12Lang.backoffDelay(3L));
        Object bucket = SahlWave12Lang.tokenBucket(2L, 1L, 0L);
        System.out.println(SahlWave12Lang.tokenBucketTake(bucket, 0L));
        System.out.println(SahlWave12Lang.tokenBucketTake(bucket, 0L));
        System.out.println(SahlWave12Lang.tokenBucketTake(bucket, 0L));
        Object cache = SahlWave12Lang.lruCache(2L);
        SahlWave12Lang.lruPut(cache, "أ", 1L);
        SahlWave12Lang.lruPut(cache, "ب", 2L);
        System.out.println(SahlWave12Lang.lruGet(cache, "أ"));
        System.out.println(SahlWave12Lang.lruPut(cache, "ج", 3L));
        Object machine = SahlWave12Lang.stateMachine("جديد",
                map("جديد:ادفع", "مدفوع", "مدفوع:اشحن", "مشحون"));
        System.out.println(SahlWave12Lang.stateSend(machine, "ادفع"));
        System.out.println(SahlWave12Lang.stateCan(machine, "اشحن"));
        try {
            SahlWave12Lang.stateSend(machine, "ادفع");
            System.out.println("مفيش خطأ!");
        } catch (RuntimeException e) {
            System.out.println(e.getMessage());
        }
    }
}
"""

JAVA_EXPECTED = [
    "0.3", "3.33", "1,234,567.50 ج.م", "[33.34, 33.33, 33.33]",
    "2027-01-02", "2024-02-29", "الأربعاء", "أهلا-بالعالم-hello",
    "3", "[3, 12.5]", "[[1, 2], [3, 4], [5]]",
    "{أ=[{ن=أ, ق=1}], null=[{ق=2}]}", "true", "+201001234567",
    "true", "{تاريخ_الميلاد=1990-01-01, النوع=أنثى, كود_المحافظة=12}",
    "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    "أهلا", "أهلا بالعالم", "20", "1600",
    "{مسموح=true, متبقي=1, انتظار_ملي=0}",
    "{مسموح=true, متبقي=0, انتظار_ملي=0}",
    "{مسموح=false, متبقي=0, انتظار_ملي=1000}",
    "1", "ب", "مدفوع", "true",
    "«أرسل_حدث» الحدث «ادفع» مش مقبول من الحالة «مدفوع» — المقبول: اشحن",
]


class JavaParityTest(unittest.TestCase):
    def test_javac_and_run(self):
        javac = find_javac()
        if not javac:
            self.skipTest("javac مش موجود (لا .toolchain ولا PATH)")
        java = os.path.join(os.path.dirname(javac), "java")
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "com", "sahl", "runtime")
            os.makedirs(src_dir)
            runtime = os.path.join(src_dir, "SahlWave12Lang.java")
            with open(runtime, "w", encoding="utf-8") as f:
                f.write(w.JAVA_SOURCE)
            main = os.path.join(tmp, "Main.java")
            with open(main, "w", encoding="utf-8") as f:
                f.write(JAVA_MAIN)
            classes = os.path.join(tmp, "classes")
            os.makedirs(classes)
            compile_run = subprocess.run(
                [javac, "-encoding", "UTF-8", "-source", "8",
                 "-target", "8", "-d", classes, runtime, main],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(compile_run.returncode, 0,
                             compile_run.stderr)
            run = subprocess.run(
                [java, "-Dfile.encoding=UTF-8", "-cp", classes, "Main"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(run.stdout.splitlines(), JAVA_EXPECTED)


if __name__ == "__main__":
    unittest.main()
