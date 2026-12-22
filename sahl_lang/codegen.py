"""مولد كود Java/Android من AST سهل (يستخدم com.sahl.runtime)."""
import hashlib
import json
import re

from .errors import SahlError
from .lexer import tokenize
from .parser import Parser
from .ast_utils import child_blocks, stmt_exprs, walk_exprs
from .semantic import check as semantic_check


BUILTINS = {
    "طول": "SahlRT.len", "len": "SahlRT.len",
    "ضيف": "SahlRT.append", "append": "SahlRT.append",
    "نص": "SahlRT.text", "str": "SahlRT.text",
    "رقم": "SahlRT.num", "num": "SahlRT.num",
    "نوع": "SahlRT.typeOf", "type": "SahlRT.typeOf",
    "مدى": "SahlRT.range", "range": "SahlRT.range",
    "اطبع": "SahlRT.print",
    "نص_عرض": None,      # handled: needs container
    "حدث": "SahlUI.setText",
    "حقل_ادخال": None,   # handled: needs container
    "قيمة_الحقل": "SahlUI.inputValue",
    "اهتز": "SahlRT.vibrate",
    "اشعار": "SahlRT.notify",
    "معلومات_الجهاز": "SahlRT.deviceInfo",
    "اطلب_اذن": "SahlRT.requestPermission",
    "احفظ": "SahlRT.save",
    "اقرا": "SahlRT.load",
    "شارك": "SahlRT.share",
    "افتح_رابط": "SahlRT.openUrl",
    "الان": "SahlRT.now",
    "تاريخ": "SahlRT.date", "سنة": "SahlRT.year",
    "شهر": "SahlRT.month", "يوم": "SahlRT.day",
    # مكتبة قياسية (استورد رياضيات/نصوص/قوائم/وقت)
    "جذر": "SahlRT.sqrt", "قوة": "SahlRT.pow", "مطلق": "SahlRT.abs",
    "ارضية": "SahlRT.floor", "سقف": "SahlRT.ceil", "تقريب": "SahlRT.round",
    "اكبر": "SahlRT.max", "اصغر": "SahlRT.min", "عشوائي": "SahlRT.random",
    "قسم": "SahlRT.split", "وصل": "SahlRT.join",
    "كبير": "SahlRT.upper", "صغير": "SahlRT.lower", "قص": "SahlRT.trim",
    "يحتوي": "SahlRT.containsText", "استبدل": "SahlRT.replace",
    "يبدأ_ب": "SahlRT.startsWith", "ينتهي_ب": "SahlRT.endsWith",
    "رتب": "SahlRT.sort", "اعكس": "SahlRT.reverse",
    "مجموع": "SahlRT.sum", "متوسط": "SahlRT.avg",
    "اول": "SahlRT.first", "اخر": "SahlRT.last",
    "شيل": "SahlRT.removeValue", "فيه": "SahlRT.containsItem",
    "بعد": "SahlRT.after", "خلفية": "SahlRT.background",
    "عين_تقدم": "SahlUI.setProgress", "قيمة_المفتاح": "SahlUI.toggleValue",
    # تكاملات (integrations): شبكة/طقس/حساسات/قاعدة بيانات
    "اجلب_رابط": "SahlRT.fetchUrl", "fetch": "SahlRT.fetchUrl",
    "طقس": "SahlRT.weather", "weather": "SahlRT.weather",
    "حساسات": "SahlRT.sensor", "sensors": "SahlRT.sensor",
    "احفظ_في_قاعدة": "SahlRT.dbSave", "اقرا_من_قاعدة": "SahlRT.dbLoad",
    "شريط_تقدم": None,   # handled: needs container
    "مفتاح": None,        # handled: needs container
    # محرر وترمينال وسمة (SahlDev)
    "محرر_كود": None,     # handled: needs container
    "ترمينال": None,      # handled: needs container
    "نص_المحرر": "SahlDev.editorText",
    "عين_نص_المحرر": "SahlDev.setEditorText",
    "خط_المحرر": "SahlDev.editorFontSize",
    "ارقام_الاسطر": "SahlDev.editorLineNumbers",
    "نفذ_امر": "SahlDev.execCommand",
    "مسح_الترمينال": "SahlDev.clearTerminal",
    "اطبع_ترمينال": "SahlDev.terminalPrint",
    "شغل_كود_سهل": "SahlDev.runSahlCode",
    "بدل_السمة": "SahlDev.switchTheme",
    "السمة_الحالية": "SahlDev.currentTheme",
    # تصميم مخصص ومحادثة (0.5)
    "توكن_تصميم": "SahlUI.setToken", "design_token": "SahlUI.setToken",
    "وضع_غامر": "SahlUI.immersive", "حشوة_صفحة": "SahlUI.pagePadding",
    "خط_مخصص": "SahlDesign.loadFont", "نوع_خط": "SahlDesign.fontStyle",
    "صورة": None, "ايقونة_ملف": None, "شكل": None, "شعار_متدرج": None,
    "شبكة": None, "مطلق": None,
    "وضع_مطلق": "SahlDesign.placeAbsolute", "وزن": "SahlDesign.weight",
    "خصص": "SahlDesign.style", "حرك_عنصر": "SahlDesign.animateView",
    "صف_اعداد": "SahlDesign.settingRow",
    "صف_مفتاح": "SahlDesign.settingToggle",
    "منتقي_خيارات": "SahlDesign.optionPicker",
    "شاشة_محادثة": None, "مجموعة_اعدادات": None,
    "عند_ارسال": "SahlChat.onSend",
    "عند_زر_محادثة": "SahlChat.onButton",
    "اضف_رسالة": "SahlChat.addMessage",
    "مؤشر_كتابة": "SahlChat.typing",
    "اقتراحات_محادثة": "SahlChat.suggestions",
    "عين_نموذج": "SahlChat.setModel",
    "امسح_محادثة": "SahlChat.clearChat",
    # مكتبات تصميم ومحادثة (0.6)
    "مسافة_تصميم": "SahlRT.designSpace", "حجم_خط": "SahlRT.designFontSize",
    "لون_هادي": "SahlRT.calmColor", "عنوان_محادثة": "SahlRT.chatTitle",
    "كلمات_مفتاحية": "SahlRT.keywords",
}

