package com.sahl.studio;

import com.sahl.runtime.SahlRT;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Sahl interpreter in Java — powers Sahl Studio on the phone.
 * Same language as sahl.py: Arabic/Egyptian keywords + English aliases,
 * variables, functions, if/else, loops, lists, dicts, UI DSL via Host.
 */
public final class SahlInterpreter {

    public interface Host {
        void print(String text);
        Object rootContainer();
        void heading(Object parent, String text);
        void subtitle(Object parent, String text);
        void spacer(Object parent, double dp);
        void lottie(Object parent, String name);
        Object beginCard(Object parent);
        Object beginRow(Object parent);
        Object beginColumn(Object parent);
        void button(Object parent, String label, String icon, Runnable click);
        Object textView(Object parent, String text);
        Object setText(Object view, String text);
        Object input(Object parent, String hint);
        String inputValue(Object view);
        /** Device builtins (اهتز، اشعار، معلومات_الجهاز...). Return Host.UNKNOWN if not handled. */
        Object builtin(String name, List<Object> args);
        Object UNKNOWN = new Object();
    }

    public static class SahlError extends RuntimeException {
        public SahlError(String msg, int line) { super("سطر " + line + ": " + msg); }
    }

    private static class ReturnSignal extends RuntimeException {
        final Object value; ReturnSignal(Object v) { value = v; }
    }
    private static class BreakSignal extends RuntimeException {}
    private static class ContinueSignal extends RuntimeException {}

    // ---------------- Lexer ----------------
    static class Token {
        final String type, value; final int line;
        Token(String t, String v, int l) { type = t; value = v; line = l; }
    }

    private static final Map<String, String> KEYWORDS = new HashMap<>();
    static {
        String[][] kw = {
            {"متغير","LET"},{"ثابت","LET"},{"اطبع","PRINT"},{"لو","IF"},{"ولا","ELSE"},
            {"طالما","WHILE"},{"كرر","FOR"},{"من","FROM"},{"الى","TO"},{"إلى","TO"},
            {"في","IN"},{"خطوة","STEP"},{"دالة","FUN"},{"رجع","RETURN"},
            {"اقطع","BREAK"},{"كمل","CONTINUE"},{"صح","TRUE"},{"غلط","FALSE"},
            {"فاضي","NULL"},{"و","AND"},{"او","OR"},{"أو","OR"},{"مش","NOT"},
            {"تطبيق","APP"},{"عنوان","HEADING"},{"وصف","SUBTITLE"},{"بطاقة","CARD"},
            {"صف","ROW"},{"عمود","COLUMN"},{"زر","BUTTON"},{"ايقونة","ICON"},
            {"أيقونة","ICON"},{"مسافة","SPACER"},{"متحرك","LOTTIE"},{"صلاحية","PERMISSION"},
            {"let","LET"},{"var","LET"},{"print","PRINT"},{"if","IF"},{"else","ELSE"},
            {"while","WHILE"},{"for","FOR"},{"from","FROM"},{"to","TO"},{"in","IN"},
            {"step","STEP"},{"fun","FUN"},{"function","FUN"},{"return","RETURN"},
            {"break","BREAK"},{"continue","CONTINUE"},{"true","TRUE"},{"false","FALSE"},
            {"null","NULL"},{"and","AND"},{"or","OR"},{"not","NOT"},
            {"app","APP"},{"heading","HEADING"},{"subtitle","SUBTITLE"},{"card","CARD"},
            {"row","ROW"},{"column","COLUMN"},{"button","BUTTON"},{"icon","ICON"},
            {"spacer","SPACER"},{"lottie","LOTTIE"},{"permission","PERMISSION"},
        };
        for (String[] p : kw) KEYWORDS.put(p[0], p[1]);
    }

