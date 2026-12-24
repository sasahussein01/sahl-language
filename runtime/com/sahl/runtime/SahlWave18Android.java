package com.sahl.runtime;

import android.Manifest;
import android.app.Activity;
import android.app.AlarmManager;
import android.app.DownloadManager;
import android.app.KeyguardManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.RemoteInput;
import android.appwidget.AppWidgetManager;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.content.res.Configuration;
import android.database.Cursor;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.location.Address;
import android.location.Geocoder;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaRecorder;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.net.Uri;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.provider.MediaStore;
import android.provider.Settings;
import android.util.DisplayMetrics;
import android.view.WindowManager;

import java.io.File;
import java.io.FileInputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * موجة 18 — قدرات جهاز أندرويد متقدمة بواجهات رسمية ومن غير مكتبات:
 * منتقي وسائط، تسجيل فيديو/صوت، MediaStore، صوت/تركيز، ترميز جغرافي،
 * إشعار برد/مجموعة/تقدم، منبه إشعار، مدير تنزيلات، قفل استيقاظ،
 * ويدجت، نيات/إعدادات، صلاحيات متعددة، أمان جهاز، مراقبة شبكة/بطارية.
 * المستقبلات (رد/منبه) بتتعلن في المانيفست بس لو مستخدمة.
 */
public final class SahlWave18Android {
    private SahlWave18Android() {}

    private static final int REQ_MEDIA = 7811;
    private static final int REQ_VIDEO = 7812;
    private static final int REQ_PERMS = 7813;
    private static final String PREFS = "sahl_wave18";
    private static final String CHANNEL = "sahl_wave18";
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private static Activity activity;
    private static Object mediaCallback;
    private static Object videoCallback;
    private static Object replyCallback;
    private static Object permCallback;
    private static List<Map<String, Object>> permEntries;
    private static MediaRecorder recorder;
    private static File recordFile;
    private static long recordStarted;
    private static Object recordStopCallback;
    private static AudioFocusRequest focusRequest;
    private static PowerManager.WakeLock wakeLock;
    private static ConnectivityManager.NetworkCallback netCallback;
    private static BroadcastReceiver batteryReceiver;

    public static void init(Activity act) {
        if (act != null) activity = act;
    }

    // ---------------- مساعدات ----------------
    private static Activity act() {
        if (activity == null) activity = SahlRT.activity;
        if (activity == null) {
            throw new RuntimeException("مفيش نشاط أندرويد جاهز — الدالة "
                    + "دي بتشتغل في الـAPK بعد فتح التطبيق بس");
        }
        return activity;
    }

    private static Context ctx() { return act().getApplicationContext(); }
    private static String str(Object v) { return SahlWave18Pure.str(v); }
    private static Map<String, Object> opts(Object v) {
        return SahlWave18Pure.opts(v);
    }
    private static Object opt(Map<String, Object> o, String... k) {
        return SahlWave18Pure.opt(o, k);
    }
    private static Map<String, Object> map(Object... p) {
        return SahlWave18Pure.map(p);
    }

    private static Map<String, Object> result(boolean ok, String reason,
                                              String note) {
        return map("ناجح", ok, "ok", ok, "سبب", reason, "reason", reason,
                "ملحوظة", note, "note", note);
    }

    private static Object callbackIn(Object... a) {
        for (Object arg : a) {
            if (arg instanceof SahlRT.SahlFn) return arg;
        }
        return null;
    }

    private static void deliver(final Object fn, final Object value) {
        if (fn == null) return;
        MAIN.post(() -> {
            try { SahlRT.callFn(fn, value); } catch (Throwable ignored) {}
        });
    }

    private static String needText(Object v, String what, int max) {
        String t = str(v);
        if (t.trim().isEmpty()) {
            throw new RuntimeException(what + " لازم نص مش فاضي");
        }
        if (t.length() > max) {
            throw new RuntimeException(what + " أطول من " + max + " حرف");
        }
        return t;
    }

    private static boolean truthy(Object v, boolean fallback) {
        if (v == null) return fallback;
        if (v instanceof Boolean) return (Boolean) v;
        return SahlRT.truthy(v);
    }

    private static void startIntent(Intent intent, String what) {
        try {
            act().startActivity(intent);
        } catch (android.content.ActivityNotFoundException e) {
            throw new RuntimeException("مفيش تطبيق على الجهاز بيستقبل "
                    + what + " — ثبّت تطبيق مناسب وجرّب تاني");
        }
    }

    private static NotificationManager notifications() {
        return (NotificationManager) ctx().getSystemService(
                Context.NOTIFICATION_SERVICE);
    }

