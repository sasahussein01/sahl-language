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
 * موجة AK — أندرويد وتصميم: أعمدة مصفوفة نقاط ومنحنى تراكمي
 * مظلل وأشرطة تقدم متوازية ودوائر هدف متدرجة (Canvas)،
 * منتقيات ظل بطاقة وتباعد أقسام وحجم عنوان قسم ولون شارة
 * حالة، حقلا رقم حجز فندق وحرارة جسم يدوي، وبطاقات ولوحات
 * زجاجية (قاعة مؤتمرات/صيانة أسانسير/حمام سباحة/شنطة
 * مدرسة/طبيب أسنان/نباتات شرفة/حديقة حيوان/تمارين تنفس/
 * ملعب تنس/كلمات إنجليزية/مجلة شهرية/مكتبة بيت/رحلة
 * نيلية/تحدي خطوات). نفس دلالات wave_ak_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حجز قاعة ولا شركة
 * صيانة ولا حمام سباحة ولا مدرسة ولا طبيب ولا حديقة ولا
 * ملعب ولا مجلة ولا رحلة حقيقية؛ الظل والتباعد وحجم
 * العنوان ولون الشارة قيم معلنة، ورقم الحجز تنسيق شكلي
 * مش تحقق من فندق، ووصف الحرارة يدوي مش قياس طبي؛ الزجاج
 * تدرج شفاف بلمعة وحدود، والضبابية الحقيقية في زجاج_سائل
 * على API 31+.
 */
public final class SahlWaveAK {
    private SahlWaveAK() {}

