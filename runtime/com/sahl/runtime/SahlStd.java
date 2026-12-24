package com.sahl.runtime;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Calendar;
import java.util.Date;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.regex.PatternSyntaxException;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * SahlStd — مكتبة سهل القياسية 1.0 على أندرويد (نفس دوال المفسر):
 * جيسون (JSON) / تعبيرات (regex) / تشفير (hash/HMAC/base64/uuid) /
 * وقت أغنى / شبكة (HTTP). القيم بنفس تمثيل SahlRT: Long/Double/String/
 * Boolean/List/Map(LinkedHashMap)/null. الأخطاء RuntimeException عربي.
 * ملحوظة صريحة: طلب_ويب متزامن زي المفسر — بيشتغل في خيط عامل وبينتظره،
 * فممكن يجمد الواجهة لحد ما يرد (سقف 15 ثانية)؛ للواجهة السلسة
 * استخدم اجلب_رابط غير المتزامن.
 */
public final class SahlStd {
    private SahlStd() {}

    // ---------- مساعدات تحقق (نفس رسائل المفسر) ----------
    private static void need(Object[] a, int lo, int hi, String name) {
        if (a.length < lo || a.length > hi) {
            String want = lo == hi ? String.valueOf(lo)
                    : "من " + lo + " لـ " + hi;
            throw new RuntimeException("الدالة «" + name + "» بتاخد " + want
                    + " قيمة، جالها " + a.length);
        }
    }

    private static String textArg(Object[] a, int i, String name) {
        if (!(a[i] instanceof String)) {
            throw new RuntimeException("الدالة «" + name
                    + "» مستنية نص في القيمة رقم " + (i + 1));
        }
        return (String) a[i];
    }

    private static double numArg(Object[] a, int i, String name) {
        if (!(a[i] instanceof Number)) {
            throw new RuntimeException("الدالة «" + name
                    + "» مستنية رقم في القيمة رقم " + (i + 1));
        }
        return ((Number) a[i]).doubleValue();
    }

    private static Object norm(double d) {
        if (d == Math.floor(d) && Math.abs(d) < 9e15) return (long) d;
        return d;
    }

    // ================= جيسون (JSON) =================
    // محلل/مسلسل يدوي: بيحافظ على ترتيب المفاتيح والعربي من غير هروب،
    // زي json في المفسر (ensure_ascii=False).

    /** حلل_جيسون(نص): نص JSON -> قيمة سهل. */
    public static Object jsonParse(Object... a) {
        need(a, 1, 1, "حلل_جيسون");
        String s = textArg(a, 0, "حلل_جيسون");
        JsonParser p = new JsonParser(s);
        try {
            Object v = p.value(0);
            p.ws();
            if (!p.atEnd()) throw new IllegalArgumentException(
                    "زيادة بعد نهاية الجيسون عند " + p.pos);
            return v;
        } catch (IllegalArgumentException e) {
            throw new RuntimeException("نص جيسون غلط: " + e.getMessage());
        }
    }

    private static final class JsonParser {
        final String s;
        int pos;
        JsonParser(String s) { this.s = s; }
        boolean atEnd() { return pos >= s.length(); }
        void ws() {
            while (pos < s.length() && " \t\n\r".indexOf(s.charAt(pos)) >= 0)
                pos++;
        }
        char peek() {
            if (atEnd()) throw new IllegalArgumentException("نهاية مفاجئة");
            return s.charAt(pos);
        }
        Object value(int depth) {
            // موجة CY: سقف عمق 512 زي المفسر — من غيره جيسون
            // متداخل 5000 كان StackOverflow بيوقع التطبيق
            if (depth > 512) throw new IllegalArgumentException(
                    "التداخل عميق قوي (أكتر من 512 مستوى)");
            ws();
            char c = peek();
            if (c == '{') return object(depth);
            if (c == '[') return array(depth);
            if (c == '"') return string();
            if (c == 't') { literal("true"); return Boolean.TRUE; }
            if (c == 'f') { literal("false"); return Boolean.FALSE; }
            if (c == 'n') { literal("null"); return null; }
            return number();
        }
        void literal(String word) {
            if (!s.startsWith(word, pos))
                throw new IllegalArgumentException("قيمة غلط عند " + pos);
            pos += word.length();
        }
        Map<String, Object> object(int depth) {
            Map<String, Object> out = new LinkedHashMap<>();
            pos++; ws();
            if (!atEnd() && s.charAt(pos) == '}') { pos++; return out; }
            while (true) {
                ws();
                if (peek() != '"')
                    throw new IllegalArgumentException("مفتاح مش نص عند " + pos);
                String key = string();
                ws();
                if (peek() != ':')
                    throw new IllegalArgumentException("مستني «:» عند " + pos);
                pos++;
                out.put(key, value(depth + 1));
                ws();
                char c = peek();
                if (c == ',') { pos++; continue; }
                if (c == '}') { pos++; return out; }
                throw new IllegalArgumentException("مستني «,» أو «}» عند " + pos);
            }
        }
        List<Object> array(int depth) {
            List<Object> out = new ArrayList<>();
            pos++; ws();
            if (!atEnd() && s.charAt(pos) == ']') { pos++; return out; }
            while (true) {
                out.add(value(depth + 1));
                ws();
                char c = peek();
                if (c == ',') { pos++; continue; }
                if (c == ']') { pos++; return out; }
                throw new IllegalArgumentException("مستني «,» أو «]» عند " + pos);
            }
        }
        String string() {
            StringBuilder sb = new StringBuilder();
            pos++; // opening quote
            while (true) {
                if (atEnd())
                    throw new IllegalArgumentException("نص مش مقفول");
                char c = s.charAt(pos++);
                if (c == '"') return sb.toString();
                if (c == '\\') {
                    if (atEnd())
                        throw new IllegalArgumentException("هروب ناقص");
                    char e = s.charAt(pos++);
                    switch (e) {
                        case '"': sb.append('"'); break;
                        case '\\': sb.append('\\'); break;
                        case '/': sb.append('/'); break;
                        case 'b': sb.append('\b'); break;
                        case 'f': sb.append('\f'); break;
                        case 'n': sb.append('\n'); break;
                        case 'r': sb.append('\r'); break;
                        case 't': sb.append('\t'); break;
                        case 'u': {
                            int cp = hex4();
                            if (Character.isHighSurrogate((char) cp)
                                    && pos + 1 < s.length()
                                    && s.charAt(pos) == '\\'
                                    && s.charAt(pos + 1) == 'u') {
                                pos += 2;
                                int lo = hex4();
                                if (Character.isLowSurrogate((char) lo)) {
                                    sb.appendCodePoint(Character.toCodePoint(
                                            (char) cp, (char) lo));
                                } else {
                                    sb.append((char) cp).append((char) lo);
                                }
                            } else {
                                sb.append((char) cp);
                            }
                            break;
                        }
                        default:
                            throw new IllegalArgumentException(
                                    "هروب غلط \\" + e);
                    }
                } else if (c < 0x20) {
                    throw new IllegalArgumentException(
                            "حرف تحكم جوه نص عند " + (pos - 1));
                } else {
                    sb.append(c);
                }
            }
        }
        int hex4() {
            if (pos + 4 > s.length())
                throw new IllegalArgumentException("هروب \\u ناقص");
            try {
                int v = Integer.parseInt(s.substring(pos, pos + 4), 16);
                pos += 4;
                return v;
            } catch (NumberFormatException e) {
                throw new IllegalArgumentException("هروب \\u غلط عند " + pos);
            }
        }
        Object number() {
            // موجة CY: نحو جيسون صارم زي المفسر — القديم كان
            // بيقبل 0123 و1. و.5 (المفسر بيرفضهم) وبيحول عدد
            // 5000 رقم لـInfinity بصمت
            int start = pos;
            if (!atEnd() && s.charAt(pos) == '-') pos++;
            int intStart = pos;
            if (!atEnd() && s.charAt(pos) == '0') {
                pos++;
            } else {
                while (!atEnd() && Character.isDigit(s.charAt(pos))) pos++;
            }
            if (pos == intStart) throw new IllegalArgumentException(
                    "رقم غلط عند " + start);
            boolean real = false;
            if (!atEnd() && s.charAt(pos) == '.') {
                real = true; pos++;
                int fracStart = pos;
                while (!atEnd() && Character.isDigit(s.charAt(pos))) pos++;
                if (pos == fracStart) throw new IllegalArgumentException(
                        "رقم غلط عند " + start);
            }
            if (!atEnd() && (s.charAt(pos) == 'e' || s.charAt(pos) == 'E')) {
                real = true; pos++;
                if (!atEnd() && (s.charAt(pos) == '+'
                        || s.charAt(pos) == '-')) pos++;
                int expStart = pos;
                while (!atEnd() && Character.isDigit(s.charAt(pos))) pos++;
                if (pos == expStart) throw new IllegalArgumentException(
                        "رقم غلط عند " + start);
            }
            String tok = s.substring(start, pos);
            if (!real && tok.replace("-", "").length() > 308)
                throw new IllegalArgumentException(
                        "رقم صحيح في الجيسون كبير قوي (أكتر من 308 رقم)");
            try {
                if (real) return Double.parseDouble(tok);
                return Long.parseLong(tok);
            } catch (NumberFormatException e) {
                try { return Double.parseDouble(tok); }
                catch (NumberFormatException e2) {
                    throw new IllegalArgumentException(
                            "رقم غلط عند " + start);
                }
            }
        }
    }

    /** الى_جيسون(قيمة، جميل؟): قيمة سهل -> نص JSON. */
    public static Object jsonStringify(Object... a) {
        need(a, 1, 2, "الى_جيسون");
        boolean pretty = a.length > 1 && SahlRT.truthy(a[1]);
        StringBuilder sb = new StringBuilder();
        writeJson(sb, a[0], pretty, 0);
        return sb.toString();
    }

    private static void writeJson(StringBuilder sb, Object v, boolean pretty,
                                  int depth) {
        // موجة CY: عمق/مرجع ذاتي — StackOverflow قبل كده، والمفسر
        // بيرفض بعربي عند 512
        if (depth > 512) throw new RuntimeException(
                "الدالة «الى_جيسون» التداخل عميق قوي (أكتر من 512 مستوى)");
        if (v == null) { sb.append("null"); return; }
        if (v instanceof Boolean) { sb.append(v); return; }
        if (v instanceof Number) {
            double d = ((Number) v).doubleValue();
            if (Double.isNaN(d) || Double.isInfinite(d))
                throw new RuntimeException(
                        "الدالة «الى_جيسون» مش قادرة تحول الرقم ده لجيسون");
            if (v instanceof Double || v instanceof Float) {
                if (d == Math.floor(d) && Math.abs(d) < 9e15)
                    sb.append((long) d).append(".0");
                else sb.append(d);
            } else {
                sb.append(((Number) v).longValue());
            }
            return;
        }
        if (v instanceof String) { writeJsonString(sb, (String) v); return; }
        if (v instanceof java.util.Set) {
            // الطقم في جيسون قائمة بترتيب أول ظهور (زي المفسر)
            writeJson(sb, new java.util.ArrayList<>((java.util.Set<?>) v),
                    pretty, depth);
            return;
        }
        if (v instanceof List) {
            List<?> list = (List<?>) v;
            if (list.isEmpty()) { sb.append("[]"); return; }
            sb.append('[');
            for (int i = 0; i < list.size(); i++) {
                if (i > 0) sb.append(", ");
                if (pretty) {
                    if (i > 0) sb.setLength(sb.length() - 1); // ", " -> ","
                    sb.append('\n');
                    indent(sb, depth + 1);
                }
                writeJson(sb, list.get(i), pretty, depth + 1);
            }
            if (pretty) { sb.append('\n'); indent(sb, depth); }
            sb.append(']');
            return;
        }
        if (isResultValue(v)) {
            Map<?, ?> r = (Map<?, ?>) v;
            boolean ok = Boolean.TRUE.equals(r.get("ناجح"));
            Map<String, Object> clean = new LinkedHashMap<>();
            clean.put("ناجح", ok);
            clean.put(ok ? "القيمة" : "الخطأ",
                    r.get(ok ? "القيمة" : "الخطأ"));
            writeJson(sb, clean, pretty, depth);
            return;
        }
        if (v instanceof Map) {
            Map<?, ?> map = (Map<?, ?>) v;
            if (map.isEmpty()) { sb.append("{}"); return; }
            sb.append('{');
            boolean first = true;
            for (Map.Entry<?, ?> e : map.entrySet()) {
                if (e.getKey() instanceof String
                        && ((String) e.getKey()).startsWith("__")) continue;
                if (!first) sb.append(", ");
                first = false;
                if (pretty) {
                    if (sb.charAt(sb.length() - 1) == ' ')
                        sb.setLength(sb.length() - 1);
                    sb.append('\n');
                    indent(sb, depth + 1);
                }
                writeJsonString(sb, SahlRT.text(e.getKey()));
                sb.append(": ");
                writeJson(sb, e.getValue(), pretty, depth + 1);
            }
            if (pretty) { sb.append('\n'); indent(sb, depth); }
            sb.append('}');
            return;
        }
        throw new RuntimeException("الدالة «الى_جيسون» مش قادرة تحول القيمة دي"
                + " لجيسون (" + v.getClass().getSimpleName() + ")");
    }

    private static void indent(StringBuilder sb, int depth) {
        for (int i = 0; i < depth * 2; i++) sb.append(' ');
    }

