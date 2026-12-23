package com.sahl.runtime;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.os.SystemClock;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة 1.1 (لغة/تصميم) في سهل: منظر ثلاثي الأبعاد برمجي على
 * Canvas (مكعب/منشور يدور، سحب باللمس وقصور ذاتي، إسقاط
 * منظوري وفرز وجوه وتظليل — مش OpenGL ولا نماذج خارجية)،
 * فيزياء أساسية (جسم مستطيل بجاذبية وسرعة وقوة وارتداد
 * واحتكاك وتصادم AABB — مش محرك فيزياء كامل)، وتوكنات تصميم
 * مصقولة قابلة للقراءة والتطبيق. الثوابت والصيغ مطابقة لـ
 * sahl_lang/wave11_lang.py عشان المفسر والـAPK يطلعوا نفس
 * الأرقام. (SahlWave11 التاني بتاع أدوات موجة 1.1.)
 */
public final class SahlWave11Lang {
    private SahlWave11Lang() {}

    private static Object norm(double d) {
        if (d == Math.floor(d) && Math.abs(d) < 9e15) return (long) d;
        return d;
    }

    private static double num(Object v, String name) {
        if (!(v instanceof Number) || v instanceof Boolean)
            throw new RuntimeException(
                    "«" + name + "» بتاخد أرقام بس، جالها " + SahlRT.text(v));
        return ((Number) v).doubleValue();
    }

    // ---------- توكنات تصميم ----------
    /** قيمة_توكن("فجوة_شبكة"/"grid_gap"): القيمة الحالية أو فاضي لمخصص. */
    public static Object token(Object name) {
        String k = SahlRT.text(name).trim();
        switch (k) {
            case "spacing_xs": case "مسافة_صغيرة_جدا": return norm(SahlUI.SPACE_XS);
            case "spacing_sm": case "مسافة_صغيرة": return norm(SahlUI.SPACE_SM);
            case "spacing_md": case "مسافة_متوسطة": return norm(SahlUI.SPACE_MD);
            case "spacing_lg": case "مسافة_كبيرة": return norm(SahlUI.SPACE_LG);
            case "spacing_xl": case "مسافة_كبيرة_جدا": return norm(SahlUI.SPACE_XL);
            case "grid_gap": case "فجوة_شبكة": return norm(SahlUI.GRID_GAP);
            case "page_padding": case "حشوة_الصفحة": return norm(SahlUI.PAGE_PADDING);
            case "radius_sm": case "حواف_صغيرة": return norm(SahlUI.RADIUS_SM);
            case "radius": case "حواف": return norm(SahlUI.RADIUS);
            case "radius_lg": case "حواف_كبيرة": return norm(SahlUI.RADIUS_LG);
            case "elevation": case "ظل": return norm(SahlUI.ELEVATION);
            case "elevation_high": case "ظل_عالي": return norm(SahlUI.ELEVATION_HIGH);
            case "border_width": case "سمك_حدود": return norm(SahlUI.BORDER_WIDTH);
            case "touch_min": case "لمس_أدنى": return norm(SahlUI.TOUCH_MIN);
            case "type_caption": case "خط_تعليق": return norm(SahlUI.TYPE_CAPTION);
            case "type_body": case "خط_نص": return norm(SahlUI.TYPE_BODY);
            case "type_title": case "خط_عنوان": return norm(SahlUI.TYPE_TITLE);
            case "type_display": case "خط_كبير": return norm(SahlUI.TYPE_DISPLAY);
            case "line_height": case "ارتفاع_سطر": return (double) SahlUI.LINE_HEIGHT;
            case "motion_fast": case "حركة_سريعة": return norm(SahlUI.MOTION_FAST);
            case "motion_normal": case "حركة_عادية": return norm(SahlUI.MOTION_NORMAL);
            case "motion_slow": case "حركة_بطيئة": return norm(SahlUI.MOTION_SLOW);
            case "opacity_disabled": case "شفافية_معطل":
                return (double) SahlUI.OPACITY_DISABLED;
            case "accent": case "لون_اساسي": return hex(SahlUI.ACCENT);
            case "on_accent": case "على_الاساسي": return hex(SahlUI.ON_ACCENT);
            case "accent_soft": case "اساسي_ناعم": return hex(SahlUI.ACCENT_SOFT);
            case "background": case "خلفية": return hex(SahlUI.BG);
            case "surface": case "سطح": return hex(SahlUI.SURFACE);
            case "surface_high": case "سطح_عالي": return hex(SahlUI.SURFACE_HIGH);
            case "text": case "نص": return hex(SahlUI.TEXT);
            case "text_dim": case "نص_خافت": return hex(SahlUI.TEXT_DIM);
            case "outline": case "حدود": return hex(SahlUI.OUTLINE);
            case "gradient_a": case "تدرج_أ": case "تدرج_1": return hex(SahlUI.GRAD_A);
            case "gradient_b": case "تدرج_ب": case "تدرج_2": return hex(SahlUI.GRAD_B);
            case "gradient_c": case "تدرج_ج": case "تدرج_3": return hex(SahlUI.GRAD_C);
            case "gradient_angle": case "زاوية_تدرج": return norm(SahlUI.GRADIENT_ANGLE);
            case "glass_opacity": case "شفافية_زجاج": return (double) SahlUI.GLASS_OPACITY;
            case "glass_blur": case "ضبابية_زجاج": return norm(SahlUI.GLASS_BLUR);
            case "glass_highlight": case "لمعة_زجاج": return (double) SahlUI.GLASS_HIGHLIGHT;
            case "glass_border_alpha": case "شفافية_حدود_زجاج":
                return (double) SahlUI.GLASS_BORDER_ALPHA;
            case "glass_radius": case "حواف_زجاج": return norm(SahlUI.GLASS_RADIUS);
            case "radius_xl": case "حواف_كبيرة_جدا": return norm(SahlUI.RADIUS_XL);
            case "radius_pill": case "حواف_كبسولة": return norm(SahlUI.RADIUS_PILL);
            case "elevation_low": case "ظل_خفيف": return norm(SahlUI.ELEVATION_LOW);
            case "shadow_soft": case "ظل_ناعم": return norm(SahlUI.SHADOW_SOFT);
            case "shadow_color": case "لون_ظل": return hex(SahlUI.SHADOW_COLOR);
            case "shadow_opacity": case "شفافية_ظل": return (double) SahlUI.SHADOW_OPACITY;
            case "font_scale": case "مقياس_خط": return (double) SahlUI.FONT_SCALE;
            default: return SahlUI.customToken(k);
        }
    }

