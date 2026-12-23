package com.sahl.runtime;

import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.VpnService;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.ParcelFileDescriptor;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.FileInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Collections;
import java.util.Comparator;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * موجة 1.1 — أندرويد متقدم في سهل (wave11)، من غير مكتبات خارجية
 * إجبارية:
 *
 * - VpnService حقيقي: prepare بموافقة النظام، خدمة معلنة في
 *   المانيفست (بس لو مستخدمة)، واجهة TUN، بدء/إيقاف/حالة ودالة رد.
 *   حد صادق: مفيش خادم VPN ولا نفق إنترنت — الوضع الافتراضي حلقة
 *   محلية (مسار لعنوان وهمي، الحزم بتتعد وتتسقط، وتطبيقك بس).
 *   توجيه كل الحركة من غير خادم بيحجب الإنترنت فمرفوض إلا بإقرار
 *   صريح «سماح_حجب_كامل».
 * - عمل محفوظ: طابور إجراءات معلنة (إشعار/طلب ويب/حفظ/نداء ثنائي)
 *   في SharedPreferences بيتنفذ من JobService مثبت بعد موت العملية
 *   وإعادة التشغيل، على قد ما أندرويد يسمح. كود سهل نفسه مش
 *   بيشتغل بعد موت العملية — الإجراءات بيانات، والدوال مش بتتسلسل.
 * - فوترة Play: كتالوج وحالة شراء محفوظة وجسر انعكاسي لمكتبة Play
 *   Billing لو اتضافت كتبعية. الشراء الحقيقي محتاج Play Console
 *   ومنتجات وتطبيق موقع منشور — من غيرهم حالة صريحة، مفيش نجاح
 *   متفبرك.
 * - نداء ثنائي SBRPC: RPC مكتوب النوع فوق HTTP بترميز
 *   protobuf-lite. ده مش gRPC (مفيش HTTP/2 ولا .proto).
 */
public final class SahlWave11Android {
    private SahlWave11Android() {}

    private static final String CHANNEL = "sahl_wave11";
    private static final int REQ_VPN = 7721;
    private static final int JOB_ID = 7711;
    private static final int NOTIFY_VPN = 7720;
    private static final String RPC_CONTENT_TYPE =
            "application/x-sahl-binary-rpc";
    private static final Object WORK_LOCK = new Object();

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

    private static List<Object> listOf(Object v) {
        List<Object> out = new ArrayList<>();
        if (v instanceof List) out.addAll((List<?>) v);
        else if (v != null) out.add(v);
        return out;
    }

    private static Activity activity() { return SahlRT.activity; }

    private static Context context() {
        Activity a = activity();
        return a != null ? a.getApplicationContext() : null;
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

    private static NotificationManager notifications(Context c) {
        NotificationManager nm = (NotificationManager)
                c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null && Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(new NotificationChannel(
                    CHANNEL, "سهل — خلفية وVPN",
                    NotificationManager.IMPORTANCE_DEFAULT));
        }
        return nm;
    }

    private static Notification.Builder builder(Context c) {
        notifications(c);
        return Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(c, CHANNEL)
                : new Notification.Builder(c);
    }

    private static PendingIntent launchPending(Context c, int code) {
        Intent i = c.getPackageManager()
                .getLaunchIntentForPackage(c.getPackageName());
        if (i == null) {
            i = new Intent(Intent.ACTION_MAIN);
            i.setPackage(c.getPackageName());
        }
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_CLEAR_TOP
                | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        return PendingIntent.getActivity(c, code, i,
                PendingIntent.FLAG_UPDATE_CURRENT
                        | PendingIntent.FLAG_IMMUTABLE);
    }

