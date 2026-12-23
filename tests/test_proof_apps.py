#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# اختبارات أمثلة إثبات موجة 4: بنك وموسيقى وخرائط (شجرة كاملة سهل بس)
# + خادم MCP تجريبي. شغلها: python3 tests/test_proof_apps.py
# لكل تطبيق: شجرة كاملة، sahl.json هادي، doctor + check ناجحين،
# اختبار دخان بالمفسر من غير «فشل»، APK موجود في dist وفيه dex،
# من غير Java/Kotlin يدوي ومن غير إيموجي. وللـMCP: طلبات JSON-RPC
# حقيقية على stdio (initialize/tools/list/tools/call + أمان المسارات).
import json
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
passed = failed = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  ناجح: {name}")
    else:
        failed += 1
        print(f"  فشل: {name}" + (f" — {detail}" if detail else ""))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def walk(base, suffix=None):
    out = []
    for dirpath, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in ("build", ".git", "__pycache__")]
        for name in sorted(files):
            if suffix is None or name.endswith(suffix):
                out.append(os.path.join(dirpath, name))
    return sorted(out)


def run_cli(*args):
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "sahlc.py"), *args],
        capture_output=True, text=True, timeout=120, cwd=ROOT)
    return proc.returncode, proc.stdout + proc.stderr


EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\U0001F000-\U0001F2FF]")
REQUIRED_TREE = [
    "sahl.json", "README.md", "AGENTS.md", "src/main.sahl", "src/state.sahl",
    "src/screens", "src/components", "src/services", "src/models",
    "src/themes", "assets/images", "assets/icons", "assets/fonts",
    "assets/lottie", "tests/smoke.sahl", "docs", "config", "design",
    "build",
]

APPS = {
    "bank": {
        "name": "بنك سهل", "package": "com.mostafa.bank",
        "apk": "SahlBank.apk",
        "tokens": ["احفظ_آمن", "اقرا_آمن", "امسح_آمن", "بصمة_حيوية",
                   "حالة_البصمة", "نفذ_تحويل", "قارن_بصمة", "calm-light"],
        "honest": ["مش بنك حقيقي", "الرمز السري"],
        "smoke": ["ناجح: تخزين آمن", "ناجح: منع التحويل فوق الرصيد",
                  "ناجح: البصمة مش متاحة في المفسر"],
    },
    "music": {
        "name": "موسيقى سهل", "package": "com.mostafa.music",
        "apk": "SahlMusic.apk",
        "tokens": ["شغل_صوت", "اوقف_صوت", "تفاعلي", "منطقة_تفاعلية",
                   "كل_المقاطع", "المقطع_التالي", "calm-light"],
        "honest": ["إيقاف كامل", "بث تجريبي"],
        "smoke": ["ناجح: 6 مقاطع", "ناجح: لف المؤشر لورا",
                  "ناجح: الإيقاف"],
    },
    "maps-app": {
        "name": "خرائط سهل", "package": "com.mostafa.mapsapp",
        "apk": "SahlMaps.apk",
        "tokens": ["خريطة(عرض_المركز_الحالي", "موقعي(دالة(موقع)",
                   "مركز_خريطة(", "اتجاهات(", "افتح_خرائط(",
                   "احفظ_مكان_حالي", "مسافة_تقريبية", "calm-light"],
        "honest": ["GPS الحقيقي بيشتغل في الـAPK", "خط مستقيم"],
        "smoke": ["ناجح: 5 أماكن جاهزة", "ناجح: مسافة تقريبية معقولة",
                  "ناجح: حفظ مكان"],
    },
}

for slug, spec in APPS.items():
    print(f"تطبيق {slug} ({spec['name']}):")
    app = os.path.join(ROOT, "examples", slug)
    missing = [p for p in REQUIRED_TREE
               if not os.path.exists(os.path.join(app, p))]
    check("شجرة كاملة", not missing, ", ".join(missing))

    manifest = json.loads(read(os.path.join(app, "sahl.json")))
    check("sahl.json الاسم والحزمة والسمة الهادية",
          manifest.get("name") == spec["name"]
          and manifest.get("package") == spec["package"]
          and manifest.get("theme") == "calm-light",
          repr({k: manifest.get(k) for k in ("name", "package", "theme")}))

    sahl_files = walk(app, ".sahl")
    check("ملفات سهل لا تقل عن 12", len(sahl_files) >= 12, str(len(sahl_files)))
    src_text = "\n".join(read(p) for p in sahl_files)
    check("4 صفحات معلنة", src_text.count('صفحة "') == 4,
          str(src_text.count('صفحة "')))
    check("كتلة تطبيق واحدة في main.sahl",
          [os.path.relpath(p, app) for p in sahl_files
           if re.search(r'^تطبيق\s+"', read(p), re.M)] == ["src/main.sahl"])
    for token in spec["tokens"]:
        check(f"بيستخدم: {token}", token in src_text)
    all_text = src_text + read(os.path.join(app, "README.md"))
    for token in spec["honest"]:
        check(f"حد صريح مكتوب: {token}", token in all_text)

    hand_written = [os.path.relpath(p, app) for p in walk(app)
                    if p.endswith((".java", ".kt"))]
    check("مفيش Java/Kotlin يدوي (سهل بس)", not hand_written,
          ", ".join(hand_written))
    emoji = [os.path.relpath(p, app) for p in walk(app)
             if os.path.splitext(p)[1] in (".sahl", ".md", ".json")
             and EMOJI_RE.search(read(p))]
    check("من غير إيموجي", not emoji, ", ".join(emoji))

    code, out = run_cli("doctor", os.path.join("examples", slug))
    check("doctor ناجح", code == 0 and "سليم" in out, out.strip()[-200:])
    code, out = run_cli("check", os.path.join("examples", slug))
    check("check ناجح", code == 0 and "سليم" in out, out.strip()[-200:])
    code, out = run_cli("run", os.path.join("examples", slug, "tests",
                                            "smoke.sahl"))
    check("اختبار دخان بالمفسر من غير فشل",
          code == 0 and "فشل:" not in out, out.strip()[-300:])
    for token in spec["smoke"]:
        check(f"دخان: {token}", token in out)

    apk = os.path.join(ROOT, "dist", spec["apk"])
    if os.path.isfile(apk):
        with zipfile.ZipFile(apk) as z:
            names = z.namelist()
        check(f"APK في dist وفيه dex ({os.path.getsize(apk) // 1024}KB)",
              "classes.dex" in names and "AndroidManifest.xml" in names,
              ", ".join(names[:5]))
    else:
        check(f"APK في dist: {spec['apk']}", False, "مش موجود — ابنيه بـ sahlc all")

