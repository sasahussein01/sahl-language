package com.sahl.runtime;

import android.app.Activity;
import android.app.AlarmManager;
import android.app.AlertDialog;
import android.app.Dialog;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.ShortcutInfo;
import android.content.pm.ShortcutManager;
import android.database.Cursor;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.Icon;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.os.PowerManager;
import android.os.StatFs;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import android.provider.CalendarContract;
import android.provider.ContactsContract;
import android.provider.OpenableColumns;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.MimeTypeMap;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileNotFoundException;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة 1.2 — أندرويد وتصميم في سهل (wave12)، من غير مكتبات خارجية
 * إجبارية: ورقة مشاركة نص/ملفات (مزود محتوى خاص بالتطبيق)، اختصارات
 * ديناميكية، تقييم/تحديث Play بجسر انعكاسي لو المكتبة مربوطة (ومن
 * غيرها حالة صريحة وبديل صفحة المتجر)، سجل حافظة التطبيق، قنوات
 * إشعارات، منبه دقيق/بطارية، شبكة/تخزين/حرارة/ذاكرة، سطوع نافذة
 * وشاشة مضاءة وملء شاشة واتجاه، أنماط اهتزاز، تنبيهات ورسائل سفلية
 * بالدور، حوارات وشيتات خيارات، منتقي صورة/جهة اتصال، ونيات تقويم
 * ومتصل ورسائل وبريد وإعدادات.
 *
 * حدود صادقة: التقييم الداخلي قرار Google (ممكن مايظهرش)، سجل
 * الحافظة للي التطبيق نسخه أو اتغير وهو في المقدمة بس (أندرويد 10+
 * بيمنع الخلفية)، نية قص النظام مش مضمونة على كل جهاز، والسطوع
 * لنافذة التطبيق بس مش سطوع النظام العام.
 */
public final class SahlWave12Android {
    private SahlWave12Android() {}

    private static final int REQ_PICK_IMAGE = 7741;
    private static final int REQ_CROP = 7742;
    private static final int REQ_PICK_CONTACT = 7743;
    private static final int REQ_UPDATE = 7744;
    private static final String PREFS = "sahl_wave12";
    private static final int MAX_CLIP = 20;
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private static Activity activity;
    private static Object shortcutCallback;
    private static Object clipboardCallback;
    private static Object pickImageCallback;
    private static Map<String, Object> pickImageOptions;
    private static Object pickContactCallback;
    private static boolean clipboardListening;

    public static void init(Activity act) {
        if (act == null) return;
        activity = act;
        // اختصار فتح التطبيق قبل تسجيل عند_اختصار: بيتحفظ ويتسلم أول
        // ما الدالة تتسجل (handleNewIntent للفتحات اللي بعد كده).
        try { captureShortcut(act.getIntent()); } catch (Throwable ignored) {}
    }

    public static void handleNewIntent(Activity act, Intent intent) {
        if (act != null) activity = act;
        try { captureShortcut(intent); } catch (Throwable ignored) {}
    }

    public static void handleActivityResult(Activity act, int requestCode,
            int resultCode, Intent data) {
        if (act != null) activity = act;
        if (requestCode == REQ_PICK_IMAGE) {
            if (resultCode != Activity.RESULT_OK || data == null
                    || data.getData() == null) {
                deliver(pickImageCallback, result(false, "canceled",
                        "اختيار الصورة اتلغى"));
                pickImageCallback = null;
                return;
            }
            Uri uri = data.getData();
            Map<String, Object> info = imageInfo(uri);
            boolean wantCrop = pickImageOptions == null
                    || bool(opt(pickImageOptions, "قص", "crop"), true);
            if (!wantCrop || act == null) {
                info.put("ناجح", true); info.put("ok", true);
                info.put("مقصوصة", false); info.put("cropped", false);
                deliver(pickImageCallback, info);
                pickImageCallback = null;
                return;
            }
            startCrop(act, uri, info);
        } else if (requestCode == REQ_CROP) {
            Map<String, Object> info = pendingCropInfo;
            pendingCropInfo = null;
            if (info == null) info = map();
            boolean ok = resultCode == Activity.RESULT_OK;
            info.put("ناجح", ok); info.put("ok", ok);
            info.put("مقصوصة", ok); info.put("cropped", ok);
            if (data != null && data.getData() != null) {
                info.put("رابط_القص", data.getData().toString());
                info.put("cropped_uri", data.getData().toString());
            }
            if (!ok) {
                info.put("سبب", "crop_canceled");
                info.put("ملحوظة", "القص اتلغى أو فشل — الصورة "
                        + "الأصلية في «رابط» زي ما هي");
            }
            deliver(pickImageCallback, info);
            pickImageCallback = null;
        } else if (requestCode == REQ_PICK_CONTACT) {
            if (resultCode != Activity.RESULT_OK || data == null
                    || data.getData() == null) {
                deliver(pickContactCallback, result(false, "canceled",
                        "اختيار جهة الاتصال اتلغى"));
            } else {
                deliver(pickContactCallback,
                        contactInfo(data.getData()));
            }
            pickContactCallback = null;
        }
    }

    private static Map<String, Object> pendingCropInfo;
    private static Map<String, Object> pendingShortcut;

    // ---------- مساعدات قيم ----------
    private static String str(Object v) {
        return v == null ? "" : SahlRT.text(v);
    }

    private static boolean bool(Object v, boolean fallback) {
        return v == null ? fallback : SahlRT.truthy(v);
    }

    private static double num(Object v, double fallback) {
        return v instanceof Number ? ((Number) v).doubleValue() : fallback;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> opts(Object v) {
        if (v instanceof Map) {
            Map<String, Object> out = new LinkedHashMap<>();
            for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet()) {
                out.put(String.valueOf(e.getKey()), e.getValue());
            }
            return out;
        }
        return new LinkedHashMap<>();
    }

    private static Object opt(Map<String, Object> o, String... keys) {
        for (String key : keys) {
            if (o.containsKey(key) && o.get(key) != null) return o.get(key);
        }
        return null;
    }

    private static List<Object> list(Object v) {
        if (v instanceof List) return new ArrayList<>((List<?>) v);
        return new ArrayList<>();
    }

    private static Map<String, Object> map(Object... pairs) {
        Map<String, Object> out = new LinkedHashMap<>();
        for (int i = 0; i + 1 < pairs.length; i += 2) {
            out.put(String.valueOf(pairs[i]), pairs[i + 1]);
        }
        return out;
    }

    private static Map<String, Object> result(boolean ok, String reason,
            String note) {
        return map("ناجح", ok, "ok", ok, "سبب", reason, "reason", reason,
                "ملحوظة", note, "note", note);
    }

    private static Activity act() {
        if (activity == null) {
            throw new RuntimeException(
                    "مفيش نشاط أندرويد جاهز — الدالة دي بتشتغل في "
                    + "الـAPK بعد فتح التطبيق بس");
        }
        return activity;
    }

    private static Context ctx() { return act().getApplicationContext(); }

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

    private static void onMain(Runnable task) {
        if (Looper.myLooper() == Looper.getMainLooper()) task.run();
        else MAIN.post(task);
    }

    private static String needText(Object v, String what, int max) {
        String text = str(v);
        if (text.trim().isEmpty()) {
            throw new RuntimeException(what + " لازم نص مش فاضي");
        }
        if (text.length() > max) {
            throw new RuntimeException(what + " أطول من " + max + " حرف");
        }
        return text;
    }

    private static void startIntent(Intent intent, String what) {
        try {
            act().startActivity(intent);
        } catch (android.content.ActivityNotFoundException e) {
            throw new RuntimeException("مفيش تطبيق على الجهاز بيستقبل "
                    + what + " — ثبّت تطبيق مناسب وجرّب تاني");
        }
    }

    // ================= مشاركة =================
    public static Object shareText(Object... a) {
        String text = needText(a.length > 0 ? a[0] : null,
                "نص المشاركة", 20000);
        Map<String, Object> o = opts(a.length > 1 ? a[1] : null);
        Intent intent = new Intent(Intent.ACTION_SEND);
        intent.setType("text/plain");
        intent.putExtra(Intent.EXTRA_TEXT, text);
        String subject = str(opt(o, "موضوع", "subject"));
        if (!subject.isEmpty()) intent.putExtra(Intent.EXTRA_SUBJECT,
                subject);
        String title = str(opt(o, "عنوان_الاختيار", "chooser_title",
                "عنوان", "title"));
        startIntent(Intent.createChooser(intent,
                title.isEmpty() ? "شارك عبر" : title), "المشاركة");
        return result(true, "shared", "اتفتحت ورقة مشاركة النظام");
    }

    /** ملف جوه مجلدات التطبيق -> رابط content من مزودنا الخاص. */
    private static Uri shareUriFor(String path) {
        if (path.startsWith("content://")) return Uri.parse(path);
        if (path.contains("..")) {
            throw new RuntimeException("مشاركة ملف: مسار فيه «..» مرفوض");
        }
        File file = resolveAppFile(path);
        if (file == null || !file.isFile()) {
            throw new RuntimeException("ملف المشاركة مش موجود جوه "
                    + "مجلدات التطبيق: " + path + " — انسخه لمجلد "
                    + "التطبيق الأول (اكتب_ملف) وبعدين شاركه");
        }
        String authority = ctx().getPackageName() + ".sahlshare";
        return new Uri.Builder().scheme("content").authority(authority)
                .appendPath(ShareProvider.encodePath(file)).build();
    }