    private static void ensureChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager nm = notifications();
            if (nm.getNotificationChannel(CHANNEL) == null) {
                nm.createNotificationChannel(new NotificationChannel(
                        CHANNEL, "إشعارات سهل",
                        NotificationManager.IMPORTANCE_DEFAULT));
            }
        }
    }

    private static Notification.Builder notifyBuilder() {
        ensureChannel();
        Notification.Builder b = Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(ctx(), CHANNEL)
                : new Notification.Builder(ctx());
        return b.setSmallIcon(android.R.drawable.ic_dialog_info)
                .setAutoCancel(true);
    }

    private static PendingIntent openAppIntent(int code, String action,
                                               int id) {
        Intent intent = new Intent(ctx(), act().getClass());
        intent.setAction(action);
        intent.putExtra("sahl_wave18_id", id);
        intent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP
                | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getActivity(ctx(), code, intent, flags);
    }

    // ---------------- كاميرا/وسائط ----------------
    public static Object pickMedia(Object... a) {
        Map<String, Object> o = opts(a.length > 0 ? a[0] : null);
        String kind = str(opt(o, "نوع", "kind"));
        if (kind.isEmpty()) kind = "صور";
        boolean multi = truthy(opt(o, "متعدد", "multiple"), false);
        mediaCallback = callbackIn(a);
        Intent intent;
        String picker;
        if (Build.VERSION.SDK_INT >= 33) {
            intent = new Intent(MediaStore.ACTION_PICK_IMAGES);
            picker = "photo_picker";
            if (kind.equals("فيديو") || kind.equals("video")) {
                intent.setType("video/*");
            } else if (kind.equals("الكل") || kind.equals("all")) {
                intent.setType("*/*");
            } else if (!kind.equals("صور") && !kind.equals("images")) {
                throw new RuntimeException(
                        "نوع الوسائط صور أو فيديو أو الكل");
            }
            if (multi) {
                int max = MediaStore.getPickImagesMaxLimit();
                intent.putExtra(MediaStore.EXTRA_PICK_IMAGES_MAX,
                        Math.min(20, Math.max(2, max)));
            }
        } else {
            // قبل أندرويد 13 مفيش منتقي صور نظام: منتقي مستندات رسمي
            intent = new Intent(Intent.ACTION_GET_CONTENT);
            picker = "document_picker_fallback";
            intent.setType(kind.equals("فيديو") || kind.equals("video")
                    ? "video/*" : kind.equals("الكل")
                    || kind.equals("all") ? "*/*" : "image/*");
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            if (multi) intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        }
        try {
            act().startActivityForResult(intent, REQ_MEDIA);
        } catch (Exception e) {
            Map<String, Object> out = result(false, "no_picker",
                    "مفيش منتقي وسائط على الجهاز: " + e.getMessage());
            deliver(mediaCallback, out);
            mediaCallback = null;
            return out;
        }
        Map<String, Object> out = result(true, "picker_opened",
                "اتفتح منتقي وسائط النظام — النتيجة في دالة الرد");
        out.put("منتقي", picker);
        out.put("picker", picker);
        return out;
    }

    public static Object recordVideo(Object... a) {
        Map<String, Object> o = opts(a.length > 0 ? a[0] : null);
        videoCallback = callbackIn(a);
        Intent intent = new Intent(MediaStore.ACTION_VIDEO_CAPTURE);
        Object quality = opt(o, "جودة", "quality");
        if (quality != null) {
            intent.putExtra(MediaStore.EXTRA_VIDEO_QUALITY,
                    truthy(quality, true) || str(quality).equals("عالية")
                            ? 1 : 0);
        }
        Object maxSeconds = opt(o, "مدة_قصوى", "max_seconds");
        if (maxSeconds instanceof Number) {
            intent.putExtra(MediaStore.EXTRA_DURATION_LIMIT,
                    Math.max(1, ((Number) maxSeconds).intValue()));
        }
        try {
            act().startActivityForResult(intent, REQ_VIDEO);
        } catch (Exception e) {
            Map<String, Object> out = result(false, "no_camera_app",
                    "مفيش تطبيق كاميرا بيستقبل تسجيل فيديو");
            deliver(videoCallback, out);
            videoCallback = null;
            return out;
        }
        return result(true, "camera_opened",
                "اتفتح تسجيل فيديو النظام — النتيجة في دالة الرد");
    }

    public static void handleActivityResult(Activity act, int requestCode,
                                            int resultCode, Intent data) {
        if (act != null) activity = act;
        if (requestCode == REQ_MEDIA) {
            List<Object> uris = new ArrayList<>();
            if (resultCode == Activity.RESULT_OK && data != null) {
                if (data.getClipData() != null) {
                    for (int i = 0; i < data.getClipData().getItemCount();
                         i++) {
                        Uri u = data.getClipData().getItemAt(i).getUri();
                        if (u != null) uris.add(u.toString());
                    }
                } else if (data.getData() != null) {
                    uris.add(data.getData().toString());
                }
            }
            Map<String, Object> out = result(!uris.isEmpty(),
                    uris.isEmpty() ? "canceled" : "picked",
                    uris.isEmpty() ? "اختيار الوسائط اتلغى"
                            : "اتختارت وسائط من منتقي النظام");
            out.put("روابط", uris);
            out.put("uris", uris);
            out.put("عدد", (long) uris.size());
            out.put("count", (long) uris.size());
            deliver(mediaCallback, out);
            mediaCallback = null;
        } else if (requestCode == REQ_VIDEO) {
            Uri uri = data == null ? null : data.getData();
            boolean ok = resultCode == Activity.RESULT_OK && uri != null;
            Map<String, Object> out = result(ok,
                    ok ? "recorded" : "canceled",
                    ok ? "اتسجل فيديو بكاميرا النظام"
                            : "تسجيل الفيديو اتلغى");
            if (uri != null) {
                out.put("رابط", uri.toString());
                out.put("uri", uri.toString());
            }
            deliver(videoCallback, out);
            videoCallback = null;
        }
    }

    private static File resolveAppFile(String path) {
        if (path.contains("..")) {
            throw new RuntimeException("مسار فيه «..» مرفوض");
        }
        Context c = ctx();
        List<File> roots = Arrays.asList(c.getFilesDir(), c.getCacheDir(),
                c.getExternalFilesDir(null), c.getExternalCacheDir());
        List<File> candidates = new ArrayList<>();
        File direct = new File(path);
        if (direct.isAbsolute()) candidates.add(direct);
        for (File root : roots) {
            if (root != null) candidates.add(new File(root, path));
        }
        for (File candidate : candidates) {
            try {
                String canonical = candidate.getCanonicalPath();
                for (File root : roots) {
                    if (root != null && canonical.startsWith(
                            root.getCanonicalPath() + File.separator)) {
                        return candidate;
                    }
                }
            } catch (Exception ignored) {}
        }
        return null;
    }

    public static Object saveToGallery(Object... a) {
        String path = needText(a[0], "مسار الصورة", 1000);
        Map<String, Object> o = opts(a.length > 1 ? a[1] : null);
        if (Build.VERSION.SDK_INT < 29) {
            return result(false, "needs_api29",
                    "حفظ المعرض من غير صلاحية تخزين محتاج أندرويد 10+ "
                            + "(API 29) — على الأقدم استخدم شارك_ملف");
        }
        File file = resolveAppFile(path);
        if (file == null || !file.isFile()) {
            throw new RuntimeException(
                    "الصورة مش موجودة جوه مجلدات التطبيق: " + path);
        }
        String name = str(opt(o, "اسم", "name"));
        if (name.isEmpty()) name = file.getName();
        String lower = name.toLowerCase(Locale.US);
        String mime = lower.endsWith(".png") ? "image/png"
                : lower.endsWith(".webp") ? "image/webp" : "image/jpeg";
        ContentValues values = new ContentValues();
        values.put(MediaStore.Images.Media.DISPLAY_NAME, name);
        values.put(MediaStore.Images.Media.MIME_TYPE, mime);
        values.put(MediaStore.Images.Media.RELATIVE_PATH,
                Environment.DIRECTORY_PICTURES + "/Sahl");
        values.put(MediaStore.Images.Media.IS_PENDING, 1);
        Uri uri = ctx().getContentResolver().insert(
                MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values);
        if (uri == null) {
            return result(false, "mediastore_failed",
                    "MediaStore رفض إنشاء الصورة في المعرض");
        }
        try (FileInputStream in = new FileInputStream(file);
             OutputStream out = ctx().getContentResolver()
                     .openOutputStream(uri)) {
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
        } catch (Exception e) {
            ctx().getContentResolver().delete(uri, null, null);
            return result(false, "copy_failed",
                    "فشل نسخ الصورة للمعرض: " + e.getMessage());
        }
        ContentValues done = new ContentValues();
        done.put(MediaStore.Images.Media.IS_PENDING, 0);
        ctx().getContentResolver().update(uri, done, null, null);
        Map<String, Object> out = result(true, "saved",
                "اتحفظت الصورة في معرض الجهاز (Pictures/Sahl)");
        out.put("رابط", uri.toString());
        out.put("uri", uri.toString());
        return out;
    }

    public static Object saveTextDownloads(Object... a) {
        String name = needText(a[0], "اسم الملف", 200)
                .replaceAll("[/\\\\]", "_");
        String text = str(a[1]);
        if (Build.VERSION.SDK_INT < 29) {
            return result(false, "needs_api29",
                    "حفظ التنزيلات من غير صلاحية تخزين محتاج أندرويد "
                            + "10+ (API 29)");
        }
        ContentValues values = new ContentValues();
        values.put(MediaStore.Downloads.DISPLAY_NAME, name);
        values.put(MediaStore.Downloads.MIME_TYPE, "text/plain");
        values.put(MediaStore.Downloads.RELATIVE_PATH,
                Environment.DIRECTORY_DOWNLOADS + "/Sahl");
        values.put(MediaStore.Downloads.IS_PENDING, 1);
        Uri uri = ctx().getContentResolver().insert(
                MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
        if (uri == null) {
            return result(false, "mediastore_failed",
                    "MediaStore رفض إنشاء الملف في التنزيلات");
        }
        try (OutputStream out = ctx().getContentResolver()
                .openOutputStream(uri)) {
            out.write(text.getBytes(StandardCharsets.UTF_8));
        } catch (Exception e) {
            ctx().getContentResolver().delete(uri, null, null);
            return result(false, "write_failed",
                    "فشل كتابة ملف التنزيلات: " + e.getMessage());
        }
        ContentValues done = new ContentValues();
        done.put(MediaStore.Downloads.IS_PENDING, 0);
        ctx().getContentResolver().update(uri, done, null, null);
        Map<String, Object> out = result(true, "saved",
                "اتحفظ الملف في تنزيلات الجهاز (Download/Sahl)");
        out.put("رابط", uri.toString());
        out.put("uri", uri.toString());
        return out;
    }

    public static Object recordAudio(Object... a) {
        Map<String, Object> o = opts(a.length > 0 ? a[0] : null);
        if (recorder != null) {
            return result(false, "already_recording",
                    "فيه تسجيل صوت شغال — اوقفه الأول");
        }
        if (Build.VERSION.SDK_INT >= 23 && ctx().checkSelfPermission(
                Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            Map<String, Object> out = result(false, "needs_permission",
                    "تسجيل الصوت محتاج إذن الميكروفون — اطلبه "
                            + "باطلب_صلاحيات([\"ميكروفون\"]) الأول");
            deliver(callbackIn(a), out);
            return out;
        }
        String name = str(opt(o, "اسم", "name"));
        if (name.isEmpty()) {
            name = "تسجيل-" + System.currentTimeMillis() + ".m4a";
        }
        name = name.replaceAll("[/\\\\]", "_");
        File dir = new File(ctx().getFilesDir(), "تسجيلات");
        dir.mkdirs();
        recordFile = new File(dir, name);
        try {
            recorder = Build.VERSION.SDK_INT >= 31
                    ? new MediaRecorder(ctx()) : new MediaRecorder();
            recorder.setAudioSource(MediaRecorder.AudioSource.MIC);
            recorder.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4);
            recorder.setAudioEncoder(MediaRecorder.AudioEncoder.AAC);
            recorder.setAudioEncodingBitRate(128000);
            recorder.setAudioSamplingRate(44100);
            recorder.setOutputFile(recordFile.getAbsolutePath());
            recorder.prepare();
            recorder.start();
            recordStarted = System.currentTimeMillis();
        } catch (Exception e) {
            recorder = null;
            Map<String, Object> out = result(false, "record_failed",
                    "فشل بدء تسجيل الصوت: " + e.getMessage());
            deliver(callbackIn(a), out);
            return out;
        }
        Map<String, Object> out = result(true, "recording",
                "بيتسجل صوت في مجلد التطبيق — اوقف_تسجيل_صوت للإنهاء");
        out.put("مسار", "تسجيلات/" + name);
        out.put("path", "تسجيلات/" + name);
        return out;
    }

    public static Object stopRecordAudio(Object... a) {
        Object cb = callbackIn(a);
        if (recorder == null) {
            Map<String, Object> out = result(false, "not_recording",
                    "مفيش تسجيل صوت شغال");
            deliver(cb, out);
            return out;
        }
        long seconds = Math.max(0,
                (System.currentTimeMillis() - recordStarted) / 1000);
        try {
            recorder.stop();
        } catch (Exception ignored) {
            // تسجيل قصير جداً: الملف ممكن يكون فاسد، بنقول كده
            Map<String, Object> out = result(false, "too_short",
                    "التسجيل قصير جداً والملف مش صالح");
            recorder.release();
            recorder = null;
            deliver(cb, out);
            return out;
        }
        recorder.release();
        recorder = null;
        Map<String, Object> out = result(true, "stopped",
                "وقف تسجيل الصوت واتحفظ في مجلد التطبيق");
        String rel = "تسجيلات/" + recordFile.getName();
        out.put("مسار", rel);
        out.put("path", rel);
        out.put("مدة_ثواني", seconds);
        out.put("seconds", seconds);
        out.put("حجم", recordFile.length());
        out.put("size", recordFile.length());
        deliver(cb, out);
        return out;
    }

    public static Object audioRecordStatus(Object... a) {
        boolean recording = recorder != null;
        return map("بيسجل", recording, "recording", recording,
                "مدة_ثواني", recording ? Math.max(0,
                        (System.currentTimeMillis() - recordStarted)
                                / 1000) : 0L);
    }

    // ---------------- صوت الجهاز ----------------
    private static AudioManager audio() {
        return (AudioManager) ctx().getSystemService(Context.AUDIO_SERVICE);
    }

    private static int streamOf(Object v) {
        String s = str(v);
        switch (s) {
            case "رنين": case "ring": return AudioManager.STREAM_RING;
            case "تنبيه": case "alarm": return AudioManager.STREAM_ALARM;
            case "إشعارات": case "اشعارات": case "notification":
                return AudioManager.STREAM_NOTIFICATION;
            case "مكالمة": case "voice": return AudioManager.STREAM_VOICE_CALL;
            default: return AudioManager.STREAM_MUSIC;
        }
    }

    public static Object volumeLevel(Object... a) {
        int stream = streamOf(a.length > 0 ? a[0] : null);
        AudioManager am = audio();
        int cur = am.getStreamVolume(stream);
        int max = am.getStreamMaxVolume(stream);
        long pct = max == 0 ? 0 : Math.round(cur * 100.0 / max);
        return map("حالي", (long) cur, "current", (long) cur,
                "أقصى", (long) max, "max", (long) max,
                "نسبة", pct, "percent", pct,
                "صامت", cur == 0, "muted", cur == 0);
    }

    public static Object setVolume(Object... a) {
        double pct = SahlWave18Pure.num(a[0], "مستوى الصوت");
        if (pct < 0 || pct > 100) {
            throw new RuntimeException("مستوى الصوت نسبة من 0 لـ 100");
        }
        int stream = streamOf(a.length > 1 ? a[1] : null);
        AudioManager am = audio();
        int target = (int) Math.round(
                pct / 100.0 * am.getStreamMaxVolume(stream));
        try {
            am.setStreamVolume(stream, target, 0);
        } catch (SecurityException e) {
            return result(false, "dnd_blocked",
                    "وضع عدم الإزعاج بيمنع تغيير مستوى الصوت ده");
        }
        return volumeLevel(a.length > 1 ? a[1] : null);
    }

    public static Object muteVolume(Object... a) {
        boolean mute = truthy(a[0], true);
        int stream = streamOf(a.length > 1 ? a[1] : null);
        if (Build.VERSION.SDK_INT >= 23) {
            audio().adjustStreamVolume(stream,
                    mute ? AudioManager.ADJUST_MUTE
                            : AudioManager.ADJUST_UNMUTE, 0);
        } else {
            audio().setStreamMute(stream, mute);
        }
        return volumeLevel(a.length > 1 ? a[1] : null);
    }

    public static Object requestAudioFocus(Object... a) {
        Map<String, Object> o = opts(a.length > 0 ? a[0] : null);
        boolean transientFocus = truthy(
                opt(o, "مؤقت", "transient"), false);
        int gain = transientFocus
                ? AudioManager.AUDIOFOCUS_GAIN_TRANSIENT
                : AudioManager.AUDIOFOCUS_GAIN;
        int res;
        if (Build.VERSION.SDK_INT >= 26) {
            focusRequest = new AudioFocusRequest.Builder(gain)
                    .setAudioAttributes(new AudioAttributes.Builder()
                            .setUsage(AudioAttributes.USAGE_MEDIA)
                            .setContentType(
                                    AudioAttributes.CONTENT_TYPE_MUSIC)
                            .build())
                    .build();
            res = audio().requestAudioFocus(focusRequest);
        } else {
            res = audio().requestAudioFocus(null,
                    AudioManager.STREAM_MUSIC, gain);
        }
        boolean ok = res == AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
        return result(ok, ok ? "granted" : "denied",
                ok ? "اتاخد تركيز الصوت" : "تركيز الصوت اترفض");
    }

    public static Object abandonAudioFocus(Object... a) {
        if (Build.VERSION.SDK_INT >= 26 && focusRequest != null) {
            audio().abandonAudioFocusRequest(focusRequest);
            focusRequest = null;
        } else {
            audio().abandonAudioFocus(null);
        }
        return result(true, "released", "اتحرر تركيز الصوت");
    }

    // ---------------- خرائط/ترميز جغرافي ----------------
    public static Object openDirections(Object... a) {
        String url = str(SahlWave18Pure.directionsUrl(a));
        startIntent(new Intent(Intent.ACTION_VIEW, Uri.parse(url)),
                "الاتجاهات");
        Map<String, Object> out = result(true, "opened",
                "اتفتحت الاتجاهات في تطبيق خرائط/متصفح");
        out.put("رابط", url);
        out.put("url", url);
        return out;
    }

    private static Map<String, Object> addressMap(Address address) {
        Map<String, Object> out = map(
                "خط_عرض", address.getLatitude(),
                "خط_طول", address.getLongitude(),
                "lat", address.getLatitude(),
                "lng", address.getLongitude(),
                "عنوان", address.getMaxAddressLineIndex() >= 0
                        ? address.getAddressLine(0) : "",
                "مدينة", str(address.getLocality()),
                "محافظة", str(address.getAdminArea()),
                "دولة", str(address.getCountryName()),
                "رمز_دولة", str(address.getCountryCode()));
        out.put("address", out.get("عنوان"));
        out.put("city", out.get("مدينة"));
        out.put("country", out.get("دولة"));
        return out;
    }

    public static Object reverseGeocode(Object... a) {
        final double lat = SahlWave18Pure.num(a[0], "خط العرض");
        final double lng = SahlWave18Pure.num(a[1], "خط الطول");
        if (lat < -90 || lat > 90 || lng < -180 || lng > 180) {
            throw new RuntimeException("إحداثيات بره النطاق");
        }
        final Object cb = callbackIn(a);
        if (!Geocoder.isPresent()) {
            Map<String, Object> out = result(false, "no_geocoder",
                    "الجهاز مفيهوش خدمة ترميز جغرافي");
            deliver(cb, out);
            return out;
        }
        new Thread(() -> {
            try {
                List<Address> list = new Geocoder(ctx(),
                        Locale.getDefault()).getFromLocation(lat, lng, 1);
                if (list == null || list.isEmpty()) {
                    deliver(cb, result(false, "not_found",
                            "مفيش عنوان معروف للإحداثيات دي"));
                } else {
                    Map<String, Object> out = result(true, "found",
                            "اتلقى عنوان للإحداثيات");
                    out.putAll(addressMap(list.get(0)));
                    deliver(cb, out);
                }
            } catch (Exception e) {
                deliver(cb, result(false, "geocode_failed",
                        "فشل الترميز الجغرافي: " + e.getMessage()));
            }
        }).start();
        return result(true, "searching",
                "بيتدور على العنوان — النتيجة في دالة الرد");
    }

    public static Object searchPlace(Object... a) {
        final String query = needText(a[0], "اسم المكان", 200);
        final Object cb = callbackIn(a);
        if (!Geocoder.isPresent()) {
            Map<String, Object> out = result(false, "no_geocoder",
                    "الجهاز مفيهوش خدمة ترميز جغرافي");
            deliver(cb, out);
            return out;
        }
        new Thread(() -> {
            try {
                List<Address> list = new Geocoder(ctx(),
                        Locale.getDefault())
                        .getFromLocationName(query, 5);
                List<Object> places = new ArrayList<>();
                if (list != null) {
                    for (Address address : list) {
                        places.add(addressMap(address));
                    }
                }
                Map<String, Object> out = result(!places.isEmpty(),
                        places.isEmpty() ? "not_found" : "found",
                        places.isEmpty() ? "مفيش مكان بالاسم ده"
                                : "اتلقت أماكن مطابقة");
                out.put("أماكن", places);
                out.put("places", places);
                deliver(cb, out);
            } catch (Exception e) {
                deliver(cb, result(false, "geocode_failed",
                        "فشل البحث عن مكان: " + e.getMessage()));
            }
        }).start();
        return result(true, "searching",
                "بيتدور على المكان — النتيجة في دالة الرد");
    }

    // ---------------- إشعارات متقدمة ----------------
    public static final class ReplyReceiver extends BroadcastReceiver {
        @Override
        public void onReceive(Context context, Intent intent) {
            android.os.Bundle input = RemoteInput.getResultsFromIntent(
                    intent);
            String text = input == null ? ""
                    : str(input.getCharSequence("sahl_reply"));
            int id = intent.getIntExtra("sahl_wave18_id", 0);
            NotificationManager nm = (NotificationManager) context
                    .getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null) nm.cancel(id);
            if (replyCallback != null) {
                Map<String, Object> out = map(
                        "نص", text, "text", text,
                        "معرف", (long) id, "id", (long) id);
                deliver(replyCallback, out);
            }
        }
    }

    public static Object onNotificationReply(Object... a) {
        replyCallback = callbackIn(a);
        return true;
    }

    public static Object notifyWithReply(Object... a) {
        String title = needText(a[0], "عنوان الإشعار", 200);
        String body = needText(a[1], "نص الإشعار", 2000);
        Map<String, Object> o = opts(a.length > 2 ? a[2] : null);
        Object idObj = opt(o, "معرف", "id");
        int id = idObj instanceof Number
                ? ((Number) idObj).intValue() : 7801;
        String label = str(opt(o, "تسمية_رد", "reply_label"));
        if (label.isEmpty()) label = "رد";
        Intent replyIntent = new Intent(ctx(), ReplyReceiver.class);
        replyIntent.putExtra("sahl_wave18_id", id);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 31) {
            flags |= PendingIntent.FLAG_MUTABLE;
        } else if (Build.VERSION.SDK_INT >= 23) {
            flags |= PendingIntent.FLAG_IMMUTABLE;
        }
        PendingIntent replyPending = PendingIntent.getBroadcast(
                ctx(), 7900 + id, replyIntent, flags);
        RemoteInput remoteInput = new RemoteInput.Builder("sahl_reply")
                .setLabel(label).build();
        Notification.Action action = new Notification.Action.Builder(
                android.R.drawable.ic_menu_send, label, replyPending)
                .addRemoteInput(remoteInput).build();
        Notification notification = notifyBuilder()
                .setContentTitle(title).setContentText(body)
                .setContentIntent(openAppIntent(7950 + id,
                        "sahl.wave18.NOTIFY", id))
                .addAction(action).build();
        notifications().notify(id, notification);
        Map<String, Object> out = result(true, "notified",
                "اتعرض إشعار بزر رد — الرد بييجي لعند_رد_اشعار");
        out.put("معرف", (long) id);
        out.put("id", (long) id);
        return out;
    }

    public static Object groupedNotify(Object... a) {
        String title = needText(a[0], "عنوان الإشعار", 200);
        String body = needText(a[1], "نص الإشعار", 2000);
        Map<String, Object> o = opts(a.length > 2 ? a[2] : null);
        String group = str(opt(o, "مجموعة", "group"));
        if (group.isEmpty()) group = "sahl_group";
        Object idObj = opt(o, "معرف", "id");
        int id = idObj instanceof Number
                ? ((Number) idObj).intValue()
                : 7800 + Math.abs((title + body).hashCode() % 1000);
        Notification child = notifyBuilder()
                .setContentTitle(title).setContentText(body)
                .setGroup(group)
                .setContentIntent(openAppIntent(7960 + id,
                        "sahl.wave18.NOTIFY", id))
                .build();
        notifications().notify(id, child);
        Notification summary = notifyBuilder()
                .setContentTitle(str(opt(o, "عنوان_المجموعة",
                        "group_title")).isEmpty() ? title
                        : str(opt(o, "عنوان_المجموعة", "group_title")))
                .setContentText(body).setGroup(group)
                .setGroupSummary(true).build();
        int summaryId = 7700 + Math.abs(group.hashCode() % 100);
        notifications().notify(summaryId, summary);
        Map<String, Object> out = result(true, "notified",
                "اتعرض إشعار جوه مجموعة");
        out.put("معرف", (long) id);
        out.put("id", (long) id);
        out.put("مجموعة", group);
        out.put("group", group);
        return out;
    }

    public static Object cancelNotificationGroup(Object... a) {
        String group = needText(a[0], "اسم المجموعة", 100);
        NotificationManager nm = notifications();
        int removed = 0;
        if (Build.VERSION.SDK_INT >= 23) {
            for (android.service.notification.StatusBarNotification sbn
                    : nm.getActiveNotifications()) {
                if (group.equals(sbn.getNotification().getGroup())) {
                    nm.cancel(sbn.getId());
                    removed++;
                }
            }
        }
        Map<String, Object> out = result(true, "canceled",
                "اتلغت إشعارات المجموعة الظاهرة");
        out.put("عدد", (long) removed);
        out.put("count", (long) removed);
        return out;
    }

    public static Object updateNotifyProgress(Object... a) {
        int id = (int) SahlWave18Pure.num(a[0], "معرف الإشعار");
        double pct = SahlWave18Pure.num(a[1], "تقدم الإشعار");
        if (pct < -1 || pct > 100) {
            throw new RuntimeException(
                    "تقدم الإشعار من 0 لـ 100 (أو -1 لغير محدد)");
        }
        String title = a.length > 2 ? str(a[2]) : "جارٍ التنفيذ";
        Notification.Builder b = notifyBuilder()
                .setContentTitle(title.isEmpty() ? "جارٍ التنفيذ" : title)
                .setOngoing(pct >= 0 && pct < 100)
                .setAutoCancel(pct >= 100);
        if (pct < 0) b.setProgress(0, 0, true);
        else b.setProgress(100, (int) pct, false)
                .setContentText(((int) pct) + "%");
        notifications().notify(id, b.build());
        return result(true, "updated", "اتحدث تقدم الإشعار");
    }

    public static Object activeNotifications(Object... a) {
        List<Object> out = new ArrayList<>();
        if (Build.VERSION.SDK_INT >= 23) {
            for (android.service.notification.StatusBarNotification sbn
                    : notifications().getActiveNotifications()) {
                Notification n = sbn.getNotification();
                android.os.Bundle extras = n.extras;
                out.add(map("معرف", (long) sbn.getId(),
                        "id", (long) sbn.getId(),
                        "عنوان", str(extras.getCharSequence(
                                Notification.EXTRA_TITLE)),
                        "نص", str(extras.getCharSequence(
                                Notification.EXTRA_TEXT)),
                        "مجموعة", str(n.getGroup()),
                        "group", str(n.getGroup())));
            }
        }
        return out;
    }

    // ---------------- منبه/خلفية ----------------
    public static final class AlarmReceiver extends BroadcastReceiver {
        @Override
        public void onReceive(Context context, Intent intent) {
            if (Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction())) {
                rescheduleAlarms(context);
                return;
            }
            int id = intent.getIntExtra("sahl_wave18_id", 0);
            String title = intent.getStringExtra("sahl_title");
            String body = intent.getStringExtra("sahl_body");
            SharedPreferences prefs = context.getSharedPreferences(
                    PREFS, Context.MODE_PRIVATE);
            prefs.edit().remove("alarm_" + id).apply();
            NotificationManager nm = (NotificationManager) context
                    .getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            if (Build.VERSION.SDK_INT >= 26
                    && nm.getNotificationChannel(CHANNEL) == null) {
                nm.createNotificationChannel(new NotificationChannel(
                        CHANNEL, "إشعارات سهل",
                        NotificationManager.IMPORTANCE_DEFAULT));
            }
            Notification.Builder b = Build.VERSION.SDK_INT >= 26
                    ? new Notification.Builder(context, CHANNEL)
                    : new Notification.Builder(context);
            Intent open = context.getPackageManager()
                    .getLaunchIntentForPackage(context.getPackageName());
            if (open != null) {
                int flags = PendingIntent.FLAG_UPDATE_CURRENT;
                if (Build.VERSION.SDK_INT >= 23) {
                    flags |= PendingIntent.FLAG_IMMUTABLE;
                }
                b.setContentIntent(PendingIntent.getActivity(
                        context, 7970 + id, open, flags));
            }
            nm.notify(id, b.setSmallIcon(
                            android.R.drawable.ic_dialog_info)
                    .setContentTitle(title == null ? "تنبيه" : title)
                    .setContentText(body == null ? "" : body)
                    .setAutoCancel(true).build());
        }
    }

    private static PendingIntent alarmPending(Context context, int id,
                                              String title, String body) {
        Intent intent = new Intent(context, AlarmReceiver.class);
        intent.putExtra("sahl_wave18_id", id);
        intent.putExtra("sahl_title", title);
        intent.putExtra("sahl_body", body);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getBroadcast(context, 7980 + id, intent,
                flags);
    }

    private static boolean scheduleAlarm(Context context, int id,
                                         long when, String title,
                                         String body, boolean exact) {
        AlarmManager am = (AlarmManager) context.getSystemService(
                Context.ALARM_SERVICE);
        PendingIntent pending = alarmPending(context, id, title, body);
        boolean canExact = Build.VERSION.SDK_INT < 31
                || am.canScheduleExactAlarms();
        if (exact && canExact) {
            if (Build.VERSION.SDK_INT >= 23) {
                am.setExactAndAllowWhileIdle(
                        AlarmManager.RTC_WAKEUP, when, pending);
            } else {
                am.setExact(AlarmManager.RTC_WAKEUP, when, pending);
            }
            return true;
        }
        if (Build.VERSION.SDK_INT >= 23) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, when, pending);
        } else {
            am.set(AlarmManager.RTC_WAKEUP, when, pending);
        }
        return false;
    }

    private static void rescheduleAlarms(Context context) {
        SharedPreferences prefs = context.getSharedPreferences(
                PREFS, Context.MODE_PRIVATE);
        long now = System.currentTimeMillis();
        for (Map.Entry<String, ?> e : prefs.getAll().entrySet()) {
            if (!e.getKey().startsWith("alarm_")) continue;
            try {
                org.json.JSONObject o = new org.json.JSONObject(
                        String.valueOf(e.getValue()));
                long when = o.optLong("when");
                int id = Integer.parseInt(e.getKey().substring(6));
                if (when > now) {
                    scheduleAlarm(context, id, when,
                            o.optString("title"), o.optString("body"),
                            o.optBoolean("exact", true));
                } else {
                    prefs.edit().remove(e.getKey()).apply();
                }
            } catch (Exception ignored) {}
        }
    }

    public static Object alarmNotify(Object... a) {
        long when = (long) SahlWave18Pure.num(a[0], "وقت المنبه بالملي");
        if (when <= 0) {
            throw new RuntimeException(
                    "وقت المنبه بالملي لازم رقم موجب (epoch)");
        }
        String title = needText(a[1], "عنوان المنبه", 200);
        String body = str(a[2]);
        Map<String, Object> o = opts(a.length > 3 ? a[3] : null);
        Object idObj = opt(o, "معرف", "id");
        int id = idObj instanceof Number
                ? ((Number) idObj).intValue() : 7820;
        boolean exactWanted = truthy(opt(o, "دقيق", "exact"), true);
        boolean exactUsed = scheduleAlarm(ctx(), id, when, title, body,
                exactWanted);
        try {
            org.json.JSONObject saved = new org.json.JSONObject();
            saved.put("when", when);
            saved.put("title", title);
            saved.put("body", body);
            saved.put("exact", exactWanted);
            ctx().getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                    .edit().putString("alarm_" + id, saved.toString())
                    .apply();
        } catch (Exception ignored) {}
        Map<String, Object> out = result(true, "scheduled",
                exactUsed ? "اتجدول منبه إشعار دقيق وبيصحى بعد إعادة "
                        + "التشغيل"
                        : "اتجدول منبه إشعار غير دقيق (موافقة المنبه "
                        + "الدقيق مش ممنوحة أو مش مطلوبة) — ممكن يتأخر");
        out.put("معرف", (long) id);
        out.put("id", (long) id);
        out.put("دقيق", exactUsed);
        out.put("exact", exactUsed);
        out.put("وقت", when);
        out.put("when", when);
        return out;
    }

    public static Object cancelAlarmNotify(Object... a) {
        int id = (int) SahlWave18Pure.num(a[0], "معرف المنبه");
        AlarmManager am = (AlarmManager) ctx().getSystemService(
                Context.ALARM_SERVICE);
        am.cancel(alarmPending(ctx(), id, "", ""));
        ctx().getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
                .remove("alarm_" + id).apply();
        return result(true, "canceled", "اتلغى منبه الإشعار");
    }

    public static Object systemDownload(Object... a) {
        String url = needText(a[0], "رابط التنزيل", 2000);
        if (!url.startsWith("https://")) {
            throw new RuntimeException("تنزيل ملف النظام https بس");
        }
        Map<String, Object> o = opts(a.length > 1 ? a[1] : null);
        String name = str(opt(o, "اسم", "name"));
        if (name.isEmpty()) {
            name = Uri.parse(url).getLastPathSegment();
            if (name == null || name.isEmpty()) name = "sahl-download";
        }
        name = name.replaceAll("[/\\\\]", "_");
        DownloadManager dm = (DownloadManager) ctx().getSystemService(
                Context.DOWNLOAD_SERVICE);
        DownloadManager.Request request = new DownloadManager.Request(
                Uri.parse(url));
        request.setTitle(str(opt(o, "عنوان", "title")).isEmpty()
                ? name : str(opt(o, "عنوان", "title")));
        String desc = str(opt(o, "وصف", "description"));
        if (!desc.isEmpty()) request.setDescription(desc);
        request.setNotificationVisibility(
                DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
        request.setDestinationInExternalPublicDir(
                Environment.DIRECTORY_DOWNLOADS, "Sahl/" + name);
        long id = dm.enqueue(request);
        Map<String, Object> out = result(true, "enqueued",
                "بدأ تنزيل النظام في Download/Sahl — تابع بحالة_تنزيل");
        out.put("معرف", id);
        out.put("id", id);
        out.put("اسم", name);
        out.put("name", name);
        return out;
    }

    public static Object downloadStatus(Object... a) {
        long id = (long) SahlWave18Pure.num(a[0], "معرف التنزيل");
        DownloadManager dm = (DownloadManager) ctx().getSystemService(
                Context.DOWNLOAD_SERVICE);
        Cursor cursor = dm.query(new DownloadManager.Query()
                .setFilterById(id));
        if (cursor == null || !cursor.moveToFirst()) {
            if (cursor != null) cursor.close();
            return result(false, "not_found", "مفيش تنزيل بالمعرف ده");
        }
        int status = cursor.getInt(cursor.getColumnIndexOrThrow(
                DownloadManager.COLUMN_STATUS));
        long done = cursor.getLong(cursor.getColumnIndexOrThrow(
                DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR));
        long total = cursor.getLong(cursor.getColumnIndexOrThrow(
                DownloadManager.COLUMN_TOTAL_SIZE_BYTES));
        String local = cursor.getString(cursor.getColumnIndexOrThrow(
                DownloadManager.COLUMN_LOCAL_URI));
        int reason = cursor.getInt(cursor.getColumnIndexOrThrow(
                DownloadManager.COLUMN_REASON));
        cursor.close();
        String label;
        switch (status) {
            case DownloadManager.STATUS_PENDING: label = "منتظر"; break;
            case DownloadManager.STATUS_RUNNING: label = "بينزل"; break;
            case DownloadManager.STATUS_PAUSED: label = "موقوف"; break;
            case DownloadManager.STATUS_SUCCESSFUL: label = "خلص"; break;
            case DownloadManager.STATUS_FAILED: label = "فشل"; break;
            default: label = "غير معروف";
        }
        Map<String, Object> out = result(
                status != DownloadManager.STATUS_FAILED, label,
                "حالة تنزيل النظام");
        out.put("حالة", label);
        out.put("status", label);
        out.put("نزل", done);
        out.put("downloaded", done);
        out.put("كلي", total);
        out.put("total", total);
        out.put("نسبة", total > 0 ? Math.round(done * 100.0 / total) : -1L);
        out.put("percent", total > 0
                ? Math.round(done * 100.0 / total) : -1L);
        out.put("رابط_محلي", str(local));
        out.put("local_uri", str(local));
        out.put("كود_سبب", (long) reason);
        return out;
    }

    public static Object cancelDownload(Object... a) {
        long id = (long) SahlWave18Pure.num(a[0], "معرف التنزيل");
        DownloadManager dm = (DownloadManager) ctx().getSystemService(
                Context.DOWNLOAD_SERVICE);
        int removed = dm.remove(id);
        return result(removed > 0,
                removed > 0 ? "canceled" : "not_found",
                removed > 0 ? "اتلغى التنزيل" : "مفيش تنزيل بالمعرف ده");
    }

    public static Object acquireWakeLock(Object... a) {
        Map<String, Object> o = opts(a.length > 0 ? a[0] : null);
        Object timeout = opt(o, "مهلة_ثواني", "timeout_seconds");
        long seconds = timeout instanceof Number
                ? ((Number) timeout).longValue() : 60;
        seconds = Math.max(1, Math.min(600, seconds));
        PowerManager pm = (PowerManager) ctx().getSystemService(
                Context.POWER_SERVICE);
        if (wakeLock == null) {
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,
                    ctx().getPackageName() + ":sahl");
            wakeLock.setReferenceCounted(false);
        }
        wakeLock.acquire(seconds * 1000);
        Map<String, Object> out = result(true, "acquired",
                "قفل الاستيقاظ شغال بمهلة قصوى — حرره أول ما تخلص "
                        + "عشان البطارية");
        out.put("مهلة_ثواني", seconds);
        out.put("timeout_seconds", seconds);
        return out;
    }

    public static Object releaseWakeLock(Object... a) {
        boolean was = wakeLock != null && wakeLock.isHeld();
        if (was) wakeLock.release();
        return result(true, "released",
                was ? "اتحرر قفل الاستيقاظ" : "مفيش قفل استيقاظ شغال");
    }

    public static Object backgroundStatus(Object... a) {
        PowerManager pm = (PowerManager) ctx().getSystemService(
                Context.POWER_SERVICE);
        AlarmManager am = (AlarmManager) ctx().getSystemService(
                Context.ALARM_SERVICE);
        boolean ignoring = Build.VERSION.SDK_INT < 23
                || pm.isIgnoringBatteryOptimizations(
                        ctx().getPackageName());
        boolean exact = Build.VERSION.SDK_INT < 31
                || am.canScheduleExactAlarms();
        boolean notify = Build.VERSION.SDK_INT < 33
                || ctx().checkSelfPermission(
                        Manifest.permission.POST_NOTIFICATIONS)
                == PackageManager.PERMISSION_GRANTED;
        return map("مستثنى_بطارية", ignoring,
                "ignoring_battery_optimizations", ignoring,
                "منبه_دقيق_مسموح", exact, "exact_alarm_allowed", exact,
                "إشعارات_مسموحة", notify, "notifications_allowed", notify,
                "قفل_استيقاظ", wakeLock != null && wakeLock.isHeld(),
                "wake_lock_held", wakeLock != null && wakeLock.isHeld(),
                "وضع_توفير_طاقة", pm.isPowerSaveMode(),
                "power_save_mode", pm.isPowerSaveMode());
    }

    // ---------------- ويدجت ----------------
    private static List<ComponentName> widgetProviders() {
        List<ComponentName> out = new ArrayList<>();
        String pkg = ctx().getPackageName();
        for (String suffix : new String[]{"", "2", "3", "4"}) {
            ComponentName cn = new ComponentName(pkg,
                    pkg + ".SahlWidgetProvider" + suffix);
            try {
                ctx().getPackageManager().getReceiverInfo(cn, 0);
                out.add(cn);
            } catch (Exception ignored) {}
        }
        return out;
    }

    public static Object pinWidget(Object... a) {
        List<ComponentName> providers = widgetProviders();
        if (providers.isEmpty()) {
            return result(false, "no_widget",
                    "المشروع مفيهوش ويدجت معلن في sahl.json — عرف "
                            + "«ويدجت» الأول");
        }
        if (Build.VERSION.SDK_INT < 26) {
            return result(false, "needs_api26",
                    "طلب تثبيت ويدجت من التطبيق محتاج أندرويد 8+ — "
                            + "المستخدم يضيفه يدوياً من اللانشر");
        }
        AppWidgetManager awm = AppWidgetManager.getInstance(ctx());
        if (!awm.isRequestPinAppWidgetSupported()) {
            return result(false, "launcher_unsupported",
                    "اللانشر الحالي مش بيدعم طلب تثبيت ويدجت — "
                            + "المستخدم يضيفه يدوياً");
        }
        Object index = a.length > 0 ? a[0] : null;
        int i = index instanceof Number
                ? Math.max(0, Math.min(providers.size() - 1,
                        ((Number) index).intValue())) : 0;
        boolean ok = awm.requestPinAppWidget(providers.get(i), null, null);
        return result(ok, ok ? "requested" : "request_failed",
                ok ? "اتطلب تثبيت الويدجت — القرار النهائي للمستخدم "
                        + "واللانشر"
                        : "طلب تثبيت الويدجت فشل");
    }

    public static Object pinnedWidgets(Object... a) {
        AppWidgetManager awm = AppWidgetManager.getInstance(ctx());
        List<Object> out = new ArrayList<>();
        for (ComponentName cn : widgetProviders()) {
            for (int id : awm.getAppWidgetIds(cn)) {
                out.add(map("معرف", (long) id, "id", (long) id,
                        "مكون", cn.getClassName(),
                        "component", cn.getClassName()));
            }
        }
        return out;
    }

    // ---------------- نيات/تطبيقات ----------------
    public static Object appInstalled(Object... a) {
        String pkg = needText(a[0], "اسم الحزمة", 200);
        if (!pkg.matches("[a-z][a-z0-9_]*(\\.[a-z][a-z0-9_]*)+")) {
            throw new RuntimeException("اسم حزمة مش سليم «" + pkg + "»");
        }
        try {
            PackageInfo info = ctx().getPackageManager()
                    .getPackageInfo(pkg, 0);
            long code = Build.VERSION.SDK_INT >= 28
                    ? info.getLongVersionCode() : info.versionCode;
            return map("مثبت", true, "installed", true,
                    "حزمة", pkg, "package", pkg,
                    "إصدار", str(info.versionName),
                    "version", str(info.versionName),
                    "كود_إصدار", code, "version_code", code,
                    "ملحوظة", "على أندرويد 11+ رؤية التطبيقات مقيدة — "
                            + "النتيجة دي للحزم الظاهرة لتطبيقك بس");
        } catch (PackageManager.NameNotFoundException e) {
            return map("مثبت", false, "installed", false,
                    "حزمة", pkg, "package", pkg,
                    "ملحوظة", "مش مثبت أو مش ظاهر لتطبيقك (قيود رؤية "
                            + "الحزم أندرويد 11+)");
        }
    }

    public static Object openApp(Object... a) {
        String pkg = needText(a[0], "اسم الحزمة", 200);
        Intent intent = ctx().getPackageManager()
                .getLaunchIntentForPackage(pkg);
        if (intent == null) {
            return result(false, "not_found",
                    "التطبيق مش مثبت أو مفيهوش شاشة فتح ظاهرة");
        }
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        startIntent(intent, "التطبيق");
        return result(true, "opened", "اتفتح التطبيق");
    }

    public static Object openIntent(Object... a) {
        Map<String, Object> spec;
        if (a[0] instanceof Map && opts(a[0]).containsKey("kind")) {
            spec = opts(a[0]);
        } else {
            spec = opts(SahlWave18Pure.intentSpec(a));
        }
        String kind = str(spec.get("kind"));
        if (kind.equals("settings")) {
            Intent intent = new Intent(str(spec.get("action")));
            if (str(spec.get("action")).equals(
                    Settings.ACTION_APP_NOTIFICATION_SETTINGS)) {
                intent.putExtra(Settings.EXTRA_APP_PACKAGE,
                        ctx().getPackageName());
            }
            startIntent(intent, "الإعدادات");
        } else if (kind.equals("open_app")) {
            return openApp(str(spec.get("package")));
        } else if (kind.equals("store_page")) {
            String pkg = str(spec.get("package"));
            try {
                startIntent(new Intent(Intent.ACTION_VIEW,
                        Uri.parse("market://details?id=" + pkg)),
                        "المتجر");
            } catch (RuntimeException e) {
                startIntent(new Intent(Intent.ACTION_VIEW,
                        Uri.parse(str(spec.get("رابط")))), "المتجر");
            }
        } else if (kind.equals("url")) {
            startIntent(new Intent(Intent.ACTION_VIEW,
                    Uri.parse(str(spec.get("url")))), "الرابط");
        } else {
            throw new RuntimeException("مواصفة نية مش معروفة — اعملها "
                    + "بمواصفة_نية الأول");
        }
        return result(true, "opened", "اتنفذت نية النظام");
    }

    public static Object openSystemSettings(Object... a) {
        String screen = needText(a[0], "شاشة الإعدادات", 60);
        return openIntent(SahlWave18Pure.intentSpec("إعدادات",
                map("شاشة", screen)));
    }

    // ---------------- صلاحيات ----------------
    public static Object permissionStatus(Object... a) {
        List<Map<String, Object>> entries =
                SahlWave18Pure.normalizePermissions(a[0]);
        Map<String, Object> out = new LinkedHashMap<>();
        for (Map<String, Object> entry : entries) {
            String android = str(entry.get("android"));
            boolean granted = Build.VERSION.SDK_INT < 23
                    || ctx().checkSelfPermission(android)
                    == PackageManager.PERMISSION_GRANTED;
            Map<String, Object> item = new LinkedHashMap<>(entry);
            item.put("ممنوحة", granted);
            item.put("granted", granted);
            out.put(str(entry.get("اسم")), item);
        }
        return out;
    }

    public static Object requestPermissions(Object... a) {
        List<Map<String, Object>> entries =
                SahlWave18Pure.normalizePermissions(a[0]);
        Object cb = callbackIn(a);
        List<String> missing = new ArrayList<>();
        for (Map<String, Object> entry : entries) {
            String android = str(entry.get("android"));
            if (Build.VERSION.SDK_INT >= 23
                    && ctx().checkSelfPermission(android)
                    != PackageManager.PERMISSION_GRANTED
                    && truthy(entry.get("runtime"), false)) {
                missing.add(android);
            }
        }
        if (missing.isEmpty()) {
            Map<String, Object> out = result(true, "already_granted",
                    "كل الصلاحيات المطلوبة ممنوحة أصلاً");
            out.put("حالة", permissionStatus(a[0]));
            out.put("status", permissionStatus(a[0]));
            deliver(cb, out);
            return out;
        }
        permCallback = cb;
        permEntries = entries;
        act().requestPermissions(
                missing.toArray(new String[0]), REQ_PERMS);
        return result(true, "requested",
                "اتطلبت الصلاحيات من النظام — النتيجة في دالة الرد");
    }

    public static void handlePermissionResult(int requestCode,
                                              String[] permissions,
                                              int[] grantResults) {
        if (requestCode != REQ_PERMS || permEntries == null) return;
        List<Object> names = new ArrayList<>();
        for (Map<String, Object> entry : permEntries) {
            names.add(entry.get("اسم"));
        }
        Map<String, Object> status = opts(permissionStatus(names));
        boolean all = true;
        for (Object item : status.values()) {
            if (!truthy(opts(item).get("granted"), false)) all = false;
        }
        Map<String, Object> out = result(all,
                all ? "granted" : "denied",
                all ? "اتمنحت كل الصلاحيات"
                        : "فيه صلاحيات اترفضت — التطبيق يكمل من غيرها "
                        + "أو يشرح للمستخدم");
        out.put("حالة", status);
        out.put("status", status);
        deliver(permCallback, out);
        permCallback = null;
        permEntries = null;
    }

    public static Object permissionRationale(Object... a) {
        Map<String, Object> entry =
                SahlWave18Pure.permissionEntry(str(a[0]));
        boolean needed = Build.VERSION.SDK_INT >= 23
                && act().shouldShowRequestPermissionRationale(
                        str(entry.get("android")));
        return map("يحتاج_شرح", needed, "needs_rationale", needed,
                "اسم", entry.get("اسم"), "name", entry.get("name"),
                "ملحوظة", needed ? "المستخدم رفض قبل كده — اشرح ليه "
                        + "الصلاحية لازمة قبل ما تطلب تاني"
                        : "مش محتاج شرح قبل الطلب");
    }

    // ---------------- أمان جهاز ----------------
    public static Object blockScreenshot(Object... a) {
        boolean block = truthy(a[0], true);
        MAIN.post(() -> {
            if (block) {
                act().getWindow().addFlags(
                        WindowManager.LayoutParams.FLAG_SECURE);
            } else {
                act().getWindow().clearFlags(
                        WindowManager.LayoutParams.FLAG_SECURE);
            }
        });
        return result(true, block ? "blocked" : "allowed",
                block ? "لقطة الشاشة والتسجيل ممنوعين على النافذة دي "
                        + "(FLAG_SECURE)"
                        : "لقطة الشاشة مسموحة تاني");
    }

    public static Object appSignature(Object... a) {
        try {
            PackageInfo info;
            Signature[] signatures;
            if (Build.VERSION.SDK_INT >= 28) {
                info = ctx().getPackageManager().getPackageInfo(
                        ctx().getPackageName(),
                        PackageManager.GET_SIGNING_CERTIFICATES);
                signatures = info.signingInfo == null ? null
                        : info.signingInfo.getApkContentsSigners();
            } else {
                info = ctx().getPackageManager().getPackageInfo(
                        ctx().getPackageName(),
                        PackageManager.GET_SIGNATURES);
                signatures = info.signatures;
            }
            if (signatures == null || signatures.length == 0) {
                return result(false, "no_signature",
                        "مفيش شهادة توقيع مقروءة");
            }
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(signatures[0].toByteArray());
            StringBuilder hex = new StringBuilder();
            for (byte b : hash) hex.append(String.format("%02x", b));
            Map<String, Object> out = result(true, "ok",
                    "بصمة SHA-256 لشهادة توقيع التطبيق");
            out.put("بصمة", hex.toString());
            out.put("fingerprint", hex.toString());
            out.put("عدد_شهادات", (long) signatures.length);
            return out;
        } catch (Exception e) {
            return result(false, "signature_failed",
                    "فشل قراءة التوقيع: " + e.getMessage());
        }
    }

    public static Object installerSource(Object... a) {
        String installer = null;
        try {
            if (Build.VERSION.SDK_INT >= 30) {
                installer = ctx().getPackageManager()
                        .getInstallSourceInfo(ctx().getPackageName())
                        .getInstallingPackageName();
            } else {
                installer = ctx().getPackageManager()
                        .getInstallerPackageName(ctx().getPackageName());
            }
        } catch (Exception ignored) {}
        return map("مصدر", str(installer), "installer", str(installer),
                "من_متجر_بلاي", "com.android.vending".equals(installer),
                "from_play_store",
                "com.android.vending".equals(installer));
    }

    public static Object screenLockStatus(Object... a) {
        KeyguardManager km = (KeyguardManager) ctx().getSystemService(
                Context.KEYGUARD_SERVICE);
        boolean secure = km != null && (Build.VERSION.SDK_INT >= 23
                ? km.isDeviceSecure() : km.isKeyguardSecure());
        boolean locked = km != null && km.isKeyguardLocked();
        return map("قفل_آمن", secure, "device_secure", secure,
                "مقفولة_دلوقتي", locked, "locked_now", locked);
    }

    public static Object deviceSecurityStatus(Object... a) {
        boolean debuggable = (ctx().getApplicationInfo().flags
                & ApplicationInfo.FLAG_DEBUGGABLE) != 0;
        String fp = str(Build.FINGERPRINT).toLowerCase(Locale.US);
        String model = str(Build.MODEL).toLowerCase(Locale.US);
        boolean emulatorGuess = fp.contains("generic")
                || fp.contains("emulator") || model.contains("emulator")
                || model.contains("sdk_gphone")
                || str(Build.HARDWARE).toLowerCase(Locale.US)
                        .contains("ranchu")
                || str(Build.HARDWARE).toLowerCase(Locale.US)
                        .contains("goldfish");
        Map<String, Object> lock = opts(screenLockStatus());
        Map<String, Object> installer = opts(installerSource());
        return map("قابل_للتصحيح", debuggable, "debuggable", debuggable,
                "محاكي_تخمين", emulatorGuess,
                "emulator_guess", emulatorGuess,
                "قفل_آمن", lock.get("قفل_آمن"),
                "device_secure", lock.get("device_secure"),
                "مصدر_تثبيت", installer.get("مصدر"),
                "installer", installer.get("installer"),
                "إصدار_أندرويد", (long) Build.VERSION.SDK_INT,
                "android_sdk", (long) Build.VERSION.SDK_INT,
                "ملحوظة", "كشف المحاكي تخمين من بصمة الجهاز مش حقيقة "
                        + "مؤكدة، ومفيش كشف روت موثوق من غير Play "
                        + "Integrity");
    }

    // ---------------- مراقبة ----------------
    public static Object onNetworkChange(Object... a) {
        final Object cb = callbackIn(a);
        stopNetworkWatch();
        ConnectivityManager cm = (ConnectivityManager) ctx()
                .getSystemService(Context.CONNECTIVITY_SERVICE);
        netCallback = new ConnectivityManager.NetworkCallback() {
            @Override
            public void onAvailable(Network network) {
                deliver(cb, networkState(cm, true));
            }

            @Override
            public void onLost(Network network) {
                deliver(cb, networkState(cm, false));
            }
        };
        try {
            if (Build.VERSION.SDK_INT >= 24) {
                cm.registerDefaultNetworkCallback(netCallback);
            } else {
                cm.registerNetworkCallback(
                        new NetworkRequest.Builder().build(), netCallback);
            }
        } catch (Exception e) {
            return result(false, "watch_failed",
                    "فشل مراقبة الشبكة: " + e.getMessage());
        }
        return result(true, "watching",
                "مراقبة الشبكة شغالة — التغيرات في دالة الرد");
    }

    private static Map<String, Object> networkState(
            ConnectivityManager cm, boolean available) {
        String kind = "غير معروف";
        boolean metered = cm.isActiveNetworkMetered();
        if (Build.VERSION.SDK_INT >= 23) {
            Network network = cm.getActiveNetwork();
            NetworkCapabilities caps = network == null ? null
                    : cm.getNetworkCapabilities(network);
            if (caps != null) {
                if (caps.hasTransport(
                        NetworkCapabilities.TRANSPORT_WIFI)) {
                    kind = "واي_فاي";
                } else if (caps.hasTransport(
                        NetworkCapabilities.TRANSPORT_CELLULAR)) {
                    kind = "بيانات_هاتف";
                } else if (caps.hasTransport(
                        NetworkCapabilities.TRANSPORT_ETHERNET)) {
                    kind = "إيثرنت";
                } else if (caps.hasTransport(
                        NetworkCapabilities.TRANSPORT_VPN)) {
                    kind = "في_بي_ان";
                }
            }
        }
        return map("متصل", available, "connected", available,
                "نوع", kind, "kind", kind,
                "مقيد_بيانات", metered, "metered", metered);
    }

    public static Object stopNetworkWatch(Object... a) {
        if (netCallback != null) {
            try {
                ConnectivityManager cm = (ConnectivityManager) ctx()
                        .getSystemService(Context.CONNECTIVITY_SERVICE);
                cm.unregisterNetworkCallback(netCallback);
            } catch (Exception ignored) {}
            netCallback = null;
        }
        return true;
    }

    public static Object onBatteryChange(Object... a) {
        final Object cb = callbackIn(a);
        stopBatteryWatch();
        batteryReceiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                deliver(cb, batteryState(intent));
            }
        };
        Intent sticky = ctx().registerReceiver(batteryReceiver,
                new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if (sticky != null) deliver(cb, batteryState(sticky));
        return result(true, "watching",
                "مراقبة البطارية شغالة — الحالة في دالة الرد");
    }

    private static Map<String, Object> batteryState(Intent intent) {
        int level = intent.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
        int scale = intent.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
        int status = intent.getIntExtra(BatteryManager.EXTRA_STATUS, -1);
        boolean charging = status == BatteryManager.BATTERY_STATUS_CHARGING
                || status == BatteryManager.BATTERY_STATUS_FULL;
        long pct = scale > 0 && level >= 0
                ? Math.round(level * 100.0 / scale) : -1;
        return map("نسبة", pct, "percent", pct,
                "بيشحن", charging, "charging", charging,
                "ممتلئة", status == BatteryManager.BATTERY_STATUS_FULL,
                "full", status == BatteryManager.BATTERY_STATUS_FULL);
    }

    public static Object stopBatteryWatch(Object... a) {
        if (batteryReceiver != null) {
            try { ctx().unregisterReceiver(batteryReceiver); }
            catch (Exception ignored) {}
            batteryReceiver = null;
        }
        return true;
    }

    // ---------------- معلومات جهاز ----------------
    public static Object cameraInfo(Object... a) {
        List<Object> out = new ArrayList<>();
        CameraManager cm = (CameraManager) ctx().getSystemService(
                Context.CAMERA_SERVICE);
        try {
            for (String id : cm.getCameraIdList()) {
                CameraCharacteristics chars =
                        cm.getCameraCharacteristics(id);
                Integer facing = chars.get(
                        CameraCharacteristics.LENS_FACING);
                Boolean flash = chars.get(
                        CameraCharacteristics.FLASH_INFO_AVAILABLE);
                String facingLabel = facing == null ? "غير معروف"
                        : facing == CameraCharacteristics.LENS_FACING_FRONT
                        ? "أمامية"
                        : facing == CameraCharacteristics.LENS_FACING_BACK
                        ? "خلفية" : "خارجية";
                Map<String, Object> item = map(
                        "معرف", id, "id", id,
                        "اتجاه", facingLabel, "facing", facingLabel,
                        "فلاش", flash != null && flash,
                        "flash", flash != null && flash);
                android.hardware.camera2.params.StreamConfigurationMap
                        sizes = chars.get(CameraCharacteristics
                                .SCALER_STREAM_CONFIGURATION_MAP);
                if (sizes != null) {
                    android.util.Size[] jpeg = sizes.getOutputSizes(
                            android.graphics.ImageFormat.JPEG);
                    long maxPixels = 0;
                    String maxSize = "";
                    if (jpeg != null) {
                        for (android.util.Size s : jpeg) {
                            long px = (long) s.getWidth() * s.getHeight();
                            if (px > maxPixels) {
                                maxPixels = px;
                                maxSize = s.getWidth() + "x"
                                        + s.getHeight();
                            }
                        }
                    }
                    item.put("أكبر_صورة", maxSize);
                    item.put("max_photo", maxSize);
                }
                out.add(item);
            }
        } catch (Exception e) {
            return result(false, "camera_info_failed",
                    "فشل قراءة معلومات الكاميرات: " + e.getMessage());
        }
        return out;
    }

    public static Object screenInfo(Object... a) {
        DisplayMetrics metrics = ctx().getResources()
                .getDisplayMetrics();
        Configuration config = ctx().getResources().getConfiguration();
        boolean dark = (config.uiMode & Configuration.UI_MODE_NIGHT_MASK)
                == Configuration.UI_MODE_NIGHT_YES;
        float refresh = 0;
        try {
            if (act().getWindowManager().getDefaultDisplay() != null) {
                refresh = act().getWindowManager().getDefaultDisplay()
                        .getRefreshRate();
            }
        } catch (Exception ignored) {}
        return map("عرض_بكسل", (long) metrics.widthPixels,
                "width_px", (long) metrics.widthPixels,
                "ارتفاع_بكسل", (long) metrics.heightPixels,
                "height_px", (long) metrics.heightPixels,
                "كثافة", (double) metrics.density,
                "density", (double) metrics.density,
                "حجم_خط_نظام", (double) config.fontScale,
                "font_scale", (double) config.fontScale,
                "وضع_ليلي", dark, "dark_mode", dark,
                "معدل_تحديث", (double) refresh,
                "refresh_rate", (double) refresh,
                "أفقي", config.orientation
                        == Configuration.ORIENTATION_LANDSCAPE,
                "landscape", config.orientation
                        == Configuration.ORIENTATION_LANDSCAPE);
    }
}
