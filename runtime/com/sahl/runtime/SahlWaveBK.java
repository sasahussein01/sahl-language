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
 * موجة BK — أندرويد وتصميم: مصروفات مواصلات شهرية بحصة
 * وتراكمي وهدف صفحات قراءة أسبوعية ومؤشر تركيز صباحي
 * وخطوات نهار ومساء (Canvas)، منتقيات ارتفاع شريط تنقل
 * سفلي وسمك حد بطاقة ومسافة أقسام رأسية وحجم عنوان
 * صفحة رئيسي، حقلا رمز مكتبة حي شكلي وطول رف كتب
 * يدوي، وبطاقات ولوحات زجاجية (يوغا/دراجة كورنيش/عود/
 * اجتماعات/مركب نيلي/ريشة طائرة/زجاج ملون/حقيبة رحلة
 * برية/أدراج مكتب دراسة/ألوان رسم/نطق إنجليزي/بطاقات
 * بريدية/عدة رسم خارجي/بطاريات كشافات).
 * نفس دلالات wave_bk_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حصص ولا تأجير
 * ولا رحلة ولا حجز ولا فحص حقيقي؛ مؤشر التركيز وخطوات
 * النهار والمساء أرقام معطاة مش قياس تركيز فعلي ولا
 * تتبع لياقة؛ المنتقيات قيم dp معلنة، ورمز المكتبة
 * ABC123 تنسيق شكلي مش عضوية، وطول رف الكتب يدوي
 * ومرجع 120 سم معلن للمقارنة؛ الزجاج تدرج شفاف بلمعة
 * وحدود، والضبابية الحقيقية في زجاج_سائل API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveBK {
    private SahlWaveBK() {}

    private static final int[] PALETTE = {
        0xFF2F5D5A, 0xFFA67C52, 0xFF5F7355,
        0xFF7D7461, 0xFF386A6B, 0xFF718355,
        0xFF96684A, 0xFF4E6A72};
    private static final String[][] BOTTOM_NAV_HEIGHTS = {
        {"مدمجة", "56"}, {"متوازنة", "64"}, {"مريحة", "72"}, {"واسعة", "80"}};
    private static final String[][] CARD_BORDER_THICKNESSES = {
        {"رفيع", "1"}, {"متوازن", "2"}, {"سميك", "3"}, {"أسمك", "4"}};
    private static final String[][] SECTION_VERTICAL_GAPS = {
        {"مدمجة", "12"}, {"متوازنة", "16"}, {"مريحة", "20"}, {"واسعة", "28"}};
    private static final String[][] PAGE_TITLE_SIZES = {
        {"صغير", "18"}, {"متوازن", "22"}, {"كبير", "26"}, {"ضخم", "30"}};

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
            if (kind.equals(m.get("__uiBK"))) return m;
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
                    new int[]{0xD9E6EFE9, 0xCCFFFFFF, 0xD9F2EBDD});
            g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
            g.setStroke(dp(c, 1), 0xAA2F5D5A);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__uiBK", kind);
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
        List<Map<String, Object>> words = new ArrayList<>();
        List<Object> list = listOf(items);
        if (list == null) return words;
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
            words.add(row);
        }
        return words;
    }
    private static boolean truthy(Object v) {
        return v instanceof Boolean ? (Boolean) v
                : v != null && num(v) != 0;
    }
    public static Object transportSpendingTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"مبلغ", "amount", "0"}}))
            total += Math.max(0, num(r.get("مبلغ")));
        return round1(total);
    }
    public static Object transportShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total),
                num(count))) / num(total) * 100);
    }
    public static Object transportSpendingLabel(Object count, Object total) {
        double share = num(transportShare(count, total));
        if (share >= 40) return "مهيمن";
        if (share >= 25) return "كبير";
        if (share >= 12) return "متوسط";
        return "صغير";
    }
    public static Object readingPagesDiff(Object goal, Object done) {
        return round2(num(done) - num(goal));
    }
    public static Object readingPagesPercent(Object goal,
                                            Object done) {
        if (num(goal) == 0)
            return num(done) > 0 ? 100L : 0L;
        return round1((num(done) - num(goal))
                / Math.abs(num(goal)) * 100);
    }
    public static Object readingPagesDirection(Object goal,
                                              Object done) {
        if (num(done) > num(goal)) return "فوق الهدف";
        if (num(done) < num(goal)) return "تحت الهدف";
        return "مطابق";
    }
    public static Object focusGain(Object first, Object current) {
        return round1(num(current) - num(first));
    }
    public static Object focusLevel(Object index) {
        double v = num(index);
        if (v >= 90) return "ممتاز";
        if (v >= 75) return "جيد";
        if (v >= 55) return "متوسط";
        return "ضعيف";
    }
    public static Object focusAverage(Object items) {
        List<Map<String, Object>> words = namedRows(items,
                new String[][]{{"مؤشر", "index", "0"}});
        if (words.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : words)
            total += Math.max(0, Math.min(100, num(r.get("مؤشر"))));
        return round1(total / words.size());
    }
    public static Object stepsDayTotal(Object daytime, Object evening) {
        return round1(Math.max(0, num(daytime))
                + Math.max(0, num(evening)));
    }
    public static Object stepsDayShare(Object daytime,
                                          Object evening) {
        double total = num(stepsDayTotal(daytime, evening));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(daytime)) / total * 100);
    }
    public static Object stepsDayState(Object daytime, Object evening) {
        double total = num(stepsDayTotal(daytime, evening));
        if (total >= 10000) return "مرتفع";
        if (total >= 6000) return "متوسط مرتفع";
        if (total >= 3000) return "متوازن";
        return "منخفض";
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object bottomNavHeightDp(Object name) {
        return tableValue(BOTTOM_NAV_HEIGHTS, name);
    }
    public static Object cardBorderThicknessDp(Object name) {
        return tableValue(CARD_BORDER_THICKNESSES, name);
    }
    public static Object sectionVerticalGapDp(Object name) {
        return tableValue(SECTION_VERTICAL_GAPS, name);
    }
    public static Object pageTitleSizeDp(Object name) {
        return tableValue(PAGE_TITLE_SIZES, name);
    }
    public static Object normalizeNeighborhoodLibraryCode(Object value) {
        String s = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s_-]+", "");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("^([A-Z]{3})(\\d{3})$").matcher(s);
        String letter;
        int number;
        if (m.matches()) {
            letter = m.group(1);
            number = Integer.parseInt(m.group(2));
        } else {
            m = java.util.regex.Pattern
                    .compile("^(\\d{3})([A-Z]{3})$").matcher(s);
            if (!m.matches()) return "";
            number = Integer.parseInt(m.group(1));
            letter = m.group(2);
        }
        if (number < 100 || number > 999) return "";
        return letter + number;
    }
    public static Object isValidNeighborhoodLibraryCode(Object value) {
        return !text(normalizeNeighborhoodLibraryCode(value)).isEmpty();
    }
    public static Object neighborhoodLibraryCodeNumber(Object value) {
        String code = text(normalizeNeighborhoodLibraryCode(value));
        return code.isEmpty() ? -1L
                : (long) Integer.parseInt(code.substring(3));
    }
    public static Object bookshelfLengthLabel(Object centimeters) {
        double v = num(centimeters);
        if (v < 40 || v > 240) return "غير محسوبة";
        if (v <= 80) return "قصير";
        if (v <= 140) return "متوازن";
        if (v <= 200) return "طويل";
        return "طويل جداً";
    }
    public static Object bookshelfLengthLeft(Object centimeters) {
        return round1(120 - num(centimeters));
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
    public static Object cornicheBikeTotal(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(kits)));
    }
    public static Object cornicheBikeShare(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        if (num(kits) <= 0) return 0L;
        return round2(num(cornicheBikeTotal(amount, pricePerHour,
                kits)) / num(kits));
    }
    public static Object oudLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object oudPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object stainedGlassWorkshopsLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object stainedGlassWorkshopPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object meetingRoomTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object meetingRoomBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(meetingRoomTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object nileBoatTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object nileBoatPassengerShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(nileBoatTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object badmintonTotal(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(courts)));
    }
    public static Object badmintonShare(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        if (num(courts) <= 0) return 0L;
        return round2(num(badmintonTotal(amount, pricePerHour,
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
    public static Object desertTripItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object desertTripBagPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object kitchenShelvesLeft(Object items) {
        return leftTotals(items, "أدراج", "مرتبة",
                "drawers", "sorted")[0];
    }
    public static Object studyDeskDrawersPercent(Object items) {
        long[] t = leftTotals(items, "أدراج", "مرتبة",
                "drawers", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object paintingColorsMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object paintingColorsStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object pronunciationWordsLeft(Object items) {
        return leftTotals(items, "كلمات", "أتقنت",
                "words", "mastered")[0];
    }
    public static Object pronunciationPercent(Object items) {
        long[] t = leftTotals(items, "كلمات", "أتقنت",
                "words", "mastered");
        return percent(t[1], t[2]);
    }
    public static Object postcardsLeft(Object items) {
        return leftTotals(items, "بطاقات", "مرتبة",
                "postcards", "sorted")[0];
    }
    public static Object postcardsPercent(Object items) {
        long[] t = leftTotals(items, "بطاقات", "مرتبة",
                "postcards", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object sketchItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object sketchKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object flashlightBatteriesOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object flashlightBatteryNext(Object items) {
        long best = Long.MAX_VALUE;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم")))
                best = Math.min(best,
                        (int) num(r.get("أيام_باقية")));
        return best == Long.MAX_VALUE ? -1L : best;
    }
    public static Object androidBkComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_مصروفات_مواصلات_شهرية",
            "رسم_هدف_صفحات_قراءة_أسبوعية",
            "رسم_مؤشر_تركيز_صباحي",
            "رسم_خطوات_نهار_مساء",
            "منتقي_ارتفاع_شريط_تنقل_سفلي",
            "منتقي_سمك_حد_بطاقة_هادية",
            "منتقي_مسافة_أقسام_رأسية",
            "منتقي_حجم_عنوان_صفحة_رئيسي",
            "حقل_رمز_مكتبة_حي",
            "حقل_طول_رف_كتب_يدوي",
            "بطاقة_حصص_يوغا_هادية",
            "لوحة_تجهيز_حقيبة_رحلة_برية",
            "بطاقة_استئجار_دراجة_كورنيش",
            "لوحة_تنظيم_أدراج_مكتب_دراسة",
            "بطاقة_دروس_عود_مبتدئين",
            "لوحة_جرد_ألوان_رسم",
            "بطاقة_ورش_زجاج_ملون",
            "لوحة_متابعة_تدريب_نطق_إنجليزي",
            "بطاقة_تأجير_قاعة_اجتماعات_هادية",
            "لوحة_ترتيب_بطاقات_بريدية",
            "بطاقة_رحلة_مركب_نيلي",
            "لوحة_تجهيز_عدة_رسم_خارجي",
            "بطاقة_حجز_ملعب_ريشة_طائرة",
            "لوحة_فحص_بطاريات_كشافات"};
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
    private static List<Map<String, Object>> validateTransportSpending(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_مصروفات_مواصلات_شهرية", new String[][]{
                {"مبلغ", "amount", "0"}});
        double total = num(transportSpendingTotal(words));
        if (total <= 0)
            throw new RuntimeException(
                    "مصروفات المواصلات لازم إجمالي موجب");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : words) {
            double count = num(r.get("مبلغ"));
            if (count < 0)
                throw new RuntimeException(
                        "مبلغ بند المواصلات ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مبلغ", norm(count));
            e.put("إجمالي", norm(total));
            e.put("نسبة", transportShare(count, total));
            e.put("تراكمي", transportShare(cumulative, total));
            e.put("وصف", transportSpendingLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateReadingPages(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_هدف_صفحات_قراءة_أسبوعية", new String[][]{
                {"هدف", "goal", "0"},
                {"أنجز", "done", "0"}})) {
            double goal = num(r.get("هدف"));
            double done = num(r.get("أنجز"));
            if (goal < 0 || done < 0)
                throw new RuntimeException(
                        "قيم هدف الصفحات وإنجازها ماينفعش تكون سالبة");
            if (goal == 0 && done == 0)
                throw new RuntimeException(
                        "عنصر صفحات القراءة لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("هدف", norm(goal));
            e.put("أنجز", norm(done));
            e.put("فرق", readingPagesDiff(goal, done));
            e.put("نسبة_انحراف", readingPagesPercent(goal, done));
            e.put("اتجاه", readingPagesDirection(goal, done));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateFocus(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_مؤشر_تركيز_صباحي", new String[][]{
                {"مؤشر", "index", "0"}});
        double first = num(words.get(0).get("مؤشر"));
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : words) {
            double index = num(r.get("مؤشر"));
            if (index < 0 || index > 100)
                throw new RuntimeException(
                        "مؤشر التركيز لازم 0..100");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مؤشر", norm(index));
            e.put("تغير_عن_أول", focusGain(first, index));
            e.put("مستوى", focusLevel(index));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateSteps(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_خطوات_نهار_مساء", new String[][]{
                {"نهار", "daytime", "0"},
                {"مساء", "evening", "0"}})) {
            double daytime = num(r.get("نهار"));
            double evening = num(r.get("مساء"));
            if (daytime < 0 || evening < 0)
                throw new RuntimeException(
                        "خطوات النهار والمساء ماينفعش تكون سالبة");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("نهار", norm(daytime));
            e.put("مساء", norm(evening));
            e.put("مجموع", stepsDayTotal(daytime, evening));
            e.put("حصة_نهار", stepsDayShare(daytime, evening));
            e.put("حالة", stepsDayState(daytime, evening));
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
    private static List<Map<String, Object>> validateDesertTripBag(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_حقيبة_رحلة_برية",
                "عدد", "جاهز", "count", "ready", "5",
                "عدد أغراض الرحلة لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateStudyDeskDrawers(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_أدراج_مكتب_دراسة",
                "أدراج", "مرتبة", "drawers", "sorted", "6",
                "أدراج مكتب الدراسة لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validatePaintingColors(
            Object value) {
        return validateProgress(value, "لوحة_جرد_ألوان_رسم",
                "عدد", "متوفر", "count", "available", "10",
                "عدد ألوان الرسم لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validatePronunciation(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_تدريب_نطق_إنجليزي",
                "كلمات", "أتقنت", "words", "mastered", "24",
                "كلمات النطق لازم موجبة والمتقنة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validatePostcards(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_بطاقات_بريدية",
                "بطاقات", "مرتبة", "postcards", "sorted", "20",
                "بطاقات بريدية لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateSketchKit(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_رسم_خارجي",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض الرسم لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateFlashlightBattery(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_فحص_بطاريات_كشافات", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام فحص البطاريات لازم -365..730");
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
                  List<Map<String, Object>> words);
    }
    private static View chartView(Context c, int heightDp,
                                  ChartDraw draw,
                                  Map<String, Object> m) {
        View v = new View(c) {
            @Override protected void onDraw(Canvas canvas) {
                super.onDraw(canvas);
                @SuppressWarnings("unchecked")
                List<Map<String, Object>> words =
                        (List<Map<String, Object>>) m.get("value");
                if (words != null)
                    draw.draw(canvas, c, getWidth(), getHeight(),
                            words);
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
        List<Map<String, Object>> words = validator.validate(rest[0]);
        LinearLayout box = card(parent, false, kind, iconName, title);
        Map<String, Object> m = state(box);
        m.put("value", words);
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
        List<Map<String, Object>> words = validator.validate(data);
        m.put("value", words);
        redraw(m);
        fire(m, copyMaps(words));
        return copyMaps(words);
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
    public static Object transportSpendingChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_مصروفات_مواصلات_شهرية",
                "schedule", "مصروفات المواصلات الشهرية", 260,
                SahlWaveBK::validateTransportSpending,
                (canvas, c, w, h, words) -> {
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 58);
                    float rowH = (h - dp(c, 16))
                            / (float) words.size();
                    for (int i = 0; i < words.size(); i++) {
                        Map<String, Object> r = words.get(i);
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
    public static Object transportSpendingValue(Object view) {
        return chartValue(view, "رسم_مصروفات_مواصلات_شهرية",
                "قيمة_مصروفات_مواصلات");
    }
    public static Object updateTransportSpending(Object view,
                                               Object data) {
        return chartUpdate(view, data, "رسم_مصروفات_مواصلات_شهرية",
                "حدث_مصروفات_مواصلات", SahlWaveBK::validateTransportSpending);
    }
    public static Object transportSpendingBiggest(Object view) {
        return chartMetric(view, "رسم_مصروفات_مواصلات_شهرية",
                "أكبر_بند_مواصلات", "نسبة", false);
    }

    public static Object readingPagesGoalChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_هدف_صفحات_قراءة_أسبوعية",
                "arrow_upward", "هدف صفحات القراءة الأسبوعية", 260,
                SahlWaveBK::validateReadingPages,
                (canvas, c, w, h, words) -> {
                    double max = 1;
                    for (Map<String, Object> r : words)
                        max = Math.max(max, Math.max(
                                num(r.get("هدف")),
                                num(r.get("أنجز"))));
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 58);
                    float rowH = (h - dp(c, 16))
                            / (float) words.size();
                    for (int i = 0; i < words.size(); i++) {
                        Map<String, Object> r = words.get(i);
                        float y = dp(c, 8) + i * rowH;
                        float barH = Math.min(dp(c, 11),
                                rowH / 2f - 4);
                        float goalW = (float) (num(r.get("هدف"))
                                / max) * (right - left);
                        float doneW = (float) (num(r.get("أنجز"))
                                / max) * (right - left);
                        Paint goal = paint(0xFFB8C4CC, 1);
                        goal.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + goalW, y + barH),
                                dp(c, 5), dp(c, 5), goal);
                        Paint done = paint(
                                num(r.get("فرق")) >= 0
                                        ? PALETTE[2] : PALETTE[1], 1);
                        done.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left,
                                y + barH + dp(c, 3),
                                left + doneW,
                                y + barH * 2 + dp(c, 3)),
                                dp(c, 5), dp(c, 5), done);
                        drawText(canvas, c, text(r.get("اسم")),
                                labelW, y + barH * 2,
                                SahlUI.TEXT, true, Paint.Align.RIGHT);
                        drawText(canvas, c,
                                text(r.get("نسبة_انحراف")) + "%",
                                w - dp(c, 4), y + barH * 2,
                                SahlUI.TEXT_DIM, false,
                                Paint.Align.RIGHT);
                    }
                });
    }
    public static Object readingPagesValue(Object view) {
        return chartValue(view, "رسم_هدف_صفحات_قراءة_أسبوعية",
                "قيمة_هدف_صفحات");
    }
    public static Object updateReadingPages(Object view, Object data) {
        return chartUpdate(view, data, "رسم_هدف_صفحات_قراءة_أسبوعية",
                "حدث_هدف_صفحات", SahlWaveBK::validateReadingPages);
    }
    public static Object readingPagesBest(Object view) {
        return chartMetric(view, "رسم_هدف_صفحات_قراءة_أسبوعية",
                "أكبر_فرق_صفحات", "فرق", false);
    }

    public static Object morningFocusChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_مؤشر_تركيز_صباحي",
                "bolt", "مؤشر التركيز الصباحي", 260,
                SahlWaveBK::validateFocus,
                (canvas, c, w, h, words) -> {
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 10);
                    float right = w - dp(c, 58);
                    float top = dp(c, 14);
                    float bottom = h - dp(c, 26);
                    Paint axis = paint(0xFFB8C4CC, dp(c, 1.5f));
                    canvas.drawLine(left, bottom, right, bottom,
                            axis);
                    float step = words.size() > 1
                            ? (right - left) / (words.size() - 1)
                            : 0;
                    float prevX = 0, prevY = 0;
                    for (int i = 0; i < words.size(); i++) {
                        Map<String, Object> r = words.get(i);
                        float x = words.size() > 1
                                ? left + i * step
                                : (left + right) / 2f;
                        float y = bottom - (float) (num(
                                r.get("مؤشر")) / 100.0)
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
                                text(r.get("مؤشر")) + "%",
                                x, y - dp(c, 12), SahlUI.TEXT_DIM,
                                false, Paint.Align.CENTER);
                        prevX = x;
                        prevY = y;
                    }
                });
    }
    public static Object morningFocusValue(Object view) {
        return chartValue(view, "رسم_مؤشر_تركيز_صباحي",
                "قيمة_تركيز_صباحي");
    }
    public static Object updateMorningFocus(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مؤشر_تركيز_صباحي",
                "حدث_تركيز_صباحي", SahlWaveBK::validateFocus);
    }
    public static Object morningFocusTop(Object view) {
        return chartMetric(view, "رسم_مؤشر_تركيز_صباحي",
                "أعلى_تركيز_صباحي", "مؤشر", false);
    }

    public static Object dayEveningStepsChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_خطوات_نهار_مساء",
                "favorite", "خطوات النهار والمساء", 260,
                SahlWaveBK::validateSteps,
                (canvas, c, w, h, words) -> {
                    double max = 1;
                    for (Map<String, Object> r : words)
                        max = Math.max(max, num(r.get("مجموع")));
                    float labelW = dp(c, 74);
                    float left = labelW + dp(c, 8);
                    float right = w - dp(c, 58);
                    float rowH = (h - dp(c, 16))
                            / (float) words.size();
                    for (int i = 0; i < words.size(); i++) {
                        Map<String, Object> r = words.get(i);
                        float y = dp(c, 8) + i * rowH;
                        float barH = Math.min(dp(c, 22), rowH - 8);
                        float daytimeW = (float) (num(
                                r.get("نهار")) / max)
                                * (right - left);
                        float eveningW = (float) (num(
                                r.get("مساء")) / max)
                                * (right - left);
                        Paint daytime = paint(PALETTE[1], 1);
                        daytime.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + daytimeW, y + barH),
                                dp(c, 6), dp(c, 6), daytime);
                        Paint evening = paint(PALETTE[0], 1);
                        evening.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(
                                left + daytimeW, y,
                                left + daytimeW + eveningW,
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
    public static Object dayEveningStepsValue(Object view) {
        return chartValue(view, "رسم_خطوات_نهار_مساء",
                "قيمة_خطوات_يوم");
    }
    public static Object updateDayEveningSteps(Object view, Object data) {
        return chartUpdate(view, data, "رسم_خطوات_نهار_مساء",
                "حدث_خطوات_نهار_مساء", SahlWaveBK::validateSteps);
    }
    public static Object stepsPeakDay(Object view) {
        return chartMetric(view, "رسم_خطوات_نهار_مساء",
                "أعلى_خطوات_يوم", "مجموع", false);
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
    public static Object bottomNavHeightPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_ارتفاع_شريط_تنقل_سفلي",
                "tune", BOTTOM_NAV_HEIGHTS);
    }
    public static Object bottomNavHeightValue(Object view) {
        return optionValue(view, "منتقي_ارتفاع_شريط_تنقل_سفلي",
                "قيمة_ارتفاع_تنقل");
    }
    public static Object setBottomNavHeight(Object view,
                                            Object value) {
        return setOption(view, "منتقي_ارتفاع_شريط_تنقل_سفلي",
                "عين_ارتفاع_تنقل", BOTTOM_NAV_HEIGHTS, value);
    }
    public static Object bottomNavHeightOf(Object view) {
        return bottomNavHeightDp(bottomNavHeightValue(view));
    }
    public static Object cardBorderThicknessPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_سمك_حد_بطاقة_هادية",
                "menu", CARD_BORDER_THICKNESSES);
    }
    public static Object cardBorderThicknessValue(Object view) {
        return optionValue(view, "منتقي_سمك_حد_بطاقة_هادية",
                "قيمة_سمك_حد_بطاقة");
    }
    public static Object setCardBorderThickness(Object view, Object value) {
        return setOption(view, "منتقي_سمك_حد_بطاقة_هادية",
                "عين_سمك_حد_بطاقة", CARD_BORDER_THICKNESSES, value);
    }
    public static Object cardBorderThicknessOf(Object view) {
        return cardBorderThicknessDp(cardBorderThicknessValue(view));
    }
    public static Object sectionVerticalGapPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_مسافة_أقسام_رأسية",
                "apps", SECTION_VERTICAL_GAPS);
    }
    public static Object sectionVerticalGapValue(Object view) {
        return optionValue(view, "منتقي_مسافة_أقسام_رأسية",
                "قيمة_مسافة_أقسام");
    }
    public static Object setSectionVerticalGap(Object view, Object value) {
        return setOption(view, "منتقي_مسافة_أقسام_رأسية",
                "عين_مسافة_أقسام", SECTION_VERTICAL_GAPS, value);
    }
    public static Object sectionVerticalGapOf(Object view) {
        return sectionVerticalGapDp(sectionVerticalGapValue(view));
    }
    public static Object pageTitleSizePicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_عنوان_صفحة_رئيسي",
                "menu", PAGE_TITLE_SIZES);
    }
    public static Object pageTitleSizeValue(Object view) {
        return optionValue(view, "منتقي_حجم_عنوان_صفحة_رئيسي",
                "قيمة_حجم_عنوان_رئيسي");
    }
    public static Object setPageTitleSize(Object view, Object value) {
        return setOption(view, "منتقي_حجم_عنوان_صفحة_رئيسي",
                "عين_حجم_عنوان_رئيسي", PAGE_TITLE_SIZES, value);
    }
    public static Object pageTitleSizeOf(Object view) {
        return pageTitleSizeDp(pageTitleSizeValue(view));
    }

    // ---------------- حقول ----------------
    public static Object neighborhoodLibraryCodeInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رمز_مكتبة_حي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeNeighborhoodLibraryCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز المكتبة لازم بصيغة ABC123");
        LinearLayout box = card(parent, false, kind, "star", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c, value, "ABC123",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        LinearLayout content = content(m);
        content.addView(input, SahlUI.lp(content, 4));
        TextView status = label(c, value.isEmpty()
                ? "تنسيق شكلي بس، مش حجز ولا تحقق من جهة"
                : "صيغة صحيحة: " + value, 13f, SahlUI.TEXT_DIM,
                false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            String v = text(m.get("value"));
            if (!input.getText().toString().equals(v))
                input.setText(v);
            status.setText(v.isEmpty()
                    ? "تنسيق شكلي بس، مش حجز ولا تحقق من جهة"
                    : "صيغة صحيحة: " + v);
        });
        actionButton(content, "تأكيد الرمز", true, () -> {
            String typed = input.getText().toString().trim();
            String normalized = typed.isEmpty() ? ""
                    : text(normalizeNeighborhoodLibraryCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم ABC123");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object neighborhoodLibraryCodeValue(Object view) {
        return handle(view, "حقل_رمز_مكتبة_حي",
                "قيمة_رمز_مكتبة").get("value");
    }
    public static Object setNeighborhoodLibraryCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_مكتبة_حي",
                "عين_رمز_مكتبة");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeNeighborhoodLibraryCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رمز المكتبة لازم بصيغة ABC123");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object neighborhoodLibraryCodeValid(Object view) {
        return isValidNeighborhoodLibraryCode(neighborhoodLibraryCodeValue(view));
    }
    private static Object parseBookshelfLength(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "طول رف الكتب لازم رقماً بين 40 و240");
        double v = num(value);
        if (v < 40 || v > 240)
            throw new RuntimeException(
                    "طول رف الكتب اليدوي لازم 40..240");
        return norm(v);
    }
    private static Map<String, Object> bookshelfLengthDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", bookshelfLengthLabel(v));
            out.put("باقي", bookshelfLengthLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object bookshelfLengthInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_طول_رف_كتب_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseBookshelfLength(rest[1]) : null;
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
                + text(bookshelfLengthDict(value).get("وصف"))
                + " — طول يدوي، مش قياس طبي", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(bookshelfLengthDict(v).get("وصف"))
                    + " — طول يدوي، مش قياس طبي");
        });
        actionButton(content, "تأكيد الطول", true, () -> {
            try {
                Object parsed = parseBookshelfLength(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, bookshelfLengthDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object bookshelfLengthValue(Object view) {
        return bookshelfLengthDict(handle(view, "حقل_طول_رف_كتب_يدوي",
                "قيمة_طول_رف").get("value"));
    }
    public static Object setBookshelfLength(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_طول_رف_كتب_يدوي",
                "عين_طول_رف");
        Object parsed = parseBookshelfLength(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, bookshelfLengthDict(parsed));
        }
        return bookshelfLengthDict(parsed);
    }
    public static Object bookshelfLengthLabelOf(Object view) {
        return bookshelfLengthValue(view) instanceof Map
                ? ((Map<?, ?>) bookshelfLengthValue(view)).get("وصف")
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
        List<Map<String, Object>> words = validator.validate(rest[0]);
        LinearLayout box = card(parent, true, kind, iconName, title);
        Map<String, Object> m = state(box);
        m.put("value", words);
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


    public static Object desertTripBagBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_حقيبة_رحلة_برية",
                "apps", "تجهيز حقيبة رحلة برية",
                SahlWaveBK::validateDesertTripBag,
                items -> "ناقص: " + text(desertTripItemsMissing(items)) + " غرض — جاهز " + text(desertTripBagPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object desertTripBagValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_حقيبة_رحلة_برية", "قيمة_حقيبة_برية");
    }
    public static Object prepareDesertTripItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_حقيبة_رحلة_برية", "جهز_غرض_رحلة_برية",
                "جاهز", "عدد", SahlWaveBK::validateDesertTripBag);
    }
    public static Object desertTripBagMissingOf(Object view) {
        return desertTripItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_حقيبة_رحلة_برية", "ناقص_حقيبة_برية_لوحة")));
    }

    public static Object studyDeskDrawersBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_أدراج_مكتب_دراسة",
                "home", "تنظيم أدراج مكتب دراسة",
                SahlWaveBK::validateStudyDeskDrawers,
                items -> "باقي: " + text(kitchenShelvesLeft(items)) + " رف — مرتب " + text(studyDeskDrawersPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("أدراج")),
                "رتب رف",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("أدراج")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object studyDeskDrawersValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_أدراج_مكتب_دراسة", "قيمة_أدراج_دراسة");
    }
    public static Object sortStudyDeskDrawers(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_أدراج_مكتب_دراسة", "رتب_درج_دراسة",
                "مرتبة", "أدراج", SahlWaveBK::validateStudyDeskDrawers);
    }
    public static Object studyDeskDrawersLeftOf(Object view) {
        return kitchenShelvesLeft(chartRows(handle(view,
                "لوحة_تنظيم_أدراج_مكتب_دراسة", "باقي_أدراج_دراسة_لوحة")));
    }

    public static Object paintingColorsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_ألوان_رسم",
                "edit", "جرد ألوان رسم",
                SahlWaveBK::validatePaintingColors,
                items -> "ناقص: " + text(paintingColorsMissing(items)) + " لون — متوفر " + text(paintingColorsStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر لون",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object paintingColorsValue(Object view) {
        return boardValue(view, "لوحة_جرد_ألوان_رسم", "قيمة_ألوان_رسم");
    }
    public static Object stockPaintingColors(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_ألوان_رسم", "وفر_لون_رسم",
                "متوفر", "عدد", SahlWaveBK::validatePaintingColors);
    }
    public static Object paintingColorsMissingOf(Object view) {
        return paintingColorsMissing(chartRows(handle(view,
                "لوحة_جرد_ألوان_رسم", "ناقص_ألوان_رسم_لوحة")));
    }

    public static Object englishPronunciationBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_تدريب_نطق_إنجليزي",
                "apps", "متابعة تدريب نطق",
                SahlWaveBK::validatePronunciation,
                items -> "باقي: " + text(pronunciationWordsLeft(items)) + " كلمة — أتقنت " + text(pronunciationPercent(items)) + "%",
                item -> text(item.get("أتقنت")) + "/" + text(item.get("كلمات")),
                "احفظ صف",
                item -> item.put("أتقنت", (long) Math.min(
                        (int) num(item.get("كلمات")),
                        (int) num(item.get("أتقنت")) + 1)));
    }
    public static Object pronunciationValue(Object view) {
        return boardValue(view, "لوحة_متابعة_تدريب_نطق_إنجليزي", "قيمة_تدريب_نطق");
    }
    public static Object advancePronunciationWord(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_تدريب_نطق_إنجليزي", "تقدم_كلمة_نطق",
                "أتقنت", "كلمات", SahlWaveBK::validatePronunciation);
    }
    public static Object pronunciationLeftOf(Object view) {
        return pronunciationWordsLeft(chartRows(handle(view,
                "لوحة_متابعة_تدريب_نطق_إنجليزي", "باقي_كلمات_نطق_لوحة")));
    }

    public static Object postcardsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_بطاقات_بريدية",
                "favorite", "ترتيب بطاقات بريدية",
                SahlWaveBK::validatePostcards,
                items -> "باقي: " + text(postcardsLeft(items)) + " بطاقة — مرتب " + text(postcardsPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("بطاقات")),
                "رتب بطاقة",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("بطاقات")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object postcardsValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_بطاقات_بريدية", "قيمة_بطاقات_بريدية");
    }
    public static Object sortPostcards(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_بطاقات_بريدية", "رتب_بطاقة_بريدية",
                "مرتبة", "بطاقات", SahlWaveBK::validatePostcards);
    }
    public static Object postcardsLeftOf(Object view) {
        return postcardsLeft(chartRows(handle(view,
                "لوحة_ترتيب_بطاقات_بريدية", "باقي_بطاقات_لوحة")));
    }

    public static Object outdoorSketchKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_رسم_خارجي",
                "bolt", "تجهيز عدة رسم خارجي",
                SahlWaveBK::validateSketchKit,
                items -> "ناقص: " + text(sketchItemsMissing(items)) + " غرض — جاهز " + text(sketchKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object sketchKitValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_رسم_خارجي", "قيمة_عدة_رسم");
    }
    public static Object prepareSketchItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_رسم_خارجي", "جهز_غرض_رسم",
                "جاهز", "عدد", SahlWaveBK::validateSketchKit);
    }
    public static Object sketchKitMissingOf(Object view) {
        return sketchItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_رسم_خارجي", "ناقص_عدة_رسم_لوحة")));
    }

    public static Object flashlightBatteryBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_فحص_بطاريات_كشافات",
                "build", "فحص بطاريات كشافات",
                SahlWaveBK::validateFlashlightBattery,
                items -> "متأخرة: "
                        + text(flashlightBatteriesOverdue(items))
                        + " — الأقرب بعد "
                        + text(flashlightBatteryNext(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object flashlightBatteryValue(Object view) {
        return boardValue(view, "لوحة_فحص_بطاريات_كشافات",
                "قيمة_لوحة_بطاريات");
    }
    public static Object toggleFlashlightBatteryDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_فحص_بطاريات_كشافات", "بدل_تم_فحص_بطارية",
                SahlWaveBK::validateFlashlightBattery);
    }
    public static Object flashlightBatteryOverdueOf(Object view) {
        return flashlightBatteriesOverdue(chartRows(handle(view,
                "لوحة_فحص_بطاريات_كشافات",
                "متأخرات_فحص_بطاريات_لوحة")));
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
            case "بطاقة_حصص_يوغا_هادية":
                if (num(s.get("دروس")) <= 0)
                    throw new RuntimeException(
                            "حصص اليوغا لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("دروس")))
                    throw new RuntimeException(
                            "حصص اليوغا المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر حصص اليوغا ماينفعش سالباً");
                break;
            case "بطاقة_استئجار_دراجة_كورنيش":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 12)
                    throw new RuntimeException(
                            "ساعات استئجار الدراجة لازم 1..12");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("دراجات")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة الدراجة وعدد الدراجات لازم موجبين");
                break;
            case "بطاقة_دروس_عود_مبتدئين":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "دروس العود لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "دروس العود المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دروس العود ماينفعش سالباً");
                break;
            case "بطاقة_ورش_زجاج_ملون":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "ورش الزجاج لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "ورش الزجاج المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر ورش الزجاج ماينفعش سالباً");
                break;
            case "بطاقة_تأجير_قاعة_اجتماعات_هادية":
                if (num(s.get("مقاعد")) < 1
                        || num(s.get("مقاعد")) > 30)
                    throw new RuntimeException(
                            "مقاعد قاعة الاجتماعات لازم 1..30");
                if (num(s.get("سعر_مقعد")) < 0)
                    throw new RuntimeException(
                            "سعر مقعد قاعة الاجتماعات ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                meetingRoomTotal(
                                        s.get("مقاعد"),
                                        s.get("سعر_مقعد"))))
                    throw new RuntimeException(
                            "عربون قاعة الاجتماعات لازم بين صفر والإجمالي");
                break;
            case "بطاقة_رحلة_مركب_نيلي":
                if (num(s.get("ركاب")) < 1
                        || num(s.get("ركاب")) > 40)
                    throw new RuntimeException(
                            "ركاب رحلة المركب لازم 1..40");
                if (num(s.get("سعر_راكب")) < 0
                        || num(s.get("وجبات")) < 0
                        || num(s.get("سعر_وجبة")) < 0)
                    throw new RuntimeException(
                            "أسعار رحلة المركب ووجباتها ماينفعش سالبة");
                break;
            case "بطاقة_حجز_ملعب_ريشة_طائرة":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 8)
                    throw new RuntimeException(
                            "ساعات حجز الريشة لازم 1..8");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("ملاعب")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة الريشة وعدد الملاعب لازم موجبين");
                break;
            default:
                break;
        }
    }

    private static Map<String, Object> yogaValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("دروس", (long) (int) num(s.get("دروس")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", yogaSessionsLeft(s.get("دروس"),
                s.get("حضر")));
        out.put("سعر_حصة", yogaSessionPrice(s.get("سعر"),
                s.get("دروس")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("دروس"))));
        return out;
    }
    public static Object yogaCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حصص_يوغا_هادية",
                "edit",
                new String[]{"دروس", "حضر", "سعر"},
                new Object[]{10L, 0L, 0L},
                SahlWaveBK::yogaValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("دروس")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " درس — سعر الدرس "
                            + text(v.get("سعر_حصة")) + " ج.م"},
                "نسبة", "احضر حصة يوغا",
                incrementField("حضر", "دروس"), false);
    }
    public static Object yogaValue(Object view) {
        return yogaValueOf(cardState(handle(view,
                "بطاقة_حصص_يوغا_هادية", "قيمة_حصص_يوغا_هادية")));
    }
    public static Object attendYoga(Object view) {
        return cardAct(view, "بطاقة_حصص_يوغا_هادية",
                "احضر_حصة_يوغا_هادية", SahlWaveBK::yogaValueOf,
                incrementField("حضر", "دروس"), false);
    }
    public static Object yogaLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حصص_يوغا_هادية", "باقي_يوغا_هادية_بطاقة"));
        return yogaSessionsLeft(s.get("دروس"), s.get("حضر"));
    }

    private static Map<String, Object> cornicheBikeValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("دراجات", (long) (int) num(s.get("دراجات")));
        out.put("إجمالي", cornicheBikeTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("دراجات")));
        out.put("نصيب_دراجة", cornicheBikeShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("دراجات")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object cornicheBikeCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_استئجار_دراجة_كورنيش",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "دراجات", "جاهز"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBK::cornicheBikeValueOf,
                (s, v) -> new String[]{
                    text(v.get("دراجات")) + " طقم لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الطقم "
                            + text(v.get("نصيب_دراجة")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية الدراجة",
                toggleField("جاهز"), true);
    }
    public static Object cornicheBikeValue(Object view) {
        return cornicheBikeValueOf(cardState(handle(view,
                "بطاقة_استئجار_دراجة_كورنيش", "قيمة_دراجة_كورنيش")));
    }
    public static Object toggleCornicheBikeReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_دراجة_كورنيش",
                "بدل_جاهزية_دراجة_كورنيش", SahlWaveBK::cornicheBikeValueOf,
                toggleField("جاهز"), true);
    }
    public static Object cornicheBikeTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_استئجار_دراجة_كورنيش", "إجمالي_دراجة_كورنيش_بطاقة"));
        return cornicheBikeTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("دراجات"));
    }

    private static Map<String, Object> oudValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", oudLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_الدرس", oudPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object oudLessonsCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_دروس_عود_مبتدئين",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{24L, 0L, 0L},
                SahlWaveBK::oudValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " حصة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_الدرس")) + " ج.م"},
                "نسبة", "احضر درس عود",
                incrementField("حضر", "حصص"), false);
    }
    public static Object oudValue(Object view) {
        return oudValueOf(cardState(handle(view,
                "بطاقة_دروس_عود_مبتدئين", "قيمة_دروس_عود")));
    }
    public static Object attendOudLesson(Object view) {
        return cardAct(view, "بطاقة_دروس_عود_مبتدئين",
                "احضر_درس_عود", SahlWaveBK::oudValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object oudLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_دروس_عود_مبتدئين",
                "باقي_دروس_عود_بطاقة"));
        return oudLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> stainedGlassValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", stainedGlassWorkshopsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_ورشة_زجاج", stainedGlassWorkshopPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object stainedGlassWorkshopCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_ورش_زجاج_ملون",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveBK::stainedGlassValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_ورشة_زجاج")) + " ج.م"},
                "نسبة", "احضر ورشة زجاج ملون",
                incrementField("حضر", "حصص"), false);
    }
    public static Object stainedGlassValue(Object view) {
        return stainedGlassValueOf(cardState(handle(view,
                "بطاقة_ورش_زجاج_ملون", "قيمة_ورش_زجاج")));
    }
    public static Object attendStainedGlassWorkshop(Object view) {
        return cardAct(view, "بطاقة_ورش_زجاج_ملون",
                "احضر_ورشة_زجاج", SahlWaveBK::stainedGlassValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object stainedGlassLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_ورش_زجاج_ملون",
                "باقي_ورش_زجاج_بطاقة"));
        return stainedGlassWorkshopsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> meetingRoomValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مقاعد", (long) (int) num(s.get("مقاعد")));
        out.put("إجمالي", meetingRoomTotal(s.get("مقاعد"),
                s.get("سعر_مقعد")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", meetingRoomBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(meetingRoomTotal(s.get("مقاعد"),
                        s.get("سعر_مقعد")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object meetingRoomCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_تأجير_قاعة_اجتماعات_هادية",
                "home",
                new String[]{"مقاعد", "سعر_مقعد", "عربون", "مؤكد"},
                new Object[]{4L, 0L, 0L, false},
                SahlWaveBK::meetingRoomValueOf,
                (s, v) -> new String[]{
                    text(v.get("مقاعد")) + " مقعد — الإجمالي "
                            + text(v.get("إجمالي")) + " ج.م",
                    "عربون " + text(v.get("عربون"))
                            + " ج.م — باقي " + text(v.get("باقي"))
                            + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                "نسبة_عربون", "بدل تأكيد القاعة",
                toggleField("مؤكد"), true);
    }
    public static Object meetingRoomValue(Object view) {
        return meetingRoomValueOf(cardState(handle(view,
                "بطاقة_تأجير_قاعة_اجتماعات_هادية", "قيمة_قاعة_هادية")));
    }
    public static Object toggleMeetingRoomConfirm(Object view) {
        return cardAct(view, "بطاقة_تأجير_قاعة_اجتماعات_هادية",
                "بدل_تأكيد_قاعة_هادية", SahlWaveBK::meetingRoomValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object meetingRoomBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_تأجير_قاعة_اجتماعات_هادية", "باقي_قاعة_هادية_بطاقة"));
        return meetingRoomBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون"));
    }

    private static Map<String, Object> nileBoatValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ركاب", (long) (int) num(s.get("ركاب")));
        out.put("وجبات", (long) (int) num(s.get("وجبات")));
        out.put("إجمالي", nileBoatTotal(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("نصيب_راكب", nileBoatPassengerShare(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object nileBoatCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_رحلة_مركب_نيلي",
                "favorite",
                new String[]{"ركاب", "سعر_راكب", "وجبات",
                        "سعر_وجبة", "جاهز"},
                new Object[]{4L, 0L, 0L, 0L, false},
                SahlWaveBK::nileBoatValueOf,
                (s, v) -> new String[]{
                    text(v.get("ركاب")) + " راكب و"
                            + text(v.get("وجبات")) + " وجبة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الراكب "
                            + text(v.get("نصيب_راكب")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية المركب",
                toggleField("جاهز"), true);
    }
    public static Object nileBoatValue(Object view) {
        return nileBoatValueOf(cardState(handle(view,
                "بطاقة_رحلة_مركب_نيلي", "قيمة_مركب_نيلي")));
    }
    public static Object toggleNileBoatReady(Object view) {
        return cardAct(view, "بطاقة_رحلة_مركب_نيلي",
                "بدل_جاهزية_مركب_نيلي", SahlWaveBK::nileBoatValueOf,
                toggleField("جاهز"), true);
    }
    public static Object nileBoatTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_مركب_نيلي", "إجمالي_مركب_نيلي_بطاقة"));
        return nileBoatTotal(s.get("ركاب"), s.get("سعر_راكب"),
                s.get("وجبات"), s.get("سعر_وجبة"));
    }

    private static Map<String, Object> badmintonValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("ملاعب", (long) (int) num(s.get("ملاعب")));
        out.put("إجمالي", badmintonTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("نصيب_ملعب", badmintonShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object badmintonCourtCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_ملعب_ريشة_طائرة",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "ملاعب", "مؤكد"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBK::badmintonValueOf,
                (s, v) -> new String[]{
                    text(v.get("ملاعب")) + " ملاعبة لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الملاعبة "
                            + text(v.get("نصيب_ملعب")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                null, "بدل تأكيد الريشة",
                toggleField("مؤكد"), true);
    }
    public static Object badmintonValue(Object view) {
        return badmintonValueOf(cardState(handle(view,
                "بطاقة_حجز_ملعب_ريشة_طائرة", "قيمة_ملعب_ريشة")));
    }
    public static Object toggleBadmintonConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_ملعب_ريشة_طائرة",
                "بدل_تأكيد_ريشة", SahlWaveBK::badmintonValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object badmintonTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_ملعب_ريشة_طائرة", "إجمالي_ريشة_بطاقة"));
        return badmintonTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("ملاعب"));
    }
}
