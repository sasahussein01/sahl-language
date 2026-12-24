package com.sahl.runtime;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.view.MotionEvent;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * محرك ألعاب 2D في سهل (wave6): لوحة_لعبة على SurfaceView حقيقية
 * بخيط لعبة مستقل وهدف 60 إطار/ثانية، رسم فوري جوه عند_رسم
 * (دائرة/مستطيل/نص/صورة/نجمة/خط)، لمس، مساعدات تصادم، صفارة
 * صوت مولدة (AudioTrack)، وإيقاف/استئناف مع دورة حياة النشاط
 * والسطح والرؤية. الإحداثيات بوحدات منطقية (dp): اللوحة بتقيس
 * نفسها بكثافة الشاشة واللمس بيتحول لنفس الوحدات، فاللعبة بتشتغل
 * بنفس الأرقام على أي هاتف.
 *
 * خيوط: عند_رسم بيتنادى على خيط اللعبة، وعند_لمس على خيط الواجهة.
 * تعيين متغيرات سهل (مراجع) آمن عملياً؛ تعديل قائمة من الخيطين في
 * نفس اللحظة لأ — خلي اللمس يعيّن هدف/موضع، والرسم يحرّك ويعدّل.
 */
public final class SahlGame {
    private SahlGame() {}

    /** هدف معدل الإطارات: 60 إطار/ثانية. */
    public static final long FRAME_NS = 1_000_000_000L / 60L;

    private static final List<GameView> ALL =
            Collections.synchronizedList(new ArrayList<>());
    private static final ThreadLocal<GameView> CURRENT = new ThreadLocal<>();

