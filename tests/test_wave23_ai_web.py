"""اختبارات موجة 23 — ذكاء/بروتوكول أدوات/ويب: حلقة نداء أدوات،
تضمين/نماذج ضد mock محلي، دمج أجزاء أدوات متدفقة، خادم MCP حي
(أدوات/موارد/مطالبات/حصر جذر)، ويب رمزي + codegen + Java."""
import io
import json as pyjson
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from sahl_lang.ai_network import (SECURE_STORE, ai_chat_stream,
                                  ai_chat_tools, ai_embed, ai_models,
                                  cosine_similarity, estimate_tokens,
                                  make_ai_tool, merge_tool_call_deltas,
                                  normalize_ai_config, trim_messages)
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang.mcp_server import McpServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCK_KEY = "mock-key-not-real-23"


class MockAI(BaseHTTPRequestHandler):
    requests = []

    def log_message(self, *args):
        pass

    def _send(self, status, body, ctype="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        MockAI.requests.append({"path": self.path, "method": "GET",
                                "auth": self.headers.get(
                                    "Authorization")})
        if self.path.endswith("/models"):
            return self._send(200, pyjson.dumps({"data": [
                {"id": "mock-chat", "owned_by": "mock"},
                {"id": "mock-embed", "owned_by": "mock"}]}))
        return self._send(404, pyjson.dumps(
            {"error": {"message": "not found"}}))

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = pyjson.loads(self.rfile.read(length).decode("utf-8"))
        MockAI.requests.append({"path": self.path, "body": body,
                                "auth": self.headers.get(
                                    "Authorization")})
        if self.path.endswith("/embeddings"):
            texts = body["input"]
            return self._send(200, pyjson.dumps({
                "model": body["model"],
                "data": [{"index": i,
                          "embedding": [float(len(t)), 1.0, 0.5]}
                         for i, t in enumerate(texts)],
                "usage": {"prompt_tokens": 3, "total_tokens": 3}}))
        messages = body.get("messages") or []
        if body.get("stream"):
            events = [
                'data: {"id":"c1","model":"mock","choices":[{"delta":'
                '{"tool_calls":[{"index":0,"id":"call_1","type":'
                '"function","function":{"name":"get_wea",'
                '"arguments":"{\\"المد"}}]},"finish_reason":null}]}\n\n',
                'data: {"id":"c1","model":"mock","choices":[{"delta":'
                '{"tool_calls":[{"index":0,"function":{"name":"ther",'
                '"arguments":"ينة\\": \\"القاهرة\\"}"}}]},'
                '"finish_reason":"tool_calls"}]}\n\n',
                "data: [DONE]\n\n",
            ]
            return self._send(200, "".join(events),
                              ctype="text/event-stream")
        has_tool_result = any(m.get("role") == "tool"
                              for m in messages)
        if body.get("tools") and not has_tool_result:
            model = body.get("model", "")
            if model == "mock-unknown-tool":
                call = {"id": "call_9", "type": "function",
                        "function": {"name": "nope", "arguments": "{}"}}
            elif model == "mock-bad-args":
                call = {"id": "call_8", "type": "function",
                        "function": {"name": "get_weather",
                                     "arguments": "مش json"}}
            elif model == "mock-loop":
                call = {"id": "call_7", "type": "function",
                        "function": {"name": "get_weather",
                                     "arguments": pyjson.dumps(
                                         {"المدينة": "القاهرة"},
                                         ensure_ascii=False)}}
            else:
                call = {"id": "call_1", "type": "function",
                        "function": {"name": "get_weather",
                                     "arguments": pyjson.dumps(
                                         {"المدينة": "القاهرة"},
                                         ensure_ascii=False)}}
            return self._send(200, pyjson.dumps({
                "id": "c1", "model": model,
                "choices": [{"message": {"role": "assistant",
                                         "content": None,
                                         "tool_calls": [call]},
                             "finish_reason": "tool_calls"}],
                "usage": {"prompt_tokens": 5,
                          "completion_tokens": 2,
                          "total_tokens": 7}}, ensure_ascii=False))
        if body.get("model") == "mock-loop":
            call = {"id": "call_7", "type": "function",
                    "function": {"name": "get_weather",
                                 "arguments": pyjson.dumps(
                                     {"المدينة": "القاهرة"},
                                     ensure_ascii=False)}}
            return self._send(200, pyjson.dumps({
                "id": "c2", "model": "mock-loop",
                "choices": [{"message": {"role": "assistant",
                                         "content": "",
                                         "tool_calls": [call]},
                             "finish_reason": "tool_calls"}]},
                ensure_ascii=False))
        tool_text = next((m["content"] for m in messages
                          if m.get("role") == "tool"), "")
        return self._send(200, pyjson.dumps({
            "id": "c2", "model": body.get("model"),
            "choices": [{"message": {"role": "assistant",
                                     "content": "النتيجة: "
                                     + tool_text},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 9, "completion_tokens": 4,
                      "total_tokens": 13}}, ensure_ascii=False))


def run_sahl(source):
    out = io.StringIO()
    Interpreter(out=out).run(source)
    return out.getvalue()


class AiToolsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), MockAI)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        SECURE_STORE["sahl_ai_api_key"] = MOCK_KEY

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        SECURE_STORE.pop("sahl_ai_api_key", None)

    def cfg(self, model="mock-chat", **extra):
        base = {"رابط_أساسي": f"http://127.0.0.1:{self.port}/v1",
                "نموذج": model, "محاولات": 0, "تأخير_ابتدائي": 0}
        base.update(extra)
        return base

    def weather_tool(self):
        return make_ai_tool(
            "get_weather", "طقس مدينة",
            {"المدينة": {"نوع": "نص", "مطلوب": True,
                         "وصف": "اسم المدينة"}},
            lambda args: "مشمس في " + args["المدينة"])

    def test_tool_spec_validation(self):
        tool = self.weather_tool()
        self.assertEqual(tool["parameters"]["required"], ["المدينة"])
        self.assertEqual(
            tool["parameters"]["properties"]["المدينة"]["type"],
            "string")
        with self.assertRaises(SahlError):
            make_ai_tool("طقس", "وصف")
        with self.assertRaises(SahlError):
            make_ai_tool("ok_name", "")
        with self.assertRaises(SahlError):
            make_ai_tool("ok_name", "وصف", {"x": "نوع_غلط"})

    def test_tool_loop_end_to_end(self):
        MockAI.requests = []
        result = ai_chat_tools(
            self.cfg(), "طقس القاهرة؟", [self.weather_tool()])
        self.assertIn("مشمس في القاهرة", result["text"])
        self.assertEqual(result["جولات"], 2)
        self.assertTrue(result["سجل_أدوات"][0]["ناجحة"])
        sent = MockAI.requests[0]["body"]
        self.assertEqual(sent["tools"][0]["function"]["name"],
                         "get_weather")
        self.assertEqual(MockAI.requests[0]["auth"],
                         "Bearer " + MOCK_KEY)
        second = MockAI.requests[1]["body"]["messages"]
        self.assertEqual(second[-1]["role"], "tool")
        self.assertEqual(second[-1]["tool_call_id"], "call_1")
        self.assertNotIn(MOCK_KEY, pyjson.dumps(result,
                                                ensure_ascii=False))

    def test_unknown_tool_and_bad_args_return_to_model(self):
        for model in ("mock-unknown-tool", "mock-bad-args"):
            result = ai_chat_tools(
                self.cfg(model), "سؤال", [self.weather_tool()])
            self.assertFalse(result["سجل_أدوات"][0]["ناجحة"], model)
            self.assertIn("خطأ", result["text"], model)

    def test_tool_error_and_round_limit(self):
        boom = make_ai_tool("get_weather", "طقس",
                            {"المدينة": "نص"},
                            lambda args: (_ for _ in ()).throw(
                                ValueError("المحطة واقعة")))
        result = ai_chat_tools(self.cfg(), "طقس؟", [boom])
        self.assertIn("المحطة واقعة", result["text"])
        limited = ai_chat_tools(self.cfg("mock-loop"), "طقس؟",
                                [self.weather_tool()], max_rounds=2)
        self.assertEqual(limited["finish_reason"], "tool_round_limit")
        self.assertEqual(len(limited["سجل_أدوات"]), 2)
        with self.assertRaises(SahlError):
            ai_chat_tools(self.cfg(), "طقس؟",
                          [make_ai_tool("get_weather", "طقس")])

    def test_stream_tool_deltas_merged(self):
        result = ai_chat_stream(self.cfg(), "طقس؟")
        calls = result["tool_calls"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["function"]["name"], "get_weather")
        self.assertEqual(
            pyjson.loads(calls[0]["function"]["arguments"]),
            {"المدينة": "القاهرة"})
        acc = merge_tool_call_deltas([], [
            {"index": 1, "function": {"name": "b", "arguments": "{"}},
            {"index": 0, "id": "x", "function": {"name": "a"}}])
        self.assertEqual([c["function"]["name"] for c in acc],
                         ["a", "b"])

    def test_embed_and_models(self):
        result = ai_embed(self.cfg("mock-chat",
                                   نموذج_تضمين="mock-embed"),
                          ["أهلا", "سلام عليكم"])
        self.assertEqual(result["أبعاد"], 3)
        self.assertEqual(len(result["متجهات"]), 2)
        self.assertEqual(result["نموذج"], "mock-embed")
        models = ai_models(self.cfg())
        self.assertEqual([m["id"] for m in models],
                         ["mock-chat", "mock-embed"])
        with self.assertRaises(SahlError):
            ai_embed(self.cfg(), [])
        cfg = normalize_ai_config(self.cfg(نموذج_تضمين="mock-embed"))
        self.assertEqual(cfg["embedding_model"], "mock-embed")
        self.assertNotIn(MOCK_KEY, pyjson.dumps(cfg))

    def test_tokens_trim_cosine(self):
        self.assertGreater(estimate_tokens("أهلا بالعالم"), 0)
        msgs = [{"دور": "system", "محتوى": "انت مساعد"},
                {"دور": "user", "محتوى": "كلام " * 200},
                {"دور": "assistant", "محتوى": "رد " * 200},
                {"دور": "user", "محتوى": "آخر سؤال"}]
        trimmed = trim_messages(msgs, 40)
        self.assertEqual(trimmed[0]["دور"], "system")
        self.assertEqual(trimmed[-1]["محتوى"], "آخر سؤال")
        self.assertAlmostEqual(cosine_similarity([1, 0], [1, 0]), 1.0)
        self.assertAlmostEqual(cosine_similarity([1, 0], [0, 1]), 0.0)
        with self.assertRaises(SahlError):
            cosine_similarity([1, 0], [1])
        with self.assertRaises(SahlError):
            cosine_similarity([0, 0], [1, 1])

    def test_sahl_level_tool_loop(self):
        out = run_sahl(f'''
استورد ذكاء_اصطناعي
احفظ_آمن("sahl_ai_api_key", "{MOCK_KEY}")
متغير اعداد = اعداد_ذكاء({{"رابط_أساسي": "http://127.0.0.1:{self.port}/v1", "نموذج": "mock-chat", "محاولات": 0}})
متغير أداة = أداة_ذكاء("get_weather", "طقس مدينة", {{"المدينة": {{"نوع": "نص", "مطلوب": صح}}}}, دالة(مدخلات) {{ رجع "مشمس في " + مدخلات["المدينة"] }})
متغير رد = محادثة_ذكاء_بأدوات(اعداد, "طقس القاهرة؟", [أداة])
اطبع رد["نص"]
اطبع رد["سجل_أدوات"][0]["ناجحة"]
اطبع طول(نماذج_ذكاء(اعداد))
''')
        self.assertIn("مشمس في القاهرة", out)
        self.assertIn("صح", out)
        self.assertIn("2", out)


