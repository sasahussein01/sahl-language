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

    # ---------- أنواع وأصناف متقدمة (0.7) ----------
    def parse_type(self):
        """نوع: اسم [<نوع، ...>] [؟]  مثال: نص؟ ، صندوق<رقم> ، قائمة<نص>"""
        name = self.expect("IDENT", "اسم النوع").value
        if self.match("<"):
            args = [self.parse_type()]
            while self.match(","):
                args.append(self.parse_type())
            self.expect(">", ">")
            name = f"{name}<{'، '.join(args)}>"
        if self.match("?"):
            name += "؟"
        return name

    def parse_type_params(self):
        """<نوع> أو <مفتاح، قيمة> بعد اسم صنف/دالة — أو [] لو مفيش."""
        if not self.match("<"):
            return []
        params = [self.expect("IDENT", "اسم معامل النوع").value]
        while self.match(","):
            params.append(self.expect("IDENT", "اسم معامل النوع").value)
        self.expect(">", ">")
        return params

    def parse_params(self):
        """(أ، ب: رقم) -> (أسماء، {اسم: نوع})"""
        self.expect("(", "(")
        params, param_types = [], {}
        if self.peek().type != ")":
            while True:
                pname = self.expect("IDENT", "اسم معامل").value
                params.append(pname)
                if self.match(":"):
                    param_types[pname] = self.parse_type()
                if not self.match(","):
                    break
        self.expect(")", ")")
        return params, param_types

    @staticmethod
    def _fun_tuple(name, params, body, line, type_params=(), param_types=None,
                   return_type=None, is_async=False, is_abstract=False):
        extras = {}
        if type_params:
            extras["type_params"] = list(type_params)
        if param_types:
            extras["param_types"] = dict(param_types)
        if return_type:
            extras["return_type"] = return_type
        if is_async:
            extras["is_async"] = True
        if is_abstract:
            extras["is_abstract"] = True
        base = ("fun", name, params, body, line)
        return base + (extras,) if extras else base

    def expect_name(self, what="اسم"):
        """اسم معرف أو كلمة واجهة (وصف/عنوان...) كاسم دالة/عضو."""
        t = self.peek()
        if t.type == "IDENT" or t.type in (
                "HEADING", "SUBTITLE", "CARD", "ROW", "COLUMN", "BUTTON",
                "ICON", "SPACER", "PAGE", "SEARCH", "CHIP", "BADGE",
                "AVATAR", "DIALOG", "SHEET", "TOAST", "GROUP"):
            return self.advance().value
        raise SahlError(f"كنت مستني {what} بس لقيت {t.value!r}", t.line)

    def parse_fun(self, line, is_async=False, is_abstract=False,
                  allow_no_body=False):
        """دالة اسم<نوع>(معاملات): نوع_الرجوع { ... } — بعد كلمة دالة."""
        name = self.expect_name("اسم الدالة")
        type_params = self.parse_type_params()
        params, param_types = self.parse_params()
        return_type = self.parse_type() if self.match(":") else None
        if allow_no_body and self.peek().type != "{":
            body, is_abstract = None, True
        else:
            body = self.block()
        return self._fun_tuple(name, params, body, line, type_params,
                               param_types, return_type, is_async, is_abstract)

    def parse_class_body(self, kind="class"):
        """جسم صنف/واجهة: متغيرات ودوال (مجرد/غير_متزامن مسموحة)."""
        self.expect("{", "{")
        members = []
        while self.peek().type not in ("}", "EOF"):
            t = self.peek()
            if t.type == "ABSTRACT":
                self.advance()
                self.expect("FUN", "دالة بعد مجرد")
                members.append(self.parse_fun(t.line, is_abstract=True,
                                              allow_no_body=True))
            elif t.type == "ASYNC":
                self.advance()
                self.expect("FUN", "دالة بعد غير_متزامن")
                members.append(self.parse_fun(t.line, is_async=True))
            elif t.type == "FUN":
                self.advance()
                members.append(self.parse_fun(
                    t.line, allow_no_body=(kind == "interface")))
            else:
                members.append(self.statement())
        self.expect("}", "}")
        return members

    @staticmethod
    def _class_tuple(name, body, line, extras):
        base = ("class", name, body, line)
        return base + (extras,) if extras else base

    def parse_heritage(self):
        """[يرث أب<...>] [ينفذ و1، و2] بأي ترتيب -> (extras dict)"""
        extras = {}
        for _ in range(2):
            if self.match("EXTENDS"):
                parent = self.parse_type()
                if "<" in parent:
                    pname, rest = parent.split("<", 1)
                    extras["parent"] = pname
                    extras["parent_type_args"] = [
                        a.strip() for a in rest.rstrip(">؟").split("،")]
                else:
                    extras["parent"] = parent.rstrip("؟")
            elif self.match("IMPLEMENTS"):
                ifaces = [self.parse_type().split("<")[0]]
                while self.match(","):
                    ifaces.append(self.parse_type().split("<")[0])
                extras["interfaces"] = ifaces
            else:
                break
        return extras

    def parse_pattern(self):
        t = self.peek()
        if t.type == "[":
            self.advance()
            items = []
            if self.peek().type != "]":
                items.append(self.parse_pattern())
                while self.match(","):
                    items.append(self.parse_pattern())
            self.expect("]", "]")
            return ("list", items)
        if t.type in ("NUMBER", "STRING", "TRUE", "FALSE", "NULL"):
            return ("lit", self.primary())
        if t.type == "-" and self.peek(1).type == "NUMBER":
            self.advance()
            num = self.primary()
            return ("lit", ("num", -num[1], t.line))
        if t.type == "IDENT":
            self.advance()
            if t.value in ("_", "غير_ذلك"):
                return ("wildcard",)
            if self.match("."):
                member = self.expect_name("اسم عضو التعداد")
                return ("enum", t.value, member)
            if self.peek().type == "IDENT":
                bind = self.advance().value
                return ("type", t.value, bind)
            return ("var", t.value)
        raise SahlError(f"نمط مش مفهوم عند {t.value!r}", t.line)

    def statement(self):
        t = self.peek()
        if t.type == "LET":
            self.advance()
            name = self.expect("IDENT", "اسم متغير")
            type_hint = None
            if self.match(":"):
                type_hint = self.parse_type()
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
            return self.parse_fun(t.line)
        if t.type == "ASYNC":
            self.advance()
            self.expect("FUN", "دالة بعد غير_متزامن")
            return self.parse_fun(t.line, is_async=True)
        if t.type == "ABSTRACT":
            self.advance()
            if self.match("CLASS"):
                name = self.expect("IDENT", "اسم الصنف").value
                type_params = self.parse_type_params()
                extras = self.parse_heritage()
                extras["is_abstract"] = True
                if type_params:
                    extras["type_params"] = type_params
                return self._class_tuple(name, self.parse_class_body(),
                                         t.line, extras)
            self.expect("FUN", "صنف أو دالة بعد مجرد")
            return self.parse_fun(t.line, is_abstract=True, allow_no_body=True)
        if t.type == "CLASS":
            self.advance()
            name = self.expect("IDENT", "اسم الصنف").value
            type_params = self.parse_type_params()
            extras = self.parse_heritage()
            if type_params:
                extras["type_params"] = type_params
            return self._class_tuple(name, self.parse_class_body(),
                                     t.line, extras)
        if t.type == "INTERFACE":
            self.advance()
            name = self.expect("IDENT", "اسم الواجهة").value
            type_params = self.parse_type_params()
            extras = {"kind": "interface"}
            # واجهة ترث واجهات تانية: يرث أ، ب
            if self.match("EXTENDS"):
                parents = [self.parse_type().split("<")[0]]
                while self.match(","):
                    parents.append(self.parse_type().split("<")[0])
                extras["interfaces"] = parents
            if type_params:
                extras["type_params"] = type_params
            return self._class_tuple(name, self.parse_class_body("interface"),
                                     t.line, extras)
        if t.type == "ENUM":
            self.advance()
            name = self.expect("IDENT", "اسم التعداد").value
            extras = self.parse_heritage()  # ينفذ واجهة مسموح
            extras["kind"] = "enum"
            self.expect("{", "{")
            members, methods = [], []
            while self.peek().type not in ("}", "EOF"):
                mt = self.peek()
                if mt.type in ("FUN", "ASYNC", "ABSTRACT"):
                    methods.append(self.statement())
                    continue
                mname = self.expect_name("اسم عضو التعداد")
                mvalue = self.expression() if self.match("=") else None
                members.append((mname, mvalue))
                self.match(",")
            self.expect("}", "}")
            extras["enum_members"] = members
            return self._class_tuple(name, methods, t.line, extras)
        if t.type == "DATACLASS":
            self.advance()
            name = self.expect("IDENT", "اسم صنف البيانات").value
            type_params = self.parse_type_params()
            self.expect("(", "(")
            fields = []
            if self.peek().type != ")":
                while True:
                    fname = self.expect("IDENT", "اسم حقل").value
                    ftype = self.parse_type() if self.match(":") else None
                    fdefault = self.expression() if self.match("=") else None
                    fields.append(("let", fname, fdefault, t.line, ftype))
                    if not self.match(","):
                        break
            self.expect(")", ")")
            extras = self.parse_heritage()
            extras["kind"] = "data"
            extras["data_fields"] = [f[1] for f in fields]
            if type_params:
                extras["type_params"] = type_params
            methods = self.parse_class_body() if self.peek().type == "{" else []
            return self._class_tuple(name, fields + methods, t.line, extras)
        if t.type == "TYPEALIAS":
            self.advance()
            name = self.expect("IDENT", "اسم النوع الجديد").value
            self.expect("=", "=")
            return ("type_alias", name, self.parse_type(), t.line)
        if t.type == "MATCH":
            self.advance()
            subject = self.expression()
            self.expect("{", "{")
            cases = []
            while self.peek().type not in ("}", "EOF"):
                self.expect("CASE", "حالة")
                patterns = [self.parse_pattern()]
                while self.match("OR"):
                    patterns.append(self.parse_pattern())
                guard = self.expression() if self.match("IF") else None
                cases.append((patterns, guard, self.block()))
            self.expect("}", "}")
            return ("match", subject, cases, t.line)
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
        if t.type == "AWAIT":
            self.advance()
            return ("await", self.unary(), t.line)
        return self.postfix()

    def _try_generic_call(self, expr):
        """اسم<نوع>(...) — محاولة تخمينية؛ لو مش نداء عام يرجع None ويرجع المؤشر."""
        if expr[0] not in ("var", "index") or self.peek().type != "<":
            return None
        saved = self.pos
        try:
            self.advance()  # <
            type_args = [self.parse_type()]
            while self.match(","):
                type_args.append(self.parse_type())
            self.expect(">", ">")
            if self.peek().type != "(":
                raise SahlError("مش نداء", self.peek().line)
        except SahlError:
            self.pos = saved
            return None
        line = self.advance().line  # (
        args = []
        if self.peek().type != ")":
            args.append(self.expression())
            while self.match(","):
                args.append(self.expression())
        self.expect(")", ")")
        return ("call", expr, args, line, type_args)

    def postfix(self):
        expr = self.primary()
        while True:
            generic = self._try_generic_call(expr)
            if generic is not None:
                expr = generic
            elif self.peek().type == "(":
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
        if t.type in ("HEADING", "SUBTITLE", "CARD", "ROW", "COLUMN",
                      "BUTTON", "ICON", "SPACER", "PAGE", "CHIP", "BADGE",
                      "AVATAR", "DIALOG", "SHEET", "TOAST", "GROUP"):
            # كلمة واجهة كاسم دالة/متغير في تعبير: وصف(2)
            return ("var", t.value, t.line)
        if t.type in ("FUN", "ASYNC"):  # دالة مجهولة: دالة(س) { رجع س * 2 }
            is_async = t.type == "ASYNC"
            if is_async:
                self.expect("FUN", "دالة بعد غير_متزامن")
            type_params = self.parse_type_params()
            params, param_types = self.parse_params()
            return_type = self.parse_type() if self.match(":") else None
            extras = {}
            if type_params:
                extras["type_params"] = type_params
            if param_types:
                extras["param_types"] = param_types
            if return_type:
                extras["return_type"] = return_type
            if is_async:
                extras["is_async"] = True
            base = ("lambda", params, self.block(), t.line)
            return base + (extras,) if extras else base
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
