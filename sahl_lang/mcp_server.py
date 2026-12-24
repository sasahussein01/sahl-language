"""خادم MCP حي للغة سهل — Model Context Protocol فوق stdio.

ده خادم MCP حقيقي (مش مانيفست اكتشاف): JSON-RPC 2.0، كل رسالة
سطر JSON، stdout للبروتوكول بس والتسجيل على stderr. بيتشغل بـ
``python3 sahlc.py mcp [--root مجلد]`` وأي عميل MCP بيدعم خوادم
stdio يقدر يوصله.

الأدوات كلها **قراءة بس** ومحصورة في مجلد جذر واحد (الافتراضي
مجلد العمل الحالي): فحص دلالي، doctor، lint، فحص تنسيق، شجرة
مشروع، بحث في التوثيق، قائمة/قراءة ملفات. مفيش كتابة ولا حذف
ولا بناء ولا تشغيل كود من الخادم — دي أوامر sahlc صريحة من
المستخدم، مش حاجة عميل MCP يعملها من وراه.

الموارد: توثيق سهل (docs/*.md) كموارد sahl://docs/<name>.
المطالبات: قوالب جاهزة (مشروع جديد/مراجعة كود/شرح خطأ).
"""
import json
import os
import sys

SERVER_NAME = "sahl-mcp"
SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
MAX_READ_BYTES = 256 * 1024
MAX_LIST_ENTRIES = 500
MAX_REQUEST_CHARS = 1024 * 1024
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _dict(value):
    return value if isinstance(value, dict) else {}


def _version():
    try:
        from .agent_tools import __version__
        return __version__
    except Exception:
        return "1.0.0"


