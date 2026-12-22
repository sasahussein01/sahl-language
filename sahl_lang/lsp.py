"""خادم لغة سهل (LSP) على stdio: تشخيص عربي، إكمال، تلميح، رموز.

    python3 sahlc.py lsp

بروتوكول JSON-RPC بإطارات Content-Length القياسية. المدعوم:
initialize / initialized / shutdown / exit،
textDocument/didOpen|didChange (نص كامل)|didClose مع
publishDiagnostics، وcompletion وhover وdocumentSymbol.
المواضع بترميز UTF-16 القياسي في LSP.
"""
import json
import re
import sys

from . import __version__
from .tools import completion_items, diagnose_source, document_symbols, hover_doc

_SEVERITY = {"error": 1, "warning": 2, "info": 3}
_COMPLETION_KIND = {"keyword": 14, "function": 3, "module": 9,
                    "variable": 6, "class": 7}
_SYMBOL_KIND = {"function": 12, "class": 5, "variable": 13,
                "app": 2, "page": 2}
_WORD_RE = re.compile(r"[^\W\d]\w*", re.UNICODE)


def _utf16_len(text):
    return len(text.encode("utf-16-le")) // 2


def _col_from_utf16(line_text, utf16_col):
    """عمود UTF-16 -> فهرس حرف بايثون في نفس السطر."""
    units = 0
    for i, ch in enumerate(line_text):
        if units >= utf16_col:
            return i
        units += 2 if ord(ch) > 0xFFFF else 1
    return len(line_text)


def word_at(source, line0, utf16_col):
    """الكلمة عند موضع LSP (سطر وعمود يبدأوا من 0) أو ''."""
    lines = source.split("\n")
    if not 0 <= line0 < len(lines):
        return ""
    text = lines[line0]
    col = _col_from_utf16(text, utf16_col)
    for m in _WORD_RE.finditer(text):
        if m.start() <= col <= m.end():
            return m.group(0)
    return ""


