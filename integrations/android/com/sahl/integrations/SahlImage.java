package com.sahl.integrations;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Handler;
import android.os.Looper;
import android.util.LruCache;
import android.widget.ImageView;

import java.io.File;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * SahlImage — تحميل صور من رابط أو ملف بـ BitmapFactory المدمج.
 * مفيش أي مكتبة خارجية (Coil/Glide بدائل أغنى في الخارطة).
 * فيه كاش ذاكرة صغير وتصغير تلقائي للصور الكبيرة عشان الرام.
 *
 * الحالة: شغال دلوقتي (مترجم ضد android.jar).
 * الصلاحية: android.permission.INTERNET للروابط (في سهل: صلاحية "انترنت").
 *   ملف من تخزين التطبيق نفسه: من غير صلاحية.
 * مفتاح API: مفيش.
 */
public final class SahlImage {

    private SahlImage() {}

    public interface Callback {
        void onLoaded(Bitmap bitmap);
        void onError(Exception error);
    }

    private static final int MAX_DIMENSION = 1024;
    private static final LruCache<String, Bitmap> CACHE =
            new LruCache<String, Bitmap>(8 * 1024 * 1024) {
                @Override
                protected int sizeOf(String key, Bitmap bitmap) {
                    return bitmap.getByteCount();
                }
            };

    /** بيحمل صورة من رابط في الخلفية ويرجعها على خيط الواجهة. */
    public static void loadUrlAsync(final String url, final Callback callback) {
        Bitmap cached = CACHE.get(url);
        if (cached != null) {
            callback.onLoaded(cached);
            return;
        }
        runAsync(new Loader() {
            @Override public Bitmap load() throws Exception { return loadUrl(url); }
        }, url, callback);
    }

    /** بيحط الصورة في ImageView على طول لما توصل. */
    public static void loadInto(final String url, final ImageView imageView) {
        loadUrlAsync(url, new Callback() {
            @Override public void onLoaded(Bitmap bitmap) {
                imageView.setImageBitmap(bitmap);
            }
            @Override public void onError(Exception error) {
                // سيب الصورة الحالية زي ما هي — الفشل مش بيكسر الواجهة.
            }
        });
    }

    /** بيحمل صورة من ملف محلي في الخلفية. */
    public static void loadFileAsync(final File file, final Callback callback) {
        runAsync(new Loader() {
            @Override public Bitmap load() throws Exception { return loadFile(file); }
        }, null, callback);
    }

    /** تحميل متزامن من رابط — خيط خلفي فقط. */
    public static Bitmap loadUrl(String url) throws Exception {
        HttpURLConnection conn = (HttpURLConnection) new URL(url).openConnection();
        try {
            conn.setConnectTimeout(15000);
            conn.setReadTimeout(20000);
            conn.setRequestProperty("User-Agent", "Sahl/0.4 (Android)");
            int status = conn.getResponseCode();
            if (status < 200 || status >= 300) {
                throw new IllegalStateException("HTTP " + status + " من " + url);
            }
            InputStream stream = conn.getInputStream();
            try {
                Bitmap bitmap = decodeSampled(stream);
                if (bitmap == null) {
                    throw new IllegalStateException("الرد مش صورة صالحة: " + url);
                }
                return bitmap;
            } finally {
                stream.close();
            }
        } finally {
            conn.disconnect();
        }
    }

    /** تحميل متزامن من ملف محلي. */
    public static Bitmap loadFile(File file) throws Exception {
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        BitmapFactory.decodeFile(file.getAbsolutePath(), bounds);
        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sampleSize(bounds.outWidth, bounds.outHeight);
        Bitmap bitmap = BitmapFactory.decodeFile(file.getAbsolutePath(), options);
        if (bitmap == null) {
            throw new IllegalStateException("مش قادر أقرا الصورة: " + file.getName());
        }
        return bitmap;
    }

    private interface Loader { Bitmap load() throws Exception; }

    private static void runAsync(final Loader loader, final String cacheKey,
                                 final Callback callback) {
        final Handler main = new Handler(Looper.getMainLooper());
        new Thread(new Runnable() {
            @Override public void run() {
                try {
                    final Bitmap bitmap = loader.load();
                    if (cacheKey != null) CACHE.put(cacheKey, bitmap);
                    main.post(new Runnable() {
                        @Override public void run() { callback.onLoaded(bitmap); }
                    });
                } catch (final Exception e) {
                    main.post(new Runnable() {
                        @Override public void run() { callback.onError(e); }
                    });
                }
            }
        }, "sahl-image").start();
    }

    private static Bitmap decodeSampled(InputStream stream) throws Exception {
        // بنقرا البايتات كلها الأول عشان نقدر نفك مرتين (حدود ثم صورة مصغرة).
        java.io.ByteArrayOutputStream buffer = new java.io.ByteArrayOutputStream();
        byte[] chunk = new byte[8192];
        int n;
        while ((n = stream.read(chunk)) != -1) buffer.write(chunk, 0, n);
        byte[] bytes = buffer.toByteArray();
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        BitmapFactory.decodeByteArray(bytes, 0, bytes.length, bounds);
        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sampleSize(bounds.outWidth, bounds.outHeight);
        return BitmapFactory.decodeByteArray(bytes, 0, bytes.length, options);
    }

    private static int sampleSize(int width, int height) {
        int sample = 1;
        while (width / (sample * 2) >= MAX_DIMENSION
                || height / (sample * 2) >= MAX_DIMENSION) {
            sample *= 2;
        }
        return sample;
    }
}
