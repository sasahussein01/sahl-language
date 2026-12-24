package com.sahl.runtime;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.Comparator;
import java.util.Date;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TimeZone;
import java.util.TreeSet;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import javax.crypto.Mac;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * موجة 16 في سهل: عمق بيانات وشبكة — ملفات مفصلة، JSON
 * (جميل/مضغوط/مرتب/دمج/فرق)، HTTP بخيارات وكوكيز، تواريخ
 * نسبية وأيام عمل مصرية، تعبيرات بأعلام ومجموعات مسماة،
 * HMAC/PBKDF2/base64url، قاعدة جداول محلية بمعاملات، سجل
 * بمستويات، وتأكيدات اختبار وجاسوس نداءات.
 * مرآة sahl_lang/wave16_data.py بنفس الدلالات والأخطاء العربية.
 * حدود: طلب الشبكة حاجب (خيط خلفي داخلي + انتظار)، وقاعدة
 * الجداول ملف JSON عملية واحدة — مش SQL/SQLite (لها بدائلها
 * الموجودة)، ومؤشرات التعبيرات بوحدات UTF-16.
 */
public final class SahlWave16Data {
    private SahlWave16Data() {}

    private static final long MAX_FILE_BYTES = 20L * 1024 * 1024;
    private static File filesDirOverride;

    /** يتحقن من MainActivity: getFilesDir بالانعكاس عشان الصنف
     *  يتصرف لوحده بره أندرويد (اختبارات JVM). */
    public static void init(Object context) {
        try {
            Object dir = context.getClass()
                    .getMethod("getFilesDir").invoke(context);
            if (dir instanceof File) filesDirOverride = (File) dir;
        } catch (Exception ignored) {
            // بره أندرويد: بنقع على الخاصية/المجلد الحالي
        }
    }

    // ---------- مساعدات ----------
    private static String text(Object v) {
        if (v == null) return "";
        if (v instanceof Boolean) return (Boolean) v ? "صح" : "غلط";
        if (v instanceof Double) {
            double d = (Double) v;
            if (d == Math.floor(d) && Math.abs(d) < 9e15)
                return String.valueOf((long) d);
        }
        return String.valueOf(v);
    }

    private static RuntimeException err(String msg) {
        return new RuntimeException(msg);
    }

    private static String needText(Object v, String name) {
        if (!(v instanceof String))
            throw err("«" + name + "» بتاخد نص، جالها «" + text(v) + "»");
        return (String) v;
    }

    @SuppressWarnings("unchecked")
    private static List<Object> needList(Object v, String name) {
        if (!(v instanceof List))
            throw err("«" + name + "» بتاخد قائمة، جالها «" + text(v) + "»");
        return (List<Object>) v;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> needDict(Object v, String name) {
        if (!(v instanceof Map))
            throw err("«" + name + "» بتاخد قاموس، جالها «" + text(v) + "»");
        return (Map<String, Object>) v;
    }

    private static double needNum(Object v, String name) {
        if (!(v instanceof Number) || v instanceof Boolean)
            throw err("«" + name + "» بتاخد رقم، جالها «" + text(v) + "»");
        return ((Number) v).doubleValue();
    }

    private static long needInt(Object v, String name, long lo, long hi) {
        double n = needNum(v, name);
        if (n != Math.floor(n))
            throw err("«" + name + "» بتاخد عدد صحيح، جالها " + text(v));
        long r = (long) n;
        if (r < lo)
            throw err("«" + name + "» لازم تكون " + lo + " أو أكتر، جالها " + r);
        if (r > hi)
            throw err("«" + name + "» لازم تكون " + hi + " أو أقل، جالها " + r);
        return r;
    }

    private static Object arg(Object[] a, int i) {
        return i < a.length ? a[i] : null;
    }

    private static Object deepCopy(Object v) {
        if (v instanceof Map) {
            Map<String, Object> out = new LinkedHashMap<>();
            for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet())
                out.put(String.valueOf(e.getKey()), deepCopy(e.getValue()));
            return out;
        }
        if (v instanceof List) {
            List<Object> out = new ArrayList<>();
            for (Object x : (List<?>) v) out.add(deepCopy(x));
            return out;
        }
        if (v instanceof java.util.Set) {
            java.util.Set<Object> out = new java.util.LinkedHashSet<>();
            for (Object x : (java.util.Set<?>) v) out.add(deepCopy(x));
            return out;
        }
        return v;
    }

    public static Object deepEqual(Object... a) {
        return deepEq(a[0], a[1]);
    }

    private static boolean deepEq(Object x, Object y) {
        if (x instanceof Boolean || y instanceof Boolean) return x == y;
        if (x instanceof Number && y instanceof Number)
            return ((Number) x).doubleValue()
                    == ((Number) y).doubleValue();
        if (x == null || y == null) return x == y;
        if (x instanceof Map && y instanceof Map) {
            Map<?, ?> mx = (Map<?, ?>) x, my = (Map<?, ?>) y;
            if (!mx.keySet().equals(my.keySet())) return false;
            for (Object k : mx.keySet())
                if (!deepEq(mx.get(k), my.get(k))) return false;
            return true;
        }
        if (x instanceof List && y instanceof List) {
            List<?> lx = (List<?>) x, ly = (List<?>) y;
            if (lx.size() != ly.size()) return false;
            for (int i = 0; i < lx.size(); i++)
                if (!deepEq(lx.get(i), ly.get(i))) return false;
            return true;
        }
        if (x instanceof java.util.Set && y instanceof java.util.Set) {
            java.util.Set<?> sx = (java.util.Set<?>) x;
            java.util.Set<?> sy = (java.util.Set<?>) y;
            if (sx.size() != sy.size()) return false;
            for (Object e : sx) {
                boolean found = false;
                for (Object f : sy) if (deepEq(e, f)) { found = true; break; }
                if (!found) return false;
            }
            return true;
        }
        if (x instanceof Map || y instanceof Map
                || x instanceof List || y instanceof List
                || x instanceof java.util.Set
                || y instanceof java.util.Set) return false;
        return x.equals(y);
    }

    // ---------- JSON: كتابة ----------
    private static String jsonNumber(Number v) {
        if (v instanceof Double || v instanceof Float) {
            double d = v.doubleValue();
            if (Double.isNaN(d) || Double.isInfinite(d))
                throw err("رقم مش صالح في جيسون (لانهاية/NaN)");
            if (d == Math.floor(d) && Math.abs(d) < 1e15)
                return (long) d + ".0";
            return Double.toString(d);
        }
        return String.valueOf(v.longValue());
    }

