"""أدوات تصحيح سهل: مصحح (debugger) ومحلل أداء (profiler) وتغطية اختبارات.

التلاتة بيشتغلوا على خطاف تتبع المفسر (Interpreter(trace=...)):
حدث «stmt» قبل كل جملة و«call»/«return» حول جسم كل دالة مستخدم،
والمحمل بيقول كل جملة جاية من أي ملف (MergedProgram.stmt_files)
عشان نقاط التوقف والتغطية تبقى لكل ملف مش بس رقم سطر.

حدود صريحة: التصحيح والتحليل على المفسر بس (مش APK)، والدوال
المدمجة مابتتحسبش في المحلل (دوال المستخدم وطرقه بس)، ونقطة توقف
في مهمة غير متزامنة بتوقف خيط المهمة وهي بتقرأ الأوامر.
"""
import io
import os
import threading
import time
from collections import Counter, defaultdict

from .ast_utils import child_blocks, stmt_exprs, stmt_line, walk_exprs
from .errors import SahlError
from .interpreter import Interpreter
from .tools import discover_tests


class _TraceBase:
    """ربط مشترك: id(stmt) -> ملف، ونص كل ملف لعرض الأسطر."""

    def __init__(self):
        self.stmt_files = {}
        self.sources = {}
        self.entry = None
        self._last_file = None

    def bind_program(self, program):
        self.stmt_files = getattr(program, "stmt_files", {}) or {}
        self.sources = getattr(program, "sources", {}) or {}
        self.entry = getattr(program, "entry", None)

    def file_of(self, stmt):
        return self.stmt_files.get(id(stmt)) or self._last_file \
            or self.entry or "<source>"

    def source_line(self, filename, line):
        source = self.sources.get(filename)
        if source is None and filename and os.path.isfile(filename):
            try:
                source = open(filename, encoding="utf-8").read()
                self.sources[filename] = source
            except OSError:
                source = None
        if not source or not line:
            return ""
        lines = source.split("\n")
        return lines[line - 1].strip() if 1 <= line <= len(lines) else ""


def _visible_vars(env, interp=None):
    """متغيرات المستخدم في النطاق وسلسلته (الأقرب يكسب)، من غير مدمجات."""
    seen, out = set(), {}
    scope = env
    while scope is not None:
        for name, value in scope.vars.items():
            if name in seen or name.startswith("__"):
                continue
            seen.add(name)
            if isinstance(value, tuple) and value and value[0] == "builtin":
                continue
            out[name] = value
        scope = scope.parent
    return out


def _format_value(value, interp=None):
    if interp is not None:
        try:
            return interp.fmt(value)
        except Exception:
            pass
    return repr(value)


# ---------------- المصحح ----------------

class DebuggerQuit(Exception):
    """المستخدم طلب خروج من المصحح (quit) — بيوقف البرنامج."""


_HELP = """أوامر المصحح:
  step / s / خطوة        تنفيذ جملة واحدة (دخول الدوال)
  next / n / التالي      تنفيذ جملة من غير دخول دالة
  continue / c / كمل     استمرار لحد نقطة التوقف الجاية
  break / b <سطر>        إضافة نقطة توقف
  print / p [اسم|تعبير]  طباعة قيمة (من غير اسم = كل المتغيرات)
  vars / v / متغيرات     متغيرات النطاق الحالي
  backtrace / bt / مكدس  مكدس النداء
  list / l               الأسطر حوالين السطر الحالي
  quit / q / خروج        إنهاء البرنامج والمصحح
  help / مساعدة          القائمة دي"""


