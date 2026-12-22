#!/usr/bin/env python3
# اختبارات أدوات 1.0: REPL + LSP + VSCode + كاش تزايدي
# شغلها: python3 tests/test_tools_v10.py
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = os.path.join(os.path.dirname(__file__), "..")
from sahl_lang import tools as T
from sahl_lang.cache import BuildCache, format_plan, hash_file, target_sources
from sahl_lang.cli import main as cli_main
from sahl_lang.lsp import SahlLanguageServer, read_message, serve, write_message
from sahl_lang.repl import SahlRepl, is_complete, run_repl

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


# ---------- REPL ----------
def _repl_basic():
    r = SahlRepl()
    eq(r.feed("متغير س = 5"), "")
    eq(r.feed("س * 2"), "10\n")                 # صدى تعبير + بيئة ثابتة
    eq(r.feed("اطبع س + 1"), "6\n")
    eq(r.feed("استورد جيسون"), "")
    assert "حلل_جيسون" in r.user_names()
    assert ":help" in r.feed(":help") and "خروج" in r.feed(":مساعدة")
    eq(r.done, False)
    r.feed(":exit")
    eq(r.done, True)
check("REPL: بيئة ثابتة وصدى و:help و:exit", _repl_basic)


def _repl_multiline():
    r = SahlRepl()
    eq(r.feed("دالة ضعف(ن) {"), "")
    eq(r.prompt, "...> ")
    eq(r.feed("    رجع ن * 2"), "")
    eq(r.feed("}"), "")
    eq(r.feed("ضعف(21)"), "42\n")
    eq(r.feed('متغير ق = [1,'), "")            # قوس قائمة مفتوح
    eq(r.feed("2]"), "")
    eq(r.feed("ق"), "[1، 2]\n")
    assert is_complete("لو صح { اطبع 1 }")
    assert not is_complete('اطبع "نص مفتوح')
    assert is_complete('اطبع "قوس { جوه نص"')  # القوس جوه نص مش كتلة
check("REPL: إدخال متعدد الأسطر (دالة/قائمة/نص)", _repl_multiline)


def _repl_error_and_clear():
    r = SahlRepl()
    out = r.feed("متغير = غلط")
    assert out.startswith("خطأ") and "سطر 1" in out, out
    out = r.feed("اطبع مش_معرف_خالص")
    assert out.startswith("خطأ"), out
    r.feed("متغير س = 9")                       # الجلسة عايشة بعد الخطأ
    eq(r.feed("س"), "9\n")
    assert "س = 9" in r.feed(":vars")
    r.feed(":clear")
    assert r.feed("س").startswith("خطأ")        # اتصفرت البيئة
check("REPL: خطأ مايقتلش الجلسة و:vars و:clear", _repl_error_and_clear)


def _repl_cli_pipe():
    out = io.StringIO()
    eq(run_repl(stdin=io.StringIO("متغير س = 3\nس + 4\n:exit\n"),
                stdout=out), 0)
    assert "7" in out.getvalue(), out.getvalue()
check("REPL: تشغيل بأنبوب stdin/stdout", _repl_cli_pipe)


# ---------- أدوات المحرر (tools) ----------
def _diagnose():
    eq([d for d in T.diagnose_source("متغير س = 5\nاطبع س\n")
        if d["severity"] == "error"], [])
    diags = T.diagnose_source("متغير = 3\n")
    assert diags and diags[0]["severity"] == "error" and diags[0]["line"] == 1
    diags = T.diagnose_source("استورد مكتبة_وهمية\n")
    assert any(d["code"] == "semantic" and "جيسون" in d["message"]
               for d in diags), diags
check("diagnose: سليم/خطأ تحليل/استيراد مجهول بالعربي", _diagnose)


def _symbols_completion_hover():
    src = ("دالة ضعف(ن) { رجع ن * 2 }\n"
           "صنف نقطة { متغير س = 0 }\n"
           "تطبيق \"أ\" { صفحة \"ر\" { عنوان \"مرحبا\" } }\n")
    syms = {(s["name"], s["kind"]) for s in T.document_symbols(src)}
    assert ("ضعف", "function") in syms and ("نقطة", "class") in syms
    assert ("ر", "page") in syms, syms
    # مصدر مكسور: رموز من البحث النصي
    syms = T.document_symbols("دالة ناقصة( {\nمتغير س =\n")
    assert any(s["name"] == "ناقصة" for s in syms), syms
    items = {i["label"]: i for i in T.completion_items(src)}
    for label in ("دالة", "طول", "جيسون", "حلل_جيسون", "بصمة", "ضعف"):
        assert label in items, label
    eq(items["دالة"]["kind"], "keyword")
    assert "بصمة" in T.hover_doc("بصمة")
    assert "ضعف" in T.hover_doc("ضعف", src)
    eq(T.hover_doc("كلمة_وهمية_خالص", src), None)
