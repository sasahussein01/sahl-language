#!/usr/bin/env python3
# اختبارات موجة 1.1 أندرويد متقدم: VpnService، عمل محفوظ بعد موت
# العملية، فوترة Play (كتالوج/حالة)، ونداء ثنائي SBRPC بترميز
# protobuf-lite (مش gRPC). ترميز/طابور/حالة/حلقة HTTP محلية حقيقية
# + مترجم + مفسر + تجميع Java + بناء APK وفحص مانيفست.
# شغلها: python3 tests/test_wave11_android.py
import base64
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import wave11_android as W
from sahl_lang.android_plus import app_children_xml, collect_components
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang.lexer import tokenize
from sahl_lang.parser import Parser
from sahl_lang.project import build_apk, find_toolchain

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


SCHEMA = {"الاسم": [1, "نص"], "العمر": [2, "متعرج"],
          "نشط": [3, "منطقي"], "نقاط": [4, "عدد", "مكرر"],
          "نسبة": [5, "عشري64"], "خام": [6, "بايتات"]}


# ---------- protobuf-lite ----------
def t_proto_known_wire_bytes():
    # أسلاك protobuf معروفة: حقل1 varint=300، حقل2 نص "hi"
    eq(W.proto_encode({"أ": [1, "عدد"]}, {"أ": 300}),
       bytes([0x08, 0xAC, 0x02]))
    eq(W.proto_encode({"ب": [2, "نص"]}, {"ب": "hi"}),
       bytes([0x12, 0x02]) + b"hi")
    # zigzag: -1 -> 1، 1 -> 2، -2 -> 3
    eq(W.proto_encode({"ج": [1, "متعرج"]}, {"ج": -1}),
       bytes([0x08, 0x01]))
    eq(W.proto_encode({"ج": [1, "متعرج"]}, {"ج": -2}),
       bytes([0x08, 0x03]))


def t_proto_roundtrip_all_types():
    values = {"الاسم": "مصطفى", "العمر": -30, "نشط": True,
              "نقاط": [1, 300, 70000], "نسبة": 0.5,
              "خام": base64.b64encode(b"\x00\xff\x10").decode()}
    decoded = W.proto_decode(SCHEMA, W.proto_encode(SCHEMA, values))
    eq(decoded, values)


def t_proto_defaults_omitted_and_filled():
    encoded = W.proto_encode(SCHEMA, {"الاسم": "", "العمر": 0,
                                      "نشط": False, "نقاط": []})
    eq(encoded, b"")  # proto3: الافتراضيات مابتتكتبش
    decoded = W.proto_decode(SCHEMA, b"")
    eq(decoded, {"الاسم": "", "العمر": 0, "نشط": False,
                 "نقاط": [], "نسبة": 0, "خام": ""})


def t_proto_fixed_and_float():
    schema = {"أ": [1, "ثابت32"], "ب": [2, "ثابت64"],
              "ج": [3, "عشري32"], "د": [4, "رقم_صحيح"]}
    values = {"أ": 4000000000, "ب": 1 << 60, "ج": 1.5, "د": -5}
    eq(W.proto_decode(schema, W.proto_encode(schema, values)), values)


def t_proto_repeated_string_and_unpacked():
    schema = {"وسوم": [1, "نص", "مكرر"], "أرقام": [2, "عدد", "مكرر"]}
    values = {"وسوم": ["أ", "ب"], "أرقام": [1, 2, 3]}
    eq(W.proto_decode(schema, W.proto_encode(schema, values)), values)
    # فك غير packed (مرسل قديم): حقل2 varint ثلاث مرات
    raw = bytes([0x10, 1, 0x10, 2, 0x10, 3])
    eq(W.proto_decode(schema, raw)["أرقام"], [1, 2, 3])


def t_proto_unknown_fields_preserved():
    raw = W.proto_encode({"أ": [1, "عدد"]}, {"أ": 7}) \
        + W.proto_encode({"ز": [99, "نص"]}, {"ز": "جديد"})
    decoded = W.proto_decode({"أ": [1, "عدد"]}, raw)
    eq(decoded["أ"], 7)
    eq(len(decoded["_مجهول"]), 1)
    eq(decoded["_مجهول"][0]["حقل"], 99)


