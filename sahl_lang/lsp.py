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
from .tools import (completion_items, diagnose_source, document_symbols,
                    format_source, hover_doc)

_SEVERITY = {"error": 1, "warning": 2, "info": 3}
_COMPLETION_KIND = {"keyword": 14, "function": 3, "module": 9,
                    "variable": 6, "class": 7}
_SYMBOL_KIND = {"function": 12, "class": 5, "variable": 13,
                "app": 2, "page": 2}
_WORD_RE = re.compile(r"[^\W\d]\w*", re.UNICODE)
MAX_MESSAGE_BYTES = 16 * 1024 * 1024
MAX_HEADER_BYTES = 8192
MAX_HEADERS = 64


def _dict(value):
    return value if isinstance(value, dict) else {}


def _text(value):
    return value if isinstance(value, str) else ""


def _int(value, default=0):
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return value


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
    found = word_range_at(source, line0, utf16_col)
    return found[0] if found else ""


def word_range_at(source, line0, utf16_col):
    """(الكلمة، مدى LSP) عند الموضع أو None."""
    source, line0, utf16_col = _text(source), _int(line0, -1), \
        max(0, _int(utf16_col))
    lines = source.split("\n")
    if not 0 <= line0 < len(lines):
        return None
    text = lines[line0]
    col = _col_from_utf16(text, utf16_col)
    for m in _WORD_RE.finditer(_mask_line(text)):
        if m.start() <= col <= m.end():
            return m.group(0), {
                "start": {"line": line0,
                          "character": _utf16_len(text[:m.start()])},
                "end": {"line": line0,
                        "character": _utf16_len(text[:m.end()])}}
    return None


def _mask_line(line):
    """يخفي النصوص والتعليق بمسافات بنفس الطول (الأعمدة محفوظة)."""
    out, i, n, quote = [], 0, len(line), None
    while i < n:
        c = line[i]
        if quote:
            out.append(" ")
            if c == "\\" and len(quote) == 1 and i + 1 < n:
                out.append(" ")
                i += 2
                continue
            if line[i:i + len(quote)] == quote:
                out.extend(" " * (len(quote) - 1))
                i += len(quote)
                quote = None
                continue
            i += 1
            continue
        if c == "#":
            out.extend(" " * (n - i))
            break
        if c in "\"'":
            quote = c * 3 if line[i:i + 3] == c * 3 else c
            out.extend(" " * len(quote))
            i += len(quote)
            continue
        out.append(c)
        i += 1
    return "".join(out)


def occurrences(source, word):
    """مديات كل ظهور للكلمة كرمز (بره النصوص والتعليقات) في المستند."""
    if not isinstance(word, str) or not word:
        return []
    source = _text(source)
    ranges = []
    in_string = False
    for line0, text in enumerate(source.split("\n")):
        if in_string:
            if '"""' in text or "'''" in text:
                in_string = False
            continue
        if text.count('"""') % 2 == 1 or text.count("'''") % 2 == 1:
            # بداية نص ثلاثي: السطر نفسه فيه كود قبلها عادة
            in_string = True
        for m in _WORD_RE.finditer(_mask_line(text)):
            if m.group(0) == word:
                ranges.append({
                    "start": {"line": line0,
                              "character": _utf16_len(text[:m.start()])},
                    "end": {"line": line0,
                            "character": _utf16_len(text[:m.end()])}})
    return ranges


