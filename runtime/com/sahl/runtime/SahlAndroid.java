package com.sahl.runtime;

import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.BroadcastReceiver;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ComponentName;
import android.content.ContentResolver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PersistableBundle;
import android.provider.OpenableColumns;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * مكونات أندرويد متقدمة في سهل (wave4) — واجهات نظام رسمية بس،
 * من غير أي مكتبة خارجية:
 * خدمة أمامية، عمل مجدول (JobScheduler — بديل WorkManager الصادق
 * من غير تبعية AndroidX)، إشعارات غنية (أزرار/تقدم/نص كبير)،
 * روابط عميقة وهدف مشاركة، بصمة حيوية (BiometricPrompt الإطاري)،
 * حافظة، وملفات SAF بنتيجة ودالة رد.
 *
 * حد صادق: دوال الرد (callback) بتشتغل طول ما عملية التطبيق عايشة.
 * العمل المجدول والخدمة بيصحّوا العملية وبيظهروا إشعار بالعنوان
 * والنص المحفوظين، بس كود سهل نفسه مش بيشتغل بعد موت العملية —
 * ده محتاج WorkManager/AndroidX أو كود مترجم لمكونات منفصلة.
 */
public final class SahlAndroid {
    private SahlAndroid() {}

    private static final String CHANNEL = "sahl";
    private static final int REQ_PICK = 7101;
    private static final int REQ_PICK_MULTI = 7102;
    private static final int REQ_CREATE = 7103;

    private static Object deepLinkFn;
    private static Object shareFn;
    private static Object notifyActionFn;
    private static Map<String, Object> lastLink;
    private static Map<String, Object> lastShare;
    private static final Map<String, Object> workCallbacks =
            new ConcurrentHashMap<>();
    private static Object pendingFileFn;
    private static String pendingCreateText;

    // ---------- مساعدات قيم ----------
    private static String str(Object v) {
        return v == null ? "" : SahlRT.text(v);
    }