    private static File resolveAppFile(String path) {
        Context c = ctx();
        List<File> roots = Arrays.asList(c.getFilesDir(),
                c.getCacheDir(), c.getExternalFilesDir(null),
                c.getExternalCacheDir());
        File direct = new File(path);
        List<File> candidates = new ArrayList<>();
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

    private static String mimeFor(String path, String declared) {
        if (declared != null && declared.contains("/")) return declared;
        String ext = MimeTypeMap.getFileExtensionFromUrl(path);
        String mime = ext == null ? null
                : MimeTypeMap.getSingleton().getMimeTypeFromExtension(
                        ext.toLowerCase());
        return mime == null ? "application/octet-stream" : mime;
    }

    public static Object shareAppFile(Object... a) {
        String path = needText(a.length > 0 ? a[0] : null,
                "مسار ملف المشاركة", 1000);
        if (path.contains("://") && !path.startsWith("content://")) {
            throw new RuntimeException("مشاركة ملف: المسار يا ملف جوه "
                    + "مجلدات التطبيق يا رابط content://");
        }
        Map<String, Object> o = opts(a.length > 1 ? a[1] : null);
        Uri uri = shareUriFor(path);
        Intent intent = new Intent(Intent.ACTION_SEND);
        intent.setType(mimeFor(path, str(opt(o, "نوع", "mime", "type"))));
        intent.putExtra(Intent.EXTRA_STREAM, uri);
        String text = str(opt(o, "نص", "text"));
        if (!text.isEmpty()) intent.putExtra(Intent.EXTRA_TEXT, text);
        String subject = str(opt(o, "موضوع", "subject"));
        if (!subject.isEmpty()) intent.putExtra(Intent.EXTRA_SUBJECT,
                subject);
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        String title = str(opt(o, "عنوان_الاختيار", "chooser_title",
                "عنوان", "title"));
        startIntent(Intent.createChooser(intent,
                title.isEmpty() ? "شارك عبر" : title), "مشاركة الملف");
        return result(true, "shared",
                "اتفتحت ورقة المشاركة بمنحة قراءة مؤقتة للملف");
    }

    public static Object shareFiles(Object... a) {
        List<Object> paths = list(a.length > 0 ? a[0] : null);
        if (paths.isEmpty() || paths.size() > 20) {
            throw new RuntimeException(
                    "شارك_ملفات مستنية قائمة مسارات من 1 لـ 20");
        }
        Map<String, Object> o = opts(a.length > 1 ? a[1] : null);
        ArrayList<Uri> uris = new ArrayList<>();
        String commonMime = null;
        for (Object item : paths) {
            String path = needText(item, "مسار ملف المشاركة", 1000);
            uris.add(shareUriFor(path));
            String mime = mimeFor(path, str(opt(o, "نوع", "mime")));
            if (commonMime == null) commonMime = mime;
            else if (!commonMime.equals(mime)) {
                String top = mime.split("/")[0];
                commonMime = commonMime.startsWith(top + "/")
                        ? top + "/*" : "*/*";
            }
        }
        Intent intent = new Intent(uris.size() == 1
                ? Intent.ACTION_SEND : Intent.ACTION_SEND_MULTIPLE);
        intent.setType(commonMime == null ? "*/*" : commonMime);
        if (uris.size() == 1) {
            intent.putExtra(Intent.EXTRA_STREAM, uris.get(0));
        } else {
            intent.putParcelableArrayListExtra(Intent.EXTRA_STREAM, uris);
        }
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        String title = str(opt(o, "عنوان_الاختيار", "chooser_title",
                "عنوان", "title"));
        startIntent(Intent.createChooser(intent,
                title.isEmpty() ? "شارك عبر" : title), "مشاركة الملفات");
        Map<String, Object> out = result(true, "shared",
                "اتفتحت ورقة المشاركة");
        out.put("عدد", (long) uris.size());
        out.put("count", (long) uris.size());
        return out;
    }

    /** مزود محتوى خاص: بيخدم ملفات مجلدات التطبيق بس، قراءة فقط،
     *  وبمنحة مؤقتة من نية المشاركة. من غير AndroidX/FileProvider. */
    public static final class ShareProvider extends ContentProvider {
        static String encodePath(File file) {
            return android.util.Base64.encodeToString(
                    file.getAbsolutePath().getBytes(
                            java.nio.charset.StandardCharsets.UTF_8),
                    android.util.Base64.URL_SAFE
                            | android.util.Base64.NO_WRAP
                            | android.util.Base64.NO_PADDING);
        }

        private File fileFor(Uri uri) {
            try {
                String encoded = uri.getLastPathSegment();
                String path = new String(android.util.Base64.decode(
                        encoded, android.util.Base64.URL_SAFE),
                        java.nio.charset.StandardCharsets.UTF_8);
                File file = new File(path).getCanonicalFile();
                Context c = getContext();
                if (c == null) return null;
                List<File> roots = Arrays.asList(c.getFilesDir(),
                        c.getCacheDir(), c.getExternalFilesDir(null),
                        c.getExternalCacheDir());
                for (File root : roots) {
                    if (root != null && file.getPath().startsWith(
                            root.getCanonicalPath() + File.separator)) {
                        return file;
                    }
                }
            } catch (Exception ignored) {}
            return null;
        }

        @Override public boolean onCreate() { return true; }

        @Override public ParcelFileDescriptor openFile(Uri uri,
                String mode) throws FileNotFoundException {
            File file = fileFor(uri);
            if (file == null || !file.isFile()) {
                throw new FileNotFoundException(
                        "ملف المشاركة مش متاح: " + uri);
            }
            if (!"r".equals(mode) && !"rb".equals(mode)) {
                throw new FileNotFoundException(
                        "مزود مشاركة سهل للقراءة بس");
            }
            return ParcelFileDescriptor.open(file,
                    ParcelFileDescriptor.MODE_READ_ONLY);
        }

        @Override public String getType(Uri uri) {
            File file = fileFor(uri);
            return file == null ? "application/octet-stream"
                    : mimeFor(file.getName(), "");
        }

        @Override public Cursor query(Uri uri, String[] projection,
                String selection, String[] selectionArgs,
                String sortOrder) {
            File file = fileFor(uri);
            android.database.MatrixCursor cursor =
                    new android.database.MatrixCursor(new String[]{
                            OpenableColumns.DISPLAY_NAME,
                            OpenableColumns.SIZE});
            if (file != null) {
                cursor.addRow(new Object[]{file.getName(), file.length()});
            }
            return cursor;
        }

        @Override public Uri insert(Uri uri, ContentValues values) {
            throw new UnsupportedOperationException("قراءة بس");
        }

        @Override public int delete(Uri uri, String selection,
                String[] selectionArgs) {
            throw new UnsupportedOperationException("قراءة بس");
        }

        @Override public int update(Uri uri, ContentValues values,
                String selection, String[] selectionArgs) {
            throw new UnsupportedOperationException("قراءة بس");
        }
    }

    // ================= اختصارات =================
    private static List<Map<String, Object>> parseShortcuts(Object arg) {
        List<Object> items = list(arg);
        if (items.isEmpty() || items.size() > 5) {
            throw new RuntimeException("الاختصارات قائمة من 1 لـ 5 "
                    + "(حد أندرويد العملي للظاهر)");
        }
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> seen = new ArrayList<>();
        for (Object item : items) {
            Map<String, Object> o = opts(item);
            String id = str(opt(o, "معرف", "id"));
            if (!id.matches("[A-Za-z0-9][A-Za-z0-9._-]{0,63}")) {
                throw new RuntimeException(
                        "معرف اختصار مش سليم «" + id + "»");
            }
            if (seen.contains(id)) {
                throw new RuntimeException("معرف الاختصار مكرر: " + id);
            }
            seen.add(id);
            String title = needText(opt(o, "عنوان", "title",
                    "short_label"), "عنوان اختصار «" + id + "»", 25);
            String longTitle = str(opt(o, "عنوان_طويل", "long_title",
                    "long_label"));
            out.add(map("id", id, "title", title,
                    "long_title", longTitle.isEmpty() ? title : longTitle,
                    "page", str(opt(o, "صفحة", "page", "screen")),
                    "data", str(opt(o, "بيانات", "data")),
                    "rank", (long) num(opt(o, "ترتيب", "rank"),
                            out.size())));
        }
        Collections.sort(out, (x, y) -> Long.compare(
                (long) num(x.get("rank"), 0), (long) num(y.get("rank"), 0)));
        return out;
    }

    public static Object defineShortcuts(Object... a) {
        List<Map<String, Object>> specs = parseShortcuts(
                a.length > 0 ? a[0] : null);
        if (Build.VERSION.SDK_INT < 25) {
            return result(false, "unsupported_android",
                    "الاختصارات الديناميكية محتاجة أندرويد 7.1+");
        }
        ShortcutManager manager = ctx().getSystemService(
                ShortcutManager.class);
        if (manager == null) {
            return result(false, "unsupported",
                    "مفيش ShortcutManager على الجهاز ده");
        }
        int max = manager.getMaxShortcutCountPerActivity();
        if (specs.size() > max) {
            throw new RuntimeException("الجهاز بيقبل " + max
                    + " اختصار بالكتير، جاله " + specs.size());
        }
        List<ShortcutInfo> shortcuts = new ArrayList<>();
        for (Map<String, Object> spec : specs) {
            Intent intent = new Intent(ctx(), act().getClass());
            intent.setAction(Intent.ACTION_VIEW);
            intent.putExtra("sahl_shortcut", str(spec.get("id")));
            intent.putExtra("sahl_shortcut_page", str(spec.get("page")));
            intent.putExtra("sahl_shortcut_data", str(spec.get("data")));
            ShortcutInfo.Builder builder = new ShortcutInfo.Builder(
                    ctx(), str(spec.get("id")))
                    .setShortLabel(str(spec.get("title")))
                    .setLongLabel(str(spec.get("long_title")))
                    .setRank((int) num(spec.get("rank"), 0))
                    .setIntent(intent);
            try {
                builder.setIcon(Icon.createWithResource(ctx(),
                        ctx().getApplicationInfo().icon));
            } catch (Throwable ignored) {}
            shortcuts.add(builder.build());
        }
        boolean ok = manager.setDynamicShortcuts(shortcuts);
        Map<String, Object> out = result(ok,
                ok ? "defined" : "rate_limited",
                ok ? "الاختصارات ظهرت على أيقونة التطبيق (ضغطة طويلة)"
                   : "النظام رفض تحديث الاختصارات دلوقتي (حد معدل) — "
                     + "جرّب بعد شوية");
        out.put("عدد", (long) specs.size());
        out.put("count", (long) specs.size());
        out.put("أقصى", (long) max);
        out.put("max", (long) max);
        return out;
    }

    public static Object appShortcuts(Object... a) {
        List<Object> out = new ArrayList<>();
        if (Build.VERSION.SDK_INT >= 25) {
            ShortcutManager manager = ctx().getSystemService(
                    ShortcutManager.class);
            if (manager != null) {
                for (ShortcutInfo info : manager.getDynamicShortcuts()) {
                    out.add(shortcutMap(info, "ديناميكي"));
                }
                for (ShortcutInfo info : manager.getManifestShortcuts()) {
                    out.add(shortcutMap(info, "ثابت"));
                }
            }
        }
        return out;
    }

    private static Map<String, Object> shortcutMap(ShortcutInfo info,
            String kind) {
        return map("معرف", info.getId(), "id", info.getId(),
                "عنوان", String.valueOf(info.getShortLabel()),
                "title", String.valueOf(info.getShortLabel()),
                "مفعل", info.isEnabled(), "enabled", info.isEnabled(),
                "نوع", kind, "kind", kind,
                "ترتيب", (long) info.getRank(),
                "rank", (long) info.getRank());
    }

    public static Object clearShortcuts(Object... a) {
        if (Build.VERSION.SDK_INT >= 25) {
            ShortcutManager manager = ctx().getSystemService(
                    ShortcutManager.class);
            if (manager != null) manager.removeAllDynamicShortcuts();
        }
        return result(true, "cleared",
                "اتمسحت الاختصارات الديناميكية (الثابتة من المانيفست "
                + "مابتتمسحش وقت التشغيل)");
    }

    private static void captureShortcut(Intent intent) {
        if (intent == null) return;
        String id = intent.getStringExtra("sahl_shortcut");
        if (id == null || id.isEmpty()) return;
        Map<String, Object> info = map(
                "معرف", id, "id", id,
                "صفحة", str(intent.getStringExtra("sahl_shortcut_page")),
                "page", str(intent.getStringExtra("sahl_shortcut_page")),
                "بيانات", str(intent.getStringExtra("sahl_shortcut_data")),
                "data", str(intent.getStringExtra("sahl_shortcut_data")));
        if (shortcutCallback != null) deliver(shortcutCallback, info);
        else pendingShortcut = info;
    }

    public static Object onShortcut(Object... a) {
        shortcutCallback = callbackIn(a);
        if (shortcutCallback == null) {
            throw new RuntimeException("عند_اختصار مستنية دالة رد");
        }
        if (pendingShortcut != null) {
            deliver(shortcutCallback, pendingShortcut);
            pendingShortcut = null;
        }
        return true;
    }

    // ================= تقييم/تحديث/متجر =================
    private static Class<?> playClass(String name) {
        try { return Class.forName(name); }
        catch (Throwable e) { return null; }
    }

    private static Map<String, Object> needsPlayCore(String library,
            String dependency) {
        Map<String, Object> out = result(false, "needs_play_core",
                "محتاج مكتبة " + library + " مربوطة كتبعية Maven ("
                + dependency + ") وتطبيق منشور على Play — مفيش نجاح "
                + "متفبرك من غيرها");
        out.put("مكتبة_موجودة", false);
        out.put("library_present", false);
        out.put("تبعية", dependency);
        out.put("dependency", dependency);
        return out;
    }

    /** بروكسي OnCompleteListener لمكتبات Play (مهام Task). */
    private static Object taskListener(Class<?> listenerClass,
            final java.util.function.Consumer<Object> handler) {
        return Proxy.newProxyInstance(
                SahlWave12Android.class.getClassLoader(),
                new Class<?>[]{listenerClass},
                (proxy, method, args) -> {
                    if ("onComplete".equals(method.getName())
                            && args != null && args.length == 1) {
                        handler.accept(args[0]);
                    }
                    return null;
                });
    }

    private static boolean taskSuccessful(Object task) {
        try {
            return Boolean.TRUE.equals(
                    task.getClass().getMethod("isSuccessful")
                            .invoke(task));
        } catch (Exception e) { return false; }
    }

    private static Object taskResult(Object task) throws Exception {
        return task.getClass().getMethod("getResult").invoke(task);
    }

    public static Object requestReview(Object... a) {
        final Object fn = callbackIn(a);
        Class<?> factory = playClass(
                "com.google.android.play.core.review.ReviewManagerFactory");
        if (factory == null) {
            Map<String, Object> out = needsPlayCore("Play Review",
                    "com.google.android.play:review");
            out.put("بديل", "قيم_التطبيق()");
            out.put("fallback", "rate_app()");
            deliver(fn, out);
            return out;
        }
        try {
            Object manager = factory.getMethod("create", Context.class)
                    .invoke(null, ctx());
            Object task = manager.getClass()
                    .getMethod("requestReviewFlow").invoke(manager);
            Class<?> listener = Class.forName(
                    "com.google.android.gms.tasks.OnCompleteListener");
            Object proxy = taskListener(listener, completed -> {
                if (!taskSuccessful(completed)) {
                    deliver(fn, result(false, "review_unavailable",
                            "Google ماوفرتش نافذة تقييم دلوقتي "
                            + "(قرارها: حصص وسياسة عرض)"));
                    return;
                }
                try {
                    Object reviewInfo = taskResult(completed);
                    Object launch = manager.getClass().getMethod(
                            "launchReviewFlow", Activity.class,
                            reviewInfo.getClass())
                            .invoke(manager, act(), reviewInfo);
                    Object done = taskListener(listener, finished ->
                            deliver(fn, result(true, "flow_finished",
                                    "خلصت نافذة التقييم — ظهورها "
                                    + "وتقييم المستخدم مش معلومين "
                                    + "للتطبيق (سياسة Google)")));
                    launch.getClass().getMethod(
                            "addOnCompleteListener", listener)
                            .invoke(launch, done);
                } catch (Exception e) {
                    deliver(fn, result(false, "review_error",
                            "فشل فتح نافذة التقييم: " + e.getMessage()));
                }
            });
            task.getClass().getMethod("addOnCompleteListener", listener)
                    .invoke(task, proxy);
            return result(true, "requested",
                    "اتطلبت نافذة التقييم — Google ممكن ماتظهرهاش");
        } catch (Exception e) {
            Map<String, Object> out = result(false, "review_error",
                    "فشل طلب التقييم الداخلي: " + e.getMessage());
            deliver(fn, out);
            return out;
        }
    }

    public static Object updateStatus(Object... a) {
        final Object fn = callbackIn(a);
        Class<?> factory = playClass(
                "com.google.android.play.core.appupdate"
                + ".AppUpdateManagerFactory");
        if (factory == null) {
            Map<String, Object> out = needsPlayCore("Play App Update",
                    "com.google.android.play:app-update");
            out.put("متاح", false); out.put("available", false);
            deliver(fn, out);
            return out;
        }
        try {
            Object manager = factory.getMethod("create", Context.class)
                    .invoke(null, ctx());
            Object task = manager.getClass().getMethod("getAppUpdateInfo")
                    .invoke(manager);
            Class<?> listener = Class.forName(
                    "com.google.android.gms.tasks.OnCompleteListener");
            Object proxy = taskListener(listener, completed -> {
                if (!taskSuccessful(completed)) {
                    deliver(fn, result(false, "update_check_failed",
                            "فحص التحديث فشل — التطبيق لازم يكون "
                            + "منشور على Play بنفس التوقيع"));
                    return;
                }
                try {
                    Object info = taskResult(completed);
                    int availability = (Integer) info.getClass()
                            .getMethod("updateAvailability").invoke(info);
                    int version = (Integer) info.getClass()
                            .getMethod("availableVersionCode")
                            .invoke(info);
                    // 2 = UPDATE_AVAILABLE في Play Core
                    Map<String, Object> out = result(true, "checked",
                            availability == 2
                                    ? "فيه تحديث متاح على Play"
                                    : "مفيش تحديث متاح (أو مش منشور)");
                    out.put("متاح", availability == 2);
                    out.put("available", availability == 2);
                    out.put("نسخة_متاحة", (long) version);
                    out.put("available_version", (long) version);
                    out.put("مكتبة_موجودة", true);
                    out.put("library_present", true);
                    deliver(fn, out);
                } catch (Exception e) {
                    deliver(fn, result(false, "update_error",
                            "فشل قراءة حالة التحديث: " + e.getMessage()));
                }
            });
            task.getClass().getMethod("addOnCompleteListener", listener)
                    .invoke(task, proxy);
            return result(true, "checking",
                    "بيتفحص التحديث — النتيجة في دالة الرد");
        } catch (Exception e) {
            Map<String, Object> out = result(false, "update_error",
                    "فشل فحص التحديث الداخلي: " + e.getMessage());
            deliver(fn, out);
            return out;
        }
    }

    public static Object startUpdate(Object... a) {
        String mode = "مرن";
        for (Object arg : a) {
            if (arg instanceof String) mode = (String) arg;
        }
        if (!Arrays.asList("مرن", "فوري", "flexible", "immediate")
                .contains(mode)) {
            throw new RuntimeException("نوع التحديث الداخلي «مرن» أو «فوري»");
        }
        final boolean immediate = mode.equals("فوري")
                || mode.equals("immediate");
        final Object fn = callbackIn(a);
        Class<?> factory = playClass(
                "com.google.android.play.core.appupdate"
                + ".AppUpdateManagerFactory");
        if (factory == null) {
            Map<String, Object> out = needsPlayCore("Play App Update",
                    "com.google.android.play:app-update");
            deliver(fn, out);
            return out;
        }
        try {
            Object manager = factory.getMethod("create", Context.class)
                    .invoke(null, ctx());
            Object task = manager.getClass().getMethod("getAppUpdateInfo")
                    .invoke(manager);
            Class<?> listener = Class.forName(
                    "com.google.android.gms.tasks.OnCompleteListener");
            Object proxy = taskListener(listener, completed -> {
                try {
                    if (!taskSuccessful(completed)) {
                        deliver(fn, result(false, "update_check_failed",
                                "فحص التحديث فشل قبل البدء"));
                        return;
                    }
                    Object info = taskResult(completed);
                    int availability = (Integer) info.getClass()
                            .getMethod("updateAvailability").invoke(info);
                    if (availability != 2) {
                        Map<String, Object> out = result(false,
                                "no_update", "مفيش تحديث متاح للبدء");
                        out.put("متاح", false);
                        out.put("available", false);
                        deliver(fn, out);
                        return;
                    }
                    Class<?> optionsClass = Class.forName(
                            "com.google.android.play.core.appupdate"
                            + ".AppUpdateOptions");
                    Object options = optionsClass.getMethod(
                            "newBuilder", int.class)
                            .invoke(null, immediate ? 1 : 0);
                    options = options.getClass().getMethod("build")
                            .invoke(options);
                    manager.getClass().getMethod("startUpdateFlow",
                            info.getClass(), Activity.class,
                            optionsClass, int.class)
                            .invoke(manager, info, act(), options,
                                    REQ_UPDATE);
                    deliver(fn, result(true, "started",
                            immediate ? "بدأ التحديث الفوري"
                                    : "بدأ التحديث المرن في الخلفية"));
                } catch (Exception e) {
                    deliver(fn, result(false, "update_error",
                            "فشل بدء التحديث: " + e.getMessage()));
                }
            });
            task.getClass().getMethod("addOnCompleteListener", listener)
                    .invoke(task, proxy);
            return result(true, "starting",
                    "بيبدأ التحديث — النتيجة في دالة الرد");
        } catch (Exception e) {
            Map<String, Object> out = result(false, "update_error",
                    "فشل بدء التحديث الداخلي: " + e.getMessage());
            deliver(fn, out);
            return out;
        }
    }

    public static Object rateApp(Object... a) {
        String pkg = a.length > 0 && a[0] instanceof String
                ? (String) a[0] : ctx().getPackageName();
        if (!pkg.matches("[a-z][a-z0-9_]*(\\.[a-z][a-z0-9_]*)+")) {
            throw new RuntimeException("اسم حزمة مش سليم: " + pkg);
        }
        Intent market = new Intent(Intent.ACTION_VIEW,
                Uri.parse("market://details?id=" + pkg));
        market.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            act().startActivity(market);
            return result(true, "store_opened", "اتفتحت صفحة المتجر");
        } catch (android.content.ActivityNotFoundException e) {
            Intent web = new Intent(Intent.ACTION_VIEW, Uri.parse(
                    "https://play.google.com/store/apps/details?id="
                    + pkg));
            startIntent(web, "صفحة المتجر");
            return result(true, "store_web_opened",
                    "مفيش تطبيق Play — اتفتحت صفحة المتجر في المتصفح");
        }
    }

