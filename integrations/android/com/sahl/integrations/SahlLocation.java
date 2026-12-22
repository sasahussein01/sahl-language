package com.sahl.integrations;

import android.Manifest;
import android.content.Context;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Bundle;

/**
 * SahlLocation — الموقع بـ LocationManager المدمج في أندرويد.
 * مفيش Google Play Services ومفيش أي مكتبة خارجية.
 *
 * الحالة: شغال دلوقتي (مترجم ضد android.jar).
 * الصلاحية: android.permission.ACCESS_FINE_LOCATION أو ACCESS_COARSE_LOCATION
 *   (في سهل: صلاحية "موقع" + اطلب_اذن("موقع") قبل الاستخدام)
 * مفتاح API: مفيش.
 * ملحوظة صريحة: آخر موقع معروف ممكن يكون قديم أو فاضي (null) لو
 * الموقع مقفول أو لسه مفيش قراءة — الكود لازم يتعامل مع ده.
 */
public final class SahlLocation {

    private SahlLocation() {}

    public interface Callback {
        void onLocation(Location location);
        void onUnavailable(String reason);
    }

    public static boolean hasPermission(Context context) {
        return context.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)
                        == PackageManager.PERMISSION_GRANTED
                || context.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)
                        == PackageManager.PERMISSION_GRANTED;
    }

    /**
     * أحدث آخر-موقع-معروف من GPS/الشبكة/السلبي، أو null لو مفيش
     * صلاحية أو مفيش قراءة محفوظة.
     */
    public static Location lastKnown(Context context) {
        if (!hasPermission(context)) return null;
        LocationManager manager = manager(context);
        if (manager == null) return null;
        String[] providers = {
                LocationManager.GPS_PROVIDER,
                LocationManager.NETWORK_PROVIDER,
                LocationManager.PASSIVE_PROVIDER,
        };
        Location best = null;
        for (String provider : providers) {
            try {
                Location candidate = manager.getLastKnownLocation(provider);
                if (candidate != null
                        && (best == null || candidate.getTime() > best.getTime())) {
                    best = candidate;
                }
            } catch (SecurityException | IllegalArgumentException ignored) {
                // مزود مش متاح أو صلاحية اتسحبت — كمل للي بعده.
            }
        }
        return best;
    }

    /**
     * بيطلب قراءة واحدة جديدة وبعدين يوقف الاستماع لوحده.
     * النتيجة بتوصل على خيط الواجهة (اللي نادى الدالة).
     */
    public static void requestSingleUpdate(final Context context, final Callback callback) {
        if (!hasPermission(context)) {
            callback.onUnavailable("صلاحية الموقع مش ممنوحة");
            return;
        }
        final LocationManager manager = manager(context);
        if (manager == null) {
            callback.onUnavailable("خدمة الموقع مش متاحة على الجهاز");
            return;
        }
        String provider = null;
        if (manager.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
            provider = LocationManager.GPS_PROVIDER;
        } else if (manager.isProviderEnabled(LocationManager.NETWORK_PROVIDER)) {
            provider = LocationManager.NETWORK_PROVIDER;
        }
        if (provider == null) {
            Location cached = lastKnown(context);
            if (cached != null) callback.onLocation(cached);
            else callback.onUnavailable("الموقع مقفول من إعدادات الهاتف");
            return;
        }
        final LocationListener listener = new LocationListener() {
            @Override public void onLocationChanged(Location location) {
                manager.removeUpdates(this);
                callback.onLocation(location);
            }
            @Override public void onProviderDisabled(String p) {
                manager.removeUpdates(this);
                callback.onUnavailable("مزود الموقع اتقفل: " + p);
            }
            @Override public void onProviderEnabled(String p) {}
            @Override public void onStatusChanged(String p, int status, Bundle extras) {}
        };
        try {
            manager.requestLocationUpdates(provider, 0L, 0f, listener);
        } catch (SecurityException e) {
            callback.onUnavailable("صلاحية الموقع مش ممنوحة");
        }
    }

    /** المسافة بالمتر بين نقطتين (خط مستقيم على سطح الأرض). */
    public static float distanceMeters(double lat1, double lon1, double lat2, double lon2) {
        float[] result = new float[1];
        Location.distanceBetween(lat1, lon1, lat2, lon2, result);
        return result[0];
    }

    private static LocationManager manager(Context context) {
        return (LocationManager) context.getApplicationContext()
                .getSystemService(Context.LOCATION_SERVICE);
    }
}