def t_proto_schema_errors():
    raises(lambda: W.normalize_schema({"أ": [19000, "عدد"]}), "محجوزة")
    raises(lambda: W.normalize_schema(
        {"أ": [1, "عدد"], "ب": [1, "نص"]}), "مرتين")
    raises(lambda: W.normalize_schema({"أ": [1, "سحري"]}), "مش معروف")
    raises(lambda: W.normalize_schema({}), "مش فاضي")
    raises(lambda: W.proto_encode(SCHEMA, {"مش_موجود": 1}),
           "مش في مخطط")
    raises(lambda: W.proto_encode({"أ": [1, "عدد"]}, {"أ": -1}),
           "من 0")


def t_proto_decode_errors():
    raises(lambda: W.proto_decode(SCHEMA, b"\x0a\x05ab"), "مقطوع")
    raises(lambda: W.proto_decode({"أ": [1, "نص"]},
                                  bytes([0x08, 0x01])), "نوع سلكه")
    raises(lambda: W.proto_decode(SCHEMA, "مش-base64!!"), "base64")


# ---------- نداء ثنائي SBRPC ----------
REQ = {"أ": [1, "متعرج"], "ب": [2, "متعرج"]}
RESP = {"ناتج": [1, "متعرج"]}


def _handlers():
    return {"حاسبة/اجمع": (REQ, RESP,
                           lambda v, meta: {"ناتج": v["أ"] + v["ب"]})}


def t_rpc_envelope_and_handler():
    body = W.rpc_encode_request(
        "حاسبة/اجمع", W.proto_encode(REQ, {"أ": 20, "ب": 22}),
        {"نسخة": "1"}, request_id=9)
    code, raw = W.handle_binary_rpc(body, _handlers())
    eq(code, 200)
    decoded = W.rpc_decode_response(raw)
    eq(decoded["status"], 0)
    eq(decoded["id"], 9)
    eq(W.proto_decode(RESP, decoded["payload"]), {"ناتج": 42})


def t_rpc_unknown_method_and_bad_body():
    body = W.rpc_encode_request("مجهول/حاجة", b"", request_id=3)
    code, raw = W.handle_binary_rpc(body, _handlers())
    eq(code, 404)
    assert "مش معروفة" in W.rpc_decode_response(raw)["error"]
    code, raw = W.handle_binary_rpc(b"\xff\xff", _handlers())
    eq(code, 400)


def t_rpc_handler_error_is_status_not_crash():
    handlers = {"خدمة/افشل": (REQ, RESP,
                              lambda v, m: (_ for _ in ()).throw(
                                  ValueError("بووم")))}
    body = W.rpc_encode_request("خدمة/افشل",
                                W.proto_encode(REQ, {"أ": 1, "ب": 2}))
    code, raw = W.handle_binary_rpc(body, handlers)
    eq(code, 200)
    decoded = W.rpc_decode_response(raw)
    eq(decoded["status"], 1)
    assert "بووم" in decoded["error"]


def t_rpc_url_and_method_guards():
    raises(lambda: W.check_rpc_url("http://example.com/rpc"),
           "http المكشوف")
    eq(W.check_rpc_url("http://127.0.0.1:8080/rpc"),
       "http://127.0.0.1:8080/rpc")
    eq(W.check_rpc_url("https://api.example.com/rpc"),
       "https://api.example.com/rpc")
    raises(lambda: W.check_rpc_method("مش طريقة!"), "اسم طريقة")


class _RpcServer(HTTPServer):
    daemon_threads = True


def _serve(handlers, extra=None):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            if extra:
                extra(self, body)
            code, raw = W.handle_binary_rpc(body, handlers)
            self.send_response(code)
            self.send_header("Content-Type", W.RPC_CONTENT_TYPE)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
    server = _RpcServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/rpc"


