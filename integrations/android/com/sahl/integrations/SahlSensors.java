package com.sahl.integrations;

import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.BatteryManager;

/**
 * SahlSensors — حساسات الهاتف الحقيقية: تسارع، إضاءة، وبطارية.
 * مفيش أي مكتبة خارجية.
 *
 * الحالة: شغال دلوقتي (مترجم ضد android.jar).
 * الصلاحية: مفيش للتسارع والإضاءة والبطارية.
 *   (حساسات تانية زي نبض القلب محتاجة BODY_SENSORS — مش هنا.)
 * مفتاح API: مفيش.
 * لازم تنادي stop() لما الشاشة تقفل عشان البطارية.
 */
public final class SahlSensors implements SensorEventListener {

    public interface Listener {
        /** x/y/z بالمتر/ثانية² (شامل الجاذبية). */
        void onAccelerometer(float x, float y, float z);
        /** الإضاءة باللوكس. */
        void onLight(float lux);
    }

    private final Context context;
    private final SensorManager manager;
    private final Listener listener;
    private boolean running;

    public SahlSensors(Context context, Listener listener) {
        this.context = context.getApplicationContext();
        this.manager = (SensorManager) this.context.getSystemService(Context.SENSOR_SERVICE);
        this.listener = listener;
    }

    public boolean hasAccelerometer() {
        return manager != null
                && manager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER) != null;
    }

    public boolean hasLightSensor() {
        return manager != null && manager.getDefaultSensor(Sensor.TYPE_LIGHT) != null;
    }

    /** بيبدأ الاستماع للحساسات الموجودة فعلاً على الجهاز. */
    public void start() {
        if (manager == null || running) return;
        Sensor accel = manager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
        if (accel != null) {
            manager.registerListener(this, accel, SensorManager.SENSOR_DELAY_UI);
        }
        Sensor light = manager.getDefaultSensor(Sensor.TYPE_LIGHT);
        if (light != null) {
            manager.registerListener(this, light, SensorManager.SENSOR_DELAY_UI);
        }
        running = true;
    }

    public void stop() {
        if (manager != null && running) manager.unregisterListener(this);
        running = false;
    }

    @Override
    public void onSensorChanged(SensorEvent event) {
        if (listener == null || event.values.length == 0) return;
        if (event.sensor.getType() == Sensor.TYPE_ACCELEROMETER
                && event.values.length >= 3) {
            listener.onAccelerometer(event.values[0], event.values[1], event.values[2]);
        } else if (event.sensor.getType() == Sensor.TYPE_LIGHT) {
            listener.onLight(event.values[0]);
        }
    }

    @Override
    public void onAccuracyChanged(Sensor sensor, int accuracy) {
        // مش محتاجينها هنا.
    }

    // ---------- البطارية (من غير صلاحية) ----------

    /** نسبة البطارية 0..100، أو -1 لو مش معروفة. */
    public static int batteryPercent(Context context) {
        Intent intent = batteryIntent(context);
        if (intent == null) return -1;
        int level = intent.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
        int scale = intent.getIntExtra(BatteryManager.EXTRA_SCALE, -1);
        if (level < 0 || scale <= 0) return -1;
        return Math.round(level * 100f / scale);
    }

    public static boolean isCharging(Context context) {
        Intent intent = batteryIntent(context);
        if (intent == null) return false;
        int status = intent.getIntExtra(BatteryManager.EXTRA_STATUS, -1);
        return status == BatteryManager.BATTERY_STATUS_CHARGING
                || status == BatteryManager.BATTERY_STATUS_FULL;
    }

    private static Intent batteryIntent(Context context) {
        return context.getApplicationContext().registerReceiver(
                null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
    }
}