    private static String hex(int c) {
        return String.format("#%06X", c & 0xFFFFFF);
    }

    private static final String[][] TOKEN_NAMES = {
        {"spacing_xs", "مسافة_صغيرة_جدا"}, {"spacing_sm", "مسافة_صغيرة"},
        {"spacing_md", "مسافة_متوسطة"}, {"spacing_lg", "مسافة_كبيرة"},
        {"spacing_xl", "مسافة_كبيرة_جدا"}, {"grid_gap", "فجوة_شبكة"},
        {"page_padding", "حشوة_الصفحة"}, {"radius_sm", "حواف_صغيرة"},
        {"radius", "حواف"}, {"radius_lg", "حواف_كبيرة"},
        {"elevation", "ظل"}, {"elevation_high", "ظل_عالي"},
        {"border_width", "سمك_حدود"}, {"touch_min", "لمس_أدنى"},
        {"type_caption", "خط_تعليق"}, {"type_body", "خط_نص"},
        {"type_title", "خط_عنوان"}, {"type_display", "خط_كبير"},
        {"line_height", "ارتفاع_سطر"}, {"motion_fast", "حركة_سريعة"},
        {"motion_normal", "حركة_عادية"}, {"motion_slow", "حركة_بطيئة"},
        {"opacity_disabled", "شفافية_معطل"}, {"accent", "لون_اساسي"},
        {"on_accent", "على_الاساسي"}, {"accent_soft", "اساسي_ناعم"},
        {"background", "خلفية"}, {"surface", "سطح"},
        {"surface_high", "سطح_عالي"}, {"text", "نص"},
        {"text_dim", "نص_خافت"}, {"outline", "حدود"},
        {"gradient_a", "تدرج_أ"}, {"gradient_b", "تدرج_ب"},
        {"gradient_c", "تدرج_ج"}, {"gradient_angle", "زاوية_تدرج"},
        {"glass_opacity", "شفافية_زجاج"}, {"glass_blur", "ضبابية_زجاج"},
        {"glass_highlight", "لمعة_زجاج"},
        {"glass_border_alpha", "شفافية_حدود_زجاج"},
        {"glass_radius", "حواف_زجاج"}, {"radius_xl", "حواف_كبيرة_جدا"},
        {"radius_pill", "حواف_كبسولة"}, {"elevation_low", "ظل_خفيف"},
        {"shadow_soft", "ظل_ناعم"}, {"shadow_color", "لون_ظل"},
        {"shadow_opacity", "شفافية_ظل"}, {"font_scale", "مقياس_خط"},
    };

