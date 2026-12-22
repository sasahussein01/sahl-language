"""مفسر سهل: ينفذ AST مباشرة (مع استيراد ملفات متعددة)."""
import math
import os
import sys
import threading
from concurrent.futures import Future

from .ast_utils import split_type, stmt_extras
from .builtins import check_arity, make_builtins, to_text, truthy
from .errors import SahlError
from .lexer import tokenize
from .parser import Parser
from .stdlib_registry import canonical_module, make_modules

SUPER_NAMES = ("الأب", "فوق", "super")
INIT_NAMES = ("انشئ", "بناء")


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
        self.types = {}  # اسم -> تلميح نوع معلن (لفحص التعيين بعدين)

    def set_type(self, name, hint):
        if hint:
            self.types[name] = hint

    def lookup_type(self, name):
        if name in self.types:
            return self.types[name]
        return self.parent.lookup_type(name) if self.parent else None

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
    def __init__(self, name, params, body, closure, extras=None, owner=None):
        self.name, self.params, self.body, self.closure = name, params, body, closure
        extras = extras or {}
        self.type_params = extras.get("type_params", [])
        self.param_types = extras.get("param_types", {})
        self.return_type = extras.get("return_type")
        self.is_async = bool(extras.get("is_async"))
        self.is_abstract = bool(extras.get("is_abstract")) or body is None
        self.owner = owner  # SahlClass لو دي دالة عضو


class SahlThrow(Exception):
    def __init__(self, value):
        self.value = value
        super().__init__(to_text(value))


class SahlClass:
    """صنف/واجهة/تعداد/صنف بيانات. fields: [(اسم، تعبير_افتراضي، نوع)]"""

    def __init__(self, name, fields, methods, closure, extras=None,
                 parent=None, interfaces=None):
        extras = extras or {}
        self.name, self.fields, self.methods, self.closure = \
            name, fields, methods, closure
        self.kind = extras.get("kind", "class")  # class|interface|enum|data
        self.parent = parent
        self.parent_type_args = extras.get("parent_type_args", [])
        self.interfaces = interfaces or []
        self.type_params = extras.get("type_params", [])
        self.is_abstract = bool(extras.get("is_abstract")) or self.kind == "interface"
        self.data_fields = extras.get("data_fields", [])
        self.enum_members = {}   # اسم -> SahlEnumValue
        self.constants = {}      # ثوابت واجهة
        for fn in self.methods.values():
            fn.owner = self

    def ancestors(self):
        out, cls = [], self.parent
        while cls is not None:
            out.append(cls)
            cls = cls.parent
        return out

    def all_interfaces(self):
        out, seen = [], set()

        def visit(iface):
            if id(iface) in seen:
                return
            seen.add(id(iface))
            out.append(iface)
            for parent_iface in iface.interfaces:
                visit(parent_iface)

        for cls in [self] + self.ancestors():
            for iface in cls.interfaces:
                visit(iface)
        return out

    def lookup_method(self, name):
        for cls in [self] + self.ancestors():
            if name in cls.methods:
                return cls.methods[name]
        for iface in self.all_interfaces():
            fn = iface.methods.get(name)
            if fn is not None and not fn.is_abstract:
                return fn  # دالة افتراضية في واجهة
        return None

    def all_fields(self):
        """حقول الأب الأول، والابن يغلب عند تكرار الاسم. [(اسم، افتراضي، نوع، مالك)]"""
        merged, order = {}, []
        for cls in reversed([self] + self.ancestors()):
            for fname, fdefault, ftype in cls.fields:
                if fname not in merged:
                    order.append(fname)
                merged[fname] = (fname, fdefault, ftype, cls)
        return [merged[n] for n in order]

    def is_subtype_of(self, other):
        if self is other:
            return True
        if other in self.ancestors():
            return True
        return other in self.all_interfaces()

    def required_methods(self):
        """دوال مجردة/واجهة لازم الصنف الخرساني ينفذها."""
        required = {}
        for cls in [self] + self.ancestors():
            for mname, fn in cls.methods.items():
                if fn.is_abstract and mname not in required:
                    required[mname] = fn
        for iface in self.all_interfaces():
            for mname, fn in iface.methods.items():
                if fn.is_abstract and mname not in required:
                    required[mname] = fn
        return {n: f for n, f in required.items()
                if (self.lookup_method(n) is None
                    or self.lookup_method(n).is_abstract)}


