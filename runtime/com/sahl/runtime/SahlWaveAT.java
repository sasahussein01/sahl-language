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
 * موجة AT — أندرويد وتصميم: تذبذب حول متوسط ونطاق قيم
 * حالي ومسار ترتيب تنافسي وفجوة عرض وطلب (Canvas)،
 * منتقيات سماكة حدود وحجم أيقونة قائمة وعرض حوار
 * وارتفاع صف قائمة، حقلا رقم مقعد شكلي ووزن حقيبة
 * يدوي، وبطاقات ولوحات زجاجية (يوغا/شنطة سفر/كاميرا/
 * خزانة/خط عربي/مطبخ/مسبح/تمارين/خزف/كتب رف/رحلة
 * نيلية/تخييم/تنس/صيانة أجهزة). نفس دلالات
 * wave_at_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش اشتراك ولا
 * تأجير ولا حجز ولا خدمة حقيقية؛ المنتقيات قيم معلنة،
 * ورقم المقعد تنسيق شكلي مش حجز، ووزن الحقيبة يدوي
 * وحد 23 كجم معلن للمقارنة مش ميزان ولا قاعدة شركة؛
 * الزجاج تدرج شفاف بلمعة وحدود، والضبابية الحقيقية
 * في زجاج_سائل على API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveAT {
    private SahlWaveAT() {}

    private static final int[] PALETTE = {
        0xFF0E5A63, 0xFFB7791F, 0xFF2E7D6B,
        0xFF7A6A53, 0xFF38618C, 0xFF5E8C61,
        0xFFA15C48, 0xFF4A6FA5};
    private static final String[][] BORDER_THICKNESSES = {
        {"رفيعة", "1"}, {"متوازنة", "2"},
        {"واضحة", "3"}, {"سميكة", "4"}};
    private static final String[][] MENU_ICON_SIZES = {
        {"صغيرة", "20"}, {"متوازنة", "24"},
        {"كبيرة", "28"}, {"ضخمة", "32"}};
    private static final String[][] DIALOG_WIDTHS = {
        {"ضيق", "280"}, {"متوازن", "320"},
        {"واسع", "360"}, {"فسيح", "400"}};
    private static final String[][] LIST_ROW_HEIGHTS = {
        {"مدمج", "48"}, {"متوازن", "56"},
        {"مريح", "64"}, {"واسع", "72"}};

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
            if (kind.equals(m.get("__uiAT"))) return m;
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
                    new int[]{0xD9E3F0F2, 0xCCFFFFFF, 0xD9E3F0F2});
            g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
            g.setStroke(dp(c, 1), 0xAA0E5A63);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__uiAT", kind);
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
    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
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
    public static Object deviationMean(Object items) {
        List<Map<String, Object>> rows = namedRows(items,
                new String[][]{{"قيمة", "value", "0"}});
        if (rows.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : rows) total += num(r.get("قيمة"));
        return round2(total / rows.size());
    }
    public static Object deviationFromMean(Object value, Object mean) {
        return round2(num(value) - num(mean));
    }
    public static Object deviationSide(Object value, Object mean) {
        if (num(value) > num(mean)) return "فوق";
        if (num(value) < num(mean)) return "تحت";
        return "عند";
    }
    public static Object rangeWidth(Object minimum, Object maximum) {
        return round2(Math.max(0, num(maximum) - num(minimum)));
    }
    public static Object rangePosition(Object current,
                                       Object minimum,
                                       Object maximum) {
        double width = num(maximum) - num(minimum);
        if (width <= 0) return 0L;
        double f = Math.max(0, Math.min(1,
                (num(current) - num(minimum)) / width));
        return round1(f * 100);
    }
    public static Object rangeState(Object current, Object minimum,
                                    Object maximum) {
        if (num(current) < num(minimum)) return "تحت";
        if (num(current) > num(maximum)) return "فوق";
        return "داخل";
    }
    public static Object rankChange(Object previous, Object current) {
        return (long) ((int) num(previous) - (int) num(current));
    }
    public static Object rankDirection(Object previous,
                                       Object current) {
        long change = (Long) rankChange(previous, current);
        if (change > 0) return "تحسن";
        if (change < 0) return "تراجع";
        return "ثبات";
    }
    public static Object rankProgressPercent(Object previous,
                                             Object current) {
        if (num(previous) <= 0) return 0L;
        return round1(((Long) rankChange(previous, current))
                / num(previous) * 100);
    }
    public static Object supplyGap(Object supply, Object demand) {
        return round2(Math.max(0, num(supply))
                - Math.max(0, num(demand)));
    }
    public static Object supplyCoverage(Object supply, Object demand) {
        if (num(demand) <= 0) return num(supply) > 0 ? 100L : 0L;
        return round1(Math.max(0, num(supply)) / num(demand) * 100);
    }
    public static Object supplyState(Object supply, Object demand) {
        double gap = num(supplyGap(supply, demand));
        if (gap > 0) return "فائض";
        if (gap < 0) return "عجز";
        return "توازن";
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object borderThicknessDp(Object name) {
        return tableValue(BORDER_THICKNESSES, name);
    }
    public static Object menuIconDp(Object name) {
        return tableValue(MENU_ICON_SIZES, name);
    }
    public static Object dialogWidthDp(Object name) {
        return tableValue(DIALOG_WIDTHS, name);
    }
    public static Object listRowDp(Object name) {
        return tableValue(LIST_ROW_HEIGHTS, name);
    }
    public static Object normalizeSeatCode(Object value) {
        String s = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s_-]+", "");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("^(\\d{1,2})([A-Z])$").matcher(s);
        int row;
        String letter;
        if (m.matches()) {
            row = Integer.parseInt(m.group(1));
            letter = m.group(2);
        } else {
            m = java.util.regex.Pattern
                    .compile("^([A-Z])(\\d{1,2})$").matcher(s);
            if (!m.matches()) return "";
            letter = m.group(1);
            row = Integer.parseInt(m.group(2));
        }
        if (row < 1 || row > 99) return "";
        return row + letter;
    }
    public static Object isValidSeatCode(Object value) {
        return !text(normalizeSeatCode(value)).isEmpty();
    }
    public static Object seatCodeRow(Object value) {
        String seat = text(normalizeSeatCode(value));
        return seat.isEmpty() ? -1L
                : (long) Integer.parseInt(
                        seat.substring(0, seat.length() - 1));
    }
    public static Object bagWeightLabel(Object kilograms) {
        double v = num(kilograms);
        if (v < 0 || v > 50) return "غير محسوبة";
        if (v <= 7) return "خفيفة";
        if (v <= 15) return "متوسطة";
        if (v <= 23) return "ثقيلة";
        return "زائدة عن الحد المعلن";
    }
    public static Object bagWeightLeft(Object kilograms) {
        return round1(23 - num(kilograms));
    }
    private static Object sessionLeft(Object total, Object attended) {
        return (long) Math.max(0,
                (int) num(total) - (int) num(attended));
    }
    private static Object sessionPrice(Object totalPrice,
                                       Object total) {
        if (num(total) <= 0) return 0L;
        return round2(Math.max(0, num(totalPrice)) / num(total));
    }
    public static Object yogaSessionsLeft(Object total,
                                          Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object yogaSessionPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object cameraRentalTotal(Object days,
                                           Object pricePerDay,
                                           Object cameras) {
        return round2(Math.max(0, num(days))
                * Math.max(0, num(pricePerDay))
                * Math.max(0, (int) num(cameras)));
    }
    public static Object cameraRentalShare(Object days,
                                           Object pricePerDay,
                                           Object cameras) {
        if (num(cameras) <= 0) return 0L;
        return round2(num(cameraRentalTotal(days, pricePerDay,
                cameras)) / num(cameras));
    }
    public static Object calligraphyLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object calligraphyPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object poolVisitsLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object poolVisitPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object potteryWorkshopTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object potteryBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(potteryWorkshopTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object nileTripTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object nilePassengerShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(nileTripTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object tennisMatchesLeft(Object total,
                                           Object played) {
        return sessionLeft(total, played);
    }
    public static Object tennisMatchPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    private static long[] leftTotals(Object items, String totalField,
                                     String doneField, String enTotal,
                                     String enDone) {
        long total = 0, done = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{totalField, enTotal, "0"},
                        {doneField, enDone, "0"}})) {
            long t = Math.max(0, (int) num(r.get(totalField)));
            total += t;
            done += Math.max(0, Math.min(t,
                    (int) num(r.get(doneField))));
        }
        return new long[]{total - done, done, total};
    }
    public static Object suitcaseItemsMissing(Object items) {
        return leftTotals(items, "عدد", "معبأ",
                "count", "packed")[0];
    }
    public static Object suitcasePackingPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "معبأ",
                "count", "packed");
        return percent(t[1], t[2]);
    }
    public static Object wardrobePiecesLeft(Object items) {
        return leftTotals(items, "قطع", "مرتبة",
                "pieces", "sorted")[0];
    }
    public static Object wardrobeSortingPercent(Object items) {
        long[] t = leftTotals(items, "قطع", "مرتبة",
                "pieces", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object kitchenItemsMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object kitchenStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object workoutSessionsLeft(Object items) {
        return leftTotals(items, "جلسات", "أنجز",
                "sessions", "done")[0];
    }
    public static Object workoutPercent(Object items) {
        long[] t = leftTotals(items, "جلسات", "أنجز",
                "sessions", "done");
        return percent(t[1], t[2]);
    }
    public static Object bookshelfBooksLeft(Object items) {
        return leftTotals(items, "كتب", "مرتبة",
                "books", "sorted")[0];
    }
    public static Object bookshelfSortingPercent(Object items) {
        long[] t = leftTotals(items, "كتب", "مرتبة",
                "books", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object campingItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object campingKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object applianceChecksOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object applianceNextCheck(Object items) {
        long best = Long.MAX_VALUE;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم")))
                best = Math.min(best,
                        (int) num(r.get("أيام_باقية")));
        return best == Long.MAX_VALUE ? -1L : best;
    }
    public static Object androidAtComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_تذبذب_حول_متوسط",
            "رسم_نطاق_قيم_حالي",
            "رسم_مسار_ترتيب_تنافسي",
            "رسم_فجوة_عرض_طلب",
            "منتقي_سماكة_حدود_بطاقة",
            "منتقي_حجم_أيقونة_قائمة",
            "منتقي_عرض_حوار",
            "منتقي_ارتفاع_صف_قائمة",
            "حقل_رقم_مقعد_شكلي",
            "حقل_وزن_حقيبة_يدوي",
            "بطاقة_اشتراك_يوغا",
            "لوحة_تجهيز_شنطة_سفر",
            "بطاقة_تأجير_كاميرا",
            "لوحة_تنظيم_خزانة_ملابس",
            "بطاقة_دورة_خط_عربي",
            "لوحة_جرد_مكونات_مطبخ",
            "بطاقة_اشتراك_مسبح",
            "لوحة_متابعة_تمارين_منزلية",
            "بطاقة_حجز_ورشة_خزف",
            "لوحة_ترتيب_كتب_رف",
            "بطاقة_رحلة_نيلية",
            "لوحة_تجهيز_عدة_تخييم",
            "بطاقة_اشتراك_نادي_تنس",
            "لوحة_صيانة_أجهزة_منزلية"};
        out.addAll(Arrays.asList(names));
        return out;
    }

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
    private static List<Map<String, Object>> validateDeviation(
            Object value) {
        List<Map<String, Object>> rows = namedItems(value, 2, 12,
                "رسم_تذبذب_حول_متوسط", new String[][]{
                {"قيمة", "value", "0"}});
        double mean = num(deviationMean(rows));
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double v = num(r.get("قيمة"));
            double dev = num(deviationFromMean(v, mean));
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("قيمة", norm(v));
            e.put("متوسط", norm(mean));
            e.put("انحراف", norm(dev));
            e.put("نسبة_انحراف", mean == 0 ? 0L
                    : round1(dev / Math.abs(mean) * 100));
            e.put("جهة", deviationSide(v, mean));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateRange(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_نطاق_قيم_حالي", new String[][]{
                {"أدنى", "minimum", "0"},
                {"أقصى", "maximum", "100"},
                {"حالي", "current", "50"}})) {
            double lo = num(r.get("أدنى"));
            double hi = num(r.get("أقصى"));
            double cur = num(r.get("حالي"));
            if (hi <= lo)
                throw new RuntimeException(
                        "أقصى النطاق لازم أكبر من أدناه");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("أدنى", norm(lo));
            e.put("أقصى", norm(hi));
            e.put("حالي", norm(cur));
            e.put("عرض", rangeWidth(lo, hi));
            e.put("موضع", rangePosition(cur, lo, hi));
            e.put("حالة", rangeState(cur, lo, hi));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateRank(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 2, 12,
                "رسم_مسار_ترتيب_تنافسي", new String[][]{
                {"سابق", "previous", "1"},
                {"حالي", "current", "1"}})) {
            int prev = (int) num(r.get("سابق"));
            int cur = (int) num(r.get("حالي"));
            if (prev <= 0 || cur <= 0)
                throw new RuntimeException(
                        "ترتيب المسار التنافسي لازم موجباً");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("سابق", (long) prev);
            e.put("حالي", (long) cur);
            e.put("تغير", rankChange(prev, cur));
            e.put("اتجاه", rankDirection(prev, cur));
            e.put("نسبة_تقدم", rankProgressPercent(prev, cur));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateSupply(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_فجوة_عرض_طلب", new String[][]{
                {"عرض", "supply", "0"},
                {"طلب", "demand", "0"}})) {
            double supply = num(r.get("عرض"));
            double demand = num(r.get("طلب"));
            if (supply < 0 || demand < 0)
                throw new RuntimeException(
                        "العرض والطلب ماينفعش يكونوا سالبين");
            if (supply == 0 && demand == 0)
                throw new RuntimeException(
                        "عنصر العرض والطلب لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("عرض", norm(supply));
            e.put("طلب", norm(demand));
            e.put("فجوة", supplyGap(supply, demand));
            e.put("تغطية", supplyCoverage(supply, demand));
            e.put("حالة", supplyState(supply, demand));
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
    private static List<Map<String, Object>> validateSuitcase(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_شنطة_سفر",
                "عدد", "معبأ", "count", "packed", "5",
                "عدد أغراض الشنطة لازم موجب والمعبأ بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateWardrobe(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_خزانة_ملابس",
                "قطع", "مرتبة", "pieces", "sorted", "20",
                "قطع الخزانة لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateKitchen(
            Object value) {
        return validateProgress(value, "لوحة_جرد_مكونات_مطبخ",
                "عدد", "متوفر", "count", "available", "10",
                "عدد مكونات المطبخ لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateWorkout(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_تمارين_منزلية",
                "جلسات", "أنجز", "sessions", "done", "12",
                "جلسات التمرين لازم موجبة والمنجزة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateBookshelf(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_كتب_رف",
                "كتب", "مرتبة", "books", "sorted", "30",
                "كتب الرف لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateCamping(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_تخييم",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض التخييم لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateAppliance(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_صيانة_أجهزة_منزلية", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام صيانة الأجهزة لازم -365..730");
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

    private static Object chartMetricMin(Object view, String kind,
                                         String name, String key) {
        Map<String, Object> m = handle(view, kind, name);
        Map<String, Object> best = null;
        double bestVal = 0;
        for (Map<String, Object> r : chartRows(m)) {
            double v = num(r.get(key));
            if (best == null || v < bestVal) {
                best = r;
                bestVal = v;
            }
        }
        return best == null ? null
                : new LinkedHashMap<>(best);
    }
    public static Object deviationFromMeanChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_تذبذب_حول_متوسط",
                "bolt", "تذبذب حول المتوسط", 260,
                SahlWaveAT::validateDeviation,
                (canvas, c, w, h, rows) -> {
                    double maxAbs = 1;
                    for (Map<String, Object> r : rows)
                        maxAbs = Math.max(maxAbs,
                                Math.abs(num(r.get("انحراف"))));
                    float labelW = dp(c, 74);
                    float center = labelW + (w - labelW
                            - dp(c, 58)) / 2f;
                    float half = (w - labelW - dp(c, 58)) / 2f;
                    float rowH = (h - dp(c, 16))
                            / (float) rows.size();
                    Paint axis = paint(0xFF9DB4B8, dp(c, 1.5f));
                    canvas.drawLine(center, dp(c, 6), center,
                            h - dp(c, 6), axis);
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        double dev = num(r.get("انحراف"));
                        float y = dp(c, 8) + i * rowH;
                        float barH = Math.min(dp(c, 20), rowH - 8);
                        float x2 = center
                                + (float) (dev / maxAbs) * half;
                        Paint bar = paint(dev >= 0
                                ? PALETTE[0] : PALETTE[6], 1);
                        bar.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(
                                Math.min(center, x2), y,
                                Math.max(center, x2), y + barH),
                                dp(c, 6), dp(c, 6), bar);
                        drawText(canvas, c, text(r.get("اسم")),
                                labelW, y + barH - dp(c, 4),
                                SahlUI.TEXT, true, Paint.Align.RIGHT);
                        drawText(canvas, c, text(r.get("انحراف")),
                                w - dp(c, 4), y + barH - dp(c, 4),
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object deviationValue(Object view) {
        return chartValue(view, "رسم_تذبذب_حول_متوسط",
                "قيمة_تذبذب_متوسط");
    }
    public static Object updateDeviation(Object view, Object data) {
        return chartUpdate(view, data, "رسم_تذبذب_حول_متوسط",
                "حدث_تذبذب_متوسط", SahlWaveAT::validateDeviation);
    }
    public static Object deviationWidest(Object view) {
        return chartMetric(view, "رسم_تذبذب_حول_متوسط",
                "أوسع_تذبذب_متوسط", "انحراف", true);
    }

    public static Object rangePositionChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_نطاق_قيم_حالي",
                "tune", "نطاق قيم وحالي", 250,
                SahlWaveAT::validateRange,
                (canvas, c, w, h, rows) -> {
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 58);
                    float rowH = (h - dp(c, 16))
                            / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float y = dp(c, 10) + i * rowH;
                        float barH = Math.min(dp(c, 18), rowH - 10);
                        Paint track = paint(0xFFE1ECEE, 1);
                        track.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                right, y + barH), dp(c, 8),
                                dp(c, 8), track);
                        double pos = num(r.get("موضع")) / 100.0;
                        float x = left + (float) pos * (right - left);
                        Paint dot = paint(PALETTE[i % PALETTE.length],
                                1);
                        dot.setStyle(Paint.Style.FILL);
                        canvas.drawCircle(x, y + barH / 2f,
                                dp(c, 9), dot);
                        Paint inner = paint(0xFFFFFFFF, 1);
                        inner.setStyle(Paint.Style.FILL);
                        canvas.drawCircle(x, y + barH / 2f,
                                dp(c, 4), inner);
                        drawText(canvas, c, text(r.get("اسم")),
                                labelW, y + barH - dp(c, 3),
                                SahlUI.TEXT, true, Paint.Align.RIGHT);
                        drawText(canvas, c, text(r.get("حالي")),
                                w - dp(c, 4), y + barH - dp(c, 3),
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object rangeValue(Object view) {
        return chartValue(view, "رسم_نطاق_قيم_حالي",
                "قيمة_نطاق_قيم");
    }
    public static Object updateRange(Object view, Object data) {
        return chartUpdate(view, data, "رسم_نطاق_قيم_حالي",
                "حدث_نطاق_قيم", SahlWaveAT::validateRange);
    }
    public static Object rangeWidest(Object view) {
        return chartMetric(view, "رسم_نطاق_قيم_حالي",
                "أوسع_نطاق_قيم", "عرض", false);
    }

    public static Object rankMovementChart(ViewGroup parent,
                                           Object... args) {
        return chart(parent, args, "رسم_مسار_ترتيب_تنافسي",
                "arrow_upward", "مسار ترتيب تنافسي", 260,
                SahlWaveAT::validateRank,
                (canvas, c, w, h, rows) -> {
                    double maxRank = 1;
                    for (Map<String, Object> r : rows)
                        maxRank = Math.max(maxRank, Math.max(
                                num(r.get("سابق")),
                                num(r.get("حالي"))));
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 10);
                    float right = w - dp(c, 58);
                    float rowH = (h - dp(c, 16))
                            / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float y = dp(c, 14) + i * rowH
                                + rowH / 3f;
                        float x1 = left + (float) (num(r.get("سابق"))
                                / maxRank) * (right - left);
                        float x2 = left + (float) (num(r.get("حالي"))
                                / maxRank) * (right - left);
                        int color = num(r.get("تغير")) > 0
                                ? PALETTE[2]
                                : num(r.get("تغير")) < 0
                                        ? PALETTE[6] : PALETTE[3];
                        canvas.drawLine(x1, y, x2, y,
                                paint(color, dp(c, 3)));
                        Paint before = paint(0xFFB7791F, 1);
                        before.setStyle(Paint.Style.FILL);
                        canvas.drawCircle(x1, y, dp(c, 6), before);
                        Paint after = paint(color, 1);
                        after.setStyle(Paint.Style.FILL);
                        canvas.drawCircle(x2, y, dp(c, 8), after);
                        drawText(canvas, c, text(r.get("اسم")),
                                labelW, y + dp(c, 4),
                                SahlUI.TEXT, true, Paint.Align.RIGHT);
                        drawText(canvas, c, text(r.get("حالي")),
                                w - dp(c, 4), y + dp(c, 4),
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object rankPathValue(Object view) {
        return chartValue(view, "رسم_مسار_ترتيب_تنافسي",
                "قيمة_مسار_ترتيب");
    }
    public static Object updateRankPath(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مسار_ترتيب_تنافسي",
                "حدث_مسار_ترتيب", SahlWaveAT::validateRank);
    }
    public static Object rankBestProgress(Object view) {
        return chartMetric(view, "رسم_مسار_ترتيب_تنافسي",
                "أكبر_تقدم_ترتيب", "تغير", false);
    }

    public static Object supplyDemandGapChart(ViewGroup parent,
                                              Object... args) {
        return chart(parent, args, "رسم_فجوة_عرض_طلب",
                "apps", "فجوة عرض وطلب", 260,
                SahlWaveAT::validateSupply,
                (canvas, c, w, h, rows) -> {
                    double max = 1;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max, Math.max(
                                num(r.get("عرض")),
                                num(r.get("طلب"))));
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 58);
                    float rowH = (h - dp(c, 16))
                            / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float y = dp(c, 8) + i * rowH;
                        float barH = Math.min(dp(c, 11),
                                rowH / 2f - 4);
                        float supplyW = (float) (num(r.get("عرض"))
                                / max) * (right - left);
                        float demandW = (float) (num(r.get("طلب"))
                                / max) * (right - left);
                        Paint supply = paint(PALETTE[0], 1);
                        supply.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + supplyW, y + barH),
                                dp(c, 5), dp(c, 5), supply);
                        Paint demand = paint(PALETTE[1], 1);
                        demand.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left,
                                y + barH + dp(c, 3),
                                left + demandW,
                                y + barH * 2 + dp(c, 3)),
                                dp(c, 5), dp(c, 5), demand);
                        drawText(canvas, c, text(r.get("اسم")),
                                labelW, y + barH * 2,
                                SahlUI.TEXT, true, Paint.Align.RIGHT);
                        drawText(canvas, c, text(r.get("فجوة")),
                                w - dp(c, 4), y + barH * 2,
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object supplyGapValue(Object view) {
        return chartValue(view, "رسم_فجوة_عرض_طلب",
                "قيمة_فجوة_عرض_طلب");
    }
    public static Object updateSupplyGap(Object view, Object data) {
        return chartUpdate(view, data, "رسم_فجوة_عرض_طلب",
                "حدث_فجوة_عرض_طلب", SahlWaveAT::validateSupply);
    }
    public static Object supplyBiggestShortage(Object view) {
        return chartMetricMin(view, "رسم_فجوة_عرض_طلب",
                "أكبر_عجز_عرض", "فجوة");
    }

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
    public static Object borderThicknessPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_سماكة_حدود_بطاقة",
                "tune", BORDER_THICKNESSES);
    }
    public static Object borderThicknessValue(Object view) {
        return optionValue(view, "منتقي_سماكة_حدود_بطاقة",
                "قيمة_حدود_بطاقة");
    }
    public static Object setBorderThickness(Object view,
                                            Object value) {
        return setOption(view, "منتقي_سماكة_حدود_بطاقة",
                "عين_حدود_بطاقة", BORDER_THICKNESSES, value);
    }
    public static Object borderThicknessOf(Object view) {
        return borderThicknessDp(borderThicknessValue(view));
    }
    public static Object menuIconSizePicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_أيقونة_قائمة",
                "menu", MENU_ICON_SIZES);
    }
    public static Object menuIconValue(Object view) {
        return optionValue(view, "منتقي_حجم_أيقونة_قائمة",
                "قيمة_أيقونة_قائمة");
    }
    public static Object setMenuIcon(Object view, Object value) {
        return setOption(view, "منتقي_حجم_أيقونة_قائمة",
                "عين_أيقونة_قائمة", MENU_ICON_SIZES, value);
    }
    public static Object menuIconOf(Object view) {
        return menuIconDp(menuIconValue(view));
    }
    public static Object dialogWidthPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_عرض_حوار",
                "apps", DIALOG_WIDTHS);
    }
    public static Object dialogWidthValue(Object view) {
        return optionValue(view, "منتقي_عرض_حوار",
                "قيمة_عرض_حوار");
    }
    public static Object setDialogWidth(Object view, Object value) {
        return setOption(view, "منتقي_عرض_حوار",
                "عين_عرض_حوار", DIALOG_WIDTHS, value);
    }
    public static Object dialogWidthOf(Object view) {
        return dialogWidthDp(dialogWidthValue(view));
    }
    public static Object listRowHeightPicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_ارتفاع_صف_قائمة",
                "menu", LIST_ROW_HEIGHTS);
    }
    public static Object listRowValue(Object view) {
        return optionValue(view, "منتقي_ارتفاع_صف_قائمة",
                "قيمة_ارتفاع_صف");
    }
    public static Object setListRow(Object view, Object value) {
        return setOption(view, "منتقي_ارتفاع_صف_قائمة",
                "عين_ارتفاع_صف", LIST_ROW_HEIGHTS, value);
    }
    public static Object listRowOf(Object view) {
        return listRowDp(listRowValue(view));
    }

    // ---------------- حقول ----------------
    public static Object formalSeatCodeInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رقم_مقعد_شكلي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeSeatCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رقم المقعد لازم بصيغة 12A");
        LinearLayout box = card(parent, false, kind, "star", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c, value, "12A",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        LinearLayout content = content(m);
        content.addView(input, SahlUI.lp(content, 4));
        TextView status = label(c, value.isEmpty()
                ? "تنسيق شكلي بس، مش حجز ولا تحقق من شركة"
                : "صيغة صحيحة: " + value, 13f, SahlUI.TEXT_DIM,
                false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            String v = text(m.get("value"));
            if (!input.getText().toString().equals(v))
                input.setText(v);
            status.setText(v.isEmpty()
                    ? "تنسيق شكلي بس، مش حجز ولا تحقق من شركة"
                    : "صيغة صحيحة: " + v);
        });
        actionButton(content, "تأكيد المقعد", true, () -> {
            String typed = input.getText().toString().trim();
            String normalized = typed.isEmpty() ? ""
                    : text(normalizeSeatCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم 12A");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object seatCodeValue(Object view) {
        return handle(view, "حقل_رقم_مقعد_شكلي",
                "قيمة_رقم_مقعد").get("value");
    }
    public static Object setSeatCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رقم_مقعد_شكلي",
                "عين_رقم_مقعد");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeSeatCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رقم المقعد لازم بصيغة 12A");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object seatCodeValid(Object view) {
        return isValidSeatCode(seatCodeValue(view));
    }
    private static Object parseWeight(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "وزن الحقيبة لازم رقماً بين 0 و50");
        double v = num(value);
        if (v < 0 || v > 50)
            throw new RuntimeException(
                    "وزن الحقيبة اليدوي لازم 0..50");
        return norm(v);
    }
    private static Map<String, Object> weightDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", bagWeightLabel(v));
            out.put("باقي", bagWeightLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object manualBagWeightInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_وزن_حقيبة_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseWeight(rest[1]) : null;
        LinearLayout box = card(parent, false, kind, "apps", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c,
                value == null ? "" : text(value), "18.5",
                InputType.TYPE_CLASS_NUMBER
                        | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        LinearLayout content = content(m);
        content.addView(input, SahlUI.lp(content, 4));
        TextView status = label(c, "الوصف: "
                + text(weightDict(value).get("وصف"))
                + " — وزن يدوي، مش ميزان", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(weightDict(v).get("وصف"))
                    + " — وزن يدوي، مش ميزان");
        });
        actionButton(content, "تأكيد الوزن", true, () -> {
            try {
                Object parsed = parseWeight(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, weightDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object bagWeightValue(Object view) {
        return weightDict(handle(view, "حقل_وزن_حقيبة_يدوي",
                "قيمة_وزن_حقيبة").get("value"));
    }
    public static Object setBagWeight(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_وزن_حقيبة_يدوي",
                "عين_وزن_حقيبة");
        Object parsed = parseWeight(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, weightDict(parsed));
        }
        return weightDict(parsed);
    }
    public static Object bagWeightLabelOf(Object view) {
        return bagWeightValue(view) instanceof Map
                ? ((Map<?, ?>) bagWeightValue(view)).get("وصف")
                : "غير محسوبة";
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


    public static Object suitcasePackingBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_شنطة_سفر",
                "apps", "تجهيز شنطة سفر",
                SahlWaveAT::validateSuitcase,
                items -> "ناقص: " + text(suitcaseItemsMissing(items)) + " غرض — معبأ " + text(suitcasePackingPercent(items)) + "%",
                item -> text(item.get("معبأ")) + "/" + text(item.get("عدد")),
                "عبئ غرض",
                item -> item.put("معبأ", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("معبأ")) + 1)));
    }
    public static Object suitcaseValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_شنطة_سفر", "قيمة_شنطة_سفر");
    }
    public static Object packSuitcaseItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_شنطة_سفر", "عبئ_غرض_سفر",
                "معبأ", "عدد", SahlWaveAT::validateSuitcase);
    }
    public static Object suitcaseMissingOf(Object view) {
        return suitcaseItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_شنطة_سفر", "ناقص_شنطة_سفر_لوحة")));
    }

    public static Object wardrobeBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_خزانة_ملابس",
                "home", "تنظيم خزانة ملابس",
                SahlWaveAT::validateWardrobe,
                items -> "باقي: " + text(wardrobePiecesLeft(items)) + " قطعة — مرتب " + text(wardrobeSortingPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("قطع")),
                "رتب قطعة",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("قطع")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object wardrobeValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_خزانة_ملابس", "قيمة_خزانة_ملابس");
    }
    public static Object sortWardrobePiece(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_خزانة_ملابس", "رتب_قطعة_خزانة",
                "مرتبة", "قطع", SahlWaveAT::validateWardrobe);
    }
    public static Object wardrobeLeftOf(Object view) {
        return wardrobePiecesLeft(chartRows(handle(view,
                "لوحة_تنظيم_خزانة_ملابس", "باقي_خزانة_لوحة")));
    }

    public static Object kitchenInventoryBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_مكونات_مطبخ",
                "apps", "جرد مكونات مطبخ",
                SahlWaveAT::validateKitchen,
                items -> "ناقص: " + text(kitchenItemsMissing(items)) + " مكون — متوفر " + text(kitchenStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر مكون",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object kitchenValue(Object view) {
        return boardValue(view, "لوحة_جرد_مكونات_مطبخ", "قيمة_مكونات_مطبخ");
    }
    public static Object stockKitchenItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_مكونات_مطبخ", "وفر_مكون_مطبخ",
                "متوفر", "عدد", SahlWaveAT::validateKitchen);
    }
    public static Object kitchenMissingOf(Object view) {
        return kitchenItemsMissing(chartRows(handle(view,
                "لوحة_جرد_مكونات_مطبخ", "ناقص_مكونات_مطبخ_لوحة")));
    }

    public static Object homeWorkoutBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_تمارين_منزلية",
                "bolt", "تمارين منزلية",
                SahlWaveAT::validateWorkout,
                items -> "باقي: " + text(workoutSessionsLeft(items)) + " جلسة — أنجز " + text(workoutPercent(items)) + "%",
                item -> text(item.get("أنجز")) + "/" + text(item.get("جلسات")),
                "أنجز جلسة",
                item -> item.put("أنجز", (long) Math.min(
                        (int) num(item.get("جلسات")),
                        (int) num(item.get("أنجز")) + 1)));
    }
    public static Object workoutValue(Object view) {
        return boardValue(view, "لوحة_متابعة_تمارين_منزلية", "قيمة_تمارين_منزلية");
    }
    public static Object finishWorkoutSession(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_تمارين_منزلية", "أنجز_جلسة_تمرين",
                "أنجز", "جلسات", SahlWaveAT::validateWorkout);
    }
    public static Object workoutLeftOf(Object view) {
        return workoutSessionsLeft(chartRows(handle(view,
                "لوحة_متابعة_تمارين_منزلية", "باقي_تمارين_لوحة")));
    }

    public static Object bookshelfBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_كتب_رف",
                "edit", "ترتيب كتب رف",
                SahlWaveAT::validateBookshelf,
                items -> "باقي: " + text(bookshelfBooksLeft(items)) + " كتاب — مرتب " + text(bookshelfSortingPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("كتب")),
                "رتب كتاب",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("كتب")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object bookshelfValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_كتب_رف", "قيمة_كتب_رف");
    }
    public static Object sortBookshelfBook(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_كتب_رف", "رتب_كتاب_رف",
                "مرتبة", "كتب", SahlWaveAT::validateBookshelf);
    }
    public static Object bookshelfLeftOf(Object view) {
        return bookshelfBooksLeft(chartRows(handle(view,
                "لوحة_ترتيب_كتب_رف", "باقي_كتب_رف_لوحة")));
    }

    public static Object campingKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_تخييم",
                "favorite", "تجهيز عدة تخييم",
                SahlWaveAT::validateCamping,
                items -> "ناقص: " + text(campingItemsMissing(items)) + " غرض — جاهز " + text(campingKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object campingValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_تخييم", "قيمة_عدة_تخييم");
    }
    public static Object prepareCampingItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_تخييم", "جهز_غرض_تخييم",
                "جاهز", "عدد", SahlWaveAT::validateCamping);
    }
    public static Object campingMissingOf(Object view) {
        return campingItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_تخييم", "ناقص_عدة_تخييم_لوحة")));
    }

    public static Object homeApplianceBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_صيانة_أجهزة_منزلية",
                "build", "صيانة أجهزة منزلية",
                SahlWaveAT::validateAppliance,
                items -> "متأخرة: "
                        + text(applianceChecksOverdue(items))
                        + " — الأقرب بعد "
                        + text(applianceNextCheck(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object applianceValue(Object view) {
        return boardValue(view, "لوحة_صيانة_أجهزة_منزلية",
                "قيمة_صيانة_أجهزة");
    }
    public static Object toggleApplianceDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_صيانة_أجهزة_منزلية", "بدل_تم_صيانة_جهاز",
                SahlWaveAT::validateAppliance);
    }
    public static Object applianceOverdueOf(Object view) {
        return applianceChecksOverdue(chartRows(handle(view,
                "لوحة_صيانة_أجهزة_منزلية",
                "متأخرات_صيانة_أجهزة_لوحة")));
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

    private static void validateCard(String kind,
                                     Map<String, Object> s) {
        switch (kind) {
            case "بطاقة_اشتراك_يوغا":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "حصص اليوغا لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("حصص")))
                    throw new RuntimeException(
                            "حصص اليوغا المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر اشتراك اليوغا ماينفعش سالباً");
                break;
            case "بطاقة_تأجير_كاميرا":
                if (num(s.get("أيام")) < 1
                        || num(s.get("أيام")) > 30)
                    throw new RuntimeException(
                            "أيام تأجير الكاميرا لازم 1..30");
                if (num(s.get("سعر_يوم")) < 0
                        || num(s.get("كاميرات")) <= 0)
                    throw new RuntimeException(
                            "سعر يوم الكاميرا وعددها لازم موجبين");
                break;
            case "بطاقة_دورة_خط_عربي":
                if (num(s.get("لقاءات")) <= 0)
                    throw new RuntimeException(
                            "لقاءات دورة الخط لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("لقاءات")))
                    throw new RuntimeException(
                            "لقاءات دورة الخط المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دورة الخط ماينفعش سالباً");
                break;
            case "بطاقة_اشتراك_مسبح":
                if (num(s.get("زيارات")) <= 0)
                    throw new RuntimeException(
                            "زيارات المسبح لازم تكون موجبة");
                if (num(s.get("استخدم")) < 0
                        || num(s.get("استخدم"))
                                > num(s.get("زيارات")))
                    throw new RuntimeException(
                            "زيارات المسبح المستخدمة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر اشتراك المسبح ماينفعش سالباً");
                break;
            case "بطاقة_حجز_ورشة_خزف":
                if (num(s.get("مقاعد")) < 1
                        || num(s.get("مقاعد")) > 40)
                    throw new RuntimeException(
                            "مقاعد ورشة الخزف لازم 1..40");
                if (num(s.get("سعر_مقعد")) < 0)
                    throw new RuntimeException(
                            "سعر مقعد ورشة الخزف ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                potteryWorkshopTotal(
                                        s.get("مقاعد"),
                                        s.get("سعر_مقعد"))))
                    throw new RuntimeException(
                            "عربون ورشة الخزف لازم بين صفر والإجمالي");
                break;
            case "بطاقة_رحلة_نيلية":
                if (num(s.get("ركاب")) < 1
                        || num(s.get("ركاب")) > 200)
                    throw new RuntimeException(
                            "ركاب الرحلة النيلية لازم 1..200");
                if (num(s.get("سعر_راكب")) < 0
                        || num(s.get("وجبات")) < 0
                        || num(s.get("سعر_وجبة")) < 0)
                    throw new RuntimeException(
                            "أسعار الرحلة النيلية ووجباتها ماينفعش سالبة");
                break;
            case "بطاقة_اشتراك_نادي_تنس":
                if (num(s.get("مباريات")) <= 0)
                    throw new RuntimeException(
                            "مباريات نادي التنس لازم تكون موجبة");
                if (num(s.get("لعب")) < 0
                        || num(s.get("لعب")) > num(s.get("مباريات")))
                    throw new RuntimeException(
                            "مباريات نادي التنس الملعوبة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر اشتراك نادي التنس ماينفعش سالباً");
                break;
            default:
                break;
        }
    }

    private static Map<String, Object> yogaValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", yogaSessionsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_حصة", yogaSessionPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object yogaSubscriptionCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_اشتراك_يوغا",
                "favorite",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{12L, 0L, 0L},
                SahlWaveAT::yogaValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " حصة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_حصة")) + " ج.م"},
                "نسبة", "احضر حصة يوغا",
                incrementField("حضر", "حصص"), false);
    }
    public static Object yogaValue(Object view) {
        return yogaValueOf(cardState(handle(view,
                "بطاقة_اشتراك_يوغا", "قيمة_اشتراك_يوغا")));
    }
    public static Object attendYogaSession(Object view) {
        return cardAct(view, "بطاقة_اشتراك_يوغا",
                "احضر_حصة_يوغا", SahlWaveAT::yogaValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object yogaLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_اشتراك_يوغا", "باقي_حصص_يوغا_بطاقة"));
        return yogaSessionsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> cameraValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("أيام", (long) (int) num(s.get("أيام")));
        out.put("كاميرات", (long) (int) num(s.get("كاميرات")));
        out.put("إجمالي", cameraRentalTotal(s.get("أيام"),
                s.get("سعر_يوم"), s.get("كاميرات")));
        out.put("نصيب_كاميرا", cameraRentalShare(s.get("أيام"),
                s.get("سعر_يوم"), s.get("كاميرات")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object cameraRentalCard(ViewGroup parent,
                                          Object... args) {
        return card(parent, args, "بطاقة_تأجير_كاميرا",
                "photo",
                new String[]{"أيام", "سعر_يوم", "كاميرات", "جاهز"},
                new Object[]{1L, 0L, 1L, false},
                SahlWaveAT::cameraValueOf,
                (s, v) -> new String[]{
                    text(v.get("كاميرات")) + " كاميرا لمدة "
                            + text(v.get("أيام")) + " يوم",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الكاميرا "
                            + text(v.get("نصيب_كاميرا")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز للاستلام"
                            : "لسه مش جاهز"},
                null, "بدل جاهزية الكاميرا",
                toggleField("جاهز"), true);
    }
    public static Object cameraValue(Object view) {
        return cameraValueOf(cardState(handle(view,
                "بطاقة_تأجير_كاميرا", "قيمة_تأجير_كاميرا")));
    }
    public static Object toggleCameraReady(Object view) {
        return cardAct(view, "بطاقة_تأجير_كاميرا",
                "بدل_جاهزية_كاميرا", SahlWaveAT::cameraValueOf,
                toggleField("جاهز"), true);
    }
    public static Object cameraTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_تأجير_كاميرا", "إجمالي_كاميرا_بطاقة"));
        return cameraRentalTotal(s.get("أيام"), s.get("سعر_يوم"),
                s.get("كاميرات"));
    }

    private static Map<String, Object> calligraphyValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("لقاءات", (long) (int) num(s.get("لقاءات")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", calligraphyLeft(s.get("لقاءات"),
                s.get("حضر")));
        out.put("سعر_لقاء", calligraphyPrice(s.get("سعر"),
                s.get("لقاءات")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("لقاءات"))));
        return out;
    }
    public static Object calligraphyCourseCard(ViewGroup parent,
                                               Object... args) {
        return card(parent, args, "بطاقة_دورة_خط_عربي",
                "edit",
                new String[]{"لقاءات", "حضر", "سعر"},
                new Object[]{12L, 0L, 0L},
                SahlWaveAT::calligraphyValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("لقاءات")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " لقاء — سعر اللقاء "
                            + text(v.get("سعر_لقاء")) + " ج.م"},
                "نسبة", "احضر لقاء خط",
                incrementField("حضر", "لقاءات"), false);
    }
    public static Object calligraphyValue(Object view) {
        return calligraphyValueOf(cardState(handle(view,
                "بطاقة_دورة_خط_عربي", "قيمة_دورة_خط")));
    }
    public static Object attendCalligraphy(Object view) {
        return cardAct(view, "بطاقة_دورة_خط_عربي",
                "احضر_لقاء_خط", SahlWaveAT::calligraphyValueOf,
                incrementField("حضر", "لقاءات"), false);
    }
    public static Object calligraphyLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_دورة_خط_عربي", "باقي_لقاءات_خط_بطاقة"));
        return calligraphyLeft(s.get("لقاءات"), s.get("حضر"));
    }

    private static Map<String, Object> poolValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("زيارات", (long) (int) num(s.get("زيارات")));
        out.put("استخدم", (long) (int) num(s.get("استخدم")));
        out.put("باقية", poolVisitsLeft(s.get("زيارات"),
                s.get("استخدم")));
        out.put("سعر_زيارة", poolVisitPrice(s.get("سعر"),
                s.get("زيارات")));
        out.put("نسبة", percent(num(s.get("استخدم")),
                num(s.get("زيارات"))));
        return out;
    }
    public static Object poolSubscriptionCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_اشتراك_مسبح",
                "favorite",
                new String[]{"زيارات", "استخدم", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveAT::poolValueOf,
                (s, v) -> new String[]{
                    "استخدم " + text(v.get("استخدم")) + " من "
                            + text(v.get("زيارات")) + " زيارة",
                    "باقي " + text(v.get("باقية"))
                            + " زيارة — سعر الزيارة "
                            + text(v.get("سعر_زيارة")) + " ج.م"},
                "نسبة", "استخدم زيارة مسبح",
                incrementField("استخدم", "زيارات"), false);
    }
    public static Object poolValue(Object view) {
        return poolValueOf(cardState(handle(view,
                "بطاقة_اشتراك_مسبح", "قيمة_اشتراك_مسبح")));
    }
    public static Object usePoolVisit(Object view) {
        return cardAct(view, "بطاقة_اشتراك_مسبح",
                "استخدم_زيارة_مسبح", SahlWaveAT::poolValueOf,
                incrementField("استخدم", "زيارات"), false);
    }
    public static Object poolLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_اشتراك_مسبح", "باقي_زيارات_مسبح_بطاقة"));
        return poolVisitsLeft(s.get("زيارات"), s.get("استخدم"));
    }

    private static Map<String, Object> potteryValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مقاعد", (long) (int) num(s.get("مقاعد")));
        out.put("إجمالي", potteryWorkshopTotal(s.get("مقاعد"),
                s.get("سعر_مقعد")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", potteryBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(potteryWorkshopTotal(s.get("مقاعد"),
                        s.get("سعر_مقعد")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object potteryWorkshopCard(ViewGroup parent,
                                             Object... args) {
        return card(parent, args, "بطاقة_حجز_ورشة_خزف",
                "palette",
                new String[]{"مقاعد", "سعر_مقعد", "عربون", "مؤكد"},
                new Object[]{2L, 0L, 0L, false},
                SahlWaveAT::potteryValueOf,
                (s, v) -> new String[]{
                    text(v.get("مقاعد")) + " مقعد — الإجمالي "
                            + text(v.get("إجمالي")) + " ج.م",
                    "عربون " + text(v.get("عربون"))
                            + " ج.م — باقي " + text(v.get("باقي"))
                            + " ج.م",
                    truthy(v.get("مؤكد")) ? "الحجز مؤكد"
                            : "الحجز لسه مش مؤكد"},
                "نسبة_عربون", "بدل تأكيد الخزف",
                toggleField("مؤكد"), true);
    }
    public static Object potteryValue(Object view) {
        return potteryValueOf(cardState(handle(view,
                "بطاقة_حجز_ورشة_خزف", "قيمة_ورشة_خزف")));
    }
    public static Object togglePotteryConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_ورشة_خزف",
                "بدل_تأكيد_خزف", SahlWaveAT::potteryValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object potteryBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_ورشة_خزف", "باقي_خزف_بطاقة"));
        return potteryBalance(s.get("مقاعد"), s.get("سعر_مقعد"),
                s.get("عربون"));
    }

    private static Map<String, Object> nileValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ركاب", (long) (int) num(s.get("ركاب")));
        out.put("وجبات", (long) (int) num(s.get("وجبات")));
        out.put("إجمالي", nileTripTotal(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("نصيب_راكب", nilePassengerShare(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object nileTripCard(ViewGroup parent,
                                      Object... args) {
        return card(parent, args, "بطاقة_رحلة_نيلية",
                "star",
                new String[]{"ركاب", "سعر_راكب", "وجبات",
                        "سعر_وجبة", "جاهز"},
                new Object[]{2L, 0L, 0L, 0L, false},
                SahlWaveAT::nileValueOf,
                (s, v) -> new String[]{
                    text(v.get("ركاب")) + " راكب و"
                            + text(v.get("وجبات")) + " وجبة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الراكب "
                            + text(v.get("نصيب_راكب")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز للإبحار"
                            : "لسه مش جاهز"},
                null, "بدل جاهزية الرحلة",
                toggleField("جاهز"), true);
    }
    public static Object nileTripValue(Object view) {
        return nileValueOf(cardState(handle(view,
                "بطاقة_رحلة_نيلية", "قيمة_رحلة_نيلية_وجبات")));
    }
    public static Object toggleNileReady(Object view) {
        return cardAct(view, "بطاقة_رحلة_نيلية",
                "بدل_جاهزية_رحلة_وجبات", SahlWaveAT::nileValueOf,
                toggleField("جاهز"), true);
    }
    public static Object nileTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_نيلية", "إجمالي_رحلة_وجبات_بطاقة"));
        return nileTripTotal(s.get("ركاب"), s.get("سعر_راكب"),
                s.get("وجبات"), s.get("سعر_وجبة"));
    }

    private static Map<String, Object> tennisValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مباريات", (long) (int) num(s.get("مباريات")));
        out.put("لعب", (long) (int) num(s.get("لعب")));
        out.put("باقية", tennisMatchesLeft(s.get("مباريات"),
                s.get("لعب")));
        out.put("سعر_مباراة", tennisMatchPrice(s.get("سعر"),
                s.get("مباريات")));
        out.put("نسبة", percent(num(s.get("لعب")),
                num(s.get("مباريات"))));
        return out;
    }
    public static Object tennisClubCard(ViewGroup parent,
                                        Object... args) {
        return card(parent, args, "بطاقة_اشتراك_نادي_تنس",
                "bolt",
                new String[]{"مباريات", "لعب", "سعر"},
                new Object[]{16L, 0L, 0L},
                SahlWaveAT::tennisValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("لعب")) + " من "
                            + text(v.get("مباريات")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " مباراة — سعر المباراة "
                            + text(v.get("سعر_مباراة")) + " ج.م"},
                "نسبة", "العب مباراة تنس",
                incrementField("لعب", "مباريات"), false);
    }
    public static Object tennisValue(Object view) {
        return tennisValueOf(cardState(handle(view,
                "بطاقة_اشتراك_نادي_تنس", "قيمة_نادي_تنس")));
    }
    public static Object playTennisMatch(Object view) {
        return cardAct(view, "بطاقة_اشتراك_نادي_تنس",
                "العب_مباراة_تنس", SahlWaveAT::tennisValueOf,
                incrementField("لعب", "مباريات"), false);
    }
    public static Object tennisLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_اشتراك_نادي_تنس", "باقي_مباريات_تنس_بطاقة"));
        return tennisMatchesLeft(s.get("مباريات"), s.get("لعب"));
    }
}
