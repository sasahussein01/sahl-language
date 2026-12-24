"""REPL سهل التفاعلي: بيئة ثابتة، إدخال متعدد الأسطر، أوامر :help.

    python3 sahlc.py repl

- المتغيرات والدوال والمكتبات المستوردة بتفضل عايشة بين الأسطر.
- الكتلة المفتوحة (قوس { أو ( أو [ أو نص مش مقفول) بتكمل في
  الأسطر اللي بعدها لحد ما تتقفل.
- التعبير لوحده (1 + 2) بيطبع نتيجته.
- أوامر: :help / :مساعدة، :exit / :خروج، :vars / :متغيرات،
  :clear / :امسح (تصفير البيئة).
"""
import sys

from . import __version__
from .errors import SahlError
from .interpreter import Interpreter

HELP = """أوامر الـREPL:
  :help أو :مساعدة    عرض المساعدة دي
  :exit أو :خروج      الخروج (أو خروج / exit / Ctrl+D)
  :vars أو :متغيرات   المتغيرات والدوال المعرفة لحد دلوقتي
  :clear أو :امسح     تصفير البيئة والبدء من جديد
  :history أو :سجل    أوامر الجلسة اللي فاتت مرقمة
  :type تعبير         نوع قيمة التعبير (:نوع)
  :doc اسم            توثيق دالة/كلمة (:توثيق)
  :complete بادئة     أسماء تبدأ بالبادئة دي (:اكمل)
  :load ملف.sahl      تنفيذ ملف في نفس البيئة (:حمل)
  :save ملف.sahl      حفظ سجل الجلسة كملف سهل (:احفظ)
  :time كود           تنفيذ الكود وقياس زمنه بالملي ثانية (:وقت)
  :cancel أو :الغاء   إلغاء كتلة متعددة الأسطر لسه ما اتنفذتش
اكتب كود سهل عادي: متغير س = 5 ثم اطبع س * 2
آخر نتيجة تعبير محفوظة في _ وفي «النتيجة».
الكتل متعددة الأسطر بتكمل تلقائياً لحد قفل القوس أو نهاية عامل:
  دالة ضعف(ن) {
      رجع ن * 2
  }
واستورد المكتبات عادي: استورد جيسون"""

_EXIT = (":exit", ":quit", ":خروج", "خروج", "exit", "quit")
_HELP = (":help", ":مساعدة", ":?", "مساعدة")
_VARS = (":vars", ":متغيرات")
_CLEAR = (":clear", ":امسح", ":مسح")
_HISTORY = (":history", ":سجل")
_CANCEL = (":cancel", ":الغاء", ":إلغاء")
_ARG_COMMANDS = {
    ":type": "type", ":نوع": "type",
    ":doc": "doc", ":توثيق": "doc",
    ":complete": "complete", ":اكمل": "complete", ":أكمل": "complete",
    ":load": "load", ":حمل": "load",
    ":save": "save", ":احفظ": "save",
    ":time": "time", ":وقت": "time",
}


def _balance(source):
    """عمق الأقواس المفتوحة بره النصوص والتعليقات؛ None لو نص مفتوح."""
    depth, quote, i, n = 0, None, 0, len(source)
    while i < n:
        c = source[i]
        if quote:
            if c == "\\" and len(quote) == 1:
                i += 2
                continue
            if source[i:i + len(quote)] == quote:
                i += len(quote)
                quote = None
                continue
        elif c in "\"'" and source[i:i + 3] == c * 3:
            quote = c * 3
            i += 3
            continue
        elif c in "\"'":
            quote = c
        elif c == "#":
            while i < n and source[i] != "\n":
                i += 1
            continue
        elif c in "{[(":
            depth += 1
        elif c in "}])":
            depth -= 1
        i += 1
    return None if quote else depth


_TRAILING_OPS = ("+", "-", "*", "/", "%", "=", "<", ">", "&", "|", "^",
                 ",", "،", "?", ":", ".", "و", "أو", "او")


