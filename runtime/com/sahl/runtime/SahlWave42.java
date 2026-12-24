package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة 42 (B) — أندرويد وتصميم: رسوم أفقية ومجوفة وشرارة
 * ومقارنة (Canvas)، حقول بريد ورابط وملاحظة واختيار متعدد
 * ومستوى، وزجاج ويب (WebView حقيقي https فقط، جافاسكربت
 * مقفولة) وشريط علوي وملف وأزرار ومهام وشبكة صور أصول
 * وقصص دائرية. نفس دلالات sahl_lang/wave42_android.py.
 * حدود: الملف والمهام والقصص حالة وردود من بيانات معطاة،
 * مش خدمة حسابات ولا مزامنة؛ الزجاج تدرج شفاف بلمعة
 * وحدود، والضبابية الحقيقية في زجاج_سائل (موجة 13).
 */
public final class SahlWave42 {
    private SahlWave42() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static String text(Object v) { return SahlRT.text(v); }
    private static double num(Object v) {
        if (v instanceof Number) return SahlRT.num(v);
        try { return Double.parseDouble(text(v).trim()); }
        catch (Exception e) { return 0; }
    }
    private static Object norm(double v) {
        return v == Math.floor(v) && Math.abs(v) < 9e15
                ? (Object) (long) v : (Object) v;
    }
    private static Object clamp(Object value, double lo, double hi) {
        if (lo > hi) { double t = lo; lo = hi; hi = t; }
        return norm(Math.max(lo, Math.min(hi, num(value))));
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
            if (kind.equals(m.get("__ui42"))) return m;
        }
        throw new RuntimeException(
                "«" + name + "» محتاجة مكون " + kind + " من دالة إنشائه");
    }
    private static void fire(Map<String, Object> m, Object value) {
        Object cb = m.get("__cb");
        if (cb != null) {
            try { SahlRT.callFn(cb, value); }
            catch (Throwable e) { SahlRT.print("خطأ: " + e.getMessage()); }
        }
    }
    private static void redraw(Map<String, Object> m) {
        Object r = m.get("__redraw");
        if (r instanceof Runnable) ((Runnable) r).run();
    }
    private static void setValue(Map<String, Object> m, String key,
                                 Object value) {
        Object old = m.get(key);
        if (old == null ? value != null : !old.equals(value)) {
            m.put(key, value);
            redraw(m);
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
    /** زجاج: تدرج أخضر هادي شفاف جزئياً بلمعة وحدود فاتحة. */
    private static LinearLayout glassCard(ViewGroup parent,
                                          boolean deep) {
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 18), dp(c, 16), dp(c, 18), dp(c, 18));
        int[] colors = deep
                ? new int[]{0xE6256B57, 0xD94E8A74, 0xCC7FB894}
                : new int[]{0xD9E3EFE9, 0xCCFFFFFF, 0xD9E3EFE9};
        GradientDrawable g = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR, colors);
        g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
        g.setStroke(dp(c, 1), deep ? 0x66FFFFFF : 0xAA256B57);
        box.setBackground(g);
        SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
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
        b.setClickable(true);
        b.setFocusable(true);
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
    private static void arity(Object[] args, int lo, int hi,
                              String name) {
        if (args.length < lo || args.length > hi)
            throw new RuntimeException("«" + name + "» بتاخد "
                    + (lo == hi ? lo : lo + ".." + hi) + " قيمة، جالها "
                    + args.length);
    }
    @SuppressWarnings("unchecked")
    private static List<Object> listOf(Object v) {
        if (v instanceof List) return (List<Object>) v;
        if (v instanceof Object[]) return Arrays.asList((Object[]) v);
        return null;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> mapOf(Object v) {
        return v instanceof Map ? (Map<String, Object>) v : null;
    }
    private static Object getAny(Map<String, Object> m,
                                 String ar, String en) {
        return m.containsKey(ar) ? m.get(ar) : m.get(en);
    }
    private static int indexOf(List<String> titles, Object value,
                               String label) {
        if (value instanceof String
                && !text(value).trim().matches("-?\\d+")) {
            int i = titles.indexOf(text(value));
            if (i < 0) throw new RuntimeException(
                    label + " مش موجود «" + text(value) + "»");
            return i;
        }
        return Math.max(0, Math.min(titles.size() - 1,
                (int) num(value)));
    }
    private static List<String> titlesOf(
            List<Map<String, Object>> items, String key) {
        List<String> out = new ArrayList<>();
        for (Map<String, Object> m : items) out.add(text(m.get(key)));
        return out;
    }
    private static Bitmap assetBitmap(String path) {
        Activity a = SahlRT.activity;
        if (a == null || path == null || path.isEmpty()) return null;
        String[] tries = path.contains("/")
                ? new String[]{path}
                : new String[]{"images/" + path, "icons/" + path, path};
        for (String t : tries) {
            try (InputStream in = a.getAssets().open(t)) {
                Bitmap b = BitmapFactory.decodeStream(in);
                if (b != null) return b;
            } catch (Exception ignored) { }
        }
        return null;
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object normalizeEmail(Object value) {
        return text(value).trim().toLowerCase();
    }
    public static Object isValidEmail(Object value) {
        String t = text(normalizeEmail(value));
        if (t.length() > 254 || t.contains("..")) return false;
        if (!t.matches("[A-Za-z0-9._%+\\-]+@[A-Za-z0-9.\\-]+"
                + "\\.[A-Za-z]{2,}")) return false;
        int at = t.indexOf('@');
        String local = t.substring(0, at);
        String domain = t.substring(at + 1);
        return !local.startsWith(".") && !local.endsWith(".")
                && !domain.startsWith("-") && !domain.startsWith(".");
    }
    public static Object normalizeUrl(Object value) {
        String t = text(value).trim().replace(" ", "");
        if (t.isEmpty()) return "";
        String low = t.toLowerCase();
        if (low.startsWith("http://")) t = "https://" + t.substring(7);
        else if (t.contains("://")) {
            if (!low.startsWith("https://")) return "";
        } else if (t.split("/")[0].contains(":")) return "";
        else t = "https://" + t;
        String rest = t.substring(8);
        String host = rest.split("/")[0].split("\\?")[0].split("#")[0];
        if (host.isEmpty() || !host.contains(".")
                || host.startsWith(".") || host.endsWith(".")
                || host.contains("..")) return "";
        if (!host.matches("[A-Za-z0-9.\\-]+(:\\d{1,5})?")) return "";
        return t;
    }
    public static Object isValidUrl(Object value) {
        return !text(normalizeUrl(value)).isEmpty();
    }
    public static Object partPercent(Object part, Object total) {
        double tot = num(total);
        if (tot <= 0) return 0L;
        double pct = Math.max(0, Math.min(100, num(part) / tot * 100));
        return norm(Math.floor(pct * 10 + 0.5) / 10);
    }
    public static Object valuesTrend(Object values) {
        List<Object> vals = listOf(values);
        if (vals == null || vals.size() < 2) return "ثابت";
        double first = num(vals.get(0));
        double last = num(vals.get(vals.size() - 1));
        double base = Math.max(1, Math.abs(first));
        if (last > first + base * 0.01) return "صاعد";
        if (last < first - base * 0.01) return "هابط";
        return "ثابت";
    }

    // ---------------- تحقق مدخلات ----------------
    private static List<Object> items(Object value, int lo, int hi,
                                      String label) {
        List<Object> raw = listOf(value);
        if (raw == null || raw.size() < lo || raw.size() > hi)
            throw new RuntimeException(label + " بياخد من " + lo
                    + " لـ" + hi + " عنصراً");
        return raw;
    }
    private static List<Map<String, Object>> titled(
            Object value, int lo, int hi, String label) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(value, lo, hi, label)) {
            String title;
            double amount;
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            if (m != null) {
                title = text(getAny(m, "عنوان", "title"));
                amount = num(getAny(m, "قيمة", "value"));
            } else if (pair != null && pair.size() >= 2) {
                title = text(pair.get(0));
                amount = num(pair.get(1));
            } else throw new RuntimeException(
                    "عنصر " + label + " لازم {عنوان، قيمة}");
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException("عنصر " + label
                        + " من غير عنوان أو عنوانه مكرر");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("قيمة", norm(amount));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateBars(Object v) {
        List<Map<String, Object>> out =
                titled(v, 1, 12, "رسم_أعمدة_أفقية");
        for (Map<String, Object> i : out)
            if (num(i.get("قيمة")) < 0) throw new RuntimeException(
                    "الأعمدة الأفقية قيمها ماينفعش تكون سالبة");
        return out;
    }
    private static List<Map<String, Object>> validateDonut(Object v) {
        List<Map<String, Object>> out =
                titled(v, 2, 8, "رسم_دائري_مجوف");
        for (Map<String, Object> i : out)
            if (num(i.get("قيمة")) <= 0) throw new RuntimeException(
                    "شرائح الرسم المجوف لازم تكون موجبة");
        return out;
    }
    private static List<Object> validateSpark(Object v) {
        List<Object> out = new ArrayList<>();
        for (Object x : items(v, 2, 60, "رسم_شرارة"))
            out.add(norm(num(x)));
        return out;
    }
    private static List<Map<String, Object>> validateCompare(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 1, 8, "رسم_مقارنة")) {
            String title;
            double before, after;
            Map<String, Object> m = mapOf(item);
            List<Object> triple = listOf(item);
            if (m != null) {
                title = text(getAny(m, "عنوان", "title"));
                before = num(getAny(m, "قبل", "before"));
                after = num(getAny(m, "بعد", "after"));
            } else if (triple != null && triple.size() >= 3) {
                title = text(triple.get(0));
                before = num(triple.get(1));
                after = num(triple.get(2));
            } else throw new RuntimeException(
                    "عنصر رسم_مقارنة لازم {عنوان، قبل، بعد}");
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "عنصر مقارنة من غير عنوان أو عنوانه مكرر");
            if (before < 0 || after < 0) throw new RuntimeException(
                    "قيم المقارنة ماينفعش تكون سالبة");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("قبل", norm(before));
            o.put("بعد", norm(after));
            out.add(o);
        }
        return out;
    }
    private static List<String> validateOptions(Object v) {
        List<String> out = new ArrayList<>();
        for (Object raw : items(v, 2, 20, "اختيار_متعدد")) {
            Map<String, Object> m = mapOf(raw);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(raw);
            if (title.isEmpty() || out.contains(title))
                throw new RuntimeException(
                        "خيار اختيار متعدد فاضي أو مكرر");
            out.add(title);
        }
        return out;
    }
    private static List<String> validateLevels(Object v) {
        if (v == null)
            return new ArrayList<>(Arrays.asList(
                    "منخفض", "متوسط", "عالي"));
        List<String> out = new ArrayList<>();
        for (Object raw : items(v, 2, 6, "منتقي_مستوى")) {
            String title = text(raw);
            if (title.isEmpty() || out.contains(title))
                throw new RuntimeException("مستوى فاضي أو مكرر");
            out.add(title);
        }
        return out;
    }
    private static List<Map<String, Object>> validateActions(
            Object v, int lo, int hi, String label) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, lo, hi, label)) {
            Map<String, Object> m = mapOf(item);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(item);
            String iconName = m != null
                    ? text(getAny(m, "أيقونة", "icon")) : "apps";
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException("إجراء " + label
                        + " من غير عنوان أو عنوانه مكرر");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("أيقونة", iconName.isEmpty() ? "apps" : iconName);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateTasks(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 1, 30, "قائمة_مهام_زجاجية")) {
            Map<String, Object> m = mapOf(item);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(item);
            boolean done = m != null
                    && Boolean.TRUE.equals(getAny(m, "تم", "done"));
            String note = m != null
                    ? text(getAny(m, "نص", "note")) : "";
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "مهمة زجاجية من غير عنوان أو عنوانها مكرر");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("تم", done);
            o.put("نص", note);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePhotos(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 1, 24, "شبكة_صور_زجاجية")) {
            Map<String, Object> m = mapOf(item);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(item);
            String path = "";
            if (m != null) {
                Object p = getAny(m, "صورة", "image");
                if (p == null) p = m.get("path");
                path = text(p);
            }
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "صورة شبكة من غير عنوان أو عنوانها مكرر");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("صورة", path);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateRings(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 1, 20, "شريط_قصص_دائري")) {
            Map<String, Object> m = mapOf(item);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(item);
            String path = "";
            boolean seen = false;
            if (m != null) {
                Object p = getAny(m, "صورة", "image");
                if (p == null) p = m.get("path");
                path = text(p);
                seen = Boolean.TRUE.equals(getAny(m, "شوهدت", "seen"));
            }
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "قصة دائرية من غير عنوان أو عنوانها مكرر");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("صورة", path);
            o.put("شوهدت", seen);
            out.add(o);
        }
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private static final class Chart42View extends View {
        private final Map<String, Object> m;
        private final String kind;
        Chart42View(Context c, Map<String, Object> state, String kind) {
            super(c);
            this.m = state;
            this.kind = kind;
            setContentDescription(kind);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            int height = "شرارة".equals(kind) ? 110
                    : "مجوف".equals(kind) ? 220 : 210;
            setMeasuredDimension(width, dp(getContext(), height));
        }
        @SuppressWarnings("unchecked")
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float pad = dp(c, 10), w = getWidth() - pad * 2;
            float top = dp(c, 10), bottom = getHeight() - dp(c, 12);
            float height = Math.max(1, bottom - top);
            if ("أفقية".equals(kind)) {
                List<Map<String, Object>> bars =
                        (List<Map<String, Object>>) m.get("value");
                double max = 0;
                for (Map<String, Object> b : bars)
                    max = Math.max(max, num(b.get("قيمة")));
                if (max == 0) max = 1;
                float rowH = height / bars.size();
                float labelW = dp(c, 84);
                for (int i = 0; i < bars.size(); i++) {
                    float y = top + i * rowH;
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 12));
                    p.setTextAlign(Paint.Align.RIGHT);
                    canvas.drawText(text(bars.get(i).get("عنوان")),
                            pad + labelW - dp(c, 6),
                            y + rowH / 2 + dp(c, 4), p);
                    float bw = (float) ((w - labelW - dp(c, 44))
                            * num(bars.get(i).get("قيمة")) / max);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawRoundRect(new RectF(pad + labelW,
                            y + dp(c, 4), pad + labelW + Math.max(
                                    dp(c, 4), bw),
                            y + rowH - dp(c, 4)),
                            dp(c, 8), dp(c, 8), p);
                    p.setColor(SahlUI.TEXT_DIM);
                    p.setTextAlign(Paint.Align.LEFT);
                    canvas.drawText(text(bars.get(i).get("قيمة")),
                            pad + labelW + bw + dp(c, 6),
                            y + rowH / 2 + dp(c, 4), p);
                }
            } else if ("مجوف".equals(kind)) {
                List<Map<String, Object>> slices =
                        (List<Map<String, Object>>) m.get("value");
                double total = 0;
                for (Map<String, Object> s : slices)
                    total += num(s.get("قيمة"));
                float size = Math.min(height, w * 0.52f);
                RectF oval = new RectF(pad, top + (height - size) / 2,
                        pad + size, top + (height + size) / 2);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(dp(c, 30));
                p.setStrokeCap(Paint.Cap.BUTT);
                float start = -90;
                for (int i = 0; i < slices.size(); i++) {
                    float sweep = (float) (num(slices.get(i).get("قيمة"))
                            / total * 360);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawArc(oval, start + 1.5f,
                            Math.max(1, sweep - 3), false, p);
                    start += sweep;
                }
                p.setStyle(Paint.Style.FILL);
                p.setColor(SahlUI.TEXT);
                p.setTextSize(dp(c, 20));
                p.setTextAlign(Paint.Align.CENTER);
                canvas.drawText(text(norm(total)),
                        pad + size / 2, top + height / 2 + dp(c, 7), p);
                float lx = pad + size + dp(c, 22);
                float rowH = height / slices.size();
                for (int i = 0; i < slices.size(); i++) {
                    float y = top + i * rowH + rowH / 2;
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawCircle(lx, y, dp(c, 6), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 13));
                    p.setTextAlign(Paint.Align.LEFT);
                    Object pct = partPercent(
                            slices.get(i).get("قيمة"), total);
                    canvas.drawText(text(slices.get(i).get("عنوان"))
                                    + "  " + text(pct) + "%",
                            lx + dp(c, 14), y + dp(c, 5), p);
                }
            } else if ("شرارة".equals(kind)) {
                List<Object> vals = (List<Object>) m.get("value");
                double max = Double.NEGATIVE_INFINITY;
                double min = Double.POSITIVE_INFINITY;
                for (Object v : vals) {
                    max = Math.max(max, num(v));
                    min = Math.min(min, num(v));
                }
                if (max == min) max = min + 1;
                Path line = new Path();
                Path fill = new Path();
                for (int i = 0; i < vals.size(); i++) {
                    float x = pad + i * (w / (vals.size() - 1));
                    float y = (float) (bottom
                            - (num(vals.get(i)) - min)
                            / (max - min) * (height - dp(c, 16))
                            - dp(c, 4));
                    if (i == 0) { line.moveTo(x, y); fill.moveTo(x, bottom); fill.lineTo(x, y); }
                    else { line.lineTo(x, y); fill.lineTo(x, y); }
                    if (i == vals.size() - 1) fill.lineTo(x, bottom);
                }
                fill.close();
                p.setStyle(Paint.Style.FILL);
                p.setColor(0x33256B57);
                canvas.drawPath(fill, p);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(dp(c, 3));
                p.setStrokeCap(Paint.Cap.ROUND);
                p.setStrokeJoin(Paint.Join.ROUND);
                p.setColor(PALETTE[0]);
                canvas.drawPath(line, p);
                p.setStyle(Paint.Style.FILL);
                float lx = pad + w;
                float ly = (float) (bottom
                        - (num(vals.get(vals.size() - 1)) - min)
                        / (max - min) * (height - dp(c, 16)) - dp(c, 4));
                canvas.drawCircle(lx, ly, dp(c, 5), p);
                p.setColor(Color.WHITE);
                canvas.drawCircle(lx, ly, dp(c, 2), p);
            } else { // مقارنة قبل/بعد
                List<Map<String, Object>> rows =
                        (List<Map<String, Object>>) m.get("value");
                double max = 0;
                for (Map<String, Object> r : rows) {
                    max = Math.max(max, num(r.get("قبل")));
                    max = Math.max(max, num(r.get("بعد")));
                }
                if (max == 0) max = 1;
                float rowH = height / rows.size();
                float labelW = dp(c, 76);
                for (int i = 0; i < rows.size(); i++) {
                    float y = top + i * rowH;
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 12));
                    p.setTextAlign(Paint.Align.RIGHT);
                    canvas.drawText(text(rows.get(i).get("عنوان")),
                            pad + labelW - dp(c, 6),
                            y + rowH / 2 + dp(c, 4), p);
                    float avail = w - labelW - dp(c, 40);
                    float bw1 = (float) (avail
                            * num(rows.get(i).get("قبل")) / max);
                    float bw2 = (float) (avail
                            * num(rows.get(i).get("بعد")) / max);
                    p.setColor(0xFFB9C8C0);
                    canvas.drawRoundRect(new RectF(pad + labelW,
                            y + dp(c, 3), pad + labelW
                            + Math.max(dp(c, 4), bw1),
                            y + rowH / 2 - dp(c, 2)),
                            dp(c, 6), dp(c, 6), p);
                    p.setColor(PALETTE[0]);
                    canvas.drawRoundRect(new RectF(pad + labelW,
                            y + rowH / 2 + dp(c, 2), pad + labelW
                            + Math.max(dp(c, 4), bw2),
                            y + rowH - dp(c, 3)),
                            dp(c, 6), dp(c, 6), p);
                    p.setColor(SahlUI.TEXT_DIM);
                    p.setTextAlign(Paint.Align.LEFT);
                    canvas.drawText(text(rows.get(i).get("بعد")),
                            pad + labelW + bw2 + dp(c, 6),
                            y + rowH - dp(c, 6), p);
                }
            }
        }
    }
    private interface Validator {
        Object validate(Object v);
    }
    private static Object chart(ViewGroup parent, Object[] args,
                                String kind, String drawKind,
                                String labelText, Validator validator) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, kind);
        Object value = validator.validate(a[0]);
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui42", kind);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        LinearLayout head = row(c);
        head.addView(icon(c, "apps", 20, SahlUI.ACCENT));
        TextView t = label(c, labelText, 15f, SahlUI.TEXT, true);
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 8));
        head.addView(t, lp);
        if ("شرارة".equals(drawKind)) {
            TextView trend = label(c, "", 13f, SahlUI.ACCENT, true);
            head.addView(trend);
            m.put("__trend", trend);
        }
        if ("مقارنة".equals(drawKind)) {
            TextView legend = label(c, "قبل / بعد", 12.5f,
                    SahlUI.TEXT_DIM, false);
            head.addView(legend);
        }
        box.addView(head, SahlUI.lp(box, 2));
        Chart42View view = new Chart42View(c, m, drawKind);
        view.setContentDescription(labelText);
        box.addView(view, SahlUI.lp(box, 8));
        m.put("__redraw", (Runnable) () -> {
            view.invalidate();
            Object trend = m.get("__trend");
            if (trend instanceof TextView)
                ((TextView) trend).setText(
                        text(valuesTrend(m.get("value"))));
        });
        redraw(m);
        return box;
    }
    public static Object horizontalBarChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_أعمدة_أفقية", "أفقية",
                "رسم أعمدة أفقية", SahlWave42::validateBars);
    }
    public static Object donutChart(ViewGroup parent, Object... args) {
        return chart(parent, args, "رسم_دائري_مجوف", "مجوف",
                "رسم دائري مجوف", SahlWave42::validateDonut);
    }
    public static Object sparklineChart(ViewGroup parent,
                                        Object... args) {
        return chart(parent, args, "رسم_شرارة", "شرارة",
                "رسم شرارة", SahlWave42::validateSpark);
    }
    public static Object beforeAfterChart(ViewGroup parent,
                                          Object... args) {
        return chart(parent, args, "رسم_مقارنة", "مقارنة",
                "رسم مقارنة قبل وبعد", SahlWave42::validateCompare);
    }
    @SuppressWarnings("unchecked")
    private static List<Object> copyValue(Object value) {
        List<Object> out = new ArrayList<>();
        for (Object x : (List<Object>) value)
            out.add(x instanceof Map
                    ? new LinkedHashMap<>((Map<String, Object>) x) : x);
        return out;
    }
    private static Object chartValue(Object view, String kind,
                                     String name) {
        return copyValue(handle(view, kind, name).get("value"));
    }
    private static Object chartUpdate(Object view, Object value,
                                      String kind, String name,
                                      Validator validator) {
        Map<String, Object> m = handle(view, kind, name);
        m.put("value", validator.validate(value));
        redraw(m);
        List<Object> out = copyValue(m.get("value"));
        fire(m, out);
        return out;
    }
    public static Object horizontalBarsValue(Object view) {
        return chartValue(view, "رسم_أعمدة_أفقية", "قيمة_أفقية");
    }
    public static Object updateHorizontalBars(Object view, Object v) {
        return chartUpdate(view, v, "رسم_أعمدة_أفقية", "حدث_أفقية",
                SahlWave42::validateBars);
    }
    public static Object donutValue(Object view) {
        return chartValue(view, "رسم_دائري_مجوف", "قيمة_مجوف");
    }
    public static Object updateDonut(Object view, Object v) {
        return chartUpdate(view, v, "رسم_دائري_مجوف", "حدث_مجوف",
                SahlWave42::validateDonut);
    }
    @SuppressWarnings("unchecked")
    public static Object donutPercent(Object view, Object slice) {
        Map<String, Object> m = handle(view, "رسم_دائري_مجوف",
                "نسبة_شريحة");
        List<Map<String, Object>> slices =
                (List<Map<String, Object>>) m.get("value");
        int idx = indexOf(titlesOf(slices, "عنوان"), slice, "شريحة");
        double total = 0;
        for (Map<String, Object> s : slices)
            total += num(s.get("قيمة"));
        return partPercent(slices.get(idx).get("قيمة"), total);
    }
    @SuppressWarnings("unchecked")
    public static Object donutTotal(Object view) {
        Map<String, Object> m = handle(view, "رسم_دائري_مجوف",
                "مجموع_مجوف");
        double total = 0;
        for (Map<String, Object> s
                : (List<Map<String, Object>>) m.get("value"))
            total += num(s.get("قيمة"));
        return norm(total);
    }
    public static Object sparklineValue(Object view) {
        return chartValue(view, "رسم_شرارة", "قيمة_شرارة");
    }
    public static Object updateSparkline(Object view, Object v) {
        return chartUpdate(view, v, "رسم_شرارة", "حدث_شرارة",
                SahlWave42::validateSpark);
    }
    public static Object sparklineTrend(Object view) {
        return valuesTrend(handle(view, "رسم_شرارة",
                "اتجاه_شرارة").get("value"));
    }
    public static Object compareValue(Object view) {
        return chartValue(view, "رسم_مقارنة", "قيمة_مقارنة");
    }
    public static Object updateCompare(Object view, Object v) {
        return chartUpdate(view, v, "رسم_مقارنة", "حدث_مقارنة",
                SahlWave42::validateCompare);
    }
    @SuppressWarnings("unchecked")
    public static Object compareDelta(Object view, Object item) {
        Map<String, Object> m = handle(view, "رسم_مقارنة",
                "فرق_مقارنة");
        List<Map<String, Object>> rows =
                (List<Map<String, Object>>) m.get("value");
        int idx = indexOf(titlesOf(rows, "عنوان"), item,
                "عنصر مقارنة");
        return norm(num(rows.get(idx).get("بعد"))
                - num(rows.get(idx).get("قبل")));
    }

    // ---------------- حقول واختيار ----------------
    private static TextView fieldLabel(LinearLayout box, String title,
                                       String iconName) {
        Context c = box.getContext();
        LinearLayout r = row(c);
        r.addView(icon(c, iconName, 20, SahlUI.ACCENT));
        TextView t = label(c, title, 14.5f, SahlUI.TEXT, true);
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 8));
        r.addView(t, lp);
        box.addView(r, SahlUI.lp(box, 2));
        return t;
    }
    private static EditText input(Context c, String hint, int type) {
        EditText e = new EditText(c);
        e.setHint(hint);
        e.setTextSize(15f * SahlUI.FONT_SCALE);
        e.setTextColor(SahlUI.TEXT);
        e.setHintTextColor(SahlUI.TEXT_DIM);
        e.setTypeface(SahlUI.font(false));
        e.setInputType(type);
        e.setMinHeight(dp(c, 52));
        e.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        e.setBackground(bg(c, SahlUI.SURFACE_HIGH, 14));
        return e;
    }
    private interface Normalizer {
        String normalize(Object v);
    }
    private interface Checker {
        boolean valid(Object v);
    }
    private static Object textField(ViewGroup parent, Object[] args,
                                    String kind, String iconName,
                                    String hint, int inputType,
                                    Normalizer normalizer,
                                    Checker checker,
                                    String okText, String badText) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, kind);
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui42", kind);
        m.put("title", text(a[0]));
        m.put("value", a.length > 1 ? normalizer.normalize(a[1]) : "");
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, text(a[0]), iconName);
        EditText field = input(c, hint, inputType);
        field.setText(text(m.get("value")));
        box.addView(field, SahlUI.lp(box, 10));
        TextView status = label(c, "", 12.5f, SahlUI.TEXT_DIM, false);
        box.addView(status, SahlUI.lp(box, 6));
        boolean[] syncing = {false};
        m.put("__redraw", (Runnable) () -> {
            String v = text(m.get("value"));
            status.setText(v.isEmpty() ? badText
                    : checker.valid(v) ? okText : badText);
            status.setTextColor(!v.isEmpty() && checker.valid(v)
                    ? SahlUI.ACCENT : SahlUI.TEXT_DIM);
            if (!syncing[0] && !field.getText().toString().equals(v)) {
                syncing[0] = true;
                field.setText(v);
                field.setSelection(field.getText().length());
                syncing[0] = false;
            }
        });
        field.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int st,
                                          int n, int after) {}
            public void onTextChanged(CharSequence s, int st,
                                      int before, int n) {}
            public void afterTextChanged(Editable s) {
                if (!syncing[0]) setValue(m, "value",
                        normalizer.normalize(s.toString()));
            }
        });
        redraw(m);
        return box;
    }
    public static Object emailInput(ViewGroup parent, Object... args) {
        return textField(parent, args, "حقل_بريد", "chat",
                "name@example.com",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS,
                v -> text(normalizeEmail(v)),
                v -> (Boolean) isValidEmail(v),
                "بريد صحيح", "اكتب بريداً صحيحاً زي name@example.com");
    }
    public static Object emailValue(Object view) {
        return handle(view, "حقل_بريد", "قيمة_بريد").get("value");
    }
    public static Object setEmail(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_بريد", "عين_بريد");
        String v = text(normalizeEmail(value));
        setValue(m, "value", v);
        return v;
    }
    public static Object emailFieldValid(Object view) {
        return isValidEmail(handle(view, "حقل_بريد",
                "هل_بريد_حقل_صحيح").get("value"));
    }
    public static Object urlInput(ViewGroup parent, Object... args) {
        return textField(parent, args, "حقل_رابط", "language",
                "example.com",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_VARIATION_URI,
                v -> {
                    String n = text(normalizeUrl(v));
                    return n.isEmpty() ? text(v).trim() : n;
                },
                v -> (Boolean) isValidUrl(v),
                "رابط https صحيح", "اكتب رابطاً صحيحاً، https بس");
    }
    public static Object urlValue(Object view) {
        return handle(view, "حقل_رابط", "قيمة_رابط").get("value");
    }
    public static Object setUrl(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رابط", "عين_رابط");
        String v = text(normalizeUrl(value));
        if (!text(value).trim().isEmpty() && v.isEmpty())
            throw new RuntimeException(
                    "عين_رابط رابط مش https صالح «" + text(value) + "»");
        setValue(m, "value", v);
        return v;
    }
    public static Object urlFieldValid(Object view) {
        return isValidUrl(handle(view, "حقل_رابط",
                "هل_رابط_حقل_صحيح").get("value"));
    }

    @SuppressWarnings("unchecked")
    public static Object multiSelect(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "اختيار_متعدد");
        List<String> options = validateOptions(a[1]);
        List<String> selected = new ArrayList<>();
        if (a.length > 2 && a[2] != null) {
            List<Object> raw = listOf(a[2]);
            if (raw == null) throw new RuntimeException(
                    "اختيار_متعدد المختار الابتدائي قائمة");
            for (Object x : raw) {
                String title = text(x);
                if (!options.contains(title))
                    throw new RuntimeException(
                            "خيار مختار مش موجود «" + title + "»");
                if (!selected.contains(title)) selected.add(title);
            }
        }
        long maximum = a.length > 3 ? (long) num(a[3]) : options.size();
        if (maximum < 1 || maximum > options.size())
            throw new RuntimeException(
                    "اختيار_متعدد الحد الأقصى من 1 لعدد الخيارات");
        if (selected.size() > maximum) throw new RuntimeException(
                "اختيار_متعدد المختار أكتر من الحد الأقصى");
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui42", "اختيار_متعدد");
        m.put("title", text(a[0]));
        m.put("options", options);
        m.put("value", selected);
        m.put("maximum", maximum);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, text(a[0]), "check_circle");
        LinearLayout chips = new LinearLayout(c);
        chips.setOrientation(LinearLayout.VERTICAL);
        box.addView(chips, SahlUI.lp(box, 10));
        m.put("__redraw", (Runnable) () -> {
            chips.removeAllViews();
            List<String> cur = (List<String>) m.get("value");
            LinearLayout r = null;
            for (int i = 0; i < options.size(); i++) {
                if (i % 3 == 0) {
                    r = row(c);
                    chips.addView(r, SahlUI.lp(chips, i == 0 ? 0 : 8));
                }
                String title = options.get(i);
                TextView chip = pill(c, title, cur.contains(title));
                chip.setOnClickListener(v -> {
                    try { toggleMultiSelect(box, title); }
                    catch (RuntimeException e) {
                        SahlRT.print("خطأ: " + e.getMessage());
                    }
                });
                LinearLayout.LayoutParams lp = weight();
                if (i % 3 > 0) lp.setMarginStart(dp(c, 8));
                r.addView(chip, lp);
            }
        });
        redraw(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Object> multiSet(Map<String, Object> m,
                                         List<String> selected) {
        List<String> options = (List<String>) m.get("options");
        List<String> ordered = new ArrayList<>();
        for (String o : options)
            if (selected.contains(o)) ordered.add(o);
        if (!ordered.equals(m.get("value"))) {
            m.put("value", ordered);
            redraw(m);
            fire(m, new ArrayList<>(ordered));
        }
        return new ArrayList<>((List<String>) m.get("value"));
    }
    public static Object multiSelectValue(Object view) {
        Map<String, Object> m = handle(view, "اختيار_متعدد",
                "قيمة_اختيار_متعدد");
        return new ArrayList<>((List<String>) m.get("value"));
    }
    @SuppressWarnings("unchecked")
    public static Object toggleMultiSelect(Object view, Object value) {
        Map<String, Object> m = handle(view, "اختيار_متعدد",
                "بدل_اختيار");
        List<String> options = (List<String>) m.get("options");
        String title = options.get(indexOf(options, value, "خيار"));
        List<String> cur = new ArrayList<>(
                (List<String>) m.get("value"));
        if (cur.contains(title)) {
            cur.remove(title);
            return multiSet(m, cur);
        }
        if (cur.size() >= (long) num(m.get("maximum")))
            throw new RuntimeException("اختيار_متعدد وصل لآخره "
                    + text(m.get("maximum")) + " خياراً");
        cur.add(title);
        return multiSet(m, cur);
    }
    @SuppressWarnings("unchecked")
    public static Object setMultiSelect(Object view, Object value) {
        Map<String, Object> m = handle(view, "اختيار_متعدد",
                "عين_اختيار_متعدد");
        List<Object> raw = listOf(value);
        if (raw == null) throw new RuntimeException(
                "عين_اختيار_متعدد بياخد قائمة");
        List<String> options = (List<String>) m.get("options");
        List<String> selected = new ArrayList<>();
        for (Object x : raw) {
            String title = text(x);
            if (!options.contains(title))
                throw new RuntimeException(
                        "خيار مش موجود «" + title + "»");
            if (!selected.contains(title)) selected.add(title);
        }
        if (selected.size() > (long) num(m.get("maximum")))
            throw new RuntimeException(
                    "عين_اختيار_متعدد أكتر من الحد الأقصى");
        return multiSet(m, selected);
    }
    public static Object clearMultiSelect(Object view) {
        return multiSet(handle(view, "اختيار_متعدد",
                "امسح_اختيار_متعدد"), new ArrayList<>());
    }
    public static Object levelPicker(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "منتقي_مستوى");
        List<String> levels = validateLevels(
                a.length > 1 ? a[1] : null);
        long current = a.length > 2
                ? (long) num(clamp(a[2], 0, levels.size() - 1)) : 0;
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui42", "منتقي_مستوى");
        m.put("title", text(a[0]));
        m.put("levels", levels);
        m.put("index", current);
        m.put("value", levels.get((int) current));
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, text(a[0]), "tune");
        LinearLayout seg = row(c);
        box.addView(seg, SahlUI.lp(box, 10));
        m.put("__redraw", (Runnable) () -> {
            seg.removeAllViews();
            long idx = (long) num(m.get("index"));
            for (int i = 0; i < levels.size(); i++) {
                TextView b = pill(c, levels.get(i), i == idx);
                final int at = i;
                b.setOnClickListener(v -> setLevel(box, (long) at));
                LinearLayout.LayoutParams lp = weight();
                if (i > 0) lp.setMarginStart(dp(c, 8));
                seg.addView(b, lp);
            }
        });
        redraw(m);
        return box;
    }
    public static Object levelValue(Object view) {
        return handle(view, "منتقي_مستوى", "قيمة_مستوى").get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object setLevel(Object view, Object value) {
        Map<String, Object> m = handle(view, "منتقي_مستوى",
                "عين_مستوى");
        List<String> levels = (List<String>) m.get("levels");
        int idx = indexOf(levels, value, "مستوى");
        m.put("index", (long) idx);
        setValue(m, "value", levels.get(idx));
        redraw(m);
        return levels.get(idx);
    }
    public static Object levelIndex(Object view) {
        return handle(view, "منتقي_مستوى", "رقم_مستوى").get("index");
    }
    public static Object noteInput(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "حقل_ملاحظة");
        long maximum = a.length > 2 ? (long) num(a[2]) : 280;
        if (maximum < 10 || maximum > 2000)
            throw new RuntimeException(
                    "حقل_ملاحظة الحد الأقصى من 10 لـ2000");
        String initial = a.length > 1 ? text(a[1]) : "";
        if (initial.length() > maximum)
            initial = initial.substring(0, (int) maximum);
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui42", "حقل_ملاحظة");
        m.put("title", text(a[0]));
        m.put("value", initial);
        m.put("maximum", maximum);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, text(a[0]), "edit");
        EditText field = input(c, "اكتب ملاحظتك",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        field.setMinHeight(dp(c, 96));
        field.setGravity(Gravity.TOP);
        field.setText(initial);
        box.addView(field, SahlUI.lp(box, 10));
        TextView counter = label(c, "", 12.5f, SahlUI.TEXT_DIM, false);
        box.addView(counter, SahlUI.lp(box, 6));
        boolean[] syncing = {false};
        m.put("__redraw", (Runnable) () -> {
            String v = text(m.get("value"));
            counter.setText("باقي " + (maximum - v.length())
                    + " حرفاً من " + maximum);
            if (!syncing[0] && !field.getText().toString().equals(v)) {
                syncing[0] = true;
                field.setText(v);
                field.setSelection(field.getText().length());
                syncing[0] = false;
            }
        });
        field.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int st,
                                          int n, int after) {}
            public void onTextChanged(CharSequence s, int st,
                                      int before, int n) {}
            public void afterTextChanged(Editable s) {
                if (syncing[0]) return;
                String v = s.toString();
                if (v.length() > maximum)
                    v = v.substring(0, (int) maximum);
                setValue(m, "value", v);
            }
        });
        redraw(m);
        return box;
    }
    public static Object noteValue(Object view) {
        return handle(view, "حقل_ملاحظة", "قيمة_ملاحظة").get("value");
    }
    public static Object setNote(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_ملاحظة",
                "عين_ملاحظة");
        String v = text(value);
        long maximum = (long) num(m.get("maximum"));
        if (v.length() > maximum) v = v.substring(0, (int) maximum);
        setValue(m, "value", v);
        return v;
    }
    public static Object noteRemaining(Object view) {
        Map<String, Object> m = handle(view, "حقل_ملاحظة",
                "باقي_ملاحظة");
        return (long) num(m.get("maximum"))
                - text(m.get("value")).length();
    }

    // ---------------- زجاج وويب ----------------
    @SuppressWarnings("unchecked")
    public static Object glassWebCard(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "بطاقة_ويب_زجاجية");
        String url = text(normalizeUrl(a[0]));
        if (url.isEmpty()) throw new RuntimeException(
                "بطاقة_ويب_زجاجية رابط https بس: «" + text(a[0]) + "»");
        long height = a.length > 1
                ? (long) num(clamp(a[1], 160, 900)) : 320;
        LinearLayout box = glassCard(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui42", "بطاقة_ويب_زجاجية");
        m.put("value", url);
        m.put("height", height);
        List<String> history = new ArrayList<>();
        history.add(url);
        m.put("history", history);
        m.put("reloads", 0L);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        LinearLayout head = row(c);
        head.addView(icon(c, "language", 20, SahlUI.ACCENT));
        TextView urlLabel = label(c, url, 12.5f, SahlUI.TEXT_DIM,
                false);
        urlLabel.setSingleLine(true);
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 8));
        head.addView(urlLabel, lp);
        TextView back = pill(c, "رجوع", false);
        back.setOnClickListener(v -> backGlassWeb(box));
        head.addView(back);
        TextView reload = pill(c, "تحديث", true);
        reload.setOnClickListener(v -> reloadGlassWeb(box));
        LinearLayout.LayoutParams rlp =
                new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.WRAP_CONTENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
        rlp.setMarginStart(dp(c, 8));
        head.addView(reload, rlp);
        box.addView(head, SahlUI.lp(box, 2));
        WebView web = new WebView(c);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(false);
        settings.setDomStorageEnabled(false);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setLoadsImagesAutomatically(true);
        settings.setSupportZoom(true);
        settings.setBuiltInZoomControls(true);
        settings.setDisplayZoomControls(false);
        web.setBackgroundColor(Color.WHITE);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(
                    WebView view, WebResourceRequest request) {
                String next = text(normalizeUrl(
                        request.getUrl().toString()));
                if (next.isEmpty()) return true;
                view.loadUrl(next);
                return true;
            }
            @Override public void onPageFinished(WebView view,
                                                 String finished) {
                String clean = text(normalizeUrl(finished));
                if (!clean.isEmpty()
                        && !clean.equals(text(m.get("value")))) {
                    ((List<String>) m.get("history")).add(clean);
                    m.put("value", clean);
                    urlLabel.setText(clean);
                    fire(m, clean);
                }
            }
            @Override public void onReceivedError(
                    WebView view, WebResourceRequest request,
                    WebResourceError error) {
                if (request.isForMainFrame())
                    urlLabel.setText("تعذر تحميل الصفحة: "
                            + text(m.get("value")));
            }
        });
        LinearLayout.LayoutParams webLp = SahlUI.lp(box, 10);
        webLp.height = dp(c, (float) height);
        box.addView(web, webLp);
        m.put("__web", web);
        m.put("__redraw", (Runnable) () -> {
            urlLabel.setText(text(m.get("value")));
            String current = web.getUrl() == null ? ""
                    : text(normalizeUrl(web.getUrl()));
            if (!current.equals(text(m.get("value"))))
                web.loadUrl(text(m.get("value")));
        });
        web.loadUrl(url);
        return box;
    }
    public static Object glassWebValue(Object view) {
        return handle(view, "بطاقة_ويب_زجاجية",
                "قيمة_ويب_زجاجي").get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object openGlassWeb(Object view, Object value) {
        Map<String, Object> m = handle(view, "بطاقة_ويب_زجاجية",
                "افتح_ويب_زجاجي");
        String url = text(normalizeUrl(value));
        if (url.isEmpty()) throw new RuntimeException(
                "افتح_ويب_زجاجي رابط https بس «" + text(value) + "»");
        if (!url.equals(text(m.get("value"))))
            ((List<String>) m.get("history")).add(url);
        setValue(m, "value", url);
        return url;
    }
    @SuppressWarnings("unchecked")
    public static Object backGlassWeb(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_ويب_زجاجية",
                "ارجع_ويب_زجاجي");
        List<String> history = (List<String>) m.get("history");
        Object web = m.get("__web");
        if (web instanceof WebView && ((WebView) web).canGoBack()) {
            ((WebView) web).goBack();
            if (history.size() > 1) history.remove(history.size() - 1);
            String target = history.get(history.size() - 1);
            m.put("value", target);
            fire(m, target);
            return target;
        }
        if (history.size() > 1) {
            history.remove(history.size() - 1);
            setValue(m, "value", history.get(history.size() - 1));
        }
        return m.get("value");
    }
    public static Object reloadGlassWeb(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_ويب_زجاجية",
                "حدث_ويب_زجاجي");
        m.put("reloads", (long) num(m.get("reloads")) + 1);
        Object web = m.get("__web");
        if (web instanceof WebView) ((WebView) web).reload();
        return m.get("value");
    }
    public static Object glassTopBar(ViewGroup parent,
                                     Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "شريط_علوي_زجاجي");
        List<Map<String, Object>> actions = a.length > 1
                && a[1] != null
                ? validateActions(a[1], 0, 4, "شريط_علوي_زجاجي")
                : new ArrayList<>();
        LinearLayout box = glassCard(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui42", "شريط_علوي_زجاجي");
        m.put("value", text(a[0]));
        m.put("actions", actions);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        LinearLayout r = row(c);
        r.addView(icon(c, "apps", 24, Color.WHITE));
        TextView title = label(c, text(a[0]), 18f, Color.WHITE, true);
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 10));
        r.addView(title, lp);
        for (Map<String, Object> action : actions) {
            View btn = icon(c, text(action.get("أيقونة")), 26,
                    Color.WHITE);
            btn.setContentDescription(text(action.get("عنوان")));
            btn.setClickable(true);
            btn.setFocusable(true);
            btn.setMinimumHeight(dp(c, 48));
            btn.setMinimumWidth(dp(c, 48));
            String name = text(action.get("عنوان"));
            btn.setOnClickListener(v -> fire(m, name));
            LinearLayout.LayoutParams blp =
                    new LinearLayout.LayoutParams(dp(c, 48), dp(c, 48));
            blp.setMarginStart(dp(c, 4));
            btn.setLayoutParams(blp);
            r.addView(btn);
        }
        box.addView(r, SahlUI.lp(box, 0));
        m.put("__redraw", (Runnable) () ->
                title.setText(text(m.get("value"))));
        return box;
    }
    public static Object glassTopBarValue(Object view) {
        return handle(view, "شريط_علوي_زجاجي",
                "قيمة_شريط_علوي").get("value");
    }
    public static Object setGlassTopTitle(Object view, Object value) {
        Map<String, Object> m = handle(view, "شريط_علوي_زجاجي",
                "عين_عنوان_شريط_علوي");
        setValue(m, "value", text(value));
        return text(value);
    }

    private static List<Map<String, Object>> validateProfileStats(
            Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 1, 4, "إحصائيات ملف")) {
            Map<String, Object> m = mapOf(item);
            if (m == null) throw new RuntimeException(
                    "إحصائية ملف لازم قاموس {عنوان، قيمة}");
            String title = text(getAny(m, "عنوان", "title"));
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "إحصائية ملف من غير عنوان أو مكررة");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            Object value = getAny(m, "قيمة", "value");
            o.put("قيمة", value == null ? "" : value);
            String iconName = text(getAny(m, "أيقونة", "icon"));
            o.put("أيقونة", iconName.isEmpty() ? "apps" : iconName);
            out.add(o);
        }
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object glassProfileCard(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "بطاقة_ملف_زجاجية");
        List<Map<String, Object>> stats = a.length > 3
                && a[3] != null && !listOf(a[3]).isEmpty()
                ? validateProfileStats(a[3]) : new ArrayList<>();
        LinearLayout box = glassCard(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui42", "بطاقة_ملف_زجاجية");
        m.put("name", text(a[0]));
        m.put("role", text(a[1]));
        m.put("image", a.length > 2 ? text(a[2]) : "");
        m.put("stats", stats);
        m.put("following", false);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        LinearLayout head = row(c);
        ImageView avatar = new ImageView(c);
        avatar.setScaleType(ImageView.ScaleType.CENTER_CROP);
        avatar.setBackground(SahlUI.rounded(0x33FFFFFF, 999, c));
        avatar.setClipToOutline(true);
        Bitmap bmp = assetBitmap(text(m.get("image")));
        if (bmp != null) avatar.setImageBitmap(bmp);
        avatar.setContentDescription(text(a[0]));
        head.addView(avatar, new LinearLayout.LayoutParams(
                dp(c, 64), dp(c, 64)));
        LinearLayout texts = new LinearLayout(c);
        texts.setOrientation(LinearLayout.VERTICAL);
        TextView name = label(c, text(a[0]), 19f, Color.WHITE, true);
        TextView role = label(c, text(a[1]), 13.5f, 0xE6FFFFFF,
                false);
        texts.addView(name);
        texts.addView(role, SahlUI.lp(texts, 2));
        LinearLayout.LayoutParams tlp = weight();
        tlp.setMarginStart(dp(c, 14));
        head.addView(texts, tlp);
        box.addView(head, SahlUI.lp(box, 0));
        if (!stats.isEmpty()) {
            LinearLayout strip = row(c);
            for (Map<String, Object> stat : stats) {
                LinearLayout cell = new LinearLayout(c);
                cell.setOrientation(LinearLayout.VERTICAL);
                cell.setGravity(Gravity.CENTER);
                cell.addView(icon(c, text(stat.get("أيقونة")), 20,
                        Color.WHITE));
                TextView val = label(c, text(stat.get("قيمة")), 16f,
                        Color.WHITE, true);
                val.setGravity(Gravity.CENTER);
                cell.addView(val, SahlUI.lp(cell, 4));
                TextView cap = label(c, text(stat.get("عنوان")),
                        11.5f, 0xE6FFFFFF, false);
                cap.setGravity(Gravity.CENTER);
                cell.addView(cap, SahlUI.lp(cell, 0));
                strip.addView(cell, weight());
            }
            box.addView(strip, SahlUI.lp(box, 14));
        }
        TextView follow = pill(c, "تابع", false);
        follow.setOnClickListener(v -> toggleGlassFollow(box));
        box.addView(follow, SahlUI.lp(box, 14));
        m.put("__redraw", (Runnable) () -> {
            name.setText(text(m.get("name")));
            role.setText(text(m.get("role")));
            follow.setText(Boolean.TRUE.equals(m.get("following"))
                    ? "بتتابعه" : "تابع");
        });
        redraw(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> profileValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("وصف", m.get("role"));
        out.put("صورة", m.get("image"));
        out.put("متابعة", m.get("following"));
        List<Object> stats = new ArrayList<>();
        for (Map<String, Object> s
                : (List<Map<String, Object>>) m.get("stats"))
            stats.add(new LinkedHashMap<>(s));
        out.put("إحصائيات", stats);
        return out;
    }
    public static Object glassProfileValue(Object view) {
        return profileValue(handle(view, "بطاقة_ملف_زجاجية",
                "قيمة_ملف_زجاجي"));
    }
    public static Object toggleGlassFollow(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_ملف_زجاجية",
                "بدل_متابعة_زجاجية");
        boolean next = !Boolean.TRUE.equals(m.get("following"));
        m.put("following", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object updateGlassProfile(Object view, Object name,
                                            Object role) {
        Map<String, Object> m = handle(view, "بطاقة_ملف_زجاجية",
                "حدث_ملف_زجاجي");
        m.put("name", text(name));
        m.put("role", text(role));
        redraw(m);
        Map<String, Object> out = profileValue(m);
        fire(m, out);
        return out;
    }
    public static Object glassActionGrid(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_أزرار_زجاجية");
        List<Map<String, Object>> actions = validateActions(
                a[0], 2, 12, "لوحة_أزرار_زجاجية");
        LinearLayout box = glassCard(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui42", "لوحة_أزرار_زجاجية");
        m.put("actions", actions);
        m.put("value", "");
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        int cols = actions.size() <= 4 ? 2 : 3;
        for (int i = 0; i < actions.size(); i += cols) {
            LinearLayout r = row(c);
            for (int j = i; j < Math.min(actions.size(), i + cols);
                    j++) {
                Map<String, Object> action = actions.get(j);
                LinearLayout cell = new LinearLayout(c);
                cell.setOrientation(LinearLayout.VERTICAL);
                cell.setGravity(Gravity.CENTER);
                cell.setPadding(dp(c, 8), dp(c, 14), dp(c, 8),
                        dp(c, 14));
                cell.setBackground(bg(c, 0x99FFFFFF, 18));
                cell.setClickable(true);
                cell.setFocusable(true);
                cell.setContentDescription(text(action.get("عنوان")));
                View ic = icon(c, text(action.get("أيقونة")), 28,
                        SahlUI.ACCENT);
                LinearLayout.LayoutParams ilp =
                        new LinearLayout.LayoutParams(
                                dp(c, 28), dp(c, 28));
                ilp.gravity = Gravity.CENTER_HORIZONTAL;
                cell.addView(ic, ilp);
                TextView cap = label(c, text(action.get("عنوان")),
                        13f, SahlUI.TEXT, true);
                cap.setGravity(Gravity.CENTER);
                cell.addView(cap, SahlUI.lp(cell, 6));
                String title = text(action.get("عنوان"));
                cell.setOnClickListener(v -> pressGlassGrid(box, title));
                LinearLayout.LayoutParams lp = weight();
                if (j > i) lp.setMarginStart(dp(c, 10));
                r.addView(cell, lp);
            }
            box.addView(r, SahlUI.lp(box, i == 0 ? 0 : 10));
        }
        return box;
    }
    public static Object glassGridValue(Object view) {
        return handle(view, "لوحة_أزرار_زجاجية",
                "قيمة_أزرار_زجاجية").get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object pressGlassGrid(Object view, Object value) {
        Map<String, Object> m = handle(view, "لوحة_أزرار_زجاجية",
                "اضغط_زر_زجاجي");
        List<Map<String, Object>> actions =
                (List<Map<String, Object>>) m.get("actions");
        String title = actions.get(indexOf(
                titlesOf(actions, "عنوان"), value, "زر زجاجي"))
                .get("عنوان").toString();
        m.put("value", title);
        fire(m, title);
        return title;
    }
    @SuppressWarnings("unchecked")
    public static Object glassTaskList(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "قائمة_مهام_زجاجية");
        List<Map<String, Object>> tasks = validateTasks(a[0]);
        LinearLayout box = glassCard(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui42", "قائمة_مهام_زجاجية");
        m.put("tasks", tasks);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        TextView progress = label(c, "", 13.5f, SahlUI.ACCENT, true);
        box.addView(progress, SahlUI.lp(box, 0));
        LinearLayout list = new LinearLayout(c);
        list.setOrientation(LinearLayout.VERTICAL);
        box.addView(list, SahlUI.lp(box, 8));
        m.put("__redraw", (Runnable) () -> {
            List<Map<String, Object>> cur =
                    (List<Map<String, Object>>) m.get("tasks");
            long done = 0;
            for (Map<String, Object> t : cur)
                if (Boolean.TRUE.equals(t.get("تم"))) done++;
            progress.setText("خلصت " + done + " من " + cur.size()
                    + " مهمة (" + text(partPercent(done, cur.size()))
                    + "%)");
            list.removeAllViews();
            for (Map<String, Object> task : cur) {
                boolean isDone = Boolean.TRUE.equals(task.get("تم"));
                LinearLayout r = row(c);
                r.setPadding(dp(c, 12), dp(c, 8), dp(c, 12), dp(c, 8));
                r.setBackground(bg(c, 0x99FFFFFF, 16));
                r.setClickable(true);
                r.setFocusable(true);
                r.setContentDescription(text(task.get("عنوان")));
                r.addView(icon(c, isDone ? "check_circle" : "schedule",
                        24, isDone ? SahlUI.ACCENT : SahlUI.TEXT_DIM));
                LinearLayout texts = new LinearLayout(c);
                texts.setOrientation(LinearLayout.VERTICAL);
                TextView title = label(c, text(task.get("عنوان")),
                        15f, isDone ? SahlUI.TEXT_DIM : SahlUI.TEXT,
                        !isDone);
                if (isDone) title.setPaintFlags(
                        title.getPaintFlags()
                                | android.graphics.Paint
                                        .STRIKE_THRU_TEXT_FLAG);
                texts.addView(title);
                if (!text(task.get("نص")).isEmpty()) {
                    TextView note = label(c, text(task.get("نص")),
                            12.5f, SahlUI.TEXT_DIM, false);
                    texts.addView(note, SahlUI.lp(texts, 2));
                }
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginStart(dp(c, 10));
                r.addView(texts, lp);
                String name = text(task.get("عنوان"));
                r.setOnClickListener(v -> toggleGlassTask(box, name));
                list.addView(r, SahlUI.lp(list,
                        list.getChildCount() == 0 ? 0 : 8));
            }
        });
        redraw(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Object> tasksOut(Map<String, Object> m) {
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> t
                : (List<Map<String, Object>>) m.get("tasks"))
            out.add(new LinkedHashMap<>(t));
        return out;
    }
    public static Object glassTasksValue(Object view) {
        return tasksOut(handle(view, "قائمة_مهام_زجاجية",
                "قيمة_مهام_زجاجية"));
    }
    @SuppressWarnings("unchecked")
    public static Object toggleGlassTask(Object view, Object value) {
        Map<String, Object> m = handle(view, "قائمة_مهام_زجاجية",
                "بدل_مهمة_زجاجية");
        List<Map<String, Object>> tasks =
                (List<Map<String, Object>>) m.get("tasks");
        int idx = indexOf(titlesOf(tasks, "عنوان"), value, "مهمة");
        tasks.get(idx).put("تم",
                !Boolean.TRUE.equals(tasks.get(idx).get("تم")));
        redraw(m);
        List<Object> out = tasksOut(m);
        fire(m, out);
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object addGlassTask(Object view, Object value) {
        Map<String, Object> m = handle(view, "قائمة_مهام_زجاجية",
                "ضف_مهمة_زجاجية");
        String title = text(value).trim();
        if (title.isEmpty()) throw new RuntimeException(
                "ضف_مهمة_زجاجية عنوان فاضي");
        List<Map<String, Object>> tasks =
                (List<Map<String, Object>>) m.get("tasks");
        if (titlesOf(tasks, "عنوان").contains(title))
            throw new RuntimeException(
                    "مهمة موجودة أصلاً «" + title + "»");
        if (tasks.size() >= 30) throw new RuntimeException(
                "قائمة_مهام_زجاجية آخرها 30 مهمة");
        Map<String, Object> task = new LinkedHashMap<>();
        task.put("عنوان", title);
        task.put("تم", false);
        task.put("نص", "");
        tasks.add(task);
        redraw(m);
        List<Object> out = tasksOut(m);
        fire(m, out);
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object glassTasksProgress(Object view) {
        Map<String, Object> m = handle(view, "قائمة_مهام_زجاجية",
                "تقدم_مهام_زجاجية");
        List<Map<String, Object>> tasks =
                (List<Map<String, Object>>) m.get("tasks");
        long done = 0;
        for (Map<String, Object> t : tasks)
            if (Boolean.TRUE.equals(t.get("تم"))) done++;
        return partPercent(done, tasks.size());
    }
    @SuppressWarnings("unchecked")
    public static Object glassPhotoGrid(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "شبكة_صور_زجاجية");
        List<Map<String, Object>> photos = validatePhotos(a[0]);
        long current = a.length > 1
                ? (long) num(clamp(a[1], 0, photos.size() - 1)) : 0;
        LinearLayout box = glassCard(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui42", "شبكة_صور_زجاجية");
        m.put("photos", photos);
        m.put("value", current);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        TextView caption = label(c, "", 15f, SahlUI.TEXT, true);
        box.addView(caption, SahlUI.lp(box, 0));
        LinearLayout grid = new LinearLayout(c);
        grid.setOrientation(LinearLayout.VERTICAL);
        box.addView(grid, SahlUI.lp(box, 10));
        m.put("__redraw", (Runnable) () -> {
            long idx = (long) num(m.get("value"));
            caption.setText(text(photos.get((int) idx).get("عنوان")));
            grid.removeAllViews();
            for (int i = 0; i < photos.size(); i += 3) {
                LinearLayout r = row(c);
                for (int j = i; j < Math.min(photos.size(), i + 3);
                        j++) {
                    ImageView img = new ImageView(c);
                    img.setScaleType(ImageView.ScaleType.CENTER_CROP);
                    img.setBackground(bg(c,
                            j == idx ? SahlUI.ACCENT
                                    : SahlUI.SURFACE_HIGH, 16));
                    img.setPadding(dp(c, j == idx ? 3 : 0),
                            dp(c, j == idx ? 3 : 0),
                            dp(c, j == idx ? 3 : 0),
                            dp(c, j == idx ? 3 : 0));
                    img.setClipToOutline(true);
                    Bitmap bmp = assetBitmap(
                            text(photos.get(j).get("صورة")));
                    if (bmp != null) img.setImageBitmap(bmp);
                    img.setContentDescription(
                            text(photos.get(j).get("عنوان")));
                    img.setClickable(true);
                    img.setFocusable(true);
                    final int at = j;
                    img.setOnClickListener(
                            v -> setPhotoGrid(box, (long) at));
                    LinearLayout.LayoutParams lp = weight();
                    lp.height = dp(c, 96);
                    if (j > i) lp.setMarginStart(dp(c, 8));
                    r.addView(img, lp);
                }
                grid.addView(r, SahlUI.lp(grid, i == 0 ? 0 : 8));
            }
        });
        redraw(m);
        return box;
    }
    public static Object photoGridValue(Object view) {
        return handle(view, "شبكة_صور_زجاجية",
                "قيمة_شبكة_صور").get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object setPhotoGrid(Object view, Object value) {
        Map<String, Object> m = handle(view, "شبكة_صور_زجاجية",
                "عين_صورة_شبكة");
        List<Map<String, Object>> photos =
                (List<Map<String, Object>>) m.get("photos");
        long idx = indexOf(titlesOf(photos, "عنوان"), value,
                "صورة شبكة");
        setValue(m, "value", idx);
        return idx;
    }
    @SuppressWarnings("unchecked")
    public static Object photoGridItem(Object view) {
        Map<String, Object> m = handle(view, "شبكة_صور_زجاجية",
                "صورة_شبكة_حالية");
        return new LinkedHashMap<>(((List<Map<String, Object>>)
                m.get("photos")).get((int) num(m.get("value"))));
    }
    @SuppressWarnings("unchecked")
    public static Object storyRingRail(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "شريط_قصص_دائري");
        List<Map<String, Object>> rings = validateRings(a[0]);
        LinearLayout box = glassCard(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui42", "شريط_قصص_دائري");
        m.put("rings", rings);
        m.put("value", -1L);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout rail = row(c);
        scroll.addView(rail);
        box.addView(scroll, SahlUI.lp(box, 0));
        m.put("__redraw", (Runnable) () -> {
            rail.removeAllViews();
            for (Map<String, Object> ring : rings) {
                boolean seen = Boolean.TRUE.equals(ring.get("شوهدت"));
                LinearLayout cell = new LinearLayout(c);
                cell.setOrientation(LinearLayout.VERTICAL);
                cell.setGravity(Gravity.CENTER);
                cell.setClickable(true);
                cell.setFocusable(true);
                cell.setContentDescription(text(ring.get("عنوان")));
                ImageView img = new ImageView(c);
                img.setScaleType(ImageView.ScaleType.CENTER_CROP);
                GradientDrawable ringBg = SahlUI.rounded(
                        seen ? 0xFFB9C8C0 : SahlUI.ACCENT, 999, c);
                img.setBackground(ringBg);
                img.setPadding(dp(c, 3), dp(c, 3), dp(c, 3), dp(c, 3));
                img.setClipToOutline(true);
                Bitmap bmp = assetBitmap(text(ring.get("صورة")));
                if (bmp != null) img.setImageBitmap(bmp);
                LinearLayout.LayoutParams ilp =
                        new LinearLayout.LayoutParams(
                                dp(c, 68), dp(c, 68));
                ilp.gravity = Gravity.CENTER_HORIZONTAL;
                cell.addView(img, ilp);
                TextView cap = label(c, text(ring.get("عنوان")),
                        12f, seen ? SahlUI.TEXT_DIM : SahlUI.TEXT,
                        !seen);
                cap.setGravity(Gravity.CENTER);
                cap.setSingleLine(true);
                cell.addView(cap, SahlUI.lp(cell, 6));
                String title = text(ring.get("عنوان"));
                cell.setOnClickListener(
                        v -> openStoryRing(box, title));
                LinearLayout.LayoutParams lp =
                        new LinearLayout.LayoutParams(
                                dp(c, 84),
                                ViewGroup.LayoutParams.WRAP_CONTENT);
                if (rail.getChildCount() > 0)
                    lp.setMarginStart(dp(c, 6));
                rail.addView(cell, lp);
            }
        });
        redraw(m);
        return box;
    }
    public static Object storyRingsValue(Object view) {
        return handle(view, "شريط_قصص_دائري",
                "قيمة_قصص_دائرية").get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object openStoryRing(Object view, Object value) {
        Map<String, Object> m = handle(view, "شريط_قصص_دائري",
                "افتح_قصة_دائرية");
        List<Map<String, Object>> rings =
                (List<Map<String, Object>>) m.get("rings");
        long idx = indexOf(titlesOf(rings, "عنوان"), value,
                "قصة دائرية");
        rings.get((int) idx).put("شوهدت", true);
        m.put("value", idx);
        redraw(m);
        fire(m, idx);
        return idx;
    }
    @SuppressWarnings("unchecked")
    public static Object storyRingsUnseen(Object view) {
        Map<String, Object> m = handle(view, "شريط_قصص_دائري",
                "عدد_قصص_جديدة");
        long unseen = 0;
        for (Map<String, Object> r
                : (List<Map<String, Object>>) m.get("rings"))
            if (!Boolean.TRUE.equals(r.get("شوهدت"))) unseen++;
        return unseen;
    }
    public static Object android42Components() {
        return new ArrayList<>(Arrays.asList(
                "رسم_أعمدة_أفقية", "رسم_دائري_مجوف", "رسم_شرارة",
                "رسم_مقارنة", "حقل_بريد", "حقل_رابط",
                "اختيار_متعدد", "منتقي_مستوى", "حقل_ملاحظة",
                "بطاقة_ويب_زجاجية", "شريط_علوي_زجاجي",
                "بطاقة_ملف_زجاجية", "لوحة_أزرار_زجاجية",
                "قائمة_مهام_زجاجية", "شبكة_صور_زجاجية",
                "شريط_قصص_دائري"));
    }
}
