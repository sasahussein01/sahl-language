#!/usr/bin/env python3
# اختبارات wave5: عميل ذكاء اصطناعي OpenAI-compatible + مقبس ويب.
# كلها ضد خوادم mock محلية على 127.0.0.1 — مفيش مفاتيح حقيقية
# ومفيش شبكة خارجية. شغلها: python3 tests/test_ai_network.py
import base64
import hashlib
import io
import json as pyjson
import os
import socket
import struct
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang.ai_network import (SECURE_STORE, ai_chat, ai_chat_stream,
                                  normalize_ai_config)
from sahl_lang.codegen import STD_ARITY, transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang.stdlib_registry import (STDLIB_MODULES, canonical_module,
                                       is_stdlib_module, make_modules)

ROOT = os.path.join(os.path.dirname(__file__), "..")
MOCK_KEY = "mock-key-not-real-123"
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


def run_err(src, needle=""):
    try:
        run(src)
    except SahlError as e:
        assert needle in str(e), f"رسالة الخطأ مش فيها «{needle}»: {e}"
        return str(e)
    raise AssertionError(f"كان لازم يرمي SahlError: {src!r}")


# ---------- خادم ذكاء mock ----------
class MockAI(BaseHTTPRequestHandler):
    mode = "ok"
    requests = []

    def log_message(self, *args):
        pass

    def _send(self, status, body, ctype="application/json", extra=None):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        body = pyjson.loads(raw.decode("utf-8")) if raw else {}
        MockAI.requests.append({
            "path": self.path, "body": body,
            "auth": self.headers.get("Authorization"),
        })
        mode = MockAI.mode
        if mode == "flaky" and len(MockAI.requests) == 1:
            return self._send(
                429, pyjson.dumps({"error": {
                    "message": "rate limited", "code": "rate_limit"}}),
                extra={"Retry-After": "0"})
        if mode == "auth":
            # الخادم بيرجع المفتاح في الخطأ — العميل لازم ينضفه
            return self._send(401, pyjson.dumps({"error": {
                "message": f"bad key {MOCK_KEY}", "code": "invalid_key"}}))
        if mode == "bad_json":
            return self._send(200, "مش json خالص")
        if mode == "no_choices":
            return self._send(200, pyjson.dumps({"id": "x"}))
        if body.get("stream"):
            events = [
                ": نبضة\n\n",
                'data: {"id":"chatcmpl-1","model":"mock-1","choices":'
                '[{"delta":{"content":"أهلا "},"finish_reason":null}]}\n\n',
                'data: {"id":"chatcmpl-1","model":"mock-1","choices":'
                '[{"delta":{"content":"بالعالم"},'
                '"finish_reason":"stop"}]}\n\n',
                'data: {"id":"chatcmpl-1","model":"mock-1","choices":[],'
                '"usage":{"prompt_tokens":10,"completion_tokens":5,'
                '"total_tokens":15}}\n\n',
                "data: [DONE]\n\n",
            ]
            return self._send(200, "".join(events),
                              ctype="text/event-stream")
        return self._send(200, pyjson.dumps({
            "id": "chatcmpl-1", "model": body.get("model", "mock-1"),
            "choices": [{"message": {"role": "assistant",
                                     "content": "رد تجريبي من mock"},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 11, "completion_tokens": 7,
                      "total_tokens": 18},
        }, ensure_ascii=False))


ai_server = ThreadingHTTPServer(("127.0.0.1", 0), MockAI)
AI_BASE = f"http://127.0.0.1:{ai_server.server_address[1]}/v1"
threading.Thread(target=ai_server.serve_forever, daemon=True).start()


def reset_ai(mode="ok"):
    MockAI.mode = mode
    MockAI.requests = []
    SECURE_STORE.clear()
    for var in ("SAHL_AI_API_KEY", "SAHL_AI_BASE_URL", "SAHL_AI_MODEL"):
        os.environ.pop(var, None)


def cfg(**extra):
    base = {"رابط_أساسي": AI_BASE, "نموذج": "mock-1",
            "تأخير_ابتدائي": 0}
    base.update(extra)
    return base


# ---------- تسجيل وإعدادات ----------
def _registered():
    assert "ذكاء_اصطناعي" in STDLIB_MODULES
    assert is_stdlib_module("ذكاء_اصطناعي")
    eq(canonical_module("ai"), "ذكاء_اصطناعي")
    mods = make_modules()
    for name in ("اعداد_ذكاء", "محادثة_ذكاء", "محادثة_ذكاء_متدفقة",
                 "هل_ذكاء_جاهز"):
        assert name in mods["ذكاء_اصطناعي"], name
    for name in ("اعداد_ذكاء", "محادثة_ذكاء", "محادثة_ذكاء_متدفقة",
                 "مقبس_ويب", "ابعت_مقبس", "استقبل_مقبس", "اقفل_مقبس",
                 "حالة_مقبس"):
        assert name in STD_ARITY, name
check("تسجيل مكتبة ذكاء_اصطناعي + codegen arity", _registered)


def _config_ok():
    reset_ai()
    os.environ["SAHL_AI_API_KEY"] = MOCK_KEY
    out = normalize_ai_config(cfg())
    eq(out["endpoint"], AI_BASE + "/chat/completions")
    eq(out["model"], "mock-1")
    eq(out["key_present"], True)
    assert MOCK_KEY not in pyjson.dumps(out, ensure_ascii=False), \
        "المفتاح ظهر في قاموس الإعدادات!"
    # إعادة تطبيع الناتج نفسه تعدي
    eq(normalize_ai_config(out)["model"], "mock-1")
    # من غير مفتاح: مش جاهز بس الإعدادات سليمة
    reset_ai()
    eq(normalize_ai_config(cfg())["key_present"], False)
check("إعدادات: تطبيع + مفتاح_موجود من غير كشف المفتاح", _config_ok)


def _config_errors():
    reset_ai()
    for raw, needle in [
            ({"api_key": MOCK_KEY}, "ممنوع تحط مفتاح"),
            ({"مفتاح": MOCK_KEY}, "ممنوع تحط مفتاح"),
            ({"رابط_أساسي": "http://example.com/v1"}, "لازم https"),
            ({"رابط_أساسي": "https://user:pass@example.com/v1"},
             "ماينفعش يكون فيه اسم مستخدم"),
            ({"مزود": "مزود-وهمي"}, "مش مدعوم"),
            ({"حقل_وهمي": 1}, "مش معروف"),
            ({"ترويسات": {"Authorization": "Bearer x"}}, "ممنوع"),
            ({"حرارة": 9}, "من 0 لـ 2"),
            ({"محاولات": 99}, "من 0 لـ 5")]:
        try:
            normalize_ai_config(raw)
        except SahlError as e:
            assert needle in str(e), f"{raw}: {e}"
        else:
            raise AssertionError(f"كان لازم يرفض {raw}")
    # مفيش مفتاح ومفيش نموذج: خطأ قبل أي طلب
    try:
        ai_chat(cfg(), "أهلا")
    except SahlError as e:
        assert "مفيش مفتاح" in str(e), e
    eq(len(MockAI.requests), 0)
    os.environ["SAHL_AI_API_KEY"] = MOCK_KEY
    try:
        ai_chat({"رابط_أساسي": AI_BASE}, "أهلا")
    except SahlError as e:
        assert "ناقص «نموذج»" in str(e), e
check("إعدادات: رفض مفتاح مكتوب/http/مزود وهمي + غياب مفتاح/نموذج",
      _config_errors)


# ---------- محادثة ----------
def _chat_env_key():
    reset_ai()
    os.environ["SAHL_AI_API_KEY"] = MOCK_KEY
    out = run(f'''
استورد ذكاء_اصطناعي
متغير اعداد = اعداد_ذكاء({{"رابط_أساسي": "{AI_BASE}"، "نموذج": "mock-1"، "تأخير_ابتدائي": 0}})
اطبع هل_ذكاء_جاهز(اعداد)
متغير رد = محادثة_ذكاء(اعداد, [{{"دور": "system"، "محتوى": "مساعد"}}، {{"دور": "user"، "محتوى": "أهلا"}}])
اطبع رد["نص"]
اطبع رد["استخدام"]["رموز_كلية"]
اطبع رد["سبب_الانتهاء"]
''')
    eq(out.strip().split("\n"),
       ["صح", "رد تجريبي من mock", "18", "stop"])
    eq(len(MockAI.requests), 1)
    req = MockAI.requests[0]
    eq(req["path"], "/v1/chat/completions")
    eq(req["auth"], "Bearer " + MOCK_KEY)
    eq(req["body"]["model"], "mock-1")
    eq(req["body"]["messages"][1], {"role": "user", "content": "أهلا"})
check("محادثة: مفتاح من بيئة + رد + استخدام رموز (mock)", _chat_env_key)


def _chat_secure_key():
    reset_ai()
    out = run(f'''
استورد ذكاء_اصطناعي
احفظ_آمن("my_ai_key", "{MOCK_KEY}")
متغير اعداد = اعداد_ذكاء({{"رابط_أساسي": "{AI_BASE}"، "نموذج": "mock-1"، "مفتاح_آمن": "my_ai_key"}})
اطبع اعداد["مفتاح_موجود"]
متغير رد = محادثة_ذكاء(اعداد, "سؤال واحد")
اطبع رد["نص"]
امسح_آمن("my_ai_key")
اطبع هل_ذكاء_جاهز(اعداد)
''')
    eq(out.strip().split("\n"), ["صح", "رد تجريبي من mock", "غلط"])
    eq(MockAI.requests[0]["auth"], "Bearer " + MOCK_KEY)
check("محادثة: مفتاح من التخزين الآمن + مسحه بيوقف الجاهزية",
      _chat_secure_key)


def _chat_no_key_local():
    reset_ai()
    result = ai_chat(cfg(**{"بدون_مفتاح": True}), "أهلا")
    eq(result["text"], "رد تجريبي من mock")
    eq(MockAI.requests[0]["auth"], None)
check("محادثة: خادم محلي بدون_مفتاح صراحة", _chat_no_key_local)


def _chat_retry():
    reset_ai("flaky")
    os.environ["SAHL_AI_API_KEY"] = MOCK_KEY
    result = ai_chat(cfg(**{"محاولات": 2}), "أهلا")
    eq(result["text"], "رد تجريبي من mock")
    eq(len(MockAI.requests), 2)  # 429 وبعدين نجاح
check("محادثة: إعادة محاولة بعد 429 مع Retry-After", _chat_retry)


def _chat_errors():
    reset_ai("auth")
    os.environ["SAHL_AI_API_KEY"] = MOCK_KEY
    try:
        ai_chat(cfg(**{"محاولات": 3}), "أهلا")
    except SahlError as e:
        msg = str(e)
        assert "401" in msg and "invalid_key" in msg, msg
        assert MOCK_KEY not in msg, "المفتاح اتسرب في رسالة الخطأ!"
    else:
        raise AssertionError("كان لازم يرمي 401")
    eq(len(MockAI.requests), 1)  # 401 مش بتتعاد
    for mode, needle in [("bad_json", "مش JSON"),
                         ("no_choices", "مفيهوش choices")]:
        reset_ai(mode)
        os.environ["SAHL_AI_API_KEY"] = MOCK_KEY
        try:
            ai_chat(cfg(), "أهلا")
        except SahlError as e:
            assert needle in str(e), e
        else:
            raise AssertionError(f"كان لازم يرمي في وضع {mode}")
    # رسائل غلط
    reset_ai()
    os.environ["SAHL_AI_API_KEY"] = MOCK_KEY
    for messages, needle in [([], "قائمة رسائل"),
                             ([{"دور": "وهمي", "محتوى": "x"}], "دور"),
                             ([{"دور": "user", "محتوى": 5}], "لازم يكون نص")]:
        try:
            ai_chat(cfg(), messages)
        except SahlError as e:
            assert needle in str(e), e
        else:
            raise AssertionError(f"كان لازم يرفض {messages}")
check("محادثة: أخطاء 401 منضفة من المفتاح/JSON/choices/رسائل",
      _chat_errors)


def _stream():
    reset_ai()
    os.environ["SAHL_AI_API_KEY"] = MOCK_KEY
    out = run(f'''
استورد ذكاء_اصطناعي
متغير أجزاء = []
متغير اعداد = اعداد_ذكاء({{"رابط_أساسي": "{AI_BASE}"، "نموذج": "mock-1"}})
متغير رد = محادثة_ذكاء_متدفقة(اعداد, "اكتب", دالة(جزء) {{ ضيف(أجزاء, جزء) }})
اطبع طول(أجزاء)
اطبع أجزاء[0]
اطبع رد["نص"]
اطبع رد["استخدام"]["رموز_كلية"]
اطبع رد["سبب_الانتهاء"]
''')
    eq(out.strip().split("\n"), ["2", "أهلا ", "أهلا بالعالم", "15", "stop"])
    eq(MockAI.requests[0]["body"]["stream"], True)
    eq(MockAI.requests[0]["body"]["stream_options"],
       {"include_usage": True})
    # من غير دالة جزء: الأجزاء في الناتج
    reset_ai()
    os.environ["SAHL_AI_API_KEY"] = MOCK_KEY
    result = ai_chat_stream(cfg(), "اكتب")
    eq(result["chunks"], ["أهلا ", "بالعالم"])
check("تدفق SSE: أجزاء بدالة رد + نص كامل + استخدام رموز", _stream)


# ---------- خادم مقبس ويب mock ----------
class MockWS:
    def __init__(self, reject=False):
        self.reject = reject
        self.pongs = []
        self.received = []
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(1)
        self.port = self.sock.getsockname()[1]
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _send_frame(self, conn, opcode, payload, fin=True):
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        header = bytes([(0x80 if fin else 0) | opcode])
        if len(payload) < 126:
            header += bytes([len(payload)])
        elif len(payload) <= 0xFFFF:
            header += b"\x7e" + struct.pack("!H", len(payload))
        else:
            header += b"\x7f" + struct.pack("!Q", len(payload))
        conn.sendall(header + payload)

    def _read_exact(self, conn, buf, n):
        while len(buf) < n:
            chunk = conn.recv(4096)
            if not chunk:
                raise ConnectionError("closed")
            buf += chunk
        return buf[:n], buf[n:]

    def _serve(self):
        conn, _ = self.sock.accept()
        conn.settimeout(10)
        try:
            raw = b""
            while b"\r\n\r\n" not in raw:
                raw += conn.recv(4096)
            head, _, buf = raw.partition(b"\r\n\r\n")
            if self.reject:
                conn.sendall(b"HTTP/1.1 403 Forbidden\r\n"
                             b"Content-Length: 0\r\n\r\n")
                return
            key = ""
            for row in head.split(b"\r\n"):
                if row.lower().startswith(b"sec-websocket-key:"):
                    key = row.split(b":", 1)[1].strip().decode()
            accept = base64.b64encode(hashlib.sha1(
                (key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11")
                .encode()).digest()).decode()
            conn.sendall((
                "HTTP/1.1 101 Switching Protocols\r\n"
                "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Accept: {accept}\r\n\r\n").encode())
            # رسالة مجزأة + ping (العميل لازم يرد pong)
            self._send_frame(conn, 0x1, "أهلا ", fin=False)
            self._send_frame(conn, 0x0, "بالمقبس", fin=True)
            self._send_frame(conn, 0x9, "ping-data")
            while True:
                head2, buf = self._read_exact(conn, buf, 2)
                opcode = head2[0] & 0x0F
                masked = bool(head2[1] & 0x80)
                length = head2[1] & 0x7F
                if length == 126:
                    ext, buf = self._read_exact(conn, buf, 2)
                    length = struct.unpack("!H", ext)[0]
                elif length == 127:
                    ext, buf = self._read_exact(conn, buf, 8)
                    length = struct.unpack("!Q", ext)[0]
                mask = b""
                if masked:
                    mask, buf = self._read_exact(conn, buf, 4)
                payload, buf = self._read_exact(conn, buf, length)
                if masked:
                    payload = bytes(b ^ mask[i % 4]
                                    for i, b in enumerate(payload))
                if opcode == 0xA:
                    self.pongs.append(payload.decode())
                elif opcode == 0x1:
                    text = payload.decode("utf-8")
                    self.received.append(text)
                    self._send_frame(conn, 0x1, "صدى: " + text)
                elif opcode == 0x8:
                    self._send_frame(conn, 0x8, b"")
                    return
        except (ConnectionError, OSError):
            pass
        finally:
            conn.close()
            self.sock.close()


def _websocket_ok():
    server = MockWS()
    out = run(f'''
متغير وصلت = []
متغير مقبس = مقبس_ويب("ws://127.0.0.1:{server.port}/socket", دالة(رسالة) {{ ضيف(وصلت, رسالة) }})
اطبع حالة_مقبس(مقبس)["الحالة"]
اطبع استقبل_مقبس(مقبس, 5)
ابعت_مقبس(مقبس, "سلام")
اطبع استقبل_مقبس(مقبس, 5)
اطبع طول(وصلت)
اقفل_مقبس(مقبس)
اطبع حالة_مقبس(مقبس)["الحالة"]
''')
    eq(out.strip().split("\n"),
       ["open", "أهلا بالمقبس", "صدى: سلام", "2", "closed"])
    eq(server.received, ["سلام"])
    deadline = time.time() + 3
    while not server.pongs and time.time() < deadline:
        time.sleep(0.05)
    eq(server.pongs, ["ping-data"])  # ping اترد عليه pong
check("مقبس ويب: مصافحة/تجزئة/صدى/دالة رد/ping-pong/إغلاق",
      _websocket_ok)


def _websocket_errors():
    server = MockWS(reject=True)
    run_err(f'مقبس_ويب("ws://127.0.0.1:{server.port}/")', "رفض")
    run_err('مقبس_ويب("http://example.com")', "ws://")
    run_err('مقبس_ويب("ws://user:pass@example.com")', "كلمة سر")
    run_err('ابعت_مقبس("مش مقبس", "x")', "مستنية مقبس")
    run_err('مقبس_ويب("ws://127.0.0.1:1/", {"خيار_وهمي": 1})',
            "مش معروف")
check("مقبس ويب: رفض خادم/رابط غلط/خيار وهمي", _websocket_errors)


# ---------- codegen + Java ----------
def _codegen():
    java, _name, permissions = transpile(f'''
استورد ذكاء_اصطناعي
تطبيق "تجربة" {{
    متغير اعداد = اعداد_ذكاء({{"نموذج": "mock-1"}})
    متغير مقبس = مقبس_ويب("wss://example.com/socket")
    زر "اسأل" {{
        متغير رد = محادثة_ذكاء(اعداد, "أهلا")
        متغير رد2 = محادثة_ذكاء_متدفقة(اعداد, "أهلا", دالة(جزء) {{ اطبع جزء }})
        ابعت_مقبس(مقبس, "سلام")
        اطبع حالة_مقبس(مقبس)
        اقفل_مقبس(مقبس)
    }}
}}
''')
    for needle in ("SahlAI.aiConfig", "SahlAI.aiChat",
                   "SahlAI.aiChatStream", "SahlAI.websocket",
                   "SahlAI.websocketSend", "SahlAI.websocketClose",
                   "import com.sahl.runtime.SahlAI;"):
        assert needle in java, needle
    assert "android.permission.INTERNET" in permissions
    try:
        transpile('تطبيق "x" { متغير ر = محادثة_ذكاء() }')
    except SahlError as e:
        assert "بتاخد" in str(e), e
    else:
        raise AssertionError("كان لازم يرفض عدد قيم غلط")
check("codegen: SahlAI في Java + صلاحية انترنت تلقائية + arity",
      _codegen)


def _java_compiles():
    javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
    android_jar = os.path.join(
        ROOT, ".toolchain", "android-sdk", "platforms",
        "android-34", "android.jar")
    if not (os.path.exists(javac) and os.path.exists(android_jar)):
        print("    (تخطي: مفيش toolchain محلي)")
        return
    import glob
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run(
            [javac, "-encoding", "UTF-8", "-cp", android_jar,
             "-d", tmp] + sorted(glob.glob(os.path.join(
                 ROOT, "runtime", "com", "sahl", "runtime", "*.java"))),
            capture_output=True, text=True, timeout=300)
        assert result.returncode == 0, result.stderr[:2000]
        assert os.path.exists(os.path.join(
            tmp, "com", "sahl", "runtime", "SahlAI.class"))
check("Java runtime بيترجم كله مع SahlAI", _java_compiles)


# ---------- نور ----------
def _noor_wiring():
    reset_ai()
    base = os.path.join(ROOT, "examples", "ai-chat")
    brain = open(os.path.join(base, "src/services/brain.sahl"),
                 encoding="utf-8").read()
    settings = open(os.path.join(base, "src/screens/settings.sahl"),
                    encoding="utf-8").read()
    state = open(os.path.join(base, "src/state.sahl"),
                 encoding="utf-8").read()
    assert "استورد ذكاء_اصطناعي" in brain
    assert "محادثة_ذكاء(اعداد_ذكاء_نور()" in brain
    assert "رد محلي احتياطي" in brain
    assert 'احفظ_آمن("noor_ai_api_key"' in settings
    assert 'امسح_آمن("noor_ai_api_key"' in settings
    assert "حقل_سري(" in settings  # المفتاح مقنّع أثناء الكتابة
    assert 'نموذج_مزود_الذكاء = اقرا("noor_ai_model", "")' in state
    for text in (brain, settings, state):
        assert MOCK_KEY not in text
        assert "sk-" not in text, "شكل مفتاح حقيقي في كود نور!"
    # فحص المشروع + اختبار العقل: الافتراضي محلي تجريبي
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("SAHL_AI_")}
    result = subprocess.run(
        [sys.executable, os.path.join(ROOT, "sahlc.py"), "check", base],
        capture_output=True, text=True, timeout=120, env=env)
    assert result.returncode == 0, result.stdout + result.stderr
    result = subprocess.run(
        [sys.executable, os.path.join(ROOT, "sahlc.py"), "run",
         os.path.join(base, "tests", "test_brain.sahl")],
        capture_output=True, text=True, timeout=120, env=env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "غلط" in result.stdout, result.stdout
    assert "محلي تجريبي" in result.stdout, result.stdout
check("نور: إعدادات مفتاح آمن + افتراضي محلي تجريبي + check/run",
      _noor_wiring)


def _docs_honesty():
    docs = open(os.path.join(ROOT, "docs", "ai-network.md"),
                encoding="utf-8").read()
    assert "gRPC: مش مدعوم" in docs
    assert "مايتكتبش في الكود" in docs
    assert "محلي تجريبي" in docs
check("توثيق: أمان المفتاح + gRPC مش مدعوم بصراحة", _docs_honesty)

reset_ai()
ai_server.shutdown()
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