PERMISSION_MAP = {
    "اهتزاز": "android.permission.VIBRATE", "vibration": "android.permission.VIBRATE",
    "اشعارات": "android.permission.POST_NOTIFICATIONS",
    "إشعارات": "android.permission.POST_NOTIFICATIONS",
    "notifications": "android.permission.POST_NOTIFICATIONS",
    "انترنت": "android.permission.INTERNET", "internet": "android.permission.INTERNET",
    "كاميرا": "android.permission.CAMERA", "camera": "android.permission.CAMERA",
    "موقع": "android.permission.ACCESS_FINE_LOCATION", "location": "android.permission.ACCESS_FINE_LOCATION",
    "ميكروفون": "android.permission.RECORD_AUDIO", "microphone": "android.permission.RECORD_AUDIO",
    "جهات": "android.permission.READ_CONTACTS", "contacts": "android.permission.READ_CONTACTS",
    "صور": "android.permission.READ_MEDIA_IMAGES", "photos": "android.permission.READ_MEDIA_IMAGES",
}


def java_ident(name, taken):
    """Arabic identifier -> stable Java identifier (v_<hash>) keeping a comment map."""
    if re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*", name):
        return name
    if name not in taken:
        taken[name] = "v_" + hashlib.md5(name.encode("utf-8")).hexdigest()[:6]
    return taken[name]


def java_string(s):
    return json.dumps(s, ensure_ascii=False)