class SahlDebugger(_TraceBase):
    """مصحح تفاعلي بنقاط توقف بالسطر.

    breakpoints: أرقام أسطر (في ملف الدخول) أو (ملف، سطر) لملف
    مستورد. stdin/stdout
    قابلين للحقن للاختبار؛ مخرجات البرنامج نفسه في program_out
    (افتراضياً نفس stdout). EOF على stdin = استمرار لحد النهاية
    من غير تعليق. pauses بتسجل [(ملف، سطر)] لكل توقف.
    """

    def __init__(self, breakpoints=None, stdin=None, stdout=None,
                 program_out=None, step=False):
        super().__init__()
        self.breakpoints = set()
        for bp in breakpoints or []:
            self.add_breakpoint(bp)
        self.stdin = stdin
        self.stdout = stdout
        self.program_out = program_out if program_out is not None else stdout
        self.step_mode = bool(step)
        self._next_depth = None
        self.frames = []            # [{name, line, file, env}]
        self.pauses = []
        self.current = None         # (file, line, env, interp)
        self._bp_suppress = None    # (file, line) متوقف عنده حالياً
        self._commands = None       # iterator كسول من stdin

    # -- إعداد --
    def add_breakpoint(self, bp):
        if isinstance(bp, (tuple, list)):
            self.breakpoints.add((str(bp[0]), int(bp[1])))
        else:
            self.breakpoints.add(int(bp))
        return bp

    def _is_breakpoint(self, filename, line):
        if line in self.breakpoints and \
                (self.entry is None or filename == self.entry):
            return True
        base = os.path.basename(filename or "")
        return any(isinstance(bp, tuple) and bp[1] == line
                   and (bp[0] == filename or bp[0] == base
                        or filename.endswith(os.sep + bp[0]))
                   for bp in self.breakpoints)

    def _write(self, text=""):
        out = self.stdout
        if out is None:
            print(text)
        else:
            out.write(text + "\n")

    def _read_command(self):
        if self._commands is None:
            source = self.stdin
            if source is None:
                import sys
                source = sys.stdin
            self._commands = iter(source)
        try:
            return next(self._commands)
        except StopIteration:
            return None

    # -- أحداث التتبع --
    def __call__(self, event):
        kind = event["kind"]
        if kind == "call":
            self.frames.append({"name": event["name"],
                                "line": event["line"],
                                "file": self._last_file,
                                "env": event["env"]})
            return
        if kind == "return":
            if self.frames:
                self.frames.pop()
            return
        if kind != "stmt":
            return
        filename = self.file_of(event["stmt"])
        self._last_file = filename
        line = event["line"]
        if line is None:
            return
        key = (filename, line)
        # كبت مرة واحدة لجملة متداخلة على نفس السطر (لو { اطبع } في
        # سطر واحد) — لكن نفس الجملة في لفة حلقة جديدة توقف من جديد
        suppressed = False
        if self._bp_suppress is not None:
            if key != self._bp_suppress[:2]:
                self._bp_suppress = None
            elif id(event["stmt"]) != self._bp_suppress[2]:
                suppressed = True
                self._bp_suppress = None
        pause = self.step_mode
        if self._next_depth is not None and \
                len(self.frames) <= self._next_depth:
            pause = True
        if not pause and not suppressed and \
                self._is_breakpoint(filename, line):
            pause = True
        if pause:
            self.step_mode = False
            self._next_depth = None
            self._bp_suppress = (filename, line, id(event["stmt"]))
            self.current = (filename, line, event["env"], event["interp"])
            self.pauses.append(key)
            self._pause_loop()

    # -- حلقة الأوامر عند التوقف --
    def _pause_loop(self):
        filename, line, env, interp = self.current
        where = os.path.basename(filename or "?")
        self._write(f"توقف عند {where}:{line}  "
                    f"{self.source_line(filename, line)}")
        while True:
            if self.stdout is not None:
                self.stdout.write("(sahl-debug) ")
                flush = getattr(self.stdout, "flush", None)
                if flush:
                    flush()
            raw = self._read_command()
            if raw is None:          # EOF: كمل للنهاية
                return
            parts = raw.strip().split(None, 1)
            if not parts:
                continue
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""
            if cmd in ("step", "s", "خطوة"):
                self.step_mode = True
                return
            if cmd in ("next", "n", "التالي"):
                self._next_depth = len(self.frames)
                return
            if cmd in ("continue", "c", "cont", "كمل", "استمرار"):
                return
            if cmd in ("quit", "q", "exit", "خروج"):
                raise DebuggerQuit()
            if cmd in ("break", "b", "نقطة"):
                try:
                    self.add_breakpoint((filename, int(arg)))
                    self._write(f"نقطة توقف عند سطر {arg} في "
                                f"{os.path.basename(filename or '?')}")
                except ValueError:
                    self._write("استخدم: break <رقم سطر>")
                continue
            if cmd in ("vars", "v", "متغيرات") or \
                    (cmd in ("print", "p", "اطبع") and not arg):
                self._write(self.format_vars())
                continue
            if cmd in ("print", "p", "اطبع"):
                self._write(self.format_print(arg))
                continue
            if cmd in ("backtrace", "bt", "مكدس", "where"):
                self._write(self.format_backtrace())
                continue
            if cmd in ("list", "l", "قائمة"):
                self._write(self.format_list())
                continue
            if cmd in ("help", "h", "مساعدة", "?"):
                self._write(_HELP)
                continue
            self._write(f"أمر مش معروف: {cmd} — اكتب help")

    # -- تنسيق قابل للاختبار --
    def format_vars(self):
        _file, _line, env, interp = self.current
        values = _visible_vars(env, interp)
        if not values:
            return "(مفيش متغيرات في النطاق ده)"
        return "\n".join(f"{name} = {_format_value(values[name], interp)}"
                         for name in sorted(values))

    def format_print(self, expr):
        _file, _line, env, interp = self.current
        values = _visible_vars(env, interp)
        if expr in values:
            return f"{expr} = {_format_value(values[expr], interp)}"
        # تعبير كامل: يتحلل كقيمة تعيين ويتقيم في النطاق الحالي
        try:
            from .lexer import tokenize
            from .parser import Parser
            stmt = Parser(tokenize(f"متغير __debug_expr = ({expr})")).parse()[0]
            value = interp.eval(stmt[2], env)
            return f"{expr} = {_format_value(value, interp)}"
        except Exception as e:
            return f"مش قادر أقيم «{expr}»: {e}"

    def format_backtrace(self):
        filename, line, _env, _interp = self.current
        lines = [f"#0 {os.path.basename(filename or '?')}:{line}  "
                 f"{self.source_line(filename, line)}"]
        for idx, frame in enumerate(reversed(self.frames), 1):
            where = os.path.basename(frame["file"] or "?")
            lines.append(f"#{idx} في دالة «{frame['name']}» "
                         f"(نداء من {where}:{frame['line']})")
        if not self.frames:
            lines.append("(المستوى الأعلى — مفيش دوال شغالة)")
        return "\n".join(lines)

    def format_list(self, radius=3):
        filename, line, _env, _interp = self.current
        source = self.sources.get(filename, "")
        lines = source.split("\n")
        out = []
        for num in range(max(1, line - radius),
                         min(len(lines), line + radius) + 1):
            mark = "->" if num == line else "  "
            out.append(f"{mark} {num}: {lines[num - 1]}")
        return "\n".join(out)

    # -- تشغيل --
    def run_file(self, path):
        Interpreter(out=self.program_out, trace=self).run_file(path)

    def run_source(self, source, base_dir=None, filename=None):
        Interpreter(out=self.program_out, trace=self).run(
            source, base_dir=base_dir, filename=filename)