    /** توكنات_تصميم(): كل التوكنات الحالية بمفاتيح عربية وإنجليزية. */
    public static Object tokens(Object... a) {
        Map<Object, Object> out = new LinkedHashMap<>();
        for (String[] pair : TOKEN_NAMES) {
            Object value = token(pair[0]);
            out.put(pair[0], value);
            out.put(pair[1], value);
        }
        out.putAll(SahlUI.customTokens());
        return out;
    }

    /** طبق_توكنات({"حواف": 24، "فجوة_شبكة": 16}): تطبيق قاموس مرة واحدة. */
    public static Object applyTokens(Object spec) {
        if (!(spec instanceof Map))
            throw new RuntimeException(
                    "«طبق_توكنات» بتاخد قاموس: طبق_توكنات({\"حواف\": 24})");
        for (Map.Entry<?, ?> e : ((Map<?, ?>) spec).entrySet())
            SahlUI.setToken(e.getKey(), e.getValue());
        return true;
    }

    // ---------- ثلاثي الأبعاد ----------
    private static final List<ThreeDView> ALL =
            Collections.synchronizedList(new ArrayList<>());

    public static void pauseAll() {
        synchronized (ALL) {
            for (ThreeDView v : ALL) v.lifecyclePaused = true;
        }
    }

    public static void resumeAll() {
        synchronized (ALL) {
            for (ThreeDView v : ALL) {
                v.lifecyclePaused = false;
                v.kick();
            }
        }
    }

