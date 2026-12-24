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
 * موجة AW — أندرويد وتصميم: توزيع أعمار فئات بحصة
 * وتراكمي ومقارنة قبل/بعد وتقدم إتقان مهارة وحرارة
 * نشاط أسبوعي (Canvas)، منتقيات تباعد شبكة وحجم شارة
 * تنبيه وارتفاع ترويسة صفحة وعرض عمود قراءة، حقلا
 * رمز قاعة محاضرة شكلي ومسافة مشي يدوية، وبطاقات
 * ولوحات زجاجية (رسم أطفال/حقيبة مدرسة/عجلة مدينة/
 * أدراج مكتب/مكتبة حي/خامات تلوين/شطرنج حي/رواية/
 * غرفة مذاكرة/ألعاب أطفال/رحلة واحة/عدة صيد/ملعب
 * خماسي/فحص عجلة). نفس دلالات wave_aw_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش دورة ولا
 * مكتبة ولا استئجار ولا حجز ولا رحلة ولا فحص حقيقي؛
 * المنتقيات قيم معلنة، ورمز القاعة تنسيق شكلي مش
 * حجز، ومسافة المشي يدوية وهدف 10 كم معلن للمقارنة
 * مش عداد خطوات ولا GPS؛ الزجاج تدرج شفاف بلمعة
 * وحدود، والضبابية الحقيقية في زجاج_سائل على API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveAW {
    private SahlWaveAW() {}

    private static final int[] PALETTE = {
        0xFF2F4858, 0xFFC1666B, 0xFF7A8450,
        0xFF8A7B5C, 0xFF3E6B7E, 0xFF5E8C61,
        0xFFA15C48, 0xFF546E7A};
    private static final String[][] GRID_SPACINGS = {
        {"مدمج", "8"}, {"متوازن", "12"},
        {"مريح", "16"}, {"واسع", "24"}};
    private static final String[][] BADGE_SIZES = {
        {"صغيرة", "16"}, {"متوازنة", "20"},
        {"كبيرة", "24"}, {"ضخمة", "28"}};
    private static final String[][] PAGE_HEADER_HEIGHTS = {
        {"مدمجة", "52"}, {"متوازنة", "60"},
        {"مريحة", "68"}, {"واسعة", "76"}};
    private static final String[][] READING_COLUMN_WIDTHS = {
        {"ضيق", "300"}, {"متوازن", "340"},
        {"واسع", "380"}, {"فسيح", "420"}};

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
            if (kind.equals(m.get("__uiAW"))) return m;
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
                    new int[]{0xD9E8ECEF, 0xCCFFFFFF, 0xD9F3E9E7});
            g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
            g.setStroke(dp(c, 1), 0xAA2F4858);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__uiAW", kind);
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
    public static Object ageTotal(Object items) {
        long total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"عدد", "count", "0"}}))
            total += (long) Math.max(0, num(r.get("عدد")));
        return total;
    }
    public static Object ageShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total),
                num(count))) / num(total) * 100);
    }
    public static Object ageBandLabel(Object count, Object total) {
        double share = num(ageShare(count, total));
        if (share >= 40) return "مهيمنة";
        if (share >= 25) return "كبيرة";
        if (share >= 12) return "متوسطة";
        return "صغيرة";
    }
    public static Object beforeAfterDiff(Object before, Object after) {
        return round2(num(after) - num(before));
    }
    public static Object beforeAfterPercent(Object before,
                                            Object after) {
        if (num(before) == 0)
            return num(after) > 0 ? 100L : 0L;
        return round1((num(after) - num(before))
                / Math.abs(num(before)) * 100);
    }
    public static Object beforeAfterDirection(Object before,
                                              Object after) {
        if (num(after) > num(before)) return "تحسن";
        if (num(after) < num(before)) return "تراجع";
        return "ثبات";
    }
    public static Object masteryGain(Object first, Object current) {
        return round1(num(current) - num(first));
    }
    public static Object masteryLevel(Object accuracy) {
        double v = num(accuracy);
        if (v >= 90) return "إتقان";
        if (v >= 75) return "متقدم";
        if (v >= 55) return "متوسط";
        return "بداية";
    }
    public static Object masteryAverage(Object items) {
        List<Map<String, Object>> rows = namedRows(items,
                new String[][]{{"دقة", "accuracy", "0"}});
        if (rows.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : rows)
            total += Math.max(0, Math.min(100, num(r.get("دقة"))));
        return round1(total / rows.size());
    }
    public static Object heatDayTotal(Object morning, Object evening) {
        return round1(Math.max(0, num(morning))
                + Math.max(0, num(evening)));
    }
    public static Object heatMorningShare(Object morning,
                                          Object evening) {
        double total = num(heatDayTotal(morning, evening));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(morning)) / total * 100);
    }
    public static Object heatDayState(Object morning, Object evening) {
        double total = num(heatDayTotal(morning, evening));
        if (total >= 30) return "مكثف";
        if (total >= 15) return "نشط";
        if (total >= 5) return "متوازن";
        return "هادئ";
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object gridSpacingDp(Object name) {
        return tableValue(GRID_SPACINGS, name);
    }
    public static Object badgeSizeDp(Object name) {
        return tableValue(BADGE_SIZES, name);
    }
    public static Object pageHeaderDp(Object name) {
        return tableValue(PAGE_HEADER_HEIGHTS, name);
    }
    public static Object readingColumnDp(Object name) {
        return tableValue(READING_COLUMN_WIDTHS, name);
    }
    public static Object normalizeHallCode(Object value) {
        String s = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s_-]+", "");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("^([A-Z])(\\d{1,3})$").matcher(s);
        String letter;
        int number;
        if (m.matches()) {
            letter = m.group(1);
            number = Integer.parseInt(m.group(2));
        } else {
            m = java.util.regex.Pattern
                    .compile("^(\\d{1,3})([A-Z])$").matcher(s);
            if (!m.matches()) return "";
            number = Integer.parseInt(m.group(1));
            letter = m.group(2);
        }
        if (number < 1 || number > 999) return "";
        return letter + number;
    }
    public static Object isValidHallCode(Object value) {
        return !text(normalizeHallCode(value)).isEmpty();
    }
    public static Object hallCodeNumber(Object value) {
        String hall = text(normalizeHallCode(value));
        return hall.isEmpty() ? -1L
                : (long) Integer.parseInt(hall.substring(1));
    }
    public static Object walkingLabel(Object kilometers) {
        double v = num(kilometers);
        if (v < 0 || v > 60) return "غير محسوبة";
        if (v <= 2) return "قصيرة";
        if (v <= 6) return "متوسطة";
        if (v <= 12) return "طويلة";
        return "ماراثونية";
    }
    public static Object walkingLeft(Object kilometers) {
        return round1(10 - num(kilometers));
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
    public static Object kidsDrawingSessionsLeft(Object total,
                                          Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object kidsDrawingSessionPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object cityBikeTotal(Object hours,
                                           Object pricePerHour,
                                           Object bikes) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(bikes)));
    }
    public static Object cityBikeShare(Object hours,
                                           Object pricePerHour,
                                           Object bikes) {
        if (num(bikes) <= 0) return 0L;
        return round2(num(cityBikeTotal(hours, pricePerHour,
                bikes)) / num(bikes));
    }
    public static Object libraryLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object libraryPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object chessMatchesLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object chessMatchPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object studyRoomTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object studyRoomBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(studyRoomTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object oasisTripTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object oasisPassengerShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(oasisTripTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object futsalTotal(Object hours,
                                     Object pricePerHour,
                                     Object courts) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(courts)));
    }
    public static Object futsalShare(Object hours,
                                     Object pricePerHour,
                                     Object courts) {
        if (num(courts) <= 0) return 0L;
        return round2(num(futsalTotal(hours, pricePerHour,
                courts)) / num(courts));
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
    public static Object schoolItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object schoolKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object deskDrawersLeft(Object items) {
        return leftTotals(items, "أدراج", "مرتبة",
                "drawers", "sorted")[0];
    }
    public static Object deskDrawerPercent(Object items) {
        long[] t = leftTotals(items, "أدراج", "مرتبة",
                "drawers", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object coloringItemsMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object coloringStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object novelChaptersLeft(Object items) {
        return leftTotals(items, "فصول", "قرئت",
                "chapters", "read")[0];
    }
    public static Object novelPercent(Object items) {
        long[] t = leftTotals(items, "فصول", "قرئت",
                "chapters", "read");
        return percent(t[1], t[2]);
    }
    public static Object toysLeftCount(Object items) {
        return leftTotals(items, "ألعاب", "مرتبة",
                "toys", "sorted")[0];
    }
    public static Object toysSortingPercent(Object items) {
        long[] t = leftTotals(items, "ألعاب", "مرتبة",
                "toys", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object fishingItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object fishingKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object bicycleChecksOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object bicycleNextCheck(Object items) {
        long best = Long.MAX_VALUE;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم")))
                best = Math.min(best,
                        (int) num(r.get("أيام_باقية")));
        return best == Long.MAX_VALUE ? -1L : best;
    }
    public static Object androidAwComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_توزيع_أعمار_فئات",
            "رسم_مقارنة_قبل_بعد",
            "رسم_تقدم_إتقان_مهارة",
            "رسم_حرارة_نشاط_أسبوعي",
            "منتقي_تباعد_شبكة_بطاقات",
            "منتقي_حجم_شارة_تنبيه",
            "منتقي_ارتفاع_ترويسة_صفحة",
            "منتقي_عرض_عمود_قراءة",
            "حقل_رمز_قاعة_محاضرة",
            "حقل_مسافة_مشي_يدوية",
            "بطاقة_دورة_رسم_أطفال",
            "لوحة_تجهيز_حقيبة_مدرسة",
            "بطاقة_استئجار_عجلة_مدينة",
            "لوحة_تنظيم_أدراج_مكتب",
            "بطاقة_اشتراك_مكتبة_حي",
            "لوحة_جرد_خامات_تلوين",
            "بطاقة_عضوية_شطرنج_حي",
            "لوحة_متابعة_قراءة_رواية",
            "بطاقة_حجز_غرفة_مذاكرة",
            "لوحة_ترتيب_ألعاب_أطفال",
            "بطاقة_رحلة_واحة",
            "لوحة_تجهيز_عدة_صيد",
            "بطاقة_حجز_ملعب_خماسي",
            "لوحة_فحص_عجلة_هوائية"};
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
    private static List<Map<String, Object>> validateAge(
            Object value) {
        List<Map<String, Object>> rows = namedItems(value, 2, 12,
                "رسم_توزيع_أعمار_فئات", new String[][]{
                {"عدد", "count", "0"}});
        long total = (Long) ageTotal(rows);
        if (total <= 0)
            throw new RuntimeException(
                    "توزيع الأعمار لازم إجمالي موجب");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : rows) {
            double count = num(r.get("عدد"));
            if (count < 0)
                throw new RuntimeException(
                        "عدد فئة الأعمار ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("عدد", norm(count));
            e.put("إجمالي", total);
            e.put("نسبة", ageShare(count, total));
            e.put("تراكمي", ageShare(cumulative, total));
            e.put("وصف", ageBandLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateBeforeAfter(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_مقارنة_قبل_بعد", new String[][]{
                {"قبل", "before", "0"},
                {"بعد", "after", "0"}})) {
            double before = num(r.get("قبل"));
            double after = num(r.get("بعد"));
            if (before < 0 || after < 0)
                throw new RuntimeException(
                        "قيم قبل وبعد ماينفعش تكون سالبة");
            if (before == 0 && after == 0)
                throw new RuntimeException(
                        "عنصر قبل وبعد لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("قبل", norm(before));
            e.put("بعد", norm(after));
            e.put("فرق", beforeAfterDiff(before, after));
            e.put("نسبة_تغير", beforeAfterPercent(before, after));
            e.put("اتجاه", beforeAfterDirection(before, after));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateMastery(
            Object value) {
        List<Map<String, Object>> rows = namedItems(value, 2, 12,
                "رسم_تقدم_إتقان_مهارة", new String[][]{
                {"دقة", "accuracy", "0"}});
        double first = num(rows.get(0).get("دقة"));
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double accuracy = num(r.get("دقة"));
            if (accuracy < 0 || accuracy > 100)
                throw new RuntimeException(
                        "دقة إتقان المهارة لازم 0..100");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("دقة", norm(accuracy));
            e.put("تحسن_عن_أول", masteryGain(first, accuracy));
            e.put("مستوى", masteryLevel(accuracy));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateHeat(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_حرارة_نشاط_أسبوعي", new String[][]{
                {"صباح", "morning", "0"},
                {"مساء", "evening", "0"}})) {
            double morning = num(r.get("صباح"));
            double evening = num(r.get("مساء"));
            if (morning < 0 || evening < 0)
                throw new RuntimeException(
                        "نشاط الصباح والمساء ماينفعش يكون سالباً");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("صباح", norm(morning));
            e.put("مساء", norm(evening));
            e.put("مجموع", heatDayTotal(morning, evening));
            e.put("حصة_صباح", heatMorningShare(morning, evening));
            e.put("حالة", heatDayState(morning, evening));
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
    private static List<Map<String, Object>> validateSchoolBag(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_حقيبة_مدرسة",
                "عدد", "جاهز", "count", "ready", "5",
                "عدد أغراض المدرسة لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateDeskDrawer(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_أدراج_مكتب",
                "أدراج", "مرتبة", "drawers", "sorted", "6",
                "أدراج المكتب لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateColoring(
            Object value) {
        return validateProgress(value, "لوحة_جرد_خامات_تلوين",
                "عدد", "متوفر", "count", "available", "10",
                "عدد خامات التلوين لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateNovel(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_قراءة_رواية",
                "فصول", "قرئت", "chapters", "read", "24",
                "فصول الرواية لازم موجبة والمقروءة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateToys(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_ألعاب_أطفال",
                "ألعاب", "مرتبة", "toys", "sorted", "20",
                "ألعاب الأطفال لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateFishing(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_صيد",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض الصيد لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateBicycleCheck(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_فحص_عجلة_هوائية", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام فحص العجلة لازم -365..730");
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
    public static Object ageDistributionChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_توزيع_أعمار_فئات",
                "apps", "توزيع أعمار الفئات", 260,
                SahlWaveAW::validateAge,
                (canvas, c, w, h, rows) -> {
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 58);
                    float rowH = (h - dp(c, 16))
                            / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float y = dp(c, 8) + i * rowH;
                        float barH = Math.min(dp(c, 22), rowH - 8);
                        Paint track = paint(0xFFE8ECEF, 1);
                        track.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                right, y + barH), dp(c, 7),
                                dp(c, 7), track);
                        float shareW = (float) (num(r.get("نسبة"))
                                / 100.0) * (right - left);
                        Paint bar = paint(
                                PALETTE[i % PALETTE.length], 1);
                        bar.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + shareW, y + barH),
                                dp(c, 7), dp(c, 7), bar);
                        drawText(canvas, c, text(r.get("اسم")),
                                labelW, y + barH - dp(c, 5),
                                SahlUI.TEXT, true, Paint.Align.RIGHT);
                        drawText(canvas, c,
                                text(r.get("نسبة")) + "%",
                                w - dp(c, 4), y + barH - dp(c, 5),
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object ageDistributionValue(Object view) {
        return chartValue(view, "رسم_توزيع_أعمار_فئات",
                "قيمة_توزيع_أعمار");
    }
    public static Object updateAgeDistribution(Object view,
                                               Object data) {
        return chartUpdate(view, data, "رسم_توزيع_أعمار_فئات",
                "حدث_توزيع_أعمار", SahlWaveAW::validateAge);
    }
    public static Object ageBiggestBand(Object view) {
        return chartMetric(view, "رسم_توزيع_أعمار_فئات",
                "أكبر_فئة_عمرية", "نسبة", false);
    }

    public static Object beforeAfterCompareChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_مقارنة_قبل_بعد",
                "arrow_upward", "مقارنة قبل وبعد", 260,
                SahlWaveAW::validateBeforeAfter,
                (canvas, c, w, h, rows) -> {
                    double max = 1;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max, Math.max(
                                num(r.get("قبل")),
                                num(r.get("بعد"))));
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
                        float beforeW = (float) (num(r.get("قبل"))
                                / max) * (right - left);
                        float afterW = (float) (num(r.get("بعد"))
                                / max) * (right - left);
                        Paint before = paint(0xFFB8C4CC, 1);
                        before.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + beforeW, y + barH),
                                dp(c, 5), dp(c, 5), before);
                        Paint after = paint(
                                num(r.get("فرق")) >= 0
                                        ? PALETTE[2] : PALETTE[1], 1);
                        after.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left,
                                y + barH + dp(c, 3),
                                left + afterW,
                                y + barH * 2 + dp(c, 3)),
                                dp(c, 5), dp(c, 5), after);
                        drawText(canvas, c, text(r.get("اسم")),
                                labelW, y + barH * 2,
                                SahlUI.TEXT, true, Paint.Align.RIGHT);
                        drawText(canvas, c,
                                text(r.get("نسبة_تغير")) + "%",
                                w - dp(c, 4), y + barH * 2,
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object beforeAfterValue(Object view) {
        return chartValue(view, "رسم_مقارنة_قبل_بعد",
                "قيمة_قبل_بعد");
    }
    public static Object updateBeforeAfter(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مقارنة_قبل_بعد",
                "حدث_قبل_بعد", SahlWaveAW::validateBeforeAfter);
    }
    public static Object beforeAfterBest(Object view) {
        return chartMetric(view, "رسم_مقارنة_قبل_بعد",
                "أكبر_تحسن_قبل_بعد", "فرق", false);
    }

    public static Object masteryProgressChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_تقدم_إتقان_مهارة",
                "bolt", "تقدم إتقان المهارة", 260,
                SahlWaveAW::validateMastery,
                (canvas, c, w, h, rows) -> {
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 10);
                    float right = w - dp(c, 58);
                    float top = dp(c, 14);
                    float bottom = h - dp(c, 26);
                    Paint axis = paint(0xFFB8C4CC, dp(c, 1.5f));
                    canvas.drawLine(left, bottom, right, bottom,
                            axis);
                    float step = rows.size() > 1
                            ? (right - left) / (rows.size() - 1)
                            : 0;
                    float prevX = 0, prevY = 0;
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float x = rows.size() > 1
                                ? left + i * step
                                : (left + right) / 2f;
                        float y = bottom - (float) (num(
                                r.get("دقة")) / 100.0)
                                * (bottom - top);
                        if (i > 0)
                            canvas.drawLine(prevX, prevY, x, y,
                                    paint(PALETTE[0], dp(c, 3)));
                        Paint dot = paint(
                                PALETTE[i % PALETTE.length], 1);
                        dot.setStyle(Paint.Style.FILL);
                        canvas.drawCircle(x, y, dp(c, 7), dot);
                        Paint inner = paint(0xFFFFFFFF, 1);
                        inner.setStyle(Paint.Style.FILL);
                        canvas.drawCircle(x, y, dp(c, 3), inner);
                        drawText(canvas, c, text(r.get("اسم")),
                                x, h - dp(c, 6), SahlUI.TEXT,
                                true, Paint.Align.CENTER);
                        drawText(canvas, c,
                                text(r.get("دقة")) + "%",
                                x, y - dp(c, 12), SahlUI.TEXT_DIM,
                                false, Paint.Align.CENTER);
                        prevX = x;
                        prevY = y;
                    }
                });
    }
    public static Object masteryValue(Object view) {
        return chartValue(view, "رسم_تقدم_إتقان_مهارة",
                "قيمة_إتقان_مهارة");
    }
    public static Object updateMastery(Object view, Object data) {
        return chartUpdate(view, data, "رسم_تقدم_إتقان_مهارة",
                "حدث_إتقان_مهارة", SahlWaveAW::validateMastery);
    }
    public static Object masteryTop(Object view) {
        return chartMetric(view, "رسم_تقدم_إتقان_مهارة",
                "أعلى_دقة_إتقان", "دقة", false);
    }

    public static Object weeklyHeatChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_حرارة_نشاط_أسبوعي",
                "favorite", "حرارة النشاط الأسبوعي", 260,
                SahlWaveAW::validateHeat,
                (canvas, c, w, h, rows) -> {
                    double max = 1;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max, num(r.get("مجموع")));
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 58);
                    float rowH = (h - dp(c, 16))
                            / (float) rows.size();
                    for (int i = 0; i < rows.size(); i++) {
                        Map<String, Object> r = rows.get(i);
                        float y = dp(c, 8) + i * rowH;
                        float barH = Math.min(dp(c, 22), rowH - 8);
                        float morningW = (float) (num(
                                r.get("صباح")) / max)
                                * (right - left);
                        float eveningW = (float) (num(
                                r.get("مساء")) / max)
                                * (right - left);
                        Paint morning = paint(PALETTE[1], 1);
                        morning.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + morningW, y + barH),
                                dp(c, 6), dp(c, 6), morning);
                        Paint evening = paint(PALETTE[0], 1);
                        evening.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(
                                left + morningW, y,
                                left + morningW + eveningW,
                                y + barH), dp(c, 6), dp(c, 6),
                                evening);
                        drawText(canvas, c, text(r.get("اسم")),
                                labelW, y + barH - dp(c, 5),
                                SahlUI.TEXT, true, Paint.Align.RIGHT);
                        drawText(canvas, c, text(r.get("مجموع")),
                                w - dp(c, 4), y + barH - dp(c, 5),
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object weeklyHeatValue(Object view) {
        return chartValue(view, "رسم_حرارة_نشاط_أسبوعي",
                "قيمة_حرارة_نشاط");
    }
    public static Object updateWeeklyHeat(Object view, Object data) {
        return chartUpdate(view, data, "رسم_حرارة_نشاط_أسبوعي",
                "حدث_حرارة_نشاط", SahlWaveAW::validateHeat);
    }
    public static Object weeklyBusiestDay(Object view) {
        return chartMetric(view, "رسم_حرارة_نشاط_أسبوعي",
                "أنشط_يوم_أسبوع", "مجموع", false);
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
    public static Object gridSpacingPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_تباعد_شبكة_بطاقات",
                "tune", GRID_SPACINGS);
    }
    public static Object gridSpacingValue(Object view) {
        return optionValue(view, "منتقي_تباعد_شبكة_بطاقات",
                "قيمة_تباعد_شبكة");
    }
    public static Object setGridSpacing(Object view,
                                            Object value) {
        return setOption(view, "منتقي_تباعد_شبكة_بطاقات",
                "عين_تباعد_شبكة", GRID_SPACINGS, value);
    }
    public static Object gridSpacingOf(Object view) {
        return gridSpacingDp(gridSpacingValue(view));
    }
    public static Object badgeSizePicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_شارة_تنبيه",
                "menu", BADGE_SIZES);
    }
    public static Object badgeSizeValue(Object view) {
        return optionValue(view, "منتقي_حجم_شارة_تنبيه",
                "قيمة_شارة_تنبيه");
    }
    public static Object setBadgeSize(Object view, Object value) {
        return setOption(view, "منتقي_حجم_شارة_تنبيه",
                "عين_شارة_تنبيه", BADGE_SIZES, value);
    }
    public static Object badgeSizeOf(Object view) {
        return badgeSizeDp(badgeSizeValue(view));
    }
    public static Object pageHeaderHeightPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_ارتفاع_ترويسة_صفحة",
                "apps", PAGE_HEADER_HEIGHTS);
    }
    public static Object pageHeaderValue(Object view) {
        return optionValue(view, "منتقي_ارتفاع_ترويسة_صفحة",
                "قيمة_ترويسة_صفحة");
    }
    public static Object setPageHeader(Object view, Object value) {
        return setOption(view, "منتقي_ارتفاع_ترويسة_صفحة",
                "عين_ترويسة_صفحة", PAGE_HEADER_HEIGHTS, value);
    }
    public static Object pageHeaderOf(Object view) {
        return pageHeaderDp(pageHeaderValue(view));
    }
    public static Object readingColumnPicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_عرض_عمود_قراءة",
                "menu", READING_COLUMN_WIDTHS);
    }
    public static Object readingColumnValue(Object view) {
        return optionValue(view, "منتقي_عرض_عمود_قراءة",
                "قيمة_عمود_قراءة");
    }
    public static Object setReadingColumn(Object view, Object value) {
        return setOption(view, "منتقي_عرض_عمود_قراءة",
                "عين_عمود_قراءة", READING_COLUMN_WIDTHS, value);
    }
    public static Object readingColumnOf(Object view) {
        return readingColumnDp(readingColumnValue(view));
    }

    // ---------------- حقول ----------------
    public static Object lectureHallInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رمز_قاعة_محاضرة";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeHallCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز القاعة لازم بصيغة H12");
        LinearLayout box = card(parent, false, kind, "star", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c, value, "H12",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        LinearLayout content = content(m);
        content.addView(input, SahlUI.lp(content, 4));
        TextView status = label(c, value.isEmpty()
                ? "تنسيق شكلي بس، مش حجز ولا تحقق من جامعة"
                : "صيغة صحيحة: " + value, 13f, SahlUI.TEXT_DIM,
                false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            String v = text(m.get("value"));
            if (!input.getText().toString().equals(v))
                input.setText(v);
            status.setText(v.isEmpty()
                    ? "تنسيق شكلي بس، مش حجز ولا تحقق من جامعة"
                    : "صيغة صحيحة: " + v);
        });
        actionButton(content, "تأكيد الرمز", true, () -> {
            String typed = input.getText().toString().trim();
            String normalized = typed.isEmpty() ? ""
                    : text(normalizeHallCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم H12");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object hallCodeValue(Object view) {
        return handle(view, "حقل_رمز_قاعة_محاضرة",
                "قيمة_رمز_قاعة").get("value");
    }
    public static Object setHallCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_قاعة_محاضرة",
                "عين_رمز_قاعة");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeHallCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رمز القاعة لازم بصيغة H12");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object hallCodeValid(Object view) {
        return isValidHallCode(hallCodeValue(view));
    }
    private static Object parseWalking(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "مسافة المشي لازم رقماً بين 0 و60");
        double v = num(value);
        if (v < 0 || v > 60)
            throw new RuntimeException(
                    "مسافة المشي اليدوية لازم 0..60");
        return norm(v);
    }
    private static Map<String, Object> walkingDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", walkingLabel(v));
            out.put("باقي", walkingLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object manualWalkingInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_مسافة_مشي_يدوية";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseWalking(rest[1]) : null;
        LinearLayout box = card(parent, false, kind, "apps", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c,
                value == null ? "" : text(value), "4.5",
                InputType.TYPE_CLASS_NUMBER
                        | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        LinearLayout content = content(m);
        content.addView(input, SahlUI.lp(content, 4));
        TextView status = label(c, "الوصف: "
                + text(walkingDict(value).get("وصف"))
                + " — مسافة يدوية، مش عداد خطوات", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(walkingDict(v).get("وصف"))
                    + " — مسافة يدوية، مش عداد خطوات");
        });
        actionButton(content, "تأكيد المسافة", true, () -> {
            try {
                Object parsed = parseWalking(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, walkingDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object walkingDistanceValue(Object view) {
        return walkingDict(handle(view, "حقل_مسافة_مشي_يدوية",
                "قيمة_مسافة_مشي").get("value"));
    }
    public static Object setWalkingDistance(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_مسافة_مشي_يدوية",
                "عين_مسافة_مشي");
        Object parsed = parseWalking(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, walkingDict(parsed));
        }
        return walkingDict(parsed);
    }
    public static Object walkingLabelOf(Object view) {
        return walkingDistanceValue(view) instanceof Map
                ? ((Map<?, ?>) walkingDistanceValue(view)).get("وصف")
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


    public static Object schoolKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_حقيبة_مدرسة",
                "apps", "تجهيز حقيبة مدرسة",
                SahlWaveAW::validateSchoolBag,
                items -> "ناقص: " + text(schoolItemsMissing(items)) + " غرض — جاهز " + text(schoolKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object schoolKitValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_حقيبة_مدرسة", "قيمة_حقيبة_مدرسة");
    }
    public static Object prepareSchoolItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_حقيبة_مدرسة", "جهز_غرض_مدرسة",
                "جاهز", "عدد", SahlWaveAW::validateSchoolBag);
    }
    public static Object schoolKitMissingOf(Object view) {
        return schoolItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_حقيبة_مدرسة", "ناقص_حقيبة_مدرسة_لوحة")));
    }

    public static Object deskDrawerBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_أدراج_مكتب",
                "home", "تنظيم أدراج مكتب",
                SahlWaveAW::validateDeskDrawer,
                items -> "باقي: " + text(deskDrawersLeft(items)) + " درج — مرتب " + text(deskDrawerPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("أدراج")),
                "رتب درج",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("أدراج")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object deskDrawerValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_أدراج_مكتب", "قيمة_أدراج_مكتب");
    }
    public static Object sortDeskDrawer(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_أدراج_مكتب", "رتب_درج_مكتب",
                "مرتبة", "أدراج", SahlWaveAW::validateDeskDrawer);
    }
    public static Object deskDrawerLeftOf(Object view) {
        return deskDrawersLeft(chartRows(handle(view,
                "لوحة_تنظيم_أدراج_مكتب", "باقي_أدراج_لوحة")));
    }

    public static Object coloringSuppliesBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_خامات_تلوين",
                "edit", "جرد خامات تلوين",
                SahlWaveAW::validateColoring,
                items -> "ناقص: " + text(coloringItemsMissing(items)) + " خامة — متوفر " + text(coloringStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر خامة",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object coloringValue(Object view) {
        return boardValue(view, "لوحة_جرد_خامات_تلوين", "قيمة_خامات_تلوين");
    }
    public static Object stockColoringItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_خامات_تلوين", "وفر_خامة_تلوين",
                "متوفر", "عدد", SahlWaveAW::validateColoring);
    }
    public static Object coloringMissingOf(Object view) {
        return coloringItemsMissing(chartRows(handle(view,
                "لوحة_جرد_خامات_تلوين", "ناقص_خامات_تلوين_لوحة")));
    }

    public static Object novelReadingBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_قراءة_رواية",
                "apps", "متابعة قراءة رواية",
                SahlWaveAW::validateNovel,
                items -> "باقي: " + text(novelChaptersLeft(items)) + " فصل — قرئت " + text(novelPercent(items)) + "%",
                item -> text(item.get("قرئت")) + "/" + text(item.get("فصول")),
                "اقرأ فصل",
                item -> item.put("قرئت", (long) Math.min(
                        (int) num(item.get("فصول")),
                        (int) num(item.get("قرئت")) + 1)));
    }
    public static Object novelBoardValue(Object view) {
        return boardValue(view, "لوحة_متابعة_قراءة_رواية", "قيمة_قراءة_رواية");
    }
    public static Object advanceNovelChapter(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_قراءة_رواية", "تقدم_فصل_رواية",
                "قرئت", "فصول", SahlWaveAW::validateNovel);
    }
    public static Object novelBoardLeftOf(Object view) {
        return novelChaptersLeft(chartRows(handle(view,
                "لوحة_متابعة_قراءة_رواية", "باقي_فصول_رواية_لوحة")));
    }

    public static Object toysBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_ألعاب_أطفال",
                "favorite", "ترتيب ألعاب أطفال",
                SahlWaveAW::validateToys,
                items -> "باقي: " + text(toysLeftCount(items)) + " لعبة — مرتب " + text(toysSortingPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("ألعاب")),
                "رتب لعبة",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("ألعاب")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object toysValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_ألعاب_أطفال", "قيمة_ألعاب_أطفال");
    }
    public static Object sortToy(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_ألعاب_أطفال", "رتب_لعبة_طفل",
                "مرتبة", "ألعاب", SahlWaveAW::validateToys);
    }
    public static Object toysLeftOf(Object view) {
        return toysLeftCount(chartRows(handle(view,
                "لوحة_ترتيب_ألعاب_أطفال", "باقي_ألعاب_لوحة")));
    }

    public static Object fishingKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_صيد",
                "bolt", "تجهيز عدة صيد",
                SahlWaveAW::validateFishing,
                items -> "ناقص: " + text(fishingItemsMissing(items)) + " غرض — جاهز " + text(fishingKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object fishingValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_صيد", "قيمة_عدة_صيد");
    }
    public static Object prepareFishingItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_صيد", "جهز_غرض_صيد",
                "جاهز", "عدد", SahlWaveAW::validateFishing);
    }
    public static Object fishingMissingOf(Object view) {
        return fishingItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_صيد", "ناقص_عدة_صيد_لوحة")));
    }

    public static Object bicycleCheckBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_فحص_عجلة_هوائية",
                "build", "فحص عجلة هوائية",
                SahlWaveAW::validateBicycleCheck,
                items -> "متأخرة: "
                        + text(bicycleChecksOverdue(items))
                        + " — الأقرب بعد "
                        + text(bicycleNextCheck(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object bicycleCheckValue(Object view) {
        return boardValue(view, "لوحة_فحص_عجلة_هوائية",
                "قيمة_فحص_عجلة");
    }
    public static Object toggleBicycleCheckDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_فحص_عجلة_هوائية", "بدل_تم_فحص_عجلة",
                SahlWaveAW::validateBicycleCheck);
    }
    public static Object bicycleOverdueOf(Object view) {
        return bicycleChecksOverdue(chartRows(handle(view,
                "لوحة_فحص_عجلة_هوائية",
                "متأخرات_فحص_عجلة_لوحة")));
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
            case "بطاقة_دورة_رسم_أطفال":
                if (num(s.get("لقاءات")) <= 0)
                    throw new RuntimeException(
                            "لقاءات دورة الرسم لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("لقاءات")))
                    throw new RuntimeException(
                            "لقاءات دورة الرسم المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دورة الرسم ماينفعش سالباً");
                break;
            case "بطاقة_استئجار_عجلة_مدينة":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 24)
                    throw new RuntimeException(
                            "ساعات استئجار العجلة لازم 1..24");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("عجل")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة العجلة وعددها لازم موجبين");
                break;
            case "بطاقة_اشتراك_مكتبة_حي":
                if (num(s.get("زيارات")) <= 0)
                    throw new RuntimeException(
                            "زيارات مكتبة الحي لازم تكون موجبة");
                if (num(s.get("استخدم")) < 0
                        || num(s.get("استخدم"))
                                > num(s.get("زيارات")))
                    throw new RuntimeException(
                            "زيارات مكتبة الحي المستخدمة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر اشتراك مكتبة الحي ماينفعش سالباً");
                break;
            case "بطاقة_عضوية_شطرنج_حي":
                if (num(s.get("مباريات")) <= 0)
                    throw new RuntimeException(
                            "مباريات عضوية الشطرنج لازم تكون موجبة");
                if (num(s.get("لعب")) < 0
                        || num(s.get("لعب"))
                                > num(s.get("مباريات")))
                    throw new RuntimeException(
                            "مباريات عضوية الشطرنج الملعوبة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر عضوية الشطرنج ماينفعش سالباً");
                break;
            case "بطاقة_حجز_غرفة_مذاكرة":
                if (num(s.get("مقاعد")) < 1
                        || num(s.get("مقاعد")) > 20)
                    throw new RuntimeException(
                            "مقاعد غرفة المذاكرة لازم 1..20");
                if (num(s.get("سعر_مقعد")) < 0)
                    throw new RuntimeException(
                            "سعر مقعد غرفة المذاكرة ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                studyRoomTotal(
                                        s.get("مقاعد"),
                                        s.get("سعر_مقعد"))))
                    throw new RuntimeException(
                            "عربون غرفة المذاكرة لازم بين صفر والإجمالي");
                break;
            case "بطاقة_رحلة_واحة":
                if (num(s.get("ركاب")) < 1
                        || num(s.get("ركاب")) > 60)
                    throw new RuntimeException(
                            "ركاب رحلة الواحة لازم 1..60");
                if (num(s.get("سعر_راكب")) < 0
                        || num(s.get("وجبات")) < 0
                        || num(s.get("سعر_وجبة")) < 0)
                    throw new RuntimeException(
                            "أسعار رحلة الواحة ووجباتها ماينفعش سالبة");
                break;
            case "بطاقة_حجز_ملعب_خماسي":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 12)
                    throw new RuntimeException(
                            "ساعات حجز الملعب لازم 1..12");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("ملاعب")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة الملعب وعدد الملاعب لازم موجبين");
                break;
            default:
                break;
        }
    }

    private static Map<String, Object> kidsDrawingValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("لقاءات", (long) (int) num(s.get("لقاءات")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", kidsDrawingSessionsLeft(s.get("لقاءات"),
                s.get("حضر")));
        out.put("سعر_لقاء", kidsDrawingSessionPrice(s.get("سعر"),
                s.get("لقاءات")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("لقاءات"))));
        return out;
    }
    public static Object kidsDrawingCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_دورة_رسم_أطفال",
                "edit",
                new String[]{"لقاءات", "حضر", "سعر"},
                new Object[]{10L, 0L, 0L},
                SahlWaveAW::kidsDrawingValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("لقاءات")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " لقاء — سعر اللقاء "
                            + text(v.get("سعر_لقاء")) + " ج.م"},
                "نسبة", "احضر لقاء رسم",
                incrementField("حضر", "لقاءات"), false);
    }
    public static Object kidsDrawingValue(Object view) {
        return kidsDrawingValueOf(cardState(handle(view,
                "بطاقة_دورة_رسم_أطفال", "قيمة_رسم_أطفال")));
    }
    public static Object attendKidsDrawing(Object view) {
        return cardAct(view, "بطاقة_دورة_رسم_أطفال",
                "احضر_لقاء_رسم", SahlWaveAW::kidsDrawingValueOf,
                incrementField("حضر", "لقاءات"), false);
    }
    public static Object kidsDrawingLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_دورة_رسم_أطفال", "باقي_لقاءات_رسم_بطاقة"));
        return kidsDrawingSessionsLeft(s.get("لقاءات"), s.get("حضر"));
    }

    private static Map<String, Object> cityBikeValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("عجل", (long) (int) num(s.get("عجل")));
        out.put("إجمالي", cityBikeTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("عجل")));
        out.put("نصيب_عجلة", cityBikeShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("عجل")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object cityBikeCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_استئجار_عجلة_مدينة",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "عجل", "جاهز"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveAW::cityBikeValueOf,
                (s, v) -> new String[]{
                    text(v.get("عجل")) + " عجلة لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب العجلة "
                            + text(v.get("نصيب_عجلة")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية العجلة",
                toggleField("جاهز"), true);
    }
    public static Object cityBikeValue(Object view) {
        return cityBikeValueOf(cardState(handle(view,
                "بطاقة_استئجار_عجلة_مدينة", "قيمة_استئجار_عجلة")));
    }
    public static Object toggleCityBikeReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_عجلة_مدينة",
                "بدل_جاهزية_عجلة", SahlWaveAW::cityBikeValueOf,
                toggleField("جاهز"), true);
    }
    public static Object cityBikeTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_استئجار_عجلة_مدينة", "إجمالي_عجلة_بطاقة"));
        return cityBikeTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("عجل"));
    }

    private static Map<String, Object> neighborhoodLibraryValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("زيارات", (long) (int) num(s.get("زيارات")));
        out.put("استخدم", (long) (int) num(s.get("استخدم")));
        out.put("باقية", libraryLeft(s.get("زيارات"),
                s.get("استخدم")));
        out.put("سعر_زيارة", libraryPrice(s.get("سعر"),
                s.get("زيارات")));
        out.put("نسبة", percent(num(s.get("استخدم")),
                num(s.get("زيارات"))));
        return out;
    }
    public static Object neighborhoodLibraryCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_اشتراك_مكتبة_حي",
                "apps",
                new String[]{"زيارات", "استخدم", "سعر"},
                new Object[]{24L, 0L, 0L},
                SahlWaveAW::neighborhoodLibraryValueOf,
                (s, v) -> new String[]{
                    "استخدم " + text(v.get("استخدم")) + " من "
                            + text(v.get("زيارات")) + " زيارة",
                    "باقي " + text(v.get("باقية"))
                            + " زيارة — سعر الزيارة "
                            + text(v.get("سعر_زيارة")) + " ج.م"},
                "نسبة", "استخدم زيارة مكتبة",
                incrementField("استخدم", "زيارات"), false);
    }
    public static Object neighborhoodLibraryValue(Object view) {
        return neighborhoodLibraryValueOf(cardState(handle(view,
                "بطاقة_اشتراك_مكتبة_حي", "قيمة_مكتبة_حي")));
    }
    public static Object useLibraryVisit(Object view) {
        return cardAct(view, "بطاقة_اشتراك_مكتبة_حي",
                "استخدم_زيارة_مكتبة", SahlWaveAW::neighborhoodLibraryValueOf,
                incrementField("استخدم", "زيارات"), false);
    }
    public static Object neighborhoodLibraryLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_اشتراك_مكتبة_حي",
                "باقي_زيارات_مكتبة_بطاقة"));
        return libraryLeft(s.get("زيارات"), s.get("استخدم"));
    }

    private static Map<String, Object> chessValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مباريات", (long) (int) num(s.get("مباريات")));
        out.put("لعب", (long) (int) num(s.get("لعب")));
        out.put("باقية", chessMatchesLeft(s.get("مباريات"),
                s.get("لعب")));
        out.put("سعر_مباراة", chessMatchPrice(s.get("سعر"),
                s.get("مباريات")));
        out.put("نسبة", percent(num(s.get("لعب")),
                num(s.get("مباريات"))));
        return out;
    }
    public static Object chessMembershipCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_عضوية_شطرنج_حي",
                "apps",
                new String[]{"مباريات", "لعب", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveAW::chessValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("لعب")) + " من "
                            + text(v.get("مباريات")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " مباراة — سعر المباراة "
                            + text(v.get("سعر_مباراة")) + " ج.م"},
                "نسبة", "العب مباراة شطرنج",
                incrementField("لعب", "مباريات"), false);
    }
    public static Object chessValue(Object view) {
        return chessValueOf(cardState(handle(view,
                "بطاقة_عضوية_شطرنج_حي", "قيمة_عضوية_شطرنج")));
    }
    public static Object playChessMatch(Object view) {
        return cardAct(view, "بطاقة_عضوية_شطرنج_حي",
                "العب_مباراة_شطرنج", SahlWaveAW::chessValueOf,
                incrementField("لعب", "مباريات"), false);
    }
    public static Object chessMembershipLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_عضوية_شطرنج_حي",
                "باقي_مباريات_شطرنج_بطاقة"));
        return chessMatchesLeft(s.get("مباريات"), s.get("لعب"));
    }

    private static Map<String, Object> studyRoomValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مقاعد", (long) (int) num(s.get("مقاعد")));
        out.put("إجمالي", studyRoomTotal(s.get("مقاعد"),
                s.get("سعر_مقعد")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", studyRoomBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(studyRoomTotal(s.get("مقاعد"),
                        s.get("سعر_مقعد")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object studyRoomBookingCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_غرفة_مذاكرة",
                "home",
                new String[]{"مقاعد", "سعر_مقعد", "عربون", "مؤكد"},
                new Object[]{4L, 0L, 0L, false},
                SahlWaveAW::studyRoomValueOf,
                (s, v) -> new String[]{
                    text(v.get("مقاعد")) + " مقعد — الإجمالي "
                            + text(v.get("إجمالي")) + " ج.م",
                    "عربون " + text(v.get("عربون"))
                            + " ج.م — باقي " + text(v.get("باقي"))
                            + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                "نسبة_عربون", "بدل تأكيد المذاكرة",
                toggleField("مؤكد"), true);
    }
    public static Object studyRoomValue(Object view) {
        return studyRoomValueOf(cardState(handle(view,
                "بطاقة_حجز_غرفة_مذاكرة", "قيمة_غرفة_مذاكرة")));
    }
    public static Object toggleStudyRoomConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_غرفة_مذاكرة",
                "بدل_تأكيد_مذاكرة", SahlWaveAW::studyRoomValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object studyRoomBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_غرفة_مذاكرة", "باقي_مذاكرة_بطاقة"));
        return studyRoomBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون"));
    }

    private static Map<String, Object> oasisValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ركاب", (long) (int) num(s.get("ركاب")));
        out.put("وجبات", (long) (int) num(s.get("وجبات")));
        out.put("إجمالي", oasisTripTotal(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("نصيب_راكب", oasisPassengerShare(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object oasisTripCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_رحلة_واحة",
                "favorite",
                new String[]{"ركاب", "سعر_راكب", "وجبات",
                        "سعر_وجبة", "جاهز"},
                new Object[]{4L, 0L, 0L, 0L, false},
                SahlWaveAW::oasisValueOf,
                (s, v) -> new String[]{
                    text(v.get("ركاب")) + " راكب و"
                            + text(v.get("وجبات")) + " وجبة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الراكب "
                            + text(v.get("نصيب_راكب")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية رحلة الواحة",
                toggleField("جاهز"), true);
    }
    public static Object oasisTripValue(Object view) {
        return oasisValueOf(cardState(handle(view,
                "بطاقة_رحلة_واحة", "قيمة_رحلة_واحة")));
    }
    public static Object toggleOasisReady(Object view) {
        return cardAct(view, "بطاقة_رحلة_واحة",
                "بدل_جاهزية_رحلة_واحة", SahlWaveAW::oasisValueOf,
                toggleField("جاهز"), true);
    }
    public static Object oasisTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_واحة", "إجمالي_رحلة_واحة_بطاقة"));
        return oasisTripTotal(s.get("ركاب"), s.get("سعر_راكب"),
                s.get("وجبات"), s.get("سعر_وجبة"));
    }

    private static Map<String, Object> futsalValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("ملاعب", (long) (int) num(s.get("ملاعب")));
        out.put("إجمالي", futsalTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("نصيب_ملعب", futsalShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object futsalCourtCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_ملعب_خماسي",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "ملاعب", "مؤكد"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveAW::futsalValueOf,
                (s, v) -> new String[]{
                    text(v.get("ملاعب")) + " ملعب لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الملعب "
                            + text(v.get("نصيب_ملعب")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                null, "بدل تأكيد الملعب",
                toggleField("مؤكد"), true);
    }
    public static Object futsalValue(Object view) {
        return futsalValueOf(cardState(handle(view,
                "بطاقة_حجز_ملعب_خماسي", "قيمة_ملعب_خماسي")));
    }
    public static Object toggleFutsalConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_ملعب_خماسي",
                "بدل_تأكيد_خماسي", SahlWaveAW::futsalValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object futsalTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_ملعب_خماسي", "إجمالي_ملعب_بطاقة"));
        return futsalTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("ملاعب"));
    }
}
