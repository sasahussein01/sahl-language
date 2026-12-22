#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محول سهل -> Java (Android): ياخد AST من sahl.py ويولد MainActivity.java
بيستخدم مكتبة التشغيل com.sahl.runtime (واجهة Material 3 + APIs الهاتف).
"""
import hashlib
import json
import re

from sahl import Parser, tokenize, SahlError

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
    def __init__(self, package="com.mostafa.sahlapp"):
        self.package = package
        self.idents = {}
        self.fields = []          # top-level variables -> Activity fields
        self.methods = []         # generated Java methods
        self.permissions = []
        self.app_name = "تطبيق سهل"
        self.counter = 0
        self.locals_stack = []    # sets of local names (inside functions/loops)

    def ident(self, name):
        return java_ident(name, self.idents)

    def is_local(self, name):
        return any(name in s for s in self.locals_stack)

    def fresh(self, prefix):
        self.counter += 1
        return f"{prefix}{self.counter}"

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
            return self.ident(node[1])
        if kind == "list":
            inner = ", ".join(self.expr(x, container) for x in node[1])
            return f"SahlRT.list({inner})"
        if kind == "dict":
            inner = ", ".join(
                f"{self.expr(k, container)}, {self.expr(v, container)}" for k, v in node[1])
            return f"SahlRT.map({inner})"
        if kind == "index":
            return f"SahlRT.get({self.expr(node[1], container)}, {self.expr(node[2], container)})"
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
                if name in BUILTINS and BUILTINS[name]:
                    return f"{BUILTINS[name]}({arg_str})"
                return f"{self.ident(name)}({arg_str})"
            raise SahlError("نداء الدوال المتقدم مش مدعوم في محول أندرويد لسه", line)
        raise SahlError(f"تعبير مش مدعوم في المحول: {kind}")

    # ---------- statements ----------
    def block(self, stmts, container, indent):
        lines = []
        for stmt in stmts:
            lines.extend(self.stmt(stmt, container, indent))
        return lines

    def stmt(self, stmt, container, indent):
        pad = "    " * indent
        kind = stmt[0]
        if kind == "let":
            _, name, value, _ = stmt
            jname = self.ident(name)
            val = self.expr(value, container) if value is not None else "null"
            if self.locals_stack:
                self.locals_stack[-1].add(name)
                return [f"{pad}Object {jname} = {val}; // {name}"]
            if name not in self.fields:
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
                return [f"{pad}{self.ident(target[1])} = {val};"]
            obj = self.expr(target[1], container)
            key = self.expr(target[2], container)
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
            lines = [
                f"{pad}for (Object {jname} = {self.expr(start, container)}; "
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
            lines = [f"{pad}for (Object {jname} : (java.util.List<Object>) {self.expr(iterable, container)}) {{"]
            lines += self.block(body, container, indent + 1)
            lines.append(f"{pad}}}")
            self.locals_stack.pop()
            return lines
        if kind == "fun":
            _, name, params, body, _ = stmt
            self.locals_stack.append(set(params))
            body_lines = self.block(body, container, 2)
            self.locals_stack.pop()
            params_java = ", ".join(f"Object {self.ident(p)}" for p in params)
            method = [f"    private Object {self.ident(name)}({params_java}) {{ // دالة {name}"]
            method += body_lines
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
            lines = [f"{pad}{{", f"{pad}    android.widget.LinearLayout {var} = SahlUI.{fn}({container});"]
            lines += self.block(stmt[1], var, indent + 1)
            lines.append(f"{pad}}}")
            return lines
        if kind == "button":
            _, label, icon, body, _ = stmt
            icon_java = self.expr(icon, container) if icon is not None else "null"
            lines = [f"{pad}SahlUI.button({container}, {self.expr(label, container)}, {icon_java}, () -> {{"]
            lines += self.block(body, container, indent + 1)
            lines.append(f"{pad}}});")
            return lines
        if kind == "app":
            return self.block(stmt[2], container, indent)
        raise SahlError(f"جملة مش مدعومة في المحول: {kind}")

    def generate(self, source):
        ast = Parser(tokenize(source)).parse()
        app_body = ast
        for stmt in ast:
            if stmt[0] == "app":
                if stmt[1][0] == "str":
                    self.app_name = stmt[1][1]
                app_body = stmt[2]
                break
        body_lines = self.block(app_body, "root", 2)
        fields_java = "\n".join(
            f"    private Object {self.ident(f)}; // {f}" for f in self.fields)
        methods_java = "\n\n".join(self.methods)
        return f"""package {self.package};

import android.app.Activity;
import android.os.Bundle;
import android.widget.LinearLayout;
import com.sahl.runtime.SahlRT;
import com.sahl.runtime.SahlUI;

/** Generated by Sahl compiler (سهل) — do not edit by hand. */
public class MainActivity extends Activity {{
{fields_java}

    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        LinearLayout root = SahlUI.setup(this, {java_string(self.app_name)});
{chr(10).join(body_lines)}
    }}

{methods_java}
}}
"""


def transpile(source, package="com.mostafa.sahlapp"):
    gen = Codegen(package)
    java = gen.generate(source)
    return java, gen.app_name, gen.permissions
