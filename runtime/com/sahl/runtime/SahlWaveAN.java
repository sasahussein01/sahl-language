package com.sahl.runtime;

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
 * موجة AN — أندرويد وتصميم: أعمدة مقارنة فترتين وأشرطة
 * انحراف عن متوسط وقطاعات نصف دائرية ومقياس قوسي مدرج
 * (Canvas)، منتقيات كثافة قائمة ولون تمييز هادي وعرض زر
 * رئيسي وحشوة صفحة جانبية، حقلا رقم تتبع شحنة ورطوبة غرفة
 * يدوي، وبطاقات ولوحات زجاجية (قاعة دراسة/صيانة مكيفات/
 * مكتبة عامة/حقيبة سفر/طبيب عيون/أحواض سمك/مسرح/إطالة/
 * ملعب كرة قدم/قواعد عربية/نادي قراءة/أدراج مطبخ/جولة
 * أثرية/تحدي قراءة شهري). نفس دلالات wave_an_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حجز قاعة ولا شركة
 * صيانة ولا مكتبة ولا طبيب ولا مسرح ولا ملعب ولا نادي ولا
 * جولة حقيقية؛ الكثافة ولون التمييز وعرض الزر والحشوة قيم
 * معلنة، ورقم التتبع تنسيق شكلي مش تحقق من شركة شحن،
 * ووصف الرطوبة يدوي مش قياس حساس؛ الزجاج تدرج شفاف بلمعة
 * وحدود، والضبابية الحقيقية في زجاج_سائل على API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveAN {
    private SahlWaveAN() {}

    private static final int[] PALETTE = {
        0xFF315C7A, 0xFF2C6E7F, 0xFF256B57,
        0xFF8A6D3B, 0xFF5B7A6F, 0xFFB08968,
        0xFF4E8A74, 0xFF7A8B99};
    private static final String[][] LIST_DENSITIES = {
        {"مضغوطة", "44"}, {"متوازنة", "56"},
        {"مريحة", "68"}, {"واسعة", "80"}};
    private static final String[][] ACCENT_TONES = {
        {"فيروزي", "#2C6E7F"}, {"أخضر هادي", "#256B57"},
        {"أزرق مطفي", "#315C7A"}, {"رملي", "#8A6D3B"}};
    private static final String[][] PRIMARY_BUTTON_WIDTHS = {
        {"ضيق", "60"}, {"متوازن", "80"},
        {"واسع", "92"}, {"كامل", "100"}};
    private static final String[][] PAGE_SIDE_PADDINGS = {
        {"ضيقة", "12"}, {"متوازنة", "16"},
        {"واسعة", "24"}, {"فسيحة", "32"}};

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
            if (kind.equals(m.get("__uiAN"))) return m;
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
                    new int[]{0xD9E4EDF2, 0xCCFFFFFF, 0xD9E4EDF2});
            g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
            g.setStroke(dp(c, 1), 0xAA315C7A);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__uiAN", kind);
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
    public static Object periodChange(Object before, Object after) {
        if (num(before) <= 0) return 0L;
        return round1((num(after) - num(before)) / num(before) * 100);
    }
    public static Object periodDiff(Object before, Object after) {
        return round2(num(after) - num(before));
    }
    public static Object deviationFromMean(Object value, Object mean) {
        return round2(num(value) - num(mean));
    }
    public static Object deviationPercent(Object value, Object mean) {
        if (num(mean) == 0) return 0L;
        return round1((num(value) - num(mean))
                / Math.abs(num(mean)) * 100);
    }
    public static Object halfSectorShare(Object value, Object total) {
        return percent(num(value), num(total));
    }
    public static Object halfSectorAngle(Object value, Object total) {
        if (num(total) <= 0) return 0L;
        double ratio = Math.max(0, Math.min(1,
                num(value) / num(total)));
        return round1(ratio * 180);
    }
    public static Object arcGaugePercent(Object value, Object maximum) {
        return percent(num(value), num(maximum));
    }
    public static Object arcGaugeSegments(Object value, Object maximum) {
        if (num(maximum) <= 0) return 0L;
        double ratio = Math.max(0, Math.min(1,
                num(value) / num(maximum)));
        return (long) Math.floor(ratio * 12 + 0.5);
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object listDensityDp(Object name) {
        return tableValue(LIST_DENSITIES, name);
    }
    public static Object accentToneColor(Object name) {
        String wanted = text(name).trim();
        for (String[] row : ACCENT_TONES)
            if (row[0].equals(wanted)) return row[1];
        return "";
    }
    public static Object primaryButtonPercent(Object name) {
        return tableValue(PRIMARY_BUTTON_WIDTHS, name);
    }
    public static Object pageSidePaddingDp(Object name) {
        return tableValue(PAGE_SIDE_PADDINGS, name);
    }
    public static Object normalizeTracking(Object value) {
        String s = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s\\-_]+", "");
        if (!s.matches("TRK\\d{8}")) return "";
        return "TRK-" + s.substring(3);
    }
    public static Object isValidTracking(Object value) {
        return !normalizeTracking(value).equals("");
    }
    public static Object humidityLabel(Object percentValue) {
        double v = num(percentValue);
        if (v < 0 || v > 100) return "غير محسوبة";
        if (v < 30) return "جافة";
        if (v <= 55) return "مريحة";
        if (v <= 70) return "رطبة";
        return "عالية جداً";
    }
    public static Object humidityDiff(Object percentValue) {
        return round1(num(percentValue) - 45);
    }
    public static Object studySeatsLeft(Object seats, Object booked) {
        return (long) Math.max(0,
                (int) num(seats) - (int) num(booked));
    }
    public static Object studyRevenue(Object booked,
                                      Object pricePerSeat) {
        return round2(Math.max(0, (int) num(booked))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object studyOccupancy(Object booked, Object seats) {
        return percent((int) num(booked), (int) num(seats));
    }
    private static List<Map<String, Object>> namedRows(
            Object items, String[][] fields) {
        List<Map<String, Object>> rows = new ArrayList<>();
        List<Object> list = listOf(items);
        if (list == null) return rows;
        for (Object item : list) {
            Map<String, Object> row = new LinkedHashMap<>();
            Map<String, Object> map = mapOf(item);
            List<Object> tuple = listOf(item);
            for (int i = 0; i < fields.length; i++) {
                String ar = fields[i][0], en = fields[i][1];
                Object def = fields[i][2].equals("false")
                        ? Boolean.FALSE
                        : (Object) Long.parseLong(fields[i][2]);
                if (map != null) {
                    Object v = getAny(map, ar, en);
                    row.put(ar, v == null ? def : v);
                } else if (tuple != null) {
                    row.put(ar, i + 1 < tuple.size()
                            ? tuple.get(i + 1) : def);
                } else {
                    row.put(ar, def);
                }
            }
            rows.add(row);
        }
        return rows;
    }
    private static boolean truthy(Object v) {
        return v instanceof Boolean ? (Boolean) v : num(v) != 0;
    }
    public static Object acOverdueCount(Object items) {
        long n = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"أيام_باقية", "days_left", "0"},
                {"تم", "done", "false"}}))
            if (num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) n++;
        return n;
    }
    public static Object acNextDays(Object items) {
        long best = 0;
        boolean found = false;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"أيام_باقية", "days_left", "0"},
                {"تم", "done", "false"}})) {
            if (!truthy(r.get("تم"))) {
                long d = (int) num(r.get("أيام_باقية"));
                if (!found || d < best) best = d;
                found = true;
            }
        }
        return found ? best : 0L;
    }
    public static Object publicLibraryVisitsLeft(Object total,
                                                 Object used) {
        return (long) Math.max(0,
                (int) num(total) - (int) num(used));
    }
    public static Object publicLibraryVisitPrice(Object totalPrice,
                                                 Object totalVisits) {
        if ((int) num(totalVisits) <= 0) return 0L;
        return round2(Math.max(0, num(totalPrice))
                / (int) num(totalVisits));
    }
    public static Object travelBagWeight(Object items) {
        double sum = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"وزن", "weight", "0"}}))
            sum += Math.max(0, num(r.get("وزن")));
        return round2(sum);
    }
    public static Object travelBagPercent(Object items) {
        List<Map<String, Object>> rows = namedRows(items,
                new String[][]{{"تم", "done", "false"}});
        if (rows.isEmpty()) return 0L;
        long done = 0;
        for (Map<String, Object> r : rows)
            if (truthy(r.get("تم"))) done++;
        return percent(done, rows.size());
    }
    public static Object eyeBalance(Object price, Object deposit) {
        return round2(Math.max(0, num(price) - num(deposit)));
    }
    public static Object eyeDepositPercent(Object deposit,
                                           Object price) {
        return percent(num(deposit), num(price));
    }
    public static Object fishTanksNeedingChange(Object items) {
        long n = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"كل_أيام", "every", "0"},
                {"مر_أيام", "passed", "0"}}))
            if (num(r.get("كل_أيام")) > 0
                    && num(r.get("مر_أيام"))
                            >= num(r.get("كل_أيام"))) n++;
        return n;
    }
    public static Object fishTotalLitres(Object items) {
        double sum = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"لترات", "litres", "0"}}))
            sum += Math.max(0, num(r.get("لترات")));
        return round2(sum);
    }
    public static Object theatreTicketsTotal(Object adults,
                                             Object children,
                                             Object adultPrice,
                                             Object childPrice) {
        return round2(Math.max(0, (int) num(adults))
                * Math.max(0, num(adultPrice))
                + Math.max(0, (int) num(children))
                * Math.max(0, num(childPrice)));
    }
    public static Object theatreVisitorsCount(Object adults,
                                              Object children) {
        return (long) (Math.max(0, (int) num(adults))
                + Math.max(0, (int) num(children)));
    }
    public static Object stretchingMinutesDone(Object items) {
        double sum = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"دقائق", "minutes", "0"},
                {"تم", "done", "false"}}))
            if (truthy(r.get("تم")))
                sum += Math.max(0, num(r.get("دقائق")));
        return norm(sum);
    }
    public static Object stretchingPercent(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"دقائق", "minutes", "0"}}))
            total += Math.max(0, num(r.get("دقائق")));
        return percent(num(stretchingMinutesDone(items)), total);
    }
    public static Object footballPitchTotal(Object hours,
                                            Object pricePerHour) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(pricePerHour)));
    }
    public static Object footballPlayerShare(Object hours,
                                             Object pricePerHour,
                                             Object players) {
        if ((int) num(players) <= 0) return 0L;
        return round2(num(footballPitchTotal(hours, pricePerHour))
                / (int) num(players));
    }
    public static Object grammarRulesLeft(Object items) {
        long n = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"قواعد", "rules", "0"},
                {"متقنة", "mastered", "0"}}))
            n += Math.max(0, (int) num(r.get("قواعد"))
                    - (int) num(r.get("متقنة")));
        return n;
    }
    public static Object grammarPercent(Object items) {
        long total = 0, done = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"قواعد", "rules", "0"},
                {"متقنة", "mastered", "0"}})) {
            total += Math.max(0, (int) num(r.get("قواعد")));
            done += Math.max(0, (int) num(r.get("متقنة")));
        }
        return percent(done, total);
    }
    public static Object readingMeetingsLeft(Object total,
                                             Object attended) {
        return (long) Math.max(0,
                (int) num(total) - (int) num(attended));
    }
    public static Object readingMeetingPrice(Object totalPrice,
                                             Object totalMeetings) {
        if ((int) num(totalMeetings) <= 0) return 0L;
        return round2(Math.max(0, num(totalPrice))
                / (int) num(totalMeetings));
    }
    public static Object kitchenFreePlaces(Object items) {
        long n = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"أدوات", "tools", "0"},
                {"سعة", "capacity", "0"}}))
            n += Math.max(0, (int) num(r.get("سعة"))
                    - (int) num(r.get("أدوات")));
        return n;
    }
    public static Object kitchenOccupancy(Object items) {
        long tools = 0, capacity = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"أدوات", "tools", "0"},
                {"سعة", "capacity", "0"}})) {
            tools += Math.max(0, (int) num(r.get("أدوات")));
            capacity += Math.max(0, (int) num(r.get("سعة")));
        }
        return percent(tools, capacity);
    }
    public static Object archaeologyTotal(Object people,
                                          Object pricePerPerson) {
        return round2(Math.max(0, (int) num(people))
                * Math.max(0, num(pricePerPerson)));
    }
    public static Object archaeologyHourPrice(Object people,
                                              Object pricePerPerson,
                                              Object hours) {
        if (num(hours) <= 0) return 0L;
        return round2(num(archaeologyTotal(people, pricePerPerson))
                / num(hours));
    }
    public static Object monthlyPagesTotal(Object items) {
        long n = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"صفحات", "pages", "0"}}))
            n += Math.max(0, (int) num(r.get("صفحات")));
        return n;
    }
    public static Object monthlyGoalDays(Object items) {
        long n = 0;
        for (Map<String, Object> r : namedRows(items, new String[][]{
                {"صفحات", "pages", "0"},
                {"هدف", "goal", "20"}}))
            if (num(r.get("هدف")) > 0
                    && num(r.get("صفحات")) >= num(r.get("هدف"))) n++;
        return n;
    }
    public static Object androidAnComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_أعمدة_مقارنة_فترتين",
            "رسم_أشرطة_انحراف_عن_متوسط",
            "رسم_قطاعات_نصف_دائرية",
            "رسم_مقياس_قوسي_مدرج",
            "منتقي_كثافة_قائمة_واجهة",
            "منتقي_لون_تمييز_هادي",
            "منتقي_عرض_زر_رئيسي",
            "منتقي_حشوة_صفحة_جانبية",
            "حقل_رقم_تتبع_شحنة",
            "حقل_رطوبة_غرفة_يدوي",
            "بطاقة_حجز_قاعة_دراسة",
            "لوحة_صيانة_مكيفات_شهرية",
            "بطاقة_اشتراك_مكتبة_عامة",
            "لوحة_تجهيز_حقيبة_سفر",
            "بطاقة_موعد_طبيب_عيون",
            "لوحة_متابعة_أحواض_سمك",
            "بطاقة_تذكرة_مسرح_زجاجية",
            "لوحة_تمارين_إطالة_يومية",
            "بطاقة_حجز_ملعب_كرة_قدم",
            "لوحة_مراجعة_قواعد_عربية",
            "بطاقة_اشتراك_نادي_قراءة",
            "لوحة_تنظيم_أدراج_مطبخ",
            "بطاقة_جولة_أثرية_زجاجية",
            "لوحة_تحدي_قراءة_شهري"};
        out.addAll(Arrays.asList(names));
        return out;
    }

    // ---------------- تحقق مدخلات المكونات ----------------
    private static List<Object> items(Object value, int lo, int hi,
                                      String label) {
        List<Object> list = listOf(value);
        if (list == null || list.size() < lo || list.size() > hi)
            throw new RuntimeException(
                    label + " بياخد من " + lo + " لـ" + hi + " عنصراً");
        return list;
    }
    private static List<Map<String, Object>> namedItems(
            Object value, int lo, int hi, String label,
            String[][] fields) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (Object item : items(value, lo, hi, label)) {
            String name;
            Map<String, Object> raw = new LinkedHashMap<>();
            Map<String, Object> map = mapOf(item);
            List<Object> tuple = listOf(item);
            if (map != null) {
                Object n = getAny(map, "اسم", "name");
                if (n == null) n = getAny(map, "عنوان", "title");
                name = text(n);
                raw.putAll(map);
            } else if (tuple != null && !tuple.isEmpty()) {
                name = text(tuple.get(0));
                for (int i = 0; i < fields.length; i++)
                    if (i + 1 < tuple.size())
                        raw.put(fields[i][0], tuple.get(i + 1));
            } else {
                name = text(item);
            }
            if (name.isEmpty() || names.contains(name))
                throw new RuntimeException(
                        "عنصر " + label + " من غير اسم أو اسمه مكرر");
            names.add(name);
            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("اسم", name);
            for (String[] f : fields) {
                Object def = f[2].equals("false")
                        ? Boolean.FALSE
                        : (f[2].contains(".")
                                ? (Object) Double.parseDouble(f[2])
                                : (Object) Long.parseLong(f[2]));
                Object v = getAny(raw, f[0], f[1]);
                entry.put(f[0], v == null ? def : v);
            }
            out.add(entry);
        }
        return out;
    }
    private interface Validator {
        List<Map<String, Object>> validate(Object value);
    }
    private static List<Map<String, Object>> validatePeriod(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 2, 8,
                "رسم_أعمدة_مقارنة_فترتين", new String[][]{
                {"قبل", "before", "0"}, {"بعد", "after", "0"}})) {
            double before = num(r.get("قبل"));
            double after = num(r.get("بعد"));
            if (before < 0 || after < 0)
                throw new RuntimeException(
                        "قيم مقارنة الفترتين ماينفعش تكون سالبة");
            if (before == 0 && after == 0)
                throw new RuntimeException(
                        "عنصر مقارنة الفترتين لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("قبل", norm(before));
            e.put("بعد", norm(after));
            e.put("فرق", periodDiff(before, after));
            e.put("نمو", periodChange(before, after));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateDeviation(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 2, 12,
                "رسم_أشرطة_انحراف_عن_متوسط", new String[][]{
                {"قيمة", "value", "0"}, {"متوسط", "mean", "0"}})) {
            double val = num(r.get("قيمة"));
            double mean = num(r.get("متوسط"));
            if (mean == 0)
                throw new RuntimeException(
                        "متوسط أشرطة الانحراف ماينفعش يكون صفراً");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("قيمة", norm(val));
            e.put("متوسط", norm(mean));
            e.put("انحراف", deviationFromMean(val, mean));
            e.put("نسبة", deviationPercent(val, mean));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateHalf(
            Object value) {
        List<Map<String, Object>> rows = namedItems(value, 2, 8,
                "رسم_قطاعات_نصف_دائرية", new String[][]{
                {"قيمة", "value", "0"}});
        double total = 0;
        for (Map<String, Object> r : rows)
            total += Math.max(0, num(r.get("قيمة")));
        if (total <= 0)
            throw new RuntimeException(
                    "مجموع قطاعات النصف دائرية لازم يكون موجباً");
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double val = num(r.get("قيمة"));
            if (val < 0)
                throw new RuntimeException(
                        "قيمة القطاع النصف دائري ماينفعش تكون سالبة");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("قيمة", norm(val));
            e.put("حصة", halfSectorShare(val, total));
            e.put("زاوية", halfSectorAngle(val, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateArc(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 6,
                "رسم_مقياس_قوسي_مدرج", new String[][]{
                {"قيمة", "value", "0"},
                {"أقصى", "maximum", "100"}})) {
            double val = num(r.get("قيمة"));
            double maximum = num(r.get("أقصى"));
            if (maximum <= 0)
                throw new RuntimeException(
                        "أقصى المقياس القوسي لازم يكون موجباً");
            if (val < 0 || val > maximum)
                throw new RuntimeException(
                        "قيمة المقياس القوسي لازم بين صفر والأقصى");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("قيمة", norm(val));
            e.put("أقصى", norm(maximum));
            e.put("قطاعات", arcGaugeSegments(val, maximum));
            e.put("نسبة", arcGaugePercent(val, maximum));
            e.put("باقي", round2(maximum - val));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateAc(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 20,
                "لوحة_صيانة_مكيفات_شهرية", new String[][]{
                {"أيام_باقية", "days_left", "30"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 365)
                throw new RuntimeException(
                        "أيام صيانة المكيفات لازم -365..365");
            boolean done = truthy(r.get("تم"));
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("أيام_باقية", (long) days);
            e.put("تم", done);
            e.put("متأخر", days < 0 && !done);
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateTravel(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 40,
                "لوحة_تجهيز_حقيبة_سفر", new String[][]{
                {"وزن", "weight", "0.5"},
                {"تم", "done", "false"}})) {
            double weight = num(r.get("وزن"));
            if (weight <= 0 || weight > 30)
                throw new RuntimeException(
                        "وزن صنف الحقيبة لازم أكبر من صفر ولحد 30 كيلو");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("وزن", norm(weight));
            e.put("تم", truthy(r.get("تم")));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateFish(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 20,
                "لوحة_متابعة_أحواض_سمك", new String[][]{
                {"كل_أيام", "every", "7"},
                {"مر_أيام", "passed", "0"},
                {"لترات", "litres", "40"}})) {
            int every = (int) num(r.get("كل_أيام"));
            int passed = (int) num(r.get("مر_أيام"));
            double litres = num(r.get("لترات"));
            if (every <= 0 || passed < 0
                    || litres <= 0 || litres > 5000)
                throw new RuntimeException(
                        "أحواض السمك لازم كل_أيام موجب ولترات 1..5000");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("كل_أيام", (long) every);
            e.put("مر_أيام", (long) passed);
            e.put("لترات", norm(litres));
            e.put("يحتاج_تغيير", passed >= every);
            e.put("باقي_أيام", (long) Math.max(0, every - passed));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateStretching(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 20,
                "لوحة_تمارين_إطالة_يومية", new String[][]{
                {"دقائق", "minutes", "5"},
                {"تم", "done", "false"}})) {
            double minutes = num(r.get("دقائق"));
            if (minutes <= 0 || minutes > 120)
                throw new RuntimeException(
                        "دقائق تمرين الإطالة لازم 1..120");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("دقائق", norm(minutes));
            e.put("تم", truthy(r.get("تم")));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateGrammar(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 30,
                "لوحة_مراجعة_قواعد_عربية", new String[][]{
                {"قواعد", "rules", "10"},
                {"متقنة", "mastered", "0"}})) {
            int rules = (int) num(r.get("قواعد"));
            int mastered = (int) num(r.get("متقنة"));
            if (rules <= 0 || mastered < 0 || mastered > rules)
                throw new RuntimeException(
                        "قواعد المجموعة لازم موجبة والمتقنة بين صفر وعددها");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("قواعد", (long) rules);
            e.put("متقنة", (long) mastered);
            e.put("باقية", (long) (rules - mastered));
            e.put("نسبة", percent(mastered, rules));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateKitchen(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_تنظيم_أدراج_مطبخ", new String[][]{
                {"أدوات", "tools", "0"},
                {"سعة", "capacity", "20"}})) {
            int tools = (int) num(r.get("أدوات"));
            int capacity = (int) num(r.get("سعة"));
            if (capacity <= 0 || tools < 0 || tools > capacity)
                throw new RuntimeException(
                        "سعة الدرج لازم موجبة والأدوات بين صفر والسعة");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("أدوات", (long) tools);
            e.put("سعة", (long) capacity);
            e.put("فاضي", (long) (capacity - tools));
            e.put("نسبة", percent(tools, capacity));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateMonthly(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 31,
                "لوحة_تحدي_قراءة_شهري", new String[][]{
                {"صفحات", "pages", "0"},
                {"هدف", "goal", "20"}})) {
            int pages = (int) num(r.get("صفحات"));
            int goal = (int) num(r.get("هدف"));
            if (pages < 0 || pages > 2000 || goal <= 0)
                throw new RuntimeException(
                        "صفحات اليوم لازم 0..2000 والهدف موجب");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("صفحات", (long) pages);
            e.put("هدف", (long) goal);
            e.put("وصل", pages >= goal);
            e.put("نسبة", percent(pages, goal));
            out.add(e);
        }
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private interface ChartDraw {
        void draw(Canvas canvas, Context c, int w, int h,
                  List<Map<String, Object>> rows);
    }
    private static View chartView(Context c, int heightDp,
                                  ChartDraw draw,
                                  Map<String, Object> m) {
        View v = new View(c) {
            @Override protected void onDraw(Canvas canvas) {
                super.onDraw(canvas);
                @SuppressWarnings("unchecked")
                List<Map<String, Object>> rows =
                        (List<Map<String, Object>>) m.get("value");
                if (rows != null)
                    draw.draw(canvas, c, getWidth(), getHeight(),
                            rows);
            }
        };
        v.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, heightDp)));
        v.setContentDescription("رسم بياني");
        return v;
    }
    private static Paint paint(int color, float width) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(color);
        p.setStrokeWidth(width);
        p.setStrokeCap(Paint.Cap.ROUND);
        return p;
    }
    private static void drawText(Canvas canvas, Context c, String s,
                                 float x, float y, int color,
                                 boolean bold, Paint.Align align) {
        Paint p = paint(color, 1);
        p.setTextSize(dp(c, 12) * SahlUI.FONT_SCALE);
        p.setTypeface(SahlUI.font(bold));
        p.setTextAlign(align);
        canvas.drawText(s, x, y, p);
    }
    private static Object chart(ViewGroup parent, Object[] args,
                                String kind, String iconName,
                                String title, int heightDp,
                                Validator validator, ChartDraw draw) {
        arity(args, 1, 2, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        if (rest.length == 0)
            throw new RuntimeException(kind + " محتاجة بيانات");
        List<Map<String, Object>> rows = validator.validate(rest[0]);
        LinearLayout box = card(parent, false, kind, iconName, title);
        Map<String, Object> m = state(box);
        m.put("value", rows);
        m.put("__cb", cb[0]);
        View view = chartView(parent.getContext(), heightDp, draw, m);
        content(m).addView(view, SahlUI.lp(content(m), 4));
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> chartRows(
            Map<String, Object> m) {
        return (List<Map<String, Object>>) m.get("value");
    }
    private static Object chartValue(Object view, String kind,
                                     String name) {
        return copyMaps(chartRows(handle(view, kind, name)));
    }
    private static Object chartUpdate(Object view, Object data,
                                      String kind, String name,
                                      Validator validator) {
        Map<String, Object> m = handle(view, kind, name);
        List<Map<String, Object>> rows = validator.validate(data);
        m.put("value", rows);
        redraw(m);
        fire(m, copyMaps(rows));
        return copyMaps(rows);
    }
    private static Object chartMetric(Object view, String kind,
                                      String name, String key,
                                      boolean absolute) {
        Map<String, Object> m = handle(view, kind, name);
        Map<String, Object> best = null;
        double bestVal = 0;
        for (Map<String, Object> r : chartRows(m)) {
            double v = absolute ? Math.abs(num(r.get(key)))
                    : num(r.get(key));
            if (best == null || v > bestVal) {
                best = r;
                bestVal = v;
            }
        }
        return best == null ? null
                : new LinkedHashMap<>(best);
    }

    public static Object periodComparisonColumns(ViewGroup parent,
                                                 Object... args) {
        return chart(parent, args, "رسم_أعمدة_مقارنة_فترتين",
                "apps", "مقارنة فترتين", 240,
                SahlWaveAN::validatePeriod,
                (canvas, c, w, h, rows) -> {
                    double max = 1;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max, Math.max(
                                num(r.get("قبل")),
                                num(r.get("بعد"))));
                    float base = h - dp(c, 42);
                    float top = dp(c, 34);
                    Paint axis = paint(SahlUI.OUTLINE, dp(c, 1));
                    canvas.drawLine(dp(c, 8), base, w - dp(c, 8),
                            base, axis);
                    // مفتاح: قبل رملي / بعد فيروزي
                    Paint beforePaint = paint(0xFFB08968, 1);
                    beforePaint.setStyle(Paint.Style.FILL);
                    Paint afterPaint = paint(0xFF2C6E7F, 1);
                    afterPaint.setStyle(Paint.Style.FILL);
                    canvas.drawRect(dp(c, 10), dp(c, 6), dp(c, 24),
                            dp(c, 18), beforePaint);
                    drawText(canvas, c, "قبل", dp(c, 28), dp(c, 18),
                            SahlUI.TEXT_DIM, false, Paint.Align.LEFT);
                    canvas.drawRect(dp(c, 70), dp(c, 6), dp(c, 84),
                            dp(c, 18), afterPaint);
                    drawText(canvas, c, "بعد", dp(c, 88), dp(c, 18),
                            SahlUI.TEXT_DIM, false, Paint.Align.LEFT);
                    float slot = (w - dp(c, 16)) / (float) rows.size();
                    float barW = Math.max(dp(c, 8), slot * 0.30f);
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float cx = dp(c, 8) + slot * i + slot / 2f;
                        float bh = (float) (num(r.get("قبل")) / max
                                * (base - top));
                        float ah = (float) (num(r.get("بعد")) / max
                                * (base - top));
                        canvas.drawRoundRect(new RectF(
                                cx - barW - dp(c, 2), base - bh,
                                cx - dp(c, 2), base),
                                dp(c, 5), dp(c, 5), beforePaint);
                        canvas.drawRoundRect(new RectF(
                                cx + dp(c, 2), base - ah,
                                cx + barW + dp(c, 2), base),
                                dp(c, 5), dp(c, 5), afterPaint);
                        drawText(canvas, c, text(r.get("اسم")), cx,
                                h - dp(c, 24), SahlUI.TEXT, true,
                                Paint.Align.CENTER);
                        drawText(canvas, c,
                                text(r.get("نمو")) + "%", cx,
                                h - dp(c, 8), SahlUI.TEXT_DIM, false,
                                Paint.Align.CENTER);
                    }
                });
    }
    public static Object periodValue(Object view) {
        return chartValue(view, "رسم_أعمدة_مقارنة_فترتين",
                "قيمة_مقارنة_فترتين");
    }
    public static Object updatePeriod(Object view, Object data) {
        return chartUpdate(view, data, "رسم_أعمدة_مقارنة_فترتين",
                "حدث_مقارنة_فترتين", SahlWaveAN::validatePeriod);
    }
    public static Object periodTop(Object view) {
        return chartMetric(view, "رسم_أعمدة_مقارنة_فترتين",
                "أكبر_نمو_فترتين", "نمو", false);
    }

    public static Object meanDeviationBars(ViewGroup parent,
                                           Object... args) {
        return chart(parent, args, "رسم_أشرطة_انحراف_عن_متوسط",
                "apps", "انحراف عن المتوسط", 250,
                SahlWaveAN::validateDeviation,
                (canvas, c, w, h, rows) -> {
                    double max = 1;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max,
                                Math.abs(num(r.get("انحراف"))));
                    float labelW = dp(c, 74);
                    float center = labelW
                            + (w - labelW - dp(c, 56)) / 2f;
                    float half = (w - labelW - dp(c, 56)) / 2f;
                    Paint axis = paint(SahlUI.OUTLINE, dp(c, 2));
                    canvas.drawLine(center, dp(c, 10), center,
                            h - dp(c, 10), axis);
                    drawText(canvas, c, "المتوسط", center, dp(c, 14),
                            SahlUI.TEXT_DIM, false,
                            Paint.Align.CENTER);
                    float slot = (h - dp(c, 28)) / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        double dev = num(r.get("انحراف"));
                        float cy = dp(c, 24) + slot * i + slot / 2f;
                        float len = (float) (Math.abs(dev) / max
                                * half);
                        Paint bar = paint(dev >= 0 ? 0xFF256B57
                                : 0xFF9C3B2E, 1);
                        bar.setStyle(Paint.Style.FILL);
                        float left = dev >= 0 ? center : center - len;
                        canvas.drawRoundRect(new RectF(left,
                                cy - dp(c, 8), left + len,
                                cy + dp(c, 8)), dp(c, 6), dp(c, 6),
                                bar);
                        drawText(canvas, c, text(r.get("اسم")),
                                dp(c, 6), cy + dp(c, 4), SahlUI.TEXT,
                                true, Paint.Align.LEFT);
                        drawText(canvas, c, text(r.get("انحراف")),
                                w - dp(c, 6), cy + dp(c, 4),
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object deviationValue(Object view) {
        return chartValue(view, "رسم_أشرطة_انحراف_عن_متوسط",
                "قيمة_انحراف_متوسط");
    }
    public static Object updateDeviation(Object view, Object data) {
        return chartUpdate(view, data, "رسم_أشرطة_انحراف_عن_متوسط",
                "حدث_انحراف_متوسط", SahlWaveAN::validateDeviation);
    }
    public static Object deviationFarthest(Object view) {
        return chartMetric(view, "رسم_أشرطة_انحراف_عن_متوسط",
                "أبعد_انحراف_متوسط", "انحراف", true);
    }

    public static Object halfDonutSectors(ViewGroup parent,
                                          Object... args) {
        return chart(parent, args, "رسم_قطاعات_نصف_دائرية",
                "apps", "قطاعات نصف دائرية", 250,
                SahlWaveAN::validateHalf,
                (canvas, c, w, h, rows) -> {
                    float cx = w / 2f;
                    float cy = dp(c, 150);
                    float radius = Math.min(w / 2f - dp(c, 24),
                            dp(c, 128));
                    RectF oval = new RectF(cx - radius, cy - radius,
                            cx + radius, cy + radius);
                    float start = 180f;
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float sweep = (float) num(r.get("زاوية"));
                        Paint seg = paint(
                                PALETTE[i % PALETTE.length],
                                dp(c, 34));
                        seg.setStyle(Paint.Style.STROKE);
                        if (sweep > 0)
                            canvas.drawArc(oval, start,
                                    Math.max(1f, sweep - 2f), false,
                                    seg);
                        start += sweep;
                    }
                    double total = 0;
                    for (Map<String, Object> r : rows)
                        total += num(r.get("قيمة"));
                    drawText(canvas, c, text(norm(total)), cx,
                            cy - dp(c, 8), SahlUI.TEXT, true,
                            Paint.Align.CENTER);
                    drawText(canvas, c, "المجموع", cx, cy + dp(c, 14),
                            SahlUI.TEXT_DIM, false,
                            Paint.Align.CENTER);
                    float ly = dp(c, 178);
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        Paint dot = paint(
                                PALETTE[i % PALETTE.length], 1);
                        dot.setStyle(Paint.Style.FILL);
                        float x = dp(c, 14)
                                + (i % 2) * (w / 2f);
                        float y = ly + (i / 2) * dp(c, 20);
                        canvas.drawCircle(x + dp(c, 6), y - dp(c, 4),
                                dp(c, 6), dot);
                        drawText(canvas, c,
                                text(r.get("اسم")) + " "
                                        + text(r.get("حصة")) + "%",
                                x + dp(c, 18), y, SahlUI.TEXT, false,
                                Paint.Align.LEFT);
                    }
                });
    }
    public static Object halfSectorsValue(Object view) {
        return chartValue(view, "رسم_قطاعات_نصف_دائرية",
                "قيمة_قطاعات_نصف");
    }
    public static Object updateHalfSectors(Object view, Object data) {
        return chartUpdate(view, data, "رسم_قطاعات_نصف_دائرية",
                "حدث_قطاعات_نصف", SahlWaveAN::validateHalf);
    }
    public static Object halfSectorTop(Object view) {
        return chartMetric(view, "رسم_قطاعات_نصف_دائرية",
                "أكبر_قطاع_نصف", "قيمة", false);
    }

    public static Object segmentedArcGauges(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_مقياس_قوسي_مدرج",
                "apps", "مقياس قوسي مدرج", 260,
                SahlWaveAN::validateArc,
                (canvas, c, w, h, rows) -> {
                    int cols = rows.size() <= 2 ? rows.size() : 3;
                    int lines = (rows.size() + cols - 1) / cols;
                    float cellW = w / (float) cols;
                    float cellH = h / (float) lines;
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float cx = cellW * (i % cols) + cellW / 2f;
                        float cy = cellH * (i / cols) + cellH * 0.62f;
                        float radius = Math.min(cellW, cellH) * 0.36f;
                        RectF oval = new RectF(cx - radius,
                                cy - radius, cx + radius,
                                cy + radius);
                        int filled = (int) num(r.get("قطاعات"));
                        for (int s = 0; s < 12; s++) {
                            Paint seg = paint(s < filled
                                    ? PALETTE[i % PALETTE.length]
                                    : SahlUI.SURFACE_HIGH, dp(c, 10));
                            seg.setStyle(Paint.Style.STROKE);
                            canvas.drawArc(oval, 180 + s * 15f,
                                    11f, false, seg);
                        }
                        drawText(canvas, c,
                                text(r.get("نسبة")) + "%", cx,
                                cy - dp(c, 4), SahlUI.TEXT, true,
                                Paint.Align.CENTER);
                        drawText(canvas, c, text(r.get("اسم")), cx,
                                cy + dp(c, 18), SahlUI.TEXT_DIM,
                                false, Paint.Align.CENTER);
                    }
                });
    }
    public static Object arcGaugeValue(Object view) {
        return chartValue(view, "رسم_مقياس_قوسي_مدرج",
                "قيمة_مقياس_قوسي");
    }
    public static Object updateArcGauge(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مقياس_قوسي_مدرج",
                "حدث_مقياس_قوسي", SahlWaveAN::validateArc);
    }
    public static Object arcGaugeClosest(Object view) {
        return chartMetric(view, "رسم_مقياس_قوسي_مدرج",
                "أقرب_مقياس_قوسي", "نسبة", false);
    }

    // ---------------- منتقيات ----------------
    private static String normTable(String[][] table, Object v) {
        if (v instanceof Number) {
            int i = Math.max(0, Math.min(table.length - 1,
                    (int) num(v)));
            return table[i][0];
        }
        String wanted = text(v).trim();
        for (String[] row : table)
            if (row[0].equals(wanted)) return wanted;
        return null;
    }
    private static Object optionPicker(ViewGroup parent,
                                       Object[] args, String kind,
                                       String iconName,
                                       String[][] table) {
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = rest.length > 0 ? text(rest[0]) : kind;
        String chosen = rest.length > 1 && rest[1] != null
                && !text(rest[1]).isEmpty()
                ? normTable(table, rest[1]) : table[1][0];
        if (chosen == null)
            throw new RuntimeException(kind + " اختيار مش معروف «"
                    + text(rest[1]) + "»");
        LinearLayout box = card(parent, false, kind, iconName, title);
        Map<String, Object> m = state(box);
        m.put("value", chosen);
        m.put("__cb", cb[0]);
        Runnable[] redrawRef = new Runnable[1];
        redrawRef[0] = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            LinearLayout r = row(parent.getContext());
            for (String[] option : table) {
                TextView b = pill(parent.getContext(), option[0],
                        option[0].equals(m.get("value")));
                b.setOnClickListener(v ->
                        setValue(m, "value", option[0]));
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginEnd(dp(parent.getContext(), 6));
                r.addView(b, lp);
            }
            content.addView(r, SahlUI.lp(content, 4));
            infoLine(content, "المختار: " + text(m.get("value"))
                    + " — " + text(tableValue(table,
                            m.get("value"))));
        };
        m.put("__redraw", redrawRef[0]);
        redrawRef[0].run();
        return box;
    }
    private static Object setOption(Object view, String kind,
                                    String name, String[][] table,
                                    Object value) {
        Map<String, Object> m = handle(view, kind, name);
        String chosen = normTable(table, value);
        if (chosen == null)
            throw new RuntimeException(
                    kind + " اختيار مش معروف «" + text(value) + "»");
        setValue(m, "value", chosen);
        return chosen;
    }
    private static Object optionValue(Object view, String kind,
                                      String name) {
        return handle(view, kind, name).get("value");
    }
    public static Object listDensityPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_كثافة_قائمة_واجهة",
                "menu", LIST_DENSITIES);
    }
    public static Object listDensityValue(Object view) {
        return optionValue(view, "منتقي_كثافة_قائمة_واجهة",
                "قيمة_كثافة_قائمة");
    }
    public static Object setListDensity(Object view, Object value) {
        return setOption(view, "منتقي_كثافة_قائمة_واجهة",
                "عين_كثافة_قائمة", LIST_DENSITIES, value);
    }
    public static Object listDensityDpOf(Object view) {
        return listDensityDp(listDensityValue(view));
    }
    public static Object accentTonePicker(ViewGroup parent,
                                          Object... args) {
        return optionPicker(parent, args, "منتقي_لون_تمييز_هادي",
                "palette", ACCENT_TONES);
    }
    public static Object accentToneValue(Object view) {
        return optionValue(view, "منتقي_لون_تمييز_هادي",
                "قيمة_لون_تمييز");
    }
    public static Object setAccentTone(Object view, Object value) {
        return setOption(view, "منتقي_لون_تمييز_هادي",
                "عين_لون_تمييز", ACCENT_TONES, value);
    }
    public static Object accentToneColorOf(Object view) {
        return accentToneColor(accentToneValue(view));
    }
    public static Object primaryButtonWidthPicker(ViewGroup parent,
                                                  Object... args) {
        return optionPicker(parent, args, "منتقي_عرض_زر_رئيسي",
                "touch_app", PRIMARY_BUTTON_WIDTHS);
    }
    public static Object primaryButtonValue(Object view) {
        return optionValue(view, "منتقي_عرض_زر_رئيسي",
                "قيمة_عرض_زر");
    }
    public static Object setPrimaryButton(Object view, Object value) {
        return setOption(view, "منتقي_عرض_زر_رئيسي",
                "عين_عرض_زر", PRIMARY_BUTTON_WIDTHS, value);
    }
    public static Object primaryButtonPercentOf(Object view) {
        return primaryButtonPercent(primaryButtonValue(view));
    }
    public static Object pageSidePaddingPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_حشوة_صفحة_جانبية",
                "apps", PAGE_SIDE_PADDINGS);
    }
    public static Object pagePaddingValue(Object view) {
        return optionValue(view, "منتقي_حشوة_صفحة_جانبية",
                "قيمة_حشوة_صفحة");
    }
    public static Object setPagePadding(Object view, Object value) {
        return setOption(view, "منتقي_حشوة_صفحة_جانبية",
                "عين_حشوة_صفحة", PAGE_SIDE_PADDINGS, value);
    }
    public static Object pagePaddingDpOf(Object view) {
        return pageSidePaddingDp(pagePaddingValue(view));
    }

    // ---------------- حقول ----------------
    private static EditText styledInput(Context c, String value,
                                        String hint, int inputType) {
        EditText input = new EditText(c);
        input.setText(value);
        input.setHint(hint);
        input.setInputType(inputType);
        input.setTextSize(15f * SahlUI.FONT_SCALE);
        input.setTextColor(SahlUI.TEXT);
        input.setTypeface(SahlUI.font(false));
        input.setMinHeight(dp(c, 52));
        input.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        input.setBackground(bg(c, SahlUI.SURFACE_HIGH, 14));
        input.setImeOptions(EditorInfo.IME_ACTION_DONE);
        input.setContentDescription(hint);
        return input;
    }
    public static Object shipmentTrackingInput(ViewGroup parent,
                                               Object... args) {
        String kind = "حقل_رقم_تتبع_شحنة";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeTracking(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رقم التتبع لازم بصيغة TRK-12345678");
        LinearLayout box = card(parent, false, kind, "send", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c, value, "TRK-12345678",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        LinearLayout content = content(m);
        content.addView(input, SahlUI.lp(content, 4));
        TextView status = label(c, value.isEmpty()
                ? "تنسيق شكلي بس، مش تحقق من شركة شحن"
                : "صيغة صحيحة: " + value, 13f, SahlUI.TEXT_DIM,
                false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            String v = text(m.get("value"));
            if (!input.getText().toString().equals(v))
                input.setText(v);
            status.setText(v.isEmpty()
                    ? "تنسيق شكلي بس، مش تحقق من شركة شحن"
                    : "صيغة صحيحة: " + v);
        });
        actionButton(content, "تأكيد الرقم", true, () -> {
            String typed = input.getText().toString().trim();
            String normalized = typed.isEmpty() ? ""
                    : text(normalizeTracking(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم TRK-12345678");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object trackingValue(Object view) {
        return handle(view, "حقل_رقم_تتبع_شحنة",
                "قيمة_رقم_تتبع").get("value");
    }
    public static Object setTracking(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رقم_تتبع_شحنة",
                "عين_رقم_تتبع");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeTracking(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رقم التتبع لازم بصيغة TRK-12345678");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object trackingValid(Object view) {
        return isValidTracking(trackingValue(view));
    }
    private static Object parseHumidity(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("-?\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "رطوبة الغرفة لازم رقماً بين 0 و100");
        double v = num(value);
        if (v < 0 || v > 100)
            throw new RuntimeException(
                    "رطوبة الغرفة اليدوية لازم 0..100");
        return norm(v);
    }
    private static Map<String, Object> humidityDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("فرق", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", humidityLabel(v));
            out.put("فرق", humidityDiff(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object manualRoomHumidityInput(ViewGroup parent,
                                                 Object... args) {
        String kind = "حقل_رطوبة_غرفة_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseHumidity(rest[1]) : null;
        LinearLayout box = card(parent, false, kind, "home", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c,
                value == null ? "" : text(value), "45",
                InputType.TYPE_CLASS_NUMBER
                        | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        LinearLayout content = content(m);
        content.addView(input, SahlUI.lp(content, 4));
        TextView status = label(c, "", 13f, SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        Runnable refresh = () -> {
            Map<String, Object> d = humidityDict(m.get("value"));
            status.setText(text(d.get("وصف"))
                    + " — وصف يدوي، مش قياس حساس");
        };
        m.put("__redraw", refresh);
        refresh.run();
        actionButton(content, "تأكيد الرطوبة", true, () -> {
            try {
                Object parsed = parseHumidity(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    refresh.run();
                    fire(m, humidityDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object humidityValue(Object view) {
        return humidityDict(handle(view, "حقل_رطوبة_غرفة_يدوي",
                "قيمة_رطوبة_غرفة").get("value"));
    }
    public static Object setHumidity(Object view, Object value) {
        Map<String, Object> m = handle(view,
                "حقل_رطوبة_غرفة_يدوي", "عين_رطوبة_غرفة");
        Object parsed = parseHumidity(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, humidityDict(parsed));
        }
        return humidityDict(parsed);
    }
    public static Object humidityLabelOf(Object view) {
        return humidityDict(handle(view, "حقل_رطوبة_غرفة_يدوي",
                "وصف_رطوبة_حقل").get("value")).get("وصف");
    }

    // ---------------- لوحات ----------------
    private interface BoardSummary {
        String summarize(List<Map<String, Object>> items);
    }
    private interface BoardLine {
        String line(Map<String, Object> item);
    }
    private interface BoardAction {
        void act(Map<String, Object> item);
    }
    private static Object board(ViewGroup parent, Object[] args,
                                String kind, String iconName,
                                String title, Validator validator,
                                BoardSummary summary, BoardLine line,
                                String actionLabel,
                                BoardAction action) {
        arity(args, 1, 2, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        if (rest.length == 0)
            throw new RuntimeException(kind + " محتاجة عناصر");
        List<Map<String, Object>> rows = validator.validate(rest[0]);
        LinearLayout box = card(parent, true, kind, iconName, title);
        Map<String, Object> m = state(box);
        m.put("value", rows);
        m.put("__cb", cb[0]);
        Runnable[] redrawRef = new Runnable[1];
        redrawRef[0] = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            List<Map<String, Object>> items = chartRows(m);
            infoLine(content, summary.summarize(items));
            for (Map<String, Object> item : items) {
                LinearLayout r = row(parent.getContext());
                TextView name = label(parent.getContext(),
                        text(item.get("اسم")), 14f, SahlUI.TEXT, true);
                r.addView(name, weight());
                TextView detail = label(parent.getContext(),
                        line.line(item), 12.5f, SahlUI.TEXT_DIM,
                        false);
                r.addView(detail);
                content.addView(r, SahlUI.lp(content, 3));
                if (action != null) {
                    TextView b = pill(parent.getContext(),
                            actionLabel + ": " + text(item.get("اسم")),
                            false);
                    b.setOnClickListener(v -> {
                        action.act(item);
                        m.put("value",
                                validator.validate(chartRows(m)));
                        redrawRef[0].run();
                        fire(m, copyMaps(chartRows(m)));
                    });
                    LinearLayout br = row(parent.getContext());
                    br.addView(b, weight());
                    content.addView(br, SahlUI.lp(content, 3));
                }
            }
        };
        m.put("__redraw", redrawRef[0]);
        redrawRef[0].run();
        return box;
    }
    private static Object boardValue(Object view, String kind,
                                     String name) {
        return copyMaps(chartRows(handle(view, kind, name)));
    }
    private static Map<String, Object> boardItem(
            Map<String, Object> m, Object itemName, String label) {
        List<Map<String, Object>> items = chartRows(m);
        int i = indexOf(titlesOf(items), itemName, label);
        return items.get(i);
    }
    private static Object boardToggle(Object view, Object itemName,
                                      String kind, String name,
                                      Validator validator) {
        Map<String, Object> m = handle(view, kind, name);
        Map<String, Object> item = boardItem(m, itemName, name);
        item.put("تم", !truthy(item.get("تم")));
        m.put("value", validator.validate(chartRows(m)));
        redraw(m);
        fire(m, copyMaps(chartRows(m)));
        return copyMaps(chartRows(m));
    }

    public static Object acMaintenanceBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_صيانة_مكيفات_شهرية",
                "build", "صيانة مكيفات شهرية",
                SahlWaveAN::validateAc,
                items -> "متأخرة: " + text(acOverdueCount(items))
                        + " — الأقرب بعد "
                        + text(acNextDays(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تمت"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدّل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object acValue(Object view) {
        return boardValue(view, "لوحة_صيانة_مكيفات_شهرية",
                "قيمة_صيانة_مكيفات");
    }
    public static Object toggleAcDone(Object view, Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_صيانة_مكيفات_شهرية", "بدل_تم_صيانة_مكيفات",
                SahlWaveAN::validateAc);
    }
    public static Object acOverdueOf(Object view) {
        return acOverdueCount(chartRows(handle(view,
                "لوحة_صيانة_مكيفات_شهرية",
                "متأخرات_مكيفات_لوحة")));
    }

    public static Object travelBagBoard(ViewGroup parent,
                                        Object... args) {
        return board(parent, args, "لوحة_تجهيز_حقيبة_سفر",
                "send", "تجهيز حقيبة سفر",
                SahlWaveAN::validateTravel,
                items -> "الوزن: " + text(travelBagWeight(items))
                        + " كجم — جاهز "
                        + text(travelBagPercent(items)) + "%",
                item -> text(item.get("وزن")) + " كجم"
                        + (truthy(item.get("تم")) ? " — في الحقيبة"
                                : ""),
                "بدّل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object travelBagValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_حقيبة_سفر",
                "قيمة_حقيبة_سفر");
    }
    public static Object toggleTravelBagDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_تجهيز_حقيبة_سفر", "بدل_تم_حقيبة_سفر",
                SahlWaveAN::validateTravel);
    }
    public static Object travelBagWeightOf(Object view) {
        return travelBagWeight(chartRows(handle(view,
                "لوحة_تجهيز_حقيبة_سفر", "وزن_حقيبة_لوحة")));
    }

    public static Object fishTanksBoard(ViewGroup parent,
                                        Object... args) {
        return board(parent, args, "لوحة_متابعة_أحواض_سمك",
                "favorite", "متابعة أحواض سمك",
                SahlWaveAN::validateFish,
                items -> "تحتاج تغيير ماء: "
                        + text(fishTanksNeedingChange(items))
                        + " — مجموع "
                        + text(fishTotalLitres(items)) + " لتر",
                item -> text(item.get("لترات")) + " لتر — باقي "
                        + text(item.get("باقي_أيام")) + " يوم",
                "غيّر ماء",
                item -> item.put("مر_أيام", 0L));
    }
    public static Object fishValue(Object view) {
        return boardValue(view, "لوحة_متابعة_أحواض_سمك",
                "قيمة_أحواض_سمك");
    }
    public static Object changeTankWater(Object view,
                                         Object itemName) {
        String kind = "لوحة_متابعة_أحواض_سمك";
        Map<String, Object> m = handle(view, kind,
                "غير_ماء_حوض_سمك");
        boardItem(m, itemName, "غير_ماء_حوض_سمك")
                .put("مر_أيام", 0L);
        m.put("value", validateFish(chartRows(m)));
        redraw(m);
        fire(m, copyMaps(chartRows(m)));
        return copyMaps(chartRows(m));
    }
    public static Object fishNeedingOf(Object view) {
        return fishTanksNeedingChange(chartRows(handle(view,
                "لوحة_متابعة_أحواض_سمك",
                "أحواض_تحتاج_تغيير_لوحة")));
    }

    public static Object stretchingBoard(ViewGroup parent,
                                         Object... args) {
        return board(parent, args, "لوحة_تمارين_إطالة_يومية",
                "bolt", "تمارين إطالة يومية",
                SahlWaveAN::validateStretching,
                items -> "منجز: "
                        + text(stretchingMinutesDone(items))
                        + " دقيقة — "
                        + text(stretchingPercent(items)) + "%",
                item -> text(item.get("دقائق")) + " دقيقة"
                        + (truthy(item.get("تم")) ? " — تم" : ""),
                "بدّل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object stretchingValue(Object view) {
        return boardValue(view, "لوحة_تمارين_إطالة_يومية",
                "قيمة_تمارين_إطالة");
    }
    public static Object toggleStretchingDone(Object view,
                                              Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_تمارين_إطالة_يومية", "بدل_تم_إطالة",
                SahlWaveAN::validateStretching);
    }
    public static Object stretchingMinutesOf(Object view) {
        return stretchingMinutesDone(chartRows(handle(view,
                "لوحة_تمارين_إطالة_يومية", "دقائق_إطالة_لوحة")));
    }

    public static Object arabicGrammarBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_مراجعة_قواعد_عربية",
                "language", "مراجعة قواعد عربية",
                SahlWaveAN::validateGrammar,
                items -> "باقي: " + text(grammarRulesLeft(items))
                        + " قاعدة — متقن "
                        + text(grammarPercent(items)) + "%",
                item -> text(item.get("متقنة")) + "/"
                        + text(item.get("قواعد")),
                "زود متقنة",
                item -> item.put("متقنة", Math.min(
                        (int) num(item.get("قواعد")),
                        (int) num(item.get("متقنة")) + 1)));
    }
    public static Object grammarValue(Object view) {
        return boardValue(view, "لوحة_مراجعة_قواعد_عربية",
                "قيمة_قواعد_عربية");
    }
    public static Object addMasteredRules(Object view,
                                          Object itemName,
                                          Object... rest) {
        String kind = "لوحة_مراجعة_قواعد_عربية";
        Map<String, Object> m = handle(view, kind,
                "زود_قواعد_متقنة");
        Map<String, Object> item = boardItem(m, itemName,
                "زود_قواعد_متقنة");
        int amount = rest.length > 0 ? (int) num(rest[0]) : 1;
        if (amount <= 0)
            throw new RuntimeException(
                    "زود_قواعد_متقنة الكمية لازم موجبة");
        item.put("متقنة", Math.min((int) num(item.get("قواعد")),
                (int) num(item.get("متقنة")) + amount));
        m.put("value", validateGrammar(chartRows(m)));
        redraw(m);
        fire(m, copyMaps(chartRows(m)));
        return copyMaps(chartRows(m));
    }
    public static Object grammarLeftOf(Object view) {
        return grammarRulesLeft(chartRows(handle(view,
                "لوحة_مراجعة_قواعد_عربية", "باقي_قواعد_لوحة")));
    }

    public static Object kitchenDrawersBoard(ViewGroup parent,
                                             Object... args) {
        return board(parent, args, "لوحة_تنظيم_أدراج_مطبخ",
                "home", "تنظيم أدراج مطبخ",
                SahlWaveAN::validateKitchen,
                items -> "أماكن فاضية: "
                        + text(kitchenFreePlaces(items))
                        + " — امتلاء "
                        + text(kitchenOccupancy(items)) + "%",
                item -> text(item.get("أدوات")) + "/"
                        + text(item.get("سعة")),
                "ضيف أداة",
                item -> item.put("أدوات", Math.min(
                        (int) num(item.get("سعة")),
                        (int) num(item.get("أدوات")) + 1)));
    }
    public static Object kitchenValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_أدراج_مطبخ",
                "قيمة_أدراج_مطبخ");
    }
    public static Object addToolToDrawer(Object view,
                                         Object itemName,
                                         Object... rest) {
        String kind = "لوحة_تنظيم_أدراج_مطبخ";
        Map<String, Object> m = handle(view, kind, "ضيف_أداة_درج");
        Map<String, Object> item = boardItem(m, itemName,
                "ضيف_أداة_درج");
        int amount = rest.length > 0 ? (int) num(rest[0]) : 1;
        if (amount <= 0)
            throw new RuntimeException(
                    "ضيف_أداة_درج الكمية لازم موجبة");
        item.put("أدوات", Math.min((int) num(item.get("سعة")),
                (int) num(item.get("أدوات")) + amount));
        m.put("value", validateKitchen(chartRows(m)));
        redraw(m);
        fire(m, copyMaps(chartRows(m)));
        return copyMaps(chartRows(m));
    }
    public static Object kitchenFreeOf(Object view) {
        return kitchenFreePlaces(chartRows(handle(view,
                "لوحة_تنظيم_أدراج_مطبخ", "أماكن_أدراج_لوحة")));
    }

    public static Object monthlyReadingBoard(ViewGroup parent,
                                             Object... args) {
        return board(parent, args, "لوحة_تحدي_قراءة_شهري",
                "star", "تحدي قراءة شهري",
                SahlWaveAN::validateMonthly,
                items -> "مجموع الصفحات: "
                        + text(monthlyPagesTotal(items))
                        + " — أيام الهدف: "
                        + text(monthlyGoalDays(items)),
                item -> text(item.get("صفحات")) + "/"
                        + text(item.get("هدف")) + " صفحة",
                "زود 5 صفحات",
                item -> item.put("صفحات", Math.min(2000,
                        (int) num(item.get("صفحات")) + 5)));
    }
    public static Object monthlyReadingValue(Object view) {
        return boardValue(view, "لوحة_تحدي_قراءة_شهري",
                "قيمة_تحدي_قراءة");
    }
    public static Object updateDayPages(Object view, Object itemName,
                                        Object pages) {
        String kind = "لوحة_تحدي_قراءة_شهري";
        Map<String, Object> m = handle(view, kind,
                "حدث_صفحات_يوم");
        int value = (int) num(pages);
        if (value < 0 || value > 2000)
            throw new RuntimeException(
                    "صفحات اليوم لازم 0..2000");
        boardItem(m, itemName, "حدث_صفحات_يوم")
                .put("صفحات", (long) value);
        m.put("value", validateMonthly(chartRows(m)));
        redraw(m);
        fire(m, copyMaps(chartRows(m)));
        return copyMaps(chartRows(m));
    }
    public static Object monthlyPagesOf(Object view) {
        return monthlyPagesTotal(chartRows(handle(view,
                "لوحة_تحدي_قراءة_شهري", "مجموع_صفحات_لوحة")));
    }

    // ---------------- بطاقات ----------------
    private interface CardValue {
        Map<String, Object> value(Map<String, Object> state);
    }
    private interface CardLines {
        String[] lines(Map<String, Object> state,
                       Map<String, Object> value);
    }
    private interface CardAction {
        Object act(Map<String, Object> state);
    }
    private static void validateCard(String kind,
                                     Map<String, Object> s) {
        switch (kind) {
            case "بطاقة_حجز_قاعة_دراسة":
                if (num(s.get("مقاعد")) <= 0)
                    throw new RuntimeException(
                            "مقاعد قاعة الدراسة لازم موجبة");
                if (num(s.get("محجوز")) < 0
                        || num(s.get("محجوز")) > num(s.get("مقاعد")))
                    throw new RuntimeException(
                            "محجوز قاعة الدراسة لازم بين صفر والمقاعد");
                if (num(s.get("سعر_مقعد")) < 0)
                    throw new RuntimeException(
                            "سعر المقعد ماينفعش سالباً");
                break;
            case "بطاقة_اشتراك_مكتبة_عامة":
                if (num(s.get("زيارات")) <= 0)
                    throw new RuntimeException(
                            "زيارات المكتبة لازم موجبة");
                if (num(s.get("مستخدم")) < 0
                        || num(s.get("مستخدم"))
                                > num(s.get("زيارات")))
                    throw new RuntimeException(
                            "زيارات المكتبة المستخدمة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر الاشتراك ماينفعش سالباً");
                break;
            case "بطاقة_موعد_طبيب_عيون":
                if (num(s.get("دقائق")) < 5
                        || num(s.get("دقائق")) > 240)
                    throw new RuntimeException(
                            "مدة موعد العيون لازم 5..240 دقيقة");
                if (num(s.get("سعر")) < 0
                        || num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(s.get("سعر")))
                    throw new RuntimeException(
                            "عربون العيون لازم بين صفر والسعر");
                break;
            case "بطاقة_تذكرة_مسرح_زجاجية":
                if (num(s.get("كبار")) < 0
                        || num(s.get("أطفال")) < 0
                        || num(s.get("كبار"))
                                + num(s.get("أطفال")) <= 0)
                    throw new RuntimeException(
                            "تذاكر المسرح لازم زائر واحد على الأقل");
                if (num(s.get("سعر_كبير")) < 0
                        || num(s.get("سعر_طفل")) < 0)
                    throw new RuntimeException(
                            "أسعار تذاكر المسرح ماينفعش سالبة");
                break;
            case "بطاقة_حجز_ملعب_كرة_قدم":
                if (num(s.get("ساعات")) <= 0
                        || num(s.get("ساعات")) > 12)
                    throw new RuntimeException(
                            "ساعات ملعب الكرة لازم أكبر من صفر ولحد 12");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("لاعبون")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة الملعب واللاعبون لازم موجبين");
                break;
            case "بطاقة_اشتراك_نادي_قراءة":
                if (num(s.get("لقاءات")) <= 0)
                    throw new RuntimeException(
                            "لقاءات نادي القراءة لازم موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("لقاءات")))
                    throw new RuntimeException(
                            "لقاءات نادي القراءة المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر نادي القراءة ماينفعش سالباً");
                break;
            case "بطاقة_جولة_أثرية_زجاجية":
                if (num(s.get("أفراد")) < 1
                        || num(s.get("أفراد")) > 200)
                    throw new RuntimeException(
                            "أفراد الجولة الأثرية لازم 1..200");
                if (num(s.get("سعر_فرد")) < 0
                        || num(s.get("ساعات")) <= 0)
                    throw new RuntimeException(
                            "سعر فرد الجولة وساعاتها لازم موجبين");
                break;
            default:
                break;
        }
    }
    private static Object card(ViewGroup parent, Object[] args,
                               String kind, String iconName,
                               String[] fields, Object[] defaults,
                               CardValue valueFn, CardLines linesFn,
                               double progressFractionKey,
                               String progressKey,
                               String actionLabel,
                               CardAction action, boolean fireBool) {
        arity(args, 1, fields.length + 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        if (rest.length == 0)
            throw new RuntimeException(kind + " محتاجة عنواناً");
        String title = text(rest[0]);
        List<Object> tail = new ArrayList<>(
                Arrays.asList(rest).subList(1, rest.length));
        String image = "";
        if (tail.size() > fields.length
                && tail.get(tail.size() - 1) instanceof String)
            image = text(tail.remove(tail.size() - 1));
        Map<String, Object> state = new LinkedHashMap<>();
        state.put("عنوان", title);
        state.put("صورة", image);
        for (int i = 0; i < fields.length; i++)
            state.put(fields[i], i < tail.size()
                    ? tail.get(i) : defaults[i]);
        validateCard(kind, state);
        LinearLayout box = card(parent, true, kind, iconName, title);
        Map<String, Object> m = state(box);
        m.put("state", state);
        m.put("__cb", cb[0]);
        Runnable[] redrawRef = new Runnable[1];
        redrawRef[0] = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            String img = text(state.get("صورة"));
            if (!img.isEmpty()) assetImage(content, img);
            Map<String, Object> value = valueFn.value(state);
            for (String line : linesFn.lines(state, value))
                infoLine(content, line);
            if (progressKey != null && value.get(progressKey) != null)
                progress(content,
                        num(value.get(progressKey)) / 100.0,
                        PALETTE[0]);
            actionButton(content, actionLabel, true, () -> {
                Object result = action.act(state);
                redrawRef[0].run();
                fire(m, fireBool ? result : valueFn.value(state));
            });
        };
        m.put("__redraw", redrawRef[0]);
        redrawRef[0].run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> cardState(
            Map<String, Object> m) {
        return (Map<String, Object>) m.get("state");
    }
    private static Object cardAct(Object view, String kind,
                                  String name, CardValue valueFn,
                                  CardAction action,
                                  boolean fireBool) {
        Map<String, Object> m = handle(view, kind, name);
        Object result = action.act(cardState(m));
        redraw(m);
        Object fired = fireBool ? result
                : valueFn.value(cardState(m));
        fire(m, fired);
        return fired;
    }
    private static CardAction toggleField(String field) {
        return state -> {
            boolean next = !truthy(state.get(field));
            state.put(field, next);
            return next;
        };
    }
    private static CardAction incrementField(String field,
                                             String capField) {
        return state -> {
            long next = Math.min((int) num(state.get(capField)),
                    (int) num(state.get(field)) + 1);
            state.put(field, next);
            return next;
        };
    }

    private static Map<String, Object> studyValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مقاعد", (long) (int) num(s.get("مقاعد")));
        out.put("محجوز", (long) (int) num(s.get("محجوز")));
        out.put("باقي", studySeatsLeft(s.get("مقاعد"),
                s.get("محجوز")));
        out.put("إيراد", studyRevenue(s.get("محجوز"),
                s.get("سعر_مقعد")));
        out.put("امتلاء", studyOccupancy(s.get("محجوز"),
                s.get("مقاعد")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object studyRoomCard(ViewGroup parent,
                                       Object... args) {
        return card(parent, args, "بطاقة_حجز_قاعة_دراسة",
                "edit",
                new String[]{"مقاعد", "محجوز", "سعر_مقعد", "مؤكد"},
                new Object[]{40L, 0L, 0L, false},
                SahlWaveAN::studyValueOf,
                (s, v) -> new String[]{
                    "محجوز " + text(v.get("محجوز")) + " من "
                            + text(v.get("مقاعد")) + " — باقي "
                            + text(v.get("باقي")) + " مقعد",
                    "الإيراد " + text(v.get("إيراد"))
                            + " ج.م — الامتلاء "
                            + text(v.get("امتلاء")) + "%",
                    truthy(v.get("مؤكد")) ? "الحجز مؤكد"
                            : "الحجز لسه مش مؤكد"},
                0, "امتلاء", "بدّل تأكيد القاعة",
                toggleField("مؤكد"), true);
    }
    public static Object studyValue(Object view) {
        return studyValueOf(cardState(handle(view,
                "بطاقة_حجز_قاعة_دراسة", "قيمة_قاعة_دراسة")));
    }
    public static Object toggleStudyConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_قاعة_دراسة",
                "بدل_تأكيد_قاعة_دراسة", SahlWaveAN::studyValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object studySeatsOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_قاعة_دراسة", "مقاعد_دراسة_بطاقة"));
        return studySeatsLeft(s.get("مقاعد"), s.get("محجوز"));
    }

    private static Map<String, Object> publicLibraryValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("زيارات", (long) (int) num(s.get("زيارات")));
        out.put("مستخدم", (long) (int) num(s.get("مستخدم")));
        out.put("باقية", publicLibraryVisitsLeft(s.get("زيارات"),
                s.get("مستخدم")));
        out.put("سعر_زيارة", publicLibraryVisitPrice(s.get("سعر"),
                s.get("زيارات")));
        out.put("امتلاء", percent(num(s.get("مستخدم")),
                num(s.get("زيارات"))));
        return out;
    }
    public static Object publicLibraryCard(ViewGroup parent,
                                           Object... args) {
        return card(parent, args, "بطاقة_اشتراك_مكتبة_عامة",
                "apps",
                new String[]{"زيارات", "مستخدم", "سعر"},
                new Object[]{12L, 0L, 0L},
                SahlWaveAN::publicLibraryValueOf,
                (s, v) -> new String[]{
                    "استخدمت " + text(v.get("مستخدم")) + " من "
                            + text(v.get("زيارات")) + " زيارة",
                    "باقي " + text(v.get("باقية"))
                            + " زيارة — سعر الزيارة "
                            + text(v.get("سعر_زيارة")) + " ج.م"},
                0, "امتلاء", "سجل زيارة مكتبة",
                incrementField("مستخدم", "زيارات"), false);
    }
    public static Object publicLibraryValue(Object view) {
        Map<String, Object> out = publicLibraryValueOf(
                cardState(handle(view, "بطاقة_اشتراك_مكتبة_عامة",
                        "قيمة_مكتبة_عامة")));
        out.remove("امتلاء");
        return out;
    }
    public static Object recordLibraryVisit(Object view) {
        Object fired = cardAct(view, "بطاقة_اشتراك_مكتبة_عامة",
                "سجل_زيارة_مكتبة_عامة",
                SahlWaveAN::publicLibraryValueOf,
                incrementField("مستخدم", "زيارات"), false);
        if (fired instanceof Map)
            ((Map<?, ?>) fired).remove("امتلاء");
        return fired;
    }
    public static Object libraryLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_اشتراك_مكتبة_عامة",
                "باقي_زيارات_مكتبة_عامة"));
        return publicLibraryVisitsLeft(s.get("زيارات"),
                s.get("مستخدم"));
    }

    private static Map<String, Object> eyeValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("خدمة", text(s.get("خدمة")));
        out.put("سعر", norm(num(s.get("سعر"))));
        out.put("دقائق", (long) (int) num(s.get("دقائق")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", eyeBalance(s.get("سعر"), s.get("عربون")));
        out.put("نسبة_عربون", eyeDepositPercent(s.get("عربون"),
                s.get("سعر")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object eyeDoctorCard(ViewGroup parent,
                                       Object... args) {
        return card(parent, args, "بطاقة_موعد_طبيب_عيون",
                "favorite",
                new String[]{"خدمة", "سعر", "دقائق", "عربون",
                        "مؤكد"},
                new Object[]{"كشف نظر", 0L, 30L, 0L, false},
                SahlWaveAN::eyeValueOf,
                (s, v) -> new String[]{
                    text(v.get("خدمة")) + " — "
                            + text(v.get("دقائق")) + " دقيقة",
                    "السعر " + text(v.get("سعر")) + " ج.م — باقي "
                            + text(v.get("باقي")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "الموعد مؤكد"
                            : "الموعد لسه مش مؤكد"},
                0, "نسبة_عربون", "بدّل تأكيد الموعد",
                toggleField("مؤكد"), true);
    }
    public static Object eyeValue(Object view) {
        return eyeValueOf(cardState(handle(view,
                "بطاقة_موعد_طبيب_عيون", "قيمة_موعد_عيون")));
    }
    public static Object toggleEyeConfirm(Object view) {
        return cardAct(view, "بطاقة_موعد_طبيب_عيون",
                "بدل_تأكيد_عيون", SahlWaveAN::eyeValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object eyeBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_موعد_طبيب_عيون", "باقي_عيون_بطاقة"));
        return eyeBalance(s.get("سعر"), s.get("عربون"));
    }

    private static Map<String, Object> theatreValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("كبار", (long) (int) num(s.get("كبار")));
        out.put("أطفال", (long) (int) num(s.get("أطفال")));
        out.put("زوار", theatreVisitorsCount(s.get("كبار"),
                s.get("أطفال")));
        out.put("إجمالي", theatreTicketsTotal(s.get("كبار"),
                s.get("أطفال"), s.get("سعر_كبير"),
                s.get("سعر_طفل")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object theatreTicketCard(ViewGroup parent,
                                           Object... args) {
        return card(parent, args, "بطاقة_تذكرة_مسرح_زجاجية",
                "star",
                new String[]{"كبار", "أطفال", "سعر_كبير",
                        "سعر_طفل", "جاهز"},
                new Object[]{1L, 0L, 0L, 0L, false},
                SahlWaveAN::theatreValueOf,
                (s, v) -> new String[]{
                    text(v.get("كبار")) + " كبار و"
                            + text(v.get("أطفال")) + " أطفال",
                    "الإجمالي " + text(v.get("إجمالي")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز للعرض"
                            : "لسه مش جاهز"},
                0, null, "بدّل جاهزية المسرح",
                toggleField("جاهز"), true);
    }
    public static Object theatreValue(Object view) {
        return theatreValueOf(cardState(handle(view,
                "بطاقة_تذكرة_مسرح_زجاجية", "قيمة_تذكرة_مسرح")));
    }
    public static Object toggleTheatreReady(Object view) {
        return cardAct(view, "بطاقة_تذكرة_مسرح_زجاجية",
                "بدل_جاهزية_مسرح", SahlWaveAN::theatreValueOf,
                toggleField("جاهز"), true);
    }
    public static Object theatreTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_تذكرة_مسرح_زجاجية", "إجمالي_مسرح_بطاقة"));
        return theatreTicketsTotal(s.get("كبار"), s.get("أطفال"),
                s.get("سعر_كبير"), s.get("سعر_طفل"));
    }

    private static Map<String, Object> footballValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", norm(num(s.get("ساعات"))));
        out.put("إجمالي", footballPitchTotal(s.get("ساعات"),
                s.get("سعر_ساعة")));
        out.put("نصيب_لاعب", footballPlayerShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("لاعبون")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object footballPitchCard(ViewGroup parent,
                                           Object... args) {
        return card(parent, args, "بطاقة_حجز_ملعب_كرة_قدم",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "لاعبون",
                        "مؤكد"},
                new Object[]{1L, 0L, 10L, false},
                SahlWaveAN::footballValueOf,
                (s, v) -> new String[]{
                    text(v.get("ساعات")) + " ساعة — الإجمالي "
                            + text(v.get("إجمالي")) + " ج.م",
                    "نصيب اللاعب " + text(v.get("نصيب_لاعب"))
                            + " ج.م",
                    truthy(v.get("مؤكد")) ? "الحجز مؤكد"
                            : "الحجز لسه مش مؤكد"},
                0, null, "بدّل تأكيد الملعب",
                toggleField("مؤكد"), true);
    }
    public static Object footballValue(Object view) {
        return footballValueOf(cardState(handle(view,
                "بطاقة_حجز_ملعب_كرة_قدم", "قيمة_ملعب_كرة")));
    }
    public static Object toggleFootballConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_ملعب_كرة_قدم",
                "بدل_تأكيد_كرة", SahlWaveAN::footballValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object footballTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_ملعب_كرة_قدم", "إجمالي_كرة_بطاقة"));
        return footballPitchTotal(s.get("ساعات"),
                s.get("سعر_ساعة"));
    }

    private static Map<String, Object> readingClubValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("لقاءات", (long) (int) num(s.get("لقاءات")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", readingMeetingsLeft(s.get("لقاءات"),
                s.get("حضر")));
        out.put("سعر_لقاء", readingMeetingPrice(s.get("سعر"),
                s.get("لقاءات")));
        out.put("امتلاء", percent(num(s.get("حضر")),
                num(s.get("لقاءات"))));
        return out;
    }
    public static Object readingClubCard(ViewGroup parent,
                                         Object... args) {
        return card(parent, args, "بطاقة_اشتراك_نادي_قراءة",
                "apps",
                new String[]{"لقاءات", "حضر", "سعر"},
                new Object[]{12L, 0L, 0L},
                SahlWaveAN::readingClubValueOf,
                (s, v) -> new String[]{
                    "حضرت " + text(v.get("حضر")) + " من "
                            + text(v.get("لقاءات")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " لقاء — سعر اللقاء "
                            + text(v.get("سعر_لقاء")) + " ج.م"},
                0, "امتلاء", "سجل حضور لقاء",
                incrementField("حضر", "لقاءات"), false);
    }
    public static Object readingClubValue(Object view) {
        Map<String, Object> out = readingClubValueOf(
                cardState(handle(view, "بطاقة_اشتراك_نادي_قراءة",
                        "قيمة_نادي_قراءة")));
        out.remove("امتلاء");
        return out;
    }
    public static Object attendReadingMeeting(Object view) {
        Object fired = cardAct(view, "بطاقة_اشتراك_نادي_قراءة",
                "احضر_لقاء_نادي_قراءة",
                SahlWaveAN::readingClubValueOf,
                incrementField("حضر", "لقاءات"), false);
        if (fired instanceof Map)
            ((Map<?, ?>) fired).remove("امتلاء");
        return fired;
    }
    public static Object readingLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_اشتراك_نادي_قراءة", "لقاءات_قراءة_بطاقة"));
        return readingMeetingsLeft(s.get("لقاءات"), s.get("حضر"));
    }

    private static Map<String, Object> archaeologyValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("أفراد", (long) (int) num(s.get("أفراد")));
        out.put("ساعات", norm(num(s.get("ساعات"))));
        out.put("إجمالي", archaeologyTotal(s.get("أفراد"),
                s.get("سعر_فرد")));
        out.put("سعر_ساعة", archaeologyHourPrice(s.get("أفراد"),
                s.get("سعر_فرد"), s.get("ساعات")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object archaeologyTourCard(ViewGroup parent,
                                             Object... args) {
        return card(parent, args, "بطاقة_جولة_أثرية_زجاجية",
                "location_on",
                new String[]{"أفراد", "سعر_فرد", "ساعات",
                        "جاهز"},
                new Object[]{2L, 0L, 3L, false},
                SahlWaveAN::archaeologyValueOf,
                (s, v) -> new String[]{
                    text(v.get("أفراد")) + " أفراد — "
                            + text(v.get("ساعات")) + " ساعات",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — سعر الساعة "
                            + text(v.get("سعر_ساعة")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز للجولة"
                            : "لسه مش جاهز"},
                0, null, "بدّل جاهزية الجولة",
                toggleField("جاهز"), true);
    }
    public static Object archaeologyValue(Object view) {
        return archaeologyValueOf(cardState(handle(view,
                "بطاقة_جولة_أثرية_زجاجية", "قيمة_جولة_أثرية")));
    }
    public static Object toggleArchaeologyReady(Object view) {
        return cardAct(view, "بطاقة_جولة_أثرية_زجاجية",
                "بدل_جاهزية_جولة_أثرية",
                SahlWaveAN::archaeologyValueOf,
                toggleField("جاهز"), true);
    }
    public static Object archaeologyTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_جولة_أثرية_زجاجية", "إجمالي_أثرية_بطاقة"));
        return archaeologyTotal(s.get("أفراد"), s.get("سعر_فرد"));
    }
}
