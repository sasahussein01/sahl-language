package com.sahl.runtime;

import android.util.Base64;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import javax.crypto.Cipher;
import javax.crypto.Mac;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * موجة 22 — أمان أعمق: تشفير نص بكلمة سر (AES-256-GCM +
 * PBKDF2-HMAC-SHA256 ‏210 ألف دورة، صيغة sahl1: واحدة مع المفسر)،
 * رمز ويب JWT HS256 (alg غير HS256 مرفوض)، مولد كلمة سر آمن،
 * كشف كلمات شائعة، وفحص/قائمة تثبيت الشهادة من SahlSecurityConfig.
 * دوال التخزين الآمن المؤقت/التدوير في SahlSecure جنب المفتاح.
 * حدود: قائمة الكلمات الشائعة محلية صغيرة مش فحص تسريب شبكي؛
 * تشفير النص للنصوص الصغيرة (≤256KB).
 */
public final class SahlWave22 {
    private SahlWave22() {}

    private static final int PBKDF2_ITER = 210000;
    private static final SecureRandom RANDOM = new SecureRandom();

    private static RuntimeException err(String msg) {
        return new RuntimeException(msg);
    }

    private static String needText(Object v, String name) {
        if (!(v instanceof String))
            throw err("«" + name + "» بتاخد نص، جالها «"
                    + SahlRT.text(v) + "»");
        return (String) v;
    }

    private static long needInt(Object v, String name, long lo, long hi) {
        if (!(v instanceof Number)
                || ((Number) v).doubleValue()
                        != Math.floor(((Number) v).doubleValue()))
            throw err("«" + name + "» بتاخد عدد صحيح، جالها "
                    + SahlRT.text(v));
        long n = ((Number) v).longValue();
        if (n < lo) throw err("«" + name + "» لازم تكون " + lo
                + " على الأقل، جالها " + n);
        if (n > hi) throw err("«" + name + "» لازم تكون " + hi
                + " على الأكثر، جالها " + n);
        return n;
    }