def apply_change(source, change):
    """تطبيق تغيير didChange واحد: نص كامل أو مدى تزايدي (UTF-16)."""
    source, change = _text(source), _dict(change)
    text = _text(change.get("text"))
    rng = _dict(change.get("range"))
    if not rng:
        return text
    lines = source.split("\n")

    def offset(pos):
        pos = _dict(pos)
        line0 = max(0, min(_int(pos.get("line")), len(lines) - 1))
        col = _col_from_utf16(
            lines[line0], max(0, _int(pos.get("character"))))
        return sum(len(l) + 1 for l in lines[:line0]) + col

    start, end = offset(rng.get("start")), offset(rng.get("end"))
    if end < start:
        start, end = end, start
    return source[:start] + text + source[end:]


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
        if not isinstance(msg, dict):
            return [{"jsonrpc": "2.0", "id": None,
                     "error": {"code": -32600,
                               "message": "طلب LSP مش كائن JSON"}}]
        if "__parse_error__" in msg:
            return [{"jsonrpc": "2.0", "id": None,
                     "error": {"code": -32700,
                               "message": msg["__parse_error__"]}}]
        method = _text(msg.get("method"))
        msg_id = msg.get("id")
        if isinstance(msg_id, (dict, list)):
            msg_id = None
        params = _dict(msg.get("params"))

        def reply(result):
            return [{"jsonrpc": "2.0", "id": msg_id, "result": result}]

        def error(code, message):
            return [{"jsonrpc": "2.0", "id": msg_id,
                     "error": {"code": code, "message": message}}]

        if method == "initialize":
            return reply({
                "capabilities": {
                    "positionEncoding": "utf-16",
                    "textDocumentSync": {
                        "openClose": True, "change": 2,  # Incremental
                        "save": {"includeText": False}},
                    "completionProvider": {"triggerCharacters": ["."]},
                    "hoverProvider": True,
                    "documentSymbolProvider": True,
                    "definitionProvider": True,
                    "referencesProvider": True,
                    "renameProvider": {"prepareProvider": True},
                    "documentFormattingProvider": True,
                    "foldingRangeProvider": True,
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
            doc = _dict(params.get("textDocument"))
            uri = _text(doc.get("uri"))
            if method.endswith("didOpen"):
                text = _text(doc.get("text"))
            else:
                text = self.documents.get(uri, "")
                changes = params.get("contentChanges")
                for change in changes if isinstance(changes, list) else []:
                    text = apply_change(text, change)
            self.documents[uri] = text
            return [self._diagnostics(uri)]
        if method in ("textDocument/didSave", "workspace/didChangeConfiguration",
                      "workspace/didChangeWatchedFiles", "$/cancelRequest",
                      "$/setTrace"):
            uri = _text(_dict(params.get("textDocument")).get("uri"))
            if method.endswith("didSave") and uri in self.documents:
                if isinstance(params.get("text"), str):
                    self.documents[uri] = params["text"]
                return [self._diagnostics(uri)]
            return []
        if method == "textDocument/didClose":
            uri = _text(_dict(params.get("textDocument")).get("uri"))
            self.documents.pop(uri, None)
            return [{"jsonrpc": "2.0",
                     "method": "textDocument/publishDiagnostics",
                     "params": {"uri": uri, "diagnostics": []}}]
        if method == "textDocument/completion":
            uri = _text(_dict(params.get("textDocument")).get("uri"))
            pos = _dict(params.get("position"))
            source = self.documents.get(uri, "")
            found = word_range_at(source, pos.get("line", 0),
                                  pos.get("character", 0))
            prefix = ""
            if found:
                word, rng = found
                typed = _int(pos.get("character")) - rng["start"]["character"]
                prefix = word[:max(0, typed)]
            items = completion_items(source)
            if prefix:
                items = [i for i in items
                         if i["label"].startswith(prefix)] or items
            return reply([{
                "label": item["label"],
                "kind": _COMPLETION_KIND.get(item["kind"], 1),
                "detail": item["detail"],
                "filterText": item["label"],
                "documentation": {"kind": "markdown",
                                  "value": item["documentation"]}
                if item["documentation"] else None,
            } for item in items])
        if method == "textDocument/hover":
            uri = _text(_dict(params.get("textDocument")).get("uri"))
            pos = _dict(params.get("position"))
            source = self.documents.get(uri, "")
            found = word_range_at(source, pos.get("line", 0),
                                  pos.get("character", 0))
            word = found[0] if found else ""
            doc = hover_doc(word, source) if word else None
            if not doc:
                return reply(None)
            return reply({"contents": {"kind": "markdown",
                                       "value": f"**{word}**\n\n{doc}"},
                          "range": found[1]})
        if method == "textDocument/documentSymbol":
            uri = _text(_dict(params.get("textDocument")).get("uri"))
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
        if method in ("textDocument/definition", "textDocument/references",
                      "textDocument/prepareRename", "textDocument/rename"):
            uri = _text(_dict(params.get("textDocument")).get("uri"))
            pos = _dict(params.get("position"))
            source = self.documents.get(uri, "")
            found = word_range_at(source, pos.get("line", 0),
                                  pos.get("character", 0))
            if not found:
                return reply(None if method.endswith("prepareRename") else [])
            word, rng = found
            if method.endswith("prepareRename"):
                return reply(rng)
            if method.endswith("definition"):
                for sym in document_symbols(source):
                    if sym["name"] == word:
                        lines = source.split("\n")
                        line0 = max(0, sym["line"] - 1)
                        text = lines[line0] if line0 < len(lines) else ""
                        start = text.find(word)
                        start = start if start >= 0 else 0
                        return reply([{"uri": uri, "range": {
                            "start": {"line": line0, "character":
                                      _utf16_len(text[:start])},
                            "end": {"line": line0, "character":
                                    _utf16_len(text[:start + len(word)])}}}])
                return reply([])
            if method.endswith("references"):
                include = _dict(params.get("context")).get(
                    "includeDeclaration", True)
                ranges = occurrences(source, word)
                if not include and ranges:
                    decl_lines = {s["line"] - 1
                                  for s in document_symbols(source)
                                  if s["name"] == word}
                    ranges = [r for r in ranges
                              if r["start"]["line"] not in decl_lines]
                return reply([{"uri": uri, "range": r} for r in ranges])
            new_name = str(params.get("newName") or "")
            from .keywords import KEYWORDS
            if not _WORD_RE.fullmatch(new_name) or new_name in KEYWORDS:
                return error(-32602,
                             f"اسم جديد غلط لإعادة التسمية: «{new_name}»")
            edits = [{"range": r, "newText": new_name}
                     for r in occurrences(source, word)]
            return reply({"changes": {uri: edits}})
        if method == "textDocument/formatting":
            uri = _text(_dict(params.get("textDocument")).get("uri"))
            source = self.documents.get(uri, "")
            options = _dict(params.get("options"))
            tab = min(16, max(1, _int(options.get("tabSize"), 4)))
            indent = " " * tab if options.get("insertSpaces", True) else "\t"
            formatted = format_source(source, indent=indent)
            if formatted == source:
                return reply([])
            lines = source.split("\n")
            return reply([{"range": {
                "start": {"line": 0, "character": 0},
                "end": {"line": len(lines) - 1,
                        "character": _utf16_len(lines[-1])}},
                "newText": formatted}])
        if method == "textDocument/foldingRange":
            uri = _text(_dict(params.get("textDocument")).get("uri"))
            source = self.documents.get(uri, "")
            ranges, stack = [], []
            for line0, text in enumerate(source.split("\n")):
                masked = _mask_line(text)
                for ch in masked:
                    if ch == "{":
                        stack.append(line0)
                    elif ch == "}" and stack:
                        start = stack.pop()
                        if line0 > start:
                            ranges.append({"startLine": start,
                                           "endLine": line0 - 1,
                                           "kind": "region"})
            return reply(ranges)
        if msg_id is not None:
            return error(-32601, f"طريقة مش مدعومة في خادم سهل: {method}")
        return []


def read_message(stream):
    """قراءة رسالة LSP واحدة؛ None عند النهاية/إطار لا يمكن مزامنته.

    الإطار التالف طولاً أو ترويسةً يقفل الاتصال بدل تخصيص ذاكرة
    بلا حد أو كراش، وجسم JSON التالف يرجع خطأ تحليل JSON-RPC.
    """
    headers = {}
    for _ in range(MAX_HEADERS):
        line = stream.readline(MAX_HEADER_BYTES + 1)
        if not line or len(line) > MAX_HEADER_BYTES:
            return None
        line = line.strip()
        if not line:
            break
        if b":" not in line:
            return None
        key, value = line.split(b":", 1)
        headers[key.strip().lower()] = value.strip()
    else:
        return None
    raw_length = headers.get(b"content-length", b"")
    if not raw_length.isdigit():
        return None
    length = int(raw_length)
    if not 0 < length <= MAX_MESSAGE_BYTES:
        return None
    body = stream.read(length)
    if len(body) < length:
        return None
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"__parse_error__": f"JSON غلط في رسالة LSP: {exc}"}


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