    static List<Token> tokenize(String src) {
        List<Token> out = new ArrayList<>();
        int i = 0, line = 1, n = src.length();
        while (i < n) {
            char c = src.charAt(i);
            if (c == '\n') { line++; i++; continue; }
            if (c == ' ' || c == '\t' || c == '\r' || c == ';') { i++; continue; }
            if (c == '،') { out.add(new Token(",", ",", line)); i++; continue; }
            if (c == '#') { while (i < n && src.charAt(i) != '\n') i++; continue; }
            if (Character.isDigit(c)) {
                int j = i;
                while (j < n && (Character.isDigit(src.charAt(j)) || src.charAt(j) == '.')) j++;
                out.add(new Token("NUMBER", src.substring(i, j), line)); i = j; continue;
            }
            if (c == '"' || c == '\'') {
                char q = c; int j = i + 1; StringBuilder sb = new StringBuilder();
                while (j < n && src.charAt(j) != q) {
                    if (src.charAt(j) == '\\' && j + 1 < n) {
                        char e = src.charAt(j + 1);
                        sb.append(e == 'n' ? '\n' : e == 't' ? '\t' : e);
                        j += 2;
                    } else { sb.append(src.charAt(j)); j++; }
                }
                if (j >= n) throw new SahlError("نص مش مقفول بعلامة تنصيص", line);
                out.add(new Token("STRING", sb.toString(), line)); i = j + 1; continue;
            }
            if (Character.isLetter(c) || c == '_') {
                int j = i;
                while (j < n && (Character.isLetterOrDigit(src.charAt(j)) || src.charAt(j) == '_')) j++;
                String w = src.substring(i, j);
                String t = KEYWORDS.get(w);
                out.add(new Token(t != null ? t : "IDENT", w, line)); i = j; continue;
            }
            String two = i + 1 < n ? src.substring(i, i + 2) : "";
            if (two.equals("==") || two.equals("!=") || two.equals("<=") || two.equals(">=")
                    || two.equals("+=") || two.equals("-=") || two.equals("*=")
                    || two.equals("/=") || two.equals("//") || two.equals("&&") || two.equals("||")) {
                out.add(new Token(two, two, line)); i += 2; continue;
            }
            if ("+-*/%(){}[],:=<>!.".indexOf(c) >= 0) {
                out.add(new Token(String.valueOf(c), String.valueOf(c), line)); i++; continue;
            }
            throw new SahlError("حرف مش مفهوم: " + c, line);
        }
        out.add(new Token("EOF", "", line));
        return out;
    }

    // ---------------- AST ----------------
    static class Node {
        final String kind; final int line;
        String s; Object a, b, c, d;
        List<Node> list;
        Node(String kind, int line) { this.kind = kind; this.line = line; }
    }

