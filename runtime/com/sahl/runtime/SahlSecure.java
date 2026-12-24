package com.sahl.runtime;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;

import java.net.HttpURLConnection;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLEngine;
import javax.net.ssl.TrustManager;
import javax.net.ssl.TrustManagerFactory;
import javax.net.ssl.X509ExtendedTrustManager;
import javax.net.ssl.X509TrustManager;

/**
 * أمان سهل: تخزين مشفر + تثبيت شهادة.
 *
 * احفظ_آمن/اقرا_آمن: قيمة مشفرة AES-256-GCM بمفتاح جوه AndroidKeyStore
 * (المفتاح مايطلعش بره الهاتف أبداً) وبتتخزن Base64(IV||ciphertext)
 * في SharedPreferences خاصة — نفس فكرة EncryptedSharedPreferences
 * من غير مكتبة خارجية.
 *
 * تثبيت الشهادة: بصمات sha256/<base64> للمفتاح العام من sahl.json
 * (security.certificate_pinning) بتتفحص جوه الـTLS handshake قبل أي
 * بيانات ما تتبعت، فوق فحص النظام الافتراضي للشهادة.
 */
public final class SahlSecure {
    private static final String KEY_ALIAS = "sahl_secure_key";
    private static final String PREFS = "sahl_secure_v1";
    private SahlSecure() {}

    // ---------- تخزين آمن ----------
    private static SecretKey key() throws Exception {
        KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);
        if (ks.containsAlias(KEY_ALIAS))
            return (SecretKey) ks.getKey(KEY_ALIAS, null);
        KeyGenerator gen = KeyGenerator.getInstance(
                KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        gen.init(new KeyGenParameterSpec.Builder(KEY_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT
                        | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(
                        KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build());
        return gen.generateKey();
    }

    private static SharedPreferences prefs() {
        if (SahlRT.activity == null)
            throw new RuntimeException(
                "التخزين الآمن محتاج التطبيق يكون شغال على الهاتف");
        return SahlRT.activity.getSharedPreferences(
                PREFS, Context.MODE_PRIVATE);
    }

    // مغلف مهلة (موجة 22): القيمة المؤقتة بتتخزن جوه التشفير نفسه
    // بمقدمة خاصة، فاقرا_آمن بتشوف الانتهاء وتمسح وترجع الافتراضي.
    private static final String TTL_PREFIX = "\u0001sahlttl:";

    private static String encryptValue(String value) throws Exception {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, key());
        byte[] iv = cipher.getIV();
        byte[] ct = cipher.doFinal(value.getBytes("UTF-8"));
        byte[] blob = new byte[iv.length + ct.length];
        System.arraycopy(iv, 0, blob, 0, iv.length);
        System.arraycopy(ct, 0, blob, iv.length, ct.length);
        return Base64.encodeToString(blob, Base64.NO_WRAP);
    }

    private static String decryptValue(String stored) throws Exception {
        byte[] blob = Base64.decode(stored, Base64.NO_WRAP);
        byte[] iv = new byte[12];
        System.arraycopy(blob, 0, iv, 0, 12);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, key(),
                new GCMParameterSpec(128, iv));
        return new String(cipher.doFinal(blob, 12, blob.length - 12),
                "UTF-8");
    }

    /** احفظ_آمن(مفتاح، قيمة): تشفير AES-GCM بمفتاح AndroidKeyStore. */
    public static Object save(Object... a) {
        if (a.length != 2)
            throw new RuntimeException(
                "الدالة «احفظ_آمن» بتاخد 2 قيمة، جالها " + a.length);
        try {
            prefs().edit().putString(SahlRT.text(a[0]),
                    encryptValue(SahlRT.text(a[1]))).apply();
            return a[1];
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new RuntimeException("الحفظ الآمن فشل: " + e.getMessage());
        }
    }

