package com.sahl.runtime;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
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
 * موجة AH — أندرويد وتصميم: أعمدة شريط خطأ ومصفوفة فقاعات
 * ومثلث نسب ومجرى طبقات (Canvas)، منتقيات سماكة حدود وحشو
 * بطاقة ونمط فاصل وعتامة زجاج، حقلا لوحة سيارة مصرية ونبض
 * يدوي، وبطاقات ولوحات زجاجية (ري حديقة/طرد بريدي/موعد
 * حلاقة/حصص يوغا/سلة خضار/محادثة لغة/صيانة مكيف/تخييم/
 * تدريب جري/فصول رواية). نفس دلالات wave_ah_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش ري ولا بريد ولا
 * حلاق ولا نادي ولا سوق ولا مدرسة لغة ولا فني ولا موقع
 * تخييم ولا مدرب ولا مكتبة حقيقية؛ السماكة والحشو والفاصل
 * والعتامة قيم معلنة، واللوحة تنسيق شكلي مش تحقق مرور،
 * ومنطقة النبض وصف تقريبي مش قياس طبي؛ الزجاج تدرج شفاف
 * بلمعة وحدود، والضبابية الحقيقية في زجاج_سائل API 31+.
 */
public final class SahlWaveAH {
    private SahlWaveAH() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};
    private static final String[][] BORDER_WIDTHS = {
        {"بدون", "0"}, {"رفيعة", "1"}, {"عادية", "2"},
        {"واضحة", "3"}};
    private static final String[][] CARD_PADDINGS = {
        {"مضغوط", "12"}, {"متوازن", "18"}, {"واسع", "24"},
        {"فسيح", "32"}};
    private static final String[][] DIVIDER_STYLES = {
        {"بدون", "0"}, {"خط_رفيع", "1"}, {"خط_واضح", "2"},
        {"مسافة_هادية", "8"}};
    private static final String[][] GLASS_OPACITIES = {
        {"شفافة", "55"}, {"متوازنة", "75"}, {"ثابتة", "90"},
        {"معتمة", "100"}};
    private static final String[] PARCEL_STAGES = {
        "تم الاستلام", "الفرز", "في الطريق", "خرج للتوصيل",
        "تم التسليم"};

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static String text(Object v) { return SahlRT.text(v); }
    private static double num(Object v) {
        if (v instanceof Number) return SahlRT.num(v);
        if (v instanceof Boolean) return (Boolean) v ? 1 : 0;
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
    private static Object percent(double done, double total) {
        if (total <= 0) return 0L;
        return round1(Math.max(0, Math.min(total, done))
                / total * 100);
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
            if (kind.equals(m.get("__uiAH"))) return m;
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
        m.put("__uiAH", kind);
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
            List<Map<String, Object>> items) {
        List<String> out = new ArrayList<>();
        for (Map<String, Object> m : items) out.add(text(m.get("اسم")));
        return out;
    }
    private static Bitmap assetBitmap(String path) {
        android.app.Activity a = SahlRT.activity;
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
    private static void assetImage(LinearLayout box, String path) {
        Bitmap bmp = assetBitmap(path);
        if (bmp == null) return;
        Context c = box.getContext();
        ImageView img = new ImageView(c);
        img.setImageBitmap(bmp);
        img.setScaleType(ImageView.ScaleType.CENTER_CROP);
        img.setContentDescription(path);
        box.addView(img, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 150)));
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
    public static Object errorRange(Object value, Object error) {
        double v = Math.max(0, num(value));
        double e = Math.max(0, num(error));
        List<Object> out = new ArrayList<>();
        out.add(round2(Math.max(0, v - e)));
        out.add(round2(v + e));
        return out;
    }
    public static Object measurementErrorPercent(Object value,
                                                 Object error) {
        if (num(value) <= 0) return 0L;
        return round1(Math.max(0, num(error)) / num(value) * 100);
    }
    public static Object bubbleRadius(Object size, Object maximum) {
        if (num(maximum) <= 0 || num(size) <= 0) return 4L;
        double ratio = Math.min(1, num(size) / num(maximum));
        return round1(4 + 24 * Math.sqrt(ratio));
    }
    public static Object bubbleNamesSorted(Object items) {
        List<Object[]> rows = new ArrayList<>();
        List<Object> raw = listOf(items);
        if (raw != null) {
            for (Object item : raw) {
                Map<String, Object> m = mapOf(item);
                List<Object> pair = listOf(item);
                String name;
                double size;
                if (m != null) {
                    name = text(getAny(m, "اسم", "name"));
                    size = num(getAny(m, "حجم", "size"));
                } else if (pair != null && pair.size() >= 4) {
                    name = text(pair.get(0));
                    size = num(pair.get(3));
                } else continue;
                if (!name.isEmpty()) rows.add(new Object[]{size, name});
            }
        }
        rows.sort((x, y) -> Double.compare(
                (Double) y[0], (Double) x[0]));
        List<Object> out = new ArrayList<>();
        for (Object[] r : rows) out.add(r[1]);
        return out;
    }
    public static Object ternaryPercents(Object a, Object b, Object c) {
        double[] vals = {Math.max(0, num(a)), Math.max(0, num(b)),
                         Math.max(0, num(c))};
        double total = vals[0] + vals[1] + vals[2];
        List<Object> out = new ArrayList<>();
        for (double v : vals)
            out.add(total <= 0 ? 0L : round1(v / total * 100));
        return out;
    }
    public static Object ternaryPoint(Object a, Object b, Object c) {
        double[] vals = {Math.max(0, num(a)), Math.max(0, num(b)),
                         Math.max(0, num(c))};
        double total = vals[0] + vals[1] + vals[2];
        List<Object> out = new ArrayList<>();
        if (total <= 0) {
            out.add(50L);
            out.add(33.3);
            return out;
        }
        double fa = vals[0] / total, fb = vals[1] / total;
        double fc = vals[2] / total;
        out.add(round1(fa * 50 + fb * 100));
        out.add(round1(fb * 100 + fc * 100));
        return out;
    }
    private static List<List<Double>> streamRows(Object items) {
        List<List<Double>> rows = new ArrayList<>();
        List<Object> raw = listOf(items);
        if (raw != null) {
            for (Object item : raw) {
                Map<String, Object> m = mapOf(item);
                List<Object> pair = listOf(item);
                Object vals = null;
                if (m != null) vals = getAny(m, "قيم", "values");
                else if (pair != null && pair.size() >= 2)
                    vals = pair.get(1);
                List<Double> row = new ArrayList<>();
                List<Object> numbers = listOf(vals);
                if (numbers != null)
                    for (Object v : numbers)
                        row.add(Math.max(0, num(v)));
                rows.add(row);
            }
        }
        return rows;
    }
    public static Object streamTotals(Object items) {
        List<Object> out = new ArrayList<>();
        for (List<Double> row : streamRows(items)) {
            double total = 0;
            for (double v : row) total += v;
            out.add(round2(total));
        }
        return out;
    }
    public static Object streamPeak(Object values) {
        List<Object> raw = listOf(values);
        if (raw == null || raw.isEmpty()) return 0L;
        double top = 0;
        for (Object v : raw) top = Math.max(top, Math.max(0, num(v)));
        return round2(top);
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object borderWidthDp(Object name) {
        return tableValue(BORDER_WIDTHS, name);
    }
    public static Object cardPaddingDp(Object name) {
        return tableValue(CARD_PADDINGS, name);
    }
    public static Object dividerStyleDp(Object name) {
        return tableValue(DIVIDER_STYLES, name);
    }
    public static Object glassOpacityPercent(Object name) {
        return tableValue(GLASS_OPACITIES, name);
    }
    public static Object normalizeEgyptianPlate(Object value) {
        String t = arabicDigits(text(value).trim())
                .replaceAll("[\\s\\-_]+", "");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("([ء-ي]{2,3})(\\d{3,4})").matcher(t);
        if (!m.matches()) return "";
        StringBuilder letters = new StringBuilder();
        for (int i = 0; i < m.group(1).length(); i++) {
            if (i > 0) letters.append(' ');
            letters.append(m.group(1).charAt(i));
        }
        return letters + " - " + m.group(2);
    }
    public static Object isValidEgyptianPlate(Object value) {
        return !text(normalizeEgyptianPlate(value)).isEmpty();
    }
    public static Object pulseZoneLabel(Object bpm) {
        double v = num(bpm);
        if (v < 30 || v > 220) return "غير محسوب";
        if (v < 60) return "هادئ";
        if (v < 100) return "راحة";
        if (v < 130) return "خفيف";
        if (v < 160) return "متوسط";
        return "عالي";
    }
    public static Object pulseBeatSeconds(Object bpm) {
        if (num(bpm) <= 0) return 0L;
        return round2(60 / num(bpm));
    }
    private static List<Map<String, Object>> namedRows(
            Object items, String[][] fields) {
        List<Map<String, Object>> rows = new ArrayList<>();
        List<Object> raw = listOf(items);
        if (raw != null) {
            for (Object item : raw) {
                Map<String, Object> m = mapOf(item);
                List<Object> pair = listOf(item);
                if (m == null && pair == null) continue;
                Map<String, Object> row = new LinkedHashMap<>();
                for (int i = 0; i < fields.length; i++) {
                    Object v = null;
                    if (m != null)
                        v = getAny(m, fields[i][0], fields[i][1]);
                    else if (i + 1 < pair.size()) v = pair.get(i + 1);
                    row.put(fields[i][0], v);
                }
                rows.add(row);
            }
        }
        return rows;
    }
    public static Object irrigationDueCount(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كل_أيام", "every"},
                               {"مر_أيام", "passed"}})) {
            if (num(r.get("كل_أيام")) > 0
                    && num(r.get("مر_أيام"))
                            >= num(r.get("كل_أيام"))) count++;
        }
        return count;
    }
    public static Object irrigationDueLiters(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كل_أيام", "every"},
                               {"مر_أيام", "passed"},
                               {"لترات", "liters"}})) {
            if (num(r.get("كل_أيام")) > 0
                    && num(r.get("مر_أيام"))
                            >= num(r.get("كل_أيام")))
                total += Math.max(0, num(r.get("لترات")));
        }
        return round2(total);
    }
    public static Object parcelStageName(Object stage) {
        int idx = (int) num(stage);
        if (idx < 0 || idx >= PARCEL_STAGES.length) return "";
        return PARCEL_STAGES[idx];
    }
    public static Object parcelProgressPercent(Object stage) {
        int idx = Math.max(0, Math.min(
                PARCEL_STAGES.length - 1, (int) num(stage)));
        return round1((double) idx
                / (PARCEL_STAGES.length - 1) * 100);
    }
    public static Object barberTotalWithTip(Object price,
                                            Object tipPercent) {
        double tip = Math.max(0, Math.min(100, num(tipPercent)));
        return round2(Math.max(0, num(price)) * (1 + tip / 100));
    }
    public static Object barberDurationText(Object minutes) {
        int total = Math.max(0, (int) num(minutes));
        int hours = total / 60, rest = total % 60;
        if (hours > 0 && rest > 0)
            return hours + " ساعة و" + rest + " دقيقة";
        if (hours > 0) return hours + " ساعة";
        return rest + " دقيقة";
    }
    public static Object yogaClassesLeft(Object total,
                                         Object attended) {
        return (long) Math.max(0,
                (int) num(total) - (int) num(attended));
    }
    public static Object yogaClassPrice(Object totalPrice,
                                        Object totalClasses) {
        if ((int) num(totalClasses) <= 0) return 0L;
        return round2(Math.max(0, num(totalPrice))
                / (int) num(totalClasses));
    }
    public static Object marketBasketTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كيلو", "kg"},
                               {"سعر_كيلو", "price"}})) {
            total += Math.max(0, num(r.get("كيلو")))
                    * Math.max(0, num(r.get("سعر_كيلو")));
        }
        return round2(total);
    }
    public static Object marketBasketWeight(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كيلو", "kg"}})) {
            total += Math.max(0, num(r.get("كيلو")));
        }
        return round2(total);
    }
    public static Object languageMinutesDone(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"دقائق", "minutes"},
                               {"تم", "done"}})) {
            if (Boolean.TRUE.equals(r.get("تم")))
                total += Math.max(0, num(r.get("دقائق")));
        }
        return norm(total);
    }
    public static Object languageConversationPercent(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"دقائق", "minutes"}})) {
            total += Math.max(0, num(r.get("دقائق")));
        }
        return percent(num(languageMinutesDone(items)), total);
    }
    public static Object acMonthsLeft(Object since, Object every) {
        if (num(every) <= 0) return 0L;
        return (long) Math.max(0,
                (int) num(every) - (int) num(since));
    }
    public static Object acMaintenanceStatus(Object since,
                                             Object every) {
        if (num(every) <= 0) return "غير محسوب";
        long left = (long) acMonthsLeft(since, every);
        if (left == 0) return "مستحقة الآن";
        if (left == 1) return "قريبة";
        return "لسه بدري";
    }
    public static Object campingTotal(Object nights, Object people,
                                      Object cost) {
        return round2(Math.max(0, (int) num(nights))
                * Math.max(0, (int) num(people))
                * Math.max(0, num(cost)));
    }
    public static Object campingPerPerson(Object nights, Object cost) {
        return round2(Math.max(0, (int) num(nights))
                * Math.max(0, num(cost)));
    }
    public static Object runningTotalKm(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كيلومترات", "km"}})) {
            total += Math.max(0, num(r.get("كيلومترات")));
        }
        return round2(total);
    }
    public static Object runningLongestKm(Object items) {
        List<Map<String, Object>> rows = namedRows(items,
                new String[][]{{"كيلومترات", "km"}});
        if (rows.isEmpty()) return 0L;
        double top = 0;
        for (Map<String, Object> r : rows)
            top = Math.max(top,
                    Math.max(0, num(r.get("كيلومترات"))));
        return round2(top);
    }
    public static Object novelChaptersPercent(Object read,
                                              Object total) {
        return percent(num(read), num(total));
    }
    public static Object novelPagesLeft(Object total, Object read,
                                        Object pages) {
        long left = Math.max(0,
                (int) num(total) - (int) num(read));
        return left * Math.max(0, (int) num(pages));
    }
    public static Object androidAhComponents() {
        return new ArrayList<>(Arrays.asList(
                "رسم_أعمدة_شريط_خطأ", "رسم_مصفوفة_فقاعات",
                "رسم_مثلث_نسب", "رسم_مجرى_طبقات",
                "منتقي_سماكة_حدود_واجهة", "منتقي_حشو_بطاقة_داخلي",
                "منتقي_نمط_فاصل_قائمة", "منتقي_عتامة_بطاقة_زجاجية",
                "حقل_لوحة_سيارة_مصرية", "حقل_نبض_قلب_يدوي",
                "لوحة_ري_حديقة_أسبوعية",
                "بطاقة_تتبع_طرد_بريدي_زجاجية",
                "بطاقة_موعد_حلاقة_زجاجية", "بطاقة_حصص_يوغا_شهرية",
                "سلة_خضار_سوق_أسبوعية", "لوحة_محادثة_لغة_يومية",
                "بطاقة_صيانة_مكيف_موسمية",
                "بطاقة_تخييم_ليلة_زجاجية",
                "لوحة_تدريب_جري_أسبوعية",
                "بطاقة_فصول_رواية_شهرية"));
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
    private static List<Map<String, Object>> namedItems(
            Object value, int lo, int hi, String label,
            String[][] fields) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (Object item : items(value, lo, hi, label)) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            String name;
            if (m != null) {
                name = text(m.containsKey("اسم") ? m.get("اسم")
                        : m.containsKey("name") ? m.get("name")
                        : getAny(m, "عنوان", "title"));
            } else if (pair != null && !pair.isEmpty()) {
                name = text(pair.get(0));
            } else name = text(item);
            if (name.isEmpty() || names.contains(name))
                throw new RuntimeException("عنصر " + label
                        + " من غير اسم أو اسمه مكرر");
            names.add(name);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", name);
            for (int i = 0; i < fields.length; i++) {
                Object v = null;
                if (m != null) v = getAny(m, fields[i][0], fields[i][1]);
                else if (pair != null && i + 1 < pair.size())
                    v = pair.get(i + 1);
                o.put(fields[i][0], v);
            }
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateErrorBars(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 12, "رسم_أعمدة_شريط_خطأ",
                new String[][]{{"قيمة", "value"},
                               {"خطأ", "error"}});
        double top = 0;
        for (Map<String, Object> r : rows) {
            double value = num(r.get("قيمة"));
            double error = num(r.get("خطأ"));
            if (value < 0) throw new RuntimeException(
                    "قيم أعمدة الخطأ ماينفعش تكون سالبة");
            if (error < 0) throw new RuntimeException(
                    "خطأ القياس ماينفعش يكون سالباً");
            top = Math.max(top, value + error);
        }
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double value = num(r.get("قيمة"));
            double error = num(r.get("خطأ"));
            List<Object> range = listOf(errorRange(value, error));
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", r.get("اسم"));
            o.put("قيمة", norm(value));
            o.put("خطأ", norm(error));
            o.put("منخفض", range.get(0));
            o.put("مرتفع", range.get(1));
            o.put("مدى", round2(num(range.get(1))
                    - num(range.get(0))));
            o.put("نسبة", top == 0 ? 0L
                    : round1(value / top * 100));
            o.put("خطأ_نسبي",
                    measurementErrorPercent(value, error));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateBubbles(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 24, "رسم_مصفوفة_فقاعات",
                new String[][]{{"س", "x"}, {"ص", "y"},
                               {"حجم", "size"}});
        double top = 0;
        for (Map<String, Object> r : rows) {
            double size = r.get("حجم") == null ? 1
                    : num(r.get("حجم"));
            if (size <= 0) throw new RuntimeException(
                    "حجم الفقاعة لازم يكون موجباً");
            top = Math.max(top, size);
        }
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double x = num(r.get("س")), y = num(r.get("ص"));
            double size = r.get("حجم") == null ? 1
                    : num(r.get("حجم"));
            if (x < 0 || x > 100 || y < 0 || y > 100)
                throw new RuntimeException(
                        "إحداثيات الفقاعة لازم 0..100");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("س", norm(x));
            o.put("ص", norm(y));
            o.put("حجم", norm(size));
            o.put("نصف_قطر", bubbleRadius(size, top));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateTernary(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 12, "رسم_مثلث_نسب",
                new String[][]{{"أ", "a"}, {"ب", "b"},
                               {"ج", "c"}});
        String[] labels = {"أ", "ب", "ج"};
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double[] vals = {num(r.get("أ")), num(r.get("ب")),
                             num(r.get("ج"))};
            if (vals[0] < 0 || vals[1] < 0 || vals[2] < 0
                    || vals[0] + vals[1] + vals[2] <= 0)
                throw new RuntimeException(
                        "نسب المثلث لازم غير سالبة ومجموعها موجب");
            List<Object> percents = listOf(ternaryPercents(
                    vals[0], vals[1], vals[2]));
            int best = 0;
            for (int i = 1; i < 3; i++)
                if (num(percents.get(i)) > num(percents.get(best)))
                    best = i;
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("أ", norm(vals[0]));
            o.put("ب", norm(vals[1]));
            o.put("ج", norm(vals[2]));
            o.put("نسب", percents);
            o.put("نقطة", ternaryPoint(vals[0], vals[1], vals[2]));
            o.put("مهيمن", labels[best]);
            o.put("هيمنة", percents.get(best));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateStream(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 8, "رسم_مجرى_طبقات",
                new String[][]{{"قيم", "values"}});
        int length = -1;
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            List<Object> raw = listOf(r.get("قيم"));
            if (raw == null || raw.size() < 3 || raw.size() > 24)
                throw new RuntimeException(
                        "كل طبقة مجرى لازم 3..24 قيمة");
            if (length < 0) length = raw.size();
            else if (raw.size() != length)
                throw new RuntimeException(
                        "طبقات المجرى لازم نفس عدد النقاط");
            List<Object> vals = new ArrayList<>();
            double total = 0;
            for (Object x : raw) {
                double n = num(x);
                if (n < 0) throw new RuntimeException(
                        "قيم طبقات المجرى ماينفعش تكون سالبة");
                vals.add(norm(n));
                total += n;
            }
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("قيم", vals);
            o.put("مجموع", round2(total));
            o.put("ذروة", streamPeak(vals));
            o.put("متوسط", round2(total / vals.size()));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateIrrigation(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 20, "لوحة_ري_حديقة_أسبوعية",
                new String[][]{{"كل_أيام", "every"},
                               {"مر_أيام", "passed"},
                               {"لترات", "liters"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            int every = r.get("كل_أيام") == null ? 3
                    : (int) num(r.get("كل_أيام"));
            int passed = r.get("مر_أيام") == null ? 0
                    : (int) num(r.get("مر_أيام"));
            double liters = num(r.get("لترات"));
            if (every <= 0 || passed < 0 || liters < 0)
                throw new RuntimeException(
                        "ري الحديقة لازم كل_أيام موجب وباقي القيم غير سالبة");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("كل_أيام", (long) every);
            o.put("مر_أيام", (long) passed);
            o.put("لترات", norm(liters));
            o.put("مستحق", passed >= every);
            o.put("باقي_أيام", (long) Math.max(0, every - passed));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateBasket(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 40, "سلة_خضار_سوق_أسبوعية",
                new String[][]{{"كيلو", "kg"},
                               {"سعر_كيلو", "price"},
                               {"تم", "done"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double kg = r.get("كيلو") == null ? 1
                    : num(r.get("كيلو"));
            double price = num(r.get("سعر_كيلو"));
            if (kg <= 0 || price < 0)
                throw new RuntimeException(
                        "سلة الخضار لازم كيلو موجب وسعر غير سالب");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("كيلو", norm(kg));
            o.put("سعر_كيلو", norm(price));
            o.put("إجمالي", round2(kg * price));
            o.put("تم", Boolean.TRUE.equals(r.get("تم")));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateLanguage(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 30, "لوحة_محادثة_لغة_يومية",
                new String[][]{{"دقائق", "minutes"},
                               {"تم", "done"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double minutes = r.get("دقائق") == null ? 5
                    : num(r.get("دقائق"));
            if (minutes <= 0 || minutes > 240)
                throw new RuntimeException(
                        "دقائق محادثة اللغة لازم 1..240");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("دقائق", norm(minutes));
            o.put("تم", Boolean.TRUE.equals(r.get("تم")));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateRunning(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 14, "لوحة_تدريب_جري_أسبوعية",
                new String[][]{{"كيلومترات", "km"},
                               {"تم", "done"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double km = num(r.get("كيلومترات"));
            if (km < 0 || km > 100)
                throw new RuntimeException(
                        "كيلومترات الجري لازم 0..100");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("كيلومترات", norm(km));
            o.put("تم", Boolean.TRUE.equals(r.get("تم")));
            out.add(o);
        }
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private interface ChartDraw {
        void draw(Canvas canvas, int w, int h, Context c);
    }
    private interface Validator {
        List<Map<String, Object>> validate(Object v);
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
    private static Object chart(ViewGroup parent, Object[] args,
                                String kind, String iconName,
                                String title, Validator validator,
                                ChartDrawFactory factory,
                                String summaryKey,
                                String summaryLabel) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, kind);
        LinearLayout box = card(parent, false, kind, iconName, title);
        Map<String, Object> m = state(box);
        m.put("value", validator.validate(a[0]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> rows =
                    (List<Map<String, Object>>) m.get("value");
            content.addView(chartView(box.getContext(),
                    factory.make(rows)));
            Map<String, Object> best = rows.get(0);
            for (Map<String, Object> r : rows)
                if (num(r.get(summaryKey))
                        > num(best.get(summaryKey))) best = r;
            String name = best.containsKey("عنوان")
                    ? text(best.get("عنوان")) : text(best.get("اسم"));
            infoLine(content, summaryLabel + ": " + name + " ("
                    + text(best.get(summaryKey)) + ")");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    private interface ChartDrawFactory {
        ChartDraw make(List<Map<String, Object>> rows);
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> chartRows(
            Object view, String kind, String name) {
        return (List<Map<String, Object>>) handle(view, kind, name)
                .get("value");
    }
    private static Object chartValue(Object view, String kind,
                                     String name) {
        return copyMaps(chartRows(view, kind, name));
    }
    private static Object chartUpdate(Object view, Object data,
                                      String kind, String name,
                                      Validator validator) {
        Map<String, Object> m = handle(view, kind, name);
        m.put("value", validator.validate(data));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(
                chartRows(view, kind, name));
        fire(m, out);
        return out;
    }
    private static Object chartMetric(Object view, String kind,
                                      String name, String key) {
        Map<String, Object> best = null;
        for (Map<String, Object> r : chartRows(view, kind, name))
            if (best == null || num(r.get(key)) > num(best.get(key)))
                best = r;
        return new LinkedHashMap<>(best);
    }

    public static Object errorBarChart(ViewGroup parent,
                                       Object... args) {
        return chart(parent, args, "رسم_أعمدة_شريط_خطأ", "apps",
                "أعمدة شريط خطأ", SahlWaveAH::validateErrorBars,
                rows -> (canvas, w, h, c) -> {
                    float base = h - dp(c, 28), top = dp(c, 18);
                    double max = 0;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max, num(r.get("مرتفع")));
                    canvas.drawLine(dp(c, 8), base, w - dp(c, 8),
                            base, paint(SahlUI.OUTLINE, dp(c, 1)));
                    float slot = (w - dp(c, 16)) / rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float x0 = dp(c, 8) + i * slot + slot * 0.2f;
                        float x1 = dp(c, 8) + (i + 1) * slot
                                - slot * 0.2f;
                        float cx = (x0 + x1) / 2;
                        float yValue = max <= 0 ? base : base
                                - (float) (num(r.get("قيمة")) / max
                                        * (base - top));
                        float yLow = max <= 0 ? base : base
                                - (float) (num(r.get("منخفض")) / max
                                        * (base - top));
                        float yHigh = max <= 0 ? base : base
                                - (float) (num(r.get("مرتفع")) / max
                                        * (base - top));
                        canvas.drawRoundRect(new RectF(x0, yValue,
                                x1, base), dp(c, 5), dp(c, 5),
                                paint(PALETTE[i % PALETTE.length], 1));
                        Paint whisker = paint(SahlUI.TEXT, dp(c, 2));
                        whisker.setStrokeCap(Paint.Cap.ROUND);
                        canvas.drawLine(cx, yHigh, cx, yLow, whisker);
                        canvas.drawLine(cx - dp(c, 7), yHigh,
                                cx + dp(c, 7), yHigh, whisker);
                        canvas.drawLine(cx - dp(c, 7), yLow,
                                cx + dp(c, 7), yLow, whisker);
                        drawText(canvas, c, text(r.get("قيمة")), cx,
                                yHigh - dp(c, 4), SahlUI.TEXT_DIM,
                                true);
                        drawText(canvas, c, text(r.get("عنوان")),
                                dp(c, 8) + i * slot + slot / 2,
                                h - dp(c, 8), SahlUI.TEXT_DIM, true);
                    }
                }, "مدى", "أوسع مدى");
    }
    public static Object errorBarsValue(Object view) {
        return chartValue(view, "رسم_أعمدة_شريط_خطأ",
                "قيمة_أعمدة_شريط_خطأ");
    }
    public static Object updateErrorBars(Object view, Object data) {
        return chartUpdate(view, data, "رسم_أعمدة_شريط_خطأ",
                "حدث_أعمدة_شريط_خطأ",
                SahlWaveAH::validateErrorBars);
    }
    public static Object errorBarsWidest(Object view) {
        return chartMetric(view, "رسم_أعمدة_شريط_خطأ",
                "أوسع_مدى_خطأ", "مدى");
    }

    public static Object bubbleMatrixChart(ViewGroup parent,
                                           Object... args) {
        return chart(parent, args, "رسم_مصفوفة_فقاعات", "apps",
                "مصفوفة فقاعات", SahlWaveAH::validateBubbles,
                rows -> (canvas, w, h, c) -> {
                    float left = dp(c, 22), right = w - dp(c, 22);
                    float top = dp(c, 18), base = h - dp(c, 26);
                    Paint grid = paint(0x33256B57, dp(c, 1));
                    for (int i = 0; i <= 4; i++) {
                        float x = left + (right - left) * i / 4;
                        float y = top + (base - top) * i / 4;
                        canvas.drawLine(x, top, x, base, grid);
                        canvas.drawLine(left, y, right, y, grid);
                    }
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float x = left + (float) (num(r.get("س"))
                                / 100 * (right - left));
                        float y = base - (float) (num(r.get("ص"))
                                / 100 * (base - top));
                        float radius = dp(c,
                                (float) num(r.get("نصف_قطر")));
                        int color = PALETTE[i % PALETTE.length];
                        canvas.drawCircle(x, y, radius,
                                paint((color & 0x00FFFFFF)
                                        | 0x99000000, 1));
                        Paint stroke = paint(color, dp(c, 2));
                        stroke.setStyle(Paint.Style.STROKE);
                        canvas.drawCircle(x, y, radius, stroke);
                        drawText(canvas, c, text(r.get("اسم")), x,
                                y + dp(c, 4), SahlUI.TEXT, true);
                    }
                }, "حجم", "أكبر فقاعة");
    }
    public static Object bubblesValue(Object view) {
        return chartValue(view, "رسم_مصفوفة_فقاعات",
                "قيمة_مصفوفة_فقاعات");
    }
    public static Object updateBubbles(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مصفوفة_فقاعات",
                "حدث_مصفوفة_فقاعات", SahlWaveAH::validateBubbles);
    }
    public static Object bubblesLargest(Object view) {
        return chartMetric(view, "رسم_مصفوفة_فقاعات",
                "أكبر_فقاعة_مصفوفة", "حجم");
    }

    public static Object ternaryRatioChart(ViewGroup parent,
                                           Object... args) {
        return chart(parent, args, "رسم_مثلث_نسب", "apps",
                "مثلث نسب", SahlWaveAH::validateTernary,
                rows -> (canvas, w, h, c) -> {
                    float topX = w / 2f, topY = dp(c, 16);
                    float leftX = dp(c, 28), rightX = w - dp(c, 28);
                    float baseY = h - dp(c, 30);
                    Path tri = new Path();
                    tri.moveTo(topX, topY);
                    tri.lineTo(rightX, baseY);
                    tri.lineTo(leftX, baseY);
                    tri.close();
                    canvas.drawPath(tri, paint(0x1A256B57, 1));
                    Paint stroke = paint(PALETTE[0], dp(c, 2));
                    stroke.setStyle(Paint.Style.STROKE);
                    canvas.drawPath(tri, stroke);
                    for (int i = 1; i < 4; i++) {
                        float f = i / 4f;
                        canvas.drawLine(
                                leftX + (topX - leftX) * f,
                                baseY + (topY - baseY) * f,
                                rightX + (topX - rightX) * f,
                                baseY + (topY - baseY) * f,
                                paint(0x33256B57, dp(c, 1)));
                    }
                    drawText(canvas, c, "أ", topX, topY - dp(c, 3),
                            SahlUI.TEXT_DIM, true);
                    drawText(canvas, c, "ب", rightX, baseY + dp(c, 15),
                            SahlUI.TEXT_DIM, true);
                    drawText(canvas, c, "ج", leftX, baseY + dp(c, 15),
                            SahlUI.TEXT_DIM, true);
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        List<Object> point = listOf(r.get("نقطة"));
                        float x = leftX + (float) (num(point.get(0))
                                / 100 * (rightX - leftX));
                        float y = topY + (float) (num(point.get(1))
                                / 100 * (baseY - topY));
                        canvas.drawCircle(x, y, dp(c, 7),
                                paint(PALETTE[i % PALETTE.length], 1));
                        drawText(canvas, c, text(r.get("اسم")), x,
                                y - dp(c, 10), SahlUI.TEXT, true);
                    }
                }, "هيمنة", "الأكثر هيمنة");
    }
    public static Object ternaryValue(Object view) {
        return chartValue(view, "رسم_مثلث_نسب", "قيمة_مثلث_نسب");
    }
    public static Object updateTernary(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مثلث_نسب",
                "حدث_مثلث_نسب", SahlWaveAH::validateTernary);
    }
    public static Object ternaryDominant(Object view) {
        return chartMetric(view, "رسم_مثلث_نسب",
                "مهيمن_مثلث_نسب", "هيمنة");
    }

    public static Object streamLayersChart(ViewGroup parent,
                                           Object... args) {
        return chart(parent, args, "رسم_مجرى_طبقات", "apps",
                "مجرى طبقات", SahlWaveAH::validateStream,
                rows -> (canvas, w, h, c) -> {
                    int points = listOf(rows.get(0).get("قيم")).size();
                    double[] totals = new double[points];
                    for (Map<String, Object> r : rows) {
                        List<Object> vals = listOf(r.get("قيم"));
                        for (int i = 0; i < points; i++)
                            totals[i] += num(vals.get(i));
                    }
                    double max = 0;
                    for (double t : totals) max = Math.max(max, t);
                    float left = dp(c, 14), right = w - dp(c, 14);
                    float mid = h / 2f;
                    float half = h / 2f - dp(c, 24);
                    double[] lower = new double[points];
                    for (int layer = 0; layer < rows.size(); layer++) {
                        List<Object> vals = listOf(
                                rows.get(layer).get("قيم"));
                        Path path = new Path();
                        for (int i = 0; i < points; i++) {
                            float x = points == 1 ? left : left
                                    + (right - left) * i
                                            / (points - 1);
                            double start = -totals[i] / 2 + lower[i];
                            float y = max <= 0 ? mid : mid
                                    - (float) (start / max * half * 2);
                            if (i == 0) path.moveTo(x, y);
                            else path.lineTo(x, y);
                        }
                        for (int i = points - 1; i >= 0; i--) {
                            float x = points == 1 ? left : left
                                    + (right - left) * i
                                            / (points - 1);
                            double end = -totals[i] / 2 + lower[i]
                                    + num(vals.get(i));
                            float y = max <= 0 ? mid : mid
                                    - (float) (end / max * half * 2);
                            path.lineTo(x, y);
                        }
                        path.close();
                        int color = PALETTE[layer % PALETTE.length];
                        canvas.drawPath(path, paint(
                                (color & 0x00FFFFFF) | 0xB3000000, 1));
                        for (int i = 0; i < points; i++)
                            lower[i] += num(vals.get(i));
                    }
                    StringBuilder legend = new StringBuilder();
                    for (Map<String, Object> r : rows) {
                        if (legend.length() > 0) legend.append(" • ");
                        legend.append(text(r.get("اسم")));
                    }
                    drawText(canvas, c, legend.toString(), w / 2f,
                            h - dp(c, 8), SahlUI.TEXT_DIM, true);
                }, "مجموع", "أسمك طبقة");
    }
    public static Object streamValue(Object view) {
        return chartValue(view, "رسم_مجرى_طبقات",
                "قيمة_مجرى_طبقات");
    }
    public static Object updateStream(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مجرى_طبقات",
                "حدث_مجرى_طبقات", SahlWaveAH::validateStream);
    }
    public static Object streamThickest(Object view) {
        return chartMetric(view, "رسم_مجرى_طبقات",
                "أسمك_طبقة_مجرى", "مجموع");
    }

    // ---------------- منتقيات تصميم ----------------
    private interface Normalizer {
        String normalize(Object v);
    }
    private static String normTable(String[][] table, Object v) {
        String name = text(v).trim();
        return num(tableValue(table, name)) >= 0 ? name : null;
    }
    private static Object optionPicker(ViewGroup parent, Object[] args,
                                       String kind, String iconName,
                                       String[][] table,
                                       String defaultValue) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, kind);
        String value = a.length > 1
                ? normTable(table, a[1]) : defaultValue;
        if (value == null) throw new RuntimeException(
                kind + " اختيار مش معروف «" + text(a[1]) + "»");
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
            LinearLayout chips = row(c);
            for (String[] option : table) {
                boolean selected = option[0].equals(m.get("value"));
                TextView chip = pill(c, option[0], selected);
                chip.setOnClickListener(v ->
                        setValue(m, "value", option[0]));
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginEnd(dp(c, 6));
                chips.addView(chip, lp);
            }
            content.addView(chips, SahlUI.lp(content, 4));
            infoLine(content, "القيمة المعلنة: "
                    + text(tableValue(table, m.get("value"))));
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
    private static Object optionValue(Object view, String kind,
                                      String name) {
        return handle(view, kind, name).get("value");
    }

    public static Object borderWidthPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args,
                "منتقي_سماكة_حدود_واجهة", "tune",
                BORDER_WIDTHS, "عادية");
    }
    public static Object borderWidthValue(Object view) {
        return optionValue(view, "منتقي_سماكة_حدود_واجهة",
                "قيمة_سماكة_حدود");
    }
    public static Object setBorderWidth(Object view, Object value) {
        return setOption(view, "منتقي_سماكة_حدود_واجهة",
                "عين_سماكة_حدود", value,
                v -> normTable(BORDER_WIDTHS, v));
    }
    public static Object borderWidthDpOf(Object view) {
        return borderWidthDp(borderWidthValue(view));
    }
    public static Object cardPaddingPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args,
                "منتقي_حشو_بطاقة_داخلي", "tune",
                CARD_PADDINGS, "متوازن");
    }
    public static Object cardPaddingValue(Object view) {
        return optionValue(view, "منتقي_حشو_بطاقة_داخلي",
                "قيمة_حشو_بطاقة");
    }
    public static Object setCardPadding(Object view, Object value) {
        return setOption(view, "منتقي_حشو_بطاقة_داخلي",
                "عين_حشو_بطاقة", value,
                v -> normTable(CARD_PADDINGS, v));
    }
    public static Object cardPaddingDpOf(Object view) {
        return cardPaddingDp(cardPaddingValue(view));
    }
    public static Object listDividerPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args,
                "منتقي_نمط_فاصل_قائمة", "tune",
                DIVIDER_STYLES, "خط_رفيع");
    }
    public static Object dividerStyleValue(Object view) {
        return optionValue(view, "منتقي_نمط_فاصل_قائمة",
                "قيمة_نمط_فاصل");
    }
    public static Object setDividerStyle(Object view, Object value) {
        return setOption(view, "منتقي_نمط_فاصل_قائمة",
                "عين_نمط_فاصل", value,
                v -> normTable(DIVIDER_STYLES, v));
    }
    public static Object dividerStyleDpOf(Object view) {
        return dividerStyleDp(dividerStyleValue(view));
    }
    public static Object glassOpacityPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args,
                "منتقي_عتامة_بطاقة_زجاجية", "palette",
                GLASS_OPACITIES, "متوازنة");
    }
    public static Object glassOpacityValue(Object view) {
        return optionValue(view, "منتقي_عتامة_بطاقة_زجاجية",
                "قيمة_عتامة_زجاج");
    }
    public static Object setGlassOpacity(Object view, Object value) {
        return setOption(view, "منتقي_عتامة_بطاقة_زجاجية",
                "عين_عتامة_زجاج", value,
                v -> normTable(GLASS_OPACITIES, v));
    }
    public static Object glassOpacityOf(Object view) {
        return glassOpacityPercent(glassOpacityValue(view));
    }

    // ---------------- حقول ----------------
    private static EditText styledInput(Context c, String value,
                                        int inputType,
                                        String description) {
        EditText input = new EditText(c);
        input.setText(value);
        input.setSingleLine(true);
        input.setInputType(inputType);
        input.setImeOptions(EditorInfo.IME_ACTION_DONE);
        input.setTextSize(15f * SahlUI.FONT_SCALE);
        input.setTextColor(SahlUI.TEXT);
        input.setTypeface(SahlUI.font(false));
        input.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        input.setBackground(bg(c, SahlUI.SURFACE_HIGH, SahlUI.RADIUS));
        input.setContentDescription(description);
        return input;
    }
    public static Object egyptianPlateInput(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_لوحة_سيارة_مصرية");
        Object raw = a.length > 1 ? a[1] : "س ص ع 1234";
        String value = text(normalizeEgyptianPlate(raw));
        if (value.isEmpty()) throw new RuntimeException(
                "حقل_لوحة_سيارة_مصرية قيمة مش صالحة «"
                        + text(raw) + "»");
        LinearLayout box = card(parent, false,
                "حقل_لوحة_سيارة_مصرية", "directions_car", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            EditText input = styledInput(c, text(m.get("value")),
                    InputType.TYPE_CLASS_TEXT, text(a[0]));
            TextView error = label(c, "", 12.5f, 0xFF9C3B2E, false);
            Runnable commit = () -> {
                String normalized = text(normalizeEgyptianPlate(
                        input.getText().toString()));
                if (normalized.isEmpty()) {
                    error.setText(
                            "لوحة مش صالحة شكلياً، مثال: س ص ع 1234");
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
            infoLine(content, "تنسيق شكلي بس، مش تحقق مرور رسمي");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object plateValue(Object view) {
        return handle(view, "حقل_لوحة_سيارة_مصرية",
                "قيمة_لوحة_سيارة").get("value");
    }
    public static Object setPlate(Object view, Object value) {
        Map<String, Object> m = handle(view,
                "حقل_لوحة_سيارة_مصرية", "عين_لوحة_سيارة");
        String normalized = text(normalizeEgyptianPlate(value));
        if (normalized.isEmpty()) throw new RuntimeException(
                "عين_لوحة_سيارة قيمة مش صالحة «"
                        + text(value) + "»");
        setValue(m, "value", normalized);
        return m.get("value");
    }
    public static Object plateValid(Object view) {
        return isValidEgyptianPlate(plateValue(view));
    }

    private static int parsePulse(Object value) {
        int bpm = (int) num(value);
        if (bpm < 30 || bpm > 220) throw new RuntimeException(
                "نبض القلب اليدوي لازم 30..220");
        return bpm;
    }
    private static Map<String, Object> pulseValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("نبض", m.get("bpm"));
        out.put("منطقة", pulseZoneLabel(m.get("bpm")));
        out.put("زمن_نبضة", pulseBeatSeconds(m.get("bpm")));
        return out;
    }
    public static Object manualPulseInput(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_نبض_قلب_يدوي");
        int bpm = parsePulse(a.length > 1 ? a[1] : 72L);
        LinearLayout box = card(parent, false, "حقل_نبض_قلب_يدوي",
                "favorite", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("title", text(a[0]));
        m.put("bpm", (long) bpm);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            EditText input = styledInput(c, text(m.get("bpm")),
                    InputType.TYPE_CLASS_NUMBER, text(a[0]));
            TextView error = label(c, "", 12.5f, 0xFF9C3B2E, false);
            Runnable commit = () -> {
                try {
                    int parsed = parsePulse(
                            input.getText().toString());
                    error.setText("");
                    if ((long) m.get("bpm") != parsed) {
                        m.put("bpm", (long) parsed);
                        redraw(m);
                        fire(m, pulseValueOf(m));
                    }
                } catch (RuntimeException e) {
                    error.setText(e.getMessage());
                    input.setText(text(m.get("bpm")));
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
            Map<String, Object> value = pulseValueOf(m);
            infoLine(content, "المنطقة التقريبية: "
                    + text(value.get("منطقة"))
                    + " — وصف يدوي مش قياس طبي");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object pulseValue(Object view) {
        return pulseValueOf(handle(view, "حقل_نبض_قلب_يدوي",
                "قيمة_نبض_قلب"));
    }
    public static Object setPulse(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_نبض_قلب_يدوي",
                "عين_نبض_قلب");
        int bpm = parsePulse(value);
        if ((long) m.get("bpm") != bpm) {
            m.put("bpm", (long) bpm);
            redraw(m);
            fire(m, pulseValueOf(m));
        }
        return pulseValueOf(m);
    }
    public static Object pulseZoneOf(Object view) {
        return ((Map<?, ?>) pulseValue(view)).get("منطقة");
    }

    // ---------------- بطاقات ولوحات زجاجية ----------------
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
                boolean done = Boolean.TRUE.equals(item.get("تم"))
                        || Boolean.TRUE.equals(item.get("مستحق"));
                r.addView(icon(c, done ? "check_circle" : "schedule",
                        18, done ? SahlUI.ACCENT : SahlUI.TEXT_DIM));
                TextView name = label(c, text(item.get("اسم")),
                        14f, SahlUI.TEXT, true);
                LinearLayout.LayoutParams nameLp = weight();
                nameLp.setMarginStart(dp(c, 8));
                r.addView(name, nameLp);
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
    private static Object boardValue(Object view, String kind,
                                     String name) {
        return copyMaps(boardItems(view, kind, name));
    }
    private static Object boardToggle(Object view, Object itemName,
                                      String kind, String name,
                                      String label) {
        Map<String, Object> m = handle(view, kind, name);
        List<Map<String, Object>> items = boardItems(view, kind, name);
        int idx = indexOf(titlesOf(items), itemName, label);
        Map<String, Object> item = items.get(idx);
        item.put("تم", !Boolean.TRUE.equals(item.get("تم")));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(items);
        fire(m, out);
        return out;
    }

    public static Object gardenIrrigationBoard(ViewGroup parent,
                                               Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_ري_حديقة_أسبوعية");
        List<Map<String, Object>> items = validateIrrigation(a[0]);
        return board(parent, args, "لوحة_ري_حديقة_أسبوعية",
                "home", "ري الحديقة الأسبوعي", items,
                item -> Boolean.TRUE.equals(item.get("مستحق"))
                        ? "مستحق — " + text(item.get("لترات")) + " لتر"
                        : "بعد " + text(item.get("باقي_أيام")) + " يوم",
                item -> {
                    item.put("مر_أيام", 0L);
                    item.put("مستحق", false);
                    item.put("باقي_أيام", item.get("كل_أيام"));
                },
                "اضغط بنداً لتسجيل ريه؛ حالة محلية مش ري فعلي");
    }
    public static Object irrigationValue(Object view) {
        return boardValue(view, "لوحة_ري_حديقة_أسبوعية",
                "قيمة_ري_حديقة");
    }
    public static Object completeIrrigation(Object view,
                                            Object itemName) {
        Map<String, Object> m = handle(view,
                "لوحة_ري_حديقة_أسبوعية", "أكمل_ري_حديقة");
        List<Map<String, Object>> items = boardItems(view,
                "لوحة_ري_حديقة_أسبوعية", "أكمل_ري_حديقة");
        int idx = indexOf(titlesOf(items), itemName, "بند ري");
        Map<String, Object> item = items.get(idx);
        if (num(item.get("مر_أيام")) != 0) {
            item.put("مر_أيام", 0L);
            item.put("مستحق", false);
            item.put("باقي_أيام", item.get("كل_أيام"));
            redraw(m);
            fire(m, copyMaps(items));
        }
        return copyMaps(items);
    }
    public static Object irrigationLitersOf(Object view) {
        return irrigationDueLiters(boardItems(view,
                "لوحة_ري_حديقة_أسبوعية", "لترات_ري_لوحة"));
    }

    private static Map<String, Object> parcelValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("كود", m.get("code"));
        out.put("مرحلة", m.get("stage"));
        out.put("اسم_مرحلة", parcelStageName(m.get("stage")));
        out.put("نسبة", parcelProgressPercent(m.get("stage")));
        out.put("باقي_أيام", m.get("days"));
        out.put("صورة", m.get("image"));
        return out;
    }
    public static Object glassParcelTrackingCard(ViewGroup parent,
                                                 Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 5, "بطاقة_تتبع_طرد_بريدي_زجاجية");
        int stage = (int) num(a[2]);
        int days = a.length > 3 ? (int) num(a[3]) : 0;
        if (stage < 0 || stage > 4) throw new RuntimeException(
                "مرحلة الطرد لازم 0..4");
        if (days < 0) throw new RuntimeException(
                "أيام الطرد الباقية ماينفعش تكون سالبة");
        LinearLayout box = card(parent, true,
                "بطاقة_تتبع_طرد_بريدي_زجاجية", "location_on",
                text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("code", text(a[1]));
        m.put("stage", (long) stage);
        m.put("days", (long) days);
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            assetImage(content, text(m.get("image")));
            Map<String, Object> value = parcelValueOf(m);
            infoLine(content, "الكود: " + text(value.get("كود"))
                    + " — " + text(value.get("اسم_مرحلة")));
            infoLine(content, "باقي تقريبي: "
                    + text(value.get("باقي_أيام")) + " يوم");
            progress(content, num(value.get("نسبة")) / 100,
                    SahlUI.ACCENT);
            if ((long) m.get("stage") < 4)
                actionButton(content, "تقدم مرحلة", true,
                        () -> advanceParcel(box));
            else infoLine(content, "تم التسليم حسب بياناتك");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object parcelValue(Object view) {
        return parcelValueOf(handle(view,
                "بطاقة_تتبع_طرد_بريدي_زجاجية", "قيمة_تتبع_طرد"));
    }
    public static Object advanceParcel(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_تتبع_طرد_بريدي_زجاجية", "تقدم_مرحلة_طرد");
        long stage = (long) m.get("stage");
        if (stage >= 4) throw new RuntimeException(
                "الطرد وصل آخر مرحلة");
        m.put("stage", stage + 1);
        long days = (long) m.get("days");
        if (days > 0) m.put("days", days - 1);
        redraw(m);
        Map<String, Object> out = parcelValueOf(m);
        fire(m, out);
        return out;
    }
    public static Object parcelStageOf(Object view) {
        return ((Map<?, ?>) parcelValue(view)).get("اسم_مرحلة");
    }

    private static Map<String, Object> barberValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("خدمة", m.get("service"));
        out.put("سعر", m.get("price"));
        out.put("دقائق", m.get("minutes"));
        out.put("مدة", barberDurationText(m.get("minutes")));
        out.put("إكرامية", m.get("tip"));
        out.put("إجمالي", barberTotalWithTip(
                m.get("price"), m.get("tip")));
        out.put("صورة", m.get("image"));
        out.put("مؤكد", m.get("confirmed"));
        return out;
    }
    public static Object glassBarberAppointmentCard(
            ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 6, "بطاقة_موعد_حلاقة_زجاجية");
        double price = num(a[2]);
        int minutes = (int) num(a[3]);
        double tip = a.length > 4 ? num(a[4]) : 0;
        if (price < 0) throw new RuntimeException(
                "سعر الحلاقة ماينفعش يكون سالباً");
        if (minutes < 5 || minutes > 240)
            throw new RuntimeException(
                    "مدة الحلاقة لازم 5..240 دقيقة");
        if (tip < 0 || tip > 100) throw new RuntimeException(
                "إكرامية الحلاقة لازم 0..100٪");
        LinearLayout box = card(parent, true,
                "بطاقة_موعد_حلاقة_زجاجية", "person", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("service", text(a[1]));
        m.put("price", norm(price));
        m.put("minutes", (long) minutes);
        m.put("tip", norm(tip));
        m.put("image", a.length > 5 ? text(a[5]) : "");
        m.put("confirmed", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            assetImage(content, text(m.get("image")));
            Map<String, Object> value = barberValueOf(m);
            infoLine(content, text(value.get("خدمة")) + " — "
                    + text(value.get("مدة")));
            infoLine(content, "الإجمالي مع الإكرامية: "
                    + text(value.get("إجمالي")) + " ج.م");
            boolean confirmed =
                    Boolean.TRUE.equals(m.get("confirmed"));
            actionButton(content,
                    confirmed ? "إلغاء التأكيد" : "تأكيد الموعد",
                    !confirmed, () -> toggleBarberConfirm(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object barberValue(Object view) {
        return barberValueOf(handle(view,
                "بطاقة_موعد_حلاقة_زجاجية", "قيمة_موعد_حلاقة"));
    }
    public static Object toggleBarberConfirm(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_موعد_حلاقة_زجاجية", "بدل_تأكيد_حلاقة");
        m.put("confirmed",
                !Boolean.TRUE.equals(m.get("confirmed")));
        redraw(m);
        fire(m, m.get("confirmed"));
        return m.get("confirmed");
    }
    public static Object barberTotalOf(Object view) {
        return ((Map<?, ?>) barberValue(view)).get("إجمالي");
    }

    private static Map<String, Object> yogaValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("حصص", m.get("total"));
        out.put("حضرت", m.get("attended"));
        out.put("باقية", yogaClassesLeft(
                m.get("total"), m.get("attended")));
        out.put("سعر", m.get("price"));
        out.put("سعر_حصة", yogaClassPrice(
                m.get("price"), m.get("total")));
        out.put("نسبة", percent(num(m.get("attended")),
                num(m.get("total"))));
        return out;
    }
    public static Object yogaClassesCard(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_حصص_يوغا_شهرية");
        int total = (int) num(a[1]);
        int attended = (int) num(a[2]);
        double price = a.length > 3 ? num(a[3]) : 0;
        if (total <= 0 || attended < 0 || attended > total)
            throw new RuntimeException("حصص اليوغا مش صالحة");
        if (price < 0) throw new RuntimeException(
                "سعر حصص اليوغا ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true,
                "بطاقة_حصص_يوغا_شهرية", "favorite", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("total", (long) total);
        m.put("attended", (long) attended);
        m.put("price", norm(price));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = yogaValueOf(m);
            infoLine(content, "حضرت " + text(value.get("حضرت"))
                    + " وباقي " + text(value.get("باقية"))
                    + " حصة — الحصة "
                    + text(value.get("سعر_حصة")) + " ج.م");
            progress(content, num(value.get("نسبة")) / 100,
                    SahlUI.ACCENT);
            if ((long) m.get("attended") < (long) m.get("total"))
                actionButton(content, "سجل حصة اليوم", true,
                        () -> attendYogaClass(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object yogaValue(Object view) {
        return yogaValueOf(handle(view, "بطاقة_حصص_يوغا_شهرية",
                "قيمة_حصص_يوغا"));
    }
    public static Object attendYogaClass(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_حصص_يوغا_شهرية", "سجل_حصة_يوغا");
        long attended = (long) m.get("attended");
        if (attended >= (long) m.get("total"))
            throw new RuntimeException("حصص اليوغا خلصت");
        m.put("attended", attended + 1);
        redraw(m);
        Map<String, Object> out = yogaValueOf(m);
        fire(m, out);
        return out;
    }
    public static Object yogaLeftOf(Object view) {
        return ((Map<?, ?>) yogaValue(view)).get("باقية");
    }

    public static Object weeklyMarketBasket(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "سلة_خضار_سوق_أسبوعية");
        List<Map<String, Object>> items = validateBasket(a[0]);
        return board(parent, args, "سلة_خضار_سوق_أسبوعية",
                "apps", "سلة خضار السوق", items,
                item -> text(item.get("كيلو")) + " كجم — "
                        + text(item.get("إجمالي")) + " ج.م",
                item -> item.put("تم",
                        !Boolean.TRUE.equals(item.get("تم"))),
                "اضغط صنفاً لتعليمه؛ الأسعار من بياناتك");
    }
    public static Object basketValue(Object view) {
        return boardValue(view, "سلة_خضار_سوق_أسبوعية",
                "قيمة_سلة_خضار");
    }
    public static Object toggleBasketDone(Object view,
                                          Object itemName) {
        return boardToggle(view, itemName,
                "سلة_خضار_سوق_أسبوعية", "بدل_تم_خضار",
                "صنف خضار");
    }
    public static Object basketTotalOf(Object view) {
        return marketBasketTotal(boardItems(view,
                "سلة_خضار_سوق_أسبوعية", "إجمالي_سلة_بطاقة"));
    }

    public static Object dailyLanguageBoard(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_محادثة_لغة_يومية");
        List<Map<String, Object>> items = validateLanguage(a[0]);
        return board(parent, args, "لوحة_محادثة_لغة_يومية",
                "language", "محادثة لغة اليوم", items,
                item -> text(item.get("دقائق")) + " دقيقة",
                item -> item.put("تم",
                        !Boolean.TRUE.equals(item.get("تم"))),
                "اضغط عبارة بعد ممارستها؛ لا ترجمة ولا مدرس هنا");
    }
    public static Object languageValue(Object view) {
        return boardValue(view, "لوحة_محادثة_لغة_يومية",
                "قيمة_محادثة_لغة");
    }
    public static Object toggleLanguageDone(Object view,
                                            Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_محادثة_لغة_يومية", "بدل_تم_محادثة_لغة",
                "عبارة لغة");
    }
    public static Object languageMinutesOf(Object view) {
        return languageMinutesDone(boardItems(view,
                "لوحة_محادثة_لغة_يومية", "دقائق_محادثة_لوحة"));
    }

    private static Map<String, Object> acValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("مر_شهور", m.get("since"));
        out.put("كل_شهور", m.get("every"));
        out.put("تكلفة", m.get("cost"));
        out.put("باقي_شهور", acMonthsLeft(
                m.get("since"), m.get("every")));
        out.put("حالة", acMaintenanceStatus(
                m.get("since"), m.get("every")));
        return out;
    }
    public static Object acMaintenanceCard(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_صيانة_مكيف_موسمية");
        int since = (int) num(a[1]), every = (int) num(a[2]);
        double cost = a.length > 3 ? num(a[3]) : 0;
        if (since < 0 || every <= 0) throw new RuntimeException(
                "شهور صيانة المكيف مش صالحة");
        if (cost < 0) throw new RuntimeException(
                "تكلفة صيانة المكيف ماينفعش تكون سالبة");
        LinearLayout box = card(parent, true,
                "بطاقة_صيانة_مكيف_موسمية", "build", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("since", (long) since);
        m.put("every", (long) every);
        m.put("cost", norm(cost));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = acValueOf(m);
            infoLine(content, "الحالة: " + text(value.get("حالة"))
                    + " — باقي " + text(value.get("باقي_شهور"))
                    + " شهر");
            infoLine(content, "تكلفة تقديرية: "
                    + text(value.get("تكلفة")) + " ج.م");
            progress(content, Math.min(1,
                    num(m.get("since")) / num(m.get("every"))),
                    SahlUI.ACCENT);
            actionButton(content, "سجل صيانة اليوم", true,
                    () -> completeAcMaintenance(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object acValue(Object view) {
        return acValueOf(handle(view, "بطاقة_صيانة_مكيف_موسمية",
                "قيمة_صيانة_مكيف"));
    }
    public static Object completeAcMaintenance(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_صيانة_مكيف_موسمية", "أكمل_صيانة_مكيف");
        if ((long) m.get("since") != 0) {
            m.put("since", 0L);
            redraw(m);
            fire(m, acValueOf(m));
        }
        return acValueOf(m);
    }
    public static Object acMonthsLeftOf(Object view) {
        return ((Map<?, ?>) acValue(view)).get("باقي_شهور");
    }

    private static Map<String, Object> campingValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("ليالي", m.get("nights"));
        out.put("أفراد", m.get("people"));
        out.put("سعر_فرد_ليلة", m.get("cost"));
        out.put("إجمالي", campingTotal(
                m.get("nights"), m.get("people"), m.get("cost")));
        out.put("للفرد", campingPerPerson(
                m.get("nights"), m.get("cost")));
        out.put("صورة", m.get("image"));
        out.put("جاهز", m.get("ready"));
        return out;
    }
    public static Object glassCampingNightCard(ViewGroup parent,
                                               Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 5, "بطاقة_تخييم_ليلة_زجاجية");
        int nights = (int) num(a[1]), people = (int) num(a[2]);
        double cost = num(a[3]);
        if (nights < 1 || nights > 30) throw new RuntimeException(
                "ليالي التخييم لازم 1..30");
        if (people < 1 || people > 50) throw new RuntimeException(
                "أفراد التخييم لازم 1..50");
        if (cost < 0) throw new RuntimeException(
                "تكلفة التخييم ماينفعش تكون سالبة");
        LinearLayout box = card(parent, true,
                "بطاقة_تخييم_ليلة_زجاجية", "star", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("nights", (long) nights);
        m.put("people", (long) people);
        m.put("cost", norm(cost));
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("ready", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            assetImage(content, text(m.get("image")));
            Map<String, Object> value = campingValueOf(m);
            infoLine(content, text(value.get("ليالي")) + " ليلة × "
                    + text(value.get("أفراد")) + " فرد");
            infoLine(content, "الإجمالي: "
                    + text(value.get("إجمالي")) + " ج.م — للفرد "
                    + text(value.get("للفرد")) + " ج.م");
            boolean ready = Boolean.TRUE.equals(m.get("ready"));
            actionButton(content,
                    ready ? "لسه مش جاهز" : "العدة جاهزة",
                    !ready, () -> toggleCampingReady(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object campingValue(Object view) {
        return campingValueOf(handle(view,
                "بطاقة_تخييم_ليلة_زجاجية", "قيمة_تخييم_ليلة"));
    }
    public static Object toggleCampingReady(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_تخييم_ليلة_زجاجية", "بدل_جاهزية_تخييم");
        m.put("ready", !Boolean.TRUE.equals(m.get("ready")));
        redraw(m);
        fire(m, m.get("ready"));
        return m.get("ready");
    }
    public static Object campingTotalOf(Object view) {
        return ((Map<?, ?>) campingValue(view)).get("إجمالي");
    }

    public static Object weeklyRunningBoard(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_تدريب_جري_أسبوعية");
        List<Map<String, Object>> items = validateRunning(a[0]);
        return board(parent, args, "لوحة_تدريب_جري_أسبوعية",
                "bolt", "تدريب جري الأسبوع", items,
                item -> text(item.get("كيلومترات")) + " كم",
                item -> item.put("تم",
                        !Boolean.TRUE.equals(item.get("تم"))),
                "اضغط يوماً بعد إنجازه؛ خطة من بياناتك مش مدرب");
    }
    public static Object runningValue(Object view) {
        return boardValue(view, "لوحة_تدريب_جري_أسبوعية",
                "قيمة_تدريب_جري");
    }
    public static Object toggleRunningDone(Object view,
                                           Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_تدريب_جري_أسبوعية", "بدل_تم_جري",
                "يوم جري");
    }
    public static Object runningDoneKmOf(Object view) {
        double total = 0;
        for (Map<String, Object> item : boardItems(view,
                "لوحة_تدريب_جري_أسبوعية",
                "كيلومترات_جري_لوحة")) {
            if (Boolean.TRUE.equals(item.get("تم")))
                total += num(item.get("كيلومترات"));
        }
        return round2(total);
    }

    private static Map<String, Object> novelValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("فصول", m.get("total"));
        out.put("قرأت", m.get("read"));
        out.put("باقية", Math.max(0L,
                (long) m.get("total") - (long) m.get("read")));
        out.put("صفحات_فصل", m.get("pages"));
        out.put("صفحات_باقية", novelPagesLeft(
                m.get("total"), m.get("read"), m.get("pages")));
        out.put("نسبة", novelChaptersPercent(
                m.get("read"), m.get("total")));
        return out;
    }
    public static Object novelChaptersCard(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_فصول_رواية_شهرية");
        int total = (int) num(a[1]), read = (int) num(a[2]);
        int pages = a.length > 3 ? (int) num(a[3]) : 12;
        if (total <= 0 || read < 0 || read > total)
            throw new RuntimeException("فصول الرواية مش صالحة");
        if (pages <= 0) throw new RuntimeException(
                "صفحات فصل الرواية لازم تكون موجبة");
        LinearLayout box = card(parent, true,
                "بطاقة_فصول_رواية_شهرية", "apps", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("total", (long) total);
        m.put("read", (long) read);
        m.put("pages", (long) pages);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = novelValueOf(m);
            infoLine(content, "قرأت " + text(value.get("قرأت"))
                    + " وباقي " + text(value.get("باقية"))
                    + " فصل — " + text(value.get("صفحات_باقية"))
                    + " صفحة تقريباً");
            progress(content, num(value.get("نسبة")) / 100,
                    SahlUI.ACCENT);
            if ((long) m.get("read") < (long) m.get("total"))
                actionButton(content, "خلصت فصل", true,
                        () -> readNovelChapter(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object novelValue(Object view) {
        return novelValueOf(handle(view,
                "بطاقة_فصول_رواية_شهرية", "قيمة_فصول_رواية"));
    }
    public static Object readNovelChapter(Object view,
                                          Object... args) {
        Map<String, Object> m = handle(view,
                "بطاقة_فصول_رواية_شهرية", "اقرأ_فصل_رواية");
        int amount = args.length > 0 ? (int) num(args[0]) : 1;
        if (amount <= 0) throw new RuntimeException(
                "فصول الرواية المقروءة لازم تكون موجبة");
        long read = (long) m.get("read");
        long next = Math.min((long) m.get("total"), read + amount);
        if (next != read) {
            m.put("read", next);
            redraw(m);
            fire(m, novelValueOf(m));
        }
        return novelValueOf(m);
    }
    public static Object novelLeftOf(Object view) {
        return ((Map<?, ?>) novelValue(view)).get("باقية");
    }
}
