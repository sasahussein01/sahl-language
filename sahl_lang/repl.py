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
اكتب كود سهل عادي: متغير س = 5 ثم اطبع س * 2
الكتل متعددة الأسطر بتكمل تلقائياً لحد قفل القوس:
  دالة ضعف(ن) {
      رجع ن * 2
  }
واستورد المكتبات عادي: استورد جيسون"""

_EXIT = (":exit", ":quit", ":خروج", "خروج", "exit", "quit")
_HELP = (":help", ":مساعدة", ":?", "مساعدة")
_VARS = (":vars", ":متغيرات")
_CLEAR = (":clear", ":امسح", ":مسح")


def _balance(source):
    """عمق الأقواس المفتوحة بره النصوص والتعليقات؛ None لو نص مفتوح."""
    depth, quote, i, n = 0, None, 0, len(source)
    while i < n:
        c = source[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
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


def is_complete(source):
    """الكود جاهز للتنفيذ؟ (مفيش قوس/نص مفتوح مستني تكملة)"""
    balance = _balance(source)
    return balance is not None and balance <= 0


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
        self.buffer = ""
        self.done = False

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
        """أسماء عرفها المستخدم في الجلسة (مش المدمجات)."""
        return sorted(n for n in self.interp.globals.vars
                      if n not in self._initial)

    def feed(self, line):
        """سطر إدخال واحد -> نص يتعرض (ممكن فاضي أثناء التكملة)."""
        stripped = line.strip()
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
            return "اتصفرت البيئة — بداية جديدة\n"
        if not self.buffer and not stripped:
            return ""
        self.buffer = f"{self.buffer}\n{line}" if self.buffer else line
        if not is_complete(self.buffer):
            return ""  # مستني تكملة الكتلة
        source, self.buffer = self.buffer, ""
        return self._execute(source)

    def _execute(self, source):
        try:
            echo = self._try_echo(source)
            if echo is None:
                self.interp.run(source)
        except SahlError as e:
            where = f" (سطر {e.line})" if e.line else ""
            return self._drain() + f"خطأ{where}: {e.msg}\n"
        except Exception as e:  # الجلسة ماتقعش أبداً بسبب سطر
            return self._drain() + f"خطأ: {type(e).__name__}: {e}\n"
        out = self._drain()
        if echo:
            out += echo + "\n"
        return out

    def _try_echo(self, source):
        """تعبير واحد لوحده -> نص نتيجته؛ غير كده None (تنفيذ عادي).

        بيتنفذ مرة واحدة بس عن طريق eval مباشرة، فالآثار الجانبية
        (استدعاء دالة بتطبع) بتحصل مرة واحدة.
        """
        from .lexer import tokenize
        from .parser import Parser
        try:
            stmts = Parser(tokenize(source)).parse()
        except SahlError:
            return None  # خلي run() يرمي الخطأ بصيغته الكاملة
        if len(stmts) != 1 or stmts[0][0] != "expr":
            return None
        value = self.interp.eval(stmts[0][1], self.interp.globals)
        if value is None:
            return ""
        return self.interp.fmt(value)


def run_repl(stdin=None, stdout=None):
    """حلقة REPL على stdin/stdout (تفاعلي أو أنبوب). يرجع 0."""
    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout
    repl = SahlRepl(out=stdout)
    interactive = bool(getattr(stdin, "isatty", lambda: False)())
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