    static class Parser {
        final List<Token> toks; int pos = 0;
        Parser(List<Token> t) { toks = t; }
        Token peek() { return toks.get(Math.min(pos, toks.size() - 1)); }
        Token advance() { Token t = toks.get(pos); if (pos < toks.size() - 1) pos++; return t; }
        boolean match(String type) { if (peek().type.equals(type)) { advance(); return true; } return false; }
        Token expect(String type, String what) {
            Token t = peek();
            if (!t.type.equals(type)) throw new SahlError("كنت مستني " + what + " بس لقيت «" + t.value + "»", t.line);
            return advance();
        }
        List<Node> parse() {
            List<Node> out = new ArrayList<>();
            while (!peek().type.equals("EOF")) out.add(statement());
            return out;
        }
        List<Node> block() {
            expect("{", "{");
            List<Node> out = new ArrayList<>();
            while (!peek().type.equals("}") && !peek().type.equals("EOF")) out.add(statement());
            expect("}", "}");
            return out;
        }
        Node statement() {
            Token t = peek();
            switch (t.type) {
                case "LET": {
                    advance();
                    Node nd = new Node("let", t.line);
                    nd.s = expect("IDENT", "اسم متغير").value;
                    if (match("=")) nd.a = expression();
                    return nd;
                }
                case "PRINT": {
                    advance();
                    Node nd = new Node("print", t.line);
                    nd.list = new ArrayList<>();
                    nd.list.add(expression());
                    while (match(",")) nd.list.add(expression());
                    return nd;
                }
                case "IF": {
                    advance();
                    Node nd = new Node("if", t.line);
                    nd.a = expression(); nd.b = block();
                    if (match("ELSE")) {
                        if (peek().type.equals("IF")) {
                            List<Node> one = new ArrayList<>(); one.add(statement()); nd.c = one;
                        } else nd.c = block();
                    }
                    return nd;
                }
                case "WHILE": {
                    advance();
                    Node nd = new Node("while", t.line);
                    nd.a = expression(); nd.b = block();
                    return nd;
                }
                case "FOR": {
                    advance();
                    String name = expect("IDENT", "اسم متغير الحلقة").value;
                    if (match("FROM")) {
                        Node nd = new Node("for_range", t.line);
                        nd.s = name; nd.a = expression();
                        expect("TO", "الى");
                        nd.b = expression();
                        if (match("STEP")) nd.c = expression();
                        nd.d = block();
                        return nd;
                    }
                    expect("IN", "في");
                    Node nd = new Node("for_in", t.line);
                    nd.s = name; nd.a = expression(); nd.b = block();
                    return nd;
                }
                case "FUN": {
                    advance();
                    Node nd = new Node("fun", t.line);
                    nd.s = expect("IDENT", "اسم الدالة").value;
                    expect("(", "(");
                    List<String> params = new ArrayList<>();
                    if (!peek().type.equals(")")) {
                        params.add(expect("IDENT", "اسم معامل").value);
                        while (match(",")) params.add(expect("IDENT", "اسم معامل").value);
                    }
                    expect(")", ")");
                    nd.a = params; nd.b = block();
                    return nd;
                }
                case "RETURN": {
                    advance();
                    Node nd = new Node("return", t.line);
                    if (!peek().type.equals("}") && !peek().type.equals("EOF")) nd.a = expression();
                    return nd;
                }
                case "BREAK": advance(); return new Node("break", t.line);
                case "CONTINUE": advance(); return new Node("continue", t.line);
                case "APP": {
                    advance();
                    Node nd = new Node("app", t.line);
                    nd.a = expression(); nd.b = block();
                    return nd;
                }
                case "HEADING": case "SUBTITLE": case "LOTTIE": case "PERMISSION": case "SPACER": {
                    advance();
                    Node nd = new Node(t.type.toLowerCase(), t.line);
                    nd.a = expression();
                    return nd;
                }
                case "CARD": case "ROW": case "COLUMN": {
                    advance();
                    Node nd = new Node(t.type.toLowerCase(), t.line);
                    nd.a = block();
                    return nd;
                }
                case "BUTTON": {
                    advance();
                    Node nd = new Node("button", t.line);
                    nd.a = expression();
                    if (match("ICON")) nd.b = expression();
                    nd.c = peek().type.equals("{") ? block() : new ArrayList<Node>();
                    return nd;
                }
                default: {
                    Node expr = expression();
                    String op = peek().type;
                    if (op.equals("=") || op.equals("+=") || op.equals("-=")
                            || op.equals("*=") || op.equals("/=")) {
                        advance();
                        Node nd = new Node("assign", t.line);
                        nd.a = expr; nd.s = op; nd.b = expression();
                        return nd;
                    }
                    Node nd = new Node("expr", t.line);
                    nd.a = expr;
                    return nd;
                }
            }
        }
        Node bin(String op, Node l, Node r, int line) {
            Node nd = new Node("bin", line); nd.s = op; nd.a = l; nd.b = r; return nd;
        }
        Node expression() { return orExpr(); }
        Node orExpr() {
            Node l = andExpr();
            while (peek().type.equals("OR") || peek().type.equals("||")) {
                Token op = advance(); l = bin("or", l, andExpr(), op.line);
            }
            return l;
        }
        Node andExpr() {
            Node l = equality();
            while (peek().type.equals("AND") || peek().type.equals("&&")) {
                Token op = advance(); l = bin("and", l, equality(), op.line);
            }
            return l;
        }
        Node equality() {
            Node l = comparison();
            while (peek().type.equals("==") || peek().type.equals("!=")) {
                Token op = advance(); l = bin(op.type, l, comparison(), op.line);
            }
            return l;
        }
        Node comparison() {
            Node l = additive();
            while (peek().type.equals("<") || peek().type.equals(">")
                    || peek().type.equals("<=") || peek().type.equals(">=")) {
                Token op = advance(); l = bin(op.type, l, additive(), op.line);
            }
            return l;
        }
        Node additive() {
            Node l = multiplicative();
            while (peek().type.equals("+") || peek().type.equals("-")) {
                Token op = advance(); l = bin(op.type, l, multiplicative(), op.line);
            }
            return l;
        }
        Node multiplicative() {
            Node l = unary();
            while (peek().type.equals("*") || peek().type.equals("/")
                    || peek().type.equals("//") || peek().type.equals("%")) {
                Token op = advance(); l = bin(op.type, l, unary(), op.line);
            }
            return l;
        }
        Node unary() {
            Token t = peek();
            if (t.type.equals("-") || t.type.equals("NOT") || t.type.equals("!")) {
                advance();
                Node nd = new Node("unary", t.line); nd.s = t.type; nd.a = unary();
                return nd;
            }
            return postfix();
        }
        Node postfix() {
            Node expr = primary();
            while (true) {
                if (peek().type.equals("(")) {
                    Token t = advance();
                    Node nd = new Node("call", t.line);
                    nd.a = expr; nd.list = new ArrayList<>();
                    if (!peek().type.equals(")")) {
                        nd.list.add(expression());
                        while (match(",")) nd.list.add(expression());
                    }
                    expect(")", ")");
                    expr = nd;
                } else if (peek().type.equals("[")) {
                    Token t = advance();
                    Node nd = new Node("index", t.line);
                    nd.a = expr; nd.b = expression();
                    expect("]", "]");
                    expr = nd;
                } else if (peek().type.equals(".")) {
                    Token t = advance();
                    Node key = new Node("str", t.line);
                    key.s = advance().value;
                    Node nd = new Node("index", t.line);
                    nd.a = expr; nd.b = key;
                    expr = nd;
                } else return expr;
            }
        }
        Node primary() {
            Token t = advance();
            switch (t.type) {
                case "NUMBER": {
                    Node nd = new Node("num", t.line);
                    nd.a = t.value.contains(".")
                            ? (Object) Double.parseDouble(t.value)
                            : (Object) Long.parseLong(t.value);
                    return nd;
                }
                case "STRING": { Node nd = new Node("str", t.line); nd.s = t.value; return nd; }
                case "TRUE": { Node nd = new Node("bool", t.line); nd.a = Boolean.TRUE; return nd; }
                case "FALSE": { Node nd = new Node("bool", t.line); nd.a = Boolean.FALSE; return nd; }
                case "NULL": return new Node("null", t.line);
                case "IDENT": { Node nd = new Node("var", t.line); nd.s = t.value; return nd; }
                case "(": { Node e = expression(); expect(")", ")"); return e; }
                case "[": {
                    Node nd = new Node("list", t.line); nd.list = new ArrayList<>();
                    if (!peek().type.equals("]")) {
                        nd.list.add(expression());
                        while (match(",")) {
                            if (peek().type.equals("]")) break;
                            nd.list.add(expression());
                        }
                    }
                    expect("]", "]");
                    return nd;
                }
                case "{": {
                    Node nd = new Node("dict", t.line); nd.list = new ArrayList<>();
                    if (!peek().type.equals("}")) {
                        while (true) {
                            Node pair = new Node("pair", t.line);
                            pair.a = expression();
                            expect(":", ":");
                            pair.b = expression();
                            nd.list.add(pair);
                            if (!match(",")) break;
                        }
                    }
                    expect("}", "}");
                    return nd;
                }
                default:
                    throw new SahlError("تعبير مش مفهوم عند «" + t.value + "»", t.line);
            }
        }
    }