    // ================= حافظة بسجل =================
    private static SharedPreferences prefs() {
        return ctx().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    private static List<Map<String, Object>> readClipHistory() {
        List<Map<String, Object>> out = new ArrayList<>();
        try {
            JSONArray array = new JSONArray(
                    prefs().getString("clip_history", "[]"));
            for (int i = 0; i < array.length(); i++) {
                JSONObject item = array.optJSONObject(i);
                if (item != null) {
                    out.add(map("نص", item.optString("text"),
                            "text", item.optString("text"),
                            "عنوان", item.optString("label"),
                            "label", item.optString("label"),
                            "وقت", item.optLong("time") / 1000.0,
                            "time", item.optLong("time") / 1000.0));
                }
            }
        } catch (Exception ignored) {}
        return out;
    }

    private static void recordClip(String text, String label) {
        if (text == null || text.isEmpty()) return;
        List<Map<String, Object>> history = readClipHistory();
        history.removeIf(e -> text.equals(e.get("text")));
        history.add(0, map("نص", text, "text", text,
                "عنوان", label, "label", label,
                "وقت", System.currentTimeMillis() / 1000.0,
                "time", System.currentTimeMillis() / 1000.0));
        while (history.size() > MAX_CLIP) {
            history.remove(history.size() - 1);
        }
        try {
            JSONArray array = new JSONArray();
            for (Map<String, Object> e : history) {
                array.put(new JSONObject()
                        .put("text", e.get("text"))
                        .put("label", e.get("label"))
                        .put("time", (long) (num(e.get("time"), 0)
                                * 1000)));
            }
            prefs().edit().putString("clip_history", array.toString())
                    .apply();
        } catch (Exception ignored) {}
    }

    private static void ensureClipboardListener() {
        if (clipboardListening) return;
        clipboardListening = true;
        ClipboardManager manager = (ClipboardManager) ctx()
                .getSystemService(Context.CLIPBOARD_SERVICE);
        if (manager == null) return;
        manager.addPrimaryClipChangedListener(() -> {
            // أندرويد 10+: المستمع بيشتغل والتطبيق في المقدمة بس
            try {
                ClipData clip = manager.getPrimaryClip();
                if (clip != null && clip.getItemCount() > 0) {
                    CharSequence text = clip.getItemAt(0)
                            .coerceToText(ctx());
                    if (text != null && text.length() > 0) {
                        recordClip(text.toString(), "");
                        deliver(clipboardCallback, text.toString());
                    }
                }
            } catch (Throwable ignored) {}
        });
    }

    public static Object copyWithHistory(Object... a) {
        String text = needText(a.length > 0 ? a[0] : null,
                "نص النسخ", 20000);
        String label = a.length > 1 ? str(a[1]) : "";
        ClipboardManager manager = (ClipboardManager) ctx()
                .getSystemService(Context.CLIPBOARD_SERVICE);
        if (manager == null) {
            throw new RuntimeException("مفيش خدمة حافظة على الجهاز");
        }
        ensureClipboardListener();
        manager.setPrimaryClip(ClipData.newPlainText(
                label.isEmpty() ? "سهل" : label, text));
        recordClip(text, label);
        return result(true, "copied", "اتنسخ واتسجل في سجل حافظة التطبيق");
    }

    public static Object clipboardHistory(Object... a) {
        int limit = a.length > 0 ? (int) num(a[0], MAX_CLIP) : MAX_CLIP;
        List<Map<String, Object>> history = readClipHistory();
        List<Object> out = new ArrayList<>();
        for (int i = 0; i < Math.min(history.size(),
                Math.max(0, limit)); i++) {
            out.add(history.get(i));
        }
        return out;
    }

    public static Object clearClipboardHistory(Object... a) {
        prefs().edit().remove("clip_history").apply();
        return result(true, "cleared",
                "اتمسح سجل حافظة التطبيق (حافظة النظام نفسها زي ما هي)");
    }

    public static Object onClipboardChange(Object... a) {
        clipboardCallback = callbackIn(a);
        if (clipboardCallback == null) {
            throw new RuntimeException("عند_تغير_الحافظة مستنية دالة رد");
        }
        ensureClipboardListener();
        return true;
    }

    // ================= قنوات إشعارات =================
    private static NotificationManager notificationManager() {
        return (NotificationManager) ctx().getSystemService(
                Context.NOTIFICATION_SERVICE);
    }

    private static int parseImportance(Object raw) {
        if (raw instanceof Number) {
            int value = ((Number) raw).intValue();
            if (value < 0 || value > 5) {
                throw new RuntimeException(
                        "أهمية قناة الإشعارات من 0 لـ 5");
            }
            return value;
        }
        switch (str(raw)) {
            case "صامتة": case "min": return 1;
            case "منخفضة": case "low": return 2;
            case "عالية": case "high": return 4;
            case "قصوى": case "max": return 5;
            case "معدومة": case "none": return 0;
            case "": case "افتراضية": case "default": return 3;
            default:
                throw new RuntimeException("أهمية قناة مش معروفة «"
                        + str(raw) + "» — صامتة، منخفضة، افتراضية، "
                        + "عالية، قصوى");
        }
    }

    public static Object createChannel(Object... a) {
        Map<String, Object> spec = opts(a.length > 0 ? a[0] : null);
        String id;
        String name;
        Map<String, Object> o;
        if (!spec.isEmpty() && opt(spec, "معرف", "id") != null) {
            id = str(opt(spec, "معرف", "id"));
            name = str(opt(spec, "اسم", "name", "عنوان", "title"));
            o = spec;
        } else {
            id = str(a.length > 0 ? a[0] : null);
            name = a.length > 1 && a[1] instanceof String
                    ? (String) a[1] : "";
            o = opts(a.length > 2 ? a[2] : null);
        }
        if (!id.matches("[A-Za-z0-9][A-Za-z0-9._-]{0,63}")) {
            throw new RuntimeException(
                    "معرف قناة الإشعارات مش سليم «" + id + "»");
        }
        if (name.isEmpty()) name = id;
        int importance = parseImportance(
                opt(o, "أهمية", "اهميه", "importance"));
        if (Build.VERSION.SDK_INT < 26) {
            return result(false, "unsupported_android",
                    "قنوات الإشعارات من أندرويد 8+ — قبل كده الإشعار "
                    + "بيشتغل من غير قناة");
        }
        NotificationManager manager = notificationManager();
        NotificationChannel existing = manager.getNotificationChannel(id);
        NotificationChannel channel = new NotificationChannel(
                id, name, importance);
        String description = str(opt(o, "وصف", "description"));
        if (!description.isEmpty()) channel.setDescription(description);
        channel.enableVibration(bool(opt(o, "اهتزاز", "vibration"), true));
        channel.setShowBadge(bool(opt(o, "شارة", "badge"), true));
        if (!bool(opt(o, "صوت", "sound"), true)) {
            channel.setSound(null, null);
        }
        manager.createNotificationChannel(channel);
        NotificationChannel saved = manager.getNotificationChannel(id);
        Map<String, Object> out = channelMap(saved);
        out.put("ناجح", true); out.put("ok", true);
        out.put("ملحوظة", existing == null
                ? "اتعملت القناة"
                : "القناة موجودة — أندرويد بيحدث الاسم والوصف بس، "
                  + "الأهمية والصوت قرار المستخدم بعد الإنشاء");
        return out;
    }

    private static Map<String, Object> channelMap(
            NotificationChannel channel) {
        if (channel == null) return map();
        return map("معرف", channel.getId(), "id", channel.getId(),
                "اسم", String.valueOf(channel.getName()),
                "name", String.valueOf(channel.getName()),
                "وصف", str(channel.getDescription()),
                "description", str(channel.getDescription()),
                "أهمية", (long) channel.getImportance(),
                "importance", (long) channel.getImportance(),
                "اهتزاز", channel.shouldVibrate(),
                "vibration", channel.shouldVibrate(),
                "شارة", channel.canShowBadge(),
                "badge", channel.canShowBadge());
    }

    public static Object listChannels(Object... a) {
        List<Object> out = new ArrayList<>();
        if (Build.VERSION.SDK_INT >= 26) {
            for (NotificationChannel channel
                    : notificationManager().getNotificationChannels()) {
                out.add(channelMap(channel));
            }
        }
        return out;
    }

    public static Object deleteChannel(Object... a) {
        String id = needText(a.length > 0 ? a[0] : null,
                "معرف قناة الإشعارات", 64);
        if (Build.VERSION.SDK_INT >= 26) {
            notificationManager().deleteNotificationChannel(id);
        }
        return result(true, "deleted",
                "اتمسحت القناة (لو اتعملت بنفس المعرف تاني أندرويد "
                + "بيرجع إعدادات المستخدم القديمة)");
    }

    public static Object notificationsEnabled(Object... a) {
        NotificationManager manager = notificationManager();
        boolean enabled = manager != null
                && manager.areNotificationsEnabled();
        int importance = -1;
        if (Build.VERSION.SDK_INT >= 24 && manager != null) {
            importance = manager.getImportance();
        }
        return map("مفعلة", enabled, "enabled", enabled,
                "أهمية_التطبيق", (long) importance,
                "app_importance", (long) importance,
                "ملحوظة", enabled ? "الإشعارات مفعلة للتطبيق"
                        : "الإشعارات مقفولة — افتح اعدادات_الاشعارات()");
    }

    public static Object openNotificationSettings(Object... a) {
        String channel = a.length > 0 ? str(a[0]) : "";
        Intent intent;
        if (!channel.isEmpty()
                && Build.VERSION.SDK_INT >= 26) {
            intent = new Intent(Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS)
                    .putExtra(Settings.EXTRA_APP_PACKAGE,
                            ctx().getPackageName())
                    .putExtra(Settings.EXTRA_CHANNEL_ID, channel);
        } else {
            intent = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                    .putExtra(Settings.EXTRA_APP_PACKAGE,
                            ctx().getPackageName());
        }
        startIntent(intent, "إعدادات الإشعارات");
        return result(true, "opened", "اتفتحت إعدادات إشعارات التطبيق");
    }

    // ================= منبه دقيق / بطارية =================
    public static Object exactAlarmAllowed(Object... a) {
        boolean allowed = true;
        String note = "قبل أندرويد 12 المنبه الدقيق مسموح من غير إذن خاص";
        if (Build.VERSION.SDK_INT >= 31) {
            AlarmManager manager = (AlarmManager) ctx()
                    .getSystemService(Context.ALARM_SERVICE);
            allowed = manager != null && manager.canScheduleExactAlarms();
            note = allowed ? "إذن المنبه الدقيق ممنوح"
                    : "إذن المنبه الدقيق مش ممنوح — اطلب_منبه_دقيق() "
                      + "بيفتح شاشة الإذن (أندرويد 12+)";
        }
        return map("مسموح", allowed, "allowed", allowed,
                "ملحوظة", note, "note", note);
    }

    public static Object requestExactAlarm(Object... a) {
        if (Build.VERSION.SDK_INT < 31) {
            return result(true, "not_needed",
                    "قبل أندرويد 12 مفيش إذن منبه دقيق خاص");
        }
        Intent intent = new Intent(
                Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM,
                Uri.parse("package:" + ctx().getPackageName()));
        startIntent(intent, "إذن المنبه الدقيق");
        return result(true, "settings_opened",
                "اتفتحت شاشة إذن المنبه الدقيق — القرار للمستخدم، "
                + "افحص منبه_دقيق_مسموح() بعد الرجوع");
    }

    public static Object batteryOptimization(Object... a) {
        PowerManager manager = (PowerManager) ctx().getSystemService(
                Context.POWER_SERVICE);
        boolean exempt = manager != null && manager
                .isIgnoringBatteryOptimizations(ctx().getPackageName());
        boolean powerSave = manager != null && manager.isPowerSaveMode();
        return map("مستثنى", exempt, "exempt", exempt,
                "تحسين_مفعل", !exempt, "optimized", !exempt,
                "وضع_توفير", powerSave, "power_save", powerSave,
                "ملحوظة", exempt
                        ? "التطبيق مستثنى من تحسين البطارية"
                        : "تحسين البطارية شغال على التطبيق وممكن يأخر "
                          + "العمل الخلفي");
    }

    public static Object requestBatteryExemption(Object... a) {
        Intent intent = new Intent(
                Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                Uri.parse("package:" + ctx().getPackageName()));
        startIntent(intent, "استثناء تحسين البطارية");
        return result(true, "settings_opened",
                "اتفتحت شاشة الاستثناء — القرار للمستخدم، وGoogle "
                + "Play بيراجع مبرر الاستثناء ده بصرامة");
    }

    // ================= جهاز: شبكة/تخزين/حرارة/ذاكرة =================
    public static Object networkInfo(Object... a) {
        ConnectivityManager manager = (ConnectivityManager) ctx()
                .getSystemService(Context.CONNECTIVITY_SERVICE);
        boolean metered = manager != null
                && manager.isActiveNetworkMetered();
        String type = "غير_متصل";
        String typeEn = "none";
        boolean connected = false;
        boolean validated = false;
        boolean vpn = false;
        long downKbps = 0;
        long upKbps = 0;
        if (manager != null && Build.VERSION.SDK_INT >= 23) {
            Network network = manager.getActiveNetwork();
            NetworkCapabilities caps = network == null ? null
                    : manager.getNetworkCapabilities(network);
            if (caps != null) {
                connected = caps.hasCapability(
                        NetworkCapabilities.NET_CAPABILITY_INTERNET);
                validated = caps.hasCapability(
                        NetworkCapabilities.NET_CAPABILITY_VALIDATED);
                vpn = caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN);
                downKbps = caps.getLinkDownstreamBandwidthKbps();
                upKbps = caps.getLinkUpstreamBandwidthKbps();
                if (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) {
                    type = "واي_فاي"; typeEn = "wifi";
                } else if (caps.hasTransport(
                        NetworkCapabilities.TRANSPORT_CELLULAR)) {
                    type = "بيانات_هاتف"; typeEn = "cellular";
                } else if (caps.hasTransport(
                        NetworkCapabilities.TRANSPORT_ETHERNET)) {
                    type = "سلكي"; typeEn = "ethernet";
                } else if (vpn) {
                    type = "في_بي_ان"; typeEn = "vpn";
                } else {
                    type = "أخرى"; typeEn = "other";
                }
            }
        }
        return map("متصل", connected, "connected", connected,
                "نوع", type, "type", typeEn,
                "مقاسة", metered, "metered", metered,
                "موثقة", validated, "validated", validated,
                "في_بي_ان", vpn, "vpn", vpn,
                "تنزيل_كيلوبت", downKbps, "downstream_kbps", downKbps,
                "رفع_كيلوبت", upKbps, "upstream_kbps", upKbps,
                "ملحوظة", "السرعات تقدير رابط النظام مش قياس فعلي، "
                        + "و«مقاسة» يعني الشبكة محسوبة على الباقة");
    }