# ---------------- خادم MCP ----------------
print("خادم MCP التجريبي:")
MCP = os.path.join(ROOT, "examples", "mcp-server")
for rel in ["server.py", "main.sahl", "README.md", "requests.jsonl"]:
    check(f"موجود: {rel}", os.path.isfile(os.path.join(MCP, rel)))
check("توثيق MCP فيه الأدوات والتوصيل",
      all(t in read(os.path.join(MCP, "README.md"))
          for t in ["calculator", "list_files", "read_file", "mcpServers",
                    "SAHL_MCP_ROOT"]))

code, out = run_cli("run", os.path.join("examples", "mcp-server", "main.sahl"))
check("برنامج سهل المرافق بيشتغل وبيبني طلب JSON-RPC",
      code == 0 and "calculator" in out and '"tools/call"' in out,
      out.strip()[-200:])

requests = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize",
     "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                "clientInfo": {"name": "test", "version": "1.0"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "ping"},
    {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
    {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
     "params": {"name": "calculator",
                "arguments": {"expression": "12 * (3 + 4)"}}},
    {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
     "params": {"name": "calculator",
                "arguments": {"expression": "__import__('os').system('x')"}}},
    {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
     "params": {"name": "list_files", "arguments": {"path": "."}}},
    {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
     "params": {"name": "read_file", "arguments": {"path": "main.sahl"}}},
    {"jsonrpc": "2.0", "id": 8, "method": "tools/call",
     "params": {"name": "read_file",
                "arguments": {"path": "../bank/sahl.json"}}},
    {"jsonrpc": "2.0", "id": 9, "method": "tools/call",
     "params": {"name": "nope", "arguments": {}}},
    {"jsonrpc": "2.0", "id": 10, "method": "unknown/method"},
]
proc = subprocess.run(
    [sys.executable, os.path.join(MCP, "server.py")],
    input="\n".join(json.dumps(r) for r in requests) + "\n",
    capture_output=True, text=True, timeout=60, cwd=MCP)
responses = {}
for line in proc.stdout.splitlines():
    if line.strip():
        msg = json.loads(line)
        responses[msg.get("id")] = msg
check("الخادم رد على كل الطلبات (الإشعار من غير رد)",
      proc.returncode == 0 and sorted(responses) == list(range(1, 11)),
      f"ids={sorted(responses)} stderr={proc.stderr.strip()[-200:]}")


def result_text(req_id):
    return responses[req_id]["result"]["content"][0]["text"]


init = responses.get(1, {}).get("result", {})
check("initialize: بروتوكول وقدرات أدوات واسم خادم",
      init.get("protocolVersion") == "2024-11-05"
      and "tools" in init.get("capabilities", {})
      and init.get("serverInfo", {}).get("name") == "sahl-mcp-example",
      repr(init))
tools = responses.get(3, {}).get("result", {}).get("tools", [])
check("tools/list: calculator وlist_files وread_file بمخططات",
      [t["name"] for t in tools] == ["calculator", "list_files", "read_file"]
      and all("inputSchema" in t for t in tools), repr(tools)[:200])
check("calculator: 12 * (3 + 4) = 84",
      result_text(4).endswith("= 84")
      and responses[4]["result"]["isError"] is False, result_text(4))
check("calculator: حقن كود بيترفض isError",
      responses[5]["result"]["isError"] is True, result_text(5))
check("list_files: شايف server.py وmain.sahl",
      "server.py" in result_text(6) and "main.sahl" in result_text(6),
      result_text(6)[:200])
check("read_file: بيقرا main.sahl",
      "أدوات_الخادم" in result_text(7), result_text(7)[:120])
check("read_file: الخروج بره الجذر بـ../ بيترفض",
      responses[8]["result"]["isError"] is True, result_text(8))
check("أداة مش معروفة: خطأ JSON-RPC",
      responses.get(9, {}).get("error", {}).get("code") == -32602,
      repr(responses.get(9)))
check("طريقة مش معروفة: خطأ -32601",
      responses.get(10, {}).get("error", {}).get("code") == -32601,
      repr(responses.get(10)))

print(f"\nالنتيجة: {passed} ناجح، {failed} فشل")
sys.exit(1 if failed else 0)
