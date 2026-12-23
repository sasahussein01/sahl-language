package com.sahl.runtime;

import android.Manifest;
import android.app.Activity;
import android.content.Context;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * موقع GPS حقيقي في سهل — LocationManager الرسمي، من غير مكتبات.
 *
 * موقعي(دالة(موقع) { ... }) بيطلب إذن الموقع وقت التشغيل لو مش
 * ممنوح (دقيق وتقريبي معاً، فالمستخدم يقدر يختار التقريبي في
 * أندرويد 12+)، وبعد الموافقة بيجيب إصلاحاً واحداً: آخر موقع معروف
 * لو لسه طازج (أقل من دقيقة)، وإلا طلب تحديثات من GPS والشبكة
 * لحد أول إصلاح أو مهلة (افتراضياً 15 ثانية، تتظبط بـ
 * {"مهلة": ثواني}). دالة الرد بتستلم قاموساً دايماً:
 * نجاح: {ناجح: صح، خط_العرض، خط_الطول، دقة (متر)، الارتفاع،
 * السرعة، الاتجاه، الوقت، المصدر} + مفاتيح إنجليزية lat/lng/
 * accuracy/altitude/speed/bearing/time/provider.
 * فشل: {ناجح: غلط، خطأ: "سبب عربي"، سبب: "اذن_مرفوض" |
 * "موقع_مقفل" | "مهلة" | "مفيش_نشاط"} — مفيش استثناء ومفيش
 * إحداثيات مخترعة.
 *
 * تابع_موقعي(دالة) تحديثات مستمرة واوقف_الموقع() بيوقفها،
 * واذن_الموقع() بترجع "دقيق" أو "تقريبي" أو "لا".
 * نتيجة طلب الإذن بتوصل من MainActivity المولد
 * (onRequestPermissionsResult) لـ handlePermissionResult هنا.
 */
public final class SahlLocation {
    private SahlLocation() {}

    static final int REQUEST_CODE = 4711;
    private static final long FRESH_MS = 60_000L;

    private static Object pendingFn;       // دالة رد مستنية الإذن
    private static Map<String, Object> pendingOpts;
    private static boolean pendingWatch;
    private static LocationListener watchListener;

    // ---------- واجهة سهل ----------

    /** موقعي(دالة_رد، خيارات؟): إصلاح موقع واحد حقيقي. */
    public static Object myLocation(Object... a) {
        Object fn = a.length > 0 ? a[0] : null;
        Map<String, Object> opts = a.length > 1 ? opts(a[1]) : null;
        request(fn, opts, false);
        return true;
    }

    /** تابع_موقعي(دالة_رد، خيارات؟): تحديثات مستمرة لحد اوقف_الموقع. */
    public static Object watchLocation(Object... a) {
        Object fn = a.length > 0 ? a[0] : null;
        Map<String, Object> opts = a.length > 1 ? opts(a[1]) : null;
        request(fn, opts, true);
        return true;
    }

    /** اوقف_الموقع(): وقف التحديثات المستمرة. */
    public static Object stopLocation(Object... a) {
        Activity act = SahlRT.activity;
        if (act != null && watchListener != null) {
            try {
                LocationManager lm = manager(act);
                if (lm != null) lm.removeUpdates(watchListener);
            } catch (Exception ignored) {}
        }
        watchListener = null;
        return true;
    }

    /** اذن_الموقع(): "دقيق" أو "تقريبي" أو "لا". */
    public static Object locationPermission(Object... a) {
        Activity act = SahlRT.activity;
        if (act == null) return "لا";
        if (granted(act, Manifest.permission.ACCESS_FINE_LOCATION))
            return "دقيق";
        if (granted(act, Manifest.permission.ACCESS_COARSE_LOCATION))
            return "تقريبي";
        return "لا";
    }

    /** بيتنادى من MainActivity المولد في onRequestPermissionsResult. */
    public static void handlePermissionResult(int requestCode,
                                              String[] permissions,
                                              int[] grantResults) {
        if (requestCode != REQUEST_CODE || pendingFn == null) return;
        Object fn = pendingFn;
        Map<String, Object> opts = pendingOpts;
        boolean watch = pendingWatch;
        pendingFn = null;
        pendingOpts = null;
        pendingWatch = false;
        Activity act = SahlRT.activity;
        boolean any = act != null && (granted(act,
                Manifest.permission.ACCESS_FINE_LOCATION)
                || granted(act,
                Manifest.permission.ACCESS_COARSE_LOCATION));
        if (!any) {
            deliver(fn, error("اذن_مرفوض",
                    "إذن الموقع اترفض — فعّله من إعدادات التطبيق "
                    + "عشان موقعي يشتغل"));
            return;
        }
        start(fn, opts, watch);
    }