class SahlInstance:
    def __init__(self, cls, type_args=None):
        self.cls = cls
        self.fields = {}
        self.type_args = list(type_args or [])
        self.super_inits_called = set()  # id أصناف الأب اللي انشئها اتنادى


class SahlEnumValue(SahlInstance):
    def __init__(self, cls, member, value, ordinal):
        super().__init__(cls)
        self.member, self.value, self.ordinal = member, value, ordinal
        self.fields = {"الاسم": member, "القيمة": value, "الترتيب": ordinal,
                       "name": member, "value": value, "ordinal": ordinal}


class BoundMethod:
    def __init__(self, instance, fn):
        self.instance, self.fn = instance, fn


class SuperProxy:
    """الأب/فوق/super جوه دالة عضو: دوال وحقول الأب (أو افتراضيات الواجهة)."""

    def __init__(self, instance, start_class, interfaces=None):
        self.instance = instance
        self.start_class = start_class
        self.interfaces = interfaces or []


class SahlFuture:
    """نتيجة دالة غير_متزامن — انتظر بيستناها."""

    def __init__(self, future):
        self.future = future


class Interpreter:
    def __init__(self, out=None):
        self.out = out if out is not None else sys.stdout
        self.globals = Env()
        self.theme = None
        self.current_page = None
        for name, fn in make_builtins(self.out, self._after, self._background).items():
            self.globals.set(name, ("builtin", fn))
        self.modules = make_modules()
        self.type_aliases = {}  # اسم_نوع -> نوع
        self.classes = {}       # اسم -> SahlClass (لفحص الأنواع)
        # نوع() يعرف الأصناف والتعداد والمستقبل، مش بس القيم الأساسية
        def b_type(args, line):
            check_arity(args, 1, "نوع", line)
            return self.value_type_name(args[0])
        self.globals.set("نوع", ("builtin", b_type))
        self.globals.set("type", ("builtin", b_type))

        def b_is_type(args, line):
            check_arity(args, 2, "من_نوع", line)
            try:
                self.check_value_type(args[0], to_text(args[1]), line)
                return True
            except SahlError:
                return False
        def b_text(args, line):
            check_arity(args, 1, "نص", line)
            return self.fmt(args[0])
        self.globals.set("نص", ("builtin", b_text))
        self.globals.set("str", ("builtin", b_text))
        self.globals.set("من_نوع", ("builtin", b_is_type))
        self.globals.set("is_type", ("builtin", b_is_type))

    # ---------- أنواع وقت التشغيل ----------
    def value_type_name(self, v):
        if v is None:
            return "فاضي"
        if isinstance(v, bool):
            return "منطقي"
        if isinstance(v, (int, float)):
            return "رقم"
        if isinstance(v, str):
            return "نص"
        if isinstance(v, list):
            return "قائمة"
        if isinstance(v, dict):
            return "قاموس"
        if isinstance(v, SahlEnumValue):
            return v.cls.name
        if isinstance(v, SahlInstance):
            return v.cls.name
        if isinstance(v, SahlClass):
            return "صنف"
        if isinstance(v, SahlFuture):
            return "مستقبل"
        return "دالة"

    def resolve_type(self, hint, bindings=None):
        """يبدل معاملات النوع ويفك اسم_نوع (مع الحفاظ على ؟)."""
        if not hint:
            return hint
        bindings = bindings or {}
        for _ in range(20):
            base, args, nullable = split_type(hint)
            if base in bindings and bindings[base] and not args:
                hint = bindings[base] + ("؟" if nullable and not
                                        bindings[base].endswith("؟") else "")
                continue
            if base in self.type_aliases:
                target = self.type_aliases[base]
                if args:  # اسم_نوع عام مش مدعوم — الوسائط تتجاهل
                    target = target
                hint = target + ("؟" if nullable and not
                                 target.endswith("؟") else "")
                continue
            if args:
                resolved = [self.resolve_type(a, bindings) or a for a in args]
                hint = f"{base}<{'، '.join(resolved)}>" + ("؟" if nullable else "")
            return hint
        return hint

    def check_value_type(self, value, hint, line, what="", bindings=None):
        """فحص نوع وقت التشغيل. يرجع القيمة أو يرمي SahlError."""
        if not hint:
            return value
        resolved = self.resolve_type(hint, bindings)
        base, args, nullable = split_type(resolved)
        if value is None:
            if nullable or base in ("اي", "أي", "عنصر", "any", "فاضي"):
                return value
            raise SahlError(
                f"النوع غلط: {what or 'القيمة'} مستني «{hint}» بس جاله «فاضي» "
                f"(لو ممكن يبقى فاضي اكتب {hint}؟)", line)
        if base in ("اي", "أي", "عنصر", "any"):
            return value
        primitives = {"رقم": (int, float), "number": (int, float),
                      "نص": str, "string": str, "منطقي": bool, "bool": bool,
                      "قائمة": list, "list": list, "قاموس": dict, "dict": dict}
        ok = None
        if base in primitives:
            ok = isinstance(value, primitives[base]) and not (
                base in ("رقم", "number") and isinstance(value, bool))
            if ok and base in ("قائمة", "list") and args:
                for item in value:
                    self.check_value_type(item, args[0], line, what)
            if ok and base in ("قاموس", "dict") and len(args) > 1:
                for item in value.values():
                    self.check_value_type(item, args[1], line, what)
        elif base in self.classes:
            target = self.classes[base]
            ok = isinstance(value, SahlInstance) and value.cls.is_subtype_of(target)
            if ok and args and value.type_args and \
                    [self.resolve_type(a) for a in value.type_args] != args:
                ok = False
        elif bindings and base in bindings:
            ok = True  # معامل نوع مش مربوط — محو (erasure)
        if ok is None:
            raise SahlError(f"نوع مش معروف: «{base}»", line)
        if not ok:
            raise SahlError(
                f"النوع غلط: {what or 'القيمة'} مستني «{hint}» بس جاله "
                f"«{self.value_type_name(value)}»", line)
        return value

    def class_bindings(self, cls, type_args):
        """ربط معاملات نوع الصنف وأبوه: {نوع: رقم، ...}"""
        bindings = {p: None for p in cls.type_params}
        for param, arg in zip(cls.type_params, type_args or []):
            bindings[param] = arg
        if cls.parent is not None:
            parent_args = [self.resolve_type(a, bindings)
                           for a in cls.parent_type_args]
            for param, arg in zip(cls.parent.type_params, parent_args):
                bindings.setdefault(param, arg)
        return bindings

    def fmt(self, v):
        if isinstance(v, SahlEnumValue):
            return f"{v.cls.name}.{v.member}"
        if isinstance(v, SahlInstance) and v.cls.kind == "data":
            inner = "، ".join(f"{k}: {self.fmt(val)}"
                               for k, val in v.fields.items())
            return f"{v.cls.name}({inner})"
        if isinstance(v, SahlFuture):
            return "<مستقبل>"
        if isinstance(v, list):
            return "[" + "، ".join(self.fmt(x) for x in v) + "]"
        return to_text(v)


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

    _arity = staticmethod(check_arity)

    def run(self, source, base_dir=None, filename=None):
        """ينفذ مصدر؛ استورد "ملف.sahl" بيتحل نسبي لـ base_dir (أو مجلد العمل)."""
        from .project import load_source_program
        program = load_source_program(source, base_dir=base_dir,
                                      name=filename or "<source>")
        self.exec_block(program.stmts, self.globals)

    def run_file(self, path):
        """ينفذ ملف .sahl أو مجلد مشروع (sahl.json) مع كل مستورداته."""
        from .project import load_program, resolve_target
        from .semantic import check as semantic_check
        target = resolve_target(path)
        program = load_program(target.entry, project_mode=target.is_project)
        if target.is_project:
            semantic_check(program.stmts, project_mode=True,
                           imported_stmts=program.imported_stmts)
            if target.config is not None:
                self.theme = target.config.theme
        self.exec_block(program.stmts, self.globals)

    def exec_block(self, stmts, env):
        for stmt in stmts:
            self.exec_stmt(stmt, env)

    def _resolve_class_ref(self, name, env, line, what):
        try:
            ref = env.get(name, line)
        except SahlError:
            ref = self.classes.get(name)
        if not isinstance(ref, SahlClass):
            raise SahlError(f"{what} «{name}» مش معرف — عرفه قبل الصنف ده", line)
        return ref

    def _define_class(self, stmt, env):
        _, name, body, line = stmt[:4]
        extras = stmt_extras(stmt)
        kind = extras.get("kind", "class")
        parent = None
        if extras.get("parent"):
            parent = self._resolve_class_ref(extras["parent"], env, line, "الأب")
            if parent.kind in ("interface", "enum"):
                raise SahlError(
                    f"ماينفعش ترث من {'واجهة' if parent.kind == 'interface' else 'تعداد'} "
                    f"«{parent.name}» — الواجهة بتتنفذ بـ ينفذ", line)
        interfaces = []
        for iname in extras.get("interfaces", []):
            iface = self._resolve_class_ref(iname, env, line, "الواجهة")
            if iface.kind != "interface":
                raise SahlError(f"«{iname}» مش واجهة عشان تتنفذ بـ ينفذ", line)
            interfaces.append(iface)
        fields, methods, constants = [], {}, {}
        for member in body:
            if member[0] == "let":
                if kind == "interface":
                    constants[member[1]] = (self.eval(member[2], env)
                                            if member[2] is not None else None)
                else:
                    fields.append((member[1], member[2],
                                   member[4] if len(member) > 4 else None))
            elif member[0] == "fun":
                if kind == "data" and member[1] in INIT_NAMES:
                    raise SahlError(
                        "صنف_بيانات بيتبني لوحده من حقوله — مفيهوش دالة انشئ", line)
                methods[member[1]] = SahlFunction(
                    member[1], member[2], member[3], env, stmt_extras(member))
            else:
                raise SahlError("الصنف بيحتوي متغيرات ودوال بس", line)
        cls = SahlClass(name, fields, methods, env, extras, parent, interfaces)
        cls.constants = constants
        if kind == "enum":
            seen = set()
            for ordinal, (mname, mvalue) in enumerate(extras.get("enum_members", [])):
                if mname in seen:
                    raise SahlError(f"عضو تعداد مكرر: «{mname}»", line)
                seen.add(mname)
                value = self.eval(mvalue, env) if mvalue is not None else ordinal
                cls.enum_members[mname] = SahlEnumValue(cls, mname, value, ordinal)
            if not cls.enum_members:
                raise SahlError(f"التعداد «{name}» فاضي — حط عضو واحد على الأقل", line)
        # فرض التجريد: صنف خرساني لازم ينفذ دوال الواجهات والمجرد
        if kind in ("class", "data") and not cls.is_abstract:
            missing = sorted(cls.required_methods())
            if missing:
                raise SahlError(
                    f"الصنف «{name}» ناقصه تنفيذ: {'، '.join(missing)} "
                    f"(من واجهة أو صنف مجرد)", line)
        if kind == "class" and not cls.is_abstract:
            for mname, fn in methods.items():
                if fn.is_abstract:
                    raise SahlError(
                        f"الدالة المجردة «{mname}» لازم الصنف «{name}» يبقى "
                        f"مجرد صنف أو الدالة يبقى ليها جسم", line)
        env.set(name, cls)
        self.classes[name] = cls
        return cls

    def _values_equal(self, a, b):
        if isinstance(a, bool) != isinstance(b, bool):
            return False
        if isinstance(a, SahlEnumValue) or isinstance(b, SahlEnumValue):
            return a is b
        if isinstance(a, SahlInstance) and isinstance(b, SahlInstance):
            if a.cls.kind == "data" and a.cls is b.cls:
                return a.fields.keys() == b.fields.keys() and all(
                    self._values_equal(a.fields[k], b.fields[k]) for k in a.fields)
            return a is b
        return a == b

    def _match_pattern(self, pattern, value):
        """يرجع {ربط: قيمة} لو النمط طابق، أو None."""
        kind = pattern[0]
        if kind == "wildcard":
            return {}
        if kind == "var":
            return {pattern[1]: value}
        if kind == "lit":
            return {} if self._values_equal(value, self.eval(pattern[1], self.globals)) else None
        if kind == "enum":
            if isinstance(value, SahlEnumValue) and value.cls.name == pattern[1] \
                    and value.member == pattern[2]:
                return {}
            return None
        if kind == "type":
            try:
                self.check_value_type(value, pattern[1], None)
            except SahlError:
                return None
            return {pattern[2]: value} if pattern[2] != "_" else {}
        if kind == "list":
            if not isinstance(value, list) or len(value) != len(pattern[1]):
                return None
            bindings = {}
            for sub, item in zip(pattern[1], value):
                got = self._match_pattern(sub, item)
                if got is None:
                    return None
                bindings.update(got)
            return bindings
        return None

    def exec_stmt(self, stmt, env):
        kind = stmt[0]
        if kind == "let":
            _, name, value, line = stmt[:4]
            type_hint = stmt[4] if len(stmt) > 4 else None
            val = self.eval(value, env) if value is not None else None
            if type_hint and value is not None:
                self.check_value_type(val, type_hint, line, f"«{name}»")
                # استنتاج وسائط النوع من التلميح: متغير ب: صندوق<رقم> = صندوق(5)
                _base, targs, _n = split_type(self.resolve_type(type_hint))
                if targs and isinstance(val, SahlInstance) and not val.type_args:
                    val.type_args = targs
            env.set(name, val)
            env.set_type(name, type_hint)
        elif kind == "print":
            print(" ".join(self.fmt(self.eval(a, env)) for a in stmt[1]), file=self.out)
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
            _, name, params, body = stmt[:4]
            env.set(name, SahlFunction(name, params, body, env,
                                       stmt_extras(stmt)))
        elif kind == "type_alias":
            _, name, target, line = stmt
            if name in self.type_aliases or name in self.classes:
                raise SahlError(f"اسم النوع «{name}» معرف قبل كده", line)
            self.type_aliases[name] = target
        elif kind == "class":
            self._define_class(stmt, env)
        elif kind == "match":
            subject = self.eval(stmt[1], env)
            for patterns, guard, body in stmt[2]:
                bindings = None
                for pattern in patterns:
                    bindings = self._match_pattern(pattern, subject)
                    if bindings is not None:
                        break
                if bindings is None:
                    continue
                scope = Env(env)
                for bname, bvalue in bindings.items():
                    scope.set(bname, bvalue)
                if guard is not None and not truthy(self.eval(guard, scope)):
                    continue
                self.exec_block(body, scope)
                break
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
            mod = canonical_module(stmt[1])
            if mod not in self.modules:
                raise SahlError(
                    f"مفيش مكتبة اسمها «{stmt[1]}»، المتاح: رياضيات، نصوص، قوائم، وقت، "
                    f"أو ملف: استورد \"screens/home.sahl\"", stmt[2])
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
                hint = env.lookup_type(target[1])
                if hint:
                    self.check_value_type(val, hint, line, f"«{target[1]}»")
                env.assign(target[1], val, line)
            else:
                obj = self.eval(target[1], env)
                key = self.eval(target[2], env)
                if isinstance(obj, SuperProxy):
                    obj = obj.instance
                if isinstance(obj, SahlEnumValue):
                    raise SahlError("أعضاء التعداد ثوابت ماينفعش تتغير", line)
                if isinstance(obj, SahlInstance):
                    for fname, _d, ftype, _owner in obj.cls.all_fields():
                        if fname == key and ftype:
                            self.check_value_type(
                                val, ftype, line, f"«{key}»",
                                self.class_bindings(obj.cls, obj.type_args))
                    obj.fields[key] = val
                else:
                    try:
                        obj[key] = val
                    except Exception:
                        raise SahlError(f"مش قادر أعين العنصر {key!r}", line)
        elif kind == "app":
            self.exec_block(stmt[2], env)
        elif kind in ("card", "row", "column", "glass", "gradientcard"):
            self.exec_block(stmt[1], Env(env))
        elif kind == "group":
            if stmt[1] is not None:
                print(f"[مجموعة: {to_text(self.eval(stmt[1], env))}]", file=self.out)
            self.exec_block(stmt[2], Env(env))
        elif kind in ("heading", "subtitle"):
            print(to_text(self.eval(stmt[1], env)), file=self.out)
        elif kind == "button":
            print(f"[زر: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind in ("spacer", "lottie", "permission"):
            pass
        elif kind == "theme":
            self.theme = self.eval(stmt[1], env) if stmt[1][0] != "dict" else {
                self.eval(k, env): self.eval(v, env) for k, v in stmt[1][1]}
        elif kind == "animate":
            self.exec_block(stmt[2], Env(env))
        elif kind == "page":
            self.current_page = to_text(self.eval(stmt[1], env))
            print(f"[صفحة: {self.current_page}]", file=self.out)
            self.exec_block(stmt[3], Env(env))
        elif kind == "navigate":
            self.current_page = to_text(self.eval(stmt[1], env))
            print(f"[تنقل: {self.current_page}]", file=self.out)
        elif kind == "back":
            print("[رجوع]", file=self.out)
        elif kind in ("bottomnav", "tabs"):
            labels = [to_text(self.eval(s[1], env)) for s in stmt[1]
                      if s[0] == "navitem"]
            label = "شريط تنقل" if kind == "bottomnav" else "تبويبات"
            print(f"[{label}: {' | '.join(labels)}]", file=self.out)
        elif kind == "navitem":
            pass
        elif kind == "drawer":
            print("[درج]", file=self.out)
            self.exec_block(stmt[1], Env(env))
        elif kind in ("dialog", "confirm"):
            label = "حوار" if kind == "dialog" else "تأكيد"
            print(f"[{label}: {to_text(self.eval(stmt[1], env))}] "
                  f"{to_text(self.eval(stmt[2], env))}", file=self.out)
            for b in stmt[3]:
                if b[0] == "button":
                    print(f"[زر: {to_text(self.eval(b[1], env))}]", file=self.out)
                else:
                    self.exec_stmt(b, env)
        elif kind == "sheet":
            print(f"[شيت: {to_text(self.eval(stmt[1], env))}]", file=self.out)
            self.exec_block(stmt[2], Env(env))
        elif kind == "toast":
            print(f"[تنبيه: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind == "listview":
            self.exec_block(stmt[1], Env(env))
        elif kind == "listitem":
            print(f"[عنصر: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind == "search":
            print(f"[بحث: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind == "avatar":
            sub = f" — {to_text(self.eval(stmt[2], env))}" if stmt[2] is not None else ""
            print(f"[بروفايل: {to_text(self.eval(stmt[1], env))}{sub}]", file=self.out)
        elif kind == "chip":
            print(f"[شريحة: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind == "divider":
            print("---", file=self.out)
        elif kind == "badge":
            print(f"[شارة: {to_text(self.eval(stmt[1], env))}]", file=self.out)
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
            return SahlFunction("مجهولة", node[1], node[2], env, stmt_extras(node))
        if kind == "await":
            value = self.eval(node[1], env)
            if isinstance(value, SahlFuture):
                try:
                    return value.future.result()
                except (SahlError, SahlThrow):
                    raise
                except Exception as exc:
                    raise SahlError(f"خطأ في الدالة غير المتزامنة: {exc}", node[2])
            return value
        if kind == "list":
            return [self.eval(x, env) for x in node[1]]
        if kind == "dict":
            return {self.eval(k, env): self.eval(v, env) for k, v in node[1]}
        if kind == "index":
            obj = self.eval(node[1], env)
            key = self.eval(node[2], env)
            if isinstance(obj, SuperProxy):
                if obj.start_class is not None:
                    fn = obj.start_class.lookup_method(key)
                    if fn is not None:
                        return BoundMethod(obj.instance, fn)
                for iface in obj.interfaces:
                    fn = iface.methods.get(key)
                    if fn is not None and not fn.is_abstract:
                        return BoundMethod(obj.instance, fn)
                if key in obj.instance.fields:
                    return obj.instance.fields[key]
                raise SahlError(f"الأب مفيهوش «{key}»", node[3])
            if isinstance(obj, SahlClass):
                if obj.kind == "enum":
                    if key in obj.enum_members:
                        return obj.enum_members[key]
                    if key in ("كل_القيم", "values"):
                        members = list(obj.enum_members.values())
                        return ("builtin", lambda a, line, m=members: list(m))
                    if key in ("من_اسم", "valueOf"):
                        def _from_name(a, line, cls=obj):
                            check_arity(a, 1, "من_اسم", line)
                            if a[0] not in cls.enum_members:
                                raise SahlError(
                                    f"التعداد «{cls.name}» مفيهوش عضو «{a[0]}»", line)
                            return cls.enum_members[a[0]]
                        return ("builtin", _from_name)
                if key in obj.constants:
                    return obj.constants[key]
                raise SahlError(f"الصنف «{obj.name}» مفيهوش «{key}»", node[3])
            if isinstance(obj, SahlInstance):
                if key in obj.fields:
                    return obj.fields[key]
                fn = obj.cls.lookup_method(key)
                if fn is not None:
                    return BoundMethod(obj, fn)
                if obj.cls.kind == "data" and key in ("انسخ", "copy"):
                    def _copy(a, line, inst=obj):
                        overrides = a[0] if a else {}
                        if not isinstance(overrides, dict):
                            raise SahlError("انسخ بتاخد قاموس تعديلات أو ولا حاجة", line)
                        clone = SahlInstance(inst.cls, inst.type_args)
                        clone.fields = dict(inst.fields)
                        for k, v in overrides.items():
                            if k not in clone.fields:
                                raise SahlError(f"مفيش حقل «{k}» في «{inst.cls.name}»", line)
                            clone.fields[k] = v
                        return clone
                    return ("builtin", _copy)
                for iface in obj.cls.all_interfaces():
                    if key in iface.constants:
                        return iface.constants[key]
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
            _, callee_node, arg_nodes, line = node[:4]
            type_args = node[4] if len(node) > 4 else None
            callee = self.eval(callee_node, env)
            args = [self.eval(a, env) for a in arg_nodes]
            if isinstance(callee, tuple) and callee and callee[0] == "builtin":
                result = callee[1](args, line)
                if isinstance(result, tuple) and result and result[0] == "__sahl_call__":
                    # تكامل غير متزامن (اجلب_رابط/طقس) بينادي دالة سهل بالنتيجة
                    return self._call_function(result[1], result[2], result[3])
                return result
            if isinstance(callee, SuperProxy):
                return self._call_super_init(callee, args, line)
            if isinstance(callee, SahlClass):
                return self._instantiate(callee, args, type_args, line)
            if isinstance(callee, BoundMethod):
                return self._call_function(callee.fn, args, line, callee.instance,
                                           type_args=type_args)
            if isinstance(callee, SahlFunction):
                return self._call_function(callee, args, line, type_args=type_args)
            raise SahlError("ده مش دالة عشان تتنادى", line)
        raise SahlError(f"تعبير مش معروف: {kind}")

    def _call_super_init(self, proxy, args, line):
        parent = proxy.start_class
        if parent is None:
            raise SahlError("مفيش أب هنا عشان تنادي الأب(...)", line)
        init = None
        for cls in [parent] + parent.ancestors():
            init = cls.methods.get("انشئ") or cls.methods.get("بناء")
            if init is not None:
                break
        proxy.instance.super_inits_called.add(id(parent))
        if init is None:
            if args:
                raise SahlError(f"الأب «{parent.name}» مفيهوش انشئ تستقبل قيم", line)
            return None
        return self._call_function(init, args, line, proxy.instance)

    def _infer_type_args(self, type_params, param_types, params, args):
        bindings = {p: None for p in type_params}
        for pname, arg in zip(params, args):
            hint = param_types.get(pname)
            if hint:
                base, _a, _n = split_type(hint)
                if base in bindings and bindings[base] is None and arg is not None:
                    bindings[base] = self.value_type_name(arg)
        return [bindings[p] for p in type_params]

    def _instantiate(self, cls, args, type_args, line):
        if cls.kind == "interface":
            raise SahlError(f"الواجهة «{cls.name}» ماينفعش تتبني — نفذها في صنف", line)
        if cls.kind == "enum":
            raise SahlError(
                f"التعداد «{cls.name}» أعضاؤه جاهزين: "
                f"{'، '.join(cls.name + '.' + m for m in cls.enum_members)}", line)
        if cls.is_abstract:
            raise SahlError(f"الصنف المجرد «{cls.name}» ماينفعش يتبني مباشرة", line)
        if type_args is not None and len(type_args) != len(cls.type_params):
            raise SahlError(
                f"الصنف «{cls.name}» بياخد {len(cls.type_params)} معامل نوع، "
                f"جاله {len(type_args)}", line)
        instance = SahlInstance(cls, type_args)
        bindings = self.class_bindings(cls, instance.type_args)
        if cls.kind == "data":
            fields = cls.all_fields()
            required = [f for f in fields if f[1] is None]
            if not (len(required) <= len(args) <= len(fields)):
                raise SahlError(
                    f"صنف البيانات «{cls.name}» بياخد من {len(required)} لـ "
                    f"{len(fields)} قيمة ({'، '.join(f[0] for f in fields)})، "
                    f"جاله {len(args)}", line)
            for i, (fname, fdefault, ftype, owner) in enumerate(fields):
                value = args[i] if i < len(args) else self.eval(fdefault, owner.closure)
                if ftype:
                    self.check_value_type(value, ftype, line, f"«{fname}»", bindings)
                instance.fields[fname] = value
            return instance
        for fname, fdefault, ftype, owner in cls.all_fields():
            value = self.eval(fdefault, owner.closure) if fdefault is not None else None
            if ftype and fdefault is not None:
                self.check_value_type(value, ftype, line, f"«{fname}»", bindings)
            instance.fields[fname] = value
        own_init = cls.methods.get("انشئ") or cls.methods.get("بناء")
        init = own_init or cls.lookup_method("انشئ") or cls.lookup_method("بناء")
        if init is not None:
            if not instance.type_args and cls.type_params:
                instance.type_args = self._infer_type_args(
                    cls.type_params, init.param_types, init.params, args)
            self._call_function(init, args, line, instance)
            # أب عنده انشئ بمعاملات والابن معرف انشئ: لازم ينادي الأب(...)
            if own_init is not None and cls.parent is not None:
                parent_init = (cls.parent.methods.get("انشئ")
                               or cls.parent.methods.get("بناء"))
                if parent_init is not None and parent_init.params and \
                        id(cls.parent) not in instance.super_inits_called:
                    raise SahlError(
                        f"انشئ «{cls.name}» لازم تنادي الأب(...) الأول عشان "
                        f"الأب «{cls.parent.name}» يتبني", line)
        elif args:
            raise SahlError(f"الصنف «{cls.name}» مفيهوش دالة «انشئ» تستقبل قيم", line)
        return instance

    def _call_function(self, fn, args, line, instance=None, type_args=None):
        if fn.is_abstract or fn.body is None:
            raise SahlError(f"الدالة المجردة «{fn.name}» مالهاش تنفيذ", line)
        if len(args) != len(fn.params):
            raise SahlError(
                f"الدالة «{fn.name}» بتاخد {len(fn.params)} قيمة، جالها {len(args)}", line)
        if type_args is not None and len(type_args) != len(fn.type_params):
            raise SahlError(
                f"الدالة «{fn.name}» بتاخد {len(fn.type_params)} معامل نوع، "
                f"جالها {len(type_args)}", line)
        # ربط معاملات النوع: صريحة <...> أو مستنتجة من القيم أو من الصنف المالك
        bindings = {}
        if instance is not None and fn.owner is not None:
            bindings.update(self.class_bindings(instance.cls, instance.type_args))
        inferred = self._infer_type_args(fn.type_params, fn.param_types,
                                         fn.params, args)
        for i, param in enumerate(fn.type_params):
            bindings[param] = (type_args[i] if type_args else inferred[i])
        for pname, arg in zip(fn.params, args):
            hint = fn.param_types.get(pname)
            if hint:
                self.check_value_type(arg, hint, line,
                                      f"معامل «{pname}» في «{fn.name}»", bindings)
        if fn.is_async:
            future = Future()

            def run_async():
                try:
                    future.set_result(self._exec_function_body(
                        fn, args, line, instance, bindings))
                except BaseException as exc:  # noqa: BLE001 — بتتسلم لـ انتظر
                    future.set_exception(exc)

            threading.Thread(target=run_async, daemon=True,
                             name=f"sahl-async-{fn.name}").start()
            return SahlFuture(future)
        return self._exec_function_body(fn, args, line, instance, bindings)

    def _exec_function_body(self, fn, args, line, instance, bindings):
        scope = Env(fn.closure)
        if instance is not None:
            scope.set("نفسه", instance)
            scope.set("this", instance)
            if fn.owner is not None:
                proxy = SuperProxy(instance, fn.owner.parent,
                                   fn.owner.interfaces)
                for super_name in SUPER_NAMES:
                    scope.set(super_name, proxy)
        for p, a in zip(fn.params, args):
            scope.set(p, a)
            if p in fn.param_types:
                scope.set_type(p, self.resolve_type(fn.param_types[p], bindings))
        try:
            self.exec_block(fn.body, scope)
            result = None
        except ReturnSignal as r:
            result = r.value
        if fn.return_type:
            self.check_value_type(result, fn.return_type, line,
                                  f"رجوع «{fn.name}»", bindings)
        return result

    def _binop(self, op, a, b, line):
        try:
            if op == "+":
                if isinstance(a, str) or isinstance(b, str):
                    return self.fmt(a) + self.fmt(b)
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
            if op == "==": return self._values_equal(a, b)
            if op == "!=": return not self._values_equal(a, b)
            if op == "<": return a < b
            if op == ">": return a > b
            if op == "<=": return a <= b
            if op == ">=": return a >= b
        except SahlError:
            raise
        except TypeError:
            raise SahlError(f"مش قادر أعمل «{op}» بين {to_text(a)} و {to_text(b)}", line)
        raise SahlError(f"عملية مش معروفة: {op}", line)