    // ---------------- Interpreter ----------------
    static class Env {
        final Map<String, Object> vars = new HashMap<>();
        final Env parent;
        Env(Env p) { parent = p; }
        Object get(String name, int line) {
            if (vars.containsKey(name)) return vars.get(name);
            if (parent != null) return parent.get(name, line);
            throw new SahlError("المتغير «" + name + "» مش معرف", line);
        }
        void assign(String name, Object v, int line) {
            if (vars.containsKey(name)) vars.put(name, v);
            else if (parent != null) parent.assign(name, v, line);
            else throw new SahlError("المتغير «" + name + "» مش معرف، عرفه بـ «متغير» الأول", line);
        }
    }

    static class Fn {
        final String name; final List<String> params; final List<Node> body; final Env closure;
        Fn(String n, List<String> p, List<Node> b, Env c) { name = n; params = p; body = b; closure = c; }
    }

    private final Host host;
    private final Env globals = new Env(null);

    public SahlInterpreter(Host host) { this.host = host; }

    public void run(String source) {
        List<Node> ast = new Parser(tokenize(source)).parse();
        execBlock(ast, globals, host.rootContainer());
    }

    @SuppressWarnings("unchecked")
    private void execBlock(List<Node> stmts, Env env, Object container) {
        for (Node s : stmts) exec(s, env, container);
    }

