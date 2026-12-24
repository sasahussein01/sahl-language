package com.sahl.runtime;

import java.io.UnsupportedEncodingException;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * موجة 18 — الجزء النقي (جغرافيا/اتجاهات/أمان/صلاحيات/نيات/وسائط)
 * من غير أي اعتماد أندرويد: نفس دلالات sahl_lang/wave18_android.py
 * حرفياً، وقابل للتشغيل على JVM عادية في اختبارات التطابق.
 */
public final class SahlWave18Pure {
    private SahlWave18Pure() {}

    private static final double EARTH_R = 6371000.0;

    // ---------------- مساعدات ----------------
    static Map<String, Object> map(Object... pairs) {
        Map<String, Object> out = new LinkedHashMap<>();
        for (int i = 0; i + 1 < pairs.length; i += 2) {
            out.put(String.valueOf(pairs[i]), pairs[i + 1]);
        }
        return out;
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> opts(Object v) {
        if (v instanceof Map) return (Map<String, Object>) v;
        return new LinkedHashMap<>();
    }

    static Object opt(Map<String, Object> o, String... keys) {
        for (String k : keys) {
            if (o.containsKey(k) && o.get(k) != null) return o.get(k);
        }
        return null;
    }

    static String str(Object v) {
        if (v == null) return "";
        if (v instanceof Boolean) return (Boolean) v ? "صح" : "غلط";
        if (v instanceof Number) {
            double d = ((Number) v).doubleValue();
            if (d == Math.floor(d) && Math.abs(d) < 9e15) {
                return String.valueOf((long) d);
            }
        }
        return String.valueOf(v);
    }

    static double num(Object v, String name) {
        if (v instanceof Boolean || !(v instanceof Number)) {
            throw new RuntimeException("«" + name + "» بتاخد رقم، جالها «"
                    + str(v) + "»");
        }
        return ((Number) v).doubleValue();
    }

    static Object clean(double v) {
        if (v == Math.floor(v) && Math.abs(v) < 9e15) return (long) v;
        return v;
    }

    static Object round(double v, int places) {
        double f = Math.pow(10, places);
        double r = v >= 0 ? Math.floor(v * f + 0.5) / f
                : -Math.floor(-v * f + 0.5) / f;
        return clean(r);
    }

    private static double lat(Object v) {
        double n = num(v, "خط العرض");
        if (n < -90 || n > 90) {
            throw new RuntimeException("خط العرض من -90 لـ 90، جاله " + n);
        }
        return n;
    }

    private static double lng(Object v) {
        double n = num(v, "خط الطول");
        if (n < -180 || n > 180) {
            throw new RuntimeException("خط الطول من -180 لـ 180، جاله " + n);
        }
        return n;
    }

    // ---------------- جغرافيا ----------------
    public static Object geoDistance(Object... a) {
        double p1 = Math.toRadians(lat(a[0]));
        double p2 = Math.toRadians(lat(a[2]));
        double dp = p2 - p1;
        double dl = Math.toRadians(lng(a[3]) - lng(a[1]));
        double h = Math.pow(Math.sin(dp / 2), 2)
                + Math.cos(p1) * Math.cos(p2)
                * Math.pow(Math.sin(dl / 2), 2);
        return (long) Math.floor(
                2 * EARTH_R * Math.asin(Math.min(1.0, Math.sqrt(h))) + 0.5);
    }

    public static Object geoBearing(Object... a) {
        double p1 = Math.toRadians(lat(a[0]));
        double p2 = Math.toRadians(lat(a[2]));
        double dl = Math.toRadians(lng(a[3]) - lng(a[1]));
        double y = Math.sin(dl) * Math.cos(p2);
        double x = Math.cos(p1) * Math.sin(p2)
                - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
        return round((Math.toDegrees(Math.atan2(y, x)) + 360) % 360, 1);
    }

    public static Object geoDestination(Object... a) {
        double p1 = Math.toRadians(lat(a[0]));
        double l1 = Math.toRadians(lng(a[1]));
        double br = Math.toRadians(num(a[2], "الاتجاه") % 360);
        double d = num(a[3], "المسافة بالمتر");
        if (d < 0 || d > 20040000) {
            throw new RuntimeException("المسافة بالمتر من 0 لـ 20040000");
        }
        double dr = d / EARTH_R;
        double p2 = Math.asin(Math.sin(p1) * Math.cos(dr)
                + Math.cos(p1) * Math.sin(dr) * Math.cos(br));
        double l2 = l1 + Math.atan2(
                Math.sin(br) * Math.sin(dr) * Math.cos(p1),
                Math.cos(dr) - Math.sin(p1) * Math.sin(p2));
        double lng2 = (Math.toDegrees(l2) + 540) % 360 - 180;
        Object la = round(Math.toDegrees(p2), 6);
        Object ln = round(lng2, 6);
        return map("خط_عرض", la, "خط_طول", ln, "lat", la, "lng", ln);
    }

    public static Object geoWithin(Object... a) {
        double r = num(a[4], "نصف القطر بالمتر");
        if (r < 0) {
            throw new RuntimeException("نصف القطر لازم صفر أو أكتر");
        }
        return ((Number) geoDistance(a[0], a[1], a[2], a[3]))
                .doubleValue() <= r;
    }

    private static String fmtCoord(double v) {
        String s = String.format(java.util.Locale.US, "%.6f", v);
        while (s.contains(".") && s.endsWith("0")) {
            s = s.substring(0, s.length() - 1);
        }
        if (s.endsWith(".")) s = s.substring(0, s.length() - 1);
        return s.equals("-0") || s.isEmpty() ? "0" : s;
    }

    private static double[] coordPair(Object v) {
        if (v instanceof List && ((List<?>) v).size() == 2) {
            List<?> l = (List<?>) v;
            return new double[]{lat(l.get(0)), lng(l.get(1))};
        }
        if (v instanceof Map) {
            Map<String, Object> m = opts(v);
            return new double[]{lat(opt(m, "خط_عرض", "lat")),
                    lng(opt(m, "خط_طول", "lng", "lon"))};
        }
        throw new RuntimeException(
                "الإحداثيات [خط_عرض، خط_طول] أو قاموس {خط_عرض، خط_طول}");
    }

    private static String urlEncode(String s) {
        try {
            return URLEncoder.encode(s, "UTF-8")
                    .replace("+", "%20").replace("%2C", ",")
                    .replace("%7C", "|");
        } catch (UnsupportedEncodingException e) {
            return s;
        }
    }

    public static Object directionsUrl(Object... a) {
        String dest = fmtCoord(lat(a[0])) + "," + fmtCoord(lng(a[1]));
        Map<String, Object> o = opts(a.length > 2 ? a[2] : null);
        String mode = str(opt(o, "وضع", "mode", "travelmode"));
        if (mode.isEmpty()) mode = "قيادة";
        String travel;
        switch (mode) {
            case "قيادة": case "driving": travel = "driving"; break;
            case "مشي": case "walking": travel = "walking"; break;
            case "عجلة": case "bicycling": travel = "bicycling"; break;
            case "مواصلات": case "transit": travel = "transit"; break;
            default:
                throw new RuntimeException("وضع اتجاهات مش معروف «" + mode
                        + "» — قيادة، مشي، عجلة، مواصلات");
        }
        StringBuilder url = new StringBuilder(
                "https://www.google.com/maps/dir/?api=1&destination=")
                .append(urlEncode(dest)).append("&travelmode=")
                .append(travel);
        Object origin = opt(o, "من", "origin", "بداية");
        if (origin != null) {
            double[] p = coordPair(origin);
            url.append("&origin=").append(urlEncode(
                    fmtCoord(p[0]) + "," + fmtCoord(p[1])));
        }
        Object points = opt(o, "نقاط", "waypoints");
        if (points instanceof List && !((List<?>) points).isEmpty()) {
            List<?> list = (List<?>) points;
            if (list.size() > 9) {
                throw new RuntimeException(
                        "نقاط الاتجاهات قائمة لحد 9 نقاط (حد خرائط جوجل)");
            }
            List<String> parts = new ArrayList<>();
            for (Object item : list) {
                double[] p = coordPair(item);
                parts.add(fmtCoord(p[0]) + "," + fmtCoord(p[1]));
            }
            url.append("&waypoints=")
                    .append(urlEncode(String.join("|", parts)));
        }
        return url.toString();
    }

    // ---------------- أمان نقي ----------------
    public static Object passwordStrength(Object... a) {
        String pw = a.length > 0 && a[0] instanceof String
                ? (String) a[0] : "";
        List<Object> notes = new ArrayList<>();
        int score = 0;
        if (pw.length() >= 8) score += 1;
        else notes.add("خليها 8 حروف على الأقل");
        if (pw.length() >= 12) score += 1;
        int classes = 0;
        for (String p : new String[]{"[a-z]", "[A-Z]", "[0-9]",
                "[^A-Za-z0-9]"}) {
            if (Pattern.compile(p).matcher(pw).find()) classes++;
        }
        if (classes >= 3) score += 1;
        else if (classes == 2 && pw.length() >= 10) score += 1;
        else notes.add("اخلط حروف كبيرة وصغيرة وأرقام ورموز");
        List<String> common = Arrays.asList("123456", "password",
                "qwerty", "12345678", "111111", "abc123", "letmein",
                "admin");
        boolean repeated = pw.length() > 1
                && pw.chars().distinct().count() == 1;
        if (common.contains(pw.toLowerCase()) || repeated) {
            score = 0;
            notes.add("كلمة سر شائعة أو مكررة — غيرها فوراً");
        } else if (pw.length() >= 16 && classes >= 3) {
            score += 1;
        }
        score = Math.max(0, Math.min(4, score));
        String[] labels = {"ضعيفة جداً", "ضعيفة", "متوسطة", "قوية",
                "قوية جداً"};
        return map("درجة", (long) score, "score", (long) score,
                "وصف", labels[score], "label", labels[score],
                "ملاحظات", notes, "notes", notes,
                "طول", (long) pw.length(), "length", (long) pw.length());
    }

    private static byte[] base32Decode(String raw) {
        String alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
        java.io.ByteArrayOutputStream out =
                new java.io.ByteArrayOutputStream();
        int buffer = 0, bits = 0;
        for (char c : raw.toCharArray()) {
            if (c == '=') break;
            int v = alphabet.indexOf(c);
            if (v < 0) {
                throw new RuntimeException(
                        "سر رمز التحقق لازم base32 (حروف A-Z وأرقام 2-7)");
            }
            buffer = (buffer << 5) | v;
            bits += 5;
            if (bits >= 8) {
                out.write((buffer >> (bits - 8)) & 0xFF);
                bits -= 8;
            }
        }
        return out.toByteArray();
    }

    private static String totpAt(String secret, double epoch, int digits,
                                 int period) {
        String raw = str(secret).replaceAll("[\\s-]", "").toUpperCase();
        if (raw.isEmpty() || !raw.matches("[A-Z2-7]+=*")) {
            throw new RuntimeException(
                    "سر رمز التحقق لازم base32 (حروف A-Z وأرقام 2-7)");
        }
        byte[] key = base32Decode(raw);
        long counter = (long) epoch / period;
        byte[] msg = new byte[8];
        for (int i = 7; i >= 0; i--) {
            msg[i] = (byte) (counter & 0xFF);
            counter >>= 8;
        }
        try {
            Mac mac = Mac.getInstance("HmacSHA1");
            mac.init(new SecretKeySpec(key, "HmacSHA1"));
            byte[] digest = mac.doFinal(msg);
            int offset = digest[digest.length - 1] & 0x0F;
            long code = ((digest[offset] & 0x7F) << 24)
                    | ((digest[offset + 1] & 0xFF) << 16)
                    | ((digest[offset + 2] & 0xFF) << 8)
                    | (digest[offset + 3] & 0xFF);
            code %= (long) Math.pow(10, digits);
            String s = String.valueOf(code);
            while (s.length() < digits) s = "0" + s;
            return s;
        } catch (Exception e) {
            throw new RuntimeException("فشل حساب رمز التحقق: "
                    + e.getMessage());
        }
    }

    private static double[] totpOpts(Object v) {
        Map<String, Object> o = opts(v);
        Object d = opt(o, "أرقام", "digits");
        Object p = opt(o, "فترة", "period");
        Object e = opt(o, "وقت", "epoch", "time");
        int digits = d == null ? 6 : (int) num(d, "أرقام الرمز");
        int period = p == null ? 30 : (int) num(p, "فترة الرمز");
        double epoch = e == null ? System.currentTimeMillis() / 1000.0
                : num(e, "الوقت");
        if (digits != 6 && digits != 7 && digits != 8) {
            throw new RuntimeException("أرقام رمز التحقق 6 أو 7 أو 8");
        }
        if (period < 10 || period > 300) {
            throw new RuntimeException(
                    "فترة رمز التحقق من 10 لـ 300 ثانية");
        }
        return new double[]{digits, period, epoch};
    }

    public static Object totpCode(Object... a) {
        double[] o = totpOpts(a.length > 1 ? a[1] : null);
        return totpAt(str(a[0]), o[2], (int) o[0], (int) o[1]);
    }

    public static Object totpVerify(Object... a) {
        double[] o = totpOpts(a.length > 2 ? a[2] : null);
        int digits = (int) o[0], period = (int) o[1];
        String given = str(a[1]).trim();
        if (!given.matches("\\d{" + digits + "}")) return false;
        for (int shift = -1; shift <= 1; shift++) {
            String expected = totpAt(str(a[0]), o[2] + shift * period,
                    digits, period);
            if (java.security.MessageDigest.isEqual(
                    expected.getBytes(java.nio.charset.StandardCharsets.UTF_8),
                    given.getBytes(java.nio.charset.StandardCharsets.UTF_8))) {
                return true;
            }
        }
        return false;
    }

    // ---------------- صلاحيات ----------------
    private static final String[][] CATALOG = {
        {"كاميرا", "camera", "android.permission.CAMERA", "1", "تصوير وفيديو"},
        {"ميكروفون", "microphone", "android.permission.RECORD_AUDIO", "1", "تسجيل صوت"},
        {"موقع_دقيق", "fine_location", "android.permission.ACCESS_FINE_LOCATION", "1", "GPS دقيق"},
        {"موقع_تقريبي", "coarse_location", "android.permission.ACCESS_COARSE_LOCATION", "1", "موقع تقريبي"},
        {"اشعارات", "notifications", "android.permission.POST_NOTIFICATIONS", "1", "إظهار إشعارات (أندرويد 13+)"},
        {"جهات_اتصال", "contacts", "android.permission.READ_CONTACTS", "1", "قراءة جهات الاتصال"},
        {"صور", "photos", "android.permission.READ_MEDIA_IMAGES", "1", "صور الجهاز (أندرويد 13+)"},
        {"فيديو_وسائط", "media_video", "android.permission.READ_MEDIA_VIDEO", "1", "فيديوهات الجهاز"},
        {"صوت_وسائط", "media_audio", "android.permission.READ_MEDIA_AUDIO", "1", "ملفات صوت الجهاز"},
        {"بلوتوث", "bluetooth_connect", "android.permission.BLUETOOTH_CONNECT", "1", "الاتصال بالبلوتوث"},
        {"انترنت", "internet", "android.permission.INTERNET", "0", "شبكة — من غير موافقة وقت تشغيل"},
        {"حالة_شبكة", "network_state", "android.permission.ACCESS_NETWORK_STATE", "0", "حالة الاتصال"},
        {"اهتزاز", "vibrate", "android.permission.VIBRATE", "0", "اهتزاز"},
        {"بصمة", "biometric", "android.permission.USE_BIOMETRIC", "0", "بصمة حيوية"},
        {"قفل_استيقاظ", "wake_lock", "android.permission.WAKE_LOCK", "0", "إبقاء المعالج صاحي مؤقتاً"},
        {"منبه_دقيق", "exact_alarm", "android.permission.SCHEDULE_EXACT_ALARM", "0", "منبهات دقيقة — موافقة خاصة من أندرويد 12+"},
        {"خدمة_أمامية", "foreground_service", "android.permission.FOREGROUND_SERVICE", "0", "خدمة أمامية"},
        {"تشغيل_تلقائي", "boot_completed", "android.permission.RECEIVE_BOOT_COMPLETED", "0", "الاستيقاظ بعد إعادة التشغيل"},
    };

    private static Map<String, Object> permEntry(String[] row) {
        boolean danger = row[3].equals("1");
        return map("اسم", row[0], "name", row[1], "أندرويد", row[2],
                "android", row[2], "خطرة", danger, "dangerous", danger,
                "وصف", row[4], "description", row[4],
                "وقت_تشغيل", danger, "runtime", danger);
    }

    public static Object permissionCatalog(Object... a) {
        List<Object> out = new ArrayList<>();
        for (String[] row : CATALOG) out.add(permEntry(row));
        return out;
    }

    public static Map<String, Object> permissionEntry(String name) {
        String key = name;
        if (key.equals("موقع") || key.equals("location")) key = "موقع_دقيق";
        if (key.equals("إشعارات")) key = "اشعارات";
        if (key.equals("جهات")) key = "جهات_اتصال";
        for (String[] row : CATALOG) {
            if (row[0].equals(key) || row[1].equals(key)
                    || row[2].equals(key)) {
                return permEntry(row);
            }
        }
        throw new RuntimeException("صلاحية مش معروفة «" + name
                + "» — شوف كتالوج_صلاحيات()");
    }

    public static Object permissionInfo(Object... a) {
        return permissionEntry(str(a[0]));
    }

    public static List<Map<String, Object>> normalizePermissions(
            Object v) {
        List<Object> names = new ArrayList<>();
        if (v instanceof String) names.add(v);
        else if (v instanceof List) names.addAll((List<?>) v);
        if (names.isEmpty() || names.size() > 12) {
            throw new RuntimeException(
                    "الصلاحيات قائمة أسماء من 1 لـ 12 (من كتالوج_صلاحيات)");
        }
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> seen = new ArrayList<>();
        for (Object name : names) {
            Map<String, Object> entry = permissionEntry(str(name));
            String android = str(entry.get("android"));
            if (!seen.contains(android)) {
                seen.add(android);
                out.add(entry);
            }
        }
        return out;
    }

    // ---------------- نيات ----------------
    private static final Map<String, String> SETTINGS =
            new LinkedHashMap<>();
    static {
        String[][] rows = {
            {"واي_فاي", "android.settings.WIFI_SETTINGS"},
            {"wifi", "android.settings.WIFI_SETTINGS"},
            {"بلوتوث", "android.settings.BLUETOOTH_SETTINGS"},
            {"bluetooth", "android.settings.BLUETOOTH_SETTINGS"},
            {"موقع", "android.settings.LOCATION_SOURCE_SETTINGS"},
            {"location", "android.settings.LOCATION_SOURCE_SETTINGS"},
            {"اشعارات", "android.settings.APP_NOTIFICATION_SETTINGS"},
            {"notifications", "android.settings.APP_NOTIFICATION_SETTINGS"},
            {"بطارية", "android.settings.BATTERY_SAVER_SETTINGS"},
            {"battery", "android.settings.BATTERY_SAVER_SETTINGS"},
            {"تاريخ", "android.settings.DATE_SETTINGS"},
            {"date", "android.settings.DATE_SETTINGS"},
            {"لغة", "android.settings.LOCALE_SETTINGS"},
            {"locale", "android.settings.LOCALE_SETTINGS"},
            {"عرض", "android.settings.DISPLAY_SETTINGS"},
            {"display", "android.settings.DISPLAY_SETTINGS"},
            {"صوت", "android.settings.SOUND_SETTINGS"},
            {"sound", "android.settings.SOUND_SETTINGS"},
            {"أمان", "android.settings.SECURITY_SETTINGS"},
            {"security", "android.settings.SECURITY_SETTINGS"},
            {"تطبيقات", "android.settings.APPLICATION_SETTINGS"},
            {"apps", "android.settings.APPLICATION_SETTINGS"},
            {"عام", "android.settings.SETTINGS"},
            {"settings", "android.settings.SETTINGS"},
        };
        for (String[] r : rows) SETTINGS.put(r[0], r[1]);
    }

    public static String settingsAction(String screen) {
        String action = SETTINGS.get(screen);
        if (action == null) {
            throw new RuntimeException("شاشة إعدادات مش معروفة «" + screen
                    + "» — واي_فاي، بلوتوث، موقع، اشعارات، بطارية، "
                    + "تاريخ، لغة، عرض، صوت، أمان، تطبيقات، عام");
        }
        return action;
    }

    public static Object intentSpec(Object... a) {
        String kind = str(a[0]).trim();
        Map<String, Object> o = opts(a.length > 1 ? a[1] : null);
        if (kind.equals("إعدادات") || kind.equals("اعدادات")
                || kind.equals("settings")) {
            String screen = str(opt(o, "شاشة", "screen"));
            if (screen.isEmpty()) screen = "عام";
            return map("نوع", "إعدادات", "kind", "settings",
                    "شاشة", screen, "screen", screen,
                    "action", settingsAction(screen));
        }
        if (kind.equals("فتح_تطبيق") || kind.equals("open_app")
                || kind.equals("صفحة_متجر") || kind.equals("store_page")) {
            String pkg = str(opt(o, "حزمة", "package"));
            if (!pkg.matches("[a-z][a-z0-9_]*(\\.[a-z][a-z0-9_]*)+")) {
                throw new RuntimeException("اسم حزمة مش سليم «" + pkg + "»");
            }
            boolean store = kind.equals("صفحة_متجر")
                    || kind.equals("store_page");
            return map("نوع", store ? "صفحة_متجر" : "فتح_تطبيق",
                    "kind", store ? "store_page" : "open_app",
                    "حزمة", pkg, "package", pkg,
                    "رابط", store ? "https://play.google.com/store/apps"
                            + "/details?id=" + pkg : "");
        }
        if (kind.equals("رابط") || kind.equals("url")
                || kind.equals("link")) {
            String url = str(opt(o, "رابط", "url"));
            if (!url.startsWith("https://")) {
                throw new RuntimeException("نية الرابط https بس");
            }
            return map("نوع", "رابط", "kind", "url",
                    "رابط", url, "url", url);
        }
        throw new RuntimeException("نوع نية مش معروف «" + kind
                + "» — إعدادات، فتح_تطبيق، صفحة_متجر، رابط");
    }

    public static Object mediaDuration(Object... a) {
        long total = (long) num(a[0], "المدة بالثواني");
        if (total < 0) {
            throw new RuntimeException("المدة لازم صفر أو أكتر");
        }
        long h = total / 3600, m = (total % 3600) / 60, s = total % 60;
        return h > 0 ? String.format("%d:%02d:%02d", h, m, s)
                : String.format("%02d:%02d", m, s);
    }

    public static Object aspectRatio(Object... a) {
        long w = (long) num(a[0], "العرض");
        long h = (long) num(a[1], "الارتفاع");
        if (w <= 0 || h <= 0) {
            throw new RuntimeException("العرض والارتفاع لازم أرقام موجبة");
        }
        long x = w, y = h;
        while (y != 0) { long t = x % y; x = y; y = t; }
        String text = (w / x) + ":" + (h / x);
        Object ratio = round((double) w / h, 4);
        return map("نص", text, "text", text, "نسبة", ratio,
                "ratio", ratio, "عرض", w, "ارتفاع", h);
    }
}