    // ---------- التنفيذ ----------

    private static void request(Object fn, Map<String, Object> opts,
                                boolean watch) {
        Activity act = SahlRT.activity;
        if (act == null) {
            deliver(fn, error("مفيش_نشاط",
                    "الموقع محتاج التطبيق يكون شغال على الهاتف"));
            return;
        }
        boolean fine = granted(act,
                Manifest.permission.ACCESS_FINE_LOCATION);
        boolean coarse = granted(act,
                Manifest.permission.ACCESS_COARSE_LOCATION);
        if (!fine && !coarse) {
            // طلب إذن وقت التشغيل: الدقيق والتقريبي معاً عشان
            // أندرويد 12+ يعرض اختيار الدقة على المستخدم
            pendingFn = fn;
            pendingOpts = opts;
            pendingWatch = watch;
            if (Build.VERSION.SDK_INT >= 23) {
                act.requestPermissions(new String[]{
                        Manifest.permission.ACCESS_FINE_LOCATION,
                        Manifest.permission.ACCESS_COARSE_LOCATION},
                        REQUEST_CODE);
            } else {
                pendingFn = null;
                deliver(fn, error("اذن_مرفوض",
                        "إذن الموقع مش ممنوح للتطبيق"));
            }
            return;
        }
        start(fn, opts, watch);
    }

    private static void start(final Object fn,
                              final Map<String, Object> opts,
                              final boolean watch) {
        final Activity act = SahlRT.activity;
        if (act == null) {
            deliver(fn, error("مفيش_نشاط",
                    "الموقع محتاج التطبيق يكون شغال على الهاتف"));
            return;
        }
        final LocationManager lm = manager(act);
        if (lm == null) {
            deliver(fn, error("موقع_مقفل",
                    "خدمة الموقع مش متاحة على الجهاز ده"));
            return;
        }
        final boolean fine = granted(act,
                Manifest.permission.ACCESS_FINE_LOCATION);
        // GPS محتاج إذن دقيق؛ الشبكة بتشتغل بالتقريبي كمان
        final boolean gpsOn = fine
                && providerOn(lm, LocationManager.GPS_PROVIDER);
        final boolean netOn = providerOn(lm,
                LocationManager.NETWORK_PROVIDER);
        if (!gpsOn && !netOn) {
            deliver(fn, error("موقع_مقفل",
                    "الموقع مقفول في إعدادات الهاتف — شغّل «الموقع» "
                    + "وحاول تاني"));
            return;
        }
        if (!watch) {
            Location last = lastKnown(lm, fine);
            if (last != null && System.currentTimeMillis()
                    - last.getTime() < FRESH_MS) {
                deliver(fn, fix(last));
                return;
            }
        }
        final long timeoutMs = (long) (optNum(opts, "مهلة", "timeout", 15)
                * 1000);
        final boolean[] done = {false};
        final Handler handler = new Handler(Looper.getMainLooper());
        final LocationListener listener = new LocationListener() {
            @Override public void onLocationChanged(Location loc) {
                if (watch) {
                    deliver(fn, fix(loc));
                    return;
                }
                if (done[0]) return;
                done[0] = true;
                try { lm.removeUpdates(this); } catch (Exception ignored) {}
                handler.removeCallbacksAndMessages(null);
                deliver(fn, fix(loc));
            }
            @Override public void onProviderDisabled(String provider) {
                if (!watch && !done[0]
                        && !providerOn(lm, LocationManager.GPS_PROVIDER)
                        && !providerOn(lm,
                        LocationManager.NETWORK_PROVIDER)) {
                    done[0] = true;
                    try { lm.removeUpdates(this); }
                    catch (Exception ignored) {}
                    handler.removeCallbacksAndMessages(null);
                    deliver(fn, error("موقع_مقفل",
                            "الموقع اتقفل أثناء البحث عنه"));
                }
            }
            @Override public void onProviderEnabled(String provider) {}
            @Override public void onStatusChanged(String provider,
                                                  int status,
                                                  Bundle extras) {}
        };
        if (watch) {
            stopLocation();
            watchListener = listener;
        }
        long minMs = watch
                ? (long) (optNum(opts, "كل", "interval", 5) * 1000) : 0L;
        try {
            if (gpsOn) lm.requestLocationUpdates(
                    LocationManager.GPS_PROVIDER, minMs, 0f, listener,
                    Looper.getMainLooper());
            if (netOn) lm.requestLocationUpdates(
                    LocationManager.NETWORK_PROVIDER, minMs, 0f, listener,
                    Looper.getMainLooper());
        } catch (SecurityException e) {
            deliver(fn, error("اذن_مرفوض",
                    "إذن الموقع مش ممنوح للتطبيق"));
            return;
        }
        if (!watch && timeoutMs > 0) {
            handler.postDelayed(() -> {
                if (done[0]) return;
                done[0] = true;
                try { lm.removeUpdates(listener); }
                catch (Exception ignored) {}
                Location last = lastKnown(lm, fine);
                if (last != null) {
                    // آخر موقع معروف حتى لو قديم، مع وقته الحقيقي
                    // في القاموس عشان الكود يعرف عمره
                    deliver(fn, fix(last));
                } else {
                    deliver(fn, error("مهلة",
                            "مش قادر أحدد موقعك دلوقتي — اتأكد إن "
                            + "الموقع شغال وجرّب في مكان مفتوح"));
                }
            }, timeoutMs);
        }
    }