    private static long dirSize(File dir, int depth) {
        if (dir == null || depth > 6 || !dir.exists()) return 0;
        if (dir.isFile()) return dir.length();
        long total = 0;
        File[] children = dir.listFiles();
        if (children != null) {
            for (File child : children) total += dirSize(child, depth + 1);
        }
        return total;
    }

    public static Object storageStats(Object... a) {
        File internal = Environment.getDataDirectory();
        StatFs stat = new StatFs(internal.getPath());
        long total = stat.getTotalBytes();
        long free = stat.getAvailableBytes();
        long appFiles = dirSize(ctx().getFilesDir(), 0)
                + dirSize(ctx().getCacheDir(), 0);
        File external = ctx().getExternalFilesDir(null);
        long externalFree = 0;
        if (external != null) {
            try {
                externalFree = new StatFs(external.getPath())
                        .getAvailableBytes();
            } catch (Exception ignored) {}
        }
        return map("كلي", total, "total_bytes", total,
                "متاح", free, "free_bytes", free,
                "مستخدم", total - free, "used_bytes", total - free,
                "نسبة_المتاح", total == 0 ? 0.0
                        : Math.round(free * 1000.0 / total) / 10.0,
                "free_percent", total == 0 ? 0.0
                        : Math.round(free * 1000.0 / total) / 10.0,
                "حجم_التطبيق", appFiles, "app_bytes", appFiles,
                "خارجي_متاح", externalFree,
                "external_free_bytes", externalFree);
    }

