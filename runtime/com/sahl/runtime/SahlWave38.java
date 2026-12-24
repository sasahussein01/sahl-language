package com.sahl.runtime;

import android.animation.ObjectAnimator;
import android.animation.ValueAnimator;
import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.net.Uri;
import android.view.GestureDetector;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.ScaleGestureDetector;
import android.view.View;
import android.view.ViewGroup;
import android.view.animation.LinearInterpolator;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.PopupMenu;
import android.widget.SeekBar;
import android.widget.TextView;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة 38 — أندرويد وتصميم: منتقي ملف/صورة متعدد (SAF فوق
 * SahlAndroid.pickFiles)، عداد دائري، أكورديون، تبويبات سفلية
 * زجاجية، بطاقة قابلة للقلب، شارة إشعار، قائمة سياق منبثقة،
 * سحب للتحديث، مقياس دائري، منزلق نطاق بمقبضين، عارض صورة
 * قابل للتكبير بالقرص/النقر المزدوج/السحب.
 * نفس دلالات sahl_lang/wave38_android.py.
 * حدود: «زجاجي» سطح شفاف هادي بحدود وظل، مش ضبابية خلفية
 * (دي زجاج_سائل موجة 13). السحب للتحديث لوحة سحب خاصة بها،
 * مش لفّ لقائمة خارجية.
 */