def debug_file(path, breakpoints=None, stdin=None, stdout=None, step=False):
    """يشغل ملف/مشروع تحت المصحح. quit بيرجع False، الإكمال True."""
    debugger = SahlDebugger(breakpoints=breakpoints, stdin=stdin,
                            stdout=stdout, step=step)
    try:
        debugger.run_file(path)
        return True
    except DebuggerQuit:
        return False


# ---------------- محلل الأداء ----------------

class SahlProfiler(_TraceBase):
    """عدّادات نداء/زمن للدوال ونقاط سخونة الأسطر (عدد + زمن تقريبي).

    زمن السطر = الوقت بين حدث الجملة والحدث اللي بعده، منسوب
    للسطر الحالي (تقريبي بطبيعته في مفسر). زمن الدالة كلي وذاتي
    (من غير الدوال اللي نادتها). آمن مع خيوط المهام غير المتزامنة.
    """

    def __init__(self):
        super().__init__()
        self.functions = {}         # name -> {calls, total, self}
        self.line_counts = Counter()
        self.line_times = defaultdict(float)
        self._stacks = defaultdict(list)   # thread id -> frames
        self._last = {}             # thread id -> (key, timestamp)
        self._lock = threading.Lock()
        self.started = None
        self.finished = None

    def __call__(self, event):
        now = time.perf_counter()
        tid = threading.get_ident()
        with self._lock:
            if self.started is None:
                self.started = now
            kind = event["kind"]
            if kind == "stmt":
                filename = self.file_of(event["stmt"])
                self._last_file = filename
                line = event["line"]
                if line is not None:
                    key = (filename, line)
                    self._charge_line(tid, now)
                    self.line_counts[key] += 1
                    self._last[tid] = (key, now)
            elif kind == "call":
                stats = self.functions.setdefault(
                    event["name"], {"calls": 0, "total": 0.0, "self": 0.0})
                stats["calls"] += 1
                self._stacks[tid].append(
                    {"name": event["name"], "start": now, "child": 0.0})
            elif kind == "return":
                stack = self._stacks.get(tid) or []
                if stack:
                    frame = stack.pop()
                    elapsed = now - frame["start"]
                    stats = self.functions[frame["name"]]
                    stats["total"] += elapsed
                    stats["self"] += max(0.0, elapsed - frame["child"])
                    if stack:
                        stack[-1]["child"] += elapsed

    def _charge_line(self, tid, now):
        last = self._last.pop(tid, None)
        if last is not None:
            self.line_times[last[0]] += now - last[1]

    def finish(self):
        now = time.perf_counter()
        with self._lock:
            for tid in list(self._last):
                self._charge_line(tid, now)
            self.finished = now

    def report(self, top=20):
        functions = sorted(
            ({"name": name, "calls": s["calls"],
              "total_ms": round(s["total"] * 1000, 3),
              "self_ms": round(s["self"] * 1000, 3)}
             for name, s in self.functions.items()),
            key=lambda f: (-f["total_ms"], -f["calls"], f["name"]))
        lines = sorted(
            ({"file": filename, "line": line, "count": count,
              "time_ms": round(self.line_times.get((filename, line), 0.0)
                               * 1000, 3),
              "source": self.source_line(filename, line)}
             for (filename, line), count in self.line_counts.items()),
            key=lambda entry: (-entry["count"], -entry["time_ms"],
                               entry["file"], entry["line"]))
        total_ms = 0.0
        if self.started is not None:
            end = self.finished or time.perf_counter()
            total_ms = round((end - self.started) * 1000, 3)
        return {"functions": functions[:top] if top else functions,
                "lines": lines[:top] if top else lines,
                "total_ms": total_ms,
                "statements": sum(self.line_counts.values())}


