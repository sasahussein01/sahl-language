#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""خادم MCP تجريبي بلغة سهل — MCP stdio server example for Sahl.

بيتكلم بروتوكول Model Context Protocol (MCP) فوق stdio:
رسايل JSON-RPC 2.0، كل رسالة سطر JSON واحد (newline-delimited).
الstdout للبروتوكول بس؛ أي تسجيل على stderr.

الأدوات:
  calculator  حساب تعبير رياضي آمن (أرقام و + - * / % ** وأقواس بس)
  list_files  قائمة ملفات جوه مجلد الجذر المسموح
  read_file   قراءة ملف نصي جوه مجلد الجذر (بحد أقصى للحجم)

الأمان: أدوات الملفات محصورة في مجلد جذر واحد (افتراضياً مجلد
المثال ده، أو متغير البيئة SAHL_MCP_ROOT)، والخروج براه بـ../
ممنوع، ومفيش كتابة أو حذف. الحاسبة بتتحلل بـast ومش بتستخدم eval.

تشغيل:  python3 server.py
تجربة يدوية:
  printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
    '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' | python3 server.py
"""
import ast
import json
import os
import sys

SERVER_NAME = "sahl-mcp-example"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"
MAX_READ_BYTES = 64 * 1024
ROOT = os.path.realpath(
    os.environ.get("SAHL_MCP_ROOT")
    or os.path.dirname(os.path.abspath(__file__)))


def log(*args):
    print("[sahl-mcp]", *args, file=sys.stderr, flush=True)


# ---------------- أداة الحاسبة (تحليل آمن من غير eval) ----------------
_BIN_OPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.FloorDiv: lambda a, b: a // b,
    ast.Mod: lambda a, b: a % b,
    ast.Pow: lambda a, b: a ** b,
}
_UNARY_OPS = {ast.UAdd: lambda a: +a, ast.USub: lambda a: -a}


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left, right = _eval_node(node.left), _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("الأس كبير قوي (الحد 1000)")
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("تعبير مش مسموح: أرقام وعمليات حسابية وأقواس بس")


def tool_calculator(args):
    expression = str(args.get("expression", "")).strip()
    if not expression:
        raise ValueError("محتاج expression، مثال: 12 * (3 + 4)")
    if len(expression) > 500:
        raise ValueError("التعبير طويل قوي (الحد 500 حرف)")
    result = _eval_node(ast.parse(expression, mode="eval"))
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return f"{expression} = {result}"


# ---------------- أدوات الملفات (محصورة في ROOT) ----------------
def _safe_path(rel):
    rel = str(rel or ".")
    path = os.path.realpath(os.path.join(ROOT, rel))
    if path != ROOT and not path.startswith(ROOT + os.sep):
        raise ValueError("المسار بره مجلد الجذر المسموح")
    return path


def tool_list_files(args):
    path = _safe_path(args.get("path", "."))
    if not os.path.isdir(path):
        raise ValueError("المسار ده مش مجلد")
    entries = []
    for name in sorted(os.listdir(path)):
        full = os.path.join(path, name)
        kind = "مجلد" if os.path.isdir(full) else f"ملف {os.path.getsize(full)} بايت"
        entries.append(f"{name} ({kind})")
    rel = os.path.relpath(path, ROOT)
    return f"محتويات {rel}:\n" + ("\n".join(entries) or "(فاضي)")


def tool_read_file(args):
    path = _safe_path(args.get("path", ""))
    if not os.path.isfile(path):
        raise ValueError("الملف مش موجود")
    size = os.path.getsize(path)
    if size > MAX_READ_BYTES:
        raise ValueError(f"الملف كبير ({size} بايت، الحد {MAX_READ_BYTES})")
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


TOOLS = [
    {
        "name": "calculator",
        "description": "احسب تعبير رياضي آمن: أرقام و + - * / // % ** وأقواس.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "expression": {"type": "string",
                               "description": "التعبير، مثال: 12 * (3 + 4)"},
            },
            "required": ["expression"],
        },
        "handler": tool_calculator,
    },
    {
        "name": "list_files",
        "description": "اعرض ملفات ومجلدات جوه مجلد الجذر المسموح (قراءة بس).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string",
                         "description": "مسار نسبي جوه الجذر، الافتراضي ."},
            },
        },
        "handler": tool_list_files,
    },
    {
        "name": "read_file",
        "description": "اقرا ملف نصي جوه مجلد الجذر المسموح (بحد 64KB).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string",
                         "description": "مسار الملف النسبي جوه الجذر"},
            },
            "required": ["path"],
        },
        "handler": tool_read_file,
    },
]


def public_tools():
    return [{k: v for k, v in t.items() if k != "handler"} for t in TOOLS]


def handle(request):
    """يرجع dict رد JSON-RPC، أو None للإشعارات (من غير id)."""
    method = request.get("method", "")
    req_id = request.get("id")
    params = request.get("params") or {}

    def result(value):
        return {"jsonrpc": "2.0", "id": req_id, "result": value}

    def error(code, message):
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": code, "message": message}}

    if method == "initialize":
        return result({
            "protocolVersion": params.get("protocolVersion",
                                          PROTOCOL_VERSION),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
    if method.startswith("notifications/"):
        return None
    if method == "ping":
        return result({})
    if method == "tools/list":
        return result({"tools": public_tools()})
    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        tool = next((t for t in TOOLS if t["name"] == name), None)
        if tool is None:
            return error(-32602, f"أداة مش معروفة: {name}")
        try:
            text = tool["handler"](args)
            return result({"content": [{"type": "text", "text": text}],
                           "isError": False})
        except Exception as exc:  # خطأ أداة: نتيجة isError مش خطأ بروتوكول
            return result({"content": [{"type": "text",
                                         "text": f"خطأ: {exc}"}],
                           "isError": True})
    if req_id is None:
        return None
    return error(-32601, f"طريقة مش معروفة: {method}")


def main():
    log(f"{SERVER_NAME} {SERVER_VERSION} جاهز، الجذر: {ROOT}")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError as exc:
            print(json.dumps(
                {"jsonrpc": "2.0", "id": None,
                 "error": {"code": -32700, "message": f"JSON غلط: {exc}"}},
                ensure_ascii=False), flush=True)
            continue
        response = handle(request)
        if response is not None:
            print(json.dumps(response, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
