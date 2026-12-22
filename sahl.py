#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سهل (Sahl) — لغة برمجة تجريبية بكلمات مصرية + إنجليزية.
مفسر كامل: Lexer -> Parser -> AST -> Interpreter
الاستخدام:
    python3 sahl.py examples/calculator.sahl
    python3 sahl.py -e 'اطبع "أهلا يا بطل"'
    python3 sahl.py            # وضع تفاعلي REPL
"""
import datetime
import math
import random
import sys

VERSION = "0.3.0"

KEYWORDS = {
    # عربي مصري
    "متغير": "LET", "ثابت": "LET",
    "اطبع": "PRINT",
    "لو": "IF", "ولا": "ELSE", "غير": "ELSE",  # غير كده تُكتب: ولا
    "طالما": "WHILE",
    "كرر": "FOR", "من": "FROM", "الى": "TO", "إلى": "TO", "في": "IN", "خطوة": "STEP",
    "دالة": "FUN", "رجع": "RETURN",
    "اقطع": "BREAK", "كمل": "CONTINUE",
    "صح": "TRUE", "غلط": "FALSE", "فاضي": "NULL",
    "صنف": "CLASS", "حاول": "TRY", "امسك": "CATCH",
    "اخيرا": "FINALLY", "أخيرا": "FINALLY", "ارمي": "THROW",
    "استورد": "IMPORT",
    "class": "CLASS", "try": "TRY", "catch": "CATCH",
    "finally": "FINALLY", "throw": "THROW", "import": "IMPORT",
    "و": "AND", "او": "OR", "أو": "OR", "مش": "NOT",
    # واجهة وتطبيق (UI DSL)
    "تطبيق": "APP", "عنوان": "HEADING", "وصف": "SUBTITLE",
    "بطاقة": "CARD", "صف": "ROW", "عمود": "COLUMN",
    "زر": "BUTTON", "ايقونة": "ICON", "أيقونة": "ICON",
    "مسافة": "SPACER", "متحرك": "LOTTIE", "صلاحية": "PERMISSION",
    "app": "APP", "heading": "HEADING", "subtitle": "SUBTITLE",
    "card": "CARD", "row": "ROW", "column": "COLUMN",
    "button": "BUTTON", "icon": "ICON", "spacer": "SPACER",
    "lottie": "LOTTIE", "permission": "PERMISSION",
    # English aliases
    "let": "LET", "var": "LET", "const": "LET",
    "print": "PRINT",
    "if": "IF", "else": "ELSE",
    "while": "WHILE",
    "for": "FOR", "from": "FROM", "to": "TO", "in": "IN", "step": "STEP",
    "fun": "FUN", "function": "FUN", "return": "RETURN",
    "break": "BREAK", "continue": "CONTINUE",
    "true": "TRUE", "false": "FALSE", "null": "NULL",
    "and": "AND", "or": "OR", "not": "NOT",
}


class SahlError(Exception):
    def __init__(self, msg, line=None):
        self.line = line
        super().__init__(f"سطر {line}: {msg}" if line else msg)


# ---------------- Lexer ----------------
class Token:
    def __init__(self, type_, value, line):
        self.type, self.value, self.line = type_, value, line

    def __repr__(self):
        return f"Token({self.type},{self.value!r},L{self.line})"


def tokenize(src):
    tokens, i, line, n = [], 0, 1, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1; i += 1; continue
        if c in " \t\r;":
            i += 1; continue
        if c == "،":  # Arabic comma acts as ,
            tokens.append(Token(",", ",", line)); i += 1; continue
        if c == "#":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if c.isdigit():
            j = i
            while j < n and (src[j].isdigit() or src[j] == "."):
                j += 1
            text = src[i:j]
            try:
                val = float(text) if "." in text else int(text)
            except ValueError:
                raise SahlError(f"رقم غلط: {text}", line)
            tokens.append(Token("NUMBER", val, line)); i = j; continue
        if c in "\"'":
            quote, j, buf = c, i + 1, []
            while j < n and src[j] != quote:
                if src[j] == "\\" and j + 1 < n:
                    esc = src[j + 1]
                    buf.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'"}.get(esc, esc))
                    j += 2
                else:
                    if src[j] == "\n":
                        line += 1
                    buf.append(src[j]); j += 1
            if j >= n:
                raise SahlError("نص مش مقفول بعلامة تنصيص", line)
            tokens.append(Token("STRING", "".join(buf), line)); i = j + 1; continue
        if c.isalpha() or c == "_":
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            word = src[i:j]
            tokens.append(Token(KEYWORDS.get(word, "IDENT"), word, line)); i = j; continue
        two = src[i:i + 2]
        if two in ("==", "!=", "<=", ">=", "+=", "-=", "*=", "/=", "//", "&&", "||"):
            tokens.append(Token(two, two, line)); i += 2; continue
        if c in "+-*/%(){}[],:=<>!. ":
            if c != " ":
                tokens.append(Token(c, c, line))
            i += 1; continue
        raise SahlError(f"حرف مش مفهوم: {c!r}", line)
    tokens.append(Token("EOF", None, line))
    return tokens


# ---------------- Parser (AST as tuples) ----------------
class Parser:
    def __init__(self, tokens):
        self.toks, self.pos = tokens, 0

    def peek(self, ahead=0):
        return self.toks[min(self.pos + ahead, len(self.toks) - 1)]

    def advance(self):
        t = self.toks[self.pos]
        if self.pos < len(self.toks) - 1:
            self.pos += 1
        return t

    def expect(self, type_, what=""):
        t = self.peek()
        if t.type != type_:
            raise SahlError(f"كنت مستني {what or type_} بس لقيت {t.value!r}", t.line)
        return self.advance()

    def match(self, *types):
        if self.peek().type in types:
            return self.advance()
        return None

    def parse(self):
        stmts = []
        while self.peek().type != "EOF":
            stmts.append(self.statement())
        return stmts

    def block(self):
        self.expect("{", "{")
        stmts = []
        while self.peek().type not in ("}", "EOF"):
            stmts.append(self.statement())
        self.expect("}", "}")
        return stmts

    def statement(self):
        t = self.peek()
        if t.type == "LET":
            self.advance()
            name = self.expect("IDENT", "اسم متغير")
            type_hint = None
            if self.match(":"):
                type_hint = self.expect("IDENT", "اسم النوع").value
            value = None
            if self.match("="):
                value = self.expression()
            return ("let", name.value, value, t.line, type_hint)
        if t.type == "PRINT":
            self.advance()
            args = [self.expression()]
            while self.match(","):
                args.append(self.expression())
            return ("print", args, t.line)
        if t.type == "IF":
            self.advance()
            cond = self.expression()
            then = self.block()
            otherwise = None
            if self.match("ELSE"):
                otherwise = [self.statement()] if self.peek().type == "IF" else self.block()
            return ("if", cond, then, otherwise, t.line)
        if t.type == "WHILE":
            self.advance()
            cond = self.expression()
            return ("while", cond, self.block(), t.line)
        if t.type == "FOR":
            self.advance()
            name = self.expect("IDENT", "اسم متغير الحلقة")
            if self.match("FROM"):
                start = self.expression()
                self.expect("TO", "الى")
                end = self.expression()
                step = self.expression() if self.match("STEP") else None
                return ("for_range", name.value, start, end, step, self.block(), t.line)
            self.expect("IN", "في")
            iterable = self.expression()
            return ("for_in", name.value, iterable, self.block(), t.line)
        if t.type == "FUN":
            self.advance()
            name = self.expect("IDENT", "اسم الدالة")
            self.expect("(", "(")
            params = []
            if self.peek().type != ")":
                params.append(self.expect("IDENT", "اسم معامل").value)
                while self.match(","):
                    params.append(self.expect("IDENT", "اسم معامل").value)
            self.expect(")", ")")
            return ("fun", name.value, params, self.block(), t.line)
        if t.type == "CLASS":
            self.advance()
            name = self.expect("IDENT", "اسم الصنف")
            return ("class", name.value, self.block(), t.line)
        if t.type == "TRY":
            self.advance()
            body = self.block()
            catch_name, catch_body, finally_body = None, None, None
            if self.match("CATCH"):
                if self.peek().type == "IDENT":
                    catch_name = self.advance().value
                catch_body = self.block()
            if self.match("FINALLY"):
                finally_body = self.block()
            return ("try", body, catch_name, catch_body, finally_body, t.line)
        if t.type == "THROW":
            self.advance()
            return ("throw", self.expression(), t.line)
        if t.type == "IMPORT":
            self.advance()
            mod = self.peek()
            if mod.type not in ("IDENT", "STRING"):
                raise SahlError("استورد بياخد اسم مكتبة، مثال: استورد رياضيات", t.line)
            self.advance()
            return ("import", mod.value, t.line)
        if t.type == "RETURN":
            self.advance()
            if self.peek().type in ("}", "EOF"):
                return ("return", None, t.line)
            return ("return", self.expression(), t.line)
        if t.type == "BREAK":
            self.advance(); return ("break", t.line)
        if t.type == "CONTINUE":
            self.advance(); return ("continue", t.line)
        if t.type == "APP":
            self.advance()
            name = self.expression()
            return ("app", name, self.block(), t.line)
        if t.type in ("HEADING", "SUBTITLE", "LOTTIE", "PERMISSION", "SPACER"):
            self.advance()
            return (t.type.lower(), self.expression(), t.line)
        if t.type in ("CARD", "ROW", "COLUMN"):
            self.advance()
            return (t.type.lower(), self.block(), t.line)
        if t.type == "BUTTON":
            self.advance()
            label = self.expression()
            icon = None
            if self.match("ICON"):
                icon = self.expression()
            body = self.block() if self.peek().type == "{" else []
            return ("button", label, icon, body, t.line)
        # assignment / index assignment / expression statement
        expr = self.expression()
        if self.peek().type in ("=", "+=", "-=", "*=", "/="):
            op = self.advance()
            value = self.expression()
            if expr[0] not in ("var", "index"):
                raise SahlError("التعيين لازم يكون لمتغير أو عنصر قائمة", op.line)
            return ("assign", expr, op.type, value, op.line)
        return ("expr", expr, t.line)

    # expressions, lowest -> highest precedence
    def expression(self):
        return self.or_expr()

    def or_expr(self):
        left = self.and_expr()
        while self.peek().type in ("OR", "||"):
            op = self.advance()
            left = ("bin", "or", left, self.and_expr(), op.line)
        return left

    def and_expr(self):
        left = self.equality()
        while self.peek().type in ("AND", "&&"):
            op = self.advance()
            left = ("bin", "and", left, self.equality(), op.line)
        return left

    def equality(self):
        left = self.comparison()
        while self.peek().type in ("==", "!="):
            op = self.advance()
            left = ("bin", op.type, left, self.comparison(), op.line)
        return left

    def comparison(self):
        left = self.additive()
        while self.peek().type in ("<", ">", "<=", ">="):
            op = self.advance()
            left = ("bin", op.type, left, self.additive(), op.line)
        return left

    def additive(self):
        left = self.multiplicative()
        while self.peek().type in ("+", "-"):
            op = self.advance()
            left = ("bin", op.type, left, self.multiplicative(), op.line)
        return left

    def multiplicative(self):
        left = self.unary()
        while self.peek().type in ("*", "/", "//", "%"):
            op = self.advance()
            left = ("bin", op.type, left, self.unary(), op.line)
        return left

    def unary(self):
        t = self.peek()
        if t.type in ("-", "NOT", "!"):
            self.advance()
            return ("unary", t.type, self.unary(), t.line)
        return self.postfix()

    def postfix(self):
        expr = self.primary()
        while True:
            if self.peek().type == "(":
                line = self.advance().line
                args = []
                if self.peek().type != ")":
                    args.append(self.expression())
                    while self.match(","):
                        args.append(self.expression())
                self.expect(")", ")")
                expr = ("call", expr, args, line)
            elif self.peek().type == "[":
                line = self.advance().line
                idx = self.expression()
                self.expect("]", "]")
                expr = ("index", expr, idx, line)
            elif self.peek().type == ".":
                line = self.advance().line
                key = self.peek()
                if key.type not in ("IDENT",) and key.type not in KEYWORDS.values():
                    raise SahlError("كنت مستني اسم خاصية بعد النقطة", line)
                self.advance()
                expr = ("index", expr, ("str", key.value, line), line)
            else:
                return expr

    def primary(self):
        t = self.advance()
        if t.type == "NUMBER":
            return ("num", t.value, t.line)
        if t.type == "STRING":
            return ("str", t.value, t.line)
        if t.type == "TRUE":
            return ("bool", True, t.line)
        if t.type == "FALSE":
            return ("bool", False, t.line)
        if t.type == "NULL":
            return ("null", t.line)
        if t.type == "IDENT":
            return ("var", t.value, t.line)
        if t.type == "FUN":  # دالة مجهولة: دالة(س) { رجع س * 2 }
            self.expect("(", "(")
            params = []
            if self.peek().type != ")":
                params.append(self.expect("IDENT", "اسم معامل").value)
                while self.match(","):
                    params.append(self.expect("IDENT", "اسم معامل").value)
            self.expect(")", ")")
            return ("lambda", params, self.block(), t.line)
        if t.type == "(":
            expr = self.expression()
            self.expect(")", ")")
            return expr
        if t.type == "[":
            items = []
            if self.peek().type != "]":
                items.append(self.expression())
                while self.match(","):
                    if self.peek().type == "]":
                        break
                    items.append(self.expression())
            self.expect("]", "]")
            return ("list", items, t.line)
        if t.type == "{":
            pairs = []
            if self.peek().type != "}":
                while True:
                    k = self.expression()
                    self.expect(":", ":")
                    pairs.append((k, self.expression()))
                    if not self.match(","):
                        break
            self.expect("}", "}")
            return ("dict", pairs, t.line)
        raise SahlError(f"تعبير مش مفهوم عند {t.value!r}", t.line)


# ---------------- Interpreter ----------------
class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class Env:
    def __init__(self, parent=None):
        self.vars, self.parent = {}, parent

    def get(self, name, line):
        if name in self.vars:
            return self.vars[name]
        if self.parent:
            return self.parent.get(name, line)
        raise SahlError(f"المتغير «{name}» مش معرف", line)

    def set(self, name, value):
        self.vars[name] = value

    def assign(self, name, value, line):
        if name in self.vars:
            self.vars[name] = value
        elif self.parent:
            self.parent.assign(name, value, line)
        else:
            raise SahlError(f"المتغير «{name}» مش معرف، عرفه بـ «متغير {name} = ...» الأول", line)


class SahlFunction:
    def __init__(self, name, params, body, closure):
        self.name, self.params, self.body, self.closure = name, params, body, closure


class SahlThrow(Exception):
    def __init__(self, value):
        self.value = value
        super().__init__(to_text(value))


class SahlClass:
    def __init__(self, name, fields, methods, closure):
        self.name, self.fields, self.methods, self.closure = name, fields, methods, closure


class SahlInstance:
    def __init__(self, cls):
        self.cls = cls
        self.fields = {}


class BoundMethod:
    def __init__(self, instance, fn):
        self.instance, self.fn = instance, fn


def to_text(v):
    if v is None:
        return "فاضي"
    if v is True:
        return "صح"
    if v is False:
        return "غلط"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, list):
        return "[" + "، ".join(to_text(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + "، ".join(f"{to_text(k)}: {to_text(val)}" for k, val in v.items()) + "}"
    if isinstance(v, SahlFunction):
        return f"<دالة {v.name}>"
    if isinstance(v, SahlInstance):
        inner = "، ".join(f"{k}: {to_text(val)}" for k, val in v.fields.items())
        return f"<{v.cls.name} {inner}>"
    if isinstance(v, SahlClass):
        return f"<صنف {v.name}>"
    return str(v)


def truthy(v):
    return not (v is None or v is False or v == 0 or v == "" or v == [])


class Interpreter:
    def __init__(self, out=None):
        self.out = out if out is not None else sys.stdout
        self.globals = Env()
        self._install_builtins()

    def _install_builtins(self):
        def b_len(a, line):
            self._arity(a, 1, "طول", line); return len(a[0])
        def b_append(a, line):
            self._arity(a, 2, "ضيف", line); a[0].append(a[1]); return a[0]
        def b_str(a, line):
            self._arity(a, 1, "نص", line); return to_text(a[0])
        def b_num(a, line):
            self._arity(a, 1, "رقم", line)
            try:
                f = float(a[0]); return int(f) if f.is_integer() else f
            except (TypeError, ValueError):
                raise SahlError(f"مش قادر أحول {a[0]!r} لرقم", line)
        def b_type(a, line):
            self._arity(a, 1, "نوع", line)
            return {int: "رقم", float: "رقم", str: "نص", bool: "منطقي",
                    list: "قائمة", dict: "قاموس", type(None): "فاضي"}.get(type(a[0]), "دالة")
        def b_input(a, line):
            return input(to_text(a[0]) if a else "")
        def b_range(a, line):
            return list(range(*[int(x) for x in a]))
        builtins = {
            "طول": b_len, "len": b_len,
            "ضيف": b_append, "append": b_append,
            "نص": b_str, "str": b_str,
            "رقم": b_num, "num": b_num,
            "نوع": b_type, "type": b_type,
            "ادخال": b_input, "input": b_input,
            "مدى": b_range, "range": b_range,
        }
        def b_textview(a, line):
            return {"__text": to_text(a[0]) if a else ""}
        def b_settext(a, line):
            if isinstance(a[0], dict): a[0]["__text"] = to_text(a[1])
            print(to_text(a[1]), file=self.out); return a[1]
        def b_noop(name):
            def f(a, line):
                print(f"[{name}]", file=self.out); return None
            return f
        builtins.update({
            "نص_عرض": b_textview, "حدث": b_settext,
            "حقل_ادخال": lambda a, line: {"__text": ""},
            "قيمة_الحقل": lambda a, line: a[0].get("__text", "") if isinstance(a[0], dict) else "",
            "اهتز": b_noop("اهتزاز"), "اشعار": b_noop("إشعار"),
            "معلومات_الجهاز": lambda a, line: "جهاز تجريبي (المفسر)",
            "اطلب_اذن": lambda a, line: True,
            "احفظ": b_noop("حفظ"), "اقرا": lambda a, line: a[1] if len(a) > 1 else "",
            "شارك": b_noop("مشاركة"), "افتح_رابط": b_noop("رابط"),
        })
        builtins.update({
            "شريط_تقدم": lambda a, line: {"__progress": a[0] if a else 0},
            "عين_تقدم": lambda a, line: a[1] if len(a) > 1 else 0,
            "مفتاح": lambda a, line: {"__toggle": False, "__label": a[0] if a else ""},
            "قيمة_المفتاح": lambda a, line: a[0].get("__toggle", False) if isinstance(a[0], dict) else False,
            "الان": lambda a, line: int(datetime.datetime.now().timestamp() * 1000),
            "تاريخ": lambda a, line: datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "بعد": lambda a, line: self._after(a, line),
            "خلفية": lambda a, line: self._background(a, line),
        })
        for name, fn in builtins.items():
            self.globals.set(name, ("builtin", fn))
        # ---- مكتبة قياسية: بتتفعل بـ «استورد اسم_المكتبة» ----
        def num1(f):
            return lambda a, line: f(float(a[0]))
        self.modules = {
            "رياضيات": {
                "جذر": num1(math.sqrt), "مطلق": num1(abs),
                "ارضية": num1(math.floor), "سقف": num1(math.ceil),
                "تقريب": lambda a, line: round(float(a[0])),
                "قوة": lambda a, line: float(a[0]) ** float(a[1]),
                "اكبر": lambda a, line: max(a), "اصغر": lambda a, line: min(a),
                "عشوائي": lambda a, line: random.randint(int(a[0]), int(a[1])) if len(a) > 1 else random.random(),
            },
            "نصوص": {
                "قسم": lambda a, line: to_text(a[0]).split(to_text(a[1])) if len(a) > 1 else to_text(a[0]).split(),
                "وصل": lambda a, line: to_text(a[1] if len(a) > 1 else "").join(to_text(x) for x in a[0]),
                "كبير": lambda a, line: to_text(a[0]).upper(),
                "صغير": lambda a, line: to_text(a[0]).lower(),
                "قص": lambda a, line: to_text(a[0]).strip(),
                "يحتوي": lambda a, line: to_text(a[1]) in to_text(a[0]),
                "استبدل": lambda a, line: to_text(a[0]).replace(to_text(a[1]), to_text(a[2])),
                "يبدأ_ب": lambda a, line: to_text(a[0]).startswith(to_text(a[1])),
                "ينتهي_ب": lambda a, line: to_text(a[0]).endswith(to_text(a[1])),
            },
            "قوائم": {
                "رتب": lambda a, line: sorted(a[0]),
                "اعكس": lambda a, line: list(reversed(a[0])),
                "مجموع": lambda a, line: sum(a[0]),
                "متوسط": lambda a, line: sum(a[0]) / len(a[0]) if a[0] else 0,
                "اول": lambda a, line: a[0][0] if a[0] else None,
                "اخر": lambda a, line: a[0][-1] if a[0] else None,
                "شيل": lambda a, line: [x for x in a[0] if x != a[1]],
                "فيه": lambda a, line: a[1] in a[0],
            },
            "وقت": {
                "الان": lambda a, line: int(datetime.datetime.now().timestamp() * 1000),
                "تاريخ": lambda a, line: datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                "سنة": lambda a, line: datetime.datetime.now().year,
                "شهر": lambda a, line: datetime.datetime.now().month,
                "يوم": lambda a, line: datetime.datetime.now().day,
            },
        }
        self.module_aliases = {"math": "رياضيات", "strings": "نصوص",
                               "lists": "قوائم", "time": "وقت"}

    def _after(self, args, line):
        import threading
        fn = args[1]
        timer = threading.Timer(float(args[0]),
                                lambda: self._call_function(fn, [], line))
        timer.daemon = True
        timer.start()
        return None

    def _background(self, args, line):
        import threading
        fn = args[0]
        thread = threading.Thread(
            target=lambda: self._call_function(fn, [], line), daemon=True)
        thread.start()
        return None

    @staticmethod
    def _arity(args, n, name, line):
        if len(args) != n:
            raise SahlError(f"الدالة «{name}» بتاخد {n} قيمة، جالها {len(args)}", line)

    def run(self, source):
        ast = Parser(tokenize(source)).parse()
        self.exec_block(ast, self.globals)

    def exec_block(self, stmts, env):
        for stmt in stmts:
            self.exec_stmt(stmt, env)

    def exec_stmt(self, stmt, env):
        kind = stmt[0]
        if kind == "let":
            _, name, value, line = stmt[:4]
            type_hint = stmt[4] if len(stmt) > 4 else None
            val = self.eval(value, env) if value is not None else None
            if type_hint and val is not None:
                got = {int: "رقم", float: "رقم", str: "نص", bool: "منطقي",
                       list: "قائمة", dict: "قاموس"}.get(type(val), "عنصر")
                if type_hint not in (got, "اي", "أي"):
                    raise SahlError(
                        f"النوع غلط: «{name}» مستني «{type_hint}» بس جاله «{got}»", line)
            env.set(name, val)
        elif kind == "print":
            print(" ".join(to_text(self.eval(a, env)) for a in stmt[1]), file=self.out)
        elif kind == "if":
            _, cond, then, otherwise, _ = stmt
            if truthy(self.eval(cond, env)):
                self.exec_block(then, Env(env))
            elif otherwise:
                self.exec_block(otherwise, Env(env))
        elif kind == "while":
            _, cond, body, _ = stmt
            while truthy(self.eval(cond, env)):
                try:
                    self.exec_block(body, Env(env))
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
        elif kind == "for_range":
            _, name, start, end, step, body, line = stmt
            s, e = self.eval(start, env), self.eval(end, env)
            st = self.eval(step, env) if step is not None else (1 if e >= s else -1)
            if st == 0:
                raise SahlError("خطوة الحلقة ماينفعش تكون صفر", line)
            i = s
            while (i <= e if st > 0 else i >= e):
                scope = Env(env); scope.set(name, i)
                try:
                    self.exec_block(body, scope)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                i += st
        elif kind == "for_in":
            _, name, iterable, body, line = stmt
            items = self.eval(iterable, env)
            if not isinstance(items, (list, str, dict)):
                raise SahlError("«كرر في» بتشتغل على قائمة أو نص أو قاموس", line)
            for item in items:
                scope = Env(env); scope.set(name, item)
                try:
                    self.exec_block(body, scope)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
        elif kind == "fun":
            _, name, params, body, _ = stmt
            env.set(name, SahlFunction(name, params, body, env))
        elif kind == "class":
            _, name, body, line = stmt
            fields, methods = [], {}
            for member in body:
                if member[0] == "let":
                    fields.append((member[1], member[2]))
                elif member[0] == "fun":
                    methods[member[1]] = SahlFunction(member[1], member[2], member[3], env)
                else:
                    raise SahlError("الصنف بيحتوي متغيرات ودوال بس", line)
            env.set(name, SahlClass(name, fields, methods, env))
        elif kind == "try":
            _, body, catch_name, catch_body, finally_body, _ = stmt
            try:
                try:
                    self.exec_block(body, Env(env))
                except SahlThrow as thrown:
                    if catch_body is None:
                        raise
                    scope = Env(env)
                    if catch_name:
                        scope.set(catch_name, thrown.value)
                    self.exec_block(catch_body, scope)
                except SahlError as err:
                    if catch_body is None:
                        raise
                    scope = Env(env)
                    if catch_name:
                        scope.set(catch_name, str(err))
                    self.exec_block(catch_body, scope)
            finally:
                if finally_body:
                    self.exec_block(finally_body, Env(env))
        elif kind == "throw":
            raise SahlThrow(self.eval(stmt[1], env))
        elif kind == "import":
            mod = self.module_aliases.get(stmt[1], stmt[1])
            if mod not in self.modules:
                raise SahlError(
                    f"مفيش مكتبة اسمها «{stmt[1]}»، المتاح: رياضيات، نصوص، قوائم، وقت", stmt[2])
            for fname, fn in self.modules[mod].items():
                self.globals.set(fname, ("builtin", fn))
            if mod == "رياضيات":
                self.globals.set("باي", math.pi)
        elif kind == "return":
            raise ReturnSignal(self.eval(stmt[1], env) if stmt[1] is not None else None)
        elif kind == "break":
            raise BreakSignal()
        elif kind == "continue":
            raise ContinueSignal()
        elif kind == "assign":
            _, target, op, value, line = stmt
            val = self.eval(value, env)
            if op != "=":
                cur = self.eval(target, env)
                val = self._binop(op[0], cur, val, line)
            if target[0] == "var":
                env.assign(target[1], val, line)
            else:
                obj = self.eval(target[1], env)
                key = self.eval(target[2], env)
                if isinstance(obj, SahlInstance):
                    obj.fields[key] = val
                else:
                    try:
                        obj[key] = val
                    except Exception:
                        raise SahlError(f"مش قادر أعين العنصر {key!r}", line)
        elif kind == "app":
            self.exec_block(stmt[2], env)
        elif kind in ("card", "row", "column"):
            self.exec_block(stmt[1], Env(env))
        elif kind in ("heading", "subtitle"):
            print(to_text(self.eval(stmt[1], env)), file=self.out)
        elif kind == "button":
            print(f"[زر: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind in ("spacer", "lottie", "permission"):
            pass
        elif kind == "expr":
            self.eval(stmt[1], env)
        else:
            raise SahlError(f"جملة مش معروفة: {kind}")

    def eval(self, node, env):
        kind = node[0]
        if kind in ("num", "str", "bool"):
            return node[1]
        if kind == "null":
            return None
        if kind == "var":
            return env.get(node[1], node[2])
        if kind == "lambda":
            return SahlFunction("مجهولة", node[1], node[2], env)
        if kind == "list":
            return [self.eval(x, env) for x in node[1]]
        if kind == "dict":
            return {self.eval(k, env): self.eval(v, env) for k, v in node[1]}
        if kind == "index":
            obj = self.eval(node[1], env)
            key = self.eval(node[2], env)
            if isinstance(obj, SahlInstance):
                if key in obj.fields:
                    return obj.fields[key]
                if key in obj.cls.methods:
                    return BoundMethod(obj, obj.cls.methods[key])
                raise SahlError(f"الصنف «{obj.cls.name}» مفيهوش «{key}»", node[3])
            try:
                return obj[key]
            except (KeyError, IndexError, TypeError):
                raise SahlError(f"مفيش عنصر {key!r} هنا", node[3])
        if kind == "unary":
            _, op, sub, line = node
            v = self.eval(sub, env)
            if op == "-":
                return -v
            return not truthy(v)
        if kind == "bin":
            _, op, left, right, line = node
            if op == "and":
                lv = self.eval(left, env)
                return self.eval(right, env) if truthy(lv) else lv
            if op == "or":
                lv = self.eval(left, env)
                return lv if truthy(lv) else self.eval(right, env)
            return self._binop(op, self.eval(left, env), self.eval(right, env), line)
        if kind == "call":
            _, callee_node, arg_nodes, line = node
            callee = self.eval(callee_node, env)
            args = [self.eval(a, env) for a in arg_nodes]
            if isinstance(callee, tuple) and callee and callee[0] == "builtin":
                return callee[1](args, line)
            if isinstance(callee, SahlClass):
                instance = SahlInstance(callee)
                for fname, fvalue in callee.fields:
                    instance.fields[fname] = (
                        self.eval(fvalue, callee.closure) if fvalue is not None else None)
                init = callee.methods.get("انشئ") or callee.methods.get("بناء")
                if init is not None:
                    self._call_function(init, args, line, instance)
                elif args:
                    raise SahlError(f"الصنف «{callee.name}» مفيهوش دالة «انشئ» تستقبل قيم", line)
                return instance
            if isinstance(callee, BoundMethod):
                return self._call_function(callee.fn, args, line, callee.instance)
            if isinstance(callee, SahlFunction):
                return self._call_function(callee, args, line)
            raise SahlError("ده مش دالة عشان تتنادى", line)
        raise SahlError(f"تعبير مش معروف: {kind}")

    def _call_function(self, fn, args, line, instance=None):
        if len(args) != len(fn.params):
            raise SahlError(
                f"الدالة «{fn.name}» بتاخد {len(fn.params)} قيمة، جالها {len(args)}", line)
        scope = Env(fn.closure)
        if instance is not None:
            scope.set("نفسه", instance)
            scope.set("this", instance)
        for p, a in zip(fn.params, args):
            scope.set(p, a)
        try:
            self.exec_block(fn.body, scope)
        except ReturnSignal as r:
            return r.value
        return None

    def _binop(self, op, a, b, line):
        try:
            if op == "+":
                if isinstance(a, str) or isinstance(b, str):
                    return to_text(a) + to_text(b)
                return a + b
            if op == "-": return a - b
            if op == "*": return a * b
            if op == "/":
                if b == 0: raise SahlError("قسمة على صفر!", line)
                r = a / b
                return int(r) if isinstance(r, float) and r.is_integer() else r
            if op == "//":
                if b == 0: raise SahlError("قسمة على صفر!", line)
                return a // b
            if op == "%":
                if b == 0: raise SahlError("قسمة على صفر!", line)
                return a % b
            if op == "==": return a == b
            if op == "!=": return a != b
            if op == "<": return a < b
            if op == ">": return a > b
            if op == "<=": return a <= b
            if op == ">=": return a >= b
        except SahlError:
            raise
        except TypeError:
            raise SahlError(f"مش قادر أعمل «{op}» بين {to_text(a)} و {to_text(b)}", line)
        raise SahlError(f"عملية مش معروفة: {op}", line)


def main(argv):
    if "--version" in argv or "-v" in argv:
        print(f"Sahl سهل {VERSION}")
        return 0
    interp = Interpreter()
    try:
        if len(argv) >= 3 and argv[1] == "-e":
            interp.run(argv[2])
        elif len(argv) >= 2:
            with open(argv[1], encoding="utf-8") as f:
                interp.run(f.read())
        else:
            print(f"لغة سهل {VERSION} — اكتب كود واضغط Enter، واكتب «خروج» للخروج")
            while True:
                try:
                    line = input("سهل> ")
                except EOFError:
                    break
                if line.strip() in ("خروج", "exit", "quit"):
                    break
                if line.strip():
                    try:
                        interp.run(line)
                    except SahlError as e:
                        print("خطأ:", e)
    except SahlError as e:
        print("خطأ في سهل:", e, file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"الملف مش موجود: {argv[1]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
