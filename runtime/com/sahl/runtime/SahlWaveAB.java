package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;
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
 * موجة AB — أندرويد وتصميم: أعمدة متجاورة ودوائر متداخلة
 * وساعة يومية ومنحنى تعلم (Canvas)، منتقيات مستوى لغة
 * ووحدة قياس وحجم صورة ونمط تنبيه، حقلا رمز بريدي ورقم
 * فاتورة، وبطاقات ولوحات زجاجية (عقار/وظيفة/مخزون/سداد/
 * قراءة/لياقة/طقس مفصل/تسوق/ميزانية/اشتراك).
 * نفس دلالات wave_ab_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش خدمة عقارات ولا
 * توظيف ولا دفع ولا أرصاد ولا متجر ولا بنك؛ نمط التنبيه
 * قيمة معلنة، وحجم الصورة أبعاد معلنة مش تصغير فعلي؛
 * الزجاج تدرج شفاف بلمعة وحدود، والضبابية الحقيقية في
 * زجاج_سائل (موجة 13) على API 31+.
 */
public final class SahlWaveAB {
    private SahlWaveAB() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};
    private static final String[][] LEVELS = {
        {"A1", "مبتدئ", "10"}, {"A2", "أساسي", "25"},
        {"B1", "متوسط", "45"}, {"B2", "فوق متوسط", "65"},
        {"C1", "متقدم", "85"}, {"C2", "إتقان", "100"}};
    private static final String[] UNIT_NAMES = {
        "مليمتر", "سنتيمتر", "متر", "كيلومتر", "بوصة", "قدم", "ميل"};
    private static final double[] UNIT_FACTORS = {
        0.001, 0.01, 1.0, 1000.0, 0.0254, 0.3048, 1609.344};
    private static final String[][] IMAGE_SIZES = {
        {"صغير", "640", "480"}, {"متوسط", "1280", "960"},
        {"كبير", "1920", "1440"}, {"أصلي", "0", "0"}};
    private static final String[] ALERT_NAMES = {"هادي", "عادي", "قوي"};
    private static final long[][] ALERT_PATTERNS = {
        {0, 40}, {0, 80, 60, 80}, {0, 160, 80, 160, 80, 220}};

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static String text(Object v) { return SahlRT.text(v); }
    private static double num(Object v) {
        if (v instanceof Number) return SahlRT.num(v);
        try {
            return Double.parseDouble(arabicDigits(text(v).trim()));
        } catch (Exception e) { return 0; }
    }
    private static String arabicDigits(String s) {
        StringBuilder sb = new StringBuilder();
        for (char ch : s.toCharArray()) {
            if (ch >= '٠' && ch <= '٩') sb.append((char) ('0' + ch - '٠'));
            else if (ch >= '۰' && ch <= '۹')
                sb.append((char) ('0' + ch - '۰'));
            else sb.append(ch);
        }
        return sb.toString();
    }
    private static Object norm(double v) {
        return v == Math.floor(v) && Math.abs(v) < 9e15
                ? (Object) (long) v : (Object) v;
    }
    private static Object round1(double v) {
        return norm(Math.floor(v * 10 + 0.5) / 10);
    }
    private static Object round2(double v) {
        return norm(Math.floor(v * 100 + 0.5) / 100);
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
            if (kind.equals(m.get("__uiAB"))) return m;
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
    private static LinearLayout card(ViewGroup parent, boolean glass,
                                     String kind, String iconName,
                                     String title) {
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        if (glass) {
            GradientDrawable g = new GradientDrawable(
                    GradientDrawable.Orientation.TL_BR,
                    new int[]{0xD9E3EFE9, 0xCCFFFFFF, 0xD9E3EFE9});
            g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
            g.setStroke(dp(c, 1), 0xAA256B57);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__uiAB", kind);
        LinearLayout head = row(c);
        head.addView(icon(c, iconName, 20, SahlUI.ACCENT));
        TextView t = label(c, title, 15f, SahlUI.TEXT, true);
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 8));
        head.addView(t, lp);
        box.addView(head, SahlUI.lp(box, 2));
        LinearLayout content = new LinearLayout(c);
        content.setOrientation(LinearLayout.VERTICAL);
        box.addView(content, SahlUI.lp(box, 4));
        m.put("__content", content);
        return box;
    }
    private static LinearLayout content(Map<String, Object> m) {
        return (LinearLayout) m.get("__content");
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
        b.setPadding(dp(c, 14), dp(c, 8), dp(c, 14), dp(c, 8));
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
    private static List<Map<String, Object>> copyMaps(
            List<Map<String, Object>> items) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> m : items) {
            Map<String, Object> copy = new LinkedHashMap<>();
            for (Map.Entry<String, Object> e : m.entrySet()) {
                Object v = e.getValue();
                copy.put(e.getKey(),
                        v instanceof List
                                ? new ArrayList<>((List<?>) v) : v);
            }
            out.add(copy);
        }
        return out;
    }
    private static void progress(LinearLayout box, double fraction,
                                 int color) {
        Context c = box.getContext();
        LinearLayout track = new LinearLayout(c);
        track.setOrientation(LinearLayout.HORIZONTAL);
        track.setBackground(bg(c, SahlUI.SURFACE_HIGH, 999));
        View fill = new View(c);
        fill.setBackground(SahlUI.rounded(color, 999, c));
        double f = Math.max(0, Math.min(1, fraction));
        track.addView(fill, new LinearLayout.LayoutParams(
                0, dp(c, 10), (float) Math.max(0.001, f)));
        View rest = new View(c);
        track.addView(rest, new LinearLayout.LayoutParams(
                0, dp(c, 10), (float) Math.max(0.001, 1 - f)));
        box.addView(track, SahlUI.lp(box, 6));
    }
    private static void infoLine(LinearLayout box, String s) {
        box.addView(label(box.getContext(), s, 13.5f,
                SahlUI.TEXT_DIM, false), SahlUI.lp(box, 2));
    }
    private static void actionButton(LinearLayout box, String s,
                                     boolean primary, Runnable action) {
        TextView b = pill(box.getContext(), s, primary);
        b.setOnClickListener(v -> action.run());
        LinearLayout r = row(box.getContext());
        r.addView(b, weight());
        box.addView(r, SahlUI.lp(box, 6));
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object groupedTotals(Object groups) {
        List<Object> out = new ArrayList<>();
        List<Object> raw = listOf(groups);
        if (raw == null) return out;
        for (Object item : raw) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            List<Object> vals = null;
            if (m != null) vals = listOf(getAny(m, "قيم", "values"));
            else if (pair != null && pair.size() >= 2)
                vals = listOf(pair.get(1));
            double total = 0;
            if (vals != null) for (Object v : vals) total += num(v);
            out.add(norm(total));
        }
        return out;
    }
    public static Object vennSummary(Object a, Object b, Object overlap) {
        double va = Math.max(0, num(a));
        double vb = Math.max(0, num(b));
        double ov = Math.max(0, Math.min(Math.min(va, vb), num(overlap)));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("أ", norm(va));
        out.put("ب", norm(vb));
        out.put("تقاطع", norm(ov));
        out.put("اتحاد", norm(va + vb - ov));
        out.put("أ_فقط", norm(va - ov));
        out.put("ب_فقط", norm(vb - ov));
        return out;
    }
    public static Object peakHour(Object values) {
        List<Object> raw = listOf(values);
        if (raw == null || raw.size() != 24) return -1L;
        int best = 0;
        for (int i = 1; i < 24; i++)
            if (num(raw.get(i)) > num(raw.get(best))) best = i;
        return (long) best;
    }
    public static Object learningGain(Object values) {
        List<Object> raw = listOf(values);
        if (raw == null || raw.size() < 2) return 0L;
        double first = num(raw.get(0));
        double last = num(raw.get(raw.size() - 1));
        if (first == 0) return 0L;
        return round1((last - first) / Math.abs(first) * 100);
    }
    public static Object languageLevelScore(Object level) {
        String wanted = text(level).trim().toUpperCase();
        for (String[] row : LEVELS)
            if (row[0].equals(wanted)) return Long.parseLong(row[2]);
        return -1L;
    }
    private static Double unitFactor(Object unit) {
        String wanted = text(unit).trim();
        for (int i = 0; i < UNIT_NAMES.length; i++)
            if (UNIT_NAMES[i].equals(wanted)) return UNIT_FACTORS[i];
        return null;
    }
    public static Object convertUnit(Object value, Object from,
                                     Object to) {
        Double src = unitFactor(from);
        Double dst = unitFactor(to);
        if (src == null || dst == null) return -1L;
        return round2(num(value) * src / dst);
    }
    public static Object normalizePostal(Object value) {
        String t = arabicDigits(text(value).trim())
                .replaceAll("[\\s-]", "");
        return t.matches("\\d{5}") ? t : "";
    }
    public static Object isValidPostal(Object value) {
        return !text(normalizePostal(value)).isEmpty();
    }
    public static Object normalizeInvoice(Object value) {
        String t = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s_]+", "-");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("INV-(\\d{4})-(\\d{1,6})").matcher(t);
        if (!m.matches()) return "";
        return String.format("INV-%s-%03d", m.group(1),
                Integer.parseInt(m.group(2)));
    }
    public static Object isValidInvoice(Object value) {
        return !text(normalizeInvoice(value)).isEmpty();
    }
    public static Object imageSizeDims(Object size) {
        String wanted = text(size).trim();
        Map<String, Object> out = new LinkedHashMap<>();
        for (String[] row : IMAGE_SIZES) {
            if (row[0].equals(wanted)) {
                out.put("اسم", row[0]);
                out.put("عرض", Long.parseLong(row[1]));
                out.put("ارتفاع", Long.parseLong(row[2]));
                return out;
            }
        }
        out.put("اسم", "");
        out.put("عرض", 0L);
        out.put("ارتفاع", 0L);
        return out;
    }
    public static Object alertPattern(Object style) {
        String wanted = text(style).trim();
        List<Object> out = new ArrayList<>();
        for (int i = 0; i < ALERT_NAMES.length; i++) {
            if (ALERT_NAMES[i].equals(wanted)) {
                for (long v : ALERT_PATTERNS[i]) out.add(v);
                return out;
            }
        }
        return out;
    }
    public static Object pricePerMeter(Object price, Object area) {
        if (num(area) <= 0) return 0L;
        return round2(num(price) / num(area));
    }
    public static Object monthlyInstallment(Object total, Object months) {
        if ((int) num(months) <= 0) return 0L;
        return round2(num(total) / (int) num(months));
    }
    public static Object readingPercent(Object read, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total), num(read)))
                / num(total) * 100);
    }
    public static Object fitnessTotal(Object values) {
        List<Object> raw = listOf(values);
        if (raw == null) return 0L;
        double total = 0;
        for (Object v : raw) total += Math.max(0, num(v));
        return norm(total);
    }
    public static Object weatherCategory(Object temp, Object humidity,
                                         Object wind) {
        double t = num(temp), h = num(humidity), w = num(wind);
        String base = t >= 35 ? "حار" : t >= 27 ? "دافئ"
                : t >= 18 ? "معتدل" : "بارد";
        List<String> notes = new ArrayList<>();
        if (h >= 70) notes.add("رطب");
        if (w >= 30) notes.add("رياح قوية");
        return notes.isEmpty() ? base
                : base + "، " + String.join(" و", notes);
    }
    public static Object shoppingTotal(Object items) {
        List<Object> raw = listOf(items);
        double total = 0;
        if (raw != null) {
            for (Object item : raw) {
                Map<String, Object> m = mapOf(item);
                if (m != null) {
                    Object qty = getAny(m, "كمية", "qty");
                    total += num(qty == null ? 1 : qty)
                            * num(getAny(m, "سعر", "price"));
                }
            }
        }
        return round2(total);
    }
    public static Object budgetRemaining(Object budget, Object spent) {
        return round2(num(budget) - num(spent));
    }
    public static Object subscriptionDays(Object total, Object used) {
        return (long) Math.max(0, (int) num(total) - (int) num(used));
    }
    public static Object androidAbComponents() {
        return new ArrayList<>(Arrays.asList(
                "رسم_أعمدة_متجاورة", "رسم_دوائر_متداخلة",
                "رسم_ساعة_يومية", "رسم_منحنى_تعلم",
                "منتقي_مستوى_لغة", "منتقي_وحدة_قياس",
                "حقل_رمز_بريدي", "حقل_رقم_فاتورة",
                "منتقي_حجم_صورة", "منتقي_نمط_تنبيه",
                "بطاقة_عقار_زجاجية", "بطاقة_وظيفة_زجاجية",
                "لوحة_مخزون_هادية", "مخطط_سداد_هادي",
                "متتبع_قراءة_هادي", "لوحة_أسبوع_لياقة",
                "بطاقة_طقس_مفصلة", "قائمة_تسوق_زجاجية",
                "لوحة_ميزانية_شهرية", "بطاقة_اشتراك_خدمة"));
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
    private static List<Map<String, Object>> validateGrouped(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        int width = -1;
        double grand = 0;
        for (Object item : items(v, 2, 8, "رسم_أعمدة_متجاورة")) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            String title;
            List<Object> vals;
            if (m != null) {
                title = text(getAny(m, "عنوان", "title"));
                vals = listOf(getAny(m, "قيم", "values"));
            } else if (pair != null && pair.size() >= 2) {
                title = text(pair.get(0));
                vals = listOf(pair.get(1));
            } else throw new RuntimeException(
                    "عنصر رسم_أعمدة_متجاورة لازم {عنوان، قيم}");
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "مجموعة أعمدة من غير عنوان أو عنوانها مكرر");
            if (vals == null || vals.size() < 2 || vals.size() > 4)
                throw new RuntimeException(
                        "كل مجموعة أعمدة لازم 2..4 قيم");
            if (width < 0) width = vals.size();
            else if (vals.size() != width)
                throw new RuntimeException(
                        "كل مجموعات الأعمدة لازم نفس عدد القيم");
            List<Object> numbers = new ArrayList<>();
            double total = 0, top = 0;
            for (Object x : vals) {
                double n = num(x);
                if (n < 0) throw new RuntimeException(
                        "قيم الأعمدة ماينفعش تكون سالبة");
                numbers.add(norm(n));
                total += n;
                top = Math.max(top, n);
            }
            grand += total;
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("قيم", numbers);
            o.put("مجموع", norm(total));
            o.put("أعلى", norm(top));
            out.add(o);
        }
        if (grand <= 0) throw new RuntimeException(
                "رسم_أعمدة_متجاورة مجموع قيمه لازم يكون موجباً");
        return out;
    }
    private static List<Map<String, Object>> validateHourly(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<Object> raw = items(v, 24, 24, "رسم_ساعة_يومية");
        for (int i = 0; i < 24; i++) {
            double n = num(raw.get(i));
            if (n < 0) throw new RuntimeException(
                    "قيم الساعة اليومية ماينفعش تكون سالبة");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("ساعة", (long) i);
            o.put("قيمة", norm(n));
            out.add(o);
        }
        return out;
    }
    private static Map<String, Object> validateLearning(Object v) {
        List<Object> raw = items(v, 3, 30, "رسم_منحنى_تعلم");
        List<Object> vals = new ArrayList<>();
        double total = 0, top = 0;
        for (Object x : raw) {
            double n = num(x);
            if (n < 0 || n > 100) throw new RuntimeException(
                    "قيم منحنى التعلم لازم 0..100");
            vals.add(norm(n));
            total += n;
            top = Math.max(top, n);
        }
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("قيم", vals);
        out.put("أول", vals.get(0));
        out.put("آخر", vals.get(vals.size() - 1));
        out.put("تحسن_نسبة", learningGain(vals));
        out.put("متوسط", round1(total / vals.size()));
        out.put("أعلى", norm(top));
        return out;
    }
    private static List<Map<String, Object>> namedItems(
            Object value, int lo, int hi, String label) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (Object item : items(value, lo, hi, label)) {
            Map<String, Object> m = mapOf(item);
            String name = m != null
                    ? text(m.containsKey("اسم") ? m.get("اسم")
                            : m.containsKey("name") ? m.get("name")
                            : getAny(m, "عنوان", "title"))
                    : text(item);
            if (name.isEmpty() || names.contains(name))
                throw new RuntimeException("عنصر " + label
                        + " من غير اسم أو اسمه مكرر");
            names.add(name);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", name);
            o.put("__raw", m);
            out.add(o);
        }
        return out;
    }
    private static Object rawField(Map<String, Object> item,
                                   String ar, String en,
                                   Object fallback) {
        Map<String, Object> raw = mapOf(item.get("__raw"));
        if (raw == null) return fallback;
        Object v = getAny(raw, ar, en);
        return v == null ? fallback : v;
    }
    private static List<Map<String, Object>> validateInventory(
            Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> item
                : namedItems(v, 1, 30, "لوحة_مخزون_هادية")) {
            int stock = (int) num(rawField(item, "مخزون", "stock", 0));
            int min = (int) num(rawField(item, "حد_أدنى", "min", 0));
            if (stock < 0 || min < 0) throw new RuntimeException(
                    "مخزون أو حد أدنى ماينفعش يكون سالباً");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", item.get("اسم"));
            o.put("مخزون", (long) stock);
            o.put("حد_أدنى", (long) min);
            o.put("منخفض", stock <= min);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateShopping(
            Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> item
                : namedItems(v, 1, 40, "قائمة_تسوق_زجاجية")) {
            double qty = num(rawField(item, "كمية", "qty", 1));
            double price = num(rawField(item, "سعر", "price", 0));
            Object done = rawField(item, "تم", "done", false);
            if (qty <= 0) throw new RuntimeException(
                    "كمية التسوق لازم تكون موجبة");
            if (price < 0) throw new RuntimeException(
                    "سعر التسوق ماينفعش يكون سالباً");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", item.get("اسم"));
            o.put("كمية", norm(qty));
            o.put("سعر", norm(price));
            o.put("تم", Boolean.TRUE.equals(done));
            o.put("إجمالي", round2(qty * price));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateBudget(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> item
                : namedItems(v, 1, 20, "لوحة_ميزانية_شهرية")) {
            double budget = num(rawField(item, "ميزانية", "budget", 0));
            double spent = num(rawField(item, "مصروف", "spent", 0));
            if (budget < 0 || spent < 0) throw new RuntimeException(
                    "ميزانية أو مصروف ماينفعش يكون سالباً");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", item.get("اسم"));
            o.put("ميزانية", norm(budget));
            o.put("مصروف", norm(spent));
            o.put("متبقي", budgetRemaining(budget, spent));
            o.put("متجاوز", spent > budget);
            out.add(o);
        }
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private interface ChartDraw {
        void draw(Canvas canvas, int w, int h, Context c);
    }
    private static View chartView(Context c, ChartDraw draw) {
        View v = new View(c) {
            @Override protected void onDraw(Canvas canvas) {
                super.onDraw(canvas);
                draw.draw(canvas, getWidth(), getHeight(), c);
            }
        };
        v.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 190)));
        return v;
    }
    private static Paint paint(int color, float width) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(color);
        p.setStrokeWidth(width);
        return p;
    }
    private static void drawText(Canvas canvas, Context c, String s,
                                 float x, float y, int color,
                                 boolean center) {
        Paint p = paint(color, 1);
        p.setTextSize(dp(c, 11));
        p.setTypeface(SahlUI.font(false));
        p.setTextAlign(center ? Paint.Align.CENTER : Paint.Align.LEFT);
        canvas.drawText(s, x, y, p);
    }

    public static Object groupedBarChart(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_أعمدة_متجاورة");
        LinearLayout box = card(parent, false, "رسم_أعمدة_متجاورة",
                "apps", "أعمدة متجاورة");
        Map<String, Object> m = state(box);
        m.put("value", validateGrouped(a[0]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> groups =
                    (List<Map<String, Object>>) m.get("value");
            content.addView(chartView(box.getContext(),
                    (canvas, w, h, c) -> {
                double max = 0;
                for (Map<String, Object> g : groups)
                    max = Math.max(max, num(g.get("أعلى")));
                float base = h - dp(c, 28);
                float top = dp(c, 12);
                canvas.drawLine(dp(c, 8), base, w - dp(c, 8), base,
                        paint(SahlUI.OUTLINE, dp(c, 1)));
                float slot = (w - dp(c, 16)) / groups.size();
                for (int i = 0; i < groups.size(); i++) {
                    List<Object> vals =
                            listOf(groups.get(i).get("قيم"));
                    float bw = slot * 0.72f / vals.size();
                    float x0 = dp(c, 8) + i * slot + slot * 0.14f;
                    for (int j = 0; j < vals.size(); j++) {
                        float bh = max <= 0 ? 0 : (float) (num(
                                vals.get(j)) / max * (base - top));
                        Paint p = paint(PALETTE[j % PALETTE.length], 1);
                        canvas.drawRoundRect(new RectF(
                                x0 + j * bw + 1, base - bh,
                                x0 + (j + 1) * bw - 1, base),
                                dp(c, 4), dp(c, 4), p);
                    }
                    drawText(canvas, c,
                            text(groups.get(i).get("عنوان")),
                            dp(c, 8) + i * slot + slot / 2,
                            h - dp(c, 8), SahlUI.TEXT_DIM, true);
                }
            }));
            Map<String, Object> topGroup = groups.get(0);
            for (Map<String, Object> g : groups)
                if (num(g.get("مجموع")) > num(topGroup.get("مجموع")))
                    topGroup = g;
            infoLine(content, "أعلى مجموعة: "
                    + text(topGroup.get("عنوان")) + " ("
                    + text(topGroup.get("مجموع")) + ")");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> groupedOf(Object view,
                                                       String name) {
        return (List<Map<String, Object>>) handle(
                view, "رسم_أعمدة_متجاورة", name).get("value");
    }
    public static Object groupedBarsValue(Object view) {
        return copyMaps(groupedOf(view, "قيمة_أعمدة_متجاورة"));
    }
    public static Object updateGroupedBars(Object view, Object groups) {
        Map<String, Object> m = handle(view, "رسم_أعمدة_متجاورة",
                "حدث_أعمدة_متجاورة");
        m.put("value", validateGrouped(groups));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(
                groupedOf(view, "حدث_أعمدة_متجاورة"));
        fire(m, out);
        return out;
    }
    public static Object groupedBarsTop(Object view) {
        Map<String, Object> top = null;
        for (Map<String, Object> g
                : groupedOf(view, "أعلى_مجموعة_أعمدة"))
            if (top == null
                    || num(g.get("مجموع")) > num(top.get("مجموع")))
                top = g;
        return new LinkedHashMap<>(top);
    }

    private static double[] parseVenn(Object a, Object b, Object ov) {
        double va = num(a), vb = num(b), vo = num(ov);
        if (va < 0 || vb < 0 || vo < 0 || vo > Math.min(va, vb))
            throw new RuntimeException(
                    "رسم_دوائر_متداخلة التقاطع لازم بين صفر وأصغر دائرة");
        return new double[]{va, vb, vo};
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> vennValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("أ_عنوان", m.get("a_title"));
        out.put("ب_عنوان", m.get("b_title"));
        out.putAll((Map<String, Object>) vennSummary(
                m.get("a"), m.get("b"), m.get("overlap")));
        return out;
    }
    public static Object vennChart(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 5, 5, "رسم_دوائر_متداخلة");
        double[] vals = parseVenn(a[1], a[3], a[4]);
        LinearLayout box = card(parent, false, "رسم_دوائر_متداخلة",
                "apps", text(a[0]) + " و" + text(a[2]));
        Map<String, Object> m = state(box);
        m.put("a_title", text(a[0]));
        m.put("b_title", text(a[2]));
        m.put("a", norm(vals[0]));
        m.put("b", norm(vals[1]));
        m.put("overlap", norm(vals[2]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            content.addView(chartView(box.getContext(),
                    (canvas, w, h, c) -> {
                float r = Math.min(w, h) * 0.30f;
                float cy = h / 2f - dp(c, 8);
                Paint pa = paint(0x99256B57, 1);
                Paint pb = paint(0x992C6E7F, 1);
                canvas.drawCircle(w / 2f - r * 0.55f, cy, r, pa);
                canvas.drawCircle(w / 2f + r * 0.55f, cy, r, pb);
                drawText(canvas, c, text(m.get("a")),
                        w / 2f - r * 0.95f, cy, 0xFFFFFFFF, true);
                drawText(canvas, c, text(m.get("overlap")),
                        w / 2f, cy, 0xFFFFFFFF, true);
                drawText(canvas, c, text(m.get("b")),
                        w / 2f + r * 0.95f, cy, 0xFFFFFFFF, true);
                drawText(canvas, c, text(m.get("a_title")),
                        w / 2f - r * 0.8f, h - dp(c, 8),
                        SahlUI.TEXT_DIM, true);
                drawText(canvas, c, text(m.get("b_title")),
                        w / 2f + r * 0.8f, h - dp(c, 8),
                        SahlUI.TEXT_DIM, true);
            }));
            infoLine(content, "الاتحاد: "
                    + text(vennValueOf(m).get("اتحاد")));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object vennValue(Object view) {
        return vennValueOf(handle(view, "رسم_دوائر_متداخلة",
                "قيمة_دوائر_متداخلة"));
    }
    public static Object updateVenn(Object view, Object a, Object b,
                                    Object overlap) {
        Map<String, Object> m = handle(view, "رسم_دوائر_متداخلة",
                "حدث_دوائر_متداخلة");
        double[] vals = parseVenn(a, b, overlap);
        m.put("a", norm(vals[0]));
        m.put("b", norm(vals[1]));
        m.put("overlap", norm(vals[2]));
        redraw(m);
        Map<String, Object> out = vennValueOf(m);
        fire(m, out);
        return out;
    }

    public static Object hourlyChart(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_ساعة_يومية");
        LinearLayout box = card(parent, false, "رسم_ساعة_يومية",
                "schedule", "نشاط اليوم بالساعة");
        Map<String, Object> m = state(box);
        m.put("value", validateHourly(a[0]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> hours =
                    (List<Map<String, Object>>) m.get("value");
            content.addView(chartView(box.getContext(),
                    (canvas, w, h, c) -> {
                double max = 0;
                for (Map<String, Object> x : hours)
                    max = Math.max(max, num(x.get("قيمة")));
                float base = h - dp(c, 28);
                float top = dp(c, 12);
                float slot = (w - dp(c, 16)) / 24f;
                for (int i = 0; i < 24; i++) {
                    float bh = max <= 0 ? 0 : (float) (num(
                            hours.get(i).get("قيمة")) / max
                            * (base - top));
                    canvas.drawRoundRect(new RectF(
                            dp(c, 8) + i * slot + 1, base - bh,
                            dp(c, 8) + (i + 1) * slot - 1, base),
                            dp(c, 3), dp(c, 3),
                            paint(PALETTE[i % 3], 1));
                    if (i % 6 == 0)
                        drawText(canvas, c, String.valueOf(i),
                                dp(c, 8) + i * slot + slot / 2,
                                h - dp(c, 8), SahlUI.TEXT_DIM, true);
                }
            }));
            List<Object> vals = new ArrayList<>();
            for (Map<String, Object> x : hours) vals.add(x.get("قيمة"));
            infoLine(content, "ساعة القمة: " + text(peakHour(vals))
                    + ":00");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> hourlyOf(Object view,
                                                      String name) {
        return (List<Map<String, Object>>) handle(
                view, "رسم_ساعة_يومية", name).get("value");
    }
    public static Object hourlyValue(Object view) {
        return copyMaps(hourlyOf(view, "قيمة_ساعة_يومية"));
    }
    public static Object updateHourly(Object view, Object values) {
        Map<String, Object> m = handle(view, "رسم_ساعة_يومية",
                "حدث_ساعة_يومية");
        m.put("value", validateHourly(values));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(
                hourlyOf(view, "حدث_ساعة_يومية"));
        fire(m, out);
        return out;
    }
    public static Object hourlyPeak(Object view) {
        List<Object> vals = new ArrayList<>();
        for (Map<String, Object> x : hourlyOf(view, "ساعة_قمة_يومية"))
            vals.add(x.get("قيمة"));
        return peakHour(vals);
    }

    public static Object learningCurve(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_منحنى_تعلم");
        LinearLayout box = card(parent, false, "رسم_منحنى_تعلم",
                "auto_awesome", "منحنى التعلم");
        Map<String, Object> m = state(box);
        m.put("value", validateLearning(a[0]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            Map<String, Object> value =
                    (Map<String, Object>) m.get("value");
            List<Object> vals = listOf(value.get("قيم"));
            content.addView(chartView(box.getContext(),
                    (canvas, w, h, c) -> {
                float left = dp(c, 14), right = w - dp(c, 14);
                float base = h - dp(c, 24), top = dp(c, 14);
                canvas.drawLine(left, base, right, base,
                        paint(SahlUI.OUTLINE, dp(c, 1)));
                Paint line = paint(PALETTE[0], dp(c, 3));
                line.setStyle(Paint.Style.STROKE);
                line.setStrokeCap(Paint.Cap.ROUND);
                float px = 0, py = 0;
                for (int i = 0; i < vals.size(); i++) {
                    float x = vals.size() == 1 ? left
                            : left + (right - left) * i
                                    / (vals.size() - 1);
                    float y = base - (float) (num(vals.get(i)) / 100
                            * (base - top));
                    if (i > 0) canvas.drawLine(px, py, x, y, line);
                    canvas.drawCircle(x, y, dp(c, 4),
                            paint(PALETTE[2], 1));
                    px = x;
                    py = y;
                }
                drawText(canvas, c, text(value.get("أول")) + "%",
                        left, h - dp(c, 6), SahlUI.TEXT_DIM, true);
                drawText(canvas, c, text(value.get("آخر")) + "%",
                        right, h - dp(c, 6), SahlUI.TEXT_DIM, true);
            }));
            infoLine(content, "التحسن: " + text(value.get("تحسن_نسبة"))
                    + "% — المتوسط " + text(value.get("متوسط")) + "%");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> learningOf(Object view,
                                                  String name) {
        Map<String, Object> value = (Map<String, Object>) handle(
                view, "رسم_منحنى_تعلم", name).get("value");
        Map<String, Object> out = new LinkedHashMap<>(value);
        out.put("قيم", new ArrayList<>(listOf(value.get("قيم"))));
        return out;
    }
    public static Object learningValue(Object view) {
        return learningOf(view, "قيمة_منحنى_تعلم");
    }
    public static Object updateLearning(Object view, Object values) {
        Map<String, Object> m = handle(view, "رسم_منحنى_تعلم",
                "حدث_منحنى_تعلم");
        m.put("value", validateLearning(values));
        redraw(m);
        Map<String, Object> out = learningOf(view, "حدث_منحنى_تعلم");
        fire(m, out);
        return out;
    }
    public static Object learningGainOf(Object view) {
        return learningOf(view, "تحسن_منحنى_تعلم").get("تحسن_نسبة");
    }

    // ---------------- منتقيات وحقول ----------------
    private interface Normalizer {
        String normalize(Object value);
    }
    private static Object optionPicker(ViewGroup parent, Object[] args,
                                       String kind, String iconName,
                                       List<String> options,
                                       String fallback,
                                       Normalizer normalizer) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, kind);
        String value = a.length > 1 ? normalizer.normalize(a[1])
                : fallback;
        if (value == null) throw new RuntimeException(
                kind + " اختيار مش معروف «" + text(a[1]) + "»");
        LinearLayout box = card(parent, false, kind, iconName,
                text(a[0]));
        Map<String, Object> m = state(box);
        m.put("title", text(a[0]));
        m.put("options", options);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            for (int i = 0; i < options.size(); i += 3) {
                LinearLayout r = row(c);
                for (int j = i; j < Math.min(i + 3, options.size());
                        j++) {
                    String option = options.get(j);
                    TextView pill = pill(c, option,
                            option.equals(m.get("value")));
                    LinearLayout.LayoutParams lp = weight();
                    lp.setMarginEnd(dp(c, 6));
                    pill.setOnClickListener(v ->
                            setValue(m, "value", option));
                    r.addView(pill, lp);
                }
                content.addView(r, SahlUI.lp(content, 4));
            }
            infoLine(content, "المختار: " + text(m.get("value")));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    private static Object setOption(Object view, String kind,
                                    String name, Object value,
                                    Normalizer normalizer) {
        Map<String, Object> m = handle(view, kind, name);
        String normalized = normalizer.normalize(value);
        if (normalized == null) throw new RuntimeException(
                name + " اختيار مش معروف «" + text(value) + "»");
        setValue(m, "value", normalized);
        return m.get("value");
    }
    private static String normLevel(Object v) {
        String code = text(v).trim().toUpperCase();
        return num(languageLevelScore(code)) >= 0 ? code : null;
    }
    private static String normUnit(Object v) {
        String name = text(v).trim();
        return unitFactor(name) != null ? name : null;
    }
    private static String normImage(Object v) {
        String name = text(v).trim();
        @SuppressWarnings("unchecked")
        Map<String, Object> dims =
                (Map<String, Object>) imageSizeDims(name);
        return text(dims.get("اسم")).isEmpty() ? null : name;
    }
    private static String normAlert(Object v) {
        String name = text(v).trim();
        return listOf(alertPattern(name)).isEmpty() ? null : name;
    }

    public static Object languageLevelPicker(ViewGroup parent,
                                             Object... args) {
        List<String> options = new ArrayList<>();
        for (String[] row : LEVELS) options.add(row[0]);
        return optionPicker(parent, args, "منتقي_مستوى_لغة",
                "language", options, "B1", SahlWaveAB::normLevel);
    }
    public static Object languageLevelValue(Object view) {
        return handle(view, "منتقي_مستوى_لغة",
                "قيمة_مستوى_لغة").get("value");
    }
    public static Object setLanguageLevel(Object view, Object value) {
        return setOption(view, "منتقي_مستوى_لغة", "عين_مستوى_لغة",
                value, SahlWaveAB::normLevel);
    }
    public static Object languageLevelPoints(Object view) {
        return languageLevelScore(languageLevelValue(view));
    }

    public static Object unitPicker(ViewGroup parent, Object... args) {
        return optionPicker(parent, args, "منتقي_وحدة_قياس",
                "tune", Arrays.asList(UNIT_NAMES), "متر",
                SahlWaveAB::normUnit);
    }
    public static Object unitPickerValue(Object view) {
        return handle(view, "منتقي_وحدة_قياس",
                "قيمة_وحدة_قياس").get("value");
    }
    public static Object setUnitPicker(Object view, Object value) {
        return setOption(view, "منتقي_وحدة_قياس", "عين_وحدة_قياس",
                value, SahlWaveAB::normUnit);
    }
    public static Object convertFromUnitPicker(Object view,
                                               Object value,
                                               Object to) {
        return convertUnit(value, unitPickerValue(view), to);
    }

    private static Object textField(ViewGroup parent, Object[] args,
                                    String kind, String iconName,
                                    String fallback,
                                    Normalizer normalizer,
                                    int inputType) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, kind);
        Object raw = a.length > 1 ? a[1] : fallback;
        String value = normalizer.normalize(raw);
        if (value == null || value.isEmpty())
            throw new RuntimeException(
                    kind + " قيمة مش صالحة «" + text(raw) + "»");
        LinearLayout box = card(parent, false, kind, iconName,
                text(a[0]));
        Map<String, Object> m = state(box);
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            EditText input = new EditText(c);
            input.setText(text(m.get("value")));
            input.setSingleLine(true);
            input.setInputType(inputType);
            input.setImeOptions(EditorInfo.IME_ACTION_DONE);
            input.setTextSize(15f * SahlUI.FONT_SCALE);
            input.setTextColor(SahlUI.TEXT);
            input.setTypeface(SahlUI.font(false));
            input.setPadding(dp(c, 14), dp(c, 10),
                    dp(c, 14), dp(c, 10));
            input.setBackground(bg(c, SahlUI.SURFACE_HIGH,
                    SahlUI.RADIUS));
            input.setContentDescription(text(a[0]));
            TextView error = label(c, "", 12.5f, 0xFF9C3B2E, false);
            Runnable commit = () -> {
                String normalized =
                        normalizer.normalize(input.getText().toString());
                if (normalized == null || normalized.isEmpty()) {
                    error.setText("قيمة مش صالحة، راجع الصيغة");
                    input.setText(text(m.get("value")));
                } else {
                    error.setText("");
                    input.setText(normalized);
                    setValue(m, "value", normalized);
                }
            };
            input.setOnFocusChangeListener((v, hasFocus) -> {
                if (!hasFocus) commit.run();
            });
            input.setOnEditorActionListener((v, actionId, event) -> {
                commit.run();
                return true;
            });
            content.addView(input, SahlUI.lp(content, 4));
            content.addView(error, SahlUI.lp(content, 2));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    private static Object setTextField(Object view, String kind,
                                       String name, Object value,
                                       Normalizer normalizer) {
        Map<String, Object> m = handle(view, kind, name);
        String normalized = normalizer.normalize(value);
        if (normalized == null || normalized.isEmpty())
            throw new RuntimeException(
                    name + " قيمة مش صالحة «" + text(value) + "»");
        setValue(m, "value", normalized);
        return m.get("value");
    }

    public static Object postalCodeInput(ViewGroup parent,
                                         Object... args) {
        return textField(parent, args, "حقل_رمز_بريدي", "location_on",
                "11511", v -> text(normalizePostal(v)),
                InputType.TYPE_CLASS_NUMBER);
    }
    public static Object postalValue(Object view) {
        return handle(view, "حقل_رمز_بريدي",
                "قيمة_رمز_بريدي").get("value");
    }
    public static Object setPostal(Object view, Object value) {
        return setTextField(view, "حقل_رمز_بريدي", "عين_رمز_بريدي",
                value, v -> text(normalizePostal(v)));
    }
    public static Object postalValid(Object view) {
        return isValidPostal(postalValue(view));
    }

    public static Object invoiceNumberInput(ViewGroup parent,
                                            Object... args) {
        return textField(parent, args, "حقل_رقم_فاتورة", "save",
                "INV-2026-001", v -> text(normalizeInvoice(v)),
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
    }
    public static Object invoiceValue(Object view) {
        return handle(view, "حقل_رقم_فاتورة",
                "قيمة_رقم_فاتورة").get("value");
    }
    public static Object setInvoice(Object view, Object value) {
        return setTextField(view, "حقل_رقم_فاتورة", "عين_رقم_فاتورة",
                value, v -> text(normalizeInvoice(v)));
    }
    public static Object invoiceValid(Object view) {
        return isValidInvoice(invoiceValue(view));
    }

    public static Object imageSizePicker(ViewGroup parent,
                                         Object... args) {
        List<String> options = new ArrayList<>();
        for (String[] row : IMAGE_SIZES) options.add(row[0]);
        return optionPicker(parent, args, "منتقي_حجم_صورة",
                "photo", options, "متوسط", SahlWaveAB::normImage);
    }
    public static Object imageSizeValue(Object view) {
        return handle(view, "منتقي_حجم_صورة",
                "قيمة_حجم_صورة").get("value");
    }
    public static Object setImageSize(Object view, Object value) {
        return setOption(view, "منتقي_حجم_صورة", "عين_حجم_صورة",
                value, SahlWaveAB::normImage);
    }
    public static Object imageSizeDimsOf(Object view) {
        return imageSizeDims(imageSizeValue(view));
    }

    public static Object alertStylePicker(ViewGroup parent,
                                          Object... args) {
        return optionPicker(parent, args, "منتقي_نمط_تنبيه",
                "notifications", Arrays.asList(ALERT_NAMES), "عادي",
                SahlWaveAB::normAlert);
    }
    public static Object alertStyleValue(Object view) {
        return handle(view, "منتقي_نمط_تنبيه",
                "قيمة_نمط_تنبيه").get("value");
    }
    public static Object setAlertStyle(Object view, Object value) {
        return setOption(view, "منتقي_نمط_تنبيه", "عين_نمط_تنبيه",
                value, SahlWaveAB::normAlert);
    }
    public static Object alertPatternOf(Object view) {
        return alertPattern(alertStyleValue(view));
    }

    // ---------------- بطاقات ولوحات زجاجية ----------------
    private static Map<String, Object> propertyValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("سعر", m.get("price"));
        out.put("مساحة", m.get("area"));
        out.put("غرف", m.get("rooms"));
        out.put("صورة", m.get("image"));
        out.put("مفضلة", m.get("favorite"));
        out.put("سعر_متر", pricePerMeter(m.get("price"), m.get("area")));
        return out;
    }
    public static Object glassPropertyCard(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 5, "بطاقة_عقار_زجاجية");
        double price = num(a[1]), area = num(a[2]);
        if (price < 0) throw new RuntimeException(
                "سعر العقار ماينفعش يكون سالباً");
        if (area <= 0) throw new RuntimeException(
                "مساحة العقار لازم تكون موجبة");
        int rooms = a.length > 3 ? (int) num(a[3]) : 0;
        if (rooms < 0) throw new RuntimeException(
                "غرف العقار ماينفعش تكون سالبة");
        LinearLayout box = card(parent, true, "بطاقة_عقار_زجاجية",
                "home", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("price", norm(price));
        m.put("area", norm(area));
        m.put("rooms", (long) rooms);
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("favorite", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Bitmap bitmap = assetBitmap(text(m.get("image")));
            if (bitmap != null) {
                ImageView image = new ImageView(box.getContext());
                image.setImageBitmap(bitmap);
                image.setScaleType(ImageView.ScaleType.CENTER_CROP);
                image.setContentDescription(text(m.get("name")));
                content.addView(image, new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        dp(box.getContext(), 150)));
            }
            infoLine(content, text(m.get("price")) + " ج.م — "
                    + text(m.get("area")) + " م² — "
                    + text(m.get("rooms")) + " غرف");
            infoLine(content, "سعر المتر: "
                    + text(pricePerMeter(m.get("price"),
                            m.get("area"))) + " ج.م");
            boolean favorite = Boolean.TRUE.equals(m.get("favorite"));
            actionButton(content,
                    favorite ? "في المفضلة" : "ضيف للمفضلة",
                    favorite, () -> {
                        m.put("favorite", !favorite);
                        redraw(m);
                        fire(m, m.get("favorite"));
                    });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object glassPropertyValue(Object view) {
        return propertyValueOf(handle(view, "بطاقة_عقار_زجاجية",
                "قيمة_عقار_زجاجي"));
    }
    public static Object togglePropertyFavorite(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_عقار_زجاجية",
                "بدل_مفضلة_عقار");
        m.put("favorite", !Boolean.TRUE.equals(m.get("favorite")));
        redraw(m);
        fire(m, m.get("favorite"));
        return m.get("favorite");
    }
    public static Object propertyPricePerMeter(Object view) {
        return glassPropertyValue(view) instanceof Map
                ? ((Map<?, ?>) glassPropertyValue(view)).get("سعر_متر")
                : 0L;
    }

    private static Map<String, Object> jobValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("شركة", m.get("company"));
        out.put("راتب_أدنى", m.get("salary_min"));
        out.put("راتب_أعلى", m.get("salary_max"));
        out.put("راتب_متوسط", round2((num(m.get("salary_min"))
                + num(m.get("salary_max"))) / 2));
        out.put("قدمت", m.get("applied"));
        return out;
    }
    public static Object glassJobCard(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 4, "بطاقة_وظيفة_زجاجية");
        double lo = num(a[2]), hi = num(a[3]);
        if (lo < 0 || hi < lo) throw new RuntimeException(
                "نطاق راتب الوظيفة مش صالح");
        LinearLayout box = card(parent, true, "بطاقة_وظيفة_زجاجية",
                "build", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("company", text(a[1]));
        m.put("salary_min", norm(lo));
        m.put("salary_max", norm(hi));
        m.put("applied", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            infoLine(content, text(m.get("company")));
            infoLine(content, "الراتب: " + text(m.get("salary_min"))
                    + " – " + text(m.get("salary_max")) + " ج.م");
            boolean applied = Boolean.TRUE.equals(m.get("applied"));
            actionButton(content, applied ? "قدمت بالفعل" : "قدم دلوقتي",
                    applied, () -> {
                        m.put("applied", !applied);
                        redraw(m);
                        fire(m, m.get("applied"));
                    });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object glassJobValue(Object view) {
        return jobValueOf(handle(view, "بطاقة_وظيفة_زجاجية",
                "قيمة_وظيفة_زجاجية"));
    }
    public static Object toggleJobApplied(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_وظيفة_زجاجية",
                "بدل_تقديم_وظيفة");
        m.put("applied", !Boolean.TRUE.equals(m.get("applied")));
        redraw(m);
        fire(m, m.get("applied"));
        return m.get("applied");
    }
    public static Object jobSalaryMid(Object view) {
        return jobValueOf(handle(view, "بطاقة_وظيفة_زجاجية",
                "متوسط_راتب_وظيفة")).get("راتب_متوسط");
    }

    private interface BoardLine {
        String line(Map<String, Object> item);
    }
    private interface BoardClick {
        void click(Map<String, Object> item);
    }
    private static Object board(ViewGroup parent, Object[] args,
                                String kind, String iconName,
                                String title,
                                List<Map<String, Object>> items,
                                BoardLine line, BoardClick click,
                                String hint) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, kind);
        LinearLayout box = card(parent, true, kind, iconName, title);
        Map<String, Object> m = state(box);
        m.put("items", items);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> current =
                    (List<Map<String, Object>>) m.get("items");
            for (Map<String, Object> item : current) {
                Context c = box.getContext();
                LinearLayout r = row(c);
                r.setPadding(dp(c, 12), dp(c, 8), dp(c, 12), dp(c, 8));
                r.setBackground(bg(c, 0xB3FFFFFF, 18));
                TextView name = label(c, text(item.get("اسم")),
                        14f, SahlUI.TEXT, true);
                r.addView(name, weight());
                TextView detail = label(c, line.line(item), 13f,
                        SahlUI.TEXT_DIM, false);
                r.addView(detail);
                if (click != null) {
                    r.setClickable(true);
                    r.setFocusable(true);
                    r.setContentDescription(text(item.get("اسم")));
                    r.setOnClickListener(v -> {
                        click.click(item);
                        redraw(m);
                        fire(m, copyMaps(current));
                    });
                }
                content.addView(r, SahlUI.lp(content, 4));
            }
            if (hint != null && !hint.isEmpty()) infoLine(content, hint);
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> boardItems(
            Object view, String kind, String name) {
        return (List<Map<String, Object>>) handle(view, kind, name)
                .get("items");
    }

    public static Object inventoryBoard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_مخزون_هادية");
        return board(parent, args, "لوحة_مخزون_هادية", "storage",
                "المخزون", validateInventory(a[0]),
                item -> text(item.get("مخزون")) + " / حد "
                        + text(item.get("حد_أدنى"))
                        + (Boolean.TRUE.equals(item.get("منخفض"))
                                ? " — منخفض" : ""),
                item -> {
                    long stock = (long) num(item.get("مخزون")) + 1;
                    item.put("مخزون", stock);
                    item.put("منخفض",
                            stock <= num(item.get("حد_أدنى")));
                },
                "اضغط الصنف عشان تزود واحد");
    }
    public static Object inventoryValue(Object view) {
        return copyMaps(boardItems(view, "لوحة_مخزون_هادية",
                "قيمة_مخزون_هادي"));
    }
    public static Object restockItem(Object view, Object name,
                                     Object qty) {
        Map<String, Object> m = handle(view, "لوحة_مخزون_هادية",
                "زود_مخزون_صنف");
        int amount = (int) num(qty);
        if (amount <= 0) throw new RuntimeException(
                "كمية التزويد لازم تكون موجبة");
        List<Map<String, Object>> items =
                boardItems(view, "لوحة_مخزون_هادية", "زود_مخزون_صنف");
        int idx = indexOf(titlesOf(items, "اسم"), name, "صنف مخزون");
        Map<String, Object> item = items.get(idx);
        long stock = (long) num(item.get("مخزون")) + amount;
        item.put("مخزون", stock);
        item.put("منخفض", stock <= num(item.get("حد_أدنى")));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(items);
        fire(m, out);
        return out;
    }
    public static Object inventoryLowCount(Object view) {
        long count = 0;
        for (Map<String, Object> item : boardItems(view,
                "لوحة_مخزون_هادية", "عدد_أصناف_منخفضة"))
            if (Boolean.TRUE.equals(item.get("منخفض"))) count++;
        return count;
    }

    private static Map<String, Object> installmentValueOf(
            Map<String, Object> m) {
        double total = num(m.get("total"));
        int months = (int) num(m.get("months"));
        int paid = (int) num(m.get("paid"));
        double monthly = num(monthlyInstallment(total, months));
        double paidAmount = num(round2(Math.min(total,
                monthly * paid)));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("إجمالي", m.get("total"));
        out.put("شهور", (long) months);
        out.put("قسط", norm(monthly));
        out.put("مدفوع_أقساط", (long) paid);
        out.put("باقي_أقساط", (long) (months - paid));
        out.put("مدفوع", norm(paidAmount));
        out.put("متبقي", round2(total - paidAmount));
        return out;
    }
    public static Object installmentPlan(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "مخطط_سداد_هادي");
        double total = num(a[1]);
        int months = (int) num(a[2]);
        if (total <= 0) throw new RuntimeException(
                "إجمالي السداد لازم يكون موجباً");
        if (months < 1 || months > 120) throw new RuntimeException(
                "شهور السداد لازم 1..120");
        int paid = a.length > 3 ? (int) num(a[3]) : 0;
        if (paid < 0 || paid > months) throw new RuntimeException(
                "الأقساط المدفوعة مش صالحة");
        LinearLayout box = card(parent, true, "مخطط_سداد_هادي",
                "calculate", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("total", norm(total));
        m.put("months", (long) months);
        m.put("paid", (long) paid);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = installmentValueOf(m);
            infoLine(content, "القسط الشهري: " + text(value.get("قسط"))
                    + " ج.م — باقي " + text(value.get("باقي_أقساط"))
                    + " قسط");
            progress(content, num(m.get("months")) == 0 ? 0
                    : num(m.get("paid")) / num(m.get("months")),
                    PALETTE[0]);
            infoLine(content, "المتبقي: " + text(value.get("متبقي"))
                    + " ج.م");
            actionButton(content, "ادفع قسط", false, () -> {
                if (num(m.get("paid")) < num(m.get("months"))) {
                    m.put("paid", (long) num(m.get("paid")) + 1);
                    redraw(m);
                    fire(m, installmentValueOf(m));
                }
            });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object installmentValue(Object view) {
        return installmentValueOf(handle(view, "مخطط_سداد_هادي",
                "قيمة_سداد_هادي"));
    }
    public static Object payInstallment(Object view) {
        Map<String, Object> m = handle(view, "مخطط_سداد_هادي",
                "ادفع_قسط_هادي");
        if (num(m.get("paid")) < num(m.get("months"))) {
            m.put("paid", (long) num(m.get("paid")) + 1);
            redraw(m);
            fire(m, installmentValueOf(m));
        }
        return installmentValueOf(m);
    }
    public static Object installmentRemaining(Object view) {
        return installmentValueOf(handle(view, "مخطط_سداد_هادي",
                "متبقي_سداد_هادي")).get("متبقي");
    }

    private static Map<String, Object> readingValueOf(
            Map<String, Object> m) {
        long total = (long) num(m.get("total"));
        long read = (long) num(m.get("read"));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("صفحات", total);
        out.put("مقروء", read);
        out.put("باقي", total - read);
        out.put("نسبة", readingPercent(read, total));
        return out;
    }
    public static Object readingTracker(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 3, "متتبع_قراءة_هادي");
        int total = (int) num(a[1]);
        int read = a.length > 2 ? (int) num(a[2]) : 0;
        if (total <= 0 || read < 0 || read > total)
            throw new RuntimeException("صفحات القراءة مش صالحة");
        LinearLayout box = card(parent, true, "متتبع_قراءة_هادي",
                "auto_awesome", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("total", (long) total);
        m.put("read", (long) read);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = readingValueOf(m);
            infoLine(content, text(value.get("مقروء")) + " من "
                    + text(value.get("صفحات")) + " صفحة ("
                    + text(value.get("نسبة")) + "%)");
            progress(content, num(value.get("نسبة")) / 100, PALETTE[3]);
            actionButton(content, "قريت 10 صفحات", false, () -> {
                long next = Math.min((long) num(m.get("total")),
                        (long) num(m.get("read")) + 10);
                if (next != (long) num(m.get("read"))) {
                    m.put("read", next);
                    redraw(m);
                    fire(m, readingValueOf(m));
                }
            });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object readingValue(Object view) {
        return readingValueOf(handle(view, "متتبع_قراءة_هادي",
                "قيمة_قراءة_هادية"));
    }
    public static Object addReadingPages(Object view, Object pages) {
        Map<String, Object> m = handle(view, "متتبع_قراءة_هادي",
                "زود_صفحات_قراءة");
        int amount = (int) num(pages);
        if (amount <= 0) throw new RuntimeException(
                "الصفحات المضافة لازم تكون موجبة");
        long next = Math.min((long) num(m.get("total")),
                (long) num(m.get("read")) + amount);
        if (next != (long) num(m.get("read"))) {
            m.put("read", next);
            redraw(m);
            fire(m, readingValueOf(m));
        }
        return readingValueOf(m);
    }
    public static Object readingPercentOf(Object view) {
        return readingValueOf(handle(view, "متتبع_قراءة_هادي",
                "نسبة_قراءة_متتبع")).get("نسبة");
    }

    private static Map<String, Object> fitnessValueOf(
            Map<String, Object> m) {
        @SuppressWarnings("unchecked")
        List<Object> days = (List<Object>) m.get("days");
        long goalDays = 0;
        for (Object v : days)
            if (num(v) >= num(m.get("goal"))) goalDays++;
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("هدف_يومي", m.get("goal"));
        out.put("أيام", new ArrayList<>(days));
        out.put("مجموع", fitnessTotal(days));
        out.put("أيام_هدف", goalDays);
        return out;
    }
    public static Object fitnessWeekBoard(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "لوحة_أسبوع_لياقة");
        double goal = num(a[0]);
        if (goal <= 0) throw new RuntimeException(
                "هدف اللياقة اليومي لازم يكون موجباً");
        List<Object> days = new ArrayList<>(
                Arrays.asList(0L, 0L, 0L, 0L, 0L, 0L, 0L));
        if (a.length > 1 && a[1] != null) {
            List<Object> raw = items(a[1], 7, 7, "لوحة_أسبوع_لياقة");
            days = new ArrayList<>();
            for (Object v : raw) {
                if (num(v) < 0) throw new RuntimeException(
                        "دقائق اللياقة ماينفعش تكون سالبة");
                days.add(norm(num(v)));
            }
        }
        LinearLayout box = card(parent, true, "لوحة_أسبوع_لياقة",
                "bolt", "لياقة الأسبوع");
        Map<String, Object> m = state(box);
        m.put("goal", norm(goal));
        m.put("days", days);
        m.put("__cb", cb[0]);
        String[] names = {"السبت", "الأحد", "الاثنين", "الثلاثاء",
                "الأربعاء", "الخميس", "الجمعة"};
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            List<Object> current = (List<Object>) m.get("days");
            Context c = box.getContext();
            for (int i = 0; i < 7; i += 4) {
                LinearLayout r = row(c);
                for (int j = i; j < Math.min(i + 4, 7); j++) {
                    final int idx = j;
                    TextView pill = pill(c, names[j] + " "
                            + text(current.get(j)),
                            num(current.get(j)) >= num(m.get("goal")));
                    LinearLayout.LayoutParams lp = weight();
                    lp.setMarginEnd(dp(c, 6));
                    pill.setOnClickListener(v -> {
                        current.set(idx,
                                norm(num(current.get(idx)) + 10));
                        redraw(m);
                        fire(m, fitnessValueOf(m));
                    });
                    r.addView(pill, lp);
                }
                content.addView(r, SahlUI.lp(content, 4));
            }
            Map<String, Object> value = fitnessValueOf(m);
            infoLine(content, "المجموع: " + text(value.get("مجموع"))
                    + " دقيقة — أيام الهدف: "
                    + text(value.get("أيام_هدف")) + " من 7");
            infoLine(content, "اضغط اليوم عشان تزود 10 دقائق");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object fitnessWeekValue(Object view) {
        return fitnessValueOf(handle(view, "لوحة_أسبوع_لياقة",
                "قيمة_لياقة_أسبوع"));
    }
    public static Object setFitnessDay(Object view, Object day,
                                       Object minutes) {
        Map<String, Object> m = handle(view, "لوحة_أسبوع_لياقة",
                "عين_يوم_لياقة");
        if (num(minutes) < 0) throw new RuntimeException(
                "دقائق اللياقة ماينفعش تكون سالبة");
        int idx = Math.max(0, Math.min(6, (int) num(day)));
        @SuppressWarnings("unchecked")
        List<Object> days = (List<Object>) m.get("days");
        if (!days.get(idx).equals(norm(num(minutes)))) {
            days.set(idx, norm(num(minutes)));
            redraw(m);
            fire(m, fitnessValueOf(m));
        }
        return fitnessValueOf(m);
    }
    public static Object fitnessWeekTotal(Object view) {
        return fitnessValueOf(handle(view, "لوحة_أسبوع_لياقة",
                "مجموع_لياقة_أسبوع")).get("مجموع");
    }
    public static Object fitnessGoalDays(Object view) {
        return fitnessValueOf(handle(view, "لوحة_أسبوع_لياقة",
                "أيام_هدف_لياقة")).get("أيام_هدف");
    }

    private static double[] parseWeather(Object temp, Object humidity,
                                         Object wind) {
        double t = num(temp), h = num(humidity), w = num(wind);
        if (h < 0 || h > 100) throw new RuntimeException(
                "رطوبة الطقس لازم 0..100");
        if (w < 0) throw new RuntimeException(
                "رياح الطقس ماينفعش تكون سالبة");
        return new double[]{t, h, w};
    }
    private static Map<String, Object> weatherValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("مدينة", m.get("city"));
        out.put("حرارة", m.get("temp"));
        out.put("رطوبة", m.get("humidity"));
        out.put("رياح", m.get("wind"));
        out.put("وصف", weatherCategory(m.get("temp"),
                m.get("humidity"), m.get("wind")));
        return out;
    }
    public static Object detailedWeatherCard(ViewGroup parent,
                                             Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 4, "بطاقة_طقس_مفصلة");
        double[] vals = parseWeather(a[1], a[2], a[3]);
        LinearLayout box = card(parent, true, "بطاقة_طقس_مفصلة",
                "cloud", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("city", text(a[0]));
        m.put("temp", norm(vals[0]));
        m.put("humidity", norm(vals[1]));
        m.put("wind", norm(vals[2]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = weatherValueOf(m);
            TextView big = label(box.getContext(),
                    text(value.get("حرارة")) + "°", 30f,
                    SahlUI.TEXT, true);
            content.addView(big, SahlUI.lp(content, 2));
            infoLine(content, text(value.get("وصف")) + " — رطوبة "
                    + text(value.get("رطوبة")) + "% — رياح "
                    + text(value.get("رياح")) + " كم/س");
            progress(content, num(value.get("رطوبة")) / 100,
                    PALETTE[3]);
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object detailedWeatherValue(Object view) {
        return weatherValueOf(handle(view, "بطاقة_طقس_مفصلة",
                "قيمة_طقس_مفصل"));
    }
    public static Object updateDetailedWeather(Object view, Object temp,
                                               Object humidity,
                                               Object wind) {
        Map<String, Object> m = handle(view, "بطاقة_طقس_مفصلة",
                "حدث_طقس_مفصل");
        double[] vals = parseWeather(temp, humidity, wind);
        m.put("temp", norm(vals[0]));
        m.put("humidity", norm(vals[1]));
        m.put("wind", norm(vals[2]));
        redraw(m);
        Map<String, Object> out = weatherValueOf(m);
        fire(m, out);
        return out;
    }
    public static Object detailedWeatherDesc(Object view) {
        return weatherValueOf(handle(view, "بطاقة_طقس_مفصلة",
                "وصف_طقس_بطاقة")).get("وصف");
    }

    public static Object glassShoppingList(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "قائمة_تسوق_زجاجية");
        return board(parent, args, "قائمة_تسوق_زجاجية", "apps",
                "قائمة التسوق", validateShopping(a[0]),
                item -> (Boolean.TRUE.equals(item.get("تم"))
                        ? "تم — " : "") + text(item.get("كمية"))
                        + " × " + text(item.get("سعر")) + " = "
                        + text(item.get("إجمالي")),
                item -> item.put("تم",
                        !Boolean.TRUE.equals(item.get("تم"))),
                "اضغط العنصر عشان تعلمه تم");
    }
    public static Object glassShoppingValue(Object view) {
        return copyMaps(boardItems(view, "قائمة_تسوق_زجاجية",
                "قيمة_تسوق_زجاجية"));
    }
    public static Object toggleShoppingDone(Object view, Object name) {
        Map<String, Object> m = handle(view, "قائمة_تسوق_زجاجية",
                "بدل_تم_تسوق");
        List<Map<String, Object>> items = boardItems(view,
                "قائمة_تسوق_زجاجية", "بدل_تم_تسوق");
        int idx = indexOf(titlesOf(items, "اسم"), name, "عنصر تسوق");
        Map<String, Object> item = items.get(idx);
        item.put("تم", !Boolean.TRUE.equals(item.get("تم")));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(items);
        fire(m, out);
        return out;
    }
    public static Object glassShoppingTotal(Object view) {
        return shoppingTotal(boardItems(view, "قائمة_تسوق_زجاجية",
                "إجمالي_تسوق_قائمة"));
    }
    public static Object glassShoppingDoneCount(Object view) {
        long count = 0;
        for (Map<String, Object> item : boardItems(view,
                "قائمة_تسوق_زجاجية", "عدد_تم_تسوق"))
            if (Boolean.TRUE.equals(item.get("تم"))) count++;
        return count;
    }

    public static Object monthlyBudgetBoard(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_ميزانية_شهرية");
        return board(parent, args, "لوحة_ميزانية_شهرية", "calculate",
                "ميزانية الشهر", validateBudget(a[0]),
                item -> text(item.get("مصروف")) + " / "
                        + text(item.get("ميزانية")) + " — متبقي "
                        + text(item.get("متبقي"))
                        + (Boolean.TRUE.equals(item.get("متجاوز"))
                                ? " — متجاوز" : ""),
                null, null);
    }
    public static Object monthlyBudgetValue(Object view) {
        return copyMaps(boardItems(view, "لوحة_ميزانية_شهرية",
                "قيمة_ميزانية_شهرية"));
    }
    public static Object setBudgetSpent(Object view, Object name,
                                        Object spent) {
        Map<String, Object> m = handle(view, "لوحة_ميزانية_شهرية",
                "عين_مصروف_ميزانية");
        if (num(spent) < 0) throw new RuntimeException(
                "مصروف الميزانية ماينفعش يكون سالباً");
        List<Map<String, Object>> items = boardItems(view,
                "لوحة_ميزانية_شهرية", "عين_مصروف_ميزانية");
        int idx = indexOf(titlesOf(items, "اسم"), name, "بند ميزانية");
        Map<String, Object> item = items.get(idx);
        if (!item.get("مصروف").equals(norm(num(spent)))) {
            item.put("مصروف", norm(num(spent)));
            item.put("متبقي", budgetRemaining(item.get("ميزانية"),
                    spent));
            item.put("متجاوز", num(spent) > num(item.get("ميزانية")));
            redraw(m);
            fire(m, copyMaps(items));
        }
        return copyMaps(items);
    }
    public static Object monthlyBudgetRemaining(Object view) {
        double total = 0;
        for (Map<String, Object> item : boardItems(view,
                "لوحة_ميزانية_شهرية", "متبقي_ميزانية_لوحة"))
            total += num(item.get("متبقي"));
        return round2(total);
    }
    public static Object monthlyBudgetOverCount(Object view) {
        long count = 0;
        for (Map<String, Object> item : boardItems(view,
                "لوحة_ميزانية_شهرية", "عدد_متجاوز_ميزانية"))
            if (Boolean.TRUE.equals(item.get("متجاوز"))) count++;
        return count;
    }

    private static Map<String, Object> subscriptionValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("شهري", m.get("monthly"));
        out.put("سنوي", round2(num(m.get("monthly")) * 12));
        out.put("أيام_كلية", m.get("days_total"));
        out.put("أيام_مستخدمة", m.get("days_used"));
        out.put("أيام_متبقية", subscriptionDays(m.get("days_total"),
                m.get("days_used")));
        return out;
    }
    public static Object serviceSubscriptionCard(ViewGroup parent,
                                                 Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "بطاقة_اشتراك_خدمة");
        double monthly = num(a[1]);
        if (monthly < 0) throw new RuntimeException(
                "سعر الاشتراك ماينفعش يكون سالباً");
        int total = a.length > 2 ? (int) num(a[2]) : 30;
        int used = a.length > 3 ? (int) num(a[3]) : 0;
        if (total <= 0 || used < 0 || used > total)
            throw new RuntimeException("أيام الاشتراك مش صالحة");
        LinearLayout box = card(parent, true, "بطاقة_اشتراك_خدمة",
                "star", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("monthly", norm(monthly));
        m.put("days_total", (long) total);
        m.put("days_used", (long) used);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = subscriptionValueOf(m);
            infoLine(content, text(value.get("شهري"))
                    + " ج.م شهرياً — باقي "
                    + text(value.get("أيام_متبقية")) + " يوم");
            progress(content, num(m.get("days_total")) == 0 ? 0
                    : num(value.get("أيام_متبقية"))
                            / num(m.get("days_total")), PALETTE[0]);
            actionButton(content, "جدد الاشتراك", false, () -> {
                if (num(m.get("days_used")) != 0) {
                    m.put("days_used", 0L);
                    redraw(m);
                    fire(m, subscriptionValueOf(m));
                }
            });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object serviceSubscriptionValue(Object view) {
        return subscriptionValueOf(handle(view, "بطاقة_اشتراك_خدمة",
                "قيمة_اشتراك_خدمة"));
    }
    public static Object renewServiceSubscription(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_اشتراك_خدمة",
                "جدد_اشتراك_خدمة");
        if (num(m.get("days_used")) != 0) {
            m.put("days_used", 0L);
            redraw(m);
            fire(m, subscriptionValueOf(m));
        }
        return subscriptionValueOf(m);
    }
    public static Object serviceSubscriptionDays(Object view) {
        return subscriptionValueOf(handle(view, "بطاقة_اشتراك_خدمة",
                "أيام_اشتراك_بطاقة")).get("أيام_متبقية");
    }
}