    /** احفظ_آمن_مؤقت(مفتاح، قيمة، ثواني): تنتهي وتمسح نفسها بعد المهلة. */
    public static Object saveTtl(Object... a) {
        if (a.length != 3)
            throw new RuntimeException(
                "الدالة «احفظ_آمن_مؤقت» بتاخد 3 قيمة، جالها " + a.length);
        if (!(a[2] instanceof Number)
                || ((Number) a[2]).doubleValue()
                        != Math.floor(((Number) a[2]).doubleValue()))
            throw new RuntimeException(
                "«احفظ_آمن_مؤقت» المهلة عدد صحيح بالثواني");
        long ttl = ((Number) a[2]).longValue();
        if (ttl < 1 || ttl > 365L * 24 * 3600)
            throw new RuntimeException(
                "«احفظ_آمن_مؤقت» المهلة من ثانية لسنة، جالها " + ttl);
        long expiry = System.currentTimeMillis() + ttl * 1000;
        try {
            prefs().edit().putString(SahlRT.text(a[0]),
                    encryptValue(TTL_PREFIX + expiry + ":"
                            + SahlRT.text(a[1]))).apply();
            return a[1];
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new RuntimeException("الحفظ الآمن فشل: " + e.getMessage());
        }
    }

    /** يفك المغلف: قيمة منتهية = null وتمسح من التخزين. */
    private static String unwrap(String name, String plain) {
        if (!plain.startsWith(TTL_PREFIX)) return plain;
        int colon = plain.indexOf(':', TTL_PREFIX.length());
        if (colon < 0) return plain;
        try {
            long expiry = Long.parseLong(
                    plain.substring(TTL_PREFIX.length(), colon));
            if (System.currentTimeMillis() > expiry) {
                prefs().edit().remove(name).apply();
                return null;
            }
            return plain.substring(colon + 1);
        } catch (NumberFormatException e) {
            return plain;
        }
    }