class SahlLanguageServer:
    """خادم LSP قابل للاختبار: handle(msg) -> [رسائل للعميل]."""

    def __init__(self):
        self.documents = {}   # uri -> نص
        self.shutdown = False
        self.exited = False

    # ---------- تشخيص ----------
    def _diagnostics(self, uri):
        source = self.documents.get(uri, "")
        lines = source.split("\n")
        diags = []
        for d in diagnose_source(source):
            line0 = max(0, d["line"] - 1)
            text = lines[line0] if line0 < len(lines) else ""
            diags.append({
                "range": {"start": {"line": line0, "character": 0},
                          "end": {"line": line0,
                                  "character": _utf16_len(text)}},
                "severity": _SEVERITY.get(d["severity"], 2),
                "code": d["code"], "source": "sahl",
                "message": d["message"],
            })
        return {"jsonrpc": "2.0", "method": "textDocument/publishDiagnostics",
                "params": {"uri": uri, "diagnostics": diags}}

    # ---------- معالجة الرسائل ----------
    def handle(self, msg):
        method = msg.get("method", "")
        msg_id = msg.get("id")
        params = msg.get("params") or {}

        def reply(result):
            return [{"jsonrpc": "2.0", "id": msg_id, "result": result}]

        def error(code, message):
            return [{"jsonrpc": "2.0", "id": msg_id,
                     "error": {"code": code, "message": message}}]

        if method == "initialize":
            return reply({
                "capabilities": {
                    "textDocumentSync": 1,  # Full
                    "completionProvider": {"triggerCharacters": []},
                    "hoverProvider": True,
                    "documentSymbolProvider": True,
                },
                "serverInfo": {"name": "sahl-lsp", "version": __version__},
            })
        if method == "initialized":
            return []
        if method == "shutdown":
            self.shutdown = True
            return reply(None)
        if method == "exit":
            self.exited = True
            return []
        if method in ("textDocument/didOpen", "textDocument/didChange"):
            doc = params.get("textDocument") or {}
            uri = doc.get("uri", "")
            if method.endswith("didOpen"):
                text = doc.get("text", "")
            else:
                changes = params.get("contentChanges") or []
                text = changes[-1].get("text", "") if changes else ""
            self.documents[uri] = text
            return [self._diagnostics(uri)]
        if method == "textDocument/didClose":
            uri = (params.get("textDocument") or {}).get("uri", "")
            self.documents.pop(uri, None)
            return [{"jsonrpc": "2.0",
                     "method": "textDocument/publishDiagnostics",
                     "params": {"uri": uri, "diagnostics": []}}]
        if method == "textDocument/completion":
            uri = (params.get("textDocument") or {}).get("uri", "")
            source = self.documents.get(uri, "")
            return reply([{
                "label": item["label"],
                "kind": _COMPLETION_KIND.get(item["kind"], 1),
                "detail": item["detail"],
                "documentation": {"kind": "markdown",
                                  "value": item["documentation"]}
                if item["documentation"] else None,
            } for item in completion_items(source)])
        if method == "textDocument/hover":
            uri = (params.get("textDocument") or {}).get("uri", "")
            pos = params.get("position") or {}
            source = self.documents.get(uri, "")
            word = word_at(source, pos.get("line", 0),
                           pos.get("character", 0))
            doc = hover_doc(word, source) if word else None
            if not doc:
                return reply(None)
            return reply({"contents": {"kind": "markdown",
                                       "value": f"**{word}**\n\n{doc}"}})
        if method == "textDocument/documentSymbol":
            uri = (params.get("textDocument") or {}).get("uri", "")
            source = self.documents.get(uri, "")
            lines = source.split("\n")
            symbols = []
            for sym in document_symbols(source):
                line0 = max(0, sym["line"] - 1)
                text = lines[line0] if line0 < len(lines) else ""
                start = text.find(sym["name"])
                start = start if start >= 0 else 0
                rng = {"start": {"line": line0, "character": 0},
                       "end": {"line": line0,
                               "character": _utf16_len(text)}}
                symbols.append({
                    "name": sym["name"], "detail": sym["detail"],
                    "kind": _SYMBOL_KIND.get(sym["kind"], 13),
                    "range": rng,
                    "selectionRange": {
                        "start": {"line": line0,
                                  "character": _utf16_len(text[:start])},
                        "end": {"line": line0,
                                "character": _utf16_len(
                                    text[:start + len(sym["name"])])}},
                })
            return reply(symbols)
        if msg_id is not None:
            return error(-32601, f"طريقة مش مدعومة في خادم سهل: {method}")
        return []


def read_message(stream):
    """قراءة رسالة LSP واحدة من مجرى ثنائي؛ None عند نهاية المجرى."""
    headers = {}
    while True:
        line = stream.readline()
        if not line:
            return None
        line = line.strip()
        if not line:
            break
        if b":" in line:
            key, value = line.split(b":", 1)
            headers[key.strip().lower()] = value.strip()
    length = int(headers.get(b"content-length", b"0"))
    if length <= 0:
        return None
    body = stream.read(length)
    if len(body) < length:
        return None
    return json.loads(body.decode("utf-8"))


def write_message(stream, msg):
    body = json.dumps(msg, ensure_ascii=False).encode("utf-8")
    stream.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
    stream.flush()


def serve(stdin=None, stdout=None):
    """حلقة الخادم على stdio الثنائي. يرجع 0 (1 لو exit من غير shutdown)."""
    stdin = stdin if stdin is not None else sys.stdin.buffer
    stdout = stdout if stdout is not None else sys.stdout.buffer
    server = SahlLanguageServer()
    while not server.exited:
        msg = read_message(stdin)
        if msg is None:
            break
        for out in server.handle(msg):
            write_message(stdout, out)
    return 0 if server.shutdown or not server.exited else 1
