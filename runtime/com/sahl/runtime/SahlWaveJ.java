package com.sahl.runtime;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة J — بيت وتسوق ومجتمع وعمل: مؤقت خطوات وصفة ومقياس
 * مقادير ومخزون مطبخ ومتتبع نباتات، سلة شراء ومتتبع توصيل
 * ومقارن أسعار ومحفظة كوبونات، فعاليات حي ومتطوعين مبادرة
 * واستطلاع محلي ودليل خدمات حي، ورديات عمل واجتماعات فريق
 * ومعالم مشروع وبطاقة حضور. نفس دلالات sahl_lang/wave_j.py.
 * حدود صادقة: المؤقت يتقدم بدقائق صريحة مش عدّاد خلفي؛
 * المخزون والنباتات أعداد من التطبيق مش حساسات؛ السلة
 * والكوبونات والأسعار حسابات محلية مش دفع ولا سعر حي؛
 * التوصيل مراحل يعينها التطبيق مش تتبع GPS؛ الفعاليات
 * والتطوع والاستطلاع حالة محلية مش حجز ولا خادم؛ الحضور
 * والورديات تسجيل محلي مش نظام موارد بشرية.
 */
public final class SahlWaveJ {
    private SahlWaveJ() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static String text(Object v) { return SahlRT.text(v); }
    private static double num(Object v) {
        if (v instanceof Number) return SahlRT.num(v);
        if (v instanceof Boolean) return (Boolean) v ? 1 : 0;
        try { return Double.parseDouble(text(v).trim()); }
        catch (Exception e) { return 0; }
    }
    private static Object norm(double v) {
        return v == Math.floor(v) && Math.abs(v) < 9e15
                ? (Object) (long) v : (Object) v;
    }
    private static Object round1(double v) {
        return norm(Math.floor(v * 10 + 0.5) / 10);
    }
    private static Object round2(double v) {
        return norm(v >= 0 ? Math.floor(v * 100 + 0.5) / 100
                : -Math.floor(-v * 100 + 0.5) / 100);
    }
    private static Object percent(double current, double total) {
        if (total <= 0) return 0L;
        return round1(Math.max(0, Math.min(100,
                current / total * 100)));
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
            if (kind.equals(m.get("__ui_j"))) return m;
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
    private static void changed(Map<String, Object> m, Object out) {
        redraw(m);
        fire(m, out);
    }
    private static void safe(Runnable r) {
        try { r.run(); }
        catch (Throwable e) { SahlRT.print("خطأ: " + e.getMessage()); }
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
            List<Map<String, Object>> items) {
        List<String> out = new ArrayList<>();
        for (Map<String, Object> m : items)
            out.add(text(m.get("عنوان")));
        return out;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> itemsOf(
            Map<String, Object> st) {
        return (List<Map<String, Object>>) st.get("items");
    }
    private static List<Object> copyItems(
            List<Map<String, Object>> items) {
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> m : items)
            out.add(new LinkedHashMap<>(m));
        return out;
    }
    private static Map<String, Object> itemAt(
            Map<String, Object> st, Object value, String label) {
        List<Map<String, Object>> items = itemsOf(st);
        if (items.isEmpty())
            throw new RuntimeException(label + " فاضي");
        return items.get(indexOf(titlesOf(items), value, label));
    }
    private static LinearLayout shell(ViewGroup parent, String kind,
                                      String iconName, String title,
                                      Map<String, Object> m,
                                      Object cb) {
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> st = state(box);
        st.putAll(m);
        st.put("__ui_j", kind);
        st.put("__cb", cb);
        m.clear();
        m.putAll(st);
        LinearLayout head = row(c);
        head.addView(icon(c, iconName, 20, SahlUI.ACCENT));
        TextView t = label(c, title, 15f, SahlUI.TEXT, true);
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 8));
        head.addView(t, lp);
        box.addView(head, SahlUI.lp(box, 2));
        LinearLayout body = new LinearLayout(c);
        body.setOrientation(LinearLayout.VERTICAL);
        box.addView(body, SahlUI.lp(body, 8));
        st.put("__body", body);
        st.put("__box", box);
        return box;
    }
    private static LinearLayout bodyOf(Map<String, Object> m) {
        return (LinearLayout) m.get("__body");
    }
    private static View boxOf(Map<String, Object> m) {
        return (View) m.get("__box");
    }
    private static void addText(LinearLayout body, String s,
                                float size, int color, boolean bold) {
        body.addView(label(body.getContext(), s, size, color, bold),
                SahlUI.lp(body, 4));
    }
    /** شريط تقدم Canvas هادي بنسبة 0..100. */
    private static final class BarView extends View {
        private final double pct;
        BarView(Context c, double pct) {
            super(c);
            this.pct = Math.max(0, Math.min(100, pct));
            setContentDescription("تقدم " + text(norm(pct)) + "%");
        }
        @Override protected void onMeasure(int w, int h) {
            setMeasuredDimension(MeasureSpec.getSize(w),
                    dp(getContext(), 14));
        }
        @Override protected void onDraw(Canvas canvas) {
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float r = getHeight() / 2f;
            p.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawRoundRect(new RectF(0, 0, getWidth(),
                    getHeight()), r, r, p);
            p.setColor(PALETTE[0]);
            float fw = (float) (getWidth() * pct / 100);
            if (fw > 0)
                canvas.drawRoundRect(new RectF(0, 0, fw,
                        getHeight()), r, r, p);
        }
    }
    private static void addBar(LinearLayout body, double pct) {
        body.addView(new BarView(body.getContext(), pct),
                SahlUI.lp(body, 6));
    }
    private interface RowValue {
        String get(Map<String, Object> item, int index);
    }
    private interface RowTap { void tap(int index); }
    private static void addItemRows(LinearLayout body,
            List<Map<String, Object>> items, String iconName,
            RowValue value, RowTap tap) {
        Context c = body.getContext();
        for (int i = 0; i < items.size(); i++) {
            final int idx = i;
            Map<String, Object> item = items.get(i);
            LinearLayout r = row(c);
            r.addView(icon(c, iconName, 20, PALETTE[i % PALETTE.length]));
            TextView name = label(c, text(item.get("عنوان")),
                    14.5f, SahlUI.TEXT, false);
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginStart(dp(c, 8));
            r.addView(name, lp);
            String v = value == null ? "" : value.get(item, i);
            if (v != null && !v.isEmpty())
                r.addView(label(c, v, 13.5f, SahlUI.ACCENT, true));
            r.setMinimumHeight(dp(c, 48));
            r.setContentDescription(text(item.get("عنوان")));
            if (tap != null) {
                r.setClickable(true);
                r.setFocusable(true);
                r.setOnClickListener(view -> safe(() -> tap.tap(idx)));
            }
            body.addView(r, SahlUI.lp(body, 2));
        }
    }
    private static LinearLayout pillRow(LinearLayout body) {
        Context c = body.getContext();
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout r = row(c);
        scroll.addView(r);
        body.addView(scroll, SahlUI.lp(body, 6));
        return r;
    }
    private static void addPill(LinearLayout r, String s,
                                boolean primary, Runnable onTap) {
        TextView p = pill(r.getContext(), s, primary);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.setMarginEnd(dp(r.getContext(), 8));
        p.setLayoutParams(lp);
        if (onTap != null)
            p.setOnClickListener(v -> safe(onTap));
        r.addView(p);
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object scaleQuantity(Object qty, Object base,
                                       Object target) {
        if (num(base) <= 0 || num(target) <= 0) return 0L;
        return round2(Math.max(0, num(qty)) * num(target) / num(base));
    }
    public static Object discountAmount(Object amount, Object pct) {
        double p = Math.max(0, Math.min(100, num(pct)));
        return round2(Math.max(0, num(amount)) * p / 100);
    }
    public static Object totalAfterDiscount(Object amount, Object pct) {
        return round2(Math.max(0, num(amount))
                - num(discountAmount(amount, pct)));
    }
    public static Object votePercent(Object votes, Object total) {
        return percent(num(votes), num(total));
    }
    private static int parseClock(Object value) {
        String s = text(value).trim();
        String[] parts = s.split(":", -1);
        if (parts.length != 2) return -1;
        if (!parts[0].matches("\\d{1,2}")
                || !parts[1].matches("\\d{2}")) return -1;
        int hour = Integer.parseInt(parts[0]);
        int minute = Integer.parseInt(parts[1]);
        if (hour > 23 || minute > 59) return -1;
        return hour * 60 + minute;
    }
    public static Object minutesBetweenTimes(Object start, Object end) {
        return minutesBetweenTimes(start, end, 0);
    }
    public static Object minutesBetweenTimes(Object start, Object end,
                                             Object breakMinutes) {
        int s = parseClock(start), e = parseClock(end);
        if (s < 0 || e < 0) return 0L;
        int diff = e - s;
        if (diff < 0) diff += 24 * 60;
        return (long) Math.max(0,
                diff - Math.max(0, (int) num(breakMinutes)));
    }
    public static Object stockStatus(Object qty, Object minimum) {
        double q = num(qty), lo = num(minimum);
        if (q <= lo) return "ناقص";
        if (q <= lo * 1.5) return "قريب يخلص";
        return "كفاية";
    }
    public static Object offerTotal(Object price, Object shipping) {
        return round2(Math.max(0, num(price))
                + Math.max(0, num(shipping)));
    }
    public static Object shiftEndHour(Object start, Object hours) {
        return norm((num(start) + Math.max(0, num(hours))) % 24);
    }
    public static Object waveJComponents() {
        return new ArrayList<>(Arrays.asList(
                "مؤقت_وصفة_خطوات", "مقياس_مقادير_وصفة",
                "مخزون_مطبخ_بيتي", "متتبع_نباتات_بيت",
                "سلة_شراء_ذكية", "متتبع_طلب_توصيل",
                "مقارن_أسعار_منتج", "محفظة_كوبونات_خصم",
                "لوحة_فعاليات_حي", "لوحة_متطوعين_مبادرة",
                "استطلاع_مجتمع_محلي", "دليل_خدمات_حي",
                "لوحة_ورديات_عمل", "متتبع_اجتماعات_فريق",
                "معالم_مشروع_صغير", "بطاقة_حضور_يومي"));
    }

    // ---------------- تحقق مدخلات ----------------
    private static List<Object> rawItems(Object value, int lo, int hi,
                                         String label) {
        List<Object> raw = listOf(value);
        if (raw == null || raw.size() < lo || raw.size() > hi)
            throw new RuntimeException(label + " بياخد من " + lo
                    + " لـ" + hi + " عنصراً");
        return raw;
    }
    /** حقول: كل حقل {عربي، إنجليزي، نوع num/bool/text}. */
    private static List<Map<String, Object>> titled(
            Object value, int lo, int hi, String label,
            String[][] fields) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : rawItems(value, lo, hi, label)) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            String title;
            Object[] raw = new Object[fields.length];
            if (m != null) {
                title = text(getAny(m, "عنوان", "title"));
                for (int i = 0; i < fields.length; i++)
                    raw[i] = getAny(m, fields[i][0], fields[i][1]);
            } else if (pair != null && !pair.isEmpty()) {
                title = text(pair.get(0));
                for (int i = 0; i < fields.length; i++)
                    raw[i] = pair.size() > i + 1 ? pair.get(i + 1) : null;
            } else throw new RuntimeException(
                    "عنصر " + label + " لازم قاموس أو قائمة");
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException("عنصر " + label
                        + " من غير عنوان أو عنوانه مكرر");
            titles.add(title);
            Map<String, Object> clean = new LinkedHashMap<>();
            clean.put("عنوان", title);
            for (int i = 0; i < fields.length; i++) {
                if (fields[i][2].equals("bool"))
                    clean.put(fields[i][0], raw[i] != null
                            && !Boolean.FALSE.equals(raw[i])
                            && !(raw[i] instanceof Number
                                 && num(raw[i]) == 0)
                            && !(raw[i] instanceof String
                                 && ((String) raw[i]).isEmpty()));
                else if (fields[i][2].equals("text"))
                    clean.put(fields[i][0], text(raw[i]));
                else
                    clean.put(fields[i][0], norm(num(raw[i])));
            }
            out.add(clean);
        }
        return out;
    }
    private static void positive(List<Map<String, Object>> rows,
            String field, String label) {
        for (Map<String, Object> row : rows)
            if (num(row.get(field)) <= 0)
                throw new RuntimeException(field + " «"
                        + text(row.get("عنوان")) + "» في " + label
                        + " لازم موجب");
    }
    private static void nonNegative(List<Map<String, Object>> rows,
            String field, String label) {
        for (Map<String, Object> row : rows)
            if (num(row.get(field)) < 0)
                throw new RuntimeException(field + " «"
                        + text(row.get("عنوان")) + "» في " + label
                        + " ماينفعش سالب");
    }
    private static List<Map<String, Object>> validateRecipeSteps(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 30,
                "مؤقت_وصفة_خطوات",
                new String[][]{{"دقائق", "minutes", "num"}});
        positive(out, "دقائق", "مؤقت_وصفة_خطوات");
        return out;
    }
    private static List<Map<String, Object>> validateIngredients(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 60,
                "مقياس_مقادير_وصفة",
                new String[][]{{"كمية", "qty", "num"},
                               {"وحدة", "unit", "text"}});
        positive(out, "كمية", "مقياس_مقادير_وصفة");
        for (Map<String, Object> row : out)
            if (text(row.get("وحدة")).isEmpty())
                row.put("وحدة", "حبة");
        return out;
    }
    private static List<Map<String, Object>> validatePantry(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 60,
                "مخزون_مطبخ_بيتي",
                new String[][]{{"كمية", "qty", "num"},
                               {"حد", "min", "num"},
                               {"وحدة", "unit", "text"}});
        nonNegative(out, "كمية", "مخزون_مطبخ_بيتي");
        nonNegative(out, "حد", "مخزون_مطبخ_بيتي");
        for (Map<String, Object> row : out)
            if (text(row.get("وحدة")).isEmpty())
                row.put("وحدة", "حبة");
        return out;
    }
    private static List<Map<String, Object>> validatePlants(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 40,
                "متتبع_نباتات_بيت",
                new String[][]{{"كل_أيام", "every_days", "num"},
                               {"منذ_أيام", "days_since", "num"}});
        positive(out, "كل_أيام", "متتبع_نباتات_بيت");
        nonNegative(out, "منذ_أيام", "متتبع_نباتات_بيت");
        for (Map<String, Object> row : out) {
            row.put("كل_أيام",
                    (long) Math.max(1, (int) num(row.get("كل_أيام"))));
            row.put("منذ_أيام",
                    (long) Math.max(0, (int) num(row.get("منذ_أيام"))));
        }
        return out;
    }
    private static List<Map<String, Object>> validateCart(
            Object value) {
        List<Map<String, Object>> out = titled(value, 0, 50,
                "سلة_شراء_ذكية",
                new String[][]{{"سعر", "price", "num"},
                               {"كمية", "qty", "num"}});
        nonNegative(out, "سعر", "سلة_شراء_ذكية");
        for (Map<String, Object> row : out) {
            int qty = num(row.get("كمية")) != 0
                    ? (int) num(row.get("كمية")) : 1;
            if (qty <= 0) throw new RuntimeException("كمية «"
                    + text(row.get("عنوان")) + "» في السلة لازم موجبة");
            row.put("كمية", (long) qty);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePriceOffers(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 20,
                "مقارن_أسعار_منتج",
                new String[][]{{"سعر", "price", "num"},
                               {"شحن", "shipping", "num"}});
        nonNegative(out, "سعر", "مقارن_أسعار_منتج");
        nonNegative(out, "شحن", "مقارن_أسعار_منتج");
        return out;
    }
    private static List<Map<String, Object>> validateCoupons(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 30,
                "محفظة_كوبونات_خصم",
                new String[][]{{"نسبة", "percent", "num"},
                               {"حد_أدنى", "min_spend", "num"},
                               {"مستخدم", "used", "bool"}});
        for (Map<String, Object> row : out) {
            if (!(num(row.get("نسبة")) > 0
                    && num(row.get("نسبة")) <= 100))
                throw new RuntimeException("نسبة كوبون «"
                        + text(row.get("عنوان")) + "» من 1 لـ100");
            if (num(row.get("حد_أدنى")) < 0)
                throw new RuntimeException("حد كوبون «"
                        + text(row.get("عنوان")) + "» ماينفعش سالب");
        }
        return out;
    }
    private static List<Map<String, Object>> validateEvents(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 30,
                "لوحة_فعاليات_حي",
                new String[][]{{"يوم", "day", "text"},
                               {"مقاعد", "seats", "num"},
                               {"محجوز", "booked", "num"}});
        for (Map<String, Object> row : out) {
            int seats = (int) num(row.get("مقاعد"));
            int booked = (int) num(row.get("محجوز"));
            if (seats <= 0) throw new RuntimeException(
                    "مقاعد فعالية «" + text(row.get("عنوان"))
                    + "» لازم موجبة");
            if (booked < 0 || booked > seats)
                throw new RuntimeException("محجوز فعالية «"
                        + text(row.get("عنوان")) + "» من 0 لمقاعدها");
            row.put("مقاعد", (long) seats);
            row.put("محجوز", (long) booked);
            if (text(row.get("يوم")).isEmpty())
                row.put("يوم", "قريباً");
        }
        return out;
    }
    private static List<Map<String, Object>> validateVolunteers(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 30,
                "لوحة_متطوعين_مبادرة",
                new String[][]{{"مطلوب", "needed", "num"},
                               {"منضم", "joined", "num"}});
        for (Map<String, Object> row : out) {
            int needed = (int) num(row.get("مطلوب"));
            int joined = (int) num(row.get("منضم"));
            if (needed <= 0) throw new RuntimeException(
                    "مطلوب متطوعين «" + text(row.get("عنوان"))
                    + "» لازم موجب");
            if (joined < 0 || joined > needed)
                throw new RuntimeException("منضم «"
                        + text(row.get("عنوان")) + "» من 0 للمطلوب");
            row.put("مطلوب", (long) needed);
            row.put("منضم", (long) joined);
        }
        return out;
    }
    private static List<Map<String, Object>> validateServices(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 40,
                "دليل_خدمات_حي",
                new String[][]{{"فئة", "category", "text"},
                               {"تقييم", "rating", "num"},
                               {"مسافة", "distance", "num"}});
        for (Map<String, Object> row : out) {
            if (num(row.get("تقييم")) < 0
                    || num(row.get("تقييم")) > 5)
                throw new RuntimeException("تقييم خدمة «"
                        + text(row.get("عنوان")) + "» من 0 لـ5");
            if (num(row.get("مسافة")) < 0)
                throw new RuntimeException("مسافة خدمة «"
                        + text(row.get("عنوان")) + "» ماينفعش سالبة");
            if (text(row.get("فئة")).isEmpty())
                row.put("فئة", "عام");
        }
        return out;
    }
    private static List<Map<String, Object>> validateShifts(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 31,
                "لوحة_ورديات_عمل",
                new String[][]{{"بداية", "start", "num"},
                               {"ساعات", "hours", "num"},
                               {"تمت", "done", "bool"}});
        for (Map<String, Object> row : out) {
            if (num(row.get("بداية")) < 0
                    || num(row.get("بداية")) >= 24)
                throw new RuntimeException("بداية وردية «"
                        + text(row.get("عنوان")) + "» من 0 لـ23");
            if (!(num(row.get("ساعات")) > 0
                    && num(row.get("ساعات")) <= 24))
                throw new RuntimeException("ساعات وردية «"
                        + text(row.get("عنوان")) + "» من 1 لـ24");
        }
        return out;
    }
    private static List<Map<String, Object>> validateMeetings(
            Object value) {
        List<Map<String, Object>> out = titled(value, 0, 50,
                "متتبع_اجتماعات_فريق",
                new String[][]{{"دقائق", "minutes", "num"},
                               {"حضور", "attendees", "num"}});
        for (Map<String, Object> row : out) {
            if (num(row.get("دقائق")) <= 0)
                throw new RuntimeException("دقائق اجتماع «"
                        + text(row.get("عنوان")) + "» لازم موجبة");
            int attendees = num(row.get("حضور")) != 0
                    ? (int) num(row.get("حضور")) : 1;
            if (attendees <= 0) throw new RuntimeException(
                    "حضور اجتماع «" + text(row.get("عنوان"))
                    + "» لازم موجب");
            row.put("حضور", (long) attendees);
        }
        return out;
    }
    private static List<Map<String, Object>> validateMilestones(
            Object value) {
        List<Map<String, Object>> out = titled(value, 1, 30,
                "معالم_مشروع_صغير",
                new String[][]{{"وزن", "weight", "num"},
                               {"نسبة", "percent", "num"}});
        positive(out, "وزن", "معالم_مشروع_صغير");
        for (Map<String, Object> row : out)
            row.put("نسبة", norm(Math.max(0,
                    Math.min(100, num(row.get("نسبة"))))));
        return out;
    }
    private static List<String> validateNames(Object value, int lo,
            int hi, String label, String emptyMsg) {
        List<String> out = new ArrayList<>();
        for (Object item : rawItems(value, lo, hi, label)) {
            String name = text(item).trim();
            if (name.isEmpty() || out.contains(name))
                throw new RuntimeException(emptyMsg);
            out.add(name);
        }
        return out;
    }

    // ---------------- بيت: مؤقت خطوات وصفة ----------------
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> stepsOf(
            Map<String, Object> st) {
        return (List<Map<String, Object>>) st.get("steps");
    }
    private static Map<String, Object> recipeOut(
            Map<String, Object> st) {
        List<Map<String, Object>> steps = stepsOf(st);
        int index = (int) num(st.get("index"));
        double total = 0, done = num(st.get("elapsed"));
        for (int i = 0; i < steps.size(); i++) {
            total += num(steps.get(i).get("دقائق"));
            if (i < index) done += num(steps.get(i).get("دقائق"));
        }
        boolean finished = index >= steps.size();
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("خطوات", copyItems(steps));
        out.put("موضع", (long) Math.min(index, steps.size() - 1));
        out.put("خطوة_حالية", finished ? "خلصت الوصفة"
                : text(steps.get(index).get("عنوان")));
        out.put("منقضي_خطوة", norm(num(st.get("elapsed"))));
        out.put("نسبة", percent(done, total));
        out.put("انتهى", finished);
        return out;
    }
    public static Object recipeStepTimer(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "مؤقت_وصفة_خطوات");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("steps", validateRecipeSteps(a[0]));
        m.put("index", 0L);
        m.put("elapsed", 0L);
        LinearLayout box = shell(parent, "مؤقت_وصفة_خطوات",
                "schedule", "مؤقت خطوات الوصفة", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            Map<String, Object> out = recipeOut(st);
            addBar(body, num(out.get("نسبة")));
            addText(body, text(out.get("خطوة_حالية")) + " — "
                    + text(out.get("نسبة")) + "%", 14f,
                    SahlUI.TEXT, true);
            int index = (int) num(st.get("index"));
            addItemRows(body, stepsOf(st), "check_circle",
                    (item, i) -> (i < index ? "تمت · " : "")
                            + text(item.get("دقائق")) + " دقيقة",
                    null);
            LinearLayout r = pillRow(body);
            addPill(r, "+دقيقة", true,
                    () -> advanceRecipeStep(boxOf(st), 1));
            addPill(r, "اكمل الخطوة", false,
                    () -> completeRecipeStep(boxOf(st)));
            addPill(r, "من الأول", false,
                    () -> resetRecipeTimer(boxOf(st)));
        });
        redraw(st);
        return box;
    }
    public static Object recipeTimerValue(Object view) {
        return recipeOut(handle(view, "مؤقت_وصفة_خطوات",
                "قيمة_مؤقت_وصفة"));
    }
    public static Object advanceRecipeStep(Object view) {
        return advanceRecipeStep(view, 1);
    }
    public static Object advanceRecipeStep(Object view, Object step) {
        Map<String, Object> st = handle(view, "مؤقت_وصفة_خطوات",
                "تقدم_خطوة_وصفة");
        if (num(step) <= 0) throw new RuntimeException(
                "تقدم_خطوة_وصفة الدقائق لازم موجبة");
        List<Map<String, Object>> steps = stepsOf(st);
        int index = (int) num(st.get("index"));
        if (index >= steps.size()) return recipeOut(st);
        double elapsed = num(st.get("elapsed")) + num(step);
        while (index < steps.size()
                && elapsed >= num(steps.get(index).get("دقائق"))) {
            elapsed -= num(steps.get(index).get("دقائق"));
            index++;
        }
        if (index >= steps.size()) elapsed = 0;
        st.put("index", (long) index);
        st.put("elapsed", norm(elapsed));
        Map<String, Object> out = recipeOut(st);
        changed(st, out);
        return out;
    }
    public static Object completeRecipeStep(Object view) {
        Map<String, Object> st = handle(view, "مؤقت_وصفة_خطوات",
                "اكمل_خطوة_وصفة");
        int index = (int) num(st.get("index"));
        if (index < stepsOf(st).size()) {
            st.put("index", (long) (index + 1));
            st.put("elapsed", 0L);
            Map<String, Object> out = recipeOut(st);
            changed(st, out);
            return out;
        }
        return recipeOut(st);
    }
    public static Object currentRecipeStep(Object view) {
        return recipeOut(handle(view, "مؤقت_وصفة_خطوات",
                "خطوة_وصفة_حالية")).get("خطوة_حالية");
    }
    public static Object recipeTimerPercent(Object view) {
        return recipeOut(handle(view, "مؤقت_وصفة_خطوات",
                "نسبة_تقدم_وصفة")).get("نسبة");
    }
    public static Object resetRecipeTimer(Object view) {
        Map<String, Object> st = handle(view, "مؤقت_وصفة_خطوات",
                "صفر_مؤقت_وصفة");
        if (num(st.get("index")) != 0
                || num(st.get("elapsed")) != 0) {
            st.put("index", 0L);
            st.put("elapsed", 0L);
            Map<String, Object> out = recipeOut(st);
            changed(st, out);
            return out;
        }
        return recipeOut(st);
    }

    // ---------------- بيت: مقياس مقادير ----------------
    private static List<Object> scalerOut(Map<String, Object> st) {
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> item : itemsOf(st)) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("عنوان", item.get("عنوان"));
            row.put("كمية", scaleQuantity(item.get("كمية"),
                    st.get("base"), st.get("servings")));
            row.put("وحدة", item.get("وحدة"));
            out.add(row);
        }
        return out;
    }
    public static Object recipeIngredientScaler(ViewGroup parent,
                                                Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "مقياس_مقادير_وصفة");
        double base = a.length > 1 ? num(a[1]) : 4;
        double servings = a.length > 2 ? num(a[2]) : base;
        if (base <= 0 || base > 100) throw new RuntimeException(
                "مقياس_مقادير_وصفة الحصص الأساسية من 1 لـ100");
        if (servings <= 0 || servings > 100)
            throw new RuntimeException(
                    "مقياس_مقادير_وصفة الحصص من 1 لـ100");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validateIngredients(a[0]));
        m.put("base", norm(base));
        m.put("servings", norm(servings));
        LinearLayout box = shell(parent, "مقياس_مقادير_وصفة",
                "calculate", "مقادير الوصفة", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, "لـ" + text(st.get("servings"))
                    + " حصص (الأساس " + text(st.get("base")) + ")",
                    14f, SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "apps", (item, i) ->
                    text(scaleQuantity(item.get("كمية"),
                            st.get("base"), st.get("servings")))
                    + " " + text(item.get("وحدة")), null);
            LinearLayout r = pillRow(body);
            addPill(r, "حصة أقل", false, () -> setRecipeServings(
                    boxOf(st), num(st.get("servings")) - 1));
            addPill(r, "حصة زيادة", true, () -> setRecipeServings(
                    boxOf(st), num(st.get("servings")) + 1));
            addPill(r, "الضعف", false, () -> setRecipeServings(
                    boxOf(st), num(st.get("servings")) * 2));
        });
        redraw(st);
        return box;
    }
    public static Object recipeScalerValue(Object view) {
        return scalerOut(handle(view, "مقياس_مقادير_وصفة",
                "قيمة_مقادير_وصفة"));
    }
    public static Object setRecipeServings(Object view,
                                           Object servings) {
        Map<String, Object> st = handle(view, "مقياس_مقادير_وصفة",
                "عين_حصص_وصفة");
        if (num(servings) <= 0 || num(servings) > 100)
            throw new RuntimeException(
                    "عين_حصص_وصفة الحصص من 1 لـ100");
        if (!norm(num(servings)).equals(st.get("servings"))) {
            st.put("servings", norm(num(servings)));
            List<Object> out = scalerOut(st);
            changed(st, out);
            return out;
        }
        return scalerOut(st);
    }
    public static Object recipeServings(Object view) {
        return handle(view, "مقياس_مقادير_وصفة",
                "حصص_وصفة").get("servings");
    }
    public static Object scaledIngredientQty(Object view,
                                             Object title) {
        Map<String, Object> st = handle(view, "مقياس_مقادير_وصفة",
                "كمية_مكون_مقاسة");
        Map<String, Object> item = itemAt(st, title, "مكون وصفة");
        return scaleQuantity(item.get("كمية"), st.get("base"),
                st.get("servings"));
    }
    public static Object updateRecipeScaler(Object view, Object items) {
        Map<String, Object> st = handle(view, "مقياس_مقادير_وصفة",
                "حدث_مقادير_وصفة");
        st.put("items", validateIngredients(items));
        List<Object> out = scalerOut(st);
        changed(st, out);
        return out;
    }

    // ---------------- بيت: مخزون مطبخ ونباتات ----------------
    public static Object homePantryStock(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "مخزون_مطبخ_بيتي");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validatePantry(a[0]));
        LinearLayout box = shell(parent, "مخزون_مطبخ_بيتي",
                "storage", "مخزون المطبخ", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            List<Object> low = lowPantryItems(boxOf(st));
            addText(body, low.isEmpty() ? "المخزون كفاية"
                    : "ناقص: " + joinNames(low), 14f,
                    SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "storage", (item, i) ->
                    text(item.get("كمية")) + " "
                    + text(item.get("وحدة")) + " · "
                    + text(stockStatus(item.get("كمية"),
                            item.get("حد"))),
                    idx -> restockPantry(boxOf(st), (long) idx, 1));
            addText(body, "اضغط عنصراً لتزويده واحدة", 12.5f,
                    SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    private static String joinNames(List<Object> names) {
        StringBuilder sb = new StringBuilder();
        for (Object n : names) {
            if (sb.length() > 0) sb.append("، ");
            sb.append(text(n));
        }
        return sb.toString();
    }
    public static Object pantryValue(Object view) {
        return copyItems(itemsOf(handle(view, "مخزون_مطبخ_بيتي",
                "قيمة_مخزون_مطبخ")));
    }
    private static Object pantryChange(Object view, Object title,
            Object amount, int sign, String name) {
        Map<String, Object> st = handle(view, "مخزون_مطبخ_بيتي",
                name);
        if (num(amount) <= 0) throw new RuntimeException(
                name + " الكمية لازم موجبة");
        Map<String, Object> item = itemAt(st, title, "عنصر مخزون");
        Object next = norm(Math.max(0,
                num(item.get("كمية")) + sign * num(amount)));
        if (!next.equals(item.get("كمية"))) {
            item.put("كمية", next);
            List<Object> out = copyItems(itemsOf(st));
            changed(st, out);
            return out;
        }
        return copyItems(itemsOf(st));
    }
    public static Object consumePantry(Object view, Object title,
                                       Object amount) {
        return pantryChange(view, title, amount, -1,
                "استهلك_مخزون_مطبخ");
    }
    public static Object restockPantry(Object view, Object title,
                                       Object amount) {
        return pantryChange(view, title, amount, 1,
                "زود_مخزون_مطبخ");
    }
    public static List<Object> lowPantryItems(Object view) {
        Map<String, Object> st = handle(view, "مخزون_مطبخ_بيتي",
                "عناصر_ناقصة_مطبخ");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> item : itemsOf(st))
            if (num(item.get("كمية")) <= num(item.get("حد")))
                out.add(item.get("عنوان"));
        return out;
    }
    public static Object updatePantry(Object view, Object items) {
        Map<String, Object> st = handle(view, "مخزون_مطبخ_بيتي",
                "حدث_مخزون_مطبخ");
        st.put("items", validatePantry(items));
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }
    public static Object homePlantTracker(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "متتبع_نباتات_بيت");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validatePlants(a[0]));
        LinearLayout box = shell(parent, "متتبع_نباتات_بيت",
                "favorite", "نباتات البيت", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            List<Object> due = plantsNeedingWater(boxOf(st));
            addText(body, due.isEmpty() ? "مافيش نبات عطشان"
                    : "محتاج ري: " + joinNames(due), 14f,
                    SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "favorite", (item, i) ->
                    "كل " + text(item.get("كل_أيام")) + " أيام · من "
                    + text(item.get("منذ_أيام")) + " يوم",
                    idx -> waterPlant(boxOf(st), (long) idx));
            LinearLayout r = pillRow(body);
            addPill(r, "يوم جديد", true,
                    () -> advancePlantDays(boxOf(st), 1));
            addText(body, "اضغط نباتاً بعد سقيه", 12.5f,
                    SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object plantsValue(Object view) {
        return copyItems(itemsOf(handle(view, "متتبع_نباتات_بيت",
                "قيمة_نباتات_بيت")));
    }
    public static Object waterPlant(Object view, Object title) {
        Map<String, Object> st = handle(view, "متتبع_نباتات_بيت",
                "اسق_نبات_بيت");
        Map<String, Object> item = itemAt(st, title, "نبات");
        if (num(item.get("منذ_أيام")) != 0) {
            item.put("منذ_أيام", 0L);
            List<Object> out = copyItems(itemsOf(st));
            changed(st, out);
            return out;
        }
        return copyItems(itemsOf(st));
    }
    public static Object advancePlantDays(Object view) {
        return advancePlantDays(view, 1);
    }
    public static Object advancePlantDays(Object view, Object days) {
        Map<String, Object> st = handle(view, "متتبع_نباتات_بيت",
                "قدم_يوم_نباتات");
        int d = (int) num(days);
        if (d <= 0) throw new RuntimeException(
                "قدم_يوم_نباتات الأيام لازم موجبة");
        for (Map<String, Object> item : itemsOf(st))
            item.put("منذ_أيام",
                    (long) (num(item.get("منذ_أيام")) + d));
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }
    public static List<Object> plantsNeedingWater(Object view) {
        Map<String, Object> st = handle(view, "متتبع_نباتات_بيت",
                "نباتات_محتاجة_ري");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> item : itemsOf(st))
            if (num(item.get("منذ_أيام"))
                    >= num(item.get("كل_أيام")))
                out.add(item.get("عنوان"));
        return out;
    }
    public static Object updatePlants(Object view, Object items) {
        Map<String, Object> st = handle(view, "متتبع_نباتات_بيت",
                "حدث_نباتات_بيت");
        st.put("items", validatePlants(items));
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }

    // ---------------- تسوق: سلة شراء ----------------
    public static Object smartShoppingCart(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 0, 1, "سلة_شراء_ذكية");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", a.length > 0 ? validateCart(a[0])
                : new ArrayList<>());
        LinearLayout box = shell(parent, "سلة_شراء_ذكية",
                "apps", "سلة الشراء", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, itemsOf(st).isEmpty() ? "السلة فاضية"
                    : text(cartItemCount(boxOf(st))) + " قطعة — "
                    + text(cartTotal(boxOf(st))) + " جنيه",
                    14f, SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "apps", (item, i) ->
                    text(item.get("كمية")) + " × "
                    + text(item.get("سعر")) + " جنيه",
                    idx -> {
                        Map<String, Object> item =
                                itemsOf(st).get(idx);
                        setCartQty(boxOf(st), (long) idx,
                                num(item.get("كمية")) + 1);
                    });
            LinearLayout r = pillRow(body);
            addPill(r, "افرغ السلة", false,
                    () -> clearCart(boxOf(st)));
            addText(body, "اضغط منتجاً لزيادة كميته", 12.5f,
                    SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object cartValue(Object view) {
        return copyItems(itemsOf(handle(view, "سلة_شراء_ذكية",
                "قيمة_سلة_شراء")));
    }
    public static Object addToCart(Object view, Object title,
                                   Object price) {
        return addToCart(view, title, price, 1);
    }
    public static Object addToCart(Object view, Object title,
                                   Object price, Object qtyValue) {
        Map<String, Object> st = handle(view, "سلة_شراء_ذكية",
                "ضف_للسلة");
        String name = text(title).trim();
        int qty = (int) num(qtyValue);
        if (name.isEmpty()) throw new RuntimeException(
                "ضف_للسلة اسم المنتج فاضي");
        if (num(price) < 0) throw new RuntimeException(
                "ضف_للسلة السعر ماينفعش سالب");
        if (qty <= 0) throw new RuntimeException(
                "ضف_للسلة الكمية لازم موجبة");
        for (Map<String, Object> item : itemsOf(st)) {
            if (name.equals(item.get("عنوان"))) {
                item.put("كمية",
                        (long) (num(item.get("كمية")) + qty));
                item.put("سعر", norm(num(price)));
                List<Object> out = copyItems(itemsOf(st));
                changed(st, out);
                return out;
            }
        }
        if (itemsOf(st).size() >= 50) throw new RuntimeException(
                "سلة_شراء_ذكية آخرها 50 منتجاً");
        Map<String, Object> item = new LinkedHashMap<>();
        item.put("عنوان", name);
        item.put("سعر", norm(num(price)));
        item.put("كمية", (long) qty);
        itemsOf(st).add(item);
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }
    public static Object setCartQty(Object view, Object title,
                                    Object qtyValue) {
        Map<String, Object> st = handle(view, "سلة_شراء_ذكية",
                "عين_كمية_سلة");
        int qty = (int) num(qtyValue);
        if (qty < 0) throw new RuntimeException(
                "عين_كمية_سلة الكمية ماينفعش سالبة");
        Map<String, Object> item = itemAt(st, title, "منتج سلة");
        if (qty == 0) {
            itemsOf(st).remove(item);
            List<Object> out = copyItems(itemsOf(st));
            changed(st, out);
            return out;
        }
        if (num(item.get("كمية")) != qty) {
            item.put("كمية", (long) qty);
            List<Object> out = copyItems(itemsOf(st));
            changed(st, out);
            return out;
        }
        return copyItems(itemsOf(st));
    }
    public static Object removeFromCart(Object view, Object title) {
        Map<String, Object> st = handle(view, "سلة_شراء_ذكية",
                "احذف_من_سلة");
        itemsOf(st).remove(itemAt(st, title, "منتج سلة"));
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }
    public static Object cartTotal(Object view) {
        Map<String, Object> st = handle(view, "سلة_شراء_ذكية",
                "مجموع_سلة_شراء");
        double total = 0;
        for (Map<String, Object> item : itemsOf(st))
            total += num(item.get("سعر")) * num(item.get("كمية"));
        return round2(total);
    }
    public static Object cartItemCount(Object view) {
        Map<String, Object> st = handle(view, "سلة_شراء_ذكية",
                "عدد_قطع_سلة");
        long count = 0;
        for (Map<String, Object> item : itemsOf(st))
            count += (long) num(item.get("كمية"));
        return count;
    }
    public static Object clearCart(Object view) {
        Map<String, Object> st = handle(view, "سلة_شراء_ذكية",
                "افرغ_سلة_شراء");
        if (!itemsOf(st).isEmpty()) {
            st.put("items", new ArrayList<>());
            List<Object> out = copyItems(itemsOf(st));
            changed(st, out);
            return out;
        }
        return copyItems(itemsOf(st));
    }

    // ---------------- تسوق: متتبع توصيل ----------------
    @SuppressWarnings("unchecked")
    private static List<String> stagesOf(Map<String, Object> st) {
        return (List<String>) st.get("stages");
    }
    private static Map<String, Object> deliveryOut(
            Map<String, Object> st) {
        List<String> stages = stagesOf(st);
        int index = (int) num(st.get("index"));
        int last = stages.size() - 1;
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", st.get("title"));
        out.put("مراحل", new ArrayList<>(stages));
        out.put("موضع", (long) index);
        out.put("مرحلة_حالية", stages.get(index));
        out.put("نسبة", percent(index, last));
        out.put("وصل", index >= last);
        return out;
    }
    public static Object deliveryOrderTracker(ViewGroup parent,
                                              Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 3, "متتبع_طلب_توصيل");
        List<String> stages = validateNames(a[1], 2, 12,
                "متتبع_طلب_توصيل", "مراحل التوصيل فاضية أو مكررة");
        int index = a.length > 2 ? (int) num(a[2]) : 0;
        index = Math.max(0, Math.min(stages.size() - 1, index));
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("title", text(a[0]));
        m.put("stages", stages);
        m.put("index", (long) index);
        LinearLayout box = shell(parent, "متتبع_طلب_توصيل",
                "directions_car", text(a[0]), m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            Map<String, Object> out = deliveryOut(st);
            addBar(body, num(out.get("نسبة")));
            addText(body, text(out.get("مرحلة_حالية")) + " — "
                    + text(out.get("نسبة")) + "%", 14f,
                    SahlUI.TEXT, true);
            int current = (int) num(st.get("index"));
            List<Map<String, Object>> rows = new ArrayList<>();
            for (String stage : stagesOf(st)) {
                Map<String, Object> rowMap = new LinkedHashMap<>();
                rowMap.put("عنوان", stage);
                rows.add(rowMap);
            }
            addItemRows(body, rows, "check_circle",
                    (item, i) -> i < current ? "تمت"
                            : i == current ? "دلوقتي" : "جاية",
                    idx -> setDeliveryStage(boxOf(st), (long) idx));
            LinearLayout r = pillRow(body);
            addPill(r, "المرحلة الجاية", true,
                    () -> advanceDelivery(boxOf(st)));
        });
        redraw(st);
        return box;
    }
    public static Object deliveryValue(Object view) {
        return deliveryOut(handle(view, "متتبع_طلب_توصيل",
                "قيمة_طلب_توصيل"));
    }
    private static Object deliverySet(Map<String, Object> st,
                                      int index) {
        int next = Math.max(0,
                Math.min(stagesOf(st).size() - 1, index));
        if (next != (int) num(st.get("index"))) {
            st.put("index", (long) next);
            Map<String, Object> out = deliveryOut(st);
            changed(st, out);
            return out;
        }
        return deliveryOut(st);
    }
    public static Object advanceDelivery(Object view) {
        Map<String, Object> st = handle(view, "متتبع_طلب_توصيل",
                "تقدم_طلب_توصيل");
        return deliverySet(st, (int) num(st.get("index")) + 1);
    }
    public static Object setDeliveryStage(Object view, Object stage) {
        Map<String, Object> st = handle(view, "متتبع_طلب_توصيل",
                "عين_مرحلة_طلب");
        return deliverySet(st,
                indexOf(stagesOf(st), stage, "مرحلة توصيل"));
    }
    public static Object currentDeliveryStage(Object view) {
        return deliveryOut(handle(view, "متتبع_طلب_توصيل",
                "مرحلة_طلب_حالية")).get("مرحلة_حالية");
    }
    public static Object deliveryPercent(Object view) {
        return deliveryOut(handle(view, "متتبع_طلب_توصيل",
                "نسبة_طلب_توصيل")).get("نسبة");
    }
    public static Object isDeliveryDone(Object view) {
        return deliveryOut(handle(view, "متتبع_طلب_توصيل",
                "هل_وصل_طلب")).get("وصل");
    }

    // ---------------- تسوق: أسعار وكوبونات ----------------
    private static List<Object> pricesOut(Map<String, Object> st) {
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> item : itemsOf(st)) {
            Map<String, Object> row = new LinkedHashMap<>(item);
            row.put("مجموع", offerTotal(item.get("سعر"),
                    item.get("شحن")));
            out.add(row);
        }
        return out;
    }
    public static Object productPriceCompare(ViewGroup parent,
                                             Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "مقارن_أسعار_منتج");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validatePriceOffers(a[0]));
        LinearLayout box = shell(parent, "مقارن_أسعار_منتج",
                "search", "مقارن أسعار المنتج", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, "الأفضل: "
                    + text(bestPriceOffer(boxOf(st)))
                    + " — توفر " + text(priceCompareSaving(boxOf(st)))
                    + " جنيه", 14f, SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "star", (item, i) ->
                    text(item.get("سعر")) + " + شحن "
                    + text(item.get("شحن")) + " = "
                    + text(offerTotal(item.get("سعر"),
                            item.get("شحن"))), null);
        });
        redraw(st);
        return box;
    }
    public static Object priceCompareValue(Object view) {
        return pricesOut(handle(view, "مقارن_أسعار_منتج",
                "قيمة_مقارنة_أسعار"));
    }
    public static Object bestPriceOffer(Object view) {
        Map<String, Object> st = handle(view, "مقارن_أسعار_منتج",
                "افضل_سعر_منتج");
        Map<String, Object> best = null;
        for (Map<String, Object> item : itemsOf(st))
            if (best == null || num(offerTotal(item.get("سعر"),
                    item.get("شحن"))) < num(offerTotal(
                    best.get("سعر"), best.get("شحن"))))
                best = item;
        return best.get("عنوان");
    }
    public static Object priceOfferTotal(Object view, Object title) {
        Map<String, Object> st = handle(view, "مقارن_أسعار_منتج",
                "مجموع_عرض_منتج");
        Map<String, Object> item = itemAt(st, title, "عرض سعر");
        return offerTotal(item.get("سعر"), item.get("شحن"));
    }
    public static Object priceCompareSaving(Object view) {
        Map<String, Object> st = handle(view, "مقارن_أسعار_منتج",
                "وفر_مقارنة_أسعار");
        double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
        for (Map<String, Object> item : itemsOf(st)) {
            double total = num(offerTotal(item.get("سعر"),
                    item.get("شحن")));
            lo = Math.min(lo, total);
            hi = Math.max(hi, total);
        }
        return round2(hi - lo);
    }
    public static Object updatePriceCompare(Object view,
                                            Object items) {
        Map<String, Object> st = handle(view, "مقارن_أسعار_منتج",
                "حدث_مقارنة_أسعار");
        st.put("items", validatePriceOffers(items));
        List<Object> out = pricesOut(st);
        changed(st, out);
        return out;
    }
    public static Object storeCouponWallet(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "محفظة_كوبونات_خصم");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validateCoupons(a[0]));
        LinearLayout box = shell(parent, "محفظة_كوبونات_خصم",
                "star", "محفظة كوبونات الخصم", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addItemRows(body, itemsOf(st), "star", (item, i) ->
                    text(item.get("نسبة")) + "% من "
                    + text(item.get("حد_أدنى")) + " جنيه"
                    + (Boolean.TRUE.equals(item.get("مستخدم"))
                            ? " · مستخدم" : ""),
                    idx -> useCoupon(boxOf(st), (long) idx));
            addText(body, "اضغط كوبوناً لتعليمه مستخدماً", 12.5f,
                    SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object couponsValue(Object view) {
        return copyItems(itemsOf(handle(view, "محفظة_كوبونات_خصم",
                "قيمة_كوبونات_خصم")));
    }
    private static Map<String, Object> bestCouponItem(
            Map<String, Object> st, Object amount) {
        Map<String, Object> best = null;
        for (Map<String, Object> item : itemsOf(st)) {
            if (Boolean.TRUE.equals(item.get("مستخدم"))) continue;
            if (num(amount) < num(item.get("حد_أدنى"))) continue;
            if (best == null
                    || num(item.get("نسبة")) > num(best.get("نسبة")))
                best = item;
        }
        return best;
    }
    public static Object bestCoupon(Object view, Object amount) {
        Map<String, Object> st = handle(view, "محفظة_كوبونات_خصم",
                "افضل_كوبون_خصم");
        Map<String, Object> item = bestCouponItem(st, amount);
        return item == null ? "" : item.get("عنوان");
    }
    public static Object bestCouponDiscount(Object view,
                                            Object amount) {
        Map<String, Object> st = handle(view, "محفظة_كوبونات_خصم",
                "خصم_افضل_كوبون");
        Map<String, Object> item = bestCouponItem(st, amount);
        return item == null ? 0L
                : discountAmount(amount, item.get("نسبة"));
    }
    public static Object useCoupon(Object view, Object code) {
        Map<String, Object> st = handle(view, "محفظة_كوبونات_خصم",
                "استخدم_كوبون_خصم");
        Map<String, Object> item = itemAt(st, code, "كوبون");
        if (!Boolean.TRUE.equals(item.get("مستخدم"))) {
            item.put("مستخدم", true);
            List<Object> out = copyItems(itemsOf(st));
            changed(st, out);
            return out;
        }
        return copyItems(itemsOf(st));
    }
    public static Object updateCoupons(Object view, Object items) {
        Map<String, Object> st = handle(view, "محفظة_كوبونات_خصم",
                "حدث_كوبونات_خصم");
        st.put("items", validateCoupons(items));
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }

    // ---------------- مجتمع: فعاليات ومتطوعين ----------------
    public static Object neighborhoodEventsBoard(ViewGroup parent,
                                                 Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_فعاليات_حي");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validateEvents(a[0]));
        LinearLayout box = shell(parent, "لوحة_فعاليات_حي",
                "location_on", "فعاليات الحي", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addItemRows(body, itemsOf(st), "location_on",
                    (item, i) -> text(item.get("يوم")) + " · باقي "
                    + text(num(item.get("مقاعد"))
                            - num(item.get("محجوز"))) + " مقعد",
                    idx -> bookEvent(boxOf(st), (long) idx, 1));
            addText(body, "اضغط فعالية لحجز مقعد", 12.5f,
                    SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object eventsValue(Object view) {
        return copyItems(itemsOf(handle(view, "لوحة_فعاليات_حي",
                "قيمة_فعاليات_حي")));
    }
    private static Object eventChange(Object view, Object title,
            Object seatsValue, int sign, String name) {
        Map<String, Object> st = handle(view, "لوحة_فعاليات_حي",
                name);
        int seats = (int) num(seatsValue);
        if (seats <= 0) throw new RuntimeException(
                name + " المقاعد لازم موجبة");
        Map<String, Object> item = itemAt(st, title, "فعالية");
        long next = (long) num(item.get("محجوز")) + sign * seats;
        if (next > num(item.get("مقاعد")))
            throw new RuntimeException("فعالية «"
                    + text(item.get("عنوان"))
                    + "» مافيهاش مقاعد كفاية");
        if (next < 0) throw new RuntimeException("حجز فعالية «"
                + text(item.get("عنوان")) + "» أقل من الملغي");
        item.put("محجوز", next);
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }
    public static Object bookEvent(Object view, Object title) {
        return bookEvent(view, title, 1);
    }
    public static Object bookEvent(Object view, Object title,
                                   Object seats) {
        return eventChange(view, title, seats, 1, "احجز_فعالية_حي");
    }
    public static Object cancelEventBooking(Object view,
                                            Object title) {
        return cancelEventBooking(view, title, 1);
    }
    public static Object cancelEventBooking(Object view,
            Object title, Object seats) {
        return eventChange(view, title, seats, -1,
                "الغ_حجز_فعالية");
    }
    public static Object eventSeatsLeft(Object view, Object title) {
        Map<String, Object> st = handle(view, "لوحة_فعاليات_حي",
                "مقاعد_باقية_فعالية");
        Map<String, Object> item = itemAt(st, title, "فعالية");
        return (long) (num(item.get("مقاعد"))
                - num(item.get("محجوز")));
    }
    public static List<Object> availableEvents(Object view) {
        Map<String, Object> st = handle(view, "لوحة_فعاليات_حي",
                "فعاليات_متاحة_حي");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> item : itemsOf(st))
            if (num(item.get("محجوز")) < num(item.get("مقاعد")))
                out.add(item.get("عنوان"));
        return out;
    }
    public static Object volunteerShiftBoard(ViewGroup parent,
                                             Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_متطوعين_مبادرة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validateVolunteers(a[0]));
        LinearLayout box = shell(parent, "لوحة_متطوعين_مبادرة",
                "person", "متطوعين المبادرة", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, num(volunteerPercent(boxOf(st))));
            addText(body, "اكتمل " + text(volunteerPercent(boxOf(st)))
                    + "% من المتطوعين", 14f, SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "person", (item, i) ->
                    text(item.get("منضم")) + " / "
                    + text(item.get("مطلوب")),
                    idx -> joinVolunteer(boxOf(st), (long) idx));
            addText(body, "اضغط مبادرة للانضمام", 12.5f,
                    SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object volunteersValue(Object view) {
        return copyItems(itemsOf(handle(view,
                "لوحة_متطوعين_مبادرة", "قيمة_متطوعين_مبادرة")));
    }
    private static Object volunteerChange(Object view, Object title,
                                          int sign, String name) {
        Map<String, Object> st = handle(view,
                "لوحة_متطوعين_مبادرة", name);
        Map<String, Object> item = itemAt(st, title, "مبادرة");
        long next = (long) num(item.get("منضم")) + sign;
        if (next > num(item.get("مطلوب")))
            throw new RuntimeException("مبادرة «"
                    + text(item.get("عنوان")) + "» اكتملت خلاص");
        if (next < 0) throw new RuntimeException("مبادرة «"
                + text(item.get("عنوان")) + "» مافيهاش منضم يسيب");
        item.put("منضم", next);
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }
    public static Object joinVolunteer(Object view, Object title) {
        return volunteerChange(view, title, 1, "انضم_تطوع_مبادرة");
    }
    public static Object leaveVolunteer(Object view, Object title) {
        return volunteerChange(view, title, -1, "سيب_تطوع_مبادرة");
    }
    public static Object volunteerPercent(Object view) {
        Map<String, Object> st = handle(view,
                "لوحة_متطوعين_مبادرة", "نسبة_تقدم_تطوع");
        double joined = 0, needed = 0;
        for (Map<String, Object> item : itemsOf(st)) {
            joined += num(item.get("منضم"));
            needed += num(item.get("مطلوب"));
        }
        return percent(joined, needed);
    }
    public static List<Object> completedInitiatives(Object view) {
        Map<String, Object> st = handle(view,
                "لوحة_متطوعين_مبادرة", "مبادرات_اكتملت");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> item : itemsOf(st))
            if (num(item.get("منضم")) >= num(item.get("مطلوب")))
                out.add(item.get("عنوان"));
        return out;
    }

    // ---------------- مجتمع: استطلاع وخدمات ----------------
    @SuppressWarnings("unchecked")
    private static List<String> optionsOf(Map<String, Object> st) {
        return (List<String>) st.get("options");
    }
    @SuppressWarnings("unchecked")
    private static List<Long> votesOf(Map<String, Object> st) {
        return (List<Long>) st.get("votes");
    }
    private static Map<String, Object> pollOut(
            Map<String, Object> st) {
        long total = 0, best = -1;
        int winner = -1;
        List<Long> votes = votesOf(st);
        for (int i = 0; i < votes.size(); i++) {
            total += votes.get(i);
            if (votes.get(i) > best) {
                best = votes.get(i);
                winner = i;
            }
        }
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("سؤال", st.get("question"));
        out.put("خيارات", new ArrayList<>(optionsOf(st)));
        out.put("أصوات", new ArrayList<>(votes));
        out.put("مجموع", total);
        out.put("فائز", total > 0 ? optionsOf(st).get(winner) : "");
        return out;
    }
    public static Object communityPoll(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 3, "استطلاع_مجتمع_محلي");
        List<String> options = validateNames(a[1], 2, 8,
                "استطلاع_مجتمع_محلي",
                "خيارات الاستطلاع فاضية أو مكررة");
        List<Long> votes = new ArrayList<>();
        for (int i = 0; i < options.size(); i++) votes.add(0L);
        if (a.length > 2) {
            List<Object> raw = listOf(a[2]);
            if (raw == null || raw.size() != options.size())
                throw new RuntimeException(
                        "استطلاع_مجتمع_محلي الأصوات لازم بعدد الخيارات");
            votes.clear();
            for (Object v : raw) {
                long count = (long) num(v);
                if (count < 0) throw new RuntimeException(
                        "أصوات الاستطلاع ماينفعش سالبة");
                votes.add(count);
            }
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("question", text(a[0]));
        m.put("options", options);
        m.put("votes", votes);
        LinearLayout box = shell(parent, "استطلاع_مجتمع_محلي",
                "chat", text(a[0]), m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            Map<String, Object> out = pollOut(st);
            addText(body, num(out.get("مجموع")) == 0
                    ? "لسه مافيش أصوات"
                    : "الفائز دلوقتي: " + text(out.get("فائز"))
                    + " (" + text(out.get("مجموع")) + " صوت)",
                    14f, SahlUI.TEXT, true);
            List<Map<String, Object>> rows = new ArrayList<>();
            for (String option : optionsOf(st)) {
                Map<String, Object> rowMap = new LinkedHashMap<>();
                rowMap.put("عنوان", option);
                rows.add(rowMap);
            }
            addItemRows(body, rows, "thumb_up", (item, i) ->
                    text(votesOf(st).get(i)) + " صوت · "
                    + text(votePercent(votesOf(st).get(i),
                            out.get("مجموع"))) + "%",
                    idx -> votePoll(boxOf(st), (long) idx));
            LinearLayout r = pillRow(body);
            addPill(r, "استطلاع جديد", false,
                    () -> resetPoll(boxOf(st)));
        });
        redraw(st);
        return box;
    }
    public static Object pollValue(Object view) {
        return pollOut(handle(view, "استطلاع_مجتمع_محلي",
                "قيمة_استطلاع_مجتمع"));
    }
    public static Object votePoll(Object view, Object option) {
        Map<String, Object> st = handle(view, "استطلاع_مجتمع_محلي",
                "صوت_استطلاع_مجتمع");
        int idx = indexOf(optionsOf(st), option, "خيار استطلاع");
        votesOf(st).set(idx, votesOf(st).get(idx) + 1);
        Map<String, Object> out = pollOut(st);
        changed(st, out);
        return out;
    }
    public static Object pollTotalVotes(Object view) {
        Map<String, Object> st = handle(view, "استطلاع_مجتمع_محلي",
                "مجموع_اصوات_استطلاع");
        long total = 0;
        for (long v : votesOf(st)) total += v;
        return total;
    }
    public static Object pollWinner(Object view) {
        return pollOut(handle(view, "استطلاع_مجتمع_محلي",
                "فائز_استطلاع_مجتمع")).get("فائز");
    }
    public static Object pollOptionPercent(Object view,
                                           Object option) {
        Map<String, Object> st = handle(view, "استطلاع_مجتمع_محلي",
                "نسبة_خيار_استطلاع");
        int idx = indexOf(optionsOf(st), option, "خيار استطلاع");
        return votePercent(votesOf(st).get(idx),
                pollTotalVotes(view));
    }
    public static Object resetPoll(Object view) {
        Map<String, Object> st = handle(view, "استطلاع_مجتمع_محلي",
                "صفر_استطلاع_مجتمع");
        boolean any = false;
        for (long v : votesOf(st)) if (v != 0) any = true;
        if (any) {
            for (int i = 0; i < votesOf(st).size(); i++)
                votesOf(st).set(i, 0L);
            Map<String, Object> out = pollOut(st);
            changed(st, out);
            return out;
        }
        return pollOut(st);
    }
    public static Object localServicesDirectory(ViewGroup parent,
                                                Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "دليل_خدمات_حي");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validateServices(a[0]));
        LinearLayout box = shell(parent, "دليل_خدمات_حي",
                "location_on", "خدمات الحي", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, "الأفضل: " + text(bestService(boxOf(st)))
                    + " · الأقرب: " + text(nearestService(boxOf(st))),
                    14f, SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "location_on",
                    (item, i) -> text(item.get("فئة")) + " · "
                    + text(item.get("تقييم")) + " · "
                    + text(item.get("مسافة")) + " كم", null);
        });
        redraw(st);
        return box;
    }
    public static Object servicesValue(Object view) {
        return copyItems(itemsOf(handle(view, "دليل_خدمات_حي",
                "قيمة_خدمات_حي")));
    }
    public static List<Object> servicesByCategory(Object view,
                                                  Object category) {
        Map<String, Object> st = handle(view, "دليل_خدمات_حي",
                "خدمات_حسب_فئة");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> item : itemsOf(st))
            if (text(category).trim().equals(item.get("فئة")))
                out.add(item.get("عنوان"));
        return out;
    }
    public static Object bestService(Object view) {
        Map<String, Object> st = handle(view, "دليل_خدمات_حي",
                "افضل_خدمة_حي");
        Map<String, Object> best = null;
        for (Map<String, Object> item : itemsOf(st))
            if (best == null
                    || num(item.get("تقييم")) > num(best.get("تقييم"))
                    || num(item.get("تقييم")) == num(best.get("تقييم"))
                    && num(item.get("مسافة")) < num(best.get("مسافة")))
                best = item;
        return best.get("عنوان");
    }
    public static Object nearestService(Object view) {
        Map<String, Object> st = handle(view, "دليل_خدمات_حي",
                "اقرب_خدمة_حي");
        Map<String, Object> best = null;
        for (Map<String, Object> item : itemsOf(st))
            if (best == null
                    || num(item.get("مسافة")) < num(best.get("مسافة"))
                    || num(item.get("مسافة")) == num(best.get("مسافة"))
                    && num(item.get("تقييم")) > num(best.get("تقييم")))
                best = item;
        return best.get("عنوان");
    }
    public static Object updateServices(Object view, Object items) {
        Map<String, Object> st = handle(view, "دليل_خدمات_حي",
                "حدث_خدمات_حي");
        st.put("items", validateServices(items));
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }

    // ---------------- عمل: ورديات واجتماعات ----------------
    public static Object workShiftBoard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_ورديات_عمل");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validateShifts(a[0]));
        LinearLayout box = shell(parent, "لوحة_ورديات_عمل",
                "schedule", "ورديات العمل", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, num(shiftsPercent(boxOf(st))));
            addText(body, "منجز " + text(shiftsDoneHours(boxOf(st)))
                    + " من " + text(shiftsTotalHours(boxOf(st)))
                    + " ساعة", 14f, SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "schedule", (item, i) ->
                    text(item.get("بداية")) + " ← "
                    + text(shiftEndHour(item.get("بداية"),
                            item.get("ساعات"))) + " · "
                    + text(item.get("ساعات")) + " ساعات"
                    + (Boolean.TRUE.equals(item.get("تمت"))
                            ? " · تمت" : ""),
                    idx -> toggleShift(boxOf(st), (long) idx));
            addText(body, "اضغط وردية لتعليمها تمت", 12.5f,
                    SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object shiftsValue(Object view) {
        return copyItems(itemsOf(handle(view, "لوحة_ورديات_عمل",
                "قيمة_ورديات_عمل")));
    }
    public static Object toggleShift(Object view, Object title) {
        Map<String, Object> st = handle(view, "لوحة_ورديات_عمل",
                "بدل_وردية_عمل");
        Map<String, Object> item = itemAt(st, title, "وردية");
        item.put("تمت", !Boolean.TRUE.equals(item.get("تمت")));
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }
    public static Object shiftsTotalHours(Object view) {
        Map<String, Object> st = handle(view, "لوحة_ورديات_عمل",
                "مجموع_ساعات_ورديات");
        double total = 0;
        for (Map<String, Object> item : itemsOf(st))
            total += num(item.get("ساعات"));
        return norm(total);
    }
    public static Object shiftsDoneHours(Object view) {
        Map<String, Object> st = handle(view, "لوحة_ورديات_عمل",
                "ساعات_منجزة_ورديات");
        double total = 0;
        for (Map<String, Object> item : itemsOf(st))
            if (Boolean.TRUE.equals(item.get("تمت")))
                total += num(item.get("ساعات"));
        return norm(total);
    }
    public static Object shiftsPercent(Object view) {
        return percent(num(shiftsDoneHours(view)),
                num(shiftsTotalHours(view)));
    }
    public static Object teamMeetingTracker(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 0, 1, "متتبع_اجتماعات_فريق");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", a.length > 0 ? validateMeetings(a[0])
                : new ArrayList<>());
        LinearLayout box = shell(parent, "متتبع_اجتماعات_فريق",
                "person", "اجتماعات الفريق", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, itemsOf(st).isEmpty()
                    ? "مافيش اجتماعات مسجلة"
                    : text(meetingsTotalMinutes(boxOf(st)))
                    + " دقيقة · "
                    + text(meetingsPersonHours(boxOf(st)))
                    + " ساعة-شخص", 14f, SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "person", (item, i) ->
                    text(item.get("دقائق")) + " دقيقة · "
                    + text(item.get("حضور")) + " حاضر", null);
        });
        redraw(st);
        return box;
    }
    public static Object meetingsValue(Object view) {
        return copyItems(itemsOf(handle(view, "متتبع_اجتماعات_فريق",
                "قيمة_اجتماعات_فريق")));
    }
    public static Object addMeeting(Object view, Object title,
                                    Object minutes) {
        return addMeeting(view, title, minutes, 1);
    }
    public static Object addMeeting(Object view, Object title,
            Object minutes, Object attendeesValue) {
        Map<String, Object> st = handle(view, "متتبع_اجتماعات_فريق",
                "ضف_اجتماع_فريق");
        String name = text(title).trim();
        int attendees = (int) num(attendeesValue);
        if (name.isEmpty()) throw new RuntimeException(
                "ضف_اجتماع_فريق اسم الاجتماع فاضي");
        for (Map<String, Object> item : itemsOf(st))
            if (name.equals(item.get("عنوان")))
                throw new RuntimeException(
                        "اجتماع «" + name + "» موجود خلاص");
        if (num(minutes) <= 0) throw new RuntimeException(
                "ضف_اجتماع_فريق الدقائق لازم موجبة");
        if (attendees <= 0) throw new RuntimeException(
                "ضف_اجتماع_فريق الحضور لازم موجب");
        if (itemsOf(st).size() >= 50) throw new RuntimeException(
                "متتبع_اجتماعات_فريق آخره 50 اجتماعاً");
        Map<String, Object> item = new LinkedHashMap<>();
        item.put("عنوان", name);
        item.put("دقائق", norm(num(minutes)));
        item.put("حضور", (long) attendees);
        itemsOf(st).add(item);
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }
    public static Object meetingsTotalMinutes(Object view) {
        Map<String, Object> st = handle(view, "متتبع_اجتماعات_فريق",
                "مجموع_دقائق_اجتماعات");
        double total = 0;
        for (Map<String, Object> item : itemsOf(st))
            total += num(item.get("دقائق"));
        return norm(total);
    }
    public static Object meetingsPersonHours(Object view) {
        Map<String, Object> st = handle(view, "متتبع_اجتماعات_فريق",
                "ساعات_اشخاص_اجتماعات");
        double total = 0;
        for (Map<String, Object> item : itemsOf(st))
            total += num(item.get("دقائق")) * num(item.get("حضور"));
        return round1(total / 60);
    }
    public static Object longestMeeting(Object view) {
        Map<String, Object> st = handle(view, "متتبع_اجتماعات_فريق",
                "اطول_اجتماع_فريق");
        Map<String, Object> best = null;
        for (Map<String, Object> item : itemsOf(st))
            if (best == null
                    || num(item.get("دقائق")) > num(best.get("دقائق")))
                best = item;
        return best == null ? "" : best.get("عنوان");
    }

    // ---------------- عمل: معالم مشروع وحضور ----------------
    public static Object projectMilestones(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "معالم_مشروع_صغير");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validateMilestones(a[0]));
        LinearLayout box = shell(parent, "معالم_مشروع_صغير",
                "bolt", "معالم المشروع", m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, num(projectWeightedPercent(boxOf(st))));
            addText(body, "تقدم المشروع "
                    + text(projectWeightedPercent(boxOf(st)))
                    + "% — الحالي: "
                    + text(currentMilestone(boxOf(st))),
                    14f, SahlUI.TEXT, true);
            addItemRows(body, itemsOf(st), "bolt", (item, i) ->
                    text(item.get("نسبة")) + "% · وزن "
                    + text(item.get("وزن")),
                    idx -> setMilestonePercent(boxOf(st),
                            (long) idx, 100));
            addText(body, "اضغط معلماً لإكماله", 12.5f,
                    SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object milestonesValue(Object view) {
        return copyItems(itemsOf(handle(view, "معالم_مشروع_صغير",
                "قيمة_معالم_مشروع")));
    }
    public static Object setMilestonePercent(Object view,
            Object title, Object percentValue) {
        Map<String, Object> st = handle(view, "معالم_مشروع_صغير",
                "عين_تقدم_معلم");
        Map<String, Object> item = itemAt(st, title, "معلم مشروع");
        Object next = norm(Math.max(0,
                Math.min(100, num(percentValue))));
        if (!next.equals(item.get("نسبة"))) {
            item.put("نسبة", next);
            List<Object> out = copyItems(itemsOf(st));
            changed(st, out);
            return out;
        }
        return copyItems(itemsOf(st));
    }
    public static Object projectWeightedPercent(Object view) {
        Map<String, Object> st = handle(view, "معالم_مشروع_صغير",
                "تقدم_مشروع_موزون");
        double weight = 0, done = 0;
        for (Map<String, Object> item : itemsOf(st)) {
            weight += num(item.get("وزن"));
            done += num(item.get("وزن")) * num(item.get("نسبة"));
        }
        return weight == 0 ? 0L : round1(done / weight);
    }
    public static Object currentMilestone(Object view) {
        Map<String, Object> st = handle(view, "معالم_مشروع_صغير",
                "معلم_مشروع_حالي");
        for (Map<String, Object> item : itemsOf(st))
            if (num(item.get("نسبة")) < 100)
                return item.get("عنوان");
        return "اكتمل المشروع";
    }
    public static Object updateMilestones(Object view, Object items) {
        Map<String, Object> st = handle(view, "معالم_مشروع_صغير",
                "حدث_معالم_مشروع");
        st.put("items", validateMilestones(items));
        List<Object> out = copyItems(itemsOf(st));
        changed(st, out);
        return out;
    }
    private static String attendanceCheck(Object value, String label) {
        String s = text(value).trim();
        if (!s.isEmpty() && parseClock(s) < 0)
            throw new RuntimeException(label + " الوقت «" + s
                    + "» لازم بصيغة ساعة:دقيقة");
        return s;
    }
    private static Map<String, Object> attendanceOut(
            Map<String, Object> st) {
        String in = text(st.get("checkin"));
        String outTime = text(st.get("checkout"));
        Object minutes = !in.isEmpty() && !outTime.isEmpty()
                ? minutesBetweenTimes(in, outTime,
                        st.get("break_min")) : 0L;
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", st.get("name"));
        out.put("دخول", in);
        out.put("خروج", outTime);
        out.put("راحة", st.get("break_min"));
        out.put("دقائق_عمل", minutes);
        out.put("حالة", in.isEmpty() ? "لسه مادخلش"
                : outTime.isEmpty() ? "شغال دلوقتي" : "خلص اليوم");
        return out;
    }
    public static Object dailyAttendanceCard(ViewGroup parent,
                                             Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 4, "بطاقة_حضور_يومي");
        String checkin = a.length > 1
                ? attendanceCheck(a[1], "بطاقة_حضور_يومي") : "";
        String checkout = a.length > 2
                ? attendanceCheck(a[2], "بطاقة_حضور_يومي") : "";
        int breakMin = a.length > 3 ? (int) num(a[3]) : 0;
        if (breakMin < 0 || breakMin > 480)
            throw new RuntimeException(
                    "بطاقة_حضور_يومي الراحة من 0 لـ480 دقيقة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("name", text(a[0]));
        m.put("checkin", checkin);
        m.put("checkout", checkout);
        m.put("break_min", (long) breakMin);
        LinearLayout box = shell(parent, "بطاقة_حضور_يومي",
                "person", "حضور " + text(a[0]), m, cb[0]);
        final Map<String, Object> st = state(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            Map<String, Object> out = attendanceOut(st);
            addText(body, text(out.get("حالة")), 15f,
                    SahlUI.TEXT, true);
            addText(body, "دخول "
                    + (text(out.get("دخول")).isEmpty() ? "—"
                            : text(out.get("دخول")))
                    + " · خروج "
                    + (text(out.get("خروج")).isEmpty() ? "—"
                            : text(out.get("خروج")))
                    + " · راحة " + text(out.get("راحة"))
                    + " دقيقة", 13.5f, SahlUI.TEXT_DIM, false);
            if (num(out.get("دقائق_عمل")) > 0)
                addText(body, "شغل فعلي "
                        + text(out.get("دقائق_عمل")) + " دقيقة",
                        13.5f, SahlUI.ACCENT, true);
        });
        redraw(st);
        return box;
    }
    public static Object attendanceValue(Object view) {
        return attendanceOut(handle(view, "بطاقة_حضور_يومي",
                "قيمة_حضور_يومي"));
    }
    private static Object attendanceSet(Object view, String field,
            Object value, String name) {
        Map<String, Object> st = handle(view, "بطاقة_حضور_يومي",
                name);
        String checked = attendanceCheck(value, name);
        if (checked.isEmpty()) throw new RuntimeException(
                name + " الوقت فاضي");
        if (!checked.equals(st.get(field))) {
            st.put(field, checked);
            Map<String, Object> out = attendanceOut(st);
            changed(st, out);
            return out;
        }
        return attendanceOut(st);
    }
    public static Object setAttendanceIn(Object view, Object value) {
        return attendanceSet(view, "checkin", value,
                "عين_دخول_حضور");
    }
    public static Object setAttendanceOut(Object view, Object value) {
        return attendanceSet(view, "checkout", value,
                "عين_خروج_حضور");
    }
    public static Object attendanceWorkMinutes(Object view) {
        return attendanceOut(handle(view, "بطاقة_حضور_يومي",
                "دقائق_عمل_حضور")).get("دقائق_عمل");
    }
    public static Object attendanceStatus(Object view) {
        return attendanceOut(handle(view, "بطاقة_حضور_يومي",
                "حالة_حضور_يومي")).get("حالة");
    }
}
