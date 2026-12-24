"""المحلل النحوي: رموز -> شجرة AST (tuples)."""
from .errors import SahlError
from .keywords import KEYWORDS
from .lexer import (ESCAPED_DOLLAR, _SMART_QUOTES,
                    decode_string_sentinels, is_ident_part,
                    normalize_ident, tokenize)

def _shift_lines(node, line):
    """يظبط أرقام سطور تعبير تضمين على سطر النص نفسه."""
    if isinstance(node, tuple):
        return tuple(line if isinstance(p, int) and i == len(node) - 1
                     else _shift_lines(p, line)
                     for i, p in enumerate(node))
    if isinstance(node, list):
        return [_shift_lines(p, line) for p in node]
    if isinstance(node, dict):
        return {k: _shift_lines(v, line) for k, v in node.items()}
    return node


_NAME_TOKEN_TYPES = (
    "HEADING", "SUBTITLE", "CARD", "ROW", "COLUMN", "BUTTON",
    "ICON", "SPACER", "PAGE", "SEARCH", "CHIP", "BADGE",
    "AVATAR", "DIALOG", "SHEET", "TOAST", "GROUP",
    "CANCEL", "LAUNCH", "SCOPE")  # كلمات سياقية تنفع أسماء قديمة


class StmtList(list):
    """قائمة جمل شايلة علم الوضع الصارم (#صارم) من المحلل اللفظي."""
    strict = False