public final class SahlWave38 {
    private SahlWave38() {}

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static String text(Object v) { return SahlRT.text(v); }
    private static double num(Object v) {
        return v instanceof Number ? SahlRT.num(v) : 0;
    }
    private static Object norm(double v) {
        return v == Math.floor(v) && Math.abs(v) < 9e15
                ? (Object) (long) v : (Object) v;
    }
    private static boolean isFn(Object v) {
        return v instanceof SahlRT.SahlFn;
    }
    private static Object[] splitCb(Object[] a, Object[] cbOut) {
        if (a.length > 0 && isFn(a[a.length - 1])) {
            cbOut[0] = a[a.length - 1];
            Object[] rest = new Object[a.length - 1];
            System.arraycopy(a, 0, rest, 0, rest.length);
            return rest;
        }
        return a;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> state(View v) {
        Object tag = v.getTag();
        if (tag instanceof Map) return (Map<String, Object>) tag;
        Map<String, Object> m = new LinkedHashMap<>();
        v.setTag(m);
        return m;
    }
    private static Map<String, Object> handle(Object view, String kind,
                                              String name) {
        if (view instanceof View) {
            Map<String, Object> m = state((View) view);
            if (kind.equals(m.get("__ui38"))) return m;
        }
        throw new RuntimeException(
                "«" + name + "» محتاجة مكون " + kind + " من دالة إنشائه");
    }
    private static Map<String, Object> handleAny(Object view,
            String[] kinds, String name) {
        if (view instanceof View) {
            Map<String, Object> m = state((View) view);
            for (String k : kinds)
                if (k.equals(m.get("__ui38"))) return m;
        }
        throw new RuntimeException("«" + name + "» محتاجة مكون "
                + String.join(" أو ", kinds) + " من دالة إنشائه");
    }
    private static void fire(Map<String, Object> m, Object value) {
        Object cb = m.get("__cb");
        if (cb != null) {
            try { SahlRT.callFn(cb, value); }
            catch (Throwable e) { SahlRT.print("خطأ: " + e.getMessage()); }
        }
    }
    private static void setValue(Map<String, Object> m, String key,
                                 Object value) {
        Object old = m.get(key);
        if (old == null ? value != null : !old.equals(value)) {
            m.put(key, value);
            fire(m, value);
        }
    }
    private static TextView label(Context c, String s, float size,
                                  int color, boolean bold) {
        TextView t = new TextView(c);
        t.setText(s);
        t.setTextSize(size * SahlUI.FONT_SCALE);
        t.setTextColor(color);
        t.setTypeface(SahlUI.font(bold));
        t.setLineSpacing(0, Math.max(1.2f, SahlUI.LINE_HEIGHT - 0.1f));
        return t;
    }
    private static GradientDrawable bg(Context c, int color,
                                       float radius) {
        GradientDrawable g = SahlUI.rounded(color, radius, c);
        g.setStroke(dp(c, SahlUI.BORDER_WIDTH), SahlUI.OUTLINE);
        return g;
    }
    private static GradientDrawable glassBg(Context c, float radius) {
        int surface = SahlUI.SURFACE;
        int translucent = Color.argb(214, Color.red(surface),
                Color.green(surface), Color.blue(surface));
        GradientDrawable g = SahlUI.rounded(translucent, radius, c);
        int outline = SahlUI.OUTLINE;
        g.setStroke(dp(c, 1), Color.argb(170, Color.red(outline),
                Color.green(outline), Color.blue(outline)));
        return g;
    }
    private static LinearLayout card(ViewGroup parent) {
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
        SahlUI.softShadow(box, SahlUI.ELEVATION);
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }
    private static View icon(Context c, String name, int sizeDp,
                             int color) {
        if (name == null || !SahlIcons.PATHS.containsKey(name))
            name = "apps";
        SahlUI.IconView v = new SahlUI.IconView(c, name, color);
        int s = dp(c, sizeDp);
        v.setLayoutParams(new LinearLayout.LayoutParams(s, s));
        v.setContentDescription(name.replace('_', ' '));
        return v;
    }
    private static TextView pill(Context c, String s, boolean primary) {
        TextView b = label(c, s, 13.5f,
                primary ? SahlUI.ON_ACCENT : SahlUI.TEXT, primary);
        b.setGravity(Gravity.CENTER);
        b.setMinHeight(dp(c, 48));
        b.setPadding(dp(c, 16), dp(c, 8), dp(c, 16), dp(c, 8));
        GradientDrawable g = SahlUI.rounded(
                primary ? SahlUI.ACCENT : SahlUI.SURFACE_HIGH, 999, c);
        b.setBackground(new RippleDrawable(
                android.content.res.ColorStateList.valueOf(0x22000000),
                g, null));
        b.setContentDescription(s);
        return b;
    }
    private static LinearLayout row(Context c) {
        LinearLayout r = new LinearLayout(c);
        r.setOrientation(LinearLayout.HORIZONTAL);
        r.setGravity(Gravity.CENTER_VERTICAL);
        return r;
    }
    private static LinearLayout.LayoutParams weight() {
        return new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object clampValue(Object value, Object lo, Object hi) {
        double a = num(lo), b = num(hi);
        if (a > b) { double t = a; a = b; b = t; }
        return norm(Math.max(a, Math.min(b, num(value))));
    }
    public static Object badgeCountText(Object count) {
        long n = (long) num(count);
        if (n <= 0) return "";
        return n > 99 ? "99+" : String.valueOf(n);
    }
    public static Object valuePercent(Object value, Object lo, Object hi) {
        double a = num(lo), b = num(hi);
        if (b == a) return 0L;
        double pct = Math.max(0, Math.min(100,
                (num(value) - a) / (b - a) * 100));
        return norm(Math.floor(pct * 10 + 0.5) / 10);
    }
    public static Object normalizeRange(Object low, Object high,
                                        Object lo, Object hi) {
        double a = num(lo), b = num(hi);
        if (a > b) { double t = a; a = b; b = t; }
        double x = Math.max(a, Math.min(b, num(low)));
        double y = Math.max(a, Math.min(b, num(high)));
        if (x > y) { double t = x; x = y; y = t; }
        List<Object> out = new ArrayList<>();
        out.add(norm(x));
        out.add(norm(y));
        return out;
    }
    public static Object android38Components() {
        return new ArrayList<>(Arrays.asList(
                "منتقي_ملف_متعدد", "منتقي_صورة_متعدد", "عداد_دائري",
                "أكورديون", "تبويبات_سفلية_زجاجية", "بطاقة_قابلة_للقلب",
                "شارة_إشعار", "قائمة_سياق", "سحب_للتحديث",
                "مقياس_دائري", "منزلق_نطاق", "عارض_صورة_مكبر"));
    }

    // ---------------- حلقة دائرية (عداد/مقياس) ----------------
    static class RingView extends View {
        float fraction = 0f;
        float startAngle = -90f;
        float sweepAngle = 360f;
        String centerText = "";
        String subText = "";
        private final Paint track = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint arc = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint center = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint sub = new Paint(Paint.ANTI_ALIAS_FLAG);
        RingView(Context c) {
            super(c);
            track.setStyle(Paint.Style.STROKE);
            track.setStrokeCap(Paint.Cap.ROUND);
            track.setColor(SahlUI.SURFACE_HIGH);
            arc.setStyle(Paint.Style.STROKE);
            arc.setStrokeCap(Paint.Cap.ROUND);
            arc.setColor(SahlUI.ACCENT);
            center.setColor(SahlUI.TEXT);
            center.setTextAlign(Paint.Align.CENTER);
            center.setTypeface(SahlUI.font(true));
            sub.setColor(SahlUI.TEXT_DIM);
            sub.setTextAlign(Paint.Align.CENTER);
            sub.setTypeface(SahlUI.font(false));
        }
        void setFraction(float f, boolean animate) {
            final float target = Math.max(0f, Math.min(1f, f));
            if (!animate || SahlUI.reducedMotion(getContext())) {
                fraction = target;
                invalidate();
                return;
            }
            ValueAnimator anim = ValueAnimator.ofFloat(fraction, target);
            anim.setDuration(450);
            anim.addUpdateListener(a -> {
                fraction = (float) a.getAnimatedValue();
                invalidate();
            });
            anim.start();
        }
        @Override protected void onDraw(Canvas canvas) {
            float w = getWidth(), h = getHeight();
            float stroke = dp(getContext(), 11);
            float r = Math.min(w, h) / 2f - stroke;
            RectF oval = new RectF(w / 2f - r, h / 2f - r,
                    w / 2f + r, h / 2f + r);
            track.setStrokeWidth(stroke);
            arc.setStrokeWidth(stroke);
            canvas.drawArc(oval, startAngle, sweepAngle, false, track);
            canvas.drawArc(oval, startAngle, sweepAngle * fraction,
                    false, arc);
            center.setTextSize(dp(getContext(), 24) * SahlUI.FONT_SCALE);
            float cy = h / 2f
                    - (center.descent() + center.ascent()) / 2f;
            if (!subText.isEmpty()) cy -= dp(getContext(), 9);
            canvas.drawText(centerText, w / 2f, cy, center);
            if (!subText.isEmpty()) {
                sub.setTextSize(dp(getContext(), 12)
                        * SahlUI.FONT_SCALE);
                canvas.drawText(subText, w / 2f,
                        cy + dp(getContext(), 22), sub);
            }
        }
    }

    // ---------------- منتقي ملف/صورة متعدد ----------------
    private static String validateMime(Object v) {
        String mime = text(v).trim();
        if (!mime.contains("/") || mime.contains(" "))
            throw new RuntimeException("نوع ملف مش سليم «" + text(v)
                    + "» — الصيغة زي \"application/pdf\" أو \"image/*\"");
        return mime;
    }
    @SuppressWarnings("unchecked")
    private static List<Object> normalizeFiles(Object value) {
        List<Object> out = new ArrayList<>();
        if (value == null) return out;
        if (!(value instanceof List))
            throw new RuntimeException(
                    "المختارات قائمة ملفات أو أسماء نصية");
        for (Object item : (List<Object>) value) {
            if (item instanceof Map) {
                Map<String, Object> src = (Map<String, Object>) item;
                Map<String, Object> entry = new LinkedHashMap<>(src);
                Object name = src.containsKey("اسم") ? src.get("اسم")
                        : src.get("name");
                Object uri = src.containsKey("رابط") ? src.get("رابط")
                        : src.get("uri");
                entry.put("اسم", name == null || text(name).isEmpty()
                        ? text(uri) : text(name));
                entry.put("رابط", text(uri));
                out.add(entry);
            } else {
                Map<String, Object> entry = new LinkedHashMap<>();
                entry.put("اسم", text(item));
                entry.put("رابط", text(item));
                out.add(entry);
            }
        }
        return out;
    }
    private static View multiPicker(ViewGroup parent, String kind,
            String defaultLabel, String defaultMime, Object[] a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length > 2)
            throw new RuntimeException(kind
                    + " بياخد عنوان ونوع ملف اختياريين ورد اختياري");
        String labelText = defaultLabel, mime = defaultMime;
        for (Object arg : args) {
            String t = text(arg);
            if (t.contains("/")) mime = validateMime(t);
            else labelText = t;
        }
        if (kind.equals("منتقي_صورة_متعدد")) mime = "image/*";
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui38", kind);
        m.put("label", labelText);
        m.put("mime", mime);
        m.put("files", new ArrayList<Object>());
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        head.addView(icon(c, kind.equals("منتقي_صورة_متعدد")
                ? "photo_library" : "folder_open", 24, SahlUI.ACCENT));
        TextView title = label(c, labelText, 15, SahlUI.TEXT, true);
        title.setPadding(dp(c, 10), 0, 0, 0);
        head.addView(title, weight());
        box.addView(head);
        TextView names = label(c, "مفيش مختارات لسه", 13,
                SahlUI.TEXT_DIM, false);
        names.setPadding(0, dp(c, 8), 0, dp(c, 4));
        box.addView(names);
        m.put("__names", names);
        LinearLayout actions = row(c);
        TextView pick = pill(c, "اختر", true);
        TextView clear = pill(c, "امسح", false);
        LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        cp.setMarginStart(dp(c, 10));
        clear.setLayoutParams(cp);
        actions.addView(pick);
        actions.addView(clear);
        box.addView(actions);
        final String mimeFinal = mime;
        pick.setOnClickListener(v -> SahlAndroid.pickFiles(mimeFinal,
                (SahlRT.SahlFn) picked -> {
                    Object files = picked.length > 0 ? picked[0] : null;
                    applyFiles(m, normalizeFiles(files), true);
                    return null;
                }));
        clear.setOnClickListener(v -> applyFiles(
                m, new ArrayList<Object>(), true));
        box.setContentDescription(labelText);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static void applyFiles(Map<String, Object> m,
                                   List<Object> files, boolean notify) {
        List<Object> old = (List<Object>) m.get("files");
        boolean changed = old == null || !old.equals(files);
        m.put("files", files);
        Object namesObj = m.get("__names");
        if (namesObj instanceof TextView) {
            TextView names = (TextView) namesObj;
            if (files.isEmpty()) {
                names.setText("مفيش مختارات لسه");
            } else {
                StringBuilder sb = new StringBuilder();
                for (Object f : files) {
                    if (sb.length() > 0) sb.append("، ");
                    sb.append(f instanceof Map
                            ? text(((Map<?, ?>) f).get("اسم"))
                            : text(f));
                }
                names.setText(files.size() + " مختار: " + sb);
            }
        }
        if (notify && changed)
            fire(m, new ArrayList<>(files));
    }
    public static View multiFilePicker(ViewGroup parent, Object... a) {
        return multiPicker(parent, "منتقي_ملف_متعدد",
                "اختر ملفات", "*/*", a);
    }
    public static View multiImagePicker(ViewGroup parent, Object... a) {
        return multiPicker(parent, "منتقي_صورة_متعدد",
                "اختر صوراً", "image/*", a);
    }
    private static Map<String, Object> pickerHandle(Object v,
                                                    String name) {
        return handleAny(v, new String[]{"منتقي_ملف_متعدد",
                "منتقي_صورة_متعدد"}, name);
    }
    @SuppressWarnings("unchecked")
    public static Object selectedFilesValue(Object v) {
        List<Object> files = (List<Object>) pickerHandle(
                v, "قيمة_ملفات_مختارة").get("files");
        return files == null ? new ArrayList<>() : new ArrayList<>(files);
    }
    public static Object selectedImagesValue(Object v) {
        return selectedFilesValue(v);
    }
    public static Object setSelectedFiles(Object v, Object files) {
        Map<String, Object> m = pickerHandle(v, "عين_ملفات_مختارة");
        applyFiles(m, normalizeFiles(files), true);
        return selectedFilesValue(v);
    }
    public static Object setSelectedImages(Object v, Object files) {
        return setSelectedFiles(v, files);
    }
    public static Object clearSelectedFiles(Object v) {
        Map<String, Object> m = pickerHandle(v, "امسح_ملفات_مختارة");
        applyFiles(m, new ArrayList<Object>(), true);
        return new ArrayList<>();
    }
    public static Object clearSelectedImages(Object v) {
        return clearSelectedFiles(v);
    }

    // ---------------- عداد دائري ومقياس دائري ----------------
    public static View circularCounter(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 2 || args.length > 5)
            throw new RuntimeException("عداد_دائري بياخد عنوان وقيمة"
                    + " وأدنى وأقصى وخطوة اختياريين ورد اختياري");
        double lo = args.length > 2 ? num(args[2]) : 0;
        double hi = args.length > 3 ? num(args[3]) : 100;
        if (lo >= hi)
            throw new RuntimeException(
                    "عداد_دائري الحد الأدنى لازم يكون أصغر من الأقصى");
        double step = args.length > 4 ? num(args[4]) : 1;
        if (step <= 0)
            throw new RuntimeException(
                    "عداد_دائري الخطوة لازم تكون موجبة");
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui38", "عداد_دائري");
        m.put("min", norm(lo));
        m.put("max", norm(hi));
        m.put("step", norm(step));
        m.put("value", clampValue(args[1], lo, hi));
        m.put("__cb", cb[0]);
        TextView title = label(c, text(args[0]), 15, SahlUI.TEXT, true);
        title.setGravity(Gravity.CENTER);
        box.addView(title);
        LinearLayout r = row(c);
        r.setGravity(Gravity.CENTER);
        TextView minus = pill(c, "−", false);
        TextView plus = pill(c, "+", true);
        RingView ring = new RingView(c);
        int size = dp(c, 128);
        LinearLayout.LayoutParams rp =
                new LinearLayout.LayoutParams(size, size);
        rp.setMarginStart(dp(c, 14));
        rp.setMarginEnd(dp(c, 14));
        ring.setLayoutParams(rp);
        ring.subText = text(args[0]);
        r.addView(minus);
        r.addView(ring);
        r.addView(plus);
        box.addView(r);
        m.put("__ring", ring);
        minus.setContentDescription("إنقاص " + text(args[0]));
        plus.setContentDescription("زيادة " + text(args[0]));
        minus.setOnClickListener(v -> setCircularCounter(box,
                num(m.get("value")) - num(m.get("step"))));
        plus.setOnClickListener(v -> setCircularCounter(box,
                num(m.get("value")) + num(m.get("step"))));
        applyRing(m, false);
        box.setContentDescription(text(args[0]) + "، عداد دائري");
        return box;
    }
    private static void applyRing(Map<String, Object> m,
                                  boolean animate) {
        Object ringObj = m.get("__ring");
        if (!(ringObj instanceof RingView)) return;
        RingView ring = (RingView) ringObj;
        double lo = m.containsKey("min") ? num(m.get("min")) : 0;
        double hi = num(m.get("max"));
        double v = num(m.get("value"));
        ring.centerText = text(norm(v))
                + (m.containsKey("unit") ? text(m.get("unit")) : "");
        ring.setFraction(hi == lo ? 0f
                : (float) ((v - lo) / (hi - lo)), animate);
        ring.invalidate();
    }
    public static Object circularCounterValue(Object v) {
        return handle(v, "عداد_دائري", "قيمة_عداد_دائري").get("value");
    }
    public static Object setCircularCounter(Object v, Object value) {
        Map<String, Object> m = handle(v, "عداد_دائري",
                "عين_عداد_دائري");
        Object clamped = clampValue(value, m.get("min"), m.get("max"));
        boolean changed = !clamped.equals(m.get("value"));
        m.put("value", clamped);
        applyRing(m, true);
        if (changed) fire(m, clamped);
        return clamped;
    }
    public static View circularGauge(ViewGroup parent, Object... a) {
        if (a.length < 2 || a.length > 4 || isFn(a[a.length - 1]))
            throw new RuntimeException("مقياس_دائري بياخد عنوان وقيمة"
                    + " وأقصى ووحدة اختياريين");
        double hi = a.length > 2 ? num(a[2]) : 100;
        if (hi <= 0)
            throw new RuntimeException(
                    "مقياس_دائري الأقصى لازم يكون موجباً");
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui38", "مقياس_دائري");
        m.put("max", norm(hi));
        m.put("unit", a.length > 3 ? text(a[3]) : "");
        m.put("value", clampValue(a[1], 0, hi));
        TextView title = label(c, text(a[0]), 15, SahlUI.TEXT, true);
        title.setGravity(Gravity.CENTER);
        box.addView(title);
        RingView ring = new RingView(c);
        ring.startAngle = 135f;
        ring.sweepAngle = 270f;
        ring.subText = "من " + text(norm(hi));
        int size = dp(c, 150);
        LinearLayout.LayoutParams rp =
                new LinearLayout.LayoutParams(size, size);
        rp.gravity = Gravity.CENTER_HORIZONTAL;
        ring.setLayoutParams(rp);
        box.addView(ring);
        m.put("__ring", ring);
        applyRing(m, false);
        box.setContentDescription(text(a[0]) + "، مقياس دائري");
        return box;
    }
    public static Object gaugeValue(Object v) {
        return handle(v, "مقياس_دائري", "قيمة_مقياس_دائري").get("value");
    }
    public static Object setGauge(Object v, Object value) {
        Map<String, Object> m = handle(v, "مقياس_دائري",
                "عين_مقياس_دائري");
        Object clamped = clampValue(value, 0, m.get("max"));
        m.put("value", clamped);
        applyRing(m, true);
        return clamped;
    }

    // ---------------- أكورديون ----------------
    private static List<Map<String, Object>> validateSections(
            Object value) {
        if (!(value instanceof List)
                || ((List<?>) value).isEmpty()
                || ((List<?>) value).size() > 10)
            throw new RuntimeException("أكورديون بياخد قائمة من قسم"
                    + " لـ10 أقسام: [{\"عنوان\": \"سؤال\"، \"نص\": \"إجابة\"}]");
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : (List<?>) value) {
            String title = "", body = "";
            if (item instanceof Map) {
                Map<?, ?> im = (Map<?, ?>) item;
                title = text(im.containsKey("عنوان")
                        ? im.get("عنوان") : im.get("title"));
                body = text(im.containsKey("نص") ? im.get("نص")
                        : im.containsKey("body") ? im.get("body")
                        : im.get("محتوى"));
            } else if (item instanceof List) {
                List<?> pair = (List<?>) item;
                title = pair.isEmpty() ? "" : text(pair.get(0));
                body = pair.size() > 1 ? text(pair.get(1)) : "";
            } else title = text(item);
            if (title.isEmpty())
                throw new RuntimeException("قسم أكورديون من غير عنوان");
            Map<String, Object> section = new LinkedHashMap<>();
            section.put("عنوان", title);
            section.put("نص", body);
            out.add(section);
        }
        return out;
    }
    public static View accordion(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 1 || args.length > 2)
            throw new RuntimeException("أكورديون بياخد قائمة أقسام"
                    + " وموضع مفتوح ورد اختياريين");
        List<Map<String, Object>> sections =
                validateSections(args[0]);
        int open = args.length > 1 ? (int) num(args[1]) : -1;
        if (open < 0 || open >= sections.size()) open = -1;
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui38", "أكورديون");
        m.put("sections", sections);
        m.put("value", (long) open);
        m.put("__cb", cb[0]);
        List<View> bodies = new ArrayList<>();
        List<View> chevrons = new ArrayList<>();
        m.put("__bodies", bodies);
        m.put("__chevrons", chevrons);
        for (int i = 0; i < sections.size(); i++) {
            Map<String, Object> section = sections.get(i);
            LinearLayout head = row(c);
            head.setMinimumHeight(dp(c, 52));
            head.setPadding(0, dp(c, 6), 0, dp(c, 6));
            TextView title = label(c, text(section.get("عنوان")), 15,
                    SahlUI.TEXT, true);
            head.addView(title, weight());
            View chevron = icon(c, "expand_more", 22, SahlUI.ACCENT);
            head.addView(chevron);
            chevrons.add(chevron);
            TextView body = label(c, text(section.get("نص")), 13.5f,
                    SahlUI.TEXT_DIM, false);
            body.setPadding(0, 0, 0, dp(c, 10));
            bodies.add(body);
            final int index = i;
            head.setContentDescription(text(section.get("عنوان")));
            head.setOnClickListener(v -> openAccordion(box,
                    (int) num(m.get("value")) == index ? -1 : index));
            box.addView(head);
            box.addView(body);
            if (i < sections.size() - 1) {
                View divider = new View(c);
                divider.setBackgroundColor(SahlUI.OUTLINE);
                box.addView(divider, new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 1)));
            }
        }
        applyAccordion(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static void applyAccordion(Map<String, Object> m) {
        List<View> bodies = (List<View>) m.get("__bodies");
        List<View> chevrons = (List<View>) m.get("__chevrons");
        if (bodies == null) return;
        int open = (int) num(m.get("value"));
        for (int i = 0; i < bodies.size(); i++) {
            bodies.get(i).setVisibility(
                    i == open ? View.VISIBLE : View.GONE);
            if (chevrons != null && i < chevrons.size())
                chevrons.get(i).setRotation(i == open ? 180f : 0f);
        }
    }
    public static Object accordionValue(Object v) {
        return handle(v, "أكورديون", "قيمة_أكورديون").get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object openAccordion(Object v, Object indexObj) {
        Map<String, Object> m = handle(v, "أكورديون",
                "افتح_أكورديون");
        int index = (int) num(indexObj);
        List<?> sections = (List<?>) m.get("sections");
        if (index < -1 || sections == null
                || index >= sections.size())
            throw new RuntimeException(
                    "افتح_أكورديون موضع بره الأقسام: " + index);
        boolean changed = (int) num(m.get("value")) != index;
        m.put("value", (long) index);
        applyAccordion(m);
        if (changed) fire(m, (long) index);
        return (long) index;
    }
    public static Object closeAccordion(Object v) {
        return openAccordion(v, -1L);
    }

    // ---------------- تبويبات سفلية زجاجية ----------------
    private static List<Map<String, Object>> validateTabs(Object value) {
        if (!(value instanceof List)
                || ((List<?>) value).size() < 2
                || ((List<?>) value).size() > 5)
            throw new RuntimeException("تبويبات_سفلية_زجاجية بتاخد"
                    + " قائمة من تبويبين لـ5");
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : (List<?>) value) {
            String title = "", iconName = "apps";
            long badge = 0;
            if (item instanceof Map) {
                Map<?, ?> im = (Map<?, ?>) item;
                title = text(im.containsKey("عنوان")
                        ? im.get("عنوان") : im.get("title"));
                Object ic = im.containsKey("أيقونة")
                        ? im.get("أيقونة") : im.get("icon");
                if (ic != null && !text(ic).isEmpty())
                    iconName = text(ic);
                Object bd = im.containsKey("شارة")
                        ? im.get("شارة") : im.get("badge");
                badge = Math.max(0, (long) num(bd));
            } else title = text(item);
            if (title.isEmpty())
                throw new RuntimeException("تبويب سفلي من غير عنوان");
            Map<String, Object> tab = new LinkedHashMap<>();
            tab.put("عنوان", title);
            tab.put("أيقونة", iconName);
            tab.put("شارة", badge);
            out.add(tab);
        }
        return out;
    }
    public static View glassBottomTabs(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 1 || args.length > 2)
            throw new RuntimeException("تبويبات_سفلية_زجاجية بتاخد"
                    + " قائمة تبويبات وحالي ورد اختياريين");
        List<Map<String, Object>> tabs = validateTabs(args[0]);
        int current = args.length > 1 ? (int) num(args[1]) : 0;
        current = Math.max(0, Math.min(tabs.size() - 1, current));
        Context c = parent.getContext();
        LinearLayout bar = row(c);
        bar.setPadding(dp(c, 6), dp(c, 6), dp(c, 6), dp(c, 6));
        bar.setBackground(glassBg(c, 28));
        SahlUI.softShadow(bar, SahlUI.ELEVATION_HIGH);
        parent.addView(bar, SahlUI.lp(parent, 10));
        Map<String, Object> m = state(bar);
        m.put("__ui38", "تبويبات_سفلية_زجاجية");
        m.put("tabs", tabs);
        m.put("value", (long) current);
        m.put("__cb", cb[0]);
        List<View> cells = new ArrayList<>();
        List<TextView> titles = new ArrayList<>();
        List<View> icons = new ArrayList<>();
        m.put("__cells", cells);
        m.put("__titles", titles);
        m.put("__icons", icons);
        for (int i = 0; i < tabs.size(); i++) {
            Map<String, Object> tab = tabs.get(i);
            FrameLayout cell = new FrameLayout(c);
            cell.setMinimumHeight(dp(c, 56));
            LinearLayout inner = new LinearLayout(c);
            inner.setOrientation(LinearLayout.VERTICAL);
            inner.setGravity(Gravity.CENTER);
            View ic = icon(c, text(tab.get("أيقونة")), 23,
                    SahlUI.ACCENT);
            LinearLayout.LayoutParams ip =
                    new LinearLayout.LayoutParams(dp(c, 23), dp(c, 23));
            ip.gravity = Gravity.CENTER_HORIZONTAL;
            ic.setLayoutParams(ip);
            inner.addView(ic);
            TextView title = label(c, text(tab.get("عنوان")), 11.5f,
                    SahlUI.TEXT, true);
            title.setGravity(Gravity.CENTER);
            inner.addView(title);
            cell.addView(inner, new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT));
            long badge = (long) num(tab.get("شارة"));
            if (badge > 0) {
                TextView b = label(c, text(badgeCountText(badge)),
                        10, SahlUI.ON_ACCENT, true);
                b.setGravity(Gravity.CENTER);
                b.setPadding(dp(c, 5), dp(c, 1), dp(c, 5), dp(c, 1));
                b.setBackground(SahlUI.rounded(0xFFB3543F, 999, c));
                FrameLayout.LayoutParams bp =
                        new FrameLayout.LayoutParams(
                                ViewGroup.LayoutParams.WRAP_CONTENT,
                                ViewGroup.LayoutParams.WRAP_CONTENT);
                bp.gravity = Gravity.TOP | Gravity.END;
                bp.setMarginEnd(dp(c, 10));
                cell.addView(b, bp);
            }
            cells.add(cell);
            titles.add(title);
            icons.add(ic);
            final int index = i;
            cell.setContentDescription(text(tab.get("عنوان")));
            cell.setOnClickListener(v -> pressGlassTab(bar, (long) index));
            bar.addView(cell, weight());
        }
        applyTabs(m);
        SahlUI.enter(bar, parent.getChildCount());
        return bar;
    }
    @SuppressWarnings("unchecked")
    private static void applyTabs(Map<String, Object> m) {
        List<View> cells = (List<View>) m.get("__cells");
        List<TextView> titles = (List<TextView>) m.get("__titles");
        List<View> icons = (List<View>) m.get("__icons");
        if (cells == null) return;
        int current = (int) num(m.get("value"));
        for (int i = 0; i < cells.size(); i++) {
            boolean active = i == current;
            Context c = cells.get(i).getContext();
            cells.get(i).setBackground(active
                    ? SahlUI.rounded(SahlUI.ACCENT_SOFT, 22, c) : null);
            if (titles != null && i < titles.size())
                titles.get(i).setTextColor(active
                        ? SahlUI.ACCENT : SahlUI.TEXT_DIM);
            if (icons != null && i < icons.size())
                icons.get(i).setAlpha(active ? 1f : 0.5f);
        }
    }
    private static int tabIndex(Map<String, Object> m, Object value,
                                String name) {
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> tabs =
                (List<Map<String, Object>>) m.get("tabs");
        if (value instanceof String
                && !text(value).trim().matches("-?\\d+")) {
            for (int i = 0; i < tabs.size(); i++)
                if (text(value).equals(text(tabs.get(i).get("عنوان"))))
                    return i;
            throw new RuntimeException(
                    "تبويب سفلي مش موجود «" + text(value) + "»");
        }
        return Math.max(0, Math.min(tabs.size() - 1,
                (int) num(value)));
    }
    public static Object glassTabsValue(Object v) {
        return handle(v, "تبويبات_سفلية_زجاجية",
                "قيمة_تبويبات_سفلية").get("value");
    }
    public static Object setGlassTabs(Object v, Object value) {
        Map<String, Object> m = handle(v, "تبويبات_سفلية_زجاجية",
                "عين_تبويبات_سفلية");
        int index = tabIndex(m, value, "عين_تبويبات_سفلية");
        boolean changed = (int) num(m.get("value")) != index;
        m.put("value", (long) index);
        applyTabs(m);
        if (changed) fire(m, (long) index);
        return (long) index;
    }
    public static Object pressGlassTab(Object v, Object value) {
        Map<String, Object> m = handle(v, "تبويبات_سفلية_زجاجية",
                "اضغط_تبويب_سفلي");
        int index = tabIndex(m, value, "اضغط_تبويب_سفلي");
        m.put("value", (long) index);
        applyTabs(m);
        fire(m, (long) index);
        return (long) index;
    }

    // ---------------- بطاقة قابلة للقلب ----------------
    private static LinearLayout flipFace(Context c, String title,
                                         String body, boolean back) {
        LinearLayout face = new LinearLayout(c);
        face.setOrientation(LinearLayout.VERTICAL);
        face.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        face.setMinimumHeight(dp(c, 120));
        face.setBackground(bg(c, back ? SahlUI.ACCENT_SOFT
                : SahlUI.SURFACE, SahlUI.RADIUS));
        SahlUI.softShadow(face, SahlUI.ELEVATION);
        face.addView(label(c, title, 16, SahlUI.TEXT, true));
        TextView b = label(c, body, 13.5f, SahlUI.TEXT_DIM, false);
        b.setPadding(0, dp(c, 6), 0, 0);
        face.addView(b);
        TextView hint = label(c, "اضغط للقلب", 11.5f,
                SahlUI.ACCENT, true);
        hint.setPadding(0, dp(c, 10), 0, 0);
        face.addView(hint);
        return face;
    }
    public static View flipCard(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 2 || args.length > 4)
            throw new RuntimeException("بطاقة_قابلة_للقلب بتاخد عنوان"
                    + " ونص أمامي وعنوان ونص خلفي اختياريين ورد اختياري");
        Context c = parent.getContext();
        FrameLayout frame = new FrameLayout(c);
        parent.addView(frame, SahlUI.lp(parent, 10));
        Map<String, Object> m = state(frame);
        m.put("__ui38", "بطاقة_قابلة_للقلب");
        m.put("value", "أمامي");
        m.put("__cb", cb[0]);
        LinearLayout front = flipFace(c, text(args[0]), text(args[1]),
                false);
        LinearLayout back = flipFace(c,
                args.length > 2 ? text(args[2]) : text(args[0]),
                args.length > 3 ? text(args[3]) : "", true);
        back.setVisibility(View.GONE);
        frame.addView(front, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        frame.addView(back, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        m.put("__front", front);
        m.put("__back", back);
        frame.setContentDescription(text(args[0]) + "، بطاقة قابلة للقلب");
        frame.setOnClickListener(v -> flipCardToggle(frame));
        SahlUI.enter(frame, parent.getChildCount());
        return frame;
    }
    public static Object flipState(Object v) {
        return handle(v, "بطاقة_قابلة_للقلب", "حالة_قلب").get("value");
    }
    public static Object flipCardToggle(Object v) {
        Map<String, Object> m = handle(v, "بطاقة_قابلة_للقلب",
                "اقلب_بطاقة");
        boolean toBack = "أمامي".equals(m.get("value"));
        m.put("value", toBack ? "خلفي" : "أمامي");
        View front = (View) m.get("__front");
        View back = (View) m.get("__back");
        if (v instanceof View && front != null && back != null) {
            View frame = (View) v;
            if (SahlUI.reducedMotion(frame.getContext())) {
                front.setVisibility(toBack ? View.GONE : View.VISIBLE);
                back.setVisibility(toBack ? View.VISIBLE : View.GONE);
            } else {
                frame.setCameraDistance(
                        dp(frame.getContext(), 8000));
                frame.animate().rotationY(90f).setDuration(160)
                        .withEndAction(() -> {
                            front.setVisibility(toBack
                                    ? View.GONE : View.VISIBLE);
                            back.setVisibility(toBack
                                    ? View.VISIBLE : View.GONE);
                            frame.setRotationY(-90f);
                            frame.animate().rotationY(0f)
                                    .setDuration(160).start();
                        }).start();
            }
        }
        fire(m, m.get("value"));
        return m.get("value");
    }

    // ---------------- شارة إشعار ----------------
    public static View notificationBadge(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 1 || args.length > 2)
            throw new RuntimeException("شارة_إشعار بتاخد عنوان وعدد"
                    + " اختياري ورد اختياري");
        long count = args.length > 1
                ? Math.max(0, (long) num(args[1])) : 0;
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER_HORIZONTAL);
        box.setPadding(dp(c, 10), dp(c, 8), dp(c, 10), dp(c, 8));
        parent.addView(box, SahlUI.lp(parent, 10));
        Map<String, Object> m = state(box);
        m.put("__ui38", "شارة_إشعار");
        m.put("value", count);
        m.put("__cb", cb[0]);
        FrameLayout holder = new FrameLayout(c);
        int holderSize = dp(c, 56);
        holder.setLayoutParams(new LinearLayout.LayoutParams(
                holderSize, holderSize));
        GradientDrawable circle = new GradientDrawable();
        circle.setShape(GradientDrawable.OVAL);
        circle.setColor(SahlUI.ACCENT_SOFT);
        circle.setStroke(dp(c, 1), SahlUI.OUTLINE);
        View disc = new View(c);
        disc.setBackground(circle);
        int discSize = dp(c, 48);
        FrameLayout.LayoutParams dpParams =
                new FrameLayout.LayoutParams(discSize, discSize);
        dpParams.gravity = Gravity.CENTER;
        holder.addView(disc, dpParams);
        View ic = icon(c, "notifications", 24, SahlUI.ACCENT);
        FrameLayout.LayoutParams ip =
                new FrameLayout.LayoutParams(dp(c, 24), dp(c, 24));
        ip.gravity = Gravity.CENTER;
        holder.addView(ic, ip);
        TextView badge = label(c, "", 10.5f, SahlUI.ON_ACCENT, true);
        badge.setGravity(Gravity.CENTER);
        badge.setPadding(dp(c, 6), dp(c, 2), dp(c, 6), dp(c, 2));
        badge.setBackground(SahlUI.rounded(0xFFB3543F, 999, c));
        FrameLayout.LayoutParams bp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        bp.gravity = Gravity.TOP | Gravity.END;
        holder.addView(badge, bp);
        box.addView(holder);
        TextView title = label(c, text(args[0]), 12.5f,
                SahlUI.TEXT, true);
        title.setGravity(Gravity.CENTER);
        title.setPadding(0, dp(c, 4), 0, 0);
        box.addView(title);
        m.put("__badge", badge);
        applyBadge(m);
        box.setContentDescription(text(args[0]));
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }
    private static void applyBadge(Map<String, Object> m) {
        Object badgeObj = m.get("__badge");
        if (!(badgeObj instanceof TextView)) return;
        String t = text(badgeCountText(m.get("value")));
        TextView badge = (TextView) badgeObj;
        badge.setText(t);
        badge.setVisibility(t.isEmpty() ? View.GONE : View.VISIBLE);
    }
    public static Object notifBadgeValue(Object v) {
        return handle(v, "شارة_إشعار", "قيمة_شارة_إشعار").get("value");
    }
    public static Object setNotifBadge(Object v, Object count) {
        Map<String, Object> m = handle(v, "شارة_إشعار",
                "عين_شارة_إشعار");
        long value = Math.max(0, (long) num(count));
        boolean changed = (long) num(m.get("value")) != value;
        m.put("value", value);
        applyBadge(m);
        if (changed) fire(m, value);
        return value;
    }

    // ---------------- قائمة سياق ----------------
    private static List<String> validateMenuItems(Object value) {
        if (!(value instanceof List)
                || ((List<?>) value).isEmpty()
                || ((List<?>) value).size() > 12)
            throw new RuntimeException("قائمة_سياق بتاخد قائمة من"
                    + " عنصر لـ12 عنصراً نصياً");
        List<String> out = new ArrayList<>();
        for (Object item : (List<?>) value) {
            String title = item instanceof Map
                    ? text(((Map<?, ?>) item).containsKey("عنوان")
                            ? ((Map<?, ?>) item).get("عنوان")
                            : ((Map<?, ?>) item).get("title"))
                    : text(item);
            if (title.isEmpty())
                throw new RuntimeException(
                        "عنصر قائمة سياق من غير عنوان");
            out.add(title);
        }
        return out;
    }
    public static View contextMenu(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length != 2)
            throw new RuntimeException("قائمة_سياق بتاخد عنوان وقائمة"
                    + " عناصر ورد اختياري");
        List<String> items = validateMenuItems(args[1]);
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui38", "قائمة_سياق");
        m.put("items", items);
        m.put("value", "");
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        head.setMinimumHeight(dp(c, 48));
        TextView title = label(c, text(args[0]), 15, SahlUI.TEXT, true);
        head.addView(title, weight());
        head.addView(icon(c, "menu", 22, SahlUI.ACCENT));
        box.addView(head);
        TextView chosen = label(c, "اضغط أو اضغط مطولاً لفتح القائمة",
                12.5f, SahlUI.TEXT_DIM, false);
        box.addView(chosen);
        m.put("__chosen", chosen);
        box.setContentDescription(text(args[0]) + "، قائمة سياق");
        box.setOnClickListener(v -> openContextMenu(box));
        box.setOnLongClickListener(v -> {
            openContextMenu(box);
            return true;
        });
        return box;
    }
    public static Object contextMenuValue(Object v) {
        return handle(v, "قائمة_سياق", "قيمة_قائمة_سياق").get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object pressContextMenu(Object v, Object itemObj) {
        Map<String, Object> m = handle(v, "قائمة_سياق",
                "اضغط_قائمة_سياق");
        String item = text(itemObj);
        List<String> items = (List<String>) m.get("items");
        if (items == null || !items.contains(item))
            throw new RuntimeException(
                    "عنصر قائمة سياق مش موجود «" + item + "»");
        m.put("value", item);
        Object chosenObj = m.get("__chosen");
        if (chosenObj instanceof TextView)
            ((TextView) chosenObj).setText("اخترت: " + item);
        fire(m, item);
        return item;
    }
    @SuppressWarnings("unchecked")
    public static Object openContextMenu(Object v) {
        Map<String, Object> m = handle(v, "قائمة_سياق",
                "افتح_قائمة_سياق");
        if (!(v instanceof View)) return false;
        View anchor = (View) v;
        PopupMenu menu = new PopupMenu(anchor.getContext(), anchor);
        List<String> items = (List<String>) m.get("items");
        if (items == null) return false;
        for (int i = 0; i < items.size(); i++)
            menu.getMenu().add(0, i, i, items.get(i));
        menu.setOnMenuItemClickListener(item -> {
            pressContextMenu(v, items.get(item.getItemId()));
            return true;
        });
        menu.show();
        return true;
    }

    // ---------------- سحب للتحديث ----------------
    public static View pullToRefresh(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length > 1)
            throw new RuntimeException("سحب_للتحديث بياخد عنوان"
                    + " اختياري ورد اختياري");
        String labelText = args.length > 0
                ? text(args[0]) : "اسحب للتحديث";
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui38", "سحب_للتحديث");
        m.put("refreshing", false);
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        head.setGravity(Gravity.CENTER);
        View ic = icon(c, "refresh", 24, SahlUI.ACCENT);
        head.addView(ic);
        TextView title = label(c, labelText, 14.5f, SahlUI.TEXT, true);
        title.setPadding(dp(c, 10), 0, 0, 0);
        head.addView(title);
        box.addView(head);
        m.put("__icon", ic);
        m.put("__title", title);
        m.put("__label", labelText);
        final float[] downY = {0};
        box.setOnTouchListener((view, event) -> {
            switch (event.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    downY[0] = event.getRawY();
                    return true;
                case MotionEvent.ACTION_MOVE: {
                    float dy = event.getRawY() - downY[0];
                    if (dy > 0)
                        box.setTranslationY(Math.min(dy * 0.45f,
                                dp(c, 72)));
                    return true;
                }
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL: {
                    boolean trigger =
                            box.getTranslationY() >= dp(c, 34);
                    box.animate().translationY(0f)
                            .setDuration(180).start();
                    if (trigger) triggerPullRefresh(box);
                    return true;
                }
                default: return false;
            }
        });
        box.setContentDescription(labelText);
        return box;
    }
    public static Object pullRefreshState(Object v) {
        return handle(v, "سحب_للتحديث", "حالة_سحب_تحديث")
                .get("refreshing");
    }
    public static Object triggerPullRefresh(Object v) {
        Map<String, Object> m = handle(v, "سحب_للتحديث",
                "حدث_سحب_للتحديث");
        if (Boolean.TRUE.equals(m.get("refreshing"))) return false;
        m.put("refreshing", true);
        Object titleObj = m.get("__title");
        if (titleObj instanceof TextView)
            ((TextView) titleObj).setText("جاري التحديث...");
        Object iconObj = m.get("__icon");
        if (iconObj instanceof View) {
            View ic = (View) iconObj;
            if (!SahlUI.reducedMotion(ic.getContext())) {
                ObjectAnimator spin = ObjectAnimator.ofFloat(
                        ic, "rotation", 0f, 360f);
                spin.setDuration(800);
                spin.setRepeatCount(ValueAnimator.INFINITE);
                spin.setInterpolator(new LinearInterpolator());
                spin.start();
                m.put("__spin", spin);
            }
        }
        fire(m, true);
        return true;
    }
    public static Object finishPullRefresh(Object v) {
        Map<String, Object> m = handle(v, "سحب_للتحديث",
                "انهي_سحب_للتحديث");
        boolean was = Boolean.TRUE.equals(m.get("refreshing"));
        m.put("refreshing", false);
        Object spinObj = m.get("__spin");
        if (spinObj instanceof ObjectAnimator)
            ((ObjectAnimator) spinObj).cancel();
        Object iconObj = m.get("__icon");
        if (iconObj instanceof View) ((View) iconObj).setRotation(0f);
        Object titleObj = m.get("__title");
        if (titleObj instanceof TextView)
            ((TextView) titleObj).setText(text(m.get("__label")));
        return was;
    }

    // ---------------- منزلق نطاق ----------------
    private static SeekBar rangeBar(Context c) {
        SeekBar bar = new SeekBar(c);
        bar.setMax(1000);
        android.content.res.ColorStateList tint =
                android.content.res.ColorStateList.valueOf(SahlUI.ACCENT);
        bar.setProgressTintList(tint);
        bar.setThumbTintList(tint);
        bar.setMinHeight(dp(c, 48));
        return bar;
    }
    public static View rangeSlider(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 3 || args.length > 5)
            throw new RuntimeException("منزلق_نطاق بياخد عنوان وأدنى"
                    + " وأقصى ومن وإلى اختياريين ورد اختياري");
        double lo = num(args[1]), hi = num(args[2]);
        if (lo >= hi)
            throw new RuntimeException("منزلق_نطاق الحد الأدنى لازم"
                    + " يكون أصغر من الأقصى");
        double low = args.length > 3 ? num(args[3]) : lo;
        double high = args.length > 4 ? num(args[4]) : hi;
        @SuppressWarnings("unchecked")
        List<Object> normalized = (List<Object>) normalizeRange(
                low, high, lo, hi);
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui38", "منزلق_نطاق");
        m.put("min", norm(lo));
        m.put("max", norm(hi));
        m.put("low", normalized.get(0));
        m.put("high", normalized.get(1));
        m.put("__cb", cb[0]);
        m.put("__guard", false);
        LinearLayout head = row(c);
        TextView title = label(c, text(args[0]), 15, SahlUI.TEXT, true);
        head.addView(title, weight());
        TextView value = label(c, "", 13.5f, SahlUI.ACCENT, true);
        head.addView(value);
        box.addView(head);
        m.put("__valueLabel", value);
        TextView fromLabel = label(c, "من", 12, SahlUI.TEXT_DIM, true);
        box.addView(fromLabel);
        SeekBar fromBar = rangeBar(c);
        box.addView(fromBar);
        TextView toLabel = label(c, "إلى", 12, SahlUI.TEXT_DIM, true);
        box.addView(toLabel);
        SeekBar toBar = rangeBar(c);
        box.addView(toBar);
        m.put("__fromBar", fromBar);
        m.put("__toBar", toBar);
        SeekBar.OnSeekBarChangeListener listener =
                new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar sb,
                    int progress, boolean fromUser) {
                if (!fromUser
                        || Boolean.TRUE.equals(m.get("__guard")))
                    return;
                double span = num(m.get("max")) - num(m.get("min"));
                double picked = num(m.get("min"))
                        + span * progress / 1000.0;
                double newLow = sb == fromBar
                        ? Math.min(picked, num(m.get("high")))
                        : num(m.get("low"));
                double newHigh = sb == toBar
                        ? Math.max(picked, num(m.get("low")))
                        : num(m.get("high"));
                applyRange(m, newLow, newHigh, true);
            }
            @Override public void onStartTrackingTouch(SeekBar sb) {}
            @Override public void onStopTrackingTouch(SeekBar sb) {}
        };
        fromBar.setOnSeekBarChangeListener(listener);
        toBar.setOnSeekBarChangeListener(listener);
        applyRange(m, num(m.get("low")), num(m.get("high")), false);
        box.setContentDescription(text(args[0]) + "، منزلق نطاق");
        return box;
    }
    private static Map<String, Object> rangeDict(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("من", m.get("low"));
        out.put("إلى", m.get("high"));
        return out;
    }
    private static void applyRange(Map<String, Object> m, double low,
                                   double high, boolean notify) {
        @SuppressWarnings("unchecked")
        List<Object> normalized = (List<Object>) normalizeRange(
                low, high, m.get("min"), m.get("max"));
        boolean changed = !normalized.get(0).equals(m.get("low"))
                || !normalized.get(1).equals(m.get("high"));
        m.put("low", normalized.get(0));
        m.put("high", normalized.get(1));
        double lo = num(m.get("min")), span = num(m.get("max")) - lo;
        m.put("__guard", true);
        Object fromObj = m.get("__fromBar");
        Object toObj = m.get("__toBar");
        if (fromObj instanceof SeekBar)
            ((SeekBar) fromObj).setProgress(span == 0 ? 0
                    : (int) Math.round(
                            (num(m.get("low")) - lo) / span * 1000));
        if (toObj instanceof SeekBar)
            ((SeekBar) toObj).setProgress(span == 0 ? 0
                    : (int) Math.round(
                            (num(m.get("high")) - lo) / span * 1000));
        m.put("__guard", false);
        Object labelObj = m.get("__valueLabel");
        if (labelObj instanceof TextView)
            ((TextView) labelObj).setText(
                    text(m.get("low")) + " – " + text(m.get("high")));
        if (notify && changed) fire(m, rangeDict(m));
    }
    public static Object rangeValue(Object v) {
        return rangeDict(handle(v, "منزلق_نطاق", "قيمة_نطاق"));
    }
    public static Object setRange(Object v, Object low, Object high) {
        Map<String, Object> m = handle(v, "منزلق_نطاق", "عين_نطاق");
        applyRange(m, num(low), num(high), true);
        return rangeDict(m);
    }

    // ---------------- عارض صورة قابل للتكبير ----------------
    private static Bitmap assetBitmap(String path) {
        Activity act = SahlRT.activity;
        if (act == null) return null;
        String[] tries = path.contains("/") ? new String[]{path}
                : new String[]{"images/" + path, "icons/" + path, path};
        for (String t : tries) {
            try (InputStream in = act.getAssets().open(t)) {
                Bitmap b = BitmapFactory.decodeStream(in);
                if (b != null) return b;
            } catch (Exception ignored) { }
        }
        return null;
    }
    private static void loadZoomImage(Map<String, Object> m,
                                      ImageView image, String source) {
        if (source.startsWith("https://")) {
            new Thread(() -> {
                Bitmap bitmap = null;
                HttpURLConnection conn = null;
                try {
                    conn = (HttpURLConnection)
                            new URL(source).openConnection();
                    conn.setConnectTimeout(10000);
                    conn.setReadTimeout(15000);
                    try (InputStream in = conn.getInputStream()) {
                        bitmap = BitmapFactory.decodeStream(in);
                    }
                } catch (Exception ignored) {
                } finally {
                    if (conn != null) conn.disconnect();
                }
                final Bitmap loaded = bitmap;
                image.post(() -> {
                    if (loaded != null) {
                        image.setImageBitmap(loaded);
                        m.put("حالة_تحميل", "جاهزة");
                    } else m.put("حالة_تحميل", "فشل");
                });
            }).start();
            return;
        }
        Bitmap bitmap = null;
        if (source.startsWith("content://")
                || source.startsWith("file://")) {
            try {
                Activity act = SahlRT.activity;
                if (act != null) {
                    try (InputStream in = act.getContentResolver()
                            .openInputStream(Uri.parse(source))) {
                        bitmap = BitmapFactory.decodeStream(in);
                    }
                }
            } catch (Exception ignored) { }
        } else bitmap = assetBitmap(source);
        if (bitmap != null) {
            image.setImageBitmap(bitmap);
            m.put("حالة_تحميل", "جاهزة");
        } else m.put("حالة_تحميل", "غير_موجودة");
    }
    public static View zoomableImage(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 1 || args.length > 2)
            throw new RuntimeException("عارض_صورة_مكبر بياخد مصدر"
                    + " صورة وارتفاع اختياري ورد اختياري");
        String source = text(args[0]).trim();
        if (source.isEmpty())
            throw new RuntimeException("عارض_صورة_مكبر بياخد مسار"
                    + " صورة من assets أو رابط content/https");
        if (source.startsWith("http://"))
            throw new RuntimeException(
                    "عارض_صورة_مكبر بياخد https بس مش http مكشوف");
        Context c = parent.getContext();
        FrameLayout frame = new FrameLayout(c);
        frame.setBackground(bg(c, SahlUI.SURFACE_HIGH, SahlUI.RADIUS));
        frame.setClipToOutline(true);
        LinearLayout.LayoutParams fp = SahlUI.lp(parent, 10);
        fp.height = dp(c, args.length > 1
                ? (float) num(args[1]) : 280);
        parent.addView(frame, fp);
        Map<String, Object> m = state(frame);
        m.put("__ui38", "عارض_صورة_مكبر");
        m.put("source", source);
        m.put("value", 1L);
        m.put("حالة_تحميل", "تحميل");
        m.put("__cb", cb[0]);
        ImageView image = new ImageView(c);
        image.setScaleType(ImageView.ScaleType.FIT_CENTER);
        frame.addView(image, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT));
        TextView hint = label(c, "قرّص أو انقر مرتين للتكبير",
                11.5f, SahlUI.TEXT_DIM, true);
        hint.setPadding(dp(c, 10), dp(c, 4), dp(c, 10), dp(c, 4));
        hint.setBackground(glassBg(c, 999));
        FrameLayout.LayoutParams hp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        hp.gravity = Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL;
        hp.bottomMargin = dp(c, 10);
        frame.addView(hint, hp);
        m.put("__image", image);
        loadZoomImage(m, image, source);
        ScaleGestureDetector scaler = new ScaleGestureDetector(c,
                new ScaleGestureDetector.SimpleOnScaleGestureListener() {
            @Override public boolean onScale(
                    ScaleGestureDetector detector) {
                setImageZoom(frame, num(m.get("value"))
                        * detector.getScaleFactor());
                return true;
            }
        });
        GestureDetector gestures = new GestureDetector(c,
                new GestureDetector.SimpleOnGestureListener() {
            @Override public boolean onDoubleTap(MotionEvent e) {
                setImageZoom(frame,
                        num(m.get("value")) > 1 ? 1 : 2.5);
                return true;
            }
            @Override public boolean onScroll(MotionEvent e1,
                    MotionEvent e2, float dx, float dy) {
                if (num(m.get("value")) > 1) {
                    image.setTranslationX(
                            image.getTranslationX() - dx);
                    image.setTranslationY(
                            image.getTranslationY() - dy);
                    return true;
                }
                return false;
            }
        });
        frame.setOnTouchListener((view, event) -> {
            boolean scaled = scaler.onTouchEvent(event);
            boolean gestured = gestures.onTouchEvent(event);
            return scaled || gestured
                    || event.getActionMasked()
                            == MotionEvent.ACTION_DOWN;
        });
        frame.setContentDescription("عارض صورة قابل للتكبير");
        SahlUI.enter(frame, parent.getChildCount());
        return frame;
    }
    public static Object imageZoomValue(Object v) {
        return handle(v, "عارض_صورة_مكبر", "قيمة_تكبير_صورة")
                .get("value");
    }
    public static Object setImageZoom(Object v, Object scale) {
        Map<String, Object> m = handle(v, "عارض_صورة_مكبر",
                "عين_تكبير_صورة");
        Object clamped = clampValue(scale, 1, 5);
        boolean changed = !clamped.equals(m.get("value"));
        m.put("value", clamped);
        Object imageObj = m.get("__image");
        if (imageObj instanceof ImageView) {
            ImageView image = (ImageView) imageObj;
            float s = (float) num(clamped);
            image.setScaleX(s);
            image.setScaleY(s);
            if (s <= 1f) {
                image.setTranslationX(0f);
                image.setTranslationY(0f);
            }
        }
        if (changed) fire(m, clamped);
        return clamped;
    }
    public static Object zoomImageState(Object v) {
        Map<String, Object> m = handle(v, "عارض_صورة_مكبر",
                "حالة_عارض_صورة");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("مصدر", m.get("source"));
        out.put("تكبير", m.get("value"));
        out.put("حالة", m.get("حالة_تحميل"));
        return out;
    }
}