    private static String jsonEscape(String s) {
        StringBuilder out = new StringBuilder("\"");
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            switch (ch) {
                case '"': out.append("\\\""); break;
                case '\\': out.append("\\\\"); break;
                case '\n': out.append("\\n"); break;
                case '\r': out.append("\\r"); break;
                case '\t': out.append("\\t"); break;
                case '\b': out.append("\\b"); break;
                case '\f': out.append("\\f"); break;
                default:
                    if (ch < 0x20)
                        out.append(String.format("\\u%04x", (int) ch));
                    else out.append(ch);
            }
        }
        return out.append('"').toString();
    }

    private static String jsonWrite(Object v, int indent,
                                    boolean sorted, int level) {
        if (v == null) return "null";
        if (v instanceof Boolean) return (Boolean) v ? "true" : "false";
        if (v instanceof Number) return jsonNumber((Number) v);
        if (v instanceof String) return jsonEscape((String) v);
        String pad = indent > 0 ? repeat(" ", indent * (level + 1)) : "";
        String closePad = indent > 0 ? repeat(" ", indent * level) : "";
        if (v instanceof List) {
            List<?> list = (List<?>) v;
            if (list.isEmpty()) return "[]";
            List<String> items = new ArrayList<>();
            for (Object x : list)
                items.add(jsonWrite(x, indent, sorted, level + 1));
            if (indent > 0)
                return "[\n" + pad + join(items, ",\n" + pad)
                        + "\n" + closePad + "]";
            return "[" + join(items, ",") + "]";
        }
        if (v instanceof Map) {
            Map<?, ?> map = (Map<?, ?>) v;
            if (map.isEmpty()) return "{}";
            List<String> keys = new ArrayList<>();
            for (Object k : map.keySet()) keys.add(text(k));
            if (sorted) Collections.sort(keys);
            List<String> items = new ArrayList<>();
            for (String k : keys)
                items.add(jsonEscape(k) + (indent > 0 ? ": " : ":")
                        + jsonWrite(map.get(k), indent, sorted, level + 1));
            if (indent > 0)
                return "{\n" + pad + join(items, ",\n" + pad)
                        + "\n" + closePad + "}";
            return "{" + join(items, ",") + "}";
        }
        throw err("قيمة مش قابلة للتحويل لجيسون: «" + text(v) + "»");
    }

    private static String repeat(String s, int n) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < n; i++) b.append(s);
        return b.toString();
    }

    private static String join(List<String> items, String sep) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < items.size(); i++) {
            if (i > 0) b.append(sep);
            b.append(items.get(i));
        }
        return b.toString();
    }

    public static Object jsonPretty(Object... a) {
        long indent = a.length > 1 && a[1] != null
                ? needInt(a[1], "جيسون_جميل", 0, 8) : 2;
        return jsonWrite(a[0], (int) indent, false, 0);
    }

    public static Object jsonCompact(Object... a) {
        return jsonWrite(a[0], 0, false, 0);
    }

    public static Object jsonSorted(Object... a) {
        return jsonWrite(a[0], 0, true, 0);
    }

    public static Object jsonMerge(Object... a) {
        return merge(a[0], a[1]);
    }

    private static Object merge(Object x, Object y) {
        if (x instanceof Map && y instanceof Map) {
            Map<String, Object> out = new LinkedHashMap<>();
            for (Map.Entry<?, ?> e : ((Map<?, ?>) x).entrySet())
                out.put(String.valueOf(e.getKey()), deepCopy(e.getValue()));
            for (Map.Entry<?, ?> e : ((Map<?, ?>) y).entrySet()) {
                String k = String.valueOf(e.getKey());
                out.put(k, out.containsKey(k)
                        ? merge(out.get(k), e.getValue())
                        : deepCopy(e.getValue()));
            }
            return out;
        }
        return deepCopy(y);
    }

    public static Object jsonDiff(Object... a) {
        List<Object> out = new ArrayList<>();
        diff(a[0], a[1], "$", out);
        return out;
    }

    private static Map<String, Object> diffEntry(String path, String kind,
                                                 Object before, Object after) {
        Map<String, Object> e = new LinkedHashMap<>();
        e.put("مسار", path);
        e.put("نوع", kind);
        e.put("قبل", deepCopy(before));
        e.put("بعد", deepCopy(after));
        return e;
    }

    private static void diff(Object x, Object y, String path,
                             List<Object> out) {
        if (deepEq(x, y)) return;
        if (x instanceof Map && y instanceof Map) {
            Map<?, ?> mx = (Map<?, ?>) x, my = (Map<?, ?>) y;
            TreeSet<String> keys = new TreeSet<>();
            for (Object k : mx.keySet()) keys.add(text(k));
            for (Object k : my.keySet()) keys.add(text(k));
            for (String k : keys) {
                String p = path + "." + k;
                if (!mx.containsKey(k))
                    out.add(diffEntry(p, "أضيف", null, my.get(k)));
                else if (!my.containsKey(k))
                    out.add(diffEntry(p, "حذف", mx.get(k), null));
                else diff(mx.get(k), my.get(k), p, out);
            }
            return;
        }
        if (x instanceof List && y instanceof List) {
            List<?> lx = (List<?>) x, ly = (List<?>) y;
            int n = Math.max(lx.size(), ly.size());
            for (int i = 0; i < n; i++) {
                String p = path + "[" + i + "]";
                if (i >= lx.size())
                    out.add(diffEntry(p, "أضيف", null, ly.get(i)));
                else if (i >= ly.size())
                    out.add(diffEntry(p, "حذف", lx.get(i), null));
                else diff(lx.get(i), ly.get(i), p, out);
            }
            return;
        }
        out.add(diffEntry(path, "تغير", x, y));
    }

    // ---------- JSON: تحليل ----------
    private static final class JsonParser {
        private final String s;
        private int pos;
        JsonParser(String s) { this.s = s; }

        Object parse() {
            Object v = value();
            ws();
            if (pos != s.length()) throw err("زيادة بعد نهاية جيسون");
            return v;
        }

        private void ws() {
            while (pos < s.length()
                    && " \t\n\r".indexOf(s.charAt(pos)) >= 0) pos++;
        }

        private Object value() {
            ws();
            if (pos >= s.length()) throw err("نهاية مفاجئة");
            char ch = s.charAt(pos);
            if (ch == '{') return object();
            if (ch == '[') return array();
            if (ch == '"') return string();
            if (s.startsWith("true", pos)) { pos += 4; return Boolean.TRUE; }
            if (s.startsWith("false", pos)) { pos += 5; return Boolean.FALSE; }
            if (s.startsWith("null", pos)) { pos += 4; return null; }
            return number();
        }

        private Map<String, Object> object() {
            Map<String, Object> out = new LinkedHashMap<>();
            pos++;
            ws();
            if (pos < s.length() && s.charAt(pos) == '}') {
                pos++;
                return out;
            }
            while (true) {
                ws();
                String key = string();
                ws();
                if (pos >= s.length() || s.charAt(pos) != ':')
                    throw err("مستني «:» في قاموس جيسون");
                pos++;
                out.put(key, value());
                ws();
                if (pos < s.length() && s.charAt(pos) == ',') {
                    pos++;
                    continue;
                }
                if (pos < s.length() && s.charAt(pos) == '}') {
                    pos++;
                    return out;
                }
                throw err("مستني «,» أو «}» في قاموس جيسون");
            }
        }

        private List<Object> array() {
            List<Object> out = new ArrayList<>();
            pos++;
            ws();
            if (pos < s.length() && s.charAt(pos) == ']') {
                pos++;
                return out;
            }
            while (true) {
                out.add(value());
                ws();
                if (pos < s.length() && s.charAt(pos) == ',') {
                    pos++;
                    continue;
                }
                if (pos < s.length() && s.charAt(pos) == ']') {
                    pos++;
                    return out;
                }
                throw err("مستني «,» أو «]» في قائمة جيسون");
            }
        }

        private String string() {
            if (pos >= s.length() || s.charAt(pos) != '"')
                throw err("مستني نص جيسون");
            pos++;
            StringBuilder out = new StringBuilder();
            while (pos < s.length()) {
                char ch = s.charAt(pos++);
                if (ch == '"') return out.toString();
                if (ch == '\\') {
                    if (pos >= s.length()) break;
                    char e = s.charAt(pos++);
                    switch (e) {
                        case '"': out.append('"'); break;
                        case '\\': out.append('\\'); break;
                        case '/': out.append('/'); break;
                        case 'b': out.append('\b'); break;
                        case 'f': out.append('\f'); break;
                        case 'n': out.append('\n'); break;
                        case 'r': out.append('\r'); break;
                        case 't': out.append('\t'); break;
                        case 'u':
                            if (pos + 4 > s.length())
                                throw err("هروب يونيكود ناقص");
                            int code = Integer.parseInt(
                                    s.substring(pos, pos + 4), 16);
                            pos += 4;
                            // زوج بديل (surrogate pair)
                            if (Character.isHighSurrogate((char) code)
                                    && pos + 6 <= s.length()
                                    && s.startsWith("\\u", pos)) {
                                int low = Integer.parseInt(
                                        s.substring(pos + 2, pos + 6), 16);
                                if (Character.isLowSurrogate((char) low)) {
                                    out.append((char) code).append((char) low);
                                    pos += 6;
                                    break;
                                }
                            }
                            out.append((char) code);
                            break;
                        default: throw err("هروب جيسون غلط: \\" + e);
                    }
                } else {
                    out.append(ch);
                }
            }
            throw err("نص جيسون مش مقفول");
        }

        private Object number() {
            int start = pos;
            if (pos < s.length() && s.charAt(pos) == '-') pos++;
            boolean isDouble = false;
            while (pos < s.length()) {
                char ch = s.charAt(pos);
                if (ch >= '0' && ch <= '9') { pos++; continue; }
                if (ch == '.' || ch == 'e' || ch == 'E'
                        || ch == '+' || ch == '-') {
                    if (ch == '.' || ch == 'e' || ch == 'E')
                        isDouble = true;
                    pos++;
                    continue;
                }
                break;
            }
            if (start == pos) throw err("قيمة جيسون غلط");
            String num = s.substring(start, pos);
            try {
                if (isDouble) return Double.valueOf(num);
                try {
                    return Long.valueOf(num);
                } catch (NumberFormatException big) {
                    return Double.valueOf(num);
                }
            } catch (NumberFormatException e) {
                throw err("رقم جيسون غلط: " + num);
            }
        }
    }

    /** تحليل JSON نصي لمكتبات runtime التانية (JWT موجة 22). */
    public static Object parseJsonText(String s) {
        return parseJson(s, "جيسون");
    }

    private static Object parseJson(String s, String name) {
        try {
            return new JsonParser(s).parse();
        } catch (RuntimeException e) {
            throw err("«" + name + "»: نص جيسون غلط ومش قابل للتحليل");
        }
    }

    // ---------- ملفات ----------
    private static File filesRoot() {
        if (filesDirOverride != null) return filesDirOverride;
        String prop = System.getProperty("sahl.files.dir");
        if (prop != null && !prop.isEmpty()) return new File(prop);
        String env = System.getenv("SAHL_FILES_DIR");
        if (env != null && !env.isEmpty()) return new File(env);
        return new File(System.getProperty("user.dir"), ".sahl-files");
    }

    private static File safePath(String name, String fn,
                                 boolean createParent) {
        if (name == null || name.trim().isEmpty())
            throw err("«" + fn + "» مستنية اسم ملف نصي مش فاضي");
        if (name.indexOf('\0') >= 0)
            throw err("اسم الملف فيه حرف ممنوع: " + name);
        String normalized = name.replace('\\', '/');
        if (normalized.startsWith("/")
                || normalized.matches("^[A-Za-z]:.*"))
            throw err("مسار مطلق مرفوض «" + name + "» — ملفات سهل "
                    + "نسبية جوه مجلد التطبيق الخاص بس");
        try {
            File root = filesRoot().getCanonicalFile();
            File full = new File(root, normalized).getCanonicalFile();
            String rootPath = root.getPath();
            if (!full.getPath().equals(rootPath)
                    && !full.getPath().startsWith(rootPath + File.separator))
                throw err("المسار «" + name + "» بيهرب بره مجلد "
                        + "التطبيق الخاص — مرفوض");
            if (createParent && full.getParentFile() != null)
                full.getParentFile().mkdirs();
            return full;
        } catch (java.io.IOException e) {
            throw err("«" + fn + "» مش قادر أوصل للمسار «" + name + "»");
        }
    }

    private static String relPath(File full) {
        try {
            String root = filesRoot().getCanonicalPath();
            String path = full.getCanonicalPath();
            if (path.equals(root)) return ".";
            return path.substring(root.length() + 1)
                    .replace(File.separatorChar, '/');
        } catch (java.io.IOException e) {
            return full.getName();
        }
    }

    private static byte[] readAll(File f, long cap) {
        try (InputStream in = new FileInputStream(f);
             ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buf = new byte[65536];
            long total = 0;
            int n;
            while ((n = in.read(buf)) >= 0) {
                total += n;
                if (total > cap) break;
                out.write(buf, 0, n);
            }
            return out.toByteArray();
        } catch (java.io.IOException e) {
            throw err("مش قادر أقرا الملف «" + f.getName() + "»: "
                    + e.getMessage());
        }
    }

    private static void writeAll(File f, byte[] data, boolean append) {
        try (OutputStream out = new FileOutputStream(f, append)) {
            out.write(data);
        } catch (java.io.IOException e) {
            throw err("مش قادر أكتب الملف «" + f.getName() + "»: "
                    + e.getMessage());
        }
    }

    public static Object copyFile(Object... a) {
        File src = safePath(needText(a[0], "نسخ_ملف"), "نسخ_ملف", false);
        File dst = safePath(needText(a[1], "نسخ_ملف"), "نسخ_ملف", true);
        if (!src.isFile())
            throw err("«نسخ_ملف»: الملف «" + text(a[0]) + "» مش موجود");
        if (dst.isDirectory())
            throw err("«نسخ_ملف»: الهدف «" + text(a[1]) + "» مجلد مش ملف");
        if (src.length() > MAX_FILE_BYTES)
            throw err("«نسخ_ملف»: الملف أكبر من حد 20MB");
        writeAll(dst, readAll(src, MAX_FILE_BYTES), false);
        return Boolean.TRUE;
    }

    private static void deleteTree(File f) {
        if (f.isDirectory()) {
            File[] kids = f.listFiles();
            if (kids != null) for (File k : kids) deleteTree(k);
        }
        f.delete();
    }

    public static Object moveFile(Object... a) {
        File src = safePath(needText(a[0], "انقل_ملف"), "انقل_ملف", false);
        File dst = safePath(needText(a[1], "انقل_ملف"), "انقل_ملف", true);
        if (!src.exists())
            throw err("«انقل_ملف»: «" + text(a[0]) + "» مش موجود");
        if (dst.isDirectory() && src.isFile())
            throw err("«انقل_ملف»: الهدف «" + text(a[1]) + "» مجلد مش ملف");
        if (dst.exists()) deleteTree(dst);
        if (!src.renameTo(dst)) {
            // عبر أنظمة ملفات مختلفة: نسخ ثم حذف
            if (src.isFile()) {
                writeAll(dst, readAll(src, MAX_FILE_BYTES), false);
                src.delete();
            } else {
                throw err("«انقل_ملف»: مش قادر أنقل «" + text(a[0]) + "»");
            }
        }
        return Boolean.TRUE;
    }

    public static Object fileInfo(Object... a) {
        File full = safePath(needText(a[0], "معلومات_ملف_مفصلة"),
                "معلومات_ملف_مفصلة", false);
        boolean exists = full.exists();
        boolean isDir = full.isDirectory();
        Map<String, Object> out = new LinkedHashMap<>();
        String rel = relPath(full);
        out.put("الاسم", ".".equals(rel) ? rel : full.getName());
        out.put("المسار", rel);
        out.put("موجود", exists);
        out.put("مجلد", isDir);
        out.put("الحجم", (!exists || isDir) ? 0L : full.length());
        out.put("تعديل_ملي", exists ? full.lastModified() : 0L);
        return out;
    }

    public static Object listFilesDetailed(Object... a) {
        String dir = a.length > 0 && a[0] != null
                ? needText(a[0], "قائمة_ملفات_مفصلة") : ".";
        File full = safePath(dir, "قائمة_ملفات_مفصلة", false);
        if (!full.isDirectory())
            throw err("«قائمة_ملفات_مفصلة»: «" + dir + "» مش مجلد موجود");
        File[] kids = full.listFiles();
        List<Object> out = new ArrayList<>();
        if (kids == null) return out;
        java.util.Arrays.sort(kids, new Comparator<File>() {
            public int compare(File x, File y) {
                return x.getName().compareTo(y.getName());
            }
        });
        for (File k : kids) {
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("الاسم", k.getName());
            e.put("مجلد", k.isDirectory());
            e.put("الحجم", k.isDirectory() ? 0L : k.length());
            out.add(e);
        }
        return out;
    }

    public static Object makeDir(Object... a) {
        File full = safePath(needText(a[0], "مجلد_جديد"),
                "مجلد_جديد", false);
        if (full.isDirectory()) return Boolean.FALSE;
        if (full.exists())
            throw err("«مجلد_جديد»: «" + text(a[0])
                    + "» موجود كملف مش مجلد");
        full.mkdirs();
        return Boolean.TRUE;
    }

    public static Object isDir(Object... a) {
        return safePath(needText(a[0], "هل_مجلد"), "هل_مجلد", false)
                .isDirectory();
    }

    private static String algo(Object v, String name) {
        String s = needText(v, name).trim().toLowerCase(Locale.US)
                .replace("-", "");
        if (!s.equals("sha256") && !s.equals("sha512")
                && !s.equals("sha1") && !s.equals("md5"))
            throw err("«" + name + "» خوارزمية مش مدعومة «" + text(v)
                    + "» — المتاح: sha256/sha512/sha1/md5");
        return s;
    }

    private static String javaAlgo(String s) {
        if (s.equals("sha256")) return "SHA-256";
        if (s.equals("sha512")) return "SHA-512";
        if (s.equals("sha1")) return "SHA-1";
        return "MD5";
    }

    private static String hex(byte[] raw) {
        StringBuilder b = new StringBuilder();
        for (byte x : raw) b.append(String.format("%02x", x & 0xff));
        return b.toString();
    }

    public static Object fileHash(Object... a) {
        File full = safePath(needText(a[0], "بصمة_ملف"),
                "بصمة_ملف", false);
        if (!full.isFile())
            throw err("«بصمة_ملف»: الملف «" + text(a[0]) + "» مش موجود");
        String algorithm = algo(a.length > 1 && a[1] != null
                ? a[1] : "sha256", "بصمة_ملف");
        try {
            MessageDigest md = MessageDigest.getInstance(
                    javaAlgo(algorithm));
            try (InputStream in = new FileInputStream(full)) {
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) >= 0) md.update(buf, 0, n);
            }
            return hex(md.digest());
        } catch (Exception e) {
            throw err("«بصمة_ملف» فشلت: " + e.getMessage());
        }
    }

    public static Object readFileLines(Object... a) {
        File full = safePath(needText(a[0], "اقرا_أسطر_ملف"),
                "اقرا_أسطر_ملف", false);
        if (!full.isFile())
            throw err("«اقرا_أسطر_ملف»: الملف «" + text(a[0])
                    + "» مش موجود");
        long limit = a.length > 1 && a[1] != null
                ? needInt(a[1], "اقرا_أسطر_ملف", 0, Long.MAX_VALUE) : -1;
        if (full.length() > MAX_FILE_BYTES)
            throw err("«اقرا_أسطر_ملف»: الملف أكبر من حد 20MB");
        String content = new String(readAll(full, MAX_FILE_BYTES),
                StandardCharsets.UTF_8);
        List<Object> out = new ArrayList<>();
        if (content.isEmpty()) return out;
        String[] lines = content.replace("\r\n", "\n")
                .replace("\r", "\n").split("\n", -1);
        int count = lines.length;
        if (count > 0 && lines[count - 1].isEmpty()) count--;
        for (int i = 0; i < count; i++) {
            if (limit >= 0 && out.size() >= limit) break;
            out.add(lines[i]);
        }
        return out;
    }

    public static Object writeJsonFile(Object... a) {
        File full = safePath(needText(a[0], "اكتب_جيسون_ملف"),
                "اكتب_جيسون_ملف", true);
        boolean pretty = a.length <= 2 || a[2] == null
                || Boolean.TRUE.equals(a[2]);
        String content = (pretty
                ? jsonWrite(a[1], 2, false, 0)
                : jsonWrite(a[1], 0, false, 0)) + "\n";
        writeAll(full, content.getBytes(StandardCharsets.UTF_8), false);
        return Boolean.TRUE;
    }

    public static Object readJsonFile(Object... a) {
        File full = safePath(needText(a[0], "اقرا_جيسون_ملف"),
                "اقرا_جيسون_ملف", false);
        if (!full.isFile()) {
            if (a.length > 1) return a[1];
            throw err("«اقرا_جيسون_ملف»: الملف «" + text(a[0])
                    + "» مش موجود");
        }
        String content = new String(readAll(full, MAX_FILE_BYTES),
                StandardCharsets.UTF_8);
        return parseJson(content, "اقرا_جيسون_ملف");
    }

    // ---------- HTTP ----------
    private static final Map<Long, String> STATUS_NAMES =
            new LinkedHashMap<>();
    static {
        STATUS_NAMES.put(100L, "Continue");
        STATUS_NAMES.put(101L, "Switching Protocols");
        STATUS_NAMES.put(200L, "OK");
        STATUS_NAMES.put(201L, "Created");
        STATUS_NAMES.put(202L, "Accepted");
        STATUS_NAMES.put(204L, "No Content");
        STATUS_NAMES.put(301L, "Moved Permanently");
        STATUS_NAMES.put(302L, "Found");
        STATUS_NAMES.put(303L, "See Other");
        STATUS_NAMES.put(304L, "Not Modified");
        STATUS_NAMES.put(307L, "Temporary Redirect");
        STATUS_NAMES.put(308L, "Permanent Redirect");
        STATUS_NAMES.put(400L, "Bad Request");
        STATUS_NAMES.put(401L, "Unauthorized");
        STATUS_NAMES.put(403L, "Forbidden");
        STATUS_NAMES.put(404L, "Not Found");
        STATUS_NAMES.put(405L, "Method Not Allowed");
        STATUS_NAMES.put(408L, "Request Timeout");
        STATUS_NAMES.put(409L, "Conflict");
        STATUS_NAMES.put(410L, "Gone");
        STATUS_NAMES.put(422L, "Unprocessable Entity");
        STATUS_NAMES.put(429L, "Too Many Requests");
        STATUS_NAMES.put(500L, "Internal Server Error");
        STATUS_NAMES.put(501L, "Not Implemented");
        STATUS_NAMES.put(502L, "Bad Gateway");
        STATUS_NAMES.put(503L, "Service Unavailable");
        STATUS_NAMES.put(504L, "Gateway Timeout");
    }

    public static Object httpStatusOk(Object... a) {
        long n = needInt(a[0], "هل_حالة_ناجحة",
                Long.MIN_VALUE, Long.MAX_VALUE);
        return n >= 200 && n < 300;
    }

    public static Object httpStatusName(Object... a) {
        long n = needInt(a[0], "اسم_حالة_شبكة",
                Long.MIN_VALUE, Long.MAX_VALUE);
        String name = STATUS_NAMES.get(n);
        return name == null ? "" : name;
    }

    public static Object retryPlan(Object... a) {
        long n = needInt(a[0], "خطة_إعادة_محاولة", 0, 100);
        long base = a.length > 1 && a[1] != null
                ? needInt(a[1], "خطة_إعادة_محاولة", 0, Long.MAX_VALUE)
                : 500;
        long cap = a.length > 2 && a[2] != null
                ? needInt(a[2], "خطة_إعادة_محاولة", 0, Long.MAX_VALUE)
                : 30000;
        List<Object> out = new ArrayList<>();
        for (long i = 0; i < n; i++) {
            long delay = base;
            for (long j = 0; j < i && delay < cap; j++) delay *= 2;
            out.add(Math.min(cap, delay));
        }
        return out;
    }

    public static Object parseQuery(Object... a) {
        String s = needText(a[0], "حلل_سلسلة_استعلام").trim();
        if (s.contains("://")) {
            int q = s.indexOf('?');
            s = q >= 0 ? s.substring(q + 1) : "";
            int hash = s.indexOf('#');
            if (hash >= 0) s = s.substring(0, hash);
        } else if (s.startsWith("?")) {
            s = s.substring(1);
        }
        Map<String, Object> out = new LinkedHashMap<>();
        if (s.isEmpty()) return out;
        try {
            for (String pair : s.split("&")) {
                if (pair.isEmpty()) continue;
                int eq = pair.indexOf('=');
                String k = URLDecoder.decode(
                        eq >= 0 ? pair.substring(0, eq) : pair, "UTF-8");
                String v = URLDecoder.decode(
                        eq >= 0 ? pair.substring(eq + 1) : "", "UTF-8");
                if (out.containsKey(k)) {
                    Object cur = out.get(k);
                    if (cur instanceof List) {
                        @SuppressWarnings("unchecked")
                        List<Object> list = (List<Object>) cur;
                        list.add(v);
                    } else {
                        List<Object> list = new ArrayList<>();
                        list.add(cur);
                        list.add(v);
                        out.put(k, list);
                    }
                } else {
                    out.put(k, v);
                }
            }
        } catch (java.io.UnsupportedEncodingException e) {
            throw err("«حلل_سلسلة_استعلام» ترميز مش مدعوم");
        }
        return out;
    }

    public static Object cookiesFromHeader(Object... a) {
        List<Object> items = new ArrayList<>();
        if (a[0] instanceof List) items.addAll((List<?>) a[0]);
        else items.add(a[0]);
        Map<String, Object> out = new LinkedHashMap<>();
        // Cookie («أ=1; ب=2») وSet-Cookie معاً: سمات Set-Cookie
        // بتتخطى وقيمة فيها «=» بتفضل (موجة 28)
        for (Object item : items) {
            String s = needText(item, "كوكيز_من_ترويسة");
            for (String part : s.split(";")) {
                String p = part.trim();
                int eq = p.indexOf('=');
                if (eq <= 0) continue;
                String k = p.substring(0, eq).trim();
                String kl = k.toLowerCase(java.util.Locale.ROOT);
                if (kl.equals("expires") || kl.equals("max-age")
                        || kl.equals("path") || kl.equals("domain")
                        || kl.equals("secure") || kl.equals("httponly")
                        || kl.equals("samesite")
                        || kl.equals("partitioned")) continue;
                if (!k.isEmpty())
                    out.put(k, p.substring(eq + 1).trim());
            }
        }
        return out;
    }

    private static Object opt(Map<String, Object> opts, String ar,
                              String en, Object fallback) {
        if (opts.containsKey(ar)) return opts.get(ar);
        if (opts.containsKey(en)) return opts.get(en);
        return fallback;
    }

    public static Object httpRequestOptions(final Object... a) {
        // خيط خلفي + انتظار: أندرويد بيمنع الشبكة على خيط الواجهة،
        // والنداء حاجب بصراحة لحد الرد أو المهلة.
        final Object[] result = new Object[1];
        final RuntimeException[] failure = new RuntimeException[1];
        Thread worker = new Thread(new Runnable() {
            public void run() {
                try {
                    result[0] = httpRequestBlocking(a);
                } catch (RuntimeException e) {
                    failure[0] = e;
                }
            }
        });
        worker.setDaemon(true);
        worker.start();
        try {
            worker.join(130000);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw err("«طلب_ويب_بخيارات» اتقطع أثناء الانتظار");
        }
        if (failure[0] != null) throw failure[0];
        if (result[0] == null)
            throw err("«طلب_ويب_بخيارات» عدت المهلة القصوى");
        return result[0];
    }

    private static Object httpRequestBlocking(Object[] a) {
        String method = needText(a[0], "طلب_ويب_بخيارات").trim()
                .toUpperCase(Locale.US);
        String[] methods = {"GET", "POST", "PUT", "PATCH", "DELETE",
                "HEAD", "OPTIONS"};
        boolean known = false;
        for (String m : methods) if (m.equals(method)) known = true;
        if (!known)
            throw err("«طلب_ويب_بخيارات» طريقة مش مدعومة «" + text(a[0])
                    + "» — المتاح: GET/POST/PUT/PATCH/DELETE/HEAD/OPTIONS");
        String urlText = needText(a[1], "طلب_ويب_بخيارات").trim();
        if (!urlText.startsWith("http://")
                && !urlText.startsWith("https://"))
            throw err("«طلب_ويب_بخيارات» رابط غلط «" + text(a[1])
                    + "» — لازم http:// أو https://");
        Map<String, Object> opts = a.length > 2 && a[2] != null
                ? needDict(a[2], "طلب_ويب_بخيارات")
                : new LinkedHashMap<String, Object>();
        long timeoutMs = needInt(opt(opts, "مهلة_ملي", "timeout_ms",
                10000L), "طلب_ويب_بخيارات", 100, 120000);
        long maxBytes = needInt(opt(opts, "حد_بايت", "max_bytes",
                5L * 1024 * 1024), "طلب_ويب_بخيارات", 1,
                50L * 1024 * 1024);
        boolean follow = Boolean.TRUE.equals(
                opt(opts, "تتبع_تحويل", "redirects", Boolean.TRUE));
        Map<String, String> headers = new LinkedHashMap<>();
        headers.put("User-Agent", "Sahl/1.6");
        headers.put("Accept", "*/*");
        Object extra = opt(opts, "ترويسات", "headers", null);
        if (extra != null) {
            for (Map.Entry<String, Object> e
                    : needDict(extra, "طلب_ويب_بخيارات").entrySet())
                headers.put(e.getKey(), text(e.getValue()));
        }
        Object body = opt(opts, "جسم", "body", null);
        byte[] data = null;
        if (body != null && !method.equals("GET")
                && !method.equals("HEAD")) {
            boolean asJson = Boolean.TRUE.equals(
                    opt(opts, "جيسون", "json", Boolean.FALSE))
                    || body instanceof Map || body instanceof List;
            if (asJson) {
                data = jsonWrite(body, 0, false, 0)
                        .getBytes(StandardCharsets.UTF_8);
                boolean hasType = false;
                for (String k : headers.keySet())
                    if (k.equalsIgnoreCase("Content-Type")) hasType = true;
                if (!hasType) headers.put("Content-Type",
                        "application/json; charset=utf-8");
            } else {
                data = text(body).getBytes(StandardCharsets.UTF_8);
            }
        }
        HttpURLConnection conn = null;
        try {
            URL url = new URL(urlText);
            String host = url.getHost();
            // المضيف المحلي مايعديش على بروكسي أبداً (خادم تطوير محلي)
            boolean loopback = "localhost".equalsIgnoreCase(host)
                    || "127.0.0.1".equals(host) || "::1".equals(host)
                    || "[::1]".equals(host);
            conn = (HttpURLConnection) (loopback
                    ? url.openConnection(java.net.Proxy.NO_PROXY)
                    : url.openConnection());
            conn.setRequestMethod(method);
            conn.setConnectTimeout((int) timeoutMs);
            conn.setReadTimeout((int) timeoutMs);
            conn.setInstanceFollowRedirects(follow);
            for (Map.Entry<String, String> e : headers.entrySet())
                conn.setRequestProperty(e.getKey(), e.getValue());
            if (data != null) {
                conn.setDoOutput(true);
                conn.setFixedLengthStreamingMode(data.length);
                try (OutputStream out = conn.getOutputStream()) {
                    out.write(data);
                }
            }
            int status = conn.getResponseCode();
            InputStream stream = status >= 400
                    ? conn.getErrorStream() : conn.getInputStream();
            byte[] raw = new byte[0];
            boolean truncated = false;
            if (stream != null) {
                try (InputStream in = stream;
                     ByteArrayOutputStream buf =
                             new ByteArrayOutputStream()) {
                    byte[] chunk = new byte[16384];
                    long total = 0;
                    int n;
                    while ((n = in.read(chunk)) >= 0) {
                        total += n;
                        if (total > maxBytes) {
                            truncated = true;
                            buf.write(chunk, 0,
                                    (int) (n - (total - maxBytes)));
                            break;
                        }
                        buf.write(chunk, 0, n);
                    }
                    raw = buf.toByteArray();
                }
            }
            Map<String, Object> headersOut = new LinkedHashMap<>();
            Map<String, Object> cookies = new LinkedHashMap<>();
            for (Map.Entry<String, List<String>> e
                    : conn.getHeaderFields().entrySet()) {
                if (e.getKey() == null) continue;
                String lower = e.getKey().toLowerCase(Locale.US);
                if (lower.equals("set-cookie")) {
                    for (String v : e.getValue())
                        cookies.putAll(needDict(
                                cookiesFromHeader(v), "كوكيز"));
                }
                headersOut.put(lower, join(e.getValue(), ", "));
            }
            String bodyText = new String(raw, StandardCharsets.UTF_8);
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("الحالة", (long) status);
            out.put("status", (long) status);
            out.put("ناجح", status >= 200 && status < 300);
            out.put("ok", status >= 200 && status < 300);
            out.put("النص", bodyText);
            out.put("body", bodyText);
            out.put("الترويسات", headersOut);
            out.put("headers", headersOut);
            out.put("كوكيز", cookies);
            out.put("cookies", cookies);
            out.put("مقصوص", truncated);
            out.put("truncated", truncated);
            return out;
        } catch (java.io.IOException e) {
            throw err("«طلب_ويب_بخيارات» مش قادر أوصل للرابط «"
                    + urlText + "»: " + e.getMessage());
        } finally {
            if (conn != null) conn.disconnect();
        }
    }

    public static Object httpJsonFull(Object... a) {
        Map<String, Object> opts = new LinkedHashMap<>();
        if (a.length > 3 && a[3] != null)
            opts.putAll(needDict(a[3], "طلب_جيسون_كامل"));
        if (a.length > 2 && a[2] != null) {
            if (!opts.containsKey("جسم")) opts.put("جسم", a[2]);
            if (!opts.containsKey("جيسون")) opts.put("جيسون", Boolean.TRUE);
        }
        Map<String, Object> resp = needDict(
                httpRequestOptions(a[0], a[1], opts), "طلب_جيسون_كامل");
        Object data = null;
        String bodyText = text(resp.get("النص"));
        if (!bodyText.trim().isEmpty()) {
            try {
                data = new JsonParser(bodyText).parse();
            } catch (RuntimeException ignored) {
                data = null;
            }
        }
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("الحالة", resp.get("الحالة"));
        out.put("status", resp.get("status"));
        out.put("ناجح", resp.get("ناجح"));
        out.put("ok", resp.get("ok"));
        out.put("بيانات", data);
        out.put("data", data);
        out.put("النص", resp.get("النص"));
        out.put("body", resp.get("body"));
        out.put("كوكيز", resp.get("كوكيز"));
        out.put("cookies", resp.get("cookies"));
        out.put("الترويسات", resp.get("الترويسات"));
        out.put("headers", resp.get("headers"));
        return out;
    }

    // ---------- تواريخ ----------
    private static Date parseDt(Object v, String name) {
        String s = needText(v, name).trim().replace('T', ' ');
        String[] formats = {"yyyy-MM-dd HH:mm:ss", "yyyy-MM-dd HH:mm",
                "yyyy-MM-dd"};
        for (String fmt : formats) {
            SimpleDateFormat f = new SimpleDateFormat(fmt, Locale.US);
            f.setLenient(false);
            try {
                return f.parse(s);
            } catch (java.text.ParseException ignored) {
                // جرب الصيغة اللي بعدها
            }
        }
        throw err("«" + name + "» تاريخ غلط «" + text(v)
                + "» — الصيغة 2026-12-24 أو 2026-12-24 10:30:00");
    }

    private static String fmtDt(Date d) {
        return new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US)
                .format(d);
    }

    private static String fmtD(Date d) {
        return new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(d);
    }

    private static Calendar cal(Date d) {
        Calendar c = Calendar.getInstance();
        c.setTime(d);
        return c;
    }

    public static Object dayStart(Object... a) {
        Calendar c = cal(parseDt(a[0], "بداية_يوم"));
        c.set(Calendar.HOUR_OF_DAY, 0);
        c.set(Calendar.MINUTE, 0);
        c.set(Calendar.SECOND, 0);
        c.set(Calendar.MILLISECOND, 0);
        return fmtDt(c.getTime());
    }

    public static Object dayEnd(Object... a) {
        Calendar c = cal(parseDt(a[0], "نهاية_يوم"));
        c.set(Calendar.HOUR_OF_DAY, 23);
        c.set(Calendar.MINUTE, 59);
        c.set(Calendar.SECOND, 59);
        c.set(Calendar.MILLISECOND, 0);
        return fmtDt(c.getTime());
    }

    public static Object monthStart(Object... a) {
        Calendar c = cal(parseDt(a[0], "بداية_شهر"));
        c.set(Calendar.DAY_OF_MONTH, 1);
        return fmtD(c.getTime());
    }

    public static Object monthEnd(Object... a) {
        Calendar c = cal(parseDt(a[0], "نهاية_شهر"));
        c.set(Calendar.DAY_OF_MONTH,
                c.getActualMaximum(Calendar.DAY_OF_MONTH));
        return fmtD(c.getTime());
    }

    public static Object diffSeconds(Object... a) {
        long da = parseDt(a[0], "فرق_ثواني").getTime();
        long db = parseDt(a[1], "فرق_ثواني").getTime();
        return (db - da) / 1000L;
    }

    private static final long[] UNIT_SECONDS = {
            365L * 86400, 30L * 86400, 7L * 86400, 86400, 3600, 60, 1};
    private static final String[][] UNIT_NAMES = {
            {"سنة", "سنتين", "سنين"}, {"شهر", "شهرين", "شهور"},
            {"أسبوع", "أسبوعين", "أسابيع"}, {"يوم", "يومين", "أيام"},
            {"ساعة", "ساعتين", "ساعات"}, {"دقيقة", "دقيقتين", "دقائق"},
            {"ثانية", "ثانيتين", "ثواني"}};

    private static String unitText(long n, int unit) {
        if (n == 1) return UNIT_NAMES[unit][0];
        if (n == 2) return UNIT_NAMES[unit][1];
        return n + " " + UNIT_NAMES[unit][2];
    }

    public static Object relativeTime(Object... a) {
        long dt = parseDt(a[0], "وقت_نسبي").getTime();
        long ref = a.length > 1 && a[1] != null
                ? parseDt(a[1], "وقت_نسبي").getTime()
                : System.currentTimeMillis() / 1000L * 1000L;
        long diff = (ref - dt) / 1000L;
        if (Math.abs(diff) < 60) return "الآن";
        boolean past = diff > 0;
        long secs = Math.abs(diff);
        for (int i = 0; i < UNIT_SECONDS.length; i++) {
            if (secs >= UNIT_SECONDS[i]) {
                long n = secs / UNIT_SECONDS[i];
                return (past ? "منذ " : "بعد ") + unitText(n, i);
            }
        }
        return "الآن";
    }

    public static Object durationText(Object... a) {
        long total = needInt(a[0], "مدة_مقروءة", 0, Long.MAX_VALUE);
        long secs = total / 1000L;
        if (secs == 0) return "أقل من ثانية";
        List<String> parts = new ArrayList<>();
        long rest = secs;
        for (int i = 0; i < UNIT_SECONDS.length && parts.size() < 2; i++) {
            if (rest >= UNIT_SECONDS[i]) {
                long n = rest / UNIT_SECONDS[i];
                rest -= n * UNIT_SECONDS[i];
                parts.add(unitText(n, i));
            }
        }
        return join(parts, " و");
    }

    // يوم الأسبوع بصيغة بايثون: الاثنين=0 .. الأحد=6
    private static int pythonWeekday(Calendar c) {
        int dow = c.get(Calendar.DAY_OF_WEEK);  // الأحد=1 .. السبت=7
        return (dow + 5) % 7;
    }

    private static int[] weekend(Object v, String name) {
        if (v == null) return new int[]{4, 5};  // مصر: جمعة وسبت
        String s = needText(v, name).trim().toLowerCase(Locale.US);
        if (s.equals("مصر") || s.equals("egypt") || s.equals("جمعة_سبت"))
            return new int[]{4, 5};
        if (s.equals("عالمي") || s.equals("global") || s.equals("سبت_أحد"))
            return new int[]{5, 6};
        throw err("«" + name + "» عطلة مش معروفة «" + text(v)
                + "» — المتاح: مصر/عالمي");
    }

    private static boolean isWeekend(Calendar c, int[] wk) {
        int day = pythonWeekday(c);
        return day == wk[0] || day == wk[1];
    }

    public static Object businessDaysBetween(Object... a) {
        Calendar da = cal(parseDt(a[0], "أيام_عمل"));
        Calendar db = cal(parseDt(a[1], "أيام_عمل"));
        int[] wk = weekend(a.length > 2 ? a[2] : null, "أيام_عمل");
        // مقارنة بالأيام بس (من غير وقت)
        da.set(Calendar.HOUR_OF_DAY, 0);
        db.set(Calendar.HOUR_OF_DAY, 0);
        Calendar start = da.before(db) ? da : db;
        Calendar end = da.before(db) ? db : da;
        long count = 0;
        Calendar cur = (Calendar) start.clone();
        while (!cur.after(end)) {
            if (!isWeekend(cur, wk)) count++;
            cur.add(Calendar.DAY_OF_MONTH, 1);
        }
        return count;
    }

    public static Object addBusinessDays(Object... a) {
        Calendar cur = cal(parseDt(a[0], "زود_أيام_عمل"));
        long steps = needInt(a[1], "زود_أيام_عمل",
                Long.MIN_VALUE, Long.MAX_VALUE);
        int[] wk = weekend(a.length > 2 ? a[2] : null, "زود_أيام_عمل");
        int step = steps > 0 ? 1 : -1;
        long remaining = Math.abs(steps);
        while (remaining > 0) {
            cur.add(Calendar.DAY_OF_MONTH, step);
            if (!isWeekend(cur, wk)) remaining--;
        }
        return fmtD(cur.getTime());
    }

    // ---------- تعبيرات ----------
    private static Pattern compileRegex(Object pattern, Object flags,
                                        String name) {
        String p = needText(pattern, name);
        int fl = 0;
        if (flags != null) {
            String f = needText(flags, name);
            for (int i = 0; i < f.length(); i++) {
                char ch = f.charAt(i);
                if (ch == 'i') fl |= Pattern.CASE_INSENSITIVE
                        | Pattern.UNICODE_CASE;
                else if (ch == 'm') fl |= Pattern.MULTILINE;
                else if (ch == 's') fl |= Pattern.DOTALL;
                else throw err("«" + name + "» علم تعبير مش معروف «"
                        + ch + "» — المتاح: i/m/s");
            }
        }
        try {
            return Pattern.compile(p, fl);
        } catch (java.util.regex.PatternSyntaxException e) {
            throw err("«" + name + "» نمط تعبيري غلط «" + p + "»: "
                    + e.getDescription());
        }
    }

    private static Map<String, Object> matchDict(Matcher m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("النص", m.group());
        out.put("text", m.group());
        out.put("البداية", (long) m.start());
        out.put("start", (long) m.start());
        out.put("النهاية", (long) m.end());
        out.put("end", (long) m.end());
        List<Object> groups = new ArrayList<>();
        for (int i = 1; i <= m.groupCount(); i++) groups.add(m.group(i));
        out.put("المجموعات", groups);
        out.put("groups", groups);
        return out;
    }

    public static Object regexTest(Object... a) {
        Pattern rx = compileRegex(a[0], arg(a, 2), "هل_يطابق_تعبير");
        return rx.matcher(needText(a[1], "هل_يطابق_تعبير")).find();
    }

    public static Object regexFind(Object... a) {
        Pattern rx = compileRegex(a[0], arg(a, 2), "طابق_تعبير");
        Matcher m = rx.matcher(needText(a[1], "طابق_تعبير"));
        return m.find() ? matchDict(m) : null;
    }

    public static Object regexFindAll(Object... a) {
        Pattern rx = compileRegex(a[0], arg(a, 2), "كل_مطابقات_تعبير");
        String s = needText(a[1], "كل_مطابقات_تعبير");
        List<Object> out = new ArrayList<>();
        Matcher m = rx.matcher(s);
        int pos = 0;
        while (pos <= s.length() && out.size() < 1000) {
            if (!m.find(pos)) break;
            out.add(matchDict(m));
            pos = m.end() > m.start() ? m.end() : m.end() + 1;
        }
        return out;
    }

    public static Object regexReplace(Object... a) {
        Pattern rx = compileRegex(a[0], arg(a, 3), "استبدل_تعبير");
        String s = needText(a[1], "استبدل_تعبير");
        String repl = needText(a[2], "استبدل_تعبير");
        Matcher m = rx.matcher(s);
        StringBuffer out = new StringBuffer();
        while (m.find()) {
            m.appendReplacement(out,
                    Matcher.quoteReplacement(expandReplacement(m, repl)));
        }
        m.appendTail(out);
        return out.toString();
    }

    // توسيع $1 و${اسم} و$$ بنفس دلالات المفسر (Java الأصلية
    // مفيهاش $$ كهروب، فبنوسع يدوياً).
    private static String expandReplacement(Matcher m, String repl) {
        StringBuilder out = new StringBuilder();
        int i = 0;
        while (i < repl.length()) {
            char ch = repl.charAt(i);
            if (ch == '$' && i + 1 < repl.length()) {
                char nxt = repl.charAt(i + 1);
                if (nxt == '$') {
                    out.append('$');
                    i += 2;
                    continue;
                }
                if (nxt == '{') {
                    int j = repl.indexOf('}', i + 2);
                    if (j > i + 2) {
                        String name = repl.substring(i + 2, j);
                        String value;
                        try {
                            value = m.group(name);
                        } catch (IllegalArgumentException e) {
                            throw err("«استبدل_تعبير» مجموعة مسماة "
                                    + "مش موجودة «" + name + "»");
                        }
                        out.append(value == null ? "" : value);
                        i = j + 1;
                        continue;
                    }
                }
                if (nxt >= '0' && nxt <= '9') {
                    int j = i + 1;
                    while (j < repl.length()
                            && repl.charAt(j) >= '0'
                            && repl.charAt(j) <= '9') j++;
                    int num = Integer.parseInt(repl.substring(i + 1, j));
                    if (num > m.groupCount() && num != 0) {
                        int one = nxt - '0';
                        if (one <= m.groupCount()) {
                            String value = m.group(one);
                            out.append(value == null ? "" : value);
                            i += 2;
                            continue;
                        }
                        throw err("«استبدل_تعبير» مجموعة رقم " + num
                                + " مش موجودة في النمط");
                    }
                    String value = m.group(num);
                    out.append(value == null ? "" : value);
                    i = j;
                    continue;
                }
            }
            out.append(ch);
            i++;
        }
        return out.toString();
    }

    public static Object regexSplit(Object... a) {
        Pattern rx = compileRegex(a[0], arg(a, 2), "قسم_تعبير");
        String s = needText(a[1], "قسم_تعبير");
        List<Object> out = new ArrayList<>();
        Matcher m = rx.matcher(s);
        int pos = 0;
        while (pos <= s.length()) {
            if (!m.find(pos)) break;
            if (m.start() == m.end() && m.start() == pos && pos == 0
                    && !s.isEmpty()) {
                pos += 1;
                continue;
            }
            out.add(s.substring(pos, m.start()));
            pos = m.end() > m.start() ? m.end() : m.end() + 1;
            if (out.size() > 10000) break;
        }
        out.add(pos <= s.length() ? s.substring(pos) : "");
        return out;
    }

    public static Object regexNamedGroups(Object... a) {
        String pattern = needText(a[0], "مجموعات_مسماة");
        Pattern rx = compileRegex(pattern, arg(a, 2), "مجموعات_مسماة");
        Matcher m = rx.matcher(needText(a[1], "مجموعات_مسماة"));
        Map<String, Object> out = new LinkedHashMap<>();
        if (!m.find()) return out;
        Matcher names = Pattern.compile(
                "\\(\\?<([A-Za-z_][A-Za-z0-9_]*)>").matcher(pattern);
        while (names.find()) {
            String name = names.group(1);
            try {
                out.put(name, m.group(name));
            } catch (IllegalArgumentException ignored) {
                // اسم مش مجموعة فعلية (نادر) — تجاهل
            }
        }
        return out;
    }

    // ---------- تشفير ----------
    public static Object hmacHex(Object... a) {
        String algorithm = algo(a.length > 2 && a[2] != null
                ? a[2] : "sha256", "توقيع_هاش");
        String macName = "Hmac" + javaAlgo(algorithm).replace("-", "");
        try {
            Mac mac = Mac.getInstance(macName);
            mac.init(new SecretKeySpec(
                    needText(a[0], "توقيع_هاش")
                            .getBytes(StandardCharsets.UTF_8), macName));
            return hex(mac.doFinal(needText(a[1], "توقيع_هاش")
                    .getBytes(StandardCharsets.UTF_8)));
        } catch (Exception e) {
            throw err("«توقيع_هاش» فشل: " + e.getMessage());
        }
    }

    public static Object verifyHmac(Object... a) {
        String expected = (String) hmacHex(a[0], a[1],
                a.length > 3 ? a[3] : "sha256");
        String given = needText(a[2], "تحقق_توقيع").trim()
                .toLowerCase(Locale.US);
        return MessageDigest.isEqual(
                expected.getBytes(StandardCharsets.UTF_8),
                given.getBytes(StandardCharsets.UTF_8));
    }

    public static Object deriveKey(Object... a) {
        long iterations = a.length > 2 && a[2] != null
                ? needInt(a[2], "اشتق_مفتاح", 1, 2000000) : 100000;
        long length = a.length > 3 && a[3] != null
                ? needInt(a[3], "اشتق_مفتاح", 16, 64) : 32;
        try {
            PBEKeySpec spec = new PBEKeySpec(
                    needText(a[0], "اشتق_مفتاح").toCharArray(),
                    needText(a[1], "اشتق_مفتاح")
                            .getBytes(StandardCharsets.UTF_8),
                    (int) iterations, (int) length * 8);
            SecretKeyFactory factory = SecretKeyFactory.getInstance(
                    "PBKDF2WithHmacSHA256");
            return hex(factory.generateSecret(spec).getEncoded());
        } catch (Exception e) {
            throw err("«اشتق_مفتاح» فشل: " + e.getMessage());
        }
    }

    public static Object secureToken(Object... a) {
        long n = a.length > 0 && a[0] != null
                ? needInt(a[0], "رمز_آمن", 8, 512) : 32;
        byte[] raw = new byte[(int) n];
        new SecureRandom().nextBytes(raw);
        return hex(raw);
    }

    public static Object constantTimeEqual(Object... a) {
        return MessageDigest.isEqual(
                needText(a[0], "مقارنة_ثابتة")
                        .getBytes(StandardCharsets.UTF_8),
                needText(a[1], "مقارنة_ثابتة")
                        .getBytes(StandardCharsets.UTF_8));
    }

    private static final String B64 =
            "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
                    + "0123456789-_";

    public static Object base64urlEncode(Object... a) {
        byte[] raw = needText(a[0], "ترميز_اساس64_رابط")
                .getBytes(StandardCharsets.UTF_8);
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < raw.length; i += 3) {
            int b0 = raw[i] & 0xff;
            int b1 = i + 1 < raw.length ? raw[i + 1] & 0xff : 0;
            int b2 = i + 2 < raw.length ? raw[i + 2] & 0xff : 0;
            out.append(B64.charAt(b0 >> 2));
            out.append(B64.charAt(((b0 & 3) << 4) | (b1 >> 4)));
            if (i + 1 < raw.length)
                out.append(B64.charAt(((b1 & 15) << 2) | (b2 >> 6)));
            if (i + 2 < raw.length)
                out.append(B64.charAt(b2 & 63));
        }
        return out.toString();
    }

    public static Object base64urlDecode(Object... a) {
        String s = needText(a[0], "فك_اساس64_رابط").trim();
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        int buffer = 0, bits = 0;
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            if (ch == '=') break;
            int value = B64.indexOf(ch);
            if (value < 0)
                throw err("«فك_اساس64_رابط» نص base64url غلط "
                        + "ومش قابل للفك");
            buffer = (buffer << 6) | value;
            bits += 6;
            if (bits >= 8) {
                bits -= 8;
                out.write((buffer >> bits) & 0xff);
            }
        }
        return new String(out.toByteArray(), StandardCharsets.UTF_8);
    }

    // ---------- قاعدة جداول ----------
    private static Map<String, Object> dbCheck(Object db, String name) {
        Map<String, Object> map = needDict(db, name);
        if (!map.containsKey("الجداول") || !map.containsKey("الملف"))
            throw err("«" + name + "» مستنية مقبض قاعدة من "
                    + "«افتح_قاعدة_جداول»");
        return map;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> tablesOf(
            Map<String, Object> db) {
        return (Map<String, Object>) db.get("الجداول");
    }

    private static void dbPersist(Map<String, Object> db, String name) {
        if (db.get("معاملة") != null) return;
        File full = safePath(text(db.get("الملف")), name, true);
        Map<String, Object> data = new LinkedHashMap<>();
        data.put("الجداول", db.get("الجداول"));
        File tmp = new File(full.getPath() + ".tmp");
        writeAll(tmp, jsonWrite(data, 0, false, 0)
                .getBytes(StandardCharsets.UTF_8), false);
        if (!tmp.renameTo(full)) {
            writeAll(full, jsonWrite(data, 0, false, 0)
                    .getBytes(StandardCharsets.UTF_8), false);
            tmp.delete();
        }
    }

    public static Object openTableDb(Object... a) {
        String base = needText(a[0], "افتح_قاعدة_جداول").trim();
        if (base.isEmpty())
            throw err("«افتح_قاعدة_جداول» اسم القاعدة مش فاضي");
        String rel = base.endsWith(".sahldb.json")
                ? base : base + ".sahldb.json";
        File full = safePath(rel, "افتح_قاعدة_جداول", false);
        Map<String, Object> tables = new LinkedHashMap<>();
        if (full.isFile()) {
            String content = new String(
                    readAll(full, MAX_FILE_BYTES),
                    StandardCharsets.UTF_8);
            Object data = parseJson(content, "افتح_قاعدة_جداول");
            if (data instanceof Map
                    && ((Map<?, ?>) data).get("الجداول") instanceof Map)
                tables = needDict(((Map<?, ?>) data).get("الجداول"),
                        "افتح_قاعدة_جداول");
        }
        Map<String, Object> db = new LinkedHashMap<>();
        db.put("الملف", rel);
        db.put("الجداول", tables);
        db.put("معاملة", null);
        return db;
    }

    private static Map<String, Object> tableOf(Map<String, Object> db,
                                               Object table,
                                               String name) {
        String t = needText(table, name);
        Object tbl = tablesOf(db).get(t);
        if (!(tbl instanceof Map))
            throw err("«" + name + "» الجدول «" + t
                    + "» مش موجود — انشئه بـ«انشئ_جدول»");
        return needDict(tbl, name);
    }

    @SuppressWarnings("unchecked")
    private static List<Object> rowsOf(Map<String, Object> tbl) {
        return (List<Object>) tbl.get("صفوف");
    }

    @SuppressWarnings("unchecked")
    private static List<Object> columnsOf(Map<String, Object> tbl) {
        return (List<Object>) tbl.get("أعمدة");
    }

    public static Object createTable(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "انشئ_جدول");
        String t = needText(a[1], "انشئ_جدول").trim();
        List<Object> cols = needList(a[2], "انشئ_جدول");
        if (t.isEmpty())
            throw err("«انشئ_جدول» اسم الجدول مش فاضي");
        List<Object> names = new ArrayList<>();
        for (Object c : cols) names.add(needText(c, "انشئ_جدول"));
        if (new TreeSet<Object>(names).size() != names.size())
            throw err("«انشئ_جدول» أسماء الأعمدة مكررة");
        if (tablesOf(db).containsKey(t)) return Boolean.FALSE;
        Map<String, Object> tbl = new LinkedHashMap<>();
        tbl.put("أعمدة", names);
        tbl.put("صفوف", new ArrayList<Object>());
        tbl.put("عداد", 0L);
        tablesOf(db).put(t, tbl);
        dbPersist(db, "انشئ_جدول");
        return Boolean.TRUE;
    }

    public static Object dbTables(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "جداول_قاعدة");
        List<Object> out = new ArrayList<>(tablesOf(db).keySet());
        Collections.sort(out, new Comparator<Object>() {
            public int compare(Object x, Object y) {
                return text(x).compareTo(text(y));
            }
        });
        return out;
    }

    private static void checkColumns(Map<String, Object> tbl,
                                     Map<String, Object> row,
                                     String table, String name) {
        List<Object> cols = columnsOf(tbl);
        List<String> unknown = new ArrayList<>();
        for (String k : row.keySet())
            if (!cols.contains(k)) unknown.add(k);
        if (!unknown.isEmpty())
            throw err("«" + name + "» أعمدة مش في جدول «" + table
                    + "»: " + join(unknown, "، "));
    }

    public static Object insertRow(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "أدخل_صف");
        Map<String, Object> tbl = tableOf(db, a[1], "أدخل_صف");
        Map<String, Object> row = needDict(a[2], "أدخل_صف");
        checkColumns(tbl, row, text(a[1]), "أدخل_صف");
        long counter = tbl.get("عداد") instanceof Number
                ? ((Number) tbl.get("عداد")).longValue() + 1 : 1;
        tbl.put("عداد", counter);
        Map<String, Object> record = new LinkedHashMap<>();
        record.put("_معرف", counter);
        for (Object col : columnsOf(tbl))
            record.put(text(col), deepCopy(row.get(text(col))));
        rowsOf(tbl).add(record);
        dbPersist(db, "أدخل_صف");
        return counter;
    }

    private static boolean matches(Map<String, Object> record,
                                   Map<String, Object> where) {
        if (where == null || where.isEmpty()) return true;
        for (Map.Entry<String, Object> e : where.entrySet())
            if (!deepEq(record.get(e.getKey()), e.getValue()))
                return false;
        return true;
    }

    private static int compareValues(Object x, Object y) {
        int rx = sortRank(x), ry = sortRank(y);
        if (rx != ry) return rx < ry ? -1 : 1;
        if (x instanceof Number && y instanceof Number)
            return Double.compare(((Number) x).doubleValue(),
                    ((Number) y).doubleValue());
        if (x instanceof Boolean && y instanceof Boolean)
            return Boolean.compare((Boolean) x, (Boolean) y);
        return text(x).compareTo(text(y));
    }

    private static int sortRank(Object v) {
        if (v == null) return 0;
        if (v instanceof Boolean) return 1;
        if (v instanceof Number) return 2;
        return 3;
    }

    public static Object queryRows(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "استعلم_صفوف");
        Map<String, Object> tbl = tableOf(db, a[1], "استعلم_صفوف");
        Map<String, Object> where = a.length > 2 && a[2] != null
                ? needDict(a[2], "استعلم_صفوف") : null;
        List<Object> rows = new ArrayList<>();
        for (Object r : rowsOf(tbl)) {
            Map<String, Object> record = needDict(r, "استعلم_صفوف");
            if (matches(record, where)) rows.add(deepCopy(record));
        }
        if (a.length > 3 && a[3] != null) {
            String col = needText(a[3], "استعلم_صفوف");
            final boolean desc = col.startsWith("-");
            final String key = desc ? col.substring(1) : col;
            Collections.sort(rows, new Comparator<Object>() {
                @SuppressWarnings("unchecked")
                public int compare(Object x, Object y) {
                    int c = compareValues(
                            ((Map<String, Object>) x).get(key),
                            ((Map<String, Object>) y).get(key));
                    return desc ? -c : c;
                }
            });
        }
        if (a.length > 4 && a[4] != null) {
            long limit = needInt(a[4], "استعلم_صفوف", 0, Long.MAX_VALUE);
            if (rows.size() > limit)
                rows = new ArrayList<>(rows.subList(0, (int) limit));
        }
        return rows;
    }

    public static Object countRows(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "عد_صفوف");
        Map<String, Object> tbl = tableOf(db, a[1], "عد_صفوف");
        Map<String, Object> where = a.length > 2 && a[2] != null
                ? needDict(a[2], "عد_صفوف") : null;
        long count = 0;
        for (Object r : rowsOf(tbl))
            if (matches(needDict(r, "عد_صفوف"), where)) count++;
        return count;
    }

    public static Object updateRows(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "حدث_صفوف");
        Map<String, Object> tbl = tableOf(db, a[1], "حدث_صفوف");
        Map<String, Object> where = needDict(a[2], "حدث_صفوف");
        Map<String, Object> changes = needDict(a[3], "حدث_صفوف");
        checkColumns(tbl, changes, text(a[1]), "حدث_صفوف");
        long count = 0;
        for (Object r : rowsOf(tbl)) {
            Map<String, Object> record = needDict(r, "حدث_صفوف");
            if (matches(record, where)) {
                for (Map.Entry<String, Object> e : changes.entrySet())
                    record.put(e.getKey(), deepCopy(e.getValue()));
                count++;
            }
        }
        if (count > 0) dbPersist(db, "حدث_صفوف");
        return count;
    }

    public static Object deleteRows(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "امسح_صفوف");
        Map<String, Object> tbl = tableOf(db, a[1], "امسح_صفوف");
        Map<String, Object> where = needDict(a[2], "امسح_صفوف");
        List<Object> kept = new ArrayList<>();
        long count = 0;
        for (Object r : rowsOf(tbl)) {
            if (matches(needDict(r, "امسح_صفوف"), where)) count++;
            else kept.add(r);
        }
        tbl.put("صفوف", kept);
        if (count > 0) dbPersist(db, "امسح_صفوف");
        return count;
    }

    public static Object beginTransaction(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "ابدأ_معاملة");
        if (db.get("معاملة") != null)
            throw err("«ابدأ_معاملة» فيه معاملة مفتوحة أصلاً");
        db.put("معاملة", deepCopy(db.get("الجداول")));
        return Boolean.TRUE;
    }

    public static Object commitTransaction(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "ثبت_معاملة");
        if (db.get("معاملة") == null)
            throw err("«ثبت_معاملة» مفيش معاملة مفتوحة");
        db.put("معاملة", null);
        dbPersist(db, "ثبت_معاملة");
        return Boolean.TRUE;
    }

    public static Object rollbackTransaction(Object... a) {
        Map<String, Object> db = dbCheck(a[0], "تراجع_معاملة");
        if (db.get("معاملة") == null)
            throw err("«تراجع_معاملة» مفيش معاملة مفتوحة");
        db.put("الجداول", db.get("معاملة"));
        db.put("معاملة", null);
        return Boolean.TRUE;
    }

    // ---------- سجل ----------
    private static int logLevelValue = 0;
    private static final List<Object> logRing = new ArrayList<>();
    private static final String[] LEVEL_AR =
            {"تصحيح", "معلومات", "تحذير", "خطأ"};

    private static int levelOf(Object v, String name) {
        String s = needText(v, name).trim().toLowerCase(Locale.US);
        if (s.equals("تصحيح") || s.equals("debug")) return 0;
        if (s.equals("معلومات") || s.equals("info")) return 1;
        if (s.equals("تحذير") || s.equals("warn")
                || s.equals("warning")) return 2;
        if (s.equals("خطأ") || s.equals("error")) return 3;
        throw err("«" + name + "» مستوى سجل مش معروف «" + text(v)
                + "» — المتاح: تصحيح/معلومات/تحذير/خطأ");
    }

    public static Object setLogLevel(Object... a) {
        logLevelValue = levelOf(a[0], "عين_مستوى_سجل");
        return LEVEL_AR[logLevelValue];
    }

    public static Object logMessage(Object... a) {
        int level = levelOf(a[0], "سجل_رسالة");
        String message = text(a[1]);
        Map<String, Object> context = a.length > 2 && a[2] != null
                ? needDict(a[2], "سجل_رسالة") : null;
        String suffix = "";
        if (context != null && !context.isEmpty()) {
            List<String> parts = new ArrayList<>();
            for (Map.Entry<String, Object> e : context.entrySet())
                parts.add(e.getKey() + "=" + text(e.getValue()));
            suffix = " {" + join(parts, "، ") + "}";
        }
        String formatted = "[" + LEVEL_AR[level] + "] " + message + suffix;
        if (level < logLevelValue) return "";
        Map<String, Object> entry = new LinkedHashMap<>();
        entry.put("مستوى", LEVEL_AR[level]);
        entry.put("رسالة", message);
        entry.put("سياق", context == null
                ? new LinkedHashMap<String, Object>() : deepCopy(context));
        entry.put("وقت_ملي", System.currentTimeMillis());
        entry.put("سطر", formatted);
        synchronized (logRing) {
            logRing.add(entry);
            while (logRing.size() > 500) logRing.remove(0);
        }
        return formatted;
    }

    public static Object recentLogs(Object... a) {
        long n = a.length > 0 && a[0] != null
                ? needInt(a[0], "سجلات_أخيرة", 0, Long.MAX_VALUE) : 20;
        synchronized (logRing) {
            int from = (int) Math.max(0, logRing.size() - n);
            return deepCopy(new ArrayList<>(
                    logRing.subList(from, logRing.size())));
        }
    }

    public static Object clearLogs(Object... a) {
        synchronized (logRing) {
            logRing.clear();
        }
        return Boolean.TRUE;
    }

    public static Object logToFile(Object... a) {
        String formatted = (String) logMessage(a[1], a[2]);
        if (formatted.isEmpty()) return "";
        File full = safePath(needText(a[0], "سجل_في_ملف"),
                "سجل_في_ملف", true);
        writeAll(full, (formatted + "\n")
                .getBytes(StandardCharsets.UTF_8), true);
        return formatted;
    }

    // ---------- اختبار ----------
    private static RuntimeException assertFail(String name, String detail) {
        return err("تأكد فشل في «" + name + "»: " + detail);
    }

    public static Object assertGreater(Object... a) {
        double x = needNum(a[0], "تأكد_أكبر");
        double y = needNum(a[1], "تأكد_أكبر");
        if (!(x > y))
            throw assertFail("تأكد_أكبر", a.length > 2 && a[2] != null
                    ? text(a[2])
                    : text(a[0]) + " مش أكبر من " + text(a[1]));
        return Boolean.TRUE;
    }

    public static Object assertLess(Object... a) {
        double x = needNum(a[0], "تأكد_أصغر");
        double y = needNum(a[1], "تأكد_أصغر");
        if (!(x < y))
            throw assertFail("تأكد_أصغر", a.length > 2 && a[2] != null
                    ? text(a[2])
                    : text(a[0]) + " مش أصغر من " + text(a[1]));
        return Boolean.TRUE;
    }

    public static Object assertBetween(Object... a) {
        double x = needNum(a[0], "تأكد_بين");
        double lo = needNum(a[1], "تأكد_بين");
        double hi = needNum(a[2], "تأكد_بين");
        if (x < lo || x > hi)
            throw assertFail("تأكد_بين", text(a[0]) + " بره النطاق "
                    + text(a[1]) + ".." + text(a[2]));
        return Boolean.TRUE;
    }

    public static Object assertType(Object... a) {
        String type = needText(a[1], "تأكد_نوع").trim();
        boolean ok;
        if (type.equals("نص")) ok = a[0] instanceof String;
        else if (type.equals("قائمة")) ok = a[0] instanceof List;
        else if (type.equals("قاموس")) ok = a[0] instanceof Map;
        else if (type.equals("رقم"))
            ok = a[0] instanceof Number && !(a[0] instanceof Boolean);
        else if (type.equals("منطقي")) ok = a[0] instanceof Boolean;
        else if (type.equals("فارغ")) ok = a[0] == null;
        else throw err("«تأكد_نوع» نوع مش معروف «" + text(a[1])
                + "» — المتاح: نص/رقم/قائمة/قاموس/منطقي/فارغ");
        if (!ok)
            throw assertFail("تأكد_نوع",
                    "القيمة «" + text(a[0]) + "» مش " + type);
        return Boolean.TRUE;
    }

    private static boolean isEmptyValue(Object v) {
        return v == null
                || (v instanceof String && ((String) v).isEmpty())
                || (v instanceof List && ((List<?>) v).isEmpty())
                || (v instanceof Map && ((Map<?, ?>) v).isEmpty());
    }

    public static Object assertEmpty(Object... a) {
        if (!isEmptyValue(a[0]))
            throw assertFail("تأكد_فارغ",
                    "القيمة «" + text(a[0]) + "» مش فارغة");
        return Boolean.TRUE;
    }

    public static Object assertNotEmpty(Object... a) {
        if (isEmptyValue(a[0]))
            throw assertFail("تأكد_مش_فارغ", "القيمة فارغة");
        return Boolean.TRUE;
    }

    public static Object createSpy(Object... a) {
        Map<String, Object> spy = new LinkedHashMap<>();
        spy.put("نداءات", new ArrayList<Object>());
        spy.put("قيمة_رجوع", a.length > 0 ? deepCopy(a[0]) : null);
        return spy;
    }

    public static Object callSpy(Object... a) {
        Map<String, Object> spy = needDict(a[0], "نادي_جاسوس");
        if (!spy.containsKey("نداءات"))
            throw err("«نادي_جاسوس» مستنية جاسوس من «انشئ_جاسوس»");
        Object recorded = a.length > 1 && a[1] != null
                ? deepCopy(needList(a[1], "نادي_جاسوس"))
                : new ArrayList<Object>();
        @SuppressWarnings("unchecked")
        List<Object> calls = (List<Object>) spy.get("نداءات");
        calls.add(recorded);
        return deepCopy(spy.get("قيمة_رجوع"));
    }

    public static Object assertCalls(Object... a) {
        Map<String, Object> spy = needDict(a[0], "تأكد_نداءات");
        long n = needInt(a[1], "تأكد_نداءات", 0, Long.MAX_VALUE);
        Object calls = spy.get("نداءات");
        long actual = calls instanceof List ? ((List<?>) calls).size() : 0;
        if (actual != n)
            throw assertFail("تأكد_نداءات",
                    "اتنادى " + actual + " مرة، المتوقع " + n);
        return Boolean.TRUE;
    }
}