class McpServer:
    def __init__(self, root=None):
        self.root = os.path.realpath(root or os.getcwd())
        self.initialized = False

    # ---------------------------------------------------------- أمان
    def _safe_path(self, rel):
        if rel is None:
            rel = "."
        if not isinstance(rel, str) or "\x00" in rel:
            raise ValueError("المسار لازم يكون نص نسبي جوه الجذر")
        rel = rel or "."
        path = os.path.realpath(os.path.join(self.root, rel))
        if path != self.root and not path.startswith(
                self.root + os.sep):
            raise ValueError(
                "المسار بره مجلد الجذر المسموح للخادم: " + rel)
        return path

    def _rel(self, path):
        return os.path.relpath(path, self.root)

    # ---------------------------------------------------------- أدوات
    def _tool_check(self, args):
        from .project import check_target
        path = self._safe_path(args.get("path", "."))
        _target, program, errors = check_target(path)
        return {"ok": not errors, "files": len(program.files),
                "errors": [{"file": getattr(e, "filename", None),
                            "line": getattr(e, "line", None),
                            "message": getattr(e, "msg", str(e))}
                           for e in errors]}

    def _tool_doctor(self, args):
        from .project import doctor
        path = self._safe_path(args.get("path", "."))
        problems, warnings, stats = doctor(path)
        if os.path.isdir(path):
            from .deps import doctor_report
            d_problems, d_warnings, d_stats = doctor_report(path)
            problems, warnings = problems + d_problems, \
                warnings + d_warnings
            stats.update(d_stats)
        return {"ok": not problems, "problems": problems,
                "warnings": warnings, "stats": stats}

    def _tool_lint(self, args):
        from .tools import lint_target
        path = self._safe_path(args.get("path", "."))
        issues = lint_target(path)
        return {"ok": not any(i.severity == "error" for i in issues),
                "issues": [{"file": i.file, "line": i.line,
                            "code": i.code, "severity": i.severity,
                            "message": i.message} for i in issues]}

    def _tool_fmt_check(self, args):
        from .tools import format_target
        path = self._safe_path(args.get("path", "."))
        changed = format_target(path, check=True)
        return {"ok": not changed, "unformatted": changed}

    def _tool_tree(self, args):
        path = self._safe_path(args.get("path", "."))
        if not os.path.isdir(path):
            raise ValueError("المسار ده مش مجلد")
        entries, counts = [], {}
        for dirpath, dirnames, filenames in os.walk(path):
            dirnames[:] = sorted(
                d for d in dirnames
                if d not in ("build", "__pycache__", ".git",
                             ".sahl-cache", "node_modules"))
            for name in sorted(filenames):
                full = os.path.join(dirpath, name)
                ext = os.path.splitext(name)[1] or "(بدون امتداد)"
                counts[ext] = counts.get(ext, 0) + 1
                if len(entries) < MAX_LIST_ENTRIES:
                    entries.append(self._rel(full))
        return {"root": self._rel(path), "files": entries,
                "truncated": len(entries) >= MAX_LIST_ENTRIES,
                "counts_by_extension": counts}

    def _tool_list_files(self, args):
        path = self._safe_path(args.get("path", "."))
        if not os.path.isdir(path):
            raise ValueError("المسار ده مش مجلد")
        out = []
        for name in sorted(os.listdir(path))[:MAX_LIST_ENTRIES]:
            full = os.path.join(path, name)
            out.append({"name": name,
                        "kind": "directory" if os.path.isdir(full)
                        else "file",
                        "size": None if os.path.isdir(full)
                        else os.path.getsize(full)})
        return {"path": self._rel(path), "entries": out}

    def _tool_read_file(self, args):
        if not args.get("path"):
            raise ValueError("محتاج path نسبي جوه الجذر")
        path = self._safe_path(args["path"])
        if not os.path.isfile(path):
            raise ValueError("الملف مش موجود")
        size = os.path.getsize(path)
        if size > MAX_READ_BYTES:
            raise ValueError(
                f"الملف كبير ({size} بايت، الحد {MAX_READ_BYTES})")
        with open(path, encoding="utf-8", errors="replace") as f:
            return {"path": self._rel(path), "content": f.read()}

    def _tool_docs_search(self, args):
        query = str(args.get("query") or "").strip()
        if not query:
            raise ValueError("محتاج query للبحث في التوثيق")
        docs_dir = os.path.join(REPO_ROOT, "docs")
        hits = []
        for name in sorted(os.listdir(docs_dir)):
            if not name.endswith(".md"):
                continue
            with open(os.path.join(docs_dir, name),
                      encoding="utf-8", errors="replace") as f:
                for lineno, line in enumerate(f, 1):
                    if query.lower() in line.lower():
                        hits.append({"doc": name, "line": lineno,
                                     "text": line.strip()[:200]})
                        if len(hits) >= 50:
                            return {"query": query, "hits": hits,
                                    "truncated": True}
        return {"query": query, "hits": hits, "truncated": False}

    def _tool_language_info(self, _args):
        from .stdlib_registry import FUNCTION_DOCS, MODULE_DOCS
        return {"name": "Sahl (سهل)", "version": _version(),
                "modules": MODULE_DOCS,
                "function_count": len(FUNCTION_DOCS),
                "note": "أدوات الخادم قراءة بس؛ البناء والتشغيل "
                        "بأوامر sahlc صريحة من المستخدم"}

    def tools(self):
        path_prop = {"type": "string",
                     "description": "مسار نسبي جوه جذر الخادم "
                                    "(الافتراضي .)"}
        return [
            ("sahl_check", "فحص دلالي لمشروع/ملف سهل (قراءة بس)",
             {"path": path_prop}, self._tool_check),
            ("sahl_doctor", "فحص شجرة المشروع والتبعيات (قراءة بس)",
             {"path": path_prop}, self._tool_doctor),
            ("sahl_lint", "تدقيق أسلوبي S001-S022 (قراءة بس)",
             {"path": path_prop}, self._tool_lint),
            ("sahl_fmt_check", "هل الملفات منسقة؟ من غير كتابة",
             {"path": path_prop}, self._tool_fmt_check),
            ("sahl_tree", "شجرة ملفات المشروع وعدّادات الامتدادات",
             {"path": path_prop}, self._tool_tree),
            ("sahl_list_files", "قائمة ملفات مجلد جوه الجذر",
             {"path": path_prop}, self._tool_list_files),
            ("sahl_read_file", "قراءة ملف نصي جوه الجذر (حد 256KB)",
             {"path": path_prop}, self._tool_read_file),
            ("sahl_docs_search", "بحث نصي في توثيق سهل docs/",
             {"query": {"type": "string",
                        "description": "نص البحث (عربي أو إنجليزي)"}},
             self._tool_docs_search),
            ("sahl_language_info", "معلومات اللغة ووحداتها القياسية",
             {}, self._tool_language_info),
        ]

    def public_tools(self):
        required = {"sahl_read_file": ["path"],
                    "sahl_docs_search": ["query"]}
        return [{"name": name, "description": desc,
                 "inputSchema": {"type": "object",
                                 "properties": props,
                                 **({"required": required[name]}
                                    if name in required else {})},
                 "annotations": {"readOnlyHint": True,
                                 "destructiveHint": False}}
                for name, desc, props, _fn in self.tools()]

    # ---------------------------------------------------------- موارد
    def resources(self):
        docs_dir = os.path.join(REPO_ROOT, "docs")
        out = []
        if os.path.isdir(docs_dir):
            for name in sorted(os.listdir(docs_dir)):
                if name.endswith(".md"):
                    out.append({
                        "uri": "sahl://docs/" + name,
                        "name": name,
                        "description": "توثيق سهل: " + name,
                        "mimeType": "text/markdown"})
        return out

    def read_resource(self, uri):
        prefix = "sahl://docs/"
        if not isinstance(uri, str) or not uri.startswith(prefix):
            raise ValueError("مورد مش معروف: " + str(uri))
        name = uri[len(prefix):]
        if "/" in name or "\\" in name or not name.endswith(".md"):
            raise ValueError("اسم مورد توثيق غلط: " + name)
        path = os.path.join(REPO_ROOT, "docs", name)
        if not os.path.isfile(path):
            raise ValueError("مورد التوثيق مش موجود: " + name)
        with open(path, encoding="utf-8", errors="replace") as f:
            return {"contents": [{"uri": uri,
                                  "mimeType": "text/markdown",
                                  "text": f.read()}]}

    # ---------------------------------------------------------- مطالبات
    def prompts(self):
        return [
            {"name": "sahl_new_project",
             "description": "قالب طلب مشروع سهل جديد كامل",
             "arguments": [{"name": "idea",
                            "description": "فكرة التطبيق",
                            "required": True}]},
            {"name": "sahl_review_code",
             "description": "قالب مراجعة كود سهل",
             "arguments": [{"name": "path",
                            "description": "مسار المشروع/الملف",
                            "required": True}]},
            {"name": "sahl_explain_error",
             "description": "قالب شرح خطأ سهل وإصلاحه",
             "arguments": [{"name": "error",
                            "description": "نص الخطأ",
                            "required": True}]},
        ]

    def get_prompt(self, name, args):
        args = _dict(args)
        if name == "sahl_new_project":
            text = ("ابنِ تطبيق سهل كامل (مشروع متعدد المجلدات، مش "
                    "ملف واحد) للفكرة دي: "
                    + str(args.get("idea") or "")
                    + ". كود البرنامج بسهل بس، تصميم Material 3 "
                    "هادي بأيقونات حقيقية من غير إيموجي، وافحص بـ "
                    "sahl_check وsahl_doctor قبل البناء.")
        elif name == "sahl_review_code":
            text = ("راجع كود سهل في «"
                    + str(args.get("path") or "")
                    + "»: شغّل sahl_check وsahl_lint وsahl_doctor، "
                    "واقرا الملفات الأساسية، وبلغ عن الأخطاء "
                    "والمخاطر بترتيب الخطورة مع إصلاح مقترح لكل "
                    "واحدة. متعدلش ملفات من غير طلب صريح.")
        elif name == "sahl_explain_error":
            text = ("اشرح خطأ سهل ده بلغة بسيطة وسبب حدوثه "
                    "وإصلاحه: " + str(args.get("error") or "")
                    + ". ابحث في التوثيق بـ sahl_docs_search لو "
                    "الخطأ عن دالة أو ميزة.")
        else:
            raise ValueError("مطالبة مش معروفة: " + str(name))
        return {"description": name,
                "messages": [{"role": "user", "content": {
                    "type": "text", "text": text}}]}

    # ---------------------------------------------------------- بروتوكول
    def handle(self, request):
        """طلب JSON-RPC -> رد dict أو None للإشعارات."""
        if not isinstance(request, dict):
            return {"jsonrpc": "2.0", "id": None,
                    "error": {"code": -32600,
                              "message": "طلب مش كائن JSON"}}
        method = request.get("method", "")
        if not isinstance(method, str):
            return {"jsonrpc": "2.0", "id": None,
                    "error": {"code": -32600,
                              "message": "method لازم يكون نص"}}
        req_id = request.get("id")
        if isinstance(req_id, (dict, list)):
            req_id = None
        params = _dict(request.get("params"))

        def result(value):
            return {"jsonrpc": "2.0", "id": req_id, "result": value}

        def error(code, message):
            return {"jsonrpc": "2.0", "id": req_id,
                    "error": {"code": code, "message": message}}

        if method == "initialize":
            client = params.get("protocolVersion")
            protocol = client if client in SUPPORTED_PROTOCOLS \
                else SUPPORTED_PROTOCOLS[0]
            self.initialized = True
            return result({
                "protocolVersion": protocol,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"listChanged": False,
                                  "subscribe": False},
                    "prompts": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME,
                               "version": _version()},
                "instructions": "أدوات سهل قراءة بس ومحصورة في "
                                "جذر الخادم: " + self.root})
        if method.startswith("notifications/"):
            return None
        if method == "ping":
            return result({})
        if method == "tools/list":
            return result({"tools": self.public_tools()})
        if method == "tools/call":
            name = params.get("name", "")
            args = _dict(params.get("arguments"))
            tool = next((t for t in self.tools() if t[0] == name),
                        None)
            if tool is None:
                return error(-32602, f"أداة مش معروفة: {name}")
            try:
                value = tool[3](args)
                return result({
                    "content": [{"type": "text", "text": json.dumps(
                        value, ensure_ascii=False, indent=1)}],
                    "structuredContent": value, "isError": False})
            except Exception as exc:
                return result({
                    "content": [{"type": "text",
                                 "text": f"خطأ: {exc}"}],
                    "isError": True})
        if method == "resources/list":
            return result({"resources": self.resources()})
        if method == "resources/read":
            try:
                return result(self.read_resource(params.get("uri")))
            except ValueError as exc:
                return error(-32002, str(exc))
        if method == "prompts/list":
            return result({"prompts": self.prompts()})
        if method == "prompts/get":
            try:
                return result(self.get_prompt(
                    params.get("name"), params.get("arguments")))
            except ValueError as exc:
                return error(-32602, str(exc))
        if req_id is None:
            return None
        return error(-32601, f"طريقة مش معروفة: {method}")

    def serve(self, stdin=None, stdout=None):
        stdin = stdin or sys.stdin
        stdout = stdout or sys.stdout
        print(f"[sahl-mcp] {SERVER_NAME} {_version()} جاهز، "
              f"الجذر: {self.root} (قراءة بس)",
              file=sys.stderr, flush=True)
        while True:
            line = stdin.readline(MAX_REQUEST_CHARS + 2)
            if not line:
                break
            if len(line) > MAX_REQUEST_CHARS + 1:
                while line and not line.endswith("\n"):
                    line = stdin.readline(MAX_REQUEST_CHARS + 2)
                response = {"jsonrpc": "2.0", "id": None,
                            "error": {"code": -32600,
                                      "message": "طلب MCP أكبر من الحد 1MB"}}
                print(json.dumps(response, ensure_ascii=False),
                      file=stdout, flush=True)
                continue
            line = line.strip()
            if not line:
                continue
            try:
                request = json.loads(line)
            except json.JSONDecodeError as exc:
                response = {"jsonrpc": "2.0", "id": None,
                            "error": {"code": -32700,
                                      "message": f"JSON غلط: {exc}"}}
            else:
                try:
                    response = self.handle(request)
                except Exception as exc:  # طلب واحد مايقتلش الخادم
                    response = {"jsonrpc": "2.0", "id": None,
                                "error": {"code": -32603,
                                          "message": f"خطأ داخلي: {exc}"}}
            if response is not None:
                print(json.dumps(response, ensure_ascii=False),
                      file=stdout, flush=True)


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(
        prog="sahlc mcp",
        description="خادم MCP حي لسهل فوق stdio (أدوات قراءة بس)")
    parser.add_argument("--root", default=None,
                        help="مجلد الجذر المسموح (الافتراضي الحالي)")
    args = parser.parse_args(argv)
    McpServer(root=args.root).serve()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
