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
import java.util.List;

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

    /** احفظ_آمن(مفتاح، قيمة): تشفير AES-GCM بمفتاح AndroidKeyStore. */
    public static Object save(Object... a) {
        if (a.length != 2)
            throw new RuntimeException(
                "الدالة «احفظ_آمن» بتاخد 2 قيمة، جالها " + a.length);
        try {
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE, key());
            byte[] iv = cipher.getIV();
            byte[] ct = cipher.doFinal(
                    SahlRT.text(a[1]).getBytes("UTF-8"));
            byte[] blob = new byte[iv.length + ct.length];
            System.arraycopy(iv, 0, blob, 0, iv.length);
            System.arraycopy(ct, 0, blob, iv.length, ct.length);
            prefs().edit().putString(SahlRT.text(a[0]),
                    Base64.encodeToString(blob, Base64.NO_WRAP)).apply();
            return a[1];
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new RuntimeException("الحفظ الآمن فشل: " + e.getMessage());
        }
    }

    /** اقرا_آمن(مفتاح، افتراضي؟): فك التشفير، أو الافتراضي لو مش موجود. */
    public static Object load(Object... a) {
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                "الدالة «اقرا_آمن» بتاخد من 1 لـ 2 قيمة، جالها " + a.length);
        Object def = a.length > 1 ? a[1] : "";
        String stored = prefs().getString(SahlRT.text(a[0]), null);
        if (stored == null) return def;
        try {
            byte[] blob = Base64.decode(stored, Base64.NO_WRAP);
            byte[] iv = new byte[12];
            System.arraycopy(blob, 0, iv, 0, 12);
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE, key(),
                    new GCMParameterSpec(128, iv));
            byte[] pt = cipher.doFinal(blob, 12, blob.length - 12);
            return new String(pt, "UTF-8");
        } catch (Exception e) {
            throw new RuntimeException(
                "القيمة الآمنة «" + SahlRT.text(a[0])
                + "» مش قادر أفك تشفيرها — ممكن تكون اتعدلت "
                + "أو مفتاح الهاتف اتغير");
        }
    }

    /** امسح_آمن(مفتاح). */
    public static Object remove(Object... a) {
        if (a.length != 1)
            throw new RuntimeException(
                "الدالة «امسح_آمن» بتاخد 1 قيمة، جالها " + a.length);
        prefs().edit().remove(SahlRT.text(a[0])).apply();
        return true;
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