def profile_file(path, top=20):
    """يشغل ملف/مشروع تحت المحلل؛ مخرجات البرنامج ترجع في output."""
    out = io.StringIO()
    profiler = SahlProfiler()
    try:
        Interpreter(out=out, trace=profiler).run_file(path)
    finally:
        profiler.finish()
    report = profiler.report(top=top)
    report["output"] = out.getvalue()
    return report


def profile_source(source, top=20, base_dir=None, filename=None):
    out = io.StringIO()
    profiler = SahlProfiler()
    try:
        Interpreter(out=out, trace=profiler).run(
            source, base_dir=base_dir, filename=filename)
    finally:
        profiler.finish()
    report = profiler.report(top=top)
    report["output"] = out.getvalue()
    return report


def format_profile(report):
    lines = [f"الملف الشخصي (profile): {report['statements']} جملة "
             f"في {report['total_ms']}ms", "", "الدوال (نداءات/كلي/ذاتي):"]
    if report["functions"]:
        for fn in report["functions"]:
            lines.append(f"  {fn['name']}: {fn['calls']} نداء، "
                         f"{fn['total_ms']}ms كلي، {fn['self_ms']}ms ذاتي")
    else:
        lines.append("  (مفيش دوال مستخدم اتنادت)")
    lines += ["", "أسطر سخنة (عدد التنفيذ/زمن تقريبي):"]
    for entry in report["lines"]:
        lines.append(f"  {os.path.basename(entry['file'])}:{entry['line']} "
                     f"×{entry['count']} ({entry['time_ms']}ms)  "
                     f"{entry['source']}")
    return "\n".join(lines)


# ---------------- تغطية الاختبارات ----------------

# كتل معالج حدث: جسمها مابيتنفذش في المفسر (زر/حوار) فمش قابل للتغطية هنا
_HANDLER_KINDS = ("button", "dialog", "confirm", "chip", "listitem")


def executable_lines(stmts, stmt_files):
    """{(ملف، سطر)} للجمل القابلة للتنفيذ فعلاً في المفسر.

    أعضاء الصنف نفسهم (تعريف طريقة/حقل) مابيتنفذوش كجمل، لكن
    أجسام الطرق قابلة. أجسام معالجات الواجهة مستبعدة (بتشتغل
    بضغطة على الجهاز، مش في المفسر).
    """
    out = set()

    def visit_block(block):
        for stmt in block or []:
            visit(stmt)

    def visit_class_body(body):
        for member in body:
            if member[0] == "fun":
                visit_block(member[3])
            elif member[0] == "class":
                visit_class_body(member[2])

    def visit(stmt):
        if not isinstance(stmt, tuple) or not stmt:
            return
        filename = stmt_files.get(id(stmt))
        line = stmt_line(stmt)
        if filename and line:
            out.add((filename, line))
        kind = stmt[0]
        if kind == "class":
            visit_class_body(stmt[2])
            return
        if kind not in _HANDLER_KINDS:
            for block in child_blocks(stmt):
                visit_block(block)
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] == "lambda":
                    visit_block(node[2])
                elif node[0] == "scope_expr":
                    visit_block(node[1])

    visit_block(stmts)
    return out


