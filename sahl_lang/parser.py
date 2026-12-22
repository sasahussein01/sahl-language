"""المحلل النحوي: رموز -> شجرة AST (tuples)."""
from .errors import SahlError
from .keywords import KEYWORDS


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
        if t.type in ("CARD", "ROW", "COLUMN", "GLASS", "GRADIENTCARD"):
            self.advance()
            return (t.type.lower(), self.block(), t.line)
        if t.type == "GROUP":
            self.advance()
            title = self.expression() if self.peek().type in ("STRING", "IDENT") else None
            return ("group", title, self.block(), t.line)
        if t.type == "BUTTON":
            self.advance()
            label = self.expression()
            icon = None
            if self.match("ICON"):
                icon = self.expression()
            body = self.block() if self.peek().type == "{" else []
            return ("button", label, icon, body, t.line)
        if t.type == "THEME":
            self.advance()
            return ("theme", self.expression(), t.line)
        if t.type == "ANIMATE":
            self.advance()
            kind = self.expression()
            return ("animate", kind, self.block(), t.line)
        if t.type == "PAGE":
            self.advance()
            name = self.expression()
            icon = self.expression() if self.match("ICON") else None
            return ("page", name, icon, self.block(), t.line)
        if t.type == "NAVIGATE":
            self.advance()
            return ("navigate", self.expression(), t.line)
        if t.type == "BACK":
            self.advance()
            return ("back", t.line)
        if t.type in ("BOTTOMNAV", "TABS"):
            self.advance()
            return (t.type.lower(), self.block(), t.line)
        if t.type == "NAVITEM":
            self.advance()
            label = self.expression()
            icon = self.expression() if self.match("ICON") else None
            return ("navitem", label, icon, t.line)
        if t.type == "DRAWER":
            self.advance()
            return ("drawer", self.block(), t.line)
        if t.type in ("DIALOG", "CONFIRM"):
            self.advance()
            title = self.expression()
            text = self.expression() if self.peek().type in ("STRING", "IDENT") else ("str", "", t.line)
            body = self.block() if self.peek().type == "{" else []
            return (t.type.lower(), title, text, body, t.line)
        if t.type == "SHEET":
            self.advance()
            title = self.expression()
            return ("sheet", title, self.block(), t.line)
        if t.type == "TOAST":
            self.advance()
            return ("toast", self.expression(), t.line)
        if t.type == "LISTITEM":
            self.advance()
            label = self.expression()
            icon = self.expression() if self.match("ICON") else None
            body = self.block() if self.peek().type == "{" else []
            return ("listitem", label, icon, body, t.line)
        if t.type == "SEARCH":
            self.advance()
            return ("search", self.expression(), t.line)
        if t.type == "AVATAR":
            self.advance()
            name = self.expression()
            sub = self.expression() if self.peek().type in ("STRING", "IDENT") else None
            return ("avatar", name, sub, t.line)
        if t.type == "CHIP":
            self.advance()
            label = self.expression()
            icon = self.expression() if self.match("ICON") else None
            body = self.block() if self.peek().type == "{" else []
            return ("chip", label, icon, body, t.line)
        if t.type == "DIVIDER":
            self.advance()
            return ("divider", t.line)
        if t.type == "BADGE":
            self.advance()
            return ("badge", self.expression(), t.line)
        if t.type == "IDENT" and t.value in ("قائمة", "listview") \
                and self.peek(1).type == "{":
            self.advance()
            return ("listview", self.block(), t.line)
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
        if t.type == "SEARCH":  # بحث("تلميح") كقيمة: متغير حقل = بحث("دور...")
            return ("var", "بحث", t.line)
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