    @SuppressWarnings("unchecked")
    private void exec(Node nd, Env env, Object container) {
        switch (nd.kind) {
            case "let":
                env.vars.put(nd.s, nd.a != null ? eval((Node) nd.a, env, container) : null);
                break;
            case "print": {
                StringBuilder sb = new StringBuilder();
                for (int i = 0; i < nd.list.size(); i++) {
                    if (i > 0) sb.append(" ");
                    sb.append(SahlRT.text(eval(nd.list.get(i), env, container)));
                }
                host.print(sb.toString());
                break;
            }
            case "if":
                if (SahlRT.truthy(eval((Node) nd.a, env, container)))
                    execBlock((List<Node>) nd.b, new Env(env), container);
                else if (nd.c != null)
                    execBlock((List<Node>) nd.c, new Env(env), container);
                break;
            case "while":
                while (SahlRT.truthy(eval((Node) nd.a, env, container))) {
                    try { execBlock((List<Node>) nd.b, new Env(env), container); }
                    catch (ContinueSignal e) { continue; }
                    catch (BreakSignal e) { break; }
                }
                break;
            case "for_range": {
                double start = SahlRT.num(eval((Node) nd.a, env, container));
                double end = SahlRT.num(eval((Node) nd.b, env, container));
                double step = nd.c != null ? SahlRT.num(eval((Node) nd.c, env, container))
                        : (end >= start ? 1 : -1);
                if (step == 0) throw new SahlError("خطوة الحلقة ماينفعش تكون صفر", nd.line);
                for (double i = start; step > 0 ? i <= end : i >= end; i += step) {
                    Env scope = new Env(env);
                    scope.vars.put(nd.s, i == Math.floor(i) ? (Object) (long) i : (Object) i);
                    try { execBlock((List<Node>) nd.d, scope, container); }
                    catch (ContinueSignal e) { continue; }
                    catch (BreakSignal e) { break; }
                }
                break;
            }
            case "for_in": {
                Object it = eval((Node) nd.a, env, container);
                List<Object> items = new ArrayList<>();
                if (it instanceof List) items.addAll((List<Object>) it);
                else if (it instanceof String)
                    for (char ch : ((String) it).toCharArray()) items.add(String.valueOf(ch));
                else if (it instanceof Map) items.addAll(((Map<Object, Object>) it).keySet());
                else throw new SahlError("«كرر في» بتشتغل على قائمة أو نص أو قاموس", nd.line);
                for (Object item : items) {
                    Env scope = new Env(env);
                    scope.vars.put(nd.s, item);
                    try { execBlock((List<Node>) nd.b, scope, container); }
                    catch (ContinueSignal e) { continue; }
                    catch (BreakSignal e) { break; }
                }
                break;
            }
            case "fun":
                env.vars.put(nd.s, new Fn(nd.s, (List<String>) nd.a, (List<Node>) nd.b, env));
                break;
            case "return":
                throw new ReturnSignal(nd.a != null ? eval((Node) nd.a, env, container) : null);
            case "break": throw new BreakSignal();
            case "continue": throw new ContinueSignal();
            case "assign": {
                Node target = (Node) nd.a;
                Object val = eval((Node) nd.b, env, container);
                if (!nd.s.equals("=")) {
                    Object cur = eval(target, env, container);
                    val = nd.s.equals("+=") ? SahlRT.add(cur, val)
                        : nd.s.equals("-=") ? SahlRT.sub(cur, val)
                        : nd.s.equals("*=") ? SahlRT.mul(cur, val)
                        : SahlRT.div(cur, val);
                }
                if (target.kind.equals("var")) env.assign(target.s, val, nd.line);
                else SahlRT.set(eval((Node) target.a, env, container),
                        eval((Node) target.b, env, container), val);
                break;
            }
            case "expr":
                eval((Node) nd.a, env, container);
                break;
            case "app":
                execBlock((List<Node>) nd.b, env, container);
                break;
            case "card":
                execBlock((List<Node>) nd.a, new Env(env), host.beginCard(container));
                break;
            case "row":
                execBlock((List<Node>) nd.a, new Env(env), host.beginRow(container));
                break;
            case "column":
                execBlock((List<Node>) nd.a, new Env(env), host.beginColumn(container));
                break;
            case "heading":
                host.heading(container, SahlRT.text(eval((Node) nd.a, env, container)));
                break;
            case "subtitle":
                host.subtitle(container, SahlRT.text(eval((Node) nd.a, env, container)));
                break;
            case "spacer":
                host.spacer(container, SahlRT.num(eval((Node) nd.a, env, container)));
                break;
            case "lottie":
                host.lottie(container, SahlRT.text(eval((Node) nd.a, env, container)));
                break;
            case "permission":
                break;
            case "button": {
                String label = SahlRT.text(eval((Node) nd.a, env, container));
                String icon = nd.b != null ? SahlRT.text(eval((Node) nd.b, env, container)) : null;
                final List<Node> body = (List<Node>) nd.c;
                final Env captured = env;
                final Object cont = container;
                host.button(container, label, icon, () -> {
                    try { execBlock(body, new Env(captured), cont); }
                    catch (ReturnSignal ignored) {}
                });
                break;
            }
            default:
                throw new SahlError("جملة مش معروفة: " + nd.kind, nd.line);
        }
    }

