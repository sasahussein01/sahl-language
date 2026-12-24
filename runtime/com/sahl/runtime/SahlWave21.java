package com.sahl.runtime;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.media.MediaMetadataRetriever;
import android.opengl.GLES20;
import android.opengl.GLSurfaceView;
import android.opengl.Matrix;
import android.view.ViewGroup;
import android.widget.LinearLayout;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.opengles.GL10;

/**
 * موجة 21 — ألعاب/وسائط/ثلاثي أبعاد أعمق: مشهد/كيانات/جسيمات/
 * كاميرا/بلاطات/سبرايت مقطوع/لمس متعدد فوق SahlGame، فيزياء
 * (دائرة-مستطيل/انعكاس/نابض/شعاع/خطوات دقيقة)، موجات صوت
 * ولحن وانفجار بـAudioTrack ستيريو، مرشحات/قلب/لون صورة بـ
 * Bitmap، معلومات فيديو/صوت وإطار بـMediaMetadataRetriever،
 * وعرض OpenGL ES 2 حقيقي (مكعب ملوّن دوّار) + شبكة برمجية.
 * الدلالات النقية مطابقة للمفسر (wave21_media.py) بنفس الأرقام.
 * حدود: المكعب بلا نماذج/خامات خارجية؛ الفيديو ملف محلي بس.
 */
public final class SahlWave21 {
    private SahlWave21() {}