    private static boolean bool(Object v, boolean fallback) {
        return v == null ? fallback : SahlRT.truthy(v);
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> opts(Object v) {
        return v instanceof Map ? (Map<String, Object>) v
                : new LinkedHashMap<String, Object>();
    }

    private static Object opt(Map<String, Object> m, String... keys) {
        for (String k : keys) if (m.containsKey(k)) return m.get(k);
        return null;
    }

    private static Map<String, Object> map(Object... kv) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < kv.length; i += 2) {
            m.put(String.valueOf(kv[i]), kv[i + 1]);
        }
        return m;
    }

    private static void deliver(final Object fn, final Object value) {
        if (fn == null) return;
        new Handler(Looper.getMainLooper()).post(new Runnable() {
            @Override public void run() {
                try { SahlRT.callFn(fn, value); }
                catch (Throwable ignored) {}
            }
        });
    }

    private static void deliver2(final Object fn, final Object a,
                                 final Object b) {
        if (fn == null) return;
        new Handler(Looper.getMainLooper()).post(new Runnable() {
            @Override public void run() {
                try { SahlRT.callFn(fn, a, b); }
                catch (Throwable ignored) {}
            }
        });
    }

    private static Activity activity() { return SahlRT.activity; }

    private static Intent launchIntent(Context c) {
        Intent i = c.getPackageManager()
                .getLaunchIntentForPackage(c.getPackageName());
        if (i == null) {
            i = new Intent(Intent.ACTION_MAIN);
            i.setPackage(c.getPackageName());
        }
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_CLEAR_TOP
                | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        return i;
    }

    private static NotificationManager notifications(Context c) {
        NotificationManager nm = (NotificationManager)
                c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null && Build.VERSION.SDK_INT >= 26) {
            NotificationChannel ch = new NotificationChannel(
                    CHANNEL, "إشعارات سهل",
                    NotificationManager.IMPORTANCE_DEFAULT);
            nm.createNotificationChannel(ch);
        }
        return nm;
    }

    private static Notification.Builder builder(Context c) {
        notifications(c);
        return Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(c, CHANNEL)
                : new Notification.Builder(c);
    }

    // ================= خدمة أمامية =================
    public static final class ForegroundService extends Service {
        static volatile boolean running;
        static Object onStartFn;

        @Override public IBinder onBind(Intent intent) { return null; }

        @Override public int onStartCommand(Intent intent, int flags,
                                            int startId) {
            String title = intent == null ? "سهل شغال"
                    : str(intent.getStringExtra("title"));
            String body = intent == null ? ""
                    : str(intent.getStringExtra("body"));
            if (title.isEmpty()) title = "سهل شغال";
            PendingIntent open = PendingIntent.getActivity(this, 0,
                    launchIntent(this),
                    PendingIntent.FLAG_UPDATE_CURRENT
                            | PendingIntent.FLAG_IMMUTABLE);
            Notification n = builder(this)
                    .setSmallIcon(android.R.drawable.ic_dialog_info)
                    .setContentTitle(title)
                    .setContentText(body)
                    .setContentIntent(open)
                    .setOngoing(true)
                    .build();
            if (Build.VERSION.SDK_INT >= 29) {
                // 1 = FOREGROUND_SERVICE_TYPE_DATA_SYNC
                startForeground(7701, n, 1);
            } else {
                startForeground(7701, n);
            }
            running = true;
            deliver(onStartFn, map("عنوان", title, "نص", body,
                    "title", title, "body", body));
            return START_STICKY;
        }

        @Override public void onDestroy() {
            running = false;
            super.onDestroy();
        }
    }

    /** خدمة_خلفية(عنوان، نص، دالة?) أو خدمة_خلفية({عنوان، نص}, دالة?) */
    public static Object foregroundService(Object... a) {
        Activity act = activity();
        if (act == null) return false;
        String title = "سهل شغال";
        String body = "";
        Object fn = null;
        if (a.length > 0 && a[0] instanceof Map) {
            Map<String, Object> o = opts(a[0]);
            title = str(opt(o, "عنوان", "title"));
            body = str(opt(o, "نص", "body", "وصف"));
            if (a.length > 1) fn = a[1];
        } else {
            if (a.length > 0) title = str(a[0]);
            if (a.length > 1 && !(a[1] instanceof SahlRT.SahlFn)) {
                body = str(a[1]);
            }
            if (a.length > 1 && a[a.length - 1] instanceof SahlRT.SahlFn) {
                fn = a[a.length - 1];
            }
        }
        if (title.isEmpty()) title = "سهل شغال";
        ForegroundService.onStartFn = fn;
        Intent i = new Intent(act, ForegroundService.class);
        i.putExtra("title", title);
        i.putExtra("body", body);
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                act.startForegroundService(i);
            } else {
                act.startService(i);
            }
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public static Object stopForegroundService() {
        Activity act = activity();
        if (act == null) return false;
        ForegroundService.onStartFn = null;
        return act.stopService(new Intent(act, ForegroundService.class));
    }

    public static Object foregroundRunning() {
        return ForegroundService.running;
    }

    // ================= عمل مجدول (JobScheduler) =================
    public static final class JobSvc extends JobService {
        @Override public boolean onStartJob(JobParameters params) {
            PersistableBundle extras = params.getExtras();
            String name = extras == null ? "" : str(extras.getString("name"));
            String title = extras == null ? "سهل"
                    : str(extras.getString("title"));
            String body = extras == null ? "" : str(extras.getString("body"));
            if (title.isEmpty()) title = "سهل";
            NotificationManager nm = notifications(this);
            if (nm != null) {
                PendingIntent open = PendingIntent.getActivity(this,
                        params.getJobId(), launchIntent(this),
                        PendingIntent.FLAG_UPDATE_CURRENT
                                | PendingIntent.FLAG_IMMUTABLE);
                Notification n = builder(this)
                        .setSmallIcon(android.R.drawable.ic_dialog_info)
                        .setContentTitle(title)
                        .setContentText(body)
                        .setContentIntent(open)
                        .setAutoCancel(true)
                        .build();
                nm.notify(8800 + (params.getJobId() % 1000), n);
            }
            Object fn = workCallbacks.get(name);
            deliver(fn, map("اسم", name, "عنوان", title, "نص", body,
                    "name", name, "title", title, "body", body));
            return false; // الشغل خلص (إشعار + دالة رد لو العملية عايشة)
        }

        @Override public boolean onStopJob(JobParameters params) {
            return true; // أعد الجدولة لو النظام وقفه
        }
    }

    private static int workId(String name) {
        return 1000 + Math.abs(name.hashCode() % 9000);
    }

    private static Object schedule(String name, long delaySeconds,
                                   long periodMinutes, String title,
                                   String body, boolean network,
                                   boolean charging, Object fn) {
        Activity act = activity();
        if (act == null) return false;
        if (name.isEmpty()) {
            throw new RuntimeException("العمل المجدول محتاج اسم");
        }
        if (periodMinutes > 0 && periodMinutes < 15) {
            throw new RuntimeException(
                    "العمل الدوري أقل فترة له 15 دقيقة (حد JobScheduler "
                    + "نفسه، وWorkManager زيه) — جاله " + periodMinutes);
        }
        if (delaySeconds < 0) {
            throw new RuntimeException("تأخير العمل المجدول مايكونش سالب");
        }
        JobScheduler js = (JobScheduler)
                act.getSystemService(Context.JOB_SCHEDULER_SERVICE);
        if (js == null) return false;
        PersistableBundle extras = new PersistableBundle();
        extras.putString("name", name);
        extras.putString("title", title);
        extras.putString("body", body);
        JobInfo.Builder b = new JobInfo.Builder(workId(name),
                new ComponentName(act, JobSvc.class))
                .setExtras(extras)
                .setPersisted(true); // بيعدي إعادة تشغيل الجهاز
        if (periodMinutes > 0) {
            b.setPeriodic(periodMinutes * 60_000L);
        } else {
            b.setMinimumLatency(delaySeconds * 1000L);
            b.setOverrideDeadline(Math.max(delaySeconds, 1) * 1000L + 60_000L);
        }
        if (network) b.setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY);
        if (charging) b.setRequiresCharging(true);
        if (fn != null) workCallbacks.put(name, fn);
        int result = js.schedule(b.build());
        return map("اسم", name, "معرف", (long) workId(name),
                "نجح", result == JobScheduler.RESULT_SUCCESS,
                "دوري", periodMinutes > 0,
                "name", name, "id", (long) workId(name),
                "ok", result == JobScheduler.RESULT_SUCCESS);
    }

    /** عمل_مجدول(اسم، تأخير_ثواني، عنوان، نص، دالة?)
     *  أو عمل_مجدول(اسم، {تأخير، عنوان، نص، شبكة، شحن}, دالة?) */
    public static Object scheduleWork(Object... a) {
        if (a.length == 0) {
            throw new RuntimeException(
                    "عمل_مجدول(اسم، تأخير_ثواني، عنوان، نص)");
        }
        String name = str(a[0]);
        Object fn = a.length > 0
                && a[a.length - 1] instanceof SahlRT.SahlFn
                ? a[a.length - 1] : null;
        if (a.length > 1 && a[1] instanceof Map) {
            Map<String, Object> o = opts(a[1]);
            Object delay = opt(o, "تأخير", "delay", "بعد_ثواني", "seconds");
            Object period = opt(o, "تكرار_دقائق", "period_minutes", "تكرار");
            return schedule(name,
                    delay == null ? 0 : (long) SahlRT.num(delay),
                    period == null ? 0 : (long) SahlRT.num(period),
                    str(opt(o, "عنوان", "title")),
                    str(opt(o, "نص", "body")),
                    bool(opt(o, "شبكة", "network"), false),
                    bool(opt(o, "شحن", "charging"), false), fn);
        }
        long delay = a.length > 1 && !(a[1] instanceof SahlRT.SahlFn)
                ? (long) SahlRT.num(a[1]) : 0;
        String title = a.length > 2 ? str(a[2]) : name;
        String body = a.length > 3 && !(a[3] instanceof SahlRT.SahlFn)
                ? str(a[3]) : "";
        return schedule(name, delay, 0, title, body, false, false, fn);
    }

    /** عمل_دوري(اسم، كل_دقائق>=15، عنوان، نص، دالة?) */
    public static Object periodicWork(Object... a) {
        if (a.length < 2) {
            throw new RuntimeException("عمل_دوري(اسم، كل_دقائق، عنوان، نص)");
        }
        Object fn = a[a.length - 1] instanceof SahlRT.SahlFn
                ? a[a.length - 1] : null;
        String title = a.length > 2 ? str(a[2]) : str(a[0]);
        String body = a.length > 3 && !(a[3] instanceof SahlRT.SahlFn)
                ? str(a[3]) : "";
        return schedule(str(a[0]), 0, (long) SahlRT.num(a[1]),
                title, body, false, false, fn);
    }

    public static Object cancelWork(Object name) {
        Activity act = activity();
        if (act == null) return false;
        JobScheduler js = (JobScheduler)
                act.getSystemService(Context.JOB_SCHEDULER_SERVICE);
        if (js == null) return false;
        js.cancel(workId(str(name)));
        workCallbacks.remove(str(name));
        return true;
    }

    public static Object scheduledWork() {
        List<Object> out = new ArrayList<>();
        Activity act = activity();
        if (act == null) return out;
        JobScheduler js = (JobScheduler)
                act.getSystemService(Context.JOB_SCHEDULER_SERVICE);
        if (js == null) return out;
        for (JobInfo job : js.getAllPendingJobs()) {
            PersistableBundle e = job.getExtras();
            out.add(map("اسم", e == null ? "" : str(e.getString("name")),
                    "معرف", (long) job.getId(),
                    "دوري", job.isPeriodic(),
                    "name", e == null ? "" : str(e.getString("name")),
                    "id", (long) job.getId()));
        }
        return out;
    }

    // ================= إشعارات غنية =================
    public static final class ActionReceiver extends BroadcastReceiver {
        @Override public void onReceive(Context c, Intent i) {
            Intent open = launchIntent(c);
            if (i.getExtras() != null) open.putExtras(i.getExtras());
            String link = i.getStringExtra("sahl_deep_link");
            if (link != null && !link.isEmpty()) {
                open.setAction(Intent.ACTION_VIEW);
                open.setData(Uri.parse(link));
            }
            try { c.startActivity(open); } catch (Exception ignored) {}
        }
    }

    /** اشعار_غني(عنوان، نص، {نص_كبير، تقدم، أزرار، معرف، رابط، صفحة})
     *  أزرار: قائمة نصوص أو قواميس {عنوان، رابط/صفحة/اجراء}.
     *  تقدم: 0..100 أو -1 لشريط غير محدد. بيرجع معرف الإشعار. */
    public static Object richNotify(Object... a) {
        Activity act = activity();
        if (act == null) return -1L;
        if (a.length == 0) {
            throw new RuntimeException("اشعار_غني(عنوان، نص، خيارات?)");
        }
        String title = str(a[0]);
        String body = a.length > 1 && !(a[1] instanceof Map) ? str(a[1]) : "";
        Map<String, Object> o = a.length > 1 && a[1] instanceof Map
                ? opts(a[1]) : a.length > 2 ? opts(a[2])
                : new LinkedHashMap<String, Object>();
        Object big = opt(o, "نص_كبير", "big_text", "bigText");
        Object progress = opt(o, "تقدم", "progress");
        Object idOpt = opt(o, "معرف", "id");
        int id = idOpt == null
                ? (int) (System.currentTimeMillis() % 100000)
                : (int) SahlRT.num(idOpt);
        String link = str(opt(o, "رابط", "رابط_عميق", "link", "deep_link"));
        String page = str(opt(o, "صفحة", "page"));

        Intent open = launchIntent(act);
        if (!link.isEmpty()) {
            open.setAction(Intent.ACTION_VIEW);
            open.setData(Uri.parse(link));
        }
        if (!page.isEmpty()) open.putExtra("sahl_widget_page", page);
        PendingIntent content = PendingIntent.getActivity(act, id, open,
                PendingIntent.FLAG_UPDATE_CURRENT
                        | PendingIntent.FLAG_IMMUTABLE);

        Notification.Builder b = builder(act)
                .setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle(title)
                .setContentText(body)
                .setContentIntent(content)
                .setAutoCancel(progress == null);
        if (big != null) {
            b.setStyle(new Notification.BigTextStyle()
                    .bigText(str(big)).setBigContentTitle(title));
        }
        if (progress != null) {
            double p = SahlRT.num(progress);
            if (p < -1 || p > 100) {
                throw new RuntimeException(
                        "تقدم الإشعار من 0 لـ 100 (أو -1 لغير محدد)، جاله " + p);
            }
            b.setProgress(100, p < 0 ? 0 : (int) p, p < 0);
            b.setOngoing(p >= 0 && p < 100);
        }
        Object actions = opt(o, "أزرار", "ازرار", "actions");
        if (actions instanceof List) {
            int idx = 0;
            for (Object item : (List<?>) actions) {
                String label;
                String aLink = link;
                String aPage = page;
                String actionName;
                if (item instanceof Map) {
                    Map<String, Object> am = opts(item);
                    label = str(opt(am, "عنوان", "label", "title"));
                    actionName = str(opt(am, "اجراء", "إجراء", "action"));
                    if (actionName.isEmpty()) actionName = label;
                    String l = str(opt(am, "رابط", "link", "deep_link"));
                    if (!l.isEmpty()) aLink = l;
                    String pg = str(opt(am, "صفحة", "page"));
                    if (!pg.isEmpty()) aPage = pg;
                } else {
                    label = str(item);
                    actionName = label;
                }
                if (label.isEmpty()) continue;
                Intent ai = new Intent(act, ActionReceiver.class);
                ai.putExtra("sahl_action", actionName);
                ai.putExtra("sahl_notify_id", id);
                if (!aLink.isEmpty()) ai.putExtra("sahl_deep_link", aLink);
                if (!aPage.isEmpty()) ai.putExtra("sahl_widget_page", aPage);
                PendingIntent pi = PendingIntent.getBroadcast(act,
                        id * 10 + idx, ai,
                        PendingIntent.FLAG_UPDATE_CURRENT
                                | PendingIntent.FLAG_IMMUTABLE);
                b.addAction(android.R.drawable.ic_menu_send, label, pi);
                idx++;
                if (idx >= 3) break; // حد أندرويد العملي للأزرار
            }
        }
        NotificationManager nm = notifications(act);
        if (nm != null) nm.notify(id, b.build());
        return (long) id;
    }

    public static Object cancelNotify(Object id) {
        Activity act = activity();
        if (act == null) return false;
        NotificationManager nm = notifications(act);
        if (nm != null) nm.cancel((int) SahlRT.num(id));
        return true;
    }

    public static Object onNotifyAction(Object fn) {
        notifyActionFn = fn;
        return true;
    }

    // ================= روابط عميقة ومشاركة واردة =================
    public static Object onDeepLink(Object fn) {
        deepLinkFn = fn;
        if (lastLink != null) deliver(fn, lastLink);
        return true;
    }

    public static Object onShare(Object fn) {
        shareFn = fn;
        if (lastShare != null) deliver(fn, lastShare);
        return true;
    }

    public static Object incomingLink() { return lastLink; }
    public static Object incomingShare() { return lastShare; }

    /** رابط_عميق("myapp", "open", "/item/5") -> "myapp://open/item/5"
     *  أو رابط_عميق("myapp://open/item") زي ما هو. */
    public static Object deepLink(Object... a) {
        if (a.length == 0) {
            throw new RuntimeException(
                    "رابط_عميق(مخطط، مضيف، مسار?) أو رابط_عميق(رابط_كامل)");
        }
        String first = str(a[0]);
        if (first.contains("://")) return first;
        StringBuilder sb = new StringBuilder(first).append("://");
        if (a.length > 1) sb.append(str(a[1]));
        if (a.length > 2) {
            String path = str(a[2]);
            if (!path.isEmpty() && !path.startsWith("/")) sb.append("/");
            sb.append(path);
        }
        if (a.length > 3 && a[3] instanceof Map) {
            boolean firstQ = true;
            for (Map.Entry<String, Object> e : opts(a[3]).entrySet()) {
                sb.append(firstQ ? "?" : "&");
                firstQ = false;
                sb.append(Uri.encode(e.getKey())).append("=")
                        .append(Uri.encode(str(e.getValue())));
            }
        }
        return sb.toString();
    }

    private static Map<String, Object> linkMap(Uri uri, Intent intent) {
        Map<String, Object> query = new LinkedHashMap<>();
        try {
            for (String key : uri.getQueryParameterNames()) {
                query.put(key, uri.getQueryParameter(key));
            }
        } catch (Exception ignored) {}
        Map<String, Object> m = map(
                "رابط", uri.toString(),
                "مخطط", str(uri.getScheme()),
                "مضيف", str(uri.getHost()),
                "مسار", str(uri.getPath()),
                "استعلام", query,
                "url", uri.toString(),
                "scheme", str(uri.getScheme()),
                "host", str(uri.getHost()),
                "path", str(uri.getPath()),
                "query", query);
        String page = intent.getStringExtra("sahl_widget_page");
        if (page == null) page = (String) query.get("صفحة");
        if (page == null) page = (String) query.get("page");
        if (page != null) m.put("صفحة", page);
        return m;
    }

    /** بيتنادى من MainActivity المولد في onCreate/onNewIntent. */
    public static void handleIntent(Activity act, Intent intent) {
        if (act == null || intent == null) return;
        SahlRT.activity = act;
        if (intent.getBooleanExtra("sahl_handled", false)) return;
        intent.putExtra("sahl_handled", true);
        String action = intent.getAction();

        String notifyAction = intent.getStringExtra("sahl_action");
        if (notifyAction != null) {
            Map<String, Object> m = map(
                    "اجراء", notifyAction,
                    "معرف_اشعار", (long) intent.getIntExtra(
                            "sahl_notify_id", -1),
                    "action", notifyAction);
            deliver(notifyActionFn, m);
            if (deepLinkFn != null) deliver(deepLinkFn, m);
        }

        if (Intent.ACTION_SEND.equals(action)
                || Intent.ACTION_SEND_MULTIPLE.equals(action)) {
            List<Object> files = new ArrayList<>();
            if (Intent.ACTION_SEND_MULTIPLE.equals(action)) {
                ArrayList<Uri> uris = intent.getParcelableArrayListExtra(
                        Intent.EXTRA_STREAM);
                if (uris != null) {
                    for (Uri u : uris) files.add(u.toString());
                }
            } else {
                Uri u = intent.getParcelableExtra(Intent.EXTRA_STREAM);
                if (u != null) files.add(u.toString());
            }
            lastShare = map(
                    "نص", str(intent.getStringExtra(Intent.EXTRA_TEXT)),
                    "عنوان", str(intent.getStringExtra(Intent.EXTRA_SUBJECT)),
                    "نوع", str(intent.getType()),
                    "ملفات", files,
                    "رابط_ملف", files.isEmpty() ? null : files.get(0),
                    "text", str(intent.getStringExtra(Intent.EXTRA_TEXT)),
                    "type", str(intent.getType()),
                    "files", files);
            deliver(shareFn, lastShare);
            return;
        }

        Uri data = intent.getData();
        String page = intent.getStringExtra("sahl_widget_page");
        if (data != null) {
            lastLink = linkMap(data, intent);
            Object targetPage = lastLink.get("صفحة");
            // نمط رابط عميق معرف (موجة 27) بيفتح صفحته بمعاملاته
            // وحراسه؛ من غير نمط مطابق بيكمل سلوك صفحة الاستعلام
            boolean routed = false;
            try {
                routed = SahlWave27.handleIncomingDeepLink(
                        data.toString());
            } catch (Throwable ignored) {}
            if (!routed && targetPage != null) {
                try { SahlUI.navigate(targetPage); }
                catch (Throwable ignored) {}
            }
            deliver(deepLinkFn, lastLink);
        } else if (page != null) {
            lastLink = map("رابط", "", "صفحة", page, "page", page);
            try { SahlUI.navigate(page); } catch (Throwable ignored) {}
            deliver(deepLinkFn, lastLink);
        }
    }

    // ================= ويدجت =================
    /** حدث_ويدجت(عنوان، نص): بيحدث نص الويدجت على الشاشة الرئيسية. */
    public static Object updateWidget(Object... a) {
        Activity act = activity();
        if (act == null) return false;
        String title = a.length > 0 ? str(a[0]) : "";
        String text = a.length > 1 ? str(a[1]) : "";
        SharedPreferences prefs = act.getSharedPreferences(
                "sahl_widget", Context.MODE_PRIVATE);
        SharedPreferences.Editor e = prefs.edit();
        if (!title.isEmpty()) e.putString("title", title);
        if (a.length > 1) e.putString("text", text);
        e.apply();
        boolean sent = false;
        for (int i = 1; i <= 8; i++) {
            String cls = act.getPackageName() + ".SahlWidgetProvider"
                    + (i == 1 ? "" : String.valueOf(i));
            try {
                Class<?> provider = Class.forName(cls);
                android.appwidget.AppWidgetManager mgr =
                        android.appwidget.AppWidgetManager.getInstance(act);
                int[] ids = mgr.getAppWidgetIds(
                        new ComponentName(act, provider));
                if (ids.length == 0) continue;
                Intent update = new Intent(act, provider);
                update.setAction(android.appwidget.AppWidgetManager
                        .ACTION_APPWIDGET_UPDATE);
                update.putExtra(android.appwidget.AppWidgetManager
                        .EXTRA_APPWIDGET_IDS, ids);
                act.sendBroadcast(update);
                sent = true;
            } catch (ClassNotFoundException notThere) {
                if (i == 1) return false; // مفيش ويدجت معلن في sahl.json
                break;
            } catch (Exception ignored) {}
        }
        return sent;
    }

    // ================= بصمة حيوية =================
    /** بصمة(نص) = هاش (دلالة قديمة). بصمة(عنوان، دالة) / بصمة() =
     *  بصمة حيوية. بصمة_حيوية أوضح للي عايز صراحة. */
    public static Object biometricOrHash(Object... a) {
        if (a.length == 0) return biometric(a);
        for (Object arg : a) {
            if (arg instanceof SahlRT.SahlFn) return biometric(a);
        }
        return SahlStd.hashText(a);
    }

    public static Object biometricAvailable() {
        Map<String, Object> status = biometricStatusMap();
        return Boolean.TRUE.equals(status.get("متاحة"));
    }

    public static Object biometricStatus() {
        return biometricStatusMap();
    }

    private static Map<String, Object> biometricStatusMap() {
        Activity act = activity();
        if (act == null) {
            return map("متاحة", false, "سبب", "مفيش نشاط",
                    "available", false);
        }
        if (Build.VERSION.SDK_INT < 28) {
            return map("متاحة", false,
                    "سبب", "البصمة الحيوية محتاجة أندرويد 9 (API 28) أو أحدث",
                    "available", false);
        }
        return Bio.status(act);
    }

    /** بصمة_حيوية(عنوان، وصف، دالة) — الدالة تستلم (نجح، سبب).
     *  أو بصمة_حيوية({عنوان، وصف، زر_الغاء، قفل_جهاز}, دالة). */
    public static Object biometric(Object... a) {
        Activity act = activity();
        Object fn = a.length > 0
                && a[a.length - 1] instanceof SahlRT.SahlFn
                ? a[a.length - 1] : null;
        String title = "تأكيد الهوية";
        String subtitle = "";
        String negative = "إلغاء";
        boolean deviceCredential = false;
        if (a.length > 0 && a[0] instanceof Map) {
            Map<String, Object> o = opts(a[0]);
            String t = str(opt(o, "عنوان", "title"));
            if (!t.isEmpty()) title = t;
            subtitle = str(opt(o, "وصف", "subtitle", "description"));
            String neg = str(opt(o, "زر_الغاء", "negative"));
            if (!neg.isEmpty()) negative = neg;
            deviceCredential = bool(opt(o, "قفل_جهاز", "device_credential"),
                    false);
        } else {
            if (a.length > 0 && !(a[0] instanceof SahlRT.SahlFn)) {
                title = str(a[0]);
            }
            if (a.length > 1 && !(a[1] instanceof SahlRT.SahlFn)) {
                subtitle = str(a[1]);
            }
        }
        if (act == null) {
            deliver2(fn, false, "مفيش نشاط");
            return false;
        }
        if (Build.VERSION.SDK_INT < 28) {
            deliver2(fn, false,
                    "البصمة الحيوية محتاجة أندرويد 9 (API 28) أو أحدث");
            return false;
        }
        return Bio.prompt(act, title, subtitle, negative,
                deviceCredential, fn);
    }

    /** BiometricPrompt الإطاري (API 28+) في صنف منفصل عشان الأجهزة
     *  الأقدم ما تحملش الصنف أصلاً. */
    private static final class Bio {
        static Map<String, Object> status(Activity act) {
            int code;
            if (Build.VERSION.SDK_INT >= 29) {
                android.hardware.biometrics.BiometricManager bm =
                        (android.hardware.biometrics.BiometricManager)
                                act.getSystemService(
                                        Context.BIOMETRIC_SERVICE);
                code = bm == null ? -1 : bm.canAuthenticate();
            } else {
                code = 0;
            }
            boolean available = code == 0; // BIOMETRIC_SUCCESS
            String reason;
            switch (code) {
                case 0: reason = "متاحة"; break;
                case 11: reason = "مفيش بصمة/وجه مسجل على الجهاز"; break;
                case 12: reason = "الجهاز مفيهوش عتاد بصمة/وجه"; break;
                case 1: reason = "العتاد مش متاح دلوقتي"; break;
                default: reason = "مش متاحة (كود " + code + ")";
            }
            return map("متاحة", available, "سبب", reason, "كود", (long) code,
                    "available", available, "reason", reason);
        }

        static Object prompt(final Activity act, String title,
                             String subtitle, String negative,
                             boolean deviceCredential, final Object fn) {
            final java.util.concurrent.Executor executor =
                    new java.util.concurrent.Executor() {
                        @Override public void execute(Runnable r) {
                            act.runOnUiThread(r);
                        }
                    };
            android.hardware.biometrics.BiometricPrompt.Builder b =
                    new android.hardware.biometrics.BiometricPrompt
                            .Builder(act)
                            .setTitle(title);
            if (!subtitle.isEmpty()) b.setSubtitle(subtitle);
            if (deviceCredential && Build.VERSION.SDK_INT >= 30) {
                // 0x8000|0x4000 = DEVICE_CREDENTIAL | BIOMETRIC_STRONG
                b.setAllowedAuthenticators(0x8000 | 0x4000);
            } else if (deviceCredential
                    && Build.VERSION.SDK_INT >= 29) {
                b.setDeviceCredentialAllowed(true);
            } else {
                b.setNegativeButton(negative, executor,
                        new android.content.DialogInterface.OnClickListener() {
                            @Override public void onClick(
                                    android.content.DialogInterface d,
                                    int which) {
                                deliver2(fn, false, "المستخدم لغى");
                            }
                        });
            }
            android.hardware.biometrics.BiometricPrompt prompt = b.build();
            prompt.authenticate(new android.os.CancellationSignal(), executor,
                    new android.hardware.biometrics.BiometricPrompt
                            .AuthenticationCallback() {
                        @Override public void onAuthenticationSucceeded(
                                android.hardware.biometrics.BiometricPrompt
                                        .AuthenticationResult result) {
                            deliver2(fn, true, "نجح");
                        }

                        @Override public void onAuthenticationError(
                                int errorCode, CharSequence errString) {
                            deliver2(fn, false, str(errString));
                        }

                        @Override public void onAuthenticationFailed() {
                            // محاولة فشلت بس الحوار لسه مفتوح — مش نهائي
                        }
                    });
            return true;
        }
    }

    // ================= حافظة =================
    /** انسخ(نص، عنوان?) */
    public static Object copy(Object... a) {
        Activity act = activity();
        if (act == null || a.length == 0) return false;
        ClipboardManager cm = (ClipboardManager)
                act.getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm == null) return false;
        String label = a.length > 1 ? str(a[1]) : "sahl";
        cm.setPrimaryClip(ClipData.newPlainText(label, str(a[0])));
        return true;
    }

    /** الصق() / حافظة(): نص الحافظة الحالي أو فاضي. */
    public static Object paste() {
        Activity act = activity();
        if (act == null) return "";
        ClipboardManager cm = (ClipboardManager)
                act.getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm == null || !cm.hasPrimaryClip()) return "";
        ClipData clip = cm.getPrimaryClip();
        if (clip == null || clip.getItemCount() == 0) return "";
        CharSequence text = clip.getItemAt(0).coerceToText(act);
        return text == null ? "" : text.toString();
    }

    public static Object hasClipboard() {
        Activity act = activity();
        if (act == null) return false;
        ClipboardManager cm = (ClipboardManager)
                act.getSystemService(Context.CLIPBOARD_SERVICE);
        return cm != null && cm.hasPrimaryClip();
    }

    // ================= ملفات SAF =================
    private static Map<String, Object> fileInfoMap(Context c, Uri uri) {
        String name = "";
        long size = -1;
        String type = "";
        try {
            ContentResolver resolver = c.getContentResolver();
            type = str(resolver.getType(uri));
            Cursor cursor = resolver.query(uri, null, null, null, null);
            if (cursor != null) {
                if (cursor.moveToFirst()) {
                    int nameIdx = cursor.getColumnIndex(
                            OpenableColumns.DISPLAY_NAME);
                    int sizeIdx = cursor.getColumnIndex(
                            OpenableColumns.SIZE);
                    if (nameIdx >= 0) name = str(cursor.getString(nameIdx));
                    if (sizeIdx >= 0 && !cursor.isNull(sizeIdx)) {
                        size = cursor.getLong(sizeIdx);
                    }
                }
                cursor.close();
            }
        } catch (Exception ignored) {}
        return map("رابط", uri.toString(), "اسم", name,
                "نوع", type, "حجم", size,
                "uri", uri.toString(), "name", name,
                "type", type, "size", size);
    }

    public static Object fileInfo(Object uri) {
        Activity act = activity();
        if (act == null) return null;
        return fileInfoMap(act, Uri.parse(str(uri)));
    }

    private static Object pick(String mime, boolean multiple, Object fn) {
        Activity act = activity();
        if (act == null) return false;
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType(mime == null || mime.isEmpty() ? "*/*" : mime);
        if (multiple) i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION
                | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
        pendingFileFn = fn;
        try {
            act.startActivityForResult(i,
                    multiple ? REQ_PICK_MULTI : REQ_PICK);
            return true;
        } catch (Exception e) {
            pendingFileFn = null;
            return false;
        }
    }

    /** اختر_ملف(نوع?, دالة?) — الدالة تستلم قاموس {رابط، اسم، نوع، حجم}
     *  أو فاضي لو المستخدم لغى. */
    public static Object pickFile(Object... a) {
        String mime = "*/*";
        Object fn = null;
        for (Object arg : a) {
            if (arg instanceof SahlRT.SahlFn) fn = arg;
            else if (arg != null) mime = str(arg);
        }
        return pick(mime, false, fn);
    }

    /** اختر_ملفات(نوع?, دالة) — الدالة تستلم قائمة قواميس ملفات. */
    public static Object pickFiles(Object... a) {
        String mime = "*/*";
        Object fn = null;
        for (Object arg : a) {
            if (arg instanceof SahlRT.SahlFn) fn = arg;
            else if (arg != null) mime = str(arg);
        }
        return pick(mime, true, fn);
    }

    public static Object pickImage(Object... a) {
        Object fn = a.length > 0
                && a[a.length - 1] instanceof SahlRT.SahlFn
                ? a[a.length - 1] : null;
        return pick("image/*", false, fn);
    }

    /** انشئ_ملف(اسم، نوع، نص، دالة?) — منتقي حفظ نظامي
     *  (ACTION_CREATE_DOCUMENT) وبيكتب النص في الملف المختار. */
    public static Object createFile(Object... a) {
        Activity act = activity();
        if (act == null || a.length == 0) return false;
        String name = str(a[0]);
        String mime = a.length > 1 && !(a[1] instanceof SahlRT.SahlFn)
                ? str(a[1]) : "text/plain";
        String text = a.length > 2 && !(a[2] instanceof SahlRT.SahlFn)
                ? str(a[2]) : "";
        Object fn = a.length > 0
                && a[a.length - 1] instanceof SahlRT.SahlFn
                ? a[a.length - 1] : null;
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType(mime.isEmpty() ? "text/plain" : mime);
        i.putExtra(Intent.EXTRA_TITLE, name);
        pendingFileFn = fn;
        pendingCreateText = text;
        try {
            act.startActivityForResult(i, REQ_CREATE);
            return true;
        } catch (Exception e) {
            pendingFileFn = null;
            pendingCreateText = null;
            return false;
        }
    }

    /** بيتنادى من MainActivity المولد في onActivityResult. */
    public static boolean handleActivityResult(Activity act, int requestCode,
                                               int resultCode, Intent data) {
        if (requestCode != REQ_PICK && requestCode != REQ_PICK_MULTI
                && requestCode != REQ_CREATE) {
            // تصدير مشروع الاستوديو zip (SahlDev) له كود طلب خاص
            return SahlDev.handleActivityResult(act, requestCode,
                    resultCode, data);
        }
        Object fn = pendingFileFn;
        pendingFileFn = null;
        if (resultCode != Activity.RESULT_OK || data == null) {
            pendingCreateText = null;
            deliver(fn, requestCode == REQ_PICK_MULTI
                    ? new ArrayList<Object>() : null);
            return true;
        }
        int takeFlags = data.getFlags()
                & (Intent.FLAG_GRANT_READ_URI_PERMISSION
                | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
        if (requestCode == REQ_PICK_MULTI) {
            List<Object> files = new ArrayList<>();
            if (data.getClipData() != null) {
                for (int i = 0; i < data.getClipData().getItemCount(); i++) {
                    Uri uri = data.getClipData().getItemAt(i).getUri();
                    if (uri == null) continue;
                    try {
                        act.getContentResolver()
                                .takePersistableUriPermission(uri, takeFlags);
                    } catch (Exception ignored) {}
                    files.add(fileInfoMap(act, uri));
                }
            } else if (data.getData() != null) {
                files.add(fileInfoMap(act, data.getData()));
            }
            deliver(fn, files);
            return true;
        }
        Uri uri = data.getData();
        if (uri == null) {
            deliver(fn, null);
            return true;
        }
        try {
            act.getContentResolver()
                    .takePersistableUriPermission(uri, takeFlags);
        } catch (Exception ignored) {}
        if (requestCode == REQ_CREATE && pendingCreateText != null) {
            writeUri(uri.toString(), pendingCreateText);
        }
        pendingCreateText = null;
        deliver(fn, fileInfoMap(act, uri));
        return true;
    }

    /** اقرا_ملف_رابط(رابط، دالة?) — بدالة: قراءة في الخلفية.
     *  من غير دالة: قراءة فورية (للملفات الصغيرة بس). */
    public static Object readUri(final Object uri, final Object fn) {
        final Activity act = activity();
        if (act == null) return null;
        if (fn instanceof SahlRT.SahlFn) {
            new Thread(new Runnable() {
                @Override public void run() {
                    deliver(fn, readUriText(act, str(uri)));
                }
            }).start();
            return true;
        }
        return readUriText(act, str(uri));
    }

    private static String readUriText(Context c, String uri) {
        try {
            InputStream in = c.getContentResolver()
                    .openInputStream(Uri.parse(uri));
            if (in == null) return null;
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
                if (out.size() > 5 * 1024 * 1024) {
                    in.close();
                    throw new RuntimeException(
                            "الملف أكبر من 5MB — اقرا_ملف_رابط للنصوص الصغيرة");
                }
            }
            in.close();
            return out.toString("UTF-8");
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            return null;
        }
    }

    public static Object writeUri(Object uri, Object text) {
        Activity act = activity();
        if (act == null) return false;
        try {
            OutputStream out = act.getContentResolver().openOutputStream(
                    Uri.parse(str(uri)), "wt");
            if (out == null) return false;
            out.write(str(text).getBytes("UTF-8"));
            out.close();
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    /** اذن_ملف_دائم(رابط): بيخلي إذن الملف يعيش بعد إعادة التشغيل. */
    public static Object persistUri(Object uri) {
        Activity act = activity();
        if (act == null) return false;
        try {
            act.getContentResolver().takePersistableUriPermission(
                    Uri.parse(str(uri)),
                    Intent.FLAG_GRANT_READ_URI_PERMISSION
                            | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    /** شارك_ملف(رابط، نوع?) — النوع بيستنتج من الملف لو مش معطى. */
    public static Object shareFile(Object... a) {
        Activity act = activity();
        if (act == null || a.length == 0) return false;
        Uri uri = Uri.parse(str(a[0]));
        String mime = a.length > 1 ? str(a[1]) : "";
        if (mime.isEmpty()) {
            try {
                mime = str(act.getContentResolver().getType(uri));
            } catch (Exception ignored) {}
            if (mime.isEmpty()) mime = "*/*";
        }
        Intent i = new Intent(Intent.ACTION_SEND);
        i.setType(mime);
        i.putExtra(Intent.EXTRA_STREAM, uri);
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            act.startActivity(Intent.createChooser(i, "شارك"));
            return true;
        } catch (Exception e) {
            return false;
        }
    }
}