class _CoverageTracer(_TraceBase):
    def __init__(self):
        super().__init__()
        self.covered = set()
        self.executable = set()
        self._lock = threading.Lock()

    def bind_program(self, program):
        super().bind_program(program)
        with self._lock:
            self.executable |= executable_lines(
                program.stmts, self.stmt_files)

    def __call__(self, event):
        if event["kind"] != "stmt" or event["line"] is None:
            return
        with self._lock:
            self.covered.add((self.file_of(event["stmt"]), event["line"]))


def _project_source_files(target):
    """ملفات مصدر المشروع (src/ وlibs/) حتى لو اختبار ماستوردهاش."""
    out = []
    for sub in ("src", "libs"):
        root = os.path.join(target, sub)
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs
                             if d not in ("build", "__pycache__"))
            for fn in sorted(files):
                if fn.endswith(".sahl"):
                    out.append(os.path.join(dirpath, fn))
    return out


def coverage_target(target):
    """يشغل tests/*.sahl تحت متتبع تغطية ويرجع تقريراً لكل ملف.

    الملفات المقاسة: اللي الاختبارات استوردتها + src/ وlibs/ في
    المشروع (اللي ماتلمسش يظهر 0%). ملفات tests/ نفسها مستبعدة،
    إلا لو مفيش غيرها (هدف ملف واحد) فتتقاس هي.
    """
    from .project import load_program
    tests = discover_tests(target)
    if not tests:
        raise SahlError(
            "مفيش اختبارات: حط ملفات .sahl في tests/ في المشروع")
    tracer = _CoverageTracer()
    results = []
    for path in tests:
        out = io.StringIO()
        try:
            Interpreter(out=out, trace=tracer).run_file(path)
            results.append({"file": path, "ok": True,
                            "output": out.getvalue(), "error": None})
        except Exception as e:      # اختبار فاشل: التغطية لسه تتحسب
            results.append({"file": path, "ok": False,
                            "output": out.getvalue(), "error": str(e)})
    executable = set(tracer.executable)
    if os.path.isdir(target):
        for path in _project_source_files(target):
            if any(key[0] == os.path.abspath(path) for key in executable):
                continue
            try:
                program = load_program(path)
            except SahlError:
                continue
            executable |= executable_lines(program.stmts,
                                           program.stmt_files)
    tests_dir = os.path.abspath(os.path.join(target, "tests")) \
        if os.path.isdir(target) else None

    def is_test_file(filename):
        return tests_dir and os.path.abspath(filename).startswith(
            tests_dir + os.sep)

    measured = {key for key in executable if not is_test_file(key[0])}
    if not measured:
        measured = executable
    per_file = {}
    for filename, line in sorted(measured):
        entry = per_file.setdefault(filename, {"file": filename,
                                               "executable": [],
                                               "covered": []})
        entry["executable"].append(line)
        if (filename, line) in tracer.covered:
            entry["covered"].append(line)
    files = []
    total_exec = total_cov = 0
    for filename in sorted(per_file):
        entry = per_file[filename]
        missing = sorted(set(entry["executable"]) - set(entry["covered"]))
        percent = round(100.0 * len(entry["covered"])
                        / len(entry["executable"]), 1) \
            if entry["executable"] else 100.0
        files.append({"file": filename,
                      "executable": sorted(entry["executable"]),
                      "covered": sorted(entry["covered"]),
                      "missing": missing, "percent": percent})
        total_exec += len(entry["executable"])
        total_cov += len(entry["covered"])
    return {"tests": results, "files": files,
            "percent": round(100.0 * total_cov / total_exec, 1)
            if total_exec else 100.0,
            "covered": total_cov, "executable": total_exec}


def format_coverage(report, base=None):
    lines = []
    for result in report["tests"]:
        mark = "✓" if result["ok"] else "✗"
        lines.append(f"  {mark} {os.path.basename(result['file'])}"
                     + ("" if result["ok"] else f": {result['error']}"))
    lines.append("")
    for entry in report["files"]:
        name = os.path.relpath(entry["file"], base) if base \
            else os.path.basename(entry["file"])
        missing = "، ".join(str(n) for n in entry["missing"]) or "—"
        lines.append(f"  {name}: {entry['percent']}% "
                     f"({len(entry['covered'])}/{len(entry['executable'])}) "
                     f"أسطر فايتة: {missing}")
    lines.append(f"التغطية الكلية: {report['percent']}% "
                 f"({report['covered']}/{report['executable']} سطر)")
    return "\n".join(lines)