    // ---------- مساعدات ----------
    static double num(Object v, String name) {
        if (!(v instanceof Number))
            throw new RuntimeException("«" + name + "» بتاخد أرقام بس");
        return ((Number) v).doubleValue();
    }
    static double clamp(double v, double lo, double hi) {
        return Math.max(lo, Math.min(hi, v));
    }
    static Object norm(double v) {
        return v == Math.floor(v) && Math.abs(v) < 1e15
                ? (Object) (long) v : (Object) v;
    }
    @SuppressWarnings("unchecked")
    static Map<Object, Object> asMap(Object v, String name, String key) {
        if (!(v instanceof Map)
                || !Boolean.TRUE.equals(((Map<?, ?>) v).get(key)))
            throw new RuntimeException("«" + name + "» محتاجة قيمة "
                    + "منشأة بدالتها في سهل");
        return (Map<Object, Object>) v;
    }
    static double get(Map<Object, Object> m, String k, double def) {
        Object v = m.get(k);
        return v instanceof Number ? ((Number) v).doubleValue() : def;
    }
    static Map<Object, Object> dict(Object... kv) {
        Map<Object, Object> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < kv.length; i += 2) m.put(kv[i], kv[i + 1]);
        return m;
    }

    // ---------- مشهد وكيانات ----------
    public static Object makeScene(Object... args) {
        double w = args.length > 0 ? num(args[0], "مشهد_لعبة") : 360;
        double h = args.length > 1 ? num(args[1], "مشهد_لعبة") : 480;
        return dict("__scene", true, "عرض", norm(Math.max(1, w)),
                "ارتفاع", norm(Math.max(1, h)),
                "كيانات", new ArrayList<>(), "وقت", 0L);
    }

    public static Object makeEntity(Object name, Object... args) {
        double[] d = {0, 0, 40, 40};
        for (int i = 0; i < Math.min(4, args.length); i++)
            if (args[i] instanceof Number) d[i] = num(args[i], "كيان_لعبة");
        @SuppressWarnings("unchecked")
        Map<Object, Object> e = (Map<Object, Object>)
                SahlWave11Lang.body(d[0], d[1], d[2], d[3]);
        e.put("__entity", true);
        e.put("اسم", SahlRT.text(name));
        e.put("لون", "#256B57");
        e.put("شكل", "مستطيل");
        if (args.length > 4 && args[4] instanceof Map) {
            Map<?, ?> opts = (Map<?, ?>) args[4];
            for (String k : new String[]{"لون", "شكل", "سرعة_س",
                    "سرعة_ص", "جاذبية", "ارتداد", "احتكاك",
                    "احتكاك_هواء", "كتلة", "ثابت"})
                if (opts.containsKey(k)) e.put(k, opts.get(k));
        } else if (args.length > 4 && args[4] != null) {
            e.put("لون", SahlRT.text(args[4]));
        }
        String shape = SahlRT.text(e.get("شكل"));
        if (!shape.equals("مستطيل") && !shape.equals("دائرة")
                && !shape.equals("نجمة") && !shape.equals("مثلث")
                && !shape.equals("rect") && !shape.equals("circle")
                && !shape.equals("star") && !shape.equals("triangle"))
            throw new RuntimeException("شكل كيان مش معروف «" + shape
                    + "» — مستطيل/دائرة/نجمة/مثلث");
        return e;
    }

    @SuppressWarnings("unchecked")
    static List<Object> entities(Map<Object, Object> scene) {
        Object v = scene.get("كيانات");
        return v instanceof List ? (List<Object>) v : new ArrayList<>();
    }

    public static Object addEntity(Object sceneV, Object entityV) {
        Map<Object, Object> scene = asMap(sceneV, "اضف_كيان", "__scene");
        Map<Object, Object> ent = asMap(entityV, "اضف_كيان", "__entity");
        for (Object o : entities(scene))
            if (o instanceof Map && SahlRT.text(((Map<?, ?>) o).get("اسم"))
                    .equals(SahlRT.text(ent.get("اسم"))))
                throw new RuntimeException("فيه كيان اسمه «"
                        + ent.get("اسم") + "» في المشهد أصلاً");
        entities(scene).add(ent);
        return ent;
    }

    public static Object removeEntity(Object sceneV, Object name) {
        Map<Object, Object> scene = asMap(sceneV, "احذف_كيان", "__scene");
        return entities(scene).removeIf(o -> o instanceof Map
                && SahlRT.text(((Map<?, ?>) o).get("اسم"))
                        .equals(SahlRT.text(name)));
    }

    public static Object findEntity(Object sceneV, Object name) {
        Map<Object, Object> scene = asMap(sceneV, "ابحث_كيان", "__scene");
        for (Object o : entities(scene))
            if (o instanceof Map && SahlRT.text(((Map<?, ?>) o).get("اسم"))
                    .equals(SahlRT.text(name))) return o;
        return null;
    }

    public static Object sceneEntities(Object sceneV) {
        return new ArrayList<>(entities(
                asMap(sceneV, "كيانات_مشهد", "__scene")));
    }

    public static Object stepScene(Object sceneV, Object dtV,
                                   Object... args) {
        Map<Object, Object> scene = asMap(sceneV, "خطوة_مشهد", "__scene");
        double dt = num(dtV, "خطوة_مشهد");
        if (dt < 0 || dt > 5)
            throw new RuntimeException("فرق وقت المشهد بين 0 و5 ثواني");
        int n = (int) clamp(args.length > 0
                ? num(args[0], "خطوة_مشهد") : 1, 1, 16);
        Map<Object, Object> bounds = dict("عرض", scene.get("عرض"),
                "ارتفاع", scene.get("ارتفاع"));
        List<Object> ents = entities(scene);
        long hits = 0;
        for (int s = 0; s < n; s++) {
            for (Object e : ents)
                SahlWave11Lang.stepPhysics(e, dt / n, bounds);
            for (int i = 0; i < ents.size(); i++)
                for (int j = i + 1; j < ents.size(); j++)
                    if (Boolean.TRUE.equals(SahlWave11Lang
                            .resolveCollision(ents.get(i), ents.get(j))))
                        hits++;
        }
        scene.put("وقت", norm(get(scene, "وقت", 0) + dt));
        return hits;
    }

    public static Object drawScene(Object sceneV) {
        Map<Object, Object> scene = asMap(sceneV, "رسم_مشهد", "__scene");
        SahlGame.GameView v = SahlGame.currentView("رسم_مشهد");
        if (v.canvas == null) return true;
        for (Object o : entities(scene)) {
            if (!(o instanceof Map)) continue;
            @SuppressWarnings("unchecked")
            Map<Object, Object> e = (Map<Object, Object>) o;
            float x = (float) get(e, "س", 0), y = (float) get(e, "ص", 0);
            float w = (float) get(e, "عرض", 40);
            float h = (float) get(e, "ارتفاع", 40);
            v.paint.setStyle(Paint.Style.FILL);
            v.paint.setShader(null);
            v.paint.setColor(SahlGame.color(e.get("لون"), 0xFF256B57));
            v.paint.setAlpha((int) (255 * v.drawAlpha));
            String shape = SahlRT.text(e.get("شكل"));
            if (shape.equals("دائرة") || shape.equals("circle")) {
                v.canvas.drawCircle(x + w / 2, y + h / 2,
                        Math.min(w, h) / 2, v.paint);
            } else if (shape.equals("مثلث") || shape.equals("triangle")) {
                Path p = new Path();
                p.moveTo(x + w / 2, y);
                p.lineTo(x + w, y + h);
                p.lineTo(x, y + h);
                p.close();
                v.canvas.drawPath(p, v.paint);
            } else if (shape.equals("نجمة") || shape.equals("star")) {
                v.canvas.drawPath(starPath(x + w / 2, y + h / 2,
                        Math.min(w, h) / 2, 0), v.paint);
            } else {
                v.canvas.drawRoundRect(new RectF(x, y, x + w, y + h),
                        8, 8, v.paint);
            }
        }
        v.paint.setAlpha(255);
        return true;
    }

    static Path starPath(float cx, float cy, float r, double rot) {
        Path p = new Path();
        for (int i = 0; i < 10; i++) {
            double ang = rot - Math.PI / 2 + i * Math.PI / 5;
            float rad = i % 2 == 0 ? r : r * 0.45f;
            float px = cx + (float) (Math.cos(ang) * rad);
            float py = cy + (float) (Math.sin(ang) * rad);
            if (i == 0) p.moveTo(px, py); else p.lineTo(px, py);
        }
        p.close();
        return p;
    }

    // ---------- جسيمات وكاميرا وبلاطات ----------
    static final class Lcg {
        long state;
        Lcg(long seed) { state = (seed & 0x7FFFFFFFL) | 1; }
        double next() {
            state = (state * 1103515245L + 12345L) & 0x7FFFFFFFL;
            return state / (double) 0x7FFFFFFFL;
        }
    }

    public static Object burstParticles(Object xV, Object yV,
                                        Object... args) {
        double x = num(xV, "جسيمات_انفجار"), y = num(yV, "جسيمات_انفجار");
        int count = (int) clamp(args.length > 0
                ? num(args[0], "جسيمات_انفجار") : 24, 1, 500);
        String color = args.length > 1 && args[1] != null
                ? SahlRT.text(args[1]) : "ذهبي";
        double speed = args.length > 2
                ? num(args[2], "جسيمات_انفجار") : 220;
        double life = Math.max(0.05, args.length > 3
                ? num(args[3], "جسيمات_انفجار") : 0.8);
        Lcg rnd = new Lcg((long) Math.abs(x * 31 + y * 17 + count * 101) + 7);
        List<Object> out = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            double ang = rnd.next() * Math.PI * 2;
            double sp = speed * (0.35 + 0.65 * rnd.next());
            out.add(dict("س", norm(x), "ص", norm(y),
                    "سرعة_س", norm(Math.cos(ang) * sp),
                    "سرعة_ص", norm(Math.sin(ang) * sp),
                    "عمر", norm(life * (0.5 + 0.5 * rnd.next())),
                    "عمر_كلي", norm(life),
                    "حجم", norm(2 + 4 * rnd.next()), "لون", color));
        }
        return out;
    }

    public static Object stepParticles(Object listV, Object dtV,
                                       Object... args) {
        if (!(listV instanceof List))
            throw new RuntimeException(
                    "«خطوة_جسيمات» محتاجة قائمة من جسيمات_انفجار");
        double dt = num(dtV, "خطوة_جسيمات");
        double g = args.length > 0 ? num(args[0], "خطوة_جسيمات") : 520;
        @SuppressWarnings("unchecked")
        List<Object> list = (List<Object>) listV;
        List<Object> alive = new ArrayList<>();
        for (Object o : list) {
            if (!(o instanceof Map)) continue;
            @SuppressWarnings("unchecked")
            Map<Object, Object> p = (Map<Object, Object>) o;
            double age = get(p, "عمر", 0) - dt;
            p.put("عمر", norm(age));
            if (age <= 0) continue;
            double vy = get(p, "سرعة_ص", 0) + g * dt;
            p.put("سرعة_ص", norm(vy));
            p.put("س", norm(get(p, "س", 0) + get(p, "سرعة_س", 0) * dt));
            p.put("ص", norm(get(p, "ص", 0) + vy * dt));
            alive.add(p);
        }
        list.clear();
        list.addAll(alive);
        return list;
    }

    public static Object drawParticles(Object listV) {
        SahlGame.GameView v = SahlGame.currentView("رسم_جسيمات");
        if (v.canvas == null || !(listV instanceof List)) return true;
        v.paint.setStyle(Paint.Style.FILL);
        v.paint.setShader(null);
        for (Object o : (List<?>) listV) {
            if (!(o instanceof Map)) continue;
            @SuppressWarnings("unchecked")
            Map<Object, Object> p = (Map<Object, Object>) o;
            double fade = clamp(get(p, "عمر", 0)
                    / Math.max(0.01, get(p, "عمر_كلي", 1)), 0, 1);
            v.paint.setColor(SahlGame.color(p.get("لون"), 0xFFC9A227));
            v.paint.setAlpha((int) (255 * fade * v.drawAlpha));
            v.canvas.drawCircle((float) get(p, "س", 0),
                    (float) get(p, "ص", 0),
                    (float) Math.max(1, get(p, "حجم", 3)), v.paint);
        }
        v.paint.setAlpha(255);
        return true;
    }

    /** عين_كاميرا(س، ص، تكبير؟): العالم يترسم مزاحاً ومكبّراً. */
    public static Object setCamera(Object xV, Object yV, Object... args) {
        SahlGame.GameView v = SahlGame.currentView("عين_كاميرا");
        v.camX = (float) num(xV, "عين_كاميرا");
        v.camY = (float) num(yV, "عين_كاميرا");
        v.camZoom = (float) clamp(args.length > 0
                ? num(args[0], "عين_كاميرا") : 1, 0.1, 8);
        if (v.canvas != null) {
            v.canvas.scale(v.camZoom, v.camZoom);
            v.canvas.translate(-v.camX, -v.camY);
        }
        return true;
    }

    public static Object resetCamera(Object... args) {
        SahlGame.GameView v = SahlGame.currentView("اعد_كاميرا");
        v.camX = 0; v.camY = 0; v.camZoom = 1f;
        if (v.canvas != null) {
            v.canvas.restore();
            v.canvas.save();
        }
        return true;
    }

    public static Object cameraShake(Object magV, Object timeV) {
        double m = num(magV, "اهتزاز_كاميرا");
        double t = num(timeV, "اهتزاز_كاميرا");
        List<Object> out = new ArrayList<>();
        out.add(norm(Math.sin(t * 61.7) * m));
        out.add(norm(Math.cos(t * 53.3) * m));
        return out;
    }

    public static Object makeTilemap(Object rowsV, Object tileV,
                                     Object... args) {
        if (!(rowsV instanceof List) || ((List<?>) rowsV).isEmpty())
            throw new RuntimeException("«خريطة_بلاطات» محتاجة قائمة "
                    + "نصوص، مثال [\"####\", \"#..#\"]");
        List<Object> rows = new ArrayList<>();
        int cols = 0;
        for (Object r : (List<?>) rowsV) {
            String row = SahlRT.text(r);
            rows.add(row);
            cols = Math.max(cols, row.length());
        }
        Object palette = args.length > 0 && args[0] instanceof Map
                ? args[0] : new LinkedHashMap<>();
        return dict("__tilemap", true, "صفوف", rows,
                "بلاطة", norm(Math.max(1, num(tileV, "خريطة_بلاطات"))),
                "ألوان", palette, "أعمدة", (long) cols,
                "أسطر", (long) rows.size());
    }

    public static Object tileAt(Object mapV, Object pxV, Object pyV) {
        Map<Object, Object> map = asMap(mapV, "بلاطة_عند", "__tilemap");
        double t = get(map, "بلاطة", 32);
        int col = (int) Math.floor(num(pxV, "بلاطة_عند") / t);
        int row = (int) Math.floor(num(pyV, "بلاطة_عند") / t);
        List<?> rows = (List<?>) map.get("صفوف");
        if (row < 0 || row >= rows.size()) return "";
        String r = SahlRT.text(rows.get(row));
        if (col < 0 || col >= r.length()) return "";
        return r.substring(col, col + 1);
    }

    public static Object tileSolid(Object mapV, Object pxV, Object pyV) {
        Map<Object, Object> map = asMap(mapV, "هل_بلاطة_صلبة",
                "__tilemap");
        String ch = SahlRT.text(tileAt(map, pxV, pyV));
        if (ch.isEmpty()) return false;
        Object palette = map.get("ألوان");
        if (palette instanceof Map) {
            Object spec = ((Map<?, ?>) palette).get(ch);
            if (spec instanceof Map
                    && ((Map<?, ?>) spec).containsKey("صلب"))
                return Boolean.TRUE.equals(((Map<?, ?>) spec).get("صلب"));
        }
        return "#%@=X".contains(ch);
    }

    public static Object drawTilemap(Object mapV, Object xV, Object yV) {
        Map<Object, Object> map = asMap(mapV, "رسم_بلاطات", "__tilemap");
        SahlGame.GameView v = SahlGame.currentView("رسم_بلاطات");
        if (v.canvas == null) return true;
        float ox = (float) num(xV, "رسم_بلاطات");
        float oy = (float) num(yV, "رسم_بلاطات");
        float t = (float) get(map, "بلاطة", 32);
        Object palette = map.get("ألوان");
        v.paint.setStyle(Paint.Style.FILL);
        v.paint.setShader(null);
        List<?> rows = (List<?>) map.get("صفوف");
        for (int r = 0; r < rows.size(); r++) {
            String row = SahlRT.text(rows.get(r));
            for (int c = 0; c < row.length(); c++) {
                String ch = row.substring(c, c + 1);
                if (ch.equals(".") || ch.equals(" ")) continue;
                Object colorSpec = palette instanceof Map
                        ? ((Map<?, ?>) palette).get(ch) : null;
                if (colorSpec instanceof Map)
                    colorSpec = ((Map<?, ?>) colorSpec).get("لون");
                int fallback = "#%@=X".contains(ch)
                        ? 0xFF3E5648 : 0xFF8FC7B0;
                v.paint.setColor(SahlGame.color(colorSpec, fallback));
                v.paint.setAlpha((int) (255 * v.drawAlpha));
                v.canvas.drawRoundRect(new RectF(ox + c * t + 1,
                        oy + r * t + 1, ox + (c + 1) * t - 1,
                        oy + (r + 1) * t - 1), 4, 4, v.paint);
            }
        }
        v.paint.setAlpha(255);
        return true;
    }

    public static Object animFrame(Object timeV, Object fpsV,
                                   Object countV, Object... args) {
        double t = Math.max(0, num(timeV, "اطار_حركة"));
        double fps = Math.max(0.01, num(fpsV, "اطار_حركة"));
        long count = Math.max(1, (long) num(countV, "اطار_حركة"));
        long idx = (long) (t * fps);
        boolean loop = args.length == 0 || SahlRT.truthy(args[0]);
        return loop ? idx % count : Math.min(idx, count - 1);
    }

    // ---------- رسم متقدم (جوه عند_رسم) ----------
    static void applyAlpha(SahlGame.GameView v, Object alphaV) {
        double a = alphaV instanceof Number
                ? clamp(((Number) alphaV).doubleValue(), 0, 1) : 1;
        v.paint.setAlpha((int) (255 * a * v.drawAlpha));
    }

    public static Object drawSpriteFrame(Object path, Object xV,
            Object yV, Object wV, Object hV, Object colsV,
            Object rowsV, Object frameV, Object... args) {
        SahlGame.GameView v = SahlGame.currentView("رسم_سبرايت_مقطوع");
        if (v.canvas == null) return true;
        float x = (float) num(xV, "رسم_سبرايت_مقطوع");
        float y = (float) num(yV, "رسم_سبرايت_مقطوع");
        float w = (float) num(wV, "رسم_سبرايت_مقطوع");
        float h = (float) num(hV, "رسم_سبرايت_مقطوع");
        int cols = Math.max(1, (int) num(colsV, "رسم_سبرايت_مقطوع"));
        int rows = Math.max(1, (int) num(rowsV, "رسم_سبرايت_مقطوع"));
        int frame = (int) num(frameV, "رسم_سبرايت_مقطوع");
        frame = ((frame % (cols * rows)) + cols * rows) % (cols * rows);
        Bitmap b = v.bitmap(SahlRT.text(path));
        v.paint.setShader(null);
        if (b == null) {
            v.paint.setStyle(Paint.Style.FILL);
            v.paint.setColor(0xFF8A938E);
            applyAlpha(v, args.length > 0 ? args[0] : null);
            v.canvas.drawRoundRect(new RectF(x, y, x + w, y + h),
                    6, 6, v.paint);
        } else {
            int cw = b.getWidth() / cols, ch = b.getHeight() / rows;
            int sx = (frame % cols) * cw, sy = (frame / cols) * ch;
            applyAlpha(v, args.length > 0 ? args[0] : null);
            v.canvas.drawBitmap(b, new Rect(sx, sy, sx + cw, sy + ch),
                    new RectF(x, y, x + w, y + h), v.paint);
        }
        v.paint.setAlpha(255);
        return true;
    }

    public static Object drawImageRotated(Object path, Object xV,
            Object yV, Object wV, Object hV, Object angleV,
            Object... args) {
        SahlGame.GameView v = SahlGame.currentView("رسم_صورة_مدورة");
        if (v.canvas == null) return true;
        float x = (float) num(xV, "رسم_صورة_مدورة");
        float y = (float) num(yV, "رسم_صورة_مدورة");
        float w = (float) num(wV, "رسم_صورة_مدورة");
        float h = (float) num(hV, "رسم_صورة_مدورة");
        v.canvas.save();
        v.canvas.rotate((float) num(angleV, "رسم_صورة_مدورة"),
                x + w / 2, y + h / 2);
        Bitmap b = v.bitmap(SahlRT.text(path));
        v.paint.setShader(null);
        applyAlpha(v, args.length > 0 ? args[0] : null);
        if (b == null) {
            v.paint.setStyle(Paint.Style.FILL);
            v.paint.setColor(0xFF8A938E);
            v.canvas.drawRoundRect(new RectF(x, y, x + w, y + h),
                    6, 6, v.paint);
        } else {
            v.canvas.drawBitmap(b, null, new RectF(x, y, x + w, y + h),
                    v.paint);
        }
        v.canvas.restore();
        v.paint.setAlpha(255);
        return true;
    }

    public static Object drawRectRotated(Object xV, Object yV, Object wV,
            Object hV, Object angleV, Object... args) {
        SahlGame.GameView v = SahlGame.currentView("رسم_مستطيل_مدور");
        if (v.canvas == null) return true;
        float x = (float) num(xV, "رسم_مستطيل_مدور");
        float y = (float) num(yV, "رسم_مستطيل_مدور");
        float w = (float) num(wV, "رسم_مستطيل_مدور");
        float h = (float) num(hV, "رسم_مستطيل_مدور");
        float radius = args.length > 1 && args[1] instanceof Number
                ? (float) num(args[1], "رسم_مستطيل_مدور") : 8;
        v.canvas.save();
        v.canvas.rotate((float) num(angleV, "رسم_مستطيل_مدور"),
                x + w / 2, y + h / 2);
        v.paint.setStyle(Paint.Style.FILL);
        v.paint.setShader(null);
        v.paint.setColor(SahlGame.color(
                args.length > 0 ? args[0] : null, 0xFF256B57));
        v.paint.setAlpha((int) (255 * v.drawAlpha));
        v.canvas.drawRoundRect(new RectF(x, y, x + w, y + h),
                radius, radius, v.paint);
        v.canvas.restore();
        v.paint.setAlpha(255);
        return true;
    }

    public static Object drawArc(Object xV, Object yV, Object rV,
            Object startV, Object sweepV, Object... args) {
        SahlGame.GameView v = SahlGame.currentView("رسم_قوس");
        if (v.canvas == null) return true;
        float x = (float) num(xV, "رسم_قوس"), y = (float) num(yV, "رسم_قوس");
        float r = Math.abs((float) num(rV, "رسم_قوس"));
        v.paint.setStyle(Paint.Style.STROKE);
        v.paint.setStrokeCap(Paint.Cap.ROUND);
        v.paint.setStrokeWidth(args.length > 1
                && args[1] instanceof Number
                ? (float) num(args[1], "رسم_قوس") : 6);
        v.paint.setShader(null);
        v.paint.setColor(SahlGame.color(
                args.length > 0 ? args[0] : null, 0xFFC9A227));
        v.paint.setAlpha((int) (255 * v.drawAlpha));
        v.canvas.drawArc(new RectF(x - r, y - r, x + r, y + r),
                (float) num(startV, "رسم_قوس"),
                (float) num(sweepV, "رسم_قوس"), false, v.paint);
        v.paint.setAlpha(255);
        return true;
    }

    public static Object drawPolygon(Object pointsV, Object... args) {
        SahlGame.GameView v = SahlGame.currentView("رسم_مضلع");
        if (!(pointsV instanceof List)
                || ((List<?>) pointsV).size() < 3)
            throw new RuntimeException(
                    "«رسم_مضلع» محتاج نقاط [[س،ص], ...] (3 على الأقل)");
        if (v.canvas == null) return true;
        Path p = new Path();
        boolean first = true;
        for (Object o : (List<?>) pointsV) {
            if (!(o instanceof List) || ((List<?>) o).size() < 2)
                throw new RuntimeException("كل نقطة مضلع [س، ص]");
            float px = (float) num(((List<?>) o).get(0), "رسم_مضلع");
            float py = (float) num(((List<?>) o).get(1), "رسم_مضلع");
            if (first) { p.moveTo(px, py); first = false; }
            else p.lineTo(px, py);
        }
        p.close();
        boolean filled = args.length < 2 || SahlRT.truthy(args[1]);
        v.paint.setStyle(filled ? Paint.Style.FILL : Paint.Style.STROKE);
        v.paint.setStrokeWidth(3);
        v.paint.setShader(null);
        v.paint.setColor(SahlGame.color(
                args.length > 0 ? args[0] : null, 0xFF256B57));
        v.paint.setAlpha((int) (255 * v.drawAlpha));
        v.canvas.drawPath(p, v.paint);
        v.paint.setAlpha(255);
        return true;
    }

    public static Object drawGradient(Object xV, Object yV, Object wV,
            Object hV, Object c1, Object c2, Object... args) {
        SahlGame.GameView v = SahlGame.currentView("رسم_تدرج");
        if (v.canvas == null) return true;
        float x = (float) num(xV, "رسم_تدرج"), y = (float) num(yV, "رسم_تدرج");
        float w = (float) num(wV, "رسم_تدرج"), h = (float) num(hV, "رسم_تدرج");
        String dir = args.length > 0 ? SahlRT.text(args[0]) : "راسي";
        boolean horiz = dir.equals("افقي") || dir.equals("أفقي")
                || dir.equals("horizontal");
        v.paint.setStyle(Paint.Style.FILL);
        v.paint.setShader(new LinearGradient(x, y,
                horiz ? x + w : x, horiz ? y : y + h,
                SahlGame.color(c1, 0xFF256B57),
                SahlGame.color(c2, 0xFF8FC7B0), Shader.TileMode.CLAMP));
        v.paint.setAlpha((int) (255 * v.drawAlpha));
        v.canvas.drawRoundRect(new RectF(x, y, x + w, y + h),
                10, 10, v.paint);
        v.paint.setShader(null);
        v.paint.setAlpha(255);
        return true;
    }

    public static Object setDrawAlpha(Object alphaV) {
        SahlGame.GameView v = SahlGame.currentView("شفافية_رسم");
        v.drawAlpha = (float) clamp(num(alphaV, "شفافية_رسم"), 0, 1);
        return true;
    }

    public static Object measureGameText(Object text, Object... args) {
        SahlGame.GameView v = SahlGame.currentView("عرض_نص_لعبة");
        float size = args.length > 0 ? (float) num(args[0], "عرض_نص_لعبة")
                : 18;
        v.paint.setTextSize(size);
        v.paint.setTypeface(SahlUI.font(false));
        return norm(v.paint.measureText(SahlRT.text(text)));
    }

    public static Object onMultiTouch(Object board, Object fn) {
        return SahlGame.onMultiTouch(board, fn);
    }

    public static Object simulateMultiTouch(Object board, Object points,
                                            Object... args) {
        return SahlGame.simulateMultiTouch(board, points, args);
    }

    // ---------- فيزياء أعمق (نقية، نفس المفسر) ----------
    public static Object circleRectCollide(Object cxV, Object cyV,
            Object rV, Object xV, Object yV, Object wV, Object hV) {
        double cx = num(cxV, "تصادم_دائرة_مستطيل");
        double cy = num(cyV, "تصادم_دائرة_مستطيل");
        double r = Math.abs(num(rV, "تصادم_دائرة_مستطيل"));
        double x = num(xV, "تصادم_دائرة_مستطيل");
        double y = num(yV, "تصادم_دائرة_مستطيل");
        double nx = clamp(cx, x, x + num(wV, "تصادم_دائرة_مستطيل"));
        double ny = clamp(cy, y, y + num(hV, "تصادم_دائرة_مستطيل"));
        return (cx - nx) * (cx - nx) + (cy - ny) * (cy - ny) <= r * r;
    }

    public static Object reflectVelocity(Object vxV, Object vyV,
            Object nxV, Object nyV, Object... args) {
        double vx = num(vxV, "انعكاس_سرعة"), vy = num(vyV, "انعكاس_سرعة");
        double nx = num(nxV, "انعكاس_سرعة"), ny = num(nyV, "انعكاس_سرعة");
        double rest = clamp(args.length > 0
                ? num(args[0], "انعكاس_سرعة") : 1, 0, 1);
        double len = Math.hypot(nx, ny);
        if (len == 0) throw new RuntimeException(
                "اتجاه الانعكاس (العمودي) مينفعش يكون صفر");
        nx /= len; ny /= len;
        double dot = vx * nx + vy * ny;
        List<Object> out = new ArrayList<>();
        out.add(norm(vx - (1 + rest) * dot * nx));
        out.add(norm(vy - (1 + rest) * dot * ny));
        return out;
    }

    public static Object springBodies(Object aV, Object bV, Object restV,
            Object stiffV, Object... args) {
        Map<Object, Object> a = asMap(aV, "نابض_فيزياء", "__body");
        Map<Object, Object> b = asMap(bV, "نابض_فيزياء", "__body");
        double rest = num(restV, "نابض_فيزياء");
        double k = num(stiffV, "نابض_فيزياء");
        double dt = args.length > 0 ? num(args[0], "نابض_فيزياء") : 1.0 / 60;
        double ax = get(a, "س", 0) + get(a, "عرض", 0) / 2;
        double ay = get(a, "ص", 0) + get(a, "ارتفاع", 0) / 2;
        double bx = get(b, "س", 0) + get(b, "عرض", 0) / 2;
        double by = get(b, "ص", 0) + get(b, "ارتفاع", 0) / 2;
        double dx = bx - ax, dy = by - ay;
        double dist = Math.hypot(dx, dy);
        if (dist == 0) dist = 0.0001;
        double force = k * (dist - rest);
        double fx = force * dx / dist, fy = force * dy / dist;
        if (!Boolean.TRUE.equals(a.get("ثابت")))
            SahlWave11Lang.applyForce(a, fx, fy, dt);
        if (!Boolean.TRUE.equals(b.get("ثابت")))
            SahlWave11Lang.applyForce(b, -fx, -fy, dt);
        return norm(dist);
    }

    public static Object raycast(Object xV, Object yV, Object dxV,
                                 Object dyV, Object bodiesV) {
        double x = num(xV, "شعاع_فيزياء"), y = num(yV, "شعاع_فيزياء");
        double dx = num(dxV, "شعاع_فيزياء"), dy = num(dyV, "شعاع_فيزياء");
        if (dx == 0 && dy == 0) throw new RuntimeException(
                "اتجاه الشعاع مينفعش يكون صفر");
        if (!(bodiesV instanceof List)) throw new RuntimeException(
                "«شعاع_فيزياء» محتاج قائمة أجسام/كيانات");
        double bestT = Double.POSITIVE_INFINITY;
        Map<?, ?> best = null;
        for (Object o : (List<?>) bodiesV) {
            if (!(o instanceof Map)) continue;
            Map<?, ?> body = (Map<?, ?>) o;
            if (!(body.get("س") instanceof Number)) continue;
            double bx = ((Number) body.get("س")).doubleValue();
            double by = ((Number) body.get("ص")).doubleValue();
            double bw = body.get("عرض") instanceof Number
                    ? ((Number) body.get("عرض")).doubleValue() : 0;
            double bh = body.get("ارتفاع") instanceof Number
                    ? ((Number) body.get("ارتفاع")).doubleValue() : 0;
            double tmin = 0, tmax = Double.POSITIVE_INFINITY;
            boolean ok = true;
            double[][] axes = {{x, dx, bx, bx + bw}, {y, dy, by, by + bh}};
            for (double[] axis : axes) {
                if (axis[1] == 0) {
                    if (axis[0] < axis[2] || axis[0] > axis[3]) {
                        ok = false; break;
                    }
                } else {
                    double t1 = (axis[2] - axis[0]) / axis[1];
                    double t2 = (axis[3] - axis[0]) / axis[1];
                    tmin = Math.max(tmin, Math.min(t1, t2));
                    tmax = Math.min(tmax, Math.max(t1, t2));
                    if (tmin > tmax) { ok = false; break; }
                }
            }
            if (ok && tmin < bestT) { bestT = tmin; best = body; }
        }
        if (best == null)
            return dict("اصاب", false, "hit", false, "مسافة", -1L,
                    "distance", -1L);
        double dist = bestT * Math.hypot(dx, dy);
        Object name = best.get("اسم");
        return dict("اصاب", true, "hit", true, "مسافة", norm(dist),
                "distance", norm(dist), "س", norm(x + dx * bestT),
                "ص", norm(y + dy * bestT),
                "اسم", name == null ? "" : name);
    }

    public static Object stepPhysicsFine(Object body, Object dtV,
            Object bounds, Object... args) {
        int n = (int) clamp(args.length > 0
                ? num(args[0], "خطوة_فيزياء_دقيقة") : 4, 1, 32);
        double dt = num(dtV, "خطوة_فيزياء_دقيقة");
        for (int i = 0; i < n; i++)
            SahlWave11Lang.stepPhysics(body, dt / n, bounds);
        return body;
    }

    public static Object moveTowards(Object xV, Object yV, Object txV,
            Object tyV, Object speedV, Object dtV) {
        double x = num(xV, "حرك_نحو"), y = num(yV, "حرك_نحو");
        double tx = num(txV, "حرك_نحو"), ty = num(tyV, "حرك_نحو");
        double step = Math.abs(num(speedV, "حرك_نحو"))
                * Math.max(0, num(dtV, "حرك_نحو"));
        double dx = tx - x, dy = ty - y;
        double dist = Math.hypot(dx, dy);
        List<Object> out = new ArrayList<>();
        if (dist == 0 || step >= dist) {
            out.add(norm(tx)); out.add(norm(ty)); out.add(true);
        } else {
            out.add(norm(x + dx / dist * step));
            out.add(norm(y + dy / dist * step));
            out.add(false);
        }
        return out;
    }

    public static Object easing(Object nameV, Object tV) {
        String name = SahlRT.text(nameV).trim();
        double t = clamp(num(tV, "منحنى_حركة"), 0, 1);
        double v;
        switch (name) {
            case "خطي": case "linear": v = t; break;
            case "دخول": case "ease_in": v = t * t * t; break;
            case "خروج": case "ease_out":
                v = 1 - Math.pow(1 - t, 3); break;
            case "دخول_خروج": case "ease_in_out":
                v = t < 0.5 ? 4 * t * t * t
                        : 1 - Math.pow(-2 * t + 2, 3) / 2; break;
            case "ارتداد": case "bounce": {
                double u = t;
                if (u < 1 / 2.75) v = 7.5625 * u * u;
                else if (u < 2 / 2.75) {
                    u -= 1.5 / 2.75; v = 7.5625 * u * u + 0.75;
                } else if (u < 2.5 / 2.75) {
                    u -= 2.25 / 2.75; v = 7.5625 * u * u + 0.9375;
                } else {
                    u -= 2.625 / 2.75; v = 7.5625 * u * u + 0.984375;
                }
                break;
            }
            case "مرن": case "elastic":
                v = t == 1 ? 1 : t == 0 ? 0
                        : Math.pow(2, -10 * t) * Math.sin(
                                (t * 10 - 0.75) * (2 * Math.PI / 3)) + 1;
                break;
            default:
                throw new RuntimeException("منحنى حركة مش معروف «" + name
                        + "» — خطي/دخول/خروج/دخول_خروج/ارتداد/مرن");
        }
        return norm(v);
    }

    public static Object angleTowards(Object xV, Object yV, Object txV,
                                      Object tyV) {
        return norm(Math.toDegrees(Math.atan2(
                num(tyV, "زاوية_نحو") - num(yV, "زاوية_نحو"),
                num(txV, "زاوية_نحو") - num(xV, "زاوية_نحو"))));
    }

    public static Object rotateTowards(Object curV, Object targetV,
                                       Object stepV) {
        double current = num(curV, "دوران_نحو");
        double target = num(targetV, "دوران_نحو");
        double step = Math.abs(num(stepV, "دوران_نحو"));
        double diff = ((target - current + 180) % 360 + 360) % 360 - 180;
        if (Math.abs(diff) <= step) return norm(((target % 360) + 360) % 360);
        double next = current + (diff > 0 ? step : -step);
        return norm(((next % 360) + 360) % 360);
    }

    // ---------- صوت: موجات ولحن وانفجار ----------
    static String waveName(Object v) {
        String s = v == null ? "جيبية" : SahlRT.text(v).trim();
        switch (s) {
            case "جيبية": case "sine": return "sine";
            case "مربعة": case "square": return "square";
            case "مثلثة": case "triangle": return "triangle";
            case "منشار": case "sawtooth": return "sawtooth";
            case "ضوضاء": case "noise": return "noise";
            default:
                throw new RuntimeException("موجة صوت مش معروفة «" + s
                        + "» — جيبية/مربعة/مثلثة/منشار/ضوضاء");
        }
    }

    public static Object waveSample(Object nameV, Object phaseV,
                                    Object... args) {
        String wave = waveName(nameV);
        double p = num(phaseV, "عينة_موجة") % 1.0;
        if (p < 0) p += 1;
        double v;
        switch (wave) {
            case "square": v = p < 0.5 ? 1 : -1; break;
            case "triangle": v = -(4 * Math.abs(p - 0.5) - 1); break;
            case "sawtooth": v = 2 * p - 1; break;
            case "noise":
                v = new Lcg((long) (p * 100000) + 13).next() * 2 - 1;
                break;
            default: v = Math.sin(p * Math.PI * 2);
        }
        return norm(v);
    }

    static void playSamples(final short[] samples) {
        Thread t = new Thread(() -> {
            AudioTrack track = null;
            try {
                int minBuf = AudioTrack.getMinBufferSize(44100,
                        AudioFormat.CHANNEL_OUT_STEREO,
                        AudioFormat.ENCODING_PCM_16BIT);
                track = new AudioTrack.Builder()
                        .setAudioAttributes(new AudioAttributes.Builder()
                                .setUsage(AudioAttributes.USAGE_GAME)
                                .setContentType(
                                        AudioAttributes.CONTENT_TYPE_SONIFICATION)
                                .build())
                        .setAudioFormat(new AudioFormat.Builder()
                                .setSampleRate(44100)
                                .setChannelMask(
                                        AudioFormat.CHANNEL_OUT_STEREO)
                                .setEncoding(
                                        AudioFormat.ENCODING_PCM_16BIT)
                                .build())
                        .setBufferSizeInBytes(Math.max(minBuf,
                                samples.length * 2))
                        .build();
                track.play();
                track.write(samples, 0, samples.length);
                Thread.sleep(samples.length / 2 * 1000L / 44100 + 60);
            } catch (Exception ignored) {
            } finally {
                if (track != null) {
                    try { track.stop(); } catch (Exception ignored) {}
                    track.release();
                }
            }
        }, "sahl-wave21-audio");
        t.setDaemon(true);
        t.start();
    }

    static short[] synth(List<double[]> notes, String wave, double vol,
                         double pan, boolean noiseDecay) {
        int total = 0;
        for (double[] n : notes) total += (int) (44100 * n[1] / 1000);
        short[] out = new short[Math.max(2, total * 2)];
        double leftGain = vol * (pan <= 0 ? 1 : 1 - pan);
        double rightGain = vol * (pan >= 0 ? 1 : 1 + pan);
        Lcg noise = new Lcg(4242);
        int pos = 0;
        for (double[] note : notes) {
            int frames = (int) (44100 * note[1] / 1000);
            for (int i = 0; i < frames && pos + 1 < out.length; i++) {
                double phase = note[0] * i / 44100.0;
                double sample;
                if (noiseDecay) {
                    double decay = 1.0 - (double) i / Math.max(1, frames);
                    sample = (noise.next() * 2 - 1) * decay * decay;
                } else if (note[0] <= 0) {
                    sample = 0;
                } else {
                    double env = Math.min(1, Math.min(i, frames - i)
                            / (0.01 * 44100));
                    sample = ((Number) waveSample(wave, phase))
                            .doubleValue() * Math.max(0, env);
                }
                out[pos++] = (short) clamp(sample * leftGain * 32767,
                        -32768, 32767);
                out[pos++] = (short) clamp(sample * rightGain * 32767,
                        -32768, 32767);
            }
        }
        return out;
    }

    /** نغمة_موجة(تردد، ملي؟، موجة؟، حجم؟، توازن؟) توازن -1 شمال..1 يمين. */
    public static Object waveTone(Object freqV, Object... args) {
        double freq = clamp(num(freqV, "نغمة_موجة"), 20, 8000);
        double ms = clamp(args.length > 0
                ? num(args[0], "نغمة_موجة") : 200, 10, 4000);
        String wave = waveName(args.length > 1 ? args[1] : null);
        double vol = clamp(args.length > 2
                ? num(args[2], "نغمة_موجة") : 0.7, 0, 1);
        double pan = clamp(args.length > 3
                ? num(args[3], "نغمة_موجة") : 0, -1, 1);
        List<double[]> notes = new ArrayList<>();
        notes.add(new double[]{freq, ms});
        playSamples(synth(notes, wave, vol, pan, false));
        return dict("تردد", norm(freq), "مدة", norm(ms), "موجة", wave,
                "حجم", vol, "توازن", pan);
    }

    public static Object gameMelody(Object notesV, Object... args) {
        if (!(notesV instanceof List) || ((List<?>) notesV).isEmpty())
            throw new RuntimeException(
                    "«لحن_لعبة» محتاج قائمة نغمات [[تردد، ملي], ...]");
        List<double[]> notes = new ArrayList<>();
        double total = 0;
        for (Object o : (List<?>) notesV) {
            double freq, ms;
            if (o instanceof Map) {
                Map<?, ?> m = (Map<?, ?>) o;
                Object f = m.containsKey("تردد") ? m.get("تردد")
                        : m.get("freq");
                Object d = m.containsKey("مدة") ? m.get("مدة")
                        : m.get("ms");
                freq = f instanceof Number ? ((Number) f).doubleValue() : 0;
                ms = d instanceof Number ? ((Number) d).doubleValue() : 150;
            } else if (o instanceof List && ((List<?>) o).size() >= 2) {
                freq = num(((List<?>) o).get(0), "لحن_لعبة");
                ms = num(((List<?>) o).get(1), "لحن_لعبة");
            } else {
                throw new RuntimeException(
                        "كل نغمة [تردد، مدة_ملي] أو {تردد، مدة}");
            }
            freq = clamp(freq, 0, 8000);
            ms = clamp(ms, 10, 4000);
            notes.add(new double[]{freq, ms});
            total += ms;
        }
        String wave = waveName(args.length > 0 ? args[0] : null);
        double vol = clamp(args.length > 1
                ? num(args[1], "لحن_لعبة") : 0.7, 0, 1);
        playSamples(synth(notes, wave, vol, 0, false));
        return dict("نغمات", (long) notes.size(), "مدة_كلية", norm(total),
                "موجة", wave);
    }

    public static Object explosionSound(Object... args) {
        double ms = clamp(args.length > 0
                ? num(args[0], "صوت_انفجار") : 600, 50, 4000);
        double vol = clamp(args.length > 1
                ? num(args[1], "صوت_انفجار") : 0.9, 0, 1);
        List<double[]> notes = new ArrayList<>();
        notes.add(new double[]{0, ms});
        playSamples(synth(notes, "noise", vol, 0, true));
        return dict("مدة", norm(ms), "موجة", "noise");
    }

    // ---------- صورة: مرشحات وقلب وألوان ----------
    static File appFile(String path, String name) {
        if (path == null || path.trim().isEmpty()
                || path.contains(".."))
            throw new RuntimeException("«" + name
                    + "» محتاجة اسم ملف نسبي جوه التطبيق");
        Context c = SahlRT.activity;
        File base = c != null ? c.getFilesDir() : new File(".");
        return new File(base, path.trim());
    }

    static Bitmap loadBitmap(String path, String name) {
        File f = appFile(path, name);
        Bitmap b = f.exists() ? BitmapFactory.decodeFile(f.getPath())
                : null;
        if (b == null && SahlRT.activity != null) {
            String[] tries = path.contains("/")
                    ? new String[]{path}
                    : new String[]{"images/" + path, path};
            for (String t : tries) {
                try (InputStream in = SahlRT.activity.getAssets()
                        .open(t)) {
                    b = BitmapFactory.decodeStream(in);
                    if (b != null) break;
                } catch (Exception ignored) {}
            }
        }
        if (b == null)
            throw new RuntimeException("«" + name + "» ملقتش صورة «"
                    + path + "» في ملفات التطبيق ولا assets");
        if ((long) b.getWidth() * b.getHeight() > 40_000_000L)
            throw new RuntimeException("الصورة أكبر من حد 40 مليون بكسل");
        return b.copy(Bitmap.Config.ARGB_8888, true);
    }

    static Object saveBitmap(Bitmap b, String path, String name,
                             String extraKey, Object extraVal) {
        File f = appFile(path, name);
        if (f.getParentFile() != null) f.getParentFile().mkdirs();
        Bitmap.CompressFormat fmt = path.toLowerCase().endsWith(".jpg")
                || path.toLowerCase().endsWith(".jpeg")
                ? Bitmap.CompressFormat.JPEG
                : path.toLowerCase().endsWith(".webp")
                        ? Bitmap.CompressFormat.WEBP
                        : Bitmap.CompressFormat.PNG;
        try (FileOutputStream out = new FileOutputStream(f)) {
            if (!b.compress(fmt, 92, out))
                throw new RuntimeException("مش قادر أحفظ الصورة «"
                        + path + "»");
        } catch (java.io.IOException e) {
            throw new RuntimeException("مش قادر أحفظ الصورة «" + path
                    + "»: " + e.getMessage());
        }
        Map<Object, Object> result = dict("ناجح", true, "ok", true,
                "مسار", path, "عرض", (long) b.getWidth(),
                "ارتفاع", (long) b.getHeight());
        if (extraKey != null) result.put(extraKey, extraVal);
        return result;
    }

    static String filterOp(Object v) {
        String s = SahlRT.text(v).trim();
        switch (s) {
            case "رمادي": case "gray": return "gray";
            case "عكس": case "invert": return "invert";
            case "سطوع": case "brightness": return "brightness";
            case "تباين": case "contrast": return "contrast";
            case "تشبع": case "saturation": return "saturation";
            case "ضبابية": case "blur": return "blur";
            case "حدة": case "sharpen": return "sharpen";
            default:
                throw new RuntimeException("مرشح صورة مش معروف «" + s
                        + "» — رمادي/عكس/سطوع/تباين/تشبع/ضبابية/حدة");
        }
    }

    public static Object filterImage(Object src, Object dst, Object opV,
                                     Object... args) {
        String op = filterOp(opV);
        double value = args.length > 0 ? num(args[0], "مرشح_صورة")
                : (op.equals("contrast") || op.equals("saturation")
                        || op.equals("blur") ? 1 : 0);
        Bitmap b = loadBitmap(SahlRT.text(src), "مرشح_صورة");
        int w = b.getWidth(), h = b.getHeight();
        int[] px = new int[w * h];
        b.getPixels(px, 0, w, 0, 0, w, h);
        int[] out = px.clone();
        if (op.equals("blur") || op.equals("sharpen")) {
            int radius = op.equals("blur")
                    ? (int) clamp(value, 1, 8) : 1;
            for (int yy = 0; yy < h; yy++)
                for (int xx = 0; xx < w; xx++) {
                    int i = yy * w + xx;
                    if (op.equals("blur")) {
                        long sr = 0, sg = 0, sb = 0;
                        int n = 0;
                        for (int dy = -radius; dy <= radius; dy++)
                            for (int dx = -radius; dx <= radius; dx++) {
                                int sx = (int) clamp(xx + dx, 0, w - 1);
                                int sy = (int) clamp(yy + dy, 0, h - 1);
                                int c = px[sy * w + sx];
                                sr += Color.red(c); sg += Color.green(c);
                                sb += Color.blue(c); n++;
                            }
                        out[i] = Color.argb(Color.alpha(px[i]),
                                (int) (sr / n), (int) (sg / n),
                                (int) (sb / n));
                    } else {
                        int[] ch = new int[3];
                        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                        for (int c = 0; c < 3; c++) {
                            int center = channel(px[i], c) * 5;
                            for (int[] d : dirs) {
                                int sx = (int) clamp(xx + d[0], 0, w - 1);
                                int sy = (int) clamp(yy + d[1], 0, h - 1);
                                center -= channel(px[sy * w + sx], c);
                            }
                            ch[c] = (int) clamp(center, 0, 255);
                        }
                        out[i] = Color.argb(Color.alpha(px[i]),
                                ch[0], ch[1], ch[2]);
                    }
                }
        } else {
            for (int i = 0; i < px.length; i++) {
                int r = Color.red(px[i]), g = Color.green(px[i]);
                int bl = Color.blue(px[i]);
                switch (op) {
                    case "gray": {
                        int v = (int) (0.299 * r + 0.587 * g + 0.114 * bl);
                        r = g = bl = v; break;
                    }
                    case "invert":
                        r = 255 - r; g = 255 - g; bl = 255 - bl; break;
                    case "brightness": {
                        int d = (int) clamp(value, -255, 255);
                        r += d; g += d; bl += d; break;
                    }
                    case "contrast": {
                        double f = clamp(value, 0, 4);
                        r = (int) ((r - 128) * f + 128);
                        g = (int) ((g - 128) * f + 128);
                        bl = (int) ((bl - 128) * f + 128);
                        break;
                    }
                    default: { // saturation
                        double f = clamp(value, 0, 4);
                        double gray = 0.299 * r + 0.587 * g + 0.114 * bl;
                        r = (int) (gray + (r - gray) * f);
                        g = (int) (gray + (g - gray) * f);
                        bl = (int) (gray + (bl - gray) * f);
                    }
                }
                out[i] = Color.argb(Color.alpha(px[i]),
                        (int) clamp(r, 0, 255), (int) clamp(g, 0, 255),
                        (int) clamp(bl, 0, 255));
            }
        }
        b.setPixels(out, 0, w, 0, 0, w, h);
        return saveBitmap(b, SahlRT.text(dst), "مرشح_صورة", "مرشح", op);
    }

    static int channel(int color, int c) {
        return c == 0 ? Color.red(color)
                : c == 1 ? Color.green(color) : Color.blue(color);
    }

    public static Object flipImage(Object src, Object dst, Object dirV) {
        String dir = SahlRT.text(dirV).trim();
        boolean horiz;
        if (dir.equals("افقي") || dir.equals("أفقي")
                || dir.equals("horizontal")) horiz = true;
        else if (dir.equals("راسي") || dir.equals("رأسي")
                || dir.equals("vertical")) horiz = false;
        else throw new RuntimeException("اتجاه القلب افقي أو راسي");
        Bitmap b = loadBitmap(SahlRT.text(src), "اقلب_صورة");
        android.graphics.Matrix m = new android.graphics.Matrix();
        m.preScale(horiz ? -1 : 1, horiz ? 1 : -1);
        Bitmap flipped = Bitmap.createBitmap(b, 0, 0, b.getWidth(),
                b.getHeight(), m, true);
        return saveBitmap(flipped, SahlRT.text(dst), "اقلب_صورة",
                null, null);
    }

    static String[] dominantAverage(Bitmap b) {
        int w = b.getWidth(), h = b.getHeight();
        int step = Math.max(1, (w * h) / 20000);
        Map<Integer, long[]> buckets = new LinkedHashMap<>();
        long[] total = new long[4];
        int[] px = new int[w * h];
        b.getPixels(px, 0, w, 0, 0, w, h);
        for (int p = 0; p < px.length; p += step) {
            int r = Color.red(px[p]), g = Color.green(px[p]);
            int bl = Color.blue(px[p]);
            total[0] += r; total[1] += g; total[2] += bl; total[3]++;
            int key = ((r >> 5) << 6) | ((g >> 5) << 3) | (bl >> 5);
            long[] agg = buckets.computeIfAbsent(key, k -> new long[4]);
            agg[0] += r; agg[1] += g; agg[2] += bl; agg[3]++;
        }
        long[] best = null;
        for (long[] agg : buckets.values())
            if (best == null || agg[3] > best[3]) best = agg;
        String dom = String.format("#%02X%02X%02X",
                best[0] / best[3], best[1] / best[3], best[2] / best[3]);
        long n = Math.max(1, total[3]);
        String avg = String.format("#%02X%02X%02X",
                total[0] / n, total[1] / n, total[2] / n);
        return new String[]{dom, avg};
    }

    public static Object dominantColor(Object src) {
        return dominantAverage(loadBitmap(SahlRT.text(src),
                "لون_مهيمن_صورة"))[0];
    }

    public static Object averageColor(Object src) {
        return dominantAverage(loadBitmap(SahlRT.text(src),
                "متوسط_لون_صورة"))[1];
    }

    // ---------- فيديو وصوت: معلومات وإطار ----------
    static MediaMetadataRetriever retriever(String path, String name) {
        File f = appFile(path, name);
        if (!f.exists())
            throw new RuntimeException("«" + name + "» ملقتش ملف «"
                    + path + "» في ملفات التطبيق");
        MediaMetadataRetriever r = new MediaMetadataRetriever();
        try {
            r.setDataSource(f.getPath());
        } catch (Exception e) {
            releaseQuiet(r);
            throw new RuntimeException("«" + name + "» الملف «" + path
                    + "» مش وسائط سليمة: " + e.getMessage());
        }
        return r;
    }

    static void releaseQuiet(MediaMetadataRetriever r) {
        try { r.release(); } catch (Exception ignored) {}
    }

    static long metaLong(MediaMetadataRetriever r, int key) {
        try {
            String v = r.extractMetadata(key);
            return v == null ? -1 : Long.parseLong(v);
        } catch (Exception e) { return -1; }
    }

    public static Object videoInfo(Object pathV) {
        String path = SahlRT.text(pathV);
        MediaMetadataRetriever r = retriever(path, "معلومات_فيديو");
        try {
            long dur = metaLong(r,
                    MediaMetadataRetriever.METADATA_KEY_DURATION);
            return dict("ناجح", true, "ok", true, "مسار", path,
                    "مدة_ملي", dur, "duration_ms", dur,
                    "عرض", metaLong(r,
                            MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH),
                    "ارتفاع", metaLong(r,
                            MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT),
                    "دوران", metaLong(r,
                            MediaMetadataRetriever.METADATA_KEY_VIDEO_ROTATION),
                    "معدل_بت", metaLong(r,
                            MediaMetadataRetriever.METADATA_KEY_BITRATE));
        } finally { releaseQuiet(r); }
    }

    public static Object audioInfo(Object pathV) {
        String path = SahlRT.text(pathV);
        MediaMetadataRetriever r = retriever(path, "معلومات_صوت");
        try {
            long dur = metaLong(r,
                    MediaMetadataRetriever.METADATA_KEY_DURATION);
            String title = r.extractMetadata(
                    MediaMetadataRetriever.METADATA_KEY_TITLE);
            String artist = r.extractMetadata(
                    MediaMetadataRetriever.METADATA_KEY_ARTIST);
            return dict("ناجح", true, "ok", true, "مسار", path,
                    "مدة_ملي", dur, "duration_ms", dur,
                    "معدل_بت", metaLong(r,
                            MediaMetadataRetriever.METADATA_KEY_BITRATE),
                    "عنوان", title == null ? "" : title,
                    "فنان", artist == null ? "" : artist);
        } finally { releaseQuiet(r); }
    }

    public static Object videoFrame(Object srcV, Object secondV,
                                    Object dstV) {
        String src = SahlRT.text(srcV);
        double second = Math.max(0, num(secondV, "صورة_من_فيديو"));
        MediaMetadataRetriever r = retriever(src, "صورة_من_فيديو");
        try {
            Bitmap frame = r.getFrameAtTime((long) (second * 1_000_000),
                    MediaMetadataRetriever.OPTION_CLOSEST_SYNC);
            if (frame == null)
                return dict("ناجح", false, "ok", false,
                        "خطأ", "مفيش إطار عند الثانية " + second);
            return saveBitmap(frame, SahlRT.text(dstV),
                    "صورة_من_فيديو", "ثانية", norm(second));
        } finally { releaseQuiet(r); }
    }

    // ---------- ثلاثي: إسقاط وشبكة برمجية ----------
    public static Object project3d(Object xV, Object yV, Object zV,
                                   Object... args) {
        double x = num(xV, "اسقاط_ثلاثي"), y = num(yV, "اسقاط_ثلاثي");
        double z = num(zV, "اسقاط_ثلاثي");
        double scale = args.length > 0 ? num(args[0], "اسقاط_ثلاثي") : 120;
        double cx = args.length > 1 ? num(args[1], "اسقاط_ثلاثي") : 0;
        double cy = args.length > 2 ? num(args[2], "اسقاط_ثلاثي") : 0;
        if (z <= -3) throw new RuntimeException("«اسقاط_ثلاثي» العمق ع لازم يكون أكبر "
                + "من -3 (النقطة ورا الكاميرا أو عليها)");
        if (scale <= 0) throw new RuntimeException("«اسقاط_ثلاثي» المقياس لازم يكون موجب");
        double factor = 3.0 / (3.0 + z);
        List<Object> out = new ArrayList<>();
        out.add(norm(cx + x * scale * factor));
        out.add(norm(cy - y * scale * factor));
        out.add(norm(factor));
        return out;
    }

    public static Object makeMesh(Object vertsV, Object facesV) {
        if (!(vertsV instanceof List) || ((List<?>) vertsV).size() < 3)
            throw new RuntimeException("«شبكة_ثلاثي» محتاجة رؤوس "
                    + "[[س،ص،ع], ...] (3 على الأقل)");
        List<Object> verts = new ArrayList<>();
        for (Object o : (List<?>) vertsV) {
            if (!(o instanceof List) || ((List<?>) o).size() < 3)
                throw new RuntimeException("كل رأس ثلاثي [س، ص، ع]");
            List<Object> v = new ArrayList<>();
            for (int i = 0; i < 3; i++)
                v.add(norm(num(((List<?>) o).get(i), "شبكة_ثلاثي")));
            verts.add(v);
        }
        if (!(facesV instanceof List) || ((List<?>) facesV).isEmpty())
            throw new RuntimeException(
                    "«شبكة_ثلاثي» محتاجة وجوه [[0،1،2], ...]");
        List<Object> faces = new ArrayList<>();
        for (Object o : (List<?>) facesV) {
            if (!(o instanceof List) || ((List<?>) o).size() < 3)
                throw new RuntimeException(
                        "كل وجه قائمة فهارس رؤوس (3 على الأقل)");
            List<Object> f = new ArrayList<>();
            for (Object idxV : (List<?>) o) {
                long idx = (long) num(idxV, "شبكة_ثلاثي");
                if (idx < 0 || idx >= verts.size())
                    throw new RuntimeException("فهرس رأس " + idx
                            + " بره الشبكة (" + verts.size() + " رأس)");
                f.add(idx);
            }
            faces.add(f);
        }
        return dict("__mesh", true, "رؤوس", verts, "وجوه", faces);
    }

    public static Object faceLighting(Object normalV, Object lightV) {
        if (!(normalV instanceof List) || ((List<?>) normalV).size() < 3
                || !(lightV instanceof List)
                || ((List<?>) lightV).size() < 3)
            throw new RuntimeException("«اضاءة_وجه» محتاجة متجهين "
                    + "[س،ص،ع]: عمودي الوجه واتجاه النور");
        double[] n = new double[3], l = new double[3];
        double nl = 0, ll = 0, dot = 0;
        for (int i = 0; i < 3; i++) {
            n[i] = num(((List<?>) normalV).get(i), "اضاءة_وجه");
            l[i] = num(((List<?>) lightV).get(i), "اضاءة_وجه");
            nl += n[i] * n[i]; ll += l[i] * l[i]; dot += n[i] * l[i];
        }
        if (nl == 0 || ll == 0) throw new RuntimeException(
                "متجه الإضاءة مينفعش يكون صفر");
        dot /= Math.sqrt(nl) * Math.sqrt(ll);
        return norm(clamp(0.25 + 0.75 * Math.max(0, dot), 0, 1));
    }

    /** رسم_شبكة_ثلاثي(شبكة، مركز_س، مركز_ص، حجم، دوران_س؟، دوران_ص؟، لون؟) */
    public static Object drawMesh(Object meshV, Object cxV, Object cyV,
                                  Object sizeV, Object... args) {
        Map<Object, Object> mesh = asMap(meshV, "رسم_شبكة_ثلاثي",
                "__mesh");
        SahlGame.GameView v = SahlGame.currentView("رسم_شبكة_ثلاثي");
        if (v.canvas == null) return true;
        double cx = num(cxV, "رسم_شبكة_ثلاثي");
        double cy = num(cyV, "رسم_شبكة_ثلاثي");
        double size = num(sizeV, "رسم_شبكة_ثلاثي");
        double rotX = Math.toRadians(args.length > 0
                ? num(args[0], "رسم_شبكة_ثلاثي") : -20);
        double rotY = Math.toRadians(args.length > 1
                ? num(args[1], "رسم_شبكة_ثلاثي") : 30);
        int base = SahlGame.color(args.length > 2 ? args[2] : null,
                0xFF256B57);
        List<?> verts = (List<?>) mesh.get("رؤوس");
        List<?> faces = (List<?>) mesh.get("وجوه");
        double[][] projected = new double[verts.size()][3];
        for (int i = 0; i < verts.size(); i++) {
            List<?> vert = (List<?>) verts.get(i);
            double x = ((Number) vert.get(0)).doubleValue();
            double y = ((Number) vert.get(1)).doubleValue();
            double z = ((Number) vert.get(2)).doubleValue();
            double y1 = y * Math.cos(rotX) - z * Math.sin(rotX);
            double z1 = y * Math.sin(rotX) + z * Math.cos(rotX);
            double x2 = x * Math.cos(rotY) + z1 * Math.sin(rotY);
            double z2 = -x * Math.sin(rotY) + z1 * Math.cos(rotY);
            double factor = 3.0 / (3.0 + z2);
            projected[i][0] = cx + x2 * size * factor;
            projected[i][1] = cy - y1 * size * factor;
            projected[i][2] = z2;
        }
        List<List<?>> sorted = new ArrayList<>();
        for (Object f : faces) sorted.add((List<?>) f);
        sorted.sort(Comparator.comparingDouble(f -> {
            double sum = 0;
            for (Object idx : f)
                sum += projected[((Number) idx).intValue()][2];
            return -sum / f.size();
        }));
        v.paint.setShader(null);
        for (List<?> face : sorted) {
            Path p = new Path();
            double avgZ = 0;
            for (int i = 0; i < face.size(); i++) {
                int idx = ((Number) face.get(i)).intValue();
                avgZ += projected[idx][2];
                if (i == 0) p.moveTo((float) projected[idx][0],
                        (float) projected[idx][1]);
                else p.lineTo((float) projected[idx][0],
                        (float) projected[idx][1]);
            }
            p.close();
            avgZ /= face.size();
            double shade = clamp(0.85 - avgZ * 0.25, 0.35, 1);
            int shaded = Color.rgb(
                    (int) (Color.red(base) * shade),
                    (int) (Color.green(base) * shade),
                    (int) (Color.blue(base) * shade));
            v.paint.setStyle(Paint.Style.FILL);
            v.paint.setColor(shaded);
            v.paint.setAlpha((int) (235 * v.drawAlpha));
            v.canvas.drawPath(p, v.paint);
            v.paint.setStyle(Paint.Style.STROKE);
            v.paint.setStrokeWidth(1.5f);
            v.paint.setColor(0xFF14342A);
            v.paint.setAlpha((int) (160 * v.drawAlpha));
            v.canvas.drawPath(p, v.paint);
        }
        v.paint.setAlpha(255);
        return true;
    }

    // ---------- ثلاثي حقيقي: OpenGL ES 2 ----------
    private static final List<GlView> GL_ALL =
            Collections.synchronizedList(new ArrayList<>());

    public static GlView glView(ViewGroup parent, Object... args) {
        Context c = parent.getContext();
        GlView v = new GlView(c);
        if (args.length > 0 && args[0] instanceof Number)
            v.heightDp = Math.max(120, (int) num(args[0],
                    "عرض_ثلاثي_حقيقي"));
        if (args.length > 1 && args[1] != null)
            v.baseColor = SahlGame.color(args[1], v.baseColor);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                SahlUI.dp(c, v.heightDp));
        p.topMargin = SahlUI.dp(c, 8);
        parent.addView(v, p);
        GL_ALL.add(v);
        return v;
    }

    public static void pauseAll() {
        synchronized (GL_ALL) {
            for (GlView v : GL_ALL) v.onPause();
        }
    }

    public static void resumeAll() {
        synchronized (GL_ALL) {
            for (GlView v : GL_ALL) v.onResume();
        }
    }

    static GlView asGl(Object v, String name) {
        if (!(v instanceof GlView))
            throw new RuntimeException("«" + name
                    + "» محتاجة عرض من عرض_ثلاثي_حقيقي(ارتفاع)");
        return (GlView) v;
    }

    public static Object glRotate(Object view, Object rotX, Object rotY) {
        GlView v = asGl(view, "دوران_ثلاثي_حقيقي");
        v.rotX = (float) num(rotX, "دوران_ثلاثي_حقيقي");
        v.rotY = (float) num(rotY, "دوران_ثلاثي_حقيقي");
        return true;
    }

    public static Object glSpeed(Object view, Object speed) {
        asGl(view, "سرعة_ثلاثي_حقيقي").speed =
                (float) num(speed, "سرعة_ثلاثي_حقيقي");
        return true;
    }

    public static Object glState(Object view) {
        GlView v = asGl(view, "حالة_ثلاثي_حقيقي");
        return dict("__gl", true, "ارتفاع", (long) v.heightDp,
                "دوران_س", norm(v.rotX), "دوران_ص", norm(v.rotY),
                "سرعة", norm(v.speed), "محرك", "OpenGL ES 2");
    }

    /** مكعب ملوّن دوّار على GLSurfaceView (ES 2، شيدر بسيط). */
    public static final class GlView extends GLSurfaceView {
        int heightDp = 280;
        int baseColor = 0xFF256B57;
        volatile float rotX = -20f, rotY = 30f, speed = 40f;
        private final CubeRenderer renderer = new CubeRenderer(this);

        GlView(Context c) {
            super(c);
            setEGLContextClientVersion(2);
            setRenderer(renderer);
            setRenderMode(RENDERMODE_CONTINUOUSLY);
            setContentDescription("عرض ثلاثي الأبعاد OpenGL");
        }

        @Override protected void onMeasure(int wSpec, int hSpec) {
            int w = MeasureSpec.getSize(wSpec);
            if (w <= 0) w = SahlUI.dp(getContext(), 360);
            setMeasuredDimension(w, SahlUI.dp(getContext(), heightDp));
        }
    }

    static final class CubeRenderer implements GLSurfaceView.Renderer {
        private final GlView view;
        private int program, posHandle, colorHandle, mvpHandle;
        private FloatBuffer vertexBuffer, colorBuffer;
        private final float[] mvp = new float[16];
        private final float[] model = new float[16];
        private final float[] viewM = new float[16];
        private final float[] proj = new float[16];
        private final float[] tmp = new float[16];
        private long lastNs;

        // 36 رأساً: 6 وجوه × مثلثين، مكعب وحدة مركزه الأصل
        private static final float[] VERTS = {
            -1,-1,1, 1,-1,1, 1,1,1, -1,-1,1, 1,1,1, -1,1,1,       // أمام
            1,-1,-1, -1,-1,-1, -1,1,-1, 1,-1,-1, -1,1,-1, 1,1,-1, // خلف
            -1,1,1, 1,1,1, 1,1,-1, -1,1,1, 1,1,-1, -1,1,-1,       // فوق
            -1,-1,-1, 1,-1,-1, 1,-1,1, -1,-1,-1, 1,-1,1, -1,-1,1, // تحت
            1,-1,1, 1,-1,-1, 1,1,-1, 1,-1,1, 1,1,-1, 1,1,1,       // يمين
            -1,-1,-1, -1,-1,1, -1,1,1, -1,-1,-1, -1,1,1, -1,1,-1  // شمال
        };
        private static final float[] SHADES =
                {1.0f, 0.55f, 0.85f, 0.4f, 0.7f, 0.62f};

        CubeRenderer(GlView view) { this.view = view; }

        private static FloatBuffer buffer(float[] data) {
            ByteBuffer bb = ByteBuffer.allocateDirect(data.length * 4);
            bb.order(ByteOrder.nativeOrder());
            FloatBuffer fb = bb.asFloatBuffer();
            fb.put(data);
            fb.position(0);
            return fb;
        }

        private int shader(int type, String code) {
            int s = GLES20.glCreateShader(type);
            GLES20.glShaderSource(s, code);
            GLES20.glCompileShader(s);
            return s;
        }

        @Override public void onSurfaceCreated(GL10 gl, EGLConfig cfg) {
            GLES20.glClearColor(0.043f, 0.078f, 0.063f, 1f);
            GLES20.glEnable(GLES20.GL_DEPTH_TEST);
            String vs = "attribute vec4 aPos; attribute vec4 aColor;"
                    + "uniform mat4 uMvp; varying vec4 vColor;"
                    + "void main(){ gl_Position = uMvp * aPos;"
                    + " vColor = aColor; }";
            String fs = "precision mediump float; varying vec4 vColor;"
                    + "void main(){ gl_FragColor = vColor; }";
            program = GLES20.glCreateProgram();
            GLES20.glAttachShader(program,
                    shader(GLES20.GL_VERTEX_SHADER, vs));
            GLES20.glAttachShader(program,
                    shader(GLES20.GL_FRAGMENT_SHADER, fs));
            GLES20.glLinkProgram(program);
            posHandle = GLES20.glGetAttribLocation(program, "aPos");
            colorHandle = GLES20.glGetAttribLocation(program, "aColor");
            mvpHandle = GLES20.glGetUniformLocation(program, "uMvp");
            vertexBuffer = buffer(VERTS);
            float[] colors = new float[36 * 4];
            float r = Color.red(view.baseColor) / 255f;
            float g = Color.green(view.baseColor) / 255f;
            float b = Color.blue(view.baseColor) / 255f;
            for (int face = 0; face < 6; face++)
                for (int i = 0; i < 6; i++) {
                    int o = (face * 6 + i) * 4;
                    // وجه أمامي ذهبي مميز، والباقي تدرج اللون الأساسي
                    if (face == 0) {
                        colors[o] = 0.79f; colors[o + 1] = 0.64f;
                        colors[o + 2] = 0.15f;
                    } else {
                        colors[o] = r * SHADES[face];
                        colors[o + 1] = g * SHADES[face];
                        colors[o + 2] = b * SHADES[face];
                    }
                    colors[o + 3] = 1f;
                }
            colorBuffer = buffer(colors);
            lastNs = System.nanoTime();
        }

        @Override public void onSurfaceChanged(GL10 gl, int w, int h) {
            GLES20.glViewport(0, 0, w, h);
            float ratio = h == 0 ? 1 : (float) w / h;
            Matrix.frustumM(proj, 0, -ratio, ratio, -1, 1, 3, 12);
        }

        @Override public void onDrawFrame(GL10 gl) {
            long now = System.nanoTime();
            double dt = Math.min(0.1, (now - lastNs) / 1e9);
            lastNs = now;
            view.rotY = (view.rotY + (float) (view.speed * dt)) % 360;
            GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT
                    | GLES20.GL_DEPTH_BUFFER_BIT);
            Matrix.setLookAtM(viewM, 0, 0, 0, -6, 0, 0, 0, 0, 1, 0);
            Matrix.setIdentityM(model, 0);
            Matrix.rotateM(model, 0, view.rotX, 1, 0, 0);
            Matrix.rotateM(model, 0, view.rotY, 0, 1, 0);
            Matrix.multiplyMM(tmp, 0, viewM, 0, model, 0);
            Matrix.multiplyMM(mvp, 0, proj, 0, tmp, 0);
            GLES20.glUseProgram(program);
            GLES20.glUniformMatrix4fv(mvpHandle, 1, false, mvp, 0);
            GLES20.glEnableVertexAttribArray(posHandle);
            GLES20.glVertexAttribPointer(posHandle, 3,
                    GLES20.GL_FLOAT, false, 0, vertexBuffer);
            GLES20.glEnableVertexAttribArray(colorHandle);
            GLES20.glVertexAttribPointer(colorHandle, 4,
                    GLES20.GL_FLOAT, false, 0, colorBuffer);
            GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, 36);
            GLES20.glDisableVertexAttribArray(posHandle);
            GLES20.glDisableVertexAttribArray(colorHandle);
        }
    }
}