def t_rpc_loopback_http_real():
    seen = {}
    server, url = _serve(_handlers(), extra=lambda h, b: seen.update(
        ctype=h.headers.get("Content-Type")))
    try:
        result = W.binary_rpc_call(url, "حاسبة/اجمع", REQ,
                                   {"أ": 19, "ب": 23}, RESP)
        eq(result, {"ناتج": 42})
        eq(seen["ctype"], W.RPC_CONTENT_TYPE)
    finally:
        server.shutdown()


def t_rpc_server_error_raises_arabic():
    server, url = _serve(_handlers())
    try:
        raises(lambda: W.binary_rpc_call(
            url, "مجهول/حاجة", REQ, {"أ": 1, "ب": 2}, RESP),
            "مش معروفة")
    finally:
        server.shutdown()


# ---------- عمل محفوظ ----------
def _queue(td):
    return W.PersistedWorkQueue(os.path.join(td, "queue.json"))


def t_work_persists_across_process_death():
    with tempfile.TemporaryDirectory() as td:
        q = _queue(td)
        q.enqueue("مزامنة", "حفظ", {"مفتاح": "x", "قيمة": 1},
                  now=1000)
        # عملية جديدة على نفس الملف = بعد موت العملية
        q2 = _queue(td)
        jobs = q2.list_jobs("pending")
        eq(len(jobs), 1)
        eq(jobs[0]["name"], "مزامنة")
        results = q2.execute_due(now=1000)
        eq(results[0]["ok"], True)
        q3 = _queue(td)
        eq(q3.get("مزامنة")["state"], "done")
        eq(q3.kv(), {"x": 1})


def t_work_unique_replace_and_cancel():
    with tempfile.TemporaryDirectory() as td:
        q = _queue(td)
        q.enqueue("تذكير", "اشعار", {"عنوان": "أول"}, now=100)
        q.enqueue("تذكير", "اشعار", {"عنوان": "تاني"}, now=101)
        pending = q.list_jobs("pending")
        eq(len(pending), 1)
        eq(pending[0]["payload"]["عنوان"], "تاني")
        eq(q.cancel("تذكير"), True)
        eq(q.execute_due(now=200), [])
        eq(q.get("تذكير")["state"], "canceled")


def t_work_delay_and_due():
    with tempfile.TemporaryDirectory() as td:
        q = _queue(td)
        q.enqueue("بعدين", "اشعار", {"عنوان": "سلام"},
                  {"تأخير_ثواني": 3600}, now=1000)
        eq(q.execute_due(now=2000), [])
        eq(q.next_run_at(), 4600)
        results = q.execute_due(now=4600)
        eq(results[0]["ok"], True)


def t_work_retry_backoff_then_dead():
    with tempfile.TemporaryDirectory() as td:
        q = _queue(td)
        q.enqueue("بيفشل", "اشعار", {"عنوان": "س"},
                  {"محاولات": 2, "انتظار_إعادة": 60}, now=0)

        def boom(job):
            raise RuntimeError("شبكة واقعة")
        first = q.execute_due(handlers={"notify": boom}, now=0)
        eq(first[0]["state"], "pending")
        eq(q.get("بيفشل")["run_at"], 60)
        second = q.execute_due(handlers={"notify": boom}, now=60)
        eq(second[0]["state"], "dead")
        assert "شبكة واقعة" in q.get("بيفشل")["last_error"]


def t_work_stale_running_reclaimed():
    with tempfile.TemporaryDirectory() as td:
        q = W.PersistedWorkQueue(os.path.join(td, "q.json"),
                                 lease_seconds=60)
        q.enqueue("اتقتل", "حفظ", {"مفتاح": "y", "قيمة": 2}, now=0)
        # محاكاة موت العملية وهو شغال: حالة running قديمة في الملف
        data = json.load(open(q.path, encoding="utf-8"))
        data["jobs"][0]["state"] = "running"
        data["jobs"][0]["claimed_at"] = 0
        json.dump(data, open(q.path, "w", encoding="utf-8"))
        eq(q.execute_due(now=30), [])  # الإيجار لسه مخلصش
        results = q.execute_due(now=61)
        eq(results[0]["ok"], True)