    // ---------- تشفير نص بكلمة سر ----------
    private static byte[] deriveKey(String password, byte[] salt)
            throws Exception {
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt,
                PBKDF2_ITER, 256);
        return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
                .generateSecret(spec).getEncoded();
    }

    public static Object encryptText(Object... a) {
        String text = needText(a[0], "شفر_نص");
        String password = needText(a[1], "شفر_نص");
        if (password.isEmpty())
            throw err("«شفر_نص» كلمة السر مش فاضية");
        byte[] raw = text.getBytes(StandardCharsets.UTF_8);
        if (raw.length > 256 * 1024)
            throw err("«شفر_نص» للنصوص الصغيرة بس (256KB) — "
                    + "الملفات الكبيرة محتاجة تشفير ملفات");
        try {
            byte[] salt = new byte[16];
            byte[] iv = new byte[12];
            RANDOM.nextBytes(salt);
            RANDOM.nextBytes(iv);
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE,
                    new SecretKeySpec(deriveKey(password, salt), "AES"),
                    new GCMParameterSpec(128, iv));
            byte[] ct = cipher.doFinal(raw);
            return "sahl1:" + Base64.encodeToString(salt, Base64.NO_WRAP)
                    + ":" + Base64.encodeToString(iv, Base64.NO_WRAP)
                    + ":" + Base64.encodeToString(ct, Base64.NO_WRAP);
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw err("تشفير النص فشل: " + e.getMessage());
        }
    }

    public static Object decryptText(Object... a) {
        String blob = needText(a[0], "فك_تشفير_نص").trim();
        String password = needText(a[1], "فك_تشفير_نص");
        String[] parts = blob.split(":");
        if (parts.length != 4 || !"sahl1".equals(parts[0]))
            throw err("«فك_تشفير_نص» الصيغة مش معروفة — المتوقع ناتج "
                    + "«شفر_نص» اللي بيبدأ بـsahl1:");
        byte[] salt, iv, ct;
        try {
            salt = Base64.decode(parts[1], Base64.NO_WRAP);
            iv = Base64.decode(parts[2], Base64.NO_WRAP);
            ct = Base64.decode(parts[3], Base64.NO_WRAP);
        } catch (IllegalArgumentException e) {
            throw err("«فك_تشفير_نص» النص المشفر تالف (base64 غلط)");
        }
        if (salt.length != 16 || iv.length != 12)
            throw err("«فك_تشفير_نص» النص المشفر تالف (أطوال غلط)");
        try {
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE,
                    new SecretKeySpec(deriveKey(password, salt), "AES"),
                    new GCMParameterSpec(128, iv));
            return new String(cipher.doFinal(ct), StandardCharsets.UTF_8);
        } catch (Exception e) {
            throw err("فك التشفير فشل — كلمة السر غلط أو النص اتعدل");
        }
    }

    // ---------- JWT HS256 ----------
    private static String b64url(byte[] raw) {
        return Base64.encodeToString(raw,
                Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING);
    }

    private static byte[] b64urlDecode(String text) {
        return Base64.decode(text, Base64.URL_SAFE | Base64.NO_WRAP);
    }

    private static byte[] hmacSha256(String secret, String data)
            throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(
                secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        return mac.doFinal(data.getBytes(StandardCharsets.UTF_8));
    }

    public static Object makeJwt(Object... a) {
        if (!(a[0] instanceof Map))
            throw err("«انشئ_رمز_ويب» البيانات قاموس، مثال: "
                    + "{\"المستخدم\": 5}");
        String secret = needText(a[1], "انشئ_رمز_ويب");
        if (secret.length() < 16)
            throw err("«انشئ_رمز_ويب» السر لازم 16 حرف على الأقل — "
                    + "استخدم «رمز_آمن» واحفظه بـ«احفظ_آمن»");
        long ttl = a.length > 2
                ? needInt(a[2], "انشئ_رمز_ويب", 1, 365L * 24 * 3600)
                : 3600;
        Map<Object, Object> payload = new LinkedHashMap<>();
        for (Map.Entry<?, ?> e : ((Map<?, ?>) a[0]).entrySet())
            payload.put(e.getKey(), e.getValue());
        long now = System.currentTimeMillis() / 1000;
        payload.put("iat", (double) now);
        payload.put("exp", (double) (now + ttl));
        Map<Object, Object> header = new LinkedHashMap<>();
        header.put("alg", "HS256");
        header.put("typ", "JWT");
        String signing = b64url(((String) SahlWave16Data.jsonCompact(header))
                .getBytes(StandardCharsets.UTF_8))
                + "." + b64url(((String) SahlWave16Data.jsonCompact(payload))
                .getBytes(StandardCharsets.UTF_8));
        try {
            return signing + "." + b64url(hmacSha256(secret, signing));
        } catch (Exception e) {
            throw err("إنشاء رمز الويب فشل: " + e.getMessage());
        }
    }

    public static Object verifyJwt(Object... a) {
        String token = needText(a[0], "تحقق_رمز_ويب").trim();
        String secret = needText(a[1], "تحقق_رمز_ويب");
        String[] parts = token.split("\\.");
        if (parts.length != 3)
            throw err("«تحقق_رمز_ويب» الرمز مش JWT (لازم 3 أجزاء)");
        Object header, payload;
        byte[] given;
        try {
            header = SahlWave16Data.parseJsonText(new String(
                    b64urlDecode(parts[0]), StandardCharsets.UTF_8));
            payload = SahlWave16Data.parseJsonText(new String(
                    b64urlDecode(parts[1]), StandardCharsets.UTF_8));
            given = b64urlDecode(parts[2]);
        } catch (RuntimeException e) {
            throw err("«تحقق_رمز_ويب» الرمز تالف ومش قابل للقراءة");
        }
        if (!(header instanceof Map)
                || !"HS256".equals(((Map<?, ?>) header).get("alg")))
            throw err("«تحقق_رمز_ويب» خوارزمية الرمز مرفوضة — HS256 بس "
                    + "(«none» وغيرها مش مقبولة)");
        try {
            if (!MessageDigest.isEqual(
                    hmacSha256(secret, parts[0] + "." + parts[1]), given))
                throw err("«تحقق_رمز_ويب» التوقيع غلط — الرمز مزور "
                        + "أو السر غلط");
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw err("تحقق رمز الويب فشل: " + e.getMessage());
        }
        if (!(payload instanceof Map))
            throw err("«تحقق_رمز_ويب» بيانات الرمز مش قاموس");
        if (secret.length() < 16)
            throw err("«تحقق_رمز_ويب» السر لازم 16 حرف على الأقل — "
                    + "نفس شرط «انشئ_رمز_ويب»");
        Map<?, ?> claims = (Map<?, ?>) payload;
        double now = System.currentTimeMillis() / 1000.0;
        for (String claim : new String[]{"exp", "nbf", "iat"})
            if (claims.containsKey(claim)
                    && !(claims.get(claim) instanceof Number))
                throw err("«تحقق_رمز_ويب» ادعاء «" + claim
                        + "» لازم يكون رقم (ثواني Unix)، مش نص/منطقي");
        Object exp = claims.get("exp");
        if (exp instanceof Number
                && now > ((Number) exp).doubleValue())
            throw err("«تحقق_رمز_ويب» الرمز انتهت صلاحيته");
        Object nbf = claims.get("nbf");
        if (nbf instanceof Number
                && now < ((Number) nbf).doubleValue())
            throw err("«تحقق_رمز_ويب» الرمز لسه مش ساري "
                    + "(nbf في المستقبل)");
        return payload;
    }

    // ---------- كلمات سر ----------
    private static final Set<String> COMMON = new HashSet<>(Arrays.asList(
            "123456", "123456789", "12345678", "12345", "1234567",
            "password", "qwerty", "abc123", "111111", "123123", "admin",
            "letmein", "welcome", "monkey", "dragon", "football",
            "iloveyou", "sunshine", "master", "shadow", "superman",
            "michael", "ninja", "mustang", "password1", "1234567890",
            "000000", "654321", "666666", "7777777", "123qwe",
            "qwerty123", "1q2w3e4r", "zxcvbnm", "asdfgh", "killer",
            "hunter", "charlie", "aa123456", "donald", "freedom",
            "whatever", "princess", "solo", "starwars", "cheese",
            "computer", "samsung", "egypt", "cairo", "ahmed", "mohamed",
            "mostafa", "allah", "islam", "quran", "habibi", "love123",
            "passw0rd", "p@ssw0rd", "secret", "123456a", "a123456",
            "abcd1234", "1qaz2wsx", "qazwsx", "123321", "112233",
            "121212", "123654", "777777", "555555", "999999", "888888",
            "333333", "444444", "222222", "010010", "0123456789",
            "987654321", "123456789a", "football1", "baseball", "jordan",
            "tigger", "buster", "soccer", "hockey", "george", "andrew",
            "joshua", "daniel", "matthew", "robert", "thomas", "hassan",
            "0123456789", "9876543210", "qwertyuiop", "asdfghjkl",
            "zxcvbnm123"));

    public static Object isCommonPassword(Object... a) {
        String low = needText(a[0], "كلمة_سر_شائعة").trim()
                .toLowerCase(java.util.Locale.ROOT);
        if (COMMON.contains(low)) return true;
        if (low.length() >= 4) {
            boolean same = true;
            for (int i = 1; i < low.length(); i++)
                if (low.charAt(i) != low.charAt(0)) same = false;
            if (same) return true;
        }
        return false;
    }

    public static Object generatePassword(Object... a) {
        long n = a.length > 0
                ? needInt(a[0], "مولد_كلمة_سر", 8, 128) : 16;
        boolean symbols = a.length <= 1
                || !(Boolean.FALSE.equals(a[1]) || "غلط".equals(a[1]));
        String lower = "abcdefghjkmnpqrstuvwxyz";
        String upper = "ABCDEFGHJKMNPQRSTUVWXYZ";
        String digits = "23456789";
        String syms = "!@#$%^&*()-_=+";
        String pool = lower + upper + digits + (symbols ? syms : "");
        List<Character> chars = new ArrayList<>();
        chars.add(lower.charAt(RANDOM.nextInt(lower.length())));
        chars.add(upper.charAt(RANDOM.nextInt(upper.length())));
        chars.add(digits.charAt(RANDOM.nextInt(digits.length())));
        if (symbols) chars.add(syms.charAt(RANDOM.nextInt(syms.length())));
        while (chars.size() < n)
            chars.add(pool.charAt(RANDOM.nextInt(pool.length())));
        for (int i = chars.size() - 1; i > 0; i--) {
            int j = RANDOM.nextInt(i + 1);
            Character tmp = chars.get(i);
            chars.set(i, chars.get(j));
            chars.set(j, tmp);
        }
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < n; i++) out.append(chars.get(i));
        return out.toString();
    }

    // ---------- تثبيت شهادة ----------
    public static Object validPin(Object... a) {
        String pin = needText(a[0], "بصمة_شهادة_صحيحة").trim();
        if (!pin.startsWith("sha256/")) return false;
        try {
            return Base64.decode(pin.substring(7),
                    Base64.NO_WRAP).length == 32;
        } catch (IllegalArgumentException e) {
            return false;
        }
    }

    public static Object hostPinned(Object... a) {
        String host = needText(a[0], "هل_مضيف_مثبت").trim()
                .toLowerCase(java.util.Locale.ROOT);
        for (String[] row : SahlSecurityConfig.PINS) {
            String pattern = row[0].toLowerCase(java.util.Locale.ROOT);
            boolean match = pattern.startsWith("*.")
                    ? host.endsWith(pattern.substring(1))
                            && !host.equals(pattern.substring(2))
                    : host.equals(pattern);
            if (match) return true;
        }
        return false;
    }

    public static Object pinningList(Object... a) {
        Map<Object, Object> out = new LinkedHashMap<>();
        for (String[] row : SahlSecurityConfig.PINS) {
            @SuppressWarnings("unchecked")
            List<Object> pins = (List<Object>) out.get(row[0]);
            if (pins == null) {
                pins = new ArrayList<>();
                out.put(row[0], pins);
            }
            pins.add(row[1]);
        }
        return out;
    }
}
