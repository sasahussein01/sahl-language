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
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة AQ — أندرويد وتصميم: نقاط مقارنة زوجية وأعمدة
 * أفقية مرتبة وأشرطة نسبية مكدسة وهدف فعلي مدرج
 * (Canvas)، منتقيات ارتفاع شريط علوي وعرض قائمة جانبية
 * وحجم زر عائم ونسبة صورة بطاقة، حقلا كود خصم شكلي
 * وحرارة غرفة يدوي، وبطاقات ولوحات زجاجية (معرض كتاب/
 * تنظيف مكتب/علاج طبيعي/فحص سيارة/غرفة فندق/ملفات
 * دراسية/دورة رسم/جرد ورشة/دراجة هوائية/حقيبة أدوات
 * رسم/طاولة مطعم/دروس قيادة/نادي شطرنج/صور عائلية).
 * نفس دلالات wave_aq_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حجز فندق ولا
 * مطعم ولا موعد علاج ولا معرض ولا دورة ولا نادي حقيقي،
 * وموعد العلاج الطبيعي مش نصيحة طبية؛ المنتقيات قيم
 * معلنة، وكود الخصم تنسيق شكلي مش تحقق من متجر ولا
 * نسبة خصم، ووصف حرارة الغرفة يدوي مش قياس حساس ولا
 * تشخيص؛ الزجاج تدرج شفاف بلمعة وحدود، والضبابية
 * الحقيقية في زجاج_سائل على API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveAQ {
    private SahlWaveAQ() {}

    private static final int[] PALETTE = {
        0xFF1F5C4D, 0xFF14555A, 0xFFA67C52,
        0xFF4E8A74, 0xFF7A8B99, 0xFF5B7A6F,
        0xFFB08968, 0xFF315C7A};
    private static final String[][] TOP_BAR_HEIGHTS = {
        {"مدمج", "52"}, {"متوازن", "60"},
        {"مريح", "68"}, {"واسع", "76"}};
    private static final String[][] SIDE_DRAWER_WIDTHS = {
        {"ضيقة", "240"}, {"متوازنة", "280"},
        {"واسعة", "320"}, {"فسيحة", "360"}};
    private static final String[][] FAB_SIZES = {
        {"صغير", "48"}, {"متوازن", "56"},
        {"كبير", "64"}, {"ضخم", "72"}};
    private static final String[][] IMAGE_RATIOS = {
        {"مربعة", "100"}, {"كلاسيكية", "133"},
        {"عريضة", "150"}, {"سينمائية", "178"}};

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
            if (kind.equals(m.get("__uiAQ"))) return m;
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
                    new int[]{0xD9E2EFE8, 0xCCFFFFFF, 0xD9E2EFE8});
            g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
            g.setStroke(dp(c, 1), 0xAA1F5C4D);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__uiAQ", kind);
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
    public static Object pairedDotsDiff(Object start, Object end) {
        return round2(num(end) - num(start));
    }
    public static Object pairedDotsPercent(Object start, Object end) {
        if (num(start) <= 0) return 0L;
        return round1((num(end) - num(start)) / num(start) * 100);
    }
    public static Object pairedDotsDirection(Object start, Object end) {
        if (num(end) > num(start)) return "صعود";
        if (num(end) < num(start)) return "هبوط";
        return "ثبات";
    }
    public static Object rankedBarShare(Object value, Object total) {
        return percent(num(value), num(total));
    }
    public static Object rankedToMaxPercent(Object value,
                                            Object maximum) {
        return percent(num(value), num(maximum));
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
                String[] f = fields[i];
                Object def = f[2].equals("false")
                        ? Boolean.FALSE
                        : (f[2].contains(".")
                                ? (Object) Double.parseDouble(f[2])
                                : (Object) Long.parseLong(f[2]));
                Object v = null;
                if (map != null) v = getAny(map, f[0], f[1]);
                else if (tuple != null && i + 1 < tuple.size())
                    v = tuple.get(i + 1);
                row.put(f[0], v == null ? def : v);
            }
            rows.add(row);
        }
        return rows;
    }
    private static boolean truthy(Object v) {
        return v instanceof Boolean ? (Boolean) v
                : v != null && num(v) != 0;
    }
    public static Object rankedBarsTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"قيمة", "value", "0"}}))
            total += Math.max(0, num(r.get("قيمة")));
        return round2(total);
    }
    public static Object stackedBarShare(Object value, Object total) {
        return percent(num(value), num(total));
    }
    public static Object stackedBarTotal(Object first, Object second,
                                         Object third) {
        return round2(Math.max(0, num(first))
                + Math.max(0, num(second))
                + Math.max(0, num(third)));
    }
    public static Object stackedBarDominant(Object first,
                                            Object second,
                                            Object third) {
        double a = Math.max(0, num(first));
        double b = Math.max(0, num(second));
        double c = Math.max(0, num(third));
        if (a >= b && a >= c) return "أول";
        return b >= c ? "ثاني" : "ثالث";
    }
    public static Object targetActualPercent(Object actual,
                                             Object target) {
        if (num(target) <= 0) return 0L;
        return round1(Math.max(0, num(actual)) / num(target) * 100);
    }
    public static Object targetActualLeft(Object actual,
                                          Object target) {
        return round2(Math.max(0, num(target) - num(actual)));
    }
    public static Object targetActualState(Object actual,
                                           Object target) {
        double pct = num(targetActualPercent(actual, target));
        if (pct >= 100) return "وصل";
        if (pct >= 80) return "قريب";
        return "لسه";
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object topBarHeightDp(Object name) {
        return tableValue(TOP_BAR_HEIGHTS, name);
    }
    public static Object sideDrawerWidthDp(Object name) {
        return tableValue(SIDE_DRAWER_WIDTHS, name);
    }
    public static Object fabSizeDp(Object name) {
        return tableValue(FAB_SIZES, name);
    }
    public static Object imageRatioPercent(Object name) {
        return tableValue(IMAGE_RATIOS, name);
    }
    public static Object normalizeDiscountCode(Object value) {
        String s = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s_]+", "");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("([A-Z]{3,8})-?(\\d{2,4})").matcher(s);
        if (!m.matches()) return "";
        return m.group(1) + "-" + m.group(2);
    }
    public static Object isValidDiscountCode(Object value) {
        return !text(normalizeDiscountCode(value)).isEmpty();
    }
    public static Object roomTemperatureLabel(Object celsius) {
        double v = num(celsius);
        if (v < -10 || v > 50) return "غير محسوبة";
        if (v < 16) return "باردة جداً";
        if (v < 20) return "باردة";
        if (v <= 26) return "مريحة";
        if (v <= 30) return "دافئة";
        return "حارة";
    }
    public static Object temperatureDiff(Object celsius) {
        return round1(num(celsius) - 23);
    }
    public static Object bookFairTotal(Object adults, Object children,
                                       Object adultPrice,
                                       Object childPrice) {
        return round2(Math.max(0, (int) num(adults))
                * Math.max(0, num(adultPrice))
                + Math.max(0, (int) num(children))
                * Math.max(0, num(childPrice)));
    }
    public static Object bookFairVisitors(Object adults,
                                          Object children) {
        return (long) (Math.max(0, (int) num(adults))
                + Math.max(0, (int) num(children)));
    }
    public static Object deskCleaningDone(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"دقائق", "minutes", "0"},
                        {"تم", "done", "false"}}))
            if (truthy(r.get("تم")))
                total += Math.max(0, num(r.get("دقائق")));
        return norm(total);
    }
    public static Object deskCleaningPercent(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"دقائق", "minutes", "0"}}))
            total += Math.max(0, num(r.get("دقائق")));
        return percent(num(deskCleaningDone(items)), total);
    }
    public static Object physiotherapyBalance(Object price,
                                              Object deposit) {
        return round2(Math.max(0, num(price) - num(deposit)));
    }
    public static Object physiotherapyDepositPercent(Object deposit,
                                                     Object price) {
        return percent(num(deposit), num(price));
    }
    public static Object carChecksOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "0"},
                        {"تم", "done", "false"}}))
            if (num(r.get("أيام_باقية")) < 0 && !truthy(r.get("تم")))
                count++;
        return count;
    }
    public static Object carNextCheck(Object items) {
        Integer best = null;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "0"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم"))) {
                int days = (int) num(r.get("أيام_باقية"));
                if (best == null || days < best) best = days;
            }
        return best == null ? 0L : (long) best;
    }
    public static Object hotelRoomTotal(Object nights,
                                        Object pricePerNight) {
        return round2(Math.max(0, (int) num(nights))
                * Math.max(0, num(pricePerNight)));
    }
    public static Object hotelGuestShare(Object nights,
                                         Object pricePerNight,
                                         Object guests) {
        if ((int) num(guests) <= 0) return 0L;
        return round2(num(hotelRoomTotal(nights, pricePerNight))
                / (int) num(guests));
    }
    private static long[] leftTotals(Object items, String totalField,
                                     String doneField,
                                     String enTotal, String enDone) {
        long total = 0, done = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{totalField, enTotal, "0"},
                        {doneField, enDone, "0"}})) {
            total += Math.max(0, (int) num(r.get(totalField)));
            done += Math.max(0, (int) num(r.get(doneField)));
        }
        return new long[]{total, done};
    }
    public static Object studyFilesLeft(Object items) {
        long[] t = leftTotals(items, "ملفات", "مصنفة",
                "files", "classified");
        return Math.max(0L, t[0] - t[1]);
    }
    public static Object studyFilesPercent(Object items) {
        long[] t = leftTotals(items, "ملفات", "مصنفة",
                "files", "classified");
        return percent(t[1], t[0]);
    }
    public static Object drawingSessionsLeft(Object total,
                                             Object attended) {
        return (long) Math.max(0,
                (int) num(total) - (int) num(attended));
    }
    public static Object drawingSessionPrice(Object totalPrice,
                                             Object totalSessions) {
        if ((int) num(totalSessions) <= 0) return 0L;
        return round2(Math.max(0, num(totalPrice))
                / (int) num(totalSessions));
    }
    public static Object workshopToolsMissing(Object items) {
        long[] t = leftTotals(items, "عدد", "سليم",
                "count", "sound");
        return Math.max(0L, t[0] - t[1]);
    }
    public static Object workshopSoundPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "سليم",
                "count", "sound");
        return percent(t[1], t[0]);
    }
    public static Object bikeRentalTotal(Object hours,
                                         Object pricePerHour,
                                         Object bikes) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(bikes)));
    }
    public static Object bikeRiderShare(Object hours,
                                        Object pricePerHour,
                                        Object bikes) {
        if ((int) num(bikes) <= 0) return 0L;
        return round2(num(bikeRentalTotal(hours, pricePerHour,
                bikes)) / (int) num(bikes));
    }
    public static Object artToolsMissing(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return Math.max(0L, t[0] - t[1]);
    }
    public static Object artToolsPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[0]);
    }
    public static Object restaurantTableMinimum(
            Object people, Object minimumPerPerson) {
        return round2(Math.max(0, (int) num(people))
                * Math.max(0, num(minimumPerPerson)));
    }
    public static Object restaurantTableBalance(
            Object people, Object minimumPerPerson, Object deposit) {
        return round2(Math.max(0,
                num(restaurantTableMinimum(people,
                        minimumPerPerson)) - num(deposit)));
    }
    public static Object drivingLessonsLeft(Object items) {
        long[] t = leftTotals(items, "حصص", "حضر",
                "lessons", "attended");
        return Math.max(0L, t[0] - t[1]);
    }
    public static Object drivingLessonsPercent(Object items) {
        long[] t = leftTotals(items, "حصص", "حضر",
                "lessons", "attended");
        return percent(t[1], t[0]);
    }
    public static Object chessMeetingsLeft(Object total,
                                           Object attended) {
        return (long) Math.max(0,
                (int) num(total) - (int) num(attended));
    }
    public static Object chessMeetingPrice(Object totalPrice,
                                           Object totalMeetings) {
        if ((int) num(totalMeetings) <= 0) return 0L;
        return round2(Math.max(0, num(totalPrice))
                / (int) num(totalMeetings));
    }
    public static Object familyPhotosLeft(Object items) {
        long[] t = leftTotals(items, "صور", "مرتبة",
                "photos", "sorted");
        return Math.max(0L, t[0] - t[1]);
    }
    public static Object familyPhotosPercent(Object items) {
        long[] t = leftTotals(items, "صور", "مرتبة",
                "photos", "sorted");
        return percent(t[1], t[0]);
    }
    public static Object androidAqComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_نقاط_مقارنة_زوجية",
            "رسم_أعمدة_أفقية_مرتبة",
            "رسم_أشرطة_نسبية_مكدسة",
            "رسم_هدف_فعلي_مدرج",
            "منتقي_ارتفاع_شريط_علوي",
            "منتقي_عرض_قائمة_جانبية",
            "منتقي_حجم_زر_عائم",
            "منتقي_نسبة_صورة_بطاقة",
            "حقل_كود_خصم_شكلي",
            "حقل_حرارة_غرفة_يدوي",
            "بطاقة_تذكرة_معرض_كتاب",
            "لوحة_تنظيف_مكتب_أسبوعي",
            "بطاقة_موعد_علاج_طبيعي",
            "لوحة_فحص_سيارة_شهري",
            "بطاقة_حجز_غرفة_فندق",
            "لوحة_تنظيم_ملفات_دراسية",
            "بطاقة_اشتراك_دورة_رسم",
            "لوحة_جرد_أدوات_ورشة",
            "بطاقة_تأجير_دراجة_هوائية",
            "لوحة_تجهيز_حقيبة_أدوات_رسم",
            "بطاقة_حجز_طاولة_مطعم",
            "لوحة_متابعة_دروس_قيادة",
            "بطاقة_اشتراك_نادي_شطرنج",
            "لوحة_ترتيب_صور_عائلية"};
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
    private static List<Map<String, Object>> validatePaired(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 2, 8,
                "رسم_نقاط_مقارنة_زوجية", new String[][]{
                {"بداية", "start", "0"}, {"نهاية", "end", "0"}})) {
            double start = num(r.get("بداية"));
            double end = num(r.get("نهاية"));
            if (start < 0 || end < 0)
                throw new RuntimeException(
                        "قيم النقاط الزوجية ماينفعش تكون سالبة");
            if (start == 0 && end == 0)
                throw new RuntimeException(
                        "عنصر النقاط الزوجية لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("بداية", norm(start));
            e.put("نهاية", norm(end));
            e.put("فرق", pairedDotsDiff(start, end));
            e.put("نسبة", pairedDotsPercent(start, end));
            e.put("اتجاه", pairedDotsDirection(start, end));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateRanked(
            Object value) {
        List<Map<String, Object>> rows = namedItems(value, 2, 12,
                "رسم_أعمدة_أفقية_مرتبة", new String[][]{
                {"قيمة", "value", "0"}});
        double total = 0, maximum = 0;
        for (Map<String, Object> r : rows) {
            double v = num(r.get("قيمة"));
            if (v < 0)
                throw new RuntimeException(
                        "قيمة العمود المرتب ماينفعش تكون سالبة");
            total += v;
            maximum = Math.max(maximum, v);
        }
        if (total <= 0)
            throw new RuntimeException(
                    "مجموع الأعمدة المرتبة لازم يكون موجباً");
        List<Map<String, Object>> ordered =
                new ArrayList<>(rows);
        Collections.sort(ordered, (a, b) -> Double.compare(
                num(b.get("قيمة")), num(a.get("قيمة"))));
        List<Map<String, Object>> out = new ArrayList<>();
        for (int i = 0; i < ordered.size(); i++) {
            Map<String, Object> r = ordered.get(i);
            double v = num(r.get("قيمة"));
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("قيمة", norm(v));
            e.put("رتبة", (long) (i + 1));
            e.put("حصة", rankedBarShare(v, total));
            e.put("نسبة_للأكبر", rankedToMaxPercent(v, maximum));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateStacked(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 2, 8,
                "رسم_أشرطة_نسبية_مكدسة", new String[][]{
                {"أول", "first", "0"}, {"ثاني", "second", "0"},
                {"ثالث", "third", "0"}})) {
            double a = num(r.get("أول"));
            double b = num(r.get("ثاني"));
            double c = num(r.get("ثالث"));
            if (a < 0 || b < 0 || c < 0)
                throw new RuntimeException(
                        "قيم الشريط النسبي ماينفعش تكون سالبة");
            double total = a + b + c;
            if (total <= 0)
                throw new RuntimeException(
                        "مجموع الشريط النسبي لازم يكون موجباً");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("أول", norm(a));
            e.put("ثاني", norm(b));
            e.put("ثالث", norm(c));
            e.put("مجموع", stackedBarTotal(a, b, c));
            e.put("حصة_أول", stackedBarShare(a, total));
            e.put("حصة_ثاني", stackedBarShare(b, total));
            e.put("حصة_ثالث", stackedBarShare(c, total));
            e.put("مهيمن", stackedBarDominant(a, b, c));
            e.put("هيمنة", stackedBarShare(
                    Math.max(a, Math.max(b, c)), total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateTarget(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 8,
                "رسم_هدف_فعلي_مدرج", new String[][]{
                {"فعلي", "actual", "0"},
                {"هدف", "target", "100"}})) {
            double actual = num(r.get("فعلي"));
            double target = num(r.get("هدف"));
            if (target <= 0)
                throw new RuntimeException(
                        "هدف الرسم المدرج لازم يكون موجباً");
            if (actual < 0)
                throw new RuntimeException(
                        "الفعلي في رسم الهدف ماينفعش يكون سالباً");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("فعلي", norm(actual));
            e.put("هدف", norm(target));
            e.put("نسبة", targetActualPercent(actual, target));
            e.put("باقي", targetActualLeft(actual, target));
            e.put("حالة", targetActualState(actual, target));
            e.put("تجاوز", round2(Math.max(0, actual - target)));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateDesk(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_تنظيف_مكتب_أسبوعي", new String[][]{
                {"دقائق", "minutes", "10"},
                {"تم", "done", "false"}})) {
            double minutes = num(r.get("دقائق"));
            if (minutes <= 0 || minutes > 90)
                throw new RuntimeException(
                        "دقائق مهمة تنظيف المكتب لازم 1..90");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("دقائق", norm(minutes));
            e.put("تم", truthy(r.get("تم")));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateCar(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 20,
                "لوحة_فحص_سيارة_شهري", new String[][]{
                {"أيام_باقية", "days_left", "30"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 365)
                throw new RuntimeException(
                        "أيام فحص السيارة لازم -365..365");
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
    private static List<Map<String, Object>> validateProgress(
            Object value, String label, String totalField,
            String doneField, String enTotal, String enDone,
            String defaultTotal, String message) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 30,
                label, new String[][]{
                {totalField, enTotal, defaultTotal},
                {doneField, enDone, "0"}})) {
            int total = (int) num(r.get(totalField));
            int done = (int) num(r.get(doneField));
            if (total <= 0 || done < 0 || done > total)
                throw new RuntimeException(message);
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put(totalField, (long) total);
            e.put(doneField, (long) done);
            e.put("باقي", (long) (total - done));
            e.put("نسبة", percent(done, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateStudyFiles(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_ملفات_دراسية",
                "ملفات", "مصنفة", "files", "classified", "20",
                "ملفات المجموعة لازم موجبة والمصنفة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateWorkshop(
            Object value) {
        return validateProgress(value, "لوحة_جرد_أدوات_ورشة",
                "عدد", "سليم", "count", "sound", "10",
                "عدد أدوات الورشة لازم موجب والسليم بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateArtBag(
            Object value) {
        return validateProgress(value,
                "لوحة_تجهيز_حقيبة_أدوات_رسم", "عدد", "جاهز",
                "count", "ready", "5",
                "عدد أدوات الرسم لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateDriving(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_دروس_قيادة",
                "حصص", "حضر", "lessons", "attended", "10",
                "حصص القيادة لازم موجبة والمحضورة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validatePhotos(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_صور_عائلية",
                "صور", "مرتبة", "photos", "sorted", "50",
                "صور المجموعة لازم موجبة والمرتبة بين صفر وعددها");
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

    public static Object pairedComparisonDots(ViewGroup parent,
                                              Object... args) {
        return chart(parent, args, "رسم_نقاط_مقارنة_زوجية",
                "apps", "نقاط مقارنة زوجية", 250,
                SahlWaveAQ::validatePaired,
                (canvas, c, w, h, rows) -> {
                    double max = 1;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max, Math.max(
                                num(r.get("بداية")),
                                num(r.get("نهاية"))));
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 58);
                    // مفتاح: بداية رملي / نهاية أخضر غابات
                    Paint startPaint = paint(0xFFB08968, 1);
                    startPaint.setStyle(Paint.Style.FILL);
                    Paint endPaint = paint(0xFF1F5C4D, 1);
                    endPaint.setStyle(Paint.Style.FILL);
                    canvas.drawCircle(left + dp(c, 6), dp(c, 12),
                            dp(c, 6), startPaint);
                    drawText(canvas, c, "بداية", left + dp(c, 16),
                            dp(c, 16), SahlUI.TEXT_DIM, false,
                            Paint.Align.LEFT);
                    canvas.drawCircle(left + dp(c, 66), dp(c, 12),
                            dp(c, 6), endPaint);
                    drawText(canvas, c, "نهاية", left + dp(c, 76),
                            dp(c, 16), SahlUI.TEXT_DIM, false,
                            Paint.Align.LEFT);
                    float slot = (h - dp(c, 34)) / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float cy = dp(c, 26) + slot * i + slot / 2f;
                        float x1 = left + (float) (num(r.get("بداية"))
                                / max * (right - left));
                        float x2 = left + (float) (num(r.get("نهاية"))
                                / max * (right - left));
                        Paint line = paint(
                                num(r.get("فرق")) >= 0
                                        ? 0xFF4E8A74 : 0xFF9C3B2E,
                                dp(c, 3));
                        canvas.drawLine(x1, cy, x2, cy, line);
                        canvas.drawCircle(x1, cy, dp(c, 7),
                                startPaint);
                        canvas.drawCircle(x2, cy, dp(c, 7),
                                endPaint);
                        drawText(canvas, c, text(r.get("اسم")),
                                dp(c, 6), cy + dp(c, 4), SahlUI.TEXT,
                                true, Paint.Align.LEFT);
                        drawText(canvas, c,
                                text(r.get("نسبة")) + "%",
                                w - dp(c, 6), cy + dp(c, 4),
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object pairedDotsValue(Object view) {
        return chartValue(view, "رسم_نقاط_مقارنة_زوجية",
                "قيمة_نقاط_زوجية");
    }
    public static Object updatePairedDots(Object view, Object data) {
        return chartUpdate(view, data, "رسم_نقاط_مقارنة_زوجية",
                "حدث_نقاط_زوجية", SahlWaveAQ::validatePaired);
    }
    public static Object pairedDotsWidest(Object view) {
        return chartMetric(view, "رسم_نقاط_مقارنة_زوجية",
                "أوسع_نقاط_زوجية", "فرق", true);
    }

    public static Object rankedHorizontalBars(ViewGroup parent,
                                              Object... args) {
        return chart(parent, args, "رسم_أعمدة_أفقية_مرتبة",
                "apps", "أعمدة أفقية مرتبة", 260,
                SahlWaveAQ::validateRanked,
                (canvas, c, w, h, rows) -> {
                    float labelW = dp(c, 84);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 52);
                    float slot = (h - dp(c, 16)) / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float cy = dp(c, 8) + slot * i + slot / 2f;
                        float len = (float) (num(r.get("نسبة_للأكبر"))
                                / 100.0 * (right - left));
                        Paint bar = paint(
                                PALETTE[i % PALETTE.length], 1);
                        bar.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left,
                                cy - dp(c, 9), left + Math.max(len,
                                        dp(c, 4)), cy + dp(c, 9)),
                                dp(c, 7), dp(c, 7), bar);
                        drawText(canvas, c,
                                text(r.get("رتبة")) + ". "
                                        + text(r.get("اسم")),
                                dp(c, 6), cy + dp(c, 4), SahlUI.TEXT,
                                true, Paint.Align.LEFT);
                        drawText(canvas, c,
                                text(r.get("حصة")) + "%",
                                w - dp(c, 6), cy + dp(c, 4),
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object rankedBarsValue(Object view) {
        return chartValue(view, "رسم_أعمدة_أفقية_مرتبة",
                "قيمة_أعمدة_مرتبة");
    }
    public static Object updateRankedBars(Object view, Object data) {
        return chartUpdate(view, data, "رسم_أعمدة_أفقية_مرتبة",
                "حدث_أعمدة_مرتبة", SahlWaveAQ::validateRanked);
    }
    public static Object rankedBarsTop(Object view) {
        return chartMetric(view, "رسم_أعمدة_أفقية_مرتبة",
                "أعلى_عمود_مرتب", "قيمة", false);
    }

    public static Object stackedPercentBars(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_أشرطة_نسبية_مكدسة",
                "apps", "أشرطة نسبية مكدسة", 250,
                SahlWaveAQ::validateStacked,
                (canvas, c, w, h, rows) -> {
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 10);
                    String[] keys = {"حصة_أول", "حصة_ثاني",
                            "حصة_ثالث"};
                    String[] labels = {"أول", "ثاني", "ثالث"};
                    for (int s = 0; s < 3; s++) {
                        Paint dot = paint(PALETTE[s], 1);
                        dot.setStyle(Paint.Style.FILL);
                        float x = left + s * dp(c, 64);
                        canvas.drawRect(x, dp(c, 6), x + dp(c, 14),
                                dp(c, 18), dot);
                        drawText(canvas, c, labels[s], x + dp(c, 18),
                                dp(c, 18), SahlUI.TEXT_DIM, false,
                                Paint.Align.LEFT);
                    }
                    float slot = (h - dp(c, 34)) / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float cy = dp(c, 26) + slot * i + slot / 2f;
                        float x = left;
                        for (int s = 0; s < 3; s++) {
                            float segW = (float) (num(r.get(keys[s]))
                                    / 100.0 * (right - left));
                            if (segW > 0) {
                                Paint seg = paint(PALETTE[s], 1);
                                seg.setStyle(Paint.Style.FILL);
                                canvas.drawRoundRect(new RectF(x,
                                        cy - dp(c, 10), x + segW,
                                        cy + dp(c, 10)),
                                        dp(c, 5), dp(c, 5), seg);
                                if (segW > dp(c, 34))
                                    drawText(canvas, c,
                                            text(r.get(keys[s]))
                                                    + "%",
                                            x + segW / 2f,
                                            cy + dp(c, 4),
                                            0xFFFFFFFF, true,
                                            Paint.Align.CENTER);
                            }
                            x += segW;
                        }
                        drawText(canvas, c, text(r.get("اسم")),
                                dp(c, 6), cy + dp(c, 4), SahlUI.TEXT,
                                true, Paint.Align.LEFT);
                    }
                });
    }
    public static Object stackedBarsValue(Object view) {
        return chartValue(view, "رسم_أشرطة_نسبية_مكدسة",
                "قيمة_أشرطة_نسبية");
    }
    public static Object updateStackedBars(Object view, Object data) {
        return chartUpdate(view, data, "رسم_أشرطة_نسبية_مكدسة",
                "حدث_أشرطة_نسبية", SahlWaveAQ::validateStacked);
    }
    public static Object stackedBarsTop(Object view) {
        return chartMetric(view, "رسم_أشرطة_نسبية_مكدسة",
                "أكبر_شريط_نسبي", "مجموع", false);
    }

    public static Object gradedTargetActual(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_هدف_فعلي_مدرج",
                "apps", "هدف فعلي مدرج", 250,
                SahlWaveAQ::validateTarget,
                (canvas, c, w, h, rows) -> {
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 58);
                    float slot = (h - dp(c, 16)) / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float cy = dp(c, 8) + slot * i + slot / 2f;
                        // خلفية مدرجة: 0-60 / 60-80 / 80-100
                        float[] bounds = {0f, 0.6f, 0.8f, 1f};
                        int[] shades = {0xFFE8E2D6, 0xFFDCE8DF,
                                0xFFCBE0D4};
                        for (int s = 0; s < 3; s++) {
                            Paint bgPaint = paint(shades[s], 1);
                            bgPaint.setStyle(Paint.Style.FILL);
                            canvas.drawRect(
                                    left + bounds[s] * (right - left),
                                    cy - dp(c, 11),
                                    left + bounds[s + 1]
                                            * (right - left),
                                    cy + dp(c, 11), bgPaint);
                        }
                        float frac = (float) Math.min(1,
                                num(r.get("نسبة")) / 100.0);
                        Paint bar = paint(
                                PALETTE[i % PALETTE.length], 1);
                        bar.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left,
                                cy - dp(c, 6),
                                left + Math.max(frac * (right - left),
                                        dp(c, 4)), cy + dp(c, 6)),
                                dp(c, 5), dp(c, 5), bar);
                        // علامة الهدف عند 100%
                        Paint tick = paint(0xFF1F5C4D, dp(c, 3));
                        canvas.drawLine(right, cy - dp(c, 14),
                                right, cy + dp(c, 14), tick);
                        drawText(canvas, c, text(r.get("اسم")),
                                dp(c, 6), cy + dp(c, 4), SahlUI.TEXT,
                                true, Paint.Align.LEFT);
                        drawText(canvas, c,
                                text(r.get("نسبة")) + "%",
                                w - dp(c, 6), cy + dp(c, 4),
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object targetActualValue(Object view) {
        return chartValue(view, "رسم_هدف_فعلي_مدرج",
                "قيمة_هدف_فعلي");
    }
    public static Object updateTargetActual(Object view, Object data) {
        return chartUpdate(view, data, "رسم_هدف_فعلي_مدرج",
                "حدث_هدف_فعلي", SahlWaveAQ::validateTarget);
    }
    public static Object targetActualClosest(Object view) {
        return chartMetric(view, "رسم_هدف_فعلي_مدرج",
                "أقرب_هدف_فعلي", "نسبة", false);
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
    public static Object topBarHeightPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_ارتفاع_شريط_علوي",
                "menu", TOP_BAR_HEIGHTS);
    }
    public static Object topBarValue(Object view) {
        return optionValue(view, "منتقي_ارتفاع_شريط_علوي",
                "قيمة_ارتفاع_شريط");
    }
    public static Object setTopBar(Object view, Object value) {
        return setOption(view, "منتقي_ارتفاع_شريط_علوي",
                "عين_ارتفاع_شريط", TOP_BAR_HEIGHTS, value);
    }
    public static Object topBarDpOf(Object view) {
        return topBarHeightDp(topBarValue(view));
    }
    public static Object sideDrawerWidthPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_عرض_قائمة_جانبية",
                "menu", SIDE_DRAWER_WIDTHS);
    }
    public static Object sideDrawerValue(Object view) {
        return optionValue(view, "منتقي_عرض_قائمة_جانبية",
                "قيمة_عرض_قائمة_جانبية");
    }
    public static Object setSideDrawer(Object view, Object value) {
        return setOption(view, "منتقي_عرض_قائمة_جانبية",
                "عين_عرض_قائمة_جانبية", SIDE_DRAWER_WIDTHS, value);
    }
    public static Object sideDrawerDpOf(Object view) {
        return sideDrawerWidthDp(sideDrawerValue(view));
    }
    public static Object fabSizePicker(ViewGroup parent,
                                       Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_زر_عائم",
                "touch_app", FAB_SIZES);
    }
    public static Object fabSizeValue(Object view) {
        return optionValue(view, "منتقي_حجم_زر_عائم",
                "قيمة_حجم_زر_عائم");
    }
    public static Object setFabSize(Object view, Object value) {
        return setOption(view, "منتقي_حجم_زر_عائم",
                "عين_حجم_زر_عائم", FAB_SIZES, value);
    }
    public static Object fabSizeDpOf(Object view) {
        return fabSizeDp(fabSizeValue(view));
    }
    public static Object imageRatioPicker(ViewGroup parent,
                                          Object... args) {
        return optionPicker(parent, args, "منتقي_نسبة_صورة_بطاقة",
                "apps", IMAGE_RATIOS);
    }
    public static Object imageRatioValue(Object view) {
        return optionValue(view, "منتقي_نسبة_صورة_بطاقة",
                "قيمة_نسبة_صورة");
    }
    public static Object setImageRatio(Object view, Object value) {
        return setOption(view, "منتقي_نسبة_صورة_بطاقة",
                "عين_نسبة_صورة", IMAGE_RATIOS, value);
    }
    public static Object imageRatioOf(Object view) {
        return imageRatioPercent(imageRatioValue(view));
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
    public static Object formalDiscountCodeInput(ViewGroup parent,
                                                 Object... args) {
        String kind = "حقل_كود_خصم_شكلي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeDiscountCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "كود الخصم لازم بصيغة SALE-2026");
        LinearLayout box = card(parent, false, kind, "star", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c, value, "SALE-2026",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        LinearLayout content = content(m);
        content.addView(input, SahlUI.lp(content, 4));
        TextView status = label(c, value.isEmpty()
                ? "تنسيق شكلي بس، مش تحقق من متجر ولا نسبة خصم"
                : "صيغة صحيحة: " + value, 13f, SahlUI.TEXT_DIM,
                false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            String v = text(m.get("value"));
            if (!input.getText().toString().equals(v))
                input.setText(v);
            status.setText(v.isEmpty()
                    ? "تنسيق شكلي بس، مش تحقق من متجر ولا نسبة خصم"
                    : "صيغة صحيحة: " + v);
        });
        actionButton(content, "تأكيد الكود", true, () -> {
            String typed = input.getText().toString().trim();
            String normalized = typed.isEmpty() ? ""
                    : text(normalizeDiscountCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم SALE-2026");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object discountCodeValue(Object view) {
        return handle(view, "حقل_كود_خصم_شكلي",
                "قيمة_كود_خصم").get("value");
    }
    public static Object setDiscountCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_كود_خصم_شكلي",
                "عين_كود_خصم");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeDiscountCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "كود الخصم لازم بصيغة SALE-2026");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object discountCodeValid(Object view) {
        return isValidDiscountCode(discountCodeValue(view));
    }
    private static Object parseTemperature(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("-?\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "حرارة الغرفة لازم رقماً بين -10 و50");
        double v = num(value);
        if (v < -10 || v > 50)
            throw new RuntimeException(
                    "حرارة الغرفة اليدوية لازم -10..50");
        return norm(v);
    }
    private static Map<String, Object> temperatureDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("فرق", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", roomTemperatureLabel(v));
            out.put("فرق", temperatureDiff(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object manualRoomTemperatureInput(
            ViewGroup parent, Object... args) {
        String kind = "حقل_حرارة_غرفة_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseTemperature(rest[1]) : null;
        LinearLayout box = card(parent, false, kind, "home", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c,
                value == null ? "" : text(value), "23",
                InputType.TYPE_CLASS_NUMBER
                        | InputType.TYPE_NUMBER_FLAG_DECIMAL
                        | InputType.TYPE_NUMBER_FLAG_SIGNED);
        LinearLayout content = content(m);
        content.addView(input, SahlUI.lp(content, 4));
        TextView status = label(c, "", 13f, SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        Runnable refresh = () -> {
            Map<String, Object> d = temperatureDict(m.get("value"));
            status.setText(text(d.get("وصف"))
                    + " — وصف يدوي، مش قياس حساس");
        };
        m.put("__redraw", refresh);
        refresh.run();
        actionButton(content, "تأكيد الحرارة", true, () -> {
            try {
                Object parsed = parseTemperature(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    refresh.run();
                    fire(m, temperatureDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object roomTemperatureValue(Object view) {
        return temperatureDict(handle(view, "حقل_حرارة_غرفة_يدوي",
                "قيمة_حرارة_غرفة").get("value"));
    }
    public static Object setRoomTemperature(Object view,
                                            Object value) {
        Map<String, Object> m = handle(view,
                "حقل_حرارة_غرفة_يدوي", "عين_حرارة_غرفة");
        Object parsed = parseTemperature(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, temperatureDict(parsed));
        }
        return temperatureDict(parsed);
    }
    public static Object roomTemperatureLabelOf(Object view) {
        return temperatureDict(handle(view, "حقل_حرارة_غرفة_يدوي",
                "وصف_حرارة_غرفة_حقل").get("value")).get("وصف");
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
    private static Object boardAdd(Object view, Object itemName,
                                   Object[] rest, String kind,
                                   String name, String field,
                                   String capField,
                                   Validator validator) {
        Map<String, Object> m = handle(view, kind, name);
        Map<String, Object> item = boardItem(m, itemName, name);
        int amount = rest.length > 0 ? (int) num(rest[0]) : 1;
        if (amount <= 0)
            throw new RuntimeException(name + " الكمية لازم موجبة");
        item.put(field, (long) Math.min(
                (int) num(item.get(capField)),
                (int) num(item.get(field)) + amount));
        m.put("value", validator.validate(chartRows(m)));
        redraw(m);
        fire(m, copyMaps(chartRows(m)));
        return copyMaps(chartRows(m));
    }

    public static Object weeklyDeskCleaningBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيف_مكتب_أسبوعي",
                "edit", "تنظيف مكتب أسبوعي",
                SahlWaveAQ::validateDesk,
                items -> "منجز: " + text(deskCleaningDone(items))
                        + " دقيقة — "
                        + text(deskCleaningPercent(items)) + "%",
                item -> text(item.get("دقائق")) + " دقيقة"
                        + (truthy(item.get("تم")) ? " — تم" : ""),
                "بدّل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object deskCleaningValue(Object view) {
        return boardValue(view, "لوحة_تنظيف_مكتب_أسبوعي",
                "قيمة_تنظيف_مكتب");
    }
    public static Object toggleDeskCleaningDone(Object view,
                                                Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_تنظيف_مكتب_أسبوعي", "بدل_تم_تنظيف_مكتب",
                SahlWaveAQ::validateDesk);
    }
    public static Object deskCleaningMinutesOf(Object view) {
        return deskCleaningDone(chartRows(handle(view,
                "لوحة_تنظيف_مكتب_أسبوعي",
                "دقائق_تنظيف_مكتب_لوحة")));
    }

    public static Object monthlyCarCheckBoard(ViewGroup parent,
                                              Object... args) {
        return board(parent, args, "لوحة_فحص_سيارة_شهري",
                "build", "فحص سيارة شهري",
                SahlWaveAQ::validateCar,
                items -> "متأخرة: " + text(carChecksOverdue(items))
                        + " — الأقرب بعد "
                        + text(carNextCheck(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدّل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object carCheckValue(Object view) {
        return boardValue(view, "لوحة_فحص_سيارة_شهري",
                "قيمة_فحص_سيارة");
    }
    public static Object toggleCarCheckDone(Object view,
                                            Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_فحص_سيارة_شهري", "بدل_تم_فحص_سيارة",
                SahlWaveAQ::validateCar);
    }
    public static Object carOverdueOf(Object view) {
        return carChecksOverdue(chartRows(handle(view,
                "لوحة_فحص_سيارة_شهري",
                "متأخرات_فحص_سيارة_لوحة")));
    }

    public static Object studyFilesBoard(ViewGroup parent,
                                         Object... args) {
        return board(parent, args, "لوحة_تنظيم_ملفات_دراسية",
                "apps", "تنظيم ملفات دراسية",
                SahlWaveAQ::validateStudyFiles,
                items -> "باقي: " + text(studyFilesLeft(items))
                        + " ملف — مصنف "
                        + text(studyFilesPercent(items)) + "%",
                item -> text(item.get("مصنفة")) + "/"
                        + text(item.get("ملفات")),
                "صنّف ملف",
                item -> item.put("مصنفة", (long) Math.min(
                        (int) num(item.get("ملفات")),
                        (int) num(item.get("مصنفة")) + 1)));
    }
    public static Object studyFilesValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_ملفات_دراسية",
                "قيمة_ملفات_دراسية");
    }
    public static Object classifyStudyFile(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_ملفات_دراسية", "صنف_ملف_دراسي",
                "مصنفة", "ملفات", SahlWaveAQ::validateStudyFiles);
    }
    public static Object studyFilesLeftOf(Object view) {
        return studyFilesLeft(chartRows(handle(view,
                "لوحة_تنظيم_ملفات_دراسية",
                "باقي_ملفات_دراسية_لوحة")));
    }

    public static Object workshopInventoryBoard(ViewGroup parent,
                                                Object... args) {
        return board(parent, args, "لوحة_جرد_أدوات_ورشة",
                "build", "جرد أدوات ورشة",
                SahlWaveAQ::validateWorkshop,
                items -> "ناقص: "
                        + text(workshopToolsMissing(items))
                        + " أداة — سليم "
                        + text(workshopSoundPercent(items)) + "%",
                item -> text(item.get("سليم")) + "/"
                        + text(item.get("عدد")),
                "زود سليمة",
                item -> item.put("سليم", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("سليم")) + 1)));
    }
    public static Object workshopValue(Object view) {
        return boardValue(view, "لوحة_جرد_أدوات_ورشة",
                "قيمة_جرد_ورشة");
    }
    public static Object addSoundTools(Object view, Object itemName,
                                       Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_أدوات_ورشة", "زود_أدوات_سليمة",
                "سليم", "عدد", SahlWaveAQ::validateWorkshop);
    }
    public static Object workshopMissingOf(Object view) {
        return workshopToolsMissing(chartRows(handle(view,
                "لوحة_جرد_أدوات_ورشة", "ناقص_أدوات_ورشة_لوحة")));
    }

    public static Object artToolsBagBoard(ViewGroup parent,
                                          Object... args) {
        return board(parent, args, "لوحة_تجهيز_حقيبة_أدوات_رسم",
                "palette", "تجهيز حقيبة أدوات رسم",
                SahlWaveAQ::validateArtBag,
                items -> "ناقص: " + text(artToolsMissing(items))
                        + " أداة — جاهز "
                        + text(artToolsPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/"
                        + text(item.get("عدد")),
                "جهّز أداة",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object artBagValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_حقيبة_أدوات_رسم",
                "قيمة_حقيبة_أدوات_رسم");
    }
    public static Object prepareArtTool(Object view,
                                        Object itemName,
                                        Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_حقيبة_أدوات_رسم", "جهز_أداة_رسم",
                "جاهز", "عدد", SahlWaveAQ::validateArtBag);
    }
    public static Object artMissingOf(Object view) {
        return artToolsMissing(chartRows(handle(view,
                "لوحة_تجهيز_حقيبة_أدوات_رسم",
                "ناقص_أدوات_رسم_لوحة")));
    }

    public static Object drivingLessonsBoard(ViewGroup parent,
                                             Object... args) {
        return board(parent, args, "لوحة_متابعة_دروس_قيادة",
                "bolt", "متابعة دروس قيادة",
                SahlWaveAQ::validateDriving,
                items -> "باقي: " + text(drivingLessonsLeft(items))
                        + " حصة — حضر "
                        + text(drivingLessonsPercent(items)) + "%",
                item -> text(item.get("حضر")) + "/"
                        + text(item.get("حصص")),
                "احضر حصة",
                item -> item.put("حضر", (long) Math.min(
                        (int) num(item.get("حصص")),
                        (int) num(item.get("حضر")) + 1)));
    }
    public static Object drivingLessonsValue(Object view) {
        return boardValue(view, "لوحة_متابعة_دروس_قيادة",
                "قيمة_دروس_قيادة");
    }
    public static Object attendDrivingLesson(Object view,
                                             Object itemName,
                                             Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_دروس_قيادة", "احضر_حصة_قيادة",
                "حضر", "حصص", SahlWaveAQ::validateDriving);
    }
    public static Object drivingLeftOf(Object view) {
        return drivingLessonsLeft(chartRows(handle(view,
                "لوحة_متابعة_دروس_قيادة", "باقي_حصص_قيادة_لوحة")));
    }

    public static Object familyPhotosBoard(ViewGroup parent,
                                           Object... args) {
        return board(parent, args, "لوحة_ترتيب_صور_عائلية",
                "favorite", "ترتيب صور عائلية",
                SahlWaveAQ::validatePhotos,
                items -> "باقي: " + text(familyPhotosLeft(items))
                        + " صورة — مرتب "
                        + text(familyPhotosPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/"
                        + text(item.get("صور")),
                "رتّب صورة",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("صور")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object familyPhotosValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_صور_عائلية",
                "قيمة_صور_عائلية");
    }
    public static Object sortFamilyPhotos(Object view,
                                          Object itemName,
                                          Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_صور_عائلية", "رتب_صور_عائلية",
                "مرتبة", "صور", SahlWaveAQ::validatePhotos);
    }
    public static Object photosLeftOf(Object view) {
        return familyPhotosLeft(chartRows(handle(view,
                "لوحة_ترتيب_صور_عائلية", "باقي_صور_عائلية_لوحة")));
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
            case "بطاقة_تذكرة_معرض_كتاب":
                if (num(s.get("كبار")) < 0
                        || num(s.get("أطفال")) < 0
                        || num(s.get("كبار"))
                                + num(s.get("أطفال")) <= 0)
                    throw new RuntimeException(
                            "تذاكر معرض الكتاب لازم زائر واحد على الأقل");
                if (num(s.get("سعر_كبير")) < 0
                        || num(s.get("سعر_طفل")) < 0)
                    throw new RuntimeException(
                            "أسعار تذاكر معرض الكتاب ماينفعش سالبة");
                break;
            case "بطاقة_موعد_علاج_طبيعي":
                if (num(s.get("دقائق")) < 10
                        || num(s.get("دقائق")) > 180)
                    throw new RuntimeException(
                            "مدة جلسة العلاج الطبيعي لازم 10..180 دقيقة");
                if (num(s.get("سعر")) < 0
                        || num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(s.get("سعر")))
                    throw new RuntimeException(
                            "عربون العلاج الطبيعي لازم بين صفر والسعر");
                break;
            case "بطاقة_حجز_غرفة_فندق":
                if (num(s.get("ليالي")) < 1
                        || num(s.get("ليالي")) > 60)
                    throw new RuntimeException(
                            "ليالي غرفة الفندق لازم 1..60");
                if (num(s.get("سعر_ليلة")) < 0)
                    throw new RuntimeException(
                            "سعر ليلة الفندق ماينفعش سالباً");
                if (num(s.get("ضيوف")) < 1
                        || num(s.get("ضيوف")) > 20)
                    throw new RuntimeException(
                            "ضيوف غرفة الفندق لازم 1..20");
                break;
            case "بطاقة_اشتراك_دورة_رسم":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "حصص دورة الرسم لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("حصص")))
                    throw new RuntimeException(
                            "حصص دورة الرسم المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دورة الرسم ماينفعش سالباً");
                break;
            case "بطاقة_تأجير_دراجة_هوائية":
                if (num(s.get("ساعات")) <= 0
                        || num(s.get("ساعات")) > 12)
                    throw new RuntimeException(
                            "ساعات تأجير الدراجة لازم أكبر من صفر ولحد 12");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("دراجات")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة الدراجة وعددها لازم موجبين");
                break;
            case "بطاقة_حجز_طاولة_مطعم":
                if (num(s.get("أفراد")) < 1
                        || num(s.get("أفراد")) > 30)
                    throw new RuntimeException(
                            "أفراد طاولة المطعم لازم 1..30");
                if (num(s.get("حد_أدنى_للفرد")) < 0
                        || num(s.get("عربون")) < 0)
                    throw new RuntimeException(
                            "حد طاولة المطعم وعربونها ماينفعش سالبين");
                break;
            case "بطاقة_اشتراك_نادي_شطرنج":
                if (num(s.get("لقاءات")) <= 0)
                    throw new RuntimeException(
                            "لقاءات نادي الشطرنج لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("لقاءات")))
                    throw new RuntimeException(
                            "لقاءات نادي الشطرنج المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر نادي الشطرنج ماينفعش سالباً");
                break;
            default:
                break;
        }
    }
    private static Object card(ViewGroup parent, Object[] args,
                               String kind, String iconName,
                               String[] fields, Object[] defaults,
                               CardValue valueFn, CardLines linesFn,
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

    private static Map<String, Object> bookFairValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("كبار", (long) (int) num(s.get("كبار")));
        out.put("أطفال", (long) (int) num(s.get("أطفال")));
        out.put("زوار", bookFairVisitors(s.get("كبار"),
                s.get("أطفال")));
        out.put("إجمالي", bookFairTotal(s.get("كبار"),
                s.get("أطفال"), s.get("سعر_كبير"),
                s.get("سعر_طفل")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object bookFairTicketCard(ViewGroup parent,
                                            Object... args) {
        return card(parent, args, "بطاقة_تذكرة_معرض_كتاب",
                "star",
                new String[]{"كبار", "أطفال", "سعر_كبير",
                        "سعر_طفل", "جاهز"},
                new Object[]{1L, 0L, 0L, 0L, false},
                SahlWaveAQ::bookFairValueOf,
                (s, v) -> new String[]{
                    text(v.get("كبار")) + " كبار و"
                            + text(v.get("أطفال")) + " أطفال",
                    "الإجمالي " + text(v.get("إجمالي")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز للمعرض"
                            : "لسه مش جاهز"},
                null, "بدّل جاهزية المعرض",
                toggleField("جاهز"), true);
    }
    public static Object bookFairValue(Object view) {
        return bookFairValueOf(cardState(handle(view,
                "بطاقة_تذكرة_معرض_كتاب", "قيمة_تذكرة_معرض")));
    }
    public static Object toggleBookFairReady(Object view) {
        return cardAct(view, "بطاقة_تذكرة_معرض_كتاب",
                "بدل_جاهزية_معرض", SahlWaveAQ::bookFairValueOf,
                toggleField("جاهز"), true);
    }
    public static Object bookFairTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_تذكرة_معرض_كتاب", "إجمالي_معرض_بطاقة"));
        return bookFairTotal(s.get("كبار"), s.get("أطفال"),
                s.get("سعر_كبير"), s.get("سعر_طفل"));
    }

    private static Map<String, Object> physiotherapyValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("خدمة", text(s.get("خدمة")));
        out.put("سعر", norm(num(s.get("سعر"))));
        out.put("دقائق", (long) (int) num(s.get("دقائق")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", physiotherapyBalance(s.get("سعر"),
                s.get("عربون")));
        out.put("نسبة_عربون", physiotherapyDepositPercent(
                s.get("عربون"), s.get("سعر")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object physiotherapyAppointmentCard(
            ViewGroup parent, Object... args) {
        return card(parent, args, "بطاقة_موعد_علاج_طبيعي",
                "favorite",
                new String[]{"خدمة", "سعر", "دقائق", "عربون",
                        "مؤكد"},
                new Object[]{"جلسة متابعة", 0L, 45L, 0L, false},
                SahlWaveAQ::physiotherapyValueOf,
                (s, v) -> new String[]{
                    text(v.get("خدمة")) + " — "
                            + text(v.get("دقائق")) + " دقيقة",
                    "السعر " + text(v.get("سعر")) + " ج.م — باقي "
                            + text(v.get("باقي")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "الموعد مؤكد"
                            : "الموعد لسه مش مؤكد"},
                "نسبة_عربون", "بدّل تأكيد الموعد",
                toggleField("مؤكد"), true);
    }
    public static Object physiotherapyValue(Object view) {
        return physiotherapyValueOf(cardState(handle(view,
                "بطاقة_موعد_علاج_طبيعي", "قيمة_موعد_علاج")));
    }
    public static Object togglePhysiotherapyConfirm(Object view) {
        return cardAct(view, "بطاقة_موعد_علاج_طبيعي",
                "بدل_تأكيد_علاج", SahlWaveAQ::physiotherapyValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object physiotherapyBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_موعد_علاج_طبيعي", "باقي_علاج_بطاقة"));
        return physiotherapyBalance(s.get("سعر"), s.get("عربون"));
    }

    private static Map<String, Object> hotelValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ليالي", (long) (int) num(s.get("ليالي")));
        out.put("ضيوف", (long) (int) num(s.get("ضيوف")));
        out.put("إجمالي", hotelRoomTotal(s.get("ليالي"),
                s.get("سعر_ليلة")));
        out.put("نصيب_ضيف", hotelGuestShare(s.get("ليالي"),
                s.get("سعر_ليلة"), s.get("ضيوف")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object hotelRoomCard(ViewGroup parent,
                                       Object... args) {
        return card(parent, args, "بطاقة_حجز_غرفة_فندق",
                "home",
                new String[]{"ليالي", "سعر_ليلة", "ضيوف", "مؤكد"},
                new Object[]{1L, 0L, 2L, false},
                SahlWaveAQ::hotelValueOf,
                (s, v) -> new String[]{
                    text(v.get("ليالي")) + " ليلة — "
                            + text(v.get("ضيوف")) + " ضيوف",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الضيف "
                            + text(v.get("نصيب_ضيف")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "الحجز مؤكد"
                            : "الحجز لسه مش مؤكد"},
                null, "بدّل تأكيد الفندق",
                toggleField("مؤكد"), true);
    }
    public static Object hotelRoomValue(Object view) {
        return hotelValueOf(cardState(handle(view,
                "بطاقة_حجز_غرفة_فندق", "قيمة_غرفة_فندق")));
    }
    public static Object toggleHotelConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_غرفة_فندق",
                "بدل_تأكيد_فندق", SahlWaveAQ::hotelValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object hotelTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_غرفة_فندق", "إجمالي_فندق_بطاقة"));
        return hotelRoomTotal(s.get("ليالي"), s.get("سعر_ليلة"));
    }

    private static Map<String, Object> drawingValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", drawingSessionsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_حصة", drawingSessionPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object drawingCourseCard(ViewGroup parent,
                                           Object... args) {
        return card(parent, args, "بطاقة_اشتراك_دورة_رسم",
                "palette",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{12L, 0L, 0L},
                SahlWaveAQ::drawingValueOf,
                (s, v) -> new String[]{
                    "حضرت " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " حصة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_حصة")) + " ج.م"},
                "نسبة", "سجل حضور حصة رسم",
                incrementField("حضر", "حصص"), false);
    }
    public static Object drawingCourseValue(Object view) {
        return drawingValueOf(cardState(handle(view,
                "بطاقة_اشتراك_دورة_رسم", "قيمة_دورة_رسم")));
    }
    public static Object attendDrawingSession(Object view) {
        return cardAct(view, "بطاقة_اشتراك_دورة_رسم",
                "احضر_حصة_رسم", SahlWaveAQ::drawingValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object drawingLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_اشتراك_دورة_رسم", "باقي_حصص_رسم_بطاقة"));
        return drawingSessionsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> bikeValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", norm(num(s.get("ساعات"))));
        out.put("دراجات", (long) (int) num(s.get("دراجات")));
        out.put("إجمالي", bikeRentalTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("دراجات")));
        out.put("نصيب_دراجة", bikeRiderShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("دراجات")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object bikeRentalCard(ViewGroup parent,
                                        Object... args) {
        return card(parent, args, "بطاقة_تأجير_دراجة_هوائية",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "دراجات",
                        "جاهز"},
                new Object[]{1L, 0L, 1L, false},
                SahlWaveAQ::bikeValueOf,
                (s, v) -> new String[]{
                    text(v.get("ساعات")) + " ساعة — "
                            + text(v.get("دراجات")) + " دراجة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الدراجة "
                            + text(v.get("نصيب_دراجة")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز للانطلاق"
                            : "لسه مش جاهز"},
                null, "بدّل جاهزية الدراجة",
                toggleField("جاهز"), true);
    }
    public static Object bikeValue(Object view) {
        return bikeValueOf(cardState(handle(view,
                "بطاقة_تأجير_دراجة_هوائية", "قيمة_دراجة_هوائية")));
    }
    public static Object toggleBikeReady(Object view) {
        return cardAct(view, "بطاقة_تأجير_دراجة_هوائية",
                "بدل_جاهزية_دراجة", SahlWaveAQ::bikeValueOf,
                toggleField("جاهز"), true);
    }
    public static Object bikeTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_تأجير_دراجة_هوائية", "إجمالي_دراجة_بطاقة"));
        return bikeRentalTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("دراجات"));
    }

    private static Map<String, Object> tableValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("أفراد", (long) (int) num(s.get("أفراد")));
        out.put("حد_أدنى", restaurantTableMinimum(s.get("أفراد"),
                s.get("حد_أدنى_للفرد")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", restaurantTableBalance(s.get("أفراد"),
                s.get("حد_أدنى_للفرد"), s.get("عربون")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object restaurantTableCard(ViewGroup parent,
                                             Object... args) {
        return card(parent, args, "بطاقة_حجز_طاولة_مطعم",
                "favorite",
                new String[]{"أفراد", "حد_أدنى_للفرد", "عربون",
                        "مؤكد"},
                new Object[]{2L, 0L, 0L, false},
                SahlWaveAQ::tableValueOf,
                (s, v) -> new String[]{
                    text(v.get("أفراد")) + " أفراد — حد أدنى "
                            + text(v.get("حد_أدنى")) + " ج.م",
                    "العربون " + text(v.get("عربون"))
                            + " ج.م — باقي للحد "
                            + text(v.get("باقي")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "الحجز مؤكد"
                            : "الحجز لسه مش مؤكد"},
                null, "بدّل تأكيد الطاولة",
                toggleField("مؤكد"), true);
    }
    public static Object restaurantTableValue(Object view) {
        return tableValueOf(cardState(handle(view,
                "بطاقة_حجز_طاولة_مطعم", "قيمة_طاولة_مطعم")));
    }
    public static Object toggleTableConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_طاولة_مطعم",
                "بدل_تأكيد_طاولة", SahlWaveAQ::tableValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object tableBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_طاولة_مطعم", "باقي_طاولة_مطعم_بطاقة"));
        return restaurantTableBalance(s.get("أفراد"),
                s.get("حد_أدنى_للفرد"), s.get("عربون"));
    }

    private static Map<String, Object> chessValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("لقاءات", (long) (int) num(s.get("لقاءات")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", chessMeetingsLeft(s.get("لقاءات"),
                s.get("حضر")));
        out.put("سعر_لقاء", chessMeetingPrice(s.get("سعر"),
                s.get("لقاءات")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("لقاءات"))));
        return out;
    }
    public static Object chessClubCard(ViewGroup parent,
                                       Object... args) {
        return card(parent, args, "بطاقة_اشتراك_نادي_شطرنج",
                "apps",
                new String[]{"لقاءات", "حضر", "سعر"},
                new Object[]{12L, 0L, 0L},
                SahlWaveAQ::chessValueOf,
                (s, v) -> new String[]{
                    "حضرت " + text(v.get("حضر")) + " من "
                            + text(v.get("لقاءات")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " لقاء — سعر اللقاء "
                            + text(v.get("سعر_لقاء")) + " ج.م"},
                "نسبة", "سجل حضور لقاء شطرنج",
                incrementField("حضر", "لقاءات"), false);
    }
    public static Object chessClubValue(Object view) {
        return chessValueOf(cardState(handle(view,
                "بطاقة_اشتراك_نادي_شطرنج", "قيمة_نادي_شطرنج")));
    }
    public static Object attendChessMeeting(Object view) {
        return cardAct(view, "بطاقة_اشتراك_نادي_شطرنج",
                "احضر_لقاء_شطرنج", SahlWaveAQ::chessValueOf,
                incrementField("حضر", "لقاءات"), false);
    }
    public static Object chessLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_اشتراك_نادي_شطرنج", "لقاءات_شطرنج_بطاقة"));
        return chessMeetingsLeft(s.get("لقاءات"), s.get("حضر"));
    }
}