def t_work_validation():
    with tempfile.TemporaryDirectory() as td:
        q = _queue(td)
        raises(lambda: q.enqueue("س", "فعل_سحري", {}), "مش معروف")
        raises(lambda: q.enqueue("س", "اشعار", {}), "عنوان")
        raises(lambda: q.enqueue(
            "س", "طلب_ويب", {"رابط": "http://example.com"}),
            "http المكشوف")
        raises(lambda: q.enqueue(
            "س", "حفظ", {"مفتاح": "x", "قيمة": lambda: 1}),
            "قابلة للحفظ")
        raises(lambda: q.enqueue(
            "س", "اشعار", {"عنوان": "س" * 70000}), "أكبر من")
        raises(lambda: q.enqueue(
            "س", "اشعار", {"عنوان": "س"}, {"محاولات": 99}),
            "من 1 لـ 10")


def t_work_corrupt_file_quarantined():
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "queue.json")
        open(path, "w").write("{مش جيسون")
        q = W.PersistedWorkQueue(path)
        q.enqueue("جديد", "اشعار", {"عنوان": "سلام"}, now=0)
        eq(len(q.list_jobs("pending")), 1)
        assert q.quarantined and os.path.exists(q.quarantined)


def t_work_http_and_rpc_actions_loopback():
    received = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            if self.path == "/rpc":
                code, raw = W.handle_binary_rpc(body, _handlers())
                self.send_response(code)
                self.send_header("Content-Type", W.RPC_CONTENT_TYPE)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            else:
                received["body"] = json.loads(body)
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"{}")
    server = _RpcServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with tempfile.TemporaryDirectory() as td:
            q = _queue(td)
            q.enqueue("رفع", "طلب_ويب",
                      {"رابط": base + "/hook", "جسم": {"قيمة": 5}},
                      now=0)
            q.enqueue("نداء", "نداء_ثنائي",
                      {"رابط": base + "/rpc", "طريقة": "حاسبة/اجمع",
                       "مخطط_طلب": REQ, "طلب": {"أ": 1, "ب": 2},
                       "مخطط_رد": RESP}, now=0)
            results = q.execute_due(now=0)
            eq([r["ok"] for r in results], [True, True])
            eq(received["body"], {"قيمة": 5})
            eq(q.get("نداء")["result"], {"ناتج": 3})
    finally:
        server.shutdown()


# ---------- فوترة ----------
CATALOG = [{"معرف": "pro_monthly", "نوع": "اشتراك", "عنوان": "برو شهري"},
           {"معرف": "coins_100", "نوع": "منتج", "عنوان": "100 عملة"}]


def t_billing_catalog_validation():
    catalog = W.normalize_billing_catalog(CATALOG)
    eq(catalog["pro_monthly"]["type"], "subs")
    eq(catalog["coins_100"]["type"], "inapp")
    raises(lambda: W.normalize_billing_catalog(
        [{"معرف": "Pro Monthly!", "عنوان": "س"}]), "مش سليم")
    raises(lambda: W.normalize_billing_catalog(
        CATALOG + [CATALOG[0]]), "مكرر")
    raises(lambda: W.normalize_billing_catalog(
        [{"معرف": "x", "نوع": "سحري", "عنوان": "س"}]), "مش معروف")
    raises(lambda: W.normalize_billing_catalog([]), "مش فاضية")


def t_billing_state_machine_lifecycle():
    state = W.BillingState()
    state.define_catalog(CATALOG)
    eq(state.status("coins_100")["state"], "none")
    state.apply_event({"product_id": "coins_100", "state": "pending"})
    eq(state.status("coins_100")["entitled"], False)
    state.apply_event({"product_id": "coins_100", "state": "purchased",
                       "token": "secret-token-123"})
    status = state.status("coins_100")
    eq(status["entitled"], True)
    eq(status["needs_acknowledge"], True)
    assert "secret-token" not in json.dumps(status)  # الرمز مايتسربش
    assert status["بصمة_رمز"]
    state.apply_event({"product_id": "coins_100", "state": "consumed"})
    eq(state.status("coins_100")["entitled"], False)
    # بعد الاستهلاك يقدر يشتري تاني
    state.apply_event({"product_id": "coins_100", "state": "purchased",
                       "acknowledged": True})
    eq(state.status("coins_100")["entitled"], True)
    eq(state.status("coins_100")["needs_acknowledge"], False)