    @SuppressWarnings("unchecked")
    private Object eval(Node nd, Env env, Object container) {
        switch (nd.kind) {
            case "num": case "bool": return nd.a;
            case "str": return nd.s;
            case "null": return null;
            case "var": return env.get(nd.s, nd.line);
            case "list": {
                List<Object> out = new ArrayList<>();
                for (Node x : nd.list) out.add(eval(x, env, container));
                return out;
            }
            case "dict": {
                Map<Object, Object> out = new java.util.LinkedHashMap<>();
                for (Node p : nd.list)
                    out.put(eval((Node) p.a, env, container), eval((Node) p.b, env, container));
                return out;
            }
            case "index":
                return SahlRT.get(eval((Node) nd.a, env, container),
                        eval((Node) nd.b, env, container));
            case "unary": {
                Object v = eval((Node) nd.a, env, container);
                return nd.s.equals("-") ? SahlRT.neg(v) : !SahlRT.truthy(v);
            }
            case "bin": {
                if (nd.s.equals("and")) {
                    Object l = eval((Node) nd.a, env, container);
                    return SahlRT.truthy(l) ? eval((Node) nd.b, env, container) : l;
                }
                if (nd.s.equals("or")) {
                    Object l = eval((Node) nd.a, env, container);
                    return SahlRT.truthy(l) ? l : eval((Node) nd.b, env, container);
                }
                Object l = eval((Node) nd.a, env, container);
                Object r = eval((Node) nd.b, env, container);
                switch (nd.s) {
                    case "+": return SahlRT.add(l, r);
                    case "-": return SahlRT.sub(l, r);
                    case "*": return SahlRT.mul(l, r);
                    case "/": return SahlRT.div(l, r);
                    case "//": return SahlRT.idiv(l, r);
                    case "%": return SahlRT.mod(l, r);
                    case "==": return SahlRT.eq(l, r);
                    case "!=": return !SahlRT.eq(l, r);
                    case "<": return SahlRT.cmp(l, r) < 0;
                    case ">": return SahlRT.cmp(l, r) > 0;
                    case "<=": return SahlRT.cmp(l, r) <= 0;
                    case ">=": return SahlRT.cmp(l, r) >= 0;
                }
                throw new SahlError("عملية مش معروفة: " + nd.s, nd.line);
            }
            case "call": {
                Node callee = (Node) nd.a;
                List<Object> args = new ArrayList<>();
                for (Node a : nd.list) args.add(eval(a, env, container));
                if (callee.kind.equals("var")) {
                    Object builtin = callBuiltin(callee.s, args, container, nd.line);
                    if (builtin != Host.UNKNOWN) return builtin;
                }
                Object fn = eval(callee, env, container);
                if (fn instanceof Fn) {
                    Fn f = (Fn) fn;
                    if (args.size() != f.params.size())
                        throw new SahlError("الدالة «" + f.name + "» بتاخد "
                                + f.params.size() + " قيمة، جالها " + args.size(), nd.line);
                    Env scope = new Env(f.closure);
                    for (int i = 0; i < args.size(); i++) scope.vars.put(f.params.get(i), args.get(i));
                    try { execBlock(f.body, scope, container); }
                    catch (ReturnSignal r) { return r.value; }
                    return null;
                }
                throw new SahlError("ده مش دالة عشان تتنادى", nd.line);
            }
            default:
                throw new SahlError("تعبير مش معروف: " + nd.kind, nd.line);
        }
    }

    private Object callBuiltin(String name, List<Object> args, Object container, int line) {
        switch (name) {
            case "طول": case "len": return SahlRT.len(args.get(0));
            case "ضيف": case "append": return SahlRT.append(args.get(0), args.get(1));
            case "نص": case "str": return SahlRT.text(args.get(0));
            case "رقم": case "num": return SahlRT.num(args.get(0));
            case "نوع": case "type": return SahlRT.typeOf(args.get(0));
            case "مدى": case "range": return SahlRT.range(args.toArray());
            case "نص_عرض": return host.textView(container, args.isEmpty() ? "" : SahlRT.text(args.get(0)));
            case "حدث": return host.setText(args.get(0), SahlRT.text(args.get(1)));
            case "حقل_ادخال": return host.input(container, args.isEmpty() ? "" : SahlRT.text(args.get(0)));
            case "قيمة_الحقل": return host.inputValue(args.get(0));
            default: return host.builtin(name, args);
        }
    }
}