    /** اقرا_آمن(مفتاح، افتراضي؟): فك التشفير، أو الافتراضي لو مش موجود/منتهي. */
    public static Object load(Object... a) {
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                "الدالة «اقرا_آمن» بتاخد من 1 لـ 2 قيمة، جالها " + a.length);
        Object def = a.length > 1 ? a[1] : "";
        String name = SahlRT.text(a[0]);
        String stored = prefs().getString(name, null);
        if (stored == null) return def;
        try {
            String value = unwrap(name, decryptValue(stored));
            return value == null ? def : value;
        } catch (Exception e) {
            throw new RuntimeException(
                "القيمة الآمنة «" + name
                + "» مش قادر أفك تشفيرها — ممكن تكون اتعدلت "
                + "أو مفتاح الهاتف اتغير");
        }
    }

    /** امسح_آمن(مفتاح). */
    public static Object remove(Object... a) {
        if (a.length != 1)
            throw new RuntimeException(
                "الدالة «امسح_آمن» بتاخد 1 قيمة، جالها " + a.length);
        boolean existed = prefs().contains(SahlRT.text(a[0]));
        prefs().edit().remove(SahlRT.text(a[0])).apply();
        return existed;
    }

    /** مفاتيح_آمنة(): أسماء المفاتيح بس (من غير قيم)، المنتهي بيتمسح. */
    public static Object keys(Object... a) {
        List<Object> out = new ArrayList<>();
        for (String name : new ArrayList<>(prefs().getAll().keySet())) {
            String stored = prefs().getString(name, null);
            if (stored == null) continue;
            try {
                if (unwrap(name, decryptValue(stored)) != null)
                    out.add(name);
            } catch (Exception e) {
                out.add(name);  // تالف: الاسم يظهر عشان يتمسح صراحة
            }
        }
        Collections.sort(out, (x, y) ->
                String.valueOf(x).compareTo(String.valueOf(y)));
        return out;
    }

    /** هل_آمن_موجود(مفتاح): موجود ولسه ما انتهاش. */
    public static Object exists(Object... a) {
        String name = SahlRT.text(a[0]);
        String stored = prefs().getString(name, null);
        if (stored == null) return false;
        try {
            return unwrap(name, decryptValue(stored)) != null;
        } catch (Exception e) {
            return true;
        }
    }

    /** امسح_كل_آمن(): يمسح كل القيم الآمنة ويرجع عددها. */
    public static Object wipeAll(Object... a) {
        int n = prefs().getAll().size();
        prefs().edit().clear().apply();
        return (double) n;
    }

    /**
     * جدد_مفتاح_آمن(): تدوير حقيقي — فك كل القيم بالمفتاح القديم،
     * حذف مفتاح AndroidKeyStore، توليد مفتاح جديد وإعادة التشفير.
     * قيمة تالفة بتوقف التدوير قبل حذف أي حاجة.
     */
    public static Object rotateKey(Object... a) {
        Map<String, String> plain = new LinkedHashMap<>();
        for (Map.Entry<String, ?> e : prefs().getAll().entrySet()) {
            if (!(e.getValue() instanceof String)) continue;
            try {
                plain.put(e.getKey(), decryptValue((String) e.getValue()));
            } catch (Exception ex) {
                throw new RuntimeException(
                    "تدوير المفتاح وقف: القيمة «" + e.getKey()
                    + "» مش قابلة لفك التشفير — امسحها الأول بـ«امسح_آمن»");
            }
        }
        try {
            KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
            ks.load(null);
            if (ks.containsAlias(KEY_ALIAS)) ks.deleteEntry(KEY_ALIAS);
            SharedPreferences.Editor editor = prefs().edit().clear();
            for (Map.Entry<String, String> e : plain.entrySet())
                editor.putString(e.getKey(), encryptValue(e.getValue()));
            editor.apply();
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new RuntimeException(
                "تدوير مفتاح التخزين الآمن فشل: " + e.getMessage());
        }
        Map<Object, Object> out = new LinkedHashMap<>();
        out.put("عدد", (double) plain.size());
        out.put("مدور", true);
        out.put("ملاحظة", "مفتاح AndroidKeyStore جديد والقيم اتشفرت بيه");
        return out;
    }

    /** حالة_تخزين_آمن(): عدد/تشفير/خوارزمية من غير أي قيمة. */
    public static Object status(Object... a) {
        Map<Object, Object> out = new LinkedHashMap<>();
        out.put("عدد", (double) ((List<?>) keys()).size());
        out.put("مشفر", true);
        out.put("خوارزمية", "AES-256-GCM بـAndroidKeyStore");
        out.put("ملاحظة", "المفتاح جوه الهاتف ومبيطلعش منه");
        return out;
    }

    // ---------- cleartext ----------
    /**
     * يرفض http المكشوف (usesCleartextTraffic=false في المانيفست
     * وإعداد أمان الشبكة المولّد) برسالة عربية واضحة بدل خطأ نظام
     * غامض. الاستثناء الوحيد localhost/127.0.0.1 للتطوير المحلي،
     * وهو نفس الاستثناء المعلن في network_security_config.
     */
    public static void requireHttps(String url) {
        if (url == null) return;
        String u = url.trim().toLowerCase(java.util.Locale.ROOT);
        if (u.startsWith("https://")) return;
        if (u.startsWith("http://localhost")
                || u.startsWith("http://127.0.0.1")) return;
        if (u.startsWith("http://"))
            throw new RuntimeException(
                "رابط http المكشوف مرفوض لأمان التطبيق — استخدم "
                + "https:// بدل http:// في «" + url + "»");
    }

    // ---------- تثبيت الشهادة ----------
    private static List<String> pinsFor(String host) {
        List<String> out = new ArrayList<>();
        if (host == null) return out;
        String h = host.toLowerCase();
        for (String[] row : SahlSecurityConfig.PINS) {
            String pattern = row[0].toLowerCase();
            boolean match = pattern.startsWith("*.")
                    ? h.endsWith(pattern.substring(1))
                            && !h.equals(pattern.substring(2))
                    : h.equals(pattern);
            if (match) out.add(row[1]);
        }
        return out;
    }

    private static void checkPin(String host, X509Certificate[] chain)
            throws CertificateException {
        List<String> pins = pinsFor(host);
        if (pins.isEmpty()) return;
        try {
            byte[] spki = chain[0].getPublicKey().getEncoded();
            String actual = "sha256/" + Base64.encodeToString(
                    MessageDigest.getInstance("SHA-256").digest(spki),
                    Base64.NO_WRAP);
            if (!pins.contains(actual))
                throw new CertificateException(
                    "بصمة شهادة «" + host + "» مش مطابقة للمثبتة في "
                    + "sahl.json — الاتصال اترفض (احتمال هجوم وسيط)");
        } catch (CertificateException e) {
            throw e;
        } catch (Exception e) {
            throw new CertificateException(
                    "فحص بصمة شهادة «" + host + "» فشل: " + e.getMessage());
        }
    }

    /**
     * يركب تثبيت الشهادة على اتصال HTTPS قبل الإرسال. مضيف من غير
     * بصمات معلنة بيعدي بفحص النظام العادي بس.
     */
    public static void applyPinning(HttpURLConnection conn) {
        String host = conn.getURL().getHost();
        if (pinsFor(host).isEmpty()) return;
        if (!(conn instanceof HttpsURLConnection))
            throw new RuntimeException(
                "تثبيت الشهادة لـ«" + host + "» محتاج https:// مش http://");
        try {
            TrustManagerFactory tmf = TrustManagerFactory.getInstance(
                    TrustManagerFactory.getDefaultAlgorithm());
            tmf.init((KeyStore) null);
            X509TrustManager base = null;
            for (TrustManager tm : tmf.getTrustManagers())
                if (tm instanceof X509TrustManager)
                    base = (X509TrustManager) tm;
            final X509TrustManager delegate = base;
            X509ExtendedTrustManager wrapper = new X509ExtendedTrustManager() {
                public void checkClientTrusted(X509Certificate[] c,
                        String auth) throws CertificateException {
                    delegate.checkClientTrusted(c, auth);
                }
                public void checkServerTrusted(X509Certificate[] c,
                        String auth) throws CertificateException {
                    delegate.checkServerTrusted(c, auth);
                    checkPin(host, c);
                }
                public void checkClientTrusted(X509Certificate[] c,
                        String auth, java.net.Socket s)
                        throws CertificateException {
                    checkClientTrusted(c, auth);
                }
                public void checkServerTrusted(X509Certificate[] c,
                        String auth, java.net.Socket s)
                        throws CertificateException {
                    if (delegate instanceof X509ExtendedTrustManager)
                        ((X509ExtendedTrustManager) delegate)
                                .checkServerTrusted(c, auth, s);
                    else delegate.checkServerTrusted(c, auth);
                    checkPin(host, c);
                }
                public void checkClientTrusted(X509Certificate[] c,
                        String auth, SSLEngine e)
                        throws CertificateException {
                    checkClientTrusted(c, auth);
                }
                public void checkServerTrusted(X509Certificate[] c,
                        String auth, SSLEngine e)
                        throws CertificateException {
                    if (delegate instanceof X509ExtendedTrustManager)
                        ((X509ExtendedTrustManager) delegate)
                                .checkServerTrusted(c, auth, e);
                    else delegate.checkServerTrusted(c, auth);
                    String peer = e.getPeerHost() != null
                            ? e.getPeerHost() : host;
                    checkPin(peer, c);
                }
                public X509Certificate[] getAcceptedIssuers() {
                    return delegate.getAcceptedIssuers();
                }
            };
            SSLContext ctx = SSLContext.getInstance("TLS");
            ctx.init(null, new TrustManager[]{wrapper}, null);
            ((HttpsURLConnection) conn).setSSLSocketFactory(
                    ctx.getSocketFactory());
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new RuntimeException(
                "تركيب تثبيت شهادة «" + host + "» فشل: " + e.getMessage());
        }
    }
}