def t_billing_invalid_transitions():
    state = W.BillingState()
    state.define_catalog(CATALOG)
    raises(lambda: state.apply_event(
        {"product_id": "coins_100", "state": "consumed"}),
        "غير مشروع")
    raises(lambda: state.apply_event(
        {"product_id": "مش_موجود", "state": "purchased"}),
        "مش في الكتالوج")
    state.apply_event({"product_id": "pro_monthly",
                       "state": "purchased"})
    raises(lambda: state.apply_event(
        {"product_id": "pro_monthly", "state": "pending"}),
        "غير مشروع")
    state.apply_event({"product_id": "pro_monthly",
                       "state": "refunded"})
    eq(state.status("pro_monthly")["entitled"], False)


# ---------- VPN ----------
def t_vpn_defaults_loopback_honest():
    cfg = W.normalize_vpn_config()
    eq(cfg["routes"], ["10.77.0.1/32"])
    eq(cfg["self_only"], True)
    eq(cfg["server"], None)
    eq(cfg["mode"], "local-loopback-sinkhole")
    status = W.vpn_status_public("شغال", cfg, packets=3)
    eq(status["internet_tunnel"], False)
    eq(status["server"], None)
    assert "مفيش خادم" in status["ملحوظة"]


def t_vpn_blackhole_guard():
    raises(lambda: W.normalize_vpn_config(
        {"مسارات": ["0.0.0.0/0"]}), "بيحجب إنترنت")
    cfg = W.normalize_vpn_config(
        {"مسارات": ["0.0.0.0/0"], "سماح_حجب_كامل": True})
    eq(cfg["allow_blackhole"], True)


def t_vpn_config_validation():
    raises(lambda: W.normalize_vpn_config({"mtu": 100}), "MTU")
    raises(lambda: W.normalize_vpn_config({"عنوان": "مش/عنوان"}),
           "CIDR")
    raises(lambda: W.normalize_vpn_config({"مسارات": ["غلط"]}), "CIDR")
    raises(lambda: W.normalize_vpn_config({"dns": ["مش-ip"]}), "DNS")
    raises(lambda: W.normalize_vpn_config(
        {"تطبيقات_مسموحة": ["مش حزمة"]}), "اسم حزمة")
    raises(lambda: W.normalize_vpn_config(
        {"تطبيقات_مسموحة": ["com.example.app"],
         "تطبيقات_مستثناة": ["com.other.app"]}), "الاتنين")
    cfg = W.normalize_vpn_config(
        {"جلسة": "فلتري", "مسارات": ["10.0.0.0/8"],
         "dns": ["1.1.1.1"]})
    eq(cfg["session"], "فلتري")
    eq(cfg["dns"], ["1.1.1.1"])


# ---------- مسح/مانيفست/مترجم/مفسر ----------
APP_SRC = """تطبيق "تجربة" {
    متغير ح = حالة_في_بي_ان()
    عمل_محفوظ("مزامنة", "اشعار", {"عنوان": "تم", "نص": "خلص"})
    عرف_منتجات_متجر([{"معرف": "pro_monthly", "نوع": "اشتراك",
                       "عنوان": "برو"}])
    اشتر_منتج("pro_monthly")
    متغير مرمز = رمز_رسالة_ثنائية({"أ": [1, "عدد"]}, {"أ": 5})
}
"""


