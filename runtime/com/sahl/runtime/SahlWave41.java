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
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.TextView;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة 41 — أندرويد وتصميم: رسوم (أعمدة مكدسة/خطوط متعددة/
 * قمع/خريطة حرارة)، منتقيات ونماذج (مدة/شهر-سنة/هاتف مصري/
 * عملة/وسوم/خطوات)، وسائط (معرض صور أصول/قائمة تشغيل/قصص)،
 * وزجاج (طقس/مشغل/لوحة إحصائيات). نفس دلالات
 * sahl_lang/wave41_android.py.
 * حدود: المشغل الزجاجي وقائمة التشغيل واجهتا حالة وردود مش
 * مشغل صوت (التشغيل الحقيقي شغل_صوت/فيديو)؛ المعرض بيعرض
 * صور أصول المشروع المعطاة مش صور الجهاز؛ بطاقة الطقس بتعرض
 * بيانات معطاة مش خدمة طقس؛ الزجاج هنا تدرج شفاف بلمعة
 * وحدود، والضبابية الحقيقية في زجاج_سائل (موجة 13).
 */
public final class SahlWave41 {
    private SahlWave41() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968};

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
            if (kind.equals(m.get("__ui41"))) return m;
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
    private static List<String> titlesOf(List<Map<String, Object>> items,
                                         String key) {
        List<String> out = new ArrayList<>();
        for (Map<String, Object> m : items) out.add(text(m.get(key)));
        return out;
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object formatDuration(Object seconds) {
        long total = Math.max(0, (long) num(seconds));
        long h = total / 3600, m = (total % 3600) / 60, s = total % 60;
        if (h > 0) return h + ":" + pad2(m) + ":" + pad2(s);
        return m + ":" + pad2(s);
    }
    private static String pad2(long v) {
        return v < 10 ? "0" + v : String.valueOf(v);
    }
    private static String phoneDigits(Object value) {
        String t = text(value).trim();
        StringBuilder b = new StringBuilder();
        for (char ch : t.toCharArray()) {
            if (ch >= '٠' && ch <= '٩') b.append((char) ('0' + ch - '٠'));
            else b.append(ch);
        }
        t = b.toString().replaceAll("[\\s\\-()]", "");
        if (t.startsWith("+20")) t = "0" + t.substring(3);
        else if (t.startsWith("0020")) t = "0" + t.substring(4);
        else if (t.startsWith("20") && t.length() == 12)
            t = "0" + t.substring(2);
        return t;
    }
    public static Object isEgyptianPhone(Object value) {
        return phoneDigits(value).matches("01[0125]\\d{8}");
    }
    public static Object formatEgyptianPhone(Object value) {
        String d = phoneDigits(value);
        if (!d.matches("01[0125]\\d{8}")) return d;
        return d.substring(0, 4) + " " + d.substring(4, 7)
                + " " + d.substring(7);
    }
    public static Object parseAmount(Object value) {
        if (value instanceof Number && !(value instanceof Boolean)) {
            double v = num(value);
            return v >= 0 ? norm(Math.round(v * 100) / 100.0) : -1L;
        }
        String t = text(value).trim();
        StringBuilder b = new StringBuilder();
        for (char ch : t.toCharArray()) {
            if (ch >= '٠' && ch <= '٩') b.append((char) ('0' + ch - '٠'));
            else if (ch == '٫') b.append('.');
            else if (ch == '٬') { /* فاصل آلاف عربي */ }
            else b.append(ch);
        }
        t = b.toString().replace(",", "").replace(" ", "");
        for (String suffix : new String[]{"ج.م", "جنيه", "EGP", "egp",
                                          "$", "€"}) {
            if (t.endsWith(suffix)) {
                t = t.substring(0, t.length() - suffix.length()).trim();
                break;
            }
        }
        if (!t.matches("\\d+(\\.\\d{1,2})?")) return -1L;
        return norm(Math.round(Double.parseDouble(t) * 100) / 100.0);
    }
    public static Object formatAmount(Object... args) {
        arity(args, 1, 2, "تنسيق_مبلغ");
        double value = Math.round(Math.max(0, num(args[0])) * 100)
                / 100.0;
        long whole = (long) value;
        long cents = Math.round((value - whole) * 100);
        if (cents == 100) { whole++; cents = 0; }
        String grouped = String.format(java.util.Locale.US, "%,d", whole);
        String out = cents == 0 ? grouped
                : grouped + "." + pad2(cents);
        String cur = args.length > 1 ? text(args[1]).trim() : "ج.م";
        return cur.isEmpty() ? out : out + " " + cur;
    }

    // ---------------- تحقق مدخلات ----------------
    private static List<Map<String, Object>> validateSeries(
            Object value, boolean nonnegative) {
        List<Object> raw = listOf(value);
        if (raw == null || raw.isEmpty() || raw.size() > 6)
            throw new RuntimeException(
                    "الرسم بياخد من سلسلة لـ6 سلاسل: "
                    + "[{\"عنوان\": \"مبيعات\"، \"قيم\": [10، 20]}]");
        List<Map<String, Object>> out = new ArrayList<>();
        int width = -1;
        for (Object item : raw) {
            Map<String, Object> s = mapOf(item);
            if (s == null) throw new RuntimeException(
                    "سلسلة رسم لازم قاموس {عنوان، قيم}");
            String title = text(getAny(s, "عنوان", "title"));
            List<Object> values = listOf(getAny(s, "قيم", "values"));
            if (title.isEmpty() || titlesOf(out, "عنوان").contains(title))
                throw new RuntimeException(
                        "سلسلة رسم من غير عنوان أو عنوانها مكرر");
            if (values == null || values.isEmpty() || values.size() > 12)
                throw new RuntimeException(
                        "قيم سلسلة الرسم قائمة من قيمة لـ12 قيمة");
            List<Object> vals = new ArrayList<>();
            for (Object v : values) {
                double d = num(v);
                if (nonnegative && d < 0) throw new RuntimeException(
                        "الأعمدة المكدسة قيمها ماينفعش تكون سالبة");
                vals.add(norm(d));
            }
            if (width < 0) width = vals.size();
            else if (vals.size() != width) throw new RuntimeException(
                    "كل سلاسل الرسم لازم تكون بعدد القيم نفسه");
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("عنوان", title);
            m.put("قيم", vals);
            out.add(m);
        }
        return out;
    }
    private static List<Map<String, Object>> validateFunnel(Object value) {
        List<Object> raw = listOf(value);
        if (raw == null || raw.size() < 2 || raw.size() > 8)
            throw new RuntimeException(
                    "رسم_قمع بياخد من مرحلتين لـ8 مراحل: "
                    + "[{\"عنوان\": \"زيارات\"، \"قيمة\": 1000}]");
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : raw) {
            String title;
            double amount;
            Map<String, Object> s = mapOf(item);
            List<Object> pair = listOf(item);
            if (s != null) {
                title = text(getAny(s, "عنوان", "title"));
                amount = num(getAny(s, "قيمة", "value"));
            } else if (pair != null && pair.size() >= 2) {
                title = text(pair.get(0));
                amount = num(pair.get(1));
            } else throw new RuntimeException(
                    "مرحلة قمع لازم {عنوان، قيمة}");
            if (title.isEmpty() || titlesOf(out, "عنوان").contains(title))
                throw new RuntimeException(
                        "مرحلة قمع من غير عنوان أو عنوانها مكرر");
            if (amount <= 0) throw new RuntimeException(
                    "قيمة مرحلة القمع لازم تكون موجبة");
            if (!out.isEmpty()
                    && amount > num(out.get(out.size() - 1).get("قيمة")))
                throw new RuntimeException(
                        "مراحل القمع لازم تنقص أو تثبت، مش تزيد");
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("عنوان", title);
            m.put("قيمة", norm(amount));
            out.add(m);
        }
        return out;
    }
    private static List<List<Object>> validateHeatmap(Object value) {
        List<Object> raw = listOf(value);
        if (raw == null || raw.isEmpty() || raw.size() > 12)
            throw new RuntimeException(
                    "رسم_خريطة_حرارة بياخد من صف لـ12 صفاً: "
                    + "[[1، 5]، [3، 9]]");
        List<List<Object>> out = new ArrayList<>();
        int width = -1;
        for (Object item : raw) {
            List<Object> row = listOf(item);
            if (row == null || row.isEmpty() || row.size() > 12)
                throw new RuntimeException(
                        "صف خريطة الحرارة قائمة من قيمة لـ12 قيمة");
            List<Object> vals = new ArrayList<>();
            for (Object v : row) vals.add(norm(num(v)));
            if (width < 0) width = vals.size();
            else if (vals.size() != width) throw new RuntimeException(
                    "كل صفوف خريطة الحرارة لازم تكون بعرض واحد");
            out.add(vals);
        }
        return out;
    }
    private static List<Object> itemsOf(Object value, int lo, int hi,
                                        String label) {
        List<Object> raw = listOf(value);
        if (raw == null || raw.size() < lo || raw.size() > hi)
            throw new RuntimeException(
                    label + " بياخد من " + lo + " لـ" + hi + " عنصراً");
        return raw;
    }
    private static List<Map<String, Object>> validateGallery(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : itemsOf(value, 1, 20, "معرض_وسائط")) {
            Map<String, Object> s = mapOf(item);
            String title = s != null ? text(getAny(s, "عنوان", "title"))
                    : text(item);
            if (title.isEmpty() || titlesOf(out, "عنوان").contains(title))
                throw new RuntimeException(
                        "عنصر معرض من غير عنوان أو عنوانه مكرر");
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("عنوان", title);
            String path = "";
            if (s != null) {
                Object p = getAny(s, "صورة", "image");
                if (p == null) p = s.get("path");
                path = text(p);
            }
            m.put("صورة", path);
            m.put("نص", s != null ? text(getAny(s, "نص", "caption")) : "");
            out.add(m);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePlaylist(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : itemsOf(value, 1, 50, "قائمة_تشغيل")) {
            Map<String, Object> s = mapOf(item);
            String title = s != null ? text(getAny(s, "عنوان", "title"))
                    : text(item);
            if (title.isEmpty() || titlesOf(out, "عنوان").contains(title))
                throw new RuntimeException(
                        "مقطع تشغيل من غير عنوان أو عنوانه مكرر");
            long duration = s != null
                    ? (long) num(getAny(s, "مدة", "duration")) : 0;
            if (duration < 0) throw new RuntimeException(
                    "مدة مقطع التشغيل ماينفعش تكون سالبة");
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("عنوان", title);
            m.put("فنان", s != null ? text(getAny(s, "فنان", "artist"))
                    : "");
            m.put("مدة", duration);
            out.add(m);
        }
        return out;
    }
    private static List<Map<String, Object>> validateStories(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : itemsOf(value, 1, 20, "عارض_قصص")) {
            Map<String, Object> s = mapOf(item);
            String title = s != null ? text(getAny(s, "عنوان", "title"))
                    : text(item);
            if (title.isEmpty() || titlesOf(out, "عنوان").contains(title))
                throw new RuntimeException(
                        "قصة من غير عنوان أو عنوانها مكرر");
            long duration = 5;
            if (s != null && getAny(s, "مدة", "duration") != null)
                duration = (long) num(getAny(s, "مدة", "duration"));
            if (duration < 1 || duration > 60)
                throw new RuntimeException(
                        "مدة القصة من ثانية لـ60 ثانية");
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("عنوان", title);
            m.put("نص", s != null ? text(getAny(s, "نص", "text")) : "");
            m.put("مدة", duration);
            out.add(m);
        }
        return out;
    }
    private static List<Map<String, Object>> validateGlassStats(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : itemsOf(value, 2, 6,
                                   "لوحة_زجاجية_إحصائيات")) {
            Map<String, Object> s = mapOf(item);
            if (s == null) throw new RuntimeException(
                    "إحصائية زجاجية لازم قاموس {عنوان، قيمة، أيقونة؟}");
            String title = text(getAny(s, "عنوان", "title"));
            if (title.isEmpty() || titlesOf(out, "عنوان").contains(title))
                throw new RuntimeException(
                        "إحصائية زجاجية من غير عنوان أو عنوانها مكرر");
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("عنوان", title);
            Object v = getAny(s, "قيمة", "value");
            m.put("قيمة", v == null ? "" : v);
            String ic = text(getAny(s, "أيقونة", "icon"));
            m.put("أيقونة", ic.isEmpty() ? "apps" : ic);
            out.add(m);
        }
        return out;
    }
    private static List<Map<String, Object>> validateHourly(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        if (value == null) return out;
        for (Object item : itemsOf(value, 1, 12, "ساعات الطقس")) {
            Map<String, Object> s = mapOf(item);
            List<Object> pair = listOf(item);
            String when;
            double temp;
            if (s != null) {
                when = text(getAny(s, "وقت", "time"));
                temp = num(getAny(s, "حرارة", "temp"));
            } else if (pair != null && pair.size() >= 2) {
                when = text(pair.get(0));
                temp = num(pair.get(1));
            } else throw new RuntimeException(
                    "ساعة طقس لازم {وقت، حرارة}");
            if (when.isEmpty()) throw new RuntimeException(
                    "ساعة طقس من غير وقت");
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("وقت", when);
            m.put("حرارة", norm(temp));
            out.add(m);
        }
        return out;
    }
    private static List<String> validateLabels(Object labels, int width) {
        List<String> out = new ArrayList<>();
        if (labels == null) {
            for (int i = 0; i < width; i++) out.add(String.valueOf(i + 1));
            return out;
        }
        List<Object> raw = listOf(labels);
        if (raw == null || raw.size() != width)
            throw new RuntimeException(
                    "تسميات الرسم لازم تكون بعدد القيم نفسه");
        for (Object x : raw) out.add(text(x));
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private static final class Chart41View extends View {
        private final Map<String, Object> m;
        private final String kind;
        Chart41View(Context c, Map<String, Object> state, String kind) {
            super(c);
            this.m = state;
            this.kind = kind;
            setMinimumHeight(dp(c, 190));
            setContentDescription(kind);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 200));
        }
        @SuppressWarnings("unchecked")
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float pad = dp(c, 10), w = getWidth() - pad * 2;
            float top = dp(c, 12), bottom = getHeight() - dp(c, 30);
            float height = Math.max(1, bottom - top);
            p.setColor(SahlUI.OUTLINE);
            p.setStrokeWidth(dp(c, 1));
            canvas.drawLine(pad, bottom, pad + w, bottom, p);
            if ("مكدسة".equals(kind) || "خطوط".equals(kind)) {
                List<Map<String, Object>> series =
                        (List<Map<String, Object>>) m.get("value");
                List<String> labels = (List<String>) m.get("labels");
                int n = labels.size();
                double max = 0, min = 0;
                for (int i = 0; i < n; i++) {
                    double sum = 0;
                    for (Map<String, Object> s : series) {
                        double v = num(((List<Object>) s.get("قيم"))
                                .get(i));
                        sum += v;
                        max = Math.max(max, v);
                        min = Math.min(min, v);
                    }
                    if ("مكدسة".equals(kind)) max = Math.max(max, sum);
                }
                if (max == min) max = min + 1;
                float slot = w / Math.max(1, n);
                if ("مكدسة".equals(kind)) {
                    for (int i = 0; i < n; i++) {
                        float y = bottom;
                        float x = pad + i * slot + slot * 0.18f;
                        float bw = slot * 0.64f;
                        for (int j = 0; j < series.size(); j++) {
                            double v = num(((List<Object>)
                                    series.get(j).get("قيم")).get(i));
                            float bh = (float) (v / max * height);
                            p.setStyle(Paint.Style.FILL);
                            p.setColor(PALETTE[j % PALETTE.length]);
                            canvas.drawRoundRect(new RectF(
                                    x, y - bh, x + bw, y),
                                    dp(c, 4), dp(c, 4), p);
                            y -= bh;
                        }
                    }
                } else {
                    for (int j = 0; j < series.size(); j++) {
                        List<Object> vals = (List<Object>)
                                series.get(j).get("قيم");
                        Path path = new Path();
                        for (int i = 0; i < n; i++) {
                            float x = n == 1 ? pad + w / 2
                                    : pad + i * (w / (n - 1));
                            float y = (float) (bottom
                                    - (num(vals.get(i)) - min)
                                    / (max - min) * height);
                            if (i == 0) path.moveTo(x, y);
                            else path.lineTo(x, y);
                        }
                        p.setStyle(Paint.Style.STROKE);
                        p.setStrokeWidth(dp(c, 3));
                        p.setStrokeCap(Paint.Cap.ROUND);
                        p.setColor(PALETTE[j % PALETTE.length]);
                        canvas.drawPath(path, p);
                        p.setStyle(Paint.Style.FILL);
                        for (int i = 0; i < n; i++) {
                            float x = n == 1 ? pad + w / 2
                                    : pad + i * (w / (n - 1));
                            float y = (float) (bottom
                                    - (num(vals.get(i)) - min)
                                    / (max - min) * height);
                            canvas.drawCircle(x, y, dp(c, 4), p);
                        }
                    }
                }
                p.setStyle(Paint.Style.FILL);
                p.setColor(SahlUI.TEXT_DIM);
                p.setTextSize(dp(c, 11));
                p.setTextAlign(Paint.Align.CENTER);
                for (int i = 0; i < n; i++) {
                    float x = "خطوط".equals(kind) && n > 1
                            ? pad + i * (w / (n - 1))
                            : pad + i * slot + slot / 2;
                    canvas.drawText(labels.get(i), x,
                            getHeight() - dp(c, 8), p);
                }
            } else if ("قمع".equals(kind)) {
                List<Map<String, Object>> stages =
                        (List<Map<String, Object>>) m.get("value");
                double first = num(stages.get(0).get("قيمة"));
                float rowH = height / stages.size();
                for (int i = 0; i < stages.size(); i++) {
                    double ratio = num(stages.get(i).get("قيمة")) / first;
                    float bw = (float) Math.max(dp(c, 44), w * ratio);
                    float x = pad + (w - bw) / 2;
                    float y = top + i * rowH + dp(c, 3);
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawRoundRect(new RectF(x, y, x + bw,
                            y + rowH - dp(c, 6)), dp(c, 10), dp(c, 10), p);
                    p.setColor(Color.WHITE);
                    p.setTextSize(dp(c, 12));
                    p.setTextAlign(Paint.Align.CENTER);
                    canvas.drawText(text(stages.get(i).get("عنوان"))
                                    + "  " + text(stages.get(i).get("قيمة")),
                            pad + w / 2, y + rowH / 2 + dp(c, 4), p);
                }
            } else { // حرارة
                List<List<Object>> matrix =
                        (List<List<Object>>) m.get("value");
                List<String> labels = (List<String>) m.get("labels");
                double max = Double.NEGATIVE_INFINITY;
                double min = Double.POSITIVE_INFINITY;
                for (List<Object> r : matrix)
                    for (Object v : r) {
                        max = Math.max(max, num(v));
                        min = Math.min(min, num(v));
                    }
                if (max == min) max = min + 1;
                float labelW = dp(c, 52);
                float cellW = (w - labelW) / matrix.get(0).size();
                float cellH = height / matrix.size();
                for (int i = 0; i < matrix.size(); i++) {
                    p.setColor(SahlUI.TEXT_DIM);
                    p.setTextSize(dp(c, 11));
                    p.setTextAlign(Paint.Align.RIGHT);
                    canvas.drawText(labels.get(i), pad + labelW - dp(c, 6),
                            top + i * cellH + cellH / 2 + dp(c, 4), p);
                    for (int j = 0; j < matrix.get(i).size(); j++) {
                        double ratio = (num(matrix.get(i).get(j)) - min)
                                / (max - min);
                        int alpha = (int) (46 + ratio * 209);
                        p.setStyle(Paint.Style.FILL);
                        p.setColor(Color.argb(alpha, 37, 107, 87));
                        float x = pad + labelW + j * cellW;
                        float y = top + i * cellH;
                        canvas.drawRoundRect(new RectF(x + dp(c, 2),
                                y + dp(c, 2), x + cellW - dp(c, 2),
                                y + cellH - dp(c, 2)),
                                dp(c, 6), dp(c, 6), p);
                        p.setColor(ratio > 0.55 ? Color.WHITE
                                : SahlUI.TEXT);
                        p.setTextAlign(Paint.Align.CENTER);
                        canvas.drawText(text(matrix.get(i).get(j)),
                                x + cellW / 2,
                                y + cellH / 2 + dp(c, 4), p);
                    }
                }
            }
        }
    }
    private static void legend(LinearLayout box,
                               List<Map<String, Object>> series) {
        Context c = box.getContext();
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout r = row(c);
        for (int i = 0; i < series.size(); i++) {
            View dot = new View(c);
            int s = dp(c, 10);
            LinearLayout.LayoutParams dpLp =
                    new LinearLayout.LayoutParams(s, s);
            dpLp.setMarginStart(dp(c, i == 0 ? 0 : 14));
            dpLp.setMarginEnd(dp(c, 5));
            dot.setLayoutParams(dpLp);
            dot.setBackground(SahlUI.rounded(
                    PALETTE[i % PALETTE.length], 999, c));
            r.addView(dot);
            r.addView(label(c, text(series.get(i).get("عنوان")),
                    12.5f, SahlUI.TEXT_DIM, false));
        }
        scroll.addView(r);
        box.addView(scroll, SahlUI.lp(box, 6));
    }
    private static Object seriesChart(ViewGroup parent, Object[] args,
                                      String kind, String labelText,
                                      boolean nonnegative) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, kind);
        List<Map<String, Object>> series =
                validateSeries(a[0], nonnegative);
        List<String> labels = validateLabels(
                a.length > 1 ? a[1] : null,
                ((List<Object>) series.get(0).get("قيم")).size());
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", kind);
        m.put("value", series);
        m.put("labels", labels);
        m.put("__cb", cb[0]);
        Chart41View view = new Chart41View(parent.getContext(), m,
                "رسم_أعمدة_مكدسة".equals(kind) ? "مكدسة" : "خطوط");
        view.setContentDescription(labelText);
        box.addView(view, SahlUI.lp(box, 2));
        legend(box, series);
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    public static Object stackedBarChart(ViewGroup parent,
                                         Object... args) {
        return seriesChart(parent, args, "رسم_أعمدة_مكدسة",
                "رسم أعمدة مكدسة", true);
    }
    public static Object multiLineChart(ViewGroup parent,
                                        Object... args) {
        return seriesChart(parent, args, "رسم_خطوط_متعددة",
                "رسم خطوط متعددة", false);
    }
    @SuppressWarnings("unchecked")
    private static List<Object> copySeries(
            List<Map<String, Object>> series) {
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> s : series) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("عنوان", s.get("عنوان"));
            m.put("قيم", new ArrayList<>(
                    (List<Object>) s.get("قيم")));
            out.add(m);
        }
        return out;
    }
    private static Object seriesValue(Object view, String kind,
                                      String name) {
        Map<String, Object> m = handle(view, kind, name);
        return copySeries((List<Map<String, Object>>) m.get("value"));
    }
    public static Object stackedValue(Object view) {
        return seriesValue(view, "رسم_أعمدة_مكدسة", "قيمة_مكدسة");
    }
    public static Object multiLineValue(Object view) {
        return seriesValue(view, "رسم_خطوط_متعددة",
                "قيمة_خطوط_متعددة");
    }
    @SuppressWarnings("unchecked")
    private static Object seriesUpdate(Object view, Object value,
                                       String kind, String name,
                                       boolean nonnegative) {
        Map<String, Object> m = handle(view, kind, name);
        List<Map<String, Object>> series =
                validateSeries(value, nonnegative);
        if (((List<Object>) series.get(0).get("قيم")).size()
                != ((List<String>) m.get("labels")).size())
            throw new RuntimeException(
                    name + " عدد القيم لازم يفضل زي الإنشاء");
        m.put("value", series);
        redraw(m);
        List<Object> copy = copySeries(series);
        fire(m, copy);
        return copy;
    }
    public static Object updateStacked(Object view, Object value) {
        return seriesUpdate(view, value, "رسم_أعمدة_مكدسة",
                "حدث_مكدسة", true);
    }
    public static Object updateMultiLine(Object view, Object value) {
        return seriesUpdate(view, value, "رسم_خطوط_متعددة",
                "حدث_خطوط_متعددة", false);
    }
    public static Object funnelChart(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_قمع");
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "رسم_قمع");
        m.put("value", validateFunnel(a[0]));
        m.put("__cb", cb[0]);
        Chart41View view = new Chart41View(parent.getContext(), m,
                "قمع");
        view.setContentDescription("رسم قمع");
        box.addView(view, SahlUI.lp(box, 2));
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Object> copyMaps(
            List<Map<String, Object>> items) {
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> s : items)
            out.add(new LinkedHashMap<>(s));
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object funnelValue(Object view) {
        return copyMaps((List<Map<String, Object>>)
                handle(view, "رسم_قمع", "قيمة_قمع").get("value"));
    }
    public static Object updateFunnel(Object view, Object value) {
        Map<String, Object> m = handle(view, "رسم_قمع", "حدث_قمع");
        m.put("value", validateFunnel(value));
        redraw(m);
        Object copy = funnelValue(view);
        fire(m, copy);
        return copy;
    }
    @SuppressWarnings("unchecked")
    public static Object funnelPercent(Object view, Object stage) {
        Map<String, Object> m = handle(view, "رسم_قمع", "نسبة_قمع");
        List<Map<String, Object>> stages =
                (List<Map<String, Object>>) m.get("value");
        int idx = indexOf(titlesOf(stages, "عنوان"), stage,
                "مرحلة قمع");
        double first = num(stages.get(0).get("قيمة"));
        return norm(Math.floor(num(stages.get(idx).get("قيمة"))
                / first * 1000 + 0.5) / 10);
    }
    public static Object heatmapChart(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "رسم_خريطة_حرارة");
        List<List<Object>> matrix = validateHeatmap(a[0]);
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "رسم_خريطة_حرارة");
        m.put("value", matrix);
        m.put("labels", validateLabels(a.length > 1 ? a[1] : null,
                matrix.size()));
        m.put("__cb", cb[0]);
        Chart41View view = new Chart41View(parent.getContext(), m,
                "حرارة");
        view.setContentDescription("رسم خريطة حرارة");
        box.addView(view, SahlUI.lp(box, 2));
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    @SuppressWarnings("unchecked")
    public static Object heatmapValue(Object view) {
        List<List<Object>> matrix = (List<List<Object>>)
                handle(view, "رسم_خريطة_حرارة",
                        "قيمة_خريطة_حرارة").get("value");
        List<Object> out = new ArrayList<>();
        for (List<Object> r : matrix) out.add(new ArrayList<>(r));
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object updateHeatmap(Object view, Object value) {
        Map<String, Object> m = handle(view, "رسم_خريطة_حرارة",
                "حدث_خريطة_حرارة");
        List<List<Object>> matrix = validateHeatmap(value);
        List<List<Object>> old = (List<List<Object>>) m.get("value");
        if (matrix.size() != old.size()
                || matrix.get(0).size() != old.get(0).size())
            throw new RuntimeException(
                    "حدث_خريطة_حرارة الأبعاد لازم تفضل زي الإنشاء");
        m.put("value", matrix);
        redraw(m);
        Object copy = heatmapValue(view);
        fire(m, copy);
        return copy;
    }

    // ---------------- منتقيات ونماذج ----------------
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
    public static Object durationPicker(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "منتقي_مدة");
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "منتقي_مدة");
        m.put("title", text(a[0]));
        m.put("value", a.length > 1
                ? (long) num(clamp(a[1], 0, 86400)) : 0L);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, text(a[0]), "schedule");
        TextView value = label(c, "", 26f, SahlUI.ACCENT, true);
        value.setGravity(Gravity.CENTER);
        box.addView(value, SahlUI.lp(box, 8));
        LinearLayout r = row(c);
        String[] names = {"−5د", "−1د", "+1د", "+5د"};
        long[] deltas = {-300, -60, 60, 300};
        for (int i = 0; i < names.length; i++) {
            TextView b = pill(c, names[i], false);
            final long delta = deltas[i];
            b.setOnClickListener(v -> addDuration(box, delta));
            LinearLayout.LayoutParams lp = weight();
            if (i > 0) lp.setMarginStart(dp(c, 8));
            r.addView(b, lp);
        }
        box.addView(r, SahlUI.lp(box, 10));
        m.put("__redraw", (Runnable) () -> value.setText(
                String.valueOf(formatDuration(m.get("value")))));
        redraw(m);
        return box;
    }
    public static Object durationValue(Object view) {
        return handle(view, "منتقي_مدة", "قيمة_مدة").get("value");
    }
    public static Object setDuration(Object view, Object seconds) {
        Map<String, Object> m = handle(view, "منتقي_مدة", "عين_مدة");
        long v = (long) num(clamp(seconds, 0, 86400));
        setValue(m, "value", v);
        return v;
    }
    public static Object addDuration(Object view, Object delta) {
        Map<String, Object> m = handle(view, "منتقي_مدة", "زود_مدة");
        return setDuration(view,
                (long) num(m.get("value")) + (long) num(delta));
    }
    public static Object durationText(Object view) {
        return formatDuration(handle(view, "منتقي_مدة", "نص_مدة")
                .get("value"));
    }
    private static final String[] MONTHS = {
        "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
        "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"};
    public static Object monthYearPicker(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 2, "منتقي_شهر_سنة");
        long year = (long) num(a[0]);
        long month = (long) num(a[1]);
        if (month < 1 || month > 12) throw new RuntimeException(
                "منتقي_شهر_سنة الشهر من 1 لـ12");
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "منتقي_شهر_سنة");
        m.put("year", year);
        m.put("month", month);
        m.put("value", year + "-" + pad2(month));
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, "الشهر والسنة", "schedule");
        LinearLayout r = row(c);
        TextView prev = pill(c, "السابق", false);
        prev.setOnClickListener(v -> prevMonthYear(box));
        TextView value = label(c, "", 18f, SahlUI.ACCENT, true);
        value.setGravity(Gravity.CENTER);
        TextView next = pill(c, "التالي", true);
        next.setOnClickListener(v -> nextMonthYear(box));
        r.addView(prev, weight());
        r.addView(value, weight());
        r.addView(next, weight());
        box.addView(r, SahlUI.lp(box, 10));
        m.put("__redraw", (Runnable) () -> value.setText(
                MONTHS[(int) num(m.get("month")) - 1] + " "
                        + (long) num(m.get("year"))));
        redraw(m);
        return box;
    }
    public static Object monthYearValue(Object view) {
        return handle(view, "منتقي_شهر_سنة", "قيمة_شهر_سنة")
                .get("value");
    }
    public static Object setMonthYear(Object view, Object year,
                                      Object month) {
        Map<String, Object> m = handle(view, "منتقي_شهر_سنة",
                "عين_شهر_سنة");
        long mo = (long) num(month);
        if (mo < 1 || mo > 12) throw new RuntimeException(
                "عين_شهر_سنة الشهر من 1 لـ12");
        return monthYearSet(m, (long) num(year), mo);
    }
    private static Object monthYearSet(Map<String, Object> m,
                                       long year, long month) {
        long total = year * 12 + (month - 1);
        long y = Math.floorDiv(total, 12);
        long mo = Math.floorMod(total, 12) + 1;
        m.put("year", y);
        m.put("month", mo);
        String value = y + "-" + pad2(mo);
        setValue(m, "value", value);
        return value;
    }
    public static Object nextMonthYear(Object view) {
        Map<String, Object> m = handle(view, "منتقي_شهر_سنة",
                "شهر_سنة_التالي");
        return monthYearSet(m, (long) num(m.get("year")),
                (long) num(m.get("month")) + 1);
    }
    public static Object prevMonthYear(Object view) {
        Map<String, Object> m = handle(view, "منتقي_شهر_سنة",
                "شهر_سنة_السابق");
        return monthYearSet(m, (long) num(m.get("year")),
                (long) num(m.get("month")) - 1);
    }
    public static Object phoneInput(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_هاتف");
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "حقل_هاتف");
        m.put("title", text(a[0]));
        m.put("value", a.length > 1 ? phoneDigits(a[1]) : "");
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, text(a[0]), "call");
        EditText field = input(c, "01xxxxxxxxx",
                InputType.TYPE_CLASS_PHONE);
        field.setText(String.valueOf(
                formatEgyptianPhone(m.get("value"))));
        box.addView(field, SahlUI.lp(box, 10));
        TextView status = label(c, "", 12.5f, SahlUI.TEXT_DIM, false);
        box.addView(status, SahlUI.lp(box, 6));
        boolean[] syncing = {false};
        m.put("__redraw", (Runnable) () -> {
            String digits = text(m.get("value"));
            status.setText(digits.isEmpty() ? "رقم موبايل مصري من 11 رقماً"
                    : (Boolean) isEgyptianPhone(digits)
                    ? "رقم صحيح: " + formatEgyptianPhone(digits)
                    : "لسه الرقم مش كامل أو مش مصري");
            if (!syncing[0] && !phoneDigits(field.getText().toString())
                    .equals(digits)) {
                syncing[0] = true;
                field.setText(String.valueOf(
                        formatEgyptianPhone(digits)));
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
                        phoneDigits(s.toString()));
            }
        });
        redraw(m);
        return box;
    }
    public static Object phoneValue(Object view) {
        return handle(view, "حقل_هاتف", "قيمة_هاتف").get("value");
    }
    public static Object setPhone(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_هاتف", "عين_هاتف");
        String digits = phoneDigits(value);
        setValue(m, "value", digits);
        return digits;
    }
    public static Object phoneFieldValid(Object view) {
        return isEgyptianPhone(handle(view, "حقل_هاتف",
                "هل_هاتف_حقل_صحيح").get("value"));
    }
    public static Object currencyInput(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "حقل_عملة");
        Object amount = a.length > 1 ? parseAmount(a[1]) : 0L;
        if (num(amount) == -1 && !(a.length > 1
                && num(a[1]) == -1 && a[1] instanceof Number))
            throw new RuntimeException(
                    "حقل_عملة مبلغ مش مفهوم «" + text(a[1]) + "»");
        if (num(amount) < 0) throw new RuntimeException(
                "حقل_عملة مبلغ مش مفهوم «" + text(a[1]) + "»");
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "حقل_عملة");
        m.put("title", text(a[0]));
        m.put("value", amount);
        String cur = a.length > 2 ? text(a[2]).trim() : "ج.م";
        m.put("currency", cur.isEmpty() ? "ج.م" : cur);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, text(a[0]), "calculate");
        EditText field = input(c, "0.00",
                InputType.TYPE_CLASS_NUMBER
                        | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        field.setText(text(amount));
        box.addView(field, SahlUI.lp(box, 10));
        TextView status = label(c, "", 13f, SahlUI.ACCENT, true);
        box.addView(status, SahlUI.lp(box, 6));
        boolean[] syncing = {false};
        m.put("__redraw", (Runnable) () -> {
            status.setText(String.valueOf(formatAmount(
                    m.get("value"), m.get("currency"))));
            if (!syncing[0]) {
                Object parsed = parseAmount(field.getText().toString());
                if (num(parsed) != num(m.get("value"))) {
                    syncing[0] = true;
                    field.setText(text(m.get("value")));
                    field.setSelection(field.getText().length());
                    syncing[0] = false;
                }
            }
        });
        field.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int st,
                                          int n, int after) {}
            public void onTextChanged(CharSequence s, int st,
                                      int before, int n) {}
            public void afterTextChanged(Editable s) {
                if (syncing[0]) return;
                Object parsed = parseAmount(s.toString());
                if (num(parsed) >= 0) setValue(m, "value", parsed);
                else status.setText("اكتب مبلغاً صحيحاً");
            }
        });
        redraw(m);
        return box;
    }
    public static Object currencyValue(Object view) {
        return handle(view, "حقل_عملة", "قيمة_عملة").get("value");
    }
    public static Object setCurrencyAmount(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_عملة",
                "عين_مبلغ_عملة");
        Object amount = parseAmount(value);
        if (num(amount) < 0) throw new RuntimeException(
                "عين_مبلغ_عملة مبلغ مش مفهوم «" + text(value) + "»");
        setValue(m, "value", amount);
        return amount;
    }
    public static Object currencyText(Object view) {
        Map<String, Object> m = handle(view, "حقل_عملة", "نص_عملة");
        return formatAmount(m.get("value"), m.get("currency"));
    }
    @SuppressWarnings("unchecked")
    public static Object tagsInput(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "حقل_وسوم");
        long maximum = a.length > 2 ? (long) num(a[2]) : 10;
        if (maximum < 1 || maximum > 30) throw new RuntimeException(
                "حقل_وسوم الحد الأقصى من 1 لـ30");
        List<String> tags = new ArrayList<>();
        if (a.length > 1 && a[1] != null) {
            List<Object> raw = listOf(a[1]);
            if (raw == null) throw new RuntimeException(
                    "حقل_وسوم الوسوم الابتدائية قائمة");
            for (Object item : raw) {
                String tag = text(item).trim();
                if (tag.isEmpty()) throw new RuntimeException(
                        "وسم فاضي في حقل_وسوم");
                for (String t : tags)
                    if (t.equalsIgnoreCase(tag))
                        throw new RuntimeException(
                                "وسم مكرر «" + tag + "»");
                tags.add(tag);
            }
            if (tags.size() > maximum) throw new RuntimeException(
                    "حقل_وسوم آخره " + maximum + " وسماً");
        }
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "حقل_وسوم");
        m.put("title", text(a[0]));
        m.put("value", tags);
        m.put("maximum", maximum);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, text(a[0]), "edit");
        LinearLayout chips = new LinearLayout(c);
        chips.setOrientation(LinearLayout.VERTICAL);
        box.addView(chips, SahlUI.lp(box, 8));
        LinearLayout r = row(c);
        EditText field = input(c, "وسم جديد",
                InputType.TYPE_CLASS_TEXT);
        TextView add = pill(c, "ضيف", true);
        add.setOnClickListener(v -> {
            try {
                addTag(box, field.getText().toString());
                field.setText("");
            } catch (RuntimeException e) {
                field.setError(e.getMessage());
            }
        });
        r.addView(field, weight());
        LinearLayout.LayoutParams addLp =
                new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.WRAP_CONTENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
        addLp.setMarginStart(dp(c, 8));
        r.addView(add, addLp);
        box.addView(r, SahlUI.lp(box, 10));
        m.put("__redraw", (Runnable) () -> {
            chips.removeAllViews();
            List<String> current = (List<String>) m.get("value");
            LinearLayout line = row(c);
            int inLine = 0;
            for (String tag : current) {
                TextView chip = pill(c, tag + "  ×", false);
                chip.setContentDescription("احذف وسم " + tag);
                chip.setOnClickListener(v -> removeTag(box, tag));
                LinearLayout.LayoutParams lp =
                        new LinearLayout.LayoutParams(
                                ViewGroup.LayoutParams.WRAP_CONTENT,
                                ViewGroup.LayoutParams.WRAP_CONTENT);
                lp.setMarginEnd(dp(c, 8));
                lp.topMargin = dp(c, 6);
                line.addView(chip, lp);
                if (++inLine >= 3) {
                    chips.addView(line);
                    line = row(c);
                    inLine = 0;
                }
            }
            if (inLine > 0 || current.isEmpty()) {
                if (current.isEmpty()) line.addView(label(c,
                        "مفيش وسوم لسه", 12.5f, SahlUI.TEXT_DIM, false));
                chips.addView(line);
            }
        });
        redraw(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    public static Object tagsValue(Object view) {
        return new ArrayList<>((List<String>)
                handle(view, "حقل_وسوم", "قيمة_وسوم").get("value"));
    }
    @SuppressWarnings("unchecked")
    public static Object addTag(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_وسوم", "ضف_وسم");
        String tag = text(value).trim();
        if (tag.isEmpty()) throw new RuntimeException("ضف_وسم وسم فاضي");
        List<String> tags = (List<String>) m.get("value");
        for (String t : tags)
            if (t.equalsIgnoreCase(tag)) throw new RuntimeException(
                    "وسم موجود أصلاً «" + tag + "»");
        if (tags.size() >= (long) num(m.get("maximum")))
            throw new RuntimeException("حقل_وسوم وصل لآخره "
                    + (long) num(m.get("maximum")) + " وسماً");
        List<String> next = new ArrayList<>(tags);
        next.add(tag);
        m.put("value", next);
        redraw(m);
        fire(m, new ArrayList<>(next));
        return new ArrayList<>(next);
    }
    @SuppressWarnings("unchecked")
    public static Object removeTag(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_وسوم", "احذف_وسم");
        String tag = text(value).trim();
        List<String> kept = new ArrayList<>();
        for (String t : (List<String>) m.get("value"))
            if (!t.equalsIgnoreCase(tag)) kept.add(t);
        if (kept.size() == ((List<String>) m.get("value")).size())
            throw new RuntimeException("وسم مش موجود «" + tag + "»");
        m.put("value", kept);
        redraw(m);
        fire(m, new ArrayList<>(kept));
        return new ArrayList<>(kept);
    }
    @SuppressWarnings("unchecked")
    public static Object clearTags(Object view) {
        Map<String, Object> m = handle(view, "حقل_وسوم", "امسح_وسوم");
        if (!((List<String>) m.get("value")).isEmpty()) {
            m.put("value", new ArrayList<String>());
            redraw(m);
            fire(m, new ArrayList<>());
        }
        return new ArrayList<>();
    }
    public static Object formSteps(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "خطوات_نموذج");
        List<String> steps = new ArrayList<>();
        for (Object item : itemsOf(a[0], 2, 8, "خطوات_نموذج")) {
            Map<String, Object> s = mapOf(item);
            String title = s != null
                    ? text(getAny(s, "عنوان", "title")) : text(item);
            if (title.isEmpty() || steps.contains(title))
                throw new RuntimeException(
                        "خطوة نموذج من غير عنوان أو عنوانها مكرر");
            steps.add(title);
        }
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "خطوات_نموذج");
        m.put("steps", steps);
        m.put("value", a.length > 1
                ? (long) num(clamp(a[1], 0, steps.size() - 1)) : 0L);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        LinearLayout dots = row(c);
        box.addView(dots, SahlUI.lp(box, 2));
        TextView title = label(c, "", 16f, SahlUI.TEXT, true);
        box.addView(title, SahlUI.lp(box, 10));
        LinearLayout r = row(c);
        TextView prev = pill(c, "السابق", false);
        prev.setOnClickListener(v -> prevFormStep(box));
        TextView next = pill(c, "التالي", true);
        next.setOnClickListener(v -> nextFormStep(box));
        r.addView(prev, weight());
        LinearLayout.LayoutParams nextLp = weight();
        nextLp.setMarginStart(dp(c, 10));
        r.addView(next, nextLp);
        box.addView(r, SahlUI.lp(box, 12));
        m.put("__redraw", (Runnable) () -> {
            dots.removeAllViews();
            long current = (long) num(m.get("value"));
            for (int i = 0; i < steps.size(); i++) {
                View bar = new View(c);
                LinearLayout.LayoutParams lp =
                        new LinearLayout.LayoutParams(0, dp(c, 6), 1f);
                if (i > 0) lp.setMarginStart(dp(c, 6));
                bar.setLayoutParams(lp);
                bar.setBackground(SahlUI.rounded(
                        i <= current ? SahlUI.ACCENT
                                : SahlUI.SURFACE_HIGH, 999, c));
                bar.setContentDescription("خطوة " + (i + 1)
                        + ": " + steps.get(i));
                dots.addView(bar);
            }
            title.setText("الخطوة " + (current + 1) + " من "
                    + steps.size() + ": " + steps.get((int) current));
            prev.setAlpha(current == 0 ? 0.45f : 1f);
            next.setAlpha(current == steps.size() - 1 ? 0.45f : 1f);
        });
        redraw(m);
        return box;
    }
    public static Object formStepsValue(Object view) {
        return handle(view, "خطوات_نموذج", "قيمة_خطوات").get("value");
    }
    @SuppressWarnings("unchecked")
    private static Object stepSet(Map<String, Object> m, long idx) {
        List<String> steps = (List<String>) m.get("steps");
        long v = Math.max(0, Math.min(steps.size() - 1, idx));
        setValue(m, "value", v);
        return v;
    }
    public static Object nextFormStep(Object view) {
        Map<String, Object> m = handle(view, "خطوات_نموذج",
                "التالي_خطوة");
        return stepSet(m, (long) num(m.get("value")) + 1);
    }
    public static Object prevFormStep(Object view) {
        Map<String, Object> m = handle(view, "خطوات_نموذج",
                "السابق_خطوة");
        return stepSet(m, (long) num(m.get("value")) - 1);
    }
    @SuppressWarnings("unchecked")
    public static Object setFormStep(Object view, Object value) {
        Map<String, Object> m = handle(view, "خطوات_نموذج", "عين_خطوة");
        return stepSet(m, indexOf((List<String>) m.get("steps"),
                value, "خطوة"));
    }
    @SuppressWarnings("unchecked")
    public static Object isLastFormStep(Object view) {
        Map<String, Object> m = handle(view, "خطوات_نموذج",
                "هل_خطوة_أخيرة");
        return (long) num(m.get("value"))
                == ((List<String>) m.get("steps")).size() - 1;
    }

    // ---------------- وسائط ----------------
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
    @SuppressWarnings("unchecked")
    public static Object mediaGallery(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "معرض_وسائط");
        List<Map<String, Object>> items = validateGallery(a[0]);
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "معرض_وسائط");
        m.put("items", items);
        m.put("value", a.length > 1
                ? (long) num(clamp(a[1], 0, items.size() - 1)) : 0L);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        ImageView image = new ImageView(c);
        image.setScaleType(ImageView.ScaleType.CENTER_CROP);
        image.setBackground(bg(c, SahlUI.SURFACE_HIGH, SahlUI.RADIUS));
        image.setClipToOutline(true);
        LinearLayout.LayoutParams imgLp = SahlUI.lp(box, 2);
        imgLp.height = dp(c, 210);
        box.addView(image, imgLp);
        TextView title = label(c, "", 16f, SahlUI.TEXT, true);
        box.addView(title, SahlUI.lp(box, 10));
        TextView caption = label(c, "", 13.5f, SahlUI.TEXT_DIM, false);
        box.addView(caption, SahlUI.lp(box, 2));
        LinearLayout r = row(c);
        TextView prev = pill(c, "السابق", false);
        prev.setOnClickListener(v -> prevGallery(box));
        TextView dots = label(c, "", 13f, SahlUI.ACCENT, true);
        dots.setGravity(Gravity.CENTER);
        TextView next = pill(c, "التالي", true);
        next.setOnClickListener(v -> nextGallery(box));
        r.addView(prev, weight());
        r.addView(dots, weight());
        r.addView(next, weight());
        box.addView(r, SahlUI.lp(box, 10));
        m.put("__redraw", (Runnable) () -> {
            int idx = (int) num(m.get("value"));
            Map<String, Object> item = items.get(idx);
            Bitmap b = assetBitmap(text(item.get("صورة")));
            image.setImageBitmap(b);
            image.setContentDescription(text(item.get("عنوان")));
            title.setText(text(item.get("عنوان")));
            caption.setText(text(item.get("نص")));
            caption.setVisibility(text(item.get("نص")).isEmpty()
                    ? View.GONE : View.VISIBLE);
            StringBuilder d = new StringBuilder();
            for (int i = 0; i < items.size(); i++)
                d.append(i == idx ? "● " : "○ ");
            dots.setText(d.toString().trim());
        });
        redraw(m);
        return box;
    }
    public static Object galleryValue(Object view) {
        return handle(view, "معرض_وسائط", "قيمة_معرض").get("value");
    }
    @SuppressWarnings("unchecked")
    private static Object galleryStep(Object view, long delta,
                                      String name) {
        Map<String, Object> m = handle(view, "معرض_وسائط", name);
        int n = ((List<Map<String, Object>>) m.get("items")).size();
        long v = Math.floorMod((long) num(m.get("value")) + delta, n);
        setValue(m, "value", v);
        return v;
    }
    public static Object nextGallery(Object view) {
        return galleryStep(view, 1, "التالي_معرض");
    }
    public static Object prevGallery(Object view) {
        return galleryStep(view, -1, "السابق_معرض");
    }
    @SuppressWarnings("unchecked")
    public static Object setGallery(Object view, Object value) {
        Map<String, Object> m = handle(view, "معرض_وسائط", "عين_معرض");
        long idx = indexOf(titlesOf(
                (List<Map<String, Object>>) m.get("items"), "عنوان"),
                value, "عنصر معرض");
        setValue(m, "value", idx);
        return idx;
    }
    @SuppressWarnings("unchecked")
    public static Object galleryItem(Object view) {
        Map<String, Object> m = handle(view, "معرض_وسائط", "عنصر_معرض");
        return new LinkedHashMap<>(((List<Map<String, Object>>)
                m.get("items")).get((int) num(m.get("value"))));
    }
    @SuppressWarnings("unchecked")
    public static Object playlist(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "قائمة_تشغيل");
        List<Map<String, Object>> tracks = validatePlaylist(a[0]);
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui41", "قائمة_تشغيل");
        m.put("tracks", tracks);
        m.put("value", a.length > 1
                ? (long) num(clamp(a[1], 0, tracks.size() - 1)) : 0L);
        m.put("repeat", false);
        m.put("shuffle", false);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        fieldLabel(box, "قائمة التشغيل", "volume_up");
        LinearLayout list = new LinearLayout(c);
        list.setOrientation(LinearLayout.VERTICAL);
        box.addView(list, SahlUI.lp(box, 8));
        LinearLayout r = row(c);
        TextView prev = pill(c, "السابق", false);
        prev.setOnClickListener(v -> prevTrack(box));
        TextView repeat = pill(c, "تكرار", false);
        repeat.setOnClickListener(v -> {
            togglePlaylistRepeat(box);
            redraw(m);
        });
        TextView shuffle = pill(c, "خلط", false);
        shuffle.setOnClickListener(v -> {
            togglePlaylistShuffle(box);
            redraw(m);
        });
        TextView next = pill(c, "التالي", true);
        next.setOnClickListener(v -> nextTrack(box));
        r.addView(prev, weight());
        r.addView(repeat, weight());
        r.addView(shuffle, weight());
        r.addView(next, weight());
        box.addView(r, SahlUI.lp(box, 10));
        m.put("__redraw", (Runnable) () -> {
            list.removeAllViews();
            int current = (int) num(m.get("value"));
            for (int i = 0; i < tracks.size(); i++) {
                Map<String, Object> track = tracks.get(i);
                LinearLayout line = row(c);
                line.setPadding(dp(c, 12), dp(c, 8), dp(c, 12),
                        dp(c, 8));
                line.setBackground(bg(c, i == current
                        ? SahlUI.ACCENT_SOFT : SahlUI.SURFACE, 14));
                line.setClickable(true);
                line.setFocusable(true);
                line.setContentDescription("مقطع "
                        + text(track.get("عنوان")));
                final int idx = i;
                line.setOnClickListener(v -> selectTrack(box, idx));
                line.addView(icon(c, i == current
                        ? "volume_up" : "play_arrow", 20,
                        SahlUI.ACCENT));
                LinearLayout texts = new LinearLayout(c);
                texts.setOrientation(LinearLayout.VERTICAL);
                texts.addView(label(c, text(track.get("عنوان")),
                        14.5f, SahlUI.TEXT, i == current));
                String sub = text(track.get("فنان"));
                long dur = (long) num(track.get("مدة"));
                if (dur > 0) sub = sub.isEmpty()
                        ? String.valueOf(formatDuration(dur))
                        : sub + " · " + formatDuration(dur);
                if (!sub.isEmpty()) texts.addView(label(c, sub, 12f,
                        SahlUI.TEXT_DIM, false));
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginStart(dp(c, 10));
                line.addView(texts, lp);
                list.addView(line, SahlUI.lp(list, 6));
            }
            repeat.setAlpha(Boolean.TRUE.equals(m.get("repeat"))
                    ? 1f : 0.55f);
            shuffle.setAlpha(Boolean.TRUE.equals(m.get("shuffle"))
                    ? 1f : 0.55f);
        });
        redraw(m);
        return box;
    }
    public static Object playlistValue(Object view) {
        return handle(view, "قائمة_تشغيل", "قيمة_قائمة_تشغيل")
                .get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object selectTrack(Object view, Object value) {
        Map<String, Object> m = handle(view, "قائمة_تشغيل",
                "اختر_مقطع");
        long idx = indexOf(titlesOf(
                (List<Map<String, Object>>) m.get("tracks"), "عنوان"),
                value, "مقطع");
        setValue(m, "value", idx);
        return idx;
    }
    @SuppressWarnings("unchecked")
    public static Object nextTrack(Object view) {
        Map<String, Object> m = handle(view, "قائمة_تشغيل",
                "التالي_مقطع");
        int n = ((List<Map<String, Object>>) m.get("tracks")).size();
        long current = (long) num(m.get("value"));
        if (Boolean.TRUE.equals(m.get("shuffle")) && n > 1) {
            long idx = Math.floorMod(current * 7 + 3, n);
            if (idx == current) idx = (idx + 1) % n;
            setValue(m, "value", idx);
            return idx;
        }
        if (current >= n - 1
                && !Boolean.TRUE.equals(m.get("repeat")))
            return current;
        long idx = (current + 1) % n;
        setValue(m, "value", idx);
        return idx;
    }
    @SuppressWarnings("unchecked")
    public static Object prevTrack(Object view) {
        Map<String, Object> m = handle(view, "قائمة_تشغيل",
                "السابق_مقطع");
        int n = ((List<Map<String, Object>>) m.get("tracks")).size();
        long current = (long) num(m.get("value"));
        if (current <= 0 && !Boolean.TRUE.equals(m.get("repeat")))
            return current;
        long idx = Math.floorMod(current - 1, n);
        setValue(m, "value", idx);
        return idx;
    }
    @SuppressWarnings("unchecked")
    public static Object currentTrack(Object view) {
        Map<String, Object> m = handle(view, "قائمة_تشغيل",
                "مقطع_حالي");
        return new LinkedHashMap<>(((List<Map<String, Object>>)
                m.get("tracks")).get((int) num(m.get("value"))));
    }
    public static Object togglePlaylistRepeat(Object view) {
        Map<String, Object> m = handle(view, "قائمة_تشغيل",
                "بدل_تكرار_تشغيل");
        boolean v = !Boolean.TRUE.equals(m.get("repeat"));
        m.put("repeat", v);
        return v;
    }
    public static Object togglePlaylistShuffle(Object view) {
        Map<String, Object> m = handle(view, "قائمة_تشغيل",
                "بدل_خلط_تشغيل");
        boolean v = !Boolean.TRUE.equals(m.get("shuffle"));
        m.put("shuffle", v);
        return v;
    }
    public static Object playlistState(Object view) {
        Map<String, Object> m = handle(view, "قائمة_تشغيل",
                "حالة_تشغيل_قائمة");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("تكرار", Boolean.TRUE.equals(m.get("repeat")));
        out.put("خلط", Boolean.TRUE.equals(m.get("shuffle")));
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object storyViewer(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "عارض_قصص");
        List<Map<String, Object>> items = validateStories(a[0]);
        LinearLayout box = glassCard(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui41", "عارض_قصص");
        m.put("items", items);
        m.put("value", 0L);
        m.put("elapsed", 0.0);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        LinearLayout bars = row(c);
        box.addView(bars, SahlUI.lp(box, 2));
        TextView title = label(c, "", 20f, Color.WHITE, true);
        box.addView(title, SahlUI.lp(box, 16));
        TextView body = label(c, "", 14.5f, 0xE6FFFFFF, false);
        box.addView(body, SahlUI.lp(box, 4));
        LinearLayout r = row(c);
        TextView prev = pill(c, "السابق", false);
        prev.setOnClickListener(v -> prevStory(box));
        TextView next = pill(c, "التالي", true);
        next.setOnClickListener(v -> nextStory(box));
        r.addView(prev, weight());
        LinearLayout.LayoutParams nextLp = weight();
        nextLp.setMarginStart(dp(c, 10));
        r.addView(next, nextLp);
        box.addView(r, SahlUI.lp(box, 16));
        Handler handler = new Handler(Looper.getMainLooper());
        Runnable[] tick = new Runnable[1];
        tick[0] = () -> {
            advanceStories(box, 1);
            redraw(m);
            long idx = (long) num(m.get("value"));
            boolean done = idx >= items.size() - 1
                    && num(m.get("elapsed"))
                    >= num(items.get((int) idx).get("مدة"));
            if (!done && box.isAttachedToWindow())
                handler.postDelayed(tick[0], 1000);
        };
        m.put("__redraw", (Runnable) () -> {
            bars.removeAllViews();
            int current = (int) num(m.get("value"));
            double progress = num(storyProgress(box));
            for (int i = 0; i < items.size(); i++) {
                LinearLayout track = new LinearLayout(c);
                track.setOrientation(LinearLayout.HORIZONTAL);
                track.setBackground(SahlUI.rounded(0x55FFFFFF, 999, c));
                View fill = new View(c);
                float frac = i < current ? 1f
                        : i == current ? (float) progress : 0f;
                fill.setLayoutParams(new LinearLayout.LayoutParams(
                        0, dp(c, 5), Math.max(0.001f, frac)));
                fill.setBackground(SahlUI.rounded(Color.WHITE, 999, c));
                track.addView(fill);
                View rest = new View(c);
                rest.setLayoutParams(new LinearLayout.LayoutParams(
                        0, dp(c, 5), Math.max(0.001f, 1f - frac)));
                track.addView(rest);
                LinearLayout.LayoutParams lp =
                        new LinearLayout.LayoutParams(0,
                                ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
                if (i > 0) lp.setMarginStart(dp(c, 6));
                track.setLayoutParams(lp);
                track.setContentDescription("قصة " + (i + 1));
                bars.addView(track);
            }
            title.setText(text(items.get(current).get("عنوان")));
            body.setText(text(items.get(current).get("نص")));
            body.setVisibility(text(items.get(current).get("نص"))
                    .isEmpty() ? View.GONE : View.VISIBLE);
        });
        box.addOnAttachStateChangeListener(
                new View.OnAttachStateChangeListener() {
                    public void onViewAttachedToWindow(View v) {
                        handler.removeCallbacks(tick[0]);
                        handler.postDelayed(tick[0], 1000);
                    }
                    public void onViewDetachedFromWindow(View v) {
                        handler.removeCallbacks(tick[0]);
                    }
                });
        redraw(m);
        return box;
    }
    public static Object storiesValue(Object view) {
        return handle(view, "عارض_قصص", "قيمة_قصص").get("value");
    }
    @SuppressWarnings("unchecked")
    private static Object storySet(Map<String, Object> m, long idx) {
        int n = ((List<Map<String, Object>>) m.get("items")).size();
        long v = Math.max(0, Math.min(n - 1, idx));
        m.put("elapsed", 0.0);
        setValue(m, "value", v);
        return v;
    }
    public static Object nextStory(Object view) {
        Map<String, Object> m = handle(view, "عارض_قصص", "التالي_قصة");
        return storySet(m, (long) num(m.get("value")) + 1);
    }
    public static Object prevStory(Object view) {
        Map<String, Object> m = handle(view, "عارض_قصص", "السابق_قصة");
        return storySet(m, (long) num(m.get("value")) - 1);
    }
    @SuppressWarnings("unchecked")
    public static Object advanceStories(Object view, Object seconds) {
        Map<String, Object> m = handle(view, "عارض_قصص", "تقدم_قصص");
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        double elapsed = num(m.get("elapsed"))
                + Math.max(0, num(seconds));
        long idx = (long) num(m.get("value"));
        while (elapsed >= num(items.get((int) idx).get("مدة"))) {
            if (idx >= items.size() - 1) {
                elapsed = num(items.get((int) idx).get("مدة"));
                break;
            }
            elapsed -= num(items.get((int) idx).get("مدة"));
            idx++;
            m.put("value", idx);
            m.put("elapsed", elapsed);
            redraw(m);
            fire(m, idx);
        }
        m.put("value", idx);
        m.put("elapsed", elapsed);
        return idx;
    }
    @SuppressWarnings("unchecked")
    public static Object storyProgress(Object view) {
        Map<String, Object> m = handle(view, "عارض_قصص", "تقدم_قصة");
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        double duration = num(items.get(
                (int) num(m.get("value"))).get("مدة"));
        return norm(Math.round(Math.min(1.0,
                num(m.get("elapsed")) / duration) * 10000) / 10000.0);
    }

    // ---------------- زجاج ----------------
    @SuppressWarnings("unchecked")
    public static Object glassWeatherCard(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_طقس_زجاجية");
        LinearLayout box = glassCard(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui41", "بطاقة_طقس_زجاجية");
        m.put("city", text(a[0]));
        m.put("temp", norm(num(a[1])));
        m.put("condition", text(a[2]));
        m.put("hourly", validateHourly(a.length > 3 ? a[3] : null));
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        LinearLayout head = row(c);
        head.addView(icon(c, "cloud", 28, Color.WHITE));
        TextView city = label(c, text(a[0]), 17f, Color.WHITE, true);
        LinearLayout.LayoutParams cityLp = weight();
        cityLp.setMarginStart(dp(c, 10));
        head.addView(city, cityLp);
        box.addView(head, SahlUI.lp(box, 2));
        TextView temp = label(c, "", 44f, Color.WHITE, true);
        box.addView(temp, SahlUI.lp(box, 8));
        TextView condition = label(c, "", 15f, 0xE6FFFFFF, false);
        box.addView(condition, SahlUI.lp(box, 2));
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout hours = row(c);
        scroll.addView(hours);
        box.addView(scroll, SahlUI.lp(box, 14));
        m.put("__redraw", (Runnable) () -> {
            temp.setText(text(m.get("temp")) + "°");
            condition.setText(text(m.get("condition")));
            hours.removeAllViews();
            for (Map<String, Object> h :
                    (List<Map<String, Object>>) m.get("hourly")) {
                LinearLayout cell = new LinearLayout(c);
                cell.setOrientation(LinearLayout.VERTICAL);
                cell.setGravity(Gravity.CENTER_HORIZONTAL);
                cell.setPadding(dp(c, 12), dp(c, 8), dp(c, 12),
                        dp(c, 8));
                cell.setBackground(SahlUI.rounded(0x33FFFFFF, 16, c));
                cell.addView(label(c, text(h.get("وقت")), 12f,
                        0xE6FFFFFF, false));
                cell.addView(label(c, text(h.get("حرارة")) + "°",
                        15f, Color.WHITE, true));
                LinearLayout.LayoutParams lp =
                        new LinearLayout.LayoutParams(
                                ViewGroup.LayoutParams.WRAP_CONTENT,
                                ViewGroup.LayoutParams.WRAP_CONTENT);
                lp.setMarginEnd(dp(c, 8));
                hours.addView(cell, lp);
            }
        });
        redraw(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    public static Object glassWeatherValue(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_طقس_زجاجية",
                "قيمة_طقس_زجاجي");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("مدينة", m.get("city"));
        out.put("حرارة", m.get("temp"));
        out.put("حالة", m.get("condition"));
        out.put("ساعات", copyMaps(
                (List<Map<String, Object>>) m.get("hourly")));
        return out;
    }
    public static Object updateGlassWeather(Object view, Object temp,
                                            Object condition) {
        Map<String, Object> m = handle(view, "بطاقة_طقس_زجاجية",
                "حدث_طقس_زجاجي");
        m.put("temp", norm(num(temp)));
        m.put("condition", text(condition));
        redraw(m);
        Object value = glassWeatherValue(view);
        fire(m, value);
        return value;
    }
    public static Object glassPlayer(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 3, "مشغل_زجاجي");
        long duration = (long) num(a[2]);
        if (duration <= 0) throw new RuntimeException(
                "مشغل_زجاجي المدة بالثواني لازم تكون موجبة");
        LinearLayout box = glassCard(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui41", "مشغل_زجاجي");
        m.put("title", text(a[0]));
        m.put("artist", text(a[1]));
        m.put("duration", duration);
        m.put("value", 0L);
        m.put("state", "موقوف");
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        LinearLayout head = row(c);
        head.addView(icon(c, "volume_up", 30, Color.WHITE));
        LinearLayout texts = new LinearLayout(c);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.addView(label(c, text(a[0]), 17f, Color.WHITE, true));
        texts.addView(label(c, text(a[1]), 13f, 0xE6FFFFFF, false));
        LinearLayout.LayoutParams textsLp = weight();
        textsLp.setMarginStart(dp(c, 12));
        head.addView(texts, textsLp);
        box.addView(head, SahlUI.lp(box, 2));
        SeekBar seek = new SeekBar(c);
        seek.setMax((int) Math.min(Integer.MAX_VALUE, duration));
        seek.setContentDescription("موضع المشغل الزجاجي");
        box.addView(seek, SahlUI.lp(box, 14));
        LinearLayout times = row(c);
        TextView now = label(c, "0:00", 12.5f, 0xE6FFFFFF, false);
        TextView total = label(c, String.valueOf(
                formatDuration(duration)), 12.5f, 0xE6FFFFFF, false);
        total.setGravity(Gravity.END);
        times.addView(now, weight());
        times.addView(total, weight());
        box.addView(times, SahlUI.lp(box, 2));
        TextView toggle = pill(c, "تشغيل", true);
        toggle.setOnClickListener(v -> toggleGlassPlayer(box));
        box.addView(toggle, SahlUI.lp(box, 12));
        Handler handler = new Handler(Looper.getMainLooper());
        Runnable[] tick = new Runnable[1];
        tick[0] = () -> {
            if ("شغال".equals(m.get("state"))) {
                advanceGlassPlayer(box, 1);
                if ("شغال".equals(m.get("state"))
                        && box.isAttachedToWindow())
                    handler.postDelayed(tick[0], 1000);
            }
        };
        m.put("__tick", tick[0]);
        m.put("__handler", handler);
        m.put("__redraw", (Runnable) () -> {
            long pos = (long) num(m.get("value"));
            if (seek.getProgress() != pos) seek.setProgress((int) pos);
            now.setText(String.valueOf(formatDuration(pos)));
            toggle.setText("شغال".equals(m.get("state"))
                    ? "إيقاف مؤقت" : "تشغيل");
        });
        seek.setOnSeekBarChangeListener(
                new SeekBar.OnSeekBarChangeListener() {
                    public void onProgressChanged(SeekBar s, int p,
                                                  boolean fromUser) {
                        if (fromUser) seekGlassPlayer(box, p);
                    }
                    public void onStartTrackingTouch(SeekBar s) {}
                    public void onStopTrackingTouch(SeekBar s) {}
                });
        box.addOnAttachStateChangeListener(
                new View.OnAttachStateChangeListener() {
                    public void onViewAttachedToWindow(View v) {
                        if ("شغال".equals(m.get("state"))) {
                            handler.removeCallbacks(tick[0]);
                            handler.postDelayed(tick[0], 1000);
                        }
                    }
                    public void onViewDetachedFromWindow(View v) {
                        handler.removeCallbacks(tick[0]);
                    }
                });
        redraw(m);
        return box;
    }
    public static Object glassPlayerValue(Object view) {
        return handle(view, "مشغل_زجاجي", "قيمة_مشغل_زجاجي")
                .get("value");
    }
    public static Object glassPlayerState(Object view) {
        return handle(view, "مشغل_زجاجي", "حالة_مشغل_زجاجي")
                .get("state");
    }
    private static Object playerState(Map<String, Object> m,
                                      String state) {
        if (!state.equals(m.get("state"))) {
            m.put("state", state);
            redraw(m);
            fire(m, state);
            Object handler = m.get("__handler");
            Object tick = m.get("__tick");
            if (handler instanceof Handler && tick instanceof Runnable) {
                Handler h = (Handler) handler;
                h.removeCallbacks((Runnable) tick);
                if ("شغال".equals(state))
                    h.postDelayed((Runnable) tick, 1000);
            }
        }
        return state;
    }
    public static Object playGlassPlayer(Object view) {
        Map<String, Object> m = handle(view, "مشغل_زجاجي",
                "شغل_مشغل_زجاجي");
        if ("خلص".equals(m.get("state"))) m.put("value", 0L);
        return playerState(m, "شغال");
    }
    public static Object pauseGlassPlayer(Object view) {
        Map<String, Object> m = handle(view, "مشغل_زجاجي",
                "اوقف_مشغل_زجاجي");
        return "شغال".equals(m.get("state"))
                ? playerState(m, "موقوف") : m.get("state");
    }
    public static Object toggleGlassPlayer(Object view) {
        Map<String, Object> m = handle(view, "مشغل_زجاجي",
                "بدل_مشغل_زجاجي");
        return "شغال".equals(m.get("state"))
                ? pauseGlassPlayer(view) : playGlassPlayer(view);
    }
    public static Object seekGlassPlayer(Object view, Object seconds) {
        Map<String, Object> m = handle(view, "مشغل_زجاجي",
                "عين_موضع_مشغل_زجاجي");
        long v = (long) num(clamp(seconds, 0, num(m.get("duration"))));
        m.put("value", v);
        if (v < num(m.get("duration"))
                && "خلص".equals(m.get("state")))
            m.put("state", "موقوف");
        redraw(m);
        return v;
    }
    public static Object advanceGlassPlayer(Object view,
                                            Object seconds) {
        Map<String, Object> m = handle(view, "مشغل_زجاجي",
                "تقدم_مشغل_زجاجي");
        if ("شغال".equals(m.get("state"))) {
            long v = Math.min((long) num(m.get("duration")),
                    (long) num(m.get("value"))
                            + Math.max(0, (long) num(seconds)));
            m.put("value", v);
            redraw(m);
            if (v >= num(m.get("duration")))
                playerState(m, "خلص");
        }
        return m.get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object glassStatsPanel(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_زجاجية_إحصائيات");
        List<Map<String, Object>> stats = validateGlassStats(a[0]);
        LinearLayout box = glassCard(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui41", "لوحة_زجاجية_إحصائيات");
        m.put("stats", stats);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        LinearLayout grid = new LinearLayout(c);
        grid.setOrientation(LinearLayout.VERTICAL);
        box.addView(grid, SahlUI.lp(box, 2));
        m.put("__redraw", (Runnable) () -> {
            grid.removeAllViews();
            LinearLayout line = row(c);
            int inLine = 0;
            for (Map<String, Object> stat : stats) {
                LinearLayout cell = new LinearLayout(c);
                cell.setOrientation(LinearLayout.VERTICAL);
                cell.setPadding(dp(c, 12), dp(c, 10), dp(c, 12),
                        dp(c, 10));
                cell.setBackground(SahlUI.rounded(0x99FFFFFF, 18, c));
                cell.setContentDescription(text(stat.get("عنوان"))
                        + ": " + text(stat.get("قيمة")));
                cell.addView(icon(c, text(stat.get("أيقونة")), 22,
                        SahlUI.ACCENT));
                cell.addView(label(c, text(stat.get("قيمة")), 20f,
                        SahlUI.TEXT, true));
                cell.addView(label(c, text(stat.get("عنوان")), 12.5f,
                        SahlUI.TEXT_DIM, false));
                LinearLayout.LayoutParams lp = weight();
                if (inLine > 0) lp.setMarginStart(dp(c, 10));
                lp.topMargin = dp(c, 10);
                line.addView(cell, lp);
                if (++inLine >= 3) {
                    grid.addView(line);
                    line = row(c);
                    inLine = 0;
                }
            }
            if (inLine > 0) {
                while (inLine++ < 3) line.addView(new View(c), weight());
                grid.addView(line);
            }
        });
        redraw(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    public static Object glassStatsValue(Object view) {
        return copyMaps((List<Map<String, Object>>)
                handle(view, "لوحة_زجاجية_إحصائيات",
                        "قيمة_لوحة_زجاجية").get("stats"));
    }
    @SuppressWarnings("unchecked")
    public static Object setGlassStat(Object view, Object title,
                                      Object value) {
        Map<String, Object> m = handle(view, "لوحة_زجاجية_إحصائيات",
                "عين_إحصائية_زجاجية");
        List<Map<String, Object>> stats =
                (List<Map<String, Object>>) m.get("stats");
        int idx = indexOf(titlesOf(stats, "عنوان"), title, "إحصائية");
        Object old = stats.get(idx).get("قيمة");
        if (old == null ? value != null : !old.equals(value)) {
            stats.get(idx).put("قيمة", value);
            redraw(m);
            fire(m, glassStatsValue(view));
        }
        return glassStatsValue(view);
    }
    public static Object android41Components() {
        return new ArrayList<>(Arrays.asList(
                "رسم_أعمدة_مكدسة", "رسم_خطوط_متعددة", "رسم_قمع",
                "رسم_خريطة_حرارة", "منتقي_مدة", "منتقي_شهر_سنة",
                "حقل_هاتف", "حقل_عملة", "حقل_وسوم", "خطوات_نموذج",
                "معرض_وسائط", "قائمة_تشغيل", "عارض_قصص",
                "بطاقة_طقس_زجاجية", "مشغل_زجاجي",
                "لوحة_زجاجية_إحصائيات"));
    }
}