class McpServerTest(unittest.TestCase):
    def setUp(self):
        self.server = McpServer(root=os.path.join(
            ROOT, "examples", "wave22-showcase"))

    def call(self, method, params=None, req_id=1):
        return self.server.handle(
            {"jsonrpc": "2.0", "id": req_id, "method": method,
             "params": params or {}})

    def test_initialize_negotiation(self):
        resp = self.call("initialize",
                         {"protocolVersion": "2024-11-05"})
        self.assertEqual(resp["result"]["protocolVersion"],
                         "2024-11-05")
        self.assertIn("tools", resp["result"]["capabilities"])
        resp = self.call("initialize",
                         {"protocolVersion": "1999-01-01"})
        self.assertEqual(resp["result"]["protocolVersion"],
                         "2025-06-18")
        self.assertIsNone(self.server.handle(
            {"jsonrpc": "2.0",
             "method": "notifications/initialized"}))

    def test_tools_read_only_and_sandboxed(self):
        tools = self.call("tools/list")["result"]["tools"]
        names = [t["name"] for t in tools]
        self.assertIn("sahl_check", names)
        self.assertTrue(all(t["annotations"]["readOnlyHint"]
                            for t in tools))
        resp = self.call("tools/call", {
            "name": "sahl_check", "arguments": {"path": "."}})
        self.assertFalse(resp["result"]["isError"])
        self.assertTrue(resp["result"]["structuredContent"]["ok"])
        escape = self.call("tools/call", {
            "name": "sahl_read_file",
            "arguments": {"path": "../../AGENTS.md"}})
        self.assertTrue(escape["result"]["isError"])
        unknown = self.call("tools/call", {"name": "sahl_build",
                                           "arguments": {}})
        self.assertEqual(unknown["error"]["code"], -32602)

    def test_resources_and_prompts(self):
        resources = self.call("resources/list")["result"]["resources"]
        self.assertTrue(any(r["uri"].endswith("browser.md")
                            for r in resources))
        read = self.call("resources/read",
                         {"uri": "sahl://docs/browser.md"})
        self.assertIn("متصفح", read["result"]["contents"][0]["text"])
        bad = self.call("resources/read",
                        {"uri": "sahl://docs/../AGENTS.md"})
        self.assertIn("error", bad)
        prompts = self.call("prompts/list")["result"]["prompts"]
        self.assertEqual(len(prompts), 3)
        got = self.call("prompts/get", {
            "name": "sahl_new_project",
            "arguments": {"idea": "تطبيق مصروفات"}})
        self.assertIn("تطبيق مصروفات",
                      got["result"]["messages"][0]["content"]["text"])

    def test_cli_stdio_roundtrip(self):
        requests = "\n".join(pyjson.dumps(r) for r in [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-03-26"}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "sahl_language_info",
                        "arguments": {}}},
            {"jsonrpc": "2.0", "id": 3, "method": "طريقة/غلط"},
        ]) + "\n"
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sahlc.py"), "mcp",
             "--root", os.path.join(ROOT, "examples",
                                    "wave22-showcase")],
            input=requests, capture_output=True, text=True,
            timeout=60)
        lines = [pyjson.loads(line)
                 for line in proc.stdout.splitlines() if line.strip()]
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0]["result"]["protocolVersion"],
                         "2025-03-26")
        self.assertFalse(lines[1]["result"]["isError"])
        self.assertEqual(lines[2]["error"]["code"], -32601)


