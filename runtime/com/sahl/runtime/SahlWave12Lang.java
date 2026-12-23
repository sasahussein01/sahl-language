package com.sahl.runtime;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * موجة 1.2 (مسار A) في سهل: مكتبة قياسية نقية — فلوس عشرية
 * دقيقة، تواريخ ISO، نصوص، مجموعات، تحقق مصري/عام، ترميز،
 * مسار JSON، تأخير إعادة، محدد معدل، ذاكرة LRU، آلة حالات.
 * مرآة sahl_lang/wave12_lang.py بنفس الدلالات والأخطاء العربية.
 * حدود: الرقم القومي تحقق بنيوي بس (رقم التحقق الأخير مش
 * موثق رسمياً)، والهاش مش توقيع ولا تشفير كلمات سر.
 */
public final class SahlWave12Lang {
    private SahlWave12Lang() {}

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

    private static Object norm(double d) {
        if (d == Math.floor(d) && Math.abs(d) < 9e15) return (long) d;
        return d;
    }

    private static double num(Object v, String name) {
        if (!(v instanceof Number) || v instanceof Boolean)
            throw new RuntimeException("«" + name + "» بتاخد رقم، جالها «"
                    + text(v) + "»");
        return ((Number) v).doubleValue();
    }

    private static long intNum(Object v, String name, long lo, long hi) {
        double d = num(v, name);
        if (d != Math.floor(d))
            throw new RuntimeException("«" + name
                    + "» بتاخد عدد صحيح، جالها " + text(v));
        long n = (long) d;
        if (n < lo) throw new RuntimeException("«" + name + "» لازم تكون "
                + lo + " أو أكتر، جالها " + n);
        if (n > hi) throw new RuntimeException("«" + name + "» لازم تكون "
                + hi + " أو أقل، جالها " + n);
        return n;
    }

    private static String needText(Object v, String name) {
        if (!(v instanceof String))
            throw new RuntimeException("«" + name + "» بتاخد نص، جالها «"
                    + text(v) + "»");
        return (String) v;
    }

    @SuppressWarnings("unchecked")
    private static List<Object> needList(Object v, String name) {
        if (!(v instanceof List))
            throw new RuntimeException("«" + name + "» بتاخد قائمة، جالها «"
                    + text(v) + "»");
        return (List<Object>) v;
    }

    @SuppressWarnings("unchecked")
    private static Map<Object, Object> needMap(Object v, String name) {
        if (!(v instanceof Map))
            throw new RuntimeException("«" + name + "» بتاخد قاموس، جالها «"
                    + text(v) + "»");
        return (Map<Object, Object>) v;
    }