def t_manifest_components_conditional():
    comp = collect_components({}, Parser(tokenize(APP_SRC)).parse())
    eq(comp["wave11"]["groups"],
       ["billing", "rpc", "vpn", "work"])
    xml = app_children_xml(comp)
    for needle in ("SahlVpnService", "BIND_VPN_SERVICE",
                   "android.net.VpnService", "SahlWorkJobService",
                   "BIND_JOB_SERVICE", "BootReceiver",
                   "BOOT_COMPLETED"):
        assert needle in xml, needle
    for perm in ("com.android.vending.BILLING",
                 "android.permission.RECEIVE_BOOT_COMPLETED",
                 "android.permission.INTERNET"):
        assert perm in comp["permissions"], perm
    # XML سليم البنية
    ET.fromstring('<root xmlns:android='
                  '"http://schemas.android.com/apk/res/android">'
                  + xml + "</root>")
    # تطبيق عادي: مفيش مكونات VPN/عمل خالص
    plain = collect_components(
        {}, Parser(tokenize('تطبيق "س" { اطبع(1) }')).parse())
    eq(plain["wave11"]["groups"], [])
    eq(app_children_xml(plain), "")


def t_manifest_from_config_only():
    comp = collect_components(
        {"في_بي_ان": {"جلسة": "فلتري"}, "فوترة": CATALOG},
        Parser(tokenize('تطبيق "س" { اطبع(1) }')).parse())
    eq(comp["wave11"]["groups"], ["billing", "vpn"])
    assert 'android:label="فلتري"' in app_children_xml(comp)
    raises(lambda: collect_components(
        {"في_بي_ان": {"مسارات": ["0.0.0.0/0"]}},
        Parser(tokenize('تطبيق "س" { اطبع(1) }')).parse()),
        "بيحجب إنترنت")


def t_codegen_calls_and_permissions():
    java, _name, perms = transpile(APP_SRC)
    for needle in ("SahlWave11Android.vpnStatus()",
                   "SahlWave11Android.enqueueWork(",
                   "SahlWave11Android.defineProducts(",
                   "SahlWave11Android.billingPurchase(",
                   "SahlWave11Android.protoEncode(",
                   "SahlWave11Android.init(this)",
                   "SahlWave11Android.handleActivityResult("):
        assert needle in java, needle
    assert "com.android.vending.BILLING" in perms
    assert "android.permission.RECEIVE_BOOT_COMPLETED" in perms
    raises(lambda: transpile(
        'تطبيق "س" { حالة_في_بي_ان(1) }'), "قيمة")


def t_interpreter_end_to_end():
    with tempfile.TemporaryDirectory() as td:
        os.environ["SAHL_WAVE11_QUEUE"] = os.path.join(td, "q.json")
        try:
            out = io.StringIO()
            Interpreter(out=out).run("""
متغير مخطط = {"الاسم": [1, "نص"], "العمر": [2, "متعرج"]}
متغير مرمز = رمز_رسالة_ثنائية(مخطط, {"الاسم": "مصطفى", "العمر": -3})
اطبع(فك_رسالة_ثنائية(مخطط, مرمز)["العمر"])
اطبع(حالة_في_بي_ان()["state"])
اطبع(شغل_في_بي_ان()["internet_tunnel"])
عرف_منتجات_متجر([{"معرف": "pro_monthly", "نوع": "اشتراك",
                   "عنوان": "برو"}])
اطبع(اشتر_منتج("pro_monthly")["reason"])
اطبع(حالة_شراء("pro_monthly")["state"])
اطبع(حالة_فوترة()["library_present"])
عمل_محفوظ("تذكير", "حفظ", {"مفتاح": "x", "قيمة": 42})
اطبع(طول(اعمال_محفوظة()))
اطبع(نفذ_اعمال_مستحقة()[0]["ok"])
اطبع(حالة_عمل_محفوظ("تذكير")["state"])
""")
            lines = out.getvalue().strip().splitlines()
            eq(lines, ["-3", "غير_متاح_في_المفسر", "غلط",
                       "needs_play_store", "none", "غلط", "1",
                       "صح", "done"])
        finally:
            os.environ.pop("SAHL_WAVE11_QUEUE", None)


def t_interpreter_rpc_loopback():
    server, url = _serve(_handlers())
    try:
        out = io.StringIO()
        Interpreter(out=out).run(f"""
متغير رد = نداء_ثنائي("{url}", "حاسبة/اجمع",
    {{"أ": [1, "متعرج"], "ب": [2, "متعرج"]}}, {{"أ": 20, "ب": 22}},
    {{"ناتج": [1, "متعرج"]}})
اطبع(رد["ناتج"])
""")
        eq(out.getvalue().strip(), "42")
    finally:
        server.shutdown()