class Codegen:
    def __init__(self, package="com.mostafa.sahlapp", theme=None):
        self.package = package
        self.theme = theme  # من sahl.json؛ سمة في الكود تتغلب عليه
        self.idents = {}
        self.fields = []          # top-level variables -> Activity fields
        self.methods = []         # generated Java methods
        self.permissions = []
        self.app_name = "تطبيق سهل"
        self.counter = 0
        self.locals_stack = []    # sets of local names (inside functions/loops)
        self.classes = {}         # صنف name -> {fields, methods, java}
        self.class_java = []      # generated inner class code
        self.var_types = {}       # variable name -> class name (for obj.field)
        self.fn_vars = set()      # variables holding a lambda value
        self.promoted_stack = []  # locals captured by callbacks -> fields
        self.class_field_sink = None  # promoted names inside a class method

    def ident(self, name):
        return java_ident(name, self.idents)

    def is_local(self, name):
        return any(name in s for s in self.locals_stack)

    def fresh(self, prefix):
        self.counter += 1
        return f"{prefix}{self.counter}"

    # متغيرات محلية بتتلقط جوه زر/حوار/دالة مجهولة لازم تبقى حقول Java
    # (اللامبدا في Java مابتقبلش متغير محلي بيتغير)
    def _captured_locals(self, params, body):
        declared = set(params)
        referenced = set()

        def visit_expr(expr, in_callback):
            for node in walk_exprs(expr):
                if node[0] == "var" and in_callback:
                    referenced.add(node[1])
                if node[0] == "lambda":
                    declared.update(node[1])
                    visit_block(node[2], True)

        def visit_block(stmts, in_callback):
            for stmt in stmts:
                kind = stmt[0]
                if kind == "let":
                    declared.add(stmt[1])
                if kind in ("for_range", "for_in"):
                    declared.add(stmt[1])
                if kind == "fun":
                    visit_block(stmt[3], True)  # دالة داخلية = سياق التقاط
                    continue
                if kind == "class":
                    continue
                for expr in stmt_exprs(stmt):
                    visit_expr(expr, in_callback)
                for block in child_blocks(stmt):
                    visit_block(block, in_callback or kind in
                                ("button", "chip", "listitem", "dialog", "confirm"))

        visit_block(body, False)
        return declared & referenced

    def _is_promoted(self, name):
        return any(name in s for s in self.promoted_stack)

    @staticmethod
    def _needs_return(body):
        # آخر جملة ممكن تكون كتلة (بطاقة/صف/عمود/حرك) آخرها رجع
        if not body:
            return True
        last = body[-1]
        if last[0] == "return":
            return False
        if last[0] in ("card", "row", "column", "animated", "page", "drawer"):
            for part in last[1:]:
                if isinstance(part, list) and part and isinstance(part[-1], tuple):
                    if not Codegen._needs_return(part):
                        return False
        return True

    # ---------- expressions ----------
    def expr(self, node, container="root"):
        kind = node[0]
        if kind == "num":
            v = node[1]
            return f"{v}L" if isinstance(v, int) else repr(v)
        if kind == "str":
            return java_string(node[1])
        if kind == "bool":
            return "true" if node[1] else "false"
        if kind == "null":
            return "null"
        if kind == "var":
            if node[1] in ("نفسه", "this"):
                return "this"
            if node[1] == "باي":
                return "Math.PI"
            return self.ident(node[1])
        if kind == "lambda":
            _, params, body, _ = node
            promoted = self._captured_locals(params, body)
            for name in promoted:
                if name not in self.fields:
                    self.fields.append(name)
            self.locals_stack.append(set(params))
            self.promoted_stack.append(promoted)
            body_lines = self.block(body, container, 3)
            self.promoted_stack.pop()
            self.locals_stack.pop()
            args_name = self.fresh("__args")
            binds = []
            for i, p in enumerate(params):
                if p in promoted:
                    binds.append(f"                {self.ident(p)} = {args_name}[{i}]; // {p}")
                else:
                    binds.append(f"                Object {self.ident(p)} = {args_name}[{i}]; // {p}")
            inner = "\n".join(binds + body_lines)
            tail = "\n                return null;" if self._needs_return(body) else ""
            return f"(SahlRT.SahlFn) ({args_name}) -> {{\n" + inner + tail + "\n            }"
        if kind == "list":
            inner = ", ".join(self.expr(x, container) for x in node[1])
            return f"SahlRT.list({inner})"
        if kind == "dict":
            inner = ", ".join(
                f"{self.expr(k, container)}, {self.expr(v, container)}" for k, v in node[1])
            return f"SahlRT.map({inner})"
        if kind == "index":
            obj, key = node[1], node[2]
            if obj[0] == "var" and obj[1] in self.var_types and key[0] == "str":
                cls = self.classes[self.var_types[obj[1]]]["java"]
                return f"(({cls}) {self.ident(obj[1])}).{self.ident(key[1])}"
            if obj[0] == "var" and obj[1] in ("نفسه", "this") and key[0] == "str":
                return f"this.{self.ident(key[1])}"
            return f"SahlRT.get({self.expr(obj, container)}, {self.expr(key, container)})"
        if kind == "unary":
            _, op, sub, _ = node
            if op == "-":
                return f"SahlRT.neg({self.expr(sub, container)})"
            return f"(!SahlRT.truthy({self.expr(sub, container)}))"
        if kind == "bin":
            _, op, left, right, _ = node
            l, r = self.expr(left, container), self.expr(right, container)
            return {
                "+": f"SahlRT.add({l}, {r})",
                "-": f"SahlRT.sub({l}, {r})",
                "*": f"SahlRT.mul({l}, {r})",
                "/": f"SahlRT.div({l}, {r})",
                "//": f"SahlRT.idiv({l}, {r})",
                "%": f"SahlRT.mod({l}, {r})",
                "==": f"SahlRT.eq({l}, {r})",
                "!=": f"(!SahlRT.eq({l}, {r}))",
                "<": f"(SahlRT.cmp({l}, {r}) < 0)",
                ">": f"(SahlRT.cmp({l}, {r}) > 0)",
                "<=": f"(SahlRT.cmp({l}, {r}) <= 0)",
                ">=": f"(SahlRT.cmp({l}, {r}) >= 0)",
                "and": f"(SahlRT.truthy({l}) && SahlRT.truthy({r}))",
                "or": f"(SahlRT.truthy({l}) || SahlRT.truthy({r}))",
            }[op]
        if kind == "call":
            _, callee, args, line = node
            arg_str = ", ".join(self.expr(a, container) for a in args)
            if callee[0] == "var":
                name = callee[1]
                if name == "نص_عرض":
                    return f"SahlUI.textView({container}, {arg_str or '\"\"'})"
                if name == "حقل_ادخال":
                    return f"SahlUI.input({container}, {arg_str or '\"\"'})"
                if name == "شريط_تقدم":
                    return f"SahlUI.progress({container}, {arg_str or '0L'})"
                if name == "مفتاح":
                    return f"SahlUI.toggle({container}, {arg_str or '\"\"'})"
                if name in ("بحث", "search"):
                    return f"SahlUI.search({container}, {arg_str or '\"\"'})"
                if name == "محرر_كود":
                    return f"SahlDev.editor({container}, {arg_str or '\"\"'})"
                if name == "ترمينال":
                    return f"SahlDev.terminal({container})"
                if name in ("صورة", "image"):
                    return f"SahlDesign.image({container}, {arg_str})"
                if name in ("ايقونة_ملف", "icon_file"):
                    return f"SahlDesign.iconFile({container}, {arg_str})"
                if name in ("شكل", "shape"):
                    return f"SahlDesign.shape({container}, {arg_str})"
                if name in ("شعار_متدرج", "logo"):
                    return f"SahlDesign.logoMark({container}, {arg_str})"
                if name in ("شبكة", "grid"):
                    return f"SahlDesign.grid({container}, {arg_str or '2L'})"
                if name in ("مطلق", "absolute"):
                    return f"SahlDesign.absolute({container}, {arg_str or '220L'})"
                if name in ("مجموعة_اعدادات", "settings_group"):
                    return f"SahlDesign.group({container}, {arg_str or chr(34)+chr(34)})"
                if name in ("شاشة_محادثة", "chat_screen"):
                    return f"SahlChat.chatScreen({container}, {arg_str})"
                if name in self.classes:
                    return f"new {self.classes[name]['java']}({arg_str})"
                if name in BUILTINS and BUILTINS[name]:
                    return f"{BUILTINS[name]}({arg_str})"
                if name in self.fn_vars:
                    return f"SahlRT.callFn({self.ident(name)}, {arg_str})"
                return f"{self.ident(name)}({arg_str})"
            if callee[0] == "index":
                obj, key = callee[1], callee[2]
                if key[0] == "str":
                    if obj[0] == "var" and obj[1] in self.var_types:
                        cls = self.classes[self.var_types[obj[1]]]["java"]
                        return f"(({cls}) {self.ident(obj[1])}).{self.ident(key[1])}({arg_str})"
                    if obj[0] == "var" and obj[1] in ("نفسه", "this"):
                        return f"this.{self.ident(key[1])}({arg_str})"
                return f"SahlRT.callFn({self.expr(callee, container)}, {arg_str})"
            return f"SahlRT.callFn({self.expr(callee, container)}, {arg_str})"
        raise SahlError(f"تعبير مش مدعوم في المحول: {kind}")

    # ---------- statements ----------
    def block(self, stmts, container, indent):
        lines = []
        for stmt in stmts:
            lines.extend(self.stmt(stmt, container, indent))
        return lines

    def _container_lines(self, var, creation, body, pad, indent):
        """كتلة حاوية مع دفعها على مكدس الحاويات عشان دوال المكونات تضيف جواها."""
        lines = [f"{pad}{{", f"{pad}    android.widget.LinearLayout {var} = {creation};",
                 f"{pad}    SahlUI.pushContainer({var});",
                 f"{pad}    try {{"]
        lines += self.block(body, var, indent + 2)
        lines.append(f"{pad}    }} finally {{ SahlUI.popContainer(); }}")
        lines.append(f"{pad}}}")
        return lines

    def stmt(self, stmt, container, indent):
        pad = "    " * indent
        kind = stmt[0]
        if kind == "let":
            _, name, value, _ = stmt[:4]
            type_hint = stmt[4] if len(stmt) > 4 else None
            jname = self.ident(name)
            if value is not None and value[0] == "call" and value[1][0] == "var" \
                    and value[1][1] in self.classes:
                self.var_types[name] = value[1][1]
            if value is not None and value[0] == "lambda":
                self.fn_vars.add(name)
            val = self.expr(value, container) if value is not None else "null"
            if type_hint and value is not None:
                val = f"SahlRT.checkType({val}, {java_string(type_hint)})"
            if self.locals_stack and not self._is_promoted(name):
                self.locals_stack[-1].add(name)
                return [f"{pad}Object {jname} = {val}; // {name}"]
            if self.class_field_sink is not None and self._is_promoted(name):
                if name not in self.class_field_sink:
                    self.class_field_sink.append(name)
            elif name not in self.fields:
                self.fields.append(name)
            return [f"{pad}{jname} = {val}; // {name}"]
        if kind == "print":
            args = ", ".join(self.expr(a, container) for a in stmt[1])
            return [f"{pad}SahlRT.print({args});"]
        if kind == "assign":
            _, target, op, value, _ = stmt
            val = self.expr(value, container)
            if op != "=":
                cur = self.expr(target, container)
                fn = {"+": "add", "-": "sub", "*": "mul", "/": "div"}[op[0]]
                val = f"SahlRT.{fn}({cur}, {val})"
            if target[0] == "var":
                if value[0] == "call" and value[1][0] == "var" and value[1][1] in self.classes:
                    self.var_types[target[1]] = value[1][1]
                if value[0] == "lambda":
                    self.fn_vars.add(target[1])
                return [f"{pad}{self.ident(target[1])} = {val};"]
            tobj, tkey = target[1], target[2]
            if tkey[0] == "str" and tobj[0] == "var" and tobj[1] in self.var_types:
                cls = self.classes[self.var_types[tobj[1]]]["java"]
                return [f"{pad}(({cls}) {self.ident(tobj[1])}).{self.ident(tkey[1])} = {val};"]
            if tkey[0] == "str" and tobj[0] == "var" and tobj[1] in ("نفسه", "this"):
                return [f"{pad}this.{self.ident(tkey[1])} = {val};"]
            obj = self.expr(tobj, container)
            key = self.expr(tkey, container)
            return [f"{pad}SahlRT.set({obj}, {key}, {val});"]
        if kind == "if":
            _, cond, then, otherwise, _ = stmt
            lines = [f"{pad}if (SahlRT.truthy({self.expr(cond, container)})) {{"]
            lines += self.block(then, container, indent + 1)
            if otherwise:
                lines.append(f"{pad}}} else {{")
                lines += self.block(otherwise, container, indent + 1)
            lines.append(f"{pad}}}")
            return lines
        if kind == "while":
            _, cond, body, _ = stmt
            lines = [f"{pad}while (SahlRT.truthy({self.expr(cond, container)})) {{"]
            lines += self.block(body, container, indent + 1)
            lines.append(f"{pad}}}")
            return lines
        if kind == "for_range":
            _, name, start, end, step, body, _ = stmt
            jname = self.ident(name)
            self.locals_stack.append({name})
            decl = "" if self._is_promoted(name) else "Object "
            lines = [
                f"{pad}for ({decl}{jname} = {self.expr(start, container)}; "
                f"SahlRT.cmp({jname}, {self.expr(end, container)}) <= 0; "
                f"{jname} = SahlRT.add({jname}, {self.expr(step, container) if step else '1L'})) {{"
            ]
            lines += self.block(body, container, indent + 1)
            lines.append(f"{pad}}}")
            self.locals_stack.pop()
            return lines
        if kind == "for_in":
            _, name, iterable, body, _ = stmt
            jname = self.ident(name)
            self.locals_stack.append({name})
            if self._is_promoted(name):
                lines = [f"{pad}for (Object __item_{jname} : (java.util.List<Object>) {self.expr(iterable, container)}) {{",
                         f"{pad}    {jname} = __item_{jname};"]
            else:
                lines = [f"{pad}for (Object {jname} : (java.util.List<Object>) {self.expr(iterable, container)}) {{"]
            lines += self.block(body, container, indent + 1)
            lines.append(f"{pad}}}")
            self.locals_stack.pop()
            return lines
        if kind == "fun":
            _, name, params, body, _ = stmt
            promoted = self._captured_locals(params, body)
            for pname in promoted:
                if pname not in self.fields:
                    self.fields.append(pname)
            self.locals_stack.append(set(params))
            self.promoted_stack.append(promoted)
            # دالة مكون: الواجهة بتتضاف لجذر الشاشة الحالي وقت النداء
            body_lines = self.block(body, "SahlUI.currentRoot()", 2)
            self.promoted_stack.pop()
            self.locals_stack.pop()
            params_java = ", ".join(
                f"Object {self.ident(p)}{'_arg' if p in promoted else ''}" for p in params)
            method = [f"    private Object {self.ident(name)}({params_java}) {{ // دالة {name}"]
            method += [f"        {self.ident(p)} = {self.ident(p)}_arg; // {p}"
                       for p in params if p in promoted]
            method += body_lines
            if self._needs_return(body):
                method.append("        return null;")
            method.append("    }")
            self.methods.append("\n".join(method))
            return []
        if kind == "return":
            val = self.expr(stmt[1], container) if stmt[1] is not None else "null"
            return [f"{pad}return {val};"]
        if kind == "break":
            return [f"{pad}break;"]
        if kind == "continue":
            return [f"{pad}continue;"]
        if kind == "expr":
            return [f"{pad}{self.expr(stmt[1], container)};"]
        if kind == "import":
            return [f"{pad}// استورد {stmt[1]}"]
        if kind == "throw":
            return [f"{pad}throw new RuntimeException(SahlRT.text({self.expr(stmt[1], container)}));"]
        if kind == "try":
            _, body, catch_name, catch_body, finally_body, _ = stmt
            lines = [f"{pad}try {{"]
            lines += self.block(body, container, indent + 1)
            if catch_body is not None:
                lines.append(f"{pad}}} catch (RuntimeException __err) {{")
                if catch_name:
                    self.locals_stack.append({catch_name})
                    lines.append(f"{pad}    Object {self.ident(catch_name)} = __err.getMessage(); // {catch_name}")
                    lines += self.block(catch_body, container, indent + 1)
                    self.locals_stack.pop()
                else:
                    lines += self.block(catch_body, container, indent + 1)
            if finally_body:
                lines.append(f"{pad}}} finally {{")
                lines += self.block(finally_body, container, indent + 1)
            lines.append(f"{pad}}}")
            return lines
        if kind == "class":
            return []  # generated as inner class in generate()
        # ---- UI DSL ----
        if kind == "heading":
            return [f"{pad}SahlUI.title({container}, {self.expr(stmt[1], container)});"]
        if kind == "subtitle":
            return [f"{pad}SahlUI.subtitle({container}, {self.expr(stmt[1], container)});"]
        if kind == "spacer":
            return [f"{pad}SahlUI.spacer({container}, {self.expr(stmt[1], container)});"]
        if kind == "lottie":
            return [f"{pad}SahlUI.lottie({container}, {self.expr(stmt[1], container)});"]
        if kind == "permission":
            node = stmt[1]
            if node[0] == "str":
                perm = PERMISSION_MAP.get(node[1], node[1])
                if perm not in self.permissions:
                    self.permissions.append(perm)
            return []
        if kind in ("card", "row", "column"):
            var = self.fresh(kind)
            fn = {"card": "card", "row": "row", "column": "column"}[kind]
            return self._container_lines(
                var, f"SahlUI.{fn}({container})", stmt[1], pad, indent)
        if kind == "button":
            _, label, icon, body, _ = stmt
            icon_java = self.expr(icon, container) if icon is not None else "null"
            lines = [f"{pad}SahlUI.button({container}, {self.expr(label, container)}, {icon_java}, () -> {{"]
            lines += self.block(body, container, indent + 1)
            lines.append(f"{pad}}});")
            return lines
        if kind == "theme":
            return [f"{pad}SahlUI.applyTheme({self._theme_arg(stmt[1], container)});"]
        if kind == "animate":
            var = self.fresh("anim")
            return self._container_lines(
                var, f"SahlUI.animated({container}, {self.expr(stmt[1], container)})",
                stmt[2], pad, indent)
        if kind == "page":
            _, name, icon, body, _ = stmt
            var = self.fresh("page")
            icon_java = self.expr(icon, container) if icon is not None else "null"
            return self._container_lines(
                var,
                f"SahlUI.page({container}, {self.expr(name, container)}, {icon_java})",
                body, pad, indent)
        if kind == "navigate":
            return [f"{pad}SahlUI.navigate({self.expr(stmt[1], container)});"]
        if kind == "back":
            return [f"{pad}SahlUI.back();"]
        if kind in ("bottomnav", "tabs"):
            items = [s for s in stmt[1] if s[0] == "navitem"]
            labels = ", ".join(self.expr(s[1], container) for s in items)
            icons = ", ".join(self.expr(s[2], container) if s[2] is not None
                              else "null" for s in items)
            fn = "bottomNav" if kind == "bottomnav" else "tabs"
            return [f"{pad}SahlUI.{fn}({container}, new Object[]{{{labels}}}, "
                    f"new Object[]{{{icons}}});"]
        if kind == "navitem":
            return [f"{pad}// عنصر تنقل: {stmt[1][1] if stmt[1][0] == 'str' else ''}"]
        if kind in ("glass", "gradientcard"):
            var = self.fresh(kind)
            fn = "glass" if kind == "glass" else "gradientCard"
            return self._container_lines(
                var, f"SahlDesign.{fn}({container})", stmt[1], pad, indent)
        if kind == "group":
            var = self.fresh("group")
            title = self.expr(stmt[1], container) if stmt[1] is not None else '""'
            return self._container_lines(
                var, f"SahlDesign.group({container}, {title})", stmt[2], pad, indent)
        if kind in ("drawer", "listview"):
            var = self.fresh(kind)
            fn = "drawer" if kind == "drawer" else "listView"
            return self._container_lines(
                var, f"SahlUI.{fn}({container})", stmt[1], pad, indent)
        if kind in ("dialog", "confirm"):
            _, title, text, body, _ = stmt
            buttons = [s for s in body if s[0] == "button"]
            lines = self.block([s for s in body if s[0] != "button"], container, indent)
            labels = ", ".join(self.expr(b[1], container) for b in buttons)
            actions = []
            for b in buttons:
                inner = "\n".join(self.block(b[3], container, indent + 2))
                actions.append(f"() -> {{\n{inner}\n{pad}    }}")
            fn = "dialog" if kind == "dialog" else "confirm"
            lines.append(
                f"{pad}SahlUI.{fn}({self.expr(title, container)}, "
                f"{self.expr(text, container)}, new Object[]{{{labels}}}, "
                f"new SahlUI.Click[]{{{', '.join(actions)}}});")
            return lines
        if kind == "sheet":
            var = self.fresh("sheet")
            return self._container_lines(
                var, f"SahlUI.sheet({container}, {self.expr(stmt[1], container)})",
                stmt[2], pad, indent)
        if kind == "toast":
            return [f"{pad}SahlUI.toast({self.expr(stmt[1], container)});"]
        if kind in ("listitem", "chip"):
            _, label, icon, body, _ = stmt
            icon_java = self.expr(icon, container) if icon is not None else "null"
            fn = "listItem" if kind == "listitem" else "chip"
            lines = [f"{pad}SahlUI.{fn}({container}, {self.expr(label, container)}, "
                     f"{icon_java}, () -> {{"]
            lines += self.block(body, container, indent + 1)
            lines.append(f"{pad}}});")
            return lines
        if kind == "search":
            return [f"{pad}SahlUI.search({container}, {self.expr(stmt[1], container)});"]
        if kind == "avatar":
            sub = self.expr(stmt[2], container) if stmt[2] is not None else "null"
            return [f"{pad}SahlUI.avatar({container}, {self.expr(stmt[1], container)}, {sub});"]
        if kind == "divider":
            return [f"{pad}SahlUI.divider({container});"]
        if kind == "badge":
            return [f"{pad}SahlUI.badge({container}, {self.expr(stmt[1], container)});"]
        if kind == "app":
            return self.block(stmt[2], container, indent)
        raise SahlError(f"جملة مش مدعومة في المحول: {kind}")

    def _theme_arg(self, expr, container):
        """سمة نصية/لون -> تعبير Java؛ قاموس ألوان -> نداء applyThemeColors."""
        if expr[0] == "dict":
            keys = {"accent": 0, "لون_اساسي": 0, "background": 1, "خلفية": 1,
                    "surface": 2, "سطح": 2, "text": 3, "نص": 3}
            args = ["null", "null", "null", "null"]
            for key, value in expr[1]:
                if key[0] == "str" and key[1] in keys:
                    args[keys[key[1]]] = self.expr(value, container)
            return "SahlUI.themeColors(" + ", ".join(args) + ")"
        return self.expr(expr, container)

    def _register_classes(self, stmts):
        for stmt in stmts:
            if not isinstance(stmt, tuple) or not stmt:
                continue
            if stmt[0] == "class":
                _, name, body, _ = stmt
                fields = [(m[1], m[2]) for m in body if m[0] == "let"]
                methods = [m for m in body if m[0] == "fun"]
                java = "Cls_" + self.ident(name)
                self.classes[name] = {"fields": fields, "methods": methods, "java": java}
            for part in stmt[1:]:
                if isinstance(part, list):
                    self._register_classes(part)

    def _class_java(self):
        chunks = []
        for name, info in self.classes.items():
            java = info["java"]
            lines = [f"    static class {java} {{ // صنف {name}"]
            for fname, _ in info["fields"]:
                lines.append(f"        Object {self.ident(fname)}; // {fname}")
            init = next((m for m in info["methods"] if m[1] in ("انشئ", "بناء")), None)
            params = init[2] if init else []
            params_java = ", ".join(f"Object {self.ident(p)}" for p in params)
            lines.append(f"        {java}({params_java}) {{")
            for fname, fvalue in info["fields"]:
                val = self.expr(fvalue, "SahlUI.currentRoot()") if fvalue is not None else "null"
                lines.append(f"            this.{self.ident(fname)} = {val};")
            if init:
                args = ", ".join(self.ident(p) for p in params)
                lines.append(f"            this.{self.ident(init[1])}({args});")
            lines.append("        }")
            extra_fields = []
            method_chunks = []
            for _, mname, mparams, mbody, _ in info["methods"]:
                promoted = self._captured_locals(mparams, mbody)
                for pname in promoted:
                    if pname not in extra_fields and \
                            pname not in [f for f, _v in info["fields"]]:
                        extra_fields.append(pname)
                self.locals_stack.append(set(mparams))
                self.promoted_stack.append(promoted)
                self.class_field_sink = extra_fields
                body_lines = self.block(mbody, "SahlUI.currentRoot()", 3)
                self.class_field_sink = None
                self.promoted_stack.pop()
                self.locals_stack.pop()
                mp = ", ".join(
                    f"Object {self.ident(p)}{'_arg' if p in promoted else ''}"
                    for p in mparams)
                chunk = [f"        Object {self.ident(mname)}({mp}) {{ // {mname}"]
                chunk += [f"            {self.ident(p)} = {self.ident(p)}_arg; // {p}"
                          for p in mparams if p in promoted]
                chunk += body_lines
                if self._needs_return(mbody):
                    chunk.append("            return null;")
                chunk.append("        }")
                method_chunks.append(chunk)
            for fname in extra_fields:
                lines.append(f"        Object {self.ident(fname)}; // {fname} (ملتقط)")
            for chunk in method_chunks:
                lines += chunk
            lines.append("    }")
            chunks.append("\n".join(lines))
        return "\n\n".join(chunks)

    def _setup_theme_arg(self, ast):
        """سمة الكود (مستوى أعلى أو جوه تطبيق) تتغلب على سمة sahl.json."""
        candidates = list(ast)
        for stmt in ast:
            if stmt[0] == "app":
                candidates += stmt[2]
        for stmt in candidates:
            if stmt[0] == "theme":
                return self._theme_arg(stmt[1], "root")
        if isinstance(self.theme, dict):
            keys = {"accent": 0, "لون_اساسي": 0, "background": 1, "خلفية": 1,
                    "surface": 2, "سطح": 2, "text": 3, "نص": 3}
            args = ["null"] * 4
            for key, value in self.theme.items():
                if key in keys:
                    args[keys[key]] = java_string(str(value))
            return "SahlUI.themeColors(" + ", ".join(args) + ")"
        if self.theme:
            return java_string(str(self.theme))
        return "null"

    def generate(self, source=None, stmts=None):
        """يولد MainActivity.java من مصدر أو AST مدمج (ملفات متعددة)."""
        ast = stmts if stmts is not None else Parser(tokenize(source)).parse()
        for stmt in ast:
            if stmt[0] == "app" and stmt[1][0] == "str":
                self.app_name = stmt[1][1]
                break
        self._register_classes(ast)
        theme_arg = self._setup_theme_arg(ast)
        # تعريفات المستوى الأعلى (من ملفات مستوردة) + جسم تطبيق، بنفس الترتيب
        body_lines = []
        for stmt in ast:
            if stmt[0] == "app":
                body_lines += self.block(stmt[2], "root", 2)
            else:
                body_lines += self.stmt(stmt, "root", 2)
        classes_java = self._class_java()
        fields_java = "\n".join(
            f"    private Object {self.ident(f)}; // {f}" for f in self.fields)
        methods_java = "\n\n".join(self.methods)
        return f"""package {self.package};

import android.app.Activity;
import android.os.Bundle;
import android.widget.LinearLayout;
import com.sahl.runtime.SahlChat;
import com.sahl.runtime.SahlDesign;
import com.sahl.runtime.SahlDev;
import com.sahl.runtime.SahlRT;
import com.sahl.runtime.SahlUI;

/** Generated by Sahl compiler (سهل) — do not edit by hand. */
public class MainActivity extends Activity {{
{fields_java}

    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        LinearLayout root = SahlUI.setup(this, {java_string(self.app_name)}, {theme_arg});
{chr(10).join(body_lines)}
    }}

{methods_java}

{classes_java}
}}
"""


def transpile(source, package="com.mostafa.sahlapp", base_dir=None, filename=None,
              project_mode=False, theme=None, _program=None):
    """سهل -> (Java, اسم التطبيق, صلاحيات). يدعم استورد ملفات نسبية لـ base_dir."""
    from .project import load_source_program  # تجنب دورة استيراد
    program = _program or load_source_program(
        source, base_dir=base_dir, name=filename or "<source>",
        project_mode=project_mode)
    semantic_check(program.stmts, project_mode=project_mode,
                   imported_stmts=program.imported_stmts)
    gen = Codegen(package, theme=theme)
    java = gen.generate(stmts=program.stmts)
    return java, gen.app_name, gen.permissions