    private static String latinDigits(String s) {
        StringBuilder sb = new StringBuilder(s.length());
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c >= '٠' && c <= '٩') sb.append((char) ('0' + c - '٠'));
            else if (c >= '۰' && c <= '۹') sb.append((char) ('0' + c - '۰'));
            else sb.append(c);
        }
        return sb.toString();
    }

    private static Object hashable(Object v) {
        if (v instanceof Double || v instanceof Float) {
            double d = ((Number) v).doubleValue();
            if (d == Math.floor(d) && Math.abs(d) < 9e15) return (long) d;
            return v;
        }
        if (v == null || v instanceof String || v instanceof Number
                || v instanceof Boolean) return v;
        return text(v);
    }

    // ---------- فلوس دقيقة ----------
    private static final Pattern MONEY_RE = Pattern.compile(
            "^[+-]?(\\d{1,3}(,\\d{3})+|\\d+)(\\.\\d+)?$|^[+-]?\\.\\d+$");

    private static BigDecimal decimal(Object v, String name) {
        if (v instanceof Number && !(v instanceof Boolean)) {
            if (v instanceof Double || v instanceof Float) {
                double d = ((Number) v).doubleValue();
                if (Double.isNaN(d) || Double.isInfinite(d))
                    throw new RuntimeException("«" + name
                            + "» مبلغ مش صالح: «" + text(v) + "»");
                return BigDecimal.valueOf(d);
            }
            return BigDecimal.valueOf(((Number) v).longValue());
        }
        if (v instanceof String) {
            String s = latinDigits(((String) v).trim()).replace(" ", "");
            if (!MONEY_RE.matcher(s).matches())
                throw new RuntimeException("«" + name
                        + "» مبلغ عشري مش صالح: «" + v
                        + "» — مثال: \"1234.50\"");
            return new BigDecimal(s.replace(",", ""));
        }
        throw new RuntimeException("«" + name
                + "» بتاخد مبلغ عشري (نص أو رقم)، جالها «" + text(v) + "»");
    }

    private static int scale(Object v, String name) {
        return (int) intNum(v, name, 0, 12);
    }

    private static String moneyStr(BigDecimal d, Integer sc) {
        if (sc != null)
            return d.setScale(sc, RoundingMode.HALF_UP).toPlainString();
        if (d.signum() == 0) return "0";
        return d.stripTrailingZeros().toPlainString();
    }

    public static Object moneyAdd(Object a, Object b, Object... rest) {
        BigDecimal d = decimal(a, "اجمع_فلوس").add(decimal(b, "اجمع_فلوس"));
        return moneyStr(d, rest.length > 0 ? scale(rest[0], "اجمع_فلوس") : null);
    }

    public static Object moneySub(Object a, Object b, Object... rest) {
        BigDecimal d = decimal(a, "اطرح_فلوس")
                .subtract(decimal(b, "اطرح_فلوس"));
        return moneyStr(d, rest.length > 0 ? scale(rest[0], "اطرح_فلوس") : null);
    }

    public static Object moneyMul(Object a, Object b, Object... rest) {
        BigDecimal d = decimal(a, "اضرب_فلوس")
                .multiply(decimal(b, "اضرب_فلوس"));
        return moneyStr(d, rest.length > 0 ? scale(rest[0], "اضرب_فلوس") : null);
    }

    public static Object moneyDiv(Object a, Object b, Object... rest) {
        BigDecimal x = decimal(a, "اقسم_فلوس");
        BigDecimal y = decimal(b, "اقسم_فلوس");
        if (y.signum() == 0)
            throw new RuntimeException("«اقسم_فلوس»: قسمة على صفر");
        int sc = rest.length > 0 ? scale(rest[0], "اقسم_فلوس") : 2;
        return x.divide(y, sc, RoundingMode.HALF_UP).toPlainString();
    }

    public static Object moneyRound(Object a, Object... rest) {
        int sc = rest.length > 0 ? scale(rest[0], "قرب_فلوس") : 2;
        String mode = rest.length > 1 ? text(rest[1]).trim() : "half_up";
        RoundingMode rm;
        if (mode.equals("half_up") || mode.equals("نص_لفوق"))
            rm = RoundingMode.HALF_UP;
        else if (mode.equals("half_even") || mode.equals("نص_زوجي"))
            rm = RoundingMode.HALF_EVEN;
        else if (mode.equals("down") || mode.equals("لتحت")
                || mode.equals("قطع")) rm = RoundingMode.DOWN;
        else if (mode.equals("up") || mode.equals("لفوق"))
            rm = RoundingMode.UP;
        else throw new RuntimeException("«قرب_فلوس» وضع تقريب مش معروف «"
                + mode + "» — المتاح: half_up/half_even/down/up "
                + "(نص_لفوق/نص_زوجي/قطع/لفوق)");
        return decimal(a, "قرب_فلوس").setScale(sc, rm).toPlainString();
    }

    public static Object moneyFormat(Object a, Object... rest) {
        String currency = rest.length > 0 ? text(rest[0]).trim() : "ج.م";
        int sc = rest.length > 1 ? scale(rest[1], "نسق_فلوس") : 2;
        BigDecimal d = decimal(a, "نسق_فلوس")
                .setScale(sc, RoundingMode.HALF_UP);
        String plain = d.abs().toPlainString();
        String intPart = plain, fracPart = "";
        int dot = plain.indexOf('.');
        if (dot >= 0) {
            intPart = plain.substring(0, dot);
            fracPart = plain.substring(dot);
        }
        StringBuilder grouped = new StringBuilder();
        for (int i = 0; i < intPart.length(); i++) {
            if (i > 0 && (intPart.length() - i) % 3 == 0) grouped.append(',');
            grouped.append(intPart.charAt(i));
        }
        String s = (d.signum() < 0 ? "-" : "") + grouped + fracPart;
        return currency.isEmpty() ? s : s + " " + currency;
    }

    public static Object moneySplit(Object a, Object parts, Object... rest) {
        long n = intNum(parts, "قسم_فلوس", 1, 100000);
        int sc = rest.length > 0 ? scale(rest[0], "قسم_فلوس") : 2;
        BigDecimal total = decimal(a, "قسم_فلوس")
                .setScale(sc, RoundingMode.HALF_UP);
        if (total.abs().compareTo(new BigDecimal("9000000000000000")) > 0)
            throw new RuntimeException(
                    "«قسم_فلوس» المبلغ أكبر من حد التقسيم الدقيق");
        BigDecimal unit = BigDecimal.ONE.scaleByPowerOfTen(-sc);
        long cents = total.divide(unit).longValueExact();
        long sign = cents < 0 ? -1 : 1;
        long base = Math.abs(cents) / n, rem = Math.abs(cents) % n;
        List<Object> out = new ArrayList<Object>();
        for (long i = 0; i < n; i++) {
            BigDecimal share = unit.multiply(BigDecimal.valueOf(
                    sign * (base + (i < rem ? 1 : 0))));
            out.add(share.setScale(sc).toPlainString());
        }
        return out;
    }

    public static Object moneyNumber(Object a) {
        return norm(decimal(a, "فلوس_رقم").doubleValue());
    }

    // ---------- تواريخ (حساب مدني من غير مناطق زمنية) ----------
    private static final String[] WEEKDAYS = {"الاثنين", "الثلاثاء",
            "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"};
    private static final String[] MONTHS = {"يناير", "فبراير", "مارس",
            "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر",
            "أكتوبر", "نوفمبر", "ديسمبر"};
    private static final Pattern DATE_RE = Pattern.compile(
            "^(\\d{4})-(\\d{1,2})-(\\d{1,2})"
            + "(?:[ T](\\d{1,2}):(\\d{2})(?::(\\d{2}))?)?$");

    private static boolean leap(int y) {
        return y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);
    }

    private static int daysInMonth(int y, int m) {
        int[] d = {31, leap(y) ? 29 : 28, 31, 30, 31, 30,
                   31, 31, 30, 31, 30, 31};
        return d[m - 1];
    }

    /** {سنة، شهر، يوم، ساعة، دقيقة، ثانية، فيه_وقت} */
    private static int[] parseDate(Object v, String name) {
        String s = latinDigits(needText(v, name).trim());
        Matcher m = DATE_RE.matcher(s);
        if (!m.matches())
            throw new RuntimeException("«" + name
                    + "» بتاخد تاريخ ISO زي \"2026-12-23\" أو "
                    + "\"2026-12-23 14:30:00\"، جالها «" + v + "»");
        int y = Integer.parseInt(m.group(1));
        int mo = Integer.parseInt(m.group(2));
        int d = Integer.parseInt(m.group(3));
        if (y < 1 || mo < 1 || mo > 12 || d < 1 || d > daysInMonth(y, mo))
            throw new RuntimeException("«" + name
                    + "» تاريخ مش موجود في التقويم: «" + v + "»");
        int[] out = {y, mo, d, 0, 0, 0, 0};
        if (m.group(4) != null) {
            out[3] = Integer.parseInt(m.group(4));
            out[4] = Integer.parseInt(m.group(5));
            out[5] = m.group(6) == null ? 0 : Integer.parseInt(m.group(6));
            out[6] = 1;
            if (out[3] > 23 || out[4] > 59 || out[5] > 59)
                throw new RuntimeException("«" + name
                        + "» وقت مش صالح في «" + v + "»");
        }
        return out;
    }

    private static long daysFromCivil(int y, int m, int d) {
        int yy = m <= 2 ? y - 1 : y;
        long era = Math.floorDiv(yy, 400);
        int yoe = (int) (yy - era * 400);
        int mp = (m + 9) % 12;
        int doy = (153 * mp + 2) / 5 + d - 1;
        int doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
        return era * 146097 + doe - 719468;
    }

    private static int[] civilFromDays(long z) {
        z += 719468;
        long era = Math.floorDiv(z, 146097);
        int doe = (int) (z - era * 146097);
        int yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
        int y = (int) (yoe + era * 400);
        int doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
        int mp = (5 * doy + 2) / 153;
        int d = doy - (153 * mp + 2) / 5 + 1;
        int m = mp < 10 ? mp + 3 : mp - 9;
        return new int[]{m <= 2 ? y + 1 : y, m, d};
    }

    private static String fmtDate(int y, int mo, int d, int[] tod) {
        String s = String.format("%04d-%02d-%02d", y, mo, d);
        if (tod != null && tod[6] == 1)
            s += String.format(" %02d:%02d:%02d", tod[3], tod[4], tod[5]);
        return s;
    }

    public static Object dateAddDays(Object v, Object days) {
        int[] p = parseDate(v, "زود_أيام");
        long n = intNum(days, "زود_أيام",
                Long.MIN_VALUE / 2, Long.MAX_VALUE / 2);
        int[] c = civilFromDays(daysFromCivil(p[0], p[1], p[2]) + n);
        return fmtDate(c[0], c[1], c[2], p);
    }

    public static Object dateAddMonths(Object v, Object months) {
        int[] p = parseDate(v, "زود_شهور");
        long n = intNum(months, "زود_شهور",
                Long.MIN_VALUE / 2, Long.MAX_VALUE / 2);
        long total = (long) p[0] * 12 + p[1] - 1 + n;
        long y = Math.floorDiv(total, 12);
        int mo = (int) Math.floorMod(total, 12) + 1;
        if (y < 1 || y > 9999)
            throw new RuntimeException(
                    "«زود_شهور» النتيجة بره نطاق السنين 1..9999");
        int d = Math.min(p[2], daysInMonth((int) y, mo));
        return fmtDate((int) y, mo, d, p);
    }

    public static Object dateDiffDays(Object a, Object b) {
        int[] pa = parseDate(a, "فرق_أيام");
        int[] pb = parseDate(b, "فرق_أيام");
        return daysFromCivil(pa[0], pa[1], pa[2])
                - daysFromCivil(pb[0], pb[1], pb[2]);
    }

    public static Object dateWeekday(Object v) {
        int[] p = parseDate(v, "يوم_الأسبوع_تاريخ");
        long days = daysFromCivil(p[0], p[1], p[2]);
        return WEEKDAYS[(int) Math.floorMod(days + 3, 7)];
    }

    public static Object dateFormat(Object v, Object... rest) {
        int[] p = parseDate(v, "نسق_تاريخ");
        String out = rest.length > 0
                ? needText(rest[0], "نسق_تاريخ") : "%Y-%m-%d";
        long days = daysFromCivil(p[0], p[1], p[2]);
        out = out.replace("{شهر_اسم}", MONTHS[p[1] - 1]);
        out = out.replace("{يوم_اسم}",
                WEEKDAYS[(int) Math.floorMod(days + 3, 7)]);
        out = out.replace("%Y", String.format("%04d", p[0]));
        out = out.replace("%m", String.format("%02d", p[1]));
        out = out.replace("%d", String.format("%02d", p[2]));
        out = out.replace("%H", String.format("%02d", p[3]));
        out = out.replace("%M", String.format("%02d", p[4]));
        out = out.replace("%S", String.format("%02d", p[5]));
        return out;
    }

    public static Object isLeapYear(Object v) {
        int y = v instanceof String
                ? parseDate(v, "هل_سنة_كبيسة")[0]
                : (int) intNum(v, "هل_سنة_كبيسة", 1, 9999);
        return leap(y);
    }

    // ---------- نصوص ----------
    public static Object slugify(Object v) {
        String s = latinDigits(needText(v, "رابط_نصي")).toLowerCase();
        StringBuilder out = new StringBuilder();
        boolean dash = false;
        for (int i = 0; i < s.length();) {
            int cp = s.codePointAt(i);
            i += Character.charCount(cp);
            if (Character.isLetterOrDigit(cp)) {
                if (dash && out.length() > 0) out.append('-');
                dash = false;
                out.appendCodePoint(cp);
            } else dash = true;
        }
        return out.toString();
    }

    public static Object wrapText(Object v, Object width) {
        int w = (int) intNum(width, "لف_نص", 1, 10000);
        String text = needText(v, "لف_نص");
        List<String> lines = new ArrayList<String>();
        for (String para : text.split("\n", -1)) {
            String[] words = para.trim().isEmpty()
                    ? new String[0] : para.trim().split("\\s+");
            if (words.length == 0) { lines.add(""); continue; }
            String cur = "";
            for (String word : words) {
                while (word.length() > w) {
                    if (!cur.isEmpty()) { lines.add(cur); cur = ""; }
                    lines.add(word.substring(0, w));
                    word = word.substring(w);
                }
                if (cur.isEmpty()) cur = word;
                else if (cur.length() + 1 + word.length() <= w)
                    cur += " " + word;
                else { lines.add(cur); cur = word; }
            }
            if (!cur.isEmpty()) lines.add(cur);
        }
        return String.join("\n", lines);
    }

    public static Object levenshtein(Object a, Object b) {
        int[] x = needText(a, "مسافة_تعديل").codePoints().toArray();
        int[] y = needText(b, "مسافة_تعديل").codePoints().toArray();
        if (x.length > 2000 || y.length > 2000)
            throw new RuntimeException(
                    "«مسافة_تعديل» النص أطول من 2000 حرف");
        int[] prev = new int[y.length + 1];
        for (int j = 0; j <= y.length; j++) prev[j] = j;
        for (int i = 1; i <= x.length; i++) {
            int[] cur = new int[y.length + 1];
            cur[0] = i;
            for (int j = 1; j <= y.length; j++) {
                cur[j] = Math.min(Math.min(prev[j] + 1, cur[j - 1] + 1),
                        prev[j - 1] + (x[i - 1] == y[j - 1] ? 0 : 1));
            }
            prev = cur;
        }
        return (long) prev[y.length];
    }

    public static Object textSimilarity(Object a, Object b) {
        String x = needText(a, "تشابه_نص");
        String y = needText(b, "تشابه_نص");
        int lx = x.codePointCount(0, x.length());
        int ly = y.codePointCount(0, y.length());
        if (lx == 0 && ly == 0) return 1L;
        long dist = (Long) levenshtein(x, y);
        double ratio = 1.0 - (double) dist / Math.max(lx, ly);
        return norm(Math.round(ratio * 10000.0) / 10000.0);
    }

    public static Object extractNumbers(Object v) {
        String s = latinDigits(needText(v, "استخرج_أرقام"))
                .replace('٫', '.');
        Matcher m = Pattern.compile("[+-]?\\d+(?:\\.\\d+)?").matcher(s);
        List<Object> out = new ArrayList<Object>();
        while (m.find()) out.add(norm(Double.parseDouble(m.group())));
        return out;
    }

    public static Object extractEmails(Object v) {
        String s = needText(v, "استخرج_إيميلات");
        Matcher m = Pattern.compile(
                "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}")
                .matcher(s);
        List<Object> out = new ArrayList<Object>();
        java.util.Set<String> seen = new java.util.HashSet<String>();
        while (m.find()) {
            if (seen.add(m.group().toLowerCase())) out.add(m.group());
        }
        return out;
    }

    // ---------- مجموعات ----------
    public static Object chunkList(Object v, Object size) {
        List<Object> items = needList(v, "قطع_قائمة");
        int n = (int) intNum(size, "قطع_قائمة", 1, Integer.MAX_VALUE);
        List<Object> out = new ArrayList<Object>();
        for (int i = 0; i < items.size(); i += n)
            out.add(new ArrayList<Object>(
                    items.subList(i, Math.min(items.size(), i + n))));
        return out;
    }

    public static Object windowList(Object v, Object size, Object... rest) {
        List<Object> items = needList(v, "نوافذ_قائمة");
        int n = (int) intNum(size, "نوافذ_قائمة", 1, Integer.MAX_VALUE);
        int step = rest.length > 0
                ? (int) intNum(rest[0], "نوافذ_قائمة", 1, Integer.MAX_VALUE)
                : 1;
        List<Object> out = new ArrayList<Object>();
        for (int i = 0; i + n <= items.size(); i += step)
            out.add(new ArrayList<Object>(items.subList(i, i + n)));
        return out;
    }

    public static Object zipLists(Object a, Object b) {
        List<Object> x = needList(a, "ازوج_قوائم");
        List<Object> y = needList(b, "ازوج_قوائم");
        List<Object> out = new ArrayList<Object>();
        for (int i = 0; i < Math.min(x.size(), y.size()); i++) {
            List<Object> pair = new ArrayList<Object>();
            pair.add(x.get(i)); pair.add(y.get(i));
            out.add(pair);
        }
        return out;
    }

    private static Object keyOf(Object item, String key) {
        if (key == null) return item;
        if (item instanceof Map) return ((Map<?, ?>) item).get(key);
        return null;
    }

    public static Object groupByKey(Object v, Object key) {
        List<Object> items = needList(v, "جمع_حسب_مفتاح");
        String k = needText(key, "جمع_حسب_مفتاح");
        Map<Object, Object> out = new LinkedHashMap<Object, Object>();
        for (Object item : items) {
            Object gk = hashable(keyOf(item, k));
            @SuppressWarnings("unchecked")
            List<Object> bucket = (List<Object>) out.get(gk);
            if (bucket == null) {
                bucket = new ArrayList<Object>();
                out.put(gk, bucket);
            }
            bucket.add(item);
        }
        return out;
    }

    private static void flattenInto(List<Object> items, long depth,
                                    List<Object> out) {
        for (Object item : items) {
            if (item instanceof List && depth != 0) {
                @SuppressWarnings("unchecked")
                List<Object> sub = (List<Object>) item;
                flattenInto(sub, depth > 0 ? depth - 1 : -1, out);
            } else out.add(item);
        }
    }

    public static Object flattenList(Object v, Object... rest) {
        List<Object> items = needList(v, "بسط_قائمة");
        long depth = rest.length > 0
                ? intNum(rest[0], "بسط_قائمة", -1, Integer.MAX_VALUE) : 1;
        List<Object> out = new ArrayList<Object>();
        flattenInto(items, depth, out);
        return out;
    }

    public static Object uniqueBy(Object v, Object... rest) {
        List<Object> items = needList(v, "فريد_حسب");
        String k = rest.length > 0 ? needText(rest[0], "فريد_حسب") : null;
        java.util.Set<String> seen = new java.util.HashSet<String>();
        List<Object> out = new ArrayList<Object>();
        for (Object item : items) {
            Object marker = hashable(keyOf(item, k));
            String tag = (marker == null ? "null"
                    : marker.getClass().getSimpleName()) + ":" + text(marker);
            if (seen.add(tag)) out.add(item);
        }
        return out;
    }

    public static Object frequencies(Object v) {
        List<Object> items = needList(v, "تكرارات_قائمة");
        Map<Object, Object> out = new LinkedHashMap<Object, Object>();
        for (Object item : items) {
            Object k = hashable(item);
            Long count = (Long) out.get(k);
            out.put(k, count == null ? 1L : count + 1);
        }
        return out;
    }

    private static int cmpValues(Object a, Object b) {
        int ra = a instanceof Boolean ? 2 : a instanceof Number ? 0 : 1;
        int rb = b instanceof Boolean ? 2 : b instanceof Number ? 0 : 1;
        if (ra != rb) return Integer.compare(ra, rb);
        if (ra == 0) return Double.compare(
                ((Number) a).doubleValue(), ((Number) b).doubleValue());
        if (ra == 2) return Boolean.compare((Boolean) a, (Boolean) b);
        return text(a).compareTo(text(b));
    }

    public static Object binarySearch(Object v, Object target) {
        List<Object> items = needList(v, "بحث_ثنائي");
        int lo = 0, hi = items.size() - 1;
        while (lo <= hi) {
            int mid = (lo + hi) >>> 1;
            int c = cmpValues(items.get(mid), target);
            if (c == 0) return (long) mid;
            if (c < 0) lo = mid + 1; else hi = mid - 1;
        }
        return -1L;
    }

    public static Object sortByKey(Object v, Object key, Object... rest) {
        List<Object> items = needList(v, "رتب_حسب_مفتاح");
        final String k = needText(key, "رتب_حسب_مفتاح");
        final boolean desc = rest.length > 0 && rest[0] != null
                && !Boolean.FALSE.equals(rest[0])
                && !(rest[0] instanceof Number
                        && ((Number) rest[0]).doubleValue() == 0)
                && !(rest[0] instanceof String
                        && ((String) rest[0]).isEmpty());
        List<Object> present = new ArrayList<Object>();
        List<Object> missing = new ArrayList<Object>();
        for (Object item : items) {
            if (keyOf(item, k) == null) missing.add(item);
            else present.add(item);
        }
        Collections.sort(present, new Comparator<Object>() {
            public int compare(Object x, Object y) {
                int c = cmpValues(keyOf(x, k), keyOf(y, k));
                return desc ? -c : c;
            }
        });
        present.addAll(missing);
        return present;
    }

    // ---------- تحقق ----------
    private static final Pattern EG_MOBILE =
            Pattern.compile("^01[0125]\\d{8}$");

    private static String egMobileDigits(Object v, String name) {
        String s = latinDigits(needText(v, name))
                .replaceAll("[\\s\\-()]", "");
        if (s.startsWith("+20")) s = "0" + s.substring(3);
        else if (s.startsWith("0020")) s = "0" + s.substring(4);
        else if (s.startsWith("20") && s.length() == 12)
            s = "0" + s.substring(2);
        return s;
    }

    public static Object validEgyptianPhone(Object v) {
        return v instanceof String
                && EG_MOBILE.matcher(egMobileDigits(v, "هل_موبايل_مصري"))
                        .matches();
    }

    public static Object normalizeEgyptianPhone(Object v) {
        String s = egMobileDigits(v, "طبع_موبايل_مصري");
        if (!EG_MOBILE.matcher(s).matches())
            throw new RuntimeException("«طبع_موبايل_مصري» مش رقم موبايل "
                    + "مصري صالح: «" + v + "» — لازم 11 رقم يبدأ "
                    + "010/011/012/015");
        return "+20" + s.substring(1);
    }

    private static boolean validLabels(String[] labels) {
        Pattern label = Pattern.compile(
                "[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?");
        if (labels.length < 2) return false;
        for (String x : labels)
            if (!label.matcher(x).matches()) return false;
        return Pattern.compile("[A-Za-z]{2,}")
                .matcher(labels[labels.length - 1]).matches();
    }

    public static Object validEmail(Object v) {
        if (!(v instanceof String)) return false;
        String s = ((String) v).trim();
        if (s.length() > 254 || s.contains("..")) return false;
        Matcher m = Pattern.compile(
                "([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+)").matcher(s);
        if (!m.matches() || m.group(1).startsWith(".")
                || m.group(1).endsWith(".")) return false;
        return validLabels(m.group(2).split("\\."));
    }

    public static Object validUrl(Object v) {
        if (!(v instanceof String)) return false;
        String s = ((String) v).trim();
        Matcher m = Pattern.compile(
                "(https?)://([A-Za-z0-9.-]+)(:\\d{1,5})?([/?#]\\S*)?")
                .matcher(s);
        if (!m.matches() || s.contains(" ")) return false;
        if (m.group(2).equals("localhost")) return true;
        return validLabels(m.group(2).split("\\."));
    }

    public static Object validIban(Object v) {
        if (!(v instanceof String)) return false;
        String s = ((String) v).replaceAll("\\s", "").toUpperCase();
        if (!Pattern.compile("[A-Z]{2}\\d{2}[A-Z0-9]{11,30}")
                .matcher(s).matches()) return false;
        if (s.startsWith("EG") && s.length() != 29) return false;
        String rearranged = s.substring(4) + s.substring(0, 4);
        long mod = 0;
        for (int i = 0; i < rearranged.length(); i++) {
            char c = rearranged.charAt(i);
            if (Character.isLetter(c)) {
                int val = c - 'A' + 10;
                mod = (mod * 10 + val / 10) % 97;
                mod = (mod * 10 + val % 10) % 97;
            } else mod = (mod * 10 + (c - '0')) % 97;
        }
        return mod == 1;
    }

    private static final java.util.Set<String> GOVERNORATES =
            new java.util.HashSet<String>(java.util.Arrays.asList(
                    "01", "02", "03", "04", "11", "12", "13", "14", "15",
                    "16", "17", "18", "19", "21", "22", "23", "24", "25",
                    "26", "27", "28", "29", "31", "32", "33", "34", "35",
                    "88"));

    /** {ميلاد ISO، نوع، محافظة} أو null — بنيوي بس. */
    private static String[] egyptianIdParts(Object v) {
        if (!(v instanceof String)) return null;
        String s = latinDigits(((String) v).replaceAll("\\s", ""));
        if (!Pattern.compile("\\d{14}").matcher(s).matches()
                || (s.charAt(0) != '2' && s.charAt(0) != '3')) return null;
        int year = (s.charAt(0) == '2' ? 1900 : 2000)
                + Integer.parseInt(s.substring(1, 3));
        int mo = Integer.parseInt(s.substring(3, 5));
        int d = Integer.parseInt(s.substring(5, 7));
        if (mo < 1 || mo > 12 || d < 1 || d > daysInMonth(year, mo))
            return null;
        String gov = s.substring(7, 9);
        if (!GOVERNORATES.contains(gov)) return null;
        String gender = (s.charAt(12) - '0') % 2 == 1 ? "ذكر" : "أنثى";
        return new String[]{String.format("%04d-%02d-%02d", year, mo, d),
                gender, gov};
    }

    public static Object validEgyptianId(Object v) {
        return egyptianIdParts(v) != null;
    }

    public static Object egyptianIdInfo(Object v) {
        String[] parts = egyptianIdParts(v);
        if (parts == null)
            throw new RuntimeException("«معلومات_رقم_قومي» رقم قومي "
                    + "بنيوياً مش صالح: «" + v + "» (14 رقم، قرن 2/3، "
                    + "تاريخ ميلاد ومحافظة صالحين)");
        Map<Object, Object> out = new LinkedHashMap<Object, Object>();
        out.put("تاريخ_الميلاد", parts[0]);
        out.put("النوع", parts[1]);
        out.put("كود_المحافظة", parts[2]);
        return out;
    }

    // ---------- ترميز/هاش ----------
    public static Object uuidNew() {
        return UUID.randomUUID().toString();
    }

    public static Object hashHex(Object v, Object... rest) {
        String algo = (rest.length > 0 ? text(rest[0]) : "sha256")
                .trim().toLowerCase().replace("-", "");
        String jca;
        if (algo.equals("md5")) jca = "MD5";
        else if (algo.equals("sha1")) jca = "SHA-1";
        else if (algo.equals("sha256")) jca = "SHA-256";
        else if (algo.equals("sha512")) jca = "SHA-512";
        else throw new RuntimeException("«هاش_نص» خوارزمية مش معروفة «"
                + algo + "» — المتاح: md5/sha1/sha256/sha512");
        try {
            byte[] digest = MessageDigest.getInstance(jca).digest(
                    needText(v, "هاش_نص").getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : digest) sb.append(String.format("%02x", b));
            return sb.toString();
        } catch (java.security.NoSuchAlgorithmException e) {
            throw new RuntimeException("«هاش_نص» الخوارزمية مش متاحة");
        }
    }

    private static final String B64 =
            "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
            + "0123456789+/";

    public static Object base64Text(Object v) {
        byte[] data = needText(v, "ترميز_اساس64_نص")
                .getBytes(StandardCharsets.UTF_8);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < data.length; i += 3) {
            int b0 = data[i] & 0xFF;
            int b1 = i + 1 < data.length ? data[i + 1] & 0xFF : 0;
            int b2 = i + 2 < data.length ? data[i + 2] & 0xFF : 0;
            sb.append(B64.charAt(b0 >> 2));
            sb.append(B64.charAt(((b0 & 3) << 4) | (b1 >> 4)));
            sb.append(i + 1 < data.length
                    ? B64.charAt(((b1 & 15) << 2) | (b2 >> 6)) : '=');
            sb.append(i + 2 < data.length ? B64.charAt(b2 & 63) : '=');
        }
        return sb.toString();
    }

    public static Object base64TextDecode(Object v) {
        String s = needText(v, "فك_اساس64_نص").trim();
        try {
            if (s.length() % 4 != 0) throw new IllegalArgumentException();
            java.io.ByteArrayOutputStream out =
                    new java.io.ByteArrayOutputStream();
            for (int i = 0; i < s.length(); i += 4) {
                int[] q = new int[4];
                int pad = 0;
                for (int j = 0; j < 4; j++) {
                    char c = s.charAt(i + j);
                    if (c == '=') { q[j] = 0; pad++; }
                    else {
                        q[j] = B64.indexOf(c);
                        if (q[j] < 0 || pad > 0)
                            throw new IllegalArgumentException();
                    }
                }
                if (pad > 2 || (pad > 0 && i + 4 != s.length()))
                    throw new IllegalArgumentException();
                out.write((q[0] << 2) | (q[1] >> 4));
                if (pad < 2) out.write(((q[1] & 15) << 4) | (q[2] >> 2));
                if (pad < 1) out.write(((q[2] & 3) << 6) | q[3]);
            }
            java.nio.charset.CharsetDecoder decoder =
                    StandardCharsets.UTF_8.newDecoder();
            decoder.onMalformedInput(
                    java.nio.charset.CodingErrorAction.REPORT);
            return decoder.decode(
                    java.nio.ByteBuffer.wrap(out.toByteArray())).toString();
        } catch (Exception e) {
            throw new RuntimeException("«فك_اساس64_نص» مش Base64 صالح "
                    + "لنص UTF-8: «" + v + "»");
        }
    }

    private static boolean urlSafe(int b) {
        return b >= 'A' && b <= 'Z' || b >= 'a' && b <= 'z'
                || b >= '0' && b <= '9' || b == '-' || b == '_'
                || b == '.' || b == '~';
    }

    public static Object urlEncodeComponent(Object v) {
        byte[] data = needText(v, "ترميز_رابط_جزء")
                .getBytes(StandardCharsets.UTF_8);
        StringBuilder sb = new StringBuilder();
        for (byte b : data) {
            int u = b & 0xFF;
            if (urlSafe(u)) sb.append((char) u);
            else sb.append(String.format("%%%02X", u));
        }
        return sb.toString();
    }

    public static Object urlDecodeComponent(Object v) {
        String s = needText(v, "فك_ترميز_رابط");
        java.io.ByteArrayOutputStream out =
                new java.io.ByteArrayOutputStream();
        for (int i = 0; i < s.length();) {
            char c = s.charAt(i);
            if (c == '%') {
                if (i + 2 >= s.length())
                    throw new RuntimeException("«فك_ترميز_رابط» ترميز % "
                            + "ناقص عند الموضع " + i);
                int hi = Character.digit(s.charAt(i + 1), 16);
                int lo = Character.digit(s.charAt(i + 2), 16);
                if (hi < 0 || lo < 0)
                    throw new RuntimeException("«فك_ترميز_رابط» ترميز % "
                            + "ناقص عند الموضع " + i);
                out.write(hi * 16 + lo);
                i += 3;
            } else if (c == '+') {
                out.write(0x20);
                i++;
            } else {
                int cp = s.codePointAt(i);
                byte[] bytes = new String(Character.toChars(cp))
                        .getBytes(StandardCharsets.UTF_8);
                out.write(bytes, 0, bytes.length);
                i += Character.charCount(cp);
            }
        }
        try {
            java.nio.charset.CharsetDecoder decoder =
                    StandardCharsets.UTF_8.newDecoder();
            decoder.onMalformedInput(
                    java.nio.charset.CodingErrorAction.REPORT);
            return decoder.decode(
                    java.nio.ByteBuffer.wrap(out.toByteArray())).toString();
        } catch (Exception e) {
            throw new RuntimeException(
                    "«فك_ترميز_رابط» الناتج مش UTF-8 صالح");
        }
    }

    // ---------- مسار JSON ----------
    private static final class JsonParser {
        private final String s;
        private int pos;
        JsonParser(String s) { this.s = s; }
        private void ws() {
            while (pos < s.length()
                    && Character.isWhitespace(s.charAt(pos))) pos++;
        }
        private char peek() {
            ws();
            if (pos >= s.length()) throw new IllegalArgumentException();
            return s.charAt(pos);
        }
        Object parse() {
            Object v = value();
            ws();
            if (pos != s.length()) throw new IllegalArgumentException();
            return v;
        }
        private Object value() {
            char c = peek();
            if (c == '{') {
                pos++;
                Map<Object, Object> map =
                        new LinkedHashMap<Object, Object>();
                if (peek() == '}') { pos++; return map; }
                while (true) {
                    String key = string();
                    if (peek() != ':') throw new IllegalArgumentException();
                    pos++;
                    map.put(key, value());
                    char next = peek();
                    pos++;
                    if (next == '}') return map;
                    if (next != ',') throw new IllegalArgumentException();
                }
            }
            if (c == '[') {
                pos++;
                List<Object> list = new ArrayList<Object>();
                if (peek() == ']') { pos++; return list; }
                while (true) {
                    list.add(value());
                    char next = peek();
                    pos++;
                    if (next == ']') return list;
                    if (next != ',') throw new IllegalArgumentException();
                }
            }
            if (c == '"') return string();
            if (s.startsWith("true", pos)) { pos += 4; return Boolean.TRUE; }
            if (s.startsWith("false", pos)) {
                pos += 5; return Boolean.FALSE;
            }
            if (s.startsWith("null", pos)) { pos += 4; return null; }
            Matcher m = Pattern.compile(
                    "-?\\d+(\\.\\d+)?([eE][+-]?\\d+)?")
                    .matcher(s.substring(pos));
            if (!m.lookingAt()) throw new IllegalArgumentException();
            String numText = m.group();
            pos += numText.length();
            try {
                return Long.parseLong(numText);
            } catch (NumberFormatException e) {
                return Double.parseDouble(numText);
            }
        }
        private String string() {
            if (peek() != '"') throw new IllegalArgumentException();
            pos++;
            StringBuilder sb = new StringBuilder();
            while (pos < s.length()) {
                char c = s.charAt(pos++);
                if (c == '"') return sb.toString();
                if (c == '\\') {
                    if (pos >= s.length())
                        throw new IllegalArgumentException();
                    char esc = s.charAt(pos++);
                    switch (esc) {
                        case '"': sb.append('"'); break;
                        case '\\': sb.append('\\'); break;
                        case '/': sb.append('/'); break;
                        case 'b': sb.append('\b'); break;
                        case 'f': sb.append('\f'); break;
                        case 'n': sb.append('\n'); break;
                        case 'r': sb.append('\r'); break;
                        case 't': sb.append('\t'); break;
                        case 'u':
                            if (pos + 4 > s.length())
                                throw new IllegalArgumentException();
                            sb.append((char) Integer.parseInt(
                                    s.substring(pos, pos + 4), 16));
                            pos += 4;
                            break;
                        default: throw new IllegalArgumentException();
                    }
                } else sb.append(c);
            }
            throw new IllegalArgumentException();
        }
    }

    private static final Pattern PATH_TOKEN = Pattern.compile(
            "([^.\\[\\]]+)|\\[(\\d+)\\]|\\['([^']*)'\\]|\\[\"([^\"]*)\"\\]");

    public static Object jsonPathGet(Object data, Object path,
                                     Object... rest) {
        Object cur = data;
        if (cur instanceof String) {
            try {
                cur = new JsonParser((String) cur).parse();
            } catch (Exception e) {
                throw new RuntimeException(
                        "«قيمة_مسار_جيسون» النص مش JSON صالح");
            }
        }
        Object fallback = rest.length > 0 ? rest[0] : null;
        String p = needText(path, "قيمة_مسار_جيسون").trim();
        if (p.isEmpty() || p.equals("$")) return cur;
        if (p.startsWith("$.")) p = p.substring(2);
        Matcher m = PATH_TOKEN.matcher(p);
        int pos = 0;
        while (m.find()) {
            if (m.start() != pos && !(m.start() == pos + 1
                    && p.charAt(pos) == '.'))
                throw new RuntimeException(
                        "«قيمة_مسار_جيسون» مسار مش صالح: «" + path + "»");
            pos = m.end();
            if (m.group(2) != null) {
                int idx = Integer.parseInt(m.group(2));
                if (!(cur instanceof List)
                        || idx >= ((List<?>) cur).size()) return fallback;
                cur = ((List<?>) cur).get(idx);
            } else {
                String key = m.group(1) != null ? m.group(1)
                        : m.group(3) != null ? m.group(3) : m.group(4);
                if (!(cur instanceof Map)
                        || !((Map<?, ?>) cur).containsKey(key))
                    return fallback;
                cur = ((Map<?, ?>) cur).get(key);
            }
        }
        if (pos != p.length())
            throw new RuntimeException(
                    "«قيمة_مسار_جيسون» مسار مش صالح: «" + path + "»");
        return cur;
    }

    // ---------- إعادة محاولة / محدد معدل ----------
    public static Object backoffDelay(Object attempt, Object... rest) {
        long n = intNum(attempt, "تأخير_محاولة", 0, 60);
        double base = rest.length > 0 ? num(rest[0], "تأخير_محاولة") : 200;
        double cap = rest.length > 1 ? num(rest[1], "تأخير_محاولة") : 30000;
        if (base < 0 || cap < 0)
            throw new RuntimeException(
                    "«تأخير_محاولة» القيم لازم تكون صفر أو أكتر");
        return norm(Math.min(cap, base * Math.pow(2, n)));
    }

    public static Object tokenBucket(Object capacity, Object refillPerSec,
                                     Object... rest) {
        double cap = num(capacity, "محدد_معدل");
        double rate = num(refillPerSec, "محدد_معدل");
        if (cap <= 0 || rate < 0)
            throw new RuntimeException(
                    "«محدد_معدل» السعة لازم موجبة والمعدل صفر أو أكتر");
        double now = rest.length > 0 ? num(rest[0], "محدد_معدل")
                : System.currentTimeMillis();
        Map<Object, Object> b = new LinkedHashMap<Object, Object>();
        b.put("سعة", norm(cap));
        b.put("معدل_ثانية", norm(rate));
        b.put("رموز", norm(cap));
        b.put("آخر_ملي", norm(now));
        return b;
    }

    public static Object tokenBucketTake(Object bucket, Object... rest) {
        Map<Object, Object> b = needMap(bucket, "اسحب_رمز_معدل");
        for (String field : new String[]{"سعة", "معدل_ثانية", "رموز",
                "آخر_ملي"}) {
            if (!b.containsKey(field))
                throw new RuntimeException("«اسحب_رمز_معدل» الحالة لازم "
                        + "تيجي من محدد_معدل()");
        }
        double cap = num(b.get("سعة"), "اسحب_رمز_معدل");
        double rate = num(b.get("معدل_ثانية"), "اسحب_رمز_معدل");
        double tokens = num(b.get("رموز"), "اسحب_رمز_معدل");
        double last = num(b.get("آخر_ملي"), "اسحب_رمز_معدل");
        double now = rest.length > 0 && rest[0] != null
                ? num(rest[0], "اسحب_رمز_معدل")
                : System.currentTimeMillis();
        double cost = rest.length > 1 ? num(rest[1], "اسحب_رمز_معدل") : 1;
        if (cost <= 0)
            throw new RuntimeException(
                    "«اسحب_رمز_معدل» التكلفة لازم موجبة");
        double elapsed = Math.max(0, now - last);
        tokens = Math.min(cap, tokens + elapsed / 1000.0 * rate);
        boolean allowed = tokens >= cost;
        double wait;
        if (allowed) { tokens -= cost; wait = 0; }
        else if (rate > 0) wait = (cost - tokens) / rate * 1000.0;
        else wait = -1;
        double roundedTokens = Math.round(tokens * 1e6) / 1e6;
        b.put("رموز", norm(roundedTokens));
        b.put("آخر_ملي", norm(now));
        Map<Object, Object> out = new LinkedHashMap<Object, Object>();
        out.put("مسموح", allowed);
        out.put("متبقي", norm(roundedTokens));
        out.put("انتظار_ملي", wait >= 0
                ? norm(Math.round(wait * 1000.0) / 1000.0) : -1L);
        return out;
    }

    // ---------- ذاكرة LRU ----------
    public static Object lruCache(Object capacity) {
        long n = intNum(capacity, "مخزن_محدود", 1, 1000000);
        Map<Object, Object> c = new LinkedHashMap<Object, Object>();
        c.put("سعة", n);
        c.put("عناصر", new LinkedHashMap<Object, Object>());
        c.put("ترتيب", new ArrayList<Object>());
        return c;
    }

    @SuppressWarnings("unchecked")
    private static Map<Object, Object> lruParts(Object cache, String name) {
        Map<Object, Object> c = needMap(cache, name);
        if (!(c.get("عناصر") instanceof Map)
                || !(c.get("ترتيب") instanceof List)
                || !c.containsKey("سعة"))
            throw new RuntimeException("«" + name
                    + "» المخزن لازم ييجي من مخزن_محدود()");
        return c;
    }

    @SuppressWarnings("unchecked")
    public static Object lruGet(Object cache, Object key, Object... rest) {
        Map<Object, Object> c = lruParts(cache, "احصل_مخزن");
        Map<Object, Object> items =
                (Map<Object, Object>) c.get("عناصر");
        List<Object> order = (List<Object>) c.get("ترتيب");
        Object k = hashable(key);
        if (!items.containsKey(k))
            return rest.length > 0 ? rest[0] : null;
        order.remove(k);
        order.add(k);
        return items.get(k);
    }

    @SuppressWarnings("unchecked")
    public static Object lruPut(Object cache, Object key, Object value) {
        Map<Object, Object> c = lruParts(cache, "ضع_مخزن");
        long cap = intNum(c.get("سعة"), "ضع_مخزن", 1, Integer.MAX_VALUE);
        Map<Object, Object> items =
                (Map<Object, Object>) c.get("عناصر");
        List<Object> order = (List<Object>) c.get("ترتيب");
        Object k = hashable(key);
        order.remove(k);
        items.put(k, value);
        order.add(k);
        Object evicted = null;
        while (order.size() > cap) {
            evicted = order.remove(0);
            items.remove(evicted);
        }
        return evicted;
    }

    // ---------- آلة حالات ----------
    public static Object stateMachine(Object initial, Object transitions) {
        String start = needText(initial, "آلة_حالات");
        Map<Object, Object> raw = needMap(transitions, "آلة_حالات");
        Map<Object, Object> flat = new LinkedHashMap<Object, Object>();
        for (Map.Entry<Object, Object> e : raw.entrySet()) {
            if (e.getValue() instanceof Map) {
                for (Map.Entry<?, ?> inner
                        : ((Map<?, ?>) e.getValue()).entrySet()) {
                    flat.put(text(e.getKey()) + ":" + text(inner.getKey()),
                            needText(inner.getValue(), "آلة_حالات"));
                }
            } else if (text(e.getKey()).contains(":")) {
                flat.put(text(e.getKey()),
                        needText(e.getValue(), "آلة_حالات"));
            } else throw new RuntimeException("«آلة_حالات» الانتقال لازم "
                    + "\"حالة:حدث\": \"جديدة\" أو قاموس متداخل");
        }
        Map<Object, Object> m = new LinkedHashMap<Object, Object>();
        m.put("حالة", start);
        m.put("انتقالات", flat);
        m.put("سجل", new ArrayList<Object>());
        return m;
    }

    private static Map<Object, Object> fsmParts(Object machine,
                                                String name) {
        Map<Object, Object> m = needMap(machine, name);
        if (!(m.get("انتقالات") instanceof Map)
                || !m.containsKey("حالة"))
            throw new RuntimeException("«" + name
                    + "» الآلة لازم تيجي من آلة_حالات()");
        return m;
    }

    public static Object stateCan(Object machine, Object event) {
        Map<Object, Object> m = fsmParts(machine, "هل_يقبل_حدث");
        return ((Map<?, ?>) m.get("انتقالات"))
                .containsKey(text(m.get("حالة")) + ":" + text(event));
    }

    public static Object stateCurrent(Object machine) {
        return fsmParts(machine, "حالة_حالية").get("حالة");
    }

    @SuppressWarnings("unchecked")
    public static Object stateSend(Object machine, Object event) {
        Map<Object, Object> m = fsmParts(machine, "أرسل_حدث");
        String ev = needText(event, "أرسل_حدث");
        Map<Object, Object> transitions =
                (Map<Object, Object>) m.get("انتقالات");
        String key = text(m.get("حالة")) + ":" + ev;
        if (!transitions.containsKey(key)) {
            List<String> allowed = new ArrayList<String>();
            String prefix = text(m.get("حالة")) + ":";
            for (Object k : transitions.keySet()) {
                String ks = text(k);
                if (ks.startsWith(prefix))
                    allowed.add(ks.substring(prefix.length()));
            }
            Collections.sort(allowed);
            throw new RuntimeException("«أرسل_حدث» الحدث «" + ev
                    + "» مش مقبول من الحالة «" + text(m.get("حالة"))
                    + "» — المقبول: " + (allowed.isEmpty() ? "مفيش"
                            : String.join("، ", allowed)));
        }
        m.put("حالة", transitions.get(key));
        if (m.get("سجل") instanceof List)
            ((List<Object>) m.get("سجل")).add(ev);
        return m.get("حالة");
    }
}
