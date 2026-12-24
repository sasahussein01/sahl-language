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
 * موجة BN — أندرويد وتصميم: تكلفة صيانة دراجة شهرية بحصة
 * وتراكمي وهدف دقائق عزف بيانو ومؤشر هدوء مذاكرة مسائي
 * وساعات نوم ليل وقيلولة (Canvas)، منتقيات عرض بطاقة
 * أفقية واستدارة شريط بحث وحشوة قائمة جانبية وحجم أيقونة
 * تنقل، حقلا رمز نادي قراءة شكلي وعرض مكتب دراسة يدوي،
 * وبطاقات ولوحات زجاجية (سباحة/خيمة تخييم/كمان/استوديو
 * تصوير/قارب بحيرة/تنس أرضي/نحت خشب/حقيبة مسبح صباحي/
 * رفوف مخزن مطبخ/خيوط غرز يدوية/إملاء همزات/طوابع
 * قديمة/عدة مبيت جبلي/إطارات دراجات).
 * نفس دلالات wave_bn_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حصص ولا تأجير
 * ولا رحلة ولا حجز ولا فحص حقيقي؛ مؤشر الهدوء وساعات
 * النوم أرقام معطاة مش قياس هدوء فعلي ولا تتبع نوم؛
 * المنتقيات قيم dp معلنة، ورمز نادي القراءة ABC123 تنسيق
 * شكلي مش عضوية، وعرض مكتب الدراسة يدوي ومرجع 140 سم
 * معلن للمقارنة؛ الزجاج تدرج شفاف بلمعة وحدود،
 * والضبابية الحقيقية في زجاج_سائل API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveBN {
    private SahlWaveBN() {}

    private static final int[] PALETTE = {
        0xFF33566B, 0xFFB07A4F, 0xFF5E7A61,
        0xFF7A6A53, 0xFF3E6B7A, 0xFF6E8B67,
        0xFF9A6A4A, 0xFF546E7A};
    private static final String[][] HORIZONTAL_CARD_WIDTHS = {
        {"مدمجة", "280"}, {"متوازنة", "320"}, {"مريحة", "360"}, {"واسعة", "400"}};
    private static final String[][] SEARCH_BAR_RADII = {
        {"هادئة", "12"}, {"متوازنة", "18"}, {"مستديرة", "24"}, {"دائرية", "30"}};
    private static final String[][] SIDE_LIST_PADDINGS = {
        {"مدمجة", "12"}, {"متوازنة", "16"}, {"مريحة", "20"}, {"واسعة", "24"}};
    private static final String[][] NAV_ICON_SIZES = {
        {"صغير", "20"}, {"متوازن", "24"}, {"كبير", "28"}, {"ضخم", "32"}};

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
            if (kind.equals(m.get("__uiBN"))) return m;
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
        m.put("__uiBN", kind);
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
    public static Object bikeMaintenanceTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"مبلغ", "amount", "0"}}))
            total += Math.max(0, num(r.get("مبلغ")));
        return round1(total);
    }
    public static Object bikeMaintenanceShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total),
                num(count))) / num(total) * 100);
    }
    public static Object bikeMaintenanceLabel(Object count, Object total) {
        double share = num(bikeMaintenanceShare(count, total));
        if (share >= 40) return "مهيمن";
        if (share >= 25) return "كبير";
        if (share >= 12) return "متوسط";
        return "صغير";
    }
    public static Object pianoMinutesDiff(Object goal, Object done) {
        return round2(num(done) - num(goal));
    }
    public static Object pianoMinutesPercent(Object goal,
                                            Object done) {
        if (num(goal) == 0)
            return num(done) > 0 ? 100L : 0L;
        return round1((num(done) - num(goal))
                / Math.abs(num(goal)) * 100);
    }
    public static Object pianoMinutesDirection(Object goal,
                                              Object done) {
        if (num(done) > num(goal)) return "فوق الهدف";
        if (num(done) < num(goal)) return "تحت الهدف";
        return "مطابق";
    }
    public static Object eveningCalmGain(Object first, Object current) {
        return round1(num(current) - num(first));
    }
    public static Object eveningCalmLevel(Object index) {
        double v = num(index);
        if (v >= 90) return "ممتاز";
        if (v >= 75) return "جيد";
        if (v >= 55) return "متوسط";
        return "ضعيف";
    }
    public static Object eveningCalmAverage(Object items) {
        List<Map<String, Object>> words = namedRows(items,
                new String[][]{{"مؤشر", "index", "0"}});
        if (words.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : words)
            total += Math.max(0, Math.min(100, num(r.get("مؤشر"))));
        return round1(total / words.size());
    }
    public static Object sleepDayTotal(Object night, Object nap) {
        return round1(Math.max(0, num(night))
                + Math.max(0, num(nap)));
    }
    public static Object sleepNightShare(Object night,
                                          Object nap) {
        double total = num(sleepDayTotal(night, nap));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(night)) / total * 100);
    }
    public static Object sleepDayState(Object night, Object nap) {
        double total = num(sleepDayTotal(night, nap));
        if (total >= 9) return "طويل";
        if (total >= 7.5) return "متوازن";
        if (total >= 6) return "قصير";
        return "قصير جداً";
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object horizontalCardWidthDp(Object name) {
        return tableValue(HORIZONTAL_CARD_WIDTHS, name);
    }
    public static Object searchBarRadiusDp(Object name) {
        return tableValue(SEARCH_BAR_RADII, name);
    }
    public static Object sideListPaddingDp(Object name) {
        return tableValue(SIDE_LIST_PADDINGS, name);
    }
    public static Object navIconSizeDp(Object name) {
        return tableValue(NAV_ICON_SIZES, name);
    }
    public static Object normalizeReadingClubCode(Object value) {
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
    public static Object isValidReadingClubCode(Object value) {
        return !text(normalizeReadingClubCode(value)).isEmpty();
    }
    public static Object readingClubCodeNumber(Object value) {
        String code = text(normalizeReadingClubCode(value));
        return code.isEmpty() ? -1L
                : (long) Integer.parseInt(code.substring(3));
    }
    public static Object studyDeskWidthLabel(Object centimeters) {
        double v = num(centimeters);
        if (v < 80 || v > 200) return "غير محسوبة";
        if (v <= 100) return "ضيق";
        if (v <= 140) return "متوازن";
        if (v <= 170) return "واسع";
        return "واسع جداً";
    }
    public static Object studyDeskWidthLeft(Object centimeters) {
        return round1(140 - num(centimeters));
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
    public static Object swimmingSessionsLeft(Object total,
                                          Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object swimmingSessionPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object tentRentalTotal(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(kits)));
    }
    public static Object tentRentalShare(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        if (num(kits) <= 0) return 0L;
        return round2(num(tentRentalTotal(amount, pricePerHour,
                kits)) / num(kits));
    }
    public static Object violinLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object violinPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object woodCarvingWorkshopsLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object woodCarvingWorkshopPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object photoStudioTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object photoStudioBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(photoStudioTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object lakeBoatTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object lakeBoatPassengerShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(lakeBoatTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object groundTennisTotal(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(courts)));
    }
    public static Object groundTennisShare(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        if (num(courts) <= 0) return 0L;
        return round2(num(groundTennisTotal(amount, pricePerHour,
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
    public static Object morningPoolItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object morningPoolBagPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object kitchenPantryShelvesLeft(Object items) {
        return leftTotals(items, "رفوف", "مرتبة",
                "shelves", "sorted")[0];
    }
    public static Object kitchenShelvesPercent(Object items) {
        long[] t = leftTotals(items, "رفوف", "مرتبة",
                "shelves", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object handStitchThreadsMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object handStitchThreadsStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object hamzaDictationWordsLeft(Object items) {
        return leftTotals(items, "كلمات", "أتقنت",
                "words", "mastered")[0];
    }
    public static Object hamzaDictationPercent(Object items) {
        long[] t = leftTotals(items, "كلمات", "أتقنت",
                "words", "mastered");
        return percent(t[1], t[2]);
    }
    public static Object oldStampsLeft(Object items) {
        return leftTotals(items, "طوابع", "مرتبة",
                "stamps", "sorted")[0];
    }
    public static Object oldStampsPercent(Object items) {
        long[] t = leftTotals(items, "طوابع", "مرتبة",
                "stamps", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object mountainOvernightItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object mountainOvernightKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object bikeTiresOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object bikeTireNext(Object items) {
        long best = Long.MAX_VALUE;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم")))
                best = Math.min(best,
                        (int) num(r.get("أيام_باقية")));
        return best == Long.MAX_VALUE ? -1L : best;
    }
    public static Object androidBnComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_تكلفة_صيانة_دراجة_شهرية",
            "رسم_هدف_دقائق_عزف_بيانو",
            "رسم_مؤشر_هدوء_مذاكرة_مسائي",
            "رسم_ساعات_نوم_ليل_قيلولة",
            "منتقي_عرض_بطاقة_أفقية_هادية",
            "منتقي_استدارة_شريط_بحث_هادي",
            "منتقي_حشوة_قائمة_جانبية",
            "منتقي_حجم_أيقونة_تنقل_رئيسي",
            "حقل_رمز_نادي_قراءة",
            "حقل_عرض_مكتب_دراسة_يدوي",
            "بطاقة_حصص_سباحة_هادية",
            "لوحة_تجهيز_حقيبة_مسبح_صباحي",
            "بطاقة_استئجار_خيمة_تخييم",
            "لوحة_تنظيم_رفوف_مخزن_مطبخ",
            "بطاقة_دروس_كمان_مبتدئين",
            "لوحة_جرد_خيوط_غرز_يدوية",
            "بطاقة_ورش_نحت_خشب_هادية",
            "لوحة_متابعة_تدريب_إملاء_همزات",
            "بطاقة_تأجير_استوديو_تصوير_هادي",
            "لوحة_ترتيب_طوابع_قديمة",
            "بطاقة_رحلة_قارب_بحيرة_هادية",
            "لوحة_تجهيز_عدة_مبيت_جبلي",
            "بطاقة_حجز_ملعب_تنس_أرضي",
            "لوحة_فحص_إطارات_دراجات"};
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
    private static List<Map<String, Object>> validateBikeMaintenance(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_تكلفة_صيانة_دراجة_شهرية", new String[][]{
                {"مبلغ", "amount", "0"}});
        double total = num(bikeMaintenanceTotal(words));
        if (total <= 0)
            throw new RuntimeException(
                    "تكلفة صيانة الدراجة لازم إجمالي موجب");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : words) {
            double count = num(r.get("مبلغ"));
            if (count < 0)
                throw new RuntimeException(
                        "مبلغ بند صيانة الدراجة ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مبلغ", norm(count));
            e.put("إجمالي", norm(total));
            e.put("نسبة", bikeMaintenanceShare(count, total));
            e.put("تراكمي", bikeMaintenanceShare(cumulative, total));
            e.put("وصف", bikeMaintenanceLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePianoMinutes(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_هدف_دقائق_عزف_بيانو", new String[][]{
                {"هدف", "goal", "0"},
                {"أنجز", "done", "0"}})) {
            double goal = num(r.get("هدف"));
            double done = num(r.get("أنجز"));
            if (goal < 0 || done < 0)
                throw new RuntimeException(
                        "قيم هدف دقائق البيانو وإنجازها ماينفعش تكون سالبة");
            if (goal == 0 && done == 0)
                throw new RuntimeException(
                        "عنصر دقائق البيانو لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("هدف", norm(goal));
            e.put("أنجز", norm(done));
            e.put("فرق", pianoMinutesDiff(goal, done));
            e.put("نسبة_انحراف", pianoMinutesPercent(goal, done));
            e.put("اتجاه", pianoMinutesDirection(goal, done));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateCalm(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_مؤشر_هدوء_مذاكرة_مسائي", new String[][]{
                {"مؤشر", "index", "0"}});
        double first = num(words.get(0).get("مؤشر"));
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : words) {
            double index = num(r.get("مؤشر"));
            if (index < 0 || index > 100)
                throw new RuntimeException(
                        "مؤشر الهدوء لازم 0..100");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مؤشر", norm(index));
            e.put("تغير_عن_أول", eveningCalmGain(first, index));
            e.put("مستوى", eveningCalmLevel(index));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateSleep(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_ساعات_نوم_ليل_قيلولة", new String[][]{
                {"ليل", "night", "0"},
                {"قيلولة", "nap", "0"}})) {
            double night = num(r.get("ليل"));
            double nap = num(r.get("قيلولة"));
            if (night < 0 || nap < 0)
                throw new RuntimeException(
                        "ساعات نوم الليل والقيلولة ماينفعش تكون سالبة");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("ليل", norm(night));
            e.put("قيلولة", norm(nap));
            e.put("مجموع", sleepDayTotal(night, nap));
            e.put("حصة_ليل", sleepNightShare(night, nap));
            e.put("حالة", sleepDayState(night, nap));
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
    private static List<Map<String, Object>> validateMorningPoolBag(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_حقيبة_مسبح_صباحي",
                "عدد", "جاهز", "count", "ready", "5",
                "عدد أغراض المسبح الصباحي لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateKitchenShelves(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_رفوف_مخزن_مطبخ",
                "رفوف", "مرتبة", "shelves", "sorted", "6",
                "رفوف مخزن المطبخ لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateHandStitchThreads(
            Object value) {
        return validateProgress(value, "لوحة_جرد_خيوط_غرز_يدوية",
                "عدد", "متوفر", "count", "available", "10",
                "عدد خيوط الغرز اليدوية لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateHamzaDictation(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_تدريب_إملاء_همزات",
                "كلمات", "أتقنت", "words", "mastered", "24",
                "كلمات الإملاء لازم موجبة والمتقنة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateOldStamps(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_طوابع_قديمة",
                "طوابع", "مرتبة", "stamps", "sorted", "20",
                "طوابع قديمة لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateMountainOvernightKit(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_مبيت_جبلي",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض المبيت الجبلي لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateBikeTire(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_فحص_إطارات_دراجات", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام فحص الإطارات لازم -365..730");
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
    public static Object bikeMaintenanceCostChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_تكلفة_صيانة_دراجة_شهرية",
                "schedule", "تكلفة صيانة الدراجة الشهرية", 260,
                SahlWaveBN::validateBikeMaintenance,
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
    public static Object bikeMaintenanceValue(Object view) {
        return chartValue(view, "رسم_تكلفة_صيانة_دراجة_شهرية",
                "قيمة_تكلفة_صيانة_دراجة");
    }
    public static Object updateBikeMaintenance(Object view,
                                               Object data) {
        return chartUpdate(view, data, "رسم_تكلفة_صيانة_دراجة_شهرية",
                "حدث_تكلفة_صيانة_دراجة", SahlWaveBN::validateBikeMaintenance);
    }
    public static Object bikeMaintenanceBiggest(Object view) {
        return chartMetric(view, "رسم_تكلفة_صيانة_دراجة_شهرية",
                "أكبر_بند_صيانة_دراجة", "نسبة", false);
    }

    public static Object pianoPracticeGoalChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_هدف_دقائق_عزف_بيانو",
                "arrow_upward", "هدف دقائق عزف البيانو", 260,
                SahlWaveBN::validatePianoMinutes,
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
    public static Object pianoGoalValue(Object view) {
        return chartValue(view, "رسم_هدف_دقائق_عزف_بيانو",
                "قيمة_هدف_بيانو");
    }
    public static Object updatePianoGoal(Object view, Object data) {
        return chartUpdate(view, data, "رسم_هدف_دقائق_عزف_بيانو",
                "حدث_هدف_بيانو", SahlWaveBN::validatePianoMinutes);
    }
    public static Object pianoMinutesBest(Object view) {
        return chartMetric(view, "رسم_هدف_دقائق_عزف_بيانو",
                "أكبر_فرق_بيانو", "فرق", false);
    }

    public static Object eveningStudyCalmChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_مؤشر_هدوء_مذاكرة_مسائي",
                "bolt", "مؤشر هدوء المذاكرة المسائي", 260,
                SahlWaveBN::validateCalm,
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
    public static Object eveningCalmValue(Object view) {
        return chartValue(view, "رسم_مؤشر_هدوء_مذاكرة_مسائي",
                "قيمة_هدوء_مسائي");
    }
    public static Object updateEveningCalm(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مؤشر_هدوء_مذاكرة_مسائي",
                "حدث_هدوء_مسائي", SahlWaveBN::validateCalm);
    }
    public static Object eveningCalmTop(Object view) {
        return chartMetric(view, "رسم_مؤشر_هدوء_مذاكرة_مسائي",
                "أعلى_هدوء_مسائي", "مؤشر", false);
    }

    public static Object nightNapSleepChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_ساعات_نوم_ليل_قيلولة",
                "favorite", "ساعات نوم الليل والقيلولة", 260,
                SahlWaveBN::validateSleep,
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
                        float nightW = (float) (num(
                                r.get("ليل")) / max)
                                * (right - left);
                        float napW = (float) (num(
                                r.get("قيلولة")) / max)
                                * (right - left);
                        Paint night = paint(PALETTE[1], 1);
                        night.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + nightW, y + barH),
                                dp(c, 6), dp(c, 6), night);
                        Paint nap = paint(PALETTE[0], 1);
                        nap.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(
                                left + nightW, y,
                                left + nightW + napW,
                                y + barH), dp(c, 6), dp(c, 6),
                                nap);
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
    public static Object nightNapSleepValue(Object view) {
        return chartValue(view, "رسم_ساعات_نوم_ليل_قيلولة",
                "قيمة_نوم_يوم");
    }
    public static Object updateNightNapSleep(Object view, Object data) {
        return chartUpdate(view, data, "رسم_ساعات_نوم_ليل_قيلولة",
                "حدث_نوم_ليل_قيلولة", SahlWaveBN::validateSleep);
    }
    public static Object sleepPeakDay(Object view) {
        return chartMetric(view, "رسم_ساعات_نوم_ليل_قيلولة",
                "أعلى_نوم_يوم", "مجموع", false);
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
    public static Object horizontalCardWidthPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_عرض_بطاقة_أفقية_هادية",
                "tune", HORIZONTAL_CARD_WIDTHS);
    }
    public static Object horizontalCardWidthValue(Object view) {
        return optionValue(view, "منتقي_عرض_بطاقة_أفقية_هادية",
                "قيمة_عرض_بطاقة_أفقية");
    }
    public static Object setHorizontalCardWidth(Object view,
                                            Object value) {
        return setOption(view, "منتقي_عرض_بطاقة_أفقية_هادية",
                "عين_عرض_بطاقة_أفقية", HORIZONTAL_CARD_WIDTHS, value);
    }
    public static Object horizontalCardWidthOf(Object view) {
        return horizontalCardWidthDp(horizontalCardWidthValue(view));
    }
    public static Object searchBarRadiusPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_استدارة_شريط_بحث_هادي",
                "menu", SEARCH_BAR_RADII);
    }
    public static Object searchBarRadiusValue(Object view) {
        return optionValue(view, "منتقي_استدارة_شريط_بحث_هادي",
                "قيمة_استدارة_بحث");
    }
    public static Object setSearchBarRadius(Object view, Object value) {
        return setOption(view, "منتقي_استدارة_شريط_بحث_هادي",
                "عين_استدارة_بحث", SEARCH_BAR_RADII, value);
    }
    public static Object searchBarRadiusOf(Object view) {
        return searchBarRadiusDp(searchBarRadiusValue(view));
    }
    public static Object sideListPaddingPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_حشوة_قائمة_جانبية",
                "apps", SIDE_LIST_PADDINGS);
    }
    public static Object sideListPaddingValue(Object view) {
        return optionValue(view, "منتقي_حشوة_قائمة_جانبية",
                "قيمة_حشوة_جانبية");
    }
    public static Object setSideListPadding(Object view, Object value) {
        return setOption(view, "منتقي_حشوة_قائمة_جانبية",
                "عين_حشوة_جانبية", SIDE_LIST_PADDINGS, value);
    }
    public static Object sideListPaddingOf(Object view) {
        return sideListPaddingDp(sideListPaddingValue(view));
    }
    public static Object navIconSizePicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_أيقونة_تنقل_رئيسي",
                "menu", NAV_ICON_SIZES);
    }
    public static Object navIconSizeValue(Object view) {
        return optionValue(view, "منتقي_حجم_أيقونة_تنقل_رئيسي",
                "قيمة_حجم_أيقونة_تنقل");
    }
    public static Object setNavIconSize(Object view, Object value) {
        return setOption(view, "منتقي_حجم_أيقونة_تنقل_رئيسي",
                "عين_حجم_أيقونة_تنقل", NAV_ICON_SIZES, value);
    }
    public static Object navIconSizeOf(Object view) {
        return navIconSizeDp(navIconSizeValue(view));
    }

    // ---------------- حقول ----------------
    public static Object readingClubCodeInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رمز_نادي_قراءة";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeReadingClubCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز نادي القراءة لازم بصيغة ABC123");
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
                    : text(normalizeReadingClubCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم ABC123");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object readingClubCodeValue(Object view) {
        return handle(view, "حقل_رمز_نادي_قراءة",
                "قيمة_رمز_نادي_قراءة").get("value");
    }
    public static Object setReadingClubCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_نادي_قراءة",
                "عين_رمز_نادي_قراءة");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeReadingClubCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رمز نادي القراءة لازم بصيغة ABC123");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object readingClubCodeValid(Object view) {
        return isValidReadingClubCode(readingClubCodeValue(view));
    }
    private static Object parseStudyDeskWidth(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "عرض مكتب الدراسة لازم رقماً بين 80 و200");
        double v = num(value);
        if (v < 80 || v > 200)
            throw new RuntimeException(
                    "عرض مكتب الدراسة اليدوي لازم 80..200");
        return norm(v);
    }
    private static Map<String, Object> studyDeskWidthDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", studyDeskWidthLabel(v));
            out.put("باقي", studyDeskWidthLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object studyDeskWidthInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_عرض_مكتب_دراسة_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseStudyDeskWidth(rest[1]) : null;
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
                + text(studyDeskWidthDict(value).get("وصف"))
                + " — عرض يدوي، مش قياس تلقائي", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(studyDeskWidthDict(v).get("وصف"))
                    + " — عرض يدوي، مش قياس تلقائي");
        });
        actionButton(content, "تأكيد العرض", true, () -> {
            try {
                Object parsed = parseStudyDeskWidth(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, studyDeskWidthDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object studyDeskWidthValue(Object view) {
        return studyDeskWidthDict(handle(view, "حقل_عرض_مكتب_دراسة_يدوي",
                "قيمة_عرض_مكتب").get("value"));
    }
    public static Object setStudyDeskWidth(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_عرض_مكتب_دراسة_يدوي",
                "عين_عرض_مكتب");
        Object parsed = parseStudyDeskWidth(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, studyDeskWidthDict(parsed));
        }
        return studyDeskWidthDict(parsed);
    }
    public static Object studyDeskWidthLabelOf(Object view) {
        return studyDeskWidthValue(view) instanceof Map
                ? ((Map<?, ?>) studyDeskWidthValue(view)).get("وصف")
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


    public static Object morningPoolBagBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_حقيبة_مسبح_صباحي",
                "apps", "تجهيز حقيبة مسبح صباحي",
                SahlWaveBN::validateMorningPoolBag,
                items -> "ناقص: " + text(morningPoolItemsMissing(items)) + " غرض — جاهز " + text(morningPoolBagPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object morningPoolBagValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_حقيبة_مسبح_صباحي", "قيمة_حقيبة_مسبح_صباحي");
    }
    public static Object prepareMorningPoolItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_حقيبة_مسبح_صباحي", "جهز_غرض_مسبح_صباحي",
                "جاهز", "عدد", SahlWaveBN::validateMorningPoolBag);
    }
    public static Object morningPoolBagMissingOf(Object view) {
        return morningPoolItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_حقيبة_مسبح_صباحي", "ناقص_حقيبة_مسبح_صباحي_لوحة")));
    }

    public static Object kitchenShelvesBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_رفوف_مخزن_مطبخ",
                "home", "تنظيم رفوف مخزن مطبخ",
                SahlWaveBN::validateKitchenShelves,
                items -> "باقي: " + text(kitchenPantryShelvesLeft(items)) + " رف — مرتب " + text(kitchenShelvesPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("رفوف")),
                "رتب رف",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("رفوف")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object kitchenShelvesValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_رفوف_مخزن_مطبخ", "قيمة_رفوف_مطبخ");
    }
    public static Object sortKitchenShelves(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_رفوف_مخزن_مطبخ", "رتب_رف_مخزن_مطبخ",
                "مرتبة", "رفوف", SahlWaveBN::validateKitchenShelves);
    }
    public static Object kitchenPantryShelvesLeftOf(Object view) {
        return kitchenPantryShelvesLeft(chartRows(handle(view,
                "لوحة_تنظيم_رفوف_مخزن_مطبخ", "باقي_رفوف_مطبخ_لوحة")));
    }

    public static Object handStitchThreadsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_خيوط_غرز_يدوية",
                "edit", "جرد خيوط غرز يدوية",
                SahlWaveBN::validateHandStitchThreads,
                items -> "ناقص: " + text(handStitchThreadsMissing(items)) + " لون — متوفر " + text(handStitchThreadsStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر لون",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object handStitchThreadsValue(Object view) {
        return boardValue(view, "لوحة_جرد_خيوط_غرز_يدوية", "قيمة_خيوط_غرز_يدوية");
    }
    public static Object stockHandStitchThreads(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_خيوط_غرز_يدوية", "وفر_خيط_غرز_يدوي",
                "متوفر", "عدد", SahlWaveBN::validateHandStitchThreads);
    }
    public static Object handStitchThreadsMissingOf(Object view) {
        return handStitchThreadsMissing(chartRows(handle(view,
                "لوحة_جرد_خيوط_غرز_يدوية", "ناقص_خيوط_غرز_يدوية_لوحة")));
    }

    public static Object hamzaDictationBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_تدريب_إملاء_همزات",
                "apps", "متابعة تدريب إملاء همزات",
                SahlWaveBN::validateHamzaDictation,
                items -> "باقي: " + text(hamzaDictationWordsLeft(items)) + " كلمة — أتقنت " + text(hamzaDictationPercent(items)) + "%",
                item -> text(item.get("أتقنت")) + "/" + text(item.get("كلمات")),
                "احفظ صف",
                item -> item.put("أتقنت", (long) Math.min(
                        (int) num(item.get("كلمات")),
                        (int) num(item.get("أتقنت")) + 1)));
    }
    public static Object hamzaDictationValue(Object view) {
        return boardValue(view, "لوحة_متابعة_تدريب_إملاء_همزات", "قيمة_تدريب_إملاء_همزات");
    }
    public static Object advanceHamzaDictationWord(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_تدريب_إملاء_همزات", "تقدم_كلمة_إملاء_همزات",
                "أتقنت", "كلمات", SahlWaveBN::validateHamzaDictation);
    }
    public static Object hamzaDictationLeftOf(Object view) {
        return hamzaDictationWordsLeft(chartRows(handle(view,
                "لوحة_متابعة_تدريب_إملاء_همزات", "باقي_كلمات_إملاء_همزات_لوحة")));
    }

    public static Object oldStampsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_طوابع_قديمة",
                "favorite", "ترتيب طوابع قديمة",
                SahlWaveBN::validateOldStamps,
                items -> "باقي: " + text(oldStampsLeft(items)) + " بطاقة — مرتب " + text(oldStampsPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("طوابع")),
                "رتب بطاقة",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("طوابع")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object oldStampsValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_طوابع_قديمة", "قيمة_طوابع_قديمة");
    }
    public static Object sortOldStamps(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_طوابع_قديمة", "رتب_طابع_قديم",
                "مرتبة", "طوابع", SahlWaveBN::validateOldStamps);
    }
    public static Object oldStampsLeftOf(Object view) {
        return oldStampsLeft(chartRows(handle(view,
                "لوحة_ترتيب_طوابع_قديمة", "باقي_طوابع_لوحة")));
    }

    public static Object mountainOvernightKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_مبيت_جبلي",
                "bolt", "تجهيز عدة مبيت جبلي ليلي",
                SahlWaveBN::validateMountainOvernightKit,
                items -> "ناقص: " + text(mountainOvernightItemsMissing(items)) + " غرض — جاهز " + text(mountainOvernightKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object mountainOvernightKitValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_مبيت_جبلي", "قيمة_عدة_مبيت_جبلي");
    }
    public static Object prepareMountainOvernightItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_مبيت_جبلي", "جهز_غرض_مبيت_جبلي",
                "جاهز", "عدد", SahlWaveBN::validateMountainOvernightKit);
    }
    public static Object mountainOvernightKitMissingOf(Object view) {
        return mountainOvernightItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_مبيت_جبلي", "ناقص_عدة_مبيت_جبلي_لوحة")));
    }

    public static Object bikeTireBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_فحص_إطارات_دراجات",
                "build", "فحص إطارات دراجات",
                SahlWaveBN::validateBikeTire,
                items -> "متأخرة: "
                        + text(bikeTiresOverdue(items))
                        + " — الأقرب بعد "
                        + text(bikeTireNext(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object bikeTireValue(Object view) {
        return boardValue(view, "لوحة_فحص_إطارات_دراجات",
                "قيمة_لوحة_إطارات");
    }
    public static Object toggleBikeTireDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_فحص_إطارات_دراجات", "بدل_تم_فحص_إطار",
                SahlWaveBN::validateBikeTire);
    }
    public static Object bikeTireOverdueOf(Object view) {
        return bikeTiresOverdue(chartRows(handle(view,
                "لوحة_فحص_إطارات_دراجات",
                "متأخرات_فحص_إطارات_لوحة")));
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
            case "بطاقة_حصص_سباحة_هادية":
                if (num(s.get("دروس")) <= 0)
                    throw new RuntimeException(
                            "حصص السباحة لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("دروس")))
                    throw new RuntimeException(
                            "حصص السباحة المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر حصص السباحة ماينفعش سالباً");
                break;
            case "بطاقة_استئجار_خيمة_تخييم":
                if (num(s.get("ليالي")) < 1
                        || num(s.get("ليالي")) > 12)
                    throw new RuntimeException(
                            "ليالي استئجار الخيمة لازم 1..12");
                if (num(s.get("سعر_ليلة")) < 0
                        || num(s.get("خيام")) <= 0)
                    throw new RuntimeException(
                            "سعر ليلة الخيمة وعدد الخيام لازم موجبين");
                break;
            case "بطاقة_دروس_كمان_مبتدئين":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "دروس الكمان لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "دروس الكمان المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دروس الكمان ماينفعش سالباً");
                break;
            case "بطاقة_ورش_نحت_خشب_هادية":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "ورش النحت لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "ورش النحت المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر ورش النحت ماينفعش سالباً");
                break;
            case "بطاقة_تأجير_استوديو_تصوير_هادي":
                if (num(s.get("أشخاص")) < 1
                        || num(s.get("أشخاص")) > 30)
                    throw new RuntimeException(
                            "أشخاص استوديو التصوير لازم 1..30");
                if (num(s.get("سعر_شخص")) < 0)
                    throw new RuntimeException(
                            "سعر شخص استوديو التصوير ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                photoStudioTotal(
                                        s.get("أشخاص"),
                                        s.get("سعر_شخص"))))
                    throw new RuntimeException(
                            "عربون استوديو التصوير لازم بين صفر والإجمالي");
                break;
            case "بطاقة_رحلة_قارب_بحيرة_هادية":
                if (num(s.get("ركاب")) < 1
                        || num(s.get("ركاب")) > 40)
                    throw new RuntimeException(
                            "ركاب رحلة القارب لازم 1..40");
                if (num(s.get("سعر_راكب")) < 0
                        || num(s.get("وجبات")) < 0
                        || num(s.get("سعر_وجبة")) < 0)
                    throw new RuntimeException(
                            "أسعار رحلة القارب ووجباتها ماينفعش سالبة");
                break;
            case "بطاقة_حجز_ملعب_تنس_أرضي":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 8)
                    throw new RuntimeException(
                            "ساعات حجز التنس لازم 1..8");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("ملاعب")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة التنس وعدد الملاعب لازم موجبين");
                break;
            default:
                break;
        }
    }

    private static Map<String, Object> swimmingValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("دروس", (long) (int) num(s.get("دروس")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", swimmingSessionsLeft(s.get("دروس"),
                s.get("حضر")));
        out.put("سعر_حصة", swimmingSessionPrice(s.get("سعر"),
                s.get("دروس")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("دروس"))));
        return out;
    }
    public static Object swimmingCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حصص_سباحة_هادية",
                "edit",
                new String[]{"دروس", "حضر", "سعر"},
                new Object[]{10L, 0L, 0L},
                SahlWaveBN::swimmingValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("دروس")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " درس — سعر الدرس "
                            + text(v.get("سعر_حصة")) + " ج.م"},
                "نسبة", "احضر حصة سباحة",
                incrementField("حضر", "دروس"), false);
    }
    public static Object swimmingValue(Object view) {
        return swimmingValueOf(cardState(handle(view,
                "بطاقة_حصص_سباحة_هادية", "قيمة_حصص_سباحة_هادية")));
    }
    public static Object attendSwimming(Object view) {
        return cardAct(view, "بطاقة_حصص_سباحة_هادية",
                "احضر_حصة_سباحة_هادية", SahlWaveBN::swimmingValueOf,
                incrementField("حضر", "دروس"), false);
    }
    public static Object swimmingLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حصص_سباحة_هادية", "باقي_سباحة_هادية_بطاقة"));
        return swimmingSessionsLeft(s.get("دروس"), s.get("حضر"));
    }

    private static Map<String, Object> tentRentalValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ليالي", (long) (int) num(s.get("ليالي")));
        out.put("خيام", (long) (int) num(s.get("خيام")));
        out.put("إجمالي", tentRentalTotal(s.get("ليالي"),
                s.get("سعر_ليلة"), s.get("خيام")));
        out.put("نصيب_خيمة", tentRentalShare(s.get("ليالي"),
                s.get("سعر_ليلة"), s.get("خيام")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object tentRentalCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_استئجار_خيمة_تخييم",
                "bolt",
                new String[]{"ليالي", "سعر_ليلة", "خيام", "جاهز"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBN::tentRentalValueOf,
                (s, v) -> new String[]{
                    text(v.get("خيام")) + " خيمة لمدة "
                            + text(v.get("ليالي")) + " ليلة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الخيمة "
                            + text(v.get("نصيب_خيمة")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية الخيمة",
                toggleField("جاهز"), true);
    }
    public static Object tentRentalValue(Object view) {
        return tentRentalValueOf(cardState(handle(view,
                "بطاقة_استئجار_خيمة_تخييم", "قيمة_خيمة_تخييم")));
    }
    public static Object toggleTentRentalReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_خيمة_تخييم",
                "بدل_جاهزية_خيمة_تخييم", SahlWaveBN::tentRentalValueOf,
                toggleField("جاهز"), true);
    }
    public static Object tentRentalTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_استئجار_خيمة_تخييم", "إجمالي_خيمة_تخييم_بطاقة"));
        return tentRentalTotal(s.get("ليالي"), s.get("سعر_ليلة"),
                s.get("خيام"));
    }

    private static Map<String, Object> violinValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", violinLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_الدرس", violinPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object violinLessonsCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_دروس_كمان_مبتدئين",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{24L, 0L, 0L},
                SahlWaveBN::violinValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " حصة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_الدرس")) + " ج.م"},
                "نسبة", "احضر درس كمان",
                incrementField("حضر", "حصص"), false);
    }
    public static Object violinValue(Object view) {
        return violinValueOf(cardState(handle(view,
                "بطاقة_دروس_كمان_مبتدئين", "قيمة_دروس_كمان")));
    }
    public static Object attendViolinLesson(Object view) {
        return cardAct(view, "بطاقة_دروس_كمان_مبتدئين",
                "احضر_درس_كمان", SahlWaveBN::violinValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object violinLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_دروس_كمان_مبتدئين",
                "باقي_دروس_كمان_بطاقة"));
        return violinLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> woodCarvingValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", woodCarvingWorkshopsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_ورشة_نحت", woodCarvingWorkshopPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object woodCarvingWorkshopCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_ورش_نحت_خشب_هادية",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveBN::woodCarvingValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_ورشة_نحت")) + " ج.م"},
                "نسبة", "احضر ورشة نحت خشب",
                incrementField("حضر", "حصص"), false);
    }
    public static Object woodCarvingValue(Object view) {
        return woodCarvingValueOf(cardState(handle(view,
                "بطاقة_ورش_نحت_خشب_هادية", "قيمة_ورش_نحت")));
    }
    public static Object attendWoodCarvingWorkshop(Object view) {
        return cardAct(view, "بطاقة_ورش_نحت_خشب_هادية",
                "احضر_ورشة_نحت", SahlWaveBN::woodCarvingValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object woodCarvingLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_ورش_نحت_خشب_هادية",
                "باقي_ورش_نحت_بطاقة"));
        return woodCarvingWorkshopsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> photoStudioValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("أشخاص", (long) (int) num(s.get("أشخاص")));
        out.put("إجمالي", photoStudioTotal(s.get("أشخاص"),
                s.get("سعر_شخص")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", photoStudioBalance(s.get("أشخاص"),
                s.get("سعر_شخص"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(photoStudioTotal(s.get("أشخاص"),
                        s.get("سعر_شخص")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object photoStudioCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_تأجير_استوديو_تصوير_هادي",
                "home",
                new String[]{"أشخاص", "سعر_شخص", "عربون", "مؤكد"},
                new Object[]{4L, 0L, 0L, false},
                SahlWaveBN::photoStudioValueOf,
                (s, v) -> new String[]{
                    text(v.get("أشخاص")) + " شخص — الإجمالي "
                            + text(v.get("إجمالي")) + " ج.م",
                    "عربون " + text(v.get("عربون"))
                            + " ج.م — باقي " + text(v.get("باقي"))
                            + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                "نسبة_عربون", "بدل تأكيد الاستوديو",
                toggleField("مؤكد"), true);
    }
    public static Object photoStudioValue(Object view) {
        return photoStudioValueOf(cardState(handle(view,
                "بطاقة_تأجير_استوديو_تصوير_هادي", "قيمة_استوديو_تصوير")));
    }
    public static Object togglePhotoStudioConfirm(Object view) {
        return cardAct(view, "بطاقة_تأجير_استوديو_تصوير_هادي",
                "بدل_تأكيد_استوديو_تصوير", SahlWaveBN::photoStudioValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object photoStudioBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_تأجير_استوديو_تصوير_هادي", "باقي_استوديو_تصوير_بطاقة"));
        return photoStudioBalance(s.get("أشخاص"),
                s.get("سعر_شخص"), s.get("عربون"));
    }

    private static Map<String, Object> lakeBoatValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ركاب", (long) (int) num(s.get("ركاب")));
        out.put("وجبات", (long) (int) num(s.get("وجبات")));
        out.put("إجمالي", lakeBoatTotal(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("نصيب_راكب", lakeBoatPassengerShare(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object lakeBoatCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_رحلة_قارب_بحيرة_هادية",
                "favorite",
                new String[]{"ركاب", "سعر_راكب", "وجبات",
                        "سعر_وجبة", "جاهز"},
                new Object[]{4L, 0L, 0L, 0L, false},
                SahlWaveBN::lakeBoatValueOf,
                (s, v) -> new String[]{
                    text(v.get("ركاب")) + " راكب و"
                            + text(v.get("وجبات")) + " وجبة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الراكب "
                            + text(v.get("نصيب_راكب")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية القارب",
                toggleField("جاهز"), true);
    }
    public static Object lakeBoatValue(Object view) {
        return lakeBoatValueOf(cardState(handle(view,
                "بطاقة_رحلة_قارب_بحيرة_هادية", "قيمة_قارب_بحيرة")));
    }
    public static Object toggleLakeBoatReady(Object view) {
        return cardAct(view, "بطاقة_رحلة_قارب_بحيرة_هادية",
                "بدل_جاهزية_قارب_بحيرة", SahlWaveBN::lakeBoatValueOf,
                toggleField("جاهز"), true);
    }
    public static Object lakeBoatTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_قارب_بحيرة_هادية", "إجمالي_قارب_بحيرة_بطاقة"));
        return lakeBoatTotal(s.get("ركاب"), s.get("سعر_راكب"),
                s.get("وجبات"), s.get("سعر_وجبة"));
    }

    private static Map<String, Object> groundTennisValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("ملاعب", (long) (int) num(s.get("ملاعب")));
        out.put("إجمالي", groundTennisTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("نصيب_ملعب", groundTennisShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object groundTennisCourtCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_ملعب_تنس_أرضي",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "ملاعب", "مؤكد"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBN::groundTennisValueOf,
                (s, v) -> new String[]{
                    text(v.get("ملاعب")) + " ملاعبة لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الملاعبة "
                            + text(v.get("نصيب_ملعب")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                null, "بدل تأكيد التنس",
                toggleField("مؤكد"), true);
    }
    public static Object groundTennisValue(Object view) {
        return groundTennisValueOf(cardState(handle(view,
                "بطاقة_حجز_ملعب_تنس_أرضي", "قيمة_ملعب_تنس_أرضي")));
    }
    public static Object toggleGroundTennisConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_ملعب_تنس_أرضي",
                "بدل_تأكيد_تنس_أرضي", SahlWaveBN::groundTennisValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object groundTennisTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_ملعب_تنس_أرضي", "إجمالي_تنس_أرضي_بطاقة"));
        return groundTennisTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("ملاعب"));
    }
}