    private static LocationManager manager(Context c) {
        try {
            return (LocationManager) c.getSystemService(
                    Context.LOCATION_SERVICE);
        } catch (Exception e) {
            return null;
        }
    }

    private static boolean granted(Activity act, String perm) {
        return Build.VERSION.SDK_INT < 23
                || act.checkSelfPermission(perm)
                == PackageManager.PERMISSION_GRANTED;
    }

    private static boolean providerOn(LocationManager lm, String p) {
        try {
            return lm.isProviderEnabled(p);
        } catch (Exception e) {
            return false;
        }
    }

    private static Location lastKnown(LocationManager lm, boolean fine) {
        Location best = null;
        String[] providers = fine
                ? new String[]{LocationManager.GPS_PROVIDER,
                        LocationManager.NETWORK_PROVIDER,
                        LocationManager.PASSIVE_PROVIDER}
                : new String[]{LocationManager.NETWORK_PROVIDER,
                        LocationManager.PASSIVE_PROVIDER};
        for (String p : providers) {
            try {
                Location loc = lm.getLastKnownLocation(p);
                if (loc != null && (best == null
                        || loc.getTime() > best.getTime()))
                    best = loc;
            } catch (Exception ignored) {}
        }
        return best;
    }

    private static Map<String, Object> fix(Location loc) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ناجح", true);
        m.put("ok", true);
        m.put("خط_العرض", loc.getLatitude());
        m.put("lat", loc.getLatitude());
        m.put("خط_الطول", loc.getLongitude());
        m.put("lng", loc.getLongitude());
        m.put("longitude", loc.getLongitude());
        double acc = loc.hasAccuracy() ? loc.getAccuracy() : -1;
        m.put("دقة", acc);
        m.put("accuracy", acc);
        double alt = loc.hasAltitude() ? loc.getAltitude() : 0;
        m.put("الارتفاع", alt);
        m.put("altitude", alt);
        double speed = loc.hasSpeed() ? loc.getSpeed() : 0;
        m.put("السرعة", speed);
        m.put("speed", speed);
        double bearing = loc.hasBearing() ? loc.getBearing() : 0;
        m.put("الاتجاه", bearing);
        m.put("bearing", bearing);
        m.put("الوقت", loc.getTime());
        m.put("time", loc.getTime());
        String provider = loc.getProvider() == null
                ? "" : loc.getProvider();
        m.put("المصدر", provider);
        m.put("provider", provider);
        return m;
    }

    private static Map<String, Object> error(String reason, String msg) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ناجح", false);
        m.put("ok", false);
        m.put("سبب", reason);
        m.put("reason", reason);
        m.put("خطأ", msg);
        m.put("error", msg);
        return m;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> opts(Object v) {
        return v instanceof Map ? (Map<String, Object>) v : null;
    }

    private static double optNum(Map<String, Object> opts, String ar,
                                 String en, double def) {
        if (opts == null) return def;
        Object v = opts.containsKey(ar) ? opts.get(ar) : opts.get(en);
        if (v instanceof Number) {
            double d = ((Number) v).doubleValue();
            return d > 0 ? d : def;
        }
        return def;
    }

    private static void deliver(final Object fn, final Object value) {
        if (fn == null) return;
        new Handler(Looper.getMainLooper()).post(() -> {
            try { SahlRT.callFn(fn, value); }
            catch (Throwable e) {
                SahlRT.print("خطأ: " + e.getMessage());
            }
        });
    }
}
