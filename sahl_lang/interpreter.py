"""مفسر سهل: ينفذ AST مباشرة (مع استيراد ملفات متعددة)."""
import math
import os
import sys

from .builtins import check_arity, make_builtins, to_text, truthy
from .errors import SahlError
from .lexer import tokenize
from .parser import Parser
from .stdlib_registry import canonical_module, make_modules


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


class Interpreter:
    def __init__(self, out=None):
        self.out = out if out is not None else sys.stdout
        self.globals = Env()
        self.theme = None
        self.current_page = None
        for name, fn in make_builtins(self.out, self._after, self._background).items():
            self.globals.set(name, ("builtin", fn))
        self.modules = make_modules()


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
                result = callee[1](args, line)
                if isinstance(result, tuple) and result and result[0] == "__sahl_call__":
                    # تكامل غير متزامن (اجلب_رابط/طقس) بينادي دالة سهل بالنتيجة
                    return self._call_function(result[1], result[2], result[3])
                return result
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