    public static Object thermalStatus(Object... a) {
        int level = -1;
        String status = "غير_معروفة";
        String statusEn = "unknown";
        if (Build.VERSION.SDK_INT >= 29) {
            PowerManager manager = (PowerManager) ctx()
                    .getSystemService(Context.POWER_SERVICE);
            if (manager != null) {
                level = manager.getCurrentThermalStatus();
                String[] ar = {"طبيعية", "خفيفة", "متوسطة", "شديدة",
                        "حرجة", "طوارئ", "إغلاق"};
                String[] en = {"none", "light", "moderate", "severe",
                        "critical", "emergency", "shutdown"};
                if (level >= 0 && level < ar.length) {
                    status = ar[level];
                    statusEn = en[level];
                }
            }
        }
        return map("حالة", status, "status", statusEn,
                "مستوى", (long) level, "level", (long) level,
                "ملحوظة", level < 0
                        ? "حالة الحرارة من أندرويد 10+ بس"
                        : "مستوى اختناق حراري من النظام (0 طبيعي)");
    }

    public static Object memoryStatus(Object... a) {
        android.app.ActivityManager manager =
                (android.app.ActivityManager) ctx().getSystemService(
                        Context.ACTIVITY_SERVICE);
        android.app.ActivityManager.MemoryInfo info =
                new android.app.ActivityManager.MemoryInfo();
        if (manager != null) manager.getMemoryInfo(info);
        Runtime runtime = Runtime.getRuntime();
        long heapUsed = runtime.totalMemory() - runtime.freeMemory();
        return map("كلي", info.totalMem, "total_bytes", info.totalMem,
                "متاح", info.availMem, "available_bytes", info.availMem,
                "منخفضة", info.lowMemory, "low_memory", info.lowMemory,
                "حد_الانخفاض", info.threshold,
                "low_threshold_bytes", info.threshold,
                "كومة_التطبيق", heapUsed, "app_heap_bytes", heapUsed,
                "أقصى_كومة", runtime.maxMemory(),
                "max_heap_bytes", runtime.maxMemory());
    }

    public static Object deviceInfo(Object... a) {
        String versionName = "";
        long versionCode = 0;
        try {
            PackageInfo info = ctx().getPackageManager()
                    .getPackageInfo(ctx().getPackageName(), 0);
            versionName = str(info.versionName);
            versionCode = Build.VERSION.SDK_INT >= 28
                    ? info.getLongVersionCode() : info.versionCode;
        } catch (Exception ignored) {}
        return map("موديل", Build.MODEL, "model", Build.MODEL,
                "شركة", Build.MANUFACTURER,
                "manufacturer", Build.MANUFACTURER,
                "أندرويد", Build.VERSION.RELEASE,
                "android_version", Build.VERSION.RELEASE,
                "مستوى_واجهة", (long) Build.VERSION.SDK_INT,
                "sdk", (long) Build.VERSION.SDK_INT,
                "حزمة", ctx().getPackageName(),
                "package", ctx().getPackageName(),
                "نسخة_التطبيق", versionName,
                "app_version", versionName,
                "رقم_النسخة", versionCode,
                "version_code", versionCode);
    }

    // ================= نافذة =================
    public static Object windowBrightness(Object... a) {
        float window = act().getWindow().getAttributes().screenBrightness;
        int system = -1;
        try {
            system = Settings.System.getInt(ctx().getContentResolver(),
                    Settings.System.SCREEN_BRIGHTNESS);
        } catch (Exception ignored) {}
        return map("سطوع", (double) window, "brightness", (double) window,
                "نظام", window < 0, "system", window < 0,
                "سطوع_النظام", (long) system,
                "system_brightness_255", (long) system,
                "ملحوظة", "سطوع النافذة -1 يعني ماشي على سطوع النظام؛ "
                        + "سطوع النظام بيتقرا بس ومابيتكتبش من هنا");
    }

    public static Object setWindowBrightness(Object... a) {
        Object raw = a.length > 0 ? a[0] : null;
        float value;
        if (raw instanceof String
                && Arrays.asList("نظام", "system", "تلقائي", "auto")
                        .contains(raw)) {
            value = -1f;
        } else {
            double number = num(raw, -99);
            if (number > 1 && number <= 100) number /= 100.0;
            if (number < 0.01 || number > 1.0) {
                throw new RuntimeException("سطوع النافذة من 0.01 لـ 1 "
                        + "أو نسبة 1–100 أو «نظام»، جاله " + raw);
            }
            value = (float) number;
        }
        final float applied = value;
        onMain(() -> {
            Window window = act().getWindow();
            WindowManager.LayoutParams params = window.getAttributes();
            params.screenBrightness = applied;
            window.setAttributes(params);
        });
        return map("سطوع", (double) applied,
                "brightness", (double) applied,
                "نظام", applied < 0, "system", applied < 0);
    }