    // ---------- JSON <-> قيم سهل ----------
    private static Object toJson(Object v) {
        if (v == null || v instanceof String || v instanceof Number
                || v instanceof Boolean) return v;
        if (v instanceof Map) {
            JSONObject o = new JSONObject();
            for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet()) {
                try { o.put(String.valueOf(e.getKey()), toJson(e.getValue())); }
                catch (Exception ignored) {}
            }
            return o;
        }
        if (v instanceof List) {
            JSONArray a = new JSONArray();
            for (Object item : (List<?>) v) a.put(toJson(item));
            return a;
        }
        return String.valueOf(v);
    }

    private static Object fromJson(Object v) {
        if (v == null || v == JSONObject.NULL) return null;
        if (v instanceof JSONObject) {
            Map<String, Object> out = new LinkedHashMap<>();
            Iterator<String> keys = ((JSONObject) v).keys();
            while (keys.hasNext()) {
                String k = keys.next();
                out.put(k, fromJson(((JSONObject) v).opt(k)));
            }
            return out;
        }
        if (v instanceof JSONArray) {
            List<Object> out = new ArrayList<>();
            JSONArray a = (JSONArray) v;
            for (int i = 0; i < a.length(); i++) out.add(fromJson(a.opt(i)));
            return out;
        }
        return v;
    }

    /** تهيئة من MainActivity: جدولة العمل المحفوظ المستحق/القادم. */
    public static void init(Activity activity) {
        if (activity == null) return;
        try { scheduleWork(activity.getApplicationContext()); }
        catch (Throwable ignored) {}
    }

    public static void handleActivityResult(Activity activity,
            int requestCode, int resultCode, Intent data) {
        if (requestCode != REQ_VPN) return;
        boolean granted = resultCode == Activity.RESULT_OK;
        Object fn = vpnPrepareCallback;
        vpnPrepareCallback = null;
        Map<String, Object> pending = vpnPendingConfig;
        vpnPendingConfig = null;
        if (granted && pending != null && activity != null) {
            startVpnService(activity, pending);
        } else if (!granted) {
            vpnState = "مرفوض";
            vpnError = "المستخدم رفض موافقة VPN من النظام";
            persistVpn(activity);
            notifyVpnChange();
        }
        deliver(fn, vpnStatusMap(granted));
    }

    // ================= VPN =================
    private static volatile String vpnState = "موقوف";
    private static volatile String vpnError = "";
    private static volatile long vpnPackets = 0;
    private static volatile long vpnBytes = 0;
    private static volatile Map<String, Object> vpnConfig = null;
    private static Object vpnCallback;
    private static Object vpnPrepareCallback;
    private static Map<String, Object> vpnPendingConfig;

    private static Map<String, Object> defaultVpnConfig() {
        return map("session", "سهل", "mtu", 1500L,
                "address", "10.77.0.2", "prefix", 32L,
                "routes", new ArrayList<Object>(
                        Collections.singletonList("10.77.0.1/32")),
                "dns", new ArrayList<Object>(),
                "allowed", new ArrayList<Object>(),
                "disallowed", new ArrayList<Object>(),
                "blocking", false, "allow_blackhole", false);
    }

    private static Map<String, Object> parseVpnConfig(Object arg) {
        Map<String, Object> cfg = defaultVpnConfig();
        if (!(arg instanceof Map)) return cfg;
        Map<String, Object> o = opts(arg);
        String session = str(opt(o, "جلسة", "اسم", "session", "name"));
        if (!session.isEmpty()) cfg.put("session", session);
        Object mtu = opt(o, "mtu", "وحدة_نقل");
        if (mtu != null) {
            long m = (long) num(mtu, -1);
            if (m < 576 || m > 9000) {
                throw new RuntimeException(
                        "MTU الـVPN رقم صحيح من 576 لـ 9000، جاله " + mtu);
            }
            cfg.put("mtu", m);
        }
        String address = str(opt(o, "عنوان", "address"));
        if (!address.isEmpty()) {
            String[] parts = address.split("/", -1);
            cfg.put("address", parts[0]);
            if (parts.length > 1) {
                cfg.put("prefix", Long.parseLong(parts[1]));
            }
        }
        Object routes = opt(o, "مسارات", "routes");
        if (routes != null) cfg.put("routes", listOf(routes));
        Object dns = opt(o, "dns", "خوادم_أسماء");
        if (dns != null) cfg.put("dns", listOf(dns));
        Object allowed = opt(o, "تطبيقات_مسموحة", "allowed_apps");
        if (allowed != null) cfg.put("allowed", listOf(allowed));
        Object disallowed = opt(o, "تطبيقات_مستثناة", "disallowed_apps");
        if (disallowed != null) cfg.put("disallowed", listOf(disallowed));
        cfg.put("blocking", bool(opt(o, "حاجب", "blocking"), false));
        cfg.put("allow_blackhole", bool(
                opt(o, "سماح_حجب_كامل", "allow_blackhole"), false));
        List<Object> routeList = listOf(cfg.get("routes"));
        if (routeList.isEmpty()) {
            throw new RuntimeException(
                    "VPN محتاج مسار واحد على الأقل (الافتراضي حلقة "
                    + "محلية 10.77.0.1/32)");
        }
        for (Object route : routeList) {
            String r = str(route);
            if ((r.equals("0.0.0.0/0") || r.equals("::/0"))
                    && !bool(cfg.get("allow_blackhole"), false)) {
                throw new RuntimeException(
                        "مسار VPN شامل (0.0.0.0/0) من غير خادم نفق "
                        + "بيحجب إنترنت الجهاز كله — سهل مفيهاش خادم "
                        + "VPN. للحجب الكامل الصريح اكتب "
                        + "{\"سماح_حجب_كامل\": صح}");
            }
        }
        if (!listOf(cfg.get("allowed")).isEmpty()
                && !listOf(cfg.get("disallowed")).isEmpty()) {
            throw new RuntimeException(
                    "VPN: يا تطبيقات مسموحة يا مستثناة — أندرويد "
                    + "مايقبلش الاتنين معاً");
        }
        return cfg;
    }

    private static Map<String, Object> vpnStatusMap(Boolean prepared) {
        Map<String, Object> cfg = vpnConfig != null
                ? vpnConfig : defaultVpnConfig();
        return map(
                "حالة", vpnState, "state", vpnState,
                "وضع", "local-loopback-sinkhole",
                "mode", "local-loopback-sinkhole",
                "خادم", null, "server", null,
                "نفق_إنترنت", false, "internet_tunnel", false,
                "جلسة", cfg.get("session"), "session", cfg.get("session"),
                "مسارات", cfg.get("routes"), "routes", cfg.get("routes"),
                "حزم", vpnPackets, "packets", vpnPackets,
                "بايتات", vpnBytes, "bytes", vpnBytes,
                "مجهز", prepared, "prepared", prepared,
                "خطأ", vpnError, "error", vpnError,
                "ملحوظة", "حلقة محلية: الحزم اللي تدخل النفق بتتعد "
                        + "وتتسقط — مفيش خادم ولا تغيير لعنوان IP "
                        + "الخارجي");
    }

    private static void persistVpn(Context c) {
        if (c == null) return;
        try {
            c.getSharedPreferences("sahl_wave11_vpn", Context.MODE_PRIVATE)
                    .edit()
                    .putString("state", vpnState)
                    .putString("error", vpnError)
                    .putLong("packets", vpnPackets)
                    .putLong("bytes", vpnBytes)
                    .putLong("updated_at", System.currentTimeMillis())
                    .apply();
        } catch (Throwable ignored) {}
    }

    private static void notifyVpnChange() {
        deliver(vpnCallback, vpnStatusMap(null));
    }

    public static Object onVpnChange(Object... a) {
        vpnCallback = a.length > 0 ? a[0] : null;
        return true;
    }

    /** جهز_في_بي_ان(إعداد?, دالة?): موافقة نظام VPN الحقيقية. */
    public static Object vpnPrepare(Object... a) {
        Activity act = activity();
        Object fn = null;
        for (Object arg : a) {
            if (arg instanceof Map) vpnConfig = parseVpnConfig(arg);
            else if (arg instanceof SahlRT.SahlFn) fn = arg;
        }
        if (act == null) {
            vpnState = "غير_متاح";
            vpnError = "مفيش نشاط شغال لطلب موافقة VPN";
            Map<String, Object> s = vpnStatusMap(false);
            deliver(fn, s);
            return s;
        }
        Intent intent = VpnService.prepare(act);
        if (intent == null) {
            Map<String, Object> s = vpnStatusMap(true);
            deliver(fn, s);
            return s;
        }
        vpnPrepareCallback = fn;
        vpnState = "بانتظار_موافقة";
        act.startActivityForResult(intent, REQ_VPN);
        return vpnStatusMap(false);
    }

    private static void startVpnService(Context c,
            Map<String, Object> cfg) {
        vpnConfig = cfg;
        Intent i = new Intent(c, SahlVpnService.class);
        i.setAction("com.sahl.wave11.VPN_START");
        i.putExtra("config", new JSONObject(
                (Map<?, ?>) toJson(cfg)).toString());
        vpnState = "بيبدأ";
        vpnError = "";
        c.startService(i);
    }

    /** شغل_في_بي_ان(إعداد?, دالة?): بيجهز الموافقة لو لزم ويبدأ. */
    public static Object vpnStart(Object... a) {
        Activity act = activity();
        Map<String, Object> cfg = defaultVpnConfig();
        Object fn = null;
        for (Object arg : a) {
            if (arg instanceof Map) cfg = parseVpnConfig(arg);
            else if (arg instanceof SahlRT.SahlFn) fn = arg;
        }
        if (act == null) {
            vpnState = "غير_متاح";
            vpnError = "مفيش نشاط شغال لبدء VPN";
            Map<String, Object> s = vpnStatusMap(false);
            deliver(fn, s);
            return s;
        }
        Intent prepare = VpnService.prepare(act);
        if (prepare != null) {
            vpnPendingConfig = cfg;
            vpnPrepareCallback = fn;
            vpnState = "بانتظار_موافقة";
            act.startActivityForResult(prepare, REQ_VPN);
            return vpnStatusMap(false);
        }
        startVpnService(act, cfg);
        Map<String, Object> s = vpnStatusMap(true);
        deliver(fn, s);
        return s;
    }

    public static Object vpnStop(Object... a) {
        Context c = context();
        Object fn = a.length > 0 && a[0] instanceof SahlRT.SahlFn
                ? a[0] : null;
        vpnPendingConfig = null;
        if (c != null) {
            Intent i = new Intent(c, SahlVpnService.class);
            i.setAction("com.sahl.wave11.VPN_STOP");
            try { c.startService(i); } catch (Throwable ignored) {}
        }
        vpnState = "بيقف";
        Map<String, Object> s = vpnStatusMap(null);
        deliver(fn, s);
        return s;
    }

    public static Object vpnStatus(Object... a) {
        Context c = context();
        Boolean prepared = null;
        Activity act = activity();
        if (act != null) {
            try { prepared = VpnService.prepare(act) == null; }
            catch (Throwable ignored) {}
        }
        if (c != null && vpnState.equals("موقوف")) {
            SharedPreferences p = c.getSharedPreferences(
                    "sahl_wave11_vpn", Context.MODE_PRIVATE);
            // حالة محفوظة من عملية ماتت: الخدمة مش شغالة في العملية
            // دي، فمانعرضش «شغال» قديمة كأنها حقيقة
            vpnPackets = p.getLong("packets", vpnPackets);
            vpnBytes = p.getLong("bytes", vpnBytes);
        }
        return vpnStatusMap(prepared);
    }

    /** خدمة VPN الحقيقية: TUN حلقة محلية، عدّ وإسقاط، من غير خادم. */
    public static final class SahlVpnService extends VpnService {
        private ParcelFileDescriptor tun;
        private Thread reader;
        private volatile boolean running;

        @Override public IBinder onBind(Intent intent) {
            return super.onBind(intent);
        }

        @Override public int onStartCommand(Intent intent, int flags,
                int startId) {
            if (intent != null && "com.sahl.wave11.VPN_STOP"
                    .equals(intent.getAction())) {
                stopTunnel("موقوف");
                stopSelf();
                return START_NOT_STICKY;
            }
            Map<String, Object> cfg = defaultVpnConfig();
            try {
                String raw = intent == null ? null
                        : intent.getStringExtra("config");
                if (raw != null) {
                    cfg = opts(fromJson(new JSONObject(raw)));
                    Map<String, Object> merged = defaultVpnConfig();
                    merged.putAll(cfg);
                    cfg = merged;
                }
                establish(cfg);
            } catch (Throwable e) {
                vpnState = "خطأ";
                vpnError = String.valueOf(e.getMessage());
                persistVpn(this);
                notifyVpnChange();
                stopSelf();
                return START_NOT_STICKY;
            }
            return START_STICKY;
        }

        private void establish(Map<String, Object> cfg) throws Exception {
            stopTunnel(null);
            Builder builder = new Builder();
            builder.setSession(str(cfg.get("session")));
            builder.setMtu((int) num(cfg.get("mtu"), 1500));
            builder.addAddress(str(cfg.get("address")),
                    (int) num(cfg.get("prefix"), 32));
            for (Object route : listOf(cfg.get("routes"))) {
                String[] parts = str(route).split("/", -1);
                int prefix = parts.length > 1
                        ? Integer.parseInt(parts[1]) : 32;
                builder.addRoute(parts[0], prefix);
            }
            for (Object dns : listOf(cfg.get("dns"))) {
                builder.addDnsServer(str(dns));
            }
            List<Object> allowed = listOf(cfg.get("allowed"));
            List<Object> disallowed = listOf(cfg.get("disallowed"));
            try {
                if (!allowed.isEmpty()) {
                    for (Object app : allowed) {
                        builder.addAllowedApplication(str(app));
                    }
                } else if (!disallowed.isEmpty()) {
                    for (Object app : disallowed) {
                        builder.addDisallowedApplication(str(app));
                    }
                } else {
                    // الافتراضي الآمن: تطبيقك بس يدخل النفق المحلي
                    builder.addAllowedApplication(getPackageName());
                }
            } catch (PackageManager.NameNotFoundException e) {
                throw new IllegalStateException(
                        "تطبيق في قائمة VPN مش موجود: " + e.getMessage());
            }
            builder.setBlocking(bool(cfg.get("blocking"), false));
            tun = builder.establish();
            if (tun == null) {
                throw new IllegalStateException(
                        "النظام رفض إنشاء واجهة TUN (موافقة VPN "
                        + "مسحوبة أو VPN تاني شغال)");
            }
            vpnConfig = cfg;
            vpnState = "شغال";
            vpnError = "";
            vpnPackets = 0;
            vpnBytes = 0;
            running = true;
            persistVpn(this);
            notifyVpnChange();
            NotificationManager nm = notifications(this);
            if (nm != null) {
                nm.notify(NOTIFY_VPN, builder(this)
                        .setSmallIcon(android.R.drawable.ic_dialog_info)
                        .setContentTitle(str(cfg.get("session")))
                        .setContentText("VPN محلي شغال (حلقة محلية، "
                                + "من غير خادم)")
                        .setContentIntent(launchPending(this, NOTIFY_VPN))
                        .setOngoing(true)
                        .build());
            }
            final int mtu = (int) num(cfg.get("mtu"), 1500);
            final ParcelFileDescriptor fd = tun;
            reader = new Thread(new Runnable() {
                @Override public void run() {
                    byte[] buffer = new byte[Math.max(mtu, 4096)];
                    try (FileInputStream in = new FileInputStream(
                            fd.getFileDescriptor())) {
                        int read;
                        while (running
                                && (read = in.read(buffer)) >= 0) {
                            if (read == 0) continue;
                            // حلقة محلية: عدّ وإسقاط بس. مفيش خادم
                            // يتبعتله، ومفيش ادعاء نفق إنترنت.
                            vpnPackets++;
                            vpnBytes += read;
                            if (vpnPackets % 50 == 0) {
                                persistVpn(SahlVpnService.this);
                            }
                        }
                    } catch (Throwable ignored) {
                        // إغلاق TUN عند الإيقاف بيقطع القراءة — متوقع
                    }
                }
            }, "sahl-vpn-loopback");
            reader.setDaemon(true);
            reader.start();
        }

        private void stopTunnel(String newState) {
            running = false;
            if (tun != null) {
                try { tun.close(); } catch (Throwable ignored) {}
                tun = null;
            }
            NotificationManager nm = notifications(this);
            if (nm != null) nm.cancel(NOTIFY_VPN);
            if (newState != null) {
                vpnState = newState;
                persistVpn(this);
                notifyVpnChange();
            }
        }

        @Override public void onRevoke() {
            stopTunnel("مسحوب");
            stopSelf();
            super.onRevoke();
        }

        @Override public void onDestroy() {
            stopTunnel("موقوف");
            super.onDestroy();
        }
    }

    // ================= عمل محفوظ بعد موت العملية =================
    private static Object workCallback;

    private static String canonicalAction(String action) {
        if (action.equals("اشعار") || action.equals("إشعار")
                || action.equals("notify")) return "notify";
        if (action.equals("طلب_ويب") || action.equals("http_post")
                || action.equals("http")) return "http_post";
        if (action.equals("حفظ") || action.equals("save")) return "save";
        if (action.equals("نداء_ثنائي") || action.equals("binary_rpc")) {
            return "binary_rpc";
        }
        return null;
    }

    private static SharedPreferences workPrefs(Context c) {
        return c.getSharedPreferences("sahl_wave11_work",
                Context.MODE_PRIVATE);
    }

    private static JSONArray loadQueue(Context c) {
        try {
            return new JSONArray(workPrefs(c).getString("queue", "[]"));
        } catch (Exception e) {
            return new JSONArray();
        }
    }

    private static void saveQueue(Context c, JSONArray queue) {
        // تاريخ منتهي محدود: آخر 50 منجز/ميت/ملغي
        List<JSONObject> jobs = new ArrayList<>();
        for (int i = 0; i < queue.length(); i++) {
            JSONObject job = queue.optJSONObject(i);
            if (job != null) jobs.add(job);
        }
        int finished = 0;
        for (JSONObject job : jobs) {
            String s = job.optString("state");
            if (s.equals("done") || s.equals("dead")
                    || s.equals("canceled")) finished++;
        }
        JSONArray out = new JSONArray();
        int drop = Math.max(0, finished - 50);
        for (JSONObject job : jobs) {
            String s = job.optString("state");
            if (drop > 0 && (s.equals("done") || s.equals("dead")
                    || s.equals("canceled"))) {
                drop--;
                continue;
            }
            out.put(job);
        }
        // commit مش apply: العمل لازم يتحفظ قبل ما العملية تموت
        workPrefs(c).edit().putString("queue", out.toString()).commit();
    }

    private static Map<String, Object> workPublic(JSONObject job) {
        if (job == null) return null;
        return map(
                "اسم", job.optString("name"), "name", job.optString("name"),
                "معرف", job.optString("id"),
                "فعل", job.optString("action"),
                "action", job.optString("action"),
                "حالة", job.optString("state"),
                "state", job.optString("state"),
                "محاولات", (long) job.optInt("attempts"),
                "attempts", (long) job.optInt("attempts"),
                "أقصى_محاولات", (long) job.optInt("max_attempts", 3),
                "يشتغل_في", job.optLong("run_at") / 1000.0,
                "run_at", job.optLong("run_at") / 1000.0,
                "آخر_خطأ", job.optString("last_error"),
                "نتيجة", fromJson(job.opt("result")));
    }

    private static void checkHttpUrl(String url) {
        if (url == null || url.isEmpty()) {
            throw new RuntimeException("رابط العمل المحفوظ لازم نص");
        }
        if (url.startsWith("https://")) return;
        if (url.startsWith("http://localhost")
                || url.startsWith("http://127.0.0.1")
                || url.startsWith("http://10.0.2.2")) return;
        throw new RuntimeException(
                "http المكشوف مرفوض — https، أو http للحلقة "
                + "المحلية بس (localhost/127.0.0.1)");
    }

    /** عمل_محفوظ(اسم، فعل، بيانات، خيارات?) — بيتحفظ ويتجدول فوراً. */
    public static Object enqueueWork(Object... a) {
        Context c = context();
        if (c == null) {
            throw new RuntimeException(
                    "عمل_محفوظ محتاج تطبيق شغال عشان يتحفظ ويتجدول");
        }
        String name = str(a[0]).trim();
        if (name.isEmpty() || name.length() > 80) {
            throw new RuntimeException(
                    "اسم العمل المحفوظ لازم نص مش فاضي لحد 80 حرف");
        }
        String action = canonicalAction(str(a[1]));
        if (action == null) {
            throw new RuntimeException(
                    "فعل عمل محفوظ مش معروف «" + str(a[1]) + "» — "
                    + "المتاح: اشعار، طلب_ويب، حفظ، نداء_ثنائي "
                    + "(إجراءات معلنة بس، كود سهل مش بيشتغل بعد "
                    + "موت العملية)");
        }
        Map<String, Object> payload = a.length > 2 ? opts(a[2])
                : new LinkedHashMap<String, Object>();
        Map<String, Object> options = a.length > 3 ? opts(a[3])
                : new LinkedHashMap<String, Object>();
        double delay = num(opt(options, "تأخير_ثواني", "تأخير",
                "delay_seconds", "delay"), 0);
        if (delay < 0 || delay > 30.0 * 24 * 3600) {
            throw new RuntimeException(
                    "تأخير العمل المحفوظ من 0 لـ 30 يوم");
        }
        long maxAttempts = (long) num(opt(options, "محاولات",
                "max_attempts", "attempts"), 3);
        if (maxAttempts < 1 || maxAttempts > 10) {
            throw new RuntimeException(
                    "محاولات العمل المحفوظ رقم صحيح من 1 لـ 10");
        }
        double backoff = num(opt(options, "انتظار_إعادة",
                "backoff_seconds", "backoff"), 60);
        if (backoff < 1 || backoff > 86400) {
            throw new RuntimeException(
                    "انتظار إعادة العمل المحفوظ من ثانية ليوم");
        }
        boolean unique = bool(opt(options, "فريد", "unique"), true);
        // تحقق خاص بكل فعل قبل الحفظ
        if (action.equals("notify")
                && str(opt(payload, "عنوان", "title")).isEmpty()) {
            throw new RuntimeException(
                    "عمل محفوظ «اشعار» محتاج {عنوان، نص}");
        }
        if (action.equals("http_post")) {
            checkHttpUrl(str(opt(payload, "رابط", "url")));
        }
        if (action.equals("save")
                && str(opt(payload, "مفتاح", "key")).isEmpty()) {
            throw new RuntimeException(
                    "عمل محفوظ «حفظ» محتاج {مفتاح، قيمة}");
        }
        if (action.equals("binary_rpc")) {
            checkHttpUrl(str(opt(payload, "رابط", "url")));
            checkMethod(str(opt(payload, "طريقة", "method")));
            if (opt(payload, "مخطط_طلب", "request_schema") == null
                    || opt(payload, "مخطط_رد", "response_schema")
                            == null) {
                throw new RuntimeException(
                        "عمل محفوظ «نداء_ثنائي» محتاج مخطط_طلب "
                        + "ومخطط_رد وطلب ورابط وطريقة");
            }
        }
        JSONObject payloadJson = (JSONObject) toJson(payload);
        if (payloadJson.toString().getBytes(StandardCharsets.UTF_8).length
                > 64 * 1024) {
            throw new RuntimeException(
                    "بيانات العمل المحفوظ أكبر من 64KB (حد التخزين "
                    + "والجدولة) — ابعت مرجع مش البيانات كلها");
        }
        long now = System.currentTimeMillis();
        JSONObject job = new JSONObject();
        try {
            job.put("id", Long.toHexString(now)
                    + Integer.toHexString(name.hashCode()));
            job.put("name", name);
            job.put("action", action);
            job.put("payload", payloadJson);
            job.put("state", "pending");
            job.put("attempts", 0);
            job.put("max_attempts", maxAttempts);
            job.put("backoff_seconds", backoff);
            job.put("created_at", now);
            job.put("run_at", now + (long) (delay * 1000));
            job.put("last_error", "");
        } catch (Exception e) {
            throw new RuntimeException(String.valueOf(e.getMessage()));
        }
        synchronized (WORK_LOCK) {
            JSONArray queue = loadQueue(c);
            JSONArray out = new JSONArray();
            for (int i = 0; i < queue.length(); i++) {
                JSONObject old = queue.optJSONObject(i);
                if (old == null) continue;
                if (unique && old.optString("name").equals(name)
                        && (old.optString("state").equals("pending")
                            || old.optString("state").equals("running"))) {
                    continue;  // فريد: الجديد بيحل محل المنتظر
                }
                out.put(old);
            }
            out.put(job);
            saveQueue(c, out);
        }
        scheduleWork(c);
        return workPublic(job);
    }

    public static Object listWork(Object... a) {
        Context c = context();
        List<Object> out = new ArrayList<>();
        if (c == null) return out;
        String wanted = a.length > 0 ? str(a[0]) : "";
        if (wanted.equals("منتظر")) wanted = "pending";
        if (wanted.equals("شغال")) wanted = "running";
        if (wanted.equals("ناجح")) wanted = "done";
        if (wanted.equals("فاشل")) wanted = "dead";
        if (wanted.equals("ملغي")) wanted = "canceled";
        synchronized (WORK_LOCK) {
            JSONArray queue = loadQueue(c);
            for (int i = 0; i < queue.length(); i++) {
                JSONObject job = queue.optJSONObject(i);
                if (job == null) continue;
                if (!wanted.isEmpty()
                        && !job.optString("state").equals(wanted)) continue;
                out.add(workPublic(job));
            }
        }
        return out;
    }

    public static Object cancelWork(Object... a) {
        Context c = context();
        if (c == null) return false;
        String name = str(a[0]);
        boolean hit = false;
        synchronized (WORK_LOCK) {
            JSONArray queue = loadQueue(c);
            for (int i = 0; i < queue.length(); i++) {
                JSONObject job = queue.optJSONObject(i);
                if (job != null && job.optString("name").equals(name)
                        && job.optString("state").equals("pending")) {
                    try { job.put("state", "canceled"); }
                    catch (Exception ignored) {}
                    hit = true;
                }
            }
            saveQueue(c, queue);
        }
        scheduleWork(c);
        return hit;
    }

    public static Object workStatus(Object... a) {
        Context c = context();
        if (c == null) return null;
        String name = str(a[0]);
        synchronized (WORK_LOCK) {
            JSONArray queue = loadQueue(c);
            for (int i = queue.length() - 1; i >= 0; i--) {
                JSONObject job = queue.optJSONObject(i);
                if (job != null && job.optString("name").equals(name)) {
                    return workPublic(job);
                }
            }
        }
        return null;
    }

    public static Object onWorkDone(Object... a) {
        workCallback = a.length > 0 ? a[0] : null;
        return true;
    }

    /** جدولة JobScheduler مثبتة لأقرب عمل منتظر (بتعيش بعد الموت
     *  وإعادة التشغيل على قد ما أندرويد يسمح — قيود البطارية ممكن
     *  تأخر التنفيذ عن run_at). */
    static void scheduleWork(Context c) {
        if (c == null) return;
        JobScheduler scheduler = (JobScheduler)
                c.getSystemService(Context.JOB_SCHEDULER_SERVICE);
        if (scheduler == null) return;
        long next = Long.MAX_VALUE;
        synchronized (WORK_LOCK) {
            JSONArray queue = loadQueue(c);
            for (int i = 0; i < queue.length(); i++) {
                JSONObject job = queue.optJSONObject(i);
                if (job != null
                        && job.optString("state").equals("pending")) {
                    next = Math.min(next, job.optLong("run_at"));
                }
            }
        }
        if (next == Long.MAX_VALUE) {
            scheduler.cancel(JOB_ID);
            return;
        }
        long latency = Math.max(0, next - System.currentTimeMillis());
        JobInfo info = new JobInfo.Builder(JOB_ID, new ComponentName(
                c, SahlWorkJobService.class))
                .setPersisted(true)
                .setMinimumLatency(latency)
                .setBackoffCriteria(60_000, JobInfo.BACKOFF_POLICY_EXPONENTIAL)
                .build();
        scheduler.schedule(info);
    }

    private static Object executeAction(Context c, JSONObject job)
            throws Exception {
        String action = job.optString("action");
        Map<String, Object> payload = opts(
                fromJson(job.optJSONObject("payload")));
        if (action.equals("notify")) {
            String title = str(opt(payload, "عنوان", "title"));
            String body = str(opt(payload, "نص", "body"));
            NotificationManager nm = notifications(c);
            if (nm != null) {
                int id = 7800 + Math.abs(
                        job.optString("name").hashCode() % 1000);
                nm.notify(id, builder(c)
                        .setSmallIcon(android.R.drawable.ic_dialog_info)
                        .setContentTitle(title)
                        .setContentText(body)
                        .setStyle(new Notification.BigTextStyle()
                                .bigText(body))
                        .setContentIntent(launchPending(c, id))
                        .setAutoCancel(true)
                        .build());
            }
            return map("notified", title);
        }
        if (action.equals("save")) {
            String key = str(opt(payload, "مفتاح", "key"));
            Object value = opt(payload, "قيمة", "value");
            c.getSharedPreferences("sahl_wave11_kv", Context.MODE_PRIVATE)
                    .edit().putString(key,
                            String.valueOf(toJson(value))).commit();
            return map("saved", key);
        }
        if (action.equals("http_post")) {
            String url = str(opt(payload, "رابط", "url"));
            checkHttpUrl(url);
            Object body = opt(payload, "جسم", "body");
            byte[] raw = body instanceof String
                    ? str(body).getBytes(StandardCharsets.UTF_8)
                    : String.valueOf(toJson(body == null
                            ? new LinkedHashMap<String, Object>() : body))
                            .getBytes(StandardCharsets.UTF_8);
            HttpURLConnection conn = (HttpURLConnection)
                    new URL(url).openConnection();
            conn.setRequestMethod("POST");
            conn.setConnectTimeout(15_000);
            conn.setReadTimeout(15_000);
            conn.setDoOutput(true);
            conn.setRequestProperty("Content-Type", str(opt(payload,
                    "نوع_محتوى", "content_type")) .isEmpty()
                    ? "application/json"
                    : str(opt(payload, "نوع_محتوى", "content_type")));
            Map<String, Object> headers = opts(
                    opt(payload, "ترويسات", "headers"));
            for (Map.Entry<String, Object> e : headers.entrySet()) {
                conn.setRequestProperty(e.getKey(), str(e.getValue()));
            }
            try (OutputStream os = conn.getOutputStream()) {
                os.write(raw);
            }
            int code = conn.getResponseCode();
            InputStream in = code >= 400 ? conn.getErrorStream()
                    : conn.getInputStream();
            int bytes = 0;
            if (in != null) {
                byte[] buf = new byte[8192];
                int read;
                while ((read = in.read(buf)) >= 0 && bytes < 65536) {
                    bytes += read;
                }
                in.close();
            }
            conn.disconnect();
            if (code < 200 || code >= 300) {
                throw new RuntimeException(
                        "طلب ويب العمل المحفوظ رجع HTTP " + code);
            }
            return map("status", (long) code, "bytes", (long) bytes);
        }
        if (action.equals("binary_rpc")) {
            return doBinaryRpc(
                    str(opt(payload, "رابط", "url")),
                    str(opt(payload, "طريقة", "method")),
                    opt(payload, "مخطط_طلب", "request_schema"),
                    opt(payload, "طلب", "request"),
                    opt(payload, "مخطط_رد", "response_schema"),
                    null);
        }
        throw new RuntimeException("فعل عمل محفوظ مش معروف: " + action);
    }

    /** تنفيذ المستحق (من JobService أو يدوياً). على الأقل مرة
     *  واحدة: عمل اتقتلت عمليته وهو شغال بيسترد بعد إيجار 10 دقائق. */
    static List<Object> executeDueWork(Context c) {
        List<Object> results = new ArrayList<>();
        long now = System.currentTimeMillis();
        List<JSONObject> due = new ArrayList<>();
        synchronized (WORK_LOCK) {
            JSONArray queue = loadQueue(c);
            for (int i = 0; i < queue.length(); i++) {
                JSONObject job = queue.optJSONObject(i);
                if (job == null) continue;
                boolean isDue = (job.optString("state").equals("pending")
                        && job.optLong("run_at") <= now)
                        || (job.optString("state").equals("running")
                            && job.optLong("claimed_at")
                                    + 600_000 <= now);
                if (isDue) {
                    try {
                        job.put("state", "running");
                        job.put("claimed_at", now);
                    } catch (Exception ignored) {}
                    due.add(job);
                }
            }
            if (!due.isEmpty()) saveQueue(c, queue);
        }
        for (JSONObject job : due) {
            String id = job.optString("id");
            try {
                Object result = executeAction(c, job);
                synchronized (WORK_LOCK) {
                    JSONArray queue = loadQueue(c);
                    for (int i = 0; i < queue.length(); i++) {
                        JSONObject item = queue.optJSONObject(i);
                        if (item != null
                                && item.optString("id").equals(id)) {
                            item.put("attempts",
                                    item.optInt("attempts") + 1);
                            item.put("state", "done");
                            item.put("finished_at",
                                    System.currentTimeMillis());
                            item.put("result", toJson(result));
                        }
                    }
                    saveQueue(c, queue);
                }
                results.add(map("اسم", job.optString("name"),
                        "name", job.optString("name"),
                        "ناجح", true, "ok", true, "state", "done",
                        "نتيجة", result));
            } catch (Throwable e) {
                String state = "pending";
                int attempts = job.optInt("attempts") + 1;
                synchronized (WORK_LOCK) {
                    JSONArray queue = loadQueue(c);
                    for (int i = 0; i < queue.length(); i++) {
                        JSONObject item = queue.optJSONObject(i);
                        if (item != null
                                && item.optString("id").equals(id)) {
                          try {
                            item.put("attempts", attempts);
                            item.put("last_error",
                                    e.getClass().getSimpleName()
                                    + ": " + e.getMessage());
                            if (attempts >= item.optInt(
                                    "max_attempts", 3)) {
                                item.put("state", "dead");
                                state = "dead";
                            } else {
                                item.put("state", "pending");
                                double wait = Math.min(
                                        item.optDouble(
                                                "backoff_seconds", 60)
                                        * Math.pow(2, attempts - 1),
                                        6 * 3600);
                                item.put("run_at", System.currentTimeMillis()
                                        + (long) (wait * 1000));
                            }
                          } catch (Exception ignored) {}
                        }
                    }
                    saveQueue(c, queue);
                }
                results.add(map("اسم", job.optString("name"),
                        "name", job.optString("name"),
                        "ناجح", false, "ok", false, "state", state,
                        "خطأ", String.valueOf(e.getMessage())));
            }
        }
        scheduleWork(c);
        if (!results.isEmpty()) deliver(workCallback, results);
        return results;
    }

    /** نفذ_اعمال_مستحقة(): تنفيذ يدوي فوري (خيط خلفي + انتظار). */
    public static Object runDueWork(Object... a) {
        final Context c = context();
        if (c == null) return new ArrayList<Object>();
        final List<Object> holder = new ArrayList<>();
        Thread worker = new Thread(new Runnable() {
            @Override public void run() {
                holder.addAll(executeDueWork(c));
            }
        }, "sahl-work-manual");
        worker.start();
        try { worker.join(60_000); }
        catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        return holder;
    }

    public static final class SahlWorkJobService extends JobService {
        @Override public boolean onStartJob(final JobParameters params) {
            final Context app = getApplicationContext();
            new Thread(new Runnable() {
                @Override public void run() {
                    try { executeDueWork(app); }
                    catch (Throwable ignored) {}
                    // الجدولة الجاية اتعملت جوه executeDueWork
                    jobFinished(params, false);
                }
            }, "sahl-work-job").start();
            return true;  // شغل غير متزامن على خيط
        }

        @Override public boolean onStopJob(JobParameters params) {
            // النظام وقفنا (بطارية/قيود): العمل الشغال بيسترد
            // بالإيجار، والجدولة بتتعاد
            scheduleWork(getApplicationContext());
            return true;
        }
    }

    public static final class BootReceiver extends BroadcastReceiver {
        @Override public void onReceive(Context context, Intent intent) {
            // JobScheduler المثبت بيعيش بعد إعادة التشغيل لوحده،
            // وده تأكيد إضافي بعد الإقلاع/تحديث التطبيق
            scheduleWork(context.getApplicationContext());
        }
    }

    // ================= فوترة Play (جسر انعكاسي) =================
    // المكتبة مش مربوطة افتراضياً (حجم واعتماد Play): لو ضفت
    // com.android.billingclient:billing كتبعية Maven، الجسر ده
    // بيشتغل معاها بالانعكاس. من غيرها، أو من غير منتجات Play
    // Console وتطبيق موقع منشور، الشراء بيرجع حالة صريحة.

    private static Object billingClient;
    private static volatile boolean billingConnected = false;
    private static final Map<String, Object> productDetailsCache =
            new ConcurrentHashMap<>();
    private static final Map<String, String> productPriceCache =
            new ConcurrentHashMap<>();
    private static String pendingPurchaseId;
    private static Object pendingPurchaseCallback;

    private static boolean billingLibraryPresent() {
        try {
            Class.forName("com.android.billingclient.api.BillingClient");
            return true;
        } catch (Throwable e) {
            return false;
        }
    }

    private static SharedPreferences billingPrefs(Context c) {
        return c.getSharedPreferences("sahl_wave11_billing",
                Context.MODE_PRIVATE);
    }

    private static Map<String, Object> loadCatalog(Context c) {
        if (c == null) return new LinkedHashMap<>();
        try {
            return opts(fromJson(new JSONObject(billingPrefs(c)
                    .getString("catalog", "{}"))));
        } catch (Exception e) {
            return new LinkedHashMap<>();
        }
    }

    private static Map<String, Object> loadPurchases(Context c) {
        if (c == null) return new LinkedHashMap<>();
        try {
            return opts(fromJson(new JSONObject(billingPrefs(c)
                    .getString("purchases", "{}"))));
        } catch (Exception e) {
            return new LinkedHashMap<>();
        }
    }

    private static void saveBilling(Context c, String key,
            Map<String, Object> value) {
        if (c == null) return;
        billingPrefs(c).edit().putString(key,
                new JSONObject((Map<?, ?>) toJson(value)).toString())
                .commit();
    }

    private static Map<String, Object> billingUnavailable(
            String action, String productId) {
        return map("ناجح", false, "ok", false, "action", action,
                "معرف", productId, "id", productId,
                "سبب", billingLibraryPresent()
                        ? "يحتاج_منتجات_بلاي" : "مكتبة_مش_مربوطة",
                "reason", billingLibraryPresent()
                        ? "needs_play_products" : "library_not_linked",
                "خطأ", "الشراء الحقيقي محتاج مكتبة Play Billing "
                        + "مربوطة كتبعية (com.android.billingclient:"
                        + "billing) ومنتجات معرفة في Play Console "
                        + "وتطبيق موقع منشور ولو على مسار اختبار — "
                        + "مفيش شراء متفبرك",
                "error", "needs Play Billing library, Play Console "
                        + "products and a signed published app");
    }

    private static Map<String, Object> purchasePublic(String productId,
            Map<String, Object> catalog, Map<String, Object> purchases) {
        Map<String, Object> entry = opts(catalog.get(productId));
        Map<String, Object> record = opts(purchases.get(productId));
        String state = record.isEmpty() ? "none"
                : str(record.get("state"));
        boolean entitled = state.equals("purchased")
                && !bool(record.get("consumed"), false);
        boolean ack = bool(record.get("acknowledged"), false);
        String token = str(record.get("token"));
        String hint = "";
        if (!token.isEmpty()) {
            try {
                byte[] digest = MessageDigest.getInstance("SHA-256")
                        .digest(token.getBytes(StandardCharsets.UTF_8));
                StringBuilder sb = new StringBuilder();
                for (int i = 0; i < 6 && i < digest.length; i++) {
                    sb.append(String.format("%02x", digest[i]));
                }
                hint = sb.toString();
            } catch (Exception ignored) {}
        }
        return map("معرف", productId, "id", productId,
                "نوع", entry.get("type"), "type", entry.get("type"),
                "عنوان", entry.get("title"),
                "حالة", state, "state", state,
                "مستحق", entitled, "entitled", entitled,
                "مقر", ack, "acknowledged", ack,
                "يحتاج_إقرار", entitled && !ack,
                "needs_acknowledge", entitled && !ack,
                "بصمة_رمز", hint,
                "سعر", productPriceCache.containsKey(productId)
                        ? productPriceCache.get(productId)
                        : entry.get("declared_price"),
                "مصدر_السعر", productPriceCache.containsKey(productId)
                        ? "play" : "محلي_للعرض_بس");
    }

    /** عرف_منتجات_متجر([{معرف، نوع، عنوان}...]) */
    public static Object defineProducts(Object... a) {
        Context c = context();
        List<Object> items = listOf(a.length > 0 ? a[0] : null);
        if (items.isEmpty()) {
            throw new RuntimeException(
                    "كتالوج منتجات المتجر لازم قائمة مش فاضية: "
                    + "[{\"معرف\": \"pro_monthly\", \"نوع\": "
                    + "\"اشتراك\", \"عنوان\": \"برو شهري\"}]");
        }
        Map<String, Object> catalog = new LinkedHashMap<>();
        for (Object item : items) {
            Map<String, Object> o = opts(item);
            String pid = str(opt(o, "معرف", "id", "product_id"));
            if (!pid.matches("[a-z0-9][a-z0-9._-]{0,127}")) {
                throw new RuntimeException(
                        "معرف منتج Play مش سليم «" + pid + "» — حروف "
                        + "إنجليزية صغيرة وأرقام و._- بس، ولازم يطابق "
                        + "معرف Play Console بالحرف");
            }
            if (catalog.containsKey(pid)) {
                throw new RuntimeException(
                        "معرف المنتج مكرر في الكتالوج: " + pid);
            }
            String rawType = str(opt(o, "نوع", "type"));
            String type = rawType.equals("اشتراك")
                    || rawType.equals("subs")
                    || rawType.equals("subscription") ? "subs" : "inapp";
            if (!rawType.isEmpty() && !rawType.equals("منتج")
                    && !rawType.equals("inapp")
                    && !type.equals("subs")) {
                throw new RuntimeException(
                        "نوع منتج «" + pid + "» مش معروف «" + rawType
                        + "» — منتج أو اشتراك");
            }
            String title = str(opt(o, "عنوان", "title")).trim();
            if (title.isEmpty()) {
                throw new RuntimeException(
                        "منتج «" + pid + "» محتاج عنوان");
            }
            catalog.put(pid, map("id", pid, "type", type,
                    "title", title,
                    "description", str(opt(o, "وصف", "description")),
                    "declared_price", str(opt(o, "سعر", "price"))));
        }
        saveBilling(c, "catalog", catalog);
        if (billingLibraryPresent() && c != null) {
            connectBilling(c, null);
        }
        return billingProducts();
    }

    public static Object billingProducts(Object... a) {
        Context c = context();
        Map<String, Object> catalog = loadCatalog(c);
        Map<String, Object> purchases = loadPurchases(c);
        List<Object> out = new ArrayList<>();
        for (String pid : catalog.keySet()) {
            out.add(purchasePublic(pid, catalog, purchases));
        }
        return out;
    }

    public static Object billingStatus(Object... a) {
        Context c = context();
        return map("مكتبة_موجودة", billingLibraryPresent(),
                "library_present", billingLibraryPresent(),
                "متصل", billingConnected,
                "connected", billingConnected,
                "منتجات", (long) loadCatalog(c).size(),
                "products", (long) loadCatalog(c).size(),
                "بيئة", "apk", "environment", "apk",
                "ملحوظة", "الشراء الحقيقي محتاج مكتبة Play Billing "
                        + "مربوطة ومنتجات Play Console وتطبيق موقع "
                        + "منشور ولو على مسار اختبار");
    }

    public static Object purchaseState(Object... a) {
        Context c = context();
        String pid = str(a[0]);
        Map<String, Object> catalog = loadCatalog(c);
        if (!catalog.isEmpty() && !catalog.containsKey(pid)) {
            throw new RuntimeException("منتج مش في الكتالوج: " + pid);
        }
        return purchasePublic(pid, catalog, loadPurchases(c));
    }

    public static Object billingPurchases(Object... a) {
        return billingProducts();
    }

    public static Object billingPurchase(Object... a) {
        String pid = str(a[0]);
        Object fn = a.length > 1 && a[1] instanceof SahlRT.SahlFn
                ? a[1] : null;
        Context c = context();
        Map<String, Object> catalog = loadCatalog(c);
        if (!catalog.isEmpty() && !catalog.containsKey(pid)) {
            throw new RuntimeException(
                    "منتج مش في الكتالوج: " + pid + " — عرفه الأول بـ"
                    + "«عرف_منتجات_متجر» وبنفس معرف Play Console");
        }
        if (!billingLibraryPresent() || activity() == null) {
            Map<String, Object> result =
                    billingUnavailable("purchase", pid);
            deliver(fn, result);
            return result;
        }
        pendingPurchaseId = pid;
        pendingPurchaseCallback = fn;
        connectBilling(c, new Runnable() {
            @Override public void run() { launchPurchase(pid); }
        });
        return map("ناجح", false, "ok", false, "action", "purchase",
                "معرف", pid, "id", pid, "حالة", "جار_البدء",
                "state", "starting",
                "ملحوظة", "النتيجة النهائية في دالة الرد وحالة_شراء");
    }

    public static Object billingAcknowledge(Object... a) {
        return ackOrConsume(str(a[0]),
                a.length > 1 && a[1] instanceof SahlRT.SahlFn
                        ? a[1] : null, false);
    }

    public static Object billingConsume(Object... a) {
        return ackOrConsume(str(a[0]),
                a.length > 1 && a[1] instanceof SahlRT.SahlFn
                        ? a[1] : null, true);
    }

    private static Object ackOrConsume(String pid, Object fn,
            boolean consume) {
        Context c = context();
        String action = consume ? "consume" : "acknowledge";
        Map<String, Object> record = opts(loadPurchases(c).get(pid));
        String token = str(record.get("token"));
        if (!billingLibraryPresent() || token.isEmpty()
                || billingClient == null) {
            Map<String, Object> result = billingUnavailable(action, pid);
            if (billingLibraryPresent() && token.isEmpty()) {
                result.put("خطأ", "مفيش عملية شراء مسجلة للمنتج "
                        + pid + " عشان تتقر/تستهلك");
            }
            deliver(fn, result);
            return result;
        }
        try {
            String base = "com.android.billingclient.api.";
            Class<?> paramsClass = Class.forName(base
                    + (consume ? "ConsumeParams"
                               : "AcknowledgePurchaseParams"));
            Object builder = callStatic(paramsClass, "newBuilder");
            builder = call(builder, "setPurchaseToken", token);
            Object params = call(builder, "build");
            Class<?> listenerClass = Class.forName(base + (consume
                    ? "ConsumeResponseListener"
                    : "AcknowledgePurchaseResponseListener"));
            Object listener = Proxy.newProxyInstance(
                    SahlWave11Android.class.getClassLoader(),
                    new Class<?>[]{listenerClass},
                    new InvocationHandler() {
                        @Override public Object invoke(Object proxy,
                                Method method, Object[] args) {
                            if (method.getName().startsWith("on")) {
                                int code = billingResultCode(
                                        args != null && args.length > 0
                                                ? args[0] : null);
                                if (code == 0) {
                                    updatePurchaseRecord(pid,
                                            consume ? "consumed"
                                                    : null,
                                            true, consume, null);
                                }
                                deliver(fn, map(
                                        "ناجح", code == 0,
                                        "ok", code == 0,
                                        "action", action,
                                        "معرف", pid, "id", pid,
                                        "كود", (long) code));
                            }
                            return null;
                        }
                    });
            call(billingClient, consume ? "consumeAsync"
                    : "acknowledgePurchase", params, listener);
            return map("ناجح", false, "ok", false, "action", action,
                    "حالة", "جار", "state", "pending_callback");
        } catch (Throwable e) {
            Map<String, Object> result = billingUnavailable(action, pid);
            result.put("خطأ", "جسر Play Billing فشل: " + e.getMessage());
            deliver(fn, result);
            return result;
        }
    }

    private static void updatePurchaseRecord(String pid, String state,
            boolean acknowledged, boolean consumed, String token) {
        Context c = context();
        if (c == null) return;
        synchronized (WORK_LOCK) {
            Map<String, Object> purchases = loadPurchases(c);
            Map<String, Object> record = opts(purchases.get(pid));
            if (state != null) record.put("state", state);
            if (acknowledged) record.put("acknowledged", true);
            if (consumed) {
                record.put("consumed", true);
                record.put("acknowledged", true);
            }
            if (token != null && !token.isEmpty()) {
                record.put("token", token);
            }
            record.put("updated_at", System.currentTimeMillis());
            purchases.put(pid, record);
            saveBilling(c, "purchases", purchases);
        }
    }

    // -- انعكاس مكتبة Play Billing --
    private static Object callStatic(Class<?> cls, String name,
            Object... args) throws Exception {
        Method m = findMethod(cls, name, args);
        return m.invoke(null, args);
    }

    private static Object call(Object target, String name,
            Object... args) throws Exception {
        Method m = findMethod(target.getClass(), name, args);
        return m.invoke(target, args);
    }

    private static Method findMethod(Class<?> cls, String name,
            Object[] args) throws Exception {
        for (Method m : cls.getMethods()) {
            if (!m.getName().equals(name)
                    || m.getParameterCount() != args.length) continue;
            Class<?>[] types = m.getParameterTypes();
            boolean ok = true;
            for (int i = 0; i < args.length; i++) {
                if (args[i] != null
                        && !wrap(types[i]).isAssignableFrom(
                                args[i].getClass())) {
                    ok = false;
                    break;
                }
            }
            if (ok) return m;
        }
        throw new NoSuchMethodException(cls.getName() + "." + name);
    }

    private static Class<?> wrap(Class<?> type) {
        if (!type.isPrimitive()) return type;
        if (type == boolean.class) return Boolean.class;
        if (type == int.class) return Integer.class;
        if (type == long.class) return Long.class;
        if (type == double.class) return Double.class;
        if (type == float.class) return Float.class;
        return type;
    }

    private static int billingResultCode(Object result) {
        if (result == null) return -1;
        try {
            Object code = call(result, "getResponseCode");
            return code instanceof Number
                    ? ((Number) code).intValue() : -1;
        } catch (Throwable e) {
            return -1;
        }
    }

    private static void connectBilling(final Context c,
            final Runnable afterConnect) {
        if (c == null || !billingLibraryPresent()) return;
        try {
            if (billingClient != null && billingConnected) {
                queryProductDetails(c);
                queryPurchases(c);
                if (afterConnect != null) afterConnect.run();
                return;
            }
            String base = "com.android.billingclient.api.";
            Class<?> clientClass = Class.forName(base + "BillingClient");
            Class<?> listenerClass = Class.forName(
                    base + "PurchasesUpdatedListener");
            Object purchasesListener = Proxy.newProxyInstance(
                    SahlWave11Android.class.getClassLoader(),
                    new Class<?>[]{listenerClass},
                    new InvocationHandler() {
                        @Override public Object invoke(Object proxy,
                                Method method, Object[] args) {
                            if (method.getName()
                                    .equals("onPurchasesUpdated")
                                    && args != null && args.length > 1) {
                                int code = billingResultCode(args[0]);
                                if (code == 0 && args[1] instanceof List) {
                                    for (Object purchase
                                            : (List<?>) args[1]) {
                                        recordPurchase(purchase);
                                    }
                                }
                                Object fn = pendingPurchaseCallback;
                                String pid = pendingPurchaseId;
                                pendingPurchaseCallback = null;
                                pendingPurchaseId = null;
                                if (fn != null && pid != null) {
                                    Map<String, Object> state =
                                            opts(purchaseState(pid));
                                    state.put("ناجح", code == 0);
                                    state.put("ok", code == 0);
                                    state.put("كود", (long) code);
                                    deliver(fn, state);
                                }
                            }
                            return null;
                        }
                    });
            Object builder = callStatic(clientClass, "newBuilder", c);
            builder = call(builder, "setListener", purchasesListener);
            try {
                builder = call(builder, "enablePendingPurchases");
            } catch (Throwable noArgRemoved) {
                // مكتبة 7+: PendingPurchasesParams صريح
                Class<?> paramsClass = Class.forName(
                        base + "PendingPurchasesParams");
                Object paramsBuilder = callStatic(paramsClass,
                        "newBuilder");
                try {
                    paramsBuilder = call(paramsBuilder,
                            "enableOneTimeProducts");
                } catch (Throwable ignored) {}
                try {
                    paramsBuilder = call(paramsBuilder,
                            "enablePrepaidPlans");
                } catch (Throwable ignored) {}
                builder = call(builder, "enablePendingPurchases",
                        call(paramsBuilder, "build"));
            }
            billingClient = call(builder, "build");
            Class<?> stateListenerClass = Class.forName(
                    base + "BillingClientStateListener");
            Object stateListener = Proxy.newProxyInstance(
                    SahlWave11Android.class.getClassLoader(),
                    new Class<?>[]{stateListenerClass},
                    new InvocationHandler() {
                        @Override public Object invoke(Object proxy,
                                Method method, Object[] args) {
                            if (method.getName()
                                    .equals("onBillingSetupFinished")) {
                                int code = billingResultCode(
                                        args != null && args.length > 0
                                                ? args[0] : null);
                                billingConnected = code == 0;
                                if (billingConnected) {
                                    queryProductDetails(c);
                                    queryPurchases(c);
                                    if (afterConnect != null) {
                                        // إمهال قصير لوصول تفاصيل
                                        // المنتج قبل إطلاق الشراء
                                        new Handler(Looper.getMainLooper())
                                                .postDelayed(afterConnect,
                                                        800);
                                    }
                                }
                            } else if (method.getName().equals(
                                    "onBillingServiceDisconnected")) {
                                billingConnected = false;
                            }
                            return null;
                        }
                    });
            call(billingClient, "startConnection", stateListener);
        } catch (Throwable e) {
            billingConnected = false;
        }
    }

    private static void queryProductDetails(final Context c) {
        try {
            String base = "com.android.billingclient.api.";
            Map<String, Object> catalog = loadCatalog(c);
            if (catalog.isEmpty() || billingClient == null) return;
            Class<?> productClass = Class.forName(
                    base + "QueryProductDetailsParams$Product");
            List<Object> products = new ArrayList<>();
            for (Map.Entry<String, Object> e : catalog.entrySet()) {
                Map<String, Object> entry = opts(e.getValue());
                Object b = callStatic(productClass, "newBuilder");
                b = call(b, "setProductId", e.getKey());
                b = call(b, "setProductType",
                        str(entry.get("type")).isEmpty()
                                ? "inapp" : str(entry.get("type")));
                products.add(call(b, "build"));
            }
            Class<?> paramsClass = Class.forName(
                    base + "QueryProductDetailsParams");
            Object paramsBuilder = callStatic(paramsClass, "newBuilder");
            paramsBuilder = call(paramsBuilder, "setProductList",
                    products);
            Object params = call(paramsBuilder, "build");
            Class<?> listenerClass = Class.forName(
                    base + "ProductDetailsResponseListener");
            Object listener = Proxy.newProxyInstance(
                    SahlWave11Android.class.getClassLoader(),
                    new Class<?>[]{listenerClass},
                    new InvocationHandler() {
                        @Override public Object invoke(Object proxy,
                                Method method, Object[] args) {
                            if (method.getName().startsWith("on")
                                    && args != null && args.length > 1) {
                                Object details = args[1];
                                if (!(details instanceof List)) {
                                    try {
                                        details = call(details,
                                                "getProductDetailsList");
                                    } catch (Throwable ignored) {}
                                }
                                if (details instanceof List) {
                                    for (Object pd : (List<?>) details) {
                                        cacheProductDetails(pd);
                                    }
                                }
                            }
                            return null;
                        }
                    });
            call(billingClient, "queryProductDetailsAsync", params,
                    listener);
        } catch (Throwable ignored) {}
    }

    private static void cacheProductDetails(Object details) {
        try {
            String pid = str(call(details, "getProductId"));
            productDetailsCache.put(pid, details);
            String price = "";
            try {
                Object offer = call(details,
                        "getOneTimePurchaseOfferDetails");
                if (offer != null) {
                    price = str(call(offer, "getFormattedPrice"));
                }
            } catch (Throwable ignored) {}
            if (price.isEmpty()) {
                try {
                    Object offers = call(details,
                            "getSubscriptionOfferDetails");
                    if (offers instanceof List
                            && !((List<?>) offers).isEmpty()) {
                        Object phases = call(((List<?>) offers).get(0),
                                "getPricingPhases");
                        Object phaseList = call(phases,
                                "getPricingPhaseList");
                        if (phaseList instanceof List
                                && !((List<?>) phaseList).isEmpty()) {
                            price = str(call(
                                    ((List<?>) phaseList).get(0),
                                    "getFormattedPrice"));
                        }
                    }
                } catch (Throwable ignored) {}
            }
            if (!price.isEmpty()) productPriceCache.put(pid, price);
        } catch (Throwable ignored) {}
    }

    private static void queryPurchases(final Context c) {
        if (billingClient == null) return;
        for (final String type : new String[]{"inapp", "subs"}) {
            try {
                String base = "com.android.billingclient.api.";
                Class<?> paramsClass = Class.forName(
                        base + "QueryPurchasesParams");
                Object b = callStatic(paramsClass, "newBuilder");
                b = call(b, "setProductType", type);
                Object params = call(b, "build");
                Class<?> listenerClass = Class.forName(
                        base + "PurchasesResponseListener");
                Object listener = Proxy.newProxyInstance(
                        SahlWave11Android.class.getClassLoader(),
                        new Class<?>[]{listenerClass},
                        new InvocationHandler() {
                            @Override public Object invoke(Object proxy,
                                    Method method, Object[] args) {
                                if (method.getName().startsWith("on")
                                        && args != null
                                        && args.length > 1
                                        && args[1] instanceof List) {
                                    for (Object purchase
                                            : (List<?>) args[1]) {
                                        recordPurchase(purchase);
                                    }
                                }
                                return null;
                            }
                        });
                call(billingClient, "queryPurchasesAsync", params,
                        listener);
            } catch (Throwable ignored) {}
        }
    }

    private static void recordPurchase(Object purchase) {
        try {
            Object products = call(purchase, "getProducts");
            int stateCode = ((Number) call(purchase,
                    "getPurchaseState")).intValue();
            String state = stateCode == 1 ? "purchased"
                    : stateCode == 2 ? "pending" : "canceled";
            boolean ack = Boolean.TRUE.equals(
                    call(purchase, "isAcknowledged"));
            String token = str(call(purchase, "getPurchaseToken"));
            if (products instanceof List) {
                for (Object pid : (List<?>) products) {
                    updatePurchaseRecord(str(pid), state, ack, false,
                            token);
                }
            }
        } catch (Throwable ignored) {}
    }

    private static void launchPurchase(String pid) {
        Activity act = activity();
        Object details = productDetailsCache.get(pid);
        if (act == null || billingClient == null || details == null) {
            Object fn = pendingPurchaseCallback;
            pendingPurchaseCallback = null;
            pendingPurchaseId = null;
            Map<String, Object> result =
                    billingUnavailable("purchase", pid);
            result.put("خطأ", "تفاصيل المنتج " + pid + " ماوصلتش من "
                    + "Play — اتأكد إن المنتج معرف في Play Console "
                    + "والتطبيق موقع منشور ولو على مسار اختبار، "
                    + "وحاول تاني");
            deliver(fn, result);
            return;
        }
        try {
            String base = "com.android.billingclient.api.";
            Class<?> pdpClass = Class.forName(
                    base + "BillingFlowParams$ProductDetailsParams");
            Object pdpBuilder = callStatic(pdpClass, "newBuilder");
            pdpBuilder = call(pdpBuilder, "setProductDetails", details);
            // اشتراك: عرض (offer token) إجباري في مكتبة 5+
            try {
                Object offers = call(details,
                        "getSubscriptionOfferDetails");
                if (offers instanceof List
                        && !((List<?>) offers).isEmpty()) {
                    String offerToken = str(call(
                            ((List<?>) offers).get(0), "getOfferToken"));
                    if (!offerToken.isEmpty()) {
                        pdpBuilder = call(pdpBuilder, "setOfferToken",
                                offerToken);
                    }
                }
            } catch (Throwable ignored) {}
            List<Object> pdpList = new ArrayList<>();
            pdpList.add(call(pdpBuilder, "build"));
            Class<?> flowClass = Class.forName(base + "BillingFlowParams");
            Object flowBuilder = callStatic(flowClass, "newBuilder");
            flowBuilder = call(flowBuilder, "setProductDetailsParamsList",
                    pdpList);
            Object flow = call(flowBuilder, "build");
            Object result = call(billingClient, "launchBillingFlow",
                    act, flow);
            int code = billingResultCode(result);
            if (code != 0) {
                Object fn = pendingPurchaseCallback;
                pendingPurchaseCallback = null;
                pendingPurchaseId = null;
                Map<String, Object> error =
                        billingUnavailable("purchase", pid);
                error.put("كود", (long) code);
                error.put("خطأ", "Play رفض بدء الشراء (كود " + code
                        + ") — منتج/حساب/نشر التطبيق");
                deliver(fn, error);
            }
            // النجاح/الإلغاء بيوصلوا من PurchasesUpdatedListener
        } catch (Throwable e) {
            Object fn = pendingPurchaseCallback;
            pendingPurchaseCallback = null;
            pendingPurchaseId = null;
            Map<String, Object> error =
                    billingUnavailable("purchase", pid);
            error.put("خطأ", "جسر Play Billing فشل: " + e.getMessage());
            deliver(fn, error);
        }
    }

    // ================= ترميز protobuf-lite + نداء ثنائي =================
    private static final class ProtoField {
        String name;
        int number;
        String type;
        boolean repeated;
    }

    private static String canonicalType(String raw) {
        if (raw.equals("عدد") || raw.equals("varint")
                || raw.equals("uint32") || raw.equals("uint64")) {
            return "varint";
        }
        if (raw.equals("رقم_صحيح") || raw.equals("int32")
                || raw.equals("int64")) return "int64";
        if (raw.equals("متعرج") || raw.equals("sint32")
                || raw.equals("sint64") || raw.equals("zigzag")) {
            return "sint64";
        }
        if (raw.equals("منطقي") || raw.equals("bool")) return "bool";
        if (raw.equals("نص") || raw.equals("string")) return "string";
        if (raw.equals("بايتات") || raw.equals("bytes")) return "bytes";
        if (raw.equals("عشري32") || raw.equals("float")) return "float";
        if (raw.equals("عشري64") || raw.equals("double")) return "double";
        if (raw.equals("ثابت32") || raw.equals("fixed32")) {
            return "fixed32";
        }
        if (raw.equals("ثابت64") || raw.equals("fixed64")) {
            return "fixed64";
        }
        return null;
    }

    private static int wireType(String type) {
        if (type.equals("fixed64") || type.equals("double")) return 1;
        if (type.equals("string") || type.equals("bytes")) return 2;
        if (type.equals("fixed32") || type.equals("float")) return 5;
        return 0;
    }

    private static boolean packable(String type) {
        return !type.equals("string") && !type.equals("bytes");
    }

    private static List<ProtoField> parseSchema(Object schemaObj) {
        Map<String, Object> schema = opts(schemaObj);
        if (schema.isEmpty()) {
            throw new RuntimeException(
                    "مخطط الرسالة الثنائية لازم قاموس مش فاضي: "
                    + "{\"الاسم\": [1, \"نص\"]}");
        }
        List<ProtoField> fields = new ArrayList<>();
        Map<Integer, String> seen = new LinkedHashMap<>();
        for (Map.Entry<String, Object> e : schema.entrySet()) {
            List<Object> spec = listOf(e.getValue());
            if (spec.size() < 2 || spec.size() > 3) {
                throw new RuntimeException(
                        "حقل «" + e.getKey() + "» في المخطط لازم "
                        + "[رقم_حقل، نوع] أو [رقم_حقل، نوع، \"مكرر\"]");
            }
            ProtoField field = new ProtoField();
            field.name = e.getKey();
            field.number = (int) num(spec.get(0), -1);
            if (field.number < 1 || field.number > 536870911) {
                throw new RuntimeException(
                        "حقل «" + field.name + "»: رقم الحقل من 1 لـ "
                        + "536870911");
            }
            if (field.number >= 19000 && field.number <= 19999) {
                throw new RuntimeException(
                        "حقل «" + field.name + "»: أرقام 19000..19999 "
                        + "محجوزة في protobuf نفسه وممنوعة");
            }
            if (seen.containsKey(field.number)) {
                throw new RuntimeException(
                        "رقم الحقل " + field.number + " مستخدم مرتين");
            }
            seen.put(field.number, field.name);
            String rawType = str(spec.get(1));
            field.repeated = spec.size() > 2
                    && (str(spec.get(2)).equals("مكرر")
                        || str(spec.get(2)).equals("repeated"));
            if (rawType.endsWith("[]")) {
                field.repeated = true;
                rawType = rawType.substring(0, rawType.length() - 2);
            }
            field.type = canonicalType(rawType);
            if (field.type == null) {
                throw new RuntimeException(
                        "حقل «" + field.name + "»: نوع مش معروف «"
                        + rawType + "»");
            }
            fields.add(field);
        }
        Collections.sort(fields, new Comparator<ProtoField>() {
            @Override public int compare(ProtoField a, ProtoField b) {
                return Integer.compare(a.number, b.number);
            }
        });
        return fields;
    }

    private static void writeVarint(ByteArrayOutputStream out,
            long value) {
        long v = value;
        while (true) {
            int b = (int) (v & 0x7F);
            v >>>= 7;
            if (v == 0) {
                out.write(b);
                return;
            }
            out.write(b | 0x80);
        }
    }

    private static byte[] encodeScalar(String type, Object value) {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        if (type.equals("varint") || type.equals("int64")) {
            writeVarint(out, (long) num(value, 0));
        } else if (type.equals("sint64")) {
            long v = (long) num(value, 0);
            writeVarint(out, (v << 1) ^ (v >> 63));
        } else if (type.equals("bool")) {
            writeVarint(out, bool(value, false) ? 1 : 0);
        } else if (type.equals("string")) {
            byte[] raw = str(value).getBytes(StandardCharsets.UTF_8);
            out.write(raw, 0, raw.length);
        } else if (type.equals("bytes")) {
            byte[] raw = value instanceof byte[] ? (byte[]) value
                    : Base64.getDecoder().decode(str(value));
            out.write(raw, 0, raw.length);
        } else if (type.equals("float")) {
            byte[] raw = ByteBuffer.allocate(4)
                    .order(ByteOrder.LITTLE_ENDIAN)
                    .putFloat((float) num(value, 0)).array();
            out.write(raw, 0, 4);
        } else if (type.equals("double")) {
            byte[] raw = ByteBuffer.allocate(8)
                    .order(ByteOrder.LITTLE_ENDIAN)
                    .putDouble(num(value, 0)).array();
            out.write(raw, 0, 8);
        } else if (type.equals("fixed32")) {
            byte[] raw = ByteBuffer.allocate(4)
                    .order(ByteOrder.LITTLE_ENDIAN)
                    .putInt((int) num(value, 0)).array();
            out.write(raw, 0, 4);
        } else if (type.equals("fixed64")) {
            byte[] raw = ByteBuffer.allocate(8)
                    .order(ByteOrder.LITTLE_ENDIAN)
                    .putLong((long) num(value, 0)).array();
            out.write(raw, 0, 8);
        }
        return out.toByteArray();
    }

    private static boolean isDefault(String type, Object value) {
        if (value == null) return true;
        if (type.equals("bool")) return !bool(value, false);
        if (type.equals("string") || type.equals("bytes")) {
            return str(value).isEmpty();
        }
        return num(value, 0) == 0;
    }

    static byte[] protoEncodeBytes(Object schemaObj, Object valuesObj) {
        List<ProtoField> fields = parseSchema(schemaObj);
        Map<String, Object> values = opts(valuesObj);
        for (String key : values.keySet()) {
            boolean known = false;
            for (ProtoField f : fields) {
                if (f.name.equals(key)) known = true;
            }
            if (!known) {
                throw new RuntimeException(
                        "قيمة مش في مخطط الرسالة: " + key);
            }
        }
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        for (ProtoField field : fields) {
            Object value = values.get(field.name);
            if (value == null) continue;
            if (field.repeated) {
                List<Object> items = listOf(value);
                if (items.isEmpty()) continue;
                if (packable(field.type)) {
                    ByteArrayOutputStream packed =
                            new ByteArrayOutputStream();
                    for (Object item : items) {
                        byte[] raw = encodeScalar(field.type, item);
                        packed.write(raw, 0, raw.length);
                    }
                    writeVarint(out, ((long) field.number << 3) | 2);
                    writeVarint(out, packed.size());
                    byte[] raw = packed.toByteArray();
                    out.write(raw, 0, raw.length);
                } else {
                    for (Object item : items) {
                        byte[] raw = encodeScalar(field.type, item);
                        writeVarint(out,
                                ((long) field.number << 3) | 2);
                        writeVarint(out, raw.length);
                        out.write(raw, 0, raw.length);
                    }
                }
                continue;
            }
            if (isDefault(field.type, value)) continue;
            byte[] raw = encodeScalar(field.type, value);
            int wire = wireType(field.type);
            writeVarint(out, ((long) field.number << 3) | wire);
            if (wire == 2) writeVarint(out, raw.length);
            out.write(raw, 0, raw.length);
        }
        return out.toByteArray();
    }

    private static final class Cursor {
        byte[] data;
        int pos;
        long readVarint() {
            long result = 0;
            int shift = 0;
            while (true) {
                if (pos >= data.length) {
                    throw new RuntimeException(
                            "رسالة ثنائية مقطوعة: varint مش كامل");
                }
                int b = data[pos++] & 0xFF;
                result |= (long) (b & 0x7F) << shift;
                if ((b & 0x80) == 0) return result;
                shift += 7;
                if (shift >= 70) {
                    throw new RuntimeException(
                            "رسالة ثنائية فاسدة: varint أطول من 64 بت");
                }
            }
        }
    }

    private static Object decodeScalar(String type, Cursor cursor,
            int wire) {
        if (wire == 0) {
            long raw = cursor.readVarint();
            if (type.equals("sint64")) return (raw >>> 1) ^ -(raw & 1);
            if (type.equals("bool")) return raw != 0;
            return raw;
        }
        if (wire == 1) {
            if (cursor.pos + 8 > cursor.data.length) {
                throw new RuntimeException("رسالة ثنائية مقطوعة (64 بت)");
            }
            ByteBuffer buf = ByteBuffer.wrap(cursor.data, cursor.pos, 8)
                    .order(ByteOrder.LITTLE_ENDIAN);
            cursor.pos += 8;
            return type.equals("double") ? (Object) buf.getDouble()
                    : (Object) buf.getLong();
        }
        if (wire == 5) {
            if (cursor.pos + 4 > cursor.data.length) {
                throw new RuntimeException("رسالة ثنائية مقطوعة (32 بت)");
            }
            ByteBuffer buf = ByteBuffer.wrap(cursor.data, cursor.pos, 4)
                    .order(ByteOrder.LITTLE_ENDIAN);
            cursor.pos += 4;
            return type.equals("float")
                    ? (Object) (double) buf.getFloat()
                    : (Object) (long) (buf.getInt() & 0xFFFFFFFFL);
        }
        throw new RuntimeException(
                "نوع سلك مش مدعوم في protobuf-lite: " + wire);
    }

    private static void skipField(Cursor cursor, int wire) {
        if (wire == 0) {
            cursor.readVarint();
        } else if (wire == 1) {
            if (cursor.pos + 8 > cursor.data.length) {
                throw new RuntimeException("رسالة ثنائية مقطوعة");
            }
            cursor.pos += 8;
        } else if (wire == 5) {
            if (cursor.pos + 4 > cursor.data.length) {
                throw new RuntimeException("رسالة ثنائية مقطوعة");
            }
            cursor.pos += 4;
        } else if (wire == 2) {
            long length = cursor.readVarint();
            if (cursor.pos + length > cursor.data.length) {
                throw new RuntimeException(
                        "رسالة ثنائية مقطوعة (طول معلن أكبر من البيانات)");
            }
            cursor.pos += (int) length;
        } else {
            throw new RuntimeException(
                    "نوع سلك مش مدعوم في protobuf-lite: " + wire);
        }
    }

    static Map<String, Object> protoDecodeBytes(Object schemaObj,
            byte[] data) {
        List<ProtoField> fields = parseSchema(schemaObj);
        Map<Integer, ProtoField> byNumber = new LinkedHashMap<>();
        Map<String, Object> result = new LinkedHashMap<>();
        for (ProtoField field : fields) {
            byNumber.put(field.number, field);
            if (field.repeated) {
                result.put(field.name, new ArrayList<Object>());
            } else if (field.type.equals("bool")) {
                result.put(field.name, false);
            } else if (field.type.equals("string")
                    || field.type.equals("bytes")) {
                result.put(field.name, "");
            } else if (field.type.equals("float")
                    || field.type.equals("double")) {
                result.put(field.name, 0.0);
            } else {
                result.put(field.name, 0L);
            }
        }
        List<Object> unknown = new ArrayList<>();
        Cursor cursor = new Cursor();
        cursor.data = data;
        while (cursor.pos < data.length) {
            long tag = cursor.readVarint();
            int number = (int) (tag >>> 3);
            int wire = (int) (tag & 7);
            if (number == 0) {
                throw new RuntimeException(
                        "رسالة ثنائية فاسدة: رقم حقل صفر");
            }
            ProtoField field = byNumber.get(number);
            if (field == null) {
                int start = cursor.pos;
                skipField(cursor, wire);
                byte[] chunk = new byte[cursor.pos - start];
                System.arraycopy(data, start, chunk, 0, chunk.length);
                unknown.add(map("حقل", (long) number, "سلك", (long) wire,
                        "field", (long) number, "wire", (long) wire,
                        "بيانات", Base64.getEncoder()
                                .encodeToString(chunk)));
                continue;
            }
            int expected = wireType(field.type);
            if (field.repeated && packable(field.type) && wire == 2) {
                long length = cursor.readVarint();
                int end = cursor.pos + (int) length;
                if (end > data.length) {
                    throw new RuntimeException(
                            "رسالة ثنائية مقطوعة (packed)");
                }
                List<Object> items = listOf(result.get(field.name));
                while (cursor.pos < end) {
                    items.add(decodeScalar(field.type, cursor, expected));
                }
                result.put(field.name, items);
                continue;
            }
            if (wire != expected) {
                throw new RuntimeException(
                        "حقل «" + field.name + "» نوع سلكه " + wire
                        + " والمخطط مستني " + expected
                        + " — المخطط والمرسل مش متفقين");
            }
            Object value;
            if (wire == 2) {
                long length = cursor.readVarint();
                if (cursor.pos + length > data.length) {
                    throw new RuntimeException(
                            "حقل «" + field.name + "» مقطوع");
                }
                byte[] chunk = new byte[(int) length];
                System.arraycopy(data, cursor.pos, chunk, 0,
                        (int) length);
                cursor.pos += (int) length;
                value = field.type.equals("string")
                        ? new String(chunk, StandardCharsets.UTF_8)
                        : Base64.getEncoder().encodeToString(chunk);
            } else {
                value = decodeScalar(field.type, cursor, wire);
            }
            if (field.repeated) {
                List<Object> items = listOf(result.get(field.name));
                items.add(value);
                result.put(field.name, items);
            } else {
                result.put(field.name, value);
            }
        }
        if (!unknown.isEmpty()) {
            result.put("_مجهول", unknown);
            result.put("_unknown", unknown);
        }
        return result;
    }

    /** رمز_رسالة_ثنائية(مخطط، قيم) -> base64 */
    public static Object protoEncode(Object... a) {
        return Base64.getEncoder().encodeToString(
                protoEncodeBytes(a[0], a[1]));
    }

    /** فك_رسالة_ثنائية(مخطط، base64) -> قاموس */
    public static Object protoDecode(Object... a) {
        return protoDecodeBytes(a[0],
                Base64.getDecoder().decode(str(a[1])));
    }

    private static void checkMethod(String method) {
        if (method == null || !method.matches(
                "\\p{L}[\\p{L}\\p{N}_]*(/\\p{L}[\\p{L}\\p{N}_]*)*")) {
            throw new RuntimeException(
                    "اسم طريقة النداء الثنائي لازم زي «حاسبة/اجمع» "
                    + "(حروف عربية أو إنجليزية وشرطة مائلة)، جاله "
                    + method);
        }
    }

    private static Map<String, Object> rpcRequestSchema() {
        Map<String, Object> schema = new LinkedHashMap<>();
        schema.put("طريقة", listOf(new Object[]{1L, "نص"}));
        schema.put("معرف", listOf(new Object[]{2L, "عدد"}));
        schema.put("حمولة", listOf(new Object[]{3L, "بايتات"}));
        schema.put("وصفي", listOf(new Object[]{4L, "نص", "مكرر"}));
        return schema;
    }

    private static Map<String, Object> rpcResponseSchema() {
        Map<String, Object> schema = new LinkedHashMap<>();
        schema.put("حالة", listOf(new Object[]{1L, "عدد"}));
        schema.put("حمولة", listOf(new Object[]{2L, "بايتات"}));
        schema.put("خطأ", listOf(new Object[]{3L, "نص"}));
        schema.put("معرف", listOf(new Object[]{4L, "عدد"}));
        return schema;
    }

    private static List<Object> listOf(Object[] items) {
        List<Object> out = new ArrayList<>();
        Collections.addAll(out, items);
        return out;
    }

    private static volatile long rpcCounter = 0;

    static Map<String, Object> doBinaryRpc(String url, String method,
            Object requestSchema, Object requestValues,
            Object responseSchema, Object optionsObj) throws Exception {
        checkHttpUrl(url);
        checkMethod(method);
        Map<String, Object> options = opts(optionsObj);
        double timeout = num(opt(options, "مهلة", "timeout"), 15);
        byte[] payload = protoEncodeBytes(requestSchema,
                requestValues == null
                        ? new LinkedHashMap<String, Object>()
                        : requestValues);
        long requestId = ++rpcCounter;
        List<Object> metadata = new ArrayList<>();
        for (Map.Entry<String, Object> e
                : opts(opt(options, "وصفي", "metadata")).entrySet()) {
            metadata.add(e.getKey() + "=" + str(e.getValue()));
        }
        byte[] body = protoEncodeBytes(rpcRequestSchema(), map(
                "طريقة", method, "معرف", requestId,
                "حمولة", Base64.getEncoder().encodeToString(payload),
                "وصفي", metadata));
        HttpURLConnection conn = (HttpURLConnection)
                new URL(url).openConnection();
        conn.setRequestMethod("POST");
        conn.setConnectTimeout((int) (timeout * 1000));
        conn.setReadTimeout((int) (timeout * 1000));
        conn.setDoOutput(true);
        conn.setRequestProperty("Content-Type", RPC_CONTENT_TYPE);
        conn.setRequestProperty("Accept", RPC_CONTENT_TYPE);
        for (Map.Entry<String, Object> e
                : opts(opt(options, "ترويسات", "headers")).entrySet()) {
            conn.setRequestProperty(e.getKey(), str(e.getValue()));
        }
        try (OutputStream os = conn.getOutputStream()) {
            os.write(body);
        }
        int code = conn.getResponseCode();
        InputStream in = code >= 400 ? conn.getErrorStream()
                : conn.getInputStream();
        ByteArrayOutputStream raw = new ByteArrayOutputStream();
        if (in != null) {
            byte[] buf = new byte[8192];
            int read;
            while ((read = in.read(buf)) >= 0) {
                raw.write(buf, 0, read);
                if (raw.size() > 4 * 1024 * 1024) {
                    throw new RuntimeException(
                            "رد النداء الثنائي أكبر من الحد المسموح");
                }
            }
            in.close();
        }
        String contentType = conn.getContentType();
        conn.disconnect();
        Map<String, Object> envelope;
        try {
            envelope = protoDecodeBytes(rpcResponseSchema(),
                    raw.toByteArray());
        } catch (Throwable e) {
            throw new RuntimeException(
                    "النداء الثنائي «" + method + "» فشل: HTTP " + code
                    + " ورد مش ظرف SBRPC (" + contentType + ")");
        }
        long status = (long) num(envelope.get("حالة"), -1);
        if (code >= 400 || status != 0) {
            throw new RuntimeException(
                    "النداء الثنائي «" + method + "» رجع خطأ من "
                    + "الخادم: " + str(envelope.get("خطأ")));
        }
        long responseId = (long) num(envelope.get("معرف"), 0);
        if (responseId != 0 && responseId != requestId) {
            throw new RuntimeException(
                    "رد النداء الثنائي معرفه مش مطابق للطلب");
        }
        byte[] responsePayload = Base64.getDecoder().decode(
                str(envelope.get("حمولة")));
        return protoDecodeBytes(responseSchema, responsePayload);
    }

    /** نداء_ثنائي(رابط، طريقة، مخطط_طلب، طلب، مخطط_رد، خيارات?)
     *  SBRPC فوق HTTP — مش gRPC. بيشتغل على خيط خلفي وبيستنى. */
    public static Object binaryRpc(final Object... a) {
        final Object[] holder = new Object[1];
        final Throwable[] failure = new Throwable[1];
        Thread worker = new Thread(new Runnable() {
            @Override public void run() {
                try {
                    holder[0] = doBinaryRpc(str(a[0]), str(a[1]), a[2],
                            a[3], a[4], a.length > 5 ? a[5] : null);
                } catch (Throwable e) {
                    failure[0] = e;
                }
            }
        }, "sahl-binary-rpc");
        worker.start();
        try { worker.join(70_000); }
        catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        if (failure[0] != null) {
            throw new RuntimeException(
                    String.valueOf(failure[0].getMessage()));
        }
        if (holder[0] == null) {
            throw new RuntimeException(
                    "النداء الثنائي ماخلصش في المهلة");
        }
        return holder[0];
    }
}
