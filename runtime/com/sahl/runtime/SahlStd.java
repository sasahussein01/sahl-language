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
            Object v = p.value();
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
        Object value() {
            ws();
            char c = peek();
            if (c == '{') return object();
            if (c == '[') return array();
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
        Map<String, Object> object() {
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
                out.put(key, value());
                ws();
                char c = peek();
                if (c == ',') { pos++; continue; }
                if (c == '}') { pos++; return out; }
                throw new IllegalArgumentException("مستني «,» أو «}» عند " + pos);
            }
        }
        List<Object> array() {
            List<Object> out = new ArrayList<>();
            pos++; ws();
            if (!atEnd() && s.charAt(pos) == ']') { pos++; return out; }
            while (true) {
                out.add(value());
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
            int start = pos;
            if (!atEnd() && s.charAt(pos) == '-') pos++;
            while (!atEnd() && Character.isDigit(s.charAt(pos))) pos++;
            boolean real = false;
            if (!atEnd() && s.charAt(pos) == '.') {
                real = true; pos++;
                while (!atEnd() && Character.isDigit(s.charAt(pos))) pos++;
            }
            if (!atEnd() && (s.charAt(pos) == 'e' || s.charAt(pos) == 'E')) {
                real = true; pos++;
                if (!atEnd() && (s.charAt(pos) == '+'
                        || s.charAt(pos) == '-')) pos++;
                while (!atEnd() && Character.isDigit(s.charAt(pos))) pos++;
            }
            String tok = s.substring(start, pos);
            try {
                if (real) return Double.parseDouble(tok);
                return Long.parseLong(tok);
            } catch (NumberFormatException e) {
                try { return Double.parseDouble(tok); }
                catch (NumberFormatException e2) {
                    throw new IllegalArgumentException(
                            "رقم غلط «" + tok + "» عند " + start);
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
        if (v instanceof Map) {
            Map<?, ?> map = (Map<?, ?>) v;
            if (map.isEmpty()) { sb.append("{}"); return; }
            sb.append('{');
            boolean first = true;
            for (Map.Entry<?, ?> e : map.entrySet()) {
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

    private static Pattern compileArg(Object[] a, int i, String name) {
        String pattern = textArg(a, i, name);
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
}