# ---------- Java runtime ----------
def t_java_source_matches_runtime_and_hooks():
    runtime = open(os.path.join(
        ROOT, "runtime", "com", "sahl", "runtime",
        "SahlWave11Android.java"), encoding="utf-8").read()
    eq(W.runtime_java_source(), runtime)
    for needle in ("extends VpnService", "VpnService.prepare",
                   "builder.establish()", "onRevoke",
                   "extends JobService", "setPersisted(true)",
                   "BootReceiver", "com.android.billingclient.api",
                   "launchBillingFlow", "queryProductDetailsAsync",
                   "acknowledgePurchase", "consumeAsync",
                   "application/x-sahl-binary-rpc", "مش gRPC",
                   "مفيش خادم"):
        assert needle in runtime, needle


def t_java_compiles_against_android_jar():
    javac, _kt, sdk = find_toolchain()
    android_jar = os.path.join(sdk, "platforms", "android-34",
                               "android.jar")
    if not (os.path.exists(javac) and os.path.exists(android_jar)):
        print("    (تخطي: مفيش toolchain)")
        return
    with tempfile.TemporaryDirectory() as td:
        # SahlRT stub صغير: تجميع ملفنا لوحده من غير باقي الـruntime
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
        source = os.path.join(stub_dir, "SahlWave11Android.java")
        W.write_runtime_java(source)
        result = subprocess.run(
            [javac, "-encoding", "UTF-8", "-cp", android_jar,
             "-d", os.path.join(td, "classes"),
             os.path.join(stub_dir, "SahlRT.java"), source],
            capture_output=True, text=True)
        assert result.returncode == 0, result.stderr[:2000]
        for cls in ("SahlWave11Android$SahlVpnService.class",
                    "SahlWave11Android$SahlWorkJobService.class",
                    "SahlWave11Android$BootReceiver.class"):
            assert os.path.exists(os.path.join(
                td, "classes", "com", "sahl", "runtime", cls)), cls


def t_build_apk_manifest_wave11():
    javac, _kt, sdk = find_toolchain()
    android_jar = os.path.join(sdk, "platforms", "android-34",
                               "android.jar")
    if not (os.path.exists(javac) and os.path.exists(android_jar)):
        print("    (تخطي: مفيش toolchain)")
        return
    with tempfile.TemporaryDirectory() as td:
        project = os.path.join(td, "wave11app")
        os.makedirs(os.path.join(project, "src"))
        with open(os.path.join(project, "sahl.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({"name": "موجة11", "package": "com.mostafa.w11",
                       "entry": "src/main.sahl", "version": "1.0.0",
                       "theme": "calm-light",
                       "في_بي_ان": {"جلسة": "فلتري"},
                       "فوترة": CATALOG}, fh, ensure_ascii=False)
        with open(os.path.join(project, "src", "main.sahl"), "w",
                  encoding="utf-8") as fh:
            fh.write(APP_SRC.replace('تطبيق "تجربة"', 'تطبيق "موجة11"'))
        apk = os.path.join(td, "wave11.apk")
        out_apk, size, _name = build_apk(project, apk)
        assert size > 50000, size
        aapt2 = os.path.join(sdk, "build-tools", "34.0.0", "aapt2")
        dump = subprocess.run(
            [aapt2, "dump", "xmltree", out_apk, "--file",
             "AndroidManifest.xml"], capture_output=True, text=True)
        eq(dump.returncode, 0)
        for needle in ("SahlVpnService", "BIND_VPN_SERVICE",
                       "android.net.VpnService", "SahlWorkJobService",
                       "BootReceiver", "BOOT_COMPLETED",
                       "com.android.vending.BILLING",
                       "RECEIVE_BOOT_COMPLETED"):
            assert needle in dump.stdout, needle


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("t_") and callable(fn):
            check(name, fn)
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