def is_complete(source):
    """الكود جاهز للتنفيذ؟ (مفيش قوس/نص/عامل مفتوح مستني تكملة)"""
    balance = _balance(source)
    if balance is None or balance > 0:
        return False
    stripped = source.rstrip()
    # تعليق أخير مش عامل: شيله قبل فحص النهاية
    last_line = stripped.rsplit("\n", 1)[-1]
    if "#" in last_line:
        stripped = stripped[:stripped.rfind("#")].rstrip()
    if not stripped:
        return True
    if stripped.endswith(("**", "//", "==", "!=", "<=", ">=", "+=", "-=",
                          "*=", "/=", "%=", "&&", "||", "?.", "?:",
                          "..", "..<", "->")):
        return False
    last_word = stripped.rsplit(None, 1)[-1]
    return not (stripped[-1] in _TRAILING_OPS[:-3]
                or last_word in _TRAILING_OPS[-3:])


class SahlRepl:
    """جلسة REPL واحدة ببيئة ثابتة. feed() بتاخد سطر وترجع نص الإخراج.

    out: وجهة طباعة كود سهل (اطبع). لو None بيتلقط في feed ويرجع
    مع النتيجة — ده اللي الاختبارات والواجهات بتستخدمه.
    """

    def __init__(self, out=None):
        self._capture = out is None
        if self._capture:
            import io
            self._buf = io.StringIO()
            out = self._buf
        self.out = out
        self.interp = Interpreter(out=out)
        self._initial = set(self.interp.globals.vars)
        # أسماء مكتبات استوردها المستخدم صراحة: من موجة BP أسماء
        # المكتبة القياسية كلها في المقدمة من البداية، ففرق
        # globals عن _initial مابقاش يبين الاستيراد — بنتتبعه هنا
        # عشان :vars/user_names يبينوا اللي استورده فعلاً بس،
        # من غير ما نغرق القائمة بمئات أسماء المقدمة.
        self._imported = set()
        self.buffer = ""
        self.done = False
        self.history = []           # أسطر/كتل اتنفذت في الجلسة
        self.last_value = None

    @property
    def prompt(self):
        return "...> " if self.buffer else "سهل> "

    def _drain(self):
        if not self._capture:
            return ""
        text = self._buf.getvalue()
        self._buf.truncate(0)
        self._buf.seek(0)
        return text

    def user_names(self):
        """أسماء عرفها المستخدم في الجلسة (مش المدمجات).

        بتشمل أسماء المكتبات اللي استوردها صراحة حتى لو كانت
        موجودة أصلاً في مقدمة المكتبة القياسية (موجة BP)."""
        names = {n for n in self.interp.globals.vars
                 if n not in self._initial}
        names |= self._imported & set(self.interp.globals.vars)
        return sorted(names)

    def _track_imports(self, source):
        """يسجل أسماء «استورد مكتبة» في المصدر المنفذ بنجاح."""
        from .lexer import tokenize
        from .parser import Parser
        from .stdlib_registry import canonical_module
        try:
            stmts = Parser(tokenize(source)).parse()
        except Exception:
            return
        for stmt in stmts:
            if stmt[0] == "import":
                mod = canonical_module(stmt[1])
                self._imported.update(
                    self.interp.modules.get(mod, ()))
                if mod == "رياضيات":
                    self._imported.update(("باي", "أويلر"))

    def completions(self, prefix=""):
        """أسماء معروفة تبدأ بالبادئة (لـTab في الطرفية و:complete)."""
        from .tools import completion_items
        names = {item["label"] for item in completion_items("")}
        names.update(self.interp.globals.vars)
        names.update(_EXIT + _HELP + _VARS + _CLEAR + _HISTORY
                     + tuple(_ARG_COMMANDS))
        return sorted(n for n in names if n.startswith(prefix))

    def _command(self, stripped):
        """أوامر :history/:type/:doc/:complete/:load/:save/:time.

        يرجع نص الإخراج، أو None لو السطر مش أمر من دول.
        """
        if stripped in _HISTORY:
            if not self.history:
                return "لسه مفيش سجل في الجلسة دي\n"
            return "".join(f"{i}: {entry}\n" for i, entry
                           in enumerate(self.history, 1))
        head, _, arg = stripped.partition(" ")
        kind = _ARG_COMMANDS.get(head)
        if kind is None:
            return None
        arg = arg.strip()
        if kind == "type":
            if not arg:
                return "الاستخدام: :type تعبير\n"
            out = self._execute(arg, echo_type=True)
            return out
        if kind == "doc":
            from .tools import hover_doc
            doc = hover_doc(arg) if arg else None
            return (f"{arg}: {doc}\n" if doc else
                    f"مفيش توثيق معروف لـ«{arg}» — جرّب :complete {arg}\n")
        if kind == "complete":
            found = self.completions(arg)
            if not found:
                return f"مفيش أسماء تبدأ بـ«{arg}»\n"
            shown = found[:60]
            text = "  ".join(shown) + "\n"
            if len(found) > len(shown):
                text += f"… و{len(found) - len(shown)} اسم تاني\n"
            return text
        if kind == "load":
            if not arg:
                return "الاستخدام: :load ملف.sahl\n"
            try:
                with open(arg, encoding="utf-8") as f:
                    source = f.read()
            except OSError as e:
                return f"خطأ: مش قادر أقرا {arg}: {e.strerror or e}\n"
            self.history.append(source.rstrip("\n"))
            return self._execute(source, record=False)
        if kind == "save":
            if not arg:
                return "الاستخدام: :save ملف.sahl\n"
            try:
                with open(arg, "w", encoding="utf-8") as f:
                    f.write("# جلسة سهل REPL\n")
                    for entry in self.history:
                        f.write(entry + "\n")
            except OSError as e:
                return f"خطأ: مش قادر أكتب {arg}: {e.strerror or e}\n"
            return f"اتحفظ {len(self.history)} إدخال في {arg}\n"
        if kind == "time":
            if not arg:
                return "الاستخدام: :time كود\n"
            import time as _time
            started = _time.perf_counter()
            out = self._execute(arg)
            ms = (_time.perf_counter() - started) * 1000
            return out + f"الزمن: {ms:.1f} ملي ثانية\n"
        return None

    def feed(self, line):
        """سطر إدخال واحد -> نص يتعرض (ممكن فاضي أثناء التكملة)."""
        stripped = line.strip()
        if stripped in _CANCEL:
            if self.buffer:
                self.buffer = ""
                return "اتلغت الكتلة اللي كانت بتتكتب\n"
            return "مفيش كتلة بتتكتب عشان تتلغي\n"
        if not self.buffer:
            command_out = self._command(stripped)
            if command_out is not None:
                return command_out
        if not self.buffer and stripped in _EXIT:
            self.done = True
            return ""
        if not self.buffer and stripped in _HELP:
            return HELP + "\n"
        if not self.buffer and stripped in _VARS:
            names = self.user_names()
            if not names:
                return "لسه مفيش متغيرات معرفة في الجلسة دي\n"
            lines = []
            for name in names:
                raw = self.interp.globals.vars[name]
                if isinstance(raw, tuple) and raw[:1] == ("builtin",):
                    value = "<دالة مدمجة/مكتبة>"
                else:
                    try:
                        value = self.interp.fmt(raw)
                    except Exception:
                        value = "؟"
                lines.append(f"  {name} = {value}")
            return "\n".join(lines) + "\n"
        if not self.buffer and stripped in _CLEAR:
            self.interp = Interpreter(out=self.out)
            self._initial = set(self.interp.globals.vars)
            self._imported = set()
            return "اتصفرت البيئة — بداية جديدة\n"
        if not self.buffer and not stripped:
            return ""
        self.buffer = f"{self.buffer}\n{line}" if self.buffer else line
        if not is_complete(self.buffer):
            return ""  # مستني تكملة الكتلة
        source, self.buffer = self.buffer, ""
        return self._execute(source)

    def _execute(self, source, record=True, echo_type=False):
        if record and source.strip():
            self.history.append(source)
        try:
            echo = self._try_echo(source, echo_type=echo_type)
            if echo is None:
                self.interp.run(source)
                self._track_imports(source)
        except SahlError as e:
            where = f" (سطر {e.line})" if e.line else ""
            return self._drain() + f"خطأ{where}: {e.msg}\n"
        except Exception as e:  # الجلسة ماتقعش أبداً بسبب سطر
            return self._drain() + f"خطأ: {type(e).__name__}: {e}\n"
        out = self._drain()
        if echo:
            out += echo + "\n"
        return out

    def _try_echo(self, source, echo_type=False):
        """تعبير واحد لوحده -> نص نتيجته؛ غير كده None (تنفيذ عادي).

        بيتنفذ مرة واحدة بس عن طريق eval مباشرة، فالآثار الجانبية
        (استدعاء دالة بتطبع) بتحصل مرة واحدة.
        """
        from .lexer import tokenize
        from .parser import Parser
        try:
            stmts = Parser(tokenize(source)).parse()
        except (SahlError, RecursionError):
            # خلي run() يرمي الخطأ بصيغته الكاملة (التداخل العميق
            # بيتحول هناك لرسالة عربية بدل RecursionError خام)
            return None
        if len(stmts) != 1 or stmts[0][0] != "expr":
            return None
        value = self.interp.eval(stmts[0][1], self.interp.globals)
        self.last_value = value
        self.interp.globals.vars["_"] = value
        self.interp.globals.vars["النتيجة"] = value
        if echo_type:
            type_fn = self.interp.globals.vars.get("نوع")
            try:
                kind = type_fn[1]([value], None) \
                    if isinstance(type_fn, tuple) else type(value).__name__
            except Exception:
                kind = type(value).__name__
            return f"{self.interp.fmt(value)} : {kind}"
        if value is None:
            return ""
        return self.interp.fmt(value)


