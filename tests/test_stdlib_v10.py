#!/usr/bin/env python3
# اختبارات مكتبة 1.0: جيسون/تعبيرات/تشفير/شبكة/وقت أغنى
# شغلها: python3 tests/test_stdlib_v10.py
import hashlib
import io
import json as pyjson
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang.stdlib_registry import (STDLIB_MODULES, canonical_module,
                                       is_stdlib_module, make_modules)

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


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue()


def run_err(src):
    try:
        run(src)
    except SahlError as e:
        return str(e)
    raise AssertionError(f"كان لازم يرمي SahlError: {src!r}")


def _modules_registered():
    for mod in ("جيسون", "تعبيرات", "تشفير", "شبكة"):
        assert mod in STDLIB_MODULES and is_stdlib_module(mod)
    eq(canonical_module("json"), "جيسون")
    eq(canonical_module("regex"), "تعبيرات")
    eq(canonical_module("crypto"), "تشفير")
    eq(canonical_module("http"), "شبكة")
    eq(canonical_module("datetime"), "وقت")
    mods = make_modules()
    for mod in ("جيسون", "تعبيرات", "تشفير", "شبكة", "وقت"):
        assert mods[mod], mod
    # أسماء عربي وإنجليزي لنفس الدالة
    assert mods["جيسون"]["حلل_جيسون"] is mods["جيسون"]["json_parse"]
    assert mods["شبكة"]["طلب_ويب"] is mods["شبكة"]["http_request"]
check("تسجيل الوحدات والأسماء البديلة عربي/إنجليزي", _modules_registered)


# ---------- جيسون ----------
def _json_ok():
    out = run('''
استورد جيسون
متغير ق = حلل_جيسون("{\\"اسم\\": \\"مصطفى\\", \\"قيم\\": [1, 2, 3], \\"نشط\\": true}")
اطبع ق["اسم"]
اطبع قيمة_جيسون(ق، "قيم.2")
اطبع قيمة_جيسون(ق، "مش.موجود", "افتراضي")
اطبع هل_جيسون("{\\"أ\\": 1}")
اطبع هل_جيسون("مش جيسون")
اطبع الى_جيسون({"أ": 1، "ب": [صح، فاضي]})
''')
    lines = out.strip().split("\n")
    eq(lines[0], "مصطفى")
    eq(lines[1], "3")
    eq(lines[2], "افتراضي")
    eq(lines[3], "صح")
    eq(lines[4], "غلط")
    eq(pyjson.loads(lines[5]), {"أ": 1, "ب": [True, None]})
    # الاسم الإنجليزي والاستيراد الإنجليزي
    eq(run('استورد json\nاطبع json_parse("[1, 2]")[1]\n').strip(), "2")
check("جيسون: تحليل/تحويل/مسار/فحص + إنجليزي", _json_ok)


def _json_err():
    assert "جيسون غلط" in run_err('استورد جيسون\nحلل_جيسون("{ناقص")')
    assert "مستنية نص" in run_err("استورد جيسون\nحلل_جيسون(5)")
    assert "بتاخد" in run_err("استورد جيسون\nحلل_جيسون()")
check("جيسون: أخطاء عربية (نص غلط/نوع/عدد)", _json_err)


# ---------- تعبيرات ----------
def _regex_ok():
    out = run('''
استورد تعبيرات
اطبع طابق_نمط("[0-9]+", "123")
اطبع طابق_نمط("[0-9]+", "12أ")
متغير م = ابحث_بنمط("([0-9]+) جنيه", "دفعت 250 جنيه")
اطبع م["النص"]
اطبع م["المجموعات"][0]
اطبع ابحث_بنمط("وهمي", "نص") == فاضي
اطبع كل_المطابقات("[0-9]+", "أ1 ب22 ج333")
اطبع استبدل_بنمط("[0-9]+", "عندي 5 و6", "#")
اطبع قسم_بنمط("،|;", "أ،ب;ج")
''')
    lines = out.strip().split("\n")
    eq(lines, ["صح", "غلط", "250 جنيه", "250", "صح",
               "[1، 22، 333]", "عندي # و#", "[أ، ب، ج]"])
