"""مولد كود Java/Android من AST سهل (يستخدم com.sahl.runtime)."""
import hashlib
import json
import re

from .errors import SahlError
from .lexer import tokenize
from .parser import Parser
from .ast_utils import (child_blocks, split_type, stmt_exprs, stmt_extras,
                        walk_exprs, walk_stmts)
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
    # متصفح وويب (0.7) — SahlWeb
    "متصفح": None, "عارض_ويب": None, "webview": None, "browser": None,
    "افتح_في_المتصفح": "SahlWeb.load", "web_load": "SahlWeb.load",
    "رجوع_متصفح": "SahlWeb.back", "تقدم_متصفح": "SahlWeb.forward",
    "حدث_المتصفح": "SahlWeb.reload", "اوقف_المتصفح": "SahlWeb.stop",
    "رابط_الحالي": "SahlWeb.currentUrl", "عنوان_الصفحة": "SahlWeb.currentTitle",
    "تبويب_جديد": "SahlWeb.newTab", "اقفل_تبويب": "SahlWeb.closeTab",
    "بدل_تبويب": "SahlWeb.switchTab", "عدد_التبويبات": "SahlWeb.tabCount",
    "سجل_المتصفح": "SahlWeb.history", "امسح_السجل": "SahlWeb.clearHistory",
    "ضيف_مفضلة": "SahlWeb.addBookmark", "المفضلة": "SahlWeb.bookmarks",
    "نزل_رابط": "SahlWeb.downloadUrl", "اعداد_متصفح": "SahlWeb.setting",
    "ابحث_في_الصفحة": "SahlWeb.findInPage", "امسح_بيانات_المتصفح": "SahlWeb.clearData",
    "عند_تحميل_صفحة": "SahlWeb.onPage",
    "اضافة_متصفح": "SahlWeb.addExtension",
    "بدل_اضافة": "SahlWeb.toggleExtension", "اضافات_المتصفح": "SahlWeb.extensions",
    "شغل_جافاسكربت": "SahlWeb.runJs",
    # ميديا وخرائط وكاميرا وملفات وحساسات ورسوم (0.7) — SahlMedia
    "فيديو": None, "video": None, "خريطة": None, "map": None,
    "رسم_بياني": None, "chart": None,
    "شغل_فيديو": "SahlMedia.playVideo", "اوقف_فيديو": "SahlMedia.pauseVideo",
    "شغل_صوت": "SahlMedia.playAudio", "اوقف_صوت": "SahlMedia.stopAudio",
    "افتح_خرائط": "SahlMedia.openMaps", "اتجاهات": "SahlMedia.directions",
    "افتح_كاميرا": "SahlMedia.openCamera",
    "اختر_ملف": "SahlMedia.pickFile", "اختر_صورة": "SahlMedia.pickImage",
    "شارك_ملف": "SahlMedia.shareFile",
    "عند_حساس": "SahlMedia.onSensor", "اوقف_حساس": "SahlMedia.stopSensor",
    "اشعار_بعد": "SahlMedia.scheduleNotify",
    "حدث_رسم": "SahlMedia.setChartValues",
    "بطارية": "SahlMedia.battery", "انسخ": "SahlMedia.clipboard",
    "اتصل": "SahlMedia.dial", "ابعت_رسالة": "SahlMedia.sendSms",
    "ابعت_ايميل": "SahlMedia.sendEmail",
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
        self.aliases = {}         # اسم_نوع -> نوع
        self.functions = {}       # اسم دالة -> عقدة fun (عام/غير متزامن)
        self.var_hints = {}       # اسم متغير -> تلميح نوع معلن
        self.return_type_stack = []  # نوع رجوع الدالة الحالية
        self.current_class = None    # info الصنف اللي بنولد دواله دلوقتي
        self.current_bindings = {}   # معاملات نوع الصنف الحالي -> مواضعها

    def ident(self, name):
        return java_ident(name, self.idents)

    def is_local(self, name):
        return any(name in s for s in self.locals_stack)

    def fresh(self, prefix):
        self.counter += 1
        return f"{prefix}{self.counter}"

    # ---------- أنواع (0.7): اسم_نوع/قابل للفراغ/عام/أصناف ----------
    def resolve_hint(self, hint, bindings=None):
        if not hint:
            return hint
        bindings = bindings or {}
        for _ in range(20):
            base, args, nullable = split_type(hint)
            if base in bindings and bindings[base] and not args:
                bound = bindings[base]
                hint = bound + ("؟" if nullable and not bound.endswith("؟") else "")
                continue
            if base in self.aliases:
                target = self.aliases[base]
                hint = target + ("؟" if nullable and not target.endswith("؟") else "")
                continue
            if args:
                resolved = [self.resolve_hint(a, bindings) or a for a in args]
                hint = f"{base}<{'، '.join(resolved)}>" + ("؟" if nullable else "")
            return hint
        return hint

    def check_expr(self, value_java, hint, bindings=None):
        """يلف تعبير Java بفحص نوع وقت التشغيل لو التلميح محتاج."""
        if not hint:
            return value_java
        resolved = self.resolve_hint(hint, bindings)
        base, args, nullable = split_type(resolved)
        if base in ("اي", "أي", "عنصر", "any"):
            return value_java
        if bindings and base in bindings and not bindings[base]:
            return value_java  # معامل نوع مش مربوط: محو
        if not args and not nullable and base in ("رقم", "نص", "منطقي", "قائمة", "قاموس"):
            return f"SahlRT.checkType({value_java}, {java_string(base)})"
        return f"__sahlCheckType({value_java}, {java_string(resolved)})"

    def _infer_bindings(self, type_params, param_types, params, arg_nodes):
        bindings = {p: None for p in type_params}
        literal = {"num": "رقم", "str": "نص", "bool": "منطقي",
                   "list": "قائمة", "dict": "قاموس"}
        for pname, arg in zip(params, arg_nodes):
            hint = param_types.get(pname)
            if hint and arg[0] in literal:
                base, _a, _n = split_type(hint)
                if base in bindings and bindings[base] is None:
                    bindings[base] = literal[arg[0]]
        return bindings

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
                    if stmt[3]:
                        visit_block(stmt[3], True)  # دالة داخلية = سياق التقاط
                    continue
                if kind == "match":
                    for patterns, _guard, _body in stmt[2]:
                        for pattern in patterns:
                            if pattern[0] == "var":
                                declared.add(pattern[1])
                            elif pattern[0] == "type":
                                declared.add(pattern[2])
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
            _, params, body = node[:3]
            extras = stmt_extras(node)
            promoted = self._captured_locals(params, body)
            for name in promoted:
                if name not in self.fields:
                    self.fields.append(name)
            self.locals_stack.append(set(params))
            self.promoted_stack.append(promoted)
            self.return_type_stack.append((extras.get("return_type"),
                                          extras.get("type_params", [])))
            body_lines = self.block(body, container, 3)
            self.return_type_stack.pop()
            self.promoted_stack.pop()
            self.locals_stack.pop()
            args_name = self.fresh("__args")
            binds = []
            for i, p in enumerate(params):
                hint = extras.get("param_types", {}).get(p)
                value = self.check_expr(f"{args_name}[{i}]", hint)
                if p in promoted:
                    binds.append(f"                {self.ident(p)} = {value}; // {p}")
                else:
                    binds.append(f"                Object {self.ident(p)} = {value}; // {p}")
            inner = "\n".join(binds + body_lines)
            tail = "\n                return null;" if self._needs_return(body) else ""
            fn_java = f"(SahlRT.SahlFn) ({args_name}) -> {{\n" + inner + tail + "\n            }"
            if extras.get("is_async"):
                return ("java.util.concurrent.CompletableFuture.supplyAsync(() -> "
                        f"SahlRT.callFn({fn_java}))")
            return fn_java
        if kind == "await":
            return f"__sahlAwait({self.expr(node[1], container)})"
        if kind == "list":
            inner = ", ".join(self.expr(x, container) for x in node[1])
            return f"SahlRT.list({inner})"
        if kind == "dict":
            inner = ", ".join(
                f"{self.expr(k, container)}, {self.expr(v, container)}" for k, v in node[1])
            return f"SahlRT.map({inner})"
        if kind == "index":
            obj, key = node[1], node[2]
            if obj[0] == "var" and key[0] == "str":
                if obj[1] in ("الأب", "فوق", "super"):
                    return f"super.{self.ident(key[1])}"
                if obj[1] in ("نفسه", "this"):
                    if self.current_class is not None and \
                            self.current_class["kind"] == "enum":
                        member = {"الاسم": "__sahlName", "name": "__sahlName",
                                  "القيمة": "__sahlValue",
                                  "value": "__sahlValue"}.get(key[1])
                        if member:
                            return f"this.{member}"
                        if key[1] in ("الترتيب", "ordinal"):
                            return "((long) this.ordinal())"
                    return f"this.{self.ident(key[1])}"
                if obj[1] in self.classes:
                    info = self.classes[obj[1]]
                    if info["kind"] in ("enum", "interface"):
                        return f"{info['java']}.{self.ident(key[1])}"
                if obj[1] in self.var_types:
                    cls = self.classes[self.var_types[obj[1]]]["java"]
                    is_enum = self.classes[self.var_types[obj[1]]]["kind"] == "enum"
                    if is_enum and key[1] in ("الترتيب", "ordinal"):
                        return f"((long) (({cls}) {self.ident(obj[1])}).ordinal())"
                    member = {"الاسم": "__sahlName", "name": "__sahlName",
                              "القيمة": "__sahlValue", "value": "__sahlValue"}.get(
                                  key[1], self.ident(key[1])) if is_enum \
                        else self.ident(key[1])
                    return f"(({cls}) {self.ident(obj[1])}).{member}"
            if key[0] == "str" and obj[0] in ("call", "index", "await"):
                return (f"__sahlGetMember({self.expr(obj, container)}, "
                        f"{java_string(self.ident(key[1]))}, "
                        f"{java_string(key[1])})")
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
            _, callee, args, line = node[:4]
            type_args = node[4] if len(node) > 4 else None
            arg_str = ", ".join(self.expr(a, container) for a in args)
            if callee[0] == "var":
                name = callee[1]
                if name in ("الأب", "فوق", "super"):
                    # نداء بناء الأب بيتحول لـ super(...) في مولد الصنف
                    return "null /* الأب(...) */"
                if name in ("من_نوع", "is_type") and len(args) == 2 \
                        and args[1][0] == "str":
                    resolved = self.resolve_hint(args[1][1])
                    return (f"__sahlIsType({self.expr(args[0], container)}, "
                            f"{java_string(resolved)})")
                if name == "نص_عرض":
                    return f"SahlUI.textView({container}, {arg_str or chr(34) + chr(34)})"
                if name == "حقل_ادخال":
                    return f"SahlUI.input({container}, {arg_str or chr(34) + chr(34)})"
                if name == "شريط_تقدم":
                    return f"SahlUI.progress({container}, {arg_str or '0L'})"
                if name == "مفتاح":
                    return f"SahlUI.toggle({container}, {arg_str or chr(34) + chr(34)})"
                if name in ("بحث", "search"):
                    return f"SahlUI.search({container}, {arg_str or chr(34) + chr(34)})"
                if name == "محرر_كود":
                    return f"SahlDev.editor({container}, {arg_str or chr(34) + chr(34)})"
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
                    return f"SahlDesign.group({container}, {arg_str or chr(34) + chr(34)})"
                if name in ("شاشة_محادثة", "chat_screen"):
                    return f"SahlChat.chatScreen({container}, {arg_str})"
                if name in ("متصفح", "عارض_ويب", "webview", "browser"):
                    return f"SahlWeb.browser({container}, {arg_str or chr(34) + chr(34)})"
                if name in ("فيديو", "video"):
                    return f"SahlMedia.video({container}, {arg_str})"
                if name in ("خريطة", "map"):
                    return f"SahlMedia.map({container}, {arg_str})"
                if name in ("رسم_بياني", "chart"):
                    return f"SahlMedia.chart({container}, {arg_str})"
                if name in self.classes:
                    return self._construct_java(name, args, type_args, container)
                if name in BUILTINS and BUILTINS[name]:
                    return f"{BUILTINS[name]}({arg_str})"
                if name in self.fn_vars:
                    return f"SahlRT.callFn({self.ident(name)}, {arg_str})"
                if name in self.functions:
                    return self._function_call_java(name, args, type_args, container)
                return f"{self.ident(name)}({arg_str})"
            if callee[0] == "index":
                obj, key = callee[1], callee[2]
                if key[0] == "str":
                    if obj[0] == "var" and obj[1] in ("الأب", "فوق", "super"):
                        if self.current_class is not None and \
                                not self.current_class.get("parent"):
                            for iname in self.current_class.get("interfaces", []):
                                iinfo = self.classes.get(iname)
                                if iinfo and any(m[1] == key[1]
                                                 for m in iinfo["methods"]):
                                    return (f"{iinfo['java']}.super."
                                            f"{self.ident(key[1])}({arg_str})")
                        return f"super.{self.ident(key[1])}({arg_str})"
                    if obj[0] == "var" and obj[1] in ("نفسه", "this"):
                        return f"this.{self.ident(key[1])}({arg_str})"
                    if obj[0] == "var" and obj[1] in self.classes and \
                            self.classes[obj[1]]["kind"] == "enum":
                        return f"{self.classes[obj[1]]['java']}.{self.ident(key[1])}({arg_str})"
                    if obj[0] == "var" and obj[1] in self.var_types:
                        cls = self.classes[self.var_types[obj[1]]]["java"]
                        return f"(({cls}) {self.ident(obj[1])}).{self.ident(key[1])}({arg_str})"
                if key[0] == "str":
                    extra = f", {arg_str}" if arg_str else ""
                    return (f"__sahlCallMethod({self.expr(obj, container)}, "
                            f"{java_string(self.ident(key[1]))}{extra})")
                extra = f", {arg_str}" if arg_str else ""
                return f"SahlRT.callFn({self.expr(callee, container)}{extra})"
            extra = f", {arg_str}" if arg_str else ""
            return f"SahlRT.callFn({self.expr(callee, container)}{extra})"
        raise SahlError(f"تعبير مش مدعوم في المحول: {kind}")

    def _field_check(self, value_java, field_name):
        """فحص نوع حقل نفسه.حقل حسب إعلانه في الصنف الحالي/أبوه."""
        info = self.current_class
        if info is None:
            return value_java
        for fname, _default, ftype in self._all_fields(info):
            if fname == field_name and ftype:
                base, _a, _n = split_type(ftype)
                if base in info["type_params"]:
                    idx = info["type_params"].index(base)
                    return (f"__sahlCheckBound({value_java}, "
                            f"this.__sahlTypeArgs, {idx}L)")
                return self.check_expr(value_java, ftype)
        return value_java

    def _init_method(self, info):
        for method in info["methods"]:
            if method[1] in ("انشئ", "بناء"):
                return method
        if info.get("parent") and info["parent"] in self.classes:
            return self._init_method(self.classes[info["parent"]])
        return None

    def _construct_java(self, name, args, type_args, container):
        info = self.classes[name]
        bindings = {p: None for p in info["type_params"]}
        if type_args:
            for param, arg in zip(info["type_params"], type_args):
                bindings[param] = self.resolve_hint(arg)
        elif info["kind"] == "data":
            bindings = self._infer_bindings(
                info["type_params"], {f[0]: f[2] for f in info["fields"]},
                [f[0] for f in info["fields"]], args)
        else:
            init = self._init_method(info)
            if init is not None:
                bindings = self._infer_bindings(
                    info["type_params"],
                    stmt_extras(init).get("param_types", {}), init[2], args)
        checked = []
        if info["kind"] == "data":
            fields = self._all_fields(info)
            for i, arg in enumerate(args):
                hint = fields[i][2] if i < len(fields) else None
                checked.append(self.check_expr(self.expr(arg, container),
                                               hint, bindings))
        else:
            init = self._init_method(info)
            param_types = stmt_extras(init).get("param_types", {}) if init else {}
            params = init[2] if init else []
            for i, arg in enumerate(args):
                hint = param_types.get(params[i]) if i < len(params) else None
                checked.append(self.check_expr(self.expr(arg, container),
                                               hint, bindings))
        java = f"new {info['java']}({', '.join(checked)})"
        bound = [bindings.get(p) for p in info["type_params"]]
        if info["type_params"] and any(bound):
            bound_str = ", ".join(java_string(b or "اي") for b in bound)
            java = f"__sahlBindType({java}, {bound_str})"
        return java

    def _function_call_java(self, name, args, type_args, container):
        stmt = self.functions[name]
        extras = stmt_extras(stmt)
        bindings = self._infer_bindings(extras.get("type_params", []),
                                        extras.get("param_types", {}),
                                        stmt[2], args)
        if type_args:
            for param, arg in zip(extras.get("type_params", []), type_args):
                bindings[param] = self.resolve_hint(arg)
        checked = []
        for i, arg in enumerate(args):
            hint = extras.get("param_types", {}).get(
                stmt[2][i]) if i < len(stmt[2]) else None
            checked.append(self.check_expr(self.expr(arg, container),
                                           hint, bindings))
        java = f"{self.ident(name)}({', '.join(checked)})"
        if extras.get("return_type") and not extras.get("is_async"):
            java = self.check_expr(java, extras["return_type"], bindings)
        return java

    def _all_fields(self, info):
        """حقول الأب الأول (الابن يغلب) — [(اسم، افتراضي، نوع)]"""
        chain, cur = [], info
        while cur is not None:
            chain.append(cur)
            cur = self.classes.get(cur.get("parent")) if cur.get("parent") else None
        merged, order = {}, []
        for cls_info in reversed(chain):
            for field in cls_info["fields"]:
                if field[0] not in merged:
                    order.append(field[0])
                merged[field[0]] = field
        return [merged[n] for n in order]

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
            if type_hint:
                self.var_hints[name] = type_hint
                base, _a, _n = split_type(self.resolve_hint(type_hint))
                if base in self.classes:
                    self.var_types[name] = base
            if value is not None and value[0] == "call" and value[1][0] == "var" \
                    and value[1][1] in self.classes:
                self.var_types[name] = value[1][1]
            if value is not None and value[0] == "index" and value[1][0] == "var" \
                    and value[1][1] in self.classes and \
                    self.classes[value[1][1]]["kind"] == "enum":
                self.var_types[name] = value[1][1]
            if value is not None and value[0] == "lambda":
                self.fn_vars.add(name)
            val = self.expr(value, container) if value is not None else "null"
            if type_hint and value is not None:
                val = self.check_expr(val, type_hint)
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
                if target[1] in self.var_hints:
                    val = self.check_expr(val, self.var_hints[target[1]])
                return [f"{pad}{self.ident(target[1])} = {val};"]
            tobj, tkey = target[1], target[2]
            if tkey[0] == "str" and tobj[0] == "var" and tobj[1] in self.var_types:
                info = self.classes[self.var_types[tobj[1]]]
                cls = info["java"]
                for fname, _d, ftype in self._all_fields(info):
                    if fname == tkey[1] and ftype:
                        base, _a, _n = split_type(ftype)
                        if base in info["type_params"]:
                            idx = info["type_params"].index(base)
                            val = (f"__sahlCheckBound({val}, "
                                   f"(({cls}) {self.ident(tobj[1])}).__sahlTypeArgs, {idx}L)")
                        else:
                            val = self.check_expr(val, ftype)
                return [f"{pad}(({cls}) {self.ident(tobj[1])}).{self.ident(tkey[1])} = {val};"]
            if tkey[0] == "str" and tobj[0] == "var" and tobj[1] in ("الأب", "فوق", "super"):
                return [f"{pad}super.{self.ident(tkey[1])} = {val};"]
            if tkey[0] == "str" and tobj[0] == "var" and tobj[1] in ("نفسه", "this"):
                val = self._field_check(val, tkey[1])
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
            if stmt[3] is None:
                return [f"{pad}// دالة مجردة {stmt[1]}"]
            promoted_sink = []
            method = self._method_java(stmt, 1, promoted_sink)
            for pname in promoted_sink:
                if pname not in self.fields:
                    self.fields.append(pname)
            self.methods.append("\n".join(method))
            return []
        if kind == "type_alias":
            self.aliases[stmt[1]] = stmt[2]
            return [f"{pad}// اسم_نوع {stmt[1]} = {stmt[2]}"]
        if kind == "match":
            return self._match_java(stmt, container, indent)
        if kind == "return":
            val = self.expr(stmt[1], container) if stmt[1] is not None else "null"
            if self.return_type_stack and self.return_type_stack[-1][0]:
                hint, type_params = self.return_type_stack[-1]
                val = self.check_expr(val, hint, {p: None for p in type_params})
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

    def _method_java(self, stmt, indent, promoted_sink, prefix="private ",
                      body_override=None):
        """دالة/طريقة Java من عقدة fun — عامة/غير متزامنة/أنواع معاملات ورجوع."""
        _, name, params, body = stmt[:4]
        if body_override is not None:
            body = body_override
        extras = stmt_extras(stmt)
        pad = "    " * indent
        promoted = self._captured_locals(params, body)
        for pname in promoted:
            if pname not in promoted_sink:
                promoted_sink.append(pname)
        self.locals_stack.append(set(params))
        self.promoted_stack.append(promoted)
        self.return_type_stack.append((extras.get("return_type"),
                                       extras.get("type_params", [])))
        for pname, hint in extras.get("param_types", {}).items():
            self.var_hints[pname] = hint
        body_lines = self.block(body, "SahlUI.currentRoot()", indent + 2
                                if extras.get("is_async") else indent + 1)
        self.return_type_stack.pop()
        self.promoted_stack.pop()
        self.locals_stack.pop()
        params_java = ", ".join(
            f"Object {self.ident(p)}{'_arg' if p in promoted else ''}"
            for p in params)
        method = [f"{pad}{prefix}Object {self.ident(name)}({params_java}) "
                  f"{{ // {name}"]
        method += [f"{pad}    {self.ident(p)} = {self.ident(p)}_arg; // {p}"
                   for p in params if p in promoted]
        for pname in params:
            hint = extras.get("param_types", {}).get(pname)
            if hint:
                checked = self.check_expr(
                    self.ident(pname), hint,
                    {p: None for p in extras.get("type_params", [])})
                if checked != self.ident(pname):
                    # فحص بس من غير إعادة تعيين (عشان التقاط اللامبدا في async)
                    method.append(f"{pad}    {checked};")
        if extras.get("is_async"):
            method.append(f"{pad}    return java.util.concurrent."
                          f"CompletableFuture.supplyAsync(() -> {{")
            method += body_lines
            if self._needs_return(body):
                method.append(f"{pad}        return null;")
            method.append(f"{pad}    }});")
        else:
            method += body_lines
            if self._needs_return(body):
                method.append(f"{pad}    return null;")
        method.append(f"{pad}}}")
        return method

    def _pattern_java(self, subject, pattern, container):
        """(شرط Java، [(اسم ربط، تعبير قيمة)]) لنمط طابق."""
        kind = pattern[0]
        if kind == "wildcard":
            return "true", []
        if kind == "var":
            return "true", [(pattern[1], subject)]
        if kind == "lit":
            return f"SahlRT.eq({subject}, {self.expr(pattern[1], container)})", []
        if kind == "enum":
            info = self.classes.get(pattern[1])
            if info is not None:
                return f"{subject} == {info['java']}.{self.ident(pattern[2])}", []
            return "false", []
        if kind == "type":
            resolved = self.resolve_hint(pattern[1])
            binds = [(pattern[2], subject)] if pattern[2] != "_" else []
            return f"__sahlIsType({subject}, {java_string(resolved)})", binds
        if kind == "list":
            conds = [f"{subject} instanceof java.util.List",
                     f"((java.util.List<?>) {subject}).size() == {len(pattern[1])}"]
            binds = []
            for i, sub in enumerate(pattern[1]):
                cond, sub_binds = self._pattern_java(
                    f"((java.util.List<?>) {subject}).get({i})", sub, container)
                if cond != "true":
                    conds.append(cond)
                binds += sub_binds
            return "(" + " && ".join(conds) + ")", binds
        return "false", []

    def _match_java(self, stmt, container, indent):
        pad = "    " * indent
        subject = self.fresh("__match")
        lines = [f"{pad}{{",
                 f"{pad}    Object {subject} = {self.expr(stmt[1], container)};"]
        cases = stmt[2]

        def gen_case(index, level):
            if index >= len(cases):
                return []
            patterns, guard, body = cases[index]
            ipad = "    " * level
            conds, binds = [], []
            for pattern in patterns:
                cond, pattern_binds = self._pattern_java(subject, pattern,
                                                         container)
                conds.append(cond)
                if not binds:
                    binds = pattern_binds
            out = [f"{ipad}if ({' || '.join(conds)}) {{"]
            if self.locals_stack:
                for bname, _value in binds:
                    self.locals_stack[-1].add(bname)
            out += [f"{ipad}    Object {self.ident(bname)} = {value}; // {bname}"
                    for bname, value in binds]
            if guard is not None:
                out.append(f"{ipad}    if (SahlRT.truthy("
                           f"{self.expr(guard, container)})) {{")
                out += self.block(body, container, level + 2)
                out.append(f"{ipad}    }} else {{")
                out += gen_case(index + 1, level + 2)
                out.append(f"{ipad}    }}")
            else:
                out += self.block(body, container, level + 1)
            out.append(f"{ipad}}} else {{")
            out += gen_case(index + 1, level + 1)
            out.append(f"{ipad}}}")
            return out

        lines += gen_case(0, indent + 1)
        lines.append(f"{pad}}}")
        return lines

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
            if not isinstance(stmt, tuple) or not stmt or \
                    not isinstance(stmt[0], str):
                continue
            if stmt[0] == "class":
                _, name, body = stmt[:3]
                extras = stmt_extras(stmt)
                kind = extras.get("kind", "class")
                prefix = {"interface": "Iface_", "enum": "Enum_"}.get(kind, "Cls_")
                self.classes[name] = {
                    "fields": [(m[1], m[2], m[4] if len(m) > 4 else None)
                               for m in body if m[0] == "let"],
                    "methods": [m for m in body if m[0] == "fun"],
                    "java": prefix + self.ident(name),
                    "kind": kind,
                    "parent": extras.get("parent"),
                    "parent_type_args": extras.get("parent_type_args", []),
                    "interfaces": extras.get("interfaces", []),
                    "type_params": extras.get("type_params", []),
                    "is_abstract": bool(extras.get("is_abstract")),
                    "enum_members": extras.get("enum_members", []),
                    "data_fields": extras.get("data_fields", []),
                    "constants": [m for m in body if m[0] == "let"]
                    if kind == "interface" else [],
                }
            elif stmt[0] == "type_alias":
                self.aliases[stmt[1]] = stmt[2]
            elif stmt[0] == "fun":
                self.functions.setdefault(stmt[1], stmt)
            for part in stmt[1:]:
                if isinstance(part, list):
                    self._register_classes(part)

    def _ancestor_infos(self, info):
        out, cur = [], info
        while cur.get("parent") and cur["parent"] in self.classes:
            cur = self.classes[cur["parent"]]
            out.append(cur)
        return out

    def _methods_java(self, info, extra_fields, default_prefix="public "):
        chunks = []
        previous_class = self.current_class
        self.current_class = info
        for method in info["methods"]:
            _, mname, mparams, mbody = method[:4]
            mex = stmt_extras(method)
            params_java = ", ".join(f"Object {self.ident(p)}" for p in mparams)
            if mbody is None or mex.get("is_abstract"):
                if info["kind"] == "interface":
                    chunks.append([f"        Object {self.ident(mname)}"
                                   f"({params_java}); // {mname}"])
                elif info["kind"] == "class":
                    chunks.append([f"        public abstract Object {self.ident(mname)}"
                                   f"({params_java}); // {mname}"])
                continue
            prefix = "default " if info["kind"] == "interface" else default_prefix
            body_override = None
            if mname in ("انشئ", "بناء") and info.get("parent"):
                body_override = [s for s in mbody if not (
                    s[0] == "expr" and s[1][0] == "call" and s[1][1][0] == "var"
                    and s[1][1][1] in ("الأب", "فوق", "super"))]
            self.class_field_sink = extra_fields
            chunk = self._method_java(method, 2, extra_fields, prefix=prefix,
                                      body_override=body_override)
            self.class_field_sink = None
            chunks.append(chunk)
        self.current_class = previous_class
        return chunks

    def _class_java(self):
        chunks = []
        for name, info in self.classes.items():
            if info["kind"] == "interface":
                chunks.append(self._interface_java(name, info))
            elif info["kind"] == "enum":
                chunks.append(self._enum_java(name, info))
            elif info["kind"] == "data":
                chunks.append(self._data_java(name, info))
            else:
                chunks.append(self._plain_class_java(name, info))
        return "\n\n".join(chunks)

    def _interface_java(self, name, info):
        extends = ""
        parents = [self.classes[i]["java"] for i in info["interfaces"]
                   if i in self.classes]
        if parents:
            extends = " extends " + ", ".join(parents)
        lines = [f"    static interface {info['java']}{extends} {{ // واجهة {name}"]
        for const in info["constants"]:
            val = self.expr(const[2], "SahlUI.currentRoot()") \
                if const[2] is not None else "null"
            lines.append(f"        Object {self.ident(const[1])} = {val}; "
                         f"// {const[1]}")
        extra_fields = []
        for chunk in self._methods_java(info, extra_fields):
            lines += chunk
        lines.append("    }")
        return "\n".join(lines)

    def _enum_java(self, name, info):
        implements = ""
        ifaces = [self.classes[i]["java"] for i in info["interfaces"]
                  if i in self.classes]
        if ifaces:
            implements = " implements " + ", ".join(ifaces)
        lines = [f"    enum {info['java']}{implements} {{ // تعداد {name}"]
        members = []
        for ordinal, (mname, mvalue) in enumerate(info["enum_members"]):
            val = self.expr(mvalue, "SahlUI.currentRoot()") \
                if mvalue is not None else f"{ordinal}L"
            members.append(f"        {self.ident(mname)}("
                           f"{java_string(name + '.' + mname)}, "
                           f"{java_string(mname)}, {val})")
        lines.append(",\n".join(members) + ";")
        lines += [
            "        public final Object __sahlLabel;",
            "        public final Object __sahlName;",
            "        public final Object __sahlValue;",
            f"        {info['java']}(Object label, Object memberName, Object value) {{",
            "            this.__sahlLabel = label;",
            "            this.__sahlName = memberName;",
            "            this.__sahlValue = value;",
            "        }",
            "        public String toString() { return String.valueOf(__sahlLabel); }",
            f"        public static Object {self.ident('كل_القيم')}() {{",
            f"            java.util.List<Object> out = new java.util.ArrayList<>();",
            f"            for ({info['java']} v : values()) out.add(v);",
            "            return out;",
            "        }",
            f"        public static Object {self.ident('من_اسم')}(Object memberName) {{",
            f"            for ({info['java']} v : values())",
            "                if (SahlRT.eq(v.__sahlName, memberName)) return v;",
            "            throw new RuntimeException(\"عضو تعداد مش موجود: \" + memberName);",
            "        }",
        ]
        extra_fields = []
        for chunk in self._methods_java(info, extra_fields):
            lines += chunk
        lines.append("    }")
        return "\n".join(lines)

    def _super_call_java(self, info, own_init, forward_params):
        parent = self.classes.get(info["parent"]) if info.get("parent") else None
        if parent is None:
            return None
        if parent["kind"] == "data":
            parent_arity = len(self._all_fields(parent))
        else:
            parent_init = self._init_method(parent)
            parent_arity = len(parent_init[2]) if parent_init else 0
        if own_init is not None:
            for stmt in own_init[3] or []:
                if stmt[0] == "expr" and stmt[1][0] == "call" and \
                        stmt[1][1][0] == "var" and \
                        stmt[1][1][1] in ("الأب", "فوق", "super"):
                    args = ", ".join(self.expr(a, "SahlUI.currentRoot()")
                                     for a in stmt[1][2])
                    return f"            super({args});"
            return "            super(" + ", ".join(["null"] * parent_arity) + ");"
        if forward_params is not None:
            args = ", ".join(self.ident(p) for p in forward_params)
            return f"            super({args});"
        return "            super(" + ", ".join(["null"] * parent_arity) + ");"

    def _plain_class_java(self, name, info):
        java = info["java"]
        ancestors = self._ancestor_infos(info)
        ancestor_field_names = {f[0] for anc in ancestors for f in anc["fields"]}
        extra_fields = []
        method_chunks = self._methods_java(info, extra_fields)
        own_init = next((m for m in info["methods"]
                         if m[1] in ("انشئ", "بناء")), None)
        inherited_init = self._init_method(info) if own_init is None else None
        ctor_params = (own_init or inherited_init)[2] \
            if (own_init or inherited_init) else []
        decl = "abstract static class" if info["is_abstract"] else "static class"
        extends = ""
        if info.get("parent") and info["parent"] in self.classes:
            extends = f" extends {self.classes[info['parent']]['java']}"
        implements = ""
        ifaces = [self.classes[i]["java"] for i in info["interfaces"]
                  if i in self.classes]
        if ifaces:
            implements = " implements " + ", ".join(ifaces)
        lines = [f"    {decl} {java}{extends}{implements} {{ // صنف {name}"]
        for fname, _default, _ftype in info["fields"]:
            if fname not in ancestor_field_names:
                lines.append(f"        Object {self.ident(fname)}; // {fname}")
        if info["type_params"] and not any(a["type_params"] for a in ancestors):
            lines.append("        public Object __sahlTypeArgs;")
        field_names = {f[0] for f in self._all_fields(info)}
        for fname in extra_fields:
            if fname not in field_names:
                lines.append(f"        Object {self.ident(fname)}; // {fname} (ملتقط)")
        params_java = ", ".join(f"Object {self.ident(p)}" for p in ctor_params)
        lines.append(f"        {java}({params_java}) {{")
        super_call = self._super_call_java(
            info, own_init, ctor_params if own_init is None else None)
        if super_call:
            lines.append(super_call)
        previous_class = self.current_class
        self.current_class = info
        for fname, fvalue, _ftype in info["fields"]:
            val = self.expr(fvalue, "SahlUI.currentRoot()") \
                if fvalue is not None else "null"
            lines.append(f"            this.{self.ident(fname)} = {val};")
        self.current_class = previous_class
        if own_init:
            args = ", ".join(self.ident(p) for p in ctor_params)
            lines.append(f"            this.{self.ident(own_init[1])}({args});")
        lines.append("        }")
        for chunk in method_chunks:
            lines += chunk
        lines.append("    }")
        return "\n".join(lines)

    def _data_java(self, name, info):
        java = info["java"]
        ancestors = self._ancestor_infos(info)
        ancestor_field_names = {f[0] for anc in ancestors for f in anc["fields"]}
        extra_fields = []
        method_chunks = self._methods_java(info, extra_fields)
        fields = self._all_fields(info)
        extends = ""
        if info.get("parent") and info["parent"] in self.classes:
            extends = f" extends {self.classes[info['parent']]['java']}"
        implements = ""
        ifaces = [self.classes[i]["java"] for i in info["interfaces"]
                  if i in self.classes]
        if ifaces:
            implements = " implements " + ", ".join(ifaces)
        lines = [f"    static class {java}{extends}{implements} "
                 f"{{ // صنف_بيانات {name}"]
        for fname, _default, _ftype in info["fields"]:
            if fname not in ancestor_field_names:
                lines.append(f"        Object {self.ident(fname)}; // {fname}")
        if info["type_params"] and not any(a["type_params"] for a in ancestors):
            lines.append("        public Object __sahlTypeArgs;")
        field_names = {f[0] for f in fields}
        for fname in extra_fields:
            if fname not in field_names:
                lines.append(f"        Object {self.ident(fname)}; // {fname} (ملتقط)")
        required = len([f for f in fields if f[1] is None])
        # منشئات بأعداد مختلفة عشان القيم الافتراضية
        for arity in range(required, len(fields)):
            params = ", ".join(f"Object {self.ident(f[0])}"
                               for f in fields[:arity])
            delegate = [self.ident(f[0]) for f in fields[:arity]]
            for fname, fdefault, _ftype in fields[arity:]:
                delegate.append(self.expr(fdefault, "SahlUI.currentRoot()")
                                if fdefault is not None else "null")
            lines.append(f"        {java}({params}) {{ "
                         f"this({', '.join(delegate)}); }}")
        params_java = ", ".join(f"Object {self.ident(f[0])}" for f in fields)
        lines.append(f"        {java}({params_java}) {{")
        super_call = self._super_call_java(info, None, None)
        if super_call:
            # أب البيانات بياخد حقوله الأولى من معاملاتنا
            parent = self.classes.get(info["parent"]) if info.get("parent") else None
            if parent is not None and parent["kind"] == "data":
                parent_fields = self._all_fields(parent)
                args = ", ".join(self.ident(f[0]) for f in parent_fields)
                super_call = f"            super({args});"
            lines.append(super_call)
        own_names = {f[0] for f in info["fields"]}
        for fname, _fdefault, ftype in fields:
            if fname in own_names and fname not in ancestor_field_names:
                val = self.check_expr(self.ident(fname), ftype,
                                      {p: None for p in info["type_params"]})
                lines.append(f"            this.{self.ident(fname)} = {val};")
        lines.append("        }")
        # مساواة/بصمة/نص/نسخ
        eq_parts = " && ".join(
            f"SahlRT.eq(this.{self.ident(f[0])}, other.{self.ident(f[0])})"
            for f in fields) or "true"
        lines += [
            "        public boolean equals(Object o) {",
            f"            if (!(o instanceof {java})) return false;",
            f"            {java} other = ({java}) o;",
            f"            return {eq_parts};",
            "        }",
            "        public int hashCode() {",
            "            int h = 17;",
        ]
        for fname, _d, _t in fields:
            lines.append(f"            h = 31 * h + java.util.Objects."
                         f"hashCode(this.{self.ident(fname)});")
        lines.append("            return h;")
        lines.append("        }")
        text_parts = " + ".join(
            [java_string(name + "(")] +
            [part for i, (fname, _d, _t) in enumerate(fields)
             for part in ([java_string("، ")] if i else []) +
             [java_string(fname + ": "),
              f"SahlRT.text(this.{self.ident(fname)})"]] +
            [java_string(")")])
        lines.append(f"        public String toString() {{ return {text_parts}; }}")
        all_args = ", ".join(f"this.{self.ident(f[0])}" for f in fields)
        lines += [
            f"        public Object {self.ident('انسخ')}() {{",
            f"            return new {java}({all_args});",
            "        }",
            f"        public Object {self.ident('انسخ')}(Object overrides) {{",
        ]
        for fname, _d, _t in fields:
            lines.append(
                f"            Object {self.ident(fname)}_v = "
                f"(overrides instanceof java.util.Map && "
                f"((java.util.Map<?, ?>) overrides).containsKey({java_string(fname)})) "
                f"? ((java.util.Map<?, ?>) overrides).get({java_string(fname)}) "
                f": this.{self.ident(fname)};")
        copy_args = ", ".join(f"{self.ident(f[0])}_v" for f in fields)
        lines.append(f"            return new {java}({copy_args});")
        lines.append("        }")
        for chunk in method_chunks:
            lines += chunk
        lines.append("    }")
        return "\n".join(lines)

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

    def _helpers_java(self):
        """مساعدات أنواع/async تتولد جوه MainActivity (من غير لمس runtime)."""
        cases = []
        for name, info in self.classes.items():
            cases.append(f'            case {java_string(name)}: '
                         f'return value instanceof {info["java"]};')
        cases_java = "\n".join(cases)
        return '''    // ---------- مساعدات سهل 0.7: أنواع/عام/غير متزامن ----------
    private static String __sahlTypeBase(String hint) {
        String h = hint.trim();
        if (h.endsWith("؟") || h.endsWith("?")) h = h.substring(0, h.length() - 1);
        int lt = h.indexOf('<');
        return (lt >= 0 ? h.substring(0, lt) : h).trim();
    }

    private static String __sahlTypeArg(String hint, int index) {
        int lt = hint.indexOf('<');
        int gt = hint.lastIndexOf('>');
        if (lt < 0 || gt <= lt) return null;
        String inner = hint.substring(lt + 1, gt);
        int depth = 0, start = 0, current = 0;
        for (int i = 0; i < inner.length(); i++) {
            char c = inner.charAt(i);
            if (c == '<') depth++;
            else if (c == '>') depth--;
            else if ((c == '،' || c == ',') && depth == 0) {
                if (current == index) return inner.substring(start, i).trim();
                current++;
                start = i + 1;
            }
        }
        return current == index ? inner.substring(start).trim() : null;
    }

    private static boolean __sahlIsType(Object value, String hint) {
        if (hint == null) return true;
        String h = hint.trim();
        boolean nullable = h.endsWith("؟") || h.endsWith("?");
        String base = __sahlTypeBase(h);
        if (value == null) {
            return nullable || base.equals("اي") || base.equals("أي")
                    || base.equals("عنصر") || base.equals("any")
                    || base.equals("فاضي");
        }
        switch (base) {
            case "اي": case "أي": case "عنصر": case "any": return true;
            case "رقم": case "number":
                return value instanceof Number && !(value instanceof Boolean);
            case "نص": case "string": return value instanceof String;
            case "منطقي": case "bool": return value instanceof Boolean;
            case "قائمة": case "list": {
                if (!(value instanceof java.util.List)) return false;
                String arg = __sahlTypeArg(h, 0);
                if (arg == null) return true;
                for (Object item : (java.util.List<?>) value) {
                    if (!__sahlIsType(item, arg)) return false;
                }
                return true;
            }
            case "قاموس": case "dict": {
                if (!(value instanceof java.util.Map)) return false;
                String arg = __sahlTypeArg(h, 1);
                if (arg == null) return true;
                for (Object item : ((java.util.Map<?, ?>) value).values()) {
                    if (!__sahlIsType(item, arg)) return false;
                }
                return true;
            }
__CASES__
            default: return true; // معامل نوع ممحو (erasure)
        }
    }

    private static Object __sahlCheckType(Object value, String hint) {
        if (!__sahlIsType(value, hint)) {
            throw new RuntimeException("النوع غلط: كنت مستني «" + hint
                    + "» بس جالي «" + SahlRT.typeOf(value) + "»");
        }
        return value;
    }

    private static Object __sahlBindType(Object instance, String... typeArgs) {
        try {
            java.lang.reflect.Field field =
                    instance.getClass().getField("__sahlTypeArgs");
            java.util.List<Object> bound = new java.util.ArrayList<>();
            for (String arg : typeArgs) bound.add(arg);
            field.set(instance, bound);
        } catch (Exception ignored) { }
        return instance;
    }

    private static Object __sahlCheckBound(Object value, Object typeArgs, Object index) {
        if (typeArgs instanceof java.util.List) {
            int i = (int) SahlRT.num(index);
            java.util.List<?> bound = (java.util.List<?>) typeArgs;
            if (i < bound.size()) {
                return __sahlCheckType(value, String.valueOf(bound.get(i)));
            }
        }
        return value;
    }

    private static Object __sahlGetMember(Object target, String field, String name) {
        if (target instanceof java.util.Map || target instanceof java.util.List
                || target instanceof String) {
            return SahlRT.get(target, name);
        }
        if (target == null) {
            throw new RuntimeException("مش قادر أوصل لـ «" + name + "» على قيمة فاضية");
        }
        try {
            return target.getClass().getField(field).get(target);
        } catch (Exception ignored) { }
        try {
            return target.getClass().getDeclaredField(field).get(target);
        } catch (Exception ignored) { }
        if (name.equals("الاسم") || name.equals("name")) {
            try { return target.getClass().getField("__sahlName").get(target); }
            catch (Exception ignored) { }
        }
        if (name.equals("القيمة") || name.equals("value")) {
            try { return target.getClass().getField("__sahlValue").get(target); }
            catch (Exception ignored) { }
        }
        if ((name.equals("الترتيب") || name.equals("ordinal"))
                && target instanceof Enum) {
            return (long) ((Enum<?>) target).ordinal();
        }
        throw new RuntimeException("مفيش عضو «" + name + "» هنا");
    }

    private static Object __sahlCallMethod(Object target, String method,
                                           Object... args) {
        if (target == null) {
            throw new RuntimeException("مش قادر أنادي دالة على قيمة فاضية");
        }
        Class<?>[] types = new Class<?>[args.length];
        java.util.Arrays.fill(types, Object.class);
        try {
            java.lang.reflect.Method m =
                    target.getClass().getMethod(method, types);
            return m.invoke(target, args);
        } catch (java.lang.reflect.InvocationTargetException e) {
            Throwable cause = e.getCause() != null ? e.getCause() : e;
            if (cause instanceof RuntimeException) throw (RuntimeException) cause;
            throw new RuntimeException(String.valueOf(cause.getMessage()));
        } catch (Exception e) {
            throw new RuntimeException("مش قادر أنادي الدالة: " + e.getMessage());
        }
    }

    private static Object __sahlAwait(Object value) {
        if (value instanceof java.util.concurrent.CompletableFuture) {
            try {
                return ((java.util.concurrent.CompletableFuture<?>) value).join();
            } catch (java.util.concurrent.CompletionException e) {
                Throwable cause = e.getCause() != null ? e.getCause() : e;
                if (cause instanceof RuntimeException) throw (RuntimeException) cause;
                throw new RuntimeException(String.valueOf(cause.getMessage()));
            }
        }
        return value;
    }
'''.replace("__CASES__", cases_java)

    def generate(self, source=None, stmts=None):
        """يولد MainActivity.java من مصدر أو AST مدمج (ملفات متعددة)."""
        ast = stmts if stmts is not None else Parser(tokenize(source)).parse()
        for stmt in ast:
            if stmt[0] == "app" and stmt[1][0] == "str":
                self.app_name = stmt[1][1]
                break
        self._register_classes(ast)
        _web_names = {"متصفح", "عارض_ويب", "webview", "browser", "خريطة", "map",
                      "اجلب_رابط", "fetch", "طقس", "weather", "فيديو", "video",
                      "شغل_صوت", "نزل_رابط"}
        for _st in walk_stmts(ast):
            for _x in stmt_exprs(_st):
                for _e in walk_exprs(_x):
                    if _e[0] == "call" and _e[1][0] == "var" and _e[1][1] in _web_names:
                        if "android.permission.INTERNET" not in self.permissions:
                            self.permissions.append("android.permission.INTERNET")
        theme_arg = self._setup_theme_arg(ast)
        # تعريفات المستوى الأعلى (من ملفات مستوردة) + جسم تطبيق، بنفس الترتيب
        body_lines = []
        for stmt in ast:
            if stmt[0] == "app":
                body_lines += self.block(stmt[2], "root", 2)
            else:
                body_lines += self.stmt(stmt, "root", 2)
        classes_java = self._class_java()
        helpers_java = self._helpers_java()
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
import com.sahl.runtime.SahlMedia;
import com.sahl.runtime.SahlRT;
import com.sahl.runtime.SahlWeb;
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

{helpers_java}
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