    /** منظر_ثلاثي(ارتفاع؟، شكل؟): مكعب/منشور دوار ينسحب باللمس. */
    public static ThreeDView view3d(ViewGroup parent, Object... args) {
        Context c = parent.getContext();
        ThreeDView v = new ThreeDView(c);
        if (args.length > 0 && args[0] instanceof Number)
            v.heightDp = Math.max(120, (int) SahlRT.num(args[0]));
        Object shape = args.length > 1 ? args[1]
                : (args.length > 0 && args[0] instanceof String ? args[0] : null);
        if (shape != null) v.setShape(SahlRT.text(shape));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                SahlUI.dp(c, v.heightDp));
        p.topMargin = SahlUI.dp(c, SahlUI.SPACE_SM);
        GradientDrawable bg = SahlUI.rounded(
                SahlUI.SURFACE_HIGH, SahlUI.RADIUS, c);
        bg.setStroke(SahlUI.dp(c, SahlUI.BORDER_WIDTH), SahlUI.OUTLINE);
        v.setBackground(bg);
        v.setClipToOutline(true);
        v.setElevation(SahlUI.dp(c, SahlUI.ELEVATION));
        parent.addView(v, p);
        ALL.add(v);
        SahlUI.enter(v, parent.getChildCount());
        return v;
    }

    private static ThreeDView asView(Object view, String name) {
        if (!(view instanceof ThreeDView))
            throw new RuntimeException(
                    "«" + name + "» محتاجة منظر من منظر_ثلاثي(ارتفاع، شكل)");
        return (ThreeDView) view;
    }

    public static Object rotate3d(Object view, Object rotX, Object rotY) {
        ThreeDView v = asView(view, "دور_ثلاثي");
        v.rotX = clamp(num(rotX, "دور_ثلاثي"), -85, 85);
        v.rotY = mod360(num(rotY, "دور_ثلاثي"));
        v.invalidate();
        return view;
    }

    public static Object shape3d(Object view, Object shape) {
        ThreeDView v = asView(view, "شكل_ثلاثي");
        v.setShape(SahlRT.text(shape));
        v.invalidate();
        return view;
    }

    public static Object color3d(Object view, Object color) {
        ThreeDView v = asView(view, "لون_ثلاثي");
        try {
            v.baseColor = Color.parseColor(SahlRT.text(color).trim());
        } catch (Exception e) {
            throw new RuntimeException("لون_ثلاثي بياخد لون #RRGGBB");
        }
        v.invalidate();
        return view;
    }

    public static Object speed3d(Object view, Object speed) {
        ThreeDView v = asView(view, "سرعة_ثلاثي");
        v.speed = clamp(num(speed, "سرعة_ثلاثي"), -360, 360);
        v.kick();
        return view;
    }

    public static Object pause3d(Object view, Object... args) {
        ThreeDView v = asView(view, "اوقف_ثلاثي");
        v.paused = args.length == 0 || SahlRT.truthy(args[0]);
        v.kick();
        return view;
    }

    /** خطوة_ثلاثي(منظر، فرق): تقدم حتمي بنفس صيغة المفسر. */
    public static Object step3d(Object view, Object dt) {
        ThreeDView v = asView(view, "خطوة_ثلاثي");
        if (!v.paused) v.rotY = mod360(v.rotY + v.speed * num(dt, "خطوة_ثلاثي"));
        v.invalidate();
        return view;
    }

    /** محاكاة_لمس_ثلاثي(منظر، إزاحة_س، إزاحة_ص): نفس معاملات اللمس. */
    public static Object drag3d(Object view, Object dx, Object dy) {
        ThreeDView v = asView(view, "محاكاة_لمس_ثلاثي");
        v.rotY = mod360(v.rotY + num(dx, "محاكاة_لمس_ثلاثي") * 0.5);
        v.rotX = clamp(v.rotX + num(dy, "محاكاة_لمس_ثلاثي") * 0.5, -85, 85);
        v.touches++;
        v.invalidate();
        return view;
    }

    public static Object state3d(Object view) {
        ThreeDView v = asView(view, "حالة_ثلاثي");
        Map<Object, Object> out = new LinkedHashMap<>();
        out.put("شكل", v.shape.equals("cube") ? "مكعب" : "منشور");
        out.put("ارتفاع", (long) v.heightDp);
        out.put("دوران_س", norm(v.rotX));
        out.put("دوران_ص", norm(v.rotY));
        out.put("سرعة", norm(v.speed));
        out.put("لون", hex(v.baseColor));
        out.put("لمسات", (long) v.touches);
        out.put("موقوف", v.paused);
        return out;
    }

    private static double clamp(double v, double lo, double hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    private static double mod360(double v) {
        double m = v % 360;
        return m < 0 ? m + 360 : m;
    }

    private static String shapeCanon(String shape) {
        String s = shape == null ? "مكعب" : shape.trim();
        if (s.equals("مكعب") || s.equals("cube")) return "cube";
        if (s.equals("منشور") || s.equals("prism")) return "prism";
        throw new RuntimeException(
                "شكل ثلاثي مش معروف «" + shape + "» — المتاح: مكعب، منشور");
    }

    private static final double[][] CUBE_V = {
        {-1,-1,-1},{1,-1,-1},{1,1,-1},{-1,1,-1},
        {-1,-1,1},{1,-1,1},{1,1,1},{-1,1,1}};
    private static final int[][] CUBE_F = {
        {0,1,2,3},{5,4,7,6},{4,0,3,7},{1,5,6,2},{4,5,1,0},{3,2,6,7}};
    private static final double[][] PRISM_V = {
        {-1,0.8,-0.9},{1,0.8,-0.9},{0,-0.9,-0.9},
        {-1,0.8,0.9},{1,0.8,0.9},{0,-0.9,0.9}};
    private static final int[][] PRISM_F = {
        {0,1,2},{4,3,5},{3,0,2,5},{1,4,5,2},{0,3,4,1}};

    /** وجوه مرتبة من الأبعد: كل وجه {نقاط، عمق، تظليل} — زي المفسر. */
    static List<Map<Object, Object>> computeFaces(
            String shape, double rotX, double rotY) {
        boolean cube = shapeCanon(shape).equals("cube");
        double[][] verts = cube ? CUBE_V : PRISM_V;
        int[][] faces = cube ? CUBE_F : PRISM_F;
        double ax = Math.toRadians(rotX), ay = Math.toRadians(rotY);
        double[][] rotated = new double[verts.length][3];
        for (int i = 0; i < verts.length; i++) {
            double x = verts[i][0], y = verts[i][1], z = verts[i][2];
            double y1 = y * Math.cos(ax) - z * Math.sin(ax);
            double z1 = y * Math.sin(ax) + z * Math.cos(ax);
            rotated[i][0] = x * Math.cos(ay) + z1 * Math.sin(ay);
            rotated[i][1] = y1;
            rotated[i][2] = -x * Math.sin(ay) + z1 * Math.cos(ay);
        }
        List<Map<Object, Object>> out = new ArrayList<>();
        for (int[] face : faces) {
            double depth = 0;
            for (int idx : face) depth += rotated[idx][2];
            depth /= face.length;
            double[] p0 = rotated[face[0]], p1 = rotated[face[1]],
                    p2 = rotated[face[2]];
            double ux = p1[0]-p0[0], uy = p1[1]-p0[1], uz = p1[2]-p0[2];
            double vx = p2[0]-p0[0], vy = p2[1]-p0[1], vz = p2[2]-p0[2];
            double nx = uy*vz-uz*vy, ny = uz*vx-ux*vz, nz = ux*vy-uy*vx;
            double normLen = Math.sqrt(nx*nx+ny*ny+nz*nz);
            if (normLen == 0) normLen = 1;
            double light = Math.abs((nx*-0.35 + ny*-0.75 + nz*0.55) / normLen);
            List<Object> points = new ArrayList<>();
            for (int idx : face) {
                double[] p = rotated[idx];
                double scale = 2.6 / (2.6 + p[2]);
                List<Object> point = new ArrayList<>();
                point.add(round4(p[0] * scale * 0.5));
                point.add(round4(p[1] * scale * 0.5));
                points.add(point);
            }
            Map<Object, Object> row = new LinkedHashMap<>();
            row.put("نقاط", points);
            row.put("عمق", round4(depth));
            row.put("تظليل", round4(0.35 + 0.65 * light));
            out.add(row);
        }
        Collections.sort(out, (a, b) -> Double.compare(
                ((Number) b.get("عمق")).doubleValue(),
                ((Number) a.get("عمق")).doubleValue()));
        return out;
    }

    private static double round4(double v) {
        return Math.round(v * 10000.0) / 10000.0;
    }

    public static Object faces3d(Object shape, Object... args) {
        double rotX = args.length > 0 ? num(args[0], "وجوه_ثلاثي") : 0;
        double rotY = args.length > 1 ? num(args[1], "وجوه_ثلاثي") : 0;
        return new ArrayList<Object>(
                computeFaces(SahlRT.text(shape), rotX, rotY));
    }

    /** منظر Canvas برمجي: دوران تلقائي + سحب لمس بقصور ذاتي. */
    public static final class ThreeDView extends View {
        String shape = "cube";
        int heightDp = 280;
        double rotX = -18, rotY = 32, speed = 24;
        int baseColor = 0xFF256B57;
        int touches = 0;
        boolean paused = false, lifecyclePaused = false;
        private boolean dragging = false, animating = false;
        private float lastX, lastY;
        private double inertia = 0;  // درجة/ثانية بعد رفع الإصبع
        private long lastFrameMs = 0, lastMoveMs = 0;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

        ThreeDView(Context c) {
            super(c);
            setContentDescription("منظر ثلاثي الأبعاد: مكعب، اسحب للتدوير");
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_YES);
        }

        void setShape(String s) {
            shape = shapeCanon(s);
            setContentDescription("منظر ثلاثي الأبعاد: "
                    + (shape.equals("cube") ? "مكعب" : "منشور")
                    + "، اسحب للتدوير");
        }

        void kick() {
            if (animating || !isAttachedToWindow()) return;
            if (paused || lifecyclePaused) return;
            if (speed == 0 && inertia == 0) return;
            animating = true;
            lastFrameMs = SystemClock.uptimeMillis();
            postOnAnimation(frame);
        }

        private final Runnable frame = new Runnable() {
            @Override public void run() {
                long now = SystemClock.uptimeMillis();
                double dt = Math.min(0.05, (now - lastFrameMs) / 1000.0);
                lastFrameMs = now;
                if (!paused && !lifecyclePaused && !dragging) {
                    rotY = mod360(rotY + (speed + inertia) * dt);
                    inertia *= Math.exp(-2.2 * dt);
                    if (Math.abs(inertia) < 1) inertia = 0;
                    invalidate();
                }
                if (isAttachedToWindow() && !paused && !lifecyclePaused
                        && (speed != 0 || inertia != 0 || dragging)) {
                    postOnAnimation(this);
                } else {
                    animating = false;
                }
            }
        };

        @Override protected void onAttachedToWindow() {
            super.onAttachedToWindow();
            kick();
        }

        @Override protected void onDetachedFromWindow() {
            animating = false;
            super.onDetachedFromWindow();
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            float density = getResources().getDisplayMetrics().density;
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    dragging = true;
                    inertia = 0;
                    lastX = e.getX(); lastY = e.getY();
                    lastMoveMs = SystemClock.uptimeMillis();
                    if (getParent() != null)
                        getParent().requestDisallowInterceptTouchEvent(true);
                    kick();
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (!dragging) return true;
                    double dx = (e.getX() - lastX) / density;
                    double dy = (e.getY() - lastY) / density;
                    long now = SystemClock.uptimeMillis();
                    double dt = Math.max(1, now - lastMoveMs) / 1000.0;
                    rotY = mod360(rotY + dx * 0.5);
                    rotX = clamp(rotX + dy * 0.5, -85, 85);
                    inertia = clamp(dx * 0.5 / dt, -540, 540);
                    lastX = e.getX(); lastY = e.getY(); lastMoveMs = now;
                    invalidate();
                    return true;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    dragging = false;
                    touches++;
                    if (getParent() != null)
                        getParent().requestDisallowInterceptTouchEvent(false);
                    performClick();
                    kick();
                    return true;
                default:
                    return super.onTouchEvent(e);
            }
        }

        @Override public boolean performClick() {
            super.performClick();
            return true;
        }

        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            float cx = getWidth() / 2f, cy = getHeight() / 2f;
            float unit = Math.min(getWidth(), getHeight()) * 0.40f;
            // ظل أرضي ناعم
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(Color.argb(28, 0, 0, 0));
            canvas.drawOval(new RectF(cx - unit * 0.95f, cy + unit * 0.78f,
                    cx + unit * 0.95f, cy + unit * 1.02f), paint);
            for (Map<Object, Object> face : computeFaces(shape, rotX, rotY)) {
                List<?> points = (List<?>) face.get("نقاط");
                double shade = ((Number) face.get("تظليل")).doubleValue();
                Path path = new Path();
                for (int i = 0; i < points.size(); i++) {
                    List<?> p = (List<?>) points.get(i);
                    float x = cx + (float) (((Number) p.get(0)).doubleValue() * unit);
                    float y = cy + (float) (((Number) p.get(1)).doubleValue() * unit);
                    if (i == 0) path.moveTo(x, y); else path.lineTo(x, y);
                }
                path.close();
                paint.setStyle(Paint.Style.FILL);
                paint.setColor(shaded(baseColor, shade));
                canvas.drawPath(path, paint);
                paint.setStyle(Paint.Style.STROKE);
                paint.setStrokeWidth(Math.max(1f,
                        getResources().getDisplayMetrics().density));
                paint.setStrokeJoin(Paint.Join.ROUND);
                paint.setColor(shaded(baseColor, shade * 0.62));
                canvas.drawPath(path, paint);
            }
        }

        private static int shaded(int color, double shade) {
            double s = Math.max(0, Math.min(1.25, shade));
            int r = (int) Math.min(255, Color.red(color) * s + (s > 1 ? 24 : 0));
            int g = (int) Math.min(255, Color.green(color) * s + (s > 1 ? 24 : 0));
            int b = (int) Math.min(255, Color.blue(color) * s + (s > 1 ? 24 : 0));
            return Color.rgb(r, g, b);
        }
    }

    // ---------- فيزياء ----------
    public static final double GRAVITY_DEFAULT = 980.0;

    /** جسم_فيزيائي(س؟، ص؟، عرض؟، ارتفاع؟، سرعة_س؟، سرعة_ص؟) */
    public static Object body(Object... args) {
        double[] d = {0, 0, 40, 40, 0, 0};
        for (int i = 0; i < Math.min(args.length, 6); i++)
            d[i] = num(args[i], "جسم_فيزيائي");
        Map<Object, Object> b = new LinkedHashMap<>();
        b.put("__body", true);
        b.put("س", norm(d[0])); b.put("ص", norm(d[1]));
        b.put("عرض", norm(Math.max(1, d[2])));
        b.put("ارتفاع", norm(Math.max(1, d[3])));
        b.put("سرعة_س", norm(d[4])); b.put("سرعة_ص", norm(d[5]));
        b.put("جاذبية", norm(GRAVITY_DEFAULT));
        b.put("ارتداد", 0.55); b.put("احتكاك", 0.1);
        b.put("احتكاك_هواء", 0L); b.put("كتلة", 1L);
        b.put("ثابت", false);
        return b;
    }

    @SuppressWarnings("unchecked")
    private static Map<Object, Object> asBody(Object v, String name) {
        if (!(v instanceof Map)
                || !Boolean.TRUE.equals(((Map<?, ?>) v).get("__body")))
            throw new RuntimeException("«" + name
                    + "» محتاجة جسم من جسم_فيزيائي(س، ص، عرض، ارتفاع)");
        return (Map<Object, Object>) v;
    }

    private static double get(Map<Object, Object> b, String key, double def) {
        Object v = b.get(key);
        return v instanceof Number ? ((Number) v).doubleValue() : def;
    }

    /** خطوة_فيزياء(جسم، فرق، حدود؟): جاذبية وحركة وارتداد عن الحدود. */
    public static Object stepPhysics(Object bodyValue, Object dtValue,
                                     Object... rest) {
        Map<Object, Object> b = asBody(bodyValue, "خطوة_فيزياء");
        double dt = num(dtValue, "خطوة_فيزياء");
        if (dt < 0 || dt > 5)
            throw new RuntimeException(
                    "فرق وقت الفيزياء بين 0 و5 ثواني (استخدم 1/60 للإطار)");
        if (Boolean.TRUE.equals(b.get("ثابت")) || dt == 0) return bodyValue;
        double vx = get(b, "سرعة_س", 0), vy = get(b, "سرعة_ص", 0);
        vy += get(b, "جاذبية", GRAVITY_DEFAULT) * dt;
        double drag = Math.max(0, 1 - get(b, "احتكاك_هواء", 0) * dt);
        vx *= drag; vy *= drag;
        double x = get(b, "س", 0) + vx * dt;
        double y = get(b, "ص", 0) + vy * dt;
        double w = get(b, "عرض", 1), h = get(b, "ارتفاع", 1);
        double restitution = clamp(get(b, "ارتداد", 0.55), 0, 1);
        double friction = clamp(get(b, "احتكاك", 0.1), 0, 1);
        if (rest.length > 0 && rest[0] != null) {
            double bw, bh;
            if (rest[0] instanceof Map) {
                Map<?, ?> m = (Map<?, ?>) rest[0];
                Object wv = m.containsKey("عرض") ? m.get("عرض") : m.get("width");
                Object hv = m.containsKey("ارتفاع") ? m.get("ارتفاع")
                        : m.get("height");
                if (wv == null || hv == null)
                    throw new RuntimeException("حدود الفيزياء محتاجة عرض وارتفاع");
                bw = num(wv, "خطوة_فيزياء"); bh = num(hv, "خطوة_فيزياء");
            } else if (rest[0] instanceof List
                    && ((List<?>) rest[0]).size() >= 2) {
                bw = num(((List<?>) rest[0]).get(0), "خطوة_فيزياء");
                bh = num(((List<?>) rest[0]).get(1), "خطوة_فيزياء");
            } else {
                throw new RuntimeException("حدود الفيزياء قاموس "
                        + "{\"عرض\": 360، \"ارتفاع\": 480} أو قائمة [360، 480]");
            }
            if (x < 0) { x = 0; vx = -vx * restitution; }
            else if (x + w > bw) { x = bw - w; vx = -vx * restitution; }
            if (y < 0) { y = 0; vy = -vy * restitution; }
            else if (y + h > bh) {
                y = bh - h;
                vy = Math.abs(vy) > 24 ? -vy * restitution : 0;
                vx *= (1 - friction);
                if (Math.abs(vx) < 1) vx = 0;
            }
        }
        b.put("س", norm(x)); b.put("ص", norm(y));
        b.put("سرعة_س", norm(vx)); b.put("سرعة_ص", norm(vy));
        return bodyValue;
    }

    /** قوة_فيزيائية(جسم، قوة_س، قوة_ص، مدة؟) */
    public static Object applyForce(Object bodyValue, Object fx, Object fy,
                                    Object... rest) {
        Map<Object, Object> b = asBody(bodyValue, "قوة_فيزيائية");
        double mass = Math.max(0.001, get(b, "كتلة", 1));
        double scale = rest.length > 0 && rest[0] != null
                ? num(rest[0], "قوة_فيزيائية") : 1;
        b.put("سرعة_س", norm(get(b, "سرعة_س", 0)
                + num(fx, "قوة_فيزيائية") / mass * scale));
        b.put("سرعة_ص", norm(get(b, "سرعة_ص", 0)
                + num(fy, "قوة_فيزيائية") / mass * scale));
        return bodyValue;
    }

    /** سرعة_فيزياء(جسم) قراءة، أو (جسم، س، ص؟) تعيين. */
    public static Object velocity(Object bodyValue, Object... args) {
        Map<Object, Object> b = asBody(bodyValue, "سرعة_فيزياء");
        if (args.length == 0) {
            Map<Object, Object> out = new LinkedHashMap<>();
            out.put("س", b.get("سرعة_س"));
            out.put("ص", b.get("سرعة_ص"));
            return out;
        }
        b.put("سرعة_س", norm(num(args[0], "سرعة_فيزياء")));
        if (args.length > 1)
            b.put("سرعة_ص", norm(num(args[1], "سرعة_فيزياء")));
        return bodyValue;
    }

    /** جاذبية_فيزياء(جسم) قراءة، أو (جسم، قيمة) تعيين. */
    public static Object gravity(Object bodyValue, Object... args) {
        Map<Object, Object> b = asBody(bodyValue, "جاذبية_فيزياء");
        if (args.length == 0) return b.get("جاذبية");
        b.put("جاذبية", norm(num(args[0], "جاذبية_فيزياء")));
        return bodyValue;
    }

    public static Object bodiesCollide(Object aValue, Object bValue) {
        Map<Object, Object> a = asBody(aValue, "تصادم_أجسام");
        Map<Object, Object> b = asBody(bValue, "تصادم_أجسام");
        return get(a, "س", 0) < get(b, "س", 0) + get(b, "عرض", 0)
                && get(a, "س", 0) + get(a, "عرض", 0) > get(b, "س", 0)
                && get(a, "ص", 0) < get(b, "ص", 0) + get(b, "ارتفاع", 0)
                && get(a, "ص", 0) + get(a, "ارتفاع", 0) > get(b, "ص", 0);
    }

    /** حل_تصادم(أ، ب): فصل على محور أقل تداخل وتبديل سرعته بالارتداد. */
    public static Object resolveCollision(Object aValue, Object bValue) {
        Map<Object, Object> a = asBody(aValue, "حل_تصادم");
        Map<Object, Object> b = asBody(bValue, "حل_تصادم");
        if (!Boolean.TRUE.equals(bodiesCollide(a, b))) return false;
        double overlapX = Math.min(get(a, "س", 0) + get(a, "عرض", 0),
                get(b, "س", 0) + get(b, "عرض", 0))
                - Math.max(get(a, "س", 0), get(b, "س", 0));
        double overlapY = Math.min(get(a, "ص", 0) + get(a, "ارتفاع", 0),
                get(b, "ص", 0) + get(b, "ارتفاع", 0))
                - Math.max(get(a, "ص", 0), get(b, "ص", 0));
        double restitution = clamp(
                (get(a, "ارتداد", 0.55) + get(b, "ارتداد", 0.55)) / 2, 0, 1);
        boolean aStatic = Boolean.TRUE.equals(a.get("ثابت"));
        boolean bStatic = Boolean.TRUE.equals(b.get("ثابت"));
        if (overlapX <= overlapY) {
            int dir = get(a, "س", 0) + get(a, "عرض", 0) / 2
                    < get(b, "س", 0) + get(b, "عرض", 0) / 2 ? 1 : -1;
            push(a, b, "س", overlapX, dir, aStatic, bStatic);
            double va = get(a, "سرعة_س", 0), vb = get(b, "سرعة_س", 0);
            if (!aStatic) a.put("سرعة_س",
                    norm(bStatic ? -va * restitution : vb * restitution));
            if (!bStatic) b.put("سرعة_س",
                    norm(aStatic ? -vb * restitution : va * restitution));
        } else {
            int dir = get(a, "ص", 0) + get(a, "ارتفاع", 0) / 2
                    < get(b, "ص", 0) + get(b, "ارتفاع", 0) / 2 ? 1 : -1;
            push(a, b, "ص", overlapY, dir, aStatic, bStatic);
            double va = get(a, "سرعة_ص", 0), vb = get(b, "سرعة_ص", 0);
            if (!aStatic) a.put("سرعة_ص",
                    norm(bStatic ? -va * restitution : vb * restitution));
            if (!bStatic) b.put("سرعة_ص",
                    norm(aStatic ? -vb * restitution : va * restitution));
        }
        return true;
    }

    private static void push(Map<Object, Object> a, Map<Object, Object> b,
                             String key, double overlap, int dir,
                             boolean aStatic, boolean bStatic) {
        if (aStatic && bStatic) return;
        if (aStatic) b.put(key, norm(get(b, key, 0) + dir * overlap));
        else if (bStatic) a.put(key, norm(get(a, key, 0) - dir * overlap));
        else {
            a.put(key, norm(get(a, key, 0) - dir * overlap / 2));
            b.put(key, norm(get(b, key, 0) + dir * overlap / 2));
        }
    }

    public static Object fallDistance(Object t, Object... rest) {
        double g = rest.length > 0 && rest[0] != null
                ? num(rest[0], "مسافة_سقوط") : GRAVITY_DEFAULT;
        double time = num(t, "مسافة_سقوط");
        return norm(0.5 * g * time * time);
    }

    public static Object fallSpeed(Object t, Object... rest) {
        double g = rest.length > 0 && rest[0] != null
                ? num(rest[0], "سرعة_سقوط") : GRAVITY_DEFAULT;
        double initial = rest.length > 1 && rest[1] != null
                ? num(rest[1], "سرعة_سقوط") : 0;
        return norm(initial + g * num(t, "سرعة_سقوط"));
    }
}