check("تعبيرات: مطابقة/بحث/الكل/استبدال/تقسيم", _regex_ok)


def _regex_err():
    assert "نمط تعبيري غلط" in run_err('استورد تعبيرات\nطابق_نمط("([", "نص")')
    assert "بتاخد" in run_err('استورد تعبيرات\nابحث_بنمط("[0-9]")')
    assert "مستنية نص" in run_err("استورد تعبيرات\nقسم_بنمط(5، \"نص\")")
check("تعبيرات: نمط غلط وعدد ونوع", _regex_err)


# ---------- تشفير ----------
def _crypto_ok():
    out = run('''
استورد تشفير
اطبع بصمة("سهل")
اطبع بصمة("سهل", "md5")
اطبع قارن_بصمة(بصمة("أ"), بصمة("أ"))
اطبع قارن_بصمة(بصمة("أ"), بصمة("ب"))
اطبع من_اساس64(الى_اساس64("مرحبا بالعالم"))
اطبع طول(رمز_عشوائي(8))
اطبع طول(معرف_فريد())
اطبع توقيع("مفتاح", "رسالة") == توقيع("مفتاح", "رسالة")
اطبع توقيع("مفتاح1", "رسالة") == توقيع("مفتاح2", "رسالة")
''')
    lines = out.strip().split("\n")
    eq(lines[0], hashlib.sha256("سهل".encode()).hexdigest())
    eq(lines[1], hashlib.md5("سهل".encode()).hexdigest())
    eq(lines[2:5], ["صح", "غلط", "مرحبا بالعالم"])
    eq(lines[5], "16")          # 8 بايت = 16 حرف سداسي
    eq(lines[6], "36")          # UUID
    eq(lines[7:], ["صح", "غلط"])
check("تشفير: بصمة/توقيع/أساس64/رمز/معرف", _crypto_ok)


def _crypto_err():
    assert "مش مدعومة" in run_err('استورد تشفير\nبصمة("أ"، "sha999")')
    assert "أساس64" in run_err('استورد تشفير\nمن_اساس64("!!!مش صالح!!!")')
    assert "من 1 لـ 512" in run_err("استورد تشفير\nرمز_عشوائي(0)")
check("تشفير: خوارزمية/أساس64/طول غلط", _crypto_err)


# ---------- وقت أغنى ----------
def _time_ok():
    out = run('''
استورد وقت
متغير ط = حلل_تاريخ("2026-12-23 10:30:00")
اطبع نسق_طابع(ط, "%Y-%m-%d %H:%M")
متغير ق = تاريخ_من_طابع(ط)
اطبع ق["سنة"]
اطبع ق["شهر"]
اطبع ق["ساعة"]
اطبع فرق_طابعين(اضف_ايام_لطابع(ط، 2)، ط)
اطبع فرق_طابعين(اضف_ثواني(ط، 90)، ط)
اطبع طابع_زمني() > 0
اطبع ساعة() >= 0 و ساعة() <= 23
''')
    lines = out.strip().split("\n")
    eq(lines[:4], ["2026-12-23 10:30", "2026", "12", "10"])
    eq(lines[4], str(2 * 86400))
    eq(lines[5], "90")
    eq(lines[6:], ["صح", "صح"])
check("وقت: تحليل/تنسيق/تفكيك/إضافة/فرق", _time_ok)


def _time_err():
    assert "أحلل التاريخ" in run_err('استورد وقت\nحلل_تاريخ("مش تاريخ")')
    assert "بره النطاق" in run_err("استورد وقت\nتاريخ_من_طابع(99999999999999)")
    assert "مستنية رقم" in run_err('استورد وقت\nنسق_طابع("امبارح")')
check("وقت: تاريخ/طابع/نوع غلط", _time_err)


