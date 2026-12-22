package com.sahl.integrations;

import android.os.Handler;
import android.os.Looper;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * SahlNet — HTTP GET/POST حقيقي بـ HttpURLConnection المدمج في أندرويد.
 * مفيش أي مكتبة خارجية (offline-safe وقت البناء).
 *
 * الحالة: شغال دلوقتي (مترجم ضد android.jar، لسه مش مربوط بالمترجم).
 * الصلاحية: android.permission.INTERNET  (في سهل: صلاحية "انترنت")
 * مفتاح API: حسب الخدمة اللي بتكلمها، الكلاس نفسه مش محتاج مفتاح.
 * ملحوظة: الدوال المتزامنة (get/post) لازم تتنده من خيط خلفي،
 * والدوال غير المتزامنة (getAsync/postJsonAsync) بترجع النتيجة على خيط الواجهة.
 */
public final class SahlNet {

    private SahlNet() {}

    /** نتيجة طلب HTTP: كود الحالة + جسم الرد كنص. */
    public static final class Result {
        public final int status;
        public final String body;

        public Result(int status, String body) {
            this.status = status;
            this.body = body == null ? "" : body;
        }

        public boolean ok() {
            return status >= 200 && status < 300;
        }
    }

    public interface Callback {
        void onResult(Result result);
        void onError(Exception error);
    }

    private static final int CONNECT_TIMEOUT_MS = 15000;
    private static final int READ_TIMEOUT_MS = 20000;

    /** GET متزامن — خيط خلفي فقط. */
    public static Result get(String url) throws Exception {
        return request("GET", url, null, null);
    }

    /** GET متزامن مع هيدرز إضافية (مثل Authorization). */
    public static Result get(String url, Map<String, String> headers) throws Exception {
        return request("GET", url, null, headers);
    }

    /** POST بجسم JSON متزامن — خيط خلفي فقط. */
    public static Result postJson(String url, String jsonBody) throws Exception {
        Map<String, String> headers = new LinkedHashMap<>();
        headers.put("Content-Type", "application/json; charset=utf-8");
        return request("POST", url, jsonBody, headers);
    }

    /** POST بجسم JSON مع هيدرز إضافية (المفتاح بيتحط هنا لو الخدمة محتاجاه). */
    public static Result postJson(String url, String jsonBody,
                                  Map<String, String> extraHeaders) throws Exception {
        Map<String, String> headers = new LinkedHashMap<>();
        headers.put("Content-Type", "application/json; charset=utf-8");
        if (extraHeaders != null) headers.putAll(extraHeaders);
        return request("POST", url, jsonBody, headers);
    }

    public static void getAsync(final String url, final Callback callback) {
        runAsync(new Task() {
            @Override public Result run() throws Exception { return get(url); }
        }, callback);
    }

    public static void postJsonAsync(final String url, final String jsonBody,
                                     final Callback callback) {
        runAsync(new Task() {
            @Override public Result run() throws Exception { return postJson(url, jsonBody); }
        }, callback);
    }

    private interface Task { Result run() throws Exception; }

    private static void runAsync(final Task task, final Callback callback) {
        final Handler main = new Handler(Looper.getMainLooper());
        new Thread(new Runnable() {
            @Override public void run() {
                try {
                    final Result result = task.run();
                    main.post(new Runnable() {
                        @Override public void run() { callback.onResult(result); }
                    });
                } catch (final Exception e) {
                    main.post(new Runnable() {
                        @Override public void run() { callback.onError(e); }
                    });
                }
            }
        }, "sahl-net").start();
    }

    private static Result request(String method, String url, String body,
                                  Map<String, String> headers) throws Exception {
        HttpURLConnection conn = (HttpURLConnection) new URL(url).openConnection();
        try {
            conn.setRequestMethod(method);
            conn.setConnectTimeout(CONNECT_TIMEOUT_MS);
            conn.setReadTimeout(READ_TIMEOUT_MS);
            conn.setRequestProperty("Accept", "application/json, text/plain, */*");
            conn.setRequestProperty("User-Agent", "Sahl/0.4 (Android)");
            if (headers != null) {
                for (Map.Entry<String, String> h : headers.entrySet()) {
                    conn.setRequestProperty(h.getKey(), h.getValue());
                }
            }
            if (body != null) {
                conn.setDoOutput(true);
                byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
                conn.setFixedLengthStreamingMode(bytes.length);
                OutputStream out = conn.getOutputStream();
                try {
                    out.write(bytes);
                } finally {
                    out.close();
                }
            }
            int status = conn.getResponseCode();
            InputStream stream = status >= 400 ? conn.getErrorStream() : conn.getInputStream();
            return new Result(status, readAll(stream));
        } finally {
            conn.disconnect();
        }
    }

    private static String readAll(InputStream stream) throws Exception {
        if (stream == null) return "";
        StringBuilder sb = new StringBuilder();
        BufferedReader reader =
                new BufferedReader(new InputStreamReader(stream, StandardCharsets.UTF_8));
        try {
            char[] buffer = new char[4096];
            int n;
            while ((n = reader.read(buffer)) != -1) {
                sb.append(buffer, 0, n);
            }
        } finally {
            reader.close();
        }
        return sb.toString();
    }
}