check("symbols/completion/hover: إيجابي ومصدر مكسور ومجهول",
      _symbols_completion_hover)


# ---------- LSP ----------
def _lsp_flow():
    srv = SahlLanguageServer()
    uri = "file:///tmp/اختبار.sahl"
    resp = srv.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {}})
    caps = resp[0]["result"]["capabilities"]
    assert caps["hoverProvider"] and caps["documentSymbolProvider"]
    assert caps["completionProvider"] is not None
    # didOpen بمصدر سليم: تشخيص من غير أخطاء
    src = "دالة ضعف(ن) { رجع ن * 2 }\nاطبع ضعف(2)\n"
    out = srv.handle({"method": "textDocument/didOpen", "params": {
        "textDocument": {"uri": uri, "text": src}}})
    diags = out[0]["params"]["diagnostics"]
    assert not [d for d in diags if d["severity"] == 1], diags
    # completion فيه كلمات ومدمجات ومكتبات ورموز الملف
    out = srv.handle({"id": 2, "method": "textDocument/completion",
                      "params": {"textDocument": {"uri": uri},
                                 "position": {"line": 0, "character": 0}}})
    labels = {i["label"] for i in out[0]["result"]}
    assert {"دالة", "طول", "حلل_جيسون", "ضعف"} <= labels
    # hover على دالة (أول كلمة) وعلى رمز معرف
    out = srv.handle({"id": 3, "method": "textDocument/hover", "params": {
        "textDocument": {"uri": uri},
        "position": {"line": 0, "character": 1}}})
    assert "دالة" in out[0]["result"]["contents"]["value"]
    out = srv.handle({"id": 4, "method": "textDocument/documentSymbol",
                      "params": {"textDocument": {"uri": uri}}})
    assert any(s["name"] == "ضعف" for s in out[0]["result"])
check("LSP: initialize/didOpen/completion/hover/symbols", _lsp_flow)


def _lsp_errors():
    srv = SahlLanguageServer()
    uri = "file:///tmp/غلط.sahl"
    out = srv.handle({"method": "textDocument/didOpen", "params": {
        "textDocument": {"uri": uri, "text": "متغير = 3\n"}}})
    diags = out[0]["params"]["diagnostics"]
    assert diags and diags[0]["severity"] == 1
    assert diags[0]["range"]["start"]["line"] == 0
    # didChange بيصلح: التشخيص بيتنضف
    out = srv.handle({"method": "textDocument/didChange", "params": {
        "textDocument": {"uri": uri},
        "contentChanges": [{"text": "متغير س = 3\n"}]}})
    assert not [d for d in out[0]["params"]["diagnostics"]
                if d["severity"] == 1]
    # hover على فراغ/مجهول = null، وطريقة مجهولة = خطأ JSON-RPC
    out = srv.handle({"id": 9, "method": "textDocument/hover", "params": {
        "textDocument": {"uri": uri},
        "position": {"line": 5, "character": 0}}})
    eq(out[0]["result"], None)
    out = srv.handle({"id": 10, "method": "textDocument/وهمية", "params": {}})
    eq(out[0]["error"]["code"], -32601)
    # didClose بينضف التشخيص، وshutdown/exit
    out = srv.handle({"method": "textDocument/didClose",
                      "params": {"textDocument": {"uri": uri}}})
    eq(out[0]["params"]["diagnostics"], [])
    eq(srv.handle({"id": 11, "method": "shutdown"})[0]["result"], None)
    srv.handle({"method": "exit"})
    assert srv.exited and srv.shutdown
check("LSP: تشخيص خطأ وdidChange وhover فاضي وطريقة مجهولة", _lsp_errors)