# ---------- شبكة: مساعدات نقية ----------
def _http_helpers():
    out = run('''
استورد شبكة
متغير ر = حلل_رابط("https://example.com:8080/مسار?a=1&b=سهل#جزء")
اطبع ر["المخطط"]
اطبع ر["المضيف"]
اطبع ر["المنفذ"]
اطبع ر["الاستعلام"]["a"]
اطبع ابن_رابط("https://e.com/بحث", {"q": "سهل", "صفحة": 2})
اطبع فك_رابط(شفر_رابط("أهلا بالعالم"))
اطبع سلسلة_استعلام({"أ": 1})
''')
    lines = out.strip().split("\n")
    eq(lines[:4], ["https", "example.com", "8080", "1"])
    assert lines[4].startswith("https://e.com/بحث?q="), lines[4]
    assert "صفحة=2" in lines[4] or "%D8%B5" in lines[4]
    eq(lines[5], "أهلا بالعالم")
    assert lines[6].endswith("=1")
check("شبكة: تحليل/بناء رابط وترميز واستعلام", _http_helpers)


def _http_helpers_err():
    assert "رابط غلط" in run_err('استورد شبكة\nحلل_رابط("مش رابط")')
    assert "قاموس" in run_err('استورد شبكة\nسلسلة_استعلام("نص")')
    assert "طريقة HTTP" in run_err(
        'استورد شبكة\nطلب_ويب("FLY", "https://example.com")')
    assert "رابط غلط" in run_err('استورد شبكة\nطلب_ويب("GET", "ftp://x")')
check("شبكة: رابط/معاملات/طريقة غلط", _http_helpers_err)


# ---------- شبكة: طلبات حقيقية على خادم محلي ----------
class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/json":
            body = pyjson.dumps({"رسالة": "أهلا", "رقم": 7},
                                ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
        elif self.path == "/missing":
            body = b"not here"
            self.send_response(404)
            self.send_header("Content-Type", "text/plain")
        else:
            body = "نص عادي".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = pyjson.loads(self.rfile.read(length) or b"{}")
        body = pyjson.dumps({"استلمت": data}, ensure_ascii=False).encode()
        self.send_response(201)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _http_live():
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        out = run(f'''
استورد شبكة
متغير ق = اجلب_جيسون("http://127.0.0.1:{port}/json")
اطبع ق["رسالة"]
اطبع ق["رقم"]
متغير ر = طلب_ويب("GET", "http://127.0.0.1:{port}/missing")
اطبع ر["الحالة"]
اطبع ر["ناجح"]
متغير رد = ارسل_جيسون("http://127.0.0.1:{port}/echo", {{"قيمة": 5}})
اطبع رد["استلمت"]["قيمة"]
''')
        eq(out.strip().split("\n"), ["أهلا", "7", "404", "غلط", "5"])
        # حالة HTTP فاشلة في اجلب_جيسون = خطأ عربي واضح
        assert "404" in run_err(
            f'استورد شبكة\nاجلب_جيسون("http://127.0.0.1:{port}/missing")')
    finally:
        server.shutdown()
        server.server_close()
check("شبكة: GET/POST جيسون وحالة 404 على خادم محلي", _http_live)


def _http_conn_err():
    # منفذ مقفول على localhost: فشل اتصال = SahlError مش انهيار
    err = run_err('استورد شبكة\nطلب_ويب("GET", "http://127.0.0.1:1/")')
    assert "مش قادر أوصل" in err, err
check("شبكة: فشل اتصال برسالة عربية", _http_conn_err)


# ---------- وحدة .sahl فوق المكتبات الجديدة ----------
def _sahl_module():
    root = os.path.join(os.path.dirname(__file__), "..")
    out = io.StringIO()
    Interpreter(out=out).run('''
استورد "stdlib/بيانات_وشبكة.sahl"
اطبع نص_لكائن("مش جيسون", "افتراضي")
اطبع هل_بريد_بنمط("a@b.com")
اطبع هل_بريد_بنمط("مش بريد")
متغير ب = بصمة_كلمة_سر("سرية", "ملح1")
اطبع تحقق_كلمة_سر("سرية", "ملح1", ب)
اطبع تحقق_كلمة_سر("غلط", "ملح1", ب)
''', base_dir=os.path.abspath(root))
    eq(out.getvalue().strip().split("\n"),
       ["افتراضي", "صح", "غلط", "صح", "غلط"])
check("stdlib/بيانات_وشبكة.sahl فوق جيسون/تعبيرات/تشفير", _sahl_module)


print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