class Parser:
    def __init__(self, tokens):
        self.toks, self.pos = tokens, 0
        self.strict = bool(getattr(tokens, "strict", False))
        self._comp_counter = 0  # موجة 42: أسماء داخلية فريدة للاستيعاب

    @staticmethod
    def _describe(tok):
        # نهاية الملف مش «None» إنجليزي في رسالة عربية (موجة BD)
        if tok.type == "EOF" or tok.value is None:
            return "نهاية الملف"
        return repr(tok.value)

    @staticmethod
    def _err(msg, tok):
        return SahlError(msg, tok.line, column=getattr(tok, "column", None))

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
            raise self._err(f"كنت مستني {what or type_} بس لقيت {self._describe(t)}", t)
        return self.advance()

    def match(self, *types):
        if self.peek().type in types:
            return self.advance()
        return None


    def parse(self):
        stmts = StmtList()
        stmts.strict = self.strict
        while self.peek().type != "EOF":
            stmts.append(self.statement())
        return stmts

    def parse_recover(self, max_errors=20):
        """تحليل باسترداد (موجة M): يجمع أخطاء نحوية متعددة بدل
        الوقوف عند أول خطأ — للمحررات والمراجعة. يرجع
        (جمل_سليمة، [أخطاء]). المزامنة: تخطي لبداية سطر جديد
        بعد سطر الخطأ (أو } / نهاية الملف)، مع ضمان تقدم دائماً
        فمفيش حلقة لا نهائية مهما كان الإدخال."""
        stmts = StmtList()
        stmts.strict = self.strict
        errors = []
        while self.peek().type != "EOF" and len(errors) < max_errors:
            start_pos = self.pos
            try:
                stmts.append(self.statement())
            except SahlError as exc:
                errors.append(exc)
                err_line = exc.line or self.peek().line
                if self.pos == start_pos:
                    self.advance()
                while self.peek().type not in ("EOF", "}") and \
                        self.peek().line <= err_line:
                    self.advance()
                if self.peek().type == "}":
                    self.advance()
        return stmts, errors

    def block(self):
        self.expect("{", "{")
        stmts = []
        while self.peek().type not in ("}", "EOF"):
            stmts.append(self.statement())
        self.expect("}", "}")
        return stmts

    # ---------- أنواع وأصناف متقدمة (0.7) ----------
    def parse_type(self):
        """نوع: اسم [<نوع، ...>] [؟] [| نوع ...] — اتحاد موجة 14.

        مثال: نص؟ ، صندوق<رقم> ، قائمة<نص> ، رقم|نص ، رقم|نص؟
        (؟ على أي جزء أو في الآخر = الاتحاد يقبل فاضي).
        """
        name = self._parse_single_type()
        if self.peek().type == "|":
            parts = [name]
            while self.match("|"):
                parts.append(self._parse_single_type())
            nullable = any(part.endswith("؟") for part in parts)
            parts = [part.rstrip("؟") for part in parts]
            name = "|".join(parts) + ("؟" if nullable else "")
        return name

    def _parse_single_type(self):
        if self.peek().type == "FUN":  # دالة كنوع: متغير ف: دالة
            name = self.advance().value
        else:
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

    _VARIANCE = {"منتج": "out", "out": "out",
                 "مستهلك": "in", "in": "in"}

    def parse_type_params(self):
        """<نوع> / <نوع يرث حيوان> / <منتج نوع> / <مستهلك نوع: حد>
        -> (أسماء، {اسم: حد}، {اسم: "out"|"in"}) — منتج=out، مستهلك=in."""
        if not self.match("<"):
            return [], {}, {}
        params, bounds, variance = [], {}, {}
        while True:
            t = self.peek()
            if t.type in ("IDENT", "IN") and t.value in self._VARIANCE \
                    and self.peek(1).type == "IDENT":
                variance[self.peek(1).value] = self._VARIANCE[t.value]
                self.advance()
            pname = self.expect("IDENT", "اسم معامل النوع").value
            params.append(pname)
            if self.match("EXTENDS") or self.match(":"):
                bounds[pname] = self.parse_type()
            if not self.match(","):
                break
        self.expect(">", ">")
        return params, bounds, variance

    def parse_params(self):
        """(أ، ب: رقم = 5، ...باقي، *، ج، **خيارات) ->
        (أسماء، أنواع، افتراضيات، متغير_العدد، جامع_المسماة، مسماة_بس).

        ...اسم بيجمع القيم الموضعية الزيادة في قائمة (من غير قيمة
        افتراضية). اللي بعده أو بعد فاصل * معاملات مسماة بس: لازم
        تتبعت بالاسم. **اسم آخر معامل وبيجمع أي معاملات مسماة
        زيادة في قاموس (من غير قيمة افتراضية، نوعه قاموس).
        """
        self.expect("(", "(")
        params, param_types, param_defaults = [], {}, {}
        variadic, kwargs_param, keyword_only = None, None, []
        kw_only_mode = False
        if self.peek().type != ")":
            while True:
                if kwargs_param is not None:
                    raise SahlError(
                        "جامع المسماة (**اسم) لازم يكون آخر معامل",
                        self.peek().line)
                if self.peek().type == "*":
                    star = self.advance()
                    if kw_only_mode or variadic is not None:
                        raise SahlError(
                            "فاصل المسماة بس (*) بييجي مرة واحدة وقبل "
                            "...باقي مالوش لازمة — اللي بعد ...باقي مسماة "
                            "بس أصلاً", star.line)
                    kw_only_mode = True
                    if not self.match(",") or self.peek().type == ")":
                        raise SahlError(
                            "فاصل (*) لازم ييجي بعده معامل مسمى بس "
                            "واحد على الأقل: دالة ف(أ، *، ب)", star.line)
                    continue
                is_kwargs = bool(self.match("**"))
                is_variadic = False if is_kwargs else bool(self.match("..."))
                if is_variadic and variadic is not None:
                    raise SahlError(
                        "معامل متغير العدد (...اسم) بييجي مرة واحدة بس",
                        self.peek().line)
                if self.peek().type in ("IDENT",) + _NAME_TOKEN_TYPES:
                    ptok = self.advance()
                else:
                    ptok = self.expect("IDENT", "اسم معامل")
                pname = ptok.value
                if pname in params:
                    raise SahlError(
                        f"المعامل «{pname}» مكرر — كل معامل ليه اسم مختلف",
                        ptok.line)
                params.append(pname)
                if is_variadic:
                    variadic = pname
                elif is_kwargs:
                    kwargs_param = pname
                elif kw_only_mode or variadic is not None:
                    keyword_only.append(pname)
                if self.match(":"):
                    param_types[pname] = self.parse_type()
                if self.peek().type == "=":
                    if is_variadic or is_kwargs:
                        kind = "..." if is_variadic else "**"
                        raise SahlError(
                            f"المعامل «{kind}{pname}» ماياخدش قيمة "
                            f"افتراضية — من غير قيم بيبقى "
                            f"{'قائمة' if is_variadic else 'قاموس'} فاضي",
                            ptok.line)
                    self.advance()
                    param_defaults[pname] = self.expression()
                if not self.match(","):
                    break
                if self.peek().type == ")":
                    break
        self.expect(")", ")")
        return (params, param_types, param_defaults, variadic,
                kwargs_param, keyword_only)

    @staticmethod
    def _fun_tuple(name, params, body, line, type_params=(), param_types=None,
                   return_type=None, is_async=False, is_abstract=False,
                   param_defaults=None, type_bounds=None, annotations=None,
                   receiver_type=None, extension_property=False,
                   type_variance=None, variadic=None, kwargs_param=None,
                   keyword_only=None, is_static=False):
        extras = {}
        if type_params:
            extras["type_params"] = list(type_params)
        if type_bounds:
            extras["type_bounds"] = dict(type_bounds)
        if type_variance:
            extras["type_variance"] = dict(type_variance)
        if variadic:
            extras["variadic"] = variadic
        if kwargs_param:
            extras["kwargs_param"] = kwargs_param
        if keyword_only:
            extras["keyword_only"] = list(keyword_only)
        if is_static:
            extras["is_static"] = True
        if param_types:
            extras["param_types"] = dict(param_types)
        if param_defaults:
            extras["param_defaults"] = dict(param_defaults)
        if return_type:
            extras["return_type"] = return_type
        if is_async:
            extras["is_async"] = True
        if is_abstract:
            extras["is_abstract"] = True
        if annotations:
            extras["annotations"] = list(annotations)
        if receiver_type:
            extras["receiver_type"] = receiver_type
        if extension_property:
            extras["extension_property"] = True
        base = ("fun", name, params, body, line)
        return base + (extras,) if extras else base

    def expect_name(self, what="اسم"):
        """اسم معرف أو كلمة واجهة (وصف/عنوان...) كاسم دالة/عضو."""
        t = self.peek()
        if t.type == "IDENT" or t.type in _NAME_TOKEN_TYPES:
            return self.advance().value
        raise self._err(f"كنت مستني {what} بس لقيت {self._describe(t)}", t)

    def parse_annotations(self):
        """@اسم أو @اسم(قيم) أو @اسم(مفتاح = قيمة) — قبل تعريف."""
        annotations = []
        while self.peek().type == "@":
            line = self.advance().line
            name = self.expect_name("اسم التعليق بعد @")
            args, kwargs = [], {}
            if self.peek().type == "(":
                args, kwargs = self.parse_call_args()
            annotations.append((name, args, kwargs, line))
        return annotations

    @staticmethod
    def _attach_annotations(stmt, annotations):
        if not annotations:
            return stmt
        if stmt and isinstance(stmt[-1], dict):
            extras = dict(stmt[-1])
            extras["annotations"] = list(annotations)
            return stmt[:-1] + (extras,)
        return stmt + ({"annotations": list(annotations)},)

    def _looks_like_extension(self):
        """دالة نص.اسم(...) أو دالة قائمة<رقم>.اسم(...) ؟ (من غير استهلاك)"""
        if self.peek().type != "IDENT":
            return False
        i = self.pos + 1
        if i < len(self.toks) and self.toks[i].type == "<":
            depth = 0
            while i < len(self.toks):
                if self.toks[i].type == "<":
                    depth += 1
                elif self.toks[i].type == ">":
                    depth -= 1
                    if depth == 0:
                        i += 1
                        break
                i += 1
            else:
                return False
        return (i + 2 < len(self.toks)
                and self.toks[i].type == "."
                and (self.toks[i + 1].type == "IDENT"
                     or self.toks[i + 1].type in _NAME_TOKEN_TYPES)
                and self.toks[i + 2].type in ("(", "{", "<"))

    def parse_extension_fun(self, line, is_async=False, annotations=None):
        """دالة <نوع_المستقبل>.<اسم>(معاملات) { ... } أو خاصية من غير أقواس."""
        receiver = self.parse_type()
        self.expect(".", ". بين نوع الامتداد واسم الدالة")
        name = self.expect_name("اسم دالة الامتداد")
        type_params, type_bounds, type_variance = self.parse_type_params()
        if self.peek().type == "(":
            (params, param_types, param_defaults, variadic,
             kwargs_param, keyword_only) = self.parse_params()
            is_property = False
        elif self.peek().type == "{":
            params, param_types, param_defaults, variadic = [], {}, {}, None
            kwargs_param, keyword_only = None, []
            is_property = True
        else:
            raise SahlError(
                "دالة الامتداد لازم يبقى ليها معاملات (...) أو جسم { } كخاصية",
                self.peek().line)
        return_type = self.parse_type() if self.match(":") else None
        body = self.block()
        return self._fun_tuple(
            name, params, body, line, type_params, param_types, return_type,
            is_async, False, param_defaults, type_bounds, annotations,
            receiver_type=receiver, extension_property=is_property,
            type_variance=type_variance, variadic=variadic,
            kwargs_param=kwargs_param, keyword_only=keyword_only)

    def parse_fun(self, line, is_async=False, is_abstract=False,
                  allow_no_body=False, annotations=None, is_static=False):
        """دالة اسم<نوع>(معاملات): نوع_الرجوع { ... } — بعد كلمة دالة."""
        if self._looks_like_extension():
            if is_static:
                raise SahlError(
                    "دالة الامتداد مابتكونش مشتركة — المشترك جوه صنف بس",
                    line)
            if is_abstract or allow_no_body:
                raise SahlError("دالة الامتداد ماينفعش تكون مجردة أو في واجهة",
                                line)
            return self.parse_extension_fun(line, is_async, annotations)
        name = self.expect_name("اسم الدالة")
        type_params, type_bounds, type_variance = self.parse_type_params()
        (params, param_types, param_defaults, variadic,
         kwargs_param, keyword_only) = self.parse_params()
        return_type = self.parse_type() if self.match(":") else None
        if allow_no_body and self.peek().type != "{":
            body, is_abstract = None, True
        else:
            body = self.block()
        return self._fun_tuple(name, params, body, line, type_params,
                               param_types, return_type, is_async, is_abstract,
                               param_defaults, type_bounds, annotations,
                               type_variance=type_variance,
                               variadic=variadic,
                               kwargs_param=kwargs_param,
                               keyword_only=keyword_only,
                               is_static=is_static)

    def parse_class_body(self, kind="class"):
        """جسم صنف/واجهة: متغيرات ودوال (مجرد/غير_متزامن مسموحة)."""
        self.expect("{", "{")
        members = []
        while self.peek().type not in ("}", "EOF"):
            annotations = self.parse_annotations()
            t = self.peek()
            if t.type == "STATIC":
                self.advance()
                nt = self.peek()
                if nt.type == "ABSTRACT":
                    raise SahlError(
                        "الدالة المشتركة مابتكونش مجردة — المشترك لازم "
                        "يبقى ليه جسم", t.line)
                if nt.type == "ASYNC":
                    self.advance()
                    self.expect("FUN", "دالة بعد مشترك غير_متزامن")
                    members.append(self.parse_fun(
                        t.line, is_async=True, is_static=True,
                        annotations=annotations))
                elif nt.type == "FUN":
                    self.advance()
                    if self._looks_like_extension():
                        raise SahlError(
                            "دالة الامتداد بتتعرف بره الصنف في المستوى "
                            "الأعلى", t.line)
                    members.append(self.parse_fun(
                        t.line, is_static=True, annotations=annotations))
                elif nt.type in ("LET", "CONST"):
                    if kind == "interface":
                        raise SahlError(
                            "الواجهة مفيهاش حقل مشترك متغير — ثوابت "
                            "الواجهة مشتركة أصلاً، اكتب ثابت من غير "
                            "مشترك", t.line)
                    member = self.statement()
                    if member[0] != "let":
                        raise SahlError(
                            "المشترك بييجي قبل دالة أو متغير أو ثابت بس",
                            t.line)
                    extras = dict(member[-1]) if isinstance(
                        member[-1], dict) else {}
                    extras["is_static"] = True
                    if annotations:
                        extras["annotations"] = list(annotations)
                    base = member[:-1] if isinstance(
                        member[-1], dict) else member
                    members.append(base + (extras,))
                else:
                    raise SahlError(
                        "«مشترك» بييجي قبل دالة أو متغير أو ثابت جوه "
                        "الصنف بس", t.line)
            elif t.type == "ABSTRACT":
                if self.peek(1).type in ("CLASS", "SEALED"):
                    members.append(self._attach_annotations(
                        self.statement(), annotations))
                    continue
                self.advance()
                if self.peek().type == "STATIC":
                    raise SahlError(
                        "الدالة المشتركة مابتكونش مجردة — المشترك لازم "
                        "يبقى ليه جسم", t.line)
                self.expect("FUN", "دالة بعد مجرد")
                members.append(self.parse_fun(t.line, is_abstract=True,
                                              allow_no_body=True,
                                              annotations=annotations))
            elif t.type == "ASYNC":
                self.advance()
                self.expect("FUN", "دالة بعد غير_متزامن")
                members.append(self.parse_fun(t.line, is_async=True,
                                              annotations=annotations))
            elif t.type == "FUN":
                self.advance()
                if self._looks_like_extension():
                    raise SahlError(
                        "دالة الامتداد بتتعرف بره الصنف في المستوى الأعلى",
                        t.line)
                members.append(self.parse_fun(
                    t.line, allow_no_body=(kind == "interface"),
                    annotations=annotations))
            elif t.type in ("CLASS", "SEALED", "INTERFACE", "ENUM",
                            "DATACLASS"):
                # صنف متداخل (أبناء المختوم غالباً): نتيجة.نجاح
                members.append(self._attach_annotations(
                    self.statement(), annotations))
            else:
                members.append(self._attach_annotations(
                    self.statement(), annotations))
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
        if t.type in ("NUMBER", "STRING", "TRUE", "FALSE", "NULL") or (
                t.type == "-" and self.peek(1).type == "NUMBER"):
            if t.type == "-":
                self.advance()
                num = self.primary()
                lit = ("num", -num[1], t.line)
            else:
                lit = self.primary()
            if lit[0] == "num" and self.peek().type in ("..", "..<"):
                op = self.advance()
                neg = self.match("-")
                hi = self.expect("NUMBER", "نهاية مدى النمط")
                return ("range", lit[1], -hi.value if neg else hi.value,
                        op.type == "..")
            return ("lit", lit)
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
        raise self._err(f"نمط مش مفهوم عند {self._describe(t)}", t)

    def parse_class_decl(self, t):
        """[مجرد] [مختوم] صنف/واجهة اسم<نوع يرث حد>(أبناء مسموحين) يرث/ينفذ { }"""
        is_abstract = is_sealed = False
        for _ in range(2):
            if self.match("ABSTRACT"):
                is_abstract = True
            elif self.match("SEALED"):
                is_sealed = True
            else:
                break
        kind_tok = self.peek()
        if kind_tok.type not in ("CLASS", "INTERFACE"):
            if is_sealed:
                raise self._err("«مختوم» بييجي قبل صنف أو واجهة", t)
            self.expect("FUN", "صنف أو دالة بعد مجرد")
            return self.parse_fun(t.line, is_abstract=True, allow_no_body=True)
        self.advance()
        is_interface = kind_tok.type == "INTERFACE"
        name = self.expect("IDENT", "اسم الواجهة" if is_interface else "اسم الصنف").value
        type_params, type_bounds, type_variance = self.parse_type_params()
        permitted = []
        if is_sealed and self.match("("):
            permitted.append(self.expect("IDENT", "اسم صنف ابن مسموح").value)
            while self.match(","):
                permitted.append(self.expect("IDENT", "اسم صنف ابن مسموح").value)
            self.expect(")", ")")
        if is_interface:
            extras = {"kind": "interface"}
            if self.match("EXTENDS"):
                parents = [self.parse_type().split("<")[0]]
                while self.match(","):
                    parents.append(self.parse_type().split("<")[0])
                extras["interfaces"] = parents
        else:
            extras = self.parse_heritage()
        if is_abstract:
            extras["is_abstract"] = True
        if is_sealed:
            extras["is_sealed"] = True
            extras["is_abstract"] = True
            if permitted:
                extras["permitted"] = permitted
        if type_params:
            extras["type_params"] = type_params
        if type_bounds:
            extras["type_bounds"] = type_bounds
        if type_variance:
            extras["type_variance"] = type_variance
        body = self.parse_class_body("interface" if is_interface else "class")
        return self._class_tuple(name, body, t.line, extras)

    def _parse_let_multi(self, t, is_const):
        """تفكيك عند التعريف (موجة 14):
        متغير [أ، ب، ...باقي] = قائمة   /   متغير {مفتاح، مفتاح: اسم} = قاموس
        «_» بيتخطى عنصر من غير تعريف. الناتج:
        ("let_multi", "list"|"dict", [(اسم|None, مفتاح|None, باقي؟)], قيمة, سطر)
        """
        kind = "list" if self.peek().type == "[" else "dict"
        closer = "]" if kind == "list" else "}"
        self.advance()
        targets, seen_rest = [], False
        if self.peek().type != closer:
            while True:
                if seen_rest:
                    raise self._err(
                        "«...باقي» في التفكيك لازم يكون آخر عنصر", t)
                is_rest = bool(self.match("..."))
                if is_rest:
                    seen_rest = True
                name = self.expect_name("اسم متغير في التفكيك")
                key = None
                if kind == "dict" and not is_rest:
                    key = name
                    if self.match(":"):
                        name = self.expect_name("اسم المتغير بعد : في التفكيك")
                if name == "_":
                    if is_rest:
                        raise self._err(
                            "«..._» مش صالح — سمّي الباقي أو احذفه", t)
                    name = None
                targets.append((name, key, is_rest))
                if not self.match(","):
                    break
                if self.peek().type == closer:
                    break
        self.expect(closer, closer)
        if not targets:
            raise self._err("تفكيك فاضي — اكتب اسم واحد على الأقل", t)
        names = [name for name, _k, _r in targets if name]
        if len(set(names)) != len(names):
            raise self._err("اسم مكرر في التفكيك — كل متغير ليه اسم مختلف", t)
        if not self.match("="):
            raise self._err(
                "التفكيك لازم ياخد قيمة: متغير [أ، ب] = قائمة", t)
        stmt = ("let_multi", kind, targets, self.expression(), t.line)
        return stmt + ({"const": True},) if is_const else stmt

    def _looks_like_pattern_assign(self):
        """هل الجملة بتبدأ بنمط تفكيك تعيين؟ مسح متوازن للأقواس
        من الموضع الحالي؛ نمط لو بعد القوس المقابل = مباشرة."""
        depth, i = 0, self.pos
        while i < len(self.toks):
            tok = self.toks[i].type
            if tok in ("[", "{", "("):
                depth += 1
            elif tok in ("]", "}", ")"):
                depth -= 1
                if depth == 0:
                    nxt = self.toks[min(i + 1, len(self.toks) - 1)]
                    return nxt.type == "="
                if depth < 0:
                    return False
            elif tok == "EOF":
                return False
            i += 1
        return False

    def _parse_assign_pattern(self):
        """نمط هدف تفكيك (موجة M):
        ("ptarget", "list"|"dict", [(هدف|None, مفتاح|None, باقي؟)], سطر)
        الهدف تعبير var/index/safe_index أو ptarget متداخل أو
        None لـ«_» (تخطي). الباقي ...اسم آخر عنصر ومتغير بس."""
        t = self.peek()
        kind = "list" if t.type == "[" else "dict"
        closer = "]" if kind == "list" else "}"
        self.advance()
        items, seen_rest = [], False
        if self.peek().type != closer:
            while True:
                if seen_rest:
                    raise self._err(
                        "«...باقي» في التفكيك لازم يكون آخر عنصر", t)
                is_rest = bool(self.match("..."))
                if is_rest:
                    seen_rest = True
                key = None
                if kind == "dict" and not is_rest and \
                        self.peek().type in ("IDENT", "STRING") and \
                        self.peek(1).type in (":", ",", closer):
                    key_tok = self.advance()
                    key = decode_string_sentinels(key_tok.value) \
                        if key_tok.type == "STRING" else key_tok.value
                    if self.match(":"):
                        target = self._parse_assign_target(t)
                    else:
                        target = None if key == "_" else \
                            ("var", key, key_tok.line)
                else:
                    target = self._parse_assign_target(t)
                if is_rest and (target is None or target[0] != "var"):
                    raise self._err(
                        "«...باقي» لازم يكون متغير: [أ، ...باقي] = ق",
                        t)
                items.append((target, key, is_rest))
                if not self.match(","):
                    break
                if self.peek().type == closer:
                    break
        self.expect(closer, closer)
        if not items:
            raise self._err("تفكيك فاضي — اكتب هدف واحد على الأقل", t)
        return ("ptarget", kind, items, t.line)

    def _parse_assign_target(self, ctx_tok):
        if self.peek().type in ("[", "{"):
            return self._parse_assign_pattern()
        target = self.expression()
        if target[0] == "var" and target[1] == "_":
            return None
        if target[0] not in ("var", "index", "safe_index"):
            raise self._err(
                "هدف التفكيك لازم يكون متغير أو عنصر أو نمط "
                "متداخل أو _ للتخطي", ctx_tok)
        return target

    def statement(self):
        if self.peek().type == "@":
            annotations = self.parse_annotations()
            stmt = self.statement()
            if stmt[0] not in ("let", "fun", "class"):
                raise SahlError(
                    "التعليق @ بيتحط قبل متغير أو دالة أو صنف بس",
                    annotations[0][3])
            return self._attach_annotations(stmt, annotations)
        t = self.peek()
        if t.type == "STATIC":
            raise SahlError(
                "«مشترك» بييجي جوه صنف بس قبل دالة أو متغير أو ثابت: "
                "صنف س { مشترك دالة ف() { ... } }", t.line)
        if t.type == "EXTENSION":
            self.advance()
            is_async = bool(self.match("ASYNC"))
            self.expect("FUN", "دالة بعد امتداد")
            return self.parse_extension_fun(t.line, is_async=is_async)
        if t.type == "SCOPE" and self.peek(1).type == "{":
            self.advance()
            return ("scope", self.block(), t.line)
        if t.type == "CANCEL" and self.peek(1).type not in (
                "=", "+=", "-=", "*=", "/=", "**=", "%=", "//=",
                "&=", "|=", "^=", "<<=", ">>=", "++", "--",
                "+", "-", "*", "/", "%", "**", "==", "!=", "<",
                ">", "<=", ">=", "AND", "OR", ".", "[", "?.",
                "?:", "?", "IN", "NOTIN"):
            # موجة EG: «الغاء 5» كانت بتلغي النطاق وتتجاهل الرقم
            # (الهدف بيتاخد اسم/قوس بس) — القيمة الحرفية في نفس
            # السطر هدف، فيطلع خطأ «بياخد مهمة» بدل إلغاء صامت.
            # وعامل بعدها (الغاء-1) يعني متغير اسمه الغاء.
            self.advance()
            target = None
            nxt = self.peek()
            if nxt.line == t.line and nxt.type in (
                    "IDENT", "(", "NUMBER", "STRING", "TRUE",
                    "FALSE", "NULL", "[", "{"):
                target = self.expression()
            return ("cancel", target, t.line)
        if t.type in ("LET", "CONST"):
            is_const = t.type == "CONST"
            self.advance()
            if self.peek().type in ("[", "{"):
                return self._parse_let_multi(t, is_const)
            name = self.expect_name("اسم ثابت" if is_const else "اسم متغير")
            type_hint = None
            if self.match(":"):
                type_hint = self.parse_type()
            value = None
            if self.match("="):
                value = self.expression()
            elif is_const:
                raise self._err(
                    f"الثابت «{name}» لازم ياخد قيمة عند تعريفه: "
                    f"ثابت {name} = ...", t)
            stmt = ("let", name, value, t.line, type_hint)
            # ثابت = نفس عقدة let مع علم const في الإضافات (توافق خلفي:
            # كل اللي بيقرا let بيشتغل زي ما هو، والفرض في طبقات التنفيذ)
            return stmt + ({"const": True},) if is_const else stmt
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
        if t.type in ("ABSTRACT", "SEALED", "CLASS", "INTERFACE"):
            return self.parse_class_decl(t)
        if t.type == "ENUM":
            self.advance()
            name = self.expect("IDENT", "اسم التعداد").value
            extras = self.parse_heritage()  # ينفذ واجهة مسموح
            extras["kind"] = "enum"
            self.expect("{", "{")
            members, methods = [], []
            while self.peek().type not in ("}", "EOF"):
                mt = self.peek()
                if mt.type == "STATIC":
                    # مشترك جوه تعداد: دالة/حقل على الصنف نفسه (موجة 30)
                    self.advance()
                    nt = self.peek()
                    if nt.type == "ASYNC":
                        self.advance()
                        self.expect("FUN", "دالة بعد مشترك غير_متزامن")
                        methods.append(self.parse_fun(
                            mt.line, is_async=True, is_static=True))
                    elif nt.type == "FUN":
                        self.advance()
                        methods.append(self.parse_fun(
                            mt.line, is_static=True))
                    elif nt.type in ("LET", "CONST"):
                        member = self.statement()
                        extras_m = dict(member[-1]) if isinstance(
                            member[-1], dict) else {}
                        extras_m["is_static"] = True
                        base = member[:-1] if isinstance(
                            member[-1], dict) else member
                        methods.append(base + (extras_m,))
                    else:
                        raise SahlError(
                            "«مشترك» بييجي قبل دالة أو متغير أو ثابت جوه "
                            "التعداد بس", mt.line)
                    continue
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
            type_params, type_bounds, type_variance = self.parse_type_params()
            self.expect("(", "(")
            fields = []
            if self.peek().type != ")":
                while True:
                    # wave8: @تحقق(...) قبل حقل صنف_بيانات
                    fannotations = self.parse_annotations()
                    fname = self.expect("IDENT", "اسم حقل").value
                    ftype = self.parse_type() if self.match(":") else None
                    fdefault = self.expression() if self.match("=") else None
                    fields.append(self._attach_annotations(
                        ("let", fname, fdefault, t.line, ftype),
                        fannotations))
                    if not self.match(","):
                        break
            self.expect(")", ")")
            extras = self.parse_heritage()
            extras["kind"] = "data"
            extras["data_fields"] = [f[1] for f in fields]
            if type_params:
                extras["type_params"] = type_params
            if type_bounds:
                extras["type_bounds"] = type_bounds
            if type_variance:
                extras["type_variance"] = type_variance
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
                if self.match("=>"):
                    if self.peek().type in (
                            "PRINT", "LET", "CONST", "IF", "WHILE", "FOR",
                            "RETURN", "BREAK", "CONTINUE", "THROW", "TRY"):
                        cases.append((patterns, guard, [self.statement()]))
                    else:
                        cases.append((patterns, guard,
                                      [("expr", self.expression(), t.line)]))
                else:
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
                raise self._err("استورد بياخد اسم مكتبة، مثال: استورد رياضيات", t)
            self.advance()
            return ("import", decode_string_sentinels(mod.value)
                    if mod.type == "STRING" else mod.value, t.line)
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
        if t.type in ("GLASS", "GRADIENTCARD"):
            # زجاجية { } / متدرجة({"ألوان": [...]}) { } (موجة 13)
            self.advance()
            spec = None
            if self.match("("):
                spec = self.expression()
                self.expect(")", ")")
            return (t.type.lower(), spec, self.block(), t.line)
        if t.type == "IDENT" and t.value in ("زجاج_سائل", "liquid_glass"):
            # كتلة زجاج سائل: زجاج_سائل { } أو
            # زجاج_سائل({"شفافية": 0.55، "ضبابية": 18}) { }
            # من غير { بعدها تفضل دالة تطبيق على عنصر موجود.
            ahead = self.peek(1).type
            is_block = ahead == "{"
            if ahead == "(":
                depth = 0
                for i in range(1, 200):
                    tok = self.peek(i).type
                    if tok == "(":
                        depth += 1
                    elif tok == ")":
                        depth -= 1
                        if depth == 0:
                            is_block = self.peek(i + 1).type == "{"
                            break
                    elif tok == "EOF":
                        break
            if is_block:
                self.advance()
                spec = None
                if self.match("("):
                    spec = self.expression()
                    self.expect(")", ")")
                return ("liquidglass", spec, self.block(), t.line)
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
        # موجة 1.1: شبكة/مطلق كتل أبناء (الدالة القديمة شبكة(2)/
        # مطلق(220) ومطلق(-5) قيمة مطلقة تفضل زي ما هي — الكتلة
        # بتتميز بـ{ بعد الاسم أو بعد رقم أو بعد (رقم))
        if t.type == "IDENT" and t.value in (
                "شبكة", "grid", "مطلق", "absolute"):
            kind = "grid" if t.value in ("شبكة", "grid") else "absolute"
            ahead = [self.peek(i).type for i in range(1, 7)]
            is_block = (
                ahead[0] == "{"
                or (ahead[0] == "NUMBER" and ahead[1] == "{")
                or (ahead[0] == "NUMBER" and ahead[1] == ","
                    and ahead[2] == "NUMBER" and ahead[3] == "{")
                or (ahead[0] == "(" and ahead[1] == "NUMBER"
                    and ahead[2] == ")" and ahead[3] == "{")
                or (ahead[0] == "(" and ahead[1] == "NUMBER"
                    and ahead[2] == "," and ahead[3] == "NUMBER"
                    and ahead[4] == ")" and ahead[5] == "{"))
            if is_block:
                self.advance()
                arg = gap = None
                if self.match("("):
                    arg = self.expression()
                    if self.match(","):
                        gap = self.expression()
                    self.expect(")", ")")
                elif self.peek().type == "NUMBER":
                    arg = self.expression()
                    if self.match(","):
                        gap = self.expression()
                return (kind, arg, gap, self.block(), t.line)
        # تفكيك عند التعيين (موجة M): [أ، ق[0]، _، ...باقي] = قيمة
        # و {مفتاح: س، مفتاح2} = قاموس، ومتداخل [أ، [ب، ج]] = ...
        # بيتميز عن تعبير قائمة/قاموس بمسح للأمام: القوس المقابل
        # وبعده = مباشرة.
        if t.type in ("[", "{") and self._looks_like_pattern_assign():
            pattern = self._parse_assign_pattern()
            op = self.expect("=", "=")
            return ("assign_pattern", pattern, self.expression(), op.line)
        # assignment / index assignment / expression statement
        expr = self.expression()
        if self.peek().type == ",":
            # تعيين متعدد/تبديل (موجة 14): أ، ب = ب، أ
            # اليمين بيتقيم كله قبل أي تعيين، فقيمة واحدة تتفكك
            # وعدد قيم مساوٍ لعدد الأهداف يتعين بالترتيب.
            targets = [expr]
            while self.match(","):
                if self.peek().type == "=":
                    break
                targets.append(self.expression())
            if self.peek().type != "=":
                raise self._err(
                    "التعيين المتعدد بيستخدم = بس: أ، ب = ب، أ",
                    self.peek())
            op = self.advance()
            values = [self.expression()]
            while self.match(","):
                if self.peek().type in ("}", "EOF"):
                    break
                values.append(self.expression())
            for target in targets:
                if target[0] not in ("var", "index", "safe_index"):
                    raise self._err(
                        "هدف التعيين المتعدد لازم يكون متغير أو عنصر",
                        op)
            if len(values) > 1 and len(values) != len(targets):
                raise self._err(
                    f"التعيين المتعدد: {len(targets)} هدف و"
                    f"{len(values)} قيمة — لازم يتساووا أو قيمة واحدة "
                    f"تتفكك", op)
            return ("assign_multi", targets, values, op.line)
        if self.peek().type == "??=":
            # تعيين عند الفراغ (موجة 42): س ??= قيمة = س = س ?: قيمة،
            # والقيمة مابتتقييمش لو س مش فاضي (دلالات إلفيس نفسها).
            # متغير بس: عنصر ق[مفتاح] كان هيتقييم مرتين، فبنرفضه
            # صراحة بدل ما نعمل أثر جانبي صامت.
            op = self.advance()
            if expr[0] != "var":
                raise self._err(
                    "«??=» بتشتغل على متغير بس: س ??= قيمة — لعنصر "
                    "قاموس اكتب ق[\"مفتاح\"] = ق[\"مفتاح\"] ?: قيمة", op)
            value = self.expression()
            return ("assign", expr, "=",
                    ("elvis", expr, value, op.line), op.line)
        if self.peek().type in ("=", "+=", "-=", "*=", "/=", "**=",
                                "%=", "//=", "&=", "|=", "^=",
                                "<<=", ">>="):
            op = self.advance()
            value = self.expression()
            if expr[0] in ("slice", "safe_slice"):
                raise self._err(
                    "ماينفعش تعين لشريحة [أ:ب] — عين لعنصر واحد ق[رقم] "
                    "أو ابن قائمة جديدة", op)
            if expr[0] not in ("var", "index", "safe_index"):
                raise self._err("التعيين لازم يكون لمتغير أو عنصر قائمة", op)
            if op.type == "=" and self.peek().type == "=":
                # تعيين متسلسل (موجة M): أ = ب = ق[0] = 5 — القيمة
                # بتتقيم مرة واحدة وتتعين لكل الأهداف بالترتيب.
                targets = [expr]
                while self.peek().type == "=":
                    if value[0] not in ("var", "index", "safe_index"):
                        raise self._err(
                            "هدف التعيين المتسلسل لازم يكون متغير "
                            "أو عنصر: أ = ب = 5", op)
                    targets.append(value)
                    self.advance()
                    value = self.expression()
                return ("assign_chain", targets, value, op.line)
            return ("assign", expr, op.type, value, op.line)
        return ("expr", expr, t.line)

    # expressions, lowest -> highest precedence
    _YIELD_OPERAND_STARTS = frozenset((
        "NUMBER", "STRING", "IDENT", "TRUE", "FALSE", "NULL", "(", "[",
        "{", "-", "NOT", "!", "~", "++", "--", "FUN", "ASYNC", "AWAIT",
        "LAUNCH", "CANCEL", "SCOPE", "MATCH", "SEARCH", "HEADING",
        "SUBTITLE", "CARD", "ROW", "COLUMN", "BUTTON", "ICON", "SPACER",
        "PAGE", "CHIP", "BADGE", "AVATAR", "DIALOG", "SHEET", "TOAST",
        "GROUP"))

    def expression(self):
        t = self.peek()
        if t.type == "YIELD":
            # ولد قيمة / ولد من قابل_للتكرار / ولد لوحدها (فاضي).
            # تعبير بأضعف أسبقية: «س = ولد 1 + 2» بيولد 3، و«1 + ولد 2»
            # محتاجة أقواس «1 + (ولد 2)» زي بايثون.
            self.advance()
            delegate = bool(self.match("FROM"))
            nxt = self.peek()
            if delegate:
                return ("yield", self.expression(), t.line, True)
            if nxt.line == t.line and \
                    nxt.type in self._YIELD_OPERAND_STARTS:
                return ("yield", self.expression(), t.line, False)
            return ("yield", None, t.line, False)
        return self.ternary_expr()

    def ternary_expr(self):
        """شرط ? أ : ب (أو ؟ العربية) — الفرع اللي مش مختار مايتقييمش.

        التمييز عن اللي شبهها: «أ ?: ب» إلفيس (؟: لازقة أو ؟ بعدها : على
        طول) و«نص؟» نوع قابل للفراغ في سياق الأنواع بس، فـ ؟ في تعبير
        وبعدها قيمة تبقى شرطي ثلاثي. يمين-تجميعي: أ ? ب : ج ? د : هـ.
        """
        left = self.elvis_expr()
        t = self.peek()
        if t.type == "?":
            self.advance()
            then = self.expression()
            if not self.match(":"):
                raise self._err(
                    "الشرطي «شرط ? قيمة : قيمة» ناقصه «:» قبل قيمة "
                    "الفرع التاني", self.peek())
            return ("ternary", left, then, self.expression(), t.line)
        return left

    def elvis_expr(self):
        """أ ?: ب — لو أ فاضي خد ب (ب مابتتقييمش لو أ مش فاضي).

        موجة 42: «أ ?? ب» و«أ ؟؟ ب» نفس المعنى بالظبط (المحلل اللفظي
        بيحولهم لنفس الرمز)، والأنبوب |> بيربط أقوى من إلفيس:
        «ق |> طول ?: 0» معناها «(ق |> طول) ?: 0».
        """
        left = self.pipe_expr()
        t = self.peek()
        if t.type == "?:" or (t.type == "?" and self.peek(1).type == ":"):
            self.advance()
            if t.type == "?":
                self.advance()
            return ("elvis", left, self.elvis_expr(), t.line)
        return left

    def pipe_expr(self):
        """أنبوب (موجة 42): قيمة |> دالة = دالة(قيمة)، وقيمة |>
        دالة(أ، ب) = دالة(قيمة، أ، ب) — القيمة بتبقى أول وسيط.
        بيتسلسل شمال ليمين: ق |> صفي(...) |> رتب. اليمين لازم يكون
        دالة أو نداء دالة أو لامبدا سهمية، مش قيمة حرفية. التفكيك
        لعقد نداء عادية، فالمفسر والمولد بيشوفوا نفس الكود.
        الأنبوب أضعف من المقارنة: «(ق |> طول) > 2» بالأقواس.
        """
        left = self.or_expr()
        while self.peek().type == "|>":
            op = self.advance()
            rhs = self.postfix()
            if rhs[0] in ("num", "str", "bool", "null", "list", "dict",
                          "set"):
                raise self._err(
                    "الأنبوب |> بيمرر القيمة لدالة: قيمة |> دالة أو "
                    "قيمة |> دالة(وسائط) أو قيمة |> س => س * 2", op)
            if rhs[0] in ("call", "safe_call"):
                kind, callee, args, line = rhs[0], rhs[1], rhs[2], rhs[3]
                rest = rhs[4:]
                left = (kind, callee, [left] + list(args), line) + rest
            else:
                left = ("call", rhs, [left], op.line)
        return left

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

    # عمليات بتات (موجة 14) بأسبقية بايثون: | أضعف من ^ أضعف من &
    # أضعف من المساواة، والإزاحة << >> بين المقارنة والجمع.
    def bit_or_expr(self):
        left = self.bit_xor_expr()
        while self.peek().type == "|":
            op = self.advance()
            left = ("bin", "|", left, self.bit_xor_expr(), op.line)
        return left

    def bit_xor_expr(self):
        left = self.bit_and_expr()
        while self.peek().type == "^":
            op = self.advance()
            left = ("bin", "^", left, self.bit_and_expr(), op.line)
        return left

    def bit_and_expr(self):
        left = self.comparison()
        while self.peek().type == "&":
            op = self.advance()
            left = ("bin", "&", left, self.comparison(), op.line)
        return left

    def shift_expr(self):
        left = self.range_expr()
        while self.peek().type in ("<<", ">>"):
            op = self.advance()
            left = ("bin", op.type, left, self.range_expr(), op.line)
        return left

    def equality(self):
        # المساواة أضعف من البتات: 1 | 2 & 3 == 3 معناها (1 | (2 & 3)) == 3
        left = self.bit_or_expr()
        while self.peek().type in ("==", "!="):
            op = self.advance()
            left = ("bin", op.type, left, self.bit_or_expr(), op.line)
        return left

    def comparison(self):
        # مقارنات متسلسلة زي بايثون: 1 <= س <= 10 معناها (1 <= س) و (س <= 10)
        # ملحوظة: الحد الأوسط بيتحسب مرتين لو فيه نداء دالة
        left = self.shift_expr()
        parts = []
        while True:
            t = self.peek()
            if t.type in ("<", ">", "<=", ">="):
                # < ممكن تكون بداية وسائط نوع لنداء عام اتعالجت في postfix
                self.advance()
                right = self.shift_expr()
                parts.append(("bin", t.type, left, right, t.line))
                left = right
            elif t.type == "IN":
                self.advance()
                right = self.shift_expr()
                parts.append(("bin", "in", left, right, t.line))
                left = right
            elif t.type == "NOTIN" or \
                    (t.type == "NOT" and self.peek(1).type == "IN"):
                self.advance()
                if t.type == "NOT":
                    self.advance()
                right = self.shift_expr()
                parts.append(("bin", "notin", left, right, t.line))
                left = right
            else:
                break
        if not parts:
            return left
        result = parts[0]
        for part in parts[1:]:
            result = ("bin", "and", result, part, part[4])
        return result

    def range_expr(self):
        """1..3 شامل الطرفين، 1..<3 من غير الأخير، [خطوة س]."""
        left = self.additive()
        t = self.peek()
        if t.type in ("..", "..<"):
            self.advance()
            right = self.additive()
            step = self.additive() if self.match("STEP") else None
            if self.peek().type in ("..", "..<"):
                raise self._err("المدى مايتكررش — اكتب مدى واحد بس", self.peek())
            return ("range", left, right, t.type == "..", step, t.line)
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

    def power_expr(self):
        """أ ** ب: أقوى من * ويمين-تجميعي (2**3**2 = 2**(3**2)).

        الأس بياخد عامل أحادي: 2**-2 شغالة، و-2**2 = -(2**2) لأن
        السالب الأحادي بره القوة على الشمال (زي بايثون).
        """
        left = self._prefix_atom()
        t = self.peek()
        if t.type == "**":
            self.advance()
            return ("bin", "**", left, self.unary(), t.line)
        return left

    def unary(self):
        t = self.peek()
        if t.type in ("-", "NOT", "!", "~"):
            self.advance()
            return ("unary", t.type, self.unary(), t.line)
        if t.type in ("++", "--"):
            self.advance()
            target = self.postfix()
            if target[0] == "num":
                # --3.5 نفي مزدوج قديم مش نقصان: مايتكسرش
                if t.type == "--":
                    return ("unary", "-",
                            ("unary", "-", target, t.line), t.line)
                return target
            if target[0] not in ("var", "index", "safe_index"):
                raise self._err(
                    f"«{t.type}» بتشتغل على متغير أو عنصر: {t.type}س أو "
                    f"ق[0]{t.type}", t)
            return ("incdec", target, 1 if t.type == "++" else -1,
                    True, t.line)
        return self.power_expr()

    def _prefix_atom(self):
        """انتظر/اطلق/الغاء + postfix، أو postfix عادي (أساس القوة)."""
        t = self.peek()
        if t.type == "AWAIT":
            self.advance()
            return ("await", self._prefix_atom(), t.line)
        if t.type == "LAUNCH":
            if self.peek(1).type in ("=", "+=", "-=", "*=", "/=", "**=",
                                     "%=", "//=", "&=", "|=", "^=",
                                     "<<=", ">>=", "++", "--",
                                     "+", "-", "*", "/", "%", "**", ")", "]",
                                     ",", "}", "EOF", ".", "?", "?:", "?.",
                                     "==", "!=", "<", ">", "<=", ">=",
                                     "AND", "OR", ":", "ELSE", "CATCH",
                                     "FINALLY"):
                return self.postfix()  # متغير اسمه اطلق
            self.advance()
            if self.peek().type == "{":
                body = self.block()
                return ("launch", ("lambda", [], body, t.line), t.line)
            return ("launch", self.postfix(), t.line)
        if t.type == "CANCEL":
            if self.peek(1).type not in ("IDENT", "("):
                return self.postfix()  # متغير اسمه الغاء
            self.advance()
            return ("cancel_expr", self.postfix(), t.line)
        return self.postfix()

    def parse_call_args(self):
        """(قيم، اسم = قيمة، اسم: قيمة) -> ([قيم], {اسم: قيمة})"""
        self.expect("(", "(")
        args, kwargs = [], {}
        if self.peek().type != ")":
            while True:
                t = self.peek()
                if t.type == "...":
                    if kwargs:
                        raise SahlError(
                            "الانتشار (...قائمة) لازم ييجي قبل المعاملات "
                            "المسماة", t.line)
                    self.advance()
                    args.append(("spread", self.expression(), t.line))
                elif (t.type == "IDENT" or (isinstance(t.value, str)
                        and t.value[:1].isalpha())) \
                        and self.peek(1).type in ("=", ":"):
                    self.advance(); self.advance()
                    if t.value in kwargs:
                        raise SahlError(
                            f"المعامل المسمى «{t.value}» مكرر في النداء", t.line)
                    kwargs[t.value] = self.expression()
                elif kwargs:
                    raise SahlError(
                        "القيم الموضعية لازم تيجي قبل المعاملات المسماة",
                        t.line)
                else:
                    args.append(self.expression())
                if not self.match(","):
                    break
                if self.peek().type == ")":
                    break
        self.expect(")", ")")
        return args, kwargs

    @staticmethod
    def _call_node(callee, args, kwargs, line, type_args=None, safe=False):
        kind = "safe_call" if safe else "call"
        if kwargs:
            return (kind, callee, args, line, type_args, kwargs)
        if type_args is not None:
            return (kind, callee, args, line, type_args)
        return (kind, callee, args, line)

    def _try_generic_call(self, expr, safe=False):
        """اسم<نوع>(...) — محاولة تخمينية؛ لو مش نداء عام يرجع None ويرجع المؤشر."""
        if expr[0] not in ("var", "index", "safe_index") or self.peek().type != "<":
            return None
        saved = self.pos
        try:
            self.advance()  # <
            type_args = [self.parse_type()]
            while self.match(","):
                type_args.append(self.parse_type())
            self.expect(">", ">")
            if self.peek().type != "(":
                raise self._err("مش نداء", self.peek())
        except SahlError:
            self.pos = saved
            return None
        line = self.peek().line
        args, kwargs = self.parse_call_args()
        return self._call_node(expr, args, kwargs, line, type_args, safe)

    def _index_or_slice(self, expr, safe, line):
        """بعد «[»: عنصر ق[رقم] أو شريحة ق[بداية:نهاية:خطوة] (أي جزء اختياري).

        النهاية مش شاملة، والسالب من الآخر: ق[-3:-1]، ق[::-1] عكس.
        """
        start = None
        if self.peek().type not in (":", "]"):
            start = self.expression()
        if not self.match(":"):
            if start is None:
                raise self._err("كنت مستني رقم عنصر أو شريحة [أ:ب] جوه []",
                                self.peek())
            self.expect("]", "]")
            return ("safe_index" if safe else "index", expr, start, line)
        end = step = None
        if self.peek().type not in (":", "]"):
            end = self.expression()
        if self.match(":"):
            if self.peek().type != "]":
                step = self.expression()
        self.expect("]", "]")
        return ("safe_slice" if safe else "slice",
                expr, start, end, step, line)

    def postfix(self):
        expr = self.primary()
        safe_chain = False
        while True:
            if self.peek().type in ("++", "--") and \
                    self.peek().line == self.toks[self.pos - 1].line:
                op = self.advance()
                if expr[0] not in ("var", "index", "safe_index"):
                    raise self._err(
                        f"«{op.type}» بتشتغل على متغير أو عنصر: س{op.type} "
                        f"أو ق[0]{op.type}", op)
                expr = ("incdec", expr, 1 if op.type == "++" else -1,
                        False, op.line)
                continue
            generic = self._try_generic_call(expr, safe_chain)
            if generic is not None:
                expr = generic
            elif self.peek().type == "?.":
                line = self.advance().line
                safe_chain = True
                if self.peek().type == "(":
                    args, kwargs = self.parse_call_args()
                    expr = self._call_node(expr, args, kwargs, line, safe=True)
                elif self.peek().type == "[":
                    self.advance()
                    expr = self._index_or_slice(expr, True, line)
                else:
                    key = self.peek()
                    if key.type != "IDENT" and key.type not in KEYWORDS.values():
                        raise SahlError("كنت مستني اسم خاصية بعد ?.", line)
                    self.advance()
                    expr = ("safe_index", expr, ("str", key.value, line), line)
            elif self.peek().type == "(" and \
                    self.peek().line == self.toks[self.pos - 1].line:
                line = self.peek().line
                args, kwargs = self.parse_call_args()
                expr = self._call_node(expr, args, kwargs, line,
                                       safe=safe_chain)
            elif self.peek().type == "[" and \
                    self.peek().line == self.toks[self.pos - 1].line:
                line = self.advance().line
                expr = self._index_or_slice(expr, safe_chain, line)
            elif self.peek().type == ".":
                line = self.advance().line
                key = self.peek()
                if key.type not in ("IDENT",) and key.type not in KEYWORDS.values():
                    raise SahlError("كنت مستني اسم خاصية بعد النقطة", line)
                self.advance()
                kind = "safe_index" if safe_chain else "index"
                expr = (kind, expr, ("str", key.value, line), line)
            else:
                return expr

    def _match_expr(self, line):
        """طابق قيمة { حالة نمط [لو شرط] => تعبير ... } كتعبير بيرجع قيمة."""
        subject = self.expression()
        self.expect("{", "{ بعد قيمة طابق")
        cases = []
        while self.peek().type not in ("}", "EOF"):
            self.expect("CASE", "حالة")
            patterns = [self.parse_pattern()]
            while self.match("OR"):
                patterns.append(self.parse_pattern())
            guard = self.expression() if self.match("IF") else None
            if not self.match("=>"):
                raise SahlError(
                    "طابق كتعبير بيستخدم => بعد كل حالة: حالة 1 => \"واحد\"",
                    self.peek().line)
            cases.append((patterns, guard, self.expression()))
        self.expect("}", "}")
        if not cases:
            raise SahlError("طابق لازم يبقى فيه حالة واحدة على الأقل", line)
        return ("match_expr", subject, cases, line)

    def _string_node(self, text, line):
        """نص فيه $اسم أو ${تعبير} -> عقدة interp، غير كده str عادية."""
        if "$" not in text and ESCAPED_DOLLAR not in text:
            return ("str", text, line)
        parts, buf, i, n = [], [], 0, len(text)
        while i < n:
            c = text[i]
            if c == ESCAPED_DOLLAR:
                # ترميز البادئة من المحلل اللفظي (موجة D):
                # علامة+"$" = دولار حرفي من \$، علامة مضاعفة =
                # الحرف الحرفي U+E000 نفسه، علامة وحيدة (توافق
                # خلفي لعقد مبنية برمجياً) = دولار حرفي
                nxt = text[i + 1] if i + 1 < n else ""
                if nxt == "$":
                    buf.append("$"); i += 2
                elif nxt == ESCAPED_DOLLAR:
                    buf.append(ESCAPED_DOLLAR); i += 2
                else:
                    buf.append("$"); i += 1
                continue
            if c == "$" and i + 1 < n and text[i + 1] == "$":
                buf.append("$"); i += 2; continue
            if c == "$" and i + 1 < n and text[i + 1] == "{":
                depth, j, quote = 1, i + 2, None
                while j < n and depth:
                    ch = text[j]
                    if quote:
                        if ch == "\\":
                            j += 1
                        elif ch == quote:
                            quote = None
                    elif ch in "\"'":
                        quote = ch
                    elif ch in _SMART_QUOTES:
                        # موجة EE: } جوه نص ذكي التنصيص مش قفل تضمين
                        quote = _SMART_QUOTES[ch]
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                if depth:
                    raise SahlError("تضمين ${...} في النص مش مقفول بـ }", line)
                inner = text[i + 2:j].strip()
                if not inner:
                    raise SahlError("تضمين ${} فاضي في النص", line)
                if buf:
                    parts.append("".join(buf)); buf = []
                sub = Parser(tokenize(inner))
                expr = sub.expression()
                if sub.peek().type != "EOF":
                    raise SahlError(
                        f"تعبير التضمين ${{{inner}}} مش مفهوم", line)
                parts.append(_shift_lines(expr, line))
                i = j + 1; continue
            if c == "$" and i + 1 < n and (text[i + 1].isalpha()
                                           or text[i + 1] == "_"):
                j = i + 1
                while j < n and is_ident_part(text[j]):
                    j += 1
                if buf:
                    parts.append("".join(buf)); buf = []
                parts.append(("var", normalize_ident(text[i + 1:j]),
                              line))
                i = j; continue
            buf.append(c); i += 1
        if buf:
            parts.append("".join(buf))
        if all(isinstance(p, str) for p in parts):
            return ("str", "".join(parts), line)
        return ("interp", parts, line)

    def _lambda_node(self, params_tuple, body, line):
        """عقدة لامبدا من ناتج parse_params (نفس إضافات دالة(...))."""
        (params, param_types, param_defaults, variadic,
         kwargs_param, keyword_only) = params_tuple
        extras = {}
        if param_types:
            extras["param_types"] = param_types
        if param_defaults:
            extras["param_defaults"] = param_defaults
        if variadic:
            extras["variadic"] = variadic
        if kwargs_param:
            extras["kwargs_param"] = kwargs_param
        if keyword_only:
            extras["keyword_only"] = list(keyword_only)
        base = ("lambda", params, body, line)
        return base + (extras,) if extras else base

    def _arrow_body(self, line):
        """جسم اللامبدا السهمية: { جمل } أو تعبير واحد بيرجع قيمته.
        القاموس كقيمة مرجعة محتاج أقواس: س => ({مفتاح: قيمة}) لأن
        { لوحدها بتتقرا كتلة جمل."""
        if self.peek().type == "{":
            return self.block()
        return [("return", self.expression(), line)]

    def _comprehension(self, kind, elem, key, line):
        """استيعاب (موجة 42): [تعبير كرر س في ق لو شرط] وقاموس
        {مفتاح: قيمة كرر ...} وطقم {تعبير كرر ...}، وبنود كرر/لو
        متعددة متداخلة. بيتفكك لنداء لامبدا فورية بتبني النتيجة
        بحلقات عادية، فالمفسر والمولد والفحص الدلالي بيشوفوا عقد
        موجودة أصلاً ونفس الدلالات في APK. متغير الحلقة محلي جوه
        الاستيعاب ومش بيغير متغير بنفس الاسم بره."""
        clauses = []
        while self.peek().type == "FOR":
            self.advance()
            var = self.expect("IDENT", "اسم متغير الاستيعاب بعد كرر")
            self.expect("IN", "في بعد متغير الاستيعاب")
            iterable = self.expression()
            cond = self.expression() if self.match("IF") else None
            clauses.append((var.value, iterable, cond, var.line))
        if not clauses:
            raise self._err("الاستيعاب لازم يبقى فيه كرر س في قائمة",
                            self.peek())
        self._comp_counter += 1
        res = f"__استيعاب_{line}_{self._comp_counter}"
        res_var = ("var", res, line)
        if kind == "dict":
            inner = ("assign", ("index", res_var, key, line), "=",
                     elem, line)
            init = ("dict", [], line)
        else:
            inner = ("expr", ("call", ("var", "ضيف", line),
                              [res_var, elem], line), line)
            init = (("list", [], line) if kind == "list" else
                    ("call", ("var", "طقم", line), [], line))
        stmt = inner
        for var_name, iterable, cond, var_line in reversed(clauses):
            body = [stmt]
            if cond is not None:
                body = [("if", cond, body, None, var_line)]
            stmt = ("for_in", var_name, iterable, body, var_line)
        lam = ("lambda", [], [("let", res, init, line, None), stmt,
                              ("return", res_var, line)], line)
        return ("call", lam, [], line)

    def primary(self):
        t = self.advance()
        if t.type == "NUMBER":
            return ("num", t.value, t.line)
        if t.type == "STRING":
            return self._string_node(t.value, t.line)
        if t.type == "MATCH":
            return self._match_expr(t.line)
        if t.type == "SCOPE" and self.peek().type == "{":
            return ("scope_expr", self.block(), t.line)
        if t.type in ("CANCEL", "LAUNCH", "SCOPE"):
            return ("var", t.value, t.line)
        if t.type == "TRUE":
            return ("bool", True, t.line)
        if t.type == "FALSE":
            return ("bool", False, t.line)
        if t.type == "NULL":
            return ("null", t.line)
        if t.type == "IDENT":
            if self.peek().type == "=>":
                # لامبدا سهمية بمعامل واحد (موجة 42): س => س * 2
                self.advance()
                return ("lambda", [t.value], self._arrow_body(t.line),
                        t.line)
            return ("var", t.value, t.line)
        if t.type == "SEARCH":  # بحث("تلميح") كقيمة: متغير حقل = بحث("دور...")
            return ("var", "بحث", t.line)
        if t.type in ("HEADING", "SUBTITLE", "CARD", "ROW", "COLUMN",
                      "BUTTON", "ICON", "SPACER", "PAGE", "CHIP", "BADGE",
                      "AVATAR", "DIALOG", "SHEET", "TOAST", "GROUP",
                      "CANCEL", "LAUNCH", "SCOPE"):  # أسماء سياقية قديمة
            # كلمة واجهة كاسم دالة/متغير في تعبير: وصف(2)
            return ("var", t.value, t.line)
        if t.type in ("FUN", "ASYNC"):  # دالة مجهولة: دالة(س) { رجع س * 2 }
            is_async = t.type == "ASYNC"
            if is_async:
                self.expect("FUN", "دالة بعد غير_متزامن")
            type_params, type_bounds, type_variance = self.parse_type_params()
            (params, param_types, param_defaults, variadic,
             kwargs_param, keyword_only) = self.parse_params()
            return_type = self.parse_type() if self.match(":") else None
            extras = {}
            if type_params:
                extras["type_params"] = type_params
            if type_bounds:
                extras["type_bounds"] = type_bounds
            if type_variance:
                extras["type_variance"] = type_variance
            if param_types:
                extras["param_types"] = param_types
            if param_defaults:
                extras["param_defaults"] = param_defaults
            if return_type:
                extras["return_type"] = return_type
            if is_async:
                extras["is_async"] = True
            if variadic:
                extras["variadic"] = variadic
            if kwargs_param:
                extras["kwargs_param"] = kwargs_param
            if keyword_only:
                extras["keyword_only"] = list(keyword_only)
            base = ("lambda", params, self.block(), t.line)
            return base + (extras,) if extras else base
        if t.type == "(":
            # لامبدا سهمية بمعاملات (موجة 42): (أ، ب = 1) => أ + ب —
            # محاولة تخمينية: لو مفيش => بعد القوس نرجع ونقراها
            # تعبيراً مجمعاً زي ما كانت بالظبط.
            saved = self.pos
            try:
                self.pos -= 1
                params_tuple = self.parse_params()
                if self.peek().type != "=>":
                    raise self._err("مش لامبدا سهمية", self.peek())
                self.advance()
                return self._lambda_node(params_tuple,
                                         self._arrow_body(t.line),
                                         t.line)
            except SahlError:
                self.pos = saved
            expr = self.expression()
            self.expect(")", ")")
            return expr
        if t.type == "[":
            items = []
            if self.peek().type != "]":
                while True:
                    if self.peek().type == "...":
                        line = self.advance().line
                        items.append(("spread", self.expression(), line))
                    else:
                        items.append(self.expression())
                        if len(items) == 1 and \
                                self.peek().type == "FOR":
                            node = self._comprehension(
                                "list", items[0], None, t.line)
                            self.expect("]", "] بعد الاستيعاب")
                            return node
                    if not self.match(","):
                        break
                    if self.peek().type == "]":
                        break
            self.expect("]", "]")
            return ("list", items, t.line)
        if t.type == "{":
            # {مفتاح: قيمة} قاموس، {قيمة، قيمة} طقم (مجموعة فريدة).
            # {} الفاضي قاموس زي ما كان؛ الطقم الفاضي طقم().
            pairs, items, pending, mode = [], [], [], None
            if self.peek().type != "}":
                while True:
                    if self.peek().type == "...":
                        line = self.advance().line
                        spread = ("spread", self.expression(), line)
                        if mode == "dict":
                            pairs.append((spread, None))
                        elif mode == "set":
                            items.append(spread)
                        else:
                            pending.append(spread)
                    else:
                        first = self.expression()
                        if self.peek().type == ":":
                            if mode == "set":
                                raise self._err(
                                    "ماينفعش تخلط طقم {1، 2} وقاموس "
                                    "{مفتاح: قيمة} في نفس الأقواس", t)
                            mode = "dict"
                            pairs.extend((sp, None) for sp in pending)
                            pending = []
                            self.advance()
                            value = self.expression()
                            if len(pairs) == 0 and \
                                    self.peek().type == "FOR":
                                node = self._comprehension(
                                    "dict", value, first, t.line)
                                self.expect("}", "} بعد الاستيعاب")
                                return node
                            pairs.append((first, value))
                        else:
                            if mode == "dict":
                                raise self._err(
                                    "ماينفعش تخلط قاموس {مفتاح: قيمة} "
                                    "وطقم {1، 2} في نفس الأقواس", t)
                            mode = "set"
                            items.extend(pending)
                            pending = []
                            if len(items) == 0 and \
                                    self.peek().type == "FOR":
                                node = self._comprehension(
                                    "set", first, None, t.line)
                                self.expect("}", "} بعد الاستيعاب")
                                return node
                            items.append(first)
                    if not self.match(","):
                        break
                    if self.peek().type == "}":
                        break
            self.expect("}", "}")
            if pending:
                # {...ق} لوحده: انتشار قاموس زي ما كان قبل الطقم
                pairs.extend((sp, None) for sp in pending)
            if mode == "set":
                return ("set", items, t.line)
            return ("dict", pairs, t.line)
        if t.type == "...":
            raise self._err(
                "الانتشار (...قائمة) بيشتغل جوه قائمة [...ق] أو قاموس "
                "{...ق} أو نداء دالة ف(...ق) بس", t)
        raise self._err(f"تعبير مش مفهوم عند {self._describe(t)}", t)