def _save_readline_history(readline, path):
    try:
        readline.set_history_length(500)
        readline.write_history_file(path)
    except OSError:
        pass


def run_repl(stdin=None, stdout=None):
    """حلقة REPL على stdin/stdout (تفاعلي أو أنبوب). يرجع 0."""
    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout
    repl = SahlRepl(out=stdout)
    interactive = bool(getattr(stdin, "isatty", lambda: False)())
    if interactive:
        try:                    # Tab يكمل الأسماء + سجل محفوظ (موجة 17)
            import os
            import readline

            def _complete(text, state):
                options = repl.completions(text)
                return options[state] if state < len(options) else None

            readline.set_completer(_complete)
            readline.parse_and_bind("tab: complete")
            history_file = os.path.expanduser("~/.sahl_repl_history")
            try:
                readline.read_history_file(history_file)
            except OSError:
                pass
            import atexit
            atexit.register(lambda: _save_readline_history(
                readline, history_file))
        except Exception:
            pass                # الطرفية من غير readline: REPL بيشتغل عادي
    print(f"لغة سهل {__version__} — REPL تفاعلي، :help للمساعدة و:exit للخروج",
          file=stdout)
    while not repl.done:
        try:
            line = input(repl.prompt) if interactive else stdin.readline()
        except (EOFError, KeyboardInterrupt):
            print(file=stdout)
            break
        if not interactive:
            if line == "":
                break
            line = line.rstrip("\n")
        text = repl.feed(line)
        if text:
            # في وضع الالتقاط النص شامل مخرجات اطبع؛ هنا out=stdout
            # فالمخرجات اتطبعت خلاص، والنص الباقي أوامر/أخطاء/صدى.
            print(text, end="", file=stdout)
    return 0