def _lsp_framing():
    buf = io.BytesIO()
    write_message(buf, {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    write_message(buf, {"jsonrpc": "2.0", "id": 2, "method": "shutdown"})
    write_message(buf, {"jsonrpc": "2.0", "method": "exit"})
    buf.seek(0)
    out = io.BytesIO()
    eq(serve(stdin=buf, stdout=out), 0)
    out.seek(0)
    first = read_message(out)
    eq(first["id"], 1)
    assert "capabilities" in first["result"]
    eq(read_message(out)["id"], 2)
check("LSP: إطارات Content-Length على stdio", _lsp_framing)


# ---------- VSCode extension ----------
def _vscode_files():
    base = os.path.join(ROOT, "editors", "vscode")
    pkg = json.load(open(os.path.join(base, "package.json"),
                         encoding="utf-8"))
    langs = pkg["contributes"]["languages"]
    assert langs[0]["id"] == "sahl" and ".sahl" in langs[0]["extensions"]
    grammar_path = pkg["contributes"]["grammars"][0]["path"]
    grammar = json.load(open(os.path.join(base, grammar_path),
                             encoding="utf-8"))
    eq(grammar["scopeName"], "source.sahl")
    blob = json.dumps(grammar, ensure_ascii=False)
    for kw in ("متغير", "دالة", "تطبيق", "استورد"):
        assert kw in blob, kw
    snippets = json.load(open(os.path.join(
        base, pkg["contributes"]["snippets"][0]["path"]), encoding="utf-8"))
    assert any("تطبيق" in json.dumps(s, ensure_ascii=False)
               for s in snippets.values())
    lang_cfg = json.load(open(os.path.join(base, "language-configuration.json"),
                              encoding="utf-8"))
    eq(lang_cfg["comments"]["lineComment"], "#")
    props = pkg["contributes"]["configuration"]["properties"]
    assert "sahl.lsp.command" in props and "sahl.lsp.args" in props
    ext = open(os.path.join(base, "extension.js"), encoding="utf-8").read()
    assert "vscode-languageclient" in ext and "sahl" in ext
check("VSCode: package/grammar/snippets/config/LSP client سليمين",
      _vscode_files)


# ---------- كاش تزايدي ----------
def _cache_basic():
    d = tempfile.mkdtemp()
    src = os.path.join(d, "main.sahl")
    open(src, "w", encoding="utf-8").write("اطبع 1\n")
    cache = BuildCache(d)
    plan = cache.plan("check")
    assert not plan["fresh"]                      # مفيش تسجيل سابق
    cache.record("check")
    plan = BuildCache(d).plan("check")            # بيقرا من القرص
    assert plan["fresh"], plan
    assert "تخطي" in format_plan("check", plan)
    open(src, "w", encoding="utf-8").write("اطبع 2\n")
    plan = BuildCache(d).plan("check")
    assert not plan["fresh"] and plan["changed"], plan
    assert "تنفيذ" in format_plan("check", plan)
    # ملف جديد = تغيير برضه
    cache.record("check")
    open(os.path.join(d, "extra.sahl"), "w", encoding="utf-8").write("اطبع 3\n")
    plan = cache.plan("check")
    assert not plan["fresh"] and plan["added"], plan
check("كاش: تسجيل/تخطي/تغيير/ملف جديد", _cache_basic)


def _cache_outputs_and_corrupt():
    d = tempfile.mkdtemp()
    open(os.path.join(d, "main.sahl"), "w", encoding="utf-8").write("اطبع 1\n")
    apk = os.path.join(d, "app.apk")
    open(apk, "wb").write(b"PK-fake")
    cache = BuildCache(d)
    cache.record("build", key="out=app.apk", outputs=[apk])
    assert cache.plan("build", key="out=app.apk", outputs=[apk])["fresh"]
    # مفتاح مختلف أو مخرج محذوف = إعادة بناء
    assert not cache.plan("build", key="out=other.apk",
                          outputs=[apk])["fresh"]
    os.remove(apk)
    plan = cache.plan("build", key="out=app.apk", outputs=[apk])
    assert not plan["fresh"] and "المخرج مش موجود" in plan["reason"]
    # مانيفست تالف = بداية نظيفة مش انهيار
    os.makedirs(os.path.join(d, ".sahl-cache"), exist_ok=True)
    open(os.path.join(d, ".sahl-cache", "cache.json"), "w").write("{تالف")
    assert not BuildCache(d).plan("check")["fresh"]
    assert hash_file(os.path.join(d, "main.sahl"))
    assert target_sources(d)
check("كاش: مخرج محذوف/مفتاح مختلف/مانيفست تالف", _cache_outputs_and_corrupt)


def _cli_incremental():
    d = tempfile.mkdtemp()
    src = os.path.join(d, "main.sahl")
    open(src, "w", encoding="utf-8").write("متغير س = 1\nاطبع س\n")
    out = io.StringIO()
    with redirect_stdout(out):
        eq(cli_main(["check", src, "--incremental"]), 0)
    assert "تنفيذ الفحص" in out.getvalue()
    out = io.StringIO()
    with redirect_stdout(out):
        eq(cli_main(["check", src, "--incremental"]), 0)
    assert "تخطي الفحص" in out.getvalue(), out.getvalue()
    # تغيير المصدر لغرض خاطئ: الفحص بيتنفذ ويفشل، ومبيتسجلش نجاح
    open(src, "w", encoding="utf-8").write("استورد مكتبة_وهمية\n")
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        eq(cli_main(["check", src, "--incremental"]), 1)
    # build --incremental بيتخطى لما الكاش ثابت والمخرج موجود
    open(src, "w", encoding="utf-8").write("اطبع 1\n")
    apk = os.path.join(d, "app.apk")
    open(apk, "wb").write(b"PK-fake")
    key = f"out={os.path.abspath(apk)}|package="
    BuildCache(src).record("build", key=key, outputs=[apk])
    out = io.StringIO()
    with redirect_stdout(out):
        eq(cli_main(["build", src, "-o", apk, "--incremental"]), 0)
    assert "تخطي البناء" in out.getvalue(), out.getvalue()
check("CLI: check/build --incremental تخطي وتنفيذ وخطأ", _cli_incremental)


print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