    // ---------- إنشاء اللوحة ----------
    /** لوحة_لعبة(ارتفاع؟، لون_خلفية؟) — الارتفاع بوحدات منطقية. */
    public static GameView gameCanvas(ViewGroup parent, Object... args) {
        Context c = parent.getContext();
        GameView v = new GameView(c);
        if (args.length > 0 && args[0] instanceof Number) {
            v.heightDp = Math.max(120, (int) SahlRT.num(args[0]));
        }
        if (args.length > 1 && args[1] != null) {
            v.bgColor = color(args[1], v.bgColor);
        }
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                SahlUI.dp(c, v.heightDp));
        p.topMargin = SahlUI.dp(c, 8);
        parent.addView(v, p);
        ALL.add(v);
        return v;
    }

    private static GameView asBoard(Object board) {
        return board instanceof GameView ? (GameView) board : null;
    }

    /** عند_رسم(لوحة، دالة(فرق_الوقت، الوقت)) — كل إطار، فرق بالثواني. */
    public static Object onDraw(Object board, Object fn) {
        GameView v = asBoard(board);
        if (v == null) return false;
        v.drawFn = fn;
        v.startLoop();
        return true;
    }

    /** عند_لمس(لوحة، دالة(س، ص، نوع)) — نوع: نزول/حركة/رفع/إلغاء. */
    public static Object onTouch(Object board, Object fn) {
        GameView v = asBoard(board);
        if (v == null) return false;
        v.touchFn = fn;
        return true;
    }

    // ---------- دورة الحياة ----------
    public static Object pause(Object board) {
        GameView v = asBoard(board);
        if (v == null) return false;
        v.userPaused = true;
        return true;
    }

    public static Object resume(Object board) {
        GameView v = asBoard(board);
        if (v == null) return false;
        v.userPaused = false;
        v.lifecyclePaused = false;
        v.startLoop();
        return true;
    }

    public static Object isRunning(Object board) {
        GameView v = asBoard(board);
        return v != null && v.running && !v.pausedEffective();
    }

    public static Object isPaused(Object board) {
        GameView v = asBoard(board);
        return v == null || v.pausedEffective() || !v.running;
    }

    /** اقفل_لعبة(لوحة): وقف الخيط وتحرير الصور — نهائي للوحة دي. */
    public static Object close(Object board) {
        GameView v = asBoard(board);
        if (v == null) return false;
        v.closed = true;
        v.stopLoop();
        synchronized (v.bitmapCache) {
            for (Bitmap b : v.bitmapCache.values()) {
                if (b != null && !b.isRecycled()) b.recycle();
            }
            v.bitmapCache.clear();
        }
        ALL.remove(v);
        return true;
    }

    /** من onPause في النشاط المولّد: كل اللوحات تقف مؤقتاً. */
    public static void pauseAll() {
        for (GameView v : snapshot()) v.lifecyclePaused = true;
    }

    /** من onResume: استئناف اللي ماكانش موقوف بإرادة المستخدم. */
    public static void resumeAll() {
        for (GameView v : snapshot()) {
            v.lifecyclePaused = false;
            if (!v.userPaused) v.startLoop();
        }
    }

    /** من onDestroy: قفل كل اللوحات ووقف خيوطها. */
    public static void closeAll() {
        for (GameView v : snapshot()) close(v);
    }

    private static List<GameView> snapshot() {
        synchronized (ALL) { return new ArrayList<>(ALL); }
    }

    // ---------- قياسات وخطوة/محاكاة (اختبار وحتمية) ----------
    public static Object width(Object board) {
        GameView v = asBoard(board);
        return v == null ? 0L : (long) Math.round(v.logicalWidth());
    }

    public static Object height(Object board) {
        GameView v = asBoard(board);
        return v == null ? 0L : (long) Math.round(v.logicalHeight());
    }

    public static Object fps(Object board) {
        GameView v = asBoard(board);
        return v == null ? 0L : Math.round(v.fps);
    }

    /**
     * خطوة_لعبة(لوحة، فرق؟): إطار واحد حتمي — بينادي عند_رسم بفرق
     * ثابت (افتراضي 1/60) ويرسم لو السطح جاهز. مفيد للاختبار
     * وللألعاب اللي بتتقدم بخطوات.
     */
    public static Object step(Object board, Object... args) {
        GameView v = asBoard(board);
        if (v == null) return false;
        double dt = args.length > 0 && args[0] instanceof Number
                ? SahlRT.num(args[0]) : 1.0 / 60.0;
        v.elapsed += dt;
        v.drawFrame(dt);
        return true;
    }

    /** محاكاة_لمس(لوحة، س، ص، نوع؟): نفس نداء عند_لمس بالضبط. */
    public static Object simulateTouch(Object board, Object x, Object y,
                                       Object... args) {
        GameView v = asBoard(board);
        if (v == null || v.touchFn == null) return false;
        String kind = args.length > 0 && args[0] != null
                ? SahlRT.text(args[0]) : "نزول";
        SahlRT.callFn(v.touchFn, SahlRT.num(x), SahlRT.num(y), kind);
        return true;
    }

    // ---------- ألوان ----------
    static int color(Object v, int fallback) {
        if (v == null) return fallback;
        if (v instanceof Number) return (int) SahlRT.num(v);
        String s = SahlRT.text(v).trim();
        switch (s) {
            case "أخضر": case "اخضر": case "green": return 0xFF256B57;
            case "أخضر_فاتح": case "اخضر_فاتح": return 0xFF8FC7B0;
            case "ذهبي": case "gold": case "أصفر": case "اصفر":
                return 0xFFC9A227;
            case "أبيض": case "ابيض": case "white": return 0xFFFFFFFF;
            case "أسود": case "اسود": case "black": return 0xFF111111;
            case "أحمر": case "احمر": case "red": return 0xFFB3261E;
            case "أزرق": case "ازرق": case "blue": return 0xFF5B7C99;
            case "سماوي": case "cyan": return 0xFF7FB3C8;
            case "رمادي": case "gray": case "grey": return 0xFF8A938E;
            case "بني": case "brown": return 0xFF8A6D3B;
            case "وردي": case "pink": return 0xFFC97B9A;
            case "برتقالي": case "orange": return 0xFFC97B5A;
            case "شفاف": case "transparent": return Color.TRANSPARENT;
            default:
                try { return Color.parseColor(s); }
                catch (Exception e) { return fallback; }
        }
    }

    /** موجة 21: الوصول للوحة الجارية من SahlWave21 (نفس الحزمة). */
    static GameView currentView(String what) { return current(what); }

    /** عند_لمس_متعدد(لوحة، دالة(نقاط، نوع)) — كل الأصابع. */
    public static Object onMultiTouch(Object board, Object fn) {
        GameView v = asBoard(board);
        if (v == null) return false;
        v.multiTouchFn = fn;
        return true;
    }

    public static Object simulateMultiTouch(Object board, Object points,
                                            Object... args) {
        GameView v = asBoard(board);
        if (v == null || v.multiTouchFn == null) return false;
        String kind = args.length > 0 && args[0] != null
                ? SahlRT.text(args[0]) : "نزول";
        SahlRT.callFn(v.multiTouchFn, points, kind);
        return true;
    }

    private static GameView current(String what) {
        GameView v = CURRENT.get();
        if (v == null) {
            throw new RuntimeException(
                    "«" + what + "» بتشتغل جوه عند_رسم بس: "
                    + "عند_رسم(لوحة، دالة(فرق) { " + what + "(...) })");
        }
        return v;
    }

    private static float f(Object v, float fallback) {
        return v instanceof Number ? (float) SahlRT.num(v) : fallback;
    }

    // ---------- رسم فوري (جوه عند_رسم بس) ----------
    public static Object drawBackground(Object... args) {
        GameView v = current("رسم_خلفية");
        if (v.canvas != null) {
            v.canvas.drawColor(color(args.length > 0 ? args[0] : null,
                    v.bgColor));
        }
        return true;
    }

    /** رسم_دائرة(س، ص، نصف_قطر، لون؟) */
    public static Object drawCircle(Object x, Object y, Object r,
                                    Object... args) {
        GameView v = current("رسم_دائرة");
        if (v.canvas == null) return true;
        v.paint.setStyle(Paint.Style.FILL);
        v.paint.setColor(color(args.length > 0 ? args[0] : null,
                SahlUI.ACCENT));
        v.canvas.drawCircle(f(x, 0), f(y, 0), Math.abs(f(r, 10)), v.paint);
        return true;
    }

    /** رسم_حلقة(س، ص، نصف_قطر، لون؟، سمك؟) */
    public static Object drawRing(Object x, Object y, Object r,
                                  Object... args) {
        GameView v = current("رسم_حلقة");
        if (v.canvas == null) return true;
        v.paint.setStyle(Paint.Style.STROKE);
        v.paint.setStrokeWidth(f(args.length > 1 ? args[1] : null, 3));
        v.paint.setColor(color(args.length > 0 ? args[0] : null,
                SahlUI.ACCENT));
        v.canvas.drawCircle(f(x, 0), f(y, 0), Math.abs(f(r, 10)), v.paint);
        v.paint.setStyle(Paint.Style.FILL);
        return true;
    }

    /** رسم_مستطيل(س، ص، عرض، ارتفاع، لون؟، استدارة؟) */
    public static Object drawRect(Object x, Object y, Object w, Object h,
                                  Object... args) {
        GameView v = current("رسم_مستطيل");
        if (v.canvas == null) return true;
        v.paint.setStyle(Paint.Style.FILL);
        v.paint.setColor(color(args.length > 0 ? args[0] : null,
                SahlUI.ACCENT));
        float left = f(x, 0), top = f(y, 0);
        float radius = Math.max(0, f(args.length > 1 ? args[1] : null, 0));
        v.canvas.drawRoundRect(left, top, left + f(w, 0), top + f(h, 0),
                radius, radius, v.paint);
        return true;
    }

    /** رسم_خط(س1، ص1، س2، ص2، لون؟، سمك؟) */
    public static Object drawLine(Object x1, Object y1, Object x2, Object y2,
                                  Object... args) {
        GameView v = current("رسم_خط");
        if (v.canvas == null) return true;
        v.paint.setStyle(Paint.Style.STROKE);
        v.paint.setStrokeCap(Paint.Cap.ROUND);
        v.paint.setStrokeWidth(Math.max(1, f(
                args.length > 1 ? args[1] : null, 3)));
        v.paint.setColor(color(args.length > 0 ? args[0] : null,
                SahlUI.ACCENT));
        v.canvas.drawLine(f(x1, 0), f(y1, 0), f(x2, 0), f(y2, 0), v.paint);
        v.paint.setStyle(Paint.Style.FILL);
        return true;
    }

    /** رسم_نص(نص، س، ص، حجم؟، لون؟) — ص خط الأساس. */
    public static Object drawText(Object text, Object x, Object y,
                                  Object... args) {
        GameView v = current("رسم_نص");
        if (v.canvas == null) return true;
        v.paint.setStyle(Paint.Style.FILL);
        v.paint.setTypeface(SahlUI.font(true));
        v.paint.setTextSize(Math.max(8, f(
                args.length > 0 ? args[0] : null, 18)));
        v.paint.setColor(color(args.length > 1 ? args[1] : null,
                SahlUI.TEXT));
        v.canvas.drawText(SahlRT.text(text), f(x, 0), f(y, 0), v.paint);
        return true;
    }

    /** رسم_نجمة(س، ص، نصف_قطر، لون؟، دوران؟) — شكل نجمة خماسية. */
    public static Object drawStar(Object x, Object y, Object r,
                                  Object... args) {
        GameView v = current("رسم_نجمة");
        if (v.canvas == null) return true;
        float cx = f(x, 0), cy = f(y, 0), outer = Math.abs(f(r, 14));
        float inner = outer * 0.45f;
        double rot = args.length > 1 && args[1] instanceof Number
                ? SahlRT.num(args[1]) : 0;
        Path path = new Path();
        for (int i = 0; i < 10; i++) {
            double ang = -Math.PI / 2 + rot + i * Math.PI / 5;
            float rad = i % 2 == 0 ? outer : inner;
            float px = cx + (float) (Math.cos(ang) * rad);
            float py = cy + (float) (Math.sin(ang) * rad);
            if (i == 0) path.moveTo(px, py); else path.lineTo(px, py);
        }
        path.close();
        v.paint.setStyle(Paint.Style.FILL);
        v.paint.setColor(color(args.length > 0 ? args[0] : null, 0xFFC9A227));
        v.canvas.drawPath(path, v.paint);
        return true;
    }

    /** رسم_مثلث(س، ص، حجم، لون؟) — س/ص مركز المثلث. */
    public static Object drawTriangle(Object x, Object y, Object size,
                                      Object... args) {
        GameView v = current("رسم_مثلث");
        if (v.canvas == null) return true;
        float cx = f(x, 0), cy = f(y, 0), s = Math.abs(f(size, 16));
        Path path = new Path();
        path.moveTo(cx, cy - s);
        path.lineTo(cx - s, cy + s);
        path.lineTo(cx + s, cy + s);
        path.close();
        v.paint.setStyle(Paint.Style.FILL);
        v.paint.setColor(color(args.length > 0 ? args[0] : null,
                SahlUI.ACCENT));
        v.canvas.drawPath(path, v.paint);
        return true;
    }

    /** رسم_شكل(نوع، س، ص، حجم، لون؟) — دائرة/حلقة/مستطيل/نجمة/مثلث. */
    public static Object drawShape(Object kind, Object x, Object y,
                                   Object size, Object... args) {
        String k = SahlRT.text(kind);
        Object col = args.length > 0 ? args[0] : null;
        switch (k) {
            case "نجمة": case "star": return drawStar(x, y, size, col);
            case "حلقة": case "ring": return drawRing(x, y, size, col);
            case "مثلث": case "triangle":
                return drawTriangle(x, y, size, col);
            case "مستطيل": case "rect": case "مربع": case "square": {
                double s = SahlRT.num(size);
                return drawRect(SahlRT.num(x) - s / 2, SahlRT.num(y) - s / 2,
                        s, s, col, 4);
            }
            default: return drawCircle(x, y, size, col);
        }
    }

    /**
     * حمل_صورة_لعبة(لوحة، مسار): تحميل مسبق من assets المشروع
     * (images/... أو icons/...) في كاش اللوحة. بترجع صح لو اتحملت.
     */
    public static Object loadSprite(Object board, Object path) {
        GameView v = asBoard(board);
        if (v == null) return false;
        return v.bitmap(SahlRT.text(path)) != null;
    }

    /**
     * رسم_صورة(مسار، س، ص، عرض؟، ارتفاع؟): صورة/سبرايت من assets
     * المشروع، متكاشة في اللوحة. لو الصورة مش موجودة بيترسم مكانها
     * مستطيل هادي بحواف مستديرة (مش بنمثل إنها موجودة).
     */
    public static Object drawImage(Object path, Object x, Object y,
                                   Object... args) {
        GameView v = current("رسم_صورة");
        if (v.canvas == null) return true;
        float left = f(x, 0), top = f(y, 0);
        float w = Math.abs(f(args.length > 0 ? args[0] : null, 48));
        float h = Math.abs(f(args.length > 1 ? args[1] : null, w));
        Bitmap b = v.bitmap(SahlRT.text(path));
        if (b != null && !b.isRecycled()) {
            v.paint.setStyle(Paint.Style.FILL);
            v.paint.setColor(Color.WHITE);
            v.canvas.drawBitmap(b, null,
                    new RectF(left, top, left + w, top + h), v.paint);
        } else {
            drawRect(left, top, w, h, "#8A938E", 8);
        }
        return true;
    }

    // ---------- تصادم ومسافة (نقية، نفس دلالات المفسر) ----------
    public static Object circlesCollide(Object x1, Object y1, Object r1,
                                        Object x2, Object y2, Object r2) {
        double dx = SahlRT.num(x1) - SahlRT.num(x2);
        double dy = SahlRT.num(y1) - SahlRT.num(y2);
        double rr = Math.abs(SahlRT.num(r1)) + Math.abs(SahlRT.num(r2));
        return dx * dx + dy * dy <= rr * rr;
    }

    public static Object rectsCollide(Object x1, Object y1, Object w1,
                                      Object h1, Object x2, Object y2,
                                      Object w2, Object h2) {
        return SahlRT.num(x1) < SahlRT.num(x2) + SahlRT.num(w2)
                && SahlRT.num(x1) + SahlRT.num(w1) > SahlRT.num(x2)
                && SahlRT.num(y1) < SahlRT.num(y2) + SahlRT.num(h2)
                && SahlRT.num(y1) + SahlRT.num(h1) > SahlRT.num(y2);
    }

    public static Object pointInRect(Object x, Object y, Object rx,
                                     Object ry, Object w, Object h) {
        double px = SahlRT.num(x), py = SahlRT.num(y);
        return px >= SahlRT.num(rx) && px <= SahlRT.num(rx) + SahlRT.num(w)
                && py >= SahlRT.num(ry)
                && py <= SahlRT.num(ry) + SahlRT.num(h);
    }

    public static Object pointInCircle(Object x, Object y, Object cx,
                                       Object cy, Object r) {
        double dx = SahlRT.num(x) - SahlRT.num(cx);
        double dy = SahlRT.num(y) - SahlRT.num(cy);
        double rr = Math.abs(SahlRT.num(r));
        return dx * dx + dy * dy <= rr * rr;
    }

    public static Object distance(Object x1, Object y1, Object x2,
                                  Object y2) {
        double dx = SahlRT.num(x1) - SahlRT.num(x2);
        double dy = SahlRT.num(y1) - SahlRT.num(y2);
        double d = Math.hypot(dx, dy);
        return d == Math.floor(d) ? (Object) (long) d : d;
    }

    // ---------- صوت: صفارة مولدة ----------
    /**
     * صوت_لعبة(تردد؟، مدة_ملي؟): نغمة جيبية حقيقية بـAudioTrack
     * (افتراضي 880Hz لمدة 120ms). التردد بيتلجم 50..4000 والمدة
     * 20..1000. بتشتغل على خيط جانبي وبتحرر نفسها.
     */
    public static Object beep(Object... args) {
        final double freq = clamp(args.length > 0
                && args[0] instanceof Number ? SahlRT.num(args[0]) : 880,
                50, 4000);
        final int ms = (int) clamp(args.length > 1
                && args[1] instanceof Number ? SahlRT.num(args[1]) : 120,
                20, 1000);
        Thread t = new Thread(() -> {
            int rate = 44100;
            int count = Math.max(1, rate * ms / 1000);
            short[] samples = new short[count];
            for (int i = 0; i < count; i++) {
                double env = Math.min(1.0,
                        Math.min(i, count - i) / (rate * 0.01));
                samples[i] = (short) (Math.sin(
                        2 * Math.PI * freq * i / rate) * 0.6 * env
                        * Short.MAX_VALUE);
            }
            AudioTrack track = null;
            try {
                track = new AudioTrack.Builder()
                        .setAudioAttributes(new AudioAttributes.Builder()
                                .setUsage(AudioAttributes.USAGE_GAME)
                                .setContentType(
                                        AudioAttributes.CONTENT_TYPE_SONIFICATION)
                                .build())
                        .setAudioFormat(new AudioFormat.Builder()
                                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                                .setSampleRate(rate)
                                .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                                .build())
                        .setBufferSizeInBytes(count * 2)
                        .setTransferMode(AudioTrack.MODE_STATIC)
                        .build();
                track.write(samples, 0, count);
                track.play();
                Thread.sleep(ms + 30);
            } catch (Exception ignored) {
            } finally {
                if (track != null) {
                    try { track.stop(); } catch (Exception ignored) {}
                    track.release();
                }
            }
        }, "sahl-game-beep");
        t.setDaemon(true);
        t.start();
        return true;
    }

    private static double clamp(double v, double lo, double hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    // ---------- اللوحة نفسها ----------
    public static final class GameView extends SurfaceView
            implements SurfaceHolder.Callback, Runnable {
        int heightDp = 440;
        int bgColor = 0xFFFBFBF9;
        volatile Object drawFn;
        volatile Object touchFn;
        volatile Object multiTouchFn;
        // موجة 21: كاميرا/شفافية بتتصفر كل إطار (تتعين جوه عند_رسم)
        float camX, camY, camZoom = 1f, drawAlpha = 1f;
        volatile boolean running;
        volatile boolean surfaceReady;
        volatile boolean userPaused;
        volatile boolean lifecyclePaused;
        volatile boolean closed;
        volatile double fps;
        volatile double elapsed;
        volatile String lastError;
        Canvas canvas; // خيط اللعبة بس (أو خطوة_لعبة تحت قفل الإطار)
        final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        final Map<String, Bitmap> bitmapCache = new HashMap<>();
        private final Object frameLock = new Object();
        private Thread thread;

        GameView(Context c) {
            super(c);
            setFocusable(true);
            setContentDescription("لوحة لعبة");
            getHolder().addCallback(this);
        }

        float density() {
            float d = getResources().getDisplayMetrics().density;
            return d > 0 ? d : 1f;
        }

        float logicalWidth() {
            int w = getWidth();
            return w > 0 ? w / density() : 360f;
        }

        float logicalHeight() {
            int h = getHeight();
            return h > 0 ? h / density() : heightDp;
        }

        boolean pausedEffective() {
            return userPaused || lifecyclePaused || closed;
        }

        @Override protected void onMeasure(int wSpec, int hSpec) {
            int w = MeasureSpec.getSize(wSpec);
            if (w <= 0) w = SahlUI.dp(getContext(), 360);
            setMeasuredDimension(w, SahlUI.dp(getContext(), heightDp));
        }

        @Override public void surfaceCreated(SurfaceHolder holder) {
            surfaceReady = true;
            startLoop();
        }

        @Override public void surfaceChanged(SurfaceHolder holder,
                                             int format, int w, int h) {
            surfaceReady = true;
            startLoop();
        }

        @Override public void surfaceDestroyed(SurfaceHolder holder) {
            surfaceReady = false;
            stopLoop();
        }

        @Override protected void onWindowVisibilityChanged(int vis) {
            super.onWindowVisibilityChanged(vis);
            if (vis != View.VISIBLE) {
                lifecyclePaused = true;
            } else if (!userPaused) {
                lifecyclePaused = false;
                startLoop();
            }
        }

        @Override protected void onVisibilityChanged(View changed,
                                                     int vis) {
            super.onVisibilityChanged(changed, vis);
            if (vis != View.VISIBLE) lifecyclePaused = true;
            else if (!userPaused) {
                lifecyclePaused = false;
                startLoop();
            }
        }

        @Override protected void onDetachedFromWindow() {
            // السطح هيتدمر بعدها وstopLoop هناك؛ هنا إيقاف مؤقت بس
            // عشان الرجوع للصفحة يستأنف من غير ما اللعبة تموت.
            lifecyclePaused = true;
            super.onDetachedFromWindow();
        }

        synchronized void startLoop() {
            if (closed || !surfaceReady) return;
            if (thread != null && thread.isAlive()) return;
            running = true;
            thread = new Thread(this, "sahl-game");
            thread.setDaemon(true);
            thread.start();
        }

        void stopLoop() {
            running = false;
            Thread t;
            synchronized (this) { t = thread; thread = null; }
            if (t != null && t != Thread.currentThread()) {
                try { t.join(600); }
                catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
            }
        }

        @Override public void run() {
            long last = System.nanoTime();
            boolean first = true;
            while (running) {
                long frameStart = System.nanoTime();
                if (pausedEffective() || !surfaceReady) {
                    sleepQuiet(30);
                    last = System.nanoTime();
                    first = true; // مفيش قفزة زمن بعد الإيقاف
                    continue;
                }
                double dt = first ? 1.0 / 60.0
                        : clamp((frameStart - last) / 1e9, 0, 0.1);
                first = false;
                last = frameStart;
                if (dt > 0) {
                    double inst = 1.0 / dt;
                    fps = fps <= 0 ? inst : fps * 0.9 + inst * 0.1;
                }
                elapsed += dt;
                drawFrame(dt);
                long work = System.nanoTime() - frameStart;
                long rest = FRAME_NS - work;
                if (rest > 0) {
                    try {
                        Thread.sleep(rest / 1_000_000,
                                (int) (rest % 1_000_000));
                    } catch (InterruptedException e) {
                        if (!running) break;
                    }
                }
            }
        }

        /** إطار واحد: قفل سطح، خلفية، نداء عند_رسم، فك القفل. */
        void drawFrame(double dt) {
            synchronized (frameLock) {
                Canvas c = null;
                if (surfaceReady) {
                    try { c = getHolder().lockCanvas(); }
                    catch (Exception ignored) { c = null; }
                }
                CURRENT.set(this);
                try {
                    canvas = c;
                    camX = 0; camY = 0; camZoom = 1f; drawAlpha = 1f;
                    if (c != null) {
                        c.scale(density(), density());
                        c.drawColor(bgColor);
                        c.save();
                    }
                    Object fn = drawFn;
                    if (fn != null) {
                        SahlRT.callFn(fn, dt, elapsed);
                    } else if (c != null) {
                        paint.setStyle(Paint.Style.FILL);
                        paint.setTypeface(SahlUI.font(true));
                        paint.setTextSize(18);
                        paint.setColor(SahlUI.TEXT_DIM);
                        c.drawText("لوحة لعبة — سجّل عند_رسم عشان ترسم",
                                20, 44, paint);
                    }
                } catch (Throwable e) {
                    if (c != null) {
                        try { c.restore(); } catch (Exception ignored) {}
                        c.save();
                    }
                    // خطأ في كود اللعبة: نعرضه ونوقف مؤقتاً بدل ما
                    // نكرره 60 مرة في الثانية ونغرق الجهاز.
                    lastError = e.getMessage() == null
                            ? String.valueOf(e) : e.getMessage();
                    userPaused = true;
                    if (c != null) {
                        try {
                            c.drawColor(0xFFFBFBF9);
                            paint.setStyle(Paint.Style.FILL);
                            paint.setTypeface(SahlUI.font(true));
                            paint.setTextSize(16);
                            paint.setColor(0xFFB3261E);
                            c.drawText("خطأ في اللعبة: " + lastError,
                                    16, 44, paint);
                        } catch (Exception ignored) {}
                    }
                } finally {
                    if (c != null) {
                        try { c.restore(); } catch (Exception ignored) {}
                    }
                    canvas = null;
                    CURRENT.remove();
                    if (c != null) {
                        try { getHolder().unlockCanvasAndPost(c); }
                        catch (Exception ignored) {}
                    }
                }
            }
        }

        Bitmap bitmap(String path) {
            synchronized (bitmapCache) {
                if (bitmapCache.containsKey(path)) {
                    return bitmapCache.get(path);
                }
            }
            Bitmap b = null;
            String[] tries = path.contains("/")
                    ? new String[]{path}
                    : new String[]{"images/" + path, "icons/" + path, path};
            for (String t : tries) {
                try (InputStream in = getContext().getAssets().open(t)) {
                    b = BitmapFactory.decodeStream(in);
                    if (b != null) break;
                } catch (Exception ignored) {}
            }
            synchronized (bitmapCache) { bitmapCache.put(path, b); }
            return b;
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            Object fn = touchFn;
            float d = density();
            float x = e.getX() / d, y = e.getY() / d;
            String kind;
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    kind = "نزول";
                    if (getParent() != null) {
                        getParent().requestDisallowInterceptTouchEvent(true);
                    }
                    break;
                case MotionEvent.ACTION_MOVE: kind = "حركة"; break;
                case MotionEvent.ACTION_UP:
                    kind = "رفع";
                    performClick();
                    break;
                case MotionEvent.ACTION_CANCEL: kind = "إلغاء"; break;
                case MotionEvent.ACTION_POINTER_DOWN:
                    kind = "نزول"; break;
                case MotionEvent.ACTION_POINTER_UP:
                    kind = "رفع"; break;
                default: return super.onTouchEvent(e);
            }
            if (fn != null) {
                try { SahlRT.callFn(fn, (double) x, (double) y, kind); }
                catch (Throwable err) {
                    lastError = err.getMessage();
                }
            }
            dispatchMulti(e, kind);
            return true;
        }

        /** موجة 21: كل نقاط اللمس الحالية لقائمة قواميس {س،ص،معرف}. */
        void dispatchMulti(MotionEvent e, String kind) {
            Object mfn = multiTouchFn;
            if (mfn == null) return;
            float d = density();
            java.util.List<Object> points = new ArrayList<>();
            for (int i = 0; i < e.getPointerCount(); i++) {
                Map<Object, Object> pt = new HashMap<>();
                pt.put("س", (double) (e.getX(i) / d));
                pt.put("ص", (double) (e.getY(i) / d));
                pt.put("معرف", (long) e.getPointerId(i));
                points.add(pt);
            }
            try { SahlRT.callFn(mfn, points, kind); }
            catch (Throwable err) { lastError = err.getMessage(); }
        }

        @Override public boolean performClick() {
            return super.performClick();
        }

        private static void sleepQuiet(long ms) {
            try { Thread.sleep(ms); }
            catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
    }
}