class WebWave23Test(unittest.TestCase):
    def test_interpreter_symbolic_web(self):
        out = run_sahl('''
متغير م = متصفح("https://example.com/news")
اطبع حالة_اذونات_ويب(م)["كاميرا"]
اطبع اذونات_ويب(م, "كاميرا", صح)
اطبع اذونات_ويب(م, "كاميرا")
اطبع انسخ_رابط_متصفح(م)
اطبع شارك_رابط_متصفح(م)
اطبع وضع_قراءة(م)
اطبع وضع_قراءة(م, غلط)
اطبع نفذ_جافاسكربت(م, "document.title")
اطبع نص_الصفحة(م)
اطبع اطبع_صفحة(م)
''')
        lines = out.splitlines()
        self.assertEqual(lines[0], "غلط")   # الرفض افتراضي
        self.assertEqual(lines[1], "صح")
        self.assertEqual(lines[2], "صح")
        self.assertIn("https://example.com/news", lines[3])
        self.assertEqual(lines[7], "غلط")   # مفيش نتيجة JS مزيفة

    def test_semantic_literal_checks(self):
        with self.assertRaises(SahlError):
            run_sahl('متغير أ = أداة_ذكاء("طقس", "وصف")\n')
        with self.assertRaises(SahlError):
            run_sahl('''
متغير م = متصفح("https://example.com")
اذونات_ويب(م, "بصمة", صح)
''')

    def test_codegen_and_permissions(self):
        java, _name, perms = transpile('''
تطبيق "x" {
    صفحة "رئيسية" {
        متغير م = متصفح("https://example.com")
        اذونات_ويب(م, "كاميرا", صح)
        اذونات_ويب(م, "موقع", غلط)
        عند_تقدم_صفحة(م, دالة(نسبة، رابط) { اطبع نسبة })
        عند_خطأ_صفحة(م, دالة(رابط، وصف) { اطبع وصف })
        عند_تنزيل(م, دالة(رابط، نوع، حجم) { اطبع رابط })
        نفذ_جافاسكربت(م, "document.title", دالة(ن) { اطبع ن })
        نص_الصفحة(م, دالة(نص) { اطبع نص })
        وضع_قراءة(م)
        متغير أداة = أداة_ذكاء("get_weather", "طقس",
            {"المدينة": "نص"}, دالة(مدخلات) { رجع "مشمس" })
        اطبع تقدير_رموز("أهلا")
        اطبع تشابه_متجهات([1, 0], [0, 1])
    }
}
''')
        for needle in ("SahlWeb.webPermissions", "SahlWeb.onProgress",
                       "SahlWeb.onError", "SahlWeb.onDownload",
                       "SahlWeb.evalJs", "SahlWeb.pageText",
                       "SahlWeb.readerMode", "SahlAI.aiTool",
                       "SahlAI.estimateTokens",
                       "SahlAI.cosineSimilarity"):
            self.assertIn(needle, java)
        self.assertIn("android.permission.CAMERA", perms)
        self.assertNotIn("android.permission.ACCESS_FINE_LOCATION",
                         perms)
        self.assertIn("android.permission.INTERNET", perms)

    def test_java_runtime_compiles(self):
        javac = os.path.join(ROOT, ".toolchain", "jdk", "bin",
                             "javac")
        android_jar = os.path.join(
            ROOT, ".toolchain", "android-sdk", "platforms",
            "android-34", "android.jar")
        if not (os.path.exists(javac)
                and os.path.exists(android_jar)):
            self.skipTest("مفيش toolchain محلي")
        import glob
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android_jar,
                 "-d", tmp] + sorted(glob.glob(os.path.join(
                     ROOT, "runtime", "com", "sahl", "runtime",
                     "*.java"))),
                capture_output=True, text=True, timeout=300)
            self.assertEqual(result.returncode, 0,
                             result.stderr[:2000])


if __name__ == "__main__":
    unittest.main(verbosity=1)