    public static Object keepScreenOn(Object... a) {
        boolean on = bool(a.length > 0 ? a[0] : null, true);
        onMain(() -> {
            if (on) {
                act().getWindow().addFlags(
                        WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            } else {
                act().getWindow().clearFlags(
                        WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            }
        });
        return map("ناجح", true, "ok", true, "مضاءة", on, "on", on,
                "ملحوظة", "الشاشة بتفضل مضاءة طول ما النافذة ظاهرة "
                        + "بس — اقفلها لما ماتحتاجهاش عشان البطارية");
    }

    public static Object setFullscreen(Object... a) {
        boolean on = bool(a.length > 0 ? a[0] : null, true);
        onMain(() -> {
            Window window = act().getWindow();
            if (Build.VERSION.SDK_INT >= 30) {
                WindowInsetsController controller =
                        window.getInsetsController();
                if (controller != null) {
                    if (on) {
                        controller.setSystemBarsBehavior(
                                WindowInsetsController
                                        .BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                        controller.hide(WindowInsets.Type.systemBars());
                    } else {
                        controller.show(WindowInsets.Type.systemBars());
                    }
                    return;
                }
            }
            View decor = window.getDecorView();
            decor.setSystemUiVisibility(on
                    ? View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                            | View.SYSTEM_UI_FLAG_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                            | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    : View.SYSTEM_UI_FLAG_VISIBLE);
        });
        return map("ناجح", true, "ok", true, "ملء_الشاشة", on,
                "fullscreen", on);
    }

    public static Object lockOrientation(Object... a) {
        String raw = str(a.length > 0 ? a[0] : null);
        int orientation;
        String canonical;
        switch (raw) {
            case "عمودي": case "portrait":
                orientation = ActivityInfo.SCREEN_ORIENTATION_PORTRAIT;
                canonical = "portrait"; break;
            case "أفقي": case "landscape":
                orientation = ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE;
                canonical = "landscape"; break;
            case "عمودي_معكوس": case "reverse_portrait":
                orientation =
                        ActivityInfo.SCREEN_ORIENTATION_REVERSE_PORTRAIT;
                canonical = "reverse_portrait"; break;
            case "أفقي_معكوس": case "reverse_landscape":
                orientation =
                        ActivityInfo.SCREEN_ORIENTATION_REVERSE_LANDSCAPE;
                canonical = "reverse_landscape"; break;
            case "حساس": case "sensor":
                orientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR;
                canonical = "sensor"; break;
            case "كامل": case "full_sensor":
                orientation = ActivityInfo.SCREEN_ORIENTATION_FULL_SENSOR;
                canonical = "full_sensor"; break;
            case "مقفل": case "locked":
                orientation = ActivityInfo.SCREEN_ORIENTATION_LOCKED;
                canonical = "locked"; break;
            case "حر": case "unspecified":
                orientation = ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED;
                canonical = "unspecified"; break;
            default:
                throw new RuntimeException("اتجاه مش معروف «" + raw
                        + "» — عمودي، أفقي، عمودي_معكوس، أفقي_معكوس، "
                        + "حساس، كامل، حر، مقفل");
        }
        onMain(() -> act().setRequestedOrientation(orientation));
        return map("ناجح", true, "ok", true, "اتجاه", canonical,
                "orientation", canonical);
    }

    // ================= اهتزاز =================
    private static Vibrator vibrator() {
        if (Build.VERSION.SDK_INT >= 31) {
            VibratorManager manager = (VibratorManager) ctx()
                    .getSystemService(Context.VIBRATOR_MANAGER_SERVICE);
            return manager == null ? null : manager.getDefaultVibrator();
        }
        return (Vibrator) ctx().getSystemService(Context.VIBRATOR_SERVICE);
    }

    private static long[] parseHaptic(Object raw) {
        Map<String, long[]> presets = new LinkedHashMap<>();
        presets.put("نقرة", new long[]{0, 30});
        presets.put("click", new long[]{0, 30});
        presets.put("نقرتين", new long[]{0, 30, 80, 30});
        presets.put("double_click", new long[]{0, 30, 80, 30});
        presets.put("نجاح", new long[]{0, 40, 90, 60});
        presets.put("success", new long[]{0, 40, 90, 60});
        presets.put("تنبيه", new long[]{0, 120, 100, 120});
        presets.put("warning", new long[]{0, 120, 100, 120});
        presets.put("خطأ", new long[]{0, 200, 80, 200, 80, 200});
        presets.put("error", new long[]{0, 200, 80, 200, 80, 200});
        presets.put("طويل", new long[]{0, 400});
        presets.put("long", new long[]{0, 400});
        if (raw instanceof String) {
            long[] preset = presets.get(raw);
            if (preset == null) {
                throw new RuntimeException("نمط اهتزاز مش معروف «" + raw
                        + "» — نقرة، نقرتين، نجاح، تنبيه، خطأ، طويل، "
                        + "أو قائمة أزمنة");
            }
            return preset.clone();
        }
        List<Object> items = raw instanceof Number
                ? Collections.<Object>singletonList(raw) : list(raw);
        if (raw instanceof Number) {
            items = Arrays.<Object>asList(0, raw);
        }
        if (items.isEmpty() || items.size() > 32) {
            throw new RuntimeException(
                    "نمط الاهتزاز قائمة أزمنة لحد 32 قيمة");
        }
        long[] timings = new long[items.size()];
        long total = 0;
        for (int i = 0; i < items.size(); i++) {
            double value = num(items.get(i), -1);
            if (value < 0 || value > 5000) {
                throw new RuntimeException("زمن اهتزاز من 0 لـ 5000 "
                        + "ملي ثانية، جاله " + items.get(i));
            }
            timings[i] = (long) value;
            total += timings[i];
        }
        if (total > 10000) {
            throw new RuntimeException("نمط الاهتزاز كله أطول من 10 ثواني");
        }
        return timings;
    }

    public static Object hapticPattern(Object... a) {
        long[] timings = parseHaptic(a.length > 0 ? a[0] : null);
        int amplitude = a.length > 1
                ? (int) num(a[1], VibrationEffect.DEFAULT_AMPLITUDE)
                : VibrationEffect.DEFAULT_AMPLITUDE;
        if (amplitude != VibrationEffect.DEFAULT_AMPLITUDE
                && (amplitude < 1 || amplitude > 255)) {
            throw new RuntimeException("قوة الاهتزاز من 1 لـ 255");
        }
        Vibrator vibrator = vibrator();
        if (vibrator == null || !vibrator.hasVibrator()) {
            return result(false, "no_vibrator",
                    "الجهاز مفيهوش محرك اهتزاز");
        }
        if (Build.VERSION.SDK_INT >= 26) {
            int[] amplitudes = new int[timings.length];
            for (int i = 0; i < timings.length; i++) {
                amplitudes[i] = i % 2 == 1 ? amplitude : 0;
            }
            vibrator.vibrate(VibrationEffect.createWaveform(
                    timings, amplitudes, -1));
        } else {
            vibrator.vibrate(timings, -1);
        }
        List<Object> shown = new ArrayList<>();
        for (long t : timings) shown.add(t);
        Map<String, Object> out = result(true, "vibrated",
                "اتنفذ نمط الاهتزاز");
        out.put("أزمنة", shown);
        out.put("timings", shown);
        return out;
    }

    public static Object cancelHaptics(Object... a) {
        Vibrator vibrator = vibrator();
        if (vibrator != null) vibrator.cancel();
        return result(true, "canceled", "وقف الاهتزاز");
    }

    // ================= تنبيهات ورسائل سفلية بالدور =================
    private static final ArrayDeque<Map<String, Object>> TOAST_QUEUE =
            new ArrayDeque<>();
    private static boolean toastShowing;
    private static final ArrayDeque<Map<String, Object>> SNACK_QUEUE =
            new ArrayDeque<>();
    private static View snackView;

    public static Object queuedToast(Object... a) {
        String text = needText(a.length > 0 ? a[0] : null,
                "نص التنبيه", 300);
        boolean isLong = a.length > 1
                && ("طويل".equals(str(a[1])) || "long".equals(str(a[1]))
                        || bool(a[1], false) && a[1] instanceof Boolean);
        synchronized (TOAST_QUEUE) {
            TOAST_QUEUE.add(map("text", text, "long", isLong));
        }
        onMain(SahlWave12Android::drainToasts);
        int queued;
        synchronized (TOAST_QUEUE) { queued = TOAST_QUEUE.size(); }
        return map("ناجح", true, "ok", true, "في_الطابور", (long) queued,
                "queued", (long) queued);
    }

    private static void drainToasts() {
        Map<String, Object> next;
        synchronized (TOAST_QUEUE) {
            if (toastShowing) return;
            next = TOAST_QUEUE.poll();
            if (next == null) return;
            toastShowing = true;
        }
        boolean isLong = bool(next.get("long"), false);
        Toast.makeText(ctx(), str(next.get("text")),
                isLong ? Toast.LENGTH_LONG : Toast.LENGTH_SHORT).show();
        MAIN.postDelayed(() -> {
            synchronized (TOAST_QUEUE) { toastShowing = false; }
            drainToasts();
        }, isLong ? 3500 : 2000);
    }

    public static Object showSnackbar(Object... a) {
        String text = needText(a.length > 0 ? a[0] : null,
                "نص الرسالة السفلية", 300);
        String action = "";
        Object fn = null;
        Map<String, Object> o = new LinkedHashMap<>();
        for (int i = 1; i < a.length; i++) {
            if (a[i] instanceof String) action = (String) a[i];
            else if (a[i] instanceof SahlRT.SahlFn) fn = a[i];
            else if (a[i] instanceof Map) o = opts(a[i]);
        }
        if (action.isEmpty()) {
            action = str(opt(o, "اجراء", "إجراء", "action"));
        }
        long seconds = (long) num(opt(o, "ثواني", "seconds"), 4);
        if (seconds < 1 || seconds > 30) {
            throw new RuntimeException("مدة الرسالة السفلية من 1 لـ 30 ثانية");
        }
        Map<String, Object> item = map("text", text, "action", action,
                "fn", fn, "seconds", seconds);
        synchronized (SNACK_QUEUE) { SNACK_QUEUE.add(item); }
        onMain(SahlWave12Android::drainSnacks);
        int queued;
        synchronized (SNACK_QUEUE) { queued = SNACK_QUEUE.size(); }
        return map("ناجح", true, "ok", true, "في_الطابور", (long) queued,
                "queued", (long) queued);
    }

    private static int dp(int value) {
        return Math.round(value * ctx().getResources()
                .getDisplayMetrics().density);
    }

    private static GradientDrawable rounded(int color, int radiusDp) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(color);
        drawable.setCornerRadius(dp(radiusDp));
        return drawable;
    }

    private static void drainSnacks() {
        if (snackView != null) return;
        Map<String, Object> next;
        synchronized (SNACK_QUEUE) {
            next = SNACK_QUEUE.poll();
            if (next == null) return;
        }
        Activity act = act();
        LinearLayout bar = new LinearLayout(act);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(dp(16), dp(10), dp(10), dp(10));
        bar.setBackground(rounded(Color.rgb(38, 50, 46), 16));
        bar.setElevation(dp(6));
        TextView label = new TextView(act);
        label.setText(str(next.get("text")));
        label.setTextColor(Color.WHITE);
        label.setTextSize(14);
        bar.addView(label, new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        String action = str(next.get("action"));
        final Object fn = next.get("fn");
        if (!action.isEmpty()) {
            Button button = new Button(act);
            button.setText(action);
            button.setTextColor(Color.rgb(168, 216, 196));
            button.setBackgroundColor(Color.TRANSPARENT);
            button.setOnClickListener(v -> {
                dismissSnack();
                deliver(fn, map("اجراء", action, "action", action,
                        "نص", str(next.get("text")),
                        "text", str(next.get("text"))));
            });
            bar.addView(button);
        }
        FrameLayout.LayoutParams params = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT,
                Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        params.setMargins(dp(14), 0, dp(14), dp(22));
        ViewGroup decor = (ViewGroup) act.getWindow().getDecorView();
        decor.addView(bar, params);
        snackView = bar;
        bar.setAlpha(0f);
        bar.setTranslationY(dp(24));
        bar.animate().alpha(1f).translationY(0).setDuration(220).start();
        long seconds = (long) num(next.get("seconds"), 4);
        MAIN.postDelayed(SahlWave12Android::dismissSnack, seconds * 1000);
    }

    private static void dismissSnack() {
        if (snackView == null) return;
        View view = snackView;
        snackView = null;
        view.animate().alpha(0f).translationY(dp(16)).setDuration(180)
                .withEndAction(() -> {
                    if (view.getParent() instanceof ViewGroup) {
                        ((ViewGroup) view.getParent()).removeView(view);
                    }
                    drainSnacks();
                }).start();
    }

    public static Object clearSnackbars(Object... a) {
        synchronized (SNACK_QUEUE) { SNACK_QUEUE.clear(); }
        onMain(SahlWave12Android::dismissSnack);
        return result(true, "cleared", "اتمسح طابور الرسائل السفلية");
    }

    // ================= حوارات وشيتات خيارات =================
    private static List<String> parseOptions(Object raw) {
        List<Object> items = list(raw);
        if (items.isEmpty() || items.size() > 50) {
            throw new RuntimeException("الخيارات قائمة نصوص من 1 لـ 50");
        }
        List<String> out = new ArrayList<>();
        for (Object item : items) {
            out.add(needText(item, "خيار", 200));
        }
        return out;
    }

    private static Map<String, Object> choiceResult(String title,
            List<String> options, int index) {
        return map("ناجح", index >= 0, "ok", index >= 0,
                "عنوان", title, "title", title,
                "موضع", (long) index, "index", (long) index,
                "خيار", index >= 0 ? options.get(index) : "",
                "choice", index >= 0 ? options.get(index) : "");
    }

    public static Object optionsDialog(Object... a) {
        String title = needText(a.length > 0 ? a[0] : null,
                "عنوان الحوار", 200);
        List<String> options = parseOptions(a.length > 1 ? a[1] : null);
        Object fn = callbackIn(a);
        onMain(() -> new AlertDialog.Builder(act())
                .setTitle(title)
                .setItems(options.toArray(new String[0]),
                        (dialog, which) -> deliver(fn,
                                choiceResult(title, options, which)))
                .setNegativeButton("إلغاء", (dialog, which) ->
                        deliver(fn, choiceResult(title, options, -1)))
                .setOnCancelListener(dialog ->
                        deliver(fn, choiceResult(title, options, -1)))
                .show());
        return result(true, "shown",
                "اتفتح حوار الخيارات — الاختيار في دالة الرد");
    }

    public static Object optionsSheet(Object... a) {
        String title = needText(a.length > 0 ? a[0] : null,
                "عنوان الشيت", 200);
        List<String> options = parseOptions(a.length > 1 ? a[1] : null);
        Object fn = callbackIn(a);
        onMain(() -> {
            Dialog dialog = new Dialog(act());
            LinearLayout root = new LinearLayout(act());
            root.setOrientation(LinearLayout.VERTICAL);
            root.setPadding(dp(20), dp(14), dp(20), dp(14));
            root.setBackground(rounded(Color.WHITE, 24));
            View handle = new View(act());
            handle.setBackground(rounded(Color.rgb(205, 214, 210), 4));
            LinearLayout.LayoutParams handleParams =
                    new LinearLayout.LayoutParams(dp(44), dp(5));
            handleParams.gravity = Gravity.CENTER_HORIZONTAL;
            handleParams.bottomMargin = dp(12);
            root.addView(handle, handleParams);
            TextView heading = new TextView(act());
            heading.setText(title);
            heading.setTextSize(17);
            heading.setTextColor(Color.rgb(32, 45, 40));
            heading.setPadding(0, 0, 0, dp(8));
            root.addView(heading);
            ListView listView = new ListView(act());
            listView.setDividerHeight(0);
            listView.setAdapter(new ArrayAdapter<>(act(),
                    android.R.layout.simple_list_item_1, options));
            listView.setOnItemClickListener((parent, view, position, id) -> {
                dialog.dismiss();
                deliver(fn, choiceResult(title, options, position));
            });
            root.addView(listView, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    Math.min(dp(52) * options.size(), dp(420))));
            dialog.setContentView(root);
            dialog.setOnCancelListener(d ->
                    deliver(fn, choiceResult(title, options, -1)));
            Window window = dialog.getWindow();
            if (window != null) {
                window.setBackgroundDrawableResource(
                        android.R.color.transparent);
                window.setGravity(Gravity.BOTTOM);
                window.setLayout(ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
                window.getAttributes().windowAnimations =
                        android.R.style.Animation_Dialog;
            }
            dialog.show();
        });
        return result(true, "shown",
                "اتفتح شيت الخيارات — الاختيار في دالة الرد");
    }

    public static Object confirmDialog(Object... a) {
        Map<String, Object> spec = opts(a.length > 0 ? a[0] : null);
        String title;
        String message;
        String okLabel = "تأكيد";
        String cancelLabel = "إلغاء";
        if (!spec.isEmpty() && opt(spec, "عنوان", "title") != null) {
            title = needText(opt(spec, "عنوان", "title"),
                    "عنوان التأكيد", 200);
            message = str(opt(spec, "نص", "message"));
            String ok = str(opt(spec, "تأكيد", "ok", "ok_label"));
            String cancel = str(opt(spec, "إلغاء", "الغاء", "cancel",
                    "cancel_label"));
            if (!ok.isEmpty()) okLabel = ok;
            if (!cancel.isEmpty()) cancelLabel = cancel;
        } else {
            title = needText(a.length > 0 ? a[0] : null,
                    "عنوان التأكيد", 200);
            message = a.length > 1 && a[1] instanceof String
                    ? (String) a[1] : "";
        }
        Object fn = callbackIn(a);
        final String okText = okLabel;
        final String cancelText = cancelLabel;
        onMain(() -> {
            AlertDialog.Builder builder = new AlertDialog.Builder(act())
                    .setTitle(title)
                    .setPositiveButton(okText, (dialog, which) ->
                            deliver(fn, map("ناجح", true, "ok", true,
                                    "مؤكد", true, "confirmed", true)))
                    .setNegativeButton(cancelText, (dialog, which) ->
                            deliver(fn, map("ناجح", false, "ok", false,
                                    "مؤكد", false, "confirmed", false)))
                    .setOnCancelListener(dialog ->
                            deliver(fn, map("ناجح", false, "ok", false,
                                    "مؤكد", false, "confirmed", false)));
            if (!message.isEmpty()) builder.setMessage(message);
            builder.show();
        });
        return result(true, "shown",
                "اتفتح حوار التأكيد — النتيجة في دالة الرد");
    }

    // ================= منتقيات صورة/جهة اتصال =================
    public static Object cropInfo(Object... a) {
        double width = num(a.length > 0 ? a[0] : null, -1);
        double height = num(a.length > 1 ? a[1] : null, -1);
        double aspectW = a.length > 2 ? num(a[2], -1) : 1;
        double aspectH = a.length > 3 ? num(a[3], -1) : 1;
        double maxSide = a.length > 4 ? num(a[4], 0) : 0;
        if (width <= 0 || height <= 0 || aspectW <= 0 || aspectH <= 0) {
            throw new RuntimeException(
                    "معلومات القص: عرض وطول ونسبة أرقام موجبة");
        }
        double target = aspectW / aspectH;
        long cropW;
        long cropH;
        if (width / height > target) {
            cropH = (long) height;
            cropW = (long) (height * target);
        } else {
            cropW = (long) width;
            cropH = (long) (width / target);
        }
        cropW = Math.max(1, cropW);
        cropH = Math.max(1, cropH);
        long outW = cropW;
        long outH = cropH;
        if (maxSide > 0) {
            double scale = Math.min(1.0,
                    maxSide / Math.max(cropW, cropH));
            outW = Math.max(1, (long) (cropW * scale));
            outH = Math.max(1, (long) (cropH * scale));
        }
        return map("عرض", (long) width, "width", (long) width,
                "طول", (long) height, "height", (long) height,
                "س", ((long) width - cropW) / 2,
                "x", ((long) width - cropW) / 2,
                "ص", ((long) height - cropH) / 2,
                "y", ((long) height - cropH) / 2,
                "عرض_القص", cropW, "crop_width", cropW,
                "طول_القص", cropH, "crop_height", cropH,
                "عرض_الإخراج", outW, "output_width", outW,
                "طول_الإخراج", outH, "output_height", outH);
    }

    private static Map<String, Object> imageInfo(Uri uri) {
        Map<String, Object> info = map(
                "رابط", uri.toString(), "uri", uri.toString());
        try (Cursor cursor = ctx().getContentResolver().query(uri,
                new String[]{OpenableColumns.DISPLAY_NAME,
                        OpenableColumns.SIZE}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst()) {
                info.put("اسم", str(cursor.getString(0)));
                info.put("name", str(cursor.getString(0)));
                long size = cursor.isNull(1) ? 0 : cursor.getLong(1);
                info.put("حجم", size);
                info.put("size_bytes", size);
            }
        } catch (Exception ignored) {}
        String mime = ctx().getContentResolver().getType(uri);
        info.put("نوع", str(mime));
        info.put("mime", str(mime));
        try (java.io.InputStream stream = ctx().getContentResolver()
                .openInputStream(uri)) {
            BitmapFactory.Options bounds = new BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            BitmapFactory.decodeStream(stream, null, bounds);
            info.put("عرض", (long) bounds.outWidth);
            info.put("width", (long) bounds.outWidth);
            info.put("طول", (long) bounds.outHeight);
            info.put("height", (long) bounds.outHeight);
        } catch (Exception ignored) {}
        return info;
    }

    public static Object pickImageCrop(Object... a) {
        Object fn = callbackIn(a);
        if (fn == null) {
            throw new RuntimeException(
                    "اختر_صورة_للقص مستنية دالة رد تستقبل معلومات الصورة");
        }
        Map<String, Object> o = new LinkedHashMap<>();
        for (Object arg : a) {
            if (arg instanceof Map) o = opts(arg);
        }
        List<Object> aspect = list(opt(o, "نسبة", "aspect"));
        if (!aspect.isEmpty() && aspect.size() != 2) {
            throw new RuntimeException(
                    "نسبة القص قائمة [عرض، طول] زي [4, 3]");
        }
        pickImageCallback = fn;
        pickImageOptions = o;
        Intent intent;
        if (Build.VERSION.SDK_INT >= 33) {
            intent = new Intent(android.provider.MediaStore
                    .ACTION_PICK_IMAGES);
            intent.setType("image/*");
        } else {
            intent = new Intent(Intent.ACTION_GET_CONTENT);
            intent.setType("image/*");
            intent.addCategory(Intent.CATEGORY_OPENABLE);
        }
        try {
            act().startActivityForResult(intent, REQ_PICK_IMAGE);
        } catch (android.content.ActivityNotFoundException e) {
            pickImageCallback = null;
            throw new RuntimeException(
                    "مفيش تطبيق صور/معرض على الجهاز للاختيار منه");
        }
        return result(true, "picker_opened",
                "اتفتح منتقي الصور — المعلومات في دالة الرد");
    }

    private static void startCrop(Activity act, Uri uri,
            Map<String, Object> info) {
        List<Object> aspect = list(opt(pickImageOptions, "نسبة", "aspect"));
        int aspectW = aspect.size() == 2 ? (int) num(aspect.get(0), 1) : 1;
        int aspectH = aspect.size() == 2 ? (int) num(aspect.get(1), 1) : 1;
        long width = (long) num(info.get("width"), 0);
        long height = (long) num(info.get("height"), 0);
        if (width > 0 && height > 0) {
            info.put("قص", cropInfo((double) width, (double) height,
                    (double) aspectW, (double) aspectH));
            info.put("crop", info.get("قص"));
        }
        Intent crop = new Intent("com.android.camera.action.CROP");
        crop.setDataAndType(uri, "image/*");
        crop.putExtra("crop", "true");
        crop.putExtra("aspectX", aspectW);
        crop.putExtra("aspectY", aspectH);
        crop.putExtra("return-data", false);
        crop.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION
                | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
        pendingCropInfo = info;
        try {
            act.startActivityForResult(crop, REQ_CROP);
        } catch (android.content.ActivityNotFoundException e) {
            pendingCropInfo = null;
            info.put("ناجح", true);
            info.put("ok", true);
            info.put("مقصوصة", false);
            info.put("cropped", false);
            info.put("سبب", "crop_unsupported");
            info.put("ملحوظة", "الجهاز مفيهوش تطبيق قص نظام — الصورة "
                    + "الأصلية ومعلومات مستطيل القص في «قص»");
            deliver(pickImageCallback, info);
            pickImageCallback = null;
        }
    }

    public static Object pickContact(Object... a) {
        Object fn = callbackIn(a);
        if (fn == null) {
            throw new RuntimeException(
                    "اختر_جهة_اتصال مستنية دالة رد تستقبل جهة الاتصال");
        }
        Map<String, Object> o = new LinkedHashMap<>();
        for (Object arg : a) {
            if (arg instanceof Map) o = opts(arg);
        }
        String kind = str(opt(o, "نوع", "kind"));
        if (kind.isEmpty()) kind = "جهة";
        Uri uri;
        switch (kind) {
            case "جهة": case "contact":
                uri = ContactsContract.Contacts.CONTENT_URI; break;
            case "هاتف": case "phone":
                uri = ContactsContract.CommonDataKinds.Phone.CONTENT_URI;
                break;
            case "بريد": case "email":
                uri = ContactsContract.CommonDataKinds.Email.CONTENT_URI;
                break;
            default:
                throw new RuntimeException(
                        "نوع اختيار جهة الاتصال: جهة، هاتف، أو بريد");
        }
        pickContactCallback = fn;
        Intent intent = new Intent(Intent.ACTION_PICK, uri);
        try {
            act().startActivityForResult(intent, REQ_PICK_CONTACT);
        } catch (android.content.ActivityNotFoundException e) {
            pickContactCallback = null;
            throw new RuntimeException(
                    "مفيش تطبيق جهات اتصال على الجهاز");
        }
        return result(true, "picker_opened",
                "اتفتح منتقي جهات الاتصال — النتيجة في دالة الرد");
    }

    private static Map<String, Object> contactInfo(Uri uri) {
        Map<String, Object> info = map("ناجح", true, "ok", true,
                "رابط", uri.toString(), "uri", uri.toString());
        String[] columns = {
                ContactsContract.Contacts.DISPLAY_NAME,
                ContactsContract.CommonDataKinds.Phone.NUMBER,
                ContactsContract.CommonDataKinds.Email.ADDRESS};
        // المنتقي بيدي منحة قراءة للرابط المختار بس — بنقرا المتاح
        for (String column : columns) {
            try (Cursor cursor = ctx().getContentResolver().query(uri,
                    new String[]{column}, null, null, null)) {
                if (cursor != null && cursor.moveToFirst()
                        && !cursor.isNull(0)) {
                    String value = str(cursor.getString(0));
                    if (column.endsWith("display_name")) {
                        info.put("اسم", value);
                        info.put("name", value);
                    } else if (column.contains("data1")
                            && value.contains("@")) {
                        info.put("بريد", value);
                        info.put("email", value);
                    } else if (!value.isEmpty()
                            && !info.containsKey("phone")) {
                        info.put("هاتف", value);
                        info.put("phone", value);
                    }
                }
            } catch (Exception ignored) {}
        }
        return info;
    }

    // ================= نيات نظام =================
    private static String parsePhone(Object raw) {
        String phone = needText(raw, "رقم الهاتف", 30);
        if (!phone.matches("[+0-9][0-9\\s\\-()]{2,24}")) {
            throw new RuntimeException("رقم هاتف مش سليم: " + phone);
        }
        return phone.replace(" ", "");
    }

    public static Object addCalendarEvent(Object... a) {
        Map<String, Object> spec = opts(a.length > 0 ? a[0] : null);
        String title = needText(opt(spec, "عنوان", "title"),
                "عنوان حدث التقويم", 200);
        double begin = num(opt(spec, "بداية", "begin", "start"), -1);
        if (begin <= 0) {
            throw new RuntimeException("بداية حدث التقويم لازم وقت "
                    + "بالملي ثانية موجب (الان())");
        }
        double end = num(opt(spec, "نهاية", "end"), begin + 3600000);
        if (end < begin) {
            throw new RuntimeException(
                    "نهاية حدث التقويم لازم بعد البداية");
        }
        Intent intent = new Intent(Intent.ACTION_INSERT)
                .setData(CalendarContract.Events.CONTENT_URI)
                .putExtra(CalendarContract.Events.TITLE, title)
                .putExtra(CalendarContract.EXTRA_EVENT_BEGIN_TIME,
                        (long) begin)
                .putExtra(CalendarContract.EXTRA_EVENT_END_TIME,
                        (long) end)
                .putExtra(CalendarContract.EXTRA_EVENT_ALL_DAY,
                        bool(opt(spec, "يوم_كامل", "all_day"), false));
        String description = str(opt(spec, "وصف", "description"));
        if (!description.isEmpty()) {
            intent.putExtra(CalendarContract.Events.DESCRIPTION,
                    description);
        }
        String location = str(opt(spec, "مكان", "location"));
        if (!location.isEmpty()) {
            intent.putExtra(CalendarContract.Events.EVENT_LOCATION,
                    location);
        }
        List<Object> guests = list(opt(spec, "مدعوون", "guests"));
        if (!guests.isEmpty()) {
            List<String> emails = new ArrayList<>();
            for (Object guest : guests) emails.add(str(guest));
            intent.putExtra(Intent.EXTRA_EMAIL,
                    emails.toArray(new String[0]));
        }
        startIntent(intent, "التقويم");
        return result(true, "calendar_opened",
                "اتفتح التقويم بالحدث جاهز — الحفظ قرار المستخدم");
    }

    public static Object openDialer(Object... a) {
        String phone = parsePhone(a.length > 0 ? a[0] : null);
        Intent intent = new Intent(Intent.ACTION_DIAL,
                Uri.parse("tel:" + Uri.encode(phone)));
        startIntent(intent, "المتصل");
        return result(true, "dialer_opened",
                "اتفتح المتصل بالرقم — الاتصال نفسه قرار المستخدم");
    }

    public static Object composeSms(Object... a) {
        String phone = parsePhone(a.length > 0 ? a[0] : null);
        String body = a.length > 1 ? str(a[1]) : "";
        Intent intent = new Intent(Intent.ACTION_SENDTO,
                Uri.parse("smsto:" + Uri.encode(phone)));
        if (!body.isEmpty()) intent.putExtra("sms_body", body);
        startIntent(intent, "الرسائل");
        return result(true, "sms_opened",
                "اتفتح تطبيق الرسائل بالنص جاهز — الإرسال قرار المستخدم");
    }

    public static Object composeEmail(Object... a) {
        Map<String, Object> spec = opts(a.length > 0 ? a[0] : null);
        List<String> recipients = new ArrayList<>();
        String subject;
        String body;
        if (!spec.isEmpty() && opt(spec, "إلى", "الى", "to") != null) {
            Object to = opt(spec, "إلى", "الى", "to");
            if (to instanceof List) {
                for (Object item : list(to)) recipients.add(str(item));
            } else {
                recipients.add(str(to));
            }
            subject = str(opt(spec, "موضوع", "subject"));
            body = str(opt(spec, "نص", "body"));
        } else {
            Object to = a.length > 0 ? a[0] : null;
            if (to instanceof List) {
                for (Object item : list(to)) recipients.add(str(item));
            } else {
                recipients.add(str(to));
            }
            subject = a.length > 1 ? str(a[1]) : "";
            body = a.length > 2 ? str(a[2]) : "";
        }
        for (String recipient : recipients) {
            if (!recipient.matches("[^@\\s]+@[^@\\s]+\\.[^@\\s]+")) {
                throw new RuntimeException(
                        "عنوان بريد مش سليم: " + recipient);
            }
        }
        Intent intent = new Intent(Intent.ACTION_SENDTO,
                Uri.parse("mailto:"));
        intent.putExtra(Intent.EXTRA_EMAIL,
                recipients.toArray(new String[0]));
        if (!subject.isEmpty()) {
            intent.putExtra(Intent.EXTRA_SUBJECT, subject);
        }
        if (!body.isEmpty()) intent.putExtra(Intent.EXTRA_TEXT, body);
        startIntent(intent, "البريد");
        return result(true, "email_opened",
                "اتفتح تطبيق البريد بالرسالة جاهزة — الإرسال قرار المستخدم");
    }

    public static Object openAppSettings(Object... a) {
        Intent intent = new Intent(
                Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                Uri.parse("package:" + ctx().getPackageName()));
        startIntent(intent, "إعدادات التطبيق");
        return result(true, "opened", "اتفتحت صفحة إعدادات التطبيق");
    }
}