    private static final int[] PALETTE = {
        0xFF2C6E7F, 0xFF256B57, 0xFF8A6D3B,
        0xFF4E8A74, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};
    private static final String[][] CARD_SHADOWS = {
        {"بدون", "0"}, {"خفيف", "2"}, {"متوازن", "4"},
        {"واضح", "8"}};
    private static final String[][] SECTION_SPACINGS = {
        {"مضغوط", "12"}, {"متوازن", "20"}, {"واسع", "28"},
        {"فسيح", "36"}};
    private static final String[][] SECTION_HEADINGS = {
        {"صغير", "16"}, {"متوسط", "19"}, {"كبير", "22"},
        {"ضخم", "26"}};
    private static final String[][] BADGE_TONES = {
        {"هادي", "#5B7A6F"}, {"نجاح", "#256B57"},
        {"تنبيه", "#8A6D3B"}, {"خطر", "#9C3B2E"}};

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
            if (kind.equals(m.get("__uiAK"))) return m;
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
                    new int[]{0xD9E6F0EE, 0xCCFFFFFF, 0xD9E6F0EE});
            g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
            g.setStroke(dp(c, 1), 0xAA2C6E7F);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__uiAK", kind);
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
    public static Object dotMatrixFilled(Object value, Object maximum) {
        if (num(maximum) <= 0) return 0L;
        double ratio = Math.max(0, Math.min(1,
                num(value) / num(maximum)));
        return (long) Math.floor(ratio * 10 + 0.5);
    }
    public static Object dotMatrixPercent(Object value, Object maximum) {
        return percent(num(value), num(maximum));
    }
    private static List<Double> numberList(Object values) {
        List<Double> out = new ArrayList<>();
        List<Object> raw = listOf(values);
        if (raw != null)
            for (Object v : raw) out.add(Math.max(0, num(v)));
        return out;
    }
    public static Object cumulativeValues(Object values) {
        List<Object> out = new ArrayList<>();
        double total = 0;
        for (double v : numberList(values)) {
            total += v;
            out.add(round2(total));
        }
        return out;
    }
    public static Object cumulativeTotal(Object values) {
        double total = 0;
        for (double v : numberList(values)) total += v;
        return round2(total);
    }
    public static Object parallelBarPercent(Object done, Object total) {
        return percent(num(done), num(total));
    }
    public static Object parallelBarRemaining(Object done, Object total) {
        return round2(Math.max(0, num(total) - num(done)));
    }
    public static Object goalRingPercent(Object value, Object target) {
        return percent(num(value), num(target));
    }
    public static Object goalRingsFilled(Object value, Object target) {
        if (num(target) <= 0) return 0L;
        double ratio = Math.max(0, Math.min(1,
                num(value) / num(target)));
        return (long) Math.floor(ratio * 5 + 0.5);
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object cardShadowDp(Object name) {
        return tableValue(CARD_SHADOWS, name);
    }
    public static Object sectionSpacingDp(Object name) {
        return tableValue(SECTION_SPACINGS, name);
    }
    public static Object sectionHeadingSp(Object name) {
        return tableValue(SECTION_HEADINGS, name);
    }
    public static Object badgeToneColor(Object name) {
        String wanted = text(name).trim();
        for (String[] row : BADGE_TONES)
            if (row[0].equals(wanted)) return row[1];
        return "";
    }
    public static Object normalizeHotelBooking(Object value) {
        String t = arabicDigits(text(value).trim())
                .toUpperCase(java.util.Locale.ROOT)
                .replaceAll("[\\s\\-_]+", "");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("HTL(\\d{6})").matcher(t);
        if (!m.matches()) return "";
        return "HTL-" + m.group(1);
    }
    public static Object isValidHotelBooking(Object value) {
        return !text(normalizeHotelBooking(value)).isEmpty();
    }
    public static Object bodyTempLabel(Object temp) {
        double v = num(temp);
        if (v < 34 || v > 43) return "غير محسوبة";
        if (v < 36) return "منخفضة";
        if (v < 37.5) return "طبيعية";
        if (v < 38.5) return "مرتفعة";
        return "عالية";
    }
    public static Object bodyTempDiff(Object temp) {
        return round1(num(temp) - 37);
    }
    public static Object conferenceSeatsLeft(Object seats,
                                             Object booked) {
        return (long) Math.max(0,
                (int) num(seats) - (int) num(booked));
    }
    public static Object conferenceRevenue(Object booked,
                                           Object pricePerSeat) {
        return round2(Math.max(0, (int) num(booked))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object conferenceOccupancy(Object booked,
                                             Object seats) {
        return percent(num(booked), num(seats));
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
    public static Object elevatorOverdueCount(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left"},
                               {"تم", "done"}})) {
            if (num(r.get("أيام_باقية")) < 0
                    && !Boolean.TRUE.equals(r.get("تم"))) count++;
        }
        return count;
    }
    public static Object elevatorNextDays(Object items) {
        Integer best = null;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left"},
                               {"تم", "done"}})) {
            if (!Boolean.TRUE.equals(r.get("تم"))) {
                int days = (int) num(r.get("أيام_باقية"));
                if (best == null || days < best) best = days;
            }
        }
        return best == null ? 0L : (long) best;
    }
    public static Object swimmingVisitsLeft(Object total, Object used) {
        return (long) Math.max(0,
                (int) num(total) - (int) num(used));
    }
    public static Object swimmingVisitPrice(Object totalPrice,
                                            Object totalVisits) {
        if ((int) num(totalVisits) <= 0) return 0L;
        return round2(Math.max(0, num(totalPrice))
                / (int) num(totalVisits));
    }
    public static Object schoolBagWeight(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"وزن", "weight"}}))
            total += Math.max(0, num(r.get("وزن")));
        return round2(total);
    }
    public static Object schoolBagPercent(Object items) {
        List<Map<String, Object>> rows = namedRows(items,
                new String[][]{{"تم", "done"}});
        if (rows.isEmpty()) return 0L;
        long done = 0;
        for (Map<String, Object> r : rows)
            if (Boolean.TRUE.equals(r.get("تم"))) done++;
        return percent(done, rows.size());
    }
    public static Object dentistBalance(Object price, Object deposit) {
        return round2(Math.max(0, num(price) - num(deposit)));
    }
    public static Object dentistDepositPercent(Object deposit,
                                               Object price) {
        return percent(num(deposit), num(price));
    }
    public static Object balconyThirstyCount(Object items) {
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
    public static Object balconySunHours(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كل_أيام", "every"},
                               {"مر_أيام", "passed"},
                               {"شمس_ساعات", "sun_hours"}}))
            total += Math.max(0, num(r.get("شمس_ساعات")));
        return round2(total);
    }
    public static Object zooTicketsTotal(Object adults, Object children,
                                         Object adultPrice,
                                         Object childPrice) {
        return round2(Math.max(0, (int) num(adults))
                * Math.max(0, num(adultPrice))
                + Math.max(0, (int) num(children))
                * Math.max(0, num(childPrice)));
    }
    public static Object zooVisitorsCount(Object adults,
                                          Object children) {
        return (long) (Math.max(0, (int) num(adults))
                + Math.max(0, (int) num(children)));
    }
    public static Object breathingMinutesDone(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"دقائق", "minutes"},
                               {"تم", "done"}})) {
            if (Boolean.TRUE.equals(r.get("تم")))
                total += Math.max(0, num(r.get("دقائق")));
        }
        return norm(total);
    }
    public static Object breathingPercent(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"دقائق", "minutes"}}))
            total += Math.max(0, num(r.get("دقائق")));
        return percent(num(breathingMinutesDone(items)), total);
    }
    public static Object tennisCourtTotal(Object hours,
                                          Object pricePerHour) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(pricePerHour)));
    }
    public static Object tennisPlayerShare(Object hours,
                                           Object pricePerHour,
                                           Object players) {
        if ((int) num(players) <= 0) return 0L;
        return round2(num(tennisCourtTotal(hours, pricePerHour))
                / (int) num(players));
    }
    public static Object englishWordsLeft(Object items) {
        long total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كلمات", "words"},
                               {"محفوظة", "learned"}}))
            total += Math.max(0, (int) num(r.get("كلمات"))
                    - (int) num(r.get("محفوظة")));
        return total;
    }
    public static Object englishWordsPercent(Object items) {
        long words = 0, learned = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كلمات", "words"},
                               {"محفوظة", "learned"}})) {
            words += Math.max(0, (int) num(r.get("كلمات")));
            learned += Math.max(0, (int) num(r.get("محفوظة")));
        }
        return percent(learned, words);
    }
    public static Object magazineIssuesLeft(Object total,
                                            Object received) {
        return (long) Math.max(0,
                (int) num(total) - (int) num(received));
    }
    public static Object magazineIssuePrice(Object totalPrice,
                                            Object totalIssues) {
        if ((int) num(totalIssues) <= 0) return 0L;
        return round2(Math.max(0, num(totalPrice))
                / (int) num(totalIssues));
    }
    public static Object libraryFreePlaces(Object items) {
        long total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كتب", "books"},
                               {"سعة", "capacity"}}))
            total += Math.max(0, (int) num(r.get("سعة"))
                    - (int) num(r.get("كتب")));
        return total;
    }
    public static Object libraryOccupancy(Object items) {
        long books = 0, capacity = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"كتب", "books"},
                               {"سعة", "capacity"}})) {
            books += Math.max(0, (int) num(r.get("كتب")));
            capacity += Math.max(0, (int) num(r.get("سعة")));
        }
        return percent(books, capacity);
    }
    public static Object nileCruiseTotal(Object people,
                                         Object pricePerPerson) {
        return round2(Math.max(0, (int) num(people))
                * Math.max(0, num(pricePerPerson)));
    }
    public static Object nileCruiseHourPrice(Object people,
                                             Object pricePerPerson,
                                             Object hours) {
        if (num(hours) <= 0) return 0L;
        return round2(num(nileCruiseTotal(people, pricePerPerson))
                / num(hours));
    }
    public static Object weeklyStepsTotal(Object items) {
        long total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"خطوات", "steps"}}))
            total += Math.max(0, (int) num(r.get("خطوات")));
        return total;
    }
    public static Object weeklyStepsGoalDays(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"خطوات", "steps"},
                               {"هدف", "goal"}})) {
            double goal = r.get("هدف") == null ? 10000
                    : num(r.get("هدف"));
            if (goal > 0 && num(r.get("خطوات")) >= goal) count++;
        }
        return count;
    }
    public static Object androidAkComponents() {
        return new ArrayList<>(Arrays.asList(
                "رسم_أعمدة_مصفوفة_نقاط", "رسم_منحنى_تراكمي_مظلل",
                "رسم_أشرطة_تقدم_متوازية", "رسم_دوائر_هدف_متدرجة",
                "منتقي_ظل_بطاقة_واجهة", "منتقي_تباعد_أقسام_صفحة",
                "منتقي_حجم_عنوان_قسم", "منتقي_لون_شارة_حالة",
                "حقل_رقم_حجز_فندق", "حقل_حرارة_جسم_يدوي",
                "بطاقة_حجز_قاعة_مؤتمرات",
                "لوحة_صيانة_أسانسير_شهرية",
                "بطاقة_اشتراك_حمام_سباحة",
                "لوحة_تجهيز_شنطة_مدرسة",
                "بطاقة_موعد_طبيب_أسنان",
                "لوحة_متابعة_نباتات_شرفة",
                "بطاقة_تذكرة_حديقة_حيوان",
                "لوحة_تمارين_تنفس_يومية",
                "بطاقة_حجز_ملعب_تنس",
                "لوحة_مراجعة_كلمات_إنجليزية",
                "بطاقة_اشتراك_مجلة_شهرية",
                "لوحة_تنظيم_مكتبة_بيت",
                "بطاقة_رحلة_نيلية_زجاجية",
                "لوحة_تحدي_خطوات_أسبوعي"));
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
    private static double fieldOr(Map<String, Object> r, String key,
                                  double fallback) {
        return r.get(key) == null ? fallback : num(r.get(key));
    }
    private static List<Map<String, Object>> validateDotMatrix(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 12, "رسم_أعمدة_مصفوفة_نقاط",
                new String[][]{{"قيمة", "value"},
                               {"أقصى", "maximum"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double value = num(r.get("قيمة"));
            double maximum = fieldOr(r, "أقصى", 100);
            if (maximum <= 0) throw new RuntimeException(
                    "أقصى مصفوفة النقاط لازم يكون موجباً");
            if (value < 0 || value > maximum)
                throw new RuntimeException(
                        "قيمة مصفوفة النقاط لازم بين صفر والأقصى");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("قيمة", norm(value));
            o.put("أقصى", norm(maximum));
            o.put("نقاط", dotMatrixFilled(value, maximum));
            o.put("نسبة", dotMatrixPercent(value, maximum));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateCumulative(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 6, "رسم_منحنى_تراكمي_مظلل",
                new String[][]{{"قيم", "values"}});
        int length = -1;
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            List<Object> raw = listOf(r.get("قيم"));
            if (raw == null || raw.size() < 3 || raw.size() > 24)
                throw new RuntimeException(
                        "كل منحنى تراكمي لازم 3..24 قيمة");
            if (length < 0) length = raw.size();
            else if (raw.size() != length)
                throw new RuntimeException(
                        "المنحنيات التراكمية لازم نفس عدد النقاط");
            List<Object> vals = new ArrayList<>();
            double total = 0, peak = 0;
            for (Object x : raw) {
                double n = num(x);
                if (n < 0) throw new RuntimeException(
                        "قيم المنحنى التراكمي ماينفعش تكون سالبة");
                vals.add(norm(n));
                total += n;
                peak = Math.max(peak, n);
            }
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("قيم", vals);
            o.put("تراكمي", cumulativeValues(vals));
            o.put("مجموع", cumulativeTotal(vals));
            o.put("أعلى_خطوة", round2(peak));
            o.put("متوسط", round2(total / vals.size()));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateParallel(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 12, "رسم_أشرطة_تقدم_متوازية",
                new String[][]{{"منجز", "done"},
                               {"كلي", "total"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double done = num(r.get("منجز"));
            double total = fieldOr(r, "كلي", 100);
            if (total <= 0) throw new RuntimeException(
                    "كلي الشريط المتوازي لازم يكون موجباً");
            if (done < 0 || done > total)
                throw new RuntimeException(
                        "منجز الشريط المتوازي لازم بين صفر والكلي");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("منجز", norm(done));
            o.put("كلي", norm(total));
            o.put("باقي", parallelBarRemaining(done, total));
            o.put("نسبة", parallelBarPercent(done, total));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateRings(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 8, "رسم_دوائر_هدف_متدرجة",
                new String[][]{{"قيمة", "value"},
                               {"هدف", "target"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double value = num(r.get("قيمة"));
            double target = fieldOr(r, "هدف", 100);
            if (target <= 0) throw new RuntimeException(
                    "هدف الدوائر لازم يكون موجباً");
            if (value < 0) throw new RuntimeException(
                    "قيمة دوائر الهدف ماينفعش تكون سالبة");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("قيمة", norm(value));
            o.put("هدف", norm(target));
            o.put("حلقات", goalRingsFilled(value, target));
            o.put("نسبة", goalRingPercent(value, target));
            o.put("باقي", round2(Math.max(0, target - value)));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateElevator(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 20, "لوحة_صيانة_أسانسير_شهرية",
                new String[][]{{"أيام_باقية", "days_left"},
                               {"تم", "done"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            int days = (int) fieldOr(r, "أيام_باقية", 30);
            if (days < -365 || days > 365)
                throw new RuntimeException(
                        "أيام صيانة الأسانسير لازم -365..365");
            boolean done = Boolean.TRUE.equals(r.get("تم"));
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("أيام_باقية", (long) days);
            o.put("تم", done);
            o.put("متأخر", days < 0 && !done);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateSchoolBag(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 30, "لوحة_تجهيز_شنطة_مدرسة",
                new String[][]{{"وزن", "weight"},
                               {"تم", "done"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double weight = fieldOr(r, "وزن", 0.5);
            if (weight <= 0 || weight > 20)
                throw new RuntimeException(
                        "وزن صنف الشنطة لازم أكبر من صفر ولحد 20 كيلو");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("وزن", norm(weight));
            o.put("تم", Boolean.TRUE.equals(r.get("تم")));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateBalcony(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 20, "لوحة_متابعة_نباتات_شرفة",
                new String[][]{{"كل_أيام", "every"},
                               {"مر_أيام", "passed"},
                               {"شمس_ساعات", "sun_hours"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            int every = (int) fieldOr(r, "كل_أيام", 3);
            int passed = (int) fieldOr(r, "مر_أيام", 0);
            double sun = fieldOr(r, "شمس_ساعات", 4);
            if (every <= 0 || passed < 0 || sun < 0 || sun > 16)
                throw new RuntimeException(
                        "نباتات الشرفة لازم كل_أيام موجب وشمس 0..16");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("كل_أيام", (long) every);
            o.put("مر_أيام", (long) passed);
            o.put("شمس_ساعات", norm(sun));
            o.put("عطشان", passed >= every);
            o.put("باقي_أيام", (long) Math.max(0, every - passed));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateBreathing(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 20, "لوحة_تمارين_تنفس_يومية",
                new String[][]{{"دقائق", "minutes"},
                               {"تم", "done"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double minutes = fieldOr(r, "دقائق", 5);
            if (minutes <= 0 || minutes > 120)
                throw new RuntimeException(
                        "دقائق تمرين التنفس لازم 1..120");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("دقائق", norm(minutes));
            o.put("تم", Boolean.TRUE.equals(r.get("تم")));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateEnglish(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 30, "لوحة_مراجعة_كلمات_إنجليزية",
                new String[][]{{"كلمات", "words"},
                               {"محفوظة", "learned"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            int words = (int) fieldOr(r, "كلمات", 20);
            int learned = (int) fieldOr(r, "محفوظة", 0);
            if (words <= 0 || learned < 0 || learned > words)
                throw new RuntimeException(
                        "كلمات المجموعة لازم موجبة والمحفوظة بين صفر وعددها");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("كلمات", (long) words);
            o.put("محفوظة", (long) learned);
            o.put("باقية", (long) (words - learned));
            o.put("نسبة", percent(learned, words));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateLibrary(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 20, "لوحة_تنظيم_مكتبة_بيت",
                new String[][]{{"كتب", "books"},
                               {"سعة", "capacity"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            int books = (int) fieldOr(r, "كتب", 0);
            int capacity = (int) fieldOr(r, "سعة", 30);
            if (capacity <= 0 || books < 0 || books > capacity)
                throw new RuntimeException(
                        "سعة الرف لازم موجبة والكتب بين صفر والسعة");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("كتب", (long) books);
            o.put("سعة", (long) capacity);
            o.put("فاضي", (long) (capacity - books));
            o.put("نسبة", percent(books, capacity));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateSteps(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 14, "لوحة_تحدي_خطوات_أسبوعي",
                new String[][]{{"خطوات", "steps"},
                               {"هدف", "goal"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            int steps = (int) fieldOr(r, "خطوات", 0);
            int goal = (int) fieldOr(r, "هدف", 10000);
            if (steps < 0 || steps > 100000 || goal <= 0)
                throw new RuntimeException(
                        "خطوات اليوم لازم 0..100000 والهدف موجب");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("خطوات", (long) steps);
            o.put("هدف", (long) goal);
            o.put("وصل", steps >= goal);
            o.put("نسبة", percent(steps, goal));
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
    private interface ChartDrawFactory {
        ChartDraw make(List<Map<String, Object>> rows);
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
            infoLine(content, summaryLabel + ": "
                    + text(best.get("اسم")) + " ("
                    + text(best.get(summaryKey)) + ")");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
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

    public static Object dotMatrixColumns(ViewGroup parent,
                                          Object... args) {
        return chart(parent, args, "رسم_أعمدة_مصفوفة_نقاط", "apps",
                "أعمدة مصفوفة نقاط", SahlWaveAK::validateDotMatrix,
                rows -> (canvas, w, h, c) -> {
                    float base = h - dp(c, 30), top = dp(c, 16);
                    float slot = (w - dp(c, 16)) / rows.size();
                    float step = (base - top) / 10;
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float cx = dp(c, 8) + i * slot + slot / 2;
                        int filled = (int) num(r.get("نقاط"));
                        for (int d = 0; d < 10; d++) {
                            float cy = base - step * (d + 0.5f);
                            int color = d < filled
                                    ? PALETTE[i % PALETTE.length]
                                    : SahlUI.SURFACE_HIGH;
                            canvas.drawCircle(cx, cy,
                                    Math.min(dp(c, 7), slot * 0.32f),
                                    paint(color, 1));
                        }
                        drawText(canvas, c, text(r.get("اسم")), cx,
                                h - dp(c, 8), SahlUI.TEXT_DIM, true);
                        drawText(canvas, c,
                                text(r.get("نسبة")) + "%", cx,
                                top - dp(c, 2), SahlUI.TEXT, true);
                    }
                }, "نسبة", "الأعلى");
    }
    public static Object dotMatrixValue(Object view) {
        return chartValue(view, "رسم_أعمدة_مصفوفة_نقاط",
                "قيمة_مصفوفة_نقاط");
    }
    public static Object updateDotMatrix(Object view, Object data) {
        return chartUpdate(view, data, "رسم_أعمدة_مصفوفة_نقاط",
                "حدث_مصفوفة_نقاط", SahlWaveAK::validateDotMatrix);
    }
    public static Object dotMatrixTop(Object view) {
        return chartMetric(view, "رسم_أعمدة_مصفوفة_نقاط",
                "أعلى_مصفوفة_نقاط", "نسبة");
    }

    public static Object cumulativeShadedCurve(ViewGroup parent,
                                               Object... args) {
        return chart(parent, args, "رسم_منحنى_تراكمي_مظلل",
                "bolt",
                "منحنى تراكمي مظلل", SahlWaveAK::validateCumulative,
                rows -> (canvas, w, h, c) -> {
                    float base = h - dp(c, 30), top = dp(c, 18);
                    float left = dp(c, 14), right = w - dp(c, 14);
                    double max = 0;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max, num(r.get("مجموع")));
                    canvas.drawLine(left, base, right, base,
                            paint(SahlUI.OUTLINE, dp(c, 1)));
                    for (int s = 0; s < rows.size(); s++) {
                        Map<String, Object> r = rows.get(s);
                        List<Object> cumulative =
                                listOf(r.get("تراكمي"));
                        int n = cumulative.size();
                        Path area = new Path();
                        Path line = new Path();
                        for (int i = 0; i < n; i++) {
                            float x = left + (right - left)
                                    * i / (n - 1);
                            float y = max <= 0 ? base : base
                                    - (float) (num(cumulative.get(i))
                                            / max * (base - top));
                            if (i == 0) {
                                area.moveTo(x, base);
                                area.lineTo(x, y);
                                line.moveTo(x, y);
                            } else {
                                area.lineTo(x, y);
                                line.lineTo(x, y);
                            }
                            if (i == n - 1) {
                                area.lineTo(x, base);
                                area.close();
                            }
                        }
                        Paint fill = paint(
                                PALETTE[s % PALETTE.length], 1);
                        fill.setAlpha(70);
                        fill.setStyle(Paint.Style.FILL);
                        canvas.drawPath(area, fill);
                        Paint stroke = paint(
                                PALETTE[s % PALETTE.length],
                                dp(c, 2.5f));
                        stroke.setStyle(Paint.Style.STROKE);
                        stroke.setStrokeJoin(Paint.Join.ROUND);
                        stroke.setStrokeCap(Paint.Cap.ROUND);
                        canvas.drawPath(line, stroke);
                        drawText(canvas, c,
                                text(r.get("اسم")) + " "
                                        + text(r.get("مجموع")),
                                left + dp(c, 4)
                                        + s * dp(c, 84),
                                h - dp(c, 8),
                                PALETTE[s % PALETTE.length], false);
                    }
                }, "مجموع", "الأعلى تراكمياً");
    }
    public static Object cumulativeValue(Object view) {
        return chartValue(view, "رسم_منحنى_تراكمي_مظلل",
                "قيمة_منحنى_تراكمي");
    }
    public static Object updateCumulative(Object view, Object data) {
        return chartUpdate(view, data, "رسم_منحنى_تراكمي_مظلل",
                "حدث_منحنى_تراكمي", SahlWaveAK::validateCumulative);
    }
    public static Object cumulativeTop(Object view) {
        return chartMetric(view, "رسم_منحنى_تراكمي_مظلل",
                "أعلى_منحنى_تراكمي", "مجموع");
    }

    public static Object parallelProgressBars(ViewGroup parent,
                                              Object... args) {
        return chart(parent, args, "رسم_أشرطة_تقدم_متوازية",
                "tune", "أشرطة تقدم متوازية",
                SahlWaveAK::validateParallel,
                rows -> (canvas, w, h, c) -> {
                    float left = dp(c, 76), right = w - dp(c, 44);
                    float slot = (h - dp(c, 16)) / rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float cy = dp(c, 8) + i * slot + slot / 2;
                        float barH = Math.min(dp(c, 16), slot * 0.55f);
                        drawText(canvas, c, text(r.get("اسم")),
                                dp(c, 6), cy + dp(c, 4),
                                SahlUI.TEXT, false);
                        canvas.drawRoundRect(new RectF(left,
                                cy - barH / 2, right, cy + barH / 2),
                                barH / 2, barH / 2,
                                paint(SahlUI.SURFACE_HIGH, 1));
                        float fillRight = left + (right - left)
                                * (float) (num(r.get("نسبة")) / 100);
                        if (fillRight > left)
                            canvas.drawRoundRect(new RectF(left,
                                    cy - barH / 2, fillRight,
                                    cy + barH / 2), barH / 2,
                                    barH / 2, paint(
                                            PALETTE[i
                                                    % PALETTE.length],
                                            1));
                        drawText(canvas, c,
                                text(r.get("نسبة")) + "%",
                                right + dp(c, 6), cy + dp(c, 4),
                                SahlUI.TEXT_DIM, false);
                    }
                }, "نسبة", "الأكمل");
    }
    public static Object parallelBarsValue(Object view) {
        return chartValue(view, "رسم_أشرطة_تقدم_متوازية",
                "قيمة_أشرطة_متوازية");
    }
    public static Object updateParallelBars(Object view, Object data) {
        return chartUpdate(view, data, "رسم_أشرطة_تقدم_متوازية",
                "حدث_أشرطة_متوازية", SahlWaveAK::validateParallel);
    }
    public static Object parallelBarsBest(Object view) {
        return chartMetric(view, "رسم_أشرطة_تقدم_متوازية",
                "أكمل_شريط_متوازي", "نسبة");
    }

    public static Object concentricGoalRings(ViewGroup parent,
                                             Object... args) {
        return chart(parent, args, "رسم_دوائر_هدف_متدرجة",
                "check_circle", "دوائر هدف متدرجة",
                SahlWaveAK::validateRings,
                rows -> (canvas, w, h, c) -> {
                    float slot = (w - dp(c, 16)) / rows.size();
                    float cy = (h - dp(c, 34)) / 2 + dp(c, 6);
                    float maxR = Math.min(slot * 0.42f,
                            (h - dp(c, 44)) / 2);
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float cx = dp(c, 8) + i * slot + slot / 2;
                        int filled = (int) num(r.get("حلقات"));
                        for (int ring = 0; ring < 5; ring++) {
                            float radius = maxR
                                    * (1 - ring * 0.16f);
                            Paint p = paint(ring < filled
                                    ? PALETTE[i % PALETTE.length]
                                    : SahlUI.SURFACE_HIGH, dp(c, 5));
                            p.setStyle(Paint.Style.STROKE);
                            p.setStrokeCap(Paint.Cap.ROUND);
                            canvas.drawArc(new RectF(cx - radius,
                                    cy - radius, cx + radius,
                                    cy + radius), -90, 360,
                                    false, p);
                        }
                        drawText(canvas, c,
                                text(r.get("نسبة")) + "%", cx,
                                cy + dp(c, 4), SahlUI.TEXT, true);
                        drawText(canvas, c, text(r.get("اسم")), cx,
                                h - dp(c, 8), SahlUI.TEXT_DIM, true);
                    }
                }, "نسبة", "الأقرب للهدف");
    }
    public static Object goalRingsValue(Object view) {
        return chartValue(view, "رسم_دوائر_هدف_متدرجة",
                "قيمة_دوائر_هدف");
    }
    public static Object updateGoalRings(Object view, Object data) {
        return chartUpdate(view, data, "رسم_دوائر_هدف_متدرجة",
                "حدث_دوائر_هدف", SahlWaveAK::validateRings);
    }
    public static Object goalRingsClosest(Object view) {
        return chartMetric(view, "رسم_دوائر_هدف_متدرجة",
                "أقرب_دائرة_هدف", "نسبة");
    }

    // ---------------- منتقيات تصميم ----------------
    private interface Normalizer {
        String normalize(Object v);
    }
    private static String normTable(String[][] table, Object v) {
        String name = text(v).trim();
        for (String[] row : table)
            if (row[0].equals(name)) return name;
        return null;
    }
    private static String tableText(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted)) return row[1];
        return "";
    }
    private static Object optionPicker(ViewGroup parent, Object[] args,
                                       String kind, String iconName,
                                       String[][] table,
                                       String defaultValue,
                                       String unit) {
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
                    + tableText(table, m.get("value")) + unit);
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

    public static Object cardShadowPicker(ViewGroup parent,
                                          Object... args) {
        return optionPicker(parent, args,
                "منتقي_ظل_بطاقة_واجهة", "tune",
                CARD_SHADOWS, "متوازن", "dp");
    }
    public static Object cardShadowValue(Object view) {
        return optionValue(view, "منتقي_ظل_بطاقة_واجهة",
                "قيمة_ظل_بطاقة");
    }
    public static Object setCardShadow(Object view, Object value) {
        return setOption(view, "منتقي_ظل_بطاقة_واجهة",
                "عين_ظل_بطاقة", value,
                v -> normTable(CARD_SHADOWS, v));
    }
    public static Object cardShadowDpOf(Object view) {
        return cardShadowDp(cardShadowValue(view));
    }
    public static Object sectionSpacingPicker(ViewGroup parent,
                                              Object... args) {
        return optionPicker(parent, args,
                "منتقي_تباعد_أقسام_صفحة", "tune",
                SECTION_SPACINGS, "متوازن", "dp");
    }
    public static Object sectionSpacingValue(Object view) {
        return optionValue(view, "منتقي_تباعد_أقسام_صفحة",
                "قيمة_تباعد_أقسام");
    }
    public static Object setSectionSpacing(Object view, Object value) {
        return setOption(view, "منتقي_تباعد_أقسام_صفحة",
                "عين_تباعد_أقسام", value,
                v -> normTable(SECTION_SPACINGS, v));
    }
    public static Object sectionSpacingDpOf(Object view) {
        return sectionSpacingDp(sectionSpacingValue(view));
    }
    public static Object sectionHeadingPicker(ViewGroup parent,
                                              Object... args) {
        return optionPicker(parent, args,
                "منتقي_حجم_عنوان_قسم", "edit",
                SECTION_HEADINGS, "متوسط", "sp");
    }
    public static Object sectionHeadingValue(Object view) {
        return optionValue(view, "منتقي_حجم_عنوان_قسم",
                "قيمة_حجم_عنوان_قسم");
    }
    public static Object setSectionHeading(Object view, Object value) {
        return setOption(view, "منتقي_حجم_عنوان_قسم",
                "عين_حجم_عنوان_قسم", value,
                v -> normTable(SECTION_HEADINGS, v));
    }
    public static Object sectionHeadingSpOf(Object view) {
        return sectionHeadingSp(sectionHeadingValue(view));
    }
    public static Object badgeTonePicker(ViewGroup parent,
                                         Object... args) {
        return optionPicker(parent, args,
                "منتقي_لون_شارة_حالة", "palette",
                BADGE_TONES, "هادي", "");
    }
    public static Object badgeToneValue(Object view) {
        return optionValue(view, "منتقي_لون_شارة_حالة",
                "قيمة_لون_شارة");
    }
    public static Object setBadgeTone(Object view, Object value) {
        return setOption(view, "منتقي_لون_شارة_حالة",
                "عين_لون_شارة", value,
                v -> normTable(BADGE_TONES, v));
    }
    public static Object badgeToneColorOf(Object view) {
        return badgeToneColor(badgeToneValue(view));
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
    public static Object hotelBookingInput(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_رقم_حجز_فندق");
        Object raw = a.length > 1 ? a[1] : "HTL-123456";
        String value = text(normalizeHotelBooking(raw));
        if (value.isEmpty()) throw new RuntimeException(
                "حقل_رقم_حجز_فندق قيمة مش صالحة «"
                        + text(raw) + "»");
        LinearLayout box = card(parent, false,
                "حقل_رقم_حجز_فندق", "home", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            EditText input = styledInput(c, text(m.get("value")),
                    InputType.TYPE_CLASS_TEXT
                            | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS,
                    text(a[0]));
            TextView error = label(c, "", 12.5f, 0xFF9C3B2E, false);
            Runnable commit = () -> {
                String normalized = text(normalizeHotelBooking(
                        input.getText().toString()));
                if (normalized.isEmpty()) {
                    error.setText(
                            "رقم حجز مش صالح شكلياً، مثال: HTL-123456");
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
            infoLine(content, "تنسيق شكلي بس، مش تحقق من فندق");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object hotelBookingValue(Object view) {
        return handle(view, "حقل_رقم_حجز_فندق",
                "قيمة_رقم_حجز_فندق").get("value");
    }
    public static Object setHotelBooking(Object view, Object value) {
        Map<String, Object> m = handle(view,
                "حقل_رقم_حجز_فندق", "عين_رقم_حجز_فندق");
        String normalized = text(normalizeHotelBooking(value));
        if (normalized.isEmpty()) throw new RuntimeException(
                "عين_رقم_حجز_فندق قيمة مش صالحة «"
                        + text(value) + "»");
        setValue(m, "value", normalized);
        return m.get("value");
    }
    public static Object hotelBookingValid(Object view) {
        return isValidHotelBooking(hotelBookingValue(view));
    }

    private static Object parseTemp(Object value) {
        Object temp = round1(num(value));
        if (num(temp) < 34 || num(temp) > 43)
            throw new RuntimeException(
                    "حرارة الجسم اليدوية لازم 34..43");
        return temp;
    }
    private static Map<String, Object> tempValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("حرارة", m.get("temp"));
        out.put("وصف", bodyTempLabel(m.get("temp")));
        out.put("فرق", bodyTempDiff(m.get("temp")));
        return out;
    }
    public static Object manualBodyTempInput(ViewGroup parent,
                                             Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_حرارة_جسم_يدوي");
        Object temp = parseTemp(a.length > 1 ? a[1] : 37L);
        LinearLayout box = card(parent, false, "حقل_حرارة_جسم_يدوي",
                "favorite", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("title", text(a[0]));
        m.put("temp", temp);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            EditText input = styledInput(c, text(m.get("temp")),
                    InputType.TYPE_CLASS_NUMBER
                            | InputType.TYPE_NUMBER_FLAG_DECIMAL,
                    text(a[0]));
            TextView error = label(c, "", 12.5f, 0xFF9C3B2E, false);
            Runnable commit = () -> {
                try {
                    Object parsed = parseTemp(
                            input.getText().toString());
                    error.setText("");
                    if (!parsed.equals(m.get("temp"))) {
                        m.put("temp", parsed);
                        redraw(m);
                        fire(m, tempValueOf(m));
                    }
                } catch (RuntimeException e) {
                    error.setText(e.getMessage());
                    input.setText(text(m.get("temp")));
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
            Map<String, Object> value = tempValueOf(m);
            infoLine(content, "الوصف التقريبي: "
                    + text(value.get("وصف"))
                    + " — إدخال يدوي مش قياس طبي");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object bodyTempValue(Object view) {
        return tempValueOf(handle(view, "حقل_حرارة_جسم_يدوي",
                "قيمة_حرارة_جسم"));
    }
    public static Object setBodyTemp(Object view, Object value) {
        Map<String, Object> m = handle(view,
                "حقل_حرارة_جسم_يدوي", "عين_حرارة_جسم");
        Object temp = parseTemp(value);
        if (!temp.equals(m.get("temp"))) {
            m.put("temp", temp);
            redraw(m);
            fire(m, tempValueOf(m));
        }
        return tempValueOf(m);
    }
    public static Object bodyTempLabelOf(Object view) {
        return ((Map<?, ?>) bodyTempValue(view)).get("وصف");
    }

    // ---------------- بطاقات ولوحات زجاجية ----------------
    private interface BoardLine {
        String line(Map<String, Object> item);
    }
    private interface BoardClick {
        boolean click(Map<String, Object> item);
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
                        || Boolean.TRUE.equals(item.get("وصل"));
                boolean alert = Boolean.TRUE.equals(item.get("متأخر"))
                        || Boolean.TRUE.equals(item.get("عطشان"));
                r.addView(icon(c, done ? "check_circle"
                        : alert ? "notifications" : "schedule",
                        18, done ? SahlUI.ACCENT
                                : alert ? 0xFF9C3B2E
                                        : SahlUI.TEXT_DIM));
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
                        if (click.click(item)) {
                            redraw(m);
                            fire(m, copyMaps(current));
                        }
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
        boolean done = !Boolean.TRUE.equals(item.get("تم"));
        item.put("تم", done);
        if (item.containsKey("متأخر"))
            item.put("متأخر",
                    num(item.get("أيام_باقية")) < 0 && !done);
        redraw(m);
        List<Map<String, Object>> out = copyMaps(items);
        fire(m, out);
        return out;
    }
    private static boolean toggleItem(Map<String, Object> item) {
        boolean done = !Boolean.TRUE.equals(item.get("تم"));
        item.put("تم", done);
        if (item.containsKey("متأخر"))
            item.put("متأخر",
                    num(item.get("أيام_باقية")) < 0 && !done);
        return true;
    }

    public static Object elevatorMaintenanceBoard(ViewGroup parent,
                                                  Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_صيانة_أسانسير_شهرية");
        List<Map<String, Object>> items = validateElevator(a[0]);
        return board(parent, args, "لوحة_صيانة_أسانسير_شهرية",
                "build", "صيانة الأسانسير الشهرية", items,
                item -> Boolean.TRUE.equals(item.get("تم"))
                        ? "تمت"
                        : Boolean.TRUE.equals(item.get("متأخر"))
                                ? "متأخرة " + text(norm(-num(
                                        item.get("أيام_باقية"))))
                                        + " يوم"
                                : "بعد " + text(item.get("أيام_باقية"))
                                        + " يوم",
                SahlWaveAK::toggleItem,
                "اضغط مهمة لتعليمها تمت؛ حالة محلية مش شركة صيانة");
    }
    public static Object elevatorValue(Object view) {
        return boardValue(view, "لوحة_صيانة_أسانسير_شهرية",
                "قيمة_صيانة_أسانسير");
    }
    public static Object toggleElevatorDone(Object view,
                                            Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_صيانة_أسانسير_شهرية",
                "بدل_تم_صيانة_أسانسير", "مهمة أسانسير");
    }
    public static Object elevatorOverdueOf(Object view) {
        return elevatorOverdueCount(boardItems(view,
                "لوحة_صيانة_أسانسير_شهرية",
                "متأخرات_أسانسير_لوحة"));
    }

    public static Object schoolBagBoard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_تجهيز_شنطة_مدرسة");
        List<Map<String, Object>> items = validateSchoolBag(a[0]);
        return board(parent, args, "لوحة_تجهيز_شنطة_مدرسة",
                "folder_open", "تجهيز شنطة المدرسة", items,
                item -> text(item.get("وزن")) + " كيلو",
                SahlWaveAK::toggleItem,
                "اضغط صنفاً لتعليمه في الشنطة");
    }
    public static Object schoolBagValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_شنطة_مدرسة",
                "قيمة_شنطة_مدرسة");
    }
    public static Object toggleSchoolBagDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_تجهيز_شنطة_مدرسة",
                "بدل_تم_شنطة_مدرسة", "صنف شنطة");
    }
    public static Object schoolBagWeightOf(Object view) {
        return schoolBagWeight(boardItems(view,
                "لوحة_تجهيز_شنطة_مدرسة", "وزن_شنطة_لوحة"));
    }

    public static Object balconyPlantsBoard(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_متابعة_نباتات_شرفة");
        List<Map<String, Object>> items = validateBalcony(a[0]);
        return board(parent, args, "لوحة_متابعة_نباتات_شرفة",
                "home", "نباتات الشرفة", items,
                item -> Boolean.TRUE.equals(item.get("عطشان"))
                        ? "عطشان — شمس "
                                + text(item.get("شمس_ساعات")) + " س"
                        : "ري بعد " + text(item.get("باقي_أيام"))
                                + " يوم",
                item -> {
                    if (num(item.get("مر_أيام")) == 0) return false;
                    item.put("مر_أيام", 0L);
                    item.put("عطشان", false);
                    item.put("باقي_أيام", item.get("كل_أيام"));
                    return true;
                },
                "اضغط نباتاً لتسجيل ريه");
    }
    public static Object balconyValue(Object view) {
        return boardValue(view, "لوحة_متابعة_نباتات_شرفة",
                "قيمة_نباتات_شرفة");
    }
    public static Object waterBalconyPlant(Object view,
                                           Object itemName) {
        Map<String, Object> m = handle(view,
                "لوحة_متابعة_نباتات_شرفة", "اسق_نبات_شرفة");
        List<Map<String, Object>> items = boardItems(view,
                "لوحة_متابعة_نباتات_شرفة", "اسق_نبات_شرفة");
        int idx = indexOf(titlesOf(items), itemName, "نبات شرفة");
        Map<String, Object> item = items.get(idx);
        if (num(item.get("مر_أيام")) != 0) {
            item.put("مر_أيام", 0L);
            item.put("عطشان", false);
            item.put("باقي_أيام", item.get("كل_أيام"));
            redraw(m);
            fire(m, copyMaps(items));
        }
        return copyMaps(items);
    }
    public static Object balconyThirstyOf(Object view) {
        return balconyThirstyCount(boardItems(view,
                "لوحة_متابعة_نباتات_شرفة", "عطشانة_شرفة_لوحة"));
    }

    public static Object breathingExercisesBoard(ViewGroup parent,
                                                 Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_تمارين_تنفس_يومية");
        List<Map<String, Object>> items = validateBreathing(a[0]);
        return board(parent, args, "لوحة_تمارين_تنفس_يومية",
                "favorite", "تمارين التنفس اليومية", items,
                item -> text(item.get("دقائق")) + " دقيقة",
                SahlWaveAK::toggleItem,
                "اضغط تمريناً لتعليمه تم؛ مش علاج طبي");
    }
    public static Object breathingValue(Object view) {
        return boardValue(view, "لوحة_تمارين_تنفس_يومية",
                "قيمة_تمارين_تنفس");
    }
    public static Object toggleBreathingDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_تمارين_تنفس_يومية",
                "بدل_تم_تنفس", "تمرين تنفس");
    }
    public static Object breathingMinutesOf(Object view) {
        return breathingMinutesDone(boardItems(view,
                "لوحة_تمارين_تنفس_يومية", "دقائق_تنفس_لوحة"));
    }

    public static Object englishWordsBoard(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_مراجعة_كلمات_إنجليزية");
        List<Map<String, Object>> items = validateEnglish(a[0]);
        return board(parent, args, "لوحة_مراجعة_كلمات_إنجليزية",
                "language", "مراجعة كلمات إنجليزية", items,
                item -> text(item.get("محفوظة")) + "/"
                        + text(item.get("كلمات")) + " — "
                        + text(item.get("نسبة")) + "%",
                item -> {
                    long learned = (long) num(item.get("محفوظة"));
                    long words = (long) num(item.get("كلمات"));
                    if (learned >= words) return false;
                    learned++;
                    item.put("محفوظة", learned);
                    item.put("باقية", words - learned);
                    item.put("نسبة", percent(learned, words));
                    return true;
                },
                "اضغط مجموعة لزيادة كلمة محفوظة");
    }
    public static Object englishValue(Object view) {
        return boardValue(view, "لوحة_مراجعة_كلمات_إنجليزية",
                "قيمة_كلمات_إنجليزية");
    }
    public static Object addLearnedWords(Object view, Object itemName,
                                         Object... rest) {
        if (rest.length > 1) throw new RuntimeException(
                "«زود_كلمات_محفوظة» بتاخد 2..3 قيمة، جالها "
                        + (2 + rest.length));
        Map<String, Object> m = handle(view,
                "لوحة_مراجعة_كلمات_إنجليزية", "زود_كلمات_محفوظة");
        List<Map<String, Object>> items = boardItems(view,
                "لوحة_مراجعة_كلمات_إنجليزية", "زود_كلمات_محفوظة");
        int idx = indexOf(titlesOf(items), itemName,
                "مجموعة كلمات");
        int amount = rest.length > 0 ? (int) num(rest[0]) : 1;
        if (amount <= 0) throw new RuntimeException(
                "الكلمات المحفوظة المضافة لازم تكون موجبة");
        Map<String, Object> item = items.get(idx);
        long words = (long) num(item.get("كلمات"));
        long learned = Math.min(words,
                (long) num(item.get("محفوظة")) + amount);
        if (learned != (long) num(item.get("محفوظة"))) {
            item.put("محفوظة", learned);
            item.put("باقية", words - learned);
            item.put("نسبة", percent(learned, words));
            redraw(m);
            fire(m, copyMaps(items));
        }
        return copyMaps(items);
    }
    public static Object englishLeftOf(Object view) {
        return englishWordsLeft(boardItems(view,
                "لوحة_مراجعة_كلمات_إنجليزية", "باقي_كلمات_لوحة"));
    }

    public static Object homeLibraryBoard(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_تنظيم_مكتبة_بيت");
        List<Map<String, Object>> items = validateLibrary(a[0]);
        return board(parent, args, "لوحة_تنظيم_مكتبة_بيت",
                "folder_open", "تنظيم مكتبة البيت", items,
                item -> text(item.get("كتب")) + "/"
                        + text(item.get("سعة")) + " — فاضي "
                        + text(item.get("فاضي")),
                item -> {
                    long books = (long) num(item.get("كتب"));
                    long capacity = (long) num(item.get("سعة"));
                    if (books >= capacity) return false;
                    books++;
                    item.put("كتب", books);
                    item.put("فاضي", capacity - books);
                    item.put("نسبة", percent(books, capacity));
                    return true;
                },
                "اضغط رفاً لزيادة كتاب");
    }
    public static Object libraryValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_مكتبة_بيت",
                "قيمة_مكتبة_بيت");
    }
    public static Object addBookToShelf(Object view, Object itemName,
                                        Object... rest) {
        if (rest.length > 1) throw new RuntimeException(
                "«ضيف_كتاب_رف» بتاخد 2..3 قيمة، جالها "
                        + (2 + rest.length));
        Map<String, Object> m = handle(view,
                "لوحة_تنظيم_مكتبة_بيت", "ضيف_كتاب_رف");
        List<Map<String, Object>> items = boardItems(view,
                "لوحة_تنظيم_مكتبة_بيت", "ضيف_كتاب_رف");
        int idx = indexOf(titlesOf(items), itemName, "رف مكتبة");
        int amount = rest.length > 0 ? (int) num(rest[0]) : 1;
        if (amount <= 0) throw new RuntimeException(
                "الكتب المضافة للرف لازم تكون موجبة");
        Map<String, Object> item = items.get(idx);
        long books = (long) num(item.get("كتب"));
        long capacity = (long) num(item.get("سعة"));
        if (books + amount > capacity)
            throw new RuntimeException("الرف وصل لآخر سعته");
        books += amount;
        item.put("كتب", books);
        item.put("فاضي", capacity - books);
        item.put("نسبة", percent(books, capacity));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(items);
        fire(m, out);
        return out;
    }
    public static Object libraryFreeOf(Object view) {
        return libraryFreePlaces(boardItems(view,
                "لوحة_تنظيم_مكتبة_بيت", "أماكن_مكتبة_لوحة"));
    }

    public static Object weeklyStepsBoard(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_تحدي_خطوات_أسبوعي");
        List<Map<String, Object>> items = validateSteps(a[0]);
        return board(parent, args, "لوحة_تحدي_خطوات_أسبوعي",
                "bolt", "تحدي خطوات الأسبوع", items,
                item -> text(item.get("خطوات")) + "/"
                        + text(item.get("هدف")) + " — "
                        + text(item.get("نسبة")) + "%",
                item -> {
                    long steps = Math.min(100000,
                            (long) num(item.get("خطوات")) + 500);
                    if (steps == (long) num(item.get("خطوات")))
                        return false;
                    long goal = (long) num(item.get("هدف"));
                    item.put("خطوات", steps);
                    item.put("وصل", steps >= goal);
                    item.put("نسبة", percent(steps, goal));
                    return true;
                },
                "اضغط يوماً لزيادة 500 خطوة؛ إدخال يدوي مش حساس");
    }
    public static Object stepsValue(Object view) {
        return boardValue(view, "لوحة_تحدي_خطوات_أسبوعي",
                "قيمة_تحدي_خطوات");
    }
    public static Object updateDaySteps(Object view, Object itemName,
                                        Object stepsValue) {
        Map<String, Object> m = handle(view,
                "لوحة_تحدي_خطوات_أسبوعي", "حدث_خطوات_يوم");
        List<Map<String, Object>> items = boardItems(view,
                "لوحة_تحدي_خطوات_أسبوعي", "حدث_خطوات_يوم");
        int idx = indexOf(titlesOf(items), itemName, "يوم خطوات");
        int steps = (int) num(stepsValue);
        if (steps < 0 || steps > 100000)
            throw new RuntimeException(
                    "خطوات اليوم لازم 0..100000");
        Map<String, Object> item = items.get(idx);
        if ((long) num(item.get("خطوات")) != steps) {
            long goal = (long) num(item.get("هدف"));
            item.put("خطوات", (long) steps);
            item.put("وصل", steps >= goal);
            item.put("نسبة", percent(steps, goal));
            redraw(m);
            fire(m, copyMaps(items));
        }
        return copyMaps(items);
    }
    public static Object stepsTotalOf(Object view) {
        return weeklyStepsTotal(boardItems(view,
                "لوحة_تحدي_خطوات_أسبوعي", "مجموع_خطوات_لوحة"));
    }

    private static Map<String, Object> conferenceValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("مقاعد", m.get("seats"));
        out.put("محجوزة", m.get("booked"));
        out.put("باقية", conferenceSeatsLeft(
                m.get("seats"), m.get("booked")));
        out.put("سعر_مقعد", m.get("price"));
        out.put("إيراد", conferenceRevenue(
                m.get("booked"), m.get("price")));
        out.put("نسبة", conferenceOccupancy(
                m.get("booked"), m.get("seats")));
        out.put("صورة", m.get("image"));
        out.put("مؤكد", m.get("confirmed"));
        return out;
    }
    public static Object conferenceHallCard(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 5, "بطاقة_حجز_قاعة_مؤتمرات");
        int seats = (int) num(a[1]), booked = (int) num(a[2]);
        double price = a.length > 3 ? num(a[3]) : 0;
        if (seats <= 0 || booked < 0 || booked > seats)
            throw new RuntimeException(
                    "مقاعد قاعة المؤتمرات مش صالحة");
        if (price < 0) throw new RuntimeException(
                "سعر مقعد القاعة ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true,
                "بطاقة_حجز_قاعة_مؤتمرات", "apps", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("seats", (long) seats);
        m.put("booked", (long) booked);
        m.put("price", norm(price));
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("confirmed", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            assetImage(content, text(m.get("image")));
            Map<String, Object> value = conferenceValueOf(m);
            infoLine(content, "محجوز " + text(value.get("محجوزة"))
                    + " من " + text(value.get("مقاعد"))
                    + " — باقي " + text(value.get("باقية"))
                    + " مقعد");
            infoLine(content, "الإيراد المحسوب: "
                    + text(value.get("إيراد")) + " ج.م — امتلاء "
                    + text(value.get("نسبة")) + "%");
            progress(content, num(value.get("نسبة")) / 100,
                    PALETTE[0]);
            actionButton(content,
                    Boolean.TRUE.equals(m.get("confirmed"))
                            ? "الحجز مؤكد — اضغط للإلغاء"
                            : "أكد حجز القاعة", true, () -> {
                        boolean next = !Boolean.TRUE.equals(
                                m.get("confirmed"));
                        m.put("confirmed", next);
                        redraw(m);
                        fire(m, next);
                    });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object conferenceValue(Object view) {
        return conferenceValueOf(handle(view,
                "بطاقة_حجز_قاعة_مؤتمرات", "قيمة_قاعة_مؤتمرات"));
    }
    public static Object toggleConferenceConfirm(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_حجز_قاعة_مؤتمرات",
                "بدل_تأكيد_قاعة_مؤتمرات");
        boolean next = !Boolean.TRUE.equals(m.get("confirmed"));
        m.put("confirmed", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object conferenceSeatsOf(Object view) {
        return ((Map<?, ?>) conferenceValue(view)).get("باقية");
    }

    private static Map<String, Object> swimmingValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("زيارات", m.get("total"));
        out.put("استخدمت", m.get("used"));
        out.put("باقية", swimmingVisitsLeft(
                m.get("total"), m.get("used")));
        out.put("سعر", m.get("price"));
        out.put("سعر_زيارة", swimmingVisitPrice(
                m.get("price"), m.get("total")));
        out.put("نسبة", percent(num(m.get("used")),
                num(m.get("total"))));
        return out;
    }
    public static Object swimmingPassCard(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_اشتراك_حمام_سباحة");
        int total = (int) num(a[1]), used = (int) num(a[2]);
        double price = a.length > 3 ? num(a[3]) : 0;
        if (total <= 0 || used < 0 || used > total)
            throw new RuntimeException(
                    "زيارات حمام السباحة مش صالحة");
        if (price < 0) throw new RuntimeException(
                "سعر اشتراك السباحة ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true,
                "بطاقة_اشتراك_حمام_سباحة", "favorite", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("total", (long) total);
        m.put("used", (long) used);
        m.put("price", norm(price));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = swimmingValueOf(m);
            infoLine(content, "استخدمت " + text(value.get("استخدمت"))
                    + " من " + text(value.get("زيارات"))
                    + " — باقي " + text(value.get("باقية"))
                    + " زيارة");
            infoLine(content, "سعر الزيارة المحسوب: "
                    + text(value.get("سعر_زيارة")) + " ج.م");
            progress(content, num(value.get("نسبة")) / 100,
                    PALETTE[1]);
            if (num(value.get("باقية")) > 0)
                actionButton(content, "سجل زيارة اليوم", true,
                        () -> recordSwimmingVisit(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object swimmingValue(Object view) {
        return swimmingValueOf(handle(view,
                "بطاقة_اشتراك_حمام_سباحة", "قيمة_اشتراك_سباحة"));
    }
    public static Object recordSwimmingVisit(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_اشتراك_حمام_سباحة", "سجل_زيارة_سباحة");
        long used = (long) num(m.get("used"));
        if (used >= (long) num(m.get("total")))
            throw new RuntimeException("زيارات حمام السباحة خلصت");
        m.put("used", used + 1);
        redraw(m);
        Map<String, Object> value = swimmingValueOf(m);
        fire(m, value);
        return value;
    }
    public static Object swimmingLeftOf(Object view) {
        return ((Map<?, ?>) swimmingValue(view)).get("باقية");
    }

    private static Map<String, Object> dentistValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("خدمة", m.get("service"));
        out.put("سعر", m.get("price"));
        out.put("دقائق", m.get("minutes"));
        out.put("عربون", m.get("deposit"));
        out.put("باقي", dentistBalance(
                m.get("price"), m.get("deposit")));
        out.put("نسبة_عربون", dentistDepositPercent(
                m.get("deposit"), m.get("price")));
        out.put("مؤكد", m.get("confirmed"));
        return out;
    }
    public static Object dentistAppointmentCard(ViewGroup parent,
                                                Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 5, "بطاقة_موعد_طبيب_أسنان");
        double price = num(a[2]);
        int minutes = (int) num(a[3]);
        double deposit = a.length > 4 ? num(a[4]) : 0;
        if (price < 0) throw new RuntimeException(
                "سعر موعد الأسنان ماينفعش يكون سالباً");
        if (minutes < 5 || minutes > 240)
            throw new RuntimeException(
                    "مدة موعد الأسنان لازم 5..240 دقيقة");
        if (deposit < 0 || deposit > price)
            throw new RuntimeException(
                    "عربون الأسنان لازم بين صفر والسعر");
        LinearLayout box = card(parent, true,
                "بطاقة_موعد_طبيب_أسنان", "schedule", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("service", text(a[1]));
        m.put("price", norm(price));
        m.put("minutes", (long) minutes);
        m.put("deposit", norm(deposit));
        m.put("confirmed", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = dentistValueOf(m);
            infoLine(content, text(value.get("خدمة")) + " — "
                    + text(value.get("دقائق")) + " دقيقة");
            infoLine(content, "السعر " + text(value.get("سعر"))
                    + " ج.م — عربون " + text(value.get("عربون"))
                    + " — باقي " + text(value.get("باقي")) + " ج.م");
            progress(content, num(value.get("نسبة_عربون")) / 100,
                    PALETTE[2]);
            actionButton(content,
                    Boolean.TRUE.equals(m.get("confirmed"))
                            ? "الموعد مؤكد — اضغط للإلغاء"
                            : "أكد موعد الأسنان", true, () -> {
                        boolean next = !Boolean.TRUE.equals(
                                m.get("confirmed"));
                        m.put("confirmed", next);
                        redraw(m);
                        fire(m, next);
                    });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object dentistValue(Object view) {
        return dentistValueOf(handle(view,
                "بطاقة_موعد_طبيب_أسنان", "قيمة_موعد_أسنان"));
    }
    public static Object toggleDentistConfirm(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_موعد_طبيب_أسنان", "بدل_تأكيد_أسنان");
        boolean next = !Boolean.TRUE.equals(m.get("confirmed"));
        m.put("confirmed", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object dentistBalanceOf(Object view) {
        return ((Map<?, ?>) dentistValue(view)).get("باقي");
    }

    private static Map<String, Object> zooValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("كبار", m.get("adults"));
        out.put("أطفال", m.get("children"));
        out.put("زوار", zooVisitorsCount(
                m.get("adults"), m.get("children")));
        out.put("سعر_كبير", m.get("adult_price"));
        out.put("سعر_طفل", m.get("child_price"));
        out.put("إجمالي", zooTicketsTotal(
                m.get("adults"), m.get("children"),
                m.get("adult_price"), m.get("child_price")));
        out.put("صورة", m.get("image"));
        out.put("جاهز", m.get("ready"));
        return out;
    }
    public static Object zooTicketCard(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 6, "بطاقة_تذكرة_حديقة_حيوان");
        int adults = (int) num(a[1]), children = (int) num(a[2]);
        double adultPrice = num(a[3]);
        double childPrice = a.length > 4 ? num(a[4]) : 0;
        if (adults < 0 || children < 0 || adults + children <= 0)
            throw new RuntimeException(
                    "زوار حديقة الحيوان مش صالحين");
        if (adultPrice < 0 || childPrice < 0)
            throw new RuntimeException(
                    "أسعار تذاكر الحديقة ماينفعش تكون سالبة");
        LinearLayout box = card(parent, true,
                "بطاقة_تذكرة_حديقة_حيوان", "photo", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("adults", (long) adults);
        m.put("children", (long) children);
        m.put("adult_price", norm(adultPrice));
        m.put("child_price", norm(childPrice));
        m.put("image", a.length > 5 ? text(a[5]) : "");
        m.put("ready", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            assetImage(content, text(m.get("image")));
            Map<String, Object> value = zooValueOf(m);
            infoLine(content, text(value.get("كبار")) + " كبير و"
                    + text(value.get("أطفال")) + " طفل — "
                    + text(value.get("زوار")) + " زائر");
            infoLine(content, "إجمالي التذاكر المحسوب: "
                    + text(value.get("إجمالي")) + " ج.م");
            actionButton(content,
                    Boolean.TRUE.equals(m.get("ready"))
                            ? "الزيارة جاهزة — اضغط للإلغاء"
                            : "جهز زيارة الحديقة", true, () -> {
                        boolean next = !Boolean.TRUE.equals(
                                m.get("ready"));
                        m.put("ready", next);
                        redraw(m);
                        fire(m, next);
                    });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object zooValue(Object view) {
        return zooValueOf(handle(view,
                "بطاقة_تذكرة_حديقة_حيوان", "قيمة_تذكرة_حديقة"));
    }
    public static Object toggleZooReady(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_تذكرة_حديقة_حيوان", "بدل_جاهزية_حديقة");
        boolean next = !Boolean.TRUE.equals(m.get("ready"));
        m.put("ready", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object zooTotalOf(Object view) {
        return ((Map<?, ?>) zooValue(view)).get("إجمالي");
    }

    private static Map<String, Object> tennisValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("ساعات", m.get("hours"));
        out.put("سعر_ساعة", m.get("price"));
        out.put("لاعبون", m.get("players"));
        out.put("إجمالي", tennisCourtTotal(
                m.get("hours"), m.get("price")));
        out.put("نصيب", tennisPlayerShare(
                m.get("hours"), m.get("price"), m.get("players")));
        out.put("مؤكد", m.get("confirmed"));
        return out;
    }
    public static Object tennisCourtCard(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_حجز_ملعب_تنس");
        double hours = num(a[1]), price = num(a[2]);
        int players = a.length > 3 ? (int) num(a[3]) : 2;
        if (hours <= 0 || hours > 12)
            throw new RuntimeException(
                    "ساعات ملعب التنس لازم أكبر من صفر ولحد 12");
        if (price < 0) throw new RuntimeException(
                "سعر ساعة التنس ماينفعش يكون سالباً");
        if (players < 1 || players > 8)
            throw new RuntimeException("لاعبو التنس لازم 1..8");
        LinearLayout box = card(parent, true,
                "بطاقة_حجز_ملعب_تنس", "bolt", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("hours", norm(hours));
        m.put("price", norm(price));
        m.put("players", (long) players);
        m.put("confirmed", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = tennisValueOf(m);
            infoLine(content, text(value.get("ساعات")) + " ساعة × "
                    + text(value.get("سعر_ساعة")) + " ج.م — "
                    + text(value.get("لاعبون")) + " لاعب");
            infoLine(content, "الإجمالي "
                    + text(value.get("إجمالي")) + " ج.م — نصيب اللاعب "
                    + text(value.get("نصيب")) + " ج.م");
            actionButton(content,
                    Boolean.TRUE.equals(m.get("confirmed"))
                            ? "الحجز مؤكد — اضغط للإلغاء"
                            : "أكد حجز الملعب", true, () -> {
                        boolean next = !Boolean.TRUE.equals(
                                m.get("confirmed"));
                        m.put("confirmed", next);
                        redraw(m);
                        fire(m, next);
                    });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object tennisValue(Object view) {
        return tennisValueOf(handle(view,
                "بطاقة_حجز_ملعب_تنس", "قيمة_ملعب_تنس"));
    }
    public static Object toggleTennisConfirm(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_حجز_ملعب_تنس", "بدل_تأكيد_تنس");
        boolean next = !Boolean.TRUE.equals(m.get("confirmed"));
        m.put("confirmed", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object tennisTotalOf(Object view) {
        return ((Map<?, ?>) tennisValue(view)).get("إجمالي");
    }

    private static Map<String, Object> magazineValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("أعداد", m.get("total"));
        out.put("استلمت", m.get("received"));
        out.put("باقية", magazineIssuesLeft(
                m.get("total"), m.get("received")));
        out.put("سعر", m.get("price"));
        out.put("سعر_عدد", magazineIssuePrice(
                m.get("price"), m.get("total")));
        out.put("نسبة", percent(num(m.get("received")),
                num(m.get("total"))));
        return out;
    }
    public static Object magazineSubscriptionCard(ViewGroup parent,
                                                  Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_اشتراك_مجلة_شهرية");
        int total = (int) num(a[1]), received = (int) num(a[2]);
        double price = a.length > 3 ? num(a[3]) : 0;
        if (total <= 0 || received < 0 || received > total)
            throw new RuntimeException("أعداد المجلة مش صالحة");
        if (price < 0) throw new RuntimeException(
                "سعر اشتراك المجلة ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true,
                "بطاقة_اشتراك_مجلة_شهرية", "edit", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("total", (long) total);
        m.put("received", (long) received);
        m.put("price", norm(price));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = magazineValueOf(m);
            infoLine(content, "استلمت " + text(value.get("استلمت"))
                    + " من " + text(value.get("أعداد"))
                    + " — باقي " + text(value.get("باقية")) + " عدد");
            infoLine(content, "سعر العدد المحسوب: "
                    + text(value.get("سعر_عدد")) + " ج.م");
            progress(content, num(value.get("نسبة")) / 100,
                    PALETTE[3]);
            if (num(value.get("باقية")) > 0)
                actionButton(content, "استلمت عدد الشهر", true,
                        () -> receiveMagazineIssue(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object magazineValue(Object view) {
        return magazineValueOf(handle(view,
                "بطاقة_اشتراك_مجلة_شهرية", "قيمة_اشتراك_مجلة"));
    }
    public static Object receiveMagazineIssue(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_اشتراك_مجلة_شهرية", "استلم_عدد_مجلة");
        long received = (long) num(m.get("received"));
        if (received >= (long) num(m.get("total")))
            throw new RuntimeException("أعداد المجلة خلصت");
        m.put("received", received + 1);
        redraw(m);
        Map<String, Object> value = magazineValueOf(m);
        fire(m, value);
        return value;
    }
    public static Object magazineLeftOf(Object view) {
        return ((Map<?, ?>) magazineValue(view)).get("باقية");
    }

    private static Map<String, Object> nileValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("أفراد", m.get("people"));
        out.put("سعر_فرد", m.get("price"));
        out.put("ساعات", m.get("hours"));
        out.put("إجمالي", nileCruiseTotal(
                m.get("people"), m.get("price")));
        out.put("سعر_ساعة", nileCruiseHourPrice(
                m.get("people"), m.get("price"), m.get("hours")));
        out.put("صورة", m.get("image"));
        out.put("جاهز", m.get("ready"));
        return out;
    }
    public static Object nileCruiseCard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 5, "بطاقة_رحلة_نيلية_زجاجية");
        int people = (int) num(a[1]);
        double price = num(a[2]);
        double hours = a.length > 3 ? num(a[3]) : 2;
        if (people < 1 || people > 100)
            throw new RuntimeException(
                    "أفراد الرحلة النيلية لازم 1..100");
        if (price < 0) throw new RuntimeException(
                "سعر فرد الرحلة النيلية ماينفعش يكون سالباً");
        if (hours <= 0 || hours > 24)
            throw new RuntimeException(
                    "ساعات الرحلة النيلية لازم أكبر من صفر ولحد 24");
        LinearLayout box = card(parent, true,
                "بطاقة_رحلة_نيلية_زجاجية", "location_on",
                text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("people", (long) people);
        m.put("price", norm(price));
        m.put("hours", norm(hours));
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("ready", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            assetImage(content, text(m.get("image")));
            Map<String, Object> value = nileValueOf(m);
            infoLine(content, text(value.get("أفراد")) + " فرد × "
                    + text(value.get("سعر_فرد")) + " ج.م — "
                    + text(value.get("ساعات")) + " ساعة");
            infoLine(content, "الإجمالي "
                    + text(value.get("إجمالي")) + " ج.م — للساعة "
                    + text(value.get("سعر_ساعة")) + " ج.م");
            actionButton(content,
                    Boolean.TRUE.equals(m.get("ready"))
                            ? "الرحلة جاهزة — اضغط للإلغاء"
                            : "جهز الرحلة النيلية", true, () -> {
                        boolean next = !Boolean.TRUE.equals(
                                m.get("ready"));
                        m.put("ready", next);
                        redraw(m);
                        fire(m, next);
                    });
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object nileValue(Object view) {
        return nileValueOf(handle(view,
                "بطاقة_رحلة_نيلية_زجاجية", "قيمة_رحلة_نيلية"));
    }
    public static Object toggleNileReady(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_رحلة_نيلية_زجاجية",
                "بدل_جاهزية_رحلة_نيلية");
        boolean next = !Boolean.TRUE.equals(m.get("ready"));
        m.put("ready", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object nileTotalOf(Object view) {
        return ((Map<?, ?>) nileValue(view)).get("إجمالي");
    }
}