    private static void writeJsonString(StringBuilder sb, String s) {
        sb.append('"');
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '"': sb.append("\\\""); break;
                case '\\': sb.append("\\\\"); break;
                case '\n': sb.append("\\n"); break;
                case '\r': sb.append("\\r"); break;
                case '\t': sb.append("\\t"); break;
                case '\b': sb.append("\\b"); break;
                case '\f': sb.append("\\f"); break;
                default:
                    if (c < 0x20) sb.append(String.format("\\u%04x", (int) c));
                    else sb.append(c);
            }
        }
        sb.append('"');
    }

    /** هل_جيسون(نص): صح لو النص JSON سليم. */
    public static Object jsonIs(Object... a) {
        need(a, 1, 1, "هل_جيسون");
        if (!(a[0] instanceof String)) return false;
        try { jsonParse(a[0]); return true; }
        catch (RuntimeException e) { return false; }
    }

    /** قيمة_جيسون(قيمة، "أ.ب.0"، افتراضي؟): قيمة بمسار نقطي. */
    public static Object jsonGet(Object... a) {
        need(a, 2, 3, "قيمة_جيسون");
        String path = textArg(a, 1, "قيمة_جيسون");
        Object cur = a[0];
        Object fallback = a.length > 2 ? a[2] : null;
        for (String part : path.split("\\.", -1)) {
            if (part.isEmpty()) continue;
            if (cur instanceof Map && ((Map<?, ?>) cur).containsKey(part)) {
                cur = ((Map<?, ?>) cur).get(part);
            } else if (cur instanceof List && part.matches("-?\\d+")) {
                List<?> list = (List<?>) cur;
                int idx = Integer.parseInt(part);
                if (idx < -list.size() || idx >= list.size()) return fallback;
                cur = list.get(idx < 0 ? list.size() + idx : idx);
            } else {
                return fallback;
            }
        }
        return cur;
    }

    // ================= تعبيرات نمطية (regex) =================

    // موجة BP (أمان): نفس حارس ReDoS في المفسر
    // (stdlib_registry._catastrophic_pattern) — مجموعة مكررة
    // جواها مكرر (a+)+ بتعمل تراجع أسي بيجمد الـAPK، ومفيش
    // مهلة في java.util.regex فالنمط بيترفض قبل التشغيل.
    private static int[] quantifierAt(String p, int i) {
        // {أقصى تكرار (999 = بلا حد), طول} أو {0,0}
        if (i >= p.length()) return new int[]{0, 0};
        char c = p.charAt(i);
        if (c == '*' || c == '+') {
            int adv = i + 1 < p.length()
                    && (p.charAt(i + 1) == '?' || p.charAt(i + 1) == '+')
                    ? 2 : 1;
            return new int[]{999, adv};
        }
        if (c == '?') {
            int adv = i + 1 < p.length()
                    && (p.charAt(i + 1) == '?' || p.charAt(i + 1) == '+')
                    ? 2 : 1;
            return new int[]{1, adv};
        }
        if (c == '{') {
            int end = p.indexOf('}', i + 1);
            if (end > i + 1 && end < i + 12) {
                String body = p.substring(i + 1, end);
                String[] parts = body.split(",", -1);
                boolean ok = parts.length <= 2
                        && parts[0].trim().matches("\\d+");
                for (String part : parts) {
                    String t = part.trim();
                    if (!t.isEmpty() && !t.matches("\\d+")) ok = false;
                }
                if (ok) {
                    int reps;
                    if (parts.length == 1) reps = Integer.parseInt(parts[0].trim());
                    else if (parts[1].trim().isEmpty()) reps = 999;
                    else reps = Integer.parseInt(parts[1].trim());
                    int adv = end - i + 1;
                    if (end + 1 < p.length()
                            && (p.charAt(end + 1) == '?'
                            || p.charAt(end + 1) == '+')) adv++;
                    return new int[]{reps, adv};
                }
            }
        }
        return new int[]{0, 0};
    }

    // موجة CY: بدائل متداخلة جوه مجموعة مكررة — (a|a)+ و(a|aa)+
    // و([a]|a)+ كانت بتعدي حارس BP وبتجمد. نفس منطق المفسر
    // (stdlib_registry._ambiguous_alternation) حرفياً.
    private static java.util.List<String> branchAtoms(String branch) {
        java.util.List<String> atoms = new ArrayList<>();
        int i = 0, n = branch.length();
        while (i < n) {
            char c = branch.charAt(i);
            if (c == '^' || c == '$') { i++; continue; }
            if (c == '\\' && i + 1 < n) {
                char e = branch.charAt(i + 1);
                i += 2;
                if ("bBAzZ".indexOf(e) >= 0) continue;
                atoms.add("wdsWDS".indexOf(e) >= 0
                        || Character.isDigit(e)
                        ? "\\" + e : String.valueOf(e));
            } else if (c == '[') {
                int j = i + 1;
                if (j < n && branch.charAt(j) == '^') j++;
                if (j < n && branch.charAt(j) == ']') j++;
                while (j < n && branch.charAt(j) != ']') {
                    if (branch.charAt(j) == '\\') j++;
                    j++;
                }
                String body = branch.substring(i + 1, Math.min(j, n));
                atoms.add(body.length() == 1 ? body : "[" + body + "]");
                i = j + 1;
            } else if (c == '(') {
                int depth = 1, j = i + 1;
                while (j < n && depth > 0) {
                    if (branch.charAt(j) == '\\') j++;
                    else if (branch.charAt(j) == '(') depth++;
                    else if (branch.charAt(j) == ')') depth--;
                    j++;
                }
                atoms.add(branch.substring(i, j));
                i = j;
            } else if (c == '|') {
                i++;
            } else {
                atoms.add(String.valueOf(c));
                i++;
            }
            int[] q = quantifierAt(branch, i);
            if (q[0] > 0 && !atoms.isEmpty()) {
                atoms.set(atoms.size() - 1, atoms.get(atoms.size() - 1)
                        + branch.substring(i, i + q[1]));
                i += q[1];
            }
        }
        return atoms;
    }

    private static boolean atomOverlap(String x, String y) {
        if (x.equals(y) || x.equals(".") || y.equals(".")) return true;
        String[][] pairs = {{x, y}, {y, x}};
        for (String[] pr : pairs) {
            String cls = pr[0], other = pr[1];
            if (cls.equals("\\w") && (other.length() == 1
                    && (Character.isLetterOrDigit(other.charAt(0))
                        || other.equals("_"))
                    || other.equals("\\d"))) return true;
            if (cls.equals("\\d") && other.length() == 1
                    && Character.isDigit(other.charAt(0))) return true;
            if (cls.equals("\\s") && (other.equals(" ")
                    || other.equals("\t") || other.equals("\n")))
                return true;
            if (cls.startsWith("[") && cls.endsWith("]")
                    && other.length() == 1) {
                String body = cls.substring(1, cls.length() - 1);
                boolean neg = body.startsWith("^");
                if (neg) body = body.substring(1);
                boolean inside = false;
                int k = 0;
                while (k < body.length()) {
                    if (k + 2 < body.length()
                            && body.charAt(k + 1) == '-') {
                        inside = inside || (body.charAt(k) <= other.charAt(0)
                                && other.charAt(0) <= body.charAt(k + 2));
                        k += 3;
                    } else {
                        inside = inside
                                || body.charAt(k) == other.charAt(0);
                        k++;
                    }
                }
                return inside != neg;
            }
        }
        return false;
    }

    private static boolean ambiguousAlternation(String text) {
        java.util.List<String> texts = new ArrayList<>();
        texts.add(text);
        java.util.ArrayDeque<Integer> stack = new java.util.ArrayDeque<>();
        int i = 0, n = text.length();
        while (i < n) {
            char c = text.charAt(i);
            if (c == '\\') { i += 2; continue; }
            if (c == '[') {
                i++;
                if (i < n && text.charAt(i) == '^') i++;
                if (i < n && text.charAt(i) == ']') i++;
                while (i < n && text.charAt(i) != ']') {
                    if (text.charAt(i) == '\\') i++;
                    i++;
                }
                i++;
                continue;
            }
            if (c == '(') stack.push(i);
            else if (c == ')' && !stack.isEmpty())
                texts.add(text.substring(stack.pop() + 1, i));
            i++;
        }
        for (String t : texts) {
            java.util.List<String> branches = new ArrayList<>();
            StringBuilder cur = new StringBuilder();
            int depth = 0;
            i = 0; n = t.length();
            while (i < n) {
                char c = t.charAt(i);
                if (c == '\\' && i + 1 < n) {
                    cur.append(t, i, i + 2); i += 2; continue;
                }
                if (c == '[') {
                    int j = i + 1;
                    if (j < n && t.charAt(j) == '^') j++;
                    if (j < n && t.charAt(j) == ']') j++;
                    while (j < n && t.charAt(j) != ']') {
                        if (t.charAt(j) == '\\') j++;
                        j++;
                    }
                    cur.append(t, i, Math.min(j + 1, n)); i = j + 1;
                    continue;
                }
                if (c == '(') depth++;
                else if (c == ')') depth--;
                if (c == '|' && depth == 0) {
                    branches.add(cur.toString());
                    cur.setLength(0);
                } else cur.append(c);
                i++;
            }
            branches.add(cur.toString());
            if (branches.size() < 2) continue;
            String b0 = branches.get(0);
            if (b0.startsWith("?")) {
                if (b0.startsWith("?P<") && b0.contains(">"))
                    branches.set(0, b0.substring(b0.indexOf('>') + 1));
                else if (b0.length() > 1 && b0.substring(0,
                        Math.min(6, b0.length())).contains(":"))
                    branches.set(0, b0.substring(b0.indexOf(':') + 1));
                else if (b0.length() > 1
                        && (b0.charAt(1) == '=' || b0.charAt(1) == '!'))
                    branches.set(0, b0.substring(2));
            }
            java.util.List<java.util.List<String>> atomized =
                    new ArrayList<>();
            for (String b : branches) atomized.add(branchAtoms(b));
            for (int x = 0; x < atomized.size(); x++) {
                for (int y = x + 1; y < atomized.size(); y++) {
                    java.util.List<String> a = atomized.get(x);
                    java.util.List<String> b = atomized.get(y);
                    if (a.isEmpty() || b.isEmpty()) continue;
                    java.util.List<String> sh = a.size() <= b.size()
                            ? a : b;
                    java.util.List<String> lo = a.size() <= b.size()
                            ? b : a;
                    if (a.size() == 1 && b.size() == 1
                            && atomOverlap(a.get(0), b.get(0)))
                        return true;
                    if (sh.size() < lo.size()
                            && (lo.subList(0, sh.size()).equals(sh)
                                || (sh.size() == 1 && atomOverlap(
                                    sh.get(0), lo.get(0)))))
                        return true;
                }
            }
        }
        return false;
    }

    private static boolean catastrophicPattern(String p) {
        java.util.ArrayDeque<int[]> stack = new java.util.ArrayDeque<>();
        stack.push(new int[]{0, 0});
        int i = 0, n = p.length();
        while (i < n) {
            char c = p.charAt(i);
            if (c == '\\') { i += 2; continue; }
            if (c == '[') {
                i++;
                if (i < n && p.charAt(i) == '^') i++;
                if (i < n && p.charAt(i) == ']') i++;
                while (i < n && p.charAt(i) != ']') {
                    if (p.charAt(i) == '\\') i++;
                    i++;
                }
                i++;
                continue;
            }
            if (c == '(') {
                stack.push(new int[]{0, i + 1});
                i++;
                if (p.startsWith("?", i)) {
                    if (p.startsWith("?#", i)) {
                        int end = p.indexOf(')', i);
                        i = end < 0 ? n : end;
                    } else if (p.startsWith("?P<", i)) {
                        int end = p.indexOf('>', i);
                        i = end < 0 ? n : end + 1;
                    } else if (p.startsWith("?<", i)
                            && i + 2 < n && (p.charAt(i + 2) == '='
                                || p.charAt(i + 2) == '!')) {
                        i += 3;
                    } else if (p.startsWith("?<", i)) {
                        int end = p.indexOf('>', i);
                        i = end < 0 ? n : end + 1;
                    } else {
                        // موجة CY: (?: (?= (?i: — القديم كان بياكل
                        // محتوى (?:a+)+ كأنه أعلام فبيعدي الحارس
                        i += 1;
                        while (i < n
                                && "aiLmsux-".indexOf(p.charAt(i)) >= 0)
                            i++;
                        if (i < n && ":=!>".indexOf(p.charAt(i)) >= 0)
                            i++;
                    }
                    stack.peek()[1] = i;
                }
                continue;
            }
            if (c == ')') {
                int[] frame = stack.size() > 1 ? stack.pop()
                        : new int[]{0, 0};
                int[] q = quantifierAt(p, i + 1);
                if (q[0] > 1 && (frame[0] > 0 || ambiguousAlternation(
                        p.substring(frame[1], i)))) return true;
                if (frame[0] > 0 || q[0] > 0) stack.peek()[0] = 1;
                i += 1 + q[1];
                continue;
            }
            int[] q = quantifierAt(p, i);
            if (q[0] > 0) {
                stack.peek()[0] = 1;
                i += q[1];
                continue;
            }
            i++;
        }
        return false;
    }

    private static Pattern compileArg(Object[] a, int i, String name) {
        String pattern = textArg(a, i, name);
        if (catastrophicPattern(pattern)) {
            throw new RuntimeException("النمط «" + pattern + "» فيه "
                    + "مجموعة مكررة جواها تكرار أو بدائل متداخلة "
                    + "(زي (a+)+ أو (a|aa)+) — ده بيجمد البرنامج "
                    + "على نصوص معينة (ReDoS) فمرفوض للأمان؛ "
                    + "بسط النمط لمكرر واحد");
        }
        try {
            return Pattern.compile(pattern);
        } catch (PatternSyntaxException e) {
            throw new RuntimeException("نمط تعبيري غلط «" + pattern + "»: "
                    + e.getDescription());
        }
    }

    /** ابحث_بنمط(نمط، نص): أول مطابقة كقاموس أو فاضي. */
    public static Object regexSearch(Object... a) {
        need(a, 2, 2, "ابحث_بنمط");
        Matcher m = compileArg(a, 0, "ابحث_بنمط")
                .matcher(textArg(a, 1, "ابحث_بنمط"));
        if (!m.find()) return null;
        List<Object> groups = new ArrayList<>();
        for (int i = 1; i <= m.groupCount(); i++) groups.add(m.group(i));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("النص", m.group());
        out.put("text", m.group());
        out.put("البداية", (long) m.start());
        out.put("start", (long) m.start());
        out.put("النهاية", (long) m.end());
        out.put("end", (long) m.end());
        out.put("المجموعات", groups);
        out.put("groups", groups);
        return out;
    }

    /** طابق_نمط(نمط، نص): صح لو النص كله بيطابق النمط. */
    public static Object regexMatch(Object... a) {
        need(a, 2, 2, "طابق_نمط");
        return compileArg(a, 0, "طابق_نمط")
                .matcher(textArg(a, 1, "طابق_نمط")).matches();
    }

    /** كل_المطابقات(نمط، نص): كل المطابقات (قوائم لو فيه مجموعات). */
    public static Object regexFindall(Object... a) {
        need(a, 2, 2, "كل_المطابقات");
        Matcher m = compileArg(a, 0, "كل_المطابقات")
                .matcher(textArg(a, 1, "كل_المطابقات"));
        List<Object> out = new ArrayList<>();
        while (m.find()) {
            if (m.groupCount() == 0) {
                out.add(m.group());
            } else {
                List<Object> groups = new ArrayList<>();
                for (int i = 1; i <= m.groupCount(); i++)
                    groups.add(m.group(i));
                out.add(groups);
            }
        }
        return out;
    }

    /** استبدل_بنمط(نمط، نص، بديل، عدد؟): البديل يقبل \1 زي المفسر. */
    public static Object regexReplace(Object... a) {
        need(a, 3, 4, "استبدل_بنمط");
        Matcher m = compileArg(a, 0, "استبدل_بنمط")
                .matcher(textArg(a, 1, "استبدل_بنمط"));
        String replacement = textArg(a, 2, "استبدل_بنمط");
        long count = a.length > 3 ? (long) numArg(a, 3, "استبدل_بنمط") : 0;
        if (count < 0) throw new RuntimeException(
                "الدالة «استبدل_بنمط» عدد الاستبدالات مايكونش سالب");
        // بديل بايثون (\1 و\g<اسم>) -> بديل جافا ($1 و${اسم})، و$ حرفي يتهرب
        StringBuilder java = new StringBuilder();
        for (int i = 0; i < replacement.length(); i++) {
            char c = replacement.charAt(i);
            if (c == '\\' && i + 1 < replacement.length()) {
                char n = replacement.charAt(i + 1);
                if (n >= '1' && n <= '9') {
                    java.append('$').append(n); i++; continue;
                }
                if (n == 'g' && i + 2 < replacement.length()
                        && replacement.charAt(i + 2) == '<') {
                    int end = replacement.indexOf('>', i + 3);
                    if (end > i + 3) {
                        java.append("${")
                            .append(replacement, i + 3, end).append('}');
                        i = end; continue;
                    }
                }
                if (n == '\\') { java.append("\\\\"); i++; continue; }
            }
            if (c == '$') java.append("\\$");
            else java.append(c);
        }
        StringBuffer sb = new StringBuffer();
        long done = 0;
        while (m.find()) {
            if (count > 0 && done >= count) break;
            m.appendReplacement(sb, java.toString());
            done++;
        }
        m.appendTail(sb);
        return sb.toString();
    }

    /** قسم_بنمط(نمط، نص): تقسيم بالنمط (المجموعات بتظهر زي المفسر). */
    public static Object regexSplit(Object... a) {
        need(a, 2, 2, "قسم_بنمط");
        String text = textArg(a, 1, "قسم_بنمط");
        Matcher m = compileArg(a, 0, "قسم_بنمط").matcher(text);
        List<Object> out = new ArrayList<>();
        int last = 0;
        while (m.find()) {
            out.add(text.substring(last, m.start()));
            for (int i = 1; i <= m.groupCount(); i++) out.add(m.group(i));
            last = m.end();
        }
        out.add(text.substring(last));
        return out;
    }

    // ================= تشفير وبصمات (crypto) =================

    private static String hex(byte[] bytes) {
        StringBuilder sb = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) sb.append(String.format("%02x", b & 0xff));
        return sb.toString();
    }

    /** بصمة(نص، خوارزمية؟): sha256 افتراضياً (sha512/sha1/md5). */
    public static Object hashText(Object... a) {
        need(a, 1, 2, "بصمة");
        String text = textArg(a, 0, "بصمة");
        String algo = a.length > 1
                ? textArg(a, 1, "بصمة").toLowerCase(Locale.ROOT) : "sha256";
        String javaAlgo;
        switch (algo) {
            case "sha256": javaAlgo = "SHA-256"; break;
            case "sha512": javaAlgo = "SHA-512"; break;
            case "sha1": javaAlgo = "SHA-1"; break;
            case "md5": javaAlgo = "MD5"; break;
            default:
                throw new RuntimeException("خوارزمية بصمة مش مدعومة «" + algo
                        + "» — المتاح: sha256، sha512، sha1، md5");
        }
        try {
            return hex(MessageDigest.getInstance(javaAlgo)
                    .digest(text.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception e) {
            throw new RuntimeException("مش قادر أحسب البصمة: " + e.getMessage());
        }
    }

    /** توقيع(مفتاح، نص): HMAC-SHA256 سداسي. */
    public static Object hmacSign(Object... a) {
        need(a, 2, 2, "توقيع");
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(
                    textArg(a, 0, "توقيع").getBytes(StandardCharsets.UTF_8),
                    "HmacSHA256"));
            return hex(mac.doFinal(
                    textArg(a, 1, "توقيع").getBytes(StandardCharsets.UTF_8)));
        } catch (Exception e) {
            throw new RuntimeException("مش قادر أوقع: " + e.getMessage());
        }
    }

    /** قارن_بصمة(أ، ب): مقارنة آمنة زمنياً. */
    public static Object hashEquals(Object... a) {
        need(a, 2, 2, "قارن_بصمة");
        return MessageDigest.isEqual(
                textArg(a, 0, "قارن_بصمة").getBytes(StandardCharsets.UTF_8),
                textArg(a, 1, "قارن_بصمة").getBytes(StandardCharsets.UTF_8));
    }

    /** الى_اساس64(نص): ترميز base64. */
    public static Object base64Encode(Object... a) {
        need(a, 1, 1, "الى_اساس64");
        return Base64.getEncoder().encodeToString(
                textArg(a, 0, "الى_اساس64").getBytes(StandardCharsets.UTF_8));
    }

    /** من_اساس64(نص): فك base64. */
    public static Object base64Decode(Object... a) {
        need(a, 1, 1, "من_اساس64");
        try {
            return new String(Base64.getDecoder()
                    .decode(textArg(a, 0, "من_اساس64")),
                    StandardCharsets.UTF_8);
        } catch (IllegalArgumentException e) {
            throw new RuntimeException("نص أساس64 (base64) غلط ومش قابل للفك");
        }
    }

    /** رمز_عشوائي(بايتات؟): رمز آمن سداسي (افتراضي 16 بايت). */
    public static Object randomToken(Object... a) {
        need(a, 0, 1, "رمز_عشوائي");
        long n = a.length > 0 ? (long) numArg(a, 0, "رمز_عشوائي") : 16;
        if (n < 1 || n > 512) throw new RuntimeException(
                "الدالة «رمز_عشوائي» الطول لازم يكون من 1 لـ 512");
        byte[] bytes = new byte[(int) n];
        new SecureRandom().nextBytes(bytes);
        return hex(bytes);
    }

    /** معرف_فريد(): UUID4 كنص. */
    public static Object uuid(Object... a) {
        need(a, 0, 0, "معرف_فريد");
        return UUID.randomUUID().toString();
    }

    // ================= وقت أغنى =================

    public static Object hour(Object... a) {
        need(a, 0, 0, "ساعة");
        return (long) Calendar.getInstance().get(Calendar.HOUR_OF_DAY);
    }

    public static Object minute(Object... a) {
        need(a, 0, 0, "دقيقة");
        return (long) Calendar.getInstance().get(Calendar.MINUTE);
    }

    public static Object second(Object... a) {
        need(a, 0, 0, "ثانية");
        return (long) Calendar.getInstance().get(Calendar.SECOND);
    }

    /** طابع_زمني(): ثواني من 1970. */
    public static Object timestamp(Object... a) {
        need(a, 0, 0, "طابع_زمني");
        return System.currentTimeMillis() / 1000L;
    }

    /** تاريخ_من_طابع(طابع): قاموس سنة/شهر/يوم/ساعة/دقيقة/ثانية/يوم_الاسبوع. */
    public static Object fromTimestamp(Object... a) {
        need(a, 1, 1, "تاريخ_من_طابع");
        double ts = numArg(a, 0, "تاريخ_من_طابع");
        Calendar cal = Calendar.getInstance();
        cal.setTimeInMillis((long) (ts * 1000));
        Map<String, Object> out = new LinkedHashMap<>();
        long year = cal.get(Calendar.YEAR);
        long month = cal.get(Calendar.MONTH) + 1L;
        long day = cal.get(Calendar.DAY_OF_MONTH);
        long hour = cal.get(Calendar.HOUR_OF_DAY);
        long minute = cal.get(Calendar.MINUTE);
        long second = cal.get(Calendar.SECOND);
        // يوم_الاسبوع: 0 = الاثنين (نفس اتفاق المفسر)
        long weekday = (cal.get(Calendar.DAY_OF_WEEK) + 5) % 7;
        out.put("سنة", year); out.put("شهر", month); out.put("يوم", day);
        out.put("ساعة", hour); out.put("دقيقة", minute);
        out.put("ثانية", second); out.put("يوم_الاسبوع", weekday);
        out.put("year", year); out.put("month", month); out.put("day", day);
        out.put("hour", hour); out.put("minute", minute);
        out.put("second", second);
        return out;
    }

    /** صيغة بايثون (%Y-%m-%d) -> صيغة جافا (yyyy-MM-dd). */
    private static String javaDatePattern(String fmt) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < fmt.length(); i++) {
            char c = fmt.charAt(i);
            if (c == '%' && i + 1 < fmt.length()) {
                char n = fmt.charAt(++i);
                switch (n) {
                    case 'Y': sb.append("yyyy"); break;
                    case 'y': sb.append("yy"); break;
                    case 'm': sb.append("MM"); break;
                    case 'd': sb.append("dd"); break;
                    case 'H': sb.append("HH"); break;
                    case 'I': sb.append("hh"); break;
                    case 'M': sb.append("mm"); break;
                    case 'S': sb.append("ss"); break;
                    case 'p': sb.append("a"); break;
                    case 'A': sb.append("EEEE"); break;
                    case 'a': sb.append("EEE"); break;
                    case 'B': sb.append("MMMM"); break;
                    case 'b': sb.append("MMM"); break;
                    case 'j': sb.append("DDD"); break;
                    case '%': sb.append('%'); break;
                    default: sb.append('%').append(n); break;
                }
            } else if (Character.isLetter(c)) {
                sb.append('\'').append(c).append('\'');
            } else {
                sb.append(c);
            }
        }
        return sb.toString();
    }

    /** نسق_طابع(طابع، صيغة؟): تنسيق طابع كنص. */
    public static Object formatTimestamp(Object... a) {
        need(a, 1, 2, "نسق_طابع");
        double ts = numArg(a, 0, "نسق_طابع");
        String fmt = a.length > 1 ? textArg(a, 1, "نسق_طابع")
                : "%Y-%m-%d %H:%M:%S";
        SimpleDateFormat sdf = new SimpleDateFormat(
                javaDatePattern(fmt), Locale.US);
        return sdf.format(new Date((long) (ts * 1000)));
    }

    /** حلل_تاريخ(نص، صيغة؟): نص تاريخ -> طابع زمني. */
    public static Object parseDate(Object... a) {
        need(a, 1, 2, "حلل_تاريخ");
        String text = textArg(a, 0, "حلل_تاريخ").trim();
        String[] fmts = a.length > 1
                ? new String[]{textArg(a, 1, "حلل_تاريخ")}
                : new String[]{"%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                        "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"};
        for (String fmt : fmts) {
            try {
                SimpleDateFormat sdf = new SimpleDateFormat(
                        javaDatePattern(fmt), Locale.US);
                sdf.setLenient(false);
                java.text.ParsePosition pos = new java.text.ParsePosition(0);
                Date d = sdf.parse(text, pos);
                if (d != null && pos.getIndex() == text.length())
                    return d.getTime() / 1000L;
            } catch (Exception ignored) {
                // جرب الصيغة اللي بعدها
            }
        }
        throw new RuntimeException("مش قادر أحلل التاريخ «" + text
                + "» — جرب صيغة 2026-12-23 أو 2026-12-23 10:30");
    }

    public static Object addSeconds(Object... a) {
        need(a, 2, 2, "اضف_ثواني");
        return (long) (numArg(a, 0, "اضف_ثواني")
                + numArg(a, 1, "اضف_ثواني"));
    }

    public static Object addDays(Object... a) {
        need(a, 2, 2, "اضف_ايام_لطابع");
        return (long) (numArg(a, 0, "اضف_ايام_لطابع")
                + numArg(a, 1, "اضف_ايام_لطابع") * 86400);
    }

    public static Object timestampDiff(Object... a) {
        need(a, 2, 2, "فرق_طابعين");
        return (long) (numArg(a, 0, "فرق_طابعين")
                - numArg(a, 1, "فرق_طابعين"));
    }

    // ================= شبكة (HTTP) =================

    private static String percentEncode(String s, boolean plusForSpace) {
        StringBuilder sb = new StringBuilder();
        for (byte b : s.getBytes(StandardCharsets.UTF_8)) {
            int c = b & 0xff;
            boolean unreserved = (c >= 'A' && c <= 'Z')
                    || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')
                    || c == '_' || c == '.' || c == '-' || c == '~';
            if (unreserved) sb.append((char) c);
            else if (c == ' ' && plusForSpace) sb.append('+');
            else sb.append(String.format("%%%02X", c));
        }
        return sb.toString();
    }

    private static String percentDecode(String s) {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '%' && i + 2 < s.length()) {
                try {
                    out.write(Integer.parseInt(s.substring(i + 1, i + 3), 16));
                    i += 2;
                    continue;
                } catch (NumberFormatException ignored) {
                    // % مش صالحة: سيبها حرفية زي المفسر
                }
            }
            byte[] bytes = String.valueOf(c).getBytes(StandardCharsets.UTF_8);
            out.write(bytes, 0, bytes.length);
        }
        return new String(out.toByteArray(), StandardCharsets.UTF_8);
    }

    /** شفر_رابط(نص): ترميز URL. */
    public static Object urlEncode(Object... a) {
        need(a, 1, 1, "شفر_رابط");
        return percentEncode(textArg(a, 0, "شفر_رابط"), false);
    }

    /** فك_رابط(نص): فك ترميز URL. */
    public static Object urlDecode(Object... a) {
        need(a, 1, 1, "فك_رابط");
        return percentDecode(textArg(a, 0, "فك_رابط"));
    }

    /** سلسلة_استعلام(قاموس): a=1&b=2. */
    public static Object queryString(Object... a) {
        need(a, 1, 1, "سلسلة_استعلام");
        if (!(a[0] instanceof Map)) throw new RuntimeException(
                "الدالة «سلسلة_استعلام» مستنية قاموس معاملات");
        StringBuilder sb = new StringBuilder();
        for (Map.Entry<?, ?> e : ((Map<?, ?>) a[0]).entrySet()) {
            if (sb.length() > 0) sb.append('&');
            sb.append(percentEncode(SahlRT.text(e.getKey()), true))
              .append('=')
              .append(percentEncode(SahlRT.text(e.getValue()), true));
        }
        return sb.toString();
    }

    /** ابن_رابط(أساس، معاملات؟): رابط كامل بسلسلة استعلام. */
    public static Object buildUrl(Object... a) {
        need(a, 1, 2, "ابن_رابط");
        String base = textArg(a, 0, "ابن_رابط");
        if (!base.contains("://")) throw new RuntimeException(
                "رابط أساسي غلط «" + base + "» — لازم يبدأ بـ https://");
        if (a.length > 1 && SahlRT.truthy(a[1])) {
            base += (base.contains("?") ? "&" : "?") + queryString(a[1]);
        }
        return base;
    }

    /** حلل_رابط(رابط): قاموس مخطط/مضيف/منفذ/مسار/استعلام/جزء. */
    public static Object parseUrl(Object... a) {
        need(a, 1, 1, "حلل_رابط");
        String url = textArg(a, 0, "حلل_رابط");
        URI uri;
        try {
            uri = new URI(url);
        } catch (Exception e) {
            throw new RuntimeException("رابط غلط «" + url
                    + "» — لازم يبدأ بـ https:// أو http://");
        }
        if (uri.getScheme() == null || uri.getHost() == null)
            throw new RuntimeException("رابط غلط «" + url
                    + "» — لازم يبدأ بـ https:// أو http://");
        Map<String, Object> query = new LinkedHashMap<>();
        if (uri.getRawQuery() != null) {
            for (String pair : uri.getRawQuery().split("&")) {
                if (pair.isEmpty()) continue;
                int eq = pair.indexOf('=');
                String k = percentDecode(
                        (eq >= 0 ? pair.substring(0, eq) : pair)
                                .replace('+', ' '));
                String v = percentDecode(
                        (eq >= 0 ? pair.substring(eq + 1) : "")
                                .replace('+', ' '));
                Object old = query.get(k);
                if (old == null) {
                    query.put(k, v);
                } else if (old instanceof List) {
                    @SuppressWarnings("unchecked")
                    List<Object> list = (List<Object>) old;
                    list.add(v);
                } else {
                    List<Object> list = new ArrayList<>();
                    list.add(old);
                    list.add(v);
                    query.put(k, list);
                }
            }
        }
        Object port = uri.getPort() < 0 ? null : (long) uri.getPort();
        String path = uri.getPath() == null ? "" : uri.getPath();
        String fragment = uri.getFragment() == null ? "" : uri.getFragment();
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("المخطط", uri.getScheme()); out.put("scheme", uri.getScheme());
        out.put("المضيف", uri.getHost()); out.put("host", uri.getHost());
        out.put("المنفذ", port); out.put("port", port);
        out.put("المسار", path); out.put("path", path);
        out.put("الاستعلام", query); out.put("query", query);
        out.put("الجزء", fragment); out.put("fragment", fragment);
        return out;
    }

    /**
     * طلب_ويب(طريقة، رابط، جسم؟، ترويسات؟): قاموس حالة/نص/ناجح/ترويسات.
     * أخطاء HTTP بترجع في القاموس؛ اللي بيرمي فشل الاتصال أو رابط غلط.
     */
    public static Object httpRequest(final Object... a) {
        need(a, 2, 4, "طلب_ويب");
        final String method = textArg(a, 0, "طلب_ويب")
                .toUpperCase(Locale.ROOT);
        if (!method.equals("GET") && !method.equals("POST")
                && !method.equals("PUT") && !method.equals("PATCH")
                && !method.equals("DELETE") && !method.equals("HEAD")) {
            throw new RuntimeException("طريقة HTTP مش مدعومة «" + method + "»");
        }
        final String url = textArg(a, 1, "طلب_ويب");
        if (!url.startsWith("http://") && !url.startsWith("https://"))
            throw new RuntimeException("رابط غلط «" + url
                    + "» — لازم https://");
        SahlSecure.requireHttps(url); // cleartext مقفول (عدا localhost)
        final Object[] result = new Object[1];
        final RuntimeException[] failure = new RuntimeException[1];
        Thread worker = new Thread(() -> {
            try {
                result[0] = doHttp(method, url, a);
            } catch (RuntimeException e) {
                failure[0] = e;
            }
        }, "sahl-http");
        worker.start();
        try {
            worker.join(20000);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new RuntimeException("طلب الويب اتقطع");
        }
        if (worker.isAlive())
            throw new RuntimeException("مش قادر أوصل للرابط «" + url
                    + "»: انتهت المهلة");
        if (failure[0] != null) throw failure[0];
        return result[0];
    }

    private static Object doHttp(String method, String url, Object[] a) {
        HttpURLConnection conn = null;
        try {
            conn = (HttpURLConnection) new URL(url).openConnection();
            conn.setRequestMethod(method);
            conn.setConnectTimeout(15000);
            conn.setReadTimeout(15000);
            conn.setRequestProperty("User-Agent", "Sahl/1.0");
            SahlSecure.applyPinning(conn); // تثبيت شهادة من sahl.json
            Object body = a.length > 2 ? a[2] : null;
            if (a.length > 3 && a[3] != null) {
                if (!(a[3] instanceof Map)) throw new RuntimeException(
                        "الدالة «طلب_ويب» الترويسات لازم تكون قاموس");
                for (Map.Entry<?, ?> e : ((Map<?, ?>) a[3]).entrySet())
                    conn.setRequestProperty(SahlRT.text(e.getKey()),
                            SahlRT.text(e.getValue()));
            }
            if (body != null) {
                byte[] data;
                if (body instanceof Map || body instanceof List) {
                    data = ((String) jsonStringify(body))
                            .getBytes(StandardCharsets.UTF_8);
                    if (conn.getRequestProperty("Content-Type") == null)
                        conn.setRequestProperty("Content-Type",
                                "application/json");
                } else {
                    data = SahlRT.text(body).getBytes(StandardCharsets.UTF_8);
                }
                conn.setDoOutput(true);
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(data);
                }
            }
            int status = conn.getResponseCode();
            InputStream in = status >= 400 ? conn.getErrorStream()
                    : conn.getInputStream();
            String text = "";
            if (in != null) {
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                byte[] buf = new byte[8192];
                int n;
                while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                in.close();
                text = new String(out.toByteArray(), StandardCharsets.UTF_8);
            }
            Map<String, Object> headers = new LinkedHashMap<>();
            for (Map.Entry<String, List<String>> e
                    : conn.getHeaderFields().entrySet()) {
                if (e.getKey() == null) continue;
                headers.put(e.getKey(), String.join(", ", e.getValue()));
            }
            boolean ok = status >= 200 && status < 300;
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("الحالة", (long) status); out.put("status", (long) status);
            out.put("النص", text); out.put("body", text);
            out.put("ناجح", ok); out.put("ok", ok);
            out.put("الترويسات", headers); out.put("headers", headers);
            return out;
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new RuntimeException("مش قادر أوصل للرابط «" + url + "»: "
                    + e.getMessage());
        } finally {
            if (conn != null) conn.disconnect();
        }
    }

    /** اجلب_جيسون(رابط، ترويسات؟): GET ويحلل الرد كـ JSON. */
    public static Object httpGetJson(Object... a) {
        need(a, 1, 2, "اجلب_جيسون");
        Object[] req = a.length > 1
                ? new Object[]{"GET", a[0], null, a[1]}
                : new Object[]{"GET", a[0]};
        Map<?, ?> resp = (Map<?, ?>) httpRequest(req);
        if (!Boolean.TRUE.equals(resp.get("ok")))
            throw new RuntimeException("طلب الجيسون فشل بحالة "
                    + resp.get("status"));
        return jsonParse(resp.get("body"));
    }

    /** ارسل_جيسون(رابط، قيمة، ترويسات؟): POST JSON ويحلل الرد. */
    public static Object httpPostJson(Object... a) {
        need(a, 2, 3, "ارسل_جيسون");
        Object[] req = a.length > 2
                ? new Object[]{"POST", a[0], a[1], a[2]}
                : new Object[]{"POST", a[0], a[1]};
        Map<?, ?> resp = (Map<?, ?>) httpRequest(req);
        if (!Boolean.TRUE.equals(resp.get("ok")))
            throw new RuntimeException("إرسال الجيسون فشل بحالة "
                    + resp.get("status"));
        String body = (String) resp.get("body");
        return body.trim().isEmpty() ? null : jsonParse(body);
    }

    // ================= wave7: تقويم عربي =================
    private static final String[] MONTHS_AR = {"يناير", "فبراير", "مارس",
            "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر",
            "أكتوبر", "نوفمبر", "ديسمبر"};
    // 0 = الاثنين (نفس اتفاق المفسر)
    private static final String[] DAYS_AR = {"الاثنين", "الثلاثاء",
            "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"};
    private static final long MAX_FILE_BYTES = 20L * 1024 * 1024;
    private static final long MAX_ZIP_TOTAL = 50L * 1024 * 1024;

    private static int intArg(Object[] a, int i, String name) {
        double d = numArg(a, i, name);
        if (d != Math.floor(d))
            throw new RuntimeException("الدالة «" + name
                    + "» مستنية رقم صحيح في القيمة رقم " + (i + 1));
        return (int) d;
    }

    private static Calendar calArg(Object[] a, int i, String name) {
        Calendar cal = Calendar.getInstance();
        if (a.length > i && a[i] != null)
            cal.setTimeInMillis((long) (numArg(a, i, name) * 1000));
        return cal;
    }

    private static int weekdayMon(Calendar cal) {
        return (cal.get(Calendar.DAY_OF_WEEK) + 5) % 7;
    }

    /** اسم_الشهر(1..12) */
    public static Object monthName(Object... a) {
        need(a, 1, 1, "اسم_الشهر");
        int m = intArg(a, 0, "اسم_الشهر");
        if (m < 1 || m > 12)
            throw new RuntimeException("رقم الشهر لازم يكون من 1 لـ 12، جاله " + m);
        return MONTHS_AR[m - 1];
    }

    /** يوم_الاسبوع_عربي(طابع?) */
    public static Object weekdayName(Object... a) {
        need(a, 0, 1, "يوم_الاسبوع_عربي");
        return DAYS_AR[weekdayMon(calArg(a, 0, "يوم_الاسبوع_عربي"))];
    }

    /** تاريخ_عربي(طابع?): «الأربعاء 23 ديسمبر 2026» */
    public static Object arabicDate(Object... a) {
        need(a, 0, 1, "تاريخ_عربي");
        Calendar cal = calArg(a, 0, "تاريخ_عربي");
        return DAYS_AR[weekdayMon(cal)] + " "
                + cal.get(Calendar.DAY_OF_MONTH) + " "
                + MONTHS_AR[cal.get(Calendar.MONTH)] + " "
                + cal.get(Calendar.YEAR);
    }

    /** وقت_عربي(طابع?): «03:04 مساءً» */
    public static Object arabicTime(Object... a) {
        need(a, 0, 1, "وقت_عربي");
        Calendar cal = calArg(a, 0, "وقت_عربي");
        int hour = cal.get(Calendar.HOUR_OF_DAY);
        int hour12 = hour % 12 == 0 ? 12 : hour % 12;
        return String.format(Locale.US, "%02d:%02d %s", hour12,
                cal.get(Calendar.MINUTE), hour < 12 ? "صباحاً" : "مساءً");
    }

    private static void checkYearMonth(int y, int m) {
        if (y < 1 || m < 1 || m > 12)
            throw new RuntimeException("سنة/شهر غلط: " + y + "/" + m
                    + " — الشهر من 1 لـ 12");
    }

    private static int daysInMonthOf(int y, int m) {
        Calendar cal = Calendar.getInstance();
        cal.clear();
        cal.set(y, m - 1, 1);
        return cal.getActualMaximum(Calendar.DAY_OF_MONTH);
    }

    /** ايام_في_الشهر(سنة، شهر) */
    public static Object daysInMonth(Object... a) {
        need(a, 2, 2, "ايام_في_الشهر");
        int y = intArg(a, 0, "ايام_في_الشهر");
        int m = intArg(a, 1, "ايام_في_الشهر");
        checkYearMonth(y, m);
        return (long) daysInMonthOf(y, m);
    }

    /** هل_سنة_كبيسة(سنة) */
    public static Object isLeapYear(Object... a) {
        need(a, 1, 1, "هل_سنة_كبيسة");
        int y = intArg(a, 0, "هل_سنة_كبيسة");
        if (y < 1)
            throw new RuntimeException("السنة لازم تكون موجبة، جالها " + y);
        return (y % 4 == 0 && y % 100 != 0) || y % 400 == 0;
    }

    /** تقويم_شهر(سنة، شهر): أسابيع تبدأ بالاثنين، 0 مكان فاضي. */
    public static Object monthCalendar(Object... a) {
        need(a, 2, 2, "تقويم_شهر");
        int y = intArg(a, 0, "تقويم_شهر");
        int m = intArg(a, 1, "تقويم_شهر");
        checkYearMonth(y, m);
        Calendar cal = Calendar.getInstance();
        cal.clear();
        cal.set(y, m - 1, 1);
        int first = weekdayMon(cal);
        int days = daysInMonthOf(y, m);
        List<Object> weeks = new ArrayList<>();
        List<Object> week = new ArrayList<>();
        for (int i = 0; i < first; i++) week.add(0L);
        for (int d = 1; d <= days; d++) {
            week.add((long) d);
            if (week.size() == 7) { weeks.add(week); week = new ArrayList<>(); }
        }
        if (!week.isEmpty()) {
            while (week.size() < 7) week.add(0L);
            weeks.add(week);
        }
        return weeks;
    }

    private static Object addMonthsInternal(Object[] a, int per, String name) {
        need(a, 2, 2, name);
        Calendar cal = calArg(a, 0, name);
        int n = intArg(a, 1, name) * per;
        int total = cal.get(Calendar.YEAR) * 12 + cal.get(Calendar.MONTH) + n;
        int year = Math.floorDiv(total, 12);
        int month = Math.floorMod(total, 12);
        if (year < 1 || year > 9999)
            throw new RuntimeException("الناتج بره نطاق السنين المعقول: " + year);
        int day = Math.min(cal.get(Calendar.DAY_OF_MONTH),
                daysInMonthOf(year, month + 1));
        cal.set(Calendar.YEAR, year);
        cal.set(Calendar.MONTH, month);
        cal.set(Calendar.DAY_OF_MONTH, day);
        return cal.getTimeInMillis() / 1000L;
    }

    /** اضف_شهور(طابع، عدد): إضافة تقويمية بتثبيت آخر الشهر. */
    public static Object addMonths(Object... a) {
        return addMonthsInternal(a, 1, "اضف_شهور");
    }

    /** اضف_سنين(طابع، عدد) */
    public static Object addYears(Object... a) {
        return addMonthsInternal(a, 12, "اضف_سنين");
    }

    /** بداية_اليوم(طابع?) */
    public static Object startOfDay(Object... a) {
        need(a, 0, 1, "بداية_اليوم");
        Calendar cal = calArg(a, 0, "بداية_اليوم");
        cal.set(Calendar.HOUR_OF_DAY, 0);
        cal.set(Calendar.MINUTE, 0);
        cal.set(Calendar.SECOND, 0);
        cal.set(Calendar.MILLISECOND, 0);
        return cal.getTimeInMillis() / 1000L;
    }

    private static long dayNumber(Calendar cal) {
        Calendar c = (Calendar) cal.clone();
        c.set(Calendar.HOUR_OF_DAY, 12);
        c.set(Calendar.MINUTE, 0);
        c.set(Calendar.SECOND, 0);
        c.set(Calendar.MILLISECOND, 0);
        return Math.round(c.getTimeInMillis() / 86400000.0);
    }

    /** فرق_ايام_بين(طابع1، طابع2) */
    public static Object daysBetween(Object... a) {
        need(a, 2, 2, "فرق_ايام_بين");
        return dayNumber(calArg(a, 1, "فرق_ايام_بين"))
                - dayNumber(calArg(a, 0, "فرق_ايام_بين"));
    }

    /** حساب_العمر(طابع_ميلاد، طابع?): قاموس سنين/شهور/ايام. */
    public static Object ageFrom(Object... a) {
        need(a, 1, 2, "حساب_العمر");
        Calendar birth = calArg(a, 0, "حساب_العمر");
        Calendar at = calArg(a, 1, "حساب_العمر");
        if (dayNumber(at) < dayNumber(birth))
            throw new RuntimeException("تاريخ الميلاد بعد تاريخ الحساب — "
                    + "العمر ماينفعش يكون سالب");
        int years = at.get(Calendar.YEAR) - birth.get(Calendar.YEAR);
        int months = at.get(Calendar.MONTH) - birth.get(Calendar.MONTH);
        int days = at.get(Calendar.DAY_OF_MONTH)
                - birth.get(Calendar.DAY_OF_MONTH);
        if (days < 0) {
            months--;
            int prevMonth = at.get(Calendar.MONTH) == 0 ? 12
                    : at.get(Calendar.MONTH);
            int prevYear = at.get(Calendar.MONTH) == 0
                    ? at.get(Calendar.YEAR) - 1 : at.get(Calendar.YEAR);
            days += daysInMonthOf(prevYear, prevMonth);
        }
        if (months < 0) { years--; months += 12; }
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("سنين", (long) years); out.put("شهور", (long) months);
        out.put("ايام", (long) days);
        out.put("years", (long) years); out.put("months", (long) months);
        out.put("days", (long) days);
        return out;
    }

    /** تنسيق_مدة(ثواني): «01:02:05» */
    public static Object formatDuration(Object... a) {
        need(a, 1, 1, "تنسيق_مدة");
        int total = intArg(a, 0, "تنسيق_مدة");
        if (total < 0)
            throw new RuntimeException("المدة ماينفعش تكون سالبة");
        return String.format(Locale.US, "%02d:%02d:%02d", total / 3600,
                (total % 3600) / 60, total % 60);
    }

    private static String arabicUnit(int n, String one, String two,
                                     String few, String many) {
        if (n == 1) return one;
        if (n == 2) return two;
        if (n >= 3 && n <= 10) return n + " " + few;
        return n + " " + many;
    }

    /** مدة_عربية(ثواني): «ساعة ودقيقتين» */
    public static Object arabicDuration(Object... a) {
        need(a, 1, 1, "مدة_عربية");
        int total = intArg(a, 0, "مدة_عربية");
        if (total < 0)
            throw new RuntimeException("المدة ماينفعش تكون سالبة");
        if (total == 0) return "صفر ثانية";
        int days = total / 86400, rem = total % 86400;
        int hours = rem / 3600; rem %= 3600;
        int minutes = rem / 60, seconds = rem % 60;
        List<String> parts = new ArrayList<>();
        if (days > 0) parts.add(arabicUnit(days, "يوم", "يومين", "أيام", "يوماً"));
        if (hours > 0) parts.add(arabicUnit(hours, "ساعة", "ساعتين", "ساعات", "ساعة"));
        if (minutes > 0) parts.add(arabicUnit(minutes, "دقيقة", "دقيقتين", "دقائق", "دقيقة"));
        if (seconds > 0) parts.add(arabicUnit(seconds, "ثانية", "ثانيتين", "ثوانٍ", "ثانية"));
        if (parts.size() > 2) parts = parts.subList(0, 2);
        return String.join(" و", parts);
    }

    // ================= wave7: ملفات خاصة بالتطبيق =================
    // getFilesDir() بس: مسارات نسبية، المطلق والهروب بـ .. مرفوضين.

    private static java.io.File filesRoot() {
        if (SahlRT.activity == null)
            throw new RuntimeException("ملفات التطبيق محتاجة نشاط أندرويد شغال");
        return SahlRT.activity.getFilesDir();
    }

    private static java.io.File safeFile(String name, String fn) {
        if (name == null || name.trim().isEmpty() || name.indexOf(0) >= 0)
            throw new RuntimeException("الدالة «" + fn
                    + "» مستنية اسم ملف نصي مش فاضي");
        if (name.startsWith("/") || name.startsWith("\\\\")
                || name.matches("^[A-Za-z]:.*"))
            throw new RuntimeException("مسار مطلق مرفوض «" + name
                    + "» — ملفات سهل نسبية جوه مجلد التطبيق الخاص بس "
                    + "(زي «ملاحظات.txt» أو «بيانات/يوم.csv»)");
        try {
            java.io.File root = filesRoot().getCanonicalFile();
            java.io.File full = new java.io.File(root,
                    name.replace('\\', '/')).getCanonicalFile();
            if (!full.getPath().equals(root.getPath())
                    && !full.getPath().startsWith(root.getPath()
                            + java.io.File.separator))
                throw new RuntimeException("المسار «" + name
                        + "» بيهرب بره مجلد التطبيق الخاص — مرفوض");
            return full;
        } catch (java.io.IOException e) {
            throw new RuntimeException("مسار ملف غلط «" + name + "»");
        }
    }

    private static void writeBytes(String name, byte[] data, String fn,
                                   boolean append) {
        if (data.length > MAX_FILE_BYTES)
            throw new RuntimeException("الملف أكبر من الحد 20MB");
        java.io.File full = safeFile(name, fn);
        if (full.isDirectory())
            throw new RuntimeException("«" + name + "» مجلد مش ملف");
        java.io.File parent = full.getParentFile();
        if (parent != null) parent.mkdirs();
        try (java.io.FileOutputStream out =
                     new java.io.FileOutputStream(full, append)) {
            out.write(data);
        } catch (java.io.IOException e) {
            throw new RuntimeException("مش قادر أكتب الملف «" + name
                    + "»: " + e.getMessage());
        }
    }

    private static byte[] readBytes(String name, String fn) {
        java.io.File full = safeFile(name, fn);
        if (full.isDirectory())
            throw new RuntimeException("«" + name
                    + "» مجلد مش ملف — استخدم قائمة_ملفات");
        if (!full.isFile())
            throw new RuntimeException("الملف «" + name
                    + "» مش موجود في مجلد التطبيق");
        if (full.length() > MAX_FILE_BYTES)
            throw new RuntimeException("الملف «" + name + "» أكبر من الحد 20MB");
        try (java.io.FileInputStream in = new java.io.FileInputStream(full);
             ByteArrayOutputStream buf = new ByteArrayOutputStream()) {
            byte[] chunk = new byte[8192];
            int n;
            while ((n = in.read(chunk)) >= 0) buf.write(chunk, 0, n);
            return buf.toByteArray();
        } catch (java.io.IOException e) {
            throw new RuntimeException("مش قادر أقرا الملف «" + name
                    + "»: " + e.getMessage());
        }
    }

    /** اكتب_ملف(اسم، نص): كتابة UTF-8 في مجلد التطبيق الخاص. */
    public static Object writeFile(Object... a) {
        need(a, 2, 2, "اكتب_ملف");
        writeBytes(textArg(a, 0, "اكتب_ملف"),
                SahlRT.text(a[1]).getBytes(StandardCharsets.UTF_8),
                "اكتب_ملف", false);
        return true;
    }

    /** ضيف_لملف(اسم، نص) */
    public static Object appendFile(Object... a) {
        need(a, 2, 2, "ضيف_لملف");
        writeBytes(textArg(a, 0, "ضيف_لملف"),
                SahlRT.text(a[1]).getBytes(StandardCharsets.UTF_8),
                "ضيف_لملف", true);
        return true;
    }

    /** اقرا_ملف(اسم، افتراضي?) */
    public static Object readFile(Object... a) {
        need(a, 1, 2, "اقرا_ملف");
        String name = textArg(a, 0, "اقرا_ملف");
        if (!safeFile(name, "اقرا_ملف").isFile()) {
            if (a.length > 1) return a[1];
            throw new RuntimeException("الملف «" + name
                    + "» مش موجود في مجلد التطبيق");
        }
        byte[] raw = readBytes(name, "اقرا_ملف");
        try {
            return StandardCharsets.UTF_8.newDecoder()
                    .onMalformedInput(java.nio.charset.CodingErrorAction.REPORT)
                    .decode(java.nio.ByteBuffer.wrap(raw)).toString();
        } catch (java.nio.charset.CharacterCodingException e) {
            throw new RuntimeException("الملف «" + name
                    + "» مش نص UTF-8 — استخدم اقرا_ملف_ثنائي");
        }
    }

    /** اقرا_ملف_ثنائي(اسم): base64 */
    public static Object readFileBase64(Object... a) {
        need(a, 1, 1, "اقرا_ملف_ثنائي");
        return Base64.getEncoder().encodeToString(
                readBytes(textArg(a, 0, "اقرا_ملف_ثنائي"), "اقرا_ملف_ثنائي"));
    }

    /** اكتب_ملف_ثنائي(اسم، base64) */
    public static Object writeFileBase64(Object... a) {
        need(a, 2, 2, "اكتب_ملف_ثنائي");
        byte[] raw;
        try {
            raw = Base64.getDecoder().decode(textArg(a, 1, "اكتب_ملف_ثنائي"));
        } catch (IllegalArgumentException e) {
            throw new RuntimeException("نص أساس64 (base64) غلط ومش قابل للفك");
        }
        writeBytes(textArg(a, 0, "اكتب_ملف_ثنائي"), raw, "اكتب_ملف_ثنائي",
                false);
        return true;
    }

    /** هل_ملف_موجود(اسم) */
    public static Object fileExists(Object... a) {
        need(a, 1, 1, "هل_ملف_موجود");
        return safeFile(textArg(a, 0, "هل_ملف_موجود"), "هل_ملف_موجود").exists();
    }

    private static boolean deleteRecursive(java.io.File f) {
        if (f.isDirectory()) {
            java.io.File[] kids = f.listFiles();
            if (kids != null) for (java.io.File k : kids) deleteRecursive(k);
        }
        return f.delete();
    }

    /** امسح_ملف(اسم): غلط لو مش موجود. */
    public static Object deleteFile(Object... a) {
        need(a, 1, 1, "امسح_ملف");
        java.io.File full = safeFile(textArg(a, 0, "امسح_ملف"), "امسح_ملف");
        if (!full.exists()) return false;
        return deleteRecursive(full);
    }

    /** قائمة_ملفات(مجلد?): أسماء مرتبة. */
    public static Object listFiles(Object... a) {
        need(a, 0, 1, "قائمة_ملفات");
        String name = a.length > 0 ? textArg(a, 0, "قائمة_ملفات") : ".";
        java.io.File full = safeFile(name, "قائمة_ملفات");
        List<Object> out = new ArrayList<>();
        if (!full.exists()) return out;
        if (!full.isDirectory())
            throw new RuntimeException("«" + name + "» ملف مش مجلد");
        String[] names = full.list();
        if (names != null) {
            java.util.Arrays.sort(names);
            for (String n : names) out.add(n);
        }
        return out;
    }

    /** بيانات_ملف(اسم) */
    public static Object fileInfo(Object... a) {
        need(a, 1, 1, "بيانات_ملف");
        String name = textArg(a, 0, "بيانات_ملف");
        java.io.File full = safeFile(name, "بيانات_ملف");
        if (!full.exists())
            throw new RuntimeException("الملف «" + name
                    + "» مش موجود في مجلد التطبيق");
        String rel;
        try {
            rel = filesRoot().getCanonicalFile().toPath()
                    .relativize(full.getCanonicalFile().toPath()).toString()
                    .replace(java.io.File.separator, "/");
        } catch (java.io.IOException e) {
            rel = name;
        }
        boolean isDir = full.isDirectory();
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("الاسم", full.getName()); out.put("المسار", rel);
        out.put("الحجم", isDir ? 0L : full.length());
        out.put("مجلد", isDir);
        out.put("اخر_تعديل", full.lastModified() / 1000L);
        out.put("name", full.getName()); out.put("path", rel);
        out.put("size", isDir ? 0L : full.length());
        out.put("is_dir", isDir);
        out.put("modified", full.lastModified() / 1000L);
        return out;
    }

    /** انشئ_مجلد(اسم) */
    public static Object makeDir(Object... a) {
        need(a, 1, 1, "انشئ_مجلد");
        String name = textArg(a, 0, "انشئ_مجلد");
        java.io.File full = safeFile(name, "انشئ_مجلد");
        if (full.isFile())
            throw new RuntimeException("«" + name + "» ملف موجود أصلاً، مش مجلد");
        full.mkdirs();
        return true;
    }

    private static Object copyInternal(Object[] a, boolean move, String fn) {
        need(a, 2, 2, fn);
        String src = textArg(a, 0, fn);
        writeBytes(textArg(a, 1, fn), readBytes(src, fn), fn, false);
        if (move) safeFile(src, fn).delete();
        return true;
    }

    /** انسخ_ملف(من، الى) */
    public static Object copyFile(Object... a) {
        return copyInternal(a, false, "انسخ_ملف");
    }

    /** انقل_ملف(من، الى) */
    public static Object moveFile(Object... a) {
        return copyInternal(a, true, "انقل_ملف");
    }

    /** مجلد_الملفات(): مسار getFilesDir. */
    public static Object filesDir(Object... a) {
        need(a, 0, 0, "مجلد_الملفات");
        return filesRoot().getAbsolutePath();
    }

    // ================= wave7: CSV / XML / ZIP =================

    private static char csvSep(Object[] a, int i, String fn) {
        if (a.length <= i || a[i] == null) return ',';
        String sep = textArg(a, i, fn);
        if (sep.length() != 1)
            throw new RuntimeException("فاصل CSV لازم يكون حرف واحد، جاله «"
                    + sep + "»");
        return sep.charAt(0);
    }

    private static List<List<String>> csvRows(String text, char sep) {
        List<List<String>> rows = new ArrayList<>();
        List<String> row = new ArrayList<>();
        StringBuilder field = new StringBuilder();
        boolean quoted = false;
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            if (quoted) {
                if (c == '"') {
                    if (i + 1 < text.length() && text.charAt(i + 1) == '"') {
                        field.append('"'); i++;
                    } else quoted = false;
                } else field.append(c);
            } else if (c == '"' && field.length() == 0) {
                quoted = true;
            } else if (c == sep) {
                row.add(field.toString()); field.setLength(0);
            } else if (c == '\n' || c == '\r') {
                if (c == '\r' && i + 1 < text.length()
                        && text.charAt(i + 1) == '\n') i++;
                row.add(field.toString()); field.setLength(0);
                if (!(row.size() == 1 && row.get(0).isEmpty())) rows.add(row);
                row = new ArrayList<>();
            } else field.append(c);
        }
        if (quoted)
            throw new RuntimeException("نص CSV غلط: علامة تنصيص مش مقفولة");
        if (field.length() > 0 || !row.isEmpty()) {
            row.add(field.toString());
            if (!(row.size() == 1 && row.get(0).isEmpty())) rows.add(row);
        }
        return rows;
    }

    /** حلل_csv(نص، فاصل?): قائمة قواميس من سطر عناوين. */
    public static Object parseCsv(Object... a) {
        need(a, 1, 2, "حلل_csv");
        List<List<String>> rows = csvRows(textArg(a, 0, "حلل_csv"),
                csvSep(a, 1, "حلل_csv"));
        List<Object> out = new ArrayList<>();
        if (rows.isEmpty()) return out;
        List<String> header = rows.get(0);
        if (new java.util.HashSet<>(header).size() != header.size())
            throw new RuntimeException("عناوين CSV مكررة: " + header);
        for (int r = 1; r < rows.size(); r++) {
            List<String> row = rows.get(r);
            if (row.size() != header.size())
                throw new RuntimeException("سطر CSV رقم " + (r + 1)
                        + " فيه " + row.size() + " قيمة والعناوين "
                        + header.size());
            Map<String, Object> map = new LinkedHashMap<>();
            for (int c = 0; c < header.size(); c++)
                map.put(header.get(c), row.get(c));
            out.add(map);
        }
        return out;
    }

    private static String csvField(String value, char sep) {
        if (value.indexOf(sep) >= 0 || value.indexOf('"') >= 0
                || value.indexOf('\n') >= 0 || value.indexOf('\r') >= 0)
            return '"' + value.replace("\"", "\"\"") + '"';
        return value;
    }

    /** الى_csv(صفوف، فاصل?): من قواميس أو قوائم. */
    public static Object toCsv(Object... a) {
        need(a, 1, 2, "الى_csv");
        if (!(a[0] instanceof List))
            throw new RuntimeException("الدالة «الى_csv» مستنية قائمة صفوف "
                    + "(قواميس أو قوائم)");
        List<?> rows = (List<?>) a[0];
        char sep = csvSep(a, 1, "الى_csv");
        if (rows.isEmpty()) return "";
        StringBuilder sb = new StringBuilder();
        boolean allMaps = true, allLists = true;
        for (Object r : rows) {
            if (!(r instanceof Map)) allMaps = false;
            if (!(r instanceof List)) allLists = false;
        }
        if (allMaps) {
            List<Object> header = new ArrayList<>(
                    ((Map<?, ?>) rows.get(0)).keySet());
            for (int i = 0; i < header.size(); i++) {
                if (i > 0) sb.append(sep);
                sb.append(csvField(SahlRT.text(header.get(i)), sep));
            }
            sb.append('\n');
            for (Object r : rows) {
                Map<?, ?> map = (Map<?, ?>) r;
                for (int i = 0; i < header.size(); i++) {
                    if (i > 0) sb.append(sep);
                    Object v = map.get(header.get(i));
                    sb.append(csvField(v == null ? "" : SahlRT.text(v), sep));
                }
                sb.append('\n');
            }
        } else if (allLists) {
            int width = ((List<?>) rows.get(0)).size();
            for (int r = 0; r < rows.size(); r++) {
                List<?> row = (List<?>) rows.get(r);
                if (row.size() != width)
                    throw new RuntimeException("صف CSV رقم " + (r + 1)
                            + " طوله " + row.size() + " والمتوقع " + width);
                for (int i = 0; i < row.size(); i++) {
                    if (i > 0) sb.append(sep);
                    sb.append(csvField(SahlRT.text(row.get(i)), sep));
                }
                sb.append('\n');
            }
        } else {
            throw new RuntimeException("صفوف CSV لازم تكون كلها قواميس "
                    + "أو كلها قوائم");
        }
        return sb.toString();
    }

    private static Map<String, Object> xmlNodeMap(String tag, String text,
            Map<String, Object> attrs, List<Object> children) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("الوسم", tag); out.put("النص", text);
        out.put("الخصائص", attrs); out.put("الابناء", children);
        out.put("tag", tag); out.put("text", text);
        out.put("attrs", attrs); out.put("children", children);
        return out;
    }

    private static final class XmlFrame {
        String tag;
        Map<String, Object> attrs = new LinkedHashMap<>();
        List<Object> children = new ArrayList<>();
        StringBuilder text = new StringBuilder();
    }

    /** حلل_xml(نص): قاموس وسم/نص/خصائص/ابناء. DOCTYPE مرفوض. */
    public static Object parseXml(Object... a) {
        need(a, 1, 1, "حلل_xml");
        String text = textArg(a, 0, "حلل_xml");
        if (text.getBytes(StandardCharsets.UTF_8).length > 5 * 1024 * 1024)
            throw new RuntimeException("نص XML أكبر من الحد 5MB");
        String upper = text.toUpperCase(Locale.US);
        if (upper.contains("<!DOCTYPE") || upper.contains("<!ENTITY"))
            throw new RuntimeException("XML فيه DOCTYPE/ENTITY — مرفوض "
                    + "للأمان (هجمات XXE وتوسيع الكيانات)");
        try {
            org.xmlpull.v1.XmlPullParser parser =
                    org.xmlpull.v1.XmlPullParserFactory.newInstance()
                            .newPullParser();
            parser.setInput(new java.io.StringReader(text));
            java.util.Deque<XmlFrame> stack = new java.util.ArrayDeque<>();
            Map<String, Object> root = null;
            int event = parser.getEventType();
            while (event != org.xmlpull.v1.XmlPullParser.END_DOCUMENT) {
                if (event == org.xmlpull.v1.XmlPullParser.START_TAG) {
                    if (stack.size() > 100)
                        throw new RuntimeException("XML متداخل بعمق أكتر "
                                + "من 100 مستوى");
                    XmlFrame frame = new XmlFrame();
                    frame.tag = parser.getName();
                    for (int i = 0; i < parser.getAttributeCount(); i++)
                        frame.attrs.put(parser.getAttributeName(i),
                                parser.getAttributeValue(i));
                    stack.push(frame);
                } else if (event == org.xmlpull.v1.XmlPullParser.TEXT) {
                    if (!stack.isEmpty() && parser.getText() != null)
                        stack.peek().text.append(parser.getText());
                } else if (event == org.xmlpull.v1.XmlPullParser.END_TAG) {
                    if (stack.isEmpty())
                        throw new RuntimeException("نص XML غلط: وسم إغلاق زائد");
                    XmlFrame frame = stack.pop();
                    Map<String, Object> node = xmlNodeMap(frame.tag,
                            frame.text.toString().trim(), frame.attrs,
                            frame.children);
                    if (stack.isEmpty()) root = node;
                    else stack.peek().children.add(node);
                }
                event = parser.next();
            }
            if (root == null || !stack.isEmpty())
                throw new RuntimeException("نص XML غلط: مفيش جذر مقفول");
            return root;
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new RuntimeException("نص XML غلط: " + e.getMessage());
        }
    }

    private static String xmlEscape(String s) {
        return s.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;");
    }

    private static List<Object> xmlChildrenOf(Object value, int depth) {
        List<Object> out = new ArrayList<>();
        if (value instanceof Map) {
            for (Map.Entry<?, ?> e : ((Map<?, ?>) value).entrySet()) {
                Object v = e.getValue();
                out.add(xmlNodeMap(SahlRT.text(e.getKey()),
                        (v instanceof Map || v instanceof List)
                                ? "" : SahlRT.text(v),
                        new LinkedHashMap<>(), xmlChildrenOf(v, depth + 1)));
            }
        } else if (value instanceof List) {
            for (Object v : (List<?>) value)
                out.add(xmlNodeMap("عنصر",
                        (v instanceof Map || v instanceof List)
                                ? "" : SahlRT.text(v),
                        new LinkedHashMap<>(), xmlChildrenOf(v, depth + 1)));
        }
        return out;
    }

    @SuppressWarnings("unchecked")
    private static String xmlFromNode(Object nodeObj, int depth) {
        if (depth > 100)
            throw new RuntimeException("قاموس XML متداخل بعمق أكتر من 100 مستوى");
        if (!(nodeObj instanceof Map))
            throw new RuntimeException("الى_xml مستنية قاموس من حلل_xml أو "
                    + "{وسم: قيمة}");
        Map<String, Object> node = (Map<String, Object>) nodeObj;
        Object tagObj = node.containsKey("الوسم") ? node.get("الوسم")
                : node.get("tag");
        if (tagObj == null) {
            if (node.size() != 1)
                throw new RuntimeException("الى_xml: القاموس البسيط لازم "
                        + "يكون فيه مفتاح جذر واحد بس");
            Map.Entry<String, Object> entry =
                    node.entrySet().iterator().next();
            Object value = entry.getValue();
            if (value instanceof Map
                    && (((Map<?, ?>) value).containsKey("الوسم")
                            || ((Map<?, ?>) value).containsKey("tag")))
                return xmlFromNode(value, depth);
            node = xmlNodeMap(entry.getKey(),
                    (value instanceof Map || value instanceof List)
                            ? "" : SahlRT.text(value),
                    new LinkedHashMap<>(), xmlChildrenOf(value, depth));
            tagObj = entry.getKey();
        }
        String tag = SahlRT.text(tagObj);
        if (!tag.matches("^[A-Za-z_\\u0600-\\u06FF][\\w.\\-\\u0600-\\u06FF]*$"))
            throw new RuntimeException("اسم وسم XML غلط: «" + tag + "»");
        Object attrsObj = node.containsKey("الخصائص")
                ? node.get("الخصائص") : node.get("attrs");
        StringBuilder sb = new StringBuilder("<").append(tag);
        if (attrsObj instanceof Map) {
            for (Map.Entry<?, ?> e : ((Map<?, ?>) attrsObj).entrySet()) {
                String attrName = SahlRT.text(e.getKey());
                // أسماء الخصائص بتتحقق زي الوسم (موجة D): مفتاح
                // فيه مسافة/تنصيص كان بيحقن خصائص في الناتج
                if (!attrName.matches(
                        "^[A-Za-z_\\u0600-\\u06FF][\\w.\\-\\u0600-\\u06FF]*"
                        + "(:[\\w.\\-\\u0600-\\u06FF]+)?$"))
                    throw new RuntimeException(
                            "اسم خاصية XML غلط: «" + attrName + "»");
                sb.append(' ').append(attrName).append("=\"")
                        .append(xmlEscape(SahlRT.text(e.getValue()))
                                .replace("\"", "&quot;"))
                        .append('"');
            }
        } else if (attrsObj != null) {
            throw new RuntimeException("خصائص XML لازم تكون قاموس");
        }
        Object childrenObj = node.containsKey("الابناء")
                ? node.get("الابناء") : node.get("children");
        Object textObj = node.containsKey("النص")
                ? node.get("النص") : node.get("text");
        StringBuilder inner = new StringBuilder();
        if (textObj != null) inner.append(xmlEscape(SahlRT.text(textObj)));
        if (childrenObj instanceof List) {
            for (Object child : (List<?>) childrenObj)
                inner.append(xmlFromNode(child, depth + 1));
        } else if (childrenObj != null) {
            throw new RuntimeException("أبناء XML لازم يكونوا قائمة");
        }
        if (inner.length() == 0) return sb.append("/>").toString();
        return sb.append('>').append(inner).append("</").append(tag)
                .append('>').toString();
    }

    /** الى_xml(قاموس) */
    public static Object toXml(Object... a) {
        need(a, 1, 1, "الى_xml");
        return "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
                + xmlFromNode(a[0], 0);
    }

    /** اضغط_ملفات(اسم.zip، [ملفات]): حجم المضغوط بالبايت. */
    public static Object zipFiles(Object... a) {
        need(a, 2, 2, "اضغط_ملفات");
        String zipName = textArg(a, 0, "اضغط_ملفات");
        if (!(a[1] instanceof List) || ((List<?>) a[1]).isEmpty())
            throw new RuntimeException("الدالة «اضغط_ملفات» مستنية قائمة "
                    + "أسماء ملفات مش فاضية");
        java.io.File full = safeFile(zipName, "اضغط_ملفات");
        java.io.File parent = full.getParentFile();
        if (parent != null) parent.mkdirs();
        long total = 0;
        try (java.util.zip.ZipOutputStream zip =
                     new java.util.zip.ZipOutputStream(
                             new java.io.FileOutputStream(full))) {
            for (Object nameObj : (List<?>) a[1]) {
                if (!(nameObj instanceof String))
                    throw new RuntimeException("أسماء الملفات المضغوطة لازم "
                            + "تكون نصوص");
                String name = (String) nameObj;
                byte[] raw = readBytes(name, "اضغط_ملفات");
                total += raw.length;
                if (total > MAX_ZIP_TOTAL)
                    throw new RuntimeException("حجم الملفات المضغوطة أكبر "
                            + "من الحد 50MB");
                zip.putNextEntry(new java.util.zip.ZipEntry(
                        name.replace('\\', '/')));
                zip.write(raw);
                zip.closeEntry();
            }
        } catch (RuntimeException e) {
            full.delete();
            throw e;
        } catch (java.io.IOException e) {
            full.delete();
            throw new RuntimeException("مش قادر أنشئ المضغوط «" + zipName
                    + "»: " + e.getMessage());
        }
        return full.length();
    }

    private static java.util.zip.ZipFile openZip(String name, String fn) {
        java.io.File full = safeFile(name, fn);
        if (!full.isFile())
            throw new RuntimeException("الملف المضغوط «" + name + "» مش موجود");
        try {
            return new java.util.zip.ZipFile(full);
        } catch (java.io.IOException e) {
            throw new RuntimeException("«" + name + "» مش ملف ZIP سليم");
        }
    }

    /** قائمة_مضغوط(اسم.zip) */
    public static Object zipList(Object... a) {
        need(a, 1, 1, "قائمة_مضغوط");
        List<Object> out = new ArrayList<>();
        try (java.util.zip.ZipFile zip =
                     openZip(textArg(a, 0, "قائمة_مضغوط"), "قائمة_مضغوط")) {
            java.util.Enumeration<? extends java.util.zip.ZipEntry> entries =
                    zip.entries();
            while (entries.hasMoreElements()) {
                java.util.zip.ZipEntry entry = entries.nextElement();
                if (!entry.isDirectory()) out.add(entry.getName());
            }
        } catch (java.io.IOException e) {
            throw new RuntimeException("مش قادر أقرا المضغوط: "
                    + e.getMessage());
        }
        return out;
    }

    private static byte[] zipEntryBytes(java.util.zip.ZipFile zip,
                                        java.util.zip.ZipEntry entry) {
        try (InputStream in = zip.getInputStream(entry);
             ByteArrayOutputStream buf = new ByteArrayOutputStream()) {
            byte[] chunk = new byte[8192];
            int n;
            while ((n = in.read(chunk)) >= 0) buf.write(chunk, 0, n);
            return buf.toByteArray();
        } catch (java.io.IOException e) {
            throw new RuntimeException("مش قادر أقرا «" + entry.getName()
                    + "» من المضغوط: " + e.getMessage());
        }
    }

    /** اقرا_من_مضغوط(اسم.zip، ملف): نص أو base64 لو ثنائي. */
    public static Object zipRead(Object... a) {
        need(a, 2, 2, "اقرا_من_مضغوط");
        String zipName = textArg(a, 0, "اقرا_من_مضغوط");
        String entryName = textArg(a, 1, "اقرا_من_مضغوط");
        byte[] raw;
        try (java.util.zip.ZipFile zip = openZip(zipName, "اقرا_من_مضغوط")) {
            java.util.zip.ZipEntry entry = zip.getEntry(entryName);
            if (entry == null)
                throw new RuntimeException("مفيش «" + entryName
                        + "» جوه المضغوط «" + zipName + "»");
            if (entry.getSize() > MAX_FILE_BYTES)
                throw new RuntimeException("«" + entryName
                        + "» أكبر من الحد 20MB");
            raw = zipEntryBytes(zip, entry);
        } catch (java.io.IOException e) {
            throw new RuntimeException("مش قادر أقرا المضغوط: "
                    + e.getMessage());
        }
        try {
            return StandardCharsets.UTF_8.newDecoder()
                    .onMalformedInput(java.nio.charset.CodingErrorAction.REPORT)
                    .decode(java.nio.ByteBuffer.wrap(raw)).toString();
        } catch (java.nio.charset.CharacterCodingException e) {
            return Base64.getEncoder().encodeToString(raw);
        }
    }

    /** فك_ضغط(اسم.zip، مجلد?): قائمة المستخرج. zip-slip مرفوض. */
    public static Object unzipFiles(Object... a) {
        need(a, 1, 2, "فك_ضغط");
        String zipName = textArg(a, 0, "فك_ضغط");
        String dest = a.length > 1 ? textArg(a, 1, "فك_ضغط") : ".";
        safeFile(dest, "فك_ضغط");
        List<Object> written = new ArrayList<>();
        long total = 0;
        try (java.util.zip.ZipFile zip = openZip(zipName, "فك_ضغط")) {
            java.util.Enumeration<? extends java.util.zip.ZipEntry> entries =
                    zip.entries();
            while (entries.hasMoreElements()) {
                java.util.zip.ZipEntry entry = entries.nextElement();
                if (entry.isDirectory()) continue;
                total += Math.max(0, entry.getSize());
                if (total > MAX_ZIP_TOTAL)
                    throw new RuntimeException("حجم فك الضغط أكبر من الحد 50MB");
                String entryName = entry.getName().replace('\\', '/');
                if (entryName.startsWith("/") || entryName.startsWith("\\")
                        || java.util.Arrays.asList(entryName.split("/"))
                                .contains(".."))
                    throw new RuntimeException("مدخل مضغوط بيهرب بره مجلد "
                            + "الفك «" + entry.getName()
                            + "» — مرفوض (zip-slip)");
                String target = dest.equals(".") ? entry.getName()
                        : dest + "/" + entry.getName();
                safeFile(target, "فك_ضغط");  // يرفض الهروب والمطلق
                writeBytes(target, zipEntryBytes(zip, entry), "فك_ضغط",
                        false);
                written.add(target.replace('\\', '/'));
            }
        } catch (java.io.IOException e) {
            throw new RuntimeException("مش قادر أفك الضغط: " + e.getMessage());
        }
        return written;
    }

    /** بيانات_رسم(قيم، تسميات?): صفوف تسمية/قيمة/نسبة. */
    public static Object chartData(Object... a) {
        need(a, 1, 2, "بيانات_رسم");
        if (!(a[0] instanceof List) || ((List<?>) a[0]).isEmpty())
            throw new RuntimeException("بيانات_رسم مستنية قائمة قيم مش فاضية");
        List<?> values = (List<?>) a[0];
        List<?> labels = null;
        if (a.length > 1 && a[1] != null) {
            if (!(a[1] instanceof List)
                    || ((List<?>) a[1]).size() != values.size())
                throw new RuntimeException("تسميات الرسم لازم تكون قائمة "
                        + "بنفس عدد القيم (" + values.size() + ")");
            labels = (List<?>) a[1];
        }
        double total = 0;
        for (Object v : values) {
            if (!(v instanceof Number))
                throw new RuntimeException("قيم الرسم البياني لازم تكون أرقام");
            total += ((Number) v).doubleValue();
        }
        List<Object> out = new ArrayList<>();
        for (int i = 0; i < values.size(); i++) {
            double v = ((Number) values.get(i)).doubleValue();
            String label = labels != null ? SahlRT.text(labels.get(i))
                    : String.valueOf(i + 1);
            double pct = total == 0 ? 0
                    : Math.round(v / total * 1000.0) / 10.0;
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("تسمية", label); row.put("قيمة", norm(v));
            row.put("نسبة", norm(pct));
            row.put("label", label); row.put("value", norm(v));
            row.put("percent", norm(pct));
            out.add(row);
        }
        return out;
    }

    // ================= wave7: صور (Bitmap) =================

    private static String imageFormatOf(String name) {
        int dot = name.lastIndexOf('.');
        String ext = dot >= 0 ? name.substring(dot + 1).toLowerCase(Locale.US)
                : "";
        return ext.equals("jpg") ? "jpeg" : ext;
    }

    private static void checkImageSize(int w, int h) {
        if (w < 1 || w > 8000 || h < 1 || h > 8000)
            throw new RuntimeException("أبعاد الصورة لازم تكون من 1 لـ 8000، "
                    + "جالها " + w + "x" + h);
        if ((long) w * h > 40_000_000L)
            throw new RuntimeException("الصورة أكبر من حد 40 مليون بكسل");
    }

    private static android.graphics.Bitmap loadBitmap(String name, String fn) {
        java.io.File full = safeFile(name, fn);
        if (!full.isFile())
            throw new RuntimeException("الملف «" + name
                    + "» مش موجود في مجلد التطبيق");
        android.graphics.Bitmap bmp =
                android.graphics.BitmapFactory.decodeFile(full.getPath());
        if (bmp == null)
            throw new RuntimeException("«" + name
                    + "» مش صورة سليمة أو صيغتها مش مدعومة");
        checkImageSize(bmp.getWidth(), bmp.getHeight());
        return bmp;
    }

    private static void saveBitmap(String name,
                                   android.graphics.Bitmap bmp, String fn) {
        checkImageSize(bmp.getWidth(), bmp.getHeight());
        String fmt = imageFormatOf(name);
        android.graphics.Bitmap.CompressFormat format;
        if (fmt.equals("png")) format = android.graphics.Bitmap.CompressFormat.PNG;
        else if (fmt.equals("jpeg")) format = android.graphics.Bitmap.CompressFormat.JPEG;
        else if (fmt.equals("webp")) format = android.graphics.Bitmap.CompressFormat.WEBP;
        else throw new RuntimeException("صيغة حفظ صورة مش مدعومة «" + fmt
                + "» — png/jpg/webp");
        ByteArrayOutputStream buf = new ByteArrayOutputStream();
        if (!bmp.compress(format, 92, buf))
            throw new RuntimeException("مش قادر أحفظ الصورة «" + name + "»");
        writeBytes(name, buf.toByteArray(), fn, false);
    }

    private static Map<String, Object> imageSizeMap(int w, int h) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عرض", (long) w); out.put("طول", (long) h);
        out.put("width", (long) w); out.put("height", (long) h);
        return out;
    }

    /** معلومات_صورة(اسم) */
    public static Object imageInfo(Object... a) {
        need(a, 1, 1, "معلومات_صورة");
        String name = textArg(a, 0, "معلومات_صورة");
        java.io.File full = safeFile(name, "معلومات_صورة");
        if (!full.isFile())
            throw new RuntimeException("الملف «" + name
                    + "» مش موجود في مجلد التطبيق");
        android.graphics.BitmapFactory.Options opts =
                new android.graphics.BitmapFactory.Options();
        opts.inJustDecodeBounds = true;
        android.graphics.BitmapFactory.decodeFile(full.getPath(), opts);
        if (opts.outWidth <= 0 || opts.outHeight <= 0)
            throw new RuntimeException("«" + name
                    + "» مش صورة سليمة أو صيغتها مش مدعومة");
        checkImageSize(opts.outWidth, opts.outHeight);
        String fmt = opts.outMimeType == null ? imageFormatOf(name)
                : opts.outMimeType.replace("image/", "");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عرض", (long) opts.outWidth);
        out.put("طول", (long) opts.outHeight);
        out.put("صيغة", fmt); out.put("الحجم", full.length());
        out.put("width", (long) opts.outWidth);
        out.put("height", (long) opts.outHeight);
        out.put("format", fmt); out.put("size", full.length());
        return out;
    }

    /** غير_حجم_صورة(من، الى، عرض، طول) */
    public static Object resizeImage(Object... a) {
        need(a, 4, 4, "غير_حجم_صورة");
        int newW = intArg(a, 2, "غير_حجم_صورة");
        int newH = intArg(a, 3, "غير_حجم_صورة");
        checkImageSize(newW, newH);
        android.graphics.Bitmap src =
                loadBitmap(textArg(a, 0, "غير_حجم_صورة"), "غير_حجم_صورة");
        android.graphics.Bitmap out = android.graphics.Bitmap
                .createScaledBitmap(src, newW, newH, true);
        saveBitmap(textArg(a, 1, "غير_حجم_صورة"), out, "غير_حجم_صورة");
        return imageSizeMap(newW, newH);
    }

    /** صورة_مصغرة(من، الى، أقصى_بعد): بنفس النسبة. */
    public static Object thumbnailImage(Object... a) {
        need(a, 3, 3, "صورة_مصغرة");
        int maxDim = intArg(a, 2, "صورة_مصغرة");
        if (maxDim < 1)
            throw new RuntimeException("أقصى بعد للمصغرة لازم يكون موجب");
        android.graphics.Bitmap src =
                loadBitmap(textArg(a, 0, "صورة_مصغرة"), "صورة_مصغرة");
        double scale = Math.min(1.0,
                (double) maxDim / Math.max(src.getWidth(), src.getHeight()));
        int newW = Math.max(1, (int) Math.round(src.getWidth() * scale));
        int newH = Math.max(1, (int) Math.round(src.getHeight() * scale));
        android.graphics.Bitmap out = android.graphics.Bitmap
                .createScaledBitmap(src, newW, newH, true);
        saveBitmap(textArg(a, 1, "صورة_مصغرة"), out, "صورة_مصغرة");
        return imageSizeMap(newW, newH);
    }

    /** قص_صورة(من، الى، س، ص، عرض، طول) */
    public static Object cropImage(Object... a) {
        need(a, 6, 6, "قص_صورة");
        int x = intArg(a, 2, "قص_صورة");
        int y = intArg(a, 3, "قص_صورة");
        int cw = intArg(a, 4, "قص_صورة");
        int ch = intArg(a, 5, "قص_صورة");
        android.graphics.Bitmap src =
                loadBitmap(textArg(a, 0, "قص_صورة"), "قص_صورة");
        if (x < 0 || y < 0 || cw < 1 || ch < 1
                || x + cw > src.getWidth() || y + ch > src.getHeight())
            throw new RuntimeException("مستطيل القص (" + x + "," + y + ","
                    + cw + "x" + ch + ") بره الصورة " + src.getWidth()
                    + "x" + src.getHeight());
        android.graphics.Bitmap out = android.graphics.Bitmap
                .createBitmap(src, x, y, cw, ch);
        saveBitmap(textArg(a, 1, "قص_صورة"), out, "قص_صورة");
        return imageSizeMap(cw, ch);
    }

    /** دور_صورة(من، الى، درجات): مضاعفات 90. */
    public static Object rotateImage(Object... a) {
        need(a, 3, 3, "دور_صورة");
        int degrees = ((intArg(a, 2, "دور_صورة") % 360) + 360) % 360;
        if (degrees % 90 != 0)
            throw new RuntimeException("تدوير الصورة بمضاعفات 90 درجة بس "
                    + "(90/180/270)");
        android.graphics.Bitmap src =
                loadBitmap(textArg(a, 0, "دور_صورة"), "دور_صورة");
        android.graphics.Bitmap out = src;
        if (degrees != 0) {
            android.graphics.Matrix matrix = new android.graphics.Matrix();
            matrix.postRotate(degrees);
            out = android.graphics.Bitmap.createBitmap(src, 0, 0,
                    src.getWidth(), src.getHeight(), matrix, true);
        }
        saveBitmap(textArg(a, 1, "دور_صورة"), out, "دور_صورة");
        return imageSizeMap(out.getWidth(), out.getHeight());
    }

    // ================= wave7: PDF (PdfDocument) =================

    private static boolean hasArabic(String s) {
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c >= '\u0600' && c <= '\u06FF') return true;
        }
        return false;
    }

    private static List<String> wrapPdfLine(String text,
                                            android.graphics.Paint paint,
                                            float maxWidth) {
        List<String> out = new ArrayList<>();
        if (text.isEmpty()) { out.add(""); return out; }
        String current = "";
        for (String word : text.split(" ")) {
            String trial = current.isEmpty() ? word : current + " " + word;
            if (paint.measureText(trial) <= maxWidth || current.isEmpty())
                current = trial;
            else { out.add(current); current = word; }
        }
        if (!current.isEmpty()) out.add(current);
        return out;
    }

    /** انشئ_pdf(اسم.pdf، عنوان، سطور): PdfDocument، العربي بيترسم
     *  ويتشكل من أندرويد، صفحات A4 متعددة. يرجع حجم الملف. */
    public static Object createPdf(Object... a) {
        need(a, 3, 3, "انشئ_pdf");
        String name = textArg(a, 0, "انشئ_pdf");
        if (!name.toLowerCase(Locale.US).endsWith(".pdf"))
            throw new RuntimeException("اسم ملف PDF لازم ينتهي بـ .pdf، جاله «"
                    + name + "»");
        String title = textArg(a, 1, "انشئ_pdf");
        List<String> lines = new ArrayList<>();
        if (a[2] instanceof String) {
            for (String s : ((String) a[2]).split("\n", -1)) lines.add(s);
        } else if (a[2] instanceof List) {
            for (Object v : (List<?>) a[2]) lines.add(SahlRT.text(v));
        } else {
            throw new RuntimeException("الدالة «انشئ_pdf» مستنية نص أو "
                    + "قائمة سطور في القيمة رقم 3");
        }
        if (lines.size() > 10000)
            throw new RuntimeException("سطور PDF أكتر من الحد 10000 سطر");
        int pageW = 595, pageH = 842, margin = 48;
        android.graphics.Paint titlePaint = new android.graphics.Paint(
                android.graphics.Paint.ANTI_ALIAS_FLAG);
        titlePaint.setTextSize(22);
        titlePaint.setColor(0xFF256B57);
        android.graphics.Paint bodyPaint = new android.graphics.Paint(
                android.graphics.Paint.ANTI_ALIAS_FLAG);
        bodyPaint.setTextSize(13);
        bodyPaint.setColor(0xFF1B1B19);
        List<String> wrapped = new ArrayList<>();
        for (String line : lines)
            wrapped.addAll(wrapPdfLine(line, bodyPaint, pageW - 2 * margin));
        android.graphics.pdf.PdfDocument doc =
                new android.graphics.pdf.PdfDocument();
        try {
            int perPage = 38;
            int pages = Math.max(1,
                    (wrapped.size() + perPage - 1) / perPage);
            for (int p = 0; p < pages; p++) {
                android.graphics.pdf.PdfDocument.PageInfo info =
                        new android.graphics.pdf.PdfDocument.PageInfo
                                .Builder(pageW, pageH, p + 1).create();
                android.graphics.pdf.PdfDocument.Page page =
                        doc.startPage(info);
                android.graphics.Canvas canvas = page.getCanvas();
                float y = margin + 22;
                if (p == 0 && !title.isEmpty()) {
                    for (String part : wrapPdfLine(title, titlePaint,
                            pageW - 2 * margin)) {
                        drawPdfText(canvas, part, titlePaint, margin,
                                pageW, y);
                        y += 30;
                    }
                    y += 14;
                }
                int from = p * perPage;
                int to = Math.min(wrapped.size(), from + perPage);
                for (int i = from; i < to; i++) {
                    drawPdfText(canvas, wrapped.get(i), bodyPaint, margin,
                            pageW, y);
                    y += 19;
                }
                doc.finishPage(page);
            }
            ByteArrayOutputStream buf = new ByteArrayOutputStream();
            doc.writeTo(buf);
            byte[] data = buf.toByteArray();
            writeBytes(name, data, "انشئ_pdf", false);
            return (long) data.length;
        } catch (java.io.IOException e) {
            throw new RuntimeException("مش قادر أنشئ PDF «" + name + "»: "
                    + e.getMessage());
        } finally {
            doc.close();
        }
    }

    private static void drawPdfText(android.graphics.Canvas canvas,
                                    String text,
                                    android.graphics.Paint paint,
                                    int margin, int pageW, float y) {
        if (hasArabic(text)) {
            paint.setTextAlign(android.graphics.Paint.Align.RIGHT);
            canvas.drawText(text, pageW - margin, y, paint);
        } else {
            paint.setTextAlign(android.graphics.Paint.Align.LEFT);
            canvas.drawText(text, margin, y, paint);
        }
    }

    // ================= wave7: حقن تبعيات + مخزن حالة =================

    private static final class ServiceEntry {
        Object factory;
        boolean singleton;
        Object instance;
        boolean ready;
    }

    private static final Map<String, ServiceEntry> SERVICES =
            new LinkedHashMap<>();
    private static final List<String> RESOLVING = new ArrayList<>();

    private static boolean isCallable(Object v) {
        return v instanceof SahlRT.SahlFn;
    }

    /** سجل_خدمة(اسم، مصنع/قيمة، مفرد?) */
    public static Object registerService(Object... a) {
        need(a, 2, 3, "سجل_خدمة");
        String name = textArg(a, 0, "سجل_خدمة").trim();
        if (name.isEmpty())
            throw new RuntimeException("اسم الخدمة ماينفعش يكون فاضي");
        boolean singleton = true;
        if (a.length > 2) {
            if (a[2] instanceof Boolean) {
                singleton = (Boolean) a[2];
            } else if (a[2] instanceof Map) {
                Map<?, ?> opts = (Map<?, ?>) a[2];
                Object v = opts.containsKey("مفرد") ? opts.get("مفرد")
                        : opts.get("singleton");
                if (v != null) singleton = SahlRT.truthy(v);
            } else {
                throw new RuntimeException("خيارات سجل_خدمة: منطقي (مفرد؟) "
                        + "أو قاموس {\"مفرد\": صح}");
            }
        }
        ServiceEntry entry = new ServiceEntry();
        entry.factory = a[1];
        entry.singleton = singleton;
        SERVICES.put(name, entry);
        return true;
    }

    /** احصل_خدمة(اسم): المصنع بيتنفذ كسولاً، والمفرد مرة واحدة. */
    public static Object getService(Object... a) {
        need(a, 1, 1, "احصل_خدمة");
        String name = textArg(a, 0, "احصل_خدمة");
        ServiceEntry entry = SERVICES.get(name);
        if (entry == null) {
            List<String> known = new ArrayList<>(SERVICES.keySet());
            java.util.Collections.sort(known);
            throw new RuntimeException("خدمة «" + name + "» مش مسجلة — "
                    + "المسجل: " + (known.isEmpty() ? "مفيش خدمات مسجلة"
                            : String.join("، ", known)));
        }
        if (entry.singleton && entry.ready) return entry.instance;
        Object instance;
        if (isCallable(entry.factory)) {
            if (RESOLVING.contains(name)) {
                List<String> chain = new ArrayList<>(RESOLVING);
                chain.add(name);
                throw new RuntimeException("اعتماد دائري بين الخدمات: "
                        + String.join(" ← ", chain));
            }
            RESOLVING.add(name);
            try {
                instance = SahlRT.callFn(entry.factory);
            } finally {
                RESOLVING.remove(RESOLVING.size() - 1);
            }
        } else {
            instance = entry.factory;
        }
        if (entry.singleton) {
            entry.instance = instance;
            entry.ready = true;
        }
        return instance;
    }

    /** هل_خدمة(اسم) */
    public static Object hasService(Object... a) {
        need(a, 1, 1, "هل_خدمة");
        return SERVICES.containsKey(textArg(a, 0, "هل_خدمة"));
    }

    /** امسح_خدمة(اسم) */
    public static Object removeService(Object... a) {
        need(a, 1, 1, "امسح_خدمة");
        return SERVICES.remove(textArg(a, 0, "امسح_خدمة")) != null;
    }

    /** امسح_الخدمات() */
    public static Object clearServices(Object... a) {
        need(a, 0, 0, "امسح_الخدمات");
        SERVICES.clear();
        return true;
    }

    /** خدمات_مسجلة() */
    public static Object listServices(Object... a) {
        need(a, 0, 0, "خدمات_مسجلة");
        List<Object> out = new ArrayList<>(SERVICES.keySet());
        java.util.Collections.sort(out,
                (x, y) -> String.valueOf(x).compareTo(String.valueOf(y)));
        return out;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> asStore(Object value, String fn) {
        if (value instanceof Map
                && Boolean.TRUE.equals(((Map<?, ?>) value).get("__store")))
            return (Map<String, Object>) value;
        throw new RuntimeException("الدالة «" + fn
                + "» محتاجة مخزن من انشئ_مخزن(...)");
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> storeData(Map<String, Object> store) {
        return (Map<String, Object>) store.get("__data");
    }

    private static boolean sahlEqual(Object x, Object y) {
        if (x == null || y == null) return x == y;
        if (x instanceof Number && y instanceof Number)
            return ((Number) x).doubleValue() == ((Number) y).doubleValue();
        return x.equals(y);
    }

    @SuppressWarnings("unchecked")
    private static void notifyStore(Map<String, Object> store, String key,
                                    Object value) {
        Map<Object, Object> listeners =
                (Map<Object, Object>) store.get("__listeners");
        Map<String, Object> state = new LinkedHashMap<>(storeData(store));
        for (Object fn : new ArrayList<>(listeners.values()))
            SahlRT.callFn(fn, key, value, state);
    }

    /** انشئ_مخزن(حالة_ابتدائية?) */
    public static Object createStore(Object... a) {
        need(a, 0, 1, "انشئ_مخزن");
        Map<String, Object> initial = new LinkedHashMap<>();
        if (a.length > 0 && a[0] != null) {
            if (!(a[0] instanceof Map))
                throw new RuntimeException("انشئ_مخزن مستنية قاموس حالة ابتدائية");
            for (Map.Entry<?, ?> e : ((Map<?, ?>) a[0]).entrySet())
                initial.put(SahlRT.text(e.getKey()), e.getValue());
        }
        Map<String, Object> store = new LinkedHashMap<>();
        store.put("__store", true);
        store.put("__data", new LinkedHashMap<>(initial));
        store.put("__initial", initial);
        store.put("__listeners", new LinkedHashMap<>());
        store.put("__next", 1L);
        return store;
    }

    /** قيمة_مخزن(مخزن، مفتاح، افتراضي?) */
    public static Object storeGet(Object... a) {
        need(a, 2, 3, "قيمة_مخزن");
        Map<String, Object> data = storeData(asStore(a[0], "قيمة_مخزن"));
        String key = textArg(a, 1, "قيمة_مخزن");
        return data.containsKey(key) ? data.get(key)
                : (a.length > 2 ? a[2] : null);
    }

    /** عين_مخزن(مخزن، مفتاح، قيمة): إشعار عند التغير بس. */
    public static Object storeSet(Object... a) {
        need(a, 3, 3, "عين_مخزن");
        Map<String, Object> store = asStore(a[0], "عين_مخزن");
        String key = textArg(a, 1, "عين_مخزن");
        Map<String, Object> data = storeData(store);
        if (data.containsKey(key) && sahlEqual(data.get(key), a[2]))
            return a[2];
        data.put(key, a[2]);
        notifyStore(store, key, a[2]);
        return a[2];
    }

    /** حدث_مخزن(مخزن، قاموس) */
    public static Object storeUpdate(Object... a) {
        need(a, 2, 2, "حدث_مخزن");
        Map<String, Object> store = asStore(a[0], "حدث_مخزن");
        if (!(a[1] instanceof Map))
            throw new RuntimeException("حدث_مخزن مستنية قاموس تحديثات");
        for (Map.Entry<?, ?> e : ((Map<?, ?>) a[1]).entrySet())
            storeSet(store, SahlRT.text(e.getKey()), e.getValue());
        return new LinkedHashMap<>(storeData(store));
    }

    /** اشترك_مخزن(مخزن، دالة(مفتاح، قيمة، لقطة)): رقم اشتراك. */
    @SuppressWarnings("unchecked")
    public static Object storeSubscribe(Object... a) {
        need(a, 2, 2, "اشترك_مخزن");
        Map<String, Object> store = asStore(a[0], "اشترك_مخزن");
        if (!isCallable(a[1]))
            throw new RuntimeException("اشترك_مخزن محتاجة دالة: "
                    + "اشترك_مخزن(مخزن، دالة(مفتاح، قيمة، لقطة) { ... })");
        long id = ((Number) store.get("__next")).longValue();
        store.put("__next", id + 1);
        ((Map<Object, Object>) store.get("__listeners")).put(id, a[1]);
        return id;
    }

    /** الغ_اشتراك_مخزن(مخزن، رقم) */
    @SuppressWarnings("unchecked")
    public static Object storeUnsubscribe(Object... a) {
        need(a, 2, 2, "الغ_اشتراك_مخزن");
        Map<String, Object> store = asStore(a[0], "الغ_اشتراك_مخزن");
        Object key = a[1] instanceof Number
                ? ((Number) a[1]).longValue() : a[1];
        return ((Map<Object, Object>) store.get("__listeners"))
                .remove(key) != null;
    }

    /** حالة_مخزن(مخزن): نسخة من الحالة. */
    public static Object storeState(Object... a) {
        need(a, 1, 1, "حالة_مخزن");
        return new LinkedHashMap<>(storeData(asStore(a[0], "حالة_مخزن")));
    }

    /** صفر_مخزن(مخزن): رجوع للابتدائية + إشعار. */
    @SuppressWarnings("unchecked")
    public static Object storeReset(Object... a) {
        need(a, 1, 1, "صفر_مخزن");
        Map<String, Object> store = asStore(a[0], "صفر_مخزن");
        Map<String, Object> initial =
                (Map<String, Object>) store.get("__initial");
        store.put("__data", new LinkedHashMap<>(initial));
        Map<String, Object> state = new LinkedHashMap<>(initial);
        notifyStore(store, "*", state);
        return state;
    }

    // ================= wave8: نتيجة / اختبار / مناطق زمنية / تحقق =================

    // ---------- نتيجة نجاح/فشل ----------
    public static boolean isResultValue(Object v) {
        return v instanceof Map
                && Boolean.TRUE.equals(((Map<?, ?>) v).get("__result"));
    }

    private static Map<String, Object> makeResult(boolean ok, Object value,
                                                  Object error) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("__result", true);
        out.put("ناجح", ok);
        out.put("ok", ok);
        out.put("القيمة", ok ? value : null);
        out.put("value", ok ? value : null);
        out.put("الخطأ", ok ? null : error);
        out.put("error", ok ? null : error);
        return out;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> asResult(Object v, String name) {
        if (!isResultValue(v))
            throw new RuntimeException("الدالة «" + name
                    + "» مستنية نتيجة من نتيجة_نجاح/نتيجة_فشل، جالها «"
                    + SahlRT.text(v) + "»");
        return (Map<String, Object>) v;
    }

    public static Object resultOk(Object... a) {
        need(a, 0, 1, "نتيجة_نجاح");
        return makeResult(true, a.length > 0 ? a[0] : null, null);
    }

    public static Object resultErr(Object... a) {
        need(a, 1, 1, "نتيجة_فشل");
        return makeResult(false, null, a[0]);
    }

    public static Object resultIsOk(Object... a) {
        need(a, 1, 1, "هل_ناجحة");
        return Boolean.TRUE.equals(asResult(a[0], "هل_ناجحة").get("ناجح"));
    }

    public static Object resultIsErr(Object... a) {
        need(a, 1, 1, "هل_فاشلة");
        return !Boolean.TRUE.equals(asResult(a[0], "هل_فاشلة").get("ناجح"));
    }

    public static Object resultValue(Object... a) {
        need(a, 1, 2, "قيمة_نتيجة");
        Map<String, Object> r = asResult(a[0], "قيمة_نتيجة");
        if (Boolean.TRUE.equals(r.get("ناجح"))) return r.get("القيمة");
        return a.length > 1 ? a[1] : null;
    }

    public static Object resultError(Object... a) {
        need(a, 1, 1, "خطأ_نتيجة");
        Map<String, Object> r = asResult(a[0], "خطأ_نتيجة");
        return Boolean.TRUE.equals(r.get("ناجح")) ? null : r.get("الخطأ");
    }

    public static Object resultMap(Object... a) {
        need(a, 2, 2, "حول_نتيجة");
        Map<String, Object> r = asResult(a[0], "حول_نتيجة");
        if (!isCallable(a[1]))
            throw new RuntimeException("الدالة «حول_نتيجة» مستنية دالة في القيمة رقم 2");
        if (!Boolean.TRUE.equals(r.get("ناجح"))) return r;
        return makeResult(true, SahlRT.callFn(a[1], r.get("القيمة")), null);
    }

    public static Object resultBind(Object... a) {
        need(a, 2, 2, "اربط_نتيجة");
        Map<String, Object> r = asResult(a[0], "اربط_نتيجة");
        if (!isCallable(a[1]))
            throw new RuntimeException("الدالة «اربط_نتيجة» مستنية دالة في القيمة رقم 2");
        if (!Boolean.TRUE.equals(r.get("ناجح"))) return r;
        return asResult(SahlRT.callFn(a[1], r.get("القيمة")),
                "اربط_نتيجة (الدالة لازم ترجع نتيجة)");
    }

    public static Object resultOr(Object... a) {
        if (!isResultValue(a[0]))
            throw new RuntimeException("«نتيجة_او» مستنية نتيجة من نتيجة_نجاح/نتيجة_فشل");
        return resultIsOk(a[0]) == Boolean.TRUE
                ? ((Map<?, ?>) a[0]).get("القيمة") : a[1];
    }

    public static Object resultUnwrap(Object... a) {
        need(a, 1, 2, "فك_نتيجة");
        Map<String, Object> r = asResult(a[0], "فك_نتيجة");
        if (Boolean.TRUE.equals(r.get("ناجح"))) return r.get("القيمة");
        if (a.length > 1) throw new RuntimeException(textArg(a, 1, "فك_نتيجة"));
        throw new RuntimeException("نتيجة فاشلة: " + SahlRT.text(r.get("الخطأ")));
    }

    public static Object resultTry(Object... a) {
        need(a, 1, 1, "حاول_نتيجة");
        if (!isCallable(a[0]))
            throw new RuntimeException("الدالة «حاول_نتيجة» مستنية دالة في القيمة رقم 1");
        try {
            return makeResult(true, SahlRT.callFn(a[0]), null);
        } catch (RuntimeException e) {
            return makeResult(false, null,
                    e.getMessage() != null ? e.getMessage() : String.valueOf(e));
        }
    }

    // ---------- مناطق زمنية (java.time، أندرويد 8+) ----------
    private static final java.util.Map<String, String> TZ_ALIASES =
            new LinkedHashMap<>();
    static {
        TZ_ALIASES.put("القاهرة", "Africa/Cairo");
        TZ_ALIASES.put("مصر", "Africa/Cairo");
        TZ_ALIASES.put("الرياض", "Asia/Riyadh");
        TZ_ALIASES.put("السعودية", "Asia/Riyadh");
        TZ_ALIASES.put("دبي", "Asia/Dubai");
        TZ_ALIASES.put("الإمارات", "Asia/Dubai");
        TZ_ALIASES.put("الكويت", "Asia/Kuwait");
        TZ_ALIASES.put("الدوحة", "Asia/Qatar");
        TZ_ALIASES.put("قطر", "Asia/Qatar");
        TZ_ALIASES.put("بغداد", "Asia/Baghdad");
        TZ_ALIASES.put("العراق", "Asia/Baghdad");
        TZ_ALIASES.put("عمان", "Asia/Amman");
        TZ_ALIASES.put("الأردن", "Asia/Amman");
        TZ_ALIASES.put("بيروت", "Asia/Beirut");
        TZ_ALIASES.put("دمشق", "Asia/Damascus");
        TZ_ALIASES.put("القدس", "Asia/Jerusalem");
        TZ_ALIASES.put("الجزائر", "Africa/Algiers");
        TZ_ALIASES.put("المغرب", "Africa/Casablanca");
        TZ_ALIASES.put("تونس", "Africa/Tunis");
        TZ_ALIASES.put("لندن", "Europe/London");
        TZ_ALIASES.put("باريس", "Europe/Paris");
        TZ_ALIASES.put("برلين", "Europe/Berlin");
        TZ_ALIASES.put("نيويورك", "America/New_York");
        TZ_ALIASES.put("لوس_أنجلوس", "America/Los_Angeles");
        TZ_ALIASES.put("شيكاغو", "America/Chicago");
        TZ_ALIASES.put("طوكيو", "Asia/Tokyo");
        TZ_ALIASES.put("غرينتش", "UTC");
        TZ_ALIASES.put("عالمي", "UTC");
    }

    private static java.time.ZoneId resolveZone(String name) {
        if (name == null || name.trim().isEmpty())
            throw new RuntimeException("اسم المنطقة الزمنية لازم يكون نص مش فاضي "
                    + "(زي «Africa/Cairo» أو «القاهرة» أو «+02:00»)");
        String text = name.trim();
        if (text.equalsIgnoreCase("UTC") || text.equalsIgnoreCase("GMT")
                || text.equalsIgnoreCase("Z"))
            return java.time.ZoneOffset.UTC;
        String canonical = TZ_ALIASES.containsKey(text)
                ? TZ_ALIASES.get(text) : text;
        try {
            return java.time.ZoneId.of(canonical);
        } catch (Exception e) {
            throw new RuntimeException("منطقة زمنية مش معروفة «" + name
                    + "» — جرب اسم IANA زي «Africa/Cairo» أو عربي زي "
                    + "«القاهرة» أو فرق زي «+02:00» "
                    + "(مناطق_زمنية() بتوريك الشائع)");
        }
    }

    private static Map<String, Object> zoneDict(
            java.time.ZonedDateTime dt, String zoneName) {
        long minutes = dt.getOffset().getTotalSeconds() / 60L;
        String label = String.format(Locale.US, "%s%02d:%02d",
                minutes >= 0 ? "+" : "-",
                Math.abs(minutes) / 60, Math.abs(minutes) % 60);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("سنة", (long) dt.getYear());
        out.put("شهر", (long) dt.getMonthValue());
        out.put("يوم", (long) dt.getDayOfMonth());
        out.put("ساعة", (long) dt.getHour());
        out.put("دقيقة", (long) dt.getMinute());
        out.put("ثانية", (long) dt.getSecond());
        out.put("يوم_الاسبوع", (long) (dt.getDayOfWeek().getValue() - 1));
        out.put("المنطقة", zoneName);
        out.put("zone", zoneName);
        out.put("الفرق", label);
        out.put("offset", label);
        out.put("فرق_دقائق", minutes);
        out.put("offset_minutes", minutes);
        out.put("الاختصار", dt.format(
                java.time.format.DateTimeFormatter.ofPattern("z", Locale.US)));
        out.put("طابع", dt.toEpochSecond());
        out.put("year", (long) dt.getYear());
        out.put("month", (long) dt.getMonthValue());
        out.put("day", (long) dt.getDayOfMonth());
        out.put("hour", (long) dt.getHour());
        out.put("minute", (long) dt.getMinute());
        out.put("second", (long) dt.getSecond());
        return out;
    }

    public static Object currentTimezone(Object... a) {
        need(a, 0, 0, "منطقة_زمنية_الحالية");
        java.time.ZoneId zone = java.time.ZoneId.systemDefault();
        Map<String, Object> out = zoneDict(
                java.time.ZonedDateTime.now(zone), zone.getId());
        out.put("الاسم", zone.getId());
        out.put("name", zone.getId());
        return out;
    }

    public static Object timeInZone(Object... a) {
        need(a, 2, 2, "وقت_في_منطقة");
        double ts = numArg(a, 0, "وقت_في_منطقة");
        java.time.ZoneId zone = resolveZone(textArg(a, 1, "وقت_في_منطقة"));
        try {
            return zoneDict(java.time.Instant.ofEpochSecond((long) ts)
                    .atZone(zone), zone.getId());
        } catch (Exception e) {
            throw new RuntimeException("طابع زمني بره النطاق المعقول: " + ts);
        }
    }

    public static Object nowInZone(Object... a) {
        need(a, 1, 1, "الان_في_منطقة");
        java.time.ZoneId zone = resolveZone(textArg(a, 0, "الان_في_منطقة"));
        return zoneDict(java.time.ZonedDateTime.now(zone), zone.getId());
    }

    public static Object formatInZone(Object... a) {
        need(a, 2, 3, "نسق_في_منطقة");
        double ts = numArg(a, 0, "نسق_في_منطقة");
        java.time.ZoneId zone = resolveZone(textArg(a, 1, "نسق_في_منطقة"));
        String fmt = a.length > 2 ? textArg(a, 2, "نسق_في_منطقة")
                : "%Y-%m-%d %H:%M:%S";
        SimpleDateFormat sdf = new SimpleDateFormat(
                javaDatePattern(fmt), Locale.US);
        sdf.setTimeZone(java.util.TimeZone.getTimeZone(zone));
        return sdf.format(new Date((long) (ts * 1000)));
    }

    public static Object parseDateInZone(Object... a) {
        need(a, 2, 3, "حلل_تاريخ_في_منطقة");
        String text = textArg(a, 0, "حلل_تاريخ_في_منطقة").trim();
        java.time.ZoneId zone = resolveZone(
                textArg(a, 1, "حلل_تاريخ_في_منطقة"));
        String[] fmts = a.length > 2
                ? new String[]{textArg(a, 2, "حلل_تاريخ_في_منطقة")}
                : new String[]{"%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                        "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"};
        for (String fmt : fmts) {
            try {
                SimpleDateFormat sdf = new SimpleDateFormat(
                        javaDatePattern(fmt), Locale.US);
                sdf.setLenient(false);
                sdf.setTimeZone(java.util.TimeZone.getTimeZone(zone));
                java.text.ParsePosition pos = new java.text.ParsePosition(0);
                Date d = sdf.parse(text, pos);
                if (d != null && pos.getIndex() == text.length())
                    return d.getTime() / 1000L;
            } catch (Exception ignored) {
                // جرب الصيغة اللي بعدها
            }
        }
        throw new RuntimeException("مش قادر أحلل التاريخ «" + text
                + "» — جرب صيغة 2026-12-23 أو 2026-12-23 10:30");
    }

    public static Object zoneOffset(Object... a) {
        need(a, 1, 2, "فرق_منطقة");
        java.time.ZoneId zone = resolveZone(textArg(a, 0, "فرق_منطقة"));
        double ts = a.length > 1 ? numArg(a, 1, "فرق_منطقة")
                : System.currentTimeMillis() / 1000.0;
        try {
            return (long) (java.time.Instant.ofEpochSecond((long) ts)
                    .atZone(zone).getOffset().getTotalSeconds() / 60);
        } catch (Exception e) {
            throw new RuntimeException("طابع زمني بره النطاق المعقول: " + ts);
        }
    }

    public static Object timezones(Object... a) {
        need(a, 0, 0, "مناطق_زمنية");
        List<Object> out = new ArrayList<>();
        String[] zones = {"UTC", "Africa/Cairo", "Asia/Riyadh", "Asia/Dubai",
                "Asia/Kuwait", "Asia/Qatar", "Asia/Baghdad", "Asia/Amman",
                "Asia/Beirut", "Asia/Damascus", "Asia/Jerusalem",
                "Africa/Algiers", "Africa/Casablanca", "Africa/Tunis",
                "Europe/London", "Europe/Paris", "Europe/Berlin",
                "America/New_York", "America/Chicago",
                "America/Los_Angeles", "Asia/Tokyo", "Asia/Shanghai",
                "Australia/Sydney"};
        for (String z : zones) out.add(z);
        return out;
    }

    // ---------- اختبار: تأكد ----------
    private static long testPassed = 0;
    private static long testFailed = 0;
    private static final List<Object> testFailures = new ArrayList<>();

    private static Object assertFail(String msg) {
        throw new RuntimeException("تأكد فشل: " + msg);
    }

    public static Object assertTrue(Object... a) {
        need(a, 1, 2, "تأكد");
        if (!SahlRT.truthy(a[0]))
            return assertFail(a.length > 1 ? SahlRT.text(a[1])
                    : "كنت مستني شرط صح، جالي «" + SahlRT.text(a[0]) + "»");
        return true;
    }

    public static Object assertEqual(Object... a) {
        need(a, 2, 3, "تأكد_يساوي");
        if (!SahlRT.eq(a[0], a[1]))
            return assertFail(a.length > 2 ? SahlRT.text(a[2])
                    : "كنت مستني «" + SahlRT.text(a[1]) + "» بس جالي «"
                            + SahlRT.text(a[0]) + "»");
        return true;
    }

    public static Object assertNotEqual(Object... a) {
        need(a, 2, 3, "تأكد_مش_يساوي");
        if (SahlRT.eq(a[0], a[1]))
            return assertFail(a.length > 2 ? SahlRT.text(a[2])
                    : "«" + SahlRT.text(a[0]) + "» ماينفعش يساوي «"
                            + SahlRT.text(a[1]) + "»");
        return true;
    }

    public static Object assertClose(Object... a) {
        need(a, 2, 3, "تأكد_قريب");
        double actual = numArg(a, 0, "تأكد_قريب");
        double expected = numArg(a, 1, "تأكد_قريب");
        double tol = a.length > 2 ? numArg(a, 2, "تأكد_قريب") : 1e-9;
        if (tol < 0)
            throw new RuntimeException("سماحية «تأكد_قريب» ماينفعش تكون سالبة");
        if (Math.abs(actual - expected) > tol)
            return assertFail("كنت مستني «" + SahlRT.text(expected)
                    + "» ± " + SahlRT.text(tol) + " بس جالي «"
                    + SahlRT.text(actual) + "»");
        return true;
    }

    public static Object assertContains(Object... a) {
        need(a, 2, 3, "تأكد_يحتوي");
        boolean ok;
        if (a[0] instanceof String) {
            ok = a[1] instanceof String
                    && ((String) a[0]).contains((String) a[1]);
        } else if (a[0] instanceof List) {
            ok = false;
            for (Object x : (List<?>) a[0])
                if (SahlRT.eq(x, a[1])) { ok = true; break; }
        } else if (a[0] instanceof Map) {
            ok = ((Map<?, ?>) a[0]).containsKey(a[1]);
        } else {
            throw new RuntimeException(
                    "«تأكد_يحتوي» بتشتغل على نص أو قائمة أو قاموس");
        }
        if (!ok)
            return assertFail(a.length > 2 ? SahlRT.text(a[2])
                    : "«" + SahlRT.text(a[0]) + "» مش بيحتوي «"
                            + SahlRT.text(a[1]) + "»");
        return true;
    }

    public static Object assertThrows(Object... a) {
        need(a, 1, 2, "تأكد_يرمي");
        if (!isCallable(a[0]))
            throw new RuntimeException("الدالة «تأكد_يرمي» مستنية دالة في القيمة رقم 1");
        String needle = a.length > 1 ? textArg(a, 1, "تأكد_يرمي") : null;
        try {
            SahlRT.callFn(a[0]);
        } catch (RuntimeException e) {
            String text = e.getMessage() != null
                    ? e.getMessage() : String.valueOf(e);
            if (needle != null && !text.contains(needle))
                return assertFail("الخطأ «" + text + "» مش فيه «" + needle + "»");
            return text;
        }
        return assertFail("كنت مستني الدالة ترمي خطأ، بس خلصت عادي");
    }

    public static Object testCase(Object... a) {
        need(a, 2, 2, "اختبار");
        String name = textArg(a, 0, "اختبار");
        if (!isCallable(a[1]))
            throw new RuntimeException("الدالة «اختبار» مستنية دالة في القيمة رقم 2");
        try {
            SahlRT.callFn(a[1]);
            testPassed++;
            return true;
        } catch (RuntimeException e) {
            testFailed++;
            Map<String, Object> failure = new LinkedHashMap<>();
            String error = e.getMessage() != null
                    ? e.getMessage() : String.valueOf(e);
            failure.put("الاسم", name);
            failure.put("الخطأ", error);
            failure.put("name", name);
            failure.put("error", error);
            testFailures.add(failure);
            return false;
        }
    }

    public static Object testSummary(Object... a) {
        need(a, 0, 0, "ملخص_اختبارات");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("نجح", testPassed);
        out.put("فشل", testFailed);
        out.put("الكل", testPassed + testFailed);
        out.put("فاشلة", new ArrayList<>(testFailures));
        out.put("passed", testPassed);
        out.put("failed", testFailed);
        out.put("total", testPassed + testFailed);
        out.put("failures", new ArrayList<>(testFailures));
        return out;
    }

    public static Object resetTests(Object... a) {
        need(a, 0, 0, "صفر_اختبارات");
        testPassed = 0;
        testFailed = 0;
        testFailures.clear();
        return true;
    }

    // ---------- تحقق @تحقق (بيستخدمها المولد) ----------
    private static String ruleKey(String key) {
        switch (key) {
            case "أدنى": case "ادنى": case "min": case "الحد_الأدنى":
                return "min";
            case "أقصى": case "اقصى": case "max": case "الحد_الأقصى":
                return "max";
            case "طول_أدنى": case "طول_ادنى": case "min_length":
            case "minLength":
                return "min_length";
            case "طول_أقصى": case "طول_اقصى": case "max_length":
            case "maxLength":
                return "max_length";
            case "نمط": case "pattern": case "regex": return "pattern";
            case "مطلوب": case "required": return "required";
            case "بريد": case "email": return "email";
            case "رابط": case "url": return "url";
            case "ضمن": case "خيارات": case "choices": return "choices";
            case "رسالة": case "message": return "message";
            default: return null;
        }
    }

    /** تعليقات مقيّمة [{الاسم، القيم، مسماة}] -> قواعد موحدة. */
    @SuppressWarnings("unchecked")
    public static Map<String, Object> validationRules(Object annotations) {
        Map<String, Object> rules = new LinkedHashMap<>();
        if (!(annotations instanceof List)) return rules;
        for (Object entryObj : (List<?>) annotations) {
            if (!(entryObj instanceof Map)) continue;
            Map<String, Object> entry = (Map<String, Object>) entryObj;
            String name = SahlRT.text(entry.get("الاسم"));
            List<?> values = entry.get("القيم") instanceof List
                    ? (List<?>) entry.get("القيم") : new ArrayList<>();
            Map<?, ?> named = entry.get("مسماة") instanceof Map
                    ? (Map<?, ?>) entry.get("مسماة") : new LinkedHashMap<>();
            if (name.equals("تحقق") || name.equals("validate")
                    || name.equals("validation")) {
                if (values.size() > 2)
                    throw new RuntimeException("«@تحقق» بياخد قيمتين بالكتير "
                            + "(أدنى، أقصى) أو قواعد مسماة: "
                            + "@تحقق(أدنى=0، أقصى=120)");
                if (!values.isEmpty()) rules.put("min", values.get(0));
                if (values.size() > 1) rules.put("max", values.get(1));
                for (Map.Entry<?, ?> e : named.entrySet()) {
                    String canon = ruleKey(String.valueOf(e.getKey()));
                    if (canon == null)
                        throw new RuntimeException("قاعدة تحقق مش معروفة «"
                                + e.getKey() + "» — المتاح: أدنى، أقصى، "
                                + "طول_أدنى، طول_أقصى، نمط، مطلوب، بريد، "
                                + "رابط، ضمن، رسالة");
                    rules.put(canon, e.getValue());
                }
            } else if (ruleKey(name) != null) {
                String canon = ruleKey(name);
                if (canon.equals("required") || canon.equals("email")
                        || canon.equals("url")) {
                    rules.put(canon, values.isEmpty() ? true : values.get(0));
                } else {
                    if (values.size() != 1)
                        throw new RuntimeException("«@" + name
                                + "» بياخد قيمة واحدة: @" + name + "(قيمة)");
                    rules.put(canon, values.get(0));
                }
                for (Map.Entry<?, ?> e : named.entrySet()) {
                    if (String.valueOf(e.getKey()).equals("رسالة")
                            || String.valueOf(e.getKey()).equals("message")) {
                        rules.put("message", e.getValue());
                    } else {
                        throw new RuntimeException("«@" + name
                                + "» مابياخدش «" + e.getKey()
                                + "» — استخدم @تحقق للقواعد المسماة");
                    }
                }
            }
        }
        checkRules(rules);
        return rules;
    }

    private static double ruleNum(Map<String, Object> rules, String key) {
        Object v = rules.get(key);
        if (!(v instanceof Number) || v instanceof Boolean)
            throw new RuntimeException("قاعدة «" + key + "» لازم تكون رقم");
        return ((Number) v).doubleValue();
    }

    private static void checkRules(Map<String, Object> rules) {
        if (rules.containsKey("min")) ruleNum(rules, "min");
        if (rules.containsKey("max")) ruleNum(rules, "max");
        if (rules.containsKey("min") && rules.containsKey("max")
                && ruleNum(rules, "min") > ruleNum(rules, "max"))
            throw new RuntimeException("قاعدة التحقق: الأدنى أكبر من الأقصى");
        for (String key : new String[]{"min_length", "max_length"}) {
            if (rules.containsKey(key)) {
                double v = ruleNum(rules, key);
                if (v != Math.floor(v) || v < 0)
                    throw new RuntimeException("قاعدة «" + key
                            + "» لازم تكون رقم صحيح صفر أو أكتر");
            }
        }
        if (rules.containsKey("min_length")
                && rules.containsKey("max_length")
                && ruleNum(rules, "min_length")
                        > ruleNum(rules, "max_length"))
            throw new RuntimeException(
                    "قاعدة التحقق: طول_أدنى أكبر من طول_أقصى");
        if (rules.containsKey("pattern")) {
            if (!(rules.get("pattern") instanceof String))
                throw new RuntimeException("قاعدة «نمط» لازم تكون نص تعبير نمطي");
            try {
                Pattern.compile((String) rules.get("pattern"));
            } catch (PatternSyntaxException e) {
                throw new RuntimeException("نمط تحقق غلط «"
                        + rules.get("pattern") + "»: " + e.getDescription());
            }
        }
        if (rules.containsKey("choices")
                && !(rules.get("choices") instanceof List))
            throw new RuntimeException("قاعدة «ضمن» لازم تكون قائمة قيم مسموحة");
        if (rules.containsKey("message")
                && !(rules.get("message") instanceof String))
            throw new RuntimeException("قاعدة «رسالة» لازم تكون نص");
    }

    /** أخطاء تحقق قيمة ضد تعليقاتها (قائمة فاضية = صالح). */
    public static List<Object> validationErrors(Object value, String field,
                                                Object annotations) {
        Map<String, Object> rules = validationRules(annotations);
        List<Object> errors = new ArrayList<>();
        if (rules.isEmpty()) return errors;
        String custom = rules.get("message") instanceof String
                ? (String) rules.get("message") : null;
        java.util.function.Consumer<String> fail = msg -> errors.add(
                custom != null ? custom : "«" + field + "» " + msg);
        boolean required = SahlRT.truthy(rules.get("required"));
        if (value == null
                || (required && value instanceof String
                        && ((String) value).trim().isEmpty())) {
            if (required) fail.accept("مطلوب وماينفعش يكون فاضي");
            return errors;
        }
        if (rules.containsKey("min") || rules.containsKey("max")) {
            if (!(value instanceof Number) || value instanceof Boolean) {
                fail.accept("لازم يكون رقم عشان يتحقق من الحدود، جاله «"
                        + SahlRT.text(value) + "»");
            } else {
                double v = ((Number) value).doubleValue();
                if (rules.containsKey("min") && v < ruleNum(rules, "min"))
                    fail.accept("لازم يكون " + SahlRT.text(rules.get("min"))
                            + " أو أكتر، جاله " + SahlRT.text(value));
                if (rules.containsKey("max") && v > ruleNum(rules, "max"))
                    fail.accept("لازم يكون " + SahlRT.text(rules.get("max"))
                            + " أو أقل، جاله " + SahlRT.text(value));
            }
        }
        if (rules.containsKey("min_length")
                || rules.containsKey("max_length")) {
            long n = -1;
            if (value instanceof String)
                n = ((String) value).codePointCount(
                        0, ((String) value).length());
            else if (value instanceof List) n = ((List<?>) value).size();
            else if (value instanceof Map) n = ((Map<?, ?>) value).size();
            if (n < 0) {
                fail.accept("لازم يكون نص أو قائمة أو قاموس عشان يتحقق من طوله");
            } else {
                if (rules.containsKey("min_length")
                        && n < ruleNum(rules, "min_length"))
                    fail.accept("طوله لازم يكون "
                            + (long) ruleNum(rules, "min_length")
                            + " على الأقل، جاله " + n);
                if (rules.containsKey("max_length")
                        && n > ruleNum(rules, "max_length"))
                    fail.accept("طوله لازم يكون "
                            + (long) ruleNum(rules, "max_length")
                            + " على الأكثر، جاله " + n);
            }
        }
        if (rules.containsKey("pattern")) {
            String pattern = (String) rules.get("pattern");
            if (!(value instanceof String)
                    || !Pattern.compile(pattern)
                            .matcher((String) value).matches())
                fail.accept("لازم يطابق النمط «" + pattern + "»، جاله «"
                        + SahlRT.text(value) + "»");
        }
        if (SahlRT.truthy(rules.get("email"))) {
            if (!(value instanceof String) || !Pattern
                    .compile("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$")
                    .matcher((String) value).matches())
                fail.accept("لازم يكون بريد إلكتروني سليم، جاله «"
                        + SahlRT.text(value) + "»");
        }
        if (SahlRT.truthy(rules.get("url"))) {
            if (!(value instanceof String) || !Pattern
                    .compile("^https?://[^\\s/]+(\\.[^\\s/]+)+(:\\d+)?(/\\S*)?$")
                    .matcher((String) value).matches())
                fail.accept("لازم يكون رابط https سليم، جاله «"
                        + SahlRT.text(value) + "»");
        }
        if (rules.containsKey("choices")) {
            List<?> choices = (List<?>) rules.get("choices");
            boolean ok = false;
            for (Object c : choices)
                if (SahlRT.eq(value, c)) { ok = true; break; }
            if (!ok) {
                StringBuilder allowed = new StringBuilder();
                for (Object c : choices) {
                    if (allowed.length() > 0) allowed.append("، ");
                    allowed.append(SahlRT.text(c));
                }
                fail.accept("لازم يكون واحد من (" + allowed + ")، جاله «"
                        + SahlRT.text(value) + "»");
            }
        }
        return errors;
    }

    /** فرض تعليقات التحقق: يرجع القيمة أو يرمي. */
    public static Object validateValue(Object value, String field,
                                       Object annotations) {
        List<Object> errors = validationErrors(value, field, annotations);
        if (!errors.isEmpty()) {
            StringBuilder sb = new StringBuilder("تحقق فشل: ");
            for (int i = 0; i < errors.size(); i++) {
                if (i > 0) sb.append("؛ ");
                sb.append(errors.get(i));
            }
            throw new RuntimeException(sb.toString());
        }
        return value;
    }
}
