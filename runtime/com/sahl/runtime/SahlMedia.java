package com.sahl.runtime;

import android.app.Activity;
import android.app.AlarmManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Build;
import android.provider.MediaStore;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.MediaController;
import android.widget.TextView;
import android.widget.VideoView;

import java.util.ArrayList;
import java.util.List;

/**
 * ميديا وخرائط وكاميرا وملفات وحساسات وإشعارات مجدولة ورسوم بيانية
 * في سهل — كلها واجهات أندرويد رسمية، من غير مكتبات خارجية.
 */
public final class SahlMedia {
    private SahlMedia() {}

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }

    // ---------- فيديو وصوت ----------
    public static VideoView video(ViewGroup parent, Object url) {
        Context c = parent.getContext();
        VideoView v = new VideoView(c);
        v.setVideoURI(Uri.parse(SahlRT.text(url)));
        MediaController mc = new MediaController(c);
        mc.setAnchorView(v);
        v.setMediaController(mc);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 220));
        p.topMargin = dp(c, 8);
        parent.addView(v, p);
        return v;
    }

    public static Object playVideo(Object view) {
        if (view instanceof VideoView) ((VideoView) view).start();
        return true;
    }

    public static Object pauseVideo(Object view) {
        if (view instanceof VideoView) ((VideoView) view).pause();
        return true;
    }

    private static MediaPlayer player;

    public static Object playAudio(Object url) {
        try {
            stopAudio();
            player = new MediaPlayer();
            player.setDataSource(SahlRT.text(url));
            player.prepareAsync();
            player.setOnPreparedListener(MediaPlayer::start);
        } catch (Exception e) {
            SahlUI.toast("مش قادر أشغل الصوت");
        }
        return true;
    }

    public static Object stopAudio() {
        if (player != null) {
            try { player.stop(); player.release(); } catch (Exception ignored) {}
            player = null;
        }
        return true;
    }

    // ---------- خريطة (OpenStreetMap داخل عارض ويب + فتح تطبيق خرائط) ----------
    private static String mapUrl(Object lat, Object lng, Object zoom) {
        double z = zoom == null ? 14 : SahlRT.num(zoom);
        // نصف عرض صندوق العرض بيصغر مع التكبير (تقريب OSM القياسي)
        double span = 180.0 / Math.pow(2, Math.max(1, Math.min(19, z)));
        return "https://www.openstreetmap.org/export/embed.html?bbox="
                + (SahlRT.num(lng) - span) + "," + (SahlRT.num(lat) - span / 2) + ","
                + (SahlRT.num(lng) + span) + "," + (SahlRT.num(lat) + span / 2)
                + "&layer=mapnik&marker=" + SahlRT.num(lat) + "," + SahlRT.num(lng);
    }

    public static Object map(ViewGroup parent, Object lat, Object lng, Object zoom) {
        return SahlWeb.browser(parent, mapUrl(lat, lng, zoom));
    }

    /**
     * مركز_خريطة(خريطة، خط_عرض، خط_طول، تكبير؟): إعادة تمركز نفس
     * الخريطة المدمجة على إحداثيات جديدة (مثلاً موقعي الحقيقي)
     * من غير ما تتعمل خريطة جديدة. بترجع صح لو العنصر خريطة سهل.
     */
    public static Object recenterMap(Object... a) {
        if (a.length < 3 || !(a[0] instanceof SahlWeb.Browser))
            return false;
        Object zoom = a.length > 3 ? a[3] : 15L;
        SahlWeb.load(a[0], mapUrl(a[1], a[2], zoom));
        return true;
    }

    public static Object openMaps(Object lat, Object lng, Object label) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        String uri = "geo:" + SahlRT.num(lat) + "," + SahlRT.num(lng)
                + "?q=" + SahlRT.num(lat) + "," + SahlRT.num(lng)
                + "(" + Uri.encode(SahlRT.text(label)) + ")";
        try {
            a.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(uri)));
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public static Object directions(Object lat, Object lng) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        String uri = "https://www.google.com/maps/dir/?api=1&destination="
                + SahlRT.num(lat) + "," + SahlRT.num(lng);
        try {
            a.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(uri)));
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    // ---------- كاميرا وملفات (منتقيات نظام رسمية) ----------
    public static Object openCamera() {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        try {
            a.startActivity(new Intent(MediaStore.ACTION_IMAGE_CAPTURE));
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public static Object pickFile(Object mime) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType(mime == null || SahlRT.text(mime).isEmpty()
                ? "*/*" : SahlRT.text(mime));
        try {
            a.startActivity(i);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public static Object pickImage() { return pickFile("image/*"); }

    public static Object shareFile(Object uri, Object mime) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        Intent i = new Intent(Intent.ACTION_SEND);
        i.setType(mime == null ? "*/*" : SahlRT.text(mime));
        i.putExtra(Intent.EXTRA_STREAM, Uri.parse(SahlRT.text(uri)));
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            a.startActivity(Intent.createChooser(i, "شارك"));
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    // ---------- حساسات حية ----------
    private static SensorManager sensorManager;
    private static SensorEventListener sensorListener;

    public static Object onSensor(Object kind, final Object fn) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        stopSensor();
        sensorManager = (SensorManager) a.getSystemService(Context.SENSOR_SERVICE);
        int type;
        switch (SahlRT.text(kind)) {
            case "تسارع": case "accelerometer": type = Sensor.TYPE_ACCELEROMETER; break;
            case "جيروسكوب": case "gyroscope": type = Sensor.TYPE_GYROSCOPE; break;
            case "ضوء": case "light": type = Sensor.TYPE_LIGHT; break;
            case "قرب": case "proximity": type = Sensor.TYPE_PROXIMITY; break;
            case "بوصلة": case "compass": type = Sensor.TYPE_MAGNETIC_FIELD; break;
            case "خطوات": case "steps": type = Sensor.TYPE_STEP_COUNTER; break;
            default: type = Sensor.TYPE_ACCELEROMETER;
        }
        Sensor sensor = sensorManager.getDefaultSensor(type);
        if (sensor == null) return false;
        sensorListener = new SensorEventListener() {
            @Override public void onSensorChanged(SensorEvent e) {
                List<Object> values = new ArrayList<>();
                for (float v : e.values) values.add((double) v);
                try { SahlRT.callFn(fn, values); } catch (Exception ignored) {}
            }
            @Override public void onAccuracyChanged(Sensor s, int accuracy) {}
        };
        sensorManager.registerListener(sensorListener, sensor,
                SensorManager.SENSOR_DELAY_UI);
        return true;
    }

    public static Object stopSensor() {
        if (sensorManager != null && sensorListener != null) {
            sensorManager.unregisterListener(sensorListener);
        }
        sensorListener = null;
        return true;
    }

    // ---------- إشعار مجدول ----------
    public static final class NotifyReceiver extends BroadcastReceiver {
        @Override public void onReceive(Context c, Intent i) {
            String title = i.getStringExtra("title");
            String body = i.getStringExtra("body");
            NotificationManager nm = (NotificationManager)
                    c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            if (Build.VERSION.SDK_INT >= 26) {
                nm.createNotificationChannel(new NotificationChannel(
                        "sahl", "سهل", NotificationManager.IMPORTANCE_DEFAULT));
            }
            android.app.Notification.Builder b = Build.VERSION.SDK_INT >= 26
                    ? new android.app.Notification.Builder(c, "sahl")
                    : new android.app.Notification.Builder(c);
            b.setContentTitle(title == null ? "سهل" : title)
             .setContentText(body == null ? "" : body)
             .setSmallIcon(android.R.drawable.ic_dialog_info)
             .setAutoCancel(true);
            nm.notify((int) System.currentTimeMillis(), b.build());
        }
    }

    public static Object scheduleNotify(Object seconds, Object title, Object body) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        Intent i = new Intent(a, NotifyReceiver.class);
        i.putExtra("title", SahlRT.text(title));
        i.putExtra("body", SahlRT.text(body));
        PendingIntent pi = PendingIntent.getBroadcast(a,
                (int) System.currentTimeMillis(), i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        AlarmManager am = (AlarmManager) a.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return false;
        long at = System.currentTimeMillis() + (long) (SahlRT.num(seconds) * 1000);
        try {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
        } catch (Exception e) {
            am.set(AlarmManager.RTC_WAKEUP, at, pi);
        }
        return true;
    }

    // ---------- رسم بياني (أعمدة/خط/دائري + تسميات وعنوان) ----------
    // رسم_بياني("دائري"|"خط"|"أعمدة"، قيم، تسميات؟، عنوان؟)
    // الدائري: أسطورة بتسمية ونسبة. الخط: نقط وقيم وتسميات محور.
    // الأعمدة: قيمة فوق كل عمود وتسمية تحته. ألوان هادية من السمة.
    public static final class Chart extends View {
        final List<Double> values = new ArrayList<>();
        final List<String> labels = new ArrayList<>();
        String kind = "أعمدة";
        String title = "";
        Chart(Context c) { super(c); }
        @Override protected void onMeasure(int w, int h) {
            int height = 180 + (title.isEmpty() ? 0 : 28)
                    + (labels.isEmpty() ? 0 : 44);
            setMeasuredDimension(MeasureSpec.getSize(w), dp(getContext(), height));
        }
        private String numText(double v) {
            if (v == Math.floor(v) && Math.abs(v) < 1e15)
                return String.valueOf((long) v);
            return String.valueOf(Math.round(v * 10.0) / 10.0);
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context ctx = getContext();
            int w = getWidth(), h = getHeight();
            Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
            Paint text = new Paint(Paint.ANTI_ALIAS_FLAG);
            text.setColor(SahlUI.TEXT);
            text.setTextSize(dp(ctx, 12));
            float top = dp(ctx, 8);
            if (!title.isEmpty()) {
                Paint titlePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
                titlePaint.setColor(SahlUI.TEXT);
                titlePaint.setTextSize(dp(ctx, 15));
                titlePaint.setFakeBoldText(true);
                titlePaint.setTextAlign(Paint.Align.CENTER);
                canvas.drawText(title, w / 2f, top + dp(ctx, 15), titlePaint);
                top += dp(ctx, 28);
            }
            if (values.isEmpty()) return;
            double max = 0, min = 0, total = 0;
            for (double v : values) {
                max = Math.max(max, v);
                min = Math.min(min, v);
                total += v;
            }
            if (max == min) max = min + 1;
            int[] palette = {SahlUI.ACCENT, 0xFF8FC7B0, 0xFFC9A227,
                    0xFF5B7C99, 0xFF7A8B6F, 0xFFC97B5A};
            float labelSpace = labels.isEmpty() ? 0 : dp(ctx, 20);
            float plotBottom = h - dp(ctx, 8) - labelSpace;
            float plotH = Math.max(dp(ctx, 40), plotBottom - top);
            if (kind.equals("دائري") || kind.equals("pie")) {
                float legendH = labels.isEmpty() ? 0
                        : dp(ctx, 18) * (float) Math.ceil(labels.size() / 2.0);
                float size = Math.min(w, plotH - legendH) - dp(ctx, 16);
                if (size < dp(ctx, 40)) size = dp(ctx, 40);
                float left = (w - size) / 2f;
                float start = -90f;
                for (int i = 0; i < values.size(); i++) {
                    float sweep = total == 0 ? 0
                            : (float) (values.get(i) / total * 360);
                    paint.setColor(palette[i % palette.length]);
                    paint.setStyle(Paint.Style.FILL);
                    canvas.drawArc(left, top, left + size, top + size,
                            start, sweep, true, paint);
                    start += sweep;
                }
                // أسطورة: مربع لون + تسمية + نسبة (عمودين)
                float legendY = top + size + dp(ctx, 20);
                for (int i = 0; i < labels.size(); i++) {
                    int col = i % 2, row = i / 2;
                    float x = dp(ctx, 12) + col * (w / 2f);
                    float y = legendY + row * dp(ctx, 18);
                    paint.setColor(palette[i % palette.length]);
                    canvas.drawRoundRect(x, y - dp(ctx, 10),
                            x + dp(ctx, 12), y + dp(ctx, 2),
                            dp(ctx, 3), dp(ctx, 3), paint);
                    double pct = total == 0 ? 0 : values.get(i) / total * 100;
                    text.setTextAlign(Paint.Align.LEFT);
                    canvas.drawText(labels.get(i) + " "
                            + numText(Math.round(pct * 10.0) / 10.0) + "%",
                            x + dp(ctx, 17), y, text);
                }
            } else if (kind.equals("خط") || kind.equals("line")) {
                float padX = dp(ctx, 16);
                float stepX = values.size() > 1
                        ? (w - 2 * padX) / (values.size() - 1) : 0;
                // خط أساس هادي
                paint.setColor(SahlUI.OUTLINE);
                paint.setStrokeWidth(dp(ctx, 1));
                paint.setStyle(Paint.Style.STROKE);
                float baseY = top + plotH
                        - (float) ((0 - min) / (max - min)) * plotH;
                canvas.drawLine(padX, baseY, w - padX, baseY, paint);
                paint.setColor(SahlUI.ACCENT);
                paint.setStrokeWidth(dp(ctx, 3));
                paint.setStrokeCap(Paint.Cap.ROUND);
                float prevX = 0, prevY = 0;
                for (int i = 0; i < values.size(); i++) {
                    float x = values.size() > 1 ? padX + i * stepX : w / 2f;
                    float y = top + plotH
                            - (float) ((values.get(i) - min) / (max - min))
                            * (plotH - dp(ctx, 16)) - dp(ctx, 4);
                    if (i > 0) canvas.drawLine(prevX, prevY, x, y, paint);
                    prevX = x; prevY = y;
                }
                paint.setStyle(Paint.Style.FILL);
                text.setTextAlign(Paint.Align.CENTER);
                for (int i = 0; i < values.size(); i++) {
                    float x = values.size() > 1 ? padX + i * stepX : w / 2f;
                    float y = top + plotH
                            - (float) ((values.get(i) - min) / (max - min))
                            * (plotH - dp(ctx, 16)) - dp(ctx, 4);
                    paint.setColor(SahlUI.ACCENT);
                    canvas.drawCircle(x, y, dp(ctx, 4), paint);
                    paint.setColor(SahlUI.SURFACE);
                    canvas.drawCircle(x, y, dp(ctx, 2), paint);
                    canvas.drawText(numText(values.get(i)), x,
                            y - dp(ctx, 9), text);
                    if (i < labels.size())
                        canvas.drawText(labels.get(i), x,
                                h - dp(ctx, 6), text);
                }
            } else {
                float slot = (float) w / values.size();
                float baseY = top + plotH
                        - (float) ((0 - min) / (max - min)) * plotH;
                paint.setColor(SahlUI.OUTLINE);
                paint.setStrokeWidth(dp(ctx, 1));
                paint.setStyle(Paint.Style.STROKE);
                canvas.drawLine(0, baseY, w, baseY, paint);
                paint.setStyle(Paint.Style.FILL);
                text.setTextAlign(Paint.Align.CENTER);
                for (int i = 0; i < values.size(); i++) {
                    double v = values.get(i);
                    float barTop = top + plotH
                            - (float) ((v - min) / (max - min))
                            * (plotH - dp(ctx, 16)) - dp(ctx, 4);
                    float y1 = Math.min(barTop, baseY);
                    float y2 = Math.max(barTop, baseY);
                    if (y2 - y1 < dp(ctx, 3)) y2 = y1 + dp(ctx, 3);
                    paint.setColor(palette[i % palette.length]);
                    canvas.drawRoundRect(i * slot + dp(ctx, 4), y1,
                            (i + 1) * slot - dp(ctx, 4), y2,
                            dp(ctx, 6), dp(ctx, 6), paint);
                    canvas.drawText(numText(v), i * slot + slot / 2f,
                            y1 - dp(ctx, 5), text);
                    if (i < labels.size())
                        canvas.drawText(labels.get(i),
                                i * slot + slot / 2f, h - dp(ctx, 6), text);
                }
            }
        }
    }

    private static void applyChartData(Chart ch, Object kind, Object values,
                                       Object labels, Object title) {
        String k = kind == null ? ch.kind : SahlRT.text(kind);
        if (!k.equals("أعمدة") && !k.equals("اعمدة") && !k.equals("خط")
                && !k.equals("دائري") && !k.equals("bar")
                && !k.equals("line") && !k.equals("pie"))
            throw new RuntimeException("نوع رسم بياني مش معروف «" + k
                    + "» — أعمدة/خط/دائري");
        if (!(values instanceof List) || ((List<?>) values).isEmpty())
            throw new RuntimeException("رسم_بياني مستني قائمة قيم مش فاضية");
        List<Double> nums = new ArrayList<>();
        double total = 0;
        for (Object v : (List<?>) values) {
            if (!(v instanceof Number))
                throw new RuntimeException("قيم الرسم البياني لازم تكون أرقام");
            double d = ((Number) v).doubleValue();
            if ((k.equals("دائري") || k.equals("pie")) && d < 0)
                throw new RuntimeException("الرسم الدائري مايقبلش قيم سالبة");
            nums.add(d);
            total += d;
        }
        if ((k.equals("دائري") || k.equals("pie")) && total == 0)
            throw new RuntimeException("الرسم الدائري مجموع قيمه صفر");
        List<String> labs = new ArrayList<>();
        if (labels != null) {
            if (!(labels instanceof List)
                    || ((List<?>) labels).size() != nums.size())
                throw new RuntimeException("تسميات الرسم لازم تكون قائمة "
                        + "بنفس عدد القيم (" + nums.size() + ")");
            for (Object label : (List<?>) labels) labs.add(SahlRT.text(label));
        }
        ch.kind = k;
        ch.values.clear();
        ch.values.addAll(nums);
        ch.labels.clear();
        ch.labels.addAll(labs);
        if (title != null) ch.title = SahlRT.text(title);
        ch.requestLayout();
        ch.invalidate();
    }

    public static Chart chart(ViewGroup parent, Object kind, Object values) {
        return chart(parent, kind, values, null, null);
    }

    public static Chart chart(ViewGroup parent, Object kind, Object values,
                              Object labels) {
        return chart(parent, kind, values, labels, null);
    }

    /** رسم_بياني(نوع، قيم، تسميات؟، عنوان؟) */
    public static Chart chart(ViewGroup parent, Object kind, Object values,
                              Object labels, Object title) {
        Chart ch = new Chart(parent.getContext());
        applyChartData(ch, kind, values, labels, title);
        ch.setContentDescription(ch.title.isEmpty()
                ? "رسم بياني " + ch.kind : ch.title);
        parent.addView(ch, SahlUI.lp(parent, 8));
        return ch;
    }

    /** حدث_رسم(رسم، قيم، تسميات؟) */
    public static Object setChartValues(Object view, Object values) {
        return setChartValues(view, values, null);
    }

    public static Object setChartValues(Object view, Object values,
                                        Object labels) {
        if (!(view instanceof Chart))
            throw new RuntimeException("حدث_رسم محتاج رسم من رسم_بياني(...)");
        Chart ch = (Chart) view;
        Object keepLabels = labels;
        if (keepLabels == null && !ch.labels.isEmpty()
                && values instanceof List
                && ch.labels.size() == ((List<?>) values).size())
            keepLabels = new ArrayList<>(ch.labels);
        applyChartData(ch, null, values, keepLabels, null);
        return view;
    }

    // ---------- اختصار شاشة رئيسية / بطارية / شبكة ----------
    public static Object battery() {
        Activity a = SahlRT.activity;
        if (a == null) return 0L;
        Intent i = a.registerReceiver(null,
                new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if (i == null) return 0L;
        int level = i.getIntExtra("level", -1);
        int scale = i.getIntExtra("scale", 100);
        return (long) (level * 100 / Math.max(1, scale));
    }

    public static Object clipboard(Object text) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        android.content.ClipboardManager cm = (android.content.ClipboardManager)
                a.getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm != null) {
            cm.setPrimaryClip(android.content.ClipData.newPlainText(
                    "sahl", SahlRT.text(text)));
        }
        return true;
    }

    public static Object dial(Object number) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        try {
            a.startActivity(new Intent(Intent.ACTION_DIAL,
                    Uri.parse("tel:" + SahlRT.text(number))));
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public static Object sendSms(Object number, Object body) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        Intent i = new Intent(Intent.ACTION_SENDTO,
                Uri.parse("smsto:" + SahlRT.text(number)));
        i.putExtra("sms_body", SahlRT.text(body));
        try {
            a.startActivity(i);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public static Object sendEmail(Object to, Object subject, Object body) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        Intent i = new Intent(Intent.ACTION_SENDTO,
                Uri.parse("mailto:" + SahlRT.text(to)));
        i.putExtra(Intent.EXTRA_SUBJECT, SahlRT.text(subject));
        i.putExtra(Intent.EXTRA_TEXT, SahlRT.text(body));
        try {
            a.startActivity(i);
            return true;
        } catch (Exception e) {
            return false;
        }
    }
}
